"""Os TRIDENTES de cada tema (Kitsune, Nove Caudas, Cristal, MikuDayo, Bocchi, Cavaleiro): cada um com cabeça, cabo e enfeites próprios.

Quadro do desenho (o mesmo do tridente do jogo, em escala de pixel): haste vertical em x = z = 0, ponta para cima (+y), a cabeça é CHATA no plano x-y
(as pontas se abrem em x e são finas em z) como o tridente de vanilla. O pé do cabo fica em y = 10 e a cabeça termina antes de y = 41 (na hora de
escrever, tudo desce 13 para o pé ficar em y = -3 como o `pole` do tridente do jogo: ver `DESCE_POLE`). Só cubos SEM giro: assim o mesmo desenho vira o
modelo do tridente voando (haste em z) sem depender do sinal de rotação, e nada fica solto (conferido por conectividade.py).

  * Kitsune    : lança central de aço entre duas pontas curvas de orelha de raposa (ponta vermelha), colarinho com sininho (suzu);
  * Nove Caudas: três caudas de ouro e pelo (a do meio mais alta), colarinho com nove tufos em leque;
  * Cristal    : três cristais facetados presos por garras de metal, com o núcleo aceso;
  * MikuDayo   : maria-chiquinhas turquesa nas pontas dos lados e fones de ouvido acesos no colarinho;
  * Bocchi     : cabeça de guitarra (palheta rosa no meio e duas cravelhas com botões azul e amarelo), cabo = braço da guitarra com trastes;
  * Cavaleiro  : tridente de aço com farpas, cruzeta de ouro com rubi e galhardete carmesim.
"""
from __future__ import annotations

from armas3d_designs import ESTILO, K

DESCE_POLE = 13.0
PE = 10.0   # y do pé do cabo no quadro do desenho
TOPO_MAX = 41.0


def haste(E, y1, mat_miolo=None, aneis=("trama",), passo=2.6, grossura=1.2):
    """Haste do pé (y = 10) até y1: miolo escuro, anéis de trama a cada `passo` e capa de metal no pé."""
    c = [K(0, PE, 0, grossura, y1 - PE, grossura, mat_miolo or E["nucleo"]), K(0, PE - 0.2, 0, grossura + 0.5, 0.9, grossura + 0.5, "metal"), K(0, PE + 0.7, 0, grossura + 0.3, 0.4, grossura + 0.3, E["acento"])]
    y = PE + 2.0
    i = 0
    while y + 0.9 < y1 - 0.5:
        c.append(K(0, y, 0, grossura + 0.4, 0.9, grossura + 0.4, E.get(aneis[i % len(aneis)], aneis[i % len(aneis)])))
        y += passo
        i += 1
    return c


def ponta_central(y0, larguras, alturas, mat, fio, z=0.9):
    """Lâmina central que afina: lista de larguras (x) por trecho de altura."""
    c, y = [], y0
    for w, h in zip(larguras, alturas):
        c += [K(0, y, 0, w, h, z, mat), K(0, y, z / 2 - 0.15, w * 0.45, h, 0.3, fio)]
        y += h
    return c


def lateral(lado, trechos, mat, fio=None, z=0.9):
    """Ponta lateral: trechos (x_centro, y, h, w) em degraus, de baixo para cima, do lado `lado` (+1 ou -1) do eixo."""
    c = []
    for xc, y, h, w in trechos:
        c.append(K(lado * xc, y, 0, w, h, z, mat))
    return c


