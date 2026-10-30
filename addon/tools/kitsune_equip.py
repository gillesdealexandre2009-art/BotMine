#!/usr/bin/env python3
"""Coleção KITSUNE (cosmética): armadura (4 peças), espada, machado, picareta, pá, enxada e lança.

REGRA DE OURO DA VULPUS: ZERO PAY-TO-WIN. Cada peça Kitsune tem exatamente os mesmos números da sua Netherite (ver STATS e o teste
tests/test_kitsune_equivalencia.py). Aqui só muda a APARÊNCIA.

Uso (dentro de BotVulpus/addon):
    python tools/kitsune_equip.py --previa      só gera as pranchas de conferência em docs/previas/ (não escreve no pack)
    python tools/kitsune_equip.py --escrever    escreve geometria, texturas, attachables, itens, lang e item_texture.json

Armadura: geometria própria e ENXUTA (inflate 0,3 a 0,6, contra 0,5 a 1,0 da armadura padrão do jogo) para não ficar "inchada".
As placas em relevo têm 0,25 a 0,4 de espessura. Os attachables seguem o jogo: um para o jogador (com a animação de offset, que ajusta
a armadura aos modelos Steve/Alex e a skins personalizadas) e um padrão para outros humanoides.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

RAIZ = Path(__file__).resolve().parent.parent
RP = RAIZ / "vulpus_rp"
BP = RAIZ / "vulpus_bp"
PREVIAS = RAIZ / "docs" / "previas"
sys.path.insert(0, str(Path(__file__).resolve().parent))

# ----------------------------------------------------------------------------- paleta (preto grafite, vermelho escuro, branco perolado, prata envelhecida)
def c(h):
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), 255)


K, G0, G1, G2, G3 = c("111116"), c("1e1e26"), c("2b2b36"), c("3a3a48"), c("4f4f60")
R0, R1, R2, R3 = c("4a0a12"), c("6e1019"), c("93202a"), c("b83a40")
S0, S1, S2, S3 = c("5d6268"), c("848a90"), c("a9aeb3"), c("cfd3d6")
P1, P2, P3 = c("c9c3b9"), c("e7e2d8"), c("f6f3ec")
T = (0, 0, 0, 0)


# ----------------------------------------------------------------------------- estatísticas (iguais às da Netherite, JSON do item)
# Fontes: lança = JSON oficial do jogo (behavior_packs/vanilla_1.26.0/items/netherite_spear.json, copiado campo a campo);
# armadura e ferramentas: o jogo não expõe o JSON (valores fixos no motor), então seguem a Minecraft Wiki (Bedrock) e a conferência
# DENTRO do jogo é o comando /vulpus:kitsuneauditoria (lê maxDurability e encantabilidade das duas peças e compara).
# max_durability no JSON = durabilidade da wiki (Bedrock) menos 2 (calibrado com a lança: wiki 2032, JSON oficial 2030).
STATS = {
    "helmet": {"protecao": 3, "dur": 406, "slot": "armor_head"},
    "chestplate": {"protecao": 8, "dur": 591, "slot": "armor_torso"},
    "leggings": {"protecao": 6, "dur": 554, "slot": "armor_legs"},
    "boots": {"protecao": 3, "dur": 480, "slot": "armor_feet"},
    # dano no JSON = dano da wiki (Bedrock) menos 1 (calibrado com a lança: wiki 6, JSON oficial 5). Wiki Bedrock: espada 9, machado 8,
    # picareta 7, pá 6, enxada 7. VALIDAR no jogo (ver docs/KITSUNE_EQUIVALENCIA.md): a wiki é a única fonte para estes cinco.
    "sword": {"dano": 8, "dur": 2030, "slot": "sword", "tags": ["minecraft:is_sword", "minecraft:netherite_tier"]},
    "axe": {"dano": 7, "dur": 2030, "slot": "axe", "tags": ["minecraft:is_axe", "minecraft:is_tool", "minecraft:netherite_tier"], "bloco": "minecraft:is_axe_item_destructible"},
    "pickaxe": {"dano": 6, "dur": 2030, "slot": "pickaxe", "tags": ["minecraft:is_pickaxe", "minecraft:is_tool", "minecraft:netherite_tier"], "bloco": "minecraft:is_pickaxe_item_destructible"},
    "shovel": {"dano": 5, "dur": 2030, "slot": "shovel", "tags": ["minecraft:is_shovel", "minecraft:is_tool", "minecraft:netherite_tier"], "bloco": "minecraft:is_shovel_item_destructible"},
    "hoe": {"dano": 6, "dur": 2030, "slot": "hoe", "tags": ["minecraft:is_hoe", "minecraft:is_tool", "minecraft:netherite_tier"], "bloco": "minecraft:is_hoe_item_destructible"},
}

NOMES = {
    "helmet": ("Kitsune Helmet", "Capacete Kitsune"), "chestplate": ("Kitsune Chestplate", "Peitoral Kitsune"),
    "leggings": ("Kitsune Leggings", "Calças Kitsune"), "boots": ("Kitsune Boots", "Botas Kitsune"),
    "sword": ("Kitsune Sword", "Espada Kitsune"), "axe": ("Kitsune Axe", "Machado Kitsune"),
    "pickaxe": ("Kitsune Pickaxe", "Picareta Kitsune"), "shovel": ("Kitsune Shovel", "Pá Kitsune"),
    "hoe": ("Kitsune Hoe", "Enxada Kitsune"), "spear": ("Kitsune Spear", "Lança Kitsune"),
}
DESC_PT = "Uma peça da coleção Kitsune. Sua aparência carrega a tradição de antigos guerreiros, sem alterar o poder do equipamento original."
DESC_EN = "A piece of the Kitsune collection. Its look carries the tradition of ancient warriors, without changing the power of the original gear."
ITENS = list(NOMES)

# ----------------------------------------------------------------------------- geometria legada 1.8.0 (a mesma estrutura de ossos da armadura do jogo)
OSSOS_BASE = {
    "body": {"pivot": [0, 24, 0], "parent": "waist"},
    "waist": {"pivot": [0, 12, 0], "neverRender": True},
    "head": {"pivot": [0, 24, 0], "parent": "body"},
    "hat": {"pivot": [0, 24, 0], "parent": "head"},
    "rightArm": {"pivot": [-5, 22, 0], "parent": "body"},
    "leftArm": {"pivot": [5, 22, 0], "parent": "body", "mirror": True},
    "rightLeg": {"pivot": [-1.9, 12, 0], "parent": "body"},
    "leftLeg": {"pivot": [1.9, 12, 0], "parent": "body", "mirror": True},
}
# cada cubo: (origem, tamanho, uv, inflate). Tamanhos sempre inteiros (a caixa UV não aceita fração); a espessura fina vem do inflate.
GEO = {
    "helmet": {
        "head": [([-4, 24, -4], [8, 8, 8], [0, 0], 0.6)],
        "hat": [
            ([-2, 31, -4.6], [4, 3, 1], [0, 32], 0.0),            # maedate: plaquinha de testa
            ([-3.6, 32.2, -1.5], [2, 2, 1], [12, 32], 0.0),       # orelhas de raposa (discretas)
            ([1.6, 32.2, -1.5], [2, 2, 1], [12, 32], 0.0, True),
            ([-4, 24, 3], [8, 3, 1], [20, 32], 0.35),              # nuca (shikoro)
        ],
    },
    "chestplate": {
        "body": [
            ([-4, 12, -2], [8, 12, 4], [16, 16], 0.6),
            ([-4, 22, -2], [8, 2, 4], [40, 32], 0.8),             # gola
            ([-3, 15, -3], [6, 6, 1], [0, 40], 0.0),              # placa frontal
            ([-3, 15, 2], [6, 6, 1], [0, 40], 0.0),               # placa das costas
        ],
        "rightArm": [([-8, 12, -2], [4, 12, 4], [40, 16], 0.55), ([-8, 20, -2], [4, 3, 4], [16, 40], 0.9), ([-8, 12, -2], [4, 4, 4], [34, 40], 0.8)],
        "leftArm": [([4, 12, -2], [4, 12, 4], [40, 16], 0.55), ([4, 20, -2], [4, 3, 4], [16, 40], 0.9), ([4, 12, -2], [4, 4, 4], [34, 40], 0.8)],
    },
    "leggings": {
        "body": [([-4, 12, -2], [8, 12, 4], [16, 16], 0.3)],
        "rightLeg": [([-3.9, 0, -2], [4, 12, 4], [0, 16], 0.35), ([-3.9, 5, -2], [4, 5, 4], [0, 32], 0.65)],
        "leftLeg": [([-0.1, 0, -2], [4, 12, 4], [0, 16], 0.35), ([-0.1, 5, -2], [4, 5, 4], [0, 32], 0.65)],
    },
    "boots": {
        "rightLeg": [([-3.9, 0, -2], [4, 12, 4], [0, 16], 0.6), ([-3.9, 3, -2], [4, 2, 4], [0, 48], 0.85)],
        "leftLeg": [([-0.1, 0, -2], [4, 12, 4], [0, 16], 0.6), ([-0.1, 3, -2], [4, 2, 4], [0, 48], 0.85)],
    },
}
LAYER = {"helmet": 1, "chestplate": 1, "leggings": 2, "boots": 1}


def geometria_json() -> dict:
    out = {"format_version": "1.8.0"}
    for peca, ossos in GEO.items():
        bones = []
        for nome, base in OSSOS_BASE.items():
            osso = {"name": nome, **base}
            cubos = ossos.get(nome, [])
            if cubos:
                osso["cubes"] = []
                for cb in cubos:
                    o, s, uv, inf = cb[:4]
                    d = {"origin": o, "size": s, "uv": uv}
                    if inf:
                        d["inflate"] = inf
                    if len(cb) > 4 and cb[4]:
                        d["mirror"] = True
                    osso["cubes"].append(d)
            bones.append(osso)
        out[f"geometry.vulpus.kitsune_{peca}"] = {
            "texturewidth": 64, "textureheight": 64,
            "visible_bounds_width": 2, "visible_bounds_height": 2, "visible_bounds_offset": [0, 1, 0],
            "bones": bones,
        }
    return out


# ----------------------------------------------------------------------------- pintura de pixel (numpy RGBA)
class Tela:
    def __init__(self, w=64, h=64):
        self.a = np.zeros((h, w, 4), dtype=np.uint8)

    def px(self, x, y, cor):
        if 0 <= y < self.a.shape[0] and 0 <= x < self.a.shape[1]:
            self.a[y, x] = cor

    def rect(self, x, y, w, h, cor):
        for yy in range(y, y + h):
            for xx in range(x, x + w):
                self.px(xx, yy, cor)

    def img(self):
        return Image.fromarray(self.a, "RGBA")


def retangulos(u, v, w, h, d):
    return {"north": (u + d, v + d, w, h), "south": (u + 2 * d + w, v + d, w, h), "east": (u, v + d, d, h), "west": (u + d + w, v + d, d, h),
            "up": (u + d, v, w, d), "down": (u + d + w, v, w, d)}


def lamelar(t: Tela, x, y, w, h, base=(G1, G2, G3, G0), cordao_a=6, cordao=(R1, R2), desl=0):
    """Placas de armadura japonesa (kozane): fileiras de 2 px com junta escura e um cordão vermelho a cada `cordao_a` linhas."""
    sombra, meio, luz, junta = base
    for j in range(h):
        for i in range(w):
            linha = j % 2
            col = (i + desl + (j // 2 % 2) * 2) % 4
            if cordao_a and j % cordao_a == cordao_a - 1:
                t.px(x + i, y + j, cordao[0])
            elif cordao_a and j % cordao_a == cordao_a - 2 and False:
                t.px(x + i, y + j, cordao[1])
            elif col == 0:
                t.px(x + i, y + j, junta)
            else:
                t.px(x + i, y + j, luz if linha == 0 else (meio if col != 3 else sombra))
    # cordão com realce
    if cordao_a:
        for j in range(h):
            if j % cordao_a == cordao_a - 1:
                for i in range(w):
                    t.px(x + i, y + j, cordao[1] if i % 2 == 0 else cordao[0])


def borda(t: Tela, x, y, w, h, cor_luz, cor_sombra, cor_cont=None):
    """Bisel de 1 px: luz em cima/esquerda, sombra embaixo/direita, contorno opcional por fora (dentro do retângulo)."""
    for i in range(w):
        t.px(x + i, y, cor_luz); t.px(x + i, y + h - 1, cor_sombra)
    for j in range(h):
        t.px(x, y + j, cor_luz); t.px(x + w - 1, y + j, cor_sombra)
    t.px(x + w - 1, y, cor_luz); t.px(x, y + h - 1, cor_sombra)
    if cor_cont:
        for i in range(w):
            pass


def faixa(t: Tela, x, y, w, h, cores):
    for j in range(h):
        for i in range(w):
            t.px(x + i, y + j, cores[min(len(cores) - 1, j * len(cores) // max(1, h))])


EMBLEMA = ("P....P",
           "PP..PP",
           "PPPPPP",
           "PKPPKP",
           "RPPPPR",
           ".RKKR.")


def emblema(t: Tela, x, y):
    cor = {"P": P2, "K": K, "R": R3, ".": None}
    for j, linha in enumerate(EMBLEMA):
        for i, ch in enumerate(linha):
            if cor[ch]:
                t.px(x + i, y + j, cor[ch])
    t.px(x, y, P3); t.px(x + 5, y, P3); t.px(x + 2, y + 2, P3)


def pintar_camada1() -> Image.Image:
    t = Tela()
    # ---------------- capacete: cabeça (0,0) 8x8x8
    R = retangulos(0, 0, 8, 8, 8)
    # topo (cúpula): grafite com cruz vermelha e cume prateado
    x, y, w, h = R["up"]
    lamelar(t, x, y, w, h, cordao_a=0)
    for i in range(w):
        t.px(x + i, y + 3, R1); t.px(x + i, y + 4, R2)
    for j in range(h):
        t.px(x + 3, y + j, R1); t.px(x + 4, y + j, R2)
    t.rect(x + 3, y + 3, 2, 2, S1); t.px(x + 3, y + 3, S2); t.px(x + 4, y + 4, S0)
    # laterais e fundo: faixa da testa/aba e proteção de bochecha; o resto aberto
    for face in ("east", "west", "south", "north"):
        x, y, w, h = R[face]
        # aro de baixo da cúpula (3 linhas): prata + faixa vermelha
        lamelar(t, x, y, w, 2, cordao_a=0, desl=1); t.rect(x, y + 2, w, 1, R2); t.rect(x, y + 3, w, 1, S1)
        if face == "north":
            # testa: aro prata mais baixo no centro e abertura do rosto (linhas 4 a 7, colunas 2 a 5)
            for j in range(4, 8):
                for i in range(w):
                    if 2 <= i <= 5:
                        t.px(x + i, y + j, T)
                    else:
                        t.px(x + i, y + j, G1 if j % 2 else G2)
            for j in range(4, 8):
                t.px(x + 1, y + j, S2); t.px(x + 6, y + j, S2)
            t.px(x + 2, y + 4, S1); t.px(x + 5, y + 4, S1)
        elif face in ("east", "west"):
            lamelar(t, x, y + 4, w, 4, cordao_a=0, desl=1)  # bochecha
            t.rect(x, y + 7, w, 1, S1)
            t.rect(x, y + 4, 1, 4, K) if face == "east" else t.rect(x + w - 1, y + 4, 1, 4, K)
        else:
            lamelar(t, x, y + 4, w, 4, cordao_a=4)
            t.rect(x, y + 7, w, 1, S1)
    # baixo: aberto (transparente)
    # ---------------- peças extras do capacete (metade de baixo da textura)
    # maedate (4x3x1) em (0,32): caixa UV 10x4
    R = retangulos(0, 32, 4, 3, 1)
    x, y, w, h = R["north"]
    t.rect(x, y, w, h, R2); borda(t, x, y, w, h, R3, R0); t.px(x + 1, y + 1, S3); t.px(x + 2, y + 1, S2); t.px(x + 1, y + 2, S2); t.px(x + 2, y + 2, S1)
    for face in ("south", "east", "west", "up", "down"):
        x, y, w, h = R[face]; t.rect(x, y, w, h, S1)
    # orelhas (2x2x1) em (12,32)
    R = retangulos(12, 32, 2, 2, 1)
    x, y, w, h = R["north"]
    t.rect(x, y, w, h, P2); t.px(x, y, P3); t.px(x + 1, y + 1, R2)
    for face in ("south", "east", "west", "up", "down"):
        x, y, w, h = R[face]; t.rect(x, y, w, h, P1)
    # nuca (8x3x1) em (20,32)
    R = retangulos(20, 32, 8, 3, 1)
    for face in ("north", "south"):
        x, y, w, h = R[face]; lamelar(t, x, y, w, h, cordao_a=0); t.rect(x, y + h - 1, w, 1, R2)
    for face in ("east", "west", "up", "down"):
        x, y, w, h = R[face]; t.rect(x, y, w, h, G1)
    # ---------------- peitoral: corpo (16,16) 8x12x4
    R = retangulos(16, 16, 8, 12, 4)
    for face in ("north", "south"):
        x, y, w, h = R[face]
        lamelar(t, x, y, w, h, cordao_a=6)
        t.rect(x, y + h - 2, w, 1, S2); t.rect(x, y + h - 1, w, 1, S0)   # barra de baixo prateada
        for j in range(h):
            t.px(x, y + j, K if j % 2 else G0); t.px(x + w - 1, y + j, K if j % 2 else G0)
    # costas: cordão vermelho central vertical e brasão pequeno (mon) prateado
    x, y, w, h = R["south"]
    for j in range(h - 2):
        t.px(x + 3, y + j, R2); t.px(x + 4, y + j, R1)
    t.px(x + 3, y + 2, S3); t.px(x + 4, y + 2, S2); t.px(x + 3, y + 3, S2); t.px(x + 4, y + 3, S1)
    for face in ("east", "west"):
        x, y, w, h = R[face]
        lamelar(t, x, y, w, h, cordao_a=6, desl=2)
        t.rect(x, y + h - 2, w, 1, S2); t.rect(x, y + h - 1, w, 1, S0)
    x, y, w, h = R["up"]; t.rect(x, y, w, h, S1); t.rect(x + 2, y + 1, 4, 2, G1)
    x, y, w, h = R["down"]; t.rect(x, y, w, h, G0)
    # braços (40,16) 4x12x4
    R = retangulos(40, 16, 4, 12, 4)
    for face in ("north", "south", "east", "west"):
        x, y, w, h = R[face]
        t.rect(x, y, w, h, G1)
        for j in range(h):
            for i in range(w):
                if (i + j) % 3 == 0:
                    t.px(x + i, y + j, G2)
        for i in range(w):
            t.px(x + i, y + 5, R1); t.px(x + i, y + 6, R2)       # tira vermelha no meio do braço
    x, y, w, h = R["up"]; t.rect(x, y, w, h, S1)
    x, y, w, h = R["down"]; t.rect(x, y, w, h, G0)
    # ombreira (4x3x4) em (16,40)
    R = retangulos(16, 40, 4, 3, 4)
    for face in ("north", "south", "east", "west"):
        x, y, w, h = R[face]
        t.rect(x, y, w, h, G2); t.rect(x, y, w, 1, S1); t.rect(x, y + 1, w, 1, G3); t.rect(x, y + 2, w, 1, R2)
        for j in range(h):
            t.px(x, y + j, K)
    x, y, w, h = R["up"]; t.rect(x, y, w, h, G2); t.rect(x + 1, y + 1, 2, 2, R2); t.px(x + 1, y + 1, R3)
    x, y, w, h = R["down"]; t.rect(x, y, w, h, G0)
    # braçadeira (4x4x4) em (34,40)
    R = retangulos(34, 40, 4, 4, 4)
    for face in ("north", "south", "east", "west"):
        x, y, w, h = R[face]
        t.rect(x, y, w, h, S0); t.rect(x, y, w, 1, S2); t.rect(x, y + 1, w, 1, S1); t.rect(x, y + h - 1, w, 1, K)
        t.rect(x, y + 2, w, 1, R1); t.px(x + 1, y + 2, R2)
    x, y, w, h = R["up"]; t.rect(x, y, w, h, S1)
    x, y, w, h = R["down"]; t.rect(x, y, w, h, S0)
    # gola (8x2x4) em (40,32)
    R = retangulos(40, 32, 8, 2, 4)
    for face in ("north", "south", "east", "west"):
        x, y, w, h = R[face]
        t.rect(x, y, w, 1, S1); t.rect(x, y + 1, w, 1, R1)
    x, y, w, h = R["up"]; t.rect(x, y, w, h, G1)
    x, y, w, h = R["down"]; t.rect(x, y, w, h, G0)
    # placa frontal/costas (6x6x1) em (0,40)
    R = retangulos(0, 40, 6, 6, 1)
    x, y, w, h = R["north"]
    t.rect(x, y, w, h, G0)
    emblema(t, x, y)
    x, y, w, h = R["south"]
    t.rect(x, y, w, h, G1); borda(t, x, y, w, h, S2, S0); t.rect(x + 2, y + 1, 2, 4, R2); t.px(x + 2, y + 1, R3); t.px(x + 3, y + 4, R1)
    for face in ("east", "west", "up", "down"):
        x, y, w, h = R[face]; t.rect(x, y, w, h, S1)
    # ---------------- botas: perna (0,16) 4x12x4 (só as linhas de baixo aparecem)
    R = retangulos(0, 16, 4, 12, 4)
    for face in ("north", "south", "east", "west"):
        x, y, w, h = R[face]
        for j in range(6, 12):
            for i in range(w):
                t.px(x + i, y + j, G1 if (i + j) % 2 else G2)
        t.rect(x, y + 6, w, 1, S1)                                # cano prateado
        t.rect(x, y + 7, w, 1, R2)
        t.rect(x, y + 11, w, 1, K)                                # sola
        if face == "north":
            t.px(x + 1, y + 9, S2); t.px(x + 2, y + 9, S1); t.px(x + 1, y + 10, R2); t.px(x + 2, y + 10, R1)  # bico com detalhe
    x, y, w, h = R["down"]; t.rect(x, y, w, h, K)
    # cano das botas (4x2x4) em (0,48)
    R = retangulos(0, 48, 4, 2, 4)
    for face in ("north", "south", "east", "west"):
        x, y, w, h = R[face]; t.rect(x, y, w, 1, S1); t.rect(x, y + 1, w, 1, R1)
    x, y, w, h = R["up"]; t.rect(x, y, w, h, G2)
    x, y, w, h = R["down"]; t.rect(x, y, w, h, S0)
    return t.img()


def pintar_camada2() -> Image.Image:
    t = Tela()
    # cintura (corpo 16,16): só a faixa de cima aparece (obi + cinto)
    R = retangulos(16, 16, 8, 12, 4)
    for face in ("north", "south", "east", "west"):
        x, y, w, h = R[face]
        t.rect(x, y, w, 2, R2); t.rect(x, y, w, 1, R3); t.rect(x, y + 2, w, 1, K)   # obi vermelho
        lamelar(t, x, y + 3, w, 3, cordao_a=0, desl=1)
        t.rect(x, y + 6, w, 1, S1)
    x, y, w, h = R["north"]; t.rect(x + 3, y, 2, 3, S2); t.px(x + 3, y, S3); t.px(x + 4, y + 2, S0)     # fivela
    # pernas (0,16) 4x12x4
    R = retangulos(0, 16, 4, 12, 4)
    for face in ("north", "south", "east", "west"):
        x, y, w, h = R[face]
        for j in range(h):
            for i in range(w):
                t.px(x + i, y + j, G1 if (i + j) % 2 else G0)
        for j in range(5, 11):
            for i in range(w):
                t.px(x + i, y + j, G2 if (i + j) % 2 else G1)
        t.rect(x, y + 5, w, 1, S2); t.rect(x, y + 6, w, 1, S1)       # joelho
        if face in ("east", "west"):
            t.rect(x, y, w, 12, G1)
            t.rect(x + 1, y + 5, 2, 1, R2)
    x, y, w, h = R["up"]; t.rect(x, y, w, h, G0)
    x, y, w, h = R["down"]; t.rect(x, y, w, h, G0)
    # coxote (haidate) 4x5x4 em (0,32)
    R = retangulos(0, 32, 4, 5, 4)
    for face in ("north", "south", "east", "west"):
        x, y, w, h = R[face]
        lamelar(t, x, y, w, h, cordao_a=0, desl=face == "south")
        t.rect(x, y, w, 1, S1)
        t.rect(x, y + h - 1, w, 1, R2)
        t.px(x, y + 1, K); t.px(x + w - 1, y + 1, K)
    x, y, w, h = R["up"]; t.rect(x, y, w, h, G2)
    x, y, w, h = R["down"]; t.rect(x, y, w, h, G0)
    return t.img()


# ----------------------------------------------------------------------------- ícones 16x16 (armadura e ferramentas)
CORES_ICONE = {".": T, "K": K, "A": G0, "G": G1, "g": G2, "h": G3, "R": R1, "r": R2, "q": R3, "S": S1, "s": S2, "z": S3, "P": P2, "p": P1, "o": P3, "D": S0, "X": R0}


def grade(linhas):
    t = Tela(16, 16)
    for y, ln in enumerate(linhas):
        for x, ch in enumerate(ln.ljust(16, ".")[:16]):
            if CORES_ICONE[ch][3]:
                t.px(x, y, CORES_ICONE[ch])
    return t.img()


ICONES = {
    "sword": [
        "..............KK",
        ".............KzoK",
        "............KzPpK",
        "...........KzPpSK",
        "..........KzPpSK.",
        ".........KzPpSK..",
        "........KzPpSK...",
        ".......KzPpSK....",
        "..KK..KzPpSK.....",
        "..KrKKzPpSK......",
        "...KrKPpSK.......",
        "....KqrKK........",
        "...KGrqKGK.......",
        "..KGgKKrRK.......",
        ".KAGK..KKK.......",
        "..KK.............",
    ],
    "axe": [
        "........KKKK....",
        ".......KzPPpK...",
        "......KzPPpSSK..",
        ".....KzPKKPpSK..",
        ".....KzPK.KpSK..",
        "......KPKGKSK...",
        ".......KKGgK....",
        "........KGgK....",
        ".......KGrgK....",
        "......KGgrK.....",
        ".....KGgrK......",
        "....KGgGK.......",
        "...KGgGK........",
        "..KGgAK.........",
        ".KGAK...........",
        "..KK............",
    ],
    "pickaxe": [
        "...KKKKKKKK.....",
        "..KzPPPPPpSK....",
        ".KzPpKKKKKpSK...",
        ".KPpK..KGgKpSK..",
        ".KpK...KGgK.KK..",
        ".KK....KGgK.....",
        ".......KGrgK....",
        "........KGgK....",
        ".........KGgK...",
        "..........KGgK..",
        "...........KGgK.",
        "............KGgK",
        ".............KAK",
        "..............KK",
        "................",
        "................",
    ],
    "shovel": [
        "..........KKKK..",
        ".........KzPPpK.",
        "........KzPPpSSK",
        "........KPPpSSSK",
        "........KpPpSSK.",
        ".........KSSSKK.",
        "........KGgKK...",
        ".......KGgK.....",
        "......KGrgK.....",
        ".....KGgrK......",
        "....KGgGK.......",
        "...KGgGK........",
        "..KGgAK.........",
        ".KGAK...........",
        "..KK............",
        "................",
    ],
    "hoe": [
        "....KKKKKK......",
        "...KzPPPPpK.....",
        "..KzPpKKKSK.....",
        "..KPpK..KGgK....",
        "..KKK...KGgK....",
        "........KGrgK...",
        ".........KGgK...",
        "..........KGgK..",
        "...........KGgK.",
        "............KGgK",
        ".............KAK",
        "..............KK",
        "................",
        "................",
        "................",
        "................",
    ],
    "spear": [
        "..............KK",
        ".............KzoK",
        "............KzPpK",
        "...........KzPpSK",
        "..........KKPpSK.",
        "........KKrKSSK..",
        ".......KqrKKK....",
        "......KGgK.......",
        ".....KGgK........",
        "....KGrgK........",
        "...KGgK..........",
        "..KGgK...........",
        ".KGgK............",
        "KGAK.............",
        "KKK..............",
        "................",
    ],
    "helmet": [
        "................",
        "......KKKK......",
        ".....KRrrRK.....",
        "....KGgzzgGK....",
        "...KGgzSSzgGK...",
        "...KgGKrRKGgK...",
        "..KKGKRrrRKGKK..",
        "..KSGGKKKKGGSK..",
        "..KpSGK..KGSpK..",
        "..KSpGK..KGpSK..",
        "..KKKKK..KKKKK..",
        "................",
        "................",
        "................",
        "................",
        "................",
    ],
    "chestplate": [
        "................",
        "..KKK......KKK..",
        ".KzSGKK..KKGSzK.",
        ".KzgGKzSSzKGgzK.",
        ".KGRGKGGGGKGRGK.",
        ".KGgGKgPPgKGgGK.",
        ".KKKGKGPKPGKGKK.",
        "...KGKGGRRGKGK..",
        "...KGKgGGgGKGK..",
        "...KGKrrrrrKGK..",
        "...KGKGgGgGKGK..",
        "...KSKGGGGGKSK..",
        "...KKKSSSSSKKK..",
        "................",
        "................",
        "................",
    ],
    "leggings": [
        "................",
        "...KKKKKKKKKK...",
        "...KrqrKKrqrK...",
        "...KSzSSSSzSK...",
        "...KGgGGKGgGK...",
        "...KgGgGKgGgK...",
        "...KGgGGKGgGK...",
        "...KSzSGKSzSK...",
        "...KGgGGKGgGK...",
        "...KGgGGKGgGK...",
        "...KGrGGKGrGK...",
        "...KGGGGKGGGK...",
        "...KKKKKKKKKK...",
        "................",
        "................",
        "................",
    ],
    "boots": [
        "................",
        "................",
        "................",
        "...KKKK..KKKK...",
        "...KzsKK.KzsK...",
        "...KrqK..KrqK...",
        "...KGgK..KGgK...",
        "...KGgK..KGgK...",
        "..KSGgK..KGgSK..",
        "..KgGGKK.KKGGgK.",
        "..KSsrrK.KrrsSK.",
        "..KKKKKK.KKKKKK.",
        "................",
        "................",
        "................",
        "................",
    ],
}


# ferramentas: desenhadas por formas (cabo em diagonal + cabeça) e com contorno automático
def _linha(t: Tela, x0, y0, x1, y1, cor, grossura=2):
    n = max(abs(x1 - x0), abs(y1 - y0))
    for i in range(n + 1):
        x = round(x0 + (x1 - x0) * i / max(1, n)); y = round(y0 + (y1 - y0) * i / max(1, n))
        for k in range(grossura):
            t.px(x + k, y, cor)


def _contorno(t: Tela):
    a = t.a.copy()
    h, w = a.shape[:2]
    for y in range(h):
        for x in range(w):
            if a[y, x, 3] == 0:
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    xx, yy = x + dx, y + dy
                    if 0 <= xx < w and 0 <= yy < h and a[yy, xx, 3] and tuple(a[yy, xx]) != tuple(K):
                        t.a[y, x] = K
                        break


def _cabo(t: Tela, x0, y0, x1, y1):
    _linha(t, x0, y0, x1, y1, G1)
    n = max(abs(x1 - x0), abs(y1 - y0))
    for i in range(n + 1):
        x = round(x0 + (x1 - x0) * i / max(1, n)); y = round(y0 + (y1 - y0) * i / max(1, n))
        t.px(x, y, G2)                                   # lado de luz
        if i % 4 == 1:
            t.px(x, y, R2); t.px(x + 1, y, R1)           # amarrações vermelhas
    t.px(x0, y0, G0); t.px(x0 + 1, y0, G0)               # pomo


def icone_ferramenta(tipo: str) -> Image.Image:
    t = Tela(16, 16)
    if tipo == "pickaxe":
        _cabo(t, 2, 14, 9, 6)
        for (xa, ya, xb, yb) in ((2, 6, 4, 3), (4, 3, 8, 2), (8, 2, 11, 3), (11, 3, 14, 6)):
            _linha(t, xa, ya, xb, yb, S2, 2)
        for (xa, ya, xb, yb) in ((2, 5, 4, 2), (4, 2, 8, 1), (8, 1, 11, 2), (11, 2, 14, 5)):
            _linha(t, xa, ya, xb, yb, P2, 1)
        for (xa, ya, xb, yb) in ((2, 7, 4, 4), (4, 4, 8, 3), (8, 3, 11, 4), (11, 4, 14, 7)):
            _linha(t, xa, ya, xb, yb, S1, 1)
        t.rect(8, 3, 2, 3, R2)                           # laço vermelho no encaixe
    elif tipo == "axe":
        _cabo(t, 2, 14, 9, 6)
        linhas = {1: (8, 12), 2: (7, 13), 3: (6, 14), 4: (6, 14), 5: (7, 13), 6: (8, 12), 7: (9, 11)}
        for y, (xa, xb) in linhas.items():
            for x in range(xa, xb + 1):
                t.px(x, y, P2 if x >= xb - 1 else (S2 if x >= xa + 2 else S1))
        t.rect(8, 6, 2, 3, R2)
    elif tipo == "shovel":
        _cabo(t, 2, 14, 9, 7)
        linhas = {0: (10, 12), 1: (9, 13), 2: (9, 13), 3: (9, 13), 4: (9, 13), 5: (10, 12), 6: (10, 11)}
        for y, (xa, xb) in linhas.items():
            for x in range(xa, xb + 1):
                t.px(x, y, P2 if x == xa else (S2 if x < xb else S1))
        t.rect(9, 6, 2, 1, R2)
    elif tipo == "hoe":
        _cabo(t, 2, 14, 10, 5)
        for x in range(4, 13):
            t.px(x, 2, P2); t.px(x, 3, S2 if x < 12 else S1)
        t.px(4, 4, S2); t.px(5, 4, S1); t.px(4, 5, S1)
        t.px(11, 4, R2); t.px(12, 4, R1)
    _contorno(t)
    return t.img()


def textura_lanca() -> Image.Image:
    """Textura 32x32 da lança em mãos (o jogo extruda esta imagem em 3D com `geometry.spear`, orientada como um ícone de item)."""
    t = Tela(32, 32)
    _linha(t, 3, 29, 20, 12, G1, 2)                       # haste
    n = 17
    for i in range(n + 1):
        x = round(3 + 17 * i / n); y = round(29 - 17 * i / n)
        t.px(x, y, G2)
        if i % 5 == 2:
            t.px(x, y, R2); t.px(x + 1, y, R1); t.px(x, y - 1, R2); t.px(x + 1, y + 1, R1)   # amarrações
    t.rect(2, 29, 3, 2, G0)
    # lâmina em folha: ao longo da diagonal (20,12) -> (31,1), largura em seno
    import math
    for y in range(0, 20):
        for x in range(16, 32):
            dx, dy = x + 0.5 - 20, y + 0.5 - 12
            a_ = (dx - dy) / math.sqrt(2); b_ = (dx + dy) / math.sqrt(2)
            if 0 <= a_ <= 14.5:
                meia = 3.3 * math.sin(math.pi * a_ / 14.5) ** 0.75
                if abs(b_) <= meia:
                    t.px(x, y, S3 if abs(b_) < 0.6 else (P2 if b_ < 0 else S1))
    # guarda e borla vermelha
    _linha(t, 18, 15, 22, 11, R2, 2); _linha(t, 17, 16, 21, 12, R1, 1)
    t.px(17, 17, R2); t.px(16, 18, R2); t.px(16, 19, R1); t.px(15, 19, R1); t.px(15, 20, R0)
    _contorno(t)
    return t.img()


def attachable_lanca() -> dict:
    oficial = json.loads((Path(__file__).resolve().parent / "kitsune_spear_attachable_oficial.json").read_text(encoding="utf-8"))
    d = oficial["minecraft:attachable"]["description"]
    d["identifier"] = "vulpus:kitsune_spear"
    d["textures"]["default"] = "textures/entity/spear/kitsune_spear"
    return oficial


# ----------------------------------------------------------------------------- escrita no pack
def attachable_armadura(peca: str, layer: int) -> dict:
    ident = f"vulpus:kitsune_{peca}"
    base = {
        "materials": {"default": "armor", "enchanted": "armor_enchanted"},
        "textures": {"default": f"textures/models/armor/kitsune_{layer}", "enchanted": "textures/misc/enchanted_actor_glint"},
        "geometry": {"default": f"geometry.vulpus.kitsune_{peca}"},
        "scripts": {"parent_setup": {"helmet": "variable.helmet_layer_visible = 0.0;", "chestplate": "variable.chest_layer_visible = 0.0;",
                                      "leggings": "variable.leg_layer_visible = 0.0;", "boots": "variable.boot_layer_visible = 0.0;"}[peca]},
        "render_controllers": ["controller.render.armor"],
    }
    jogador = json.loads(json.dumps(base))
    jogador["identifier"] = ident + ".player"
    jogador["item"] = {ident: "query.owner_identifier == 'minecraft:player'"}
    jogador["scripts"]["animate"] = ["offset"]
    jogador["animations"] = {"offset": f"animation.armor.{peca}.offset"}
    base["identifier"] = ident
    return {
        "padrao": {"format_version": "1.10.0", "minecraft:attachable": {"description": base}},
        "jogador": {"format_version": "1.10.0", "minecraft:attachable": {"description": jogador}},
    }


def json_item(item: str) -> dict:
    ident = f"vulpus:kitsune_{item}"
    comp: dict = {
        "minecraft:icon": {"textures": {"default": f"vulpus_kitsune_{item}"}},
        "minecraft:display_name": {"value": f"item.{ident}.name"},
        "minecraft:max_stack_size": 1,
        "minecraft:fire_resistant": {"value": True},
    }
    if item in ("helmet", "chestplate", "leggings", "boots"):
        s = STATS[item]
        comp["minecraft:wearable"] = {"slot": {"helmet": "slot.armor.head", "chestplate": "slot.armor.chest", "leggings": "slot.armor.legs", "boots": "slot.armor.feet"}[item], "protection": s["protecao"]}
        comp["minecraft:durability"] = {"max_durability": s["dur"]}
        comp["minecraft:enchantable"] = {"slot": s["slot"], "value": 15}
        comp["minecraft:repairable"] = {"repair_items": [{"items": [f"minecraft:netherite_{item}"], "repair_amount": "context.other->query.remaining_durability"}, {"items": ["minecraft:netherite_ingot"], "repair_amount": "query.max_durability * 0.25"}]}
        comp["minecraft:tags"] = {"tags": ["minecraft:is_armor", "minecraft:trimmable_armors"]}
        return {"format_version": "1.21.60", "minecraft:item": {"description": {"identifier": ident, "menu_category": {"category": "equipment"}}, "components": comp}}
    if item == "spear":
        # cópia campo a campo do JSON oficial (vanilla_1.26.0/items/netherite_spear.json); só mudam identificador, ícone, nome e sons
        oficial = json.loads((Path(__file__).resolve().parent / "kitsune_spear_oficial.json").read_text(encoding="utf-8"))
        comp2 = oficial["minecraft:item"]["components"]
        comp2["minecraft:icon"] = {"textures": {"default": f"vulpus_kitsune_{item}"}}
        comp2["minecraft:display_name"] = {"value": f"item.{ident}.name"}
        comp2["minecraft:repairable"]["repair_items"][0]["items"] = [ident, "minecraft:netherite_spear"]
        return {"format_version": oficial["format_version"], "minecraft:item": {"description": {"identifier": ident, "menu_category": {"category": "equipment"}}, "components": comp2}}
    s = STATS[item]
    comp["minecraft:hand_equipped"] = {"value": True}
    comp["minecraft:durability"] = {"max_durability": s["dur"]}
    comp["minecraft:damage"] = {"value": s["dano"]}
    comp["minecraft:enchantable"] = {"slot": s["slot"], "value": 15}
    comp["minecraft:repairable"] = {"repair_items": [{"items": [f"minecraft:netherite_{item}"], "repair_amount": "context.other->query.remaining_durability"}, {"items": ["minecraft:netherite_ingot"], "repair_amount": "query.max_durability * 0.25"}]}
    comp["minecraft:tags"] = {"tags": s["tags"]}
    if item == "sword":
        comp["minecraft:digger"] = {"use_efficiency": True, "destroy_speeds": [{"block": "minecraft:web", "speed": 15}]}  # teia: 15, como a espada de Netherite
    else:
        comp["minecraft:digger"] = {"use_efficiency": True, "destroy_speeds": [{"block": {"tags": f"q.any_tag('{s['bloco']}')"}, "speed": 9}]}  # tier Netherite = 9
    return {"format_version": "1.21.60", "minecraft:item": {"description": {"identifier": ident, "menu_category": {"category": "equipment"}}, "components": comp}}


def main():
    escrever = "--escrever" in sys.argv
    PREVIAS.mkdir(parents=True, exist_ok=True)
    c1, c2 = pintar_camada1(), pintar_camada2()
    iconess = {k: (icone_ferramenta(k) if k in ('pickaxe', 'axe', 'shovel', 'hoe') else grade(v)) for k, v in ICONES.items()}
    # contact sheet dos ícones
    folha = Image.new("RGBA", (len(iconess) * 16 * 6 + 12, 16 * 6 + 12), (40, 44, 70, 255))
    for i, (k, im) in enumerate(iconess.items()):
        g = im.resize((96, 96), Image.NEAREST)
        folha.paste(g, (6 + i * 96, 6), g)
    folha.save(PREVIAS / "kitsune_icones.png")
    textura_lanca().resize((256, 256), Image.NEAREST).save(PREVIAS / "kitsune_lanca_3d.png")
    c1.resize((256, 256), Image.NEAREST).save(PREVIAS / "kitsune_camada1.png")
    c2.resize((256, 256), Image.NEAREST).save(PREVIAS / "kitsune_camada2.png")
    print("prévias em", PREVIAS)
    if not escrever:
        return
    (RP / "models" / "entity").mkdir(parents=True, exist_ok=True)
    (RP / "models" / "entity" / "kitsune_armor.geo.json").write_text(json.dumps(geometria_json(), indent=1), encoding="utf-8")
    (RP / "textures" / "models" / "armor").mkdir(parents=True, exist_ok=True)
    c1.save(RP / "textures" / "models" / "armor" / "kitsune_1.png")
    c2.save(RP / "textures" / "models" / "armor" / "kitsune_2.png")
    (RP / "textures" / "vulpus" / "itens").mkdir(parents=True, exist_ok=True)
    for k, im in iconess.items():
        im.save(RP / "textures" / "vulpus" / "itens" / f"kitsune_{k}.png")
    (BP / "items").mkdir(exist_ok=True)
    for item in ITENS:
        (BP / "items" / f"kitsune_{item}.json").write_text(json.dumps(json_item(item), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (RP / "attachables").mkdir(exist_ok=True)
    for peca in ("helmet", "chestplate", "leggings", "boots"):
        att = attachable_armadura(peca, LAYER[peca])
        (RP / "attachables" / f"kitsune_{peca}.json").write_text(json.dumps(att["padrao"], indent=2), encoding="utf-8")
        (RP / "attachables" / f"kitsune_{peca}.player.json").write_text(json.dumps(att["jogador"], indent=2), encoding="utf-8")
    (RP / "textures" / "entity" / "spear").mkdir(parents=True, exist_ok=True)
    textura_lanca().save(RP / "textures" / "entity" / "spear" / "kitsune_spear.png")
    (RP / "attachables" / "kitsune_spear.json").write_text(json.dumps(attachable_lanca(), indent=2), encoding="utf-8")
    # item_texture.json e lang
    it = RP / "textures" / "item_texture.json"
    raw = it.read_bytes(); bom = raw.startswith(b"\xef\xbb\xbf")
    d = json.loads(raw.decode("utf-8-sig"))
    for k in ITENS:
        d["texture_data"][f"vulpus_kitsune_{k}"] = {"textures": f"textures/vulpus/itens/kitsune_{k}"}
    it.write_bytes((b"\xef\xbb\xbf" if bom else b"") + json.dumps(d, indent=2).encode("utf-8"))
    for arq, idx, desc in (("pt_BR.lang", 1, DESC_PT), ("en_US.lang", 0, DESC_EN)):
        p = RP / "texts" / arq
        raw = p.read_bytes(); bom = raw.startswith(b"\xef\xbb\xbf")
        linhas = [l for l in raw.decode("utf-8-sig").splitlines() if "kitsune_" not in l or not l.startswith("item.vulpus:kitsune_")]
        for k in ITENS:
            linhas.append(f"item.vulpus:kitsune_{k}.name=§c{NOMES[k][idx]}")
        p.write_bytes((b"\xef\xbb\xbf" if bom else b"") + ("\n".join(linhas) + "\n").encode("utf-8"))
    print("escrito")


if __name__ == "__main__":
    main()
