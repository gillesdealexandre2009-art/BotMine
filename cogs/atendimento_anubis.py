"""Atendimento agora é da ANÚBIS (Solaris): este módulo só leva a pessoa até lá.

Os tíquetes saíram da Kiza: quem cuida de tudo que é administração da rede é a Solaris, no servidor da ANÚBIS. Aqui ficam apenas os botões
antigos do painel de tíquetes da VULPUS (que continuam nas mensagens já publicadas), respondendo com o caminho certo em vez de «falhou».
O destino é o convite da ANÚBIS (`ANUBIS_CONVITE`, criado pelo dono) ou, enquanto não existir, o site da ANÚBIS (`ANUBIS_SITE_URL`)."""
from __future__ import annotations

import os
import re

import discord
from discord.ext import commands

SITE_PADRAO = "https://siteanubis-production.up.railway.app"
TEXTO = ("🎫 **O atendimento mudou para a ANÚBIS.** A Solaris cuida de tudo que é administração da rede, inclusive os tíquetes da VULPUS.\n"
         "Entre no servidor da ANÚBIS, abra o painel de atendimento e escolha **VULPUS**. Só você e a equipe veem o canal.")


CONVITE_PADRAO = "https://discord.gg/eF4zZEY7F8"  # convite permanente do servidor da ANÚBIS (não expira); `ANUBIS_CONVITE` no ambiente tem prioridade
TEXTO_PARCERIA = ("Os pedidos de parceria da VULPUS passaram a ser feitos na **ANÚBIS**, o servidor central da rede. Aqui não há mais formulário.\n\n"
                  "**Como pedir**\n"
                  "1. Toque em **Ir para a ANÚBIS** e entre no servidor.\n"
                  "2. No canal **🎫・atendimento**, toque em **Abrir tíquete** e escolha **VULPUS**.\n"
                  "3. Escreva **Parceria** no assunto e conte o nome do seu servidor, o convite e quantos membros ele tem.\n"
                  "4. A equipe responde no seu tíquete. Quem decide é uma pessoa, nunca a Kiza.")


def convite() -> str:
    """Convite direto para o servidor da ANÚBIS (o do ambiente, se válido; senão o permanente)."""
    valor = (os.environ.get("ANUBIS_CONVITE") or "").strip()
    return valor if re.match(r"^https://discord\.(gg|com/invite)/[\w-]+$", valor) else CONVITE_PADRAO


def destino() -> str:
    convite = (os.environ.get("ANUBIS_CONVITE") or "").strip()
    if re.match(r"^https://discord\.(gg|com/invite)/[\w-]+$", convite):
        return convite
    site = (os.environ.get("ANUBIS_SITE_URL") or SITE_PADRAO).strip().rstrip("/")
    return site + "/ecossistema/"


def botao_ir(url: str = "") -> discord.ui.Button:
    return discord.ui.Button(style=discord.ButtonStyle.link, label="Ir para a ANÚBIS", emoji="🏺", url=url or destino())


def aviso() -> tuple[discord.Embed, discord.ui.View]:
    """Mensagem que substitui o painel antigo de tíquetes no canal da VULPUS."""
    e = discord.Embed(title="🎫 Atendimento na ANÚBIS", description=TEXTO, colour=0xF5B942)
    e.set_footer(text="A Kiza fica com a VULPUS; a Solaris cuida do atendimento")
    v = discord.ui.View(timeout=None)
    v.add_item(botao_ir())
    return e, v


def aviso_parceria() -> tuple[discord.Embed, discord.ui.View]:
    """Mensagem do canal de pedir parceria da VULPUS: leva a pessoa para a ANÚBIS, onde as parcerias são tratadas."""
    e = discord.Embed(title="🤝 Parceria agora é na ANÚBIS", description=TEXTO_PARCERIA, colour=0xF5B942)
    e.set_footer(text="A Kiza fica com a VULPUS; a Solaris cuida das parcerias e do atendimento")
    v = discord.ui.View(timeout=None)
    v.add_item(botao_ir(convite()))
    return e, v


class BotaoLegado(discord.ui.DynamicItem[discord.ui.Button], template=r"kiza:ticket:(?:abrir:[A-Za-z0-9_]+|assumir|fechar)"):
    """Qualquer botão do painel antigo de tíquetes: responde só para quem clicou e mostra o caminho novo."""

    def __init__(self, custom_id: str = "kiza:ticket:abrir:x") -> None:
        super().__init__(discord.ui.Button(label="Atendimento", custom_id=custom_id))

    @classmethod
    async def from_custom_id(cls, interaction, item, match):  # noqa: ANN001
        return cls(item.custom_id)

    async def callback(self, interaction: discord.Interaction) -> None:
        v = discord.ui.View(timeout=60)
        v.add_item(botao_ir())
        await interaction.response.send_message(TEXTO, view=v, ephemeral=True)


class AtendimentoAnubis(commands.Cog):
    def __init__(self, bot) -> None:
        self.bot = bot

    async def cog_load(self) -> None:
        self.bot.add_dynamic_items(BotaoLegado)


async def setup(bot) -> None:
    await bot.add_cog(AtendimentoAnubis(bot))
