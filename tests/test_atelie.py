"""Ateliê da Toca: cor legível, nome seguro, medalhas que se escolhe exibir e cargo pessoal (sem permissões) por tipo de benefício."""
import asyncio
import os
import tempfile
from contextlib import asynccontextmanager
from types import SimpleNamespace
from unittest.mock import AsyncMock

from cogs.atelie import (
    Atelie, HOLO, MAX_PESSOAIS, PALETA, contraste_escuro, cores_payload, ler_cor, legivel, limpar_nome, plano_medalhas, posicao_acima_da_equipe, resumo,
    tipo_do_beneficio,
    validar_nome,
)
from database import Banco

G = 1


# ------------------------------------------------------------------ funções puras
def test_ler_cor_hex_curto_nome_e_lixo():
    assert ler_cor("#E8893A") == 0xE8893A
    assert ler_cor("e8893a") == 0xE8893A
    assert ler_cor("#fa0") == 0xFFAA00
    assert ler_cor("Âmbar") == dict((n, c) for n, c, _ in PALETA)["Âmbar"]
    assert ler_cor("lago") == dict((n, c) for n, c, _ in PALETA)["Lago"]
    assert ler_cor("") is None and ler_cor("azulzinho") is None and ler_cor("#12345") is None


def test_cor_escura_e_clareada_para_ficar_legivel():
    assert contraste_escuro(0x181818) < 2  # o problema que existia no cargo Anúbis
    for ruim in (0x000000, 0x181818, 0x252525, 0x471EBA, 0x671C1C):
        assert contraste_escuro(legivel(ruim)) >= 4.4
    assert legivel(0xE8893A) == 0xE8893A  # cor boa não muda


def test_nome_limpo_sem_links_mencoes_e_sem_se_passar_pela_equipe():
    assert limpar_nome("  Raposa   do   Lago ") == "Raposa do Lago"
    assert "@" not in limpar_nome("@everyone oi") and "http" not in limpar_nome("veja https://x.com agora")
    assert validar_nome("Raposa do Lago", set())[1] is None
    assert validar_nome("A", set())[1] is not None  # curto demais
    assert validar_nome("x" * 40, set())[0] == "x" * 20  # cortado em 20
    for impostor in ("Staff", "ADMIN", "Anúbis", "Kiza fã", "Moderador", "Dono", "Solaris", "Líder"):
        assert validar_nome(impostor, set())[1] is not None, impostor
    assert validar_nome("Lanterna", {"lanterna"})[1] is not None  # já existe um cargo igual


def test_tipo_do_beneficio_escolhe_o_maior():
    assert tipo_do_beneficio(True, True, True) == "booster"
    assert tipo_do_beneficio(False, True, True) == "kitsune"
    assert tipo_do_beneficio(False, False, True) == "apoiador"
    assert tipo_do_beneficio(False, False, False) is None


def test_cores_payload_solida_degrade_e_holografica():
    assert cores_payload(0xE8893A, 0, False) == {"primary_color": 0xE8893A, "secondary_color": None, "tertiary_color": None}
    assert cores_payload(0xE8893A, 0xF5D58A, False)["secondary_color"] == 0xF5D58A
    assert cores_payload(1, 2, True) == HOLO


def test_plano_de_medalhas_so_muda_o_que_mudou():
    tem = {10: True, 11: True, 12: False}
    assert plano_medalhas(tem, {10, 12}) == ([12], [11])
    assert plano_medalhas(tem, set()) == ([], [10, 11])
    assert plano_medalhas(tem, {10, 11}) == ([], [])


def test_resumo_mostra_o_que_tem():
    assert "holográfico" in resumo("Lua", 1, 0, True, "")
    assert "→" in resumo("Lua", 0xE8893A, 0xF5D58A, False, "") and "Lanterna" in resumo("Lua", 1, 0, False, "lanterna")


