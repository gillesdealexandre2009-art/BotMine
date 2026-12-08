"""Central de Divulgação: envio, aprovação, publicação manual, campanhas de 30 dias, métricas, recompensa (Kitsune acumulável), privacidade,
permissões, reinício, painel e falhas de rede. Banco de verdade em arquivo temporário e Discord de mentira.

Rode com:  pytest -q tests/test_divulgacao.py
"""
import asyncio
import os
import sqlite3
from types import SimpleNamespace

import discord
import pytest
from aiohttp import web
from aiohttp.test_utils import TestClient, TestServer

import config
import textos_divulgacao as T
from cogs.divulgacao import Divulgacao, MeusView, embed_campanha_usuario, embed_painel, embed_premios, embeds_kit
from database import Banco
from utils import divulgacao as R
from utils.metricas import MetricaIndisponivel, YouTubeShorts
from utils.permissoes import SoAprovador

G = 1
A, B = 111111111111111111, 222222222222222222
OWNER, LUIZ, ADM_COMUM = 999999999999999999, 333333333333333333, 444444444444444444
DIA = 86400
T0 = 1_800_000_000
LINK_YT = "https://www.youtube.com/shorts/abcdefghijk"
TOKEN = "segredo-de-teste"
AUTH = {"Authorization": f"Bearer {TOKEN}"}


def rodar(c):
    return asyncio.run(c())


# ------------------------------------------------------------------ mentiras do Discord
class Gravador:
    """Guarda tudo o que a Kiza mandaria (para quem aprova e em privado)."""

    def __init__(self) -> None:
        self.aprovadores: list[dict] = []
        self.dms: list[tuple[int, str]] = []
        self.falhar_aprovadores = False


class Resposta:
    def __init__(self) -> None:
        self.feita = False
        self.itens: list[dict] = []
        self.modal = None

    def is_done(self) -> bool:
        return self.feita

    async def send_message(self, **kw):
        self.feita = True
        self.itens.append(kw)

    async def edit_message(self, **kw):
        self.feita = True
        self.itens.append({"editou": True, **kw})

    async def send_modal(self, modal):
        self.feita = True
        self.modal = modal

    async def defer(self, **kw):
        self.feita = True


class Seguimento:
    def __init__(self, resposta: Resposta) -> None:
        self.r = resposta

    async def send(self, content=None, **kw):
        self.r.itens.append({"content": content, **kw})


class Usuario:
    def __init__(self, user_id: int) -> None:
        self.id, self.bot = user_id, False

    def __str__(self) -> str:
        return f"user{self.id}"


class Interacao:
    def __init__(self, user_id: int, guild=None, message=None) -> None:
        self.user = Usuario(user_id)
        self.guild, self.guild_id, self.message = guild, G, message
        self.response = Resposta()
        self.followup = Seguimento(self.response)
        self.client = None

    def textos(self) -> str:
        return " | ".join(str(i.get("content") or "") for i in self.response.itens)


class RespFalsa:
    status, reason = 404, "Not Found"


class MsgFalsa:
    def __init__(self, id_: int, canal) -> None:
        self.id, self.channel, self.embeds, self.edicoes = id_, canal, [], 0
        self.apagada = False

    async def edit(self, **kw):
        self.edicoes += 1
        self.embeds = kw.get("embeds", self.embeds)

    def to_reference(self, **kw):  # pragma: no cover
        return None


class CanalFalso(discord.TextChannel):
    def __init__(self, publico: bool = False) -> None:  # noqa: super não chamado de propósito
        self.id = 777
        self.publico = publico
        self.msgs: dict[int, MsgFalsa] = {}
        self.enviadas = 0
        self._proximo = 5000

    @property
    def mention(self) -> str:  # type: ignore[override]
        return "<#777>"

    def permissions_for(self, quem):
        if getattr(quem, "papel_padrao", False):
            return SimpleNamespace(view_channel=self.publico)
        return SimpleNamespace(view_channel=True, send_messages=True, embed_links=True)

    async def fetch_message(self, msg_id):
        m = self.msgs.get(msg_id)
        if m is None or m.apagada:
            raise discord.NotFound(RespFalsa(), "x")
        return m

    async def send(self, **kw):
        self._proximo += 1
        m = MsgFalsa(self._proximo, self)
        self.msgs[m.id] = m
        self.enviadas += 1
        return m


class Membro:
    def __init__(self, user_id: int) -> None:
        self.id, self.display_name, self.bot, self.roles = user_id, f"nick{user_id}", False, []

    async def add_roles(self, cargo, reason=None):
        self.roles.append(cargo)


async def montar(tmp_path, nome="t.db", canal=None, **config_env):
    banco = Banco(str(tmp_path / nome))
    await banco.conectar()
    membros = {A: Membro(A), B: Membro(B)}
    cargo = SimpleNamespace(id=config.CARGO_KITSUNE_PADRAO)
    default = SimpleNamespace(papel_padrao=True)
    guild = SimpleNamespace(
        id=G, owner_id=OWNER, me=SimpleNamespace(), default_role=default, filesize_limit=25 * 1024 * 1024,
        get_member=lambda uid: membros.get(uid), get_role=lambda rid: cargo if rid == cargo.id else None,
        get_channel=lambda cid: canal if canal is not None and cid == canal.id else None,
    )
    grav = Gravador()

    async def fetch_canal(_cid):
        raise discord.NotFound(RespFalsa(), "x")

    bot = SimpleNamespace(
        banco=banco, guilds=[guild], get_guild=lambda gid: guild if gid == G else None, get_cog=lambda n: None, get_channel=lambda cid: None,
        fetch_channel=fetch_canal, get_user=lambda uid: None, tree=SimpleNamespace(on_error=lambda *a, **k: None),
    )
    cog = Divulgacao(bot)  # type: ignore[arg-type]

    async def enviar(guild_, **kw):
        if grav.falhar_aprovadores:
            return None
        grav.aprovadores.append(kw)
        return SimpleNamespace(id=9000 + len(grav.aprovadores), channel=SimpleNamespace(id=555), embeds=list(kw.get("embeds") or []))

    async def dm(user_id, **kw):
        grav.dms.append((user_id, kw.get("content") or ""))
        return True

    async def destinos(_g):
        return [object()]

    cog._enviar_aprovadores = enviar  # type: ignore[method-assign]
    cog._dm = dm  # type: ignore[method-assign]
    cog._destinos = destinos  # type: ignore[method-assign]

    async def membro_ok(_i):
        return True

    cog._membro_ok = membro_ok  # type: ignore[method-assign]
    return banco, cog, guild, grav, bot


async def fluxo(banco, user=A, plataforma="youtube", recompensa=True, meta=0, ts=T0, link=LINK_YT, video_id="abcdefghijk", ator=OWNER, dias=30):
    """Do rascunho até a campanha criada (pedido enviado, aprovado, publicado e registrado)."""
    await banco.div_semear(G)
    dados = {"plataforma": plataforma, "autoria": "propria", "usuario_plataforma": "ana", "legenda": "Olha a toca! 🦊", "hashtags": "#vulpus", "musica": "", "criador": ""}
    sid = await banco.div_rascunho_salvar(G, user, f"user{user}", dados, ts=ts)
    resultado, _ = await banco.div_enviar(sid, user, "v.mp4", 1000, "", "", 3, 3, ts=ts)
    assert resultado == "ok"
    ok, erro, _ = await banco.div_decidir_sub(sid, "aprovada", ator, ts=ts + 10)
    assert ok, erro
    if recompensa and meta == 0 and not any(int(r["meta_views"]) == 0 for r in await banco.div_recompensas(G)):
        await banco.div_recompensa_criar(G, "Ao publicar (teste)", 0, 7)  # a padrão exige 1.000 visualizações
    rec = int((await banco.div_recompensas(G))[0]["id"]) if recompensa else 0
    ok, erro, camp = await banco.div_registrar_publicacao(sid, ator, link, plataforma, video_id, ts + 100, meta, rec, "obs", dias, ts=ts + 100)
    assert ok, erro
    return sid, camp


# ================================================================== regras puras
def test_textos_hashtags_e_arrobas():
    assert R.normalizar_hashtags("#Minecraft vulpus, #Kiza #minecraft ;;  #") == "#Minecraft #vulpus #Kiza"
    assert R.normalizar_hashtags("#a-b #ção") == "#ab #ção" and R.normalizar_hashtags(None) == "" and len(R.normalizar_hashtags(" ".join(f"#t{i}" for i in range(100)).split())) == 0
    assert R.normalizar_arroba("@Ana.Silva ") == "@Ana.Silva" and R.normalizar_arroba("ana_1") == "@ana_1"
    assert R.normalizar_arroba("") == "" and R.normalizar_arroba("a b") == "" and R.normalizar_arroba("x" * 50) == "" and R.normalizar_arroba("@@") == ""
    assert R.limpar_linha("oi\x00 ‮  mundo", 50) == "oi mundo" and "@everyone" in R.limpar_linha("@everyone", 20)  # a legenda real precisa do @
    assert R.limpar_multilinha("a\n\n\n\nb\r\nc", 50) == "a\n\nb\nc"


