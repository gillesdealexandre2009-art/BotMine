"""Boas-vindas: cargo Novato (dar e tirar pelo prazo) e a festa do primeiro vínculo de conta, com cargos e canais de mentira."""
import asyncio
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import discord

import textos
from cogs.entrada import Entrada
from database import Banco

G = 777


def rodar(corpo):
    return asyncio.run(corpo())


class CargoFalso:
    def __init__(self, rid: int) -> None:
        self.id = rid
        self.members: list = []
        self.managed = False

    def __lt__(self, outro) -> bool:
        return True  # abaixo do cargo da Kiza

    def is_default(self) -> bool:
        return False


class MembroFalso:
    def __init__(self, uid: int, entrou: datetime) -> None:
        self.id = uid
        self.bot = False
        self.joined_at = entrou
        self.mention = f"<@{uid}>"
        self.display_avatar = SimpleNamespace(url="https://cdn.exemplo/a.png")
        self.roles: list = []
        self.guild = None

    async def add_roles(self, cargo, reason=None):
        self.roles.append(cargo)
        cargo.members.append(self)

    async def remove_roles(self, cargo, reason=None):
        self.roles.remove(cargo)
        cargo.members.remove(self)


class CanalFalso(discord.TextChannel):
    def __init__(self) -> None:  # noqa: super não chamado de propósito: é só um canal de mentira
        self.enviadas: list = []
        self.reacoes: list = []

    async def send(self, content=None, **kwargs):
        self.enviadas.append((content, kwargs))
        canal = self

        class Msg:
            async def add_reaction(self, emoji):
                canal.reacoes.append(emoji)

        return Msg()


async def montar(tmp_path, dias=7):
    banco = Banco(str(tmp_path / "t.db"))
    await banco.conectar()
    cargo = CargoFalso(55)
    canal = CanalFalso()
    guild = SimpleNamespace(
        id=G,
        me=SimpleNamespace(top_role=SimpleNamespace()),
        get_role=lambda rid: cargo if rid == 55 else None,
        get_channel=lambda cid: canal if cid == 66 else None,
    )
    # o cargo da Kiza é "maior" que o Novato: pode_gerenciar_cargo compara cargo < guild.me.top_role
    await banco.set_config(G, "cargo_novato", "55")
    await banco.set_config(G, "canal_boas_vindas", "66")
    await banco.set_config(G, "ajuste_novato_dias", str(dias))
    bot = SimpleNamespace(banco=banco, guilds=[guild], get_guild=lambda _g: guild)
    cog = Entrada.__new__(Entrada)
    cog.bot = bot
    return banco, cog, guild, cargo, canal


def test_novato_recebe_o_cargo_e_perde_depois_do_prazo(tmp_path, monkeypatch):
    async def cenario():
        banco, cog, guild, cargo, _ = await montar(tmp_path)
        agora = datetime.now(timezone.utc)
        novo, velho = MembroFalso(1, agora), MembroFalso(2, agora - timedelta(days=30))
        for m in (novo, velho):
            m.guild = guild
        await cog._dar_novato(novo)
        await cog._dar_novato(velho)
        deu = [cargo in novo.roles, cargo in velho.roles]
        # tirar_novatos: o de 30 dias sai, o recém-chegado fica
        import cogs.entrada as modulo

        real_sleep = asyncio.sleep

        async def sem_espera(*_a, **_k):  # sem esperar 1,5 s entre remoções
            await real_sleep(0)

        monkeypatch.setattr(modulo, "asyncio", SimpleNamespace(sleep=sem_espera))
        await Entrada.tirar_novatos.coro(cog)
        depois = [cargo in novo.roles, cargo in velho.roles]
        await banco.fechar()
        return deu, depois

    deu, depois = rodar(cenario)
    assert deu == [True, True] and depois == [True, False]


def test_novato_dias_zero_nao_usa_o_cargo(tmp_path):
    async def cenario():
        banco, cog, guild, cargo, _ = await montar(tmp_path)
        await banco.set_config(G, "ajuste_novato_dias", "0")
        m = MembroFalso(1, datetime.now(timezone.utc))
        m.guild = guild
        await cog._dar_novato(m)
        await banco.fechar()
        return cargo in m.roles

    assert rodar(cenario) is False


def test_festa_do_primeiro_vinculo_so_acontece_uma_vez(tmp_path):
    async def cenario():
        banco, cog, guild, _cargo, canal = await montar(tmp_path)
        m = MembroFalso(1, datetime.now(timezone.utc))
        m.guild = guild
        await cog.celebrar_vinculo(guild, m, "Raposa_*1")
        await cog.celebrar_vinculo(guild, m, "Raposa_*1")  # de novo: não repete
        await banco.fechar()
        return canal.enviadas, canal.reacoes

    enviadas, reacoes = rodar(cenario)
    assert len(enviadas) == 1 and reacoes == ["🦊"]
    e = enviadas[0][1]["embed"]
    assert e.title == textos.VINCULO_FESTA_TITULO and "<@1>" in e.description and "Raposa" in e.description
    assert enviadas[0][1]["allowed_mentions"].everyone is False


def test_boas_vindas_do_discord_tem_os_primeiros_passos():
    assert "vincule sua conta" in textos.BOAS_VINDAS_DESC and "{canal_regras}" in textos.BOAS_VINDAS_DESC and "{mencao}" in textos.BOAS_VINDAS_DESC
    import config

    assert "novato" in config.CARGOS_BASE and config.AJUSTES["novato_dias"][0] == 1 and len(config.CARGOS_BASE) <= 25
