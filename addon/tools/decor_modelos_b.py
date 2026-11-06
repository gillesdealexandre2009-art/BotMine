"""Segundo lote dos blocos de decoração Kitsune (veja decor_modelos.py)."""
from __future__ import annotations

import random

from decor_modelos import AZUL, BRANCO, CREME, LILAS, MAD, MAD_ESC, OURO, PRETO, ROSA, ROSA_ESC, VERM, VERM_ESC, lados, novo
from decor_motor import C

# ───────────────────────────── iluminação ─────────────────────────────
novo(
    "luminaria_lua", "Luminária da Lua", "Moon Lamp", 340,
    [
        C(4.5, 0, 4.5, 7, 1, 7, "madeira", MAD_ESC),
        C(7, 1, 7, 2, 3, 2, "ouro"),
        C(4, 4, 6.5, 7, 2, 3, "luz", "#FFF3C4"),
        C(2.5, 6, 6.5, 4, 2, 3, "luz", "#FFF3C4"),
        C(1.5, 8, 6.5, 3.5, 4, 3, "luz", "#FFEFB0"),
        C(2.5, 12, 6.5, 4, 2, 3, "luz", "#FFF3C4"),
        C(4, 14, 6.5, 7, 2, 3, "luz", "#FFF3C4"),
        C(8, 9, 7.2, 2, 2, 1.6, "luz", "#FFFFFF"),
        C(11, 12, 7.5, 1, 1, 1, "luz", "#FFFFFF"),
        C(12.5, 7, 7.5, 1, 1, 1, "luz", "#FFFFFF"),
    ],
    luz=14, mapa="#FFF3C4", dica="Uma lua crescente só sua.",
)

novo(
    "lampiao_sakura", "Lampião de Sakura", "Sakura Lamppost", 280,
    [
        C(6.5, 0, 6.5, 3, 1, 3, "madeira", MAD_ESC),
        C(7.5, 1, 7.5, 1, 8, 1, "madeira", MAD_ESC),
        C(4, 9, 4, 8, 1, 8, "laca", PRETO),
        C(3, 10, 3, 10, 5, 10, "papel", "#F7B6CF", det=lados((0, 1.5, 10, 0.5, ROSA_ESC), (0, 3, 10, 0.5, ROSA_ESC), (4, 1, 2, 2, "#FFFFFF"))),
        C(4, 15, 4, 8, 1, 8, "laca", PRETO),
    ],
    luz=12, mapa=ROSA, dica="Luz rosada para a rua da sua base.",
)

novo(
    "sino_vento", "Sino de Vento", "Wind Chime", 200,
    [
        C(5, 13, 5, 6, 1, 6, "ferro"),
        C(7.5, 14, 7.5, 1, 2, 1, "ouro"),
        C(5.5, 11, 5.5, 5, 2, 5, "vidro", "#BFE6FF"),
        C(4.5, 8, 4.5, 7, 3, 7, "vidro", "#BFE6FF"),
        C(4, 7, 4, 8, 1, 8, "vidro", "#9FD3F5"),
        C(7.5, 5.5, 7.5, 1, 2.5, 1, "ferro"),
        C(7.75, 2.5, 7.75, 0.5, 3.5, 0.5, "corda"),
        C(6, 0, 7.75, 4, 3, 0.5, "papel", ROSA, det={"north": [(1.2, 0.5, 1.6, 2, ROSA_ESC)], "south": [(1.2, 0.5, 1.6, 2, ROSA_ESC)]}),
    ],
    render="blend", colisao=False, mapa="#BFE6FF", dica="Tilinta com o vento (sem som, por enquanto).",
)

# ───────────────────────────── estruturas e jardim ─────────────────────────────
_ramo = [(1, 9, 3, 0.5, MAD_ESC), (4, 8, 3, 0.5, MAD_ESC), (7, 7, 3, 0.5, MAD_ESC), (10, 6, 3, 0.5, MAD_ESC),
         (2.5, 7.5, 1, 1, ROSA), (5.5, 6.5, 1, 1, ROSA_ESC), (8.5, 5.5, 1, 1, ROSA), (11.5, 4.5, 1, 1, ROSA_ESC), (12.5, 5.5, 1, 1, ROSA),
         (3.5, 9.5, 1, 1, ROSA), (6.5, 8.5, 1, 1, ROSA), (9.5, 7.5, 1, 1, ROSA_ESC), (12, 1.5, 3, 3, "#F8E7B0")]
