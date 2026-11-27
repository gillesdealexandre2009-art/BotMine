"""Módulos de servidor (todos opt-in pelo painel): perguntas do dia, boas-vindas e conversa. Sem rede e sem Discord de verdade."""
import asyncio
import random
from types import SimpleNamespace

import pytest

from cogs import boas_vindas_servidor as BV
from cogs import conversa_servidor as CS
from cogs import perguntas_do_dia as PD
from parcerias_fakes import ADMIN_PARC, PARC1, FakeMembro
from test_portal_api import rodar, sessao
from utils import conversa_basica as CB
from utils import painel_modulos as PM
from utils import perguntas as PG


# ------------------------------------------------------------------ perguntas
def test_banco_de_perguntas_e_valido():
    assert len(PG.BANCO) >= 30
    for tema, texto, opcoes in PG.BANCO:
        assert texto and 2 <= len(opcoes) <= PG.MAX_OPCOES and len(set(opcoes)) == len(opcoes)
    assert len({t for t, _q, _o in PG.BANCO}) >= 4  # não é só de Minecraft: jogos, música, comida, prefere...
    assert not any("minecraft" in q.lower() for _t, q, _o in PG.BANCO)


def test_escolha_nao_repete_as_ultimas_e_o_silencio_vira_a_noite():
    rng = random.Random(3)
    usadas = []
    for _ in range(40):
        i = PG.escolher(usadas, rng)
        assert i not in usadas[-20:]
        usadas.append(i)
    assert PG.em_silencio(23, 22, 8) and PG.em_silencio(3, 22, 8) and not PG.em_silencio(12, 22, 8) and not PG.em_silencio(5, 5, 5)
    assert PG.contar([0, 0, 1, 7, -1], 2) == [2, 1] and PG.barra(5, 10) == "█████░░░░░" and PG.barra(0, 0) == "░░░░░░░░░░"


def test_horas_alvo_respeitam_silencio_e_espacamento_e_sao_estaveis():
    for g in range(1, 30):
        h1 = PG.horas_alvo(g, "2026-11-23", 22, 8, 1)
        assert len(h1) == 1 and not PG.em_silencio(h1[0], 22, 8)
        h2 = PG.horas_alvo(g, "2026-11-23", 22, 8, 2)
        assert len(h2) == 2 and h2[1] - h2[0] >= 4 and all(not PG.em_silencio(h, 22, 8) for h in h2)
    assert PG.horas_alvo(7, "2026-11-23", 22, 8, 2) == PG.horas_alvo(7, "2026-11-23", 22, 8, 2)


# ------------------------------------------------------------------ conversa básica
@pytest.mark.parametrize("texto,intencao", [
    ("<@123> oi", "cumprimento"), ("kiza bom dia", "cumprimento"), ("<@1> o que você faz?", "ajuda"), ("kiza quem é você", "quem_e"),
    ("<@1> obrigada!", "obrigado"), ("tchau kiza", "tchau"), ("<@1> tudo bem?", "como_vai"), ("<@1> qual a capital da França", "padrao"), ("<@1>", "cumprimento"),
])
def test_intencoes_da_conversa_basica(texto, intencao):
    assert CB.intencao(texto) == intencao


def test_resposta_basica_usa_o_nome():
    assert "Ana" in CB.responder("oi", "Ana", random.Random(1))


# ------------------------------------------------------------------ boas-vindas
class _Canal:
    def __init__(self, cid):
        self.id, self.enviados = cid, []

    async def send(self, texto, **kw):
        self.enviados.append((texto, kw))


