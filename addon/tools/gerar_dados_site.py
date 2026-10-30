"""Gera os dados do site público a partir do que já existe no addon e no bot (para o site nunca ficar desatualizado):

    python tools/gerar_dados_site.py

Escreve:
- <site>/data/kitsune.json: estilos de cor (normais e animados, por família), catálogo da LOJA DECORATIVA e as últimas novidades do jogo;
- <site>/img/decor/*.png: os ícones dos 34 blocos decorativos (64x64, pixel art).

O site mora no repositório próprio (Luzdoluar-br/SIteMine). Por padrão o script escreve na pasta irmã ../SiteMine (um clone dele);
use `--site CAMINHO` ou a variável SITE_DIR para outro lugar. Depois é só commitar e dar push lá.

Fontes: addon/vulpus_bp/scripts/cores.js (via node), textos/loja_decor_catalogo.js, textos.CHANGELOG_MC e os ícones do resource pack.
Rode de novo sempre que mudar um estilo, um bloco ou o changelog do jogo.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent.parent  # BotVulpus/
ADDON = RAIZ / "addon"
SITE = Path(os.environ.get("SITE_DIR", RAIZ.parent / "SiteMine"))

# Cores do Minecraft (códigos §) -> hex, para pintar o nome de exemplo no site.
HEX = {
    "1": "#0000AA", "2": "#00AA00", "3": "#00AAAA", "4": "#AA0000", "5": "#AA00AA", "6": "#FFAA00", "7": "#AAAAAA", "8": "#555555",
    "9": "#5555FF", "a": "#55FF55", "b": "#55FFFF", "c": "#FF5555", "d": "#FF55FF", "e": "#FFFF55", "f": "#FFFFFF", "g": "#DDD605",
}


def estilos() -> dict:
    js = (
        'import { TEMAS_COR, FAMILIAS } from "./vulpus_bp/scripts/cores.js";'
        "console.log(JSON.stringify({ temas: TEMAS_COR, familias: FAMILIAS }));"
    )
    saida = subprocess.run(["node", "--input-type=module", "-e", js], cwd=ADDON, capture_output=True, text=True, check=True, encoding="utf-8")
    dados = json.loads(saida.stdout)
    grupos: dict[str, list] = {"normais": [], "animados": []}
    for tid, t in dados["temas"].items():
        if t.get("oculto") or t.get("grupo") == "evento":
            continue
        item = {
            "id": tid, "nome": t["nome"], "familia": t["familia"], "modo": t["modo"],
            "cores": [HEX[c] for c in t["cores"]],
        }
        grupos["animados" if t.get("grupo") == "animado" else "normais"].append(item)
    return {"familias": dados["familias"], **grupos}


def decor() -> list[dict]:
    fonte = (ADDON / "vulpus_bp/scripts/textos/loja_decor_catalogo.js").read_text(encoding="utf-8")
    itens = []
    padrao = re.compile(r'\{ id: "vulpus:decor_(\w+)", nome: "([^"]+)", preco: (\d+), icone: "[^"]+", dica: "([^"]*)", luz: (\d+) \}')
    for m in padrao.finditer(fonte):
        bid, nome, preco, dica, luz = m.groups()
        itens.append({"id": bid, "nome": nome, "preco": int(preco), "dica": dica, "luz": int(luz)})
    if len(itens) < 30:
        sys.exit(f"Só achei {len(itens)} blocos no catálogo: o formato de loja_decor_catalogo.js mudou?")
    return itens


def novidades(maximo: int = 5) -> list[dict]:
    sys.path.insert(0, str(RAIZ))
    import textos  # type: ignore

    saida = []
    for chave, titulo, texto in textos.CHANGELOG_MC[:maximo]:
        limpo = re.sub(r"\*\*|`", "", texto)
        data = re.search(r"(\d{2}/\d{2}/\d{4})", titulo)
        titulo_limpo = re.sub(r"^[^\w]*Minecraft\s*·\s*\d{2}/\d{2}/\d{4}:\s*", "", titulo)
        saida.append({"data": data.group(1) if data else "", "titulo": titulo_limpo, "texto": limpo.strip()})
    return saida


def main() -> None:
    global SITE
    if "--site" in sys.argv:
        SITE = Path(sys.argv[sys.argv.index("--site") + 1])
    if not SITE.is_dir():
        sys.exit(f"Pasta do site não encontrada: {SITE} (clone Luzdoluar-br/SIteMine ao lado ou use --site)")
    itens = decor()
    pasta_img = SITE / "img" / "decor"
    pasta_img.mkdir(parents=True, exist_ok=True)
    for item in itens:
        origem = ADDON / "vulpus_rp/textures/vulpus/decor" / f"{item['id']}.png"
        if not origem.exists():
            sys.exit(f"Sem ícone para {item['id']}: {origem}")
        shutil.copyfile(origem, pasta_img / origem.name)
    (SITE / "data").mkdir(exist_ok=True)
    dados = {"estilos": estilos(), "decor": itens, "novidades": novidades()}
    (SITE / "data" / "kitsune.json").write_text(json.dumps(dados, ensure_ascii=False, indent=1), encoding="utf-8")
    e = dados["estilos"]
    print(f"{len(e['normais'])} estilos normais, {len(e['animados'])} animados, {len(itens)} blocos, {len(dados['novidades'])} novidades")


if __name__ == "__main__":
    main()
