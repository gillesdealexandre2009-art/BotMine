"""Corte: regras puras (escala, itens, 2ª aprovação) e o banco (corte, provas, sentenças atômicas, fila de ações do jogo)."""
import asyncio
import json
import os
import tempfile

from database import Banco
from utils import corte as c

G = 1


def com_banco(corpo):
    async def run():
        with tempfile.TemporaryDirectory() as d:
            b = Banco(os.path.join(d, "t.db"))
            await b.conectar()
            try:
                await corpo(b)
            finally:
                await b.fechar()

    asyncio.run(run())


def test_parse_itens_aceita_formas_comuns_e_rejeita_lixo():
    itens, erros = c.parse_itens("minecraft:diamond:64, netherite_ingot:5; ancient_debris\nemerald:9999999")
    assert erros == []
    assert itens == [
        {"id": "minecraft:diamond", "qtd": 64},
        {"id": "minecraft:netherite_ingot", "qtd": 5},
        {"id": "minecraft:ancient_debris", "qtd": 1},
        {"id": "minecraft:emerald", "qtd": 2304},  # teto por item
    ]
    assert c.parse_itens("") == ([], [])
    _, erros = c.parse_itens("diamante!!!, ok:3")
    assert erros and "inválido" in erros[0]
    itens, erros = c.parse_itens(",".join(f"i{n}:1" for n in range(30)))
    assert len(itens) == c.MAX_ITENS and any("demais" in e for e in erros)
    assert c.parse_itens("mod:coisa:3")[0] == [{"id": "mod:coisa", "qtd": 3}]


def test_o_que_e_grave_e_validacao_das_propostas():
    for m in ("limpeza_inventario", "limpeza_completa", "ban"):
        assert c.e_grave(m)
    assert not c.e_grave("advertencia") and not c.e_grave("suspensao") and not c.e_grave("exilio")
    assert not c.e_grave("prisao", 2 * c.DIA) and c.e_grave("prisao", 4 * c.DIA)
    assert not c.e_grave("inexistente")
    ok = c.validar_proposta("advertencia", 0, "Tentou duplicar e foi bloqueado.", "", 0)
    assert ok == []
    assert c.validar_proposta("advertencia", 0, "curto", "", 0)  # motivo curto
    assert any("prova" in e for e in c.validar_proposta("ban", 0, "Dupe em larga escala comprovado.", "", 0))  # grave sem prova
    assert c.validar_proposta("ban", 0, "Dupe em larga escala comprovado.", "", 1) == []
    assert any("até 7 dias" in e for e in c.validar_proposta("suspensao", 8 * c.DIA, "Investigando o caso agora.", "", 0))
    assert any("exige uma duração" in e for e in c.validar_proposta("suspensao", 0, "Investigando o caso agora.", "", 0))
    assert any("itens" in e.lower() for e in c.validar_proposta("confisco", 0, "Itens duplicados no baú dele.", "", 0))
    assert c.validar_proposta("confisco", 0, "Itens duplicados no baú dele.", "diamond:64", 0) == []
    assert any("não usa duração" in e for e in c.validar_proposta("advertencia", 3600, "Motivo bem escrito aqui.", "", 0))
    assert any("365" in e for e in c.validar_proposta("prisao", 400 * c.DIA, "Motivo bem escrito aqui.", "", 1))
    assert c.validar_proposta("outra", 0, "Motivo bem escrito aqui.", "", 0) == ["Medida desconhecida."]


def test_segunda_aprovacao_nunca_e_do_proprio_proponente():
    assert c.pode_aprovar(1, 1, True)[0] is False
    assert c.pode_aprovar(1, 2, False)[0] is False
    assert c.pode_aprovar(1, 2, True) == (True, "")


def test_nomes_e_escala():
    assert c.nome_do_canal(7, "Joãozinho_ X!") == "corte-007-jo-ozinho-x"
    assert c.nome_do_canal(1, "!!!") == "corte-001-jogador"
    assert len(c.ESCALA_DUPE) == 5
    assert all(m.permissao for m in c.MEDIDAS.values())
    from utils.permissoes import PERMISSOES

    assert all(m.permissao in PERMISSOES for m in c.MEDIDAS.values())  # nenhuma medida usa permissão inexistente (que nunca libera nada)


