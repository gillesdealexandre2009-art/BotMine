"""Silêncio (mute) do jogo registrado no bot: evento autenticado, idempotência, caso, auditoria e chat do Discord para o jogo.
O bot só REGISTRA; nada aqui muta ninguém no Discord. Discord e BedHost são simulados (fakes), nunca reais."""
import asyncio
import os
import tempfile
import time
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import discord
from aiohttp.test_utils import TestClient, TestServer

import textos
from cogs import moderacao
from cogs_minecraft.ponte import Ponte, validar_evento
from database import Banco

G, U, STAFF_ID = 1, 10, 99
TOKEN = "segredo-de-teste"
AUTH = {"Authorization": f"Bearer {TOKEN}"}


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


def bot_falso(b):
    return SimpleNamespace(banco=b, user=SimpleNamespace(id=777), get_guild=lambda i: None)


def guild_falso():
    g = MagicMock(spec=discord.Guild)
    g.id = G
    return g


async def vincular(b, user_id=U, mc_id="id-1", nome="Toxeque"):
    await b._exec(
        "INSERT INTO mc_vinculos (guild_id, user_id, mc_id, mc_nome, mc_nome_norm, vinculado_em, visto_em) VALUES (?, ?, ?, ?, ?, 1, 1)",
        (G, user_id, mc_id, nome, nome.lower()),
    )


EV = {"t": "mute", "k": "abc123xyz", "nome": "Toxeque", "id": "id-1", "por": "Luiz", "motivo": "spam", "dur": 1800}


# ------------------------------------------------------------------ validação do evento
def test_evento_mute_valido_e_limpo():
    ev = validar_evento({**EV, "ate": int(time.time() * 1000) + 1800_000, "nome": "§cToxeque\n"})
    assert ev is not None and ev["t"] == "mute" and ev["nome"] == "Toxeque" and ev["dur"] == 1800 and ev["k"] == "abc123xyz"


def test_evento_mute_sem_chave_valida_sem_prazo_ou_sem_identidade_e_recusado():
    assert validar_evento({k: v for k, v in EV.items() if k != "k"}) is None  # sem chave: não dá para evitar repetição
    assert validar_evento({**EV, "k": "a b"}) is None and validar_evento({**EV, "k": "abc"}) is None  # chave fora do formato
    assert validar_evento({**EV, "dur": 0}) is None  # silêncio sempre tem prazo
    assert validar_evento({**EV, "nome": "", "id": ""}) is None
    assert validar_evento({**EV, "dur": "x"}) is None and validar_evento({**EV, "dur": float("inf")}) is None
    assert validar_evento({**EV, "t": "mute_falso"}) is None


def test_evento_desmute_nao_exige_prazo_e_o_prazo_e_limitado_a_30_dias():
    assert validar_evento({**EV, "t": "desmute", "dur": 0}) is not None
    assert validar_evento({**EV, "dur": 10**9})["dur"] == 30 * 86400


# ------------------------------------------------------------------ fim do silêncio (cálculo)
def test_expira_do_mute_usa_o_fim_do_jogo_quando_coerente():
    agora = 1_000_000_000
    assert moderacao.expira_do_mute((agora + 600) * 1000, 600, agora) == agora + 600
    assert moderacao.expira_do_mute(0, 600, agora) == agora + 600  # jogo não mandou o fim
    assert moderacao.expira_do_mute((agora + 99 * 86400) * 1000, 600, agora) == agora + 600  # fim absurdo: usa a duração
    assert moderacao.expira_do_mute((agora - 30 * 86400) * 1000, 600, agora) == agora + 600  # relógio muito atrasado
    assert moderacao.expira_do_mute(0, 10**9, agora) == agora + 30 * 86400  # nunca acima de 30 dias


# ------------------------------------------------------------------ idempotência no banco
def test_reserva_de_evento_novo_feito_e_em_curso():
    async def corpo(b):
        assert await b.mc_evento_reservar(G, "k1", "mute") == "novo"
        assert await b.mc_evento_reservar(G, "k1", "mute") == "em_curso"  # ainda processando
        await b.mc_evento_concluir(G, "k1")
        assert await b.mc_evento_reservar(G, "k1", "mute") == "feito"  # concluída: repetir é inofensivo
        await b.mc_evento_liberar(G, "k1")  # chave concluída nunca é solta
        assert await b.mc_evento_reservar(G, "k1", "mute") == "feito"
        assert await b.mc_evento_reservar(G, "k2", "mute") == "novo"
        await b.mc_evento_liberar(G, "k2")  # falhou no meio: solta para a repetição tentar de novo
        assert await b.mc_evento_reservar(G, "k2", "mute") == "novo"

    com_banco(corpo)


