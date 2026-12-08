"""Mixin de `Banco`: tempo em call (qualquer sala de voz) e tempo de jogo no Minecraft, para os placares do canal #placares.

Tempo de jogo: o jogo avisa quem está online a cada minuto (/mc/status). Cada aviso soma o tempo desde o anterior à pessoa; se passou
tempo demais entre dois avisos (servidor caiu, ela saiu e voltou), começa uma sessão nova. A "maior sessão" é a maior sequência assim."""
from __future__ import annotations

from typing import Iterable

from .util import agora

# Mais que isto entre dois avisos de status = a sessão acabou (o status chega a cada 60 s; sobra folga para um atraso).
LACUNA_SESSAO_S = 240
# Marca (por servidor) de que o tempo em call guardado antigamente na fidelidade já foi passado para o contador único. Roda UMA vez.
CHAVE_MIGRACAO_VOZ = "migracao_voz_fidelidade_v1"


class PlacaresMixin:
    # ------------------------------------------------------------------ voz
    async def voz_somar(self, guild_id: int, user_ids: Iterable[int], minutos: int = 1) -> None:
        ids = list(user_ids)
        if not ids:
            return
        async with self._tx() as conn:  # type: ignore[attr-defined]
            for uid in ids:
                await conn.execute(
                    "INSERT INTO voz_tempo (guild_id, user_id, minutos) VALUES (?, ?, ?) "
                    "ON CONFLICT (guild_id, user_id) DO UPDATE SET minutos = minutos + excluded.minutos",
                    (guild_id, uid, minutos),
                )

    async def voz_migrar_do_legado(self, guild_id: int) -> int:
        """Migração ÚNICA: o tempo em call que a fidelidade guardava antes (só da sala fixa) entra no contador único (voz_tempo) pelo maior valor
        de cada pessoa. Depois disso o /fidelidade, os placares e o site leem SÓ voz_tempo (o valor antigo não é mais consultado, então não
        congela o progresso de ninguém). Idempotente: a marca é gravada na mesma transação, então nada é somado duas vezes.
        Devolve quantas pessoas foram migradas (0 se já estava feita)."""
        if await self.get_config(guild_id, CHAVE_MIGRACAO_VOZ) == "1":  # type: ignore[attr-defined]
            return 0
        async with self._tx() as conn:  # type: ignore[attr-defined]
            marca = await self._fetchone(conn, "SELECT valor FROM config_guild WHERE guild_id = ? AND chave = ?", (guild_id, CHAVE_MIGRACAO_VOZ))  # type: ignore[attr-defined]
            if marca is not None and marca["valor"] == "1":
                return 0
            cur = await conn.execute(
                "INSERT INTO voz_tempo (guild_id, user_id, minutos) "
                "SELECT guild_id, user_id, quantidade FROM fidelidade WHERE guild_id = ? AND tipo = 'call_min' AND quantidade > 0 "
                "ON CONFLICT (guild_id, user_id) DO UPDATE SET minutos = MAX(minutos, excluded.minutos)",
                (guild_id,),
            )
            n = max(0, cur.rowcount)
            await cur.close()
            await conn.execute(
                "INSERT INTO config_guild (guild_id, chave, valor) VALUES (?, ?, '1') ON CONFLICT (guild_id, chave) DO UPDATE SET valor = excluded.valor",
                (guild_id, CHAVE_MIGRACAO_VOZ),
            )
        self._cfg.pop(guild_id, None)  # type: ignore[attr-defined]  # o cache de configuração volta a ler do banco
        return n

    async def site_privados(self, guild_id: int) -> set[int]:
        """Quem desligou o perfil público no site (Minha conta). O site esconde essas pessoas; o Discord só as esconde se o ajuste
        `placares_respeitar_privacidade` estiver ligado."""
        linhas = await self._todos("SELECT user_id FROM site_preferencias WHERE guild_id = ? AND publico = 0", (guild_id,))  # type: ignore[attr-defined]
        return {int(r["user_id"]) for r in linhas}

    async def voz_ranking(self, guild_id: int, limite: int = 10):
        return await self._todos(  # type: ignore[attr-defined]
            "SELECT user_id, minutos FROM voz_tempo WHERE guild_id = ? AND minutos > 0 ORDER BY minutos DESC, user_id LIMIT ?",
            (guild_id, limite),
        )

    async def voz_minutos_de(self, guild_id: int, user_ids: Iterable[int]) -> dict[int, int]:
        """Minutos em call de várias pessoas de uma vez (quem nunca ficou em call fica de fora). É A fonte do tempo em call: o placar,
        o site e o /fidelidade leem daqui, então os três mostram o mesmo número."""
        ids = list(dict.fromkeys(int(u) for u in user_ids))
        if not ids:
            return {}
        marcas = ",".join("?" * len(ids))
        linhas = await self._todos(  # type: ignore[attr-defined]
            f"SELECT user_id, minutos FROM voz_tempo WHERE guild_id = ? AND user_id IN ({marcas})", (guild_id, *ids)
        )
        return {int(r["user_id"]): int(r["minutos"]) for r in linhas}

    # ------------------------------------------------------------------ nomes (uma consulta só por placar, não uma por linha)
    async def mc_vinculos_por_nomes(self, guild_id: int, nomes: Iterable[str]) -> dict[str, object]:
        """nick normalizado -> vínculo, para vários nicks de uma vez."""
        normas = list(dict.fromkeys(" ".join(str(n).casefold().split()) for n in nomes))
        if not normas:
            return {}
        marcas = ",".join("?" * len(normas))
        linhas = await self._todos(  # type: ignore[attr-defined]
            f"SELECT * FROM mc_vinculos WHERE guild_id = ? AND mc_nome_norm IN ({marcas})", (guild_id, *normas)
        )
        return {str(r["mc_nome_norm"]): r for r in linhas}

    async def mc_vinculos_por_usuarios(self, guild_id: int, user_ids: Iterable[int]) -> dict[int, object]:
        """user_id do Discord -> vínculo, para várias pessoas de uma vez."""
        ids = list(dict.fromkeys(int(u) for u in user_ids))
        if not ids:
            return {}
        marcas = ",".join("?" * len(ids))
        linhas = await self._todos(  # type: ignore[attr-defined]
            f"SELECT * FROM mc_vinculos WHERE guild_id = ? AND user_id IN ({marcas})", (guild_id, *ids)
        )
        return {int(r["user_id"]): r for r in linhas}

    # ------------------------------------------------------------------ jogo
    async def mc_tempo_registrar(self, guild_id: int, nomes: Iterable[tuple[str, str]], agora_s: int | None = None) -> None:
        """`nomes`: (nome normalizado, nome como aparece) de quem está online agora."""
        ts = agora() if agora_s is None else agora_s
        async with self._tx() as conn:  # type: ignore[attr-defined]
            for norm, nome in nomes:
                cur = await conn.execute(
                    "SELECT total_s, sessao_s, maior_s, visto_em FROM mc_tempo WHERE guild_id = ? AND nome_norm = ?", (guild_id, norm)
                )
                linha = await cur.fetchone()
                await cur.close()
                if linha is None:
                    await conn.execute(
                        "INSERT INTO mc_tempo (guild_id, nome_norm, nome, total_s, sessao_s, maior_s, visto_em) VALUES (?, ?, ?, 0, 0, 0, ?)",
                        (guild_id, norm, nome, ts),
                    )
                    continue
                total, sessao, maior, visto = (int(linha[k]) for k in ("total_s", "sessao_s", "maior_s", "visto_em"))
                lacuna = ts - visto
                if 0 <= lacuna <= LACUNA_SESSAO_S:
                    total += lacuna
                    sessao += lacuna
                else:
                    sessao = 0  # sessão nova (ou relógio voltou): não soma o intervalo, que ninguém sabe se a pessoa estava lá
                maior = max(maior, sessao)
                await conn.execute(
                    "UPDATE mc_tempo SET nome = ?, total_s = ?, sessao_s = ?, maior_s = ?, visto_em = ? WHERE guild_id = ? AND nome_norm = ?",
                    (nome, total, sessao, maior, ts, guild_id, norm),
                )

    # ------------------------------------------------------------------ THE THREE CROWNS (rei de cada dimensão)
    async def rei_somar(self, guild_id: int, por_dimensao: Iterable[tuple[str, str, str]], segundos: int) -> None:
        """`por_dimensao`: (dimensão, nome normalizado, nome) de quem está online agora; soma `segundos` a cada um na dimensão em que está."""
        if segundos <= 0:
            return
        async with self._tx() as conn:  # type: ignore[attr-defined]
            for dim, norm, nome in por_dimensao:
                await conn.execute(
                    "INSERT INTO reis_tempo (guild_id, dimensao, nome_norm, nome, segundos) VALUES (?, ?, ?, ?, ?) "
                    "ON CONFLICT (guild_id, dimensao, nome_norm) DO UPDATE SET nome = excluded.nome, segundos = segundos + excluded.segundos",
                    (guild_id, dim, norm, nome, segundos),
                )

    async def rei_topo(self, guild_id: int, dimensao: str, limite: int = 3):
        """Os que mais acumularam tempo numa dimensão (o primeiro é o rei). Desempate: quem chegou ao tempo primeiro (nome)."""
        return await self._todos(  # type: ignore[attr-defined]
            "SELECT nome_norm, nome, segundos FROM reis_tempo WHERE guild_id = ? AND dimensao = ? AND segundos > 0 ORDER BY segundos DESC, nome_norm LIMIT ?",
            (guild_id, dimensao, limite),
        )

    async def mc_nivel_ranking(self, guild_id: int, limite: int = 10):
        """Top jogadores por XP, com nick do Minecraft (via mc_vinculos). Retorna nome e xp."""
        return await self._todos(  # type: ignore[attr-defined]
            "SELECT v.mc_nome AS nome, p.xp "
            "FROM perfis p "
            "JOIN mc_vinculos v ON v.guild_id = p.guild_id AND v.user_id = p.user_id "
            "WHERE p.guild_id = ? AND p.xp > 0 "
            "ORDER BY p.xp DESC, p.user_id LIMIT ?",
            (guild_id, limite),
        )

    async def mc_tempo_ranking(self, guild_id: int, coluna: str, limite: int = 10):
        if coluna not in {"total_s", "maior_s"}:
            raise ValueError("coluna inválida")
        return await self._todos(  # type: ignore[attr-defined]
            f"SELECT nome_norm, nome, total_s, maior_s FROM mc_tempo WHERE guild_id = ? AND {coluna} > 0 ORDER BY {coluna} DESC, nome_norm LIMIT ?",
            (guild_id, limite),
        )

    # ------------------------------------------------------------------ consultas do /info (só leitura)
    async def mc_tempo_posicao(self, guild_id: int, coluna: str, valor: int) -> tuple[int, int]:
        """(posição, total de pessoas no ranking) de quem tem `valor` em `coluna` ('total_s' ou 'maior_s'). Empates dividem a posição."""
        if coluna not in {"total_s", "maior_s"}:
            raise ValueError("coluna inválida")
        linha = await self._um(  # type: ignore[attr-defined]
            f"SELECT COUNT(*) AS total, COALESCE(SUM(CASE WHEN {coluna} > ? THEN 1 ELSE 0 END), 0) AS acima FROM mc_tempo WHERE guild_id = ? AND {coluna} > 0",
            (valor, guild_id),
        )
        return int(linha["acima"]) + 1, int(linha["total"])

    async def mc_tempo_corte(self, guild_id: int, coluna: str, posicao: int) -> int:
        """Valor de quem está na `posicao` (1 = primeiro) do ranking: o que falta bater para entrar no TOP. 0 se ainda não há tanta gente."""
        if coluna not in {"total_s", "maior_s"}:
            raise ValueError("coluna inválida")
        linha = await self._um(  # type: ignore[attr-defined]
            f"SELECT {coluna} AS valor FROM mc_tempo WHERE guild_id = ? AND {coluna} > 0 ORDER BY {coluna} DESC, nome_norm LIMIT 1 OFFSET ?",
            (guild_id, max(0, posicao - 1)),
        )
        return int(linha["valor"]) if linha is not None else 0

    async def voz_posicao(self, guild_id: int, minutos: int) -> tuple[int, int]:
        """(posição, total) no ranking de tempo em call."""
        linha = await self._um(  # type: ignore[attr-defined]
            "SELECT COUNT(*) AS total, COALESCE(SUM(CASE WHEN minutos > ? THEN 1 ELSE 0 END), 0) AS acima FROM voz_tempo WHERE guild_id = ? AND minutos > 0",
            (minutos, guild_id),
        )
        return int(linha["acima"]) + 1, int(linha["total"])

    async def voz_corte(self, guild_id: int, posicao: int) -> int:
        """Minutos de quem está na `posicao` do ranking de call (0 se ainda não há tanta gente)."""
        linha = await self._um(  # type: ignore[attr-defined]
            "SELECT minutos FROM voz_tempo WHERE guild_id = ? AND minutos > 0 ORDER BY minutos DESC, user_id LIMIT 1 OFFSET ?",
            (guild_id, max(0, posicao - 1)),
        )
        return int(linha["minutos"]) if linha is not None else 0
