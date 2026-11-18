"""Sistema de parcerias: normal, mega, divulgação, pausa, encerramento, código de vínculo, requisitos, permissões, persistência.
Sem rede, sem Discord e sem IA (nada de cogs/cerebro.py aqui)."""
import json
import random
from datetime import datetime
from unittest.mock import patch

import discord

import config
import textos_parcerias as tp
from cogs import parcerias as cog_parcerias
from parcerias_fakes import CASA, DONO, PARC1, PARC2, ZE, FakeInteracao, FakeMembro, admin_parceiro, convite, http_exc, rodar, staff
from utils import parcerias as regras
from utils import servidores
from utils.permissoes import tem_permissao

FUSO = regras.FUSO


def hoje_as(hora: int, dia_offset: int = 0) -> int:
    d = datetime.now(FUSO).replace(hour=hora, minute=0, second=0, microsecond=0)
    return int(d.timestamp()) + dia_offset * 86400


async def novo_pedido(cen, nome, modalidade, guild=None):
    pid, codigo = await cen.cog._criar_codigo_para(nome, modalidade, DONO, 0, 0, CASA)
    return pid, codigo


async def vincular(cen, guild, canal, codigo, code_convite="inv", manter=True, membro=None, **kw):
    cen.bot.convites_validos.setdefault(code_convite, convite(guild.id))
    it = FakeInteracao(cen.bot, guild, membro or admin_parceiro(cen, guild))
    await cen.cog.vincular.callback(
        cen.cog, it, codigo, canal, f"https://discord.gg/{code_convite}", kw.get("idioma", True), kw.get("vetos", True), kw.get("equipe", True), "Uma comunidade de construtores.", manter
    )
    return it


async def fluxo_ate_ativa(cen, nome, modalidade, guild, canal, code_convite="inv", manter=True):
    pid, codigo = await novo_pedido(cen, nome, modalidade)
    await vincular(cen, guild, canal, codigo, code_convite, manter)
    ok, texto = await cen.cog.aprovar(pid, DONO)
    assert ok, texto
    return pid


def sem_espaco():
    return patch.object(cog_parcerias, "ESPACO_ENVIOS_S", 0)


# ------------------------------------------------------------------ requisitos e pontuação
def test_pontuacao_e_checklist_sem_corte_seco():
    a = {k: v[0] for k, v in config.AJUSTES.items()}
    req_n, req_m = regras.Requisitos.de_ajustes("normal", a), regras.Requisitos.de_ajustes("mega", a)
    assert (req_n.membros, req_n.dias) == (50, 14) and (req_m.membros, req_m.dias, req_m.equipe_ativa) == (150, 60, True)
    bom = regras.DadosServidor(membros=500, idade_dias=400, verificacao=2, convite_valido=True, convite_permanente=True, idioma_ptbr=True, sem_vetos=True, equipe_ativa=True)
    assert regras.avaliar_requisitos(req_n, bom).pontuacao == 100 and regras.avaliar_requisitos(req_m, bom).pontuacao == 100
    fraco = regras.DadosServidor(membros=10, idade_dias=3, verificacao=2, idioma_ptbr=True, convite_valido=True, convite_permanente=False, permissoes_faltando=["Enviar Mensagens"])
    av = regras.avaliar_requisitos(req_n, fraco)
    assert 0 < av.pontuacao < 50 and av.vetos  # nota baixa, mas é nota: nunca um corte
    sem_equipe = regras.DadosServidor(**{**bom.__dict__, "equipe_ativa": False})
    assert regras.avaliar_requisitos(req_m, sem_equipe).pontuacao < 100 and regras.avaliar_requisitos(req_n, sem_equipe).pontuacao == 100
    assert not any("ptbr" in v for v in regras.avaliar_requisitos(req_n, bom).vetos)


def test_codigo_formato_hash_e_convite():
    c = regras.gerar_codigo()
    assert regras.codigo_bem_formado(c) and c.startswith("VULP-")
    assert regras.hash_codigo(c) == regras.hash_codigo(c.lower().replace("-", " ")) and regras.hash_codigo(c) != regras.hash_codigo(regras.gerar_codigo())
    assert regras.extrair_codigo_convite("https://discord.gg/abc-123") == "abc-123"
    assert regras.extrair_codigo_convite("discord.com/invite/xyz") == "xyz"
    assert regras.extrair_codigo_convite("isso não é convite!") is None


# ------------------------------------------------------------------ parceria normal
def test_parceria_normal_registro_e_apresentacao_sem_divulgacao_recorrente():
    async def corpo(cen):
        pid = await fluxo_ate_ativa(cen, "Toca do Lobo", "normal", cen.p1, cen.canal_p1)
        p = await cen.banco.parceria_obter(pid)
        assert p["status"] == "ativa" and p["modalidade"] == "normal" and p["aprovado_por"] == DONO
        assert await cen.banco.destinos_da_parceria(pid) == []  # nada de divulgação recorrente
        assert p["convite_vulpus_codigo"] == "" and await cen.banco.parcerias_publicas() == []  # nem convite rastreado nem site
        textos = " ".join(str(m.get("content", "")) + str(getattr(m.get("embed"), "description", "")) for m in cen.canal_p1.enviados)
        assert "Parceria" in textos and "discord.gg/" in textos  # mensagem oficial de apresentação com o convite da VULPUS
        # o mensagem do pedido chegou ao canal da equipe com os botões
        assert any(m.get("view") is not None for m in cen.equipe.enviados)
        assert await cen.banco.servidor_tipo(PARC1) == "parceiro"

    rodar(corpo)


def test_parceria_normal_kiza_sai_se_parceiro_nao_quer():
    async def corpo(cen):
        await fluxo_ate_ativa(cen, "Toca do Lobo", "normal", cen.p1, cen.canal_p1, manter=False)
        assert cen.p1.saiu  # só fica se o parceiro quiser

    rodar(corpo)


def test_parceria_normal_nao_ganha_kiza_se_mega_forca_presenca():
    async def corpo(cen):
        pid, codigo = await novo_pedido(cen, "Toca do Lobo", "mega")
        await vincular(cen, cen.p1, cen.canal_p1, codigo, manter=False)
        assert (await cen.banco.parceria_obter(pid))["kiza_presente"] == 1  # mega precisa da Kiza para divulgar

    rodar(corpo)