# ----------------------------------------------------------------------------- KITSUNE
def tridente_kitsune():
    E = ESTILO["kitsune"]
    c = haste(E, 31.0, aneis=("trama", "pano"))
    c += [K(0, 29.8, 0, 1.8, 1.2, 1.8, "metal"), K(0, 31.0, 0, 3.0, 1.1, 1.6, "metal"), K(0, 31.0, 0, 3.4, 0.5, 1.0, E["acento"])]          # colarinho de metal e faixa vermelha
    c += [K(0, 31.0, 0.95, 0.9, 0.9, 0.5, "metal"), K(0, 30.1, 1.0, 0.5, 0.8, 0.5, E["acento"]), K(0, 29.5, 1.0, 0.35, 0.7, 0.35, "metal")]    # sininho (suzu) na frente
    c += [K(0, 32.1, 0, 4.4, 0.9, 1.0, "metal")]                                                                                              # travessa das pontas
    c += ponta_central(33.0, (1.8, 1.5, 1.1, 0.6), (2.6, 2.4, 2.0, 1.0), E["lamina"], E["fio"])                                              # lança do meio (até 41,0)
    for lado in (1, -1):
        c += lateral(lado, ((2.5, 33.0, 2.2, 1.0), (2.9, 35.2, 2.0, 0.95), (2.7, 37.2, 1.8, 0.9)), E["lamina"])
        c += [K(lado * 2.3, 39.0, 0, 0.7, 1.2, 0.8, E["acento"]), K(lado * 2.1, 40.2, 0, 0.45, 0.8, 0.55, "pearl")]                           # ponta de orelha: vermelha com pontinha branca
        c += [K(lado * 3.4, 33.0, 0, 0.8, 0.8, 0.9, "metal")]
    return c


# ----------------------------------------------------------------------------- NOVE CAUDAS
def tridente_caudas():
    E = ESTILO["caudas"]
    c = haste(E, 31.0, aneis=("trama", "metal"))
    c += [K(0, 29.8, 0, 1.8, 1.2, 1.8, "metal"), K(0, 31.0, 0, 3.6, 1.0, 1.6, "metal")]
    for i, x in enumerate((-1.6, -1.2, -0.8, -0.4, 0.0, 0.4, 0.8, 1.2, 1.6)):                                                               # nove tufos no colarinho
        c.append(K(x, 32.0, 0.0, 0.34, 0.7 + (0.6 if i % 2 == 0 else 0.0) , 1.3, "fur"))
    c += [K(0, 32.0, 0, 3.4, 0.4, 1.0, E["acento"])]
    c += [K(0, 32.4, 0, 1.4, 2.4, 0.9, E["lamina"]), K(0, 34.8, 0, 1.5, 2.6, 0.9, "fur"), K(0, 34.8, 0, 1.0, 2.6, 1.05, E["lamina"]), K(0, 37.4, 0, 1.3, 2.2, 0.9, "fur"), K(0, 37.4, 0, 0.8, 2.2, 1.0, E["lamina"]),
          K(0, 39.6, 0, 0.9, 1.4, 0.8, "pearl")]                                                                                             # cauda do meio, mais alta
    for lado in (1, -1):
        c += [K(lado * 2.3, 32.4, 0, 1.1, 2.0, 0.9, E["lamina"]), K(lado * 2.9, 34.4, 0, 1.1, 2.0, 0.9, "fur"), K(lado * 2.9, 34.4, 0, 0.7, 2.0, 1.0, E["lamina"]),
              K(lado * 3.2, 36.4, 0, 1.0, 1.8, 0.9, "fur"), K(lado * 3.0, 38.2, 0, 0.8, 1.4, 0.8, "pearl"), K(lado * 2.7, 39.6, 0, 0.5, 0.9, 0.6, "pearl")]
    return c


