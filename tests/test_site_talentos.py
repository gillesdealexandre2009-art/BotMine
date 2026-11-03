"""Árvore de Talentos: pontos pelos níveis (o maior já alcançado), compra só pelo site com requisitos e custo, redistribuir a cada 7 dias,
e a soma do jogo (/mc/sync) recebendo os talentos com a versão."""
import asyncio
import os
import tempfile
from types import SimpleNamespace
from unittest.mock import patch

from aiohttp import web
from aiohttp.test_utils import TestClient, TestServer

import site_api
from database import Banco
from site_api import talentos as tal

G, ANA = 1, 10
TOKEN = "token-da-ana-1234567890"


def test_pontos_custos_e_validacao():
    assert tal.pontos_de({}) == 0
    assert tal.pontos_de({"min": 3, "com": 10}) == 3 + 11
    assert tal.pontos_de({h: 10 for h in tal.HABILIDADES}) == 55
    assert tal.custo_de({n["id"]: n["max"] for n in tal.NOS}) > 2 * 55  # ninguém fica com tudo
    assert tal.custo_de({"min_olho": 2}) == 3
    assert tal.limpar({"min_olho": 4}) is None and tal.limpar({"xx": 1}) is None and tal.limpar({"min_olho": True}) is None
    assert tal.limpar({"min_olho": 0, "min_vein": 1}) == {"min_vein": 1}
    assert tal.validar({"min_veio": 1}, {}, 99) == "requisito"  # Veio Profundo pede o VeinMiner
    assert tal.validar({"min_vein": 1, "min_veio": 1}, {}, 99) is None
    assert tal.validar({"min_vein": 1, "min_veio": 1}, {}, 3) == "sem_pontos"
    assert tal.validar({}, {"min_vein": 1}, 99) == "so_adiciona"
    for n in tal.NOS:  # todo requisito existe e cabe no máximo do outro
        assert len(n["custos"]) == n["max"] == len(n["valores"])
        for req, minimo in n["requer"]:
            assert req in tal.POR_ID and 1 <= minimo <= tal.POR_ID[req]["max"]


def rodar(corpo):
    async def c():
        with tempfile.TemporaryDirectory() as d:
            b = Banco(os.path.join(d, "t.db"))
            await b.conectar()
            await b._exec("INSERT INTO mc_vinculos (guild_id, user_id, mc_id, mc_nome, mc_nome_norm, vinculado_em, visto_em) VALUES (?, ?, 'mc10', 'AnaMC', 'anamc', 1, 1)", (G, ANA))
            await b.sessao_criar(TOKEN, G, ANA, "Ana", "", "-", 3600)
            guild = SimpleNamespace(id=G, members=[], emojis=[], get_member=lambda u: None, get_role=lambda r: None, get_channel=lambda c: None)
            bot = SimpleNamespace(banco=b, application_id=9, guilds=[guild], get_guild=lambda g: guild if g == G else None, get_cog=lambda n: None)
            app = web.Application()
            site_api.registrar(app, bot)
            cliente = TestClient(TestServer(app))
            await cliente.start_server()
            try:
                with patch.dict(os.environ, {"MC_SITE_URL": "https://site.teste"}):
                    await corpo(cliente, b)
            finally:
                await cliente.close()
                await b.fechar()

    asyncio.run(c())


H = {"Authorization": f"Bearer {TOKEN}"}


def test_fluxo_do_site_e_da_soma_do_jogo():
    async def corpo(cliente, b):
        r = await cliente.get("/painel/api/publico/talentos")
        d = await r.json()
        assert r.status == 200 and {n["id"] for n in d["nos"]} == set(tal.POR_ID) and d["redistribuir_dias"] == 7
        r = await cliente.get("/painel/api/talentos")
        assert r.status == 401
        # o jogo manda os níveis; perder nível depois não tira pontos
        j = await tal.para_o_jogo(b, G, ANA, {"min": 4, "len": 2, "pvp": 99, "faz": "x"})
        assert j == {"v": 0, "t": {}, "livres": 6}
        await tal.para_o_jogo(b, G, ANA, {"min": 1})
        d = await (await cliente.get("/painel/api/talentos", headers=H)).json()
        assert d["vinculado"] and d["nick"] == "AnaMC" and d["niveis"]["min"] == 4 and d["pontos"] == {"total": 6, "gastos": 0, "livres": 6}
        # compra: requisito e custo conferidos no servidor
        r = await cliente.post("/painel/api/talentos/salvar", json={"escolhas": {"min_veio": 1}}, headers=H)
        assert r.status == 409 and (await r.json())["erro"] == "requisito"
        r = await cliente.post("/painel/api/talentos/salvar", json={"escolhas": {"min_vein": 1, "min_veio": 1, "min_olho": 1}}, headers=H)
        d = await r.json()
        assert r.status == 200 and d["pontos"]["livres"] == 1 and d["versao"] == 1
        r = await cliente.post("/painel/api/talentos/salvar", json={"escolhas": {"min_vein": 1, "min_veio": 2, "min_olho": 1}}, headers=H)
        assert r.status == 409 and (await r.json())["erro"] == "sem_pontos"
        r = await cliente.post("/painel/api/talentos/salvar", json={"escolhas": {"min_vein": 1}}, headers=H)
        assert (await r.json())["erro"] == "so_adiciona"
        # o jogo recebe a versão nova na próxima soma
        j = await tal.para_o_jogo(b, G, ANA, {"min": 4})
        assert j == {"v": 1, "t": {"min_olho": 1, "min_veio": 1, "min_vein": 1}, "livres": 1}
        # redistribuir: zera e só de novo daqui a 7 dias
        d = await (await cliente.post("/painel/api/talentos/redistribuir", headers=H)).json()
        assert d["escolhas"] == {} and d["pontos"]["livres"] == 6 and d["redistribuir_em"] > 0 and d["versao"] == 2
        r = await cliente.post("/painel/api/talentos/redistribuir", headers=H)
        assert r.status == 409 and (await r.json())["erro"] == "espera"
        assert (await b._um("SELECT COUNT(*) AS n FROM auditoria WHERE acao LIKE 'talentos_%'"))["n"] == 2
        p = await cliente.options("/painel/api/talentos/salvar")
        assert p.status == 204 and p.headers["Access-Control-Allow-Origin"] == "https://site.teste"

    rodar(corpo)
