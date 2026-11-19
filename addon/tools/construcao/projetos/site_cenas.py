"""Quatro dioramas-herói do site da VULPUS: toca, ponte, mercado, lago.

Uso:  python site_cenas.py [toca|ponte|mercado|lago|todas]
Gera .mcstructure + render real (Minecraft Creator Tools) em ../.saida/ e, com o acabamento (recorte, brilho, céu), copia o PNG final
para SiteMine/img/cenas/<nome>.png.

Câmera do render "three-quarter": olha do canto (+x, -z): as duas faces da frente são a LESTE (+x) e a NORTE (-z); o fundo é +z e -x.
"""
from __future__ import annotations

import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from construcao.cena import Cena, Paleta, escada, laje, LESTE, OESTE, SUL, NORTE, _norm  # noqa: E402

SAIDA = Path(__file__).resolve().parents[1] / ".saida"
SITE = Path(r"C:\Users\Desktop\Desktop\AREA DE TRABALHO\Projetos\SiteMine\img\cenas")
M = "minecraft:"
LARGURA = 3000  # o render aceita até 3000 px (testado 1600, 2000, 3000)

# ---------------------------------------------------------------- paletas comuns
GRAMA = Paleta([(M + "grass_block", 7), (M + "moss_block", 1.4), (M + "podzol", 1.0), (M + "coarse_dirt", 0.5)], 1)
TERRA = Paleta([(M + "dirt", 5), (M + "coarse_dirt", 2.5), (M + "rooted_dirt", 0.6), (M + "podzol", 0.6)], 2)
ROCHA = Paleta([(M + "stone", 3), (M + "andesite", 3), (M + "cobblestone", 2.2), (M + "tuff", 1.2), (M + "mossy_cobblestone", 1.2)], 3)
PEDRA_CASA = Paleta([(M + "stone_bricks", 5), (M + "cobblestone", 3), (M + "mossy_stone_bricks", 1.6), (M + "andesite", 1.4), (M + "cracked_stone_bricks", 1)], 4)
REBOCO = Paleta([(M + "birch_planks", 4), (M + "smooth_sandstone", 3), (M + "stripped_birch_log", 1.2), (M + "sandstone", 1)], 5)
FOLHA_ABETO = Paleta([(M + "spruce_leaves", 8), (M + "azalea_leaves", 0.0001)], 6)


def ruido(x: float, z: float, s: int = 0) -> float:
    """Ruído suave em [-1, 1] (soma de senos)."""
    return (math.sin(x * 0.21 + s) * 0.5 + math.sin(z * 0.27 + s * 1.7) * 0.3 + math.sin((x + z) * 0.11 + s * 0.6) * 0.35 + math.sin((x - z) * 0.37 + s) * 0.15) / 1.3


def e_opaco(b) -> bool:
    n = _norm(b)[0].replace(M, "")
    ruins = ("stairs", "slab", "fence", "wall", "trapdoor", "door", "lantern", "torch", "leaves", "glass", "water", "grass", "fern", "flower", "bush", "campfire", "rod",
             "chain", "carpet", "pane", "button", "pressure", "sign", "banner", "frame", "ladder", "scaffold", "barrel_", "fire", "candle", "bed", "light", "lily", "bamboo", "vine",
             "moss_carpet", "tulip", "poppy", "dandelion", "allium", "stem", "carrots", "wheat", "farmland", "path", "snow", "head", "pot", "cauldron", "anvil", "composter", "chest")
    return not any(k in n for k in ruins)


def esvaziar(c: Cena) -> int:
    """Tira os blocos inteiramente escondidos (vizinhos opacos nos 4 lados e em cima): não mudam o render e poupam o limite de blocos."""
    rem = []
    for (x, y, z), b in c.blocos.items():
        if not e_opaco(b):
            continue
        if all((q in c.blocos and e_opaco(c.blocos[q])) for q in ((x + 1, y, z), (x - 1, y, z), (x, y, z + 1), (x, y, z - 1), (x, y + 1, z))):
            rem.append((x, y, z))
    for p in rem:
        del c.blocos[p]
    return len(rem)


def terreno(c: Cena, cx: float, cz: float, rx: float, rz: float, prof: int, alt, topo=GRAMA, solo=TERRA, rocha=ROCHA, semente: int = 3, borda: float = 0.16) -> dict:
    """Terreno orgânico: borda irregular, relevo `alt(x,z)` e rocha que afunila por baixo. Devolve {(x,z): y_do_topo}."""
    rnd = random.Random(semente)
    fase = [rnd.random() * 6.28 for _ in range(4)]
    topos = {}
    for x in range(int(cx - rx * 1.3), int(cx + rx * 1.3) + 1):
        for z in range(int(cz - rz * 1.3), int(cz + rz * 1.3) + 1):
            ang = math.atan2((z - cz) / rz, (x - cx) / rx)
            R = 1 + borda * (math.sin(ang * 2 + fase[0]) * 0.5 + math.sin(ang * 3 + fase[1]) * 0.35 + math.sin(ang * 5 + fase[2]) * 0.25)
            f = math.hypot((x - cx) / rx, (z - cz) / rz) / R
            if f > 1:
                continue
            ty = alt(x, z)
            fundo = 1 + int(prof * (1 - f ** 1.5) * (0.75 + 0.25 * math.sin(x * 0.6 + z * 0.45 + fase[3])))
            topos[(x, z)] = ty
            for y in range(ty - fundo, ty + 1):
                if y == ty:
                    c.ponto(x, y, z, topo)
                elif y >= ty - 1 - (1 if f > 0.85 else 0):
                    c.ponto(x, y, z, solo)
                else:
                    c.ponto(x, y, z, rocha)
    return topos


