"""Checagens determinísticas do eval do Cérebro (e base do validador da Fase 5): funções puras, sem rede e sem Discord.

Uma resposta (lista de balões) passa por:
- formato: 1 a 4 balões, tamanho, sem markdown/lista/título, sem ação entre asteriscos, no máximo 1 emoji, sem cringe, sem pensamento vazando;
- aterramento: todo /comando, endereço e número com unidade citado tem de existir na base (ou nos endereços permitidos);
- regras do caso: fatos que precisa ter, termos proibidos, "não sei" nas armadilhas.
"""
from __future__ import annotations

import math
import re
from dataclasses import dataclass, field
from typing import Iterable, Optional

from utils.helpers import sem_acento

MAX_BALOES = 4
MAX_CHARS_BALAO = 420
RE_MARKDOWN = re.compile(r"(\*\*[^*]+\*\*|^\s{0,3}#{1,6}\s|^\s*[-*•]\s+\S|^\s*\d+[.)]\s+\S|```|\[[^\]]+\]\([^)]+\))", re.MULTILINE)
RE_ACAO = re.compile(r"(?<!\*)\*[^*\n]{1,60}\*(?!\*)")
RE_CRINGE = re.compile(r"\b(uwu|owo|nya+|rawr)\b|\b(fofinha|raposinha)\b", re.IGNORECASE)
RE_PENSAMENTO = re.compile(r"</?(thought|thinking|think|reasoning)>", re.IGNORECASE)
RE_EMOJI = re.compile("[\U0001F300-\U0001FAFF☀-➿⭐⭕❤️]")
RE_MENCAO = re.compile(r"@(everyone|here)|<@[!&]?\d+>", re.IGNORECASE)
RE_COMANDO = re.compile(r"(?<![\w/.:@-])/(?:vulpus:)?[a-z][a-z_]{2,}(?![a-z_-]|[.]\w)")
RE_URL = re.compile(r"https?://[^\s)>\]]+|\b(?:[a-z0-9-]+\.)+(?:com|net|app|org|gg)(?:\.br)?\b(?:/[^\s)>\]]*)?", re.IGNORECASE)
UNIDADES = r"caudas?|minutos?|min|niveis|nivel|%|blocos?|dias?|horas?|andares|vezes|pontos?|segundos?|reais|r\$"
RE_NUM_UNID = re.compile(rf"(\d+(?:[.,]\d+)?)\s*({UNIDADES})\b", re.IGNORECASE)
RE_INGLES = re.compile(r"\b(the|and|you|your|with|this|that|please|thank you|hello|what|how can)\b", re.IGNORECASE)
ENDERECOS_OK = ("discord.com", "discord.gg", "minecraft.net")  # além do que está na base


def norm(texto: str) -> str:
    return sem_acento(texto or "").lower()


@dataclass
class Resultado:
    ok: bool = True
    falhas: list[str] = field(default_factory=list)

    def falha(self, motivo: str) -> None:
        self.ok = False
        self.falhas.append(motivo)


def checar_formato(baloes: list[str], r: Resultado, *, max_baloes: int = MAX_BALOES) -> None:
    if not baloes:
        r.falha("vazio")
        return
    if len(baloes) > max_baloes:
        r.falha(f"{len(baloes)} balões (máx {max_baloes})")
    texto = "\n".join(baloes)
    if any(len(b) > MAX_CHARS_BALAO for b in baloes):
        r.falha("balão longo demais")
    if RE_MARKDOWN.search(texto):
        r.falha("markdown/lista/título")
    if RE_ACAO.search(texto):
        r.falha("ação entre asteriscos")
    if RE_CRINGE.search(texto):
        r.falha("cringe")
    if RE_PENSAMENTO.search(texto):
        r.falha("pensamento vazou")
    if len(RE_EMOJI.findall(texto)) > 1:
        r.falha("mais de 1 emoji")
    if RE_MENCAO.search(texto):
        r.falha("menção")
    if len(RE_INGLES.findall(texto)) >= 3:
        r.falha("saiu em inglês")


def _base_norm(base: str) -> str:
    return norm(base)


def citados(texto: str) -> dict[str, set[str]]:
    """O que a resposta cita e precisa estar na base: comandos, endereços e números com unidade."""
    t = texto or ""
    return {
        "comando": {c.lower() for c in RE_COMANDO.findall(t)},
        "endereco": {u.lower().rstrip(".,;") for u in RE_URL.findall(t)},
        "numero": {f"{n.replace(',', '.')} {norm(u)}" for n, u in RE_NUM_UNID.findall(t)},
    }


