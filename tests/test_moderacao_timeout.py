"""Moderação do Discord: /timeout, /mutar, /silenciar, /remover-timeout, /kick e /limpar (uma implementação só), regras de quem pode agir sobre quem,
erros do Discord explicados por código, permissões granulares, botões dos painéis e diagnóstico de cargos. Tudo com banco real e membros falsos."""
import asyncio
import json
import os
import tempfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import aiohttp
import discord

import config
import textos
from cogs import moderacao, painel_equipe
from database import Banco
from utils import moderacao_regras as regras
from utils.helpers import parse_duracao
from utils.permissoes import PERMISSOES, PERMISSOES_APLICADAS, SemPermissao, tem_permissao

G, DONO, KIZA = 1, 100, 5
R_HELPER, R_STAFF, R_ADMIN, R_HEADER, R_BOOSTER, R_ACIMA, R_KIZA = 10, 20, 30, 21, 40, 60, 99
POS = {R_HELPER: 20, R_STAFF: 30, R_HEADER: 25, R_ADMIN: 40, R_BOOSTER: 35, R_ACIMA: 60, R_KIZA: 50}


def rodar(corpo):
    async def c():
        with tempfile.TemporaryDirectory() as d:
            b = Banco(os.path.join(d, "t.db"))
            await b.conectar()
            try:
                await b.definir_cargos_nivel(G, 1, [R_HELPER])
                await b.definir_cargos_nivel(G, 2, [R_STAFF])
                await b.definir_cargos_nivel(G, 3, [R_ADMIN])
                await b.set_config(G, "cargo_header_staff", str(R_HEADER))
                await corpo(b)
            finally:
                await b.fechar()

    asyncio.run(c())


# ------------------------------------------------------------------ fakes
class Cargo:
    def __init__(self, rid: int, pos: int, nome: str = "") -> None:
        self.id, self.position, self.name = rid, pos, nome or f"cargo{rid}"

    def __ge__(self, o: "Cargo") -> bool:
        return self.position >= o.position

    def __gt__(self, o: "Cargo") -> bool:
        return self.position > o.position

    def __lt__(self, o: "Cargo") -> bool:
        return self.position < o.position

    def __le__(self, o: "Cargo") -> bool:
        return self.position <= o.position


def cargo(rid: int) -> Cargo:
    return Cargo(rid, POS[rid])


class Membro:
    def __init__(self, uid: int, *rids: int, admin: bool = False, em_timeout: bool = False) -> None:
        self.id, self.roles = uid, [Cargo(0, 0, "@everyone"), *[cargo(r) for r in rids]]
        self.guild = None
        self.guild_permissions = SimpleNamespace(administrator=admin)
        self.name, self.display_name, self.global_name, self.bot = f"u{uid}", f"U{uid}", None, False
        self._em_timeout = em_timeout
        self.timeout, self.kick = AsyncMock(), AsyncMock()

    @property
    def top_role(self) -> Cargo:
        return max(self.roles, key=lambda r: r.position)

    @property
    def mention(self) -> str:
        return f"<@{self.id}>"

    def is_timed_out(self) -> bool:
        return self._em_timeout

    def __str__(self) -> str:
        return f"u{self.id}"


def guild_falso(*membros: Membro, moderar: bool = True, mfa: int = 0, kiza_pos: int = POS[R_KIZA]) -> SimpleNamespace:
    g = SimpleNamespace(id=G, owner_id=DONO, members=list(membros), mfa_level=mfa)
    g.me = SimpleNamespace(top_role=Cargo(R_KIZA, kiza_pos, "Kiza"), guild_permissions=SimpleNamespace(moderate_members=moderar, kick_members=True))
    g.get_role = lambda rid: Cargo(rid, POS.get(rid, 1)) if rid in POS else None
    g.get_member = lambda uid: next((m for m in g.members if m.id == uid), None)
    for m in membros:
        m.guild = g
    return g


def bot_falso(banco: Banco) -> SimpleNamespace:
    return SimpleNamespace(banco=banco, user=SimpleNamespace(id=KIZA), get_cog=lambda _n: None)


def erro_discord(status: int, codigo: int, texto: str = "x") -> discord.HTTPException:
    classe = discord.Forbidden if status == 403 else discord.HTTPException
    return classe(SimpleNamespace(status=status, reason="r"), {"code": codigo, "message": texto})


def como_membro(m: Membro, g) -> MagicMock:
    """Cópia do membro falso que passa em `isinstance(x, discord.Member)` (os comandos conferem isso)."""
    r = MagicMock(spec=discord.Member)
    r.id, r.roles, r.guild, r.guild_permissions, r.mention, r.top_role = m.id, m.roles, g, m.guild_permissions, m.mention, m.top_role
    r.__str__ = lambda s: str(m)
    return r


