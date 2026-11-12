"""Reorganização da equipe, fase C: triagem de alertas (descartar ou assumir), thread de provas por caso e resumo no arquivo de casos.

Rode com:  pytest -q tests/test_equipe_triagem.py
"""
import asyncio
from types import SimpleNamespace

import discord
import pytest

from cogs import incidentes as cog_inc
from cogs.incidentes import Incidentes, resumo_do_caso, view_incidente
from database import Banco
from utils import incidentes as regras

G = 5


def rodar(c):
    return asyncio.run(c())


def _acoes(view):
    return [i.item.custom_id.split(":")[2] for i in view.children]


# ------------------------------------------------------------------ botões
def test_descartar_so_aparece_na_triagem_de_alerta_automatico():
    async def c():  # as views do discord.py precisam de um loop rodando
        assert "descartar" in _acoes(view_incidente(1, "pendente", "antixray"))
        assert "descartar" in _acoes(view_incidente(1, "pendente", "antidupe"))
        assert "descartar" not in _acoes(view_incidente(1, "em_analise", "antixray"))  # já está sendo investigado
        assert "descartar" not in _acoes(view_incidente(1, "pendente", "denuncia"))  # denúncia de jogador não é alerta de detector
        assert "descartar" not in _acoes(view_incidente(1, "pendente", "manual"))
        assert "descartar" not in _acoes(view_incidente(1, "pendente"))  # chamada antiga, sem origem
        assert all(len(i.item.custom_id) <= 100 for i in view_incidente(123456, "pendente", "antixray").children)

    rodar(c)


# ------------------------------------------------------------------ resumo
def test_resumo_do_caso_concluido():
    inc = {"id": 39, "origem": "antixray", "categoria": "xray", "alvo_nome": "Exemplo123", "estado": "nao_confirmada", "responsavel_id": 77}
    e = resumo_do_caso(inc, "Minerou com Fortuna e tesouro, sem padrão.", 3, "https://discord.com/channels/1/2/3")
    campos = {f.name: f.value for f in e.fields}
    assert "Caso #39" in e.title and "Exemplo123" in e.title
    assert campos["Conclusão"] == "Não confirmada" and campos["Responsável"] == "<@77>"
    assert campos["Justificativa"].startswith("Minerou") and "3 evidência(s)" in campos["Provas e histórico"] and "discord.com/channels/1/2/3" in campos["Provas e histórico"]
    vazio = resumo_do_caso({**inc, "responsavel_id": 0}, "", 0)
    assert {f.name: f.value for f in vazio.fields}["Responsável"] == "ninguém assumiu"


# ------------------------------------------------------------------ fluxo completo com banco real e canais falsos
class _Thread:
    def __init__(self):
        self.archived = self.locked = False
        self.enviadas = []
        self.id = 4242

    async def send(self, texto, **_kw):
        self.enviadas.append(texto)

    async def edit(self, **kw):
        self.archived = kw.get("archived", self.archived)
        self.locked = kw.get("locked", self.locked)


class _Msg:
    def __init__(self):
        self.id, self.thread, self.jump_url, self.guild = 3, None, "https://discord.com/channels/5/2/3", None
        self.threads_criadas = 0

    async def create_thread(self, name, **_kw):
        self.threads_criadas += 1
        self.thread = _Thread()
        self.nome_da_thread = name
        return self.thread

    async def edit(self, **_kw):
        pass


class _Canal(discord.TextChannel):
    id = 2
    jump_url = ""

    def __init__(self, msg=None):
        self.msg, self.enviadas = msg, []

    async def fetch_message(self, _i):
        return self.msg

    async def send(self, **kw):
        self.enviadas.append(kw)
        return self.msg


class _Resposta:
    def __init__(self):
        self.feita = False

    def is_done(self):
        return self.feita

    async def defer(self, **_kw):
        self.feita = True

    async def send_message(self, *_a, **_kw):
        self.feita = True


class _Membro(discord.Member):
    id = 77  # sombreiam as propriedades do discord.py (sem setter)
    display_name = "Ana"

    def __init__(self):
        pass


def _interacao():
    return SimpleNamespace(user=_Membro(), response=_Resposta(), followup=SimpleNamespace(send=_nada), client=None)


async def _nada(*_a, **_kw):
    return None


