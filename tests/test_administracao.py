"""Administração da equipe: cargos Header, ponte de cargos (Discord -> jogo), modo Staff no Discord (evento, banco, /equipe) e os manuais.

Rode com:  pytest -q tests/test_administracao.py
"""
import ast
import asyncio
import glob
import os
import re
import time
from types import SimpleNamespace
from unittest.mock import MagicMock

import discord
from aiohttp.test_utils import TestClient, TestServer

import config
import textos
import textos_admin
from cogs.administracao import agrupar_em_campos, chave_canal, linha_da_equipe, previa, regras_do_canal
from cogs_minecraft import embeds
from cogs_minecraft.ponte import validar_evento
from database import Banco
from migrations import MIGRACOES
from utils.permissoes import escolher_cargo_do_jogo

G, USER = 1, 4242
TOKEN = "segredo-de-teste"
AUTH = {"Authorization": f"Bearer {TOKEN}"}


def rodar(c):
    return asyncio.run(c())


# ------------------------------------------------------------------ cargos
def test_o_maior_cargo_do_discord_vira_o_cargo_do_jogo():
    assert escolher_cargo_do_jogo(False, False, False, False) is None
    assert escolher_cargo_do_jogo(False, False, False, True) == "helper"
    assert escolher_cargo_do_jogo(False, False, True, True) == "helper_header"
    assert escolher_cargo_do_jogo(False, True, True, True) == "staff"
    assert escolher_cargo_do_jogo(True, True, True, True) == "staff_header"
    assert escolher_cargo_do_jogo(True, False, False, False) == "staff_header"  # o header sozinho já basta


def test_os_cargos_header_sao_configuraveis_no_setup():
    assert "header_staff" in config.CARGOS_BASE and "header_helper" in config.CARGOS_BASE
    assert config.NOMES_NIVEL[config.NIVEL_HEADER] and "administracao" in config.COGS


def test_a_migracao_da_atividade_existe_e_e_a_ultima():
    versoes = [v for v, _ in MIGRACOES]
    assert versoes == sorted(versoes) and versoes[-1] >= 20
    assert any("adm_atividade" in sql for _, sql in MIGRACOES)


# ------------------------------------------------------------------ evento do modo Staff
def test_evento_staff_modo_valido_e_invalido():
    ok = validar_evento({"t": "staff_modo", "nome": "Ana", "acao": "tp", "alvo": "Bia", "cargo": "staff", "dur": 5})
    assert ok == {"t": "staff_modo", "nome": "Ana", "alvo": "Bia", "acao": "tp", "cargo": "staff", "dur": 5}
    assert validar_evento({"t": "staff_modo", "nome": "Ana", "acao": "entrou"})["cargo"] == ""
    assert validar_evento({"t": "staff_modo", "nome": "Ana", "acao": "tp"}) is None  # visita sem alvo
    assert validar_evento({"t": "staff_modo", "nome": "Ana", "acao": "voou"}) is None
    assert validar_evento({"t": "staff_modo", "acao": "entrou"}) is None
    assert validar_evento({"t": "staff_modo", "nome": "Ana", "acao": "entrou", "cargo": "admin; DROP"})["cargo"] == ""


def test_evento_staff_modo_vira_embed_no_canal_do_log():
    for acao, trecho in (("entrou", "entrou"), ("saiu", "saiu"), ("tp", "Bia")):
        ev = validar_evento({"t": "staff_modo", "nome": "Ana", "acao": acao, "alvo": "Bia", "cargo": "staff_header", "dur": 3700})
        saida = embeds.montar_evento(ev, embeds.Contexto())
        assert len(saida) == 1 and saida[0][0] == "adm_modo" and saida[0][2] is not None
        assert trecho in saida[0][2].description and "Header Staff" in saida[0][2].description
    assert "1h 01min" in embeds.montar_evento(validar_evento({"t": "staff_modo", "nome": "Ana", "acao": "saiu", "dur": 3700}), embeds.Contexto())[0][2].description
    assert embeds.tempo_curto(30) == "30s" and embeds.tempo_curto(600) == "10min"


