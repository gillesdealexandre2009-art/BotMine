"""Incidentes (denúncias, alertas dos detectores, investigações) e histórico de blocos: regras, banco, rotas da ponte, anti-spam e retenção.

Rode com:  pytest -q tests/test_incidentes.py
"""
import asyncio
import os
import time
from types import SimpleNamespace

from aiohttp.test_utils import TestClient, TestServer

from cogs.incidentes import BotaoIncidente, embed_incidente, formatar_dados, linha_bloco, linha_historico, view_incidente
from database import Banco
from utils import incidentes as r

G = 1
TOKEN = "segredo-de-teste"
AUTH = {"Authorization": f"Bearer {TOKEN}"}


def rodar(c):
    return asyncio.run(c())


def den(**kw):
    base = {
        "origem": "denuncia",
        "categoria": "xray",
        "denunciante": {"id": "mc-1", "nome": "Ana"},
        "alvo": {"id": "mc-2", "nome": "Bia"},
        "descricao": "Vi a pessoa indo direto aos diamantes",
        "contexto": {"dim": "minecraft:overworld", "x": 10, "y": 64, "z": -20},
    }
    base.update(kw)
    return base


# ------------------------------------------------------------------ regras puras
def test_limpar_tira_codigos_controle_e_menções():
    assert r.limpar("§cOlá\x00  mundo‮ @everyone", 50) == "Olá mundo @​everyone"
    assert r.limpar("a" * 500, 300) == "a" * 300 and r.limpar(None, 10) == "" and r.limpar(12, 10) == ""


def test_estados_e_justificativa():
    assert r.estado_pode_ir("pendente", "em_analise", "") == (True, "")
    assert r.estado_pode_ir("em_analise", "confirmada", "") == (False, "falta_justificativa")
    assert r.estado_pode_ir("em_analise", "confirmada", "vi o vídeo") == (True, "")
    assert r.estado_pode_ir("pendente", "pendente", "") == (False, "mesmo_estado")
    assert r.estado_pode_ir("pendente", "banido", "x" * 10) == (False, "estado_invalido")
    assert "banido" not in r.ESTADOS and set(r.ESTADOS_CONCLUSAO) <= set(r.ESTADOS)


def test_validar_denuncia_boa_e_ruins():
    ok, motivo = r.validar_incidente(den())
    assert motivo == "" and ok["denunciante_id"] == "mc-1" and ok["alvo_nome"] == "Bia" and ok["dados"]["x"] == 10 and ok["confianca"] == ""
    assert r.validar_incidente(den(categoria="banir"))[1] == "categoria_invalida"
    assert r.validar_incidente(den(origem="manual"))[1] == "origem_invalida"  # investigação manual não nasce no jogo
    assert r.validar_incidente(den(alvo={"id": "mc-1", "nome": "Ana"}))[1] == "propria"
    assert r.validar_incidente(den(descricao="curto"))[1] == "descricao_curta"
    assert r.validar_incidente(den(denunciante={"id": "!!", "nome": "Ana"}))[1] == "denunciante_invalido"
    assert r.validar_incidente(den(alvo={"id": "", "nome": ""}))[1] == "alvo_invalido"
    assert r.validar_incidente("lixo")[1] == "invalido"


def test_dado_do_cliente_nao_e_confiavel():
    inc, _ = r.validar_incidente(den(contexto={"dim": "../etc", "x": "10", "y": True, "z": 10**12, "ctx": "§a" + "x" * 500, "evil": 1}))
    assert inc["dados"] == {"ctx": "x" * 120}  # dimensão inválida, coordenadas fora do formato ou do limite e chave desconhecida somem


