"""/parceria forcar: só o dono da VULPUS força uma Mega ignorando os requisitos de tamanho; o resto continua valendo."""
import datetime as dt
from unittest.mock import patch

import discord

from cogs import parcerias as cog_parcerias
from parcerias_fakes import CASA, DONO, PARC1, PARC2, ZE, FakeInteracao, FakeMembro, admin_parceiro, convite, http_exc, rodar
from test_parcerias import fluxo_ate_ativa, hoje_as, novo_pedido, preparar_envio, vincular


def pequeno(guild, membros=20, dias=10):
    guild.member_count = membros
    guild.created_at = dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=dias)


async def forcar(cen, pid, quem, motivo="é amigo da casa", modalidade="mega", ignorar_teto=False):
    it = FakeInteracao(cen.bot, cen.casa, quem)
    await cen.cog.cmd_forcar.callback(cen.cog, it, pid, motivo, modalidade, ignorar_teto)
    return it


async def pedido_pequeno(cen, guild=None, canal=None, code="inv", **kw):
    guild, canal = guild or cen.p1, canal or cen.canal_p1
    pequeno(guild)
    pid, codigo = await novo_pedido(cen, guild.name, "mega")
    await vincular(cen, guild, canal, codigo, code, **kw)
    return pid


def test_aprovacao_comum_barra_requisitos_de_tamanho_e_nao_barra_quem_atinge():
    async def corpo(cen):
        pid = await pedido_pequeno(cen)
        ok, texto = await cen.cog.aprovar(pid, DONO)
        assert not ok and "requisitos" in texto and "Membros" in texto and "forcar" in texto
        assert (await cen.banco.parceria_obter(pid))["status"] == "em_analise"
        # o selo de aviso aparece no resumo da equipe
        assert any("Requisitos não atingidos" in str(f.value) or "Requisitos não atingidos" in f.name for m in cen.equipe.enviados for f in m["embed"].fields)

    rodar(corpo)


def test_nao_dono_e_barrado_mesmo_com_permissao_e_admin():
    async def corpo(cen):
        pid = await pedido_pequeno(cen)
        for quem in (FakeMembro(ZE, cen.casa, admin=True), FakeMembro(ZE, cen.casa, manage_guild=True)):
            it = await forcar(cen, pid, quem)
            assert "Só o dono" in it.textos
        p = await cen.banco.parceria_obter(pid)
        assert p["status"] == "em_analise" and p["forcada"] == 0
        negados = [r for r in await cen.banco._todos("SELECT * FROM auditoria WHERE acao = 'parceria_forcar_negado'")]
        assert len(negados) == 2 and negados[0]["resultado"] == "negado"
        # num servidor parceiro nem o dono do parceiro força
        it = FakeInteracao(cen.bot, cen.p1, admin_parceiro(cen, cen.p1))
        await cen.cog.cmd_forcar.callback(cen.cog, it, pid, "tentando", "mega", False)
        assert (await cen.banco.parceria_obter(pid))["forcada"] == 0

    rodar(corpo)


def test_dono_forca_ignorando_requisitos_e_fluxo_segue_normal():
    async def corpo(cen):
        pid = await pedido_pequeno(cen)
        it = await forcar(cen, pid, FakeMembro(DONO, cen.casa), "projeto amigo")
        p = await cen.banco.parceria_obter(pid)
        assert p["status"] == "ativa" and p["modalidade"] == "mega" and p["forcada"] == 1 and p["forcada_por"] == DONO and p["forcada_motivo"] == "projeto amigo" and p["forcada_em"] > 0
        assert "forçada" in it.textos
        # o resto do fluxo é o normal: convite rastreado, destinos, divulgação, site (sem selo)
        assert p["convite_vulpus_codigo"].startswith("trk") and len(await cen.banco.destinos_da_parceria(pid)) == 2
        publicos = await cen.banco.parcerias_publicas()
        assert len(publicos) == 1 and "forc" not in " ".join(publicos[0].keys())
        T = hoje_as(15)
        await cen.banco._exec("UPDATE parceria_destinos SET proximo_em = ?", (T - 60,))
        with patch.object(cog_parcerias, "ESPACO_ENVIOS_S", 0):
            assert await cen.cog.rodada_divulgacao(T) == 1
        # auditoria e selo na listagem da equipe
        aud = await cen.banco._todos("SELECT * FROM auditoria WHERE acao = 'parceria_forcada'")
        assert len(aud) == 1 and aud[0]["ator_id"] == str(DONO) and aud[0]["motivo"] == "projeto amigo" and aud[0]["alvo_id"] == str(pid)
        lista = FakeInteracao(cen.bot, cen.casa, FakeMembro(DONO, cen.casa))
        await cen.cog.listar.callback(cen.cog, lista, None, None)
        assert "🔶 forçada" in lista.textos

    rodar(corpo)


