"""Publicações por link: achar o link de vídeo, conferir se fala da VULPUS, baixar e compartilhar (yt-dlp falso, Discord falso)."""
import asyncio
import types
from pathlib import Path

import config
import textos
from cogs import publicacao_video as cog_mod
from utils import criadores as cr
from utils import publicacao_video as pv

G, CANAL = 1, 555


# ------------------------------------------------------------------ partes puras
def test_acha_so_link_de_site_de_video_e_limpa_a_pontuacao():
    assert pv.achar_link("olha meu video https://www.tiktok.com/@a/video/1.") == "https://www.tiktok.com/@a/video/1"
    assert pv.achar_link("https://youtu.be/abc123?t=5, curtam") == "https://youtu.be/abc123?t=5"
    assert pv.achar_link("https://m.youtube.com/watch?v=x") == "https://m.youtube.com/watch?v=x"
    assert pv.achar_link("https://exemplo.com/video.mp4") is None
    assert pv.achar_link("http://127.0.0.1/youtube.com") is None  # nunca endereço interno
    assert pv.achar_link("https://youtube.com.evil.io/x") is None  # o domínio tem que terminar no site de verdade
    assert pv.achar_link("sem link") is None


def test_cita_vulpus_ignora_acento_caixa_e_hashtag():
    assert pv.cita_vulpus("Meu dia na VULPUS")
    assert pv.cita_vulpus("", "olha #vulpusmc que massa")
    assert pv.cita_vulpus("Vúlpus")  # sem acento no nome real, mas a normalização aceita
    assert not pv.cita_vulpus("Minecraft survival", "", None)


def test_legenda_vira_so_a_fala():
    vtt = "WEBVTT\nKind: captions\n\n00:00:01.000 --> 00:00:03.000\nbem-vindos à <c>VULPUS</c>\n\n2\n00:00:04.000 --> 00:00:05.000\nvamos lá"
    assert pv.texto_da_legenda(vtt) == "bem-vindos à VULPUS vamos lá"


def test_nome_do_arquivo_e_seguro():
    assert pv.nome_de_arquivo("Meu Vídeo / ✨ #1!", ".mp4") == "meu_video_1.mp4"
    assert pv.nome_de_arquivo("✨", ".mp4") == "video.mp4"


def test_padroes_do_canal_de_publicacoes():
    assert config.AJUSTES["publicacoes_video"][0] == 1
    assert "publicacao_video" in config.COGS_PADRAO
    for nome in ("PUBVID_LEGENDA", "PUBVID_RECUSADO", "PUBVID_SEM_VULPUS", "PUBVID_LONGO", "PUBVID_REPETIDO", "PUBVID_SEM_LEITURA", "PUBVID_SEM_DOWNLOAD"):
        assert getattr(textos, nome)


# ------------------------------------------------------------------ cog com fakes
class Banco:
    def __init__(self, **aj):
        self.aj = aj
        self.videos = {}  # chave -> (usuario, plataforma, baixado)

    async def criador_video_existe(self, _g, chave):
        return chave in self.videos

    async def criador_registrar(self, _g, user, plataforma, chave, url, titulo, baixado, ts=None):
        if chave in self.videos:
            return False
        self.videos[chave] = [user, plataforma, baixado]
        return True

    async def criador_plataformas(self, _g, user):
        return {v[1] for v in self.videos.values() if v[0] == user}

    async def criador_baixado(self, _g, chave):
        self.videos[chave][2] = True

    async def cfg(self, _g):
        return {"canais_publicacao": str(CANAL)}

    async def ajuste(self, _g, chave):
        return self.aj.get(chave, config.AJUSTES[chave][0])


class Canal:
    def __init__(self):
        self.id = CANAL
        self.enviados = []

    async def send(self, texto=None, **kw):
        self.enviados.append((texto, kw))


class Mensagem:
    _n = 100

    def __init__(self, texto, canal):
        Mensagem._n += 1
        self.id = Mensagem._n
        self.content = texto
        self.type = __import__("discord").MessageType.default
        self.channel = canal
        self.guild = types.SimpleNamespace(id=G, filesize_limit=100 * 1024 * 1024)
        self.author = types.SimpleNamespace(id=7, mention="<@7>", bot=False)
        self.reacoes, self.apagada, self.respostas, self.editada = [], False, [], None

    async def add_reaction(self, e):
        self.reacoes.append(e)

    async def remove_reaction(self, e, _u):
        pass

    async def delete(self):
        self.apagada = True

    async def reply(self, texto, **kw):
        self.respostas.append(texto)

    async def edit(self, **kw):
        self.editada = kw