# ------------------------------------------------------------------ banco
def test_banco_medalhas_e_cargo_pessoal():
    async def c():
        async with banco_ctx() as b:
            await b.atelie_medalha_garantir(G, 5, 100)
            await b.atelie_medalha_exibir(G, 5, 100, False)
            await b.atelie_medalha_garantir(G, 5, 100)  # sincronizar de novo NÃO reexibe quem escondeu
            assert int((await b.atelie_medalha_obter(G, 5, 100))["exibindo"]) == 0
            await b.atelie_medalha_registrar(G, 5, 100, True)  # a equipe deu de novo: volta a exibir
            assert int((await b.atelie_medalha_obter(G, 5, 100))["exibindo"]) == 1
            await b.atelie_medalha_revogar(G, 5, 100)
            assert await b.atelie_medalhas_do_membro(G, 5) == []

            assert await b.atelie_cargo_obter(G, 5) is None
            await b.atelie_cargo_salvar(G, 5, 900, "Lua", 0xE8893A, 0, False, "lua")
            await b.atelie_cargo_salvar(G, 5, 900, "Lua nova", 0xE8893A, 0xF5D58A, True, "sol")  # editar não duplica
            atual = await b.atelie_cargo_obter(G, 5)
            assert atual == {"role_id": 900, "nome": "Lua nova", "cor1": 0xE8893A, "cor2": 0xF5D58A, "holo": True, "icone": "sol"}
            assert await b.atelie_cargos_total(G) == 1
            await b.atelie_cargo_apagar(G, 5)
            assert await b.atelie_cargo_obter(G, 5) is None and await b.atelie_cargos_total(G) == 0
    asyncio.run(c())


# ------------------------------------------------------------------ cog com Discord de mentira
class Papel(SimpleNamespace):
    def __lt__(self, outro):  # o bot está acima de todos os cargos de mentira
        return True

    def is_default(self):
        return False


def cargo(rid, nome, pos=1, managed=False):
    return Papel(id=rid, name=nome, position=pos, managed=managed, color=SimpleNamespace(value=0), display_icon=None)


def montar(b, roles, booster=False, kitsune_id=None, apoiador_id=None, features=("ENHANCED_ROLE_COLORS",)):
    http = SimpleNamespace(request=AsyncMock(return_value={"id": "900"}))
    bot = SimpleNamespace(banco=b, guilds=[], http=http, get_cog=lambda n: None)
    guild = SimpleNamespace(id=G, me=SimpleNamespace(top_role=None), roles=roles, features=list(features), edit_role_positions=AsyncMock(), get_role=lambda rid: next((r for r in roles if r.id == rid), None))
    membros_roles = [r for r in roles if r.id in {x for x in (kitsune_id, apoiador_id) if x}]
    membro = SimpleNamespace(id=7, bot=False, guild=guild, roles=membros_roles, premium_since=object() if booster else None, add_roles=AsyncMock())
    guild.get_member = lambda uid: membro if uid == 7 else None
    interacao = SimpleNamespace(guild=guild, user=membro, response=SimpleNamespace(defer=AsyncMock(), is_done=lambda: True),
                                followup=SimpleNamespace(send=AsyncMock()), edit_original_response=AsyncMock())
    return Atelie(bot), bot, guild, membro, interacao


@asynccontextmanager
async def banco_ctx():
    with tempfile.TemporaryDirectory() as d:
        b = Banco(os.path.join(d, "b.db"))
        await b.conectar()
        try:
            yield b
        finally:
            await b.fechar()


def texto_enviado(interacao):
    return " ".join(str(c.kwargs.get("content", "")) for c in interacao.followup.send.call_args_list)


