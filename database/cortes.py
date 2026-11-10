"""Banco da Kiza: cortes (julgamentos da equipe), provas, notas internas, sentenças e a fila de ações para o jogo. Mixin de `Banco`."""
from __future__ import annotations

import json
from typing import Any, Optional

from .util import agora

CAMPOS_CORTE = frozenset({"canal_id", "incidente_id", "estado", "encerrada_por", "encerrada_em", "veredito", "acusado_user_id"})
CAMPOS_SENTENCA = frozenset({"estado", "decidida_por", "decidida_em", "decisao_nota", "aplicada_em", "resultado", "msg_aprovacao_id"})


class CortesMixin:
    # ------------------------------------------------------------------ cortes
    async def corte_criar(
        self, guild_id: int, *, acusado_nick: str, acusado_user_id: int, infracao: str, resumo: str, aberta_por: int, incidente_id: int = 0
    ) -> tuple[int, int]:
        """Cria a corte e devolve (id, número do servidor)."""
        async with self._tx() as conn:  # type: ignore[attr-defined]
            linha = await self._fetchone(conn, "SELECT COALESCE(MAX(numero), 0) + 1 AS n FROM cortes WHERE guild_id = ?", (guild_id,))  # type: ignore[attr-defined]
            numero = int(linha["n"])
            cur = await conn.execute(
                "INSERT INTO cortes (guild_id, numero, incidente_id, acusado_nick, acusado_user_id, infracao, resumo, aberta_por, aberta_em) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (guild_id, numero, incidente_id, acusado_nick[:40], acusado_user_id, infracao, resumo[:1000], aberta_por, agora()),
            )
            novo = int(cur.lastrowid or 0)
            await cur.close()
        return novo, numero

    async def corte_obter(self, corte_id: int):
        return await self._um("SELECT * FROM cortes WHERE id = ?", (corte_id,))  # type: ignore[attr-defined]

    async def corte_por_canal(self, canal_id: int):
        return await self._um("SELECT * FROM cortes WHERE canal_id = ?", (canal_id,))  # type: ignore[attr-defined]

    async def corte_listar(self, guild_id: int, estado: str = "aberta", limite: int = 25):
        return await self._todos("SELECT * FROM cortes WHERE guild_id = ? AND estado = ? ORDER BY id DESC LIMIT ?", (guild_id, estado, limite))  # type: ignore[attr-defined]

    async def corte_atualizar(self, corte_id: int, **campos: Any) -> None:
        campos = {k: v for k, v in campos.items() if k in CAMPOS_CORTE}
        if not campos:
            return
        async with self._tx() as conn:  # type: ignore[attr-defined]
            await conn.execute(f"UPDATE cortes SET {', '.join(f'{k} = ?' for k in campos)} WHERE id = ?", (*campos.values(), corte_id))

    async def corte_encerrar(self, corte_id: int, por: int, veredito: str) -> bool:
        """Encerra só se estiver aberta e sem sentença esperando aprovação. Devolve se encerrou."""
        async with self._tx() as conn:  # type: ignore[attr-defined]
            pend = await self._fetchone(conn, "SELECT COUNT(*) AS n FROM corte_sentencas WHERE corte_id = ? AND estado = 'proposta'", (corte_id,))  # type: ignore[attr-defined]
            if int(pend["n"]) > 0:
                return False
            cur = await conn.execute(
                "UPDATE cortes SET estado = 'encerrada', encerrada_por = ?, encerrada_em = ?, veredito = ? WHERE id = ? AND estado = 'aberta'",
                (por, agora(), veredito[:1000], corte_id),
            )
            ok = cur.rowcount > 0
            await cur.close()
        return ok

    # ------------------------------------------------------------------ provas e notas
    async def prova_add(self, corte_id: int, autor_id: int, tipo: str, conteudo: str) -> int:
        async with self._tx() as conn:  # type: ignore[attr-defined]
            cur = await conn.execute(
                "INSERT INTO corte_provas (corte_id, autor_id, tipo, conteudo, criada_em) VALUES (?, ?, ?, ?, ?)", (corte_id, autor_id, tipo, conteudo[:1000], agora())
            )
            novo = int(cur.lastrowid or 0)
            await cur.close()
        return novo

    async def provas_listar(self, corte_id: int):
        return await self._todos("SELECT * FROM corte_provas WHERE corte_id = ? ORDER BY id", (corte_id,))  # type: ignore[attr-defined]

    async def nota_add(self, corte_id: int, autor_id: int, texto: str) -> None:
        async with self._tx() as conn:  # type: ignore[attr-defined]
            await conn.execute("INSERT INTO corte_notas (corte_id, autor_id, texto, criada_em) VALUES (?, ?, ?, ?)", (corte_id, autor_id, texto[:1000], agora()))

    async def notas_listar(self, corte_id: int):
        return await self._todos("SELECT * FROM corte_notas WHERE corte_id = ? ORDER BY id", (corte_id,))  # type: ignore[attr-defined]

    # ------------------------------------------------------------------ sentenças
    async def sentenca_criar(self, corte_id: int, *, medida: str, duracao_s: int, detalhes: str, motivo: str, grave: bool, proposta_por: int) -> int:
        async with self._tx() as conn:  # type: ignore[attr-defined]
            cur = await conn.execute(
                "INSERT INTO corte_sentencas (corte_id, medida, duracao_s, detalhes, motivo, grave, proposta_por, proposta_em) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (corte_id, medida, duracao_s, detalhes[:1000], motivo[:500], 1 if grave else 0, proposta_por, agora()),
            )
            novo = int(cur.lastrowid or 0)
            await cur.close()
        return novo

    async def sentenca_obter(self, sentenca_id: int):
        return await self._um("SELECT * FROM corte_sentencas WHERE id = ?", (sentenca_id,))  # type: ignore[attr-defined]

    async def sentencas_listar(self, corte_id: int):
        return await self._todos("SELECT * FROM corte_sentencas WHERE corte_id = ? ORDER BY id", (corte_id,))  # type: ignore[attr-defined]

    async def sentenca_decidir(self, sentenca_id: int, estado: str, por: int, nota: str = "") -> bool:
        """proposta -> aprovada | recusada | cancelada, de forma atômica (dois cliques ao mesmo tempo: só um vence)."""
        if estado not in ("aprovada", "recusada", "cancelada"):
            return False
        async with self._tx() as conn:  # type: ignore[attr-defined]
            cur = await conn.execute(
                "UPDATE corte_sentencas SET estado = ?, decidida_por = ?, decidida_em = ?, decisao_nota = ? WHERE id = ? AND estado = 'proposta'",
                (estado, por, agora(), nota[:500], sentenca_id),
            )
            ok = cur.rowcount > 0
            await cur.close()
        return ok

    async def sentenca_atualizar(self, sentenca_id: int, **campos: Any) -> None:
        campos = {k: v for k, v in campos.items() if k in CAMPOS_SENTENCA}
        if not campos:
            return
        async with self._tx() as conn:  # type: ignore[attr-defined]
            await conn.execute(f"UPDATE corte_sentencas SET {', '.join(f'{k} = ?' for k in campos)} WHERE id = ?", (*campos.values(), sentenca_id))

    # ------------------------------------------------------------------ fila de ações para o jogo
    async def acao_criar(self, guild_id: int, *, tipo: str, alvo_nome: str, dados: Optional[dict] = None, corte_id: int = 0, sentenca_id: int = 0) -> int:
        async with self._tx() as conn:  # type: ignore[attr-defined]
            cur = await conn.execute(
                "INSERT INTO acoes_jogo (guild_id, corte_id, sentenca_id, tipo, alvo_nome, dados, criada_em) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (guild_id, corte_id, sentenca_id, tipo, alvo_nome[:40], json.dumps(dados or {}, ensure_ascii=False)[:4000], agora()),
            )
            novo = int(cur.lastrowid or 0)
            await cur.close()
        return novo

    async def acoes_pendentes(self, guild_id: int, limite: int = 20):
        return await self._todos("SELECT * FROM acoes_jogo WHERE guild_id = ? AND estado = 'pendente' ORDER BY id LIMIT ?", (guild_id, limite))  # type: ignore[attr-defined]

    async def acao_obter(self, acao_id: int):
        return await self._um("SELECT * FROM acoes_jogo WHERE id = ?", (acao_id,))  # type: ignore[attr-defined]

    async def acao_resultado(self, acao_id: int, estado: str, resultado: str, itens: Optional[list] = None) -> bool:
        """pendente -> aplicada | falhou (uma vez só: resposta repetida do jogo não muda nada). Devolve se mudou."""
        if estado not in ("aplicada", "falhou"):
            return False
        async with self._tx() as conn:  # type: ignore[attr-defined]
            cur = await conn.execute(
                "UPDATE acoes_jogo SET estado = ?, aplicada_em = ?, resultado = ?, itens_removidos = ? WHERE id = ? AND estado = 'pendente'",
                (estado, agora(), resultado[:500], json.dumps(itens or [], ensure_ascii=False)[:3000], acao_id),
            )
            ok = cur.rowcount > 0
            await cur.close()
        return ok

    async def acao_cancelar_pendentes(self, guild_id: int, alvo_nome: str, tipo: str) -> int:
        """Cancela ações pendentes do mesmo tipo para o jogador (ex.: liberar antes de a prisão ser aplicada)."""
        async with self._tx() as conn:  # type: ignore[attr-defined]
            cur = await conn.execute(
                "UPDATE acoes_jogo SET estado = 'cancelada' WHERE guild_id = ? AND estado = 'pendente' AND tipo = ? AND alvo_nome = ? COLLATE NOCASE",
                (guild_id, tipo, alvo_nome),
            )
            n = cur.rowcount
            await cur.close()
        return int(n)
