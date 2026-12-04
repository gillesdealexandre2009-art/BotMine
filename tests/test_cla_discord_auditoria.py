"""Canal Discord do clã (nível 7+) e auditoria administrativa imutável."""
import asyncio
import os
import sqlite3
import tempfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import discord

from cogs_minecraft import clas_discord as cd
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


PEDIDO = {
    "acao": "criar", "cla_id": "k1", "tag": "RAP", "nome": "Raposas", "nivel": 7,
    "dono": {"id": "p1", "nome": "Luiz"}, "por": {"id": "p1", "nome": "Luiz"},
    "membros": [{"id": "p1", "nome": "Luiz"}, {"id": "p2", "nome": "Ana"}, {"id": "p3", "nome": "SemConta"}],
}


# ------------------------------------------------------------------ validação
def test_validar_rejeita_lixo_e_normaliza():
    assert cd.validar(None) is None
    assert cd.validar({**PEDIDO, "acao": "apagar"}) is None
    assert cd.validar({**PEDIDO, "cla_id": "../x"}) is None
    assert cd.validar({**PEDIDO, "nivel": "abc"}) is None
    assert cd.validar({**PEDIDO, "dono": {}}) is None
    p = cd.validar({**PEDIDO, "membros": PEDIDO["membros"] + [{"id": "p2", "nome": "dup"}] + ["x"]})
    assert [m["id"] for m in p["membros"]] == ["p1", "p2", "p3"]  # sem duplicar e sem aceitar lixo
    assert cd.validar({"acao": "arquivar", "cla_id": "k1"})["acao"] == "arquivar"


def test_hash_so_muda_quando_algo_importa():
    a = cd.validar(PEDIDO)
    b = cd.validar({**PEDIDO, "membros": list(reversed(PEDIDO["membros"]))})
    c = cd.validar({**PEDIDO, "membros": PEDIDO["membros"][:2]})
    assert cd.hash_do_pedido(a) == cd.hash_do_pedido(b)  # a ordem não conta
    assert cd.hash_do_pedido(a) != cd.hash_do_pedido(c)  # entrou/saiu alguém


# ------------------------------------------------------------------ banco: idempotência
def test_reserva_do_cla_e_unica():
    async def corpo(b):
        assert await b.cla_dc_criar(G, "k1", "RAP", "Raposas", "Luiz") is True
        assert await b.cla_dc_criar(G, "k1", "RAP", "Raposas", "Luiz") is False  # apertar de novo ou evento repetido
        assert len(await b.cla_dc_ativos(G)) == 1

    com_banco(corpo)


# ------------------------------------------------------------------ processar (Discord falso)
def guild_falso():
    g = MagicMock(spec=discord.Guild)
    g.id = G
    g.roles = []
    g.default_role = MagicMock()
    g.me = MagicMock()
    g.get_role = lambda i: None
    g.get_channel = lambda i: None
    g.get_member = lambda i: SimpleNamespace(id=i, roles=[], add_roles=AsyncMock(), remove_roles=AsyncMock())
    cargo_ids = iter(range(100, 200))

    async def role(**k):
        r = MagicMock(spec=discord.Role)
        r.id = next(cargo_ids)
        r.members = []
        r.name = k.get("name")
        return r

    async def cat(nome, **k):
        c = MagicMock(spec=discord.CategoryChannel)
        c.id = next(cargo_ids)
        return c

    async def canal(nome, **k):
        c = MagicMock()
        c.id = next(cargo_ids)
        c.category_id = k["category"].id
        return c

    g.create_role = AsyncMock(side_effect=role)
    g.create_category = AsyncMock(side_effect=cat)
    g.create_text_channel = AsyncMock(side_effect=canal)
    g.create_voice_channel = AsyncMock(side_effect=canal)
    return g


def bot_de(b):
    return SimpleNamespace(banco=b)


async def preparar_vinculos(b):
    for uid, mc, nome in ((10, "p1", "Luiz"), (20, "p2", "Ana")):
        await b._exec(
            "INSERT INTO mc_vinculos (guild_id, user_id, mc_id, mc_nome, mc_nome_norm, vinculado_em, visto_em) VALUES (?, ?, ?, ?, ?, 1, 1)",
            (G, uid, mc, nome, nome.lower()),
        )


def test_criar_cria_uma_vez_e_audita():
    async def corpo(b):
        await preparar_vinculos(b)
        g = guild_falso()
        bot = bot_de(b)
        with patch.object(cd, "enviar_log", AsyncMock()), patch.object(cd, "_staff_roles", AsyncMock(return_value=[])):
            r = await cd.processar(bot, g, cd.validar(PEDIDO))
            assert r["ok"] and r["estado"] == "criado" and r["vinculados"] == 2 and r["sem_vinculo"] == ["SemConta"]
            assert g.create_role.await_count == 2 and g.create_category.await_count == 1
            r2 = await cd.processar(bot, g, cd.validar(PEDIDO))  # segundo clique
            assert r2 == {"ok": True, "estado": "ja_existe"}
            assert g.create_role.await_count == 2 and g.create_category.await_count == 1  # nada duplicado
        regs = await b.auditoria_listar(G)
        assert [x["acao"] for x in regs] == ["cla_discord_criar"]

    com_banco(corpo)


