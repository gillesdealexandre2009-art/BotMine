"""Placares coerentes: formatação única (Discord e site), tempo em call com UM contador (placar e /fidelidade), edição só do que mudou,
um placar com problema não derruba os outros e pausa entre as edições."""
import asyncio
from types import SimpleNamespace

import discord

import config
from cogs import placares as pl
from cogs.fidelidade import Fidelidade
from database import Banco
from utils import placares_fmt as fmt

G = 1


def rodar(c):
    return asyncio.run(c())


def com_banco(tmp_path, corpo):
    async def c():
        banco = Banco(str(tmp_path / "t.db"))
        await banco.conectar()
        try:
            await corpo(banco)
        finally:
            await banco.fechar()

    rodar(c)


def membro(uid, nome="", bot=False, surdo=False):
    return SimpleNamespace(id=uid, display_name=nome or f"M{uid}", joined_at=None, bot=bot, voice=SimpleNamespace(self_deaf=surdo, deaf=False))


def guilda(membros_por_id, canais_de_voz=(), kitsunes=()):
    cargo = SimpleNamespace(members=[membros_por_id[u] for u in kitsunes if u in membros_por_id])
    return SimpleNamespace(
        id=G, get_member=lambda u: membros_por_id.get(u), get_role=lambda rid: cargo, voice_channels=list(canais_de_voz), stage_channels=[], afk_channel=None,
    )


# ------------------------------------------------------------------ formatação única
def test_nome_limpo_sem_mencao_e_com_raposa_depois():
    assert fmt.limpar_nome("  An​a‮   Silva \x00 ") == "Ana Silva"
    assert len(fmt.limpar_nome("x" * 80)) == fmt.LIMITE_NOME and fmt.limpar_nome("x" * 80).endswith("…")
    assert fmt.nome_exibicao("[KNT] Harry", "Harry", True) == "[KNT] Harry 🦊"  # raposa depois do nome, não junto da medalha
    assert fmt.nome_exibicao(None, "Thael") == "Thael"  # sem Discord: o nick do jogo
    assert fmt.nome_exibicao("", "") == "jogador"  # nunca vazio
    assert fmt.nome_exibicao("a_b", None) == "a\\_b"
    assert fmt.nome_exibicao("Ana", "Ana", True, escapar=False) == "Ana"  # o site não leva emoji no nome (usa a flag kitsune)


def test_duracao_igual_no_discord_e_no_site():
    from site_api.comunidade import duracao_curta

    for s in (0, 59, 60, 45 * 60, 3 * 3600 + 20 * 60, 3 * 3600, 86400 - 1, 86400, 2 * 86400 + 5 * 3600, 31 * 3600 + 58 * 60):
        assert pl.duracao(s) == duracao_curta(s) == fmt.formatar_duracao(s)
    assert fmt.formatar_duracao(31 * 3600 + 58 * 60) == "1d 7h" and fmt.formatar_duracao(3 * 3600 + 20 * 60) == "3h20"
    assert fmt.formatar_duracao(-5) == "0min"


def test_linha_de_data_usa_marcas_do_discord():
    assert fmt.linha_de_data(1_700_000_000) == "🕒 Atualizado em <t:1700000000:f> (<t:1700000000:R>)"


# ------------------------------------------------------------------ um contador de call para placar e /fidelidade
def test_tempo_em_call_soma_uma_vez_e_aparece_no_placar_e_na_fidelidade(tmp_path):
    async def corpo(banco):
        ana, beto, bot_, surdo = membro(10, "Ana"), membro(11, "Beto"), membro(12, bot=True), membro(13, surdo=True)
        sala = SimpleNamespace(id=500, members=[ana, beto, bot_, surdo])
        sozinha = SimpleNamespace(id=501, members=[membro(14)])  # sozinho na call não rende
        g = guilda({10: ana, 11: beto}, [sala, sozinha])
        cog = pl.Placares(SimpleNamespace(banco=banco, guilds=[g]))
        # NÃO precisa estar com os placares ligados: o contador é único e serve ao /fidelidade
        for _ in range(95):  # 95 minutos
            await cog.contar_voz()
        assert await banco.voz_minutos_de(G, [10, 11, 12, 13, 14]) == {10: 95, 11: 95}  # bot, ensurdecido e sozinho ficam de fora
        # /fidelidade lê o MESMO contador
        fid = Fidelidade(SimpleNamespace(banco=banco))
        valores = await fid.valores(g, 10)
        assert valores["call_min"] == 95
        # o valor antigo (só da sala fixa) NÃO é mais lido depois da migração única: o /fidelidade segue o contador único
        await banco.somar_fidelidade(G, 11, "call_min", 200)
        assert (await fid.valores(g, 11))["call_min"] == 95
        assert (await fid.valores(g, 99))["call_min"] == 0
        # placar mostra o mesmo número, com o formato único
        e = await cog.montar(g)
        assert "Ana: **1h35**" in e["voz"].description and "Beto: **1h35**" in e["voz"].description

    com_banco(tmp_path, corpo)


