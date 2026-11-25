"""Transforma um emoji (PNG grande) em PIXEL ART pequena, no estilo dos glyphs de emoji dos addons: corpo de ~12 px com contorno escuro de 1 px,
poucas cores, bordas duras (sem borrão). Não é só "diminuir": cada quadradinho recebe a cor que domina o pedaço do desenho original, as cores são
reduzidas a uma paleta curta, o contorno é desenhado com um tom escuro da própria cor da borda e um brilho leve dá volume.

Uso interno (emojis_padrao.py e emojis_mc.py). Sozinho:  python tools/emoji_pixel.py <png> [saida.png]
"""
from __future__ import annotations

import sys
from collections import Counter
from pathlib import Path

from PIL import Image

CORPO = 13          # lado do desenho sem contorno
CONTORNO = 1        # contorno em volta (o glyph final fica com CORPO + 2 de lado)
CORES = 10           # cores por emoji (sem contar o contorno)
SUPER = 4           # cada quadradinho final olha SUPER x SUPER pontos do desenho ampliado


def _quantizar(cor: tuple[int, int, int], passo: int = 16) -> tuple[int, int, int]:
    return tuple(min(255, (c // passo) * passo + passo // 2) for c in cor)  # type: ignore[return-value]


def _recorte(img: Image.Image) -> Image.Image:
    """Corta nas bordas do desenho e deixa quadrado (o desenho fica centralizado, o maior lado vira o lado do quadrado)."""
    img = img.convert("RGBA")
    box = img.getchannel("A").point(lambda a: 255 if a > 24 else 0).getbbox()
    if box:
        img = img.crop(box)
    lado = max(img.size)
    q = Image.new("RGBA", (lado, lado), (0, 0, 0, 0))
    q.alpha_composite(img, ((lado - img.width) // 2, (lado - img.height) // 2))
    return q


def _escurecer(cor: tuple[int, int, int], fator: float = 0.5) -> tuple[int, int, int]:
    r, g, b = cor
    # puxa um pouco para o roxo-escuro/marrom: contorno mais "pintado" que um cinza morto
    return (int(r * fator * 0.95), int(g * fator * 0.85), int(b * fator * 0.9))


def pixelar(src: Image.Image, corpo: int = CORPO, cores: int = CORES) -> Image.Image:
    """Devolve a pixel art (RGBA) de (corpo + 2*CONTORNO) de lado."""
    q = _recorte(src)
    grande = q.resize((corpo * SUPER, corpo * SUPER), Image.LANCZOS)
    px = grande.load()
    saida: dict[tuple[int, int], tuple[int, int, int]] = {}
    for y in range(corpo):
        for x in range(corpo):
            votos: Counter = Counter()
            escuros: Counter = Counter()  # olhos, boca, linhas finas: sem isto a média apaga os traços escuros
            opacos = 0
            for dy in range(SUPER):
                for dx in range(SUPER):
                    r, g, b, a = px[x * SUPER + dx, y * SUPER + dy]
                    if a >= 128:
                        opacos += 1
                        c = _quantizar((r, g, b))
                        votos[c] += 1 + (1 if dx in (1, 2) and dy in (1, 2) else 0)  # o miolo do quadradinho pesa mais
                        if 0.3 * r + 0.59 * g + 0.11 * b < 105:
                            escuros[c] += 1
            if opacos >= (SUPER * SUPER) * 0.45:
                saida[(x, y)] = escuros.most_common(1)[0][0] if sum(escuros.values()) >= 2 else votos.most_common(1)[0][0]
    if not saida:
        return Image.new("RGBA", (corpo + 2 * CONTORNO,) * 2, (0, 0, 0, 0))
    # paleta curta (corte mediano) sobre as cores que sobraram
    amostra = Image.new("RGB", (len(saida), 1))
    amostra.putdata(list(saida.values()))
    pal = amostra.quantize(colors=cores, method=Image.MEDIANCUT, dither=Image.NONE).convert("RGB")
    cores_finais = list(pal.getdata())
    pontos = list(saida.keys())
    lado = corpo + 2 * CONTORNO
    img = Image.new("RGBA", (lado, lado), (0, 0, 0, 0))
    mapa = {}
    for (x, y), c in zip(pontos, cores_finais):
        mapa[(x + CONTORNO, y + CONTORNO)] = c
    # brilho: o pixel opaco do topo-esquerda de cada coluna fica um pouco mais claro (volume, como nos glyphs de referência)
    for (x, y), c in list(mapa.items()):
        if (x - 1, y) not in mapa and (x, y - 1) not in mapa:
            mapa[(x, y)] = tuple(min(255, int(v + (255 - v) * 0.28)) for v in c)  # type: ignore[assignment]
    # contorno: pixel vazio encostado (4 vizinhos) num cheio ganha o tom escuro da cor do vizinho mais escuro
    contorno: dict[tuple[int, int], tuple[int, int, int]] = {}
    for (x, y), c in mapa.items():
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            p = (x + dx, y + dy)
            if p in mapa or not (0 <= p[0] < lado and 0 <= p[1] < lado):
                continue
            atual = contorno.get(p)
            esc = _escurecer(c)
            if atual is None or sum(esc) < sum(atual):
                contorno[p] = esc
    for p, c in contorno.items():
        img.putpixel(p, (*c, 255))
    for p, c in mapa.items():
        img.putpixel(p, (*c, 255))
    return img


def desenho_plano(src: Image.Image, limite: int = 16) -> bool:
    """O desenho tem poucas cores chapadas (carinha, ícone)? Foto e arte cheia de detalhe NÃO viram pixel art boa nesse tamanho: ficam como estavam."""
    q = _recorte(src).resize((32, 32), Image.BOX)
    cont: Counter = Counter()
    total = 0
    for r, g, b, a in q.getdata():
        if a >= 128:
            cont[_quantizar((r, g, b), 48)] += 1
            total += 1
    if not total:
        return False
    cobertos, n = 0, 0
    for _c, v in cont.most_common():
        cobertos += v
        n += 1
        if cobertos >= total * 0.95:
            break
    return n <= limite


if __name__ == "__main__":
    origem = Path(sys.argv[1])
    destino = Path(sys.argv[2]) if len(sys.argv) > 2 else origem.with_name(origem.stem + "_pixel.png")
    pixelar(Image.open(origem)).resize((14 * 16,) * 2, Image.NEAREST).save(destino)
    print(destino)
