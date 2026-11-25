"""Carinhas em pixel art DESENHADAS à mão (por peças), no estilo dos glyphs de emoji dos addons: rosto redondo de 14 px com contorno, brilho e
sombra, e olhos, sobrancelhas, boca e detalhes de cada expressão montados por padrões pequenos. Nada de reduzir imagem: cada olho e cada boca é
um desenho de poucos pixels, então não "derretem" nem se misturam.

Cada carinha é uma especificação (pele, olhos, sobrancelhas, boca, extras). `rosto(espec)` devolve a imagem RGBA 14x14.
"""
from __future__ import annotations

import math

from PIL import Image

LADO = 14
CENTRO = 6.5

# paleta de pele: (miolo, brilho, sombra, contorno)
PELES = {
    "amarela": ((255, 205, 62), (255, 228, 125), (238, 166, 36), (150, 84, 22)),
    "verde": ((160, 208, 78), (190, 230, 112), (120, 168, 52), (62, 100, 26)),
    "vermelha": ((242, 92, 72), (255, 134, 104), (204, 52, 52), (122, 30, 26)),
    "gelo": ((140, 204, 255), (190, 230, 255), (96, 160, 232), (36, 84, 150)),
    "macaco": ((176, 108, 64), (206, 140, 92), (140, 82, 46), (86, 46, 24)),
}
# letras dos padrões
COR = {
    "D": (92, 52, 18),    # traço escuro (olhos, boca)
    "K": (44, 22, 8),     # interior da boca e pupilas
    "W": (255, 255, 255),
    "R": (226, 48, 58),
    "P": (244, 112, 140),  # língua e bochecha forte
    "p": (255, 150, 128),  # bochecha suave
    "B": (84, 164, 240),   # lágrima, suor
    "G": (110, 190, 60),   # vômito, dinheiro
    "Y": (255, 214, 60),   # dourado
    "O": (240, 130, 30),   # laranja
    "N": (150, 92, 42),    # marrom (chapéu)
    "H": (255, 214, 90),   # mão
    "o": (176, 104, 26),   # contorno da mão
    "g": (150, 154, 168),  # cinza
    "T": (60, 60, 70),     # lentes
    "M": (238, 196, 150),  # focinho do macaco
    "e": (86, 46, 24),     # contorno do macaco
    "a": (206, 140, 92),   # mão do macaco
}


def _carimbar(tela: dict, arte: list[str], x: int, y: int, espelho: bool = False) -> None:
    for j, linha in enumerate(arte):
        if espelho:
            linha = linha[::-1]
        for i, ch in enumerate(linha):
            if ch != "." and ch != " ":
                tela[(x + i, y + j)] = COR[ch]


def _par(tela: dict, arte: list[str], x: int, y: int) -> None:
    """Um olho no lado esquerdo e o espelho dele no direito."""
    w = max(len(l) for l in arte)
    _carimbar(tela, arte, x, y)
    _carimbar(tela, arte, LADO - x - w, y, espelho=True)


