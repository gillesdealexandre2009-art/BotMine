"""#negociações: valores em Caudas, validação de anúncio, limites, banco, botão persistente e o fluxo do cog (fakes do Discord, banco de verdade)."""
import asyncio
import os
import tempfile
import time
from datetime import datetime, timezone
from types import SimpleNamespace

import discord

import config
from cogs import negociacoes as cn
from database import Banco
from utils import negociacoes as r

G = 1
EPOCA_DISCORD_MS = 1420070400000


# ---------------------------------------------------------------- regras puras
def test_parse_valor_em_caudas():
    casos = {"500": 500, "1.5k": 1500, "1,5k": 1500, "2 mil": 2000, "1,5 mil": 1500, "1.000": 1000, "1.250.000": 1250000, "3mi": 3000000, "10k": 10000, "500 caudas": 500, "1 milhão": 1000000}
    for texto, esperado in casos.items():
        assert r.parse_valor(texto) == esperado, texto
    for ruim in ("", "abc", "0", "-5", "1.5.5k", "9999999999999"):
        assert r.parse_valor(ruim) is None, ruim


def test_extrair_valores_so_conta_numero_com_cara_de_preco():
    assert r.extrair_valores("Vendo espada por 500 caudas") == [500]
    assert r.extrair_valores("preço: 1,5k") == [1500]
    assert r.extrair_valores("valor 2 mil, aceito 300 caudas") == [2000, 300]
    assert r.extrair_valores("Vendo 3 diamantes e um pet nível 20") == []  # quantidade e nível não são preço
    assert r.extrair_valores("Vendo por 800") == [800]
    assert r.extrair_valores("") == []


def test_analise_do_anuncio_so_da_dicas():
    ok = r.analisar_anuncio("venda", "Vendo espada de diamante", "Espada afiada V, inteira. Preço: 500 caudas.")
    assert ok.dicas == () and ok.valores == (500,) and ok.tipo == "venda"
    sem_preco = r.analisar_anuncio("venda", "Vendo espada de diamante", "Espada afiada V, inteira, sem desgaste nenhum.")
    assert any("preço" in d.lower() for d in sem_preco.dicas)
    a_combinar = r.analisar_anuncio("compra", "Quero comprar elitra", "Procuro uma elitra nova, a combinar o valor.")
    assert a_combinar.dicas == ()
    troca = r.analisar_anuncio("troca", "Troco picareta", "Tenho uma picareta de netherite, quero diamantes em troca.")
    assert troca.dicas == ()
    assert any("troca" in d.lower() for d in r.analisar_anuncio("troca", "Coisas boas aqui", "Tenho muita coisa boa aqui pra todo mundo").dicas)
    curto = r.analisar_anuncio(None, "oi", "x")
    assert len(curto.dicas) >= 3 and any("etiqueta" in d.lower() for d in curto.dicas)
    assert r.tipo_da_tag("Venda") == "venda" and r.tipo_da_tag(" TROCA ") == "troca" and r.tipo_da_tag("Fechado") is None


def test_limites_e_anuncios_parados():
    assert r.checar_limite(0, None, 1000) is None
    assert r.checar_limite(2, 0, 10_000) is None
    assert "limite" in r.checar_limite(3, None, 1000)
    msg = r.checar_limite(1, 1000, 1000 + 120)
    assert msg and "3 min" in msg
    assert "30 s" in r.checar_limite(1, 1000, 1000 + r.COOLDOWN_S - 30)
    assert r.checar_limite(1, 1000, 1000 + r.COOLDOWN_S) is None  # no limite exato já pode
    assert r.esta_parado(0, r.DIAS_PARADO * r.DIA) and not r.esta_parado(1, r.DIAS_PARADO * r.DIA)
    assert r.id_do_botao(42) == "negociacao:fechar:42"
    assert len(r.REGRAS_TEXTO) < 4000 and "Fechar negócio" in r.REGRAS_TEXTO


