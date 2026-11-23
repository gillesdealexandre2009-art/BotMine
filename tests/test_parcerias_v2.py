"""Parcerias v2: cartão da VULPUS nos dois servidores (opt-in), enviar agora, DM de parceria ativa, movimento do canal (só conta). Sem rede e sem Discord."""
from types import SimpleNamespace

import config
from cogs.parcerias_v2 import avaliar_movimento
from parcerias_fakes import PARC1, rodar
from test_parcerias import fluxo_ate_ativa, sem_espaco


def test_padroes_do_que_e_novo_ficam_desligados():
    a = {k: v[0] for k, v in config.AJUSTES.items()}
    assert a["parceria_movimento_ligado"] == 0 and a["parceria_movimento_so_relatorio"] == 1  # nada de aviso nem pausa por padrão
    assert (a["parceria_movimento_dias"], a["parceria_movimento_min_msgs"], a["parceria_movimento_min_pessoas"], a["parceria_movimento_prazo_dias"]) == (14, 10, 3, 7)
    assert a["parceria_dm_ativa"] == 1  # uma DM só, a quem pediu a parceria


def test_avaliar_movimento_exige_mensagens_e_pessoas():
    assert avaliar_movimento({"a": 6, "b": 3, "c": 1}, 10, 3)[0] is True
    assert avaliar_movimento({"a": 30}, 10, 3)[0] is False  # uma pessoa só falando sozinha não é movimento
    assert avaliar_movimento({"a": 2, "b": 2, "c": 2}, 10, 3)[0] is False
    assert avaliar_movimento({}, 10, 3) == (False, "0 mensagem(ns) de 0 pessoa(s)")


def test_cartao_nos_dois_lados_so_depois_de_ligar_e_renova_nos_dois():
    async def corpo(cen):
        pid = await fluxo_ate_ativa(cen, "Toca do Lobo", "normal", cen.p1, cen.canal_p1)
        antes = len(cen.canal_p1.enviados)
        p = await cen.banco.parceria_obter(pid)
        assert p["cartao_nos_dois"] == 0 and p["post_parceiro_msg_id"] == 0  # parceiro que já existe: nada muda sozinho
        ok, texto = await cen.cog.ligar_dois_lados(pid, True, 1)
        assert ok and "Ligado" in texto
        p = await cen.banco.parceria_obter(pid)
        assert p["cartao_nos_dois"] == 1 and p["post_parceiro_msg_id"] and p["post_parceiro_canal_id"] == cen.canal_p1.id
        assert len(cen.canal_p1.enviados) == antes + 1
        primeiro = p["post_parceiro_msg_id"]
        ok, motivo = await cen.cog.publicar_post(pid, renovar=True)  # renovar o cartão da casa renova também o do parceiro
        assert ok
        p = await cen.banco.parceria_obter(pid)
        assert p["post_parceiro_msg_id"] and p["post_parceiro_msg_id"] != primeiro and primeiro not in cen.canal_p1.msgs  # o antigo foi apagado
        await cen.cog.ligar_dois_lados(pid, False, 1)
        assert (await cen.banco.parceria_obter(pid))["cartao_nos_dois"] == 0

    rodar(corpo)


def test_enviar_agora_mega_manda_as_duas_direcoes_e_o_parceiro_so_pode_uma_vez_por_dia():
    async def corpo(cen):
        pid = await fluxo_ate_ativa(cen, "Toca do Lobo", "mega", cen.p1, cen.canal_p1)
        with sem_espaco():
            ok, texto = await cen.cog.enviar_agora(pid, 1, "parceiro")
        assert ok and "2 divulgação" in texto
        assert len(cen.canal_p1.enviados) >= 1 and len(cen.divulg.enviados) == 1
        envios = await cen.banco.envios_da_parceria(pid)
        assert {e["resultado"] for e in envios} == {"ok"}
        ok2, texto2 = await cen.cog.enviar_agora(pid, 1, "parceiro")
        assert not ok2 and "amanhã" in texto2  # limite do parceiro
        ok3, _ = await cen.cog.enviar_agora(pid, 1, "equipe")  # a equipe não tem o limite
        assert ok3

    rodar(corpo)


def test_enviar_agora_normal_renova_o_cartao_e_avisa_que_nao_ha_divulgacao_repetida():
    async def corpo(cen):
        pid = await fluxo_ate_ativa(cen, "Vila Neon", "normal", cen.p2, cen.canal_p2, "inv2")
        ok, texto = await cen.cog.enviar_agora(pid, 1, "equipe")
        assert ok and "normal" in texto

    rodar(corpo)


