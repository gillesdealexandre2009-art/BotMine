"""Painéis de imagem da Kiza (perfil, /info, /fidelidade, /ranking) no estilo do site da Vulpus.

Tudo é desenhado em tempo de execução com Pillow + numpy, sem template pronto: tábuas de madeira, folhas de pergaminho com borda
irregular, pregos, medalhões e barras de brasa. Não acessa o banco nem o Discord: recebe os dados já consultados.
Assets: assets/painel/icones/*.webp e assets/painel/cenas/*.webp (copiados do site), fonte assets/fonts/Fredoka.ttf.
"""
from __future__ import annotations

import functools
import random
import unicodedata
from io import BytesIO
from pathlib import Path
from typing import Any, Iterable, Optional

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont, ImageOps

RAIZ = Path(__file__).resolve().parents[1]
PASTA = RAIZ / "assets" / "painel"
FONTE = RAIZ / "assets" / "fonts" / "Fredoka.ttf"

CREME = (255, 243, 220, 255)
TINTA = (58, 36, 20, 255)  # texto sobre pergaminho
TINTA_SUAVE = (112, 82, 54, 255)
CONTORNO = (58, 36, 20, 255)
LARANJA = (229, 115, 28, 255)
BRASA = (245, 154, 59, 255)
AZUL = (39, 85, 127, 255)
VERDE_OK = (86, 128, 62, 255)


# ---------------------------------------------------------------------------------------------------------------- texto
@functools.lru_cache(maxsize=64)
def fonte(tamanho: int, peso: int = 600) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    try:
        f = ImageFont.truetype(str(FONTE), tamanho)
        try:
            f.set_variation_by_axes([peso])
        except Exception:  # fonte sem eixo de peso
            pass
        return f
    except OSError:
        return ImageFont.load_default()


def limpar(texto: Any, limite: int = 64) -> str:
    """Tira controles, emoji e o que a fonte não desenha (vira quadradinho); limita o tamanho."""
    out = []
    for ch in " ".join(str(texto or "").replace("\n", " ").replace("*", "").split()):
        cat = unicodedata.category(ch)
        if cat.startswith("C") or ord(ch) > 0xFFFF or 0x2190 <= ord(ch) <= 0x2BFF or 0x1F000 <= ord(ch):
            continue
        if cat == "So" and ch not in "·•":
            continue
        out.append(ch)
    return " ".join("".join(out).split())[:limite]


def ajustar(d: ImageDraw.ImageDraw, texto: str, largura: int, tamanho: int, minimo: int = 18, peso: int = 600):
    t = tamanho
    while t > minimo:
        f = fonte(t, peso)
        if d.textlength(texto, font=f) <= largura:
            return f
        t -= 1
    return fonte(minimo, peso)


def escrever(d: ImageDraw.ImageDraw, xy: tuple[int, int], texto: str, f, cor=CREME, ancora="la", contorno: int = 0, cor_contorno=CONTORNO, sombra: int = 0):
    x, y = xy
    if sombra:
        d.text((x, y + sombra), texto, font=f, fill=(20, 12, 6, 200), anchor=ancora, stroke_width=contorno, stroke_fill=(20, 12, 6, 200))
    d.text((x, y), texto, font=f, fill=cor, anchor=ancora, stroke_width=contorno, stroke_fill=cor_contorno)