def test_booster_cria_cargo_sem_permissao_acima_do_separador():
    async def c():
        async with banco_ctx() as b:
            roles = [cargo(70, "✦ CORES ✦", pos=70), cargo(81, "Membro", pos=81)]
            cog, bot, guild, membro, inter = montar(b, roles, booster=True)
            view = SimpleNamespace(atual=None, tipo="booster")
            await cog.aplicar_cargo(inter, view, nome="Raposa do Lago", cor="#181818", holo=None)
            rota, kw = bot.http.request.call_args.args[0], bot.http.request.call_args.kwargs
            assert rota.method == "POST" and kw["json"]["permissions"] == "0" and kw["json"]["hoist"] is False and kw["json"]["name"] == "Raposa do Lago"
            assert contraste_escuro(kw["json"]["colors"]["primary_color"]) >= 4.4  # cor escura foi clareada
            membro.add_roles.assert_awaited_once()
            (posicoes,) = guild.edit_role_positions.call_args.args
            assert list(posicoes.values()) == [71]  # logo acima de ✦ CORES ✦
            salvo = await b.atelie_cargo_obter(G, 7)
            assert salvo["role_id"] == 900 and salvo["nome"] == "Raposa do Lago"
            # segunda mudança edita o mesmo cargo (PATCH) e liga o holográfico
            roles.append(cargo(900, "Raposa do Lago"))
            view.atual = salvo
            await cog.aplicar_cargo(inter, view, holo=True)
            rota2, kw2 = bot.http.request.call_args.args[0], bot.http.request.call_args.kwargs
            assert rota2.method == "PATCH" and kw2["json"]["colors"] == HOLO and kw2["json"]["permissions"] == "0"
    asyncio.run(c())


def test_apoiador_so_nome_e_cor_sem_degrade_holo_nem_icone():
    async def c():
        async with banco_ctx() as b:
            await b.set_config(G, "cargo_apoiador", "50")
            roles = [cargo(70, "✦ CORES ✦", pos=70), cargo(50, "Apoiador da Toca", pos=83)]
            cog, bot, guild, membro, inter = montar(b, roles, apoiador_id=50)
            view = SimpleNamespace(atual=None, tipo="apoiador")
            await cog.aplicar_cargo(inter, view, nome="Lanterna Azul", cor="lago", cor2="#ffffff")
            assert "Kitsune" in texto_enviado(inter) and bot.http.request.await_count == 0  # degradê negado
            await cog.aplicar_cargo(inter, view, holo=True)
            assert bot.http.request.await_count == 0
            await cog.aplicar_cargo(inter, view, icone="lua")
            assert bot.http.request.await_count == 0
            await cog.aplicar_cargo(inter, view, nome="Lanterna Azul", cor="lago")
            assert bot.http.request.await_count == 1 and bot.http.request.call_args.kwargs["json"]["icon"] is None
    asyncio.run(c())


def test_sem_beneficio_nao_cria_e_nome_de_equipe_e_barrado():
    async def c():
        async with banco_ctx() as b:
            roles = [cargo(70, "✦ CORES ✦", pos=70)]
            cog, bot, guild, membro, inter = montar(b, roles)
            await cog.aplicar_cargo(inter, SimpleNamespace(atual=None, tipo="apoiador"), nome="Lua", cor="#fff")
            assert bot.http.request.await_count == 0 and "Apoiador" in texto_enviado(inter)
            cog2, bot2, _g, _m, inter2 = montar(b, roles, booster=True)
            await cog2.aplicar_cargo(inter2, SimpleNamespace(atual=None, tipo="booster"), nome="Staff do Mal", cor="#fff")
            assert bot2.http.request.await_count == 0 and "equipe" in texto_enviado(inter2)
    asyncio.run(c())


def test_sem_recurso_do_servidor_nao_manda_degrade():
    async def c():
        async with banco_ctx() as b:
            roles = [cargo(70, "✦ CORES ✦", pos=70)]
            cog, bot, *_r, inter = montar(b, roles, booster=True, features=())
            await cog.aplicar_cargo(inter, SimpleNamespace(atual=None, tipo="booster"), nome="Lua", cor="#fff", holo=True)
            assert bot.http.request.await_count == 0 and "avançadas" in texto_enviado(inter)
    asyncio.run(c())


