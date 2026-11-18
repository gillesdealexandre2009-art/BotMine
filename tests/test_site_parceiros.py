"""GET /site/parceiros: só Mega Parcerias ATIVAS com descrição e convite já aprovados, sem nenhum dado privado."""
import asyncio
import os
import tempfile
import time
from types import SimpleNamespace
from unittest.mock import patch

from aiohttp import web
from aiohttp.test_utils import TestClient, TestServer

import site_api
from database import Banco

G = 1
CAMPOS_PUBLICOS = {"nome", "descricao", "convite", "icone", "desde", "modalidade", "pagina"}


async def inserir(b, nome, modalidade, status, descricao="Descrição aprovada", convite="https://discord.gg/abc", icone="https://cdn.discordapp.com/icons/1/a.png", aprovado=1767225600, guild=None, **extra):
    campos = dict(nome=nome, modalidade=modalidade, modalidade_pedida=modalidade, status=status, descricao=descricao, convite=convite, icone=icone, aprovado_em=aprovado, criado_em=1, guild_id=guild)
    campos.update(extra)
    await b._exec(f"INSERT INTO parcerias ({', '.join(campos)}) VALUES ({', '.join('?' * len(campos))})", list(campos.values()))


def rodar(corpo):
    async def c():
        with tempfile.TemporaryDirectory() as d:
            b = Banco(os.path.join(d, "t.db"))
            await b.conectar()
            guild = SimpleNamespace(id=G)
            bot = SimpleNamespace(banco=b, application_id=9, guilds=[guild], get_guild=lambda gid: guild, get_cog=lambda n: None)
            app = web.Application()
            painel = site_api.registrar(app, bot)
            cliente = TestClient(TestServer(app))
            await cliente.start_server()
            try:
                with patch.dict(os.environ, {"MC_SITE_URL": "https://site.teste"}):
                    await corpo(cliente, b, painel)
            finally:
                await cliente.close()
                await b.fechar()

    asyncio.run(c())


def test_so_mega_ativas_aprovadas_e_sem_campos_privados():
    async def corpo(c, b, painel):
        await inserir(b, "Toca do Lobo", "mega", "ativa", aprovado=1767225600, guild=111, responsavel_id=42, canal_parceiro_id=7, pontuacao=88, motivo="segredo", resumo='{"x":1}', convite_vulpus_codigo="trk1")
        await inserir(b, "Vila Neon", "mega", "ativa", aprovado=1769904000, guild=222)
        await inserir(b, "Pausada", "mega", "pausada", guild=333)
        await inserir(b, "Encerrada", "mega", "encerrada", guild=444)
        await inserir(b, "Normal", "normal", "ativa", guild=555)
        await inserir(b, "Em análise", "mega", "em_analise", guild=666)
        await inserir(b, "Sem texto aprovado", "mega", "ativa", descricao="", guild=777, descricao_pendente="proposta", convite_pendente="https://discord.gg/x")
        await inserir(b, "Sem convite", "mega", "ativa", convite="", guild=888)
        r = await c.get("/site/parceiros")
        assert r.status == 200
        dados = await r.json()
        assert set(dados) == {"parceiros", "atualizado_em"} and isinstance(dados["atualizado_em"], int) and abs(dados["atualizado_em"] - time.time()) < 30
        nomes = [p["nome"] for p in dados["parceiros"]]
        assert nomes == ["Toca do Lobo", "Vila Neon"]  # só mega ativas com descrição e convite aprovados
        for p in dados["parceiros"]:
            assert set(p) == CAMPOS_PUBLICOS and p["modalidade"] == "mega"
        primeiro = dados["parceiros"][0]
        assert primeiro["desde"] == "2025-12-31" or primeiro["desde"] == "2026-01-01"
        assert primeiro["icone"].startswith("https://cdn.discordapp.com/") and primeiro["convite"] == "https://discord.gg/abc"
        bruto = await (await c.get("/site/parceiros")).text()
        for segredo in ("segredo", "trk1", "proposta", "pontuacao", "canal", "resumo", "responsavel", "guild"):
            assert segredo not in bruto
        # CORS e cache curto
        assert r.headers["Access-Control-Allow-Origin"] == "https://site.teste" and "max-age=60" in r.headers["Cache-Control"]

    rodar(corpo)


def test_vazio_e_icone_nulo_e_alias_do_painel():
    async def corpo(c, b, painel):
        dados = await (await c.get("/site/parceiros")).json()
        assert dados["parceiros"] == []
        await inserir(b, "Sem ícone", "mega", "ativa", icone="")
        painel.parceiros.invalidar()
        dados = await (await c.get("/painel/api/publico/parceiros")).json()
        assert dados["parceiros"][0]["icone"] is None

    rodar(corpo)


def test_pausada_some_depois_do_cache_curto_e_limite_de_pedidos():
    async def corpo(c, b, painel):
        await inserir(b, "Toca", "mega", "ativa")
        assert len((await (await c.get("/site/parceiros")).json())["parceiros"]) == 1
        await b._exec("UPDATE parcerias SET status = 'pausada'")
        assert len((await (await c.get("/site/parceiros")).json())["parceiros"]) == 1  # dentro do cache de 60 s
        painel.parceiros.invalidar()
        assert (await (await c.get("/site/parceiros")).json())["parceiros"] == []
        painel.limite_api.maximo = 3
        codigos = [(await c.get("/site/parceiros")).status for _ in range(5)]
        assert codigos[-1] == 429
        r = await c.options("/site/parceiros")
        assert r.status == 204

    rodar(corpo)
