"""Central de Divulgação: regras puras (sem Discord nem banco), todas testáveis.

Estados, transições permitidas, validação de links e textos, legenda pronta para copiar, prazos de 30 dias, progresso e datas.
Quem decide de verdade é o banco (database/divulgacao.py), que usa estas funções dentro das transações.
"""
from __future__ import annotations

import math
import re
from datetime import datetime, timezone
from typing import Any, Optional
from urllib.parse import parse_qs, urlparse
from zoneinfo import ZoneInfo

DIA_S = 86400
DIA_MS = DIA_S * 1000
FUSO = ZoneInfo("America/Sao_Paulo")
# O jogo confirma o Kitsune por "id" inteiro. Os dos prêmios da divulgação ficam acima deste número, para nunca baterem com os da tabela
# de pagamentos (PIX).
ID_JOGO_BASE = 1_000_000_000

PLATAFORMAS = {"tiktok": "TikTok", "instagram": "Instagram Reels", "youtube": "YouTube Shorts"}
EMOJI_PLATAFORMA = {"tiktok": "🎵", "instagram": "📸", "youtube": "▶️"}
AUTORIAS = {"propria": "Sou o autor do vídeo", "autorizada": "Tenho autorização de quem criou"}
# Limite de texto da legenda em cada plataforma (aviso; quem publica decide)
LIMITE_LEGENDA = {"tiktok": 2200, "instagram": 2200, "youtube": 5000}

ESTADOS_SUBMISSAO = {
    "rascunho": "Rascunho",
    "aguardando_analise": "Aguardando análise",
    "alteracoes_solicitadas": "Alterações solicitadas",
    "aprovada": "Aprovada",
    "recusada": "Recusada",
    "publicada": "Publicada",
}
ESTADOS_CAMPANHA = {
    "em_andamento": "Em andamento",
    "meta_atingida": "Meta atingida",
    "aguardando_recompensa": "Meta atingida: aguardando aprovação da recompensa",
    "premiada": "Premiada",
    "expirada": "Expirada",
    "suspensa": "Suspensa para análise",
}
ESTADOS_RECOMPENSA = {
    "nenhuma": "Sem recompensa",
    "prevista": "Prevista",
    "aguardando_aprovacao": "Aguardando aprovação",
    "aprovada": "Aprovada, entregando",
    "entregue": "Entregue",
    "recusada": "Recusada",
}
ATIVAS = ("em_andamento",)
# O que conta como "pedido em aberto" de um participante (limite de pendentes)
PENDENTES = ("aguardando_analise", "alteracoes_solicitadas")

TRANSICOES_SUBMISSAO = {
    "rascunho": {"aguardando_analise"},
    "aguardando_analise": {"aprovada", "recusada", "alteracoes_solicitadas"},
    "alteracoes_solicitadas": {"aguardando_analise", "recusada"},
    "aprovada": {"publicada", "recusada"},
    "recusada": set(),
    "publicada": set(),
}
EXIGEM_MOTIVO = {"recusada", "alteracoes_solicitadas"}
MOTIVO_MIN = 5
MOTIVO_MAX = 800

# Limites de campo (os do Discord são maiores; estes são o que a gente aceita guardar)
MAX_LEGENDA = 2200
MAX_HASHTAGS = 400
MAX_MUSICA = 120
MAX_OBS = 500
MAX_USUARIO = 40
MAX_META = 100_000_000
EXTENSOES_VIDEO = (".mp4", ".mov", ".m4v", ".webm")
EXTENSOES_IMAGEM = (".png", ".jpg", ".jpeg", ".webp")
MAX_CAPA_BYTES = 8 * 1024 * 1024

_CONTROLE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f‪-‮⁦-⁩​-‏﻿]")
_HASHTAG = re.compile(r"[^\W]+", re.UNICODE)
_ARROBA = re.compile(r"^[\w.]{1,40}$", re.UNICODE)
_YT_ID = re.compile(r"^[A-Za-z0-9_-]{11}$")
_IG_CODIGO = re.compile(r"^[A-Za-z0-9_-]{5,40}$")
_TT_ID = re.compile(r"^\d{8,25}$")


