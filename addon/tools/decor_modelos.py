"""Modelos dos blocos de decoração Kitsune (cubos em 0..16; frente = norte, -z). Veja decor_motor.py."""
from __future__ import annotations

from decor_motor import Bloco, C

VERM, VERM_ESC, PRETO = "#C8332E", "#8E1F25", "#23222B"
OURO, ROSA, ROSA_ESC, LILAS, AZUL = "#F2C14E", "#F7B6CF", "#E58FB0", "#B9A6F0", "#5B7DE8"
MAD, MAD_ESC, BRANCO, CREME = "#A3703F", "#6D4526", "#F3F1F7", "#FFF1DC"


def lados(*regs) -> dict:
    """Mesmo detalhe nas quatro faces laterais."""
    return {f: list(regs) for f in ("north", "south", "east", "west")}


def olhos(largura, y, cor=PRETO, dx=1.4, tam=(1, 1.4)) -> list:
    """Dois olhos simétricos numa face de `largura` unidades."""
    w, h = tam
    return [(dx, y, w, h, cor), (largura - dx - w, y, w, h, cor)]


BLOCOS: list[Bloco] = []


def novo(*a, **k) -> Bloco:
    b = Bloco(*a, **k)
    BLOCOS.append(b)
    return b


# ───────────────────────────── iluminação ─────────────────────────────
novo(
    "lanterna_papel", "Lanterna de Papel", "Paper Lantern", 180,
    [
        C(5, 0, 5, 6, 1, 6, "laca", PRETO),
        C(4, 1, 4, 8, 1, 8, "laca", PRETO),
        C(3, 2, 3, 10, 2, 10, "papel", "#E8453C", det=lados((0, 0.5, 10, 0.5, VERM_ESC))),
        C(2, 4, 2, 12, 6, 12, "papel", "#E8453C", det=lados((0, 1, 12, 0.5, VERM_ESC), (0, 2.5, 12, 0.5, VERM_ESC), (0, 4, 12, 0.5, VERM_ESC), (5, 1.5, 2, 2, OURO))),
        C(3, 10, 3, 10, 2, 10, "papel", "#E8453C", det=lados((0, 1.5, 10, 0.5, VERM_ESC))),
        C(4, 12, 4, 8, 1, 8, "laca", PRETO),
        C(5, 13, 5, 6, 1, 6, "laca", PRETO),
        C(7, 14, 7, 2, 2, 2, "ouro"),
    ],
    luz=12, mapa="#E8453C", dica="Brilho quente de festival.",
)

novo(
    "toro_pedra", "Lanterna de Pedra", "Stone Lantern", 260,
    [
        C(4, 0, 4, 8, 2, 8, "pedra", "#A9A9B2", par={"musgo": 1}),
        C(6, 2, 6, 4, 5, 4, "pedra", "#B4B4BD"),
        C(3, 7, 3, 10, 1.5, 10, "pedra", "#A9A9B2"),
        C(4.5, 8.5, 4.5, 7, 4, 7, "pedra", "#B4B4BD"),
        # janelas acesas nas quatro faces
        C(5.5, 9.5, 4.25, 5, 2, 0.25, "luz", "#FFD27A"),
        C(5.5, 9.5, 11.5, 5, 2, 0.25, "luz", "#FFD27A"),
        C(4.25, 9.5, 5.5, 0.25, 2, 5, "luz", "#FFD27A"),
        C(11.5, 9.5, 5.5, 0.25, 2, 5, "luz", "#FFD27A"),
        C(2, 12.5, 2, 12, 1.5, 12, "pedra", "#A9A9B2"),
        C(4, 14, 4, 8, 1, 8, "pedra", "#B4B4BD"),
        C(7, 15, 7, 2, 1, 2, "pedra", "#A9A9B2"),
    ],
    luz=13, mapa="#A9A9B2", dica="Pedra com musgo e luz de vela.",
)

