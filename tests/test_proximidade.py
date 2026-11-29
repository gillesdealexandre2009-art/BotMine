"""Chat de proximidade: agrupamento com histerese, plano de salas e validação do corpo de /mc/prox."""
import asyncio
import time
from types import SimpleNamespace

import discord

import config
from cogs_minecraft.proximidade import GRACA_INICIAL, TTL_EM_JOGO, Ponto, Proximidade, agrupar, cobre, permitidos_validos, planejar, plano_acesso, validar_pontos


def p(x, z=0.0, d="overworld", livre=True, y=64.0, zona=""):
    return Ponto(d, x, y, z, livre, zona)


def conjuntos(grupos):
    return sorted(sorted(g) for g in grupos)


def test_perto_junta_e_longe_separa():
    g = agrupar({1: p(0), 2: p(10), 3: p(200)}, {}, 24, 32)
    assert conjuntos(g) == [[1, 2], [3]]


def test_cadeia_de_pessoas_forma_um_grupo():
    g = agrupar({1: p(0), 2: p(20), 3: p(40)}, {}, 24, 32)
    assert conjuntos(g) == [[1, 2, 3]]


def test_histerese_mantem_quem_ja_estava_junto():
    pontos = {1: p(0), 2: p(28)}
    assert conjuntos(agrupar(pontos, {}, 24, 32)) == [[1], [2]]
    assert conjuntos(agrupar(pontos, {1: 7, 2: 7}, 24, 32)) == [[1, 2]]
    assert conjuntos(agrupar({1: p(0), 2: p(40)}, {1: 7, 2: 7}, 24, 32)) == [[1], [2]]


def test_dimensao_diferente_e_ambiente_especial_ficam_sozinhos():
    g = agrupar({1: p(0), 2: p(1, d="nether"), 3: p(2, livre=False), 4: p(3, livre=False)}, {}, 24, 32)
    assert conjuntos(g) == [[1], [2], [3], [4]]


def test_mesma_zona_fica_junta_de_qualquer_distancia_e_zonas_diferentes_nao_se_misturam():
    pontos = {
        1: p(0, livre=False, zona="vulpus:minigames", d="vulpus:minigames"),
        2: p(900, livre=False, zona="vulpus:minigames", d="vulpus:minigames"),
        3: p(0, livre=False, zona="vulpus:intervalo", d="vulpus:intervalo"),
        4: p(5),
        5: p(1, livre=False),  # sumido: sozinho
    }
    assert conjuntos(agrupar(pontos, {}, 24, 32)) == [[1, 2], [3], [4], [5]]


def test_validar_pontos_le_a_zona():
    bom = {"id": "a", "nome": "A", "d": "vulpus:minigames", "x": 1, "y": 1, "z": 1, "livre": False, "zona": "vulpus:minigames"}
    assert validar_pontos({"pos": [bom]})[0][2].zona == "vulpus:minigames"
    assert validar_pontos({"pos": [{**bom, "zona": 5}]})[0][2].zona == ""


def test_planejar_cada_um_sozinho_ganha_a_propria_sala_e_grupo_ganha_sala_nova():
    alvos = planejar([{1, 2}, {3}, {4}], {1: 100, 2: 100, 3: 100, 4: 100}, set(), 100, 10)
    assert alvos[1][0] == "nova" and alvos[1] == alvos[2]
    assert alvos[3][0] == "nova" and alvos[4][0] == "nova" and len({alvos[1], alvos[3], alvos[4]}) == 3


def test_planejar_sozinho_que_ja_esta_numa_sala_propria_fica_e_o_resto_vai_para_a_entrada_sem_vaga():
    alvos = planejar([{1}, {2}], {1: 201, 2: 100}, {201}, 100, 1)
    assert alvos == {1: ("sala", 201), 2: ("entrada", 100)}


def test_planejar_reaproveita_a_sala_onde_a_maioria_ja_esta():
    alvos = planejar([{1, 2, 3}], {1: 201, 2: 201, 3: 100}, {201, 202}, 100, 10)
    assert alvos == {1: ("sala", 201), 2: ("sala", 201), 3: ("sala", 201)}


