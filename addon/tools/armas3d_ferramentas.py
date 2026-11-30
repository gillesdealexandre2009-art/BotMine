"""Ferramentas 3D com silhueta PRÓPRIA por tema: machado, picareta, pá e enxada dos temas Kitsune, Nove Caudas, Cristal, MikuDayo, Bocchi e Cavaleiro.

Antes todas tinham a mesma cabeça (meia-lua, bico duplo, folha, foice) só trocando cor e enfeite; agora cada tema conta a sua história no formato:
  * Kitsune   : orelha e queixo de raposa, torii que vira picareta, pá com o rosto da raposa, foice de rabo felpudo;
  * Nove Caudas: leque de caudas, caudas que se enrolam, pena de cauda, cauda em espiral;
  * Cristal   : aglomerado de cristais, duas ametistas em V, um diamante inteiro, foice de estilhaços;
  * MikuDayo  : colcheia (nota musical), maria-chiquinhas, caixa de som, onda sonora;
  * Bocchi    : púas de guitarra, a caixa de papelão onde ela se esconde, o cabo da guitarra (o machado-guitarra e a espada da Miku NÃO mudam);
  * Cavaleiro : machado barbudo, martelo de guerra, escudo, alabarda de gancho.

Mesmo sistema de coordenadas das outras armas (cabo a partir de y = 10, ponta em +y; espessura em x, largura em z, gume em +z). NADA aqui depende do
sinal de giro de cubos (para a prévia e o jogo concordarem): as curvas são feitas em degraus; os poucos cubos girados são cristais soltos.
"""
from __future__ import annotations

from armas3d_designs import ESTILO, K, cabo, orn_pomo


def fa(y, h, z0, z1, mat, w=1.0, x=0.0):
    """Fatia: de y a y+h, de z0 a z1, espessura w (centrada em x)."""
    return K(x, y, (z0 + z1) / 2, w, h, z1 - z0, mat)


def lamina_em_degraus(E, linhas, w=1.0, w_fio=0.55, fio_largura=0.45):
    """Cada linha (y, h, z0, z1) vira a fatia da lâmina mais o fio (gume) na borda de +z."""
    c = []
    for y, h, z0, z1 in linhas:
        c += [fa(y, h, z0, z1, E["lamina"], w), fa(y, h, z1 - fio_largura, z1, E["fio"], w_fio)]
    return c


def colarinho(y, z0=-1.0, z1=1.0, w=1.6):
    return [K(0, y, 0, w, 0.6, 2.0, "metal")]


# ============================================================================= KITSUNE
def machado_kitsune():
    """Cabeça de perfil de raposa: orelha alta e pontuda na frente, queixo em gancho embaixo, orelha menor atrás e placa vermelha na face."""
    E = ESTILO["kitsune"]
    c = cabo(E, 10.5, 24.5, aneis=5) + orn_pomo("kitsune", E, 0.0, 9.6)
    c += [K(0, 19.2, 0, 1.5, 0.6, 1.9, "metal"), K(0, 24.4, 0, 1.5, 0.6, 1.9, "metal")]
    c += lamina_em_degraus(E, [(20.0, 1.0, 0.5, 3.4), (21.0, 1.0, 0.5, 4.8), (22.0, 1.0, 0.5, 5.6), (23.0, 1.0, 0.5, 5.6), (24.0, 1.0, 0.5, 4.9)], w=1.1)
    c += lamina_em_degraus(E, [(25.0, 1.1, 1.6, 4.2), (26.1, 1.1, 2.1, 3.9), (27.2, 1.0, 2.5, 3.5), (28.2, 0.9, 2.85, 3.2)], w=0.9, w_fio=0.5, fio_largura=0.35)  # orelha da frente
    c += [fa(18.7, 1.3, 3.0, 4.6, E["lamina"], 1.0), fa(17.9, 0.8, 3.9, 4.6, E["fio"], 0.6)]                # queixo em gancho
    c += [fa(20.0, 3.8, -1.5, 0.5, "metal", 1.3), fa(23.8, 1.4, -1.1, 0.5, "metal", 1.0), fa(25.2, 1.2, -0.8, 0.3, "metal", 0.85), fa(21.4, 2.0, -1.55, -0.95, E["acento"], 1.45)]  # dorso e orelha de trás
    c += [K(0.64, 21.7, 2.5, 0.2, 1.9, 1.9, E["acento"]), K(-0.64, 21.7, 2.5, 0.2, 1.9, 1.9, E["acento"]), K(0.72, 22.1, 2.5, 0.12, 0.9, 0.9, "pearl"), K(-0.72, 22.1, 2.5, 0.12, 0.9, 0.9, "pearl")]  # selo vermelho com olho
    c += [K(0, 17.9, -0.7, 0.8, 0.8, 0.8, "metal"), K(0, 17.5, -0.7, 0.5, 0.5, 0.5, E["acento"])]             # sininho (suzu)
    return c


