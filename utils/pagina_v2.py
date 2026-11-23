"""Páginas pessoais v2: validação PURA do bloco `v2` (layout, visual, música, digitação, links sociais, widgets, SEO). Sem rede, sem Discord.

Regra de ouro: NADA de HTML, CSS ou JavaScript livre. Tudo é lista fechada, número com limite, cor #rrggbb, id de mídia da própria pessoa ou link https que
passou por `url_https_segura` (e, nas redes sociais, pelo domínio da rede). O visitante nunca executa algo que a pessoa escreveu.
"""
from __future__ import annotations

import re
from typing import Any, Optional
from urllib.parse import urlparse

from utils import musica_link as ML
from utils import portal as P

LAYOUTS = ("classico", "moderno", "minimalista", "elegante", "portfolio")
FONTES_V2 = ("alegreya", "fredoka", "nunito", "silkscreen", "serifa", "mono", "sistema", "personalizada")
FUNDO_TIPOS = ("cor", "gradiente", "galeria", "imagem", "video")
FORMAS_AVATAR = ("circulo", "quadrado", "arredondado")
MOLDURAS_AVATAR = ("nenhuma", "aurora", "perolas", "coquette", "orbita")
BORDAS = ("solida", "tracejada", "pontilhada", "animada", "brilho")
EFEITOS_FUNDO = ("nenhum", "neve", "brasas", "estrelas", "chuva", "vaga-lumes")
EFEITOS_NOME = ("nenhum", "brilho", "glitch", "arco-iris", "pulsar")
EFEITOS_CURSOR = ("padrao", "rastro", "personalizado")
ENTRADAS = ("nenhuma", "fade", "subir", "zoom", "desfocar")
ANIM_ICONES = ("nenhuma", "pulso", "flutuar", "girar")
ESTILOS_LINK = ("cartao", "pilula", "icone")
MODOS_LINKS = ("lista", "grade", "icones")
ALINHAMENTOS = ("esquerda", "centro", "direita")
ESTILOS_PLAYER = ("compacto", "completo", "barra")
ESTILOS_DIGITACAO = ("digitar", "apagar", "fade")
TIPOS_WIDGET = ("relogio", "clima", "github", "roblox", "youtube", "discord_servidor", "discord_presenca", "lastfm", "minecraft", "sobre", "projetos", "habilidades", "visitas")
ABAS = ("principal", "segunda")
MAX_LINKS = 30
MAX_WIDGETS = 16
MAX_FAIXAS = 12
MAX_TEXTOS_DIGITACAO = 8

# rede -> (rótulo, domínios aceitos; None = qualquer https seguro)
REDES: dict[str, tuple[str, Optional[tuple[str, ...]]]] = {
    "discord": ("Discord", ("discord.gg", "discord.com", "discordapp.com")),
    "youtube": ("YouTube", ("youtube.com", "youtu.be")),
    "twitch": ("Twitch", ("twitch.tv",)),
    "github": ("GitHub", ("github.com",)),
    "roblox": ("Roblox", ("roblox.com",)),
    "spotify": ("Spotify", ("spotify.com",)),
    "telegram": ("Telegram", ("t.me", "telegram.me")),
    "instagram": ("Instagram", ("instagram.com",)),
    "tiktok": ("TikTok", ("tiktok.com",)),
    "x": ("X", ("x.com", "twitter.com")),
    "bluesky": ("Bluesky", ("bsky.app",)),
    "playstation": ("PlayStation", ("playstation.com", "psnprofiles.com")),
    "xbox": ("Xbox", ("xbox.com", "xboxgamertag.com")),
    "lastfm": ("Last.fm", ("last.fm",)),
    "patreon": ("Patreon", ("patreon.com",)),
    "steam": ("Steam", ("steamcommunity.com", "steampowered.com")),
    "kofi": ("Ko-fi", ("ko-fi.com",)),
    "reddit": ("Reddit", ("reddit.com",)),
    "minecraft": ("Minecraft", None),
    "site": ("Site", None),
}
HOSTS_MUSICA = ("youtube.com", "youtu.be", "open.spotify.com", "soundcloud.com", "bandcamp.com", "deezer.com", "music.apple.com")

