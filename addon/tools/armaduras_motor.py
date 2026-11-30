"""Motor das armaduras cosméticas da VULPUS (Kitsune, upgrades e Booster): pinturas de material, atlas, geometria 1.12 e prévia 3D.

Como evita o visual "inchado" (aprendido com os addons de exemplo, que fazem isto):
  * NADA de `inflate`. Cada peça é montada com vários cubos pequenos, justos ao corpo (a casca base passa só ~0,35 do corpo de cada lado) e
    os detalhes em relevo (placas, ombreiras, gola, faixas) ficam 0,25 a 0,5 acima da casca, em vez de engordar a peça inteira;
  * tamanhos fracionários e UV POR FACE (geometria 1.12), então a espessura dos detalhes é a que o desenho pede;
  * a textura é um atlas 128x128 de materiais 16x16 (laca em placas, tecido, metal, pérola, gema...): um mesmo desenho de cubos serve para
    vários temas só trocando a paleta;
  * sem textura transparente "de enchimento": o rosto, o cabelo e o pescoço ficam à mostra porque simplesmente não há cubo ali.

Convenções do Bedrock: frente = -z, y para cima, x+ = leste. Face "north" (frente) tem u crescendo para -x; "south" para +x; "east" para -z;
"west" para +z; "up" u para -x e v para -z; "down" u para -x e v para +z.
"""
from __future__ import annotations

import math
import random

import numpy as np
from PIL import Image

import zfight

LADO = 128
TILE = 16

# Ossos da armadura do jogo (os mesmos nomes e pivôs: a animação de offset do jogador continua valendo).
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
ESPELHO_DE_OSSO = {"rightArm": "leftArm", "rightLeg": "leftLeg", "leftArm": "rightArm", "leftLeg": "rightLeg"}

MATERIAIS = ["lac", "cloth", "cloth2", "metal", "pearl", "dark", "accent", "gem", "emblem", "stripe", "fur", "hair"]
FACES = ("north", "south", "east", "west", "up", "down")


# ----------------------------------------------------------------------------- cubos
def C(osso, cx, y, cz, w, h, d, mat, rot=None, pivo=None, faces=None):
    """Cubo centrado em (cx, cz) no plano horizontal e com a base em y."""
    return {"b": osso, "o": (cx - w / 2, y, cz - d / 2), "s": (w, h, d), "m": mat, "r": rot, "p": pivo, "f": faces or {}}


def espelhar(cubo):
    """O mesmo cubo do outro lado do corpo (x trocado de sinal, giros em y e z invertidos)."""
    ox, oy, oz = cubo["o"]
    w, h, d = cubo["s"]
    rot = cubo["r"]
    pivo = cubo["p"]
    f = cubo["f"]
    troca = {"east": "west", "west": "east"}
    return {
        "b": ESPELHO_DE_OSSO.get(cubo["b"], cubo["b"]),
        "o": (-(ox + w), oy, oz),
        "s": (w, h, d),
        "m": cubo["m"],
        "r": (rot[0], -rot[1], -rot[2]) if rot else None,
        "p": (-pivo[0], pivo[1], pivo[2]) if pivo else None,
        "f": {troca.get(k, k): v for k, v in f.items()},
    }


def par(*cubos):
    """Os cubos dados (lado direito, x negativo) mais o espelho deles."""
    return [*cubos, *(espelhar(c) for c in cubos)]


def rotacao(r):
    rx, ry, rz = (math.radians(a) for a in r)
    cx, sx, cy, sy, cz, sz = math.cos(rx), math.sin(rx), math.cos(ry), math.sin(ry), math.cos(rz), math.sin(rz)
    mx = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
    my = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    mz = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
    return mz @ my @ mx


# ----------------------------------------------------------------------------- pinturas de material (16x16)
def _ruido(semente):
    return random.Random(semente)


def tile_laca(t):
    """Placas de laca em fileiras escalonadas, com a luz em cima de cada placa."""
    im = Image.new("RGBA", (TILE, TILE))
    for y in range(TILE):
        fila, dy = y // 4, y % 4
        for x in range(TILE):
            dx = (x + (2 if fila % 2 else 0)) % 8
            cor = t[2] if dy in (1, 2) else (t[3] if dy == 0 else t[0])
            if dx == 0:
                cor = t[0]
            elif dx == 1 and dy != 3:
                cor = t[3] if dy == 0 else t[2]
            im.putpixel((x, y), cor + (255,))
    return im


