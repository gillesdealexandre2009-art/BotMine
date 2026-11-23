"""API do Portal do parceiro e das páginas personalizadas (aiohttp de verdade, banco real, Discord falso)."""
import asyncio
import io
import os
import tempfile
from types import SimpleNamespace

import pytest
from aiohttp import FormData, web
from aiohttp.test_utils import TestClient, TestServer
from PIL import Image

import site_api
from database import Banco
from parcerias_fakes import ADMIN_PARC, CASA, DONO, PARC1, ZE, FakeBot, FakeGuild, FakeMembro, Cenario, convite
from cogs.parcerias import Parcerias
from utils import servidores


def rodar(corpo):
    async def c():
        servidores.descarregar()
        with tempfile.TemporaryDirectory() as d:
            b = Banco(os.path.join(d, "t.db"))
            await b.conectar()
            bot = FakeBot(b)
            cen = Cenario()
            cen.banco, cen.bot = b, bot
            cen.casa = FakeGuild(CASA, "VULPUS", 900, 900, dono=DONO)
            cen.equipe, cen.mural = cen.casa.add_canal(11), cen.casa.add_canal(13)
            cen.divulg = cen.casa.add_canal(12)
            cen.p1 = FakeGuild(PARC1, "Toca do Lobo", 300, 200, dono=ADMIN_PARC)
            cen.canal_p1 = cen.p1.add_canal(21)
            bot._guilds.update({CASA: cen.casa, PARC1: cen.p1})
            for chave, canal in (("canal_parcerias_equipe", cen.equipe), ("canal_parcerias_divulgacao", cen.divulg), ("canal_parcerias", cen.mural)):
                await b.set_config(CASA, chave, str(canal.id))
            await b.semear_casa([(CASA, "VULPUS")])
            servidores.carregar(await b.servidores_tipos())
            cen.cog = Parcerias(bot)
            bot.cogs["Parcerias"] = cen.cog
            bot.application_id = 777
            app = web.Application()
            cen.painel = site_api.registrar(app, bot)
            cliente = TestClient(TestServer(app))
            await cliente.start_server()
            try:
                await corpo(cen, cliente)
            finally:
                await cliente.close()
                servidores.descarregar()
                await b.fechar()

    asyncio.run(c())


async def sessao(cen, uid=ADMIN_PARC, visitante=False, guilds=((PARC1, "Toca do Lobo", "", True),)):
    token = f"tok{uid}{'v' if visitante else 'm'}"
    await cen.banco.sessao_criar(token, CASA, uid, f"user{uid}", "", "visitante" if visitante else "-", 3600)
    await cen.banco.ug_salvar(uid, list(guilds))
    return {"Authorization": f"Bearer {token}"}


def png(tam=(400, 300)):
    b = io.BytesIO()
    Image.new("RGB", tam, (200, 90, 20)).save(b, format="PNG")
    return b.getvalue()


def corpo_completo(**extra):
    return {"nome": "Toca do Lobo", "convite": "https://discord.gg/abc", "modalidade_pedida": "normal", "descricao": "Construtores e exploradores.",
            "texto": "Somos uma comunidade acolhedora.\n\nVenha conhecer!", "sem_vetos": True, **extra}


def test_sem_sessao_barra_tudo():
    async def corpo(cen, c):
        for metodo, rota in (("get", "/painel/api/parceiros/portal"), ("get", f"/painel/api/parceiros/rascunho?guild_id={PARC1}"), ("post", "/painel/api/parceiros/enviar"),
                             ("get", "/painel/api/pagina/minha?tipo=kitsune"), ("put", "/painel/api/pagina/minha")):
            r = await getattr(c, metodo)(rota)
            assert r.status == 401, rota

    rodar(corpo)


