"""Emojis e figurinhas da Kiza no chat: marcadores viram emoji/figurinha reais só se existirem no servidor, nunca vazam como texto, e há limites para
não exagerar. Também confere o jeito de escrever (persona) aprendido da conversa de exemplo. Não prova o gosto do modelo, só a fiação."""
import asyncio
import re
import types

import discord

from cogs.cerebro import Cerebro, PERSONA
from utils import enfeites as E


def emoji(nome, id_, animado=False):
    return types.SimpleNamespace(name=nome, id=id_, animated=animado, available=True)


def figurinha(nome, id_):
    return types.SimpleNamespace(name=nome, id=id_, available=True)


GUILD = types.SimpleNamespace(
    id=1,
    emojis=[emoji("vulpus_ksks", 11), emoji("vulpus_zzz_a", 12, True), emoji("vulpus_uau", 13), emoji("BobTriste", 14)],
    stickers=[figurinha("Tadinho..", 21), figurinha("Palhaço detectado", 22), figurinha("Tmj", 23)],
)


def test_catalogo_e_bloco_do_prompt_so_com_o_que_existe():
    emojis, figs = E.catalogo(GUILD)
    assert emojis["vulpus_ksks"] == "<:vulpus_ksks:11>" and emojis["vulpus_zzz_a"] == "<a:vulpus_zzz_a:12>" and "tadinho.." in figs
    bloco = E.bloco_prompt(GUILD)
    assert ":vulpus_ksks:" in bloco and ":BobTriste:" in bloco and "Palhaço detectado" in bloco
    assert ":vulpus_hmf:" not in bloco and "hu_tao" not in bloco and "Bleh" not in bloco  # o que o servidor não tem não é oferecido
    assert "RARAMENTE" in bloco and "nunca mais de 1" in bloco.lower()
    assert E.bloco_prompt(types.SimpleNamespace(emojis=[], stickers=[])) == ""  # parceiro/sem enfeites: nada no prompt


def test_extrair_converte_o_primeiro_de_cada_tipo_e_nunca_vaza_marcador():
    baloes, em, fig = E.extrair(["Kkkk eita :vulpus_ksks:", "Paia :vulpus_uau:", "[figurinha: palhaço detectado]"], GUILD)
    assert baloes == ["Kkkk eita", "Paia"]
    assert em == "<:vulpus_ksks:11>" and fig.id == 22  # só o 1º emoji vale; nome da figurinha sem acento/maiúscula também acha
    # nome que não existe: figurinha some (nunca aparece como texto), ":xyz:" desconhecido fica como veio
    baloes, em, fig = E.extrair(["oi :nao_existe: tudo [figurinha: Inventada]"], GUILD)
    assert baloes == ["oi :nao_existe: tudo"] and em is None and fig is None
    # carinha de teclado nunca é confundida com emoji
    assert E.extrair(["tá bom :p blz :v"], GUILD)[0] == ["tá bom :p blz :v"]
    # balão que só tinha o marcador some
    assert E.extrair(["[figurinha: Tmj]"], GUILD)[0] == []


def test_limites_por_canal():
    lim = E.Limites()
    assert lim.emoji_livre(5, 1000.0) and not lim.emoji_livre(5, 1000.0 + E.INTERVALO_EMOJI_S - 1) and lim.emoji_livre(5, 1000.0 + E.INTERVALO_EMOJI_S + 1)
    assert lim.emoji_livre(6, 1000.0)  # outro canal não é afetado
    assert lim.figurinha_livre(5, 0.0) and not lim.figurinha_livre(5, 599.0) and lim.figurinha_livre(5, 601.0)


class Canal:
    def __init__(self):
        self.id = 777
        self.enviados = []

    def typing(self):
        class T:
            async def __aenter__(s):
                return None

            async def __aexit__(s, *a):
                return False

        return T()

    async def send(self, texto=None, **kw):
        self.enviados.append((texto, kw))


class Banco:
    def __init__(self, ligado=1):
        self.ligado = ligado

    async def ajuste(self, gid, chave):
        return self.ligado if chave == "enfeites_kiza" else 1


def cerebro(ligado=1):
    return Cerebro(types.SimpleNamespace(banco=Banco(ligado), guilds=[GUILD], get_cog=lambda n: None))


def msg(canal):
    return types.SimpleNamespace(guild=GUILD, channel=canal)


