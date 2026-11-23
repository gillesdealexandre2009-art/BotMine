"""Antivácuo: regras PURAS (sem Discord, sem IA, sem custo). A Kiza só preenche o silêncio: cumprimento solto, curto, que ninguém respondeu.

- Só reconhece cumprimentos (lista fechada). Nada de guardar texto: a mensagem é lida na hora, só para classificar, e descartada.
- Limites justos: no máximo 1 resposta por pessoa a cada N horas e um teto por canal por hora; sempre sem menção.
"""
from __future__ import annotations

import random
import re
import unicodedata
from collections import deque
from typing import Optional

TAMANHO_MAX = 25  # mensagem longa não é "só um cumprimento"

# (tipo, expressão sobre o texto normalizado inteiro; aceita repetição de letras e um nome/emoji depois)
_PADROES: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("bom_dia", re.compile(r"^(bo+m+ di+a+|bodia|bomdia)( .{1,12})?$")),
    ("boa_tarde", re.compile(r"^(bo+a+ ta+r+de+|boatarde)( .{1,12})?$")),
    ("boa_noite", re.compile(r"^(bo+a+ noi+te+|boanoite)( .{1,12})?$")),
    ("boa_madrugada", re.compile(r"^bo+a+ madrugada( .{1,12})?$")),
    ("oi", re.compile(r"^(o+i+e*|ola+|oie|oiee+|e ai+|eae+|opa+|salve+|hey+|hello|hi)( .{1,12})?$")),
    ("alguem", re.compile(r"^(alguem ai\??|tem alguem( ai)?\??|ninguem\??)$")),
)


def normalizar(texto: str) -> str:
    t = unicodedata.normalize("NFKD", texto or "")
    t = "".join(c for c in t if not unicodedata.combining(c)).lower()
    t = re.sub(r"[^\w\s?]", " ", t, flags=re.UNICODE)  # tira pontuação e emoji, deixa o '?'
    t = re.sub(r"\s+", " ", t).strip()
    return t


def tipo_cumprimento(texto: str) -> Optional[str]:
    """O tipo do cumprimento ("bom_dia", "oi", ...) ou None se a mensagem não é só um cumprimento solto."""
    bruto = (texto or "").strip()
    if not bruto or len(bruto) > TAMANHO_MAX or "\n" in bruto or "http" in bruto.lower() or "<@" in bruto:
        return None
    norm = normalizar(bruto)
    if not norm:
        return None
    for tipo, padrao in _PADROES:
        if padrao.match(norm):
            return tipo
    return None


RESPOSTAS: dict[str, list[str]] = {
    "bom_dia": ["Bom dia, {nome}! ☀️ Como você tá?", "Bom diaaa, {nome}! Espero que seu dia seja ótimo 🧡", "Bom dia, {nome}! Já tomou café? ☕"],
    "boa_tarde": ["Boa tarde, {nome}! 🌤️ Tudo bem por aí?", "Boa tarde, {nome}! Como tá o seu dia?", "Boa tardeee, {nome}! 🧡"],
    "boa_noite": ["Boa noite, {nome}! 🌙 Como foi o seu dia?", "Boa noite, {nome}! Descansa bem depois 🧡", "Boa noiteee, {nome}! 🌙"],
    "boa_madrugada": ["Boa madrugada, {nome}! 🌌 Acordada(o) até agora? Cuida do sono!", "Madrugada por aqui também, {nome}! 🦊"],
    "oi": ["Oi, {nome}! 🦊 Tudo bem?", "Oiê, {nome}! Como você tá?", "E aí, {nome}! Chegou bem 🧡", "Olá, {nome}! Tudo certo por aí?"],
    "alguem": ["Tem sim, {nome}! 🦊 Pode falar.", "Estou por aqui, {nome}! O que você precisa?"],
}


def escolher_resposta(tipo: str, nome: str, ultima: str = "", rng: Optional[random.Random] = None) -> tuple[str, str]:
    """(texto pronto, id da variação). Não repete a última usada naquele tipo (se houver mais de uma)."""
    rng = rng or random
    modelos = RESPOSTAS.get(tipo) or RESPOSTAS["oi"]
    ids = [f"{tipo}.{i}" for i in range(len(modelos))]
    livres = [i for i, vid in enumerate(ids) if vid != ultima] or list(range(len(modelos)))
    i = rng.choice(livres)
    return modelos[i].format(nome=nome), ids[i]


class Limites:
    """Limite por pessoa (1 resposta a cada `pessoa_h` horas) e teto por canal (`teto_hora` por hora). Em memória: reiniciar o bot só zera o contador."""

    def __init__(self) -> None:
        self._pessoa: dict[tuple[int, int], int] = {}
        self._canal: dict[int, deque[int]] = {}

    def pode(self, canal_id: int, user_id: int, agora: int, pessoa_h: int, teto_hora: int) -> tuple[bool, str]:
        ultimo = self._pessoa.get((canal_id, user_id))
        if ultimo is not None and agora - ultimo < pessoa_h * 3600:
            return False, "pessoa"
        fila = self._canal.setdefault(canal_id, deque())
        while fila and agora - fila[0] >= 3600:
            fila.popleft()
        if len(fila) >= teto_hora:
            return False, "canal"
        return True, ""

    def registrar(self, canal_id: int, user_id: int, agora: int) -> None:
        self._pessoa[(canal_id, user_id)] = agora
        self._canal.setdefault(canal_id, deque()).append(agora)
        if len(self._pessoa) > 5000:  # não cresce sem fim
            corte = agora - 86400
            self._pessoa = {k: v for k, v in self._pessoa.items() if v >= corte}


def na_faixa(hora: int, ini: int, fim: int) -> bool:
    """`hora` (0 a 23) dentro de [ini, fim); ini < fim = faixa no mesmo dia, ini > fim = vira a noite."""
    if ini == fim:
        return True
    return ini <= hora < fim if ini < fim else (hora >= ini or hora < fim)
