"""Aula de humanidade da Kiza: lógica pura (comandos digitados, notas, níveis, bloco de lições, cena/juiz em JSON, imagem), banco (cenas, jogadas, lições,
provas) e o cog com banco de verdade e um cérebro de mentira. Prova a lógica e a fiação, NÃO as respostas reais do modelo."""
import asyncio
import json
import types

import discord

import config
from cogs import aula as cog_aula
from cogs.cerebro import Cerebro, PERSONA
from database import Banco
from utils import aula as A

PROF = 1532908192269602958
G = 111


# ------------------------------------------------------------------ lógica pura
def test_interpretar_comandos_e_atalhos_do_privado():
    assert A.interpretar("aula") == ("menu", "")
    assert A.interpretar("!Progresso") == ("progresso", "")
    assert A.interpretar("lições") == ("licoes", "")
    assert A.interpretar("Prova") == ("prova", "")
    assert A.interpretar("o que aprendeu") == ("aprendi", "")
    assert A.interpretar("sair") == ("sair", "")
    assert A.interpretar("dica: reage antes de explicar") == ("dica", "reage antes de explicar")
    assert A.interpretar("certo: eita, que dia") == ("certo", "eita, que dia")
    assert A.interpretar("cena: um amigo perdeu tudo") == ("cena", "um amigo perdeu tudo")
    assert A.interpretar("nova: humor") == ("nova_cat", "humor")
    assert A.interpretar("nova") == ("nova", "")
    # conversa normal = fala da pessoa na cena (nunca vira comando por acidente)
    assert A.interpretar("oi kiza, tudo bem?") == ("fala", "oi kiza, tudo bem?")
    assert A.interpretar("aula de ontem foi boa")[0] == "fala"


def vs(*pares):
    return [{"categoria": c, "veredito": v, "criado_em": i} for i, (c, v) in enumerate(pares)]


def test_notas_por_categoria_e_nivel_exigem_treino():
    v = vs(*[("papo", "boa")] * 10, ("humor", "editada"), ("humor", "boa"))
    notas = A.nota_categorias(v)
    assert notas["papo"] == 100 and notas["humor"] is None  # humor: só 2 avaliadas, ainda sem nota
    assert A.nota_geral(notas) == 100
    assert A.nivel_geral(100, 5) == 0 and A.nivel_geral(100, 16) == 2  # tem que treinar para subir, mesmo acertando tudo
    assert A.nivel_geral(100, 400) == 6 and A.nivel_geral(None, 400) == 0
    assert A.sequencia_de_boas(vs(("papo", "editada"), ("papo", "boa"), ("papo", "boa"))) == 2
    assert A.nota_categorias(vs(*[("papo", "editada")] * 3))["papo"] == 35
    assert len(A.serie_evolucao(v, pontos=5)) == 5


def test_bloco_de_licoes_prioriza_o_que_tem_a_ver_com_a_conversa():
    licoes = [{"id": 1000, "tipo": "dica", "categoria": "", "contexto": "", "ruim": "", "boa": "", "texto": "recente qualquer coisa numero 1000"}]
    licoes += [{"id": i, "tipo": "dica", "categoria": "", "contexto": "", "ruim": "", "boa": "", "texto": f"regra de enchimento {i}"} for i in range(60, 5, -1)]
    licoes.append({"id": 1, "tipo": "dica", "categoria": "", "contexto": "", "ruim": "", "boa": "", "texto": "se perguntarem do creeper, finja susto"})  # a mais antiga
    sem = A.bloco_licoes(licoes, "bom dia")
    com = A.bloco_licoes(licoes, "vi um creeper enorme ontem")
    assert "creeper" not in sem and "creeper" in com  # lição antiga volta quando o assunto volta
    assert len(com) <= A.LIMITE_BLOCO
    assert A.bloco_licoes([]) == ""
    ex = A.bloco_licoes([{"id": 3, "tipo": "correcao", "categoria": "", "contexto": "vc é robô?", "ruim": "Sou uma IA", "boa": "sou a kiza kkk", "texto": "sem manual"}], "robô")
    assert "NÃO: Sou uma IA" in ex and "SIM: sou a kiza kkk" in ex and "sem manual" in ex
    sem_boa = A.bloco_licoes([{"id": 4, "tipo": "correcao", "categoria": "", "contexto": "x", "ruim": "ruim", "boa": "", "texto": "regra"}])
    assert "NÃO:" not in sem_boa and "regra" in sem_boa  # correção ainda sem o 'certo': só a regra


