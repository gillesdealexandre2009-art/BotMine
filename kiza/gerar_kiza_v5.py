"""Kiza Misuchi, versão 5: personagem pensada para Minecraft (volumes simples e bem desenhados), não ilustração convertida em cubos.

Diretrizes (do pacote de feedback do Luiz):
  * rosto = a própria face do cubo da cabeça (sem placa nem moldura); textura só para o que é detalhe fino;
  * cabelo = mechas 3D independentes (2 a 4 cubos escalonados que afinam, comprimentos e profundidades diferentes), com degradê de cor;
  * orelhas = base larga, afunilamento em degraus, inclinação; cauda = curva contínua de segmentos grandes sobrepostos;
  * corpo/roupa = proporção compacta de Minecraft, camadas com espessura (manga com punho grosso, saia pregueada, bota em anéis).
Uso: python kiza/gerar_kiza_v5.py   (grava kiza/saida_v5: Kiza_Misuchi_v5.bbmodel, kiza_v5.png e prévias)
"""
from __future__ import annotations

import json
import math
import random
import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter

sys.path.insert(0, str(Path(__file__).resolve().parent))
import render3d as r  # noqa: E402
from lib_kiza import Modelo, desenho, liso, misturar, moldura, rgb, vazio  # noqa: E402

SAIDA = Path(__file__).resolve().parent / "saida_v5"

# ---------------------------------------------------------------------------- paleta (a da ficha)
CAB, CAB_S, CAB_D = rgb("F1EDF5"), rgb("D8D5E5"), rgb("B9B7CD")
CAB_PONTA = rgb("BFC4E8")      # ponta do cabelo e da cauda: um toque frio de lavanda
BRANCO, PELE, PELE_S = rgb("FFFFFF"), rgb("F8DAD7"), rgb("EFC3C3")
ROSA, ROSA_D = rgb("EBAFB5"), rgb("D58F9C")
AZ, AZ_D, AZ_L = rgb("78B9F5"), rgb("3974BA"), rgb("B9D8FF")
PRETO, PRETO_D, GRAF, PRATA = rgb("24232D"), rgb("17161E"), rgb("403E4B"), rgb("777584")
CILIO, BOCA, SOBRANC, PUPILA = rgb("2B2638"), rgb("B06A76"), rgb("A59FBE"), rgb("1B2A5C")

M = Modelo("Kiza_Misuchi_v5")
for nome, pai, pivo in [
    ("Kiza_Misuchi", None, (0, 0, 0)), ("Head", "Kiza_Misuchi", (0, 23.4, 0)), ("Hair", "Head", (0, 32.6, 0)), ("Ears", "Head", (0, 32.6, 0)),
    ("Body", "Kiza_Misuchi", (0, 15, 0)), ("Skirt", "Body", (0, 13.8, 0)), ("Arms", "Kiza_Misuchi", (0, 21.6, 0)),
    ("Arm_Right", "Arms", (3.6, 21.4, 0)), ("Arm_Left", "Arms", (-3.6, 21.4, 0)), ("Hand_Right", "Arm_Right", (4.6, 13.8, 0)), ("Hand_Left", "Arm_Left", (-4.6, 13.8, 0)),
    ("Legs", "Kiza_Misuchi", (0, 12.0, 0)), ("Leg_Right", "Legs", (1.7, 12.0, 0)), ("Leg_Left", "Legs", (-1.7, 12.0, 0)),
    ("Boot_Right", "Leg_Right", (1.7, 5.4, 0)), ("Boot_Left", "Leg_Left", (-1.7, 5.4, 0)), ("Tail", "Kiza_Misuchi", (0, 13.2, 2.4)),
]:
    M.grupo(nome, pai, pivo)

pele, preto, graf, prata = liso(PELE), liso(PRETO), liso(GRAF), liso(PRATA)
JAQ_P = moldura(misturar(CAB, CAB_S, 0.3), CAB_D, None)  # jaqueta: tecido claro com contorno definido (não se mistura ao cabelo)


# ---------------------------------------------------------------------------- pintores
def ruido(semente: int):
    rnd = random.Random(semente)
    return rnd