def test_planejar_duas_turmas_na_mesma_sala_nao_se_misturam():
    alvos = planejar([{1, 2}, {3, 4}], {1: 201, 2: 201, 3: 201, 4: 201}, {201}, 100, 10)
    assert {alvos[1], alvos[2]} != {alvos[3], alvos[4]} or alvos[1] != alvos[3]
    assert alvos[1] == alvos[2] and alvos[3] == alvos[4] and alvos[1] != alvos[3]


def test_planejar_limite_de_salas_manda_o_grupo_para_a_entrada():
    alvos = planejar([{1, 2}], {1: 100, 2: 100}, {201}, 100, 1)
    assert alvos == {1: ("entrada", 100), 2: ("entrada", 100)}


def test_validar_pontos_aceita_o_bom_e_ignora_o_estranho():
    bom = {"id": "abc", "nome": "Rapo", "d": "overworld", "x": 1, "y": 64.5, "z": -3, "livre": True}
    ruins = [
        {"id": "", "nome": "A", "x": 1, "y": 1, "z": 1},
        {"id": "b", "nome": "B", "x": "1", "y": 1, "z": 1},
        {"id": "c", "nome": "C", "x": True, "y": 1, "z": 1},
        {"id": "d", "nome": "D", "x": float("nan"), "y": 1, "z": 1},
        {"id": "e", "nome": "E", "x": 9e9, "y": 1, "z": 1},
        "lixo",
    ]
    saida = validar_pontos({"pos": [bom, *ruins]})
    assert [(i, n) for i, n, _ in saida] == [("abc", "Rapo")]
    assert saida[0][2].livre is True
    assert validar_pontos({"pos": [{**bom, "livre": "sim"}]})[0][2].livre is False
    assert validar_pontos([]) == [] and validar_pontos({"pos": 3}) == []
    assert len(validar_pontos({"pos": [bom] * 500})) == 60


def test_ajustes_da_proximidade_existem():
    a = config.AJUSTES
    assert a["prox_entrar"][0] == 48 and a["prox_sair"][0] == 64 and a["prox_ligada"][0] == 1
    assert a["prox_sair"][0] > a["prox_entrar"][0]


def test_changelog_do_minecraft_cabe_no_embed_e_tem_chaves_unicas():
    import textos

    chaves = [c for c, _t, _x in textos.CHANGELOG_MC]
    assert len(chaves) == len(set(chaves)) and chaves
    for _c, titulo, texto in textos.CHANGELOG_MC:
        assert len(titulo) <= 256 and len(texto) <= 4000


# ---------------------------------------------------------------- privacidade: só quem está no jogo vê e entra


def test_permitidos_validos_graca_ttl_e_lista_do_jogo():
    # recém-ligado e sem lista: não dá para saber (não mexe em ninguém)
    assert permitidos_validos(None, 10.0, TTL_EM_JOGO, 0.0, GRACA_INICIAL) is None
    # passou a graça e o jogo nunca falou: ninguém está no jogo
    assert permitidos_validos(None, 100.0, TTL_EM_JOGO, 0.0, GRACA_INICIAL) == set()
    # lista fresca vale; lista velha demais não vale
    assert permitidos_validos(({1, 2}, 50.0), 60.0, TTL_EM_JOGO, 0.0, GRACA_INICIAL) == {1, 2}
    assert permitidos_validos(({1, 2}, 50.0), 50.0 + TTL_EM_JOGO + 1, TTL_EM_JOGO, 0.0, GRACA_INICIAL) == set()
    # lista vazia e fresca (todo mundo saiu do jogo) = ninguém
    assert permitidos_validos((set(), 50.0), 51.0, TTL_EM_JOGO, 0.0, GRACA_INICIAL) == set()


def test_plano_acesso_da_e_tira_o_cargo():
    assert plano_acesso({1, 2, 3}, {3, 4}) == ({1, 2}, {4})
    assert plano_acesso(set(), {5}) == (set(), {5})
    assert plano_acesso({1}, {1}) == (set(), set())