def test_links_so_dos_dominios_oficiais():
    ok = R.validar_link
    assert ok("https://www.youtube.com/shorts/abcdefghijk") == ("youtube", "https://www.youtube.com/shorts/abcdefghijk", "abcdefghijk")
    assert ok("youtu.be/abcdefghijk?si=x")[0] == "youtube" and ok("https://www.youtube.com/watch?v=abcdefghijk")[2] == "abcdefghijk"
    assert ok("https://www.tiktok.com/@ana/video/7123456789012345678?lang=pt") == ("tiktok", "https://www.tiktok.com/@ana/video/7123456789012345678", "7123456789012345678")
    assert ok("https://vm.tiktok.com/ZMabc123/")[0] == "tiktok"
    assert ok("https://www.instagram.com/reel/Cabc_123-x/?igsh=1") == ("instagram", "https://www.instagram.com/reel/Cabc_123-x/", "Cabc_123-x")
    assert ok("https://www.instagram.com/ana/reel/Cabc_123-x/")[0] == "instagram"
    assert ok("https://youtube.com.evil.com/shorts/abcdefghijk") is None and ok("https://evil.com/?u=https://youtube.com/shorts/abcdefghijk") is None
    assert ok("https://user:pw@www.youtube.com/shorts/abcdefghijk") is None and ok("javascript:alert(1)") is None and ok("") is None and ok(None) is None
    assert ok("https://www.youtube.com/shorts/curto") is None and ok("https://www.tiktok.com/@ana") is None
    assert ok(LINK_YT, "tiktok") is None and ok(LINK_YT, "youtube") is not None  # tem de ser da plataforma escolhida
    assert R.validar_link_do_arquivo("https://drive.google.com/x") and not R.validar_link_do_arquivo("http://x.com/a") and not R.validar_link_do_arquivo("https://u:p@x.com/a")


def test_legenda_pronta_com_creditos_e_aviso_de_tamanho():
    assert R.montar_legenda("Texto", "#a #b", "@criador") == "Texto\n\n🎬 Créditos: @criador\n\n#a #b"
    assert R.montar_legenda("Texto", "", "") == "Texto"
    assert R.aviso_tamanho("tiktok", "x" * 2300) and not R.aviso_tamanho("tiktok", "x" * 100)


def test_progresso_dias_e_datas():
    assert R.progresso(50, 100) == 50 and R.progresso(250, 100) == 100 and R.progresso(0, 100) == 0 and R.progresso(5, 0) == 100 and R.progresso(-3, 10) == 0
    assert R.dias_restantes(T0 + 3 * DIA - 1, T0) == 3 and R.dias_restantes(T0, T0) == 0 and R.dias_restantes(T0 - 5, T0) == 0
    assert R.fim_da_campanha(T0, 30) == T0 + 30 * DIA
    assert R.parse_data_br("", T0) == (T0, "") and R.parse_data_br("lixo", T0) == (None, "formato")
    assert R.parse_data_br("01/01/2099 10:00", T0) == (None, "futuro")
    assert R.parse_data_br("01/01/2001 10:00", T0) == (None, "antiga")
    ts, erro = R.parse_data_br("14/01/2027 12:00", T0)  # 12:00 de Brasília = 15:00 UTC (T0 é 15/01/2027, 05:00 em Brasília)
    assert erro == "" and ts % 86400 == 15 * 3600 and ts < T0
    assert R.parse_numero("1.500") == 1500 and R.parse_numero("abc") is None and R.parse_numero("-3") is None and R.parse_numero("999999999999") is None
    assert R.ids_de("123, 456789012345678901 e 456789012345678901") == [456789012345678901]


def test_transicoes_de_pedido():
    ok = R.sub_pode_ir
    assert ok("aguardando_analise", "aprovada") == (True, "") and ok("aguardando_analise", "recusada", "") == (False, "falta_motivo")
    assert ok("aguardando_analise", "alteracoes_solicitadas", "ajuste o áudio") == (True, "")
    assert ok("aprovada", "aprovada") == (False, "mesmo_estado") and ok("recusada", "aprovada") == (False, "transicao")
    assert ok("publicada", "recusada", "xxxxx") == (False, "transicao") and ok("rascunho", "aprovada") == (False, "transicao") and ok("x", "aprovada") == (False, "estado_invalido")


# ================================================================== envio
def test_envio_valido_so_uma_vez_e_com_limites(tmp_path):
    async def cenario():
        banco, *_ = await montar(tmp_path)
        try:
            dados = {"plataforma": "tiktok", "autoria": "autorizada", "usuario_plataforma": "ana", "legenda": "Oi", "hashtags": "#a", "musica": "x", "criador": "@fulano"}
            s1 = await banco.div_rascunho_salvar(G, A, "ana", dados, ts=T0)
            s2 = await banco.div_rascunho_salvar(G, A, "ana", dados, ts=T0 + 5)  # substitui o rascunho anterior
            sumiu = await banco.div_sub(s1)
            r1, sub = await banco.div_enviar(s2, A, "v.mp4", 10, "", "capa.png", 3, 3, ts=T0 + 10)
            r2, _ = await banco.div_enviar(s2, A, "v.mp4", 10, "", "", 3, 3, ts=T0 + 11)  # clique repetido
            alheio, _ = await banco.div_enviar(s2, B, "v.mp4", 10, "", "", 3, 3, ts=T0 + 11)
            # limite de pendentes (2) e de envios por dia (3)
            ids = [await banco.div_rascunho_salvar(G, B, "bia", dados, ts=T0) for _ in range(1)]
            await banco.div_enviar(ids[0], B, "a.mp4", 1, "", "", 2, 5, ts=T0)
            i2 = await banco.div_rascunho_salvar(G, B, "bia", dados, ts=T0)
            await banco.div_enviar(i2, B, "b.mp4", 1, "", "", 2, 5, ts=T0)
            i3 = await banco.div_rascunho_salvar(G, B, "bia", dados, ts=T0)
            r3, _ = await banco.div_enviar(i3, B, "c.mp4", 1, "", "", 2, 5, ts=T0)
            pode = await banco.div_pode_enviar(G, B, 2, 5, ts=T0)
            return sumiu, r1, sub, r2, alheio, r3, pode
        finally:
            await banco.fechar()

    sumiu, r1, sub, r2, alheio, r3, pode = rodar(cenario)
    assert sumiu is None and r1 == "ok" and sub["estado"] == "aguardando_analise" and sub["criador"] == "@fulano" and sub["capa_nome"] == "capa.png"
    assert r2 == "sem_rascunho" and alheio == "sem_rascunho"
    assert r3 == "limite_pendentes" and pode == "limite_pendentes"


def test_limite_de_envios_por_dia(tmp_path):
    async def cenario():
        banco, *_ = await montar(tmp_path)
        try:
            dados = {"plataforma": "youtube", "autoria": "propria", "legenda": "Oi"}
            res = []
            for i in range(3):
                sid = await banco.div_rascunho_salvar(G, A, "ana", dados, ts=T0 + i)
                r, _ = await banco.div_enviar(sid, A, f"{i}.mp4", 1, "", "", 99, 2, ts=T0 + i)  # 2 por dia
                res.append(r)
            sid = await banco.div_rascunho_salvar(G, A, "ana", dados, ts=T0 + DIA + 100)
            amanha, _ = await banco.div_enviar(sid, A, "z.mp4", 1, "", "", 99, 2, ts=T0 + DIA + 100)
            return res, amanha
        finally:
            await banco.fechar()

    res, amanha = rodar(cenario)
    assert res == ["ok", "ok", "limite_dia"] and amanha == "ok"


def test_formulario_rejeita_dados_incompletos_e_guarda_os_validos(tmp_path):
    async def cenario():
        banco, cog, *_ = await montar(tmp_path)
        try:
            casos = []
            for args in (
                ("youtube", "propria", "", "ok", "", "", ""),            # legenda curta demais
                ("youtube", "autorizada", "", "Legenda boa", "", "", ""),  # autorizado sem o @ do criador
                ("youtube", "propria", "ana silva", "Legenda boa", "", "", ""),  # @ da plataforma inválido
                ("youtube", "propria", "", "Legenda boa", "", "", "a b"),  # @ do criador inválido
                ("kwai", "propria", "", "Legenda boa", "", "", ""),       # plataforma que não existe
            ):
                i = Interacao(A)
                await cog.dados_enviados(i, *args)
                casos.append((i.textos(), await banco.div_rascunho_de(G, A)))
            ok = Interacao(A)
            await cog.dados_enviados(ok, "tiktok", "autorizada", "@Ana", "Legenda\n\n\n\nboa", "vulpus, #Kiza", " Musica  X ", "@Criador")
            return casos, ok.textos(), await banco.div_rascunho_de(G, A)
        finally:
            await banco.fechar()

    casos, ok_txt, rascunho = rodar(cenario)
    assert T.ENVIO_LEGENDA_CURTA in casos[0][0] and T.ENVIO_CRIADOR_OBRIGATORIO in casos[1][0]
    assert T.ENVIO_USUARIO_INVALIDO in casos[2][0] and T.ENVIO_CRIADOR_INVALIDO in casos[3][0] and T.ENVIO_SEM_RASCUNHO in casos[4][0]
    assert all(r is None for _, r in casos)  # nada foi guardado com dado ruim
    assert T.ENVIO_DADOS_OK in ok_txt
    assert rascunho["legenda"] == "Legenda\n\nboa" and rascunho["hashtags"] == "#vulpus #Kiza" and rascunho["musica"] == "Musica X"
    assert rascunho["usuario_plataforma"] == "Ana" and rascunho["criador"] == "@Criador" and rascunho["estado"] == "rascunho"


def _anexo(nome="v.mp4", tipo="video/mp4", tamanho=1000, dados=b"x" * 1000):
    async def ler():
        return dados

    return SimpleNamespace(filename=nome, content_type=tipo, size=tamanho, url="https://cdn.discordapp.com/x/v.mp4", read=ler)


