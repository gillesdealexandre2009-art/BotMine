"""Gera as texturas da bandeira do Capture the Flag (entidade vulpus:bandeira), os estilos Kitsune, os ícones e a prévia.

Uso, a partir da pasta addon/:
    python tools/gerar_bandeira.py            # gera tudo, mas preserva PNGs trocados à mão
    python tools/gerar_bandeira.py --forcar   # sobrescreve até os PNGs trocados à mão

Saída:
- vulpus_rp/textures/vulpus/entidades/bandeira_<cor>.png (64x64), uma por cor de clã, na ordem de
  CORES_CLA (sistemas/cla_dados.js): o render controller escolhe pelo índice (propriedade vulpus:cor).
  Mapa da textura (o mesmo do models/entity/bandeira.geo.json):
    pano 28x16 em (0, 0): coluna 0 encosta no mastro; borda (lados finos do pano) em (30, 0);
    mastro 2x48 em (32, 0) e topo/fundo em (36, 0); pé 4x2 em (40, 0) e 4x4 em (40, 4);
    ponta 3x3 em (46, 0);
- vulpus_rp/textures/vulpus/entidades/bandeira_k_<estilo>.png (128x128): os 12 estilos Kitsune, na ordem de
  ESTILOS_BANDEIRA (cla_dados.js); o render controller escolhe pela propriedade vulpus:estilo (índice + 1).
  Mapa no comentário da seção "bandeiras Kitsune" (o pano tem 4 quadros de animação);
- vulpus_rp/textures/vulpus/ui/bandeira_<estilo>.png (16x16): ícone de cada estilo no menu do clã;
- vulpus_rp/textures/vulpus/ui/bandeira.png (16x16): ícone do botão "Marcar a bandeira";
- docs/previas/bandeiras.png: as 12 bandeiras das cores e, embaixo, os 8 estilos montados com os 4 quadros.

Desenho pixel a pixel, sem antialias. Cada PNG leva a assinatura do gerar_texturas.py; um PNG trocado à mão
não é sobrescrito sem --forcar.
"""

from __future__ import annotations

import argparse
import colorsys
import math
import random
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.dont_write_bytecode = True  # sem __pycache__ dentro de tools/

from gerar_texturas import salvar_png  # noqa: E402
import bandeira_modelo  # noqa: E402  (geometria, animações, entidade-cliente e render controllers)
from bandeira_modelo import UV  # noqa: E402

ADDON = Path(__file__).resolve().parent.parent
RP = ADDON / "vulpus_rp"
PASTA_ENTIDADES = RP / "textures" / "vulpus" / "entidades"
ICONE = RP / "textures" / "vulpus" / "ui" / "bandeira.png"
PREVIA = ADDON / "docs" / "previas" / "bandeiras.png"

# Cores dos códigos § do jogo, na ordem de CORES_CLA (cla_dados.js). Mudou lá, muda aqui.
CORES = [
    ("6", (255, 170, 0)),
    ("e", (255, 255, 85)),
    ("a", (85, 255, 85)),
    ("b", (85, 255, 255)),
    ("c", (255, 85, 85)),
    ("d", (255, 85, 255)),
    ("9", (85, 85, 255)),
    ("5", (170, 0, 170)),
    ("3", (0, 170, 170)),
    ("2", (0, 170, 0)),
    ("f", (255, 255, 255)),
    ("g", (221, 214, 5)),
]

CREME = (255, 244, 230)
GRAFITE = (52, 46, 44)
MADEIRA = (112, 74, 42)
MADEIRA_ESCURA = (84, 54, 30)
OURO = (232, 184, 64)
OURO_CLARO = (255, 222, 120)
OURO_ESCURO = (170, 120, 30)

PANO_L, PANO_A = 28, 16
# Raposinha simétrica (9x8) no meio do pano: X = pelo, O = olho/nariz.
RAPOSA = [
    "X.......X",
    "XX.....XX",
    "XXXXXXXXX",
    "XOXXXXXOX",
    "XXXXXXXXX",
    ".XXXOXXX.",
    "..XXXXX..",
    "...XXX...",
]


def tom(cor: tuple, fator: float) -> tuple:
    """Clareia (>1) ou escurece (<1) uma cor RGB."""
    return tuple(max(0, min(255, round(c * fator))) for c in cor)


def clara(cor: tuple) -> bool:
    return (0.299 * cor[0] + 0.587 * cor[1] + 0.114 * cor[2]) > 200


def pintar_retangulo(img: Image.Image, x: int, y: int, l: int, a: int, cor: tuple) -> None:
    for i in range(x, x + l):
        for j in range(y, y + a):
            img.putpixel((i, j), (*cor, 255))


def textura(cor: tuple) -> Image.Image:
    """Textura 64x64 de uma bandeira na cor do clã."""
    img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    borda = tom(cor, 0.62)
    luz = tom(cor, 1.12) if not clara(cor) else cor
    sombra = tom(cor, 0.84)
    # Pano: cor do clã com luz em cima, sombra embaixo e borda escura.
    for x in range(PANO_L):
        for y in range(PANO_A):
            c = luz if y < 5 else sombra if y >= 12 else cor
            if y in (0, PANO_A - 1) or x in (0, PANO_L - 1):
                c = borda
            img.putpixel((x, y), (*c, 255))
    # Faixa fina perto da ponta solta (fica bonita com o pano tremulando).
    for y in range(1, PANO_A - 1):
        img.putpixel((PANO_L - 3, y), (*sombra, 255))
    emblema = GRAFITE if clara(cor) else CREME
    olho = tom(cor, 0.45) if not clara(cor) else tom(cor, 0.7)
    x0 = (PANO_L - len(RAPOSA[0])) // 2
    y0 = (PANO_A - len(RAPOSA)) // 2
    for j, linha in enumerate(RAPOSA):
        for i, ch in enumerate(linha):
            if ch == "X":
                img.putpixel((x0 + i, y0 + j), (*emblema, 255))
            elif ch == "O":
                img.putpixel((x0 + i, y0 + j), (*olho, 255))
    # Lados finos do pano.
    img.putpixel((30, 0), (*borda, 255))
    # Mastro: madeira com anéis dourados a cada 12 px.
    for y in range(48):
        anel = y % 12 == 0
        img.putpixel((32, y), (*(OURO if anel else MADEIRA), 255))
        img.putpixel((33, y), (*(OURO_ESCURO if anel else MADEIRA_ESCURA), 255))
    pintar_retangulo(img, 36, 0, 2, 2, MADEIRA)
    # Pé e ponta dourados.
    pintar_retangulo(img, 40, 0, 4, 2, OURO_ESCURO)
    pintar_retangulo(img, 40, 4, 4, 4, OURO)
    pintar_retangulo(img, 46, 0, 3, 3, OURO)
    img.putpixel((46, 0), (*OURO_CLARO, 255))
    # Estandarte (regiões novas, ver bandeira_modelo.py): anéis e pedestal dourados, travessa de madeira, borlas na cor do clã.
    pintar_retangulo(img, *UV["anel_lado"], 3, 1, OURO)
    pintar_retangulo(img, *UV["anel_topo"], 3, 3, OURO)
    img.putpixel((UV["anel_topo"][0] + 1, UV["anel_topo"][1] + 1), (*OURO_ESCURO, 255))
    pintar_retangulo(img, *UV["travessa"], 2, 2, MADEIRA)
    img.putpixel((UV["travessa"][0], UV["travessa"][1] + 1), (*MADEIRA_ESCURA, 255))
    pintar_retangulo(img, *UV["corrente"], 1, 3, OURO_ESCURO)
    pintar_retangulo(img, *UV["borla"], 2, 3, cor)
    pintar_retangulo(img, UV["borla"][0], UV["borla"][1] + 2, 2, 1, tom(cor, 0.7))
    pintar_retangulo(img, *UV["borla_topo"], 2, 2, OURO)
    pintar_retangulo(img, *UV["ped1_lado"], 6, 1, OURO_ESCURO)
    pintar_retangulo(img, *UV["ped1_topo"], 6, 6, OURO)
    pintar_retangulo(img, UV["ped1_topo"][0] + 1, UV["ped1_topo"][1] + 1, 4, 4, OURO_ESCURO)
    pintar_retangulo(img, *UV["ped2_lado"], 4, 2, OURO_ESCURO)
    pintar_retangulo(img, *UV["ped2_topo"], 4, 4, OURO)
    return img


def icone() -> Image.Image:
    """Ícone 16x16: mastro com a bandeira laranja e a raposinha."""
    img = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    laranja = CORES[0][1]
    pintar_retangulo(img, 3, 2, 1, 14, MADEIRA)
    pintar_retangulo(img, 2, 1, 3, 1, OURO)
    pintar_retangulo(img, 2, 15, 3, 1, OURO_ESCURO)
    pintar_retangulo(img, 4, 2, 10, 8, tom(laranja, 0.62))
    pintar_retangulo(img, 5, 3, 8, 6, laranja)
    for i, j in ((7, 4), (10, 4), (7, 5), (8, 5), (9, 5), (10, 5), (8, 6), (9, 6), (8, 7), (9, 7)):
        img.putpixel((i, j), (*CREME, 255))
    return img


# ---------------------------------------------------------------- bandeiras Kitsune (9 estilos)
#
# Textura 128x128 (o dobro da geometria 64x64: cada unidade de UV vira 2x2 px, o pano ganha detalhe).
# Mapa em unidades de UV (multiplique por 2 para o pixel):
#   pano 28x16 em quatro quadros: (0, 0), (0, 16), (0, 32) e (0, 48); borda de cada quadro em (30, 16k);
#   as caudas extras (só Nove Caudas) 9x16 em (50, 16k), lados transparentes em (60, 16k).
#   O render controller "kitsune" desenha só o pano (com a franja) e as caudas e troca de quadro com uv_anim (offset 1/4).
#   As regiões do ESTANDARTE (anéis, travessa, borlas, pedestal, franja, lança, orelhas 2x3, rastro) estão em bandeira_modelo.py (UV).
#   Fixos (render controller normal): mastro (32, 0), topo do mastro (36, 0), pé (40, 0) e (40, 4),
#   ponta (46, 0), orelhas (36, 10) frente / (37, 10) lado / (38, 10) cima / (38, 11) baixo,
#   pixel transparente (44, 10), enfeite do topo 7x7 em (36, 16), orbe 2x2 em (36, 26) e (38, 26).
# A ordem de ESTILOS é a de ESTILOS_BANDEIRA (sistemas/cla_dados.js): propriedade vulpus:estilo = índice + 1.

