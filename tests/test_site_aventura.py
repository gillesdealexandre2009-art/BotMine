"""Forgotten Depths (API): Daily compartilhado, extração atômica, teto diário, morte sem perder a sequência, anti-duplicação, anti-pulo e expiração."""
import asyncio
import os
import tempfile
import time
from types import SimpleNamespace
from unittest.mock import patch

from aiohttp import web
from aiohttp.test_utils import TestClient, TestServer

import site_api
from database import Banco
from utils import aventura as A
from utils import aventura_servico as S

G, ANA = 1, 10
TOKEN = "token-da-ana-1234567890"
H = {"Authorization": f"Bearer {TOKEN}"}
LENTO = 10 * 60 * 1000


class EconomiaFalsa:
    """Mesmo contrato do cog Economia (resgatar_caudas_info), usando o banco de verdade."""

    def __init__(self, banco):
        self.banco = banco

    async def resgatar_caudas_info(self, guild, membro):
        hoje, ontem = S.hoje_iso(), "0000-00-00"
        r = await self.banco.resgatar_daily(guild.id, membro.id, hoje, ontem, base=100, passo=10, streak_max=7, bonus_pct=0)
        return (r, "ok") if r else None


def rodar(corpo):
    async def c():
        with tempfile.TemporaryDirectory() as d:
            b = Banco(os.path.join(d, "t.db"))
            await b.conectar()
            await b.sessao_criar(TOKEN, G, ANA, "Ana", "", "-", 3600)
            membro = SimpleNamespace(id=ANA)
            guild = SimpleNamespace(id=G, members=[membro], emojis=[], get_member=lambda u: membro if u == ANA else None, get_role=lambda r: None, get_channel=lambda c: None)
            economia = EconomiaFalsa(b)
            bot = SimpleNamespace(banco=b, application_id=9, guilds=[guild], get_guild=lambda g: guild if g == G else None,
                                  get_cog=lambda n: economia if n == "Economia" else None)
            app = web.Application()
            site_api.registrar(app, bot)
            cliente = TestClient(TestServer(app))
            await cliente.start_server()
            try:
                with patch.dict(os.environ, {"MC_SITE_URL": "https://site.teste"}):
                    await corpo(cliente, b, bot, guild)
            finally:
                await cliente.close()
                await b.fechar()

    asyncio.run(c())


async def post(cliente, rota, corpo):
    r = await cliente.post(f"/painel/api/aventura/{rota}", json=corpo, headers=H)
    return r.status, await r.json()


async def estado(cliente):
    r = await cliente.get("/painel/api/aventura/estado", headers=H)
    return r.status, await r.json()


async def liberar_tempo(b, pid):
    await b._exec("UPDATE aventura_partidas SET ultimo_ckpt = 0 WHERE id = ?", (pid,))  # como se tivesse passado tempo de sobra


async def limpar(cliente, b, partida, ate_chefe=False, ate_n=None):
    """Joga a masmorra como um jogador honesto e lento: sala por sala, em ordem de distância. Devolve a lista de salas limpas."""
    m = A.gerar(partida["semente"])
    ordem = sorted((s for s in m["salas"] if s["id"] != 0 and (ate_chefe or s["tipo"] != "chefe")), key=lambda s: (s["dist"], s["id"]))
    feitas = []
    for s in ordem:
        if ate_n is not None and len(feitas) >= ate_n:
            break
        # só limpa sala vizinha de uma já limpa (a ordem por distância garante isso numa árvore; em ciclo também)
        await liberar_tempo(b, partida["id"])
        rel = A.ofertas(partida["semente"], s["id"])[0] if s["tipo"] == "recompensa" else None
        st, d = await post(cliente, "sala", {"id": partida["id"], "sala": s["id"], "hp": 6, "hp_max": 6, "reliquia": rel})
        assert st == 200, (s, d)
        feitas.append(s["id"])
    return feitas


def test_sem_sessao_e_modo_invalido():
    async def corpo(cliente, b, bot, guild):
        r = await cliente.get("/painel/api/aventura/estado")
        assert r.status == 401
        st, d = await post(cliente, "iniciar", {"modo": "hack"})
        assert st == 400
        assert (await cliente.options("/painel/api/aventura/estado")).status == 204

    rodar(corpo)