def test_comando_divulgar_valida_arquivo_e_entrega_para_quem_aprova(tmp_path):
    async def cenario():
        banco, cog, guild, grav, bot = await montar(tmp_path)
        try:
            chamar = lambda i, **kw: Divulgacao.divulgar.callback(cog, i, **kw)  # noqa: E731
            saidas = {}
            i = Interacao(A, guild)
            await chamar(i, arquivo=_anexo())  # sem rascunho
            saidas["sem_rascunho"] = i.textos()
            await cog.dados_enviados(Interacao(A), "youtube", "propria", "", "Legenda", "#a", "", "")
            i = Interacao(A, guild)
            await chamar(i)  # sem arquivo e sem link
            saidas["sem_arquivo"] = i.textos()
            i = Interacao(A, guild)
            await chamar(i, arquivo=_anexo("foto.png", "image/png"))
            saidas["nao_video"] = i.textos()
            i = Interacao(A, guild)
            await chamar(i, arquivo=_anexo(tamanho=30 * 1024 * 1024))
            saidas["grande"] = i.textos()
            i = Interacao(A, guild)
            await chamar(i, link="http://inseguro.com/x")
            saidas["link"] = i.textos()
            i = Interacao(A, guild)
            await chamar(i, arquivo=_anexo(), capa=_anexo("capa.exe", "application/x-msdownload"))
            saidas["capa"] = i.textos()
            saidas["rascunho_intacto"] = (await banco.div_rascunho_de(G, A)) is not None
            i = Interacao(A, guild)
            await chamar(i, arquivo=_anexo("meu video.mp4"), capa=_anexo("capa.png", "image/png"))
            saidas["ok"] = i.textos()
            sub = (await banco.div_subs_do_usuario(G, A))[0]
            saidas["sub"] = (sub["estado"], sub["arquivo_nome"], sub["capa_nome"], sub["admin_msg_id"] > 0)
            saidas["enviadas"] = len(grav.aprovadores)
            saidas["tem_arquivo"] = [a[1] for a in [] ]
            # a equipe não está configurada (sem destino): nada é gasto do limite
            await cog.dados_enviados(Interacao(A), "youtube", "propria", "", "Outra", "", "", "")

            async def sem_destino(_g):
                return []

            cog._destinos = sem_destino  # type: ignore[method-assign]
            cog._enviar_aprovadores = lambda *a, **k: asyncio.sleep(0, result=None)  # type: ignore[method-assign]
            i = Interacao(A, guild)
            await chamar(i, link="https://drive.google.com/arquivo")
            saidas["sem_destino"] = i.textos()
            saidas["rascunho_voltou"] = (await banco.div_rascunho_de(G, A)) is not None
            return saidas
        finally:
            await banco.fechar()

    s = rodar(cenario)
    assert T.ENVIO_SEM_RASCUNHO in s["sem_rascunho"] and T.ENVIO_SEM_ARQUIVO in s["sem_arquivo"] and T.ENVIO_ARQUIVO_INVALIDO in s["nao_video"]
    assert "30.0 MB" in s["grande"] and "link" in s["grande"] and T.ENVIO_LINK_INVALIDO in s["link"] and T.ENVIO_CAPA_INVALIDA in s["capa"]
    assert s["rascunho_intacto"] and "Pedido #" in s["ok"]
    assert s["sub"] == ("aguardando_analise", "meu video.mp4", "capa.png", True) and s["enviadas"] == 1
    assert T.ENVIO_SEM_DESTINO in s["sem_destino"] and s["rascunho_voltou"]


# ================================================================== aprovação, recusa e alterações
def test_aprovar_recusar_pedir_alteracoes_e_reenviar(tmp_path):
    async def cenario():
        banco, cog, guild, grav, bot = await montar(tmp_path)
        try:
            dados = {"plataforma": "instagram", "autoria": "propria", "legenda": "Legenda", "hashtags": "#a"}
            ids = []
            for _ in range(3):
                sid = await banco.div_rascunho_salvar(G, A, "ana", dados, ts=T0)
                await banco.div_enviar(sid, A, "v.mp4", 1, "", "", 9, 9, ts=T0)
                ids.append(sid)
            aprov, recus, alter = ids
            i = Interacao(OWNER, guild)
            await cog.decidir(i, aprov, "aprovada", "")
            i2 = Interacao(OWNER, guild)
            await cog.decidir(i2, aprov, "aprovada", "")  # clique repetido
            i3 = Interacao(OWNER, guild)
            await cog.decidir(i3, recus, "recusada", "")  # sem motivo
            i4 = Interacao(OWNER, guild)
            await cog.decidir(i4, recus, "recusada", "conteúdo de terceiros sem autorização")
            i5 = Interacao(OWNER, guild)
            await cog.decidir(i5, alter, "alteracoes_solicitadas", "troque a música, ela tem direitos autorais")
            # só o dono do pedido reenvia, e só quando pediram alterações
            fora = Interacao(B, guild)
            await cog.clicou_reenviar(fora, alter)
            dono = Interacao(A, guild)
            await cog.clicou_reenviar(dono, alter)
            modal = dono.response.modal
            await cog.reenvio_enviado(Interacao(A, guild), alter, "ana", "Legenda nova", "#novo", "outra música", "")
            reenviado = await banco.div_sub(alter)
            nao_pediu = Interacao(A, guild)
            await cog.clicou_reenviar(nao_pediu, aprov)
            return (await banco.div_sub(aprov), await banco.div_sub(recus), reenviado, i2.textos(), i3.textos(), fora.textos(), modal, nao_pediu.textos(), grav, await banco.div_auditoria(G, 30))
        finally:
            await banco.fechar()

    aprovada, recusada, reenviado, repetido, sem_motivo, fora, modal, nao_pediu, grav, auditoria = rodar(cenario)
    assert aprovada["estado"] == "aprovada" and aprovada["decidido_por"] == OWNER
    assert T.ADM_JA_DECIDIDO.format(estado="Aprovada") in repetido
    assert recusada["estado"] == "recusada" and recusada["motivo"].startswith("conteúdo") and "motivo" in sem_motivo.lower()
    assert reenviado["estado"] == "aguardando_analise" and reenviado["revisoes"] == 1 and reenviado["legenda"] == "Legenda nova"
    assert T.SO_DO_DONO_DO_PEDIDO in fora and modal is not None and "Aprovada" in nao_pediu
    dms = [t for u, t in grav.dms]
    assert any("aprovado" in t for t in dms) and any("não foi aprovado" in t and "terceiros" in t for t in dms) and any("alterações" in t and "música" in t for t in dms)
    acoes = {a["acao"] for a in auditoria}
    assert {"submissao_aprovada", "submissao_recusada", "submissao_alteracoes_solicitadas", "submissao_reenviada"} <= acoes
    assert any(k.get("view") is not None and k.get("embeds") for k in grav.aprovadores)  # o kit de publicação foi para quem aprova


def test_o_kit_de_publicacao_traz_legenda_creditos_e_hashtags():
    sub = {"id": 4, "plataforma": "tiktok", "user_id": A, "usuario_plataforma": "ana", "criador": "@criador", "hashtags": "#vulpus", "musica": "Som X",
           "capa_nome": "capa.png", "arquivo_link": "", "legenda": "Minha legenda"}
    e, legenda = embeds_kit(sub, 30, "https://discord.com/channels/@me/1/2")
    texto = " ".join(f.value for f in e.fields)
    assert "@criador" in texto and "#vulpus" in texto and "Som X" in texto and "capa.png" in texto and "discord.com/channels" in texto
    assert "Minha legenda" in legenda.description and "Créditos: @criador" in legenda.description and "#vulpus" in legenda.description


# ================================================================== publicação e campanha
def test_registro_da_publicacao_inicia_o_prazo_de_30_dias(tmp_path):
    async def cenario():
        banco, *_ = await montar(tmp_path)
        try:
            sid, camp = await fluxo(banco, meta=1000)
            de_novo = await banco.div_registrar_publicacao(sid, OWNER, LINK_YT, "youtube", "abcdefghijk", T0 + 200, 1000, 0, "", 30, ts=T0 + 200)
            sub = await banco.div_sub(sid)
            # só pedido aprovado vira campanha
            rasc = await banco.div_rascunho_salvar(G, B, "bia", {"plataforma": "youtube", "autoria": "propria", "legenda": "x"}, ts=T0)
            await banco.div_enviar(rasc, B, "v.mp4", 1, "", "", 9, 9, ts=T0)
            nao_aprovada = await banco.div_registrar_publicacao(rasc, OWNER, LINK_YT, "youtube", "x", T0, 0, 0, "", 30, ts=T0)
            inexistente = await banco.div_registrar_publicacao(99999, OWNER, LINK_YT, "youtube", "x", T0, 0, 0, "", 30, ts=T0)
            return camp, de_novo, sub["estado"], nao_aprovada[:2], inexistente[:2]
        finally:
            await banco.fechar()

    camp, de_novo, estado_sub, nao_aprovada, inexistente = rodar(cenario)
    assert camp["inicio"] == T0 + 100 and camp["fim"] == T0 + 100 + 30 * DIA  # conta a partir do registro, não do envio (T0)
    assert camp["estado"] == "em_andamento" and camp["meta_views"] == 1000 and camp["recompensa_valor"] == 7 and camp["estado_recompensa"] == "prevista"
    assert camp["registrado_por"] == OWNER and camp["video_id"] == "abcdefghijk"
    assert de_novo[:2] == (False, "ja_registrada") and estado_sub == "publicada"
    assert nao_aprovada == (False, "nao_aprovada") and inexistente == (False, "inexistente")


