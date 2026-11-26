"""Instagram automático (login oficial): cliente da API com rede falsa, banco real e o fluxo conectar → repostar → renovar."""
import asyncio
import time
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import discord
import pytest
from cryptography.fernet import Fernet

from cogs import instagram as ig
from database import Banco
from utils import instagram_api as API

G, U, V = 1, 10, 11
AGORA = 1_800_000_000


def rodar(c):
    return asyncio.run(c())


class RedeFalsa:
    """Responde por pedaço da URL; guarda o que foi chamado."""

    def __init__(self, respostas):
        self.respostas = respostas
        self.chamadas = []

    async def _r(self, url, params):
        self.chamadas.append((url, dict(params)))
        for pedaco, resp in self.respostas.items():
            if pedaco in url:
                return resp
        return 404, None

    async def get(self, url, params):
        return await self._r(url, params)

    async def post(self, url, dados):
        return await self._r(url, dados)

    async def baixar(self, url, limite=0):
        self.chamadas.append(("baixar", {"url": url}))
        return b"\x89PNG-falso"

    async def fechar(self):
        pass


# ------------------------------------------------------------------ funções puras
def test_url_de_autorizacao_e_codigo():
    u = API.url_autorizacao("123", "https://bot.exemplo/instagram/callback", "abc")
    assert u.startswith("https://www.instagram.com/oauth/authorize?") and "client_id=123" in u and "response_type=code" in u
    assert "scope=instagram_business_basic" in u and "state=abc" in u and "redirect_uri=https%3A%2F%2Fbot.exemplo%2Finstagram%2Fcallback" in u
    assert API.limpar_codigo("AQDabc123#_") == "AQDabc123" and API.limpar_codigo("  x ") == "x"


def test_respostas_da_api_vem_direto_ou_dentro_de_data():
    assert API.extrair_token({"access_token": "T", "user_id": 5}) == ("T", "5")
    assert API.extrair_token({"data": [{"access_token": "T2", "user_id": "9", "permissions": "x"}]}) == ("T2", "9")
    assert API.extrair_token({"error": "x"}) is None and API.extrair_token(None) is None and API.extrair_token({"data": []}) is None
    assert API.extrair_longo({"access_token": "L", "token_type": "bearer", "expires_in": 5183944}) == ("L", 5183944)
    assert API.extrair_longo({"access_token": "L"}) == ("L", 60 * 86400)  # sem expires_in: 60 dias
    assert API.extrair_perfil({"data": [{"user_id": "77", "username": "Fulano.Silva", "account_type": "Business"}]}) == {"user_id": "77", "usuario": "fulano.silva", "tipo": "BUSINESS"}
    assert API.extrair_perfil({"id": "1", "username": "x"})["user_id"] == "1" and API.extrair_perfil({"id": "1"}) is None


def test_conta_profissional_e_renovacao():
    assert API.conta_profissional("BUSINESS") and API.conta_profissional("media_creator") and API.conta_profissional("")
    assert not API.conta_profissional("PERSONAL") and not API.conta_profissional("MEDIA_PERSONAL")
    dia = 86400
    assert API.precisa_renovar(AGORA + 10 * dia, AGORA - 30 * dia, AGORA)  # faltam 10 dias
    assert not API.precisa_renovar(AGORA + 40 * dia, AGORA - 20 * dia, AGORA)  # ainda longe
    assert not API.precisa_renovar(AGORA + 10 * dia, AGORA - 3600, AGORA)  # menos de 24 h de vida: a API recusaria
    assert not API.precisa_renovar(AGORA - 1, AGORA - 60 * dia, AGORA)  # já venceu: renovar não adianta
    assert API.token_vencido(AGORA, AGORA) and not API.token_vencido(AGORA + 1, AGORA)


