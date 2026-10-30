"""Mixin de `Banco`: controle das DMs de saudade (quem ficou dias sem falar no Discord nem jogar)."""
from __future__ import annotations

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
