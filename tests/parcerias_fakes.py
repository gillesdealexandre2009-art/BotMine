"""Fakes (sem rede nem Discord real) para os testes de parcerias."""
from __future__ import annotations

import asyncio
import datetime as dt
import itertools
import os
import tempfile
from types import SimpleNamespace
from typing import Any, Optional

import discord

from cogs.parcerias import Parcerias
from database import Banco
from utils import servidores

CASA, PARC1, PARC2 = 1000, 2000, 3000
DONO, ADMIN_PARC, ZE = 10, 20, 30  # dono da VULPUS, admin do servidor parceiro, um membro comum

_msg_ids = itertools.count(5000)


def http_exc(cls, status: int, texto: str = "x"):
    return cls(SimpleNamespace(status=status, reason=texto), texto)


class FakeCanal:
    def __init__(self, cid: int, guild: "FakeGuild", perms: bool = True, falhas: Optional[list] = None) -> None:
        self.id, self.guild, self.perms = cid, guild, perms
        self.name = f"canal-{cid}"
        self.falhas = list(falhas or [])  # exceções a levantar nos próximos envios
        self.enviados: list[dict[str, Any]] = []
        self.convites = 0
        self.msgs: dict[int, Any] = {}  # mensagens postadas (para fetch_message, editar e apagar nos testes de vitrine)

    def permissions_for(self, _me: Any):
        return SimpleNamespace(view_channel=self.perms, send_messages=self.perms, embed_links=self.perms, create_instant_invite=True)

    async def send(self, **kw: Any):
        if self.falhas:
            raise self.falhas.pop(0)
        self.enviados.append(kw)
        mid = next(_msg_ids)
        msg = SimpleNamespace(id=mid, channel=self, edit=self._edit, kw=kw)

        async def _apagar(_mid=mid) -> None:
            self.msgs.pop(_mid, None)

        msg.delete = _apagar
        self.msgs[mid] = msg
        return msg

    async def fetch_message(self, mid: int):
        if mid not in self.msgs:
            raise http_exc(discord.NotFound, 404)
        return self.msgs[mid]

    async def _edit(self, **kw: Any) -> None:
        self.enviados.append({"edicao": True, **kw})

    async def create_invite(self, **kw: Any):
        self.convites += 1
        code = f"trk{self.guild.id}{self.convites}"
        return SimpleNamespace(code=code, url=f"https://discord.gg/{code}")

    @property
    def mention(self) -> str:
        return f"<#{self.id}>"


class FakeGuild:
    def __init__(self, gid: int, nome: str, membros: int = 500, dias: int = 400, dono: int = 0) -> None:
        self.id, self.name, self.member_count = gid, nome, membros
        self.created_at = dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=dias)
        self.verification_level = SimpleNamespace(value=2)
        self.icon = SimpleNamespace(url=f"https://cdn.discordapp.com/icons/{gid}/abc.png")
        self.owner_id = dono
        self.me = SimpleNamespace(id=1)
        self.canais: dict[int, FakeCanal] = {}
        self.rules_channel = None
        self.system_channel = None
        self.saiu = False

    def add_canal(self, cid: int, **kw: Any) -> FakeCanal:
        c = FakeCanal(cid, self, **kw)
        self.canais[cid] = c
        return c

    def get_channel(self, cid: int):
        return self.canais.get(cid)

    def get_member(self, uid: int):
        return getattr(self, "membros", {}).get(uid)

    def get_role(self, rid: int):
        return getattr(self, "cargos", {}).get(rid)

    @property
    def text_channels(self):
        return list(self.canais.values())

    async def leave(self) -> None:
        self.saiu = True


class FakeMembro:
    """Quase um discord.Member: o suficiente para permissões e checagens."""

    def __init__(self, uid: int, guild: FakeGuild, admin: bool = False, manage_guild: bool = False) -> None:
        self.id, self.guild, self.roles = uid, guild, []
        self.guild_permissions = SimpleNamespace(administrator=admin, manage_guild=manage_guild)
        self.display_name = f"user{uid}"
        self.mention = f"<@{uid}>"

    def __str__(self) -> str:
        return self.display_name


class FakeResposta:
    def __init__(self) -> None:
        self.feito = False
        self.mensagens: list[dict[str, Any]] = []

    def is_done(self) -> bool:
        return self.feito

    async def send_message(self, **kw: Any) -> None:
        self.feito = True
        self.mensagens.append(kw)

    async def defer(self, **kw: Any) -> None:
        self.feito = True

    async def send_modal(self, modal: Any) -> None:
        self.feito = True
        self.mensagens.append({"modal": modal})