def test_cobre_ignora_campos_em_branco_mas_exige_os_definidos():
    esperado = discord.PermissionOverwrite(view_channel=False, connect=False)
    assert cobre(discord.PermissionOverwrite(view_channel=False, connect=False, speak=True), esperado)
    assert not cobre(discord.PermissionOverwrite(view_channel=False), esperado)
    assert not cobre(discord.PermissionOverwrite(view_channel=True, connect=False), esperado)


class _Sala:
    def __init__(self, id, nome, membros=()):
        self.id, self.name, self.members = id, nome, list(membros)
        self.category_id = 10
        self.regras = {}

    def overwrites_for(self, alvo):
        return self.regras.get(alvo, discord.PermissionOverwrite())

    async def set_permissions(self, alvo, overwrite=None, reason=None):
        self.regras[alvo] = overwrite


class _Membro:
    def __init__(self, id, bot=False):
        self.id, self.bot, self.roles_dados, self.roles_tirados, self.desconectado, self.dms = id, bot, [], [], False, []

    async def add_roles(self, cargo, reason=None):
        self.roles_dados.append(cargo)
        cargo.members.append(self)

    async def remove_roles(self, cargo, reason=None):
        self.roles_tirados.append(cargo)
        cargo.members.remove(self)

    async def move_to(self, canal, reason=None):
        assert canal is None
        self.desconectado = True

    async def send(self, texto):
        self.dms.append(texto)


def _cog_falso(membros):
    class Cargo:
        id = 500

        def __init__(self):
            self.members = []

    cargo = Cargo()
    entrada = _Sala(1, "🎧 Entrada (fale com quem está perto)", [membros[3]])  # 3 = intruso na call
    cat = _Sala(10, "cat")
    categoria = SimpleNamespace(id=10, voice_channels=[entrada], overwrites_for=cat.overwrites_for, set_permissions=cat.set_permissions)
    eu = object()
    guild = SimpleNamespace(id=7, me=eu, default_role="everyone", get_role=lambda i: cargo if i == 500 else None, get_member=lambda i: membros.get(i), roles=[cargo])
    cfg = {"prox_cargo": "500"}

    async def get_config(g, chave):
        return cfg.get(chave)

    cog = Proximidade.__new__(Proximidade)
    cog.bot = SimpleNamespace(banco=SimpleNamespace(get_config=get_config))
    cog._em_jogo, cog._inicio, cog._trava_acesso = {}, time.monotonic() - 1000, asyncio.Lock()
    cog._avisado, cog._avisou_sem_cargo = {}, set()
    return cog, guild, categoria, entrada, cargo


def test_sincronizar_acesso_fecha_a_categoria_da_cargo_a_quem_joga_e_desconecta_intruso():
    async def c():
        membros = {1: _Membro(1), 2: _Membro(2), 3: _Membro(3)}
        cog, guild, categoria, entrada, cargo = _cog_falso(membros)
        cargo.members.append(membros[2])  # 2 tinha o cargo mas saiu do jogo
        cog._em_jogo[7] = ({1}, time.monotonic())  # só o 1 está no jogo agora
        await cog._sincronizar_acesso(guild, categoria, entrada)
        # @everyone não vê nem conecta; o cargo vê e conecta; a Kiza também
        assert categoria.overwrites_for("everyone").view_channel is False and entrada.overwrites_for("everyone").connect is False
        assert entrada.overwrites_for(cargo).view_channel is True
        # quem joga ganha o cargo, quem saiu perde
        assert membros[1].roles_dados == [cargo] and membros[2].roles_tirados == [cargo]
        # quem está na call sem estar no jogo é desconectado e avisado (uma vez)
        assert membros[3].desconectado and len(membros[3].dms) == 1
        assert not membros[1].desconectado
    asyncio.run(c())


def test_sincronizar_acesso_nao_mexe_em_ninguem_logo_depois_de_ligar_o_bot():
    async def c():
        intruso = _Membro(3)
        cog, guild, categoria, entrada, cargo = _cog_falso({1: _Membro(1), 2: _Membro(2), 3: intruso})
        cog._inicio = time.monotonic()  # acabou de ligar e o jogo ainda não mandou lista
        await cog._sincronizar_acesso(guild, categoria, entrada)
        assert not intruso.desconectado and categoria.overwrites_for("everyone").view_channel is None
    asyncio.run(c())
