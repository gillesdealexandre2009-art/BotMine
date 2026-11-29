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
        """{usuario, estado ('pendente' ou 'aprovado'), codigo, criado_em} ou None."""
        linha = await self._um(  # type: ignore[attr-defined]
            "SELECT usuario, estado, codigo, criado_em FROM instagram_vinculos WHERE guild_id = ? AND user_id = ?", (guild_id, user_id)
        )
        return dict(linha) if linha else None

    async def insta_pendentes(self, guild_id: int, limite: int = 10) -> list[dict[str, Any]]:
        """Pedidos esperando a equipe (os mais antigos primeiro): {user_id, usuario, codigo, criado_em}."""
        linhas = await self._todos(  # type: ignore[attr-defined]
            "SELECT user_id, usuario, codigo, criado_em FROM instagram_vinculos WHERE guild_id = ? AND estado = 'pendente' ORDER BY criado_em ASC LIMIT ?",
            (guild_id, limite),
        )
        return [dict(x) for x in linhas]

    async def insta_arroba_em_uso(self, guild_id: int, usuario: str, user_id: int) -> bool:
        """True se OUTRA pessoa já tem esse @ aprovado neste servidor."""
        linha = await self._um(  # type: ignore[attr-defined]
            "SELECT 1 AS x FROM instagram_vinculos WHERE guild_id = ? AND usuario = ? AND estado = 'aprovado' AND user_id <> ?", (guild_id, usuario, user_id)
        )
        return linha is not None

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
    async def insta_post_criar(self, guild_id: int, user_id: int, usuario: str, legenda: str, link: str, ig_media_id: str = "") -> int:
        """Cria o post. `ig_media_id` (só nos automáticos) é único por servidor: a mesma mídia nunca é repostada duas vezes (levanta IntegrityError)."""
        async with self._tx() as conn:  # type: ignore[attr-defined]
            cur = await conn.execute(
                "INSERT INTO instagram_posts (guild_id, user_id, usuario, legenda, link, criado_em, ig_media_id) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (guild_id, user_id, usuario, legenda, link, agora(), ig_media_id),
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

    # ------------------------------------------------------------------ conexão oficial (OAuth) e posts automáticos
    async def insta_oauth_criar(self, state: str, guild_id: int, user_id: int) -> None:
        """Guarda um pedido de conexão (e apaga os velhos). O state é de uso único."""
        await self._exec("DELETE FROM instagram_oauth WHERE criado_em < ?", (agora() - 3600,))  # type: ignore[attr-defined]
        await self._exec("INSERT OR REPLACE INTO instagram_oauth (state, guild_id, user_id, criado_em) VALUES (?, ?, ?, ?)", (state, guild_id, user_id, agora()))  # type: ignore[attr-defined]

    async def insta_oauth_ler(self, state: str, validade_s: int = 900) -> Optional[tuple[int, int]]:
        """(guild_id, user_id) se o state existe e não venceu; não consome."""
        linha = await self._um("SELECT guild_id, user_id, criado_em FROM instagram_oauth WHERE state = ?", (state,))  # type: ignore[attr-defined]
        if not linha or agora() - int(linha["criado_em"]) > validade_s:
            return None
        return int(linha["guild_id"]), int(linha["user_id"])

    async def insta_oauth_consumir(self, state: str, validade_s: int = 900) -> Optional[tuple[int, int]]:
        """Como `insta_oauth_ler`, mas apaga: o mesmo state não vale duas vezes."""
        async with self._tx() as conn:  # type: ignore[attr-defined]
            linha = await self._fetchone(conn, "SELECT guild_id, user_id, criado_em FROM instagram_oauth WHERE state = ?", (state,))  # type: ignore[attr-defined]
            if not linha:
                return None
            await conn.execute("DELETE FROM instagram_oauth WHERE state = ?", (state,))
        if agora() - int(linha["criado_em"]) > validade_s:
            return None
        return int(linha["guild_id"]), int(linha["user_id"])

    async def insta_conta_conectar(
        self, guild_id: int, user_id: int, ig_user_id: str, usuario: str, tipo: str, token_cifrado: str, expira_em: int, ultimo_ts: int
    ) -> str:
        """Salva a conta conectada E aprova o vínculo (quem autorizou no Instagram provou que o perfil é dele). 'ok', ou:
        'em_uso' = outra pessoa já tem esse @ aprovado; 'ig_em_uso' = essa conta do Instagram já está conectada a outra pessoa."""
        agora_s = agora()
        async with self._tx() as conn:  # type: ignore[attr-defined]
            outro_ig = await self._fetchone(  # type: ignore[attr-defined]
                conn, "SELECT user_id FROM instagram_contas WHERE guild_id = ? AND ig_user_id = ? AND user_id <> ?", (guild_id, ig_user_id, user_id)
            )
            if outro_ig:
                return "ig_em_uso"
            outro = await self._fetchone(  # type: ignore[attr-defined]
                conn, "SELECT user_id FROM instagram_vinculos WHERE guild_id = ? AND usuario = ? AND estado = 'aprovado' AND user_id <> ?", (guild_id, usuario, user_id)
            )
            if outro:
                return "em_uso"
            await conn.execute(
                "INSERT INTO instagram_vinculos (guild_id, user_id, usuario, criado_em, estado, codigo, decidido_por) VALUES (?, ?, ?, ?, 'aprovado', '', 0) "
                "ON CONFLICT (guild_id, user_id) DO UPDATE SET usuario = excluded.usuario, criado_em = excluded.criado_em, estado = 'aprovado', codigo = '', decidido_por = 0",
                (guild_id, user_id, usuario, agora_s),
            )
            await conn.execute(
                "INSERT INTO instagram_contas (guild_id, user_id, ig_user_id, usuario, tipo, token, token_expira, token_renovado, auto, ultimo_ts, falhas, erro, conectada_em) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, 1, ?, 0, '', ?) "
                "ON CONFLICT (guild_id, user_id) DO UPDATE SET ig_user_id = excluded.ig_user_id, usuario = excluded.usuario, tipo = excluded.tipo, token = excluded.token, "
                "token_expira = excluded.token_expira, token_renovado = excluded.token_renovado, ultimo_ts = excluded.ultimo_ts, falhas = 0, erro = '', conectada_em = excluded.conectada_em",
                (guild_id, user_id, ig_user_id, usuario, tipo, token_cifrado, expira_em, agora_s, ultimo_ts, agora_s),
            )
        return "ok"

    async def insta_conta(self, guild_id: int, user_id: int) -> Optional[dict[str, Any]]:
        linha = await self._um("SELECT * FROM instagram_contas WHERE guild_id = ? AND user_id = ?", (guild_id, user_id))  # type: ignore[attr-defined]
        return dict(linha) if linha else None

    async def insta_contas_para_olhar(self, limite: int = 200) -> list[dict[str, Any]]:
        """Contas com o repost automático ligado e sem muitas falhas seguidas (3 falhas = pausa até a pessoa conectar de novo)."""
        linhas = await self._todos("SELECT * FROM instagram_contas WHERE auto = 1 AND falhas < 3 ORDER BY ultimo_ts DESC LIMIT ?", (limite,))  # type: ignore[attr-defined]
        return [dict(x) for x in linhas]

    async def insta_contas_para_renovar(self, ate_expira: int) -> list[dict[str, Any]]:
        linhas = await self._todos("SELECT * FROM instagram_contas WHERE token_expira < ? AND falhas < 3", (ate_expira,))  # type: ignore[attr-defined]
        return [dict(x) for x in linhas]

    async def insta_conta_token(self, guild_id: int, user_id: int, token_cifrado: str, expira_em: int) -> None:
        await self._exec(  # type: ignore[attr-defined]
            "UPDATE instagram_contas SET token = ?, token_expira = ?, token_renovado = ?, falhas = 0, erro = '' WHERE guild_id = ? AND user_id = ?",
            (token_cifrado, expira_em, agora(), guild_id, user_id),
        )

    async def insta_conta_ultimo(self, guild_id: int, user_id: int, ts: int) -> None:
        await self._exec("UPDATE instagram_contas SET ultimo_ts = MAX(ultimo_ts, ?), falhas = 0, erro = '' WHERE guild_id = ? AND user_id = ?", (ts, guild_id, user_id))  # type: ignore[attr-defined]

    async def insta_conta_falhou(self, guild_id: int, user_id: int, motivo: str, definitiva: bool = False) -> int:
        """Conta uma falha (3 seguidas pausam a conta). `definitiva` (token vencido ou revogado) pausa na hora. Devolve o total de falhas."""
        await self._exec(  # type: ignore[attr-defined]
            "UPDATE instagram_contas SET falhas = CASE WHEN ? THEN 3 ELSE falhas + 1 END, erro = ? WHERE guild_id = ? AND user_id = ?",
            (1 if definitiva else 0, motivo[:120], guild_id, user_id),
        )
        linha = await self._um("SELECT falhas FROM instagram_contas WHERE guild_id = ? AND user_id = ?", (guild_id, user_id))  # type: ignore[attr-defined]
        return int(linha["falhas"]) if linha else 0

    async def insta_conta_auto(self, guild_id: int, user_id: int, ligado: bool) -> bool:
        return (await self._exec("UPDATE instagram_contas SET auto = ? WHERE guild_id = ? AND user_id = ?", (1 if ligado else 0, guild_id, user_id))) > 0  # type: ignore[attr-defined]

    async def insta_conta_desconectar(self, guild_id: int, user_id: int) -> bool:
        """Apaga a conta e o token (o vínculo aprovado continua: a pessoa ainda pode postar pelo Discord)."""
        return (await self._exec("DELETE FROM instagram_contas WHERE guild_id = ? AND user_id = ?", (guild_id, user_id))) > 0  # type: ignore[attr-defined]

    async def insta_midias_ja_postadas(self, guild_id: int, ids: list[str]) -> set[str]:
        if not ids:
            return set()
        marcas = ",".join("?" for _ in ids)
        linhas = await self._todos(f"SELECT ig_media_id FROM instagram_posts WHERE guild_id = ? AND ig_media_id IN ({marcas})", (guild_id, *ids))  # type: ignore[attr-defined]
        return {str(x["ig_media_id"]) for x in linhas}