def test_alerta_automatico_exige_confianca_valida_e_nunca_confirmada():
    base = {"origem": "antixray", "categoria": "xray", "alvo": {"id": "mc-2", "nome": "Bia"}, "grupo": "xray:mc-2:2026-10-28", "dados": {"ocultos": 12, "total": 30}}
    ok, _ = r.validar_incidente({**base, "confianca": "indicio", "motivo": "muitos minérios ocultos"})
    assert ok["confianca"] == "indicio" and ok["grupo"] == "xray:mc-2:2026-10-28" and ok["dados"]["detector"] == {"ocultos": 12, "total": 30}
    assert r.validar_incidente({**base, "confianca": "padrao"})[0]["confianca"] == "padrao"
    assert r.validar_incidente({**base, "confianca": "confirmada"})[1] == "confianca_invalida"  # só a equipe confirma
    assert r.validar_incidente({**base})[1] == "confianca_invalida"
    assert r.validar_incidente({**base, "confianca": "indicio", "grupo": "Grupo Com Espaço!"})[0]["grupo"] == ""
    assert r.validar_incidente({**base, "alvo": {}, "confianca": "indicio"})[1] == "alvo_invalido"


def test_lote_de_blocos_descarta_item_ruim():
    bom = {"t": 1_760_000_000_000, "j": "mc-1", "n": "Ana", "a": "colocou", "b": "minecraft:chest", "d": "minecraft:overworld", "x": 1, "y": 2, "z": 3}
    itens = r.validar_lote_blocos(
        {
            "itens": [
                bom,
                {**bom, "a": "teletransportou"},
                {**bom, "b": "Chest; DROP"},
                {**bom, "x": "1"},
                {**bom, "x": 10**9},
                {**bom, "j": "", "n": ""},
                "lixo",
                {**bom, "t": "agora"},
            ]
        }
    )
    assert len(itens) == 3  # o bom, o de autoria desconhecida e o de hora inválida (vira "agora")
    assert itens[0][:5] == ("mc-1", "Ana", "colocou", "minecraft:chest", "minecraft:overworld") and itens[0][-1] == 1_760_000_000
    assert itens[1][0] == "" and itens[2][-1] == 0
    assert r.validar_lote_blocos({"itens": [bom] * 500}).__len__() == r.LIMITE_LOTE_BLOCOS and r.validar_lote_blocos([]) == []


# ------------------------------------------------------------------ banco
async def novo_banco(tmp_path):
    banco = Banco(str(tmp_path / "t.db"))
    await banco.conectar()
    return banco


def test_incidente_ciclo_de_vida_e_historico(tmp_path):
    async def c():
        b = await novo_banco(tmp_path)
        try:
            i, novo = await b.inc_criar(G, "denuncia", "xray", denunciante_id="mc-1", denunciante_nome="Ana", alvo_id="mc-2", alvo_nome="Bia", descricao="vi")
            assert novo and (await b.inc_obter(i))["estado"] == "pendente"
            assert await b.inc_mudar_estado(i, "confirmada", "Staff", "") == (False, "falta_justificativa")
            assert await b.inc_atribuir(i, 77, "Staff")
            assert (await b.inc_obter(i))["estado"] == "em_analise" and (await b.inc_obter(i))["responsavel_id"] == 77
            assert await b.inc_mudar_estado(i, "evidencia_insuficiente", "Staff", "sem vídeo nem registro de blocos") == (True, "")
            assert await b.inc_mudar_estado(i, "evidencia_insuficiente", "Staff", "x" * 10) == (False, "mesmo_estado")
            assert await b.inc_mudar_estado(999, "encerrada", "Staff", "x" * 10) == (False, "nao_existe")
            await b.inc_nota(i, "Staff", "conversei com o jogador")
            hist = await b.inc_historico(i)
            assert [h["acao"] for h in hist] == ["criou", "assumiu", "estado", "estado", "evidencia"]
            assert hist[3]["nota"].startswith("sem vídeo") and hist[3]["de"] == "em_analise" and hist[3]["para"] == "evidencia_insuficiente"
        finally:
            await b.fechar()

    rodar(c)


