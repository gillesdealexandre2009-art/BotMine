#!/usr/bin/env python3
"""Ícone inteiro (as duas metades) no inventário dos blocos de 2 alturas: jukebox e máquinas do Arcade.

Sem isto o inventário mostra só a metade de baixo do bloco (o ícone de bloco cabe num cubo de 16). Aqui cada bloco de baixo ganha o componente
`minecraft:item_visual`, com uma geometria "item" que junta as duas metades reduzidas à metade (caso 32 unidades de altura vira 16), cada metade com a
sua textura (`material_instance` "baixo" e "topo"). O bloco colocado no mundo não muda.

Rode depois de gerar_jukebox.py e gerar_maquinas.py:   python tools/itens_2_alturas.py
"""
from __future__ import annotations

import copy
import json
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
BP, RP = RAIZ / "vulpus_bp", RAIZ / "vulpus_rp"

# arquivo de geometria, prefixo das geometrias, blocos de baixo e de cima
CONJUNTOS = [
    ("jukebox.geo.json", "geometry.vulpus_jukebox", [("jukebox_baixo", "jukebox_topo")]),
    ("maquina.geo.json", "geometry.vulpus_maquina", [(f"maquina_{t}_baixo", f"maquina_{t}_topo") for t in ("skybound", "backrooms", "hunter")]),
]
ESCALA = 0.5


def reduzir(v, desloca=(0.0, 0.0, 0.0)):
    return [round(v[i] * ESCALA + desloca[i], 4) for i in range(3)]


def juntar(geo_baixo: dict, geo_topo: dict) -> list:
    """Ossos das duas metades, reduzidos; a de cima sobe 8 (metade de 16)."""
    ossos = []
    for geo, parte, subida in ((geo_baixo, "baixo", 0.0), (geo_topo, "topo", 8.0)):
        for osso in copy.deepcopy(geo["bones"]):
            osso["name"] = f"{osso['name']}_{parte}"
            osso.pop("parent", None)
            if "pivot" in osso:
                osso["pivot"] = reduzir(osso["pivot"], (0, subida, 0))
            for c in osso.get("cubes", []):
                c["origin"] = reduzir(c["origin"], (0, subida, 0))
                c["size"] = reduzir(c["size"])
                if "pivot" in c:
                    c["pivot"] = reduzir(c["pivot"], (0, subida, 0))
                for face in c["uv"].values():
                    face["material_instance"] = parte
            ossos.append(osso)
    return ossos


def textura_de(bloco_json: Path) -> str:
    d = json.loads(bloco_json.read_text(encoding="utf-8-sig"))["minecraft:block"]
    return d["components"]["minecraft:material_instances"]["*"]["texture"]


def principal() -> None:
    for arquivo, prefixo, pares in CONJUNTOS:
        caminho = RP / "models" / "blocks" / arquivo
        geo = json.loads(caminho.read_text(encoding="utf-8"))
        por_id = {g["description"]["identifier"]: g for g in geo["minecraft:geometry"]}
        item_id = f"{prefixo}_item"
        novo = {"description": {"identifier": item_id, "texture_width": por_id[f"{prefixo}_baixo"]["description"]["texture_width"],
                                "texture_height": por_id[f"{prefixo}_baixo"]["description"]["texture_height"]},
                "bones": juntar(por_id[f"{prefixo}_baixo"], por_id[f"{prefixo}_topo"])}
        geo["minecraft:geometry"] = [g for g in geo["minecraft:geometry"] if g["description"]["identifier"] != item_id] + [novo]
        caminho.write_text(json.dumps(geo, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        for baixo, topo in pares:
            arq = BP / "blocks" / f"{baixo}.json"
            bruto = arq.read_bytes()
            bom = bruto.startswith(b"\xef\xbb\xbf")
            texto = bruto.decode("utf-8-sig")
            nl = "\r\n" if "\r\n" in texto else "\n"
            d = json.loads(texto)
            d["minecraft:block"]["components"]["minecraft:item_visual"] = {
                "geometry": item_id,
                "material_instances": {
                    "baixo": {"texture": textura_de(arq), "render_method": "opaque"},
                    "topo": {"texture": textura_de(BP / "blocks" / f"{topo}.json"), "render_method": "opaque"},
                },
            }
            saida = json.dumps(d, indent=2, ensure_ascii=False) + "\n"
            arq.write_bytes((b"\xef\xbb\xbf" if bom else b"") + saida.replace("\n", nl).encode("utf-8"))
            print("ok", baixo)


if __name__ == "__main__":
    principal()