def test_boas_vindas_monta_so_as_tres_variaveis_e_so_manda_uma_mensagem_e_um_cargo():
    assert BV.montar_mensagem("Oi {@user}, bem-vindo ao {guild.name}! Somos {guild.size}. {outra}", {"{@user}": "@Ana", "{guild.name}": "Toca", "{guild.size}": "42"}) == "Oi @Ana, bem-vindo ao Toca! Somos 42. {outra}"

    async def corpo():
        canal = _Canal(10)
        cargos = []

        async def add_roles(cargo, reason=None):
            cargos.append(cargo.id)

        guild = SimpleNamespace(id=5, name="Toca", member_count=7, get_channel=lambda i: canal if i == 10 else None, get_role=lambda i: SimpleNamespace(id=i) if i == 33 else None)
        membro = SimpleNamespace(mention="<@9>", add_roles=add_roles)
        cog = BV.BoasVindasServidor(SimpleNamespace())
        ok = await cog.aplicar(guild, membro, {"canal_id": 10, "cargo_id": 33, "mensagem": "Oi {@user}!"})
        assert ok and canal.enviados[0][0] == "Oi <@9>!" and cargos == [33]
        assert canal.enviados[0][1]["allowed_mentions"].everyone is False and canal.enviados[0][1]["allowed_mentions"].roles is False
        cargos.clear()
        assert not await cog.aplicar(guild, membro, {"canal_id": 999, "cargo_id": 999, "mensagem": "x"}) and cargos == []  # canal e cargo que não existem: nada é criado

    asyncio.run(corpo())


# ------------------------------------------------------------------ conversa do servidor
def test_conversa_so_responde_quando_mencionada_com_limite_e_usa_a_ia_do_proprio_servidor():
    async def corpo():
        class Banco:
            async def servidor_tipo(self, g):
                return "parceiro"

            async def kiza_modulo_ligado(self, g, chave):
                return chave == "conversa"

            async def kiza_modulo_config(self, g, chave):
                return {"canal_id": 77}

            async def parceria_mega_ativa(self, g):
                return False

        class IaFalsa:
            def __init__(self):
                self.resposta = None
                self.chamadas = 0

            async def responder(self, g, u, system, msg):
                self.chamadas += 1
                return self.resposta

        kiza = SimpleNamespace(id=1)
        ia = IaFalsa()
        cog = CS.ConversaServidor(SimpleNamespace(banco=Banco(), user=kiza), ia)
        respostas = []

        async def reply(texto, **kw):
            respostas.append(texto)

        class Typing:
            async def __aenter__(self):
                return None

            async def __aexit__(self, *a):
                return False

        def msg(texto, mencoes=(), canal=1, autor=10):
            return SimpleNamespace(guild=SimpleNamespace(id=5, name="Toca"), author=SimpleNamespace(id=autor, bot=False, display_name="Ana", name="ana"), content=texto,
                                   mentions=list(mencoes), channel=SimpleNamespace(id=canal, typing=lambda: Typing()), reply=reply)

        await cog.on_message(msg("oi gente"))  # sem menção: nem é lida
        assert respostas == [] and ia.chamadas == 0
        await cog.on_message(msg("kiza oi", canal=1))  # chamar pelo nome fora do canal escolhido: ignora
        assert respostas == []
        await cog.on_message(msg("<@1> oi", [kiza]))  # menção: resposta pronta (a IA devolveu None)
        assert len(respostas) == 1 and "Ana" in respostas[0] and ia.chamadas == 1
        ia.resposta = "Resposta da IA do servidor"
        await cog.on_message(msg("kiza me conta uma coisa", canal=77))  # pelo nome, no canal escolhido
        assert respostas[-1] == "Resposta da IA do servidor"
        for _ in range(10):  # limite por pessoa: 6 por hora
            await cog.on_message(msg("<@1> oi", [kiza]))
        assert len(respostas) == 6

    asyncio.run(corpo())


