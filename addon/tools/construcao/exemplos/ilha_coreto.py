"""Exemplo v2: ilha flutuante em gota, coreto de cúpula achatada, caminho de pedras, flores, cerejeira e lanternas."""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from construcao.cena import Cena, Paleta, escada, laje, LESTE, OESTE, SUL, NORTE  # noqa: E402

c = Cena("ilha_coreto", semente=11)
grama = Paleta([("minecraft:grass_block", 8), ("minecraft:moss_block", 1.2), ("minecraft:podzol", 0.5)], 1)
terra = Paleta([("minecraft:dirt", 5), ("minecraft:coarse_dirt", 2), ("minecraft:rooted_dirt", 0.5)], 2)
pedra = Paleta([("minecraft:stone", 4), ("minecraft:andesite", 3), ("minecraft:tuff", 3), ("minecraft:cobblestone", 1), ("minecraft:calcite", 0.6)], 3)
c.ilha_flutuante(0, 0, 0, 15, 24, grama, terra, pedra, ruido=0.32, semente=5)
c.pendentes(14, 4, 10, Paleta([("minecraft:dripstone_block", 4), ("minecraft:tuff", 2), ("minecraft:andesite", 1)], 4))

# coreto: base escalonada, colunas finas, anel, cúpula achatada de cobre
claro = Paleta([("minecraft:quartz_block", 4), ("minecraft:calcite", 3), ("minecraft:diorite", 1.2), ("minecraft:smooth_quartz", 2)], 4)
c.cilindro(0, 1, 0, 6.5, 1, claro)
c.cilindro(0, 2, 0, 5.5, 1, "minecraft:smooth_quartz")
for i in range(8):
    a = math.radians(i * 45 + 22.5)
    x, z = round(math.cos(a) * 5), round(math.sin(a) * 5)
    c.caixa(x, 3, z, x, 7, z, "minecraft:quartz_pillar")
    c.ponto(x, 8, z, "minecraft:chiseled_quartz_block")
    c.ponto(x, 3, z, "minecraft:polished_diorite")
c.cilindro(0, 9, 0, 6, 1, claro, oco=True)
c.cilindro(0, 9, 0, 5, 1, "minecraft:smooth_quartz")
cobre = Paleta([("minecraft:waxed_weathered_copper", 5), ("minecraft:waxed_oxidized_copper", 1.5), ("minecraft:waxed_copper_block", 0.8)], 6)
c.cupula(0, 10, 0, 6, cobre, espessura=1.0, altura_rel=0.7)
c.caixa(0, 14, 0, 0, 15, 0, "minecraft:waxed_copper_block")
c.ponto(0, 16, 0, "minecraft:lightning_rod")
c.ponto(0, 3, 0, "minecraft:sea_lantern")
c.cilindro(0, 2, 0, 1.2, 1, "minecraft:gold_block")

# caminho de pedras (irregular) até a beira
pedras = Paleta([("minecraft:stone_bricks", 3), ("minecraft:mossy_stone_bricks", 2), ("minecraft:cracked_stone_bricks", 1)], 7)
for i, (x, z) in enumerate([(7, 1), (8, 1), (9, 2), (10, 2), (11, 3), (12, 3), (13, 4), (14, 4)]):
    c.ponto(x, 0, z, pedras)
    if i % 2 == 0:
        c.ponto(x, 0, z + 1, pedras)

# lanternas em postes (um a cada ~10 blocos) e flores
for (x, z) in ((8, -3), (-9, -4), (3, -10), (-5, 10), (10, 7)):
    c.caixa(x, 1, z, x, 3, z, "minecraft:oak_fence")
    c.ponto(x, 4, z, "minecraft:lantern")
flores = Paleta([("minecraft:pink_tulip", 3), ("minecraft:allium", 2), ("minecraft:azure_bluet", 2), ("minecraft:short_grass", 6), ("minecraft:air", 20)], 8)
for x in range(-14, 15):
    for z in range(-14, 15):
        if c.pegar(x, 0, z) and "grass" in str(c.pegar(x, 0, z)) and math.hypot(x, z) > 7:
            c.ponto(x, 1, z, flores)

# cerejeira grande à esquerda e arbustos
c.arvore(-9, 1, 5, 7, "minecraft:cherry_log", Paleta([("minecraft:cherry_leaves", 9)], 8), 3.8)
c.arvore(-11, 1, -6, 5, "minecraft:cherry_log", Paleta([("minecraft:cherry_leaves", 9)], 9), 2.8)

r = c.construir(Path(__file__).resolve().parents[1] / ".saida")
print(r["avisos"], r["png"])
