"""Campanhas da Anúbis na Kiza: assinatura igual à do site, só envia com parceria ativa, nunca repete, respeita freio e mega. Sem rede e sem Discord."""
import time

import discord

from cogs import anubis_campanhas as ac
from parcerias_fakes import PARC1, PARC2, rodar
from test_parcerias import fluxo_ate_ativa

# calculado com servidor/seguranca.py:assinar do repositório SITEANUBIS (mesmo protocolo)
VETOR = "2b47439ff01fc75a0e420c6592175fadced0f72ec1972bda4926d75d702483ff"

MENSAGEM = {"titulo": "🦊 VULPUS · parceria", "descricao": "Uma comunidade para encontrar gente.", "campos": [["Sobre", "Comunidade e servidor Minecraft"], ["Entrar", "https://discord.gg/exemplo"]],
            "rodape": "Mensagem enviada pela Kiza a pedido da ANÚBIS.", "cor": "#E0902B"}


def campanha(cid=1, gid=PARC1, modalidade="normal", projeto="vulpus"):
    return {"id": cid, "guild_id": str(gid), "parceiro": "Toca do Lobo", "projeto": projeto, "modalidade": modalidade, "mensagem": MENSAGEM}


def cog(cen, monkeypatch_env=True):
    c = ac.AnubisCampanhas(cen.bot)
    c.url, c._segredo = "https://site.exemplo", "s"
    return c


def test_assinatura_igual_a_do_site():
    assert ac.assinar("segredo-de-teste", "get", "/api/bot/campanhas/pendentes", 1700000000, "abcdef0123456789abcdef01", b"") == VETOR
    cab = ac.cabecalhos("s", "POST", "/x", b"{}", 1700000000.9)
    assert cab["X-Anubis-Ts"] == "1700000000" and len(cab["X-Anubis-Nonce"]) == 24
    assert cab["X-Anubis-Assinatura"] == ac.assinar("s", "POST", "/x", 1700000000, cab["X-Anubis-Nonce"], b"{}")


def test_desligada_sem_variaveis(monkeypatch):
    monkeypatch.delenv("ANUBIS_SITE_URL", raising=False); monkeypatch.delenv("ANUBIS_SITE_SEGREDO", raising=False)
    assert ac.AnubisCampanhas(bot=object()).ligado is False
    monkeypatch.setenv("ANUBIS_SITE_URL", "https://x"); monkeypatch.setenv("ANUBIS_SITE_SEGREDO", "s")
    assert ac.AnubisCampanhas(bot=object()).ligado is True


def test_embed_respeita_limites_e_cor_invalida():
    e = ac.montar_embed({"titulo": "t" * 999, "descricao": "d" * 9999, "campos": [["n" * 999, "v" * 9999]] * 10, "rodape": "r" * 999, "cor": "zzz"})
    assert len(e.title) == 250 and len(e.description) == 1900 and len(e.fields) == 6
    assert len(e.fields[0].name) == 250 and len(e.fields[0].value) == 900 and len(e.footer.text) == 200
    assert ac.montar_embed(MENSAGEM).color.value == 0xE0902B


def test_envia_uma_vez_no_canal_de_parceria_sem_mencionar_e_registra():
    async def corpo(cen):
        pid = await fluxo_ate_ativa(cen, "Toca do Lobo", "normal", cen.p1, cen.canal_p1)
        antes = len(cen.canal_p1.enviados)
        c = cog(cen)
        ok, detalhe = await c.processar(campanha())
        assert ok and "enviada" in detalhe
        assert len(cen.canal_p1.enviados) == antes + 1
        env = cen.canal_p1.enviados[-1]
        assert isinstance(env["embed"], discord.Embed) and env["embed"].title.startswith("🦊")
        assert env["allowed_mentions"].everyone is False and env["allowed_mentions"].users is False and env["allowed_mentions"].roles is False
        ok2, detalhe2 = await c.processar(campanha())  # mesma campanha de novo (confirmação perdida): não reenvia
        assert ok2 and "já enviada" in detalhe2 and len(cen.canal_p1.enviados) == antes + 1
        envios = await cen.banco.envios_da_parceria(pid)
        assert [e["resultado"] for e in envios if e["direcao"] == ac.DIRECAO] == ["ok"]

    rodar(corpo)