def picareta_kitsune():
    """Um torii inteiro na ponta do cabo: o telhado de pontas erguidas (kasagi) é a cabeça e os dois pilares vermelhos descem como as pontas da picareta."""
    E = ESTILO["kitsune"]
    c = cabo(E, 10.5, 24.0, aneis=5) + orn_pomo("kitsune", E, 0.0, 9.6)
    c += [K(0, 23.4, 0, 1.7, 0.7, 2.2, "metal")]
    # kasagi: viga de cima com as pontas subindo (degraus simétricos)
    c.append(fa(24.0, 1.0, -3.2, 3.2, "dark", 1.4))
    for z0, z1, y, h in ((3.2, 5.2, 24.3, 1.0), (5.2, 6.9, 24.9, 1.0), (6.9, 7.9, 25.7, 0.9)):
        for lado in (1, -1):
            a, b = sorted((lado * z0, lado * z1))
            c += [fa(y, h, a, b, "dark", 1.4), fa(y + h - 0.35, 0.35, a, b, "metal", 1.5)]
    c.append(fa(24.65, 0.35, -3.2, 3.2, "metal", 1.5))
    # shimaki (segunda viga) e nuki (travessa)
    c += [fa(22.7, 0.9, -6.2, 6.2, E["acento"], 1.2), fa(20.9, 0.7, -5.4, 5.4, "metal", 1.0)]
    # os dois pilares = pontas da picareta (descem em ponta)
    for lado in (1, -1):
        zc = lado * 4.6
        c += [K(0, 19.4, zc, 1.1, 3.3, 1.2, E["acento"]), K(0, 18.3, zc, 0.9, 1.1, 0.9, E["lamina"]), K(0, 17.6, zc, 0.6, 0.8, 0.6, E["fio"]), K(0, 22.2, zc, 1.3, 0.5, 1.5, "metal")]
    c += [K(0, 19.6, 0, 0.5, 3.0, 0.7, "pearl"), K(0, 19.0, 0, 0.5, 0.6, 0.9, E["acento"])]                 # ofuda (talismã) pendurado no centro
    return c


def pa_kitsune():
    """Lâmina redonda com o ROSTO da raposa: duas orelhas no topo, bochechas vermelhas, olhos e focinho."""
    E = ESTILO["kitsune"]
    c = cabo(E, 10.5, 23.0, aneis=4) + orn_pomo("kitsune", E, 0.0, 9.6) + [K(0, 22.0, 0, 1.5, 0.6, 1.9, "metal")]
    linhas = [(22.5, 1.2, 3.0), (23.7, 1.3, 5.0), (25.0, 1.4, 6.0), (26.4, 1.4, 6.4), (27.8, 1.4, 6.0), (29.2, 1.3, 5.0), (30.5, 1.0, 3.4)]
    for y, h, w in linhas:
        c += [K(0, y, 0, 1.0, h, w, E["lamina"]), K(0, y, 0, 0.55, h, w + 0.3, E["fio"])]
    for lado in (1, -1):
        zc = lado * 2.3
        c += [K(0, 31.4, zc, 0.9, 1.3, 1.5, E["lamina"]), K(0, 32.6, zc, 0.7, 1.2, 0.9, E["lamina"]), K(0, 33.6, zc, 0.5, 0.8, 0.45, E["fio"]), K(0.45, 31.6, zc, 0.15, 1.5, 0.7, E["acento"]), K(-0.45, 31.6, zc, 0.15, 1.5, 0.7, E["acento"])]
        c += [K(0.56, 25.2, lado * 3.9, 0.15, 1.6, 1.5, E["acento"]), K(-0.56, 25.2, lado * 3.9, 0.15, 1.6, 1.5, E["acento"])]   # bochechas
        c += [K(0.56, 27.5, lado * 1.9, 0.15, 0.6, 1.0, "dark"), K(-0.56, 27.5, lado * 1.9, 0.15, 0.6, 1.0, "dark")]            # olhos
    c += [K(0.56, 25.9, 0, 0.15, 0.7, 0.7, "dark"), K(-0.56, 25.9, 0, 0.15, 0.7, 0.7, "dark"), K(0, 23.1, 0, 1.15, 0.5, 3.4, E["acento"])]
    return c


def enxada_kitsune():
    """Foice-rabo: um rabo de raposa felpudo atrás da lâmina curva (a lâmina ancora a ponta de pérola do rabo)."""
    E = ESTILO["kitsune"]
    c = cabo(E, 10.5, 24.0, aneis=5) + orn_pomo("kitsune", E, 0.0, 9.6)
    c += [K(0, 22.4, 0, 1.6, 1.8, 1.9, "metal"), K(0, 23.2, 0, 1.3, 1.1, 2.3, E["acento"])]
    c += lamina_em_degraus(E, [(23.6, 1.3, 0.8, 4.2), (22.5, 1.2, 3.4, 5.5), (21.4, 1.2, 4.3, 6.0), (20.3, 1.1, 5.0, 6.2), (19.5, 0.8, 5.5, 6.2)], w=1.0, w_fio=0.5, fio_largura=0.4)
    # rabo atrás: três blocos de pelo que afinam e a ponta branca
    c += [fa(23.4, 1.8, -2.4, 0.6, "fur", 1.5), fa(24.6, 1.6, -3.6, -1.0, "fur", 1.3), fa(25.6, 1.3, -4.6, -2.4, "fur", 1.1), fa(26.4, 0.9, -5.2, -3.6, "pearl", 0.9)]
    c += [K(0, 21.6, -1.4, 1.0, 1.6, 1.2, E["acento"])]
    return c


# ============================================================================= NOVE CAUDAS
def machado_caudas():
    """Leque de caudas: cinco lâminas verticais que se abrem como as caudas da Kitsune, com pontas de pelo branco."""
    E = ESTILO["caudas"]
    c = cabo(E, 10.5, 24.0, aneis=5) + orn_pomo("caudas", E, 0.0, 9.6)
    c += [K(0, 19.4, 0, 1.5, 0.6, 1.9, "metal"), K(0, 23.8, 0, 1.5, 0.6, 1.9, "metal")]
    c += [fa(20.0, 1.2, -0.4, 7.4, "metal", 1.2), fa(20.0, 1.2, -0.4, 7.4, E["acento"], 0.7, 0.0)]          # base do leque
    alturas = [(1.1, 4.4), (2.3, 6.2), (3.5, 7.4), (4.7, 6.4), (5.9, 4.6)]
    for z, alto in alturas:
        base_y = 21.2
        c += [K(0, base_y, z, 0.95, alto - 1.0, 1.0, E["lamina"]), K(0, base_y, z + 0.4, 0.5, alto - 1.0, 0.3, E["fio"]),
              K(0, base_y + alto - 1.0, z, 1.15, 1.0, 1.1, "fur"), K(0, base_y + alto, z, 0.8, 0.7, 0.8, "pearl")]
    c += [K(0.62, 21.0, 3.4, 0.2, 1.4, 1.4, E["acento"]), K(-0.62, 21.0, 3.4, 0.2, 1.4, 1.4, E["acento"])]
    return c