def test_mega_parceria_ativa_conversa_sozinha_com_a_voz_e_a_memoria_da_kiza():
    """Mega ativa: responde sem ligar módulo nenhum, pela Kiza de verdade (cogs/cerebro), com teto por dia; parceria normal desligada continua calada."""
    async def corpo():
        class Banco:
            def __init__(self, mega):
                self.mega = mega

            async def servidor_tipo(self, g):
                return "parceiro"

            async def kiza_modulo_ligado(self, g, chave):
                return False  # ninguém ligou nada

            async def kiza_modulo_config(self, g, chave):
                return {}

            async def parceria_mega_ativa(self, g):
                return self.mega

        class CerebroFalso:
            def __init__(self):
                self.chamadas = []
                self.saida = ["oi, tudo certo?", "te vi lá na Vulpus"]

            async def responder_na_rede(self, guild, autor, nome, texto):
                self.chamadas.append((guild.id, autor.id, nome))
                return self.saida

        class Typing:
            async def __aenter__(self):
                return None

            async def __aexit__(self, *a):
                return False

        kiza = SimpleNamespace(id=1)
        respostas = []

        async def reply(texto, **kw):
            respostas.append(texto)

        def msg(texto, autor=10):
            return SimpleNamespace(guild=SimpleNamespace(id=5, name="Toca"), author=SimpleNamespace(id=autor, bot=False, display_name="Ana", name="ana"), content=texto,
                                   mentions=[kiza], channel=SimpleNamespace(id=1, typing=lambda: Typing()), reply=reply)

        cerebro = CerebroFalso()
        bot = SimpleNamespace(banco=Banco(True), user=kiza, get_cog=lambda nome: cerebro if nome == "Cerebro" else None)
        cog = CS.ConversaServidor(bot, SimpleNamespace(responder=None))
        await cog.on_message(msg("<@1> oi"))
        assert respostas == ["oi, tudo certo?" + chr(10) + "te vi lá na Vulpus"] and cerebro.chamadas == [(5, 10, "Ana")]
        # a IA falhou (None): cai na resposta pronta, sem erro
        cerebro.saida = None
        await cog.on_message(msg("<@1> oi", autor=11))
        assert len(respostas) == 2 and "Ana" in respostas[1]
        # teto diário do servidor
        cog._dia_mega[5] = (__import__("time").strftime("%Y-%m-%d"), CS.POR_SERVIDOR_DIA_MEGA)
        cerebro.saida = ["não deve usar"]
        antes = len(cerebro.chamadas)
        await cog.on_message(msg("<@1> oi", autor=12))
        assert len(cerebro.chamadas) == antes and "não deve usar" not in respostas[-1]
        # sem Mega e sem módulo ligado: calada
        bot.banco = Banco(False)
        n = len(respostas)
        await cog.on_message(msg("<@1> oi", autor=13))
        assert len(respostas) == n

    asyncio.run(corpo())


# ------------------------------------------------------------------ painel: o que agora liga e a prévia das boas-vindas
def test_catalogo_so_deixa_em_breve_o_que_nao_tem_codigo():
    em_breve = {k for k, m in PM.MODULOS.items() if not m["disponivel"]}
    assert em_breve == {"aprende"}  # aprender com as respostas exige fila de aprovação anônima e ainda não existe


def test_api_liga_perguntas_e_mostra_previa_das_boas_vindas():
    async def corpo(cen, c):
        cen.p1.membros = {ADMIN_PARC: FakeMembro(ADMIN_PARC, cen.p1, manage_guild=True)}
        h = await sessao(cen)
        r = await c.put("/painel/api/kiza/modulos", json={"guild_id": str(PARC1), "chave": "perguntas", "ligada": True, "config": {"canal_id": 21, "por_dia": 2}}, headers=h)
        assert r.status == 200 and await cen.banco.kiza_modulo_ligado(PARC1, "perguntas")
        r = await c.put("/painel/api/kiza/modulos", json={"guild_id": str(PARC1), "chave": "boas_vindas", "ligada": False, "config": {"mensagem": "Oi {@user}, bem-vindo ao {guild.name}!"}}, headers=h)
        assert r.status == 200
        d = await (await c.get(f"/painel/api/kiza/boas_vindas/previa?guild_id={PARC1}", headers=h)).json()
        assert d["previa"].startswith("Oi <@") and d["previa"].endswith("bem-vindo ao Toca do Lobo!")
        r = await c.put("/painel/api/kiza/modulos", json={"guild_id": str(PARC1), "chave": "aprende", "ligada": True}, headers=h)
        assert r.status == 409  # ainda em breve

    rodar(corpo)


