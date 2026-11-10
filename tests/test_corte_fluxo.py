"""Fluxo da Corte com fakes do Discord e banco de verdade: proposta, 2ª aprovação, aplicação, fila do jogo e resultado vindo do jogo."""
import asyncio
import json
import os
import tempfile
from types import SimpleNamespace

from cogs.corte import Corte
from database import Banco

G = 1


class Resp:
    def __init__(self):
        self.msgs = []
        self._feito = False

    def is_done(self):
        return self._feito

    async def send_message(self, *a, **k):
        self._feito = True
        self.msgs.append(k.get("content") or "")

    async def defer(self, **k):
        self._feito = True

    async def send_modal(self, modal):
        self._feito = True
        self.msgs.append("modal")


def interacao(uid, guild):
    r = Resp()
    f = SimpleNamespace(msgs=[])

    async def send(*a, **k):
        f.msgs.append(k.get("content") or (a[0] if a else ""))

    f.send = send
    return SimpleNamespace(user=SimpleNamespace(id=uid, __str__=lambda s: f"u{uid}"), guild=guild, response=r, followup=f, message=None, channel=None)


def com_cog(corpo, permite=True):
    async def run():
        with tempfile.TemporaryDirectory() as d:
            b = Banco(os.path.join(d, "t.db"))
            await b.conectar()
            try:
                bot = SimpleNamespace(banco=b, user=SimpleNamespace(id=999))
                cog = Corte(bot)

                async def _permite(membro, permissao):
                    return permite

                cog._permite = _permite  # type: ignore[method-assign]
                guild = SimpleNamespace(id=G, get_channel=lambda i: None, get_member=lambda i: None, me=None)
                await corpo(cog, b, guild)
            finally:
                await b.fechar()

    asyncio.run(run())


async def nova_corte(b):
    cid, num = await b.corte_criar(G, acusado_nick="Raposo", acusado_user_id=0, infracao="dupe", resumo="r", aberta_por=1)
    await b.corte_atualizar(cid, canal_id=123)
    return await b.corte_obter(cid)


def test_medida_do_jogo_vai_para_a_fila_e_o_resultado_do_jogo_fecha_a_sentenca():
    async def corpo(cog, b, guild):
        corte = await nova_corte(b)
        sid = await b.sentenca_criar(corte["id"], medida="confisco", duracao_s=0, detalhes="diamond:3", motivo="itens duplicados", grave=False, proposta_por=1)
        await b.sentenca_decidir(sid, "aprovada", 1)
        quem = SimpleNamespace(id=1, __str__=lambda s: "staff")
        texto = await cog.aplicar(guild, corte, await b.sentenca_obter(sid), quem)
        assert "fila do jogo" in texto
        pend = await b.acoes_pendentes(G)
        assert len(pend) == 1 and pend[0]["tipo"] == "confisco" and json.loads(pend[0]["dados"])["itens"] == [{"id": "minecraft:diamond", "qtd": 3}]
        assert (await b.sentenca_obter(sid))["estado"] == "aprovada"  # só vira "aplicada" quando o jogo confirmar
        # o jogo responde
        assert await b.acao_resultado(pend[0]["id"], "aplicada", "removeu 3", [{"id": "minecraft:diamond", "qtd": 3}])
        await cog.resultado_acao(guild, await b.acao_obter(pend[0]["id"]), "aplicada", "removeu 3", [{"id": "minecraft:diamond", "qtd": 3}])
        assert (await b.sentenca_obter(sid))["estado"] == "aplicada"
        assert any(r["acao"] == "jogo_confisco" for r in await b.auditoria_listar(G))
        casos = await b._todos("SELECT tipo FROM casos WHERE guild_id = ?", (G,))
        assert [c["tipo"] for c in casos] == ["confisco"]

    com_cog(corpo)


