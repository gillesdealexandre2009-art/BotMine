#!/usr/bin/env python3
"""Motor dos blocos de decoração Kitsune: modelo em cubos -> geometria Bedrock, textura procedural e ícone isométrico.

Convenções (iguais às do Bedrock):
  * coordenadas do bloco em 0..16: x = leste, y = cima, z = sul; a FRENTE do modelo é o NORTE (-z);
  * cada face tem seu retângulo de UV (u para a direita e v para baixo, como a face é vista de fora);
  * `S` texels por unidade (2 = textura com o dobro da densidade de um bloco normal).
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
from PIL import Image

S = 2
FACES = ("north", "south", "east", "west", "up", "down")
DIM = {"up": 1.0, "north": 0.86, "south": 0.86, "east": 0.72, "west": 0.72, "down": 0.55}


def hx(c: str) -> np.ndarray:
    c = c.lstrip("#")
    return np.array([int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16)], dtype=float)


def _hash(*a) -> int:
    h = 2166136261
    for x in a:
        for ch in str(x):
            h = ((h ^ ord(ch)) * 16777619) & 0xFFFFFFFF
    return h


# ----------------------------------------------------------------------------- modelo
@dataclass
class Cubo:
    p: tuple[float, float, float]
    s: tuple[float, float, float]
    m: str = "pedra"
    c: str | None = None
    det: dict[str, list] = field(default_factory=dict)  # face -> [(x, y, w, h, cor|None)] em unidades, origem no canto sup. esq. visto de fora
    mt: dict[str, str] = field(default_factory=dict)  # material por face (sobrepõe m)
    cf: dict[str, str] = field(default_factory=dict)  # cor por face
    par: dict = field(default_factory=dict)  # parâmetros do material (musgo, banda, borda)


def C(x, y, z, w, h, d, m="pedra", c=None, det=None, mt=None, cf=None, par=None) -> Cubo:
    return Cubo((x, y, z), (w, h, d), m, c, det or {}, mt or {}, cf or {}, par or {})


@dataclass
class Bloco:
    id: str
    pt: str
    en: str
    preco: int
    cubos: list[Cubo]
    luz: int = 0
    render: str = "opaque"  # opaque | alpha_test | blend
    colisao: bool = True
    gira: bool = True
    mapa: str = "#BBBBBB"
    dica: str = ""


# ----------------------------------------------------------------------------- materiais
def _pad(arr: np.ndarray, rng: np.random.Generator, amp: float) -> np.ndarray:
    return arr + rng.uniform(-amp, amp, arr.shape[:2] + (1,))


def _luz(rgb: np.ndarray, f: float) -> np.ndarray:
    return np.clip(rgb * f, 0, 255)


def pintar(mat: str, w: int, h: int, cor: str | None, face: str, rng: np.random.Generator, padrao: dict) -> np.ndarray:
    """Devolve (h, w, 4) float 0..255 para uma face com `w x h` texels."""
    ys, xs = np.mgrid[0:h, 0:w]
    z = lambda c: np.broadcast_to(c, (h, w, 3)).copy()  # noqa: E731
    horiz = w >= h

    if mat == "liso":
        a = z(hx(cor or "#CCCCCC"))
        a = _pad(a, rng, 3)
    elif mat == "madeira":
        base = hx(cor or "#A3703F")
        a = z(base)
        eixo = ys if horiz else xs
        veio = np.array([(_hash(int(i), face) % 5) - 2 for i in range(int(eixo.max()) + 1)])
        a = a * (1 + 0.045 * veio[eixo])[..., None]
        a = _pad(a, rng, 3)
        if face in ("up", "down"):
            a = a * (1 + 0.03 * ((xs // 2) % 2))[..., None]
    elif mat == "pedra":
        a = z(hx(cor or "#9A9AA3"))
        a = _pad(a, rng, 7)
        r = rng.random((h, w))
        a[r < 0.10] *= 0.80
        a[r > 0.93] *= 1.15
        if padrao.get("musgo"):
            m_ = (ys > h * 0.55) & (rng.random((h, w)) < 0.45)
            a[m_] = a[m_] * 0.4 + hx("#4F8A4B") * 0.6
    elif mat == "papel":
        a = z(hx(cor or "#FFF1DC"))
        a = _pad(a, rng, 2.5)
        a[rng.random((h, w)) < 0.05] *= 0.94
        t = ys / max(h - 1, 1)
        a = a * (1.04 - 0.08 * t)[..., None]
    elif mat == "tecido":
        a = z(hx(cor or "#E58FB0"))
        a = a * (1 + 0.05 * (((xs + ys) % 2) - 0.5))[..., None]
        a = _pad(a, rng, 2)
    elif mat == "laca":
        a = z(hx(cor or "#C8332E"))
        a = _pad(a, rng, 2)
        brilho = ((xs + ys * 2) % 13 == 3) & (ys < h * 0.7)
        a[brilho] = np.clip(a[brilho] * 1.25 + 8, 0, 255)
        a[ys >= h - 1] *= 0.85
    elif mat == "ouro":
        a = z(hx(cor or "#F2C14E"))
        t = (ys / max(h - 1, 1))[..., None]
        a = a * (1.12 - 0.3 * t)
        a[rng.random((h, w)) < 0.07] = [255, 244, 190]
        a = _pad(a, rng, 3)
    elif mat == "ferro":
        a = z(hx(cor or "#6E7380"))
        a = _pad(a, rng, 5)
        a[(xs + ys) % 7 == 0] *= 1.15
    elif mat == "pelo":
        base = hx(cor or "#F3F1F7")
        a = z(base)
        t = (ys / max(h - 1, 1))[..., None]
        a = a * (1 - 0.10 * t) + hx("#D9D3EE") * 0.10 * t
        a = _pad(a, rng, 4)
        r = rng.random((h, w))
        a[r < 0.06] *= 0.93
        a[r > 0.96] = np.clip(a[r > 0.96] * 1.04 + 4, 0, 255)
    elif mat == "sakura":
        pal = [hx("#F7B6CF"), hx("#F29BBC"), hx("#FFD4E4"), hx("#E58FB0"), hx("#FFFFFF")]
        idx = rng.choice(5, size=(h, w), p=[0.42, 0.22, 0.2, 0.12, 0.04])
        a = np.stack([pal[i] for i in idx.ravel()]).reshape(h, w, 3)
    elif mat == "folha":
        pal = [hx("#5E9E5A"), hx("#4C8A4C"), hx("#72B068"), hx("#3C7344")]
        idx = rng.choice(4, size=(h, w), p=[0.4, 0.25, 0.2, 0.15])
        a = np.stack([pal[i] for i in idx.ravel()]).reshape(h, w, 3)
    elif mat == "agua":
        a = z(hx(cor or "#6FB2F2"))
        t = np.abs((xs - w / 2) / max(w / 2, 1))[..., None]
        a = a * (1.1 - 0.12 * t)
        a[rng.random((h, w)) < 0.06] = [220, 240, 255]
    elif mat == "luz":
        base = hx(cor or "#FFD27A")
        cx, cy = (w - 1) / 2, (h - 1) / 2
        d = np.sqrt(((xs - cx) / max(w / 2, 1)) ** 2 + ((ys - cy) / max(h / 2, 1)) ** 2)[..., None]
        a = base * (1 - np.clip(d, 0, 1) * 0.22) + 255 * np.clip(1 - d, 0, 1) * 0.35
        a = _pad(a, rng, 2)
    elif mat == "areia":
        a = z(hx(cor or "#E9DDC0"))
        a = _pad(a, rng, 3)
        if face == "up":
            a[(ys % 2) == 0] *= 0.93
    elif mat == "ceramica":
        a = z(hx(cor or "#F4F6FA"))
        a = _pad(a, rng, 2)
        a[(xs + ys) % 9 == 1] = np.clip(a[(xs + ys) % 9 == 1] * 1.05 + 4, 0, 255)
        if padrao.get("banda") and face not in ("up", "down"):
            band = ys < max(2, h // 6)
            a[band] = hx(padrao["banda"])
    elif mat == "cristal":
        a = z(hx(cor or "#B9A6F0"))
        t = ((xs + ys) / max(w + h - 2, 1))[..., None]
        a = a * (1.15 - 0.35 * t)
        a[((xs - ys) % 9) == 0] = np.clip(a[((xs - ys) % 9) == 0] * 1.2 + 25, 0, 255)
    elif mat == "bambu":
        a = z(hx(cor or "#9CC76B"))
        eixo = ys if not horiz else xs
        a = a * (1 + 0.05 * ((_hash("b", face) + (xs if horiz else ys)) % 2 - 0.5) * 2)[..., None]
        a[(eixo % 8) == 7] *= 0.78
        a = _pad(a, rng, 2.5)
    elif mat == "corda":
        a = z(hx(cor or "#D9C7A0"))
        a = a * (1 + 0.12 * (((xs + ys) % 4 < 2) - 0.5))[..., None]
        a = _pad(a, rng, 3)
    elif mat == "espelho":
        a = z(hx(cor or "#D8EEFF"))
        t = ((xs + ys) / max(w + h - 2, 1))[..., None]
        a = a * (1.05 - 0.15 * t)
        a[((xs + ys) % 9) == 0] = [255, 255, 255]
    elif mat == "telha":
        a = z(hx(cor or "#3D4254"))
        a = _pad(a, rng, 3)
        a[(ys % 4) == 0] *= 0.72
        a[((xs + (ys // 4) * 2) % 6) == 0] *= 0.85
    elif mat == "shoji":
        a = z(hx("#FFF3E0"))
        a = _pad(a, rng, 2)
        madeira = hx("#8B5E34")
        borda = (xs < 2) | (xs >= w - 2) | (ys < 2) | (ys >= h - 2)
        grade = (xs % 8 == 0) | (ys % 8 == 0)
        a[borda | grade] = madeira
    elif mat == "tatame":
        a = z(hx(cor or "#B7C98A"))
        a = _pad(a, rng, 3)
        a[(ys % 2) == 0] *= 0.94
        if face == "up":
            borda = (xs < 2) | (xs >= w - 2)
            a[borda] = hx(padrao.get("borda", "#2F4F45"))
    elif mat == "dango":
        a = z(hx(cor or "#FFD4E4"))
        t = (ys / max(h - 1, 1))[..., None]
        a = a * (1.08 - 0.16 * t)
        a = _pad(a, rng, 2)
    elif mat == "vidro":
        a = z(hx(cor or "#BFE6FF"))
        a = _pad(a, rng, 3)
    else:  # desconhecido: cor lisa
        a = z(hx(cor or "#FF00FF"))
    # contorno de 1 texel: dá a leitura "pixel art" dos cubos pequenos
    if h > 2 and w > 2:
        a[0, :] *= 1.05
        a[-1, :] *= 0.84
        a[:, 0] *= 0.93
        a[:, -1] *= 0.88
    alpha = np.full((h, w, 1), 255.0)
    if mat == "vidro":
        alpha[:] = 150
    return np.clip(np.concatenate([a, alpha], axis=2), 0, 255)


# ----------------------------------------------------------------------------- UV e textura
def _retangulos(cubo: Cubo) -> dict[str, tuple[int, int]]:
    w, h, d = (int(round(v * S)) for v in cubo.s)
    return {"north": (w, h), "south": (w, h), "east": (d, h), "west": (d, h), "up": (w, d), "down": (w, d)}


def empacotar(cubos: list[Cubo]) -> tuple[int, dict[tuple[int, str], tuple[int, int]]]:
    """Empacota todos os retângulos de face em uma textura quadrada; devolve (tamanho, {(cubo, face): (u, v)})."""
    itens = []
    for i, c in enumerate(cubos):
        for f, (w, h) in _retangulos(c).items():
            itens.append((i, f, w, h))
    itens.sort(key=lambda t: (-t[3], -t[2]))
    for tam in (32, 64, 128, 256):
        pos, x, y, linha = {}, 0, 0, 0
        ok = True
        for i, f, w, h in itens:
            if w > tam:
                ok = False
                break
            if x + w > tam:
                x, y, linha = 0, y + linha + 1, 0
            if y + h > tam:
                ok = False
                break
            pos[(i, f)] = (x, y)
            x += w + 1
            linha = max(linha, h)
        if ok:
            return tam, pos
    raise ValueError("textura grande demais (passou de 256x256): simplifique o modelo")


def montar_textura(b: Bloco) -> tuple[Image.Image, int, dict]:
    tam, pos = empacotar(b.cubos)
    img = np.zeros((tam, tam, 4), dtype=float)
    for i, c in enumerate(b.cubos):
        for f, (w, h) in _retangulos(c).items():
            u, v = pos[(i, f)]
            rng = np.random.default_rng(_hash(b.id, i, f))
            mat = c.mt.get(f, c.m)
            cor = c.cf.get(f, c.c)
            patch = pintar(mat, w, h, cor, f, rng, c.par)
            for (dx, dy, dw, dh, dc) in c.det.get(f, []):
                x0, y0 = int(round(dx * S)), int(round(dy * S))
                x1, y1 = min(w, x0 + int(round(dw * S))), min(h, y0 + int(round(dh * S)))
                if x0 >= w or y0 >= h:
                    continue
                if dc is None:
                    patch[y0:y1, x0:x1, 3] = 0
                else:
                    patch[y0:y1, x0:x1, :3] = hx(dc)
                    patch[y0:y1, x0:x1, 3] = 255
            img[v : v + h, u : u + w] = patch
    return Image.fromarray(img.astype(np.uint8), "RGBA"), tam, pos


# ----------------------------------------------------------------------------- caixa e geometria
def caixa(b: Bloco) -> tuple[list[float], list[float]]:
    mn = [min(c.p[k] for c in b.cubos) for k in range(3)]
    mx = [max(c.p[k] + c.s[k] for c in b.cubos) for k in range(3)]
    return mn, mx


def geometria(b: Bloco, tam: int, pos: dict) -> dict:
    cubos = []
    for i, c in enumerate(b.cubos):
        uv = {}
        for f, (w, h) in _retangulos(c).items():
            u, v = pos[(i, f)]
            uv[f] = {"uv": [u, v], "uv_size": [w, h]}
        cubos.append({"origin": [round(c.p[0] - 8, 3), round(c.p[1], 3), round(c.p[2] - 8, 3)], "size": [round(v, 3) for v in c.s], "uv": uv})
    return {
        "format_version": "1.21.0",
        "minecraft:geometry": [
            {
                "description": {"identifier": f"geometry.vulpus_decor_{b.id}", "texture_width": tam, "texture_height": tam},
                "bones": [{"name": "decor", "pivot": [0, 0, 0], "cubes": cubos}],
            }
        ],
    }


def json_bloco(b: Bloco) -> dict:
    mn, mx = caixa(b)
    mn, mx = [max(0.0, v) for v in mn], [min(16.0, v) for v in mx]  # o Bedrock recusa caixa de colisão/seleção fora da célula (0 a 16)
    box = {"origin": [round(mn[0] - 8, 3), round(mn[1], 3), round(mn[2] - 8, 3)], "size": [round(mx[k] - mn[k], 3) for k in range(3)]}
    comp: dict = {
        "minecraft:geometry": f"geometry.vulpus_decor_{b.id}",
        "minecraft:material_instances": {"*": {"texture": f"vulpus_decor_{b.id}", "render_method": b.render, "ambient_occlusion": False, "face_dimming": True}},
        "minecraft:selection_box": box,
        "minecraft:destructible_by_mining": {"seconds_to_destroy": 0.5},
        "minecraft:destructible_by_explosion": {"explosion_resistance": 3},
        "minecraft:map_color": b.mapa,
        "minecraft:light_dampening": 0,
    }
    comp["minecraft:collision_box"] = box if b.colisao else False
    if b.luz:
        comp["minecraft:light_emission"] = b.luz
    desc: dict = {"identifier": f"vulpus:decor_{b.id}"}
    out: dict = {"format_version": "1.21.100", "minecraft:block": {"description": desc, "components": comp}}
    if b.gira:
        desc["traits"] = {"minecraft:placement_direction": {"enabled_states": ["minecraft:cardinal_direction"]}}
        out["minecraft:block"]["permutations"] = [
            {"condition": f"q.block_state('minecraft:cardinal_direction') == '{d}'", "components": {"minecraft:transformation": {"rotation": [0, r, 0]}}}
            for d, r in (("north", 0), ("west", 90), ("south", 180), ("east", 270))
        ]
    return out


# ----------------------------------------------------------------------------- ícone isométrico
def _quadro(c: Cubo, f: str) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    x, y, z = c.p
    w, h, d = c.s
    if f == "north":
        return np.array([x + w, y + h, z]), np.array([-w, 0, 0]), np.array([0, -h, 0])
    if f == "south":
        return np.array([x, y + h, z + d]), np.array([w, 0, 0]), np.array([0, -h, 0])
    if f == "east":
        return np.array([x + w, y + h, z + d]), np.array([0, 0, -d]), np.array([0, -h, 0])
    if f == "west":
        return np.array([x, y + h, z]), np.array([0, 0, d]), np.array([0, -h, 0])
    if f == "up":
        return np.array([x, y + h, z]), np.array([w, 0, 0]), np.array([0, 0, d])
    return np.array([x, y, z + d]), np.array([w, 0, 0]), np.array([0, 0, -d])


def _proj(p: np.ndarray, esc: float, elev: float = math.radians(30)) -> np.ndarray:
    a = (-p[0] + p[2]) / math.sqrt(2)
    bprof = (p[0] + p[2]) / math.sqrt(2)
    return np.array([a * esc, -(p[1] * math.cos(elev) + bprof * math.sin(elev)) * esc])


def icone(b: Bloco, tex: Image.Image, pos: dict, saida_px: int = 64, ss: int = 8) -> Image.Image:
    """Renderiza o bloco visto do noroeste (frente à esquerda): faces de cima, norte e oeste."""
    esc = 20.0 * ss / 4
    T = np.asarray(tex).astype(float)
    # ordem de pintura: do fundo para a frente (maior x+z = mais longe)
    ordem = sorted(range(len(b.cubos)), key=lambda i: (-(b.cubos[i].p[0] + b.cubos[i].s[0] / 2 + b.cubos[i].p[2] + b.cubos[i].s[2] / 2), b.cubos[i].p[1] + b.cubos[i].s[1] / 2))
    W = H = int(40 * esc / 2 * 1.9)
    tela = np.zeros((H, W, 4), dtype=float)
    ox, oy = W / 2, H * 0.58
    for i in ordem:
        c = b.cubos[i]
        for f in ("west", "north", "up"):  # visíveis; em ordem para o contorno ficar certo
            o, A, B = _quadro(c, f)
            p0 = _proj(o, esc) + [ox, oy]
            pa = _proj(o + A, esc) + [ox, oy]
            pb = _proj(o + B, esc) + [ox, oy]
            pc = _proj(o + A + B, esc) + [ox, oy]
            xs = [p0[0], pa[0], pb[0], pc[0]]
            ys = [p0[1], pa[1], pb[1], pc[1]]
            x0, x1 = int(max(0, math.floor(min(xs)))), int(min(W - 1, math.ceil(max(xs))))
            y0, y1 = int(max(0, math.floor(min(ys)))), int(min(H - 1, math.ceil(max(ys))))
            if x1 <= x0 or y1 <= y0:
                continue
            M = np.array([[pa[0] - p0[0], pb[0] - p0[0]], [pa[1] - p0[1], pb[1] - p0[1]]])
            det = np.linalg.det(M)
            if abs(det) < 1e-6:
                continue
            Mi = np.linalg.inv(M)
            gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
            s = Mi[0, 0] * (gx - p0[0]) + Mi[0, 1] * (gy - p0[1])
            t = Mi[1, 0] * (gx - p0[0]) + Mi[1, 1] * (gy - p0[1])
            dentro = (s >= 0) & (s < 1) & (t >= 0) & (t < 1)
            wtx, htx = _retangulos(c)[f]
            u, v = pos[(i, f)]
            tx = np.clip(u + (s * wtx).astype(int), 0, T.shape[1] - 1)
            ty = np.clip(v + (t * htx).astype(int), 0, T.shape[0] - 1)
            cor = T[ty, tx]
            cor[..., :3] *= DIM[f]
            ok = dentro & (cor[..., 3] > 20)
            reg = tela[y0 : y1 + 1, x0 : x1 + 1]
            reg[ok] = cor[ok]
    img = Image.fromarray(np.clip(tela, 0, 255).astype(np.uint8), "RGBA")
    caixa_ = img.getbbox()
    if caixa_ is None:
        return Image.new("RGBA", (saida_px, saida_px))
    img = img.crop(caixa_)
    lado = max(img.size)
    quad = Image.new("RGBA", (lado + 4, lado + 4))
    quad.paste(img, ((lado + 4 - img.size[0]) // 2, (lado + 4 - img.size[1]) // 2))
    return quad.resize((saida_px, saida_px), Image.LANCZOS)


# ----------------------------------------------------------------------------- saída
def gerar(blocos: list[Bloco], raiz: Path) -> list[tuple[Bloco, Image.Image]]:
    rp, bp = raiz / "vulpus_rp", raiz / "vulpus_bp"
    (rp / "models" / "blocks").mkdir(parents=True, exist_ok=True)
    (rp / "textures" / "blocks").mkdir(parents=True, exist_ok=True)
    (rp / "textures" / "vulpus" / "decor").mkdir(parents=True, exist_ok=True)
    (bp / "blocks").mkdir(parents=True, exist_ok=True)
    import json

    icones = []
    for b in blocos:
        resolver(b)
        sobras = diagnosticar(b)
        if sobras:
            raise ValueError("z-fighting não resolvido: " + "; ".join(sobras))
        tex, tam, pos = montar_textura(b)
        tex.save(rp / "textures" / "blocks" / f"decor_{b.id}.png")
        (rp / "models" / "blocks" / f"decor_{b.id}.geo.json").write_text(json.dumps(geometria(b, tam, pos), indent=2) + "\n", encoding="utf-8")
        (bp / "blocks" / f"decor_{b.id}.json").write_text(json.dumps(json_bloco(b), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        ic = icone(b, tex, pos)
        ic.save(rp / "textures" / "vulpus" / "decor" / f"{b.id}.png")
        icones.append((b, ic))
    return icones


# ----------------------------------------------------------------------------- verificação de z-fighting
_NORMAL = {"north": (2, -1), "south": (2, 1), "east": (0, 1), "west": (0, -1), "up": (1, 1), "down": (1, -1)}
EPS_PLANO = 0.05  # faces do mesmo lado mais próximas que isto brigam ("z-fighting"), mesmo com pouca sobreposição


def _face(c: Cubo, f: str) -> tuple[int, float, tuple[int, int], tuple[float, float, float, float]]:
    """(eixo normal, posição do plano, eixos da face, (min_a, max_a, min_b, max_b))."""
    eixo, sinal = _NORMAL[f]
    plano = c.p[eixo] + (c.s[eixo] if sinal > 0 else 0)
    a, b = [k for k in range(3) if k != eixo]
    return eixo, plano, (a, b), (c.p[a], c.p[a] + c.s[a], c.p[b], c.p[b] + c.s[b])


def _dentro(pt: tuple[float, float, float], c: Cubo, tol: float = 1e-6) -> bool:
    return all(c.p[k] + tol < pt[k] < c.p[k] + c.s[k] - tol for k in range(3))


def diagnosticar(b: Bloco) -> list[str]:
    """Acha pares de faces coplanares, voltadas para o mesmo lado, que se sobrepõem E aparecem (não estão dentro de outro cubo)."""
    problemas = []
    n = len(b.cubos)
    for i in range(n):
        for j in range(i + 1, n):
            for f in FACES:
                ei, pi, (a, bb), ri = _face(b.cubos[i], f)
                ej, pj, _, rj = _face(b.cubos[j], f)
                if abs(pi - pj) > EPS_PLANO:
                    continue
                oa = (max(ri[0], rj[0]), min(ri[1], rj[1]))
                ob = (max(ri[2], rj[2]), min(ri[3], rj[3]))
                if oa[0] >= oa[1] - 1e-6 or ob[0] >= ob[1] - 1e-6:
                    continue
                # amostra a região sobreposta, um pouco para fora: se algum ponto não está dentro de outro cubo, a briga aparece
                sinal = _NORMAL[f][1]
                visivel = False
                for ta in (0.15, 0.5, 0.85):
                    for tb in (0.15, 0.5, 0.85):
                        pt = [0.0, 0.0, 0.0]
                        pt[ei] = max(pi, pj) + 0.01 * sinal if sinal > 0 else min(pi, pj) + 0.01 * sinal
                        pt[a] = oa[0] + (oa[1] - oa[0]) * ta
                        pt[bb] = ob[0] + (ob[1] - ob[0]) * tb
                        if not any(_dentro(tuple(pt), c) for k, c in enumerate(b.cubos)):
                            visivel = True
                if visivel:
                    problemas.append(f"{b.id}: cubos {i} e {j} brigam na face {f} (planos {pi:g} e {pj:g}, sobrepõem {oa[1]-oa[0]:.2f}x{ob[1]-ob[0]:.2f})")
    return problemas


RECUO = 0.1  # unidades: o suficiente para o detalhe "vencer" sem a peça maior parecer menor


def _volume(c: Cubo) -> float:
    return c.s[0] * c.s[1] * c.s[2]


def resolver(b: Bloco, maximo: int = 8) -> int:
    """Desfaz o z-fighting: em cada par de faces coplanares visíveis, a peça MAIOR recua `RECUO` naquela face (a menor, o detalhe, vence).
    Repete até o verificador não achar mais nada. Devolve quantos recuos fez."""
    feitos = 0
    for _ in range(maximo):
        achou = False
        n = len(b.cubos)
        for i in range(n):
            for j in range(i + 1, n):
                for f in FACES:
                    ci, cj = b.cubos[i], b.cubos[j]
                    ei, pi, _, ri = _face(ci, f)
                    ej, pj, _, rj = _face(cj, f)
                    if abs(pi - pj) > EPS_PLANO:
                        continue
                    if min(ri[1], rj[1]) - max(ri[0], rj[0]) <= 1e-6 or min(ri[3], rj[3]) - max(ri[2], rj[2]) <= 1e-6:
                        continue
                    # só se a briga aparece (mesma checagem do verificador)
                    fake = Bloco(b.id, "", "", 0, [ci, cj] + [c for k, c in enumerate(b.cubos) if k not in (i, j)])
                    if not any(f in p for p in diagnosticar_par(b, i, j, f)):
                        continue
                    perdedor = ci if (_volume(ci) > _volume(cj) or (_volume(ci) == _volume(cj))) else cj
                    eixo, sinal = _NORMAL[f]
                    p, s = list(perdedor.p), list(perdedor.s)
                    if sinal > 0:
                        s[eixo] -= RECUO
                    else:
                        p[eixo] += RECUO
                        s[eixo] -= RECUO
                    perdedor.p, perdedor.s = tuple(p), tuple(s)
                    feitos += 1
                    achou = True
        if not achou:
            break
    return feitos


def diagnosticar_par(b: Bloco, i: int, j: int, f: str) -> list[str]:
    """Mesma regra de `diagnosticar`, só para um par e uma face (usado por `resolver`)."""
    ei, pi, (a, bb), ri = _face(b.cubos[i], f)
    ej, pj, _, rj = _face(b.cubos[j], f)
    if abs(pi - pj) > EPS_PLANO:
        return []
    oa = (max(ri[0], rj[0]), min(ri[1], rj[1]))
    ob = (max(ri[2], rj[2]), min(ri[3], rj[3]))
    if oa[0] >= oa[1] - 1e-6 or ob[0] >= ob[1] - 1e-6:
        return []
    sinal = _NORMAL[f][1]
    for ta in (0.15, 0.5, 0.85):
        for tb in (0.15, 0.5, 0.85):
            pt = [0.0, 0.0, 0.0]
            pt[ei] = max(pi, pj) + 0.01 * sinal if sinal > 0 else min(pi, pj) + 0.01 * sinal
            pt[a] = oa[0] + (oa[1] - oa[0]) * ta
            pt[bb] = ob[0] + (ob[1] - ob[0]) * tb
            if not any(_dentro(tuple(pt), c) for c in b.cubos):
                return [f]
    return []