def picareta_caudas():
    """Duas caudas que saem do centro e se enrolam para baixo, com pelo por cima e uma pérola na ponta de cada uma."""
    E = ESTILO["caudas"]
    c = cabo(E, 10.5, 24.0, aneis=5) + orn_pomo("caudas", E, 0.0, 9.6)
    c += [K(0, 22.4, 0, 1.9, 2.2, 2.4, "metal"), K(0, 23.0, 0, 1.4, 1.2, 2.8, E["acento"]), K(0.98, 23.0, 0, 0.12, 1.0, 1.0, "gem"), K(-0.98, 23.0, 0, 0.12, 1.0, 1.0, "gem")]
    for lado in (1, -1):
        for (z0, z1, y, h, w) in ((1.3, 3.5, 22.9, 2.1, 1.1), (3.5, 5.5, 22.2, 2.1, 1.0), (5.5, 7.1, 21.2, 1.9, 0.9), (7.1, 8.1, 20.1, 1.7, 0.75)):
            a, b = sorted((lado * z0, lado * z1))
            c += [fa(y, h, a, b, E["lamina"], w), fa(y + h, 0.55, a, b, "fur", w + 0.45), fa(y - 0.2, 0.3, a, b, E["fio"], 0.5)]
        zt = lado * 8.1
        c += [K(0, 19.2, zt, 0.8, 1.0, 0.8, "pearl"), K(0, 18.7, zt, 0.5, 0.6, 0.5, "pearl")]
    return c


def pa_caudas():
    """Pena de cauda: lâmina em gota feita de camadas de pelo, bordas de ouro e uma joia vermelha no meio."""
    E = ESTILO["caudas"]
    c = cabo(E, 10.5, 23.0, aneis=4) + orn_pomo("caudas", E, 0.0, 9.6) + [K(0, 22.0, 0, 1.5, 0.6, 1.9, "metal")]
    for y, h, w in ((22.5, 1.4, 2.6), (23.9, 1.6, 4.6), (25.5, 1.8, 5.8), (27.3, 1.8, 6.0), (29.1, 1.6, 5.2), (30.7, 1.3, 3.8), (32.0, 1.0, 2.2), (33.0, 0.8, 0.9)):
        c += [K(0, y, 0, 0.9, h, w, "fur"), K(0, y, 0, 1.1, h, w * 0.55, E["lamina"])]
        c += [K(0, y, w / 2 - 0.2, 1.0, h, 0.4, E["fio"]), K(0, y, -w / 2 + 0.2, 1.0, h, 0.4, E["fio"])]
    c += [K(0.56, 26.4, 0, 0.18, 2.2, 1.6, "gem"), K(-0.56, 26.4, 0, 0.18, 2.2, 1.6, "gem"), K(0, 23.2, 0, 1.2, 0.5, 3.0, E["acento"])]
    return c


def enxada_caudas():
    """Cauda em espiral: a foice é uma cauda de pelo que se enrola, com o miolo dourado e a ponta de pérola."""
    E = ESTILO["caudas"]
    c = cabo(E, 10.5, 24.0, aneis=5) + orn_pomo("caudas", E, 0.0, 9.6)
    c += [K(0, 22.4, 0, 1.6, 1.8, 1.9, "metal"), K(0, 23.2, 0, 1.3, 1.1, 2.3, E["acento"])]
    for y, h, z0, z1, w in ((23.5, 1.5, 0.8, 4.0, 1.5), (22.3, 1.4, 3.4, 6.0, 1.5), (21.1, 1.4, 5.0, 7.0, 1.4), (20.1, 1.2, 5.8, 7.2, 1.2), (19.4, 0.8, 5.4, 6.6, 1.0)):
        c += [fa(y, h, z0, z1, "fur", w), fa(y + 0.25, h - 0.5, z0 + 0.2, z1 - 0.2, E["lamina"], w + 0.2), fa(y, h, z1 - 0.35, z1, E["fio"], 0.7)]
    c += [K(0, 19.0, 5.2, 0.8, 0.8, 0.8, "pearl"), K(0, 24.8, 1.0, 1.0, 1.0, 1.0, "pearl"), K(0, 25.6, 0.4, 0.7, 0.8, 0.8, "fur")]
    return c


# ============================================================================= CRISTAL
def _cristal(x, y, z, w, h, d, rot=None, mat="gem"):
    """Um cristal: corpo + ponta menor por cima (e um brilho), opcionalmente inclinado em torno do pé."""
    pivo = (x, y, z) if rot else None
    corpo = K(x, y, z, w, h, d, mat, rot=rot, pivo=pivo)
    ponta = K(x, y + h, z, w * 0.62, h * 0.38, d * 0.62, "edge", rot=rot, pivo=pivo)
    return [corpo, ponta]


