"""THE HUNTER, LOBBY: o Pavilhão da Floresta Silenciosa (hall circular de madeira escura, musgo e pedra, com uma árvore morta gigante no centro).

PLANTA (blocos; caixa 59 x 27 x 59, centro do salão em (29, 29)):
  Salão: raio interno 19, parede de 2, 12 de altura; cúpula achatada de ripas de abeto com nervuras de carvalho-escuro e um óculo de vidro verde.
  Centro: a ÁRVORE (tronco 3x3 de carvalho-escuro que sobe até a cúpula, raízes no chão, galhos nas nervuras) e, em volta dela, o ANEL DE ESPERA
    (bancos de escada voltados para dentro, com 4 entradas): a zona de espera de todo mundo, sem pressa e sem ninguém ser tirado.
  Oeste: 2 cabines SOLO (azul-claro). Leste: 3 cabines CAÇADA (vermelho). Cada uma é um pavilhão 5x5 aberto para o centro, com um pad 3x3 e
    dois bancos de espera na frente. Entre as cabines e a árvore há faixas de tapete (azul a oeste, vermelho a leste).
  Norte: o arco de entrada (vem do Arcade) e, atrás dele, o corredor com o véu ciano de volta. Sul: o mural de regras (quadro de carvalho).
PALETA (60-30-10): 60% pedra musgosa escura e madeira escura (parede/piso/cúpula), 30% abeto claro e musgo (piso, ripas, bancos), 10% acentos:
  vermelho (CAÇADA), ciano (SOLO e véu) e o âmbar das lanternas.
LUZ: lanternas penduradas em correntes pelas nervuras, vitrais verdes com luz atrás, cada cabine com a luz da sua cor, e `light_block` escondidos
  no alto para o nível 8+ sem estragar a penumbra.
"""
from __future__ import annotations

import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from construcao.cena import Cena, Paleta, escada, laje, LESTE, NORTE, OESTE, SUL  # noqa: E402

CX, CZ = 29, 29
R = 19
H = 12  # altura da parede
COPA_Y = H + 1
ALT = 0.72  # altura relativa da cúpula (0,5 = achatada; mais alto = mais nave)
FOLHA = ("minecraft:dark_oak_leaves", {"persistent_bit": True, "update_bit": False})

# pontos de referência (coordenadas da construção): pad = centro do pad 3x3 de cada cabine; chegada olha para o sul
ANCORAS = {
    "chegada": (CX, 1, CZ - R + 5),
    "saida": (CX - 2, 1, CZ - R - 5, CX + 2, 6, CZ - R - 3),
    "centro": (CX, 1, CZ),
    "pad_solo1": (CX - 12, 0, CZ - 6),
    "pad_solo2": (CX - 12, 0, CZ + 6),
    "pad_caca1": (CX + 12, 0, CZ - 9),
    "pad_caca2": (CX + 12, 0, CZ),
    "pad_caca3": (CX + 12, 0, CZ + 9),
    "mural": (CX, 6, CZ + R - 1),
}
LUZ = ("minecraft:light_block", {"block_light_level": 10})
LANT = ("minecraft:lantern", {"hanging": True})
LANT_P = ("minecraft:lantern", {"hanging": False})
ALMA = ("minecraft:soul_lantern", {"hanging": True})
CORRENTE = ("minecraft:iron_chain", {"pillar_axis": "y"})

MUSGO_PEDRA = Paleta([("minecraft:mossy_stone_bricks", 5), ("minecraft:stone_bricks", 3), ("minecraft:mossy_cobblestone", 2), ("minecraft:cracked_stone_bricks", 1)], 31)
MADEIRA = Paleta([("minecraft:dark_oak_planks", 7), ("minecraft:stripped_dark_oak_log", 1.5), ("minecraft:spruce_planks", 1)], 32)
RIPAS = Paleta([(FOLHA, 7), ("minecraft:moss_block", 2), ("minecraft:spruce_planks", 1.2), (("minecraft:azalea_leaves", {"persistent_bit": True, "update_bit": False}), 1)], 33)
PAINEL = Paleta([("minecraft:deepslate_bricks", 6), ("minecraft:polished_deepslate", 2), ("minecraft:cracked_deepslate_bricks", 1), ("minecraft:mossy_stone_bricks", 0.6)], 36)
PISO_A = Paleta([("minecraft:deepslate_tiles", 6), ("minecraft:blackstone", 3), ("minecraft:polished_blackstone", 2), ("minecraft:deepslate_bricks", 1)], 34)
TRONCO = Paleta([("minecraft:dark_oak_log", 8), ("minecraft:stripped_dark_oak_log", 1)], 35)


