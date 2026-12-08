"""Gera a arte dos Criadores da VULPUS: ícone de cada cargo (256x256) e a logo do painel (512x512).

  python tools/criadores_arte.py     # grava assets/criadores/*.png e uma folha de contato (_folha.png)
Emblema redondo no estilo dos ícones de cargo da VULPUS: disco carvão-quente, aro em degradê (as cores do cargo), símbolo creme com acento.
Nada de rosto nem de logomarca de rede social: só símbolos genéricos (tela com play, nota, câmera, ondas, estrela).
Desenhado em 0..100 e ampliado 4x (supersampling) para ficar liso até em 16 px."""
from __future__ import annotations

import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

SAIDA = Path(__file__).resolve().parent.parent / "assets" / "criadores"
T = 1024
U = T / 100
CARVAO, CREME = (43, 37, 34), (245, 233, 211)


def rgb(h: int) -> tuple[int, int, int]:
    return (h >> 16 & 255, h >> 8 & 255, h & 255)


def P(pts):
    return [(x * U, y * U) for x, y in pts]


def estrela4(cx, cy, r, ang=0):
    pts = []
    for i in range(8):
        rr = r if i % 2 == 0 else r * 0.28
        a = math.radians(ang + i * 45 - 90)
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    return pts


def estrela5(cx, cy, r1, r2, ang=-90):
    pts = []
    for i in range(10):
        rr = r1 if i % 2 == 0 else r2
        a = math.radians(ang + i * 36)
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    return pts


def degrade(cores: list[int], tamanho: int = T) -> Image.Image:
    """Degradê diagonal (canto superior esquerdo -> inferior direito) com 2 ou 3 cores."""
    cs = [rgb(c) for c in cores]
    img = Image.new("RGB", (tamanho, tamanho))
    px = img.load()
    for y in range(tamanho):
        for x in range(tamanho):
            t = (x + y) / (2 * (tamanho - 1))
            seg = t * (len(cs) - 1)
            i = min(int(seg), len(cs) - 2)
            f = seg - i
            px[x, y] = tuple(round(cs[i][k] + (cs[i + 1][k] - cs[i][k]) * f) for k in range(3))
    return img


def rr(d, x0, y0, x1, y1, raio, **kw):
    d.rounded_rectangle([x0 * U, y0 * U, x1 * U, y1 * U], radius=raio * U, **kw)


def circ(d, cx, cy, r, **kw):
    d.ellipse([(cx - r) * U, (cy - r) * U, (cx + r) * U, (cy + r) * U], **kw)


def arco(d, cx, cy, r, a0, a1, larg, fill):
    d.arc([(cx - r) * U, (cy - r) * U, (cx + r) * U, (cy + r) * U], a0, a1, fill=fill, width=int(larg * U))


# ----------------------------------------------------------------------------- símbolos: cada um recebe d e a cor de acento
def s_criador(d, ac):
    d.polygon(P([(38, 28), (38, 72), (76, 50)]), fill=CREME)  # play grande
    d.polygon(P(estrela4(75, 27, 11)), fill=ac)
    d.polygon(P(estrela4(27, 70, 7)), fill=ac)
    d.polygon(P(estrela4(80, 72, 4.5)), fill=CREME)


def s_youtube(d, ac):
    rr(d, 17, 28, 83, 72, 11, outline=CREME, width=int(5.5 * U))
    d.polygon(P([(43, 40), (43, 60), (61, 50)]), fill=ac)


def s_tiktok(d, ac):
    def nota(dx, dy, cor):
        circ(d, 40 + dx, 68 + dy, 11, fill=cor)
        d.rectangle([(48.5 + dx) * U, (22 + dy) * U, (55 + dx) * U, (68 + dy) * U], fill=cor)
        d.polygon(P([(55 + dx, 22 + dy), (76 + dx, 33 + dy), (76 + dx, 45 + dy), (55 + dx, 36 + dy)]), fill=cor)

    nota(-2.6, 2, (37, 217, 232))
    nota(2.6, -1.5, (255, 61, 139))
    nota(0, 0, CREME)


def s_instagram(d, ac):
    rr(d, 20, 20, 80, 80, 20, outline=CREME, width=int(5.5 * U))
    circ(d, 50, 50, 14.5, outline=CREME, width=int(5.5 * U))
    circ(d, 68, 32, 4.2, fill=ac)


