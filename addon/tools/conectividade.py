"""Confere se um modelo de arma está INTEIRO: todo cubo precisa encostar (ou se sobrepor) a outro até chegar ao cabo, sem peças soltas flutuando.

Usa a caixa que envolve cada cubo (para cubo girado, a caixa dos dois sentidos de giro, já que o sinal do giro no jogo não é verificado aqui) com uma
folga pequena. Devolve a lista de grupos soltos (cada grupo = índices de cubos) que NÃO tocam o grupo que contém o cabo.
"""
from __future__ import annotations

import itertools
import math

FOLGA = 0.12


def _caixa(c):
    ox, oy, oz = c["o"]
    w, h, d = c["s"]
    lo = [ox, oy, oz]
    hi = [ox + w, oy + h, oz + d]
    r = c.get("r")
    if not r:
        return lo, hi
    piv = c.get("p") or (ox + w / 2, oy + h / 2, oz + d / 2)
    pontos = []
    for sx, sy, sz in itertools.product((0, 1), repeat=3):
        p = [ox + w * sx - piv[0], oy + h * sy - piv[1], oz + d * sz - piv[2]]
        for sinal in (1, -1):
            rx, ry, rz = (math.radians(a * sinal) for a in r)
            x, y, z = p
            y, z = y * math.cos(rx) - z * math.sin(rx), y * math.sin(rx) + z * math.cos(rx)
            x, z = x * math.cos(ry) + z * math.sin(ry), -x * math.sin(ry) + z * math.cos(ry)
            x, y = x * math.cos(rz) - y * math.sin(rz), x * math.sin(rz) + y * math.cos(rz)
            pontos.append((x + piv[0], y + piv[1], z + piv[2]))
    return [min(p[i] for p in pontos) for i in range(3)], [max(p[i] for p in pontos) for i in range(3)]


def _tocam(a, b):
    return all(a[0][i] - FOLGA <= b[1][i] and b[0][i] - FOLGA <= a[1][i] for i in range(3))


def grupos_soltos(cubos, ancora=0):
    """Índices dos cubos que não se ligam, por contato em cadeia, ao cubo `ancora` (por padrão o primeiro: o cabo)."""
    caixas = [_caixa(c) for c in cubos]
    visto = {ancora}
    fila = [ancora]
    while fila:
        i = fila.pop()
        for j in range(len(cubos)):
            if j not in visto and _tocam(caixas[i], caixas[j]):
                visto.add(j)
                fila.append(j)
    return [i for i in range(len(cubos)) if i not in visto]