# ----------------------------------------------------------------------------- CRISTAL
def tridente_cristal():
    E = ESTILO["cristal"]
    c = haste(E, 30.4, aneis=("trama", "metal"))
    # engaste: garras de metal segurando os cristais, com o núcleo aceso no meio
    c += [K(0, 29.4, 0, 2.0, 1.2, 2.0, "metal"), K(0, 30.4, 0, 3.4, 1.3, 1.9, "metal"), K(0, 30.8, 0, 2.2, 0.8, 2.2, "glow")]
    for lado in (1, -1):
        c += [K(lado * 1.4, 31.7, 0, 0.7, 1.2, 1.5, "metal")]
    # cristal do meio: facetado (corpo largo + ponta afinando), veia de luz no centro
    for y, h, w in ((31.7, 2.4, 2.2), (34.1, 2.4, 2.8), (36.5, 2.1, 2.2), (38.6, 1.4, 1.3), (40.0, 0.9, 0.6)):
        c += [K(0, y, 0, w, h, 1.1, E["lamina"]), K(0, y, 0.45, w * 0.35, h, 0.3, "edge")]
    c += [K(0, 32.2, 0, 0.5, 6.0, 1.25, "glow")]
    # cristais de cada lado: abrem em leque, cada um menor que o do meio
    for lado in (1, -1):
        for xc, y, h, w in ((2.4, 31.7, 2.0, 1.4), (3.0, 33.7, 2.0, 1.5), (3.6, 35.7, 1.8, 1.4), (4.0, 37.5, 1.5, 1.1), (4.2, 39.0, 1.0, 0.6)):
            c += [K(lado * xc, y, 0, w, h, 1.0, E["lamina"]), K(lado * xc, y, 0.4, w * 0.35, h, 0.3, "edge")]
        c += [K(lado * 3.1, 33.2, 0, 0.35, 3.2, 1.1, "glow")]
    return c


# ----------------------------------------------------------------------------- MIKUDAYO
def tridente_mikudayo():
    E = ESTILO["mikudayo"]
    c = haste(E, 31.0, aneis=("trama", "glow"))
    # fones de ouvido: arco escuro por cima e duas conchas acesas (uma de cada lado do cabo)
    c += [K(0, 29.8, 0, 1.8, 1.2, 1.8, "metal"), K(0, 31.0, 0, 5.0, 0.9, 1.5, "dark")]
    for lado in (1, -1):
        c += [K(lado * 2.9, 29.5, 0, 1.4, 2.6, 1.9, "dark"), K(lado * 2.9, 30.0, 0, 0.9, 1.6, 2.15, "glow")]
    c += ponta_central(31.9, (1.8, 1.5, 1.1, 0.6), (2.8, 2.6, 2.2, 1.2), E["lamina"], E["fio"])
    c += [K(0, 32.4, 0, 0.5, 6.4, 1.05, "glow")]
    # maria-chiquinhas: sobem dos lados, curvam para fora e acabam em ponta acesa
    for lado in (1, -1):
        c += lateral(lado, ((2.4, 31.9, 2.4, 1.2), (2.9, 34.3, 2.2, 1.2), (3.4, 36.5, 2.0, 1.1), (3.9, 38.5, 1.6, 0.9)), "hair")
        c += [K(lado * 3.0, 34.0, 0, 1.5, 0.55, 1.2, "stripe"), K(lado * 3.9, 40.1, 0, 0.6, 0.9, 0.7, "glow"), K(lado * 2.4, 33.0, 0, 1.55, 0.6, 1.3, "dark"), K(lado * 2.4, 33.1, 0, 1.4, 0.4, 1.45, "glow")]
    return c