def test_meta_e_recompensa_ficam_fixadas_mesmo_se_a_tabela_mudar(tmp_path):
    async def cenario():
        banco, *_ = await montar(tmp_path)
        try:
            await banco.div_semear(G)
            rec = await banco.div_recompensa_criar(G, "Meta 500", 500, 3)
            sid, camp = await fluxo(banco, recompensa=False, meta=0)
            # campanha com a recompensa de 500 views
            rasc = await banco.div_rascunho_salvar(G, B, "bia", {"plataforma": "youtube", "autoria": "propria", "legenda": "x"}, ts=T0)
            await banco.div_enviar(rasc, B, "v.mp4", 1, "", "", 9, 9, ts=T0)
            await banco.div_decidir_sub(rasc, "aprovada", OWNER, ts=T0 + 1)
            ok, _, c2 = await banco.div_registrar_publicacao(rasc, OWNER, LINK_YT, "youtube", "abcdefghijk", T0 + 2, 0, rec, "", 30, ts=T0 + 2)
            await banco._exec("UPDATE div_recompensas SET valor = 99, meta_views = 99999, nome = 'Mudou' WHERE id = ?", (rec,))
            depois = await banco.div_campanha(int(c2["id"]))
            invalida = await banco.div_registrar_publicacao(rasc, OWNER, LINK_YT, "youtube", "x", T0, 0, 12345, "", 30, ts=T0)
            return camp, c2, depois, invalida[:2]
        finally:
            await banco.fechar()

    sem_recompensa, c2, depois, invalida = rodar(cenario)
    assert sem_recompensa["estado_recompensa"] == "nenhuma" and sem_recompensa["recompensa_id"] == 0
    assert c2["meta_views"] == 500 and c2["recompensa_valor"] == 3 and c2["recompensa_nome"] == "Meta 500"
    assert depois["meta_views"] == 500 and depois["recompensa_valor"] == 3 and depois["recompensa_nome"] == "Meta 500"  # a mudança não é retroativa
    assert invalida == (False, "ja_registrada")


def test_publicacao_com_recompensa_ao_publicar_ja_espera_a_decisao(tmp_path):
    async def cenario():
        banco, *_ = await montar(tmp_path)
        try:
            return (await fluxo(banco, meta=0))[1]
        finally:
            await banco.fechar()

    camp = rodar(cenario)
    assert camp["estado"] == "aguardando_recompensa" and camp["estado_recompensa"] == "aguardando_aprovacao" and camp["meta_atingida_em"] > 0


def test_meta_atingida_no_prazo_avisa_uma_vez_so(tmp_path):
    async def cenario():
        banco, cog, guild, grav, bot = await montar(tmp_path)
        try:
            await banco.div_semear(G)
            rec = await banco.div_recompensa_criar(G, "Mil", 1000, 7)
            sid, _ = await fluxo(banco, recompensa=False)
            rasc = await banco.div_rascunho_salvar(G, A, "ana", {"plataforma": "youtube", "autoria": "propria", "legenda": "x"}, ts=T0)
            await banco.div_enviar(rasc, A, "v.mp4", 1, "", "", 9, 9, ts=T0)
            await banco.div_decidir_sub(rasc, "aprovada", OWNER, ts=T0 + 1)
            _, _, camp = await banco.div_registrar_publicacao(rasc, OWNER, "https://www.youtube.com/shorts/zzzzzzzzzzz", "youtube", "zzzzzzzzzzz", T0, 0, rec, "", 30, ts=T0)
            cid = int(camp["id"])
            r1 = await banco.div_registrar_metrica(cid, 400, "manual", "print", OWNER, ts=T0 + 100)
            r2 = await banco.div_registrar_metrica(cid, 1200, "api", "", 0, ts=T0 + 200)   # bateu a meta
            r3 = await banco.div_registrar_metrica(cid, 1500, "api", "", 0, ts=T0 + 300)   # já mudou de estado: não repete
            antes_do_aviso = len(grav.aprovadores)
            c = await banco.div_campanha(cid)
            a = await cog.notificar_meta(c)
            b = await cog.notificar_meta(c)  # dois caminhos ao mesmo tempo não duplicam
            return r1, r2, r3, c, a, b, len(grav.aprovadores) - antes_do_aviso, grav.dms
        finally:
            await banco.fechar()

    r1, r2, r3, c, a, b, avisos, dms = rodar(cenario)
    assert not r1["meta_atingida"] and r2["meta_atingida"] and not r3["meta_atingida"]
    assert c["estado"] == "aguardando_recompensa" and c["estado_recompensa"] == "aguardando_aprovacao" and c["views_max"] == 1500
    assert a is True and b is False and avisos == 1 and any("bateu a meta" in t for _, t in dms)


def test_meta_fora_do_prazo_nao_vale_e_expira_com_historico(tmp_path):
    async def cenario():
        banco, cog, guild, grav, bot = await montar(tmp_path)
        try:
            await banco.div_semear(G)
            rec = await banco.div_recompensa_criar(G, "Mil", 1000, 7)
            rasc = await banco.div_rascunho_salvar(G, A, "ana", {"plataforma": "youtube", "autoria": "propria", "legenda": "x"}, ts=T0)
            await banco.div_enviar(rasc, A, "v.mp4", 1, "", "", 9, 9, ts=T0)
            await banco.div_decidir_sub(rasc, "aprovada", OWNER, ts=T0 + 1)
            _, _, camp = await banco.div_registrar_publicacao(rasc, OWNER, "https://www.youtube.com/shorts/zzzzzzzzzzz", "youtube", "zzzzzzzzzzz", T0, 0, rec, "", 30, ts=T0)
            cid = int(camp["id"])
            await banco.div_registrar_metrica(cid, 300, "manual", "print", OWNER, ts=T0 + 5 * DIA)
            antes = await banco.div_expirar_vencidas(T0 + 29 * DIA)
            expiradas = await banco.div_expirar_vencidas(T0 + 30 * DIA)
            de_novo = await banco.div_expirar_vencidas(T0 + 31 * DIA)
            tarde = await banco.div_registrar_metrica(cid, 5000, "manual", "print tardio", OWNER, ts=T0 + 31 * DIA)  # depois do fim: guarda, não premia
            c = await banco.div_campanha(cid)
            historico = await banco.div_metricas_da_campanha(cid)
            # reavaliação do dono, com evidência de que o número era do prazo
            reav = await banco.div_registrar_metrica(cid, 1500, "manual", "print do Studio mostrando 1500 no dia 20", OWNER, ts=T0 + 32 * DIA, reavaliar=True)
            await cog.rodada(T0 + 32 * DIA)
            return antes, expiradas, de_novo, tarde, c, historico, reav, await banco.div_campanha(cid), grav.dms
        finally:
            await banco.fechar()

    antes, expiradas, de_novo, tarde, c, historico, reav, final, dms = rodar(cenario)
    assert antes == [] and len(expiradas) == 1 and de_novo == []
    assert tarde["meta_atingida"] is False and tarde["no_prazo"] is False
    assert c["estado"] == "expirada" and c["estado_recompensa"] == "nenhuma" and c["views_max"] == 5000
    assert len(historico) == 2  # o histórico fica (nada é apagado)
    assert reav["meta_atingida"] and final["estado"] == "aguardando_recompensa" and final["estado_recompensa"] == "aguardando_aprovacao"
    assert sum("terminou sem chegar à meta" in t for _, t in dms) == 0  # reavaliada antes do aviso: ninguém recebe "expirou" por engano


def test_expiracao_avisa_a_pessoa_uma_vez(tmp_path):
    async def cenario():
        banco, cog, guild, grav, bot = await montar(tmp_path)
        try:
            await banco.div_semear(G)
            rec = await banco.div_recompensa_criar(G, "Mil", 1000, 7)
            rasc = await banco.div_rascunho_salvar(G, A, "ana", {"plataforma": "youtube", "autoria": "propria", "legenda": "x"}, ts=T0)
            await banco.div_enviar(rasc, A, "v.mp4", 1, "", "", 9, 9, ts=T0)
            await banco.div_decidir_sub(rasc, "aprovada", OWNER, ts=T0 + 1)
            await banco.div_registrar_publicacao(rasc, OWNER, "https://www.youtube.com/shorts/zzzzzzzzzzz", "youtube", "zzzzzzzzzzz", T0, 0, rec, "", 30, ts=T0)
            r1 = await cog.rodada(T0 + 31 * DIA)
            r2 = await cog.rodada(T0 + 32 * DIA)
            return r1, r2, [t for _, t in grav.dms if "terminou sem chegar" in t]
        finally:
            await banco.fechar()

    r1, r2, avisos = rodar(cenario)
    assert r1["expiradas"] == 1 and r2["expiradas"] == 0 and len(avisos) == 1  # expira e avisa a pessoa UMA vez, mesmo com duas rodadas


def test_metricas_indisponiveis_nao_inventam_numero(tmp_path):
    async def cenario():
        banco, cog, guild, grav, bot = await montar(tmp_path)
        try:
            sid, camp = await fluxo(banco, recompensa=True, meta=500)
            cid = int(camp["id"])

            class Quebrado:
                async def consultar(self, ids):
                    raise MetricaIndisponivel("cota_ou_chave")

                async def fechar(self):
                    pass

            cog.provedores = {"youtube": Quebrado()}  # type: ignore[assignment]
            r = await cog.rodada(T0 + DIA)
            c = await banco.div_campanha(cid)
            sem_provedor = Divulgacao(bot)  # TikTok/Instagram: sem consulta oficial, nada de número inventado
            sem_provedor._enviar_aprovadores, sem_provedor._dm = cog._enviar_aprovadores, cog._dm
            r2 = await sem_provedor.rodada(T0 + 2 * DIA)
            embed = embed_campanha_usuario(await banco.div_campanha(cid), T0 + 2 * DIA)
            return r, c, r2, await banco.div_campanha(cid), embed
        finally:
            await banco.fechar()

    r, c, r2, depois, embed = rodar(cenario)
    assert r["falhas"] == 1 and r["consultadas"] == 0 and r2["consultadas"] == 0
    assert c["views_atuais"] == 0 and c["metrica_em"] == 0 and c["metrica_origem"] == "" and c["ultima_verificacao"] == T0 + DIA  # tentou, não leu nada
    assert depois["views_atuais"] == 0 and depois["estado"] == "em_andamento"
    campos = {f.name: f.value for f in embed.fields}
    assert campos["Visualizações"] == T.MEUS_NUNCA_VERIFICADO and campos["Última atualização"] == T.MEUS_NUNCA_VERIFICADO