def test_cena_juiz_e_semelhanca():
    cena = A.ler_cena_json('claro! {"titulo": "Dia ruim", "situacao": "Caio perdeu", "quem": "Caio", "fala": "perdi tudo"} espero que sirva')
    assert cena == {"titulo": "Dia ruim", "situacao": "Caio perdeu", "quem": "Caio", "fala": "perdi tudo"}
    assert A.ler_cena_json("sem json") is None and A.ler_cena_json('{"titulo": "x"}') is None and A.ler_cena_json(None) is None
    assert A.ler_juiz("SIM\nreagiu antes de explicar") == (True, "reagiu antes de explicar")
    assert A.ler_juiz("Não.\nformal demais")[0] is False and A.ler_juiz("talvez")[0] is None and A.ler_juiz("")[0] is None
    assert A.semelhanca("oi tudo bem", "oi tudo bem") == 1.0 and A.semelhanca("oi", "tchau") == 0.0
    assert A.dificuldade_para(None) == 0 and A.dificuldade_para(70) == 1 and A.dificuldade_para(95) == 2


def test_cenas_base_cobrem_todas_as_categorias_e_nao_repetem_na_hora():
    assert {c.categoria for c in A.CENAS_BASE} == set(A.CATEGORIAS)
    primeira = A.cena_base_sorteada("humor", [])
    for _ in range(20):
        assert A.cena_base_sorteada("humor", [primeira.titulo]).titulo != primeira.titulo


def test_imagem_de_progresso_e_png_e_prompts_tem_os_dados():
    v = vs(*[("papo", "boa")] * 6, *[("empatia", "dica")] * 4)
    notas = A.nota_categorias(v)
    png = A.imagem_progresso(notas, A.contagem_por_categoria(v), A.serie_evolucao(v), 1, A.nota_geral(notas), {"dica": 2, "exemplo": 1, "correcao": 1}, len(v), 6, (3, 5))
    assert png[:8] == b"\x89PNG\r\n\x1a\n" and len(png) > 5000
    sem_prova = A.imagem_progresso({}, {}, [], 0, None, {}, 0, 0)
    assert sem_prova[:4] == b"\x89PNG"
    p = A.prompt_resposta("Caio perdeu um duelo", "Caio", [("oi", "e aí")], "perdi tudo", ["menos formal"])
    assert "Caio perdeu um duelo" in p and "Kiza: e aí" in p and "perdi tudo" in p and "menos formal" in p
    assert "Para virar" in A.proximo_nivel_texto(1, 20, 3) and "máximo" in A.proximo_nivel_texto(6, 100, 99)


# ------------------------------------------------------------------ configuração e comandos
def test_fiacao_da_aula_na_configuracao_e_nos_comandos():
    assert PROF in config.AULA_PROFESSORES and "aula" in config.COGS_PADRAO
    assert config.AJUSTES["aula_aplicar"][0] == 1
    from cogs.cerebro import Cerebro as C

    assert C.aula.parent.name == "memoria" and {c.name for c in C.aula.commands} == {"iniciar", "progresso", "licoes", "prova"}



# ------------------------------------------------------------------ banco
def rodar(coro_fn, tmp_path):
    async def c():
        banco = Banco(str(tmp_path / "t.db"))
        await banco.conectar()
        try:
            return await coro_fn(banco)
        finally:
            await banco.fechar()

    return asyncio.run(c())


