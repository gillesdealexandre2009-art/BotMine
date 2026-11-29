"""Canal do Instagram: normalização do @, link, legenda, limites, banco (vínculo único, post, curtida, denúncia) e botões."""
import asyncio

import config
import textos_instagram as T
from cogs import instagram as ig
from database import Banco

G, U, V = 1, 10, 11


def rodar(c):
    return asyncio.run(c())


# ------------------------------------------------------------------ funções puras
def test_normalizar_usuario():
    n = ig.normalizar_usuario
    assert n("@Fulano.Silva") == "fulano.silva"
    assert n("fulano_01") == "fulano_01"
    assert n("https://www.instagram.com/fulano.silva/") == "fulano.silva"
    assert n("instagram.com/fulano?igsh=abc") == "fulano"
    for ruim in ("", "   ", "a b", "x" * 31, ".fulano", "fulano.", "fu..lano", "fulano!", "https://instagram.com/", "@@"):
        assert n(ruim) is None, ruim


def test_validar_link_so_instagram_https():
    v = ig.validar_link
    assert v("") == "" and v("   ") == ""
    assert v("https://www.instagram.com/p/ABC123/") == "https://www.instagram.com/p/ABC123/"
    assert v("https://instagr.am/p/x") is not None
    for ruim in ("http://instagram.com/p/x", "https://evil.com/instagram.com", "https://instagram.com.evil.com/p/x", "https://instagram.com/p/a b", "javascript:alert(1)", "https://" + "a" * 250 + ".instagram.com"):
        assert v(ruim) is None, ruim


def test_legenda_sem_mencoes_nem_convites():
    r = ig.limpar_legenda("oi @everyone <@123> <@&9> @here https://discord.gg/abc e discord.com/invite/xyz\n\n\n\nfim")
    assert "@" not in r and "discord.gg" not in r and "invite" not in r and "\n\n\n" not in r and r.endswith("fim")
    assert len(ig.limpar_legenda("a" * 999)) == ig.LEGENDA_MAX
    assert ig.limpar_legenda(None) == ""  # type: ignore[arg-type]


def test_anexo_tipo_e_tamanho():
    assert ig.checar_anexo("image/png", 1000) is None and ig.checar_anexo("image/jpeg; charset=x", 1000) is None
    assert ig.checar_anexo("video/mp4", 1000) == "tipo" and ig.checar_anexo(None, 10) == "tipo" and ig.checar_anexo("application/pdf", 1) == "tipo"
    assert ig.checar_anexo("image/gif", ig.TAMANHO_MAX + 1) == "tamanho" and ig.checar_anexo("image/gif", ig.TAMANHO_MAX) is None
    assert ig.extensao("image/jpeg") == "jpg" and ig.extensao("image/webp") == "webp" and ig.extensao(None) == "png"


def test_limites_do_dia_e_intervalo():
    c = ig.checar_limites
    assert c(1000, 0, 0, 10, 5) is None  # primeiro post
    assert c(1000, 900, 1, 10, 5) == ("intervalo", 500)  # 100 s atrás, intervalo de 600 s
    assert c(2000, 900, 1, 10, 5) is None  # passou o intervalo
    assert c(5000, 900, 5, 10, 5) == ("dia", 0)  # bateu o limite do dia (vale antes do intervalo)
    assert c(1000, 999, 1, 0, 5) is None  # intervalo 0 = sem intervalo
    assert ig.texto_falta(125) == "2 min 05 s" and ig.texto_falta(9) == "9 s"


def test_retirar_por_denuncias():
    assert not ig.deve_retirar(2, 3) and ig.deve_retirar(3, 3) and ig.deve_retirar(1, 0)


# ------------------------------------------------------------------ configuração e botões
def test_configuracao_do_canal():
    assert "instagram" in config.COGS and "instagram" in config.CANAIS_CONFIG and config.CANAIS_POR_NOME["instagram"] == "instagram"
    for chave in ("instagram_ligado", "instagram_intervalo_min", "instagram_max_dia", "instagram_denuncias", "instagram_limpar_canal"):
        assert chave in config.AJUSTES
    assert len(config.CANAIS_CONFIG) <= 50 and all(len(b) <= 25 for b in config.blocos_de_canais())
    assert "NSFW" in T.REGRAS_TEXTO and "sanção" in T.REGRAS_TEXTO  # a regra do dono, bem à vista