def test_timestamp_midias_novas_e_imagem():
    assert API.timestamp_s("2026-11-26T12:34:56+0000") == API.timestamp_s("2026-11-26T12:34:56Z") > 0
    assert API.timestamp_s("") == 0 and API.timestamp_s("lixo") == 0 and API.timestamp_s(None) == 0
    base = API.timestamp_s("2026-11-26T12:00:00+0000")
    lista = [
        {"id": "4", "timestamp": "2026-11-26T15:00:00+0000"}, {"id": "3", "timestamp": "2026-11-26T14:00:00+0000"}, {"id": "2", "timestamp": "2026-11-26T13:00:00+0000"},
        {"id": "1", "timestamp": "2026-11-26T12:00:00+0000"}, {"id": "0", "timestamp": "2026-11-25T12:00:00+0000"}, {"timestamp": "2026-11-27T00:00:00+0000"}, "lixo",
    ]
    novas = API.midias_novas(lista, base, set(), 3)
    assert [m["id"] for m in novas] == ["2", "3", "4"]  # só as mais novas que o marco, da mais velha para a mais nova
    assert [m["id"] for m in API.midias_novas(lista, base, {"3"}, 3)] == ["2", "4"]  # já repostada não volta
    assert [m["id"] for m in API.midias_novas(lista, base, set(), 2)] == ["3", "4"]  # limite: ficam as mais novas
    assert API.midias_novas(None, 0, set()) == [] and API.midias_novas(lista, base, set(), 0) == []
    assert API.imagem_da_midia({"media_type": "IMAGE", "media_url": "https://cdn/x.jpg"}) == "https://cdn/x.jpg"
    assert API.imagem_da_midia({"media_type": "VIDEO", "media_url": "https://cdn/v.mp4", "thumbnail_url": "https://cdn/t.jpg"}) == "https://cdn/t.jpg"  # vídeo: só a capa
    assert API.imagem_da_midia({"media_type": "VIDEO", "media_url": "https://cdn/v.mp4"}) == ""
    assert API.imagem_da_midia({"media_type": "IMAGE", "media_url": "http://inseguro/x.jpg"}) == "" and API.imagem_da_midia({}) == ""


# ------------------------------------------------------------------ chamadas (rede falsa)
def test_chamadas_da_api_e_erros_sem_vazar_token():
    async def c():
        rede = RedeFalsa({
            "oauth/access_token": (200, {"data": [{"access_token": "CURTO", "user_id": "77"}]}),
            "graph.instagram.com/access_token": (200, {"access_token": "LONGO", "expires_in": 5000000}),
            "refresh_access_token": (200, {"access_token": "NOVO", "expires_in": 5100000}),
            "v21.0/me": (200, {"user_id": "77", "username": "fulano", "account_type": "BUSINESS"}),
            "/77/media": (200, {"data": [{"id": "9", "media_type": "IMAGE"}], "paging": {}}),
        })
        assert await API.trocar_codigo(rede, "APP", "SEGREDO", "https://x/cb", "COD#_") == ("CURTO", "77")
        assert rede.chamadas[0][1]["code"] == "COD" and rede.chamadas[0][1]["grant_type"] == "authorization_code"
        assert await API.token_longo(rede, "SEGREDO", "CURTO") == ("LONGO", 5000000)
        assert await API.renovar(rede, "LONGO") == ("NOVO", 5100000)
        assert (await API.perfil(rede, "LONGO"))["usuario"] == "fulano"
        assert (await API.midias(rede, "LONGO", "77", 99))[0]["id"] == "9" and rede.chamadas[-1][1]["limit"] == "25"
        ruim = RedeFalsa({"access_token": (400, {"error": {"message": "Invalid token SEGREDO-AQUI", "code": 190}})})
        with pytest.raises(API.ErroInstagram) as e:
            await API.token_longo(ruim, "SEGREDO", "CURTO")
        assert e.value.expirado and e.value.status == 400
        sem = RedeFalsa({})
        with pytest.raises(API.ErroInstagram):
            await API.midias(sem, "T", "77")

    rodar(c)


# ------------------------------------------------------------------ banco
def test_estado_do_login_vale_uma_vez(tmp_path):
    async def c():
        b = Banco(str(tmp_path / "t.db"))
        await b.conectar()
        try:
            await b.insta_oauth_criar("est1", G, U)
            assert await b.insta_oauth_ler("est1") == (G, U) and await b.insta_oauth_ler("est1") == (G, U)  # ler não gasta
            assert await b.insta_oauth_consumir("est1") == (G, U)
            assert await b.insta_oauth_consumir("est1") is None and await b.insta_oauth_ler("est1") is None  # uso único
            assert await b.insta_oauth_ler("nao-existe") is None
            await b.insta_oauth_criar("velho", G, U)
            assert await b.insta_oauth_consumir("velho", validade_s=-1) is None  # venceu
        finally:
            await b.fechar()

    rodar(c)