def pintor_pelo(y_alto: float, y_baixo: float, semente: int = 1, y_topo: float = 34.0, y_fim: float = 12.0, listras: float = 0.5):
    """Cabelo/pelo com degradê pela altura REAL no mundo: raiz branca, meio claro, ponta lavanda. Uma mecha pega a faixa de altura onde está."""
    def p(w: int, h: int, f: str) -> Image.Image:
        im = Image.new("RGBA", (w, h), CAB + (255,))
        px = im.load()
        rnd = random.Random(semente * 97 + w * 13 + h)
        col = [rnd.uniform(-1, 1) for _ in range(w)]
        for y in range(h):
            yw = y_alto - (y + 0.5) / h * (y_alto - y_baixo)
            t = max(0.0, min(1.0, (y_topo - yw) / (y_topo - y_fim)))
            base = misturar(BRANCO, CAB, min(1, t / 0.35)) if t < 0.35 else misturar(CAB, CAB_PONTA, (t - 0.35) / 0.65)
            for x in range(w):
                c = base
                k = col[x] * listras
                c = misturar(c, CAB_S if k < 0 else BRANCO, abs(k) * 0.28)
                if f in ("up", "down"):
                    c = misturar(c, CAB_S, 0.2)
                px[x, y] = c + (255,)
        return im
    return p


def pintor_pele_cabeca(w: int, h: int, f: str) -> Image.Image:
    im = Image.new("RGBA", (w, h), PELE + (255,))
    px = im.load()
    for y in range(h):
        for x in range(w):
            t = 0.0
            if f in ("east", "west"):
                t = 0.08
            if t:
                px[x, y] = misturar(PELE, PELE_S, t) + (255,)
    return im


# ---------------------------------------------------------------------------- rosto: textura na face do próprio cubo da cabeça
HB, HT, HX, HZ = 23.4, 32.6, 4.6, 4.5
FW = FH = 9.2
DENS_ROSTO = 10
SS = 4


