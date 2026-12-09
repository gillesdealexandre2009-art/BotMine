from cogs.cerebro import fato_aceitavel, limpar_resposta


def test_separa_baloes_e_fatos():
    baloes, fatos = limpar_resposta("kkkk que fofo\naww qual o nome dele?\n#lembrar: tem um gato chamado Pipoca")
    assert baloes == ["kkkk que fofo", "aww qual o nome dele?"]
    assert fatos == ["tem um gato chamado Pipoca"]


def test_limita_baloes_e_tira_prefixo():
    baloes, _ = limpar_resposta("Kiza: a\nb\nc\nd\ne")
    assert baloes == ["a", "b", "c", "d"]


def test_filtra_fato_sensivel():
    assert fato_aceitavel("gosta de morango")
    assert not fato_aceitavel("telefone 11987654321")
    assert not fato_aceitavel("acesse https://x.com")


def _msg(texto, autor="Fulano"):
    from types import SimpleNamespace

    return SimpleNamespace(clean_content=texto, author=SimpleNamespace(display_name=autor))


def test_pensamento_que_vaza_e_removido():
    from cogs.cerebro import RE_PENSAMENTO, RE_TAG_SOLTA

    bruto = "<thinking>Preciso me descrever sem cringe.</thinking>kiza misuchi, mascote da toca\nsei tudo de minecraft"
    assert RE_TAG_SOLTA.sub("", RE_PENSAMENTO.sub("", bruto)).strip() == "kiza misuchi, mascote da toca\nsei tudo de minecraft"
    assert RE_TAG_SOLTA.sub("", RE_PENSAMENTO.sub("", "oi </thinking>tudo bem")).strip() == "oi tudo bem"


def test_persona_evita_emoji_e_ensina_carinhas_de_teclado():
    from cogs.cerebro import PERSONA

    assert "EVITE emoji" in PERSONA
    for carinha in (":3", ">:3", "^^", ":p", ":v", ";)", ":/", "._.", "-_-", "T_T", ":D", "xD", "\o/", "¯\_(ツ)_/¯", "(╯°□°)╯︵ ┻━┻"):
        assert carinha in PERSONA, carinha
    assert "no máximo 1 por resposta, muitas vezes nenhum (🦊" not in PERSONA  # a regra antiga de emoji saiu
    assert "UwU" in PERSONA and "ZERO CRINGE" in PERSONA  # uwu/owo continuam proibidos (o filtro sem_cringe também tira)


def test_resposta_lenta_vai_para_o_log_e_conta(monkeypatch, caplog):
    import asyncio
    import logging
    import types

    from cogs import cerebro as c

    async def rodar():
        k = c.Cerebro(types.SimpleNamespace(banco=None, guilds=[], get_cog=lambda n: None))
        relogio = iter([0.0, 0.0, 30.0, 30.0, 30.0, 30.0])  # início, ..., Anthropic levou 30 s
        monkeypatch.setattr(c.time, "monotonic", lambda: next(relogio, 30.0))

        async def anthropic(*a, **kw):
            return None  # Anthropic não respondeu

        async def provedores(*a, **kw):
            return "oi :3"

        k._chamar_anthropic = anthropic  # type: ignore[assignment]
        k._chamar_provedores = provedores  # type: ignore[assignment]
        with caplog.at_level(logging.WARNING, logger="kiza.cerebro"):
            assert await k._chamar_api("sistema qualquer", "oi", guild_id=1) == "oi :3"
        assert k.metricas["lento"] == 1 and len(k.latencias) == 1
        assert any("Cérebro lento" in r.message for r in caplog.records)

    asyncio.run(rodar())


def test_barra_entre_baloes_vira_quebra_de_linha():
    baloes, _ = limpar_resposta("Oi, pai / funcionando certinho :3")
    assert baloes == ["Oi, pai", "funcionando certinho :3"]
    baloes, _ = limpar_resposta("e/ou isso, 24/7")  # barra colada em palavra/número não separa
    assert len(baloes) == 1