def machado_cristal():
    """Aglomerado de cristais: um bloco facetado como lâmina, com estilhaços nascendo do dorso e um cristal solto flutuando na frente."""
    E = ESTILO["cristal"]
    c = cabo(E, 10.5, 24.0, aneis=4) + orn_pomo("cristal", E, 0.0, 9.6)
    c += [K(0, 19.4, 0, 1.5, 0.6, 1.9, "metal")]
    c += lamina_em_degraus(E, [(20.0, 1.2, 0.5, 3.0), (21.2, 1.4, 0.5, 5.2), (22.6, 1.6, 0.5, 6.4), (24.2, 1.4, 0.5, 5.4), (25.4, 1.2, 0.5, 3.6)], w=1.15)
    c += [K(0, 20.4, 1.3, 1.25, 5.8, 0.7, "glow")]                                                   # veia de luz no meio da lâmina
    c += [K(0, 26.6, 0.3, 0.9, 1.0, 2.0, E["lamina"]), K(0, 27.6, 0.6, 0.6, 0.8, 1.2, "edge")]
    c += _cristal(0, 22.0, -1.1, 0.9, 3.4, 1.0, rot=(-28, 0, 0)) + _cristal(0, 24.0, -1.0, 0.8, 2.6, 0.9, rot=(-52, 0, 0)) + _cristal(0.1, 21.0, -0.8, 0.8, 2.2, 0.8, rot=(-5, 0, 12))
    c += _cristal(0, 22.6, 5.9, 0.9, 1.8, 1.0, rot=(62, 0, 0)) + _cristal(0, 24.0, 5.2, 0.7, 1.4, 0.8, rot=(35, 0, 0))   # cristais nascendo do gume
    c += [K(0, 19.0, 1.4, 0.9, 1.0, 1.4, "metal"), K(0, 19.0, -1.4, 0.9, 1.0, 1.4, "metal")]
    return c


def picareta_cristal():
    """Duas ametistas grandes em V (como braços de uma picareta), presas por um engaste de metal com o núcleo aceso."""
    E = ESTILO["cristal"]
    c = cabo(E, 10.5, 24.0, aneis=4) + orn_pomo("cristal", E, 0.0, 9.6)
    c += [K(0, 22.2, 0, 2.0, 2.6, 2.6, "metal"), K(0, 22.8, 0, 2.2, 1.4, 1.6, "glow"), K(0, 24.6, 0, 1.1, 0.9, 1.6, "metal")]
    for lado in (1, -1):
        for (z0, z1, y, h, w) in ((1.3, 3.8, 23.0, 1.9, 1.3), (3.8, 6.0, 22.4, 1.8, 1.15), (6.0, 7.8, 21.5, 1.7, 0.95), (7.8, 9.0, 20.5, 1.5, 0.7)):
            a, b = sorted((lado * z0, lado * z1))
            c += [fa(y, h, a, b, E["lamina"], w), fa(y + h * 0.35, h * 0.3, a, b, "glow", w + 0.15), fa(y - 0.2, 0.3, a, b, E["fio"], 0.5)]
        c += [K(0, 19.6, lado * 9.0, 0.5, 0.9, 0.5, "edge")]
    c += _cristal(0, 17.6, 0, 0.9, 2.6, 0.9)                                                          # estilhaço pendurado embaixo
    return c


def pa_cristal():
    """Um diamante inteiro como lâmina, com a veia de luz e quatro estilhaços flutuando em volta."""
    E = ESTILO["cristal"]
    c = cabo(E, 10.5, 23.0, aneis=4) + orn_pomo("cristal", E, 0.0, 9.6) + [K(0, 22.0, 0, 1.5, 0.6, 1.9, "metal")]
    for y, h, w in ((22.5, 1.6, 2.0), (24.1, 1.6, 3.8), (25.7, 1.6, 5.2), (27.3, 1.6, 5.6), (28.9, 1.6, 4.4), (30.5, 1.4, 2.8), (31.9, 1.0, 1.2)):
        c += [K(0, y, 0, 1.0, h, w, E["lamina"]), K(0, y, w / 2 - 0.2, 0.6, h, 0.4, E["fio"]), K(0, y, -w / 2 + 0.2, 0.6, h, 0.4, E["fio"])]
    c += [K(0, 23.4, 0, 1.25, 8.4, 0.9, "glow"), K(0, 26.0, 0, 1.25, 3.0, 2.2, "edge")]
    for z, y, s in ((2.5, 24.6, 1.3), (-2.5, 27.4, 1.2), (2.2, 28.4, 1.0), (-2.0, 23.6, 1.0)):   # estilhaços nascendo da lâmina (encostados nela)
        c += _cristal(0, y, z, 0.9, s, 0.9, rot=(0, 0, 10 if z > 0 else -10))
    c += [K(0, 23.2, 0, 1.2, 0.5, 3.0, E["acento"])]
    return c


def enxada_cristal():
    """Foice de estilhaços: cristais que vão diminuindo ao longo da curva, com a luz correndo por dentro."""
    E = ESTILO["cristal"]
    c = cabo(E, 10.5, 24.0, aneis=4) + orn_pomo("cristal", E, 0.0, 9.6)
    c += [K(0, 22.4, 0, 1.6, 1.8, 1.9, "metal"), K(0, 23.2, 0, 1.3, 1.1, 2.3, E["acento"])]
    for y, h, z0, z1, w in ((23.5, 1.7, 0.8, 4.2, 1.2), (22.3, 1.5, 3.6, 5.8, 1.1), (21.0, 1.5, 4.8, 6.6, 1.0), (19.8, 1.3, 5.4, 6.9, 0.85), (18.8, 1.0, 5.8, 6.8, 0.6)):
        c += [fa(y, h, z0, z1, E["lamina"], w), fa(y + h * 0.3, h * 0.35, z0, z1, "glow", w + 0.12), fa(y, h, z1 - 0.3, z1, E["fio"], 0.5)]
    c += _cristal(0, 24.9, 0.9, 0.9, 1.8, 1.0, rot=(0, 0, 0)) + _cristal(0, 24.9, 3.0, 0.7, 1.2, 0.8, rot=(14, 0, 0))
    return c


