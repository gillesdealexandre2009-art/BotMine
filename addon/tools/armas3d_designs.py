"""Os desenhos das armas 3D: 6 tipos (espada, machado, picareta, pá, enxada, lança) x 5 temas (Kitsune, Nove Caudas, Cristal, MikuDayo, Bocchi).

Convenção (ver armas3d_base.py): cabo a partir de y = 10, a ponta da arma sobe em +y; espessura em x, largura em z (gume em +z, dorso em -z).
Cada tipo tem uma silhueta própria; o tema troca materiais, a guarda/cabeça e os enfeites (`orn_*`). Tamanhos pensados para ficarem naturais
na mão: espada de 10 a ~29, ferramentas de 10 a ~28 e lança de 10 a ~33 (a animação usa escala 1,0 e 0,9 para a lança).
"""
from __future__ import annotations

from armas3d_base import K

TEMAS = ("kitsune", "caudas", "cristal", "mikudayo", "bocchi", "cavaleiro")
TIPOS = ("sword", "axe", "pickaxe", "shovel", "hoe", "spear")

# materiais de cada tema: lamina, fio (gume), dorso, cabo (núcleo), trama, metal, acento, pano, gema, brilho
ESTILO = {
    "kitsune":  dict(lamina="blade", fio="edge", dorso="metal", nucleo="dark", trama="wrap", metal="metal", acento="accent", pano="cloth", gema="gem", brilho="glow"),
    "caudas":   dict(lamina="blade", fio="edge", dorso="metal", nucleo="dark", trama="wrap", metal="metal", acento="cloth", pano="cloth", gema="gem", brilho="glow"),
    "cristal":  dict(lamina="gem", fio="edge", dorso="metal", nucleo="dark", trama="wrap", metal="metal", acento="accent", pano="cloth", gema="gem", brilho="glow"),
    "mikudayo": dict(lamina="blade", fio="edge", dorso="dark", nucleo="dark", trama="wrap", metal="metal", acento="accent", pano="cloth", gema="gem", brilho="glow"),
    "bocchi":   dict(lamina="blade", fio="edge", dorso="pearl", nucleo="dark", trama="wrap", metal="metal", acento="accent", pano="cloth", gema="gem", brilho="glow"),
    "cavaleiro": dict(lamina="blade", fio="edge", dorso="stripe", nucleo="dark", trama="wrap", metal="metal", acento="accent", pano="cloth2", gema="gem", brilho="glow"),
}


# ----------------------------------------------------------------------------- enfeites por tema
def orn_pomo(tema, E, x=0.0, y=10.0, z=0.0):
    """Enfeite pendurado no fim do cabo (y de `y` para baixo)."""
    c = []
    if tema == "kitsune":
        c += [K(x + 0.85, y - 0.2, z, 0.25, 0.5, 0.5, E["pano"]), K(x + 1.0, y - 1.9, z + 0.1, 0.2, 1.7, 0.45, E["pano"], rot=(0, 0, -10), pivo=(x + 1.0, y - 0.2, z + 0.1)),
              K(x + 1.1, y - 2.9, z + 0.2, 0.3, 1.2, 0.8, E["acento"], rot=(0, 0, -10), pivo=(x + 1.0, y - 0.2, z + 0.1))]
    elif tema == "caudas":
        for i, (dz, ang, comp) in enumerate(((-0.7, 18, 2.4), (0.0, 0, 2.9), (0.7, -18, 2.4))):
            c += [K(x + 0.3, y - comp - 0.1, z + dz, 0.6, comp, 0.6, "fur", rot=(0, 0, ang), pivo=(x + 0.3, y - 0.1, z + dz)),
                  K(x + 0.3, y - comp - 0.5, z + dz, 0.55, 0.5, 0.55, "pearl", rot=(0, 0, ang), pivo=(x + 0.3, y - 0.1, z + dz))]
    elif tema == "cristal":
        c += [K(x + 0.1, y - 2.2, z, 0.9, 2.2, 0.9, "gem", rot=(0, 0, 8), pivo=(x + 0.1, y - 0.1, z)), K(x - 0.5, y - 1.5, z + 0.2, 0.6, 1.4, 0.6, "gem", rot=(0, 0, -18), pivo=(x - 0.3, y - 0.1, z))]
    elif tema == "mikudayo":
        for dz, ang in ((-0.6, 8), (0.6, -8)):
            c += [K(x + 0.8, y - 2.4, z + dz, 0.5, 2.6, 0.7, "hair", rot=(ang, 0, -14), pivo=(x + 0.4, y - 0.1, z + dz)), K(x + 1.4, y - 4.8, z + dz * 1.4, 0.4, 2.4, 0.55, "stripe", rot=(ang, 0, -20), pivo=(x + 0.4, y - 0.1, z + dz))]
    elif tema == "bocchi":
        c += [K(x + 0.7, y - 0.6, z - 0.4, 0.4, 1.3, 1.3, "gem", rot=(45, 0, 0)), K(x + 0.7, y - 1.7, z + 0.5, 0.4, 1.0, 1.0, "accent", rot=(45, 0, 0))]
    elif tema == "cavaleiro":  # pomo em roda de ouro com rubi dos dois lados e uma borla carmesim
        c += [K(x, y - 1.1, z, 1.7, 1.1, 1.7, "metal"), K(x + 0.9, y - 0.9, z, 0.2, 0.6, 0.6, "accent"), K(x - 0.9, y - 0.9, z, 0.2, 0.6, 0.6, "accent"),
              K(x + 0.1, y - 2.5, z + 0.1, 0.5, 1.4, 0.6, "cloth2"), K(x + 0.1, y - 3.4, z + 0.1, 0.7, 0.9, 0.8, "metal")]
    return c