novo(
    "biombo_shoji", "Biombo Shoji", "Shoji Screen", 380,
    [
        C(0, 1, 7, 16, 14, 2, "shoji", mt={f: "madeira" for f in ("up", "down", "east", "west")}, c=None,
          cf={f: MAD for f in ("up", "down", "east", "west")}, det={"north": _ramo, "south": _ramo}),
        C(1, 0, 6, 3, 1, 4, "madeira", MAD_ESC),
        C(12, 0, 6, 3, 1, 4, "madeira", MAD_ESC),
    ],
    mapa="#FFF3E0", dica="Papel de arroz com ramo de sakura e lua.",
)

novo("tatame", "Tatame", "Tatami Mat", 120, [C(0, 0, 0, 16, 1, 16, "tatame", "#B7C98A", par={"borda": "#2F4F45"})], mapa="#B7C98A", dica="Pisos tradicionais.")

_ondas = []
for j in range(8):
    for i in range(-1, 5):
        ox = i * 4 + (2 if j % 2 else 0)
        oy = j * 2
        _ondas += [(ox, oy, 3, 0.5, "#BFD6F5"), (ox + 0.5, oy + 0.5, 2, 0.5, "#8FB4E8"), (ox + 1, oy + 1, 1, 0.5, "#5B7DE8")]
novo("tapete_ondas", "Tapete de Ondas", "Wave Rug", 140, [C(0, 0, 0, 16, 1, 16, "liso", "#2E4E8A", det={"up": _ondas})], mapa="#2E4E8A", dica="Padrão tradicional de ondas.")

_r = random.Random(7)
_petalas = [(_r.randint(0, 15), _r.randint(0, 15), 1, 1, _r.choice(["#FFB9CB", "#F29BBC", "#FFFFFF", "#FFD4E4"])) for _ in range(34)]
novo("tapete_sakura", "Tapete de Pétalas", "Petal Rug", 160, [C(0, 0, 0, 16, 1, 16, "liso", "#F7E3EC", det={"up": _petalas})], mapa="#F7E3EC", dica="Pétalas caídas para sempre.")

novo(
    "mesa_baixa", "Mesa Baixa de Chá", "Low Tea Table", 360,
    [
        C(1, 6, 1, 14, 2, 14, "madeira", MAD),
        C(2, 0, 2, 2, 6, 2, "madeira", MAD_ESC), C(12, 0, 2, 2, 6, 2, "madeira", MAD_ESC),
        C(2, 0, 12, 2, 6, 2, "madeira", MAD_ESC), C(12, 0, 12, 2, 6, 2, "madeira", MAD_ESC),
        C(4, 8, 4, 3, 0.5, 3, "ceramica", "#E7ECF7"),
        C(4.5, 8.5, 4.5, 2, 1.5, 2, "ceramica", "#F4F6FA", par={"banda": AZUL}),
        C(9, 8, 9, 3.5, 2.5, 3.5, "ceramica", "#8FB4E8"),
        C(9.75, 10.5, 9.75, 2, 0.5, 2, "ceramica", "#F4F6FA"),
        C(8, 9, 10, 1, 1, 0.5, "ceramica", "#8FB4E8"),
        C(5, 8, 10, 3, 0.5, 3, "ceramica", "#E7ECF7"),
        C(5.8, 8.5, 10.8, 1.4, 1, 1.4, "dango", "#FFD4E4"),
    ],
    mapa=MAD, dica="Com bule, xícara e dango.",
)

for _id, _nome, _en, _cor in (("almofada_rosa", "Almofada Rosa", "Pink Cushion", "#E58FB0"),
                              ("almofada_lilas", "Almofada Lilás", "Lilac Cushion", "#B9A6F0"),
                              ("almofada_laranja", "Almofada Laranja", "Orange Cushion", "#F28C38")):
    novo(
        _id, _nome, _en, 100,
        [C(2, 0, 2, 12, 2.5, 12, "tecido", _cor), C(1.5, 0, 1.5, 1.5, 3, 1.5, "tecido", _cor), C(13, 0, 1.5, 1.5, 3, 1.5, "tecido", _cor),
         C(1.5, 0, 13, 1.5, 3, 1.5, "tecido", _cor), C(13, 0, 13, 1.5, 3, 1.5, "tecido", _cor), C(7, 2.5, 7, 2, 0.5, 2, "ouro")],
        mapa=_cor, dica="Zabuton macio para sentar.",
    )

