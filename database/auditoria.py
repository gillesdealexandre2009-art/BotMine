"""Mixin de `Banco`: auditoria administrativa IMUTÁVEL (tabela `auditoria`, com gatilhos que recusam UPDATE e DELETE).

Quem fez o quê, em quem, quando, com que estado antes e depois, e o resultado. Para corrigir um erro, registra-se um evento novo.
Nunca levanta erro para quem chama: auditar não pode derrubar a ação auditada (a falha vai para o log do bot).
"""
from __future__ import annotations

import logging
from typing import Any

from .util import agora

log = logging.getLogger("kiza.auditoria")
LIMITE_PAGINA = 50


def _t(v: Any, n: int) -> str:
    return str(v if v is not None else "")[:n]


class AuditoriaMixin:
    async def auditar(
        self, guild_id: int, *, ator_tipo: str, acao: str, ator_id: Any = "", ator_nome: str = "", alvo_tipo: str = "", alvo_id: Any = "",
        alvo_nome: str = "", antes: str = "", depois: str = "", motivo: str = "", resultado: str = "ok",
    ) -> int:
        """Acrescenta um registro. Devolve o id (0 se falhou)."""
        try:
            async with self._tx() as conn:  # type: ignore[attr-defined]
                cur = await conn.execute(
                "INSERT INTO auditoria (guild_id, ts, ator_tipo, ator_id, ator_nome, acao, alvo_tipo, alvo_id, alvo_nome, antes, depois, motivo, resultado) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (guild_id, agora(), ator_tipo, _t(ator_id, 64), _t(ator_nome, 60), _t(acao, 60), _t(alvo_tipo, 30), _t(alvo_id, 64), _t(alvo_nome, 60),
                 _t(antes, 500), _t(depois, 500), _t(motivo, 500), resultado),
                )
                novo = cur.lastrowid
                await cur.close()
            return int(novo or 0)
        except Exception:
            log.exception("Falha ao gravar a auditoria (%s)", acao)
            return 0

    async def auditoria_listar(self, guild_id: int, *, alvo_id: str = "", ator_id: str = "", antes_de: int = 0, limite: int = LIMITE_PAGINA):
        """Página dos registros mais novos (paginação por id: passe o menor id da página anterior em `antes_de`)."""
        cond, params = ["guild_id = ?"], [guild_id]
        if alvo_id:
            cond.append("alvo_id = ?")
            params.append(alvo_id)
        if ator_id:
            cond.append("ator_id = ?")
            params.append(ator_id)
        if antes_de:
            cond.append("id < ?")
            params.append(antes_de)
        params.append(max(1, min(int(limite), 200)))
        return await self._todos(f"SELECT * FROM auditoria WHERE {' AND '.join(cond)} ORDER BY id DESC LIMIT ?", params)  # type: ignore[attr-defined]

    async def auditoria_da_acao(self, guild_id: int, acao: str, desde: int, limite: int = 50):
        """Registros OK de uma ação desde um instante (segundos), os mais novos primeiro. Serve para intervalos e tetos que precisam sobreviver a reinício."""
        return await self._todos(  # type: ignore[attr-defined]
            "SELECT ts, ator_id FROM auditoria WHERE guild_id = ? AND acao = ? AND resultado = 'ok' AND ts >= ? ORDER BY id DESC LIMIT ?",
            (guild_id, acao, int(desde), max(1, min(int(limite), 200))),
        )

    async def auditoria_depois_de(self, guild_id: int, id_minimo: int, limite: int = 60):
        """Registros com id MAIOR que `id_minimo`, do mais antigo para o mais novo (para copiar para o canal da Administração)."""
        return await self._todos(  # type: ignore[attr-defined]
            "SELECT * FROM auditoria WHERE guild_id = ? AND id > ? ORDER BY id ASC LIMIT ?", (guild_id, int(id_minimo), max(1, min(int(limite), 200)))
        )
