"""Kiza Misuchi, versão 4: silhueta de anime em vez de "bloco com cabelo".

O que muda em relação à versão 3 (por quê):
  * cabeça arredondada (coroa em degraus, queixo em V, bochechas) em vez de um cubo;
  * rosto pintado em UMA placa fina de alta densidade (10 texels por unidade, com antialias): olhos de anime com cílio e brilho, sem peças em relevo
    (eram elas que davam o ar de "olho esbugalhado");
  * cabelo em mechas finas que afinam e curvam (franja repartida, mechas laterais que emolduram, costas em leque), em vez de placas;
  * corpo com ombro estreito, cintura marcada, quadril e pernas longas com coxa que afina até o joelho; roupa mais limpa (menos fivelas e tiras).
Uso: python kiza/gerar_kiza_v4.py   (grava kiza/saida_v4: Kiza_Misuchi_v4.bbmodel, kiza_v4.png e as prévias)
"""
from __future__ import annotations

import json
import math
import random
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, str(Path(__file__).resolve().parent))
import render3d as r  # noqa: E402
from lib_kiza import Modelo, desenho, fibras, liso, misturar, moldura, rgb, vazio  # noqa: E402

SAIDA = Path(__file__).resolve().parent / "saida_v4"

# ---------------------------------------------------------------------------- paleta (a da ficha)
CAB, CAB_S, CAB_D = rgb("F1EDF5"), rgb("D8D5E5"), rgb("B9B7CD")
BRANCO, PELE, PELE_S = rgb("FFFFFF"), rgb("F8DAD7"), rgb("EFC3C3")
ROSA, ROSA_D = rgb("EBAFB5"), rgb("D58F9C")
AZ, AZ_D, AZ_L = rgb("78B9F5"), rgb("3974BA"), rgb("B9D8FF")
PRETO, PRETO_D, GRAF, PRATA = rgb("24232D"), rgb("17161E"), rgb("403E4B"), rgb("777584")
CILIO, BOCA, SOBRANC, PUPILA = rgb("2B2638"), rgb("B06A76"), rgb("A9A4C0"), rgb("1B2A5C")

M = Modelo("Kiza_Misuchi_v4")
for nome, pai, pivo in [
    ("Kiza_Misuchi", None, (0, 0, 0)), ("Head", "Kiza_Misuchi", (0, 26.4, 0)), ("Face", "Head", (0, 30, -4)), ("Hair", "Head", (0, 34.6, 0)),
    ("Ears", "Head", (0, 34.6, 0)), ("Body", "Kiza_Misuchi", (0, 18, 0)), ("Arms", "Kiza_Misuchi", (0, 25, 0)),
    ("Arm_Right", "Arms", (3.4, 24.6, 0)), ("Arm_Left", "Arms", (-3.4, 24.6, 0)), ("Hand_Right", "Arm_Right", (4.2, 13.8, 0)), ("Hand_Left", "Arm_Left", (-4.2, 13.8, 0)),
    ("Legs", "Kiza_Misuchi", (0, 16.5, 0)), ("Leg_Right", "Legs", (1.8, 16.0, 0)), ("Leg_Left", "Legs", (-1.8, 16.0, 0)),
    ("Boot_Right", "Leg_Right", (1.8, 6, 0)), ("Boot_Left", "Leg_Left", (-1.8, 6, 0)), ("Tail", "Kiza_Misuchi", (0, 17.5, 2.6)),
]:
    M.grupo(nome, pai, pivo)

pele, preto, graf, prata = liso(PELE), liso(PRETO), liso(GRAF), liso(PRATA)


def cabelo(semente: int, grad: float = 0.55, forca: float = 1.0):
    return fibras(misturar(CAB, CAB_S, 0.3), CAB_S, CAB_D, BRANCO, semente, grad, forca)


def pelo(semente: int, grad: float = 0.35, forca: float = 1.0):
    return fibras(CAB, CAB_S, CAB_D, BRANCO, semente, grad, forca, largura_max=3)


def par(nome, gr, gl, a, b, padrao=None, **faces):
    c = M.cubo(nome + "_R", gr, a, b, padrao, **faces)
    return c, M.espelhar(c, nome + "_L", gl)


# ---------------------------------------------------------------------------- rosto (uma placa só, 10 texels por unidade, com antialias)
FW, FH = 7.4, 5.9      # placa do rosto em unidades
DENS_ROSTO = 10
SS = 4                 # super-amostragem