# ------------------------------------------------------------------ banco
def test_atividade_da_equipe_soma_por_jogador_e_poda(tmp_path):
    async def c():
        banco = Banco(str(tmp_path / "t.db"))
        await banco.conectar()
        try:
            await banco.adm_registrar(G, "Ana", "entrou")
            await banco.adm_registrar(G, "ana", "tp", "Bia")
            await banco.adm_registrar(G, "Ana", "tp", "Caio")
            await banco.adm_registrar(G, "Ana", "saiu", duracao_s=600)
            await banco.adm_registrar(G, "Bia", "entrou")
            await banco.adm_registrar(G, "Bia", "saiu", duracao_s=60)
            await banco.adm_registrar(G, "Ana", "voou")  # ação desconhecida: ignorada
            await banco.adm_registrar(G, "  ", "entrou")  # sem nome: ignorada
            r = await banco.adm_resumo(G, int(time.time()) - 60)
            assert set(r) == {"ana", "bia"}
            assert r["ana"]["entradas"] == 1 and r["ana"]["tps"] == 2 and r["ana"]["segundos"] == 600
            assert r["bia"]["segundos"] == 60 and r["ana"]["ultima"] > 0
            assert await banco.adm_resumo(G, int(time.time()) + 100) == {}  # nada depois de agora
            assert await banco.adm_resumo(2, 0) == {}  # outro servidor não vê
        finally:
            await banco.fechar()

    rodar(c)


# ------------------------------------------------------------------ ponte: o cargo vai na resposta do sync
class _Membro:
    def __init__(self, ids):
        self.id = USER
        self.display_name = "Ana"
        self.guild = SimpleNamespace(id=G)
        self.roles = [SimpleNamespace(id=i) for i in ids]


async def _montar(tmp_path, membro):
    os.environ["MC_BRIDGE_TOKEN"] = TOKEN
    os.environ.pop("MC_GUILD_ID", None)
    from cogs_minecraft.ponte import Ponte

    banco = Banco(str(tmp_path / "t.db"))
    await banco.conectar()
    guild = SimpleNamespace(id=G, get_member=lambda uid: membro if uid == USER else None)
    bot = SimpleNamespace(banco=banco, guilds=[guild], get_guild=lambda _g: guild, get_cog=lambda _n: None)
    ponte = Ponte(bot)  # type: ignore[arg-type]
    cliente = TestClient(TestServer(ponte.criar_app()))
    await cliente.start_server()
    r = await (await cliente.post("/mc/vinculo", json={"id": "mc-1", "nome": "Ana"}, headers=AUTH)).json()
    assert (await banco.mc_vincular(G, USER, r["codigo"]))[0] == "ok"
    return banco, cliente


async def _sync(cliente, chave):
    r = await cliente.post("/mc/sync", json={"id": "mc-1", "nome": "Ana", "chave": chave, "caudas": 0, "xp": 0}, headers=AUTH)
    assert r.status == 200
    return await r.json()


def test_sync_devolve_o_cargo_do_discord(tmp_path):
    async def c():
        membro = _Membro([])
        banco, cliente = await _montar(tmp_path, membro)
        try:
            sem_config = await _sync(cliente, "a")  # nada configurado: o jogo não deve mexer
            await banco.definir_cargos_nivel(G, config.NIVEL_STAFF, [900])
            await banco.definir_cargos_nivel(G, config.NIVEL_HELPER, [800])
            await banco.set_config(G, "cargo_header_helper", "801")
            await banco.set_config(G, "cargo_header_staff", "901")
            nenhum = await _sync(cliente, "b")
            membro.roles = [SimpleNamespace(id=800)]
            helper = await _sync(cliente, "c")
            membro.roles = [SimpleNamespace(id=801)]
            hh = await _sync(cliente, "d")
            membro.roles = [SimpleNamespace(id=800), SimpleNamespace(id=900)]
            staff = await _sync(cliente, "e")
            membro.roles = [SimpleNamespace(id=901)]
            hs = await _sync(cliente, "f")
            return sem_config, nenhum, helper, hh, staff, hs
        finally:
            await cliente.close()
            await banco.fechar()

    sem_config, nenhum, helper, hh, staff, hs = rodar(c)
    assert "cargo" not in sem_config  # ausente = o jogo não toca em nada
    assert nenhum["cargo"] is None  # configurado e sem cargo: o jogo tira o que a ponte pôs
    assert (helper["cargo"], hh["cargo"], staff["cargo"], hs["cargo"]) == ("helper", "helper_header", "staff", "staff_header")