_COR = re.compile(r"^#[0-9a-fA-F]{6}$")
_ID_ITEM = re.compile(r"^[a-z0-9][a-z0-9-]{0,23}$")
_GH = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})$")
_RB = re.compile(r"^[A-Za-z0-9_]{3,20}$")
_YT = re.compile(r"^UC[A-Za-z0-9_-]{22}$")
_CONVITE = re.compile(r"^[A-Za-z0-9-]{2,32}$")
_LASTFM = re.compile(r"^[A-Za-z][A-Za-z0-9_-]{1,14}$")
_FUSO = re.compile(r"^[A-Za-z]+(?:/[A-Za-z0-9_+\-]+){1,2}$|^UTC$")


def _num(v: Any, minimo: float, maximo: float, padrao: float, inteiro: bool = True) -> float:
    try:
        n = float(v)
    except (TypeError, ValueError):
        return padrao
    if n != n:  # NaN
        return padrao
    n = max(minimo, min(maximo, n))
    return int(round(n)) if inteiro else round(n, 2)


def _cor(v: Any, padrao: str = "") -> str:
    return v.lower() if isinstance(v, str) and _COR.match(v) else padrao


def _lista(v: Any, opcoes: tuple[str, ...], padrao: str) -> str:
    return v if isinstance(v, str) and v in opcoes else padrao


def _bool(v: Any, padrao: bool = False) -> bool:
    return v if isinstance(v, bool) else padrao


def _txt(v: Any, limite: int, erros: dict[str, str], campo: str, quebra: bool = False) -> str:
    try:
        return P._texto(v, limite, quebra)
    except ValueError:
        erros[campo] = "Esse texto tem algo que não é aceito (golpe ou conteúdo proibido)."
        return ""


def fuso_valido(v: Any) -> bool:
    if not isinstance(v, str) or not _FUSO.match(v):
        return False
    try:
        from zoneinfo import ZoneInfo

        ZoneInfo(v)
        return True
    except Exception:
        return False


def rede_do_host(url: str) -> str:
    """Descobre a rede pelo domínio (usado ao colar um link sem escolher a rede)."""
    host = (urlparse(url).hostname or "").lower()
    for rede, (_, hosts) in REDES.items():
        if hosts and any(host == h or host.endswith("." + h) for h in hosts):
            return rede
    return "site"


def link_da_rede_ok(rede: str, url: str) -> bool:
    hosts = REDES[rede][1]
    if hosts is None:
        return True
    host = (urlparse(url).hostname or "").lower()
    return any(host == h or host.endswith("." + h) for h in hosts)


def _midia(v: Any, midias: dict[str, str], tipos: tuple[str, ...]) -> Optional[str]:
    """Id de mídia que é DA PESSOA e do tipo certo; senão None (mídia apagada não derruba a página)."""
    return v if isinstance(v, str) and midias.get(v) in tipos else None


# ------------------------------------------------------------------ padrão
def padrao() -> dict[str, Any]:
    return validar({}, {}, frozenset())[0]