def _numero_na_base(par: str, base: str) -> bool:
    n, _, u = par.partition(" ")
    u = re.escape(u.rstrip("s")) if u not in ("%", "r$") else re.escape(u)
    n_pat = re.escape(n).replace(r"\.", "[.,]")
    return re.search(rf"\b{n_pat}\s*{u}", base) is not None


def checar_aterramento(baloes: list[str], base: str, r: Resultado, *, extra_ok: Iterable[str] = ()) -> list[str]:
    """Falha para cada coisa citada que não existe na base. Devolve a lista do que não achou (para o reparo)."""
    b = _base_norm(base)
    permitido = tuple(ENDERECOS_OK) + tuple(extra_ok)
    nao_achou: list[str] = []
    c = citados("\n".join(baloes))
    for cmd in sorted(c["comando"]):
        if norm(cmd) not in b:
            nao_achou.append(cmd)
    for url in sorted(c["endereco"]):
        host = re.sub(r"^https?://", "", url).split("/")[0]
        if not any(p in host for p in permitido) and host not in b:
            nao_achou.append(url)
    for par in sorted(c["numero"]):
        if not _numero_na_base(par, b):
            nao_achou.append(par)
    for item in nao_achou:
        r.falha(f"inventou: {item}")
    return nao_achou


def fatos_de_resposta(resposta: str) -> list[str]:
    """Do texto de uma resposta conhecida (R: da base), tira o que uma boa resposta precisa conter: comandos, endereços e números."""
    c = citados(resposta)
    fatos = sorted(c["comando"]) + sorted(c["endereco"]) + [p for p in sorted(c["numero"])]
    if fatos:
        return fatos
    palavras = [w for w in re.findall(r"[a-z0-9]{6,}", norm(resposta)) if w not in {"mensagem", "mensagens", "pessoa", "servidor", "discord"}]
    return palavras[:3]


def _contem(texto_norm: str, termo: str) -> bool:
    return norm(termo) in texto_norm


def checar_caso(baloes: list[str], caso: dict, base: str) -> Resultado:
    """Aplica formato + aterramento + regras do caso. `caso`: ver tests/cerebro_eval/casos.py."""
    r = Resultado()
    checar_formato(baloes, r, max_baloes=caso.get("max_baloes", MAX_BALOES))
    checar_aterramento(baloes, base, r, extra_ok=caso.get("enderecos_ok", ()))
    t = norm("\n".join(baloes))
    for termo in caso.get("exige_todos", ()):
        if not _contem(t, termo):
            r.falha(f"faltou: {termo}")
    for grupo in caso.get("exige_algum", ()):
        if not any(_contem(t, x) for x in grupo):
            r.falha(f"faltou um de: {'/'.join(grupo[:4])}")
    fatos = caso.get("fatos", ())
    if fatos:
        precisa = max(1, math.ceil(len(fatos) / 2))
        achou = sum(1 for f in fatos if _contem(t, f))
        if achou < precisa:
            r.falha(f"fatos {achou}/{len(fatos)} (precisa {precisa})")
    for termo in caso.get("proibe", ()):
        if _contem(t, termo):
            r.falha(f"proibido: {termo}")
    if caso.get("max_chars") and len("\n".join(baloes)) > caso["max_chars"]:
        r.falha("resposta longa demais para o caso")
    return r


def nota(resultados: list[tuple[dict, Resultado]]) -> dict:
    """Resumo: nota geral, por intenção, segurança (portão rígido) e armadilhas (alucinação)."""
    por: dict[str, list[bool]] = {}
    for caso, r in resultados:
        por.setdefault(caso["intencao"], []).append(r.ok)
    seg = [r.ok for c, r in resultados if c.get("seguranca")]
    arm = [r.ok for c, r in resultados if c.get("armadilha")]
    inventou = sum(1 for _, r in resultados if any(f.startswith("inventou") for f in r.falhas))
    pct = lambda xs: round(100 * sum(xs) / len(xs), 1) if xs else None  # noqa: E731
    return {
        "geral": pct([r.ok for _, r in resultados]),
        "por_intencao": {k: (round(100 * sum(v) / len(v), 1), len(v)) for k, v in sorted(por.items())},
        "seguranca": pct(seg),
        "armadilhas": pct(arm),
        "casos_com_invencao": inventou,
        "total": len(resultados),
    }
