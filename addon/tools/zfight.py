"""Tira a "briga de textura" (z-fighting) dos modelos: quando dois cubos do MESMO osso têm faces no mesmo plano, apontando para o mesmo lado e se
sobrepondo, o jogo não sabe qual desenhar e as duas piscam/se misturam. A cura é fazer a face do cubo que vem DEPOIS na lista saltar uns centésimos
de pixel para fora, só nela (não é `inflate`: o cubo não engorda nos outros lados e o desenho continua o mesmo a olho nu).

Só mexe em cubos sem rotação (cubo girado quase nunca cai no mesmo plano de outro). Faces que se encostam por lados opostos ficam por dentro da
peça, não aparecem e não brigam: são ignoradas.

Funciona sobre a lista de cubos já no formato JSON da geometria (`origin`/`size`), para valer igual para armas, armaduras e qualquer geometria nova.
Também serve de verificação: `contar(cubos)` devolve quantos pares ainda brigam.
"""
from __future__ import annotations

import itertools

PASSO = 0.04   # quanto cada "andar" de face sobe (em pixels do modelo; 1 px = 1/16 de bloco)
FOLGA = 1e-3   # tolerância para considerar dois planos como o mesmo / uma sobreposição como real
ANDARES_MAX = 12


def _lados(cubo):
    """(eixo, sinal, plano, (a0,a1), (b0,b1)) das seis faces do cubo (sinal -1 = face do lado de baixo do eixo, +1 = do lado de cima)."""
    o, s = cubo["origin"], cubo["size"]
    for ax in range(3):
        a, b = [i for i in range(3) if i != ax]
        yield ax, -1, o[ax], (o[a], o[a] + s[a]), (o[b], o[b] + s[b])
        yield ax, 1, o[ax] + s[ax], (o[a], o[a] + s[a]), (o[b], o[b] + s[b])


def _sobrepoe(r1, r2):
    return min(r1[0][1], r2[0][1]) - max(r1[0][0], r2[0][0]) > FOLGA and min(r1[1][1], r2[1][1]) - max(r1[1][0], r2[1][0]) > FOLGA


def _brigam(a, b):
    """Há alguma face de `a` e de `b` no mesmo plano, do mesmo lado, com sobreposição?"""
    fb = list(_lados(b))
    for ax, sg, pl, ra, rb in _lados(a):
        for ax2, sg2, pl2, ra2, rb2 in fb:
            if ax == ax2 and sg == sg2 and abs(pl - pl2) < FOLGA and _sobrepoe((ra, rb), (ra2, rb2)):
                return True
    return False


def contar(cubos) -> int:
    """Quantos pares de cubos (sem rotação) ainda têm faces brigando."""
    fixos = [c for c in cubos if not c.get("rotation")]
    return sum(1 for a, b in itertools.combinations(fixos, 2) if _brigam(a, b))


def _subir_face(cubo, ax, sg, quanto):
    o, s = list(cubo["origin"]), list(cubo["size"])
    if sg > 0:
        s[ax] += quanto
    else:
        o[ax] -= quanto
        s[ax] += quanto
    cubo["origin"] = [round(v, 4) for v in o]
    cubo["size"] = [round(v, 4) for v in s]


def _livre(cubo, ax, sg, feitos) -> bool:
    """A face (ax, sg) do cubo não briga com nenhuma face de cubo já ajustado?"""
    face = next(f for f in _lados(cubo) if f[0] == ax and f[1] == sg)
    for outro in feitos:
        for f2 in _lados(outro):
            if f2[0] == ax and f2[1] == sg and abs(f2[2] - face[2]) < PASSO * 0.75 and _sobrepoe((face[3], face[4]), (f2[3], f2[4])):
                return False
    return True


def separar(cubos: list) -> list:
    """Corrige `cubos` NO LUGAR (e devolve a mesma lista): cada face que brigava com uma anterior sobe os andares necessários para ficar livre.
    Como subir uma face pode criar uma sobreposição nova em outra (o cubo cresce), repete até nada mais mudar."""
    feitos: list = []
    for cubo in cubos:
        if cubo.get("rotation"):
            continue
        for _ in range(6):
            mudou = False
            for ax in range(3):
                for sg in (-1, 1):
                    if _livre(cubo, ax, sg, feitos):
                        continue
                    for andar in range(1, ANDARES_MAX + 1):
                        alvo = {"origin": list(cubo["origin"]), "size": list(cubo["size"])}
                        _subir_face(alvo, ax, sg, PASSO)
                        cubo["origin"], cubo["size"] = alvo["origin"], alvo["size"]
                        mudou = True
                        if _livre(cubo, ax, sg, feitos):
                            break
            if not mudou:
                break
        feitos.append(cubo)
    return cubos


def separar_por_osso(ossos: list) -> list:
    """Aplica `separar` osso a osso numa lista de ossos de geometria (a cabeça e o chapéu da armadura contam como um osso só: giram juntos)."""
    grupos: dict = {}
    for osso in ossos:
        grupos.setdefault("head" if osso["name"] in ("head", "hat") else osso["name"], []).extend(osso.get("cubes", []))
    for cubos in grupos.values():
        separar(cubos)
    return ossos