def interacao(guild, autor) -> MagicMock:
    i = MagicMock()
    i.guild, i.user, i.guild_id = guild, autor, G
    i.response.defer, i.response.send_message, i.followup.send = AsyncMock(), AsyncMock(), AsyncMock()
    i.response.is_done = MagicMock(return_value=False)
    return i


def cenario(banco, autor_roles=(R_STAFF,), alvo_roles=(), **kw):
    autor, alvo = Membro(200, *autor_roles), Membro(300, *alvo_roles, **kw)
    return bot_falso(banco), guild_falso(autor, alvo), autor, alvo


async def auditoria(banco, acao=None):
    linhas = await banco.auditoria_listar(G, limite=50)
    return [r for r in linhas if acao is None or r["acao"] == acao]


async def casos(banco, alvo_id):
    return await banco.casos_do_alvo(G, alvo_id)


# ------------------------------------------------------------------ durações
def test_duracoes_intuitivas():
    certos = {
        "30s": 30, "10m": 600, "30min": 1800, "30 minutos": 1800, "2h": 7200, "2 horas": 7200, "1d": 86400, "1h30m": 5400, "1 hora e 30 minutos": 5400,
        "2 dias": 172800, "1 semana": 604800, "45 segundos": 45, "1w": 604800, " 2 d ": 172800, "2 HORAS": 7200, "1h, 15min": 4500,
    }
    for texto, esperado in certos.items():
        assert parse_duracao(texto) == esperado, texto
    for ruim in ("", "abc", "10", "60", "0m", "10x", "m10", "1h 30", "1mes", "min", "h30", "99999999999m", "1 hora e", "1h30"):
        assert parse_duracao(ruim) is None, ruim


def test_limites_oficiais_do_timeout_continuam():
    assert moderacao.duracao_de_timeout("10s") == 10 and moderacao.duracao_de_timeout("28d") == 28 * 86400
    assert moderacao.duracao_de_timeout("9s") is None and moderacao.duracao_de_timeout("29d") is None and moderacao.duracao_de_timeout("4 semanas") == 28 * 86400
    assert moderacao.duracao_de_timeout("lixo") is None


# ------------------------------------------------------------------ quem pode agir sobre quem
def test_regras_de_hierarquia():
    async def corpo(b):
        staff, helper, outro_staff, admin, comum = Membro(1, R_STAFF), Membro(2, R_HELPER), Membro(3, R_STAFF), Membro(4, R_ADMIN), Membro(6)
        booster, acima, header, dono = Membro(7, R_BOOSTER), Membro(8, R_ACIMA), Membro(9, R_HEADER), Membro(DONO)
        g = guild_falso(staff, helper, outro_staff, admin, comum, booster, acima, header, dono)
        bot = bot_falso(b)

        async def v(autor, alvo, hd=True):
            return await regras.verificar_alvo(bot, g, autor, alvo, hierarquia_discord=hd)

        assert await v(staff, comum) is None
        assert await v(staff, helper) is None
        assert await v(staff, booster) is None  # cargo cosmético ACIMA do Staff (e abaixo da Kiza) não barra mais a equipe
        assert await v(staff, outro_staff) == textos.MOD_NIVEL
        assert await v(staff, admin) == textos.MOD_NIVEL
        assert await v(staff, header) == textos.MOD_NIVEL  # Header Staff conta como Staff
        assert await v(staff, staff) == textos.MOD_SI_MESMO
        assert await v(staff, dono) == textos.MOD_DONO
        assert await v(staff, SimpleNamespace(id=KIZA)) == textos.MOD_BOT
        assert await v(staff, acima) == textos.MOD_BOT_HIERARQUIA  # o Discord não deixa a Kiza agir em quem está acima dela: sem exceção
        assert await v(staff, acima, hd=False) is None  # o /warn não depende da hierarquia técnica
        assert await v(dono, booster) is None and await v(dono, admin) is None  # o dono passa pela regra de nível
        assert await v(admin, staff) is None

    rodar(corpo)


def test_posicao_do_cargo_de_equipe_ainda_protege_se_a_ordem_estiver_errada():
    async def corpo(b):
        header, helper_alto = Membro(1, R_HEADER), Membro(2, R_HELPER)
        g = guild_falso(header, helper_alto)
        helper_alto.roles[1].position = 28  # Helper acima do Header Staff (25): configuração torta
        assert await regras.verificar_alvo(bot_falso(b), g, header, helper_alto, hierarquia_discord=True) == textos.MOD_HIERARQUIA

    rodar(corpo)