def rosto_pintor(w: int, h: int, f: str) -> Image.Image:
    if f != "north":
        return pintor_pele_cabeca(w, h, f)
    W, H = w * SS, h * SS
    im = Image.new("RGBA", (W, H), PELE + (255,))
    u = W / FW

    def e(x, y):
        return (x * u, y * u)

    # sombra: embaixo da franja (testa) e leve nas bordas, para a face se fundir ao volume da cabeça
    sombra = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sombra)
    for yy in range(int(3.4 * u)):
        a = int(120 * (1 - yy / (3.4 * u)) ** 1.5)
        sd.line((0, yy, W, yy), fill=PELE_S + (a,))
    for xx in range(int(0.9 * u)):
        a = int(70 * (1 - xx / (0.9 * u)))
        sd.line((xx, 0, xx, H), fill=PELE_S + (a,))
        sd.line((W - 1 - xx, 0, W - 1 - xx, H), fill=PELE_S + (a,))
    for yy in range(int(0.8 * u)):
        a = int(70 * (1 - yy / (0.8 * u)))
        sd.line((0, H - 1 - yy, W, H - 1 - yy), fill=PELE_S + (a,))
    im.alpha_composite(sombra)
    d = ImageDraw.Draw(im, "RGBA")
    ey = 5.35
    for lado, cx in ((-1, 2.6), (1, 6.6)):
        ew, eh = 2.0, 1.95
        # amêndoa do olho: pálpebra de cima mais curva, canto de fora um pouco mais alto
        topo, baixo = [], []
        for k in range(0, 41):
            t = k / 40
            xx = cx - ew / 2 + ew * t
            alto = math.sin(math.pi * t) ** 0.7
            yy = ey - eh / 2 + (1 - alto) * eh * 0.45 - (t if lado == 1 else 1 - t) * 0.16
            topo.append(e(xx, yy))
        for k in range(40, -1, -1):
            t = k / 40
            xx = cx - ew / 2 + ew * t
            yy = ey + eh * 0.2 + math.sin(math.pi * t) ** 0.9 * eh * 0.52
            baixo.append(e(xx, yy))
        amendoa = topo + baixo
        # esclera quase imperceptível (só nos cantos), íris grande em degradê
        d.polygon(amendoa, fill=(250, 244, 248, 255))
        ir = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        idr = ImageDraw.Draw(ir)
        icx, icy, irx, iry = cx, ey + 0.08, 0.86, 1.0
        for yy in range(int((icy - iry) * u), int((icy + iry) * u) + 1):
            t = (yy / u - (icy - iry)) / (2 * iry)
            cor = misturar(AZ_D, AZ, min(1, t / 0.6)) if t < 0.6 else misturar(AZ, AZ_L, (t - 0.6) / 0.4 * 0.85)
            idr.line((0, yy, W, yy), fill=cor + (255,))
        m1 = Image.new("L", (W, H), 0)
        ImageDraw.Draw(m1).ellipse((*e(icx - irx, icy - iry), *e(icx + irx, icy + iry)), fill=255)
        m2 = Image.new("L", (W, H), 0)
        ImageDraw.Draw(m2).polygon(amendoa, fill=255)
        im.paste(ir, (0, 0), ImageChops.multiply(m1, m2))
        d = ImageDraw.Draw(im, "RGBA")
        d.ellipse((*e(icx - 0.3, icy - 0.46), *e(icx + 0.3, icy + 0.46)), fill=PUPILA + (255,))
        d.ellipse((*e(icx - lado * 0.45 - 0.22, icy - 0.74), *e(icx - lado * 0.45 + 0.22, icy - 0.3)), fill=(255, 255, 255, 255))
        d.ellipse((*e(icx + lado * 0.3 - 0.09, icy + 0.4), *e(icx + lado * 0.3 + 0.09, icy + 0.58)), fill=(255, 255, 255, 220))
        # pálpebra: sombra suave da pálpebra sobre a íris e cílio superior grosso com asinha no canto de fora
        d.line(topo, fill=CILIO + (255,), width=int(u * 0.26))
        ext = topo[-1] if lado == 1 else topo[0]
        dx = 1 if lado == 1 else -1
        d.line([ext, (ext[0] + dx * u * 0.42, ext[1] - u * 0.3)], fill=CILIO + (255,), width=int(u * 0.2))
        d.line([(x, y - u * 0.26) for x, y in topo[7:34]], fill=(170, 120, 140, 110), width=int(u * 0.07))
        d.line(baixo[9:33], fill=(110, 90, 120, 90), width=int(u * 0.05))
        # sobrancelha curta e fina, clara
        d.line([e(cx - 0.8, 3.75 + 0.1), e(cx, 3.55), e(cx + 0.8, 3.7 + lado * 0.05)], fill=SOBRANC + (225,), width=int(u * 0.12))
        # blush suave embaixo do olho
        bl = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(bl).ellipse((*e(cx - 0.95, 6.55), *e(cx + 0.95, 7.35)), fill=(244, 146, 168, 105))
        bl = bl.filter(ImageFilter.GaussianBlur(u * 0.2))
        im.alpha_composite(bl)
        d = ImageDraw.Draw(im, "RGBA")
    d.ellipse((*e(4.5, 6.55), *e(4.7, 6.75)), fill=ROSA_D + (190,))
    d.line([e(4.0, 7.65), e(4.35, 7.8), e(4.8, 7.8), e(5.15, 7.62)], fill=BOCA + (255,), width=int(u * 0.11))
    d.polygon([e(4.82, 7.8), e(5.08, 7.64), e(4.98, 8.06)], fill=(255, 255, 255, 255))
    return im.resize((w, h), Image.LANCZOS)


# ---------------------------------------------------------------------------- cabeça: um cubo (a face é a do próprio cubo) + pescoço
M.cubo("Head", "Head", (-HX, HB, -HZ), (HX, HT, HZ), pintor_pele_cabeca, north=rosto_pintor).densidade("north", DENS_ROSTO)
M.cubo("Neck", "Head", (-1.0, HB - 1.0, -1.0), (1.0, HB + 0.2, 1.0), pele)

# ---------------------------------------------------------------------------- cabelo: calota + mechas 3D independentes
HR = "Hair"
Hc = pintor_pelo


def calota(nome, a, b, sem, listras=0.35):
    return M.cubo(nome, HR, a, b, Hc(b[1], a[1], sem, listras=listras))


calota("Hair_Cap", (-HX - 0.4, HT - 1.7, -HZ - 0.4), (HX + 0.4, HT + 0.6, HZ + 0.5), 1)
calota("Hair_Crown", (-3.9, HT + 0.6, -3.7), (3.9, HT + 1.3, 3.8), 2)
calota("Hair_Back", (-HX - 0.35, HB + 1.2, HZ - 0.3), (HX + 0.35, HT - 1.5, HZ + 0.9), 3)
for lado, sg in (("R", 1), ("L", -1)):
    a, b = sorted((sg * (HX - 0.15), sg * (HX + 0.65)))
    calota(f"Hair_Temple_{lado}", (a, HB + 3.2, -2.4), (b, HT - 1.2, HZ - 0.2), 4 + sg)