PASTA_UI = RP / "textures" / "vulpus" / "ui"
LADO_K = 128
# Brilho à noite (material emissivo; ver bandeira_modelo.py). [NV] o jogo lê o alpha como "quanto menos alpha, mais brilho" (0 = recorte);
# 140 fica acima do corte de 50% do alphatest e deve dar um brilho parcial; a orbe usa material sem recorte e brilha cheia com alpha baixo.
ALPHA_BRILHO = 140
ALPHA_BRILHO_CHEIO = 24
# Estilos de pano escuro em que os pixels mais claros (estrelas, brasas, lua, chamas, olhos, gema) brilham à noite.
BRILHO_NO_PANO = {"lunar", "espirito", "brasa", "aurora", "estelar", "sombra", "booster"}
QUADROS = 4
PW, PH = PANO_L * 2, PANO_A * 2  # pano de um quadro, em pixels
CW, CH = 18, 32  # caudas extras, em pixels


def misturar(a: tuple, b: tuple, t: float) -> tuple:
    t = max(0.0, min(1.0, t))
    return tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))


def hsv(h: float, s: float, v: float) -> tuple:
    r, g, b = colorsys.hsv_to_rgb(h % 1.0, max(0.0, min(1.0, s)), max(0.0, min(1.0, v)))
    return (round(r * 255), round(g * 255), round(b * 255))


class Tela:
    """Imagem RGBA com escrita protegida pelas bordas e mistura por alfa."""
    def __init__(self, l: int, a: int, fundo: tuple | None = None) -> None:
        self.l, self.a = l, a
        self.img = Image.new("RGBA", (l, a), (*fundo, 255) if fundo else (0, 0, 0, 0))

    def por(self, x: float, y: float, cor: tuple, alfa: float = 1.0) -> None:
        x, y = int(round(x)), int(round(y))
        if not (0 <= x < self.l and 0 <= y < self.a) or alfa <= 0:
            return
        if alfa >= 1:
            self.img.putpixel((x, y), (*cor[:3], 255))
            return
        r, g, b, a = self.img.getpixel((x, y))
        if a == 0:
            self.img.putpixel((x, y), (*cor[:3], round(255 * alfa)))
            return
        self.img.putpixel((x, y), (*misturar((r, g, b), cor, alfa), a))

    def somar(self, x: int, y: int, cor: tuple, forca: float) -> None:
        """Luz somada (brilho): clareia na direção da cor."""
        if not (0 <= x < self.l and 0 <= y < self.a):
            return
        r, g, b, a = self.img.getpixel((x, y))
        novo = tuple(min(255, round(c + k * forca)) for c, k in zip((r, g, b), cor))
        self.img.putpixel((x, y), (*novo, a if a else 255))

    def ret(self, x: int, y: int, l: int, a: int, cor: tuple) -> None:
        for i in range(x, x + l):
            for j in range(y, y + a):
                self.por(i, j, cor)

    def disco(self, cx: float, cy: float, r: float, cor: tuple, alfa: float = 1.0) -> None:
        for j in range(int(cy - r - 1), int(cy + r + 2)):
            for i in range(int(cx - r - 1), int(cx + r + 2)):
                if (i - cx) ** 2 + (j - cy) ** 2 <= r * r:
                    self.por(i, j, cor, alfa)

    def linha(self, x0: float, y0: float, x1: float, y1: float, cor: tuple, alfa: float = 1.0) -> None:
        n = int(max(abs(x1 - x0), abs(y1 - y0))) + 1
        for k in range(n + 1):
            t = k / n
            self.por(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, cor, alfa)

    def mascara(self, padrao: list[str], x0: int, y0: int, cores: dict, escala: int = 1) -> None:
        for j, linha in enumerate(padrao):
            for i, ch in enumerate(linha):
                if ch in cores:
                    self.ret(x0 + i * escala, y0 + j * escala, escala, escala, cores[ch])


def ruido(semente: int):
    """Ruído de valor 2D suave (0..1), determinístico."""
    rnd = random.Random(semente)
    grade = [[rnd.random() for _ in range(64)] for _ in range(64)]

    def f(x: float, y: float) -> float:
        x0, y0 = math.floor(x), math.floor(y)
        tx, ty = x - x0, y - y0
        tx, ty = tx * tx * (3 - 2 * tx), ty * ty * (3 - 2 * ty)
        g = lambda i, j: grade[j % 64][i % 64]  # noqa: E731
        a = g(x0, y0) + (g(x0 + 1, y0) - g(x0, y0)) * tx
        b = g(x0, y0 + 1) + (g(x0 + 1, y0 + 1) - g(x0, y0 + 1)) * tx
        return a + (b - a) * ty

    return f


def fundo(cima: tuple, baixo: tuple, perto: tuple | None = None) -> Tela:
    """Pano com degradê vertical (e, opcional, horizontal a partir do mastro)."""
    t = Tela(PW, PH)
    for y in range(PH):
        base = misturar(cima, baixo, y / (PH - 1))
        for x in range(PW):
            c = misturar(perto, base, min(1, x / (PW * 0.55))) if perto else base
            t.por(x, y, c)
    return t


def moldura(t: Tela, escura: tuple, friso: tuple) -> None:
    """Borda escura de 1 px e um friso fino por dentro (o lado do mastro também)."""
    for x in range(PW):
        t.por(x, 0, escura)
        t.por(x, PH - 1, escura)
        t.por(x, 2, friso, 0.85)
        t.por(x, PH - 3, friso, 0.85)
    for y in range(PH):
        t.por(0, y, escura)
        t.por(PW - 1, y, escura)
    for y in range(2, PH - 2):
        t.por(2, y, friso, 0.85)


RAPOSA_GRANDE = [
    "X.........X",
    "XX.......XX",
    "XWX.....XWX",
    "XXXXXXXXXXX",
    "XXXXXXXXXXX",
    "XOOXXXXXOOX",
    "XXXXXXXXXXX",
    ".XXXXNXXXX.",
    "..XXXXXXX..",
    "...XXXXX...",
    "....XXX....",
]


def raposa(t: Tela, x0: int, y0: int, pelo: tuple, olho: tuple, dentro: tuple | None = None, escala: int = 1) -> None:
    t.mascara(RAPOSA_GRANDE, x0, y0, {"X": pelo, "W": dentro or pelo, "O": olho, "N": olho}, escala)


# ---------------------------------------------------------------- cada estilo: pano(k), caudas(k), enfeite

def cauda(t: Tela, x0: float, y0: float, ang: float, comp: float, achata: float, curva: float, fase: float,
          contorno: tuple, corpo: tuple, ponta: tuple, grossura: float = 3.0) -> None:
    """Cauda fofa de raposa: grossa no meio, ponta redonda clara, curvando para um lado."""
    passos = int(comp * 2)
    pontos = []
    for s in range(passos + 1):
        u = s / passos
        dx = math.cos(ang) * comp * u
        dy = math.sin(ang) * comp * u * achata
        nx, ny = -math.sin(ang), math.cos(ang) * achata
        dobra = curva * u * u + math.sin(fase + u * 3.2) * 0.9 * u
        pontos.append((x0 + dx + nx * dobra, y0 + dy + ny * dobra, 0.9 + grossura * math.sin(math.pi * (0.22 + 0.72 * u)), u))
    for x, y, r, _u in pontos:
        t.disco(x, y, r + 0.9, contorno)
    for x, y, r, u in pontos:
        t.disco(x, y, r, ponta if u > 0.7 else misturar(corpo, ponta, max(0.0, (u - 0.55) / 0.15)) if u > 0.55 else corpo)


def pano_caudas(k: int) -> Tela:
    t = fundo((236, 104, 30), (176, 46, 22), (250, 150, 50))
    # Brilho em diagonal passando pelo pano (um quadro por vez).
    for y in range(PH):
        for x in range(PW):
            d = (x + y - k * 18) % 72
            if d < 5:
                t.somar(x, y, (255, 220, 160), 0.22 * (1 - abs(d - 2) / 3))
    dourado, branco, contorno = (255, 196, 120), (255, 252, 244), (150, 40, 14)
    # Nove caudas em leque atrás da raposa; as pontas balançam de quadro em quadro.
    for i in (0, 8, 1, 7, 2, 6, 3, 5, 4):
        ang = math.radians(-68 + i * 17)
        comp = 40 * (1 - 0.45 * abs(math.sin(ang)))
        cauda(t, 12, 16, ang, comp, 0.78, -2.0, k * math.pi / 2 + i, contorno, dourado, branco, 1.9)
    # Cabeça branca com contorno escuro, para destacar das caudas.
    for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        t.mascara(RAPOSA_GRANDE, 4 + dx, 10 + dy, {"X": contorno, "W": contorno, "O": contorno, "N": contorno})
    raposa(t, 4, 10, branco, (200, 40, 24), (255, 150, 110))
    moldura(t, (96, 22, 12), (255, 214, 110))
    return t


def caudas_caudas(k: int) -> Tela:
    t = Tela(CW, CH)
    for i, y0 in enumerate((6, 16, 26)):
        cauda(t, -1, y0, math.radians((-8, 0, 8)[i]), 17, 1.0, -1.5, k * math.pi / 2 + i * 1.3,
              (150, 40, 14), (240, 122, 40), (255, 250, 240), 2.9)
    return t


def enfeite_caudas() -> Tela:
    """Máscara de raposa (kitsune men)."""
    t = Tela(14, 14)
    mascara = [
        "W............W",
        "WW..........WW",
        "WOW........WOW",
        "WOOWWWWWWWWOOW",
        "WWWWWWWWWWWWWW",
        "WRRWWWWWWWWRRW",
        "WWKKWWWWWWKKWW",
        "WWWWRWWWWRWWWW",
        ".WWWWWWWWWWWW.",
        ".WWWWRRRRWWWW.",
        "..WWWWWWWWWW..",
        "...WWWKKWWW...",
        "....WWWWWW....",
        ".....WWWW.....",
    ]
    t.mascara(mascara, 0, 0, {"W": (255, 248, 238), "O": (240, 120, 36), "R": (220, 40, 30), "K": (40, 20, 20)})
    return t


def pano_sakura(k: int) -> Tela:
    t = fundo((255, 222, 232), (238, 150, 186))
    moldura(t, (150, 54, 96), (255, 255, 255))
    galho, flor, miolo, clara = (92, 52, 46), (255, 128, 172), (255, 226, 120), (255, 236, 244)
    # Galho atravessando o pano.
    pontos = [(4, 27), (14, 22), (24, 19), (34, 13), (44, 9), (53, 7)]
    for (x0, y0), (x1, y1) in zip(pontos, pontos[1:]):
        t.linha(x0, y0, x1, y1, galho)
        t.linha(x0, y0 + 1, x1, y1 + 1, galho)
    t.linha(24, 19, 29, 25, galho)
    t.linha(34, 13, 38, 18, galho)

    def flor5(cx: int, cy: int) -> None:
        for dx, dy in ((0, -2), (2, -1), (1, 2), (-1, 2), (-2, -1)):
            t.disco(cx + dx, cy + dy, 1.3, flor)
        t.por(cx, cy, miolo)

    for cx, cy in ((14, 20), (26, 17), (29, 25), (37, 12), (38, 19), (46, 8), (8, 25)):
        flor5(cx, cy)
    # Pétalas caindo (descem e andam para a ponta solta a cada quadro).
    rnd = random.Random(7)
    for _ in range(16):
        x0, y0 = rnd.randrange(4, PW - 4), rnd.randrange(3, PH - 3)
        x = 4 + (x0 + k * 5) % (PW - 8)
        y = 3 + (y0 + k * 7) % (PH - 6)
        t.por(x, y, clara)
        t.por(x + 1, y, flor)
    raposa(t, 42, 18, (226, 108, 150), (255, 222, 232))
    return t


