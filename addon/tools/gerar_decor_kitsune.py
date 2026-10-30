#!/usr/bin/env python3
"""Gera os blocos de decoração da LOJA DECORATIVA dos Kitsunes (geometria, textura, ícone, JSON do bloco, nomes e catálogo).

Uso, a partir da pasta addon/:
    python tools/gerar_decor_kitsune.py --previa      # só a prévia em docs/previas (não escreve no addon)
    python tools/gerar_decor_kitsune.py --escrever    # escreve blocos, texturas, modelos, .lang, terrain_texture e o catálogo

Os modelos ficam em tools/decor_modelos.py; o motor (UV, textura procedural e ícone isométrico) em tools/decor_motor.py.
"""
from __future__ import annotations

import json
import shutil
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
import decor_motor as M  # noqa: E402
from decor_modelos import BLOCOS  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
PREVIA = RAIZ / "docs" / "previas" / "decor_kitsune.png"
CATALOGO_JS = RAIZ / "vulpus_bp" / "scripts" / "textos" / "loja_decor_catalogo.js"


def previa(icones, destino: Path, cols: int = 6) -> None:
    cel, rot = 160, 34
    linhas = (len(icones) + cols - 1) // cols
    img = Image.new("RGB", (cols * (cel + 12) + 12, linhas * (cel + rot + 12) + 12), (52, 52, 64))
    d = ImageDraw.Draw(img)
    for n, (b, ic) in enumerate(icones):
        x = 12 + (n % cols) * (cel + 12)
        y = 12 + (n // cols) * (cel + rot + 12)
        fundo = Image.new("RGBA", (cel, cel), (74, 74, 90, 255))
        fundo.alpha_composite(ic.resize((cel, cel), Image.NEAREST))
        img.paste(fundo.convert("RGB"), (x, y))
        d.text((x + 2, y + cel + 2), b.pt, fill=(250, 250, 250))
        d.text((x + 2, y + cel + 16), f"{b.preco} Caudas", fill=(255, 210, 100))
    destino.parent.mkdir(parents=True, exist_ok=True)
    img.save(destino)


def escrever_lang(arq: Path, itens: list[tuple[str, str]]) -> None:
    texto = arq.read_text(encoding="utf-8") if arq.exists() else ""
    if texto and not texto.endswith("\n"):
        texto += "\n"
    for id_, nome in itens:
        chave = f"tile.vulpus:decor_{id_}.name="
        linhas = [l for l in texto.split("\n") if not l.startswith(chave)]
        texto = "\n".join(linhas)
        if texto and not texto.endswith("\n"):
            texto += "\n"
        texto += f"{chave}{nome}\n"
    arq.write_text(texto, encoding="utf-8")


def catalogo_js(blocos) -> str:
    itens = ",\n".join(
        f'  {{ id: "vulpus:decor_{b.id}", nome: {json.dumps(b.pt, ensure_ascii=False)}, preco: {b.preco}, '
        f'icone: "textures/vulpus/decor/{b.id}", dica: {json.dumps(b.dica, ensure_ascii=False)}, luz: {b.luz} }}'
        for b in blocos
    )
    return (
        "// @ts-check\n// GERADO por tools/gerar_decor_kitsune.py (não edite à mão: mude tools/decor_modelos.py e rode o gerador).\n"
        "// Catálogo da LOJA DECORATIVA dos Kitsunes: só blocos de enfeite, comprados com Caudas; a loja não compra de volta.\n\n"
        "/**\n * @typedef {object} ItemDecor\n * @property {string} id       identificador do bloco\n * @property {string} nome     nome em português\n"
        " * @property {number} preco    Caudas por unidade\n * @property {string} icone    textura do ícone (3D) usada nos botões\n"
        " * @property {string} dica     frase curta de apresentação\n * @property {number} luz      luz emitida (0 = nenhuma)\n */\n\n"
        f"/** @type {{readonly ItemDecor[]}} */\nexport const CATALOGO_DECOR = Object.freeze([\n{itens},\n]);\n"
    )


def main(escrever: bool) -> None:
    ids = [b.id for b in BLOCOS]
    assert len(ids) == len(set(ids)), "id repetido nos modelos"
    raiz = RAIZ if escrever else Path(tempfile.mkdtemp(prefix="decor_"))
    icones = M.gerar(BLOCOS, raiz)
    previa(icones, PREVIA)
    if escrever:
        arq = RAIZ / "vulpus_rp" / "textures" / "terrain_texture.json"
        tt = json.loads(arq.read_text(encoding="utf-8"))
        for b in BLOCOS:
            tt["texture_data"][f"vulpus_decor_{b.id}"] = {"textures": f"textures/blocks/decor_{b.id}"}
        arq.write_text(json.dumps(tt, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        escrever_lang(RAIZ / "vulpus_rp" / "texts" / "pt_BR.lang", [(b.id, b.pt) for b in BLOCOS])
        escrever_lang(RAIZ / "vulpus_rp" / "texts" / "en_US.lang", [(b.id, b.en) for b in BLOCOS])
        CATALOGO_JS.write_text(catalogo_js(BLOCOS), encoding="utf-8")
    else:
        shutil.rmtree(raiz, ignore_errors=True)
    print(f"{len(BLOCOS)} blocos; prévia em {PREVIA}" + ("; arquivos escritos no addon." if escrever else " (nada escrito no addon)."))


if __name__ == "__main__":
    main("--escrever" in sys.argv)
