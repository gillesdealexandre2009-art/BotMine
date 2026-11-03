"""Mixin de `Banco`: permissões granulares por cargo e transparência administrativa (com histórico de revisões)."""
from __future__ import annotations

from typing import Any, Optional

from .util import agora


class AdmExtraMixin:
    # ------------------------------------------------------------------ permissões por cargo
    async def perm_definir(self, guild_id: int, role_id: int, permissao: str, efeito: str, por: str) -> None:
        if efeito not in ("conceder", "negar"):
            raise ValueError("efeito inválido")
        await self._exec(  # type: ignore[attr-defined]
            "INSERT INTO adm_permissoes (guild_id, role_id, permissao, efeito, por, criado_em) VALUES (?, ?, ?, ?, ?, ?) "
            "ON CONFLICT (guild_id, role_id, permissao) DO UPDATE SET efeito = excluded.efeito, por = excluded.por, criado_em = excluded.criado_em",
            (guild_id, role_id, permissao, efeito, por, agora()),
        )

    async def perm_limpar(self, guild_id: int, role_id: int, permissao: str) -> bool:
        return bool(await self._exec("DELETE FROM adm_permissoes WHERE guild_id = ? AND role_id = ? AND permissao = ?", (guild_id, role_id, permissao)))  # type: ignore[attr-defined]

    async def perm_do_servidor(self, guild_id: int):
        return await self._todos("SELECT * FROM adm_permissoes WHERE guild_id = ? ORDER BY permissao, role_id", (guild_id,))  # type: ignore[attr-defined]

    async def perm_dos_cargos(self, guild_id: int, role_ids: list[int], permissao: str) -> set[str]:
        """Efeitos ('conceder'/'negar') que os cargos dados têm para a permissão."""
        if not role_ids:
            return set()
        marcas = ",".join("?" * len(role_ids))
        linhas = await self._todos(  # type: ignore[attr-defined]
            f"SELECT efeito FROM adm_permissoes WHERE guild_id = ? AND permissao = ? AND role_id IN ({marcas})", (guild_id, permissao, *role_ids)
        )
        return {r["efeito"] for r in linhas}

    # ------------------------------------------------------------------ transparência
    async def transp_criar(self, guild_id: int, autor_id: int, categoria: str, titulo: str, contexto: str, decisao: str, justificativa: str, referencias: str) -> int:
        agora_ = agora()
        async with self._tx() as conn:  # type: ignore[attr-defined]
            cur = await conn.execute(
                "INSERT INTO transparencia (guild_id, categoria, titulo, contexto, decisao, justificativa, referencias, autor_id, criado_em, atualizado_em) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (guild_id, categoria, titulo, contexto, decisao, justificativa, referencias, autor_id, agora_, agora_),
            )
            novo = cur.lastrowid
            await cur.close()
        return int(novo)

    async def transp_publicada(self, post_id: int, canal_id: int, mensagem_id: int) -> None:
        await self._exec("UPDATE transparencia SET canal_id = ?, mensagem_id = ? WHERE id = ?", (canal_id, mensagem_id, post_id))  # type: ignore[attr-defined]

    async def transp_obter(self, guild_id: int, post_id: int):
        return await self._um("SELECT * FROM transparencia WHERE guild_id = ? AND id = ?", (guild_id, post_id))  # type: ignore[attr-defined]

    async def transp_listar(self, guild_id: int, antes_de: int = 0, limite: int = 10):
        if antes_de:
            return await self._todos("SELECT * FROM transparencia WHERE guild_id = ? AND id < ? ORDER BY id DESC LIMIT ?", (guild_id, antes_de, limite))  # type: ignore[attr-defined]
        return await self._todos("SELECT * FROM transparencia WHERE guild_id = ? ORDER BY id DESC LIMIT ?", (guild_id, limite))  # type: ignore[attr-defined]

    async def transp_revisar(self, guild_id: int, post_id: int, ator_id: int, tipo: str, campo: str, novo: str, motivo: str) -> Optional[dict[str, Any]]:
        """Edita um campo guardando o texto anterior. `tipo`: 'edicao' (ajuste) ou 'retificacao' (corrige informação divulgada). None se não existe."""
        if campo not in ("titulo", "contexto", "decisao", "justificativa", "referencias") or tipo not in ("edicao", "retificacao"):
            raise ValueError("revisão inválida")
        async with self._tx() as conn:  # type: ignore[attr-defined]
            cur = await conn.execute(f"SELECT {campo} AS v FROM transparencia WHERE guild_id = ? AND id = ?", (guild_id, post_id))
            linha = await cur.fetchone()
            await cur.close()
            if linha is None:
                return None
            await conn.execute(
                "INSERT INTO transparencia_revisoes (post_id, ator_id, tipo, antes, depois, motivo, criado_em) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (post_id, ator_id, tipo, f"{campo}: {linha['v']}", f"{campo}: {novo}", motivo, agora()),
            )
            situacao = "retificada" if tipo == "retificacao" else "editada"
            await conn.execute(
                f"UPDATE transparencia SET {campo} = ?, situacao = CASE WHEN situacao = 'retificada' THEN 'retificada' ELSE ? END, atualizado_em = ? WHERE id = ?",
                (novo, situacao, agora(), post_id),
            )
        return {"antes": linha["v"], "campo": campo}

    async def transp_revisoes(self, post_id: int):
        return await self._todos("SELECT * FROM transparencia_revisoes WHERE post_id = ? ORDER BY id", (post_id,))  # type: ignore[attr-defined]
