"""Chave de IA própria do servidor: cofre cifrado, teste ao salvar, limites, desligar sozinha quando a chave falha, e a chave nunca volta nem vai para log. Sem rede e sem chave real."""
import asyncio
import logging
import os
import tempfile
from types import SimpleNamespace

import pytest
from cryptography.fernet import Fernet

from database import Banco
from parcerias_fakes import ADMIN_PARC, PARC1, FakeMembro
from test_portal_api import rodar, sessao
from utils import cofre
from utils.ia_servidor import IaServidor, classificar_erro

CHAVE_FALSA = "sk-ant-EXEMPLO-FALSA-1234567890abcdefghij"  # inventada: nunca usar chave real em teste


@pytest.fixture(autouse=True)
def mestra(monkeypatch):
    monkeypatch.setenv("KIZA_COFRE_CHAVE", Fernet.generate_key().decode())


class ErroApi(Exception):
    def __init__(self, status, texto=""):
        super().__init__(texto)
        self.status_code = status


class ClienteFalso:
    """Imita `AsyncAnthropic`: guarda a chamada e devolve texto e uso, ou levanta o erro combinado."""

    def __init__(self, erro=None, texto="Oi! Tudo bem?"):
        self.erro, self.texto, self.chamadas = erro, texto, []
        self.messages = SimpleNamespace(create=self._create)

    async def _create(self, **kw):
        self.chamadas.append(kw)
        if self.erro:
            raise self.erro
        return SimpleNamespace(content=[SimpleNamespace(type="text", text=self.texto)], usage=SimpleNamespace(input_tokens=1000, output_tokens=100))


def test_cofre_cifra_decifra_e_recusa_sem_mestra(monkeypatch):
    c = cofre.cifrar(CHAVE_FALSA)
    assert CHAVE_FALSA not in c and cofre.decifrar(c) == CHAVE_FALSA and cofre.ultimos4(CHAVE_FALSA) == CHAVE_FALSA[-4:]
    assert cofre.decifrar("lixo") is None
    monkeypatch.setenv("KIZA_COFRE_CHAVE", "")
    assert not cofre.disponivel()
    with pytest.raises(cofre.CofreIndisponivel):
        cofre.cifrar("x")  # sem a chave-mestra o cofre não guarda nada
    monkeypatch.setenv("KIZA_COFRE_CHAVE", "isso-nao-e-uma-chave-fernet")
    assert not cofre.disponivel()


def test_formato_da_chave():
    assert cofre.formato_valido("anthropic", CHAVE_FALSA) and not cofre.formato_valido("anthropic", "abc") and not cofre.formato_valido("openai", CHAVE_FALSA)


def test_classificar_erro_nunca_devolve_o_texto():
    assert classificar_erro(ErroApi(401)) == "invalida" and classificar_erro(ErroApi(403)) == "revogada"
    assert classificar_erro(ErroApi(402, "credit balance too low")) == "sem_saldo" and classificar_erro(ErroApi(500)) == "" and classificar_erro(ValueError("x")) == ""


def com_banco(corpo):
    async def c():
        with tempfile.TemporaryDirectory() as d:
            b = Banco(os.path.join(d, "t.db"))
            await b.conectar()
            try:
                await corpo(b)
            finally:
                await b.fechar()

    asyncio.run(c())


def test_salva_cifrada_testa_e_responde_com_limites(caplog):
    async def corpo(banco):
        cli = ClienteFalso()
        ia = IaServidor(SimpleNamespace(banco=banco), lambda chave: cli)
        ok, estado, msg = await ia.testar_e_salvar(1, "anthropic", CHAVE_FALSA, 7)
        assert ok and estado == "ok" and CHAVE_FALSA not in msg
        reg = await banco.kiza_chave_obter(1)
        assert CHAVE_FALSA not in reg["chave_cifrada"] and reg["ultimos4"] == CHAVE_FALSA[-4:] and reg["estado"] == "ok"
        assert await ia.responder(1, 10, "sys", "oi") is None  # módulo desligado: nada de IA
        await banco.kiza_modulo_salvar(1, "ia_propria", True, {"limite_mes_centavos": 1, "max_pessoa_dia": 2}, 7)
        with caplog.at_level(logging.DEBUG):
            assert await ia.responder(1, 10, "sys", "oi", agora=1_760_000_000) == "Oi! Tudo bem?"
        assert CHAVE_FALSA not in caplog.text
        assert await ia.responder(1, 10, "sys", "oi", agora=1_760_000_000) is not None
        assert await ia.responder(1, 10, "sys", "oi", agora=1_760_000_000) is None  # máximo por pessoa por dia (2)
        uso = await banco.kiza_ia_uso_mes(1, "2025-10")
        assert uso["respostas"] == 2 and uso["centavos"] > 0
        assert await ia.responder(1, 11, "sys", "oi", agora=1_760_000_000) is not None  # outra pessoa ainda pode (o limite é por pessoa)
        await banco.kiza_modulo_salvar(1, "ia_propria", True, {"limite_mes_centavos": 0, "max_pessoa_dia": 50}, 7)
        assert await ia.responder(1, 12, "sys", "oi", agora=1_760_000_000) is None  # limite do mês estourado: volta ao modo básico
        # isolamento: outro servidor sem chave nunca usa a deste
        assert await ia.responder(2, 10, "sys", "oi") is None

    com_banco(corpo)


