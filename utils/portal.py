"""Regras PURAS do Portal do parceiro e das páginas personalizadas: validação de rascunho, imagem e página (sem rede, sem Discord).

Tudo que vem do navegador é desconfiado: tamanho, tipo, formato e conteúdo são conferidos AQUI, no servidor. O site só mostra os erros.
"""
from __future__ import annotations

import io
import re
import secrets
from typing import Any, Optional
from urllib.parse import urlparse

from utils import parcerias as regras

# ------------------------------------------------------------------ limites
MAX_NOME = 80
MAX_DESCRICAO = 300
MAX_TEXTO = 3500
MAX_CONTATO = 120
MAX_IMAGEM_BYTES = 3 * 1024 * 1024
LADO_MAX = {"banner": 1600, "logo": 512}
MODALIDADES = ("normal", "mega")
_COR = re.compile(r"^#[0-9a-fA-F]{6}$")
_ID_IMAGEM = re.compile(r"^[0-9a-f]{24}$")
_ID_CANAL = re.compile(r"^\d{5,22}$")


def novo_id_imagem() -> str:
    return secrets.token_hex(12)


# ------------------------------------------------------------------ texto do post (várias linhas, sem menções em massa)
def limpar_pitch(texto: Any, limite: int = MAX_TEXTO) -> str:
    """Apresentação do parceiro: mantém as quebras de linha (no máximo uma linha em branco seguida), tira menções em massa e controles."""
    t = str(texto or "").replace("\r\n", "\n").replace("\r", "\n")
    t = "".join(ch for ch in t if ch == "\n" or ch >= " " and ch != "\x7f")
    t = re.sub(r"[ \t]+\n", "\n", t)
    t = re.sub(r"\n{3,}", "\n\n", t)
    t = t.replace("@everyone", "@​everyone").replace("@here", "@​here")
    t = re.sub(r"<@[&!]?\d+>", "", t)  # menção a pessoa/cargo
    t = re.sub(r"<#\d+>", "", t)
    return t.strip()[:limite].strip()


def cor_valida(valor: Any, padrao: str = "#e5731c") -> str:
    return valor.lower() if isinstance(valor, str) and _COR.match(valor) else padrao


def cor_para_int(valor: str) -> int:
    return int(cor_valida(valor)[1:], 16)


# ------------------------------------------------------------------ rascunho do assistente
CAMPOS_RASCUNHO = ("nome", "convite", "modalidade_pedida", "descricao", "texto", "cor", "banner_id", "logo_id", "equipe_ativa", "sem_vetos", "etapa", "contato", "canal_id")