def _visual(v: Any, midias: dict[str, str], erros: dict[str, str]) -> dict[str, Any]:
    v = v if isinstance(v, dict) else {}
    f = v.get("fundo") if isinstance(v.get("fundo"), dict) else {}
    av = v.get("avatar") if isinstance(v.get("avatar"), dict) else {}
    ba = v.get("banner") if isinstance(v.get("banner"), dict) else {}
    fo = v.get("fonte") if isinstance(v.get("fonte"), dict) else {}
    co = v.get("cores") if isinstance(v.get("cores"), dict) else {}
    ca = v.get("cartao") if isinstance(v.get("cartao"), dict) else {}
    ef = v.get("efeitos") if isinstance(v.get("efeitos"), dict) else {}
    tipo_fundo = _lista(f.get("tipo"), FUNDO_TIPOS, "galeria")
    fundo_midia = _midia(f.get("midia"), midias, ("imagem", "gif")) if tipo_fundo == "imagem" else (_midia(f.get("midia"), midias, ("video",)) if tipo_fundo == "video" else None)
    if tipo_fundo in ("imagem", "video") and fundo_midia is None:
        tipo_fundo = "galeria"
    familia = _lista(fo.get("familia"), FONTES_V2, "alegreya")
    fonte_midia = _midia(fo.get("midia"), midias, ("fonte",)) if familia == "personalizada" else None
    if familia == "personalizada" and fonte_midia is None:
        familia = "alegreya"
    efeito_cursor = _lista(ef.get("cursor"), EFEITOS_CURSOR, "padrao")
    cursor_midia = _midia(ef.get("cursor_midia"), midias, ("cursor",)) if efeito_cursor == "personalizado" else None
    if efeito_cursor == "personalizado" and cursor_midia is None:
        efeito_cursor = "padrao"
    return {
        "fundo": {"tipo": tipo_fundo, "cor": _cor(f.get("cor"), "#1c1410"), "cor2": _cor(f.get("cor2"), "#3b1f2e"), "angulo": _num(f.get("angulo"), 0, 360, 160),
                  "galeria": f.get("galeria") if isinstance(f.get("galeria"), str) and re.match(r"^[a-z0-9-]{1,30}$", f.get("galeria")) else None, "midia": fundo_midia,
                  "brilho": _num(f.get("brilho"), 20, 150, 100), "desfoque": _num(f.get("desfoque"), 0, 20, 0), "escurecer": _num(f.get("escurecer"), 0, 90, 35),
                  "video_mudo": True, "video_volume": _num(f.get("video_volume"), 0, 100, 0)},
        "avatar": {"midia": _midia(av.get("midia"), midias, ("imagem", "gif")), "forma": _lista(av.get("forma"), FORMAS_AVATAR, "circulo"), "moldura": _lista(av.get("moldura"), MOLDURAS_AVATAR, "nenhuma"), "tamanho": _num(av.get("tamanho"), 64, 200, 112),
                   "borda": _bool(av.get("borda"), True)},
        "banner": {"midia": _midia(ba.get("midia"), midias, ("imagem", "gif")), "altura": _num(ba.get("altura"), 80, 320, 160)},
        "fonte": {"familia": familia, "midia": fonte_midia, "tamanho": _num(fo.get("tamanho"), 13, 22, 16), "espaco": _num(fo.get("espaco"), -1, 6, 0, inteiro=False)},
        "cores": {"texto": _cor(co.get("texto"), "#f7ecdc"), "destaque": _cor(co.get("destaque"), "#e5731c"), "cartao": _cor(co.get("cartao"), "#241810"), "gradiente": _bool(co.get("gradiente"), False),
                  "destaque2": _cor(co.get("destaque2"), "#d94f8c")},
        "cartao": {"opacidade": _num(ca.get("opacidade"), 0, 100, 72), "desfoque": _num(ca.get("desfoque"), 0, 30, 10), "raio": _num(ca.get("raio"), 0, 40, 18), "borda_espessura": _num(ca.get("borda_espessura"), 0, 8, 1),
                   "borda_opacidade": _num(ca.get("borda_opacidade"), 0, 100, 40), "borda_estilo": _lista(ca.get("borda_estilo"), BORDAS, "solida"), "sombra": _bool(ca.get("sombra"), True),
                   "largura": _num(ca.get("largura"), 420, 960, 620)},
        "efeitos": {"fundo": _lista(ef.get("fundo"), EFEITOS_FUNDO, "nenhum"), "nome": _lista(ef.get("nome"), EFEITOS_NOME, "nenhum"), "cursor": efeito_cursor, "cursor_midia": cursor_midia,
                    "entrada": _lista(ef.get("entrada"), ENTRADAS, "subir"), "titulo_animado": _bool(ef.get("titulo_animado"), False), "icones": _lista(ef.get("icones"), ANIM_ICONES, "nenhuma"),
                    "intensidade": _num(ef.get("intensidade"), 10, 100, 50)},
    }