def test_reserva_velha_em_curso_e_assumida_uma_vez_so():
    async def corpo(b):
        assert await b.mc_evento_reservar(G, "k1", "mute") == "novo"
        await b._exec("UPDATE mc_eventos_vistos SET criado_em = criado_em - 1000 WHERE chave = 'k1'")  # o bot caiu no meio, há muito tempo
        assert await b.mc_evento_reservar(G, "k1", "mute") == "novo"
        assert await b.mc_evento_reservar(G, "k1", "mute") == "em_curso"  # só um processamento assume

    com_banco(corpo)


def test_mute_renovado_encerra_o_antigo_e_so_um_fica_em_vigor():
    async def corpo(b):
        depois = int(time.time()) + 600
        await b.mc_mute_registrar(G, mc_id="id-1", mc_nome="Toxeque", motivo="a", aplicado_por="x", expira_em=depois)
        await b.mc_mute_registrar(G, mc_id="id-1", mc_nome="Toxeque", motivo="b", aplicado_por="x", expira_em=depois + 600)
        assert len(await b.mc_mutes_ativos(G)) == 1
        todos = await b._todos("SELECT * FROM mc_mutes ORDER BY id")
        assert len(todos) == 2 and todos[0]["ativo"] == 0 and todos[0]["encerrado_motivo"] == "renovado"  # nada se apaga

    com_banco(corpo)


def test_mute_vencido_nao_vale_mesmo_com_ativo_1():
    async def corpo(b):
        await b.mc_mute_registrar(G, mc_nome="Toxeque", motivo="a", aplicado_por="x", expira_em=int(time.time()) - 5)
        assert await b.mc_mute_ativo_de(G, nome="toxeque") is None

    com_banco(corpo)


# ------------------------------------------------------------------ registro no bot
def test_mute_pelo_jogo_registra_lista_caso_e_auditoria_e_repetir_nao_duplica():
    async def corpo(b):
        await vincular(b)
        bot, g = bot_falso(b), guild_falso()
        caso = AsyncMock(return_value=7)
        with patch.object(moderacao, "registrar_caso", caso):
            r = await moderacao.mute_pelo_jogo(bot, g, chave="chave0001", nick="Toxeque", mc_id="id-1", motivo="spam", por_nome="Luiz", duracao_s=1800)
            assert r["estado"] == "mutado" and r["numero"] == 7 and r["user_id"] == U
            r2 = await moderacao.mute_pelo_jogo(bot, g, chave="chave0001", nick="Toxeque", mc_id="id-1", motivo="spam", por_nome="Luiz", duracao_s=1800)
            assert r2["estado"] == "repetido"  # operação duplicada: mesmo aceite, nada novo
            assert caso.await_count == 1
        linha = await b.mc_mute_ativo_de(G, user_id=U)
        assert linha is not None and linha["caso_numero"] == 7 and linha["aplicado_por"] == "Luiz"
        aud = await b.auditoria_listar(G)
        assert len(aud) == 1 and aud[0]["acao"] == "mute" and aud[0]["resultado"] == "ok" and aud[0]["ator_tipo"] == "jogo"
        g.timeout.assert_not_called() if hasattr(g, "timeout") else None  # nada de punição no Discord

    com_banco(corpo)


def test_falha_do_caso_depois_do_registro_nao_vira_falha_e_fica_auditada():
    async def corpo(b):
        bot, g = bot_falso(b), guild_falso()
        with patch.object(moderacao, "registrar_caso", AsyncMock(side_effect=RuntimeError("canal sumiu"))):
            r = await moderacao.mute_pelo_jogo(bot, g, chave="chave0002", nick="Fulano", motivo="m", por_nome="Luiz", duracao_s=600)
        assert r["estado"] == "mutado" and r["numero"] == 0  # o silêncio vale e o jogo recebe o aceite
        assert await b.mc_mute_ativo_de(G, nome="fulano") is not None
        aud = await b.auditoria_listar(G)
        assert aud[0]["resultado"] == "falha" and "caso não gravado" in aud[0]["depois"]  # a inconsistência fica registrada para recuperação
        assert await b.mc_evento_reservar(G, "chave0002", "mute") == "feito"

    com_banco(corpo)


