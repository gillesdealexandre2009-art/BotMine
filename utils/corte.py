"""Regras puras da Corte e das sentenças: escala de medidas, o que é grave, validação e quem pode aprovar. Sem Discord nem banco.

Princípios (iguais aos dos incidentes): suspeita não é prova; toda punição leva motivo; punição grave exige prova registrada e a aprovação
de OUTRO administrador (quem propôs nunca aprova a própria sentença).
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Optional

import config

DIA = 86400
MAX_SUSPENSAO_S = 7 * DIA
MAX_EXILIO_S = 365 * DIA
MAX_PRISAO_S = 365 * DIA
MIN_PRISAO_S = 60
PRISAO_GRAVE_ACIMA_S = 3 * DIA  # prisão longa passa pela 2ª aprovação
MIN_MOTIVO = 10
MAX_MOTIVO = 500
MAX_ITENS = 20


@dataclass(frozen=True)
class Medida:
    chave: str
    rotulo: str
    categoria: str  # a mesma da escala: Advertência, Restrição, Confisco, Restauração, Prisão, Suspensão, Banimento
    aplicacao: str  # registro (só caso) | manual (staff executa) | ban (Minecraft/Discord) | jogo (fila para o addon)
    permissao: str  # permissão granular exigida de quem aplica/aprova (utils/permissoes.PERMISSOES)
    grave: bool = False
    usa_duracao: bool = False
    exige_duracao: bool = False
    exige_itens: bool = False
    descricao: str = ""


MEDIDAS: dict[str, Medida] = {
    m.chave: m
    for m in (
        Medida("advertencia", "Advertência", "Advertência", "registro", "punishment.warn", descricao="Aviso formal registrado no caso."),
        Medida("restricao", "Restrição de função", "Restrição", "manual", "punishment.exile", usa_duracao=True, descricao="Bloqueio temporário de uma função; a staff executa e registra."),
        Medida("confisco", "Confisco de itens", "Confisco", "jogo", "punishment.exile", exige_itens=True, descricao="Remove só os itens listados (ex.: minecraft:diamond:64)."),
        Medida("restauracao", "Restauração de danos", "Restauração", "manual", "punishment.exile", descricao="Correção dos danos causados; a staff executa e registra."),
        Medida("prisao", "Prisão", "Prisão", "jogo", "punishment.exile", usa_duracao=True, exige_duracao=True, descricao="Restrição de participação no jogo, com tempo."),
        Medida("liberar_prisao", "Liberar da prisão", "Prisão", "jogo", "punishment.revoke", descricao="Encerra a prisão antes do prazo."),
        Medida("suspensao", "Suspensão preventiva", "Suspensão", "ban", "punishment.suspend", usa_duracao=True, exige_duracao=True, descricao="Até 7 dias enquanto se investiga. Não é declaração de culpa."),
        Medida("exilio", "Exílio", "Suspensão", "ban", "punishment.exile", usa_duracao=True, descricao="Temporário e resolvível; sem prazo = até a staff liberar."),
        Medida("limpeza_inventario", "Limpeza de inventário", "Confisco", "jogo", "punishment.ban", grave=True, descricao="Esvazia inventário, armadura e mão secundária."),
        Medida("limpeza_completa", "Limpeza completa", "Confisco", "jogo", "punishment.ban", grave=True, descricao="Inventário + baú do End. O baú do End não é acessível pelo script: a staff o esvazia à mão."),
        Medida("ban", "Banimento", "Banimento", "ban", "punishment.ban", grave=True, descricao="Permanente; com prova na corte a pessoa perde o Kitsune."),
    )
}

# Sugestão de resposta ao caso de dupe (a decisão final é sempre da equipe)
ESCALA_DUPE = (
    ("Tentativa bloqueada, sem duplicação", "Advertência"),
    ("Dupe realizado, sem distribuição", "Confisco dos itens duplicados e avaliar prisão"),
    ("Dupe com distribuição ou venda", "Confisco dos ganhos, auditoria e possível prisão"),
    ("Dupe sistemático e intencional", "Auditoria completa; possível limpeza de inventário (e do baú do End, à mão)"),
    ("Reincidência ou larga escala", "Prisão prolongada, suspensão ou banimento"),
)


def e_grave(medida: str, duracao_s: int = 0) -> bool:
    """Passa pela 2ª aprovação? Limpezas, banimento e prisão longa."""
    m = MEDIDAS.get(medida)
    if m is None:
        return False
    return m.grave or (medida == "prisao" and duracao_s > PRISAO_GRAVE_ACIMA_S)


def parse_itens(texto: str) -> tuple[list[dict], list[str]]:
    """'minecraft:diamond:64, netherite_ingot:5' -> [{'id': 'minecraft:diamond', 'qtd': 64}, ...] e a lista de erros.
    Sem 'minecraft:' vira 'minecraft:<nome>'; sem quantidade = 1."""
    itens: list[dict] = []
    erros: list[str] = []
    for bruto in re.split(r"[,\n;]+", texto or ""):
        parte = bruto.strip().lower()
        if not parte:
            continue
        casa = re.fullmatch(r"(?:([a-z0-9_.\-]+):)?([a-z0-9_./\-]+?)(?::(\d{1,5}))?", parte)
        if casa is None:
            erros.append(f"item inválido: `{parte[:40]}`")
            continue
        # com dois ':' o primeiro é o namespace; com um só, "nome:qtd" ou "namespace:nome"
        ns, nome, qtd = casa.group(1), casa.group(2), casa.group(3)
        if qtd is None and ns is not None and nome.isdigit():  # "diamond:64"
            ns, nome, qtd = None, ns, nome
        itens.append({"id": f"{ns or 'minecraft'}:{nome}", "qtd": max(1, min(int(qtd or 1), 2304))})
    if len(itens) > MAX_ITENS:
        erros.append(f"itens demais (máximo {MAX_ITENS})")
        itens = itens[:MAX_ITENS]
    return itens, erros


def validar_proposta(medida: str, duracao_s: int, motivo: str, detalhes: str, n_provas: int) -> list[str]:
    """Lista de erros (vazia = pode propor)."""
    m = MEDIDAS.get(medida)
    if m is None:
        return ["Medida desconhecida."]
    erros: list[str] = []
    if len((motivo or "").strip()) < MIN_MOTIVO:
        erros.append(f"O motivo precisa ter pelo menos {MIN_MOTIVO} letras.")
    if m.exige_duracao and duracao_s <= 0:
        erros.append("Esta medida exige uma duração (ex.: 2d, 12h).")
    if medida == "suspensao" and duracao_s > MAX_SUSPENSAO_S:
        erros.append("A suspensão preventiva vai até 7 dias. Para mais, reavalie e renove com justificativa.")
    if medida == "exilio" and duracao_s > MAX_EXILIO_S:
        erros.append("O exílio vai até 365 dias.")
    if medida == "prisao" and duracao_s and not (MIN_PRISAO_S <= duracao_s <= MAX_PRISAO_S):
        erros.append("A prisão vai de 1 minuto a 365 dias.")
    if not m.usa_duracao and duracao_s:
        erros.append("Esta medida não usa duração.")
    if m.exige_itens:
        itens, erros_itens = parse_itens(detalhes)
        erros += erros_itens
        if not itens and not erros_itens:
            erros.append("Liste os itens a confiscar (ex.: `diamond:64, netherite_ingot:5`).")
    if e_grave(medida, duracao_s) and n_provas < 1:
        erros.append("Punição grave exige pelo menos uma prova registrada na corte.")
    return erros


def pode_aprovar(proponente_id: int, aprovador_id: int, aprovador_tem_permissao: bool) -> tuple[bool, str]:
    """Quem aprova uma sentença grave: tem a permissão da medida e NÃO é quem propôs."""
    if aprovador_id == proponente_id:
        return False, "Quem propôs a sentença não pode aprová-la: precisa de outro administrador."
    if not aprovador_tem_permissao:
        return False, "Você não tem a permissão necessária para esta medida."
    return True, ""


def resumo_itens(itens: list[dict]) -> str:
    return ", ".join(f"{i['qtd']}× {i['id'].removeprefix('minecraft:')}" for i in itens) or "—"


def slug_nick(nick: str) -> str:
    """Parte do nome do canal: só letras, números e hífen, no máximo 20."""
    s = re.sub(r"[^a-z0-9]+", "-", (nick or "").lower()).strip("-")
    return s[:20] or "jogador"


def nome_do_canal(numero: int, nick: str) -> str:
    return f"corte-{numero:03d}-{slug_nick(nick)}"


def infracao_valida(chave: str, categorias: dict[str, str]) -> Optional[str]:
    c = (chave or "").strip().lower()
    return c if c in categorias else None


def nivel_minimo(medida: str) -> int:
    """Nível do cargo que aprova/aplica (só para texto de ajuda)."""
    m = MEDIDAS[medida]
    return config.NIVEL_ADMIN if m.grave or m.permissao in ("punishment.ban", "punishment.revoke") else config.NIVEL_STAFF
