"""Prévia do cargo pessoal: como o nome fica no Discord escuro e no claro (cor lisa, degradê ou holográfico), com o ícone do cargo.

Só desenha (PIL); nada aqui toca banco nem Discord. Usada pelo Ateliê antes de a pessoa aplicar o cargo."""
from __future__ import annotations

from io import BytesIO
from pathlib import Path
from typing import Optional

from PIL import Image, ImageDraw, ImageFont

FONTE = Path(__file__).resolve().parents[1] / "assets" / "fonts" / "Fredoka.ttf"
ESCURO, CLARO = (49, 51, 56), (255, 255, 255)
HOLO = (0xA9C9FF, 0xFFB5EC, 0xFFD6A0)  # azul, rosa e pêssego: as 3 cores do holográfico do Discord
L, A = 960, 330


def _fonte(tamanho: int, peso: int = 600) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    try:
        f = ImageFont.truetype(str(FONTE), tamanho)
        try:
            f.set_variation_by_axes([peso])
        except Exception:
            pass
        return f
    except OSError:
        return ImageFont.load_default()


def _rgb(c: int) -> tuple[int, int, int]:
    return (c >> 16 & 255, c >> 8 & 255, c & 255)


def paradas(cor1: int, cor2: int, holo: bool) -> list[tuple[int, int, int]]:
    """Cores do degradê, da esquerda para a direita (1 cor = liso)."""
    if holo:
        return [_rgb(c) for c in HOLO]
    return [_rgb(cor1), _rgb(cor2)] if cor2 else [_rgb(cor1)]


def _gradiente(largura: int, altura: int, cores: list[tuple[int, int, int]]) -> Image.Image:
    img = Image.new("RGB", (max(1, largura), max(1, altura)))
    if len(cores) == 1:
        img.paste(cores[0], (0, 0, img.width, img.height))
        return img
    d = ImageDraw.Draw(img)
    trechos = len(cores) - 1
    for x in range(img.width):
        t = x / max(1, img.width - 1) * trechos
        i = min(int(t), trechos - 1)
        f = t - i
        a, b = cores[i], cores[i + 1]
        d.line((x, 0, x, img.height), fill=tuple(round(a[k] + (b[k] - a[k]) * f) for k in range(3)))
    return img


def _texto_degrade(base: Image.Image, xy: tuple[int, int], texto: str, fonte, cores: list[tuple[int, int, int]]) -> int:
    """Escreve o texto pintado com o degradê. Devolve a largura usada."""
    mascara = Image.new("L", base.size, 0)
    ImageDraw.Draw(mascara).text(xy, texto, font=fonte, fill=255)
    caixa = mascara.getbbox()
    if caixa is None:
        return 0
    cor = _gradiente(caixa[2] - caixa[0], caixa[3] - caixa[1], cores)
    camada = Image.new("RGB", base.size)
    camada.paste(cor, (caixa[0], caixa[1]))
    base.paste(camada, (0, 0), mascara)
    return caixa[2] - caixa[0]


def _painel(base: Image.Image, x0: int, fundo: tuple[int, int, int], texto_cor: tuple[int, int, int], nome: str, cores, icone: Optional[Image.Image], rotulo: str) -> None:
    d = ImageDraw.Draw(base)
    d.rectangle((x0, 0, x0 + L // 2, A), fill=fundo)
    d.text((x0 + 24, 18), rotulo, font=_fonte(20, 500), fill=(140, 146, 158))
    # mensagem de exemplo: foto, nome (com a cor do cargo), hora e frase
    d.ellipse((x0 + 24, 70, x0 + 88, 134), fill=(120, 130, 150))
    f_nome = _fonte(34, 700)
    usada = _texto_degrade(base, (x0 + 104, 66), nome, f_nome, cores)
    d = ImageDraw.Draw(base)
    d.text((x0 + 104 + usada + 14, 78), "hoje às 20:00", font=_fonte(18, 400), fill=(140, 146, 158))
    d.text((x0 + 104, 112), "Bora jogar? Já entrei na call!", font=_fonte(26, 400), fill=texto_cor)
    # etiqueta do cargo
    pill = (60, 62, 68) if fundo == ESCURO else (235, 237, 239)
    d.rounded_rectangle((x0 + 24, 200, x0 + 24 + 420, 256), radius=14, fill=pill)
    cx = x0 + 44
    if icone is not None:
        base.paste(icone, (cx, 214), icone)
        cx += 36
    else:
        d.ellipse((cx, 218, cx + 20, 238), fill=cores[0])
        cx += 32
    _texto_degrade(base, (cx, 208), nome, _fonte(30, 600), cores)
    d = ImageDraw.Draw(base)
    d.text((x0 + 24, 280), "Assim o nome aparece no chat e na lista de membros.", font=_fonte(18, 400), fill=(140, 146, 158))


def previa_cargo(nome: str, cor1: int, cor2: int = 0, holo: bool = False, icone_png: Optional[Path] = None) -> bytes:
    """PNG com duas metades: tema escuro (esquerda) e tema claro (direita)."""
    cores = paradas(cor1, cor2, holo)
    icone = None
    if icone_png is not None and icone_png.exists():
        try:
            icone = Image.open(icone_png).convert("RGBA").resize((28, 28), Image.LANCZOS)
        except OSError:
            icone = None
    nome = (nome or "Seu nome")[:24]
    base = Image.new("RGB", (L, A), ESCURO)
    _painel(base, 0, ESCURO, (219, 222, 225), nome, cores, icone, "TEMA ESCURO")
    _painel(base, L // 2, CLARO, (46, 51, 56), nome, cores, icone, "TEMA CLARO")
    saida = BytesIO()
    base.save(saida, format="PNG", compress_level=6)
    return saida.getvalue()
