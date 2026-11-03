"""Ban unificado Discord <-> Minecraft: o "ban" do jogo é um kick repetido contra a lista única (fonte da verdade: o bot)."""
import asyncio
import json
import os
import tempfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import discord

from cogs import moderacao
from cogs_minecraft.ponte import Ponte, validar_evento
from database import Banco

G, U, STAFF = 1, 10, 99
RAIZ = Path(__file__).resolve().parent.parent


def com_banco(corpo):
    async def c():
        with tempfile.TemporaryDirectory() as d:
            b = Banco(os.path.join(d, "t.db"))
            await b.conectar()
            try:
                await corpo(b)
            finally:
                await b.fechar()

    asyncio.run(c())


def guild_falso(membro=None):
    g = MagicMock(spec=discord.Guild)
    g.id = G
    g.owner_id = 1234
    g.get_member = lambda i: membro if membro is not None and membro.id == i else None
    g.get_role = lambda i: None
    g.ban = AsyncMock()
    g.unban = AsyncMock()
    return g


def bot_falso(b):
    return SimpleNamespace(banco=b, user=SimpleNamespace(id=777), get_guild=lambda i: None)


def test_registrar_nao_duplica_e_completa_identidade():
    async def corpo(b):
        i1, novo = await b.ban_registrar(G, mc_nome="Toxeque", motivo="x", origem="jogo")
        assert novo
        i2, novo2 = await b.ban_registrar(G, user_id=U, mc_id="abc", mc_nome="toxeque", motivo="y", origem="discord")
        assert i1 == i2 and not novo2
        linha = await b.ban_ativo_de(G, user_id=U)
        assert linha["mc_id"] == "abc" and linha["user_id"] == U
        assert len(await b.ban_ativos(G)) == 1

    com_banco(corpo)


def test_ban_so_por_nick_vai_para_a_lista_do_jogo_e_so_discord_nao_vai():
    async def corpo(b):
        await b.ban_registrar(G, mc_nome="Sem Discord", motivo="m", origem="jogo")
        await b.ban_registrar(G, user_id=U, motivo="so discord", origem="discord")
        lista = await b.ban_lista_jogo(G)
        assert [x["n"] for x in lista] == ["sem discord"]

    com_banco(corpo)


def test_desbanir_marca_historico_e_some_da_lista():
    async def corpo(b):
        i, _ = await b.ban_registrar(G, mc_nome="Fulano", motivo="m", origem="jogo")
        assert await b.ban_desbanir(i, "staff", "perdoado", "jogo") is True
        assert await b.ban_desbanir(i, "staff", "de novo", "jogo") is False  # repetir é inofensivo
        assert await b.ban_lista_jogo(G) == []
        linha = await b._um("SELECT * FROM banimentos WHERE id = ?", (i,))
        assert linha["ativo"] == 0 and linha["desbanido_por"] == "staff"  # a linha fica, nada é apagado

    com_banco(corpo)


def test_ban_pelo_jogo_sem_vinculo_so_entra_na_lista():
    async def corpo(b):
        bot = bot_falso(b)
        g = guild_falso()
        with patch.object(moderacao, "registrar_caso", AsyncMock(return_value=5)):
            r = await moderacao.ban_pelo_jogo(bot, g, nick="Toxeque", motivo="hack", por_nome="Luiz")
            assert r["estado"] == "banido" and r["discord"] == "sem_vinculo"
            g.ban.assert_not_called()
            r2 = await moderacao.ban_pelo_jogo(bot, g, nick="toxeque", motivo="hack", por_nome="Luiz")
            assert r2["estado"] == "ja_banido"  # operação duplicada (o jogo repete até receber o aceite)

    com_banco(corpo)


def test_ban_pelo_jogo_com_vinculo_bane_o_discord_e_desban_nos_dois_lados():
    async def corpo(b):
        await b._exec(
            "INSERT INTO mc_vinculos (guild_id, user_id, mc_id, mc_nome, mc_nome_norm, vinculado_em, visto_em) VALUES (?, ?, ?, ?, ?, 1, 1)",
            (G, U, "id-1", "Toxeque", "toxeque"),
        )
        bot = bot_falso(b)
        g = guild_falso()
        with patch.object(moderacao, "registrar_caso", AsyncMock(return_value=6)), patch.object(moderacao, "enviar_dm", AsyncMock()):
            r = await moderacao.ban_pelo_jogo(bot, g, nick="Toxeque", motivo="hack", por_nome="Luiz")
            assert r["discord"] == "banido"
            g.ban.assert_awaited_once()
            lista = await b.ban_lista_jogo(G)
            assert lista[0]["id"] == "id-1"  # o id estável da conta entra, não só o nick
            d = await moderacao.desbanir_unificado(bot, g, nick="Toxeque", por="Luiz", por_id=STAFF, motivo="ok", origem="jogo")
        assert d["estado"] == "desbanido" and d["discord"] is True and d["jogo"] is True
        assert await b.ban_lista_jogo(G) == []

    com_banco(corpo)


def test_desbanir_sem_ninguem_devolve_nada():
    async def corpo(b):
        with patch.object(moderacao, "registrar_caso", AsyncMock(return_value=1)):
            r = await moderacao.desbanir_unificado(bot_falso(b), guild_falso(), nick="Ninguem", por="x", por_id=1, motivo="m", origem="discord")
        assert r["estado"] == "nada"

    com_banco(corpo)


def test_validar_evento_ban_exige_chave_e_identidade():
    assert validar_evento({"t": "ban", "k": "abc", "nome": "Fulano", "motivo": "x"})["k"] == "abc"
    assert validar_evento({"t": "ban", "nome": "Fulano"}) is None  # sem chave de repetição
    assert validar_evento({"t": "desban", "k": "abc"}) is None  # sem identidade
    assert validar_evento({"t": "ban", "k": "abc", "nome": "F"})["motivo"]  # motivo padrão