# ============================================================================= MIKUDAYO
def machado_mikudayo():
    """Colcheia: a cabeça da nota (bola grande acesa) é o pomo e a bandeirinha da nota, curvada para baixo, é a lâmina."""
    E = ESTILO["mikudayo"]
    c = cabo(E, 11.5, 25.0, aneis=5)
    for y, h, w, mat in ((9.4, 0.8, 1.7, "dark"), (10.2, 0.9, 2.5, "dark"), (11.1, 0.7, 2.1, "dark")):
        c.append(K(0, y - 0.3, 0.2, w, h, w + 0.5, mat))                                              # cabeça da nota (oval)
    c += [K(0.62, 9.9, 0.2, 0.18, 0.9, 1.5, "glow"), K(-0.62, 9.9, 0.2, 0.18, 0.9, 1.5, "glow"), K(0, 11.6, 0, 1.5, 0.5, 1.9, "metal")]
    c += [K(0, 25.0, 0, 1.4, 0.6, 1.8, "metal")]
    # bandeirinha: sai do topo para a frente e desce em curva
    c += lamina_em_degraus(E, [(24.0, 1.4, 0.5, 4.6), (22.8, 1.3, 0.5, 6.0), (21.7, 1.2, 2.4, 6.6), (20.7, 1.1, 4.0, 6.7), (19.8, 1.0, 5.0, 6.5), (19.0, 0.8, 5.5, 6.2)], w=1.0, w_fio=0.55)
    c += [fa(25.2, 1.0, 0.5, 3.4, E["lamina"], 0.9), fa(25.2, 1.0, 3.0, 3.4, E["fio"], 0.5)]
    c += [K(0.62, 22.4, 3.4, 0.14, 1.0, 1.6, "stripe"), K(-0.62, 22.4, 3.4, 0.14, 1.0, 1.6, "stripe"), K(0.62, 22.9, 5.2, 0.14, 0.6, 0.9, "glow"), K(-0.62, 22.9, 5.2, 0.14, 0.6, 0.9, "glow")]
    for dz, ang in ((-0.6, 8), (0.6, -8)):
        c.append(K(0.8, 18.8, dz - 0.3, 0.5, 2.4, 0.7, "hair", rot=(ang, 0, 6), pivo=(0.4, 21.2, dz)))   # chiquinha pendurada no colarinho
    return c


def picareta_mikudayo():
    """Maria-chiquinhas: duas mechas de cabelo azul-turquesa descem em curva como pontas, com um elástico aceso em cada lado do centro."""
    E = ESTILO["mikudayo"]
    c = cabo(E, 10.5, 24.0, aneis=5) + orn_pomo("mikudayo", E, 0.0, 9.6)
    c += [K(0, 22.6, 0, 1.8, 2.2, 2.4, "dark"), K(0, 23.2, 0, 2.0, 1.0, 1.7, "glow"), K(0, 24.4, 0, 1.2, 0.8, 1.6, "metal")]
    for lado in (1, -1):
        for (z0, z1, y, h, w, mat) in ((1.2, 3.6, 23.0, 2.0, 1.4, "hair"), (3.6, 5.8, 22.6, 2.0, 1.3, "hair"), (5.8, 7.4, 21.6, 1.9, 1.1, "hair"), (7.4, 8.4, 20.4, 1.6, 0.9, "hair")):
            a, b = sorted((lado * z0, lado * z1))
            c += [fa(y, h, a, b, mat, w), fa(y + h * 0.45, h * 0.18, a, b, "stripe", w + 0.12), fa(y - 0.2, 0.3, a, b, E["fio"], 0.5)]
        c += [K(0, 22.4, lado * 2.2, 2.0, 0.6, 0.7, "dark"), K(0, 22.5, lado * 2.2, 2.2, 0.4, 0.55, "glow")]       # elástico de cabelo
        c += [K(0, 19.2, lado * 8.4, 0.6, 1.2, 0.6, "glow"), K(0, 18.5, lado * 8.4, 0.4, 0.8, 0.4, "pearl")]
    return c


def pa_mikudayo():
    """Caixa de som: lâmina retangular de bordas arredondadas, com ondas sonoras acesas (barras) no lugar do cone."""
    E = ESTILO["mikudayo"]
    c = cabo(E, 10.5, 23.0, aneis=4) + orn_pomo("mikudayo", E, 0.0, 9.6) + [K(0, 22.0, 0, 1.5, 0.6, 1.9, "metal")]
    c += [fa(22.5, 1.0, -1.6, 1.6, E["lamina"], 1.1), fa(23.5, 1.2, -2.6, 2.6, E["lamina"], 1.1), fa(24.7, 5.8, -3.1, 3.1, E["lamina"], 1.1), fa(30.5, 1.2, -2.6, 2.6, E["lamina"], 1.1), fa(31.7, 0.9, -1.5, 1.5, E["fio"], 1.0)]
    c += [fa(24.9, 5.4, -2.6, 2.6, "dark", 1.1)]   # o fundo escuro do alto-falante, por cima da moldura turquesa
    for y, w in ((25.3, 4.8), (26.7, 3.6), (28.1, 4.8), (29.4, 2.6)):
        c += [fa(y, 0.7, -w / 2, w / 2, "glow", 1.2), fa(y + 0.7, 0.3, -w / 2 + 0.4, w / 2 - 0.4, E["fio"], 1.2)]
    c += [fa(24.7, 5.8, 2.6, 3.1, "metal", 1.25), fa(24.7, 5.8, -3.1, -2.6, "metal", 1.25), K(0.62, 31.0, 0, 0.14, 0.6, 1.2, "glow"), K(-0.62, 31.0, 0, 0.14, 0.6, 1.2, "glow")]
    return c


