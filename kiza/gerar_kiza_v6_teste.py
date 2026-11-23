"""Kiza v6 (TESTE): cabeça menor e rosto em CAMADAS, o mais parecido possível com a referência 113 (rosto simples, plano e em camadas).

Camadas do rosto (de trás para a frente, como na referência): pele (face do cubo) -> branco do olho -> íris com pupila -> cílio superior (barra escura)
-> sobrancelha; a boca (:3) é uma placa fina própria. Cada camada é uma placa finíssima (0,05 de espessura) com textura de alfa: nada de esfera nem de
peça saltada. A cabeça inteira (cubo, cabelo, orelhas, rosto) é reduzida por um fator K em torno da base da cabeça, para ela ficar menos "cabeçuda".
Uso: python kiza/gerar_kiza_v6_teste.py   (grava kiza/saida_v6)
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gerar_kiza_v5 as v5  # noqa: E402  (monta o modelo da v5 na memória)
import render3d as r  # noqa: E402
from lib_kiza import misturar, vazio  # noqa: E402

import os
VAR = os.environ.get("KIZA_VAR", "")        # variantes de teste: a (atual), b (layout), c (b + granulação do rosto igual à do resto), d (c + cabeça maior)
LAYOUT = VAR in ("b", "c", "d")            # olhos mais afastados + franja em mechas grandes, sem mechas cobrindo o olho
PIXEL = VAR in ("c", "d")                  # rosto na mesma "granulação" do resto do modelo: bordas duras, sem degradê, menos texels por unidade
SAIDA = Path(__file__).resolve().parent / ("saida_v6_variantes/var_" + VAR if VAR else "saida_v6")
K = 0.90 if VAR == "d" else 0.80          # fator da cabeça (1.0 = v5)
RES = Image.NEAREST if PIXEL else Image.LANCZOS
DENS_F = 5 if PIXEL else 10               # texels por unidade na face (o resto do modelo usa 2)
DENS_C = 7 if PIXEL else 12               # idem nas camadas do olho
EYE_CX = (0.24, 0.76) if LAYOUT else (0.28, 0.72)
HB = v5.HB
M = v5.M
M.nome = "Kiza_Misuchi_v6_teste"
PELE, PELE_S = v5.PELE, v5.PELE_S
AZ, AZ_D, AZ_L, PUPILA, CILIO = v5.AZ, v5.AZ_D, v5.AZ_L, v5.PUPILA, v5.CILIO
SS = 4
HX, HZ, HT = v5.HX, v5.HZ, v5.HT        # coordenadas ANTES da redução
FACE_W = 2 * HX                          # 9.2
SOBRA = (126, 120, 158)                  # sobrancelha: lavanda escura (o cabelo é branco)


def fx(f):   # fração da largura da face -> x
    return -HX + f * FACE_W


def fy(f):   # fração da altura da face (de cima para baixo) -> y
    return HT - f * FACE_W


# ---------------------------------------------------------------------------- pele da face (sem olhos): sombra da franja, bordas e blush
def pele_face(w: int, h: int, f: str) -> Image.Image:
    if f != "north":
        return v5.pintor_pele_cabeca(w, h, f)
    W, H = w * SS, h * SS
    im = Image.new("RGBA", (W, H), PELE + (255,))
    if PIXEL:     # rosto "de Minecraft": cor chapada, uma faixa de sombra embaixo da franja e dois quadradinhos de blush
        d0 = ImageDraw.Draw(im)
        d0.rectangle((0, 0, W, int(H * 0.2)), fill=misturar(PELE, PELE_S, 0.5) + (255,))
        for cxf in EYE_CX:
            d0.rectangle((W * (cxf - 0.085), H * 0.68, W * (cxf + 0.085), H * 0.73), fill=(250, 170, 186, 255))
        return im.resize((w, h), RES)
    sombra = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sombra)
    for yy in range(int(H * 0.37)):
        sd.line((0, yy, W, yy), fill=PELE_S + (int(120 * (1 - yy / (H * 0.37)) ** 1.5),))
    for xx in range(int(W * 0.1)):
        a = int(70 * (1 - xx / (W * 0.1)))
        sd.line((xx, 0, xx, H), fill=PELE_S + (a,))
        sd.line((W - 1 - xx, 0, W - 1 - xx, H), fill=PELE_S + (a,))
    for yy in range(int(H * 0.09)):
        sd.line((0, H - 1 - yy, W, H - 1 - yy), fill=PELE_S + (int(70 * (1 - yy / (H * 0.09))),))
    im.alpha_composite(sombra)
    for cxf in EYE_CX:    # blush suave sob os olhos
        bl = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(bl).ellipse((W * (cxf - 0.09), H * 0.665, W * (cxf + 0.09), H * 0.745), fill=(255, 140, 166, 72))
        im.alpha_composite(bl.filter(ImageFilter.GaussianBlur(W * 0.018)))
    return im.resize((w, h), Image.LANCZOS)


cabeca = next(c for c in M.cubos if c.nome == "Head")
cabeca.pintores["north"] = pele_face
cabeca.densidade("north", DENS_F)


# ---------------------------------------------------------------------------- camadas (pintores com alfa)
def _ret_arredondado(W, H, raio, cor, d):
    d.rounded_rectangle((0, 0, W - 1, H - 1), radius=raio, fill=cor)


def branco_do_olho(w: int, h: int, f: str) -> Image.Image:
    W, H = w * SS, h * SS
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    _ret_arredondado(W, H, int(H * 0.38), (250, 248, 252, 255), d)
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))                  # sombra da pálpebra no topo do branco
    sd = ImageDraw.Draw(sh)
    for yy in range(int(H * 0.45)):
        sd.line((0, yy, W, yy), fill=(176, 170, 196, int(120 * (1 - yy / (H * 0.45)))))
    m = Image.new("L", (W, H), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, W - 1, H - 1), radius=int(H * 0.38), fill=255)
    im.paste(Image.alpha_composite(im, sh), (0, 0), m)
    ImageDraw.Draw(im).line((int(H * 0.3), H - 1, W - int(H * 0.3), H - 1), fill=(120, 108, 140, 200), width=max(1, int(SS * 0.7)))   # contorno do olho embaixo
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
    d.rounded_rectangle((W * 0.31, H * 0.2, W * 0.69, H * 0.82), radius=int(W * 0.14), fill=PUPILA + (255,))    # pupila: na frente do branco
    d.rectangle((W * 0.16, H * 0.14, W * 0.34, H * 0.34), fill=(255, 255, 255, 255))                           # brilho grande
    d.rectangle((W * 0.64, H * 0.62, W * 0.76, H * 0.74), fill=(255, 255, 255, 220))                           # brilho pequeno
    return im.resize((w, h), RES)


def barra(cor, ponta_fina_esq=False, ponta_fina_dir=True):
    def p(w: int, h: int, f: str) -> Image.Image:
        W, H = w * SS, h * SS
        im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        pts = [(0, H * 0.15), (W, H * 0.4 if ponta_fina_dir else 0), (W, H if not ponta_fina_dir else H * 0.75), (0, H)]
        d.polygon([(0, 0), (W, H * 0.1), (W, H * (0.7 if ponta_fina_dir else 1.0)), (0, H)], fill=cor + (255,))
        return im.resize((w, h), RES)
    return p


def boca_pintor(w: int, h: int, f: str) -> Image.Image:
    W, H = w * SS, h * SS
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    cor = (112, 78, 96, 255)
    lw = max(SS, int(H * 0.13))      # a linha nunca fica mais fina que 1 texel final (senão a boca some)
    pts = []
    for k in range(0, 21):                      # ":3": dois arcos pequenos lado a lado
        t = k / 20
        pts.append((W * (0.1 + 0.4 * t), H * (0.3 + 0.38 * math.sin(math.pi * t))))
    d.line(pts, fill=cor, width=lw)
    pts = []
    for k in range(0, 21):
        t = k / 20
        pts.append((W * (0.5 + 0.4 * t), H * (0.3 + 0.38 * math.sin(math.pi * t))))
    d.line(pts, fill=cor, width=lw)
    d.polygon([(W * 0.62, H * 0.52), (W * 0.74, H * 0.52), (W * 0.68, H * 0.95)], fill=(255, 255, 255, 255))   # dentinho
    return im.resize((w, h), RES)


M.grupo("Face", "Head", (0, 27.4, -4.5))
Z0 = -HZ  # plano da face
EY = fy(0.565)                    # altura dos olhos
EW, EH = 2.9, 1.3                 # olho alongado: 2,2 vezes mais largo que alto
IW, IH = 1.45, 1.26
for lado, cxf in (("L", EYE_CX[0]), ("R", EYE_CX[1])):
    sg = -1 if lado == "L" else 1
    cx = fx(cxf)
    M.cubo(f"Eye_White_{lado}", "Face", (cx - EW / 2, EY - EH / 2, Z0 - 0.06), (cx + EW / 2, EY + EH / 2, Z0), vazio(), north=branco_do_olho).densidade("north", DENS_C)
    M.cubo(f"Eye_Iris_{lado}", "Face", (cx - IW / 2 + sg * 0.05, EY - EH / 2 + 0.04, Z0 - 0.12), (cx + IW / 2 + sg * 0.05, EY + IH / 2 - 0.02, Z0 - 0.06), vazio(), north=iris).densidade("north", DENS_C)
    lash = M.cubo(f"Eye_Lash_{lado}", "Face", (cx - EW / 2 - 0.1, EY + EH / 2 - 0.1, Z0 - 0.17), (cx + EW / 2 + 0.12, EY + EH / 2 + 0.2, Z0 - 0.11), vazio(), north=barra(CILIO, ponta_fina_dir=(sg == -1))).densidade("north", DENS_C)
    lash.gira("z", sg * 5, (cx, EY + EH / 2, Z0))
    asa = M.cubo(f"Eye_Wing_{lado}", "Face", (cx + sg * (EW / 2 - 0.02), EY + EH / 2 + 0.02, Z0 - 0.17), (cx + sg * (EW / 2 + 0.5), EY + EH / 2 + 0.22, Z0 - 0.11), vazio(), north=barra(CILIO)).densidade("north", DENS_C)
    asa.gira("z", sg * 24, (cx + sg * (EW / 2 - 0.02), EY + EH / 2 + 0.1, Z0))
    brow = M.cubo(f"Brow_{lado}", "Face", (cx - 1.1, EY + EH / 2 + 0.52, Z0 - 0.12), (cx + 1.1, EY + EH / 2 + 0.7, Z0 - 0.06), vazio(), north=barra(SOBRA, ponta_fina_dir=(sg == 1))).densidade("north", DENS_C)
    brow.gira("z", sg * 5, (cx, EY + EH / 2 + 0.6, Z0))
M.cubo("Mouth", "Face", (-0.78, fy(0.80) - 0.32, Z0 - 0.07), (0.78, fy(0.80) + 0.32, Z0), vazio(), north=boca_pintor).densidade("north", DENS_C)


if LAYOUT:   # franja em poucas mechas grandes e largas (como nas referências) e sem as mechas que cruzavam o canto dos olhos
    M.cubos[:] = [c for c in M.cubos if not c.nome.startswith(("Bang_", "Frame_In_"))]
    for i, (xv, comp, lg) in enumerate([(-3.7, 5.2, 2.3), (-1.9, 4.2, 2.2), (0.0, 3.3, 2.1), (1.9, 4.0, 2.2), (3.7, 5.4, 2.3)]):
        sg = 1 if xv >= 0 else -1
        v5.mecha(f"Bang_{i}", xv, HT + 0.3, -HZ - 0.35 - (0.25 if i % 2 else 0.0), 1.0, v5.segs(comp, 3, lg, 0.9), -sg * (3 + abs(xv) * 1.1) if xv else 0, -sg * 1.4, -sg * 0.1, 50 + i * 3)


# ---------------------------------------------------------------------------- reduz a cabeça (cubo, cabelo, orelhas e rosto) em torno da base dela
def escalar(Kf: float, grupos=("Head", "Hair", "Ears", "Face")) -> None:
    def pt(p):
        return (p[0] * Kf, HB + (p[1] - HB) * Kf, p[2] * Kf)
    for c in M.cubos:
        if c.grupo in grupos:
            c.a, c.b = pt(c.a), pt(c.b)
            if c.pivo is not None:
                c.pivo = pt(c.pivo)
escalar(K)


def limpar(im: Image.Image, m: int = 12) -> Image.Image:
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
    atlas.save(SAIDA / "kiza_v6_teste.png")
    (SAIDA / "Kiza_Misuchi_v6_teste.bbmodel").write_text(json.dumps(M.bbmodel(), ensure_ascii=False), encoding="utf-8")
    FUNDO = (255, 0, 255, 255)
    alvo = (0, 19.4, 0)
    for az, el, d, suf in ((0, -3, 118, "frente"), (35, 6, 118, "tq"), (90, 4, 118, "lado"), (180, 8, 120, "costas")):
        limpar(r.renderizar(M, r.camera(az, el, d, alvo), alvo, 560, 980, 27, FUNDO), 14).save(SAIDA / f"v6_{suf}.png")
    ra = (0, HB + (HT - HB) * K * 0.52, 0)
    for az, el, suf in ((0, 0, "rosto_frente"), (28, 4, "rosto_tq")):
        limpar(r.renderizar(M, r.camera(az, el, 46, ra), ra, 720, 720, 15, FUNDO), 10).save(SAIDA / f"v6_{suf}.png")
    print(f"ok: {len(M.cubos)} cubos")


if __name__ == "__main__":
    main()
