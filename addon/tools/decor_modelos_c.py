"""Terceiro lote de blocos de decoração Kitsune: a praça (banco grande, poste, jardineira, mesa de piquenique). Veja decor_motor.py."""
from __future__ import annotations

from decor_modelos import BRANCO, CREME, MAD, MAD_ESC, OURO, ROSA, ROSA_ESC, LILAS, PRETO, VERM, novo
from decor_motor import C

FERRO_ESC, VERDE = "#3B3F4A", "#5E9B4F"

# Banco de praça GRANDE: ocupa o bloco inteiro de ponta a ponta (o Banco de Jardim é bem menor), com encosto alto, braços e pés de ferro.
novo(
    "banco_praca", "Banco de Praça", "Park Bench", 520,
    [
        # pés e base de ferro
        C(0.5, 0, 3, 1.5, 8, 2, "ferro", FERRO_ESC), C(14, 0, 3, 1.5, 8, 2, "ferro", FERRO_ESC),
        C(0.5, 0, 10.5, 1.5, 8, 2, "ferro", FERRO_ESC), C(14, 0, 10.5, 1.5, 8, 2, "ferro", FERRO_ESC),
        C(0.5, 7, 3, 1.5, 1, 9.5, "ferro", FERRO_ESC), C(14, 7, 3, 1.5, 1, 9.5, "ferro", FERRO_ESC),
        # assento: três ripas largas
        C(0, 8, 3, 16, 1, 3, "madeira", MAD), C(0, 8, 6.4, 16, 1, 3, "madeira", MAD_ESC), C(0, 8, 9.8, 16, 1, 3, "madeira", MAD),
        # braços
        C(0, 11, 3.5, 1.5, 1, 8, "ferro", FERRO_ESC), C(14.5, 11, 3.5, 1.5, 1, 8, "ferro", FERRO_ESC),
        C(0.5, 9, 3.5, 1, 2, 1.2, "ferro", FERRO_ESC), C(14.5, 9, 3.5, 1, 2, 1.2, "ferro", FERRO_ESC),
        # encosto: hastes de ferro e quatro ripas
        C(0.5, 8, 12.6, 1.5, 9, 1.3, "ferro", FERRO_ESC), C(14, 8, 12.6, 1.5, 9, 1.3, "ferro", FERRO_ESC),
        C(2, 9.5, 12.8, 12, 1.6, 1, "madeira", MAD), C(2, 11.5, 12.8, 12, 1.6, 1, "madeira", MAD_ESC),
        C(2, 13.5, 12.8, 12, 1.6, 1, "madeira", MAD), C(2, 15.4, 12.8, 12, 0.6, 1, "madeira", MAD_ESC),
    ],
    mapa=MAD, dica="Grande, de ferro e madeira, para a praça toda sentar.",
)

# Poste de praça: ferro com lanterna no topo
novo(
    "poste_praca", "Poste de Praça", "Park Lamppost", 360,
    [
        C(5, 0, 5, 6, 1.5, 6, "ferro", FERRO_ESC), C(6, 1.5, 6, 4, 1.5, 4, "ferro", FERRO_ESC),
        C(7, 3, 7, 2, 7, 2, "ferro", FERRO_ESC),
        C(6.5, 10, 6.5, 3, 1, 3, "ferro", FERRO_ESC),
        C(5.5, 11, 5.5, 5, 4, 5, "laca", "#FFE9A8"),
        C(5, 15, 5, 6, 1, 6, "ferro", FERRO_ESC),
    ],
    luz=14, mapa=FERRO_ESC, dica="Uma luz quente para a rua da sua base.",
)

# Jardineira: caixa de madeira com flores
novo(
    "jardineira", "Jardineira", "Planter Box", 240,
    [
        C(0, 0, 2, 16, 6, 12, "madeira", MAD), C(0.8, 5, 2.8, 14.4, 1.5, 10.4, "liso", "#4A3322"),
        C(1, 6, 3, 14, 2, 10, "folha"),
        C(2, 8, 4, 2.5, 2.5, 2.5, "sakura"), C(5.5, 8, 6.5, 2.5, 3, 2.5, "tecido", LILAS), C(9, 8, 4, 2.5, 2.5, 2.5, "tecido", "#FFFFFF"),
        C(12, 8, 6.5, 2.5, 3, 2.5, "sakura"), C(7, 8, 9, 2.5, 2.5, 2.5, "tecido", OURO),
        C(0, 5.2, 1.8, 16, 0.8, 0.5, "madeira", MAD_ESC), C(0, 5.2, 13.7, 16, 0.8, 0.5, "madeira", MAD_ESC),
    ],
    mapa=ROSA, dica="Flores para dar vida ao canteiro.",
)

# Mesa de piquenique com bancos dos dois lados
novo(
    "mesa_piquenique", "Mesa de Piquenique", "Picnic Table", 480,
    [
        C(0, 11, 4, 16, 1.5, 8, "madeira", MAD), C(0, 11.2, 7.6, 16, 0.4, 0.8, "madeira", MAD_ESC),
        C(2, 0, 3.5, 2, 11, 1.2, "madeira", MAD_ESC), C(12, 0, 3.5, 2, 11, 1.2, "madeira", MAD_ESC),
        C(2, 0, 11.3, 2, 11, 1.2, "madeira", MAD_ESC), C(12, 0, 11.3, 2, 11, 1.2, "madeira", MAD_ESC),
        C(0, 6, 0.5, 16, 1.2, 3, "madeira", MAD), C(0, 6, 12.5, 16, 1.2, 3, "madeira", MAD),
        C(2, 5, 1, 2, 1, 2, "madeira", MAD_ESC), C(12, 5, 1, 2, 1, 2, "madeira", MAD_ESC),
        C(2, 5, 13, 2, 1, 2, "madeira", MAD_ESC), C(12, 5, 13, 2, 1, 2, "madeira", MAD_ESC),
        C(6, 12.5, 6, 4, 0.4, 4, "tecido", "#E8453C"), C(7.2, 12.9, 7.2, 1.6, 1.4, 1.6, "ceramica", "#F4F6FA"),
    ],
    mapa=MAD, dica="Toalha vermelha e um bule no meio.",
)
