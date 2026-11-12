"""Quem enxerga o quê por nível (usado pelas cortes e pelas negociações). A estrutura dos canais da equipe está em `utils/estrutura_equipe.py`.

Níveis: 1 Helper, 2 Staff, 3 Admin (config.NIVEL_*). Header Staff conta como Staff e Header Helper como Helper.
Quem tem nível maior enxerga as categorias de nível menor (Admin vê Staff e Helper).
"""
from __future__ import annotations

from typing import Optional


def cargos_que_veem(nivel_min: int, cargos_por_nivel: dict[int, list[int]], header_staff: Optional[int], header_helper: Optional[int]) -> list[int]:
    """Ids dos cargos com nível >= `nivel_min` (sem repetir). Header Staff entra se nivel_min <= 2; Header Helper se nivel_min <= 1."""
    ids: list[int] = []
    for nivel, lista in cargos_por_nivel.items():
        if nivel >= nivel_min:
            ids.extend(lista)
    if header_staff and nivel_min <= 2:
        ids.append(header_staff)
    if header_helper and nivel_min <= 1:
        ids.append(header_helper)
    return list(dict.fromkeys(ids))
