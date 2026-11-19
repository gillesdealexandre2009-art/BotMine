"""Modelos prontos da VULPUS (para quem não quer montar do zero). São só o visual: cores, layout, fonte, fundo e efeitos.
Entram na vitrine de modelos como "VULPUS" (user_id 0) e ninguém consegue editar ou apagar."""
from __future__ import annotations

from typing import Any

from utils import pagina_v2 as V

# (nome, descrição, tags, v1 {tema, fonte, cor, fundo}, v2 parcial)
OFICIAIS: list[tuple[str, str, list[str], dict[str, Any], dict[str, Any]]] = [
    ("Toca da Vulpus", "O clássico: madeira quente, brasa e um toque de fogueira.", ["madeira", "classico", "quente"],
     {"tema": "madeira", "fonte": "alegreya", "cor": "#e5731c", "fundo": "cena-toca"},
     {"layout": "classico", "visual": {"fundo": {"tipo": "galeria", "galeria": "cena-toca", "escurecer": 45}, "cores": {"texto": "#efe3cb", "cartao": "#231910", "destaque": "#e5731c"}, "efeitos": {"fundo": "brasas", "entrada": "subir"}}}),
    ("Noite estrelada", "Céu escuro com estrelas, cartão de vidro e abas.", ["noite", "estrelas", "moderno"],
     {"tema": "noite", "fonte": "nunito", "cor": "#7aa7ff", "fundo": None},
     {"layout": "moderno", "visual": {"fundo": {"tipo": "gradiente", "cor": "#070d1a", "cor2": "#1a2a4d", "angulo": 180}, "cores": {"texto": "#eaf0ff", "cartao": "#0f1a2b", "destaque": "#7aa7ff", "destaque2": "#b58cff"}, "cartao": {"opacidade": 60, "desfoque": 16}, "efeitos": {"fundo": "estrelas", "nome": "brilho"}}, "abas": {"ativo": True}}),
    ("Floresta viva", "Verde profundo com vaga-lumes e tipografia elegante.", ["floresta", "elegante", "natureza"],
     {"tema": "floresta", "fonte": "alegreya", "cor": "#9be37a", "fundo": "cena-lago"},
     {"layout": "elegante", "visual": {"fundo": {"tipo": "galeria", "galeria": "cena-lago", "escurecer": 55}, "cores": {"texto": "#e4ecd9", "cartao": "#14231a", "destaque": "#9be37a"}, "efeitos": {"fundo": "vaga-lumes", "entrada": "fade"}}}),
    ("Brasa e portfólio", "Duas colunas escuras com laranja: ótimo para mostrar projetos.", ["portfolio", "escuro", "projetos"],
     {"tema": "brasa", "fonte": "nunito", "cor": "#ff8a3d", "fundo": None},
     {"layout": "portfolio", "visual": {"fundo": {"tipo": "cor", "cor": "#120a08"}, "cores": {"texto": "#f5e3d3", "cartao": "#1d1210", "destaque": "#ff8a3d"}, "cartao": {"opacidade": 90, "borda_estilo": "solida"}, "efeitos": {"fundo": "nenhum"}}}),
    ("Neve minimalista", "Claro, limpo e sem enfeite: só você e seus links.", ["neve", "minimalista", "claro"],
     {"tema": "neve", "fonte": "nunito", "cor": "#3b7ddd", "fundo": None},
     {"layout": "minimalista", "visual": {"fundo": {"tipo": "cor", "cor": "#e8eff6"}, "cores": {"texto": "#17263d", "cartao": "#f6f9fc", "destaque": "#3b7ddd"}, "cartao": {"sombra": False}, "efeitos": {"fundo": "neve", "entrada": "fade"}}}),
    ("Pergaminho antigo", "Papel envelhecido, serifa e filete duplo.", ["pergaminho", "elegante", "claro"],
     {"tema": "pergaminho", "fonte": "alegreya", "cor": "#a9501c", "fundo": None},
     {"layout": "elegante", "visual": {"fundo": {"tipo": "cor", "cor": "#d9c7a0"}, "cores": {"texto": "#2a1d12", "cartao": "#faf4e6", "destaque": "#a9501c"}, "cartao": {"opacidade": 92}, "efeitos": {"nome": "nenhum"}}}),
    ("Neon arcade", "Gradiente roxo e rosa, borda que gira e nome com glitch.", ["neon", "arcade", "gamer"],
     {"tema": "noite", "fonte": "silkscreen", "cor": "#ff4fd8", "fundo": None},
     {"layout": "moderno", "visual": {"fundo": {"tipo": "gradiente", "cor": "#12002b", "cor2": "#3b0a5e", "angulo": 150}, "cores": {"texto": "#fbeaff", "cartao": "#1a0638", "destaque": "#ff4fd8", "destaque2": "#4fd8ff", "gradiente": True}, "cartao": {"opacidade": 70, "borda_estilo": "animada", "borda_espessura": 3, "borda_opacidade": 100}, "efeitos": {"nome": "glitch", "fundo": "estrelas", "icones": "pulso"}}}),
    ("Sakura", "Rosa suave, cantos bem redondos e flutuando devagar.", ["sakura", "rosa", "fofo"],
     {"tema": "pergaminho", "fonte": "fredoka", "cor": "#e0508a", "fundo": None},
     {"layout": "classico", "visual": {"fundo": {"tipo": "gradiente", "cor": "#ffd9e8", "cor2": "#fff3f8", "angulo": 160}, "cores": {"texto": "#4a1d33", "cartao": "#fff7fb", "destaque": "#e0508a", "destaque2": "#ff9ac0"}, "cartao": {"opacidade": 85, "raio": 32}, "avatar": {"forma": "arredondado"}, "efeitos": {"fundo": "neve", "icones": "flutuar", "intensidade": 30}}}),
    ("Gamer escuro", "Preto com verde, perfil em linha e vidro fosco.", ["gamer", "escuro", "verde"],
     {"tema": "floresta", "fonte": "nunito", "cor": "#39ff88", "fundo": None},
     {"layout": "moderno", "visual": {"fundo": {"tipo": "cor", "cor": "#050806"}, "cores": {"texto": "#e6fff0", "cartao": "#0b140e", "destaque": "#39ff88"}, "cartao": {"opacidade": 70, "desfoque": 14, "borda_estilo": "brilho"}, "efeitos": {"nome": "pulsar", "fundo": "chuva", "intensidade": 35}}, "links_modo": "grade"}),
    ("Mercado de ilhas", "Quente e acolhedor para quem vende ou divulga algo.", ["parceiro", "loja", "quente"],
     {"tema": "madeira", "fonte": "fredoka", "cor": "#f59a3b", "fundo": "cena-mercado"},
     {"layout": "classico", "visual": {"fundo": {"tipo": "galeria", "galeria": "cena-mercado", "escurecer": 50}, "cores": {"texto": "#fff1de", "cartao": "#2b1d12", "destaque": "#f59a3b"}, "efeitos": {"entrada": "zoom"}}, "links_modo": "lista"}),
]


def montar() -> list[dict[str, Any]]:
    """Cada modelo pronto, já passado pelo validador (assim ele nunca sai fora das regras)."""
    saida = []
    for nome, desc, tags, v1, parcial in OFICIAIS:
        v2, _ = V.validar(parcial, {}, frozenset())
        saida.append({"nome": nome, "descricao": desc, "tags": tags, "dados": {"v1": v1, "v2": v2}})
    return saida