def test_falha_do_banco_antes_da_lista_solta_a_chave_para_o_jogo_repetir():
    async def corpo(b):
        bot, g = bot_falso(b), guild_falso()
        with patch.object(b, "mc_mute_registrar", AsyncMock(side_effect=RuntimeError("banco indisponível"))):
            try:
                await moderacao.mute_pelo_jogo(bot, g, chave="chave0003", nick="Fulano", motivo="m", por_nome="Luiz", duracao_s=600)
                assert False, "devia levantar"
            except RuntimeError:
                pass
        with patch.object(moderacao, "registrar_caso", AsyncMock(return_value=1)):
            r = await moderacao.mute_pelo_jogo(bot, g, chave="chave0003", nick="Fulano", motivo="m", por_nome="Luiz", duracao_s=600)
        assert r["estado"] == "mutado"  # a repetição do jogo funcionou

    com_banco(corpo)


def test_desmute_encerra_registra_e_repetir_nao_duplica():
    async def corpo(b):
        bot, g = bot_falso(b), guild_falso()
        with patch.object(moderacao, "registrar_caso", AsyncMock(return_value=3)) as caso:
            await moderacao.mute_pelo_jogo(bot, g, chave="chave0004", nick="Fulano", motivo="m", por_nome="Luiz", duracao_s=600)
            r = await moderacao.desmute_pelo_jogo(bot, g, chave="chave0005", nick="Fulano", por_nome="Luiz")
            assert r["estado"] == "desmutado"
            assert (await moderacao.desmute_pelo_jogo(bot, g, chave="chave0005", nick="Fulano", por_nome="Luiz"))["estado"] == "repetido"
            assert caso.await_count == 2  # um do mute, um do desmute
        assert await b.mc_mute_ativo_de(G, nome="fulano") is None
        linha = await b._um("SELECT * FROM mc_mutes WHERE mc_nome_norm = 'fulano'")
        assert linha["ativo"] == 0 and linha["encerrado_por"] == "Luiz"  # a linha fica no histórico

    com_banco(corpo)


def test_desmute_sem_silencio_registrado_so_audita():
    async def corpo(b):
        bot, g = bot_falso(b), guild_falso()
        with patch.object(moderacao, "registrar_caso", AsyncMock(return_value=1)) as caso:
            r = await moderacao.desmute_pelo_jogo(bot, g, chave="chave0006", nick="Ninguem", por_nome="Luiz")
        assert r["estado"] == "sem_registro" and caso.await_count == 0
        aud = await b.auditoria_listar(G)
        assert aud[0]["acao"] == "desmute" and "sem silêncio registrado" in aud[0]["antes"]

    com_banco(corpo)


# ------------------------------------------------------------------ rota autenticada (HTTP de verdade, banco de verdade, Discord simulado)
async def _montar(tmp_path):
    os.environ["MC_BRIDGE_TOKEN"] = TOKEN
    os.environ.pop("MC_GUILD_ID", None)
    banco = Banco(str(tmp_path / "t.db"))
    await banco.conectar()
    guild = SimpleNamespace(id=G, get_member=lambda uid: None)
    bot = SimpleNamespace(banco=banco, guilds=[guild], get_guild=lambda _g: guild, get_cog=lambda _n: None, get_channel=lambda _c: None, fetch_channel=AsyncMock(return_value=None), user=SimpleNamespace(id=777))
    ponte = Ponte(bot)  # type: ignore[arg-type]
    cliente = TestClient(TestServer(ponte.criar_app()))
    await cliente.start_server()
    return banco, cliente, ponte


def test_rota_sem_token_nao_gera_registro_e_com_token_aceita_uma_vez(tmp_path):
    async def c():
        banco, cliente, _ = await _montar(tmp_path)
        try:
            with patch.object(moderacao, "registrar_caso", AsyncMock(return_value=9)) as caso:
                sem = await cliente.post("/mc/eventos", json={"eventos": [EV]})
                assert sem.status == 401
                errado = await cliente.post("/mc/eventos", json={"eventos": [EV]}, headers={"Authorization": "Bearer outro"})
                assert errado.status == 401
                assert await banco.mc_mute_ativo_de(G, nome="toxeque") is None and caso.await_count == 0  # não autenticado não pune nem registra
                r1 = await (await cliente.post("/mc/eventos", json={"eventos": [EV]}, headers=AUTH)).json()
                assert r1["ok"] is True and r1["mute_ok"] == ["abc123xyz"]
                r2 = await (await cliente.post("/mc/eventos", json={"eventos": [EV]}, headers=AUTH)).json()
                assert r2["mute_ok"] == ["abc123xyz"]  # o jogo repetiu: o aceite volta, nada novo é gravado
                assert caso.await_count == 1 and len(await banco.mc_mutes_ativos(G)) == 1
                d = await (await cliente.post("/mc/eventos", json={"eventos": [{**EV, "t": "desmute", "k": "chavedesm1"}]}, headers=AUTH)).json()
                assert d["mute_ok"] == ["chavedesm1"] and await banco.mc_mute_ativo_de(G, nome="toxeque") is None
        finally:
            await cliente.close()
            await banco.fechar()

    asyncio.run(c())