def test_portal_lista_so_servidores_que_gerencia_e_visitante_nao_passa_de_la():
    async def corpo(cen, c):
        h = await sessao(cen, guilds=((PARC1, "Toca do Lobo", "", True), (999, "Outro", "", False), (CASA, "VULPUS", "", True)))
        dados = await (await c.get("/painel/api/parceiros/portal", headers=h)).json()
        assert [s["guild_id"] for s in dados["servidores"]] == [str(PARC1)]  # sem o que não gerencia e sem a própria VULPUS
        assert dados["servidores"][0]["kiza_presente"] is True and dados["servidores"][0]["parceria"] is None
        assert dados["requisitos"]["teto_mega"] == 20 and "oauth2/authorize" in dados["convite_kiza"]
        hv = await sessao(cen, uid=77, visitante=True, guilds=((PARC1, "Toca do Lobo", "", True),))
        assert (await c.get("/painel/api/eu", headers=hv)).status == 401  # visitante só enxerga o portal e as páginas
        assert (await c.get("/painel/api/parceiros/portal", headers=hv)).status == 200

    rodar(corpo)


def test_rascunho_valida_salva_e_barra_quem_nao_gerencia():
    async def corpo(cen, c):
        h = await sessao(cen)
        r = await c.put(f"/painel/api/parceiros/rascunho?guild_id={PARC1}", json={"nome": "Toca", "convite": "discord.gg/abc", "cor": "azul"}, headers=h)
        d = await r.json()
        assert r.status == 400 and "cor" in d["erros"] and d["nome"] == "Toca" and d["convite"] == "https://discord.gg/abc"  # o que estava certo foi salvo
        r = await c.put(f"/painel/api/parceiros/rascunho?guild_id={PARC1}", json=corpo_completo(etapa=3), headers=h)
        d = await r.json()
        assert r.status == 200 and d["pronto_para_enviar"] is True and d["etapa"] == 3
        lido = await (await c.get(f"/painel/api/parceiros/rascunho?guild_id={PARC1}", headers=h)).json()
        assert lido["nome"] == "Toca do Lobo" and lido["texto"].startswith("Somos")
        outro = await sessao(cen, uid=ZE, guilds=())
        assert (await c.get(f"/painel/api/parceiros/rascunho?guild_id={PARC1}", headers=outro)).status == 403
        assert (await c.put(f"/painel/api/parceiros/rascunho?guild_id={CASA}", json={}, headers=await sessao(cen, uid=5, guilds=((CASA, "VULPUS", "", True),)))).status == 400

    rodar(corpo)


def test_upload_de_imagem_valida_invalida_e_grande():
    async def corpo(cen, c):
        h = await sessao(cen)

        def form(dados, nome="a.png"):
            f = FormData()
            f.add_field("arquivo", dados, filename=nome, content_type="image/png")
            return f

        r = await c.post(f"/painel/api/parceiros/imagem?guild_id={PARC1}&tipo=banner", data=form(png((2400, 800))), headers=h)
        d = await r.json()
        assert r.status == 200 and d["largura"] == 1600
        img = await c.get(d["url"])
        assert img.status == 200 and img.headers["Content-Type"] == "image/webp" and img.headers["X-Content-Type-Options"] == "nosniff"
        for ruim in (b"isso nao e imagem", b"<svg/>"):
            assert (await c.post(f"/painel/api/parceiros/imagem?guild_id={PARC1}&tipo=logo", data=form(ruim), headers=h)).status == 400
        r = await c.post(f"/painel/api/parceiros/imagem?guild_id={PARC1}&tipo=logo", data=form(b"x" * (4 * 1024 * 1024)), headers=h)
        assert r.status == 413
        assert (await c.post(f"/painel/api/parceiros/imagem?guild_id={PARC1}&tipo=capa", data=form(png()), headers=h)).status == 400
        outro = await sessao(cen, uid=ZE, guilds=())
        assert (await c.post(f"/painel/api/parceiros/imagem?guild_id={PARC1}&tipo=logo", data=form(png()), headers=outro)).status == 403
        # imagem de outra pessoa/servidor não entra no rascunho
        r = await c.put(f"/painel/api/parceiros/rascunho?guild_id={PARC1}", json={"banner_id": "0" * 24}, headers=h)
        assert r.status == 400 and "banner_id" in (await r.json())["erros"]

    rodar(corpo)


