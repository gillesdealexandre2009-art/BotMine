"""Os temas de armadura da VULPUS (só visuais): Kitsune, Kitsune Nove Caudas (upgrade), Booster Cristal e Booster MikuDayo.

Cada tema tem uma paleta (os materiais do atlas) e os cubos das quatro peças. Medidas em unidades do Bedrock (1 = 1 pixel do boneco):
cabeça x -4..4 y 24..32 z -4..4; corpo x -4..4 y 12..24 z -2..2; braços x ±(4..8); pernas x -3,9..0,1 e -0,1..3,9 (centro em ±1,9).
A casca base de cada peça passa só ~0,3 a 0,4 do corpo; os detalhes em relevo ficam 0,25 a 0,5 acima dela. Camadas de peças diferentes
nunca dividem o mesmo plano (nada de z-fighting).
"""
from __future__ import annotations

from armaduras_motor import C, par


def hx(h):
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def tons(*cores):
    return [hx(c) for c in cores]


# ----------------------------------------------------------------------------- paletas
PALETAS = {
    "kitsune": {
        "lac": tons("111116", "1e1e26", "2b2b36", "4f4f60"),
        "cloth": tons("4a0a12", "6e1019", "93202a", "b83a40"),
        "cloth2": tons("14141a", "1e1e26", "2b2b36", "3a3a48"),
        "metal": tons("5d6268", "848a90", "a9aeb3", "cfd3d6"),
        "pearl": tons("c9c3b9", "e7e2d8", "f6f3ec", "ffffff"),
        "dark": tons("0c0c10", "15151b", "1e1e26", "2b2b36"),
        "accent": tons("6e1019", "93202a", "b83a40", "e86a6a"),
        "gem": tons("4a0a12", "93202a", "d44a4a", "ffb0a0"),
        "stripe": tons("4a0a12", "6e1019", "93202a", "e7e2d8"),
        "fur": tons("a9a398", "d8d2c6", "f2eee4", "ffffff"),
        "hair": tons("1e1e26", "2b2b36", "3a3a48", "4f4f60"),
        "emblem": {"fundo": tons("1e1e26", "2b2b36", "3a3a48", "4f4f60"), "desenho": hx("e7e2d8"), "olho": hx("93202a")},
    },
    "caudas": {
        "lac": tons("b8b0a2", "d9d3c7", "efeadf", "fffdf6"),
        "cloth": tons("5c0a14", "8a1422", "b82434", "e0505a"),
        "cloth2": tons("9a8f7e", "bcb2a0", "d8cfbd", "efe8da"),
        "metal": tons("8a5a14", "c08a20", "e8b838", "fff0a0"),
        "pearl": tons("d8d2c6", "efeadf", "fbf8f1", "ffffff"),
        "dark": tons("3a2a14", "5a4220", "7a5a2c", "a07a3c"),
        "accent": tons("8a5a14", "c08a20", "e8b838", "fff0a0"),
        "gem": tons("8a1422", "c82a3a", "f06a70", "ffd0c8"),
        "stripe": tons("8a5a14", "c08a20", "e8b838", "fff0a0"),
        "fur": tons("c8c0b0", "e8e2d4", "f8f4ec", "ffffff"),
        "hair": tons("c8c0b0", "e8e2d4", "f8f4ec", "ffffff"),
        "emblem": {"fundo": tons("8a5a14", "c08a20", "e8b838", "fff0a0"), "desenho": hx("fbf8f1"), "olho": hx("b82434")},
    },
    "cristal": {
        "lac": tons("1d0f3a", "2e1760", "43228a", "5b33b0"),
        "cloth": tons("5a1a6e", "8b2a98", "c13fb2", "ee78d4"),
        "cloth2": tons("140a2a", "21124a", "2e1760", "43228a"),
        "metal": tons("6a5a9a", "9a88cc", "c4b5ee", "ece4ff"),
        "pearl": tons("d8c8f0", "efe6ff", "fbf5ff", "ffffff"),
        "dark": tons("0e0620", "170a33", "21124a", "2e1760"),
        "accent": tons("a8721c", "e0a830", "ffd86b", "fff3b8"),
        "gem": tons("7a2aa8", "c040d0", "ff8be0", "ffe6fa"),
        "stripe": tons("43228a", "5b33b0", "7a4ad0", "c4b5ee"),
        "fur": tons("9a88cc", "c4b5ee", "e8dfff", "ffffff"),
        "hair": tons("5a1a6e", "8b2a98", "c13fb2", "ee78d4"),
        "emblem": {"fundo": tons("2e1760", "43228a", "5b33b0", "7a4ad0"), "desenho": hx("ff8be0"), "olho": hx("ffffff")},
    },
    "mikudayo": {
        "lac": tons("0e1418", "18222a", "222f3a", "33434f"),
        "cloth": tons("0c6a72", "1a9aa2", "39c5c8", "8cf0ea"),
        "cloth2": tons("0a0e12", "121a20", "18222a", "222f3a"),
        "metal": tons("6c7a85", "9aa8b2", "c8d2d9", "eef3f5"),
        "pearl": tons("c8d4da", "e4edf0", "f6fafb", "ffffff"),
        "dark": tons("080c10", "0e1418", "18222a", "222f3a"),
        "accent": tons("8a1020", "d0243a", "ff5566", "ffa0aa"),
        "gem": tons("0c6a72", "1a9aa2", "6fe3de", "e0fffb"),
        "stripe": tons("0c6a72", "39c5c8", "8cf0ea", "e4edf0"),
        "fur": tons("0c6a72", "1a9aa2", "39c5c8", "8cf0ea"),
        "hair": tons("1a9aa2", "39c5c8", "6fe3de", "b5f7f3"),
        "emblem": {"fundo": tons("18222a", "222f3a", "33434f", "6c7a85"), "desenho": hx("39c5c8"), "olho": hx("ffffff")},
    },
}