def test_banco_corte_provas_notas_e_sentencas():
    async def corpo(b):
        cid, numero = await b.corte_criar(G, acusado_nick="Raposo", acusado_user_id=5, infracao="dupe", resumo="duplicou", aberta_por=9)
        cid2, numero2 = await b.corte_criar(G, acusado_nick="Outro", acusado_user_id=0, infracao="xray", resumo="", aberta_por=9)
        assert (numero, numero2) == (1, 2)
        await b.corte_atualizar(cid, canal_id=777, campo_invalido="x")
        assert (await b.corte_por_canal(777))["acusado_nick"] == "Raposo"
        await b.prova_add(cid, 9, "link", "https://exemplo.com/video")
        await b.nota_add(cid, 9, "nota interna")
        assert len(await b.provas_listar(cid)) == 1 and len(await b.notas_listar(cid)) == 1
        s = await b.sentenca_criar(cid, medida="ban", duracao_s=0, detalhes="", motivo="dupe comprovado", grave=True, proposta_por=9)
        # decisão atômica: só a primeira vale
        assert await b.sentenca_decidir(s, "aprovada", 10, "ok") is True
        assert await b.sentenca_decidir(s, "recusada", 11) is False
        assert (await b.sentenca_obter(s))["estado"] == "aprovada" and (await b.sentenca_obter(s))["decidida_por"] == 10
        assert await b.sentenca_decidir(s, "aplicada", 1) is False  # estado inválido
        await b.sentenca_atualizar(s, estado="aplicada", resultado="ok")
        # encerrar: bloqueado com sentença esperando aprovação
        s2 = await b.sentenca_criar(cid, medida="prisao", duracao_s=3600, detalhes="", motivo="motivo comprido", grave=False, proposta_por=9)
        assert await b.corte_encerrar(cid, 9, "veredito final") is False
        assert await b.sentenca_decidir(s2, "cancelada", 9) is True
        assert await b.corte_encerrar(cid, 9, "veredito final") is True
        assert await b.corte_encerrar(cid, 9, "de novo") is False  # já encerrada
        assert [x["id"] for x in await b.corte_listar(G, "aberta")] == [cid2]
        assert [x["id"] for x in await b.corte_listar(G, "encerrada")] == [cid]

    com_banco(corpo)


def test_banco_fila_de_acoes_do_jogo_e_idempotente():
    async def corpo(b):
        a1 = await b.acao_criar(G, tipo="confisco", alvo_nome="Raposo", dados={"itens": [{"id": "minecraft:diamond", "qtd": 3}]}, corte_id=1, sentenca_id=1)
        a2 = await b.acao_criar(G, tipo="prisao", alvo_nome="Raposo", dados={"duracao_s": 600})
        pend = await b.acoes_pendentes(G)
        assert [p["id"] for p in pend] == [a1, a2] and json.loads(pend[0]["dados"])["itens"][0]["qtd"] == 3
        assert await b.acao_resultado(a1, "aplicada", "removeu 3", [{"id": "minecraft:diamond", "qtd": 3}]) is True
        assert await b.acao_resultado(a1, "falhou", "de novo") is False  # resposta repetida não muda nada
        assert (await b.acao_obter(a1))["estado"] == "aplicada"
        assert await b.acao_resultado(a2, "talvez", "x") is False
        assert await b.acao_cancelar_pendentes(G, "RAPOSO", "prisao") == 1  # nick sem diferenciar maiúsculas
        assert await b.acoes_pendentes(G) == []

    com_banco(corpo)


def test_botoes_dinamicos_da_corte_batem_com_o_modelo_e_sobrevivem_a_reinicio():
    from cogs import corte as cc
    import config

    assert "corte" in config.COGS_PADRAO

    async def corpo():
        view = cc.painel_da_corte(42)
        ids = [i.item.custom_id if hasattr(i, "item") else i.custom_id for i in view.children]
        assert sorted(i.split(":")[1] for i in ids) == sorted(cc.ROTULOS_BOTAO)
        assert all(i.endswith(":42") and len(i) <= 100 for i in ids)
        for cid in ids:  # o discord.py reconstrói o botão a partir do custom_id depois de um reinício
            m = cc.CorteBotao.__discord_ui_compiled_template__.fullmatch(cid)
            assert m is not None
            item = await cc.CorteBotao.from_custom_id(None, view.children[0].item, m)
            assert item.ident == 42 and item.acao == m["acao"]
        ap = cc.botoes_de_aprovacao(7)
        assert sorted(i.item.custom_id for i in ap.children) == ["corte:aprovar:7", "corte:recusar:7"]
        assert cc.CorteBotao.__discord_ui_compiled_template__.fullmatch("corte:prova:abc") is None  # id não numérico não casa

    asyncio.run(corpo())