def enfeite_sakura() -> Tela:
    t = Tela(14, 14)
    for dx, dy in ((0, -3.4), (3.3, -1.1), (2.0, 2.8), (-2.0, 2.8), (-3.3, -1.1)):
        t.disco(6.5 + dx, 6.5 + dy, 2.6, (255, 150, 190))
        t.disco(6.5 + dx * 1.15, 6.5 + dy * 1.15, 1.0, (255, 214, 230))
    t.disco(6.5, 6.5, 1.6, (255, 226, 120))
    t.por(6, 6, (230, 120, 60))
    return t


def pano_lunar(k: int) -> Tela:
    t = fundo((16, 20, 58), (44, 30, 92))
    moldura(t, (8, 8, 26), (206, 214, 236))
    prata, luz = (232, 238, 255), (150, 170, 230)
    cx, cy = 30, 15
    halo = (11, 12, 13, 12)[k]
    for y in range(PH):
        for x in range(PW):
            d = ((x - cx) ** 2 + (y - cy) ** 2) ** 0.5
            if 9 < d < halo + 2:
                t.somar(x, y, luz, 0.28 * (1 - (d - 9) / (halo - 7)))
    t.disco(cx, cy, 9, prata)
    t.disco(cx + 5, cy - 3, 8.2, misturar((16, 20, 58), (44, 30, 92), 0.35))
    # Crateras leves na lua.
    for x, y in ((24, 12), (25, 19), (27, 22)):
        t.por(x, y, (196, 204, 232))
    rnd = random.Random(11)
    for i in range(18):
        x, y = rnd.randrange(5, PW - 3), rnd.randrange(4, PH - 4)
        if ((x - cx) ** 2 + (y - cy) ** 2) < 150:
            continue
        brilha = (i + k) % 4 == 0
        t.por(x, y, (255, 255, 255) if brilha else (150, 160, 210))
        if brilha:
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                t.por(x + dx, y + dy, (170, 180, 230), 0.7)
    raposa(t, 6, 19, (10, 12, 34), (120, 140, 220))
    return t


def enfeite_lunar() -> Tela:
    t = Tela(14, 14)
    t.disco(6.5, 6.5, 6.2, (236, 240, 255))
    t.disco(9.3, 4.6, 5.4, (0, 0, 0))
    for y in range(14):
        for x in range(14):
            r, g, b, a = t.img.getpixel((x, y))
            if (r, g, b) == (0, 0, 0):
                t.img.putpixel((x, y), (0, 0, 0, 0))
    t.por(3, 8, (196, 204, 232))
    t.por(5, 11, (196, 204, 232))
    return t


def chama(t: Tela, cx: float, base: float, alto: float, larg: float, fase: float, cores: list[tuple], semente: int) -> None:
    """Chama em gota (fogo-fátuo ou brasa): redonda embaixo, ponta que balança em cima."""
    f = ruido(semente)
    for j in range(int(base - alto) - 1, int(base) + 2):
        u = (base - j) / alto  # 0 embaixo, 1 na ponta
        if u < -0.2 or u > 1.05:
            continue
        meia = larg * (math.sqrt(max(0.0, 1 - ((u - 0.25) / 0.8) ** 2)) if u > 0.25 else math.sqrt(max(0.0, 1 - ((0.25 - u) / 0.45) ** 2)))
        meia *= 0.85 + 0.3 * f(j * 0.3, fase)
        centro = cx + math.sin(u * 2.4 + fase) * u * larg * 0.6
        for i in range(int(centro - meia) - 1, int(centro + meia) + 2):
            d = abs(i - centro) / max(0.6, meia)
            if d > 1:
                continue
            nivel = d * 0.6 + u * 0.55
            cor = cores[0] if nivel > 0.8 else cores[1] if nivel > 0.5 else cores[2]
            t.por(i, j, cor)


def pano_espirito(k: int) -> Tela:
    t = fundo((10, 36, 60), (5, 14, 32))
    rnd = random.Random(5)
    for i in range(22):
        x, y = rnd.randrange(4, PW - 3), rnd.randrange(4, PH - 4)
        y = 4 + (y - k * 2) % (PH - 8)
        t.por(x, y, (70, 150, 230), 0.6 if (i + k) % 3 else 1.0)
    cores = [(30, 96, 236), (110, 200, 255), (232, 250, 255)]
    chamas = ((9, 27, 11, 3.0), (20, 25, 17, 4.4), (33, 27, 19, 4.9), (46, 25, 15, 4.0), (52, 14, 7, 2.0), (27, 10, 6, 1.8))
    for n, (cx, base, alto, larg) in enumerate(chamas):
        for y in range(int(base - alto), int(base) + 3):
            for x in range(int(cx - larg * 2), int(cx + larg * 2) + 1):
                d = ((x - cx) ** 2 + ((y - base + alto * 0.35) * 0.7) ** 2) ** 0.5
                if d < larg * 2.2:
                    t.somar(x, y, (40, 110, 220), 0.12 * (1 - d / (larg * 2.2)))
        chama(t, cx, base, alto, larg, k * 1.57 + n * 1.1, cores, 40 + n)
    moldura(t, (2, 8, 18), (100, 206, 255))
    return t


def enfeite_espirito() -> Tela:
    t = Tela(14, 14)
    chama(t, 6.5, 12.5, 12, 4.2, 0.8, [(40, 110, 240), (120, 206, 255), (236, 250, 255)], 3)
    return t


def pano_brasa(k: int) -> Tela:
    t = fundo((34, 8, 8), (84, 18, 10))
    moldura(t, (16, 4, 2), (255, 156, 44))
    f = ruido(21)
    for x in range(3, PW - 1):
        h = 9 + 9 * f(x * 0.22, k * 0.9) + 4 * math.sin(x * 0.5 + k * 1.7)
        for j in range(int(h)):
            y = PH - 2 - j
            u = j / max(1, h)
            cor = misturar((255, 236, 140), (255, 140, 30), u * 1.4) if u < 0.7 else misturar((255, 140, 30), (190, 34, 18), (u - 0.7) / 0.3)
            t.por(x, y, cor)
    rnd = random.Random(9)
    for _ in range(14):
        x, y = rnd.randrange(4, PW - 3), rnd.randrange(3, PH - 10)
        y = 3 + (y - k * 4) % (PH - 12)
        t.por(x, y, (255, 200, 80))
    raposa(t, 22, 10, (28, 6, 4), (255, 190, 60))
    return t


def enfeite_brasa() -> Tela:
    t = Tela(14, 14)
    chama(t, 6.5, 12.5, 12, 4.6, 2.1, [(210, 40, 20), (255, 140, 30), (255, 236, 140)], 8)
    return t


def pano_aurora(k: int) -> Tela:
    t = fundo((6, 10, 32), (14, 30, 52))
    rnd = random.Random(3)
    for _ in range(14):
        t.por(rnd.randrange(4, PW - 3), rnd.randrange(4, PH - 10), (200, 210, 255))
    fase = k * math.pi / 2
    for x in range(PW):
        meio = 11 + 4 * math.sin(x * 0.17 + fase) + 1.5 * math.sin(x * 0.41 - fase)
        h = 0.36 + 0.2 * math.sin(x * 0.07 + fase * 0.5) + 0.08 * k
        cor = hsv(h, 0.75, 1.0)
        for y in range(int(meio - 9), int(meio + 4)):
            u = (meio + 4 - y) / 13
            t.somar(x, y, cor, 0.95 * math.sin(math.pi * min(1, u)) ** 1.5)
    # Morro escuro com a raposa olhando o céu.
    for x in range(PW):
        alto = 4 + 2.2 * math.sin(x * 0.12 + 1)
        for j in range(int(alto)):
            t.por(x, PH - 1 - j, (8, 14, 24))
    t.mascara(RAPOSA, 40, PH - 12, {"X": (8, 14, 24), "O": (140, 255, 222)})
    moldura(t, (4, 6, 16), (140, 255, 222))
    return t


def enfeite_aurora() -> Tela:
    t = Tela(14, 14)
    for y in range(14):
        for x in range(14):
            if abs(x - 6.5) + abs(y - 6.5) * 0.8 <= 6.2:
                cor = hsv(0.38 + (y / 13) * 0.42, 0.7, 1.0)
                t.por(x, y, misturar(cor, (255, 255, 255), 0.35 if x + y < 11 else 0))
    return t


def estrela4(t: Tela, cx: int, cy: int, raio: int, cor: tuple, miolo: tuple) -> None:
    for d in range(-raio, raio + 1):
        a = 1 - abs(d) / (raio + 1)
        t.por(cx + d, cy, cor, a + 0.2)
        t.por(cx, cy + d, cor, a + 0.2)
    for dx, dy in ((1, 1), (-1, 1), (1, -1), (-1, -1)):
        t.por(cx + dx, cy + dy, cor, 0.6)
    t.por(cx, cy, miolo)


def pano_estelar(k: int) -> Tela:
    t = fundo((30, 12, 62), (10, 6, 30))
    f = ruido(13)
    for y in range(PH):
        for x in range(PW):
            n = f(x * 0.09, y * 0.12)
            if n > 0.55:
                t.somar(x, y, (200, 90, 200), (n - 0.55) * 0.9)
    rnd = random.Random(17)
    for i in range(34):
        x, y = rnd.randrange(4, PW - 3), rnd.randrange(4, PH - 4)
        forte = (i * 7 + k * 3) % 5 == 0
        t.por(x, y, (255, 255, 255) if forte else (150, 140, 220))
        if forte:
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                t.por(x + dx, y + dy, (190, 180, 255), 0.6)
    # Constelação da raposa (orelhas, bochechas, focinho).
    pontos = [(7, 6), (10, 13), (15, 17), (20, 13), (23, 6), (19, 10), (11, 10)]
    for a, b in zip(pontos, pontos[1:] + pontos[:1]):
        t.linha(*a, *b, (130, 120, 210), 0.55)
    for x, y in pontos:
        t.por(x, y, (255, 246, 200))
    estrela4(t, 41, 15, (6, 8, 7, 8)[k], (255, 214, 90), (255, 255, 255))
    moldura(t, (8, 4, 20), (255, 214, 90))
    return t