# ----------------------------------------------------------------------------- Kitsune (samurai-raposa)
def kitsune(caudas=False):
    """Capacete kabuto com orelhas, peitoral laqueado com faixa e emblema, haidate nas coxas e grevas; `caudas` acrescenta o upgrade."""
    m_lac = "lac"
    capacete = [
        C("head", 0, 31.05, 0, 8.7, 1.5, 8.7, m_lac),                                  # calota
        C("head", 0, 29.55, 0, 8.9, 1.55, 8.9, "cloth"),                                # hachimaki (faixa da testa)
        C("head", 0, 24.4, 3.95, 9.1, 5.2, 0.8, m_lac),                                 # nuca: shikoro em três degraus
        C("head", 0, 24.0, 4.35, 9.5, 2.0, 0.7, m_lac),
        C("head", 0, 28.0, 4.2, 8.9, 0.8, 0.9, "cloth"),                                # cordão do shikoro
        C("head", 0, 30.6, 4.45, 3.0, 3.0, 1.0, "pearl"),    # pluma de trás
        C("head", 0, 32.3, -4.45, 1.0, 3.6, 0.45, "metal", rot=(0, 0, 24), pivo=(0, 32.3, -4.4)),
        C("head", 0, 32.3, -4.45, 1.0, 3.6, 0.45, "metal", rot=(0, 0, -24), pivo=(0, 32.3, -4.4)),  # maedate em V
        C("head", 0, 30.1, -4.7, 1.6, 1.6, 0.35, "gem"),                                # joia da testa
    ]
    capacete += par(
        C("head", -4.75, 25.9, -0.2, 0.7, 3.6, 7.2, m_lac),                              # laterais
        C("head", -4.95, 24.1, -1.0, 0.6, 2.6, 3.2, "metal"),                            # fukigaeshi (abas)
        C("head", -2.9, 32.25, 0.6, 2.0, 3.4, 1.6, "pearl", rot=(0, 0, -9)),             # orelha de raposa
        C("head", -2.9, 32.3, 0.0, 1.1, 2.3, 0.3, "accent", rot=(0, 0, -9)),             # dentro da orelha
    )
    peito = [
        C("body", 0, 12.0, 0, 8.7, 11.9, 4.8, m_lac),                                     # casca
        C("body", 0, 13.6, -2.6, 7.4, 8.2, 0.4, m_lac),                                   # placa do peito
        C("body", 0, 16.6, -2.9, 6.0, 6.0, 0.25, "emblem"),                               # medalhão
        C("body", 0, 15.0, -2.95, 0.6, 6.5, 0.2, "cloth"),                                # cordões
        C("body", -2.4, 14.0, -2.95, 0.5, 7.6, 0.2, "cloth"),
        C("body", 2.4, 14.0, -2.95, 0.5, 7.6, 0.2, "cloth"),
        C("body", 0, 22.45, 0, 9.0, 1.6, 5.3, "cloth"),                                   # gola
        C("body", 0, 23.9, 2.15, 6.4, 1.7, 0.7, m_lac),                                   # gola alta de trás
        C("body", 0, 12.2, 0, 9.0, 1.8, 5.2, "cloth"),                                    # obi
        C("body", 0, 12.1, -2.8, 2.2, 1.9, 0.5, "pearl"),                                 # nó do obi
        C("body", -0.4, 10.0, -2.85, 0.6, 2.3, 0.35, "cloth"),                            # pontas penduradas
        C("body", 0.5, 9.7, -2.85, 0.6, 2.6, 0.35, "cloth"),
        C("body", 0, 13.6, 2.6, 7.4, 8.2, 0.4, m_lac),                                    # placa das costas
        C("body", 0, 13.8, 3.0, 2.6, 9.5, 0.25, "cloth"),      # sashimono (estandarte)
    ]
    peito += par(
        C("rightArm", -6.0, 12.4, 0, 4.45, 11.0, 4.9, "cloth2"),                           # manga
        C("rightArm", -6.0, 12.2, 0, 4.75, 4.2, 5.2, "metal"),                            # kote (braçadeira)
        C("rightArm", -6.0, 12.15, 0, 4.9, 0.7, 5.3, "cloth"),                           # faixa do punho
        C("rightArm", -6.2, 22.0, 0, 5.0, 0.9, 5.7, m_lac),                               # sode: três lâminas
        C("rightArm", -6.4, 20.8, 0, 4.7, 1.2, 5.6, m_lac),
        C("rightArm", -6.6, 19.5, 0, 4.4, 1.4, 5.5, m_lac),
        C("rightArm", -6.5, 23.0, 0, 4.6, 0.8, 5.2, "metal"),                             # tampa do ombro
        C("rightArm", -8.55, 19.7, 0, 0.3, 3.0, 0.5, "cloth"),                            # cordão da ombreira
    )
    calcas = [
        C("body", 0, 9.6, 0, 8.6, 2.6, 4.9, m_lac),                                       # cinta / kusazuri
        C("body", -3.0, 8.2, -2.55, 2.3, 2.4, 0.3, "cloth"),                              # franjas
        C("body", 3.0, 8.2, -2.55, 2.3, 2.4, 0.3, "cloth"),
    ]
    calcas += par(
        C("rightLeg", -1.9, 5.5, 0, 4.45, 6.5, 4.9, "cloth2"),                             # hakama (coxa)
        C("rightLeg", -1.9, 6.1, -2.55, 3.7, 3.9, 0.4, m_lac),                            # haidate (placa frontal)
        C("rightLeg", -1.9, 6.6, 2.55, 3.7, 3.4, 0.4, m_lac),                             # placa de trás
        C("rightLeg", -1.9, 5.3, -2.7, 3.6, 1.8, 0.5, "metal"),                           # joelheira
    )
    botas = par(
        C("rightLeg", -1.9, 1.9, 0, 4.4, 3.3, 4.8, m_lac),                                # greva
        C("rightLeg", -1.9, 2.0, -2.55, 3.4, 3.0, 0.4, "metal"),                          # placa da canela
        C("rightLeg", -1.9, 0.0, -0.2, 4.4, 2.0, 5.3, "dark"),                            # pé
        C("rightLeg", -1.9, 0.0, -2.9, 3.5, 1.0, 0.5, "metal"),                           # ponteira
        C("rightLeg", -1.9, 4.85, 0, 4.6, 0.6, 5.0, "cloth"),                             # barra
    )
    if caudas:
        # upgrade: nove caudas em leque nas costas e orelhas com detalhe dourado
        for i in range(9):
            ang = -64 + i * 16
            peito.append(C("body", 0, 13.5, 3.45, 1.7, 8.8 if i % 2 == 0 else 7.6, 1.1, "fur", rot=(0, 0, ang), pivo=(0, 13.0, 3.4)))
            peito.append(C("body", 0, 13.5, 3.45, 1.4, 1.6, 1.15, "cloth", rot=(0, 0, ang), pivo=(0, 13.0, 3.4)))
        capacete.append(C("head", 0, 32.0, 0, 1.2, 1.0, 1.2, "metal", rot=(0, 45, 0)))
    return {"helmet": capacete, "chestplate": peito, "leggings": calcas, "boots": botas}


