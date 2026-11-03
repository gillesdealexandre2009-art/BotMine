"""Mixin de `Banco`: espelho dos duelos (ELO de cada jogador, vindo do jogo) e o placar de abates PvP (contado a partir das mortes que o jogo
manda). O jogo é a fonte da verdade do ELO; aqui só se guarda a foto mais recente para o /perfil e os placares do Discord."""
from __future__ import annotations

from typing import Any, Optional

from .util import agora


class DuelosAbatesMixin:
    async def duelo_registrar(self, guild_id: int, lado: dict[str, Any]) -> None:
        """Atualiza a foto de um jogador depois de um duelo (rankeado)."""
        norm = " ".join(str(lado["nome"]).casefold().split())
        await self._exec(  # type: ignore[attr-defined]
            "INSERT INTO mc_duelos (guild_id, mc_id, nome, nome_norm, elo, v, d, divisao, atualizado) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?) "
            "ON CONFLICT (guild_id, mc_id) DO UPDATE SET nome = excluded.nome, nome_norm = excluded.nome_norm, elo = excluded.elo, v = excluded.v, "
            "d = excluded.d, divisao = excluded.divisao, atualizado = excluded.atualizado",
            (guild_id, lado["id"], lado["nome"], norm, int(lado["elo"]), int(lado["v"]), int(lado["p"]), lado["div"], agora()),
        )

    async def duelos_ranking(self, guild_id: int, limite: int = 10):
        """Top por ELO, só de quem já terminou a colocação (a divisão não começa com "Colocação")."""
        return await self._todos(  # type: ignore[attr-defined]
            "SELECT * FROM mc_duelos WHERE guild_id = ? AND divisao NOT LIKE 'Colocação%' ORDER BY elo DESC, nome_norm LIMIT ?", (guild_id, limite)
        )

    async def duelo_de_jogador(self, guild_id: int, mc_id: str, nome: str) -> Optional[Any]:
        norm = " ".join(str(nome).casefold().split())
        return await self._um(  # type: ignore[attr-defined]
            "SELECT * FROM mc_duelos WHERE guild_id = ? AND (mc_id = ? OR nome_norm = ?) ORDER BY atualizado DESC LIMIT 1", (guild_id, mc_id, norm)
        )

    async def abate_registrar(self, guild_id: int, matador: str, vitima: str) -> None:
        """+1 abate para quem matou e +1 morte PvP para quem morreu (o freio de farm fica na ponte)."""
        ts = agora()
        async with self._tx() as conn:  # type: ignore[attr-defined]
            for nome, campo in ((matador, "kills"), (vitima, "mortes")):
                norm = " ".join(str(nome).casefold().split())
                if not norm:
                    continue
                await conn.execute(
                    f"INSERT INTO mc_abates (guild_id, nome_norm, nome, kills, mortes, atualizado) VALUES (?, ?, ?, ?, ?, ?) "
                    f"ON CONFLICT (guild_id, nome_norm) DO UPDATE SET nome = excluded.nome, {campo} = {campo} + 1, atualizado = excluded.atualizado",
                    (guild_id, norm, str(nome)[:40], 1 if campo == "kills" else 0, 1 if campo == "mortes" else 0, ts),
                )

    async def abates_ranking(self, guild_id: int, limite: int = 10):
        return await self._todos(  # type: ignore[attr-defined]
            "SELECT * FROM mc_abates WHERE guild_id = ? AND kills > 0 ORDER BY kills DESC, mortes ASC, nome_norm LIMIT ?", (guild_id, limite)
        )

    async def abates_de(self, guild_id: int, nome: str) -> Optional[Any]:
        norm = " ".join(str(nome).casefold().split())
        return await self._um("SELECT * FROM mc_abates WHERE guild_id = ? AND nome_norm = ?", (guild_id, norm))  # type: ignore[attr-defined]