def test_fluxo_extracao_paga_uma_vez_e_consome_o_daily():
    async def corpo(cliente, b, bot, guild):
        st, d = await estado(cliente)
        assert st == 200 and d["daily"]["disponivel"] and d["limite"] == {"dia": 60, "usado": 0, "restante": 60, "bonus_vitoria": 10} and d["ativa"] is None
        st, d = await post(cliente, "iniciar", {"modo": "daily"})
        assert st == 200 and d["masmorra"]["chefe"] > 0
        p = d["partida"]
        # outra partida ao mesmo tempo: não
        st, e = await post(cliente, "iniciar", {"modo": "livre"})
        assert st == 409 and e["erro"] == "ja_ativa"
        st, d2 = await estado(cliente)
        assert d2["ativa"]["id"] == p["id"] and d2["daily"]["motivo"] == "em_andamento" and not d2["daily"]["disponivel"]
        # com a partida de hoje ativa, o Daily tradicional ainda não foi pago (só no fim)
        assert (await b.obter_perfil(G, ANA))["daily_ultimo"] != S.hoje_iso()
        # pressa: sala dada como limpa na hora
        m = A.gerar(p["semente"])
        primeira = next(s for s in m["salas"] if 0 in s["viz"] and s["tipo"] in ("combate", "desafio"))
        st, e = await post(cliente, "sala", {"id": p["id"], "sala": primeira["id"], "hp": 6, "hp_max": 6})
        assert st == 409 and e["erro"] == "rapido_demais"
        # pulo: sala que não é vizinha de nenhuma limpa
        longe = max(m["salas"], key=lambda s: s["dist"])["id"]
        await liberar_tempo(b, p["id"])
        st, e = await post(cliente, "sala", {"id": p["id"], "sala": longe, "hp": 6, "hp_max": 6})
        assert st == 409 and e["erro"] == "sala_inacessivel"
        # jogo honesto até o fim das salas comuns
        feitas = await limpar(cliente, b, p)
        st, d3 = await estado(cliente)
        esperado = sum(s["valor"] for s in m["salas"] if s["id"] in feitas)
        assert d3["ativa"]["acumulado"] == esperado and d3["ativa"]["salas_limpas"] == len(feitas)
        # vitória sem chefe limpo: não
        st, e = await post(cliente, "finalizar", {"id": p["id"], "desfecho": "vitoria"})
        assert st == 409 and e["erro"] == "chefe_vivo"
        # extrair sem confirmar: não
        st, e = await post(cliente, "finalizar", {"id": p["id"], "desfecho": "extrair"})
        assert st == 400 and e["erro"] == "confirmacao"
        saldo0 = (await b.obter_perfil(G, ANA))["saldo"]
        st, f = await post(cliente, "finalizar", {"id": p["id"], "desfecho": "extrair", "confirmar": True})
        garantido = min(esperado, 60)
        assert st == 200 and f["partida"]["estado"] == "extraida" and f["partida"]["garantido"] == garantido and f["partida"]["perdido"] == 0
        assert f["daily"]["caudas_base"] == 100 and f["daily"]["shards"] > 0 and f["sequencia"] == 1
        saldo1 = (await b.obter_perfil(G, ANA))["saldo"]
        assert saldo1 == saldo0 + garantido + 100
        # repetir o fim (duplo clique, replay): devolve o mesmo resultado e NÃO paga de novo
        st, f2 = await post(cliente, "finalizar", {"id": p["id"], "desfecho": "extrair", "confirmar": True})
        assert st == 200 and f2["partida"]["garantido"] == garantido
        assert (await b.obter_perfil(G, ANA))["saldo"] == saldo1
        st, f3 = await post(cliente, "finalizar", {"id": p["id"], "desfecho": "morte"})  # mudar de ideia depois de fechada: nada muda
        assert f3["partida"]["estado"] == "extraida" and (await b.obter_perfil(G, ANA))["saldo"] == saldo1
        # sala em partida encerrada: não
        st, e = await post(cliente, "sala", {"id": p["id"], "sala": 1, "hp": 6, "hp_max": 6})
        assert st == 409 and e["erro"] == "partida_encerrada"
        # o Daily de hoje foi consumido: nem aventura nem o resgate tradicional pagam de novo
        st, e = await post(cliente, "iniciar", {"modo": "daily"})
        assert st == 409 and e["erro"] == "daily_feito"
        assert await b.resgatar_daily(G, ANA, S.hoje_iso(), "x", 100, 10, 7, 0) is None
        assert await b.jornada_resgatar(G, ANA, __import__("cogs.jornada", fromlist=["hoje_sp"]).hoje_sp()) is None
        assert (await b.aventura_dia_usado(G, ANA, S.hoje_iso())) == garantido
        perfil = (await estado(cliente))[1]["perfil"]
        assert perfil["partidas"] == 1 and perfil["extracoes"] == 1 and perfil["caudas_total"] == garantido

    rodar(corpo)


