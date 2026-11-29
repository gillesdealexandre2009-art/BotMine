"""Cliente mínimo da API do Instagram com Instagram Login (Business Login), só o que o canal do Instagram precisa:
autorizar, trocar o código por token (curto e longo), renovar, ler o perfil e listar as mídias do próprio usuário.

Fonte: documentação oficial da Meta (developers.facebook.com › Instagram Platform › Instagram API with Instagram Login). Pontos que a documentação
NÃO deixou claros, tratados de forma defensiva aqui (vale conferir com uma conta de verdade): formato da resposta (às vezes dentro de "data": [...]),
se a legenda vem nesse tipo de login, validade de `media_url` e o limite de paginação.
A rede fica atrás de `Http` (duas funções), para os testes usarem respostas falsas. Nenhum segredo vai para log ou erro."""
from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any, Awaitable, Callable, Optional
from urllib.parse import urlencode

import aiohttp

log = logging.getLogger("kiza.instagram_api")

URL_AUTORIZAR = "https://www.instagram.com/oauth/authorize"
URL_TOKEN_CURTO = "https://api.instagram.com/oauth/access_token"
URL_GRAFO = "https://graph.instagram.com"
VERSAO = "v21.0"  # versão em que os exemplos da documentação funcionam; a API aceita as mais novas também
ESCOPO = "instagram_business_basic"
TIPOS_PROFISSIONAIS = {"BUSINESS", "MEDIA_CREATOR", "CREATOR"}
CAMPOS_MIDIA = "id,caption,media_type,media_url,permalink,thumbnail_url,timestamp"
SEGUNDOS_RENOVAR_ANTES = 20 * 86400  # renova quando faltam menos de 20 dias dos 60
SEGUNDOS_MIN_PARA_RENOVAR = 25 * 3600  # a API só renova token com mais de 24 h de vida


class ErroInstagram(Exception):
    """Resposta de erro da API (a mensagem NUNCA leva token nem segredo)."""

    def __init__(self, motivo: str, status: int = 0, expirado: bool = False) -> None:
        super().__init__(motivo)
        self.motivo = motivo
        self.status = status
        self.expirado = expirado  # token vencido/revogado: a pessoa precisa conectar de novo


GetJson = Callable[[str, dict[str, str]], Awaitable[tuple[int, Any]]]
PostForm = Callable[[str, dict[str, str]], Awaitable[tuple[int, Any]]]


class Http:
    """A rede de verdade (aiohttp). Os testes trocam isto por funções falsas."""

    def __init__(self, sessao: Optional[aiohttp.ClientSession] = None) -> None:
        self._sessao = sessao

    async def _s(self) -> aiohttp.ClientSession:
        if self._sessao is None or self._sessao.closed:
            self._sessao = aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=20))
        return self._sessao

    async def get(self, url: str, params: dict[str, str]) -> tuple[int, Any]:
        async with (await self._s()).get(url, params=params) as r:
            try:
                return r.status, await r.json(content_type=None)
            except (aiohttp.ContentTypeError, ValueError):
                return r.status, None

    async def post(self, url: str, dados: dict[str, str]) -> tuple[int, Any]:
        async with (await self._s()).post(url, data=dados) as r:
            try:
                return r.status, await r.json(content_type=None)
            except (aiohttp.ContentTypeError, ValueError):
                return r.status, None

    async def baixar(self, url: str, limite: int = 8 * 1024 * 1024) -> Optional[bytes]:
        """Baixa uma imagem (até `limite` bytes). None se não deu."""
        try:
            async with (await self._s()).get(url) as r:
                if r.status != 200:
                    return None
                dados = await r.content.read(limite + 1)
                return dados if len(dados) <= limite else None
        except (aiohttp.ClientError, OSError):
            return None

    async def fechar(self) -> None:
        if self._sessao is not None and not self._sessao.closed:
            await self._sessao.close()