novo(
    "jardim_zen", "Jardim Zen", "Zen Garden", 460,
    [
        C(0, 0, 0, 16, 2.5, 1, "madeira", MAD), C(0, 0, 15, 16, 2.5, 1, "madeira", MAD),
        C(0, 0, 1, 1, 2.5, 14, "madeira", MAD), C(15, 0, 1, 1, 2.5, 14, "madeira", MAD),
        C(1, 0, 1, 14, 1.5, 14, "madeira", MAD_ESC),
        C(1, 1.5, 1, 14, 0.5, 14, "areia", "#E9DDC0"),
        C(4, 2, 4, 4, 3, 3, "pedra", "#9A9AA3", par={"musgo": 1}), C(5, 5, 4.5, 2, 1, 2, "pedra", "#A9A9B2"),
        C(10, 2, 9, 3, 2, 3, "pedra", "#9A9AA3"),
        C(10, 2, 3, 3, 0.5, 3, "folha"), C(12.5, 2, 2.5, 0.5, 5, 0.5, "bambu"), C(11.5, 2, 3.5, 0.5, 4, 0.5, "bambu"),
    ],
    mapa="#E9DDC0", dica="Areia rastelada e pedras com musgo.",
)

novo(
    "tigela_lotus", "Tigela de Lótus", "Lotus Bowl", 300,
    [
        C(3, 0, 3, 10, 1, 10, "ceramica", "#E7ECF7"),
        C(2, 1, 2, 12, 3, 12, "ceramica", "#F4F6FA", par={"banda": AZUL}),
        C(3, 4, 3, 10, 0.5, 10, "agua", "#6FB2F2"),
        C(3.5, 4.5, 3.5, 4, 0.3, 4, "folha"), C(9, 4.5, 9, 3, 0.3, 3, "folha"),
        C(5.5, 4.5, 5.5, 5, 0.8, 5, "sakura"), C(6.5, 5.3, 6.5, 3, 0.8, 3, "sakura"), C(7.25, 6, 7.25, 1.5, 0.7, 1.5, "ouro"),
    ],
    mapa="#6FB2F2", dica="Água calma e uma flor de lótus.",
)

novo(
    "caixa_oferendas", "Caixa de Oferendas", "Offering Box", 380,
    [
        C(1, 0, 3, 14, 6, 11, "madeira", MAD_ESC),
        C(0, 6, 2, 16, 1.5, 13, "madeira", MAD, det={"up": [(0, i * 2, 16, 0.5, "#2E1B0E") for i in range(1, 7)]}),
        C(1, 7.5, 2, 1.5, 6, 1.5, "madeira", MAD_ESC), C(13.5, 7.5, 2, 1.5, 6, 1.5, "madeira", MAD_ESC),
        C(1, 7.5, 13.5, 1.5, 6, 1.5, "madeira", MAD_ESC), C(13.5, 7.5, 13.5, 1.5, 6, 1.5, "madeira", MAD_ESC),
        C(0, 13.5, 0, 16, 1.5, 16, "telha", "#3D4254"),
        C(2, 12, 2, 12, 1, 1, "corda"),
        C(7, 10.5, 1.5, 2, 1.5, 1.5, "ouro"), C(7.5, 12, 1.7, 1, 1.5, 0.6, "tecido", VERM),
    ],
    mapa=MAD_ESC, dica="Para jogar uma moedinha e fazer um pedido.",
)

novo(
    "pergaminho_kitsune", "Pergaminho Kitsune", "Kitsune Scroll", 260,
    [
        C(3, 1.5, 14, 10, 13, 1, "papel", CREME, det={"north": [
            (3, 3, 1, 1, PRETO), (6, 3, 1, 1, PRETO), (3, 4, 4, 1, PRETO), (3.5, 5, 3, 1.5, PRETO), (4.5, 6.5, 1, 1, PRETO),
            (4.5, 5.2, 0.5, 0.5, "#FFFFFF"), (5.5, 5.2, 0.5, 0.5, "#FFFFFF"), (1, 10.5, 1.5, 1.5, VERM), (7.5, 1, 1.5, 7, "#8E8E99")]}),
        C(2, 0.5, 13.5, 12, 1, 2, "madeira", MAD_ESC), C(2, 14.5, 13.5, 12, 1, 2, "madeira", MAD_ESC),
        C(1, 14.5, 13.5, 1, 1, 2, "ouro"), C(14, 14.5, 13.5, 1, 1, 2, "ouro"),
    ],
    mapa=CREME, dica="Uma raposa a nanquim.",
)

