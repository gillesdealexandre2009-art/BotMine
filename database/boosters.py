"""Mixin de `Banco`: Boosters do servidor (quem impulsiona no Discord)."""
from __future__ import annotations

from typing import Any

from .util import agora


class BoostersMixin:
    async def booster_comecou(self, guild_id: int, user_id: int) -> bool:
        """Registra que a pessoa começou a impulsionar. True se o anúncio ainda não tinha saído (só uma vez por período de boost)."""
        ts = agora()
        async with self._tx() as conn:  # type: ignore[attr-defined]
            atual = await self._fetchall(conn, "SELECT ate, avisado FROM boosters WHERE guild_id = ? AND user_id = ?", (guild_id, user_id))  # type: ignore[attr-defined]
            if atual and int(atual[0]["ate"]) == 0:
                return False  # já estava ativo (o evento chegou repetido)
            await conn.execute(
                "INSERT INTO boosters (guild_id, user_id, desde, ate, avisado) VALUES (?, ?, ?, 0, 1) "
                "ON CONFLICT (guild_id, user_id) DO UPDATE SET desde = excluded.desde, ate = 0, avisado = 1",
                (guild_id, user_id, ts),
            )
        return True

    async def booster_acabou(self, guild_id: int, user_id: int) -> None:
        await self._exec("UPDATE boosters SET ate = ? WHERE guild_id = ? AND user_id = ? AND ate = 0", (agora(), guild_id, user_id))  # type: ignore[attr-defined]

    async def boosters_ativos(self, guild_id: int) -> list[Any]:
        return await self._todos("SELECT * FROM boosters WHERE guild_id = ? AND ate = 0 ORDER BY desde", (guild_id,))  # type: ignore[attr-defined]
