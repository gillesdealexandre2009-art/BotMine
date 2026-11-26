"""Mixin de `Banco`: espelho dos duelos (ELO de cada jogador) e do placar de kills PvP.

O JOGO é a fonte da verdade dos dois: ele manda os números dele (evento "placar" da ponte) e aqui só se guarda a cópia, para o /perfil,
os placares do Discord e o site mostrarem exatamente o mesmo que o placar do jogo. Nada é contado aqui."""
from __future__ import annotations

from typing import Any, Optional

from .util import agora


class DuelosAbatesMixin:
    async def duelo_registrar(self, guild_id: int, lado: dict[str, Any]) -> None:
        """Atualiza a foto de um jogador depois de um duelo (rankeado)."""
        norm = " ".join(str(lado["nome"]).casefold().split())
        await self._exec(  # type: ignore[attr-defined]
            "INSERT INTO mc_duelos (guild_id, mc_id, nome, nome_norm, elo, v, d, divisao, atualizado) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?) "
            "ON CONFLICT (guild_id, mc_id) DO UPDATE SET nome = excluded.nome, nome_norm = excluded.nome_norm, elo = excluded.elo, v = excluded.v, "
            "d = excluded.d, divisao = excluded.divisao, atualizado = excluded.atualizado",
            (guild_id, lado["id"], lado["nome"], norm, int(lado["elo"]), int(lado["v"]), int(lado["p"]), lado["div"], agora()),
        )

    async def duelos_ranking(self, guild_id: int, limite: int = 10):
        """Top por ELO da temporada atual do jogo, só de quem já terminou a colocação (igual ao placar do jogo)."""
        temporada = await self.get_config_int(guild_id, "duelos_temporada")  # type: ignore[attr-defined]
        filtro = "AND temporada = ?" if temporada else ""
        return await self._todos(  # type: ignore[attr-defined]
            f"SELECT * FROM mc_duelos WHERE guild_id = ? AND divisao NOT LIKE 'Colocação%' {filtro} ORDER BY elo DESC, nome_norm LIMIT ?",
            (guild_id, temporada, limite) if temporada else (guild_id, limite),
        )

    async def placar_do_jogo(self, guild_id: int, kills: list[dict[str, Any]], duelos: list[dict[str, Any]], temporada: int, inicio: bool) -> None:
        """Aplica um lote do placar que o jogo mandou. `inicio`: começo de uma cópia completa (apaga o placar de kills antigo,
        que era contado pelas mensagens de morte e por isso não batia com o jogo)."""
        ts = agora()
        async with self._tx() as conn:  # type: ignore[attr-defined]
            if inicio:
                await conn.execute("DELETE FROM mc_abates WHERE guild_id = ?", (guild_id,))
            for k in kills:
                norm = " ".join(k["n"].casefold().split())
                await conn.execute("DELETE FROM mc_abates WHERE guild_id = ? AND mc_id = ? AND nome_norm <> ?", (guild_id, k["i"], norm))  # trocou de nick
                await conn.execute(
                    "INSERT INTO mc_abates (guild_id, nome_norm, nome, kills, mortes, atualizado, mc_id, seq_max) VALUES (?, ?, ?, ?, ?, ?, ?, ?) "
                    "ON CONFLICT (guild_id, nome_norm) DO UPDATE SET nome = excluded.nome, kills = excluded.kills, mortes = excluded.mortes, "
                    "atualizado = excluded.atualizado, mc_id = excluded.mc_id, seq_max = excluded.seq_max",
                    (guild_id, norm, k["n"], k["k"], k["m"], ts, k["i"], k["s"]),
                )
            for d in duelos:
                norm = " ".join(d["n"].casefold().split())
                await conn.execute(
                    "INSERT INTO mc_duelos (guild_id, mc_id, nome, nome_norm, elo, v, d, divisao, atualizado, temporada, jogos_temporada) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?) ON CONFLICT (guild_id, mc_id) DO UPDATE SET nome = excluded.nome, "
                    "nome_norm = excluded.nome_norm, elo = excluded.elo, v = excluded.v, d = excluded.d, divisao = excluded.divisao, "
                    "atualizado = excluded.atualizado, temporada = excluded.temporada, jogos_temporada = excluded.jogos_temporada",
                    (guild_id, d["i"], d["n"], norm, d["e"], d["v"], d["d"], d["dv"], ts, temporada, d["j"]),
                )
        if temporada:
            await self.set_config(guild_id, "duelos_temporada", str(temporada))  # type: ignore[attr-defined]

    async def duelo_de_jogador(self, guild_id: int, mc_id: str, nome: str) -> Optional[Any]:
        norm = " ".join(str(nome).casefold().split())
        return await self._um(  # type: ignore[attr-defined]
            "SELECT * FROM mc_duelos WHERE guild_id = ? AND (mc_id = ? OR nome_norm = ?) ORDER BY atualizado DESC LIMIT 1", (guild_id, mc_id, norm)
        )

    async def abate_registrar(self, guild_id: int, matador: str, vitima: str) -> None:
        """(Só para testes e ferramentas.) +1 kill para quem matou e +1 morte PvP para quem morreu. O placar de verdade vem do jogo."""
        ts = agora()
        async with self._tx() as conn:  # type: ignore[attr-defined]
            for nome, campo in ((matador, "kills"), (vitima, "mortes")):
                norm = " ".join(str(nome).casefold().split())
                if not norm:
                    continue
                await conn.execute(
                    f"INSERT INTO mc_abates (guild_id, nome_norm, nome, kills, mortes, atualizado) VALUES (?, ?, ?, ?, ?, ?) "
                    f"ON CONFLICT (guild_id, nome_norm) DO UPDATE SET nome = excluded.nome, {campo} = {campo} + 1, atualizado = excluded.atualizado",
                    (guild_id, norm, str(nome)[:40], 1 if campo == "kills" else 0, 1 if campo == "mortes" else 0, ts),
                )

    async def abates_ranking(self, guild_id: int, limite: int = 10):
        """Top de kills, na mesma ordem do placar do jogo (kills e, no empate, o nome)."""
        return await self._todos(  # type: ignore[attr-defined]
            "SELECT * FROM mc_abates WHERE guild_id = ? AND kills > 0 ORDER BY kills DESC, nome_norm LIMIT ?", (guild_id, limite)
        )

    async def abates_de(self, guild_id: int, nome: str) -> Optional[Any]:
        norm = " ".join(str(nome).casefold().split())
        return await self._um("SELECT * FROM mc_abates WHERE guild_id = ? AND nome_norm = ?", (guild_id, norm))  # type: ignore[attr-defined]

    # ------------------------------------------------------------------ mortes em geral (qualquer causa)
    async def mc_morte_registrar(self, guild_id: int, nome: str, total_jogo: int, causa: str) -> None:
        """Uma morte do jogador. `total_jogo` é o total que o JOGO guarda dele (vale o maior entre ele e a contagem daqui + 1: nunca volta atrás)."""
        import json

        norm = " ".join(str(nome).casefold().split())
        causa = (causa or "outro")[:20]
        async with self._tx() as conn:  # type: ignore[attr-defined]
            linha = await self._fetchone(conn, "SELECT total, causas FROM mc_mortes WHERE guild_id = ? AND nome_norm = ?", (guild_id, norm))  # type: ignore[attr-defined]
            try:
                causas = json.loads(linha["causas"]) if linha else {}
            except ValueError:
                causas = {}
            if not isinstance(causas, dict):
                causas = {}
            causas[causa] = int(causas.get(causa, 0)) + 1
            if len(causas) > 24:  # poucas causas existem; isto é só proteção contra lixo
                causas = dict(sorted(causas.items(), key=lambda kv: -kv[1])[:24])
            total = max(int(total_jogo), (int(linha["total"]) + 1) if linha else 1)
            await conn.execute(
                "INSERT INTO mc_mortes (guild_id, nome_norm, nome, total, causas, ultima_causa, ultima_em) VALUES (?, ?, ?, ?, ?, ?, ?) "
                "ON CONFLICT (guild_id, nome_norm) DO UPDATE SET nome = excluded.nome, total = excluded.total, causas = excluded.causas, "
                "ultima_causa = excluded.ultima_causa, ultima_em = excluded.ultima_em",
                (guild_id, norm, str(nome)[:40], total, json.dumps(causas, ensure_ascii=False), causa, agora()),
            )

    async def mc_mortes_de(self, guild_id: int, nome: str) -> Optional[dict[str, Any]]:
        """{total, comum (causa mais frequente), comum_n, ultima, ultima_em} ou None se o jogador ainda não tem morte registrada."""
        import json

        norm = " ".join(str(nome).casefold().split())
        linha = await self._um("SELECT * FROM mc_mortes WHERE guild_id = ? AND nome_norm = ?", (guild_id, norm))  # type: ignore[attr-defined]
        if not linha:
            return None
        try:
            causas = json.loads(linha["causas"])
        except ValueError:
            causas = {}
        comum, comum_n = ("", 0)
        if isinstance(causas, dict) and causas:
            comum, comum_n = max(causas.items(), key=lambda kv: (kv[1], kv[0]))
        return {"total": int(linha["total"]), "comum": str(comum), "comum_n": int(comum_n), "ultima": str(linha["ultima_causa"]), "ultima_em": int(linha["ultima_em"])}