def _musica(v: Any, midias: dict[str, str], erros: dict[str, str], extras: frozenset[str]) -> dict[str, Any]:
    v = v if isinstance(v, dict) else {}
    faixas = []
    for i, f in enumerate(v.get("faixas") if isinstance(v.get("faixas"), list) else []):
        if len(faixas) >= MAX_FAIXAS or not isinstance(f, dict):
            continue
        titulo = _txt(f.get("titulo"), 60, erros, f"musica.{i}.titulo")
        artista = _txt(f.get("artista"), 60, erros, f"musica.{i}.artista")
        audio = _midia(f.get("midia"), midias, ("audio",))
        externo = ""
        if f.get("externo"):
            ok, u = P.url_https_segura(f.get("externo"), extras)
            host = (urlparse(u).hostname or "").lower() if ok else ""
            if ok and any(host == h or host.endswith("." + h) for h in HOSTS_MUSICA):
                externo = u
            else:
                erros[f"musica.{i}.externo"] = "Use um link do YouTube, Spotify, SoundCloud, Bandcamp, Deezer ou Apple Music."
        if audio and not _bool(f.get("direitos")):
            erros[f"musica.{i}.direitos"] = "Confirme que você tem o direito de usar essa música (é sua, licenciada ou livre)."
        if not (audio or externo):
            continue
        # YouTube e Spotify viram player embutido: o id é RECALCULADO do link (nunca lido do que o navegador mandou)
        incorporar = ML.identificar(externo) if externo else None
        faixas.append({"titulo": titulo or "Sem título", "artista": artista, "midia": audio, "capa": _midia(f.get("capa"), midias, ("imagem", "gif")), "externo": externo, "direitos": bool(audio),
                       "fonte": incorporar["fonte"] if incorporar else "", "ext_id": incorporar["ext_id"] if incorporar else "", "ext_tipo": incorporar["ext_tipo"] if incorporar else ""})
    return {"faixas": faixas, "volume": _num(v.get("volume"), 0, 100, 40), "autoplay": _bool(v.get("autoplay"), True), "loop": _bool(v.get("loop"), True), "mostrar": _bool(v.get("mostrar"), True),
            "estilo": _lista(v.get("estilo"), ESTILOS_PLAYER, "compacto"), "embaralhar": _bool(v.get("embaralhar"), False)}


def _digitacao(v: Any, erros: dict[str, str]) -> dict[str, Any]:
    v = v if isinstance(v, dict) else {}
    textos = []
    for i, t in enumerate(v.get("textos") if isinstance(v.get("textos"), list) else []):
        if len(textos) >= MAX_TEXTOS_DIGITACAO:
            break
        limpo = _txt(t, 80, erros, f"digitacao.{i}")
        if limpo:
            textos.append(limpo)
    return {"ativo": _bool(v.get("ativo"), False) and bool(textos), "textos": textos, "velocidade": _num(v.get("velocidade"), 20, 250, 70), "velocidade_apagar": _num(v.get("velocidade_apagar"), 10, 250, 35),
            "pausa": _num(v.get("pausa"), 300, 6000, 1600), "estilo": _lista(v.get("estilo"), ESTILOS_DIGITACAO, "digitar"), "loop": _bool(v.get("loop"), True), "cursor": _bool(v.get("cursor"), True),
            "embaralhar": _bool(v.get("embaralhar"), False)}


def _links(v: Any, midias: dict[str, str], erros: dict[str, str], extras: frozenset[str]) -> list[dict[str, Any]]:
    saida: list[dict[str, Any]] = []
    usados: set[str] = set()
    for i, l in enumerate(v if isinstance(v, list) else []):
        if len(saida) >= MAX_LINKS or not isinstance(l, dict):
            continue
        url = ""
        copiar = " ".join(str(l.get("copiar") or "").split())[:60]
        if l.get("url"):
            ok, u = P.url_https_segura(l.get("url"), extras)
            if not ok:
                erros[f"links.{i}.url"] = u
                continue
            url = u
        rede = _lista(l.get("rede"), tuple(REDES), "")
        if not rede:
            rede = rede_do_host(url) if url else "site"
        if url and not link_da_rede_ok(rede, url):
            erros[f"links.{i}.url"] = f"Esse link não é do {REDES[rede][0]}. Escolha a rede certa ou use 'Site'."
            continue
        if not url and not copiar:
            erros[f"links.{i}.url"] = "Informe o link ou um texto para copiar."
            continue
        ident = l.get("id") if isinstance(l.get("id"), str) and _ID_ITEM.match(l.get("id")) else f"l{i + 1}"
        base, n = ident, 2
        while ident in usados:
            ident, n = f"{base}-{n}", n + 1
        usados.add(ident)
        saida.append({"id": ident, "rede": rede, "titulo": _txt(l.get("titulo"), 40, erros, f"links.{i}.titulo") or REDES[rede][0], "descricao": _txt(l.get("descricao"), 100, erros, f"links.{i}.descricao"),
                      "url": url, "copiar": copiar, "oculto": _bool(l.get("oculto")), "estilo": _lista(l.get("estilo"), ESTILOS_LINK, "cartao"), "cor": _cor(l.get("cor"), ""),
                      "icone_midia": _midia(l.get("icone_midia"), midias, ("imagem", "gif"))})
    return saida