def enxada_mikudayo():
    """Onda sonora: a foice ondula (sobe e desce) antes de se curvar para baixo, com uma faixa de luz seguindo a onda."""
    E = ESTILO["mikudayo"]
    c = cabo(E, 10.5, 24.0, aneis=5) + orn_pomo("mikudayo", E, 0.0, 9.6)
    c += [K(0, 22.4, 0, 1.6, 1.8, 1.9, "dark"), K(0, 23.2, 0, 1.3, 1.1, 2.3, "glow")]
    c += lamina_em_degraus(E, [(23.6, 1.2, 0.5, 2.4), (24.6, 1.3, 1.6, 3.4), (23.6, 1.2, 2.6, 4.4), (22.6, 1.3, 3.6, 5.4), (23.0, 1.2, 4.6, 6.2)], w=0.95, w_fio=0.5, fio_largura=0.35)
    c += lamina_em_degraus(E, [(21.7, 1.3, 5.0, 6.6), (20.7, 1.2, 5.4, 6.7), (19.8, 1.0, 5.6, 6.5), (19.1, 0.8, 5.8, 6.2)], w=0.9, w_fio=0.5, fio_largura=0.35)
    c += [fa(23.9, 0.5, 0.5, 6.0, "glow", 1.1), fa(23.2, 0.5, 2.6, 4.4, "glow", 1.1)]
    return c


# ============================================================================= BOCCHI (o machado-guitarra NÃO muda)
def picareta_bocchi():
    """Braço de guitarra atravessado no cabo (escala escura com trastes e cordas) e uma PALHETA rosa em cada ponta, com a ponta virada para fora e para baixo:
    as palhetas fazem de bicos da picareta e estão presas ao braço (nada flutua)."""
    E = ESTILO["bocchi"]
    c = cabo(E, 10.5, 24.0, aneis=5) + orn_pomo("bocchi", E, 0.0, 9.6)
    c += [K(0, 22.4, 0, 1.9, 2.4, 2.6, "pearl"), K(0.98, 23.5, 0.7, 0.2, 0.8, 0.8, "gem"), K(-0.98, 23.5, 0.7, 0.2, 0.8, 0.8, "gem"), K(0.98, 22.7, -0.7, 0.2, 0.8, 0.8, "accent"), K(-0.98, 22.7, -0.7, 0.2, 0.8, 0.8, "accent")]
    for lado in (1, -1):
        # braço da guitarra: escala escura que desce em degraus, com trastes de metal e uma corda por cima
        for (z0, z1, y, h) in ((1.3, 3.4, 23.0, 1.5), (3.4, 5.2, 22.4, 1.5)):
            a, b = sorted((lado * z0, lado * z1))
            c += [fa(y, h, a, b, "dark", 0.9), fa(y + h, 0.12, a, b, "metal", 0.35)]
        for z in (2.1, 3.0, 4.0, 4.9):
            c.append(K(0, 22.4 + (0.6 if z < 3.4 else 0.0), lado * z, 1.02, 1.6, 0.13, "metal"))     # trastes
        # palheta: triângulo rosa com a ponta para fora, encostado na ponta do braço
        for (z0, z1, y, h) in ((5.0, 6.6, 21.2, 3.2), (6.6, 8.0, 20.4, 2.4), (8.0, 9.1, 19.7, 1.5), (9.1, 9.8, 19.2, 0.9)):
            a, b = sorted((lado * z0, lado * z1))
            c += [fa(y, h, a, b, "verniz", 1.0), fa(y, 0.35, a, b, "edge", 0.7)]
        c += [K(0.56, 21.9, lado * 6.0, 0.14, 1.3, 1.3, "gem"), K(-0.56, 21.9, lado * 6.0, 0.14, 1.3, 1.3, "gem"), K(0.6, 21.3, lado * 6.0, 0.1, 0.5, 0.5, "accent"), K(-0.6, 21.3, lado * 6.0, 0.1, 0.5, 0.5, "accent")]
    return c


def pa_bocchi():
    """A caixa de papelão onde a Bocchi se esconde, virada pá: lâmina de papelão com fita rosa, abas dobradas e dois grampos de cabelo (azul e amarelo)."""
    E = ESTILO["bocchi"]
    c = cabo(E, 10.5, 23.0, aneis=4) + orn_pomo("bocchi", E, 0.0, 9.6) + [K(0, 22.0, 0, 1.5, 0.6, 1.9, "metal")]
    c += [fa(22.5, 1.2, -2.4, 2.4, "papelao", 1.0)]
    for y, h in ((23.7, 1.7), (25.4, 1.8), (27.2, 1.8), (29.0, 1.6)):
        c += [fa(y, h, -3.0, 3.0, "papelao", 1.0), fa(y, h, 2.6, 3.0, "dark", 1.1), fa(y, h, -3.0, -2.6, "dark", 1.1)]    # bordas vincadas do papelão
    c += [fa(30.6, 0.8, -3.0, -0.4, "papelao", 1.0), fa(30.6, 0.8, 0.4, 3.0, "papelao", 1.0), fa(31.4, 0.7, -2.6, -0.8, "papelao", 0.8), fa(31.4, 0.7, 0.8, 2.6, "papelao", 0.8)]  # abas
    c += [fa(23.5, 7.4, -0.6, 0.6, "verniz", 1.2), fa(26.4, 1.0, -2.8, 2.8, "pearl", 1.15)]                       # fita rosa e fita crepe branca
    c += [K(0.62, 28.2, 2.0, 0.16, 0.9, 0.6, "gem"), K(-0.62, 28.2, 2.0, 0.16, 0.9, 0.6, "gem"), K(0.62, 28.9, 2.0, 0.16, 0.7, 0.6, "accent"), K(-0.62, 28.9, 2.0, 0.16, 0.7, 0.6, "accent")]
    return c


