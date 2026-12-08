"""Painéis de parceria do /setup: mural (parcerias), pedir parceria (botão) e requisitos. Textos do catálogo, sem IA; republicar edita."""
import asyncio
import os
import tempfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import discord

import config
import textos
import textos_parcerias as tp
from cogs.configuracao import PUBLICADORES, SecaoPublicar
from cogs.parcerias import ModalPedido, Parcerias, ViewAprovacao, ViewEdicao, ViewPedir
from cogs.vitrine import Vitrine
from database import Banco

G = 1


def rodar(corpo, canais=("parcerias", "pedir_parceria", "requisitos"), via_anubis=0):
    async def c():
        with tempfile.TemporaryDirectory() as d:
            b = Banco(os.path.join(d, "t.db"))
            await b.conectar()
            mensagens = {}

            def canal(cid):
                ch = MagicMock(spec=discord.TextChannel)
                ch.id, ch.mention = cid, f"<#{cid}>"
                ch.sent, ch.edicoes = [], []

                async def send(**kw):
                    m = MagicMock()
                    m.id = 9000 + len(mensagens)

                    async def edit(**k):
                        ch.edicoes.append(k)

                    m.edit = edit
                    ch.sent.append(kw)
                    mensagens[m.id] = m
                    return m

                async def fetch_message(mid):
                    if mid not in mensagens:
                        raise discord.NotFound(SimpleNamespace(status=404, reason="x"), "x")
                    return mensagens[mid]

                ch.send, ch.fetch_message = send, fetch_message
                return ch

            canais_fake = {}
            for i, chave in enumerate(canais):
                canais_fake[100 + i] = canal(100 + i)
                await b.set_config(G, f"canal_{chave}", str(100 + i))
            await b.definir_ajuste(G, "parceria_via_anubis", via_anubis)
            guild = SimpleNamespace(id=G, get_channel=lambda cid: canais_fake.get(cid), channels=list(canais_fake.values()))
            bot = SimpleNamespace(banco=b, cogs={}, get_cog=lambda n: bot.cogs.get(n), guilds=[guild], application_id=5)
            try:
                await corpo(b, bot, guild, canais_fake)
            finally:
                await b.fechar()

    asyncio.run(c())


def test_config_dos_tres_canais_e_blocos_do_setup_cabem():
    for chave in ("parcerias", "pedir_parceria", "requisitos", "parcerias_equipe", "parcerias_divulgacao"):
        assert chave in config.CANAIS_CONFIG
    assert config.CANAIS_POR_NOME["parcerias"] == "parceria" and config.CANAIS_POR_NOME["pedir_parceria"] == "pedir" and config.CANAIS_POR_NOME["requisitos"] == "requisit"
    blocos = config.blocos_de_canais()
    assert all(len(b) <= config.MAX_OPCOES_MENU == 25 for b in blocos)
    assert sum(len(b) for b in blocos) == len(config.CANAIS_CONFIG)
    for chave in ("parcerias", "pedir_parceria", "requisitos"):
        assert chave in PUBLICADORES and PUBLICADORES[chave][0] == "Vitrine"
    assert "parcerias" not in config.COGS  # parcerias saíram da Kiza (Solaris + site da ANÚBIS)


def test_tela_publicar_paineis_tem_os_botoes_novos_e_cabe_no_discord():
    async def corpo(b, bot, guild, canais):
        view = SecaoPublicar(None, 1, guild)
        rotulos = {i.label for i in view.children}
        assert {"Parcerias", "Pedir parceria", "Requisitos", "Publicar tudo"} <= rotulos
        for linha in range(5):
            assert sum(1 for i in view.children if i.row == linha) <= 5
        e = await view.construir_embed()
        assert "Parcerias" in e.description and "Pedir parceria" in e.description and "Requisitos" in e.description

    rodar(corpo)


