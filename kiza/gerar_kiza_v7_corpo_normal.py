"""Kiza v7 (TESTE): corpo de Minecraft NORMAL (Steve) com o rosto em camadas.

Medidas do jogador padrão: cabeça 8x8x8, tronco 8x12x4, braços 4x12x4, pernas 4x12x4; 32 de altura. A roupa, o cabelo, as orelhas e a cauda são camadas
por cima desse corpo (como as camadas externas de uma skin). O rosto em camadas é o da v6 de teste, em 3 versões (variável KIZA_FACE):
  1 = rosto da v6 (olhos a 0,28/0,72 da largura, degradê suave); 2 = olhos mais afastados (0,24/0,76); 3 = como a 2 com a granulação do resto (bordas duras).
Uso: KIZA_FACE=1 python kiza/gerar_kiza_v7_corpo_normal.py   (grava kiza/saida_v7/rosto_1)
"""
from __future__ import annotations

import json
import math
import os
import random
import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter

sys.path.insert(0, str(Path(__file__).resolve().parent))
import render3d as r  # noqa: E402
from lib_kiza import Modelo, desenho, liso, misturar, moldura, rgb, vazio  # noqa: E402

FACE = os.environ.get("KIZA_FACE", "1")
PIXEL = FACE == "3"
EYE_CX = (0.28, 0.72) if FACE == "1" else (0.24, 0.76)
CAB = os.environ.get("KIZA_CAB", "")   # variações do FORMATO da cabeça (1 a 6); vazio = cabeça normal de 8x8x8
CABS = {
    "1": dict(esc=(1.0, 1.0, 1.0), queixo=False, nome="Cubo normal 8x8x8"),
    "2": dict(esc=(0.875, 0.875, 0.875), queixo=False, nome="Cubo menor (87%)"),
    "3": dict(esc=(1.0, 1.0, 1.0), queixo=True, nome="Cubo com queixo afinado"),
    "4": dict(esc=(0.9, 0.9, 0.9), queixo=True, nome="Menor (90%) com queixo afinado"),
    "5": dict(esc=(1.075, 0.9, 0.95), queixo=True, nome="Larga e baixa com queixo afinado"),
    "6": dict(esc=(0.925, 1.075, 0.925), queixo=True, nome="Oval (mais alta que larga) com queixo afinado"),
}
CFG = CABS.get(CAB, CABS["1"])
SAIDA = Path(__file__).resolve().parent / "saida_v7" / (f"cabeca_{CAB}" if CAB else f"rosto_{FACE}")
RES = Image.NEAREST if PIXEL else Image.LANCZOS
DENS_F = 4 if PIXEL else 10        # texels por unidade na face (o resto do modelo usa 2)
DENS_C = 6 if PIXEL else 12        # idem nas camadas do olho
SS = 4

CAB, CAB_S, CAB_D, CAB_PONTA = rgb("F1EDF5"), rgb("D8D5E5"), rgb("B9B7CD"), rgb("BFC4E8")
BRANCO, PELE, PELE_S = rgb("FFFFFF"), rgb("F8DAD7"), rgb("EFC3C3")
ROSA, ROSA_D = rgb("EBAFB5"), rgb("D58F9C")
AZ, AZ_D, AZ_L = rgb("78B9F5"), rgb("3974BA"), rgb("B9D8FF")
PRETO, PRETO_D, GRAF, PRATA = rgb("24232D"), rgb("17161E"), rgb("403E4B"), rgb("777584")
CILIO, PUPILA, SOBRA = rgb("2B2638"), rgb("1B2A5C"), (126, 120, 158)

M = Modelo("Kiza_Misuchi_v7_corpo_normal")
for nome, pai, pivo in [
    ("Kiza_Misuchi", None, (0, 0, 0)), ("Head", "Kiza_Misuchi", (0, 24, 0)), ("Hair", "Head", (0, 32, 0)), ("Ears", "Head", (0, 32, 0)), ("Face", "Head", (0, 27.5, -4)),
    ("Body", "Kiza_Misuchi", (0, 18, 0)), ("Skirt", "Body", (0, 13, 0)), ("Arms", "Kiza_Misuchi", (0, 22, 0)),
    ("Arm_Right", "Arms", (5, 22, 0)), ("Arm_Left", "Arms", (-5, 22, 0)), ("Legs", "Kiza_Misuchi", (0, 12, 0)), ("Leg_Right", "Legs", (2, 12, 0)), ("Leg_Left", "Legs", (-2, 12, 0)),
    ("Boot_Right", "Leg_Right", (2, 5, 0)), ("Boot_Left", "Leg_Left", (-2, 5, 0)), ("Tail", "Kiza_Misuchi", (0, 13, 2)),
]:
    M.grupo(nome, pai, pivo)