def test_quadro_da_fidelidade_mostra_horas_da_call(tmp_path):
    async def corpo(banco):
        await banco.voz_somar(G, [10], 150)
        g = guilda({})
        fid = Fidelidade(SimpleNamespace(banco=banco))
        valores = await fid.valores(g, 10)
        from cogs.fidelidade import formatar_valor

        assert formatar_valor("call_min", valores["call_min"]) == "2h30"

    com_banco(tmp_path, corpo)


# ------------------------------------------------------------------ nomes: quem saiu, sem conta, sem menção
def test_quem_saiu_nunca_vira_mencao(tmp_path):
    async def corpo(banco):
        await banco.voz_somar(G, [10, 20, 30], 60)  # 10 está no servidor; 20 saiu mas tinha conta ligada; 30 saiu sem conta
        await banco._exec(
            "INSERT INTO mc_vinculos (guild_id, user_id, mc_id, mc_nome, mc_nome_norm, vinculado_em, visto_em) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (G, 20, "mc20", "Saiu", "saiu", 1, 1),
        )
        g = guilda({10: membro(10, "Ana")})
        cog = pl.Placares(SimpleNamespace(banco=banco, guilds=[g]))
        texto = (await cog.montar(g))["voz"].description
        assert "<@" not in texto and "Ana" in texto and "Saiu" in texto and texto.count("**1h**") == 2  # o 30 (sem conta) é pulado
        # jogo: nick sem conta aparece como está; conta ligada com a pessoa fora do servidor também mostra o nick
        await banco.mc_tempo_registrar(G, [("lia", "Lia"), ("saiu", "Saiu")], 1000)
        await banco.mc_tempo_registrar(G, [("lia", "Lia"), ("saiu", "Saiu")], 1060)
        total = (await cog.montar(g))["total"].description
        assert "Lia" in total and "Saiu" in total and "<@" not in total

    com_banco(tmp_path, corpo)


# ------------------------------------------------------------------ publicação: só o que mudou, falhas isoladas, pausa entre edições
class CanalFalso(discord.TextChannel):
    __slots__ = ()


def canal_falso():
    c = object.__new__(CanalFalso)
    c.id = 777
    return c


def preparar(monkeypatch, banco, g, falhas=()):
    editados = []

    async def publicar_falso(bot, guild, canal, chave, *, embeds, **k):
        if chave.removeprefix("placar_") in falhas:
            raise discord.HTTPException(SimpleNamespace(status=500, reason="x"), "erro")
        editados.append((chave.removeprefix("placar_"), embeds[0].description))

    monkeypatch.setattr(pl, "publicar_ou_editar", publicar_falso)
    cog = pl.Placares(SimpleNamespace(banco=banco, guilds=[g]))

    async def _canal(guild):
        return canal_falso()

    cog._canal = _canal  # type: ignore[method-assign]
    pausas = []

    async def dormir(s):
        pausas.append(s)

    monkeypatch.setattr(pl.asyncio, "sleep", dormir)
    return cog, editados, pausas


def test_placar_sem_mudanca_nao_e_editado_de_novo_mas_renova_depois_de_1h(tmp_path, monkeypatch):
    async def corpo(banco):
        await banco.voz_somar(G, [10], 60)
        g = guilda({10: membro(10, "Ana")})
        cog, editados, pausas = preparar(monkeypatch, banco, g)
        await cog.publicar(g)
        assert sorted(c for c, _ in editados) == ["abates", "duelos", "reis", "sessao", "total", "voz"]
        assert all("🕒 Atualizado em <t:" in d for _, d in editados)  # data real em cada placar
        editados.clear()
        await cog.publicar(g)  # nada mudou
        assert editados == []
        await banco.voz_somar(G, [10], 5)  # só a call mudou
        await cog.publicar(g)
        assert [c for c, _ in editados] == ["voz"]
        editados.clear()
        # sem mudança, mas passou mais de 1 h desde a edição: renova (a data não fica velha)
        for chave, (assinatura, quando) in list(cog._ultimos.items()):
            cog._ultimos[chave] = (assinatura, quando - pl.RENOVAR_APOS_S - 1)
        await cog.publicar(g)
        assert sorted(c for c, _ in editados) == ["abates", "duelos", "reis", "sessao", "total", "voz"]
        # forçar (botão do /setup) edita tudo
        editados.clear()
        await cog.publicar(g, forcar=True)
        assert len(editados) == 6

    com_banco(tmp_path, corpo)