def test_alertas_do_mesmo_grupo_viram_um_incidente_aberto(tmp_path):
    async def c():
        b = await novo_banco(tmp_path)
        try:
            a, n1 = await b.inc_criar(G, "antixray", "xray", alvo_id="mc-2", alvo_nome="Bia", confianca="indicio", grupo="xray:mc-2:dia1", dados={"n": 1})
            a2, n2 = await b.inc_criar(G, "antixray", "xray", alvo_id="mc-2", alvo_nome="Bia", confianca="padrao", grupo="xray:mc-2:dia1", dados={"n": 2})
            assert (a2, n1, n2) == (a, True, False)
            assert len(await b.inc_evidencias(a)) == 1  # o segundo alerta virou evidência do servidor
            assert (await b.inc_evidencias(a))[0]["fonte"] == "servidor"
            await b.inc_mudar_estado(a, "encerrada", "Staff", "falso positivo recorrente")
            a3, n3 = await b.inc_criar(G, "antixray", "xray", alvo_id="mc-2", alvo_nome="Bia", confianca="indicio", grupo="xray:mc-2:dia1")
            assert n3 and a3 != a  # incidente encerrado não recebe mais alertas: abre outro
            outro, n4 = await b.inc_criar(G, "antixray", "xray", alvo_id="mc-3", alvo_nome="Caio", confianca="indicio", grupo="xray:mc-3:dia1")
            assert n4 and outro not in (a, a3)
        finally:
            await b.fechar()

    rodar(c)


def test_relacionar_e_duplicada_mantem_os_registros(tmp_path):
    async def c():
        b = await novo_banco(tmp_path)
        try:
            a, _ = await b.inc_criar(G, "denuncia", "dupe", denunciante_id="x1", denunciante_nome="A", alvo_nome="Bia", descricao="descrição longa 1")
            d, _ = await b.inc_criar(G, "denuncia", "dupe", denunciante_id="x2", denunciante_nome="B", alvo_nome="Bia", descricao="descrição longa 2")
            e, _ = await b.inc_criar(G, "antidupe", "dupe", alvo_nome="Bia", confianca="indicio")
            assert await b.inc_relacionar(a, e, "Staff") == "ok" and await b.inc_relacionar(e, a, "Staff") == "ja_ligados"
            assert await b.inc_relacionar(a, a, "Staff") == "mesmo" and await b.inc_relacionar(a, 999, "Staff") == "nao_existe"
            assert await b.inc_duplicada(d, a, "Staff") == "ok"
            dup = await b.inc_obter(d)
            assert dup["estado"] == "encerrada" and dup["duplicado_de"] == a and dup["descricao"] == "descrição longa 2"  # registro original intacto
            assert {int(x["id"]) for x in await b.inc_relacionados(a)} == {e, d}
            assert (await b.inc_historico(d))[-1]["nota"] == f"duplicada do incidente #{a}"
        finally:
            await b.fechar()

    rodar(c)


def test_listar_filtra_por_estado_categoria_jogador_e_periodo(tmp_path):
    async def c():
        b = await novo_banco(tmp_path)
        try:
            a, _ = await b.inc_criar(G, "denuncia", "xray", denunciante_id="x1", denunciante_nome="A", alvo_nome="Bia", descricao="descrição longa 1")
            d, _ = await b.inc_criar(G, "denuncia", "dupe", denunciante_id="x1", denunciante_nome="A", alvo_nome="Caio", descricao="descrição longa 2")
            await b.inc_mudar_estado(d, "encerrada", "Staff", "resolvido")
            assert [int(x["id"]) for x in await b.inc_listar(G)] == [d, a]
            assert [int(x["id"]) for x in await b.inc_listar(G, estados=["pendente"])] == [a]
            assert [int(x["id"]) for x in await b.inc_listar(G, categoria="dupe")] == [d]
            assert [int(x["id"]) for x in await b.inc_listar(G, alvo="  bia ")] == [a]
            assert await b.inc_listar(G, desde=int(time.time()) + 60) == []
            assert await b.inc_listar(2) == []  # outro servidor não vê
        finally:
            await b.fechar()

    rodar(c)


