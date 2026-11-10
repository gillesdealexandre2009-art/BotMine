"""Rotas da ponte para as ações do jogo (confisco, limpeza, prisão): o addon busca as pendentes e responde o que fez."""
import asyncio
import os
from types import SimpleNamespace

from aiohttp.test_utils import TestClient, TestServer

from cogs.corte import Corte
from database import Banco

G = 1
TOKEN = "segredo-de-teste"
AUTH = {"Authorization": f"Bearer {TOKEN}"}


def rodar(corpo):
    async def run():
        import tempfile

        os.environ["MC_BRIDGE_TOKEN"] = TOKEN
        os.environ.pop("MC_GUILD_ID", None)
        from cogs_minecraft.ponte import Ponte

        with tempfile.TemporaryDirectory() as d:
            b = Banco(os.path.join(d, "t.db"))
            await b.conectar()
            enviados = []

            import discord

            class CanalFalso(discord.TextChannel):
                __slots__ = ()

                async def send(self, **k):  # type: ignore[override]
                    enviados.append(k)

            canal = object.__new__(CanalFalso)
            canal.id = 123
            guild = SimpleNamespace(id=G, get_member=lambda _u: None, get_channel=lambda i: canal if i == 123 else None)
            cliente = None
            try:
                cogs = {}
                bot = SimpleNamespace(banco=b, guilds=[guild], get_guild=lambda _g: guild, get_cog=lambda n: cogs.get(n), user=SimpleNamespace(id=9))
                cogs["Corte"] = Corte(bot)
                cliente = TestClient(TestServer(Ponte(bot).criar_app()))  # type: ignore[arg-type]
                await cliente.start_server()
                await corpo(b, cliente, enviados)
            finally:
                if cliente is not None:
                    await cliente.close()
                await b.fechar()

    asyncio.run(run())


def test_rotas_exigem_token_e_listam_so_as_pendentes():
    async def corpo(b, cliente, enviados):
        assert (await cliente.get("/mc/acoes")).status == 401
        a = await b.acao_criar(G, tipo="prisao", alvo_nome="Raposo", dados={"duracao_s": 600, "motivo": "x"})
        await b.acao_criar(G, tipo="confisco", alvo_nome="Ana", dados={"itens": [{"id": "minecraft:diamond", "qtd": 2}]})
        r = await cliente.get("/mc/acoes", headers=AUTH)
        j = await r.json()
        assert r.status == 200 and j["ok"] and [x["tipo"] for x in j["acoes"]] == ["prisao", "confisco"]
        assert j["acoes"][0]["dados"]["duracao_s"] == 600 and j["acoes"][1]["dados"]["itens"][0]["qtd"] == 2
        await b.acao_resultado(a, "aplicada", "ok")
        j = await (await cliente.get("/mc/acoes", headers=AUTH)).json()
        assert [x["tipo"] for x in j["acoes"]] == ["confisco"]  # a já respondida sai da fila

    rodar(corpo)


def test_resultado_valida_e_e_idempotente():
    async def corpo(b, cliente, enviados):
        cid, num = await b.corte_criar(G, acusado_nick="Ana", acusado_user_id=0, infracao="dupe", resumo="", aberta_por=1)
        await b.corte_atualizar(cid, canal_id=123)
        sid = await b.sentenca_criar(cid, medida="confisco", duracao_s=0, detalhes="diamond:2", motivo="itens duplicados", grave=False, proposta_por=1)
        aid = await b.acao_criar(G, tipo="confisco", alvo_nome="Ana", dados={}, corte_id=cid, sentenca_id=sid)
        ruim = await cliente.post("/mc/acoes/resultado", json={"id": "x", "estado": "aplicada"}, headers=AUTH)
        assert ruim.status == 400
        assert (await cliente.post("/mc/acoes/resultado", json={"id": aid, "estado": "talvez"}, headers=AUTH)).status == 400
        assert (await cliente.post("/mc/acoes/resultado", json={"id": 9999, "estado": "aplicada"}, headers=AUTH)).status == 404
        corpo_ok = {"id": aid, "estado": "aplicada", "resultado": {"texto": "removeu 2 diamantes", "itens": [{"id": "minecraft:diamond", "qtd": 2}, {"id": "lixo", "qtd": "x"}, "nao-e-dict"]}}
        r = await cliente.post("/mc/acoes/resultado", json=corpo_ok, headers=AUTH)
        assert r.status == 200 and (await r.json())["novo"] is True
        r2 = await cliente.post("/mc/acoes/resultado", json={**corpo_ok, "estado": "falhou"}, headers=AUTH)  # resposta repetida
        assert (await r2.json())["novo"] is False
        acao = await b.acao_obter(aid)
        assert acao["estado"] == "aplicada" and '"qtd": 2' in acao["itens_removidos"] and "lixo" not in acao["itens_removidos"]
        assert (await b.sentenca_obter(sid))["estado"] == "aplicada"
        assert len(enviados) == 1  # a corte foi avisada uma vez só

    rodar(corpo)