def test_addon_limites_batem_com_o_servidor():
    js = (RAIZ / "addon" / "vulpus_bp" / "scripts" / "sistemas" / "banimento.js").read_text(encoding="utf-8")
    import re
    mj = int(re.search(r"MAX_LISTA = (\d+)", js).group(1))
    from database.banimentos import LIMITE_LISTA_JOGO
    assert LIMITE_LISTA_JOGO <= mj  # o servidor nunca manda mais do que o jogo guarda
    assert "ban_ok" in js and "player.id" in js and "normalizarNick" in js
    assert "ban" in json.dumps((RAIZ / "cogs_minecraft" / "embeds.py").read_text(encoding="utf-8"))


# ------------------------------------------------------------------ exílio: só o Minecraft + tag no Discord, temporário
def test_exilio_nao_bane_o_discord_poe_a_tag_e_expira_sozinho():
    async def corpo(b):
        await b._exec(
            "INSERT INTO mc_vinculos (guild_id, user_id, mc_id, mc_nome, mc_nome_norm, vinculado_em, visto_em) VALUES (?, ?, ?, ?, ?, 1, 1)",
            (G, U, "id-1", "Toxeque", "toxeque"),
        )
        cargo = MagicMock(spec=discord.Role)
        cargo.id = 555
        membro = SimpleNamespace(id=U, roles=[], add_roles=AsyncMock(), remove_roles=AsyncMock())
        g = guild_falso(membro)
        g.get_role = lambda i: cargo if i == 555 else None
        g.create_role = AsyncMock(return_value=cargo)
        bot = bot_falso(b)
        with patch.object(moderacao, "registrar_caso", AsyncMock(return_value=9)):
            r = await moderacao.ban_pelo_jogo(bot, g, nick="Toxeque", motivo="spam", por_nome="Luiz", tipo="exilio", duracao_s=3 * 86400)
            assert r["tipo"] == "exilio" and r["discord"] == "tag"
            g.ban.assert_not_called()  # NÃO é ban no Discord
            membro.add_roles.assert_awaited_once()
            lista = await b.ban_lista_jogo(G)
            assert lista[0]["id"] == "id-1" and lista[0]["ate"] > 0  # vale no jogo, com prazo
            # ainda dentro do prazo: nada vence
            assert await b.ban_vencidos() == []
            # o prazo passa
            await b._exec("UPDATE banimentos SET expira_em = 1 WHERE guild_id = ?", (G,))
            assert await b.ban_lista_jogo(G) == []  # some da lista do jogo na hora (nem precisa da rotina)
            venc = await b.ban_vencidos()
            assert len(venc) == 1
            membro.roles = [cargo]
            d = await moderacao.desbanir_unificado(bot, g, user_id=U, nick="Toxeque", por="Kiza", por_id=777, motivo="Prazo do exílio terminou", origem="sistema")
        assert d["estado"] == "desbanido" and d.get("exilio") is True
        membro.remove_roles.assert_awaited_once()
        g.unban.assert_not_called()
        assert await b.ban_vencidos() == []
        acoes = [r["acao"] for r in await b.auditoria_listar(G)]
        assert "exilio" in acoes and "fim_exilio" in acoes

    com_banco(corpo)


def test_exilio_sem_vinculo_vale_so_no_jogo_e_ban_comum_segue_permanente():
    async def corpo(b):
        g = guild_falso()
        with patch.object(moderacao, "registrar_caso", AsyncMock(return_value=1)):
            r = await moderacao.ban_pelo_jogo(bot_falso(b), g, nick="Fulano", motivo="m", tipo="exilio", duracao_s=3600)
            assert r["discord"] == "sem_vinculo"
        txt = moderacao.texto_do_ban_do_jogo(r)
        assert "exilado" in txt and "só no jogo" in txt
        await b.ban_registrar(G, mc_nome="Perm", motivo="m", origem="jogo")
        lista = {x["nome"]: x["ate"] for x in await b.ban_lista_jogo(G)}
        assert lista["Perm"] == 0 and lista["Fulano"] > 0

    com_banco(corpo)


def test_validar_evento_exilio_e_addon():
    ev = validar_evento({"t": "ban", "k": "a", "nome": "F", "tipo": "exilio", "dur": 3600})
    assert ev["tipo"] == "exilio" and ev["dur"] == 3600
    assert validar_evento({"t": "ban", "k": "a", "nome": "F", "dur": 999999999})["dur"] == 365 * 86400
    assert validar_evento({"t": "ban", "k": "a", "nome": "F"})["tipo"] == "ban"
    js = (RAIZ / "addon" / "vulpus_bp" / "scripts" / "sistemas" / "banimento.js").read_text(encoding="utf-8")
    assert 'nome: "exilio"' in js and "ate <= Date.now()" in js


def test_aviso_conta_so_validos_e_avisa_reincidencia():
    import textos
    from cogs.moderacao import AVISOS_EXILIO_PERMANENTE

    assert AVISOS_EXILIO_PERMANENTE == 3
    assert "exílio permanente" in textos.reincidencia_aviso(3, 3) and "/exilar" in textos.reincidencia_aviso(3, 3)

    async def corpo(b):
        for n in range(3):
            await b.criar_caso(G, "warn", U, STAFF, f"m{n}")
        assert await b.contar_avisos_ativos(G, U) == 3
        assert await b.desativar_aviso(G, 2) is True  # anulado: não conta mais
        assert await b.contar_avisos_ativos(G, U) == 2
        assert await b.desativar_aviso(G, 2) is False  # repetir não muda nada

    com_banco(corpo)
