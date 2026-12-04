"""Heartbeat para a Solaris: assinatura idêntica à do repositório ANUBIS, corpo mínimo e desligado sem variáveis."""
import json

from cogs import anubis_ponte as ap

# calculado com nucleo/ponte.py:assinar do repositório ANUBIS (mesmo protocolo)
VETOR = "6c94d5d89086aea7a26673c010202d089e8ef0c21318be3a5de9d06a563b05c2"


def test_assinatura_igual_a_da_solaris():
    corpo = b'{"ping_ms":40,"uptime_s":10,"versao":"1.0"}'
    assert ap.assinar("segredo-de-teste", "vulpus", 1700000000, "abcdef0123456789abcdef01", corpo) == VETOR


def test_pedido_so_leva_versao_latencia_e_uptime():
    corpo, cab = ap.montar_pedido("s", "vulpus", "1.44.0", 42, 99, 1700000000.5)
    assert json.loads(corpo) == {"ping_ms": 42, "uptime_s": 99, "versao": "1.44.0"}
    assert cab["X-Anubis-Projeto"] == "vulpus" and cab["X-Anubis-Ts"] == "1700000000" and len(cab["X-Anubis-Nonce"]) == 24
    assert cab["X-Anubis-Assinatura"] == ap.assinar("s", "vulpus", 1700000000, cab["X-Anubis-Nonce"], corpo)


def test_valores_absurdos_sao_limitados():
    corpo, _ = ap.montar_pedido("s", "vulpus", "v" * 500, 10**9, -5, 1.0)
    d = json.loads(corpo)
    assert len(d["versao"]) == 80 and d["ping_ms"] == 10**6 and d["uptime_s"] == 0


def test_desligada_sem_variaveis(monkeypatch):
    monkeypatch.delenv("ANUBIS_URL", raising=False); monkeypatch.delenv("ANUBIS_SEGREDO", raising=False)
    assert ap.AnubisPonte(bot=object()).ligado is False
    monkeypatch.setenv("ANUBIS_URL", "https://x"); monkeypatch.setenv("ANUBIS_SEGREDO", "s")
    assert ap.AnubisPonte(bot=object()).ligado is True


def test_evento_de_novidade_e_assinado_e_sem_texto_perigoso():
    corpo, cab = ap.montar_evento("s", "vulpus", "novidade", "VULPUS v1.46.0", "Veja https://x.com e <@123> discord.gg/abc: novo!", 1700000000.5)
    d = json.loads(corpo)
    assert d["tipo"] == "novidade" and d["codigo"] == "VULPUS v1.46.0"
    assert not any(x in d["detalhe"] for x in ("@", "<", ">", "http", "discord.gg"))
    assert len(d["detalhe"]) <= 80
    assert cab["X-Anubis-Assinatura"] == ap.assinar("s", "vulpus", 1700000000, cab["X-Anubis-Nonce"], corpo)


def test_manchete_da_versao_atual_passa_pelo_filtro_da_ponte():
    import config
    import textos_novidades
    assert textos_novidades.MANCHETE_INFO == ap.curto(textos_novidades.MANCHETE_INFO) and textos_novidades.MANCHETE_INFO
    assert ap.curto(f"VULPUS v{config.VERSAO}") == f"VULPUS v{config.VERSAO}"