pele, preto, graf, prata = liso(PELE), liso(PRETO), liso(GRAF), liso(PRATA)


# ---------------------------------------------------------------------------- pintores
def pelo_p(y_alto, y_baixo, sem=1, y_topo=33.0, y_fim=8.0, listras=0.45):
    def p(w: int, h: int, f: str) -> Image.Image:
        im = Image.new("RGBA", (w, h), CAB + (255,))
        px = im.load()
        rnd = random.Random(sem * 97 + w * 13 + h)
        col = [rnd.uniform(-1, 1) for _ in range(w)]
        for y in range(h):
            yw = y_alto - (y + 0.5) / h * (y_alto - y_baixo)
            t = max(0.0, min(1.0, (y_topo - yw) / (y_topo - y_fim)))
            base = misturar(BRANCO, CAB, min(1, t / 0.35)) if t < 0.35 else misturar(CAB, CAB_PONTA, (t - 0.35) / 0.65)
            for x in range(w):
                k = col[x] * listras
                c = misturar(base, CAB_S if k < 0 else BRANCO, abs(k) * 0.28)
                px[x, y] = (misturar(c, CAB_S, 0.2) if f in ("up", "down") else c) + (255,)
        return im
    return p


def tecido(sem=0):
    def p(w, h, f):
        im = Image.new("RGBA", (w, h), PRETO + (255,))
        px = im.load()
        rnd = random.Random(sem * 31 + w * 7 + h)
        for y in range(h):
            for x in range(w):
                if rnd.random() < 0.05:
                    px[x, y] = GRAF + (255,)
        return im
    return p


JAQ = moldura(misturar(CAB, CAB_S, 0.3), CAB_D, None)
PREGA_A, PREGA_B = moldura(PRETO, GRAF, None), moldura(misturar(PRETO, GRAF, 0.3), GRAF, None)


def pele_cabeca(w, h, f):
    im = Image.new("RGBA", (w, h), PELE + (255,))
    if f in ("east", "west"):
        px = im.load()
        for y in range(h):
            for x in range(w):
                px[x, y] = misturar(PELE, PELE_S, 0.08) + (255,)
    return im


def fazer_pele_face(y_topo: float, y_base: float):
    """Pele da face do cubo que cobre a faixa de altura [y_base, y_topo]; blush e sombras ficam na altura certa do mundo."""
    ph = y_topo - y_base

    def pele_face(w: int, h: int, f: str) -> Image.Image:
        if f != "north":
            return pele_cabeca(w, h, f)
        W, H = w * SS, h * SS
        Y = lambda yw: (y_topo - yw) * H / ph      # altura do mundo -> pixel
        im = Image.new("RGBA", (W, H), PELE + (255,))
        if PIXEL:
            d0 = ImageDraw.Draw(im)
            d0.rectangle((0, 0, W, int(1.6 * H / ph)), fill=misturar(PELE, PELE_S, 0.5) + (255,))
            for cxf in EYE_CX:
                d0.rectangle((W * (cxf - 0.085), Y(26.56), W * (cxf + 0.085), Y(26.16)), fill=(250, 170, 186, 255))
            return im.resize((w, h), RES)
        sombra = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        sd = ImageDraw.Draw(sombra)
        for yy in range(int(3.0 * H / ph)):
            sd.line((0, yy, W, yy), fill=PELE_S + (int(120 * (1 - yy / (3.0 * H / ph)) ** 1.5),))
        for xx in range(int(W * 0.1)):
            a = int(70 * (1 - xx / (W * 0.1)))
            sd.line((xx, 0, xx, H), fill=PELE_S + (a,))
            sd.line((W - 1 - xx, 0, W - 1 - xx, H), fill=PELE_S + (a,))
        im.alpha_composite(sombra)
        for cxf in EYE_CX:
            bl = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            ImageDraw.Draw(bl).ellipse((W * (cxf - 0.09), Y(26.68), W * (cxf + 0.09), Y(26.04)), fill=(255, 140, 166, 72))
            im.alpha_composite(bl.filter(ImageFilter.GaussianBlur(W * 0.018)))
        return im.resize((w, h), Image.LANCZOS)
    return pele_face


