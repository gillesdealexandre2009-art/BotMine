"""PORTAL DO ARCADE no spawn: arco de pedra negra com neon rosa, véu de vidro roxo e degraus, para quem entra no fliperama.

PLANTA: caixa 15 x 13 x 7. Vão do véu 5 x 7 (centro x = 7). Dois pilares largos de 3, viga de 15 sobre o vão, frontão em degraus.
PALETA: 60% pedra negra (blackstone/polished/deepslate), 30% roxo, 10% neon rosa + ouro nos detalhes. LUZ: neon, duas lanternas, véu brilhante.
O jogador entra por z = 3 (sul para norte); o script detecta a região do véu (x 5 a 9, y 1 a 6, z 3).
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from construcao.cena import Cena, Paleta  # noqa: E402

PEDRA = Paleta([("minecraft:polished_blackstone_bricks", 5), ("minecraft:blackstone", 3), ("minecraft:polished_blackstone", 3), ("minecraft:cracked_polished_blackstone_bricks", 1)], 61)
ROXO = Paleta([("minecraft:purple_concrete", 2), ("minecraft:amethyst_block", 1), ("minecraft:purple_terracotta", 1)], 62)
# pontos de referência (coordenadas da construção, antes de recortar a caixa): veu = (x1,y1,z1,x2,y2,z2); chegada = (x,y,z) de quem volta do Arcade
ANCORAS = {"veu": (5, 1, 2, 9, 6, 3), "chegada": (7, 1, 7)}
NEON = "minecraft:pink_concrete"
LUZ = ("minecraft:light_block", {"block_light_level": 12})


def main() -> Cena:
    c = Cena("portal_arcade", semente=2)
    # degraus de entrada (escada larga) e plataforma
    c.caixa(0, 0, 0, 14, 0, 6, "minecraft:polished_blackstone")
    c.caixa(1, 0, 6, 13, 0, 6, "minecraft:polished_blackstone_bricks")
    for x in range(1, 14):
        c.ponto(x, 0, 5, "minecraft:polished_blackstone_brick_slab")
    # pilares largos (3 de largura x 3 de fundo) com friso neon e ornamento
    for (xa, xb) in ((1, 3), (11, 13)):
        c.caixa(xa, 1, 1, xb, 9, 3, PEDRA)
        c.caixa(xa, 10, 1, xb, 10, 3, "minecraft:chiseled_polished_blackstone")
        c.caixa(xa + 1, 2, 3, xa + 1, 8, 3, NEON) if False else None
        # neon vertical colado na face interna do vão
        ix = xb + 1 if xa < 7 else xa - 1
    for y in range(2, 9):
        c.ponto(4, y, 3, NEON)
        c.ponto(10, y, 3, NEON)
    # viga e frontão em degraus (um telhado de portal)
    c.caixa(1, 10, 1, 13, 11, 3, PEDRA)
    c.caixa(3, 12, 1, 11, 12, 3, PEDRA)
    c.caixa(5, 13, 1, 9, 13, 3, "minecraft:polished_blackstone")
    c.caixa(6, 12, 2, 8, 14, 2, "minecraft:gold_block")  # ornamento dourado central
    for x in range(2, 13):
        c.ponto(x, 9, 4, NEON)  # fio neon sob a viga, rente à face (não passa dos pilares)
        c.ponto(x, 10, 4, "minecraft:polished_blackstone_slab")
    # véu do portal (vidro roxo + luz) no vão
    c.caixa(5, 1, 2, 9, 7, 2, "minecraft:purple_stained_glass")
    for y in (1, 4, 7):
        c.ponto(7, y, 2, "minecraft:sea_lantern")
    # soleira neon e luz que escorre pelos degraus
    for x in range(4, 11):
        c.ponto(x, 0, 3, NEON)
        c.ponto(x, 0, 4, "minecraft:magenta_glazed_terracotta")
    c.ponto(7, 3, 4, LUZ)
    c.ponto(7, 3, 1, LUZ)
    # orelhas de raposa (kitsune): cada pilar termina numa ponta, com friso neon e esfera dourada
    for xc in (2, 12):
        c.piramide(xc, 11, 2, 1, "minecraft:polished_blackstone_bricks")
        c.caixa(xc, 13, 2, xc, 15, 2, "minecraft:polished_blackstone")
        c.ponto(xc, 16, 2, "minecraft:gold_block")
        c.ponto(xc, 14, 3, NEON)
    # contrafortes: muros baixos que descem em degraus dos dois lados (profundidade e escala)
    for lado, (a, b) in (("e", (0, 0)), ("d", (14, 14))):
        for i in range(3):
            c.caixa(a, 1, 1 + i * 2, b, 3 - i, 2 + i * 2, PEDRA) if False else None
    for x in (0, 14):
        c.caixa(x, 1, 1, x, 5, 3, PEDRA)
        c.caixa(x, 6, 1, x, 6, 3, "minecraft:polished_blackstone_slab")
    # lanternas e arbustos de cada lado
    for x in (0, 14):
        c.caixa(x, 1, 5, x, 3, 5, "minecraft:dark_oak_fence")
        c.ponto(x, 4, 5, "minecraft:lantern")
    for x in (0, 14):
        c.ponto(x, 1, 3, "minecraft:flowering_azalea")
    return c


if __name__ == "__main__":
    cena = main()
    r = cena.construir(Path(__file__).resolve().parents[1] / ".saida")
    print(len(cena.blocos), "blocos |", r["avisos"], "|", r["png"])