def test_forcar_nao_pula_vetos_canal_convite_nem_vinculo():
    async def corpo(cen):
        # vetos declarados
        pid = await pedido_pequeno(cen, idioma=False)
        assert "vetos" in (await forcar(cen, pid, FakeMembro(DONO, cen.casa))).textos
        assert (await cen.banco.parceria_obter(pid))["status"] == "em_analise" and (await cen.banco.parceria_obter(pid))["modalidade_pedida"] == "mega"
        # canal sem permissão da Kiza
        pid2 = await pedido_pequeno(cen, cen.p2, cen.canal_p2, "invB")
        cen.canal_p2.perms = False
        assert "Não consigo enviar" in (await forcar(cen, pid2, FakeMembro(DONO, cen.casa))).textos
        cen.canal_p2.perms = True
        # convite que deixou de valer
        del cen.bot.convites_validos["invB"]
        assert "convite" in (await forcar(cen, pid2, FakeMembro(DONO, cen.casa))).textos.lower()
        cen.bot.convites_validos["invB"] = convite(PARC2)
        # Kiza fora do servidor do parceiro
        del cen.bot._guilds[PARC2]
        assert "não estou mais" in (await forcar(cen, pid2, FakeMembro(DONO, cen.casa))).textos
        assert (await cen.banco.parceria_obter(pid2))["forcada"] == 0
        # sem vínculo por código: não dá para forçar um pedido que ninguém vinculou
        pid3, _codigo = await novo_pedido(cen, "Sem vínculo", "mega")
        assert "vinculado por código" in (await forcar(cen, pid3, FakeMembro(DONO, cen.casa))).textos
        barrados = await cen.banco._todos("SELECT * FROM auditoria WHERE acao = 'parceria_forcar_barrado'")
        assert len(barrados) == 4 and all(r["resultado"] == "falha" for r in barrados)

    rodar(corpo)


def test_duplicidade_continua_barrando_no_vinculo():
    async def corpo(cen):
        await pedido_pequeno(cen)
        pid2, codigo2 = await novo_pedido(cen, "Outro pedido", "mega")
        it = await vincular(cen, cen.p1, cen.canal_p1, codigo2)
        assert "já tem um pedido" in it.textos

    rodar(corpo)


def test_teto_so_com_ignorar_teto_explicito():
    async def corpo(cen):
        await cen.banco.definir_ajuste(CASA, "parceria_mega_max", 1)
        await fluxo_ate_ativa(cen, "Toca do Lobo", "mega", cen.p1, cen.canal_p1, "invA")
        pid = await pedido_pequeno(cen, cen.p2, cen.canal_p2, "invB")
        it = await forcar(cen, pid, FakeMembro(DONO, cen.casa))
        assert "limite" in it.textos  # barrado pelo teto
        assert (await cen.banco.parceria_obter(pid))["status"] == "em_analise"
        it = await forcar(cen, pid, FakeMembro(DONO, cen.casa), ignorar_teto=True)
        p = await cen.banco.parceria_obter(pid)
        assert p["status"] == "ativa" and p["forcada"] == 1 and await cen.banco.parcerias_mega_ativas() == 2
        aud = await cen.banco._todos("SELECT * FROM auditoria WHERE acao = 'parceria_forcada'")
        assert "teto ignorado" in aud[0]["depois"]

    rodar(corpo)


def test_revisao_da_forcada_avisa_mas_nao_pausa_por_tamanho():
    async def corpo(cen):
        pid = await pedido_pequeno(cen)
        await forcar(cen, pid, FakeMembro(DONO, cen.casa))
        T = hoje_as(15)
        await cen.banco._exec("UPDATE parcerias SET revisao_proxima = ? WHERE id = ?", (T - 10, pid))
        cen.p1.member_count = 3  # despencou
        cen.equipe.enviados.clear()

        async def nada(_s):
            return None

        with patch("cogs.parcerias.asyncio.sleep", new=nada):
            await cen.cog.rodada_revisao(T)
        assert (await cen.banco.parceria_obter(pid))["status"] == "ativa"
        assert any("forçada" in str(m.get("content", "")) for m in cen.equipe.enviados)
        # mas convite sumido continua pausando
        await cen.banco._exec("UPDATE parcerias SET revisao_proxima = ? WHERE id = ?", (T - 10, pid))
        del cen.bot.convites_validos["inv"]
        with patch("cogs.parcerias.asyncio.sleep", new=nada):
            await cen.cog.rodada_revisao(T)
        assert (await cen.banco.parceria_obter(pid))["status"] == "pausada"

    rodar(corpo)