def orn_cabeca(tema, E, x, y, z, escala=1.0):
    """Enfeite junto da cabeça da arma (colarinho), ao redor de (x, y, z)."""
    c = []
    s = escala
    if tema == "kitsune":
        c += [K(x, y + 0.2, z - 0.6 * s, 0.9, 1.3 * s, 0.7, "metal", rot=(0, 0, 0)), K(x, y + 1.1, z - 0.6 * s, 0.7, 0.6, 0.45, "metal"), K(x, y + 0.55, z - 0.62 * s, 0.4, 0.5, 0.25, E["acento"]),
              K(x, y + 0.2, z + 0.6 * s, 0.9, 1.3 * s, 0.7, "metal"), K(x, y + 1.1, z + 0.6 * s, 0.7, 0.6, 0.45, "metal"), K(x, y + 0.55, z + 0.62 * s, 0.4, 0.5, 0.25, E["acento"])]
    elif tema == "caudas":
        for dz in (-0.8, 0.0, 0.8):
            c += [K(x, y - 0.2, z + dz * s, 0.7, 2.0 * s, 0.6, "fur", rot=(0, 0, 0)), K(x, y - 0.5, z + dz * s, 0.55, 0.6, 0.5, "pearl")]
        c += [K(x, y + 0.6, z, 1.3, 0.35, 2.4 * s, "metal")]
    elif tema == "cristal":
        c += [K(x, y + 0.1, z - 0.9 * s, 0.8, 1.9 * s, 0.7, "gem", rot=(22, 0, 0)), K(x, y + 0.1, z + 0.9 * s, 0.8, 1.9 * s, 0.7, "gem", rot=(-22, 0, 0)), K(x, y + 0.3, z, 0.9, 2.4 * s, 0.8, "gem")]
    elif tema == "mikudayo":
        c += [K(x, y - 0.1, z, 1.7, 0.9, 1.9 * s, "dark"), K(x + 0.78, y + 0.02, z, 0.18, 0.65, 1.4 * s, "glow"), K(x - 0.78, y + 0.02, z, 0.18, 0.65, 1.4 * s, "glow"),
              K(x, y + 0.85, z, 1.2, 0.4, 1.5 * s, "metal")]
    elif tema == "bocchi":
        c += [K(x, y + 0.1, z, 0.9, 2.2 * s, 2.2 * s, "accent", rot=(45, 0, 0)), K(x, y + 0.5, z, 0.5, 1.2 * s, 1.2 * s, "gem", rot=(45, 0, 0))]
    elif tema == "cavaleiro":  # colar de ouro com uma plaquinha de rubi e um estandarte carmesim curto
        c += [K(x, y + 0.1, z - 0.7 * s, 0.9, 1.0, 0.7, "metal"), K(x, y + 0.1, z + 0.7 * s, 0.9, 1.0, 0.7, "metal"), K(x, y + 0.6, z, 1.1, 0.4, 1.7 * s, "metal"),
              K(x, y + 0.2, z, 0.5, 0.6, 0.6, "accent"), K(x + 0.6, y - 1.8, z, 0.3, 2.0, 0.9 * s, "cloth2")]
    return c


def cabo(E, y0, y1, trama_a=None, aneis=5, espessura=1.0):
    """Cabo: núcleo escuro com anéis de trama e capa de metal na ponta de baixo."""
    c = [K(0, y0, 0, espessura, y1 - y0, 1.2, E["nucleo"]), K(0, y0 - 0.5, 0, 1.5, 0.7, 1.8, E["metal"]), K(0, y0 - 0.9, 0, 1.0, 0.45, 1.3, E["acento"])]
    passo = (y1 - y0 - 1.2) / max(1, aneis)
    for i in range(aneis):
        c.append(K(0, y0 + 0.5 + i * passo, 0, espessura + 0.35, passo * 0.62, 1.55, E["trama"]))
    return c


