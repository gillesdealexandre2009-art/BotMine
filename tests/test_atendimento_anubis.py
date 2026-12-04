"""O atendimento saiu da Kiza: os botões antigos de tíquete levam à ANÚBIS, e nada novo abre tíquete aqui."""
import re
from types import SimpleNamespace
from unittest.mock import AsyncMock

import config
from cogs import atendimento_anubis as aa


def test_destino_usa_convite_valido_senao_o_site(monkeypatch):
    monkeypatch.setenv("ANUBIS_CONVITE", "https://discord.gg/abc-123")
    assert aa.destino() == "https://discord.gg/abc-123"
    monkeypatch.setenv("ANUBIS_CONVITE", "http://evil.example/x")  # só convite do Discord, https
    monkeypatch.setenv("ANUBIS_SITE_URL", "https://site.exemplo/")
    assert aa.destino() == "https://site.exemplo/ecossistema/"
    monkeypatch.delenv("ANUBIS_CONVITE"); monkeypatch.delenv("ANUBIS_SITE_URL")
    assert aa.destino().startswith("https://") and aa.destino().endswith("/ecossistema/")


def test_o_botao_legado_cobre_todos_os_custom_ids_do_painel_antigo():
    padrao = re.compile(aa.BotaoLegado.__discord_ui_compiled_template__.pattern)
    for cid in ("kiza:ticket:abrir:feedback", "kiza:ticket:abrir:rank", "kiza:ticket:assumir", "kiza:ticket:fechar"):
        assert padrao.fullmatch(cid), cid
    assert not padrao.fullmatch("kiza:outra:coisa")


def test_aviso_e_botao_legado_respondem_so_para_quem_clicou():
    import asyncio

    async def corpo():
        e, v = aa.aviso()
        assert "ANÚBIS" in e.title and len(v.children) == 1 and v.children[0].url
        inter = SimpleNamespace(response=SimpleNamespace(send_message=AsyncMock()))
        await aa.BotaoLegado("kiza:ticket:fechar").callback(inter)
        kw = inter.response.send_message.await_args.kwargs
        assert kw["ephemeral"] is True and "ANÚBIS" in inter.response.send_message.await_args.args[0]

    asyncio.run(corpo())


def test_tiquetes_parcerias_e_paineis_da_equipe_nao_carregam_mais_na_kiza():
    for c in ("tickets", "parcerias", "painel_equipe", "administracao", "central_adm"):
        assert c not in config.COGS_PADRAO
    assert "atendimento_anubis" in config.COGS_PADRAO and "anubis_campanhas" in config.COGS_PADRAO