def test_rota_nao_aceita_o_que_nao_registrou(tmp_path):
    async def c():
        banco, cliente, _ = await _montar(tmp_path)
        try:
            with patch.object(banco, "mc_mute_registrar", AsyncMock(side_effect=RuntimeError("banco indisponível"))):
                r = await (await cliente.post("/mc/eventos", json={"eventos": [EV]}, headers=AUTH)).json()
            assert r["mute_ok"] == []  # sem aceite o jogo repete mais tarde
            with patch.object(moderacao, "registrar_caso", AsyncMock(return_value=2)):
                r = await (await cliente.post("/mc/eventos", json={"eventos": [EV]}, headers=AUTH)).json()
            assert r["mute_ok"] == ["abc123xyz"]
        finally:
            await cliente.close()
            await banco.fechar()

    asyncio.run(c())


# ------------------------------------------------------------------ chat do Discord -> jogo
def test_discord_silenciado_pela_identidade_e_nao_pelo_apelido(tmp_path):
    async def c():
        banco, cliente, ponte = await _montar(tmp_path)
        try:
            await vincular(banco)
            depois = int(time.time()) + 600
            # silêncio gravado só com o nick do jogo (sem user_id): o vínculo liga a pessoa do Discord
            await banco.mc_mute_registrar(G, mc_nome="Toxeque", motivo="spam", aplicado_por="Luiz", expira_em=depois)
            assert await ponte.silencio_do_discord(G, U) is not None
            assert await ponte.silencio_do_discord(G, 555) is None  # outra pessoa, mesmo apelido: livre
            # silêncio gravado só com o id da conta
            await banco._exec("DELETE FROM mc_mutes")
            await banco.mc_mute_registrar(G, mc_id="id-1", motivo="spam", aplicado_por="Luiz", expira_em=depois)
            assert await ponte.silencio_do_discord(G, U) is not None
            # sem vínculo e sem user_id no silêncio: não há como ligar a conta, então não barra
            await banco._exec("DELETE FROM mc_vinculos")
            assert await ponte.silencio_do_discord(G, U) is None
        finally:
            await cliente.close()
            await banco.fechar()

    asyncio.run(c())


def mensagem_falsa(user_id, texto="oi"):
    autor = MagicMock(spec=discord.Member)
    autor.id, autor.bot, autor.display_name, autor.name = user_id, False, "Toxeque", "toxeque"
    m = MagicMock(spec=discord.Message)
    m.author, m.guild, m.attachments, m.clean_content = autor, SimpleNamespace(id=G), [], texto
    m.channel = SimpleNamespace(id=4321)
    m.add_reaction, m.reply = AsyncMock(), AsyncMock()
    return m


def test_mensagem_do_discord_de_silenciado_nao_vai_para_o_jogo_e_avisa_uma_vez_por_minuto(tmp_path):
    async def c():
        banco, cliente, ponte = await _montar(tmp_path)
        try:
            await vincular(banco)
            await banco.set_config(G, "canal_mc_chat", "4321")
            await banco.mc_mute_registrar(G, user_id=U, mc_nome="Toxeque", motivo="spam", aplicado_por="Luiz", expira_em=int(time.time()) + 600)
            m1 = mensagem_falsa(U)
            await ponte.on_message(m1)
            assert await banco.mc_chat_ultimo(G) == 0  # nada entrou na fila do jogo
            m1.add_reaction.assert_awaited_once_with("🔇")
            m1.reply.assert_awaited_once()
            assert m1.reply.await_args.args[0] == textos.MC_SILENCIADO_DISCORD
            m2 = mensagem_falsa(U)
            await ponte.on_message(m2)
            m2.add_reaction.assert_awaited_once()
            m2.reply.assert_not_called()  # o aviso não vira spam
            livre = mensagem_falsa(555, "oi de novo")
            await ponte.on_message(livre)
            assert await banco.mc_chat_ultimo(G) > 0  # quem não está silenciado continua falando
        finally:
            await cliente.close()
            await banco.fechar()

    asyncio.run(c())


def test_falha_do_banco_na_consulta_nao_trava_o_chat(tmp_path):
    async def c():
        banco, cliente, ponte = await _montar(tmp_path)
        try:
            with patch.object(banco, "mc_vinculo_de_usuario", AsyncMock(side_effect=RuntimeError("fora do ar"))):
                assert await ponte.silencio_do_discord(G, U) is None
        finally:
            await cliente.close()
            await banco.fechar()

    asyncio.run(c())
