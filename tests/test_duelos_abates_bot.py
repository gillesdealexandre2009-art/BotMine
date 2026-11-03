"""Bot: o resultado dos duelos e as mortes PvP que o jogo manda viram o /perfil e os placares de duelos e de abates."""
import asyncio
import os
import tempfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

from cogs_minecraft.ponte import Ponte, validar_evento
from database import Banco

G = 1
RAIZ = Path(__file__).resolve().parent.parent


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


LADO_A = {"id": "a1", "nome": "Luiz", "elo": 1250, "d": 18, "div": "Prata II", "v": 7, "p": 2}
LADO_B = {"id": "b1", "nome": "Ana", "elo": 1180, "d": -18, "div": "Bronze I", "v": 3, "p": 5}
EV = {"t": "duelo", "modo": "rankeado", "kit": "Clássico", "mapa": "Coliseu Vulpino", "motivo": "morte", "dur": 95, "vencedor": "a", "a": LADO_A, "b": LADO_B}


def test_validar_evento_duelo():
    ev = validar_evento(EV)
    assert ev["a"]["elo"] == 1250 and ev["b"]["div"] == "Bronze I" and ev["vencedor"] == "a"
    assert validar_evento({**EV, "modo": "inventado"}) is None
    assert validar_evento({**EV, "a": "x"}) is None
    assert validar_evento({**EV, "a": {**LADO_A, "id": ""}}) is None
    grande = validar_evento({**EV, "a": {**LADO_A, "elo": 999999, "d": 99999}})
    assert grande["a"]["elo"] == 5000 and grande["a"]["d"] == 200  # limites (nada absurdo entra no banco)


def ponte_de(b):
    p = Ponte.__new__(Ponte)
    p.bot = SimpleNamespace(banco=b)
    p._abates_recentes = {}
    return p


def test_registrar_duelo_rankeado_e_ignorar_casual_e_treino():
    async def corpo(b):
        p = ponte_de(b)
        await p._registrar_duelo(G, validar_evento({**EV, "modo": "casual"}))
        await p._registrar_duelo(G, validar_evento({**EV, "treino": True}))
        assert await b.duelos_ranking(G) == []
        await p._registrar_duelo(G, validar_evento(EV))
        rank = await b.duelos_ranking(G)
        assert [r["nome"] for r in rank] == ["Luiz", "Ana"]
        assert (await b.duelo_de_jogador(G, "zzz", "luiz"))["elo"] == 1250  # acha pelo nick também
        # quem ainda está em colocação não aparece no ranking
        await p._registrar_duelo(G, validar_evento({**EV, "a": {**LADO_A, "div": "Colocação 3/5"}}))
        assert [r["nome"] for r in await b.duelos_ranking(G)] == ["Ana"]

    com_banco(corpo)


def test_abates_com_freio_de_farm():
    async def corpo(b):
        p = ponte_de(b)
        for _ in range(5):
            await p._registrar_abate(G, "Luiz", "Ana")
        await p._registrar_abate(G, "Ana", "Luiz")
        await p._registrar_abate(G, "Luiz", "luiz")  # suicídio / mesmo nick não conta
        luiz, ana = await b.abates_de(G, "luiz"), await b.abates_de(G, "ana")
        assert luiz["kills"] == 3 and ana["mortes"] == 3  # a mesma dupla vale no máximo 3 vezes por hora
        assert ana["kills"] == 1 and luiz["mortes"] == 1
        assert [r["nome"] for r in await b.abates_ranking(G)] == ["Luiz", "Ana"]

    com_banco(corpo)


def test_placares_e_perfil_tem_duelos_e_abates():
    from cogs import placares

    fonte = (RAIZ / "cogs" / "placares.py").read_text(encoding="utf-8")
    assert '"duelos": embed(textos.PLACAR_DUELOS_TITULO' in fonte and '"abates": embed(textos.PLACAR_ABATES_TITULO' in fonte
    perfil = (RAIZ / "cogs" / "economia.py").read_text(encoding="utf-8")
    assert "duelo_de_jogador" in perfil and "abates_de" in perfil

    async def corpo(b):
        await b.duelo_registrar(G, LADO_A)
        await b.abate_registrar(G, "Luiz", "Ana")
        cog = placares.Placares.__new__(placares.Placares)
        guild = MagicMock()
        guild.id = G
        guild.get_role = lambda i: None
        guild.get_member = lambda i: None
        cog.bot = SimpleNamespace(banco=b)
        b.mc_vinculo_por_nome = AsyncMock(return_value=None)
        embeds = await cog.montar(guild)
        assert "Luiz" in embeds["duelos"].description and "1250 ELO" in embeds["duelos"].description
        assert "Luiz" in embeds["abates"].description and "1 abate" in embeds["abates"].description

    com_banco(corpo)


