"""Permissões granulares, honeypot, transparência e suspensão preventiva."""
import asyncio
import os
import tempfile
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import discord
import pytest

import config
from cogs import honeypot, moderacao, transparencia
from cogs.honeypot import DetectorSpam
from database import Banco
from utils import permissoes as perm

G, U = 1, 10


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


def membro(uid, roles, owner=False, nivel_admin=False):
    g = SimpleNamespace(id=G, owner_id=uid if owner else 999)
    return SimpleNamespace(id=uid, guild=g, roles=[SimpleNamespace(id=r) for r in roles], guild_permissions=SimpleNamespace(administrator=nivel_admin))


# ------------------------------------------------------------------ permissões
def test_catalogo_cobre_o_brief_e_padroes_batem_com_os_niveis():
    for chave in ("player.view", "player.manage", "punishment.warn", "punishment.exile", "punishment.ban", "punishment.revoke", "transparency.create",
                  "transparency.publish", "tickets.manage", "staff.manage", "clans.manage", "partnerships.manage", "logs.view", "security.manage", "settings.manage"):
        assert chave in perm.PERMISSOES
    assert perm.PERMISSOES["punishment.exile"][0] == config.NIVEL_STAFF
    assert perm.PERMISSOES["punishment.ban"][0] == config.NIVEL_ADMIN
    assert perm.PERMISSOES_APLICADAS <= set(perm.PERMISSOES)


def test_conceder_negar_dono_e_desconhecida():
    async def corpo(b):
        bot = SimpleNamespace(banco=b, user=SimpleNamespace(id=1))
        bot.banco.mapa_niveis = AsyncMock(return_value={100: config.NIVEL_STAFF, 200: config.NIVEL_HELPER})
        staff, helper, dono = membro(1, [100]), membro(2, [200]), membro(3, [], owner=True)
        with patch.object(perm, "ids_header", AsyncMock(return_value=(None, None))):
            # padrão por nível
            assert await perm.tem_permissao(bot, staff, "punishment.exile") is True
            assert await perm.tem_permissao(bot, helper, "punishment.exile") is False
            assert await perm.tem_permissao(bot, staff, "punishment.ban") is False  # Staff não bane por padrão
            # conceder a um cargo de Helper
            await b.perm_definir(G, 200, "punishment.exile", "conceder", "Dono")
            assert await perm.tem_permissao(bot, helper, "punishment.exile") is True
            # negar a um cargo de Staff
            await b.perm_definir(G, 100, "punishment.exile", "negar", "Dono")
            assert await perm.tem_permissao(bot, staff, "punishment.exile") is False
            # negar vence conceder quando a pessoa tem os dois cargos
            ambos = membro(4, [100, 200])
            assert await perm.tem_permissao(bot, ambos, "punishment.exile") is False
            # o Dono pode tudo, mesmo com cargo negado
            assert await perm.tem_permissao(bot, dono, "punishment.ban") is True
            # permissão que não existe nunca libera
            assert await perm.tem_permissao(bot, dono, "inventada.tudo") is False
            # limpar volta ao padrão
            assert await b.perm_limpar(G, 100, "punishment.exile") is True
            assert await perm.tem_permissao(bot, staff, "punishment.exile") is True

    com_banco(corpo)


def test_decorator_audita_acesso_negado_e_recusa_permissao_inexistente():
    with pytest.raises(ValueError):
        perm.exigir_permissao("nao.existe")

    async def corpo(b):
        bot = SimpleNamespace(banco=b, user=SimpleNamespace(id=1))
        bot.banco.mapa_niveis = AsyncMock(return_value={})

        async def comando(i):
            return None

        comando = perm.exigir_permissao("punishment.exile")(comando)
        predicado = comando.__discord_app_commands_checks__[0]
        m = MagicMock(spec=discord.Member)
        m.id, m.roles = 5, []
        m.guild = SimpleNamespace(id=G, owner_id=999)
        m.guild_permissions = SimpleNamespace(administrator=False)
        inter = SimpleNamespace(guild=SimpleNamespace(id=G), user=m, client=bot, command=SimpleNamespace(qualified_name="exilar"))
        with patch.object(perm, "ids_header", AsyncMock(return_value=(None, None))):
            with pytest.raises(perm.SemPermissao):
                await predicado(inter)
            regs = await b.auditoria_listar(G)
            assert regs[0]["acao"] == "acesso_negado" and regs[0]["resultado"] == "negado"  # a tentativa fica registrada
            await b.perm_definir(G, 77, "punishment.exile", "conceder", "Dono")
            m.roles = [SimpleNamespace(id=77)]
            assert await predicado(inter) is True

    com_banco(corpo)