# ------------------------------------------------------------------------------------------------------------ materiais
def _ruido(rng: np.random.Generator, h: int, w: int, escala: int) -> np.ndarray:
    """Ruído suave 0..1 do tamanho (h, w): grade pequena ampliada com interpolação bicúbica."""
    pequeno = rng.random((max(2, h // escala + 2), max(2, w // escala + 2))).astype(np.float32)
    im = Image.fromarray((pequeno * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)
    return np.asarray(im, dtype=np.float32) / 255.0


@functools.lru_cache(maxsize=8)
def madeira(w: int, h: int, semente: int = 7) -> Image.Image:
    """Tábuas verticais de madeira escura com veio, nós e frestas entre elas."""
    rng = np.random.default_rng(semente)
    arr = np.zeros((h, w, 3), dtype=np.float32)
    x = 0
    while x < w:
        largura = int(rng.integers(104, 148))
        x1 = min(w, x + largura)
        base = np.array([96, 62, 36], dtype=np.float32) * float(rng.uniform(0.82, 1.1))
        ww = x1 - x
        yy, xx = np.mgrid[0:h, 0:ww].astype(np.float32)
        aviso = _ruido(rng, h, ww, 140)
        veio = 0.5 + 0.5 * np.sin((xx * 0.23 + aviso * 22.0 + yy * 0.004) * (1 + 0.25 * _ruido(rng, h, ww, 60)))
        fino = _ruido(rng, h, ww, 5)
        tom = 0.80 + 0.17 * veio + 0.10 * (fino - 0.5) + 0.06 * (aviso - 0.5)
        pedaco = base[None, None, :] * tom[:, :, None]
        for _ in range(int(rng.integers(0, 2)) if h > 160 else 0):  # um nó, às vezes
            cx, cy = rng.integers(14, max(15, ww - 14)), rng.integers(60, h - 60)
            r = np.sqrt(((xx - cx) / 1.0) ** 2 + ((yy - cy) / 2.4) ** 2)
            anel = 0.75 + 0.18 * np.sin(r * 0.7) * np.exp(-r / 40.0)
            mascara = np.exp(-(r / 26.0) ** 2)[:, :, None]
            pedaco = pedaco * (1 - mascara) + pedaco * anel[:, :, None] * mascara * 0.85
        arr[:, x:x1] = pedaco
        arr[:, x : x + 3] *= 0.45  # fresta
        if x + 3 < w:
            arr[:, x + 3 : x + 5] *= 1.18  # quina iluminada
        x = x1
    im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).convert("RGBA")
    return im


@functools.lru_cache(maxsize=32)
def _pergaminho(w: int, h: int, semente: int) -> Image.Image:
    rng = np.random.default_rng(semente)
    ruido = _ruido(rng, h, w, 3) * 0.5 + _ruido(rng, h, w, 40) * 0.5
    base = np.array([240, 228, 204], dtype=np.float32)
    arr = base[None, None, :] * (0.93 + 0.10 * ruido)[:, :, None]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    borda = np.minimum(np.minimum(xx, w - 1 - xx), np.minimum(yy, h - 1 - yy))
    escurece = np.clip(1 - borda / 26.0, 0, 1) ** 2
    arr = arr * (1 - 0.20 * escurece)[:, :, None] + np.array([150, 105, 55], dtype=np.float32)[None, None, :] * (0.14 * escurece)[:, :, None]
    # borda irregular: cada lado recua alguns pixels, seguindo um ruído
    topo = (_ruido(rng, 1, w, 22)[0] * 5).astype(int)
    base_ = (_ruido(rng, 1, w, 22)[0] * 5).astype(int)
    esq = (_ruido(rng, h, 1, 22)[:, 0] * 5).astype(int)
    dir_ = (_ruido(rng, h, 1, 22)[:, 0] * 5).astype(int)
    alfa = np.full((h, w), 255, dtype=np.uint8)
    for i in range(w):
        alfa[: topo[i], i] = 0
        alfa[h - base_[i] :, i] = 0
    for j in range(h):
        alfa[j, : esq[j]] = 0
        alfa[j, w - dir_[j] :] = 0
    im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).convert("RGBA")
    im.putalpha(Image.fromarray(alfa))
    return im


def sombra(img: Image.Image, mask: Image.Image, pos: tuple[int, int], desloc=(7, 10), raio=9, opac=120) -> None:
    """Sombra suave de uma forma (máscara L) colada em img."""
    camada = Image.new("RGBA", img.size, (0, 0, 0, 0))
    s = Image.new("L", img.size, 0)
    s.paste(mask, (pos[0] + desloc[0], pos[1] + desloc[1]))
    s = s.filter(ImageFilter.GaussianBlur(raio)).point(lambda v: v * opac // 255)
    camada.putalpha(s)
    img.alpha_composite(camada)


def prego(d: ImageDraw.ImageDraw, x: int, y: int, r: int = 6) -> None:
    d.ellipse((x - r, y - r + 2, x + r, y + r + 2), fill=(30, 18, 10, 150))
    d.ellipse((x - r, y - r, x + r, y + r), fill=(120, 108, 92, 255), outline=(60, 50, 40, 255))
    d.ellipse((x - r + 2, y - r + 2, x - 1, y - 1), fill=(210, 198, 178, 255))


def folha(img: Image.Image, caixa: tuple[int, int, int, int], semente: int = 1, pregos: bool = True, angulo: float = 0.0) -> tuple[int, int, int, int]:
    """Cola uma folha de pergaminho com sombra e pregos nos cantos. Devolve a caixa interna útil."""
    x0, y0, x1, y1 = caixa
    w, h = x1 - x0, y1 - y0
    p = _pergaminho(w, h, semente)
    if angulo:
        p = p.rotate(angulo, resample=Image.BICUBIC, expand=True)
        x0, y0 = x0 - (p.width - w) // 2, y0 - (p.height - h) // 2
    sombra(img, p.getchannel("A"), (x0, y0))
    img.alpha_composite(p, (x0, y0))
    if pregos and not angulo:
        d = ImageDraw.Draw(img)
        for px, py in ((x0 + 16, y0 + 16), (x1 - 16, y0 + 16), (x0 + 16, y1 - 16), (x1 - 16, y1 - 16)):
            prego(d, px, py, 5)
    return (x0 + 26, y0 + 22, x1 - 26, y1 - 22)


def moldura(img: Image.Image, interno: Image.Image, pos: tuple[int, int], largura_madeira: int = 16, angulo: float = 0.0) -> None:
    """Imagem dentro de uma moldura de madeira clara, levemente inclinada."""
    w, h = interno.size[0] + 2 * largura_madeira, interno.size[1] + 2 * largura_madeira
    q = madeira(w, h, 21).copy()
    q = ImageEnhanceBrightness(q, 1.15)
    d = ImageDraw.Draw(q)
    d.rectangle((largura_madeira - 3, largura_madeira - 3, w - largura_madeira + 2, h - largura_madeira + 2), outline=(241, 230, 208, 255), width=4)
    q.alpha_composite(interno.convert("RGBA"), (largura_madeira, largura_madeira))
    m = Image.new("L", (w, h), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, w - 1, h - 1), radius=8, fill=255)
    q.putalpha(m)
    d = ImageDraw.Draw(q)
    for px, py in ((8, 8), (w - 9, 8), (8, h - 9), (w - 9, h - 9)):
        prego(d, px, py, 4)
    if angulo:
        q = q.rotate(angulo, resample=Image.BICUBIC, expand=True)
    sombra(img, q.getchannel("A"), pos, (9, 12), 11, 140)
    img.alpha_composite(q, pos)


def ImageEnhanceBrightness(im: Image.Image, fator: float) -> Image.Image:
    rgb = im.convert("RGB").point(lambda v: min(255, int(v * fator)))
    rgb = rgb.convert("RGBA")
    rgb.putalpha(im.getchannel("A"))
    return rgb


ALIAS = {"cauda_coin": "moeda", "rank_badge": "nivel", "star_token": "estrela", "campfire": "fogueira", "compass": "bussola", "quest_scroll": "pergaminho",
         "lantern_emblem": "lampiao", "badge_kitsune": "mascara", "kitsune_mask": "mascara", "fox_tail": "cauda", "fox_head": "raposa", "gift": "presente",
         "badge_founder": "ouro", "ouro": "ouro", "prata": "prata", "bronze": "bronze"}


def icone(nome: str, lado: int) -> Image.Image:
    from utils.icones import desenhar

    return desenhar(ALIAS.get(nome, nome), lado)


def medalhao(img: Image.Image, nome: str, centro: tuple[int, int], lado: int) -> None:
    """Ícone desenhado (utils/icones.py) com sombra suave, centrado em `centro`."""
    ic = icone(nome, lado)
    pos = (centro[0] - lado // 2, centro[1] - lado // 2)
    sombra(img, ic.getchannel("A"), pos, (3, 6), 5, 130)
    img.alpha_composite(ic, pos)


@functools.lru_cache(maxsize=8)
def cena(nome: str) -> Image.Image:
    return Image.open(PASTA / "cenas" / f"{nome}.webp").convert("RGBA")


def cena_fundo(img: Image.Image, nome: str, caixa: tuple[int, int, int, int], desfoque_esq: int = 260, posicao: float = 0.5) -> None:
    """Cena de Minecraft recortada na caixa, esmaecendo para a esquerda (some na madeira)."""
    x0, y0, x1, y1 = caixa
    w, h = x1 - x0, y1 - y0
    c = ImageOps.fit(cena(nome), (w, h), Image.LANCZOS, centering=(0.5, posicao))
    grad = np.clip(np.arange(w, dtype=np.float32) / desfoque_esq, 0, 1)
    grad = np.tile(grad, (h, 1))
    vert = np.clip(np.arange(h, dtype=np.float32)[::-1] / 90.0, 0, 1)[:, None]
    alfa = (grad * vert * 255).astype(np.uint8)
    c.putalpha(Image.fromarray(alfa))
    img.alpha_composite(c, (x0, y0))


def barra(img: Image.Image, caixa: tuple[int, int, int, int], frac: float, cheia: bool = False) -> None:
    """Calha de madeira escura com enchimento de brasa."""
    x0, y0, x1, y1 = caixa
    d = ImageDraw.Draw(img)
    raio = (y1 - y0) // 2
    d.rounded_rectangle((x0, y0 + 3, x1, y1 + 3), radius=raio, fill=(20, 12, 6, 120))
    d.rounded_rectangle((x0, y0, x1, y1), radius=raio, fill=(34, 22, 13, 255), outline=(92, 62, 36, 255), width=3)
    frac = max(0.0, min(1.0, frac))
    larg = x1 - x0 - 8
    pw = int(larg * frac)
    if pw > 4:
        miolo = Image.new("RGBA", (pw, y1 - y0 - 8))
        arr = np.zeros((miolo.height, pw, 4), dtype=np.uint8)
        t = np.linspace(0, 1, pw)[None, :]
        arr[..., 0] = np.clip(200 + 45 * t, 0, 255)
        arr[..., 1] = np.clip(88 + 66 * t, 0, 255)
        arr[..., 2] = np.clip(18 + 41 * t, 0, 255)
        arr[..., 3] = 255
        if cheia:
            arr[..., 0], arr[..., 1], arr[..., 2] = 120, 170, 84
        arr[: max(3, miolo.height // 4), :, :3] = np.clip(arr[: max(3, miolo.height // 4), :, :3].astype(int) + 38, 0, 255)  # brilho
        miolo = Image.fromarray(arr)
        m = Image.new("L", miolo.size, 0)
        ImageDraw.Draw(m).rounded_rectangle((0, 0, miolo.width - 1, miolo.height - 1), radius=max(2, raio - 4), fill=255)
        img.paste(miolo, (x0 + 4, y0 + 4), m)
    for i in range(1, 10):  # marcas de décimos, como régua
        px = x0 + 4 + int(larg * i / 10)
        d.line((px, y1 - 7, px, y1 - 3), fill=(92, 62, 36, 255), width=2)


def trilho(img: Image.Image, y: int, altura: int = 22) -> None:
    w = img.width
    t = madeira(w, altura + 40, 3).crop((0, 20, w, 20 + altura))
    img.alpha_composite(ImageEnhanceBrightness(t, 0.85), (0, y))
    d = ImageDraw.Draw(img)
    d.line((0, y, w, y), fill=(255, 210, 150, 70), width=2)


def selo(img: Image.Image, direita: int, topo: int) -> None:
    """Raposa do site + VULPUS, canto superior direito."""
    d = ImageDraw.Draw(img)
    f = fonte(26, 600)
    texto = "V U L P U S"
    largura = int(d.textlength(texto, font=f))
    x = direita - largura
    escrever(d, (x, topo + 14), texto, f, CREME, "lm", 4, CONTORNO)
    medalhao(img, "fox_head", (x - 34, topo + 14), 56)


def tabua(img: Image.Image, caixa: tuple[int, int, int, int], semente: int = 1) -> None:
    """Tábua de madeira mais clara (para títulos/etiquetas) com pregos."""
    x0, y0, x1, y1 = caixa
    w, h = x1 - x0, y1 - y0
    t = ImageEnhanceBrightness(madeira(w + 40, h + 40, 31 + semente).crop((20, 20, 20 + w, 20 + h)), 1.28)
    m = Image.new("L", (w, h), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, w - 1, h - 1), radius=9, fill=255)
    t.putalpha(m)
    sombra(img, m, (x0, y0), (5, 7), 6, 130)
    img.alpha_composite(t, (x0, y0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((x0, y0, x1, y1), radius=9, outline=(52, 33, 18, 255), width=3)
    prego(d, x0 + 13, y0 + h // 2, 4)
    prego(d, x1 - 13, y0 + h // 2, 4)


def avatar_quadro(img: Image.Image, avatar_bytes: Optional[bytes], nome: str, pos: tuple[int, int], lado: int = 250, angulo: float = 2.0) -> None:
    av: Optional[Image.Image] = None
    if avatar_bytes:
        try:
            av = ImageOps.fit(Image.open(BytesIO(avatar_bytes)).convert("RGBA"), (lado, lado), Image.LANCZOS)
        except (OSError, ValueError):
            av = None
    if av is None:
        av = Image.new("RGBA", (lado, lado), (43, 29, 18, 255))
        partes = ["".join(c for c in p if c.isalnum()) for p in nome.split()]
        iniciais = "".join(p[0] for p in partes if p)[:2].upper() or "K"
        ImageDraw.Draw(av).text((lado // 2, lado // 2), iniciais, font=fonte(lado // 2, 600), fill=CREME, anchor="mm")
    moldura(img, av, pos, 18, angulo)
    medalhao(img, "lampiao", (pos[0] + lado + 14, pos[1] - 4), 78)


def base(largura: int, altura: int, cena_nome: Optional[str] = "toca", posicao: float = 0.5, semente: int = 7, tinta: Optional[tuple[int, int, int]] = None) -> Image.Image:
    img = madeira(largura, altura, semente).copy()
    if tinta is not None:  # tom da madeira escolhido pela pessoa (Ateliê): mistura a cor por cima das tábuas
        cor = np.array(tinta, dtype=np.float32)
        arr0 = np.asarray(img, dtype=np.float32)
        arr0[..., :3] = arr0[..., :3] * 0.30 + cor * 0.95 * (arr0[..., :3].mean(axis=2, keepdims=True) / 100.0).clip(0.35, 1.25)
        img = Image.fromarray(np.clip(arr0, 0, 255).astype(np.uint8)).convert("RGBA")
    # luz quente de lampião vinda do canto e canto escuro (vinheta)
    yy, xx = np.mgrid[0:altura, 0:largura].astype(np.float32)
    v = np.sqrt(((xx - largura * 0.35) / largura) ** 2 + ((yy - altura * 0.45) / altura) ** 2)
    escuro = np.clip(v * 0.9, 0, 1) ** 1.6
    quente = np.clip(1 - v * 1.3, 0, 1) ** 2
    arr = np.asarray(img, dtype=np.float32)
    arr[..., :3] = arr[..., :3] * (1 - 0.55 * escuro)[:, :, None] + np.array([255, 150, 60], dtype=np.float32)[None, None, :] * (0.07 * quente)[:, :, None]
    img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).convert("RGBA")
    if cena_nome:
        cena_fundo(img, cena_nome, (int(largura * 0.52), 0, largura, int(altura * 0.50)), desfoque_esq=int(largura * 0.22), posicao=posicao)
    return img


def png(img: Image.Image) -> bytes:
    saida = BytesIO()
    img.convert("RGB").save(saida, format="PNG", compress_level=6)
    return saida.getvalue()


def numero(n: int) -> str:
    return f"{max(0, int(n)):,}".replace(",", ".")


# --------------------------------------------------------------------------------------------------------------- perfil
def _plaqueta(img: Image.Image, caixa, semente, icone_nome, rotulo, valor, frac: Optional[float] = None, nota: str = "") -> None:
    x0, y0, x1, y1 = folha(img, caixa, semente)
    d = ImageDraw.Draw(img)
    cy = (caixa[1] + caixa[3]) // 2
    medalhao(img, icone_nome, (x0 + 52, cy - (14 if frac is not None else 0)), 92)
    tx = x0 + 120
    oy = 0 if frac is not None else 22
    escrever(d, (tx, y0 + 6 + oy), rotulo.upper(), fonte(24, 600), TINTA_SUAVE, "la")
    f = ajustar(d, valor, x1 - tx - 6, 62, 26, 600)
    escrever(d, (tx, y0 + 38 + oy), valor, f, TINTA, "la")
    if frac is not None:
        barra(img, (x0 + 8, y1 - 26, x1 - 4, y1 - 8), frac)
    if nota:
        if frac is None:  # sem barra: a nota vai embaixo do valor (não encosta em valores compridos)
            escrever(d, (tx, y0 + 38 + oy + 70), nota, fonte(24, 500), TINTA_SUAVE, "la")
        else:
            escrever(d, (x1 - 4, y1 - 38), nota, fonte(22, 500), TINTA_SUAVE, "rm")


def _chip_instagram(img: Image.Image, usuario: str, caixa: tuple[int, int, int, int]) -> None:
    """Etiqueta rosa do Instagram (câmera desenhada + @usuário + visto de aprovado pela equipe)."""
    x0, y0, x1, y1 = caixa
    w, h = x1 - x0, y1 - y0
    base_ = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    grad = np.zeros((h, w, 4), dtype=np.uint8)
    t = np.linspace(0, 1, w, dtype=np.float32)[None, :].repeat(h, 0)
    grad[..., 0] = (225 + 30 * (1 - t)).clip(0, 255)
    grad[..., 1] = (48 + 90 * t).clip(0, 255)
    grad[..., 2] = (108 + 70 * t * (1 - t) * 4).clip(0, 255)
    grad[..., 3] = 255
    grad_img = Image.fromarray(grad, "RGBA")
    mascara = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mascara).rounded_rectangle((0, 0, w - 1, h - 1), radius=h // 2, fill=255)
    base_.paste(grad_img, (0, 0), mascara)
    sombra(img, mascara, (x0, y0), (3, 6), 6, 110)
    img.alpha_composite(base_, (x0, y0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((x0, y0, x1 - 1, y1 - 1), radius=h // 2, outline=(255, 235, 215, 220), width=3)
    # câmera: quadrado arredondado, lente e ponto do flash
    cx, cy, r = x0 + 40, (y0 + y1) // 2, 17
    d.rounded_rectangle((cx - r, cy - r, cx + r, cy + r), radius=8, outline=(255, 255, 255, 255), width=4)
    d.ellipse((cx - 8, cy - 8, cx + 8, cy + 8), outline=(255, 255, 255, 255), width=4)
    d.ellipse((cx + 8, cy - 14, cx + 13, cy - 9), fill=(255, 255, 255, 255))
    escrever(d, (x0 + 74, cy), "@" + limpar(usuario, 30), fonte(32, 600), (255, 255, 255, 255), "lm", 2, (110, 20, 60, 255))
    tx = x1 - 38
    d.ellipse((tx - 15, cy - 15, tx + 15, cy + 15), fill=(255, 255, 255, 235))
    d.line((tx - 7, cy + 1, tx - 2, cy + 7, tx + 8, cy - 6), fill=(190, 40, 100, 255), width=5)


def perfil(
    *,
    nome: str,
    titulo: str,
    saldo: int,
    nivel: int,
    xp_total: int,
    sequencia: int,
    duelo: Optional[dict[str, Any]] = None,
    dupla: Optional[str] = None,
    pvp: Optional[dict[str, Any]] = None,
    avatar_bytes: Optional[bytes] = None,
    kitsune: bool = False,
    xp_nivel: Optional[tuple[int, int]] = None,  # (xp dentro do nível, xp que o nível pede)
    moeda: str = "Caudas",
    bio: Optional[str] = None,  # frase que a pessoa escolheu em /perfilconfig
    instagram: Optional[str] = None,  # @ já APROVADO pela equipe (sem o @)
    jogo: Optional[dict[str, Any]] = None,  # tempo de jogo: {nick, total, maior, agora, visto, call, posicoes: {total|maior|call: "#12 de 87"}}
    jogo_msg: Optional[str] = None,  # no lugar do jogo, uma frase (ex.: "ligue a conta com /minecraft vincular")
    mortes: Optional[str] = None,  # canto das mortes em geral, já formatado (ex.: "37 mortes · mais comum: queda (12)")
    cor_nome: Optional[int] = None,  # Ateliê: cor do nome no cartão (0xRRGGBB); None = creme padrão
    cena: Optional[str] = None,  # Ateliê: cena de fundo (toca, lago, mercado, ponte); None = toca
    tinta: Optional[tuple[int, int, int]] = None,  # Ateliê: tom da madeira; None = madeira original
) -> bytes:
    W, H = 1672, 941
    img = base(W, H, cena if cena in ("toca", "lago", "mercado", "ponte") else "toca", 0.55, tinta=tinta)
    d = ImageDraw.Draw(img)
    nome = limpar(nome, 32) or "Membro da toca"
    titulo = limpar(titulo, 42) or "Visitante da toca"
    avatar_quadro(img, avatar_bytes, nome, (96, 96), 250, 2.0)
    selo(img, W - 56, 28)
    # nome e título
    f = ajustar(d, nome, 880, 104, 44, 600)
    cor_do_nome = ((cor_nome >> 16) & 255, (cor_nome >> 8) & 255, cor_nome & 255, 255) if cor_nome else CREME
    escrever(d, (470, 150), nome, f, cor_do_nome, "ls", 7, CONTORNO, sombra=7)
    ft = fonte(34, 600)
    larg = int(d.textlength(titulo, font=ft)) + (70 if kitsune else 0)
    tabua(img, (470, 200, 470 + larg + 60, 262), 2)
    d = ImageDraw.Draw(img)
    tx = 500
    if kitsune:
        medalhao(img, "kitsune_mask", (505, 231), 50)
        tx = 545
    escrever(d, (tx, 231), titulo, ft, CREME, "lm", 3, CONTORNO)
    # Instagram aprovado: etiqueta ao lado do título (ou logo abaixo dele, se não couber)
    chip_abaixo, larg_chip = False, 0
    if instagram:
        larg_chip = int(d.textlength("@" + limpar(instagram, 30), font=fonte(32, 600))) + 74 + 70
        cx0 = 470 + larg + 60 + 26
        chip_abaixo = cx0 + larg_chip > W - 130
        _chip_instagram(img, instagram, (470, 276, 470 + larg_chip, 338) if chip_abaixo else (cx0, 200, cx0 + larg_chip, 262))
    # frase do perfil (a que a pessoa escolheu em /perfilconfig), numa tábua na linha de baixo
    frase = limpar(bio, 110) if bio else ""
    if frase:
        bx0 = 470 + (larg_chip + 22 if chip_abaixo else 0)
        tabua(img, (bx0, 276, 1620, 338), 12)
        d = ImageDraw.Draw(img)
        maxw = 1620 - bx0 - 60
        f_bio = ajustar(d, "“" + frase + "”", maxw, 30, 18, 500)
        while len(frase) > 3 and d.textlength("“" + frase + "”", font=f_bio) > maxw:
            frase = frase[:-2].rstrip() + "…"  # não cabe: corta e põe reticências
        escrever(d, (bx0 + 30, 307), "“" + frase + "”", f_bio, CREME, "lm", 3, CONTORNO)
    # estatísticas
    xp_txt = numero(xp_total)
    frac = None
    nota = ""
    if xp_nivel and xp_nivel[1] > 0:
        frac = xp_nivel[0] / xp_nivel[1]
        nota = f"{numero(xp_nivel[0])} / {numero(xp_nivel[1])}"
    _plaqueta(img, (70, 372, 450, 552), 3, "cauda_coin", moeda, numero(saldo))
    _plaqueta(img, (470, 372, 850, 552), 4, "rank_badge", "Nível", str(max(0, int(nivel))), frac, nota)
    _plaqueta(img, (870, 372, 1250, 552), 5, "star_token", "XP total", xp_txt)
    s = max(0, int(sequencia))
    _plaqueta(img, (1270, 372, 1650, 552), 6, "campfire", "Sequência", f"{s} {'dia' if s == 1 else 'dias'}")
    # no Minecraft (o que o /info mostra): tempo de jogo, maior sessão, call e posição nos placares
    if jogo:
        pos = jogo.get("posicoes") or {}
        nick = limpar(jogo.get("nick", ""), 14)
        _plaqueta(img, (70, 568, 450, 752), 7, "star_token", f"Jogo · {nick}" if nick else "Tempo de jogo", str(jogo.get("total") or "0s"), nota=str(pos.get("total", "")))
        _plaqueta(img, (470, 568, 850, 752), 9, "rank_badge", "Maior sessão", str(jogo.get("maior") or "0s"), nota=str(pos.get("maior", "")))
        _plaqueta(img, (870, 568, 1250, 752), 10, "lantern_emblem", "Na call", str(jogo.get("call") or "nenhum tempo"), nota=str(pos.get("call", "")))
        agora_ = jogo.get("agora")
        _plaqueta(img, (1270, 568, 1650, 752), 11, "campfire", "Online agora" if agora_ else "Visto por último", str(agora_ or jogo.get("visto") or "sem registro"))
    else:
        x0, y0, x1, y1 = folha(img, (70, 568, 1650, 752), 7)
        medalhao(img, "compass", (x0 + 56, (y0 + y1) // 2), 100)
        d = ImageDraw.Draw(img)
        msg_ = limpar(jogo_msg or "Sem tempo de jogo por aqui.", 110)
        escrever(d, (x0 + 130, (y0 + y1) // 2), msg_, ajustar(d, msg_, x1 - x0 - 150, 36, 20, 500), TINTA, "lm")
    # detalhes da toca
    x0, y0, x1, y1 = folha(img, (70, 770, 1650, 908), 8)
    d = ImageDraw.Draw(img)
    escrever(d, (x0 + 4, y0 + 0), "NA TOCA", fonte(26, 600), LARANJA, "la")
    d.line((x0 + 140, y0 + 14, x1 - 4, y0 + 14), fill=(150, 105, 55, 170), width=3)
    if duelo:
        div = limpar(duelo.get("divisao", ""), 14) or "Sem divisão"
        linha_duelo = f"{div} · {max(0, int(duelo.get('elo', 0)))} ELO · {max(0, int(duelo.get('v', 0)))}V/{max(0, int(duelo.get('d', 0)))}D"
    else:
        linha_duelo = "sem partidas registradas"
    linha_dupla = limpar(dupla, 30) if dupla else "ainda sem par"
    linha_pvp = f"{max(0, int(pvp.get('kills', 0)))} abates · {max(0, int(pvp.get('mortes', 0)))} mortes" if pvp is not None else "sem registros"
    linha_mortes = limpar(mortes, 60) if mortes else "sem mortes registradas"
    # quatro cantinhos: duelos, dupla, PvP e mortes em geral (qualquer causa)
    colunas = (
        (x0 + 4, "compass", "Duelos", linha_duelo, 380),
        (x0 + 420, "badge_kitsune", "Dupla de toca", linha_dupla, 230),
        (x0 + 700, "fox_tail", "PvP", linha_pvp, 330),
        (x0 + 1070, "caveira", "Mortes", linha_mortes, 450),
    )
    for cx, ic, rot, val, larg_col in colunas:
        medalhao(img, ic, (cx + 28, y0 + 82), 56)
        escrever(d, (cx + 70, y0 + 52), rot, fonte(21, 500), TINTA_SUAVE, "la")
        escrever(d, (cx + 70, y0 + 76), val, ajustar(d, val, larg_col - 70, 28, 16, 600), TINTA, "la")
    trilho(img, H - 22, 22)
    return png(img)


# ----------------------------------------------------------------------------------------------------------------- info
def info(
    *,
    nome: str,
    nick: Optional[str],
    total: Optional[str],
    maior: Optional[str],
    agora: Optional[str],
    visto: Optional[str],
    call: Optional[str],
    posicoes: list[tuple[str, int, int, str]],  # (rótulo, posição, total, nota)
    placar: str,
    sem_jogo: Optional[str] = None,
    avatar_bytes: Optional[bytes] = None,
) -> bytes:
    W, H = 1672, 941
    img = base(W, H, "ponte", 0.5, 11)
    d = ImageDraw.Draw(img)
    nome = limpar(nome, 32) or "Membro da toca"
    avatar_quadro(img, avatar_bytes, nome, (96, 96), 190, -2.0)
    selo(img, W - 56, 28)
    escrever(d, (360, 130), nome, ajustar(d, nome, 900, 92, 40, 600), CREME, "ls", 6, CONTORNO, sombra=6)
    tabua(img, (360, 168, 360 + 330, 226), 4)
    d = ImageDraw.Draw(img)
    escrever(d, (385, 197), "Tempo de jogo", fonte(32, 600), CREME, "lm", 3, CONTORNO)
    if nick:
        escrever(d, (730, 197), limpar(nick, 24), fonte(30, 500), BRASA, "lm", 3, CONTORNO)
    # plaquetas
    if sem_jogo:
        x0, y0, x1, y1 = folha(img, (70, 330, 1650, 520), 3)
        medalhao(img, "compass", (x0 + 56, (y0 + y1) // 2), 100)
        d = ImageDraw.Draw(img)
        escrever(d, (x0 + 130, (y0 + y1) // 2), limpar(sem_jogo, 110), ajustar(d, limpar(sem_jogo, 110), x1 - x0 - 150, 36, 20, 500), TINTA, "lm")
    else:
        _plaqueta(img, (70, 330, 560, 540), 3, "star_token", "Tempo total", total or "0s")
        _plaqueta(img, (590, 330, 1080, 540), 4, "rank_badge", "Maior sessão", maior or "0s")
        _plaqueta(img, (1110, 330, 1650, 540), 5, "campfire", "Agora" if agora else "Visto por último", agora or visto or "sem registro")
    # call + posições
    x0, y0, x1, y1 = folha(img, (70, 568, 820, 880), 6)
    d = ImageDraw.Draw(img)
    escrever(d, (x0 + 4, y0 + 2), "NA CALL", fonte(28, 600), LARANJA, "la")
    d.line((x0 + 140, y0 + 17, x1 - 4, y0 + 17), fill=(150, 105, 55, 170), width=3)
    medalhao(img, "lantern_emblem", (x0 + 56, y0 + 112), 96)
    escrever(d, (x0 + 130, y0 + 80), call or "nenhum tempo", ajustar(d, call or "nenhum tempo", x1 - x0 - 140, 60, 26, 600), TINTA, "la")
    escrever(d, (x0 + 130, y0 + 150), "tempo em call", fonte(24, 500), TINTA_SUAVE, "la")
    x0, y0, x1, y1 = folha(img, (850, 568, 1650, 880), 9)
    d = ImageDraw.Draw(img)
    escrever(d, (x0 + 4, y0 + 2), "POSIÇÃO NOS PLACARES", fonte(28, 600), LARANJA, "la")
    d.line((x0 + 330, y0 + 17, x1 - 4, y0 + 17), fill=(150, 105, 55, 170), width=3)
    if posicoes:
        for i, (rot, pos, tot, nota) in enumerate(posicoes[:3]):
            ly = y0 + 62 + i * 70
            medalhao(img, ("ouro", "prata", "bronze")[pos - 1] if pos <= 3 else ("nivel" if pos <= 10 else "estrela"), (x0 + 34, ly + 18), 54)
            escrever(d, (x0 + 76, ly), f"{limpar(rot, 20)}", fonte(24, 500), TINTA_SUAVE, "la")
            escrever(d, (x0 + 76, ly + 26), f"#{pos} de {tot}", fonte(34, 600), TINTA, "la")
            if nota:
                escrever(d, (x1 - 4, ly + 30), limpar(nota, 40), ajustar(d, limpar(nota, 40), 300, 22, 15, 500), TINTA_SUAVE, "rm")
    else:
        escrever(d, (x0 + 4, y0 + 90), "ainda sem posição", fonte(30, 500), TINTA_SUAVE, "la")
    escrever(d, (W // 2, H - 40), limpar(placar, 150), ajustar(d, limpar(placar, 150), W - 220, 24, 15, 500), CREME, "mm", 3, CONTORNO)
    trilho(img, H - 22, 22)
    return png(img)


# ------------------------------------------------------------------------------------------------------------ fidelidade
ICONES_FIDELIDADE = ["campfire", "quest_scroll", "star_token", "compass", "gift", "rank_badge", "lantern_emblem", "badge_kitsune"]


def fidelidade(
    *,
    nome: str,
    itens: list[tuple[str, str, str, float, bool]],  # (rótulo, atual, meta, fração 0..1, cumprido)
    situacao: str,
    pronto: bool,
    avatar_bytes: Optional[bytes] = None,
) -> bytes:
    n = max(1, len(itens))
    linha = 92
    topo_lista = 330
    H = max(941, topo_lista + n * linha + 230)
    W = 1672
    img = base(W, H, "mercado", 0.5, 17)
    d = ImageDraw.Draw(img)
    nome = limpar(nome, 32) or "Membro da toca"
    avatar_quadro(img, avatar_bytes, nome, (96, 80), 190, 2.0)
    selo(img, W - 56, 28)
    escrever(d, (360, 112), nome, ajustar(d, nome, 900, 92, 40, 600), CREME, "ls", 6, CONTORNO, sombra=6)
    tabua(img, (360, 150, 360 + 520, 208), 5)
    d = ImageDraw.Draw(img)
    escrever(d, (385, 179), "Fidelidade · caminho até Helper", fonte(30, 600), CREME, "lm", 3, CONTORNO)
    x0, y0, x1, y1 = folha(img, (70, topo_lista - 30, 1650, topo_lista + n * linha + 40), 12)
    d = ImageDraw.Draw(img)
    for i, (rot, atual, meta, frac, ok) in enumerate(itens):
        y = y0 + 8 + i * linha
        medalhao(img, ICONES_FIDELIDADE[i % len(ICONES_FIDELIDADE)], (x0 + 40, y + 34), 66)
        escrever(d, (x0 + 100, y + 14), limpar(rot, 34), ajustar(d, limpar(rot, 34), 560, 34, 20, 600), TINTA, "lm")
        escrever(d, (x0 + 100, y + 52), f"{atual} de {meta}", fonte(24, 500), TINTA_SUAVE, "lm")
        barra(img, (x0 + 700, y + 18, x1 - 150, y + 48), frac, ok)
        if ok:
            escrever(d, (x1 - 4, y + 33), "feito", fonte(32, 600), VERDE_OK, "rm")
        else:
            escrever(d, (x1 - 4, y + 33), f"{int(frac * 100)}%", fonte(32, 600), LARANJA, "rm")
    # situação
    ys = topo_lista + n * linha + 70
    cor = VERDE_OK if pronto else LARANJA
    sit = limpar(situacao, 220)
    f = ajustar(d, sit, W - 260, 30, 17, 500)
    tabua(img, (70, ys, 1650, ys + 82), 6)
    d = ImageDraw.Draw(img)
    escrever(d, (110, ys + 41), sit, f, CREME, "lm", 3, CONTORNO)
    trilho(img, H - 22, 22)
    return png(img)


# ------------------------------------------------------------------------------------------------------------- ranking
def ranking(*, titulo: str, linhas: list[tuple[str, str, str]]) -> bytes:  # (posição, nome, valor)
    n = max(1, len(linhas))
    linha = 86
    H = 300 + n * linha + 90
    W = 1672
    img = base(W, H, "lago", 0.5, 23)
    d = ImageDraw.Draw(img)
    selo(img, W - 56, 28)
    escrever(d, (96, 150), limpar(titulo, 40), ajustar(d, limpar(titulo, 40), 1000, 96, 44, 600), CREME, "ls", 7, CONTORNO, sombra=7)
    x0, y0, x1, y1 = folha(img, (70, 200, 1650, 200 + n * linha + 70), 14)
    d = ImageDraw.Draw(img)
    medalhas = ["ouro", "prata", "bronze"]
    for i, (pos, nome, valor) in enumerate(linhas):
        y = y0 + 10 + i * linha
        if i % 2 == 0:
            faixa = Image.new("RGBA", img.size, (0, 0, 0, 0))
            ImageDraw.Draw(faixa).rectangle((x0 - 10, y - 6, x1 + 10, y + linha - 14), fill=(170, 120, 64, 34))
            img.alpha_composite(faixa)
            d = ImageDraw.Draw(img)
        if i < 3:
            medalhao(img, medalhas[i], (x0 + 40, y + 32), 66)
            escrever(d, (x0 + 40, y + 34), str(i + 1), fonte(30, 600), CREME, "mm", 3, CONTORNO)
        else:
            escrever(d, (x0 + 40, y + 34), pos, fonte(38, 600), TINTA_SUAVE, "mm")
        nm = limpar(nome, 32) or "alguém da toca"
        escrever(d, (x0 + 110, y + 34), nm, ajustar(d, nm, 820, 40, 22, 600), TINTA, "lm")
        escrever(d, (x1 - 6, y + 34), limpar(valor, 40), ajustar(d, limpar(valor, 40), 520, 36, 20, 600), LARANJA, "rm")
    trilho(img, H - 22, 22)
    return png(img)


# ------------------------------------------------------------------------------------------------------------------ rank
def rank(
    *,
    nome: str,
    rank_nome: str,
    nivel: int,
    xp_total: int,
    xp_nivel: tuple[int, int],
    posicao: Optional[int],
    proximo: Optional[str] = None,
    bonus: Optional[str] = None,
    kitsune: bool = False,
    avatar_bytes: Optional[bytes] = None,
) -> bytes:
    W, H = 1672, 800
    img = base(W, H, "lago", 0.5, 29)
    d = ImageDraw.Draw(img)
    nome = limpar(nome, 32) or "Membro da toca"
    avatar_quadro(img, avatar_bytes, nome, (96, 80), 190, -2.0)
    selo(img, W - 56, 28)
    escrever(d, (360, 112), nome, ajustar(d, nome, 900, 92, 40, 600), CREME, "ls", 6, CONTORNO, sombra=6)
    rn = limpar(rank_nome, 40) or "Visitante"
    ft = fonte(32, 600)
    larg = int(d.textlength(rn, font=ft)) + (60 if kitsune else 0)
    tabua(img, (360, 150, 360 + larg + 60, 210), 7)
    d = ImageDraw.Draw(img)
    tx = 388
    if kitsune:
        medalhao(img, "mascara", (392, 180), 46)
        tx = 428
    escrever(d, (tx, 180), rn, ft, CREME, "lm", 3, CONTORNO)
    _plaqueta(img, (70, 322, 560, 542), 3, "nivel", "Nível", str(max(0, int(nivel))), xp_nivel[0] / xp_nivel[1] if xp_nivel[1] else 0.0, f"{numero(xp_nivel[0])} / {numero(xp_nivel[1])}")
    _plaqueta(img, (590, 322, 1080, 542), 4, "estrela", "XP total", numero(xp_total))
    _plaqueta(img, (1110, 322, 1650, 542), 5, "ouro", "Posição", f"#{posicao}" if posicao else "sem posição")
    linhas = [t for t in (f"Próximo rank: {limpar(proximo, 70)}" if proximo else "", f"Bônus de XP: {limpar(bonus, 40)}" if bonus else "") if t]
    if linhas:
        tabua(img, (70, 574, 1650, 656), 8)
        d = ImageDraw.Draw(img)
        txt = "   ·   ".join(linhas)
        escrever(d, (110, 615), txt, ajustar(d, txt, 1500, 30, 17, 500), CREME, "lm", 3, CONTORNO)
    trilho(img, H - 22, 22)
    return png(img)


async def avatar_de(membro) -> Optional[bytes]:
    """Avatar do membro (png 256) para os painéis; None se o Discord não responder (o painel usa as iniciais)."""
    import asyncio

    try:
        return await asyncio.wait_for(membro.display_avatar.with_static_format("png").with_size(256).read(), timeout=6)
    except Exception:  # discord.HTTPException, OSError, timeout: o painel sai igual, só sem a foto
        return None