def mecha(nome: str, x: float, y_top: float, z: float, esp: float, segs: list[tuple[float, float]], ang0: float, passo: float, desloc: float, sem: int) -> None:
    """Mecha 3D independente: uma pilha de cubos que afinam (`segs` = [(altura, largura), ...]), todos girando em volta do topo, cada um um pouco mais
    que o de cima (`passo`), e deslocando de lado (`desloc`) para a ponta não ficar numa coluna reta."""
    y = y_top
    for i, (hh, ww) in enumerate(segs):
        cx = x + desloc * i
        c = M.cubo(f"{nome}_{i}", HR, (cx - ww / 2, y - hh, z - esp / 2), (cx + ww / 2, y + 0.08, z + esp / 2), Hc(y, y - hh, sem + i, listras=0.45))
        c.gira("z", ang0 + passo * i, (x, y_top, z))
        c.infla = 0.05
        y -= hh - 0.1


def segs(total: float, n: int, w0: float, wf: float = 0.35) -> list[tuple[float, float]]:
    """n degraus: alturas decrescentes que somam `total`, larguras que afinam de w0 a wf."""
    pesos = [1.0 - 0.18 * i for i in range(n)]
    s = sum(pesos)
    return [(total * p / s, w0 + (wf - w0) * (i + 0.5) / n) for i, p in enumerate(pesos)]


# franja: 9 mechas que se abrem para os lados; centro mais curto, laterais mais longas; profundidades alternadas
bangs = [(-4.2, 5.2, 1.5), (-3.3, 4.2, 1.45), (-2.4, 3.5, 1.4), (-1.5, 3.0, 1.3), (-0.55, 2.7, 1.2), (0.55, 2.8, 1.2), (1.5, 3.1, 1.3), (2.45, 3.7, 1.4), (3.35, 4.4, 1.45), (4.25, 5.4, 1.5)]
for i, (xv, comp, lg) in enumerate(bangs):
    sg = 1 if xv > 0 else -1
    mecha(f"Bang_{i}", xv, HT + 0.3, -HZ - 0.35 - (0.28 if i % 2 else 0.0), 0.9, segs(comp, 3, lg), -sg * (3 + abs(xv) * 1.4), -sg * 1.6, -sg * 0.1, 50 + i * 3)
# mechas laterais: duas por lado (uma emoldura o rosto, outra cai ao lado do pescoço), comprimentos diferentes
for lado, sg in (("R", 1), ("L", -1)):
    mecha(f"Frame_{lado}", sg * (HX + 0.15), HT - 2.0, -3.2, 1.4, segs(8.6, 4, 1.7), -sg * 3, -sg * 1.5, sg * 0.05, 80 + sg * 5)
    mecha(f"Frame_In_{lado}", sg * (HX - 0.45), HT - 1.6, -HZ - 0.55, 0.9, segs(6.0, 3, 1.1), sg * 1, sg * 1.4, sg * 0.05, 90 + sg * 5)
    mecha(f"Side_{lado}", sg * (HX + 0.7), HT - 2.8, -0.2, 1.5, segs(9.5, 4, 1.8), -sg * 4, -sg * 1.8, sg * 0.0, 100 + sg * 5)
# costas: 7 mechas longas de comprimentos diferentes, com profundidades alternadas e as pontas abrindo
costas = [(-3.6, 9.5, 2.3), (-1.8, 12.6, 2.4), (0.0, 14.0, 2.5), (1.8, 11.8, 2.4), (3.6, 9.0, 2.3)]
for i, (xv, comp, lg) in enumerate(costas):
    sg = 1 if xv >= 0 else -1
    mecha(f"Back_{i}", xv, HT - 1.7, HZ + 1.05 + (0.45 if i % 2 else 0.0), 1.2, segs(comp, 4, lg), -sg * 1, -sg * 1.1, -sg * 0.08, 120 + i * 4)