# ------------------------------------------------------------------ /timeout
def _patches():
    return patch.object(moderacao, "enviar_log", AsyncMock()), patch.object(moderacao, "enviar_dm", AsyncMock(return_value=True))


def test_timeout_aplica_grava_caso_e_audita():
    async def corpo(b):
        bot, g, autor, alvo = cenario(b)
        motivo = "x" * 500
        p1, p2 = _patches()
        with p1, p2:
            r = await moderacao.executar_timeout(bot, g, autor, alvo, 600, motivo)
        assert r.ok and r.caso == 1 and "#1" in r.texto and "10min" in r.texto
        alvo.timeout.assert_awaited_once()
        assert alvo.timeout.await_args.args[0].total_seconds() == 600
        assert len(alvo.timeout.await_args.kwargs["reason"]) <= 500  # cabe no registro de auditoria do Discord
        (caso,) = await casos(b, alvo.id)
        assert caso["tipo"] == "timeout" and caso["mod_id"] == autor.id and caso["duracao_s"] == 600
        (linha,) = await auditoria(b, "timeout")
        assert linha["resultado"] == "ok" and linha["alvo_id"] == str(alvo.id) and linha["ator_id"] == str(autor.id) and "caso #1" in linha["depois"]

    rodar(corpo)


def test_timeout_recusado_pelo_discord_diz_a_causa_e_nao_cria_caso():
    async def corpo(b):
        for erro, esperado in (
            (erro_discord(403, 50013), textos.MOD_ERRO_PERMISSAO), (erro_discord(403, 60003), textos.MOD_ERRO_2FA), (erro_discord(403, 50001), textos.MOD_ERRO_ACESSO),
            (erro_discord(404, 10007), textos.MOD_ERRO_NAO_ENCONTRADO), (erro_discord(400, 50035), textos.MOD_ERRO_CORPO),
            (erro_discord(403, 99999), textos.MOD_ERRO_API.format(status=403, codigo=99999)), (erro_discord(500, 0), textos.MOD_ERRO_API.format(status=500, codigo="—")),
            (aiohttp.ClientError("caiu"), textos.MOD_ERRO_REDE), (asyncio.TimeoutError(), textos.MOD_ERRO_REDE),
        ):
            bot, g, autor, alvo = cenario(b)
            alvo.timeout.side_effect = erro
            p1, p2 = _patches()
            with p1, p2:
                r = await moderacao.executar_timeout(bot, g, autor, alvo, 600, "teste")
            assert not r.ok and r.texto == esperado and r.caso == 0, erro
            assert await casos(b, alvo.id) == []
        falhas = await auditoria(b, "timeout")
        assert len(falhas) == 9 and all(f["resultado"] == "falha" for f in falhas)
        assert "codigo=50013" in [f for f in falhas if "50013" in f["motivo"]][0]["motivo"]

    rodar(corpo)


def test_timeout_barrado_antes_de_chamar_o_discord():
    async def corpo(b):
        # a Kiza sem "Moderar Membros"
        bot, g, autor, alvo = cenario(b)
        g.me.guild_permissions.moderate_members = False
        r = await moderacao.executar_timeout(bot, g, autor, alvo, 600, "teste")
        assert not r.ok and "Moderar Membros" in r.texto
        # alvo Administrador (o Discord recusaria)
        bot, g, autor, alvo = cenario(b, admin=True)
        alvo.roles.append(cargo(R_BOOSTER))
        g_dono = g
        r = await moderacao.executar_timeout(bot, g_dono, Membro(DONO), alvo, 600, "teste")
        assert not r.ok and r.texto == textos.MOD_TIMEOUT_ADMIN
        # staff contra staff, e cargo acima da Kiza
        bot, g, autor, alvo = cenario(b, alvo_roles=(R_STAFF,))
        assert (await moderacao.executar_timeout(bot, g, autor, alvo, 600, "teste")).texto == textos.MOD_NIVEL
        bot, g, autor, alvo = cenario(b, alvo_roles=(R_ACIMA,))
        assert (await moderacao.executar_timeout(bot, g, autor, alvo, 600, "teste")).texto == textos.MOD_BOT_HIERARQUIA
        negados = await auditoria(b, "timeout")
        assert len(negados) == 4 and all(n["resultado"] == "negado" and n["motivo"] for n in negados)

    rodar(corpo)