def test_sync_de_quem_saiu_do_servidor_nao_tira_nada(tmp_path):
    async def c():
        banco, cliente = await _montar(tmp_path, None)  # get_member -> None
        try:
            await banco.definir_cargos_nivel(G, config.NIVEL_STAFF, [900])
            return await _sync(cliente, "a")
        finally:
            await cliente.close()
            await banco.fechar()

    assert "cargo" not in rodar(c)


# ------------------------------------------------------------------ canais e permissões
def _cat(chave):
    return next(c for c in textos_admin.CATEGORIAS if c["chave"] == chave)


def _canal(cat, chave):
    return next(c for c in cat["canais"] if c["chave"] == chave)


PAPEIS = {"admin": [1], "header_staff": [2], "staff": [3], "header_helper": [4], "helper": [5]}


def test_permissoes_de_cada_categoria():
    staff, helper, headers = _cat("staff"), _cat("helper"), _cat("headers")
    chat = regras_do_canal(staff, _canal(staff, "chat"), PAPEIS)
    assert chat[0]["view_channel"] is False  # @everyone não vê
    assert set(chat) == {0, 1, 2, 3}  # Admin, Header Staff e Staff; Helper e Header Helper ficam de fora
    assert all(chat[r]["send_messages"] and chat[r]["view_channel"] for r in (1, 2, 3))
    manual = regras_do_canal(staff, _canal(staff, "manual"), PAPEIS)
    assert manual[1]["send_messages"] is True and manual[3]["send_messages"] is False and manual[2]["send_messages"] is False
    assert manual[3]["read_message_history"] is True  # lê tudo, mas não escreve no manual
    voz = regras_do_canal(helper, _canal(helper, "call"), PAPEIS)
    assert set(voz) == {0, 1, 2, 3, 4, 5} and voz[5]["connect"] is True and "send_messages" not in voz[5]
    cheads = regras_do_canal(headers, _canal(headers, "chat"), PAPEIS)
    assert set(cheads) == {0, 1, 2, 4}  # Staff e Helper comuns não entram no Cantinho HEADERS
    # cargo sem configuração some sem erro
    assert set(regras_do_canal(headers, _canal(headers, "chat"), {"admin": [1]})) == {0, 1}


def test_o_log_do_modo_staff_usa_a_chave_que_a_ponte_le():
    assert chave_canal("staff", "modo_log") == "canal_adm_modo"  # a ponte busca canal_<chave do embed> = canal_adm_modo
    assert chave_canal("helper", "chat") == "canal_adm_helper_chat"
    chaves = [chave_canal(c["chave"], k["chave"]) for c in textos_admin.CATEGORIAS for k in c["canais"]]
    assert len(chaves) == len(set(chaves))


def test_previa_avisa_do_que_falta():
    texto = previa({"admin": ["@A"], "header_staff": [], "staff": ["@S"], "header_helper": [], "helper": ["@H"]})
    assert "Cantinho STAFF" in texto and "Cantinho HELPER" in texto and "Cantinho HEADERS" in texto
    assert "Nenhum cargo definido para **Header Staff**" in texto and "Header Helper" in texto and "@S" in texto
    assert "Nenhum cargo definido" not in previa({k: ["@x"] for k in PAPEIS})


