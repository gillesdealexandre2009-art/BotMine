"""Layout dos canais da equipe (Admin, Staff, Helper) e quem enxerga cada um. Regras puras: sem Discord, fáceis de testar.

Níveis: 1 Helper, 2 Staff, 3 Admin (config.NIVEL_*). Header Staff conta como Staff e Header Helper como Helper.
Quem tem nível maior enxerga as categorias de nível menor (Admin vê Staff e Helper).
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Optional


@dataclass(frozen=True)
class CanalEquipe:
    chave: str  # vira a config `canal_equipe_<chave>`
    nome: str  # nome do canal no Discord
    descricao: str
    so_dono: bool = False  # só o dono do servidor (liberdade total)
    escrita_livre: bool = False  # a equipe pode escrever (senão só o bot: canal limpo)


@dataclass(frozen=True)
class CategoriaEquipe:
    chave: str
    nome: str
    nivel: int  # nível mínimo para ver a categoria
    gerencia_canais: bool  # quem vê pode criar canais novos dentro dela (ex.: cortes)
    canais: tuple[CanalEquipe, ...]


CATEGORIAS: tuple[CategoriaEquipe, ...] = (
    CategoriaEquipe(
        "admin", "🛡️ ADMINISTRAÇÃO", 3, True,
        (
            CanalEquipe("painel_admin", "painel-admin", "Painel fixo da administração: punir, liberar, buscar jogador, auditoria."),
            CanalEquipe("logs_punicoes", "logs-punicoes", "Cópia de todas as punições aplicadas, com motivo e prova."),
            CanalEquipe("aprovacoes", "aprovacoes", "Sentenças graves esperando a aprovação de um 2º administrador."),
            CanalEquipe("dono", "canal-do-dono", "Canal só do dono do servidor, sem restrições do bot.", so_dono=True, escrita_livre=True),
        ),
    ),
    CategoriaEquipe(
        "staff", "🛠️ STAFF", 2, True,
        (
            CanalEquipe("painel_staff", "painel-staff", "Painel fixo da staff: exílio, suspensão, busca de jogador, incidentes."),
            CanalEquipe("guia_staff", "guia-staff", "Passo a passo para cada tipo de caso."),
            CanalEquipe("fila_denuncias", "fila-denuncias", "Casos escalados pelos Helpers, esperando a staff.", escrita_livre=True),
        ),
    ),
    CategoriaEquipe(
        "helper", "🌿 HELPERS", 1, False,
        (
            CanalEquipe("painel_helper", "painel-helper", "Painel fixo dos Helpers: buscar jogador, regras e escalar caso."),
            CanalEquipe("guia_helper", "guia-helper", "O que um Helper pode e não pode fazer."),
        ),
    ),
)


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


def chave_config(canal: CanalEquipe) -> str:
    return f"canal_equipe_{canal.chave}"


def todos_os_canais() -> Iterable[tuple[CategoriaEquipe, CanalEquipe]]:
    for cat in CATEGORIAS:
        for canal in cat.canais:
            yield cat, canal
