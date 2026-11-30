"""As LANÇAS de cada tema, com cabeça própria (antes as seis tinham a mesma lâmina de yari só com cor e borla diferentes).

Mesmo quadro dos tridentes (armas3d_tridentes.py): haste vertical em x = z = 0, cabeça chata no plano x-y, pé do cabo em y = 10, ponta antes de y = 38
(o jogo vai descer tudo 13: a ponta fica em y ~ 25, mais curta que o tridente). Só cubos sem giro. A lança do jogo faz o golpe/arremesso pelo próprio item
(kinetic_weapon); aqui só muda o desenho.

  * Kitsune    : yari com duas orelhas de raposa na base, fita de talismã vermelha e sininho;
  * Nove Caudas: lâmina de ouro entre quatro tufos de cauda (pelo branco) e pérola na ponta;
  * Cristal    : um cristal comprido facetado preso por garras, com a veia de luz;
  * MikuDayo   : lâmina turquesa com fones de ouvido no colarinho e duas mechas de cabelo que descem pelo cabo;
  * Bocchi     : uma palheta rosa gigante com furo no meio, com a corda de guitarra enrolada no cabo;
  * Cavaleiro  : pique de aço com disco de proteção dourado (rodela) e galhardete carmesim.
"""
from __future__ import annotations

from armas3d_designs import ESTILO, K
from armas3d_tridentes import PE, haste, ponta_central


def lanca_kitsune():
    E = ESTILO["kitsune"]
    c = haste(E, 30.0, aneis=("trama", "pano"))
    c += [K(0, 29.4, 0, 1.8, 1.0, 1.8, "metal"), K(0, 30.4, 0, 2.6, 0.8, 1.6, "metal"), K(0, 30.4, 0, 3.0, 0.4, 1.0, E["acento"])]
    c += [K(0, 30.4, 0.95, 0.9, 0.8, 0.5, "metal"), K(0, 29.6, 1.0, 0.5, 0.8, 0.5, E["acento"])]                                          # sininho
    c += ponta_central(31.2, (1.8, 2.4, 2.2, 1.6, 1.0, 0.5), (1.2, 2.0, 2.0, 1.6, 1.1, 0.8), E["lamina"], E["fio"])                          # lâmina de folha (até 41,0 - 3)
    for lado in (1, -1):                                                                                                                    # orelhas de raposa
        c += [K(lado * 1.5, 31.2, 0, 1.2, 1.8, 0.8, E["lamina"]), K(lado * 1.7, 33.0, 0, 0.9, 1.3, 0.7, E["lamina"]), K(lado * 1.7, 34.3, 0, 0.5, 0.9, 0.5, E["acento"])]
    c += [K(0.9, 23.5, 0.2, 0.25, 5.4, 1.0, "pearl"), K(0.9, 22.4, 0.3, 0.25, 1.2, 0.7, E["acento"]), K(0.9, 28.8, 0.2, 0.35, 0.8, 1.2, E["acento"])]  # talismã (ofuda) amarrado no cabo
    return c


def lanca_caudas():
    E = ESTILO["caudas"]
    c = haste(E, 30.0, aneis=("trama", "metal"))
    c += [K(0, 29.4, 0, 1.8, 1.0, 1.8, "metal"), K(0, 30.4, 0, 3.0, 0.9, 1.6, "metal"), K(0, 30.4, 0, 3.4, 0.4, 1.0, E["acento"])]
    c += ponta_central(31.3, (1.5, 1.8, 1.6, 1.1, 0.6), (2.2, 2.4, 1.9, 1.5, 1.0), E["lamina"], E["fio"])
    c += [K(0, 40.3, 0, 0.8, 0.9, 0.7, "pearl")]
    for lado in (1, -1):                                                                                                                    # dois tufos de cauda de cada lado, subindo em leque
        c += [K(lado * 1.6, 31.3, 0, 1.2, 2.2, 0.9, "fur"), K(lado * 1.6, 31.3, 0, 0.7, 2.2, 1.0, E["lamina"]), K(lado * 2.1, 33.4, 0, 1.0, 1.9, 0.9, "fur"),
              K(lado * 2.4, 35.2, 0, 0.8, 1.4, 0.8, "fur"), K(lado * 2.5, 36.5, 0, 0.5, 1.0, 0.6, "pearl")]
    return c


def lanca_cristal():
    E = ESTILO["cristal"]
    c = haste(E, 30.0, aneis=("trama", "metal"))
    c += [K(0, 29.2, 0, 2.0, 1.0, 2.0, "metal"), K(0, 30.2, 0, 3.0, 1.2, 1.8, "metal"), K(0, 30.6, 0, 1.8, 0.7, 2.0, "glow")]
    for lado in (1, -1):
        c += [K(lado * 1.3, 31.4, 0, 0.7, 1.4, 1.4, "metal")]                                                                              # garras
    for y, h, w in ((31.4, 1.9, 2.0), (33.3, 2.3, 2.4), (35.6, 2.1, 2.0), (37.7, 1.5, 1.4), (39.2, 0.9, 0.8), (40.1, 0.7, 0.4)):
        c += [K(0, y, 0, w, h, 1.1, E["lamina"]), K(0, y, 0.45, w * 0.35, h, 0.3, "edge")]
    c += [K(0, 31.9, 0, 0.5, 7.2, 1.25, "glow")]
    return c