def test_fluxo_completo_enviar_aprovar_postar_renovar():
    async def corpo(cen, c):
        h = await sessao(cen)
        cen.bot.convites_validos["abc"] = convite(PARC1)
        up = FormData()
        up.add_field("arquivo", png(), filename="b.png", content_type="image/png")
        banner = (await (await c.post(f"/painel/api/parceiros/imagem?guild_id={PARC1}&tipo=banner", data=up, headers=h)).json())["imagem_id"]
        # incompleto
        await c.put(f"/painel/api/parceiros/rascunho?guild_id={PARC1}", json={"nome": "Toca do Lobo"}, headers=h)
        r = await c.post("/painel/api/parceiros/enviar", json={"guild_id": str(PARC1)}, headers=h)
        assert r.status == 400 and (await r.json())["erro"] == "incompleto"
        await c.put(f"/painel/api/parceiros/rascunho?guild_id={PARC1}", json=corpo_completo(banner_id=banner, cor="#112233"), headers=h)
        chk = await (await c.get(f"/painel/api/parceiros/checagem?guild_id={PARC1}", headers=h)).json()
        assert chk["kiza_presente"] is True and chk["convite_valido"] is True and any(i["id"] == "membros" and i["ok"] for i in chk["itens"])
        prev = await (await c.get(f"/painel/api/parceiros/previa?guild_id={PARC1}", headers=h)).json()
        assert prev["embed"]["titulo"] == "Toca do Lobo" and prev["embed"]["cor"] == "#112233" and prev["embed"]["banner"].endswith(banner)
        r = await c.post("/painel/api/parceiros/enviar", json={"guild_id": str(PARC1)}, headers=h)
        assert r.status == 200, await r.text()
        pid = (await r.json())["id"]
        assert any(m.get("view") is not None for m in cen.equipe.enviados)  # chegou à equipe com os botões
        assert (await c.post("/painel/api/parceiros/enviar", json={"guild_id": str(PARC1)}, headers=h)).status == 409
        st = await (await c.get(f"/painel/api/parceiros/status?guild_id={PARC1}", headers=h)).json()
        assert st["status"] == "em_analise" and st["historico"][0]["texto"].startswith("Pedido enviado")
        # a equipe aprova (comum: 300 membros e 200 dias passam nos requisitos da Normal)
        ok, texto = await cen.cog.aprovar(pid, DONO)
        assert ok, texto
        p = await cen.banco.parceria_obter(pid)
        assert p["status"] == "ativa" and p["post_msg_id"] and p["cartao_pendente"] == "{}"
        post = cen.mural.msgs[p["post_msg_id"]]
        assert post.kw["content"] == "https://discord.gg/abc"  # convite SOLTO: o Discord desenha o cartão do servidor
        assert post.kw["embed"].description.startswith("Somos uma comunidade") and post.kw["embed"].color.value == 0x112233
        assert any(f.filename == "banner.webp" for f in post.kw["files"])
        st = await (await c.get(f"/painel/api/parceiros/status?guild_id={PARC1}", headers=h)).json()
        assert st["status"] == "ativa" and any("aprovou" in h["texto"] for h in st["historico"][:3])  # a DM de "parceria ativa" (ou o aviso dela) entra no histórico
        # renovar: cedo demais (acabou de postar) -> 429; depois de 8 dias -> reposta e apaga o antigo
        r = await c.post("/painel/api/parceiros/renovar", json={"guild_id": str(PARC1)}, headers=h)
        assert r.status == 429 and "liberado_em" in await r.json()
        antigo = p["post_msg_id"]
        await cen.banco.parceria_atualizar(pid, postado_em=1, renovado_em=1)
        r = await c.post("/painel/api/parceiros/renovar", json={"guild_id": str(PARC1)}, headers=h)
        assert r.status == 200, await r.text()
        novo = await cen.banco.parceria_obter(pid)
        assert novo["post_msg_id"] != antigo and antigo not in cen.mural.msgs and novo["post_msg_id"] in cen.mural.msgs
        # pausar tira o post; reativar volta; sair encerra
        assert (await c.post("/painel/api/parceiros/pausar", json={"guild_id": str(PARC1)}, headers=h)).status == 200
        assert (await cen.banco.parceria_obter(pid))["post_msg_id"] == 0 and not cen.mural.msgs
        assert (await c.post("/painel/api/parceiros/reativar", json={"guild_id": str(PARC1)}, headers=h)).status == 200
        assert len(cen.mural.msgs) == 1
        est = await (await c.get(f"/painel/api/parceiros/estatisticas?guild_id={PARC1}", headers=h)).json()
        assert set(est) == {"entradas_mes", "divulgacoes", "proxima", "destinos", "ultimo_erro", "cartao_nos_dois", "modalidade", "canal_kiza_id", "contrato"} and est["destinos"] == [] and est["cartao_nos_dois"] is False
        assert (await c.post("/painel/api/parceiros/sair", json={"guild_id": str(PARC1)}, headers=h)).status == 200
        assert (await cen.banco.parceria_obter(pid))["status"] == "encerrada" and not cen.mural.msgs

    rodar(corpo)


