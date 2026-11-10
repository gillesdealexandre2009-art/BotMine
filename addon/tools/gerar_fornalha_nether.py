#!/usr/bin/env python3
"""Gera as texturas do bloco Fornalha do Nether (16x16, pixel art, sem antialias).

Uso, a partir da pasta addon/:
    python tools/gerar_fornalha_nether.py            # escreve em vulpus_rp/textures/blocks/
    python tools/gerar_fornalha_nether.py --previa   # só a prévia ampliada em docs/previas/fornalha_nether.png

Visual (como no pedido): metade de cima de pedregulho, metade de baixo de rocha do Nether (vermelha).
Na frente há a boca da fornalha; a frente ACESA mostra o fogo permanente na parte vermelha e a boca brilhando.
Determinístico (semente fixa): rodar de novo gera os mesmos PNGs.
"""
from __future__ import annotations

import random
import sys
from pathlib import Path

from PIL import Image

RAIZ = Path(__file__).resolve().parent.parent
DESTINO = RAIZ / "vulpus_rp" / "textures" / "blocks"
PREVIA = RAIZ / "docs" / "previas" / "fornalha_nether.png"

PEDRA = [(122, 122, 122), (138, 138, 138), (106, 106, 106), (152, 152, 152)]
PEDRA_ESCURA = (70, 70, 74)
PEDRA_BORDA = (92, 92, 96)
NETHER = [(112, 42, 42), (132, 52, 52), (92, 30, 30), (150, 64, 64)]
BOCA = (24, 22, 24)
BRASA = (122, 40, 12)
FOGO = [(255, 236, 150), (255, 200, 50), (255, 140, 24), (214, 76, 12)]


def ruido(cores: list[tuple], semente: int, caixa: tuple[int, int, int, int]) -> Image.Image:
    rng = random.Random(semente)
    img = Image.new("RGB", (16, 16), cores[0])
    x0, y0, x1, y1 = caixa
    for y in range(y0, y1):
        for x in range(x0, x1):
            img.putpixel((x, y), rng.choice(cores))
    return img


def base_dividida(semente: int) -> Image.Image:
    """Metade de cima pedregulho (linhas 0-7) e metade de baixo rocha do Nether (linhas 8-15)."""
    img = ruido(PEDRA, semente, (0, 0, 16, 8))
    img.paste(ruido(NETHER, semente + 1, (0, 8, 16, 16)).crop((0, 8, 16, 16)), (0, 8))
    for x in range(16):  # linha de junção mais escura, para separar as duas metades
        img.putpixel((x, 7), PEDRA_BORDA)
    return img


def moldura_da_boca(img: Image.Image) -> None:
    """Boca da fornalha: retângulo escuro com moldura clara, nas linhas 2-6 (colunas 3-12)."""
    for x in range(2, 14):
        img.putpixel((x, 1), PEDRA_ESCURA)
    for y in range(2, 7):
        img.putpixel((2, y), PEDRA_ESCURA)
        img.putpixel((13, y), PEDRA_ESCURA)
        for x in range(3, 13):
            img.putpixel((x, y), BOCA)


def topo() -> Image.Image:
    img = ruido(PEDRA, 11, (0, 0, 16, 16))
    for i in range(16):
        img.putpixel((i, 0), PEDRA_BORDA)
        img.putpixel((i, 15), PEDRA_BORDA)
        img.putpixel((0, i), PEDRA_BORDA)
        img.putpixel((15, i), PEDRA_BORDA)
    return img


def base() -> Image.Image:
    return ruido(NETHER, 17, (0, 0, 16, 16))


def lado() -> Image.Image:
    return base_dividida(23)


def frente_apagada() -> Image.Image:
    img = base_dividida(31)
    moldura_da_boca(img)
    for x in range(4, 12):  # vão escuro da parte vermelha, sem fogo
        img.putpixel((x, 12), BOCA)
        img.putpixel((x, 13), BOCA)
    return img


def frente_acesa() -> Image.Image:
    img = base_dividida(31)
    moldura_da_boca(img)
    for x in range(4, 12):  # a boca brilha por dentro (só as duas últimas linhas)
        img.putpixel((x, 5), BRASA)
        img.putpixel((x, 6), (214, 76, 12))
    chamas = {  # coluna -> altura da chama (linhas 9-14, de baixo para cima)
        3: 2, 4: 4, 5: 3, 6: 5, 7: 4, 8: 6, 9: 4, 10: 5, 11: 3, 12: 2,
    }
    for x, alt in chamas.items():
        for n in range(alt):
            y = 14 - n
            cor = FOGO[3] if n == 0 else FOGO[2] if n < alt - 1 else FOGO[1]
            if n == alt - 1 and alt >= 4:
                cor = FOGO[0]
            img.putpixel((x, y), cor)
    return img


PECAS = {
    "fornalha_nether_topo": topo,
    "fornalha_nether_base": base,
    "fornalha_nether_lado": lado,
    "fornalha_nether_frente_apagada": frente_apagada,
    "fornalha_nether_frente_acesa": frente_acesa,
}


def principal() -> int:
    if "--previa" in sys.argv:
        faixa = Image.new("RGB", (len(PECAS) * 20 + 4, 24), (52, 52, 64))
        for n, fazer in enumerate(PECAS.values()):
            faixa.paste(fazer(), (4 + n * 20, 4))
        PREVIA.parent.mkdir(parents=True, exist_ok=True)
        faixa.resize((faixa.width * 8, faixa.height * 8), Image.NEAREST).save(PREVIA)
        print("prévia:", PREVIA)
        return 0
    DESTINO.mkdir(parents=True, exist_ok=True)
    for nome, fazer in PECAS.items():
        fazer().save(DESTINO / f"{nome}.png")
        print("escrito:", nome)
    return 0


if __name__ == "__main__":
    raise SystemExit(principal())