# ------------------------------------------------------------------ texto
def limpar_linha(texto: Any, limite: int) -> str:
    """Uma linha só: sem caracteres de controle ou de inversão de texto, espaços colapsados, cortada. NÃO mexe no "@": o que a pessoa
    escreve aqui vai para a legenda real, e as mensagens da Kiza nunca marcam ninguém (AllowedMentions.none)."""
    if not isinstance(texto, str):
        return ""
    return " ".join(_CONTROLE.sub("", texto).split())[:limite].strip()


def limpar_multilinha(texto: Any, limite: int) -> str:
    """Como limpar_linha, mas guarda as quebras de linha (legenda). No máximo uma linha em branco seguida."""
    if not isinstance(texto, str):
        return ""
    linhas = [" ".join(_CONTROLE.sub("", ln).split()) for ln in texto.replace("\r\n", "\n").replace("\r", "\n").split("\n")]
    saida: list[str] = []
    for ln in linhas:
        if not ln and (not saida or not saida[-1]):
            continue
        saida.append(ln)
    return "\n".join(saida).strip()[:limite].strip()


def normalizar_hashtags(texto: Any, maximo: int = 30) -> str:
    """'#Minecraft vulpus, #Kiza' -> '#Minecraft #vulpus #Kiza'. Só letras, números e _; sem repetir (ignorando maiúsculas)."""
    if not isinstance(texto, str):
        return ""
    vistas: set[str] = set()
    saida: list[str] = []
    for bruto in re.split(r"[\s,;]+", _CONTROLE.sub("", texto)):
        pedacos = _HASHTAG.findall(bruto.lstrip("#"))
        tag = "".join(pedacos)[:50]
        if not tag or tag.lower() in vistas:
            continue
        vistas.add(tag.lower())
        saida.append("#" + tag)
        if len(saida) >= maximo:
            break
    return " ".join(saida)[:MAX_HASHTAGS]


def normalizar_arroba(texto: Any) -> str:
    """'@Ana.Silva ' -> '@Ana.Silva'. Vazio ou inválido -> ''."""
    if not isinstance(texto, str):
        return ""
    t = _CONTROLE.sub("", texto).strip().lstrip("@").strip()
    return "@" + t if _ARROBA.match(t) else ""


def montar_legenda(legenda: str, hashtags: str, criador: str) -> str:
    """Legenda pronta para copiar: o texto, o crédito do criador original (quando há) e as hashtags."""
    partes = [legenda.strip()]
    if criador:
        partes.append(f"🎬 Créditos: {criador}")
    if hashtags:
        partes.append(hashtags)
    return "\n\n".join(p for p in partes if p)


def aviso_tamanho(plataforma: str, texto: str) -> str:
    limite = LIMITE_LEGENDA.get(plataforma, 2200)
    return f"A legenda tem {len(texto)} caracteres e o limite de {PLATAFORMAS.get(plataforma, plataforma)} é {limite}." if len(texto) > limite else ""


