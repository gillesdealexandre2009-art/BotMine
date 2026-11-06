"""Comparação de nomes para pegar quem se passa por outra pessoa (funções puras, testadas em tests/test_guarda_identidade.py).

Quem imita alguém troca letras por números ("L0cas"), põe símbolos, espaços e acentos ("L.u.c.a.s", "Lúcãs") ou repete letras. Aqui o nome
vira uma forma simples (sem acento, sem símbolo, letras parecidas iguais, sem letra repetida) e se compara a forma.
"""
from __future__ import annotations

import difflib
import re
import unicodedata

# letras que se imitam com números, símbolos e letras parecidas
PARECIDAS = str.maketrans({"0": "o", "1": "i", "3": "e", "4": "a", "5": "s", "7": "t", "8": "b", "9": "g", "@": "a", "$": "s", "!": "i", "|": "i", "¡": "i"})
# palavras que viram enfeite do nome ([KNT], staff, adm...) e não identificam a pessoa
ENFEITES = ("staff", "adm", "admin", "mod", "oficial", "official", "helper", "dono", "owner")


def forma(nome: str) -> str:
    """Forma simples do nome: minúsculo, sem acento, letras parecidas iguais, só letras e números, sem letra repetida em fileira."""
    base = unicodedata.normalize("NFKD", nome)
    base = "".join(c for c in base if not unicodedata.combining(c)).casefold().translate(PARECIDAS)
    base = re.sub(r"\[[^\]]{1,8}\]|\([^)]{1,8}\)|【[^】]{1,8}】", " ", base)  # [KNT], (VTX): tag de clã, não é o nome
    base = re.sub(r"[^a-z0-9]+", "", base)
    for e in ENFEITES:
        if base.startswith(e) and len(base) > len(e) + 2:
            base = base[len(e):]
        if base.endswith(e) and len(base) > len(e) + 2:
            base = base[: -len(e)]
    return re.sub(r"(.)\1+", r"\1", base)


def parecido(a: str, b: str, limite: float = 0.86) -> bool:
    """Os dois nomes parecem ser a mesma pessoa? Nomes muito curtos (menos de 4 letras) só valem se forem iguais."""
    fa, fb = forma(a), forma(b)
    if len(fa) < 4 or len(fb) < 4:
        return len(fa) >= 2 and a.casefold().strip() == b.casefold().strip()  # curtos: só nome idêntico ("Ana" e "Anna" são pessoas diferentes)
    if fa == fb:
        return True
    # nomes de 5 letras ou mais aceitam 1 letra trocada ("Lucas" e "Locas"); os de 4 só a forma igual
    return difflib.SequenceMatcher(None, fa, fb).ratio() >= (min(limite, 0.8) if min(len(fa), len(fb)) >= 5 else limite)


def quem_imita(nome: str, referencias: dict[int, str], proprio_id: int, limite: float = 0.86) -> list[int]:
    """Ids da lista de referência (id -> nome) que o nome parece imitar, sem contar a própria pessoa."""
    return [i for i, n in referencias.items() if i != proprio_id and parecido(nome, n, limite)]