def test_edicao_pelo_portal_fica_pendente_ate_a_equipe_aprovar():
    async def corpo(cen, c):
        h = await sessao(cen)
        cen.bot.convites_validos["abc"] = convite(PARC1)
        await c.put(f"/painel/api/parceiros/rascunho?guild_id={PARC1}", json=corpo_completo(), headers=h)
        pid = (await (await c.post("/painel/api/parceiros/enviar", json={"guild_id": str(PARC1)}, headers=h)).json())["id"]
        assert (await cen.cog.aprovar(pid, DONO))[0]
        r = await c.put("/painel/api/parceiros/editar", json={"guild_id": str(PARC1), "texto": "Texto novo e melhor!", "nome": "hack"}, headers=h)
        assert r.status == 200 and (await r.json())["pendente"] is True
        p = await cen.banco.parceria_obter(pid)
        assert p["nome"] == "Toca do Lobo" and "Texto novo" in p["cartao_pendente"] and "Somos uma comunidade" in p["cartao"]
        assert cen.mural.msgs[p["post_msg_id"]].kw["embed"].description.startswith("Somos uma comunidade")  # no ar continua o antigo
        st = await (await c.get(f"/painel/api/parceiros/status?guild_id={PARC1}", headers=h)).json()
        assert "texto" in st["pendencias"]
        ok, _ = await cen.cog.decidir_edicao(pid, True, DONO)
        assert ok
        p = await cen.banco.parceria_obter(pid)
        assert p["cartao_pendente"] == "{}" and "Texto novo" in p["cartao"]
        assert any(e.get("embeds") and "Texto novo" in (e["embeds"][0].description or "") for e in cen.mural.enviados if e.get("edicao"))

    rodar(corpo)


def test_edicao_de_texto_invalido_e_imagem_alheia_sao_barradas():
    async def corpo(cen, c):
        h = await sessao(cen)
        cen.bot.convites_validos["abc"] = convite(PARC1)
        await c.put(f"/painel/api/parceiros/rascunho?guild_id={PARC1}", json=corpo_completo(), headers=h)
        pid = (await (await c.post("/painel/api/parceiros/enviar", json={"guild_id": str(PARC1)}, headers=h)).json())["id"]
        await cen.cog.aprovar(pid, DONO)
        r = await c.put("/painel/api/parceiros/editar", json={"guild_id": str(PARC1), "texto": "a" * 5000}, headers=h)
        assert r.status == 400
        r = await c.put("/painel/api/parceiros/editar", json={"guild_id": str(PARC1), "banner_id": "f" * 24}, headers=h)
        assert r.status == 400
        outro = await sessao(cen, uid=ZE, guilds=())
        assert (await c.put("/painel/api/parceiros/editar", json={"guild_id": str(PARC1), "texto": "oi"}, headers=outro)).status == 403

    rodar(corpo)