def test_recusa_sem_parceria_ativa_e_mega_em_parceria_normal():
    async def corpo(cen):
        c = cog(cen)
        ok, motivo = await c.processar(campanha(1, PARC2))
        assert not ok and "parceria ativa" in motivo
        await fluxo_ate_ativa(cen, "Toca do Lobo", "normal", cen.p1, cen.canal_p1)
        ok, motivo = await c.processar(campanha(2, PARC1, "mega"))
        assert not ok and "mega" in motivo
        assert await c.processar({**campanha(3), "projeto": "outro"}) == (False, "projeto desconhecido")
        assert not cen.canal_p1.enviados or all("embed" not in m or m["embed"].title != "🦊 VULPUS · parceria" for m in cen.canal_p1.enviados)

    rodar(corpo)


def test_freio_de_20h_por_servidor_e_queda_no_meio_nao_reenvia():
    async def corpo(cen):
        await fluxo_ate_ativa(cen, "Toca do Lobo", "normal", cen.p1, cen.canal_p1)
        c = cog(cen)
        assert (await c.processar(campanha(1)))[0] is True
        ok, motivo = await c.processar(campanha(2))
        assert not ok and "freio" in motivo
        await cen.banco.estado_set(f"anubis_camp_guild_{PARC1}", str(time.time() - 21 * 3600))
        await cen.banco.estado_set("anubis_camp_3", "enviando")  # processo caiu depois de gravar e antes de confirmar
        n = len(cen.canal_p1.enviados)
        ok, motivo = await c.processar(campanha(3))
        assert not ok and "interrompido" in motivo and len(cen.canal_p1.enviados) == n
        assert (await c.processar(campanha(4)))[0] is True  # passadas as 20 h, a próxima segue normalmente

    rodar(corpo)


def test_canal_sem_permissao_vira_falha_com_motivo_e_nao_reenvia():
    async def corpo(cen):
        await fluxo_ate_ativa(cen, "Toca do Lobo", "normal", cen.p1, cen.canal_p1)
        cen.canal_p1.perms = False
        c = cog(cen)
        ok, motivo = await c.processar(campanha())
        assert not ok and "permiss" in motivo
        cen.canal_p1.perms = True
        ok, motivo = await c.processar(campanha(2))
        assert ok  # canal corrigido: a campanha seguinte funciona

    rodar(corpo)


def test_rodada_pede_executa_e_informa_o_resultado():
    async def corpo(cen):
        await fluxo_ate_ativa(cen, "Toca do Lobo", "normal", cen.p1, cen.canal_p1)
        c = cog(cen)
        chamadas = []

        async def falso(metodo, caminho, dados=None):
            chamadas.append((metodo, caminho, dados))
            if metodo == "GET":
                return {"campanhas": [campanha(7), campanha(8, PARC2)]}
            return {"atualizada": True}

        c._chamar = falso
        assert await c.rodada() == 1
        assert chamadas[0][:2] == ("GET", "/api/bot/campanhas/pendentes")
        resultados = {cam: d for m, cam, d in chamadas[1:] if m == "POST"}
        assert resultados["/api/bot/campanhas/7/resultado"]["ok"] is True
        assert resultados["/api/bot/campanhas/8/resultado"]["ok"] is False and "parceria ativa" in resultados["/api/bot/campanhas/8/resultado"]["detalhe"]

    rodar(corpo)


def test_site_fora_do_ar_nao_derruba_nem_envia():
    async def corpo(cen):
        await fluxo_ate_ativa(cen, "Toca do Lobo", "normal", cen.p1, cen.canal_p1)
        c = cog(cen)

        async def fora(*a, **k):
            return None

        c._chamar = fora
        n = len(cen.canal_p1.enviados)
        assert await c.rodada() == 0 and c._falhas == 1 and len(cen.canal_p1.enviados) == n

    rodar(corpo)


def test_sincronia_leva_so_o_convenio_sem_duplicar_e_sem_dados_privados():
    async def corpo(cen):
        await fluxo_ate_ativa(cen, "Toca do Lobo", "mega", cen.p1, cen.canal_p1)
        c = cog(cen)
        itens = await c.itens_de_sincronia()
        assert len(itens) == 1
        assert set(itens[0]) == {"guild_id", "nome", "modalidade", "status", "aprovado_em"}
        assert itens[0]["guild_id"] == str(PARC1) and itens[0]["status"] == "ativa" and itens[0]["modalidade"] == "mega"

    rodar(corpo)