# ahoge e presilhas
M.cubo("Ahoge", HR, (-0.3, HT + 1.2, -1.4), (0.3, HT + 2.8, -0.8), Hc(HT + 2.8, HT + 1.2, 140)).gira("z", -10, (0, HT + 1.2, -1.1))
M.cubo("Ahoge_Curl", HR, (0.1, HT + 2.6, -1.4), (1.1, HT + 3.2, -0.8), Hc(HT + 3.2, HT + 2.6, 141))
M.cubo("Clip_X", HR, (2.3, HT - 1.5, -HZ - 0.95), (3.7, HT - 0.2, -HZ - 0.88), vazio(), north=desenho(["K...K", ".K.K.", "..K..", ".K.K.", "K...K"], {"K": PRETO, ".": None}))
M.cubo("Clip_Cat", HR, (-3.9, HT - 1.6, -HZ - 0.97), (-2.6, HT - 0.3, -HZ - 0.9), vazio(), north=desenho(["W.....W", "WW...WW", "WWWWWWW", "WKWWWKW", "WWWPWWW", ".WWWWW."], {"W": BRANCO, "K": PRETO, "P": ROSA, ".": None}))

# ---------------------------------------------------------------------------- orelhas: base larga, afunilamento em 5 degraus, inclinação e leve curva para fora
E = "Ears"


def orelha_dentro(i: int, n: int):
    def p(w: int, h: int, f: str) -> Image.Image:
        im = pintor_pelo(HT + 8, HT, 200 + i, y_topo=HT + 8.5, y_fim=HT + 0.2, listras=0.2)(w, h, f)
        if f != "north" or i >= n - 1:
            return im
        px = im.load()
        for y in range(h):
            for x in range(w):
                margem = max(1, round(w * 0.2))
                if x < margem or x >= w - margem:
                    continue
                t = y / max(1, h - 1)
                if i == 0 and t < 0.15:
                    continue
                px[x, y] = misturar(ROSA, ROSA_D, 0.2 + 0.4 * (1 - t)) + (255,)
        return im
    return p


ORELHA = [(4.6, 3.0, 1.4), (3.6, 2.5, 1.3), (2.5, 1.9, 1.15), (1.2, 1.2, 0.95)]  # (largura, profundidade, altura)
XC = 2.9
for lado, sg in (("R", 1), ("L", -1)):
    y = HT + 0.45
    for i, (w, d_, hh) in enumerate(ORELHA):
        cx = sg * (XC + 0.1 * i)
        c = M.cubo(f"Ear_{lado}_{i}", E, (cx - w / 2, y, -0.4 - 0.12 * i - d_ / 2), (cx + w / 2, y + hh + 0.1, -0.4 - 0.12 * i + d_ / 2), pintor_pelo(y + hh, y, 150 + i, y_topo=HT + 8, y_fim=HT, listras=0.2), north=orelha_dentro(i, len(ORELHA)))
        c.gira("z", -sg * (3 + 2.2 * i), (sg * XC, HT + 0.45, -0.4))
        c.infla = 0.06
        y += hh
    # tufos de pelo dentro da base da orelha
    M.cubo(f"Ear_Fluff_{lado}", E, (sg * XC - 0.9, HT + 0.5, -1.9), (sg * XC + 0.9, HT + 2.3, -1.35), pintor_pelo(HT + 2.3, HT + 0.5, 170, y_topo=HT + 4, y_fim=HT, listras=0.1)).gira("z", -sg * 6, (sg * XC, HT + 0.5, -1.6))

# ---------------------------------------------------------------------------- corpo: compacto, cintura leve, camadas com espessura
B = "Body"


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


M.cubo("Torso_Chest", B, (-2.8, 17.4, -1.8), (2.8, 22.3, 1.8), tecido(1))
M.cubo("Torso_Waist", B, (-2.3, 14.4, -1.5), (2.3, 17.5, 1.5), tecido(2))
M.cubo("Torso_Hips", B, (-3.1, 11.4, -1.9), (3.1, 14.5, 1.9), tecido(3))
M.cubo("Choker", B, (-1.4, 22.2, -1.4), (1.4, 23.1, 1.4), graf)
M.cubo("Choker_Buckle", B, (-0.45, 22.3, -1.46), (0.45, 22.95, -1.4), prata)
M.cubo("Belt", B, (-2.5, 14.0, -1.7), (2.5, 14.8, 1.7), moldura(PRETO, PRETO_D))
M.cubo("Belt_Buckle", B, (-0.6, 14.05, -1.77), (0.6, 14.75, -1.71), prata)
# jaqueta branca curta: ombros, costas, painéis estreitos na frente (o top preto aparece), capuz e barra
for lado, sg in (("R", 1), ("L", -1)):
    a, b = sorted((sg * 2.0, sg * 3.4))
    M.cubo(f"Jacket_Shoulder_{lado}", B, (a, 20.4, -2.05), (b, 22.5, 2.05), JAQ_P).infla = 0.1
    a, b = sorted((sg * 1.9, sg * 3.0))
    M.cubo(f"Jacket_Panel_{lado}", B, (a, 16.0, -2.35), (b, 20.6, -1.8), JAQ_P).infla = 0.06
    a, b = sorted((sg * 1.8, sg * 3.4))
    M.cubo(f"Jacket_Hem_{lado}", B, (a, 15.0, -2.45), (b, 16.2, -1.8), JAQ_P).infla = 0.06