def test_punicao_aplicada_nunca_vira_falha_se_o_registro_falhar():
    async def corpo(b):
        bot, g, autor, alvo = cenario(b)
        p1, p2 = _patches()
        with p1, p2, patch.object(moderacao, "registrar_caso", AsyncMock(side_effect=RuntimeError("banco caiu"))):
            r = await moderacao.executar_timeout(bot, g, autor, alvo, 600, "teste")
        assert r.ok and r.caso == 0 and "foi aplicada" in r.texto and "caso" in r.texto  # o timeout valeu; a equipe é avisada do que não gravou
        alvo.timeout.assert_awaited_once()
        bot2, g2, autor2, alvo2 = cenario(b)
        p1, p2 = _patches()
        with p1, p2, patch.object(b, "auditar", AsyncMock(return_value=0)):
            r2 = await moderacao.executar_timeout(bot2, g2, autor2, alvo2, 600, "teste")
        assert r2.ok and r2.caso >= 1 and "auditoria não foi gravada" in r2.texto

    rodar(corpo)


# ------------------------------------------------------------------ /remover-timeout
def test_remover_timeout_regras_e_registro():
    async def corpo(b):
        p1, p2 = _patches()
        with p1, p2:
            bot, g, autor, alvo = cenario(b)  # alvo comum que NÃO está em timeout
            r = await moderacao.executar_remover_timeout(bot, g, autor, alvo, "perdão")
            assert not r.ok and r.texto == textos.MOD_TIMEOUT_NAO_ESTA
            alvo.timeout.assert_not_awaited()
            bot, g, autor, alvo = cenario(b, alvo_roles=(R_STAFF,), em_timeout=True)  # staff não desfaz o timeout de outro staff
            r = await moderacao.executar_remover_timeout(bot, g, autor, alvo, "perdão")
            assert not r.ok and r.texto == textos.MOD_NIVEL
            alvo.timeout.assert_not_awaited()
            bot, g, autor, alvo = cenario(b, em_timeout=True)
            r = await moderacao.executar_remover_timeout(bot, g, autor, alvo, "perdão")
        assert r.ok and r.caso >= 1
        alvo.timeout.assert_awaited_once()
        assert alvo.timeout.await_args.args == (None,)
        (caso,) = [c for c in await casos(b, alvo.id) if c["tipo"] == "untimeout"]
        assert caso["mod_id"] == autor.id
        (ok,) = [a for a in await auditoria(b, "remover_timeout") if a["resultado"] == "ok"]
        assert ok["alvo_id"] == str(alvo.id)
        assert len([a for a in await auditoria(b, "remover_timeout") if a["resultado"] == "negado"]) == 2

    rodar(corpo)


def test_remover_timeout_recusado_pelo_discord():
    async def corpo(b):
        bot, g, autor, alvo = cenario(b, em_timeout=True)
        alvo.timeout.side_effect = erro_discord(403, 50013)
        r = await moderacao.executar_remover_timeout(bot, g, autor, alvo, "perdão")
        assert not r.ok and r.texto == textos.MOD_ERRO_PERMISSAO
        assert (await auditoria(b, "remover_timeout"))[0]["resultado"] == "falha"

    rodar(corpo)


# ------------------------------------------------------------------ /mutar e /silenciar são o mesmo /timeout
def test_mutar_e_silenciar_usam_a_mesma_implementacao_do_timeout():
    async def corpo(b):
        bot, g, autor_falso, alvo = cenario(b)
        autor = como_membro(autor_falso, g)
        cog = moderacao.Moderacao(bot)
        for comando in (moderacao.Moderacao.timeout, moderacao.Moderacao.mutar, moderacao.Moderacao.silenciar):
            inter = interacao(g, autor)
            with patch.object(moderacao, "executar_timeout", AsyncMock(return_value=moderacao.Resultado(True, "feito"))) as ex:
                await comando.callback(cog, inter, alvo, "2 horas", "spam")
            ex.assert_awaited_once_with(bot, g, autor, alvo, 7200, "spam")
            inter.followup.send.assert_awaited_once_with("feito", ephemeral=True)
            inter = interacao(g, autor)
            with patch.object(moderacao, "executar_timeout", AsyncMock()) as ex:  # duração fora do que o Discord aceita
                await comando.callback(cog, inter, alvo, "10x", "spam")
            ex.assert_not_awaited()
            assert inter.response.send_message.await_args.kwargs["content"] == textos.MOD_TIMEOUT_INVALIDO
        assert {c.name for c in (moderacao.Moderacao.mutar, moderacao.Moderacao.silenciar)} == {"mutar", "silenciar"}

    rodar(corpo)