def branco_do_olho(w: int, h: int, f: str) -> Image.Image:
    W, H = w * SS, h * SS
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    m = Image.new("L", (W, H), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, W - 1, H - 1), radius=int(H * 0.38), fill=255)
    base = Image.new("RGBA", (W, H), (250, 248, 252, 255))
    bd = ImageDraw.Draw(base)
    for yy in range(int(H * 0.45)):
        bd.line((0, yy, W, yy), fill=(176, 170, 196, int(120 * (1 - yy / (H * 0.45)))))
    im.paste(base, (0, 0), m)
    ImageDraw.Draw(im).line((int(H * 0.3), H - 1, W - int(H * 0.3), H - 1), fill=(120, 108, 140, 200), width=max(1, int(SS * 0.7)))
    return im.resize((w, h), RES)


def iris(w: int, h: int, f: str) -> Image.Image:
    W, H = w * SS, h * SS
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    m = Image.new("L", (W, H), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, W - 1, H - 1), radius=int(W * 0.28), fill=255)
    base = Image.new("RGBA", (W, H), AZ + (255,))
    bd = ImageDraw.Draw(base)
    for yy in range(H):
        t = yy / H
        cor = (AZ_D if t < 0.35 else AZ if t < 0.8 else AZ_L) if PIXEL else (misturar(AZ_D, AZ, min(1, t / 0.5)) if t < 0.5 else misturar(AZ, AZ_L, (t - 0.5) / 0.5 * 0.8))
        bd.line((0, yy, W, yy), fill=cor + (255,))
    im.paste(base, (0, 0), m)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, W - 1, H - 1), radius=int(W * 0.28), outline=AZ_D + (255,), width=max(1, int(SS * 0.9)))
    d.rounded_rectangle((W * 0.31, H * 0.2, W * 0.69, H * 0.82), radius=int(W * 0.14), fill=PUPILA + (255,))
    d.rectangle((W * 0.16, H * 0.14, W * 0.34, H * 0.34), fill=(255, 255, 255, 255))
    d.rectangle((W * 0.64, H * 0.62, W * 0.76, H * 0.74), fill=(255, 255, 255, 220))
    return im.resize((w, h), RES)


def barra(cor, fina_dir=True):
    def p(w: int, h: int, f: str) -> Image.Image:
        W, H = w * SS, h * SS
        im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(im).polygon([(0, 0), (W, H * 0.1), (W, H * (0.7 if fina_dir else 1.0)), (0, H)], fill=cor + (255,))
        return im.resize((w, h), RES)
    return p


def boca_pintor(w: int, h: int, f: str) -> Image.Image:
    W, H = w * SS, h * SS
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    cor, lw = (112, 78, 96, 255), max(SS, int(H * 0.13))
    for ini in (0.1, 0.5):
        d.line([(W * (ini + 0.4 * k / 20), H * (0.3 + 0.38 * math.sin(math.pi * k / 20))) for k in range(21)], fill=cor, width=lw)
    d.polygon([(W * 0.62, H * 0.52), (W * 0.74, H * 0.52), (W * 0.68, H * 0.95)], fill=(255, 255, 255, 255))
    return im.resize((w, h), RES)


# ---------------------------------------------------------------------------- cabeça 8x8x8 e rosto em camadas (placas finíssimas)
HB, HT, HX, HZ = 24.0, 32.0, 4.0, 4.0
if CFG["queixo"]:
    M.cubo("Head", "Head", (-HX, HB + 2.0, -HZ), (HX, HT, HZ), pele_cabeca, north=fazer_pele_face(HT, HB + 2.0)).densidade("north", DENS_F)
    M.cubo("Head_Jaw1", "Head", (-3.5, HB + 1.0, -HZ), (3.5, HB + 2.0, HZ - 0.4), pele_cabeca)
    M.cubo("Head_Jaw2", "Head", (-2.7, HB, -HZ), (2.7, HB + 1.0, HZ - 0.8), pele_cabeca)