# ----------------------------------------------------------------------------- espada
def lamina(E, y0, comprimento, w0, w1, espessura=0.9, segmentos=4, ponta=True, vale=True, mat=None, fio=None):
    """Lâmina que afina de w0 (perto da guarda) a w1: segmentos com gume (+z), dorso (-z), vale e ponta em degraus."""
    mat = mat or E["lamina"]
    fio = fio or E["fio"]
    cubos = []
    seg = comprimento / segmentos
    for i in range(segmentos):
        w = w0 + (w1 - w0) * (i + 0.5) / segmentos
        y = y0 + i * seg
        cubos.append(K(0, y, 0, espessura, seg + 0.02, w, mat))
        cubos.append(K(0, y, w / 2 - 0.2, espessura * 0.55, seg + 0.02, 0.34, fio))
        cubos.append(K(0, y, -w / 2 + 0.22, espessura + 0.2, seg + 0.02, 0.44, E["dorso"]))
        if vale:
            for lado in (1, -1):
                cubos.append(K(lado * (espessura / 2 + 0.03), y + 0.15, -0.05, 0.1, seg - 0.1, 0.3, "dark"))
    if ponta:
        yt = y0 + comprimento
        cubos += [
            K(0, yt, 0.12, espessura * 0.9, 1.0, w1 * 0.92, mat), K(0, yt, w1 / 2 - 0.3, espessura * 0.5, 1.0, 0.34, fio),
            K(0, yt + 1.0, 0.25, espessura * 0.8, 0.9, w1 * 0.7, mat), K(0, yt + 1.0, w1 / 2 - 0.45, espessura * 0.45, 0.9, 0.3, fio),
            K(0, yt + 1.9, 0.35, espessura * 0.7, 0.7, w1 * 0.45, mat), K(0, yt + 2.6, 0.45, espessura * 0.55, 0.45, w1 * 0.25, fio),
        ]
    return cubos


# ----------------------------------------------------------------------------- MikuDayo: espada-alho-poró
def espada_alho_poro():
    """A espada da Miku é o alho-poró dela: raízes brancas no pomo, caule branco em camadas como cabo, e folhas verdes (uma central e duas
    inclinadas) como lâmina, com a nervura clara no meio e a ponta curvada."""
    c = []
    for dx, dz, ang in ((0.0, 0.0, 0), (0.35, 0.3, 14), (-0.35, -0.3, -14), (0.2, -0.35, -26)):    # raízes
        c.append(K(dx, 8.6, dz, 0.2, 1.4, 0.2, "pearl", rot=(ang, 0, ang), pivo=(dx, 10.0, dz)))
    c += [K(0, 10.0, 0, 1.2, 0.7, 1.4, "caule"), K(0, 10.6, 0, 1.2, 5.6, 1.4, "caule")]
    for y in (11.4, 13.0, 14.6):
        c.append(K(0, y, 0, 1.35, 0.28, 1.6, "folha"))                          # anéis verde-claros
    c += [K(0, 16.2, 0, 1.6, 1.2, 2.0, "caule"), K(0, 17.2, 0, 1.4, 0.5, 1.8, "folha")]
    # folha central: segmentos que afinam, nervura clara e a ponta curvada para trás
    seg = [(17.6, 3.0, 3.0), (20.6, 3.0, 2.9), (23.6, 3.0, 2.7), (26.6, 3.0, 2.4), (29.6, 2.8, 2.0)]
    for y, h, w in seg:
        c.append(K(0, y, 0, 0.75, h + 0.02, w, "folha"))
        c.append(K(0, y, 0, 0.95, h + 0.02, 0.32, "caule"))
        c.append(K(0, y, w / 2 - 0.15, 0.55, h + 0.02, 0.3, "folha"))
    c += [K(0, 32.4, -0.1, 0.65, 1.3, 1.5, "folha", rot=(-8, 0, 0), pivo=(0, 32.4, 0)), K(0, 33.6, -0.45, 0.55, 1.1, 0.95, "folha", rot=(-18, 0, 0), pivo=(0, 32.4, 0)),
          K(0, 34.5, -0.95, 0.4, 0.9, 0.5, "folha", rot=(-30, 0, 0), pivo=(0, 32.4, 0))]
    # folhas de trás, inclinadas para os lados (aparecem em perfil e em 3/4)
    for rx, rz, alt, w in ((12, 6, 12.4, 2.1), (-12, -6, 11.6, 2.0)):
        for y, h, ww in ((17.4, 2.8, w), (20.2, 2.8, w * 0.95), (23.0, 2.8, w * 0.9), (25.8, alt - 8.4, w * 0.8)):
            if h > 0.2:
                c.append(K(0.5 if rz > 0 else -0.5, y, 0, 0.6, h, ww, "folha", rot=(rx, 0, rz), pivo=(0, 17.4, 0)))
    return c