# ---- peças ---------------------------------------------------------------------------------------------------------------------------------
OLHOS: dict[str, tuple[list[str], int, int]] = {  # arte do olho ESQUERDO, x, y
    "ponto": (["DD", "DD", "DD"], 3, 5),
    "arco": ([".DD.", "D..D"], 2, 5),                       # olhinho sorrindo ^
    "fechado": (["DDDD"], 2, 6),
    "caido": (["D..D", ".DD."], 2, 6),                      # fechado para baixo (aliviado, triste)
    "aperto": (["D..", ".DD", "D.."], 3, 5),                # > <
    "coracao": (["R.R", "RRR", ".R."], 2, 5),
    "estrela": ([".O.", "OYO", ".O."], 2, 5),
    "redondo": (["WWW", "WKW", "WWW"], 2, 5),
    "x": (["D.D", ".D.", "D.D"], 3, 5),
    "revirar": (["WKW", "WWW", "WWW"], 2, 5),
    "suplica": (["DWD", "DDD", "DDD"], 3, 5),
    "dolar": (["GGG", "GWG", "GGG"], 2, 5),
    "pequeno": (["D", "D"], 4, 6),
    "pupila": (["D", "D"], 4, 5),
    "meia": (["DDD", "DWW"], 2, 5),                         # pálpebra caída (sem graça)
}
SOBRANCELHAS: dict[str, tuple[list[str], int, int]] = {
    "preocupada": ([".DD", "D.."], 2, 3),
    "triste": ([".DD", "D.."], 2, 3),
    "baixa": (["DDD"], 2, 4),
}
BOCAS: dict[str, tuple[list[str], int, int]] = {
    "sorriso": (["D......D", ".DDDDDD."], 3, 9),
    "sorrisinho": ([".D....D.", "..DDDD.."], 3, 9),
    "dentes": (["DDDDDDDD", "DWWWWWWD", ".DDDDDD."], 3, 9),
    "aberta": (["DDDDDDDD", "DKKKKKKD", ".DKPPKD.", "..DDDD.."], 3, 9),
    "aberta_pequena": ([".DD.", "DKKD", ".DD."], 5, 9),
    "o_alto": ([".DD.", "DKKD", "DKKD", ".DD."], 5, 9),
    "reta": (["DDDDDD"], 4, 10),
    "triste": ([".DDDDDD.", "D......D"], 3, 10),
    "tristinha": ([".DDDD.", "D....D"], 4, 10),
    "linguona": (["D......D", ".DDDDDD.", "..PPPP..", "...PP..."], 3, 9),
    "beijo": ([".DD.", "DPPD", ".DD."], 5, 9),
    "ziper": (["KWKWKWKW"], 3, 10),
    "ondulada": (["D.DD.DD.", ".D..D..D"], 3, 10),
    "dentes_cerrados": (["DDDDDDDD", "DWDWDWWD", "DDDDDDDD"], 3, 9),
    "torta": ([".......D", "..DDDDD."], 3, 9),
    "nenhuma": ([], 0, 0),
    "dente": (["D......D", ".DDWWDD.", "...WW..."], 3, 9),
}
# extras: (arte, x, y)
EXTRAS: dict[str, list[tuple[list[str], int, int]]] = {
    "focinho_macaco": [([".MMMMMM.", "MMMMMMMM", "MMMMMMMM", ".MMMMMM."], 3, 8), (["MM", "MM"], 4, 4), (["MM", "MM"], 8, 4)],
    "orelhas_macaco": [(["ee.", "eMe", "eMe", "ee."], 0, 4), ([".ee", "eMe", "eMe", ".ee"], 11, 4)],
    "narinas": [(["e.e"], 5, 9)],
    "maos_olhos": [(["eeeeeeeeee", "eaaaaaaaae", "eaaaaaaaae", "eeeeeeeeee"], 2, 4)],
    "maos_orelhas": [(["eee", "eae", "eae", "eae", "eae", "eee"], 0, 4), (["eee", "eae", "eae", "eae", "eae", "eee"], 11, 4)],
    "mao_boca_macaco": [(["eeeeeeee", "eaaaaaae", "eaaaaaae", "eeeeeeee"], 3, 8)],
    "bochechas": [(["pp"], 1, 8), (["pp"], 11, 8)],
    "bochechas_fortes": [(["PP"], 1, 8), (["PP"], 11, 8)],
    "suor": [([".B", "BB", "BB"], 11, 2)],
    "lagrimas_riso": [(["B", "B", "B"], 1, 7), (["B", "B", "B"], 12, 7)],
    "lagrima_triste": [(["B", "B"], 3, 8)],
    "aureola": [(["..YYYYYY.."], 2, 0), (["Y", "Y"], 2, 1), (["Y", "Y"], 11, 1)],
    "coracoes": [(["R.R", "RRR", ".R."], 0, 0), (["R.R", "RRR", ".R."], 11, 0)],
    "coracao_beijo": [(["R.R", "RRR", ".R."], 10, 2)],
    "lingua_lado": [(["PPP", "PP."], 8, 10)],
    "maos_abraco": [([".oo.", "oHHo", "oHHo", ".oo."], 0, 9), ([".oo.", "oHHo", "oHHo", ".oo."], 10, 9)],
    "mao_boca": [([".oooo.", "oHHHHo", "oHHHHo", "oHHHHo", ".oooo."], 4, 8)],
    "dedo_silencio": [(["oo", "HH", "HH", "HH", "HH", "oo"], 6, 7)],
    "mao_queixo": [([".ooo.", "oHHHo", "oHHHo", ".ooo."], 7, 10)],
    "nariz_longo": [(["OOOOO"], 7, 8)],
    "bolha": [(["BBB", "B.B", "BBB"], 8, 8)],
    "zzz": [(["BBB", "..B", ".B.", "BBB"], 10, 0)],
    "mascara": [(["WWWWWWWWWW", "WBBBBBBBBW", "WWWWWWWWWW", ".WWWWWWWW."], 2, 8)],
    "termometro": [(["....W", "...W.", "..W..", ".R..."], 7, 8)],
    "curativo": [([".WWWW", "WWDWW", "WWWW."], 7, 1)],
    "vomito": [(["GGGG", "GGGG", ".GG."], 5, 11)],
    "lenco": [(["WWWW", "WWWW"], 5, 10)],
    "explosao": [(["..Y.R..O.Y.", ".ORYOYRYO."], 1, 0)],
    "chapeu_vaqueiro": [(["..NNNNNN..", "NNNNNNNNNNNN"], 1, 0), (["NNNNNNNNNNNNNN"], 0, 2)],
    "chapeu_festa": [(["..R.", ".BRB", "RBRB"], 4, 0), (["Y"], 5, 0)],
    "oculos_sol": [(["TTTTTTTTTTTT", "TTTTTTTTTTTT", ".TTTT..TTTT."], 1, 5)],
    "oculos_nerd": [([".DD.", "D..D", "D..D", ".DD."], 2, 4), ([".DD.", "D..D", "D..D", ".DD."], 8, 4), (["DD"], 6, 5)],
    "monoculo": [([".YY.", "Y..Y", "Y..Y", ".YY."], 8, 4)],
    "sobrancelha_dir": [(["DDD"], 8, 3)],
    "sobrancelhas_surpresa": [(["DDD"], 2, 2), (["DDD"], 9, 2)],
    "gelo_brilho": [(["W"], 2, 3), (["W"], 11, 9)],
    "calor": [(["R", "R"], 6, 0), (["R"], 8, 1)],
}


