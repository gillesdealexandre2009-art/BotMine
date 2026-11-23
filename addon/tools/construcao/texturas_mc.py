"""Texturas OFICIAIS do Minecraft Bedrock por bloco, com a textura certa de cada face e a cor de bioma.

Fonte: Mojang/bedrock-samples (`resource_pack/blocks.json`, `textures/terrain_texture.json` e os arquivos .png/.tga),
baixada uma vez para `tools/.cache_blocos/oficial/` e reaproveitada depois (sem internet nas próximas execuções).

    from construcao.texturas_mc import faces
    f = faces("oak_stairs")      # {"up": RGBA 16x16, "down": ..., "side": ...} floats 0..1, já tingidos

Ordem de resolução do nome do bloco: blocks.json -> chave igual em terrain_texture.json -> peça derivada
(escada, laje, cerca, muro, porta, alçapão, botão, placa de pressão: usa o material do bloco inteiro) -> tabela manual
(`previa_voxel.ALIAS`) -> None (quem chama decide a cor de reserva). Nunca inventa textura: sem achar, devolve None.
"""
from __future__ import annotations

import json
import re
import time
import urllib.error
import urllib.request
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image

BASE = "https://cdn.jsdelivr.net/gh/Mojang/bedrock-samples@main/resource_pack/"
PASTA = Path(__file__).resolve().parents[1] / ".cache_blocos" / "oficial"
UA = {"User-Agent": "VulpusPrevia/1.0"}

# Cor de bioma (planície, valores clássicos do jogo). O pacote entrega grama/folha/água em cinza.
TINT = {
    "grass": (121, 192, 90), "foliage": (89, 174, 48), "birch": (128, 167, 85), "spruce": (97, 153, 97),
    "water": (63, 118, 228), "vine": (89, 174, 48), "lily": (32, 128, 48), "cherry": (255, 255, 255),
}

SUFIXOS = ("_double_slab", "_fence_gate", "_pressure_plate", "_stairs", "_slab", "_fence", "_wall", "_trapdoor", "_door", "_button", "_sign", "_hanging_sign")


def _jsonc(nome: str) -> dict:
    s = (PASTA / nome).read_text(encoding="utf-8-sig")
    return json.loads(re.sub(r"^\s*//.*$", "", s, flags=re.M))


def _baixar(rel: str, destino: Path) -> bool:
    """Baixa uma vez. Só 404 vira marcador de 'não existe' (arquivo vazio); falha de rede/limite tenta de novo e NÃO é lembrada."""
    if destino.exists():
        if destino.stat().st_size > 0:
            return True
        if not destino.name.endswith(".naoexiste"):
            destino.unlink()  # resto de uma falha antiga: tenta de novo
    marcador = destino.with_name(destino.name + ".naoexiste")
    if marcador.exists():
        return False
    destino.parent.mkdir(parents=True, exist_ok=True)
    for tentativa in range(4):
        try:
            req = urllib.request.Request(BASE + rel, headers=UA)
            dados = urllib.request.urlopen(req, timeout=30).read()
            if dados:
                destino.write_bytes(dados)
                return True
        except urllib.error.HTTPError as e:
            if e.code == 404:
                marcador.write_bytes(b"")
                return False
        except Exception:
            pass
        time.sleep(0.6 * (tentativa + 1))
    return False


@lru_cache(maxsize=1)
def _dados() -> tuple[dict, dict, dict]:
    PASTA.mkdir(parents=True, exist_ok=True)
    for rel in ("blocks.json", "textures/terrain_texture.json", "textures/flipbook_textures.json"):
        _baixar(rel, PASTA / Path(rel).name)
    blocos = _jsonc("blocks.json")
    terreno = _jsonc("terrain_texture.json")["texture_data"]
    flip = {f["flipbook_texture"].rsplit("/", 1)[-1]: f for f in _jsonc("flipbook_textures.json")}
    return blocos, terreno, flip


def _primeira(entrada) -> tuple[str | None, str | None]:
    """(caminho 'textures/blocks/x', cor de tinta) do primeiro item de uma entrada de terrain_texture."""
    t = entrada.get("textures") if isinstance(entrada, dict) else entrada
    if isinstance(t, list):
        t = t[0] if t else None
    tint = None
    if isinstance(t, dict):
        tint = t.get("tint_color") or t.get("overlay_color")
        t = t.get("path")
    return t, tint


def _imagem(caminho: str) -> Image.Image | None:
    """16x16 RGBA do arquivo do pacote (.png ou .tga); sprite animado = 1º quadro."""
    nome = caminho.rsplit("/", 1)[-1]
    for ext in ("png", "tga"):
        arq = PASTA / "img" / f"{nome}.{ext}"
        if _baixar(f"{caminho}.{ext}", arq):
            try:
                im = Image.open(arq).convert("RGBA")
            except Exception:
                continue
            lado = min(im.width, im.height)
            im = im.crop((0, 0, lado, lado))
            return im.resize((16, 16), Image.NEAREST) if lado != 16 else im
    return None


