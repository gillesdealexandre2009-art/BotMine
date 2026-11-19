"""API das páginas v2 de verdade (aiohttp + banco real + Discord falso): mídia, analytics, endereços, QR/OG, explorar, mural, widgets, modelos e medalhas."""
import io
import json
from types import SimpleNamespace

import pytest
from aiohttp import FormData
from PIL import Image

import config
from cogs_minecraft.ponte import rota_publica_do_site
from parcerias_fakes import CASA, DONO, ZE, FakeMembro
from test_portal_api import rodar, sessao

OUTRO = 4242
UA = {"User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 17) Mobile Safari"}


@pytest.fixture(autouse=True)
def _midia_tmp(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "MIDIA_DIR", str(tmp_path / "midias"))


def png_bytes(tam=(120, 120), cor=(200, 90, 20)):
    b = io.BytesIO()
    Image.new("RGB", tam, cor).save(b, "PNG")
    return b.getvalue()


def form(bruto, nome="a.png"):
    f = FormData()
    f.add_field("arquivo", bruto, filename=nome, content_type="application/octet-stream")
    return f


async def kitsune(cen, uid=ZE):
    await cen.banco.set_config(CASA, "cargo_kitsune", "555")
    m = FakeMembro(uid, cen.casa)
    m.roles = [SimpleNamespace(id=555)]
    cen.casa.membros = {**getattr(cen.casa, "membros", {}), uid: m}
    try:
        h = await sessao(cen, uid=uid, guilds=())
    except Exception:  # a sessão desse usuário já existia (o teste pediu antes)
        h = {"Authorization": f"Bearer tok{uid}m"}
    return m, h


async def salvar(c, h, slug, v2=None, extra=None, publicar=True):
    corpo = {"slug": slug, "tipo": "kitsune", "pagina": {"tema": "brasa", "titulo": "Zé", "bio": "oi", "blocos": [], **({"v2": v2} if v2 is not None else {}), **(extra or {})}}
    r = await c.put("/painel/api/pagina/minha", json=corpo, headers=h)
    assert r.status == 200, await r.text()
    if publicar:
        assert (await c.post("/painel/api/pagina/publicar", json={"tipo": "kitsune"}, headers=h)).status == 200
    return await r.json()


def test_rotas_publicas_novas_passam_sem_token_do_minecraft():
    for m, caminho in (("GET", "/site/midia/abc"), ("GET", "/site/explorar"), ("GET", "/site/pagina/ze/qr.svg"), ("GET", "/site/pagina/ze/og.png"), ("GET", "/site/pagina/ze/mural"),
                       ("GET", "/site/pagina/ze/widget/w1"), ("GET", "/site/paginas-sitemap.xml"), ("POST", "/site/pagina/ze/visita"), ("POST", "/site/pagina/ze/clique"), ("GET", "/p/ze")):
        assert rota_publica_do_site(m, caminho), (m, caminho)
    for m, caminho in (("POST", "/site/midia/abc"), ("PUT", "/site/pagina/ze/visita"), ("POST", "/site/pagina/ze/mural"), ("GET", "/mc/status"), ("DELETE", "/site/pagina/ze/clique")):
        assert not rota_publica_do_site(m, caminho), (m, caminho)