def test_mega_sem_a_kiza_no_servidor_nao_envia():
    async def corpo(cen, c):
        h = await sessao(cen, guilds=((4242, "Sem Kiza", "", True),))
        cen.bot.convites_validos["abc"] = convite(4242)
        cen.bot.convites_validos["abc"].approximate_member_count = 300  # sem a Kiza, a contagem vem do convite
        await c.put(f"/painel/api/parceiros/rascunho?guild_id=4242", json=corpo_completo(modalidade_pedida="mega", equipe_ativa=True, canal_id="12345"), headers=h)
        r = await c.post("/painel/api/parceiros/enviar", json={"guild_id": "4242"}, headers=h)
        assert r.status == 400 and (await r.json())["erro"] == "kiza_ausente"
        # Parceria normal sem a Kiza: pode enviar e a equipe aprova sem ela
        await c.put("/painel/api/parceiros/rascunho?guild_id=4242", json={"modalidade_pedida": "normal"}, headers=h)
        r = await c.post("/painel/api/parceiros/enviar", json={"guild_id": "4242"}, headers=h)
        assert r.status == 200, await r.text()
        pid = (await r.json())["id"]
        ok, texto = await cen.cog.aprovar(pid, DONO)
        assert ok, texto
        assert (await cen.banco.parceria_obter(pid))["status"] == "ativa"

    rodar(corpo)


# ------------------------------------------------------------------------------------------------------ páginas
def pagina_exemplo(**extra):
    return {"slug": "toca-do-lobo", "tipo": "parceiro", "guild_id": str(PARC1), "pagina": {"tema": "floresta", "fonte": "fredoka", "titulo": "Toca do Lobo", "bio": "Bem-vindo!",
            "blocos": [{"tipo": "texto", "titulo": "Sobre", "texto": "Olá"}, {"tipo": "links", "itens": [{"rotulo": "Discord", "url": "https://discord.gg/abc", "icone": "discord"}]}, {"tipo": "cartao_discord"}], **extra}}


async def parceria_ativa(cen, c, h):
    cen.bot.convites_validos["abc"] = convite(PARC1)
    await c.put(f"/painel/api/parceiros/rascunho?guild_id={PARC1}", json=corpo_completo(), headers=h)
    pid = (await (await c.post("/painel/api/parceiros/enviar", json={"guild_id": str(PARC1)}, headers=h)).json())["id"]
    assert (await cen.cog.aprovar(pid, DONO))[0]
    return pid


def test_pagina_de_parceiro_precisa_de_parceria_e_passa_por_aprovacao():
    async def corpo(cen, c):
        h = await sessao(cen)
        r = await c.put("/painel/api/pagina/minha", json=pagina_exemplo(), headers=h)
        assert r.status == 403  # ainda sem parceria ativa
        await parceria_ativa(cen, c, h)
        r = await c.put("/painel/api/pagina/minha", json=pagina_exemplo(), headers=h)
        assert r.status == 200, await r.text()
        assert (await r.json())["status"] == "rascunho"
        assert (await c.get("/site/pagina/toca-do-lobo")).status == 404  # rascunho não é público
        r = await c.post("/painel/api/pagina/publicar", json={"tipo": "parceiro", "guild_id": str(PARC1)}, headers=h)
        assert r.status == 200 and (await r.json())["status"] == "pendente"
        assert (await c.get("/site/pagina/toca-do-lobo")).status == 404  # pendente também não
        await cen.painel.paginas.aplicar_rascunho("toca-do-lobo")
        await cen.banco.pagina_mudar_status("toca-do-lobo", ("pendente",), "publicada", publicar=True)
        pub = await (await c.get("/site/pagina/toca-do-lobo")).json()
        assert pub["tema"] == "floresta" and pub["titulo"] == "Toca do Lobo"
        cartao = next(b for b in pub["blocos"] if b["tipo"] == "cartao_discord")
        assert cartao["nome"] == "Toca do Lobo" and cartao["convite"] == "https://discord.gg/abc" and "responsavel_id" not in str(pub)
        lista = await (await c.get("/site/parceiros")).json()
        assert lista["parceiros"] == []  # Normal não aparece na lista de Mega; a página existe mesmo assim

    rodar(corpo)


