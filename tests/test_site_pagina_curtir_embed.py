"""Páginas do SiteMine no navegador de verdade (Chromium headless): música por link (YouTube e Spotify embutidos) e o botão de curtir.
Pula sozinho se o Playwright, o Chromium ou a pasta do site não estiverem aqui (SITEMINE_DIR ou ../SiteMine-main)."""
import http.server
import json
import os
import re
import socketserver
import threading
from pathlib import Path

import pytest

playwright = pytest.importorskip("playwright.sync_api")

RAIZ = Path(os.environ.get("SITEMINE_DIR") or Path(__file__).resolve().parent.parent.parent / "SiteMine-main")
pytestmark = pytest.mark.skipif(not (RAIZ / "js" / "pagina2.js").exists(), reason="pasta do SiteMine não encontrada")
API = "https://botmine-production-70b0.up.railway.app"
YT_ID = "dQw4w9WgXcQ"
SP_ID = "4uLU6hMCjMI75M1A2tKUQC"

HARNESS = """<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><title>t</title>
<link rel="stylesheet" href="/css/fontes.css"><link rel="stylesheet" href="/css/base.css"><link rel="stylesheet" href="/css/paginas.css"><link rel="stylesheet" href="/css/pagina.css"><link rel="stylesheet" href="/css/pagina2.css"></head>
<body><div id="raiz"></div><script src="/js/comum.js"></script><script src="/js/pagina.js"></script><script src="/js/pagina2.js"></script>
<script>
window.montar = (faixas, autoplay, modo) => {
  const v2 = { visual: {}, links: [], widgets: [], abas: {}, mural: {}, portao: { ativo: false, texto: "[ clique para entrar ]" },
    musica: { faixas, autoplay, volume: 40, mostrar: true, estilo: "compacto", loop: false }, midias: {} };
  document.getElementById("raiz").replaceChildren();
  PAGINA.renderizar(document.getElementById("raiz"), { tema: "madeira", fonte: "alegreya", cor: "#e5731c", titulo: "Teste", bio: "oi", blocos: [], v2 }, { modo: modo || "publica" });
};
</script></body></html>"""


@pytest.fixture(scope="module")
def servidor(tmp_path_factory):
    pasta = tmp_path_factory.mktemp("harness2")
    (pasta / "harness.html").write_text(HARNESS, encoding="utf-8")

    class H(http.server.SimpleHTTPRequestHandler):
        def translate_path(self, path):
            p = path.split("?")[0]
            return str(pasta / "harness.html") if p == "/harness.html" else str(RAIZ / p.lstrip("/"))

        def log_message(self, *a):
            pass

    srv = socketserver.TCPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_address[1]}"
    srv.shutdown()


@pytest.fixture(scope="module")
def navegador():
    with playwright.sync_playwright() as p:
        try:
            nav = p.chromium.launch(args=["--autoplay-policy=document-user-activation-required"])
        except Exception as e:
            pytest.skip(f"Chromium indisponível: {e}")
        yield nav
        nav.close()


@pytest.fixture()
def harness(servidor, navegador):
    pg = navegador.new_page()
    erros = []
    pg.on("pageerror", lambda e: erros.append(str(e)))
    pedidos_externos = []

    def externo(rota):
        pedidos_externos.append(rota.request.url)
        rota.fulfill(status=200, headers={"content-type": "text/html"}, body="<html></html>")

    pg.route("https://www.youtube-nocookie.com/**", externo)
    pg.route("https://open.spotify.com/**", externo)
    pg.route(f"{API}/**", lambda r: r.fulfill(status=200, headers={"content-type": "image/png", "access-control-allow-origin": "*"}, body=b""))
    pg.goto(f"{servidor}/harness.html")
    pg.wait_for_function("typeof PAGINA2 !== 'undefined' && typeof VULPUS !== 'undefined'")
    pg._erros = erros  # type: ignore[attr-defined]
    pg._externos = pedidos_externos  # type: ignore[attr-defined]
    yield pg
    pg.close()


def faixa(fonte, ext_id, ext_tipo, **extra):
    return {"titulo": "Minha música", "artista": "Luna", "midia": None, "capa": None, "externo": "https://exemplo.com/x", "direitos": False, "fonte": fonte, "ext_id": ext_id, "ext_tipo": ext_tipo, **extra}


