#!/usr/bin/env python3
"""Imagens para o anúncio da Jukebox Vulpus: render 3D da jukebox (raycast da própria geometria e textura do pack), os 3 discos e o quadro "como obter".

Uso, a partir de addon/:   python tools/render_jukebox.py
Escreve em docs/anuncio_jukebox/: jukebox_render.png, discos.png, como_obter.png
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import gerar_jukebox as G  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
RP = RAIZ / "vulpus_rp"
SAIDA = RAIZ / "docs" / "anuncio_jukebox"

BRILHANTES = {"laranja", "amarelo", "verde", "vermelho"}  # cores que acendem (neon)


def caixas():
    """Lista de caixas (origem, tamanho, faces) no espaço do mundo: parte de baixo em y 0..16 e a de cima em y 16..32."""
    geo = G.geometrias()["minecraft:geometry"]
    saida = []
    for g, subida in ((geo[0], 0), (geo[1], 16)):
        for osso in g["bones"]:
            for c in osso["cubes"]:
                o = [c["origin"][0], c["origin"][1] + subida, c["origin"][2]]
                saida.append((o, c["size"], c["uv"]))
    return saida


def cor_do_pixel(tex: Image.Image, face: dict, u: float, v: float):
    x, y = face["uv"]
    w, h = face["uv_size"]
    px = tex.getpixel((int(min(tex.width - 1, x + min(max(u, 0), 0.999) * w)), int(min(tex.height - 1, y + min(max(v, 0), 0.999) * h))))
    return px


def render(largura=900, altura=1500, yaw=32.0, pitch=18.0) -> Image.Image:
    tex = G.textura()
    cx = np.array([0.0, 14.0, 0.0])  # centro olhado
    a, p = math.radians(yaw), math.radians(pitch)
    # a câmera fica na frente (lado -z) girada de yaw e acima
    d = np.array([-math.sin(a) * math.cos(p), -math.sin(p), math.cos(a) * math.cos(p)])  # direção do olhar
    d /= np.linalg.norm(d)
    direita = np.cross(d, [0, 1, 0])
    direita /= np.linalg.norm(direita)
    cima = np.cross(direita, d)
    escala = 46.0 / altura  # unidades do mundo por pixel (cabe 32 + folga)
    ii, jj = np.meshgrid(np.arange(largura), np.arange(altura))
    xs = (ii - largura / 2) * escala * 1.0
    ys = (altura / 2 - jj) * escala * 1.0
    orig = cx[None, None, :] + direita[None, None, :] * xs[..., None] + cima[None, None, :] * ys[..., None] - d[None, None, :] * 200
    melhor = np.full((altura, largura), np.inf)
    rgb = np.zeros((altura, largura, 3), dtype=np.float32)
    emite = np.zeros((altura, largura), dtype=np.float32)
    alpha = np.zeros((altura, largura), dtype=bool)
    for o, s, faces in caixas():
        lo = np.array(o, dtype=float)
        hi = lo + np.array(s, dtype=float)
        with np.errstate(divide="ignore", invalid="ignore"):
            t1 = (lo[None, None, :] - orig) / d[None, None, :]
            t2 = (hi[None, None, :] - orig) / d[None, None, :]
        tmin = np.minimum(t1, t2)
        tmax = np.maximum(t1, t2)
        tin = np.nanmax(tmin, axis=2)
        tout = np.nanmin(tmax, axis=2)
        acerto = (tin <= tout) & (tin > 0) & (tin < melhor)
        if not acerto.any():
            continue
        eixo = np.nanargmax(tmin, axis=2)
        pto = orig + d[None, None, :] * tin[..., None]
        ys_, xs_ = np.nonzero(acerto)
        for y, x in zip(ys_, xs_):
            e = int(eixo[y, x])
            q = pto[y, x]
            # qual face: no eixo e, o lado de entrada é o lado de onde vem o raio
            sinal = d[e]
            if e == 0:
                nome = "west" if sinal > 0 else "east"
                u = (q[2] - lo[2]) / (hi[2] - lo[2]); v = 1 - (q[1] - lo[1]) / (hi[1] - lo[1])
                if nome == "east": u = 1 - u
            elif e == 1:
                nome = "down" if sinal > 0 else "up"
                u = (q[0] - lo[0]) / (hi[0] - lo[0]); v = (q[2] - lo[2]) / (hi[2] - lo[2])
            else:
                nome = "north" if sinal > 0 else "south"
                u = 1 - (q[0] - lo[0]) / (hi[0] - lo[0]); v = 1 - (q[1] - lo[1]) / (hi[1] - lo[1])
                if nome == "south": u = 1 - u
            f = faces.get(nome)
            if f is None:
                continue
            cor = cor_do_pixel(tex, f, u, v)
            claro = {"up": 1.0, "north": 0.92, "south": 0.7, "east": 0.8, "west": 0.62, "down": 0.45}[nome]
            nome_cor = next((k for k, c in G.CORES.items() if tuple(c) == tuple(cor[:3])), None)
            neon = nome_cor in BRILHANTES or (nome == "north" and (cor[1] > 200 and cor[0] < 190))  # neon e vitral/grade verdes acesos
            rgb[y, x] = np.array(cor[:3], dtype=np.float32) * (1.0 if neon else claro)
            emite[y, x] = 1.0 if neon else 0.0
            melhor[y, x] = tin[y, x]
            alpha[y, x] = True
    img = np.zeros((altura, largura, 4), dtype=np.uint8)
    img[..., :3] = np.clip(rgb, 0, 255).astype(np.uint8)
    img[..., 3] = np.where(alpha, 255, 0)
    peca = Image.fromarray(img, "RGBA")
    brilho = Image.fromarray((emite * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(26))
    brilho_cor = Image.new("RGBA", peca.size, (255, 170, 60, 0))
    brilho_cor.putalpha(brilho.point(lambda v: int(v * 0.9)))
    return peca, brilho_cor


def fundo(largura: int, altura: int) -> Image.Image:
    f = Image.new("RGBA", (largura, altura))
    px = f.load()
    for y in range(altura):
        k = y / altura
        for x in range(largura):
            dx = (x - largura / 2) / largura
            vig = max(0.0, 1 - (dx * dx * 2.2 + (k - 0.45) ** 2 * 1.4))
            px[x, y] = (int(18 + 46 * vig), int(12 + 22 * vig), int(34 + 56 * vig), 255)
    return f


def fonte(tam: int, negrito=True):
    for n in (("arialbd.ttf" if negrito else "arial.ttf"), "DejaVuSans-Bold.ttf"):
        try:
            return ImageFont.truetype(n, tam)
        except OSError:
            continue
    return ImageFont.load_default()


def centro(d: ImageDraw.ImageDraw, xy, texto, f, cor, sombra=True):
    x, y = xy
    w = d.textlength(texto, font=f)
    if sombra:
        d.text((x - w / 2 + 3, y + 3), texto, font=f, fill=(0, 0, 0, 160))
    d.text((x - w / 2, y), texto, font=f, fill=cor)


def imagem_jukebox():
    peca, brilho = render()
    L, A = peca.size
    img = fundo(1200, 1600)
    # sombra no chão
    sombra = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(sombra).ellipse((270, 1290, 930, 1400), fill=(0, 0, 0, 170))
    img.alpha_composite(sombra.filter(ImageFilter.GaussianBlur(18)))
    ox, oy = (1200 - L) // 2, 70
    img.alpha_composite(brilho, (ox, oy))
    img.alpha_composite(peca, (ox, oy))
    d = ImageDraw.Draw(img)
    centro(d, (600, 22), "JUKEBOX VULPUS", fonte(58), (255, 214, 120, 255))
    img.convert("RGB").save(SAIDA / "jukebox_render.png")


def imagem_discos():
    img = fundo(1500, 640)
    d = ImageDraw.Draw(img)
    centro(d, (750, 26), "AS 3 MÚSICAS DOS GUARDIÕES", fonte(50), (255, 214, 120, 255))
    infos = [("laco_ambar", "Laço de Âmbar", "Aliança · Tribalistas", "Andar 1"), ("ecos_cidade", "Ecos da Cidade", "Poesia Acústica #2 · Sobre Nós", "Andar 2"),
             ("canto_aguas", "Canto das Águas", "Taka · Maré (feat. Anny)", "Andar 3")]
    for i, (k, nome, quem, andar) in enumerate(infos):
        cx = 250 + i * 500
        disco = Image.open(RP / "textures" / "vulpus" / "itens" / f"disco_{k}.png").convert("RGBA").resize((256, 256), Image.NEAREST)
        halo = Image.new("RGBA", img.size, (0, 0, 0, 0))
        ImageDraw.Draw(halo).ellipse((cx - 170, 170, cx + 170, 510), fill=(255, 200, 100, 70))
        img.alpha_composite(halo.filter(ImageFilter.GaussianBlur(30)))
        img.alpha_composite(disco, (cx - 128, 220))
        centro(d, (cx, 495), nome, fonte(40), (255, 255, 255, 255))
        centro(d, (cx, 548), quem, fonte(24, False), (200, 190, 230, 255), sombra=False)
        centro(d, (cx, 585), f"guardião do {andar.lower()}", fonte(26), (255, 190, 90, 255), sombra=False)
    img.convert("RGB").save(SAIDA / "discos.png")


def icone(nome: str) -> Image.Image:
    """Ícones 16x16 simples dos ingredientes (aproximações em pixel art, não são as texturas do jogo)."""
    im = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    if nome == "ouro":
        d.polygon([(2, 11), (5, 5), (14, 5), (11, 11)], fill=(250, 214, 60, 255), outline=(160, 110, 20, 255))
        d.line([(5, 6), (12, 6)], fill=(255, 245, 160, 255))
    elif nome == "glowstone":
        d.rectangle((2, 2, 13, 13), fill=(244, 200, 110, 255), outline=(160, 110, 50, 255))
        for x, y in ((4, 4), (9, 5), (6, 9), (11, 10), (4, 11)):
            d.point((x, y), fill=(255, 245, 190, 255))
    elif nome == "tabuas":
        d.rectangle((1, 2, 14, 13), fill=(176, 132, 82, 255), outline=(96, 66, 36, 255))
        for y in (5, 8, 11):
            d.line([(2, y), (13, y)], fill=(130, 94, 56, 255))
    elif nome == "redstone":
        for x, y in ((4, 9), (6, 7), (8, 9), (10, 6), (7, 11), (11, 10), (5, 5)):
            d.rectangle((x, y, x + 1, y + 1), fill=(220, 30, 30, 255))
    elif nome == "jukebox":
        d.rectangle((1, 2, 14, 14), fill=(112, 70, 44, 255), outline=(60, 36, 22, 255))
        d.ellipse((5, 4, 10, 9), fill=(24, 22, 26, 255))
        d.point((7, 6), fill=(214, 163, 52, 255))
        d.rectangle((4, 11, 11, 12), fill=(60, 36, 22, 255))
    return im


def imagem_como_obter():
    img = fundo(1600, 1000)
    d = ImageDraw.Draw(img)
    centro(d, (800, 24), "COMO TER A SUA JUKEBOX E AS MÚSICAS", fonte(54), (255, 214, 120, 255))
    # --- cartão 1: receita
    def cartao(x, y, w, h, titulo, num):
        d.rounded_rectangle((x, y, x + w, y + h), 22, fill=(30, 22, 50, 235), outline=(255, 190, 90, 255), width=3)
        d.ellipse((x + 22, y + 20, x + 82, y + 80), fill=(255, 190, 90, 255))
        centro(d, (x + 52, y + 24), str(num), fonte(40), (40, 24, 8, 255), sombra=False)
        d.text((x + 100, y + 30), titulo, font=fonte(36), fill=(255, 255, 255, 255))
    cartao(40, 120, 740, 840, "FABRIQUE", 1)
    pad = [["ouro", "glowstone", "ouro"], ["tabuas", "jukebox", "tabuas"], ["tabuas", "redstone", "tabuas"]]
    gx, gy, cel = 90, 300, 112
    for r in range(3):
        for c in range(3):
            x0, y0 = gx + c * (cel + 8), gy + r * (cel + 8)
            d.rectangle((x0, y0, x0 + cel, y0 + cel), fill=(52, 42, 78, 255), outline=(120, 100, 160, 255), width=3)
            ic = icone(pad[r][c]).resize((84, 84), Image.NEAREST)
            img.alpha_composite(ic, (x0 + 14, y0 + 14))
    d.polygon([(470, 500), (520, 540), (470, 580)], fill=(255, 190, 90, 255))
    d.rectangle((432, 530, 480, 550), fill=(255, 190, 90, 255))
    peca, brilho = render(260, 450, 32, 18)
    img.alpha_composite(brilho, (520, 330))
    img.alpha_composite(peca, (520, 330))
    legenda = ["Barra de ouro", "Glowstone", "Tábuas (qualquer)", "Jukebox comum", "Redstone"]
    d.text((90, 800), "Na mesa de trabalho: 2 barras de ouro,", font=fonte(28, False), fill=(235, 228, 250, 255))
    d.text((90, 840), "glowstone, 4 tábuas (qualquer), jukebox", font=fonte(28, False), fill=(235, 228, 250, 255))
    d.text((90, 880), "comum e redstone.", font=fonte(28, False), fill=(235, 228, 250, 255))
    # --- cartão 2: guardiões e discos
    cartao(820, 120, 740, 400, "DERROTE OS GUARDIÕES", 2)
    for i, (k, andar) in enumerate((("laco_ambar", "Andar 1"), ("ecos_cidade", "Andar 2"), ("canto_aguas", "Andar 3"))):
        cx = 930 + i * 220
        disco = Image.open(RP / "textures" / "vulpus" / "itens" / f"disco_{k}.png").convert("RGBA").resize((128, 128), Image.NEAREST)
        img.alpha_composite(disco, (cx - 64, 260))
        centro(d, (cx, 405), andar, fonte(30), (255, 190, 90, 255), sombra=False)
        centro(d, (cx, 445), "1 disco", fonte(22, False), (220, 210, 240, 255), sombra=False)
    # --- cartão 3: inserir
    cartao(820, 550, 740, 410, "INSIRA O DISCO NA JUKEBOX", 3)
    linhas = ["Segure o disco e abra a jukebox", "toque em  \"Inserir o disco\".", "", "O disco é usado uma vez e a música", "fica sua em QUALQUER jukebox.", "", "Depois: fila, playlists, favoritas ♥"]
    for i, ln in enumerate(linhas):
        d.text((870, 660 + i * 38), ln, font=fonte(29, False), fill=(235, 228, 250, 255))
    img.convert("RGB").save(SAIDA / "como_obter.png")


if __name__ == "__main__":
    SAIDA.mkdir(parents=True, exist_ok=True)
    imagem_jukebox()
    imagem_discos()
    imagem_como_obter()
    print("imagens em", SAIDA)