def rosto_pintor(w: int, h: int, f: str) -> Image.Image:
    if f != "north":
        return Image.new("RGBA", (w, h), PELE + (255,))
    W, H = w * SS, h * SS
    im = Image.new("RGBA", (W, H), PELE + (255,))
    d = ImageDraw.Draw(im, "RGBA")
    u = W / FW  # pixels (super-amostrados) por unidade

    def e(x, y):  # unidades (x para a direita, y para baixo, a partir do canto esquerdo e de cima da placa) -> pixels
        return (x * u, y * u)

    # sombra suave nas laterais e embaixo (dá volume ao rosto)
    sombra = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sombra)
    sd.rectangle((0, 0, W, H), outline=PELE_S + (90,), width=int(u * 0.35))
    sombra = sombra.filter(ImageFilter.GaussianBlur(u * 0.35))
    im.alpha_composite(sombra)
    d = ImageDraw.Draw(im, "RGBA")
    for lado, cx in ((-1, 1.85), (1, 5.55)):  # olho esquerdo (na imagem) e direito
        ex, ey = cx, 2.55
        ew, eh = 1.9, 1.8
        # esclera clara no formato de amêndoa
        pts = []
        for k in range(0, 41):
            t = k / 40
            xx = ex - ew / 2 + ew * t
            alto = math.sin(math.pi * t) ** 0.75
            # canto externo um pouco mais alto
            yy = ey - eh / 2 + (1 - alto) * eh * 0.45 - (t if lado == 1 else 1 - t) * 0.18
            pts.append(e(xx, yy))
        for k in range(40, -1, -1):
            t = k / 40
            xx = ex - ew / 2 + ew * t
            baixo = math.sin(math.pi * t) ** 0.9
            yy = ey + eh * 0.22 + baixo * eh * 0.5
            pts.append(e(xx, yy))
        d.polygon(pts, fill=(250, 246, 250, 255))
        # íris: elipse grande cortada pela pálpebra, degradê do azul-escuro (cima) ao claro (baixo)
        ir = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        idr = ImageDraw.Draw(ir)
        icx, icy = ex + lado * 0.04, ey + 0.1
        irx, iry = 0.88, 1.02
        for yy in range(int((icy - iry) * u), int((icy + iry) * u) + 1):
            t = (yy / u - (icy - iry)) / (2 * iry)
            cor = misturar(AZ_D, AZ, min(1, t / 0.55)) if t < 0.55 else misturar(AZ, AZ_L, (t - 0.55) / 0.45 * 0.9)
            idr.line((0, yy, W, yy), fill=cor + (255,))
        mascara = Image.new("L", (W, H), 0)
        ImageDraw.Draw(mascara).ellipse((*e(icx - irx, icy - iry), *e(icx + irx, icy + iry)), fill=255)
        # recorta pela amêndoa
        am = Image.new("L", (W, H), 0)
        ImageDraw.Draw(am).polygon(pts, fill=255)
        from PIL import ImageChops
        mascara = ImageChops.multiply(mascara, am)
        im.paste(ir, (0, 0), mascara)
        d = ImageDraw.Draw(im, "RGBA")
        # anel escuro na borda da íris e pupila
        d.ellipse((*e(icx - irx, icy - iry), *e(icx + irx, icy + iry)), outline=AZ_D + (170,), width=int(u * 0.08))
        d.ellipse((*e(icx - 0.3, icy - 0.5), *e(icx + 0.3, icy + 0.5)), fill=PUPILA + (255,))
        # brilhos: um grande em cima (do lado de dentro) e um pequeno embaixo
        d.ellipse((*e(icx - lado * 0.5 - 0.22, icy - 0.78), *e(icx - lado * 0.5 + 0.22, icy - 0.34)), fill=(255, 255, 255, 255))
        d.ellipse((*e(icx + lado * 0.32 - 0.1, icy + 0.42), *e(icx + lado * 0.32 + 0.1, icy + 0.62)), fill=(255, 255, 255, 235))
        # cílio superior: linha grossa na curva de cima com a asinha no canto externo
        topo = pts[:41]
        d.line(topo, fill=CILIO + (255,), width=int(u * 0.2))
        ext = topo[-1] if lado == 1 else topo[0]
        dirx = 1 if lado == 1 else -1
        d.line([ext, (ext[0] + dirx * u * 0.38, ext[1] - u * 0.26)], fill=CILIO + (255,), width=int(u * 0.16))
        # pálpebra dobrada (linha fina acima) e cílio inferior bem suave
        d.line([(x, y - u * 0.2) for x, y in topo[6:35]], fill=(176, 130, 146, 120), width=int(u * 0.06))
        base = pts[41:]
        d.line(base[8:34], fill=(120, 100, 128, 110), width=int(u * 0.05))
        # sobrancelha fina, clara e inclinada
        bx0, bx1 = ex - 0.95, ex + 0.95
        by = ey - 1.45 + (0.06 if lado == 1 else 0.0)
        d.line([e(bx0, by + lado * 0.12 * -1 + 0.1), e((bx0 + bx1) / 2, by - 0.1), e(bx1, by + lado * 0.1 + 0.05)], fill=SOBRANC + (230,), width=int(u * 0.11))
        # blush suave embaixo do olho
        bl = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(bl).ellipse((*e(ex - 0.9, ey + 1.3), *e(ex + 0.9, ey + 2.0)), fill=(244, 146, 168, 105))
        bl = bl.filter(ImageFilter.GaussianBlur(u * 0.18))
        im.alpha_composite(bl)
        d = ImageDraw.Draw(im, "RGBA")
    # nariz mínimo e boca pequena com um dentinho (kitsune)
    d.ellipse((*e(3.62, 3.72), *e(3.78, 3.86)), fill=ROSA_D + (200,))
    d.line([e(3.2, 4.72), e(3.55, 4.86), e(3.95, 4.84), e(4.25, 4.66)], fill=BOCA + (255,), width=int(u * 0.1))
    d.polygon([e(3.98, 4.84), e(4.2, 4.7), e(4.1, 5.06)], fill=(255, 255, 255, 255))
    im = im.resize((w, h), Image.LANCZOS)
    return im