def test_limite_de_cargos_pessoais():
    async def c():
        async with banco_ctx() as b:
            for i in range(MAX_PESSOAIS):
                await b.atelie_cargo_salvar(G, 1000 + i, 5000 + i, f"x{i}", 1)
            roles = [cargo(70, "✦ CORES ✦", pos=70)]
            cog, bot, *_r, inter = montar(b, roles, booster=True)
            await cog.aplicar_cargo(inter, SimpleNamespace(atual=None, tipo="booster"), nome="Lua", cor="#fff")
            assert bot.http.request.await_count == 0 and "limite" in texto_enviado(inter)
    asyncio.run(c())


def test_sem_separador_nao_cria_cargo():
    async def c():
        async with banco_ctx() as b:
            cog, bot, guild, membro, inter = montar(b, [], booster=True)
            await cog.aplicar_cargo(inter, SimpleNamespace(atual=None, tipo="booster"), nome="Lua", cor="#fff")
            assert bot.http.request.await_count == 0 and "separador" in texto_enviado(inter)
            assert await b.atelie_cargo_obter(G, 7) is None
    asyncio.run(c())


def test_medalha_tirada_pela_equipe_revoga_mas_esconder_nao():
    async def c():
        async with banco_ctx() as b:
            medalha = cargo(100, "🎖️Builder")
            cog, bot, guild, membro, _i = montar(b, [medalha])
            antes = SimpleNamespace(id=7, bot=False, guild=guild, roles=[medalha], premium_since=None)
            depois = SimpleNamespace(id=7, bot=False, guild=guild, roles=[], premium_since=None)
            await b.atelie_medalha_registrar(G, 7, 100, True)
            await cog.on_member_update(antes, depois)  # estava exibindo e sumiu: foi a equipe
            assert await b.atelie_medalha_obter(G, 7, 100) is None
            await b.atelie_medalha_registrar(G, 7, 100, False)  # escondida pela própria pessoa
            await cog.on_member_update(antes, depois)
            assert int((await b.atelie_medalha_obter(G, 7, 100))["exibindo"]) == 0  # continua guardada
            await cog.on_member_update(depois, antes)  # a equipe deu o cargo de novo
            assert int((await b.atelie_medalha_obter(G, 7, 100))["exibindo"]) == 1
    asyncio.run(c())


def test_perdeu_o_beneficio_o_cargo_pessoal_sai_do_banco():
    async def c():
        async with banco_ctx() as b:
            cog, bot, guild, membro, _i = montar(b, [])
            await b.atelie_cargo_salvar(G, 7, 900, "Lua", 1)
            await cog._conferir_beneficio(membro)  # sem Booster, Kitsune ou Apoiador
            assert await b.atelie_cargo_obter(G, 7) is None
    asyncio.run(c())


def test_previa_gera_imagem_e_rascunho_nao_mexe_no_discord():
    from io import BytesIO

    from PIL import Image

    from utils.previa_cargo import previa_cargo

    png = previa_cargo("Luna", 0xE8893A, 0xE37CA6, False, None)
    assert Image.open(BytesIO(png)).size == (960, 330)
    assert previa_cargo("Holo", 0, 0, True, None)[:4] == b"\x89PNG"

    async def c():
        async with banco_ctx() as b:
            roles = [cargo(70, "✦ CORES ✦", pos=70)]
            cog, bot, guild, membro, inter = montar(b, roles, booster=True)
            inter.response.edit_message = AsyncMock()
            view = SimpleNamespace(atual=None, tipo="booster", rascunho={"nome": "", "cor1": 0xE8893A, "cor2": 0, "holo": False, "icone": ""})
            await cog.rascunhar(inter, view, nome="Raposa Lua", cor="#E8893A", cor2="#E37CA6")
            assert view.rascunho["nome"] == "Raposa Lua" and view.rascunho["cor2"] == 0xE37CA6
            kw = inter.response.edit_message.call_args.kwargs
            assert kw["embed"].image.url == "attachment://previa.png" and kw["attachments"][0].filename == "previa.png"
            assert bot.http.request.await_count == 0 and membro.add_roles.await_count == 0  # só rascunho: nada foi para o Discord
            await cog.rascunhar(inter, view, holo=True)
            assert view.rascunho["holo"] is True
    asyncio.run(c())