M.cubo("Jacket_Back", B, (-3.1, 15.2, 1.8), (3.1, 21.8, 2.6), JAQ_P).infla = 0.08
M.cubo("Jacket_Back_Hem", B, (-3.4, 14.4, 1.95), (3.4, 15.5, 2.95), JAQ_P).infla = 0.06
M.cubo("Jacket_Hood", B, (-2.6, 21.0, 2.4), (2.6, 23.6, 3.7), JAQ_P).infla = 0.1
M.cubo("Backpack", B, (-1.5, 15.6, 2.7), (1.5, 19.6, 4.6), liso(CAB))

# braços: antebraço à mostra só na mão; manga larga com punho grosso (como nas referências)
for lado, sg, grupo, gm in (("R", 1, "Arm_Right", "Hand_Right"), ("L", -1, "Arm_Left", "Hand_Left")):
    def X(a, b, sg=sg):
        return tuple(sorted((sg * a, sg * b)))
    x0, x1 = X(3.1, 5.0)
    M.cubo(f"Arm_{lado}", grupo, (x0, 15.0, -1.0), (x1, 21.8, 1.0), pele)
    x0, x1 = X(2.95, 5.5)
    M.cubo(f"Sleeve_Upper_{lado}", grupo, (x0, 18.4, -1.55), (x1, 22.4, 1.55), JAQ_P).infla = 0.12
    x0, x1 = X(3.0, 6.3)
    M.cubo(f"Sleeve_Lower_{lado}", grupo, (x0, 14.9, -2.0), (x1, 18.6, 2.0), JAQ_P).infla = 0.12
    x0, x1 = X(3.1, 6.4)
    M.cubo(f"Cuff_{lado}", grupo, (x0, 14.4, -2.15), (x1, 15.4, 2.15), moldura(PRETO, GRAF, GRAF))
    x0, x1 = X(3.9, 5.5)
    M.cubo(f"Hand_{lado}", gm, (x0, 12.7, -0.8), (x1, 14.6, 0.8), pele)

# saia pregueada: 4 pregas na frente e atrás (abrem para o lado de fora) e 2 por lado, com barra branca
SK = "Skirt"


def prega(sem):
    def p(w, h, f):
        im = Image.new("RGBA", (w, h), PRETO + (255,))
        px = im.load()
        if f in ("up", "down"):
            return im
        for y in range(h):
            px[0, y] = GRAF + (255,)
            if w > 3:
                px[w - 1, y] = PRETO_D + (255,)
        return im
    return p


M.cubo("Skirt_Core", SK, (-3.0, 10.2, -2.0), (3.0, 13.8, 2.0), liso(PRETO_D))
PREGA_A, PREGA_B = moldura(PRETO, GRAF, None), moldura(misturar(PRETO, GRAF, 0.3), GRAF, None)
for i in range(4):
    xv = -2.55 + i * 1.7
    for z0, sgz, nome in ((-2.15, -1, "F"), (2.15, 1, "B")):
        c = M.cubo(f"Pleat_{nome}_{i}", SK, (xv - 1.0, 9.9, z0 - 0.38), (xv + 1.0, 13.9, z0 + 0.38), PREGA_A if i % 2 else PREGA_B)
        c.gira("x", sgz * 8, (xv, 13.8, z0))