def test_midia_envio_validacao_servir_e_dono():
    async def corpo(cen, c):
        _, h = await kitsune(cen)
        sem = await sessao(cen, uid=OUTRO, guilds=())
        assert (await c.post("/painel/api/pagina/midia?tipo=imagem", data=form(png_bytes()), headers=sem)).status == 403  # sem direito a página
        r = await c.post("/painel/api/pagina/midia?tipo=imagem&nome=capa.png&pasta=Fotos", data=form(png_bytes()), headers=h)
        d = await r.json()
        assert r.status == 200 and d["tipo"] == "imagem" and d["mime"] == "image/webp" and d["pasta"] == "Fotos" and d["url"].endswith("/site/midia/" + d["id"])
        # nome ou extensão não enganam: um "png" que é texto/HTML/SVG é recusado
        for ruim, tipo in ((b"<svg onload=alert(1)>", "imagem"), (b"MZ\x90\x00" + b"0" * 64, "imagem"), (png_bytes(), "video"), (png_bytes(), "audio"), (b"x", "exe")):
            r = await c.post(f"/painel/api/pagina/midia?tipo={tipo}", data=form(ruim, "foto.png"), headers=h)
            assert r.status == 400, tipo
        r = await c.post("/painel/api/pagina/midia?tipo=cursor", data=form(b"0" * (config and 200 * 1024)), headers=h)
        assert r.status == 413  # passa do limite do tipo, cortado durante a leitura
        # servir: público, Content-Type fixo, nosniff, CSP sem script, Range
        ver = await c.get(f"/site/midia/{d['id']}")
        corpo_img = await ver.read()
        assert ver.status == 200 and ver.headers["Content-Type"] == "image/webp" and ver.headers["X-Content-Type-Options"] == "nosniff" and "default-src 'none'" in ver.headers["Content-Security-Policy"]
        assert corpo_img[:4] == b"RIFF" and ver.headers["Accept-Ranges"] == "bytes"
        r2 = await c.get(f"/site/midia/{d['id']}", headers={"Range": "bytes=0-9"})
        assert r2.status == 206 and len(await r2.read()) == 10 and r2.headers["Content-Range"].startswith("bytes 0-9/")
        assert (await c.get(f"/site/midia/{d['id']}", headers={"Range": "bytes=99999999-"})).status == 416
        assert (await c.get("/site/midia/../../etc/passwd")).status in (404, 400)
        assert (await c.get("/site/midia/" + "0" * 24)).status == 404
        # lista, pastas, uso e dono
        lista = await (await c.get("/painel/api/pagina/midia", headers=h)).json()
        assert [m["id"] for m in lista["midias"]] == [d["id"]] and lista["pastas"] == ["Fotos"] and lista["uso"]["arquivos"] == 1
        outro_k, ho = await kitsune(cen, uid=OUTRO)
        assert (await (await c.get("/painel/api/pagina/midia", headers=ho)).json())["midias"] == []
        assert (await c.delete(f"/painel/api/pagina/midia/{d['id']}", headers=ho)).status == 404
        assert (await c.put(f"/painel/api/pagina/midia/{d['id']}", json={"nome": "x"}, headers=ho)).status == 404
        # editar, substituir (mesmo id) e apagar
        r = await c.put(f"/painel/api/pagina/midia/{d['id']}", json={"nome": "nova", "pasta": "Capas"}, headers=h)
        assert (await r.json())["nome"] == "nova"
        r = await c.post(f"/painel/api/pagina/midia/{d['id']}/substituir", data=form(png_bytes((200, 100), (0, 0, 255))), headers=h)
        assert r.status == 200 and (await r.json())["largura"] == 200 and (await r.json())["id"] == d["id"]
        assert (await c.delete(f"/painel/api/pagina/midia/{d['id']}", headers=h)).status == 200
        assert (await c.get(f"/site/midia/{d['id']}")).status == 404

    rodar(corpo)


def test_midia_cotas_e_em_uso():
    from utils import midia as M

    async def corpo(cen, c):
        _, h = await kitsune(cen)
        ids = []
        for i in range(3):
            r = await c.post("/painel/api/pagina/midia?tipo=imagem", data=form(png_bytes((64, 64), (i * 40, 5, 5))), headers=h)
            ids.append((await r.json())["id"])
        await salvar(c, h, "ze-raposa", {"visual": {"avatar": {"midia": ids[0]}}})
        r = await c.delete(f"/painel/api/pagina/midia/{ids[0]}", headers=h)
        assert r.status == 409 and (await r.json())["em_uso"] is True  # usada na página: pede confirmação
        lista = {m["id"]: m["em_uso"] for m in (await (await c.get("/painel/api/pagina/midia", headers=h)).json())["midias"]}
        assert lista[ids[0]] is True and lista[ids[1]] is False
        assert (await c.delete(f"/painel/api/pagina/midia/{ids[1]}", headers=h)).status == 200
        assert (await c.delete(f"/painel/api/pagina/midia/{ids[0]}?forcar=1", headers=h)).status == 200
        # limite de arquivos e de espaço
        for i in range(M.MAX_ARQUIVOS_POR_PESSOA):
            await cen.banco.midia_criar(f"{i:024x}", ZE, "imagem", "image/webp", "x", "", 10, 16, 16, "x")
        r = await c.post("/painel/api/pagina/midia?tipo=imagem", data=form(png_bytes()), headers=h)
        assert r.status == 429 and (await r.json())["erro"] == "arquivos_demais"

    rodar(corpo)


