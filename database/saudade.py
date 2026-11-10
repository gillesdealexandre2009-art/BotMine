"""Mixin de `Banco`: controle das DMs de saudade (quem ficou dias sem falar no Discord nem jogar)."""
from __future__ import annotations

import json
from typing import Iterable, Optional

from .util import agora


class SaudadeMixin:
    async def saudade_semear(self, guild_id: int, user_ids: Iterable[int], ts: Optional[int] = None) -> None:
        """Quem ainda não tem linha começa a ser contado agora (ninguém recebe DM por um passado que a Kiza não viu)."""
        ts = agora() if ts is None else ts
        linhas = [(guild_id, u, ts) for u in user_ids]
        if not linhas:
            return
        async with self._tx() as conn:  # type: ignore[attr-defined]
            await conn.executemany("INSERT OR IGNORE INTO saudade (guild_id, user_id, msg_em) VALUES (?, ?, ?)", linhas)

    async def saudade_msg(self, guild_id: int, user_id: int, ts: Optional[int] = None) -> None:
        ts = agora() if ts is None else ts
        await self._exec(  # type: ignore[attr-defined]
            "INSERT INTO saudade (guild_id, user_id, msg_em) VALUES (?, ?, ?) "
            "ON CONFLICT (guild_id, user_id) DO UPDATE SET msg_em = MAX(msg_em, excluded.msg_em)",
            (guild_id, user_id, ts),
        )

    async def saudade_linhas(self, guild_id: int):
        return await self._todos("SELECT user_id, msg_em, estagio, enviado_em FROM saudade WHERE guild_id = ? AND optout = 0", (guild_id,))  # type: ignore[attr-defined]

    async def saudade_usuario(self, guild_id: int, user_id: int):
        return await self._um(  # type: ignore[attr-defined]
            "SELECT user_id, msg_em, estagio, enviado_em, optout FROM saudade WHERE guild_id = ? AND user_id = ?", (guild_id, user_id)
        )

    async def saudade_enviada(self, guild_id: int, user_id: int, estagio: int, ts: Optional[int] = None) -> None:
        await self._exec(  # type: ignore[attr-defined]
            "UPDATE saudade SET estagio = ?, enviado_em = ? WHERE guild_id = ? AND user_id = ?",
            (estagio, agora() if ts is None else ts, guild_id, user_id),
        )

    async def saudade_zerar(self, guild_id: int, user_id: int) -> None:
        """A pessoa voltou: se ficar sumida de novo, a contagem recomeça no 10º dia."""
        await self._exec("UPDATE saudade SET estagio = 0 WHERE guild_id = ? AND user_id = ?", (guild_id, user_id))  # type: ignore[attr-defined]

    async def saudade_parar(self, guild_id: int, user_id: int) -> None:
        await self._exec(  # type: ignore[attr-defined]
            "INSERT INTO saudade (guild_id, user_id, msg_em, optout) VALUES (?, ?, ?, 1) "
            "ON CONFLICT (guild_id, user_id) DO UPDATE SET optout = 1",
            (guild_id, user_id, agora()),
        )

    async def saudade_ultimo_jogo(self, guild_id: int) -> dict[int, int]:
        """user_id -> última vez que a conta ligada apareceu online no jogo (só quem vinculou)."""
        linhas = await self._todos(  # type: ignore[attr-defined]
            "SELECT v.user_id AS u, t.visto_em AS v FROM mc_vinculos v "
            "JOIN mc_tempo t ON t.guild_id = v.guild_id AND t.nome_norm = v.mc_nome_norm WHERE v.guild_id = ?",
            (guild_id,),
        )
        return {int(x["u"]): int(x["v"]) for x in linhas}

    # ------------------------------------------------------------------ ciclos de reengajamento (mensagens próprias da Kiza)
    async def ciclo_atual(self, guild_id: int, user_id: int):
        """O ciclo mais recente da pessoa (ou None)."""
        return await self._um(  # type: ignore[attr-defined]
            "SELECT * FROM saudade_ciclo WHERE guild_id = ? AND user_id = ? ORDER BY ciclo DESC LIMIT 1", (guild_id, user_id)
        )

    async def ciclo_abrir(self, guild_id: int, user_id: int, ts: Optional[int] = None) -> Optional[int]:
        """Abre um ciclo novo. Só abre se a pessoa não tiver um ciclo em andamento (ativo/esgotado/respondeu/parado): None se já havia."""
        ts = agora() if ts is None else ts
        async with self._tx() as conn:  # type: ignore[attr-defined]
            atual = await self._fetchone(  # type: ignore[attr-defined]
                conn, "SELECT ciclo, estado FROM saudade_ciclo WHERE guild_id = ? AND user_id = ? ORDER BY ciclo DESC LIMIT 1", (guild_id, user_id)
            )
            if atual is not None and atual["estado"] != "encerrado":
                return None
            novo = (int(atual["ciclo"]) + 1) if atual is not None else 1
            await conn.execute("INSERT INTO saudade_ciclo (guild_id, user_id, ciclo, iniciado_em) VALUES (?, ?, ?, ?)", (guild_id, user_id, novo, ts))
            return novo

    async def ciclo_passo(self, guild_id: int, user_id: int, ciclo: int, esperado: int, texto: str, topico: str, maximo: int, ts: Optional[int] = None) -> bool:
        """Conta UMA mensagem própria ANTES de ela ser enviada (no máximo uma vez: se o bot cair no meio, o passo se perde, nunca se repete).
        Só vale se o ciclo estiver ativo e com exatamente `esperado` mensagens já contadas (duas execuções ao mesmo tempo: só uma passa).
        Ao chegar no máximo, o ciclo vira 'esgotado'. Devolve se contou."""
        ts = agora() if ts is None else ts
        async with self._tx() as conn:  # type: ignore[attr-defined]
            linha = await self._fetchone(  # type: ignore[attr-defined]
                conn, "SELECT estado, proprias, mensagens, topicos FROM saudade_ciclo WHERE guild_id = ? AND user_id = ? AND ciclo = ?", (guild_id, user_id, ciclo)
            )
            if linha is None or linha["estado"] != "ativo" or int(linha["proprias"]) != esperado or esperado >= maximo:
                return False
            mensagens = json.loads(linha["mensagens"]) + [texto[:900]]
            topicos = json.loads(linha["topicos"]) + [topico]
            novo = esperado + 1
            estado = "esgotado" if novo >= maximo else "ativo"
            await conn.execute(
                "UPDATE saudade_ciclo SET proprias = ?, estado = ?, ultimo_envio_em = ?, retorno_em = 0, falhas_ia = 0, "
                "exaustao_em = CASE WHEN ? = 'esgotado' THEN ? ELSE exaustao_em END, mensagens = ?, topicos = ? "
                "WHERE guild_id = ? AND user_id = ? AND ciclo = ?",
                (novo, estado, ts, estado, ts, json.dumps(mensagens, ensure_ascii=False), json.dumps(topicos, ensure_ascii=False), guild_id, user_id, ciclo),
            )
            return True

    async def ciclo_desfazer(self, guild_id: int, user_id: int, ciclo: int, contado: int, envio_anterior: int) -> bool:
        """A DM não saiu (falha da API antes de qualquer balão): devolve o passo contado. Só desfaz o ÚLTIMO passo (`contado` = proprias atual)."""
        async with self._tx() as conn:  # type: ignore[attr-defined]
            linha = await self._fetchone(  # type: ignore[attr-defined]
                conn, "SELECT proprias, mensagens, topicos FROM saudade_ciclo WHERE guild_id = ? AND user_id = ? AND ciclo = ?", (guild_id, user_id, ciclo)
            )
            if linha is None or int(linha["proprias"]) != contado or contado <= 0:
                return False
            mensagens = json.loads(linha["mensagens"])[:-1]
            topicos = json.loads(linha["topicos"])[:-1]
            await conn.execute(
                "UPDATE saudade_ciclo SET proprias = ?, estado = 'ativo', ultimo_envio_em = ?, exaustao_em = 0, mensagens = ?, topicos = ? "
                "WHERE guild_id = ? AND user_id = ? AND ciclo = ?",
                (contado - 1, envio_anterior, json.dumps(mensagens, ensure_ascii=False), json.dumps(topicos, ensure_ascii=False), guild_id, user_id, ciclo),
            )
            return True

    async def ciclo_falha_ia(self, guild_id: int, user_id: int, ciclo: int) -> int:
        """O cérebro não conseguiu escrever (fora do ar, teto de gasto, texto reprovado). Devolve quantas falhas seguidas há."""
        async with self._tx() as conn:  # type: ignore[attr-defined]
            await conn.execute("UPDATE saudade_ciclo SET falhas_ia = falhas_ia + 1 WHERE guild_id = ? AND user_id = ? AND ciclo = ?", (guild_id, user_id, ciclo))
            linha = await self._fetchone(conn, "SELECT falhas_ia FROM saudade_ciclo WHERE guild_id = ? AND user_id = ? AND ciclo = ?", (guild_id, user_id, ciclo))  # type: ignore[attr-defined]
        return int(linha["falhas_ia"]) if linha is not None else 0

    async def ciclo_pronta(self, guild_id: int, user_id: int, ciclo: int, texto: str, esperado: int, ts: Optional[int] = None) -> bool:
        """Registra uma frase PRONTA mandada no lugar de uma mensagem própria (sem gastar as 10). `esperado` = prontas já contadas (trava dupla)."""
        ts = agora() if ts is None else ts
        async with self._tx() as conn:  # type: ignore[attr-defined]
            linha = await self._fetchone(  # type: ignore[attr-defined]
                conn, "SELECT estado, prontas, mensagens FROM saudade_ciclo WHERE guild_id = ? AND user_id = ? AND ciclo = ?", (guild_id, user_id, ciclo)
            )
            if linha is None or linha["estado"] != "ativo" or int(linha["prontas"]) != esperado:
                return False
            mensagens = json.loads(linha["mensagens"]) + ["[pronta] " + texto[:880]]
            await conn.execute(
                "UPDATE saudade_ciclo SET prontas = prontas + 1, falhas_ia = 0, ultimo_envio_em = ?, retorno_em = 0, mensagens = ? WHERE guild_id = ? AND user_id = ? AND ciclo = ?",
                (ts, json.dumps(mensagens, ensure_ascii=False), guild_id, user_id, ciclo),
            )
            return True

    async def ciclo_marcar_retorno(self, guild_id: int, user_id: int, ciclo: int, ts: int) -> None:
        """A pessoa voltou a aparecer: guarda quando começou a voltar (só a primeira vez depois do último envio)."""
        await self._exec(  # type: ignore[attr-defined]
            "UPDATE saudade_ciclo SET retorno_em = ? WHERE guild_id = ? AND user_id = ? AND ciclo = ? AND retorno_em = 0", (ts, guild_id, user_id, ciclo)
        )

    async def ciclo_fechar(self, guild_id: int, user_id: int, ciclo: int, estado: str, motivo: str = "", retorno_em: int = 0) -> bool:
        """ativo/esgotado -> respondeu | parado | encerrado (e 'esgotado/respondeu/parado' -> encerrado quando a pessoa fica ativa de verdade)."""
        if estado not in ("respondeu", "parado", "encerrado"):
            return False
        permitidos = ("ativo", "esgotado") if estado != "encerrado" else ("ativo", "esgotado", "respondeu", "parado")
        async with self._tx() as conn:  # type: ignore[attr-defined]
            cur = await conn.execute(
                f"UPDATE saudade_ciclo SET estado = ?, motivo = ?, retorno_em = CASE WHEN ? > 0 THEN ? ELSE retorno_em END "
                f"WHERE guild_id = ? AND user_id = ? AND ciclo = ? AND estado IN ({','.join('?' * len(permitidos))})",
                (estado, motivo[:40], retorno_em, retorno_em, guild_id, user_id, ciclo, *permitidos),
            )
            ok = cur.rowcount > 0
            await cur.close()
        return ok
