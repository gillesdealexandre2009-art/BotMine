"""Camada de provedores de IA do Cérebro v2.

Todos os provedores daqui falam o formato "OpenAI-compatível" (POST {base}/chat/completions), então um adaptador só serve para
Google (Gemma/Gemini), NVIDIA (Nemotron), Groq, OpenRouter e Vercel AI Gateway. A Anthropic continua pelo caminho antigo do cog.

Peças (todas puras ou com rede injetável, para testar sem chave e sem internet):
- `PROVEDORES`: catálogo (endereço, variável da chave, prefixo da chave, limite por minuto).
- `detectar_provedor(chave)`: descobre o provedor pelo prefixo da chave.
- `Balde`: limite de requisições por minuto (token bucket) local.
- `Disjuntor`: depois de falhas seguidas o provedor fica de molho por um tempo.
- `Roteador.completar(...)`: tenta a cadeia em ordem (principal, depois reservas) e devolve a primeira resposta boa.

Chaves só vêm de variáveis de ambiente: nada aqui grava, imprime ou registra chave.
"""
from __future__ import annotations

import asyncio
import logging
import re
import time
from dataclasses import dataclass, field
from typing import Any, Awaitable, Callable, Mapping, Optional

log = logging.getLogger("kiza.cerebro.provedores")

TIMEOUT_S = 30.0  # padrão para endereço que não é de nenhum provedor conhecido
# Tempo máximo por provedor no papo do chat. Antes era 30 s para todos: um provedor fora do ar segurava a resposta da Kiza meio minuto antes de passar
# para o próximo. Os rápidos (Google, Groq) desistem em 10 s; os modelos grandes ganham mais folga.
TIMEOUT_POR_PROVEDOR = {"google": 10.0, "groq": 10.0, "nvidia": 25.0, "openrouter": 20.0, "vercel": 20.0}
RE_PENSAMENTO = re.compile(r"<(thought|thinking|think|reasoning)>.*?(</\1>|$)\s*", re.IGNORECASE | re.DOTALL)  # Gemma e outros devolvem o pensamento no texto


@dataclass(frozen=True)
class Provedor:
    nome: str
    base_url: str
    env_chave: str
    prefixos: tuple[str, ...]
    modelo_padrao: str  # "" = a pessoa precisa dizer o modelo
    rpm: int  # requisições por minuto que o bot se permite
    gratis: bool = True  # False = gasta crédito: fica no fim da cadeia


PROVEDORES: Mapping[str, Provedor] = {
    "google": Provedor("google", "https://generativelanguage.googleapis.com/v1beta/openai", "GOOGLE_API_KEY", ("AIza", "AQ."), "gemini-3.1-flash-lite", 12),
    "nvidia": Provedor("nvidia", "https://integrate.api.nvidia.com/v1", "NVIDIA_API_KEY", ("nvapi-",), "nvidia/nemotron-3-ultra-550b-a55b", 20),
    "groq": Provedor("groq", "https://api.groq.com/openai/v1", "GROQ_API_KEY", ("gsk_",), "openai/gpt-oss-120b", 25),
    "openrouter": Provedor("openrouter", "https://openrouter.ai/api/v1", "OPENROUTER_API_KEY", ("sk-or-",), "nvidia/nemotron-3-ultra-550b-a55b:free", 15),
    "vercel": Provedor("vercel", "https://ai-gateway.vercel.sh/v1", "VERCEL_AI_GATEWAY_KEY", ("vck_",), "", 30, gratis=False),
}
ORDEM_PADRAO = ("google", "nvidia", "groq", "openrouter", "vercel")  # grátis primeiro; o que gasta crédito por último


def detectar_provedor(chave: str) -> Optional[str]:
    """Provedor pelo prefixo da chave (sem chamar ninguém)."""
    chave = (chave or "").strip()
    for nome, p in PROVEDORES.items():
        if any(chave.startswith(x) for x in p.prefixos):
            return nome
    return None


class ErroProvedor(Exception):
    """Falha de um provedor. `tipo`: limite (429), chave (401/403), servidor (5xx), rede, resposta (corpo estranho), vazio."""

    def __init__(self, tipo: str, detalhe: str = "", espera: float = 0.0) -> None:
        super().__init__(f"{tipo}: {detalhe}" if detalhe else tipo)
        self.tipo = tipo
        self.espera = espera  # segundos sugeridos antes de tentar de novo (Retry-After)


@dataclass
class Resposta:
    texto: str
    provedor: str
    modelo: str
    entrada: int = 0
    saida: int = 0
    latencia_s: float = 0.0