# ---------------------------------------------------------------------------- cabeça arredondada (um pouco mais estreita: o rosto fica delicado)
HB = 26.4
HT = HB + 8.0
H, HR, F = "Head", "Hair", "Face"
M.cubo("Head_Top", H, (-3.6, HT - 2.3, -3.7), (3.6, HT, 3.7), pele)
M.cubo("Head_Mid", H, (-3.8, HB + 2.0, -3.85), (3.8, HT - 2.3, 3.85), pele)
M.cubo("Head_Low", H, (-3.4, HB + 0.7, -3.6), (3.4, HB + 2.0, 3.6), pele)
M.cubo("Head_Chin", H, (-2.0, HB, -3.3), (2.0, HB + 0.7, 3.1), pele)
par("Cheek", H, H, (2.3, HB + 0.9, -3.95), (3.65, HB + 2.9, -3.6), pele)
M.cubo("Neck", H, (-0.85, HB - 1.7, -0.95), (0.85, HB + 0.3, 0.95), pele)
M.cubo("Face_Plate", F, (-FW / 2, HB + 0.5, -4.0), (FW / 2, HB + 0.5 + FH, -3.94), vazio(), north=rosto_pintor).densidade("north", DENS_ROSTO)


# ---------------------------------------------------------------------------- cabelo em mechas que afinam e curvam
def mecha(nome: str, x: float, y: float, z: float, ang0: float, curva: float, comp: float, w0: float, w1: float, esp: float, pint, n: int = 3, plano: str = "z") -> None:
    """Mecha: n cubos em fila que afinam de w0 a w1 e vão curvando (`curva` graus por segmento). `ang0`: 0 = para baixo; positivo = para o lado -X."""
    ang = ang0
    px, py = x, y
    seg = comp / n
    for i in range(n):
        w = w0 + (w1 - w0) * (i + 0.5) / n
        rad = math.radians(ang)
        cx, cy = px - math.sin(rad) * seg / 2, py - math.cos(rad) * seg / 2
        c = M.cubo(f"{nome}_{i}", HR, (cx - w / 2, cy - seg / 2 - 0.1, z - esp / 2), (cx + w / 2, cy + seg / 2 + 0.1, z + esp / 2), pint)
        c.gira(plano, ang, (cx, cy, z))
        px, py = px - math.sin(rad) * seg, py - math.cos(rad) * seg
        ang += curva


# cabelo mais claro (a ficha é branco-prateado): base quase branca e sombra lavanda bem suave
def cabelo(semente: int, grad: float = 0.55, forca: float = 1.0):
    return fibras(CAB, misturar(CAB, CAB_S, 0.55), CAB_S, BRANCO, semente, grad, forca)


