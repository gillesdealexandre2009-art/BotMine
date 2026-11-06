"""ARCADE (hub): salão circular em penumbra, cúpula estrelada, três alcovas (Skybound, Backrooms, The Hunter) e a saída para o spawn.

PLANTA (blocos; caixa 61 x 24 x 61, centro do salão em (30, 30)):
  Salão: raio 20, parede de 2, 12 de altura, cúpula achatada (raio 20, altura relativa 0.55, pico em y = 23).
  Alcovas: norte (Hunter), oeste (Backrooms), leste (Skybound), cada uma 15 de largura x 10 de fundo, pé-direito 10.
  Sul: corredor de saída de 7 x 10 até o portal de volta ao spawn.
  Centro: globo de vidro (raio 4) sobre pedestal circular de 2 degraus, anel neon no chão.
PALETA (60-30-10): 60% azul-noite/roxo escuro (deepslate, blackstone, black/purple concrete), 30% pedra polida e piso xadrez,
  10% neon em 3 cores (rosa, ciano, âmbar) + estrelas (sea_lantern) e acentos de ametista.
LUZ: nada de luz uniforme: neon nas bandas da parede, o globo no centro, cada alcova com a luz da sua cor; blocos `light_block` escondidos
  completam o nível 8+ (sem mobs) sem estragar a penumbra.
"""
from __future__ import annotations

import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from construcao.cena import Cena, Paleta, escada, laje, LESTE, NORTE, OESTE, SUL  # noqa: E402

CX, CZ = 30, 30
R = 20  # raio do salão
H_PAREDE = 12

# pontos de referência (coordenadas da construção): chegada = onde a pessoa aparece (olhando para o norte); saida = região do portal para o spawn;
# maquina_* = bloco de baixo da máquina de cada jogo
ANCORAS = {
    "chegada": (CX, 1, CZ + R + 7),
    "saida": (CX - 2, 1, CZ + R + 9, CX + 2, 6, CZ + R + 10),
    "maquina_skybound": (CX + R + 8, 1, CZ),
    "maquina_backrooms": (CX - R - 8, 1, CZ),
    "maquina_hunter": (CX, 1, CZ - R - 8),
    "centro": (CX, 1, CZ),
}
NEON = {"rosa": "minecraft:pink_concrete", "ciano": "minecraft:light_blue_concrete", "ambar": "minecraft:orange_concrete"}
LUZ = ("minecraft:light_block", {"block_light_level": 10})

PEDRA_ESCURA = Paleta([("minecraft:deepslate_bricks", 5), ("minecraft:polished_deepslate", 4), ("minecraft:blackstone", 2), ("minecraft:cracked_deepslate_bricks", 1)], 21)
ROXO = Paleta([("minecraft:purple_concrete", 3), ("minecraft:blue_concrete", 1.2), ("minecraft:black_concrete", 4)], 22)


def anel_neon(c: Cena, y: int, raio: float, esp: float = 1.0) -> None:
    """Faixa neon colada na face interna da parede: segmentos de 7 blocos nas três cores, com luz escondida atrás."""
    cores = list(NEON.values())
    for ang in range(0, 360 * 4):
        a = math.radians(ang / 4)
        x, z = CX + math.cos(a) * raio, CZ + math.sin(a) * raio
        seg = int(ang / 4 / (360 / 52)) % 3  # 52 segmentos ao redor, ciclando as cores
        c.ponto(round(x), y, round(z), cores[seg])
    for ang in range(0, 360, 14):
        a = math.radians(ang)
        c.ponto(round(CX + math.cos(a) * (raio + 1)), y, round(CZ + math.sin(a) * (raio + 1)), LUZ)