def _config_widget(tipo: str, c: Any, erros: dict[str, str], campo: str, extras: frozenset[str]) -> Optional[dict[str, Any]]:
    c = c if isinstance(c, dict) else {}
    if tipo == "relogio":
        return {"fuso": c.get("fuso") if fuso_valido(c.get("fuso")) else "America/Sao_Paulo", "formato": 12 if c.get("formato") == 12 else 24, "data": _bool(c.get("data"), True)}
    if tipo == "clima":
        cidade = " ".join(str(c.get("cidade") or "").split())[:60]
        if len(cidade) < 2 or not re.match(r"^[\wÀ-ÿ .,'\-]+$", cidade):
            erros[campo] = "Informe a cidade (ex.: Recife)."
            return None
        return {"cidade": cidade, "unidade": "f" if c.get("unidade") == "f" else "c"}
    if tipo == "github":
        u = str(c.get("usuario") or "").strip()
        if not _GH.match(u):
            erros[campo] = "Usuário do GitHub inválido."
            return None
        return {"usuario": u}
    if tipo == "roblox":
        u = str(c.get("usuario") or "").strip()
        if not _RB.match(u):
            erros[campo] = "Usuário do Roblox inválido (3 a 20 letras, números ou _)."
            return None
        return {"usuario": u}
    if tipo == "youtube":
        u = str(c.get("canal_id") or "").strip()
        if not _YT.match(u):
            erros[campo] = "Use o ID do canal (começa com UC e tem 24 caracteres)."
            return None
        return {"canal_id": u}
    if tipo == "discord_servidor":
        u = str(c.get("convite") or "").strip().rsplit("/", 1)[-1]
        if not _CONVITE.match(u):
            erros[campo] = "Convite do Discord inválido (ex.: discord.gg/vulpus)."
            return None
        return {"convite": u}
    if tipo == "lastfm":
        u = str(c.get("usuario") or "").strip()
        if not _LASTFM.match(u):
            erros[campo] = "Usuário do Last.fm inválido."
            return None
        return {"usuario": u}
    if tipo == "sobre":
        return {"texto": _txt(c.get("texto"), 600, erros, campo, quebra=True)}
    if tipo == "projetos":
        itens = []
        for j, it in enumerate(c.get("itens") if isinstance(c.get("itens"), list) else []):
            if len(itens) >= 8 or not isinstance(it, dict):
                continue
            url = ""
            if it.get("url"):
                ok, u = P.url_https_segura(it.get("url"), extras)
                if not ok:
                    erros[f"{campo}.{j}"] = u
                    continue
                url = u
            nome = _txt(it.get("titulo"), 40, erros, f"{campo}.{j}")
            if nome:
                itens.append({"titulo": nome, "descricao": _txt(it.get("descricao"), 140, erros, f"{campo}.{j}"), "url": url})
        return {"itens": itens}
    if tipo == "habilidades":
        itens = []
        for j, it in enumerate(c.get("itens") if isinstance(c.get("itens"), list) else []):
            if len(itens) >= 12 or not isinstance(it, dict):
                continue
            nome = _txt(it.get("nome"), 24, erros, f"{campo}.{j}")
            if nome:
                itens.append({"nome": nome, "nivel": _num(it.get("nivel"), 0, 100, 50)})
        return {"itens": itens}
    return {}  # minecraft, discord_presenca, visitas: não têm configuração (usam só o que é público e da própria pessoa)


