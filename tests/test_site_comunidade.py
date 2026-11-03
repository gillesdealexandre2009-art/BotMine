"""API pública da Comunidade do site: rankings, perfis, busca, mural, enquetes (voto só de Kitsune) e emojis, com o banco de verdade.
Privacidade: quem desligou o perfil público some de rankings, busca e perfil."""
import asyncio
import datetime as dt
import json
import os
import tempfile
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from aiohttp import web
from aiohttp.test_utils import TestClient, TestServer

import site_api
from database import Banco

G = 1
ANA, BETO, CAIO = 10, 20, 30  # Caio vai deixar o perfil privado
KITSUNE_ROLE = 777


def membro(uid, nome):
    return SimpleNamespace(
        id=uid, display_name=nome, bot=False, display_avatar=SimpleNamespace(url=f"https://cdn.discordapp.com/avatars/{uid}/a.png"),
        joined_at=dt.datetime(2026, 1, 1, tzinfo=dt.timezone.utc), roles=[],
    )


def montar_guild():
    membros = {ANA: membro(ANA, "Ana"), BETO: membro(BETO, "Beto"), CAIO: membro(CAIO, "Caio")}
    cargo_k = SimpleNamespace(id=KITSUNE_ROLE, members=[membros[ANA]])
    emojis = [SimpleNamespace(id=111, name="raposa", animated=False, available=True)]
    return SimpleNamespace(
        id=G, member_count=42, members=list(membros.values()), emojis=emojis,
        get_member=lambda uid: membros.get(uid), get_role=lambda rid: cargo_k if rid == KITSUNE_ROLE else None,
        get_channel=lambda cid: None,
    )


async def semear(b):
    await b.set_config(G, "cargo_kitsune", str(KITSUNE_ROLE))
    for uid, xp in ((ANA, 5000), (BETO, 9000), (CAIO, 99999)):
        await b.obter_perfil(G, uid)
        await b._exec("UPDATE perfis SET xp = ? WHERE guild_id = ? AND user_id = ?", (xp, G, uid))
    for uid, nick in ((ANA, "AnaMC"), (CAIO, "CaioMC")):
        await b._exec(
            "INSERT INTO mc_vinculos (guild_id, user_id, mc_id, mc_nome, mc_nome_norm, vinculado_em, visto_em) VALUES (?, ?, ?, ?, ?, 1, 1)",
            (G, uid, f"mc{uid}", nick, nick.lower()),
        )
    for nick in ("AnaMC", "CaioMC", "SoNoJogo"):
        for ts in (1000, 1060, 1120):  # o status chega a cada minuto
            await b.mc_tempo_registrar(G, [(nick.lower(), nick)], ts)
    await b.duelo_registrar(G, {"id": "mc10", "nome": "AnaMC", "elo": 1300, "v": 5, "p": 2, "div": "Prata III"})
    await b.duelo_registrar(G, {"id": "mc30", "nome": "CaioMC", "elo": 1900, "v": 9, "p": 1, "div": "Diamante II"})
    await b.abate_registrar(G, "SoNoJogo", "AnaMC")
    await b.site_definir_publico(G, CAIO, False)


def rodar(corpo):
    async def c():
        with tempfile.TemporaryDirectory() as d:
            b = Banco(os.path.join(d, "t.db"))
            await b.conectar()
            await semear(b)
            guild = montar_guild()
            bot = SimpleNamespace(banco=b, application_id=9, guilds=[guild], get_guild=lambda gid: guild if gid == G else None, get_cog=lambda n: None)
            app = web.Application()
            painel = site_api.registrar(app, bot)
            cliente = TestClient(TestServer(app))
            await cliente.start_server()
            try:
                with patch.dict(os.environ, {"MC_SITE_URL": "https://site.teste"}), patch("utils.permissoes.nivel_do_membro", AsyncMock(return_value=0)):
                    await corpo(cliente, b, painel)
            finally:
                await cliente.close()
                await b.fechar()

    asyncio.run(c())


async def get(cliente, caminho, **kw):
    r = await cliente.get(caminho, **kw)
    return r, await r.json()


def test_rankings_respeitam_privacidade_e_mostram_quem_so_tem_nick():
    async def corpo(cliente, b, painel):
        _, d = await get(cliente, "/painel/api/publico/rankings?tipo=nivel")
        assert [i["nome"] for i in d["itens"]] == ["Beto", "Ana"]  # Caio (privado) some, mesmo tendo mais XP
        assert d["itens"][0]["pos"] == 1 and d["itens"][0]["id"] == str(BETO)
        assert next(i for i in d["itens"] if i["nome"] == "Ana")["kitsune"] is True
        _, d = await get(cliente, "/painel/api/publico/rankings?tipo=duelos")
        assert [i["nome"] for i in d["itens"]] == ["Ana"]  # o Diamante do Caio não aparece
        _, d = await get(cliente, "/painel/api/publico/rankings?tipo=tempo")
        nomes = [i["nome"] for i in d["itens"]]
        assert "Caio" not in nomes and "CaioMC" not in nomes and "SoNoJogo" in nomes and "Ana" in nomes
        assert next(i for i in d["itens"] if i["nome"] == "SoNoJogo")["id"] == ""  # sem conta: só o nick
        r, _ = await get(cliente, "/painel/api/publico/rankings?tipo=caudas")
        assert r.status == 400  # Caudas nunca é ranking público

    rodar(corpo)


