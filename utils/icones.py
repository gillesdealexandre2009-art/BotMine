"""Ícones desenhados à mão (em código) para os painéis e banners da Kiza: formas chapadas com contorno marrom, sem medalhão.
   python -m utils.icones            grava assets/painel/icones/<nome>.png (512 px) para os banners e para o cache dos painéis
Cada ícone é desenhado em 512x512 com contorno grosso e reduzido com LANCZOS (bordas suaves)."""
from __future__ import annotations

import math
import functools
from pathlib import Path

from PIL import Image, ImageDraw

PASTA = Path(__file__).resolve().parents[1] / "assets" / "painel" / "icones"
N = 512
TINTA = (52, 32, 18, 255)
OURO = (232, 178, 72, 255)
OURO_CLARO = (255, 226, 140, 255)
LARANJA = (226, 108, 26, 255)
BRASA = (247, 160, 62, 255)
CREME = (250, 238, 212, 255)
AZUL = (44, 92, 134, 255)
AZUL_CLARO = (120, 170, 205, 255)
MADEIRA = (120, 78, 44, 255)
MADEIRA_CLARA = (160, 108, 62, 255)
PRATA = (200, 205, 212, 255)
BRONZE = (196, 124, 70, 255)
W = 12  # espessura do contorno


def _novo() -> tuple[Image.Image, ImageDraw.ImageDraw]:
    im = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    return im, ImageDraw.Draw(im)