def test_consulta_oficial_registra_a_origem_e_detecta_a_meta(tmp_path):
    async def cenario():
        banco, cog, guild, grav, bot = await montar(tmp_path)
        try:
            sid, camp = await fluxo(banco, recompensa=True, meta=500)
            cid = int(camp["id"])
            pedidos = []

            class Falso:
                async def consultar(self, ids):
                    pedidos.append(list(ids))
                    return {"abcdefghijk": 740}

                async def fechar(self):
                    pass

            cog.provedores = {"youtube": Falso()}  # type: ignore[assignment]
            r1 = await cog.rodada(T0 + DIA)
            r2 = await cog.rodada(T0 + DIA + 60)  # logo depois: o intervalo (6 h) ainda não passou: não consulta de novo
            c = await banco.div_campanha(cid)
            return r1, r2, c, pedidos, await banco.div_metricas_da_campanha(cid), len(grav.aprovadores)
        finally:
            await banco.fechar()

    r1, r2, c, pedidos, historico, avisos = rodar(cenario)
    assert r1["consultadas"] == 1 and r2["consultadas"] == 0 and pedidos == [["abcdefghijk"]]
    assert c["views_atuais"] == 740 and c["metrica_origem"] == "api" and c["estado"] == "aguardando_recompensa" and historico[0]["origem"] == "api"
    assert avisos >= 1


# ================================================================== recompensa
def test_recompensa_so_apos_aprovacao_entrega_e_sem_duplicar(tmp_path):
    async def cenario():
        banco, cog, guild, grav, bot = await montar(tmp_path)
        try:
            sid, camp = await fluxo(banco, meta=0)  # recompensa "ao publicar"
            cid = int(camp["id"])
            sem_motivo = await banco.div_decidir_recompensa(cid, False, OWNER, "")
            # cliques repetidos e dois aprovadores ao mesmo tempo: só um concede
            rs = await asyncio.gather(*[banco.div_decidir_recompensa(cid, True, OWNER, "", ts=T0 + 500, agora_ms=(T0 + 500) * 1000) for _ in range(5)])
            aprovada = [r for r in rs if r["ok"]]
            duplicadas = [r["erro"] for r in rs if not r["ok"]]
            antes_da_entrega = await banco.div_campanha(cid)
            conc = await banco.div_concessao(cid)
            ok, detalhe = await cog.entregar(antes_da_entrega, conc)
            depois = await banco.div_campanha(cid)
            de_novo = await banco.div_concessao_aplicada(cid)
            recusa_tardia = await banco.div_decidir_recompensa(cid, False, OWNER, "tarde demais")
            membro = guild.get_member(A)
            selo = await banco.mc_kitsune_de(G, A)
            total = (await banco._um("SELECT COUNT(*) AS n FROM div_concessoes"))["n"]
            return sem_motivo, aprovada, duplicadas, antes_da_entrega, conc, ok, depois, de_novo, recusa_tardia, membro.roles, selo, total, grav.dms
        finally:
            await banco.fechar()

    sem_motivo, aprovada, duplicadas, antes, conc, ok, depois, de_novo, tardia, cargos, selo, total, dms = rodar(cenario)
    assert sem_motivo["erro"] == "falta_motivo"
    assert len(aprovada) == 1 and set(duplicadas) == {"estado_invalido"} and total == 1
    assert antes["estado"] == "aguardando_recompensa" and antes["estado_recompensa"] == "aprovada"  # aprovada NÃO é premiada ainda
    assert conc["valor"] == 7 and conc["aprovado_por"] == OWNER and conc["kitsune_ate"] == (T0 + 500) * 1000 + 7 * R.DIA_MS
    assert ok and depois["estado"] == "premiada" and depois["estado_recompensa"] == "entregue" and de_novo is False
    assert tardia["erro"] == "estado_invalido" and len(cargos) == 1
    assert selo["ativo"] == 1 and selo["ate"] == conc["kitsune_ate"] and any("Recompensa confirmada" in t for _, t in dms)


def test_recompensa_tambem_da_a_tag_de_influencer_quando_configurada(tmp_path):
    async def cenario():
        banco, cog, guild, grav, bot = await montar(tmp_path)
        try:
            tag = SimpleNamespace(id=777)
            antigo = guild.get_role
            guild.get_role = lambda rid: tag if rid == 777 else antigo(rid)
            _, c1 = await fluxo(banco, meta=0)
            await banco.div_decidir_recompensa(int(c1["id"]), True, OWNER)
            await cog.entregar(await banco.div_campanha(int(c1["id"])), await banco.div_concessao(int(c1["id"])))
            sem_tag = list(guild.get_member(A).roles)
            await banco.set_config(G, "cargo_influencer_divulgacao", "777")
            _, c2 = await fluxo(banco, user=B, meta=0, ts=T0 + 1000)
            await banco.div_decidir_recompensa(int(c2["id"]), True, OWNER)
            await cog.entregar(await banco.div_campanha(int(c2["id"])), await banco.div_concessao(int(c2["id"])))
            return sem_tag, list(guild.get_member(B).roles), tag, grav.dms
        finally:
            await banco.fechar()

    sem_tag, com_tag, tag, dms = rodar(cenario)
    assert tag not in sem_tag and tag in com_tag and any("influencer" in t for _, t in dms)


def test_entrega_que_falha_fica_aprovada_e_pode_tentar_de_novo(tmp_path):
    async def cenario():
        banco, cog, guild, grav, bot = await montar(tmp_path)
        try:
            _, camp = await fluxo(banco, meta=0)
            cid = int(camp["id"])
            await banco.div_decidir_recompensa(cid, True, OWNER)
            membro = guild.get_member(A)

            async def quebra(cargo, reason=None):
                raise RuntimeError("Discord fora do ar")

            membro.add_roles = quebra
            conc = await banco.div_concessao(cid)
            ok1, detalhe = await cog.entregar(await banco.div_campanha(cid), conc)
            pendentes = await banco.div_concessoes_a_entregar(G)
            estado1 = (await banco.div_campanha(cid))["estado"]
            membro.add_roles = Membro.add_roles.__get__(membro)
            ok2, _ = await cog.entregar(await banco.div_campanha(cid), conc)
            return ok1, detalhe, len(pendentes), estado1, ok2, await banco.div_campanha(cid), await banco.div_concessoes_a_entregar(G)
        finally:
            await banco.fechar()

    ok1, detalhe, pend, estado1, ok2, depois, pend_depois = rodar(cenario)
    assert ok1 is False and detalhe == "RuntimeError" and pend == 1 and estado1 == "aguardando_recompensa"
    assert ok2 is True and depois["estado"] == "premiada" and pend_depois == []


def test_recompensa_recusada_com_motivo_e_suspensao(tmp_path):
    async def cenario():
        banco, *_ = await montar(tmp_path)
        try:
            _, c1 = await fluxo(banco, meta=0)
            r = await banco.div_decidir_recompensa(int(c1["id"]), False, OWNER, "views compradas")
            ok_susp, _ = await banco.div_suspender(int(c1["id"]), OWNER, "x")  # já decidida: não suspende
            _, c2 = await fluxo(banco, user=B, meta=0, ts=T0 + 1000)
            s, _ = await banco.div_suspender(int(c2["id"]), OWNER, "suspeita de visualização artificial")
            bloqueada = await banco.div_decidir_recompensa(int(c2["id"]), True, OWNER)  # suspensa: não concede
            ok, erro, novo = await banco.div_retomar(int(c2["id"]), OWNER, ts=T0 + 2000)
            return r, ok_susp, s, bloqueada["erro"], (ok, novo), await banco.div_campanha(int(c1["id"]))
        finally:
            await banco.fechar()

    r, ok_susp, s, bloqueada, retomada, c1 = rodar(cenario)
    assert r["ok"] and c1["estado"] == "meta_atingida" and c1["estado_recompensa"] == "recusada" and ok_susp is False
    assert s is True and bloqueada == "estado_invalido" and retomada == (True, "aguardando_recompensa")


def test_kitsune_ganho_soma_com_o_que_a_pessoa_ja_tem(tmp_path):
    async def cenario():
        banco, *_ = await montar(tmp_path)
        try:
            agora_ms = (T0 + 500) * 1000
            await banco.mc_kitsune_registrar(G, A, True, agora_ms + 10 * R.DIA_MS)  # já tem 10 dias
            _, c1 = await fluxo(banco, meta=0, ts=T0)
            r1 = await banco.div_decidir_recompensa(int(c1["id"]), True, OWNER, ts=T0 + 500, agora_ms=agora_ms)
            _, c2 = await fluxo(banco, meta=0, ts=T0 + 1000)  # um segundo vídeo premiado
            r2 = await banco.div_decidir_recompensa(int(c2["id"]), True, OWNER, ts=T0 + 600, agora_ms=agora_ms)
            # e uma compra por PIX depois também soma em cima dos prêmios
            pg = await banco.pg_criar(G, A, "kitsune", 1500, "REF", T0 + 99999, meses=1)
            pago = await banco.pg_marcar_pago(pg, 30, agora_ms)
            return agora_ms, r1["concessao"], r2["concessao"], pago
        finally:
            await banco.fechar()

    agora_ms, c1, c2, pago = rodar(cenario)
    assert c1["kitsune_ate"] == agora_ms + 17 * R.DIA_MS and c2["kitsune_ate"] == c1["kitsune_ate"] + 7 * R.DIA_MS
    assert pago["kitsune_ate"] == c2["kitsune_ate"] + 30 * R.DIA_MS