# ----------------------------------------------------------------------------- Booster: Cristal
def cristal():
    """Coroa e ombreiras de cristal, gema no peito e esporões de cristal nas botas."""
    capacete = [
        C("head", 0, 31.0, 0, 8.7, 1.4, 8.7, "lac"),
        C("head", 0, 29.6, 0, 8.9, 1.5, 8.9, "metal"),
        C("head", 0, 24.4, 3.95, 9.1, 5.2, 0.8, "lac"),
        C("head", 0, 24.0, 4.35, 9.5, 1.8, 0.7, "stripe"),
        C("head", 0, 32.4, -3.6, 1.5, 4.4, 1.0, "gem", rot=(-12, 0, 0)),                  # coroa de cristais
        C("head", 0, 32.4, 3.4, 1.5, 3.6, 1.0, "gem", rot=(12, 0, 0)),
        C("head", 0, 32.4, 0, 1.8, 5.4, 1.4, "gem"),
        C("head", 0, 30.0, -4.7, 1.8, 1.8, 0.35, "gem", rot=(0, 0, 45)),                  # gema da testa
    ]
    capacete += par(
        C("head", -4.75, 25.9, -0.2, 0.7, 3.6, 7.2, "lac"),
        C("head", -4.9, 24.1, -0.4, 0.6, 2.6, 3.0, "metal"),
        C("head", -2.9, 32.3, 0, 1.2, 3.8, 1.2, "gem", rot=(0, 0, -22)),
        C("head", -3.9, 32.0, 2.2, 1.0, 2.8, 1.0, "gem", rot=(10, 0, -38)),
    )
    peito = [
        C("body", 0, 12.0, 0, 8.7, 11.9, 4.8, "lac"),
        C("body", 0, 13.6, -2.6, 7.4, 8.2, 0.4, "metal"),
        C("body", 0, 15.6, -2.95, 3.4, 3.4, 0.7, "gem", rot=(0, 0, 45)),                   # gema do peito
        C("body", 0, 15.6, -2.9, 1.8, 1.8, 0.8, "pearl", rot=(0, 0, 45)),
        C("body", 0, 22.45, 0, 9.0, 1.6, 5.3, "stripe"),
        C("body", 0, 23.9, 2.15, 6.4, 1.7, 0.7, "lac"),
        C("body", 0, 12.2, 0, 9.0, 1.8, 5.2, "cloth"),
        C("body", 0, 12.1, -2.8, 2.2, 1.9, 0.5, "accent"),
        C("body", 0, 13.6, 2.6, 7.4, 8.2, 0.4, "metal"),
        C("body", 0, 15.4, 3.0, 3.4, 3.4, 0.7, "gem", rot=(0, 0, 45)),
    ]
    peito += par(
        C("rightArm", -6.0, 12.4, 0, 4.45, 11.0, 4.9, "cloth2"),
        C("rightArm", -6.0, 12.2, 0, 4.75, 4.2, 5.2, "metal"),
        C("rightArm", -6.0, 12.15, 0, 4.9, 0.7, 5.3, "accent"),
        C("rightArm", -6.2, 22.0, 0, 5.0, 0.9, 5.7, "lac"),
        C("rightArm", -6.4, 20.8, 0, 4.7, 1.2, 5.6, "lac"),
        C("rightArm", -6.5, 23.0, 0, 4.6, 0.8, 5.2, "metal"),
        C("rightArm", -7.2, 23.4, 0, 1.6, 4.6, 1.6, "gem", rot=(0, 0, -15)),                # cristais no ombro
        C("rightArm", -8.6, 23.0, 1.0, 1.2, 3.2, 1.2, "gem", rot=(10, 0, -40)),
        C("rightArm", -5.4, 24.0, -1.2, 1.2, 3.0, 1.2, "gem", rot=(-10, 0, 8)),
    )
    calcas = [C("body", 0, 9.6, 0, 8.6, 2.6, 4.9, "lac"), C("body", 0, 9.5, -2.5, 2.2, 2.6, 0.4, "gem", rot=(0, 0, 0))]
    calcas += par(
        C("rightLeg", -1.9, 5.5, 0, 4.45, 6.5, 4.9, "cloth2"),
        C("rightLeg", -1.9, 6.1, -2.55, 3.7, 3.9, 0.4, "lac"),
        C("rightLeg", -1.9, 6.6, 2.55, 3.7, 3.4, 0.4, "lac"),
        C("rightLeg", -1.9, 5.3, -2.7, 2.2, 2.2, 0.6, "gem", rot=(0, 0, 45)),               # joelheira de cristal
        C("rightLeg", -3.95, 7.0, 0, 0.35, 3.6, 2.0, "stripe"),
    )
    botas = par(
        C("rightLeg", -1.9, 1.9, 0, 4.4, 3.3, 4.8, "lac"),
        C("rightLeg", -1.9, 2.0, -2.55, 3.4, 3.0, 0.4, "metal"),
        C("rightLeg", -1.9, 0.0, -0.2, 4.4, 2.0, 5.3, "dark"),
        C("rightLeg", -1.9, 0.0, -2.9, 3.5, 1.0, 0.5, "metal"),
        C("rightLeg", -1.9, 4.85, 0, 4.6, 0.6, 5.0, "accent"),
        C("rightLeg", -1.9, 1.5, 2.9, 1.3, 3.0, 1.0, "gem", rot=(25, 0, 0)),                  # esporão do calcanhar
    )
    return {"helmet": capacete, "chestplate": peito, "leggings": calcas, "boots": botas}