# ---------------------------------------------------------------- configuração e comandos
def test_registrado_na_configuracao_e_descricoes_cabem_no_discord():
    assert "negociacoes" in config.COGS_PADRAO and "negociacoes" in config.CANAIS_CONFIG
    grupo = cn.Negociacoes.negociacoes
    assert len(grupo.description) <= 100
    assert [c.name for c in grupo.commands] == ["criar-canal"]
    assert all(len(c.description) <= 100 for c in grupo.commands)


def test_botao_persistente_tem_custom_id_estavel_e_reconstroi():
    async def corpo():
        view = cn.view_fechar(5)
        assert view.timeout is None
        cid = view.children[0].item.custom_id
        assert cid == "negociacao:fechar:5" and len(cid) <= 100
        m = cn.BotaoFechar.__discord_ui_compiled_template__.fullmatch(cid)
        assert m is not None and (await cn.BotaoFechar.from_custom_id(None, view.children[0].item, m)).thread_id == 5
        assert cn.BotaoFechar.__discord_ui_compiled_template__.fullmatch("negociacao:fechar:x") is None

    asyncio.run(corpo())


# ---------------------------------------------------------------- banco
def com_banco(corpo):
    async def run():
        with tempfile.TemporaryDirectory() as d:
            b = Banco(os.path.join(d, "t.db"))
            await b.conectar()
            try:
                await corpo(b)
            finally:
                await b.fechar()

    asyncio.run(run())


def test_banco_registro_contagem_e_encerramento_atomico():
    async def corpo(b):
        assert await b.neg_registrar(10, G, 1, "venda", "Vendo espada") is True
        assert await b.neg_registrar(10, G, 1, "venda", "de novo") is False  # a thread é a chave
        await b.neg_registrar(11, G, 1, "compra", "Compro elitra")
        await b.neg_registrar(12, G, 1, "troca", "Troco", estado="recusado")
        await b.neg_registrar(13, G, 2, "venda", "Outro autor")
        assert await b.neg_contar_abertos(G, 1) == 2 and await b.neg_contar_abertos(G, 1, excluir_thread=10) == 1
        assert await b.neg_ultimo_anuncio(G, 1) is not None and await b.neg_ultimo_anuncio(G, 99) is None
        assert await b.neg_ultimo_anuncio(G, 1, excluir_thread=10) is not None  # o 11 ainda conta; o recusado (12) não
        assert await b.neg_encerrar(10, "fechado", 1) is True
        assert await b.neg_encerrar(10, "arquivado") is False  # só um vence
        assert await b.neg_encerrar(11, "talvez") is False
        assert (await b.neg_obter(10))["estado"] == "fechado" and (await b.neg_obter(10))["fechado_por"] == 1
        assert sorted(x["thread_id"] for x in await b.neg_abertos(G)) == [11, 13]

    com_banco(corpo)


# ---------------------------------------------------------------- fluxo do cog (fakes)
class FakeThread(discord.Thread):
    __slots__ = ()
    parent = None  # type: ignore[assignment]

    async def send(self, *a, **k):  # type: ignore[override]
        if a:
            k.setdefault("content", a[0])
        self.enviados.append(k)  # type: ignore[attr-defined]

    async def edit(self, **k):  # type: ignore[override]
        if getattr(self, "falhar", False):
            raise discord.Forbidden(SimpleNamespace(status=403, reason="Forbidden"), "sem permissão")
        self.edicoes.append(k)  # type: ignore[attr-defined]


def fazer_thread(guild, tid, owner, nome="Vendo espada de diamante", texto="Espada afiada V por 500 caudas", tags=("Venda",), parent_id=100):
    class T(FakeThread):
        __slots__ = ("enviados", "edicoes", "falhar")
        created_at = datetime.now(timezone.utc)  # type: ignore[assignment]
        applied_tags = [SimpleNamespace(name=n) for n in tags]  # type: ignore[assignment]
        starter_message = SimpleNamespace(content=texto)  # type: ignore[assignment]

    t = object.__new__(T)
    t.id, t.guild, t.owner_id, t.parent_id, t.name, t.last_message_id = tid, guild, owner, parent_id, nome, None
    t.enviados, t.edicoes, t.falhar = [], [], False
    t.archived = False
    return t