def _poli(d, pts, cor, contorno=TINTA, w=W):
    d.polygon(pts, fill=cor)
    d.line(list(pts) + [pts[0]], fill=contorno, width=w, joint="curve")
    for x, y in pts:
        d.ellipse((x - w // 2, y - w // 2, x + w // 2, y + w // 2), fill=contorno)


def _elipse(d, caixa, cor, contorno=TINTA, w=W):
    d.ellipse(caixa, fill=cor, outline=contorno, width=w)


def _estrela(cx, cy, r_ext, r_int, rot=-90):
    pts = []
    for i in range(10):
        r = r_ext if i % 2 == 0 else r_int
        a = math.radians(rot + i * 36)
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def _cauda_pts(cx, cy, escala=1.0, espelho=False, u0=0.0, u1=1.0):
    """Cauda de raposa: espinha em curva (Bezier) com largura variável. u0..u1 escolhe um trecho (a ponta creme)."""
    p0, p1, p2 = (-120, 150), (-170, -130), (130, -150)
    esq, dir_ = [], []
    n = 48
    for i in range(n + 1):
        u = u0 + (u1 - u0) * i / n
        x = (1 - u) ** 2 * p0[0] + 2 * (1 - u) * u * p1[0] + u * u * p2[0]
        y = (1 - u) ** 2 * p0[1] + 2 * (1 - u) * u * p1[1] + u * u * p2[1]
        dx = 2 * (1 - u) * (p1[0] - p0[0]) + 2 * u * (p2[0] - p1[0])
        dy = 2 * (1 - u) * (p1[1] - p0[1]) + 2 * u * (p2[1] - p1[1])
        L = math.hypot(dx, dy) or 1
        nx, ny = -dy / L, dx / L
        w = 16 * (1 - u) + 96 * math.sin(math.pi * u) ** 0.85
        esq.append((cx + (x + nx * w) * escala, cy + (y + ny * w) * escala))
        dir_.append((cx + (x - nx * w) * escala, cy + (y - ny * w) * escala))
    pts = esq + dir_[::-1]
    if espelho:
        pts = [(2 * cx - x, y) for x, y in pts]
    return pts


# ------------------------------------------------------------------------------------------------------------------ ícones
def moeda():
    im, d = _novo()
    _elipse(d, (50, 70, 462, 442), (200, 140, 52, 255))  # borda inferior (espessura)
    _elipse(d, (50, 54, 462, 426), OURO)
    d.ellipse((92, 92, 420, 388), outline=OURO_CLARO, width=14)
    # cauda de raposa gravada
    pts = _cauda_pts(256, 250, 0.5)
    d.polygon(pts, fill=(196, 130, 40, 255))
    d.line(pts + [pts[0]], fill=(150, 96, 28, 255), width=8, joint="curve")
    d.arc((70, 70, 440, 410), 200, 260, fill=(255, 245, 200, 255), width=12)
    return im


def nivel():
    im, d = _novo()
    _poli(d, [(96, 48), (416, 48), (416, 290), (256, 468), (96, 290)], AZUL)
    _poli(d, [(130, 84), (382, 84), (382, 278), (256, 416), (130, 278)], AZUL_CLARO, contorno=CREME, w=8)
    _poli(d, _estrela(256, 232, 92, 40), CREME, w=10)
    return im


def estrela():
    im, d = _novo()
    _poli(d, _estrela(256, 262, 230, 100), OURO)
    _poli(d, _estrela(256, 262, 140, 62), OURO_CLARO, contorno=(196, 130, 40, 255), w=8)
    return im


def fogueira():
    im, d = _novo()
    # toras cruzadas
    d.line((90, 440, 420, 380), fill=TINTA, width=70, joint="curve")
    d.line((90, 440, 420, 380), fill=MADEIRA, width=48)
    d.line((92, 382, 424, 440), fill=TINTA, width=70)
    d.line((92, 382, 424, 440), fill=MADEIRA_CLARA, width=48)
    for x, y in ((420, 380), (424, 440), (90, 440), (92, 382)):
        d.ellipse((x - 26, y - 26, x + 26, y + 26), fill=(218, 178, 120, 255), outline=TINTA, width=8)
    # chama
    ext = [(256, 40), (330, 150), (385, 240), (350, 340), (256, 396), (160, 340), (128, 250), (190, 170), (230, 100)]
    _poli(d, ext, LARANJA)
    _poli(d, [(256, 150), (318, 250), (300, 330), (256, 366), (208, 328), (196, 262), (236, 210)], BRASA, contorno=LARANJA, w=6)
    _poli(d, [(256, 250), (286, 304), (256, 340), (226, 304)], CREME, contorno=BRASA, w=5)
    return im


def bussola():
    im, d = _novo()
    _elipse(d, (36, 36, 476, 476), OURO)
    _elipse(d, (76, 76, 436, 436), CREME, w=10)
    for i in range(12):
        a = math.radians(i * 30)
        r0, r1 = (150, 175) if i % 3 == 0 else (160, 172)
        d.line((256 + r0 * math.sin(a), 256 - r0 * math.cos(a), 256 + r1 * math.sin(a), 256 - r1 * math.cos(a)), fill=TINTA, width=8)
    _poli(d, [(256, 96), (292, 256), (256, 270), (220, 256)], LARANJA, w=9)
    _poli(d, [(256, 416), (292, 256), (256, 242), (220, 256)], AZUL, w=9)
    d.ellipse((238, 238, 274, 274), fill=OURO_CLARO, outline=TINTA, width=7)
    return im


def pergaminho():
    im, d = _novo()
    d.rounded_rectangle((90, 70, 422, 442), radius=18, fill=CREME, outline=TINTA, width=W)
    for cy in (70, 442):  # rolos
        d.rounded_rectangle((60, cy - 36, 452, cy + 36), radius=36, fill=(224, 196, 150, 255), outline=TINTA, width=W)
        d.ellipse((60, cy - 30, 132, cy + 30), outline=TINTA, width=8)
    for i, y in enumerate(range(150, 380, 46)):
        d.line((136, y, 376 - (i % 3) * 36, y), fill=(150, 105, 55, 255), width=14)
    d.ellipse((330, 318, 396, 384), fill=LARANJA, outline=TINTA, width=8)
    return im


def lampiao():
    im, d = _novo()
    d.arc((196, 12, 316, 120), 180, 360, fill=TINTA, width=14)
    _poli(d, [(176, 118), (336, 118), (360, 168), (152, 168)], (82, 62, 46, 255))
    d.rounded_rectangle((158, 168, 354, 412), radius=26, fill=(255, 214, 120, 255), outline=TINTA, width=W)
    d.ellipse((190, 220, 322, 380), fill=(255, 238, 170, 255))
    _poli(d, [(256, 230), (294, 300), (256, 358), (218, 300)], BRASA, contorno=LARANJA, w=5)
    for x in (236, 276):
        pass
    d.line((256, 168, 256, 412), fill=TINTA, width=8)
    _poli(d, [(144, 412), (368, 412), (344, 464), (168, 464)], (82, 62, 46, 255))
    return im


def cauda():
    im, d = _novo()
    total = _cauda_pts(256, 290, 1.1)
    ponta = _cauda_pts(256, 290, 1.1, u0=0.7, u1=1.0)
    d.polygon(total, fill=LARANJA)
    d.polygon(ponta, fill=CREME)
    d.line(ponta[: len(ponta) // 2][:1] + ponta[len(ponta) // 2 - 1 : len(ponta) // 2 + 1], fill=TINTA, width=6)
    d.line(total + [total[0]], fill=TINTA, width=W, joint="curve")
    d.line((ponta[0], ponta[-1]), fill=TINTA, width=8)
    return im


def raposa():
    im, d = _novo()
    _poli(d, [(60, 40), (210, 150), (150, 250)], LARANJA)
    _poli(d, [(452, 40), (302, 150), (362, 250)], LARANJA)
    _poli(d, [(96, 90), (180, 150), (140, 200)], TINTA, w=4)
    _poli(d, [(416, 90), (332, 150), (372, 200)], TINTA, w=4)
    _poli(d, [(60, 150), (256, 112), (452, 150), (420, 330), (256, 470), (92, 330)], LARANJA)
    _poli(d, [(90, 270), (256, 240), (256, 470), (150, 400)], CREME, contorno=CREME, w=2)
    _poli(d, [(422, 270), (256, 240), (256, 470), (362, 400)], CREME, contorno=CREME, w=2)
    d.line([(60, 150), (256, 112), (452, 150), (420, 330), (256, 470), (92, 330), (60, 150)], fill=TINTA, width=W, joint="curve")
    for x in (178, 334):
        d.ellipse((x - 16, 214, x + 16, 262), fill=TINTA)
        d.ellipse((x - 5, 222, x + 3, 232), fill=CREME)
    _poli(d, [(224, 392), (288, 392), (256, 428)], TINTA, w=4)
    return im


def mascara():
    im, d = _novo()
    _poli(d, [(66, 36), (200, 130), (140, 224)], CREME)
    _poli(d, [(446, 36), (312, 130), (372, 224)], CREME)
    _poli(d, [(70, 140), (256, 98), (442, 140), (420, 330), (256, 476), (92, 330)], CREME)
    for lado in (-1, 1):  # marcas vermelhas
        cx = 256
        _poli(d, [(cx + lado * 40, 190), (cx + lado * 170, 170), (cx + lado * 150, 250), (cx + lado * 70, 270)], LARANJA, w=6)
        d.line((cx + lado * 130, 300, cx + lado * 86, 392), fill=LARANJA, width=14)
    for x in (186, 326):
        d.arc((x - 34, 220, x + 34, 290), 200, 340, fill=TINTA, width=10)
    _poli(d, [(228, 360), (284, 360), (256, 396)], TINTA, w=4)
    d.line([(70, 140), (256, 98), (442, 140), (420, 330), (256, 476), (92, 330), (70, 140)], fill=TINTA, width=W, joint="curve")
    return im


def presente():
    im, d = _novo()
    d.rounded_rectangle((70, 210, 442, 452), radius=16, fill=LARANJA, outline=TINTA, width=W)
    d.rounded_rectangle((52, 150, 460, 234), radius=14, fill=BRASA, outline=TINTA, width=W)
    d.rectangle((226, 150, 286, 452), fill=CREME, outline=TINTA, width=8)
    d.arc((136, 40, 256, 160), 100, 380, fill=TINTA, width=W + 4)
    d.arc((256, 40, 376, 160), 160, 440, fill=TINTA, width=W + 4)
    d.arc((142, 46, 252, 154), 100, 380, fill=CREME, width=8)
    d.arc((260, 46, 370, 154), 160, 440, fill=CREME, width=8)
    return im


def medalha(cor=OURO, destaque=OURO_CLARO):
    im, d = _novo()
    _poli(d, [(150, 250), (230, 250), (196, 470), (150, 400), (96, 440)], AZUL, w=10)
    _poli(d, [(362, 250), (282, 250), (316, 470), (362, 400), (416, 440)], LARANJA, w=10)
    _elipse(d, (86, 30, 426, 370), cor)
    d.ellipse((126, 70, 386, 330), outline=destaque, width=14)
    return im


def ouro():
    return medalha(OURO, OURO_CLARO)


def prata():
    return medalha(PRATA, (240, 244, 250, 255))


def bronze():
    return medalha(BRONZE, (232, 176, 126, 255))


def coroa():
    im, d = _novo()
    _poli(d, [(60, 400), (60, 150), (170, 260), (256, 100), (342, 260), (452, 150), (452, 400)], OURO)
    d.rounded_rectangle((60, 380, 452, 450), radius=14, fill=(200, 140, 52, 255), outline=TINTA, width=W)
    for x, y in ((60, 150), (256, 100), (452, 150)):
        d.ellipse((x - 26, y - 26, x + 26, y + 26), fill=LARANJA, outline=TINTA, width=9)
    return im


def pinheiro():
    im, d = _novo()
    d.rectangle((226, 400, 286, 480), fill=MADEIRA, outline=TINTA, width=10)
    for topo, base, meia in ((30, 190, 100), (120, 300, 140), (210, 410, 180)):
        _poli(d, [(256, topo), (256 + meia, base), (256 - meia, base)], (58, 98, 64, 255) if topo != 120 else (72, 116, 76, 255))
    return im


def caveira():
    im, d = _novo()
    _poli(d, [(166, 296), (346, 296), (336, 440), (176, 440)], CREME)  # mandíbula
    _elipse(d, (86, 40, 426, 340), CREME)  # crânio
    d.ellipse((146, 166, 232, 252), fill=TINTA)  # olhos
    d.ellipse((280, 166, 366, 252), fill=TINTA)
    d.polygon([(256, 262), (232, 312), (280, 312)], fill=TINTA)  # nariz
    for x in (216, 256, 296):  # dentes
        d.line((x, 372, x, 436), fill=TINTA, width=9)
    d.line((176, 372, 336, 372), fill=TINTA, width=9)
    return im


ICONES = [caveira, moeda, nivel, estrela, fogueira, bussola, pergaminho, lampiao, cauda, raposa, mascara, presente, ouro, prata, bronze, coroa, pinheiro]


@functools.lru_cache(maxsize=64)
def desenhar(nome: str, lado: int) -> Image.Image:
    fn = next((f for f in ICONES if f.__name__ == nome), None)
    if fn is None:
        return Image.new("RGBA", (lado, lado), (0, 0, 0, 0))
    return fn().resize((lado, lado), Image.LANCZOS)


if __name__ == "__main__":
    PASTA.mkdir(parents=True, exist_ok=True)
    for antigo in PASTA.glob("*.webp"):
        antigo.unlink()
    for f in ICONES:
        f().save(PASTA / f"{f.__name__}.png")
        print(f.__name__)