def test_comandos_de_nivel_raiz_cabem_no_limite_do_discord():
    import importlib
    import pkgutil

    from discord.ext import commands

    import cogs
    import cogs_minecraft

    nomes = []
    for pacote in (cogs, cogs_minecraft):
        for m in pkgutil.iter_modules(pacote.__path__):
            mod = importlib.import_module(f"{pacote.__name__}.{m.name}")
            for nome in dir(mod):
                c = getattr(mod, nome)
                if isinstance(c, type) and issubclass(c, commands.Cog) and c.__module__ == mod.__name__:
                    nomes += [cmd.name for cmd in c.__cog_app_commands__]
    assert len(nomes) == len(set(nomes)), "nome de comando repetido"
    assert len(nomes) <= 100, f"{len(nomes)} comandos de nível raiz (o Discord aceita 100; passando disso o sync falha para TODOS). Já está no teto: novo comando só dentro de um grupo existente"
    assert {"timeout", "mutar", "silenciar", "remover-timeout"} <= set(nomes)


# ------------------------------------------------------------------ permissões granulares
def test_catalogo_de_moderacao_mantem_os_niveis_de_antes():
    for chave in ("moderation.timeout", "moderation.untimeout", "moderation.kick", "moderation.purge"):
        assert PERMISSOES[chave][0] == config.NIVEL_STAFF and chave in PERMISSOES_APLICADAS
    assert PERMISSOES["punishment.warn"][0] == config.NIVEL_HELPER and PERMISSOES["player.view"][0] == config.NIVEL_HELPER
    assert {"punishment.warn", "player.view"} <= PERMISSOES_APLICADAS and PERMISSOES_APLICADAS <= set(PERMISSOES)
    assert len(PERMISSOES) <= 25  # cabem no menu de escolha do /permissoes


def test_permissao_negada_vale_nos_comandos_e_o_dono_continua_podendo():
    async def corpo(b):
        staff, helper, dono = Membro(1, R_STAFF), Membro(2, R_HELPER), Membro(DONO, R_STAFF)
        g = guild_falso(staff, helper, dono)
        bot = bot_falso(b)
        assert await tem_permissao(bot, staff, "moderation.timeout") and not await tem_permissao(bot, helper, "moderation.timeout")
        await b.perm_definir(G, R_STAFF, "moderation.timeout", "negar", "dono")
        await b.perm_definir(G, R_HELPER, "moderation.timeout", "conceder", "dono")
        assert not await tem_permissao(bot, staff, "moderation.timeout")  # negar vence o nível
        assert await tem_permissao(bot, helper, "moderation.timeout")  # conceder libera abaixo do nível
        assert await tem_permissao(bot, dono, "moderation.timeout")  # o dono do servidor sempre pode
        assert await tem_permissao(bot, staff, "moderation.kick")  # outra permissão não foi afetada

        # o check REAL dos comandos (não só a função): negado levanta SemPermissao e fica na auditoria
        staff_real = MagicMock(spec=discord.Member)
        staff_real.id, staff_real.roles, staff_real.guild, staff_real.guild_permissions = 1, staff.roles, g, staff.guild_permissions
        staff_real.__str__ = lambda s: "u1"
        inter = MagicMock()
        inter.guild, inter.user, inter.client = g, staff_real, bot
        inter.command = SimpleNamespace(qualified_name="mutar")
        for comando in (moderacao.Moderacao.timeout, moderacao.Moderacao.mutar, moderacao.Moderacao.silenciar):
            try:
                await comando.checks[-1](inter)
                assert False, "devia negar"
            except SemPermissao:
                pass
        negados = await auditoria(b, "acesso_negado")
        assert len(negados) == 3 and all(n["alvo_id"] == "moderation.timeout" and n["resultado"] == "negado" for n in negados)
        await b.perm_limpar(G, R_STAFF, "moderation.timeout")
        assert await comando.checks[-1](inter) is True  # sem a negação volta a valer o nível Staff

    rodar(corpo)


def test_comandos_de_moderacao_exigem_a_permissao_granular_certa():
    """Cada comando usa exigir_permissao com a chave certa (o nome do predicado não identifica a chave: provoca-se a negação de CADA chave)."""
    async def corpo(b):
        staff = Membro(1, R_STAFF)
        g = guild_falso(staff)
        bot = bot_falso(b)
        staff_real = MagicMock(spec=discord.Member)
        staff_real.id, staff_real.roles, staff_real.guild, staff_real.guild_permissions = 1, staff.roles, g, staff.guild_permissions
        staff_real.__str__ = lambda s: "u1"
        inter = MagicMock()
        inter.guild, inter.user, inter.client, inter.command = g, staff_real, bot, SimpleNamespace(qualified_name="x")
        esperado = {
            "timeout": "moderation.timeout", "mutar": "moderation.timeout", "silenciar": "moderation.timeout", "remover_timeout": "moderation.untimeout",
            "kick": "moderation.kick", "limpar": "moderation.purge", "warn": "punishment.warn", "avisos": "player.view", "caso": "player.view",
        }
        for atributo, chave in esperado.items():
            await b.perm_definir(G, R_STAFF, chave, "negar", "dono")
            for outro_attr, outra_chave in esperado.items():
                comando = getattr(moderacao.Moderacao, outro_attr)
                try:
                    await comando.checks[-1](inter)
                    negou = False
                except SemPermissao:
                    negou = True
                assert negou == (outra_chave == chave), f"{outro_attr} com a negação de {chave}"
            await b.perm_limpar(G, R_STAFF, chave)

    rodar(corpo)