def d(x: float, z: float) -> float:
    return math.hypot(x - CX, z - CZ)


# ================================================================== piso
def piso(c: Cena) -> None:
    rnd = random.Random(4)
    for x in range(CX - R - 2, CX + R + 3):
        for z in range(CZ - R - 2, CZ + R + 3):
            r = d(x, z)
            if r > R + 1.6:
                continue
            if r < 4.2:
                b = "minecraft:moss_block"
            elif r < 6.2:
                b = "minecraft:mossy_stone_bricks"
            elif 7.4 <= r < 8.6:
                b = "minecraft:dark_oak_planks"
            elif R - 2.6 <= r < R - 1.4:
                b = "minecraft:spruce_planks"
            else:
                b = PISO_A
                if rnd.random() < 0.05:
                    b = "minecraft:moss_block"
            c.ponto(x, 0, z, b)


def tapetes(c: Cena) -> None:
    """Faixas de tapete: verde da entrada até a árvore; azul (SOLO) a oeste e vermelha (CAÇADA) a leste, das cabines até o anel."""
    for z in range(CZ - R + 1, CZ - 6):
        for x in (CX - 1, CX, CX + 1):
            c.ponto(x, 1, z, "minecraft:green_carpet" if x == CX else "minecraft:lime_carpet")
    for x in range(CX - 11, CX - 7):
        for z in (CZ - 6, CZ + 6):
            c.ponto(x, 1, z, "minecraft:light_blue_carpet")
    for x in range(CX + 8, CX + 11):
        for z in (CZ - 9, CZ, CZ + 9):
            c.ponto(x, 1, z, "minecraft:red_carpet")


# ================================================================== parede e janelas
def parede(c: Cena) -> None:
    c.cilindro(CX, 1, CZ, R + 1.5, 4, MUSGO_PEDRA, oco=True)  # base de pedra musgosa
    c.cilindro(CX, 5, CZ, R + 1.5, H - 4, PAINEL, oco=True)  # painéis de ardósia entre as pilastras de madeira (enxaimel)
    c.cilindro(CX, 5, CZ, R + 0.5, 1, "minecraft:stripped_dark_oak_log", oco=True)  # viga baixa (profundidade)
    c.cilindro(CX, H, CZ, R + 0.5, 1, "minecraft:stripped_dark_oak_log", oco=True)  # viga alta
    for i in range(24):  # pilastras de carvalho-escuro a cada 15 graus, saindo da parede para dentro
        a = math.radians(i * 15)
        x, z = round(CX + math.cos(a) * (R - 0.2)), round(CZ + math.sin(a) * (R - 0.2))
        c.caixa(x, 1, z, x, H - 1, z, "minecraft:dark_oak_log")
        c.ponto(x, 3, z, "minecraft:mossy_cobblestone")
    # vitrais altos (3 de largura x 5 de altura) com luz atrás, onde não há cabine nem entrada
    for graus in range(0, 360, 30):
        if graus in (90, 180, 0, 270, 330, 30, 150, 210):
            continue  # entrada (norte), mural (sul) e as alas das cabines ficam sem vitral
        a = math.radians(graus + 7.5)
        for t in (-0.12, 0, 0.12):
            aa = a + t
            x, z = round(CX + math.cos(aa) * (R + 0.9)), round(CZ + math.sin(aa) * (R + 0.9))
            c.caixa(x, 4, z, x, 8, z, "minecraft:green_stained_glass")
            x2, z2 = round(CX + math.cos(aa) * (R + 2)), round(CZ + math.sin(aa) * (R + 2))
            c.caixa(x2, 5, z2, x2, 7, z2, "minecraft:sea_lantern")