def montar(pg, faixas, autoplay=False, modo="publica"):
    pg.evaluate("([f, a, m]) => montar(f, a, m)", [faixas, autoplay, modo])


# ---------------------------------------------------------------- música por link
def test_youtube_so_carrega_o_player_quando_a_pessoa_toca(harness):
    montar(harness, [faixa("youtube", YT_ID, "video")])
    assert harness.locator(".pg-embed").count() == 1
    assert harness.locator("iframe").count() == 0, "nada de terceiros antes do toque"
    assert harness._externos == []
    assert "Minha música" in harness.inner_text(".pg-embed") and "YouTube" in harness.inner_text(".pg-embed")
    harness.click(".pg-embed .pg-play")
    harness.wait_for_selector("iframe.pg-embed-yt")
    src = harness.get_attribute("iframe", "src")
    assert src.startswith(f"https://www.youtube-nocookie.com/embed/{YT_ID}?") and "autoplay=1" in src
    assert "sandbox" in harness.eval_on_selector("iframe", "e => e.getAttributeNames()")
    assert harness.locator(".pg-embed .pg-play").is_hidden(), "o botão some quando o player entra"
    assert harness._erros == []


def test_spotify_abre_o_player_dele_sem_autoplay(harness):
    montar(harness, [faixa("spotify", SP_ID, "track")])
    harness.click(".pg-embed .pg-play")
    harness.wait_for_selector("iframe.pg-embed-sp")
    src = harness.get_attribute("iframe", "src")
    assert src.startswith(f"https://open.spotify.com/embed/track/{SP_ID}") and "autoplay" not in src
    montar(harness, [faixa("spotify", SP_ID, "playlist")])
    harness.click(".pg-embed .pg-play")
    assert "lista" in harness.get_attribute("iframe", "class")


def test_id_ou_tipo_fora_do_formato_nao_vira_player(harness):
    montar(harness, [faixa("youtube", "curto", "video"), faixa("spotify", SP_ID, "artist"), faixa("youtube", YT_ID + "&x=1", "video"), faixa("soundcloud", YT_ID, "video")])
    assert harness.locator(".pg-embed").count() == 0 and harness.locator("iframe").count() == 0


def test_tocar_sozinho_com_youtube_mostra_o_portao_e_o_clique_abre_o_player_ja_tocando(harness):
    montar(harness, [faixa("youtube", YT_ID, "video")], autoplay=True)
    harness.wait_for_selector(".pg-portao")
    assert harness.locator("iframe").count() == 0
    harness.click(".pg-portao")
    harness.wait_for_selector("iframe.pg-embed-yt")
    assert "autoplay=1" in harness.get_attribute("iframe", "src")
    assert harness.locator(".pg-portao").count() == 0


def test_tocar_sozinho_so_com_spotify_nao_cria_portao_a_toa(harness):
    montar(harness, [faixa("spotify", SP_ID, "track")], autoplay=True)
    harness.wait_for_timeout(300)
    assert harness.locator(".pg-portao").count() == 0, "o Spotify não começa sozinho: portão não adianta"


def test_no_editor_o_player_nao_carrega_e_o_link_nao_se_repete(harness):
    montar(harness, [faixa("youtube", YT_ID, "video")], modo="editor")
    assert harness.locator(".pg-embed .pg-play").is_disabled()
    harness.locator(".pg-embed .pg-play").dispatch_event("click")
    assert harness.locator("iframe").count() == 0
    montar(harness, [faixa("youtube", YT_ID, "video", externo=f"https://www.youtube.com/watch?v={YT_ID}")])
    assert harness.locator("a.pg-externa").count() == 0, "faixa com player não ganha também o botão “Ouvir em…”"
    montar(harness, [faixa("", "", "", externo="https://bandcamp.com/x")])
    assert harness.locator("a.pg-externa").count() == 1


def test_politica_de_seguranca_so_libera_quadros_na_pagina_publica():
    publica = (RAIZ / "p" / "index.html").read_text(encoding="utf-8")
    csp = re.search(r'Content-Security-Policy" content="([^"]+)"', publica).group(1)
    assert "frame-src https://www.youtube-nocookie.com https://open.spotify.com" in csp
    assert "script-src 'self'" in csp and "'unsafe-inline'" not in csp
    for pagina in ("index.html", "comunidade/index.html", "explorar/index.html", "pagina/editar/index.html", "conta/index.html"):
        outro = (RAIZ / pagina).read_text(encoding="utf-8")
        assert "frame-src" not in re.search(r'Content-Security-Policy" content="([^"]+)"', outro).group(1), pagina