def test_pagina_v2_salva_so_midia_propria_e_publica_com_urls_selos_e_medalha():
    async def corpo(cen, c):
        m, h = await kitsune(cen)
        _, ho = await kitsune(cen, uid=OUTRO)
        a = (await (await c.post("/painel/api/pagina/midia?tipo=imagem", data=form(png_bytes()), headers=h)).json())["id"]
        alheia = (await (await c.post("/painel/api/pagina/midia?tipo=imagem", data=form(png_bytes((80, 80))), headers=ho)).json())["id"]
        v2 = {"layout": "moderno", "visual": {"avatar": {"midia": a}, "banner": {"midia": alheia}, "cores": {"destaque": "#abcdef", "texto": "javascript:x"}},
              "links": [{"rede": "github", "url": "https://github.com/ze", "titulo": "GH"}, {"rede": "youtube", "url": "javascript:alert(1)"}], "badges": {"proprios": [{"texto": "Gamer", "emoji": "🎮"}]},
              "digitacao": {"ativo": True, "textos": ["oi", "tchau"]}, "mural": {"ativo": True}, "mostrar_visitas": True}
        r = await c.put("/painel/api/pagina/minha", json={"slug": "ze-raposa", "tipo": "kitsune", "pagina": {"titulo": "Zé", "v2": v2}}, headers=h)
        d = await r.json()
        assert r.status == 400 and "v2.links.1.url" in d["erros"]  # link perigoso: erro, nada é salvo
        v2["links"].pop()
        d = await salvar(c, h, "ze-raposa", v2)
        sal = d["pagina"]["v2"]
        assert sal["visual"]["avatar"]["midia"] == a and sal["visual"]["banner"]["midia"] is None  # mídia de OUTRA pessoa é descartada
        assert sal["visual"]["cores"]["texto"] == "#f7ecdc" and sal["layout"] == "moderno"
        # medalhas: cargo configurado que a pessoa tem
        await cen.banco.medalha_salvar(CASA, 777, "Builder", "🧱", "Construiu coisas")
        m.roles.append(SimpleNamespace(id=777))
        pub = await (await c.get("/site/pagina/ze-raposa")).json()
        v = pub["v2"]
        assert v["layout"] == "moderno" and v["midias"][a]["url"].endswith("/site/midia/" + a) and v["midias"][a]["tipo"] == "imagem"
        ids = {s["id"]: s for s in v["selos"]}
        assert ids["kitsune"]["verificado"] is True and ids["medalha-777"]["rotulo"] == "Builder" and ids["medalha-777"]["verificado"] is True
        assert any(s["categoria"] == "proprio" and s["verificado"] is False for s in v["selos"])  # selo escrito pela pessoa nunca ganha o visto
        assert "medalha-1571501152862871586" not in ids  # só quem tem o cargo
        assert v["url_qr"].endswith("/site/pagina/ze-raposa/qr.svg") and v["visitas"] == 0
        # perder o cargo = perder a medalha; esconder também funciona
        m.roles.pop()
        assert "medalha-777" not in {s["id"] for s in (await (await c.get("/site/pagina/ze-raposa")).json())["v2"]["selos"]}
        # editor antigo (sem v2) não apaga o que foi montado
        r = await c.put("/painel/api/pagina/minha", json={"slug": "ze-raposa", "tipo": "kitsune", "pagina": {"titulo": "Zé 3"}}, headers=h)
        assert (await r.json())["pagina"]["v2"]["layout"] == "moderno"

    rodar(corpo)


def test_analytics_conta_so_real_e_estatisticas_do_dono():
    async def corpo(cen, c):
        _, h = await kitsune(cen)
        await salvar(c, h, "ze-raposa", {"links": [{"id": "gh", "rede": "github", "url": "https://github.com/ze", "titulo": "GH"}, {"id": "oculto", "rede": "site", "url": "https://exemplo.com", "oculto": True}]})
        assert (await c.post("/site/pagina/nao-existe/visita", json={}, headers=UA)).status == 404
        await c.post("/site/pagina/ze-raposa/visita", json={"ref": "https://www.discord.com/channels/1/2?x=1"}, headers=UA)
        await c.post("/site/pagina/ze-raposa/visita", json={}, headers=UA)  # mesmo visitante, mesmo dia: view sem novo único
        await c.post("/site/pagina/ze-raposa/visita", json={}, headers={"User-Agent": "Discordbot/2.0"})  # prévia de link não conta
        await c.post("/site/pagina/ze-raposa/visita", json={}, headers={})  # sem UA não conta
        await c.post("/site/pagina/ze-raposa/visita", json={}, headers={**UA, **h})  # o dono vendo a própria página não conta
        assert (await c.post("/site/pagina/ze-raposa/clique", json={"link": "gh"}, headers=UA)).status == 200
        assert (await c.post("/site/pagina/ze-raposa/clique", json={"link": "oculto"}, headers=UA)).status == 400  # link escondido/inexistente não conta
        assert (await c.post("/site/pagina/ze-raposa/clique", json={"link": "../x"}, headers=UA)).status == 400
        e = await (await c.get("/painel/api/pagina/estatisticas?tipo=kitsune&dias=7", headers=h)).json()
        assert e["atual"] == {"views": 2, "unicos": 1, "cliques": 1} and e["links"] == [{"id": "gh", "cliques": 1, "titulo": "GH", "ctr": 50.0}]
        assert e["referencias"] == [{"host": "discord.com", "visitas": 1}] and e["dispositivos"] == [{"tipo": "celular", "visitas": 2}]
        assert e["paises"] is None and "IP" in e["metodologia"] and len(e["serie"]) == 7 and e["media_diaria"] == round(2 / 7, 1)
        _, ho = await kitsune(cen, uid=OUTRO)
        r = await c.get("/painel/api/pagina/estatisticas?tipo=kitsune", headers=ho)
        assert r.status == 400  # a outra pessoa nem tem página: não vê as do Zé
        assert (await c.get("/painel/api/pagina/estatisticas?tipo=kitsune")).status == 401

    rodar(corpo)