def lanca_mikudayo():
    E = ESTILO["mikudayo"]
    c = haste(E, 30.0, aneis=("trama", "glow"))
    c += [K(0, 29.4, 0, 1.8, 1.0, 1.8, "metal"), K(0, 30.4, 0, 4.6, 0.8, 1.5, "dark")]
    for lado in (1, -1):                                                                                                                    # fones de ouvido
        c += [K(lado * 2.6, 29.2, 0, 1.3, 2.4, 1.8, "dark"), K(lado * 2.6, 29.7, 0, 0.8, 1.5, 2.05, "glow")]
    c += ponta_central(31.2, (2.0, 2.2, 1.8, 1.2, 0.6), (2.4, 2.6, 2.2, 1.6, 1.1), E["lamina"], E["fio"])
    c += [K(0, 31.8, 0, 0.5, 6.4, 1.05, "glow")]
    for lado in (1, -1):                                                                                                                    # duas mechas de cabelo descendo pelo cabo
        c += [K(lado * 1.3, 24.0, 0, 0.9, 5.2, 0.9, "hair"), K(lado * 1.4, 18.6, 0, 0.8, 5.4, 0.8, "hair"), K(lado * 1.5, 16.6, 0, 0.6, 2.0, 0.6, "stripe"), K(lado * 1.3, 28.6, 0, 1.3, 0.7, 1.2, "dark")]
    return c


def lanca_bocchi():
    E = ESTILO["bocchi"]
    c = [K(0, PE, 0, 1.2, 20.0, 1.2, "dark"), K(0, PE - 0.2, 0, 1.7, 0.9, 1.7, "metal"), K(0.74, PE + 0.7, 0, 0.3, 0.8, 0.8, "accent"), K(-0.74, PE + 0.7, 0, 0.3, 0.8, 0.8, "gem")]
    for y in (13.0, 15.0, 17.0, 19.0, 21.0, 23.0, 25.0, 27.0):                                                                              # cabo enrolado com a corda de guitarra
        c.append(K(0, y, 0, 1.45, 0.45, 1.45, "pearl"))
    c += [K(0, 29.2, 0, 1.8, 1.2, 1.8, "metal"), K(0, 30.4, 0, 3.0, 0.8, 1.5, "dark"), K(0, 30.4, 0, 3.2, 0.3, 1.7, "metal")]
    for y, h, w in ((31.2, 1.5, 2.4), (32.7, 1.7, 3.4), (34.4, 1.7, 3.6), (36.1, 1.6, 3.2), (37.7, 1.4, 2.4), (39.1, 1.1, 1.4), (40.2, 0.8, 0.6)):   # palheta gigante
        c += [K(0, y, 0, w, h, 1.0, "verniz"), K(0, y, 0.4, w * 0.45, h, 0.3, "edge")]
    c += [K(0, 34.4, 0.52, 1.0, 1.0, 0.14, "dark"), K(0, 34.6, 0.55, 0.6, 0.6, 0.1, "gem")]                                                  # furo da palheta e brilho azul
    return c


def lanca_cavaleiro():
    E = ESTILO["cavaleiro"]
    c = haste(E, 30.0, aneis=("trama", "metal"))
    c += [K(0, 29.4, 0, 1.8, 1.0, 1.8, "metal"), K(0, 30.4, 0, 4.4, 0.7, 1.6, "metal"), K(0, 31.1, 0, 5.2, 0.9, 1.4, "metal"), K(0, 30.8, 0.72, 1.0, 0.7, 0.2, E["acento"])]   # rodela de proteção
    c += ponta_central(32.0, (2.2, 2.4, 2.0, 1.4, 0.7), (1.8, 2.4, 2.2, 1.6, 1.0), E["lamina"], E["fio"])
    c += [K(0.5, 24.6, 0.5, 0.3, 4.6, 1.9, "cloth2"), K(0.5, 23.0, 0.6, 0.3, 1.8, 1.4, "cloth2"), K(0.5, 21.8, 0.7, 0.3, 1.3, 0.8, "cloth2"), K(0.5, 28.7, 0.4, 0.5, 0.7, 1.4, "metal")]  # galhardete
    return c


LANCAS = {"kitsune": lanca_kitsune, "caudas": lanca_caudas, "cristal": lanca_cristal, "mikudayo": lanca_mikudayo, "bocchi": lanca_bocchi, "cavaleiro": lanca_cavaleiro}