def validar_rascunho(entrada: dict[str, Any], atual: Optional[dict[str, Any]] = None) -> tuple[dict[str, Any], dict[str, str]]:
    """Junta o que veio com o que já havia. Devolve (rascunho completo e limpo, erros por campo). Campo ausente fica como estava;
    um campo com erro NÃO é gravado (continua o valor antigo) e aparece em `erros`."""
    dados: dict[str, Any] = dict(atual or {})
    erros: dict[str, str] = {}
    if "nome" in entrada:
        nome = " ".join(str(entrada["nome"] or "").split())
        if not 2 <= len(nome) <= MAX_NOME:
            erros["nome"] = f"O nome precisa ter de 2 a {MAX_NOME} caracteres."
        else:
            dados["nome"] = nome
    if "convite" in entrada:
        bruto = str(entrada["convite"] or "").strip()
        if not bruto:
            dados["convite"] = ""
        else:
            codigo = regras.extrair_codigo_convite(bruto)
            if not codigo:
                erros["convite"] = "Isso não parece um convite do Discord (ex.: https://discord.gg/seucodigo)."
            else:
                dados["convite"] = regras.url_convite(codigo)
    if "modalidade_pedida" in entrada:
        if entrada["modalidade_pedida"] in MODALIDADES:
            dados["modalidade_pedida"] = entrada["modalidade_pedida"]
        else:
            erros["modalidade_pedida"] = "Escolha Parceria ou Mega Parceria."
    if "descricao" in entrada:
        d = regras.limpar_texto_publico(str(entrada["descricao"] or ""), 10_000)
        if len(d) > MAX_DESCRICAO:
            erros["descricao"] = f"O resumo passou de {MAX_DESCRICAO} caracteres."
        else:
            dados["descricao"] = d
    if "texto" in entrada:
        bruto = str(entrada["texto"] or "")
        if len(bruto) > MAX_TEXTO + 400:  # folga para quebras de linha e menções que a limpeza remove
            erros["texto"] = f"O texto passou de {MAX_TEXTO} caracteres."
        else:
            limpo = limpar_pitch(bruto, MAX_TEXTO + 1)
            if len(limpo) > MAX_TEXTO:
                erros["texto"] = f"O texto passou de {MAX_TEXTO} caracteres."
            else:
                dados["texto"] = limpo
    if "cor" in entrada:
        if isinstance(entrada["cor"], str) and _COR.match(entrada["cor"]):
            dados["cor"] = entrada["cor"].lower()
        else:
            erros["cor"] = "Use uma cor no formato #RRGGBB."
    for chave in ("banner_id", "logo_id"):
        if chave in entrada:
            v = entrada[chave]
            if v in (None, ""):
                dados[chave] = None
            elif isinstance(v, str) and _ID_IMAGEM.match(v):
                dados[chave] = v
            else:
                erros[chave] = "Imagem inválida: envie de novo."
    for chave in ("equipe_ativa", "sem_vetos"):
        if chave in entrada:
            if isinstance(entrada[chave], bool):
                dados[chave] = entrada[chave]
            else:
                erros[chave] = "Responda sim ou não."
    if "etapa" in entrada:
        e = entrada["etapa"]
        if isinstance(e, int) and not isinstance(e, bool) and 1 <= e <= 5:
            dados["etapa"] = e
        else:
            erros["etapa"] = "Etapa inválida."
    if "contato" in entrada:
        c = " ".join(str(entrada["contato"] or "").split())
        if len(c) > MAX_CONTATO:
            erros["contato"] = f"O contato passou de {MAX_CONTATO} caracteres."
        else:
            dados["contato"] = c
    if "canal_id" in entrada:
        v = entrada["canal_id"]
        if v in (None, ""):
            dados["canal_id"] = None
        elif isinstance(v, (str, int)) and _ID_CANAL.match(str(v)):
            dados["canal_id"] = str(v)
        else:
            erros["canal_id"] = "Canal inválido."
    for chave in ("nome", "convite", "modalidade_pedida", "descricao", "texto", "cor", "banner_id", "logo_id", "equipe_ativa", "sem_vetos", "contato", "canal_id"):
        dados.setdefault(chave, {"modalidade_pedida": "normal", "cor": "#e5731c", "equipe_ativa": False, "sem_vetos": False}.get(chave, "" if chave not in ("banner_id", "logo_id", "canal_id") else None))
    dados.setdefault("etapa", 1)
    return dados, erros


def faltando_para_enviar(dados: dict[str, Any]) -> list[str]:
    """Campos que ainda impedem o envio (o assistente mostra e leva a pessoa até eles)."""
    f: list[str] = []
    if not dados.get("nome"):
        f.append("nome")
    if not dados.get("convite"):
        f.append("convite")
    if not dados.get("descricao"):
        f.append("descricao")
    if not dados.get("texto"):
        f.append("texto")
    if not dados.get("sem_vetos"):
        f.append("sem_vetos")
    if dados.get("modalidade_pedida") == "mega":
        if not dados.get("equipe_ativa"):
            f.append("equipe_ativa")
        if not dados.get("canal_id"):
            f.append("canal_id")
    return f


# ------------------------------------------------------------------ cartão público (o que aparece no post e na página)
def cartao_do_rascunho(dados: dict[str, Any]) -> dict[str, Any]:
    return {k: dados.get(k) for k in ("descricao", "texto", "cor", "banner_id", "logo_id", "convite")}


# ------------------------------------------------------------------ imagem enviada
class ImagemInvalida(ValueError):
    """Mensagem para o usuário em str(erro)."""


def processar_imagem(bruto: bytes, tipo: str) -> tuple[str, bytes, tuple[int, int]]:
    """Valida DE VERDADE com Pillow (não confia em nome nem em Content-Type), limita o lado maior e reencoda em WebP (tira metadados)."""
    from PIL import Image, UnidentifiedImageError

    if tipo not in LADO_MAX:
        raise ImagemInvalida("Tipo de imagem inválido.")
    if not bruto:
        raise ImagemInvalida("O arquivo veio vazio.")
    if len(bruto) > MAX_IMAGEM_BYTES:
        raise ImagemInvalida("A imagem passa de 3 MB. Reduza e tente de novo.")
    Image.MAX_IMAGE_PIXELS = 40_000_000  # protege contra "bomba de descompressão"
    try:
        im = Image.open(io.BytesIO(bruto))
        formato = (im.format or "").upper()
        if formato not in ("PNG", "JPEG", "WEBP"):
            raise ImagemInvalida("Use PNG, JPG ou WebP.")
        im.load()
    except ImagemInvalida:
        raise
    except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombError):
        raise ImagemInvalida("Não consegui abrir essa imagem. Ela está corrompida?")
    if getattr(im, "n_frames", 1) > 1 and formato != "WEBP":
        im.seek(0)
    if im.width < 32 or im.height < 32:
        raise ImagemInvalida("A imagem é pequena demais (mínimo 32 px).")
    im = im.convert("RGBA" if "A" in im.getbands() or im.mode == "P" else "RGB")
    lado = LADO_MAX[tipo]
    if max(im.size) > lado:
        im.thumbnail((lado, lado), Image.LANCZOS)
    saida = io.BytesIO()
    im.save(saida, format="WEBP", quality=88, method=4)
    return "image/webp", saida.getvalue(), im.size