else:
    M.cubo("Head", "Head", (-HX, HB, -HZ), (HX, HT, HZ), pele_cabeca, north=fazer_pele_face(HT, HB)).densidade("north", DENS_F)
FW = 2 * HX
fx = lambda f: -HX + f * FW
fy = lambda f: HT - f * FW
Z0 = -HZ
EY = fy(0.565)
EW, EH, IW, IH = 2.5, 1.12, 1.25, 1.08
for lado, cxf in (("L", EYE_CX[0]), ("R", EYE_CX[1])):
    sg = -1 if lado == "L" else 1
    cx = fx(cxf)
    M.cubo(f"Eye_White_{lado}", "Face", (cx - EW / 2, EY - EH / 2, Z0 - 0.05), (cx + EW / 2, EY + EH / 2, Z0), vazio(), north=branco_do_olho).densidade("north", DENS_C)
    M.cubo(f"Eye_Iris_{lado}", "Face", (cx - IW / 2 + sg * 0.04, EY - EH / 2 + 0.03, Z0 - 0.1), (cx + IW / 2 + sg * 0.04, EY + IH / 2 - 0.02, Z0 - 0.05), vazio(), north=iris).densidade("north", DENS_C)
    lash = M.cubo(f"Eye_Lash_{lado}", "Face", (cx - EW / 2 - 0.08, EY + EH / 2 - 0.08, Z0 - 0.15), (cx + EW / 2 + 0.1, EY + EH / 2 + 0.17, Z0 - 0.1), vazio(), north=barra(CILIO, fina_dir=(sg == -1))).densidade("north", DENS_C)
    lash.gira("z", sg * 5, (cx, EY + EH / 2, Z0))
    asa = M.cubo(f"Eye_Wing_{lado}", "Face", (cx + sg * (EW / 2 - 0.02), EY + EH / 2 + 0.02, Z0 - 0.15), (cx + sg * (EW / 2 + 0.42), EY + EH / 2 + 0.18, Z0 - 0.1), vazio(), north=barra(CILIO)).densidade("north", DENS_C)
    asa.gira("z", sg * 24, (cx + sg * (EW / 2 - 0.02), EY + EH / 2 + 0.1, Z0))
    brow = M.cubo(f"Brow_{lado}", "Face", (cx - 0.95, EY + EH / 2 + 0.45, Z0 - 0.1), (cx + 0.95, EY + EH / 2 + 0.6, Z0 - 0.05), vazio(), north=barra(SOBRA, fina_dir=(sg == 1))).densidade("north", DENS_C)
    brow.gira("z", sg * 5, (cx, EY + EH / 2 + 0.52, Z0))
M.cubo("Mouth", "Face", (-0.68, fy(0.80) - 0.28, Z0 - 0.06), (0.68, fy(0.80) + 0.28, Z0), vazio(), north=boca_pintor).densidade("north", DENS_C + 2)

# ---------------------------------------------------------------------------- cabelo: calota + mechas 3D (franja em poucas mechas grandes)
HR = "Hair"
M.cubo("Hair_Cap", HR, (-HX - 0.35, HT - 1.6, -HZ - 0.35), (HX + 0.35, HT + 0.5, HZ + 0.4), pelo_p(HT + 0.5, HT - 1.6, 1, listras=0.3))
M.cubo("Hair_Crown", HR, (-3.3, HT + 0.5, -3.2), (3.3, HT + 1.1, 3.3), pelo_p(HT + 1.1, HT + 0.5, 2, listras=0.3))
M.cubo("Hair_Back", HR, (-HX - 0.3, HB + 1.0, HZ - 0.25), (HX + 0.3, HT - 1.4, HZ + 0.8), pelo_p(HT - 1.4, HB + 1.0, 3, listras=0.3))
for lado, sg in (("R", 1), ("L", -1)):
    a, b = sorted((sg * (HX - 0.1), sg * (HX + 0.55)))
    M.cubo(f"Hair_Temple_{lado}", HR, (a, HB + 2.8, -2.2), (b, HT - 1.1, HZ - 0.2), pelo_p(HT - 1.1, HB + 2.8, 4 + sg, listras=0.3))


