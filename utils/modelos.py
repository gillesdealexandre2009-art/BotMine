"""Modelos (templates) de página: só o VISUAL viaja. Textos, links, músicas, widgets, mídias e dados pessoais nunca entram num modelo
e aplicar um modelo nunca apaga nada que a pessoa escreveu. Puro: o chamador revalida o resultado com utils/pagina_v2.validar."""
from __future__ import annotations

import copy
from typing import Any, Iterable

from utils import pagina_v2 as V

# parte -> rótulo (o editor mostra uma caixinha para cada uma)
PARTES = {
    "layout": "Layout",
    "tema": "Tema, fonte e cor da página",
    "fundo": "Fundo",
    "cores": "Cores",
    "fonte": "Tipografia",
    "cartao": "Cartão (transparência, borda, cantos)",
    "efeitos": "Efeitos e animações",
    "avatar": "Estilo do avatar",
    "banner": "Altura do banner",
    "links": "Estilo da lista de links",
    "player": "Estilo do player de música",
    "digitacao": "Velocidade e estilo da digitação",
}
TAGS_MAX = 6


def tags_validas(tags: Any) -> list[str]:
    saida: list[str] = []
    for t in tags if isinstance(tags, list) else []:
        s = " ".join(str(t).lower().split())[:20]
        if s and all(c.isalnum() or c in " -" for c in s) and s not in saida:
            saida.append(s)
    return saida[:TAGS_MAX]


def extrair(rascunho: dict[str, Any]) -> dict[str, Any]:
    """O que vai para o modelo a partir do rascunho da pessoa: tema da v1 e o v2 SEM mídias."""
    v2 = rascunho.get("v2") or V.padrao()
    v2 = V.sem_midias(v2, V.midias_usadas(v2))
    # conteúdo pessoal fica de fora: o modelo carrega só a forma
    v2["links"], v2["widgets"] = [], []
    v2["musica"]["faixas"] = []
    v2["digitacao"]["textos"], v2["digitacao"]["ativo"] = [], False
    v2["seo"] = V.padrao()["seo"]
    v2["badges"] = V.padrao()["badges"]
    v2["mural"] = V.padrao()["mural"]
    v1 = {k: rascunho.get(k) for k in ("tema", "fonte", "cor", "fundo")}
    fundo = v1.get("fundo")
    return {"v1": {**v1, "fundo": fundo if isinstance(fundo, str) else None}, "v2": v2}


def aplicar(rascunho: dict[str, Any], modelo: dict[str, Any], partes: Iterable[str]) -> dict[str, Any]:
    """Devolve uma CÓPIA do rascunho com só as partes escolhidas trocadas pelas do modelo."""
    partes = {p for p in partes if p in PARTES}
    novo = copy.deepcopy(rascunho)
    m1, m2 = modelo.get("v1") or {}, copy.deepcopy(modelo.get("v2") or V.padrao())
    v2 = novo.setdefault("v2", V.padrao())
    visual, mv = v2.setdefault("visual", {}), m2.get("visual", {})
    if "tema" in partes:
        for k in ("tema", "fonte", "cor"):
            if m1.get(k):
                novo[k] = m1[k]
    if "fundo" in partes:
        novo["fundo"] = m1.get("fundo")
        f = dict(mv.get("fundo", {}))
        f["midia"] = None
        if f.get("tipo") in ("imagem", "video"):
            f["tipo"] = "galeria"
        visual["fundo"] = f
    if "layout" in partes:
        v2["layout"] = m2.get("layout", "classico")
    if "cores" in partes:
        visual["cores"] = mv.get("cores", visual.get("cores"))
    if "fonte" in partes:
        atual, f = dict(visual.get("fonte", {})), mv.get("fonte", {})
        if f.get("familia") and f["familia"] != "personalizada":
            atual["familia"], atual["midia"] = f["familia"], None
        for k in ("tamanho", "espaco"):
            if k in f:
                atual[k] = f[k]
        visual["fonte"] = atual
    if "cartao" in partes:
        visual["cartao"] = mv.get("cartao", visual.get("cartao"))
    if "efeitos" in partes:
        e = dict(mv.get("efeitos", {}))
        e["cursor_midia"] = None
        if e.get("cursor") == "personalizado":
            e["cursor"] = "padrao"
        visual["efeitos"] = e
    if "avatar" in partes:
        visual["avatar"] = {**visual.get("avatar", {}), **{k: mv.get("avatar", {}).get(k) for k in ("forma", "moldura", "tamanho", "borda") if k in mv.get("avatar", {})}}
    if "banner" in partes and "altura" in mv.get("banner", {}):
        visual["banner"] = {**visual.get("banner", {}), "altura": mv["banner"]["altura"]}
    if "links" in partes:
        v2["links_modo"], v2["links_alinhamento"] = m2.get("links_modo", "lista"), m2.get("links_alinhamento", "centro")
    if "player" in partes and "estilo" in m2.get("musica", {}):
        v2.setdefault("musica", {})["estilo"] = m2["musica"]["estilo"]
    if "digitacao" in partes:
        d, md = v2.setdefault("digitacao", {}), m2.get("digitacao", {})
        for k in ("velocidade", "velocidade_apagar", "pausa", "estilo", "loop", "cursor"):
            if k in md:
                d[k] = md[k]
    return novo