def test_enfeitar_respeita_ajuste_intervalo_e_limpa_marcadores():
    async def c():
        k = cerebro()
        canal = Canal()
        limpos, em, fig = await k._enfeitar(msg(canal), ["Kkk :vulpus_ksks:", "[figurinha: Tmj]"])
        assert limpos == ["Kkk"] and em == "<:vulpus_ksks:11>" and fig.id == 23
        # logo em seguida, no mesmo canal: dentro do intervalo, então os marcadores saem e nada é enviado
        limpos, em, fig = await k._enfeitar(msg(canal), ["De novo :vulpus_ksks:", "[figurinha: Tmj]"])
        assert limpos == ["De novo"] and em is None and fig is None
        # ajuste desligado: continua limpando os marcadores
        desligado = cerebro(0)
        limpos, em, fig = await desligado._enfeitar(msg(Canal()), ["Oi :vulpus_ksks:"])
        assert limpos == ["Oi"] and em is None and fig is None
        # privado/Minecraft (sem servidor): não mexe
        assert await k._enfeitar(types.SimpleNamespace(guild=None, channel=canal), ["oi"]) == (["oi"], None, None)

    asyncio.run(c())


def test_falar_manda_a_figurinha_depois_dos_baloes(monkeypatch):
    async def c():
        k = cerebro()
        canal = Canal()
        respostas = []

        async def reply(texto=None, **kw):
            respostas.append((texto, kw))

        m = types.SimpleNamespace(channel=canal, guild=GUILD, reply=reply)

        async def sem_espera(_s):
            return None

        monkeypatch.setattr("cogs.cerebro.asyncio.sleep", sem_espera)
        fig = figurinha("Tmj", 23)
        await k._falar(m, ["Blz k"], fig)
        assert respostas[0][0] == "Blz k" and canal.enviados == [(None, {"stickers": [fig]})]
        # só figurinha (sem texto): vai como resposta à mensagem
        respostas.clear()
        canal.enviados.clear()
        await k._falar(m, [], fig)
        assert respostas == [(None, {"stickers": [fig], "mention_author": False, "allowed_mentions": respostas[0][1]["allowed_mentions"]})] and canal.enviados == []
        # figurinha recusada pelo Discord não derruba a resposta
        async def falha(*a, **kw):
            raise discord.HTTPException(types.SimpleNamespace(status=403, reason="x"), "sem permissão")

        canal.send = falha
        await k._falar(m, ["ok"], fig)

    asyncio.run(c())


def test_catalogo_entra_no_prompt_da_conversa_do_servidor():
    async def c():
        k = cerebro()
        vistos = []

        async def chamar(sistema, conversa, **kw):
            vistos.append(kw.get("extra", ""))
            return "kkk :vulpus_ksks:"

        k._chamar_api = chamar  # type: ignore[assignment]
        m = types.SimpleNamespace(guild=GUILD, clean_content="oi kiza como funciona o daily?", channel=Canal())
        await k._com_cache(m, "contexto")
        assert ":vulpus_ksks:" in vistos[0] and "ENFEITES DO SERVIDOR" in vistos[0]
        k2 = cerebro(0)
        k2._chamar_api = chamar  # type: ignore[assignment]
        await k2._com_cache(m, "contexto")
        assert "ENFEITES DO SERVIDOR" not in vistos[1]  # ajuste desligado: nem entra no prompt

    asyncio.run(c())


# ------------------------------------------------------------------ jeito de escrever (aprendido da conversa de exemplo)
def test_persona_tem_o_jeito_de_amigo_de_chat_e_as_carinhas():
    for trecho in ("JEITO DE AMIGO DE CHAT", "ksks", "vdd", "sla", "rlx", "Várias mensagens curtinhas", "REAÇÃO curta", "Espelhe a energia", "Exemplos do ritmo"):
        assert trecho in PERSONA, trecho
    assert "EVITE emoji" in PERSONA
    assert "robô" in PERSONA.lower()
    # o bloco de estilo é só ritmo: sem nomes, apelidos nem ids de ninguém (confere só o bloco novo; a base do servidor tem outros nomes)
    bloco = PERSONA[PERSONA.index("JEITO DE AMIGO DE CHAT"):PERSONA.index("LIMITES (sempre")]
    assert not re.search(r"\d{15,}|@\w", bloco), "sem ids nem menções"
    assert "Roblox" not in bloco


def test_codigo_cru_de_emoji_nunca_vaza_e_pedido_libera():
    from types import SimpleNamespace as N

    from utils import enfeites

    guild = N(emojis=[N(name="freddy_chocado", id=111111111111111111, animated=False, available=True)], stickers=[])
    b, e, f = enfeites.extrair(["oxe <1579518710601748520>"], guild)
    assert b == ["oxe"] and e is None  # ID inventado some
    b, e, f = enfeites.extrair(["oxe <111111111111111111>"], guild)
    assert e == "<:freddy_chocado:111111111111111111>"
    b, e, f = enfeites.extrair(["oxe <:freddy_chocado:999999999999999999>"], guild)
    assert b == ["oxe"] and e is None
    assert enfeites.pediu_enfeite("Usa uma figurinha/emoji para mim") and enfeites.pediu_enfeite("Usa o do freddy assustado")
    assert not enfeites.pediu_enfeite("oi kiza")
