"""Base das páginas v2: validação de mídia (bytes, não nome), banco de analytics/aliases/modelos/favoritos/mural/badges."""
import asyncio
import io
import os
import tempfile

import pytest
from PIL import Image

from database import Banco
from utils import midia


def _png(w=64, h=64, cor=(200, 30, 30)):
    b = io.BytesIO()
    Image.new("RGB", (w, h), cor).save(b, "PNG")
    return b.getvalue()


def _gif(quadros=3):
    ims = [Image.new("RGB", (40, 40), (i * 60, 10, 10)) for i in range(quadros)]
    b = io.BytesIO()
    ims[0].save(b, "GIF", save_all=True, append_images=ims[1:], duration=80, loop=0)
    return b.getvalue()


# ------------------------------------------------------------------ mídia
def test_imagem_vira_webp_e_perde_metadados():
    r = midia.validar(_png(), "imagem")
    assert r["formato"] == "webp" and r["mime"] == "image/webp" and r["dados"][:4] == b"RIFF"


def test_nome_ou_extensao_nao_enganam():
    with pytest.raises(midia.MidiaInvalida):
        midia.validar(b"<script>alert(1)</script>" + b"\x00" * 40, "imagem")
    with pytest.raises(midia.MidiaInvalida):
        midia.validar(b"<svg xmlns='http://www.w3.org/2000/svg'/>", "imagem")


def test_imagem_corrompida_e_minuscula():
    with pytest.raises(midia.MidiaInvalida):
        midia.validar(_png()[:30], "imagem")
    with pytest.raises(midia.MidiaInvalida):
        midia.validar(_png(8, 8), "imagem")


def test_gif_otimizado_e_png_nao_vale_como_gif():
    r = midia.validar(_gif(), "gif")
    assert r["formato"] == "gif" and r["mime"] == "image/gif"
    with pytest.raises(midia.MidiaInvalida):
        midia.validar(_png(), "gif")


def test_cursor_maximo_128():
    assert midia.validar(_png(32, 32), "cursor")["formato"] == "png"
    with pytest.raises(midia.MidiaInvalida):
        midia.validar(_png(200, 200), "cursor")


def test_limites_por_tipo():
    with pytest.raises(midia.MidiaInvalida):
        midia.validar(b"\x00" * (midia.LIMITE_BYTES["cursor"] + 1), "cursor")
    with pytest.raises(midia.MidiaInvalida):
        midia.validar(b"", "imagem")
    with pytest.raises(midia.MidiaInvalida):
        midia.validar(_png(), "exe")


def test_video_audio_fonte_por_assinatura():
    mp4 = b"\x00\x00\x00\x18ftypisom" + b"\x00" * 40
    assert midia.validar(mp4, "video")["mime"] == "video/mp4"
    assert midia.validar(b"\x1a\x45\xdf\xa3" + b"\x00" * 40, "video")["mime"] == "video/webm"
    assert midia.validar(b"ID3\x03" + b"\x00" * 40, "audio")["mime"] == "audio/mpeg"
    assert midia.validar(b"OggS" + b"\x00" * 40, "audio")["mime"] == "audio/ogg"
    assert midia.validar(b"\x00\x00\x00\x18ftypM4A " + b"\x00" * 40, "audio")["mime"] == "audio/mp4"
    assert midia.validar(b"wOF2" + b"\x00" * 40, "fonte")["mime"] == "font/woff2"
    with pytest.raises(midia.MidiaInvalida):
        midia.validar(b"MZ\x90\x00" + b"\x00" * 40, "fonte")
    with pytest.raises(midia.MidiaInvalida):
        midia.validar(_png(), "video")


def test_ids_e_caminho_nao_escapam():
    assert midia.id_valido(midia.novo_id())
    for ruim in ("../../x", "a" * 23, "G" * 24, "", None, 5):
        assert not midia.id_valido(ruim)
    with pytest.raises(ValueError):
        midia.caminho("/tmp", "../../etc/passwd")
    assert midia.nome_limpo("..\\..\\a<b>.png") == "a" + "b" + ".png"
    assert midia.pasta_valida("Fotos 1") == "Fotos 1" and midia.pasta_valida("a/b") == ""