def test_enderecos_alias_principal_qr_e_imagem_de_compartilhamento():
    async def corpo(cen, c):
        _, h = await kitsune(cen)
        await salvar(c, h, "ze-raposa", {"seo": {"titulo": "Zé Raposa", "indexavel": True}, "links": [{"url": "https://github.com/ze", "titulo": "GH"}]})
        r = await c.post("/painel/api/pagina/enderecos", json={"tipo": "kitsune", "alias": "zeze"}, headers=h)
        assert r.status == 200 and (await r.json())["aliases"] == ["zeze"]
        for ruim in ("zeze", "ze-raposa", "admin", "a", "Com Espaço"):
            assert (await c.post("/painel/api/pagina/enderecos", json={"tipo": "kitsune", "alias": ruim}, headers=h)).status in (400, 409), ruim
        for n in ("um", "dois"):
            await c.post("/painel/api/pagina/enderecos", json={"tipo": "kitsune", "alias": f"ze-{n}"}, headers=h)
        assert (await c.post("/painel/api/pagina/enderecos", json={"tipo": "kitsune", "alias": "ze-tres"}, headers=h)).status == 400  # no máximo 3 extras
        # o alias abre a página e o link curto; o endereço do alias não pode ser pego por outra página
        assert (await (await c.get("/site/pagina/zeze")).json())["slug"] == "ze-raposa"
        og = await (await c.get("/p/zeze")).text()
        assert "?u=ze-raposa" in og and "Zé Raposa" in og and 'content="index,follow"' in og and "application/ld+json" in og
        _, ho = await kitsune(cen, uid=OUTRO)
        r = await c.put("/painel/api/pagina/minha", json={"slug": "zeze", "tipo": "kitsune", "pagina": {"titulo": "x"}}, headers=ho)
        assert r.status == 400 and "slug" in (await r.json())["erros"]
        livre = await (await c.get("/painel/api/pagina/slug?valor=zeze&tipo=kitsune", headers=ho)).json()
        assert livre["livre"] is False
        # trocar o principal: o antigo vira alias e continua funcionando
        r = await c.post("/painel/api/pagina/enderecos/principal", json={"tipo": "kitsune", "alias": "zeze"}, headers=h)
        d = await r.json()
        assert r.status == 200 and d["principal"] == "zeze" and "ze-raposa" in d["aliases"]
        assert (await (await c.get("/site/pagina/ze-raposa")).json())["slug"] == "zeze"
        assert (await c.delete("/painel/api/pagina/enderecos?tipo=kitsune&alias=ze-um", headers=h)).status == 200
        # QR e imagem de compartilhamento
        svg = await c.get("/site/pagina/zeze/qr.svg")
        assert svg.status == 200 and svg.headers["Content-Type"] == "image/svg+xml" and b"<svg" in await svg.read()
        qr_png = await c.get("/site/pagina/zeze/qr.svg?formato=png")
        assert (await qr_png.read())[:8] == b"\x89PNG\r\n\x1a\n"
        og_img = await c.get("/site/pagina/zeze/og.png")
        raw = await og_img.read()
        assert og_img.status == 200 and raw[:8] == b"\x89PNG\r\n\x1a\n" and Image.open(io.BytesIO(raw)).size == (1200, 630)
        # sitemap só com quem pediu indexação E está na descoberta
        assert "zeze" not in await (await c.get("/site/paginas-sitemap.xml")).text()
        await c.put("/painel/api/pagina/visibilidade", json={"tipo": "kitsune", "publico": True}, headers=h)
        assert "/p/zeze" in await (await c.get("/site/paginas-sitemap.xml")).text()

    rodar(corpo)


def test_explorar_visibilidade_favoritos_e_derrubada():
    async def corpo(cen, c):
        _, h = await kitsune(cen)
        await salvar(c, h, "ze-raposa", {}, {"bio": "construo coisas legais"}, publicar=False)
        r = await c.put("/painel/api/pagina/visibilidade", json={"tipo": "kitsune", "publico": True}, headers=h)
        assert r.status == 400  # só publicada aparece em Explorar
        await c.post("/painel/api/pagina/publicar", json={"tipo": "kitsune"}, headers=h)
        assert (await c.put("/painel/api/pagina/visibilidade", json={"tipo": "kitsune", "publico": True}, headers=h)).status == 200
        ex = await (await c.get("/site/explorar")).json()
        assert [p["slug"] for p in ex["paginas"]] == ["ze-raposa"] and ex["paginas"][0]["bio"].startswith("construo")
        assert [p["slug"] for p in (await (await c.get("/site/explorar?q=construo")).json())["paginas"]] == ["ze-raposa"]
        assert (await (await c.get("/site/explorar?q=inexistente")).json())["paginas"] == []
        assert (await (await c.get("/site/explorar?ordem=destaques")).json())["paginas"] == []
        await cen.banco.badge_conceder(ZE, "destaque", "bonito", DONO)
        assert len((await (await c.get("/site/explorar?ordem=destaques")).json())["paginas"]) == 1
        # favoritar: não a própria; alterna; lista
        assert (await c.post("/painel/api/pagina/favoritar", json={"slug": "ze-raposa"}, headers=h)).status == 400
        _, ho = await kitsune(cen, uid=OUTRO)
        assert (await (await c.post("/painel/api/pagina/favoritar", json={"slug": "ze-raposa"}, headers=ho)).json())["favorito"] is True
        assert [p["slug"] for p in (await (await c.get("/painel/api/pagina/favoritos", headers=ho)).json())["paginas"]] == ["ze-raposa"]
        assert (await (await c.get("/painel/api/pagina/favorito?slug=ze-raposa", headers=ho)).json())["favorito"] is True
        # derrubada some de tudo
        await cen.banco.pagina_mudar_status("ze-raposa", ("publicada",), "derrubada", "teste")
        assert (await (await c.get("/site/explorar")).json())["paginas"] == []
        assert (await (await c.get("/painel/api/pagina/favoritos", headers=ho)).json())["paginas"] == []

    rodar(corpo)