def test_um_placar_com_erro_nao_derruba_os_outros(tmp_path, monkeypatch):
    async def corpo(banco):
        await banco.voz_somar(G, [10], 60)
        g = guilda({10: membro(10, "Ana")})
        # 1) falha no Discord ao editar um placar
        cog, editados, _ = preparar(monkeypatch, banco, g, falhas=("sessao",))
        await cog.publicar(g)
        assert sorted(c for c, _ in editados) == ["abates", "duelos", "reis", "total", "voz"]
        assert (G, "sessao") not in cog._ultimos  # não foi publicado: tenta de novo na próxima volta
        # 2) falha ao montar os dados de um placar (banco com problema só nele)
        cog2, editados2, _ = preparar(monkeypatch, banco, g)

        async def quebrado(*a, **k):
            raise RuntimeError("consulta falhou")

        banco.duelos_ranking = quebrado  # type: ignore[method-assign]
        montados = await cog2.montar(g)
        assert "duelos" not in montados and {"voz", "sessao", "total", "abates", "reis"} <= set(montados)
        await cog2.publicar(g)
        assert "duelos" not in [c for c, _ in editados2] and len(editados2) == 5

    com_banco(tmp_path, corpo)


def test_edita_um_de_cada_vez_com_pausa_e_o_loop_isola_servidores(tmp_path, monkeypatch):
    async def corpo(banco):
        g = guilda({})
        cog, editados, pausas = preparar(monkeypatch, banco, g)
        await cog.publicar(g)
        assert len(editados) == 6 and pausas == [pl.PAUSA_ENTRE_PLACARES_S] * 5  # pausa entre cada placar (não antes do primeiro)
        assert pl.INTERVALO_MIN == 30 and cog.atualizar.minutes == 30  # confere a cada 30 min
        # o loop: um servidor que dá erro não impede o seguinte
        visitados = []
        ruim = SimpleNamespace(id=1)
        bom = SimpleNamespace(id=2)

        async def ligado(gid):
            return True

        async def publicar(guild, forcar=False):
            visitados.append(guild.id)
            if guild.id == 1:
                raise RuntimeError("servidor 1 com problema")

        cog.bot.guilds = [ruim, bom]
        cog.ligado = ligado  # type: ignore[method-assign]
        cog.publicar = publicar  # type: ignore[method-assign]
        await cog.atualizar()
        assert visitados == [1, 2]

    com_banco(tmp_path, corpo)


def test_site_usa_o_mesmo_nome_e_a_mesma_duracao(tmp_path):
    from site_api.comunidade import Comunidade

    async def corpo(banco):
        await banco.voz_somar(G, [10, 20], 31 * 60 + 58)
        await banco._exec(
            "INSERT INTO mc_vinculos (guild_id, user_id, mc_id, mc_nome, mc_nome_norm, vinculado_em, visto_em) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (G, 20, "mc20", "Saiu", "saiu", 1, 1),
        )
        membros = {10: SimpleNamespace(id=10, display_name="  An​a  ", display_avatar=SimpleNamespace(url="u"))}
        g = guilda(membros)
        c = Comunidade(SimpleNamespace(banco=banco), SimpleNamespace())
        itens = await c._ranking("call", g)
        assert [i["nome"] for i in itens] == ["Ana", "Saiu"]  # quem saiu mas tem conta ligada aparece pelo nick, igual ao Discord
        assert itens[0]["valor"] == itens[1]["valor"] == fmt.formatar_duracao((31 * 60 + 58) * 60)

    com_banco(tmp_path, corpo)