# coroa e calota (cobrem o topo e a nuca sem formar degraus pesados)
M.cubo("Hair_Crown_1", HR, (-4.05, HT - 0.7, -4.0), (4.05, HT + 0.45, 4.05), cabelo(1, 1.0))
M.cubo("Hair_Crown_2", HR, (-3.1, HT + 0.45, -3.0), (3.1, HT + 1.0, 3.3), cabelo(2, 1.0))
M.cubo("Hair_Cap_Back", HR, (-4.1, HB + 2.8, 3.55), (4.1, HT + 0.2, 4.45), cabelo(8, 0.9))
par("Hair_Temple", HR, HR, (3.65, HB + 3.6, -3.0), (4.15, HT + 0.1, 3.8), cabelo(4, 0.5))
M.cubo("Bang_Base", HR, (-3.9, HT - 1.4, -4.2), (3.9, HT + 0.2, -3.6), cabelo(5, 0.7))
# cabelo em "cartões" finos pintados com a silhueta das mechas (afinam em ponta e curvam): é isso que tira o ar quadrado do cabelo
def cartao_cabelo(semente: int, mechas: list[tuple[float, float, float, float, float]], largura_u: float, altura_u: float, dens: int = 8):
    """`mechas`: (x no topo 0..1, comprimento 0..1, largura 0..1 da peça, balanço lateral -1..1, curva da ponta -1..1). Alfa fora das mechas."""
    def p(w: int, h: int, f: str) -> Image.Image:
        SSc = 4
        W, H = w * SSc, h * SSc
        im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        rnd = random.Random(semente)
        for k, (xt, comp, lg, bal, curva) in enumerate(mechas):
            passos = 40
            esq, dir_ = [], []
            for i in range(passos + 1):
                t = i / passos
                cx = (xt + bal * (t ** 1.6) * 0.12 + curva * (t ** 3) * 0.08) * W
                perfil = 1.0 if t < 0.5 else (1 - ((t - 0.5) / 0.5) ** 1.3) ** 0.9   # largura cheia até o meio e depois afina até a ponta
                larg = lg * 1.7 * W * perfil * (1 + 0.12 * math.sin(math.pi * t))
                y = t * comp * H
                esq.append((cx - larg / 2, y))
                dir_.append((cx + larg / 2, y))
            poly = esq + dir_[::-1]
            # degradê vertical: raiz mais sombria, miolo claro, ponta quase branca
            mech = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            md = ImageDraw.Draw(mech)
            for yy in range(int(comp * H) + 1):
                t = yy / max(1, comp * H)
                cor = misturar(CAB_S, CAB, min(1, t / 0.3)) if t < 0.3 else misturar(CAB, BRANCO, (t - 0.3) / 0.7 * 0.55)
                md.line((0, yy, W, yy), fill=cor + (255,))
            mascara = Image.new("L", (W, H), 0)
            ImageDraw.Draw(mascara).polygon(poly, fill=255)
            im.paste(mech, (0, 0), mascara)
            d = ImageDraw.Draw(im, "RGBA")
            # sombra na borda esquerda e fio de luz no meio da mecha
            d.line(esq[: int(passos * 0.92)], fill=CAB_D + (150,), width=max(1, int(SSc * 1.2)))
            centro = [((a_[0] + b_[0]) / 2 + rnd.uniform(-0.4, 0.4), a_[1]) for a_, b_ in zip(esq, dir_)]
            d.line(centro[3: int(passos * 0.8)], fill=BRANCO + (190,), width=max(1, int(SSc * 0.9)))
        return im.resize((w, h), Image.LANCZOS)
    return p


def cartao(nome: str, a, b, mechas, semente: int, dens: int = 8, faces=("north", "south"), gira=None):
    px, py, pz = a
    qx, qy, qz = b
    kw = {f: cartao_cabelo(semente + i, mechas, abs(qx - px), abs(qy - py), dens) for i, f in enumerate(faces)}
    c = M.cubo(nome, HR, a, b, cabelo(semente, 0.3), **kw)
    for f in faces:
        c.densidade(f, dens)
    if gira:
        c.gira(*gira)
    return c


# franja repartida: dois cartões (um por cima do outro, com mechas em posições diferentes) para dar profundidade
fr1 = [(0.07, 0.95, 0.20, -0.9, -0.6), (0.20, 0.82, 0.19, -0.7, -0.5), (0.33, 0.62, 0.17, -0.5, -0.3), (0.45, 0.48, 0.14, -0.2, 0.0),
       (0.55, 0.48, 0.14, 0.2, 0.0), (0.67, 0.62, 0.17, 0.5, 0.3), (0.80, 0.82, 0.19, 0.7, 0.5), (0.93, 0.95, 0.20, 0.9, 0.6)]