def test_movimento_sem_historico_nao_quebra_e_nao_avisa_ninguem():
    async def corpo(cen):
        pid = await fluxo_ate_ativa(cen, "Toca do Lobo", "normal", cen.p1, cen.canal_p1)
        p = await cen.banco.parceria_obter(pid)
        assert await cen.cog.contar_movimento(p, 14) is None  # o canal falso não tem histórico
        assert "não consegui ver o canal" in await cen.cog.verificar_movimento(p)
        assert await cen.cog.rodada_movimento() == 0  # desligado por padrão
        assert (await cen.banco.parceria_obter(pid))["movimento_aviso_em"] == 0

    rodar(corpo)


def test_movimento_conta_so_pessoas_e_respeita_o_modo_relatorio():
    async def corpo(cen):
        pid = await fluxo_ate_ativa(cen, "Toca do Lobo", "normal", cen.p1, cen.canal_p1)

        def historico(msgs):
            async def history(limit=None, after=None):
                for autor, bot in msgs:
                    yield SimpleNamespace(author=SimpleNamespace(id=autor, bot=bot))
            return history

        cen.canal_p1.history = historico([(1, False)] * 2 + [(2, False)] + [(99, True)] * 40)  # 40 mensagens de bot não contam
        p = await cen.banco.parceria_obter(pid)
        assert await cen.cog.contar_movimento(p, 14) == {"1": 2, "2": 1}
        r = await cen.cog.verificar_movimento(p)
        assert "SEM movimento" in r and "modo relatório" in r  # padrão: só informa, ninguém recebe DM
        assert (await cen.banco.parceria_obter(pid))["movimento_aviso_em"] == 0 and (await cen.banco.parceria_obter(pid))["status"] == "ativa"
        # fora do modo relatório (e com a conferência ligada): avisa uma vez, e só pausa depois do prazo
        from parcerias_fakes import CASA

        await cen.banco.definir_ajuste(CASA, "parceria_movimento_so_relatorio", 0)
        p = await cen.banco.parceria_obter(pid)
        r = await cen.cog.verificar_movimento(p, 1_000_000)
        assert "avisei o responsável" in r
        p = await cen.banco.parceria_obter(pid)
        assert p["movimento_aviso_em"] == 1_000_000 and p["status"] == "ativa"
        assert "dentro do prazo" in await cen.cog.verificar_movimento(p, 1_000_000 + 3 * 86400)
        assert "pausada" in await cen.cog.verificar_movimento(p, 1_000_000 + 8 * 86400)
        assert (await cen.banco.parceria_obter(pid))["status"] == "pausada"

    rodar(corpo)


def test_dm_de_parceria_ativa_cai_no_historico_do_portal_quando_a_dm_falha():
    async def corpo(cen):
        pid = await fluxo_ate_ativa(cen, "Toca do Lobo", "normal", cen.p1, cen.canal_p1)
        linhas = await cen.banco.phist_lista(PARC1)
        textos = [x["texto"] for x in linhas]
        assert any("aprovou" in x for x in textos)
        assert any("Parceria ativa" in x and "só conto mensagens" in x for x in textos)  # a DM falsa falhou: o texto foi para o histórico (nada em canal público)
        assert pid

    rodar(corpo)


def test_canal_da_kiza_e_aviso_aos_parceiros_so_envia_quando_mandam_e_uma_vez():
    async def corpo(cen):
        pid = await fluxo_ate_ativa(cen, "Toca do Lobo", "normal", cen.p1, cen.canal_p1)
        ok, texto = await cen.cog.definir_canal_kiza(PARC1, cen.canal_p1.id)
        assert ok and (await cen.banco.parceria_obter(pid))["kiza_canal_id"] == cen.canal_p1.id
        ok, texto = await cen.cog.definir_canal_kiza(PARC1, 99999)
        assert not ok and "Não achei" in texto
        contrato = cen.cog.contrato_dos_canais().lower()
        assert "canal de parcerias" in contrato and "nunca apaga mensagens de pessoas" in contrato
        antes = len(cen.canal_p1.enviados)
        linhas, enviados = await cen.cog.aviso_parceiros(False)  # prévia: não manda nada
        assert enviados == 0 and len(cen.canal_p1.enviados) == antes and "receberia o aviso" in linhas[0]
        linhas, enviados = await cen.cog.aviso_parceiros(True)
        assert enviados == 1 and len(cen.canal_p1.enviados) == antes + 1
        assert cen.canal_p1.enviados[-1]["allowed_mentions"].everyone is False
        linhas, enviados = await cen.cog.aviso_parceiros(True)  # nunca duas vezes para a mesma parceria
        assert enviados == 0 and "já avisado" in linhas[0]

    rodar(corpo)