def s_live(d, ac):
    circ(d, 50, 50, 8.5, fill=ac)
    for r in (20, 31):
        arco(d, 50, 50, r, -50, 50, 5.2, CREME)
        arco(d, 50, 50, r, 130, 230, 5.2, CREME)


def s_multi(d, ac):
    d.polygon(P(estrela5(50, 52, 31, 13)), fill=CREME)
    d.polygon(P(estrela4(20, 24, 8)), fill=ac)
    d.polygon(P(estrela4(80, 24, 6.5)), fill=ac)
    d.polygon(P(estrela4(78, 78, 7)), fill=ac)
    d.polygon(P(estrela4(22, 76, 5)), fill=CREME)


ICONES = {
    # arquivo: (cores do aro em degradê, cor de acento do símbolo, símbolo)
    "criador": ([0xE8893A, 0xE6B84A, 0xE37CA6], rgb(0xFFB454), s_criador),
    "youtube": ([0xFF4D4D, 0xFF9A3C], rgb(0xFF5A4F), s_youtube),
    "tiktok": ([0x25D9E8, 0xFF3D8B], rgb(0xFF3D8B), s_tiktok),
    "instagram": ([0x8A5CF6, 0xFF4F9A, 0xFFB347], rgb(0xFF6FA8), s_instagram),
    "live": ([0x9B6BFF, 0x4FC3FF], rgb(0xFF5A6B), s_live),
    "multi": ([0xFFD36B, 0xFF8FB8, 0xA27EFF], rgb(0xFFD36B), s_multi),
}


def emblema(chave: str, lado: int) -> Image.Image:
    cores, acento, simbolo = ICONES[chave]
    mascara_aro = Image.new("L", (T, T), 0)
    d = ImageDraw.Draw(mascara_aro)
    d.ellipse([0, 0, T - 1, T - 1], fill=255)
    base = Image.new("RGBA", (T, T), (0, 0, 0, 0))
    base.paste(degrade(cores), (0, 0), mascara_aro)  # aro = o disco todo em degradê; o disco carvão cobre o miolo
    miolo = Image.new("RGBA", (T, T), (0, 0, 0, 0))
    dm = ImageDraw.Draw(miolo)
    folga = 0.075 * T
    dm.ellipse([folga, folga, T - folga, T - folga], fill=CARVAO + (255,))
    # brilho suave de cima (dá volume sem virar "efeito de plástico")
    brilho = Image.new("RGBA", (T, T), (0, 0, 0, 0))
    ImageDraw.Draw(brilho).ellipse([0.18 * T, 0.08 * T, 0.82 * T, 0.5 * T], fill=(255, 255, 255, 20))
    miolo = Image.alpha_composite(miolo, brilho.filter(ImageFilter.GaussianBlur(0.04 * T)))
    base = Image.alpha_composite(base, miolo)
    camada = Image.new("RGBA", (T, T), (0, 0, 0, 0))
    simbolo(ImageDraw.Draw(camada), acento)
    base = Image.alpha_composite(base, camada)
    return base.resize((lado, lado), Image.LANCZOS)


def logo_painel(lado: int = 512) -> Image.Image:
    """A logo do programa: o emblema "criador" com um halo de brilho atrás, em fundo transparente."""
    halo = Image.new("RGBA", (T, T), (0, 0, 0, 0))
    ImageDraw.Draw(halo).ellipse([0.06 * T, 0.06 * T, 0.94 * T, 0.94 * T], fill=(232, 137, 58, 90))
    halo = halo.filter(ImageFilter.GaussianBlur(0.07 * T))
    tela = halo
    emb = emblema("criador", int(T * 0.86))
    tela.alpha_composite(emb, ((T - emb.width) // 2, (T - emb.height) // 2))
    return tela.resize((lado, lado), Image.LANCZOS)


def main() -> None:
    SAIDA.mkdir(parents=True, exist_ok=True)
    for chave in ICONES:
        emblema(chave, 256).save(SAIDA / f"{chave}.png", optimize=True)
    logo_painel(512).save(SAIDA / "logo.png", optimize=True)
    folha = Image.new("RGBA", (256 * 6 + 70, 256 + 40), (54, 57, 63, 255))
    for i, chave in enumerate(ICONES):
        folha.alpha_composite(emblema(chave, 256), (10 + i * 266, 20))
    folha.save(SAIDA / "_folha.png")
    print("ok:", ", ".join(ICONES), "+ logo")


if __name__ == "__main__":
    main()