def test_liberar_prisao_cancela_a_prisao_pendente():
    async def corpo(cog, b, guild):
        corte = await nova_corte(b)
        await b.acao_criar(G, tipo="prisao", alvo_nome="raposo", dados={"duracao_s": 600})
        sid = await b.sentenca_criar(corte["id"], medida="liberar_prisao", duracao_s=0, detalhes="", motivo="já cumpriu o necessário", grave=False, proposta_por=1)
        await cog.aplicar(guild, corte, await b.sentenca_obter(sid), SimpleNamespace(id=1, __str__=lambda s: "staff"))
        tipos = [a["tipo"] for a in await b.acoes_pendentes(G)]
        assert tipos == ["liberar_prisao"]  # a prisão pendente foi cancelada

    com_cog(corpo)


def test_medida_manual_e_advertencia_nao_vao_para_o_jogo():
    async def corpo(cog, b, guild):
        corte = await nova_corte(b)
        quem = SimpleNamespace(id=1, __str__=lambda s: "staff")
        for medida in ("advertencia", "restricao", "restauracao"):
            sid = await b.sentenca_criar(corte["id"], medida=medida, duracao_s=0, detalhes="", motivo="motivo bem escrito", grave=False, proposta_por=1)
            await cog.aplicar(guild, corte, await b.sentenca_obter(sid), quem)
            assert (await b.sentenca_obter(sid))["estado"] == "aplicada"
        assert await b.acoes_pendentes(G) == []

    com_cog(corpo)


def test_segunda_aprovacao_proponente_nao_aprova_e_so_um_decide():
    async def corpo(cog, b, guild):
        corte = await nova_corte(b)
        await b.prova_add(corte["id"], 1, "link", "https://x.com/v")
        sid = await b.sentenca_criar(corte["id"], medida="limpeza_inventario", duracao_s=0, detalhes="", motivo="dupe sistemático comprovado", grave=True, proposta_por=1)
        # quem propôs tenta aprovar
        i1 = interacao(1, guild)
        await cog.decidir(i1, sid, aprovar=True)
        assert (await b.sentenca_obter(sid))["estado"] == "proposta" and any("propôs" in m for m in i1.response.msgs)
        # outro admin sem permissão
        cog._permite = lambda membro, permissao: asyncio.sleep(0, result=False)  # type: ignore[method-assign]
        i2 = interacao(2, guild)
        await cog.decidir(i2, sid, aprovar=True)
        assert (await b.sentenca_obter(sid))["estado"] == "proposta"
        # outro admin com permissão aprova: vai para a fila do jogo
        cog._permite = lambda membro, permissao: asyncio.sleep(0, result=True)  # type: ignore[method-assign]
        i3 = interacao(3, guild)
        await cog.decidir(i3, sid, aprovar=True)
        s = await b.sentenca_obter(sid)
        assert s["estado"] == "aprovada" and s["decidida_por"] == 3
        assert [a["tipo"] for a in await b.acoes_pendentes(G)] == ["limpeza_inventario"]
        # segundo clique (alguém mais): já decidida
        i4 = interacao(4, guild)
        await cog.decidir(i4, sid, aprovar=False, nota="tarde demais")
        assert (await b.sentenca_obter(sid))["estado"] == "aprovada"
        assert any(r["acao"] == "corte_aprovacao" for r in await b.auditoria_listar(G))

    com_cog(corpo)


def test_sem_prova_nao_aprova_e_recusa_nao_aplica_nada():
    async def corpo(cog, b, guild):
        corte = await nova_corte(b)
        sid = await b.sentenca_criar(corte["id"], medida="ban", duracao_s=0, detalhes="", motivo="acusação sem nenhuma prova", grave=True, proposta_por=1)
        i = interacao(2, guild)
        await cog.decidir(i, sid, aprovar=True)
        assert (await b.sentenca_obter(sid))["estado"] == "proposta" and any("provas" in m for m in i.response.msgs)
        i2 = interacao(2, guild)
        await cog.decidir(i2, sid, aprovar=False, nota="sem provas suficientes")
        assert (await b.sentenca_obter(sid))["estado"] == "recusada"
        assert await b.acoes_pendentes(G) == []

    com_cog(corpo)
