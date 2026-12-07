"""Testes do Callmaker: textos limpos, permissões da call e o banco (dono, listas, apagar)."""
from __future__ import annotations

import asyncio
import tempfile
from pathlib import Path

import discord

from cogs import callmaker as C


def test_titulo_e_limite():
    assert C.limpar_titulo("  Resenha   boa  ") == "Resenha boa"
    assert C.limpar_titulo("entra em https://x.com agora") == "entra em agora"
    assert C.limpar_titulo("@everyone `oi`") == "everyone oi"
    assert len(C.limpar_titulo("a" * 80)) <= C.TITULO_MAX
    assert C.titulo_valido("ok") and not C.titulo_valido("a") and not C.titulo_valido("")
    assert C.ler_limite("") == 0 and C.ler_limite("5") == 5 and C.ler_limite("25") == 25
    assert C.ler_limite("26") is None and C.ler_limite("-1") is None and C.ler_limite("abc") is None


def test_nome_do_canal():
    assert C.nome_canal("jogando", "Duo", "aberta") == "🎮・Duo"
    assert C.nome_canal("estudo", "Prova", "fechada").endswith("🔒")
    assert C.nome_canal("inexistente", "X1", "aberta").startswith("💬")


def _ow(modo, **kw):
    base = dict(padrao="pad", eu="eu", dono="dono", modo=modo, membro_role="membro", staff_roles=["staff"], clan_roles=[], convidados=[], bloqueados=[])
    base.update(kw)
    return C.montar_overwrites(**base)


def test_permissoes_aberta_e_fechada():
    aberta, fechada = _ow("aberta"), _ow("fechada")
    assert aberta["pad"].view_channel is False and aberta["pad"].connect is False
    assert aberta["membro"].connect is True and fechada["membro"].connect is False
    assert aberta["dono"].connect is True and fechada["dono"].connect is True
    assert fechada["staff"].connect is True and fechada["staff"].move_members is True
    assert aberta["eu"].manage_channels is True
    for ow in (aberta, fechada):  # ninguém ganha administração
        assert all(getattr(p, "administrator", None) in (None, False) for p in ow.values())


def test_convidados_cla_e_bloqueados():
    ow = _ow("fechada", clan_roles=["cla"], convidados=["amiga"], bloqueados=["chato"])
    assert ow["cla"].connect is True and ow["amiga"].connect is True
    assert ow["chato"].connect is False and ow["chato"].view_channel is False


def test_sem_cargo_membro_aberta_libera_todos():
    ow = _ow("aberta", membro_role=None)
    assert ow["pad"].connect is True


def test_banco_das_calls():
    from database import Banco

    async def cenario():
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
            banco = Banco(str(Path(d) / "t.db"))
            await banco.conectar()
            try:
                await banco.call_criar(1, 100, 7, "aberta", "jogando", "Duo", ["3"], vazio_desde=50)
                r = await banco.call_do_dono(1, 7)
                assert r["canal_id"] == 100 and r["clas"] == ["3"] and r["convidados"] == [] and r["vazio_desde"] == 50
                await banco.call_atualizar(1, 100, convidados=[9, 10], modo="fechada", lixo="x")
                r = await banco.call_obter(1, 100)
                assert r["convidados"] == [9, 10] and r["modo"] == "fechada"
                assert len(await banco.calls_todas(1)) == 1 and await banco.calls_todas(2) == []
                await banco.call_apagar(1, 100)
                assert await banco.call_obter(1, 100) is None
            finally:
                await banco.fechar()

    asyncio.run(cenario())


def test_linha_da_call():
    class Canal:
        members = [1, 2]
        user_limit = 0

    txt = C.linha_da_call({"canal_id": 5, "dono_id": 7, "tema": "musica", "modo": "fechada"}, Canal())
    assert "<#5>" in txt and "2/∞" in txt and "🔒" in txt and "<@7>" in txt and discord  # noqa: B015


def test_status_da_call_limpo_e_botao_no_controle():
    assert C.limpar_status("  Jogando   Minecraft  ") == "Jogando Minecraft"
    assert "http" not in C.limpar_status("veja https://x.com/abc agora") and "@" not in C.limpar_status("oi @everyone")
    assert len(C.limpar_status("a" * 500)) == C.STATUS_MAX
    assert C.limpar_status(None) == "" and C.limpar_status("   ") == ""
    assert "status" in [e[0] for e in C.ControleCallView.ESPEC]
    assert all(e[4] <= 4 for e in C.ControleCallView.ESPEC)  # o Discord aceita 5 linhas (0 a 4)