# ================================================================== correções da revisão técnica
def test_migracao_unica_do_call_antigo_nao_congela_o_progresso(tmp_path):
    async def corpo():
        caminho = str(tmp_path / "m.db")
        banco = Banco(caminho)
        await banco.conectar()
        try:
            await banco.somar_fidelidade(G, 10, "call_min", 50)  # valor antigo (só da sala fixa)
            await banco.somar_fidelidade(G, 11, "call_min", 200)
            await banco.voz_somar(G, [10], 120)  # o contador único já tinha mais para a pessoa 10
            ana, beto = membro(10, "Ana"), membro(11, "Beto")
            sala = SimpleNamespace(id=500, members=[ana, beto])
            g = guilda({10: ana, 11: beto}, [sala])
            fid = Fidelidade(SimpleNamespace(banco=banco))
            assert (await fid.valores(g, 10))["call_min"] == 120  # maior entre 50 e 120
            assert (await fid.valores(g, 11))["call_min"] == 200  # o antigo era maior: passa para o contador único UMA vez
            assert await banco.voz_minutos_de(G, [10, 11]) == {10: 120, 11: 200}
            # a call continua andando para quem tinha o antigo maior (um piso permanente travaria em 200)
            cog = pl.Placares(SimpleNamespace(banco=banco, guilds=[g]))
            for _ in range(60):
                await cog.contar_voz()
            assert (await fid.valores(g, 11))["call_min"] == 260
            assert (await fid.valores(g, 10))["call_min"] == 180
            # o valor antigo não é mais consultado: mexer nele não muda nada, e a migração não roda de novo
            await banco.somar_fidelidade(G, 11, "call_min", 9999)
            assert (await fid.valores(g, 11))["call_min"] == 260
            assert await banco.voz_migrar_do_legado(G) == 0
        finally:
            await banco.fechar()
        # a marca vive no banco: depois de reiniciar o bot a migração continua feita (nada é somado duas vezes)
        banco2 = Banco(caminho)
        await banco2.conectar()
        try:
            assert await banco2.voz_migrar_do_legado(G) == 0
            assert await banco2.voz_minutos_de(G, [11]) == {11: 260}
        finally:
            await banco2.fechar()

    rodar(corpo)


def test_ranking_da_fidelidade_inclui_quem_so_tinha_call_antiga(tmp_path):
    async def corpo(banco):
        await banco.somar_fidelidade(G, 30, "call_min", 90)  # só tem o valor antigo
        fid = Fidelidade(SimpleNamespace(banco=banco))
        await fid.minutos_em_call(G, [30])
        assert await banco.voz_minutos_de(G, [30]) == {30: 90}  # já está no contador único (e portanto no placar e no site)

    com_banco(tmp_path, corpo)


def test_nomes_neutralizam_mencao_data_canal_emoji_e_quebras_de_linha():
    for perigoso in ("<@123>", "<@!123>", "<@&9>", "<#5>", "<t:0:R>", "<:x:1>", "<a:x:1>", "oi <@1> tchau"):
        saida = fmt.nome_exibicao(perigoso, None)
        assert "<" not in saida and ">" not in saida, perigoso
    assert fmt.limpar_nome("Ana\nSilva") == "Ana Silva" and fmt.limpar_nome("Ana\tSilva\r\nSouza") == "Ana Silva Souza"
    assert fmt.limpar_nome("AㅤB") == "AB" and fmt.limpar_nome("A⠀B") == "AB"
    assert fmt.limpar_nome("A­B") == "AB" and fmt.limpar_nome("A؜B") == "AB"
    assert fmt.nome_exibicao("ㅤ⠀", None) == "jogador"  # só invisíveis: cai no nome padrão
    assert fmt.limpar_nome("a‍b") == "ab"  # ZWJ solto some
    familia = "👨‍👩‍👧 Silva"
    assert fmt.limpar_nome(familia) == familia  # sequência de emoji continua inteira
    assert fmt.limpar_nome("x" * 80).endswith("…") and len(fmt.limpar_nome("x" * 80)) == fmt.LIMITE_NOME


def test_rodape_fala_da_renovacao_de_1_hora():
    import textos

    assert "30 minutos" in textos.PLACAR_RODAPE and "hora" in textos.PLACAR_RODAPE


def test_qualquer_erro_ao_publicar_um_placar_nao_derruba_os_outros(tmp_path, monkeypatch):
    async def corpo(banco):
        await banco.voz_somar(G, [10], 60)
        g = guilda({10: membro(10, "Ana")})
        editados = []

        async def publicar_falso(bot, guild, canal, chave, *, embeds, **k):
            if chave == "placar_sessao":
                raise RuntimeError("erro do banco ou da rede, não do Discord")
            editados.append(chave.removeprefix("placar_"))

        monkeypatch.setattr(pl, "publicar_ou_editar", publicar_falso)

        async def dormir(s):
            return None

        monkeypatch.setattr(pl.asyncio, "sleep", dormir)
        cog = pl.Placares(SimpleNamespace(banco=banco, guilds=[g]))

        async def _canal(guild):
            return canal_falso()

        cog._canal = _canal  # type: ignore[method-assign]
        await cog.publicar(g)
        assert sorted(editados) == ["abates", "duelos", "reis", "total", "voz"]  # os outros quatro seguiram
        assert (G, "sessao") not in cog._ultimos

    com_banco(tmp_path, corpo)