fr2 = [(0.13, 0.78, 0.18, -0.6, -0.4), (0.27, 0.66, 0.16, -0.4, -0.2), (0.40, 0.5, 0.14, -0.2, 0.0), (0.6, 0.5, 0.14, 0.2, 0.0), (0.73, 0.66, 0.16, 0.4, 0.2), (0.87, 0.78, 0.18, 0.6, 0.4)]
cartao("Bangs_A", (-4.15, HT - 4.9, -4.5), (4.15, HT + 0.3, -4.4), fr1, 50, 9, ("north", "south"))
cartao("Bangs_B", (-3.9, HT - 3.7, -4.28), (3.9, HT + 0.3, -4.2), fr2, 70, 9, ("north", "south"))
# mechas laterais que emolduram o rosto: planos na lateral, levemente abertos para a frente
lat = [(0.18, 1.0, 0.26, 0.6, 0.4), (0.42, 0.9, 0.24, 0.3, 0.2), (0.66, 0.78, 0.22, 0.0, 0.0), (0.88, 0.62, 0.2, -0.2, -0.2)]
for lado, sg in (("R", 1), ("L", -1)):
    xa, xb = sorted((sg * 4.05, sg * 4.15))
    c = cartao(f"Side_{lado}", (xa, HT - 13.2, -4.6), (xb, HT - 0.4, 0.9), lat, 90 + sg, 8, ("east", "west"))
    c.gira("y", -sg * 8, (sg * 4.1, HT - 6, -1.8))
    xa, xb = sorted((sg * 3.5, sg * 3.6))
    c = cartao(f"Side_In_{lado}", (xa, HT - 9.0, -4.55), (xb, HT - 1.2, -3.2), lat[1:], 110 + sg, 8, ("east", "west"))
    c.gira("y", sg * 16, (sg * 3.55, HT - 4, -3.9))
# costas: três camadas de cartões com mechas longas que afinam em ponta
leque1 = [(0.1, 1.0, 0.20, 0.4, 0.3), (0.28, 0.9, 0.2, 0.2, 0.2), (0.46, 0.96, 0.2, 0.0, 0.0), (0.64, 0.9, 0.2, -0.2, -0.2), (0.82, 1.0, 0.2, -0.4, -0.3)]
leque2 = [(0.19, 0.82, 0.22, 0.3, 0.2), (0.37, 0.74, 0.2, 0.1, 0.1), (0.55, 0.78, 0.2, -0.1, -0.1), (0.73, 0.74, 0.22, -0.3, -0.2), (0.9, 0.82, 0.2, -0.4, -0.3)]
leque3 = [(0.24, 0.66, 0.24, 0.2, 0.1), (0.5, 0.6, 0.26, 0.0, 0.0), (0.76, 0.66, 0.24, -0.2, -0.1)]
M.cubo("Hair_Back_Mass", HR, (-3.6, 19.5, 3.9), (3.6, HT - 0.4, 4.55), cabelo(9, 0.5))
cartao("Back_1", (-3.9, 15.0, 4.6), (3.9, HT - 0.4, 4.7), leque1, 10, 8)
cartao("Back_2", (-3.7, 17.5, 4.85), (3.7, HT - 0.8, 4.95), leque2, 20, 8)
cartao("Back_3", (-3.4, 20.5, 5.1), (3.4, HT - 1.4, 5.2), leque3, 30, 8)
M.cubo("Ahoge", HR, (-0.25, HT + 1.0, -0.35), (0.25, HT + 2.5, 0.35), cabelo(90, 1.0)).gira("z", -10, (0, HT + 1.0, 0))
M.cubo("Ahoge_Curl", HR, (0.1, HT + 2.3, -0.3), (0.95, HT + 2.8, 0.3), cabelo(91, 1.0))
M.cubo("Clip_X", HR, (2.2, HT - 2.1, -4.5), (3.5, HT - 0.9, -4.44), vazio(), north=desenho(["K...K", ".K.K.", "..K..", ".K.K.", "K...K"], {"K": PRETO, ".": None}))
M.cubo("Clip_Cat", HR, (-3.7, HT - 2.0, -4.52), (-2.6, HT - 0.9, -4.46), vazio(), north=desenho(["W.....W", "WW...WW", "WWWWWWW", "WKWWWKW", "WWWPWWW", ".WWWWW."], {"W": BRANCO, "K": PRETO, "P": ROSA, ".": None}))