def espada(tema):
    if tema == "mikudayo":
        return espada_alho_poro()
    E = ESTILO[tema]
    c = [K(0, 10.9, 0, 1.0, 5.0, 1.2, E["nucleo"]), K(0, 11.0, 0, 1.3, 4.8, 1.5, E["trama"]), K(0, 10.25, 0, 1.7, 0.7, 1.9, E["metal"]), K(0, 9.9, 0, 1.1, 0.4, 1.3, E["acento"]),
         K(0.72, 13.0, 0.15, 0.2, 0.9, 0.9, "pearl"), K(-0.72, 13.0, -0.15, 0.2, 0.9, 0.9, "pearl")]
    c += orn_pomo(tema, E, 0.0, 9.9)
    # guarda (tsuba) por tema
    if tema in ("kitsune", "caudas"):
        c += [K(0, 15.7, 0, 1.5, 0.55, 4.0, "metal"), K(0, 15.7, 0, 2.4, 0.55, 2.8, "metal"), K(0, 16.25, 0, 1.0, 0.2, 3.0, E["acento"]),
              K(0, 15.7, 2.25, 1.2, 0.55, 0.45, "dark"), K(0, 15.7, -2.25, 1.2, 0.55, 0.45, "dark")]
        if tema == "kitsune":  # orelhas de raposa no disco
            c += [K(0, 16.25, 1.65, 1.0, 1.0, 0.6, "metal"), K(0, 17.25, 1.7, 0.8, 0.5, 0.4, "metal"), K(0, 16.25, -1.65, 1.0, 1.0, 0.6, "metal"), K(0, 17.25, -1.7, 0.8, 0.5, 0.4, "metal"),
                  K(0, 16.6, 1.68, 0.5, 0.5, 0.3, E["acento"]), K(0, 16.6, -1.68, 0.5, 0.5, 0.3, E["acento"])]
        else:  # leque de caudas de pelo no disco
            for dz, ang in ((-1.5, -28), (-0.75, -14), (0.0, 0), (0.75, 14), (1.5, 28)):
                c.append(K(0, 16.3, dz, 0.7, 1.8, 0.6, "fur", rot=(ang, 0, 0), pivo=(0, 16.3, 0)))
    elif tema == "cristal":
        c += [K(0, 15.7, 0, 1.3, 0.6, 3.4, "lac"), K(0, 15.7, 0, 2.0, 0.6, 2.2, "metal"), K(0, 16.3, 1.6, 0.9, 1.7, 0.7, "gem", rot=(28, 0, 0), pivo=(0, 16.3, 1.6)),
              K(0, 16.3, -1.6, 0.9, 1.7, 0.7, "gem", rot=(-28, 0, 0), pivo=(0, 16.3, -1.6)), K(0, 16.3, 0, 0.9, 1.1, 1.0, "gem")]
    elif tema == "mikudayo":
        c += [K(0, 15.5, 1.7, 1.6, 1.1, 1.3, "dark"), K(0, 15.5, -1.7, 1.6, 1.1, 1.3, "dark"), K(0.78, 15.6, 1.7, 0.18, 0.9, 1.0, "glow"), K(-0.78, 15.6, -1.7, 0.18, 0.9, 1.0, "glow"),
              K(0.78, 15.6, -1.7, 0.18, 0.9, 1.0, "glow"), K(-0.78, 15.6, 1.7, 0.18, 0.9, 1.0, "glow"), K(0, 16.5, 0, 1.0, 0.45, 3.6, "metal"), K(0, 15.9, 0, 0.9, 0.6, 2.0, "metal")]
    elif tema == "cavaleiro":  # cruz de ouro com as pontas voltadas para a lâmina e um rubi no centro
        c += [K(0, 15.7, 0, 1.4, 0.7, 7.4, "metal"), K(0, 15.2, 3.4, 1.3, 1.2, 0.9, "metal"), K(0, 15.2, -3.4, 1.3, 1.2, 0.9, "metal"), K(0, 16.3, 0, 1.8, 0.5, 2.3, "metal"),
              K(0.95, 15.75, 0, 0.2, 0.55, 0.9, "accent"), K(-0.95, 15.75, 0, 0.2, 0.55, 0.9, "accent")]
    else:  # bocchi: guarda em palheta (triângulo amarelo) com um detalhe azul
        c += [K(0, 15.6, 0, 1.2, 0.55, 3.6, "pearl"), K(0, 15.6, 0, 1.0, 2.6, 2.6, "accent", rot=(45, 0, 0), pivo=(0, 16.0, 0)), K(0, 15.9, 0, 0.6, 1.4, 1.4, "gem", rot=(45, 0, 0), pivo=(0, 16.0, 0))]
    c += [K(0, 16.35, 0, 1.4, 0.45, 1.9, "pearl"), K(0, 16.8, 0, 1.2, 0.65, 2.1, E["acento"])]
    if tema == "cristal":
        c += lamina(E, 17.5, 13.4, 2.3, 1.8, espessura=0.9, segmentos=6, ponta=True, vale=False)
        c += [K(0, 18.2, 0, 0.35, 12.8, 0.7, "glow"), K(0.5, 20.4, 1.0, 0.6, 1.9, 0.7, "gem", rot=(25, 0, 0)), K(-0.5, 24.2, -1.0, 0.6, 1.8, 0.7, "gem", rot=(-25, 0, 0)), K(0.5, 28.0, 1.0, 0.6, 1.6, 0.7, "gem", rot=(25, 0, 0))]
    elif tema == "cavaleiro":  # lâmina larga e reta de espada longa, com sulco
        c += lamina(E, 17.5, 13.8, 2.7, 2.0, espessura=1.0, segmentos=6)
    else:
        c += lamina(E, 17.5, 13.6, 2.2, 1.7, segmentos=6)
    return c


