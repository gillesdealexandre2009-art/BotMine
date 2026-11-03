"""Memória da Kiza: quando dois fatos dizem a mesma coisa (funções puras, testadas em tests/test_memoria_kiza.py).

O modelo às vezes reescreve o mesmo fato com outras palavras ("gosta de vermelho e lua" / "curte vermelho, lua"). Para não virar
uma lista repetida, compara as palavras que importam: muito em comum (ou um contido no outro) = o mesmo fato.
"""
from __future__ import annotations

import re
import unicodedata

# palavras que não dizem nada sozinhas (e verbos de gosto, que variam à toa)
VAZIAS = frozenset(
    "a o as os um uma uns umas de da do das dos e ou em no na nos nas por pra pro para com sem que se ele ela eles elas dele dela "
    "seu sua seus suas tem ter tambem muito muita bem mais ja e eh esta estao foi ser sao gosta gostam curte curtem ama adora adoram "
    "prefere gosto chama chamado chamada nome isso esse essa este esta tipo coisa coisas mesmo bastante".split()
)


def palavras(texto: str) -> set[str]:
    base = unicodedata.normalize("NFKD", texto.lower())
    base = "".join(c for c in base if not unicodedata.combining(c))
    return {p for p in re.findall(r"[a-z0-9]+", base) if len(p) > 1 and p not in VAZIAS}


def parecido(a: str, b: str) -> bool:
    """Dizem a mesma coisa? Metade das palavras em comum, ou quase todas as do menor contidas no maior."""
    pa, pb = palavras(a), palavras(b)
    if not pa or not pb:
        return a.strip().lower() == b.strip().lower()
    comum = len(pa & pb)
    menor = min(len(pa), len(pb))
    return comum / len(pa | pb) >= 0.5 or (menor >= 2 and comum / menor >= 0.8)


def sobra_do_novo(novo: str, antigo: str) -> bool:
    """O fato novo traz algo que o antigo não tinha? (Se não traz, não vale a pena trocar.)"""
    return bool(palavras(novo) - palavras(antigo))