def test_banco_cenas_jogadas_licoes_e_provas(tmp_path):
    async def c(b):
        c1 = await b.aula_cena_criar(PROF, "papo", "T1", "sit 1", "Lu", "base")
        c2 = await b.aula_cena_criar(PROF, "humor", "T2", "sit 2", "Gui", "ia")
        assert (await b.aula_cena(c1))["fim"] is not None  # abrir cena nova fecha a anterior
        assert (await b.aula_cena_ativa(PROF))["id"] == c2
        t1 = await b.aula_turno_criar(c2, 1, "humor", "oi", "e aí", 10)
        t2 = await b.aula_turno_criar(c2, 1, "humor", "oi", "fala", 11)  # nova tentativa da mesma fala
        t3 = await b.aula_turno_criar(c2, 2, "humor", "kkk", "rs", 12)
        hist = await b.aula_turnos_da_cena(c2)
        assert [h["id"] for h in hist] == [t2, t3]  # só a última tentativa de cada fala
        assert (await b.aula_turno_por_mensagem(11))["id"] == t2 and (await b.aula_ultimo_turno(c2))["id"] == t3
        await b.aula_turno_atualizar(t1, veredito="refeita")
        await b.aula_turno_atualizar(t2, kiza="fala editada", veredito="editada")
        assert [(v["categoria"], v["veredito"]) for v in await b.aula_vereditos()] == [("humor", "refeita"), ("humor", "editada")]
        l1 = await b.aula_licao_criar("correcao", "papo", contexto="vc é robô?", ruim="Sou uma IA", texto="sem manual")
        await b.aula_licao_criar("dica", texto="reaja antes de explicar")
        l3 = await b.aula_licao_criar("exemplo", "papo", contexto="oi", boa="eae")
        assert await b.aula_licao_completar("vc é robô?", "sou a kiza kkk") is True
        assert await b.aula_licao_completar("vc é robô?", "outra") is False  # já completa
        assert (await b.aula_licao(l1))["boa"] == "sou a kiza kkk"
        await b.aula_licao_editar(l3, boa="eae, tudo certo?")
        assert (await b.aula_licao(l3))["boa"] == "eae, tudo certo?"
        await b.aula_licao_apagar(l3)
        assert await b.aula_licao(l3) is None and len(await b.aula_licoes()) == 2
        cont = await b.aula_contagens()
        assert cont["dica"] == 1 and cont["correcao"] == 1 and cont["exemplo"] == 0 and cont["cenas"] == 2 and cont["jogadas"] == 3
        await b.aula_prova_salvar(5, 3, 2, 0)
        await b.aula_prova_salvar(5, 5, 0, 0)
        assert [(p["seguiu"], p["total"]) for p in await b.aula_provas()] == [(3, 5), (5, 5)]

    rodar(c, tmp_path)


# ------------------------------------------------------------------ cog (banco real, cérebro e Discord de mentira)
class Canal:
    def __init__(self):
        self.enviados: list[dict] = []
        self.recipient = types.SimpleNamespace(id=PROF)

    async def send(self, content=None, **kw):
        self.enviados.append({"content": content, **kw})
        return types.SimpleNamespace(id=1000 + len(self.enviados))

    def typing(self):
        class Digitando:
            async def __aenter__(self_inner):
                return None

            async def __aexit__(self_inner, *a):
                return False

        return Digitando()

    async def fetch_message(self, _id):
        raise discord.NotFound(types.SimpleNamespace(status=404, reason="x"), "x")


class CerebroFalso:
    """Responde por tipo de pedido: cena (JSON), variação, juiz, resumo e a resposta da Kiza. Guarda o `extra` recebido."""

    def __init__(self, juiz="SIM\naplicou"):
        self.chamadas: list[tuple[str, str, str]] = []
        self.juiz = juiz

    async def _chamar_api(self, sistema, conversa, max_tokens=0, timeout=0, esforco="low", guild_id=0, extra="", so_gratis=False):
        self.chamadas.append((sistema[:30], conversa, extra))
        if sistema == A.SISTEMA_CENAS:
            return json.dumps({"titulo": "Perdeu o duelo", "situacao": "Caio perdeu um duelo", "quem": "Caio", "fala": "perdi tudo mano"})
        if sistema == A.SISTEMA_VARIACAO:
            return "cara acabei de perder todos os meus itens"
        if sistema == A.SISTEMA_JUIZ:
            return self.juiz
        if extra == A.SISTEMA_RESUMO:
            return "- eu reajo antes de explicar\n- falo curto"
        return "eita, que azar\nquer desabafar?"