# ------------------------------------------------------------------ honeypot
def test_detector_dispara_so_com_link_em_varios_canais_na_janela():
    d = DetectorSpam()
    txt = "ganhe nitro https://exemplo.xyz/abc"
    assert d.registrar(1, 10, txt, 1, agora=0) == []
    assert d.registrar(1, 11, txt, 2, agora=5) == []
    assert d.registrar(1, 12, txt, 3, agora=10) == []
    r = d.registrar(1, 13, txt, 4, agora=15)
    assert sorted(c for c, _ in r) == [10, 11, 12, 13] and len(r) == 4  # todas as cópias, para apagar
    # texto comum repetido (sem link nem menção geral) nunca dispara
    d2 = DetectorSpam()
    for i in range(10):
        assert d2.registrar(2, 20 + i, "bom dia pessoal, tudo bem com vocês?", i, agora=i) == []
    # fora da janela de 60 s não conta
    d3 = DetectorSpam()
    for i, t in enumerate([0, 30, 61, 100]):
        assert d3.registrar(3, 30 + i, txt, i, agora=t) == []
    # canais iguais repetidos não valem (precisam ser 4 canais DIFERENTES)
    d4 = DetectorSpam()
    for i in range(8):
        assert d4.registrar(4, 40, txt, i, agora=i) == []


def test_suspeito():
    assert honeypot.suspeito("@everyone olha isso") and honeypot.suspeito("entre em discord.gg/abc")
    assert not honeypot.suspeito("oi") and not honeypot.suspeito("conversa normal sem nada")


def msg_falsa(autor, canal_id, texto="oi", guild=None):
    m = MagicMock()
    m.guild = guild
    m.author = autor
    m.channel = SimpleNamespace(id=canal_id)
    m.content = texto
    m.id = 777
    return m


def autor_falso(uid=50, roles=()):
    a = MagicMock(spec=discord.Member)
    a.id = uid
    a.bot = False
    a.roles = list(roles)
    a.guild = SimpleNamespace(id=G, owner_id=999, name="VULPUS", get_channel=lambda i: None)
    a.guild_permissions = SimpleNamespace(administrator=False)
    a.send = AsyncMock()
    a.kick = AsyncMock()
    a.timeout = AsyncMock()
    a.mention = "<@50>"
    return a


def test_honeypot_expulsa_quem_escreve_no_isca_mas_poupa_a_equipe():
    async def corpo(b):
        bot = SimpleNamespace(banco=b, user=SimpleNamespace(id=1))
        bot.banco.mapa_niveis = AsyncMock(return_value={})
        cog = honeypot.Honeypot(bot)
        cog._canais[G] = (555, __import__("time").monotonic())
        with patch.object(honeypot, "enviar_log", AsyncMock()) as log, patch.object(perm, "ids_header", AsyncMock(return_value=(None, None))):
            a = autor_falso()
            await cog.on_message(msg_falsa(a, 555, guild=a.guild))
            a.kick.assert_awaited_once()
            a.send.assert_awaited_once()  # avisa a pessoa (pode ser conta invadida de alguém legítimo)
            assert "expulso" in (await b.auditoria_listar(G))[0]["depois"]
            log.assert_awaited_once()
            # outro canal qualquer: nada acontece
            c = autor_falso(51)
            await cog.on_message(msg_falsa(c, 556, guild=c.guild))
            c.kick.assert_not_called()
            # Administrador é imune
            adm = autor_falso(52)
            adm.guild_permissions = SimpleNamespace(administrator=True)
            await cog.on_message(msg_falsa(adm, 555, guild=adm.guild))
            adm.kick.assert_not_called()
            # bot é ignorado
            bt = autor_falso(53)
            bt.bot = True
            await cog.on_message(msg_falsa(bt, 555, guild=bt.guild))
            bt.kick.assert_not_called()

    com_banco(corpo)


def test_honeypot_sem_permissao_de_expulsar_cai_no_timeout():
    async def corpo(b):
        bot = SimpleNamespace(banco=b, user=SimpleNamespace(id=1))
        cog = honeypot.Honeypot(bot)
        a = autor_falso()
        a.kick = AsyncMock(side_effect=discord.Forbidden(MagicMock(status=403), "x"))
        with patch.object(honeypot, "enviar_log", AsyncMock()):
            await cog.agir(a, [], "honeypot", "teste")
        a.timeout.assert_awaited_once()
        assert "timeout" in (await b.auditoria_listar(G))[0]["depois"]

    com_banco(corpo)


# ------------------------------------------------------------------ transparência
def test_dado_privado_e_recusado():
    assert transparencia.dado_privado("o usuário 123456789012345678 fez isso")
    assert transparencia.dado_privado("contato fulano@exemplo.com")
    assert transparencia.dado_privado("ligue (11) 91234-5678")
    assert transparencia.dado_privado("Decisão tomada com base nas regras do Art. 8 após análise") is None


