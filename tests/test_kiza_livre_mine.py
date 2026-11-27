"""Kiza liberada para quem não é Kitsune (pelos provedores gratuitos) e @kiza no chat do Minecraft (a resposta aparece no jogo e no Discord)."""
import asyncio
from types import SimpleNamespace
from unittest.mock import MagicMock

import discord

from cerebro import provedores as P
from cogs.cerebro import Cerebro
from tests.test_ponte_minecraft import AUTH, G, MembroFalso, montar, rodar, vincular

ENV = {"GOOGLE_API_KEY": "AIzaFAKE"}


def roteador(texto="oi, tudo bem?", pedidos=None):
    async def postar(url, cab, corpo):
        if pedidos is not None:
            pedidos.append(corpo["messages"])
        return 200, {}, {"choices": [{"message": {"content": texto}}], "usage": {}}

    return P.Roteador(P.montar_cadeia(ENV), ENV, postar=postar)


# ------------------------------------------------------------------ Discord: quem não é Kitsune
def test_so_gratis_nao_chama_a_anthropic(monkeypatch):
    c = Cerebro(SimpleNamespace(banco=None, guilds=[]))
    c._rot = roteador("oi!")

    async def anthropic_proibida(*a, **k):
        raise AssertionError("a Anthropic (paga) não pode ser usada por quem não é Kitsune")

    monkeypatch.setattr(c, "_chamar_anthropic", anthropic_proibida)
    assert asyncio.run(c._chamar_api("S", "oi", so_gratis=True)) == "oi!"
    assert c.metricas["via_google"] == 1


def test_nao_kitsune_conversa_pelos_provedores_gratuitos(monkeypatch):
    c = Cerebro(SimpleNamespace(banco=None, guilds=[]))
    c._rot = roteador()
    visto = {}

    async def verdade(*a, **k):
        return True

    async def direta(*a, **k):
        return "direta"

    async def nao(*a, **k):
        return False

    async def conversar(mensagem, tipo, gratis=False):
        visto["gratis"] = gratis

    monkeypatch.setattr(c, "ativo", verdade)
    monkeypatch.setattr(c, "_foi_chamada", direta)
    monkeypatch.setattr(c, "pode_conversar", nao)  # não é Kitsune
    monkeypatch.setattr(c, "_dentro_do_limite", verdade)
    monkeypatch.setattr(c, "_conversar", conversar)
    msg = MagicMock()
    msg.guild = SimpleNamespace(id=1)
    msg.author = MagicMock(spec=discord.Member)
    msg.author.bot = False
    msg.author.id = 5
    msg.content = "kiza oi"
    msg.channel = SimpleNamespace(id=9)
    msg.clean_content = "kiza oi"
    asyncio.run(c.on_message(msg))
    assert visto == {"gratis": True}


def test_sem_provedor_gratuito_o_nao_kitsune_continua_com_a_frase_pronta(monkeypatch):
    monkeypatch.setattr("config.CEREBRO_API_KEY", "x")  # só a Anthropic configurada
    monkeypatch.setenv("ANTHROPIC_API_KEY", "x")
    for v in ("GOOGLE_API_KEY", "NVIDIA_API_KEY", "GROQ_API_KEY", "OPENROUTER_API_KEY", "VERCEL_AI_GATEWAY_KEY"):
        monkeypatch.delenv(v, raising=False)
    c = Cerebro(SimpleNamespace(banco=None, guilds=[]))
    assert c._roteador() is None  # sem cadeia: o cog cai em _nao_kitsune (frase pronta e aviso), como sempre foi


# ------------------------------------------------------------------ Minecraft: @kiza no chat do jogo
def test_responder_no_jogo_e_curto_usa_a_memoria_e_o_plano_gratis(tmp_path):
    from database import Banco

    async def c():
        b = Banco(str(tmp_path / "j.db"))
        await b.conectar()
        try:
            pedidos = []
            cog = Cerebro(SimpleNamespace(banco=b, guilds=[]))
            cog._rot = roteador("claro que sim, é só abrir o menu\nboa sorte ai!" + chr(10) + "#lembrar: joga no celular", pedidos)
            await b.lembrar_cerebro(G, 42, "tem um gato chamado Pipoca")
            guild = SimpleNamespace(id=G, name="VULPUS")
            baloes = await cog.responder_no_jogo(guild, 42, "Raposa", "@Kiza como abro o menu?", kitsune=False)
            assert baloes == ["claro que sim, é só abrir o menu", "boa sorte ai!"]  # 2 balões curtos, sem a linha #lembrar
            usuario = pedidos[0][1]["content"]
            assert "CHAT DO MINECRAFT" in usuario and "tem um gato chamado Pipoca" in usuario and "como abro o menu?" in usuario and "@Kiza" not in usuario
            assert await b.memorias_cerebro(G, 42) == ["tem um gato chamado Pipoca", "joga no celular"]
        finally:
            await b.fechar()

    asyncio.run(c())


def test_arroba_kiza_no_chat_do_jogo_responde_no_jogo_e_no_discord(tmp_path):
    async def cenario():
        membro = MembroFalso(111, "Ana")
        banco, ponte, cliente, canais = await montar(tmp_path, [membro])
        try:
            cog = Cerebro(SimpleNamespace(banco=banco, guilds=[]))
            cog._rot = roteador("oi, Raposa! o menu abre com o item do inventário")

            async def ativo(_gid):
                return True

            cog.ativo = ativo  # type: ignore[method-assign]
            ponte.bot.get_cog = lambda nome: cog if nome == "Cerebro" else None
            ponte.bot.loop = asyncio.get_running_loop()
            await vincular(banco, cliente, 111)
            r = await cliente.post("/mc/eventos", json={"eventos": [{"t": "msg", "nome": "Raposa", "texto": "@Kiza como abro o menu?"}]}, headers=AUTH)
            assert r.status == 200
            for _ in range(50):  # a resposta da Kiza sai em segundo plano
                await asyncio.sleep(0.05)
                if any("o menu abre" in (t or "") for t in canais["mc_chat"].textos):
                    break
            discord_texto = [t for t in canais["mc_chat"].textos if "o menu abre" in t]
            assert discord_texto and not discord_texto[0].startswith("🦊") and "Kiza:" not in discord_texto[0]  # sai como se fosse ela falando, sem prefixo
            fila = await banco.mc_chat_desde(G, -1, 10)  # o que o jogo vai buscar
            fila = await banco.mc_chat_desde(G, 0, 10)
            assert any(m["nome"] == "Kiza" and "o menu abre" in m["texto"] for m in fila)
            # sem @kiza nada acontece; e a mesma pessoa tem espera entre chamadas
            antes = len(canais["mc_chat"].textos)
            await cliente.post("/mc/eventos", json={"eventos": [{"t": "msg", "nome": "Raposa", "texto": "oi gente"}]}, headers=AUTH)
            await cliente.post("/mc/eventos", json={"eventos": [{"t": "msg", "nome": "Raposa", "texto": "@kiza de novo"}]}, headers=AUTH)
            await asyncio.sleep(0.3)
            assert sum("o menu abre" in x for x in canais["mc_chat"].textos) == 1  # cooldown de 12 s: a segunda chamada não gera resposta
        finally:
            await cliente.close()
            await banco.fechar()

    rodar(cenario)
