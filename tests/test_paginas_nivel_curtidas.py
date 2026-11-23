"""Páginas pessoais por nível (nível 20 sem ser Kitsune: libera, com limites e aprovação da equipe), curtidas com contagem pública e o "tocar sozinho" padrão."""
from types import SimpleNamespace

from parcerias_fakes import CASA, FakeMembro
from site_api import Limitador
from test_paginas_v2_api import kitsune, salvar
from test_portal_api import rodar, sessao
from utils import pagina_v2 as V
from utils.helpers import xp_para_subir

NV, NV2, FA, FB = 7001, 7002, 7003, 7004
YT = "https://youtu.be/dQw4w9WgXcQ"


def xp_do_nivel(nivel: int) -> int:
    return sum(xp_para_subir(n) for n in range(nivel))


async def membro(cen, uid, nivel):
    """Pessoa comum da VULPUS (sem cargo) com o XP exato de um nível."""
    m = FakeMembro(uid, cen.casa)
    m.roles = []
    cen.casa.membros = {**getattr(cen.casa, "membros", {}), uid: m}
    await cen.banco.adicionar_xp(CASA, uid, xp_do_nivel(nivel))
    return await sessao(cen, uid=uid, guilds=())


def faixas(n):
    return {"musica": {"faixas": [{"titulo": f"f{i}", "externo": YT} for i in range(n)]}}


def test_pagina_por_nivel_libera_no_20_com_limites_e_aprovacao():
    async def corpo(cen, c):
        h = await membro(cen, NV, 19)
        r = await c.get("/painel/api/pagina/minha?tipo=kitsune", headers=h)
        d = await r.json()
        assert d["pode_editar"] is False and "nível 20" in d["motivo_bloqueio"] and "nível 19" in d["motivo_bloqueio"]
        corpo_put = {"slug": "nv-toca", "tipo": "kitsune", "pagina": {"tema": "brasa", "titulo": "Nv", "bio": "oi", "blocos": []}}
        assert (await c.put("/painel/api/pagina/minha", json=corpo_put, headers=h)).status == 403
        await cen.banco.adicionar_xp(CASA, NV, xp_do_nivel(20) - xp_do_nivel(19))  # chegou ao nível 20
        d = await (await c.get("/painel/api/pagina/minha?tipo=kitsune", headers=h)).json()
        assert d["pode_editar"] is True and d["plano"] == "membro" and d["limites_plano"] == {"faixas": 3, "widgets": 6, "video": False}
        # limites do plano: 4 faixas não passam, 3 passam
        r = await c.put("/painel/api/pagina/minha", json={**corpo_put, "pagina": {**corpo_put["pagina"], "v2": faixas(4)}}, headers=h)
        assert r.status == 400 and "v2.musica" in (await r.json())["erros"]
        r = await c.put("/painel/api/pagina/minha", json={**corpo_put, "pagina": {**corpo_put["pagina"], "v2": faixas(3)}}, headers=h)
        assert r.status == 200 and (await r.json())["plano"] == "membro"
        # publicar: vai para a fila da equipe e só aparece depois de aprovada (Kitsune publica na hora)
        r = await c.post("/painel/api/pagina/publicar", json={"tipo": "kitsune"}, headers=h)
        assert r.status == 200 and (await r.json())["status"] == "pendente"
        assert (await c.get("/site/pagina/nv-toca")).status == 404
        # a equipe aprova (o comando /pagina aprovar faz estes dois passos): aí a página vai ao ar
        await cen.banco.pagina_mudar_status("nv-toca", ("pendente",), "publicada", publicar=True)
        assert (await c.get("/site/pagina/nv-toca")).status == 200
        _, hk = await kitsune(cen)
        await salvar(c, hk, "ze-raposa", {}, publicar=True)
        assert (await (await c.get("/painel/api/pagina/minha?tipo=kitsune", headers=hk)).json())["status"] == "publicada", "Kitsune publica na hora"
        assert (await (await c.get("/painel/api/pagina/minha?tipo=kitsune", headers=hk)).json())["limites_plano"] is None, "Kitsune não tem os limites"

    rodar(corpo)


