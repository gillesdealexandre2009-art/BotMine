"""Jogador com skin de verdade (PNG 64x64 do Minecraft) para a prévia 3D. Cada texel vira um quadrado, ordenado pela distância (algoritmo do pintor)."""
from __future__ import annotations

import numpy as np
from PIL import Image, ImageDraw

SS = 3
# parte -> (origem no x,y,z do modelo [canto mínimo], tamanho w,h,d, uv base, uv overlay, inflar overlay)
# O personagem olha para -z; a direita dele é +x (igual ao Minecraft).


def eh_fino(img: Image.Image) -> bool:
    """Skin com braço de 3 px (slim): a coluna 47 do braço fica transparente."""
    a = np.array(img.convert("RGBA"))
    return int(a[20:32, 47, 3].max()) == 0


# Pose de caminhada: ângulo (graus) de cada membro em volta do ombro/quadril; positivo = para a frente (-z). Braço e perna do mesmo lado vão em sentidos opostos.
POSE_ANDANDO = {"perna_d": 32, "perna_e": -32, "braco_d": -34, "braco_e": 34}


def girar(p, pivo, graus):
    """Gira o ponto em volta do eixo x que passa por `pivo` (y, z)."""
    a = np.radians(graus)
    dy, dz = p[1] - pivo[0], p[2] - pivo[1]
    return (p[0], pivo[0] + dy * np.cos(a) - dz * np.sin(a), pivo[1] + dy * np.sin(a) + dz * np.cos(a))


def girar_vetor(n, graus):
    a = np.radians(graus)
    return (n[0], n[1] * np.cos(a) - n[2] * np.sin(a), n[1] * np.sin(a) + n[2] * np.cos(a))


def partes(fino: bool):
    aw = 3 if fino else 4
    return [
        ("perna_d", (0, 0, -2), (4, 12, 4), (0, 16), (0, 32), 0.25),
        ("perna_e", (-4, 0, -2), (4, 12, 4), (16, 48), (0, 48), 0.25),
        ("tronco", (-4, 12, -2), (8, 12, 4), (16, 16), (16, 32), 0.25),
        ("braco_d", (4, 12, -2), (aw, 12, 4), (40, 16), (40, 32), 0.25),
        ("braco_e", (-4 - aw, 12, -2), (aw, 12, 4), (32, 48), (48, 48), 0.25),
        ("cabeca", (-4, 24, -4), (8, 8, 8), (0, 0), (32, 0), 0.5),
    ]


