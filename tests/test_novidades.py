"""/infolastupdate: o guia da última atualização (seções, menu, só a equipe) e o roteamento do conhecimento de parcerias."""
import asyncio

import discord

import textos_novidades as T
from cogs import novidades
from utils import conhecimento as k


def test_secoes_cabem_no_discord_e_tem_o_essencial():
    chaves = [s[0] for s in T.SECOES]
    assert len(chaves) == len(set(chaves)) and len(chaves) <= 25
    for chave, rotulo, desc, titulo, texto in T.SECOES:
        e = novidades.embed_da_secao(chave)
        assert len(e.description) <= 4000 and len(e.title) <= 256 and len(rotulo) <= 100 and len(desc) <= 100
    tudo = " ".join(s[4] for s in T.SECOES)
    for pedaco in ("/parceiros/portal/", "/pagina/editar/", "/infolastupdate", "/parceria forcar", "parcerias_equipe", "Publicar painéis", "renov"):
        assert pedaco in tudo, pedaco


def test_menu_troca_de_secao_e_so_o_autor_mexe():
    async def corpo():
        view = novidades.ViewNovidades("resumo", 42)
        menu = view.children[0]
        assert len(menu.options) == len(T.SECOES) and [o.value for o in menu.options if o.default] == ["resumo"]
        respostas = []

        class Resp:
            async def send_message(self, *a, **kw):
                respostas.append(("msg", kw))

            async def edit_message(self, **kw):
                respostas.append(("edit", kw))

        class It:
            def __init__(self, uid):
                self.user, self.response = type("U", (), {"id": uid})(), Resp()

        assert await view.interaction_check(It(7)) is False and respostas[-1][0] == "msg" and respostas[-1][1]["ephemeral"] is True
        assert await view.interaction_check(It(42)) is True

    asyncio.run(corpo())


def test_comando_registrado_com_choices_e_conhecimento_de_parcerias_roteado():
    cmd = novidades.Novidades.infolastupdate
    assert cmd.name == "infolastupdate" and len(cmd.parameters[0].choices) == len(T.SECOES)
    assert "parcerias" in k.modulos_para("como faço uma parceria com a vulpus?")
    assert "parcerias" in k.modulos_para("o que é mega parceria")
    assert "parcerias" not in k.modulos_para("qual o limite de casas?")
    assert "Portal do parceiro" in k.ler("parcerias") and "20 Mega" in k.ler("parcerias")