# ----------------------------------------------------------------------------- Booster: MikuDayo
def miku():
    """Fones, tranças de cabelo azul-turquesa, gravata, saia pregueada, meias listradas e botas com cano."""
    capacete = [
        C("head", 0, 31.0, 0, 8.7, 1.3, 8.7, "hair"),                                        # franja de cima
        C("head", 0, 29.7, -4.5, 8.8, 1.5, 0.6, "hair"),                                     # franja da frente
        C("head", -2.6, 28.2, -4.5, 1.6, 1.6, 0.5, "hair"),
        C("head", 2.6, 28.2, -4.5, 1.6, 1.6, 0.5, "hair"),
        C("head", 0, 28.4, 4.25, 8.9, 4.0, 0.7, "hair"),                                      # nuca
        C("head", 0, 30.9, 0, 9.4, 0.5, 1.2, "dark"),                                         # arco dos fones
    ]
    capacete += par(
        C("head", -4.55, 29.0, 0, 0.7, 2.6, 8.7, "hair"),
        C("head", -5.0, 25.8, 0.4, 1.3, 3.0, 3.0, "dark"),                                    # fone
        C("head", -5.32, 26.4, 0.4, 0.3, 1.8, 1.8, "gem"),
        C("head", -5.1, 30.2, 3.2, 1.1, 1.1, 1.1, "accent"),                                  # laço
        # trança (twin tail): três segmentos que afinam
        C("head", -6.2, 26.5, 3.7, 2.4, 4.6, 2.4, "hair", rot=(6, 0, 3)),
        C("head", -6.3, 21.6, 4.4, 2.0, 5.3, 2.0, "hair", rot=(9, 0, 5)),
        C("head", -6.4, 16.2, 4.5, 1.6, 5.8, 1.6, "hair", rot=(12, 0, 7)),
        C("head", -6.5, 12.0, 4.9, 1.2, 4.6, 1.2, "stripe", rot=(14, 0, 8)),
    )
    peito = [
        C("body", 0, 12.0, 0, 8.7, 11.9, 4.8, "cloth2"),
        C("body", 0, 20.0, -2.5, 7.0, 3.6, 0.4, "pearl"),                                     # blusa
        C("body", 0, 15.0, -2.6, 1.8, 6.4, 0.35, "gem"),                                      # gravata
        C("body", 0, 15.0, -2.65, 1.0, 1.6, 0.4, "accent"),
        C("body", 0, 22.5, 0, 9.0, 1.5, 5.3, "cloth2"),                                       # colarinho
        C("body", 0, 22.55, -2.7, 1.2, 1.5, 0.3, "gem"),
        C("body", 0, 12.4, 0, 9.1, 0.9, 5.3, "stripe"),                                       # cinto de listras
        C("body", 0, 13.0, 2.5, 7.8, 9.8, 0.4, "cloth2"),
        C("body", 0, 16.6, 2.95, 6.0, 6.0, 0.3, "emblem"),
    ]
    peito += par(
        C("rightArm", -6.0, 12.4, 0, 4.45, 11.0, 4.9, "cloth2"),
        C("rightArm", -6.0, 12.2, 0, 4.55, 3.2, 5.0, "pearl"),                                # punho separado
        C("rightArm", -6.0, 12.15, 0, 4.9, 0.6, 5.3, "gem"),
        C("rightArm", -6.0, 15.5, 0, 4.4, 0.8, 4.9, "stripe"),
        C("rightArm", -6.2, 22.2, 0, 4.9, 1.0, 5.5, "cloth2"),                                # ombreira fina
        C("rightArm", -6.4, 20.9, 0, 4.7, 1.2, 5.3, "dark"),
        C("rightArm", -6.3, 23.1, 0, 4.7, 0.8, 5.0, "gem"),
    )
    calcas = [
        C("body", 0, 8.6, 0, 9.3, 4.0, 5.4, "cloth2"),                                        # saia pregueada
        C("body", 0, 8.6, -2.85, 9.3, 0.6, 0.45, "gem"),
        C("body", 0, 8.55, 0, 9.4, 0.6, 5.5, "gem"),
    ]
    calcas += par(
        C("rightLeg", -1.9, 6.2, 0, 4.45, 3.0, 4.9, "stripe"),
        C("rightLeg", -1.9, 5.4, 0, 4.5, 0.8, 4.95, "gem"),
    )
    botas = par(
        C("rightLeg", -1.9, 1.9, 0, 4.4, 3.9, 4.8, "stripe"),
        C("rightLeg", -1.9, 5.3, 0, 4.6, 0.7, 5.0, "gem"),
        C("rightLeg", -1.9, 0.0, -0.2, 4.4, 2.1, 5.3, "dark"),
        C("rightLeg", -1.9, 0.0, -2.9, 3.5, 1.0, 0.5, "cloth"),
        C("rightLeg", -1.9, 2.0, -2.55, 3.4, 2.6, 0.4, "dark"),
    )
    return {"helmet": capacete, "chestplate": peito, "leggings": calcas, "boots": botas}