def test_chave_recusada_desliga_o_modo_ia_sozinha_e_nao_tenta_de_novo():
    async def corpo(banco):
        ok_cli = ClienteFalso()
        ia = IaServidor(SimpleNamespace(banco=banco), lambda chave: ok_cli)
        await ia.testar_e_salvar(1, "anthropic", CHAVE_FALSA, 7)
        await banco.kiza_modulo_salvar(1, "ia_propria", True, {"limite_mes_centavos": 1000, "max_pessoa_dia": 50}, 7)
        ruim = ClienteFalso(erro=ErroApi(401, f"invalid x-api-key {CHAVE_FALSA}"))
        ia._fabrica = lambda chave: ruim
        assert await ia.responder(1, 10, "sys", "oi") is None
        assert (await banco.kiza_chave_obter(1))["estado"] == "invalida" and not await banco.kiza_modulo_ligado(1, "ia_propria")
        assert await ia.responder(1, 10, "sys", "oi") is None and len(ruim.chamadas) == 1  # não tenta de novo em laço
        # erro passageiro (500) não desliga
        await ia.testar_e_salvar(1, "anthropic", CHAVE_FALSA, 7)
        await banco.kiza_modulo_salvar(1, "ia_propria", True, {"limite_mes_centavos": 1000, "max_pessoa_dia": 50}, 7)
        ia._fabrica = lambda chave: ClienteFalso(erro=ErroApi(500))
        assert await ia.responder(1, 10, "sys", "oi") is None and await banco.kiza_modulo_ligado(1, "ia_propria")

    com_banco(corpo)


def test_teste_ao_salvar_recusa_chave_ruim_e_nao_guarda():
    async def corpo(banco):
        ia = IaServidor(SimpleNamespace(banco=banco), lambda chave: ClienteFalso(erro=ErroApi(401)))
        ok, estado, _ = await ia.testar_e_salvar(1, "anthropic", CHAVE_FALSA, 7)
        assert not ok and estado == "invalida" and await banco.kiza_chave_obter(1) is None
        ok, estado, msg = await ia.testar_e_salvar(1, "anthropic", "nao-e-chave", 7)
        assert not ok and "Anthropic" in msg and await banco.kiza_chave_obter(1) is None

    com_banco(corpo)


def test_api_nunca_devolve_a_chave_e_so_liga_com_chave_testada(monkeypatch):
    async def corpo(cen, c):
        cen.p1.membros = {ADMIN_PARC: FakeMembro(ADMIN_PARC, cen.p1, manage_guild=True)}
        h = await sessao(cen)
        cen.painel.kiza._ia = IaServidor(cen.bot, lambda chave: ClienteFalso())
        r = await c.put("/painel/api/kiza/modulos", json={"guild_id": str(PARC1), "chave": "ia_propria", "ligada": True}, headers=h)
        assert r.status == 409 and (await r.json())["erro"] == "sem_chave"
        r = await c.put("/painel/api/kiza/ia/chave", json={"guild_id": str(PARC1), "chave": "abc"}, headers=h)
        assert r.status == 400
        r = await c.put("/painel/api/kiza/ia/chave", json={"guild_id": str(PARC1), "chave": CHAVE_FALSA}, headers=h)
        texto = await r.text()
        assert r.status == 200 and CHAVE_FALSA not in texto
        r = await c.get(f"/painel/api/kiza/ia?guild_id={PARC1}", headers=h)
        texto = await r.text()
        d = await r.json()
        assert CHAVE_FALSA not in texto and d["tem_chave"] and d["estado"] == "ok" and d["ultimos4"] == CHAVE_FALSA[-4:] and "chave_cifrada" not in d
        r = await c.put("/painel/api/kiza/modulos", json={"guild_id": str(PARC1), "chave": "ia_propria", "ligada": True}, headers=h)
        assert r.status == 200
        aud = await (await c.get(f"/painel/api/kiza/auditoria?guild_id={PARC1}", headers=h)).text()
        assert CHAVE_FALSA not in aud  # a auditoria nunca guarda segredo
        r = await c.delete(f"/painel/api/kiza/ia/chave?guild_id={PARC1}", headers=h)
        assert r.status == 200 and not await cen.banco.kiza_modulo_ligado(PARC1, "ia_propria") and await cen.banco.kiza_chave_obter(PARC1) is None
        # sem permissão ao vivo: 403
        cen.p1.membros[ADMIN_PARC] = FakeMembro(ADMIN_PARC, cen.p1, manage_guild=False)
        assert (await c.put("/painel/api/kiza/ia/chave", json={"guild_id": str(PARC1), "chave": CHAVE_FALSA}, headers=h)).status == 403

    rodar(corpo)