def test_aviso_ao_denunciante_nao_revela_o_resultado(tmp_path):
    async def c():
        b = await novo_banco(tmp_path)
        try:
            a, _ = await b.inc_criar(G, "denuncia", "xray", denunciante_id="mc-1", denunciante_nome="Ana", alvo_nome="Bia", descricao="descrição longa 1")
            assert await b.inc_avisos_pendentes(G, "mc-1") == []  # ainda pendente
            await b.inc_atribuir(a, 7, "Staff")
            assert await b.inc_avisos_pendentes(G, "mc-1") == []  # em análise: sem aviso
            await b.inc_mudar_estado(a, "nao_confirmada", "Staff", "não encontrei nada")
            avisos = await b.inc_avisos_pendentes(G, "mc-1")
            assert [(int(x["id"])) for x in avisos] == [a]
            await b.inc_marcar_avisados([a])
            assert await b.inc_avisos_pendentes(G, "mc-1") == []
            await b.inc_mudar_estado(a, "em_analise", "Staff", "")  # reaberto
            await b.inc_mudar_estado(a, "encerrada", "Staff", "decisão final")
            assert [int(x["id"]) for x in await b.inc_avisos_pendentes(G, "mc-1")] == [a]  # avisa de novo quando conclui de novo
        finally:
            await b.fechar()

    rodar(c)


def test_anonimizar_incidentes_encerrados_velhos(tmp_path):
    async def c():
        b = await novo_banco(tmp_path)
        try:
            a, _ = await b.inc_criar(G, "denuncia", "xray", denunciante_id="mc-1", denunciante_nome="Ana", alvo_nome="Bia", descricao="descrição longa 1")
            aberto, _ = await b.inc_criar(G, "denuncia", "xray", denunciante_id="mc-3", denunciante_nome="Dan", alvo_nome="Eva", descricao="descrição longa 2")
            await b.inc_mudar_estado(a, "encerrada", "Staff", "resolvido")
            assert await b.inc_anonimizar(int(time.time()) - 3600) == 0  # recente: não mexe
            assert await b.inc_anonimizar(int(time.time()) + 3600) == 1  # velho: só o encerrado
            velho = await b.inc_obter(a)
            assert velho["denunciante_id"] == "" and velho["descricao"] == "" and velho["alvo_nome"] == "Bia" and velho["estado"] == "encerrada"
            assert (await b.inc_obter(aberto))["denunciante_nome"] == "Dan"  # aberto nunca é anonimizado
            assert len(await b.inc_historico(a)) >= 2  # o histórico de decisões continua auditável
        finally:
            await b.fechar()

    rodar(c)


def test_historico_de_blocos_consulta_e_retencao(tmp_path):
    async def c():
        b = await novo_banco(tmp_path)
        try:
            agora = int(time.time())
            itens = [
                ("mc-1", "Ana", "colocou", "minecraft:chest", "minecraft:overworld", "", 10, 64, 10, agora - 100),
                ("mc-1", "Ana", "abriu", "minecraft:chest", "minecraft:overworld", "", 10, 64, 10, agora - 50),
                ("", "", "piston", "minecraft:piston", "minecraft:overworld", "", 12, 64, 10, agora - 40),  # autoria desconhecida
                ("mc-2", "Bia", "quebrou", "minecraft:diamond_ore", "minecraft:overworld", "", 500, 12, 500, agora - 10),
                ("mc-2", "Bia", "colocou", "minecraft:chest", "minecraft:nether", "", 10, 64, 10, agora - 5),
                ("mc-1", "Ana", "colocou", "minecraft:hopper", "minecraft:overworld", "", 10, 63, 10, agora - 90 * 86400),
            ]
            assert await b.blocos_registrar(G, itens) == 6 and await b.blocos_registrar(G, []) == 0
            por_jogador = await b.blocos_consultar(G, jogador="ana", desde=agora - 3600)
            assert [x["acao"] for x in por_jogador] == ["abriu", "colocou"]  # mais novo primeiro; o de 90 dias fica fora do período
            assert [x["acao"] for x in await b.blocos_consultar(G, jogador="mc-2")] == ["colocou", "quebrou"]
            regiao = await b.blocos_consultar(G, dim="minecraft:overworld", centro=(10, 10), raio=5, desde=agora - 3600)
            assert {x["acao"] for x in regiao} == {"abriu", "colocou", "piston"} and any(x["jogador_id"] == "" for x in regiao)
            assert len(await b.blocos_consultar(G, bloco="minecraft:diamond_ore")) == 1
            ult = await b.blocos_ultima_colocacao(G, "minecraft:overworld", 10, 64, 10, "minecraft:chest", agora - 3600)
            assert ult["jogador_nome"] == "Ana"  # o registro, não um palpite por proximidade
            assert await b.blocos_ultima_colocacao(G, "minecraft:overworld", 12, 64, 10, "minecraft:piston", agora - 3600) is None  # piston só "ativou"
            assert await b.blocos_purgar(agora - 30 * 86400) == 1 and await b.blocos_contar(G) == 5  # retenção de 30 dias
            assert await b.blocos_consultar(2, jogador="ana") == []
        finally:
            await b.fechar()

    rodar(c)


