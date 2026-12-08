"""THE THREE CROWNS: cog (coroação pelo status do jogo, AFK, roubo, cargos do Discord, estado para o jogo e para o site) e skins."""
import asyncio
import io
import time as tempo_real
from types import SimpleNamespace

import pytest
from PIL import Image

import cogs.reis as reis_mod
import config
from database import Banco
from utils.skins import normalizar_skin

G = 1


def rodar(c):
    return asyncio.run(c())


def com_cog(tmp_path, monkeypatch, corpo, guild=None):
    async def c():
        banco = Banco(str(tmp_path / "t.db"))
        await banco.conectar()
        try:
            relogio = {"t": 1000.0}
            monkeypatch.setattr(reis_mod, "time", SimpleNamespace(time=lambda: relogio["t"], monotonic=tempo_real.monotonic))
            bot = SimpleNamespace(banco=banco, get_guild=lambda gid: guild, guilds=[guild] if guild else [], get_cog=lambda nome: None)
            cog = reis_mod.Reis(bot)  # type: ignore[arg-type]
            await corpo(banco, cog, relogio)
        finally:
            await banco.fechar()

    rodar(c)


def test_status_soma_so_quem_esta_ativo_e_coroa(tmp_path, monkeypatch):
    async def corpo(b, cog, rel):
        await cog.registrar_status(G, [("Ana", "overworld"), ("Beto", "nether")])  # 1º status: só marca o relógio
        assert await b.rei_estado(G) == {}
        rel["t"] += 60
        await cog.registrar_status(G, [("Ana", "overworld")])  # o Beto ficou AFK: não soma
        e = await b.rei_estado(G)
        assert e["overworld"]["nome"] == "Ana" and e["overworld"]["segundos"] == 60 and "nether" not in e
        assert any("primeiro soberano" in a and "Ana" in a for a in cog._avisos)
        rel["t"] += 600  # servidor ficou fora do ar (mais que a lacuna): não soma o intervalo
        await cog.registrar_status(G, [("Ana", "overworld")])
        assert (await b.rei_estado(G))["overworld"]["segundos"] == 60

    com_cog(tmp_path, monkeypatch, corpo)


def test_sistema_desligado_nao_soma_nem_coroa(tmp_path, monkeypatch):
    async def corpo(b, cog, rel):
        await b.set_config(G, "ajuste_reis_ligado", "0")
        await cog.registrar_status(G, [("Ana", "end")])
        rel["t"] += 60
        await cog.registrar_status(G, [("Ana", "end")])
        assert await b.rei_estado(G) == {} and (await cog.abate(G, "Beto", "Ana"))["motivo"] == "desligado"

    com_cog(tmp_path, monkeypatch, corpo)


def test_abate_rouba_metade_e_avisa_o_chat_do_jogo(tmp_path, monkeypatch):
    async def corpo(b, cog, rel):
        await b.rei_somar(G, [("overworld", "rei", "Rei")], 7200, 1000)
        await b.rei_avaliar(G, 1000)
        r = await cog.abate(G, "Ana", "Rei")
        assert r["ok"] and len(r["avisos"]) == 1 and "roubou metade" in r["avisos"][0] and "+1h 00min" in r["avisos"][0]
        assert "♛" not in r["avisos"][0]  # o Minecraft não desenha esse caractere
        assert (await cog.abate(G, "Ana", "Rei"))["motivo"] in ("nao_e_rei", "limite_do_par")
        assert (await cog.abate(G, "Ana", "Pedro"))["ok"] is False

    com_cog(tmp_path, monkeypatch, corpo)


def test_para_o_jogo_traz_reis_config_top_e_esvazia_os_avisos(tmp_path, monkeypatch):
    async def corpo(b, cog, rel):
        await b.rei_somar(G, [("end", "luna", "Luna")], 500, 1000)
        await cog.registrar_status(G, [])  # avalia e coroa
        estado = await cog.para_o_jogo(G)
        assert estado["v"] == 1 and estado["reis"]["end"]["n"] == "Luna" and estado["reis"]["overworld"] is None
        assert estado["top"]["end"] == [{"n": "Luna", "s": 500}] and estado["cfg"]["afk_s"] == 300 and estado["cfg"]["coroas"] == 1
        assert len(estado["avisos"]) == 1
        assert (await cog.para_o_jogo(G))["avisos"] == []  # cada aviso vai ao jogo uma vez só

    com_cog(tmp_path, monkeypatch, corpo)


class Cargo:
    def __init__(self, rid, nome):
        self.id, self.name, self.members = rid, nome, []


class Membro:
    def __init__(self, uid):
        self.id, self.roles = uid, []

    async def add_roles(self, cargo, reason=None):
        self.roles.append(cargo)
        cargo.members.append(self)

    async def remove_roles(self, cargo, reason=None):
        self.roles.remove(cargo)
        cargo.members.remove(self)


