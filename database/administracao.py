"""Banco da Kiza: atividade da equipe no modo Staff do jogo (tabela adm_atividade). Mixin de `Banco`."""
from __future__ import annotations

from typing import Any

from .util import agora

LIMITE_HISTORICO = 5000  # linhas por servidor: as mais velhas saem


class AdministracaoMixin:
    async def adm_registrar(self, guild_id: int, mc_nome: str, acao: str, alvo: str = "", duracao_s: int = 0) -> None:
        """Anota uma ação do modo Staff (entrou, saiu ou tp) e poda o histórico antigo."""
        if acao not in {"entrou", "saiu", "tp"}:
            return
        norm = " ".join(str(mc_nome).casefold().split())
        if not norm:
            return
        async with self._tx() as conn:
            await conn.execute(
                "INSERT INTO adm_atividade (guild_id, mc_nome, mc_nome_norm, acao, alvo, duracao_s, criado_em) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (guild_id, str(mc_nome)[:40], norm, acao, str(alvo)[:40], max(0, int(duracao_s)), agora()),
            )
            await conn.execute(
                "DELETE FROM adm_atividade WHERE guild_id = ? AND id NOT IN "
                "(SELECT id FROM adm_atividade WHERE guild_id = ? ORDER BY id DESC LIMIT ?)",
                (guild_id, guild_id, LIMITE_HISTORICO),
            )

    async def adm_resumo(self, guild_id: int, desde: int) -> dict[str, dict[str, Any]]:
        """Por jogador (nome sem caixa): entradas, teleportes, segundos em modo Staff e quando foi a última ação, desde `desde` (epoch s)."""
        linhas = await self._todos(
            "SELECT mc_nome_norm AS norm, MAX(mc_nome) AS nome, "
            "SUM(acao = 'entrou') AS entradas, SUM(acao = 'tp') AS tps, SUM(CASE WHEN acao = 'saiu' THEN duracao_s ELSE 0 END) AS segundos, "
            "MAX(criado_em) AS ultima FROM adm_atividade WHERE guild_id = ? AND criado_em >= ? GROUP BY mc_nome_norm",
            (guild_id, desde),
        )
        return {
            linha["norm"]: {
                "nome": linha["nome"],
                "entradas": int(linha["entradas"] or 0),
                "tps": int(linha["tps"] or 0),
                "segundos": int(linha["segundos"] or 0),
                "ultima": int(linha["ultima"] or 0),
            }
            for linha in linhas
        }