# ------------------------------------------------------------------ links
def validar_link(url: Any, plataforma: Optional[str] = None) -> Optional[tuple[str, str, str]]:
    """Confere um link de publicação. Devolve (plataforma, link_normalizado, id_do_video) ou None.
    Só https dos domínios oficiais; sem usuário/senha no endereço; se `plataforma` vier, o link tem de ser dela."""
    if not isinstance(url, str):
        return None
    bruto = url.strip()
    if not bruto or len(bruto) > 300 or any(c.isspace() for c in bruto):
        return None
    if "://" not in bruto:
        bruto = "https://" + bruto
    try:
        p = urlparse(bruto)
        porta = p.port  # levanta ValueError se a porta for lixo (ex.: "https://javascript:alert(1)")
    except ValueError:
        return None
    if p.scheme not in ("http", "https") or not p.hostname or p.username or p.password or (porta not in (None, 80, 443)):
        return None
    host = p.hostname.lower()
    partes = [x for x in p.path.split("/") if x]
    achado: Optional[tuple[str, str, str]] = None
    if host in ("tiktok.com", "www.tiktok.com", "m.tiktok.com"):
        if len(partes) >= 3 and partes[0].startswith("@") and partes[1] == "video" and _TT_ID.match(partes[2]):
            achado = ("tiktok", f"https://www.tiktok.com/{partes[0]}/video/{partes[2]}", partes[2])
    elif host in ("vm.tiktok.com", "vt.tiktok.com"):
        if len(partes) == 1 and re.match(r"^[A-Za-z0-9]{5,30}$", partes[0]):
            achado = ("tiktok", f"https://{host}/{partes[0]}/", partes[0])
    elif host in ("instagram.com", "www.instagram.com"):
        i = next((k for k, x in enumerate(partes) if x in ("reel", "reels", "p")), -1)
        if i >= 0 and i + 1 < len(partes) and _IG_CODIGO.match(partes[i + 1]):
            achado = ("instagram", f"https://www.instagram.com/reel/{partes[i + 1]}/", partes[i + 1])
    elif host in ("youtube.com", "www.youtube.com", "m.youtube.com"):
        if len(partes) == 2 and partes[0] == "shorts" and _YT_ID.match(partes[1]):
            achado = ("youtube", f"https://www.youtube.com/shorts/{partes[1]}", partes[1])
        elif partes == ["watch"]:
            v = parse_qs(p.query).get("v", [""])[0]
            if _YT_ID.match(v):
                achado = ("youtube", f"https://www.youtube.com/watch?v={v}", v)
    elif host == "youtu.be":
        if len(partes) == 1 and _YT_ID.match(partes[0]):
            achado = ("youtube", f"https://youtu.be/{partes[0]}", partes[0])
    if achado is None or (plataforma is not None and achado[0] != plataforma):
        return None
    return achado


def validar_link_do_arquivo(url: Any) -> str:
    """Link externo do vídeo (quando é grande demais para o Discord): só https, sem credenciais, curto. '' se não presta."""
    if not isinstance(url, str):
        return ""
    t = url.strip()
    if not t or len(t) > 400 or any(c.isspace() for c in t):
        return ""
    try:
        p = urlparse(t)
        porta = p.port
    except ValueError:
        return ""
    if p.scheme != "https" or not p.hostname or p.username or p.password or "." not in p.hostname or porta not in (None, 443):
        return ""
    return t


def arquivo_de_video_ok(nome: str, tipo: Optional[str]) -> bool:
    nome = (nome or "").lower()
    return nome.endswith(EXTENSOES_VIDEO) or bool(tipo and tipo.lower().startswith("video/"))


def arquivo_de_imagem_ok(nome: str, tipo: Optional[str]) -> bool:
    nome = (nome or "").lower()
    return nome.endswith(EXTENSOES_IMAGEM) or bool(tipo and tipo.lower().startswith("image/"))


def nome_de_arquivo_seguro(nome: str, padrao: str = "video.mp4") -> str:
    """Nome para re-enviar o arquivo: sem pastas, sem caracteres estranhos, no máximo 80."""
    base = re.sub(r"[^\w.\- ]", "_", (nome or "").replace("\\", "/").split("/")[-1], flags=re.UNICODE).strip(" .")
    return (base[-80:] or padrao)