def texels(tex: np.ndarray, o, s, uv, inflar):
    """Gera (centro, 4 cantos, normal, rgba) de cada texel visível de uma caixa. tex = array RGBA da skin."""
    x0, y0, z0 = (o[0] - inflar, o[1] - inflar, o[2] - inflar)
    w, h, d = (s[0] + 2 * inflar, s[1] + 2 * inflar, s[2] + 2 * inflar)
    x1, y1, z1 = x0 + w, y0 + h, z0 + d
    sw, sh, sd = s
    u, v = uv
    sx, sy, sz = w / sw, h / sh, d / sd  # tamanho de um texel
    saida = []

    def face(nome, tu, tv, nu, nv, f):
        for j in range(nv):
            for i in range(nu):
                px = tex[tv + j, tu + i]
                if px[3] < 128:
                    continue
                saida.append((f(i, j), px))

    # frente (-z)
    face("f", u + sd, v + sd, sw, sh, lambda i, j: ([(x1 - i * sx, y1 - j * sy, z0), (x1 - (i + 1) * sx, y1 - j * sy, z0), (x1 - (i + 1) * sx, y1 - (j + 1) * sy, z0), (x1 - i * sx, y1 - (j + 1) * sy, z0)], (0, 0, -1)))
    # costas (+z)
    face("b", u + sd + sw + sd, v + sd, sw, sh, lambda i, j: ([(x0 + i * sx, y1 - j * sy, z1), (x0 + (i + 1) * sx, y1 - j * sy, z1), (x0 + (i + 1) * sx, y1 - (j + 1) * sy, z1), (x0 + i * sx, y1 - (j + 1) * sy, z1)], (0, 0, 1)))
    # lado direito do personagem (+x): i cresce da traseira para a frente
    face("r", u, v + sd, sd, sh, lambda i, j: ([(x1, y1 - j * sy, z1 - i * sz), (x1, y1 - j * sy, z1 - (i + 1) * sz), (x1, y1 - (j + 1) * sy, z1 - (i + 1) * sz), (x1, y1 - (j + 1) * sy, z1 - i * sz)], (1, 0, 0)))
    # lado esquerdo (-x): i cresce da frente para trás
    face("l", u + sd + sw, v + sd, sd, sh, lambda i, j: ([(x0, y1 - j * sy, z0 + i * sz), (x0, y1 - j * sy, z0 + (i + 1) * sz), (x0, y1 - (j + 1) * sy, z0 + (i + 1) * sz), (x0, y1 - (j + 1) * sy, z0 + i * sz)], (-1, 0, 0)))
    # topo: j=0 é a traseira
    face("t", u + sd, v, sw, sd, lambda i, j: ([(x1 - i * sx, y1, z1 - j * sz), (x1 - (i + 1) * sx, y1, z1 - j * sz), (x1 - (i + 1) * sx, y1, z1 - (j + 1) * sz), (x1 - i * sx, y1, z1 - (j + 1) * sz)], (0, 1, 0)))
    # base
    face("d", u + sd + sw, v, sw, sd, lambda i, j: ([(x1 - i * sx, y0, z0 + j * sz), (x1 - (i + 1) * sx, y0, z0 + j * sz), (x1 - (i + 1) * sx, y0, z0 + (j + 1) * sz), (x1 - i * sx, y0, z0 + (j + 1) * sz)], (0, -1, 0)))
    return saida


def renderizar(skin_png, cam, W, H, luz_borda=(0, 0, 0), andando=True) -> Image.Image:
    """Devolve a imagem RGBA (W x H) do jogador com a skin. `cam` é a Camera de coroas_render."""
    skin = Image.open(skin_png).convert("RGBA")
    tex = np.array(skin)
    fino = eh_fino(skin)
    key = np.array((0.55, 0.85, -0.7))
    key /= np.linalg.norm(key)
    fill = np.array((-0.8, 0.25, -0.5))
    fill /= np.linalg.norm(fill)
    borda = np.array((-0.2, 0.35, 0.9))
    borda /= np.linalg.norm(borda)
    cb = np.array(luz_borda, dtype=float)
    olho = cam.pos
    lista = []
    for camada, (nome, o, s, uvb, uvo, inf) in [(c, p) for c in (0, 1) for p in partes(fino)]:
        uv, inflar = (uvb, 0.0) if camada == 0 else (uvo, inf)
        ang = POSE_ANDANDO.get(nome, 0) if andando else 0
        pivo = (o[1] + s[1], o[2] + s[2] / 2)  # topo do membro (ombro ou quadril)
        for (quad, nrm), px in texels(tex, o, s, uv, inflar):
            if ang:
                quad = [girar(p, pivo, ang) for p in quad]
                nrm = girar_vetor(nrm, ang)
            q = [np.array(p, dtype=float) for p in quad]
            n = np.array(nrm, dtype=float)
            c = np.mean(q, axis=0)
            if n @ (olho - c) <= 0:
                continue
            lista.append((np.linalg.norm(c - olho) - camada * 0.2, q, n, px))
    lista.sort(key=lambda t: -t[0])
    img = Image.new("RGBA", (W * SS, H * SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for _, q, n, px in lista:
        pts = []
        for p in q:
            sx, sy, _ = cam.proj(p)
            pts.append(((W / 2 + sx) * SS, (H / 2 + sy) * SS))
        base = np.array(px[:3], dtype=float)
        dif = 0.40 + 0.62 * max(0.0, n @ key) + 0.2 * max(0.0, n @ fill)
        cor = base * dif + cb * 0.35 * max(0.0, n @ borda) ** 1.5
        cor = tuple(int(c) for c in np.clip(cor, 0, 255)) + (255,)
        d.polygon(pts, fill=cor, outline=cor)
    return img.resize((W, H), Image.LANCZOS)