def test_conectar_conta_aprova_o_vinculo_e_protege_o_arroba(tmp_path):
    async def c():
        b = Banco(str(tmp_path / "t.db"))
        await b.conectar()
        try:
            assert await b.insta_conta_conectar(G, U, "77", "fulano", "BUSINESS", "cifrado1", AGORA + 100, AGORA) == "ok"
            assert await b.insta_usuario(G, U) == "fulano"  # o login oficial já vale como aprovação
            conta = await b.insta_conta(G, U)
            assert conta is not None and conta["auto"] == 1 and conta["ultimo_ts"] == AGORA and conta["falhas"] == 0
            assert await b.insta_conta_conectar(G, V, "77", "fulano", "BUSINESS", "x", AGORA + 100, AGORA) == "ig_em_uso"  # a mesma conta do Instagram em outra pessoa
            assert await b.insta_conta_conectar(G, V, "88", "fulano", "BUSINESS", "x", AGORA + 100, AGORA) == "em_uso"  # o mesmo @ aprovado de outra pessoa
            assert await b.insta_conta_conectar(G, V, "88", "outro", "CREATOR", "x", AGORA + 100, AGORA) == "ok"
            assert await b.insta_conta_conectar(G, U, "77", "fulano", "BUSINESS", "cifrado2", AGORA + 200, AGORA + 5) == "ok"  # reconectar a própria conta
            assert (await b.insta_conta(G, U))["token"] == "cifrado2"  # type: ignore[index]
            assert [c_["user_id"] for c_ in await b.insta_contas_para_olhar()].count(U) == 1
            assert await b.insta_conta_auto(G, U, False) is True and U not in [c_["user_id"] for c_ in await b.insta_contas_para_olhar()]
            assert await b.insta_conta_desconectar(G, U) is True and await b.insta_conta(G, U) is None
            assert await b.insta_usuario(G, U) == "fulano"  # o vínculo fica: ainda dá para postar pelo Discord
        finally:
            await b.fechar()

    rodar(c)


def test_falhas_pausam_a_conta_e_midia_nao_repete(tmp_path):
    async def c():
        b = Banco(str(tmp_path / "t.db"))
        await b.conectar()
        try:
            await b.insta_conta_conectar(G, U, "77", "fulano", "BUSINESS", "t", AGORA + 100, AGORA)
            assert await b.insta_conta_falhou(G, U, "erro 1") == 1 and await b.insta_conta_falhou(G, U, "erro 2") == 2
            await b.insta_conta_ultimo(G, U, AGORA + 50)  # deu certo: zera as falhas
            assert (await b.insta_conta(G, U))["falhas"] == 0 and (await b.insta_conta(G, U))["ultimo_ts"] == AGORA + 50  # type: ignore[index]
            await b.insta_conta_ultimo(G, U, AGORA)  # o marco nunca anda para trás
            assert (await b.insta_conta(G, U))["ultimo_ts"] == AGORA + 50  # type: ignore[index]
            assert await b.insta_conta_falhou(G, U, "token vencido", definitiva=True) == 3  # vencido/revogado: pausa na hora
            assert await b.insta_contas_para_olhar() == []
            p1 = await b.insta_post_criar(G, U, "fulano", "oi", "", "IGMEDIA1")
            assert await b.insta_midias_ja_postadas(G, ["IGMEDIA1", "IGMEDIA2"]) == {"IGMEDIA1"}
            import sqlite3

            with pytest.raises(sqlite3.IntegrityError):
                await b.insta_post_criar(G, U, "fulano", "oi", "", "IGMEDIA1")  # a mesma mídia nunca duas vezes
            assert await b.insta_post_criar(2, U, "fulano", "oi", "", "IGMEDIA1") > 0 and p1 > 0  # outro servidor é outro mundo
            assert await b.insta_post_criar(G, U, "fulano", "manual", "") > 0 and await b.insta_post_criar(G, U, "fulano", "manual 2", "") > 0  # manuais não têm id de mídia
        finally:
            await b.fechar()

    rodar(c)


