"""Organiza o inventário criativo: cada item/bloco da VULPUS vai para um grupo EXPANSÍVEL ("+") com o nome "VULPUS — ...".

Faz três coisas (tudo idempotente):
  1. `description.menu_category` de cada item/bloco (categoria + grupo);
  2. o catálogo `vulpus_bp/item_catalog/crafting_item_catalog.json`, que é o que faz o grupo virar uma pasta com ícone que abre e fecha (sem ele os itens ficam soltos);
  3. os nomes dos grupos nos textos (`vulpus_rp/texts/*.lang`).
Identificadores de item/bloco nunca mudam. Itens de teste, as forjas ficam fora do criativo (é de propósito).
O ícone de um grupo é sempre um item/bloco CUSTOM da própria VULPUS (usar item do jogo como ícone quebra a abertura do grupo: bug conhecido do Bedrock, MCPE-189368).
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
CATALOGO = BP / "item_catalog" / "crafting_item_catalog.json"
FORMATO_CATALOGO = "1.21.60"

# chave do grupo -> (categoria do criativo, nome que aparece, id do ícone). A ordem aqui é a ordem no criativo.
GRUPOS = {
    # Construção
    "luz": ("construction", "VULPUS — LUZ E LANTERNAS", "decor_lanterna_papel"),
    "esculturas": ("construction", "VULPUS — ESTÁTUAS E ENFEITES", "decor_estatua_raposa"),
    "mobilia": ("construction", "VULPUS — MOBÍLIA", "decor_banco_jardim"),
    "jardim": ("construction", "VULPUS — JARDIM E TAPETES", "decor_jardim_zen"),
    "molduras": ("construction", "VULPUS — MOLDURAS E PLATAFORMAS", "moldura_sakura"),
    # Equipamento: um grupo por coleção (armadura + armas + ferramentas juntas)
    "kitsune": ("equipment", "VULPUS — COLEÇÃO KITSUNE", "kitsune_helmet"),
    "caudas": ("equipment", "VULPUS — NOVE CAUDAS", "caudas_helmet"),
    "cristal": ("equipment", "VULPUS — CRISTAL BOOSTER", "cristal_helmet"),
    "bocchi": ("equipment", "VULPUS — BOCCHI (BOOSTER)", "bocchi_helmet"),
    "cavaleiro": ("equipment", "VULPUS — CAVALEIRO KNT (BOOSTER)", "cavaleiro_helmet"),
    "mikudayo": ("equipment", "VULPUS — MIKUDAYO (BOOSTER)", "mikudayo_helmet"),
    "dragao": ("equipment", "VULPUS — ARMADURA DO DRAGÃO", "dragao_helmet"),
    # Itens
    "discos": ("items", "VULPUS — DISCOS MUSICAIS", "disco_laco_ambar"),
    "utilitarios": ("items", "VULPUS — UTILITÁRIOS", "menu"),
    "arcade": ("items", "VULPUS — MÁQUINAS DO ARCADE", "maquina_skybound_baixo"),
}
CATEGORIAS = ("construction", "equipment", "items")  # ordem das abas no catálogo

COLECOES = ("kitsune", "caudas", "cristal", "bocchi", "cavaleiro", "mikudayo")
PECAS = ("helmet", "chestplate", "leggings", "boots", "sword", "axe", "pickaxe", "shovel", "hoe", "spear", "trident")
FORA = re.compile(r"^(teste_|forja_|jukebox_topo)")  # itens de teste e forjas ficam fora do inventário
# itens que ficam na aba mas SEM pasta (sozinhos, uma pasta não faria sentido)
SEM_PASTA = {"varinha_lamento": "equipment"}

DECOR = {
    "luz": ("decor_candeeiro_raposa", "decor_fogo_fatuo_pote", "decor_lampiao_sakura", "decor_lanterna_papel", "decor_luminaria_lua", "decor_cristal_lua", "decor_poste_praca", "decor_toro_pedra"),
    "esculturas": ("decor_estatua_raposa", "decor_pelucia_kitsune", "decor_cauda_fofa", "decor_torii_mini", "decor_pagode_mini", "decor_bonsai_sakura", "decor_vaso_flores", "decor_jardineira",
                   "decor_shimenawa", "decor_sino_vento", "decor_pergaminho_kitsune", "decor_espelho_lunar", "decor_caixa_oferendas", "decor_dango_prato", "decor_tigela_lotus"),
    "mobilia": ("decor_almofada_laranja", "decor_almofada_lilas", "decor_almofada_rosa", "decor_banco_jardim", "decor_banco_praca", "decor_biombo_shoji", "decor_mesa_baixa", "decor_mesa_piquenique", "decor_painel_bambu"),
    "jardim": ("decor_jardim_zen", "decor_pedra_jardim", "decor_ponte_arco", "decor_tapete_ondas", "decor_tapete_sakura", "decor_tatame"),
}
DECOR_DE = {nome: g for g, nomes in DECOR.items() for nome in nomes}


def grupo_de(tipo: str, nome: str) -> str | None:
    """Chave do grupo (ou None: fora do criativo/continua onde está)."""
    if FORA.match(nome):
        return None
    if tipo == "items":
        if nome.startswith("disco_"):
            return "discos"
        prefixo, _, peca = nome.partition("_")
        if prefixo in COLECOES and peca in PECAS:
            return prefixo
        if nome.startswith("dragao_") or nome == "escama_dragao":
            return "dragao"
        if nome == "menu":
            return "utilitarios"
        return None
    if nome.startswith(("moldura_", "plataforma_")):
        return "molduras"
    if nome.startswith("decor_"):
        return DECOR_DE.get(nome)
    if nome.startswith(("fornalha_", "jukebox_")):
        return "utilitarios"
    if nome.startswith("maquina_"):
        return "arcade"
    return None  # blocos de construção (pastel, papel de parede...) seguem no grupo de concreto do jogo


def _ler(arq: Path) -> tuple[dict, bool, str, str]:
    bruto = arq.read_bytes()
    bom = bruto.startswith(b"\xef\xbb\xbf")
    texto = bruto.decode("utf-8-sig")
    return json.loads(texto), bom, "\r\n" if "\r\n" in texto else "\n", texto


def _gravar(arq: Path, dados: dict, bom: bool, nl: str, texto_antigo: str) -> None:
    novo = json.dumps(dados, indent=2, ensure_ascii=False)
    if texto_antigo.endswith(("\n", "\r\n")):
        novo += "\n"
    arq.write_bytes((b"\xef\xbb\xbf" if bom else b"") + novo.replace("\n", nl).encode("utf-8"))


def montar_catalogo(por_grupo: dict[str, list[str]], sem_pasta: dict[str, list[str]]) -> dict:
    categorias = []
    for cat in CATEGORIAS:
        grupos = []
        for g, (c, nome, icone) in GRUPOS.items():
            if c == cat and por_grupo.get(g):
                grupos.append({"group_identifier": {"icon": f"vulpus:{icone}", "name": f"vulpus:itemGroup.name.vulpus_{g}"}, "items": [f"vulpus:{n}" for n in por_grupo[g]]})
        if sem_pasta.get(cat):
            grupos.append({"items": [f"vulpus:{n}" for n in sem_pasta[cat]]})
        if grupos:
            categorias.append({"category_name": cat, "groups": grupos})
    return {"format_version": FORMATO_CATALOGO, "minecraft:crafting_items_catalog": {"categories": categorias}}


def aplicar(escrever: bool) -> dict[str, list[str]]:
    por_grupo: dict[str, list[str]] = {g: [] for g in GRUPOS}
    sem_pasta: dict[str, list[str]] = {}
    for tipo in ("items", "blocks"):
        for arq in sorted((BP / tipo).glob("*.json")):
            dados, bom, nl, texto = _ler(arq)
            chave = next(k for k in dados if k.startswith("minecraft:"))
            descricao = dados[chave]["description"]
            g = grupo_de(tipo, arq.stem)
            if g is None and arq.stem in SEM_PASTA:
                descricao["menu_category"] = {"category": SEM_PASTA[arq.stem]}
                sem_pasta.setdefault(SEM_PASTA[arq.stem], []).append(arq.stem)
            elif g is None:
                continue
            else:
                cat, _nome, _icone = GRUPOS[g]
                descricao["menu_category"] = {"category": cat, "group": f"vulpus:itemGroup.name.vulpus_{g}"}
                por_grupo[g].append(arq.stem)
            if escrever:
                _gravar(arq, dados, bom, nl, texto)
    if escrever:
        CATALOGO.parent.mkdir(parents=True, exist_ok=True)
        CATALOGO.write_text(json.dumps(montar_catalogo(por_grupo, sem_pasta), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        for lang in ("pt_BR", "en_US"):
            caminho = RP / "texts" / f"{lang}.lang"
            t = caminho.read_bytes().decode("utf-8")
            nl = "\r\n" if "\r\n" in t else "\n"
            linhas = [l for l in t.replace("\r\n", "\n").split("\n") if not l.startswith(("itemGroup.name.vulpus_", "vulpus:itemGroup.name.vulpus_"))]
            while linhas and linhas[-1] == "":
                linhas.pop()
            linhas += [f"itemGroup.name.vulpus_{g}={nome}" for g, (_c, nome, _i) in GRUPOS.items()] + [f"vulpus:itemGroup.name.vulpus_{g}={nome}" for g, (_c, nome, _i) in GRUPOS.items()]
            caminho.write_bytes((nl.join(linhas) + nl).encode("utf-8"))
    return por_grupo


if __name__ == "__main__":
    c = aplicar("--escrever" in sys.argv)
    for g, nomes in c.items():
        print(f"{GRUPOS[g][1]}: {len(nomes)}")
