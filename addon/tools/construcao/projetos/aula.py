"""AULA: 50 construções-exemplo, variadas e aleatórias, para o dono reformar no mundo pessoal dele. Cada uma é um diorama sobre um plinto
(grama), com blocos de forma (escada, laje, alçapão, cerca, parede). O que ele mudar me ensina o estilo dele.

Uso: python aula.py   (gera as 50 em .saida/aula/, com validação) | importado por empacotar_aula.py
"""
from __future__ import annotations

import json
import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from construcao.cena import Cena, Paleta, escada, laje, LESTE, NORTE, OESTE, SUL  # noqa: E402
SAIDA_AULA = Path(__file__).resolve().parents[1] / ".saida" / "aula"

M = "minecraft:"
GRAMA = Paleta([(M + "grass_block", 8), (M + "moss_block", 0.8), (M + "podzol", 0.4)], 1)
PEDRA = Paleta([(M + "stone_bricks", 4), (M + "mossy_stone_bricks", 1.5), (M + "cracked_stone_bricks", 1), (M + "cobblestone", 1)], 2)
FLORES = Paleta([(M + "pink_tulip", 3), (M + "allium", 2), (M + "azure_bluet", 2), (M + "short_grass", 7), (M + "air", 22)], 3)
MADEIRAS = {"carvalho": "oak", "pinheiro": "spruce", "betula": "birch", "negro": "dark_oak", "cerejeira": "cherry"}


def plinto(c: Cena, x0: int, z0: int, x1: int, z1: int, flores: bool = True) -> None:
    """Chão do diorama: um tablado de grama com 1 de terra por baixo e flores soltas."""
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            c.ponto(x, -1, z, M + "dirt")
            c.ponto(x, 0, z, GRAMA)
    if flores:
        for x in range(x0, x1 + 1):
            for z in range(z0, z1 + 1):
                if (x + z) % 2 == 0:
                    c.ponto(x, 1, z, FLORES)


def limpa_flores(c: Cena, x0: int, z0: int, x1: int, z1: int) -> None:
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            b = c.pegar(x, 1, z)
            if b is not None and any(k in str(b) for k in ("tulip", "allium", "azure", "short_grass")):
                c.ponto(x, 1, z, M + "air")


