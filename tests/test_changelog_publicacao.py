"""Publicação do changelog no Discord: nenhuma versão pode travar as seguintes.

Regressão: os textos 1.34.0 a 1.37.0 falam das variáveis de mensagem (`{@user}`, `{guild.name}`, `{bump}`); o bot formatava com `str.format`, dava KeyError e a
publicação parava na 1.34.0, então NADA depois da 1.33.1 (nem o changelog do Minecraft, que vinha em seguida) chegava ao Discord."""
import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import discord

import config
import textos
from cogs import vitrine
from utils.helpers import formatar_seguro

VALORES = {"moeda": "Caudas", "sugestor": "<@&1>"}


def test_formatar_seguro_troca_so_o_que_conhece():
    assert formatar_seguro("ganhe {moeda}!", VALORES) == "ganhe Caudas!"
    assert formatar_seguro("use {@user}, {guild.name}, {bump} e {user}", VALORES) == "use {@user}, {guild.name}, {bump} e {user}"
    assert formatar_seguro("{moeda} e {sugestor} e {nada}", VALORES) == "Caudas e <@&1> e {nada}"
    assert formatar_seguro("sem chaves", VALORES) == "sem chaves"


def test_todo_changelog_do_bot_monta_e_cabe_no_embed():
    for versao, titulo, itens in textos.CHANGELOG:
        corpo = "\n".join(f"• {formatar_seguro(i, VALORES)}" for i in itens)
        assert len(corpo) <= 4096, versao
        assert len(textos.CHANGELOG_TITULO.format(versao=versao, titulo=titulo)) <= 256, versao
    assert textos.CHANGELOG[0][0] == config.VERSAO


def test_publica_todas_as_versoes_e_todas_as_do_minecraft(monkeypatch):
    postados = []

    async def publicar(bot, guild, canal, chave, **kw):
        postados.append((chave, kw["embeds"][0].description or ""))
        return MagicMock()

    canal = MagicMock(spec=discord.TextChannel)
    canal.id = 1
    canal.mention = "#changelog"
    monkeypatch.setattr(vitrine, "publicar_ou_editar", publicar)
    monkeypatch.setattr(vitrine, "canal_da_funcao", AsyncMock(return_value=canal))
    monkeypatch.setattr(vitrine, "marcar_ping", AsyncMock(return_value=(None, None)))
    cog = vitrine.Vitrine.__new__(vitrine.Vitrine)
    cog.bot = SimpleNamespace()
    ok, onde = asyncio.run(cog.publicar_changelog(SimpleNamespace(id=1)))
    assert ok, onde
    chaves = [c for c, _ in postados]
    for versao, _t, _i in textos.CHANGELOG:
        assert f"changelog_{versao}" in chaves, f"a versão {versao} do bot não foi publicada"
    for chave, _t, _x in textos.CHANGELOG_MC:
        assert f"changelog_{chave}" in chaves, f"a novidade {chave} do Minecraft não foi publicada"
    corpo_137 = dict(postados)["changelog_1.37.0"]
    assert "{guild.name}" in corpo_137 and "{bump}" in corpo_137  # as variáveis que o texto explica aparecem como estão
    # a mais nova de cada canal vem por último (fica embaixo)
    assert chaves.index(f"changelog_{textos.CHANGELOG[0][0]}") > chaves.index("changelog_1.33.1")
    assert chaves[-1] == f"changelog_{textos.CHANGELOG_MC[0][0]}"


def test_uma_versao_com_erro_nao_trava_as_outras(monkeypatch):
    postados = []

    async def publicar(bot, guild, canal, chave, **kw):
        postados.append(chave)
        return MagicMock()

    canal = MagicMock(spec=discord.TextChannel)
    canal.id = 1
    canal.mention = "#changelog"
    monkeypatch.setattr(vitrine, "publicar_ou_editar", publicar)
    monkeypatch.setattr(vitrine, "canal_da_funcao", AsyncMock(return_value=canal))
    monkeypatch.setattr(vitrine, "marcar_ping", AsyncMock(return_value=(None, None)))
    original = vitrine.formatar_seguro

    def quebra(texto, valores):
        if "Bump reminder" in texto:
            raise RuntimeError("texto ruim de propósito")
        return original(texto, valores)

    monkeypatch.setattr(vitrine, "formatar_seguro", quebra)
    cog = vitrine.Vitrine.__new__(vitrine.Vitrine)
    cog.bot = SimpleNamespace()
    ok, _ = asyncio.run(cog.publicar_changelog(SimpleNamespace(id=1)))
    assert ok
    assert f"changelog_{textos.CHANGELOG[0][0]}" in postados and f"changelog_{textos.CHANGELOG_MC[0][0]}" in postados  # o resto saiu mesmo assim
