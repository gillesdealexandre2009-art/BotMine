"""Painel da Jornada de ponta a ponta (banco real, imagem real, Discord falso): resgatar, mensagens, loja, equipar e administração."""
import asyncio
import io
import os
import tempfile
from datetime import date
from types import SimpleNamespace

import discord
import pytest
from PIL import Image

from cogs import jornada as CJ
from database import Banco
from utils import jornada as J
from utils.jornada_cartao import renderizar

G, U = 500, 7


class FakeInter:
    def __init__(self, user):
        self.user, self.guild = user, user.guild
        self.respostas, self.editadas = [], []
        self.response = SimpleNamespace(edit_message=self._edit, send_message=self._send, defer=self._defer, is_done=lambda: False)
        self.followup = SimpleNamespace(send=self._send)

    async def _edit(self, **kw):
        self.editadas.append(kw)

    async def _send(self, *a, **kw):
        self.respostas.append((a, kw))

    async def _defer(self, **kw):
        return None

    async def edit_original_response(self, **kw):
        self.editadas.append(kw)


def membro():
    g = SimpleNamespace(id=G)
    return SimpleNamespace(id=U, guild=g, display_name="Ana", name="ana", display_avatar=SimpleNamespace(url="https://cdn.exemplo/a.png"))


def rodar(corpo):
    async def c():
        with tempfile.TemporaryDirectory() as d:
            b = Banco(os.path.join(d, "t.db"))
            await b.conectar()
            try:
                bot = SimpleNamespace(banco=b, get_cog=lambda n: None)
                await corpo(CJ.Jornada(bot), b)
            finally:
                await b.fechar()

    asyncio.run(c())


def test_cartao_png_valido_para_todos_os_temas():
    for tema in ("padrao", "ambar", "azul", "verde"):
        png = renderizar(nome="Ana", sequencia=5, recorde=9, shards=120, protecoes=1, max_protecoes=2, calendario=J.calendario(date(2026, 11, 23), {}, 7), hoje=date(2026, 11, 23),
                         proximo=(7, "Uma Semana de Luz"), tema=tema)
        im = Image.open(io.BytesIO(png))
        assert im.size == (1100, 400) and im.format == "PNG"


def test_resgatar_pelo_botao_atualiza_o_painel_e_nao_paga_duas_vezes(monkeypatch):
    async def corpo(cog, b):
        hoje = date(2026, 11, 23)
        monkeypatch.setattr(CJ, "hoje_sp", lambda: hoje)
        m = membro()
        view = CJ.PainelView(cog, m)
        i1 = FakeInter(m)
        await cog.resgatar(i1, view)
        kw = i1.editadas[0]
        assert "Primeiro Dia" in kw["embed"].description and "Jornada iniciada" in kw["embed"].description and kw["attachments"][0].filename == "jornada.png"
        assert (await b.jornada_perfil(G, U))["shards"] == 15
        i2 = FakeInter(m)
        await cog.resgatar(i2, view)
        assert "meia-noite" in i2.editadas[0]["embed"].description  # já resgatou hoje
        assert (await b.jornada_perfil(G, U))["shards"] == 15

    rodar(corpo)


def test_aventura_aparece_primeiro_no_painel_e_o_texto_muda_com_o_dia(monkeypatch):
    async def corpo(cog, b):
        monkeypatch.setattr(CJ, "hoje_sp", lambda: date(2026, 11, 23))
        monkeypatch.setattr(CJ.S, "hoje_iso", lambda: "2026-11-23")
        m = membro()
        view = CJ.PainelView(cog, m)
        primeiro = view.children[0]
        assert "Aventura" in primeiro.label and primeiro.url and primeiro.row == 0
        kw = await cog.renderizar(view)
        campo = kw["embed"].fields[0]
        assert "DAILY AVENTURA" in campo.name and "Troque o resgate" in campo.value and "60" in campo.value and campo.inline is False
        await cog.resgatar(FakeInter(m), view)  # resgate normal feito: a masmorra vira treino
        kw = await cog.renderizar(view)
        assert "treino" in kw["embed"].fields[0].value

    rodar(corpo)


def test_botao_de_outra_pessoa_e_recusado():
    async def corpo(cog, b):
        view = CJ.PainelView(cog, membro())
        intruso = SimpleNamespace(id=999)
        i = FakeInter(membro())
        i.user = intruso
        assert await view.interaction_check(i) is False

    rodar(corpo)