def enxada_bocchi():
    """Cabo de guitarra: a foice é um cabo enrolado que termina no plugue de metal (o gume), com anéis de pérola e um grampo de estrela."""
    E = ESTILO["bocchi"]
    c = cabo(E, 10.5, 24.0, aneis=5) + orn_pomo("bocchi", E, 0.0, 9.6)
    c += [K(0, 22.4, 0, 1.6, 1.8, 1.9, "metal"), K(0, 23.2, 0, 1.3, 1.1, 2.3, "verniz")]
    for y, h, z0, z1 in ((23.5, 1.3, 0.8, 4.4), (22.4, 1.2, 3.6, 5.8), (21.4, 1.2, 4.4, 6.1)):
        c += [fa(y, h, z0, z1, "dark", 1.1), fa(y, h, z1 - 0.4, z1, E["fio"], 0.6)]
    for z in (1.6, 2.8, 3.9, 4.9):
        c.append(K(0, 22.2 + (1.2 if z < 4 else 0.0), z, 1.3, 0.28, 0.45, "pearl"))                         # anéis do cabo enrolado
    c += [K(0, 20.0, 5.2, 1.3, 1.6, 1.3, "verniz"), K(0, 18.0, 5.2, 0.9, 2.0, 0.9, "metal"), K(0, 17.4, 5.2, 0.5, 0.6, 0.5, "edge")]   # plugue (jack)
    c += [K(0.6, 24.8, 0.6, 0.18, 1.2, 1.2, "accent", rot=(0, 0, 0)), K(-0.6, 24.8, 0.6, 0.18, 1.2, 1.2, "accent"), K(0.66, 25.1, 0.6, 0.12, 0.6, 0.6, "pearl"), K(-0.66, 25.1, 0.6, 0.12, 0.6, 0.6, "pearl")]
    return c


# ============================================================================= CAVALEIRO (KNT)
def machado_cavaleiro():
    """Machado barbudo: lâmina larga que desce em barba comprida, espigão para trás, bainha de ouro e borla carmesim."""
    E = ESTILO["cavaleiro"]
    c = cabo(E, 10.5, 25.0, aneis=5) + orn_pomo("cavaleiro", E, 0.0, 9.6)
    c += [K(0, 18.6, 0, 1.6, 0.7, 2.0, "metal"), K(0, 24.9, 0, 1.6, 0.7, 2.0, "metal")]
    c += lamina_em_degraus(E, [(24.2, 1.0, 0.5, 3.8), (23.1, 1.1, 0.5, 5.0), (22.0, 1.1, 0.5, 5.8), (20.9, 1.1, 0.5, 6.0), (19.8, 1.1, 0.5, 5.9)], w=1.1)
    c += lamina_em_degraus(E, [(18.7, 1.1, 2.8, 5.8), (17.7, 1.0, 4.0, 5.6), (16.9, 0.8, 4.8, 5.4)], w=1.0, w_fio=0.55, fio_largura=0.4)  # a barba
    c += [fa(21.4, 2.6, -4.2, 0.5, "metal", 1.0), fa(21.9, 1.6, -5.6, -4.2, "metal", 0.8), fa(22.3, 0.8, -6.6, -5.6, E["fio"], 0.6)]      # espigão de trás
    c += [fa(19.8, 5.4, -0.6, 0.5, "metal", 1.4), K(0.66, 22.2, 2.6, 0.14, 2.6, 0.7, "metal"), K(0.66, 22.8, 2.6, 0.14, 0.7, 2.0, "metal"), K(-0.66, 22.2, 2.6, 0.14, 2.6, 0.7, "metal"), K(-0.66, 22.8, 2.6, 0.14, 0.7, 2.0, "metal")]  # cruz de ouro
    c += [K(0.7, 22.3, 2.6, 0.12, 0.7, 0.7, "accent"), K(-0.7, 22.3, 2.6, 0.12, 0.7, 0.7, "accent"), K(0.4, 16.2, -0.4, 0.5, 2.4, 0.7, "cloth2"), K(0.4, 14.9, -0.4, 0.7, 1.4, 0.9, "metal")]
    return c


def picareta_cavaleiro():
    """Martelo de guerra (Lucerna): espigão curvo e longo de um lado, cabeça de martelo com garras do outro, espigão em cima, talas de ouro e galhardete."""
    E = ESTILO["cavaleiro"]
    c = cabo(E, 10.5, 24.0, aneis=5) + orn_pomo("cavaleiro", E, 0.0, 9.6)
    for y in (17.2, 19.0):                                                                              # talas (languetas) de ouro no cabo
        c += [K(0.62, y, 0, 0.2, 1.6, 0.7, "metal"), K(-0.62, y, 0, 0.2, 1.6, 0.7, "metal")]
    c += [K(0, 22.4, 0, 1.8, 2.4, 2.6, "metal"), K(0, 24.8, 0, 1.0, 0.8, 1.2, "metal")]
    # espigão: sai para a frente e cai em curva
    c += lamina_em_degraus(E, [(23.0, 1.5, 1.3, 4.4), (22.2, 1.4, 3.8, 6.4), (21.2, 1.3, 5.6, 7.7), (20.2, 1.1, 6.9, 8.5), (19.4, 0.8, 7.7, 8.7)], w=1.0, w_fio=0.55, fio_largura=0.5)
    # cabeça do martelo com quatro dentes
    c += [fa(21.4, 3.4, -5.0, -1.3, "metal", 1.8), fa(21.4, 3.4, -5.0, -1.3, E["lamina"], 1.5), K(0.92, 22.4, -3.2, 0.14, 1.3, 1.3, "accent"), K(-0.92, 22.4, -3.2, 0.14, 1.3, 1.3, "accent")]
    for y, z in ((21.4, -5.3), (22.4, -5.3), (23.4, -5.3)):
        c.append(K(0, y, z, 0.8, 0.7, 0.8, E["fio"]))
    c += [K(0, 25.6, 0, 0.8, 1.6, 0.9, E["lamina"]), K(0, 27.2, 0, 0.5, 0.9, 0.55, E["fio"])]
    c += [K(0.5, 20.4, -0.8, 0.3, 2.0, 1.5, "cloth2"), K(0.5, 19.0, -0.6, 0.3, 1.5, 1.0, "cloth2")]
    return c