# ------------------------------------------------------------------ /kick e /limpar
def test_kick_audita_e_explica_o_erro():
    async def corpo(b):
        p1, p2 = _patches()
        with p1, p2:
            bot, g, autor, alvo = cenario(b)
            r = await moderacao.executar_kick(bot, g, autor, alvo, "spam")
            assert r.ok and r.caso == 1
            alvo.kick.assert_awaited_once()
            assert (await auditoria(b, "kick"))[0]["resultado"] == "ok"
            bot, g, autor, alvo = cenario(b)
            alvo.kick.side_effect = erro_discord(403, 50013)
            r = await moderacao.executar_kick(bot, g, autor, alvo, "spam")
            assert not r.ok and r.texto == textos.MOD_ERRO_PERMISSAO
            bot, g, autor, alvo = cenario(b, alvo_roles=(R_STAFF,))
            assert (await moderacao.executar_kick(bot, g, autor, alvo, "spam")).texto == textos.MOD_NIVEL
        assert sorted(a["resultado"] for a in await auditoria(b, "kick")) == ["falha", "negado", "ok"]

    rodar(corpo)


def test_limpar_audita_com_canal_e_quantidade():
    async def corpo(b):
        bot, g, autor, alvo = cenario(b)
        canal = SimpleNamespace(id=777, name="geral", permissions_for=lambda _m: SimpleNamespace(manage_messages=True), purge=AsyncMock(return_value=[1, 2, 3]))
        with patch.object(moderacao, "enviar_log", AsyncMock()):
            r = await moderacao.executar_limpar(bot, g, autor, canal, 10, alvo)
            assert r.ok and "3" in r.texto
            opcoes = canal.purge.await_args.kwargs
            assert opcoes["limit"] == 10 and opcoes["check"](SimpleNamespace(author=SimpleNamespace(id=alvo.id))) and not opcoes["check"](SimpleNamespace(author=SimpleNamespace(id=1)))
            (linha,) = await auditoria(b, "limpar")
            assert linha["alvo_tipo"] == "canal" and linha["alvo_id"] == "777" and "3 apagada" in linha["depois"] and linha["ator_id"] == str(autor.id)
            canal.purge.side_effect = erro_discord(403, 50013)
            r2 = await moderacao.executar_limpar(bot, g, autor, canal, 10, None)
            assert not r2.ok and r2.texto == textos.MOD_ERRO_PERMISSAO
            canal.permissions_for = lambda _m: SimpleNamespace(manage_messages=False)
            assert "Gerenciar Mensagens" in (await moderacao.executar_limpar(bot, g, autor, canal, 10, None)).texto

    rodar(corpo)


# ------------------------------------------------------------------ achar o membro (botões)
def test_resolver_membro():
    async def corpo(_b):
        ana, bia, bia2 = Membro(111111111111111111), Membro(222222222222222222), Membro(333333333333333333)
        ana.name, ana.display_name = "ana", "Ana Lu"
        bia.name, bia.display_name = "bia", "Bia"
        bia2.name, bia2.display_name = "bia2", "Bia"
        g = guild_falso(ana, bia, bia2)
        g.fetch_member = AsyncMock(side_effect=erro_discord(404, 10007))
        assert (await regras.resolver_membro(g, "111111111111111111"))[0] is ana
        assert (await regras.resolver_membro(g, "<@111111111111111111>"))[0] is ana
        assert (await regras.resolver_membro(g, "@ana"))[0] is ana and (await regras.resolver_membro(g, "Ana Lu"))[0] is ana
        assert await regras.resolver_membro(g, "bia2") == (bia2, None)
        assert await regras.resolver_membro(g, "Bia") == (None, textos.MOD_MEMBRO_VARIOS)  # dois com o mesmo nome de exibição: peça o ID
        assert await regras.resolver_membro(g, "ninguem") == (None, textos.MOD_MEMBRO_NAO_ACHADO)
        assert await regras.resolver_membro(g, "999999999999999999") == (None, textos.MOD_MEMBRO_NAO_ACHADO)
        assert await regras.resolver_membro(g, "  ") == (None, textos.MOD_MEMBRO_NAO_ACHADO)

    rodar(corpo)