def test_mural_moderado():
    async def corpo(cen, c):
        _, h = await kitsune(cen)
        await salvar(c, h, "ze-raposa", {"mural": {"ativo": False}})
        visit = await sessao(cen, uid=OUTRO, visitante=True, guilds=())
        assert (await c.post("/painel/api/pagina/mural", json={"slug": "ze-raposa", "texto": "oi"}, headers=visit)).status == 403  # mural desligado
        await salvar(c, h, "ze-raposa", {"mural": {"ativo": True}})
        assert (await (await c.get("/site/pagina/ze-raposa/mural")).json())["ativo"] is True
        for ruim in ("visite https://golpe.com", "entra no discord.gg/xyz", "@everyone olha", "nitro gratis aqui", "a", "x" * 300):
            assert (await c.post("/painel/api/pagina/mural", json={"slug": "ze-raposa", "texto": ruim}, headers=visit)).status == 400, ruim
        r = await c.post("/painel/api/pagina/mural", json={"slug": "ze-raposa", "texto": "<b>Bonita</b> página!"}, headers=visit)
        d = await r.json()
        assert r.status == 200 and d["mensagens"][0]["texto"] == "<b>Bonita</b> página!"  # o texto é guardado como texto; o site mostra com textContent
        assert (await c.post("/painel/api/pagina/mural", json={"slug": "ze-raposa", "texto": "outra logo"}, headers=visit)).status == 429  # espera entre recados
        assert (await c.delete(f"/painel/api/pagina/mural?slug=ze-raposa&id={d['mensagens'][0]['id']}", headers=visit)).status == 403  # visitante não apaga
        assert (await c.delete(f"/painel/api/pagina/mural?slug=ze-raposa&id={d['mensagens'][0]['id']}", headers=h)).status == 200  # a dona da página apaga
        assert (await (await c.get("/site/pagina/ze-raposa/mural")).json())["mensagens"] == []
        assert (await c.post("/painel/api/pagina/mural", json={"slug": "ze-raposa", "texto": "oi"})).status == 401

    rodar(corpo)


