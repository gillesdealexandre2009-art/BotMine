"""Mixin de `Banco`: Árvore de Talentos do site (o maior nível já alcançado em cada habilidade e os talentos escolhidos).

`versao` sobe a cada mudança nas escolhas: o jogo só troca os talentos quando ela muda (vai na resposta do /mc/sync).
"""
from __future__ import annotations

import json
from typing import Any

from .util import agora


def _json(texto: Any) -> dict[str, int]:
    try:
        d = json.loads(texto or "{}")
    except (TypeError, ValueError):
        return {}
    return {str(k): int(v) for k, v in d.items() if isinstance(v, int) and not isinstance(v, bool)} if isinstance(d, dict) else {}


class TalentosMixin:
    async def talentos_obter(self, guild_id: int, user_id: int) -> dict[str, Any]:
        r = await self._um("SELECT * FROM site_talentos WHERE guild_id = ? AND user_id = ?", (guild_id, user_id))  # type: ignore[attr-defined]
        if r is None:
            return {"niveis": {}, "escolhas": {}, "versao": 0, "redistribuido_em": 0, "atualizado": 0}
        return {"niveis": _json(r["niveis"]), "escolhas": _json(r["escolhas"]), "versao": int(r["versao"]), "redistribuido_em": int(r["redistribuido_em"]), "atualizado": int(r["atualizado"])}

    async def talentos_niveis(self, guild_id: int, user_id: int, niveis: dict[str, int]) -> bool:
        """Guarda o maior nível de cada habilidade. Só grava se algum subiu (a soma chega a cada minuto: quase sempre não grava)."""
        atual = await self.talentos_obter(guild_id, user_id)
        novos = dict(atual["niveis"])
        for h, n in niveis.items():
            if n > novos.get(h, 0):
                novos[h] = n
        if novos == atual["niveis"]:
            return False
        await self._exec(  # type: ignore[attr-defined]
            "INSERT INTO site_talentos (guild_id, user_id, niveis, escolhas, versao, redistribuido_em, atualizado) VALUES (?, ?, ?, '{}', 0, 0, ?) "
            "ON CONFLICT (guild_id, user_id) DO UPDATE SET niveis = excluded.niveis",
            (guild_id, user_id, json.dumps(novos, sort_keys=True), agora()),
        )
        return True

    async def talentos_definir(self, guild_id: int, user_id: int, escolhas: dict[str, int], redistribuir: bool = False) -> None:
        ts = agora()
        await self._exec(  # type: ignore[attr-defined]
            "INSERT INTO site_talentos (guild_id, user_id, niveis, escolhas, versao, redistribuido_em, atualizado) VALUES (?, ?, '{}', ?, 1, ?, ?) "
            "ON CONFLICT (guild_id, user_id) DO UPDATE SET escolhas = excluded.escolhas, versao = site_talentos.versao + 1, atualizado = excluded.atualizado"
            + (", redistribuido_em = excluded.redistribuido_em" if redistribuir else ""),
            (guild_id, user_id, json.dumps(escolhas, sort_keys=True), ts if redistribuir else 0, ts),
        )
