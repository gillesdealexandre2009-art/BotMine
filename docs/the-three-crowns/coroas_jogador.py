"""Como fica um rei no jogo: jogador de Minecraft com a coroa flutuando, o nome em cima da cabeça e a linha do chat com o prefixo. Uso: python coroas_jogador.py"""
from __future__ import annotations

import random
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

import coroas_render as R
import coroas_skin as SK
from coroas_modelo import COROAS, Modelo, vestivel

AQUI = Path(__file__).resolve().parent
ALTURA_CABECA = 32  # topo da cabeça do jogador, em pixels do modelo
FLUTUA = 3  # a coroa paira 3 px acima da cabeça

SKINS = {  # (cabelo, pele, camisa, calça, sapato, olhos): três skins só para variar
    "verdant": ("#4A2E1B", "#E9B98F", "#2E7D4F", "#3B4A6B", "#2A2A2E", "#2D5B3C"),
    "infernal": ("#1B1B1F", "#D9A57C", "#8A2530", "#2B2B33", "#171717", "#6B1F1F"),
    "void": ("#CFC4F2", "#F0CDB0", "#3A2B6B", "#232338", "#14141C", "#5A3FA0"),
}
SKIN_DIR = Path("C:/Users/Desktop/Downloads/SKINS")
SKIN_ARQ = {"verdant": "9a023009e7cffce6.png", "infernal": "1feaa22302a26c04.png", "void": "fcabe30d5c0a2598.png"}  # Dream, Technoblade, Wemmbu
NOMES = {"verdant": "Dream", "infernal": "Technoblade", "void": "Wemmbu"}
TIMES = {"verdant": ("LEAF", (140, 235, 120)), "infernal": ("PIGS", (255, 150, 190)), "void": ("NOVA", (120, 190, 255))}  # times imaginarios
TEMA = {  # cor do prefixo/nome, cor da mensagem, cor do brilho
    "verdant": ((32, 201, 120), (141, 255, 208)),
    "infernal": ((255, 106, 50), (255, 170, 140)),
    "void": ((184, 140, 255), (216, 185, 255)),
}
PREFIXO = {"verdant": "OVERWORLD", "infernal": "NETHER", "void": "THE END"}


def hexc(rgb):
    return "#%02X%02X%02X" % tuple(int(v) for v in rgb)


def jogador_com_coroa(chave: str, usar_vestivel: bool = True) -> Modelo:
    cabelo, pele, camisa, calca, sapato, olhos = SKINS[chave]
    coroa = vestivel(chave) if usar_vestivel else COROAS[chave]()
    pal = dict(coroa.paleta)
    pal.update({"cabelo": cabelo, "pele": pele, "camisa": camisa, "calca": calca, "sapato": sapato, "olho": olhos, "branco": "#F5F5F5",
                "pupila": "#15151A", "boca": "#A35D4A", "cabelo_esc": hexc(np.array([int(cabelo[i:i + 2], 16) for i in (1, 3, 5)]) * 0.75), "camisa_esc": hexc(np.array([int(camisa[i:i + 2], 16) for i in (1, 3, 5)]) * 0.8)})
    m = Modelo(f"jogador_{chave}", pal)
    # pernas, tronco, braços (medidas do Steve: 4x12x4, 8x12x4, 4x12x4)
    m.add(-4, 0, -2, 4, 12, 4, "calca")
    m.add(0, 0, -2, 4, 12, 4, "calca")
    m.add(-4, 0, -2.05, 4, 3, 4.1, "sapato")
    m.add(0, 0, -2.05, 4, 3, 4.1, "sapato")
    m.add(-4, 12, -2, 8, 12, 4, "camisa")
    m.add(-4, 20.5, -2.05, 8, 3.5, 4.1, "camisa_esc")  # gola/ombro mais escuro
    m.add(-8, 12, -2, 4, 12, 4, "camisa")
    m.add(4, 12, -2, 4, 12, 4, "camisa")
    m.add(-8, 12, -2, 4, 3, 4.05, "pele")
    m.add(4, 12, -2, 4, 3, 4.05, "pele")
    # cabeça 8x8x8 (y de 24 a 32) com rosto na frente (-z)
    m.add(-4, 24, -4, 8, 8, 8, "pele")
    m.add(-4.1, 29.4, -4.1, 8.2, 2.7, 8.2, "cabelo")
    m.add(-4.1, 24.5, 3.7, 8.2, 6, 0.5, "cabelo")
    m.add(-4.1, 29.4, -4.1, 1.2, 1.6, 0.4, "cabelo_esc")
    m.add(2.9, 29.4, -4.1, 1.2, 1.6, 0.4, "cabelo_esc")
    for sx in (-2.7, 1.0):
        m.add(sx, 26.4, -4.1, 1.7, 1.0, 0.3, "branco")
        m.add(sx + (0.7 if sx < 0 else 0.0), 26.4, -4.15, 1.0, 1.0, 0.3, "olho")
        m.add(sx + (0.9 if sx < 0 else 0.2), 26.55, -4.2, 0.55, 0.7, 0.3, "pupila")
    m.add(-1.0, 24.9, -4.1, 2.0, 0.6, 0.3, "boca")
    # a coroa, trazida do modelo original e levantada para cima da cabeça
    dy = (ALTURA_CABECA - 2.6) if usar_vestivel else (ALTURA_CABECA + FLUTUA)  # vestível: a base abraça o alto da cabeça; exposição: paira
    for c in coroa.caixas:
        x, y, z = c.o
        rot = [(e, g, (p[0], p[1] + dy, p[2])) for e, g, p in c.rot]
        m.add(x, y + dy, z, *c.s, c.cor, rot=rot, emissiva=c.emissiva, mat=c.mat, grupo=c.grupo)
    return m