def test_widgets_dados_reais_com_cache_e_falha_honesta():
    async def corpo(cen, c):
        _, h = await kitsune(cen)
        ws = [{"id": "clima", "tipo": "clima", "config": {"cidade": "Recife"}}, {"id": "gh", "tipo": "github", "config": {"usuario": "ze-dev"}}, {"id": "yt", "tipo": "youtube", "config": {"canal_id": "UC" + "a" * 22}},
              {"id": "srv", "tipo": "discord_servidor", "config": {"convite": "vulpus"}}, {"id": "rb", "tipo": "roblox", "config": {"usuario": "Ze_123"}}, {"id": "lf", "tipo": "lastfm", "config": {"usuario": "zeze"}},
              {"id": "pres", "tipo": "discord_presenca"}, {"id": "mc", "tipo": "minecraft"}, {"id": "vis", "tipo": "visitas"}, {"id": "rel", "tipo": "relogio", "config": {"fuso": "America/Recife"}},
              {"id": "sobre", "tipo": "sobre", "config": {"texto": "oi"}}]
        await salvar(c, h, "ze-raposa", {"widgets": ws})
        chamadas = []

        async def falso(url, params=None, headers=None, metodo="GET", json_corpo=None, texto=False):
            chamadas.append(url)
            if "geocoding" in url:
                return {"results": [{"name": "Recife", "country": "Brasil", "latitude": -8.05, "longitude": -34.9}]}
            if "open-meteo.com/v1/forecast" in url:
                return {"current": {"temperature_2m": 29.6, "weather_code": 2, "wind_speed_10m": 14, "is_day": 1}}
            if url.endswith("/users/ze-dev"):
                return {"login": "ze-dev", "name": "Zé", "avatar_url": "https://avatars.githubusercontent.com/u/1", "followers": 7, "following": 2, "public_repos": 3, "html_url": "https://github.com/ze-dev"}
            if url.endswith("/repos"):
                return [{"name": "a", "stargazers_count": 3, "language": "Python", "html_url": "https://github.com/ze-dev/a", "fork": False}, {"name": "f", "fork": True}]
            if "youtube.com/feeds" in url:
                return "<feed><title>Canal do Zé</title><entry><yt:videoId>abcdefghijk</yt:videoId><title>Vídeo &amp; cia</title><published>2026-01-02T00:00:00</published></entry></feed>"
            if "discord.com/api" in url:
                return {"guild": {"id": "1", "name": "VULPUS", "icon": "ic"}, "approximate_member_count": 900, "approximate_presence_count": 120}
            if "usernames" in url:
                from site_api.paginas3 import Indisponivel

                raise Indisponivel("indisponivel", "Serviço indisponível no momento.")
            if "lanyard" in url:
                return {"success": True, "data": {"discord_status": "online", "activities": [{"type": 0, "name": "Minecraft"}], "spotify": {"song": "Canção", "artist": "Alguém", "album": "Álbum", "album_art_url": "https://i.scdn.co/x"}}}
            raise AssertionError(url)

        cen.painel.paginas.v3._http = falso
        v3 = cen.painel.paginas.v3

        async def pegar(wid):
            return await (await c.get(f"/site/pagina/ze-raposa/widget/{wid}")).json()

        d = await pegar("clima")
        assert d["ok"] and d["dados"]["temperatura"] == 30 and d["dados"]["cidade"] == "Recife" and d["dados"]["descricao"] == "Parcialmente nublado"
        n = len(chamadas)
        await pegar("clima")
        assert len(chamadas) == n  # cache: a segunda não chama o serviço de fora
        d = await pegar("gh")
        assert d["dados"]["seguidores"] == 7 and [r["nome"] for r in d["dados"]["repos"]] == ["a"]
        d = await pegar("yt")
        assert d["dados"]["videos"][0]["titulo"] == "Vídeo & cia" and d["dados"]["videos"][0]["thumb"].startswith("https://i.ytimg.com/")
        d = await pegar("srv")
        assert d["dados"]["membros"] == 900 and d["dados"]["icone"].endswith("/icons/1/ic.png?size=128")
        d = await pegar("rb")
        assert d["ok"] is False and d["motivo"] == "indisponivel"  # falha de fora vira "indisponível", nunca dado inventado
        d = await pegar("pres")
        assert d["dados"]["status"] == "online" and d["dados"]["spotify"]["musica"] == "Canção"
        d = await pegar("lf")
        assert d["ok"] is False and d["motivo"] == "sem_chave"  # sem a chave da VULPUS, o widget diz a verdade
        d = await pegar("mc")
        assert d["ok"] is False and d["motivo"] == "privado"
        assert (await pegar("vis"))["dados"]["total"] == 0
        for estatico in ("rel", "sobre", "nao-existe"):
            assert (await c.get(f"/site/pagina/ze-raposa/widget/{estatico}")).status == 404
        # a presença é SEMPRE da dona da página: a configuração não escolhe outro id
        assert any(u.endswith(f"/users/{ZE}") for u in chamadas)
        rec = await (await c.get("/painel/api/pagina/recursos", headers=h)).json()
        assert {w["tipo"]: w["disponivel"] for w in rec["widgets"]}["lastfm"] is False and len(rec["redes"]) >= 18 and rec["podem_enviar_midia"] is True
        assert v3

    rodar(corpo)