# ------------------------------------------------------------------ ponte
async def _montar(tmp_path):
    os.environ["MC_BRIDGE_TOKEN"] = TOKEN
    os.environ.pop("MC_GUILD_ID", None)
    from cogs_minecraft.ponte import Ponte

    banco = await novo_banco(tmp_path)
    guild = SimpleNamespace(id=G, get_member=lambda _u: None)
    bot = SimpleNamespace(banco=banco, guilds=[guild], get_guild=lambda _g: guild, get_cog=lambda _n: None)
    ponte = Ponte(bot)  # type: ignore[arg-type]
    cliente = TestClient(TestServer(ponte.criar_app()))
    await cliente.start_server()
    return banco, cliente


async def _post(cliente, caminho, corpo):
    r_ = await cliente.post(caminho, json=corpo, headers=AUTH)
    return r_.status, await r_.json()


def test_rota_de_denuncia_valida_e_limita(tmp_path):
    async def c():
        banco, cliente = await _montar(tmp_path)
        try:
            await banco.set_config(G, "ajuste_denuncia_intervalo_seg", "0")
            await banco.set_config(G, "ajuste_denuncia_limite_hora", "3")
            ok1 = await _post(cliente, "/mc/incidentes", den())
            repetida = await _post(cliente, "/mc/incidentes", den())  # mesmo denunciante, alvo e categoria em 10 min
            ok2 = await _post(cliente, "/mc/incidentes", den(categoria="dupe"))
            ok3 = await _post(cliente, "/mc/incidentes", den(categoria="cheat"))
            limite = await _post(cliente, "/mc/incidentes", den(categoria="abuso"))
            invalida = await _post(cliente, "/mc/incidentes", den(descricao="curta"))
            sem_token = await cliente.post("/mc/incidentes", json=den())
            abusos = await banco.inc_abusos(G)
            return ok1, repetida, ok2, ok3, limite, invalida, sem_token.status, [a["motivo"] for a in abusos]
        finally:
            await cliente.close()
            await banco.fechar()

    ok1, repetida, ok2, ok3, limite, invalida, sem_token, abusos = rodar(c)
    assert ok1[1]["ok"] and ok1[1]["novo"] and ok1[1]["id"] == 1
    assert repetida[1] == {"ok": False, "erro": "repetida", "id": 1}
    assert ok2[1]["ok"] and ok3[1]["ok"]
    assert limite[1] == {"ok": False, "erro": "limite_hora"}
    assert invalida[1] == {"ok": False, "erro": "descricao_curta"}
    assert sem_token == 401
    assert sorted(abusos) == ["limite_hora", "repetida"]  # tentativas de abuso ficam registradas