def mecha(nome, x, y_top, z, esp, segs, ang0, passo, desloc, sem):
    y = y_top
    for i, (hh, ww) in enumerate(segs):
        cx = x + desloc * i
        c = M.cubo(f"{nome}_{i}", HR, (cx - ww / 2, y - hh, z - esp / 2), (cx + ww / 2, y + 0.08, z + esp / 2), pelo_p(y, y - hh, sem + i))
        c.gira("z", ang0 + passo * i, (x, y_top, z))
        c.infla = 0.05
        y -= hh - 0.1


def segs(total, n, w0, wf):
    pesos = [1.0 - 0.18 * i for i in range(n)]
    s = sum(pesos)
    return [(total * p / s, w0 + (wf - w0) * (i + 0.5) / n) for i, p in enumerate(pesos)]


for i, (xv, comp, lg) in enumerate([(-3.1, 3.9, 2.0), (-1.55, 3.4, 1.9), (0.0, 2.8, 1.8), (1.55, 3.3, 1.9), (3.1, 4.0, 2.0)]):
    sg = 1 if xv >= 0 else -1
    mecha(f"Bang_{i}", xv, HT + 0.25, -HZ - 0.3 - (0.22 if i % 2 else 0.0), 0.9, segs(comp, 3, lg, 0.8), -sg * (3 + abs(xv) * 1.1) if xv else 0, -sg * 1.4, -sg * 0.1, 50 + i * 3)
for lado, sg in (("R", 1), ("L", -1)):
    mecha(f"Frame_{lado}", sg * (HX + 0.2), HT - 1.7, -2.6, 1.3, segs(7.6, 4, 1.6, 0.4), -sg * 3, -sg * 1.5, sg * 0.05, 80 + sg * 5)
    mecha(f"Side_{lado}", sg * (HX + 0.55), HT - 2.4, -0.2, 1.4, segs(8.4, 4, 1.7, 0.4), -sg * 4, -sg * 1.8, 0.0, 100 + sg * 5)
for i, (xv, comp, lg) in enumerate([(-2.9, 8.2, 2.1), (-1.45, 10.4, 2.2), (0.0, 11.8, 2.3), (1.45, 10.0, 2.2), (2.9, 7.8, 2.1)]):
    sg = 1 if xv >= 0 else -1
    mecha(f"Back_{i}", xv, HT - 1.5, HZ + 0.95 + (0.4 if i % 2 else 0.0), 1.1, segs(comp, 4, lg, 0.4), -sg * 1, -sg * 1.1, -sg * 0.08, 120 + i * 4)
M.cubo("Ahoge", HR, (-0.25, HT + 1.0, -1.3), (0.25, HT + 2.4, -0.8), pelo_p(HT + 2.4, HT + 1.0, 140)).gira("z", -10, (0, HT + 1.0, -1.05))
M.cubo("Clip_Cat", HR, (-3.5, HT - 1.4, -HZ - 0.85), (-2.4, HT - 0.3, -HZ - 0.8), vazio(), north=desenho(["W.....W", "WW...WW", "WWWWWWW", "WKWWWKW", "WWWPWWW", ".WWWWW."], {"W": BRANCO, "K": PRETO, "P": ROSA, ".": None}))

# ---------------------------------------------------------------------------- orelhas de raposa (base larga, 4 degraus, inclinação)
for lado, sg in (("R", 1), ("L", -1)):
    y = HT + 0.4
    for i, (w, d_, hh) in enumerate([(3.9, 2.6, 1.3), (3.1, 2.2, 1.25), (2.2, 1.7, 1.1), (1.1, 1.1, 0.9)]):
        cx = sg * (2.5 + 0.09 * i)

        def dentro(w_, h_, f, i=i):
            im = pelo_p(HT + 8, HT, 200 + i, y_topo=HT + 8.5, y_fim=HT + 0.2, listras=0.2)(w_, h_, f)
            if f == "north" and i < 3:
                px = im.load()
                for yy in range(h_):
                    for xx in range(w_):
                        mg = max(1, round(w_ * 0.2))
                        if mg <= xx < w_ - mg and not (i == 0 and yy / max(1, h_ - 1) < 0.15):
                            px[xx, yy] = misturar(ROSA, ROSA_D, 0.2 + 0.4 * (1 - yy / max(1, h_ - 1))) + (255,)
            return im
        c = M.cubo(f"Ear_{lado}_{i}", "Ears", (cx - w / 2, y, -0.4 - 0.1 * i - d_ / 2), (cx + w / 2, y + hh + 0.1, -0.4 - 0.1 * i + d_ / 2), pelo_p(y + hh, y, 150 + i, y_topo=HT + 8, y_fim=HT, listras=0.2), north=dentro)
        c.gira("z", -sg * (3 + 2.2 * i), (sg * 2.5, HT + 0.4, -0.4))
        c.infla = 0.06
        y += hh