def test_agrupar_em_campos_respeita_o_limite():
    linhas = [f"linha {i} " + "x" * 90 for i in range(40)]
    blocos = agrupar_em_campos(linhas, 1000)
    assert all(len(b) <= 1000 for b in blocos) and "\n".join(blocos).count("linha") == 40 and len(blocos) > 1
    assert agrupar_em_campos([]) == [] and agrupar_em_campos(["a" * 5000], 100) == ["a" * 100]


def test_linha_da_equipe():
    assert "sem conta do jogo" in linha_da_equipe("Ana", None, None)
    assert "sem uso do modo Staff" in linha_da_equipe("Ana", "AnaMC", None)
    resumo = {"entradas": 3, "tps": 7, "segundos": 5400, "ultima": 1_700_000_000}
    linha = linha_da_equipe("Ana", "AnaMC", resumo)
    assert "1h 30min" in linha and "3x" in linha and "7 visitas" in linha and "<t:1700000000:R>" in linha and "AnaMC" in linha


# ------------------------------------------------------------------ manuais
def test_manuais_cabem_nos_limites_do_discord():
    for chave in ("staff", "helper", "headers"):
        mensagens = textos_admin.manual_do(chave)
        assert mensagens
        for mensagem in mensagens:
            assert 1 <= len(mensagem) <= 10
            assert sum(len(t) + len(d) for t, d in mensagem) <= 5500
            for titulo, descricao in mensagem:
                assert titulo and len(titulo) <= 256 and descricao and len(descricao) <= 4000
    for t, d in [*textos_admin.ABERTURA_CHAT.values(), *textos_admin.ABERTURA_MIDIAS.values(), textos_admin.ABERTURA_LOG]:
        assert len(t) <= 256 and len(d) <= 4000


def test_categorias_bem_formadas():
    assert [c["chave"] for c in textos_admin.CATEGORIAS] == ["staff", "helper", "headers"]
    for cat in textos_admin.CATEGORIAS:
        assert cat["quem"][0] == "admin" and len(cat["nome"]) <= 100
        nomes = [c["nome"] for c in cat["canais"]]
        assert len(nomes) == len(set(nomes)) and all(len(n) <= 100 for n in nomes)
        assert {c["tipo"] for c in cat["canais"]} <= {"texto", "voz"}
        assert any(c["chave"] == "manual" for c in cat["canais"]) and any(c["tipo"] == "voz" for c in cat["canais"])
    assert any(c["chave"] == "modo_log" for c in _cat("staff")["canais"])
    # o Helper não vê o Cantinho STAFF; o Header Helper não vê o da Staff, mas os Headers se veem
    assert "helper" not in _cat("staff")["quem"] and "header_helper" not in _cat("staff")["quem"]
    assert set(_cat("headers")["quem"]) == {"admin", "header_staff", "header_helper"}


def _comandos_do_discord() -> set[str]:
    """Todos os comandos de barra do bot (grupo + nome), lidos do código."""
    achados: set[str] = set()
    for arquivo in glob.glob("cogs/*.py") + glob.glob("cogs_minecraft/*.py"):
        arvore = ast.parse(open(arquivo, encoding="utf-8").read())
        for classe in [n for n in ast.walk(arvore) if isinstance(n, ast.ClassDef)]:
            grupos = {}
            for st in classe.body:
                if isinstance(st, ast.Assign) and isinstance(st.value, ast.Call) and getattr(st.value.func, "attr", "") == "Group":
                    grupos[st.targets[0].id] = next((k.value.value for k in st.value.keywords if k.arg == "name"), None)
            for fn in classe.body:
                if not isinstance(fn, (ast.AsyncFunctionDef, ast.FunctionDef)):
                    continue
                for d in fn.decorator_list:
                    if isinstance(d, ast.Call) and isinstance(d.func, ast.Attribute) and d.func.attr == "command":
                        nome = next((k.value.value for k in d.keywords if k.arg == "name" and isinstance(k.value, ast.Constant)), fn.name)
                        if isinstance(d.func.value, ast.Name) and d.func.value.id in grupos:
                            nome = f"{grupos[d.func.value.id]} {nome}"
                        achados.add(nome)
    return achados


