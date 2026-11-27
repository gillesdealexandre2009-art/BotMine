import asyncio
import time
from types import SimpleNamespace

import textos
from cogs.cerebro import Cerebro, limpar_resposta, sem_cringe


def novo_cerebro() -> Cerebro:
    return Cerebro(SimpleNamespace())


def test_sem_cringe():
    assert sem_cringe("oi *abana a cauda* tudo bem?") == "oi tudo bem?"
    assert sem_cringe("oi, raposinha, e aí") == "oi, e aí"
    assert "uwu" not in sem_cringe("que fofo uwu")
    assert sem_cringe("isso é **importante**") == "isso é **importante**"  # negrito de verdade não some


def test_limpar_resposta_aplica_sem_cringe_e_descarta_balao_vazio():
    baloes, fatos = limpar_resposta("*ri*\noi, raposinha!\n#lembrar: tem um gato chamado Pipoca")
    assert baloes == ["oi!"] and fatos == ["tem um gato chamado Pipoca"]


def test_pausa_por_limite():
    c = novo_cerebro()
    assert not c._pausado("chat")
    c._pausas["chat"] = time.monotonic() + 30
    assert c._pausado("chat") and not c._pausado("desenho")
    c._pausas["chat"] = time.monotonic() - 1
    assert not c._pausado("chat")


def test_cache_reaproveita_faq_e_nao_guarda_memoria_alheia():
    c = novo_cerebro()
    chamadas = []

    async def falsa(sistema, conversa, *a, **k):
        chamadas.append(1)
        return "ganha com /daily, drops e bump\n#lembrar: gosta de caudas"

    c._chamar_api = falsa  # type: ignore[method-assign]
    msg = SimpleNamespace(clean_content="Kiza, como ganho caudas?")

    async def cenario():
        a = await c._com_cache(msg, "ctx")
        b = await c._com_cache(SimpleNamespace(clean_content="kiza como ganho CAUDAS?"), "ctx")
        return a, b

    a, b = asyncio.run(cenario())
    assert len(chamadas) == 1 and c.metricas["cache"] == 1
    assert "#lembrar" in a and "#lembrar" not in b  # a memória de uma pessoa não vaza para a outra


def test_papo_nao_vai_para_o_cache():
    c = novo_cerebro()
    n = []

    async def falsa(sistema, conversa, *a, **k):
        n.append(1)
        return "tô bem"

    c._chamar_api = falsa  # type: ignore[method-assign]

    async def cenario():
        for _ in range(2):
            await c._com_cache(SimpleNamespace(clean_content="kiza como foi seu dia?"), "ctx")

    asyncio.run(cenario())
    assert len(n) == 2


def test_resumo_status_sem_chave(monkeypatch):
    import config

    monkeypatch.setattr(config, "CEREBRO_API_KEY", "")
    monkeypatch.setattr(config, "ANTHROPIC_API_KEY", "")
    assert "desligado" in novo_cerebro().resumo_status()


def test_resposta_fixa_nao_repete_em_sequencia():
    textos._RECENTES.clear()
    vistas = [textos.resposta_fixa("kiza tchau") for _ in range(len(textos.CONVERSA_TCHAU))]
    assert len(set(vistas)) == len(textos.CONVERSA_TCHAU)  # esgota a lista antes de repetir


def test_sem_chave_anthropic_responde_pela_cadeia_de_provedores(monkeypatch):
    """Sem chave da Anthropic (ou com ela recusada) a Kiza responde pelos provedores gratuitos, em vez de cair nas frases fixas."""
    from cerebro import provedores as P

    monkeypatch.setattr("config.CEREBRO_API_KEY", "")
    monkeypatch.setattr("config.ANTHROPIC_API_KEY", "")
    monkeypatch.setenv("GOOGLE_API_KEY", "AIzaFAKE")
    chamadas = []

    async def postar(url, cab, corpo):
        chamadas.append(corpo["messages"][0]["content"][:20])
        return 200, {}, {"choices": [{"message": {"content": "<thought>penso</thought>oi! tudo certo"}}], "usage": {}}

    c = novo_cerebro()
    c._rot = P.Roteador(P.montar_cadeia({"GOOGLE_API_KEY": "AIzaFAKE"}), {"GOOGLE_API_KEY": "AIzaFAKE"}, postar=postar)
    assert c._tem_cerebro()
    assert asyncio.run(c._chamar_api("SISTEMA", "oi", guild_id=0)) == "oi! tudo certo"
    assert chamadas == ["SISTEMA"] and c.metricas["via_google"] == 1
    assert "google:gemini-3.1-flash-lite" in c.resumo_status()