class Balde:
    """Token bucket: `capacidade` requisições por minuto, devolvendo as fichas aos poucos."""

    def __init__(self, por_minuto: int, relogio: Callable[[], float] = time.monotonic) -> None:
        self.capacidade = max(1, por_minuto)
        self._fichas = float(self.capacidade)
        self._relogio = relogio
        self._ultimo = relogio()

    def tentar(self) -> bool:
        agora = self._relogio()
        self._fichas = min(self.capacidade, self._fichas + (agora - self._ultimo) * self.capacidade / 60.0)
        self._ultimo = agora
        if self._fichas >= 1.0:
            self._fichas -= 1.0
            return True
        return False


class Disjuntor:
    """Abre depois de `limite` falhas seguidas e fecha sozinho depois de `pausa` segundos."""

    def __init__(self, limite: int = 3, pausa: float = 120.0, relogio: Callable[[], float] = time.monotonic) -> None:
        self.limite, self.pausa, self._relogio = limite, pausa, relogio
        self.falhas = 0
        self.aberto_ate = 0.0

    @property
    def aberto(self) -> bool:
        return self._relogio() < self.aberto_ate

    def ok(self) -> None:
        self.falhas = 0
        self.aberto_ate = 0.0

    def falhou(self, espera: float = 0.0) -> None:
        self.falhas += 1
        if espera > 0:
            self.aberto_ate = max(self.aberto_ate, self._relogio() + espera)
        if self.falhas >= self.limite:
            self.aberto_ate = max(self.aberto_ate, self._relogio() + self.pausa)
            self.falhas = 0


# (url, cabeçalhos, corpo) -> (status, cabeçalhos da resposta, corpo JSON ou None). Injetável nos testes.
Postar = Callable[[str, dict, dict], Awaitable[tuple[int, Mapping[str, str], Optional[dict]]]]


def timeout_para(url: str) -> float:
    """Tempo limite (s) da chamada, pelo provedor dono do endereço."""
    for nome, p in PROVEDORES.items():
        if url.startswith(p.base_url):
            return TIMEOUT_POR_PROVEDOR.get(nome, TIMEOUT_S)
    return TIMEOUT_S


async def postar_http(url: str, cabecalhos: dict, corpo: dict) -> tuple[int, Mapping[str, str], Optional[dict]]:
    import aiohttp  # import tardio: os testes não precisam

    try:
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=timeout_para(url))) as s:
            async with s.post(url, headers=cabecalhos, json=corpo) as r:
                try:
                    dados = await r.json(content_type=None)
                except Exception:
                    dados = None  # 404/405/504 podem vir vazios ou em HTML
                return r.status, dict(r.headers), dados if isinstance(dados, dict) else None
    except (aiohttp.ClientError, asyncio.TimeoutError) as e:
        raise ErroProvedor("rede", type(e).__name__) from e