# ------------------------------------------------------------------ mega
def test_mega_cria_convite_rastreado_destinos_e_aparece_no_site():
    async def corpo(cen):
        pid = await fluxo_ate_ativa(cen, "Toca do Lobo", "mega", cen.p1, cen.canal_p1)
        p = await cen.banco.parceria_obter(pid)
        assert p["modalidade"] == "mega" and p["convite_vulpus_codigo"].startswith("trk")
        d = {x["direcao"]: x for x in await cen.banco.destinos_da_parceria(pid)}
        assert set(d) == {"vulpus_no_parceiro", "parceiro_na_vulpus"}
        assert d["vulpus_no_parceiro"]["canal_id"] == cen.canal_p1.id and d["parceiro_na_vulpus"]["canal_id"] == cen.divulg.id
        publicos = await cen.banco.parcerias_publicas()
        assert [r["nome"] for r in publicos] == ["Toca do Lobo"] and publicos[0]["descricao"] == "Uma comunidade de construtores."
        # horários dentro da janela de 12h às 22h
        for x in d.values():
            assert regras.esta_na_janela(x["proximo_em"], 12, 22)

    rodar(corpo)


def test_mega_respeita_teto_de_parcerias_ativas():
    async def corpo(cen):
        await cen.banco.definir_ajuste(CASA, "parceria_mega_max", 1)
        await fluxo_ate_ativa(cen, "Toca do Lobo", "mega", cen.p1, cen.canal_p1, "invA")
        pid2, codigo2 = await novo_pedido(cen, "Vila Neon", "mega")
        await vincular(cen, cen.p2, cen.canal_p2, codigo2, "invB")
        ok, texto = await cen.cog.aprovar(pid2, DONO)
        assert not ok and "limite" in texto
        assert (await cen.banco.parceria_obter(pid2))["status"] == "em_analise"

    rodar(corpo)


# ------------------------------------------------------------------ divulgação
async def preparar_envio(cen, quando):
    """Mega ativa com os dois destinos devidos um minuto antes de `quando`."""
    pid = await fluxo_ate_ativa(cen, "Toca do Lobo", "mega", cen.p1, cen.canal_p1)
    await cen.banco._exec("UPDATE parceria_destinos SET proximo_em = ? WHERE parceria_id = ?", (quando - 60, pid))
    cen.canal_p1.enviados.clear()
    cen.divulg.enviados.clear()
    return pid


def test_divulgacao_da_vulpus_no_parceiro():
    async def corpo(cen):
        T = hoje_as(15)
        pid = await preparar_envio(cen, T)
        with sem_espaco():
            n = await cen.cog.rodada_divulgacao(T)
        assert n == 1  # nunca as duas direções juntas
        assert len(cen.canal_p1.enviados) == 1 and not cen.divulg.enviados  # a mais antiga primeiro: VULPUS no parceiro
        emb = cen.canal_p1.enviados[0]["embed"]
        assert "discord.gg/trk" in emb.description  # o convite rastreado da parceria
        assert cen.canal_p1.enviados[0]["allowed_mentions"].everyone is False
        envio = (await cen.banco.envios_da_parceria(pid))[0]
        assert envio["resultado"] == "ok" and envio["direcao"] == "vulpus_no_parceiro" and envio["template"].startswith("VULPUS_ADVERTISEMENT.")
        d = await cen.banco.destino_obter(pid, "vulpus_no_parceiro")
        assert d["ultimo_envio"] == T and 48 * 3600 <= d["proximo_em"] - T <= 80 * 3600 and json.loads(d["ultimos_templates"]) == [envio["template"]]

    rodar(corpo)


def test_divulgacao_do_parceiro_na_vulpus():
    async def corpo(cen):
        T = hoje_as(15)
        pid = await preparar_envio(cen, T)
        await cen.banco._exec("UPDATE parceria_destinos SET proximo_em = ? WHERE direcao = 'vulpus_no_parceiro'", (T + 86400,))
        with sem_espaco():
            assert await cen.cog.rodada_divulgacao(T) == 1
        assert len(cen.divulg.enviados) == 1 and not cen.canal_p1.enviados
        emb = cen.divulg.enviados[0]["embed"]
        assert "Toca do Lobo" in emb.description and "https://discord.gg/inv" in emb.description and "Uma comunidade" in emb.description
        assert emb.thumbnail.url.endswith("abc.png")  # ícone do próprio servidor do parceiro

    rodar(corpo)


def test_alternancia_e_nao_repeticao_de_templates():
    async def corpo(cen):
        T = hoje_as(15)
        pid = await preparar_envio(cen, T)
        with sem_espaco():
            await cen.cog.rodada_divulgacao(T)
        outra = await cen.banco.destino_obter(pid, "parceiro_na_vulpus")
        assert outra["proximo_em"] >= T + 24 * 3600  # a outra direção só depois: elas se alternam
        usados = []
        for i in range(12):  # 12 envios seguidos na mesma direção: nunca repete entre os 3 últimos
            quando = T + (i + 1) * 3 * 86400
            await cen.banco._exec("UPDATE parceria_destinos SET proximo_em = ?, claim_ate = 0 WHERE parceria_id = ? AND direcao = 'vulpus_no_parceiro'", (quando - 60, pid))
            await cen.banco._exec("UPDATE parceria_destinos SET proximo_em = ? WHERE direcao = 'parceiro_na_vulpus'", (quando + 10**7,))
            with sem_espaco():
                await cen.cog.rodada_divulgacao(quando)
            usados.append((await cen.banco.envios_da_parceria(pid, 1))[0]["template"])
        for i in range(3, len(usados)):
            assert usados[i] not in usados[i - 3 : i]
        assert all(usados[i] != usados[i - 1] for i in range(1, len(usados)))

    rodar(corpo)