def _cog(monkeypatch, info, tamanho=1000, falha_download=False, **aj):
    import discord

    bot = types.SimpleNamespace(banco=Banco(**aj), user=types.SimpleNamespace(id=1))

    async def eh_membro(_b, _m):
        return True

    monkeypatch.setattr(cog_mod, "eh_membro", eh_membro)

    async def conceder(_bot, _membro, plataformas):
        return [types.SimpleNamespace(mention=f"<@&{k}>") for k in cr.cargos_devidos(plataformas)]

    monkeypatch.setattr(cr, "conceder", conceder)
    monkeypatch.setattr(discord, "Member", types.SimpleNamespace)  # o autor falso conta como Member
    monkeypatch.setattr(cog_mod.discord, "Member", types.SimpleNamespace)
    monkeypatch.setattr(pv, "ler_info", lambda url: info)
    monkeypatch.setattr(pv, "ler_legenda", lambda i: "")

    def baixar(url, pasta, lim):
        if falha_download:
            raise RuntimeError("bloqueado")
        arq = Path(pasta) / "video.mp4"
        arq.write_bytes(b"x" * tamanho)
        return arq

    monkeypatch.setattr(pv, "baixar", baixar)
    return cog_mod.PublicacaoVideo(bot)


def _info(titulo="Meu dia na VULPUS", **kw):
    return pv.InfoVideo(url="https://youtu.be/a", titulo=titulo, autor="Fulano", duracao_s=kw.pop("duracao_s", 60), **kw)


def _rodar(cog, texto):
    canal = Canal()
    m = Mensagem(texto, canal)
    asyncio.run(cog.on_message(m))
    return m, canal


def test_video_que_fala_da_vulpus_e_baixado_e_compartilhado(monkeypatch):
    m, canal = _rodar(_cog(monkeypatch, _info()), "olha https://youtu.be/a")
    assert not m.apagada and "✅" in m.reacoes
    texto, kw = canal.enviados[0]
    assert "Cargo novo" in texto and "<@&criador>" in texto and "<@&youtube>" in texto  # criador + a plataforma do link
    assert "Meu dia na VULPUS" in texto and "<@7>" in texto and "https://youtu.be/a" in texto
    assert kw["file"].filename == "meu_dia_na_vulpus.mp4"
    assert m.editada == {"suppress": True}


def test_video_sem_vulpus_e_recusado_e_apagado(monkeypatch):
    m, canal = _rodar(_cog(monkeypatch, _info(titulo="Minecraft qualquer")), "https://youtu.be/a")
    assert m.apagada and canal.enviados[0][0].startswith("<@7>") and "VULPUS" in canal.enviados[0][0]
    assert "file" not in canal.enviados[0][1]


def test_hashtag_na_descricao_basta(monkeypatch):
    m, canal = _rodar(_cog(monkeypatch, _info(titulo="Survival", descricao="jogando #vulpus hoje")), "https://youtu.be/a")
    assert not m.apagada and "file" in canal.enviados[0][1]


def test_video_longo_demais_e_recusado(monkeypatch):
    m, canal = _rodar(_cog(monkeypatch, _info(duracao_s=20 * 60)), "https://youtu.be/a")
    assert m.apagada and "5 min" in canal.enviados[0][0]


def test_falha_no_download_mantem_o_link(monkeypatch):
    m, canal = _rodar(_cog(monkeypatch, _info(), falha_download=True), "https://youtu.be/a")
    assert not m.apagada and "🔗" in m.reacoes and canal.enviados == [] and m.respostas


def test_video_grande_demais_para_o_servidor_nao_e_enviado(monkeypatch):
    c = _cog(monkeypatch, _info(), aj_ignorado=None) if False else _cog(monkeypatch, _info())
    assert c._limite_bytes(types.SimpleNamespace(filesize_limit=10 * 1024 * 1024), 50) < 10 * 1024 * 1024


def test_mesmo_link_duas_vezes_e_recusado(monkeypatch):
    c = _cog(monkeypatch, _info())
    _rodar(c, "https://youtu.be/a")
    m2, canal2 = _rodar(c, "https://www.youtube.com/watch?v=a&si=x")  # o mesmo vídeo por outro endereço
    assert m2.apagada and "já foi compartilhado" in canal2.enviados[0][0]


def test_ajuste_desligado_nao_mexe(monkeypatch):
    m, canal = _rodar(_cog(monkeypatch, _info(titulo="nada", ), publicacoes_video=0), "https://youtu.be/a")
    assert not m.apagada and canal.enviados == [] and m.reacoes == []