def montar(banco, cerebro=None):
    cerebro = cerebro or CerebroFalso()
    cogs = {}
    bot = types.SimpleNamespace(banco=banco, guilds=[types.SimpleNamespace(id=G, owner_id=777)], get_cog=lambda n: cogs.get(n))
    cog = cog_aula.Aula(bot)
    cogs["Aula"], cogs["Cerebro"] = cog, cerebro
    return cog, cerebro, bot


def test_professor_so_o_dono_e_os_configurados(tmp_path):
    async def c(b):
        cog, _c, _b = montar(b)
        assert cog.professor(PROF) and cog.professor(777)  # configurado e dono do servidor
        assert not cog.professor(42)

    rodar(c, tmp_path)


def test_nova_cena_cria_cena_e_a_kiza_responde_com_botoes(tmp_path):
    async def c(b):
        cog, cer, _b = montar(b)
        canal = Canal()
        await cog.nova_cena(canal, PROF, "empatia")
        cena = await b.aula_cena_ativa(PROF)
        assert cena["categoria"] == "empatia" and cena["origem"] == "ia" and cena["quem"] == "Caio"
        assert len(canal.enviados) == 2  # a cena e a resposta dela
        resposta = canal.enviados[1]
        assert isinstance(resposta["view"], cog_aula.TurnoView) and "eita, que azar" in resposta["embed"].description
        turno = await b.aula_ultimo_turno(int(cena["id"]))
        assert turno["pessoa"] == "perdi tudo mano" and turno["mensagem_id"] == 1002 and turno["kiza"] == "eita, que azar\nquer desabafar?"
        # a resposta da aula leva o jeito humano no prompt
        assert any(ex == A.JEITO_HUMANO for _s, _c2, ex in cer.chamadas if ex)

    rodar(c, tmp_path)


def test_sem_cerebro_cai_na_cena_base_e_avisa_sem_gravar_jogada(tmp_path):
    async def c(b):
        class Mudo(CerebroFalso):
            async def _chamar_api(self, *a, **k):
                return None

        cog, _c, _b = montar(b, Mudo())
        canal = Canal()
        await cog.nova_cena(canal, PROF, "humor")
        cena = await b.aula_cena_ativa(PROF)
        assert cena["origem"] == "base" and cena["categoria"] == "humor"
        assert "sem cérebro" in canal.enviados[-1]["content"]
        assert await b.aula_ultimo_turno(int(cena["id"])) is None

    rodar(c, tmp_path)


def test_dica_corrigir_e_certo_salvam_a_licao_e_refazem(tmp_path):
    async def c(b):
        cog, cer, _b = montar(b)
        canal = Canal()
        await cog.nova_cena(canal, PROF, "empatia")
        cena = await b.aula_cena_ativa(PROF)
        turno = await b.aula_ultimo_turno(int(cena["id"]))
        await cog.ensinar_e_refazer(canal, PROF, turno, "não dê conselho antes de ouvir", "dica")
        dicas = await b.aula_licoes(tipo="dica")
        assert len(dicas) == 1 and dicas[0]["texto"] == "não dê conselho antes de ouvir" and dicas[0]["contexto"] == "perdi tudo mano"
        assert (await b.aula_turno(int(turno["id"])))["veredito"] == "dica"
        novo = await b.aula_ultimo_turno(int(cena["id"]))
        assert novo["id"] != turno["id"] and novo["ordem"] == turno["ordem"]  # outra tentativa da MESMA fala
        assert "não dê conselho antes de ouvir" in cer.chamadas[-1][1]  # o ajuste foi pedido ao modelo
        await cog.ensinar_e_refazer(canal, PROF, novo, "muito longa", "corrigir")
        corr = await b.aula_licoes(tipo="correcao")
        assert corr[0]["ruim"] == novo["kiza"] and corr[0]["boa"] == "" and corr[0]["texto"] == "muito longa"
        ultimo = await b.aula_ultimo_turno(int(cena["id"]))
        await cog._editar_turno(canal, ultimo, "poxa, sinto muito\nquer falar?")
        assert (await b.aula_turno(int(ultimo["id"])))["veredito"] == "editada" and (await b.aula_turno(int(ultimo["id"])))["kiza"] == "poxa, sinto muito\nquer falar?"
        assert len(await b.aula_licoes(tipo="correcao")) == 2
        await cog.ensinar_e_refazer(canal, PROF, ultimo, "   ", "dica")  # vazio não salva
        assert len(await b.aula_licoes(tipo="dica")) == 1

    rodar(c, tmp_path)