def com_cog(corpo):
    async def run():
        with tempfile.TemporaryDirectory() as d:
            b = Banco(os.path.join(d, "t.db"))
            await b.conectar()
            try:
                threads: dict = {}
                guild = SimpleNamespace(id=G, get_member=lambda i: None, get_thread=lambda i: threads.get(i), me=None)
                bot = SimpleNamespace(banco=b, user=SimpleNamespace(id=999), guilds=[guild])
                cog = cn.Negociacoes(bot)
                await b.set_config(G, "canal_negociacoes", "100")
                await corpo(cog, b, guild, threads)
            finally:
                await b.fechar()

    asyncio.run(run())


class Resp:
    def __init__(self):
        self.msgs, self._feito = [], False

    def is_done(self):
        return self._feito

    async def send_message(self, *a, **k):
        self._feito = True
        self.msgs.append(k.get("content") or "")

    async def defer(self, **k):
        self._feito = True


def clique(uid, guild):
    f = SimpleNamespace(msgs=[])

    async def send(*a, **k):
        f.msgs.append(k.get("content") or (a[0] if a else ""))

    f.send = send
    return SimpleNamespace(user=SimpleNamespace(id=uid, mention=f"<@{uid}>", __str__=lambda s: f"u{uid}"), guild=guild, channel=None, response=Resp(), followup=f)


def test_anuncio_valido_e_registrado_com_preco_e_botao():
    async def corpo(cog, b, guild, threads):
        t = fazer_thread(guild, 1, 7)
        await cog.on_thread_create(t)
        assert (await b.neg_obter(1))["estado"] == "aberto" and (await b.neg_obter(1))["tipo"] == "venda"
        env = t.enviados[0]
        assert "500" in env["embed"].description and "Preço entendido" in env["embed"].description and "💡" not in env["embed"].description
        assert env["view"].children[0].item.custom_id == "negociacao:fechar:1"
        assert t.edicoes == []  # nada trancado

    com_cog(corpo)


def test_anuncio_sem_preco_recebe_dica_mas_nao_e_apagado():
    async def corpo(cog, b, guild, threads):
        t = fazer_thread(guild, 2, 7, texto="Espada afiada V, inteira, sem desgaste nenhum.")
        await cog.on_thread_create(t)
        assert (await b.neg_obter(2))["estado"] == "aberto"
        assert "💡" in t.enviados[0]["embed"].description and t.edicoes == []

    com_cog(corpo)


def test_limite_de_abertos_tranca_sem_apagar():
    async def corpo(cog, b, guild, threads):
        for i in (10, 11, 12):  # já tem 3 abertos
            await b.neg_registrar(i, G, 7, "venda", f"anúncio {i}")
        t = fazer_thread(guild, 13, 7)
        await cog.on_thread_create(t)
        assert (await b.neg_obter(13))["estado"] == "recusado"
        assert any(e.get("locked") is True for e in t.edicoes) and t.edicoes[-1]["archived"] is True  # tranca e só então arquiva
        assert "limite" in t.enviados[0]["content"] and "Nada foi apagado" in t.enviados[0]["content"]

    com_cog(corpo)


def test_cooldown_so_afeta_quem_acabou_de_anunciar():
    async def corpo(cog, b, guild, threads):
        await b.neg_registrar(20, G, 8, "venda", "primeiro")  # acabou de anunciar
        t = fazer_thread(guild, 21, 8)
        await cog.on_thread_create(t)
        assert (await b.neg_obter(21))["estado"] == "recusado" and "Calma" in t.enviados[0]["content"]
        outro = fazer_thread(guild, 22, 9)  # outra pessoa não é afetada
        await cog.on_thread_create(outro)
        assert (await b.neg_obter(22))["estado"] == "aberto"

    com_cog(corpo)