def test_publicadores_banner_texto_extras_na_ordem_e_republicar_edita():
    async def corpo(b, bot, guild, canais):
        bot.cogs["Parcerias"] = Parcerias(bot)
        vit = Vitrine(bot)
        esperado = {
            "parcerias": ("publicar_parcerias", 100, "parcerias_modalidades"),
            "pedir_parceria": ("publicar_pedir_parceria", 101, "parcerias_passos"),
            "requisitos": ("publicar_requisitos", 102, "requisitos_tabela"),
        }
        for chave, (metodo, cid, extra) in esperado.items():
            ok, onde = await getattr(vit, metodo)(guild)
            assert ok and onde == f"<#{cid}>"
            canal = canais[cid]
            assert len(canal.sent) == 1
            envio = canal.sent[0]
            nomes = [f.filename for f in envio["files"]]
            assert nomes == [f"{chave}.webp", f"{extra}.webp"]  # banner primeiro, imagem extra por último
            emb = envio["embeds"]
            assert len(emb) == 3 and emb[0].image.url == f"attachment://{chave}.webp"
            assert emb[1].description and emb[2].image.url == f"attachment://{extra}.webp" and not emb[2].description
            await getattr(vit, metodo)(guild)  # republicar EDITA, não duplica
            assert len(canal.sent) == 1 and len(canal.edicoes) == 1
        assert isinstance(canais[101].sent[0]["view"], ViewPedir)  # o painel de pedido leva a view persistente

    rodar(corpo)


def test_sem_canal_configurado_e_sem_arquivo_de_imagem():
    async def corpo(b, bot, guild, canais):
        vit = Vitrine(bot)
        for metodo in ("publicar_parcerias", "publicar_pedir_parceria", "publicar_requisitos"):
            ok, motivo = await getattr(vit, metodo)(guild)
            assert not ok and motivo == textos.SETUP_SEM_CANAL

    rodar(corpo, canais=())

    async def corpo2(b, bot, guild, canais):
        vit = Vitrine(bot)
        with tempfile.TemporaryDirectory() as vazio, patch.object(config, "PASTA_BANNERS", Path(vazio)):
            ok, _ = await vit.publicar_requisitos(guild)
        assert ok and len(canais[102].sent[0]["embeds"]) == 1 and not canais[102].sent[0].get("files")  # publica sem erro e sem as imagens

    rodar(corpo2)


def _texto_completo(e):
    """Descrição + valor de cada campo do embed (o painel de requisitos é organizado em campos)."""
    return " ".join([e.description or ""] + [f.value for f in e.fields])


def test_requisitos_leem_os_valores_reais_do_config():
    async def corpo(b, bot, guild, canais):
        vit = Vitrine(bot)
        await vit.publicar_requisitos(guild)
        desc = _texto_completo(canais[102].sent[0]["embeds"][1])
        a = {k: v[0] for k, v in config.AJUSTES.items()}
        for k in ("normal_membros", "normal_dias", "mega_membros", "mega_dias", "mega_max"):
            assert str(a[f"parceria_{k}"]) in desc
        for passo in ("1.", "2.", "3.", "4.", "5."):
            assert passo in desc
        assert "conteúdo adulto" in desc and "golpe" in desc
        await b.definir_ajuste(G, "parceria_mega_membros", 321)  # a equipe mudou o requisito: o painel segue
        await vit.publicar_requisitos(guild)
        assert "321" in _texto_completo(canais[102].edicoes[-1]["embeds"][1])
        # o texto-fonte não tem número fixo: vem tudo de variável
        assert "{mega_membros}" in tp.CATALOGO["PAINEL_REQUISITOS_DESC"][0] and "{normal_dias}" in tp.CATALOGO["PAINEL_REQUISITOS_DESC"][0]

    rodar(corpo)


def test_painel_de_parcerias_so_explica_e_republicar_edita():
    async def corpo(b, bot, guild, canais):
        vit = Vitrine(bot)
        await vit.publicar_parcerias(guild)
        desc = canais[100].sent[0]["embeds"][1].description
        assert "Mega Parceria" in desc and "Toca do Lobo" not in desc  # a lista virou post por parceiro
        await vit.publicar_parcerias(guild)
        assert len(canais[100].sent) == 1 and canais[100].edicoes  # editou, não duplicou

    rodar(corpo)