def test_mensagem_de_parceiro_chega_so_aos_modulos_opt_in_e_nunca_aos_outros_cogs():
    from types import SimpleNamespace

    from main import Kiza
    from utils import servidores

    async def corpo():
        vistos = []

        class Modulo:
            def __init__(self, nome):
                self.nome = nome

            async def on_message(self, m):
                vistos.append((self.nome, m.guild.id))

            async def on_member_join(self, m):
                vistos.append((self.nome + ":join", m.guild.id))

        cogs = {n: Modulo(n) for n in ("Antivacuo", "ConversaServidor", "BoasVindasServidor")}
        servidores.carregar({1: "casa", 2: "parceiro", 3: "pendente"})
        try:
            bot = SimpleNamespace(get_cog=lambda n: cogs.get(n), loop=asyncio.get_running_loop())
            rotear = Kiza._rotear_modulos_de_parceiro
            rotear(bot, "message", (SimpleNamespace(guild=SimpleNamespace(id=2)),))
            rotear(bot, "message", (SimpleNamespace(guild=SimpleNamespace(id=3)),))  # pendente: nada
            rotear(bot, "message", (SimpleNamespace(guild=SimpleNamespace(id=1)),))  # casa: vai pelo caminho normal, não por aqui
            rotear(bot, "member_join", (SimpleNamespace(guild=SimpleNamespace(id=2)),))
            rotear(bot, "reaction_add", (SimpleNamespace(guild=SimpleNamespace(id=2)),))  # outro evento: descartado
            await asyncio.sleep(0)
            await asyncio.sleep(0)
            assert sorted(vistos) == [("Antivacuo", 2), ("BoasVindasServidor:join", 2), ("ConversaServidor", 2)]
            assert servidores.eh_parceiro(2) and not servidores.eh_parceiro(1) and not servidores.eh_parceiro(3) and not servidores.eh_parceiro(None)
        finally:
            servidores.descarregar()

    asyncio.run(corpo())


def test_modulo_bump_catalogo_rotas_e_mensagens():
    from utils import painel_modulos as PM
    from utils import servidores
    from utils import variaveis as VAR

    m = PM.MODULOS["bump"]
    assert m["disponivel"] and set(m["campos"]) >= {"canal_id", "cargo_id", "titulo", "mensagem", "agradecer", "mensagem_obrigado"}
    assert PM.padrao("bump")["agradecer"] is True and PM.padrao("bump")["canal_id"] == 0  # nasce sem canal: nada acontece até o admin escolher
    limpo, erros = PM.validar_config("bump", {"canal_id": 123, "cargo_id": 456, "titulo": "Bump!", "agradecer": False, "mensagem": "x" * 5000})
    assert erros and "mensagem" in erros  # texto grande demais é recusado
    ok, erros = PM.validar_config("bump", {"canal_id": 123, "titulo": "Bump!", "agradecer": False})
    assert not erros and ok["agradecer"] is False
    assert "BumpServidor" in servidores.ROTAS_DE_MODULOS["message"] and servidores.ROTAS_DE_MODULOS["message_edit"] == ("BumpServidor",)

    from cogs.bump_servidor import valores_do_bump

    class G:
        id = 1
        name = "Servidor X"
        member_count = 10
        icon = None
        owner_id = 2
        premium_subscription_count = 0
        channels = []
        created_at = None

    v = valores_do_bump(G(), {"{proximo}": "99"})
    assert v["{bump}"].startswith("</bump:") and VAR.trocar("Use {bump} no {guild.name} <t:{proximo}:R>", v).endswith("no Servidor X <t:99:R>")