def _base(pele: str) -> dict:
    miolo, brilho, sombra, contorno = PELES[pele]
    tela: dict[tuple[int, int], tuple[int, int, int]] = {}
    for y in range(LADO):
        for x in range(LADO):
            d = math.hypot(x - CENTRO, y - CENTRO)
            if d > 6.95:
                continue
            if d > 5.75:
                tela[(x, y)] = contorno
            elif x + y <= 7:
                tela[(x, y)] = brilho
            elif x + y >= 17:
                tela[(x, y)] = sombra
            else:
                tela[(x, y)] = miolo
    return tela


def rosto(espec: dict) -> Image.Image:
    """espec: pele, olhos, sobrancelhas (opcional), boca, extras (lista), girar (bool)."""
    tela = _base(espec.get("pele", "amarela"))
    for nome in espec.get("antes", []):
        for arte, x, y in EXTRAS[nome]:
            _carimbar(tela, arte, x, y)
    olhos = espec.get("olhos", "ponto")
    if olhos == "oculos_sol":
        pass
    elif olhos == "uneven":
        _carimbar(tela, *OLHOS["redondo"][:1], 2, 5)
        _carimbar(tela, OLHOS["pequeno"][0], 9, 6)
    elif olhos == "pisca":
        _carimbar(tela, *OLHOS["ponto"][:1], 4, 5)
        _carimbar(tela, OLHOS["arco"][0], 8, 5)
    elif olhos == "pisca_aperto":
        _carimbar(tela, OLHOS["fechado"][0], 2, 6)
        _carimbar(tela, OLHOS["ponto"][0], 9, 5)
    elif olhos in OLHOS:
        arte, x, y = OLHOS[olhos]
        _par(tela, arte, x, y)
    sobr = espec.get("sobrancelhas")
    if sobr:
        arte, x, y = SOBRANCELHAS[sobr]
        _par(tela, arte, x, y)
    boca = espec.get("boca", "sorriso")
    arte, x, y = BOCAS[boca]
    if arte:
        _carimbar(tela, arte, x, y)
    for nome in espec.get("extras", []):
        for arte, x, y in EXTRAS[nome]:
            _carimbar(tela, arte, x, y)
    img = Image.new("RGBA", (LADO, LADO), (0, 0, 0, 0))
    for (x, y), c in tela.items():
        if 0 <= x < LADO and 0 <= y < LADO:
            img.putpixel((x, y), (*c, 255))
    if espec.get("girar"):
        base = Image.new("RGBA", (LADO, LADO), (0, 0, 0, 0))
        for (x, y), c in _base(espec.get("pele", "amarela")).items():
            base.putpixel((x, y), (*c, 255))
        tracos = img.transpose(Image.ROTATE_180)
        base.alpha_composite(Image.composite(tracos, Image.new("RGBA", (LADO, LADO), (0, 0, 0, 0)), tracos.getchannel("A").point(lambda a: 255 if a else 0)))
        # só os pixels que NÃO são pele (olhos, boca) vêm girados; a pele fica a original
        saida = base.copy()
        pele = set(_base(espec.get("pele", "amarela")).values())
        for y in range(LADO):
            for x in range(LADO):
                r, g, b, a = tracos.getpixel((x, y))
                if a and (r, g, b) not in pele:
                    saida.putpixel((x, y), (r, g, b, 255))
        return saida
    return img


