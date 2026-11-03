"""API do site (etapa 1): login com Discord, sessão por token no cabeçalho, número anti-forja, CORS só para o site, privacidade e
"Minha conta", com o banco de verdade. As páginas ficam no repositório SiteMine (conta/)."""
import asyncio
import datetime as dt
import os
import tempfile
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch
from urllib.parse import parse_qs, urlparse

import discord
from aiohttp import web
from aiohttp.test_utils import TestClient, TestServer

import site_api
from database import Banco

G, U = 1, 4242
SITE = "https://site.teste"
NUMERO = "numero-aleatorio-do-site-123456"


def membro_falso():
    m = MagicMock(spec=discord.Member)
    m.id, m.display_name = U, "Luiz"
    cargo = SimpleNamespace(name="Kitsune", color=SimpleNamespace(value=0xFF9A3C))
    m.roles = [SimpleNamespace(name="@everyone", color=SimpleNamespace(value=0)), cargo]
    m.joined_at = dt.datetime(2026, 1, 2, tzinfo=dt.timezone.utc)
    return m


def rodar(corpo, membro=True, segredo="segredo"):
    async def c():
        with tempfile.TemporaryDirectory() as d:
            b = Banco(os.path.join(d, "t.db"))
            await b.conectar()
            guild = SimpleNamespace(id=G, get_member=lambda uid: membro_falso() if membro and uid == U else None)
            bot = SimpleNamespace(banco=b, application_id=999, guilds=[guild], get_guild=lambda gid: guild if gid == G else None, get_cog=lambda n: None)
            app = web.Application()
            painel = site_api.registrar(app, bot)
            cliente = TestClient(TestServer(app))
            await cliente.start_server()
            try:
                env = {"DISCORD_CLIENT_SECRET": segredo, "PAINEL_URL": "https://bot.teste", "MC_SITE_URL": SITE}
                with patch.dict(os.environ, env), patch("utils.permissoes.nivel_do_membro", AsyncMock(return_value=0)):
                    await corpo(cliente, b, painel)
            finally:
                await cliente.close()
                await b.fechar()

    asyncio.run(c())


async def entrar(cliente, painel, numero=NUMERO):
    """Faz o login inteiro e devolve (redirecionamento final, token, número que voltou)."""
    r = await cliente.get(f"/painel/login?n={numero}", allow_redirects=False)
    assert r.status == 302
    url = urlparse(r.headers["Location"])
    q = parse_qs(url.query)
    assert url.netloc == "discord.com" and q["scope"] == ["identify"] and q["redirect_uri"] == ["https://bot.teste/painel/callback"]  # só identify
    painel._trocar_codigo = AsyncMock(return_value={"id": str(U), "username": "luiz", "global_name": "Luiz", "avatar": None})
    r2 = await cliente.get(f"/painel/callback?code=abc&state={q['state'][0]}", allow_redirects=False)
    destino = urlparse(r2.headers["Location"])
    frag = parse_qs(destino.fragment)
    return r2, frag.get("sessao", [""])[0], frag.get("n", [""])[0], destino


def auth(token):
    return {"Authorization": f"Bearer {token}"}


def test_login_completo_volta_ao_site_com_token_no_fragmento_e_o_mesmo_numero():
    async def corpo(cliente, b, painel):
        r, token, n, destino = await entrar(cliente, painel)
        assert f"{destino.scheme}://{destino.netloc}{destino.path}" == f"{SITE}/conta/"
        assert not destino.query and token and n == NUMERO  # token só no fragmento (#): não vai a servidor nem ao Referer
        assert "Set-Cookie" not in r.headers  # sem cookie de terceiros
        linhas = await b._todos("SELECT * FROM site_sessoes")
        assert len(linhas) == 1 and linhas[0]["token_hash"] != token and token not in str(dict(linhas[0]))  # só o hash no banco
        eu = await (await cliente.get("/painel/api/eu", headers=auth(token))).json()
        assert eu["ok"] and eu["usuario"]["nome"] == "Luiz" and eu["minecraft"] == {"vinculado": False}
        assert eu["privacidade"]["publico"] is True  # perfil público começa ligado (a pessoa pode desligar)
        assert eu["servidor"]["cargos"] == [{"nome": "Kitsune", "cor": "#ff9a3c"}]
        assert [a["acao"] for a in await b.auditoria_listar(G)] == ["painel_login"]

    rodar(corpo)


def test_cors_so_para_o_site_e_preflight():
    async def corpo(cliente, b, painel):
        r = await cliente.get("/painel/api/eu")
        assert r.headers["Access-Control-Allow-Origin"] == SITE and "Authorization" in r.headers["Access-Control-Allow-Headers"]
        p = await cliente.options("/painel/api/privacidade")
        assert p.status == 204 and p.headers["Access-Control-Allow-Origin"] == SITE
        assert "*" not in r.headers["Access-Control-Allow-Origin"]

    rodar(corpo)


def test_sem_token_ou_token_errado_nada_de_dados():
    async def corpo(cliente, b, painel):
        r = await cliente.get("/painel/api/eu")
        d = await r.json()
        assert r.status == 401 and d["erro"] == "sem_sessao" and d["login_configurado"] is True
        assert (await cliente.get("/painel/api/eu", headers=auth("x" * 43))).status == 401
        assert (await cliente.get("/painel/api/eu", headers={"Authorization": "token-sem-bearer"})).status == 401

    rodar(corpo)