def test_modelos_publicar_aplicar_so_o_visual_sem_apagar_nada():
    async def corpo(cen, c):
        _, ha = await kitsune(cen)
        _, hb = await kitsune(cen, uid=OUTRO)
        av = (await (await c.post("/painel/api/pagina/midia?tipo=imagem", data=form(png_bytes()), headers=ha)).json())["id"]
        await salvar(c, ha, "ze-raposa", {"layout": "elegante", "visual": {"avatar": {"midia": av}, "cores": {"destaque": "#ff00aa"}, "cartao": {"raio": 4}, "efeitos": {"fundo": "neve"}},
                                         "links": [{"url": "https://github.com/ze", "titulo": "Segredo do Zé"}], "digitacao": {"ativo": True, "textos": ["meu texto"]}}, {"tema": "noite", "cor": "#112233"})
        r = await c.post("/painel/api/pagina/modelos", json={"tipo": "kitsune", "nome": "Neve rosa", "descricao": "bonito", "tags": ["neve", "Rosa", "x" * 50], "visibilidade": "publico"}, headers=ha)
        m = await r.json()
        assert r.status == 200 and m["tags"][:2] == ["neve", "rosa"] and m["meu"] is True
        txt = json.dumps(m["dados"])
        assert av not in txt and "Segredo" not in txt and "meu texto" not in txt  # modelo = só forma: nada de mídia, link nem texto pessoal
        assert (await c.post("/painel/api/pagina/modelos", json={"tipo": "kitsune", "nome": "x"}, headers=ha)).status == 400
        # B vê na vitrine, favorita e aplica só as partes escolhidas
        lista = await (await c.get("/painel/api/pagina/modelos?q=Neve%20rosa", headers=hb)).json()
        assert [x["nome"] for x in lista["modelos"]] == ["Neve rosa"]
        assert (await (await c.post(f"/painel/api/pagina/modelos/{m['id']}/favoritar", headers=hb)).json())["favorito"] is True
        assert [x["id"] for x in (await (await c.get("/painel/api/pagina/modelos?escopo=favoritos", headers=hb)).json())["modelos"]] == [m["id"]]
        await salvar(c, hb, "outro-ze", {"links": [{"url": "https://github.com/outro", "titulo": "Meu link"}], "digitacao": {"ativo": True, "textos": ["texto do outro"]}}, {"titulo": "Título do outro", "bio": "bio do outro"})
        base = {"tipo": "kitsune"}
        assert (await c.post(f"/painel/api/pagina/modelos/{m['id']}/aplicar", json={**base, "partes": []}, headers=hb)).status == 400
        previa = await (await c.post(f"/painel/api/pagina/modelos/{m['id']}/aplicar", json={**base, "partes": ["layout", "cores"], "salvar": False}, headers=hb)).json()
        assert previa["salvo"] is False and previa["pagina"]["v2"]["layout"] == "elegante"
        atual = await (await c.get("/painel/api/pagina/minha?tipo=kitsune", headers=hb)).json()
        assert atual["pagina"]["v2"]["layout"] == "classico"  # prévia não salvou
        ok = await (await c.post(f"/painel/api/pagina/modelos/{m['id']}/aplicar", json={**base, "partes": ["layout", "cores", "efeitos", "tema"]}, headers=hb)).json()
        p = ok["pagina"]
        assert ok["salvo"] is True and p["v2"]["layout"] == "elegante" and p["v2"]["visual"]["cores"]["destaque"] == "#ff00aa" and p["v2"]["visual"]["efeitos"]["fundo"] == "neve"
        assert p["tema"] == "noite" and p["cor"] == "#112233"
        assert p["v2"]["visual"]["cartao"]["raio"] == 18  # parte não escolhida não mudou
        assert p["titulo"] == "Título do outro" and p["bio"] == "bio do outro" and p["v2"]["links"][0]["titulo"] == "Meu link" and p["v2"]["digitacao"]["textos"] == ["texto do outro"]
        assert p["v2"]["visual"]["avatar"]["midia"] is None  # nunca herda a mídia da outra pessoa
        assert (await cen.banco.template_obter(m["id"]))["usos"] == 1
        # permissões: privado só do dono; editar/apagar só do dono
        priv = await (await c.post("/painel/api/pagina/modelos", json={"tipo": "kitsune", "nome": "Segredo", "visibilidade": "privado"}, headers=ha)).json()
        assert (await c.get(f"/painel/api/pagina/modelos/{priv['id']}", headers=hb)).status == 404
        assert [x["nome"] for x in (await (await c.get("/painel/api/pagina/modelos", headers=hb)).json())["modelos"] if x["autor"] != "VULPUS"] == ["Neve rosa"]
        assert (await c.put(f"/painel/api/pagina/modelos/{m['id']}", json={"nome": "roubo"}, headers=hb)).status == 403
        assert (await c.delete(f"/painel/api/pagina/modelos/{m['id']}", headers=hb)).status == 403
        r = await c.put(f"/painel/api/pagina/modelos/{m['id']}", json={"nome": "Neve rosa 2", "visibilidade": "nao_listado"}, headers=ha)
        assert (await r.json())["visibilidade"] == "nao_listado"
        assert [x for x in (await (await c.get("/painel/api/pagina/modelos", headers=hb)).json())["modelos"] if x["autor"] != "VULPUS"] == []  # não listado some da vitrine, mas abre pelo link
        assert (await c.get(f"/painel/api/pagina/modelos/{m['id']}", headers=hb)).status == 200
        assert (await c.delete(f"/painel/api/pagina/modelos/{m['id']}", headers=ha)).status == 200

    rodar(corpo)


def test_medalhas_semeadas_e_configuraveis():
    async def corpo(cen, c):
        b = cen.banco
        ms = await b.medalhas_listar(CASA)
        assert {m["role_id"] for m in ms} == {1571501152862871586, 1563546260663701566, 1565322841027641447, 1556358026900930581, 1556105217865551892, 1556105175163207800, 1561367707914604594, 1554136978734325821}
        assert next(m for m in ms if m["role_id"] == 1571501152862871586)["emoji"] == "💀"
        await b.medalha_salvar(CASA, 999, "Nova", "🌟", "descrição")
        await b.medalha_salvar(CASA, 999, "Nova 2", "🌟", "")  # editar o mesmo cargo atualiza, não duplica
        assert len(await b.medalhas_listar(CASA)) == 9 and any(m["rotulo"] == "Nova 2" for m in await b.medalhas_listar(CASA))
        assert await b.medalha_remover(CASA, 999) and not await b.medalha_remover(CASA, 999)
        assert len(await b.medalhas_listar(CASA)) == 8  # as iniciais só entram uma vez: apagar uma não faz ela voltar
        await b.medalha_remover(CASA, 1554136978734325821)
        assert len(await b.medalhas_listar(CASA)) == 7

    rodar(corpo)