novo(
    "espelho_lunar", "Espelho Lunar", "Moon Mirror", 420,
    [
        C(5, 5, 14.25, 6, 6, 0.75, "espelho"),
        C(5, 11, 14, 6, 1, 1.5, "ouro"), C(5, 4, 14, 6, 1, 1.5, "ouro"), C(4, 5, 14, 1, 6, 1.5, "ouro"), C(11, 5, 14, 1, 6, 1.5, "ouro"),
        C(4, 4, 14, 1, 1, 1.5, "ouro"), C(11, 4, 14, 1, 1, 1.5, "ouro"), C(4, 11, 14, 1, 1, 1.5, "ouro"), C(11, 11, 14, 1, 1, 1.5, "ouro"),
        C(7, 12, 14, 2, 2, 1.5, "ouro"), C(7.5, 14, 14, 1, 1, 1, "ouro"),
    ],
    mapa="#D8EEFF", dica="Reflete a luz da lua.",
)

novo(
    "cristal_lua", "Cristal da Lua", "Moon Crystal", 900,
    [
        C(5, 0, 5, 6, 2, 6, "pedra", "#C9C9D3"), C(6, 2, 6, 4, 1, 4, "pedra", "#B4B4BD"),
        C(6, 3.5, 6, 4, 3, 4, "cristal", "#B9A6F0"), C(5, 6.5, 5, 6, 4, 6, "cristal", "#C8B8FF"),
        C(6, 10.5, 6, 4, 3, 4, "cristal", "#B9A6F0"), C(7, 13.5, 7, 2, 2, 2, "cristal", "#E6DCFF"),
        C(2, 8, 3, 1.5, 2, 1.5, "cristal", "#C8B8FF"), C(12, 11, 10, 1.5, 2, 1.5, "cristal", "#B9A6F0"), C(12.5, 5, 3, 1, 1.5, 1, "cristal", "#E6DCFF"),
    ],
    luz=14, mapa=LILAS, dica="Brilha em lilás, de dia e de noite.",
)

novo(
    "cauda_fofa", "Cauda Fofa", "Fluffy Tail", 480,
    [
        C(4, 0, 4, 8, 3, 8, "pelo", BRANCO),
        C(3.5, 3, 3.5, 9, 3, 9, "pelo", "#FBFAFE"),
        C(3, 6, 3.5, 9, 3, 9, "pelo", BRANCO),
        C(3.5, 9, 4, 8, 3, 8, "pelo", "#FBFAFE"),
        C(4.5, 12, 5, 6, 2, 6, "pelo", BRANCO),
        C(5.5, 14, 6, 4, 1.5, 4, "pelo", "#F28C38"),
        C(6.5, 15.5, 7, 2, 0.5, 2, "pelo", PRETO),
    ],
    mapa=BRANCO, dica="A cauda da Kiza, em tamanho gigante.",
)

novo(
    "dango_prato", "Dango e Mochi", "Dango and Mochi", 150,
    [
        C(2, 0, 2, 12, 1, 12, "ceramica", "#E7ECF7"),
        C(10.5, 1, 10.5, 1, 11, 1, "bambu"),
        C(9.5, 1.5, 9.5, 3, 3, 3, "dango", "#FFD4E4"), C(9.5, 4.5, 9.5, 3, 3, 3, "dango", "#FFFFFF"), C(9.5, 7.5, 9.5, 3, 3, 3, "dango", "#B8E0A0"),
        C(3, 1, 3, 5, 2, 5, "dango", "#FFFFFF"), C(3.5, 3, 3.5, 4, 1.5, 4, "dango", "#FFFFFF"), C(4.5, 4.5, 4.5, 2, 1, 2, "dango", "#E8453C"),
    ],
    mapa="#FFD4E4", dica="Doce de festival, só de enfeite.",
)

novo(
    "shimenawa", "Shimenawa", "Shimenawa", 220,
    [
        C(0, 12, 7, 16, 2, 2, "corda"), C(7, 11, 6.5, 2, 4, 3, "corda"),
        C(3, 6, 7.5, 2, 6, 0.5, "papel", BRANCO), C(10.5, 6, 7.5, 2, 6, 0.5, "papel", BRANCO), C(6.5, 8, 7.5, 2, 3, 0.5, "papel", BRANCO),
        C(3.5, 5, 7.5, 1, 1, 0.5, "papel", BRANCO), C(11, 5, 7.5, 1, 1, 0.5, "papel", BRANCO),
    ],
    colisao=False, mapa="#D9C7A0", dica="Corda sagrada com papéis shide.",
)

novo(
    "banco_jardim", "Banco de Jardim", "Garden Bench", 320,
    [
        C(1, 5, 3, 14, 1.5, 10, "madeira", MAD),
        C(2, 0, 4, 2, 5, 2, "madeira", MAD_ESC), C(12, 0, 4, 2, 5, 2, "madeira", MAD_ESC),
        C(2, 0, 9, 2, 5, 2, "madeira", MAD_ESC), C(12, 0, 9, 2, 5, 2, "madeira", MAD_ESC),
        C(1.5, 6.5, 12.5, 1.5, 6, 1, "madeira", MAD_ESC), C(13, 6.5, 12.5, 1.5, 6, 1, "madeira", MAD_ESC),
        C(1, 7.5, 12.5, 14, 1.5, 1, "madeira", MAD), C(1, 10, 12.5, 14, 1.5, 1, "madeira", MAD),
    ],
    mapa=MAD, dica="Um lugar para ver as pétalas cair.",
)