def test_rota_de_eventos_trata_duelo_e_morte_pvp():
    fonte = (RAIZ / "cogs_minecraft" / "ponte.py").read_text(encoding="utf-8")
    assert 'if ev["t"] == "duelo":' in fonte and "await self._registrar_duelo(gid, ev)" in fonte
    assert 'ev.get("matador_tipo") == "jogador"' in fonte and "await self._registrar_abate(gid" in fonte


def test_placar_de_kills_no_jogo():
    js = (RAIZ / "addon/vulpus_bp/scripts/sistemas/placar_abates.js").read_text(encoding="utf-8")
    assert "emMinigame(deadEntity) || emMinigame(matador)" in js and "MAX_DUPLA = 3" in js
    assert "contaAbate(duplas, matador.id, deadEntity.id" in js
    assert 'import "./sistemas/placar_abates.js";' in (RAIZ / "addon/vulpus_bp/scripts/main.js").read_text(encoding="utf-8")


# ------------------------------------------------------------------ emojis entre Discord e Minecraft
def test_emojis_discord_jogo_e_volta():
    from utils.emojis_mc import discord_para_jogo, jogo_para_discord, mapa_de_emojis

    assert discord_para_jogo("oi <:raposa:123456789012345678> e <a:fogo:987654321098765432>!") == "oi :raposa: e :fogo:!"
    emojis = [SimpleNamespace(name="Raposa", available=True, __str__=None)]
    mapa = mapa_de_emojis([type("E", (), {"name": "Raposa", "available": True, "__str__": lambda s: "<:Raposa:1>"})(),
                           type("E", (), {"name": "off", "available": False, "__str__": lambda s: "<:off:2>"})()])
    assert mapa == {"raposa": "<:Raposa:1>"}  # indisponível não entra
    assert jogo_para_discord("gg :raposa: :naoexiste: 10:30", mapa) == "gg <:Raposa:1> :naoexiste: 10:30"  # hora não vira emoji
    del emojis


def test_emojis_no_jogo_e_ferramenta():
    for pack in ("vulpus_bp", "vulpus_chat_bp"):
        js = (RAIZ / "addon" / pack / "scripts" / "emojis.js").read_text(encoding="utf-8")
        assert "export function comEmojis" in js and "export const EMOJIS" in js
    fmt = (RAIZ / "addon/vulpus_chat_bp/scripts/formato.js").read_text(encoding="utf-8")
    assert "comEmojis(mensagem, corMensagem)" in fmt and "replace(USO_PRIVADO" in fmt  # glyph colado à mão continua barrado
    import importlib.util
    spec = importlib.util.spec_from_file_location("emojis_mc_tool", RAIZ / "addon/tools/emojis_mc.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    from PIL import Image
    import io
    buf = io.BytesIO()
    Image.new("RGBA", (64, 64), (255, 0, 0, 255)).save(buf, "PNG")
    folha, tabela = mod.montar([{"id": 1, "name": "Raposa!"}, {"id": 2, "name": "raposa"}, {"id": 3, "name": "x"}], {"1": buf.getvalue(), "2": buf.getvalue(), "3": buf.getvalue()})
    assert tabela == {"raposa": ""} and folha.size == (1024, 1024)  # nome limpo, sem repetir, nome curto demais fica fora


def test_desempenho_tps_no_status_e_na_central():
    js = (RAIZ / "addon/vulpus_bp/scripts/sistemas/desempenho.js").read_text(encoding="utf-8")
    assert "export function tps()" in js and "export function censo()" in js and "15 * 20" in js  # limpeza só com aviso de 15 s
    assert "tps: tps()," in (RAIZ / "addon/vulpus_bp/scripts/sistemas/ponte_eventos.js").read_text(encoding="utf-8")
    assert "menuDesempenho" in (RAIZ / "addon/vulpus_bp/scripts/sistemas/staff.js").read_text(encoding="utf-8")
    ponte = (RAIZ / "cogs_minecraft/ponte.py").read_text(encoding="utf-8")
    assert 'corpo.get("tps")' in ponte and "min(float(t.get(k, 0)), 20.0)" in ponte  # valor limitado (nada absurdo)
    assert "TPS {tps['atual']}" in (RAIZ / "cogs/central_adm.py").read_text(encoding="utf-8")