def test_pagina_rejeita_link_perigoso_slug_ruim_e_bloco_errado():
    async def corpo(cen, c):
        h = await sessao(cen)
        await parceria_ativa(cen, c, h)
        ruim = pagina_exemplo(blocos=[{"tipo": "links", "itens": [{"rotulo": "x", "url": "javascript:alert(1)"}, {"rotulo": "y", "url": "https://bit.ly/abc"}]}, {"tipo": "cartao_minecraft"}])
        r = await c.put("/painel/api/pagina/minha", json=ruim, headers=h)
        d = await r.json()
        assert r.status == 400 and "blocos.0.itens.0" in d["erros"] and "blocos.0.itens.1" in d["erros"] and "blocos.1" in d["erros"]
        for slug in ("admin", "ab", "com espaço", "../x"):
            r = await c.put("/painel/api/pagina/minha", json={**pagina_exemplo(), "slug": slug}, headers=h)
            assert r.status == 400 and "slug" in (await r.json())["erros"]
        # endereço em uso por outra pessoa
        await c.put("/painel/api/pagina/minha", json=pagina_exemplo(), headers=h)
        livre = await (await c.get(f"/painel/api/pagina/slug?valor=toca-do-lobo&tipo=parceiro&guild_id={PARC1}", headers=h)).json()
        assert livre["livre"] is True  # é dela mesma
        outra = await sessao(cen, uid=ZE, guilds=((PARC1, "Toca do Lobo", "", True),))
        livre = await (await c.get(f"/painel/api/pagina/slug?valor=toca-do-lobo&tipo=parceiro&guild_id={PARC1}", headers=outra)).json()
        assert livre["livre"] is False and livre["sugestao"] == "toca-do-lobo-2"

    rodar(corpo)


def test_pagina_kitsune_exige_cargo_e_publica_na_hora_com_cartao_minecraft_publico():
    async def corpo(cen, c):
        await cen.banco.set_config(CASA, "cargo_kitsune", "555")
        membro = FakeMembro(ZE, cen.casa)
        cen.casa.membros = {ZE: membro}
        h = await sessao(cen, uid=ZE, guilds=())
        corpo_k = {"slug": "ze-raposa", "tipo": "kitsune", "pagina": {"tema": "brasa", "titulo": "Zé", "bio": "oi", "blocos": [{"tipo": "cartao_minecraft"}, {"tipo": "links", "itens": [{"rotulo": "Canal", "url": "https://youtube.com/@ze", "icone": "youtube"}]}]}}
        r = await c.put("/painel/api/pagina/minha", json=corpo_k, headers=h)
        assert r.status == 403 and "Kitsune" in (await r.json())["mensagem"]
        membro.roles = [SimpleNamespace(id=555)]
        assert (await c.put("/painel/api/pagina/minha", json=corpo_k, headers=h)).status == 200
        r = await c.post("/painel/api/pagina/publicar", json={"tipo": "kitsune"}, headers=h)
        assert r.status == 200 and (await r.json())["status"] == "publicada"
        pub = await (await c.get("/site/pagina/ze-raposa")).json()
        assert pub["tipo"] == "kitsune" and pub["tema"] == "brasa"
        assert all(b["tipo"] != "cartao_minecraft" for b in pub["blocos"])  # sem Minecraft ligado, o cartão some em vez de aparecer vazio
        # mudar o rascunho não muda o que está no ar até publicar de novo
        novo = {**corpo_k, "pagina": {**corpo_k["pagina"], "titulo": "Zé 2"}}
        await c.put("/painel/api/pagina/minha", json=novo, headers=h)
        assert (await (await c.get("/site/pagina/ze-raposa")).json())["titulo"] == "Zé"
        await c.post("/painel/api/pagina/publicar", json={"tipo": "kitsune"}, headers=h)
        assert (await (await c.get("/site/pagina/ze-raposa")).json())["titulo"] == "Zé 2"
        # a equipe derruba: some do ar e a pessoa não consegue republicar
        await cen.banco.pagina_mudar_status("ze-raposa", ("publicada",), "derrubada", "teste")
        assert (await c.get("/site/pagina/ze-raposa")).status == 404
        assert (await c.post("/painel/api/pagina/publicar", json={"tipo": "kitsune"}, headers=h)).status == 403

    rodar(corpo)