def test_mensagem_no_privado_so_vale_para_o_professor_e_dentro_da_aula(tmp_path):
    async def c(b):
        cog, _c, _b = montar(b)

        def msg(autor, texto, canal):
            return types.SimpleNamespace(guild=None, author=types.SimpleNamespace(id=autor, bot=False), content=texto, channel=canal)

        canal = Canal()
        await cog.on_message(msg(42, "aula", canal))  # não é professor
        await cog.on_message(msg(PROF, "oi tudo bem?", canal))  # professor mas sem aula: conversa normal, ignora
        assert canal.enviados == []
        await cog.on_message(msg(PROF, "aula", canal))
        assert len(canal.enviados) == 1 and isinstance(canal.enviados[0]["view"], cog_aula.MenuView)
        await cog.on_message(msg(PROF, "nova: humor", canal))
        cena = await b.aula_cena_ativa(PROF)
        assert cena is not None and cena["categoria"] == "humor"
        antes = len(canal.enviados)
        await cog.on_message(msg(PROF, "kkkk e agora?", canal))  # fala da pessoa na cena
        assert len(canal.enviados) == antes + 1
        assert (await b.aula_ultimo_turno(int(cena["id"])))["ordem"] == 2
        await cog.on_message(msg(PROF, "sair", canal))
        assert await b.aula_cena_ativa(PROF) is None

    rodar(c, tmp_path)


def test_prova_testa_em_situacao_nova_conta_e_guarda(tmp_path):
    async def c(b):
        cog, cer, _b = montar(b)
        canal = Canal()
        await cog.prova(canal, PROF)
        assert "pelo menos **uma lição" in canal.enviados[-1]["content"]  # sem lição não tem prova
        await b.aula_licao_criar("correcao", "papo", contexto="vc é robô?", ruim="Sou uma inteligência artificial", boa="sou a kiza kkk", texto="sem manual")
        await b.aula_licao_criar("dica", "empatia", contexto="to mal", texto="ouça antes de aconselhar")
        await b.aula_licao_criar("dica", texto="regra sem situação")  # sem situação não dá para testar
        await cog.prova(canal, PROF)
        provas = await b.aula_provas()
        assert len(provas) == 1 and provas[0]["total"] == 2 and provas[0]["seguiu"] == 2 and provas[0]["errou"] == 0
        campos = canal.enviados[-1]["embed"].fields
        assert len(campos) == 2 and all("✅ Aplicou" in f.name for f in campos)
        assert any("cara acabei de perder" in f.value for f in campos)  # a fala usada na prova é a NOVA, não a original
        assert "2 de 2" in canal.enviados[-1]["embed"].description

    rodar(c, tmp_path)


def test_prova_marca_erro_quando_o_juiz_reprova_ou_ela_repete_o_erro(tmp_path):
    async def c(b):
        cog, cer, _b = montar(b, CerebroFalso(juiz="NAO\nformal demais"))
        await b.aula_licao_criar("dica", "empatia", contexto="to mal", texto="ouça antes de aconselhar")
        await b.aula_licao_criar("correcao", "papo", contexto="oi", ruim="eita, que azar quer desabafar", boa="eae")  # a resposta "nova" é igual ao erro antigo
        canal = Canal()
        await cog.prova(canal, PROF)
        p = (await b.aula_provas())[0]
        assert p["errou"] == 2 and p["seguiu"] == 0
        assert "❌" in canal.enviados[-1]["embed"].fields[0].name

        class SemJuiz(CerebroFalso):
            async def _chamar_api(self, sistema, *a, **k):
                return None if sistema == A.SISTEMA_JUIZ else await super()._chamar_api(sistema, *a, **k)

        cog2, _c, _b = montar(b, SemJuiz())
        await cog2.prova(canal, PROF)
        ultima = (await b.aula_provas())[-1]
        # sem avaliador não inventa acerto; já repetir quase igual o erro corrigido conta como erro mesmo sem juiz
        assert ultima["sem_juiz"] == 1 and ultima["errou"] == 1 and ultima["seguiu"] == 0

    rodar(c, tmp_path)