# ------------------------------------------------------------------ transições e motivos
def sub_pode_ir(atual: str, novo: str, motivo: str = "") -> tuple[bool, str]:
    """(ok, erro). Erro: 'estado_invalido', 'mesmo_estado', 'transicao' ou 'falta_motivo'."""
    if atual not in TRANSICOES_SUBMISSAO or novo not in ESTADOS_SUBMISSAO:
        return False, "estado_invalido"
    if atual == novo:
        return False, "mesmo_estado"
    if novo not in TRANSICOES_SUBMISSAO[atual]:
        return False, "transicao"
    if novo in EXIGEM_MOTIVO and len((motivo or "").strip()) < MOTIVO_MIN:
        return False, "falta_motivo"
    return True, ""


def motivo_limpo(motivo: Any) -> str:
    return limpar_multilinha(motivo, MOTIVO_MAX)


# ------------------------------------------------------------------ números e datas
def formatar_numero(n: int) -> str:
    """12345 -> '12.345' (estilo brasileiro)."""
    return f"{int(n):,}".replace(",", ".")


def progresso(views: int, meta: int) -> int:
    """Percentual inteiro, de 0 a 100 (nunca passa de 100, mesmo com mais visualizações que a meta). Sem meta, 100."""
    if meta <= 0:
        return 100
    return max(0, min(100, int(max(0, views) * 100 / meta)))


def barra(pct: int, tamanho: int = 10) -> str:
    cheios = max(0, min(tamanho, round(tamanho * pct / 100)))
    return "▰" * cheios + "▱" * (tamanho - cheios)


def fim_da_campanha(inicio: int, dias: int) -> int:
    return int(inicio) + int(dias) * DIA_S


def dias_restantes(fim: int, agora: int) -> int:
    """Dias que faltam (arredondado para cima); 0 se já passou."""
    return max(0, math.ceil((int(fim) - int(agora)) / DIA_S))


def parse_numero(texto: Any, maximo: int = MAX_META) -> Optional[int]:
    """'1.500', '1500', '1,5k' (não: só inteiros) -> int. None se vazio ou inválido."""
    if not isinstance(texto, str):
        return None
    t = texto.strip().replace(".", "").replace(" ", "")
    if not t.isdigit():
        return None
    n = int(t)
    return n if 0 <= n <= maximo else None


def parse_data_br(texto: Any, agora: int, max_passado_dias: int = 7, tolerancia_futuro_s: int = 300) -> tuple[Optional[int], str]:
    """Data/hora de Brasília para segundos. Vazio = agora. Aceita 'dd/mm/aaaa hh:mm', 'dd/mm/aaaa' e 'dd/mm hh:mm'.
    Devolve (segundos, erro); erro: 'formato', 'futuro' ou 'antiga'."""
    t = (texto or "").strip() if isinstance(texto, str) else ""
    if not t:
        return int(agora), ""
    ano_atual = datetime.fromtimestamp(agora, FUSO).year
    for formato, completa in (("%d/%m/%Y %H:%M", True), ("%d/%m/%Y", True), ("%d/%m %H:%M", False)):
        try:
            dt = datetime.strptime(t, formato)
        except ValueError:
            continue
        if not completa:
            dt = dt.replace(year=ano_atual)
        ts = int(dt.replace(tzinfo=FUSO).astimezone(timezone.utc).timestamp())
        if ts > agora + tolerancia_futuro_s:
            return None, "futuro"
        if ts < agora - max_passado_dias * DIA_S:
            return None, "antiga"
        return ts, ""
    return None, "formato"


def ids_de(texto: Any) -> list[int]:
    """'123, 456 abc' -> [123, 456] (só ids do Discord plausíveis, sem repetir, na ordem)."""
    if not isinstance(texto, str):
        return []
    vistos: list[int] = []
    for pedaco in re.findall(r"\d{15,20}", texto):
        n = int(pedaco)
        if n not in vistos:
            vistos.append(n)
    return vistos


def descrever_recompensa(tipo: str, valor: int) -> str:
    if tipo == "kitsune_dias":
        return f"{valor} dia{'s' if valor != 1 else ''} de Kitsune (acumula com o que você já tem)"
    return f"{tipo}: {valor}"