def test_denuncia_og_escapa_html_e_limites():
    async def corpo(cen, c):
        await cen.banco.set_config(CASA, "cargo_kitsune", "555")
        membro = FakeMembro(ZE, cen.casa)
        membro.roles = [SimpleNamespace(id=555)]
        cen.casa.membros = {ZE: membro}
        h = await sessao(cen, uid=ZE, guilds=())
        corpo_k = {"slug": "xss-teste", "tipo": "kitsune", "pagina": {"titulo": "<script>alert(1)</script>", "bio": "\"><img src=x onerror=alert(1)>", "blocos": []}}
        assert (await c.put("/painel/api/pagina/minha", json=corpo_k, headers=h)).status == 200
        await c.post("/painel/api/pagina/publicar", json={"tipo": "kitsune"}, headers=h)
        og = await c.get("/p/xss-teste")
        texto = await og.text()
        assert og.status == 200 and "<script>alert" not in texto and "<img" not in texto and texto.count("<script") == 1  # só o JSON-LD do servidor, com "<" escapado and "&lt;script&gt;" in texto  # nada vira tag, só texto escapado
        assert (await c.get("/p/nao-existe")).status == 404
        r = await c.post("/site/pagina/xss-teste/denunciar", json={"motivo": "ok"})
        assert r.status == 400  # motivo curto demais
        r = await c.post("/site/pagina/xss-teste/denunciar", json={"motivo": "conteúdo ofensivo"})
        assert r.status == 200
        assert len(await cen.banco.denuncias_abertas("xss-teste")) == 1
        await c.post("/site/pagina/xss-teste/denunciar", json={"motivo": "de novo o mesmo ip"})
        assert len(await cen.banco.denuncias_abertas("xss-teste")) == 1  # o mesmo IP não empilha
        assert (await c.post("/site/pagina/nao-existe/denunciar", json={"motivo": "teste teste"})).status == 404
        gal = await (await c.get("/painel/api/pagina/galeria", headers=h)).json()
        assert {t["id"] for t in gal["temas"]} == {"madeira", "pergaminho", "noite", "floresta", "brasa", "neve"} and gal["limites"]["blocos"] == 12

    rodar(corpo)


def test_comandos_da_equipe_para_paginas():
    from cogs.paginas import PaginasEquipe
    from parcerias_fakes import FakeInteracao

    async def corpo(cen, c):
        cen.bot.get_cog = lambda nome, _o=cen.bot.get_cog: _o(nome)
        cog = PaginasEquipe(cen.bot)
        cog._api = lambda: cen.painel.paginas  # a ponte (que guarda o painel) não existe neste cenário
        await cen.banco.pagina_salvar("loja-do-ze", "parceiro", ZE, PARC1, {"rascunho": {"titulo": "Loja", "bio": "oi", "blocos": []}, "publicado": None})
        await cen.banco.pagina_mudar_status("loja-do-ze", ("rascunho",), "pendente")
        it = FakeInteracao(cen.bot, cen.casa, FakeMembro(DONO, cen.casa))
        await cog.pendentes.callback(cog, it)
        assert "loja-do-ze" in it.textos
        await cog.aprovar.callback(cog, it, "loja-do-ze")
        assert (await cen.banco.pagina_publica("loja-do-ze"))["status"] == "publicada"
        await cen.banco.denuncia_add("loja-do-ze", "ofensiva", "h1")
        it2 = FakeInteracao(cen.bot, cen.casa, FakeMembro(DONO, cen.casa))
        await cog.denuncias.callback(cog, it2, None)
        assert "loja-do-ze" in it2.textos and "1 denúncia" in it2.textos
        await cog.derrubar.callback(cog, it2, "loja-do-ze", "quebrou a regra")
        assert await cen.banco.pagina_publica("loja-do-ze") is None and await cen.banco.denuncias_abertas("loja-do-ze") == []
        await cog.restaurar.callback(cog, it2, "loja-do-ze")
        assert (await cen.banco.pagina_publica("loja-do-ze")) is not None

    rodar(corpo)