class Guilda:
    id = G

    def __init__(self, membros):
        self.membros, self.cargos = {m.id: m for m in membros}, {}
        self.criados = []

    def get_member(self, uid):
        return self.membros.get(uid)

    def get_role(self, rid):
        return self.cargos.get(rid)

    async def create_role(self, name, colour, hoist, mentionable, permissions, reason=None):
        assert permissions.value == 0 and not mentionable  # o cargo do rei NUNCA leva permissão
        c = Cargo(900 + len(self.cargos), name)
        c.edit = _sem_icone  # type: ignore[attr-defined]
        self.cargos[c.id] = c
        self.criados.append((name, colour.value))
        return c


async def _sem_icone(**k):
    raise TypeError("sem boost")


def test_cargos_vao_para_o_rei_ligado_ao_discord_e_saem_de_quem_perdeu(tmp_path, monkeypatch):
    ana, beto = Membro(10), Membro(20)
    guilda = Guilda([ana, beto])

    async def corpo(b, cog, rel):
        for uid, nick in ((10, "Ana"), (20, "Beto")):
            await b._exec(
                "INSERT INTO mc_vinculos (guild_id, user_id, mc_id, mc_nome, mc_nome_norm, vinculado_em, visto_em) VALUES (?, ?, ?, ?, ?, 1, 1)",
                (G, uid, f"mc{uid}", nick, nick.lower()),
            )
        await b.rei_somar(G, [("overworld", "ana", "Ana")], 100, 1000)
        await b.rei_avaliar(G, 1000)
        await cog.sincronizar_cargos(guilda)
        assert sorted(n for n, _ in guilda.criados) == ["Rei do End", "Rei do Nether", "Rei do Overworld"]
        assert [c.name for c in ana.roles] == ["Rei do Overworld"] and beto.roles == []
        await b.rei_somar(G, [("overworld", "beto", "Beto")], 200, 1100)  # Beto passa a Ana
        await cog.registrar_status(G, [])
        assert [c.name for c in beto.roles] == ["Rei do Overworld"] and ana.roles == []  # o antigo soberano perde o cargo
        assert len(guilda.criados) == 3  # não recria cargo

    com_cog(tmp_path, monkeypatch, corpo, guilda)


def test_dados_publicos_sem_rei_ficam_nulos_e_o_historico_e_real(tmp_path, monkeypatch):
    async def corpo(b, cog, rel):
        guild = SimpleNamespace(id=G)
        d = await cog.dados_publicos(guild)
        assert d["reis"] == {"overworld": None, "nether": None, "end": None} and d["historico"] == [] and d["desde"] is None
        await b.rei_somar(G, [("nether", "ana", "Ana")], 100, 1000)
        await b.rei_avaliar(G, 1000)
        await b.rei_somar(G, [("nether", "beto", "Beto")], 500, 2000)
        await b.rei_avaliar(G, 2000)
        await b.rei_skin_gravar(G, "Beto", b"x", 1)
        d = await cog.dados_publicos(guild)
        assert d["reis"]["nether"]["nome"] == "Beto" and d["reis"]["nether"]["skin"].endswith("nome=Beto") and d["reis"]["overworld"] is None
        assert d["historico"][0]["nome"] == "Ana" and d["historico"][0]["duracao_s"] == 1000 and d["desde"] == 1000

    com_cog(tmp_path, monkeypatch, corpo)


def png(w, h, cor=(10, 200, 30, 255)):
    buf = io.BytesIO()
    Image.new("RGBA", (w, h), cor).save(buf, format="PNG")
    return buf.getvalue()


def test_skin_valida_normaliza_e_recusa_lixo():
    assert Image.open(io.BytesIO(normalizar_skin(png(64, 64)))).size == (64, 64)
    antiga = Image.open(io.BytesIO(normalizar_skin(png(64, 32))))
    assert antiga.size == (64, 64) and antiga.getpixel((20, 56))[3] == 255  # a perna esquerda foi preenchida
    assert normalizar_skin(png(128, 128)) is None and normalizar_skin(b"nao sou png") is None and normalizar_skin(b"") is None
    assert normalizar_skin(png(64, 64) + b"0" * 250_000) is None  # grande demais


def test_config_do_sistema():
    for chave in ("reis_ligado", "reis_afk_s", "reis_coroas", "reis_particulas", "reis_sync_min"):
        assert chave in config.AJUSTES
    assert "reis" in config.COGS and "reis" in config.CANAIS_CONFIG
    assert {c.name for c in reis_mod.Reis.grupo.commands} >= {"tronos", "meu-tempo", "top", "historico", "sincronizar"}
    assert {c.name for c in reis_mod.Reis.skin_grupo.commands} == {"enviar", "remover", "ver"}


def test_formatos_de_tempo():
    assert reis_mod.tempo(184 * 3600 + 32 * 60) == "184h 32min" and reis_mod.tempo(45 * 60) == "45min"
    assert reis_mod.reinado(0, 12 * 86400) == "12 dias" and reis_mod.reinado(0, 86400) == "1 dia" and reis_mod.reinado(0, 5 * 3600) == "5h"