def test_aprendi_explica_e_sem_cerebro_lista_as_regras(tmp_path):
    async def c(b):
        cog, _c, _b = montar(b)
        canal = Canal()
        await cog.aprendi(canal)
        assert "Ainda não aprendi nada" in canal.enviados[-1]["content"]
        await b.aula_licao_criar("dica", texto="reaja antes de explicar")
        await cog.aprendi(canal)
        assert "eu reajo antes de explicar" in canal.enviados[-1]["embed"].description

        class Mudo(CerebroFalso):
            async def _chamar_api(self, *a, **k):
                return None

        cog2, _c, _b = montar(b, Mudo())
        await cog2.aprendi(canal)
        assert "reaja antes de explicar" in canal.enviados[-1]["embed"].description

    rodar(c, tmp_path)


def test_progresso_manda_embed_com_imagem_e_provas(tmp_path):
    async def c(b):
        cog, _c, _b = montar(b)
        cena = await b.aula_cena_criar(PROF, "papo", "t", "s", "Lu", "base")
        for i in range(4):
            t = await b.aula_turno_criar(cena, i + 1, "papo", "oi", "e aí")
            await b.aula_turno_atualizar(t, veredito="boa")
        await b.aula_prova_salvar(5, 4, 1, 0)
        canal = Canal()
        await cog.enviar_progresso(canal)
        env = canal.enviados[-1]
        assert env["file"].filename == "progresso.png" and env["embed"].image.url == "attachment://progresso.png"
        nomes = [f.name for f in env["embed"].fields]
        assert any("Provas" in n for n in nomes) and any("Cenas" in n for n in nomes)

    rodar(c, tmp_path)


# ------------------------------------------------------------------ as lições chegam em TODA conversa da Kiza
def test_licoes_entram_no_prompt_do_cerebro_em_qualquer_lugar(tmp_path):
    async def c(b):
        cog, _cer, bot = montar(b)
        cerebro = Cerebro(bot)
        assert await cerebro._com_licoes("", "oi", G) == ""  # sem lições: nada muda
        await b.aula_licao_criar("dica", texto="nunca fale como manual")
        cog.limpar_cache()
        extra = await cerebro._com_licoes("BASE", "vi um creeper", G)
        assert extra.startswith("BASE") and "nunca fale como manual" in extra and cerebro.metricas["aula_licoes"] == 1
        # desligar pelo ajuste (aula_aplicar = 0) tira do prompt
        await b.definir_ajuste(G, "aula_aplicar", 0)
        cog.limpar_cache()
        assert await cerebro._com_licoes("BASE", "x", G) == "BASE"
        # o chamador real: PERSONA recebe as lições no `extra`, outro sistema (ex.: cena) não
        await b.definir_ajuste(G, "aula_aplicar", 1)
        cog.limpar_cache()
        recebidos = []

        async def anthropic(sistema, conversa, mt, to, esf, gid, extra):
            recebidos.append((sistema == PERSONA, extra))
            return "ok"

        cerebro._chamar_anthropic = anthropic  # type: ignore[assignment]
        await cerebro._chamar_api(PERSONA, "oi", guild_id=G)
        await cerebro._chamar_api("outro sistema", "oi", guild_id=G)
        assert "nunca fale como manual" in recebidos[0][1] and recebidos[1][1] == ""
        # sem o cog da aula (teste, desligado): o chat segue normal
        bot.get_cog = lambda n: None
        assert await cerebro._com_licoes("BASE", "x", G) == "BASE"

    rodar(c, tmp_path)


def test_contador_de_uso_das_licoes_e_gravado_e_somado(tmp_path):
    async def c(b):
        cog, _c, _b = montar(b)
        await b.aula_licao_criar("dica", texto="regra")
        for _ in range(25):
            await cog.bloco_global(G, "x")
        assert await cog.total_de_usos() == 25  # 20 já gravados + 5 em memória

    rodar(c, tmp_path)