# ------------------------------------------------------------------ páginas personalizadas
TEMAS = ("madeira", "pergaminho", "noite", "floresta", "brasa", "neve")
FONTES = ("alegreya", "fredoka", "nunito", "silkscreen")
ICONES = ("discord", "youtube", "twitch", "tiktok", "instagram", "twitter", "github", "site", "loja", "doacao", "outro")
TIPOS_BLOCO = ("texto", "links", "cartao_discord", "cartao_minecraft", "galeria", "citacao", "separador")
MAX_BLOCOS = 12
MAX_LINKS = 20
RESERVADOS = frozenset({
    "admin", "api", "painel", "site", "kiza", "vulpus", "staff", "equipe", "login", "conta", "home", "editar", "novo", "parceiros", "parceiro", "kitsune",
    "p", "pagina", "paginas", "denunciar", "null", "undefined", "www", "mod", "moderacao", "suporte", "ajuda", "oficial", "everyone", "here",
})
_SLUG = re.compile(r"^[a-z0-9](?:[a-z0-9-]{1,28}[a-z0-9])$")
# encurtadores e domínios que não entram em página nenhuma (a equipe pode estender pela configuração `PAGINA_DOMINIOS_BLOQUEADOS`)
DOMINIOS_BLOQUEADOS = frozenset({
    "bit.ly", "tinyurl.com", "t.co", "goo.gl", "ow.ly", "is.gd", "buff.ly", "cutt.ly", "rb.gy", "shorturl.at", "tiny.cc", "rebrand.ly", "lnkd.in",
    "grabify.link", "iplogger.org", "iplogger.com", "2no.co", "yip.su", "ipgrabber.ru", "blasze.com", "leancoding.co", "stopify.co", "freegiftcards.co",
    "discord-nitro.gift", "discordgift.site", "discordapp.gift", "steamcommunity.ru", "dlscord.com", "discorcl.com",
})
PALAVRAS_BLOQUEADAS = ("nitro gratis", "nitro grátis", "free nitro", "ganhe nitro", "robux gratis", "robux grátis", "porn", "xvideos", "onlyfans")


def slug_valido(slug: Any) -> tuple[bool, str]:
    s = str(slug or "").strip().lower()
    if not _SLUG.match(s) or "--" in s:
        return False, "Use de 3 a 30 letras minúsculas, números e hífen (sem começar nem terminar com hífen)."
    if s in RESERVADOS:
        return False, "Esse endereço é reservado."
    return True, s


def sugerir_slug(base: Any, ocupado: set[str]) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", str(base or "").lower()).strip("-")[:26] or "pagina"
    if len(s) < 3:
        s = f"{s}-vulpus"
    s = s[:28]
    candidato, n = s, 2
    while candidato in ocupado or candidato in RESERVADOS or not _SLUG.match(candidato):
        candidato = f"{s[:26]}-{n}"
        n += 1
    return candidato


def url_https_segura(texto: Any, extras_bloqueados: frozenset[str] = frozenset()) -> tuple[bool, str]:
    """Só https, com domínio de verdade, sem usuário:senha, sem porta estranha, fora da lista de bloqueio. Devolve (ok, url ou motivo)."""
    u = str(texto or "").strip()
    if not u or len(u) > 300 or any(ord(c) < 33 or ord(c) == 127 for c in u):
        return False, "Link inválido."
    try:
        p = urlparse(u)
    except ValueError:
        return False, "Link inválido."
    if p.scheme != "https":
        return False, "Só links https são aceitos."
    host = (p.hostname or "").lower().rstrip(".")
    if not host or "." not in host or p.username or p.password or (p.port not in (None, 443)):
        return False, "Link inválido."
    if re.fullmatch(r"[\d.]+|\[.*\]", host):
        return False, "Links com endereço numérico não são aceitos."
    bloqueados = DOMINIOS_BLOQUEADOS | extras_bloqueados
    if any(host == d or host.endswith("." + d) for d in bloqueados):
        return False, "Esse domínio não é aceito (encurtadores e sites de golpe ficam de fora)."
    return True, u