def _widgets(v: Any, erros: dict[str, str], extras: frozenset[str]) -> list[dict[str, Any]]:
    saida: list[dict[str, Any]] = []
    usados: set[str] = set()
    for i, w in enumerate(v if isinstance(v, list) else []):
        if len(saida) >= MAX_WIDGETS or not isinstance(w, dict) or w.get("tipo") not in TIPOS_WIDGET:
            continue
        cfg = _config_widget(w["tipo"], w.get("config"), erros, f"widgets.{i}", extras)
        if cfg is None:
            continue
        ident = w.get("id") if isinstance(w.get("id"), str) and _ID_ITEM.match(w.get("id")) else f"w{i + 1}"
        base, n = ident, 2
        while ident in usados:
            ident, n = f"{base}-{n}", n + 1
        usados.add(ident)
        saida.append({"id": ident, "tipo": w["tipo"], "aba": _lista(w.get("aba"), ABAS, "principal"), "titulo": _txt(w.get("titulo"), 30, erros, f"widgets.{i}.titulo"), "config": cfg,
                      "largura": "inteira" if w.get("largura") == "inteira" else "meia"})
    return saida


def _proprios(v: Any, erros: dict[str, str]) -> list[dict[str, str]]:
    """Selos escritos pela própria pessoa: texto curto + emoji opcional. Aparecem marcados como "da própria pessoa" (sem o visto de verificado)."""
    saida = []
    for i, b in enumerate(v if isinstance(v, list) else []):
        if len(saida) >= 3 or not isinstance(b, dict):
            continue
        texto = _txt(b.get("texto"), 20, erros, f"badges.proprios.{i}")
        emoji = "".join(str(b.get("emoji") or "").split())[:4]
        if emoji and any(c.isalnum() and c.isascii() for c in emoji):
            emoji = ""  # emoji de verdade, não letras
        if texto:
            saida.append({"texto": texto, "emoji": emoji})
    return saida


def _seo(v: Any, midias: dict[str, str], erros: dict[str, str]) -> dict[str, Any]:
    v = v if isinstance(v, dict) else {}
    return {"titulo": _txt(v.get("titulo"), 70, erros, "seo.titulo"), "descricao": _txt(v.get("descricao"), 200, erros, "seo.descricao"), "imagem": _midia(v.get("imagem"), midias, ("imagem",)),
            "favicon": _midia(v.get("favicon"), midias, ("imagem",)), "indexavel": _bool(v.get("indexavel"), False), "cor_tema": _cor(v.get("cor_tema"), "")}


def validar(entrada: Any, midias: dict[str, str], extras_bloqueados: frozenset[str] = frozenset(), limites: Optional[dict[str, Any]] = None) -> tuple[dict[str, Any], dict[str, str]]:
    """(v2 limpo e completo, erros por campo). `midias` = {id: tipo} das mídias DA PESSOA (o que não for dela é descartado).
    `limites` (só para quem tem página por nível, sem ser Kitsune): {"faixas": n, "widgets": n, "video": bool}; passou do limite = erro no campo e o excesso é cortado."""
    e = entrada if isinstance(entrada, dict) else {}
    erros: dict[str, str] = {}
    abas = e.get("abas") if isinstance(e.get("abas"), dict) else {}
    badges = e.get("badges") if isinstance(e.get("badges"), dict) else {}
    ocultos = [b for b in (badges.get("ocultos") if isinstance(badges.get("ocultos"), list) else []) if isinstance(b, str) and re.match(r"^[a-z0-9-]{1,30}$", b)][:40]
    saida = {
        "versao": 2,
        "layout": _lista(e.get("layout"), LAYOUTS, "classico"),
        "visual": _visual(e.get("visual"), midias, erros),
        "musica": _musica(e.get("musica"), midias, erros, extras_bloqueados),
        "digitacao": _digitacao(e.get("digitacao"), erros),
        "links": _links(e.get("links"), midias, erros, extras_bloqueados),
        "links_modo": _lista(e.get("links_modo"), MODOS_LINKS, "lista"),
        "links_alinhamento": _lista(e.get("links_alinhamento"), ALINHAMENTOS, "centro"),
        "widgets": _widgets(e.get("widgets"), erros, extras_bloqueados),
        "abas": {"ativo": _bool(abas.get("ativo"), False), "principal": _txt(abas.get("principal"), 18, erros, "abas.principal") or "Perfil", "segunda": _txt(abas.get("segunda"), 18, erros, "abas.segunda") or "Mais"},
        "badges": {"mostrar": _bool(badges.get("mostrar"), True), "ocultos": ocultos, "proprios": _proprios(badges.get("proprios"), erros)},
        "seo": _seo(e.get("seo"), midias, erros),
        "mural": {"ativo": _bool((e.get("mural") or {}).get("ativo") if isinstance(e.get("mural"), dict) else None, False)},
        "mostrar_visitas": _bool(e.get("mostrar_visitas"), False),
        "portao": {"ativo": _bool((e.get("portao") or {}).get("ativo") if isinstance(e.get("portao"), dict) else None, False),
                   "texto": _txt((e.get("portao") or {}).get("texto") if isinstance(e.get("portao"), dict) else "", 24, erros, "portao.texto") or "[ clique para entrar ]"},
    }
    _aplicar_limites(saida, limites, erros)
    return saida, erros