def test_falha_na_lista_de_kitsunes_ou_no_canal_nao_derruba(tmp_path, monkeypatch):
    async def corpo(banco):
        await banco.voz_somar(G, [10], 60)
        g = guilda({10: membro(10, "Ana")})
        cog = pl.Placares(SimpleNamespace(banco=banco, guilds=[g]))

        async def quebrado(guild):
            raise RuntimeError("cargo indisponível")

        cog._kitsunes = quebrado  # type: ignore[method-assign]
        montados = await cog.montar(g)
        assert len(montados) == 6 and "Ana" in montados["voz"].description  # sai sem a raposa, mas sai
        cog._canal = quebrado  # type: ignore[method-assign]
        assert await cog.publicar(g) is None  # não levanta

    com_banco(tmp_path, corpo)


def test_publicacoes_simultaneas_do_mesmo_servidor_nao_se_misturam(tmp_path, monkeypatch):
    async def corpo(banco):
        g = guilda({})
        ativos, maximo, editados = [0], [0], []

        async def publicar_falso(bot, guild, canal, chave, *, embeds, **k):
            ativos[0] += 1
            maximo[0] = max(maximo[0], ativos[0])
            await asyncio.sleep(0.05)  # cede o controle por um tempo real (o banco responde numa thread): sem trava, a outra publicação entraria aqui
            ativos[0] -= 1
            editados.append(chave)

        monkeypatch.setattr(pl, "publicar_ou_editar", publicar_falso)
        monkeypatch.setattr(pl, "PAUSA_ENTRE_PLACARES_S", 0)
        cog = pl.Placares(SimpleNamespace(banco=banco, guilds=[g]))

        async def _canal(guild):
            return canal_falso()

        cog._canal = _canal  # type: ignore[method-assign]
        await asyncio.gather(cog.publicar(g, forcar=True), cog.publicar(g, forcar=True))  # botão do /setup + loop ao mesmo tempo
        assert maximo[0] == 1 and len(editados) == 12

    com_banco(tmp_path, corpo)


def _privado(banco, uid):
    return banco._exec("INSERT INTO site_preferencias (guild_id, user_id, publico, atualizado) VALUES (?, ?, 0, 1)", (G, uid))


def test_ajuste_de_privacidade_esconde_do_discord_quem_o_site_esconde(tmp_path):
    async def corpo(banco):
        await banco.voz_somar(G, [10, 20], 60)
        await banco._exec(
            "INSERT INTO mc_vinculos (guild_id, user_id, mc_id, mc_nome, mc_nome_norm, vinculado_em, visto_em) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (G, 20, "mc20", "Lia", "lia", 1, 1),
        )
        await banco.mc_tempo_registrar(G, [("lia", "Lia"), ("bob", "Bob")], 1000)
        await banco.mc_tempo_registrar(G, [("lia", "Lia"), ("bob", "Bob")], 1060)
        await _privado(banco, 20)
        g = guilda({10: membro(10, "Ana"), 20: membro(20, "Lia")})
        cog = pl.Placares(SimpleNamespace(banco=banco, guilds=[g]))
        # padrão (desligado) = comportamento de sempre: o Discord mostra todo mundo
        padrao = await cog.montar(g)
        assert "Lia" in padrao["voz"].description and "Lia" in padrao["total"].description
        # ligado: some de TODOS os placares, o resto continua
        await banco.set_config(G, "ajuste_placares_respeitar_privacidade", "1")
        ligado = await cog.montar(g)
        assert "Lia" not in ligado["voz"].description and "Ana" in ligado["voz"].description
        assert "Lia" not in ligado["total"].description and "Bob" in ligado["total"].description
        assert "Lia" not in ligado["sessao"].description
        # se a lista de privados não puder ser lida, NENHUM placar é atualizado (não expõe ninguém por engano)
        async def falha(gid):
            raise RuntimeError("banco indisponível")

        banco.site_privados = falha  # type: ignore[method-assign]
        assert await cog.montar(g) == {}

    com_banco(tmp_path, corpo)


def test_ajuste_de_privacidade_existe_e_vem_desligado():
    assert config.AJUSTES["placares_respeitar_privacidade"][0] == 0