def _extrair(provedor: str, modelo: str, status: int, cab: Mapping[str, str], dados: Optional[dict], t0: float) -> Resposta:
    if status in (401, 403):
        raise ErroProvedor("chave", f"HTTP {status}")
    if status == 429:
        try:
            espera = float(cab.get("retry-after") or cab.get("Retry-After") or 0)
        except ValueError:
            espera = 0.0
        raise ErroProvedor("limite", "HTTP 429", espera=min(max(espera, 5.0), 600.0))
    if status >= 500:
        raise ErroProvedor("servidor", f"HTTP {status}")
    if status != 200 or not dados:
        raise ErroProvedor("resposta", f"HTTP {status}")
    try:
        texto = dados["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError) as e:
        raise ErroProvedor("resposta", "sem choices/message/content") from e
    if isinstance(texto, list):  # alguns provedores devolvem partes
        texto = "".join(p.get("text", "") for p in texto if isinstance(p, dict))
    texto = RE_PENSAMENTO.sub("", texto or "").strip()
    if not texto:
        raise ErroProvedor("vazio")
    uso = dados.get("usage") or {}
    return Resposta(texto, provedor, modelo, int(uso.get("prompt_tokens") or 0), int(uso.get("completion_tokens") or 0), time.monotonic() - t0)


@dataclass
class Passo:
    """Um degrau da cadeia: provedor + modelo."""

    provedor: str
    modelo: str


def montar_cadeia(env: Mapping[str, str]) -> list[Passo]:
    """Cadeia de tentativas a partir do ambiente. Só entram provedores com chave.

    - CEREBRO_PROVEDOR (+ CEREBRO_MODELO): principal. Sem ele, a ordem padrão (grátis primeiro).
    - CEREBRO_FALLBACKS="provedor:modelo,provedor,...": reservas, nessa ordem (modelo vazio = padrão do provedor).
    - O que sobrar com chave entra no fim, na ordem padrão.
    """
    tem = lambda n: bool((env.get(PROVEDORES[n].env_chave) or "").strip())  # noqa: E731
    cadeia: list[Passo] = []
    vistos: set[str] = set()

    def add(nome: str, modelo: str = "") -> None:
        nome = nome.strip().lower()
        if nome not in PROVEDORES or nome in vistos or not tem(nome):
            return
        m = (modelo or PROVEDORES[nome].modelo_padrao).strip()
        if not m:
            return  # sem modelo definido (ex.: Groq): a pessoa precisa dizer em CEREBRO_FALLBACKS
        vistos.add(nome)
        cadeia.append(Passo(nome, m))

    principal = (env.get("CEREBRO_PROVEDOR") or "").strip().lower()
    if principal:
        add(principal, env.get("CEREBRO_MODELO") or "")
    for item in (env.get("CEREBRO_FALLBACKS") or "").split(","):
        if item.strip():
            nome, _, modelo = item.strip().partition(":")
            add(nome, modelo)
    for nome in ORDEM_PADRAO:
        add(nome)
    return cadeia


@dataclass
class Roteador:
    """Percorre a cadeia: pula quem está com disjuntor aberto ou sem fichas e devolve a primeira resposta boa."""

    cadeia: list[Passo]
    env: Mapping[str, str]
    postar: Postar = postar_http
    relogio: Callable[[], float] = time.monotonic
    baldes: dict[str, Balde] = field(default_factory=dict)
    disjuntores: dict[str, Disjuntor] = field(default_factory=dict)
    contagem: dict[str, dict[str, int]] = field(default_factory=dict)  # provedor -> {ok, limite, chave, servidor, rede, ...}
    ultima_latencia: dict[str, float] = field(default_factory=dict)
    chave_morta: set[str] = field(default_factory=set)

    def _balde(self, nome: str) -> Balde:
        if nome not in self.baldes:
            self.baldes[nome] = Balde(PROVEDORES[nome].rpm, self.relogio)
        return self.baldes[nome]

    def _disj(self, nome: str) -> Disjuntor:
        if nome not in self.disjuntores:
            self.disjuntores[nome] = Disjuntor(relogio=self.relogio)
        return self.disjuntores[nome]

    def _conta(self, nome: str, tipo: str) -> None:
        c = self.contagem.setdefault(nome, {})
        c[tipo] = c.get(tipo, 0) + 1

    async def completar(self, mensagens: list[dict], *, max_tokens: int = 300, temperatura: float = 0.8) -> Optional[Resposta]:
        """Devolve a resposta do primeiro provedor que funcionar, ou None (aí o cog usa as frases fixas)."""
        for passo in self.cadeia:
            nome = passo.provedor
            if nome in self.chave_morta or self._disj(nome).aberto:
                self._conta(nome, "pulado")
                continue
            if not self._balde(nome).tentar():
                self._conta(nome, "sem_fichas")
                continue
            prov = PROVEDORES[nome]
            chave = (self.env.get(prov.env_chave) or "").strip()
            cab = {"Authorization": f"Bearer {chave}", "Content-Type": "application/json"}
            corpo = {"model": passo.modelo, "messages": mensagens, "max_tokens": max_tokens, "temperature": temperatura}
            t0 = self.relogio()
            try:
                status, rcab, dados = await self.postar(f"{prov.base_url}/chat/completions", cab, corpo)
                r = _extrair(nome, passo.modelo, status, rcab, dados, t0)
            except ErroProvedor as e:
                self._conta(nome, e.tipo)
                if e.tipo == "chave":
                    self.chave_morta.add(nome)
                    log.error("Provedor %s recusou a chave: confira a variável %s", nome, prov.env_chave)
                else:
                    self._disj(nome).falhou(e.espera)
                    log.warning("Provedor %s falhou (%s)", nome, e.tipo)
                continue
            self._disj(nome).ok()
            self._conta(nome, "ok")
            self.ultima_latencia[nome] = r.latencia_s
            return r
        return None

    def resumo(self) -> str:
        """Texto curto para o /status e o painel: um provedor por linha."""
        if not self.cadeia:
            return "nenhum provedor configurado"
        linhas = []
        for p in self.cadeia:
            c = self.contagem.get(p.provedor, {})
            estado = "🔑 chave recusada" if p.provedor in self.chave_morta else ("⏸️ de molho" if self._disj(p.provedor).aberto else "✅")
            lat = self.ultima_latencia.get(p.provedor)
            linhas.append(f"{estado} {p.provedor}:{p.modelo} · {c.get('ok', 0)} ok · {c.get('limite', 0)} limites" + (f" · {lat:.1f}s" if lat else ""))
        return "\n".join(linhas)