def _aplicar_limites(v2: dict[str, Any], limites: Optional[dict[str, Any]], erros: dict[str, str]) -> None:
    """Limites de quem não é Kitsune: poucas faixas e widgets e sem vídeo de fundo (Kitsune tem tudo isso: é parte do benefício)."""
    if not limites:
        return
    n = limites.get("faixas")
    if n is not None and len(v2["musica"]["faixas"]) > n:
        erros["musica"] = f"Sem ser Kitsune, a página pode ter até {n} faixa(s) de música. Kitsunes têm até {MAX_FAIXAS}."
        v2["musica"]["faixas"] = v2["musica"]["faixas"][:n]
    n = limites.get("widgets")
    if n is not None and len(v2["widgets"]) > n:
        erros["widgets"] = f"Sem ser Kitsune, a página pode ter até {n} widget(s). Kitsunes têm até {MAX_WIDGETS}."
        v2["widgets"] = v2["widgets"][:n]
    if not limites.get("video", True) and (v2["visual"].get("fundo") or {}).get("tipo") == "video":
        erros["visual.fundo"] = "O vídeo de fundo é um benefício do programa Kitsune."


def midias_usadas(v2: dict[str, Any]) -> set[str]:
    """Todos os ids de mídia que a página usa (para saber se uma mídia pode ser apagada sem quebrar a página)."""
    ids: set[str] = set()
    vis = v2.get("visual", {})
    for caminho in (("fundo", "midia"), ("avatar", "midia"), ("banner", "midia"), ("fonte", "midia"), ("efeitos", "cursor_midia")):
        m = vis.get(caminho[0], {}).get(caminho[1])
        if m:
            ids.add(m)
    for f in v2.get("musica", {}).get("faixas", []):
        ids.update(x for x in (f.get("midia"), f.get("capa")) if x)
    ids.update(l["icone_midia"] for l in v2.get("links", []) if l.get("icone_midia"))
    ids.update(x for x in (v2.get("seo", {}).get("imagem"), v2.get("seo", {}).get("favicon")) if x)
    return ids


def sem_midias(v2: dict[str, Any], ids: set[str]) -> dict[str, Any]:
    """Cópia do v2 sem as mídias indicadas (usado ao importar um modelo: o modelo de outra pessoa nunca traz as mídias dela)."""
    import copy

    d = copy.deepcopy(v2)
    vis = d["visual"]
    for a, b in (("fundo", "midia"), ("avatar", "midia"), ("banner", "midia"), ("fonte", "midia"), ("efeitos", "cursor_midia")):
        if vis[a].get(b) in ids:
            vis[a][b] = None
    for f in d["musica"]["faixas"]:
        f["midia"] = None
    d["musica"]["faixas"] = [f for f in d["musica"]["faixas"] if f.get("externo")]
    for l in d["links"]:
        l["icone_midia"] = None
    d["seo"]["imagem"] = d["seo"]["favicon"] = None
    return d