def test_os_comandos_citados_nos_manuais_existem_no_bot():
    existentes = _comandos_do_discord()
    topos = {c.split()[0] for c in existentes}
    texto = "\n".join(d for chave in ("staff", "helper", "headers") for m in textos_admin.manual_do(chave) for _, d in m)
    citados = set(re.findall(r"`/([a-z][a-z-]*(?: [a-z-]+)?)", texto))
    ignorar = {"vulpus"}  # comandos do jogo (/vulpus:...) não são do bot
    faltando = []
    for c in sorted(citados):
        base = c.split(":")[0]
        if base in ignorar or ":" in c:
            continue
        if c not in existentes and c.split()[0] not in topos:
            faltando.append(c)
    assert not faltando, f"comandos citados nos manuais que o bot não tem: {faltando}"
    assert {"equipe", "administracao setup", "administracao manuais"} <= existentes


def test_os_comandos_do_jogo_citados_existem_no_manual_do_jogo():
    """O manual de dentro do jogo e o do Discord falam dos mesmos comandos de equipe."""
    js = open("addon/vulpus_bp/scripts/textos/manual_equipe.js", encoding="utf-8").read()
    for cmd in ("/vulpus:modostaff", "/vulpus:darcaudas", "/vulpus:tirarrecompensa", "/vulpus:kitsune", "/vulpus:comecar"):
        assert cmd in js, cmd
    discord_texto = "\n".join(d for m in textos_admin.manual_do("staff") for _, d in m)
    assert "/vulpus:modostaff" in discord_texto and "/vulpus:manual" in discord_texto
    jogo = "\n".join(open(f, encoding="utf-8").read() for f in glob.glob("addon/vulpus_bp/scripts/sistemas/*.js"))
    for cmd in ("modostaff", "manual", "darcaudas", "tirarrecompensa", "kitsune", "resetapelido", "clabypass", "definirspawn", "ruas", "comecar", "denunciar"):
        assert re.search(rf'nome:\s*"{cmd}"', jogo), f"o jogo não registra /vulpus:{cmd}"


def test_texto_de_sem_permissao_do_header():
    assert "Header" in textos.SEM_PERMISSAO.format(nivel=config.NOMES_NIVEL[config.NIVEL_HEADER])


# ------------------------------------------------------------------ níveis do Discord
class _BancoNiveis:
    def __init__(self, mapa, headers):
        self.mapa, self.headers = mapa, headers

    async def mapa_niveis(self, _g):
        return self.mapa

    async def get_config_int(self, _g, chave):
        return self.headers.get(chave)


def _membro_discord(ids, admin=False, dono=False):
    guild = SimpleNamespace(id=G, owner_id=USER if dono else 1)
    return SimpleNamespace(id=USER, guild=guild, roles=[SimpleNamespace(id=i) for i in ids], guild_permissions=SimpleNamespace(administrator=admin))


def test_header_conta_como_staff_ou_helper_sem_o_cargo_base():
    from utils.permissoes import nivel_do_membro, tipo_de_header

    bot = SimpleNamespace(banco=_BancoNiveis({800: 1, 900: 2}, {"cargo_header_staff": 901, "cargo_header_helper": 801}))

    async def c():
        return [
            await nivel_do_membro(bot, _membro_discord([])),
            await nivel_do_membro(bot, _membro_discord([800])),
            await nivel_do_membro(bot, _membro_discord([801])),  # só o Header Helper: já é Helper
            await nivel_do_membro(bot, _membro_discord([901])),  # só o Header Staff: já é Staff
            await nivel_do_membro(bot, _membro_discord([], admin=True)),
            await tipo_de_header(bot, _membro_discord([801])),
            await tipo_de_header(bot, _membro_discord([901, 801])),  # o de Staff vence
            await tipo_de_header(bot, _membro_discord([900])),
        ]

    assert rodar(c) == [0, 1, 1, 2, 3, "helper", "staff", None]


