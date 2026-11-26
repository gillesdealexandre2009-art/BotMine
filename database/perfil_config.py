"""Mixin de `Banco`: configuração do /perfil de cada pessoa (frase, mostrar o Instagram, mostrar o tempo de jogo)."""
from __future__ import annotations

from typing import Any, Optional

from .util import agora

PADRAO = {"bio": "", "mostrar_instagram": 1, "mostrar_jogo": 1}


class PerfilConfigMixin:
    async def perfil_config_obter(self, guild_id: int, user_id: int) -> dict[str, Any]:
        """{bio, mostrar_instagram, mostrar_jogo}; quem nunca configurou tem o padrão (frase vazia, tudo à mostra)."""
        linha = await self._um(  # type: ignore[attr-defined]
            "SELECT bio, mostrar_instagram, mostrar_jogo FROM perfil_config WHERE guild_id = ? AND user_id = ?", (guild_id, user_id)
        )
        if not linha:
            return dict(PADRAO)
        return {"bio": str(linha["bio"]), "mostrar_instagram": int(linha["mostrar_instagram"]), "mostrar_jogo": int(linha["mostrar_jogo"])}

    async def perfil_config_definir(
        self, guild_id: int, user_id: int, *, bio: Optional[str] = None, mostrar_instagram: Optional[bool] = None, mostrar_jogo: Optional[bool] = None
    ) -> dict[str, Any]:
        """Muda só o que veio (None = não mexe) e devolve a configuração nova."""
        atual = await self.perfil_config_obter(guild_id, user_id)  # type: ignore[attr-defined]
        if bio is not None:
            atual["bio"] = bio[:100]
        if mostrar_instagram is not None:
            atual["mostrar_instagram"] = 1 if mostrar_instagram else 0
        if mostrar_jogo is not None:
            atual["mostrar_jogo"] = 1 if mostrar_jogo else 0
        await self._exec(  # type: ignore[attr-defined]
            "INSERT INTO perfil_config (guild_id, user_id, bio, mostrar_instagram, mostrar_jogo, atualizado_em) VALUES (?, ?, ?, ?, ?, ?) "
            "ON CONFLICT (guild_id, user_id) DO UPDATE SET bio = excluded.bio, mostrar_instagram = excluded.mostrar_instagram, "
            "mostrar_jogo = excluded.mostrar_jogo, atualizado_em = excluded.atualizado_em",
            (guild_id, user_id, atual["bio"], atual["mostrar_instagram"], atual["mostrar_jogo"], agora()),
        )
        return atual