def enfeite_estelar() -> Tela:
    t = Tela(14, 14)
    for d in range(-6, 7):
        larg = max(0, 2 - abs(d) // 2)
        for e in range(-larg, larg + 1):
            t.por(6.5 + d, 6.5 + e, (255, 210, 80))
            t.por(6.5 + e, 6.5 + d, (255, 210, 80))
    t.disco(6.5, 6.5, 1.6, (255, 250, 220))
    return t


def pano_sombra(k: int) -> Tela:
    t = fundo((22, 8, 32), (8, 4, 14))
    f = ruido(31)
    for y in range(PH):
        for x in range(PW):
            n = f((x - k * 7) * 0.11, y * 0.16) * 0.7 + f((x - k * 3) * 0.23, y * 0.3 + 5) * 0.3
            if n > 0.48:
                t.por(x, y, misturar((54, 20, 86), (118, 54, 176), (n - 0.48) * 2.2), min(1, (n - 0.48) * 3))
    brilho = (0.7, 0.85, 1.0, 0.85)[k]
    roxo = misturar((90, 30, 150), (226, 160, 255), brilho)
    # Cabeça de raposa só em contorno de fumaça (orelhas e queixo) com os olhos acesos.
    contorno = (126, 56, 190)
    for a, b in (((13, 12), (16, 3)), ((16, 3), (22, 9)), ((34, 9), (40, 3)), ((40, 3), (43, 12)),
                 ((13, 12), (15, 20)), ((43, 12), (41, 20)), ((15, 20), (28, 28)), ((41, 20), (28, 28))):
        t.linha(*a, *b, contorno, 0.75)
    olho = [
        "X.....",
        "XXXX..",
        ".XXWWX",
        "..XXX.",
    ]
    for (x0, padrao) in ((15, olho), (30, [linha[::-1] for linha in olho])):
        for y in range(9, 21):
            for x in range(x0 - 2, x0 + 14):
                d = ((x - x0 - 6) ** 2 + ((y - 15) * 1.6) ** 2) ** 0.5
                if d < 7:
                    t.somar(x, y, (150, 60, 230), 0.2 * brilho * (1 - d / 7))
        t.mascara(padrao, x0, 11, {"X": roxo, "W": (255, 244, 255)}, 2)
    t.por(28, 24, roxo)
    moldura(t, (4, 2, 8), (156, 64, 226))
    return t


def enfeite_sombra() -> Tela:
    t = Tela(14, 14)
    t.disco(6.5, 6.5, 6.2, (156, 70, 230))
    t.disco(6.5, 6.5, 4.9, (20, 8, 30))
    t.disco(8.2, 5.2, 4.6, (0, 0, 0))
    for y in range(14):
        for x in range(14):
            if t.img.getpixel((x, y))[:3] == (0, 0, 0):
                t.img.putpixel((x, y), (0, 0, 0, 0))
    t.ret(5, 6, 2, 2, (230, 170, 255))
    return t


CORES_DITADORA = {
    "O": (52, 36, 84), "H": (185, 164, 230), "D": (141, 116, 196), "S": (252, 228, 214), "P": (240, 150, 190),
    "V": (139, 92, 246), "W": (255, 255, 255), "K": (24, 24, 30), "M": (246, 160, 170), "X": (61, 61, 71),
    "C": (20, 20, 24), "Y": (124, 58, 237), "Z": (168, 85, 247),
}
OKAYU_ROSTO = [  # 17x22; a ponta das orelhas (linha 0) e o sininho são desenhados à parte, para animar
    ".................",
    ".OHHO.......OHHO.",
    ".OHPHO.....OHPHO.",
    "OHHPPHOOOOOHPPHHO",
    "OHHHHHHHHHHHHHHHO",
    "OHHHHHHHDHHHHHHHO",
    "OHHHHSHHHHHSHHHHO",
    "OHHHSSSHHHSSSHHHO",
    "OHHSSSSSSSSSSSHHO",
    "OHHSOOOSSSOOOSHHO",
    "OHHSVVVSSSVVVSHHO",
    "OHHSVWVSSSVWVSHHO",
    "OHHSVVVSSSVVVSHHO",
    "OHHSMMSSSSSMMSHHO",
    "OHHSSSSSOSSSSSHHO",
    "OHHHHSSSSSSSHHHHO",
    "OHHHHKKKKKKKHHHHO",
    "OHHXXXXXXXXXXXHHO",
    "OHHXXCXXXXXCXXHHO",
    "OHHXXCXXXXXCXXHHO",
    "OHHYYYYYYYYYYYHHO",
    "OOOZZZZZZZZZZZOOO",
]
assert all(len(linha) == 17 for linha in OKAYU_ROSTO)
ONIGIRI = [
    "....O....",
    "...OWO...",
    "..OWWWO..",
    ".OWWWWWO.",
    "OWWWWWWLO",
    "OWWWWWWLO",
    "OWKKKKKLO",
    "OWKKKKKLO",
    ".OOOOOOO.",
]
PATA = [".X.X.", "X.X.X", ".XXX.", "XXXXX", ".XXX."]


def pano_ditadora(k: int) -> Tela:
    # Fundo: degradê roxo-escuro para lilás; no meio o "quadro" amarelo com pegadas, como nas ilustrações dela.
    t = fundo((52, 24, 98), (160, 124, 224))
    amarelo, amarelo_escuro, borda = (246, 206, 70), (226, 168, 40), (176, 120, 20)
    t.ret(9, 4, 38, 24, amarelo)
    for y in range(4, 28, 4):
        t.ret(9, y, 38, 1, misturar(amarelo, (255, 232, 130), 0.5))
    for x in range(9, 47):
        t.por(x, 4, borda)
        t.por(x, 27, borda)
    for y in range(4, 28):
        t.por(9, y, borda)
        t.por(46, y, borda)
    for x0, y0 in ((12, 7), (13, 19), (38, 7)):
        t.mascara(PATA, x0, y0, {"X": amarelo_escuro})
    # Patinhas lilás no degradê, que pulam de lugar a cada quadro.
    claro = (214, 190, 250)
    for x0, y0, f in ((3, 6, 0), (50, 8, 1), (3, 19, 2), (50, 21, 3)):
        if (f + k) % 4 != 3:
            t.mascara(PATA, x0, y0, {"X": claro})
    # Rosto da Okayu: orelhas mexendo, sininho balançando.
    x0, y0 = 19, 4
    t.mascara([linha.replace("G", "X") for linha in OKAYU_ROSTO], x0, y0, CORES_DITADORA)
    for j, linha in enumerate(OKAYU_ROSTO):  # sombra do cabelo nas bordas
        for i, ch in enumerate(linha):
            if ch == "H" and (i in (1, 15) or (j == 4 and i % 3 == 0) or (j > 8 and i in (2, 14))):
                t.por(x0 + i, y0 + j, CORES_DITADORA["D"])
    esquerda = (1, 2) if k == 1 else (2, 3)
    direita = (14, 15) if k == 3 else (13, 14)
    for i in esquerda + direita:
        t.por(x0 + i, y0, CORES_DITADORA["O"])
    dx = (0, 1, 0, -1)[k]
    for i, cor in ((7, "G"), (8, "W"), (9, "G")):
        t.por(x0 + i + dx, y0 + 17, (244, 196, 48) if cor == "G" else (255, 244, 190))
    t.por(x0 + 8 + dx, y0 + 18, (190, 140, 20))
    t.por(x0 + 8, y0 + 16, (244, 196, 48))
    # Onigiri e brilhinhos.
    t.mascara(ONIGIRI, 37, 17, {"O": CORES_DITADORA["O"], "W": (255, 255, 255), "K": (24, 24, 30), "L": (206, 206, 224)})
    for (x, y, f) in ((6, 4, 0), (52, 14, 2), (6, 27, 1), (47, 3, 3)):
        if (f + k) % 4 == 0:
            t.por(x, y, (255, 255, 255))
            for ddx, ddy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                t.por(x + ddx, y + ddy, (230, 214, 255), 0.7)
    moldura(t, (30, 14, 54), (244, 196, 48))
    return t


def enfeite_ditadora() -> Tela:
    """Cabecinha de gata lilás com coleira e sininho."""
    t = Tela(14, 14)
    padrao = [
        ".OO........OO.",
        "OHHO......OHHO",
        "OHPHOOOOOOHPHO",
        "OHHPHHHHHHPHHO",
        "OHHHHHHHHHHHHO",
        "OHHHHHHHHHHHHO",
        "OHHVVHHHHVVHHO",
        "OHHVWHHHHWVHHO",
        "OHHHHHHHHHHHHO",
        "OHHHHHHHHHHHHO",
        ".OHHHHHHHHHHO.",
        "..OKKKKKKKKO..",
        "....OKGGKO....",
        ".....OGGO.....",
    ]
    cores = {"O": (52, 36, 84), "H": (185, 164, 230), "P": (240, 150, 190), "V": (139, 92, 246),
             "W": (255, 255, 255), "K": (24, 24, 30), "G": (244, 196, 48)}
    t.mascara(padrao, 0, 0, cores)
    return t


def pano_amanhecer(k: int) -> Tela:
    t = fundo((255, 226, 170), (240, 120, 120))
    moldura(t, (140, 50, 70), (255, 244, 214))
    cx, cy = 28, 40
    # Raios do sol que giram um pouquinho a cada quadro.
    for i in range(9):
        a = math.pi * (1.05 + 0.9 * i / 8) + k * 0.03
        t.linha(cx, cy, cx + math.cos(a) * 50, cy + math.sin(a) * 50, (255, 240, 190), 0.35)
    t.disco(cx, cy, 14 + (0, 1, 1, 0)[k], (255, 214, 110))
    t.disco(cx, cy, 10, (255, 236, 160))
    # Nuvens que andam para a ponta solta.
    for x0, y0 in ((6, 10), (36, 7), (44, 24)):
        x = 4 + (x0 + k * 3) % (PW - 14)
        for dx, dy, r in ((0, 0, 2.4), (3, -1, 3), (6, 0, 2.4)):
            t.disco(x + dx, y0 + dy, r, (255, 246, 236), 0.9)
    t.ret(3, PH - 7, PW - 6, 4, (150, 60, 90))
    raposa(t, 42, 16, (150, 52, 80), (255, 232, 200))
    return t


def enfeite_amanhecer() -> Tela:
    t = Tela(14, 14)
    for i in range(8):
        a = i * math.pi / 4
        t.linha(6.5 + math.cos(a) * 4, 6.5 + math.sin(a) * 4, 6.5 + math.cos(a) * 6.3, 6.5 + math.sin(a) * 6.3, (255, 190, 90))
    t.disco(6.5, 6.5, 3.6, (255, 214, 110))
    t.disco(6.5, 6.5, 2.2, (255, 244, 190))
    return t


def pano_mare(k: int) -> Tela:
    t = fundo((120, 220, 240), (16, 70, 150))
    moldura(t, (6, 36, 90), (210, 246, 255))
    # Três faixas de onda que correm um quarto de ciclo por quadro.
    for n, (base, cor) in enumerate(((16, (70, 170, 230)), (28, (40, 120, 200)), (42, (20, 80, 170)))):
        for x in range(2, PW - 2):
            y = base + math.sin((x + k * 14 * (1 if n % 2 == 0 else -1)) * math.pi / 28 * 2) * 3
            t.ret(x, int(round(y)), 1, PH - int(round(y)) - 2, cor)
            t.por(x, y, (230, 250, 255))
    rnd = random.Random(23)
    for _ in range(10):
        x, y = rnd.randrange(6, PW - 6), rnd.randrange(8, PH - 8)
        t.por((x + k * 6) % (PW - 8) + 4, y, (255, 255, 255), 0.8)
    raposa(t, 8, 14, (230, 248, 255), (16, 70, 150))
    return t


def enfeite_mare() -> Tela:
    t = Tela(14, 14)
    for x in range(14):
        y = 6 + math.sin(x * 0.9) * 2.4
        t.ret(x, int(round(y)), 1, 14 - int(round(y)), (40, 130, 210))
        t.por(x, y, (230, 250, 255))
    t.disco(10.5, 3, 1.4, (255, 255, 255), 0.9)
    return t


def pano_nevasca(k: int) -> Tela:
    t = fundo((226, 244, 255), (130, 176, 226))
    moldura(t, (60, 100, 160), (255, 255, 255))
    rnd = random.Random(31)
    # Flocos que descem e andam de lado a cada quadro.
    for i in range(26):
        x0, y0 = rnd.randrange(3, PW - 3), rnd.randrange(3, PH - 3)
        x = 3 + (x0 + k * 2 + (i % 3)) % (PW - 6)
        y = 3 + (y0 + k * 5 + i) % (PH - 6)
        grande = i % 6 == 0
        t.por(x, y, (255, 255, 255))
        if grande:
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                t.por(x + dx, y + dy, (240, 250, 255), 0.8)
    t.ret(2, PH - 6, PW - 4, 3, (255, 255, 255), )
    raposa(t, 42, 14, (255, 255, 255), (60, 100, 160), (170, 210, 245))
    return t


def enfeite_nevasca() -> Tela:
    t = Tela(14, 14)
    for i in range(6):
        a = i * math.pi / 3
        t.linha(6.5, 6.5, 6.5 + math.cos(a) * 6.2, 6.5 + math.sin(a) * 6.2, (225, 245, 255))
        t.por(6.5 + math.cos(a) * 3.6, 6.5 + math.sin(a) * 3.6, (255, 255, 255))
    t.disco(6.5, 6.5, 1.4, (255, 255, 255))
    return t


def estrela4(t: Tela, cx: int, cy: int, r: int, cor: tuple, centro: tuple) -> None:
    """Estrela de quatro pontas (o ✦ do Booster): cruz que afina nas pontas, com o miolo claro."""
    for i in range(1, r + 1):
        a = 1.0 if i <= r - 1 else 0.7
        for dx, dy in ((i, 0), (-i, 0), (0, i), (0, -i)):
            t.por(cx + dx, cy + dy, cor, a)
    for dx, dy in ((1, 1), (-1, 1), (1, -1), (-1, -1)):
        t.por(cx + dx, cy + dy, cor)
    if r >= 4:
        for dx, dy in ((2, 2), (-2, 2), (2, -2), (-2, -2)):
            t.por(cx + dx, cy + dy, cor, 0.55)
    t.por(cx, cy, centro)


def losango(t: Tela, cx: int, cy: int, rx: int, ry: int, cor: tuple, alfa: float = 1.0) -> None:
    for y in range(-ry, ry + 1):
        meia = round(rx * (1 - abs(y) / (ry + 0.5)))
        for x in range(-meia, meia + 1):
            t.por(cx + x, cy + y, cor, alfa)


def enfeite_booster() -> Tela:
    t = Tela(14, 14)
    losango(t, 6, 6, 5, 6, (60, 14, 84))
    losango(t, 6, 6, 4, 5, (222, 76, 176))
    for y in range(-5, 1):
        meia = round(4 * (1 - abs(y) / 5.5))
        for x in range(-meia, 1):
            t.por(6 + x, 6 + y, (255, 150, 214))
    t.por(6, 6, (255, 236, 248))
    t.por(4, 4, (255, 255, 255), 0.9)
    return t


# ---------------------------------------------------------------- MikuDayo (bandeira exclusiva do Booster)
# Miku em pixel art (21x18), refeita a partir da referência: metade esquerda de cada linha, a direita é o espelho.
MIKU_METADE = [
    "....KKKKKKK",
    "..KKTKRKTTT",
    "..KTKRKTTTT",
    ".KTKRKTTTTT",
    ".KTKKTTTDTT",
    ".KTTKTTDTTB",
    "KBBTBTTDTSS",
    "KBBBDBDSSSD",
    "KBBBKBBKSSB",
    "KBBBKBBKSSS",
    "KBBBRKBKSSS",
    "KBBBKKBPSSS",
    "KBBBK.KKKGK",
    "KBBBK...KKD",
    ".KBBK..KKGT",
    ".KBBK.KSDGT",
    "..KTK.KKKTK",
    "...KK..KKKK",
]
MIKU_CORES = {
    "K": (24, 22, 28), "T": (125, 210, 210), "B": (82, 190, 236), "D": (70, 140, 208), "S": (252, 232, 216),
    "R": (236, 60, 52), "P": (248, 176, 190), "G": (172, 178, 184),
}
MIKU = [m + m[-2::-1] for m in MIKU_METADE]

# Fonte 3x5 (só as letras usadas nos nomes).
FONTE = {
    "M": ["X.X", "XXX", "XXX", "X.X", "X.X"], "I": ["XXX", ".X.", ".X.", ".X.", "XXX"], "K": ["X.X", "X.X", "XX.", "X.X", "X.X"],
    "U": ["X.X", "X.X", "X.X", "X.X", "XXX"], "D": ["XX.", "X.X", "X.X", "X.X", "XX."], "A": [".X.", "X.X", "XXX", "X.X", "X.X"],
    "Y": ["X.X", "X.X", ".X.", ".X.", ".X."], "O": ["XXX", "X.X", "X.X", "X.X", "XXX"], "W": ["X.X", "X.X", "XXX", "XXX", "X.X"],
    "E": ["XXX", "X..", "XX.", "X..", "XXX"], "N": ["XX.", "X.X", "X.X", "X.X", "X.X"], "L": ["X..", "X..", "X..", "X..", "XXX"],
    "X": ["X.X", "X.X", ".X.", "X.X", "X.X"], " ": ["...", "...", "...", "...", "..."],
    "T": ["XXX", ".X.", ".X.", ".X.", ".X."], "R": ["XX.", "X.X", "XX.", "X.X", "X.X"], "S": ["XXX", "X..", "XXX", "..X", "XXX"],
    "V": ["X.X", "X.X", "X.X", "X.X", ".X."],
}


def escrever_pixel(t: Tela, x: int, y: int, texto: str, cor: tuple, sombra: tuple | None = None) -> int:
    """Escreve com a fonte 3x5 (1 px entre letras) e devolve o x do fim."""
    for ch in texto:
        for j, linha in enumerate(FONTE[ch]):
            for i, c in enumerate(linha):
                if c == "X":
                    if sombra:
                        t.por(x + i + 1, y + j + 1, sombra)
                    t.por(x + i, y + j, cor)
        x += 4
    return x - 1


def miku(t: Tela, x0: int, y0: int) -> None:
    for j, linha in enumerate(MIKU):
        for i, c in enumerate(linha):
            if c in MIKU_CORES:
                t.por(x0 + i, y0 + j, MIKU_CORES[c])


def enfeite_mikudayo() -> Tela:
    """Topo do mastro: a Miku (cabeça) em miniatura."""
    t = Tela(14, 14)
    ta = Tela(21, 18)
    miku(ta, 0, 0)
    t.img.alpha_composite(ta.img.crop((0, 0, 21, 15)).resize((14, 10), Image.BOX), (0, 2))
    return t


def sem_caudas(_k: int) -> Tela:
    return Tela(CW, CH)


ARTE = Path(__file__).resolve().parent / "arte"


def quadro_pronto(nome: str, k: int) -> Tela:
    """Um quadro do pano (56x32) desenhado à mão e reduzido da arte de referência (tools/arte/<nome>_<quadro>.png)."""
    t = Tela(PW, PH)
    t.img = Image.open(ARTE / f"{nome}_{k}.png").convert("RGBA")
    return t


def pano_booster(k: int) -> Tela:
    """Cristal de coroa com anel orbital e estrelas sobre um pano violeta."""
    return quadro_pronto("booster", k)


def pano_mikudayo(k: int) -> Tela:
    """A Miku em pixel art sobre um pano azul com notas musicais; o nome de quem sugeriu (Wendlx) vai no canto."""
    t = quadro_pronto("miku", k)
    escrever_pixel(t, 30, 20, "WENDLX", (255, 255, 255), (16, 70, 130))
    return t


# ---------------------------------------------------------------- Bocchi (bandeira exclusiva do Booster, sugestão do TrsKev)
COR_B = {
    "K": (78, 34, 76), "H": (252, 176, 208), "D": (226, 120, 170), "L": (255, 212, 230), "S": (255, 236, 224), "s": (244, 200, 188),
    "E": (128, 204, 250), "e": (190, 236, 255), "P": (255, 170, 180), "B": (70, 150, 236), "b": (150, 210, 255), "Y": (255, 208, 50),
    "J": (238, 116, 156), "j": (194, 82, 118), "W": (255, 255, 255),
}


def _elipse(t: Tela, cx: float, cy: float, rx: float, ry: float, cor: tuple) -> None:
    for j in range(int(cy - ry - 1), int(cy + ry + 2)):
        for i in range(int(cx - rx - 1), int(cx + rx + 2)):
            if ((i - cx) / rx) ** 2 + ((j - cy) / ry) ** 2 <= 1:
                t.por(i, j, cor)


def bocchi_sprite() -> Tela:
    """Hitori Gotoh em busto chibi (26x25): cabelo rosa com franja e as duas mechas entre os olhos, olhos azuis, presilhas azul e amarela
    do lado esquerdo, ahoge e jaqueta esportiva rosa de zíper branco. Contorno escuro de 1 px calculado no fim."""
    c = COR_B
    t = Tela(24, 23)
    _elipse(t, 12, 10.5, 10.5, 9.5, c["H"])                                  # massa do cabelo
    t.ret(2, 12, 4, 10, c["H"]); t.ret(18, 12, 4, 10, c["H"])                # mechas compridas dos lados
    t.ret(3, 13, 1, 9, c["D"]); t.ret(20, 13, 1, 9, c["D"])
    _elipse(t, 12, 12.5, 7.2, 6.2, c["S"])                                   # rosto
    for y in range(3, 9):                                                    # franja
        for x in range(4, 20):
            if ((x - 12) / 10.4) ** 2 + ((y - 10.5) / 9.4) ** 2 <= 1:
                t.por(x, y, c["H"])
    t.ret(5, 9, 4, 2, c["H"]); t.ret(15, 9, 4, 2, c["H"])                    # laterais da franja
    t.ret(11, 9, 1, 5, c["H"]); t.ret(12, 9, 1, 4, c["H"])                   # as duas mechas entre os olhos
    t.ret(6, 5, 5, 1, c["L"]); t.ret(13, 4, 4, 1, c["L"])                    # brilho do cabelo
    t.ret(6, 11, 5, 1, c["K"]); t.ret(13, 11, 5, 1, c["K"])                  # cílios
    t.ret(7, 12, 3, 3, c["E"]); t.ret(14, 12, 3, 3, c["E"])                  # olhos
    t.ret(6, 15, 2, 1, c["P"]); t.ret(16, 15, 2, 1, c["P"])                  # bochechas
    t.ret(11, 16, 2, 1, (200, 100, 120))                                     # boquinha
    t.ret(2, 5, 3, 3, c["B"]); t.por(2, 5, c["b"]); t.por(3, 5, c["b"])      # presilha azul
    t.ret(2, 8, 3, 2, c["Y"]); t.por(2, 8, (255, 240, 150))                  # presilha amarela
    for x, y in ((9, 3), (8, 2), (7, 1), (8, 0), (9, 0), (10, 1)):           # ahoge
        t.por(x, y, c["H"])
    t.ret(5, 18, 14, 5, c["J"])                                              # jaqueta (sem listras horizontais)
    t.ret(11, 18, 2, 5, c["W"])                                              # zíper
    t.ret(7, 18, 1, 3, c["W"]); t.ret(16, 18, 1, 3, c["W"])                  # listras
    # contorno
    base = t.img.copy()
    saida = Tela(26, 25)
    saida.img.alpha_composite(base, (1, 1))
    for y in range(25):
        for x in range(26):
            if base.getpixel((x - 1, y - 1))[3] if 0 <= x - 1 < 24 and 0 <= y - 1 < 23 else 0:
                continue
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = x - 1 + dx, y - 1 + dy
                if 0 <= nx < 24 and 0 <= ny < 23 and base.getpixel((nx, ny))[3]:
                    saida.por(x, y, c["K"])
                    break
    return saida


def enfeite_bocchi() -> Tela:
    """Topo do mastro: a Bocchi (cabeça) em miniatura."""
    t = Tela(14, 14)
    sp = bocchi_sprite()
    t.img.alpha_composite(sp.img.crop((0, 0, 26, 21)).resize((14, 11), Image.BOX), (0, 2))
    return t


GUITARRA = [  # elétrica de corpo sólido: cabeça com cravelhas, braço longo com trastes, dois chifres, escudo branco e captadores
    "..HHHH..",
    "..HGGH..",
    "...NN...",
    "...ND...",
    "...NN...",
    "...ND...",
    "...NN...",
    "...ND...",
    "...NN...",
    "OO.NN.O.",
    "OOONNOOO",
    "OOWWWWOO",
    "OOWDDWOO",
    ".OWWWWO.",
    ".OWDDWOO",
    "OOWWWWOO",
    "OOOOOOOO",
    ".OOOOOO.",
    "..oooo..",
]
COR_G = {"G": (255, 214, 120), "H": (150, 72, 120), "N": (255, 226, 236), "O": (255, 146, 196), "o": (228, 100, 156), "W": (255, 248, 252), "D": (150, 64, 112)}


def guitarra(angulo: float) -> Image.Image:
    """Guitarra elétrica em pixel art (corpo laranja, escudo branco, braço marrom), girada `angulo` graus e com contorno escuro."""
    g = Tela(8, len(GUITARRA))
    g.mascara(GUITARRA, 0, 0, COR_G)
    img = g.img.rotate(angulo, expand=True, resample=Image.NEAREST)
    saida = Tela(img.width + 2, img.height + 2)
    saida.img.alpha_composite(img, (1, 1))
    for y in range(saida.a):
        for x in range(saida.l):
            if 1 <= x <= img.width and 1 <= y <= img.height and img.getpixel((x - 1, y - 1))[3]:
                continue
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = x - 1 + dx, y - 1 + dy
                if 0 <= nx < img.width and 0 <= ny < img.height and img.getpixel((nx, ny))[3]:
                    saida.por(x, y, (78, 34, 76))
                    break
    return saida.img


def pano_bocchi(k: int) -> Tela:
    """Pano rosa com a Bocchi, guitarras que balançam e brilhos que piscam; o nome de quem sugeriu (TrsKev) vai no canto."""
    t = Tela(PW, PH)
    for y in range(PH):
        f = y / (PH - 1)
        cor = misturar((255, 200, 224), (236, 118, 170), f)
        t.ret(0, y, PW, 1, cor)
    t.ret(0, 0, PW, 1, (150, 44, 104)); t.ret(0, PH - 1, PW, 1, (150, 44, 104))
    t.ret(0, 0, 1, PH, (150, 44, 104)); t.ret(PW - 1, 0, 1, PH, (150, 44, 104))
    t.ret(1, 1, PW - 2, 1, (255, 232, 244)); t.ret(1, 1, 1, PH - 2, (255, 232, 244))
    t.ret(1, PH - 2, PW - 2, 1, (200, 80, 138)); t.ret(PW - 2, 1, 1, PH - 2, (200, 80, 138))
    for i in range(34):  # curva suave (palco): sobe da esquerda para a direita
        x = 22 + i
        y = 27 - 0.011 * i * i - 0.2 * i
        t.por(x, y, (255, 255, 255), 0.5)
        t.por(x, y + 1, (255, 255, 255), 0.22)
    sp = bocchi_sprite()
    t.img.alpha_composite(sp.img, (3, 4 + (1 if k in (1, 2) else 0)))
    # guitarras elétricas (a Yamaha da Bocchi) que balançam de leve a cada quadro
    dy = (0, -1, 0, 1)[k % 4]
    g = guitarra(-40)  # uma guitarra elétrica na diagonal (braço para cima e para a direita), dentro da moldura (borda em x = 54)
    t.img.alpha_composite(g, (min(32, PW - 3 - g.width), 3 + dy))
    # brilhos: a cruz cresce e encolhe em quadros alternados
    for n, (sx, sy) in enumerate(((30, 5), (50, 6), (52, 19), (29, 17))):
        r = 2 if (k + n) % 2 == 0 else 1
        t.por(sx, sy, (255, 255, 255))
        for d in range(1, r + 1):
            for ox, oy in ((d, 0), (-d, 0), (0, d), (0, -d)):
                t.por(sx + ox, sy + oy, (255, 255, 255), 0.8 if d == 1 else 0.5)
    escrever_pixel(t, 30, 24, "TRSKEV", (255, 255, 255), (150, 40, 100))
    return t


# ---------------------------------------------------------------- Cavaleiros KNT (bandeira exclusiva do Booster, sugestão do [KNT] Harry)
FONTE.update({"G": ["XXX", "X..", "X.X", "X.X", "XXX"], "H": ["X.X", "X.X", "XXX", "X.X", "X.X"]})
COR_K = {"R": (176, 32, 40), "r": (116, 18, 28), "l": (214, 70, 74), "G": (232, 184, 64), "g": (170, 120, 30), "B": (246, 214, 110), "W": (252, 244, 226)}
LEAO = [  # cabeça de leão de frente (juba, olhos e focinho), 6x6
    ".GGGG.",
    "GGGGGG",
    "GeGGeG",
    "GGGGGG",
    ".GnnG.",
    "..GG..",
]
COROA = [".G.G.G", ".GGGGG"]


def sol(t: Tela, cx: int, cy: int, ouro, brilho, sombra, raio: int = 3) -> None:
    """Sol em pixels: disco de ouro com o brilho no canto, 4 raios longos (cima, baixo e lados) e 4 curtos nas diagonais."""
    for dy in range(-raio, raio + 1):
        for dx in range(-raio, raio + 1):
            if dx * dx + dy * dy <= raio * raio + 1:
                t.por(cx + dx, cy + dy, brilho if (dx + dy) <= -raio else (sombra if (dx + dy) >= raio else ouro))
    for k in range(raio + 1, raio + 4):  # raios retos, colados no disco
        for ddx, ddy in ((k, 0), (-k, 0), (0, k), (0, -k)):
            t.por(cx + ddx, cy + ddy, ouro)
    for k in range(raio, raio + 2):  # raios curtos nas diagonais
        for sx in (-1, 1):
            for sy in (-1, 1):
                t.por(cx + sx * k, cy + sy * k, ouro)


def pano_knt_base() -> Tela:
    """Pano creme com friso de ouro, o escudo vermelho com o sol dourado e dois leões, e KNT / KNIGHTS ao lado."""
    t = Tela(PW, PH)
    r = ruido(7)
    for y in range(PH):
        for x in range(PW):
            base = misturar((252, 242, 218), (232, 216, 180), y / (PH - 1))
            fio = (r(x * 0.9, y * 0.9) - 0.5) * 16
            t.por(x, y, tuple(max(0, min(255, round(c + fio))) for c in base))
    # friso: contorno escuro, faixa de ouro e linha fina por dentro
    for x in range(PW):
        for y in (0, PH - 1):
            t.por(x, y, (96, 70, 28))
        for y in (1, 2, PH - 3, PH - 2):
            t.por(x, y, COR_K["G"] if y in (1, PH - 2) else COR_K["g"])
    for y in range(PH):
        for x in (0, PW - 1):
            t.por(x, y, (96, 70, 28))
        for x in (1, 2, PW - 3, PW - 2):
            t.por(x, y, COR_K["G"] if x in (1, PW - 2) else COR_K["g"])
    # escudo (brasão de ponta): cima reto, lados retos e a ponta embaixo
    x0, x1, y0, y1 = 5, 23, 5, 28
    for y in range(y0, y1 + 1):
        if y <= 21:
            a, b = x0, x1
        else:
            enc = (y - 21) * 1.35
            a, b = x0 + enc, x1 - enc
        for x in range(round(a), round(b) + 1):
            borda = x in (round(a), round(b)) or y in (y0, y1)
            t.por(x, y, COR_K["r"] if borda else (COR_K["R"] if (x + y) % 5 else COR_K["l"]))
    for x in range(x0, x1 + 1):
        t.por(x, y0 - 1, COR_K["g"])
        t.por(x, y0 - 2, COR_K["G"])
    # sol dourado no alto do escudo (o [KNT] Harry pediu o sol no lugar da cruz): disco com brilho, 4 raios retos e 4 diagonais; um leão em cada lado de baixo
    cx = (x0 + x1) // 2
    sol(t, cx, y0 + 6, COR_K["G"], COR_K["B"], COR_K["g"])
    t.mascara(LEAO, x0 + 2, y0 + 12, {"G": COR_K["B"], "e": COR_K["r"], "n": COR_K["g"]})
    t.mascara(LEAO, x1 - 7, y0 + 12, {"G": COR_K["B"], "e": COR_K["r"], "n": COR_K["g"]})
    # letras: KNT grande (2x) e KNIGHTS pequeno
    for dx, dy, cor in ((1, 1, COR_K["B"]), (0, 0, COR_K["r"])):
        xx = 28 + dx
        for ch in "KNT":
            for j, linha in enumerate(FONTE[ch]):
                for i, c in enumerate(linha):
                    if c == "X":
                        t.ret(xx + i * 2, 8 + dy + j * 2, 2, 2, cor)
            xx += 8
    escrever_pixel(t, 25, 22, "KNIGHTS", (110, 70, 24))
    for x in range(25, 52):
        t.por(x, 20, COR_K["g"], 0.9)
    return t


def pano_knt(k: int) -> Tela:
    """Os 4 quadros: o pano ondula de leve a partir do mastro (ondas mais fortes na ponta solta) e a luz passa pelas dobras."""
    base = pano_knt_base().img
    t = Tela(PW, PH)
    for x in range(PW):
        amp = 1.05 * (x / (PW - 1)) ** 1.2
        dy = round(amp * math.sin(x * 0.2 + k * math.pi / 2))
        luz = 1.0 + 0.06 * math.sin(x * 0.2 + k * math.pi / 2 + 0.9)
        for y in range(PH):
            sy = min(PH - 1, max(0, y - dy))
            r, g, b, a = base.getpixel((x, sy))
            t.img.putpixel((x, y), (min(255, round(r * luz)), min(255, round(g * luz)), min(255, round(b * luz)), a))
    return t


def enfeite_knt() -> Tela:
    """Topo do mastro: um sol dourado."""
    t = Tela(14, 14)
    sol(t, 7, 6, COR_K["G"], COR_K["B"], COR_K["g"], raio=2)
    t.ret(6, 12, 2, 2, COR_K["g"])
    return t


# id, nome, pano(quadro), caudas(quadro), enfeite, (mastro, mastro escuro, anel, anel escuro), (orelha, ponta, dentro), orbe
ESTILOS = [
    ("caudas", "Nove Caudas", pano_caudas, caudas_caudas, enfeite_caudas,
     ((196, 40, 30), (146, 24, 18), (255, 204, 80), (190, 130, 30)), ((240, 120, 36), (60, 24, 18), (255, 240, 220)), ((255, 220, 120), (255, 150, 40))),
    ("sakura", "Sakura", pano_sakura, sem_caudas, enfeite_sakura,
     ((236, 214, 204), (190, 160, 150), (255, 150, 190), (210, 100, 140)), ((255, 170, 200), (150, 54, 96), (255, 236, 244)), ((255, 220, 236), (255, 150, 190))),
    ("lunar", "Lunar", pano_lunar, sem_caudas, enfeite_lunar,
     ((60, 64, 94), (38, 40, 62), (214, 222, 242), (140, 150, 180)), ((206, 214, 236), (40, 44, 80), (240, 244, 255)), ((240, 244, 255), (170, 186, 236))),
    ("espirito", "Espírito", pano_espirito, sem_caudas, enfeite_espirito,
     ((36, 40, 62), (24, 26, 42), (110, 210, 255), (40, 120, 200)), ((120, 200, 255), (20, 50, 100), (220, 244, 255)), ((236, 250, 255), (90, 180, 255))),
    ("brasa", "Brasa", pano_brasa, sem_caudas, enfeite_brasa,
     ((54, 30, 26), (34, 20, 16), (255, 150, 40), (190, 80, 20)), ((220, 70, 30), (40, 10, 6), (255, 190, 90)), ((255, 236, 140), (255, 120, 30))),
    ("aurora", "Aurora", pano_aurora, sem_caudas, enfeite_aurora,
     ((40, 60, 82), (28, 40, 58), (140, 255, 220), (60, 170, 160)), ((120, 230, 200), (20, 50, 70), (220, 255, 246)), ((200, 255, 236), (120, 140, 255))),
    ("estelar", "Estelar", pano_estelar, sem_caudas, enfeite_estelar,
     ((42, 30, 72), (26, 20, 48), (255, 214, 90), (180, 130, 40)), ((255, 214, 90), (60, 40, 90), (255, 246, 210)), ((255, 252, 230), (255, 200, 70))),
    ("sombra", "Sombra", pano_sombra, sem_caudas, enfeite_sombra,
     ((32, 20, 42), (18, 12, 26), (156, 64, 226), (90, 30, 140)), ((90, 40, 130), (14, 6, 20), (200, 140, 255)), ((230, 180, 255), (140, 60, 220))),
    ("ditadora", "Ditadora", pano_ditadora, sem_caudas, enfeite_ditadora,
     ((43, 43, 51), (26, 26, 32), (244, 196, 48), (168, 126, 24)), ((185, 164, 230), (60, 40, 110), (255, 170, 200)), ((255, 236, 140), (168, 85, 247))),
    ("amanhecer", "Amanhecer", pano_amanhecer, sem_caudas, enfeite_amanhecer,
     ((120, 50, 70), (80, 30, 50), (255, 200, 110), (200, 120, 60)), ((255, 170, 110), (140, 50, 70), (255, 240, 210)), ((255, 236, 170), (255, 170, 80))),
    ("mare", "Maré", pano_mare, sem_caudas, enfeite_mare,
     ((20, 60, 120), (10, 36, 80), (160, 230, 255), (60, 140, 200)), ((120, 210, 240), (10, 50, 110), (230, 250, 255)), ((230, 250, 255), (70, 170, 230))),
    ("nevasca", "Nevasca", pano_nevasca, sem_caudas, enfeite_nevasca,
     ((190, 210, 235), (140, 165, 200), (255, 255, 255), (170, 200, 235)), ((245, 250, 255), (120, 160, 210), (190, 225, 250)), ((255, 255, 255), (170, 215, 250))),
    ("booster", "Booster", pano_booster, sem_caudas, enfeite_booster,
     ((96, 40, 140), (62, 22, 96), (255, 140, 205), (190, 80, 150)), ((255, 160, 214), (96, 34, 128), (255, 238, 250)), ((255, 244, 251), (255, 130, 200))),
    ("mikudayo", "MikuDayo", pano_mikudayo, sem_caudas, enfeite_mikudayo,
     ((38, 176, 190), (20, 110, 130), (255, 255, 255), (150, 225, 235)), ((125, 210, 210), (24, 22, 28), (252, 232, 216)), ((255, 255, 255), (82, 190, 236))),
    ("bocchi", "Bocchi", pano_bocchi, sem_caudas, enfeite_bocchi,
     ((236, 120, 170), (176, 66, 118), (255, 255, 255), (255, 190, 218)), ((250, 164, 200), (120, 40, 80), (255, 236, 244)), ((255, 240, 250), (255, 130, 190))),
    ("knt", "Cavaleiros KNT", pano_knt, sem_caudas, enfeite_knt,
     ((150, 156, 164), (96, 100, 110), (255, 214, 100), (180, 130, 40)), ((244, 238, 220), (224, 176, 64), (176, 32, 40)), ((255, 244, 200), (220, 60, 60))),
]


def textura_kitsune(estilo: tuple) -> Image.Image:
    """Textura 128x128 de um estilo (mapa no comentário do começo da seção)."""
    _id, _nome, pano, caudas, enfeite, mastro, orelha, orbe = estilo
    img = Image.new("RGBA", (LADO_K, LADO_K), (0, 0, 0, 0))
    for k in range(QUADROS):
        quadro = pano(k).img
        img.alpha_composite(quadro, (0, 32 * k))
        borda = quadro.getpixel((0, 0))
        for i in range(2):
            for j in range(2):
                img.putpixel((60 + i, 32 * k + j), borda)
        img.alpha_composite(caudas(k).img, (100, 32 * k))
    t = Tela(LADO_K, LADO_K)
    t.img = img
    cor, escura, anel, anel_escuro = mastro
    for y in range(96):
        e_anel = y % 24 < 2
        t.ret(64, y, 2, 1, anel if e_anel else cor)
        t.ret(66, y, 2, 1, anel_escuro if e_anel else escura)
    t.ret(72, 0, 4, 4, cor)
    t.ret(80, 0, 8, 4, anel_escuro)
    t.ret(80, 8, 8, 8, anel)
    t.ret(92, 0, 6, 6, anel)
    t.ret(92, 0, 2, 2, misturar(anel, (255, 255, 255), 0.5))
    pelo, ponta, dentro = orelha
    # Orelhas: frente (72, 20) 2x4 com o miolo claro, lado (74, 20), cima (76, 20) e baixo (76, 22).
    t.ret(72, 20, 2, 4, pelo)
    t.ret(72, 20, 2, 1, ponta)
    t.por(73, 22, dentro)
    t.por(72, 23, dentro)
    t.ret(74, 20, 2, 4, pelo)
    t.ret(74, 20, 2, 1, ponta)
    t.ret(76, 20, 2, 2, ponta)
    t.ret(76, 22, 2, 2, pelo)
    img.alpha_composite(enfeite().img, (72, 32))
    claro, forte = orbe
    t.ret(72, 52, 4, 4, forte)
    t.ret(73, 53, 2, 2, claro)
    t.ret(76, 52, 4, 4, claro)
    # ---- estandarte (regiões novas, em unidades x2; ver bandeira_modelo.py)
    def r(chave, w, h, cor_):
        t.ret(UV[chave][0] * 2, UV[chave][1] * 2, w * 2, h * 2, cor_)

    r("anel_lado", 3, 1, anel)
    r("anel_topo", 3, 3, anel)
    t.ret(UV["anel_topo"][0] * 2 + 2, UV["anel_topo"][1] * 2 + 2, 2, 2, anel_escuro)
    r("travessa", 2, 2, cor)
    t.ret(UV["travessa"][0] * 2, UV["travessa"][1] * 2 + 2, 4, 1, escura)
    r("corrente", 1, 3, anel_escuro)
    r("borla", 2, 3, forte)
    t.ret(UV["borla"][0] * 2, UV["borla"][1] * 2 + 4, 4, 2, misturar(forte, (0, 0, 0), 0.35))
    t.ret(UV["borla"][0] * 2, UV["borla"][1] * 2, 4, 1, anel)
    r("borla_topo", 2, 2, anel)
    r("ped1_lado", 6, 1, anel_escuro)
    r("ped1_topo", 6, 6, anel)
    t.ret(UV["ped1_topo"][0] * 2 + 2, UV["ped1_topo"][1] * 2 + 2, 8, 8, escura)
    r("ped2_lado", 4, 2, anel_escuro)
    t.ret(UV["ped2_lado"][0] * 2, UV["ped2_lado"][1] * 2, 8, 1, anel)
    r("ped2_topo", 4, 4, anel)
    for i in range(14):  # franja: fios alternados
        t.ret(UV["franja"][0] * 2 + i, UV["franja"][1] * 2, 1, 2, anel if i % 2 == 0 else anel_escuro)
    claro_anel = misturar(anel, (255, 255, 255), 0.45)
    r("lanca_base_lado", 3, 1, anel_escuro)
    r("lanca_base_topo", 3, 3, anel)
    r("lanca_meio_lado", 2, 1, anel)
    r("lanca_meio_topo", 2, 2, claro_anel)
    r("lanca_ponta_lado", 1, 3, claro_anel)
    t.ret(UV["lanca_ponta_lado"][0] * 2, UV["lanca_ponta_lado"][1] * 2 + 4, 2, 2, anel)
    r("lanca_ponta_topo", 1, 1, (255, 255, 255))
    # orelhas 2x3: pelo com a ponta clara em cima e o miolo (dentro) na frente
    r("orelha_frente", 2, 3, pelo)
    t.ret(UV["orelha_frente"][0] * 2, UV["orelha_frente"][1] * 2, 4, 1, ponta)
    t.ret(UV["orelha_frente"][0] * 2 + 1, UV["orelha_frente"][1] * 2 + 2, 2, 3, dentro)
    r("orelha_lado", 1, 3, pelo)
    r("orelha_topo", 2, 1, ponta)
    # hitodama: a orbe e o rastro brilham cheios à noite (material emissivo); o enfeite do topo e o pano, parcialmente
    r("rastro", 1, 1, claro)
    for (x0, y0, w, h) in ((72, 52, 8, 4), (UV["rastro"][0] * 2, UV["rastro"][1] * 2, 2, 2)):
        for y in range(y0, y0 + h):
            for x in range(x0, x0 + w):
                px = img.getpixel((x, y))
                if px[3]:
                    img.putpixel((x, y), (px[0], px[1], px[2], ALPHA_BRILHO_CHEIO))
    for y in range(32, 46):  # enfeite 7x7 em (36,16) -> px (72,32)..(86,46)
        for x in range(72, 86):
            px = img.getpixel((x, y))
            if px[3]:
                img.putpixel((x, y), (px[0], px[1], px[2], ALPHA_BRILHO))
    if _id in BRILHO_NO_PANO:
        for k in range(QUADROS):
            for y in range(32 * k, 32 * k + PH):
                for x in range(PW):
                    px = img.getpixel((x, y))
                    if px[3] and (0.299 * px[0] + 0.587 * px[1] + 0.114 * px[2]) / 255 >= 0.88:
                        img.putpixel((x, y), (px[0], px[1], px[2], ALPHA_BRILHO))
    return img


def icone_estilo(estilo: tuple) -> Image.Image:
    """Ícone 16x16 do botão de cada estilo: o enfeite do topo."""
    img = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    img.alpha_composite(estilo[4]().img, (1, 1))
    return img


def vista_kitsune(tex: Image.Image, estilo: tuple, quadro: int) -> Image.Image:
    """Bandeira montada de frente (como no jogo, sem o tremular), em pixels da textura 2x."""
    img = Image.new("RGBA", (92, 136), (0, 0, 0, 0))
    base_y = 134  # pé
    x_mastro = 8
    img.alpha_composite(tex.crop((64, 0, 68, 96)), (x_mastro - 2, base_y - 96))
    for ay in (15, 27, 39):  # anéis em relevo
        img.alpha_composite(tex.crop((UV["anel_lado"][0] * 2, UV["anel_lado"][1] * 2, UV["anel_lado"][0] * 2 + 6, UV["anel_lado"][1] * 2 + 2)), (x_mastro - 3, base_y - 2 * ay - 2))
    img.alpha_composite(tex.crop((UV["ped1_lado"][0] * 2, UV["ped1_lado"][1] * 2, UV["ped1_lado"][0] * 2 + 12, UV["ped1_lado"][1] * 2 + 2)), (x_mastro - 6, base_y - 2))
    img.alpha_composite(tex.crop((UV["ped2_lado"][0] * 2, UV["ped2_lado"][1] * 2, UV["ped2_lado"][0] * 2 + 8, UV["ped2_lado"][1] * 2 + 4)), (x_mastro - 4, base_y - 6))
    img.alpha_composite(tex.crop((92, 0, 98, 6)), (x_mastro - 3, base_y - 102))
    trav = tex.crop((UV["travessa"][0] * 2, UV["travessa"][1] * 2, UV["travessa"][0] * 2 + 4, UV["travessa"][1] * 2 + 4)).resize((68, 4), Image.NEAREST)
    img.alpha_composite(trav, (x_mastro - 6, base_y - 96))
    for bx in (x_mastro - 7, x_mastro + 59):  # borlas
        img.alpha_composite(tex.crop((UV["corrente"][0] * 2, UV["corrente"][1] * 2, UV["corrente"][0] * 2 + 2, UV["corrente"][1] * 2 + 6)), (bx + 1, base_y - 92))
        img.alpha_composite(tex.crop((UV["borla"][0] * 2, UV["borla"][1] * 2, UV["borla"][0] * 2 + 4, UV["borla"][1] * 2 + 6)), (bx, base_y - 86))
    orelha = tex.crop((UV["orelha_frente"][0] * 2, UV["orelha_frente"][1] * 2, UV["orelha_frente"][0] * 2 + 4, UV["orelha_frente"][1] * 2 + 6))
    img.alpha_composite(orelha.rotate(14, expand=True), (x_mastro - 6, base_y - 108))
    img.alpha_composite(orelha.rotate(-14, expand=True), (x_mastro + 1, base_y - 108))
    img.alpha_composite(tex.crop((72, 32, 86, 46)), (x_mastro - 7, base_y - 126))
    img.alpha_composite(tex.crop((UV["lanca_ponta_lado"][0] * 2, UV["lanca_ponta_lado"][1] * 2, UV["lanca_ponta_lado"][0] * 2 + 2, UV["lanca_ponta_lado"][1] * 2 + 6)), (x_mastro - 1, base_y - 132))
    img.alpha_composite(tex.crop((72, 52, 76, 56)), (x_mastro + 9, base_y - 104))
    topo_pano = base_y - 92
    img.alpha_composite(tex.crop((0, 32 * quadro, PW, 32 * quadro + PH)), (x_mastro + 2, topo_pano))
    img.alpha_composite(tex.crop((UV["franja"][0] * 2, UV["franja"][1] * 2, UV["franja"][0] * 2 + 14, UV["franja"][1] * 2 + 2)).resize((PW, 2), Image.NEAREST), (x_mastro + 2, topo_pano + PH))
    img.alpha_composite(tex.crop((100, 32 * quadro, 100 + CW, 32 * quadro + CH)), (x_mastro + 2 + PW, topo_pano))
    return img


def previa(texturas: list[Image.Image], kitsune: list[tuple[tuple, Image.Image]]) -> Image.Image:
    """Em cima as 12 bandeiras das cores; embaixo os 9 estilos Kitsune montados, com os 4 quadros do pano."""
    larg = PANO_L + 6
    cores = Image.new("RGBA", (larg * len(texturas) + 4, 56), (40, 40, 46, 255))
    for n, tex in enumerate(texturas):
        x = 4 + n * larg
        cores.alpha_composite(tex.crop((46, 0, 49, 3)), (x - 1, 2))
        cores.alpha_composite(tex.crop((32, 0, 34, 48)), (x, 5))
        cores.alpha_composite(tex.crop((40, 0, 44, 2)), (x - 1, 52))
        cores.alpha_composite(tex.crop((0, 0, PANO_L, PANO_A)), (x + 2, 7))
    cores = cores.resize((cores.width * 4, cores.height * 4), Image.NEAREST)
    try:
        fonte = ImageFont.truetype("arial.ttf", 10)
    except OSError:  # fora do Windows: a fonte embutida do Pillow
        fonte = ImageFont.load_default()
    celula_l, celula_a = 104, 192
    colunas = 4
    linhas = (len(kitsune) + colunas - 1) // colunas
    estilos = Image.new("RGBA", (celula_l * colunas + 8, celula_a * linhas + 6), (28, 26, 36, 255))
    desenho = ImageDraw.Draw(estilos)
    for n, (estilo, tex) in enumerate(kitsune):
        x0 = 8 + (n % colunas) * celula_l
        y0 = 4 + (n // colunas) * celula_a
        desenho.text((x0, y0), estilo[1], fill=(255, 236, 214, 255), font=fonte)
        estilos.alpha_composite(vista_kitsune(tex, estilo, 0), (x0, y0 + 14))
        # Os 4 quadros do pano (a animação), pela metade, em 2x2.
        for k in range(QUADROS):
            quadro = tex.crop((0, 32 * k, PW, 32 * k + PH)).resize((PW // 2, PH // 2), Image.NEAREST)
            estilos.alpha_composite(quadro, (x0 + (k % 2) * (PW // 2 + 2), y0 + 150 + (k // 2) * (PH // 2 + 2)))
    estilos = estilos.resize((estilos.width * 4, estilos.height * 4), Image.NEAREST)
    largura = max(cores.width, estilos.width)
    img = Image.new("RGBA", (largura, cores.height + estilos.height), (28, 26, 36, 255))
    img.alpha_composite(cores, (0, 0))
    img.alpha_composite(estilos, (0, cores.height))
    return img


def principal() -> int:
    parser = argparse.ArgumentParser(description="Gera as texturas da bandeira (Capture the Flag).")
    parser.add_argument("--forcar", action="store_true", help="sobrescreve também os PNGs trocados à mão")
    args = parser.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    saidas = []
    texturas = []
    for codigo, cor in CORES:
        tex = textura(cor)
        texturas.append(tex)
        caminho = PASTA_ENTIDADES / f"bandeira_{codigo}.png"
        saidas.append((caminho, salvar_png(tex, caminho, args.forcar)))
    kitsune = []
    for estilo in ESTILOS:
        tex = textura_kitsune(estilo)
        kitsune.append((estilo, tex))
        caminho = PASTA_ENTIDADES / f"bandeira_k_{estilo[0]}.png"
        saidas.append((caminho, salvar_png(tex, caminho, args.forcar)))
        icone_k = PASTA_UI / f"bandeira_{estilo[0]}.png"
        saidas.append((icone_k, salvar_png(icone_estilo(estilo), icone_k, args.forcar)))
    saidas.append((ICONE, salvar_png(icone(), ICONE, args.forcar)))
    texturas_cliente = {f"c{i}": f"textures/vulpus/entidades/bandeira_{codigo}" for i, (codigo, _) in enumerate(CORES)}
    texturas_cliente.update({f"k{i + 1}": f"textures/vulpus/entidades/bandeira_k_{e[0]}" for i, e in enumerate(ESTILOS)})
    for arq in bandeira_modelo.escrever(texturas_cliente, len(CORES), len(ESTILOS)):
        print(f"  {arq.relative_to(ADDON).as_posix()}: modelo")
    saidas.append((PREVIA, salvar_png(previa(texturas, kitsune), PREVIA, args.forcar)))
    for caminho, resultado in saidas:
        print(f"  {caminho.relative_to(ADDON).as_posix()}: {resultado}")
    print(f"{len(saidas)} PNGs prontos.")
    return 0


if __name__ == "__main__":
    sys.exit(principal())
