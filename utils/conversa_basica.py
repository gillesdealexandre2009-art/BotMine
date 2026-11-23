"""Modo básico da conversa da Kiza em servidor parceiro: respostas prontas por intenção (sem IA, custo zero). Regras puras.

Só roda quando alguém MENCIONA a Kiza (ou fala no canal que o admin escolheu chamando por "kiza"). A mensagem é lida na hora para achar a intenção e descartada.
"""
from __future__ import annotations

import random
import re
from typing import Optional

from utils.antivacuo import normalizar, tipo_cumprimento

_INTENCOES: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("ajuda", re.compile(r"\b(ajuda|ajudar|socorro|como funciona|o que (voce|vc) faz|comandos?)\b")),
    ("quem_e", re.compile(r"\b(quem (e|eh) (voce|vc)|voce e quem|seu nome|te chama)\b")),
    ("obrigado", re.compile(r"\b(obrigad[oa]|valeu|vlw|brigad[oa])\b")),
    ("tchau", re.compile(r"\b(tchau|ate mais|ate logo|fui|flw|xau)\b")),
    ("como_vai", re.compile(r"\b(tudo bem|como (voce )?(vai|esta|ta)|td bem|beleza)\b")),
)

RESPOSTAS: dict[str, list[str]] = {
    "cumprimento": ["Oi, {nome}! 🦊 Em que posso ajudar?", "Oie, {nome}! Tô por aqui. 🧡", "Olá, {nome}! Pode falar."],
    "ajuda": ["Eu sou a Kiza! Cuido da parceria com a VULPUS e posso conversar por aqui. Pra configurar o que eu faço, o admin do servidor usa o Painel da Kiza no site da VULPUS.",
              "Posso bater um papo, responder cumprimentos e animar o canal com perguntas, se o admin ligar. As funções ficam no Painel da Kiza (site da VULPUS)."],
    "quem_e": ["Eu sou a Kiza, a raposa assistente da VULPUS! 🦊 Fico de olho na parceria e tento deixar o servidor mais animado.", "Kiza, prazer! Sou a mascote e assistente da comunidade VULPUS. 🦊"],
    "obrigado": ["Imagina, {nome}! 🧡", "De nada! Qualquer coisa é só chamar. 🦊"],
    "tchau": ["Até mais, {nome}! 👋", "Tchau, tchau! Volta sempre. 🦊"],
    "como_vai": ["Tô bem, {nome}! E você? 🧡", "Tudo certo por aqui! Como você tá?"],
    "padrao": ["Hmm, essa eu não sei responder sozinha. 😅 Se o admin ligar o modo IA no painel, eu consigo conversar melhor.", "Ainda sou meio simples por aqui: sei cumprimentar e ajudar com o básico. 🦊"],
}


def intencao(texto: str) -> str:
    """"cumprimento", "ajuda", "quem_e", "obrigado", "tchau", "como_vai" ou "padrao". Tira a menção da Kiza antes de olhar."""
    limpo = normalizar(re.sub(r"<@!?\d+>", " ", texto or "").replace("kiza", " "))
    if not limpo or tipo_cumprimento(limpo):
        return "cumprimento"
    for nome, padrao in _INTENCOES:
        if padrao.search(limpo):
            return nome
    return "padrao"


def responder(texto: str, nome: str, rng: Optional[random.Random] = None) -> str:
    rng = rng or random
    modelos = RESPOSTAS[intencao(texto)]
    return rng.choice(modelos).format(nome=nome)