def test_rota_de_denuncia_intervalo_e_desligada(tmp_path):
    async def c():
        banco, cliente = await _montar(tmp_path)
        try:
            a = await _post(cliente, "/mc/incidentes", den())
            b = await _post(cliente, "/mc/incidentes", den(categoria="dupe"))  # dentro dos 60 s padrão
            await banco.set_config(G, "ajuste_denuncia_ligada", "0")
            c_ = await _post(cliente, "/mc/incidentes", den(categoria="cheat", denunciante={"id": "mc-9", "nome": "Zed"}))
            return a, b, c_
        finally:
            await cliente.close()
            await banco.fechar()

    a, b, c_ = rodar(c)
    assert a[1]["ok"] and b[1]["erro"] == "intervalo" and 0 < b[1]["espera"] <= 60
    assert c_[1] == {"ok": False, "erro": "desligado"}


def test_rota_de_alerta_agrupa_e_nao_precisa_de_denunciante(tmp_path):
    async def c():
        banco, cliente = await _montar(tmp_path)
        try:
            corpo = {"origem": "antixray", "categoria": "xray", "alvo": {"id": "mc-2", "nome": "Bia"}, "confianca": "indicio", "grupo": "xray:mc-2:d1", "motivo": "ocultos altos", "dados": {"ocultos": 9}}
            a = await _post(cliente, "/mc/incidentes", corpo)
            b = await _post(cliente, "/mc/incidentes", {**corpo, "confianca": "padrao", "dados": {"ocultos": 14}})
            inc = await banco.inc_obter(a[1]["id"])
            return a, b, inc["confianca"], len(await banco.inc_evidencias(a[1]["id"])), inc["origem"]
        finally:
            await cliente.close()
            await banco.fechar()

    a, b, confianca, evid, origem = rodar(c)
    assert a[1]["novo"] is True and b[1] == {"ok": True, "id": a[1]["id"], "novo": False}
    assert (confianca, evid, origem) == ("indicio", 1, "antixray")


def test_rotas_de_avisos_abertos_e_blocos(tmp_path):
    async def c():
        banco, cliente = await _montar(tmp_path)
        try:
            await banco.set_config(G, "ajuste_denuncia_intervalo_seg", "0")
            a = (await _post(cliente, "/mc/incidentes", den()))[1]["id"]
            abertos = await (await cliente.get("/mc/incidentes/abertos", headers=AUTH)).json()
            await banco.inc_atribuir(a, 7, "Staff")
            await banco.inc_mudar_estado(a, "confirmada", "Staff", "provas suficientes")
            avisos = await _post(cliente, "/mc/incidentes/avisos", {"id": "mc-1"})
            de_novo = await _post(cliente, "/mc/incidentes/avisos", {"id": "mc-1"})
            ruim = await _post(cliente, "/mc/incidentes/avisos", {"id": ""})
            blocos = await _post(
                cliente, "/mc/blocos", {"itens": [{"a": "abriu", "b": "minecraft:chest", "d": "minecraft:overworld", "x": 1, "y": 2, "z": 3, "j": "mc-2", "n": "Bia"}, {"a": "x"}]}
            )
            return abertos, avisos, de_novo, ruim, blocos, await banco.blocos_contar(G)
        finally:
            await cliente.close()
            await banco.fechar()

    abertos, avisos, de_novo, ruim, blocos, n = rodar(c)
    assert [i["alvo"] for i in abertos["incidentes"]] == ["Bia"] and abertos["incidentes"][0]["estado"] == "Pendente"
    assert avisos[1] == {"ok": True, "avisos": [{"id": 1}]}  # só o número: nem o resultado nem a justificativa
    assert de_novo[1]["avisos"] == [] and ruim[0] == 400
    assert blocos[1] == {"ok": True, "gravados": 1} and n == 1


