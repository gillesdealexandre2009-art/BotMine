"""Mixin de `Banco`: Callmaker (calls de voz temporárias criadas pelos membros a partir do nível 5)."""
from __future__ import annotations

import json
from typing import Any, Optional

from .util import agora

LISTAS = ("clas", "convidados", "bloqueados")


def _lista(bruto: Any) -> list:
    try:
        v = json.loads(bruto or "[]")
        return v if isinstance(v, list) else []
    except (ValueError, TypeError):
        return []


def _linha(r: Any) -> Optional[dict[str, Any]]:
    if not r:
        return None
    return {
        "canal_id": int(r["canal_id"]), "dono_id": int(r["dono_id"]), "modo": str(r["modo"]), "tema": str(r["tema"]), "titulo": str(r["titulo"]),
        "clas": [str(x) for x in _lista(r["clas"])], "convidados": [int(x) for x in _lista(r["convidados"])],
        "bloqueados": [int(x) for x in _lista(r["bloqueados"])], "criado_em": int(r["criado_em"]), "vazio_desde": int(r["vazio_desde"]),
    }


class CallmakerMixin:
    async def call_criar(self, guild_id: int, canal_id: int, dono_id: int, modo: str, tema: str, titulo: str, clas: list[str], vazio_desde: int = 0) -> None:
        await self._exec(  # type: ignore[attr-defined]
            "INSERT INTO calls (guild_id, canal_id, dono_id, modo, tema, titulo, clas, criado_em, vazio_desde) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (guild_id, canal_id, dono_id, modo, tema, titulo, json.dumps(clas), agora(), vazio_desde),
        )

    async def call_obter(self, guild_id: int, canal_id: int) -> Optional[dict[str, Any]]:
        return _linha(await self._um("SELECT * FROM calls WHERE guild_id = ? AND canal_id = ?", (guild_id, canal_id)))  # type: ignore[attr-defined]

    async def call_do_dono(self, guild_id: int, dono_id: int) -> Optional[dict[str, Any]]:
        return _linha(await self._um("SELECT * FROM calls WHERE guild_id = ? AND dono_id = ?", (guild_id, dono_id)))  # type: ignore[attr-defined]

    async def calls_todas(self, guild_id: int) -> list[dict[str, Any]]:
        return [_linha(r) for r in await self._todos("SELECT * FROM calls WHERE guild_id = ? ORDER BY criado_em", (guild_id,))]  # type: ignore[attr-defined,misc]

    async def call_atualizar(self, guild_id: int, canal_id: int, **campos: Any) -> None:
        permitidos = {"dono_id", "modo", "tema", "titulo", "vazio_desde", *LISTAS}
        sets, params = [], []
        for k, v in campos.items():
            if k not in permitidos:
                continue
            sets.append(f"{k} = ?")
            params.append(json.dumps(v) if k in LISTAS else v)
        if sets:
            await self._exec(f"UPDATE calls SET {', '.join(sets)} WHERE guild_id = ? AND canal_id = ?", [*params, guild_id, canal_id])  # type: ignore[attr-defined]

    async def call_apagar(self, guild_id: int, canal_id: int) -> None:
        await self._exec("DELETE FROM calls WHERE guild_id = ? AND canal_id = ?", (guild_id, canal_id))  # type: ignore[attr-defined]