def test_escolher_template_nunca_repete_os_ultimos():
    ids = tp.ids_das_variacoes("VULPUS_ADVERTISEMENT")
    assert len(ids) >= 5 and len(tp.ids_das_variacoes("PARTNER_ADVERTISEMENT")) >= 5
    rng = random.Random(1)
    ultimos: list[str] = []
    for _ in range(50):
        vid, _i = tp.escolher("VULPUS_ADVERTISEMENT", ultimos[-3:], rng)
        assert vid not in ultimos[-3:]
        ultimos.append(vid)
    # catálogo completo com os ids pedidos
    for ident in ("WELCOME", "REQUIREMENTS", "CHECKIN", "PARTNERSHIP_PENDING", "PARTNERSHIP_APPROVED", "PARTNERSHIP_REJECTED", "NORMAL_PARTNERSHIP", "MEGA_PARTNERSHIP",
                  "PARTNERSHIP_PAUSED", "PARTNERSHIP_RESUMED", "PARTNERSHIP_EXPIRED", "PARTNERSHIP_REMOVED", "VULPUS_ADVERTISEMENT", "PARTNER_ADVERTISEMENT"):
        assert tp.variacoes(ident)


def test_fora_da_janela_e_teto_diario_nao_enviam():
    async def corpo(cen):
        T = hoje_as(15)
        pid = await preparar_envio(cen, T)
        madrugada = hoje_as(3)
        await cen.banco._exec("UPDATE parceria_destinos SET proximo_em = ?", (madrugada - 60,))
        with sem_espaco():
            assert await cen.cog.rodada_divulgacao(madrugada) == 0  # 3h da manhã: fora da janela
        d = await cen.banco.destino_obter(pid, "vulpus_no_parceiro")
        assert regras.esta_na_janela(d["proximo_em"], 12, 22) and not cen.canal_p1.enviados
        await cen.banco.definir_ajuste(CASA, "parceria_teto_dia", 1)
        await cen.banco._exec("UPDATE parceria_destinos SET proximo_em = ?, claim_ate = 0", (T - 60,))
        with sem_espaco():
            assert await cen.cog.rodada_divulgacao(T) == 1
            assert await cen.cog.rodada_divulgacao(T) == 0  # teto global por dia
        assert len(cen.canal_p1.enviados) + len(cen.divulg.enviados) == 1

    rodar(corpo)


# ------------------------------------------------------------------ pausa, reativação, encerramento
def test_pausa_e_reativacao():
    async def corpo(cen):
        T = hoje_as(15)
        pid = await preparar_envio(cen, T)
        ok, _ = await cen.cog.pausar(pid, DONO, "conversar com o parceiro")
        assert ok and (await cen.banco.parceria_obter(pid))["status"] == "pausada"
        assert "conversar com o parceiro" in str(cen.canal_p1.enviados[-1]["embed"].description)  # o parceiro foi avisado
        cen.canal_p1.enviados.clear()
        assert await cen.banco.parcerias_publicas() == []  # pausada some do site
        with sem_espaco():
            assert await cen.cog.rodada_divulgacao(T) == 0
        assert not cen.canal_p1.enviados and not cen.divulg.enviados
        ok, _ = await cen.cog.reativar(pid, DONO)
        assert ok and (await cen.banco.parceria_obter(pid))["status"] == "ativa"
        for d in await cen.banco.destinos_da_parceria(pid):
            assert d["proximo_em"] > T  # reagendado a partir de agora, sem rajada
        assert len(await cen.banco.parcerias_publicas()) == 1
        ok, texto = await cen.cog.reativar(pid, DONO)
        assert not ok  # já ativa

    rodar(corpo)


def test_encerramento_remove_tudo_e_kiza_sai():
    async def corpo(cen):
        T = hoje_as(15)
        pid = await preparar_envio(cen, T)
        ok, _ = await cen.cog.encerrar(pid, DONO, "acabou")
        p = await cen.banco.parceria_obter(pid)
        assert ok and p["status"] == "encerrada" and p["encerrado_em"] > 0 and await cen.banco.destinos_da_parceria(pid) == []
        assert cen.p1.saiu and await cen.banco.parcerias_publicas() == []
        with sem_espaco():
            assert await cen.cog.rodada_divulgacao(T) == 0
        assert "acabou" in " ".join(str(getattr(m.get("embed"), "description", "")) for m in cen.canal_p1.enviados)
        assert not (await cen.cog.encerrar(pid, DONO))[0]  # duas vezes não faz nada

    rodar(corpo)


def test_casa_nunca_e_abandonada():
    async def corpo(cen):
        await cen.cog._sair_do_servidor(CASA, "teste")
        assert not cen.casa.saiu

    rodar(corpo)


# ------------------------------------------------------------------ código de vínculo
def test_codigo_de_uso_unico_expirado_errado_e_duplicado():
    async def corpo(cen):
        pid, codigo = await novo_pedido(cen, "Toca do Lobo", "normal")
        # só o hash vai para o banco
        linhas = await cen.banco._todos("SELECT * FROM parceria_codigos")
        assert len(linhas) == 1 and codigo not in json.dumps([dict(r) for r in linhas]) and linhas[0]["hash"] == regras.hash_codigo(codigo)
        # errado
        it = await vincular(cen, cen.p1, cen.canal_p1, "VULP-ZZZZ-ZZZZ")
        assert "não confere" in it.textos and (await cen.banco.parceria_obter(pid))["status"] == "aguardando_vinculo"
        # quem não é admin do servidor não vincula
        it = await vincular(cen, cen.p1, cen.canal_p1, codigo, membro=FakeMembro(ZE, cen.p1))
        assert "Gerenciar Servidor" in it.textos
        # certo
        it = await vincular(cen, cen.p1, cen.canal_p1, codigo)
        assert (await cen.banco.parceria_obter(pid))["status"] == "em_analise" and (await cen.banco.parceria_obter(pid))["guild_id"] == PARC1
        # uso único: outro servidor tentando o mesmo código
        it = await vincular(cen, cen.p2, cen.canal_p2, codigo, "invB")
        assert "já foi usado" in it.textos
        # servidor duplicado: já tem pedido vivo, outro código novo não abre segundo
        pid2, codigo2 = await novo_pedido(cen, "Toca do Lobo 2", "normal")
        it = await vincular(cen, cen.p1, cen.canal_p1, codigo2)
        assert "já tem um pedido" in it.textos and (await cen.banco.parceria_obter(pid2))["status"] == "aguardando_vinculo"
        # o código que falhou por duplicidade NÃO foi gasto
        assert (await cen.banco.parceria_codigo_buscar(regras.hash_codigo(codigo2)))[0] == "ok"
        # servidor da própria VULPUS
        pid3, codigo3 = await novo_pedido(cen, "Eu mesma", "normal")
        it = await vincular(cen, cen.casa, cen.divulg, codigo3, "invC")
        assert "próprio servidor" in it.textos

    rodar(corpo)