# ------------------------------------------------------------------ o fluxo no cog (rede e Discord falsos)
@pytest.fixture
def ambiente(monkeypatch):
    monkeypatch.setenv("INSTAGRAM_APP_ID", "APP")
    monkeypatch.setenv("INSTAGRAM_APP_SECRET", "SEGREDO")
    monkeypatch.setenv("KIZA_COFRE_CHAVE", Fernet.generate_key().decode())
    monkeypatch.setenv("PAINEL_URL", "https://bot.exemplo")


def _cog(banco, rede, canal=None, membro=None):
    guild = MagicMock()
    guild.id = G
    guild.get_member.return_value = membro
    guild.me = MagicMock()
    bot = SimpleNamespace(banco=banco, get_guild=lambda gid: guild, guilds=[guild])
    cog = ig.Instagram.__new__(ig.Instagram)
    cog.bot = bot
    cog.http = rede
    cog._avisou_parou = set()
    return cog, guild


def test_conectar_conta_de_ponta_a_ponta(tmp_path, ambiente, monkeypatch):
    async def c():
        b = Banco(str(tmp_path / "t.db"))
        await b.conectar()
        try:
            canal = MagicMock(mention="#instagram")
            monkeypatch.setattr(ig, "canal_da_funcao", AsyncMock(return_value=canal))
            ok_rede = RedeFalsa({
                "oauth/access_token": (200, {"data": [{"access_token": "CURTO", "user_id": "77"}]}),
                "graph.instagram.com/access_token": (200, {"access_token": "LONGO", "expires_in": 5000000}),
                "v21.0/me": (200, {"user_id": "77", "username": "Fulano", "account_type": "BUSINESS"}),
                "/77/media": (200, {"data": [{"id": "1", "timestamp": "2026-01-01T00:00:00+0000"}]}),
            })
            cog, _g = _cog(b, ok_rede)
            ok, msg = await cog.conectar_conta(G, U, "COD#_")
            assert ok and "fulano" in msg and "#instagram" in msg
            conta = await b.insta_conta(G, U)
            assert conta is not None and conta["token"] not in ("LONGO", "") and "LONGO" not in conta["token"]  # cifrado no banco
            from utils import cofre

            assert cofre.decifrar(conta["token"]) == "LONGO"
            assert conta["ultimo_ts"] >= int(time.time()) - 5  # o que já existia não será repostado
            assert await b.insta_usuario(G, U) == "fulano"
            pessoal = RedeFalsa({
                "oauth/access_token": (200, {"access_token": "C", "user_id": "5"}),
                "graph.instagram.com/access_token": (200, {"access_token": "L", "expires_in": 5000000}),
                "v21.0/me": (200, {"user_id": "5", "username": "pessoal", "account_type": "PERSONAL"}),
            })
            cog2, _ = _cog(b, pessoal)
            ok, msg = await cog2.conectar_conta(G, V, "x")
            assert not ok and "pessoal" in msg.lower() and await b.insta_conta(G, V) is None
            ruim = RedeFalsa({"oauth/access_token": (400, {"error_message": "Invalid authorization code"})})
            cog3, _ = _cog(b, ruim)
            ok, msg = await cog3.conectar_conta(G, V, "x")
            assert not ok and "Não consegui conectar" in msg
        finally:
            await b.fechar()

    rodar(c)