def test_transparencia_historico_de_revisoes_e_situacao():
    async def corpo(b):
        pid = await b.transp_criar(G, U, "explicacao", "Título", "ctx", "dec", "just", "")
        assert (await b.transp_obter(G, pid))["situacao"] == "publicada"
        r = await b.transp_revisar(G, pid, U, "edicao", "contexto", "ctx novo", "ajuste de redação")
        assert r["antes"] == "ctx"
        assert (await b.transp_obter(G, pid))["situacao"] == "editada"
        await b.transp_revisar(G, pid, U, "retificacao", "decisao", "dec corrigida", "informação errada")
        assert (await b.transp_obter(G, pid))["situacao"] == "retificada"
        await b.transp_revisar(G, pid, U, "edicao", "titulo", "Título 2", "x")
        assert (await b.transp_obter(G, pid))["situacao"] == "retificada"  # retificada não volta a "editada"
        revs = await b.transp_revisoes(pid)
        assert [x["tipo"] for x in revs] == ["edicao", "retificacao", "edicao"]
        assert revs[0]["antes"] == "contexto: ctx" and revs[0]["depois"] == "contexto: ctx novo"  # nada se perde
        assert await b.transp_revisar(G, 9999, U, "edicao", "titulo", "x", "y") is None
        with pytest.raises(ValueError):
            await b.transp_revisar(G, pid, U, "edicao", "autor_id", "1", "y")  # só campos de texto são editáveis

    com_banco(corpo)


# ------------------------------------------------------------------ suspensão preventiva
def test_suspensao_preventiva_e_exilio_com_prazo_sem_culpa():
    async def corpo(b):
        g = MagicMock(spec=discord.Guild)
        g.id = G
        g.get_member = lambda i: None
        bot = SimpleNamespace(banco=b, user=SimpleNamespace(id=777))
        with patch.object(moderacao, "registrar_caso", AsyncMock(return_value=4)) as rc:
            r = await moderacao.ban_pelo_jogo(bot, g, nick="Investigado", motivo="apuração de denúncia", por_nome="Luiz", tipo="exilio", duracao_s=2 * 86400, preventiva=True)
            assert rc.await_args.args[2] == "suspensao"  # o caso nasce como suspensão, não como punição
        assert r["preventiva"] is True
        txt = moderacao.texto_do_ban_do_jogo(r)
        assert "não é declaração de culpa" in txt and "/reavaliar" in txt
        linha = await b.ban_ativo_de(G, nome="Investigado")
        assert linha["preventiva"] == 1 and linha["tipo"] == "exilio" and linha["expira_em"] > 0
        acoes = [x["acao"] for x in await b.auditoria_listar(G)]
        assert "suspensao_preventiva" in acoes

    com_banco(corpo)


def test_cogs_novos_estao_registrados_e_comandos_usam_permissao_granular():
    for c in ("permissoes_adm", "transparencia", "honeypot"):  # central_adm saiu da Kiza (administração geral é da Solaris)
        assert c in config.COGS_PADRAO
    from pathlib import Path

    fonte = (Path(__file__).resolve().parent.parent / "cogs" / "moderacao.py").read_text(encoding="utf-8")
    assert '@exigir_permissao("punishment.exile")' in fonte and '@exigir_permissao("punishment.suspend")' in fonte
    assert "7 * 86400" in fonte  # suspensão preventiva tem teto de 7 dias


# ------------------------------------------------------------------ tudo no painel do /setup
def test_setup_tem_canais_cargo_exilado_e_secao_de_permissoes():
    from cogs import configuracao

    assert "honeypot" in config.CANAIS_CONFIG and "transparencia" in config.CANAIS_CONFIG
    assert "exilado" in config.CARGOS_BASE
    assert "permissoes" in configuracao.SECOES and configuracao.SECAO_CLASSES["permissoes"] is configuracao.SecaoPermissoes
    blocos = config.blocos_de_canais()
    assert all(len(b) <= 25 for b in blocos)  # o Discord só aceita 25 opções por menu

    async def corpo(b):
        await b.perm_definir(G, 77, "punishment.exile", "conceder", "Dono")
        cog = SimpleNamespace(bot=SimpleNamespace(banco=b))
        guild = SimpleNamespace(id=G, owner_id=1)
        v = configuracao.SecaoPermissoes(cog, 1, guild)
        v.chave = "punishment.exile"
        v.cargo_id = 77
        e = await v.construir_embed()
        assert "punishment.exile" in e.description and "conceder" in e.fields[0].value and "<@&77>" in e.fields[1].value

    com_banco(corpo)


def test_honeypot_le_o_canal_do_setup_com_validade_curta():
    async def corpo(b):
        bot = SimpleNamespace(banco=b, get_channel=lambda i: None)
        cog = honeypot.Honeypot(bot)
        assert await cog._canal_isca(G) == 0
        await b.set_config(G, "canal_honeypot", "555")  # o /setup grava a mesma chave
        assert await cog._canal_isca(G) == 0  # ainda dentro dos 60 s da leitura anterior
        cog._canais[G] = (0, -1e9)  # passou a validade
        assert await cog._canal_isca(G) == 555

    com_banco(corpo)