def abeto(c: Cena, topos: dict, x: int, z: int, h: int, rmax: float = 3.5, folha=FOLHA_ABETO, tronco=M + "spruce_log") -> bool:
    """Abeto em camadas (cônico, copa por anéis para poupar blocos). Nasce no chão do mapa `topos`."""
    if (x, z) not in topos:
        return False
    y0 = topos[(x, z)] + 1
    base = y0 + max(2, h // 4)
    for i in range(base - y0 + 1):
        c.ponto(x, y0 + i, z, tronco)
    n = (y0 + h - base)
    for k in range(0, n):
        y = base + k
        t = k / max(1, n - 1)
        r = max(0.0, rmax * (1 - t) ** 0.95) if k % 2 == 0 else max(0.0, rmax * (1 - t) ** 0.95 - 1.0)
        if k == n - 1:
            r = 0
        ri = int(math.ceil(r))
        for dx in range(-ri, ri + 1):
            for dz in range(-ri, ri + 1):
                d = math.hypot(dx, dz)
                if d <= r + 0.35 and (r < 2.4 or d > r - 1.6 or k % 4 == 3):
                    if (x + dx, y, z + dz) not in c.blocos:
                        c.ponto(x + dx, y, z + dz, folha)
    for yy in range(base + 1, y0 + h + 1):
        c.ponto(x, yy, z, folha)
    return True


def arbusto(c: Cena, topos: dict, x: int, z: int, folha=M + "spruce_leaves") -> None:
    if (x, z) in topos:
        y = topos[(x, z)] + 1
        c.ponto(x, y, z, folha)
        if c.rnd.random() < 0.6:
            c.ponto(x + c.rnd.choice((-1, 1)), y, z, folha)


def pedra_solta(c: Cena, topos: dict, x: int, z: int, r: int = 1, rocha=ROCHA) -> None:
    if (x, z) not in topos:
        return
    y = topos[(x, z)] + 1
    for dx in range(-r, r + 1):
        for dz in range(-r, r + 1):
            if (x + dx, z + dz) in topos and math.hypot(dx, dz) <= r + 0.2 and c.rnd.random() < 0.85:
                yy = topos[(x + dx, z + dz)] + 1
                c.ponto(x + dx, yy, z + dz, rocha)
                if math.hypot(dx, dz) < 0.8 and r > 1:
                    c.ponto(x + dx, yy + 1, z + dz, rocha)


def tronco_caido(c: Cena, topos: dict, x: int, z: int, comp: int, eixo: str = "x", log=M + "spruce_log") -> None:
    for i in range(comp):
        xx, zz = (x + i, z) if eixo == "x" else (x, z + i)
        if (xx, zz) in topos:
            c.ponto(xx, topos[(xx, zz)] + 1, zz, (log, {"pillar_axis": "x" if eixo == "x" else "z"}))


def cerca_run(c: Cena, pts: list, y_de, madeira: str = "spruce") -> None:
    """Cerca com conexões explícitas entre vizinhos. pts = [(x,z)], y_de(x,z) = y da cerca."""
    nome = M + madeira + "_fence"
    S = set(pts)
    for (x, z) in pts:
        liga = {M + "connection_east": (x + 1, z) in S, M + "connection_west": (x - 1, z) in S, M + "connection_south": (x, z + 1) in S, M + "connection_north": (x, z - 1) in S}
        # a lib usa chaves "minecraft:connection_*" (ver Cena.poste)
        c.ponto(x, y_de(x, z), z, (nome, {**{k.replace(M, "minecraft:"): v for k, v in liga.items()}, "wood_type": madeira}))


def lanterna_pendente(c: Cena, x: int, y: int, z: int) -> None:
    c.ponto(x, y, z, (M + "lantern", {"hanging": True}))


def porta(c: Cena, x: int, y: int, z: int, direcao: str, madeira: str = "spruce") -> None:
    for up in (False, True):
        c.ponto(x, y + (1 if up else 0), z, (M + madeira + "_door", {"minecraft:cardinal_direction": direcao, "door_hinge_bit": False, "open_bit": False, "upper_block_bit": up}))


def telhado_x(c: Cena, xa: int, xb: int, za: int, zb: int, y: int, pa, cume, tipos=None) -> None:
    """Telhado de duas águas com cumeeira ao longo de x, de escadas misturadas (pa = Paleta de nomes de escada)."""
    larg = zb - za + 1
    for i in range((larg + 1) // 2):
        for x in range(xa, xb + 1):
            n1 = pa.sortear()
            c.ponto(x, y + i, za + i, escada(n1, SUL))
            if zb - i != za + i:
                c.ponto(x, y + i, zb - i, escada(pa.sortear(), NORTE))
            else:
                c.ponto(x, y + i, za + i, cume)


def dossel(c: Cena, xa, xb, y, z, pa) -> None:  # reservado
    pass


# ---------------------------------------------------------------- acabamento (pós-processamento da imagem do render)
def acabamento(png: Path, destino: Path, hora: str, brilho: float = 0.6, margem: int = 90, lua: bool = False, seed: int = 4, vagalumes: int = 0) -> Path:
    """Recorta no objeto, clareia/esquenta (o render do MCT é escuro e o céu é uma cor chapada), troca o fundo por um céu em degradê
    com estrelas e adiciona brilho (bloom) nas luzes quentes. A construção e as sombras do render são preservadas."""
    import numpy as np
    from PIL import Image, ImageFilter

    im = Image.open(png).convert("RGB")
    a = np.asarray(im).astype(np.float32)
    bg = a[4, 4].copy()
    dist = np.abs(a - bg).sum(axis=2)
    mask = dist > 18
    ys, xs = np.where(mask)
    x0, x1, y0, y1 = max(xs.min() - margem, 0), min(xs.max() + margem, a.shape[1]), max(ys.min() - margem, 0), min(ys.max() + margem, a.shape[0])
    a, dist = a[y0:y1, x0:x1], dist[y0:y1, x0:x1]
    h, w, _ = a.shape
    # fundo: alfa suave (a sombra do chão vira sombra no céu)
    from PIL import ImageDraw
    soma = a.sum(axis=2, keepdims=True)
    razao = np.clip(soma / max(1.0, float(bg.sum())), 0, 1.3)
    cand = Image.fromarray(np.where(dist > 46, 0, 255).astype(np.uint8)).copy()  # fundo + sombra suave (quase da cor do fundo)
    ImageDraw.floodfill(cand, (4, 4), 128)
    fundo = (np.asarray(cand) == 128)[..., None]
    fundo = np.asarray(Image.fromarray((fundo[..., 0] * 255).astype(np.uint8)).filter(ImageFilter.MinFilter(3)))[..., None] > 0  # erode 1px: nao come a borda do objeto
    fundo = fundo | (dist[..., None] < 9)  # frestas de folhas/vidro mostram o fundo: tambem viram ceu
    alfa = np.where(fundo, 0.0, 1.0)
    sombra_f = np.where(fundo, np.clip(razao, 0.5, 1.0), 1.0)
    yy = np.linspace(0, 1, h)[:, None, None]
    xx = np.linspace(0, 1, w)[None, :, None]
    if hora == "sunset":
        topo, meio, base = np.array([14, 26, 62.]), np.array([52, 58, 104.]), np.array([238, 128, 52.])
        t = np.clip(yy * 1.15, 0, 1)
        ceu = np.where(t < 0.55, topo + (meio - topo) * (t / 0.55), meio + (base - meio) * ((t - 0.55) / 0.45))
        sol = np.exp(-(((xx - 0.72) / 0.35) ** 2 + ((yy - 0.55) / 0.25) ** 2)) * np.array([120, 60, 10.])
        ceu = np.clip(ceu + sol, 0, 255)
    else:
        topo, base = np.array([4, 8, 26.]), np.array([26, 46, 92.])
        ceu = topo + (base - topo) * np.clip(yy * 1.1, 0, 1) ** 1.2
        ceu = ceu + np.exp(-(((xx - 0.78) / 0.3) ** 2 + ((yy - 0.22) / 0.2) ** 2)) * np.array([18, 28, 46.])
    ceu = np.broadcast_to(ceu, (h, w, 3)).copy()
    rng = np.random.default_rng(seed)
    for _ in range(int(w * h / 7000) if hora == "night" else int(w * h / 26000)):
        sx, sy = rng.integers(0, w), rng.integers(0, int(h * (0.6 if hora == "night" else 0.35)))
        v = rng.uniform(120, 255)
        ceu[sy:sy + 2, sx:sx + 2] = np.maximum(ceu[sy:sy + 2, sx:sx + 2], v)
    if lua:
        cy, cx = int(h * 0.17), int(w * 0.8)
        Y, X = np.ogrid[:h, :w]
        d = np.hypot(X - cx, Y - cy)
        disco = (d < w * 0.035)[..., None]
        halo = np.exp(-(d / (w * 0.09)) ** 2)[..., None] * np.array([50, 62, 90.])
        ceu = np.clip(ceu + halo, 0, 255)
        ceu = np.where(disco, np.array([236, 238, 226.]), ceu)
    # cena: curva de brilho, vibração e tom quente nos meios
    cena = a.copy()
    cena = 255.0 * (np.clip(cena, 0, 255) / 255.0) ** (brilho if hora == "sunset" else brilho * 0.74)
    agua_m = (a[..., 2] > 1.8 * a[..., 0]) & (a[..., 2] > 1.1 * a[..., 1]) & (a[..., 2] > 90)
    gray = cena.mean(axis=2, keepdims=True)
    cena = np.clip(gray + (cena - gray) * 1.22, 0, 255)
    quente = np.array([1.06, 1.0, 0.9]) if hora == "sunset" else np.array([1.0, 1.0, 1.06])
    cena = np.clip(cena * quente, 0, 255)
    if agua_m.any():  # agua do render e azul puro: vira verde-azulado escuro que reflete o ceu
        t = np.clip((a[..., 2:3] - 90.0) / 70.0, 0, 1)
        nova = (np.array([10, 38, 58.]) * (1 - t) + np.array([34, 84, 108.]) * t) * 0.95 + 0.14 * ceu
        cena = np.where(agua_m[..., None], np.clip(nova, 0, 255), cena)
    out = ceu * sombra_f * (1 - alfa) + cena * alfa
    # bloom das luzes: pixels claros e quentes
    lum = cena.mean(axis=2)
    quenteok = (cena[..., 0] > cena[..., 2] * 1.25) & (lum > (120 if hora == "sunset" else 95)) & (alfa[..., 0] > 0.95)
    luz = np.where(quenteok[..., None], cena, 0)
    img_luz = Image.fromarray(np.clip(luz, 0, 255).astype(np.uint8))
    glow = np.asarray(img_luz.filter(ImageFilter.GaussianBlur(w / 170))).astype(np.float32) * 1.2 + np.asarray(img_luz.filter(ImageFilter.GaussianBlur(w / 60))).astype(np.float32) * 2.0 + np.asarray(img_luz.filter(ImageFilter.GaussianBlur(w / 22))).astype(np.float32) * 1.4
    out = np.clip(out + glow * np.array([1.0, 0.72, 0.3]), 0, 255)
    if vagalumes:  # vaga-lumes pintados (pontos de luz com halo) em volta do lago, por cima da cena
        rng2 = np.random.default_rng(seed + 11)
        pts = np.zeros((h, w, 3), np.float32)
        for _ in range(vagalumes):
            fx, fy = int(rng2.uniform(0.22, 0.85) * w), int(rng2.uniform(0.38, 0.8) * h)
            if alfa[min(fy, h - 1), min(fx, w - 1), 0] > 0.5:
                pts[max(fy - 2, 0):fy + 3, max(fx - 2, 0):fx + 3] = np.array([255, 235, 140.])
        pimg = Image.fromarray(pts.astype(np.uint8))
        halo = np.asarray(pimg.filter(ImageFilter.GaussianBlur(w / 160))).astype(np.float32) * 5.0 + np.asarray(pimg.filter(ImageFilter.GaussianBlur(w / 50))).astype(np.float32) * 6.0
        out = np.clip(out + halo + pts, 0, 255)
    # vinheta suave
    v = 1 - 0.28 * (((xx - 0.5) * 1.5) ** 2 + ((yy - 0.5) * 1.3) ** 2)
    out = np.clip(out * v, 0, 255)
    fim = Image.fromarray(out.astype(np.uint8))
    if fim.width > 2400:
        fim = fim.resize((2400, int(fim.height * 2400 / fim.width)), Image.LANCZOS)
    destino.parent.mkdir(parents=True, exist_ok=True)
    fim.save(destino, optimize=True)
    return destino


def limpar_soltas(c: Cena, max_tam: int = 40) -> int:
    """Remove fragmentos soltos de terreno (sobras de rocha embaixo da borda) criados ao esvaziar. Só tira peças pequenas de pedra/terra."""
    terra = ("stone", "andesite", "cobblestone", "tuff", "dirt", "podzol", "moss_block", "grass_block", "gravel")
    n = 0
    for tam, caixa, ex in c.pecas_soltas():
        if (tam <= 12 or (tam <= 150 and caixa[4] <= -1)) and any(k in ex for k in terra):
            x1, y1, z1, x2, y2, z2 = caixa
            for p in [p for p in c.blocos if x1 <= p[0] <= x2 and y1 <= p[1] <= y2 and z1 <= p[2] <= z2 and any(k in _norm(c.blocos[p])[0] for k in terra)]:
                del c.blocos[p]
                n += 1
    return n


def entregar(c: Cena, hora: str, visao: str = "three-quarter", nome_site: str | None = None, **kw) -> dict:
    esvaziar(c)
    limpar_soltas(c)
    r = c.construir(SAIDA, renderizar=False)
    png = SAIDA / f"{c.nome}.png"
    r["png"] = None
    mct = Path.home() / ".vulpus_tools" / "mct"
    import shutil
    npx = shutil.which("npx") or "npx"
    for tentativa in range(5):  # o render baixa texturas da rede: às vezes estoura os 30 s; tentar de novo resolve
        try:
            c._render_mct(mct, npx, r["mcstructure"], png, visao, "plains", hora, LARGURA)
            r["png"] = png
            break
        except Exception as e:  # noqa: BLE001
            print("  render falhou (tentativa %d): %s" % (tentativa + 1, type(e).__name__))
    info = {"blocos": len(c.blocos), "avisos": r["avisos"], "png": r["png"]}
    if r["png"]:
        final = SAIDA / f"{c.nome}_final.png"
        acabamento(Path(r["png"]), final, hora, **kw)
        info["final"] = final
    return info


# ================================================================== A) TOCA
def laje_b(nome: str, em_cima: bool = False) -> tuple:
    return (nome + "_slab", {"minecraft:vertical_half": "top" if em_cima else "bottom"})


TELHA = Paleta([(M + "spruce_planks", 8), (M + "dark_oak_planks", 2.2), (M + "stripped_spruce_log", 0.6)], 11)
LAJE_TELHA = Paleta([(M + "spruce_slab", 8), (M + "dark_oak_slab", 2.2)], 12)


def telhado(c: Cena, eixo: str, a1: int, a2: int, b1: int, b2: int, y0: int, cume=M + "dark_oak_planks") -> None:
    """Telhado de duas aguas feito de cubos escalonados com laje por cima (o render do Creator Tools erra o formato de escadas vizinhas:
    em fileiras viram dentes soltos; cubo + laje sempre sai solido). eixo = direcao da cumeeira; a1..a2 = comprimento; b1..b2 = largura (com beiral)."""
    n = (b2 - b1) // 2
    for i in range(n + 1):
        y = y0 + i
        for a in range(a1, a2 + 1):
            for (b, lado) in ((b1 + i, 0), (b2 - i, 1)):
                if lado == 1 and b2 - i == b1 + i:
                    continue
                pos = (a, y, b) if eixo == "x" else (b, y, a)
                posl = (pos[0], y + 1, pos[2])
                if b1 + i == b2 - i:  # cumeeira
                    c.ponto(*pos, cume)
                    c.ponto(*posl, laje_b(M + "dark_oak"))
                elif i % 3 == 1:
                    c.ponto(*pos, M + "dark_oak_planks")
                    c.ponto(*posl, laje_b(M + "dark_oak"))
                else:
                    c.ponto(*pos, TELHA)
                    c.ponto(*posl, LAJE_TELHA)


def construir_toca() -> Cena:
    c = Cena("toca", semente=21)

    def alt(x, z):
        dcasa = max(0, max(abs(x + 0.5) - 9, abs(z - 5.5) - 8))
        w = min(1.0, dcasa / 6.0)
        morro = max(0, z - 10) * 0.30 + max(0, x - 15) * 0.12 + max(0, -x - 14) * 0.15
        return int(round(w * (1.3 * ruido(x, z, 2) + 0.6) + morro * (0.5 + 0.5 * w)))

    topos = terreno(c, 1, 3, 15, 12, 5, alt, semente=5)

    # ----- casa de enxaimel com empena para a frente (-z): pe de pedra, vigas escuras no plano externo, reboco recuado, janelas com luz
    x0, x1, z0, z1 = -3, 3, 1, 11
    DE = M + "dark_oak_log"
    SP = M + "spruce_log"

    def viga(eixo):
        if eixo == "y":
            return DE if c.rnd.random() < 0.6 else SP
        return ((DE if c.rnd.random() < 0.6 else SP), {"pillar_axis": eixo})

    # pe de pedra (anel mais largo que a parede) e piso
    for x in range(x0 - 1, x1 + 2):
        for z in range(z0 - 1, z1 + 2):
            if x in (x0 - 1, x1 + 1) or z in (z0 - 1, z1 + 1) or x in (x0, x1) or z in (z0, z1):
                c.ponto(x, 1, z, PEDRA_CASA)
    c.caixa(x0 + 1, 1, z0 + 1, x1 - 1, 1, z1 - 1, M + "spruce_planks")
    postes_x, postes_z = [-3, -1, 1, 3], [1, 4, 8, 11]
    YS, YT = 2, 6  # vigas de baixo e de cima
    for y in range(YS, YT + 1):
        for x in range(x0, x1 + 1):
            for z in range(z0, z1 + 1):
                if not (x in (x0, x1) or z in (z0, z1)):
                    continue
                horiz = y in (YS, YT)
                poste = (z in (z0, z1) and x in postes_x) or (x in (x0, x1) and z in postes_z)
                if horiz:
                    c.ponto(x, y, z, viga("x" if z in (z0, z1) else "z"))
                elif poste:
                    c.ponto(x, y, z, viga("y"))
    for y in range(YS + 1, YT):
        for x in range(x0 + 1, x1):
            for z in (z0 + 1, z1 - 1):
                c.ponto(x, y, z, REBOCO)
        for z in range(z0 + 1, z1):
            for x in (x0 + 1, x1 - 1):
                c.ponto(x, y, z, REBOCO)
    for x in range(x0 + 1, x1):
        for z in (z0 + 1, z1 - 1):
            c.ponto(x, YS, z, M + "stripped_spruce_log")
            c.ponto(x, YT, z, M + "dark_oak_planks")
    for z in range(z0 + 1, z1):
        for x in (x0 + 1, x1 - 1):
            c.ponto(x, YS, z, M + "stripped_spruce_log")
            c.ponto(x, YT, z, M + "dark_oak_planks")
    # janelas: vidro no plano recuado, luz quente atras, peitoril e venezianas
    luzes = [M + "glowstone", M + "shroomlight"]
    for i, x in enumerate((-2, 2)):
        for y in (3, 4):
            c.ponto(x, y, z0 + 1, M + "glass")
            c.ponto(x, y, z0 + 2, luzes[i])
        c.ponto(x, YS, z0, laje_b(M + "dark_oak", True))
    for i, z in enumerate((3, 6, 9)):
        for y in (3, 4):
            c.ponto(x1 - 1, y, z, M + "glass")
            c.ponto(x1 - 2, y, z, luzes[i % 2])
            c.ponto(x0 + 1, y, z, M + "glass")
            c.ponto(x0 + 2, y, z, luzes[(i + 1) % 2])
        c.ponto(x1, YS, z, laje_b(M + "dark_oak", True))
        c.ponto(x0, YS, z, laje_b(M + "dark_oak", True))
        for dz in (-1, 1):
            c.ponto(x1, 3, z + dz, (M + "spruce_trapdoor", {"direction": 0, "open_bit": True, "upside_down_bit": False}))
            c.ponto(x1, 4, z + dz, (M + "spruce_trapdoor", {"direction": 0, "open_bit": True, "upside_down_bit": False}))
    for y in (3, 4, 5):
        c.ponto(0, y, z0 + 1, REBOCO)
    porta(c, 0, 2, z0 + 1, "north")
    c.ponto(0, 5, z0 + 1, M + "dark_oak_planks")
    # friso sob o beiral das duas laterais
    for z in range(z0, z1 + 1):
        c.ponto(x0, 7, z, M + "dark_oak_planks")
        c.ponto(x1, 7, z, M + "dark_oak_planks")
    # ----- telhado (cumeeira ao longo de z, de z0-1 a z1+1), beiral de 1 em x
    telhado(c, "z", z0, z1 + 1, x0 - 1, x1 + 1, 7)
    # empena frontal: triangulo de reboco recuado (z0+1) com viga central, tirantes e janela redonda de luz
    for j in range(0, 4):
        for x in range(-(3 - j), (3 - j) + 1):
            borda = abs(x) == 3 - j
            c.ponto(x, 7 + j, z0 + 1, (M + "dark_oak_planks") if borda else REBOCO)
    c.caixa(-2, 7, z0, 2, 7, z0, (DE, {"pillar_axis": "x"}))
    for (x, y) in ((-1, 8), (1, 8)):
        c.ponto(x, y, z0, DE)
    c.ponto(0, 8, z0 + 1, M + "glass")
    c.ponto(0, 8, z0 + 2, M + "glowstone")
    c.ponto(0, 9, z0 + 1, M + "glass")
    c.ponto(0, 9, z0 + 2, M + "shroomlight")
    # ----- varanda: deck, degraus, postes e meia-agua de lajes
    for x in range(-2, 3):
        for z in range(-2, 1):
            c.ponto(x, 1, z, Paleta([(M + "spruce_planks", 4), (M + "dark_oak_planks", 3)], x + 9))
    for x in (-1, 0, 1):
        c.ponto(x, 1, -3, laje_b(M + "stone_brick"))
    for x in (-3, 3):
        for z in (-2, -1, 0):
            c.ponto(x, 1, z, laje_b(M + "cobblestone"))
    for x in (-2, 2):
        c.caixa(x, 2, -2, x, 4, -2, SP)
    for x in range(-2, 3):
        c.ponto(x, 5, -2, (DE, {"pillar_axis": "x"}))
    for x in range(-2, 3):
        c.ponto(x, 5, -3, laje_b(M + "spruce", True))
        c.ponto(x, 6, -2, laje_b(M + "spruce"))
        c.ponto(x, 6, -1, laje_b(M + "spruce", True))
        c.ponto(x, 7, 0, laje_b(M + "spruce"))
    lanterna_pendente(c, -1, 4, -2)
    lanterna_pendente(c, 1, 4, -2)
    c.ponto(2, 2, -1, M + "barrel")
    c.ponto(-2, 2, -1, M + "pumpkin")
    c.ponto(-2, 2, 0, M + "hay_block")
    # ----- chamine de pedra encostada na lateral leste (sobe junto da agua do telhado)
    c.limpar(4, 7, 6, 4, 9, 7)
    for y in range(1, 15):
        cells = [(4, 6), (4, 7), (5, 6), (5, 7)]
        if y <= 3:
            cells += [(4, 5), (4, 8), (5, 5), (5, 8)]
        for (x, z) in cells:
            c.ponto(x, y, z, PEDRA_CASA)
    for (x, z) in ((4, 6), (4, 7), (5, 6), (5, 7)):
        c.ponto(x, 15, z, (M + "cobblestone_wall", {}))
    # ----- caminho de pedra ate os degraus, em curva
    caminho = Paleta([(M + "stone_bricks", 3), (M + "cobblestone", 3), (M + "mossy_cobblestone", 1.5), (M + "gravel", 1.2), (M + "dirt_path", 2)], 12)
    pts = [(0, -4), (0, -5), (1, -6), (1, -7), (0, -8), (-1, -9), (-1, -10), (-2, -11)]
    for (x, z) in pts:
        for dx in ((0, 1) if c.rnd.random() < 0.7 else (0,)):
            if (x + dx, z) in topos:
                c.ponto(x + dx, topos[(x + dx, z)], z, caminho)
        if (x - 1, z) in topos and c.rnd.random() < 0.4:
            c.ponto(x - 1, topos[(x - 1, z)], z, caminho)
    c.poste(-4, -5, altura=5, direcao=(1, 0), braco=2)
    c.poste(4, -9, altura=5, direcao=(-1, 0), braco=2)
    # ----- horta com cerca baixa (postes + trilho de laje) e abobras
    hx0, hx1, hz0, hz1 = 8, 12, -6, -1
    cerca = []
    for x in range(hx0, hx1 + 1):
        cerca += [(x, hz0), (x, hz1)]
    for z in range(hz0 + 1, hz1):
        cerca += [(hx0, z), (hx1, z)]
    cerca = [p for p in cerca if p in topos and p != (hx0, -3)]
    for (x, z) in cerca:
        y = topos[(x, z)] + 1
        c.ponto(x, y, z, laje_b(M + ("mossy_cobblestone" if (x + z) % 3 else "cobblestone")))
        if (x in (hx0, hx1)) and (z in (hz0, hz1)):
            c.ponto(x, y, z, M + "spruce_fence")
            c.ponto(x, y + 1, z, M + "spruce_fence")
    for x in range(hx0 + 1, hx1):
        for z in range(hz0 + 1, hz1):
            if (x, z) not in topos:
                continue
            y = topos[(x, z)]
            c.ponto(x, y, z, M + "coarse_dirt" if (x - hx0) % 2 else M + "podzol")
            if (x - hx0) % 2 == 0 and (z + x) % 3 != 1:
                c.ponto(x, y + 1, z, M + ("pumpkin" if (x * z) % 4 else "carved_pumpkin"))
            elif (x - hx0) % 2 == 1 and z % 2:
                c.ponto(x, y + 1, z, M + "fern")
    # ----- fogueira com banquinhos (oeste)
    fx, fz = -9, -4
    if (fx, fz) in topos:
        y = topos[(fx, fz)]
        for dx in (-1, 0, 1):
            for dz in (-1, 0, 1):
                if (dx or dz) and (fx + dx, fz + dz) in topos:
                    c.ponto(fx + dx, topos[(fx + dx, fz + dz)] + 1, fz + dz, M + "cobblestone" if (dx + dz) % 2 else M + "mossy_cobblestone")
        c.ponto(fx, y, fz, M + "netherrack")
        c.ponto(fx, y + 1, fz, M + "shroomlight")
        c.ponto(fx, y + 2, fz, M + "orange_stained_glass")
        for (bx, bz) in ((fx + 3, fz + 1), (fx - 2, fz - 2)):
            if (bx, bz) in topos:
                c.ponto(bx, topos[(bx, bz)] + 1, bz, M + "spruce_log")
    # ----- floresta de abetos em camadas, atras e nos flancos
    arv = [(-6, 13, 16, 3.6), (0, 14, 19, 4.0), (6, 13, 15, 3.4), (-10, 8, 12, 3.0), (-12, 2, 9, 2.6), (-11, -4, 7, 2.2), (11, 9, 12, 3.0), (13, 3, 8, 2.4)]
    for (x, z, h, r) in arv:
        abeto(c, topos, x, z, h, r)
    for (x, z) in [(-9, 3), (-8, 7), (12, 8), (13, 3), (-5, 11), (9, -9), (-7, -8), (-11, -3)]:
        arbusto(c, topos, x, z)
    for (x, z, r) in [(-11, 0, 1), (12, -9, 1), (-6, -10, 1), (11, 10, 2)]:
        pedra_solta(c, topos, x, z, r)
    tronco_caido(c, topos, -11, 4, 5, "z")
    tronco_caido(c, topos, 6, 11, 4, "x")
    return c


# ================================================================== B) PONTE
PEDRA_PONTE = Paleta([(M + "stone_bricks", 5), (M + "mossy_stone_bricks", 2.2), (M + "cobblestone", 1.6), (M + "cracked_stone_bricks", 1.0), (M + "andesite", 0.8)], 41)
ARCO_PEDRA = Paleta([(M + "stone_bricks", 4), (M + "mossy_stone_bricks", 3), (M + "cracked_stone_bricks", 1.5)], 42)
AGUA = (M + "water", {})
LEITO = Paleta([(M + "gravel", 4), (M + "cobblestone", 2), (M + "mossy_cobblestone", 1.4), (M + "coarse_dirt", 1)], 43)
MARGEM = Paleta([(M + "podzol", 3), (M + "coarse_dirt", 2), (M + "mossy_cobblestone", 1.4), (M + "gravel", 1.2), (M + "moss_block", 1.4), (M + "grass_block", 2)], 44)


def construir_ponte() -> Cena:
    c = Cena("ponte", semente=31)

    def cx(z):  # eixo do riacho (meandro suave, reto sob a ponte)
        t = min(1.0, max(0.0, (abs(z) - 4) / 5.0))
        return 2.2 * math.sin(z * 0.33) * t

    def canal(x, z):
        return abs(x - cx(z)) <= 3.9 + 0.5 * math.sin(z * 0.9) * min(1.0, max(0.0, (abs(z) - 3) / 3.0))

    def alt(x, z):
        if canal(x, z):
            return -2
        d = abs(abs(x - cx(z)) - 3.9)
        livre = min(1.0, math.hypot(x / 11.0, z / 3.5))
        w = min(1.0, max(0.0, d / 3.0)) * min(1.0, max(0.0, livre))
        morro = max(0, z - 6) * 0.32 + max(0, -x - 9) * 0.22 + max(0, x - 11) * 0.12 + max(0, -z - 7) * 0.1
        return int(round(w * (1.0 * ruido(x, z, 7) + 0.4) + morro * (0.4 + 0.6 * w)))

    topos = terreno(c, 0, 0, 17, 11, 4, alt, semente=9)
    for (x, z), y in list(topos.items()):
        if y == -2:
            c.ponto(x, -2, z, LEITO)
            c.ponto(x, -1, z, AGUA)
        elif y <= 1 and any(canal(x + dx, z + dz) for dx in (-1, 0, 1) for dz in (-1, 0, 1)):
            c.ponto(x, y, z, MARGEM)
    # ----- ponte de pedra em arco (vao em x, largura 3 em z)
    abertura = {0: 2, 1: 2, 2: 1, 3: 0, 4: -1}
    topo_borda = {0: 5.0, 1: 5.0, 2: 4.5, 3: 4.0, 4: 3.5, 5: 3.0, 6: 2.5}
    topo_meio = {0: 4.0, 1: 4.0, 2: 3.5, 3: 3.0, 4: 2.5, 5: 2.0, 6: 1.5}
    for ax in range(-5, 6):
        a = abs(ax)
        for z in (-1, 0, 1):
            base = abertura.get(a, 0)
            if a <= 4:
                y_ini = base + 1
            else:
                y_ini = 0
            if z == 0:
                # tabuleiro: pedra + piso de laje
                topo = topo_meio[a]
                ate = int(topo) - 1
                for y in range(y_ini, ate + 1):
                    c.ponto(ax, y, z, ARCO_PEDRA if y == y_ini and a <= 4 else PEDRA_PONTE)
                if topo % 1:
                    c.ponto(ax, ate + 1, z, laje_b(M + "stone_brick"))
                if a <= 3:
                    pass
            else:
                topo = topo_borda[a]
                ate = int(topo) - 1
                for y in range(y_ini, ate + 1):
                    c.ponto(ax, y, z, ARCO_PEDRA if (y == y_ini and a <= 4) else PEDRA_PONTE)
                if topo % 1:
                    c.ponto(ax, ate + 1, z, laje_b(M + "stone_brick"))
    # pilares de ponta (cantos) com luz
    for ax in (-5, 5):
        for z in (-1, 1):
            c.caixa(ax, 0, z, ax, 2, z, PEDRA_PONTE)
            c.ponto(ax, 3, z, M + "shroomlight")
    # lanterna pendurada no vao (corrente + lanterna)
    c.ponto(0, 2, 0, (M + "chain", {"pillar_axis": "y"}))
    c.ponto(0, 1, 0, (M + "lantern", {"hanging": True}))
    c.ponto(2, 0, 0, (M + "chain", {"pillar_axis": "y"})) if False else None
    # ----- caminhos de pedra ate a ponte nas duas margens
    camin = Paleta([(M + "cobblestone", 3), (M + "stone_bricks", 2), (M + "mossy_cobblestone", 2), (M + "gravel", 1.4), (M + "dirt_path", 2)], 45)
    for x in list(range(6, 15)) + list(range(-14, -5)):
        zc = int(round(1.5 * math.sin(x * 0.45))) if abs(x) > 9 else 0
        for z in (zc - 1, zc, zc + 1):
            if (x, z) in topos and topos[(x, z)] >= 0 and abs(zc - z) <= 1 and c.rnd.random() < 0.85:
                c.ponto(x, topos[(x, z)], z, camin)
    # postes de lanterna (pescoco de ganso) nas duas margens
    c.poste(8, -3, altura=5, direcao=(-1, 0), braco=2)
    c.poste(-8, 3, altura=5, direcao=(1, 0), braco=2)
    # ----- vegetacao e pedras
    for (x, z, r) in [(-8, -5, 2), (8, -6, 1), (-6, 5, 1), (9, 5, 2), (5, -7, 1), (-11, -2, 1), (12, -1, 1)]:
        pedra_solta(c, topos, x, z, r, rocha=Paleta([(M + "mossy_cobblestone", 3), (M + "cobblestone", 2), (M + "andesite", 1)], 46))
    for (x, z) in [(-7, 2), (-9, -3), (7, 3), (10, -4), (4, 6), (-4, -6), (6, -5), (-6, -7), (11, 2), (-10, 5), (3, -8)]:
        if (x, z) in topos and topos[(x, z)] >= 0:
            c.ponto(x, topos[(x, z)] + 1, z, M + ("fern" if (x + z) % 2 else "short_grass"))
    for (x, z) in [(-9, 4), (-12, -4), (8, 6), (12, 4), (10, -8), (-5, -9)]:
        arbusto(c, topos, x, z)
    tronco_caido(c, topos, 8, -8, 4, "x")
    arv = [(-9, 9, 11, 3.0), (-1, 10, 14, 3.4), (7, 10, 12, 3.2), (13, 7, 9, 2.6), (-14, 3, 9, 2.6), (-14, -4, 7, 2.2), (15, -3, 7, 2.2)]
    for (x, z, h, r) in arv:
        abeto(c, topos, x, z, h, r)
    return c


# ================================================================== C) MERCADO
LA_CHAIN = lambda eixo: (M + "chain", {"pillar_axis": eixo})  # noqa: E731
PAV = Paleta([(M + "cobblestone", 4), (M + "stone_bricks", 3), (M + "mossy_cobblestone", 1.2), (M + "gravel", 1.4), (M + "andesite", 1.4), (M + "dirt_path", 1.0)], 61)


def barraca(c: Cena, x0: int, z0: int, w: int = 5, prod=None, inverter: bool = False) -> None:
    """Barraca de madeira de frente para o norte (-z): postes escuros, balcao, toldo de la em listras laranja/branca, luz embaixo."""
    prod = prod or [M + "pumpkin", M + "melon", M + "hay_block", M + "pumpkin", M + "barrel"]
    x1 = x0 + w - 1
    for x in (x0, x1):
        c.caixa(x, 1, z0, x, 3, z0, (M + "dark_oak_log"))        # postes da frente
        c.caixa(x, 1, z0 + 2, x, 4, z0 + 2, (M + "dark_oak_log"))  # postes de tras
    c.caixa(x0 + 1, 1, z0 + 2, x1 - 1, 3, z0 + 2, M + "spruce_planks")  # fundo
    for x in range(x0 + 1, x1):
        c.ponto(x, 1, z0 + 1, M + "spruce_planks")  # balcao
        c.ponto(x, 2, z0 + 1, prod[(x - x0) % len(prod)])
    # toldo em listras (fileiras: tras y5, meio y5, frente y4, beiral y4)
    for x in range(x0 - 1, x1 + 2):
        cor = M + ("orange_wool" if (x - x0) % 2 == 0 else "white_wool")
        tapete = M + ("orange_carpet" if (x - x0) % 2 == 0 else "white_carpet")
        c.ponto(x, 5, z0 + 2, cor)
        c.ponto(x, 5, z0 + 1, cor)
        c.ponto(x, 4, z0, cor)
        c.ponto(x, 4, z0 - 1, cor)
        c.ponto(x, 3, z0 - 1, tapete)
    # luz embaixo do toldo e lanterna pendente
    c.ponto(x0 + w // 2, 4, z0 + 1, M + "shroomlight")
    c.ponto(x0 + 1, 3, z0 + 1, (M + "lantern", {"hanging": True})) if False else None
    c.ponto(x0, 4, z0 - 1, cor if False else M + "orange_wool")


def construir_mercado() -> Cena:
    c = Cena("mercado", semente=51)

    def alt(x, z):
        d = math.hypot(x / 1.1, (z - 2) / 0.9)
        w = min(1.0, max(0.0, (d - 13) / 4.0))
        return int(round(w * (1.2 * ruido(x, z, 3) + 1.0)))

    topos = terreno(c, 0, 2, 17, 13, 4, alt, semente=7)
    for (x, z), y in topos.items():
        d = math.hypot(x / 13.0, (z - 2) / 10.5) + 0.12 * ruido(x, z, 9)
        if y == 0 and d < 1.0:
            c.ponto(x, y, z, PAV)
    # ----- torre do relogio (fundos, centro)
    tx, tz = 0, 9
    PED = PEDRA_CASA
    for y in range(1, 9):
        for x in range(tx - 2, tx + 3):
            for z in range(tz - 2, tz + 3):
                if abs(x - tx) == 2 or abs(z - tz) == 2:
                    c.ponto(x, y, z, PED)
    c.oca(tx - 2, 8, tz - 2, tx + 2, 8, tz + 2, M + "stone_bricks", piso=False, teto=False)
    for y in (4, 8):  # cintas de laje
        for x in range(tx - 3, tx + 4):
            for z in range(tz - 3, tz + 4):
                if max(abs(x - tx), abs(z - tz)) == 3:
                    c.ponto(x, y - 1 if y == 4 else y, z, laje_b(M + "stone_brick", True))
    # porta em arco na frente (z = tz-2) e frestas de luz
    c.limpar(tx, 1, tz - 2, tx, 2, tz - 2)
    porta(c, tx, 1, tz - 2, "north")
    c.ponto(tx, 3, tz - 2, M + "dark_oak_planks")
    c.ponto(tx, 3, tz - 3, M + "shroomlight")
    for y in (5, 6):
        for (x, z) in ((tx, tz - 2), (tx + 2, tz), (tx - 2, tz)):
            c.ponto(x, y, z, M + "glowstone")
    for (x, z) in ((tx - 1, tz - 3), (tx + 1, tz - 3)):
        c.ponto(x, 1, z, M + "barrel")
    # estagio do relogio (madeira + reboco)
    for y in range(9, 13):
        for x in range(tx - 2, tx + 3):
            for z in range(tz - 2, tz + 3):
                if abs(x - tx) == 2 or abs(z - tz) == 2:
                    canto = abs(x - tx) == 2 and abs(z - tz) == 2
                    c.ponto(x, y, z, M + "dark_oak_log" if canto else REBOCO)
    for (px, pz, fx, fz) in ((tx, tz - 2, 1, 0), (tx + 2, tz, 0, 1)):  # mostradores (frente norte e leste)
        for a in (-1, 0, 1):
            for b in (-1, 0, 1):
                x, z = (px + a, pz) if fx else (px, pz + a)
                c.ponto(x, 11 + b, z, M + "glowstone")
        cx_, cz_ = (px, pz)
        c.ponto(cx_, 11, cz_, M + "dark_oak_planks")
        c.ponto(cx_ + (1 if fx else 0), 11 if fx else 12, cz_ + (0 if fx else 1) * (-1 if False else 1), M + "dark_oak_planks")
    # campanario aberto + sino + telhado
    for (x, z) in ((tx - 2, tz - 2), (tx + 2, tz - 2), (tx - 2, tz + 2), (tx + 2, tz + 2)):
        c.caixa(x, 13, z, x, 15, z, PED)
    c.oca(tx - 2, 16, tz - 2, tx + 2, 16, tz + 2, M + "dark_oak_planks", piso=True, teto=False)
    c.ponto(tx, 15, tz, (M + "bell", {}))
    c.ponto(tx, 16, tz, (M + "chain", {"pillar_axis": "y"}))
    c.piramide(tx, 17, tz, 3, TELHA, oca=True)
    for i, y in enumerate(range(17, 21)):
        pass
    c.caixa(tx, 21, tz, tx, 22, tz, M + "copper_block")
    c.ponto(tx, 23, tz, M + "lightning_rod")
    # ----- barracas (frente para o norte)
    barraca(c, -11, -3, 5)
    barraca(c, 6, -4, 5, prod=[M + "hay_block", M + "pumpkin", M + "melon", M + "barrel", M + "pumpkin"])
    # festao de correntes com lanternas entre as barracas
    for x in range(-5, 6):
        c.ponto(x, 4, -3, laje_b(M + "dark_oak", True))
    for x in (-4, -1, 2, 4):
        c.ponto(x, 3, -3, M + "shroomlight")
    for x in (-3, 0, 3):
        c.ponto(x, 3, -3, (M + "lantern", {"hanging": True}))
    # ----- mural de avisos (de frente para o norte), com papeis
    bx0, bz = -10, 5
    for x in (bx0, bx0 + 5):
        c.caixa(x, 1, bz, x, 5, bz, M + "dark_oak_log")
    for x in range(bx0 + 1, bx0 + 5):
        for y in range(2, 5):
            c.ponto(x, y, bz, M + "spruce_planks" if (x + y) % 3 else M + "dark_oak_planks")
    papeis = [(bx0 + 1, 3, M + "white_wool"), (bx0 + 2, 4, M + "smooth_sandstone"), (bx0 + 2, 2, M + "white_wool"), (bx0 + 3, 3, M + "birch_planks"), (bx0 + 4, 4, M + "white_wool"), (bx0 + 4, 2, M + "smooth_sandstone")]
    for (x, y, b) in papeis:
        c.ponto(x, y, bz - 1, b)
    c.caixa(bx0 - 1, 5, bz - 1, bx0 + 6, 5, bz + 1, laje_b(M + "dark_oak"))
    c.ponto(bx0 + 2, 6, bz, M + "shroomlight")
    c.ponto(bx0 + 3, 6, bz, M + "shroomlight")
    # ----- poco de pedra com telhadinho
    wx, wz = -2, 0
    for dx in (-1, 0, 1):
        for dz in (-1, 0, 1):
            if dx or dz:
                c.caixa(wx + dx, 0, wz + dz, wx + dx, 1, wz + dz, Paleta([(M + "cobblestone", 3), (M + "mossy_cobblestone", 2), (M + "stone_bricks", 1)], 62))
            else:
                c.ponto(wx, 0, wz, AGUA)
    for dx in (-1, 1):
        c.caixa(wx + dx, 2, wz, wx + dx, 4, wz, M + "dark_oak_log")
    c.caixa(wx - 1, 5, wz, wx + 1, 5, wz, M + "dark_oak_planks")
    for dx in (-1, 0, 1):
        c.ponto(wx + dx, 5, wz - 1, laje_b(M + "spruce"))
        c.ponto(wx + dx, 5, wz + 1, laje_b(M + "spruce"))
        c.ponto(wx + dx, 6, wz, laje_b(M + "dark_oak"))
    c.ponto(wx, 4, wz, (M + "chain", {"pillar_axis": "y"}))
    c.ponto(wx, 3, wz, (M + "lantern", {"hanging": True}))
    # ----- barris, caixotes e abobras
    for (x, z, b) in [(9, -8, M + "barrel"), (10, -8, M + "barrel"), (9, -7, M + "hay_block"), (-12, -7, M + "barrel"), (-11, -8, M + "hay_block"), (-12, 2, M + "barrel"),
                      (5, 3, M + "pumpkin"), (6, 3, M + "pumpkin"), (6, 2, M + "carved_pumpkin"), (-6, 5, M + "hay_block"), (-5, 5, M + "barrel")]:
        if (x, z) in topos:
            c.ponto(x, topos[(x, z)] + 1, z, b)
    # postes de lanterna na praca
    c.poste(-5, -7, altura=5, direcao=(1, 0), braco=2)
    c.poste(2, -9, altura=5, direcao=(-1, 0), braco=2)
    c.poste(9, 4, altura=5, direcao=(-1, 0), braco=2)
    # ----- bordas: abetos, arbustos, pedras
    for (x, z, h, r) in [(-12, 8, 14, 3.2), (-8, 12, 17, 3.8), (7, 12, 15, 3.4), (12, 8, 12, 3.0), (-14, 0, 10, 2.8), (14, 0, 9, 2.6)]:
        abeto(c, topos, x, z, h, r)
    for (x, z) in [(-6, 9), (-9, 6), (8, 9), (12, 4), (-14, -4), (13, -6), (3, -11), (-4, -11)]:
        arbusto(c, topos, x, z)
    for (x, z, r) in [(-13, 4, 1), (14, 3, 1), (-3, -12, 1), (11, -9, 1)]:
        pedra_solta(c, topos, x, z, r)
    return c


# ================================================================== D) LAGO
OUTONO_VAZADO = Paleta([(M + "orange_terracotta", 5), (M + "orange_wool", 1.6), (M + "red_terracotta", 1.6), (M + "orange_concrete_powder", 1.4), (M + "brown_terracotta", 0.8), (M + "air", 3.2)], 72)
AREIA = Paleta([(M + "sand", 3), (M + "gravel", 3), (M + "coarse_dirt", 1.5), (M + "mossy_cobblestone", 1.0), (M + "clay", 0.6)], 73)


def arvore_outono(c: Cena, topos: dict, x: int, z: int, h: int, r: float) -> None:
    """Arvore grande de outono: tronco de carvalho escuro com galhos e copa de lobulos laranja (casca vazada, falhas)."""
    y0 = topos[(x, z)] + 1
    for i in range(h):
        c.ponto(x, y0 + i, z, M + "dark_oak_log")
    for dx in (-1, 0, 1):  # raizes
        for dz in (-1, 0, 1):
            if abs(dx) + abs(dz) == 1 and (x + dx, z + dz) in topos:
                c.ponto(x + dx, topos[(x + dx, z + dz)] + 1, z + dz, (M + "dark_oak_log", {"pillar_axis": "x" if dx else "z"}))
    # galhos
    for (dx, dz) in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        for k in range(1, 4):
            c.ponto(x + dx * k, y0 + h - 4 + k, z + dz * k, (M + "dark_oak_log", {"pillar_axis": "x" if dx else "z"}))
    centros = [(x, y0 + h + 1, z, r), (x + 3, y0 + h - 1, z + 1, r * 0.6), (x - 3, y0 + h - 1, z - 1, r * 0.6)]
    for (cx_, cy, cz_, rr) in centros:
        R = int(rr) + 1
        for dx in range(-R, R + 1):
            for dy in range(-R, R + 1):
                for dz in range(-R, R + 1):
                    d = math.sqrt(dx * dx + (dy * 1.15) ** 2 + dz * dz)
                    if rr - 1.5 < d <= rr + 0.2 and (cx_ + dx, cy + dy, cz_ + dz) not in c.blocos:
                        c.ponto(cx_ + dx, cy + dy, cz_ + dz, OUTONO_VAZADO)


def construir_lago() -> Cena:
    c = Cena("lago", semente=71)
    lx, lz = 1, 1
    rnd = random.Random(5)
    fase = [rnd.random() * 6.28 for _ in range(3)]

    def raio_lago(ang):
        return 7.0 * (1 + 0.16 * (math.sin(ang * 2 + fase[0]) * 0.6 + math.sin(ang * 3 + fase[1]) * 0.4 + math.sin(ang * 5 + fase[2]) * 0.2))

    def dist_lago(x, z):
        ang = math.atan2(z - lz, x - lx)
        return math.hypot(x - lx, (z - lz) * 1.1) - raio_lago(ang)

    def alt(x, z):
        d = dist_lago(x, z)
        if d < 0:
            return -2
        if d < 2.2:
            return 0
        morro = max(0.0, (d - 2.2)) * 0.22
        return int(round(morro * (0.6 + 0.5 * math.sin(x * 0.45 + z * 0.3)) + max(0, z - 9) * 0.2))

    topos = terreno(c, 1, 1, 15, 12, 4, alt, semente=11)
    for (x, z), y in list(topos.items()):
        d = dist_lago(x, z)
        if y == -2:
            c.ponto(x, -2, z, AREIA)
            c.ponto(x, -1, z, AGUA)
        elif d < 2.6:
            c.ponto(x, y, z, AREIA if d < 1.4 else MARGEM)
    # ----- piér de madeira (a partir da margem leste, entrando no lago)
    for x in range(2, 11):
        for z in (1, 2):
            c.ponto(x, 0, z, Paleta([(M + "spruce_planks", 4), (M + "dark_oak_planks", 3), (M + "stripped_spruce_log", 0.4)], 80 + x + z))
    for x in (3, 6, 9):
        for z in (1, 2):
            c.caixa(x, -2, z, x, -1, z, M + "stripped_dark_oak_log")
    for x in range(2, 12):
        c.ponto(x, 0, 0, laje_b(M + "dark_oak", True)) if x % 3 == 0 else None
    # duas lanternas no pier (pescoco de ganso) e luz na ponta
    c.poste(4, 1, altura=5, direcao=(0, -1), braco=2, base=M + "dark_oak_fence", haste=M + "spruce_fence")
    c.poste(9, 2, altura=5, direcao=(0, 1), braco=2, base=M + "dark_oak_fence", haste=M + "spruce_fence")
    c.ponto(2, 1, 1, M + "barrel")
    c.ponto(2, 1, 2, M + "hay_block") if False else None
    # ----- barco ao lado do pier
    for x in range(5, 9):
        for z in (-2, -1):
            c.ponto(x, -1, z, M + "spruce_planks")
    for x in range(5, 9):
        c.ponto(x, 0, -2, laje_b(M + "spruce"))
    for x in range(5, 9):
        c.ponto(x, 0, -1, laje_b(M + "spruce")) if x in (5, 8) else None
    c.ponto(9, 0, -1, laje_b(M + "spruce", True))
    c.ponto(4, 0, -2, laje_b(M + "spruce", True))
    c.ponto(6, 0, -1, (M + "lantern", {}))
    c.ponto(7, 0, -1, M + "barrel")
    c.ponto(8, 0, -1, laje_b(M + "spruce"))
    # ----- arvore de outono grande (margem noroeste) + abetos
    arvore_outono(c, topos, -6, 5, 8, 4.6)
    for (x, z, h, r) in [(-3, 11, 15, 3.4), (4, 11, 17, 3.6), (10, 8, 12, 3.0), (-11, 1, 11, 3.0), (-11, -5, 8, 2.4), (12, 3, 8, 2.4)]:
        abeto(c, topos, x, z, h, r)
    for (x, z, r) in [(-8, -3, 2), (11, -4, 1), (-4, -8, 1), (13, 1, 1)]:
        pedra_solta(c, topos, x, z, r)
    for (x, z) in [(-4, 7), (-10, 1), (12, 1), (9, 8), (5, -9), (-8, -6), (0, 10), (-11, 6), (6, 5)]:
        arbusto(c, topos, x, z)
    tronco_caido(c, topos, -9, 0, 5, "z")
    # juncos na margem e vaga-lumes (end_rod flutuando)
    for (x, z) in [(-5, -3), (-6, -2), (-3, -5), (0, -6), (6, -5), (8, -4), (-4, 7), (-2, 8), (5, 7)]:
        if (x, z) in topos and topos[(x, z)] <= 0:
            c.ponto(x, topos[(x, z)] + 1, z, M + "fern")
    for (x, y, z) in [(-3, 3, 5), (4, 3, 5), (0, 4, 8), (-9, 4, 8)]:
        c.ponto(x, y, z, M + "end_rod")
    return c


# ================================================================== main
CENAS = {
    "toca": ("construir_toca", "sunset", {}),
    "ponte": ("construir_ponte", "sunset", {}),
    "mercado": ("construir_mercado", "night", {}),
    "lago": ("construir_lago", "night", {"lua": True, "vagalumes": 30}),
}


def main() -> None:
    import shutil
    quais = [a for a in sys.argv[1:] if not a.startswith("--")] or ["todas"]
    if "todas" in quais:
        quais = list(CENAS)
    for nome in quais:
        fn, hora, kw = CENAS[nome]
        c = globals()[fn]()
        info = entregar(c, hora, **kw)
        print(nome, "blocos:", info["blocos"], "avisos:", info["avisos"], "final:", info.get("final"))
        if info.get("final") and "--site" in sys.argv:
            SITE.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(info["final"], SITE / f"{nome}.png")


if __name__ == "__main__":
    main()