def test_minhapagina_comando_e_equipe_tambem_pode_ter_pagina():
    from cogs.paginas import PaginasEquipe
    from parcerias_fakes import FakeInteracao

    async def corpo(cen, c):
        await cen.banco.set_config(CASA, "cargo_kitsune", "555")
        cog = PaginasEquipe(cen.bot)
        sem = FakeMembro(ZE, cen.casa)
        it = FakeInteracao(cen.bot, cen.casa, sem)
        await cog.minhapagina.callback(cog, it)
        assert "benefício do programa" in it.textos and "/parceiros/portal/" in it.textos  # sem Kitsune: explica e indica o portal
        kit = FakeMembro(ZE + 1, cen.casa)
        kit.roles = [SimpleNamespace(id=555)]
        it2 = FakeInteracao(cen.bot, cen.casa, kit)
        await cog.minhapagina.callback(cog, it2)
        assert "/pagina/editar/?tipo=kitsune" in it2.textos and "no ar" not in it2.textos
        await cen.banco.pagina_salvar("kit-ze", "kitsune", ZE + 1, 0, {"rascunho": {"titulo": "x", "blocos": []}, "publicado": None})
        await cen.banco.pagina_mudar_status("kit-ze", ("rascunho",), "publicada", publicar=True)
        it3 = FakeInteracao(cen.bot, cen.casa, kit)
        await cog.minhapagina.callback(cog, it3)
        assert "/p/?u=kit-ze" in it3.textos

    rodar(corpo)


def test_ponte_deixa_passar_so_as_rotas_publicas_do_site_sem_token():
    """Regressão: as rotas públicas novas davam 401 em produção porque o middleware da ponte pede o token do Minecraft em tudo que não é listado."""
    import asyncio as _a
    import tempfile as _t

    from cogs_minecraft.ponte import Ponte, rota_publica_do_site

    for metodo, caminho, esperado in (
        ("GET", "/site/parceiros", True), ("GET", "/site/pagina/ana", True), ("POST", "/site/pagina/ana/denunciar", True), ("GET", "/p/ana", True),
        ("OPTIONS", "/site/pagina/ana/denunciar", True), ("POST", "/site/pagina/ana", False), ("POST", "/site/parceiros", False), ("GET", "/mc/chat", False),
        ("POST", "/mc/sync", False), ("GET", "/site/outra", False), ("DELETE", "/site/pagina/ana", False),
    ):
        assert rota_publica_do_site(metodo, caminho) is esperado, (metodo, caminho)

    async def corpo():
        with _t.TemporaryDirectory() as d:
            b = Banco(os.path.join(d, "t.db"))
            await b.conectar()
            bot = FakeBot(b)
            bot.cogs["Parcerias"] = None
            cliente = TestClient(TestServer(Ponte(bot).criar_app()))  # type: ignore[arg-type]
            await cliente.start_server()
            try:
                assert (await cliente.get("/site/parceiros")).status == 200  # sem Authorization: antes dava 401
                assert (await cliente.get("/site/pagina/nao-existe")).status == 404
                assert (await cliente.get("/p/nao-existe")).status == 404
                assert (await cliente.post("/site/pagina/nao-existe/denunciar", json={"motivo": "teste teste"})).status == 404
                assert (await cliente.get("/mc/chat")).status == 401  # o resto continua exigindo o token
            finally:
                await cliente.close()
                await b.fechar()

    _a.run(corpo())