def test_salvar_e_apagar_arquivo():
    with tempfile.TemporaryDirectory() as d:
        i = midia.novo_id()
        rel = midia.salvar_arquivo(d, i, b"abc")
        assert (midia.caminho(d, i)).read_bytes() == b"abc" and rel.endswith(i)
        midia.apagar_arquivo(d, i)
        assert not midia.caminho(d, i).exists()
        midia.apagar_arquivo(d, "lixo")  # não levanta


# ------------------------------------------------------------------ banco
def rodar(corpo):
    async def c():
        with tempfile.TemporaryDirectory() as d:
            b = Banco(os.path.join(d, "t.db"))
            await b.conectar()
            try:
                await corpo(b)
            finally:
                await b.fechar()

    asyncio.run(c())


def test_midias_cota_e_dono():
    async def corpo(b):
        i = midia.novo_id()
        await b.midia_criar(i, 7, "imagem", "image/webp", "foto", "", 1000, 64, 64, "ab/" + i)
        assert await b.midia_total(7) == (1, 1000)
        assert len(await b.midias_da_pessoa(7, tipo="imagem")) == 1 and not await b.midias_da_pessoa(8)
        assert not await b.midia_apagar(i, 8)  # outra pessoa não apaga
        assert await b.midia_editar(i, 7, nome="nova", pasta="Capas")
        assert (await b.midias_da_pessoa(7, pasta="Capas"))[0]["nome"] == "nova"
        assert await b.midia_apagar(i, 7)
        assert await b.midia_total(7) == (0, 0)

    rodar(corpo)


def test_analytics_unicos_cliques_e_comparacao():
    async def corpo(b):
        assert await b.visita_registrar("ana", "h1", "discord.com", "celular") is True
        assert await b.visita_registrar("ana", "h1", "", "celular") is False  # mesmo visitante no mesmo dia
        assert await b.visita_registrar("ana", "h2", "discord.com", "computador") is True
        await b.clique_registrar("ana", "discord")
        await b.clique_registrar("ana", "discord")
        await b.clique_registrar("ana", "youtube")
        # período anterior: um dia 40 dias atrás não entra em 30 dias, mas entra na comparação de 30 (31..60)
        from datetime import date, timedelta
        antigo = (date.today() - timedelta(days=40)).isoformat()
        await b.visita_registrar("ana", "h9", "", "celular", dia=antigo)
        e = await b.estatisticas("ana", 30)
        assert e["atual"] == {"views": 3, "unicos": 2, "cliques": 3}
        assert e["anterior"]["views"] == 1 and e["anterior"]["unicos"] == 1
        assert e["links"][0] == {"id": "discord", "cliques": 2}
        assert e["referencias"] == [{"host": "discord.com", "visitas": 2}]
        assert {d["tipo"]: d["visitas"] for d in e["dispositivos"]} == {"celular": 2, "computador": 1}
        assert e["total_geral"] == 4 and e["taxa_cliques"] == 100.0 and len(e["serie"]) == 30
        assert e["serie"][-1]["views"] == 3
        await b.analytics_podar()
        assert (await b._um("SELECT COUNT(*) AS n FROM pagina_unicos"))["n"] == 2  # hashes de hoje ficam; o de 40 dias some
    rodar(corpo)


def test_unicos_antigos_somem():
    async def corpo(b):
        from datetime import date, timedelta
        await b.visita_registrar("ana", "x", "", "celular", dia=(date.today() - timedelta(days=5)).isoformat())
        await b.analytics_podar()
        assert (await b._um("SELECT COUNT(*) AS n FROM pagina_unicos"))["n"] == 0
        assert (await b._um("SELECT COUNT(*) AS n FROM pagina_dia"))["n"] == 1  # a contagem fica
    rodar(corpo)


async def _pagina(b, slug="ana", uid=1):
    await b.pagina_salvar(slug, "kitsune", uid, 0, {"rascunho": {}, "publicado": {}}) if False else None