def test_ajustes_do_nivel_e_da_aprovacao_valem():
    async def corpo(cen, c):
        h = await membro(cen, NV2, 10)
        d = await (await c.get("/painel/api/pagina/minha?tipo=kitsune", headers=h)).json()
        assert d["pode_editar"] is False
        await cen.banco.definir_ajuste(CASA, "pagina_nivel_min", 10)  # a equipe baixou o nível mínimo
        d = await (await c.get("/painel/api/pagina/minha?tipo=kitsune", headers=h)).json()
        assert d["pode_editar"] is True
        await cen.banco.definir_ajuste(CASA, "pagina_membro_aprovacao", 0)  # sem aprovação: publica na hora
        corpo_put = {"slug": "nv2-toca", "tipo": "kitsune", "pagina": {"tema": "brasa", "titulo": "Nv2", "bio": "oi", "blocos": []}}
        assert (await c.put("/painel/api/pagina/minha", json=corpo_put, headers=h)).status == 200
        r = await c.post("/painel/api/pagina/publicar", json={"tipo": "kitsune"}, headers=h)
        assert (await r.json())["status"] == "publicada"

    rodar(corpo)


def test_curtidas_contagem_publica_ordem_e_uma_por_pessoa():
    async def corpo(cen, c):
        _, h = await kitsune(cen)
        await salvar(c, h, "ze-raposa", {}, {"bio": "construo"}, publicar=True)
        await c.put("/painel/api/pagina/visibilidade", json={"tipo": "kitsune", "publico": True}, headers=h)
        _, hb = await kitsune(cen, uid=NV)
        await salvar(c, hb, "nv-toca", {}, {"bio": "outra"}, publicar=True)
        await c.put("/painel/api/pagina/visibilidade", json={"tipo": "kitsune", "publico": True}, headers=hb)
        ha, hc = await sessao(cen, uid=FA, guilds=()), await sessao(cen, uid=FB, guilds=())
        pub = lambda slug: c.get(f"/site/pagina/{slug}")  # noqa: E731
        assert (await (await pub("ze-raposa")).json())["curtidas"] == 0
        r = await c.post("/painel/api/pagina/favoritar", json={"slug": "ze-raposa"}, headers=ha)
        d = await r.json()
        assert d["curtida"] is True and d["total"] == 1
        d = await (await c.post("/painel/api/pagina/favoritar", json={"slug": "ze-raposa"}, headers=hc)).json()
        assert d["total"] == 2
        d = await (await c.post("/painel/api/pagina/favoritar", json={"slug": "ze-raposa"}, headers=hc)).json()  # alterna: tirou a curtida
        assert d["curtida"] is False and d["total"] == 1
        await c.post("/painel/api/pagina/favoritar", json={"slug": "nv-toca"}, headers=ha)
        await c.post("/painel/api/pagina/favoritar", json={"slug": "nv-toca"}, headers=hc)
        assert (await c.post("/painel/api/pagina/favoritar", json={"slug": "ze-raposa"}, headers=h)).status == 400, "não curte a própria página"
        meu = await (await c.get("/painel/api/pagina/favorito?slug=nv-toca", headers=ha)).json()
        assert meu["curtida"] is True and meu["total"] == 2
        assert (await (await pub("nv-toca")).json())["curtidas"] == 2
        ex = await (await c.get("/site/explorar?ordem=curtidas")).json()
        assert [p["slug"] for p in ex["paginas"]] == ["nv-toca", "ze-raposa"] and [p["curtidas"] for p in ex["paginas"]] == [2, 1]
        ex = await (await c.get("/site/explorar?ordem=novas")).json()
        assert all("curtidas" in p for p in ex["paginas"])

    rodar(corpo)


def test_musica_toca_sozinha_por_padrao_mas_a_pessoa_pode_desligar():
    v2, _ = V.validar({"musica": {"faixas": [{"titulo": "a", "externo": YT}]}}, {})
    assert v2["musica"]["autoplay"] is True
    v2, _ = V.validar({"musica": {"faixas": [{"titulo": "a", "externo": YT}], "autoplay": False}}, {})
    assert v2["musica"]["autoplay"] is False
    assert SimpleNamespace  # (import usado pelos outros testes do arquivo)