def test_sync_do_jogo_entrega_o_kitsune_da_divulgacao_uma_vez(tmp_path):
    async def cenario():
        os.environ["MC_BRIDGE_TOKEN"] = TOKEN
        os.environ.pop("MC_GUILD_ID", None)
        from cogs_minecraft.ponte import Ponte

        banco, cog, guild, grav, bot = await montar(tmp_path)
        bot.get_cog = lambda nome: None
        ponte = Ponte(bot)  # type: ignore[arg-type]
        mensagens = []

        async def canal_mc(_gid, _chave):
            return SimpleNamespace(send=lambda *a, **k: asyncio.sleep(0))

        ponte.canal_mc = canal_mc  # type: ignore[method-assign]
        cliente = TestClient(TestServer(ponte.criar_app()))
        await cliente.start_server()
        try:
            r = await cliente.post("/mc/vinculo", json={"id": "mc-1", "nome": "Raposa"}, headers=AUTH)
            await banco.mc_vincular(G, A, (await r.json())["codigo"])
            _, camp = await fluxo(banco, meta=0)
            await banco.div_decidir_recompensa(int(camp["id"]), True, OWNER, ts=int(__import__("time").time()), agora_ms=int(__import__("time").time() * 1000))
            conc = await banco.div_concessao(int(camp["id"]))
            sync = lambda chave, extra=None: cliente.post(  # noqa: E731
                "/mc/sync", json={"id": "mc-1", "nome": "Raposa", "chave": chave, "caudas": 0, "xp": 0, "kitsune": {"ativo": False, "ate": 0}, **(extra or {})}, headers=AUTH)
            r1 = await (await sync("d1")).json()
            r2 = await (await sync("d2")).json()  # o jogo não confirmou: manda de novo
            id_jogo = r1["kitsune_conceder"][0]["id"]
            r3 = await (await sync("d3", {"kitsune_ok": [id_jogo]})).json()
            r4 = await (await sync("d4")).json()
            alheio = await (await sync("d5", {"kitsune_ok": [R.ID_JOGO_BASE + 99999, 5]})).json()  # ids de outra pessoa não confirmam nada
            return r1, r2, r3, r4, alheio, conc, await banco._um("SELECT jogo_ok FROM div_concessoes WHERE id = ?", (conc["id"],))
        finally:
            await cliente.close()
            await banco.fechar()

    r1, r2, r3, r4, alheio, conc, linha = rodar(cenario)
    assert r1["kitsune_conceder"] == [{"id": R.ID_JOGO_BASE + conc["id"], "ate": conc["kitsune_ate"]}] and r1["kitsune_conceder"] == r2["kitsune_conceder"]
    assert "kitsune_conceder" not in r3 and linha["jogo_ok"] == 1 and "kitsune_conceder" not in r4 and alheio["ok"]


# ================================================================== privacidade e permissões
def test_cada_pessoa_so_ve_as_proprias_campanhas(tmp_path):
    async def cenario():
        banco, cog, guild, grav, bot = await montar(tmp_path)
        try:
            await fluxo(banco, user=A, meta=500)
            await fluxo(banco, user=B, meta=500, ts=T0 + 5000)
            await banco.div_rascunho_salvar(G, B, "bia", {"plataforma": "tiktok", "autoria": "propria", "legenda": "x"}, ts=T0)
            camp_a = await banco.div_campanhas_do_usuario(G, A)
            camp_b = await banco.div_campanhas_do_usuario(G, B)
            nenhuma = await banco.div_campanhas_do_usuario(G, 123)
            ia = Interacao(A, guild)
            await cog.mostrar_meus(ia)
            ib = Interacao(B, guild)
            await cog.mostrar_meus(ib)
            vazio = Interacao(777, guild)
            await cog.mostrar_meus(vazio)
            view_a = ia.response.itens[0]["view"]
            # a lista é do dono: outra pessoa não consegue usar os botões
            intruso = Interacao(B, guild)
            ok_intruso = await view_a.interaction_check(intruso)
            return camp_a, camp_b, nenhuma, view_a, ia, ib, vazio, ok_intruso, await banco.div_subs_do_usuario(G, A)
        finally:
            await banco.fechar()

    camp_a, camp_b, nenhuma, view_a, ia, ib, vazio, ok_intruso, subs_a = rodar(cenario)
    assert {c["user_id"] for c in camp_a} == {A} and {c["user_id"] for c in camp_b} == {B} and nenhuma == []
    assert isinstance(view_a, MeusView) and len(view_a.embeds) == 1 and T.VIDEOS_VAZIO in vazio.textos() and ok_intruso is False
    assert "Campanha #1" in view_a.embeds[0].title and subs_a and all(s["user_id"] == A for s in subs_a)


def test_progresso_nunca_passa_de_100_na_interface():
    c = {"id": 1, "plataforma": "tiktok", "url": "https://www.tiktok.com/@a/video/12345678", "views_atuais": 5000, "meta_views": 1000, "metrica_em": T0, "metrica_origem": "manual",
         "fim": T0 + 3 * DIA, "estado": "aguardando_recompensa", "recompensa_tipo": "kitsune_dias", "recompensa_valor": 7, "estado_recompensa": "aguardando_aprovacao"}
    e = embed_campanha_usuario(c, T0)
    campos = {f.name: f.value for f in e.fields}
    assert "100%" in campos["Visualizações"] and "5.000 de 1.000" in campos["Visualizações"] and "registrada à mão" in campos["Última atualização"]
    assert "3 dia" in campos["Dias restantes"] and "7 dias de Kitsune" in campos["Recompensa"] and campos["Estado da recompensa"] == "Aguardando aprovação"


def test_so_aprovadores_aprovam_e_veem_os_pedidos(tmp_path, monkeypatch):
    async def cenario():
        banco, cog, guild, grav, bot = await montar(tmp_path)
        try:
            monkeypatch.setattr(config, "DIVULGACAO_APROVADORES", (LUIZ,))
            await banco.set_config(G, "div_aprovadores", f"{LUIZ}")
            donos = await cog.aprovadores(G)
            flags = {u: await cog.eh_aprovador(G, u) for u in (OWNER, LUIZ, ADM_COMUM, A, 0)}
            # o comando da equipe barra quem não aprova (mesmo que tenha cargo de Administrador no Discord)
            pred = Divulgacao.cmd_painel.checks[0]
            barrados = []
            for uid in (ADM_COMUM, A):
                i = Interacao(uid, guild)
                i.client = bot
                bot.get_cog = lambda n: cog
                try:
                    await pred(i)
                except SoAprovador:
                    barrados.append(uid)
            i = Interacao(LUIZ, guild)
            i.client = bot
            permitido = await pred(i)
            # botões de decisão: quem não é aprovador não decide nada
            sid = await banco.div_rascunho_salvar(G, A, "ana", {"plataforma": "youtube", "autoria": "propria", "legenda": "x"}, ts=T0)
            await banco.div_enviar(sid, A, "v.mp4", 1, "", "", 9, 9, ts=T0)
            intruso = Interacao(ADM_COMUM, guild)
            await cog.clicou_pedido(intruso, sid, "aprovar")
            intruso2 = Interacao(A, guild)  # nem o próprio autor aprova o pedido dele
            await cog.decidir(intruso2, sid, "aprovada", "")
            _, camp = await fluxo(banco, meta=0, ts=T0 + 5000)
            rec = Interacao(ADM_COMUM, guild)
            await cog.decidir_recompensa(rec, int(camp["id"]), True, "")
            pub = Interacao(A, guild)
            await cog.registrar_publicacao(pub, sid, LINK_YT, "", "", "", None)
            return donos, flags, barrados, permitido, intruso.textos(), intruso2.textos(), rec.textos(), pub.textos(), await banco.div_sub(sid), await banco.div_campanha(int(camp["id"]))
        finally:
            await banco.fechar()

    donos, flags, barrados, permitido, t1, t2, t3, t4, sub, camp = rodar(cenario)
    assert set(donos) == {OWNER, LUIZ} and flags == {OWNER: True, LUIZ: True, ADM_COMUM: False, A: False, 0: False}
    assert barrados == [ADM_COMUM, A] and permitido is True
    assert T.SO_APROVADOR in t1 and T.SO_APROVADOR in t2 and T.SO_APROVADOR in t3 and T.SO_APROVADOR in t4
    assert sub["estado"] == "aguardando_analise" and camp["estado_recompensa"] == "aguardando_aprovacao"  # nada mudou


