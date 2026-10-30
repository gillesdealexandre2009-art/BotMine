"""Modelo do bloco FORJA KITSUNE (cubos em 0..16; frente = norte, -z). Fica fora do catálogo da loja decorativa: não se compra.

Estética da coleção Kitsune: preto grafite, vermelho escuro, prata envelhecida e branco perolado, com uma brasa acesa.
Uma forja japonesa baixa: fornalha de pedra à esquerda, bigorna de ferro à direita, dois pilares de laca e uma viga com a máscara de raposa.
"""
from __future__ import annotations

from decor_motor import Bloco, C

GRAFITE, GRAFITE_CL, VERM_ESC, VERM = "#2B2B33", "#3A3A44", "#8E1F25", "#B02A30"
PRATA, PRATA_ESC, PEROLA, BRASA, PRETO = "#A9ACB8", "#7C7F8C", "#F1EEF5", "#FF6A2B", "#1D1C22"

FORJA = Bloco(
    "forja_kitsune", "Forja Kitsune", "Kitsune Forge", 0,
    [
        # base de pedra grafite
        C(0.5, 0, 1.5, 15, 2, 13, "pedra", GRAFITE),
        # fornalha à esquerda, com a brasa no topo
        C(1.5, 2, 3, 6.5, 4.5, 9, "pedra", GRAFITE_CL),
        C(2.2, 6.5, 3.7, 5.1, 0.6, 7.6, "luz", BRASA),
        C(2.6, 7.1, 5.2, 1.2, 0.5, 1.2, "luz", "#FFC25A"),
        C(5.6, 7.1, 8.0, 1.2, 0.5, 1.2, "luz", "#FFC25A"),
        # bigorna de ferro à direita
        C(9, 2, 4.5, 5.5, 1.5, 7, "ferro", PRATA_ESC),
        C(9.8, 3.5, 5.3, 3.9, 2.5, 5.4, "ferro", PRATA),
        C(8.6, 6, 4, 6.3, 2.2, 8, "ferro", PRATA),
        C(7.2, 6.6, 6.2, 1.6, 1.4, 3.6, "ferro", PRATA_ESC),
        # faixa de laca vermelha na cintura da bigorna
        C(9.6, 4, 5.1, 4.3, 0.9, 5.8, "laca", VERM_ESC),
        # pilares de laca ao fundo (sul), para a frente ficar aberta
        C(0.8, 2, 12.6, 1.6, 10, 1.6, "laca", VERM_ESC),
        C(13.6, 2, 12.6, 1.6, 10, 1.6, "laca", VERM_ESC),
        # viga e máscara de raposa
        C(0.3, 12, 12.2, 15.4, 1.4, 2.4, "laca", PRETO),
        C(5.8, 8.6, 11.3, 4.4, 3.4, 0.9, "pedra", PEROLA, det={"north": [
            (0.7, 1.1, 1, 0.5, VERM), (2.7, 1.1, 1, 0.5, VERM), (1.7, 2.2, 1, 0.5, PRETO),
        ]}),
        C(5.8, 11.4, 11.3, 1.1, 1.1, 0.9, "pedra", PEROLA),
        C(9.1, 11.4, 11.3, 1.1, 1.1, 0.9, "pedra", PEROLA),
    ],
    luz=9, mapa="#2B2B33", gira=True, dica="Forja de aparência dos Kitsunes.",
)