# ----------------------------------------------------------------------------- longe da pele do jogador
# A pele do jogador tem uma SEGUNDA camada (jaqueta, mangas, calças e chapéu) 0,25 maior que o corpo (corpo 8,5; membros 4,5; cabeça 8,5).
# Peça de armadura que fique dentro ou no mesmo plano dessa camada "pisca" (z-fighting) com o personagem. Aqui toda casca é alargada
# para passar essa camada com folga (>= 0,15 de cada lado), sem inflar a peça: só os cubos que já eram do tamanho de uma casca crescem.
CENTRO_X = {"rightArm": -6.0, "leftArm": 6.0, "rightLeg": -1.9, "leftLeg": 1.9}
ALARGAR_MEMBRO = 1.12
ALARGAR_CORPO = 1.03


def longe_da_pele(pecas):
    for lista in pecas.values():
        for c in lista:
            if c["r"]:
                continue
            ox, oy, oz = c["o"]
            w, h, d = c["s"]
            osso = c["b"]
            if osso in CENTRO_X:
                cx = CENTRO_X[osso]
                novo_cx = cx + (ox + w / 2 - cx) * ALARGAR_MEMBRO
                nw = w * ALARGAR_MEMBRO
                c["o"], c["s"] = (novo_cx - nw / 2, oy, oz), (nw, h, d)
            elif osso == "body" and w >= 8.4:
                nw = w * ALARGAR_CORPO
                c["o"], c["s"] = (-nw / 2 + (ox + w / 2) * ALARGAR_CORPO, oy, oz), (nw, h, d)
            elif osso == "head" and 8.6 <= w <= 9.0 and 8.6 <= d <= 9.0:
                nw, nd = w * ALARGAR_CORPO, d * ALARGAR_CORPO
                c["o"], c["s"] = (-nw / 2 + (ox + w / 2) * ALARGAR_CORPO, oy, -nd / 2 + (oz + d / 2) * ALARGAR_CORPO), (nw, h, nd)
    return pecas