novo(
    "painel_bambu", "Painel de Bambu", "Bamboo Panel", 200,
    [C(i * 2, 0, 7, 2, 14, 2, "bambu", "#9CC76B" if i % 2 else "#86B35A") for i in range(8)]
    + [C(0, 4, 6.5, 16, 0.8, 3, "corda"), C(0, 10, 6.5, 16, 0.8, 3, "corda"), C(0, 14, 6.5, 16, 1, 3, "madeira", MAD_ESC)],
    mapa="#9CC76B", dica="Divisória de bambu amarrada.",
)

novo(
    "vaso_flores", "Vaso de Flores", "Flower Vase", 180,
    [
        C(5.5, 0, 5.5, 5, 1, 5, "ceramica", "#E7ECF7"), C(5, 1, 5, 6, 5, 6, "ceramica", "#8FB4E8", par={"banda": "#F4F6FA"}),
        C(6, 6, 6, 4, 2, 4, "ceramica", "#8FB4E8"),
        C(7, 8, 7, 0.5, 5, 0.5, "folha"), C(8.5, 8, 8, 0.5, 4, 0.5, "folha"), C(6.5, 8, 8.5, 0.5, 3, 0.5, "folha"),
        C(6, 13, 6, 2.5, 2, 2.5, "sakura"), C(8, 12, 7.5, 2.5, 2, 2.5, "tecido", LILAS), C(5.5, 11, 8, 2.5, 2, 2.5, "tecido", "#FFFFFF"),
    ],
    mapa="#8FB4E8", dica="Flores frescas que nunca murcham.",
)

novo(
    "pagode_mini", "Mini Pagode", "Mini Pagoda", 950,
    [
        C(3, 0, 3, 10, 1, 10, "pedra", "#A9A9B2"),
        C(4, 1, 4, 8, 3, 8, "laca", VERM, det=lados((3, 0.5, 2, 2, "#F2C14E"))),
        C(2, 4, 2, 12, 1, 12, "telha", "#3D4254"),
        C(5, 5, 5, 6, 3, 6, "laca", VERM, det=lados((2, 0.5, 2, 2, "#F2C14E"))),
        C(3, 8, 3, 10, 1, 10, "telha", "#3D4254"),
        C(6, 9, 6, 4, 3, 4, "laca", VERM),
        C(4, 12, 4, 8, 1, 8, "telha", "#3D4254"),
        C(7.5, 13, 7.5, 1, 3, 1, "ouro"),
    ],
    luz=0, mapa=VERM, dica="Três andares de telhado.",
)

novo("pedra_jardim", "Pedra de Passagem", "Stepping Stone", 90, [C(2, 0, 2, 12, 1.5, 12, "pedra", "#9A9AA3", par={"musgo": 1}), C(5, 1.5, 5, 6, 0.5, 6, "folha")], mapa="#9A9AA3", dica="Pedra com musgo para o caminho.")

novo(
    "ponte_arco", "Ponte Arqueada", "Arched Bridge", 450,
    [
        C(0, 0, 3, 3, 2, 10, "madeira", MAD), C(3, 1, 3, 3, 2, 10, "madeira", MAD), C(6, 2, 3, 4, 2, 10, "madeira", MAD),
        C(10, 1, 3, 3, 2, 10, "madeira", MAD), C(13, 0, 3, 3, 2, 10, "madeira", MAD),
        C(0, 2, 3, 1, 3, 1, "laca", VERM), C(0, 2, 12, 1, 3, 1, "laca", VERM), C(15, 2, 3, 1, 3, 1, "laca", VERM), C(15, 2, 12, 1, 3, 1, "laca", VERM),
        C(7.5, 4, 3, 1, 3, 1, "laca", VERM), C(7.5, 4, 12, 1, 3, 1, "laca", VERM),
        C(0, 5, 3, 16, 0.8, 1, "laca", VERM_ESC), C(0, 5, 12, 16, 0.8, 1, "laca", VERM_ESC),
    ],
    mapa=MAD, dica="Para atravessar o laguinho com estilo.",
)
from decor_modelos_c import *  # noqa: E402,F401,F403  (terceiro lote: praça)
