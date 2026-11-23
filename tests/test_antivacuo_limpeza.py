"""Antivácuo (regras puras e cog) e limpeza de inativos (só relatório, sem nenhum caminho de expulsão)."""
import asyncio
import random
from pathlib import Path
from types import SimpleNamespace

import pytest

from utils import antivacuo as AV
from utils import limpeza as L

RAIZ = Path(__file__).resolve().parent.parent


# ------------------------------------------------------------------ antivácuo
@pytest.mark.parametrize("texto,tipo", [
    ("Bom dia", "bom_dia"), ("bomm diaaa!", "bom_dia"), ("boa noite gente", "boa_noite"), ("Boa tarde 😊", "boa_tarde"), ("oiii", "oi"), ("Olá", "oi"),
    ("e aí", "oi"), ("salve", "oi"), ("alguém aí?", "alguem"), ("boa madrugada", "boa_madrugada"),
])
def test_reconhece_cumprimentos_soltos(texto, tipo):
    assert AV.tipo_cumprimento(texto) == tipo


@pytest.mark.parametrize("texto", [
    "bom dia, preciso de ajuda com o servidor", "oi https://discord.gg/x", "oi <@123>", "", "   ", "alguém sabe como entra no mine?", "bom dia\npreciso de ajuda",
    "a" * 40, "opa quero comprar kitsune",
])
def test_nao_trata_pergunta_link_menção_ou_texto_longo_como_cumprimento(texto):
    assert AV.tipo_cumprimento(texto) is None


def test_resposta_usa_o_nome_e_nao_repete_a_ultima():
    rng = random.Random(1)
    t1, v1 = AV.escolher_resposta("boa_noite", "Ana", "", rng)
    assert "Ana" in t1 and "noite" in t1.lower()
    for _ in range(20):
        _t, v = AV.escolher_resposta("boa_noite", "Ana", v1, rng)
        assert v != v1


def test_limites_por_pessoa_e_teto_por_canal():
    lim = AV.Limites()
    assert lim.pode(1, 10, 1000, 3, 2) == (True, "")
    lim.registrar(1, 10, 1000)
    assert lim.pode(1, 10, 1000 + 3600, 3, 2) == (False, "pessoa")  # a mesma pessoa só a cada 3 horas
    assert lim.pode(1, 10, 1000 + 3 * 3600, 3, 2) == (True, "")
    lim2 = AV.Limites()
    lim2.registrar(1, 10, 1000)
    lim2.registrar(1, 11, 1100)
    assert lim2.pode(1, 12, 1200, 3, 2) == (False, "canal")  # teto de 2 por hora no canal
    assert lim2.pode(2, 12, 1200, 3, 2) == (True, "")  # outro canal tem a própria conta
    assert lim2.pode(1, 12, 1000 + 3700, 3, 2) == (True, "")  # passou 1 hora


def test_faixa_de_horario_inclusive_virando_a_noite():
    assert AV.na_faixa(10, 9, 23) and not AV.na_faixa(23, 9, 23) and not AV.na_faixa(3, 9, 23)
    assert AV.na_faixa(23, 22, 6) and AV.na_faixa(3, 22, 6) and not AV.na_faixa(12, 22, 6)


class _Canal:
    def __init__(self, cid):
        self.id, self.historico = cid, []

    async def history(self, limit=None, after=None):
        for m in self.historico:
            yield m


def _msg(canal, texto, autor=10, bot=False, referencia=None, respondidas=None):
    respostas = respondidas if respondidas is not None else []

    async def reply(txt, **kw):
        respostas.append((txt, kw))

    return SimpleNamespace(
        guild=SimpleNamespace(id=900), author=SimpleNamespace(id=autor, bot=bot, display_name="Ana", name="ana"), reference=referencia, mentions=[],
        attachments=[], content=texto, channel=canal, reply=reply, respostas=respostas,
    )