def coroa_na_cabeca(chave: str) -> Modelo:
    """So a coroa vestivel, levantada ate o alto da cabeca (a skin e desenhada a parte)."""
    coroa = vestivel(chave)
    m = Modelo(f"coroa_{chave}", dict(coroa.paleta))
    dy = ALTURA_CABECA + 1.4  # base da coroa pousa no topo da cabeça (com a camada do cabelo)
    for c in coroa.caixas:
        x, y, z = c.o
        rot = [(e, g, (p[0], p[1] + dy, p[2])) for e, g, p in c.rot]
        m.add(x, y + dy, z, *c.s, c.cor, rot=rot, emissiva=c.emissiva, mat=c.mat, grupo=c.grupo)
    return m


def particulas(d, cx, cy, chave, rnd, W):
    cor = {"verdant": [(141, 255, 208), (120, 230, 140)], "infernal": [(255, 140, 50), (255, 190, 90)], "void": [(216, 185, 255), (255, 255, 255)]}[chave]
    for _ in range(26):
        x = cx + rnd.gauss(0, W * 0.07)
        y = cy - abs(rnd.gauss(0, W * 0.1)) - W * 0.02
        r = rnd.choice((1.5, 2.2, 3.0))
        c = rnd.choice(cor)
        d.ellipse([x - r, y - r, x + r, y + r], fill=c + (rnd.randint(90, 220),))


def quadro(chave, W=900, H=1000):
    rnd = random.Random(11 + len(chave))
    fundo = {"verdant": R.fundo_overworld, "infernal": R.fundo_nether, "void": R.fundo_end}[chave](W, H, rnd)
    modelo = coroa_na_cabeca(chave)
    cam = R.Camera((0, 27, 0), 82, 14, 7, W * 1.02)
    img, glow = R.cena(modelo, cam, W, H, chave, TEMA[chave][0])
    corpo = SK.renderizar(SKIN_DIR / SKIN_ARQ[chave], cam, W, H, TEMA[chave][0])
    sx, sy, _ = cam.proj((0, 40, 0))
    cx, cy = W / 2 + sx, H / 2 + sy
    q = fundo.copy()
    q.alpha_composite(R.luz_radial(W, H, cx, cy + H * 0.12, W * 0.7, TEMA[chave][1], 0.26))
    chao = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(chao).ellipse([W / 2 - W * 0.2, H * 0.83, W / 2 + W * 0.2, H * 0.865], fill=(0, 0, 0, 150))
    q.alpha_composite(chao.filter(ImageFilter.GaussianBlur(10)))
    rgb = ImageChops.add(q.convert("RGB"), glow.filter(ImageFilter.GaussianBlur(W * 0.045)).point(lambda v: int(v * 0.9)))
    q = rgb.convert("RGBA")
    q.alpha_composite(corpo)
    q.alpha_composite(img)
    rgb = ImageChops.add(q.convert("RGB"), glow.filter(ImageFilter.GaussianBlur(W * 0.014)).point(lambda v: int(v * 0.5)))
    q = rgb.convert("RGBA")
    q.alpha_composite(R.vinheta(W, H, 0.7))
    d = ImageDraw.Draw(q, "RGBA")
    particulas(d, cx, cy + H * 0.05, chave, rnd, W)
    # nome em cima da cabeça, como o jogo mostra (fundo escuro translúcido)
    simb = ImageFont.truetype("C:/Windows/Fonts/seguisym.ttf", 34)
    fn = ImageFont.truetype("C:/Windows/Fonts/consolab.ttf", 34)
    cor = TEMA[chave][0]
    tag, ctag = TIMES[chave]
    txt = NOMES[chave]
    partes = [("♛ ", simb, cor), (f"[{tag}] ", fn, ctag), (txt, fn, cor)]
    wtxt = sum(d.textlength(t, font=f) for t, f, _ in partes)
    nx, ny = cx - wtxt / 2, cy - H * 0.20
    d.rectangle([nx - 12, ny - 6, nx + wtxt + 12, ny + 46], fill=(0, 0, 0, 120))
    for t, f, c in partes:
        d.text((nx, ny + (2 if f is simb else 0)), t, font=f, fill=tuple(c) + (255,))
        nx += d.textlength(t, font=f)
    return q


