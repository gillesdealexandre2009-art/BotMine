"""Mixin de `Banco`: bônus de pings no /daily (Discord e Minecraft). Cada pessoa ganha o bônus UMA vez por origem e por dia."""
from __future__ import annotations

from typing import Optional

from .util import agora


class PingsMixin:
    async def ping_bonus_aplicar(
        self, guild_id: int, user_id: int, origem: str, dia: str, pings: int, caudas: int, xp: int
    ) -> Optional[dict[str, int]]:
        """Registra o bônus do dia e credita Caudas e XP na mesma transação.

        `origem` é 'dc' (/daily do Discord) ou 'mc' (diária do jogo). Devolve {saldo, xp_antes, xp_depois}, ou None se esse
        dia já tinha sido pago para essa pessoa e origem (idempotente: reenvio do jogo ou clique duplo não paga duas vezes).
        """
        if origem not in ("dc", "mc") or pings <= 0 or caudas < 0 or xp < 0:
            return None
        async with self._tx() as conn:  # type: ignore[attr-defined]
            cur = await conn.execute(
                "INSERT OR IGNORE INTO ping_bonus (guild_id, user_id, origem, dia, pings, caudas, xp, criado_em) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (guild_id, user_id, origem, dia, pings, caudas, xp, agora()),
            )
            novo = cur.rowcount
            await cur.close()
            if not novo:
                return None
            saldo = await self._mov(conn, guild_id, user_id, caudas, "ping_bonus", f"{origem}:{dia}")  # type: ignore[attr-defined]
            linha = await self._fetchone(conn, "SELECT xp FROM perfis WHERE guild_id = ? AND user_id = ?", (guild_id, user_id))  # type: ignore[attr-defined]
            antes = int(linha["xp"])
            depois = antes + xp
            if xp:
                await conn.execute("UPDATE perfis SET xp = ? WHERE guild_id = ? AND user_id = ?", (depois, guild_id, user_id))
            return {"saldo": int(saldo or 0), "xp_antes": antes, "xp_depois": depois}

    async def ping_bonus_total(self, guild_id: int, user_id: int) -> tuple[int, int]:
        """(Caudas, XP) que os pings já renderam para a pessoa, desde sempre."""
        linha = await self._um(  # type: ignore[attr-defined]
            "SELECT COALESCE(SUM(caudas), 0) AS c, COALESCE(SUM(xp), 0) AS x FROM ping_bonus WHERE guild_id = ? AND user_id = ?",
            (guild_id, user_id),
        )
        return (int(linha["c"]), int(linha["x"])) if linha else (0, 0)