def test_cog_so_olha_canal_ligado_e_so_responde_se_ninguem_respondeu(monkeypatch):
    from cogs import antivacuo as cog_av

    async def corpo():
        canal = _Canal(5)

        class Banco:
            ligado = False

            async def kiza_modulo_ligado(self, g, chave):
                return self.ligado

            async def kiza_modulo_config(self, g, chave):
                return {"canal_id": 5, "hora_ini": 0, "hora_fim": 24, "espera_s": 45, "limite_pessoa_horas": 3, "teto_hora": 6}

        banco = Banco()
        cog = cog_av.Antivacuo(SimpleNamespace(banco=banco))
        monkeypatch.setattr(cog, "_hora_brt", lambda: 12)

        async def sem_espera(_s):
            return None

        monkeypatch.setattr(cog, "_dormir", sem_espera)
        m = _msg(canal, "boa noite")
        await cog.on_message(m)  # módulo DESLIGADO: nem é lido
        await asyncio.sleep(0)
        assert m.respostas == [] and cog._pendentes == 0
        banco.ligado = True
        cog.esquecer(900)
        outro = _msg(_Canal(99), "boa noite")
        await cog.on_message(outro)  # outro canal: ignorado
        assert cog._pendentes == 0
        await cog.on_message(m)
        for _ in range(5):
            await asyncio.sleep(0)
        assert len(m.respostas) == 1 and "Ana" in m.respostas[0][0] and m.respostas[0][1]["mention_author"] is False
        # alguém respondeu durante a espera: a Kiza fica quieta
        canal2 = _Canal(5)
        canal2.historico = [SimpleNamespace(author=SimpleNamespace(id=77, bot=False))]
        m2 = _msg(canal2, "oi", autor=11)
        await cog.on_message(m2)
        for _ in range(5):
            await asyncio.sleep(0)
        assert m2.respostas == []
        # resposta a alguém, com menção ou anexo: nunca é cumprimento solto
        for extra in ({"referencia": object()},):
            m3 = _msg(canal, "oi", autor=12, **extra)
            await cog.on_message(m3)
            assert cog._pendentes == 0

    asyncio.run(corpo())


# ------------------------------------------------------------------ limpeza (só relatório)
AGORA = 10_000_000
DIA = 86400


def cand(**kw):
    base = dict(user_id=1, entrou_em=AGORA - 200 * DIA, ativo_em=AGORA - 100 * DIA, avisado=True)
    base.update(kw)
    return L.Candidato(**base)


@pytest.mark.parametrize("kw,motivo", [
    ({"bot": True}, "bot"), ({"isento": True}, "isento"), ({"entrou_em": AGORA - 10 * DIA}, "novo"), ({"cargo_especial": True}, "cargo_especial"),
    ({"vinculado_mc": True}, "vinculado_mc"), ({"ativo_em": 0}, "sem_registro"), ({"ativo_em": AGORA - 5 * DIA}, "ativo"),
    ({"avisado": False}, "sem_aviso"), ({}, "inativo"),
])
def test_classificacao_protege_todo_mundo_menos_o_inativo_avisado(kw, motivo):
    assert L.classificar(cand(**kw), AGORA, 45)[0] == motivo


def test_resumo_so_conta_e_lista_amostra():
    lista = [cand(user_id=i) for i in range(1, 4)] + [cand(user_id=9, bot=True), cand(user_id=10, avisado=False)]
    r = L.resumir(lista, AGORA, 45, amostra=2)
    assert r["total"] == 5 and r["seriam_removidos"] == 3 and r["amostra"] == [1, 2] and r["por_motivo"]["bot"] == 1
    t = L.texto_relatorio(r, 45, 7)
    assert "MODO RELATÓRIO" in t and "ninguém foi avisado, tirado ou mexido" in t


def test_nenhum_caminho_de_expulsao_na_limpeza():
    for arquivo in ("utils/limpeza.py", "cogs/limpeza_inativos.py"):
        codigo = (RAIZ / arquivo).read_text(encoding="utf-8")
        assert ".kick(" not in codigo and ".ban(" not in codigo and ".send(" not in codigo  # nem expulsa, nem bane, nem manda DM


def test_ajustes_de_limpeza_e_ativacao_dos_cogs():
    import config

    assert config.AJUSTES["limpeza_dias"][0] == 45 and "antivacuo" in config.COGS_PADRAO and "limpeza_inativos" in config.COGS_PADRAO