# ================================================================== cúpula, nervuras, árvore
def cupula(c: Cena) -> None:
    c.cupula(CX, COPA_Y, CZ, R + 1.6, RIPAS, espessura=1.5, altura_rel=ALT)
    topo = COPA_Y + int((R + 1.6) * ALT)
    # óculo de vidro verde no alto
    for x in range(CX - 4, CX + 5):
        for z in range(CZ - 4, CZ + 5):
            if d(x, z) <= 3.6:
                for y in range(topo - 2, topo + 2):
                    c.blocos.pop((x, y, z), None)
                c.ponto(x, topo - 1, z, "minecraft:green_stained_glass")
    # nervuras: 12, do pé da cúpula até perto do óculo, seguindo a elipse
    ry = (R + 1.6) * ALT
    for k in range(12):
        a = math.radians(k * 30)
        for i in range(0, 91):
            t = math.radians(i)
            rr = (R + 0.2) * math.cos(t)
            y = COPA_Y + ry * math.sin(t) - 0.6
            if rr < 3.4:
                break
            x, z = round(CX + math.cos(a) * rr), round(CZ + math.sin(a) * rr)
            c.ponto(x, round(y), z, "minecraft:stripped_dark_oak_log")
    # aro do óculo e luz escondida logo abaixo
    for ang in range(0, 360, 6):
        a = math.radians(ang)
        c.ponto(round(CX + math.cos(a) * 3.9), topo - 1, round(CZ + math.sin(a) * 3.9), "minecraft:dark_oak_planks")
    c.ponto(CX, topo - 3, CZ, LUZ)


def lustres(c: Cena) -> None:
    """Lanternas penduradas em correntes pelas nervuras, em dois anéis (raio 9 e 14). A corrente começa no primeiro bloco da cúpula sobre a coluna."""
    for raio, qtd, queda in ((9, 8, 4), (14, 12, 3)):
        for k in range(qtd):
            a = math.radians(k * 360 / qtd + (15 if raio == 14 else 0))
            x, z = round(CX + math.cos(a) * raio), round(CZ + math.sin(a) * raio)
            teto = next((y for y in range(COPA_Y, COPA_Y + 30) if (x, y, z) in c.blocos), None)
            if teto is None:
                continue
            for y in range(teto - queda, teto):
                c.ponto(x, y, z, CORRENTE)
            c.ponto(x, teto - queda - 1, z, LANT if k % 2 == 0 else ALMA)


def arvore(c: Cena) -> None:
    topo = COPA_Y + int((R + 1.6) * ALT) - 3
    for x in range(CX - 1, CX + 2):
        for z in range(CZ - 1, CZ + 2):
            c.caixa(x, 1, z, x, topo, z, TRONCO)
    # base alargada (5x5 recortada) e raízes que se espalham pelo chão
    for dx, dz in ((-2, 0), (2, 0), (0, -2), (0, 2), (-2, -1), (-2, 1), (2, -1), (2, 1), (-1, -2), (1, -2), (-1, 2), (1, 2)):
        c.caixa(CX + dx, 1, CZ + dz, CX + dx, 2, CZ + dz, "minecraft:dark_oak_log")
    rnd = random.Random(8)
    for k in range(8):
        a = math.radians(k * 45 + 12)
        for i in range(3, 8):
            x, z = round(CX + math.cos(a) * i), round(CZ + math.sin(a) * i)
            if d(x, z) < 5.4 and i < 4:
                continue
            if 5.0 <= d(x, z) <= 6.6:
                continue  # não invade o anel de espera
            c.ponto(x, 1, z, escada("minecraft:dark_oak_stairs", [LESTE, OESTE, SUL, NORTE][rnd.randrange(4)], False) if i < 6 else laje("minecraft:dark_oak_slab"))
            if i == 3:
                c.ponto(x, 2, z, "minecraft:moss_carpet")
    # galhos: do tronco para as nervuras (subindo em diagonal), com bulbos de luz
    for k in range(8):
        a = math.radians(k * 45 + 22.5)
        ant = None
        for i in range(0, 8):
            x, z, y = round(CX + math.cos(a) * (2 + i)), round(CZ + math.sin(a) * (2 + i)), topo - 4 + i // 2
            if ant is not None:
                ax, ay, az = ant
                # cada bloco encosta no anterior por uma FACE (nada de galho ligado só pela quina: era o "tronco voando")
                if x != ax:
                    c.ponto(x, ay, az, "minecraft:dark_oak_log")  # primeiro anda em x, depois em z, depois sobe: sempre face com face
                if z != az:
                    c.ponto(x, ay, z, "minecraft:dark_oak_log")
            c.ponto(x, y, z, "minecraft:dark_oak_log")
            ant = (x, y, z)
        # o bulbo de luz pende do FIM do galho, ligado por uma corrente contínua
        ex, ey, ez = ant
        for y in range(ey - 1, ey - 4, -1):
            c.ponto(ex, y, ez, CORRENTE)
        c.ponto(ex, ey - 4, ez, "minecraft:shroomlight")
    # o "olho": um bulbo vermelho no alto do tronco, o ponto focal
    c.ponto(CX, topo + 1, CZ, "minecraft:shroomlight")
    for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        c.ponto(CX + dx, topo + 1, CZ + dz, "minecraft:crying_obsidian")