def test_codigo_expirado_e_convite_de_outro_servidor():
    async def corpo(cen):
        pid, codigo = await novo_pedido(cen, "Toca do Lobo", "normal")
        await cen.banco._exec("UPDATE parceria_codigos SET expira_em = 1")
        it = await vincular(cen, cen.p1, cen.canal_p1, codigo)
        assert "venceu" in it.textos
        assert await cen.cog.expirar_codigos() == 1 and (await cen.banco.parceria_obter(pid))["status"] == "expirada"
        # convite de outro servidor
        pid2, codigo2 = await novo_pedido(cen, "Vila Neon", "normal")
        cen.bot.convites_validos["alheio"] = convite(PARC1)
        it = FakeInteracao(cen.bot, cen.p2, admin_parceiro(cen, cen.p2))
        await cen.cog.vincular.callback(cen.cog, it, codigo2, cen.canal_p2, "https://discord.gg/alheio", True, True, True, None, True)
        assert "outro servidor" in it.textos and (await cen.banco.parceria_obter(pid2))["status"] == "aguardando_vinculo"

    rodar(corpo)


def test_muitas_tentativas_erradas_bloqueiam():
    async def corpo(cen):
        await novo_pedido(cen, "Toca do Lobo", "normal")
        ultimo = None
        for _ in range(7):
            ultimo = await vincular(cen, cen.p1, cen.canal_p1, "VULP-AAAA-BBBB")
        assert "Muitas tentativas" in ultimo.textos

    rodar(corpo)


def test_vinculo_guarda_pontuacao_resumo_e_nao_aprova_sozinho():
    async def corpo(cen):
        pid, codigo = await novo_pedido(cen, "Toca do Lobo", "mega")
        it = await vincular(cen, cen.p1, cen.canal_p1, codigo)
        p = await cen.banco.parceria_obter(pid)
        assert p["status"] == "em_analise" and p["pontuacao"] == 100 and p["modalidade"] == "normal"  # só vira mega depois que uma pessoa aprova
        assert "100%" in it.textos and p["aprovado_em"] == 0
        resumo = json.loads(p["resumo"])
        assert resumo["membros"] == 300 and {i["chave"] for i in resumo["itens"]} >= {"membros", "idade", "convite", "permissoes"}

    rodar(corpo)


# ------------------------------------------------------------------ permissões
def test_sem_partnerships_manage_nao_aprova():
    async def corpo(cen):
        pid, codigo = await novo_pedido(cen, "Toca do Lobo", "normal")
        await vincular(cen, cen.p1, cen.canal_p1, codigo)
        p = await cen.banco.parceria_obter(pid)
        msg = type("M", (), {"id": p["aprovacao_msg_id"]})()
        comum = FakeMembro(ZE, cen.casa)
        assert not await tem_permissao(cen.bot, comum, "partnerships.manage")
        it = FakeInteracao(cen.bot, cen.casa, comum, message=msg)
        await cen.cog.clique_aprovar(it)
        assert "Só quem gerencia" in it.textos and (await cen.banco.parceria_obter(pid))["status"] == "em_analise"
        # no servidor do parceiro nem o dono do parceiro aprova (não é a casa)
        dono_parc = admin_parceiro(cen, cen.p1)
        it = FakeInteracao(cen.bot, cen.p1, dono_parc, message=msg)
        await cen.cog.clique_aprovar(it)
        assert (await cen.banco.parceria_obter(pid))["status"] == "em_analise"
        # dono da VULPUS pode; e o botão acha a parceria pela mensagem
        it = FakeInteracao(cen.bot, cen.casa, staff(cen), message=msg)
        msg.edit = lambda **kw: _nada()
        await cen.cog.clique_aprovar(it)
        assert (await cen.banco.parceria_obter(pid))["status"] == "ativa"

    rodar(corpo)


async def _nada():
    return None


def test_cargo_com_partnerships_manage_concedida_pode():
    async def corpo(cen):
        membro = FakeMembro(ZE, cen.casa)
        membro.roles = [type("R", (), {"id": 555})()]
        assert not await tem_permissao(cen.bot, membro, "partnerships.manage")
        await cen.banco.perm_definir(CASA, 555, "partnerships.manage", "conceder", "teste")
        assert await tem_permissao(cen.bot, membro, "partnerships.manage")

    rodar(corpo)


# ------------------------------------------------------------------ canal removido / 403 pausa só o destino
def test_403_pausa_so_o_destino_e_avisa_a_equipe():
    async def corpo(cen):
        T = hoje_as(15)
        pid = await preparar_envio(cen, T)
        cen.canal_p1.falhas = [http_exc(discord.Forbidden, 403, "Missing Access")]
        cen.equipe.enviados.clear()
        with sem_espaco():
            assert await cen.cog.rodada_divulgacao(T) == 1  # o do parceiro falhou; o outro lado (na VULPUS) seguiu normal
        assert len(cen.divulg.enviados) == 1
        d1 = await cen.banco.destino_obter(pid, "vulpus_no_parceiro")
        d2 = await cen.banco.destino_obter(pid, "parceiro_na_vulpus")
        assert d1["pausado"] == 1 and "403" in d1["erro_ultimo"] and d2["pausado"] == 0  # só aquele destino
        assert (await cen.banco.parceria_obter(pid))["status"] == "ativa"
        assert any("Pausei só esse destino" in str(m.get("content", "")) for m in cen.equipe.enviados)
        erros = await cen.banco.envios_da_parceria(pid, 10, so_erros=True)
        assert erros and erros[0]["resultado"] == "erro"
        # o destino pausado não tenta de novo nem avisa de novo
        cen.equipe.enviados.clear()
        await cen.banco._exec("UPDATE parceria_destinos SET proximo_em = ?, claim_ate = 0", (T - 60,))
        with sem_espaco():
            await cen.cog.rodada_divulgacao(T)
        assert not cen.canal_p1.enviados and not cen.equipe.enviados
        # o parceiro corrige o canal: o destino volta
        novo = cen.p1.add_canal(22)
        it = FakeInteracao(cen.bot, cen.p1, admin_parceiro(cen, cen.p1))
        await cen.cog.canal.callback(cen.cog, it, novo, None)
        d1 = await cen.banco.destino_obter(pid, "vulpus_no_parceiro")
        assert d1["pausado"] == 0 and d1["canal_id"] == 22 and "voltei a divulgar" in it.textos.lower()

    rodar(corpo)