def pa_cavaleiro():
    """Escudo: a pá é um escudo de brasão (pontudo em cima), com campo carmesim, cruz e borda de ouro."""
    E = ESTILO["cavaleiro"]
    c = cabo(E, 10.5, 23.0, aneis=4) + orn_pomo("cavaleiro", E, 0.0, 9.6) + [K(0, 22.0, 0, 1.5, 0.6, 1.9, "metal")]
    linhas = [(22.6, 1.8, 5.8), (24.4, 1.8, 5.8), (26.2, 1.8, 5.2), (28.0, 1.7, 4.0), (29.7, 1.5, 2.6), (31.2, 0.9, 1.2)]
    for y, h, w in linhas:
        c += [K(0, y, 0, 1.0, h, w, E["lamina"]), K(0, y, w / 2 - 0.3, 1.2, h, 0.55, "metal"), K(0, y, -w / 2 + 0.3, 1.2, h, 0.55, "metal")]      # aço com borda de ouro
        c.append(K(0.58, y + 0.15, 0, 0.16, h - 0.3, max(0.6, w - 1.7), "cloth2"))
        c.append(K(-0.58, y + 0.15, 0, 0.16, h - 0.3, max(0.6, w - 1.7), "cloth2"))
    c += [K(0.7, 23.0, 0, 0.14, 8.0, 0.9, "metal"), K(-0.7, 23.0, 0, 0.14, 8.0, 0.9, "metal"), K(0.7, 26.2, 0, 0.14, 0.9, 3.6, "metal"), K(-0.7, 26.2, 0, 0.14, 0.9, 3.6, "metal")]    # cruz
    c += [K(0.74, 26.35, 0, 0.12, 0.6, 0.6, "accent"), K(-0.74, 26.35, 0, 0.12, 0.6, 0.6, "accent"), K(0, 31.9, 0, 0.6, 0.8, 0.7, E["fio"])]
    return c


def enxada_cavaleiro():
    """Alabarda de gancho (billhook): gancho curvo para a frente e uma ponta de lança em cima, com anel de ouro e galhardete carmesim."""
    E = ESTILO["cavaleiro"]
    c = cabo(E, 10.5, 24.0, aneis=5) + orn_pomo("cavaleiro", E, 0.0, 9.6)
    c += [K(0, 22.4, 0, 1.7, 1.8, 2.1, "metal"), K(0, 23.4, 0, 1.4, 0.6, 2.4, "accent")]
    # ponta de lança
    for y, h, w in ((24.2, 1.4, 1.8), (25.6, 1.5, 2.2), (27.1, 1.4, 1.8), (28.5, 1.2, 1.1), (29.7, 0.8, 0.5)):
        c += [K(0, y, 0, 0.9, h, w, E["lamina"]), K(0, y, 0, 0.45, h, w + 0.25, E["fio"])]
    # gancho
    c += lamina_em_degraus(E, [(23.4, 1.2, 0.8, 4.4), (22.2, 1.2, 3.2, 5.6), (21.0, 1.2, 4.2, 6.2), (19.9, 1.1, 4.9, 6.3), (19.0, 0.9, 5.3, 6.1)], w=1.0, w_fio=0.55, fio_largura=0.4)
    c += [fa(22.4, 1.0, -1.8, -0.6, "metal", 1.0), K(0.5, 20.0, -1.4, 0.3, 2.6, 1.8, "cloth2"), K(0.5, 18.8, -1.2, 0.3, 1.4, 1.1, "cloth2")]
    return c


NOVAS = {
    ("kitsune", "axe"): machado_kitsune, ("kitsune", "pickaxe"): picareta_kitsune, ("kitsune", "shovel"): pa_kitsune, ("kitsune", "hoe"): enxada_kitsune,
    ("caudas", "axe"): machado_caudas, ("caudas", "pickaxe"): picareta_caudas, ("caudas", "shovel"): pa_caudas, ("caudas", "hoe"): enxada_caudas,
    ("cristal", "axe"): machado_cristal, ("cristal", "pickaxe"): picareta_cristal, ("cristal", "shovel"): pa_cristal, ("cristal", "hoe"): enxada_cristal,
    ("mikudayo", "axe"): machado_mikudayo, ("mikudayo", "pickaxe"): picareta_mikudayo, ("mikudayo", "shovel"): pa_mikudayo, ("mikudayo", "hoe"): enxada_mikudayo,
    ("bocchi", "pickaxe"): picareta_bocchi, ("bocchi", "shovel"): pa_bocchi, ("bocchi", "hoe"): enxada_bocchi,
    ("cavaleiro", "axe"): machado_cavaleiro, ("cavaleiro", "pickaxe"): picareta_cavaleiro, ("cavaleiro", "shovel"): pa_cavaleiro, ("cavaleiro", "hoe"): enxada_cavaleiro,
}