def _texto(v: Any, limite: int, quebra: bool = False) -> str:
    t = str(v or "")
    t = limpar_pitch(t, limite) if quebra else " ".join(t.split())
    if any(p in t.lower() for p in PALAVRAS_BLOQUEADAS):
        raise ValueError("bloqueado")
    return t[:limite]


def validar_pagina(entrada: Any, tipo: str, extras_bloqueados: frozenset[str] = frozenset()) -> tuple[dict[str, Any], dict[str, str]]:
    """Valida e LIMPA uma página inteira. Devolve (dados limpos, erros). O que não é lista fechada vira padrão; nada de HTML: o site usa textContent."""
    erros: dict[str, str] = {}
    if not isinstance(entrada, dict):
        return {}, {"pagina": "Página inválida."}
    dados: dict[str, Any] = {
        "tema": entrada.get("tema") if entrada.get("tema") in TEMAS else "madeira",
        "fonte": entrada.get("fonte") if entrada.get("fonte") in FONTES else "alegreya",
        "cor": cor_valida(entrada.get("cor")),
        "fundo": entrada.get("fundo") if isinstance(entrada.get("fundo"), str) and re.fullmatch(r"[a-z0-9-]{1,40}", entrada.get("fundo") or "") else None,
        "titulo": "", "bio": "", "blocos": [],
    }
    try:
        dados["titulo"] = _texto(entrada.get("titulo"), 60)
        dados["bio"] = _texto(entrada.get("bio"), 300, quebra=True)
    except ValueError:
        erros["titulo"] = "Esse texto não é aceito."
    blocos = entrada.get("blocos")
    if not isinstance(blocos, list):
        blocos = []
    if len(blocos) > MAX_BLOCOS:
        erros["blocos"] = f"No máximo {MAX_BLOCOS} blocos."
        blocos = blocos[:MAX_BLOCOS]
    total_links = 0
    for i, b in enumerate(blocos):
        chave = f"blocos.{i}"
        if not isinstance(b, dict) or b.get("tipo") not in TIPOS_BLOCO:
            erros[chave] = "Bloco inválido."
            continue
        t = b["tipo"]
        try:
            if t == "texto":
                dados["blocos"].append({"tipo": t, "titulo": _texto(b.get("titulo"), 60), "texto": _texto(b.get("texto"), 1200, quebra=True)})
            elif t == "citacao":
                dados["blocos"].append({"tipo": t, "texto": _texto(b.get("texto"), 200), "autor": _texto(b.get("autor"), 40)})
            elif t == "links":
                itens = []
                for j, it in enumerate(b.get("itens") if isinstance(b.get("itens"), list) else []):
                    if not isinstance(it, dict):
                        continue
                    total_links += 1
                    if total_links > MAX_LINKS:
                        erros["blocos"] = f"No máximo {MAX_LINKS} links na página toda."
                        break
                    ok, url = url_https_segura(it.get("url"), extras_bloqueados)
                    rotulo = _texto(it.get("rotulo"), 40)
                    if not ok:
                        erros[f"{chave}.itens.{j}"] = url
                        continue
                    if not rotulo:
                        erros[f"{chave}.itens.{j}"] = "Dê um nome ao link."
                        continue
                    itens.append({"rotulo": rotulo, "url": url, "icone": it.get("icone") if it.get("icone") in ICONES else "outro"})
                dados["blocos"].append({"tipo": t, "itens": itens})
            elif t == "galeria":
                ids = [x for x in (b.get("itens") if isinstance(b.get("itens"), list) else []) if isinstance(x, str) and re.fullmatch(r"[a-z0-9-]{1,40}", x)][:12]
                dados["blocos"].append({"tipo": t, "itens": ids})
            elif t == "cartao_minecraft" and tipo != "kitsune":
                erros[chave] = "O cartão do Minecraft é só das páginas de Kitsune."
            elif t == "cartao_discord" and tipo != "parceiro":
                erros[chave] = "O cartão do servidor é só das páginas de parceiro."
            else:
                dados["blocos"].append({"tipo": t})
        except ValueError:
            erros[chave] = "Esse texto não é aceito."
    return dados, erros