def test_canal_apagado_pausa_destino():
    async def corpo(cen):
        T = hoje_as(15)
        pid = await preparar_envio(cen, T)
        del cen.p1.canais[cen.canal_p1.id]
        with sem_espaco():
            await cen.cog.rodada_divulgacao(T)
        d = await cen.banco.destino_obter(pid, "vulpus_no_parceiro")
        assert d["pausado"] == 1 and "não existe" in d["erro_ultimo"]
        assert (await cen.banco.parceria_obter(pid))["status"] == "ativa"
        ok, texto = await cen.cog.pausar(pid, DONO)
        assert ok
        ok, texto = await cen.cog.reativar(pid, DONO)
        assert not ok and "Ainda não dá" in texto  # só reativa com o canal corrigido

    rodar(corpo)


def test_erro_passageiro_tenta_de_novo_sem_pausar():
    async def corpo(cen):
        T = hoje_as(15)
        pid = await preparar_envio(cen, T)
        cen.canal_p1.falhas = [http_exc(discord.HTTPException, 500), http_exc(discord.HTTPException, 502)]
        with sem_espaco(), patch("cogs.parcerias.asyncio.sleep", new=lambda s: _nada()):
            assert await cen.cog.rodada_divulgacao(T) == 1  # 2 falhas e a 3ª tentativa deu certo (com espera entre elas)
        assert (await cen.banco.destino_obter(pid, "vulpus_no_parceiro"))["pausado"] == 0

    rodar(corpo)


# ------------------------------------------------------------------ persistência
def test_reinicio_nao_duplica_nem_dispara_em_rajada():
    async def corpo(cen):
        T = hoje_as(15)
        pid = await preparar_envio(cen, T)
        with sem_espaco():
            assert await cen.cog.rodada_divulgacao(T) == 1
        antes = {d["direcao"]: d["proximo_em"] for d in await cen.banco.destinos_da_parceria(pid)}
        # "reinício": outro cog (novo token) sobre o MESMO banco. O que já foi enviado não sai de novo.
        novo = cog_parcerias.Parcerias(cen.bot)
        with sem_espaco():
            assert await novo.rodada_divulgacao(T + 60) == 0
        assert {d["direcao"]: d["proximo_em"] for d in await cen.banco.destinos_da_parceria(pid)} == antes
        # bot ficou 3 dias fora: tudo atrasado. Ninguém sai em rajada; é reagendado a partir de agora
        depois = T + 3 * 86400
        await cen.banco._exec("UPDATE parceria_destinos SET proximo_em = ?, claim_ate = 0", (T,))
        cen.canal_p1.enviados.clear()
        cen.divulg.enviados.clear()
        with sem_espaco():
            assert await novo.rodada_divulgacao(depois) == 0
            assert await novo.rodada_divulgacao(depois) == 0
        assert not cen.canal_p1.enviados and not cen.divulg.enviados
        for d in await cen.banco.destinos_da_parceria(pid):
            assert d["proximo_em"] > depois and regras.esta_na_janela(d["proximo_em"], 12, 22)

    rodar(corpo)


def test_claim_atomico_dois_processos_nao_pegam_o_mesmo_destino():
    async def corpo(cen):
        T = hoje_as(15)
        await preparar_envio(cen, T)
        a = await cen.banco.destino_reivindicar("proc-A", T)
        b = await cen.banco.destino_reivindicar("proc-B", T)
        c = await cen.banco.destino_reivindicar("proc-C", T)
        assert a is not None and b is not None and a["id"] != b["id"] and c is None  # 2 destinos, 3 tentativas
        # claim vencido (processo morreu) pode ser pego de novo
        assert await cen.banco.destino_reivindicar("proc-D", T + 1000) is not None

    rodar(corpo)


def test_agendamento_sobrevive_ao_reinicio_do_banco():
    async def corpo(cen):
        pid = await fluxo_ate_ativa(cen, "Toca do Lobo", "mega", cen.p1, cen.canal_p1)
        antes = [dict(d) for d in await cen.banco.destinos_da_parceria(pid)]
        await cen.banco.fechar()
        await cen.banco.conectar()
        assert [dict(d) for d in await cen.banco.destinos_da_parceria(pid)] == antes

    rodar(corpo)


# ------------------------------------------------------------------ pendentes, revisão, relatório
def test_servidor_pendente_sai_sozinho_sem_fazer_nada():
    async def corpo(cen):
        await cen.banco.servidor_definir(PARC2, "pendente", "Vila Neon")
        servidores.definir(PARC2, "pendente")
        from database.util import agora as agora_real  # o servidor entrou "agora" (relógio real): o prazo se conta a partir daí, não de uma hora fixa do dia

        agora_ts = agora_real()
        assert await cen.cog.sair_de_pendentes(agora_ts) == []  # ainda não passou o prazo (acabou de entrar)
        saiu = await cen.cog.sair_de_pendentes(agora_ts + 7 * 3600)
        assert saiu == [PARC2] and cen.p2.saiu and not cen.canal_p2.enviados and await cen.banco.servidor_tipo(PARC2) is None
        assert not cen.casa.saiu

    rodar(corpo)