# ---------------------------------------------------------------------------- corpo normal: tronco 8x12x4 (top preto) + jaqueta como camada externa
B = "Body"
M.cubo("Torso", B, (-4, 12, -2), (4, 24, 2), tecido(1))
M.cubo("Belt", B, (-4.15, 12.3, -2.15), (4.15, 13.1, 2.15), moldura(PRETO, PRETO_D))
M.cubo("Belt_Buckle", B, (-0.7, 12.35, -2.22), (0.7, 13.05, -2.16), prata)
M.cubo("Collar", B, (-2.0, 23.4, -2.2), (2.0, 24.2, 2.2), graf)
for lado, sg in (("R", 1), ("L", -1)):
    a, b = sorted((sg * 2.3, sg * 4.35))
    M.cubo(f"Jacket_Shoulder_{lado}", B, (a, 20.6, -2.4), (b, 24.3, 2.4), JAQ).infla = 0.05
    a, b = sorted((sg * 2.5, sg * 4.35))
    M.cubo(f"Jacket_Panel_{lado}", B, (a, 14.4, -2.55), (b, 20.8, -2.0), JAQ).infla = 0.04
    M.cubo(f"Jacket_Hem_{lado}", B, (a, 13.2, -2.65), (b, 14.6, -2.0), JAQ).infla = 0.04
M.cubo("Jacket_Back", B, (-4.2, 13.4, 2.0), (4.2, 23.8, 2.7), JAQ).infla = 0.05
M.cubo("Jacket_Back_Hem", B, (-4.4, 12.6, 2.1), (4.4, 13.7, 3.0), JAQ).infla = 0.04
M.cubo("Jacket_Hood", B, (-2.9, 22.6, 2.5), (2.9, 25.0, 3.9), JAQ).infla = 0.06
M.cubo("Backpack", B, (-1.7, 15.2, 2.9), (1.7, 19.8, 4.8), liso(CAB))

# ---------------------------------------------------------------------------- braços normais 4x12x4 + manga larga com punho
for lado, sg, grupo in (("R", 1, "Arm_Right"), ("L", -1, "Arm_Left")):
    def X(a, b, sg=sg):
        return tuple(sorted((sg * a, sg * b)))
    x0, x1 = X(4, 8)
    M.cubo(f"Arm_{lado}", grupo, (x0, 12, -2), (x1, 24, 2), pele)
    x0, x1 = X(3.95, 8.3)
    M.cubo(f"Sleeve_Upper_{lado}", grupo, (x0, 18.4, -2.35), (x1, 24.4, 2.35), JAQ).infla = 0.05
    x0, x1 = X(3.95, 8.45)
    M.cubo(f"Sleeve_Lower_{lado}", grupo, (x0, 14.4, -2.5), (x1, 18.6, 2.5), JAQ).infla = 0.05
    x0, x1 = X(3.95, 8.5)
    M.cubo(f"Cuff_{lado}", grupo, (x0, 13.9, -2.55), (x1, 14.9, 2.55), moldura(PRETO, GRAF, GRAF))

# ---------------------------------------------------------------------------- saia pregueada e short
for i in range(4):
    xv = -3.0 + i * 2.0
    for z0, sgz, nome in ((-2.35, -1, "F"), (2.35, 1, "B")):
        c = M.cubo(f"Pleat_{nome}_{i}", "Skirt", (xv - 1.15, 9.0, z0 - 0.4), (xv + 1.15, 13.2, z0 + 0.4), PREGA_A if i % 2 else PREGA_B)
        c.gira("x", sgz * 8, (xv, 13.1, z0))
for i in range(2):
    zv = -1.0 + i * 2.0
    for x0, sgx, nome in ((-4.35, -1, "L"), (4.35, 1, "R")):
        c = M.cubo(f"Pleat_{nome}_{i}", "Skirt", (x0 - 0.4, 9.0, zv - 1.15), (x0 + 0.4, 13.2, zv + 1.15), PREGA_A if i % 2 else PREGA_B)
        c.gira("z", -sgx * 8, (x0, 13.1, zv))
