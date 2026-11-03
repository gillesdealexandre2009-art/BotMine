"""Mixin de `Banco`: sessões do painel do site (login com Discord) e preferências de privacidade.

A sessão é um segredo aleatório guardado só no cookie HttpOnly do navegador; aqui fica apenas o HASH dele (vazamento do banco não dá
acesso a ninguém). Cada sessão tem um token CSRF próprio, exigido em toda ação que muda algo.
"""
from __future__ import annotations

import hashlib
from typing import Any, Optional

from .util import agora


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


class SiteMixin:
    async def sessao_criar(self, token: str, guild_id: int, user_id: int, nome: str, avatar: str, csrf: str, validade_s: int) -> None:
        ts = agora()
        async with self._tx() as conn:  # type: ignore[attr-defined]
            await conn.execute("DELETE FROM site_sessoes WHERE expira_em < ?", (ts,))  # faxina das vencidas
            await conn.execute(
                "INSERT INTO site_sessoes (token_hash, guild_id, user_id, nome, avatar, csrf, criado_em, expira_em, ultimo) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (hash_token(token), guild_id, user_id, nome[:64], avatar[:200], csrf, ts, ts + validade_s, ts),
            )

    async def sessao_obter(self, token: str) -> Optional[Any]:
        if not token or len(token) > 200:
            return None
        return await self._um("SELECT * FROM site_sessoes WHERE token_hash = ? AND expira_em > ?", (hash_token(token), agora()))  # type: ignore[attr-defined]

    async def sessao_tocar(self, token: str) -> None:
        await self._exec("UPDATE site_sessoes SET ultimo = ? WHERE token_hash = ?", (agora(), hash_token(token)))  # type: ignore[attr-defined]

    async def sessao_encerrar(self, token: str) -> None:
        await self._exec("DELETE FROM site_sessoes WHERE token_hash = ?", (hash_token(token),))  # type: ignore[attr-defined]

    async def sessoes_encerrar_de(self, user_id: int) -> int:
        """Sai de todos os aparelhos."""
        return await self._exec("DELETE FROM site_sessoes WHERE user_id = ?", (user_id,))  # type: ignore[attr-defined]

    async def site_publico(self, guild_id: int, user_id: int) -> bool:
        """Perfil público ligado? Padrão: ligado (a pessoa pode desligar)."""
        r = await self._um("SELECT publico FROM site_preferencias WHERE guild_id = ? AND user_id = ?", (guild_id, user_id))  # type: ignore[attr-defined]
        return True if r is None else bool(r["publico"])

    async def site_definir_publico(self, guild_id: int, user_id: int, publico: bool) -> None:
        await self._exec(  # type: ignore[attr-defined]
            "INSERT INTO site_preferencias (guild_id, user_id, publico, atualizado) VALUES (?, ?, ?, ?) "
            "ON CONFLICT (guild_id, user_id) DO UPDATE SET publico = excluded.publico, atualizado = excluded.atualizado",
            (guild_id, user_id, 1 if publico else 0, agora()),
        )

    async def mc_tempo_de(self, guild_id: int, nome: str) -> Optional[Any]:
        norm = " ".join(str(nome).casefold().split())
        return await self._um("SELECT * FROM mc_tempo WHERE guild_id = ? AND nome_norm = ?", (guild_id, norm))  # type: ignore[attr-defined]