# ----------------------------------------------------------------------------- sem faces brigando (z-fighting)
# Duas faces que olham para o mesmo lado, quase no mesmo plano e se sobrepondo, "piscam" no jogo. Isso vale entre QUAISQUER cubos da armadura
# (de ossos e peças diferentes: braço x tronco, calça x bota...) e contra a pele do jogador (corpo e a segunda camada, em repouso).
# Aqui o cubo menor da dupla é empurrado para fora (0,1 além do plano do outro) até não sobrar nenhuma briga.
TOLERANCIA = 0.07
EMPURRAO = 0.1
PELE_JOGADOR = [  # (mínimo, máximo) do corpo e da camada extra (0,25 maior), em repouso
    ((-4, 24, -4), (4, 32, 4)), ((-4.25, 23.75, -4.25), (4.25, 32.25, 4.25)),
    ((-4, 12, -2), (4, 24, 2)), ((-4.25, 11.75, -2.25), (4.25, 24.25, 2.25)),
    ((-8, 12, -2), (-4, 24, 2)), ((-8.25, 11.75, -2.25), (-3.75, 24.25, 2.25)),
    ((4, 12, -2), (8, 24, 2)), ((3.75, 11.75, -2.25), (8.25, 24.25, 2.25)),
    ((-3.9, 0, -2), (0.1, 12, 2)), ((-4.15, -0.25, -2.25), (0.35, 12.25, 2.25)),
    ((-0.1, 0, -2), (3.9, 12, 2)), ((-0.35, -0.25, -2.25), (4.15, 12.25, 2.25)),
]