M.cubo("Skirt_Core", "Skirt", (-4.0, 9.6, -2.1), (4.0, 13.1, 2.1), liso(PRETO_D))
M.cubo("Hem_F", "Skirt", (-4.7, 8.7, -3.35), (4.7, 9.25, -2.9), liso(CAB))
M.cubo("Hem_B", "Skirt", (-4.7, 8.7, 2.9), (4.7, 9.25, 3.35), liso(CAB))
M.cubo("Hem_R", "Skirt", (4.65, 8.7, -2.9), (5.1, 9.25, 2.9), liso(CAB))
M.cubo("Hem_L", "Skirt", (-5.1, 8.7, -2.9), (-4.65, 9.25, 2.9), liso(CAB))

# ---------------------------------------------------------------------------- pernas normais 4x12x4 + meias até a coxa + botas
SOCK_BRANCA = desenho(["WWWWW", "WWWWW", "KKKKK"] * 4, {"W": CAB, "K": GRAF})   # listras mais finas: aparecem entre a saia e a bota
for lado, sg, grupo, gb in (("R", 1, "Leg_Right", "Boot_Right"), ("L", -1, "Leg_Left", "Boot_Left")):
    def X(a, b, sg=sg):
        return tuple(sorted((sg * a, sg * b)))
    x0, x1 = X(0, 4)
    M.cubo(f"Leg_{lado}", grupo, (x0, 0, -2), (x1, 12, 2), pele)
    meia = liso(misturar(PRETO, GRAF, 0.7)) if sg == 1 else SOCK_BRANCA
    M.cubo(f"Sock_{lado}", grupo, (x0, 5.0, -2), (x1, 12.3, 2), meia).infla = 0.15
    if sg == 1:
        xa, xb = X(1.1, 2.9)
        M.cubo("Sock_Heart", grupo, (xa, 8.6, -2.22), (xb, 10.4, -2.18), vazio(), north=desenho(["PP.PP", "PPPPP", ".PPP.", "..P.."], {"P": PRATA, ".": None}))
    M.cubo(f"Boot_Shaft_{lado}", gb, (x0, 0.9, -2), (x1, 5.0, 2), liso(PRETO)).infla = 0.28
    M.cubo(f"Boot_Cuff_{lado}", gb, (x0, 4.3, -2), (x1, 5.6, 2), moldura(GRAF, PRETO, PRATA)).infla = 0.45
    xa, xb = X(0.25, 3.75)
    M.cubo(f"Boot_Toe_{lado}", gb, (xa, 0.9, -3.1), (xb, 3.0, -1.9), liso(PRETO))
    xa, xb = X(-0.2, 4.2)
    M.cubo(f"Boot_Sole_{lado}", gb, (xa, 0, -3.3), (xb, 0.95, 2.3), moldura(CAB_S, CAB_D, GRAF))

# ---------------------------------------------------------------------------- cauda: curva contínua de segmentos grandes sobrepostos
P0, P1, P2 = (13.0, 2.4), (5.2, 8.6), (12.8, 13.4)


def bez(t):
    y = (1 - t) ** 2 * P0[0] + 2 * (1 - t) * t * P1[0] + t ** 2 * P2[0]
    z = (1 - t) ** 2 * P0[1] + 2 * (1 - t) * t * P1[1] + t ** 2 * P2[1]
    dy = 2 * (1 - t) * (P1[0] - P0[0]) + 2 * t * (P2[0] - P1[0])
    dz = 2 * (1 - t) * (P1[1] - P0[1]) + 2 * t * (P2[1] - P1[1])
    return y, z, math.degrees(math.atan2(-dy, dz))