def test_olhar_reposta_so_o_novo_e_pausa_quando_o_acesso_morre(tmp_path, ambiente, monkeypatch):
    async def c():
        from utils import cofre

        b = Banco(str(tmp_path / "t.db"))
        await b.conectar()
        try:
            marco = API.timestamp_s("2026-11-26T12:00:00+0000")
            await b.insta_conta_conectar(G, U, "77", "fulano", "BUSINESS", cofre.cifrar("LONGO"), int(time.time()) + 10_000_000, marco)
            membro = MagicMock(spec=discord.Member)
            membro.id = U
            membro.mention = "<@10>"
            membro.display_avatar.url = "https://cdn/avatar.png"
            canal = MagicMock()
            canal.id = 555
            canal.permissions_for.return_value = SimpleNamespace(send_messages=True, attach_files=True)
            canal.send = AsyncMock(return_value=SimpleNamespace(id=999))
            monkeypatch.setattr(ig, "canal_da_funcao", AsyncMock(return_value=canal))
            rede = RedeFalsa({"/77/media": (200, {"data": [
                {"id": "novo", "media_type": "IMAGE", "media_url": "https://cdn/x.jpg", "caption": "meu post @everyone", "permalink": "https://www.instagram.com/p/AB/", "timestamp": "2026-11-26T13:00:00+0000"},
                {"id": "velho", "media_type": "IMAGE", "media_url": "https://cdn/y.jpg", "timestamp": "2026-11-26T11:00:00+0000"},
            ]})})
            cog, _g = _cog(b, rede, canal, membro)
            conta = await b.insta_conta(G, U)
            await cog.olhar_conta(conta)
            assert canal.send.await_count == 1  # só o novo
            e = canal.send.await_args.kwargs["embed"]
            assert "everyone" not in (e.description or "") and "Abrir" in e.fields[1].value
            assert canal.send.await_args.kwargs["file"] is not discord.utils.MISSING  # a imagem foi baixada e anexada (não depende do link do Instagram)
            assert await b.insta_midias_ja_postadas(G, ["novo", "velho"]) == {"novo"}
            await cog.olhar_conta(await b.insta_conta(G, U))
            assert canal.send.await_count == 1  # rodar de novo não repete
            assert (await b.insta_conta(G, U))["ultimo_ts"] == API.timestamp_s("2026-11-26T13:00:00+0000")  # type: ignore[index]
            # o Instagram diz que o acesso morreu: pausa na hora e avisa a pessoa uma vez
            morto = RedeFalsa({"/77/media": (400, {"error": {"message": "Error validating access token", "code": 190}})})
            cog2, _ = _cog(b, morto, canal, membro)
            membro.send = AsyncMock()
            await cog2.olhar_conta(await b.insta_conta(G, U))
            await cog2.olhar_conta(await b.insta_conta(G, U))
            assert (await b.insta_conta(G, U))["falhas"] == 3 and membro.send.await_count == 1  # type: ignore[index]
        finally:
            await b.fechar()

    rodar(c)


# ------------------------------------------------------------------ rotas web (entrar e voltar do Instagram)
def test_rotas_do_login(tmp_path, ambiente):
    from aiohttp import web
    from aiohttp.test_utils import TestClient, TestServer

    from site_api import instagram as site_ig

    async def c():
        b = Banco(str(tmp_path / "t.db"))
        await b.conectar()
        try:
            feito = {}

            class CogFalso:
                async def conectar_conta(self, guild_id, user_id, codigo):
                    feito["args"] = (guild_id, user_id, codigo)
                    return True, "✅ Instagram **@fulano** conectado!"

            bot = SimpleNamespace(banco=b, get_cog=lambda nome: CogFalso(), get_guild=lambda gid: None)
            app = web.Application()
            site_ig.registrar(app, bot)
            async with TestClient(TestServer(app)) as cli:
                r = await cli.get("/instagram/entrar?s=nao-existe", allow_redirects=False)
                assert r.status == 400 and "não vale mais" in await r.text()
                await b.insta_oauth_criar("est-ok", G, U)
                r = await cli.get("/instagram/entrar?s=est-ok", allow_redirects=False)
                assert r.status == 302 and r.headers["Location"].startswith("https://www.instagram.com/oauth/authorize?") and "state=est-ok" in r.headers["Location"]
                assert "client_id=APP" in r.headers["Location"] and "bot.exemplo" in r.headers["Location"]
                r = await cli.get("/instagram/callback?state=est-ok&code=AQD123%23_")  # volta do Instagram
                assert r.status == 200 and "conectado" in (await r.text()).lower() and feito["args"][:2] == (G, U) and feito["args"][2].startswith("AQD123")
                assert "<script" not in await r.text()
                r = await cli.get("/instagram/callback?state=est-ok&code=outra")  # o mesmo state não vale duas vezes
                assert r.status == 400
                await b.insta_oauth_criar("est-cancel", G, U)
                r = await cli.get("/instagram/callback?state=est-cancel&error=access_denied&error_reason=user_denied")
                assert r.status == 200 and "cancelou" in (await r.text()).lower() and await b.insta_oauth_ler("est-cancel") is None
                await b.insta_oauth_criar("est-xss", G, U)
                r = await cli.get("/instagram/callback?state=est-xss&code=x")
                assert r.status == 200
        finally:
            await b.fechar()

    rodar(c)