def salao(c: Cena) -> None:
    rnd = random.Random(5)
    # ---------------- piso xadrez (2x2) e base
    for x in range(CX - R - 2, CX + R + 3):
        for z in range(CZ - R - 2, CZ + R + 3):
            if math.hypot(x - CX, z - CZ) <= R + 1.5:
                xadrez = ((x // 2) + (z // 2)) % 2 == 0
                c.ponto(x, 0, z, "minecraft:polished_deepslate" if xadrez else "minecraft:deepslate_tiles")
    # ---------------- parede circular (2 de espessura), misturada, com pilastras a cada 22,5 graus
    c.cilindro(CX, 1, CZ, R + 1.5, H_PAREDE, PEDRA_ESCURA, oco=True)
    for i in range(16):
        a = math.radians(i * 22.5)
        px, pz = round(CX + math.cos(a) * (R + 0.4)), round(CZ + math.sin(a) * (R + 0.4))
        c.caixa(px, 1, pz, px, H_PAREDE, pz, "minecraft:polished_blackstone")
        c.ponto(px, H_PAREDE, pz, "minecraft:chiseled_polished_blackstone")
    # rodapé e sanca (profundidade), friso roxo no meio
    c.cilindro(CX, 1, CZ, R + 0.5, 1, "minecraft:polished_blackstone", oco=True)
    c.cilindro(CX, H_PAREDE, CZ, R + 0.5, 1, "minecraft:polished_blackstone", oco=True)
    c.cilindro(CX, 6, CZ, R + 0.5, 1, ROXO, oco=True)
    anel_neon(c, 4, R + 1.2)
    anel_neon(c, 9, R + 1.2)
    # ---------------- cúpula achatada com estrelas
    domo = Paleta([("minecraft:black_concrete", 9), ("minecraft:blue_concrete", 1.5), ("minecraft:purple_concrete", 1.2)], 23)
    c.cupula(CX, H_PAREDE + 1, CZ, R + 1.5, domo, espessura=1.6, altura_rel=0.55)
    for (x, y, z), b in list(c.blocos.items()):
        if y > H_PAREDE + 2 and isinstance(b, str) and b in ("minecraft:black_concrete", "minecraft:blue_concrete", "minecraft:purple_concrete"):
            n = rnd.random()
            if n < 0.016:
                c.ponto(x, y, z, "minecraft:sea_lantern")
            elif n < 0.024:
                c.ponto(x, y, z, "minecraft:amethyst_block")
    # ---------------- centro: pedestal em dois degraus, anel neon no piso, globo de vidro com núcleo luminoso
    c.cilindro(CX, 1, CZ, 7.5, 1, "minecraft:polished_blackstone")
    c.cilindro(CX, 2, CZ, 6.0, 1, "minecraft:smooth_basalt")
    c.cilindro(CX, 0, CZ, 9.5, 1, NEON["rosa"], oco=True)
    c.cilindro(CX, 0, CZ, 10.5, 1, NEON["ciano"], oco=True)
    c.esfera(CX, 9, CZ, 4.2, "minecraft:light_blue_stained_glass", oca=True)
    c.esfera(CX, 9, CZ, 1.6, "minecraft:sea_lantern")
    c.cilindro(CX, 3, CZ, 1.2, 4, "minecraft:amethyst_block")
    for i in range(6):
        a = math.radians(i * 60)
        c.caixa(round(CX + math.cos(a) * 5), 3, round(CZ + math.sin(a) * 5), round(CX + math.cos(a) * 5), 5, round(CZ + math.sin(a) * 5), "minecraft:polished_blackstone")
        c.ponto(round(CX + math.cos(a) * 5), 6, round(CZ + math.sin(a) * 5), "minecraft:end_rod")
    # luz suave espalhada (invisível): garante nível 8+ sem uniformizar
    for ang in range(0, 360, 30):
        for rr in (6, 13):
            a = math.radians(ang)
            c.ponto(round(CX + math.cos(a) * rr), 6, round(CZ + math.sin(a) * rr), LUZ)
    # raios do piso: três trilhas neon indo do centro às alcovas (norte, oeste, leste)
    for (dx, dz, cor) in ((0, -1, NEON["ambar"]), (-1, 0, NEON["ciano"]), (1, 0, NEON["rosa"])):
        for d in range(11, R + 1):
            c.ponto(CX + dx * d, 0, CZ + dz * d, cor)
            c.ponto(CX + dx * d + (1 if dx == 0 else 0), 0, CZ + dz * d + (1 if dz == 0 else 0), cor)


def alcova(c: Cena, lado: str, tema: str) -> None:
    """Nicho retangular de 15 x 10 grudado na parede do salão, com abertura em arco neon e cenário próprio."""
    L, P, ALT = 15, 10, 10
    if lado == "norte":
        x0, x1, z0, z1 = CX - 7, CX + 7, CZ - R - P, CZ - R
        centro = (CX, CZ - R - P // 2)
        frente = SUL  # a máquina olha para o salão
    elif lado == "oeste":
        x0, x1, z0, z1 = CX - R - P, CX - R, CZ - 7, CZ + 7
        centro = (CX - R - P // 2, CZ)
        frente = LESTE
    else:  # leste
        x0, x1, z0, z1 = CX + R, CX + R + P, CZ - 7, CZ + 7
        centro = (CX + R + P // 2, CZ)
        frente = OESTE
    # abre o vão na parede do salão
    if lado == "norte":
        c.limpar(CX - 7, 1, CZ - R - 2, CX + 7, 9, CZ - R + 2)
    elif lado == "oeste":
        c.limpar(CX - R - 2, 1, CZ - 7, CX - R + 2, 9, CZ + 7)
    else:
        c.limpar(CX + R - 2, 1, CZ - 7, CX + R + 2, 9, CZ + 7)
    # casca da alcova (piso, paredes, teto)
    paleta_parede, piso, neon, luz_cor = {
        "skybound": (Paleta([("minecraft:white_concrete", 4), ("minecraft:pink_terracotta", 2), ("minecraft:calcite", 2), ("minecraft:light_blue_concrete", 1)], 31), Paleta([("minecraft:white_concrete", 5), ("minecraft:snow_block", 3), ("minecraft:light_blue_concrete", 1)], 32), NEON["rosa"], "minecraft:pink_stained_glass"),
        "backrooms": (Paleta([("minecraft:yellow_terracotta", 4), ("minecraft:smooth_sandstone", 3), ("minecraft:sandstone", 2), ("minecraft:yellow_concrete_powder", 1)], 33), Paleta([("minecraft:yellow_terracotta", 4), ("minecraft:sandstone", 3), ("minecraft:smooth_sandstone", 2)], 34), NEON["ambar"], "minecraft:yellow_stained_glass"),
        "hunter": (Paleta([("minecraft:mossy_cobblestone", 3), ("minecraft:dark_oak_planks", 3), ("minecraft:spruce_planks", 2), ("minecraft:green_concrete", 1.5)], 35), Paleta([("minecraft:moss_block", 5), ("minecraft:podzol", 3), ("minecraft:dark_oak_planks", 2), ("minecraft:mossy_cobblestone", 1)], 36), "minecraft:red_concrete", "minecraft:red_stained_glass"),
    }[tema]
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            c.ponto(x, 0, z, piso)
    c.oca(x0, 1, z0, x1, ALT, z1, paleta_parede, piso=False, teto=True)
    # interior livre (a casca tem 1 de espessura; abre o miolo)
    c.limpar(x0 + 1, 1, z0 + 1, x1 - 1, ALT - 1, z1 - 1) if lado != "norte" else c.limpar(x0 + 1, 1, z0 + 1, x1 - 1, ALT - 1, z1 - 1)
    # reabre a ligação com o salão (a casca fechou a face voltada para o centro)
    if lado == "norte":
        c.limpar(x0 + 1, 1, z1, x1 - 1, 8, z1)
    elif lado == "oeste":
        c.limpar(x1, 1, z0 + 1, x1, 8, z1 - 1)
    else:
        c.limpar(x0, 1, z0 + 1, x0, 8, z1 - 1)
    # moldura do vão: pilastras e viga neon
    return_info = (x0, x1, z0, z1, centro, frente, neon, luz_cor)
    alcova_detalhes(c, lado, tema, return_info)


def alcova_detalhes(c: Cena, lado: str, tema: str, info: tuple) -> None:
    x0, x1, z0, z1, centro, frente, neon, luz_cor = info
    cx, cz = centro
    # viga neon na boca da alcova e luz da cor do jogo
    if lado == "norte":
        for x in range(x0, x1 + 1):
            c.ponto(x, 9, z1, neon)
            c.ponto(x, 10, z1, "minecraft:polished_blackstone")
        mx, mz = cx, z0 + 2
    elif lado == "oeste":
        for z in range(z0, z1 + 1):
            c.ponto(x1, 9, z, neon)
            c.ponto(x1, 10, z, "minecraft:polished_blackstone")
        mx, mz = x0 + 2, cz
    else:
        for z in range(z0, z1 + 1):
            c.ponto(x0, 9, z, neon)
            c.ponto(x0, 10, z, "minecraft:polished_blackstone")
        mx, mz = x1 - 2, cz
    # a máquina: base (1) e topo (2) do bloco customizado, de frente para o salão
    base = f"vulpus:maquina_{tema}_baixo"
    topo = f"vulpus:maquina_{tema}_topo"
    c.ponto(mx, 1, mz, (base, {"minecraft:cardinal_direction": {SUL: "south", NORTE: "north", LESTE: "east", OESTE: "west"}[frente]}))
    c.ponto(mx, 2, mz, (topo, {"minecraft:cardinal_direction": {SUL: "south", NORTE: "north", LESTE: "east", OESTE: "west"}[frente]}))
    # luz da cor da alcova: faixa no teto e dois pontos de luz
    for t in range(-5, 6, 5):
        if lado == "norte":
            c.ponto(cx + t, 9, cz, luz_cor)
            c.ponto(cx + t, 8, cz, LUZ)
        else:
            c.ponto(cx, 9, cz + t, luz_cor)
            c.ponto(cx, 8, cz + t, LUZ)
    tema_cenario(c, lado, tema, info)


def tema_cenario(c: Cena, lado: str, tema: str, info: tuple) -> None:
    x0, x1, z0, z1, centro, frente, neon, luz_cor = info
    rnd = random.Random(hash(tema) & 0xFFFF)
    # pontos de colocação relativos (u = ao longo da boca, v = fundo): converte para x,z
    def xz(u: int, v: int) -> tuple[int, int]:
        cx, cz = centro
        if lado == "norte":
            return cx + u, z1 - 1 - v
        if lado == "oeste":
            return x1 - 1 - v, cz + u
        return x0 + 1 + v, cz + u

    if tema == "skybound":
        # nuvens baixas no chão e ilhotas suspensas no teto, tudo em branco/rosa/azul
        for _ in range(26):
            u, v = rnd.randint(-6, 6), rnd.randint(0, 7)
            x, z = xz(u, v)
            c.ponto(x, 1, z, Paleta([("minecraft:white_wool", 3), ("minecraft:snow_block", 2), ("minecraft:pink_wool", 0.7)], rnd.randint(1, 99)))
        for (u, v) in ((-4, 4), (3, 6)):
            x, z = xz(u, v)
            c.esfera(x, 7, z, 1.6, "minecraft:white_concrete")
            c.ponto(x, 5, z, "minecraft:end_rod")
    elif tema == "backrooms":
        # papel de parede listrado (friso) e fluorescentes no teto, tapete de escritório
        for v in range(0, 9):
            for u in (-7, 7):
                x, z = xz(u, v)
                c.caixa(x, 1, z, x, 6, z, Paleta([("minecraft:yellow_terracotta", 5), ("minecraft:smooth_sandstone", 2)], 41 + v))
        for t in (-4, 0, 4):
            x, z = xz(t, 4)
            c.ponto(x, 9, z, "minecraft:sea_lantern")
        for u in range(-6, 7):
            for v in range(0, 9):
                x, z = xz(u, v)
                if (u + v) % 4 == 0:
                    c.ponto(x, 0, z, "minecraft:brown_terracotta")
    else:  # hunter
        # árvores escuras, névoa de musgo e lanternas vermelhas
        for (u, v) in ((-5, 2), (5, 3), (-4, 6), (4, 7)):
            x, z = xz(u, v)
            c.arvore(x, 1, z, 6, "minecraft:dark_oak_log", Paleta([("minecraft:dark_oak_leaves", 1)], 5), 2.2)
        for (u, v) in ((-6, 5), (6, 5)):
            x, z = xz(u, v)
            c.caixa(x, 1, z, x, 3, z, "minecraft:dark_oak_fence")
            c.ponto(x, 4, z, "minecraft:lantern")


def saida_sul(c: Cena) -> None:
    """Corredor de 7 x 10 até o portal de volta ao spawn, com arco neon e a placa."""
    x0, x1, z0, z1 = CX - 3, CX + 3, CZ + R, CZ + R + 10
    c.limpar(CX - 3, 1, CZ + R - 2, CX + 3, 8, CZ + R + 2)
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            c.ponto(x, 0, z, "minecraft:polished_deepslate" if (x + z) % 2 == 0 else "minecraft:deepslate_tiles")
    c.oca(x0 - 1, 1, z0, x1 + 1, 8, z1, PEDRA_ESCURA, piso=False, teto=True)
    c.limpar(x0, 1, z0, x1, 7, z1 - 1)
    # o portal: moldura de pedra negra, véu de vidro roxo, neon rosa e a luz
    for dx in (-3, 3):
        c.caixa(CX + dx, 1, z1, CX + dx, 7, z1, "minecraft:polished_blackstone")
    c.caixa(CX - 3, 7, z1, CX + 3, 7, z1, "minecraft:polished_blackstone")
    c.caixa(CX - 2, 1, z1, CX + 2, 6, z1, "minecraft:purple_stained_glass")
    for x in range(CX - 2, CX + 3):
        c.ponto(x, 0, z1, NEON["rosa"])
    c.ponto(CX, 5, z1 - 1, "minecraft:sea_lantern")
    c.ponto(CX, 2, z1 - 3, LUZ)
    c.ponto(CX, 6, z1 - 5, LUZ)
    for dx in (-3, 3):
        c.ponto(CX + dx, 5, z0 + 1, NEON["ambar"])


def main() -> Cena:
    c = Cena("arcade_hub", semente=3)
    salao(c)
    alcova(c, "norte", "hunter")
    alcova(c, "oeste", "backrooms")
    alcova(c, "leste", "skybound")
    saida_sul(c)
    return c


if __name__ == "__main__":
    cena = main()
    pasta = Path(__file__).resolve().parents[1] / ".saida"
    r = cena.construir(pasta)
    print(len(cena.blocos), "blocos |", r["avisos"], "|", r["png"])