def test_revisao_pausa_quando_falha_e_reagenda_quando_ok():
    async def corpo(cen):
        pid = await fluxo_ate_ativa(cen, "Toca do Lobo", "mega", cen.p1, cen.canal_p1)
        T = hoje_as(15)
        await cen.banco._exec("UPDATE parcerias SET revisao_proxima = ? WHERE id = ?", (T - 10, pid))
        with patch("cogs.parcerias.asyncio.sleep", new=lambda s: _nada()):
            assert await cen.cog.rodada_revisao(T) == 1
        p = await cen.banco.parceria_obter(pid)
        assert p["status"] == "ativa" and p["revisao_proxima"] >= T + 29 * 86400
        # agora o convite some e os membros despencam
        await cen.banco._exec("UPDATE parcerias SET revisao_proxima = ? WHERE id = ?", (T - 10, pid))
        cen.p1.member_count = 20
        del cen.bot.convites_validos["inv"]
        cen.equipe.enviados.clear()
        with patch("cogs.parcerias.asyncio.sleep", new=lambda s: _nada()):
            await cen.cog.rodada_revisao(T)
            await cen.cog.rodada_revisao(T)  # repetir não duplica
        p = await cen.banco.parceria_obter(pid)
        assert p["status"] == "pausada" and "revisão" in p["motivo"]
        avisos = [m for m in cen.equipe.enviados if "revisão automática" in str(m.get("content", ""))]
        assert len(avisos) == 1 and "convite" in avisos[0]["content"]

    rodar(corpo)


def test_relatorio_mensal_so_contagens_uma_vez_por_lado():
    async def corpo(cen):
        pid = await fluxo_ate_ativa(cen, "Toca do Lobo", "mega", cen.p1, cen.canal_p1)
        p = await cen.banco.parceria_obter(pid)
        codigo = p["convite_vulpus_codigo"]
        T = hoje_as(15)
        mes_ant = regras.mes_anterior(T)
        await cen.banco._exec("UPDATE parcerias SET aprovado_em = 1 WHERE id = ?", (pid,))
        for _ in range(3):
            assert await cen.cog.entrada_pelo_convite(codigo)
        assert not await cen.cog.entrada_pelo_convite("outro-convite")
        await cen.banco._exec("UPDATE parceria_entradas SET mes = ?", (mes_ant,))
        cen.equipe.enviados.clear()
        cen.canal_p1.enviados.clear()
        assert await cen.cog.rodada_relatorios(T) == 2
        assert "3" in cen.equipe.enviados[0]["embed"].description and "3" in cen.canal_p1.enviados[-1]["embed"].description
        assert await cen.cog.rodada_relatorios(T) == 0  # nada de duplicar
        assert await cog_parcerias.Parcerias(cen.bot).rodada_relatorios(T + 60) == 0  # nem depois de reiniciar
        tabelas = {r["name"]: [c["name"] for c in await cen.banco._todos(f"PRAGMA table_info({r['name']})")] for r in await cen.banco._todos("SELECT name FROM sqlite_master WHERE name LIKE 'parceria_entradas'")}
        assert tabelas["parceria_entradas"] == ["parceria_id", "mes", "entradas"]  # só contagem: nenhum dado de pessoa

    rodar(corpo)


# ------------------------------------------------------------------ promoção, edição, mural
def test_promocao_normal_para_mega_passa_por_aprovacao_humana():
    async def corpo(cen):
        pid = await fluxo_ate_ativa(cen, "Toca do Lobo", "normal", cen.p1, cen.canal_p1)
        ok, texto = await cen.cog.mudar_modalidade(pid, "mega", DONO)
        p = await cen.banco.parceria_obter(pid)
        assert ok and p["modalidade"] == "normal" and p["promocao_pendente"] == 1 and await cen.banco.destinos_da_parceria(pid) == []
        assert (await cen.banco.parcerias_publicas()) == []
        ok, _ = await cen.cog.aprovar(pid, DONO)
        p = await cen.banco.parceria_obter(pid)
        assert ok and p["modalidade"] == "mega" and p["promocao_pendente"] == 0 and len(await cen.banco.destinos_da_parceria(pid)) == 2
        assert not (await cen.cog.aprovar(pid, DONO))[0]  # clicar duas vezes não promove de novo
        ok, _ = await cen.cog.mudar_modalidade(pid, "normal", DONO)
        assert ok and await cen.banco.destinos_da_parceria(pid) == [] and await cen.banco.parcerias_publicas() == []

    rodar(corpo)


def test_edicao_do_parceiro_fica_pendente_ate_a_equipe_aprovar():
    async def corpo(cen):
        pid = await fluxo_ate_ativa(cen, "Toca do Lobo", "mega", cen.p1, cen.canal_p1)
        cen.bot.convites_validos["novo"] = convite(PARC1)
        it = FakeInteracao(cen.bot, cen.p1, admin_parceiro(cen, cen.p1))
        await cen.cog.editar.callback(cen.cog, it, "Nova descrição @everyone  com   espaços", "https://discord.gg/novo")
        p = await cen.banco.parceria_obter(pid)
        assert p["descricao"] == "Uma comunidade de construtores." and p["convite"] == "https://discord.gg/inv"  # público não mudou
        assert "@​everyone" in p["descricao_pendente"] and p["convite_pendente"] == "https://discord.gg/novo"
        assert (await cen.banco.parcerias_publicas())[0]["descricao"].startswith("Uma comunidade")
        ok, _ = await cen.cog.decidir_edicao(pid, True, DONO)
        pub = (await cen.banco.parcerias_publicas())[0]
        assert ok and pub["descricao"].startswith("Nova descrição") and pub["convite"] == "https://discord.gg/novo"
        assert not (await cen.cog.decidir_edicao(pid, True, DONO))[0]

    rodar(corpo)