def test_botoes_e_custom_ids():
    async def c():
        v = ig.view_post(42, 7)
        ids = [i.custom_id for i in v.children]  # type: ignore[attr-defined]
        assert ids == ["kiza:insta:curtir:42", "kiza:insta:denunciar:42", "kiza:insta:remover:42"]
        assert v.children[0].item.label == "7"  # type: ignore[attr-defined]
        for cid in ids:
            assert ig.BotaoInsta.__discord_ui_compiled_template__.fullmatch(cid)  # type: ignore[attr-defined]

    rodar(c)


# ------------------------------------------------------------------ banco
def test_vinculo_so_vale_depois_da_aprovacao_e_o_arroba_e_unico_entre_aprovados(tmp_path):
    async def c():
        b = Banco(str(tmp_path / "t.db"))
        await b.conectar()
        try:
            await b.insta_pedir(G, U, "famoso", "VULPUS-AAAAAA")
            assert await b.insta_usuario(G, U) is None  # pendente: não vale para postar nem aparece no perfil
            v = await b.insta_vinculo(G, U)
            assert v is not None and v["estado"] == "pendente" and v["codigo"] == "VULPUS-AAAAAA"
            await b.insta_pedir(G, V, "famoso", "VULPUS-BBBBBB")  # o pedido de outra pessoa NÃO trava o @ de ninguém
            assert await b.insta_decidir(G, 99, True, 7) == "sem_pedido"
            assert await b.insta_decidir(G, V, True, 7) == "ok"  # a equipe aprovou o V (o código estava na bio dele)
            assert await b.insta_usuario(G, V) == "famoso"
            assert await b.insta_decidir(G, U, True, 7) == "em_uso"  # o U ficou pendente e não pode roubar o @ já aprovado
            assert await b.insta_decidir(G, U, False, 7) == "ok" and await b.insta_vinculo(G, U) is None  # recusado: o pedido some
            assert await b.insta_decidir(G, V, True, 7) == "sem_pedido"  # já decidido
            await b.insta_pedir(G, V, "outro", "VULPUS-CCCCCC")  # trocar de @ volta a exigir aprovação
            assert await b.insta_usuario(G, V) is None and (await b.insta_vinculo(G, V))["estado"] == "pendente"  # type: ignore[index]
            assert await b.insta_decidir(G, V, True, 7) == "ok" and await b.insta_usuario(G, V) == "outro"
            await b.insta_pedir(2, U, "famoso", "VULPUS-DDDDDD")  # outro servidor é outro mundo
            assert await b.insta_decidir(2, U, True, 7) == "ok"
            assert await b.insta_desvincular(G, V) is True and await b.insta_desvincular(G, V) is False and await b.insta_usuario(G, V) is None
        finally:
            await b.fechar()

    rodar(c)


def test_codigo_da_bio():
    cods = {ig.gerar_codigo() for _ in range(200)}
    assert len(cods) == 200  # não repete
    assert all(c.startswith("VULPUS-") and len(c) == 13 and not set(c[7:]) & set("0O1IL") for c in cods)


def test_post_curtida_denuncia_e_estado(tmp_path):
    async def c():
        b = Banco(str(tmp_path / "t.db"))
        await b.conectar()
        try:
            pid = await b.insta_post_criar(G, U, "fulano", "oi", "")
            await b.insta_post_mensagem(pid, 5, 99)
            p = await b.insta_post(pid)
            assert p is not None and p["estado"] == "ativo" and p["mensagem_id"] == 99 and p["legenda"] == "oi"
            assert await b.insta_curtir(pid, V) == (True, 1)
            assert await b.insta_curtir(pid, 12) == (True, 2)
            assert await b.insta_curtir(pid, V) == (False, 1)  # tirar a curtida
            assert await b.insta_curtidas(pid) == 1
            assert await b.insta_denunciar(pid, V) == 1
            assert await b.insta_denunciar(pid, V) is None  # uma denúncia por pessoa
            assert await b.insta_denunciar(pid, 12) == 2
            n, ultimo = await b.insta_atividade(G, U, 0)
            assert n == 1 and ultimo > 0
            assert [x["id"] for x in await b.insta_posts_da_pessoa(G, U)] == [pid]
            assert await b.insta_post_estado(pid, "removido", 7, "teste") is True
            assert await b.insta_post_estado(pid, "removido", 7, "teste") is False  # já removido: nada a fazer (não duplica o log)
            assert await b.insta_posts_da_pessoa(G, U) == []
            assert (await b.insta_post(pid))["estado"] == "removido"  # type: ignore[index]
            assert await b.insta_post_estado(pid, "lixo") is False
        finally:
            await b.fechar()

    rodar(c)