# ---------------------------------------------------------------- curtir
def preparar_p(pg, servidor, *, logado, propria=False, curtida=False, total=12):
    chamadas = []
    corpo_pagina = {"slug": "teste", "tipo": "kitsune", "titulo": "Teste", "bio": "oi", "tema": "madeira", "fonte": "alegreya", "cor": "#e5731c", "fundo": "", "blocos": [], "atualizado_em": 1, "curtidas": total}
    estado = {"curtida": curtida, "total": total}

    def rota(r):
        req = r.request
        cors = {"access-control-allow-origin": "*", "access-control-allow-headers": "*", "access-control-allow-methods": "GET,POST,PUT,DELETE,OPTIONS"}
        if req.method == "OPTIONS":
            return r.fulfill(status=204, headers=cors)
        caminho = req.url.split(API)[1].split("?")[0]
        chamadas.append((req.method, caminho))
        if caminho == "/site/pagina/teste":
            return r.fulfill(status=200, headers={**cors, "content-type": "application/json"}, body=json.dumps(corpo_pagina))
        if caminho == "/painel/api/pagina/favorito":
            return r.fulfill(status=200, headers={**cors, "content-type": "application/json"}, body=json.dumps({"ok": True, "favorito": estado["curtida"], "curtida": estado["curtida"], "total": estado["total"], "propria": propria, "pode_moderar": False}))
        if caminho == "/painel/api/pagina/favoritar":
            estado["curtida"] = not estado["curtida"]
            estado["total"] += 1 if estado["curtida"] else -1
            return r.fulfill(status=200, headers={**cors, "content-type": "application/json"}, body=json.dumps({"ok": True, "favorito": estado["curtida"], "curtida": estado["curtida"], "total": estado["total"]}))
        return r.fulfill(status=200, headers={**cors, "content-type": "application/json"}, body="{}")

    pg.route(f"{API}/**", rota)
    if logado:
        pg.add_init_script("localStorage.setItem('vulpus_sessao', 'token-de-teste')")
    pg.goto(f"{servidor}/p/index.html?u=teste")
    pg.wait_for_selector("#acoesArea:not([hidden])")
    return chamadas


def test_quem_nao_entrou_ve_o_total_e_o_convite_para_entrar(servidor, navegador):
    pg = navegador.new_page()
    erros = []
    pg.on("pageerror", lambda e: erros.append(str(e)))
    preparar_p(pg, servidor, logado=False, total=12)
    assert pg.inner_text("#favoritar") == "Curtir (12)"
    pg.click("#favoritar")
    pg.locator("a#favoritar").wait_for()  # (a página pública tem CSP sem eval: nada de wait_for_function com texto)
    assert pg.inner_text("#favoritar") == "Entre para curtir (12)"
    assert "conta/?entrar=1" in pg.get_attribute("#favoritar", "href")
    assert erros == []
    pg.close()


def test_curtir_e_descurtir_atualiza_o_total_na_hora(servidor, navegador):
    pg = navegador.new_page()
    chamadas = preparar_p(pg, servidor, logado=True, total=12)
    pg.locator("#favoritar[aria-pressed='false']:not([disabled])").wait_for()
    assert pg.inner_text("#favoritar") == "Curtir (12)"
    pg.click("#favoritar")
    pg.locator("#favoritar:has-text('Curtida (13)')").wait_for()
    assert pg.get_attribute("#favoritar", "aria-pressed") == "true" and "curtir-ativo" in pg.get_attribute("#favoritar", "class")
    pg.click("#favoritar")
    pg.locator("#favoritar:has-text('Curtir (12)')").wait_for()
    assert ("POST", "/painel/api/pagina/favoritar") in chamadas
    pg.close()


def test_na_propria_pagina_so_mostra_o_total_sem_deixar_curtir(servidor, navegador):
    pg = navegador.new_page()
    preparar_p(pg, servidor, logado=True, propria=True, total=5)
    pg.locator("#favoritar[disabled]").wait_for()
    assert pg.inner_text("#favoritar") == "Curtir (5)"
    pg.close()