def test_post_das_regras_e_posts_do_bot_sao_ignorados():
    async def corpo(cog, b, guild, threads):
        await b.set_config(G, "msg_negociacoes_regras", "30")
        regras_post = fazer_thread(guild, 30, 999)
        await cog.on_thread_create(regras_post)
        do_bot = fazer_thread(guild, 31, 999)
        await cog.on_thread_create(do_bot)
        de_outro_forum = fazer_thread(guild, 32, 7, parent_id=555)
        await cog.on_thread_create(de_outro_forum)
        for tid in (30, 31, 32):
            assert await b.neg_obter(tid) is None
        assert regras_post.enviados == do_bot.enviados == de_outro_forum.enviados == []

    com_cog(corpo)


def test_fechar_negocio_so_o_autor_ou_a_staff_e_so_uma_vez():
    async def corpo(cog, b, guild, threads):
        t = fazer_thread(guild, 40, 7)
        threads[40] = t
        await cog.on_thread_create(t)
        t.enviados.clear()
        estranho = clique(8, guild)
        await cog.fechar(estranho, 40)
        assert (await b.neg_obter(40))["estado"] == "aberto" and any("Só quem anunciou" in m for m in estranho.response.msgs)
        autor = clique(7, guild)
        await cog.fechar(autor, 40)
        assert (await b.neg_obter(40))["estado"] == "fechado" and (await b.neg_obter(40))["fechado_por"] == 7
        assert "Negócio fechado" in t.enviados[0]["embed"].title
        assert any(e.get("locked") is True for e in t.edicoes) and t.edicoes[-1]["archived"] is True
        de_novo = clique(7, guild)
        await cog.fechar(de_novo, 40)
        assert any("já foi fechado" in m for m in de_novo.response.msgs)
        sumiu = clique(7, guild)
        await cog.fechar(sumiu, 999)
        assert any("não está registrado" in m for m in sumiu.response.msgs)

    com_cog(corpo)


def test_arquivar_parados_so_mexe_em_anuncio_antigo_e_parado():
    async def corpo(cog, b, guild, threads):
        agora = int(time.time())
        antigo_ts = agora - (r.DIAS_PARADO + 2) * r.DIA
        velho = fazer_thread(guild, 50, 7)
        velho.last_message_id = (antigo_ts * 1000 - EPOCA_DISCORD_MS) << 22
        movimentado = fazer_thread(guild, 51, 7)  # registro antigo, mas com mensagem recente
        movimentado.last_message_id = (agora * 1000 - EPOCA_DISCORD_MS) << 22
        novo = fazer_thread(guild, 52, 7)
        threads.update({50: velho, 51: movimentado, 52: novo})
        for tid in (50, 51, 52):
            await b.neg_registrar(tid, G, 7, "venda", f"anúncio {tid}")
        async with b._tx() as conn:
            await conn.execute("UPDATE negociacoes SET criado_em = ? WHERE thread_id IN (50, 51)", (antigo_ts,))
        await cog.arquivar_parados.coro(cog)
        assert (await b.neg_obter(50))["estado"] == "arquivado" and velho.edicoes[-1]["archived"] is True and all(e.get("locked") is not True for e in velho.edicoes)
        assert "arquivado" in velho.enviados[0]["embed"].title.lower()
        assert (await b.neg_obter(51))["estado"] == "aberto" and movimentado.edicoes == []
        assert (await b.neg_obter(52))["estado"] == "aberto" and novo.edicoes == []

    com_cog(corpo)


# ---------------------------------------------------------------- criar/ajustar o fórum (fakes)
class FakeForum(discord.ForumChannel):
    __slots__ = ()
    mention = "#negociações"  # type: ignore[assignment]

    async def edit(self, **k):  # type: ignore[override]
        self.chamadas.append(k)  # type: ignore[attr-defined]


