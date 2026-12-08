"""Mixin de `Banco`: vídeos compartilhados no canal de publicações (Criadores da VULPUS).

`criadores_videos` guarda cada vídeo aprovado: quem postou, a plataforma, a chave do link (para nunca entrar duas vezes) e o título.
Os cargos de criador saem daqui (plataformas distintas da pessoa)."""
from __future__ import annotations

from typing import Any, Optional

from .util import agora


class CriadoresMixin:
    async def criador_video_existe(self, guild_id: int, chave: str) -> bool:
        linha = await self._um(  # type: ignore[attr-defined]
            "SELECT 1 AS x FROM criadores_videos WHERE guild_id = ? AND chave = ?", (guild_id, chave)
        )
        return linha is not None

    async def criador_registrar(self, guild_id: int, user_id: int, plataforma: str, chave: str, url: str, titulo: str, baixado: bool, ts: Optional[int] = None) -> bool:
        """Guarda o vídeo aprovado. False se esse link já estava registrado (a mesma chave não entra duas vezes)."""
        async with self._tx() as conn:  # type: ignore[attr-defined]
            cur = await conn.execute(
                "INSERT OR IGNORE INTO criadores_videos (guild_id, chave, user_id, plataforma, url, titulo, baixado, criado_em) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (guild_id, chave, user_id, plataforma, url[:500], titulo[:200], 1 if baixado else 0, agora() if ts is None else ts),
            )
            novo = cur.rowcount == 1
            await cur.close()
            return novo

    async def criador_baixado(self, guild_id: int, chave: str) -> None:
        await self._exec("UPDATE criadores_videos SET baixado = 1 WHERE guild_id = ? AND chave = ?", (guild_id, chave))  # type: ignore[attr-defined]

    async def criador_desfazer(self, guild_id: int, chave: str) -> None:
        await self._exec("DELETE FROM criadores_videos WHERE guild_id = ? AND chave = ?", (guild_id, chave))  # type: ignore[attr-defined]

    async def criador_plataformas(self, guild_id: int, user_id: int) -> set[str]:
        linhas = await self._todos(  # type: ignore[attr-defined]
            "SELECT DISTINCT plataforma FROM criadores_videos WHERE guild_id = ? AND user_id = ?", (guild_id, user_id)
        )
        return {r["plataforma"] for r in linhas}

    async def criador_videos(self, guild_id: int, user_id: int, limite: int = 8) -> list[Any]:
        return list(
            await self._todos(  # type: ignore[attr-defined]
                "SELECT plataforma, url, titulo, baixado, criado_em FROM criadores_videos WHERE guild_id = ? AND user_id = ? ORDER BY criado_em DESC, rowid DESC LIMIT ?",
                (guild_id, user_id, limite),
            )
        )

    async def criador_contagem(self, guild_id: int) -> dict[str, int]:
        """Vídeos aprovados por plataforma (para o painel de quem aprova)."""
        linhas = await self._todos("SELECT plataforma, COUNT(*) AS n FROM criadores_videos WHERE guild_id = ? GROUP BY plataforma", (guild_id,))  # type: ignore[attr-defined]
        return {r["plataforma"]: int(r["n"]) for r in linhas}