class FakeInteracao:
    def __init__(self, bot: Any, guild: FakeGuild, user: FakeMembro, canal_id: int = 0, message: Any = None) -> None:
        self.client, self.guild, self.guild_id, self.user = bot, guild, guild.id, user
        self.channel_id, self.message, self.command = canal_id, message, None
        self.response = FakeResposta()
        self.followup = SimpleNamespace(send=self._followup)

    async def _followup(self, **kw: Any) -> None:
        self.response.mensagens.append(kw)

    @property
    def textos(self) -> str:
        partes = []
        for m in self.response.mensagens:
            if "content" in m:
                partes.append(str(m["content"]))
            e = m.get("embed")
            if e is not None:
                partes.append(f"{e.title or ''} {e.description or ''} " + " ".join(str(f.value) for f in e.fields))
        return "\n".join(partes)


class FakeBot:
    def __init__(self, banco: Banco) -> None:
        self.banco = banco
        self.application_id = 777
        self.user = SimpleNamespace(id=777)
        self._guilds: dict[int, FakeGuild] = {}
        self.cogs: dict[str, Any] = {}
        self.convites_validos: dict[str, Any] = {}
        self.usuarios: dict[int, Any] = {}
        self.dono_do_bot = 0

    @property
    def guilds(self):
        return [g for g in self._guilds.values() if servidores.servidor_permitido(g.id)]

    @property
    def todas_guilds(self):
        return list(self._guilds.values())

    def get_guild(self, gid: int):
        return self._guilds.get(gid)

    def get_cog(self, nome: str):
        return self.cogs.get(nome)

    def get_user(self, uid: int):
        return self.usuarios.get(uid)

    async def fetch_user(self, uid: int):
        raise http_exc(discord.NotFound, 404)

    async def is_owner(self, user: Any) -> bool:
        return user.id == self.dono_do_bot

    async def fetch_invite(self, codigo: str, **_kw: Any):
        if codigo not in self.convites_validos:
            raise http_exc(discord.NotFound, 404)
        return self.convites_validos[codigo]


def convite(guild_id: int, permanente: bool = True):
    return SimpleNamespace(guild=SimpleNamespace(id=guild_id), expires_at=None if permanente else dt.datetime.now(dt.timezone.utc) + dt.timedelta(days=1), temporary=False)


class Cenario:
    """VULPUS (casa) com canais de equipe, divulgação e mural; dois servidores parceiros; cog de parcerias montado."""

    def __init__(self) -> None:
        self.banco: Banco
        self.bot: FakeBot
        self.cog: Parcerias
        self.casa: FakeGuild
        self.p1: FakeGuild
        self.p2: FakeGuild


def rodar(corpo, seed: bool = True):
    async def c():
        servidores.descarregar()
        with tempfile.TemporaryDirectory() as d:
            b = Banco(os.path.join(d, "t.db"))
            await b.conectar()
            bot = FakeBot(b)
            cen = Cenario()
            cen.banco, cen.bot = b, bot
            cen.casa = FakeGuild(CASA, "VULPUS", 900, 900, dono=DONO)
            cen.equipe = cen.casa.add_canal(11)
            cen.divulg = cen.casa.add_canal(12)
            cen.mural = cen.casa.add_canal(13)
            cen.p1 = FakeGuild(PARC1, "Toca do Lobo", 300, 200, dono=ADMIN_PARC)
            cen.canal_p1 = cen.p1.add_canal(21)
            cen.p2 = FakeGuild(PARC2, "Vila Neon", 400, 300, dono=ADMIN_PARC + 1)
            cen.canal_p2 = cen.p2.add_canal(31)
            for g in (cen.casa, cen.p1, cen.p2):
                bot._guilds[g.id] = g
            await b.set_config(CASA, "canal_parcerias_equipe", str(cen.equipe.id))
            await b.set_config(CASA, "canal_parcerias_divulgacao", str(cen.divulg.id))
            await b.set_config(CASA, "canal_parcerias", str(cen.mural.id))
            if seed:
                await b.semear_casa([(CASA, "VULPUS")])
                servidores.carregar(await b.servidores_tipos())
            cen.cog = Parcerias(bot)
            bot.cogs["Parcerias"] = cen.cog
            try:
                await corpo(cen)
            finally:
                servidores.descarregar()
                await b.fechar()

    asyncio.run(c())


def staff(cen: Cenario) -> FakeMembro:
    return FakeMembro(DONO, cen.casa)  # dono do servidor: sempre pode


def admin_parceiro(cen: Cenario, guild: FakeGuild) -> FakeMembro:
    return FakeMembro(guild.owner_id, guild, manage_guild=True)