# orelhas de raposa
E = "Ears"
ORELHA = [(3.2, 3.2, HT - 0.1, HT + 1.9), (2.7, 2.7, HT + 1.9, HT + 3.7), (2.0, 2.0, HT + 3.7, HT + 5.1), (1.2, 1.2, HT + 5.1, HT + 6.1)]


def orelha_frente(rim, cobertura):
    def p(w, h, f):
        im = Image.new("RGBA", (w, h), CAB + (255,))
        px = im.load()
        for y in range(h):
            for x in range(w):
                margem = max(1, w // 4) if rim else 0
                if x < margem or x >= w - margem or cobertura <= 0 or y / max(1, h - 1) < 1 - cobertura:
                    continue
                t = y / max(1, h - 1)
                px[x, y] = misturar(ROSA, ROSA_D, 0.55 * (1 - t) if t < 0.5 else 0.2) + (255,)
        return im
    return p


XC = 2.6
for i, (w, d, y0, y1) in enumerate(ORELHA):
    c = M.cubo(f"Ear_R_{i}", E, (XC - w / 2, y0, -d / 2 - 0.1), (XC + w / 2, y1, d / 2 - 0.1), pelo(100 + i, 0.3), north=orelha_frente(i < 2, 0.6 if i == 0 else 0.0))
    c.gira("z", -9, (XC, HT - 0.1, 0))
    M.espelhar(c, f"Ear_L_{i}", E)

# ---------------------------------------------------------------------------- corpo: ombro estreito, cintura marcada, quadril
B = "Body"


def tecido(semente=0, costuras=True):
    def p(w, h, f):
        im = Image.new("RGBA", (w, h), PRETO + (255,))
        px = im.load()
        if f in ("up", "down") or not costuras:
            return im
        rnd = random.Random(semente * 31 + w * 7 + h)
        for y in range(h):
            if w >= 8:
                px[w // 2, y] = GRAF + (255,)
        for y in range(h):
            for x in range(w):
                if rnd.random() < 0.04:
                    px[x, y] = GRAF + (255,)
        return im
    return p


M.cubo("Torso_Hips", B, (-3.2, 16.6, -1.95), (3.2, 18.8, 1.95), tecido(1))          # quadril mais largo que a cintura
M.cubo("Torso_Waist", B, (-2.0, 18.8, -1.25), (2.0, 21.2, 1.25), tecido(2))         # cintura fina
M.cubo("Torso_Chest", B, (-2.8, 21.2, -1.75), (2.8, 24.9, 1.7), tecido(3))
M.cubo("Torso_Shoulders", B, (-3.15, 23.6, -1.55), (3.15, 25.3, 1.5), tecido(4))     # ombros
M.cubo("Choker", B, (-1.15, 25.2, -1.25), (1.15, 26.1, 1.25), graf)
M.cubo("Choker_Buckle", B, (-0.4, 25.35, -1.31), (0.4, 25.95, -1.25), prata)
M.cubo("Belt", B, (-2.25, 18.5, -1.7), (2.25, 19.2, 1.7), moldura(PRETO, PRETO_D))
M.cubo("Belt_Buckle", B, (-0.6, 18.55, -1.77), (0.6, 19.15, -1.71), prata)
M.cubo("Shorts", B, (-3.3, 15.9, -2.1), (3.3, 17.8, 2.1), tecido(5))
M.cubo("Shorts_Hem", B, (-3.45, 15.9, -2.2), (3.45, 16.4, 2.2), moldura(PRETO, GRAF))
# jaqueta branca curta e aberta: fina, só emoldura o corpo (a cintura aparece)
par("Jacket_Shoulder", B, B, (2.2, 23.4, -1.8), (3.5, 25.1, 1.8), pelo(120, 0.4, 0.8))
M.cubo("Jacket_Back", B, (-2.7, 19.6, 1.7), (2.7, 24.6, 2.25), pelo(121, 0.45, 0.8))
M.cubo("Jacket_Hem_Back", B, (-3.0, 18.6, 1.85), (3.0, 19.8, 2.5), pelo(122, 0.6, 0.9))
par("Jacket_Panel", B, B, (2.0, 21.6, -2.0), (3.0, 23.6, -1.7), pelo(123, 0.45, 0.8))
M.cubo("Jacket_Hood", B, (-2.0, 23.6, 2.1), (2.0, 25.5, 2.7), pelo(131, 0.4, 0.8))
M.cubo("Backpack", B, (-1.4, 18.6, 2.5), (1.4, 21.6, 4.0), liso(CAB))

# braços finos, só uma manga curta e leve; antebraço à mostra
for lado, sg, grupo, gm in (("R", 1, "Arm_Right", "Hand_Right"), ("L", -1, "Arm_Left", "Hand_Left")):
    def X(a, b, sg=sg):
        return tuple(sorted((sg * a, sg * b)))
    x0, x1 = X(3.05, 4.4)
    M.cubo(f"Arm_{lado}", grupo, (x0, 14.8, -0.8), (x1, 24.4, 0.8), pele)
    x0, x1 = X(2.95, 4.75)
    M.cubo(f"Sleeve_Upper_{lado}", grupo, (x0, 21.6, -1.4), (x1, 25.1, 1.4), pelo(140 + sg, 0.4, 0.9))
    x0, x1 = X(3.1, 5.0)
    M.cubo(f"Sleeve_Lower_{lado}", grupo, (x0, 19.4, -1.55), (x1, 21.8, 1.55), pelo(142 + sg, 0.45, 0.9))
    x0, x1 = X(3.5, 4.9)
    M.cubo(f"Cuff_{lado}", grupo, (x0, 19.0, -1.15), (x1, 19.6, 1.15), moldura(PRETO, GRAF, GRAF))
    x0, x1 = X(3.65, 4.85)
    M.cubo(f"Hand_{lado}", gm, (x0, 13.2, -0.65), (x1, 14.9, 0.65), pele)

# ---------------------------------------------------------------------------- pernas: coxa larga em cima que afina até o joelho e a panturrilha; meias até a coxa
SOCK_BRANCA = desenho(["WWWWW", "WWWWW", "KKKKK", "WWWWW", "WWWWW", "KKKKK", "WWWWW"], {"W": CAB, "K": GRAF})
for lado, sg, grupo, gb in (("R", 1, "Leg_Right", "Boot_Right"), ("L", -1, "Leg_Left", "Boot_Left")):
    def X(a, b, sg=sg):
        return tuple(sorted((sg * a, sg * b)))
    meia = liso(misturar(PRETO, GRAF, 0.7)) if sg == 1 else SOCK_BRANCA
    x0, x1 = X(0.8, 2.6)
    M.cubo(f"Calf_{lado}", grupo, (x0, 6.2, -1.1), (x1, 10.6, 1.15), meia)           # panturrilha fina
    x0, x1 = X(0.7, 2.75)
    M.cubo(f"Knee_{lado}", grupo, (x0, 10.4, -1.2), (x1, 12.2, 1.2), meia)         # joelho
    x0, x1 = X(0.45, 3.4)
    M.cubo(f"Thigh_Low_{lado}", grupo, (x0, 12.0, -1.6), (x1, 14.4, 1.6), meia)      # coxa de baixo
    x0, x1 = X(0.2, 4.0)
    M.cubo(f"Thigh_Up_{lado}", grupo, (x0, 14.2, -2.0), (x1, 16.4, 2.0), meia)     # coxa de cima, a parte mais larga
    x0, x1 = X(0.15, 4.05)
    M.cubo(f"Garter_{lado}", grupo, (x0, 15.8, -2.08), (x1, 16.4, 2.08), moldura(PRETO, GRAF, PRATA))
    x0, x1 = X(0.25, 3.15)
    M.cubo(f"Boot_Sole_{lado}", gb, (x0, 0, -3.4), (x1, 1.3, 2.0), moldura(PRETO, PRETO_D, GRAF))
    x0, x1 = X(0.55, 2.95)
    M.cubo(f"Boot_Shaft_{lado}", gb, (x0, 1.3, -1.6), (x1, 5.6, 1.7), liso(PRETO))
    x0, x1 = X(0.45, 3.05)
    M.cubo(f"Boot_Cuff_{lado}", gb, (x0, 5.4, -1.75), (x1, 6.4, 1.85), liso(CAB))
    x0, x1 = X(0.5, 3.0)
    M.cubo(f"Boot_Toe_{lado}", gb, (x0, 1.3, -3.2), (x1, 3.1, -1.6), liso(CAB_S))

# ---------------------------------------------------------------------------- cauda
T = "Tail"
N_SEG, R_ARCO, FI_FIM = 9, 11.5, 100.0
rnd = random.Random(11)


def ponto_arco(t):
    fi = math.radians(FI_FIM * t)
    return 17.8 - R_ARCO * (1 - math.cos(fi)) * 0.95, 3.0 + R_ARCO * math.sin(fi), FI_FIM * t


def raio_cauda(t):
    return (1.5 + 2.1 * (math.sin(math.pi * min(1.0, 0.08 + 0.80 * t)) ** 0.8)) * (1 - 0.45 * t ** 2)


for i in range(N_SEG):
    t = i / (N_SEG - 1)
    yc, zc, ang = ponto_arco(t)
    rr = raio_cauda(t) * 0.85
    xc = -0.4 * math.sin(math.pi * t)
    M.cubo(f"Tail_Core_{i}", T, (xc - rr, yc - rr, zc - 2.0), (xc + rr, yc + rr, zc + 2.0), pelo(150 + i, 0.55 + 0.03 * i, 0.4)).gira("x", ang, (xc, yc, zc))
for k in range(64):
    t = max(0.0, min(1.0, 0.03 + 0.97 * (k / 63) + rnd.uniform(-0.015, 0.015)))
    yc, zc, ang = ponto_arco(t)
    rr = raio_cauda(t)
    th = rnd.uniform(0, 2 * math.pi)
    dx, dn = math.cos(th) * rr * rnd.uniform(0.4, 0.95), math.sin(th) * rr * rnd.uniform(0.4, 0.95)
    a_r = math.radians(ang)
    cy, cz = yc + math.cos(a_r) * dn, zc + math.sin(a_r) * dn
    cx = -0.4 * math.sin(math.pi * t) + dx
    tam = rnd.uniform(2.1, 3.3) * (1 - 0.3 * t)
    M.cubo(f"Tail_Tuft_{k}", T, (cx - tam / 2, cy - tam / 2, cz - tam / 2), (cx + tam / 2, cy + tam / 2, cz + tam / 2),
           pelo(200 + k, 0.45 + 0.4 * (max(0.0, -dn) / max(0.1, rr)), 0.5)).gira("x", ang + rnd.uniform(-14, 14), (cx, cy, cz))
yc, zc, ang = ponto_arco(1.0)
M.cubo("Tail_Tip", T, (-0.8, yc - 1.0, zc + 0.6), (0.8, yc + 1.0, zc + 2.8), pelo(260, 0.1, 0.3)).gira("x", ang, (0, yc, zc))

# volume macio (inflate) nas mechas e nos tecidos, sem mexer no UV
for c in M.cubos:
    for pref, v in (("Hair_Crown", 0.12), ("Ear_", 0.1), ("Tail_Core", 0.12), ("Tail_Tuft", 0.18),
                    ("Tail_Tip", 0.1), ("Sleeve_", 0.16), ("Jacket_", 0.08), ("Cheek", 0.05), ("Thigh_", 0.04), ("Knee_", 0.04)):
        if c.nome.startswith(pref):
            c.infla = v
            break


def main() -> None:
    SAIDA.mkdir(parents=True, exist_ok=True)
    atlas = M.montar_atlas(512)
    atlas.save(SAIDA / "kiza_v4.png")
    (SAIDA / "Kiza_Misuchi_v4.bbmodel").write_text(json.dumps(M.bbmodel(), ensure_ascii=False), encoding="utf-8")
    alvo = (0, 19.8, 0)
    quadros = [r.renderizar(M, r.camera(az, el, d, alvo), alvo, 520, 900, 27) for az, el, d in [(0, -3, 115), (35, 6, 115), (90, 4, 115), (180, 8, 117)]]
    folha = Image.new("RGBA", (520 * 4, 860), (30, 32, 44, 255))
    for i, q in enumerate(quadros):
        folha.alpha_composite(q, (i * 520, 0))
    folha.save(SAIDA / "corpo.png")
    ralvo = (0, 31.0, 0)
    rostos = [r.renderizar(M, r.camera(az, el, d, ralvo), ralvo, 640, 640, 11) for az, el, d in [(0, 0, 38), (28, 4, 38)]]
    f2 = Image.new("RGBA", (1280, 640), (30, 32, 44, 255))
    for i, q in enumerate(rostos):
        f2.alpha_composite(q, (i * 640, 0))
    f2.save(SAIDA / "rosto.png")
    print(f"ok: {len(M.cubos)} cubos, atlas {atlas.width}x{atlas.height}")


if __name__ == "__main__":
    main()