def anel_espera(c: Cena) -> None:
    """Bancos de escada (voltados para a árvore) num anel de raio 5,6, com 4 entradas (norte, sul, leste, oeste)."""
    faces = {}
    for ang in range(0, 360, 4):
        a = math.radians(ang)
        x, z = round(CX + math.cos(a) * 5.6), round(CZ + math.sin(a) * 5.6)
        if (x, z) in faces:
            continue
        if abs(x - CX) <= 1 or abs(z - CZ) <= 1:
            continue  # entradas
        dx, dz = CX - x, CZ - z
        direc = (LESTE if dx > 0 else OESTE) if abs(dx) > abs(dz) else (SUL if dz > 0 else NORTE)
        faces[(x, z)] = direc
    for (x, z), direc in faces.items():
        c.ponto(x, 1, z, escada("minecraft:spruce_stairs", direc, False))
    for ang in range(0, 360, 90):
        a = math.radians(ang)
        c.ponto(round(CX + math.cos(a) * 6.8), 1, round(CZ + math.sin(a) * 6.8), "minecraft:dark_oak_fence")
        c.ponto(round(CX + math.cos(a) * 6.8), 2, round(CZ + math.sin(a) * 6.8), LANT_P)


# ================================================================== cabines
def cabine(c: Cena, px: int, pz: int, lado: int, solo: bool) -> None:
    """Pavilhão 5x5 aberto para o centro; `lado` = para onde fica a PAREDE DE TRÁS (-1 = oeste, a cabine do lado oeste; +1 = leste). A frente (aberta) olha o centro."""
    cor_pad = "minecraft:light_blue_concrete" if solo else "minecraft:red_concrete"
    borda = "minecraft:cyan_terracotta" if solo else "minecraft:crimson_planks"
    vidro = "minecraft:light_blue_stained_glass" if solo else "minecraft:red_stained_glass"
    lume = ALMA if solo else LANT
    lume_p = ("minecraft:soul_lantern", {"hanging": False}) if solo else LANT_P
    # piso 5x5: borda e o pad 3x3
    for x in range(px - 2, px + 3):
        for z in range(pz - 2, pz + 3):
            c.ponto(x, 0, z, cor_pad if abs(x - px) <= 1 and abs(z - pz) <= 1 else borda)
    # postes nos cantos (carvalho-escuro, 6 de altura) e viga com friso
    for dx in (-2, 2):
        for dz in (-2, 2):
            c.caixa(px + dx, 1, pz + dz, px + dx, 6, pz + dz, "minecraft:dark_oak_log")
            c.ponto(px + dx, 1, pz + dz, "minecraft:mossy_cobblestone")
    fundo_x = px + 2 * lado  # lado de trás (junto à parede do salão)
    # parede do fundo com vitral e luz atrás; laterais com guarda-corpo baixo
    c.caixa(fundo_x, 1, pz - 1, fundo_x, 5, pz + 1, vidro)
    c.caixa(fundo_x + lado, 1, pz - 1, fundo_x + lado, 5, pz + 1, "minecraft:shroomlight")  # luz escondida orgânica (correção do dono)
    for dz in (-2, 2):
        for dx in (-1, 0, 1):
            c.ponto(px + dx, 1, pz + dz, "minecraft:dark_oak_fence")
    # telhado: laje de abeto com beiral de escadas e uma lanterna da cor da cabine
    for x in range(px - 3, px + 4):
        for z in range(pz - 3, pz + 4):
            borda_telhado = abs(x - px) == 3 or abs(z - pz) == 3
            c.ponto(x, 7, z, laje("minecraft:spruce_slab") if borda_telhado else "minecraft:spruce_planks")
    for x in range(px - 2, px + 3):
        for z in range(pz - 2, pz + 3):
            if abs(x - px) == 2 or abs(z - pz) == 2:
                c.ponto(x, 7, z, "minecraft:dark_oak_planks")
    c.ponto(px, 8, pz, laje("minecraft:dark_oak_slab"))
    c.ponto(px, 6, pz, lume)
    # (correções do dono, 2026-11-11) pés e capitéis de escada nos postes, forro com laje e alçapão, laje sobre a cerca, luz de trás em cogumelo brilhante
    sobe = {(1, 0): OESTE, (-1, 0): LESTE, (0, 1): NORTE, (0, -1): SUL}  # a parte alta da escada encosta no poste
    for sx in (-1, 1):
        for sz in (-1, 1):
            for dx, dz in ((sx, 0), (0, sz)):
                direc = sobe[(dx, dz)]
                c.ponto(px + 2 * sx + dx, 1, pz + 2 * sz + dz, escada("minecraft:dark_oak_stairs", direc, False))
                c.ponto(px + 2 * sx + dx, 6, pz + 2 * sz + dz, escada("minecraft:dark_oak_stairs", direc, True))
    for k in (-1, 0, 1):
        for x, z in ((px + k, pz - 2), (px + k, pz + 2), (px - 2, pz + k), (px + 2, pz + k)):
            c.ponto(x, 6, z, laje("minecraft:spruce_slab", em_cima=True))
    for k in range(-1, 2):
        c.ponto(px + k, 6, pz - 3, ("minecraft:dark_oak_trapdoor", {"direction": 0, "open_bit": False, "upside_down_bit": True}))
        c.ponto(px + k, 6, pz + 3, ("minecraft:dark_oak_trapdoor", {"direction": 0, "open_bit": False, "upside_down_bit": True}))
    for dx in (-1, 0, 1):
        for dz in (-2, 2):
            c.ponto(px + dx, 2, pz + dz, laje("minecraft:spruce_slab"))  # laje sobre a cerca: ninguém para em meio bloco
    # luz da cor da cabine nos cantos da frente
    frente_x = px - 2 * lado
    for dz in (-2, 2):
        c.ponto(frente_x, 2, pz + dz, lume_p)
    # dois bancos de espera na frente (escadas voltadas para o pad) e um poste de luz
    bx = px - 4 * lado  # os bancos ficam na frente (do lado do centro)
    for dz in (-1, 1):
        c.ponto(bx, 1, pz + dz, escada("minecraft:spruce_stairs", LESTE if lado == 1 else OESTE, False))
    c.ponto(bx, 1, pz, "minecraft:dark_oak_fence")
    c.ponto(bx, 2, pz, laje("minecraft:spruce_slab"))
    c.ponto(bx, 3, pz, lume_p)