def _caixa(c):
    lo = list(c["o"])
    return lo, [lo[i] + c["s"][i] for i in range(3)]


def _briga(alo, ahi, blo, bhi):
    """(eixo, lado) da primeira briga entre duas caixas, ou None. lado 0 = face de menor coordenada, 1 = de maior."""
    for eixo in range(3):
        outros = [j for j in range(3) if j != eixo]
        if not all(min(ahi[j], bhi[j]) - max(alo[j], blo[j]) > 0.05 for j in outros):
            continue
        for lado, (fa, fb) in enumerate(((alo[eixo], blo[eixo]), (ahi[eixo], bhi[eixo]))):
            if abs(fa - fb) < TOLERANCIA:
                return eixo, lado
    return None


def _empurrar(c, eixo, lado, ate):
    """Leva a face (eixo, lado) do cubo para `ate` (para fora), crescendo o cubo."""
    o, sz = list(c["o"]), list(c["s"])
    if lado == 0:
        sz[eixo] += o[eixo] - ate
        o[eixo] = ate
    else:
        sz[eixo] = ate - o[eixo]
    c["o"], c["s"] = tuple(o), tuple(sz)


def sem_brigas(pecas):
    cubos = [c for lista in pecas.values() for c in lista if not c["r"]]
    for _ in range(60):
        achou = False
        for i, a in enumerate(cubos):
            alo, ahi = _caixa(a)
            for pele_lo, pele_hi in PELE_JOGADOR:
                b = _briga(alo, ahi, list(pele_lo), list(pele_hi))
                if b:
                    eixo, lado = b
                    _empurrar(a, eixo, lado, (pele_lo[eixo] - 0.12) if lado == 0 else (pele_hi[eixo] + 0.12))
                    achou = True
                    alo, ahi = _caixa(a)
            for bcubo in cubos[i + 1:]:
                blo, bhi = _caixa(bcubo)
                b = _briga(alo, ahi, blo, bhi)
                if not b:
                    continue
                eixo, lado = b
                vol = lambda c: c["s"][0] * c["s"][1] * c["s"][2]  # noqa: E731
                menor, maior = (a, bcubo) if vol(a) < vol(bcubo) else (bcubo, a)
                mlo, mhi = _caixa(maior)
                _empurrar(menor, eixo, lado, (mlo[eixo] - EMPURRAO) if lado == 0 else (mhi[eixo] + EMPURRAO))
                achou = True
                alo, ahi = _caixa(a)
        if not achou:
            break
    return pecas


def acabar(pecas):
    """Alarga as cascas (longe da pele) e tira toda briga de faces."""
    return sem_brigas(longe_da_pele(pecas))


TEMAS = {
    "kitsune": {"cubos": lambda: acabar(kitsune(False)), "forma": "raposa"},
    "caudas": {"cubos": lambda: acabar(kitsune(True)), "forma": "raposa"},
    "cristal": {"cubos": lambda: acabar(cristal()), "forma": "gema"},
    "mikudayo": {"cubos": lambda: acabar(miku()), "forma": "gema"},
}