novo(
    "fogo_fatuo_pote", "Pote de Fogo-fátuo", "Wisp Jar", 320,
    [
        C(5, 0, 5, 6, 1, 6, "ceramica", "#E7ECF7"),
        C(4, 1, 4, 8, 5, 8, "ceramica", "#F4F6FA", par={"banda": AZUL}),
        C(5, 6, 5, 6, 1, 6, "ceramica", "#E7ECF7"),
        C(6, 7, 6, 4, 1, 4, "ceramica", "#F4F6FA"),
        C(5.5, 8, 5.5, 5, 0.5, 5, "ceramica", "#E7ECF7"),
        C(5.8, 7.2, 5.8, 4.4, 0.6, 4.4, "tecido", VERM),
        C(6, 8.5, 6, 4, 2, 4, "luz", "#8FE3FF"),
        C(6.5, 10.5, 6.5, 3, 2, 3, "luz", "#B8F0FF"),
        C(7, 12.5, 7, 2, 2, 2, "luz", "#E4FAFF"),
        C(7.5, 14.5, 7.5, 1, 1.5, 1, "luz", "#FFFFFF"),
        C(3, 10, 7, 1.5, 1.5, 1.5, "luz", "#6FC8F2"),
        C(11.5, 12, 6, 1.5, 1.5, 1.5, "luz", "#6FC8F2"),
        C(2.5, 13.5, 9, 1, 1, 1, "luz", "#B8F0FF"),
    ],
    luz=10, mapa="#8FE3FF", dica="Uma chama azul que não queima.",
)

novo(
    "candeeiro_raposa", "Candeeiro de Raposa", "Fox Lamp", 240,
    [
        C(5, 0, 5, 6, 1, 6, "madeira", MAD_ESC),
        C(7, 1, 7, 2, 3, 2, "ouro"),
        C(4, 4, 4, 8, 6, 7, "pelo", "#FFF6E4", det={"north": olhos(8, 1.5, dx=1.3) + [(0.7, 3.7, 1.4, 1, ROSA_ESC), (5.9, 3.7, 1.4, 1, ROSA_ESC)]}),
        C(6, 4.5, 2, 4, 2.5, 2, "pelo", "#FFF6E4", det={"north": [(1.4, 0.4, 1.2, 0.8, PRETO)]}),
        C(4, 10, 5, 2.5, 3, 2, "pelo", "#FFF6E4", det={"north": [(0.5, 0.5, 1.5, 2, "#F29BBC")]}),
        C(9.5, 10, 5, 2.5, 3, 2, "pelo", "#FFF6E4", det={"north": [(0.5, 0.5, 1.5, 2, "#F29BBC")]}),
        C(4, 10, 6.8, 2.5, 1, 0.5, "pelo", "#F28C38"),
        C(9.5, 10, 6.8, 2.5, 1, 0.5, "pelo", "#F28C38"),
    ],
    luz=12, mapa="#FFF6E4", dica="A cabeça da raposa brilha por dentro.",
)

# ───────────────────────────── estátuas e bichinhos ─────────────────────────────
novo(
    "estatua_raposa", "Estátua da Kitsune", "Kitsune Statue", 1800,
    [
        C(2, 0, 2, 12, 2, 12, "pedra", "#B9B9C2", par={"musgo": 1}),
        C(3.5, 2, 7, 9, 5, 6, "pedra", "#E9E7F0"),
        C(5, 2, 5, 6, 7, 4.5, "pedra", "#EFEDF5"),
        C(5, 2, 3.5, 2, 5, 2, "pedra", "#E9E7F0"),
        C(9, 2, 3.5, 2, 5, 2, "pedra", "#E9E7F0"),
        C(4.5, 8.5, 3, 7, 5, 5.5, "pedra", "#F2F0F8", det={"north": olhos(7, 0.7, dx=1.3, tam=(1, 1.2))}),
        C(6, 9, 1.5, 4, 2.5, 2, "pedra", "#F2F0F8", det={"north": [(1.4, 0.3, 1.2, 0.8, PRETO)]}),
        C(4.5, 13.5, 5, 2, 3, 1.5, "pedra", "#F2F0F8", det={"north": [(0.5, 0.5, 1, 2, ROSA_ESC)]}),
        C(9.5, 13.5, 5, 2, 3, 1.5, "pedra", "#F2F0F8", det={"north": [(0.5, 0.5, 1, 2, ROSA_ESC)]}),
        C(4.5, 6.5, 4.6, 7, 3, 0.9, "tecido", VERM),
        C(7.5, 4.5, 4.3, 1, 1.5, 0.8, "ouro"),
        C(5.5, 2, 13, 5, 3, 2.5, "pedra", "#E9E7F0"),
        C(6, 4, 13.5, 4, 5, 2.5, "pedra", "#EFEDF5"),
        C(6.5, 8, 13, 3, 4, 2, "pedra", "#F2F0F8"),
    ],
    mapa="#E9E7F0", dica="Guardiã de pedra com babador vermelho.",
)