# ================================================================== entrada e mural
def entrada(c: Cena) -> None:
    z0 = CZ - R - 1
    # abre a parede (7 de largura x 8 de altura) e faz o arco de pedra
    c.limpar(CX - 3, 1, z0 - 1, CX + 3, 9, z0 + 3)
    for x in range(CX - 3, CX + 4):
        for z in range(z0 - 9, z0 + 3):
            c.ponto(x, 0, z, "minecraft:polished_deepslate" if (x + z) % 2 == 0 else "minecraft:deepslate_tiles")
    c.oca(CX - 4, 1, z0 - 9, CX + 4, 9, z0 - 2, MUSGO_PEDRA, piso=False, teto=True)
    c.limpar(CX - 3, 1, z0 - 9, CX + 3, 8, z0 - 2)  # inclui a parede da frente do corredor (z0 - 2): antes ela fechava a passagem
    for dx in (-3, 3):
        c.caixa(CX + dx, 1, z0 + 1, CX + dx, 8, z0 + 1, "minecraft:dark_oak_log")
    c.caixa(CX - 3, 8, z0 + 1, CX + 3, 8, z0 + 1, "minecraft:stripped_dark_oak_log")
    c.caixa(CX - 2, 9, z0 + 1, CX + 2, 9, z0 + 1, MUSGO_PEDRA)
    for dx in (-1, 0, 1):
        c.ponto(CX + dx, 10, z0 + 1, "minecraft:stone_brick_slab")
    c.ponto(CX - 2, 7, z0 + 1, ALMA)
    c.ponto(CX + 2, 7, z0 + 1, ALMA)
    # véu de vidro ciano no fim do corredor (volta ao Arcade), com luz atrás
    zv = z0 - 8
    c.caixa(CX - 2, 1, zv, CX + 2, 6, zv, "minecraft:cyan_stained_glass")
    c.caixa(CX - 2, 1, zv - 1, CX + 2, 6, zv - 1, "minecraft:sea_lantern")
    for dx in (-3, 3):
        c.caixa(CX + dx, 1, zv, CX + dx, 7, zv, "minecraft:dark_oak_log")
    c.caixa(CX - 3, 7, zv, CX + 3, 7, zv, "minecraft:dark_oak_planks")
    c.ponto(CX, 6, zv + 3, LUZ)
    # tapete verde do corredor
    for z in range(zv + 1, z0 + 2):
        c.ponto(CX, 1, z, "minecraft:green_carpet")