# ───────────────────────────── música por link (YouTube e Spotify) ─────────────────────────────
import io  # noqa: E402
import json  # noqa: E402

from PIL import Image  # noqa: E402

YT_ID, SP_ID = "dQw4w9WgXcQ", "4cOdK2wGLETKBW3PvgPWqT"


def jpeg():
    b = io.BytesIO()
    Image.new("RGB", (320, 180), (180, 60, 20)).save(b, "JPEG")
    return b.getvalue()


def rede_falsa(capa_url=f"https://i.ytimg.com/vi/{YT_ID}/hqdefault.jpg", tipo_capa="image/jpeg", fora=False):
    """Troca a rede de verdade: devolve o oEmbed do YouTube/Spotify e a capa; registra o que foi pedido (só endereços conhecidos podem ser pedidos)."""
    pedidos = []

    async def baixar(url, limite):
        pedidos.append(url)
        if fora:
            return None
        if "youtube.com/oembed" in url:
            return "application/json", json.dumps({"title": "  Never Gonna Give You Up ", "author_name": "Rick Astley - Topic", "thumbnail_url": capa_url}).encode()
        if "open.spotify.com/oembed" in url:
            return "application/json", json.dumps({"title": "Faixa do Spotify", "thumbnail_url": "https://image-cdn-ak.spotifycdn.com/image/abc"}).encode()
        if url.startswith("https://i.ytimg.com/") or "spotifycdn.com" in url:
            return tipo_capa, jpeg()
        raise AssertionError(f"endereço não permitido pedido: {url}")

    baixar.pedidos = pedidos
    return baixar


def test_musica_por_link_titulo_artista_capa_e_seguranca():
    async def corpo(cen, c):
        _, h = await kitsune(cen)
        v2 = cen.painel.paginas.v2
        fake = rede_falsa()
        v2.baixar = fake
        v2.limite_link = Limitador(1000, 60)  # este teste faz muitos pedidos; o limite tem teste próprio abaixo
        r = await c.post("/painel/api/pagina/musica/link", json={"url": f"https://youtu.be/{YT_ID}?si=abc"}, headers=h)
        d = await r.json()
        assert r.status == 200, d
        assert (d["fonte"], d["ext_id"], d["ext_tipo"], d["titulo"], d["artista"]) == ("youtube", YT_ID, "video", "Never Gonna Give You Up", "Rick Astley")
        assert d["externo"] == f"https://www.youtube.com/watch?v={YT_ID}" and d["capa"] and d["capa_url"].endswith("/site/midia/" + d["capa"])
        # a capa virou mídia DA PESSOA (imagem regravada) e é servida pelo site
        lista = (await (await c.get("/painel/api/pagina/midia", headers=h)).json())["midias"]
        assert [m["id"] for m in lista] == [d["capa"]] and lista[0]["mime"] == "image/webp"
        assert (await c.get(f"/site/midia/{d['capa']}")).status == 200
        # mesma música de novo: reaproveita a capa (nada de lixo repetido)
        d2 = await (await c.post("/painel/api/pagina/musica/link", json={"url": f"https://www.youtube.com/watch?v={YT_ID}"}, headers=h)).json()
        assert d2["capa"] == d["capa"] and len((await (await c.get("/painel/api/pagina/midia", headers=h)).json())["midias"]) == 1
        # só endereços conhecidos foram pedidos
        assert all(u.startswith(("https://www.youtube.com/oembed?", "https://i.ytimg.com/")) for u in fake.pedidos)
        # Spotify
        d3 = await (await c.post("/painel/api/pagina/musica/link", json={"url": f"https://open.spotify.com/intl-pt/track/{SP_ID}?si=x"}, headers=h)).json()
        assert (d3["fonte"], d3["ext_id"], d3["ext_tipo"], d3["titulo"], d3["artista"]) == ("spotify", SP_ID, "track", "Faixa do Spotify", "")
        # links que não são de música dos dois serviços, ou que tentam enganar, são recusados sem consultar rede nenhuma
        antes = len(fake.pedidos)
        for ruim in ("https://evil.com/watch?v=" + YT_ID, "https://youtube.com.evil.com/watch?v=" + YT_ID, "https://user:pw@youtu.be/" + YT_ID, "javascript:alert(1)", "https://youtu.be/curto", "", None, 5):
            r = await c.post("/painel/api/pagina/musica/link", json={"url": ruim}, headers=h)
            assert r.status == 400 and (await r.json())["erro"] == "link_invalido", ruim
        assert len(fake.pedidos) == antes
        # sem direito a página não usa
        sem = await sessao(cen, uid=FA, guilds=())
        assert (await c.post("/painel/api/pagina/musica/link", json={"url": f"https://youtu.be/{YT_ID}"}, headers=sem)).status == 403

    rodar(corpo)