def tile_tecido(t):
    r = _ruido(7)
    im = Image.new("RGBA", (TILE, TILE))
    for y in range(TILE):
        for x in range(TILE):
            cor = t[1] if x % 2 == 0 else t[2]
            if x % 8 == 3:
                cor = t[0]
            if r.random() < 0.08:
                cor = t[3]
            if y % 8 == 7:
                cor = tuple(max(0, c - 14) for c in cor)
            im.putpixel((x, y), cor + (255,))
    return im


def tile_metal(t):
    """Chapa com frisos horizontais, luz fina e rebites."""
    im = Image.new("RGBA", (TILE, TILE))
    for y in range(TILE):
        for x in range(TILE):
            cor = t[1] if (x // 3 + y // 5) % 2 else t[2]
            if y % 5 == 0:
                cor = t[0]
            elif y % 5 == 1:
                cor = t[3]
            if x % 8 == 3 and y % 5 == 3:
                cor = t[3]
            if x % 8 == 4 and y % 5 == 3:
                cor = t[0]
            im.putpixel((x, y), cor + (255,))
    return im


def tile_perola(t):
    r = _ruido(11)
    im = Image.new("RGBA", (TILE, TILE))
    for y in range(TILE):
        for x in range(TILE):
            cor = t[1] if (x + y) % 5 else t[2]
            if r.random() < 0.07:
                cor = t[0]
            im.putpixel((x, y), cor + (255,))
    return im


def tile_escuro(t):
    r = _ruido(5)
    im = Image.new("RGBA", (TILE, TILE))
    for y in range(TILE):
        for x in range(TILE):
            cor = t[1] if y % 4 else t[2]
            if r.random() < 0.1:
                cor = t[3]
            im.putpixel((x, y), cor + (255,))
    return im


def tile_acento(t):
    im = Image.new("RGBA", (TILE, TILE))
    for y in range(TILE):
        for x in range(TILE):
            d = max(abs(x - 7.5), abs(y - 7.5))
            cor = t[3] if d < 3 else (t[2] if d < 6 else t[1])
            if d > 7:
                cor = t[0]
            im.putpixel((x, y), cor + (255,))
    return im


def tile_gema(t):
    """Facetas em triângulos (as quatro faces de um losango) com um brilho no canto."""
    im = Image.new("RGBA", (TILE, TILE))
    for y in range(TILE):
        for x in range(TILE):
            dx, dy = x - 7.5, y - 7.5
            if abs(dy) > abs(dx):
                cor = t[3] if dy < 0 else t[1]
            else:
                cor = t[2] if dx < 0 else t[0]
            if abs(dx) + abs(dy) > 11:
                cor = t[0]
            im.putpixel((x, y), cor + (255,))
    for p in ((5, 4), (6, 4), (5, 5)):
        im.putpixel(p, (255, 255, 255, 255))
    return im


def tile_listra(t):
    im = Image.new("RGBA", (TILE, TILE))
    for y in range(TILE):
        for x in range(TILE):
            cor = t[3] if y % 8 < 3 else t[1]
            if y % 8 == 3:
                cor = t[0]
            im.putpixel((x, y), cor + (255,))
    return im


def tile_pelo(t):
    r = _ruido(3)
    im = Image.new("RGBA", (TILE, TILE))
    for y in range(TILE):
        for x in range(TILE):
            cor = t[1] if (x // 2 + y // 5) % 2 else t[2]
            if r.random() < 0.12:
                cor = t[3]
            if y > 12:
                cor = t[3]
            im.putpixel((x, y), cor + (255,))
    return im


def tile_cabelo(t):
    r = _ruido(9)
    im = Image.new("RGBA", (TILE, TILE))
    for y in range(TILE):
        for x in range(TILE):
            cor = t[2] if x % 4 in (1, 2) else t[1]
            if x % 4 == 0:
                cor = t[0]
            if r.random() < 0.1:
                cor = t[3]
            im.putpixel((x, y), cor + (255,))
    return im


RAPOSA = [
    "X....X",
    "XX..XX",
    "XXXXXX",
    "XOXXOX",
    ".XXXX.",
    "..XX..",
]


NOTA = [
    "...XXX",
    "...XOX",
    "...X..",
    "...X..",
    ".XXX..",
    ".XX...",
]


DRAGAO = [
    "X....X",
    "XX..XX",
    ".XXXX.",
    ".XOOX.",
    "..XX..",
    "..XX..",
]


CRUZ = [
    "..XX..",
    "..XX..",
    "XXXXXX",
    "XXXXXX",
    "..XX..",
    "..XX..",
]


def tile_emblema(t, forma="raposa"):
    """Medalhão 6x6 no CENTRO do bloco (as faces de emblema têm 6x6): fundo de metal escuro e o desenho do tema."""
    im = tile_metal(t["fundo"])
    for y in range(5, 11):
        for x in range(5, 11):
            im.putpixel((x, y), t["fundo"][0] + (255,))
    if forma == "raposa":
        for j, ln in enumerate(RAPOSA):
            for i, ch in enumerate(ln):
                if ch in "XO":
                    im.putpixel((5 + i, 5 + j), (t["desenho"] if ch == "X" else t["olho"]) + (255,))
    elif forma == "cruz":  # cruz de cavaleiro, 6x6
        for j, ln in enumerate(CRUZ):
            for i, ch in enumerate(ln):
                if ch == "X":
                    im.putpixel((5 + i, 5 + j), t["desenho"] + (255,))
    elif forma == "dragao":  # cabeça de dragão com chifres, 6x6
        for j, ln in enumerate(DRAGAO):
            for i, ch in enumerate(ln):
                if ch in "XO":
                    im.putpixel((5 + i, 5 + j), (t["desenho"] if ch == "X" else t["olho"]) + (255,))
    elif forma == "nota":  # colcheia (nota musical), 6x6
        for j, ln in enumerate(NOTA):
            for i, ch in enumerate(ln):
                if ch in "XO":
                    im.putpixel((5 + i, 5 + j), (t["desenho"] if ch == "X" else t["olho"]) + (255,))
    else:  # "gema": losango
        for y in range(5, 11):
            for x in range(5, 11):
                if abs(x - 7.5) + abs(y - 7.5) < 4.0:
                    im.putpixel((x, y), (t["desenho"] if x + y < 15 else t["olho"]) + (255,))
    return im


PINTORES = {
    "lac": tile_laca, "cloth": tile_tecido, "cloth2": tile_tecido, "metal": tile_metal, "pearl": tile_perola, "dark": tile_escuro,
    "accent": tile_acento, "gem": tile_gema, "stripe": tile_listra, "fur": tile_pelo, "hair": tile_cabelo,
}


def posicao_do_material(m):
    i = MATERIAIS.index(m)
    return (i % (LADO // TILE)) * TILE, (i // (LADO // TILE)) * TILE


def atlas(paleta, forma_emblema="raposa"):
    """Atlas 128x128: um bloco 16x16 por material. paleta[m] = quatro tons (escuro → claro); paleta["emblem"] = dict."""
    im = Image.new("RGBA", (LADO, LADO), (0, 0, 0, 0))
    for m in MATERIAIS:
        tile = tile_emblema(paleta["emblem"], forma_emblema) if m == "emblem" else PINTORES[m](paleta[m])
        im.alpha_composite(tile, posicao_do_material(m))
    return im


# ----------------------------------------------------------------------------- geometria 1.12
def _tamanho_da_face(face, s):
    w, h, d = s
    if face in ("north", "south"):
        return w, h
    if face in ("east", "west"):
        return d, h
    return w, d


def _uv_da_face(face, s, mat):
    """Região da textura de uma face: o centro do bloco do material (1 pixel de textura por unidade, sem esticar)."""
    fw, fh = _tamanho_da_face(face, s)
    tw, th = min(fw, TILE - 0.0), min(fh, TILE - 0.0)
    bx, by = posicao_do_material(mat)
    return {"uv": [round(bx + (TILE - tw) / 2, 3), round(by + (TILE - th) / 2, 3)], "uv_size": [round(tw, 3), round(th, 3)]}


def cubo_json(c):
    d = {"origin": [round(v, 4) for v in c["o"]], "size": [round(v, 4) for v in c["s"]]}
    if c["r"]:
        d["rotation"] = [round(v, 3) for v in c["r"]]
        piv = c["p"] or tuple(c["o"][i] + c["s"][i] / 2 for i in range(3))
        d["pivot"] = [round(v, 4) for v in piv]
    d["uv"] = {f: _uv_da_face(f, c["s"], c["f"].get(f, c["m"])) for f in FACES}
    return d


def geometria(identificador, cubos):
    """Uma geometria 1.12 com a estrutura de ossos da armadura do jogo."""
    ossos = []
    for nome, base in OSSOS_BASE.items():
        osso = {"name": nome, **base}
        meus = [cubo_json(c) for c in cubos if c["b"] == nome]
        if meus:
            osso["cubes"] = meus
        ossos.append(osso)
    zfight.separar_por_osso(ossos)  # faces coplanares que brigavam (z-fighting) sobem uns centésimos de pixel
    return {
        "description": {"identifier": identificador, "texture_width": LADO, "texture_height": LADO,
                        "visible_bounds_width": 3, "visible_bounds_height": 3, "visible_bounds_offset": [0, 1, 0]},
        "bones": ossos,
    }


# ----------------------------------------------------------------------------- prévia 3D (traçado de raios em caixas)
PELE = {"head": (232, 190, 160), "body": (70, 110, 170), "arm": (232, 190, 160), "leg": (60, 70, 130)}
CORPO_BASE = [
    ((-4, 24, -4), (8, 8, 8), "head"), ((-4, 12, -2), (8, 12, 4), "body"),
    ((-8, 12, -2), (4, 12, 4), "arm"), ((4, 12, -2), (4, 12, 4), "arm"),
    ((-3.9, 0, -2), (4, 12, 4), "leg"), ((-0.1, 0, -2), (4, 12, 4), "leg"),
]
SOMBRA = {"north": 0.9, "south": 0.78, "east": 0.68, "west": 0.68, "up": 1.0, "down": 0.5}


def _caixa_local(o_local, d_local, lo, hi):
    """Interseção de raios (N,3) com uma caixa alinhada aos eixos. Devolve (t, eixo, sinal) (t=inf se não acerta)."""
    with np.errstate(divide="ignore", invalid="ignore"):
        inv = 1.0 / np.where(np.abs(d_local) < 1e-9, 1e-9, d_local)
    t1 = (lo - o_local) * inv
    t2 = (hi - o_local) * inv
    tmin = np.minimum(t1, t2)
    tmax = np.maximum(t1, t2)
    entra = tmin.max(axis=1)
    sai = tmax.min(axis=1)
    ok = (sai >= entra) & (sai > 0)
    t = np.where(ok, np.maximum(entra, 0.0), np.inf)
    eixo = tmin.argmax(axis=1)
    return t, eixo


def _amostrar(face, pontos, c, atlas_np, material):
    """Cores (N,4) das faces `face` do cubo `c` nos pontos dados (N,3)."""
    ox, oy, oz = c["o"]
    w, h, d = c["s"]
    x0, y0, z0, x1, y1, z1 = ox, oy, oz, ox + w, oy + h, oz + d
    px, py, pz = pontos[:, 0], pontos[:, 1], pontos[:, 2]
    if face == "north":
        u, v = (x1 - px) / w, (y1 - py) / h
    elif face == "south":
        u, v = (px - x0) / w, (y1 - py) / h
    elif face == "east":
        u, v = (z1 - pz) / d, (y1 - py) / h
    elif face == "west":
        u, v = (pz - z0) / d, (y1 - py) / h
    elif face == "up":
        u, v = (x1 - px) / w, (z1 - pz) / d
    else:
        u, v = (x1 - px) / w, (pz - z0) / d
    reg = _uv_da_face(face, c["s"], material)
    tx = (reg["uv"][0] + np.clip(u, 0, 0.9999) * reg["uv_size"][0]).astype(int)
    ty = (reg["uv"][1] + np.clip(v, 0, 0.9999) * reg["uv_size"][1]).astype(int)
    return atlas_np[ty, tx]


def desenhar(cubos, atlas_img, yaw, largura=150, altura=260, escala=7.0, pitch=10.0, com_base=True):
    """Prévia ortográfica do boneco com a armadura, vista de `yaw` graus (0 = de frente)."""
    atlas_np = np.asarray(atlas_img.convert("RGBA"))
    yaw_r, pitch_r = math.radians(yaw), math.radians(pitch)
    # a câmera gira em torno do boneco: de frente (yaw 0) ela está em -z olhando para +z; a tela tem x- à direita
    d = np.array([math.sin(yaw_r) * math.cos(pitch_r), -math.sin(pitch_r), math.cos(yaw_r) * math.cos(pitch_r)])
    direita = np.array([-math.cos(yaw_r), 0.0, math.sin(yaw_r)])
    cima = np.cross(direita, d)
    cima = cima / np.linalg.norm(cima)
    centro = np.array([0.0, 17.0, 0.0])
    ys, xs = np.mgrid[0:altura, 0:largura]
    sx = (xs - largura / 2) / escala
    sy = (altura / 2 - ys) / escala
    origem = centro - d * 60 + np.outer(sx.ravel(), direita) + np.outer(sy.ravel(), cima)
    n = origem.shape[0]
    melhor = np.full(n, np.inf)
    cor = np.zeros((n, 4), dtype=np.uint8)
    alvos = []
    if com_base:
        for o, s, tipo in CORPO_BASE:
            alvos.append({"o": o, "s": s, "r": None, "p": None, "f": {}, "m": None, "cor": PELE[tipo]})
    for c in cubos:
        alvos.append({**c, "cor": None})
    for a in alvos:
        lo = np.array(a["o"], dtype=float)
        hi = lo + np.array(a["s"], dtype=float)
        if a["r"]:
            piv = np.array(a["p"] if a["p"] else (lo + hi) / 2, dtype=float)
            R = rotacao(a["r"])
            o_local = (origem - piv) @ R + piv  # R^T aplicado às linhas
            d_local = np.tile(d @ R, (n, 1))
        else:
            o_local, d_local = origem, np.tile(d, (n, 1))
        t, eixo = _caixa_local(o_local, d_local, lo, hi)
        vale = np.isfinite(t) & (t < melhor)
        if not vale.any():
            continue
        idx = np.nonzero(vale)[0]
        pontos = o_local[idx] + d_local[idx] * t[idx][:, None]
        ex = eixo[idx]
        dl = d_local[idx]
        faces = np.empty(len(idx), dtype=object)
        faces[(ex == 0) & (dl[:, 0] > 0)] = "west"
        faces[(ex == 0) & (dl[:, 0] <= 0)] = "east"
        faces[(ex == 1) & (dl[:, 1] > 0)] = "down"
        faces[(ex == 1) & (dl[:, 1] <= 0)] = "up"
        faces[(ex == 2) & (dl[:, 2] > 0)] = "north"
        faces[(ex == 2) & (dl[:, 2] <= 0)] = "south"
        for f in FACES:
            sel = faces == f
            if not sel.any():
                continue
            if a["cor"]:
                px_ = np.tile(np.array([*a["cor"], 255], dtype=np.uint8), (sel.sum(), 1))
            else:
                px_ = _amostrar(f, pontos[sel], a, atlas_np, a["f"].get(f, a["m"]))
            ok = px_[:, 3] >= 8
            k = SOMBRA[f]
            alvo_i = idx[sel][ok]
            melhor[alvo_i] = t[idx][sel][ok]
            cor[alvo_i, 0] = (px_[ok, 0] * k).astype(np.uint8)
            cor[alvo_i, 1] = (px_[ok, 1] * k).astype(np.uint8)
            cor[alvo_i, 2] = (px_[ok, 2] * k).astype(np.uint8)
            cor[alvo_i, 3] = 255
    img = np.zeros((altura, largura, 4), dtype=np.uint8)
    img[...] = (34, 36, 52, 255)
    mask = np.isfinite(melhor).reshape(altura, largura)
    img[mask] = cor.reshape(altura, largura, 4)[mask]
    return Image.fromarray(img, "RGBA")
