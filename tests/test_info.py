"""/info: tempo de jogo total, maior sessão, call e posição nos placares (inclusive para quem está fora do TOP)."""
import asyncio

import config
import textos
from cogs.info import coletar, montar_embed
from cogs.placares import TOP
from database import Banco

G = 1


def rodar(c):
    return asyncio.run(c())


async def _vincular(banco, user_id: int, nick: str) -> None:
    async with banco._tx() as conn:
        await conn.execute(
            "INSERT INTO mc_vinculos (guild_id, user_id, mc_id, mc_nome, mc_nome_norm, vinculado_em, visto_em) VALUES (?, ?, ?, ?, ?, 0, 0)",
            (G, user_id, f"id-{user_id}", nick, nick.casefold()),
        )


def _texto(e) -> str:
    return "\n".join(f"{f.name}\n{f.value}" for f in e.fields)


def test_sem_conta_ligada_explica_e_ensina_a_ligar(tmp_path):
    async def c():
        banco = Banco(str(tmp_path / "t.db"))
        await banco.conectar()
        try:
            dados = await coletar(banco, G, 99)
            assert dados["vinculo"] is None and dados["posicoes"] == {}
            texto = _texto(montar_embed("Ana", dados))
            assert "/minecraft vincular" in texto and "não está ligada" in texto
        finally:
            await banco.fechar()

    rodar(c)


def test_conta_ligada_sem_tempo_ainda(tmp_path):
    async def c():
        banco = Banco(str(tmp_path / "t.db"))
        await banco.conectar()
        try:
            await _vincular(banco, 7, "Ana")
            dados = await coletar(banco, G, 7)
            assert dados["vinculo"] is not None and dados["tempo"] is None
            assert "Ainda não tenho tempo de jogo" in _texto(montar_embed("Ana", dados))
        finally:
            await banco.fechar()

    rodar(c)


def test_numeros_posicao_e_quanto_falta_para_o_top(tmp_path):
    async def c():
        banco = Banco(str(tmp_path / "t.db"))
        await banco.conectar()
        try:
            t = 1_000_000
            # 12 jogadores: o jogador i fica (i+1) avisos de 60 s; a "pessoa" (user 7, nick pessoa) é a que menos joga
            for i in range(12):
                nick = "pessoa" if i == 0 else f"j{i}"
                for k in range(i + 2):
                    await banco.mc_tempo_registrar(G, [(nick, nick)], t + 60 * k)
            await _vincular(banco, 7, "pessoa")
            await banco.voz_somar(G, [7], 30)
            await banco.voz_somar(G, [50], 90)
            dados = await coletar(banco, G, 7, agora_s=t + 60 * 12)
            assert dados["total_s"] == 60 and dados["maior_s"] == 60
            pos, quantos, falta = dados["posicoes"]["total"]
            assert pos == 12 and quantos == 12 and falta > 0  # está fora do TOP e falta tempo para entrar
            assert dados["posicoes"]["call"][:2] == (2, 2) and dados["no_top"] is True  # em call está no TOP (só há 2 pessoas)
            texto = _texto(montar_embed("Ana", dados))
            assert "#12" in texto and "faltam" in texto and "Tempo de jogo total" in texto and "Maior sessão seguida" in texto
            assert "30min" in texto and "Posição nos placares" in texto
        finally:
            await banco.fechar()

    rodar(c)


def test_jogando_agora_mostra_a_sessao_atual_e_privacidade_explica_o_motivo(tmp_path):
    async def c():
        banco = Banco(str(tmp_path / "t.db"))
        await banco.conectar()
        try:
            t = 2_000_000
            for k in range(4):
                await banco.mc_tempo_registrar(G, [("ana", "Ana")], t + 60 * k)
            await _vincular(banco, 5, "Ana")
            agora_perto = t + 60 * 3 + 30
            dados = await coletar(banco, G, 5, agora_s=agora_perto)
            assert dados["online"] is True and dados["sessao_s"] == 180
            assert "Jogando agora" in _texto(montar_embed("Ana", dados))
            longe = await coletar(banco, G, 5, agora_s=t + 60 * 3 + 3600)
            assert longe["online"] is False and "<t:" in _texto(montar_embed("Ana", longe))
            async with banco._tx() as conn:
                await conn.execute("INSERT INTO site_preferencias (guild_id, user_id, publico, atualizado) VALUES (?, ?, 0, 0)", (G, 5))
            await banco.set_config(G, "ajuste_placares_respeitar_privacidade", "1")
            privado = await coletar(banco, G, 5, agora_s=agora_perto)
            assert privado["privado"] is True and privado["respeita"] is True
            assert textos.INFO_PLACAR_PRIVADO in _texto(montar_embed("Ana", privado))
        finally:
            await banco.fechar()

    rodar(c)


def test_comando_registrado():
    assert "info" in config.COGS
    from cogs.info import Info
    assert Info.info.name == "info"
    assert TOP == 10