# ------------------------------------------------------------------ painéis: mesmas regras dos comandos
def test_paineis_tem_timeout_e_historico_com_ids_unicos_e_persistentes():
    async def corpo():
        ids = {}
        for view in painel_equipe.PainelEquipe(SimpleNamespace()).views_persistentes():
            assert view.timeout is None  # um método chamado `timeout` esconderia o atributo e o painel deixaria de ser persistente
            ids[type(view).__name__] = [i.custom_id for i in view.children]
        todos = [i for lista in ids.values() for i in lista]
        assert len(todos) == len(set(todos))
        for papel in ("admin", "staff"):
            assert {f"equipe:{papel}:timeout", f"equipe:{papel}:untimeout", f"equipe:{papel}:historico"} <= set(todos)
        assert "equipe:helper:historico" in todos
        assert not [i for i in todos if i.startswith("equipe:helper:") and i.split(":")[2] in ("timeout", "untimeout")]  # Helper não muta

    asyncio.run(corpo())


def _modal(modal, **campos):
    for nome, valor in campos.items():
        getattr(modal, nome)._value = valor
    return modal


def test_botao_de_timeout_respeita_a_permissao_e_chama_a_mesma_funcao():
    async def corpo(b):
        staff, comum = Membro(200, R_STAFF), Membro(300)
        g = guild_falso(staff, comum)
        bot = bot_falso(b)
        staff_real = MagicMock(spec=discord.Member)
        staff_real.id, staff_real.roles, staff_real.guild, staff_real.guild_permissions = 200, staff.roles, g, staff.guild_permissions
        # permissão negada: nada é executado
        await b.perm_definir(G, R_STAFF, "moderation.timeout", "negar", "dono")
        inter = interacao(g, staff_real)
        with patch.object(painel_equipe, "executar_timeout", AsyncMock()) as ex:
            await _modal(painel_equipe.TimeoutModal(bot), alvo="u300", duracao="10m", motivo="spam").on_submit(inter)
        ex.assert_not_awaited()
        assert "moderation.timeout" in inter.response.send_message.await_args.kwargs["content"]
        await b.perm_limpar(G, R_STAFF, "moderation.timeout")
        # permitido: a MESMA executar_timeout dos comandos, com o mesmo membro, a mesma duração e o mesmo motivo
        inter = interacao(g, staff_real)
        with patch.object(painel_equipe, "executar_timeout", AsyncMock(return_value=moderacao.Resultado(True, "feito"))) as ex:
            await _modal(painel_equipe.TimeoutModal(bot), alvo="u300", duracao="30 minutos", motivo=" spam ").on_submit(inter)
        ex.assert_awaited_once_with(bot, g, staff_real, comum, 1800, "spam")
        inter.followup.send.assert_awaited_once_with("feito", ephemeral=True)
        # duração inválida e membro inexistente não chegam ao Discord
        inter = interacao(g, staff_real)
        with patch.object(painel_equipe, "executar_timeout", AsyncMock()) as ex:
            await _modal(painel_equipe.TimeoutModal(bot), alvo="u300", duracao="29d", motivo="spam").on_submit(inter)
            inter2 = interacao(g, staff_real)
            g.fetch_member = AsyncMock(side_effect=erro_discord(404, 10007))
            await _modal(painel_equipe.TimeoutModal(bot), alvo="999999999999999999", duracao="10m", motivo="spam").on_submit(inter2)
        ex.assert_not_awaited()
        assert inter.response.send_message.await_args.kwargs["content"] == textos.MOD_TIMEOUT_INVALIDO
        inter2.followup.send.assert_awaited_once_with(textos.MOD_MEMBRO_NAO_ACHADO, ephemeral=True)

    rodar(corpo)


