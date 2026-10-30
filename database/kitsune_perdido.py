"""Mixin de `Banco`: Kitsune perdido por banimento com provas (sem revogação e sem devolução do pagamento)."""
from __future__ import annotations

from typing import Optional

from .util import agora


class KitsunePerdidoMixin:
    async def kitsune_perdido_marcar(
        self, guild_id: int, user_id: int, caso_numero: int, aplicado_por: int, motivo: str, prova: str
    ) -> None:
        """Marca a perda de forma permanente. Se já havia (mesmo liberada), vale a marca mais nova."""
        await self._exec(  # type: ignore[attr-defined]
            "INSERT INTO kitsune_perdido (guild_id, user_id, caso_numero, aplicado_por, motivo, prova, criado_em) VALUES (?, ?, ?, ?, ?, ?, ?) "
            "ON CONFLICT (guild_id, user_id) DO UPDATE SET caso_numero = excluded.caso_numero, aplicado_por = excluded.aplicado_por, "
            "motivo = excluded.motivo, prova = excluded.prova, criado_em = excluded.criado_em, liberado_em = NULL, liberado_por = NULL, liberado_motivo = NULL",
            (guild_id, user_id, caso_numero, aplicado_por, motivo, prova, agora()),
        )

    async def kitsune_perdido_de(self, guild_id: int, user_id: int):
        """A marca ATIVA da pessoa (None se nunca perdeu ou se a staff liberou)."""
        return await self._um(  # type: ignore[attr-defined]
            "SELECT * FROM kitsune_perdido WHERE guild_id = ? AND user_id = ? AND liberado_em IS NULL", (guild_id, user_id)
        )

    async def kitsune_perdido_registro(self, guild_id: int, user_id: int):
        """A linha inteira, inclusive liberada (para a staff conferir o histórico)."""
        return await self._um("SELECT * FROM kitsune_perdido WHERE guild_id = ? AND user_id = ?", (guild_id, user_id))  # type: ignore[attr-defined]

    async def kitsune_perdido_liberar(self, guild_id: int, user_id: int, por: int, motivo: str) -> bool:
        """Libera a pessoa para voltar a ter Kitsune (excepcional). False se não havia marca ativa."""
        n = await self._exec(  # type: ignore[attr-defined]
            "UPDATE kitsune_perdido SET liberado_em = ?, liberado_por = ?, liberado_motivo = ? "
            "WHERE guild_id = ? AND user_id = ? AND liberado_em IS NULL",
            (agora(), por, motivo, guild_id, user_id),
        )
        return bool(n)

    async def kitsune_perdido_lista(self, guild_id: int, limite: int = 25):
        return await self._todos(  # type: ignore[attr-defined]
            "SELECT * FROM kitsune_perdido WHERE guild_id = ? AND liberado_em IS NULL ORDER BY criado_em DESC LIMIT ?", (guild_id, limite)
        )
