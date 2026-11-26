"""Mixin de `Banco`: canal do Instagram (perfil vinculado por membro, posts, curtidas e denúncias)."""
from __future__ import annotations

from typing import Any, Optional

from .util import agora


class InstagramMixin:
    # ------------------------------------------------------------------ perfil vinculado (com aprovação da equipe)
    async def insta_pedir(self, guild_id: int, user_id: int, usuario: str, codigo: str) -> None:
        """Abre um pedido de vínculo (sempre PENDENTE, até trocando de @: o novo @ precisa de nova aprovação). Não trava o @ de ninguém."""
        await self._exec(  # type: ignore[attr-defined]
            "INSERT INTO instagram_vinculos (guild_id, user_id, usuario, criado_em, estado, codigo, decidido_por) VALUES (?, ?, ?, ?, 'pendente', ?, 0) "
            "ON CONFLICT (guild_id, user_id) DO UPDATE SET usuario = excluded.usuario, criado_em = excluded.criado_em, estado = 'pendente', "
            "codigo = excluded.codigo, decidido_por = 0",
            (guild_id, user_id, usuario, agora(), codigo),
        )

    async def insta_vinculo(self, guild_id: int, user_id: int) -> Optional[dict[str, Any]]:
        """{usuario, estado ('pendente' ou 'aprovado'), codigo} ou None."""
        linha = await self._um(  # type: ignore[attr-defined]
            "SELECT usuario, estado, codigo FROM instagram_vinculos WHERE guild_id = ? AND user_id = ?", (guild_id, user_id)
        )
        return dict(linha) if linha else None

    async def insta_decidir(self, guild_id: int, user_id: int, aprovar: bool, por: int) -> str:
        """A equipe decide um pedido. 'ok', 'sem_pedido' (não há pedido pendente) ou 'em_uso' (outra pessoa já tem esse @ aprovado)."""
        async with self._tx() as conn:  # type: ignore[attr-defined]
            pedido = await self._fetchone(  # type: ignore[attr-defined]
                conn, "SELECT usuario FROM instagram_vinculos WHERE guild_id = ? AND user_id = ? AND estado = 'pendente'", (guild_id, user_id)
            )
            if not pedido:
                return "sem_pedido"
            if not aprovar:
                await conn.execute("DELETE FROM instagram_vinculos WHERE guild_id = ? AND user_id = ?", (guild_id, user_id))
                return "ok"
            outro = await self._fetchone(  # type: ignore[attr-defined]
                conn, "SELECT user_id FROM instagram_vinculos WHERE guild_id = ? AND usuario = ? AND estado = 'aprovado' AND user_id <> ?",
                (guild_id, pedido["usuario"], user_id),
            )
            if outro:
                return "em_uso"
            await conn.execute("UPDATE instagram_vinculos SET estado = 'aprovado', decidido_por = ? WHERE guild_id = ? AND user_id = ?", (por, guild_id, user_id))
        return "ok"

    async def insta_desvincular(self, guild_id: int, user_id: int) -> bool:
        return (await self._exec("DELETE FROM instagram_vinculos WHERE guild_id = ? AND user_id = ?", (guild_id, user_id))) > 0  # type: ignore[attr-defined]

    async def insta_usuario(self, guild_id: int, user_id: int) -> Optional[str]:
        """O @ APROVADO da pessoa (ou None: sem vínculo ou ainda pendente). É o único que vale para postar."""
        linha = await self._um("SELECT usuario FROM instagram_vinculos WHERE guild_id = ? AND user_id = ? AND estado = 'aprovado'", (guild_id, user_id))  # type: ignore[attr-defined]
        return str(linha["usuario"]) if linha else None

    # ------------------------------------------------------------------ posts
    async def insta_post_criar(self, guild_id: int, user_id: int, usuario: str, legenda: str, link: str) -> int:
        async with self._tx() as conn:  # type: ignore[attr-defined]
            cur = await conn.execute(
                "INSERT INTO instagram_posts (guild_id, user_id, usuario, legenda, link, criado_em) VALUES (?, ?, ?, ?, ?, ?)",
                (guild_id, user_id, usuario, legenda, link, agora()),
            )
            novo = int(cur.lastrowid or 0)
            await cur.close()
        return novo

    async def insta_post_mensagem(self, post_id: int, canal_id: int, mensagem_id: int) -> None:
        await self._exec("UPDATE instagram_posts SET canal_id = ?, mensagem_id = ? WHERE id = ?", (canal_id, mensagem_id, post_id))  # type: ignore[attr-defined]

    async def insta_post(self, post_id: int) -> Optional[dict[str, Any]]:
        linha = await self._um("SELECT * FROM instagram_posts WHERE id = ?", (post_id,))  # type: ignore[attr-defined]
        return dict(linha) if linha else None

    async def insta_post_estado(self, post_id: int, estado: str, por: int = 0, motivo: str = "") -> bool:
        """Marca o post como 'ativo' ou 'removido'. False se ele já estava no estado pedido (nada a fazer)."""
        if estado not in ("ativo", "removido"):
            return False
        n = await self._exec(  # type: ignore[attr-defined]
            "UPDATE instagram_posts SET estado = ?, removido_por = ?, motivo = ? WHERE id = ? AND estado <> ?",
            (estado, por, motivo[:200], post_id, estado),
        )
        return n > 0

    async def insta_atividade(self, guild_id: int, user_id: int, desde: int) -> tuple[int, int]:
        """(posts ativos desde `desde`, hora do último post) de uma pessoa: base do limite por dia e do intervalo."""
        linha = await self._um(  # type: ignore[attr-defined]
            "SELECT COUNT(CASE WHEN criado_em >= ? THEN 1 END) AS n, COALESCE(MAX(criado_em), 0) AS ultimo FROM instagram_posts WHERE guild_id = ? AND user_id = ?",
            (desde, guild_id, user_id),
        )
        return (int(linha["n"]), int(linha["ultimo"])) if linha else (0, 0)

    async def insta_posts_da_pessoa(self, guild_id: int, user_id: int, limite: int = 5) -> list[dict[str, Any]]:
        linhas = await self._todos(  # type: ignore[attr-defined]
            "SELECT id, canal_id, mensagem_id, legenda, criado_em FROM instagram_posts WHERE guild_id = ? AND user_id = ? AND estado = 'ativo' "
            "ORDER BY id DESC LIMIT ?",
            (guild_id, user_id, limite),
        )
        return [dict(x) for x in linhas]

    # ------------------------------------------------------------------ curtidas e denúncias
    async def insta_curtir(self, post_id: int, user_id: int) -> tuple[bool, int]:
        """Alterna a curtida. Devolve (agora_curtido, total de curtidas)."""
        async with self._tx() as conn:  # type: ignore[attr-defined]
            cur = await conn.execute("DELETE FROM instagram_curtidas WHERE post_id = ? AND user_id = ?", (post_id, user_id))
            tinha = cur.rowcount
            await cur.close()
            if not tinha:
                await conn.execute("INSERT INTO instagram_curtidas (post_id, user_id, criado_em) VALUES (?, ?, ?)", (post_id, user_id, agora()))
            linha = await self._fetchone(conn, "SELECT COUNT(*) AS n FROM instagram_curtidas WHERE post_id = ?", (post_id,))  # type: ignore[attr-defined]
        return (not tinha), int(linha["n"])

    async def insta_curtidas(self, post_id: int) -> int:
        linha = await self._um("SELECT COUNT(*) AS n FROM instagram_curtidas WHERE post_id = ?", (post_id,))  # type: ignore[attr-defined]
        return int(linha["n"]) if linha else 0

    async def insta_denunciar(self, post_id: int, user_id: int) -> Optional[int]:
        """Registra a denúncia (uma por pessoa). Devolve o total de denúncias, ou None se essa pessoa já tinha denunciado."""
        async with self._tx() as conn:  # type: ignore[attr-defined]
            cur = await conn.execute(
                "INSERT OR IGNORE INTO instagram_denuncias (post_id, user_id, criado_em) VALUES (?, ?, ?)", (post_id, user_id, agora())
            )
            novo = cur.rowcount
            await cur.close()
            if not novo:
                return None
            linha = await self._fetchone(conn, "SELECT COUNT(*) AS n FROM instagram_denuncias WHERE post_id = ?", (post_id,))  # type: ignore[attr-defined]
        return int(linha["n"])
