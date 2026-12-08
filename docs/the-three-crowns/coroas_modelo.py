"""THE THREE CROWNS: modelos das três coroas como caixas (cubos) em unidades de 1/16 de bloco.

Mesmo conjunto de caixas serve para (1) a prévia 3D (coroas_render.py) e (2) o geometry do Bedrock (exportar_geo).
Convenção: x para a direita do personagem, y para cima, a FRENTE é -z. A cabeça do jogador tem 8x8x8; a coroa fica centrada em x=z=0 com a base em y=0
(no jogo ela flutua uns 3 px acima do topo da cabeça). Rotação: lista de (eixo, graus, pivô) aplicada na ordem.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

# ------------------------------------------------------------------------------------------------ paletas (as do briefing)
PALETAS = {
    "verdant": {
        "esmeralda": "#20C978", "floresta": "#123D2B", "ouro": "#C6A45C", "marfim": "#E7E1C8", "luz": "#8DFFD0",
        "ouro_esc": "#8F7236", "folha": "#2FA865", "folha_esc": "#1B6B45", "musgo": "#3E7A3A", "raiz": "#6B5530",
    },
    "infernal": {
        "rubi": "#D82935", "sangue": "#741820", "forja": "#201719", "ouro": "#A86A39", "brasa": "#FF6A32",
        "forja_clara": "#3A2A2C", "forja_med": "#2B1F21", "ouro_esc": "#6E4424", "magma": "#FFB347", "cinza": "#4A3A3C",
    },
    "void": {
        "violeta": "#9661E8", "roxo": "#43236F", "prata": "#B8C4D8", "cosmico": "#171421", "lavanda": "#D8B9FF",
        "prata_esc": "#7C88A0", "roxo_med": "#6A3FB0", "vazio": "#08060E", "platina": "#5E6A82", "estrela": "#F2E8FF",
        "obsidiana": "#2E2252", "magenta": "#E23CFF",
    },
}


# Fator de altura: 1.0 = exposição (site); a versão vestível usa menos (ver `vestivel`) para caber sobre a cabeça do jogador.
K = 1.0


@dataclass
class Caixa:
    o: tuple  # canto mínimo (x, y, z)
    s: tuple  # tamanho (largura, altura, profundidade)
    cor: str  # nome na paleta da coroa
    rot: list = field(default_factory=list)  # [(eixo, graus, pivô)]
    emissiva: bool = False
    mat: str = "metal"  # metal | gema | folha | fosco
    grupo: str = "coroa"  # "orbita" = peça que no jogo gira/flutua (animação futura)


class Modelo:
    def __init__(self, nome: str, paleta: dict):
        self.nome, self.paleta, self.caixas = nome, paleta, []

    def add(self, x, y, z, w, h, d, cor, rot=None, emissiva=False, mat="metal", grupo="coroa"):
        assert cor in self.paleta, cor
        self.caixas.append(Caixa((x, y, z), (w, h, d), cor, list(rot or []), emissiva, mat, grupo))

    def centrada(self, cx, y, cz, w, h, d, cor, rot=None, **kw):
        self.add(cx - w / 2, y, cz - d / 2, w, h, d, cor, rot, **kw)


# ------------------------------------------------------------------------------------------------ matemática
def rotacionar(v, eixo, graus, piv):
    a = math.radians(graus)
    c, s = math.cos(a), math.sin(a)
    x, y, z = v[0] - piv[0], v[1] - piv[1], v[2] - piv[2]
    if eixo == "x":
        y, z = y * c - z * s, y * s + z * c
    elif eixo == "y":
        x, z = x * c + z * s, -x * s + z * c
    else:
        x, y = x * c - y * s, x * s + y * c
    return (x + piv[0], y + piv[1], z + piv[2])


def aplicar(v, rot):
    for eixo, graus, piv in rot:
        v = rotacionar(v, eixo, graus, piv)
    return v


def vertices(cx: Caixa):
    x, y, z = cx.o
    w, h, d = cx.s
    cantos = [(x + i * w, y + j * h, z + k * d) for i in (0, 1) for j in (0, 1) for k in (0, 1)]
    return [aplicar(c, cx.rot) for c in cantos]


def pt(phi_graus, r, y=0.0):
    """Ponto no anel: phi=0 é a frente (-z), 90 é a direita do personagem (+x)."""
    p = math.radians(phi_graus)
    return (r * math.sin(p), y, -r * math.cos(p))


# ------------------------------------------------------------------------------------------------ peças reaproveitáveis
def anel(m: Modelo, r, y, h, t, cor, segs=8, pular=(), mat="metal", fase=0.0):
    """Anel octogonal (ou com `segs` lados) feito de caixas rotacionadas. `pular` = índices dos lados que ficam vazios."""
    L = 2 * r * math.tan(math.pi / segs) + 0.5
    for k in range(segs):
        if k in pular:
            continue
        phi = fase + 360.0 * k / segs
        cx, _, cz = pt(phi, r)
        m.add(cx - L / 2, y, cz - t / 2, L, h, t, cor, rot=[("y", -phi, (cx, y, cz))], mat=mat)


def haste(m: Modelo, phi, r, y0, segmentos, cores, rot_base=None, mat="metal", emissiva_ponta=False):
    """Haste que sobe em segmentos (largura, altura, giro_x, giro_z) acumulando a inclinação: serve para galhos, chamas e cristais."""
    base = pt(phi, r, y0)
    p = list(base)
    ax = az = 0.0
    for i, (w, h, dx, dz) in enumerate(segmentos):
        h = h * K
        ax += dx
        az += dz
        rot = [("x", ax, tuple(p)), ("z", az, tuple(p)), ("y", -phi, base)]
        cor = cores[min(i, len(cores) - 1)]
        m.add(p[0] - w / 2, p[1], p[2] - w / 2, w, h, w, cor, rot=rot, mat=mat, emissiva=emissiva_ponta and i == len(segmentos) - 1)
        topo = aplicar((p[0], p[1] + h, p[2]), [("x", ax, tuple(p)), ("z", az, tuple(p))])
        p = list(topo)
    return aplicar(tuple(p), [("y", -phi, base)])  # ponta, no espaço do modelo


def gema_losango(m: Modelo, cx, cy, cz, tam, prof, cor, emissiva=False, rot_y=0.0, grupo="coroa"):
    """Gema vista de frente como losango (cubo girado 45 graus em z)."""
    ped = [("z", 45, (cx, cy, cz))]
    if rot_y:
        ped.append(("y", rot_y, (cx, cy, cz)))
    m.add(cx - tam / 2, cy - tam / 2, cz - prof / 2, tam, tam, prof, cor, rot=ped, mat="gema", emissiva=emissiva, grupo=grupo)


def folha(m: Modelo, x, y, z, comp, larg, cor, gz=0.0, gy=0.0, gx=0.0, mat="folha"):
    rot = []
    if gx:
        rot.append(("x", gx, (x, y, z)))
    if gz:
        rot.append(("z", gz, (x, y, z)))
    if gy:
        rot.append(("y", gy, (x, y, z)))
    m.add(x - larg / 2, y, z - larg / 2, larg, comp, 0.55, cor, rot=rot, mat=mat)


# ================================================================================================ I. VERDANT REGALIA
def verdant() -> Modelo:
    m = Modelo("verdant_regalia", PALETAS["verdant"])
    R = 4.9
    anel(m, R, 0, 1.7, 1.1, "ouro")
    anel(m, R + 0.2, 1.7, 0.45, 0.7, "marfim", pular=(1, 3, 6))  # friso de marfim, interrompido
    anel(m, R - 0.2, -0.5, 0.6, 0.7, "ouro_esc", pular=(2, 5))
    # raízes: tiras que descem e se cruzam
    for phi, h, gz in ((20, 1.8, 18), (75, 1.4, -15), (140, 1.9, 20), (200, 1.5, -18), (265, 1.7, 16), (320, 1.3, -20)):
        cx, _, cz = pt(phi, R + 0.1)
        m.add(cx - 0.35, -h, cz - 0.35, 0.7, h + 0.4, 0.7, "raiz", rot=[("z", gz, (cx, 0, cz)), ("y", -phi, (cx, 0, cz))])
    # musgo na base
    for phi, w in ((-35, 2.0), (50, 1.6), (115, 2.2), (190, 1.8), (300, 2.0)):
        cx, _, cz = pt(phi, R + 0.45, 0.2)
        m.add(cx - w / 2, 0.15, cz - 0.4, w, 0.55, 0.8, "musgo", rot=[("y", -phi, (cx, 0.2, cz))], mat="fosco")
    # galhos: (phi, raio, altura_base, segmentos[(larg, alt, gx, gz)]) — assimétricos de propósito
    galhos = [
        (12, 4.3, 1.6, [(1.5, 2.2, -4, 2), (1.25, 2.2, -3, 3), (1.0, 2.0, -3, -2), (0.8, 1.7, -2, -3), (0.6, 1.4, -2, 0)], "alto"),
        (-48, 4.8, 1.6, [(1.3, 2.0, -6, -5), (1.1, 2.0, -5, -5), (0.9, 1.7, -4, -6), (0.7, 1.4, -3, -4)], "medio"),
        (58, 4.8, 1.6, [(1.25, 1.9, -7, 6), (1.0, 1.9, -6, 5), (0.8, 1.7, -5, 7), (0.6, 1.2, -4, 3)], "medio"),
        (-110, 4.8, 1.6, [(1.2, 1.7, -8, -5), (0.95, 1.7, -8, -4), (0.7, 1.4, -6, -5)], "baixo"),
        (118, 4.8, 1.6, [(1.2, 2.0, -7, 6), (1.0, 2.0, -6, 5), (0.8, 1.7, -6, 6), (0.6, 1.2, -4, 4)], "medio"),
        (172, 4.7, 1.6, [(1.4, 2.0, -3, -3), (1.15, 2.1, -4, -2), (0.9, 1.9, -4, 3), (0.7, 1.5, -3, 3)], "medio"),
        (-160, 4.8, 1.6, [(1.1, 1.6, -9, 5), (0.85, 1.5, -8, 5), (0.6, 1.1, -6, 4)], "baixo"),
    ]
    for phi, r, y0, segs, _ in galhos:
        cores = ["ouro", "ouro", "ouro_esc", "ouro", "ouro"]
        ponta = haste(m, phi, r, y0, segs, cores)
        # folhas metálicas na ponta e em dois pontos do galho
        px, py, pz = ponta
        folha(m, px, py - 0.1, pz, 2.4, 1.2, "folha", gz=35, gy=-phi)
        folha(m, px, py - 0.1, pz, 2.0, 1.1, "luz", gz=-40, gy=-phi)
    # raminhos secundários com folhas (curtos), em volta do galho alto
    for phi, r, y0, g in ((-8, 4.4, 4.2, 40), (30, 4.4, 4.0, -40), (18, 4.2, 6.4, 45), (4, 4.2, 6.8, -42)):
        ponta = haste(m, phi, r, y0, [(0.6, 1.5, -g, 0), (0.45, 1.0, -g * 0.5, 0)], ["ouro"])
        folha(m, ponta[0], ponta[1] - 0.1, ponta[2], 1.7, 0.9, "folha", gz=g, gy=-phi)
    # gota central (esmeralda) lapidada: cada fileira é dividida em facetas (clara, média, escura) e tem um cinturão e uma mesa no topo
    fz = -(R + 0.9)
    perfil = [(2.2, 0.0), (3.6, 1.0), (4.2, 2.0), (3.8, 3.0), (3.0, 4.0), (2.0, 5.0), (1.0, 6.0)]  # (largura, y)
    for w, y in perfil:
        yy = 0.8 + y * 0.82
        m.centrada(-w * 0.27, yy, fz, w * 0.46, 0.9, 1.7, "luz" if y in (2.0, 3.0) else "esmeralda", mat="gema")
        m.centrada(w * 0.0, yy, fz - 0.3, w * 0.2, 0.9, 1.7, "luz" if y in (1.0, 4.0) else "esmeralda", mat="gema")
        m.centrada(w * 0.27, yy, fz, w * 0.46, 0.9, 1.7, "folha", mat="gema")
    m.centrada(0, 0.8 + 6.0 * 0.82 + 0.8, fz, 0.8, 0.6, 1.4, "luz", mat="gema", emissiva=True)  # mesa do topo
    for w, y in ((0.7, 2.2), (0.8, 3.0), (0.5, 4.0)):  # brilho interno
        m.centrada(-0.3, 0.9 + y * 0.82, fz - 0.95, w, 0.7, 0.4, "luz", mat="gema", emissiva=True)
    # moldura de ouro em garras finas
    m.centrada(0, 0.3, fz + 0.1, 4.8, 0.55, 2.0, "ouro")
    for lado in (-1, 1):
        for i, (xx, y, hh) in enumerate(((2.45, 1.2, 1.0), (2.65, 2.3, 1.1), (2.35, 3.4, 1.0), (1.8, 4.4, 0.9), (1.2, 5.3, 0.8))):
            m.centrada(lado * xx, y, fz + 0.1, 0.4, hh, 1.7, "ouro")
    m.centrada(0, 6.15, fz + 0.1, 1.2, 0.45, 1.7, "ouro")
    # filigrana delicada: espirais minúsculas de ouro em volta da pedra
    for dx, dy in ((-3.6, 3.4), (3.6, 3.4), (0, 7.4)):
        m.centrada(dx, dy, fz + 0.1, 0.55, 0.55, 1.1, "ouro", rot=[("z", 45, (dx, dy, fz))])
        m.centrada(dx + (0.55 if dx >= 0 else -0.55), dy + 0.55, fz + 0.1, 0.35, 0.35, 1.0, "marfim", rot=[("z", 45, (dx, dy, fz))])
    # fio de ouro fino contornando a base e pontinhos ao longo dela
    anel(m, R + 0.25, 0.85, 0.28, 0.5, "ouro_esc", pular=(0,))
    for k in range(16):
        cx, _, cz = pt(22.5 * k + 11, R + 0.62, 1.95)
        m.add(cx - 0.22, 1.85, cz - 0.22, 0.44, 0.44, 0.44, "marfim" if k % 3 == 0 else "ouro")
    # folhas pequenas PENDURADAS na base e nos galhos
    for phi in (18, 58, 98, 132, 176, 214, 256, 300, 338):
        cx, _, cz = pt(phi, R + 0.5, 0.2)
        folha(m, cx, -2.1, cz, 2.2, 0.95, "folha" if phi % 2 else "folha_esc", gz=(14 if phi % 2 else -14), gy=-phi)
        folha(m, cx, -1.1, cz, 1.2, 0.7, "luz", gz=(-10 if phi % 2 else 10), gy=-phi)
    # estrutura inferior que abraça a cabeça: fios de raiz trançados que descem rente aos lados do crânio
    for k in range(12):
        phi = 30 * k
        cx, _, cz = pt(phi, R - 0.5, 0.2)
        m.add(cx - 0.3, -2.4, cz - 0.3, 0.6, 2.6, 0.6, "raiz" if k % 2 else "ouro_esc", rot=[("z", 11 if k % 2 else -11, (cx, 0.2, cz)), ("y", -phi, (cx, 0.2, cz))])
    anel(m, R - 0.55, -2.3, 0.45, 0.6, "raiz", pular=(1, 5))
    # esmeraldas secundárias
    for phi, y in ((-34, 0.35), (36, 0.35), (-78, 0.35), (80, 0.35), (130, 0.35), (-132, 0.35)):
        cx, _, cz = pt(phi, R + 0.65, y + 0.55)
        m.add(cx - 0.65, y - 0.1, cz - 0.4, 1.3, 1.3, 0.8, "esmeralda", rot=[("z", 45, (cx, y + 0.55, cz)), ("y", -phi, (cx, y, cz))], mat="gema")
    return m


# ================================================================================================ II. INFERNAL SOVEREIGN
def infernal() -> Modelo:
    m = Modelo("infernal_sovereign", PALETAS["infernal"])
    R = 5.0
    anel(m, R, 0, 2.6, 1.6, "forja")
    anel(m, R - 0.15, 2.5, 1.2, 1.5, "forja_med")  # faixa contínua que une a base às pontas (peça única)
    anel(m, R - 1.0, -0.3, 0.5, 0.9, "forja")  # aro interno que abraça a cabeça
    anel(m, R + 0.15, 2.45, 0.55, 1.1, "ouro")  # aro de ouro queimado em cima
    anel(m, R + 0.15, -0.15, 0.5, 1.2, "ouro_esc")  # e embaixo
    # rachaduras de magma na lateral da base (zigue-zague emissivo)
    for phi in (-60, 28, 70, 130, 175, 230, -118):
        for i in range(4):
            cx, _, cz = pt(phi + (i % 2) * 5 - 2, R + 0.95, 0.35 + i * 0.5)
            m.add(cx - 0.4, 0.35 + i * 0.5, cz - 0.15, 0.8, 0.28, 0.3, "brasa", rot=[("z", 18 if i % 2 else -18, (cx, 0.5 + i * 0.5, cz)), ("y", -(phi + (i % 2) * 5 - 2), (cx, 0.3, cz))], emissiva=True, mat="magma")
    # placas rebitadas
    for phi in (-45, 45, 100, 155, 205, 255):
        cx, _, cz = pt(phi, R + 0.95, 1.3)
        m.add(cx - 0.55, 0.8, cz - 0.3, 1.1, 1.0, 0.6, "forja_clara", rot=[("y", -phi, (cx, 0.8, cz))])
    # pontas: chamas congeladas, em anel, alternando altas e baixas como uma coroa de verdade; cada uma curva para fora e a ponta se retorce
    cn = ["forja_med", "forja", "forja", "sangue", "ouro", "brasa"]
    alturas = [(-150, 6), (-114, 3), (-78, 5), (-42, 2), (-8, 4), (28, 2), (62, 5), (96, 3), (132, 6), (168, 4)]  # (phi, nº de segmentos)
    rnd = [3, -2, 4, -3, 2, -4, 3, -2, 4, -3]
    for i, (phi, n) in enumerate(alturas):
        r = 4.55 if abs(phi) < 25 else 4.75
        w0 = 2.5 if n >= 5 else 2.2
        segs = []
        for j in range(n):
            larg = max(0.4, w0 * (1.0 - j / (n + 0.4)))
            lean = -11 if j == 0 else -(3 + j * 1.5)  # curva cada vez mais para fora
            segs.append((larg, 2.0 if j < n - 1 else 1.6, lean, rnd[i] * (0.6 if j else 0.2)))
        coresx = (cn + ["brasa"] * 3)[:n]
        coresx[-1] = "brasa"
        if n > 3:
            coresx[-2] = "sangue"
        haste(m, phi, r, 2.5, segs, coresx, emissiva_ponta=True)
    # rubi central: cristal facetado com núcleo de magma preso
    fz = -(R + 1.2)
    m.centrada(0, 0.6, fz, 4.6, 4.6, 2.2, "rubi", rot=[("z", 45, (0, 2.9, fz))], mat="gema")  # losango grande
    m.centrada(0, 0.9, fz, 4.0, 4.0, 2.0, "sangue", rot=[("z", 45, (0, 2.9, fz)), ("x", 45, (0, 2.9, fz))], mat="gema")  # segunda face girada: facetas
    m.centrada(0, 2.0, fz - 0.7, 2.0, 2.0, 1.3, "magma", rot=[("z", 45, (0, 2.9, fz))], emissiva=True, mat="magma")  # núcleo
    m.centrada(0, 2.8, fz - 1.0, 0.7, 0.7, 0.5, "estrela" if False else "magma", rot=[("z", 45, (0, 2.8, fz))], emissiva=True, mat="magma")
    # moldura de ouro queimado em garras
    for ang in (45, 135, 225, 315):
        a = math.radians(ang)
        cx, cy = 2.5 * math.cos(a), 2.8 + 2.5 * math.sin(a)
        m.centrada(cx, cy - 0.4, fz + 0.1, 0.8, 0.8, 1.6, "ouro", rot=[("z", 45, (cx, cy, fz))])
    m.centrada(0, 0.35, fz + 0.2, 3.0, 0.7, 1.8, "ouro")
    # rubis secundários
    for sx in (-1, 1):
        cx, _, cz = pt(sx * 38, R + 0.9)
        m.add(cx - 1.0, 0.6, cz - 0.5, 2.0, 2.0, 1.0, "rubi", rot=[("z", 45, (cx, 1.6, cz)), ("y", -sx * 38, (cx, 1.6, cz))], mat="gema")
        m.add(cx - 0.4, 1.2, cz - 0.9, 0.8, 0.8, 0.5, "brasa", rot=[("z", 45, (cx, 1.6, cz)), ("y", -sx * 38, (cx, 1.6, cz))], emissiva=True, mat="magma")
    # rachaduras incandescentes no metal das pontas e brasas em órbita
    for i, (phi, n) in enumerate(alturas):
        for j in range(2):
            cx, _, cz = pt(phi + (j * 7 - 3), 5.45, 3.0 + j * 1.1)
            m.add(cx - 0.4, 3.0 + j * 1.1, cz - 0.15, 0.8, 0.26, 0.3, "brasa", rot=[("z", 24 if j else -24, (cx, 3.2 + j * 1.1, cz)), ("y", -(phi + j * 7 - 3), (cx, 3.0, cz))], emissiva=True, mat="magma", grupo="orbita")
    for k, (phi, r, y, t) in enumerate(((20, 7.2, 5.5, 0.8), (-60, 7.6, 8.8, 0.7), (100, 7.0, 3.5, 0.9), (-130, 7.4, 10.5, 0.65), (160, 7.5, 7.0, 0.75), (-20, 7.2, 12.5, 0.6), (60, 7.8, 10.0, 0.6), (-100, 7.0, 4.5, 0.7))):
        cx, _, cz = pt(phi, r)
        m.add(cx - t / 2, y, cz - t / 2, t, t, t, "brasa" if k % 2 else "magma", rot=[("y", phi, (cx, y, cz)), ("z", 35, (cx, y, cz))], emissiva=True, mat="magma", grupo="orbita")
    # lascas de metal soltas no topo (relevos)
    for phi, r, h in ((-100, 4.6, 1.2), (110, 4.7, 1.1), (60, 4.5, 1.4), (-40, 4.5, 1.2)):
        cx, _, cz = pt(phi, r, 2.5)
        m.add(cx - 0.4, 2.5, cz - 0.4, 0.8, h, 0.8, "ouro_esc", rot=[("z", 14, (cx, 2.5, cz)), ("y", -phi, (cx, 2.5, cz))])
    return m


# ================================================================================================ III. VOID EMPEROR
def void() -> Modelo:
    m = Modelo("void_emperor", PALETAS["void"])
    R = 4.7
    # base aberta: só metade dos lados existe; o resto é vazio de propósito
    anel(m, R, 0, 1.3, 1.0, "prata_esc", pular=(1, 3, 5, 6))
    anel(m, R + 0.1, 1.3, 0.4, 0.7, "prata", pular=(1, 3, 5, 6))
    anel(m, R - 0.1, -0.5, 0.4, 0.7, "platina", pular=(0, 2, 4, 7))
    # segmentos de base soltos, flutuando nos vazios
    for phi, y in ((45, -1.7), (135, -1.1), (225, -1.5), (-90, -2.0)):
        cx, _, cz = pt(phi, R, y)
        m.add(cx - 0.9, y, cz - 0.45, 1.8, 0.6, 0.9, "platina", rot=[("y", -phi, (cx, y, cz))], grupo="orbita")
    # presas: três pontas que descem da faixa na frente (a boca do vazio)
    for phi, comp in ((-34, 1.8), (0, 2.6), (34, 1.8)):
        y = -0.5
        for i, (frac, esc) in enumerate(((0.4, 1.0), (0.32, 0.66), (0.28, 0.34))):
            h = comp * frac * 2.0
            wi = 1.5 * esc
            cx, _, cz = pt(phi, R - 0.1)
            y -= h
            m.add(cx - wi / 2, y, cz - wi / 2, wi, h, wi, ("platina", "prata", "estrela")[i], rot=[("y", 45 - phi, (cx, y, cz))], mat="metal" if i < 2 else "gema", emissiva=(i == 2))
    # garras: espigas finas e afiadas que se curvam para fora; as pontas se soltam da base e flutuam, com farpas laterais
    espigas = [  # (phi, raio, altura, largura, curva para fora)
        (180, 3.2, 19.0 * K, 2.0, 5.0), (-26, 4.0, 14.5 * K, 1.6, 3.6), (26, 4.0, 15.5 * K, 1.6, 3.6),
        (-72, 4.5, 11.5 * K, 1.45, 3.4), (74, 4.5, 12.5 * K, 1.45, 3.4), (-128, 4.4, 10.0 * K, 1.35, 3.2), (130, 4.4, 11.0 * K, 1.35, 3.2),
        (-158, 3.8, 14.0 * K, 1.5, 4.2), (160, 3.8, 13.0 * K, 1.5, 4.2), (-48, 4.7, 7.0 * K, 1.1, 2.4), (50, 4.7, 7.8 * K, 1.1, 2.4),
    ]
    fatias = [(0.22, 1.0, "obsidiana"), (0.19, 0.86, "obsidiana"), (0.07, 0.9, "magenta"), (0.17, 0.66, "roxo"), (0.15, 0.5, "roxo_med"), (0.12, 0.36, "violeta"), (0.08, 0.22, "lavanda")]
    for phi, r, alt, w, curva in espigas:
        y, vao, acum = 1.3, 0.0, 0.0
        for i, (frac, esc, cor) in enumerate(fatias):
            h = alt * frac
            wi = w * 1.25 * esc
            acum += frac
            desloc = curva * acum * acum  # a espiga se curva para fora conforme sobe
            cx, _, cz = pt(phi, r + desloc - 0.15 * i)
            m.add(cx - wi / 2, y + vao, cz - wi / 2, wi, h, wi, cor, rot=[("y", 45 - phi, (cx, y + vao, cz))],
                  grupo="coroa" if i < 4 else "orbita", mat="metal" if i < 4 and cor != "magenta" else "gema", emissiva=(cor == "magenta" or i >= 5))
            y += h
            if i >= 4:
                vao += 0.5  # vazio entre as peças soltas
        if alt > 10:  # farpas: dois espinhos laterais saindo da espiga
            for k, (frac0, g) in enumerate(((0.16, 40), (0.30, -40))):
                cx, _, cz = pt(phi, r + curva * frac0 * frac0 - 0.1)
                y0 = 1.3 + alt * frac0
                m.add(cx - 0.3, y0, cz - 0.3, 0.6, 2.4, 0.6, "obsidiana" if k else "roxo", rot=[("z", g, (cx, y0, cz)), ("y", -phi, (cx, y0, cz))], mat="metal")
    # estrelinhas astronômicas na base
    for phi in (-62, 62, 118, -118):
        cx, _, cz = pt(phi, R + 0.55, 0.45)
        m.add(cx - 0.4, 0.1, cz - 0.4, 0.8, 0.8, 0.8, "estrela", rot=[("z", 45, (cx, 0.45, cz)), ("y", -phi, (cx, 0.45, cz))], emissiva=True, mat="gema")
    # halo astronômico: aro fino e inclinado atrás da coroa, preso por duas hastes
    RR, cy, cz0 = (8.4 if K >= 1 else 7.2), 9.0 * (1.0 if K >= 1 else 0.82), 2.6
    n = 16
    for k in range(n):
        a = 2 * math.pi * k / n
        x, y = RR * math.cos(a), RR * math.sin(a)
        L = 2 * RR * math.tan(math.pi / n) + 0.3
        m.add(x - L / 2, cy + y - 0.2, cz0 - 0.2, L, 0.4, 0.4, "prata", rot=[("z", math.degrees(a) + 90, (x, cy + y, cz0)), ("y", 14, (0, cy, cz0)), ("z", 7, (0, cy, cz0))], grupo="orbita")
    for k in range(4):  # marcas de graduação no aro (instrumento astronômico)
        a = math.radians(45 + 90 * k)
        x, y = RR * math.cos(a), RR * math.sin(a)
        m.add(x - 0.45, cy + y - 0.45, cz0 - 0.3, 0.9, 0.9, 0.6, "estrela", rot=[("z", 45, (x, cy + y, cz0)), ("y", 14, (0, cy, cz0)), ("z", 7, (0, cy, cz0))], emissiva=True, mat="gema", grupo="orbita")
    # o olho do vazio: moldura de platina em amêndoa, íris magenta brilhante e pupila em fenda; as sobrancelhas o deixam furioso
    fz = -(R + 1.2)
    yc = 5.9
    linhas = [(2.4, -3), (4.4, -2), (6.0, -1), (6.8, 0), (6.0, 1), (4.4, 2), (2.4, 3)]
    for w, i in linhas:  # esclera em amêndoa
        m.centrada(0, yc + i - 0.5, fz, w, 1.05, 2.0, "violeta" if abs(i) < 2 else "roxo_med", mat="gema")
    for w, i in ((1.0, -2), (2.4, -1), (3.4, 0), (2.4, 1), (1.0, 2)):  # íris magenta brilhante
        m.centrada(0, yc + i - 0.5, fz - 0.95, w, 1.05, 0.7, "magenta", mat="gema", emissiva=True)
    m.centrada(0, yc - 3.0, fz - 1.4, 0.95, 6.0, 0.6, "vazio", mat="fosco")  # pupila em fenda
    m.centrada(-1.55, yc + 0.7, fz - 1.5, 0.55, 0.55, 0.3, "estrela", emissiva=True, mat="gema")  # brilho no olho
    m.centrada(0, yc + 3.1, fz - 1.0, 0.7, 0.7, 0.6, "estrela", rot=[("z", 45, (0, yc + 3.4, fz))], emissiva=True, mat="gema")
    for sx in (-1, 1):  # espinhos nos cantos do olho (ponta de platina que sai para os lados) e acima/abaixo
        m.centrada(sx * 4.6, yc - 0.5, fz + 0.1, 2.4, 1.0, 1.4, "platina", rot=[("z", -sx * 8, (sx * 4.6, yc, fz))], mat="metal")
        m.centrada(sx * 6.0, yc - 0.45, fz + 0.1, 1.4, 0.8, 1.2, "prata", mat="metal")
        m.centrada(sx * 7.0, yc - 0.3, fz + 0.1, 0.8, 0.6, 1.0, "estrela", mat="gema", emissiva=True)
    # garras de platina que prendem o olho + lágrimas de vazio (cacos que escorrem)
    for dx, dy, g in ((-4.0, 5.9, -90), (4.0, 5.9, 90), (0, 1.9, 0)):
        m.centrada(dx, dy - 0.7, fz + 0.2, 1.1, 1.6, 1.3, "platina", rot=[("z", g * 0.35, (dx, dy, fz))])
    for k in range(10):  # moldura de cacos deslocados em volta do olho
        a = 2 * math.pi * k / 10
        x, y = 4.6 * math.cos(a), yc + 4.0 * math.sin(a)
        desloc = (-0.55 if k % 2 else 0.45)
        m.centrada(x, y - 0.3, fz - 0.4 + desloc, 0.55, 0.55, 0.55, "lavanda" if k % 2 else "violeta", rot=[("z", 45, (x, y, fz)), ("y", 20 * (1 if k % 2 else -1), (x, y, fz))], mat="gema", emissiva=(k % 3 == 0))
    for k in range(6):
        a = 2 * math.pi * k / 6 + 0.3
        x, y = 6.2 * math.cos(a), yc + 5.2 * math.sin(a)
        m.centrada(x, y - 0.2, fz - 0.2, 0.45, 0.45, 0.45, "violeta", rot=[("z", 45, (x, y, fz))], mat="gema", grupo="orbita")
    # cristais violeta secundários nos flancos
    for sx, h, g in ((-1, 5.2, 10), (1, 6.2, -10), (-1, 3.4, 26), (1, 3.8, -26)):
        cx, cz = sx * (4.3 + (0.9 if h < 4 else 0)), -(R + 0.4)
        m.add(cx - 0.8, 0.5, cz - 0.7, 1.6, h, 1.4, "violeta" if h > 4 else "roxo_med", rot=[("z", g, (cx, 0.5, cz)), ("y", 45, (cx, 0.5, cz))], mat="gema")
    # fragmentos soltos em órbita (a animação gira estas peças no jogo)
    frags = [(30, 7.0, 8.3 * K, 1.3), (-48, 7.4, 11.0 * K, 1.1), (96, 6.8, 5.5 * K, 1.0), (-110, 7.0, 6.8 * K, 1.2), (150, 7.4, 9.0 * K, 1.0), (-172, 6.6, 13.5 * K, 0.9), (-14, 7.0, 15.5 * K, 0.9), (74, 7.4, 13.0 * K, 0.85),
             (55, 6.2, 2.6, 0.8), (-80, 6.4, 1.2, 0.7), (-150, 6.0, 3.4, 0.75), (120, 6.6, 4.0, 0.7), (8, 7.4, 6.0 * K, 0.7), (-32, 7.6, 18.0 * K, 0.7)]
    for phi, r, y, tam in frags:
        cx, _, cz = pt(phi, r)
        m.add(cx - tam / 2, y, cz - tam / 2, tam, tam * 1.6, tam, "lavanda" if int(phi) % 2 == 0 else "violeta", rot=[("x", 40, (cx, y, cz)), ("y", phi + 20, (cx, y, cz))], mat="gema", grupo="orbita")
    return m


COROAS = {"verdant": verdant, "infernal": infernal, "void": void}
K_VESTIVEL = 0.62  # altura da versão vestível (pontas e fragmentos mais baixos; pedra central, base e silhueta continuam)


def vestivel(chave: str) -> Modelo:
    """Versão para usar sobre a cabeça no jogo: mesma identidade, pontas mais baixas e menos peças soltas altas."""
    global K
    K = K_VESTIVEL
    try:
        m = COROAS[chave]()
    finally:
        K = 1.0
    m.nome += "_vestivel"
    return m


# ------------------------------------------------------------------------------------------------ exportar para o Bedrock
def exportar_geo(m: Modelo, ident: str):
    """geometry do Bedrock (1.12.0). Cada cor da paleta vira um texel de uma textura 16x16 (as faces apontam para ele). Rotações compostas viram ossos aninhados."""
    nomes = list(m.paleta)
    ossos = {"coroa": {"name": "coroa", "pivot": [0, 0, 0], "cubes": []}}
    ossos["orbita"] = {"name": "orbita", "parent": "coroa", "pivot": [0, 8, 0], "cubes": []}
    extra = []
    for i, cx in enumerate(m.caixas):
        idx = nomes.index(cx.cor)
        uv = {f: {"uv": [idx, 0], "uv_size": [1, 1]} for f in ("north", "south", "east", "west", "up", "down")}
        cubo = {"origin": [round(v, 3) for v in cx.o], "size": [round(v, 3) for v in cx.s], "uv": uv}
        pai = cx.grupo
        for j, (eixo, graus, piv) in enumerate(cx.rot):  # primeira rotação = osso mais interno
            nome = f"r{i}_{j}"
            rot = [0, 0, 0]
            rot["xyz".index(eixo)] = round(graus, 3)
            extra.append({"name": nome, "parent": pai, "pivot": [round(v, 3) for v in piv], "rotation": rot, "_ordem": (i, -j)})
            pai = nome
        # as rotações aplicadas primeiro ficam mais dentro: reordena os pais (último da lista = mais externo)
        if cx.rot:
            cadeia = [e for e in extra if e["name"].startswith(f"r{i}_")]
            cadeia.sort(key=lambda e: int(e["name"].split("_")[1]), reverse=True)  # externo (maior j) primeiro
            acima = cx.grupo
            for e in cadeia:
                e["parent"] = acima
                acima = e["name"]
            cadeia[-1].setdefault("cubes", []).append(cubo)
        else:
            ossos[cx.grupo]["cubes"].append(cubo)
    lista = [ossos["coroa"], ossos["orbita"]] + [{k: v for k, v in e.items() if k != "_ordem"} for e in extra]
    return {
        "format_version": "1.12.0",
        "minecraft:geometry": [{
            "description": {"identifier": f"geometry.vulpus.{ident}", "texture_width": 16, "texture_height": 16, "visible_bounds_width": 4, "visible_bounds_height": 4, "visible_bounds_offset": [0, 1, 0]},
            "bones": lista,
        }],
    }