def test_login_sem_numero_estado_forjado_e_sem_configuracao():
    async def corpo(cliente, b, painel):
        r = await cliente.get("/painel/login?n=curto", allow_redirects=False)
        assert "erro=login" in r.headers["Location"]  # sem o número do site, nem começa
        r = await cliente.get("/painel/callback?code=abc&state=inventado", allow_redirects=False)
        assert r.headers["Location"] == f"{SITE}/conta/?erro=login"
        assert await b._todos("SELECT * FROM site_sessoes") == []

    rodar(corpo)

    async def sem_segredo(cliente, b, painel):
        r = await cliente.get(f"/painel/login?n={NUMERO}", allow_redirects=False)
        assert r.headers["Location"] == f"{SITE}/conta/?erro=nao_configurado"

    rodar(sem_segredo, segredo="")


def test_estado_vale_uma_vez_so():
    async def corpo(cliente, b, painel):
        r = await cliente.get(f"/painel/login?n={NUMERO}", allow_redirects=False)
        estado = parse_qs(urlparse(r.headers["Location"]).query)["state"][0]
        painel._trocar_codigo = AsyncMock(return_value={"id": str(U), "username": "luiz", "avatar": None})
        await cliente.get(f"/painel/callback?code=abc&state={estado}", allow_redirects=False)
        r2 = await cliente.get(f"/painel/callback?code=abc&state={estado}", allow_redirects=False)
        assert "erro=login" in r2.headers["Location"]
        assert len(await b._todos("SELECT * FROM site_sessoes")) == 1

    rodar(corpo)


def test_quem_nao_e_do_servidor_nao_entra():
    async def corpo(cliente, b, painel):
        r = await cliente.get(f"/painel/login?n={NUMERO}", allow_redirects=False)
        estado = parse_qs(urlparse(r.headers["Location"]).query)["state"][0]
        painel._trocar_codigo = AsyncMock(return_value={"id": str(U), "username": "luiz", "avatar": None})
        r2 = await cliente.get(f"/painel/callback?code=abc&state={estado}", allow_redirects=False)
        assert r2.headers["Location"] == f"{SITE}/conta/?erro=nao_membro"
        assert await b._todos("SELECT * FROM site_sessoes") == []

    rodar(corpo, membro=False)


def test_privacidade_e_sair():
    async def corpo(cliente, b, painel):
        _, token, _, _ = await entrar(cliente, painel)
        assert (await cliente.post("/painel/api/privacidade", json={"publico": False})).status == 401  # sem token
        assert (await cliente.post("/painel/api/privacidade", json={"publico": "sim"}, headers=auth(token))).status == 400
        r = await cliente.post("/painel/api/privacidade", json={"publico": False}, headers=auth(token))
        assert (await r.json())["publico"] is False and await b.site_publico(G, U) is False
        assert "painel_privacidade" in [a["acao"] for a in await b.auditoria_listar(G)]
        assert (await cliente.post("/painel/api/sair", headers=auth(token))).status == 200
        assert (await cliente.get("/painel/api/eu", headers=auth(token))).status == 401

    rodar(corpo)


def test_sair_de_todos_os_aparelhos():
    async def corpo(cliente, b, painel):
        _, t1, _, _ = await entrar(cliente, painel)
        _, t2, _, _ = await entrar(cliente, painel, "outro-numero-aleatorio-9999")
        assert len(await b._todos("SELECT * FROM site_sessoes")) == 2
        await cliente.post("/painel/api/sair?todos=1", headers=auth(t1))
        assert (await cliente.get("/painel/api/eu", headers=auth(t2))).status == 401

    rodar(corpo)


def test_conta_mostra_vinculo_restricao_e_so_o_proprio_historico():
    async def corpo(cliente, b, painel):
        await b._exec(
            "INSERT INTO mc_vinculos (guild_id, user_id, mc_id, mc_nome, mc_nome_norm, vinculado_em, visto_em) VALUES (?, ?, ?, ?, ?, 1700000000, 1)",
            (G, U, "mc1", "Luiz", "luiz"),
        )
        await b.mc_tempo_registrar(G, [("luiz", "Luiz")], 1000)
        await b.mc_tempo_registrar(G, [("luiz", "Luiz")], 1060)
        await b.ban_registrar(G, user_id=U, mc_id="mc1", mc_nome="Luiz", motivo="spam", origem="discord", tipo="exilio", expira_em=4102444800)
        await b.criar_caso(G, "warn", U, 7, "flood no chat")
        await b.criar_caso(G, "warn", 555, 7, "de OUTRA pessoa")
        _, token, _, _ = await entrar(cliente, painel)
        eu = await (await cliente.get("/painel/api/eu", headers=auth(token))).json()
        assert eu["minecraft"]["vinculado"] and eu["minecraft"]["nick"] == "Luiz" and eu["minecraft"]["tempo_total_s"] >= 60
        assert eu["restricao"]["tipo"] == "exilio" and eu["restricao"]["ate"] == 4102444800
        assert [p["motivo"] for p in eu["punicoes"]] == ["flood no chat"]

    rodar(corpo)


def test_raiz_leva_ao_site_e_limitador():
    async def corpo(cliente, b, painel):
        r = await cliente.get("/painel/", allow_redirects=False)
        assert r.headers["Location"] == f"{SITE}/conta/"

    rodar(corpo)
    lim = site_api.Limitador(3, 60)
    assert [lim.permitir("ip", t) for t in (0, 1, 2, 3)] == [True, True, True, False]
    assert lim.permitir("ip", 61) is True
    from pathlib import Path

    fonte = (Path(__file__).resolve().parent.parent / "cogs_minecraft/ponte.py").read_text(encoding="utf-8")
    assert 'request.path.startswith("/painel/")' in fonte and "site_api.registrar(app, self.bot)" in fonte