# ----------------------------------------------------------------------------- Bocchi: machado-guitarra
def machado_guitarra():
    """O machado da Bocchi é uma guitarra elétrica inteira (silhueta de Stratocaster/Pacifica): cabeça com cravelhas no pomo, braço longo com trastes
    e cordas como cabo e corpo de verniz rosa, com os dois chifres, cintura, escudo branco, captadores, ponte e botões, como lâmina. O gume é a borda
    branca de fora do corpo (+z)."""
    c = [
        # cabeça (pomo) com as cravelhas azul e amarela, pestana e braço
        K(0, 9.6, 0.3, 1.0, 2.4, 2.2, "dark"), K(0, 11.9, 0, 1.2, 0.35, 1.5, "metal"),
        K(0.62, 9.9, 1.2, 0.3, 0.55, 0.55, "gem"), K(0.62, 10.8, 1.2, 0.3, 0.55, 0.55, "accent"), K(0.62, 9.9, -0.6, 0.3, 0.55, 0.55, "gem"),
        K(-0.62, 9.9, 1.2, 0.3, 0.55, 0.55, "gem"), K(-0.62, 10.8, 1.2, 0.3, 0.55, 0.55, "accent"), K(-0.62, 9.9, -0.6, 0.3, 0.55, 0.55, "gem"),
        K(0, 12.2, 0, 0.8, 8.4, 1.2, "caule"),                                   # braço (madeira clara)
        K(0, 12.2, 0, 0.95, 8.4, 0.95, "dark"),                                  # escala escura por cima
    ]
    for y in (13.0, 14.2, 15.3, 16.3, 17.2, 18.0, 18.7, 19.3, 19.8):             # trastes (cada vez mais juntos)
        c.append(K(0, y, 0, 1.08, 0.13, 1.0, "metal"))
    for dz in (-0.3, 0.0, 0.3):                                                  # cordas
        c.append(K(0.52, 12.2, dz, 0.07, 9.4, 0.07, "metal"))
        c.append(K(-0.52, 12.2, dz, 0.07, 9.4, 0.07, "metal"))
    c += [K(0, 16.2, 0, 1.12, 0.35, 1.1, "accent"), K(0, 18.0, 0, 1.12, 0.3, 1.1, "gem")]   # marcas das casas 5 e 7 (amarelo e azul)
    # corpo: de baixo (junção do braço) para cima; zc = centro do corpo no eixo z (um pouco para o lado do gume)
    zc = 1.2
    # chifres de baixo (cutaways): um de cada lado do braço, o do gume maior
    c += [K(0, 20.3, zc - 1.9, 1.15, 2.0, 1.3, "verniz"), K(0, 20.0, zc + 2.1, 1.15, 2.3, 1.7, "verniz")]
    # (y, z mínimo, z máximo) do corpo, com cintura marcada
    linhas = [(21.3, -1.0, 3.4), (22.5, -2.1, 4.4), (23.7, -1.9, 4.3), (24.9, -1.2, 3.6), (26.0, -1.4, 3.8), (27.2, -2.5, 5.0), (28.5, -2.8, 5.3), (29.8, -2.2, 4.7), (31.0, -1.2, 3.6)]
    for y, z0, z1 in linhas:
        h = 1.22
        c.append(K(0, y, (z0 + z1) / 2, 1.15, h, z1 - z0, "verniz"))
        c.append(K(0, y, z1 - 0.28, 0.62, h, 0.5, "edge"))                      # gume: borda branca
        c.append(K(0, y, z0 + 0.2, 1.3, h, 0.32, "pearl"))                       # friso branco no dorso
    c += [
        K(0, 22.0, zc + 0.9, 1.3, 4.3, 3.0, "edge"),                              # escudo branco (pickguard)
        K(0, 23.0, zc + 1.1, 1.42, 0.55, 2.7, "dark"), K(0, 24.4, zc + 1.2, 1.42, 0.55, 2.7, "dark"),   # captadores
        K(0, 25.6, zc + 1.4, 1.42, 0.5, 2.6, "dark"),
        K(0, 28.4, zc + 1.1, 1.3, 0.4, 3.2, "metal"),                             # ponte
        K(0.72, 26.5, 4.1, 0.28, 0.6, 0.6, "accent"), K(0.72, 27.6, 4.5, 0.28, 0.6, 0.6, "accent"), K(0.72, 28.9, 4.4, 0.28, 0.6, 0.6, "gem"),   # botões
        K(-0.72, 26.5, 4.1, 0.28, 0.6, 0.6, "accent"), K(-0.72, 27.6, 4.5, 0.28, 0.6, 0.6, "accent"), K(-0.72, 28.9, 4.4, 0.28, 0.6, 0.6, "gem"),
        K(0, 30.2, -0.9, 0.9, 0.9, 0.6, "metal"),                                 # pino da correia
    ]
    for dz in (-0.3, 0.0, 0.3):                                                   # as cordas seguem sobre o corpo até a ponte
        c.append(K(0.76, 20.9, zc + 0.4 + dz, 0.06, 7.7, 0.06, "metal"))
        c.append(K(-0.76, 20.9, zc + 0.4 + dz, 0.06, 7.7, 0.06, "metal"))
    return c