def test_views_persistentes_registradas_no_cog():
    async def c():
        bot = SimpleNamespace(banco=None)
        views = Parcerias(bot).views_persistentes()
        assert {type(v) for v in views} == {ViewAprovacao, ViewEdicao, ViewPedir}
        ids = []
        for v in views:
            assert v.timeout is None and v.is_persistent()
            ids += [i.custom_id for i in v.children]
        assert len(ids) == len(set(ids)) and all(i.startswith("kiza:parceria:") for i in ids)
        assert {"kiza:parceria:pedir", "kiza:parceria:ticket", "kiza:parceria:aprovar", "kiza:parceria:recusar"} <= set(ids)

    asyncio.run(c())


def test_botao_de_ticket_reaproveita_o_cog_de_tickets_e_modal_tem_os_campos():
    async def c():
        chamadas = []

        async def abrir(inter, categoria):
            chamadas.append(categoria)

        tickets = SimpleNamespace(abrir_ticket=abrir)
        cliente = SimpleNamespace(get_cog=lambda n: tickets if n == "Tickets" else None)
        view = ViewPedir()
        botao = next(i for i in view.children if i.custom_id == "kiza:parceria:ticket")
        await botao.callback(SimpleNamespace(client=cliente))
        assert chamadas == ["parceria"]  # categoria Parceria que já existe em config.CATEGORIAS_TICKET
        assert any(c[0] == "parceria" for c in config.CATEGORIAS_TICKET)
        rotulos = [i.label for i in ModalPedido().children]
        # a modalidade vem do botão (Parceria ou Mega), não de um campo de texto: sobram 4 campos
        assert len(rotulos) == 4 and "Nome do servidor" in rotulos[0] and "convite" in rotulos[1].lower()
        assert not any("modalidade" in r.lower() for r in rotulos)
        assert {i.custom_id for i in view.children} >= {"kiza:parceria:pedir", "kiza:parceria:pedir_mega", "kiza:parceria:ticket"}
        assert ModalPedido("mega").modalidade == "mega" and ModalPedido("qualquer").modalidade == "normal" and "Mega" in ModalPedido("mega").title

    asyncio.run(c())


def test_via_anubis_o_canal_so_direciona_e_nao_repoe_os_requisitos():
    async def corpo(b, bot, guild, canais):
        vit = Vitrine(bot)
        ok, onde = await vit.publicar_pedir_parceria(guild)
        assert ok and onde == "<#101>"
        envio = canais[101].sent[0]
        desc = envio["embeds"][0].description
        assert "ANÚBIS" in desc and "Abrir tíquete" in desc and "nunca a Kiza" in desc
        botoes = envio["view"].children
        assert len(botoes) == 1 and botoes[0].url.startswith("https://discord.gg/") and botoes[0].style == discord.ButtonStyle.link
        await vit.publicar_pedir_parceria(guild)  # republicar edita
        assert len(canais[101].sent) == 1 and len(canais[101].edicoes) == 1
        # requisitos no mesmo canal: não publica nada por cima
        await b.set_config(G, "canal_requisitos", "101")
        ok, _ = await vit.publicar_requisitos(guild)
        assert ok and len(canais[101].sent) == 1 and not canais[102].sent
        # requisitos em outro canal continua publicando o painel
        await b.set_config(G, "canal_requisitos", "102")
        await vit.publicar_requisitos(guild)
        assert len(canais[102].sent) == 1

    rodar(corpo, via_anubis=1)


def test_painel_pedir_tem_5_passos_alinhados_com_a_imagem():
    desc = tp.renderizar("PAINEL_PEDIR_DESC")
    for passo in ("1.", "2.", "3.", "4.", "5."):
        assert passo in desc
    assert "código de uso único" in desc and "nunca aprova sozinha" in desc
