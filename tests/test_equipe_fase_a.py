"""Reorganização da equipe, fase A: logs separados (punições x decisões), sessão única do modo Staff e alertas repetidos juntos.

Rode com:  pytest -q tests/test_equipe_fase_a.py
"""
import asyncio
from types import SimpleNamespace

import discord

from cogs_minecraft import embeds
from database import Banco
from utils import helpers

G = 7


def rodar(c):
    return asyncio.run(c())


# ------------------------------------------------------------------ logs: punição x decisão
class _Canal(discord.TextChannel):  # só para o isinstance; não conecta em nada
    def __init__(self):
        self.enviados = []

    def permissions_for(self, _m):
        return SimpleNamespace(send_messages=True, view_channel=True)

    async def send(self, **kw):
        self.enviados.append(kw)


def _mundo(ids_config):
    canais = {cid: _Canal() for cid in set(ids_config.values())}

    class Banco_:
        async def get_config_int(self, _g, chave):
            return ids_config.get(chave)

    guild = SimpleNamespace(id=G, me=object(), get_channel=lambda cid: canais.get(cid))
    return SimpleNamespace(banco=Banco_()), guild, canais


def test_log_de_moderacao_vai_para_punicoes_e_o_de_atendimento_para_decisoes():
    bot, guild, canais = _mundo({"canal_equipe_logs_punicoes": 11, "canal_equipe_registro_decisoes": 22})

    async def c():
        e = discord.Embed(title="x")
        await helpers.enviar_log(bot, guild, "logs_mod", embed=e)  # padrão: punição
        await helpers.enviar_log(bot, guild, "logs_mod", embed=e, espelho="decisoes")  # ticket, denúncia, corte, rank
        await helpers.enviar_log(bot, guild, "logs_gerais", embed=e, espelho="decisoes")  # só logs_mod é espelhado

    rodar(c)
    assert len(canais[11].enviados) == 1 and len(canais[22].enviados) == 1


def test_sem_o_canal_de_decisoes_nada_quebra_e_nada_vai_para_punicoes():
    bot, guild, canais = _mundo({"canal_equipe_logs_punicoes": 11})
    rodar(lambda: helpers.enviar_log(bot, guild, "logs_mod", embed=discord.Embed(title="x"), espelho="decisoes"))
    assert canais[11].enviados == []  # um ticket fechado não pode cair no canal de punições


def test_os_chamadores_de_atendimento_pedem_o_espelho_de_decisoes():
    from pathlib import Path

    raiz = Path(__file__).resolve().parent.parent
    assert 'espelho="decisoes"' in (raiz / "cogs/tickets.py").read_text(encoding="utf-8")
    assert (raiz / "cogs/fidelidade.py").read_text(encoding="utf-8").count('espelho="decisoes"') == 3
    assert 'espelho="decisoes"' in (raiz / "cogs/corte.py").read_text(encoding="utf-8")
    # punições (moderação, automod, honeypot) continuam no espelho padrão
    assert 'espelho=' not in (raiz / "cogs/moderacao.py").read_text(encoding="utf-8")


# ------------------------------------------------------------------ modo Staff: uma mensagem por sessão
def test_sessao_do_modo_staff_vira_uma_mensagem_com_visitas_e_duracao():
    ctx = embeds.Contexto()
    s = embeds.SessaoModoStaff("Shebutler", "helper_header", inicio=1_700_000_000)
    aberto = embeds.montar_sessao_modo(s, ctx)
    assert "está no modo Staff" in aberto.description and "(Header Helper)" in aberto.description
    campos = {f.name: f.value for f in aberto.fields}
    assert campos["Duração"] == "em andamento" and campos["Jogadores visitados"] == "ninguém" and "Término" not in campos
    s.visitou("GodTrollzin")
    s.visitou("Thaelzwz")
    s.visitou("GodTrollzin")
    s.encerrar(1560)
    fechado = embeds.montar_sessao_modo(s, ctx)
    campos = {f.name: f.value for f in fechado.fields}
    assert "usou o modo Staff por **26min**" in fechado.description
    assert campos["Duração"] == "26min" and campos["Término"] == f"<t:{1_700_000_000 + 1560}:t>"
    assert campos["Jogadores visitados (2)"] == "GodTrollzin (2x), Thaelzwz"