# ----------------------------------------------------------------------------- machado
def machado(tema):
    if tema == "bocchi":
        return machado_guitarra()
    E = ESTILO[tema]
    c = cabo(E, 10.5, 24.0, aneis=5)
    c += orn_pomo(tema, E, 0.0, 9.6)
    c += [K(0, 19.4, 0, 1.5, 0.6, 1.9, "metal"), K(0, 24.0, 0, 1.4, 0.5, 1.8, "metal")]
    # cabeça em meia-lua virada para +z
    linhas = [(19.6, 2.7), (20.75, 4.0), (21.9, 4.7), (23.05, 4.9), (24.2, 4.3), (25.35, 3.1)]
    for y, fim in linhas:
        c.append(K(0, y, 0.5 + (fim - 0.5) / 2, 1.15, 1.17, fim - 0.5, E["lamina"]))
        c.append(K(0, y, fim - 0.3, 0.65, 1.17, 0.5, E["fio"]))
    c += [K(0, 20.8, -1.2, 1.3, 3.8, 2.0, "metal"), K(0, 21.9, -2.7, 0.9, 1.3, 1.5, "metal"), K(0, 21.3, 0.5, 1.45, 4.4, 0.8, E["acento"])]
    c += orn_cabeca(tema, E, 0.0, 26.6, -0.3, 0.8)
    return c


# ----------------------------------------------------------------------------- picareta
def picareta(tema):
    E = ESTILO[tema]
    c = cabo(E, 10.5, 24.0, aneis=5)
    c += orn_pomo(tema, E, 0.0, 9.6)
    c += [K(0, 22.5, 0, 1.6, 2.0, 2.2, "metal"), K(0, 23.0, 0, 1.2, 1.2, 2.6, E["acento"])]
    for lado in (1, -1):
        for (z0, z1, y0, y1) in ((1.4, 3.4, 23.1, 25.0), (3.4, 5.1, 22.4, 24.4), (5.1, 6.5, 21.4, 23.4)):
            zc = lado * (z0 + z1) / 2
            c.append(K(0, y0, zc, 1.0, y1 - y0, z1 - z0, E["lamina"]))
            c.append(K(0, y0, zc + lado * (z1 - z0) / 2 - lado * 0.2, 0.55, y1 - y0 - 0.2, 0.4, E["fio"]))
        c.append(K(0, 20.9, lado * 6.7, 0.55, 1.1, 0.5, E["fio"]))
    c += orn_cabeca(tema, E, 0.0, 25.2, 0.0, 0.8)
    return c


# ----------------------------------------------------------------------------- pá
def pa(tema):
    E = ESTILO[tema]
    c = cabo(E, 10.5, 23.0, aneis=4)
    c += orn_pomo(tema, E, 0.0, 9.6)
    c += [K(0, 22.0, 0, 1.5, 0.6, 1.9, "metal")]
    for y, h, w in ((22.5, 1.5, 3.0), (24.0, 2.0, 5.0), (26.0, 2.0, 4.7), (28.0, 1.4, 3.5), (29.4, 0.9, 2.0)):
        c.append(K(0, y, 0, 1.0, h, w, E["lamina"]))
        c.append(K(0, y, 0, 0.55, h, 0.4, E["metal"]))  # nervura central
    for y, h, w in ((30.3, 0.55, 1.2),):
        c.append(K(0, y, 0, 0.8, h, w, E["fio"]))
    c += [K(0, 26.0, 2.4, 0.6, 3.8, 0.35, E["fio"]), K(0, 26.0, -2.4, 0.6, 3.8, 0.35, E["fio"]), K(0, 22.9, 0, 1.15, 0.5, 3.0, E["acento"])]
    c += orn_cabeca(tema, E, 0.0, 22.5, 0.0, 0.7)
    return c