# ------------------------------------------------------------------ funções puras (testáveis)
def url_autorizacao(app_id: str, redirect_uri: str, state: str) -> str:
    """Endereço do login do Instagram para onde mandamos a pessoa."""
    return f"{URL_AUTORIZAR}?" + urlencode({"client_id": app_id, "redirect_uri": redirect_uri, "response_type": "code", "scope": ESCOPO, "state": state, "force_reauth": "true"})


def limpar_codigo(codigo: str) -> str:
    """O Instagram põe '#_' no fim do código no redirecionamento; isso não faz parte dele."""
    return (codigo or "").strip().split("#", 1)[0]


def _primeiro(corpo: Any) -> Optional[dict[str, Any]]:
    """A resposta pode vir direta ou dentro de {"data": [ {...} ]}: devolve o objeto útil."""
    if isinstance(corpo, dict) and isinstance(corpo.get("data"), list) and corpo["data"] and isinstance(corpo["data"][0], dict):
        return corpo["data"][0]
    return corpo if isinstance(corpo, dict) else None


def extrair_token(corpo: Any) -> Optional[tuple[str, str]]:
    """(access_token, user_id) de uma resposta da troca do código; None se não veio."""
    o = _primeiro(corpo)
    if not o or not o.get("access_token"):
        return None
    return str(o["access_token"]), str(o.get("user_id", ""))


def extrair_longo(corpo: Any) -> Optional[tuple[str, int]]:
    """(access_token, expires_in em segundos) do token longo ou da renovação."""
    o = _primeiro(corpo)
    if not o or not o.get("access_token"):
        return None
    try:
        expira = int(o.get("expires_in", 0))
    except (TypeError, ValueError):
        expira = 0
    return str(o["access_token"]), expira if expira > 0 else 60 * 86400


def extrair_perfil(corpo: Any) -> Optional[dict[str, str]]:
    """{user_id, usuario, tipo} do GET /me; None se não veio um usuário."""
    o = _primeiro(corpo)
    if not o or not o.get("username"):
        return None
    return {"user_id": str(o.get("user_id") or o.get("id") or ""), "usuario": str(o["username"]).lower(), "tipo": str(o.get("account_type", "")).upper()}


def conta_profissional(tipo: str) -> bool:
    """Contas pessoais não têm mídia pela API: só Business e Creator servem. Tipo vazio (a API não disse) deixa passar: a leitura das mídias decide."""
    return not tipo or tipo.upper() in TIPOS_PROFISSIONAIS


def timestamp_s(texto: Any) -> int:
    """'2026-11-26T12:34:56+0000' (ISO 8601 da API) → segundos desde 1970. 0 se não entender."""
    t = str(texto or "").strip()
    if not t:
        return 0
    for formato in ("%Y-%m-%dT%H:%M:%S%z", "%Y-%m-%dT%H:%M:%S.%f%z"):
        try:
            return int(datetime.strptime(t.replace("Z", "+0000"), formato).timestamp())
        except ValueError:
            continue
    try:
        return int(datetime.fromisoformat(t.replace("Z", "+00:00")).replace(tzinfo=timezone.utc).timestamp())
    except ValueError:
        return 0


def midias_novas(midias: Any, ultimo_ts: int, ja_postadas: set[str], limite: int = 3) -> list[dict[str, Any]]:
    """As mídias mais novas que `ultimo_ts` e ainda não repostas, da mais velha para a mais nova (o canal fica em ordem), no máximo `limite`
    (se houver mais, ficam as MAIS NOVAS: não vale despejar um monte de uma vez)."""
    if not isinstance(midias, list):
        return []
    boas = []
    for m in midias:
        if not isinstance(m, dict) or not m.get("id") or str(m["id"]) in ja_postadas:
            continue
        ts = timestamp_s(m.get("timestamp"))
        if ts and ts > ultimo_ts:
            boas.append({**m, "_ts": ts})
    boas.sort(key=lambda x: x["_ts"])
    return boas[-limite:] if limite > 0 else []


