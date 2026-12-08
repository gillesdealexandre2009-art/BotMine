"""Textos da JORNADA VULPUS. Curtos, diretos e sem enfeite: a identidade fica no nome, nos marcos e no cartão, não em frases floreadas."""
from __future__ import annotations

import random
from typing import Optional

TITULO = "Jornada Vulpus"
RODAPE = "Vulpus · Jornada"
COR = 0xE5731C

DAILY_OK = [
    "Dia {streak} da Jornada. +{shards} Shards.",
    "Resgate feito: dia {streak}. +{shards} Shards.",
    "Sequência de {streak} dia{plural}. +{shards} Shards.",
]
DAILY_PRIMEIRO = "Jornada iniciada. +{shards} Shards. Volte amanhã para manter a sequência."
DAILY_DIA7 = "Dia 7: semana completa. +{shards} Shards e um Selo de Proteção."
DAILY_JA = "Você já resgatou hoje. O próximo resgate abre à meia-noite (horário de Brasília)."
AVENTURA_ATIVA = "Você começou o Daily de hoje no modo **Aventura** (Forgotten Depths, no site). Termine a partida ou use **Parar por aqui** lá: o Daily é pago ao final, uma vez só."
BOTAO_AVENTURA = "Daily Aventura"
EMOJI_AVENTURA = "⚔️"
AVENTURA_TITULO = "⚔️ DAILY AVENTURA · Forgotten Depths"
AVENTURA_CONVITE = ("**Troque o resgate por uma descida na masmorra.**\nSeu Daily vem do mesmo jeito (Caudas, Shards e sequência) e a aventura rende **até {limite} Caudas extras**. "
                    "Morrer não perde a sequência. Aperte **Daily Aventura** aqui embaixo.")
AVENTURA_EM_ANDAMENTO = "**Sua partida de hoje está aberta.** Volte para a masmorra e termine (ou use **Parar por aqui**): o Daily é pago no final."
AVENTURA_FEITA = "**Daily de hoje feito na masmorra.** Caudas da aventura hoje: **{usado}/{limite}**. O treino livre continua aberto, sem Caudas."
AVENTURA_TREINO = "Seu Daily de hoje já foi resgatado, então a masmorra vale como **treino** (sem Caudas), mas conta para recordes e conquistas. Amanhã dá para trocar o resgate pela aventura."
AVENTURA_FECHADA = "A masmorra está fechada por enquanto. O resgate normal continua aqui."
PROTECAO_USADA = "{dias} Selo{plural} de Proteção usado{plural}: a sequência de {streak} dias continua."
SEQUENCIA_PERDIDA = "A sequência de {anterior} dias terminou. Hoje é o dia 1."
CONQUISTA = "Conquista: **{nome}**. {texto}\n{recompensa}"
COMPRA_OK = "**{item}** adquirido. Saldo: {shards} Shards."
COMPRA_SALDO = "Faltam {faltam} Shards para comprar isso."
COMPRA_JA_TEM = "Você já tem esse item."
COMPRA_LIMITE = "Você já tem o máximo de Selos de Proteção ({max})."
COMPRA_INDISPONIVEL = "Esse item não está à venda agora (sazonal ou exclusivo de conquista)."
COMPRA_ITEM = "Item não encontrado."
SEM_KIZA = "A Jornada só existe dentro de um servidor da Vulpus."


def sorteia(lista: list[str], seed: Optional[int] = None) -> str:
    return (random.Random(seed) if seed is not None else random).choice(lista)


def plural(n: int) -> str:
    return "" if n == 1 else "s"


def texto_daily(r: dict, rng_seed: Optional[int] = None) -> str:
    """Escolhe a mensagem do resgate que acabou de acontecer (primeiro dia, dia 7 ou um dia comum) e junta os avisos de selo e de sequência perdida."""
    if r["streak"] == 1 and not r.get("perdeu_sequencia") and r.get("sequencia_anterior", 0) == 0:
        base = DAILY_PRIMEIRO.format(shards=r["shards_do_dia"])
    elif r["posicao_ciclo"] == 7:
        base = DAILY_DIA7.format(shards=r["shards_do_dia"])
    else:
        base = sorteia(DAILY_OK, rng_seed).format(streak=r["streak"], shards=r["shards_do_dia"], plural=plural(r["streak"]))
    partes = [base]
    if r["protecoes_gastas"]:
        partes.append(PROTECAO_USADA.format(dias=r["protecoes_gastas"], plural=plural(r["protecoes_gastas"]), streak=r["streak"]))
    if r["perdeu_sequencia"]:
        partes.append(SEQUENCIA_PERDIDA.format(anterior=r["sequencia_anterior"]))
    return "\n".join(partes)