# ----------------------------------------------------------------------------- enxada (kama)
def enxada(tema):
    E = ESTILO[tema]
    c = cabo(E, 10.5, 24.0, aneis=5)
    c += orn_pomo(tema, E, 0.0, 9.6)
    c += [K(0, 22.4, 0, 1.6, 1.8, 1.9, "metal"), K(0, 23.2, 0, 1.3, 1.1, 2.3, E["acento"])]
    for (z0, z1, y0, y1) in ((1.1, 3.2, 23.4, 24.9), (3.2, 4.9, 22.8, 24.4), (4.5, 5.9, 21.6, 23.5)):
        c.append(K(0, y0, (z0 + z1) / 2, 1.0, y1 - y0, z1 - z0, E["lamina"]))
        c.append(K(0, y0 - 0.05, (z0 + z1) / 2, 0.55, 0.4, z1 - z0, E["fio"]))      # gume por baixo (lado de dentro da foice)
    c += [K(0, 21.3, 5.8, 0.5, 1.0, 0.5, E["fio"]), K(0, 23.6, -1.2, 1.0, 1.9, 1.6, "metal"), K(0, 24.6, -1.8, 0.7, 0.9, 0.9, "metal")]
    c += orn_cabeca(tema, E, 0.0, 25.2, -0.3, 0.7)
    return c


# ----------------------------------------------------------------------------- lança
def lanca(tema):
    E = ESTILO[tema]
    c = cabo(E, 10.0, 29.0, aneis=8)
    c += orn_pomo(tema, E, 0.0, 9.2)
    c += [K(0, 28.6, 0, 1.5, 0.7, 1.9, "metal"), K(0, 29.3, 0, 1.3, 0.5, 2.2, E["acento"])]
    # borla / fita logo abaixo da lâmina
    if tema == "kitsune":
        c += [K(0, 26.0, 0, 1.6, 2.4, 1.9, E["pano"]), K(0, 24.4, 0.2, 1.3, 1.8, 1.4, E["pano"]), K(0.1, 22.8, 0.3, 1.0, 1.7, 1.1, E["acento"])]
    elif tema == "caudas":
        for dz in (-0.9, 0.0, 0.9):
            c.append(K(0.3, 24.2, dz, 0.7, 4.0, 0.6, "fur"))
    elif tema == "cristal":
        c += [K(0.6, 26.6, 0.6, 0.6, 2.2, 0.6, "gem", rot=(0, 0, -16), pivo=(0.3, 28.4, 0.3)), K(-0.6, 26.9, -0.6, 0.6, 1.9, 0.6, "gem", rot=(0, 0, 16), pivo=(-0.3, 28.4, -0.3))]
    elif tema == "mikudayo":
        for dz, ang in ((-0.6, 7), (0.6, -7)):
            c += [K(0.8, 24.6, dz, 0.5, 3.6, 0.7, "hair", rot=(ang, 0, 8), pivo=(0.3, 28.3, dz))]
    elif tema == "cavaleiro":  # galhardete carmesim com friso de ouro e a cruz clara
        c += [K(0.55, 25.0, 1.0, 0.3, 3.0, 2.4, "cloth2"), K(0.55, 23.5, 1.3, 0.3, 1.7, 1.8, "cloth2"), K(0.55, 22.4, 1.6, 0.3, 1.2, 1.1, "cloth2"),
              K(0.58, 27.9, 1.0, 0.1, 0.35, 2.4, "metal"), K(0.62, 25.0, 1.0, 0.12, 1.8, 0.35, "pearl"), K(0.62, 25.9, 1.0, 0.12, 0.35, 1.3, "pearl")]
    else:
        c += [K(0.7, 27.0, -0.5, 0.4, 1.3, 1.3, "gem", rot=(45, 0, 0)), K(0.7, 25.9, 0.5, 0.4, 1.0, 1.0, "accent", rot=(45, 0, 0))]
    # lâmina em folha (yari)
    for y, h, w in ((29.8, 1.4, 1.5), (31.2, 1.6, 2.3), (32.8, 1.6, 2.7), (34.4, 1.5, 2.3), (35.9, 1.3, 1.5), (37.2, 0.9, 0.7)):
        c.append(K(0, y, 0, 0.9, h, w, E["lamina"]))
        c.append(K(0, y, 0, 0.45, h, w + 0.25, E["fio"]))
        c.append(K(0.5, y, 0, 0.15, h, 0.25, "dark"))
        c.append(K(-0.5, y, 0, 0.15, h, 0.25, "dark"))
    return c


