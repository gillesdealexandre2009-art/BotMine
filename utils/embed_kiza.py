"""Embeds do Discord feitos no Painel da Kiza: validação com os limites REAIS do Discord, variáveis dinâmicas e montagem do `discord.Embed`. Regras puras (sem rede).

Limites (docs do Discord): título 256, descrição 4096, até 25 campos (nome 256, valor 1024), rodapé 2048, autor 256, soma de todos os textos 6000.
Só links https (imagens, thumbnail, autor, título). Cor em #rrggbb. Nada de HTML. As variáveis {user}, {username}, {server} e {count} são trocadas na hora de publicar.
"""
from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Any, Optional

from utils import variaveis as VAR

LIMITES = {"titulo": 256, "descricao": 4096, "campo_nome": 256, "campo_valor": 1024, "rodape": 2048, "autor": 256, "campos": 25, "total": 6000, "nome_salvo": 60}
VARIAVEIS = VAR.CHAVES
_COR = re.compile(r"^#[0-9a-fA-F]{6}$")
_URL = re.compile(r"^https://[^\s<>\"']{4,500}$")


def _texto(v: Any, limite: int, campo: str, erros: dict[str, str]) -> str:
    if v is None:
        return ""
    if not isinstance(v, str):
        erros[campo] = "texto inválido"
        return ""
    v = v.replace("\r\n", "\n").strip()
    if len(v) > limite:
        erros[campo] = f"no máximo {limite} caracteres (tem {len(v)})"
        return v[:limite]
    return v


def _url(v: Any, campo: str, erros: dict[str, str]) -> str:
    v = (v or "").strip() if isinstance(v, str) else ""
    if not v:
        return ""
    if v in VAR.SO_LINK:  # {user.avatar} e {guild.icon} viram o link na hora de enviar
        return v
    if not _URL.match(v):
        erros[campo] = "use um link que comece com https://"
        return ""
    return v


def validar(entrada: Any) -> tuple[dict[str, Any], dict[str, str]]:
    """(embed limpo e completo, erros por campo). Campos desconhecidos são descartados."""
    erros: dict[str, str] = {}
    e = entrada if isinstance(entrada, dict) else {}
    cor = e.get("cor") if isinstance(e.get("cor"), str) else "#e5731c"
    if not _COR.match(cor):
        erros["cor"] = "use uma cor no formato #rrggbb"
        cor = "#e5731c"
    autor = e.get("autor") if isinstance(e.get("autor"), dict) else {}
    rodape = e.get("rodape") if isinstance(e.get("rodape"), dict) else {}
    campos_in = e.get("campos") if isinstance(e.get("campos"), list) else []
    if len(campos_in) > LIMITES["campos"]:
        erros["campos"] = f"no máximo {LIMITES['campos']} campos"
        campos_in = campos_in[: LIMITES["campos"]]
    campos = []
    for i, c in enumerate(campos_in):
        c = c if isinstance(c, dict) else {}
        nome = _texto(c.get("nome"), LIMITES["campo_nome"], f"campos.{i}.nome", erros)
        valor = _texto(c.get("valor"), LIMITES["campo_valor"], f"campos.{i}.valor", erros)
        if not nome or not valor:
            erros[f"campos.{i}"] = "o campo precisa de nome e de valor"
        campos.append({"nome": nome, "valor": valor, "lado_a_lado": bool(c.get("lado_a_lado"))})
    limpo = {
        "titulo": _texto(e.get("titulo"), LIMITES["titulo"], "titulo", erros),
        "titulo_url": _url(e.get("titulo_url"), "titulo_url", erros),
        "descricao": _texto(e.get("descricao"), LIMITES["descricao"], "descricao", erros),
        "cor": cor.lower(),
        "autor": {"nome": _texto(autor.get("nome"), LIMITES["autor"], "autor.nome", erros), "url": _url(autor.get("url"), "autor.url", erros), "icone": _url(autor.get("icone"), "autor.icone", erros)},
        "imagem": _url(e.get("imagem"), "imagem", erros),
        "thumbnail": _url(e.get("thumbnail"), "thumbnail", erros),
        "campos": campos,
        "rodape": {"texto": _texto(rodape.get("texto"), LIMITES["rodape"], "rodape.texto", erros), "icone": _url(rodape.get("icone"), "rodape.icone", erros)},
        "timestamp": bool(e.get("timestamp")),
    }
    if limpo["autor"]["icone"] and not limpo["autor"]["nome"]:
        erros["autor.nome"] = "o ícone do autor só aparece junto com o nome"
    if limpo["rodape"]["icone"] and not limpo["rodape"]["texto"]:
        erros["rodape.texto"] = "o ícone do rodapé só aparece junto com o texto"
    if limpo["titulo_url"] and not limpo["titulo"]:
        erros["titulo"] = "o link do título precisa de um título"
    total = tamanho_total(limpo)
    if total > LIMITES["total"]:
        erros["total"] = f"a soma dos textos passa de {LIMITES['total']} caracteres (tem {total})"
    if vazio(limpo):
        erros["vazio"] = "o embed está vazio"
    return limpo, erros


def tamanho_total(e: dict[str, Any]) -> int:
    n = len(e["titulo"]) + len(e["descricao"]) + len(e["autor"]["nome"]) + len(e["rodape"]["texto"])
    return n + sum(len(c["nome"]) + len(c["valor"]) for c in e["campos"])


def vazio(e: dict[str, Any]) -> bool:
    """True se não há nada para mostrar (o Discord recusa embed sem conteúdo)."""
    return not (e["titulo"] or e["descricao"] or e["campos"] or e["imagem"] or e["thumbnail"] or e["autor"]["nome"] or e["rodape"]["texto"])


def trocar_variaveis(texto: str, valores: dict[str, str]) -> str:
    """Troca só as variáveis conhecidas; o resto do texto fica como está."""
    return VAR.trocar(texto, valores)


def montar(e: dict[str, Any], valores: Optional[dict[str, str]] = None):
    """O `discord.Embed` pronto (com as variáveis trocadas). Importa o discord só aqui, para as regras acima serem testáveis sem ele."""
    import discord

    v = valores or {}
    t = lambda s: trocar_variaveis(s, v)  # noqa: E731
    def link(s: str) -> Optional[str]:  # link já com as variáveis trocadas; se não ficou um https válido, some (ex.: servidor sem ícone)
        r = t(s) if s else ""
        return r if r.startswith("https://") else None

    emb = discord.Embed(title=t(e["titulo"]) or None, description=t(e["descricao"]) or None, color=int(e["cor"].lstrip("#"), 16), url=link(e["titulo_url"]))
    if e["autor"]["nome"]:
        emb.set_author(name=t(e["autor"]["nome"]), url=link(e["autor"]["url"]), icon_url=link(e["autor"]["icone"]))
    if link(e["imagem"]):
        emb.set_image(url=link(e["imagem"]))
    if link(e["thumbnail"]):
        emb.set_thumbnail(url=link(e["thumbnail"]))
    for c in e["campos"]:
        emb.add_field(name=t(c["nome"]), value=t(c["valor"]), inline=c["lado_a_lado"])
    if e["rodape"]["texto"]:
        emb.set_footer(text=t(e["rodape"]["texto"]), icon_url=link(e["rodape"]["icone"]))
    if e["timestamp"]:
        emb.timestamp = datetime.now(timezone.utc)
    return emb