def test_morte_perde_so_o_temporario_e_mantem_a_sequencia():
    async def corpo(cliente, b, bot, guild):
        st, d = await post(cliente, "iniciar", {"modo": "daily"})
        p = d["partida"]
        await limpar(cliente, b, p, ate_n=3)
        saldo0 = (await b.obter_perfil(G, ANA))["saldo"]
        acumulado = (await estado(cliente))[1]["ativa"]["acumulado"]
        assert acumulado > 0
        st, f = await post(cliente, "finalizar", {"id": p["id"], "desfecho": "morte"})
        assert st == 200 and f["partida"]["estado"] == "morte" and f["partida"]["garantido"] == 0 and f["partida"]["perdido"] == acumulado
        # a Aventura não pagou nada, mas o Daily de hoje (100 base) e a sequência foram pagos
        assert (await b.obter_perfil(G, ANA))["saldo"] == saldo0 + 100 and f["sequencia"] == 1 and f["daily"]["streak_caudas"] == 1
        assert (await b.aventura_dia_usado(G, ANA, S.hoje_iso())) == 0
        perfil = (await estado(cliente))[1]["perfil"]
        assert perfil["mortes"] == 1 and perfil["caudas_total"] == 0

    rodar(corpo)


def test_vitoria_paga_bonus_dentro_do_teto_e_teto_configuravel():
    async def corpo(cliente, b, bot, guild):
        await b.definir_ajuste(G, "aventura_limite_dia", 25)
        st, d = await post(cliente, "iniciar", {"modo": "daily"})
        p = d["partida"]
        feitas = await limpar(cliente, b, p, ate_chefe=True)
        m = A.gerar(p["semente"])
        assert m["chefe"] in feitas
        saldo0 = (await b.obter_perfil(G, ANA))["saldo"]
        st, f = await post(cliente, "finalizar", {"id": p["id"], "desfecho": "vitoria"})
        total = sum(s["valor"] for s in m["salas"] if s["id"] in feitas) + 10
        assert st == 200 and f["partida"]["estado"] == "vitoria" and f["partida"]["garantido"] == 25 and f["partida"]["limitado"] == total - 25
        assert (await b.obter_perfil(G, ANA))["saldo"] == saldo0 + 25 + 100
        assert f["limite"] == {"dia": 25, "usado": 25, "restante": 0}
        perfil = (await estado(cliente))[1]
        assert perfil["perfil"]["vitorias"] == 1 and perfil["perfil"]["melhor_salas"] == len(feitas)
        ids = {c["id"] for c in perfil["conquistas"] if c["ok"]}
        assert {"primeira_descida", "vencedor"} <= ids

    rodar(corpo)


def test_treino_livre_nao_paga_nem_gasta_o_daily():
    async def corpo(cliente, b, bot, guild):
        st, d = await post(cliente, "iniciar", {"modo": "livre"})
        p = d["partida"]
        await limpar(cliente, b, p, ate_n=2)
        saldo0 = (await b.obter_perfil(G, ANA))["saldo"]
        st, f = await post(cliente, "finalizar", {"id": p["id"], "desfecho": "extrair", "confirmar": True})
        assert st == 200 and f["partida"]["garantido"] == 0 and f["daily"] is None
        assert (await b.obter_perfil(G, ANA))["saldo"] == saldo0
        # o Daily de hoje continua disponível (nas duas modalidades)
        d = (await estado(cliente))[1]
        assert d["daily"]["disponivel"]
        st, e = await post(cliente, "iniciar", {"modo": "daily"})
        assert st == 200

    rodar(corpo)


def test_duas_finalizacoes_ao_mesmo_tempo_pagam_uma_vez():
    async def corpo(cliente, b, bot, guild):
        st, d = await post(cliente, "iniciar", {"modo": "daily"})
        p = d["partida"]
        await limpar(cliente, b, p, ate_n=4)
        saldo0 = (await b.obter_perfil(G, ANA))["saldo"]
        acumulado = (await estado(cliente))[1]["ativa"]["acumulado"]
        corpo_f = {"id": p["id"], "desfecho": "extrair", "confirmar": True}
        resp = await asyncio.gather(*[post(cliente, "finalizar", corpo_f) for _ in range(5)])
        assert all(st == 200 for st, _ in resp)
        assert (await b.obter_perfil(G, ANA))["saldo"] == saldo0 + min(acumulado, 60) + 100
        assert (await b._um("SELECT COUNT(*) AS n FROM movimentos WHERE tipo = 'aventura'"))["n"] <= 1 if await _tem_tabela(b, "movimentos") else True

    rodar(corpo)


async def _tem_tabela(b, nome):
    return bool(await b._um("SELECT name FROM sqlite_master WHERE type='table' AND name = ?", (nome,)))