def _montar(banco, monkeypatch):
    msg = _Msg()
    canal_inc, arquivo = _Canal(msg), _Canal(msg)
    arquivo.id = 9

    async def nivel(_bot, _m):
        return 2

    monkeypatch.setattr(cog_inc, "nivel_do_membro", nivel)
    guild = SimpleNamespace(get_channel=lambda cid: arquivo if cid == 9 else None, get_thread=lambda _i: None)
    bot = SimpleNamespace(
        banco=banco, get_channel=lambda cid: canal_inc if cid == 2 else None, get_guild=lambda gid: guild if gid == G else None,
        add_dynamic_items=lambda *_a: None,
    )
    cog = Incidentes.__new__(Incidentes)
    cog.bot = bot
    return cog, msg, arquivo


async def _alerta(banco):
    inc, _ = await banco.inc_criar(G, "antixray", "xray", alvo_nome="Exemplo123", descricao="mineração suspeita", dados={"v": 1}, confianca="indicio", grupo="g")
    await banco.inc_guardar_mensagem(inc, 2, 3)
    await banco.set_config(G, "canal_equipe_arquivo_de_casos", "9")
    return inc


def test_descartar_conclui_com_nota_fixa_e_vai_para_o_arquivo(tmp_path, monkeypatch):
    async def c():
        banco = Banco(str(tmp_path / "t.db"))
        await banco.conectar()
        try:
            cog, msg, arquivo = _montar(banco, monkeypatch)
            inc = await _alerta(banco)
            await cog.clicou(_interacao(), inc, "descartar")
            atual = await banco.inc_obter(inc)
            assert atual["estado"] == "nao_confirmada"
            historico = await banco.inc_historico(inc)
            assert any(h["acao"] == "estado" and h["nota"] == regras.NOTA_DESCARTE for h in historico)  # a justificativa não precisou de modal
            assert len(arquivo.enviadas) == 1
            resumo = arquivo.enviadas[0]["embed"]
            assert "Caso #" in resumo.title and {f.name: f.value for f in resumo.fields}["Justificativa"] == regras.NOTA_DESCARTE
            assert msg.threads_criadas == 0  # descartar não abre thread de provas
        finally:
            await banco.fechar()

    rodar(c)


def test_assumir_abre_uma_thread_de_provas_e_concluir_arquiva_e_fecha(tmp_path, monkeypatch):
    async def c():
        banco = Banco(str(tmp_path / "t.db"))
        await banco.conectar()
        try:
            cog, msg, arquivo = _montar(banco, monkeypatch)
            inc = await _alerta(banco)
            await cog.clicou(_interacao(), inc, "assumir")
            assert (await banco.inc_obter(inc))["estado"] == "em_analise" and msg.threads_criadas == 1
            assert msg.nome_da_thread == "Provas · #1 · Exemplo123" and "Provas deste caso" in msg.thread.enviadas[0]
            await cog.clicou(_interacao(), inc, "assumir")  # clicar de novo não duplica a thread
            assert msg.threads_criadas == 1
            # concluir: resumo no arquivo e thread fechada
            await cog.aplicar_estado(_interacao(), inc, "confirmada", "Mineração direta aos diamantes, três vezes, com vídeo.")
            assert len(arquivo.enviadas) == 1 and msg.thread.archived and msg.thread.locked
            assert "Mineração direta" in {f.name: f.value for f in arquivo.enviadas[0]["embed"].fields}["Justificativa"]
            # reabrir: a thread volta a aceitar provas
            await cog.aplicar_estado(_interacao(), inc, "em_analise", "")
            assert not msg.thread.archived and not msg.thread.locked and msg.threads_criadas == 1
        finally:
            await banco.fechar()

    rodar(c)


def test_conclusao_sem_justificativa_continua_barrada(tmp_path, monkeypatch):
    async def c():
        banco = Banco(str(tmp_path / "t.db"))
        await banco.conectar()
        try:
            cog, _msg, arquivo = _montar(banco, monkeypatch)
            inc = await _alerta(banco)
            await cog.aplicar_estado(_interacao(), inc, "confirmada", "")
            assert (await banco.inc_obter(inc))["estado"] == "pendente" and arquivo.enviadas == []  # nada vai para o arquivo
        finally:
            await banco.fechar()

    rodar(c)


@pytest.mark.parametrize("estado", regras.ESTADOS_CONCLUSAO)
def test_toda_conclusao_vai_para_o_arquivo_de_casos(estado):
    src = open(cog_inc.__file__, encoding="utf-8").read()
    assert "if estado in regras.ESTADOS_CONCLUSAO:" in src and estado in regras.ESTADOS