def test_ninguem_altera_estado_nem_meta_pelo_botao_de_participante(tmp_path):
    """O participante só tem 4 botões e a lista dele: nenhum caminho dele escreve em campanha, meta, métrica ou recompensa."""
    async def cenario():
        banco, cog, guild, grav, bot = await montar(tmp_path)
        try:
            _, camp = await fluxo(banco, meta=500)
            antes = dict(await banco.div_campanha(int(camp["id"])))
            for acao in ("aprovar", "recusar", "alterar"):
                await cog.clicou_pedido(Interacao(A, guild), 1, acao)
            for acao in ("aprovar", "recusar", "entregar"):
                await cog.clicou_recompensa(Interacao(A, guild), int(camp["id"]), acao)
            await cog.clicou_publicar(Interacao(A, guild), 1)
            return antes, dict(await banco.div_campanha(int(camp["id"])))
        finally:
            await banco.fechar()

    antes, depois = rodar(cenario)
    assert antes == depois


# ================================================================== reinício e painel
def test_reiniciar_o_bot_no_meio_da_campanha_nao_perde_nada(tmp_path):
    async def cenario():
        banco, cog, guild, grav, bot = await montar(tmp_path)
        _, camp = await fluxo(banco, meta=500)
        cid = int(camp["id"])
        await banco.div_registrar_metrica(cid, 120, "manual", "print", OWNER, ts=T0 + DIA)
        await banco.fechar()  # o bot cai
        banco2, cog2, *_ = await montar(tmp_path)  # volta: mesmo arquivo, nada em memória
        try:
            c = await banco2.div_campanha(cid)
            ativas = await banco2.div_campanhas_por_estado(G, ("em_andamento",))
            r = await cog2.rodada(T0 + 31 * DIA)  # o prazo é calculado pelas datas gravadas, não por temporizador
            return c, len(ativas), r, await banco2.div_campanha(cid), len(await banco2.div_metricas_da_campanha(cid))
        finally:
            await banco2.fechar()

    c, n_ativas, r, depois, n_metricas = rodar(cenario)
    assert c["views_max"] == 120 and c["estado"] == "em_andamento" and n_ativas == 1
    assert r["expiradas"] == 1 and depois["estado"] == "expirada" and depois["fim"] == c["fim"] and n_metricas == 1


def test_painel_nao_duplica_e_se_recria_quando_apagado(tmp_path):
    async def cenario():
        canal = CanalFalso()
        banco, cog, guild, grav, bot = await montar(tmp_path, canal=canal)
        await banco.set_config(G, "canal_divulgacao", "777")
        try:
            r1 = await cog.garantir_painel(guild)
            r2 = await cog.garantir_painel(guild)  # reinício do bot: nada de novo
            r3 = await cog.garantir_painel(guild)
            publicadas = canal.enviadas
            # apagaram a mensagem: recria uma só vez
            canal.msgs[r1[0].id].apagada = True
            r4 = await cog.garantir_painel(guild)
            r5 = await cog.garantir_painel(guild)
            # conteúdo desatualizado (o hash guardado é de outra versão): edita a mesma mensagem, sem mandar outra
            await banco.set_config(G, "div_painel_hash", "velho")
            antes = canal.enviadas
            r6 = await cog.garantir_painel(guild)
            # a view do painel tem os 4 botões fixos
            view = r1[0]
            return [r1[1], r2[1], r3[1], r4[1], r5[1], r6[1]], publicadas, canal.enviadas, antes, canal.msgs[r6[0].id].edicoes
        finally:
            await banco.fechar()

    situacoes, publicadas, total, antes, edicoes = rodar(cenario)
    assert situacoes == ["criado", "ok", "ok", "criado", "ok", "atualizado"]
    assert publicadas == 1 and total == 2 and antes == 2 and edicoes >= 1  # só 2 mensagens em toda a vida (a original e a recriada)


def test_painel_sem_canal_e_painel_e_embeds_do_painel(tmp_path):
    async def cenario():
        banco, cog, guild, grav, bot = await montar(tmp_path)  # o canal padrão não está no servidor de teste
        try:
            return await cog.garantir_painel(guild)
        finally:
            await banco.fechar()

    assert rodar(cenario) == (None, "sem_canal")
    e = embed_painel(30)
    assert "VULPUS" in e.description and "link" in e.description and e.fields and "Cargos de Criador" in e.fields[0].name  # painel das publicações por link
    r = [{"nome": "Vídeo aprovado e publicado", "meta_views": 0, "tipo": "kitsune_dias", "valor": 7}, {"nome": "Mil", "meta_views": 1000, "tipo": "kitsune_dias", "valor": 14}]
    ep = embed_premios(r, 30, {"previstas": 1, "aguardando": 0, "entregues": 2})
    assert "7 dias de Kitsune" in ep.description and "1.000" in ep.description and "2 entregue" in ep.description
    assert embed_premios([], 30).description == T.PREMIOS_SEM  # não promete o que não está configurado


def test_regras_sao_configuraveis_sem_mexer_no_codigo(tmp_path):
    async def cenario():
        banco, cog, guild, grav, bot = await montar(tmp_path)
        try:
            padrao = Interacao(A, guild)
            await cog.mostrar_regras(padrao)
            i = Interacao(LUIZ, guild)
            await cog.regras_salvas(i, "Regra nova: só vídeos de {dias} dias.")  # LUIZ não é aprovador aqui
            owner = Interacao(OWNER, guild)
            await cog.regras_salvas(owner, "Regra nova: só vídeos de {dias} dias.")
            nova = Interacao(A, guild)
            await cog.mostrar_regras(nova)
            volta = Interacao(OWNER, guild)
            await cog.regras_salvas(volta, "")
            return padrao.response.itens[0]["embed"], i.textos(), nova.response.itens[0]["embed"], volta.textos(), await banco.get_config(G, "div_regras")
        finally:
            await banco.fechar()

    padrao, negado, nova, volta, guardada = rodar(cenario)
    assert "VULPUS" in padrao.description and "Cargos de Criador" in padrao.description and "5 min" in padrao.description and T.SO_APROVADOR in negado
    assert nova.description == "Regra nova: só vídeos de 30 dias." and T.CMD_REGRAS_PADRAO_OK in volta and guardada is None


# ================================================================== falhas de rede e integração
def test_youtube_oficial_com_servidor_de_mentira(tmp_path, monkeypatch):
    async def cenario():
        chamadas = []

        async def videos(request):
            chamadas.append(dict(request.query))
            modo = request.app["modo"]
            if modo == "cota":
                return web.json_response({"error": {"code": 403}}, status=403)
            if modo == "erro":
                return web.Response(status=500)
            if modo == "lixo":
                return web.Response(text="não é json", content_type="text/plain")
            ids = request.query["id"].split(",")
            itens = [{"id": i, "statistics": {"viewCount": str(1000 + n)}} for n, i in enumerate(ids) if i not in ("privado00000", "semcontagem1")]
            itens.append({"id": "semcontagem1", "statistics": {}})
            return web.json_response({"items": itens})

        app = web.Application()
        app["modo"] = "ok"
        app.router.add_get("/videos", videos)
        servidor = TestServer(app)
        await servidor.start_server()
        monkeypatch.setattr("utils.metricas.URL_YOUTUBE", str(servidor.make_url("/videos")))
        prov = YouTubeShorts("CHAVE-SECRETA-123")
        try:
            ids = [f"v{n:010d}" for n in range(120)] + ["privado00000", "semcontagem1"]
            ok = await prov.consultar(ids)
            lotes = [len(c["id"].split(",")) for c in chamadas]
            erros = {}
            for modo in ("cota", "erro", "lixo"):
                app["modo"] = modo
                try:
                    await prov.consultar(["v0000000001"])
                except MetricaIndisponivel as e:
                    erros[modo] = str(e)
            sem_chave = YouTubeShorts("")
            try:
                await sem_chave.consultar(["x"])
                sem = None
            except MetricaIndisponivel as e:
                sem = str(e)
            return ok, lotes, erros, sem, chamadas[0]
        finally:
            await prov.fechar()
            await servidor.close()

    ok, lotes, erros, sem, primeira = rodar(cenario)
    assert len(ok) == 120 and "privado00000" not in ok and "semcontagem1" not in ok and lotes == [50, 50, 22]  # 1 chamada por 50 vídeos
    assert erros["cota"] == "cota_ou_chave" and erros["erro"] == "http_500" and erros["lixo"] in ("ValueError", "ContentTypeError", "JSONDecodeError")
    assert all("CHAVE-SECRETA" not in v for v in erros.values()) and sem == "sem_chave" and primeira["part"] == "statistics"


def test_sem_rede_o_provedor_falha_sem_vazar_a_chave():
    async def cenario():
        prov = YouTubeShorts("CHAVE-SECRETA-123")
        import utils.metricas as m

        antigo = m.URL_YOUTUBE
        m.URL_YOUTUBE = "http://127.0.0.1:1/videos"  # porta fechada
        try:
            await prov.consultar(["v0000000001"])
        except MetricaIndisponivel as e:
            return str(e)
        finally:
            m.URL_YOUTUBE = antigo
            await prov.fechar()

    msg = rodar(cenario)
    assert msg and "CHAVE" not in msg and "127.0.0.1" not in msg


def test_falha_ao_avisar_a_equipe_tenta_de_novo_na_proxima_rodada(tmp_path):
    async def cenario():
        banco, cog, guild, grav, bot = await montar(tmp_path)
        try:
            _, camp = await fluxo(banco, meta=0)
            cid = int(camp["id"])
            grav.falhar_aprovadores = True
            r1 = await cog.rodada(T0 + 1000)
            c1 = await banco.div_campanha(cid)
            grav.falhar_aprovadores = False
            r2 = await cog.rodada(T0 + 2000)
            r3 = await cog.rodada(T0 + 3000)
            return r1, c1["notificado_meta"], r2, r3, len(grav.aprovadores)
        finally:
            await banco.fechar()

    r1, marca1, r2, r3, enviados = rodar(cenario)
    assert r1["avisos_meta"] == 0 and marca1 == 0 and r2["avisos_meta"] == 1 and r3["avisos_meta"] == 0 and enviados == 1


