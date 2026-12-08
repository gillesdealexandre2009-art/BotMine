"""Prévia 3D das três coroas (rasterizador próprio em numpy + Pillow). Uso: python coroas_render.py [hero|vistas|tudo]"""
from __future__ import annotations

import math
import random
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

from coroas_modelo import COROAS, PALETAS, vertices

AQUI = Path(__file__).resolve().parent
SS = 3  # supersampling

FACES = [  # índices dos 8 cantos (i*4 + j*2 + k) por face, com a normal esperada
    ((0, 1, 3, 2), (-1, 0, 0)), ((4, 6, 7, 5), (1, 0, 0)),
    ((0, 4, 5, 1), (0, -1, 0)), ((2, 3, 7, 6), (0, 1, 0)),
    ((0, 2, 6, 4), (0, 0, -1)), ((1, 5, 7, 3), (0, 0, 1)),
]


def hex_rgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], dtype=float)


def normalizar(v):
    v = np.asarray(v, dtype=float)
    return v / (np.linalg.norm(v) + 1e-9)


class Camera:
    def __init__(self, alvo, dist, yaw, pitch, foco):
        y, p = math.radians(yaw), math.radians(pitch)
        self.alvo = np.array(alvo, dtype=float)
        self.pos = self.alvo + dist * np.array([math.sin(y) * math.cos(p), math.sin(p), -math.cos(y) * math.cos(p)])
        self.f = normalizar(self.alvo - self.pos)
        self.r = normalizar(np.cross(self.f, [0, 1, 0]))
        self.u = np.cross(self.r, self.f)
        self.foco = foco

    def proj(self, v):
        d = np.asarray(v) - self.pos
        z = d @ self.f
        return (d @ self.r) / z * self.foco, -(d @ self.u) / z * self.foco, z


def cena(modelo, cam, W, H, tema, luz_borda, *, so_silhueta=False, cor_silhueta=(0, 0, 0)):
    """Devolve (imagem RGBA da coroa, camada de brilho RGB) já em tamanho final."""
    paleta = modelo.paleta
    img = Image.new("RGBA", (W * SS, H * SS), (0, 0, 0, 0))
    glow = Image.new("RGB", (W * SS, H * SS), (0, 0, 0))
    d, dg = ImageDraw.Draw(img), ImageDraw.Draw(glow)
    key = normalizar((0.55, 0.85, -0.7))
    fill = normalizar((-0.8, 0.25, -0.5))
    borda = normalizar((-0.2, 0.35, 0.9))
    cor_borda = np.array(luz_borda, dtype=float)
    olho = cam.pos
    lista = []
    for cx in modelo.caixas:
        v = vertices(cx)
        centro = np.mean(v, axis=0)
        for idx, _ in FACES:
            q = [np.array(v[i]) for i in idx]
            n = normalizar(np.cross(q[1] - q[0], q[3] - q[0]))
            # a ordem dos cantos pode inverter a normal: orienta para fora da caixa
            c_face = np.mean(q, axis=0)
            if n @ (c_face - centro) < 0:
                n = -n
            if n @ (olho - c_face) <= 0:
                continue
            lista.append((np.linalg.norm(c_face - olho), q, n, cx))
    lista.sort(key=lambda t: -t[0])
    for dist, q, n, cx in lista:
        pts = []
        for p in q:
            sx, sy, _ = cam.proj(p)
            pts.append(((W / 2 + sx) * SS, (H / 2 + sy) * SS))
        base = hex_rgb(paleta[cx.cor])
        if so_silhueta:
            col = tuple(int(c) for c in cor_silhueta) + (255,)
            d.polygon(pts, fill=col, outline=col)
            continue
        brilho = {"metal": 1.0, "gema": 1.15, "folha": 0.95, "fosco": 0.85, "magma": 1.2}.get(cx.mat, 1.0)
        difuso = 0.34 + 0.62 * max(0.0, n @ key) + 0.22 * max(0.0, n @ fill)
        cor = base * difuso * brilho
        cor += cor_borda * 0.55 * max(0.0, n @ borda) ** 1.5  # luz de contorno colorida
        if cx.mat in ("metal", "gema"):  # brilho especular
            meio = normalizar(key + normalizar(olho - np.mean(q, axis=0)))
            cor += 255 * (0.5 if cx.mat == "gema" else 0.28) * max(0.0, n @ meio) ** (24 if cx.mat == "gema" else 14) * np.array([1.0, 0.98, 0.9])
        if cx.emissiva:
            cor = base * 1.05 + 16
        cor = np.clip(cor, 0, 255)
        corf = tuple(int(c) for c in cor) + (255,)
        contorno = tuple(int(c * (0.55 if cx.mat != "gema" else 0.7)) for c in cor) + (255,)
        d.polygon(pts, fill=corf, outline=contorno)
        if cx.emissiva:
            dg.polygon(pts, fill=tuple(int(c) for c in np.clip(base * 1.1, 0, 255)))
    img = img.resize((W, H), Image.LANCZOS)
    glow = glow.resize((W, H), Image.LANCZOS)
    return img, glow