def fazer_forum(fid, tags=()):
    class F(FakeForum):
        __slots__ = ("chamadas", "tags", "flg")
        available_tags = property(lambda self: self.tags)  # type: ignore[assignment]
        flags = property(lambda self: self.flg)  # type: ignore[assignment]

    f = object.__new__(F)
    f.id, f.chamadas, f.tags, f.flg = fid, [], list(tags), SimpleNamespace(require_tag=False)
    return f


def test_preparar_forum_cria_com_etiquetas_regras_e_etiqueta_obrigatoria_por_ultimo():
    async def corpo(cog, b, guild, threads):
        await b.set_config(G, "canal_negociacoes", "")
        criados = []
        forum = fazer_forum(200)

        async def create_forum(nome, **k):
            criados.append((nome, k))
            return forum

        guild.create_forum = create_forum
        guild.features = ["COMMUNITY"]
        guild.default_role = object()
        guild.get_channel = lambda i: None
        guild.get_role = lambda i: None
        publicados = []

        async def falso_publicar(bot, g, f, chave, titulo, *, embeds, arquivos=None):
            publicados.append((chave, titulo, len(forum.chamadas)))

        original = cn.publicar_ou_editar_forum
        cn.publicar_ou_editar_forum = falso_publicar
        try:
            achado, criado = await cog.preparar_forum(guild)
        finally:
            cn.publicar_ou_editar_forum = original
        assert achado is forum and criado is True
        nome, k = criados[0]
        assert nome == "negociações" and [t.name for t in k["available_tags"]] == ["Venda", "Compra", "Troca", "Fechado"]
        assert k["default_auto_archive_duration"] == 10080  # 7 dias: o Discord não arquiva o anúncio antes da hora
        assert k["overwrites"][guild.default_role].read_messages is True  # sem cargo Membro configurado: todos veem
        assert k["overwrites"][guild.default_role].create_public_threads is True and k["overwrites"][guild.default_role].mention_everyone is False
        assert await b.get_config_int(G, "canal_negociacoes") == 200
        assert publicados == [("negociacoes_regras", r.REGRAS_TITULO, 0)]  # o post fixado sai ANTES da etiqueta obrigatória
        assert forum.chamadas[-1]["require_tag"] is True

    com_cog(corpo)


def test_preparar_forum_existente_so_completa_etiquetas_e_nao_mexe_nas_permissoes():
    async def corpo(cog, b, guild, threads):
        venda = discord.ForumTag(name="Venda", emoji="💰")
        forum = fazer_forum(100, tags=[venda])
        forum.flg = SimpleNamespace(require_tag=True)
        guild.get_channel = lambda i: forum if i == 100 else None

        async def falso_publicar(bot, g, f, chave, titulo, *, embeds, arquivos=None):
            return None

        original = cn.publicar_ou_editar_forum
        cn.publicar_ou_editar_forum = falso_publicar
        try:
            achado, criado = await cog.preparar_forum(guild)
        finally:
            cn.publicar_ou_editar_forum = original
        assert criado is False
        tags = forum.chamadas[0]["available_tags"]
        assert tags[0] is venda and [t.name for t in tags] == ["Venda", "Compra", "Troca", "Fechado"]  # a existente ficou, só entraram as que faltavam
        assert forum.chamadas[1] == {"require_tag": False}  # desliga para publicar o post fixado sem etiqueta
        assert forum.chamadas[-1]["require_tag"] is True
        assert not any("overwrites" in c for c in forum.chamadas)

    com_cog(corpo)


def test_canal_configurado_que_nao_e_forum_e_recusado():
    async def corpo(cog, b, guild, threads):
        guild.get_channel = lambda i: SimpleNamespace(id=i)  # um canal qualquer (não fórum)
        try:
            await cog.preparar_forum(guild)
        except ValueError as erro:
            assert "não é um fórum" in str(erro)
        else:
            raise AssertionError("devia recusar")

    com_cog(corpo)