def _tingir(im: Image.Image, cor: tuple[int, int, int]) -> Image.Image:
    a = np.asarray(im, dtype=np.float32)
    a[..., :3] = a[..., :3] * np.array(cor, np.float32) / 255.0
    return Image.fromarray(a.astype(np.uint8), "RGBA")


def _tinta_do_bloco(n: str, chave: str) -> tuple[int, int, int] | None:
    c = f"{n} {chave}"
    if "birch" in n and "leaves" in n:
        return TINT["birch"]
    if "spruce" in n and "leaves" in n:
        return TINT["spruce"]
    if "cherry" in n or "azalea" in n:
        return None  # folhas de cerejeira/azaleia já vêm coloridas
    if "leaves" in n:
        return TINT["foliage"]
    if n in ("vine", "glow_lichen") or n.startswith("vine"):
        return TINT["vine"]
    if "waterlily" in n or "lily_pad" in n:
        return TINT["lily"]
    if "water" in n and "bucket" not in n:
        return TINT["water"]
    if n in ("grass_block", "grass", "short_grass", "tall_grass", "fern", "large_fern", "sugar_cane", "grass_path") and "side" not in chave and "path" not in c:
        return TINT["grass"]
    return None


def _candidatos(n: str) -> list[str]:
    """Nomes de bloco a tentar para peças derivadas (oak_stairs -> oak_planks, stone_brick_stairs -> stone_bricks…)."""
    base = n
    for suf in SUFIXOS:
        if n.endswith(suf):
            base = n[: -len(suf)]
            break
    out = [n]
    if base != n:
        out += [base, base + "_planks", base + "s", base + "_block", "polished_" + base, base + "_bricks", base.replace("_brick", "_bricks"),
                base.replace("_tile", "_tiles"), base.replace("smooth_", "") + "_block", base + "_cut", "cut_" + base, base.replace("waxed_", "")]
    out.append(n.replace("waxed_", ""))
    return out


def _escolher(entrada) -> dict[str, str]:
    """blocks.json 'textures' -> {face: chave}. Aceita string, ou dict com up/down/side/north/south/east/west."""
    t = entrada.get("textures") if isinstance(entrada, dict) else None
    if isinstance(t, str):
        return {"up": t, "down": t, "side": t}
    if isinstance(t, dict):
        lado = t.get("side") or t.get("north") or t.get("south") or t.get("east") or t.get("west") or t.get("up") or t.get("down")
        return {"up": t.get("up") or lado, "down": t.get("down") or lado, "side": lado}
    return {}


@lru_cache(maxsize=4096)
def faces(nome: str) -> dict[str, np.ndarray] | None:
    """{'up','down','side'}: RGBA 16x16 float32 (0..1) já tingidos, ou None se o pacote não tem esse bloco."""
    blocos, terreno, _ = _dados()
    n = ALIAS_NOME.get(nome.replace("minecraft:", ""), nome.replace("minecraft:", ""))
    if n in ESPECIAIS:
        return ESPECIAIS[n]()
    for cand in _candidatos(n):
        mapa = _escolher(blocos.get(cand))
        if not mapa and cand in terreno:
            mapa = {"up": cand, "down": cand, "side": cand}
        if not mapa:
            continue
        saida: dict[str, np.ndarray] = {}
        for face, chave in mapa.items():
            entrada = terreno.get(chave)
            caminho, tint_json = _primeira(entrada) if entrada else (None, None)
            if not caminho:
                continue
            im = _imagem(caminho)
            if im is None:
                continue
            cor = _tinta_do_bloco(cand, chave)
            if cand == "grass_block" and face == "side":
                # lado da grama: terra com a borda verde (overlay) por cima
                over = _imagem("textures/blocks/grass_side_carried") or None
                if over is not None:
                    im = _tingir_sobre(im, over)
            elif cor is not None:
                im = _tingir(im, cor)
            saida[face] = np.asarray(im, dtype=np.float32) / 255.0
        if saida:
            lado = saida.get("side")
            for f in ("up", "down", "side"):
                saida.setdefault(f, lado if lado is not None else next(iter(saida.values())))
            return saida
    return None


def _tingir_sobre(base: Image.Image, over: Image.Image) -> Image.Image:
    """Camada de grama (cinza com alfa) tingida de verde por cima da terra."""
    topo = _tingir(over, TINT["grass"])
    return Image.alpha_composite(base, topo)


def _grass_block() -> dict[str, np.ndarray] | None:
    topo = _imagem("textures/blocks/grass_top")
    terra = _imagem("textures/blocks/dirt")
    borda = _imagem("textures/blocks/grass_side_carried") or _imagem("textures/blocks/grass_side")
    if topo is None or terra is None:
        return None
    lado = _tingir_sobre(terra, borda) if borda is not None else terra
    arr = lambda im: np.asarray(im, dtype=np.float32) / 255.0  # noqa: E731
    return {"up": arr(_tingir(topo, TINT["grass"])), "down": arr(terra), "side": arr(lado)}


# blocos que o blocks.json não descreve (ou que precisam de montagem própria)
ESPECIAIS = {"grass_block": _grass_block}

# nomes de bloco que o pacote vanilla chama de outro jeito
ALIAS_NOME = {"iron_chain": "chain", "waxed_iron_chain": "chain"}