def test_edicao_recusada_mantem_o_antigo():
    async def corpo(cen):
        pid = await fluxo_ate_ativa(cen, "Toca do Lobo", "mega", cen.p1, cen.canal_p1)
        it = FakeInteracao(cen.bot, cen.p1, admin_parceiro(cen, cen.p1))
        await cen.cog.editar.callback(cen.cog, it, "Texto novo", None)
        ok, _ = await cen.cog.decidir_edicao(pid, False, DONO)
        p = await cen.banco.parceria_obter(pid)
        assert ok and p["descricao"].startswith("Uma comunidade") and p["descricao_pendente"] == ""

    rodar(corpo)


def test_recusar_pedido_e_kiza_sai():
    async def corpo(cen):
        pid, codigo = await novo_pedido(cen, "Toca do Lobo", "normal")
        await vincular(cen, cen.p1, cen.canal_p1, codigo)
        ok, _ = await cen.cog.recusar(pid, DONO, "fora do perfil")
        p = await cen.banco.parceria_obter(pid)
        assert ok and p["status"] == "recusada" and p["motivo"] == "fora do perfil" and cen.p1.saiu
        assert not (await cen.cog.recusar(pid, DONO))[0]

    rodar(corpo)


def test_mural_lista_so_ativas():
    async def corpo(cen):
        pid = await fluxo_ate_ativa(cen, "Toca do Lobo", "mega", cen.p1, cen.canal_p1)
        texto = await cen.cog.texto_mural()
        assert "Toca do Lobo" in texto and "Mega" in texto and "https://discord.gg/inv" in texto
        await cen.cog.pausar(pid, DONO)
        assert await cen.cog.texto_mural() == ""

    rodar(corpo)


# ------------------------------------------------------------------ pedido pelo painel e prospecção
def test_pedido_pelo_painel_pendente_e_duplicado_barrado():
    async def corpo(cen):
        cen.bot.convites_validos["novo1"] = convite(7777)
        dono_msg = FakeMembro(ZE, cen.casa)
        cen.bot.usuarios[ZE] = type("U", (), {"enviadas": [], "send": lambda self, t: self.enviadas.append(t) or _nada()})()
        it = FakeInteracao(cen.bot, cen.casa, dono_msg)
        await cen.cog.receber_pedido(it, "Ilha Verde", "https://discord.gg/novo1", "120", "mega", "equipe ativa")
        linhas = await cen.banco.parceria_listar(None, "solicitada")
        assert len(linhas) == 1 and linhas[0]["nome"] == "Ilha Verde" and linhas[0]["modalidade_pedida"] == "mega" and "Pedido enviado" in it.textos
        assert any(m.get("view") is not None for m in cen.equipe.enviados)  # chegou à equipe com botões
        # mesmo convite, outro nome, e mesmo nome com outro convite: ambos barrados com simpatia
        it2 = FakeInteracao(cen.bot, cen.casa, dono_msg)
        await cen.cog.receber_pedido(it2, "Outro Nome", "discord.gg/novo1", "10", "parceria", "")
        it3 = FakeInteracao(cen.bot, cen.casa, dono_msg)
        await cen.cog.receber_pedido(it3, "ilha verde", "https://discord.gg/zzz", "10", "parceria", "")
        assert ("radar" in it2.textos or "Já existe" in it2.textos) and ("radar" in it3.textos or "Já existe" in it3.textos)
        assert len(await cen.banco.parceria_listar(None, "solicitada")) == 1
        # a equipe libera: gera o código (uma vez) e o status avança
        pid = linhas[0]["id"]
        ok, texto = await cen.cog.aprovar(pid, DONO)
        assert ok and "VULP-" in texto and (await cen.banco.parceria_obter(pid))["status"] == "aguardando_vinculo"
        assert not (await cen.cog.aprovar(pid, DONO))[0] or (await cen.banco.parceria_obter(pid))["status"] != "solicitada"
        assert len(await cen.banco._todos("SELECT * FROM parceria_codigos WHERE parceria_id = ?", (pid,))) == 1

    rodar(corpo)


def test_convite_do_proprio_servidor_no_pedido_e_barrado():
    async def corpo(cen):
        cen.bot.convites_validos["meu"] = convite(CASA)
        it = FakeInteracao(cen.bot, cen.casa, FakeMembro(ZE, cen.casa))
        await cen.cog.receber_pedido(it, "Eu Mesma", "https://discord.gg/meu", "10", "parceria", "")
        assert "próprio servidor" in it.textos and not await cen.banco.parceria_listar(None, "solicitada")

    rodar(corpo)


def test_prospeccao_convidar_mensagem_pronta_e_funil_avanca_sozinho():
    async def corpo(cen):
        s = FakeInteracao(cen.bot, cen.casa, staff(cen))
        await cen.cog.pros_adicionar.callback(cen.cog, s, "Reino Azul", "Maria", "DM no Instagram", "achei no TikTok", 3)
        cid = (await cen.banco.prospeccao_listar())[0]["id"]
        it = FakeInteracao(cen.bot, cen.casa, staff(cen))
        await cen.cog.convidar.callback(cen.cog, it, cid, "normal")
        assert "interessados" in it.textos  # status 'contatado' ainda não pode
        await cen.cog.pros_status.callback(cen.cog, it, cid, "interessado", None, None)
        it = FakeInteracao(cen.bot, cen.casa, staff(cen))
        await cen.cog.convidar.callback(cen.cog, it, cid, "normal")
        texto = it.textos
        import re
        codigo = re.search(r"VULP-[A-Z0-9]{4}-[A-Z0-9]{4}", texto).group(0)
        assert "Reino Azul" in texto and "seja-parceiro" in texto and "client_id=777" in texto and f"permissions={19456}" in texto
        a = {k: v[0] for k, v in config.AJUSTES.items()}
        assert str(a["parceria_normal_membros"]) in texto and str(a["parceria_mega_membros"]) in texto  # requisitos lidos do config
        assert not cen.canal_p1.enviados and not cen.canal_p2.enviados  # a Kiza não manda nada a ninguém
        c = await cen.banco.prospeccao_obter(cid)
        assert c["parceria_id"] > 0
        # pedir outro código invalida o anterior
        it_b = FakeInteracao(cen.bot, cen.casa, staff(cen))
        await cen.cog.convidar.callback(cen.cog, it_b, cid, "normal")
        outro = re.search(r"VULP-[A-Z0-9]{4}-[A-Z0-9]{4}", it_b.textos).group(0)
        assert outro != codigo and (await cen.banco.parceria_codigo_buscar(regras.hash_codigo(codigo)))[0] == "invalido"
        # o parceiro vincula: o funil vai a 'em análise'; ao aprovar, 'fechado'
        await vincular(cen, cen.p1, cen.canal_p1, outro)
        assert (await cen.banco.prospeccao_obter(cid))["status"] == "em_analise"
        ok, _ = await cen.cog.aprovar(c["parceria_id"], DONO)
        assert ok and (await cen.banco.prospeccao_obter(cid))["status"] == "fechado"

    rodar(corpo)