def mural(c: Cena) -> None:
    """Quadro de regras na parede sul: moldura de carvalho-escuro com fundo preto (o texto vem do jogo)."""
    z = CZ + R - 1
    c.caixa(CX - 5, 3, z, CX + 5, 9, z, "minecraft:dark_oak_planks")
    c.caixa(CX - 4, 4, z, CX + 4, 8, z, "minecraft:black_concrete")
    for x in (CX - 5, CX + 5):
        c.ponto(x, 10, z - 1, LANT_P)
    for x in range(CX - 5, CX + 6):
        c.ponto(x, 2, z - 1, laje("minecraft:dark_oak_slab"))


def luz_escondida(c: Cena) -> None:
    for ang in range(0, 360, 30):
        a = math.radians(ang + 15)
        c.ponto(round(CX + math.cos(a) * 15), H - 1, round(CZ + math.sin(a) * 15), LUZ)
    for ang in range(0, 360, 60):
        a = math.radians(ang)
        c.ponto(round(CX + math.cos(a) * 8), 3, round(CZ + math.sin(a) * 8), LUZ)


def main() -> Cena:
    c = Cena("hunter_lobby", semente=11)
    piso(c)
    parede(c)
    cupula(c)
    arvore(c)
    anel_espera(c)
    lustres(c)
    for nome, ponto in ANCORAS.items():
        if nome.startswith("pad_solo"):
            cabine(c, ponto[0], ponto[2], -1, True)
        elif nome.startswith("pad_caca"):
            cabine(c, ponto[0], ponto[2], +1, False)
    tapetes(c)
    entrada(c)
    mural(c)
    luz_escondida(c)
    return c


if __name__ == "__main__":
    cena = main()
    pasta = Path(__file__).resolve().parents[1] / ".saida"
    r = cena.construir(pasta)
    print(len(cena.blocos), "blocos |", r["avisos"], "|", r["png"])