def test_duas_limpezas_da_mesma_sala_ao_mesmo_tempo_contam_uma_vez():
    async def corpo(cliente, b, bot, guild):
        st, d = await post(cliente, "iniciar", {"modo": "livre"})
        p = d["partida"]
        m = A.gerar(p["semente"])
        s = next(x for x in m["salas"] if 0 in x["viz"] and x["tipo"] in ("combate", "desafio"))
        await liberar_tempo(b, p["id"])
        resp = await asyncio.gather(*[post(cliente, "sala", {"id": p["id"], "sala": s["id"], "hp": 6, "hp_max": 6}) for _ in range(4)])
        assert sorted(st for st, _ in resp) == [200, 409, 409, 409]
        a = (await estado(cliente))[1]["ativa"]
        assert a["salas_limpas"] == 1 and a["acumulado"] == s["valor"] and a["inimigos"] == s["inimigos"]

    rodar(corpo)


def test_partida_vencida_fecha_como_morte_e_o_daily_e_pago():
    async def corpo(cliente, b, bot, guild):
        st, d = await post(cliente, "iniciar", {"modo": "daily"})
        p = d["partida"]
        await limpar(cliente, b, p, ate_n=2)
        await b._exec("UPDATE aventura_partidas SET expira_em = ? WHERE id = ?", (int(time.time()) - 5, p["id"]))
        saldo0 = (await b.obter_perfil(G, ANA))["saldo"]
        n = await S.varrer(bot)  # a rotina do bot
        assert n >= 1
        f = await b.aventura_obter(p["id"])
        assert f["estado"] == "expirada" and f["garantido"] == 0 and f["perdido"] > 0 and f["daily_liquidado"] == 1
        assert (await b.obter_perfil(G, ANA))["saldo"] == saldo0 + 100
        # sala depois de vencida: não
        st, e = await post(cliente, "sala", {"id": p["id"], "sala": 1, "hp": 6, "hp_max": 6})
        assert st == 409

    rodar(corpo)


def test_estado_fecha_a_partida_vencida_da_propria_pessoa_e_liquidacao_pendente_se_refaz():
    async def corpo(cliente, b, bot, guild):
        st, d = await post(cliente, "iniciar", {"modo": "daily"})
        p = d["partida"]
        await b._exec("UPDATE aventura_partidas SET expira_em = ? WHERE id = ?", (int(time.time()) - 5, p["id"]))
        st, e = await estado(cliente)
        assert e["ativa"] is None and e["daily"]["resgatado_hoje"] and e["historico"][0]["estado"] == "expirada"
        # simula falha no meio da liquidação: partida fechada com o Daily ainda por pagar
        await b._exec("UPDATE aventura_partidas SET daily_liquidado = 0 WHERE id = ?", (p["id"],))
        await b._exec("UPDATE perfis SET daily_ultimo = '', daily_streak = 0 WHERE guild_id = ? AND user_id = ?", (G, ANA))
        await b._exec("DELETE FROM jornada_dias WHERE guild_id = ? AND user_id = ?", (G, ANA))
        await b._exec("UPDATE jornada_perfis SET ultimo_dia = '' WHERE guild_id = ? AND user_id = ?", (G, ANA))
        assert await S.varrer(bot) >= 1
        assert (await b.aventura_obter(p["id"]))["daily_liquidado"] == 1
        assert (await b.obter_perfil(G, ANA))["daily_ultimo"] == S.hoje_iso()

    rodar(corpo)


def test_desligado_pela_equipe_e_pedidos_malformados():
    async def corpo(cliente, b, bot, guild):
        await b.definir_ajuste(G, "aventura_ativa", 0)
        st, e = await post(cliente, "iniciar", {"modo": "daily"})
        assert st == 403 and e["erro"] == "desligado"
        assert (await estado(cliente))[1]["daily"]["motivo"] == "desligado"
        await b.definir_ajuste(G, "aventura_ativa", 1)
        st, d = await post(cliente, "iniciar", {"modo": "livre"})
        p = d["partida"]
        for ruim in ({"id": 5, "sala": 1, "hp": 6, "hp_max": 6}, {"id": p["id"], "sala": "1", "hp": 6, "hp_max": 6}, {"id": p["id"], "sala": True, "hp": 6, "hp_max": 6},
                     {"id": p["id"], "sala": 1, "hp": 6, "hp_max": 6, "reliquia": 3}, {"id": "x" * 99, "sala": 1, "hp": 6, "hp_max": 6}):
            st, e = await post(cliente, "sala", ruim)
            assert st == 400, ruim
        st, e = await post(cliente, "sala", {"id": "naoexiste", "sala": 1, "hp": 6, "hp_max": 6})
        assert st == 404
        st, e = await post(cliente, "finalizar", {"id": p["id"], "desfecho": "ganhei"})
        assert st == 400
        # partida de outra pessoa não é acessível
        outro = await b.aventura_obter(p["id"])
        assert outro["user_id"] == ANA
        st, e = await post(cliente, "finalizar", {"id": "0" * 24, "desfecho": "morte"})
        assert st == 404

    rodar(corpo)