# ------------------------------------------------------------------ embed e botões
def test_embed_separa_o_que_o_denunciante_disse_do_que_o_servidor_coletou(tmp_path):
    async def c():
        b = await novo_banco(tmp_path)
        try:
            i, _ = await b.inc_criar(
                G, "denuncia", "xray", denunciante_id="mc-1", denunciante_nome="Ana", alvo_id="mc-2", alvo_nome="Bia", descricao="vi indo direto aos diamantes",
                dados={"dim": "minecraft:overworld", "x": 10, "y": 64, "z": -20, "ctx": "teste"},
            )
            a, _ = await b.inc_criar(G, "antixray", "xray", alvo_nome="Bia", confianca="padrao", grupo="g", descricao="muitos minérios ocultos")
            return await b.inc_obter(i), await b.inc_obter(a)
        finally:
            await b.fechar()

    denuncia, alerta = rodar(c)
    e = embed_incidente(denuncia, 2, [5])
    campos = {f.name: f.value for f in e.fields}
    assert "Informado pelo denunciante (não confirmado)" in campos and "vi indo direto" in campos["Informado pelo denunciante (não confirmado)"]
    assert "10, 64, -20" in campos["Coletado pelo servidor"] and campos["Estado"] == "Pendente" and "#5" in campos["Ligações"]
    assert "não prova" in e.footer.text
    ea = {f.name: f.value for f in embed_incidente(alerta).fields}
    assert ea["Nível do alerta"] == "Padrão suspeito" and "Motivo do alerta" in ea and "Denunciante" not in ea
    assert formatar_dados("{}") == "—" and formatar_dados("não é json") == "—"


def test_botoes_tem_custom_id_estavel_e_a_equipe_confere_a_permissao():
    async def c():
        v = view_incidente(12, "pendente")
        ids = [item.item.custom_id for item in v.children]  # type: ignore[attr-defined]
        encerrado = {item.item.custom_id: item.item.disabled for item in view_incidente(12, "encerrada").children}  # type: ignore[attr-defined]
        return ids, encerrado

    ids, encerrado = rodar(c)
    assert ids == [f"kiza:inc:{a}:12" for a in ("assumir", "em_analise", "evidencia_insuficiente", "confirmada", "nao_confirmada", "encerrada")]
    assert encerrado["kiza:inc:encerrada:12"] is True and encerrado["kiza:inc:confirmada:12"] is True
    assert BotaoIncidente.__discord_ui_compiled_template__.fullmatch("kiza:inc:confirmada:12")  # type: ignore[attr-defined]
    h = {"quando": 1_700_000_000, "ator": "Ana", "acao": "estado", "de": "pendente", "para": "confirmada", "nota": "vi o vídeo"}
    assert "Confirmada" in linha_historico(h) and "vi o vídeo" in linha_historico(h)
    assert "autor desconhecido" in linha_bloco({"jogador_nome": "", "jogador_id": "", "ts": 1, "acao": "piston", "bloco": "minecraft:piston", "dim": "d", "x": 1, "y": 2, "z": 3, "extra": ""})


def test_so_a_staff_mexe_nos_incidentes():
    from cogs.incidentes import Incidentes
    import discord
    from unittest.mock import AsyncMock, MagicMock

    import config

    class Banco:
        async def mapa_niveis(self, _g):
            return {900: 2, 800: 1}

        async def get_config_int(self, _g, _k):
            return None

    bot = SimpleNamespace(banco=Banco())
    cog = Incidentes.__new__(Incidentes)
    cog.bot = bot  # type: ignore[attr-defined]

    def interacao(ids):
        membro = MagicMock(spec=discord.Member)
        membro.guild = SimpleNamespace(id=G, owner_id=1)
        membro.id = 5
        membro.roles = [SimpleNamespace(id=i) for i in ids]
        membro.guild_permissions = SimpleNamespace(administrator=False)
        it = MagicMock()
        it.user = membro
        it.response.is_done.return_value = False
        it.response.send_message = AsyncMock()
        return it

    async def c():
        staff, helper = interacao([900]), interacao([800])
        return await cog._eh_equipe(staff), await cog._eh_equipe(helper), helper.response.send_message.await_count

    assert rodar(c) == (True, False, 1) and config.NIVEL_STAFF == 2  # Helper não passa, mesmo com o botão visível
