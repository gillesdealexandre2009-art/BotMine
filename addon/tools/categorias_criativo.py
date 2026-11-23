"""Organiza o inventário criativo: cada item/bloco da VULPUS vai para um grupo "VULPUS — ...".

Só mexe em `description.menu_category` (e nos textos dos grupos). Identificadores nunca mudam.
Uso: python tools/categorias_criativo.py [--escrever]
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
BP = RAIZ / "vulpus_bp"
RP = RAIZ / "vulpus_rp"

# chave do grupo -> (categoria do criativo, nome que aparece)
GRUPOS = {
    "armaduras": ("equipment", "VULPUS — ARMADURAS"),
    "ferramentas": ("equipment", "VULPUS — FERRAMENTAS"),
    "armas": ("equipment", "VULPUS — ARMAS"),
    "cosmeticos": ("equipment", "VULPUS — COSMÉTICOS"),
    "discos": ("items", "VULPUS — DISCOS MUSICAIS"),
    "decoracao": ("construction", "VULPUS — DECORAÇÃO"),
    "utilitarios": ("items", "VULPUS — UTILITÁRIOS"),
}

PECAS_ARMADURA = ("helmet", "chestplate", "leggings", "boots")
PECAS_FERRAMENTA = ("pickaxe", "shovel", "hoe", "axe")
PECAS_ARMA = ("sword", "spear")
FORA = re.compile(r"^(teste_|dragao_|escama_dragao|forja_|jukebox_topo)")  # itens de teste de desenvolvimento ficam fora do inventário


def grupo_de(tipo: str, nome: str) -> str | None:
    if FORA.match(nome):
        return None
    if tipo == "items":
        if nome.startswith("disco_"):
            return "discos"
        if nome.startswith("reliquia_"):
            return "cosmeticos"
        peca = nome.rsplit("_", 1)[-1]
        if peca in PECAS_ARMADURA:
            return "armaduras"
        if peca in PECAS_FERRAMENTA:
            return "ferramentas"
        if peca in PECAS_ARMA or nome == "varinha_lamento":
            return "armas"
        return "utilitarios"  # menu, escama do dragão...
    if nome.startswith(("decor_", "moldura_", "plataforma_")):
        return "decoracao"
    if nome.startswith(("forja_", "fornalha_", "maquina_", "jukebox_")):
        return "utilitarios"
    return None  # blocos de construção (pastel, papel de parede...) seguem no grupo de concreto do jogo


def aplicar(escrever: bool) -> dict[str, list[str]]:
    contagem: dict[str, list[str]] = {g: [] for g in GRUPOS}
    for tipo in ("items", "blocks"):
        for arq in sorted((BP / tipo).glob("*.json")):
            bruto = arq.read_bytes()
            bom = bruto.startswith(b"\xef\xbb\xbf")
            texto = bruto.decode("utf-8-sig")
            nl = "\r\n" if "\r\n" in texto else "\n"
            dados = json.loads(texto)
            chave = next(k for k in dados if k.startswith("minecraft:"))
            g = grupo_de(tipo, arq.stem)
            if g is None:
                continue
            cat, _ = GRUPOS[g]
            dados[chave]["description"]["menu_category"] = {"category": cat, "group": f"vulpus:itemGroup.name.vulpus_{g}"}
            contagem[g].append(arq.stem)
            if escrever:
                novo = json.dumps(dados, indent=2, ensure_ascii=False)
                if texto.endswith(("\n", "\r\n")):
                    novo += "\n"
                novo = novo.replace("\n", nl)
                arq.write_bytes((b"\xef\xbb\xbf" if bom else b"") + novo.encode("utf-8"))
    if escrever:
        for lang in ("pt_BR", "en_US"):
            caminho = RP / "texts" / f"{lang}.lang"
            t = caminho.read_bytes().decode("utf-8")
            nl = "\r\n" if "\r\n" in t else "\n"
            linhas = [l for l in t.replace("\r\n", "\n").split("\n") if not l.startswith(("itemGroup.name.vulpus_", "vulpus:itemGroup.name.vulpus_"))]
            while linhas and linhas[-1] == "":
                linhas.pop()
            linhas += [f"itemGroup.name.vulpus_{g}={nome}" for g, (_c, nome) in GRUPOS.items()] + [f"vulpus:itemGroup.name.vulpus_{g}={nome}" for g, (_c, nome) in GRUPOS.items()]
            caminho.write_bytes((nl.join(linhas) + nl).encode("utf-8"))
    return contagem


if __name__ == "__main__":
    c = aplicar("--escrever" in sys.argv)
    for g, nomes in c.items():
        print(f"{GRUPOS[g][1]}: {len(nomes)}")
