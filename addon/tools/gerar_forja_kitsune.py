#!/usr/bin/env python3
"""Gera o bloco FORJA KITSUNE (geometria, textura, JSON do bloco, nomes e prévia) com o motor dos blocos decorativos.

Uso, a partir da pasta addon/:
    python tools/gerar_forja_kitsune.py --previa      # só a prévia em docs/previas (não escreve no addon)
    python tools/gerar_forja_kitsune.py --escrever    # escreve bloco, modelo, textura, terrain_texture e .lang

O modelo fica em tools/forja_modelo.py. Não mexe em loja_decor_catalogo.js: a Forja não é vendida. O gerador FALHA se sobrar z-fighting
e limita a caixa de colisão/seleção ao intervalo 0..16 do bloco (o Bedrock recusa o bloco se passar).
Roda no mesmo ambiente do gerar_decor_kitsune.py (precisa de pillow e numpy).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import decor_motor as M  # noqa: E402
from forja_modelo import FORJA  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
ID = "forja_kitsune"
PREVIA = RAIZ / "docs" / "previas" / "forja_kitsune.png"


def renomear(texto: str) -> str:
    """O motor nomeia tudo como decor_<id>; a Forja usa nomes próprios (e fica fora do prefixo vulpus:decor_ da loja)."""
    return texto.replace(f"vulpus:decor_{ID}", f"vulpus:{ID}").replace(f"vulpus_decor_{ID}", f"vulpus_{ID}").replace(f"decor_{ID}", ID)


def caixa_valida(bloco_json: dict) -> None:
    comp = bloco_json["minecraft:block"]["components"]
    for chave in ("minecraft:selection_box", "minecraft:collision_box"):
        c = comp.get(chave)
        if not c:
            continue
        o, s = c["origin"], c["size"]
        assert -8 <= o[0] and o[0] + s[0] <= 8 and 0 <= o[1] and o[1] + s[1] <= 16 and -8 <= o[2] and o[2] + s[2] <= 8, f"{chave} fora de 0..16: {o} {s}"


def escrever_lang(arq: Path, nome: str) -> None:
    texto = arq.read_text(encoding="utf-8") if arq.exists() else ""
    chave = f"tile.vulpus:{ID}.name="
    linhas = [l for l in texto.split("\n") if l and not l.startswith(chave)]
    arq.write_text("\n".join(linhas) + f"\n{chave}{nome}\n", encoding="utf-8")


def main(escrever: bool) -> None:
    b = FORJA
    M.resolver(b)
    sobras = M.diagnosticar(b)
    if sobras:
        raise SystemExit("z-fighting não resolvido: " + "; ".join(sobras))
    tex, tam, pos = M.montar_textura(b)
    geo = json.loads(renomear(json.dumps(M.geometria(b, tam, pos))))
    bloco = json.loads(renomear(json.dumps(M.json_bloco(b))))
    caixa_valida(bloco)
    ic = M.icone(b, tex, pos)
    PREVIA.parent.mkdir(parents=True, exist_ok=True)
    ic.resize((256, 256)).save(PREVIA)
    if escrever:
        rp, bp = RAIZ / "vulpus_rp", RAIZ / "vulpus_bp"
        (rp / "models" / "blocks").mkdir(parents=True, exist_ok=True)
        (rp / "textures" / "blocks").mkdir(parents=True, exist_ok=True)
        (bp / "blocks").mkdir(parents=True, exist_ok=True)
        tex.save(rp / "textures" / "blocks" / f"{ID}.png")
        (rp / "models" / "blocks" / f"{ID}.geo.json").write_text(json.dumps(geo, indent=2) + "\n", encoding="utf-8")
        (bp / "blocks" / f"{ID}.json").write_text(json.dumps(bloco, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        arq = rp / "textures" / "terrain_texture.json"
        tt = json.loads(arq.read_text(encoding="utf-8-sig"))
        tt["texture_data"][f"vulpus_{ID}"] = {"textures": f"textures/blocks/{ID}"}
        arq.write_text(json.dumps(tt, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        escrever_lang(rp / "texts" / "pt_BR.lang", b.pt)
        escrever_lang(rp / "texts" / "en_US.lang", b.en)
    print(f"Forja Kitsune ok (textura {tam}px); prévia em {PREVIA}" + ("; arquivos escritos." if escrever else " (nada escrito no addon)."))


if __name__ == "__main__":
    main("--escrever" in sys.argv)
