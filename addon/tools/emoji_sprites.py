"""Emojis desenhados à mão em pixel art (14 a 15 px), para os que a conversão automática deixava confusos (derretidos, sem forma).

Cada sprite é um desenho em letras (veja PALETA). Alguns são montados por código (círculos, linhas) para ficarem simétricos.
`SPRITES` mapeia o código Unicode (hex, minúsculo) -> função que devolve a imagem RGBA.
"""
from __future__ import annotations

import math

from PIL import Image

PALETA = {
    "k": (48, 28, 24),      # contorno escuro
    "o": (150, 90, 24),     # contorno da mão
    "H": (255, 206, 70), "h": (255, 232, 140), "s": (232, 164, 40), "c": (196, 122, 26),  # mão: base, brilho, sombra, dobra
    "R": (224, 48, 58), "r": (150, 24, 36), "q": (250, 130, 130),
    "W": (255, 255, 255), "w": (214, 218, 228), "g": (146, 152, 166), "G": (76, 80, 92),
    "B": (70, 150, 235), "b": (36, 84, 170), "u": (166, 212, 255),
    "Y": (255, 214, 60), "O": (240, 130, 30), "N": (150, 92, 42), "n": (96, 56, 24),
    "F": (255, 226, 200), "S": (70, 72, 90),  # pele clara e cabelo (garota do emoji_38)
    "L": (90, 180, 70), "l": (40, 110, 40), "P": (244, 130, 160), "V": (130, 90, 200),
}


def _desenho(linhas: list[str], lado: int = 15) -> Image.Image:
    img = Image.new("RGBA", (lado, lado), (0, 0, 0, 0))
    h = len(linhas)
    w = max(len(l) for l in linhas)
    ox, oy = (lado - w) // 2, (lado - h) // 2
    for y, linha in enumerate(linhas):
        for x, ch in enumerate(linha):
            if ch in PALETA:
                img.putpixel((ox + x, oy + y), (*PALETA[ch], 255))
    return img


def _contorno(img: Image.Image, cor=(48, 28, 24)) -> Image.Image:
    """1 px de contorno em volta de tudo que está desenhado (4 vizinhos)."""
    saida = img.copy()
    for y in range(img.height):
        for x in range(img.width):
            if img.getpixel((x, y))[3]:
                continue
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = x + dx, y + dy
                if 0 <= nx < img.width and 0 <= ny < img.height and img.getpixel((nx, ny))[3]:
                    saida.putpixel((x, y), (*cor, 255))
                    break
    return saida


def dado() -> Image.Image:
    p = ["............", ".RRRRRRRRRRr", ".RWWRRRRWWRr", ".RWWRRRRWWRr", ".RRRRRRRRRRr", ".RRRRWWRRRRr", ".RRRRWWRRRRr", ".RRRRRRRRRRr", ".RWWRRRRWWRr", ".RWWRRRRWWRr", ".RRRRRRRRRRr", ".rrrrrrrrrrr"]
    return _contorno(_desenho(p, 14))


def chave() -> Image.Image:
    p = [
        "...YYYY.......",
        "..YYYYYY......",
        ".YYk..kYY.....",
        ".YY....YY.....",
        ".YYk..kYY.....",
        "..YYYYYYY.....",
        "...YYYYYYY....",
        ".....YYYYYY...",
        "......YYYYYY..",
        ".......YYkYYY.",
        "........YYYkY.",
        ".........YYYY.",
    ]
    return _contorno(_desenho(p, 14))


def alvo() -> Image.Image:
    img = Image.new("RGBA", (14, 14), (0, 0, 0, 0))
    for y in range(14):
        for x in range(14):
            d = math.hypot(x - 6.5, y - 6.5)
            cor = None
            if d <= 1.4:
                cor = "R"
            elif d <= 2.6:
                cor = "W"
            elif d <= 4.0:
                cor = "R"
            elif d <= 5.2:
                cor = "W"
            elif d <= 6.6:
                cor = "R"
            if cor:
                img.putpixel((x, y), (*PALETA[cor], 255))
    # a flecha: cabo cinza do canto de cima, ponta no meio
    for (x, y) in ((7, 6), (8, 5), (9, 4), (10, 3)):
        img.putpixel((x, y), (*PALETA["G"], 255))
    for (x, y) in ((11, 2), (12, 1), (12, 2), (11, 1)):
        img.putpixel((x, y), (*PALETA["B"], 255))
    return _contorno(img)


def cem() -> Image.Image:
    digitos = {"1": [".R.", "RR.", ".R.", ".R.", "RRR"], "0": ["RRR", "R.R", "R.R", "R.R", "RRR"]}
    img = Image.new("RGBA", (14, 14), (0, 0, 0, 0))
    x = 1
    for d in "100":
        for j, linha in enumerate(digitos[d]):
            for i, ch in enumerate(linha):
                if ch == "R":
                    img.putpixel((x + i + 1, 2 + j + 1), (*PALETA["r"], 255))  # sombra
        x += 4
    x = 1
    for d in "100":
        for j, linha in enumerate(digitos[d]):
            for i, ch in enumerate(linha):
                if ch == "R":
                    img.putpixel((x + i, 2 + j), (*PALETA["R"], 255))
        x += 4
    for y in (9, 11):
        for xx in range(1, 12):
            img.putpixel((xx, y), (*PALETA["R"], 255))
            img.putpixel((xx + 1, y + 1), (*PALETA["r"], 255)) if xx == 11 else None
    return img


