"""Reengajamento da Kiza: 10 mensagens próprias por ciclo de ausência (regras puras, banco com contador persistente e o fluxo do cog)."""
import asyncio
import json
import random
import time as tempo_real
from datetime import datetime, timedelta
from pathlib import Path
from types import SimpleNamespace

import discord
import pytest

import cogs.saudade as cog_mod
import config
import textos
from cogs.saudade import Saudade
from database import Banco
from utils import reengajamento as reng

DIA = reng.DIA
G = 1
P = reng.Params()  # padrões: 10 dias, 10 mensagens, intervalo 2, retorno 7, pausa 21, 9h às 22h


# ===================================================================== regras puras
def ciclo(**k):
    base = dict(estado="ativo", proprias=0, prontas=0, ultimo_envio_em=0, iniciado_em=0, retorno_em=0, exaustao_em=0)
    base.update(k)
    return base


def brt(h):
    """Um instante qualquer às `h` horas de Brasília."""
    return int(datetime(2026, 11, 10, h, 0, tzinfo=reng.BRT).timestamp())


def test_hora_permitida_e_espera():
    assert reng.hora_permitida(brt(9), 9, 22) and reng.hora_permitida(brt(21), 9, 22)
    assert not reng.hora_permitida(brt(8), 9, 22) and not reng.hora_permitida(brt(22), 9, 22) and not reng.hora_permitida(brt(3), 9, 22)
    assert reng.hora_permitida(brt(23), 20, 6) and reng.hora_permitida(brt(2), 20, 6) and not reng.hora_permitida(brt(12), 20, 6)  # janela que vira a noite
    assert [reng.espera_s(k, 2) // DIA for k in range(1, 11)] == [0, 2, 2, 2, 4, 4, 4, 6, 6, 6]
    assert sum(reng.espera_s(k, 2) for k in range(2, 11)) == 36 * DIA  # a conversa toda dura ~36 dias depois da primeira mensagem


def test_decidir_inicio_e_passos():
    agora = brt(15)
    assert reng.decidir(None, agora - 9 * DIA, agora, P).acao == "nada"
    assert reng.decidir(None, agora - 11 * DIA, agora, P).acao == "iniciar"
    assert reng.decidir(None, agora - 11 * DIA, brt(3), P).acao == "nada"  # de madrugada ninguém recebe DM
    assert reng.decidir(None, 0, agora, reng.Params(maximo=0)).acao == "legado"  # recurso desligado = sistema antigo
    c = ciclo(iniciado_em=agora - DIA, proprias=1, ultimo_envio_em=agora - 1 * DIA)
    assert reng.decidir(c, agora - 12 * DIA, agora, P) == reng.Decisao("nada", motivo="intervalo")
    c2 = ciclo(iniciado_em=agora - 3 * DIA, proprias=1, ultimo_envio_em=agora - 2 * DIA)
    assert reng.decidir(c2, agora - 12 * DIA, agora, P) == reng.Decisao("proprio", passo=2)
    assert reng.decidir(c2, agora - 12 * DIA, brt(23), P).acao == "nada"  # fora do horário espera a próxima rodada


def test_decidir_voltar_uma_vez_nao_zera_e_voltar_de_verdade_encerra():
    agora = brt(15)
    c = ciclo(iniciado_em=agora - 20 * DIA, proprias=3, ultimo_envio_em=agora - 6 * DIA)
    # apareceu ontem (depois do último envio): só marca o retorno
    assert reng.decidir(c, agora - DIA, agora, P) == reng.Decisao("marcar_retorno", ativ=agora - DIA)
    # sumiu de novo (12 dias): continua de onde parou (mensagem 4), NÃO começa 10 novas
    c_flap = ciclo(iniciado_em=agora - 20 * DIA, proprias=3, ultimo_envio_em=agora - 14 * DIA, retorno_em=agora - 13 * DIA)
    assert reng.decidir(c_flap, agora - 12 * DIA, agora, P) == reng.Decisao("proprio", passo=4)
    # ficou ativa por 7 dias desde que voltou: o ciclo acaba
    c_ok = ciclo(iniciado_em=agora - 40 * DIA, proprias=3, ultimo_envio_em=agora - 30 * DIA, retorno_em=agora - 10 * DIA)
    assert reng.decidir(c_ok, agora - DIA, agora, P).acao == "fechar"


def test_decidir_estados_terminais_e_ciclo_novo():
    agora = brt(15)
    resp = ciclo(estado="respondeu", proprias=2, ultimo_envio_em=agora - 40 * DIA, iniciado_em=agora - 50 * DIA, retorno_em=agora - 39 * DIA)
    # respondeu uma vez, ficou ativa só 1 dia e sumiu: não reabre sozinho
    assert reng.decidir(resp, agora - 38 * DIA, agora, P) == reng.Decisao("nada", motivo="ciclo parado")
    # respondeu e ficou ativa por 19 dias seguidos: aí sim o ciclo encerra
    assert reng.decidir(resp, agora - 20 * DIA, agora, P).acao == "fechar"
    assert reng.decidir(ciclo(estado="respondeu", retorno_em=agora - 10 * DIA, ultimo_envio_em=agora - 20 * DIA), agora - DIA, agora, P).acao == "fechar"
    enc = ciclo(estado="encerrado", proprias=4, ultimo_envio_em=agora - 15 * DIA, iniciado_em=agora - 30 * DIA)
    assert reng.decidir(enc, agora - 12 * DIA, agora, P) == reng.Decisao("nada", motivo="cooldown")  # só 15 dias do último envio (< 21)
    enc2 = ciclo(estado="encerrado", proprias=4, ultimo_envio_em=agora - 25 * DIA, iniciado_em=agora - 40 * DIA)
    assert reng.decidir(enc2, agora - 12 * DIA, agora, P).acao == "iniciar"
    esg = ciclo(estado="esgotado", proprias=10, ultimo_envio_em=agora - 12 * DIA, exaustao_em=agora - 12 * DIA)
    d = reng.decidir(esg, agora - 50 * DIA, agora, P)
    assert d.acao == "legado" and d.ativ == agora - 12 * DIA  # depois da décima os dias contam desde a despedida
    assert reng.decidir(ciclo(estado="parado", ultimo_envio_em=agora - 5 * DIA), agora - 50 * DIA, agora, P).acao == "nada"


def test_topicos_variam_e_nao_repetem_no_ciclo():
    for semente in range(200):
        rng = random.Random(semente)
        usados: list[str] = []
        for passo in range(1, 10):
            t = reng.escolher_topico(passo, usados, [], rng)
            assert t in reng.FATOS and t not in usados, (semente, passo, t, usados)
            usados.append(t)
        assert len(set(usados)) == 9
        assert usados[0] == "saude" and "the_hunter" not in usados[:7]
    # quem já contou que constrói algo é perguntada sobre isso
    assert reng.escolher_topico(4, ["saude"], ["está construindo uma casa na árvore"], random.Random(1)) == "construcao"
    # nem só de kitsunes: nenhum tópico fala de kitsune
    assert not any("kitsune" in d.lower() for d, _ in reng.FATOS.values())


def test_validacao_barra_o_que_nao_pode():
    ok = lambda b, ant=(), desp=False: reng.validar_mensagem(b, list(ant), desp)  # noqa: E731
    assert ok(["oi, tudo bem por aí? sumiu e eu fiquei curiosa."])[0]
    assert not ok([])[0] and not ok(["a", "b", "c", "d"])[0] and not ok(["oi"])[0]
    assert ok(["oi @everyone, vem jogar!"]) == (False, "menção")
    assert ok(["entra aqui https://exemplo.com e vem"]) == (False, "link")
    assert ok(["vc sumiu e a culpa é sua, abandonou a gente"])[1] == "culpa"
    assert ok(["vc tem que voltar urgente pro servidor"])[1] == "culpa"
    assert ok(["volta!!! volta!!! sinto muito sua falta"])[1] == "drama"
    assert ok(["bora jogar The Backrooms hoje no arcade?"])[0] is False
    assert ok(["já viu o The Hunter lá no arcade? é divertidíssimo"])[0] is False  # tratado como jogável
    assert ok(["o The Hunter ainda está dormindo no arcade, mas em breve acorda"])[0]
    anterior = "oi, faz um tempinho que não te vejo por aqui, tudo bem com você?"
    assert ok(["oi, faz um tempinho que não te vejo por aqui, tudo certo com você?"], [anterior]) == (False, "repetição")
    assert ok(["a ilha do skybound ficou linda nessa semana, passa lá pra ver"], [anterior])[0]
    desp = "ah... acho que cheguei no limite das mensagens que eu podia mandar do meu jeito. vou voltar às de sempre, mas queria te ver por aqui de novo. quando quiser voltar, estou por aqui."
    assert ok([desp], desp=True)[0]
    assert not ok([desp.replace("estou por aqui.", "estou por aqui?")], desp=True)[0]  # despedida não termina em pergunta
    assert not ok(["tchau, a gente se vê por aí, cuida de você nessa vida"], desp=True)[0]  # não fala do limite
    assert ok([desp], [], False)[1] == "despedida antes da hora"  # despedida antes do passo 10


def test_prompt_tem_o_que_precisa_e_a_despedida_tem_instrucao_propria():
    ant = ["oi, tudo bem?", "passei pra falar do arcade"]
    p = reng.montar_prompt("Ana", 12, 3, 10, "skybound", ant, ["gosta de construir"], "Chegou o Arcade")
    assert "mensagem 3 de 10" in p and "Skybound" in p and "passei pra falar do arcade" in p and "gosta de construir" in p
    assert "NUNCA cobre" in p and "não invente" in p.lower()
    assert "NOVIDADE RECENTE" not in p  # só no tópico de novidades
    assert "NOVIDADE RECENTE (real): Chegou o Arcade" in reng.montar_prompt("Ana", 12, 2, 10, "novidades", [], [], "Chegou o Arcade")
    d = reng.montar_prompt("Ana", 40, 10, 10, "despedida", ant, [])
    assert "ÚLTIMA" in d and "limite de mensagens" in d and "estará por aqui" in d and "Assunto desta mensagem" not in d
    assert reng.novidade_recente(textos.CHANGELOG_MC).startswith(textos.CHANGELOG_MC[0][1][0])  # título real da novidade mais nova


def test_fatos_citados_existem_no_projeto():
    """Cada fato que a Kiza pode usar tem palavras-âncora que existem nos textos reais do servidor (nada inventado)."""
    from cogs.cerebro import SERVIDOR_MC

    raiz = Path(__file__).resolve().parent.parent
    fontes = SERVIDOR_MC + "\n" + " ".join(" ".join(str(x) for x in i) for i in textos.CHANGELOG_MC)
    fontes += "\n" + (raiz / "addon" / "CHANGELOG.md").read_text(encoding="utf-8", errors="ignore")
    fontes += "\n" + (raiz / "addon" / "tools" / "construcao" / "projetos" / "arcade.py").read_text(encoding="utf-8", errors="ignore")
    for topico, (_, ancoras) in reng.FATOS.items():
        for a in ancoras:
            assert a.lower() in fontes.lower(), f"{topico}: '{a}' não aparece nos textos do projeto"
    # The Hunter só pode ser citado como "dormindo": conferido na fonte
    assert "The Hunter" in fontes and "dormindo" in fontes.lower()


# ===================================================================== banco: o contador mora no banco
def rodar(c):
    return asyncio.run(c)


def novo_banco(tmp_path, nome="t.db"):
    return Banco(str(tmp_path / nome))


def test_banco_ciclo_contador_atomico_e_sobrevive_a_reinicio(tmp_path):
    async def c():
        b = novo_banco(tmp_path)
        await b.conectar()
        try:
            assert await b.ciclo_atual(G, 5) is None
            n = await b.ciclo_abrir(G, 5, 1000)
            assert n == 1 and await b.ciclo_abrir(G, 5, 1001) is None  # já tem ciclo em andamento
            # duas execuções ao mesmo tempo tentando a mensagem 1: só uma conta
            r = await asyncio.gather(*[b.ciclo_passo(G, 5, 1, 0, "oi", "saude", 10, 2000) for _ in range(5)])
            assert sorted(r) == [False] * 4 + [True]
            assert not await b.ciclo_passo(G, 5, 1, 0, "oi de novo", "saude", 10, 2001)  # esperado errado
            for k in range(1, 9):
                assert await b.ciclo_passo(G, 5, 1, k, f"m{k}", f"t{k}", 10, 2000 + k)
        finally:
            await b.fechar()
        # "reinicia o bot": outra conexão no mesmo arquivo
        b2 = novo_banco(tmp_path)
        await b2.conectar()
        try:
            c1 = await b2.ciclo_atual(G, 5)
            assert c1["proprias"] == 9 and c1["estado"] == "ativo" and c1["ultimo_envio_em"] == 2008
            assert len(json.loads(c1["mensagens"])) == 9
            assert await b2.ciclo_passo(G, 5, 1, 9, "despedida", "despedida", 10, 3000)  # a 10ª
            c2 = await b2.ciclo_atual(G, 5)
            assert c2["proprias"] == 10 and c2["estado"] == "esgotado" and c2["exaustao_em"] == 3000
            assert not await b2.ciclo_passo(G, 5, 1, 9, "de novo", "x", 10, 3001)  # a 10ª nunca sai duas vezes
            assert not await b2.ciclo_passo(G, 5, 1, 10, "11ª", "x", 10, 3002)  # nunca passa de 10
            assert (await b2.ciclo_atual(G, 5))["proprias"] == 10
            # só um ciclo novo depois de encerrar
            assert await b2.ciclo_abrir(G, 5, 4000) is None
            assert await b2.ciclo_fechar(G, 5, 1, "encerrado", "voltou")
            assert await b2.ciclo_abrir(G, 5, 4000) == 2
        finally:
            await b2.fechar()

    rodar(c())


def test_banco_desfazer_pronta_retorno_e_fechamento(tmp_path):
    async def c():
        b = novo_banco(tmp_path)
        await b.conectar()
        try:
            await b.ciclo_abrir(G, 7, 100)
            await b.ciclo_passo(G, 7, 1, 0, "m1", "saude", 10, 200)
            assert await b.ciclo_desfazer(G, 7, 1, 1, 0)  # a DM não saiu
            c = await b.ciclo_atual(G, 7)
            assert c["proprias"] == 0 and c["ultimo_envio_em"] == 0 and json.loads(c["mensagens"]) == []
            assert not await b.ciclo_desfazer(G, 7, 1, 1, 0)  # nada para desfazer
            assert await b.ciclo_falha_ia(G, 7, 1) == 1 and await b.ciclo_falha_ia(G, 7, 1) == 2
            assert await b.ciclo_pronta(G, 7, 1, "frase pronta", 0, 300)
            assert not await b.ciclo_pronta(G, 7, 1, "outra", 0, 301)  # trava dupla
            c = await b.ciclo_atual(G, 7)
            assert c["prontas"] == 1 and c["proprias"] == 0 and c["falhas_ia"] == 0 and c["ultimo_envio_em"] == 300
            await b.ciclo_marcar_retorno(G, 7, 1, 500)
            await b.ciclo_marcar_retorno(G, 7, 1, 900)  # só a primeira vez conta
            assert (await b.ciclo_atual(G, 7))["retorno_em"] == 500
            assert await b.ciclo_fechar(G, 7, 1, "respondeu", "replied", 777)
            c = await b.ciclo_atual(G, 7)
            assert c["estado"] == "respondeu" and c["retorno_em"] == 777
            assert not await b.ciclo_fechar(G, 7, 1, "parado", "x")  # terminal não vira outro terminal
            assert not await b.ciclo_fechar(G, 7, 1, "ativo", "x")  # estado inválido
            assert await b.ciclo_fechar(G, 7, 1, "encerrado", "voltou")
        finally:
            await b.fechar()

    rodar(c())


# ===================================================================== fluxo do cog (Discord e cérebro falsos)
MSGS = [
    "oi, faz um tempinho que não te vejo por aqui. tá tudo bem com você, ou só correria mesmo?",
    "passei pra contar que o Arcade abriu no spawn, um fliperama cheio de neon. já deu uma espiada?",
    "lembrei de você vendo a ilha pessoal do Skybound ficando bonita, cada uma com um jeito de ser.",
    "tá com algum projeto de construção rolando por aí? adoraria ouvir a ideia, mesmo que seja rascunho.",
    "o pessoal tá batendo papo no chat do jogo e no Discord, se bater vontade de trocar uma ideia é só chegar.",
    "os duelos rankeados estão movimentados nessa temporada, tem gente subindo de divisão toda semana.",
    "se pudesse escolher uma coisa pra existir no servidor, qual seria? tô curiosa de verdade.",
    "tem uma máquina quietinha lá no Arcade, a do The Hunter, ainda dormindo. em breve acorda!",
    "só um oi sem motivo mesmo, sua presença faz falta nas conversas por aqui, mas sem pressa nenhuma.",
]
DESPEDIDA = (
    "ah... acho que cheguei no limite das mensagens que eu podia mandar do meu jeito por enquanto.\n"
    "vou voltar às mensagens de sempre, mas queria que soubesse que eu gostaria de te ver por aqui de novo. o VULPUS ainda tem muita coisa pra descobrir.\n"
    "quando quiser voltar, eu estou por aqui ♡"
)


class Relogio:
    def __init__(self):
        agora = datetime.now(reng.BRT)
        alvo = agora.replace(hour=15, minute=0, second=0, microsecond=0)
        if alvo <= agora + timedelta(hours=1):
            alvo += timedelta(days=1)
        self.now = int(alvo.timestamp())  # 15h de Brasília, sempre no futuro próximo (o banco usa o relógio real nos campos antigos)

    def avanca(self, dias=0, horas=0):
        self.now += int(dias * DIA + horas * 3600)


class Dm:
    def __init__(self, membro):
        self.membro = membro

    def typing(self):
        class Ctx:
            async def __aenter__(self):
                return None

            async def __aexit__(self, *a):
                return False

        return Ctx()

    async def send(self, texto, **k):
        if self.membro.falha is not None:
            raise self.membro.falha
        self.membro.recebidas.append(texto)


class Membro:
    def __init__(self, uid, nome="Ana"):
        self.id, self.display_name, self.bot, self.falha, self.recebidas = uid, nome, False, None, []

    async def create_dm(self):
        return Dm(self)


class CerebroFalso:
    def __init__(self, saidas=None):
        self.saidas = list(saidas or [])
        self.prompts: list[str] = []
        self.ligado = True
        self.kitsunes: set[int] = set()

    async def ativo(self, gid):
        return self.ligado

    async def pode_conversar(self, membro, guild=None):
        return membro.id in self.kitsunes

    async def _chamar_api(self, sistema, conversa, max_tokens=0, timeout=0, esforco="low", guild_id=0):
        self.prompts.append(conversa)
        return self.saidas.pop(0) if self.saidas else None


class Mundo:
    """Banco real + cog real + Discord e cérebro falsos + relógio controlado."""

    def __init__(self, tmp_path, monkeypatch, membros=(1,), saidas=None):
        self.tmp, self.mp = tmp_path, monkeypatch
        self.relogio = Relogio()
        self.membros = {uid: Membro(uid) for uid in membros}
        self.cerebro = CerebroFalso(saidas)
        self.banco = None
        self.cog = None

    async def abrir(self):
        self.banco = Banco(str(self.tmp / "t.db"))
        await self.banco.conectar()
        self.guild = SimpleNamespace(id=G, name="Vulpus", members=list(self.membros.values()), get_member=lambda i: self.membros.get(i), owner_id=0)
        bot = SimpleNamespace(banco=self.banco, guilds=[self.guild], get_cog=lambda n: self.cerebro if n == "Cerebro" else None, user=SimpleNamespace(id=999))
        self.cog = Saudade(bot)  # type: ignore[arg-type]

        async def sem_digitar(canal, texto):
            return None

        self.cog._digitar = sem_digitar  # type: ignore[method-assign]
        rel = self.relogio
        self.mp.setattr(cog_mod, "time", SimpleNamespace(time=lambda: rel.now, monotonic=tempo_real.monotonic, strftime=tempo_real.strftime))
        orig = asyncio.sleep

        async def rapido(s=0, result=None):
            return await orig(0, result)

        self.mp.setattr(cog_mod.asyncio, "sleep", rapido)
        self.mp.setattr(cog_mod, "PAUSA_ENTRE_DMS", 0)
        for uid in self.membros:  # a pessoa foi vista por último há `dias_sumida` dias (definido em ausente())
            pass
        return self

    async def fechar(self):
        await self.banco.fechar()

    async def ausente(self, uid, dias):
        """A última atividade da pessoa foi há `dias` dias."""
        await self.banco._exec(
            "INSERT INTO saudade (guild_id, user_id, msg_em) VALUES (?, ?, ?) ON CONFLICT (guild_id, user_id) DO UPDATE SET msg_em = excluded.msg_em",
            (G, uid, self.relogio.now - int(dias * DIA)),
        )

    async def rodada(self):
        await self.cog._rodada(self.guild)

    async def ajuste(self, chave, valor):
        await self.banco.set_config(G, f"ajuste_{chave}", str(valor))

    async def ciclo(self, uid=1):
        return await self.banco.ciclo_atual(G, uid)

    def recebidas(self, uid=1):
        return self.membros[uid].recebidas


def com_mundo(corpo, membros=(1,), saidas=None):
    def decorado(tmp_path, monkeypatch):
        async def c():
            m = Mundo(tmp_path, monkeypatch, membros, saidas)
            await m.abrir()
            try:
                await corpo(m)
            finally:
                await m.fechar()

        rodar(c())

    return decorado


def saidas_completas():
    return list(MSGS) + [DESPEDIDA]


async def percorrer(m, ate=10):
    """Anda o relógio e roda as rodadas até a mensagem `ate` ter saído; devolve quantas DMs (por rodada) saíram em cada ponto."""
    await m.rodada()
    for k in range(2, ate + 1):
        espera = reng.espera_s(k, 2)
        m.relogio.avanca(horas=espera / 3600 - 1)
        antes = len(m.recebidas())
        await m.rodada()
        assert len(m.recebidas()) == antes, f"mensagem {k} saiu antes do intervalo"
        m.relogio.avanca(horas=1)
        await m.rodada()


def test_primeira_mensagem_abre_o_ciclo_e_conta(tmp_path, monkeypatch):
    async def corpo(m):
        await m.ausente(1, 11)
        await m.rodada()
        c = await m.ciclo()
        assert c["proprias"] == 1 and c["estado"] == "ativo" and c["ciclo"] == 1
        assert len(m.recebidas()) == 1 and m.recebidas()[0] == MSGS[0]
        assert "mensagem 1 de 10" in m.cerebro.prompts[0] and "Ana" in m.cerebro.prompts[0]
        assert json.loads(c["topicos"]) == ["saude"]
        await m.rodada()  # a mesma rodada de novo (30 min depois): nada novo
        assert len(m.recebidas()) == 1

    com_mundo(corpo, saidas=saidas_completas())(tmp_path, monkeypatch)


def test_dez_mensagens_progressivas_e_a_decima_e_a_despedida(tmp_path, monkeypatch):
    async def corpo2(m):
        await m.ausente(1, 11)
        await percorrer(m, 10)
        c = await m.ciclo()
        assert c["proprias"] == 10 and c["estado"] == "esgotado"
        assert len(m.recebidas()) == 9 + 3
        assert m.recebidas()[:9] == MSGS and m.recebidas()[9:] == DESPEDIDA.split("\n")
        topicos = json.loads(c["topicos"])
        assert topicos[0] == "saude" and topicos[-1] == "despedida" and len(set(topicos)) == 10  # assuntos diferentes
        assert "ÚLTIMA" in m.cerebro.prompts[-1]
        assert len(set(m.recebidas())) == len(m.recebidas())  # nenhuma repetida
        # cada prompt conhece o que já foi dito neste ciclo (conversa que avança)
        assert MSGS[0][:30] in m.cerebro.prompts[1] and MSGS[1][:30] in m.cerebro.prompts[2]

    com_mundo(corpo2, saidas=saidas_completas())(tmp_path, monkeypatch)


def test_depois_da_decima_so_frases_prontas_e_o_contador_nao_recomeca(tmp_path, monkeypatch):
    async def corpo(m):
        await m.ausente(1, 11)
        await percorrer(m, 10)
        ex = (await m.ciclo())["exaustao_em"]
        assert ex > 0
        chamadas = len(m.cerebro.prompts)
        vistas = len(m.recebidas())
        # semanas depois: o sistema de sempre (frases prontas), contando desde a despedida
        m.relogio.avanca(dias=9)
        await m.rodada()
        assert len(m.recebidas()) == vistas  # ainda não deu 10 dias desde a despedida
        m.relogio.avanca(dias=2)
        await m.rodada()
        novas = m.recebidas()[vistas:]
        assert novas
        assert " ".join(novas) in [" ".join(f.format(nome="Ana", dias=d, servidor="Vulpus").split("|")) for f in textos.SAUDADE_FRASES[1] for d in range(0, 100)]
        assert len(m.cerebro.prompts) == chamadas  # nenhuma chamada nova ao cérebro
        c = await m.ciclo()
        assert c["proprias"] == 10 and c["estado"] == "esgotado" and c["ciclo"] == 1
        # muitas rodadas depois, e depois do passo 3 das prontas: contador intacto, nenhum ciclo novo
        for _ in range(40):
            m.relogio.avanca(dias=3)
            await m.rodada()
        c = await m.ciclo()
        assert c["proprias"] == 10 and c["ciclo"] == 1 and len(m.cerebro.prompts) == chamadas
        u = await m.banco.saudade_usuario(G, 1)
        assert u["estagio"] == 3  # o sistema antigo terminou na sua despedida e nunca mais manda

    com_mundo(corpo, saidas=saidas_completas())(tmp_path, monkeypatch)


def test_reinicio_do_bot_continua_do_numero_certo_sem_reenviar(tmp_path, monkeypatch):
    async def c():
        m = Mundo(tmp_path, monkeypatch, saidas=saidas_completas())
        await m.abrir()
        await m.ausente(1, 11)
        await m.rodada()
        m.relogio.avanca(dias=2)
        await m.rodada()
        m.relogio.avanca(dias=2)
        await m.rodada()
        assert (await m.ciclo())["proprias"] == 3 and len(m.recebidas()) == 3
        enviadas_antes = list(m.recebidas())
        restantes = m.cerebro.saidas
        await m.fechar()
        # "reinicia": banco e cog novos, mesmo arquivo; o relógio e a memória em RAM zeram
        m2 = Mundo(tmp_path, monkeypatch, saidas=restantes)
        m2.relogio.now = m.relogio.now
        m2.membros = {1: Membro(1)}
        await m2.abrir()
        try:
            await m2.rodada()  # a rodada que o cog faria ao subir: ainda no intervalo, nada sai
            assert (await m2.ciclo())["proprias"] == 3 and m2.recebidas() == []
            m2.relogio.avanca(dias=2)
            await m2.rodada()
            c = await m2.ciclo()
            assert c["proprias"] == 4 and c["ciclo"] == 1 and m2.recebidas() == [MSGS[3]]  # continua na 4ª, não reenvia a 1ª
            assert enviadas_antes == MSGS[:3]
            assert "mensagem 4 de 10" in m2.cerebro.prompts[0] and MSGS[0][:30] in m2.cerebro.prompts[0]  # lembra o que já foi dito
        finally:
            await m2.fechar()

    rodar(c())


def test_queda_no_meio_do_envio_perde_a_mensagem_mas_nunca_repete_nem_passa_de_10(tmp_path, monkeypatch):
    async def corpo(m):
        await m.ausente(1, 11)
        await m.rodada()
        # simula o bot caindo DEPOIS de contar o passo 2 e ANTES de mandar a DM
        c = await m.ciclo()
        assert await m.banco.ciclo_passo(G, 1, 1, 1, "perdida na queda", "arcade", 10, m.relogio.now + 2 * DIA)
        m.relogio.avanca(dias=2)
        await m.rodada()  # a rodada seguinte já espera pelo intervalo da 3ª; a 2ª foi perdida, não repetida
        assert (await m.ciclo())["proprias"] == 2 and len(m.recebidas()) == 1
        m.relogio.avanca(dias=2)
        await m.rodada()
        assert (await m.ciclo())["proprias"] == 3 and len(m.recebidas()) == 2

    com_mundo(corpo, saidas=saidas_completas())(tmp_path, monkeypatch)


def test_resposta_do_jogador_interrompe_a_sequencia(tmp_path, monkeypatch):
    async def corpo(m):
        m.cog._resposta = lambda guild, mensagem, estagio: asyncio.sleep(0, result=["que bom que respondeu! me conta como foi a semana?"])  # type: ignore[method-assign]
        await m.ausente(1, 11)
        await m.rodada()
        m.relogio.avanca(dias=2)
        await m.rodada()
        assert len(m.recebidas()) == 2
        enviados: list[str] = []
        canal = SimpleNamespace(typing=Dm(m.membros[1]).typing, send=lambda texto, **k: asyncio.sleep(0, result=enviados.append(texto)))
        await m.cog._conversar_na_dm(SimpleNamespace(content="oi! tava sem tempo mesmo, mas tô bem", author=m.membros[1], guild=None, channel=canal))
        assert enviados == ["que bom que respondeu! me conta como foi a semana?"]  # conversa normal
        c = await m.ciclo()
        assert c["estado"] == "respondeu" and c["motivo"] == "replied" and c["retorno_em"] == m.relogio.now
        # a sequência automática PAROU: mesmo com a pessoa sumida por mais tempo, nada sai
        for _ in range(12):
            m.relogio.avanca(dias=5)
            await m.rodada()
        assert len(m.recebidas()) == 2 and (await m.ciclo())["proprias"] == 2

    com_mundo(corpo, saidas=saidas_completas())(tmp_path, monkeypatch)


def test_ausencia_curta_nao_comeca_10_novas_e_so_depois_de_ficar_ativa_o_ciclo_novo(tmp_path, monkeypatch):
    async def corpo(m):
        m.cog._resposta = lambda guild, mensagem, estagio: asyncio.sleep(0, result=["oi!"])  # type: ignore[method-assign]
        await m.ausente(1, 11)
        await m.rodada()
        canal = SimpleNamespace(typing=Dm(m.membros[1]).typing, send=lambda texto, **k: asyncio.sleep(0))
        await m.cog._conversar_na_dm(SimpleNamespace(content="oi, voltei", author=m.membros[1], guild=None, channel=canal))
        retorno = m.relogio.now
        # ficou ativa só 1 dia e sumiu de novo por 15 dias: NÃO abre ciclo novo (e não manda nada)
        m.relogio.avanca(dias=1)
        await m.banco.saudade_msg(G, 1, m.relogio.now)
        m.relogio.avanca(dias=15)
        await m.rodada()
        c = await m.ciclo()
        assert c["ciclo"] == 1 and c["estado"] == "respondeu" and len(m.recebidas()) == 1
        # agora fica ativa de verdade (8 dias seguidos de atividade): o ciclo encerra...
        await m.banco.saudade_msg(G, 1, m.relogio.now)
        await m.rodada()  # marca o retorno
        m.relogio.avanca(dias=8)
        await m.banco.saudade_msg(G, 1, m.relogio.now)
        await m.rodada()
        assert (await m.ciclo())["estado"] == "encerrado"
        # ...mas um ciclo novo só vem com nova ausência longa E depois da pausa (21 dias do último envio)
        m.relogio.avanca(dias=11)
        await m.rodada()
        assert (await m.ciclo())["ciclo"] == 2 and len(m.recebidas()) == 2  # passaram mais de 21 dias do último envio: ciclo novo, mensagem 1
        assert (await m.ciclo())["proprias"] == 1

    com_mundo(corpo, saidas=saidas_completas())(tmp_path, monkeypatch)


def test_voltar_uma_vez_e_sumir_continua_o_mesmo_ciclo(tmp_path, monkeypatch):
    async def corpo(m):
        await m.ausente(1, 11)
        await m.rodada()
        m.relogio.avanca(dias=2)
        await m.rodada()
        m.relogio.avanca(dias=2)
        await m.rodada()
        assert (await m.ciclo())["proprias"] == 3
        # fala UMA vez no servidor (algumas horas depois do último envio) e some de novo
        m.relogio.avanca(horas=3)
        await m.banco.saudade_msg(G, 1, m.relogio.now)
        await m.rodada()
        assert (await m.ciclo())["retorno_em"] == m.relogio.now
        m.relogio.avanca(dias=11)  # ausência longa outra vez
        await m.rodada()
        c = await m.ciclo()
        assert c["ciclo"] == 1 and c["proprias"] == 4  # continuou na 4ª: NÃO começou 10 novas
        assert c["retorno_em"] == 0  # um envio novo zera a contagem do retorno

    com_mundo(corpo, saidas=saidas_completas())(tmp_path, monkeypatch)


def test_pedido_para_parar_encerra_o_ciclo_com_gentileza(tmp_path, monkeypatch):
    async def corpo(m):
        await m.ausente(1, 11)
        await m.rodada()
        enviados: list[str] = []
        canal = SimpleNamespace(typing=Dm(m.membros[1]).typing, send=lambda texto, **k: asyncio.sleep(0, result=enviados.append(texto)))
        await m.cog._conversar_na_dm(SimpleNamespace(content="Por favor, me deixa em paz", author=m.membros[1], guild=None, channel=canal))
        assert enviados and enviados[0] in textos.SAUDADE_PARAR
        c = await m.ciclo()
        assert c["estado"] == "parado" and c["motivo"] == "opted_out"
        assert (await m.banco.saudade_usuario(G, 1))["optout"] == 1
        for _ in range(10):
            m.relogio.avanca(dias=5)
            await m.rodada()
        assert len(m.recebidas()) == 1

    com_mundo(corpo, saidas=saidas_completas())(tmp_path, monkeypatch)


@pytest.mark.parametrize("frase", ["pare", "não tenho interesse em conversar", "não me mande mais nada", "sem interesse", "deixa eu quieto"])
def test_mais_jeitos_de_dizer_que_nao_quer(frase):
    assert cog_mod.quer_parar(frase)


@pytest.mark.parametrize("frase", ["tô bem, só sem tempo", "vou voltar semana que vem", "para mim tá ótimo o servidor"])
def test_conversa_normal_nao_e_pedido_para_parar(frase):
    assert not cog_mod.quer_parar(frase)


def test_dm_fechada_para_o_ciclo_e_falha_da_api_devolve_o_passo(tmp_path, monkeypatch):
    async def corpo(m):
        await m.ausente(1, 11)
        m.membros[1].falha = discord.Forbidden(SimpleNamespace(status=403, reason="Forbidden"), "Cannot send messages to this user")
        await m.rodada()
        c = await m.ciclo()
        assert c["estado"] == "parado" and c["motivo"] == "dm_fechada"
        for _ in range(5):
            m.relogio.avanca(dias=3)
            await m.rodada()
        assert len(m.cerebro.prompts) == 1 and (await m.ciclo())["proprias"] == 1  # não tenta de novo, não gasta IA

    async def corpo_5xx(m):
        await m.ausente(1, 11)
        m.membros[1].falha = discord.HTTPException(SimpleNamespace(status=500, reason="boom"), "erro do Discord")
        await m.rodada()
        c = await m.ciclo()
        assert c["proprias"] == 0 and c["estado"] == "ativo" and json.loads(c["mensagens"]) == []  # passo devolvido
        m.membros[1].falha = None
        m.relogio.avanca(horas=1)
        await m.rodada()
        assert (await m.ciclo())["proprias"] == 1 and len(m.recebidas()) == 1

    com_mundo(corpo, saidas=saidas_completas())(tmp_path, monkeypatch)
    sub = tmp_path / "b"
    sub.mkdir()
    com_mundo(corpo_5xx, saidas=[MSGS[0], MSGS[0]])(sub, monkeypatch)


def test_cerebro_fora_do_ar_nao_gasta_as_10_e_cai_na_frase_pronta_com_limite(tmp_path, monkeypatch):
    async def corpo(m):
        await m.ausente(1, 11)
        for _ in range(3):  # 3 rodadas seguidas sem conseguir escrever
            await m.rodada()
            m.relogio.avanca(horas=1)
        c = await m.ciclo()
        assert c["proprias"] == 0 and len(m.recebidas()) >= 1  # nenhuma das 10 foi gasta
        assert c["prontas"] == 1 and c["mensagens"].startswith('["[pronta] ')
        assert " ".join(m.recebidas()) in [" ".join(f.format(nome="Ana", dias=d, servidor="Vulpus").split("|")) for f in textos.SAUDADE_FRASES[1] for d in range(0, 100)]
        # com o cérebro de volta, a mensagem 1 sai (e é uma das 10)
        m.cerebro.saidas.append(MSGS[0])
        m.relogio.avanca(dias=2)
        await m.rodada()
        assert (await m.ciclo())["proprias"] == 1

    com_mundo(corpo, saidas=[])(tmp_path, monkeypatch)


def test_texto_reprovado_tem_segunda_chance_e_depois_nao_gasta_passo(tmp_path, monkeypatch):
    async def corpo(m):
        await m.ausente(1, 11)
        await m.rodada()  # 1ª tentativa tem @everyone, 2ª está boa
        assert m.recebidas() == [MSGS[0]] and (await m.ciclo())["proprias"] == 1
        m.relogio.avanca(dias=2)
        await m.rodada()  # as duas tentativas reprovadas: nada sai e nenhum passo é gasto
        assert len(m.recebidas()) == 1 and (await m.ciclo())["proprias"] == 1 and (await m.ciclo())["falhas_ia"] == 1

    com_mundo(corpo, saidas=["oi @everyone vem jogar!", MSGS[0], "entra em https://x.com agora", "vc tem que voltar, a culpa é sua"])(tmp_path, monkeypatch)


def test_despedida_nunca_deixa_de_sair_mesmo_sem_cerebro(tmp_path, monkeypatch):
    async def corpo(m):
        await m.ausente(1, 11)
        # 9 mensagens normais já contadas no banco (como se tivessem saído); o cérebro cai justo na 10ª
        await m.banco.ciclo_abrir(G, 1, m.relogio.now - 40 * DIA)
        for k in range(9):
            await m.banco.ciclo_passo(G, 1, 1, k, f"m{k}", f"t{k}", 10, m.relogio.now - 10 * DIA)
        await m.rodada()
        c = await m.ciclo()
        assert c["proprias"] == 10 and c["estado"] == "esgotado"
        texto = " ".join(m.recebidas())
        assert any(texto == " ".join(f.format(nome="Ana", servidor="Vulpus").split("|")) for f in textos.SAUDADE_DESPEDIDA_PRONTA)
        assert "limite" in texto.lower() or "palavras" in texto.lower()

    com_mundo(corpo, saidas=[])(tmp_path, monkeypatch)


def test_horario_de_silencio(tmp_path, monkeypatch):
    async def corpo(m):
        await m.ausente(1, 11)
        m.relogio.avanca(horas=12)  # 3h da manhã de Brasília
        assert datetime.fromtimestamp(m.relogio.now, reng.BRT).hour == 3
        await m.rodada()
        assert m.recebidas() == [] and await m.ciclo() is None  # nem abre o ciclo
        m.relogio.avanca(horas=7)  # 10h
        await m.rodada()
        assert len(m.recebidas()) == 1

    com_mundo(corpo, saidas=saidas_completas())(tmp_path, monkeypatch)


def test_duas_rodadas_ao_mesmo_tempo_nunca_mandam_duas_vezes(tmp_path, monkeypatch):
    async def corpo(m):
        await m.ausente(1, 11)
        await asyncio.gather(m.rodada(), m.rodada(), m.rodada())
        assert len(m.recebidas()) == 1 and (await m.ciclo())["proprias"] == 1 and len(m.cerebro.prompts) == 1

    com_mundo(corpo, saidas=saidas_completas())(tmp_path, monkeypatch)


def test_recurso_desligado_ou_sem_cerebro_mantem_o_comportamento_antigo(tmp_path, monkeypatch):
    frases1 = [" ".join(f.format(nome="Ana", dias=d, servidor="Vulpus").split("|")) for f in textos.SAUDADE_FRASES[1] for d in range(0, 100)]

    async def desligado(m):
        await m.ajuste("saudade_proprias", 0)
        await m.ausente(1, 11)
        await m.rodada()
        assert " ".join(m.recebidas()) in frases1 and await m.ciclo() is None
        assert (await m.banco.saudade_usuario(G, 1))["estagio"] == 1
        assert m.cerebro.prompts == []

    async def sem_cerebro(m):
        m.cerebro.ligado = False
        await m.ausente(1, 11)
        await m.rodada()
        assert " ".join(m.recebidas()) in frases1 and await m.ciclo() is None

    com_mundo(desligado, saidas=saidas_completas())(tmp_path, monkeypatch)
    sub = tmp_path / "b"
    sub.mkdir()
    com_mundo(sem_cerebro, saidas=saidas_completas())(sub, monkeypatch)


def test_so_kitsune_mantem_a_regra_antiga_para_os_outros(tmp_path, monkeypatch):
    async def corpo(m):
        await m.ajuste("saudade_so_kitsune", 1)
        m.cerebro.kitsunes.add(2)
        await m.ausente(1, 11)
        await m.ausente(2, 11)
        await m.rodada()
        assert await m.ciclo(1) is None and (await m.ciclo(2))["proprias"] == 1  # só a Kitsune ganhou a conversa própria
        assert len(m.recebidas(1)) >= 1 and m.recebidas(2) == [MSGS[0]]

    com_mundo(corpo, membros=(1, 2), saidas=saidas_completas())(tmp_path, monkeypatch)


def test_quem_ja_estava_nas_frases_prontas_continua_nelas(tmp_path, monkeypatch):
    async def corpo(m):
        await m.ausente(1, 25)
        await m.banco.saudade_enviada(G, 1, 1, m.relogio.now - 15 * DIA)  # já recebeu o passo 1 do sistema antigo
        await m.rodada()
        assert await m.ciclo() is None  # não abre ciclo próprio no meio do sistema antigo
        assert (await m.banco.saudade_usuario(G, 1))["estagio"] == 2 and m.cerebro.prompts == []

    com_mundo(corpo, saidas=saidas_completas())(tmp_path, monkeypatch)


def test_outras_conversas_nao_sao_afetadas(tmp_path, monkeypatch):
    async def corpo(m):
        # DM de quem nunca recebeu saudade: ignorada como sempre (a conversa normal é com o cérebro/vida)
        enviados: list[str] = []
        canal = SimpleNamespace(typing=Dm(m.membros[1]).typing, send=lambda texto, **k: asyncio.sleep(0, result=enviados.append(texto)))
        await m.cog._conversar_na_dm(SimpleNamespace(content="oi kiza", author=m.membros[1], guild=None, channel=canal))
        assert enviados == [] and await m.ciclo() is None
        # fala no servidor: só registra a atividade (como antes)
        await m.cog.on_message(SimpleNamespace(author=m.membros[1], guild=m.guild, content="bom dia"))
        assert (await m.banco.saudade_usuario(G, 1)) is not None
        assert m.cerebro.prompts == []

    com_mundo(corpo, saidas=saidas_completas())(tmp_path, monkeypatch)


def test_config_chaves_novas_e_defaults():
    for chave in ("saudade_proprias", "saudade_intervalo_dias", "saudade_retorno_dias", "saudade_pausa_dias", "saudade_hora_ini", "saudade_hora_fim", "saudade_so_kitsune"):
        padrao, minimo, maximo, desc = config.AJUSTES[chave]
        assert minimo <= padrao <= maximo and len(desc) > 10
    assert config.AJUSTES["saudade_proprias"][0] == 10
    assert len(textos.SAUDADE_DESPEDIDA_PRONTA) >= 2
    for f in textos.SAUDADE_DESPEDIDA_PRONTA:
        balões = f.format(nome="Ana", servidor="Vulpus").split("|")
        ok, motivo = reng.validar_mensagem(balões, [], True)
        assert ok, (motivo, f)  # o texto de reserva passa pelo mesmo validador do que o modelo escreve