for i in range(2):
    zv = -1.15 + i * 2.3
    for x0, sgx, nome in ((-3.25, -1, "L"), (3.25, 1, "R")):
        c = M.cubo(f"Pleat_{nome}_{i}", SK, (x0 - 0.38, 9.9, zv - 1.3), (x0 + 0.38, 13.9, zv + 1.3), PREGA_A if i % 2 else PREGA_B)
        c.gira("z", -sgx * 8, (x0, 13.8, zv))
M.cubo("Hem_F", SK, (-3.6, 9.5, -3.15), (3.6, 10.0, -2.7), liso(CAB))
M.cubo("Hem_B", SK, (-3.6, 9.5, 2.7), (3.6, 10.0, 3.15), liso(CAB))
M.cubo("Hem_R", SK, (3.55, 9.5, -2.7), (4.0, 10.0, 2.7), liso(CAB))
M.cubo("Hem_L", SK, (-4.0, 9.5, -2.7), (-3.55, 10.0, 2.7), liso(CAB))
M.cubo("Shorts", B, (-3.2, 10.6, -2.0), (3.2, 12.0, 2.0), tecido(5))

# ---------------------------------------------------------------------------- pernas: meia até a coxa, bota com anéis grossos
SOCK_BRANCA = desenho(["WWWWW", "WWWWW", "KKKKK", "WWWWW", "WWWWW", "KKKKK", "WWWWW"], {"W": CAB, "K": GRAF})
for lado, sg, grupo, gb in (("R", 1, "Leg_Right", "Boot_Right"), ("L", -1, "Leg_Left", "Boot_Left")):
    def X(a, b, sg=sg):
        return tuple(sorted((sg * a, sg * b)))
    meia = liso(misturar(PRETO, GRAF, 0.7)) if sg == 1 else SOCK_BRANCA
    x0, x1 = X(0.3, 3.1)
    M.cubo(f"Thigh_{lado}", grupo, (x0, 8.6, -1.5), (x1, 11.9, 1.5), meia).infla = 0.05
    x0, x1 = X(0.4, 2.95)
    M.cubo(f"Calf_{lado}", grupo, (x0, 5.5, -1.4), (x1, 8.8, 1.4), meia).infla = 0.04
    if sg == 1:
        x0, x1 = X(0.9, 2.4)
        M.cubo("Sock_Heart", grupo, (x0, 9.4, -1.58), (x1, 10.8, -1.54), vazio(), north=desenho(["PP.PP", "PPPPP", ".PPP.", "..P.."], {"P": PRATA, ".": None}))
    # bota: sola, cano, dois anéis de punho (camadas com espessura) e bico
    x0, x1 = X(0.2, 3.3)
    M.cubo(f"Boot_Sole_{lado}", gb, (x0, 0, -3.6), (x1, 1.2, 2.0), moldura(CAB_S, CAB_D, GRAF))
    x0, x1 = X(0.3, 3.2)
    M.cubo(f"Boot_Shaft_{lado}", gb, (x0, 1.2, -1.8), (x1, 4.6, 1.9), liso(PRETO)).infla = 0.04
    x0, x1 = X(0.1, 3.45)
    M.cubo(f"Boot_Ring2_{lado}", gb, (x0, 4.3, -2.05), (x1, 5.6, 2.15), moldura(GRAF, PRETO, PRATA))
    x0, x1 = X(0.3, 3.2)
    M.cubo(f"Boot_Toe_{lado}", gb, (x0, 1.2, -3.4), (x1, 3.0, -1.7), liso(PRETO))

# ---------------------------------------------------------------------------- cauda: curva contínua de segmentos grandes sobrepostos
T = "Tail"
N_CAUDA = 14
P0, P1, P2 = (13.2, 2.6), (5.2, 9.5), (14.5, 15.8)   # (y, z): desce, abre para trás e a ponta sobe


def bez(t):
    y = (1 - t) ** 2 * P0[0] + 2 * (1 - t) * t * P1[0] + t ** 2 * P2[0]
    z = (1 - t) ** 2 * P0[1] + 2 * (1 - t) * t * P1[1] + t ** 2 * P2[1]
    dy = 2 * (1 - t) * (P1[0] - P0[0]) + 2 * t * (P2[0] - P1[0])
    dz = 2 * (1 - t) * (P1[1] - P0[1]) + 2 * t * (P2[1] - P1[1])
    return y, z, math.degrees(math.atan2(-dy, dz))