def test_prospeccao_recusa_descarta_e_lembrete_persistido():
    async def corpo(cen):
        s = FakeInteracao(cen.bot, cen.casa, staff(cen))
        await cen.cog.pros_adicionar.callback(cen.cog, s, "Reino Azul", "Maria", "e-mail", None, 2)
        cid = (await cen.banco.prospeccao_listar())[0]["id"]
        assert await cen.cog.rodada_lembretes(hoje_as(15)) == 0
        cen.equipe.enviados.clear()
        assert await cen.cog.rodada_lembretes(hoje_as(15) + 3 * 86400) == 1
        assert "Reino Azul" in cen.equipe.enviados[0]["content"]
        assert await cen.cog.rodada_lembretes(hoje_as(15) + 4 * 86400) == 0  # lembrete só uma vez (e persistido)
        await cen.banco.prospeccao_atualizar(cid, "interessado")
        it = FakeInteracao(cen.bot, cen.casa, staff(cen))
        await cen.cog.convidar.callback(cen.cog, it, cid, "normal")
        import re
        codigo = re.search(r"VULP-[A-Z0-9]{4}-[A-Z0-9]{4}", it.textos).group(0)
        await vincular(cen, cen.p1, cen.canal_p1, codigo)
        pid = (await cen.banco.prospeccao_obter(cid))["parceria_id"]
        await cen.cog.recusar(pid, DONO, "")
        assert (await cen.banco.prospeccao_obter(cid))["status"] == "descartado"

    rodar(corpo)


def test_kit_e_listagens_da_equipe():
    async def corpo(cen):
        it = FakeInteracao(cen.bot, cen.casa, staff(cen))
        await cen.cog.kit.callback(cen.cog, it, "requisitos")
        assert "50" in it.textos and "150" in it.textos
        await fluxo_ate_ativa(cen, "Toca do Lobo", "mega", cen.p1, cen.canal_p1)
        it = FakeInteracao(cen.bot, cen.casa, staff(cen))
        await cen.cog.listar.callback(cen.cog, it, "mega", "ativa")
        assert "Toca do Lobo" in it.textos
        it = FakeInteracao(cen.bot, cen.casa, staff(cen))
        await cen.cog.listar.callback(cen.cog, it, "normal", None)
        assert "Nenhuma" in it.textos

    rodar(corpo)


def test_parceiro_pausar_kiza_e_sair():
    async def corpo(cen):
        pid = await fluxo_ate_ativa(cen, "Toca do Lobo", "mega", cen.p1, cen.canal_p1)
        it = FakeInteracao(cen.bot, cen.p1, admin_parceiro(cen, cen.p1))
        await cen.cog.pausar_kiza.callback(cen.cog, it)
        d = await cen.banco.destino_obter(pid, "vulpus_no_parceiro")
        assert d["pausado"] == 1 and (await cen.banco.destino_obter(pid, "parceiro_na_vulpus"))["pausado"] == 0
        it = FakeInteracao(cen.bot, cen.p1, admin_parceiro(cen, cen.p1))
        await cen.cog.sair.callback(cen.cog, it)
        assert (await cen.banco.parceria_obter(pid))["status"] == "encerrada" and cen.p1.saiu
        it = FakeInteracao(cen.bot, cen.p1, FakeMembro(ZE, cen.p1))
        await cen.cog.sair.callback(cen.cog, it)
        assert "Gerenciar Servidor" in it.textos

    rodar(corpo)


def test_nenhuma_chamada_de_ia_no_sistema_de_parcerias():
    import inspect

    import database.parcerias as dbp
    import utils.parcerias as up

    for modulo in (cog_parcerias, tp, up, dbp):
        fonte = inspect.getsource(modulo)
        for proibido in ("cerebro", "anthropic", "Cerebro"):
            linhas = [l for l in fonte.splitlines() if proibido in l and not l.lstrip().startswith(("#", '"""')) and "NÃO usa IA" not in l and "nada de cogs/cerebro" not in l]
            assert not [l for l in linhas if "import" in l or "get_cog" in l or "messages.create" in l], (modulo.__name__, linhas)


def test_cargo_de_parceiro_dado_ao_aprovar_e_tirado_ao_encerrar():
    from types import SimpleNamespace

    class Cargo:
        def __init__(self):
            self.id = 777

    class MembroRoles:
        def __init__(self):
            self.roles = []

        async def add_roles(self, cargo, reason=None):
            self.roles.append(cargo)

        async def remove_roles(self, cargo, reason=None):
            self.roles.remove(cargo)

    async def corpo(cen):
        cargo, membro = Cargo(), MembroRoles()
        casa = cen.cog.guild_casa()
        casa.get_member = lambda uid: membro if uid == 4242 else None
        casa.get_role = lambda rid: cargo if rid == 777 else None
        await cen.banco.set_config(casa.id, "cargo_parceiro", "777")
        p = {"id": 1, "responsavel_id": 4242}
        await cen.cog._marcar_parceiro(p, True)
        assert membro.roles == [cargo]
        await cen.cog._marcar_parceiro(p, True)  # idempotente
        assert membro.roles == [cargo]
        await cen.cog._marcar_parceiro(p, False)  # sem outra parceria ativa dele: tira
        assert membro.roles == []
        await cen.cog._marcar_parceiro({"id": 2, "responsavel_id": 999}, True)  # fora do servidor: ignora sem erro

    rodar(corpo)