def test_musica_por_link_falhas_da_rede_e_capa_suspeita():
    async def corpo(cen, c):
        _, h = await kitsune(cen)
        v2 = cen.painel.paginas.v2
        v2.baixar = rede_falsa(fora=True)  # vídeo privado, removido ou sem incorporação: o serviço não devolve dados
        r = await c.post("/painel/api/pagina/musica/link", json={"url": f"https://youtu.be/{YT_ID}"}, headers=h)
        assert r.status == 422 and (await r.json())["erro"] == "link_sem_dados"
        v2.baixar = rede_falsa(capa_url="https://evil.com/capa.jpg")  # capa de fora das CDN conhecidas: a faixa vem sem capa e o servidor nem tenta baixar
        fake = rede_falsa(capa_url="https://evil.com/capa.jpg")
        v2.baixar = fake
        d = await (await c.post("/painel/api/pagina/musica/link", json={"url": f"https://youtu.be/{YT_ID}"}, headers=h)).json()
        assert d["titulo"] and d["capa"] is None and not any("evil.com" in u for u in fake.pedidos)
        v2.baixar = rede_falsa(tipo_capa="text/html")  # o serviço diz que a capa não é imagem: descartada
        d = await (await c.post("/painel/api/pagina/musica/link", json={"url": f"https://youtu.be/{YT_ID}"}, headers=h)).json()
        assert d["capa"] is None

    rodar(corpo)


def test_faixa_do_youtube_e_spotify_guarda_so_o_id_recalculado_e_chega_na_pagina_publica():
    async def corpo(cen, c):
        _, h = await kitsune(cen)
        cen.painel.paginas.v2.baixar = rede_falsa()
        d = await (await c.post("/painel/api/pagina/musica/link", json={"url": f"https://youtu.be/{YT_ID}"}, headers=h)).json()
        faixa = {"titulo": d["titulo"], "artista": d["artista"], "capa": d["capa"], "externo": d["externo"], "fonte": "spotify", "ext_id": "AAAAAAAAAAAAAAAAAAAAAA", "ext_tipo": "track"}  # o que o navegador diz é ignorado
        await salvar(c, h, "ze-raposa", {"musica": {"faixas": [faixa]}})
        pub = await (await c.get("/site/pagina/ze-raposa")).json()
        f = pub["v2"]["musica"]["faixas"][0]
        assert (f["fonte"], f["ext_id"], f["ext_tipo"]) == ("youtube", YT_ID, "video"), "o id é recalculado do link"
        assert d["capa"] in pub["v2"]["midias"] and pub["v2"]["midias"][d["capa"]]["url"].endswith("/site/midia/" + d["capa"])
        # link de outro serviço continua virando só o botão "ouvir em" (sem player embutido)
        await salvar(c, h, "ze-raposa", {"musica": {"faixas": [{"titulo": "x", "externo": "https://soundcloud.com/a/b"}]}})
        f = (await (await c.get("/site/pagina/ze-raposa")).json())["v2"]["musica"]["faixas"][0]
        assert f["fonte"] == "" and f["externo"].startswith("https://soundcloud.com/")

    rodar(corpo)


def test_so_o_limite_de_dez_links_por_minuto():
    async def corpo(cen, c):
        _, h = await kitsune(cen)
        cen.painel.paginas.v2.baixar = rede_falsa()
        status = []
        for _ in range(12):
            status.append((await c.post("/painel/api/pagina/musica/link", json={"url": f"https://youtu.be/{YT_ID}"}, headers=h)).status)
        assert status[:10] == [200] * 10 and 429 in status[10:]

    rodar(corpo)