# ------------------------------------------------------------------ verificação pela equipe (pendentes, pedido velho, @ em uso)
def test_banco_lista_pendentes_e_sabe_se_o_arroba_esta_em_uso(tmp_path):
    async def c():
        b = Banco(str(tmp_path / "t.db"))
        await b.conectar()
        try:
            await b.insta_pedir(G, U, "ana", "VULPUS-AAAAAA")
            await b.insta_pedir(G, V, "beto", "VULPUS-BBBBBB")
            pend = await b.insta_pendentes(G)
            assert {p["user_id"] for p in pend} == {U, V} and all(p["codigo"] and p["criado_em"] for p in pend)
            assert await b.insta_pendentes(2) == []  # outro servidor
            assert await b.insta_arroba_em_uso(G, "ana", V) is False  # pendente não trava o @
            assert await b.insta_decidir(G, U, True, 7) == "ok"
            assert await b.insta_arroba_em_uso(G, "ana", V) is True and await b.insta_arroba_em_uso(G, "ana", U) is False
            assert {p["user_id"] for p in await b.insta_pendentes(G)} == {V}  # decidido sai da lista
            assert "criado_em" in (await b.insta_vinculo(G, V))  # type: ignore[operator]
        finally:
            await b.fechar()

    rodar(c)


class _Resp:
    def __init__(self):
        self.editado = None
        self.feito = False

    def is_done(self):
        return self.feito

    async def edit_message(self, **kw):
        self.editado, self.feito = kw, True

    async def send_message(self, **kw):
        self.enviado, self.feito = kw, True


class _Seguimento:
    def __init__(self):
        self.msgs = []

    async def send(self, **kw):
        self.msgs.append(kw)


def test_decidir_pedido_velho_ou_decidido_tira_os_botoes_e_nao_aprova(tmp_path):
    from types import SimpleNamespace
    from unittest.mock import patch

    import discord
    from cogs.instagram import Instagram

    async def c():
        b = Banco(str(tmp_path / "t.db"))
        await b.conectar()
        try:
            await b.insta_pedir(G, U, "ana", "VULPUS-NOVO11")  # o pedido atual tem o código NOVO
            cog = Instagram.__new__(Instagram)
            cog.bot = SimpleNamespace(banco=b)

            class Staff(discord.Member):
                def __init__(self):
                    pass

                id = 7
                display_name = "Staff"

            staff = Staff()
            guild = SimpleNamespace(id=G, get_member=lambda i: None)

            def inter(descricao):
                msg = SimpleNamespace(embeds=[discord.Embed(description=descricao)])
                return SimpleNamespace(guild=guild, user=staff, message=msg, response=_Resp(), followup=_Seguimento())

            async def nivel(bot, m):
                return 2

            with patch("cogs.instagram.nivel_do_membro", nivel):
                velho = inter("... Código que deve estar na bio: `VULPUS-VELHO0` ...")
                await cog.decidir(velho, "aprovar", U)
                assert velho.response.editado == {"view": None}  # botões somem
                assert await b.insta_usuario(G, U) is None  # NÃO aprovou com base no pedido antigo
                assert (await b.insta_vinculo(G, U))["estado"] == "pendente"  # type: ignore[index]

                atual = inter("... Código que deve estar na bio: `VULPUS-NOVO11` ...")
                await cog.decidir(atual, "aprovar", U)
                assert await b.insta_usuario(G, U) == "ana"  # pedido atual aprova

                de_novo = inter("... `VULPUS-NOVO11` ...")
                await cog.decidir(de_novo, "aprovar", U)  # já decidido: só tira os botões
                assert de_novo.response.editado == {"view": None}
        finally:
            await b.fechar()

    rodar(c)


def test_api_midias_sem_user_id_usa_me():
    from utils import instagram_api as API

    async def c():
        vistas = []

        class Rede:
            async def get(self, url, params):
                vistas.append(url)
                return 200, {"data": []}

        await API.midias(Rede(), "tok", "", 5)
        await API.midias(Rede(), "tok", "123", 5)
        assert vistas[0].endswith("/me/media") and vistas[1].endswith("/123/media")

    rodar(c)