def test_perfil_publico_privado_e_inexistente():
    async def corpo(cliente, b, painel):
        r, d = await get(cliente, f"/painel/api/publico/jogador?id={ANA}")
        assert r.status == 200 and d["nome"] == "Ana" and d["kitsune"] is True and d["minecraft"]["nick"] == "AnaMC" and d["duelos"]["elo"] == 1300
        assert d["posicoes"]["nivel"] == 2
        assert "saldo" not in d and "punicoes" not in d  # nada de dinheiro nem punição em perfil público
        r, d = await get(cliente, "/painel/api/publico/jogador?nick=anamc")
        assert r.status == 200 and d["id"] == str(ANA)  # pelo nick do jogo também acha
        r, d = await get(cliente, f"/painel/api/publico/jogador?id={CAIO}")
        assert r.status == 403 and d["erro"] == "privado"
        r, d = await get(cliente, "/painel/api/publico/jogador?nick=CaioMC")
        assert r.status == 403  # nem pelo nick
        r, d = await get(cliente, "/painel/api/publico/jogador?nick=SoNoJogo")
        assert r.status == 200 and d["abates"]["kills"] == 1 and d["id"] == ""
        r, _ = await get(cliente, "/painel/api/publico/jogador?nick=ninguem")
        assert r.status == 404
        r, _ = await get(cliente, "/painel/api/publico/jogador?id=abc")
        assert r.status == 400

    rodar(corpo)


def test_busca_nao_acha_quem_e_privado():
    async def corpo(cliente, b, painel):
        _, d = await get(cliente, "/painel/api/publico/busca?q=mc")
        assert [i["nome"] for i in d["itens"]] == ["Ana"]
        _, d = await get(cliente, "/painel/api/publico/busca?q=cai")
        assert d["itens"] == []
        _, d = await get(cliente, "/painel/api/publico/busca?q=b")
        assert d["itens"] == []  # menos de 2 letras não busca

    rodar(corpo)


def test_resumo_mural_e_emojis():
    async def corpo(cliente, b, painel):
        _, d = await get(cliente, "/painel/api/publico/resumo")
        assert d["membros"] == 42 and d["contas_ligadas"] == 2 and d["jogadores"] == 3 and d["servidor_online"] is False
        assert [i["nome"] for i in d["destaques"]["nivel"]] == ["Beto", "Ana"]
        assert d["novidade"]["titulo"] and d["novidade"]["data"]
        await b.transp_criar(G, ANA, "comunicado", "Mudança nas regras", "ctx", "dec", "just", "")
        painel.comunidade._cache.clear()
        _, d = await get(cliente, "/painel/api/publico/mural")
        assert d["jogo"] and d["bot"] and d["transparencia"][0]["titulo"] == "Mudança nas regras"
        assert d["transparencia"][0]["categoria"] == "Comunicado administrativo"
        _, d = await get(cliente, "/painel/api/publico/emojis")
        assert d["emojis"] == [{"id": "111", "name": "raposa", "animated": False, "available": True}]

    rodar(corpo)


def test_enquetes_e_voto_so_kitsune_pelo_site():
    async def corpo(cliente, b, painel):
        import time

        vid = await b.votacao_criar(G, 5, "Qual evento?", ["Corrida", "Caçada"], ANA, int(time.time()) + 3600)
        _, d = await get(cliente, "/painel/api/publico/enquetes")
        assert d["abertas"][0]["titulo"] == "Qual evento?" and d["logado"] is False and d["pode_votar"] is False
        # sessões de mentira para Ana (Kitsune) e Beto (não Kitsune)
        for uid, tok in ((ANA, "token-da-ana-1234567890"), (BETO, "token-do-beto-1234567890")):
            await b.sessao_criar(tok, G, uid, "x", "", "-", 3600)
        r = await cliente.post("/painel/api/enquetes/votar", json={"id": vid, "opcao": 1}, headers={"Authorization": "Bearer token-do-beto-1234567890"})
        assert r.status == 403 and (await r.json())["erro"] == "so_kitsune"
        r = await cliente.post("/painel/api/enquetes/votar", json={"id": vid, "opcao": 1}, headers={"Authorization": "Bearer token-da-ana-1234567890"})
        assert r.status == 200 and (await r.json())["resultado"] == "ok"
        assert await b.votos_contagem(vid) == {1: 1}
        r, d = await get(cliente, "/painel/api/publico/enquetes", headers={"Authorization": "Bearer token-da-ana-1234567890"})
        assert d["pode_votar"] is True and d["meus_votos"] == {str(vid): 1} and d["abertas"][0]["opcoes"][1]["votos"] == 1
        r = await cliente.post("/painel/api/enquetes/votar", json={"id": vid, "opcao": 9}, headers={"Authorization": "Bearer token-da-ana-1234567890"})
        assert r.status == 409  # opção que não existe
        r = await cliente.post("/painel/api/enquetes/votar", json={"id": vid, "opcao": 0})
        assert r.status == 401

    rodar(corpo)


def test_cache_e_cors_nas_rotas_publicas():
    async def corpo(cliente, b, painel):
        r, _ = await get(cliente, "/painel/api/publico/rankings?tipo=nivel")
        assert r.headers["Access-Control-Allow-Origin"] == "https://site.teste"
        await b._exec("UPDATE perfis SET xp = 1 WHERE user_id = ?", (BETO,))
        _, d = await get(cliente, "/painel/api/publico/rankings?tipo=nivel")
        assert d["itens"][0]["nome"] == "Beto"  # ainda do cache (60 s): o site não pesa o banco
        p = await cliente.options("/painel/api/publico/resumo")
        assert p.status == 204

    rodar(corpo)