def imagem_da_midia(m: dict[str, Any]) -> str:
    """Endereço da imagem para repostar: foto → media_url; vídeo/reel → thumbnail_url (a Kiza não republica vídeo, só a capa com o link). '' se não há."""
    tipo = str(m.get("media_type", "")).upper()
    url = m.get("thumbnail_url") if tipo == "VIDEO" else m.get("media_url")
    url = url or (m.get("media_url") if tipo != "VIDEO" else "")
    return str(url) if isinstance(url, str) and url.startswith("https://") else ""


def precisa_renovar(expira_em: int, renovado_em: int, agora: int) -> bool:
    """Renova quando faltam menos de 20 dias, desde que o token tenha mais de 24 h e ainda esteja vivo."""
    return expira_em - agora < SEGUNDOS_RENOVAR_ANTES and agora - renovado_em >= SEGUNDOS_MIN_PARA_RENOVAR and agora < expira_em


def token_vencido(expira_em: int, agora: int) -> bool:
    return agora >= expira_em


# ------------------------------------------------------------------ chamadas
def _erro(status: int, corpo: Any) -> ErroInstagram:
    """Transforma uma resposta de erro em ErroInstagram SEM copiar nada que possa ter token."""
    msg, codigo = "erro desconhecido", 0
    if isinstance(corpo, dict):
        e = corpo.get("error") if isinstance(corpo.get("error"), dict) else corpo
        msg = str(e.get("error_message") or e.get("message") or e.get("error_type") or msg)[:120]
        try:
            codigo = int(e.get("code", 0))
        except (TypeError, ValueError):
            codigo = 0
    expirado = status in (400, 401) and (codigo in (190, 102) or "token" in msg.lower() or "session" in msg.lower())
    return ErroInstagram(msg, status, expirado)


async def trocar_codigo(http: Http, app_id: str, segredo: str, redirect_uri: str, codigo: str) -> tuple[str, str]:
    """code → (token curto, user_id)."""
    status, corpo = await http.post(
        URL_TOKEN_CURTO,
        {"client_id": app_id, "client_secret": segredo, "grant_type": "authorization_code", "redirect_uri": redirect_uri, "code": limpar_codigo(codigo)},
    )
    r = extrair_token(corpo) if status == 200 else None
    if r is None:
        raise _erro(status, corpo)
    return r


async def token_longo(http: Http, segredo: str, token_curto: str) -> tuple[str, int]:
    """Token curto (1 h) → longo (60 dias). (token, expires_in)."""
    status, corpo = await http.get(f"{URL_GRAFO}/access_token", {"grant_type": "ig_exchange_token", "client_secret": segredo, "access_token": token_curto})
    r = extrair_longo(corpo) if status == 200 else None
    if r is None:
        raise _erro(status, corpo)
    return r


async def renovar(http: Http, token: str) -> tuple[str, int]:
    """Renova o token longo por mais 60 dias. (token, expires_in)."""
    status, corpo = await http.get(f"{URL_GRAFO}/refresh_access_token", {"grant_type": "ig_refresh_token", "access_token": token})
    r = extrair_longo(corpo) if status == 200 else None
    if r is None:
        raise _erro(status, corpo)
    return r


async def perfil(http: Http, token: str) -> dict[str, str]:
    status, corpo = await http.get(f"{URL_GRAFO}/{VERSAO}/me", {"fields": "user_id,username,account_type", "access_token": token})
    r = extrair_perfil(corpo) if status == 200 else None
    if r is None:
        raise _erro(status, corpo)
    return r


async def midias(http: Http, token: str, ig_user_id: str, limite: int = 12) -> list[dict[str, Any]]:
    """As mídias mais recentes do próprio usuário (mais novas primeiro)."""
    alvo = ig_user_id or "me"  # sem o id, o próprio token diz de quem são as mídias
    status, corpo = await http.get(f"{URL_GRAFO}/{VERSAO}/{alvo}/media", {"fields": CAMPOS_MIDIA, "limit": str(max(1, min(limite, 25))), "access_token": token})
    if status != 200 or not isinstance(corpo, dict) or not isinstance(corpo.get("data"), list):
        raise _erro(status, corpo)
    return [m for m in corpo["data"] if isinstance(m, dict)]