rnd = random.Random(7)
pts = [bez(i / (N_CAUDA - 1)) for i in range(N_CAUDA)]
for i, (yc, zc, ang_i) in enumerate(pts):
    t = i / (N_CAUDA - 1)
    raio = 1.0 + 2.2 * (math.sin(math.pi * (0.1 + 0.8 * t)) ** 0.9) * (1 - 0.28 * t ** 2)
    prox = pts[min(i + 1, N_CAUDA - 1)]
    ant = pts[max(i - 1, 0)]
    comp = max(2.6, math.hypot(prox[0] - ant[0], prox[1] - ant[1]) / 2 * 3.1)
    cx_i = -0.6 * math.sin(math.pi * t)
    c = M.cubo(f"Tail_{i}", T, (cx_i - raio, yc - raio * 0.95, zc - comp / 2), (cx_i + raio, yc + raio * 0.95, zc + comp / 2),
               pintor_pelo(yc + raio, yc - raio, 300 + i, y_topo=18, y_fim=6, listras=0.3))
    c.gira("x", ang_i, (cx_i, yc, zc))
    c.infla = 0.1
    if i % 2 == 1 and 1 <= i <= N_CAUDA - 3:   # tufos só nos segmentos de dentro, para a borda ficar felpuda sem virar degrau
        for lado_t in (1, -1):
            tam = raio * rnd.uniform(0.6, 0.8)
            off = raio * 0.92
            tufo = M.cubo(f"Tail_Tuft_{i}_{'u' if lado_t == 1 else 'd'}", T, (cx_i - tam * 0.6, yc + lado_t * off - tam / 2, zc - tam), (cx_i + tam * 0.6, yc + lado_t * off + tam / 2, zc + tam),
                          pintor_pelo(yc + off + tam, yc - off - tam, 400 + i * 3 + lado_t, y_topo=18, y_fim=6, listras=0.3))
            tufo.gira("x", ang_i + lado_t * rnd.uniform(14, 24), (cx_i, yc + lado_t * off, zc))
            tufo.infla = 0.08
yf, zf, ang_f = pts[-1]
M.cubo("Tail_Tip", T, (-1.0, yf - 1.1, zf - 0.4), (1.0, yf + 1.1, zf + 2.6), liso(BRANCO)).gira("x", ang_f, (0, yf, zf))


# ---------------------------------------------------------------------------- saída
FUNDO = (255, 0, 255, 255)   # magenta puro: nenhuma cor do modelo se confunde com o fundo (o fundo escuro antigo apagava os pretos)


def limpar(im: Image.Image, margem: int = 14) -> Image.Image:
    bg = im.getpixel((0, 0))
    base = Image.new("RGBA", im.size, bg)
    diff = ImageChops.difference(im.convert("RGBA"), base).convert("L").point(lambda v: 255 if v > 3 else 0)
    px, dp = im.load(), diff.load()
    for y in range(im.height):
        for x in range(im.width):
            if dp[x, y] == 0:
                px[x, y] = (0, 0, 0, 0)
    bb = diff.getbbox()
    return im.crop((max(0, bb[0] - margem), max(0, bb[1] - margem), min(im.width, bb[2] + margem), min(im.height, bb[3] + margem)))


def main() -> None:
    SAIDA.mkdir(parents=True, exist_ok=True)
    atlas = M.montar_atlas(512)
    atlas.save(SAIDA / "kiza_v5.png")
    (SAIDA / "Kiza_Misuchi_v5.bbmodel").write_text(json.dumps(M.bbmodel(), ensure_ascii=False), encoding="utf-8")
    alvo = (0, 19.8, 0)
    for az, el, d, suf in ((0, -3, 118, "frente"), (35, 6, 118, "tq"), (90, 4, 118, "lado"), (180, 8, 120, "costas")):
        limpar(r.renderizar(M, r.camera(az, el, d, alvo), alvo, 560, 980, 27, FUNDO)).save(SAIDA / f"v5_{suf}.png")
    ra = (0, 28.5, 0)
    for az, el, suf in ((0, 0, "rosto_frente"), (28, 4, "rosto_tq")):
        limpar(r.renderizar(M, r.camera(az, el, 55, ra), ra, 720, 720, 15, FUNDO)).save(SAIDA / f"v5_{suf}.png")
    print(f"ok: {len(M.cubos)} cubos, atlas {atlas.width}x{atlas.height}")


if __name__ == "__main__":
    main()