# ------------------------------------------------------------------------------------------------ cenários
def degrade(W, H, topo, base):
    t = np.linspace(0, 1, H)[:, None, None]
    a = np.array(topo, dtype=float)[None, None, :]
    b = np.array(base, dtype=float)[None, None, :]
    arr = (a * (1 - t) + b * t) * np.ones((1, W, 1))
    return Image.fromarray(arr.astype(np.uint8), "RGB").convert("RGBA")


def luz_radial(W, H, cx, cy, raio, cor, forca):
    yy, xx = np.mgrid[0:H, 0:W]
    d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2) / raio
    a = np.clip(1 - d, 0, 1) ** 2.2 * forca
    arr = np.zeros((H, W, 4), dtype=np.uint8)
    arr[..., 0], arr[..., 1], arr[..., 2] = cor
    arr[..., 3] = np.clip(a * 255, 0, 255).astype(np.uint8)
    return Image.fromarray(arr, "RGBA")


def vinheta(W, H, forca=0.65):
    yy, xx = np.mgrid[0:H, 0:W]
    d = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H * 0.46) / (H * 0.62)) ** 2)
    a = np.clip((d - 0.55) / 0.75, 0, 1) ** 1.5 * forca
    arr = np.zeros((H, W, 4), dtype=np.uint8)
    arr[..., 3] = (a * 255).astype(np.uint8)
    return Image.fromarray(arr, "RGBA")


def fundo_overworld(W, H, rnd):
    im = degrade(W, H, (6, 22, 16), (10, 44, 30))
    im.alpha_composite(luz_radial(W, H, W * 0.5, H * 0.18, W * 0.9, (120, 255, 200), 0.34))
    d = ImageDraw.Draw(im, "RGBA")
    # raios de luz entre as copas
    for x0, larg in ((0.16, 0.05), (0.36, 0.07), (0.68, 0.06), (0.84, 0.04)):
        d.polygon([(W * x0, 0), (W * (x0 + larg), 0), (W * (x0 + larg + 0.17), H * 0.78), (W * (x0 + 0.07), H * 0.78)], fill=(170, 255, 215, 16))
    # camadas de floresta (troncos grossos e copas quadradas, estilo bloco)
    for camada, (alt, cor, n) in enumerate(((0.78, (12, 52, 36, 255), 6), (0.86, (8, 36, 26, 255), 7), (0.94, (4, 22, 15, 255), 6))):
        for i in range(n):
            x = (i + rnd.random() * 0.6) / n * W
            tw = W * (0.028 + 0.012 * (2 - camada))
            d.rectangle([x, H * alt - H * 0.35, x + tw, H], fill=cor)
            copa = W * (0.12 + 0.03 * (2 - camada))
            for k in range(3):
                d.rectangle([x + tw / 2 - copa / 2 + k * copa * 0.08, H * alt - H * (0.42 + k * 0.045), x + tw / 2 + copa / 2 - k * copa * 0.08, H * alt - H * (0.36 + k * 0.045)], fill=cor)
    # esporos de luz
    for _ in range(46):
        x, y, r = rnd.random() * W, rnd.random() * H * 0.8, rnd.choice((1.2, 1.8, 2.6))
        d.ellipse([x - r, y - r, x + r, y + r], fill=(160, 255, 210, rnd.randint(70, 170)))
    return im


