"""Exportação das parcerias da Kiza para o site da Anúbis: assinatura igual à do site e só o convênio (a execução das campanhas agora é da Solaris)."""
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


def test_sincronia_leva_so_o_convenio_sem_duplicar_e_sem_dados_privados():
    async def corpo(cen):
        await fluxo_ate_ativa(cen, "Toca do Lobo", "mega", cen.p1, cen.canal_p1)
        c = cog(cen)
        itens = await c.itens_de_sincronia()
        assert len(itens) == 1
        assert set(itens[0]) == {"guild_id", "nome", "modalidade", "status", "aprovado_em", "canal_id"}
        assert itens[0]["canal_id"].isdigit()
        assert itens[0]["guild_id"] == str(PARC1) and itens[0]["status"] == "ativa" and itens[0]["modalidade"] == "mega"

    rodar(corpo)