# índice (posição na tabela dos emojis padrão) -> especificação. As carinhas são as 71 primeiras, na ordem de emojis_padrao.py.
CARINHAS: dict[int, dict] = {
    0: dict(olhos="ponto", boca="dentes"),
    1: dict(olhos="ponto", boca="aberta"),
    2: dict(olhos="arco", boca="aberta"),
    3: dict(olhos="arco", boca="dentes"),
    4: dict(olhos="aperto", boca="aberta"),
    5: dict(olhos="ponto", boca="aberta", extras=["suor"]),
    6: dict(olhos="arco", boca="aberta", extras=["lagrimas_riso"]),
    7: dict(olhos="aperto", boca="aberta", extras=["lagrimas_riso"]),
    8: dict(olhos="arco", boca="sorriso", extras=["bochechas"]),
    9: dict(olhos="arco", boca="sorriso", extras=["aureola"]),
    10: dict(olhos="ponto", boca="sorrisinho"),
    11: dict(olhos="ponto", boca="sorriso", girar=True),
    12: dict(olhos="pisca", boca="sorriso"),
    13: dict(olhos="caido", boca="sorrisinho"),
    14: dict(olhos="coracao", boca="aberta"),
    15: dict(olhos="arco", boca="sorriso", extras=["bochechas", "coracoes"]),
    16: dict(olhos="pisca_aperto", boca="beijo", extras=["coracao_beijo"]),
    17: dict(olhos="ponto", boca="beijo"),
    18: dict(olhos="arco", boca="beijo"),
    19: dict(olhos="fechado", boca="beijo"),
    20: dict(olhos="ponto", boca="sorriso", extras=["lingua_lado"]),
    21: dict(olhos="ponto", boca="linguona"),
    22: dict(olhos="pisca", boca="linguona"),
    23: dict(olhos="uneven", boca="linguona"),
    24: dict(olhos="aperto", boca="linguona"),
    25: dict(olhos="dolar", boca="aberta"),
    26: dict(olhos="arco", boca="sorriso", extras=["maos_abraco"]),
    27: dict(olhos="redondo", boca="nenhuma", extras=["mao_boca"]),
    28: dict(olhos="ponto", boca="nenhuma", extras=["dedo_silencio"]),
    29: dict(olhos="ponto", sobrancelhas="baixa", boca="reta", extras=["mao_queixo"]),
    30: dict(olhos="ponto", boca="ziper"),
    31: dict(olhos="ponto", boca="reta", extras=["sobrancelha_dir"]),
    32: dict(olhos="ponto", boca="reta"),
    33: dict(olhos="fechado", boca="reta"),
    34: dict(olhos="ponto", boca="nenhuma"),
    35: dict(olhos="meia", boca="torta"),
    36: dict(olhos="meia", boca="tristinha"),
    37: dict(olhos="revirar", boca="reta"),
    38: dict(olhos="ponto", boca="dentes_cerrados"),
    39: dict(olhos="ponto", boca="sorrisinho", extras=["nariz_longo"]),
    40: dict(olhos="caido", sobrancelhas="triste", boca="tristinha"),
    41: dict(olhos="fechado", boca="aberta_pequena", extras=["bolha"]),
    42: dict(olhos="arco", boca="sorriso", extras=["lagrima_triste"]),
    43: dict(olhos="fechado", boca="aberta_pequena", extras=["zzz"]),
    44: dict(olhos="ponto", boca="nenhuma", extras=["mascara"]),
    45: dict(olhos="caido", sobrancelhas="triste", boca="tristinha", extras=["termometro"]),
    46: dict(olhos="ponto", boca="tristinha", extras=["curativo"]),
    47: dict(pele="verde", olhos="fechado", boca="ondulada"),
    48: dict(pele="verde", olhos="aperto", boca="aberta_pequena", extras=["vomito"]),
    49: dict(olhos="aperto", boca="aberta_pequena", extras=["lenco"]),
    50: dict(pele="vermelha", olhos="ponto", boca="linguona", extras=["suor"]),
    51: dict(pele="gelo", olhos="ponto", boca="dentes_cerrados", extras=["gelo_brilho"]),
    52: dict(olhos="uneven", boca="ondulada"),
    53: dict(olhos="x", boca="aberta_pequena"),
    54: dict(olhos="redondo", boca="aberta_pequena", extras=["explosao"]),
    55: dict(olhos="ponto", boca="sorriso", extras=["chapeu_vaqueiro"]),
    56: dict(olhos="arco", boca="aberta", extras=["chapeu_festa"]),
    57: dict(olhos="oculos_sol", boca="sorriso", extras=["oculos_sol"]),
    58: dict(olhos="pupila", boca="dente", extras=["oculos_nerd"]),
    59: dict(olhos="ponto", boca="reta", extras=["monoculo", "sobrancelha_dir"]),
    60: dict(olhos="ponto", sobrancelhas="baixa", boca="ondulada"),
    61: dict(olhos="ponto", sobrancelhas="preocupada", boca="tristinha"),
    62: dict(olhos="ponto", boca="tristinha"),
    63: dict(olhos="ponto", boca="triste"),
    64: dict(olhos="ponto", boca="o_alto"),
    65: dict(olhos="pequeno", boca="aberta_pequena", extras=["sobrancelhas_surpresa"]),
    66: dict(olhos="redondo", boca="o_alto", extras=["sobrancelhas_surpresa"]),
    67: dict(olhos="redondo", boca="reta", extras=["bochechas_fortes"]),
    68: dict(olhos="suplica", sobrancelhas="preocupada", boca="tristinha"),
    69: dict(olhos="ponto", boca="aberta_pequena"),
    70: dict(olhos="redondo", sobrancelhas="preocupada", boca="triste"),
}


# macacos (pelo código Unicode): pele marrom, focinho claro e as mãos de cada um dos "três macaquinhos"
MACACOS: dict[str, dict] = {
    "1f435": dict(pele="macaco", antes=["orelhas_macaco", "focinho_macaco"], olhos="ponto", boca="sorrisinho", extras=["narinas"]),
    "1f648": dict(pele="macaco", antes=["orelhas_macaco", "focinho_macaco"], olhos="ponto", boca="sorrisinho", extras=["narinas", "maos_olhos"]),
    "1f649": dict(pele="macaco", antes=["orelhas_macaco", "focinho_macaco"], olhos="ponto", boca="sorrisinho", extras=["narinas", "maos_orelhas"]),
    "1f64a": dict(pele="macaco", antes=["orelhas_macaco", "focinho_macaco"], olhos="ponto", boca="sorrisinho", extras=["narinas", "mao_boca_macaco"]),
}