def fundo_nether(W, H, rnd):
    im = degrade(W, H, (26, 6, 8), (70, 14, 12))
    im.alpha_composite(luz_radial(W, H, W * 0.5, H * 0.95, W * 1.0, (255, 80, 30), 0.55))
    im.alpha_composite(luz_radial(W, H, W * 0.5, H * 0.42, W * 0.7, (216, 41, 53), 0.2))
    d = ImageDraw.Draw(im, "RGBA")
    # fortaleza distante: torres e muralha em pedra escura
    x = 0
    while x < W:
        w = W * rnd.uniform(0.06, 0.12)
        h = H * rnd.uniform(0.10, 0.36)
        d.rectangle([x, H * 0.82 - h, x + w, H], fill=(26, 12, 14, 255))
        for k in range(int(w // (W * 0.018))):  # ameias
            if k % 2 == 0:
                d.rectangle([x + k * W * 0.018, H * 0.82 - h - H * 0.012, x + (k + 1) * W * 0.018, H * 0.82 - h], fill=(26, 12, 14, 255))
        if rnd.random() < 0.55:  # janela acesa
            d.rectangle([x + w * 0.4, H * 0.82 - h * 0.6, x + w * 0.55, H * 0.82 - h * 0.45], fill=(255, 120, 40, 200))
        x += w
    d.rectangle([0, H * 0.9, W, H], fill=(18, 8, 8, 255))
    # rio de magma
    for i in range(7):
        y = H * (0.9 + i * 0.014)
        d.rectangle([0, y, W, y + H * 0.006], fill=(255, 110 + i * 10, 40, 150))
    # brasas
    for _ in range(70):
        x, y, r = rnd.random() * W, H * (0.2 + rnd.random() * 0.75), rnd.choice((1.1, 1.8, 2.5))
        d.ellipse([x - r, y - r, x + r, y + r], fill=(255, rnd.randint(110, 190), 50, rnd.randint(80, 220)))
    return im


def fundo_end(W, H, rnd):
    im = degrade(W, H, (8, 5, 20), (24, 14, 50))
    im.alpha_composite(luz_radial(W, H, W * 0.5, H * 0.38, W * 0.85, (150, 97, 232), 0.34))
    d = ImageDraw.Draw(im, "RGBA")
    for _ in range(160):  # estrelas
        x, y = rnd.random() * W, rnd.random() * H * 0.85
        r = rnd.choice((0.8, 1.0, 1.4, 2.0))
        d.ellipse([x - r, y - r, x + r, y + r], fill=(235, 220, 255, rnd.randint(70, 230)))
    # pilares de obsidiana e ilhas de pedra do End
    for x, w, h in ((0.1, 0.045, 0.52), (0.82, 0.05, 0.42), (0.9, 0.035, 0.3), (0.02, 0.03, 0.26)):
        d.rectangle([W * x, H * (0.9 - h), W * (x + w), H], fill=(12, 8, 22, 255))
        d.rectangle([W * x - 3, H * (0.9 - h) - 6, W * (x + w) + 3, H * (0.9 - h)], fill=(150, 97, 232, 90))
    for cx, cy, rw in ((0.28, 0.82, 0.16), (0.72, 0.78, 0.2), (0.5, 0.93, 0.34)):
        d.polygon([(W * (cx - rw), H * cy), (W * (cx + rw), H * cy), (W * (cx + rw * 0.5), H * (cy + 0.08)), (W * cx, H * (cy + 0.2)), (W * (cx - rw * 0.5), H * (cy + 0.08))], fill=(30, 22, 44, 255))
        d.rectangle([W * (cx - rw), H * cy - 3, W * (cx + rw), H * cy], fill=(200, 190, 140, 70))
    # cristais ao longe
    for x, h in ((0.2, 0.11), (0.62, 0.15), (0.78, 0.1), (0.38, 0.08)):
        d.polygon([(W * x, H * 0.84), (W * (x + 0.02), H * (0.84 - h)), (W * (x + 0.04), H * 0.84)], fill=(190, 150, 255, 120))
    return im


def painel(chave, W, H, textos, cam_yaw=24, cam_pitch=14, so_silhueta=False):
    rnd = random.Random(7 + len(chave))
    modelo = COROAS[chave]()
    fundo = {"verdant": fundo_overworld, "infernal": fundo_nether, "void": fundo_end}[chave](W, H, rnd)
    tema = {"verdant": ((141, 255, 208), (32, 201, 120)), "infernal": ((255, 106, 50), (216, 41, 53)), "void": ((216, 185, 255), (150, 97, 232))}[chave]
    alvo_y = {"verdant": 5.0, "infernal": 5.6, "void": 8.0}[chave]
    dist = {"verdant": 46, "infernal": 46, "void": 56}[chave]
    foco = W * 0.56 * (46 / dist) * 3.3
    cam = Camera((0, alvo_y, -0.5), dist, cam_yaw, cam_pitch, foco)
    img, glow = cena(modelo, cam, W, H, chave, tema[1], so_silhueta=so_silhueta)
    if so_silhueta:
        base = Image.new("RGBA", (W, H), (236, 230, 220, 255))
        base.alpha_composite(img)
        return base
    # centro da coroa na tela
    sx, sy, _ = cam.proj((0, alvo_y, 0))
    cxp, cyp = W / 2 + sx, H / 2 + sy
    quadro = fundo.copy()
    quadro.alpha_composite(luz_radial(W, H, cxp, cyp, W * 0.62, tema[0], 0.30))
    # sombra suave no chão e halo
    sombra = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ds = ImageDraw.Draw(sombra)
    ds.ellipse([cxp - W * 0.22, cyp + H * 0.27, cxp + W * 0.22, cyp + H * 0.31], fill=(0, 0, 0, 120))
    quadro.alpha_composite(sombra.filter(ImageFilter.GaussianBlur(W * 0.02)))
    # brilho das peças emissivas (por trás e por cima da coroa)
    g1 = glow.filter(ImageFilter.GaussianBlur(W * 0.018))
    g2 = glow.filter(ImageFilter.GaussianBlur(W * 0.05))
    base_rgb = quadro.convert("RGB")
    base_rgb = ImageChops.add(base_rgb, g2.point(lambda v: int(v * 0.9)))
    quadro = base_rgb.convert("RGBA")
    quadro.alpha_composite(img)
    base_rgb = ImageChops.add(quadro.convert("RGB"), g1.point(lambda v: int(v * 0.55)))
    quadro = base_rgb.convert("RGBA")
    quadro.alpha_composite(vinheta(W, H))
    rodape = degrade(W, int(H * 0.30), (0, 0, 0), (0, 0, 0))
    arr = np.zeros((int(H * 0.30), W, 4), dtype=np.uint8)
    arr[..., 3] = (np.linspace(0, 1, int(H * 0.30)) ** 0.8 * 235).astype(np.uint8)[:, None]
    quadro.alpha_composite(Image.fromarray(arr, 'RGBA'), (0, H - int(H * 0.30)))
    # textos
    d = ImageDraw.Draw(quadro)
    f1 = ImageFont.truetype("C:/Windows/Fonts/georgiab.ttf", int(W * 0.062))
    f2 = ImageFont.truetype("C:/Windows/Fonts/georgia.ttf", int(W * 0.034))
    f3 = ImageFont.truetype("C:/Windows/Fonts/georgiai.ttf", int(W * 0.03))
    t1, t2, t3 = textos
    for txt, fonte, y, cor in ((t1, f1, H * 0.80, tema[0]), (t2, f2, H * 0.875, (225, 225, 225)), (t3, f3, H * 0.925, tuple(int(c * 0.8) for c in tema[0]))):
        w = d.textlength(txt, font=fonte)
        d.text(((W - w) / 2 + 2, y + 2), txt, font=fonte, fill=(0, 0, 0, 255))
        d.text(((W - w) / 2, y), txt, font=fonte, fill=cor)
    return quadro


TEXTOS = {
    "verdant": ("VERDANT REGALIA", "Rei do Overworld", "ouro envelhecido · esmeralda · galhos"),
    "infernal": ("INFERNAL SOVEREIGN", "Rei do Nether", "metal negro · rubi · chama congelada"),
    "void": ("VOID EMPEROR", "Rei do The End", "platina · ametista · fragmentos"),
}


def hero(destino, W=900, H=1180):
    paineis = [painel(k, W, H, TEXTOS[k]) for k in ("verdant", "infernal", "void")]
    topo = 150
    rodape = 120
    tela = Image.new("RGBA", (W * 3 + 40, H + topo + 40 + rodape), (8, 8, 10, 255))
    for i, p in enumerate(paineis):
        tela.paste(p, (20 + i * W, topo))
    d = ImageDraw.Draw(tela)
    ft = ImageFont.truetype("C:/Windows/Fonts/georgiab.ttf", 64)
    fs = ImageFont.truetype("C:/Windows/Fonts/georgiai.ttf", 30)
    t = "THE THREE CROWNS"
    s = "Three dimensions. Three rulers. One world."
    d.text(((tela.width - d.textlength(t, font=ft)) / 2, 22), t, font=ft, fill=(232, 214, 160))
    d.text(((tela.width - d.textlength(s, font=fs)) / 2, 102), s, font=fs, fill=(170, 170, 176))
    regra = "Mate um rei e roube metade do tempo dele."
    sub = "O trono é conquistado pelo tempo e pode ser tomado na espada: quem derrota o rei na própria dimensão leva metade do tempo acumulado dele."
    fr = ImageFont.truetype("C:/Windows/Fonts/georgiab.ttf", 46)
    fp = ImageFont.truetype("C:/Windows/Fonts/georgiai.ttf", 27)
    sim = ImageFont.truetype("C:/Windows/Fonts/seguisym.ttf", 44)
    ytxt = H + topo + 40
    larg = d.textlength("⚔  ", font=sim) + d.textlength(regra, font=fr)
    x0 = (tela.width - larg) / 2
    d.text((x0, ytxt + 2), "⚔", font=sim, fill=(255, 215, 120))
    d.text((x0 + d.textlength("⚔  ", font=sim), ytxt), regra, font=fr, fill=(255, 215, 120))
    d.text(((tela.width - d.textlength(sub, font=fp)) / 2, ytxt + 66), sub, font=fp, fill=(170, 170, 176))
    tela.convert("RGB").save(destino)


def vistas(destino, W=520, H=640):
    """Folha de modelo: frente, 3/4, lado, trás e de cima, de cada coroa, mais a silhueta (sem cor) para provar que são diferentes."""
    angulos = [("frente", 0, 12), ("3/4", 38, 16), ("lado", 90, 10), ("trás", 180, 12), ("cima", 25, 62)]
    tela = Image.new("RGB", (W * len(angulos), H * 4 + 60), (14, 14, 16))
    d = ImageDraw.Draw(tela)
    fonte = ImageFont.truetype("C:/Windows/Fonts/georgia.ttf", 26)
    for l, k in enumerate(("verdant", "infernal", "void")):
        for c, (nome, yaw, pit) in enumerate(angulos):
            p = painel(k, W, H, ("", "", ""), yaw, pit)
            tela.paste(p.convert("RGB"), (c * W, l * H))
            if l == 0:
                d.text((c * W + 14, 10), nome, font=fonte, fill=(255, 255, 255))
    # linha de silhuetas de frente: mesmo sem cor dá para saber qual é de qual dimensão
    for c, k in enumerate(("verdant", "infernal", "void")):
        p = painel(k, W, H, ("", "", ""), 0, 8, so_silhueta=True)
        tela.paste(p.convert("RGB"), (c * W, 3 * H))
    d.text((14, 3 * H + 10), "silhuetas (sem cor)", font=fonte, fill=(20, 20, 20))
    tela.save(destino)


if __name__ == "__main__":
    modo = sys.argv[1] if len(sys.argv) > 1 else "tudo"
    if modo in ("hero", "tudo"):
        hero(AQUI / "the_three_crowns.png")
    if modo in ("vistas", "tudo"):
        vistas(AQUI / "the_three_crowns_vistas.png")
    print("ok")