# ================================================================== banco: migração e integridade
def test_migracao_e_integridade_do_historico(tmp_path):
    async def cenario():
        banco, *_ = await montar(tmp_path)
        _, camp = await fluxo(banco, meta=500)
        await banco.fechar()
        banco2 = Banco(str(tmp_path / "t.db"))  # abrir de novo não reaplica nem apaga nada
        await banco2.conectar()
        try:
            versao = (await banco2._um("SELECT MAX(versao) AS v FROM schema_versao"))["v"]
            c = await banco2.div_campanha(int(camp["id"]))
            erros = {}
            for nome, sql in (
                ("campanha_sem_pedido", "INSERT INTO div_campanhas (guild_id, user_id, submissao_id, plataforma, url, publicado_em, inicio, fim, registrado_por, criada_em) VALUES (1,1,99999,'youtube','u',1,1,2,1,1)"),
                ("estado_invalido", "UPDATE div_campanhas SET estado = 'inventado' WHERE id = 1"),
                ("plataforma_invalida", "INSERT INTO div_submissoes (guild_id, user_id, plataforma, autoria, criada_em, atualizada_em) VALUES (1,1,'kwai','propria',1,1)"),
                ("metrica_negativa", "INSERT INTO div_metricas (campanha_id, views, origem, criada_em) VALUES (1, -5, 'api', 1)"),
                ("origem_invalida", "INSERT INTO div_metricas (campanha_id, views, origem, criada_em) VALUES (1, 5, 'chute', 1)"),
                ("campanha_duplicada", "INSERT INTO div_campanhas (guild_id, user_id, submissao_id, plataforma, url, publicado_em, inicio, fim, registrado_por, criada_em) VALUES (1,1,1,'youtube','u',1,1,2,1,1)"),
            ):
                try:
                    await banco2._exec(sql)
                    erros[nome] = None
                except sqlite3.IntegrityError as e:
                    erros[nome] = type(e).__name__
            tabelas = [r["name"] for r in await banco2._todos("SELECT name FROM sqlite_master WHERE type = 'table' AND name LIKE 'div_%'")]
            return versao, c, erros, sorted(tabelas)
        finally:
            await banco2.fechar()

    versao, c, erros, tabelas = rodar(cenario)
    assert versao >= 23 and c["views_max"] == 0 and c["meta_views"] == 500
    assert all(v == "IntegrityError" for v in erros.values()), erros
    assert tabelas == ["div_auditoria", "div_campanhas", "div_concessoes", "div_metricas", "div_recompensas", "div_submissoes"]


def test_a_recompensa_inicial_e_semeada_uma_vez_e_configuravel(tmp_path):
    async def cenario():
        banco, cog, guild, grav, bot = await montar(tmp_path)
        try:
            a, b = await banco.div_semear(G), await banco.div_semear(G)
            inicial = list(await banco.div_recompensas(G))
            await banco.div_recompensa_ativar(G, int(inicial[0]["id"]), False)
            await banco.div_semear(G)  # depois de desligar a única, não ressuscita
            ativas = list(await banco.div_recompensas(G))
            nova = await banco.div_recompensa_criar(G, "Mil visualizações", 1000, 14)
            lista = [dict(r) for r in await banco.div_recompensas(G)]
            return a, b, inicial, ativas, nova, lista
        finally:
            await banco.fechar()

    a, b, inicial, ativas, nova, lista = rodar(cenario)
    assert a and b is None and len(inicial) == 1 and inicial[0]["valor"] == 7 and inicial[0]["meta_views"] == 3000 and inicial[0]["tipo"] == "kitsune_dias"
    assert ativas == [] and lista[0]["nome"] == "Mil visualizações" and lista[0]["valor"] == 14 and nova > 0


def test_o_canal_antigo_de_publicacoes_nao_recebe_mais_lembretes_nem_conta_na_fidelidade():
    """O canal virou a Central: a rotina de lembrete e a contagem de fidelidade têm de ignorá-lo."""
    import inspect

    from cogs import fidelidade, presenca

    assert str(config.CANAL_DIVULGACAO_ID) == "1555798080798851163"
    assert "CANAL_DIVULGACAO_ID" in inspect.getsource(presenca.Presenca._canal_publicacoes)
    assert "CANAL_DIVULGACAO_ID" in inspect.getsource(fidelidade.Fidelidade.on_message)


def test_comandos_serializam_dentro_dos_limites_do_discord():
    async def cenario():
        from main import Kiza

        bot = Kiza()
        await bot.load_extension("cogs.divulgacao")
        try:
            dados = [c.to_dict(bot.tree) for c in bot.tree.get_commands()]
        finally:
            await bot.close()
        return dados

    dados = rodar(cenario)
    nomes = {d["name"] for d in dados}
    assert {"divulgacao", "divulgar"} <= nomes
    div = next(d for d in dados if d["name"] == "divulgacao")
    subs = {o["name"] for o in div["options"]}
    assert {"painel", "registrar", "verificar", "campanha", "campanhas", "reavaliar", "suspender", "retomar", "entregar", "historico", "regras", "recompensa", "canal-admin", "aprovadores"} <= subs

    def limites(d):
        assert len(d.get("description", "")) <= 100 and len(d.get("options", [])) <= 25
        for o in d.get("options", []):
            limites(o)

    for d in dados:
        limites(d)


def test_changelog_novo_vale_para_a_versao_atual():
    import textos

    assert textos.CHANGELOG[0][0] == config.VERSAO  # a versão atual é sempre a mais nova do changelog
    central = next(v for v in textos.CHANGELOG if v[0] == "1.17.0")  # a Central de Divulgação continua registrada na sua versão
    assert "Divulgação" in central[1] and any("Divulgação" in t or "Kitsune" in t for t in central[2])

# ================================================================== interface (limites do Discord)
def test_formularios_menus_e_botoes_respeitam_os_limites_do_discord(tmp_path):
    """O Discord recusa rótulos de formulário com mais de 45 caracteres, título de modal com mais de 45 e mais de 5 campos: aqui nada estoura."""
    from cogs import divulgacao as d

    async def cenario():
        banco, cog, guild, grav, bot = await montar(tmp_path)
        try:
            sub = {"id": 1, "autoria": "autorizada", "usuario_plataforma": "ana", "legenda": "Legenda longa " * 50, "hashtags": "#a", "musica": "", "criador": "@x"}
            modais = [
                d.DadosModal(cog, "tiktok", "propria"), d.DadosModal(cog, "youtube", "autorizada"), d.ExtrasModal(cog, 1),
                d.MotivoModal(cog, "recusar", 1, T.ADM_MOTIVO_TITULO_RECUSAR), d.MotivoModal(cog, "rec_recusar", 1, T.ADM_MOTIVO_TITULO_REC),
                d.PublicacaoModal(cog, 1), d.ReenvioModal(cog, sub), d.RegrasModal(cog, T.REGRAS_PADRAO),
            ]
            for m in modais:
                assert len(m.title) <= 45 and 1 <= len(m.children) <= 5, m.title
                for c in m.children:
                    assert len(c.label) <= 45 and len(c.placeholder or "") <= 100, c.label
                    assert c.default is None or len(c.default) <= c.max_length, c.label
            escolhas = d.EscolhasView(cog, A)
            assert [o.value for o in escolhas.sel_plataforma.options] == ["tiktok", "instagram", "youtube"] and escolhas.botao.disabled
            await escolhas._escolheu_plataforma(_com_valores(escolhas.sel_plataforma, "tiktok"))
            assert escolhas.botao.disabled  # falta a autoria
            await escolhas._escolheu_autoria(_com_valores(escolhas.sel_autoria, "propria"))
            assert not escolhas.botao.disabled
            painel = d.PainelView(cog)
            ids = sorted(i.custom_id for i in painel.children)
            assert ids == ["kiza:div:painel:cargos", "kiza:div:painel:link", "kiza:div:painel:meus", "kiza:div:painel:regras"]
            assert all(len(i.label) <= 80 for i in painel.children) and painel.timeout is None
            for estado in ("aguardando_analise", "aprovada", "recusada"):
                v = d.view_pedido(1, estado)
                assert len(v.children) == (3 if estado == "aguardando_analise" else 0)
            assert len(d.view_recompensa(1, "aguardando_aprovacao").children) == 2 and len(d.view_recompensa(1, "aprovada").children) == 1
            assert len(d.view_recompensa(1, "entregue").children) == 0 and len(d.view_publicar(1).children) == 1
            # os ids dos botões dinâmicos batem com o modelo que o bot registra (senão o botão para de funcionar depois de reiniciar)
            casos = [(d.BotaoAdmin, "kiza:div:adm:aprovar:12"), (d.BotaoPublicar, "kiza:div:pub:12"), (d.BotaoRecompensa, "kiza:div:rec:entregar:12"), (d.BotaoReenviar, "kiza:div:reenviar:12")]
            for classe, custom_id in casos:
                assert classe.__discord_ui_compiled_template__.fullmatch(custom_id), custom_id
            assert not d.BotaoAdmin.__discord_ui_compiled_template__.fullmatch("kiza:div:adm:hackear:1")
            assert len(d.BotaoAdmin(1, "aprovar", "x" * 80).item.label) <= 80
            return True
        finally:
            await banco.fechar()

    assert rodar(cenario)


def _com_valores(select, valor):
    select._values = [valor]  # o Discord preenche isto quando a pessoa escolhe
    interacao = Interacao(A)
    return interacao
