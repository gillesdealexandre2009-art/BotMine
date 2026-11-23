"""Player de música das páginas (SiteMine), no navegador de verdade (Chromium headless): o botão troca para as duas barrinhas ao tocar e volta ao parar;
com "tocar sozinho" o portão "clique para entrar" aparece sozinho e o clique nele já começa a música; sem isso, a música espera o botão.
Pula sozinho se o Playwright, o Chromium ou a pasta do site não estiverem aqui (SITEMINE_DIR ou ../SiteMine-main)."""
import http.server
import io
import os
import socketserver
import struct
import threading
import wave
from pathlib import Path

import pytest

playwright = pytest.importorskip("playwright.sync_api")

RAIZ = Path(os.environ.get("SITEMINE_DIR") or Path(__file__).resolve().parent.parent.parent / "SiteMine-main")
pytestmark = pytest.mark.skipif(not (RAIZ / "js" / "pagina2.js").exists(), reason="pasta do SiteMine não encontrada")
API = "https://botmine-production-70b0.up.railway.app"
PAUSE = "M8 5v14M16 5v14"
PLAY = "M8 5v14l11-7z"

HARNESS = """<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><title>t</title>
<link rel="stylesheet" href="/css/fontes.css"><link rel="stylesheet" href="/css/base.css"><link rel="stylesheet" href="/css/paginas.css"><link rel="stylesheet" href="/css/pagina.css"><link rel="stylesheet" href="/css/pagina2.css"></head>
<body><div id="raiz"></div><script src="/js/comum.js"></script><script src="/js/pagina.js"></script><script src="/js/pagina2.js"></script>
<script>
window.montar = (autoplay, portao) => {
  const v2 = { visual: {}, links: [], widgets: [], abas: {}, mural: {}, portao: { ativo: portao, texto: "[ clique para entrar ]" },
    musica: { faixas: [{ titulo: "Faixa de teste", artista: "Vulpus", midia: "m1" }], autoplay, volume: 40, mostrar: true, estilo: "compacto", loop: false },
    midias: { m1: { url: VULPUS.API + "/site/midia/m1", tipo: "audio", mime: "audio/wav", largura: 0, altura: 0 } } };
  PAGINA.renderizar(document.getElementById("raiz"), { tema: "madeira", fonte: "alegreya", cor: "#e5731c", titulo: "Teste", bio: "oi", blocos: [], v2 }, { modo: "publica" });
};
</script></body></html>"""


def wav_mudo(segundos=2.0):
    b = io.BytesIO()
    with wave.open(b, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(8000)
        w.writeframes(struct.pack("<h", 0) * int(8000 * segundos))
    return b.getvalue()


@pytest.fixture(scope="module")
def servidor(tmp_path_factory):
    pasta = tmp_path_factory.mktemp("harness")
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


@pytest.fixture()
def pagina(servidor):
    with playwright.sync_playwright() as p:
        try:
            nav = p.chromium.launch(args=["--autoplay-policy=document-user-activation-required"])
        except Exception as e:  # sem Chromium instalado
            pytest.skip(f"Chromium indisponível: {e}")
        pg = nav.new_page()
        erros = []
        pg.on("pageerror", lambda e: erros.append(str(e)))
        pg.route(f"{API}/**", lambda r: r.fulfill(status=200, headers={"content-type": "audio/wav", "access-control-allow-origin": "*"}, body=wav_mudo()))
        pg.goto(f"{servidor}/harness.html")
        pg.wait_for_function("typeof PAGINA2 !== 'undefined' && typeof VULPUS !== 'undefined'")
        pg._erros = erros  # type: ignore[attr-defined]
        yield pg
        nav.close()


def caminho_do_botao(pg):
    return pg.eval_on_selector(".pg-play svg path", "e => e.getAttribute('d')")


def test_o_botao_de_play_troca_para_as_duas_barrinhas_e_volta(pagina):
    pagina.evaluate("montar(false, false)")
    assert caminho_do_botao(pagina) == PLAY
    assert pagina.locator(".pg-portao").count() == 0, "sem tocar sozinho e sem portão, não aparece portão"
    pagina.click(".pg-play")
    pagina.wait_for_selector(".pg-player.tocando")
    assert pagina.get_attribute(".pg-play", "aria-label") == "Pausar"
    assert caminho_do_botao(pagina) == PAUSE, "tocando: duas barrinhas"
    pagina.click(".pg-play")
    pagina.wait_for_function("!document.querySelector('.pg-player').classList.contains('tocando')")
    assert pagina.get_attribute(".pg-play", "aria-label") == "Tocar"
    assert caminho_do_botao(pagina) == PLAY, "parado: triângulo de novo"
    assert pagina._erros == []


def test_tocar_sozinho_mostra_o_portao_sozinho_e_o_clique_comeca_a_musica(pagina):
    pagina.evaluate("montar(true, false)")  # o portão está desligado, mas a música toca sozinha: o portão aparece sozinho
    pagina.wait_for_selector(".pg-portao")
    assert not pagina.evaluate("document.querySelector('.pg-player').classList.contains('tocando')"), "antes do toque nenhum navegador deixa tocar"
    pagina.click(".pg-portao")
    pagina.wait_for_selector(".pg-player.tocando", timeout=5000)
    assert pagina.locator(".pg-portao").count() == 0
    assert caminho_do_botao(pagina) == PAUSE
    assert pagina._erros == []


def test_sem_tocar_sozinho_a_musica_espera_o_botao(pagina):
    pagina.evaluate("montar(false, false)")
    pagina.wait_for_timeout(600)
    pagina.mouse.click(5, 5)  # um toque qualquer na página não pode iniciar a música
    pagina.wait_for_timeout(400)
    assert not pagina.evaluate("document.querySelector('.pg-player').classList.contains('tocando')")