def test_meu_perfil_salva_visual_frase_e_alternancias():
    async def c():
        async with banco_ctx() as b:
            cog, bot, guild, membro, inter = montar(b, [cargo(70, "✦ CORES ✦", pos=70)])
            view = SimpleNamespace()
            await cog.perfil_mudar(inter, view, cor_nome=0xE37CA6, cena="lago", tom="noite")
            v = await b.perfil_visual_obter(G, 7)
            assert v == {"cor_nome": 0xE37CA6, "cena": "lago", "tom": "noite"}
            await cog.perfil_mudar(inter, view, tom="inexistente", cena="xyz")  # valores fora da lista viram padrão
            assert (await b.perfil_visual_obter(G, 7))["tom"] == "" and (await b.perfil_visual_obter(G, 7))["cena"] == ""
            await cog.perfil_mudar(inter, view, frase="Oi! https://x.com @everyone  vem jogar")
            assert (await b.perfil_config_obter(G, 7))["bio"] == "Oi! vem jogar"
            await cog.perfil_mudar(inter, view, alternar="mostrar_jogo")
            assert (await b.perfil_config_obter(G, 7))["mostrar_jogo"] == 0
            await cog.perfil_mudar(inter, view, alternar="mostrar_instagram")  # sem Instagram aprovado: não liga nada
            assert (await b.perfil_config_obter(G, 7))["mostrar_instagram"] == 1 and "Instagram" in texto_enviado(inter)
            await cog.perfil_mudar(inter, view, cor_nome=0, cena="", tom="")
            assert await b.perfil_visual_obter(G, 7) == {"cor_nome": 0, "cena": "", "tom": ""}
    asyncio.run(c())


# ------------------------------------------------------------------ decoração por cima do cargo de equipe
def test_posicao_acima_da_equipe():
    assert posicao_acima_da_equipe(72, [90, 86]) == 91  # a posição logo acima do cargo decorado mais alto (o Discord põe o movido abaixo da pedida)
    assert posicao_acima_da_equipe(95, [90, 86]) is None  # já está por cima
    assert posicao_acima_da_equipe(72, []) is None  # sem cargo decorado: não mexe


def _papel(rid, pos, cor=0, icone=None, managed=False):
    return Papel(id=rid, position=pos, color=SimpleNamespace(value=cor), display_icon=icone, managed=managed)


def test_cargo_pessoal_sobe_sobre_staff_e_kitsune_sem_mexer_em_quem_nao_tem():
    pessoal, staff, kitsune, cor_simples = _papel(900, 72, cor=0xE37CA6), _papel(90, 90, cor=0xFF8C00, icone="i"), _papel(86, 86, icone="k"), _papel(60, 60, cor=1)
    guild = SimpleNamespace(me=SimpleNamespace(top_role=None), edit_role_positions=AsyncMock(), get_role=lambda rid: pessoal if rid == 900 else None)

    async def rodar(roles):
        guild.edit_role_positions.reset_mock()
        membro = SimpleNamespace(guild=guild, roles=roles)
        movido = await Atelie.subir_sobre_a_equipe(SimpleNamespace(), membro, 900)
        return movido, guild.edit_role_positions.await_args

    movido, chamada = asyncio.run(rodar([pessoal, staff, kitsune, cor_simples]))
    assert movido and list(chamada.args[0].values()) == [91]  # logo acima do Staff, o mais alto dos decorados
    movido, chamada = asyncio.run(rodar([pessoal, kitsune]))
    assert movido and list(chamada.args[0].values()) == [87]
    movido, chamada = asyncio.run(rodar([pessoal, cor_simples]))  # só cargo de cor comum, que já está abaixo
    assert not movido and chamada is None
    movido, chamada = asyncio.run(rodar([pessoal, _papel(99, 99, cor=5, managed=True)]))  # bots/integrações não contam
    assert not movido and chamada is None