def test_sessao_sem_inicio_conhecido_nao_inventa_horario():
    s = embeds.SessaoModoStaff("Ana", "", inicio=0)  # o bot reiniciou no meio da sessão
    s.encerrar(60)
    nomes = [f.name for f in embeds.montar_sessao_modo(s, embeds.Contexto()).fields]
    assert "Início" not in nomes and "Término" not in nomes


def test_a_ponte_nao_manda_mais_uma_mensagem_por_evento_do_modo_staff():
    from pathlib import Path

    src = (Path(__file__).resolve().parent.parent / "cogs_minecraft/ponte.py").read_text(encoding="utf-8")
    assert "_sessao_modo_staff(gid, ev)" in src and "self._sessoes_modo" in src


# ------------------------------------------------------------------ alertas automáticos repetidos
def _alerta(banco, origem="antixray", alvo="StivizinBR", grupo="", categoria="xray", alvo_id=""):
    return banco.inc_criar(G, origem, categoria, alvo_id=alvo_id, alvo_nome=alvo, descricao="mineração suspeita", dados={"v": 1}, confianca="indicio", grupo=grupo)


def test_alerta_repetido_do_mesmo_jogador_entra_no_incidente_aberto(tmp_path):
    async def c():
        banco = Banco(str(tmp_path / "t.db"))
        await banco.conectar()
        try:
            a, novo_a = await _alerta(banco, grupo="s1")
            b, novo_b = await _alerta(banco, grupo="s2")  # outro grupo, mesmo jogador e categoria
            assert novo_a and not novo_b and a == b
            assert len(await banco.inc_evidencias(a)) == 1
            outro, novo_o = await _alerta(banco, alvo="GodTrollzin")
            assert novo_o and outro != a  # outro jogador: incidente separado
            dupe, novo_d = await _alerta(banco, origem="antidupe", categoria="dupe")
            assert novo_d and dupe not in (a, outro)  # outra origem: separado
        finally:
            await banco.fechar()

    rodar(c)


def test_incidente_concluido_ou_antigo_nao_recebe_alerta_novo(tmp_path):
    async def c():
        banco = Banco(str(tmp_path / "t.db"))
        await banco.conectar()
        try:
            a, _ = await _alerta(banco)
            ok, _m = await banco.inc_mudar_estado(a, "nao_confirmada", "Staff", "falso positivo, minerou com tesouro")
            assert ok
            b, novo = await _alerta(banco)
            assert novo and b != a  # o caso anterior foi encerrado: o alerta novo abre outro
            async with banco._tx() as conn:  # sem atividade há mais de 12 h
                await conn.execute("UPDATE incidentes SET atualizado_em = atualizado_em - ? WHERE id = ?", (13 * 3600, b))
            d, novo_d = await _alerta(banco)
            assert novo_d and d != b
        finally:
            await banco.fechar()

    rodar(c)


def test_denuncia_de_jogador_nunca_e_unida(tmp_path):
    async def c():
        banco = Banco(str(tmp_path / "t.db"))
        await banco.conectar()
        try:
            x, _ = await banco.inc_criar(G, "denuncia", "xray", denunciante_id="mc-1", denunciante_nome="Ana", alvo_nome="Bia", descricao="vi indo direto aos diamantes")
            y, novo = await banco.inc_criar(G, "denuncia", "xray", denunciante_id="mc-3", denunciante_nome="Caio", alvo_nome="Bia", descricao="também vi, estava lá")
            assert novo and x != y  # cada denunciante é uma voz; quem relaciona é a staff
        finally:
            await banco.fechar()

    rodar(c)