def test_exigir_header_deixa_header_e_admin_e_barra_o_resto():
    from discord import app_commands

    from utils.permissoes import SemPermissao, exigir_header

    bot = SimpleNamespace(banco=_BancoNiveis({900: 2}, {"cargo_header_staff": 901, "cargo_header_helper": 801}))

    class Interacao:
        guild = object()
        client = bot

        def __init__(self, membro):
            self.user = membro

    async def passa(membro):
        decorado = exigir_header()(lambda: None)
        # app_commands.check guarda o predicado em __discord_app_commands_checks__
        verificador = decorado.__discord_app_commands_checks__[0]
        try:
            return await verificador(Interacao(membro))
        except SemPermissao as e:
            assert e.nivel == config.NIVEL_HEADER
            return False

    def como_membro(falso):
        m = MagicMock(spec=discord.Member)  # isinstance(m, discord.Member) vale, e o resto vem do falso
        for k in ("id", "guild", "roles", "guild_permissions"):
            setattr(m, k, getattr(falso, k))
        return m

    async def c():
        return [
            await passa(como_membro(_membro_discord([901]))),  # Header Staff
            await passa(como_membro(_membro_discord([801]))),  # Header Helper
            await passa(como_membro(_membro_discord([900]))),  # Staff comum: não
            await passa(como_membro(_membro_discord([], admin=True))),  # Admin
            await passa(como_membro(_membro_discord([]))),  # membro comum: não
        ]

    assert rodar(c) == [True, True, False, True, False]


# ------------------------------------------------------------------ limites do Discord para comandos de barra
def test_descricoes_dos_comandos_cabem_no_limite_do_discord():
    """O Discord recusa o sync INTEIRO se uma descrição passar de 100 caracteres (nome do comando e dos parâmetros: 32)."""
    estouros = []
    for arquivo in glob.glob("cogs/*.py") + glob.glob("cogs_minecraft/*.py"):
        arvore = ast.parse(open(arquivo, encoding="utf-8").read())
        for no in ast.walk(arvore):
            if not isinstance(no, ast.Call):
                continue
            nome_func = getattr(no.func, "attr", getattr(no.func, "id", ""))
            if nome_func in {"command", "Group"}:
                for k in no.keywords:
                    if k.arg == "description" and isinstance(k.value, ast.Constant) and isinstance(k.value.value, str) and len(k.value.value) > 100:
                        estouros.append((arquivo, len(k.value.value), k.value.value[:50]))
                    if k.arg == "name" and isinstance(k.value, ast.Constant) and isinstance(k.value.value, str) and len(k.value.value) > 32:
                        estouros.append((arquivo, "nome", k.value.value))
            elif nome_func == "describe":
                for k in no.keywords:
                    if isinstance(k.value, ast.Constant) and isinstance(k.value.value, str) and len(k.value.value) > 100:
                        estouros.append((arquivo, f"parâmetro {k.arg}", len(k.value.value)))
    assert not estouros, estouros


def test_os_comandos_novos_serializam_para_o_discord():
    from discord.ext import commands

    async def c():
        bot = commands.Bot(command_prefix="!", intents=discord.Intents.none())
        await bot.load_extension("cogs.administracao")
        saida = {}
        for cmd in bot.tree.get_commands():
            d = cmd.to_dict(bot.tree)
            assert len(d["description"]) <= 100
            saida[d["name"]] = d
        for cmd in bot.tree.walk_commands():
            assert len(cmd.to_dict(bot.tree)["description"]) <= 100, cmd.qualified_name
        return saida

    assert set(rodar(c)) == {"administracao", "equipe"}