# ================================================================== correções da revisão técnica
def _http(status=500):
    return discord.HTTPException(SimpleNamespace(status=status, reason="x"), "x")


async def _sem_espera(*a, **k):
    return None


def test_membros_conseguem_criar_post_no_forum_bits_reais_de_permissao():
    """Em fórum, quem cria post precisa de SEND_MESSAGES (create_public_threads não vale). Confere os bits que o Discord recebe."""
    async def corpo(cog, b, guild, threads):
        guild.default_role = object()
        guild.get_role = lambda i: None
        ow = await cog._overwrites(guild)
        permite, nega = ow[guild.default_role].pair()  # sem cargo Membro: o @everyone participa
        assert permite.send_messages and not nega.send_messages
        assert permite.send_messages_in_threads and permite.view_channel and permite.read_message_history
        assert nega.mention_everyone and not permite.mention_everyone  # ninguém marca @everyone
        assert nega.create_private_threads
        # com cargo Membro: @everyone não vê; o cargo participa igual
        membro = type("Cargo", (), {"id": 55})()  # hashable, como um cargo de verdade
        await b.set_config(G, "cargo_membro", "55")
        guild.get_role = lambda i: membro if i == 55 else None
        ow = await cog._overwrites(guild)
        assert ow[guild.default_role].pair()[1].view_channel
        permite, nega = ow[membro].pair()
        assert permite.send_messages and permite.send_messages_in_threads and nega.mention_everyone

    com_cog(corpo)


def test_trancar_desarquiva_antes_de_editar_e_informa_se_falhou():
    async def corpo(cog, b, guild, threads):
        t = fazer_thread(guild, 1, 7)
        t.archived = True  # o Discord arquiva sozinho: thread arquivada não é editável
        assert await cog._trancar(t, trancar=True, motivo="x") is True
        assert t.edicoes[0].get("archived") is False  # desarquiva primeiro
        assert t.edicoes[1].get("locked") is True and t.edicoes[-1]["archived"] is True
        quebrada = fazer_thread(guild, 2, 7)
        quebrada.falhar = True
        assert await cog._trancar(quebrada, trancar=True, motivo="x") is False

    com_cog(corpo)


def test_falha_ao_trancar_nao_diz_que_fechou_e_o_anuncio_continua_aberto():
    async def corpo(cog, b, guild, threads):
        t = fazer_thread(guild, 60, 7)
        threads[60] = t
        await cog.on_thread_create(t)
        t.enviados.clear()
        t.falhar = True
        autor = clique(7, guild)
        await cog.fechar(autor, 60)
        assert (await b.neg_obter(60))["estado"] == "aberto"  # o banco não afirma o que o Discord não fez
        assert not any("✅" in m for m in autor.followup.msgs) and any("Não consegui" in m for m in autor.followup.msgs)
        assert t.enviados == []  # nada de "Negócio fechado" no tópico
        t.falhar = False  # a pessoa tenta de novo e agora dá certo
        de_novo = clique(7, guild)
        await cog.fechar(de_novo, 60)
        assert (await b.neg_obter(60))["estado"] == "fechado" and any("✅" in m for m in de_novo.followup.msgs)

    com_cog(corpo)


def mensagem_humana(thread, autor=8):
    return SimpleNamespace(author=SimpleNamespace(id=autor, bot=False), channel=thread, guild=thread.guild)