def test_aliases_e_troca_do_principal():
    async def corpo(b):
        await b._exec("INSERT INTO paginas (slug, tipo, user_id, guild_id, status, dados, criado_em, atualizado_em) VALUES ('ana','kitsune',1,0,'publicada','{}',1,1)")
        assert await b.alias_criar("aninha", "ana")
        assert not await b.alias_criar("aninha", "outra")  # único
        assert await b.alias_resolver("aninha") == "ana" and await b.alias_resolver("nada") is None
        await b.visita_registrar("ana", "h", "", "celular")
        assert await b.alias_trocar_principal("ana", "aninha")
        assert (await b._um("SELECT slug FROM paginas"))["slug"] == "aninha"
        assert await b.alias_resolver("ana") == "aninha"  # o endereço antigo continua valendo
        assert (await b.estatisticas("aninha", 7))["atual"]["views"] == 1
        assert not await b.alias_trocar_principal("aninha", "inexistente")
        assert await b.aliases_da_pagina("aninha") == ["ana"]
    rodar(corpo)


def test_favoritos_mural_badges():
    async def corpo(b):
        assert await b.favorito_alternar(5, "ana") is True and await b.favoritos_da_pessoa(5) == ["ana"]
        assert await b.favorito_alternar(5, "ana") is False and await b.favoritos_da_pessoa(5) == []
        m = await b.mural_add("ana", 5, "Zé", "oi!")
        assert m > 0 and (await b.mural_lista("ana"))[0]["texto"] == "oi!"
        assert not await b.mural_ocultar(m, "outra") and await b.mural_ocultar(m, "ana")
        assert await b.mural_lista("ana") == []
        assert await b.badge_conceder(5, "evento-2026", "campeão", 1) and not await b.badge_conceder(5, "evento-2026", "x", 1)
        assert await b.badges_da_pessoa(5) == ["evento-2026"]
        assert await b.badge_remover(5, "evento-2026") and await b.badges_da_pessoa(5) == []
    rodar(corpo)


def test_modelos_visibilidade_busca_e_favoritos():
    async def corpo(b):
        a = await b.template_criar(1, "Noite rosa", "visual rosa", ["rosa", "noite"], "publico", {"v": 2})
        pv = await b.template_criar(1, "Secreto", "", [], "privado", {})
        nl = await b.template_criar(1, "Por link", "", [], "nao_listado", {})
        assert a > 0 and pv > a and nl > pv
        pub = await b.templates_listar()
        assert [t["nome"] for t in pub] == ["Noite rosa"]  # privado e não listado não aparecem na vitrine
        assert len(await b.templates_listar(user_id=1, meus=True)) == 3
        assert len(await b.templates_listar(q="rosa")) == 1 and len(await b.templates_listar(tag="noite")) == 1
        assert await b.template_fav_alternar(9, a) is True
        assert [t["id"] for t in await b.templates_listar(user_id=9, favoritos=True)] == [a]
        assert await b.template_favoritos_ids(9) == {a}
        await b.template_usar(a)
        assert (await b.template_obter(a))["usos"] == 1
        assert not await b.template_atualizar(a, 2, nome="roubo")  # só o dono
        assert await b.template_atualizar(a, 1, nome="Noite", tags=["x"])
        with pytest.raises(ValueError):
            await b.template_atualizar(a, 1, usos=3)
        assert not await b.template_apagar(a, 2) and await b.template_apagar(a, 1)
        assert await b.template_favoritos_ids(9) == set()
    rodar(corpo)


def test_explorar_so_publicas_e_marcadas():
    async def corpo(b):
        for n, (s, st, pub) in enumerate((("a", "publicada", 1), ("b", "publicada", 0), ("c", "rascunho", 1), ("d", "derrubada", 1))):
            await b._exec("INSERT INTO paginas (slug, tipo, user_id, guild_id, status, dados, criado_em, atualizado_em, publicada_em, publico) VALUES (?,?,?,?,?,?,?,?,?,?)", (s, "kitsune", n + 1, 0, st, '{}', 1, 1, 1, pub))
        assert [r["slug"] for r in await b.paginas_para_explorar()] == ["a"]
        await b.pagina_definir_publico("b", True)
        assert {r["slug"] for r in await b.paginas_para_explorar()} == {"a", "b"}
    rodar(corpo)