novo(
    "pelucia_kitsune", "Pelúcia Kitsune", "Kitsune Plush", 420,
    [
        C(4.5, 0, 5, 7, 5, 6, "pelo", BRANCO),
        C(3, 4.5, 2.5, 10, 8, 9, "pelo", "#FBFAFE", det={"north": [
            (2, 3.5, 2, 2.5, AZUL), (6, 3.5, 2, 2.5, AZUL), (2.2, 3.6, 0.8, 0.8, "#FFFFFF"), (6.2, 3.6, 0.8, 0.8, "#FFFFFF"),
            (1, 6, 1.5, 1, "#FF9FB8"), (7.5, 6, 1.5, 1, "#FF9FB8"), (4.5, 6.4, 1, 0.5, PRETO), (7.4, 0.6, 1.4, 1.4, PRETO)]}),
        C(3, 12.5, 3.5, 3, 3, 2, "pelo", "#FBFAFE", det={"north": [(0.5, 0.5, 2, 2, "#FFB9CB")]}),
        C(10, 12.5, 3.5, 3, 3, 2, "pelo", "#FBFAFE", det={"north": [(0.5, 0.5, 2, 2, "#FFB9CB")]}),
        C(2.5, 1, 5.5, 2, 3.5, 2.5, "pelo", BRANCO),
        C(11.5, 1, 5.5, 2, 3.5, 2.5, "pelo", BRANCO),
        C(5, 0, 3.5, 2.5, 1.5, 2.5, "pelo", BRANCO),
        C(8.5, 0, 3.5, 2.5, 1.5, 2.5, "pelo", BRANCO),
        C(5.5, 1, 11, 5, 5, 4, "pelo", "#FBFAFE"),
        C(6, 5.5, 12, 4, 3, 3, "pelo", "#F28C38"),
    ],
    mapa="#FBFAFE", dica="Fofa, macia e muito sua.",
)

# ───────────────────────────── arquitetura e jardim ─────────────────────────────
novo(
    "torii_mini", "Mini Torii", "Mini Torii", 700,
    [
        C(1.5, 0, 5.5, 3.5, 1, 4, "pedra", "#A9A9B2"),
        C(11, 0, 5.5, 3.5, 1, 4, "pedra", "#A9A9B2"),
        C(2, 1, 6, 2.5, 11, 3, "laca", VERM),
        C(11.5, 1, 6, 2.5, 11, 3, "laca", VERM),
        C(2.5, 8.5, 6.5, 11, 1.5, 2, "laca", VERM),
        C(7, 10, 6.5, 2, 2, 2, "laca", PRETO, det={"north": [(0.5, 0.5, 1, 1, OURO)]}),
        C(1, 12, 5.5, 14, 1.5, 4, "laca", VERM),
        C(0, 13.5, 5, 16, 1.5, 5, "laca", "#1E1D26"),
    ],
    colisao=False, mapa=VERM, dica="Um portal para passar pensando.",
)

novo(
    "bonsai_sakura", "Bonsai de Sakura", "Sakura Bonsai", 520,
    [
        C(4.5, 0, 4.5, 7, 1, 7, "ceramica", "#E7ECF7"),
        C(4, 1, 4, 8, 3, 8, "ceramica", "#F4F6FA", par={"banda": AZUL}),
        C(3.5, 3.5, 3.5, 9, 1, 9, "ceramica", "#E7ECF7"),
        C(4.5, 4.5, 4.5, 7, 0.5, 7, "liso", MAD_ESC),
        C(7, 5, 7, 2, 3, 2, "madeira", MAD_ESC),
        C(6, 8, 6.5, 2, 2, 2, "madeira", MAD_ESC),
        C(8, 9, 7, 2, 2, 2, "madeira", MAD_ESC),
        C(5, 8.5, 7, 1.5, 1, 1.5, "madeira", MAD_ESC),
        C(2, 10, 2, 12, 2.5, 12, "sakura"),
        C(3, 12.5, 3, 10, 2, 10, "sakura"),
        C(5, 14.5, 5, 6, 1.5, 6, "sakura"),
        C(1, 8, 3, 5, 2.5, 8, "sakura"),
        C(10, 7.5, 4, 5, 2.5, 8, "sakura"),
        C(1.5, 6.5, 5, 1, 1.5, 1, "sakura"),
        C(13.5, 5.5, 8, 1, 1.5, 1, "sakura"),
    ],
    mapa=ROSA, dica="Pétalas rosa o ano todo.",
)


from decor_modelos_b import *  # noqa: E402,F401,F403  (segundo lote de blocos)