def test_reabrir_anuncio_arquivado_volta_a_contar_e_respeita_o_limite():
    async def corpo(cog, b, guild, threads):
        t = fazer_thread(guild, 70, 7)
        threads[70] = t
        await b.neg_registrar(70, G, 7, "venda", "Vendo espada")
        await b.neg_encerrar(70, "arquivado")
        await cog.on_message(mensagem_humana(t))  # alguém escreve no post arquivado
        assert (await b.neg_obter(70))["estado"] == "aberto"
        assert await b.neg_contar_abertos(G, 7) == 1  # voltou a contar nos abertos
        await cog.on_message(mensagem_humana(t))  # mensagem em post já aberto: nada muda
        assert (await b.neg_obter(70))["estado"] == "aberto"
        # com o limite cheio, o arquivado NÃO reabre (seria burlar o limite) e a pessoa é avisada
        for n in (71, 72, 73):
            await b.neg_registrar(n, G, 7, "venda", f"outro {n}")
        await b.neg_encerrar(70, "arquivado")
        t.enviados.clear()
        await cog.on_message(mensagem_humana(t))
        assert (await b.neg_obter(70))["estado"] == "arquivado" and await b.neg_contar_abertos(G, 7) == 3
        assert t.enviados and "limite" in t.enviados[0]["content"].lower()
        # anúncio fechado pelo autor não reabre; mensagem de bot nunca reabre
        await b.neg_encerrar(71, "fechado", 7)
        await cog.on_message(mensagem_humana(fazer_thread(guild, 71, 7)))
        assert (await b.neg_obter(71))["estado"] == "fechado"
        await b.neg_encerrar(72, "arquivado")
        await cog.on_message(SimpleNamespace(author=SimpleNamespace(id=999, bot=True), channel=fazer_thread(guild, 72, 7), guild=guild))
        assert (await b.neg_obter(72))["estado"] == "arquivado"

    com_cog(corpo)


def test_job_acha_parados_alem_dos_100_primeiros_e_um_erro_nao_derruba_os_outros():
    async def corpo(cog, b, guild, threads):
        cn._pausa = _sem_espera  # type: ignore[assignment]
        agora = int(time.time())
        antigo_ts = agora - (r.DIAS_PARADO + 2) * r.DIA
        recente_ms = (agora * 1000 - EPOCA_DISCORD_MS) << 22
        parado_ms = (antigo_ts * 1000 - EPOCA_DISCORD_MS) << 22
        async with b._tx() as conn:
            for i in range(1000, 1120):  # 120 antigos mas MOVIMENTADOS: ocupam a frente da fila
                await conn.execute("INSERT INTO negociacoes (thread_id, guild_id, autor_id, tipo, titulo, estado, criado_em) VALUES (?, ?, ?, 'venda', 'x', 'aberto', ?)", (i, G, 100 + i, antigo_ts))
                th = fazer_thread(guild, i, 100 + i)
                th.last_message_id = recente_ms
                threads[i] = th
            for i in (5000, 5001):  # parados de verdade, atrás dos 120
                await conn.execute("INSERT INTO negociacoes (thread_id, guild_id, autor_id, tipo, titulo, estado, criado_em) VALUES (?, ?, ?, 'venda', 'x', 'aberto', ?)", (i, G, i, antigo_ts + 10))
                th = fazer_thread(guild, i, i)
                th.last_message_id = parado_ms
                threads[i] = th
        original = guild.get_thread

        def get_thread(i):
            if i == 5000:
                raise RuntimeError("falha inesperada neste tópico")  # NÃO é erro do Discord
            return original(i)

        guild.get_thread = get_thread
        await cog.arquivar_parados.coro(cog)
        assert (await b.neg_obter(5001))["estado"] == "arquivado"  # o job passou do erro e dos 100 primeiros
        assert (await b.neg_obter(5000))["estado"] == "aberto"  # o que deu erro fica para a próxima volta
        assert (await b.neg_obter(1000))["estado"] == "aberto"

    com_cog(corpo)


def test_job_tem_tratador_de_erro_e_reinicia():
    async def corpo(cog, b, guild, threads):
        cn._pausa = _sem_espera  # type: ignore[assignment]
        chamadas = []

        class Falso:
            def is_running(self):
                return False

            def start(self):
                chamadas.append("start")

        cog.arquivar_parados = Falso()  # type: ignore[assignment]
        await cn.Negociacoes._erro_arquivar(cog, RuntimeError("boom"))  # não pode levantar
        await cog._reiniciar_arquivador()
        assert chamadas == ["start"]

    com_cog(corpo)