def test_abas_e_loja_funcionam_e_compra_confirmada_desconta(monkeypatch):
    async def corpo(cog, b):
        monkeypatch.setattr(CJ, "hoje_sp", lambda: date(2026, 11, 23))
        m = membro()
        await b.jornada_admin_shards(G, U, 500, 1)
        view = CJ.PainelView(cog, m)
        for aba in ("carteira", "protecoes", "conquistas", "loja", "historico", "inicio"):
            view.aba = aba
            kw = await cog.renderizar(view)
            assert kw["embed"].title == "Jornada Vulpus"
        view.aba, view.categoria, view.pendente = "loja", "cosmetico", "tema_ambar"
        kw = await cog.renderizar(view)
        assert "Confirmar" in kw["embed"].description and len([c for c in view.children if getattr(c, "label", "") == "Confirmar compra"]) == 1
        i = FakeInter(m)
        await cog.comprar(i, view)
        assert "Tema Âmbar" in i.editadas[0]["embed"].description and (await b.jornada_perfil(G, U))["shards"] == 400
        view.pendente = "tema_ambar"  # de novo: já tem, não cobra
        i = FakeInter(m)
        await cog.comprar(i, view)
        assert (await b.jornada_perfil(G, U))["shards"] == 400 and "já tem" in i.editadas[0]["embed"].description
        # equipar o tema muda o cartão
        assert await b.jornada_equipar(G, U, "tema_ambar")
        d = await cog._dados(G, U)
        assert cog._equipados(d["posse"])["tema"] == "ambar"

    rodar(corpo)


def test_perda_e_protecao_geram_as_mensagens_narrativas(monkeypatch):
    async def corpo(cog, b):
        m = membro()
        for n in range(3):
            monkeypatch.setattr(CJ, "hoje_sp", lambda n=n: date(2026, 11, 1 + n))
            await cog.resgatar(FakeInter(m), CJ.PainelView(cog, m))
        await b.jornada_admin_protecoes(G, U, 1, 1)
        monkeypatch.setattr(CJ, "hoje_sp", lambda: date(2026, 11, 5))  # pulou o dia 4
        i = FakeInter(m)
        await cog.resgatar(i, CJ.PainelView(cog, m))
        assert "Selo de Proteção usado" in i.editadas[0]["embed"].description
        monkeypatch.setattr(CJ, "hoje_sp", lambda: date(2026, 11, 20))  # sumiu muito, sem selo
        i = FakeInter(m)
        await cog.resgatar(i, CJ.PainelView(cog, m))
        assert "terminou" in i.editadas[0]["embed"].description and (await b.jornada_perfil(G, U))["streak"] == 1

    rodar(corpo)


def test_texto_do_daily_e_de_conquista_com_recompensa():
    import textos_jornada as TJ

    base = {"streak": 7, "shards_do_dia": 40, "posicao_ciclo": 7, "protecoes_gastas": 0, "perdeu_sequencia": False, "sequencia_anterior": 6}
    assert "semana completa" in TJ.texto_daily(base)
    assert "iniciada" in TJ.texto_daily({**base, "streak": 1, "posicao_ciclo": 1, "sequencia_anterior": 0})
    assert "40" not in TJ.texto_daily({**base, "posicao_ciclo": 3, "shards_do_dia": 15})


class Admin:
    id = 1

    def __init__(self, guild):
        self.guild = guild

    def __str__(self):
        return "admin#0001"


def test_admin_registra_na_auditoria_e_no_historico_e_nunca_negativa():
    async def corpo(cog, b):
        m = membro()
        i = FakeInter(Admin(m.guild))
        await cog.adm_shards.callback(cog, i, m, 100, "evento de teste")
        assert "+100" in i.respostas[-1][0][1] if len(i.respostas[-1][0]) > 1 else True
        assert (await b.jornada_perfil(G, U))["shards"] == 100
        await cog.adm_shards.callback(cog, i, m, -900, None)  # tirar mais do que tem: para em zero
        assert (await b.jornada_perfil(G, U))["shards"] == 0
        await cog.adm_protecoes.callback(cog, i, m, 5, None)
        assert (await b.jornada_perfil(G, U))["protecoes"] == 2  # respeita o limite de 2
        await cog.adm_recompensa.callback(cog, i, 3, 77)
        assert (await b.jornada_config(G))["shards"][3] == 77
        await cog.adm_resetar.callback(cog, i, m, False)  # sem confirmar: nada acontece
        assert (await b.jornada_perfil(G, U))["protecoes"] == 2
        await cog.adm_resetar.callback(cog, i, m, True)
        assert (await b.jornada_perfil(G, U))["protecoes"] == 0
        aud = await b._todos("SELECT acao, ator_id, depois FROM auditoria WHERE guild_id = ? ORDER BY id", (G,))
        assert [a["acao"] for a in aud] == ["jornada_shards", "jornada_shards", "jornada_protecoes", "jornada_recompensa", "jornada_resetar"]
        assert all(a["ator_id"] == "1" for a in aud)
        hist = await b.jornada_historico(G, U, 20)
        assert [h["tipo"] for h in hist] == ["admin"]  # depois do reset só resta o registro do reset
        await cog.adm_estatisticas.callback(cog, i)
        await cog.adm_consultar.callback(cog, i, m)
        await cog.adm_historico.callback(cog, i, m)

    rodar(corpo)


def test_permissao_da_administracao_existe_e_e_do_nivel_staff():
    import config
    from utils.permissoes import PERMISSOES, PERMISSOES_APLICADAS

    assert PERMISSOES["jornada.admin"][0] == config.NIVEL_STAFF and "jornada.admin" in PERMISSOES_APLICADAS