def test_pedidos_simultaneos_nao_duplicam():
    async def corpo(b):
        await preparar_vinculos(b)
        g = guild_falso()
        with patch.object(cd, "enviar_log", AsyncMock()), patch.object(cd, "_staff_roles", AsyncMock(return_value=[])):
            rs = await asyncio.gather(*[cd.processar(bot_de(b), g, cd.validar(PEDIDO)) for _ in range(4)])
        assert sorted(r["estado"] for r in rs) == ["criado", "ja_existe", "ja_existe", "ja_existe"]
        assert g.create_category.await_count == 1

    com_banco(corpo)


def test_recusas():
    async def corpo(b):
        await preparar_vinculos(b)
        g = guild_falso()
        bot = bot_de(b)
        assert (await cd.processar(bot, g, cd.validar({**PEDIDO, "nivel": 6})))["erro"] == "nivel_baixo"
        assert (await cd.processar(bot, g, cd.validar({**PEDIDO, "por": {"id": "p2", "nome": "Ana"}})))["erro"] == "so_lider"
        assert (await cd.processar(bot, g, cd.validar({**PEDIDO, "dono": {"id": "p3", "nome": "SemConta"}, "por": {"id": "p3", "nome": "x"}})))["erro"] == "dono_sem_vinculo"
        assert g.create_role.await_count == 0
        regs = await b.auditoria_listar(G)
        assert any(r["resultado"] == "negado" for r in regs)  # tentativa de quem não é líder fica registrada

    com_banco(corpo)


def test_falha_no_meio_desfaz_tudo():
    async def corpo(b):
        await preparar_vinculos(b)
        g = guild_falso()
        g.create_category = AsyncMock(side_effect=discord.Forbidden(MagicMock(status=403), "x"))
        with patch.object(cd, "_staff_roles", AsyncMock(return_value=[])):
            r = await cd.processar(bot_de(b), g, cd.validar(PEDIDO))
        assert r == {"ok": False, "erro": "sem_permissao"}
        assert await b.cla_dc_obter(G, "k1") is None  # linha apagada: o próximo clique recomeça limpo
        assert (await b.auditoria_listar(G))[0]["resultado"] == "falha"

    com_banco(corpo)


# ------------------------------------------------------------------ auditoria imutável
def test_auditoria_nao_deixa_editar_nem_apagar():
    async def corpo(b):
        i = await b.auditar(G, ator_tipo="discord", ator_id=5, acao="teste", alvo_tipo="jogador", alvo_id="x")
        assert i > 0
        for sql in ("UPDATE auditoria SET acao = 'x'", "DELETE FROM auditoria"):
            try:
                await b._exec(sql)
            except sqlite3.Error as e:
                assert "imutavel" in str(e)
            else:
                raise AssertionError(f"{sql} deveria falhar")
        assert (await b.auditoria_listar(G, alvo_id="x"))[0]["acao"] == "teste"

    com_banco(corpo)


def test_auditoria_pagina_e_nunca_levanta():
    async def corpo(b):
        for n in range(7):
            await b.auditar(G, ator_tipo="sistema", acao=f"a{n}")
        p1 = await b.auditoria_listar(G, limite=3)
        p2 = await b.auditoria_listar(G, antes_de=p1[-1]["id"], limite=3)
        assert [r["acao"] for r in p1] == ["a6", "a5", "a4"] and [r["acao"] for r in p2] == ["a3", "a2", "a1"]
        assert await b.auditar(G, ator_tipo="invalido", acao="x") == 0  # CHECK recusa, mas não derruba quem auditava

    com_banco(corpo)


# ------------------------------------------------------------------ lado do jogo
def test_addon_botao_so_lider_nivel_7_e_rota_liberada_na_ponte():
    js = (RAIZ / "addon" / "vulpus_bp" / "scripts" / "sistemas" / "cla_discord.js").read_text(encoding="utf-8")
    clas = (RAIZ / "addon" / "vulpus_bp" / "scripts" / "sistemas" / "clas.js").read_text(encoding="utf-8")
    ponte = (RAIZ / "addon" / "vulpus_ponte_bp" / "scripts" / "main.js").read_text(encoding="utf-8")
    assert "NIVEL_CANAL_DISCORD = 7" in js and cd.NIVEL_MINIMO == 7
    assert "cla.dono === player.id && cla.nivel >= NIVEL_CANAL_DISCORD" in clas
    assert "cla\\/discord" in ponte
    assert "claTemCanal(cla.id)" in js and "so_lider" in js


# ------------------------------------------------------------------ central da administração
def test_central_carrega_e_conta_sem_erro():
    from cogs import central_adm

    async def corpo(b):
        await b.auditar(G, ator_tipo="discord", ator_id=1, ator_nome="Luiz", acao="ban", alvo_nome="X", antes="a", depois="b", motivo="m")
        n = await central_adm.numeros(SimpleNamespace(banco=b), G)
        assert n["auditoria_24h"] == 1 and n["banidos"] == 0 and n["vinculados"] == 0
        linhas = await b.auditoria_listar(G)
        assert "ban" in central_adm.linha_auditoria(linhas[0])
        assert central_adm.embed_auditoria(linhas).description

    com_banco(corpo)
    import config
    assert "central_adm" not in config.COGS_PADRAO  # saiu da Kiza; o módulo fica no código