def test_criar_canal_exige_comunidade_com_mensagem_clara():
    async def corpo(cog, b, guild, threads):
        await b.set_config(G, "canal_negociacoes", "")
        guild.features = []
        guild.get_channel = lambda i: None
        try:
            await cog.preparar_forum(guild)
        except ValueError as erro:
            assert "Comunidade" in str(erro)
        else:
            raise AssertionError("devia recusar servidor sem Comunidade")

    com_cog(corpo)


def test_dois_anuncios_simultaneos_da_mesma_pessoa_respeitam_o_cooldown():
    async def corpo(cog, b, guild, threads):
        ts = [fazer_thread(guild, 800 + i, 7, nome=f"Vendo item {i}") for i in range(4)]
        await asyncio.gather(*(cog.on_thread_create(t) for t in ts))
        linhas = [await b.neg_obter(t.id) for t in ts]
        assert sorted(x["estado"] for x in linhas) == ["aberto", "recusado", "recusado", "recusado"]  # checar e registrar são uma coisa só
        assert await b.neg_contar_abertos(G, 7) == 1

    com_cog(corpo)


def test_banco_registro_atomico_reabrir_e_paginacao():
    async def corpo(b):
        aviso, criou = await b.neg_tentar_registrar(1, G, 7, "venda", "a", lambda abertos, ultimo: None)
        assert (aviso, criou) == (None, True)
        aviso, criou = await b.neg_tentar_registrar(1, G, 7, "venda", "a", lambda abertos, ultimo: "x")
        assert criou is False  # a thread é a chave
        aviso, criou = await b.neg_tentar_registrar(2, G, 7, "venda", "b", lambda abertos, ultimo: f"já tem {abertos}" if abertos >= 1 else None)
        assert aviso == "já tem 1" and criou is True and (await b.neg_obter(2))["estado"] == "recusado"
        assert await b.neg_encerrar(1, "arquivado")
        assert await b.neg_reabrir(1, max_abertos=3) == "reaberto"
        assert await b.neg_reabrir(1, max_abertos=3) == "nao_arquivado"
        assert await b.neg_encerrar(1, "fechado", 7)
        assert await b.neg_desfazer_encerramento(1, "fechado") is True and (await b.neg_obter(1))["estado"] == "aberto"
        assert await b.neg_desfazer_encerramento(1, "fechado") is False
        pagina = await b.neg_antigos(G, antes_de=10**10, depois_de=0, limite=1)
        assert [x["thread_id"] for x in pagina] == [1]
        assert await b.neg_antigos(G, antes_de=10**10, depois_de=1, limite=5) == []  # o 2 está recusado

    com_banco(corpo)


def test_parser_de_valores_aceita_colado_e_rejeita_ambiguo():
    assert r.extrair_valores("vendo por 500caudas") == [500]
    assert r.extrair_valores("10kcaudas") == [10000]
    assert r.extrair_valores("tenho 5 m de fio") == []  # 'm' solto é metro, não milhões
    assert r.extrair_valores("preço 5 m") == []
    assert r.extrair_valores("2m caudas") == [2_000_000]  # com 'caudas' o 'm' vale milhões
    assert r.parse_valor("5m") is None and r.parse_valor("5m caudas") == 5_000_000
    assert r.parse_valor("1,000") == 1000 and r.parse_valor("1.000") == 1000
    assert r.parse_valor("1.5") is None and r.parse_valor("1,5") is None  # fração não vira 2 Caudas
    assert r.parse_valor("1,5k") == 1500 and r.parse_valor("1.250,5") is None
    assert r.extrair_valores("-5 caudas") == []
    assert r.extrair_valores("٣٠٠ caudas") == []  # dígitos de outros alfabetos não valem
    assert r.parse_valor("500 caudas") == 500 and r.parse_valor("1 milhão") == 1_000_000