def test_so_age_nos_canais_de_publicacao(monkeypatch):
    c = _cog(monkeypatch, _info(titulo="nada"))
    canal = Canal()
    canal.id = 999
    m = Mensagem("https://youtu.be/a", canal)
    asyncio.run(c.on_message(m))
    assert not m.apagada and m.reacoes == []


def test_mensagem_sem_link_de_video_nao_mexe(monkeypatch):
    m, canal = _rodar(_cog(monkeypatch, _info(titulo="nada")), "só uma foto bonita")
    assert not m.apagada and canal.enviados == []


# ------------------------------------------------------------------ cargos de criador
def test_cargos_devidos_por_plataforma():
    assert cr.cargos_devidos([]) == []
    assert cr.cargos_devidos({"tiktok"}) == ["criador", "tiktok"]
    assert cr.cargos_devidos({"x"}) == ["criador"]  # X não tem cargo próprio
    assert cr.cargos_devidos({"youtube", "tiktok"}) == ["criador", "youtube", "tiktok"]
    assert cr.cargos_devidos({"youtube", "tiktok", "x"}) == ["criador", "youtube", "tiktok", "multi"]


def test_plataforma_e_chave_do_link():
    assert cr.plataforma_do_link("https://youtu.be/a") == "youtube" and cr.plataforma_do_link("https://vm.tiktok.com/Z/") == "tiktok"
    assert cr.plataforma_do_link("https://kick.com/a") == "live" and cr.plataforma_do_link("https://www.reddit.com/r/a") == "outros"
    assert cr.chave_do_link("https://youtu.be/AbC?si=1") == cr.chave_do_link("https://www.youtube.com/watch?v=AbC&t=9")
    assert cr.chave_do_link("https://www.youtube.com/watch?v=AAA") != cr.chave_do_link("https://www.youtube.com/watch?v=BBB")  # cada vídeo é um
    assert cr.chave_do_link("https://www.tiktok.com/@a/video/1?utm=x") == cr.chave_do_link("https://tiktok.com/@a/video/1/")


def test_cada_cargo_tem_icone_degrade_e_nome_curto():
    for c in cr.CARGOS:
        assert (cr.PASTA_ARTE / f"{c.chave}.png").is_file(), c.chave
        assert len(c.cores) == (3 if c.cores == cr.HOLOGRAFICO else 2) and len(c.nome) <= 100  # o Discord só aceita 3 cores no holográfico
    assert (cr.PASTA_ARTE / "logo.png").is_file()


def test_banco_dos_criadores(tmp_path):
    from database import Banco as BancoReal

    async def c():
        b = BancoReal(str(tmp_path / "t.db"))
        await b.conectar()
        try:
            assert await b.criador_registrar(G, 7, "youtube", "youtube.com/watch?v=a", "https://youtu.be/a", "Meu dia", False, 100)
            assert not await b.criador_registrar(G, 8, "youtube", "youtube.com/watch?v=a", "https://youtu.be/a", "Meu dia", False, 101)  # mesmo vídeo
            assert await b.criador_video_existe(G, "youtube.com/watch?v=a")
            await b.criador_registrar(G, 7, "tiktok", "tiktok.com/@a/video/1", "https://tiktok.com/@a/video/1", "Outro", False, 200)
            await b.criador_baixado(G, "tiktok.com/@a/video/1")
            assert await b.criador_plataformas(G, 7) == {"youtube", "tiktok"} and await b.criador_plataformas(G, 8) == set()
            videos = await b.criador_videos(G, 7)
            assert [v["titulo"] for v in videos] == ["Outro", "Meu dia"] and videos[0]["baixado"] == 1
            assert await b.criador_contagem(G) == {"youtube": 1, "tiktok": 1}
        finally:
            await b.fechar()

    asyncio.run(c())


def test_painel_lista_os_cargos_de_criador():
    from cogs.divulgacao import embed_painel

    roles = {c.chave: types.SimpleNamespace(mention=f"<@&{i}>") for i, c in enumerate(cr.CARGOS)}
    e = embed_painel(30, roles, 5)
    campo = e.fields[0].value
    assert all(f"<@&{i}>" in campo for i in range(len(cr.CARGOS)))
    assert "Multiplataforma" in embed_painel(30, None, 5).fields[0].value  # sem os cargos criados ainda, mostra o nome
    assert e.thumbnail.url == "attachment://criadores_logo.png" and "5 min" in e.description
