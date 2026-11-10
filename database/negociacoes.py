"""Banco da Kiza: anúncios do #negociações (só o registro para limites e fechamento; nada de dinheiro). Mixin de `Banco`."""
from __future__ import annotations

from typing import Optional

from .util import agora


class NegociacoesMixin:
    async def neg_registrar(self, thread_id: int, guild_id: int, autor_id: int, tipo: str, titulo: str, estado: str = "aberto") -> bool:
        """Registra o anúncio (a thread é a chave: registrar de novo não duplica). Devolve se criou."""
        async with self._tx() as conn:  # type: ignore[attr-defined]
            cur = await conn.execute(
                "INSERT OR IGNORE INTO negociacoes (thread_id, guild_id, autor_id, tipo, titulo, estado, criado_em) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (thread_id, guild_id, autor_id, tipo, titulo[:100], estado, agora()),
            )
            ok = cur.rowcount > 0
            await cur.close()
        return ok

    async def neg_tentar_registrar(self, thread_id: int, guild_id: int, autor_id: int, tipo: str, titulo: str, checar=None) -> tuple[Optional[str], bool]:
        """Confere o limite E registra na MESMA transação (dois anúncios ao mesmo tempo não passam juntos pela checagem).
        `checar(abertos, ultimo_ts)` devolve a mensagem de recusa ou None. Devolve (aviso, criou): com aviso o anúncio fica 'recusado'."""
        async with self._tx() as conn:  # type: ignore[attr-defined]
            if await self._fetchone(conn, "SELECT 1 AS x FROM negociacoes WHERE thread_id = ?", (thread_id,)) is not None:  # type: ignore[attr-defined]
                return None, False
            aviso: Optional[str] = None
            if checar is not None:
                n = await self._fetchone(  # type: ignore[attr-defined]
                    conn, "SELECT COUNT(*) AS n FROM negociacoes WHERE guild_id = ? AND autor_id = ? AND estado = 'aberto' AND thread_id != ?", (guild_id, autor_id, thread_id)
                )
                u = await self._fetchone(  # type: ignore[attr-defined]
                    conn, "SELECT MAX(criado_em) AS t FROM negociacoes WHERE guild_id = ? AND autor_id = ? AND estado != 'recusado' AND thread_id != ?", (guild_id, autor_id, thread_id)
                )
                aviso = checar(int(n["n"]), int(u["t"]) if u is not None and u["t"] is not None else None)
            await conn.execute(
                "INSERT OR IGNORE INTO negociacoes (thread_id, guild_id, autor_id, tipo, titulo, estado, criado_em) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (thread_id, guild_id, autor_id, tipo, titulo[:100], "recusado" if aviso else "aberto", agora()),
            )
        return aviso, True

    async def neg_obter(self, thread_id: int):
        return await self._um("SELECT * FROM negociacoes WHERE thread_id = ?", (thread_id,))  # type: ignore[attr-defined]

    async def neg_contar_abertos(self, guild_id: int, autor_id: int, excluir_thread: int = 0) -> int:
        linha = await self._um(  # type: ignore[attr-defined]
            "SELECT COUNT(*) AS n FROM negociacoes WHERE guild_id = ? AND autor_id = ? AND estado = 'aberto' AND thread_id != ?", (guild_id, autor_id, excluir_thread)
        )
        return int(linha["n"]) if linha is not None else 0

    async def neg_ultimo_anuncio(self, guild_id: int, autor_id: int, excluir_thread: int = 0) -> Optional[int]:
        """Quando a pessoa anunciou pela última vez (anúncios recusados não contam), sem contar `excluir_thread`."""
        linha = await self._um(  # type: ignore[attr-defined]
            "SELECT MAX(criado_em) AS t FROM negociacoes WHERE guild_id = ? AND autor_id = ? AND estado != 'recusado' AND thread_id != ?", (guild_id, autor_id, excluir_thread)
        )
        return int(linha["t"]) if linha is not None and linha["t"] is not None else None

    async def neg_encerrar(self, thread_id: int, estado: str, por: int = 0) -> bool:
        """aberto -> fechado | arquivado | removido, uma vez só (dois cliques ao mesmo tempo: só um vence). Devolve se mudou."""
        if estado not in ("fechado", "arquivado", "removido"):
            return False
        async with self._tx() as conn:  # type: ignore[attr-defined]
            cur = await conn.execute(
                "UPDATE negociacoes SET estado = ?, fechado_por = ?, fechado_em = ? WHERE thread_id = ? AND estado = 'aberto'", (estado, por, agora(), thread_id)
            )
            ok = cur.rowcount > 0
            await cur.close()
        return ok

    async def neg_desfazer_encerramento(self, thread_id: int, estado: str) -> bool:
        """Volta para 'aberto' um anúncio que acabou de ser marcado (fechado/arquivado) mas que o Discord não deixou trancar."""
        if estado not in ("fechado", "arquivado"):
            return False
        async with self._tx() as conn:  # type: ignore[attr-defined]
            cur = await conn.execute(
                "UPDATE negociacoes SET estado = 'aberto', fechado_por = 0, fechado_em = 0 WHERE thread_id = ? AND estado = ?", (thread_id, estado)
            )
            ok = cur.rowcount > 0
            await cur.close()
        return ok

    async def neg_reabrir(self, thread_id: int, max_abertos: int = 0) -> str:
        """Anúncio arquivado pela rotina que alguém voltou a usar: 'reaberto', 'limite' (a pessoa já tem o máximo de abertos) ou 'nao_arquivado'.
        A conferência do limite e a troca de estado são uma coisa só."""
        async with self._tx() as conn:  # type: ignore[attr-defined]
            linha = await self._fetchone(conn, "SELECT * FROM negociacoes WHERE thread_id = ?", (thread_id,))  # type: ignore[attr-defined]
            if linha is None or linha["estado"] != "arquivado":
                return "nao_arquivado"
            if max_abertos:
                n = await self._fetchone(  # type: ignore[attr-defined]
                    conn, "SELECT COUNT(*) AS n FROM negociacoes WHERE guild_id = ? AND autor_id = ? AND estado = 'aberto' AND thread_id != ?", (linha["guild_id"], linha["autor_id"], thread_id)
                )
                if int(n["n"]) >= max_abertos:
                    return "limite"
            await conn.execute("UPDATE negociacoes SET estado = 'aberto', fechado_por = 0, fechado_em = 0 WHERE thread_id = ? AND estado = 'arquivado'", (thread_id,))
        return "reaberto"

    async def neg_antigos(self, guild_id: int, antes_de: int, depois_de: int = 0, limite: int = 100):
        """Abertos criados antes de `antes_de`, em páginas por thread_id (passe o último thread_id da página anterior em `depois_de`).
        Assim a rotina chega aos parados mesmo que muitos anúncios antigos e movimentados ocupem a frente da fila."""
        return await self._todos(  # type: ignore[attr-defined]
            "SELECT * FROM negociacoes WHERE guild_id = ? AND estado = 'aberto' AND criado_em < ? AND thread_id > ? ORDER BY thread_id LIMIT ?",
            (guild_id, antes_de, depois_de, limite),
        )

    async def neg_abertos(self, guild_id: int, limite: int = 200):
        """Os anúncios abertos mais antigos primeiro (para a rotina de arquivar os parados)."""
        return await self._todos("SELECT * FROM negociacoes WHERE guild_id = ? AND estado = 'aberto' ORDER BY criado_em LIMIT ?", (guild_id, limite))  # type: ignore[attr-defined]