def raiva() -> Image.Image:
    p = [
        "...RR....RR...",
        "..RRR....RRR..",
        ".RRR......RRR.",
        ".RR........RR.",
        "..............",
        "..............",
        ".RR........RR.",
        ".RRR......RRR.",
        "..RRR....RRR..",
        "...RR....RR...",
    ]
    img = _desenho(p, 14)
    # miolo: duas barras curtas cruzadas no centro (o "estalo")
    for (x, y) in ((6, 4), (7, 4), (6, 5), (7, 5), (5, 6), (8, 6), (6, 7), (7, 7)):
        img.putpixel((x, y + 1), (*PALETA["R"], 255))
    return _contorno(img, (110, 20, 30))


def microfone() -> Image.Image:
    img = Image.new("RGBA", (14, 14), (0, 0, 0, 0))
    for y in range(14):
        for x in range(14):
            if math.hypot(x - 4.5, y - 4.5) <= 3.4:
                claro = (x % 2 == 0) and (y % 2 == 0)
                img.putpixel((x, y), (*PALETA["w" if claro else "g"], 255))
    for i in range(5):  # cabo diagonal grosso
        for (dx, dy) in ((0, 0), (1, 0), (0, 1)):
            x, y = 7 + i + dx, 7 + i + dy
            if 0 <= x < 14 and 0 <= y < 14:
                img.putpixel((x, y), (*PALETA["G"], 255))
    img.putpixel((12, 12), (*PALETA["R"], 255))
    img.putpixel((11, 11), (*PALETA["R"], 255))
    return _contorno(img)


def violao() -> Image.Image:
    img = Image.new("RGBA", (14, 14), (0, 0, 0, 0))
    for y in range(14):
        for x in range(14):
            if math.hypot(x - 4.5, y - 9.0) <= 3.7 or math.hypot(x - 6.5, y - 6.8) <= 2.7:
                img.putpixel((x, y), (*PALETA["O"], 255))
    for (x, y) in ((4, 9), (5, 9), (4, 10), (5, 10), (4, 8), (5, 8)):
        img.putpixel((x, y), (*PALETA["n"], 255))  # boca do violão
    for i in range(6):  # braço
        x, y = 8 + i, 5 - i
        for dx in (0, 1):
            if 0 <= x + dx < 14 and 0 <= y < 14:
                img.putpixel((x + dx, y), (*PALETA["N"], 255))
    for (x, y) in ((12, 0), (13, 0), (13, 1)):
        img.putpixel((x, y), (*PALETA["n"], 255))
    return _contorno(img)


def festa() -> Image.Image:
    img = Image.new("RGBA", (14, 14), (0, 0, 0, 0))
    for y in range(6, 13):  # cone: dobra para o canto de baixo à esquerda
        for x in range(0, y - 5):
            img.putpixel((x, y), (*PALETA["Y" if (x + y) % 3 else "O"], 255))
    for (x, y, c) in ((7, 4, "R"), (9, 2, "B"), (11, 5, "P"), (8, 7, "L"), (12, 2, "Y"), (10, 8, "O"), (6, 2, "V"), (12, 8, "B"), (4, 4, "P"), (9, 5, "Y")):
        img.putpixel((x, y), (*PALETA[c], 255))
    img = _contorno(img)
    return img


def punho() -> Image.Image:
    """Punho fechado visto de frente: quatro dedos empilhados (separados por uma dobra escura) e a base da mão."""
    p = [
        "....oooooo....",
        "..ooHHhHHHoo..",
        ".oHHhHHHHHHHo.",
        ".occcccccccco.",
        ".oHhHHHHHHHHo.",
        ".occcccccccco.",
        ".oHhHHHHHHHHo.",
        ".occcccccccco.",
        ".oHHHHHHHHHso.",
        "..oHHHHHHHso..",
        "...oossssoo...",
        ".....oooo.....",
    ]
    return _desenho(p, 14)


def punho_lado(direita: bool) -> Image.Image:
    img = punho().transpose(Image.ROTATE_270 if direita else Image.ROTATE_90)
    return img


SPRITES = {
    "1f3b2": dado,
    "1f511": chave,
    "1f3af": alvo,
    "1f4af": cem,
    "1f4a2": raiva,
    "1f3a4": microfone,
    "1f3b8": violao,
    "1f389": festa,
}

# retoques pontuais (x, y, cor RGB) sobre o resultado da conversão automática: olhos que a conversão apagava
RETOQUES = {
    "1f428": [(4, 7, (40, 30, 30)), (5, 7, (40, 30, 30)), (9, 7, (40, 30, 30)), (10, 7, (40, 30, 30)), (7, 9, (60, 40, 40)), (7, 10, (60, 40, 40))],  # coala
}


def garota() -> Image.Image:
    """emoji_38 do servidor: o desenho original é um rabisco a lápis sobre fundo branco, que some em 14 px. Aqui uma garota de cabelo curto com ar de deboche."""
    p = [
        "....kkkkkk....",
        "..kkSSSSSSkk..",
        ".kSSSSSSSSSSk.",
        "kSSSSSSSSSSSSk",
        "kSSFFFFFFFFSSk",
        "kSFkkFFFFkkFSk",
        "kSFFFFFFFFFFSk",
        "kSFFFFFkkkkFSk",
        "kSSFFFFFFFFSSk",
        ".kSSFFFFFFSSk.",
        "..kSSSFFSSSk..",
        "...kkkkkkkk...",
    ]
    return _desenho(p, 14)


# emojis do servidor desenhados à mão (pelo nome)
SERVIDOR = {"emoji_38": garota}