def test_sem_nenhuma_chave_continua_desligado(monkeypatch):
    monkeypatch.setattr("config.CEREBRO_API_KEY", "")
    monkeypatch.setattr("config.ANTHROPIC_API_KEY", "")
    for v in ("GOOGLE_API_KEY", "NVIDIA_API_KEY", "GROQ_API_KEY", "OPENROUTER_API_KEY", "VERCEL_AI_GATEWAY_KEY"):
        monkeypatch.delenv(v, raising=False)
    c = novo_cerebro()
    assert not c._tem_cerebro() and "desligado" in c.resumo_status()
    assert asyncio.run(c._chamar_api("S", "oi")) is None


def test_enxugar_deixa_a_resposta_curta_mesmo_que_o_modelo_escreva_demais():
    from cogs.cerebro import PERSONA, enxugar

    longo = ["isso é uma frase bem longa que o modelo escreveu. e mais uma frase sobre o mesmo assunto que não acaba mais. e outra ainda para encher.", "segundo balão", "terceiro"]
    papo = enxugar(longo, ajuda=False)
    assert len(papo) == 1 and len(papo[0]) <= 140 and papo[0].endswith(".")  # 1 balão, corta no fim de uma frase
    ajuda = enxugar(["a" * 200, "b" * 200, "c" * 200, "d" * 200], ajuda=True)
    assert len(ajuda) <= 3 and sum(len(x) for x in ajuda) <= 345
    assert enxugar(["oi!"], ajuda=False) == ["oi!"] and enxugar([], ajuda=True) == []
    # a persona manda ser curta, não fingir ser gente e não rebater provocação
    assert "CURTO, sempre" in PERSONA and "NÃO finja ter corpo ou rotina humana" in PERSONA and "NÃO rebata" in PERSONA
    assert "lanchinho de madrugada" not in PERSONA and "dormir até tarde" not in PERSONA and "Provoca de leve" not in PERSONA


def test_enxugar_deixa_mais_longo_quando_a_pessoa_pede_para_explicar():
    from cogs.cerebro import RE_DETALHE, enxugar
    from utils.helpers import sem_acento

    for pedido in ("Não entendi, detalha mais", "me fala todos os minérios do jogo", "explica passo a passo", "me explique isso"):
        assert RE_DETALHE.search(sem_acento(pedido)), pedido
    for papo in ("kiza qual seu bioma favorito?", "oi, tudo bem?"):
        assert not RE_DETALHE.search(sem_acento(papo)), papo
    baloes = [f"item {i}: " + "x" * 120 for i in range(8)]
    assert len(enxugar(baloes, ajuda=True)) <= 3
    longo = enxugar(baloes, ajuda=True, detalhe=True)
    assert 3 < len(longo) <= 5 and sum(len(b) for b in longo) <= 805
    from cogs.cerebro import PERSONA

    assert "EXCEÇÃO: se a pessoa pedir para explicar" in PERSONA and 'nunca diga "não sou enciclopédia"' in PERSONA


def test_persona_doce_gentil_curiosa_e_sem_a_provocacao_da_nagatoro():
    from cogs.cerebro import CHATEADA_S, PERSONA

    for trecho in ("Doce, gentil e acolhedora", "com DELICADEZA", "Curiosa de verdade", "Espontânea", "NÃO é provocadora nem debochada", "companhia agradável e confiável"):
        assert trecho in PERSONA, trecho
    assert "humor seco" not in PERSONA and "rápida no gatilho" not in PERSONA
    assert "Hayase Nagatoro" in PERSONA  # o visual continua o mesmo (não mexi na aparência)
    assert CHATEADA_S == 300  # chateada por pouco tempo, sem rancor