def test_secao_medalhas_do_setup():
    import asyncio

    from cogs.configuracao import SECAO_CLASSES, SECOES, Configuracao, SecaoMedalhas

    async def corpo(cen, c):
        assert "medalhas" in SECOES and SECAO_CLASSES["medalhas"] is SecaoMedalhas and "nova medalha" in SECOES["medalhas"][0].lower()
        cog = Configuracao(cen.bot)
        view = SecaoMedalhas(cog, DONO, cen.casa)
        emb = await view.construir_embed()
        assert "Anjo Caído" in emb.description and "Heian" in emb.description

    rodar(corpo)


def test_widget_previa_do_editor_usa_a_configuracao_ainda_nao_publicada():
    async def corpo(cen, c):
        _, h = await kitsune(cen)
        chamadas = []

        async def falso(url, params=None, headers=None, metodo="GET", json_corpo=None, texto=False):
            chamadas.append(url)
            if "geocoding" in url:
                return {"results": [{"name": "Natal", "country": "Brasil", "latitude": -5.8, "longitude": -35.2}]}
            return {"current": {"temperature_2m": 31, "weather_code": 0, "wind_speed_10m": 9, "is_day": 1}}

        cen.painel.paginas.v3._http = falso
        base = {"tipo": "kitsune", "widget": "clima"}
        assert (await c.post("/painel/api/pagina/widget-previa", json={**base, "config": {"cidade": "Natal"}})).status == 401
        r = await (await c.post("/painel/api/pagina/widget-previa", json={**base, "config": {"cidade": "Natal"}}, headers=h)).json()
        assert r["ok"] and r["dados"]["cidade"] == "Natal" and r["dados"]["temperatura"] == 31  # sem página salva nem publicada
        r = await (await c.post("/painel/api/pagina/widget-previa", json={**base, "config": {"cidade": ""}}, headers=h)).json()
        assert r["ok"] is False and r["motivo"] == "config" and "cidade" in r["mensagem"].lower()
        assert (await c.post("/painel/api/pagina/widget-previa", json={**base, "widget": "relogio", "config": {}}, headers=h)).status == 400  # estático não busca
        sem = await sessao(cen, uid=OUTRO, guilds=())
        assert (await c.post("/painel/api/pagina/widget-previa", json={**base, "config": {"cidade": "Natal"}}, headers=sem)).status == 403
        n = len(chamadas)
        await c.post("/painel/api/pagina/widget-previa", json={**base, "config": {"cidade": "Natal"}}, headers=h)
        assert len(chamadas) == n  # cache

    rodar(corpo)


def test_modelos_prontos_da_vulpus_aparecem_validos_e_ninguem_edita():
    from utils import modelos_oficiais as MO

    async def corpo(cen, c):
        _, h = await kitsune(cen)
        lista = (await (await c.get("/painel/api/pagina/modelos", headers=h)).json())["modelos"]
        assert len(lista) == 10 and all(m["autor"] == "VULPUS" and not m["meu"] for m in lista)
        assert {m["dados"]["v2"]["layout"] for m in lista} == {"classico", "moderno", "elegante", "portfolio", "minimalista"}
        again = (await (await c.get("/painel/api/pagina/modelos", headers=h)).json())["modelos"]
        assert len(again) == 10  # não duplica
        mid = lista[0]["id"]
        assert (await c.put(f"/painel/api/pagina/modelos/{mid}", json={"nome": "roubo"}, headers=h)).status == 403
        assert (await c.delete(f"/painel/api/pagina/modelos/{mid}", headers=h)).status == 403
        await salvar(c, h, "ze-raposa", {"links": [{"url": "https://github.com/ze", "titulo": "Meu"}]}, {"titulo": "Meu título"}, publicar=False)
        r = await (await c.post(f"/painel/api/pagina/modelos/{mid}/aplicar", json={"tipo": "kitsune", "partes": ["layout", "cores", "fundo", "efeitos", "tema", "fonte"]}, headers=h)).json()
        assert r["pagina"]["titulo"] == "Meu título" and r["pagina"]["v2"]["links"][0]["titulo"] == "Meu"
        assert r["pagina"]["v2"]["visual"]["cores"]["destaque"] == lista[0]["dados"]["v2"]["visual"]["cores"]["destaque"]

    rodar(corpo)
    for _, _, _, v1, v2 in MO.OFICIAIS:  # nenhum modelo pronto perde configuração ao passar pelo validador
        assert V_ok(v2)


def V_ok(parcial):
    from utils import pagina_v2 as V

    v, erros = V.validar(parcial, {}, frozenset())
    return not erros and v["layout"] == parcial["layout"]
