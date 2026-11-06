"""SKYBOUND: a Ilha-Hub (praça aérea com os portais) e a Ilha Pessoal (pequena, com casinha e o Núcleo Celeste).

ILHA-HUB (caixa ~49 x 40 x 49, centro (24, ., 24), chão da praça em y = 30): ilha em gota raio 20, praça circular de 9 de raio com piso em mosaico,
  Núcleo Celeste sobre um pedestal, quatro arcos nos pontos cardeais (norte rosa = Minha Ilha, leste azul = Ilhas Públicas,
  oeste amarelo = Visitas, sul roxo = volta ao Arcade), cerejeiras, lanternas e flores.
ILHA PESSOAL (caixa ~33 x 28 x 33, centro (16, ., 16), chão em y = 20): ilha em gota raio 12, casinha de 7x7 com telhado rosa, jardim, o Núcleo
  Celeste adormecido no centro (anel de quartzo + ametista), cerejeira, balanço e o píer de chegada ao sul.
PALETA: pêssego/rosa, azul-céu, branco, verde-menta e dourado; luz quente de lanternas. Dreamcore calmo: pouco contraste, muita luz suave.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from construcao.cena import Cena, Paleta  # noqa: E402

# pontos de referência (coordenadas da construção). hub: chegada vinda do Arcade (olhando ao norte), arcos = região do véu de cada arco.
ANCORAS_HUB = {
    "chegada": (24, 31, 36), "centro": (24, 31, 24),
    "arco_ilha": (22, 31, 6, 26, 37, 8), "arco_publicas": (40, 31, 22, 42, 37, 26), "arco_visitas": (6, 31, 22, 8, 37, 26), "arco_arcade": (22, 31, 40, 26, 37, 42),
}
# ilha pessoal: chegada (píer, olhando ao norte) e o Núcleo no centro
ANCORAS_ILHA = {"chegada": (16, 21, 28), "nucleo": (16, 21, 16), "pier": (15, 21, 30, 17, 24, 32)}
GRAMA = Paleta([("minecraft:grass_block", 8), ("minecraft:moss_block", 1.0), ("minecraft:podzol", 0.4)], 71)
TERRA = Paleta([("minecraft:dirt", 6), ("minecraft:coarse_dirt", 2)], 72)  # sem rooted_dirt: a textura dele parece quebrada no jogo
ROCHA = Paleta([("minecraft:stone", 4), ("minecraft:andesite", 3), ("minecraft:tuff", 3), ("minecraft:cobblestone", 1), ("minecraft:calcite", 0.6)], 73)
PENDENTE = Paleta([("minecraft:dripstone_block", 4), ("minecraft:tuff", 2), ("minecraft:andesite", 1)], 74)
FOLHAS = Paleta([("minecraft:cherry_leaves", 9)], 75)
LUZ = ("minecraft:light_block", {"block_light_level": 13})
FLORES = [("minecraft:pink_tulip", 3), ("minecraft:allium", 2), ("minecraft:azure_bluet", 2), ("minecraft:short_grass", 6), ("minecraft:air", 22)]


def arco(c: Cena, cx: int, y: int, cz: int, eixo: str, cor_neon: str, cor_vidro: str) -> None:
    """Arco de pedra clara de 5 x 7 com viga neon e véu de vidro colorido. eixo 'x': o vão abre ao longo de x; 'z': ao longo de z."""
    pedra = Paleta([("minecraft:quartz_block", 4), ("minecraft:calcite", 3), ("minecraft:smooth_quartz", 2)], 76)
    for s in (-3, 3):
        for h in range(0, 8):
            x, z = (cx + s, cz) if eixo == "x" else (cx, cz + s)
            c.ponto(x, y + h, z, pedra)
    for s in range(-3, 4):
        x, z = (cx + s, cz) if eixo == "x" else (cx, cz + s)
        c.ponto(x, y + 7, z, "minecraft:chiseled_quartz_block")
    for s in range(-2, 3):
        x, z = (cx + s, cz) if eixo == "x" else (cx, cz + s)
        c.ponto(x, y + 8, z, cor_neon)
        for h in range(0, 7):
            c.ponto(x, y + h, z, cor_vidro)
    c.ponto(cx, y + 9, cz, "minecraft:gold_block")


def nucleo(c: Cena, cx: int, cy: int, cz: int, escala: int = 1) -> None:
    """Núcleo Celeste: cluster de ametista num anel de quartzo, com end_rods e luz."""
    c.cilindro(cx, cy, cz, 3.2 * escala, 1, "minecraft:smooth_quartz")
    c.cilindro(cx, cy + 1, cz, 2.4 * escala, 1, "minecraft:quartz_block")
    for i in range(8):
        a = math.radians(i * 45)
        c.ponto(round(cx + math.cos(a) * 3.0 * escala), cy + 1, round(cz + math.sin(a) * 3.0 * escala), "minecraft:end_rod")
    c.esfera(cx, cy + 4, cz, 1.6 * escala, "minecraft:amethyst_block")
    c.ponto(cx, cy + 4, cz, "minecraft:sea_lantern")
    c.ponto(cx, cy + 7, cz, "minecraft:end_rod")
    c.ponto(cx, cy + 2, cz, LUZ)


def hub() -> Cena:
    c = Cena("skybound_hub", semente=8)
    cx = cz = 24
    c.ilha_flutuante(cx, 30, cz, 20, 26, GRAMA, TERRA, ROCHA, ruido=0.28, semente=11)
    c.pendentes(22, 4, 12, PENDENTE)
    mosaico = Paleta([("minecraft:white_concrete", 4), ("minecraft:pink_terracotta", 2), ("minecraft:light_blue_concrete", 1.2), ("minecraft:calcite", 2)], 77)
    c.cilindro(cx, 30, cz, 9.5, 1, mosaico)
    c.cilindro(cx, 30, cz, 10.5, 1, "minecraft:smooth_quartz", oco=True)
    nucleo(c, cx, 31, cz, 1)
    pedras = Paleta([("minecraft:stone_bricks", 3), ("minecraft:mossy_stone_bricks", 2), ("minecraft:cracked_stone_bricks", 1)], 78)
    for d in range(10, 18):
        for off in (-1, 0, 1):
            c.ponto(cx + off, 30, cz - d, pedras)
            c.ponto(cx + off, 30, cz + d, pedras)
            c.ponto(cx - d, 30, cz + off, pedras)
            c.ponto(cx + d, 30, cz + off, pedras)
    arco(c, cx, 31, cz - 17, "x", "minecraft:pink_concrete", "minecraft:pink_stained_glass")
    arco(c, cx + 17, 31, cz, "z", "minecraft:light_blue_concrete", "minecraft:light_blue_stained_glass")
    arco(c, cx - 17, 31, cz, "z", "minecraft:yellow_concrete", "minecraft:yellow_stained_glass")
    arco(c, cx, 31, cz + 17, "x", "minecraft:purple_concrete", "minecraft:purple_stained_glass")
    for (x, z, h, r) in ((cx - 12, cz - 11, 7, 3.6), (cx + 12, cz + 11, 6, 3.2), (cx - 13, cz + 9, 5, 2.8), (cx + 11, cz - 12, 6, 3.0)):
        c.arvore(x, 31, z, h, "minecraft:cherry_log", FOLHAS, r)
    for a in range(0, 360, 45):
        x, z = round(cx + math.cos(math.radians(a + 22)) * 13), round(cz + math.sin(math.radians(a + 22)) * 13)
        c.caixa(x, 31, z, x, 33, z, "minecraft:oak_fence")
        c.ponto(x, 34, z, "minecraft:lantern")
    flores = Paleta(FLORES, 79)
    for x in range(cx - 19, cx + 20):
        for z in range(cz - 19, cz + 20):
            b = c.pegar(x, 30, z)
            if b and "grass" in str(b) and math.hypot(x - cx, z - cz) > 11:
                c.ponto(x, 31, z, flores)
    return c


def ilha_pessoal() -> Cena:
    c = Cena("ilha_pessoal", semente=4)
    cx = cz = 16
    c.ilha_flutuante(cx, 20, cz, 12, 17, GRAMA, TERRA, ROCHA, ruido=0.25, semente=17)
    c.pendentes(12, 3, 9, PENDENTE)
    nucleo(c, cx, 21, cz, 1)
    parede = Paleta([("minecraft:calcite", 4), ("minecraft:white_concrete", 3), ("minecraft:diorite", 1.2)], 80)
    hx, hz = cx - 9, cz - 6
    c.caixa(hx, 21, hz, hx + 6, 21, hz + 6, "minecraft:stone_bricks")
    c.oca(hx, 22, hz, hx + 6, 25, hz + 6, parede, piso=False, teto=False)
    for p in (hx, hx + 6):
        for q in (hz, hz + 6):
            c.caixa(p, 22, q, p, 25, q, "minecraft:stripped_cherry_log")
    c.limpar(hx + 3, 22, hz + 6, hx + 3, 23, hz + 6)
    for dz in (2, 4):
        c.ponto(hx, 23, hz + dz, "minecraft:light_blue_stained_glass")
        c.ponto(hx + 6, 23, hz + dz, "minecraft:light_blue_stained_glass")
    c.telhado_duas_aguas(hx, hz, hx + 6, hz + 6, 26, "minecraft:cherry_stairs", "minecraft:cherry_planks", eixo="x", beiral=1)
    c.ponto(hx + 1, 22, hz + 1, "minecraft:lantern")
    c.ponto(hx + 3, 24, hz + 3, LUZ)
    c.arvore(cx + 7, 21, cz - 4, 6, "minecraft:cherry_log", FOLHAS, 3.2)
    for (x, z) in ((cx + 4, cz + 6), (cx - 5, cz + 4), (cx + 9, cz + 5)):
        c.caixa(x, 21, z, x, 23, z, "minecraft:oak_fence")
        c.ponto(x, 24, z, "minecraft:lantern")
    flores = Paleta(FLORES, 81)
    for x in range(cx - 12, cx + 13):
        for z in range(cz - 12, cz + 13):
            b = c.pegar(x, 20, z)
            if b and "grass" in str(b) and math.hypot(x - cx, z - cz) > 4.5 and not (hx - 1 <= x <= hx + 7 and hz - 1 <= z <= hz + 7):
                c.ponto(x, 21, z, flores)
    for z in range(cz + 11, cz + 16):
        for x in range(cx - 1, cx + 2):
            c.ponto(x, 20, z, "minecraft:spruce_planks")
    for sx in (cx - 2, cx + 2):
        c.caixa(sx, 21, cz + 15, sx, 23, cz + 15, "minecraft:oak_fence")
        c.ponto(sx, 24, cz + 15, "minecraft:lantern")
    c.caixa(cx - 1, 24, cz + 15, cx + 1, 24, cz + 15, "minecraft:cherry_planks")
    return c


if __name__ == "__main__":
    pasta = Path(__file__).resolve().parents[1] / ".saida"
    for fabrica in (hub, ilha_pessoal):
        cena = fabrica()
        r = cena.construir(pasta)
        print(cena.nome, len(cena.blocos), "blocos |", r["avisos"], "|", r["png"])
