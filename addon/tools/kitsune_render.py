"""Prévia 3D da armadura num boneco (Steve ou Alex): rasteriza os cubos da geometria Bedrock com a textura, para conferir volume,
proporção e sobreposição ANTES de ir ao jogo. NÃO substitui o teste dentro do Minecraft: é só um conferidor de geometria.

Convenções do Bedrock (geometria legada 1.8.0, a mesma da armadura do jogo):
  * cubo = origin (canto mínimo), size, inflate (cresce em todos os lados) e uv [u, v] (caixa UV);
  * caixa UV: north (frente, -z) em (u+d, v+d), east (+x) em (u, v+d), south (trás) em (u+2d+w, v+d), west em (u+d+w, v+d),
    up em (u+d, v) e down em (u+d+w, v), com w/h/d = tamanho SEM inflate;
  * a frente do boneco é o norte (-z); a câmera "frente" olha de -z para +z.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np
from PIL import Image


@dataclass
class Cubo:
    origem: tuple
    tam: tuple
    uv: tuple
    infla: float = 0.0
    tex: str = "armadura"  # chave da textura
    espelho: bool = False
    osso: str = ""
    pivo: tuple = (0, 0, 0)
    rot_x: float = 0.0  # graus, em torno do eixo X pelo pivô (balanço de braço e perna)


def _cantos(c: Cubo):
    ox, oy, oz = c.origem
    w, h, d = c.tam
    i = c.infla
    x0, y0, z0 = ox - i, oy - i, oz - i
    x1, y1, z1 = ox + w + i, oy + h + i, oz + d + i
    # (face, TL, TR, BR, BL) vistas de fora, mesma convenção do renderizador dos blocos
    return {
        "north": [(x1, y1, z0), (x0, y1, z0), (x0, y0, z0), (x1, y0, z0)],
        "south": [(x0, y1, z1), (x1, y1, z1), (x1, y0, z1), (x0, y0, z1)],
        "east": [(x1, y1, z1), (x1, y1, z0), (x1, y0, z0), (x1, y0, z1)],
        "west": [(x0, y1, z0), (x0, y1, z1), (x0, y0, z1), (x0, y0, z0)],
        "up": [(x1, y1, z1), (x0, y1, z1), (x0, y1, z0), (x1, y1, z0)],
        "down": [(x1, y0, z0), (x0, y0, z0), (x0, y0, z1), (x1, y0, z1)],
    }


def _retangulos(c: Cubo):
    u, v = c.uv
    w, h, d = (int(round(x)) for x in c.tam)
    r = {
        "north": (u + d, v + d, w, h),
        "south": (u + 2 * d + w, v + d, w, h),
        "east": (u, v + d, d, h),
        "west": (u + d + w, v + d, d, h),
        "up": (u + d, v, w, d),
        "down": (u + d + w, v, w, d),
    }
    if c.espelho:  # osso espelhado: troca leste/oeste
        r["east"], r["west"] = r["west"], r["east"]
    return r


NORMAL = {"north": (0, 0, -1), "south": (0, 0, 1), "east": (1, 0, 0), "west": (-1, 0, 0), "up": (0, 1, 0), "down": (0, -1, 0)}
LUZ = {"up": 1.0, "north": 0.88, "south": 0.7, "east": 0.78, "west": 0.78, "down": 0.55}


def renderizar(cubos: list[Cubo], texturas: dict[str, Image.Image], yaw=0.0, pitch=8.0, escala=11, tamanho=(360, 460), fundo=(34, 38, 62), centro=(0, 16, 0)) -> Image.Image:
    W, H = tamanho
    img = np.zeros((H, W, 3), dtype=float)
    img[:] = fundo
    zbuf = np.full((H, W), 1e9)
    ya, pa = math.radians(yaw), math.radians(pitch)
    cy, sy, cp, sp = math.cos(ya), math.sin(ya), math.cos(pa), math.sin(pa)
    texs = {k: np.array(t.convert("RGBA")) for k, t in texturas.items()}

    def proj(p):
        x, y, z = p[0] - centro[0], p[1] - centro[1], p[2] - centro[2]
        # gira em Y (câmera de frente = olhar de -z): yaw 0 vê a frente
        x2, z2 = x * cy + z * sy, -x * sy + z * cy
        # inclina em X
        y3, z3 = y * cp - z2 * sp, y * sp + z2 * cp
        return (W / 2 - x2 * escala, H * 0.52 - y3 * escala, z3)

    for c in cubos:
        cantos = _cantos(c)
        if c.rot_x:
            a = math.radians(c.rot_x); ca, sa = math.cos(a), math.sin(a)
            py, pz = c.pivo[1], c.pivo[2]
            for k, quad in cantos.items():
                novo = []
                for (x, y, z) in quad:
                    dy, dz = y - py, z - pz
                    novo.append((x, py + dy * ca - dz * sa, pz + dy * sa + dz * ca))
                cantos[k] = novo
        rects = _retangulos(c)
        tex = texs[c.tex]
        th, tw = tex.shape[:2]
        for face, quad in cantos.items():
            n = NORMAL[face]
            # só desenha faces voltadas para a câmera (normal após a rotação aponta para -z da tela)
            nx, ny, nz = n
            if c.rot_x:
                a = math.radians(c.rot_x)
                ny, nz = ny * math.cos(a) - nz * math.sin(a), ny * math.sin(a) + nz * math.cos(a)
            nx2, nz2 = nx * cy + nz * sy, -nx * sy + nz * cy
            ny3, nz3 = ny * cp - nz2 * sp, ny * sp + nz2 * cp
            if nz3 >= 0:
                continue
            P = [proj(p) for p in quad]
            x0, y0, rw, rh = rects[face]
            if rw <= 0 or rh <= 0:
                continue
            # coordenadas de textura nos 4 cantos TL,TR,BR,BL
            T = [(x0, y0), (x0 + rw, y0), (x0 + rw, y0 + rh), (x0, y0 + rh)]
            if c.espelho and face in ("north", "south", "up", "down"):
                T = [T[1], T[0], T[3], T[2]]
            luz = LUZ[face]
            for tri in ((0, 1, 2), (0, 2, 3)):
                _tri(img, zbuf, [P[i] for i in tri], [T[i] for i in tri], tex, tw, th, luz)
    return Image.fromarray(np.clip(img, 0, 255).astype("uint8"))


def _tri(img, zbuf, P, T, tex, tw, th, luz):
    H, W = zbuf.shape
    xs = [p[0] for p in P]; ys = [p[1] for p in P]
    xmin, xmax = max(0, int(math.floor(min(xs)))), min(W - 1, int(math.ceil(max(xs))))
    ymin, ymax = max(0, int(math.floor(min(ys)))), min(H - 1, int(math.ceil(max(ys))))
    if xmin > xmax or ymin > ymax:
        return
    (x1, y1, z1), (x2, y2, z2), (x3, y3, z3) = P
    den = (y2 - y3) * (x1 - x3) + (x3 - x2) * (y1 - y3)
    if abs(den) < 1e-9:
        return
    gx, gy = np.meshgrid(np.arange(xmin, xmax + 1) + 0.5, np.arange(ymin, ymax + 1) + 0.5)
    l1 = ((y2 - y3) * (gx - x3) + (x3 - x2) * (gy - y3)) / den
    l2 = ((y3 - y1) * (gx - x3) + (x1 - x3) * (gy - y3)) / den
    l3 = 1 - l1 - l2
    dentro = (l1 >= -1e-6) & (l2 >= -1e-6) & (l3 >= -1e-6)
    if not dentro.any():
        return
    z = l1 * z1 + l2 * z2 + l3 * z3
    u = l1 * T[0][0] + l2 * T[1][0] + l3 * T[2][0]
    v = l1 * T[0][1] + l2 * T[1][1] + l3 * T[2][1]
    iu = np.clip(np.floor(u - 1e-4).astype(int), 0, tw - 1)
    iv = np.clip(np.floor(v - 1e-4).astype(int), 0, th - 1)
    px = tex[iv, iu]
    opaco = px[..., 3] > 127
    sub = zbuf[ymin:ymax + 1, xmin:xmax + 1]
    ok = dentro & opaco & (z < sub)
    if not ok.any():
        return
    sub[ok] = z[ok]
    im = img[ymin:ymax + 1, xmin:xmax + 1]
    cor = px[..., :3].astype(float) * luz
    im[ok] = cor[ok]


# ---------------------------------------------------------------- boneco (Steve / Alex) e pose
def pele(slim: bool) -> Image.Image:
    """Textura 64x64 simples de boneco: pele, camisa cinza e calça azul (só para dar contraste à armadura)."""
    t = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    def r(x, y, w, h, c):
        for yy in range(y, y + h):
            for xx in range(x, x + w):
                t.putpixel((xx, yy), c)
    pel = (203, 152, 120, 255); cam = (92, 96, 112, 255); cal = (70, 84, 140, 255); cab = (60, 40, 30, 255)
    r(0, 0, 32, 16, pel); r(8, 0, 8, 8, cab); r(8, 8, 8, 2, cab); r(16, 8, 8, 8, cab)  # cabelo em cima/ atrás
    r(8, 10, 8, 6, pel); r(10, 12, 1, 1, (40, 40, 60, 255)); r(13, 12, 1, 1, (40, 40, 60, 255))  # rosto simples
    r(0, 16, 16, 16, cal); r(16, 16, 24, 16, cam); r(40, 16, 16, 16, cam); r(40, 16, 16, 3, pel)
    r(16, 48, 16, 16, cal); r(32, 48, 16, 16, cam)
    return t


def boneco(slim: bool, balanco: float = 0.0) -> list[Cubo]:
    """Cubos do corpo (sem camadas externas), com a pose de caminhada opcional (graus de balanço)."""
    bw = 3 if slim else 4
    c = [
        Cubo((-4, 24, -4), (8, 8, 8), (0, 0), tex="pele", osso="head"),
        Cubo((-4, 12, -2), (8, 12, 4), (16, 16), tex="pele", osso="body"),
        Cubo((-4 - bw, 12, -2), (bw, 12, 4), (40, 16), tex="pele", osso="rightArm", pivo=(0, 22, 0), rot_x=balanco),
        Cubo((4, 12, -2), (bw, 12, 4), (32, 48), tex="pele", osso="leftArm", pivo=(0, 22, 0), rot_x=-balanco),
        Cubo((-3.9, 0, -2), (4, 12, 4), (0, 16), tex="pele", osso="rightLeg", pivo=(0, 12, 0), rot_x=-balanco),
        Cubo((-0.1, 0, -2), (4, 12, 4), (16, 48), tex="pele", osso="leftLeg", pivo=(0, 12, 0), rot_x=balanco),
    ]
    return c


def aplicar_pose(cubos: list[Cubo], balanco: float):
    """Faz os cubos de armadura nos braços e pernas acompanharem o balanço (mesmo pivô do osso)."""
    for c in cubos:
        if c.osso in ("rightArm", "leftArm"):
            c.pivo = (0, 22, 0); c.rot_x = balanco if c.osso == "rightArm" else -balanco
        elif c.osso in ("rightLeg", "leftLeg"):
            c.pivo = (0, 12, 0); c.rot_x = -balanco if c.osso == "rightLeg" else balanco


def prancha(vistas: list[Image.Image], rotulos: list[str], escala: int = 1) -> Image.Image:
    from PIL import ImageDraw
    w, h = vistas[0].size
    P = Image.new("RGB", (w * len(vistas), h + 24), (20, 22, 38))
    d = ImageDraw.Draw(P)
    for i, (v, r) in enumerate(zip(vistas, rotulos)):
        P.paste(v, (i * w, 24)); d.text((i * w + 8, 6), r, fill=(230, 230, 240))
    return P