N_CAUDA = 13
pts = [bez(i / (N_CAUDA - 1)) for i in range(N_CAUDA)]
rnd = random.Random(7)
for i, (yc, zc, ang_i) in enumerate(pts):
    t = i / (N_CAUDA - 1)
    raio = 0.9 + 2.1 * (math.sin(math.pi * (0.1 + 0.8 * t)) ** 0.9) * (1 - 0.28 * t ** 2)
    prox, ant = pts[min(i + 1, N_CAUDA - 1)], pts[max(i - 1, 0)]
    comp = max(2.4, math.hypot(prox[0] - ant[0], prox[1] - ant[1]) / 2 * 3.1)
    cx_i = -0.5 * math.sin(math.pi * t)
    c = M.cubo(f"Tail_{i}", "Tail", (cx_i - raio, yc - raio * 0.95, zc - comp / 2), (cx_i + raio, yc + raio * 0.95, zc + comp / 2), pelo_p(yc + raio, yc - raio, 300 + i, y_topo=17, y_fim=5, listras=0.3))
    c.gira("x", ang_i, (cx_i, yc, zc))
    c.infla = 0.1
    if i % 2 == 1 and 1 <= i <= N_CAUDA - 3:
        for lado_t in (1, -1):
            tam = raio * rnd.uniform(0.6, 0.8)
            off = raio * 0.92
            tufo = M.cubo(f"Tail_Tuft_{i}_{'u' if lado_t == 1 else 'd'}", "Tail", (cx_i - tam * 0.6, yc + lado_t * off - tam / 2, zc - tam), (cx_i + tam * 0.6, yc + lado_t * off + tam / 2, zc + tam), pelo_p(yc + off + tam, yc - off - tam, 400 + i * 3 + lado_t, y_topo=17, y_fim=5, listras=0.3))
            tufo.gira("x", ang_i + lado_t * rnd.uniform(14, 24), (cx_i, yc + lado_t * off, zc))
            tufo.infla = 0.08
yf, zf, ang_f = pts[-1]
M.cubo("Tail_Tip", "Tail", (-0.9, yf - 1.0, zf - 0.4), (0.9, yf + 1.0, zf + 2.4), liso(BRANCO)).gira("x", ang_f, (0, yf, zf))


def escalar_cabeca(sx: float, sy: float, sz: float, grupos=("Head", "Hair", "Ears", "Face")) -> None:
    def pt(p):
        return (p[0] * sx, HB + (p[1] - HB) * sy, p[2] * sz)
    for c in M.cubos:
        if c.grupo in grupos:
            c.a, c.b = pt(c.a), pt(c.b)
            if c.pivo is not None:
                c.pivo = pt(c.pivo)


if CAB:
    escalar_cabeca(*CFG["esc"])


# ---------------------------------------------------------------------------- saída
def limpar(im: Image.Image, m: int = 14) -> Image.Image:
    bg = im.getpixel((0, 0))
    diff = ImageChops.difference(im.convert("RGBA"), Image.new("RGBA", im.size, bg)).convert("L").point(lambda v: 255 if v > 3 else 0)
    px, dp = im.load(), diff.load()
    for y in range(im.height):
        for x in range(im.width):
            if dp[x, y] == 0:
                px[x, y] = (0, 0, 0, 0)
    bb = diff.getbbox()
    return im.crop((max(0, bb[0] - m), max(0, bb[1] - m), min(im.width, bb[2] + m), min(im.height, bb[3] + m)))


def main() -> None:
    SAIDA.mkdir(parents=True, exist_ok=True)
    atlas = M.montar_atlas(512)
    atlas.save(SAIDA / f"kiza_v7_rosto_{FACE}.png")
    (SAIDA / f"Kiza_Misuchi_v7_rosto_{FACE}.bbmodel").write_text(json.dumps(M.bbmodel(), ensure_ascii=False), encoding="utf-8")
    FUNDO = (255, 0, 255, 255)
    alvo = (0, 18.5, 0)
    for az, el, d, suf in ((0, -3, 118, "frente"), (35, 6, 118, "tq"), (90, 4, 118, "lado"), (180, 8, 120, "costas")):
        limpar(r.renderizar(M, r.camera(az, el, d, alvo), alvo, 560, 980, 27, FUNDO)).save(SAIDA / f"v7_{suf}.png")
    ra = (0, HB + 4.2 * CFG["esc"][1], 0)
    for az, el, suf in ((0, 0, "rosto_frente"), (28, 4, "rosto_tq")):
        limpar(r.renderizar(M, r.camera(az, el, 44, ra), ra, 720, 720, 15, FUNDO), 10).save(SAIDA / f"v7_{suf}.png")
    print(f"ok rosto {FACE}: {len(M.cubos)} cubos")


if __name__ == "__main__":
    main()