# ----------------------------------------------------------------------------- BOCCHI
def tridente_bocchi():
    E = ESTILO["bocchi"]
    # cabo = braço da guitarra: escala escura com trastes de metal e as laterais de madeira clara
    c = [K(0, PE, 0, 1.2, 21.0, 1.2, "dark"), K(0, PE - 0.2, 0, 1.7, 0.9, 1.7, "metal"), K(0.74, PE + 0.7, 0, 0.3, 0.8, 0.8, "accent"), K(-0.74, PE + 0.7, 0, 0.3, 0.8, 0.8, "gem")]
    for y in (13.0, 14.8, 16.4, 17.9, 19.3, 20.6, 21.8, 22.9, 23.9, 24.8, 25.6, 26.3, 26.9, 27.4, 27.8):
        c.append(K(0, y, 0, 1.42, 0.14, 1.42, "metal"))                                                                                     # trastes cada vez mais juntos
    for x in (-0.3, 0.0, 0.3):
        c.append(K(x, PE + 1.0, 0.64, 0.07, 20.0, 0.07, "metal"))                                                                              # cordas
    c += [K(0, 29.6, 0, 1.8, 1.4, 1.8, "pearl"), K(0, 31.0, 0, 3.6, 0.9, 1.5, "dark"), K(0, 31.0, 0, 3.8, 0.35, 1.7, "metal")]            # pestana (nut)
    # palheta rosa no meio como ponta central (triângulo largo embaixo e fino em cima)
    for y, h, w in ((31.9, 1.6, 3.0), (33.5, 1.6, 2.6), (35.1, 1.6, 2.1), (36.7, 1.5, 1.6), (38.2, 1.4, 1.1), (39.6, 1.0, 0.6)):
        c += [K(0, y, 0, w, h, 1.0, "verniz"), K(0, y, 0.4, w * 0.4, h, 0.3, "edge")]
    c += [K(0, 33.3, 0.52, 0.7, 0.7, 0.14, "gem")]
    # cravelhas: duas hastes finas com botões azul (esquerda) e amarelo (direita)
    for lado, botao in ((1, "accent"), (-1, "gem")):
        c += [K(lado * 2.6, 31.9, 0, 0.7, 6.2, 0.7, "dark"), K(lado * 2.6, 38.1, 0, 1.4, 1.2, 1.1, botao), K(lado * 2.6, 39.3, 0, 0.8, 0.7, 0.8, "pearl"), K(lado * 1.7, 32.6, 0, 1.2, 0.5, 0.6, "metal")]
    return c


# ----------------------------------------------------------------------------- CAVALEIRO
def tridente_cavaleiro():
    E = ESTILO["cavaleiro"]
    c = haste(E, 30.0, aneis=("trama", "metal"))
    # cruzeta de ouro com rubi e galhardete
    c += [K(0, 29.6, 0, 1.8, 1.0, 1.8, "metal"), K(0, 30.6, 0, 6.6, 0.9, 1.4, "metal"), K(0, 31.5, 0, 2.4, 0.9, 1.6, "metal"), K(0, 30.8, 0.72, 0.9, 0.5, 0.2, E["acento"])]
    for lado in (1, -1):
        c += [K(lado * 3.3, 29.8, 0, 0.9, 1.0, 1.4, "metal")]
    c += [K(0.5, 26.0, 0.5, 0.3, 3.4, 1.9, "cloth2"), K(0.5, 24.4, 0.6, 0.3, 1.8, 1.4, "cloth2"), K(0.5, 23.2, 0.7, 0.3, 1.2, 0.8, "cloth2")]    # galhardete carmesim
    c += ponta_central(32.4, (2.0, 1.7, 1.2, 0.6), (2.6, 2.6, 2.4, 1.4), E["lamina"], E["fio"])
    for lado in (1, -1):
        c += lateral(lado, ((2.5, 31.5, 2.4, 1.1), (2.6, 33.9, 2.4, 1.0), (2.6, 36.3, 2.0, 0.9), (2.6, 38.3, 1.3, 0.6)), E["lamina"])
        c += [K(lado * 1.9, 36.5, 0, 1.0, 0.7, 0.8, E["lamina"]), K(lado * 1.7, 35.7, 0, 0.7, 0.8, 0.7, E["fio"]),                          # farpa para dentro
              K(lado * 3.2, 33.6, 0, 0.7, 1.0, 0.8, E["lamina"]), K(lado * 3.4, 32.7, 0, 0.5, 0.9, 0.6, E["fio"])]                            # farpa para fora
    return c


TRIDENTES = {
    "kitsune": tridente_kitsune, "caudas": tridente_caudas, "cristal": tridente_cristal,
    "mikudayo": tridente_mikudayo, "bocchi": tridente_bocchi, "cavaleiro": tridente_cavaleiro,
}