def chat(W, H):
    img = Image.new("RGBA", (W, H), (12, 12, 14, 255))
    d = ImageDraw.Draw(img, "RGBA")
    fm = ImageFont.truetype("C:/Windows/Fonts/consola.ttf", 31)
    fb = ImageFont.truetype("C:/Windows/Fonts/consolab.ttf", 31)
    sym = ImageFont.truetype("C:/Windows/Fonts/seguisym.ttf", 29)
    d.rectangle([40, 28, W - 40, H - 28], fill=(0, 0, 0, 175))
    linhas = [
        ("verdant", "Dream", "bom dia, toca! quem vem minerar comigo?"),
        ("infernal", "Technoblade", "achei uma fortaleza gigante, cuidado com os blazes"),
        ("void", "Wemmbu", "o vazio está silencioso hoje..."),
        (None, "Pedro", "oi gente, acabei de entrar no servidor"),
        ("staff", "Bia", "lembrete: leiam as regras antes de pedir ajuda"),
        ("evento", "", "Technoblade derrotou o rei Dream no Overworld e roubou metade do seu tempo (+12h 40min)!"),
    ]
    y = 52
    for chave, nome, texto in linhas:
        x = 66
        if chave in TEMA:
            cor, clara = TEMA[chave]
            tag, ctag = TIMES[chave]
            partes = [("♛", sym, cor), (f" {PREFIXO[chave]}", fb, cor), (f" [{tag}]", fb, ctag), (f" {nome}", fb, cor), (": ", fm, (255, 255, 255)), (texto, fm, clara)]
            d.text((x, y), "[", font=fm, fill=(170, 170, 170))
            x += d.textlength("[", font=fm)
            for t, f, c in partes[:2]:
                d.text((x, y + (3 if f is sym else 0)), t, font=f, fill=c)
                x += d.textlength(t, font=f)
            d.text((x, y), "]", font=fm, fill=(170, 170, 170))
            x += d.textlength("]", font=fm)
            for t, f, c in partes[2:]:
                d.text((x, y), t, font=f, fill=c)
                x += d.textlength(t, font=f)
        elif chave == "evento":
            d.text((x, y + 3), "⚔", font=sym, fill=(255, 215, 120))
            x += d.textlength("⚔ ", font=sym)
            d.text((x, y), "A coroa mudou de mãos: ", font=fb, fill=(255, 215, 120))
            x += d.textlength("A coroa mudou de mãos: ", font=fb)
            d.text((x, y), texto, font=fm, fill=(255, 235, 190))
        elif chave == "staff":
            for t, f, c in (("[", fm, (170, 170, 170)), ("STAFF", fb, (255, 170, 0)), ("]", fm, (170, 170, 170)), (f" {nome}", fb, (255, 170, 0)), (": ", fm, (255, 255, 255)), (texto, fm, (255, 255, 255))):
                d.text((x, y), t, font=f, fill=c)
                x += d.textlength(t, font=f)
        else:
            for t, f, c in (("🦊 " if False else "", fm, (255, 255, 255)), (nome, fm, (200, 200, 200)), (": ", fm, (255, 255, 255)), (texto, fm, (255, 255, 255))):
                d.text((x, y), t, font=f, fill=c)
                x += d.textlength(t, font=f)
        y += 58
    return img


def gerar(destino):
    W, H = 900, 1000
    paineis = [quadro(k, W, H) for k in ("verdant", "infernal", "void")]
    faixa = 150
    chat_h = 440
    tela = Image.new("RGBA", (W * 3 + 40, faixa + H + chat_h + 60), (8, 8, 10, 255))
    d = ImageDraw.Draw(tela)
    ft = ImageFont.truetype("C:/Windows/Fonts/georgiab.ttf", 58)
    fs = ImageFont.truetype("C:/Windows/Fonts/georgiai.ttf", 30)
    t, s = "Os reis no jogo", "Coroa vestível, nome com a cor da dimensão e prefixo no chat. O /king só esconde a coroa: o título continua."
    d.text(((tela.width - d.textlength(t, font=ft)) / 2, 20), t, font=ft, fill=(232, 214, 160))
    d.text(((tela.width - d.textlength(s, font=fs)) / 2, 96), s, font=fs, fill=(170, 170, 176))
    for i, p in enumerate(paineis):
        tela.paste(p, (20 + i * W, faixa))
    tela.paste(chat(W * 3, chat_h), (20, faixa + H + 20))
    tela.convert("RGB").save(destino)


if __name__ == "__main__":
    gerar(AQUI / "the_three_crowns_no_jogo.png")
    print("ok")