def test_botao_tirar_timeout_e_historico():
    async def corpo(b):
        staff, comum = Membro(200, R_STAFF), Membro(300, em_timeout=True)
        g = guild_falso(staff, comum)
        bot = bot_falso(b)
        staff_real = MagicMock(spec=discord.Member)
        staff_real.id, staff_real.roles, staff_real.guild, staff_real.guild_permissions = 200, staff.roles, g, staff.guild_permissions
        inter = interacao(g, staff_real)
        with patch.object(painel_equipe, "executar_remover_timeout", AsyncMock(return_value=moderacao.Resultado(True, "tirei"))) as ex:
            await _modal(painel_equipe.RemoverTimeoutModal(bot), alvo="u300", motivo="perdão").on_submit(inter)
        ex.assert_awaited_once_with(bot, g, staff_real, comum, "perdão")
        # histórico: sem registros -> mensagem; com registros -> o mesmo embed do /avisos
        inter = interacao(g, staff_real)
        await _modal(painel_equipe.HistoricoModal(bot), alvo="u300").on_submit(inter)
        assert "ficha limpinha" in inter.followup.send.await_args.args[0].lower()
        await b.criar_caso(G, "warn", 300, 200, "spam")
        inter = interacao(g, staff_real)
        await _modal(painel_equipe.HistoricoModal(bot), alvo="u300").on_submit(inter)
        embed_enviado = inter.followup.send.await_args.kwargs["embed"]
        assert "#1" in embed_enviado.description and "Avisos ativos: 1" in embed_enviado.footer.text
        # sem a permissão player.view nada aparece
        await b.perm_definir(G, R_STAFF, "player.view", "negar", "dono")
        inter = interacao(g, staff_real)
        await _modal(painel_equipe.HistoricoModal(bot), alvo="u300").on_submit(inter)
        assert "player.view" in inter.response.send_message.await_args.kwargs["content"]

    rodar(corpo)


# ------------------------------------------------------------------ diagnóstico
def test_diagnostico_de_moderacao():
    async def corpo(b):
        mapa = await b.mapa_niveis(G)
        comum, comum_acima, staff_acima, bot_acima = Membro(1), Membro(2, R_ACIMA), Membro(3, R_STAFF), Membro(4, R_ACIMA)
        bot_acima.bot = True
        staff_acima.roles.append(Cargo(77, 70))  # staff com cargo acima da Kiza: não conta (é equipe)
        g = guild_falso(comum, comum_acima, staff_acima, bot_acima)
        ok = regras.problemas_de_moderacao(g, mapa=mapa, header_staff=R_HEADER, header_helper=None, grupos=[])
        chaves = {p.chave: p for p in ok}
        assert set(chaves) == {"mod_membros_acima"} and "1 membro" in chaves["mod_membros_acima"].titulo and "cargo60" in chaves["mod_membros_acima"].explicacao
        g.me.guild_permissions.moderate_members = False
        g.mfa_level = 1
        ruins = {p.chave for p in regras.problemas_de_moderacao(g, mapa=mapa, header_staff=None, header_helper=None, grupos=[[R_STAFF, R_HELPER, 555]])}
        assert ruins == {"mod_moderar_membros", "mod_membros_acima", "mod_cargo_equipe_sem_nivel", "mod_2fa"}
        assert regras.problemas_de_moderacao(guild_falso(comum), mapa=mapa, header_staff=None, header_helper=None, grupos=[]) == []

    rodar(corpo)


def test_gatilhos_de_equipe_sem_nivel():
    assert regras.gatilhos_de_equipe_sem_nivel([[1, 2, 3], [7, 8]], {1, 2}) == [3]  # só o grupo que tem cargos de equipe
    assert regras.gatilhos_de_equipe_sem_nivel([[7, 8]], {1, 2}) == []
    assert regras.gatilhos_de_equipe_sem_nivel([], {1}) == []
    assert regras.grupos_de_gatilhos(Path("nao_existe.json")) == []


def test_cargo_da_semente_sem_nivel_e_detectado_sem_atribuir_nivel():
    """O cargo 1550349143287922688 ativa o separador da equipe mas não está em nenhum nível da semente: o diagnóstico aponta, sem escolher nível por conta própria."""
    raiz = Path(__file__).resolve().parent.parent
    semente = json.loads((raiz / "seed_vulpus.json").read_text(encoding="utf-8"))
    mapeados = {int(r) for nivel, ids in semente["niveis"].items() if int(nivel) >= 1 for r in ids}
    assert 1550349143287922688 not in mapeados
    assert regras.gatilhos_de_equipe_sem_nivel(regras.grupos_de_gatilhos(), mapeados) == [1550349143287922688]


# ------------------------------------------------------------------ histórico compartilhado com o /avisos
def test_historico_compartilhado():
    async def corpo(b):
        usuario = SimpleNamespace(id=300, display_name="Alvo", mention="<@300>")
        assert await moderacao.montar_historico(b, G, usuario) is None
        await b.criar_caso(G, "warn", 300, 200, "spam")
        await b.criar_caso(G, "timeout", 300, 200, "flood", 600)
        e = await moderacao.montar_historico(b, G, usuario)
        assert "#1" in e.description and "#2" in e.description and "Avisos ativos: 1" in e.footer.text
        cog = moderacao.Moderacao(bot_falso(b))
        inter = interacao(guild_falso(), Membro(200, R_STAFF))
        inter.guild_id = G
        await moderacao.Moderacao.avisos.callback(cog, inter, usuario)
        assert inter.response.send_message.await_args.kwargs["embed"].description == e.description

    rodar(corpo)
