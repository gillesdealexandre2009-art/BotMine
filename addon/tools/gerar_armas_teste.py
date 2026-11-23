#!/usr/bin/env python3
"""Itens de TESTE para calibrar a empunhadura das armas 3D no jogo (machado e lança Kitsune), sem chute.

Por quê: as armas 3D seguram o item com um esqueleto próprio (osso `item_3p` preso ao braço e osso `root_item` na 1ª pessoa), com valores de pose
copiados de outro pacote e de uma regra de espelhamento nunca conferida no jogo. O dono viu o machado "ao contrário" e a lança não apontando.
Aqui saem 8 itens `vulpus:teste_*` (fora do criativo; a equipe pega com /vulpus:armasteste) com combinações diferentes; a pessoa segura cada um,
em 1ª e 3ª pessoa, e diz qual está certo. A resposta vira uma linha em gerar_armas3d.py (ESPELHAR_Z, SINAL_APONTAR_1P ou o sinal da 3ª pessoa).

    machado_a  sem espelhar em z (como era antes)          machado_b  espelhado em z (o que está valendo hoje)
    machado_c  espelhado em z e girado 180° em y            machado_d  sem espelhar e girado 180° em y
    lanca_1    apontar: 1ª pessoa +1, 3ª pessoa -1 (hoje)   lanca_2    1ª pessoa -1, 3ª pessoa -1
    lanca_3    1ª pessoa +1, 3ª pessoa +1                   lanca_4    1ª pessoa -1, 3ª pessoa +1

Uso, a partir de addon/:  python tools/gerar_armas_teste.py --escrever     (escreve só arquivos novos; acrescenta linhas ao lang e ao item_texture)
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.dont_write_bytecode = True

import armas3d_base as B  # noqa: E402
import armas3d_designs as D  # noqa: E402
import gerar_armas3d as G  # noqa: E402

RP, BP = G.RP, G.BP
TEMA = "kitsune"

# id, tipo, parâmetros
VARIANTES = (
    ("machado_a", "axe", {"espelho": False, "giro": 0}, "sem espelhar em z (como era antes)"),
    ("machado_b", "axe", {"espelho": True, "giro": 0}, "espelhado em z (o que vale hoje)"),
    ("machado_c", "axe", {"espelho": True, "giro": 180}, "espelhado em z e girado 180 graus"),
    ("machado_d", "axe", {"espelho": False, "giro": 180}, "sem espelhar e girado 180 graus"),
    ("lanca_1", "spear", {"s1p": 1, "s3p": -1}, "apontar: 1a pessoa +1, 3a pessoa -1 (o que vale hoje)"),
    ("lanca_2", "spear", {"s1p": -1, "s3p": -1}, "apontar: 1a pessoa -1, 3a pessoa -1"),
    ("lanca_3", "spear", {"s1p": 1, "s3p": 1}, "apontar: 1a pessoa +1, 3a pessoa +1"),
    ("lanca_4", "spear", {"s1p": -1, "s3p": 1}, "apontar: 1a pessoa -1, 3a pessoa +1"),
)
NOMES = {"machado": ("Machado", "Axe"), "lanca": ("Lança", "Spear")}


def ident(vid: str) -> str:
    return f"vulpus:teste_{vid}"


def geometrias() -> dict:
    geos = []
    for vid, tipo, p, _ in VARIANTES:
        espelho = p.get("espelho", False)
        g = B.geometria_arma_v2(f"geometry.vulpus.teste_{vid}", D.cubos(TEMA, tipo), D.GRIP_Y[tipo], espelho, D.INCLINACAO_3P[tipo])["minecraft:geometry"][0]
        geos.append(g)
    return {"format_version": "1.12.0", "minecraft:geometry": geos}


def animacoes() -> dict:
    anims = {}
    for vid, tipo, p, _ in VARIANTES:
        s = D.ESCALA_MAO[tipo]
        rot, pos = D.POSE_MAO[D.POSE_DO_TIPO[tipo]]["1p"]
        giro = p.get("giro", 0)
        terceira = {"item_3p": {"scale": s}, "root_item": {"scale": 0}}
        primeira = {"root_item": {"rotation": [rot[0], rot[1] + giro, rot[2]], "position": pos, "scale": D.ESCALA_1P[tipo]}, "item_3p": {"scale": 0}}
        if giro:
            terceira["item_3p"]["rotation"] = [0, giro, 0]
        if tipo == "spear":
            primeira["root_item"]["rotation"] = [rot[0], rot[1], f"{rot[2]} + {p['s1p']} * ({G.VAR_1P})"]
            terceira["item_3p"]["rotation"] = [0, 0, (f"-({G.VAR_3P_GIRO})" if p["s3p"] < 0 else f"({G.VAR_3P_GIRO})")]
            terceira["item_3p"]["position"] = [0, 0, G.VAR_3P_AVANCO]
        anims[f"animation.vulpus.teste.{vid}.terceira_pessoa"] = {"loop": True, "bones": terceira}
        anims[f"animation.vulpus.teste.{vid}.primeira_pessoa"] = {"loop": True, "bones": primeira}
    return {"format_version": "1.10.0", "animations": anims}


def attachable(vid: str, tipo: str) -> dict:
    lanca = tipo == "spear"
    return {
        "format_version": "1.10.0",
        "minecraft:attachable": {"description": {
            "identifier": ident(vid),
            "materials": {"default": "entity_alphatest", "enchanted": "entity_alphatest_glint"},
            "textures": {"default": f"textures/entity/armas/{TEMA}", "enchanted": "textures/misc/enchanted_item_glint"},
            "geometry": {"default": f"geometry.vulpus.teste_{vid}"},
            "animations": {
                "empunhar_primeira_pessoa": f"animation.vulpus.teste.{vid}.primeira_pessoa",
                "empunhar_terceira_pessoa": f"animation.vulpus.teste.{vid}.terceira_pessoa",
                **({"hit": "animation.vulpus.arma.spear.hit", "hit_controller": G.CONTROLADOR_GOLPE} if lanca else {}),
            },
            "scripts": {"animate": [{"empunhar_primeira_pessoa": "c.is_first_person"}, {"empunhar_terceira_pessoa": "!c.is_first_person"}, *(["hit_controller"] if lanca else [])]},
            **({"sound_effects": {"hit": "item.spear.hit"}} if lanca else {}),
            "render_controllers": ["controller.render.item_default"],
        }},
    }


def json_item(vid: str, tipo: str) -> dict:
    """Cópia do item Kitsune (mesmos números da Netherite), com outro id e fora do criativo."""
    base = json.loads((BP / "items" / f"kitsune_{tipo}.json").read_text(encoding="utf-8"))
    texto = json.dumps(base, ensure_ascii=False).replace(f"vulpus:kitsune_{tipo}", ident(vid)).replace(f"vulpus_kitsune_{tipo}", f"vulpus_teste_{vid}")
    texto = texto.replace(f"item.vulpus:kitsune_{tipo}.name", f"item.{ident(vid)}.name")
    d = json.loads(texto)
    d["minecraft:item"]["description"].pop("menu_category", None)
    return d


def nome(vid: str, tipo: str, idioma: int) -> str:
    base = vid.split("_")[0]
    letra = vid.split("_")[1].upper()
    return f"§eTeste {NOMES[base][idioma]} {letra}"


def _grava(p: Path, d: dict) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(d, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def escrever() -> None:
    _grava(RP / "models" / "entity" / "armas3d_teste.geo.json", geometrias())
    _grava(RP / "animations" / "arma3d_teste.animation.json", animacoes())
    for vid, tipo, _, _ in VARIANTES:
        _grava(RP / "attachables" / f"teste_{vid}.json", attachable(vid, tipo))
        _grava(BP / "items" / f"teste_{vid}.json", json_item(vid, tipo))
    # item_texture: inserção textual mínima (o ícone é o do item Kitsune correspondente)
    p = RP / "textures" / "item_texture.json"
    raw = p.read_bytes()
    bom = raw.startswith(b"\xef\xbb\xbf")
    t = raw.decode("utf-8-sig")
    t = re.sub(r'\s*"vulpus_teste_[a-z_0-9]+": \{[^}]*\},?', "", t)  # idempotente
    m = re.search(r'( *)"vulpus_kitsune_spear": \{[^}]*\}', t)
    assert m, "item_texture.json sem vulpus_kitsune_spear"
    novas = "".join(f',\n{m.group(1)}"vulpus_teste_{vid}": {{\n{m.group(1)}  "textures": "textures/vulpus/itens/kitsune_{tipo}"\n{m.group(1)}}}' for vid, tipo, _, _ in VARIANTES)
    t = t.replace(m.group(0), m.group(0) + novas, 1)
    json.loads(t)
    p.write_bytes((b"\xef\xbb\xbf" if bom else b"") + t.encode("utf-8"))
    for arq, idx in (("pt_BR.lang", 0), ("en_US.lang", 1)):
        pl = RP / "texts" / arq
        raw = pl.read_bytes()
        bom = raw.startswith(b"\xef\xbb\xbf")
        linhas = [ln for ln in raw.decode("utf-8-sig").splitlines() if not ln.startswith("item.vulpus:teste_")]
        linhas += [f"item.{ident(vid)}.name={nome(vid, tipo, idx)}" for vid, tipo, _, _ in VARIANTES]
        pl.write_bytes((b"\xef\xbb\xbf" if bom else b"") + ("\n".join(linhas) + "\n").encode("utf-8"))
    print("itens de teste escritos:", ", ".join(v[0] for v in VARIANTES))


if __name__ == "__main__":
    if "--escrever" in sys.argv:
        escrever()
    else:
        for vid, tipo, p, descr in VARIANTES:
            print(f"{vid:10s} {descr}")
