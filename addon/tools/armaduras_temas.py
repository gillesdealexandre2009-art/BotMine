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
    "bocchi": {
        "lac": tons("2a140c", "4a2616", "6e3a22", "a0623a"),
        "cloth": tons("e486a8", "f09cba", "f8b0c8", "ffc8da"),
        "cloth2": tons("0c0c12", "16161e", "22222c", "34343f"),
        "metal": tons("8a8a98", "b4b4c2", "dcdce8", "ffffff"),
        "pearl": tons("d8d4d8", "eeeaee", "fbf8fb", "ffffff"),
        "dark": tons("0a0a0e", "13131a", "1c1c26", "2c2c38"),
        "accent": tons("c8920a", "f0c020", "ffe050", "fff4a0"),
        "gem": tons("2a78c0", "4aa8e8", "8ad4ff", "e0f6ff"),
        "stripe": tons("e8a0bc", "f8c4d8", "ffe0ec", "ffffff"),
        "fur": tons("e87aa0", "f4a0c0", "ffc2d8", "ffe0ec"),
        "hair": tons("d0709a", "f08cb4", "ffacc8", "ffd4e4"),
        "emblem": {"fundo": tons("e486a8", "f09cba", "f8b0c8", "ffc8da"), "desenho": hx("ffffff"), "olho": hx("4aa8e8")},
    },
    "dragao": {
        "lac": tons("0d0816", "1a1030", "2a1a4a", "3e2a6a"),
        "cloth": tons("2a1048", "3e1a6a", "5a2a94", "7a44c0"),
        "cloth2": tons("0a0a10", "141420", "1e1e2c", "2c2c3e"),
        "metal": tons("3a3450", "5a5478", "7e78a0", "a8a2c8"),
        "pearl": tons("b8ae96", "d8cfb6", "ece4cc", "fff8e4"),
        "dark": tons("07070c", "0e0e16", "16161f", "22222e"),
        "accent": tons("7a1a8c", "a828c0", "d048e8", "f090ff"),
        "gem": tons("0a5a4a", "14907a", "28c8a8", "80f0d8"),
        "stripe": tons("1a1030", "3e2a6a", "7a44c0", "b890f0"),
        "fur": tons("2a2438", "3e3650", "5a5070", "7a7092"),
        "hair": tons("07070c", "141420", "24243a", "38385a"),
        "emblem": {"fundo": tons("0e0e16", "16161f", "22222e", "2c2c3e"), "desenho": hx("fff8e4"), "olho": hx("d048e8")},
    },
    "cavaleiro": {
        "lac": tons("5a6068", "848c96", "aab2bc", "d4dae0"),
        "cloth": tons("b8ae96", "d6ccb2", "ece4cc", "fff8e8"),
        "cloth2": tons("5a0a14", "8a1424", "b82234", "d8404c"),
        "metal": tons("8a6a1e", "b88c2c", "e0b84a", "fff0a0"),
        "pearl": tons("c8c0aa", "e4dcc6", "f4eedc", "ffffff"),
        "dark": tons("0a0a0e", "16161c", "24242c", "34343c"),
        "accent": tons("7a0c14", "a81420", "d82434", "ff5060"),
        "gem": tons("1a2a6a", "2a44a0", "4468d8", "90b0ff"),
        "stripe": tons("3a4048", "5a6068", "848c96", "aab2bc"),
        "fur": tons("c8c0aa", "e0d8c0", "f0e8d4", "fff8ec"),
        "hair": tons("7a0c14", "a81420", "d82434", "ff6a76"),
        "emblem": {"fundo": tons("b8ae96", "d6ccb2", "ece4cc", "fff8e8"), "desenho": hx("16161c"), "olho": hx("a81420")},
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
        C("body", 0, 14.1, -2.6, 7.4, 8.0, 0.4, m_lac),                                   # placa do peito
        C("body", 0, 16.6, -2.9, 6.0, 6.0, 0.25, "emblem"),                               # medalhão
        C("body", 0, 15.0, -2.95, 0.6, 6.5, 0.2, "cloth"),                                # cordões
        C("body", -2.4, 14.0, -2.95, 0.5, 7.6, 0.2, "cloth"),
        C("body", 2.4, 14.0, -2.95, 0.5, 7.6, 0.2, "cloth"),
        C("body", 0, 22.45, 0, 9.0, 1.6, 5.3, "cloth"),                                   # gola
        C("body", 0, 23.9, 2.15, 6.4, 1.7, 0.7, m_lac),                                   # gola alta de trás
        C("body", 0, 12.2, 0, 9.0, 1.8, 5.0, "cloth"),                                    # obi
        C("body", 0, 12.1, -2.8, 2.2, 1.9, 0.5, "pearl"),                                 # nó do obi
        C("body", -0.4, 10.0, -2.85, 0.6, 2.3, 0.35, "cloth"),                            # pontas penduradas
        C("body", 0.5, 9.7, -2.85, 0.6, 2.6, 0.35, "cloth"),
        C("body", 0, 14.1, 2.6, 7.4, 8.0, 0.4, m_lac),                                    # placa das costas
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
        C("body", 0, 14.1, -2.6, 7.4, 8.0, 0.4, "metal"),
        C("body", 0, 15.6, -2.95, 3.4, 3.4, 0.7, "gem", rot=(0, 0, 45)),                   # gema do peito
        C("body", 0, 15.6, -2.9, 1.8, 1.8, 0.8, "pearl", rot=(0, 0, 45)),
        C("body", 0, 22.45, 0, 9.0, 1.6, 5.3, "stripe"),
        C("body", 0, 23.9, 2.15, 6.4, 1.7, 0.7, "lac"),
        C("body", 0, 12.2, 0, 9.0, 1.8, 5.0, "cloth"),
        C("body", 0, 12.1, -2.8, 2.2, 1.9, 0.5, "accent"),
        C("body", 0, 14.1, 2.6, 7.4, 8.0, 0.4, "metal"),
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


def dragao():
    """Armadura do Dragão (a do fim da jornada): capacete com focinho, dentes e chifres, peitoral de escamas com o emblema do dragão e asas
    dobradas nas costas, ombreiras com espinhos, joelheiras de espinho e botas com garras. Roxo-obsidiana, osso e brilho do Fim."""
    capacete = [
        C("head", 0, 31.0, 0, 8.7, 1.4, 8.7, "lac"),
        C("head", 0, 29.6, 0, 8.9, 1.5, 8.9, "dark"),
        C("head", 0, 26.0, 3.95, 9.1, 5.4, 0.8, "lac"),
        C("head", 0, 24.2, 4.35, 9.5, 1.6, 0.7, "stripe"),
        C("head", 0, 25.4, -4.9, 5.2, 3.6, 1.1, "lac"),                                # focinho
        C("head", 0, 24.9, -5.75, 4.2, 1.2, 0.7, "metal"),
        C("head", -1.6, 23.9, -5.9, 0.6, 1.0, 0.4, "pearl"),                           # dentes
        C("head", 0, 23.9, -5.9, 0.6, 1.0, 0.4, "pearl"),
        C("head", 1.6, 23.9, -5.9, 0.6, 1.0, 0.4, "pearl"),
        C("head", 0, 32.4, 2.4, 1.0, 2.8, 1.4, "metal", rot=(-12, 0, 0)),              # crista
        C("head", 0, 32.4, 0.1, 1.0, 3.4, 1.4, "metal"),
        C("head", 0, 32.2, -2.0, 0.9, 2.4, 1.2, "metal", rot=(10, 0, 0)),
    ]
    capacete += par(
        C("head", -4.75, 25.6, -0.4, 0.7, 3.8, 6.6, "lac"),                            # bochechas
        C("head", -4.9, 24.0, -0.6, 0.6, 2.4, 3.0, "metal"),
        C("head", -4.95, 27.8, 0.8, 0.5, 1.6, 2.2, "stripe"),
        C("head", -2.5, 28.0, -4.85, 1.7, 0.8, 0.35, "accent"),                        # olhos
        C("head", -0.9, 27.1, -5.3, 0.6, 0.5, 0.5, "dark"),                            # narinas
        C("head", -3.0, 31.6, 1.9, 1.3, 3.6, 1.3, "pearl", rot=(58, 0, -12)),           # chifres (varrem para trás)
        C("head", -3.8, 32.4, 4.6, 1.0, 3.0, 1.0, "pearl", rot=(78, 0, -22)),
    )
    peito = [
        C("body", 0, 12.0, 0, 8.7, 11.9, 4.8, "lac"),
        C("body", 0, 12.4, -2.6, 7.6, 10.0, 0.35, "cloth"),
        C("body", 0, 13.0, -2.95, 7.0, 0.7, 0.3, "stripe"),                            # fileiras de escamas
        C("body", 0, 15.0, -2.95, 7.0, 0.7, 0.3, "stripe"),
        C("body", 0, 19.0, -2.95, 7.0, 0.7, 0.3, "stripe"),
        C("body", 0, 21.0, -2.95, 7.0, 0.7, 0.3, "stripe"),
        C("body", 0, 16.2, -3.0, 3.4, 3.4, 0.55, "emblem"),                            # emblema do dragão
        C("body", 0, 22.45, 0, 9.0, 1.6, 5.3, "metal"),
        C("body", 0, 12.2, 0, 9.0, 1.2, 5.0, "dark"),
        C("body", 0, 12.1, -2.8, 2.2, 1.0, 0.5, "accent"),
        C("body", 0, 14.4, 2.6, 7.4, 7.8, 0.4, "cloth2"),                              # costas
        C("body", 0, 14.8, 3.0, 5.6, 0.5, 0.4, "pearl"),                               # costelas nas costas
        C("body", 0, 16.4, 3.0, 5.6, 0.5, 0.4, "pearl"),
        C("body", 0, 18.0, 3.0, 5.6, 0.5, 0.4, "pearl"),
    ]
    peito += par(
        C("body", -2.4, 14.6, 3.5, 0.7, 9.0, 0.7, "pearl", rot=(0, 0, 20)),             # asas dobradas
        C("body", -3.6, 18.4, 3.6, 0.7, 5.6, 0.7, "pearl", rot=(0, 0, 38)),
        C("body", -3.2, 15.0, 3.35, 0.3, 7.0, 2.4, "accent", rot=(0, 0, 26)),
        C("rightArm", -6.0, 12.4, 0, 4.45, 11.0, 4.9, "cloth2"),
        C("rightArm", -6.0, 12.2, 0, 4.75, 4.0, 5.2, "metal"),
        C("rightArm", -6.0, 16.4, 0, 4.7, 0.5, 5.1, "accent"),
        C("rightArm", -6.2, 22.0, 0, 5.0, 0.9, 5.7, "lac"),
        C("rightArm", -6.4, 20.8, 0, 4.7, 1.2, 5.6, "lac"),
        C("rightArm", -6.5, 23.0, 0, 4.6, 0.8, 5.2, "metal"),
        C("rightArm", -7.3, 23.4, 0.4, 1.2, 3.8, 1.2, "pearl", rot=(0, 0, -16)),       # espinhos da ombreira
        C("rightArm", -8.7, 22.8, 1.2, 1.0, 2.6, 1.0, "pearl", rot=(8, 0, -44)),
        C("rightArm", -5.4, 24.0, -1.2, 1.0, 2.6, 1.0, "pearl", rot=(-10, 0, 8)),
    )
    calcas = [C("body", 0, 9.6, 0, 8.6, 2.6, 4.9, "dark"), C("body", 0, 9.5, -2.5, 2.6, 2.6, 0.4, "accent"), C("body", 0, 11.9, 0, 8.9, 0.7, 5.0, "metal")]
    calcas += par(
        C("rightLeg", -1.9, 5.5, 0, 4.45, 6.5, 4.9, "lac"),
        C("rightLeg", -1.9, 6.2, -2.55, 3.7, 3.8, 0.4, "cloth"),
        C("rightLeg", -1.9, 6.4, 2.55, 3.7, 3.4, 0.4, "cloth"),
        C("rightLeg", -1.9, 5.2, -2.7, 2.4, 2.4, 0.6, "metal", rot=(0, 0, 45)),         # joelheira
        C("rightLeg", -1.9, 5.5, -3.4, 0.9, 0.9, 1.5, "pearl", rot=(25, 0, 0)),         # espinho do joelho
        C("rightLeg", -3.95, 7.0, 0, 0.35, 3.6, 2.0, "stripe"),
    )
    botas = par(
        C("rightLeg", -1.9, 1.9, 0, 4.4, 3.3, 4.8, "lac"),
        C("rightLeg", -1.9, 2.0, -2.55, 3.4, 3.0, 0.4, "cloth"),
        C("rightLeg", -1.9, 0.0, -0.2, 4.4, 2.0, 5.3, "dark"),
        C("rightLeg", -1.9, 4.85, 0, 4.6, 0.6, 5.0, "accent"),
        C("rightLeg", -2.8, 0.0, -3.1, 0.8, 0.8, 1.3, "pearl"),                         # garras
        C("rightLeg", -1.9, 0.0, -3.15, 0.8, 0.8, 1.4, "pearl"),
        C("rightLeg", -1.0, 0.0, -3.1, 0.8, 0.8, 1.3, "pearl"),
        C("rightLeg", -1.9, 1.5, 2.9, 1.3, 3.0, 1.0, "pearl", rot=(25, 0, 0)),          # esporão
    )
    return {"helmet": capacete, "chestplate": peito, "leggings": calcas, "boots": botas}


def cavaleiro():
    """Cavaleiros KNT (tema de booster): elmo fechado de aço com pluma vermelha, peitoral com tabardo claro de cruz preta, capa carmesim nas costas,
    ombreiras em camadas com friso dourado, manoplas, joelheiras e sabatons. Aço, marfim, ouro e carmesim."""
    capacete = [
        C("head", 0, 31.0, 0, 8.7, 1.4, 8.7, "lac"),
        C("head", 0, 29.7, 0, 8.9, 1.4, 8.9, "stripe"),                                # faixa da testa
        C("head", 0, 24.4, 0, 9.0, 5.5, 9.0, "lac"),                                   # casco que desce até o queixo
        C("head", 0, 26.0, -4.7, 8.4, 3.8, 0.7, "lac"),                                # viseira
        C("head", 0, 28.0, -5.0, 6.6, 0.7, 0.3, "dark"),                               # fenda dos olhos
        C("head", 0, 25.0, -5.05, 0.7, 2.6, 0.3, "stripe"),                            # nervura central da viseira
        C("head", -2.2, 25.2, -5.05, 0.35, 1.6, 0.3, "dark"), C("head", 2.2, 25.2, -5.05, 0.35, 1.6, 0.3, "dark"),   # respiradouros
        C("head", -3.0, 25.4, -5.05, 0.35, 1.2, 0.3, "dark"), C("head", 3.0, 25.4, -5.05, 0.35, 1.2, 0.3, "dark"),
        C("head", 0, 24.0, 4.6, 9.4, 1.6, 0.7, "stripe"),                              # nuca
        C("head", 0, 32.2, 0, 1.0, 1.0, 6.4, "metal"),                                 # suporte dourado da pluma
        C("head", 0, 33.0, 2.6, 1.0, 3.4, 1.8, "hair", rot=(-12, 0, 0)),               # pluma
        C("head", 0, 33.0, 0.7, 1.0, 4.0, 1.8, "hair"),
        C("head", 0, 32.9, -1.0, 1.0, 3.4, 1.8, "hair", rot=(8, 0, 0)),
        C("head", 0, 32.6, -2.5, 0.9, 2.4, 1.5, "hair", rot=(18, 0, 0)),
        C("head", 0, 32.8, 4.1, 0.9, 2.8, 1.5, "hair", rot=(-24, 0, 0)),
        C("head", 0, 32.2, 5.4, 0.8, 2.0, 1.3, "hair", rot=(-40, 0, 0)),
    ]
    capacete += par(
        C("head", -4.75, 25.4, -0.4, 0.7, 4.6, 6.8, "lac"),                            # laterais com rebites
        C("head", -4.95, 29.0, -0.4, 0.4, 0.8, 7.4, "metal"),                          # friso dourado
        C("head", -4.95, 25.0, 2.2, 0.4, 0.8, 0.8, "metal"),
        C("head", -4.95, 27.0, 2.2, 0.4, 0.8, 0.8, "metal"),
    )
    peito = [
        C("body", 0, 12.0, 0, 8.7, 11.9, 4.8, "lac"),
        C("body", 0, 11.2, -2.6, 6.6, 12.0, 0.4, "cloth"),                             # tabardo claro
        C("body", 0, 12.0, -2.96, 1.3, 9.4, 0.3, "dark"),                              # cruz preta (haste)
        C("body", 0, 17.4, -2.96, 5.6, 1.4, 0.3, "dark"),                              # cruz preta (braço)
        C("body", -3.15, 11.4, -2.95, 0.3, 11.2, 0.3, "metal"), C("body", 3.15, 11.4, -2.95, 0.3, 11.2, 0.3, "metal"),   # frisos dourados do tabardo
        C("body", 0, 11.9, 0, 9.0, 1.1, 5.0, "dark"),                                  # cinto
        C("body", 0, 11.9, -2.75, 1.8, 1.1, 0.5, "metal"),                             # fivela
        C("body", 0, 22.4, 0, 9.0, 1.6, 5.3, "lac"),                                   # gola de aço
        C("body", 0, 23.2, 0, 9.2, 0.5, 5.5, "metal"),
        C("body", 0, 13.0, 2.65, 7.4, 8.6, 0.4, "stripe"),                             # costas de aço
        C("body", 0, 21.2, 3.2, 9.6, 1.8, 1.1, "cloth2"),                              # gola da capa
        C("body", 0, 11.0, 3.4, 8.6, 11.0, 0.5, "cloth2"),                             # capa (parte de cima)
        C("body", 0, 3.4, 3.9, 8.8, 8.0, 0.5, "cloth2", rot=(-5, 0, 0)),               # capa (parte de baixo, abre um pouco)
        C("body", 0, 3.4, 4.35, 8.8, 0.6, 0.5, "metal", rot=(-5, 0, 0)),               # barra dourada
        C("body", -2.0, 4.0, 4.3, 0.5, 7.4, 0.4, "accent", rot=(-5, 0, 0)), C("body", 2.0, 4.0, 4.3, 0.5, 7.4, 0.4, "accent", rot=(-5, 0, 0)),   # dobras
        C("body", 0, 12.0, 3.95, 0.5, 9.4, 0.4, "accent"),
    ]
    peito += par(
        C("rightArm", -6.0, 12.4, 0, 4.45, 11.0, 4.9, "stripe"),                       # manga de malha
        C("rightArm", -6.0, 12.2, 0, 4.75, 4.2, 5.2, "lac"),                           # manopla
        C("rightArm", -6.0, 16.6, 0, 4.7, 0.5, 5.1, "metal"),
        C("rightArm", -6.2, 21.6, 0, 5.1, 1.1, 5.7, "lac"),                            # ombreira em camadas
        C("rightArm", -6.4, 20.4, 0, 4.8, 1.2, 5.6, "lac"),
        C("rightArm", -6.5, 22.7, 0, 4.7, 0.7, 5.3, "metal"),
        C("rightArm", -6.3, 23.1, 0, 1.2, 0.9, 1.2, "accent"),                         # rubi
    )
    calcas = [C("body", 0, 9.6, 0, 8.6, 2.6, 4.9, "dark"), C("body", 0, 11.9, 0, 8.9, 0.7, 5.0, "metal"),
              C("body", 0, 6.3, -2.85, 6.2, 5.9, 0.5, "cloth"), C("body", 0, 6.3, 2.75, 6.2, 5.9, 0.5, "cloth"),               # abas do tabardo
              C("body", 0, 6.6, -3.3, 0.9, 4.6, 0.3, "dark"), C("body", 0, 8.9, -3.3, 3.0, 0.9, 0.3, "dark"),
              C("body", -3.05, 6.3, -3.3, 0.3, 5.9, 0.3, "metal"), C("body", 3.05, 6.3, -3.3, 0.3, 5.9, 0.3, "metal")]
    calcas += par(
        C("rightLeg", -1.9, 5.5, 0, 4.45, 6.5, 4.9, "lac"),
        C("rightLeg", -1.9, 6.2, -2.55, 3.7, 3.8, 0.4, "stripe"),
        C("rightLeg", -1.9, 5.2, -2.7, 2.6, 2.6, 0.7, "metal"),                        # joelheira dourada
        C("rightLeg", -1.9, 5.5, -3.1, 1.4, 1.4, 0.4, "lac"),
        C("rightLeg", -3.95, 7.0, 0, 0.35, 3.6, 2.0, "metal"),
    )
    botas = par(
        C("rightLeg", -1.9, 1.9, 0, 4.4, 3.3, 4.8, "lac"),
        C("rightLeg", -1.9, 2.0, -2.55, 3.4, 3.0, 0.4, "stripe"),
        C("rightLeg", -1.9, 0.0, -0.2, 4.4, 2.0, 5.3, "stripe"),
        C("rightLeg", -1.9, 4.85, 0, 4.6, 0.6, 5.0, "metal"),
        C("rightLeg", -1.9, 0.0, -3.4, 2.8, 1.5, 1.6, "lac"),                          # bico do sabaton
        C("rightLeg", -1.9, 1.4, 2.9, 1.0, 1.0, 1.0, "metal"),                         # esporão
    )
    return {"helmet": capacete, "chestplate": peito, "leggings": calcas, "boots": botas}


# ----------------------------------------------------------------------------- Booster: MikuDayo
def miku():
    """Fones, tranças de cabelo azul-turquesa, gravata, saia pregueada, meias listradas e botas com cano."""
    # Cabelo em volume de verdade (calota, franja em degraus, mechas do rosto e nuca), fones de ouvido bem à vista e as duas maria-chiquinhas
    # presas por laços no alto da cabeça, caindo para trás e para fora em segmentos encadeados (cada um encaixa 0,3 no de cima).
    capacete = [
        C("head", 0, 31.95, 0.1, 8.9, 1.1, 9.0, "hair"),                                      # calota (acima do crânio)
        C("head", 0, 30.4, -4.5, 8.7, 1.8, 0.6, "hair"),                                      # franja: linha de cima
        C("head", -2.9, 28.7, -4.58, 2.9, 2.2, 0.55, "hair"),                                 # mechas da franja, em degraus
        C("head", 0.1, 28.3, -4.62, 3.0, 2.6, 0.55, "hair"),
        C("head", 2.9, 28.9, -4.56, 2.7, 2.0, 0.55, "hair"),
        C("head", 0, 28.0, 4.5, 9.0, 4.4, 0.8, "hair"),                                       # nuca
        C("head", 0, 24.6, 4.62, 7.2, 3.6, 0.55, "hair"),                                     # pontas da nuca
        C("head", 0, 33.0, -0.1, 6.4, 0.6, 1.2, "dark"),                                      # arco dos fones (topo)
    ]
    capacete += par(
        C("head", -4.6, 28.0, 0.4, 0.75, 3.9, 8.3, "hair"),                                   # lateral, acima da orelha
        C("head", -4.55, 24.7, -3.1, 0.7, 4.0, 1.5, "hair"),                                  # mecha do rosto
        C("head", -4.85, 29.3, -0.2, 0.55, 3.8, 1.2, "dark"),                                 # haste do fone (sobe do copo até o arco)
        C("head", -3.6, 32.7, -0.1, 2.6, 0.55, 1.2, "dark"),                                  # arco, trecho inclinado
        C("head", -5.2, 25.6, 0.2, 1.4, 3.4, 3.6, "dark"),                                    # copo do fone
        C("head", -5.95, 26.2, 0.2, 0.3, 2.2, 2.4, "gem"),                                    # luz turquesa do fone
        C("head", -5.35, 25.2, 0.2, 1.2, 0.5, 3.0, "metal"),                                  # aro do copo
        C("head", -5.0, 30.9, 2.1, 1.4, 1.6, 1.6, "accent"),                                  # laço da maria-chiquinha
        # maria-chiquinha: 4 segmentos que afinam e se afastam do corpo (x e z crescem aos poucos)
        C("head", -5.8, 25.3, 3.1, 2.8, 5.9, 2.8, "hair"),
        C("head", -6.0, 19.7, 3.9, 2.4, 5.9, 2.4, "hair"),
        C("head", -6.2, 14.1, 4.5, 2.0, 5.9, 2.0, "hair"),
        C("head", -6.3, 9.6, 4.9, 1.5, 4.8, 1.5, "stripe"),
    )
    peito = [
        C("body", 0, 12.0, 0, 8.7, 11.9, 4.8, "cloth2"),
        C("body", 0, 20.0, -2.5, 7.0, 3.6, 0.4, "pearl"),                                     # blusa
        C("body", 0, 15.0, -2.6, 1.8, 6.4, 0.35, "gem"),                                      # gravata
        C("body", 0, 15.0, -2.65, 1.0, 1.6, 0.4, "accent"),
        C("body", 0, 22.5, 0, 9.0, 1.5, 5.3, "cloth2"),                                       # colarinho
        C("body", 0, 22.55, -2.7, 1.2, 1.5, 0.3, "gem"),
        C("body", 0, 12.4, 0, 9.1, 0.9, 5.3, "stripe"),                                       # cinto de listras
        C("body", 0, 13.0, 2.5, 7.8, 9.4, 0.4, "cloth2"),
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


# ----------------------------------------------------------------------------- Booster: Bocchi (sugestão do TrsKev)
def bocchi():
    """Hitori Gotoh: cabelo rosa longo com franja, ahoge e presilhas azul e amarela; jaqueta esportiva rosa de listras brancas, alça de guitarra;
    saia preta pregueada; meias brancas e mocassins marrons. Só o que é da personagem (sem enfeites inventados)."""
    capacete = [
        C("head", 0, 31.95, 0.1, 8.9, 1.1, 9.0, "hair"),
        C("head", 0, 30.4, -4.5, 8.7, 1.8, 0.6, "hair"),
        C("head", -3.0, 28.9, -4.58, 2.7, 1.9, 0.55, "hair"),
        C("head", 3.0, 28.9, -4.58, 2.7, 1.9, 0.55, "hair"),
        C("head", -1.5, 27.4, -4.64, 0.9, 3.2, 0.5, "hair"),
        C("head", 1.5, 27.4, -4.64, 0.9, 3.2, 0.5, "hair"),
        C("head", 0, 28.0, 4.5, 9.0, 4.4, 0.8, "hair"),
        C("head", 0, 19.0, 4.65, 8.8, 9.2, 0.85, "hair"),
        C("head", -2.2, 14.6, 4.7, 3.4, 4.6, 0.8, "hair"),
        C("head", 2.4, 15.0, 4.7, 3.2, 4.2, 0.8, "hair"),
        C("head", 0, 13.4, 4.72, 1.8, 2.2, 0.7, "hair"),
        C("head", -1.2, 33.0, -0.4, 0.6, 1.3, 0.6, "hair"),
        C("head", -1.6, 34.2, -0.4, 1.4, 0.6, 0.6, "hair"),
        C("head", -2.5, 33.6, -0.4, 0.6, 1.2, 0.6, "hair"),
        C("head", -3.0, 14.5, 5.2, 0.5, 9.5, 0.25, "fur"),                                    # fios claros no cabelo das costas
        C("head", -1.0, 12.8, 5.2, 0.45, 11.5, 0.25, "fur"),
        C("head", 1.2, 13.6, 5.2, 0.5, 10.2, 0.25, "fur"),
        C("head", 3.1, 15.4, 5.2, 0.45, 8.5, 0.25, "fur"),
        C("head", -3.6, 24.2, -3.1, 1.6, 0.8, 0.6, "hair"),
        C("head", 3.6, 24.2, -3.1, 1.6, 0.8, 0.6, "hair"),
        C("head", -3.5, 15.4, -3.0, 1.4, 8.8, 0.4, "hair"),
        C("head", 3.5, 15.4, -3.0, 1.4, 8.8, 0.4, "hair"),
        C("head", -3.5, 13.8, -3.0, 0.9, 1.8, 0.4, "hair"),
        C("head", 3.5, 13.8, -3.0, 0.9, 1.8, 0.4, "hair"),
    ]
    capacete += [
        C("head", -4.95, 29.5, -2.6, 0.6, 1.7, 1.7, "gem", rot=(45, 0, 0)),
        C("head", -4.95, 27.7, -2.4, 0.6, 1.3, 1.3, "accent", rot=(45, 0, 0)),
    ]
    capacete += par(
        C("head", -4.6, 27.6, 0.4, 0.75, 4.6, 8.3, "hair"),
        C("head", -4.55, 24.2, -2.9, 0.7, 4.6, 1.6, "hair"),
    )
    peito = [
        C("body", 0, 12.0, 0, 8.7, 11.9, 4.8, "cloth"),
        C("body", 0, 12.1, 0, 8.95, 1.2, 4.95, "stripe"),
        C("body", 0, 12.3, -2.7, 0.55, 10.4, 0.3, "metal"),
        C("body", 0.5, 18.4, -2.82, 0.9, 1.5, 0.25, "pearl"),
        C("body", 0, 22.5, 0, 8.9, 1.6, 5.0, "cloth"),
        C("body", 0, 23.95, 0, 9.0, 0.4, 5.1, "pearl"),
        C("body", 0, 14.0, -2.95, 1.3, 9.4, 0.25, "dark", rot=(0, 0, 32), pivo=(0, 18.5, -2.95)),
        C("body", 0, 14.0, 2.95, 1.3, 9.4, 0.25, "dark", rot=(0, 0, -32), pivo=(0, 18.5, 2.95)),
        C("body", 2.3, 19.4, -2.9, 1.7, 1.7, 0.25, "accent", rot=(0, 0, 45)),
        C("body", 0, 13.6, 0, 9.0, 0.25, 5.0, "pearl"),
        C("body", -4.45, 13.0, 0, 0.3, 9.4, 1.3, "pearl"),
        C("body", 4.45, 13.0, 0, 0.3, 9.4, 1.3, "pearl"),
    ]
    peito += par(
        C("rightArm", -6.0, 12.4, 0, 4.35, 11.0, 4.75, "cloth"),
        C("rightArm", -6.0, 12.15, 0, 4.55, 1.2, 4.95, "stripe"),
        C("rightArm", -6.0, 14.6, 0, 4.5, 0.25, 4.9, "pearl"),
        C("rightArm", -8.5, 13.6, 0, 0.3, 9.6, 1.5, "pearl"),
        C("rightArm", -6.1, 23.45, 0, 1.3, 0.35, 4.9, "pearl"),
        C("rightArm", -6.2, 22.3, 0, 4.55, 0.9, 5.0, "cloth"),
    )
    calcas = [
        C("body", 0, 8.4, 0, 8.9, 4.2, 5.1, "cloth2"),
        C("body", 0, 8.35, 0, 9.0, 0.5, 5.2, "dark"),
        C("body", -2.9, 8.5, -2.7, 1.1, 3.9, 0.25, "dark"),
        C("body", 0, 8.5, -2.7, 1.1, 3.9, 0.25, "dark"),
        C("body", 2.9, 8.5, -2.7, 1.1, 3.9, 0.25, "dark"),
        C("body", -2.9, 8.5, 2.7, 1.1, 3.9, 0.25, "dark"),
        C("body", 0, 8.5, 2.7, 1.1, 3.9, 0.25, "dark"),
        C("body", 2.9, 8.5, 2.7, 1.1, 3.9, 0.25, "dark"),
        C("body", 0, 12.2, 0, 8.9, 0.7, 4.95, "dark"),
    ]
    botas = par(
        C("rightLeg", -1.9, 2.7, 0, 4.45, 3.6, 4.85, "pearl"),
        C("rightLeg", -1.9, 5.4, 0, 4.75, 1.4, 5.15, "pearl"),
        C("rightLeg", -1.9, 0.5, -0.1, 4.55, 2.4, 5.35, "lac"),
        C("rightLeg", -1.9, 0.5, -2.85, 3.7, 1.6, 0.6, "lac"),
        C("rightLeg", -1.9, 0.0, -0.1, 4.65, 0.55, 5.55, "dark"),
        C("rightLeg", -1.9, 2.45, -0.6, 4.7, 0.5, 1.4, "dark"),
    )
    return {"helmet": capacete, "chestplate": peito, "leggings": calcas, "boots": botas}


# ----------------------------------------------------------------------------- longe da pele do jogador
# A pele do jogador tem uma SEGUNDA camada (jaqueta, mangas, calças e chapéu) 0,25 maior que o corpo (corpo 8,5; membros 4,5; cabeça 8,5).
# Peça de armadura que fique dentro ou no mesmo plano dessa camada "pisca" (z-fighting) com o personagem. Aqui toda casca é alargada
# para passar essa camada com folga (>= 0,15 de cada lado), sem inflar a peça: só os cubos que já eram do tamanho de uma casca crescem.
CENTRO_X = {"rightArm": -6.0, "leftArm": 6.0, "rightLeg": -1.9, "leftLeg": 1.9}
ALARGAR_MEMBRO = 1.04   # era 1.12: os exemplos passam só ~0,05 a 0,1 da camada de pele (mangas 4,5)
ALARGAR_CORPO = 1.0     # era 1.03: o corpo (8,7) já passa 0,1 de cada lado da camada do tronco (8,5)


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
# (de ossos e peças diferentes, GIRADOS OU NÃO: cristais, caudas, fones) e contra a pele do jogador (corpo e a segunda camada, em repouso).
# A conferência é feita de verdade em 3D (caixas orientadas): cada face é amostrada e comparada com as faces paralelas de outros cubos.
# O cubo menor da dupla é empurrado para fora (0,1 além do plano do outro) até não sobrar nenhuma briga.
import numpy as np  # noqa: E402

from armaduras_motor import rotacao  # noqa: E402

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
_GRADE = [(u, v) for u in np.linspace(0.08, 0.92, 9) for v in np.linspace(0.08, 0.92, 9)]


def _obb(c):
    """(centro no mundo, matriz R local→mundo, meio-tamanho)."""
    o, sz = np.array(c["o"], float), np.array(c["s"], float)
    centro_local = o + sz / 2
    if c.get("r"):
        piv = np.array(c["p"], float) if c.get("p") else centro_local
        R = rotacao(c["r"])
        return R @ (centro_local - piv) + piv, R, sz / 2
    return centro_local, np.eye(3), sz / 2


def _pele_obb(lo, hi):
    lo, hi = np.array(lo, float), np.array(hi, float)
    return (lo + hi) / 2, np.eye(3), (hi - lo) / 2


def _briga_obb(A, B):
    """(eixo local de A, lado) da primeira face de A que briga com uma face paralela de B, ou None. lado 0 = face de menor coordenada local."""
    ca, Ra, ha = A
    cb, Rb, hb = B
    if np.linalg.norm(ca - cb) > np.linalg.norm(ha) + np.linalg.norm(hb) + 0.2:
        return None  # longe demais para dividir plano
    for eixo in range(3):
        for lado in (0, 1):
            sinal = 1.0 if lado else -1.0
            n = Ra[:, eixo] * sinal
            # face de B com a mesma direção (normal para o mesmo lado) e plano quase igual
            for ej in range(3):
                for sj in (-1.0, 1.0):
                    nb = Rb[:, ej] * sj
                    if float(n @ nb) < 0.995:
                        continue
                    plano_a = float(n @ (ca + n * ha[eixo]))
                    plano_b = float(nb @ (cb + nb * hb[ej]))
                    if abs(plano_a - plano_b) >= TOLERANCIA:
                        continue
                    e1, e2 = [k for k in range(3) if k != eixo]
                    if ej == eixo and np.allclose(Ra, Rb, atol=1e-6):
                        # caixas com a mesma orientação: sobreposição exata dos intervalos nos dois eixos do plano (amostrar perderia faixas finas)
                        d = cb - ca
                        if all((ha[k] + hb[k]) - abs(float(d @ Ra[:, k])) > 0.05 for k in (e1, e2)):
                            return eixo, lado, plano_b
                        continue
                    # orientações diferentes: amostra a face de A e vê quantos pontos caem dentro da face de B
                    base = ca + n * ha[eixo]
                    batidas = 0
                    for u, v in _GRADE:
                        pt = base + Ra[:, e1] * ((u * 2 - 1) * ha[e1]) + Ra[:, e2] * ((v * 2 - 1) * ha[e2])
                        loc = Rb.T @ (pt - cb)
                        f1, f2 = [k for k in range(3) if k != ej]
                        if abs(loc[f1]) <= hb[f1] and abs(loc[f2]) <= hb[f2]:
                            batidas += 1
                    if batidas >= 4:
                        return eixo, lado, plano_b
    return None


def _empurrar(c, eixo, lado, plano_b, para_dentro=False):
    """Leva a face (eixo local, lado) do cubo para 0,1 além do plano `plano_b` (medido ao longo da normal da face), crescendo o cubo.
    Com `para_dentro`, ao contrário: recua a face 0,1 para trás do plano (usado para desfazer empurrões que se perseguem)."""
    cen, R, h = _obb(c)
    sinal = 1.0 if lado else -1.0
    n = R[:, eixo] * sinal
    plano_a = float(n @ (cen + n * h[eixo]))
    cresce = (plano_b - plano_a) + EMPURRAO  # quanto a face tem de andar para fora
    cresce = max(cresce, 0.03)
    if para_dentro:
        cresce = (plano_b - plano_a) - EMPURRAO  # negativo: a face fica 0,1 atrás do plano do outro
    o, sz = list(c["o"]), list(c["s"])
    if c.get("r") and not c.get("p"):
        c["p"] = tuple(o[i] + sz[i] / 2 for i in range(3))  # o pivô não pode andar junto com o cubo
    if lado == 0:
        o[eixo] -= cresce
    sz[eixo] += cresce
    c["o"], c["s"] = tuple(o), tuple(sz)


def sem_brigas(pecas):
    cubos = [c for lista in pecas.values() for c in lista]
    pele = [_pele_obb(lo, hi) for lo, hi in PELE_JOGADOR]
    for _ in range(80):
        achou = False
        obbs = [_obb(c) for c in cubos]
        for i, a in enumerate(cubos):
            A = obbs[i]
            for P in pele:
                b = _briga_obb(A, P)
                if b:
                    eixo, lado, plano = b
                    # contra a pele: sempre o cubo da armadura é que sai
                    _empurrar(a, eixo, lado, plano)
                    achou = True
                    A = _obb(a)
                    obbs[i] = A
            for j in range(i + 1, len(cubos)):
                bcubo = cubos[j]
                B = obbs[j]
                b = _briga_obb(A, B)
                if not b:
                    continue
                eixo, lado, plano = b
                vol = lambda c: c["s"][0] * c["s"][1] * c["s"][2]  # noqa: E731
                if vol(a) <= vol(bcubo):
                    _empurrar(a, eixo, lado, plano)
                    A = _obb(a)
                    obbs[i] = A
                else:
                    b2 = _briga_obb(B, A)
                    if b2:
                        _empurrar(bcubo, *b2)
                        obbs[j] = _obb(bcubo)
                achou = True
        if not achou:
            break
    # sobra de empurrões que se perseguem: recua a face do cubo menor para trás do plano do outro
    for _ in range(10):
        obbs = [_obb(c) for c in cubos]
        feito = False
        for i, a in enumerate(cubos):
            for j in range(i + 1, len(cubos)):
                b = _briga_obb(obbs[i], obbs[j])
                if not b:
                    continue
                menor, A, B = (a, obbs[i], obbs[j]) if a["s"][0] * a["s"][1] * a["s"][2] <= cubos[j]["s"][0] * cubos[j]["s"][1] * cubos[j]["s"][2] else (cubos[j], obbs[j], obbs[i])
                r = _briga_obb(A, B)
                if r:
                    _empurrar(menor, r[0], r[1], r[2], para_dentro=True)
                    feito = True
                    obbs = [_obb(c) for c in cubos]
        if not feito:
            break
    return pecas


# Armadura "inchada" (pedido do dono, de novo): as cascas eram 8,96 x 4,8 (tronco), 4,98 x 5,0 (membros) e os detalhes saíam até 6,0 de fundo,
# bem mais que nos addons de exemplo (tronco 8,67 x 4,6; membros 4,6 x 4,6). Aqui, ANTES do alargamento e da conferência de brigas:
#   * a casca de tronco e de membros fica com 4,68 de fundo (a camada de pele tem 4,5: sobra 0,09 de cada lado, mais que a TOLERANCIA);
#   * o que passa da casca em profundidade encolhe pela metade (FATOR_RELEVO);
#   * os detalhes de frente e de costas do tronco chegam mais perto da casca.
# As constantes ALARGAR_* acima completam (largura de tronco 8,7 e de membro 4,63).
FUNDO_CASCA = 4.68
FATOR_RELEVO = 0.5
RELEVO_TRONCO = 0.6


def afinar_tudo(pecas):
    for lista in pecas.values():
        for c in lista:
            if c["r"] or c["b"] not in ("body", "rightArm", "leftArm", "rightLeg", "leftLeg"):
                continue
            ox, oy, oz = c["o"]
            w, h, d = c["s"]
            cx, cz = ox + w / 2, oz + d / 2
            if 4.75 <= d <= 5.05:
                d = FUNDO_CASCA
            elif d > 5.05:
                d = FUNDO_CASCA + (d - 4.9) * FATOR_RELEVO
            elif c["b"] == "body" and d <= 1.0 and 2.45 <= abs(cz) <= 3.1:
                cz = (1 if cz > 0 else -1) * (2.3 + (abs(cz) - 2.3) * RELEVO_TRONCO)
            c["o"], c["s"] = (cx - w / 2, oy, cz - d / 2), (w, h, d)
    return pecas


def acabar(pecas):
    """Afina cascas e relevos, alarga o mínimo (longe da pele) e tira toda briga de faces."""
    return sem_brigas(longe_da_pele(afinar_tudo(pecas)))


TEMAS = {
    "kitsune": {"cubos": lambda: acabar(kitsune(False)), "forma": "raposa"},
    "caudas": {"cubos": lambda: acabar(kitsune(True)), "forma": "raposa"},
    "cristal": {"cubos": lambda: acabar(cristal()), "forma": "gema"},
    "mikudayo": {"cubos": lambda: acabar(miku()), "forma": "gema"},
    "bocchi": {"cubos": lambda: acabar(bocchi()), "forma": "nota"},
    "dragao": {"cubos": lambda: acabar(dragao()), "forma": "dragao"},
    "cavaleiro": {"cubos": lambda: acabar(cavaleiro()), "forma": "cruz"},
}
