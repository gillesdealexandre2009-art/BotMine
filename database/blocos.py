"""Banco da Kiza: histórico seletivo de blocos (tabela acoes_bloco). Mixin de `Banco`.

Guarda quem fez o quê, onde e quando, só para os blocos que importam (baús, hoppers, pistões, TNT, minérios raros...). Autoria vazia = desconhecida:
nunca se inventa um autor por proximidade. A retenção é do ajuste `blocos_retencao_dias`; o bot apaga os registros velhos em lotes pequenos.
"""
from __future__ import annotations

from typing import Any, Optional

from .util import agora

LOTE_PURGA = 5000


class BlocosMixin:
    async def blocos_registrar(self, guild_id: int, itens: list[tuple]) -> int:
        """Grava um lote (tuplas de utils.incidentes.validar_lote_blocos). ts 0 vira "agora". Devolve quantos gravou."""
        if not itens:
            return 0
        agora_s = agora()
        linhas = [
            (guild_id, ts or agora_s, jid, nome, acao, bloco, dim, x, y, z, extra)
            for (jid, nome, acao, bloco, dim, extra, x, y, z, ts) in itens
        ]
        async with self._tx() as conn:
            await conn.executemany(
                "INSERT INTO acoes_bloco (guild_id, ts, jogador_id, jogador_nome, acao, bloco, dim, x, y, z, extra) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                linhas,
            )
        return len(linhas)

    async def blocos_consultar(
        self,
        guild_id: int,
        *,
        jogador: str = "",
        dim: str = "",
        centro: Optional[tuple[int, int]] = None,
        raio: int = 0,
        desde: int = 0,
        ate: int = 0,
        acao: str = "",
        bloco: str = "",
        limite: int = 25,
    ):
        """Consulta por jogador (id exato ou nome sem caixa), região (dimensão + centro x,z + raio), período, ação e bloco. Mais novo primeiro."""
        sql = "SELECT * FROM acoes_bloco WHERE guild_id = ? AND ts >= ?"
        params: list[Any] = [guild_id, desde]
        if ate:
            sql += " AND ts <= ?"
            params.append(ate)
        if jogador:
            sql += " AND (jogador_id = ? OR LOWER(jogador_nome) = ?)"
            params += [jogador, " ".join(jogador.casefold().split())]
        if dim:
            sql += " AND dim = ?"
            params.append(dim)
        if centro is not None and raio > 0:
            sql += " AND x BETWEEN ? AND ? AND z BETWEEN ? AND ?"
            params += [centro[0] - raio, centro[0] + raio, centro[1] - raio, centro[1] + raio]
        if acao:
            sql += " AND acao = ?"
            params.append(acao)
        if bloco:
            sql += " AND bloco = ?"
            params.append(bloco)
        sql += " ORDER BY ts DESC, id DESC LIMIT ?"
        params.append(max(1, min(50, int(limite))))
        return await self._todos(sql, params)

    async def blocos_ultima_colocacao(self, guild_id: int, dim: str, x: int, y: int, z: int, bloco: str, desde: int):
        """Último registro de colocação desse bloco nessa posição (o registro, não uma suposição de autoria)."""
        return await self._um(
            "SELECT * FROM acoes_bloco WHERE guild_id = ? AND dim = ? AND x = ? AND y = ? AND z = ? AND bloco = ? AND acao = 'colocou' AND ts >= ? "
            "ORDER BY ts DESC LIMIT 1",
            (guild_id, dim, x, y, z, bloco, desde),
        )

    async def blocos_purgar(self, antes: int) -> int:
        """Apaga registros mais velhos que `antes` (epoch s) em UM lote pequeno (não trava o banco). Devolve quantos apagou; chame de novo se for LOTE_PURGA."""
        return await self._exec(
            "DELETE FROM acoes_bloco WHERE id IN (SELECT id FROM acoes_bloco WHERE ts < ? LIMIT ?)", (antes, LOTE_PURGA)
        )

    async def blocos_contar(self, guild_id: int) -> int:
        linha = await self._um("SELECT COUNT(*) AS n FROM acoes_bloco WHERE guild_id = ?", (guild_id,))
        return int(linha["n"]) if linha else 0
