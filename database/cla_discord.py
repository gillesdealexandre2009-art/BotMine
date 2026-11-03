"""Mixin de `Banco`: canal Discord dos clãs (tabela `cla_discord`). Um clã do jogo (id estável) = uma linha = uma categoria + 2 cargos."""
from __future__ import annotations

import json
from typing import Any, Optional

from .util import agora


class ClaDiscordMixin:
    async def cla_dc_obter(self, guild_id: int, cla_id: str):
        return await self._um("SELECT * FROM cla_discord WHERE guild_id = ? AND cla_id = ?", (guild_id, cla_id))  # type: ignore[attr-defined]

    async def cla_dc_da_categoria(self, guild_id: int, categoria_id: int):
        return await self._um("SELECT * FROM cla_discord WHERE guild_id = ? AND categoria_id = ? AND estado = 'ativo'", (guild_id, categoria_id))  # type: ignore[attr-defined]

    async def cla_dc_ativos(self, guild_id: int):
        return await self._todos("SELECT * FROM cla_discord WHERE guild_id = ? AND estado = 'ativo' ORDER BY id", (guild_id,))  # type: ignore[attr-defined]

    async def cla_dc_criar(self, guild_id: int, cla_id: str, tag: str, nome: str, por: str) -> bool:
        """Reserva a linha do clã. False se já existia (UNIQUE: é isso que impede recursos duplicados)."""
        agora_ = agora()
        async with self._tx() as conn:  # type: ignore[attr-defined]
            cur = await conn.execute(
                "INSERT OR IGNORE INTO cla_discord (guild_id, cla_id, cla_tag, cla_nome, criado_por, criado_em, atualizado_em) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (guild_id, cla_id, tag, nome, por, agora_, agora_),
            )
            novo = cur.rowcount == 1
            await cur.close()
        return novo

    async def cla_dc_atualizar(self, guild_id: int, cla_id: str, **campos: Any) -> None:
        permitidos = {"cla_tag", "cla_nome", "categoria_id", "cargo_lider", "cargo_membro", "estado", "hash_sync", "resumo"}
        sets, params = [], []
        for k, v in campos.items():
            if k in ("canais",):
                sets.append("canais = ?")
                params.append(json.dumps(v, separators=(",", ":")))
            elif k in permitidos:
                sets.append(f"{k} = ?")
                params.append(v)
        if not sets:
            return
        sets.append("atualizado_em = ?")
        params += [agora(), guild_id, cla_id]
        await self._exec(f"UPDATE cla_discord SET {', '.join(sets)} WHERE guild_id = ? AND cla_id = ?", params)  # type: ignore[attr-defined]

    async def cla_dc_apagar(self, guild_id: int, cla_id: str) -> None:
        await self._exec("DELETE FROM cla_discord WHERE guild_id = ? AND cla_id = ?", (guild_id, cla_id))  # type: ignore[attr-defined]


def canais_de(linha: Optional[Any]) -> dict[str, int]:
    if linha is None:
        return {}
    try:
        d = json.loads(linha["canais"] or "{}")
        return {str(k): int(v) for k, v in d.items()} if isinstance(d, dict) else {}
    except (ValueError, TypeError):
        return {}