def telhado_quatro_aguas(c: Cena, x1: int, z1: int, x2: int, z2: int, y: int, st: str, cheio: str, beiral: int = 1, limite: int | None = None) -> int:
    """Telhado de quatro águas (escadas em anéis que encolhem). Com `limite`, para depois de N anéis e fecha o topo com um terraço (para o próximo andar do pagode)."""
    xa, xb, za, zb = x1 - beiral, x2 + beiral, z1 - beiral, z2 + beiral
    i = 0
    while xa + i <= xb - i and za + i <= zb - i and (limite is None or i < limite):
        a, b, p, q = xa + i, xb - i, za + i, zb - i
        for x in range(a, b + 1):
            c.ponto(x, y + i, p, escada(st, SUL))
            c.ponto(x, y + i, q, escada(st, NORTE))
        for z in range(p, q + 1):
            c.ponto(a, y + i, z, escada(st, LESTE))
            c.ponto(b, y + i, z, escada(st, OESTE))
        if a == b or p == q:
            c.caixa(a, y + i, p, b, y + i, q, cheio)
        i += 1
    if limite is not None:
        c.caixa(xa + i, y + i - 1, za + i, xb - i, y + i - 1, zb - i, cheio)
    elif (xb - xa) % 2 == 0 and (zb - za) % 2 == 0:
        c.ponto((xa + xb) // 2, y + i - 1, (za + zb) // 2, cheio)
    return y + i


def cone(c: Cena, cx: int, cz: int, y: int, raio: int, st: str, cheio: str) -> None:
    """Telhado cônico por anéis de escada, de raio `raio` até a ponta."""
    r = raio
    while r >= 0:
        for ang in range(0, 360, 3):
            a = math.radians(ang)
            x, z = round(cx + math.cos(a) * r), round(cz + math.sin(a) * r)
            if r == 0:
                c.ponto(x, y, z, cheio)
            else:
                d = abs(math.cos(a)) >= abs(math.sin(a))
                c.ponto(x, y, z, escada(st, OESTE if math.cos(a) > 0 else LESTE) if d else escada(st, NORTE if math.sin(a) > 0 else SUL))
        r -= 1
        y += 1


# ----------------------------------------------------------------------------------------------- casas
def casa(nome: str, seed: int, estilo: str, larg: int, prof: int, andares: int = 1, telhado: str = "duas_aguas") -> Cena:
    rnd = random.Random(seed)
    c = Cena(nome, seed)
    plinto(c, 0, 0, larg + 5, prof + 5)
    ox, oz = 3, 3
    if estilo == "enxaimel":
        base, canto, parede, tel_st, tel_c = M + "stone_bricks", M + "stripped_spruce_log", M + "oak_planks", M + "spruce_stairs", M + "spruce_planks"
    elif estilo == "pedra":
        base, canto, parede, tel_st, tel_c = M + "cobblestone", M + "stripped_oak_log", M + "stone_bricks", M + "stone_brick_stairs", M + "stone_bricks"
    elif estilo == "madeira":
        base, canto, parede, tel_st, tel_c = M + "stone_bricks", M + "stripped_dark_oak_log", M + "spruce_planks", M + "dark_oak_stairs", M + "dark_oak_planks"
    elif estilo == "japonesa":
        base, canto, parede, tel_st, tel_c = M + "stone_bricks", M + "stripped_dark_oak_log", M + "white_concrete", M + "stone_brick_stairs", M + "stone_bricks"
    else:  # fazenda
        base, canto, parede, tel_st, tel_c = M + "cobblestone", M + "stripped_birch_log", M + "birch_planks", M + "brick_stairs", M + "bricks"
    h = 4 * andares
    x1, z1 = ox + larg - 1, oz + prof - 1
    limpa_flores(c, ox - 1, oz - 1, x1 + 1, z1 + 1)
    c.caixa(ox, 1, oz, x1, 1, z1, base)
    c.oca(ox, 2, oz, x1, h, z1, parede, piso=False, teto=False)
    for xx in (ox, x1):
        for zz in (oz, z1):
            c.caixa(xx, 2, zz, xx, h, zz, canto)
    for y in range(2, h + 1, 4 if andares > 1 else 99):
        c.caixa(ox, y, oz, x1, y, oz, canto)
    if andares > 1:
        c.oca(ox, 5, oz, x1, 5, z1, canto, piso=True, teto=False)
    # porta (vão) e janelas
    pm = (ox + x1) // 2
    c.limpar(pm, 2, z1, pm, 3, z1)
    c.ponto(pm, 4, z1, escada(M + "oak_stairs", SUL, True))
    for a in range(andares):
        y0 = 3 + 4 * a
        for xx in range(ox + 2, x1 - 1, 3):
            if abs(xx - pm) > 1:
                c.ponto(xx, y0, z1, M + "glass_pane")
                c.ponto(xx, y0, oz, M + "glass_pane")
        for zz in range(oz + 2, z1 - 1, 3):
            c.ponto(ox, y0, zz, M + "glass_pane")
            c.ponto(x1, y0, zz, M + "glass_pane")
    # degrau da porta, caminho e lanterna
    c.ponto(pm, 1, z1 + 1, laje(M + "stone_brick_slab"))
    for zz in range(z1 + 2, z1 + 5):
        c.ponto(pm, 0, zz, M + "grass_path")
        c.ponto(pm, 1, zz, M + "air")
    c.ponto(pm - 1, 3, z1 + 1, ("minecraft:lantern", {"hanging": False}))
    c.ponto(pm - 1, 2, z1 + 1, M + "spruce_fence")
    c.ponto(pm - 1, 1, z1 + 1, M + "spruce_fence")
    # telhado
    ty = h + 1
    if telhado == "duas_aguas":
        c.telhado_duas_aguas(ox, oz, x1, z1, ty, tel_st, tel_c, eixo="x", beiral=1)
        for z in range(oz, z1 + 1):
            for yy in range(ty, ty + prof // 2 + 1):
                pass
        if estilo in ("pedra", "enxaimel"):
            c.caixa(x1 - 1, ty, oz + 1, x1 - 1, ty + 3, oz + 1, M + "stone_bricks")  # chaminé
            c.ponto(x1 - 1, ty + 4, oz + 1, M + "campfire")
    elif telhado == "quatro_aguas":
        telhado_quatro_aguas(c, ox, oz, x1, z1, ty, tel_st, tel_c, beiral=1)
    else:  # pagode de dois níveis
        c.caixa(ox, ty, oz, x1, ty, z1, parede)
        topo = telhado_quatro_aguas(c, ox, oz, x1, z1, ty, tel_st, tel_c, beiral=2, limite=2)
        c.oca(ox + 1, topo, oz + 1, x1 - 1, topo + 3, z1 - 1, parede, piso=False, teto=False)
        for xx in (ox + 1, x1 - 1):
            for zz in (oz + 1, z1 - 1):
                c.caixa(xx, topo, zz, xx, topo + 3, zz, canto)
        c.caixa(ox + 1, topo + 4, oz + 1, x1 - 1, topo + 4, z1 - 1, parede)
        telhado_quatro_aguas(c, ox + 1, oz + 1, x1 - 1, z1 - 1, topo + 4, tel_st, tel_c, beiral=2)
    return c


def casa_torre(nome: str, seed: int, raio: int = 4, alt: int = 12) -> Cena:
    c = Cena(nome, seed)
    plinto(c, 0, 0, raio * 2 + 6, raio * 2 + 6)
    cx = cz = raio + 3
    limpa_flores(c, 0, 0, raio * 2 + 6, raio * 2 + 6)
    c.cilindro(cx, 1, cz, raio + 0.4, 2, M + "cobblestone")
    pedra = Paleta([(M + "stone_bricks", 4), (M + "mossy_stone_bricks", 1.5), (M + "cracked_stone_bricks", 1)], seed)
    c.cilindro(cx, 3, cz, raio + 0.2, alt, pedra, oco=True)
    c.limpar(cx - 1, 3, cz + raio - 1, cx + 1, 4, cz + raio + 1)
    for y in range(6, alt, 4):
        c.ponto(cx + raio, y, cz, M + "glass_pane")
        c.ponto(cx - raio, y, cz, M + "glass_pane")
    for y in range(3, alt + 3, 4):
        c.cilindro(cx, y, cz, raio - 1, 1, M + "spruce_planks")
    c.helice(cx, 3, cz, raio - 1, alt - 1, escada(M + "spruce_stairs", LESTE))
    cone(c, cx, cz, alt + 3, raio + 1, M + "dark_oak_stairs", M + "dark_oak_planks")
    c.ponto(cx, alt + 3 + raio + 1, cz, M + "lightning_rod")
    return c


def casa_arvore(nome: str, seed: int) -> Cena:
    c = Cena(nome, seed)
    plinto(c, 0, 0, 22, 22)
    limpa_flores(c, 0, 0, 22, 22)
    folha = Paleta([(M + "oak_leaves", 9)], seed)
    for dx, dz in ((0, 0), (1, 0), (0, 1), (1, 1)):
        c.caixa(10 + dx, 1, 10 + dz, 10 + dx, 12, 10 + dz, M + "oak_log")
    c.esfera(11, 14, 11, 6.5, folha)
    c.caixa(7, 8, 7, 15, 8, 15, M + "spruce_planks")
    c.oca(8, 9, 8, 14, 12, 14, M + "oak_planks", piso=False, teto=False)
    c.limpar(11, 9, 14, 11, 10, 14)
    c.telhado_duas_aguas(7, 7, 15, 15, 13, M + "spruce_stairs", M + "spruce_planks", eixo="x", beiral=1)
    c.escada_reta(11, 1, 5, 7, 0, 1, M + "oak_stairs", M + "oak_planks")
    c.ponto(12, 12, 14, M + "lantern")
    return c


# ----------------------------------------------------------------------------------------------- árvores
def arvore_tipo(nome: str, seed: int, tipo: str) -> Cena:
    rnd = random.Random(seed)
    c = Cena(nome, seed)
    plinto(c, 0, 0, 18, 18)
    limpa_flores(c, 0, 0, 18, 18)
    cx = cz = 9
    log, fol = {"carvalho": (M + "oak_log", M + "oak_leaves"), "cerejeira": (M + "cherry_log", M + "cherry_leaves"), "pinheiro": (M + "spruce_log", M + "spruce_leaves"),
                "betula": (M + "birch_log", M + "birch_leaves"), "negro": (M + "dark_oak_log", M + "dark_oak_leaves"), "salgueiro": (M + "oak_log", M + "jungle_leaves")}[tipo]
    folhas = Paleta([(fol, 10)], seed)
    if tipo == "pinheiro":
        alt = 14
        c.caixa(cx, 1, cz, cx, alt, cz, log)
        for i, r in enumerate((1, 2, 3, 4, 3, 4, 2, 3, 2, 1, 1)):
            c.cilindro(cx, 3 + i, cz, r + 0.3, 1, folhas)
        c.ponto(cx, alt + 1, cz, fol)
    elif tipo == "negro":
        for dx in (0, 1):
            for dz in (0, 1):
                c.caixa(cx + dx, 1, cz + dz, cx + dx, 7, cz + dz, log)
        for dx, dz in ((-1, 0), (2, 1), (1, -1), (0, 2)):
            c.ponto(cx + dx, 1, cz + dz, M + "dark_oak_stairs") if False else None
        c.esfera(cx, 9, cz, 5.5, folhas)
        c.cilindro(cx, 6, cz, 4.8, 2, folhas)
    elif tipo == "salgueiro":
        c.caixa(cx, 1, cz, cx, 7, cz, log)
        c.esfera(cx, 8, cz, 4.2, folhas, meia=True)
        for ang in range(0, 360, 30):
            a = math.radians(ang)
            x, z = round(cx + math.cos(a) * 2.6), round(cz + math.sin(a) * 2.6)
            for y in range(4, 8):
                if rnd.random() < 0.85:
                    c.ponto(x, y, z, M + "jungle_leaves")
    else:
        alt = {"carvalho": 6, "cerejeira": 6, "betula": 8}[tipo]
        c.caixa(cx, 1, cz, cx, alt, cz, log)
        c.esfera(cx, alt + 1, cz, 3.6 if tipo != "betula" else 3.0, folhas)
        c.esfera(cx + 2, alt - 1, cz + 1, 2.2, folhas)
        c.esfera(cx - 2, alt, cz - 1, 2.2, folhas)
        for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):  # raízes aparentes (pé da árvore)
            c.ponto(cx + dx, 1, cz + dz, escada(M + "oak_stairs" if tipo != "cerejeira" else M + "cherry_stairs", {(1, 0): OESTE, (-1, 0): LESTE, (0, 1): NORTE, (0, -1): SUL}[(dx, dz)], False))
    return c


def moita(nome: str, seed: int) -> Cena:
    c = Cena(nome, seed)
    plinto(c, 0, 0, 14, 14, flores=False)
    rnd = random.Random(seed)
    for _ in range(6):
        x, z = rnd.randint(3, 11), rnd.randint(3, 11)
        c.esfera(x, 2, z, rnd.uniform(1.4, 2.4), Paleta([(M + "azalea_leaves", 5), (M + "flowering_azalea_leaves", 3), (M + "oak_leaves", 2)], seed + x))
    return c


def canteiro(nome: str, seed: int) -> Cena:
    c = Cena(nome, seed)
    plinto(c, 0, 0, 16, 12, flores=False)
    c.oca(3, 1, 3, 13, 1, 9, M + "oak_planks", piso=False, teto=False)
    for x in range(4, 13):
        for z in range(4, 9):
            c.ponto(x, 1, z, M + "dirt")
            c.ponto(x, 2, z, Paleta([(M + "pink_tulip", 2), (M + "allium", 2), (M + "azure_bluet", 2), (M + "red_tulip", 2), (M + "oxeye_daisy", 2), (M + "air", 1)], seed + x * 7 + z))
    return c


def rochas(nome: str, seed: int) -> Cena:
    rnd = random.Random(seed)
    c = Cena(nome, seed)
    plinto(c, 0, 0, 20, 20, flores=False)
    mat = Paleta([(M + "stone", 4), (M + "andesite", 3), (M + "cobblestone", 2), (M + "mossy_cobblestone", 2), (M + "tuff", 1)], seed)
    for (cx, cz, r, h) in ((10, 10, 5, 8), (15, 7, 3.2, 5), (6, 14, 3.5, 5)):
        for x in range(int(cx - r) - 1, int(cx + r) + 2):
            for z in range(int(cz - r) - 1, int(cz + r) + 2):
                d = math.hypot(x - cx, z - cz)
                if d <= r:
                    alt = int(h * (1 - (d / r) ** 1.7) * (0.8 + rnd.random() * 0.3)) + 1
                    for y in range(1, alt + 1):
                        c.ponto(x, y, z, mat)
    return c


def lagoa(nome: str, seed: int) -> Cena:
    rnd = random.Random(seed)
    c = Cena(nome, seed)
    plinto(c, 0, 0, 22, 22, flores=False)
    cx = cz = 11
    for x in range(22):
        for z in range(22):
            d = math.hypot(x - cx, (z - cz) * 1.2)
            if d < 6.5 + math.sin(x * 0.6) * 1.2:
                c.ponto(x, 0, z, M + "water")
                c.ponto(x, -1, z, M + "clay")
            elif d < 8.2:
                c.ponto(x, 0, z, Paleta([(M + "sand", 3), (M + "gravel", 1), (M + "coarse_dirt", 1)], seed + x))
    for _ in range(9):
        a = rnd.random() * 6.28
        x, z = round(cx + math.cos(a) * 8), round(cz + math.sin(a) * 6.5)
        c.ponto(x, 1, z, M + "bamboo")
    c.ponto(cx + 2, 1, cz, M + "lily_pad")
    return c


# ----------------------------------------------------------------------------------------------- props
def prop_base(nome: str, seed: int, tam: int = 14) -> Cena:
    c = Cena(nome, seed)
    plinto(c, 0, 0, tam, tam, flores=False)
    return c


def poste(nome: str, seed: int) -> Cena:
    c = prop_base(nome, seed, 10)
    c.poste(5, 5, altura=5, direcao=(1, 0), braco=2)
    return c


def banco(nome: str, seed: int) -> Cena:
    c = prop_base(nome, seed, 12)
    for x in range(4, 9):
        c.ponto(x, 1, 6, escada(M + "spruce_stairs", SUL))
    c.ponto(3, 1, 6, M + "spruce_fence")
    c.ponto(9, 1, 6, M + "spruce_fence")
    c.poste(10, 7, altura=4, direcao=(-1, 0), braco=1)
    return c


def poco(nome: str, seed: int) -> Cena:
    c = prop_base(nome, seed, 14)
    c.oca(5, 1, 5, 8, 2, 8, M + "stone_bricks", piso=False, teto=False)
    c.caixa(6, 0, 6, 7, 1, 7, M + "water")
    for dx in (5, 8):
        for dz in (5, 8):
            c.caixa(dx, 3, dz, dx, 5, dz, M + "spruce_fence")
    c.caixa(5, 6, 5, 8, 6, 8, M + "spruce_slab") if False else c.caixa(5, 6, 5, 8, 6, 8, laje(M + "spruce_slab"))
    c.ponto(6, 5, 6, M + "chain") if False else None
    return c


def fonte(nome: str, seed: int) -> Cena:
    c = prop_base(nome, seed, 16)
    c.cilindro(8, 1, 8, 5.5, 1, M + "stone_bricks", oco=True)
    c.cilindro(8, 1, 8, 4.5, 1, M + "water")
    c.cilindro(8, 2, 8, 1.2, 1, M + "polished_andesite")
    c.caixa(8, 3, 8, 8, 5, 8, M + "chiseled_stone_bricks")
    c.cilindro(8, 6, 8, 2.2, 1, M + "stone_brick_slab", oco=False)
    c.ponto(8, 7, 8, M + "water")
    return c


def barraca(nome: str, seed: int) -> Cena:
    c = prop_base(nome, seed, 16)
    rnd = random.Random(seed)
    cor = rnd.choice(["red", "orange", "blue", "pink", "yellow"])
    for x in (4, 12):
        for z in (4, 9):
            c.caixa(x, 1, z, x, 4, z, M + "spruce_fence")
    for y, z in ((5, 4), (4, 5), (3, 6)):
        pass
    for z in range(3, 11):
        y = 5 if z < 7 else 4
        for x in range(3, 14):
            c.ponto(x, y, z, M + f"{cor}_wool" if (x + z) % 2 else M + "white_wool")
    c.caixa(5, 1, 8, 11, 2, 9, M + "oak_planks")
    c.caixa(5, 3, 8, 11, 3, 8, laje(M + "oak_slab"))
    for x in (6, 8, 10):
        c.ponto(x, 4, 4, ("minecraft:lantern", {"hanging": True}))
    return c


def portao_cerca(nome: str, seed: int) -> Cena:
    c = prop_base(nome, seed, 18)
    for x in list(range(1, 7)) + list(range(11, 17)):
        c.ponto(x, 1, 8, M + "spruce_fence")
    for x in (7, 10):
        c.caixa(x, 1, 8, x, 4, 8, M + "stripped_spruce_log")
    c.caixa(7, 5, 8, 10, 5, 8, M + "spruce_planks")
    c.ponto(8, 6, 8, M + "spruce_slab")
    c.ponto(9, 6, 8, M + "spruce_slab")
    c.ponto(7, 4, 9, ("minecraft:lantern", {"hanging": True}))
    c.ponto(10, 4, 9, ("minecraft:lantern", {"hanging": True}))
    for x in range(8, 10):
        c.ponto(x, 0, 8, M + "grass_path")
    return c


def placa(nome: str, seed: int) -> Cena:
    c = prop_base(nome, seed, 10)
    c.caixa(5, 1, 5, 5, 4, 5, M + "spruce_fence")
    for (dy, dx) in ((4, 1), (3, -1)):
        c.ponto(5 + dx, dy, 5, M + "spruce_planks")
        c.ponto(5 + dx * 2, dy, 5, M + "spruce_planks")
    c.ponto(5, 5, 5, M + "lantern")
    return c


def ponte(nome: str, seed: int) -> Cena:
    c = Cena(nome, seed)
    plinto(c, 0, 0, 24, 14, flores=False)
    for x in range(8, 17):
        for z in range(4, 11):
            c.ponto(x, 0, z, M + "water")
            c.ponto(x, -1, z, M + "clay")
    for x in range(4, 21):
        d = abs(x - 12)
        y = 1 + max(0, 4 - d // 2)
        for z in (6, 7, 8):
            c.ponto(x, y, z, M + "stone_bricks")
        for z in (5, 9):
            c.ponto(x, y + 1, z, M + "stone_brick_wall")
        if d >= 5:
            for yy in range(1, y):
                for z in (6, 7, 8):
                    c.ponto(x, yy, z, M + "stone_bricks")
    for x in (7, 17):
        c.ponto(x, 4, 5, M + "stone_brick_wall") if False else None
    c.ponto(5, 3, 5, M + "lantern")
    return c


def escadaria(nome: str, seed: int) -> Cena:
    c = Cena(nome, seed)
    plinto(c, 0, 0, 16, 20, flores=False)
    for i in range(8):
        for x in range(5, 12):
            c.ponto(x, 1 + i, 3 + i * 2, escada(M + "stone_brick_stairs", SUL, True) if False else escada(M + "stone_brick_stairs", SUL))
            c.ponto(x, 1 + i, 4 + i * 2, M + "stone_bricks")
            for y in range(1, i + 1):
                c.ponto(x, y, 3 + i * 2, M + "stone_bricks")
                c.ponto(x, y, 4 + i * 2, M + "stone_bricks")
    for i in range(0, 8):
        c.caixa(4, 1 + i, 3 + i * 2, 4, 2 + i, 4 + i * 2, M + "stone_brick_wall")
        c.caixa(12, 1 + i, 3 + i * 2, 12, 2 + i, 4 + i * 2, M + "stone_brick_wall")
    return c


def carroca(nome: str, seed: int) -> Cena:
    c = prop_base(nome, seed, 16)
    c.caixa(4, 2, 5, 11, 2, 8, M + "spruce_planks")
    c.oca(4, 3, 5, 11, 4, 8, M + "oak_planks", piso=False, teto=False)
    c.limpar(5, 3, 6, 10, 4, 7)
    for (x, z) in ((5, 4), (10, 4), (5, 9), (10, 9)):
        c.cilindro(x, 2, z, 1.0, 1, M + "dark_oak_planks") if False else None
        c.ponto(x, 1, z, M + "dark_oak_trapdoor") if False else None
        for dy in (-1, 0, 1):
            c.ponto(x, 2 + dy, z, M + "spruce_log")
    c.caixa(12, 2, 6, 14, 2, 7, M + "spruce_fence") if False else c.caixa(12, 2, 6, 14, 2, 6, M + "spruce_fence")
    for x in range(5, 11, 2):
        c.ponto(x, 3, 6, M + "hay_block")
    return c


# ----------------------------------------------------------------------------------------------- portais
def torii(nome: str, seed: int) -> Cena:
    c = Cena(nome, seed)
    plinto(c, 0, 0, 18, 12)
    limpa_flores(c, 0, 0, 18, 12)
    v, p = M + "red_concrete", M + "black_concrete"
    for x in (4, 13):
        c.caixa(x, 1, 5, x, 9, 5, v)
        c.caixa(x, 1, 4, x, 1, 6, p) if False else None
    c.caixa(2, 8, 5, 15, 8, 5, v)
    c.caixa(1, 9, 5, 16, 9, 5, p)
    c.caixa(3, 6, 5, 14, 6, 5, p)
    c.caixa(9, 7, 5, 9, 8, 5, p) if False else c.caixa(8, 7, 5, 9, 7, 5, p)
    for x in (1, 16):
        c.ponto(x, 10, 5, M + "black_concrete")
    c.ponto(2, 9, 5, p)
    return c


def arco_pedra(nome: str, seed: int) -> Cena:
    c = Cena(nome, seed)
    plinto(c, 0, 0, 16, 10)
    limpa_flores(c, 0, 0, 16, 10)
    pe = Paleta([(M + "stone_bricks", 4), (M + "mossy_stone_bricks", 2), (M + "cracked_stone_bricks", 1)], seed)
    for x in (4, 12):
        c.caixa(x - 1, 1, 4, x, 5, 5, pe)
    for ang in range(0, 181, 4):
        a = math.radians(ang)
        x, y = round(8 + math.cos(a) * 4), round(5 + math.sin(a) * 4)
        for z in (4, 5):
            c.ponto(x, y, z, pe)
    c.caixa(7, 9, 4, 9, 9, 5, M + "chiseled_stone_bricks")
    c.ponto(8, 10, 4, M + "lantern")
    for x in (3, 13):
        c.ponto(x, 1, 6, M + "mossy_cobblestone")
    return c


def moldura_portal(nome: str, seed: int) -> Cena:
    c = Cena(nome, seed)
    plinto(c, 0, 0, 14, 10)
    limpa_flores(c, 0, 0, 14, 10)
    for y in range(1, 9):
        c.ponto(4, y, 4, M + "obsidian") if (y < 8) else None
        c.ponto(10, y, 4, M + "obsidian")
    c.caixa(4, 8, 4, 10, 8, 4, M + "obsidian")
    c.caixa(5, 1, 4, 9, 7, 4, M + "purple_stained_glass")
    for x in range(3, 12):
        c.ponto(x, 1, 3, laje(M + "polished_blackstone_slab"))
    for x in (3, 11):
        c.ponto(x, 2, 4, M + "crying_obsidian")
        c.ponto(x, 3, 4, M + "end_rod")
    return c


def portao_castelo(nome: str, seed: int) -> Cena:
    c = Cena(nome, seed)
    plinto(c, 0, 0, 24, 12)
    limpa_flores(c, 0, 0, 24, 12)
    pe = Paleta([(M + "stone_bricks", 4), (M + "cracked_stone_bricks", 1), (M + "mossy_stone_bricks", 1)], seed)
    for (a, b) in ((2, 7), (16, 21)):
        c.caixa(a, 1, 3, b, 11, 7, pe)
        for x in range(a, b + 1, 2):
            c.ponto(x, 12, 3, escada(M + "stone_brick_stairs", SUL)) if False else c.ponto(x, 12, 3, M + "stone_bricks")
    c.caixa(8, 8, 3, 15, 10, 7, pe)
    c.limpar(8, 1, 3, 15, 7, 7)
    for x in range(9, 15):
        c.ponto(x, 7, 5, M + "iron_bars") if False else None
    for x in range(9, 15):
        for y in range(1, 7):
            c.ponto(x, y, 4, M + "iron_bars")
    c.ponto(10, 6, 3, ("minecraft:lantern", {"hanging": True}))
    c.ponto(13, 6, 3, ("minecraft:lantern", {"hanging": True}))
    for x in range(8, 16, 2):
        c.ponto(x, 11, 3, M + "stone_bricks")
        c.ponto(x, 11, 7, M + "stone_bricks")
    return c


# ----------------------------------------------------------------------------------------------- interiores
def sala(nome: str, seed: int, tipo: str) -> Cena:
    """Cômodo de 11x9x5 com paredes, piso, teto aberto (para ver dentro) e móveis do tipo."""
    c = Cena(nome, seed)
    rnd = random.Random(seed)
    L, P, A = 11, 9, 5
    chao = {"quarto": M + "spruce_planks", "cozinha": M + "stone_bricks", "biblioteca": M + "dark_oak_planks", "taverna": M + "spruce_planks", "oficina": M + "cobblestone", "estar": M + "birch_planks"}[tipo]
    par = {"quarto": M + "white_concrete", "cozinha": M + "birch_planks", "biblioteca": M + "spruce_planks", "taverna": M + "oak_planks", "oficina": M + "stone_bricks", "estar": M + "pink_terracotta"}[tipo]
    c.caixa(0, 0, 0, L - 1, 0, P - 1, chao)
    c.oca(0, 1, 0, L - 1, A, P - 1, par, piso=False, teto=False)
    for x in (0, L - 1):
        for z in (0, P - 1):
            c.caixa(x, 1, z, x, A, z, M + "stripped_spruce_log")
    c.limpar(5, 1, P - 1, 5, 2, P - 1)
    for x in (2, 8):
        c.ponto(x, 3, 0, M + "glass_pane")
    c.caixa(0, A, 1, 0, A, P - 2, M + "stripped_spruce_log")
    c.caixa(L - 1, A, 1, L - 1, A, P - 2, M + "stripped_spruce_log")
    c.caixa(0, A, 4, L - 1, A, 4, M + "stripped_spruce_log")
    c.ponto(5, A - 1, 4, ("minecraft:lantern", {"hanging": True}))
    if tipo == "quarto":
        c.caixa(1, 1, 1, 3, 1, 2, M + "white_wool")
        c.caixa(1, 1, 1, 1, 2, 2, M + "spruce_planks")
        c.caixa(8, 1, 1, 9, 1, 1, M + "barrel")
        c.ponto(6, 1, 1, M + "spruce_fence")
        c.ponto(6, 2, 1, laje(M + "spruce_slab"))
        c.ponto(6, 3, 1, M + "lantern")
        c.caixa(3, 1, 5, 6, 1, 6, M + "pink_carpet")
    elif tipo == "cozinha":
        c.caixa(1, 1, 1, 9, 1, 1, M + "spruce_planks")
        c.caixa(1, 2, 1, 9, 2, 1, laje(M + "stone_brick_slab", True)) if False else c.caixa(1, 2, 1, 9, 2, 1, laje(M + "smooth_stone_slab"))
        c.ponto(2, 1, 1, M + "furnace")
        c.ponto(4, 1, 1, M + "barrel")
        c.caixa(4, 1, 4, 6, 1, 5, M + "spruce_planks")
        for x in (3, 7):
            c.ponto(x, 1, 4, escada(M + "spruce_stairs", LESTE if x == 3 else OESTE))
    elif tipo == "biblioteca":
        for x in range(1, L - 1):
            c.caixa(x, 1, 1, x, 3, 1, M + "bookshelf")
            c.caixa(x, 1, P - 2, x, 3, P - 2, M + "bookshelf") if abs(x - 5) > 0 else None
        c.caixa(4, 1, 4, 6, 1, 5, M + "spruce_planks")
        c.ponto(4, 1, 3, escada(M + "dark_oak_stairs", SUL))
        c.ponto(6, 1, 3, escada(M + "dark_oak_stairs", SUL))
        c.ponto(5, 2, 4, M + "lectern")
    elif tipo == "taverna":
        c.caixa(1, 1, 1, 9, 1, 1, M + "barrel")
        c.caixa(1, 2, 1, 9, 2, 1, laje(M + "spruce_slab"))
        for (x, z) in ((3, 4), (7, 4), (5, 6)):
            c.ponto(x, 1, z, M + "spruce_fence")
            c.ponto(x, 2, z, laje(M + "spruce_slab"))
            c.ponto(x - 1, 1, z, escada(M + "oak_stairs", LESTE))
            c.ponto(x + 1, 1, z, escada(M + "oak_stairs", OESTE))
        c.ponto(9, 1, 7, M + "campfire")
    elif tipo == "oficina":
        c.caixa(1, 1, 1, 2, 1, 1, M + "crafting_table")
        c.ponto(4, 1, 1, M + "anvil")
        c.ponto(6, 1, 1, M + "furnace")
        c.ponto(8, 1, 1, M + "blast_furnace")
        c.caixa(2, 1, 5, 5, 1, 6, M + "oak_planks")
        c.ponto(8, 1, 6, M + "barrel")
        c.ponto(9, 1, 6, M + "barrel")
    else:  # estar
        c.caixa(2, 1, 6, 6, 1, 6, escada(M + "dark_oak_stairs", NORTE)) if False else None
        for x in range(2, 7):
            c.ponto(x, 1, 6, escada(M + "dark_oak_stairs", NORTE))
        c.ponto(2, 1, 5, escada(M + "dark_oak_stairs", LESTE))
        c.caixa(3, 1, 3, 5, 1, 3, M + "spruce_planks")
        c.caixa(3, 2, 3, 5, 2, 3, M + "pink_carpet")
        c.caixa(8, 1, 1, 9, 2, 1, M + "stone_bricks")
        c.ponto(8, 1, 2, M + "campfire")
        c.ponto(9, 3, 1, M + "stone_bricks")
        c.caixa(1, 1, 1, 1, 3, 1, M + "bookshelf")
    return c


# ----------------------------------------------------------------------------------------------- paisagens
def ilhota(nome: str, seed: int) -> Cena:
    c = Cena(nome, seed)
    c.ilha_flutuante(14, 0, 14, 11, 13, GRAMA, Paleta([(M + "dirt", 6), (M + "coarse_dirt", 2)], seed), Paleta([(M + "stone", 4), (M + "andesite", 3), (M + "tuff", 3)], seed), ruido=0.3, semente=seed)
    c.pendentes(12, 3, 8, Paleta([(M + "dripstone_block", 4), (M + "tuff", 2)], seed))
    c.arvore(11, None, 15, 5, M + "oak_log", Paleta([(M + "oak_leaves", 9)], seed), 3.0)
    c.poste(17, 11, altura=4, direcao=(-1, 0), braco=1)
    return c


def penhasco(nome: str, seed: int) -> Cena:
    rnd = random.Random(seed)
    c = Cena(nome, seed)
    plinto(c, 0, 0, 24, 18, flores=False)
    mat = Paleta([(M + "stone", 4), (M + "andesite", 3), (M + "tuff", 2), (M + "cobblestone", 1), (M + "calcite", 0.6)], seed)
    for x in range(0, 25):
        for z in range(0, 12):
            alt = int(10 * (1 - z / 12) ** 0.8 * (0.85 + 0.3 * math.sin(x * 0.7 + z * 0.4))) + 1
            for y in range(1, alt + 1):
                c.ponto(x, y, z, GRAMA if y == alt else mat)
    return c


def caminho(nome: str, seed: int) -> Cena:
    rnd = random.Random(seed)
    c = Cena(nome, seed)
    plinto(c, 0, 0, 24, 14)
    pedras = Paleta([(M + "stone_bricks", 3), (M + "mossy_stone_bricks", 2), (M + "cracked_stone_bricks", 1), (M + "grass_path", 2)], seed)
    for x in range(0, 25):
        z = int(7 + math.sin(x * 0.45) * 3)
        for dz in (-1, 0, 1):
            c.ponto(x, 0, z + dz, pedras)
            c.ponto(x, 1, z + dz, M + "air")
    for x in range(2, 24, 6):
        z = int(7 + math.sin(x * 0.45) * 3)
        c.poste(x, z + 3 if z + 3 < 13 else z - 3, altura=4, direcao=(0, -1 if z + 3 < 13 else 1), braco=1)
    return c


def jardim_zen(nome: str, seed: int) -> Cena:
    c = Cena(nome, seed)
    plinto(c, 0, 0, 20, 16, flores=False)
    for x in range(1, 20):
        for z in range(1, 15):
            c.ponto(x, 0, z, M + "sand" if (x + z) % 3 else M + "smooth_stone") if False else c.ponto(x, 0, z, M + "sand")
    for r, cx, cz in ((3, 6, 8), (2, 14, 6)):
        for x in range(cx - r, cx + r + 1):
            for z in range(cz - r, cz + r + 1):
                d = math.hypot(x - cx, z - cz)
                if abs(d - r) < 0.7:
                    c.ponto(x, 0, z, M + "gravel")
    for (x, z, h) in ((6, 8, 3), (14, 6, 2), (10, 11, 2)):
        c.caixa(x, 1, z, x, h, z, M + "stone")
        c.ponto(x + 1, 1, z, M + "andesite")
    c.arvore(17, None, 12, 5, M + "cherry_log", Paleta([(M + "cherry_leaves", 9)], seed), 2.8)
    c.ponto(3, 1, 3, M + "stone_brick_wall")
    c.ponto(3, 2, 3, M + "lantern")
    return c


def terraco(nome: str, seed: int) -> Cena:
    c = Cena(nome, seed)
    plinto(c, 0, 0, 22, 18, flores=False)
    c.caixa(3, 1, 3, 18, 1, 14, M + "stone_bricks")
    c.caixa(2, 1, 2, 19, 1, 2, M + "stone_brick_slab")
    for x in range(3, 19):
        c.ponto(x, 2, 14, M + "stone_brick_wall")
        c.ponto(x, 2, 3, M + "stone_brick_wall") if abs(x - 10) > 1 else None
    for z in range(3, 15):
        c.ponto(3, 2, z, M + "stone_brick_wall")
        c.ponto(18, 2, z, M + "stone_brick_wall")
    for x in (4, 17):
        c.ponto(x, 3, 14, M + "lantern") if False else c.ponto(x, 3, 14, M + "lantern")
    for (x, z) in ((7, 8), (14, 8)):
        c.ponto(x, 2, z, M + "spruce_fence")
        c.ponto(x, 3, z, laje(M + "spruce_slab"))
        for (dx, dz, d) in ((-1, 0, LESTE), (1, 0, OESTE), (0, -1, SUL), (0, 1, NORTE)):
            c.ponto(x + dx, 2, z + dz, escada(M + "oak_stairs", d))
    return c


def cachoeira(nome: str, seed: int) -> Cena:
    rnd = random.Random(seed)
    c = Cena(nome, seed)
    plinto(c, 0, 0, 22, 20, flores=False)
    mat = Paleta([(M + "stone", 4), (M + "andesite", 3), (M + "mossy_cobblestone", 2), (M + "tuff", 1)], seed)
    for x in range(0, 23):
        for z in range(0, 8):
            alt = int(11 * (1 - z / 8) ** 0.7 * (0.9 + 0.2 * math.sin(x * 0.9))) + 1
            for y in range(1, alt + 1):
                c.ponto(x, y, z, mat)
    for y in range(2, 12):
        for x in (10, 11, 12):
            c.ponto(x, y, 7 - (y // 8), M + "air")
    top = max(y for (x, y, z) in c.blocos if x == 11 and z == 3)
    for y in range(1, top + 1):
        c.ponto(11, y, 8, M + "water")
    for x in range(8, 15):
        for z in range(9, 15):
            c.ponto(x, 0, z, M + "water")
            c.ponto(x, -1, z, M + "clay")
    return c


def moinho(nome: str, seed: int) -> Cena:
    c = Cena(nome, seed)
    plinto(c, 0, 0, 20, 18)
    limpa_flores(c, 0, 0, 20, 18)
    cx, cz = 10, 8
    c.cilindro(cx, 1, cz, 3.6, 2, M + "cobblestone")
    c.cilindro(cx, 3, cz, 3.2, 8, Paleta([(M + "birch_planks", 5), (M + "white_concrete", 2)], seed), oco=True)
    c.limpar(cx, 3, cz + 3, cx, 4, cz + 4)
    cone(c, cx, cz, 11, 4, M + "spruce_stairs", M + "spruce_planks")
    hx, hy, hz = cx, 9, cz + 4
    c.ponto(hx, hy, hz, M + "stripped_spruce_log")
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        for i in range(1, 6):
            c.ponto(hx + dx * i, hy + dy * i, hz, M + "spruce_planks")
            c.ponto(hx + dx * i + (dy != 0) * 1, hy + dy * i + (dx != 0) * 1, hz, M + "white_wool") if i > 1 else None
    return c


def farol(nome: str, seed: int) -> Cena:
    c = Cena(nome, seed)
    plinto(c, 0, 0, 16, 16)
    limpa_flores(c, 0, 0, 16, 16)
    cx = cz = 8
    c.cilindro(cx, 1, cz, 4.4, 2, M + "stone_bricks")
    for y in range(3, 17):
        r = 3.4 - (y - 3) * 0.06
        c.cilindro(cx, y, cz, r, 1, M + "white_concrete" if (y // 3) % 2 == 0 else M + "red_concrete", oco=True)
    c.cilindro(cx, 17, cz, 4.2, 1, M + "stone_brick_slab")
    c.cilindro(cx, 17, cz, 3.6, 1, M + "stone_bricks", oco=True) if False else None
    c.cilindro(cx, 18, cz, 2.6, 3, M + "glass", oco=True)
    c.caixa(cx, 18, cz, cx, 20, cz, M + "sea_lantern")
    cone(c, cx, cz, 21, 3, M + "dark_oak_stairs", M + "dark_oak_planks")
    for ang in range(0, 360, 30):
        a = math.radians(ang)
        c.ponto(round(cx + math.cos(a) * 4), 18, round(cz + math.sin(a) * 4), M + "stone_brick_wall")
    c.limpar(cx, 3, cz + 3, cx, 4, cz + 4)
    return c


def pergolado(nome: str, seed: int) -> Cena:
    c = Cena(nome, seed)
    plinto(c, 0, 0, 18, 14)
    limpa_flores(c, 0, 0, 18, 14)
    for x in (4, 13):
        for z in (4, 9):
            c.caixa(x, 1, z, x, 5, z, M + "stripped_spruce_log")
    for x in range(3, 15):
        for z in (4, 9):
            c.ponto(x, 6, z, M + "spruce_slab") if False else c.ponto(x, 6, z, M + "spruce_planks")
    for z in range(4, 10, 1):
        for x in (4, 6, 8, 10, 13):
            c.ponto(x, 6, z, M + "spruce_planks")
    for x in (6, 9, 11):
        c.ponto(x, 5, 6, ("minecraft:lantern", {"hanging": True})) if False else c.ponto(x, 5, 4, ("minecraft:lantern", {"hanging": True}))
    for x in range(6, 12):
        c.ponto(x, 1, 7, escada(M + "spruce_stairs", NORTE))
    for (x, z) in ((4, 4), (13, 9)):
        c.ponto(x, 5, z + (1 if z == 4 else -1), M + "azalea_leaves")
    return c


def ruinas(nome: str, seed: int) -> Cena:
    rnd = random.Random(seed)
    c = Cena(nome, seed)
    plinto(c, 0, 0, 22, 18)
    mat = Paleta([(M + "stone_bricks", 3), (M + "mossy_stone_bricks", 3), (M + "cracked_stone_bricks", 2), (M + "mossy_cobblestone", 1)], seed)
    for x in range(3, 19):
        for z in (4, 13):
            h = rnd.randint(1, 5)
            for y in range(1, h + 1):
                if rnd.random() < 0.9:
                    c.ponto(x, y, z, mat)
    for z in range(4, 14):
        for x in (3, 18):
            h = rnd.randint(1, 4)
            for y in range(1, h + 1):
                c.ponto(x, y, z, mat)
    c.caixa(9, 1, 4, 11, 6, 4, mat)
    c.limpar(10, 1, 4, 10, 4, 4)
    c.caixa(9, 5, 4, 11, 5, 4, mat)
    for _ in range(14):
        c.ponto(rnd.randint(4, 17), 1, rnd.randint(5, 12), M + "mossy_cobblestone")
    return c


def tenda(nome: str, seed: int) -> Cena:
    c = Cena(nome, seed)
    plinto(c, 0, 0, 18, 16)
    limpa_flores(c, 0, 0, 18, 16)
    for i in range(0, 4):
        for z in range(4, 12):
            c.ponto(5 + i, 1 + i, z, M + "red_wool" if z % 2 else M + "white_wool")
            c.ponto(11 - i, 1 + i, z, M + "red_wool" if z % 2 else M + "white_wool")
    c.caixa(8, 4, 4, 8, 4, 11, M + "red_wool")
    c.limpar(6, 1, 4, 10, 2, 4)
    c.caixa(5, 1, 5, 5, 1, 11, M + "air")
    c.ponto(8, 1, 14, M + "campfire")
    for (x, z) in ((6, 14), (10, 14), (8, 12), (8, 16)):
        c.ponto(x, 1, z, M + "oak_log") if (x, z) != (8, 16) else None
    return c


# ----------------------------------------------------------------------------------------------- catálogo (50)
def catalogo() -> list[tuple[str, Cena]]:
    L = []
    def add(c: Cena) -> None:
        L.append((c.nome, c))
    n = [0]
    def nm(s: str) -> str:
        n[0] += 1
        return f"{n[0]:02d}_{s}"
    # casas (9)
    add(casa(nm("chale_enxaimel"), 11, "enxaimel", 9, 7))
    add(casa(nm("casa_pedra_dois_andares"), 12, "pedra", 9, 8, 2))
    add(casa(nm("casa_madeira_escura"), 13, "madeira", 11, 7, 1, "quatro_aguas"))
    add(casa(nm("casa_japonesa_pagode"), 14, "japonesa", 9, 9, 1, "pagode"))
    add(casa(nm("casa_fazenda_tijolo"), 15, "fazenda", 11, 8, 1))
    add(casa(nm("casinha_pequena"), 16, "enxaimel", 7, 6, 1, "quatro_aguas"))
    add(casa_torre(nm("torre_de_pedra"), 17))
    add(casa_arvore(nm("casa_na_arvore"), 18))
    add(casa(nm("sobrado_enxaimel"), 19, "enxaimel", 10, 8, 2, "duas_aguas"))
    # árvores e natureza (11)
    for t in ("carvalho", "cerejeira", "pinheiro", "betula", "negro", "salgueiro"):
        add(arvore_tipo(nm("arvore_" + t), 20 + len(L), t))
    add(moita(nm("moitas_azaleia"), 31))
    add(canteiro(nm("canteiro_flores"), 32))
    add(rochas(nm("formacao_rochosa"), 33))
    add(lagoa(nm("lagoa_com_bambu"), 34))
    add(jardim_zen(nm("jardim_zen"), 35))
    # props (10)
    for f, s in ((poste, "poste_pescoco_ganso"), (banco, "banco_com_poste"), (poco, "poco_com_telhado"), (fonte, "fonte_de_praca"), (barraca, "barraca_de_feira"),
                 (portao_cerca, "portao_de_cerca"), (placa, "placa_de_caminho"), (ponte, "ponte_de_pedra"), (escadaria, "escadaria_de_jardim"), (carroca, "carroca")):
        add(f(nm(s), 40 + len(L)))
    # portais (4)
    add(torii(nm("torii"), 51))
    add(arco_pedra(nm("arco_de_pedra"), 52))
    add(moldura_portal(nm("moldura_de_portal"), 53))
    add(portao_castelo(nm("portao_de_castelo"), 54))
    # interiores (6)
    for t in ("quarto", "cozinha", "biblioteca", "taverna", "oficina", "estar"):
        add(sala(nm("sala_" + t), 60 + len(L), t))
    # paisagens (5)
    add(ilhota(nm("ilhota_flutuante"), 70))
    add(penhasco(nm("penhasco_gramado"), 71))
    add(caminho(nm("caminho_de_pedra"), 72))
    add(terraco(nm("terraco_de_vista"), 73))
    add(cachoeira(nm("cachoeira"), 74))
    add(moinho(nm("moinho_de_vento"), 75))
    add(farol(nm("farol"), 76))
    add(pergolado(nm("pergolado"), 77))
    add(ruinas(nm("ruinas_de_pedra"), 78))
    add(tenda(nm("tenda_de_acampamento"), 79))
    return L


def empacotar(destino: Path) -> None:
    """Gera o pack VULPUS_Aula_BP (.mcpack) com as 50 estruturas e as funções colocar/salvar."""
    import shutil, uuid, zipfile
    lista = catalogo()
    tmp = SAIDA_AULA
    shutil.rmtree(tmp, ignore_errors=True)
    (tmp / "pack" / "structures" / "aula").mkdir(parents=True)
    (tmp / "pack" / "functions" / "aula").mkdir(parents=True)
    colocar, salvar, mapa = [], [], []
    for i, (nome, c) in enumerate(lista):
        r = c.construir(tmp / "build", renderizar=False)
        shutil.copyfile(r["mcstructure"], tmp / "pack" / "structures" / "aula" / f"{nome}.mcstructure")
        mn, mx = c.caixa_limite()
        tam = [b - a + 1 for a, b in zip(mn, mx)]
        gx, gz = (i % 10) * 70, (i // 10) * 70
        x, y, z = gx, 100, gz
        colocar.append(f"structure load aula:{nome} {x} {y} {z}")
        salvar.append(f"structure save modificada_{nome[:2]} {x} {y} {z} {x + tam[0] - 1} {y + tam[1] - 1} {z + tam[2] - 1} disk")
        mapa.append(f"{nome}: x={x} y={y} z={z} tamanho={tam[0]}x{tam[1]}x{tam[2]}")
    (tmp / "pack" / "functions" / "aula" / "colocar.mcfunction").write_text("\n".join(colocar) + "\n", encoding="utf-8")
    (tmp / "pack" / "functions" / "aula" / "salvar.mcfunction").write_text("\n".join(salvar) + "\n", encoding="utf-8")
    man = {"format_version": 2, "header": {"name": "VULPUS Aula (50 estruturas)", "description": "50 estruturas para reformar", "uuid": str(uuid.uuid4()), "version": [1, 0, 0], "min_engine_version": [1, 21, 0]},
           "modules": [{"type": "data", "uuid": str(uuid.uuid4()), "version": [1, 0, 0]}]}
    (tmp / "pack" / "manifest.json").write_text(json.dumps(man, indent=2), encoding="utf-8")
    leia = ["VULPUS Aula - 50 estruturas", "", "1. Abra o .mcpack (instala como Behavior Pack) e ative no SEU mundo pessoal, com cheats ligados.",
            "2. No chat: /function aula/colocar  (coloca as 50 em grade a partir de x=0, z=0, y=100; 10 por linha, espaçamento 70).",
            "3. Reforme o que quiser. Quando terminar: /function aula/salvar  (salva cada uma como modificada_NN no mundo).",
            "   Se preferir, avise que terminou e eu leio o mundo.", "", "Mapa:"] + mapa
    (tmp / "LEIA-ME.txt").write_text("\n".join(leia) + "\n", encoding="utf-8")
    destino.mkdir(parents=True, exist_ok=True)
    out = destino / "VULPUS_Aula_BP.mcpack"
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for f in (tmp / "pack").rglob("*"):
            if f.is_file():
                z.write(f, f.relative_to(tmp / "pack").as_posix())
    shutil.copyfile(tmp / "LEIA-ME.txt", destino / "LEIA-ME_Aula.txt")
    print("pack ->", out)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "pack":
        empacotar(Path(sys.argv[2]))
        raise SystemExit
    lista = catalogo()
    print(len(lista), "estruturas")
    for nome, c in lista:
        print(nome, len(c.blocos), "blocos |", [a for a in c.validar() if "PEÇA" in a or "Monocultura" in a][:2])