# ----------------------------------------------------------------------------- tabela
CONSTRUTORES = {"sword": espada, "axe": machado, "pickaxe": picareta, "shovel": pa, "hoe": enxada, "spear": lanca}
# escala do empunhar por tipo (1,0 = tamanho do modelo; a lança é mais longa)
ESCALA_MAO = {"sword": 1.3, "axe": 1.4, "pickaxe": 1.4, "shovel": 1.4, "hoe": 1.4, "spear": 1.05}
# altura (y do desenho) onde a mão segura cada arma; vira a origem do modelo (osso root_item)
GRIP_Y = {"sword": 13.4, "axe": 14.5, "pickaxe": 14.5, "shovel": 14.5, "hoe": 14.5, "spear": 16.0}
# posição e rotação na mão (3ª e 1ª pessoa). Na 3ª pessoa o braço do jogador fica ABAIXADO (o pacote Kuro no Michi levanta o braço com uma animação de
# jogador própria, que este servidor não tem; com os valores dele a arma ficava na altura do ombro, na horizontal). Por isso aqui a mão está uns 10
# abaixo (y ~ 12) e a arma aponta para a frente e para cima, como uma espada de vanilla. 1ª pessoa: valores do Kuro.
POSE_MAO = {
    "sword": {"3p": ([50, 0, 0], [0.0, 12.0, -1.5]), "1p": ([120, 22.033, -33.293], [-7.0, -8.0, -2.0])},
    "tool": {"3p": ([55, 25, 0], [0.2, 11.0, -1.0]), "1p": ([120, 22.033, -33.293], [-7.0, -8.0, -2.0])},
    "spear": {"3p": ([45, 0, 0], [0.0, 11.0, 0.0]), "1p": ([155, -15, 15], [-4.0, -10.0, -2.0])},
}
# TAMANHO NA 1ª PESSOA. Um item de vanilla tem 16 px de lado e já ocupa um bom pedaço da tela; nossas armas têm 20 a 32 px de comprimento,
# então uma escala perto de 1 cobria metade da tela (foi o que o dono viu). Aqui a escala é CALCULADA: cada arma é reduzida até dar o
# comprimento-alvo em pixels na tela, um tiquinho acima do vanilla para continuar imponente sem atrapalhar a mira.
ALVO_1P = {"sword": 17.5, "axe": 17.0, "pickaxe": 16.5, "shovel": 17.0, "hoe": 16.5, "spear": 20.0}


def comprimento(tipo: str, tema: str = "kitsune") -> float:
    """Comprimento do modelo (eixo y do desenho, que é o eixo da arma), em pixels."""
    ys = [v for c in cubos(tema, tipo) for v in (c["o"][1], c["o"][1] + c["s"][1])]
    return max(ys) - min(ys)


def escala_1p(tipo: str) -> float:
    return round(ALVO_1P[tipo] / comprimento(tipo), 3)


def escala_1p_tema(tipo: str, tema: str) -> float:
    """Escala da 1ª pessoa de UM tema: cada arma tem desenho de comprimento próprio, então a escala sai do comprimento DELA (todas ficam no alvo, nenhuma cobre a tela)."""
    return round(ALVO_1P[tipo] / comprimento(tipo, tema), 3)


def escala_3p_tema(tipo: str, tema: str) -> float:
    """Escala da 3ª pessoa: a base do tipo corrigida pela razão de comprimento em relação ao desenho de referência (Kitsune), entre 0,88 e 1,15 da base."""
    razao = comprimento(tipo, "kitsune") / comprimento(tipo, tema)
    return round(ESCALA_MAO[tipo] * min(1.15, max(0.88, razao)), 3)


ESCALA_1P = {}  # preenchido no fim do arquivo (depende de CONSTRUTORES e de cubos())
# inclinação da arma na mão (3ª pessoa), em graus, em relação ao braço abaixado: 90 = horizontal para a frente, 0 = apontando para cima
INCLINACAO_3P = {"sword": 70, "axe": 68, "pickaxe": 68, "shovel": 68, "hoe": 68, "spear": 62}
POSE_DO_TIPO = {"sword": "sword", "axe": "tool", "pickaxe": "tool", "shovel": "tool", "hoe": "tool", "spear": "spear"}


def cubos(tema, tipo):
    """Os cubos da arma: primeiro o desenho próprio de armas3d_ferramentas.py (ferramentas), senão o desenho base deste arquivo."""
    if tipo == "trident":
        from armas3d_tridentes import TRIDENTES
        return TRIDENTES[tema]()
    if tipo == "spear":
        from armas3d_lancas import LANCAS
        return LANCAS[tema]()
    from armas3d_ferramentas import NOVAS  # import tardio: aquele arquivo importa este
    novo = NOVAS.get((tema, tipo))
    return novo() if novo else CONSTRUTORES[tipo](tema)


DESIGNS = {(t, p): (lambda t=t, p=p: cubos(t, p)) for t in TEMAS for p in TIPOS}

ESCALA_1P.update({t: escala_1p(t) for t in TIPOS})
