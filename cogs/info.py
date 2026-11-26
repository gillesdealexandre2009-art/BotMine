"""/info: o que a Kiza sabe de você (tempo de jogo total, maior sessão, tempo em call e posição nos placares).

Existe porque nem todo mundo aparece nos placares do #placares: eles só mostram o TOP 10, o tempo de jogo é guardado pelo nick do Minecraft (quem
não ligou a conta com /minecraft vincular só aparece pelo nick), e quem desligou o perfil público no site pode ficar escondido. Aqui cada pessoa vê os
próprios números, a posição de verdade ("#37 de 120") e o motivo de aparecer ou não. A resposta é sempre privada (ephemeral)."""
from __future__ import annotations

import asyncio
import logging
from io import BytesIO
from typing import TYPE_CHECKING, Optional

import discord
from discord import app_commands
from discord.ext import commands

import config
import textos
from cogs.placares import TOP
from database.placares import LACUNA_SESSAO_S
from database.util import agora
from utils.helpers import embed
try:  # o painel de imagem precisa de numpy; sem ele os comandos continuam e respondem com o embed
    from utils import painel
except ImportError:  # pragma: no cover
    painel = None
from utils.permissoes import nivel_do_membro
from utils.placares_fmt import formatar_duracao

if TYPE_CHECKING:  # pragma: no cover
    from main import Kiza

log = logging.getLogger("kiza.info")


async def coletar(banco, guild_id: int, user_id: int, agora_s: Optional[int] = None) -> dict:
    """Junta tudo o que o /info mostra de uma pessoa. Só leitura. `agora_s` existe para os testes."""
    agora_s = agora() if agora_s is None else agora_s
    vinculo = await banco.mc_vinculo_de_usuario(guild_id, user_id)
    dados: dict = {"vinculo": vinculo, "nick": str(vinculo["mc_nome"]) if vinculo is not None else "", "tempo": None, "online": False, "posicoes": {}}
    if vinculo is not None:
        tempo = await banco.mc_tempo_de(guild_id, str(vinculo["mc_nome"]))  # (database/site.py: normaliza o nick)
        dados["tempo"] = tempo
        if tempo is not None:
            total, maior, sessao, visto = (int(tempo[k]) for k in ("total_s", "maior_s", "sessao_s", "visto_em"))
            dados.update(total_s=total, maior_s=maior, sessao_s=sessao, visto_em=visto, online=0 <= agora_s - visto <= LACUNA_SESSAO_S)
            for chave, coluna, valor in (("total", "total_s", total), ("maior", "maior_s", maior)):
                if valor > 0:
                    pos, quantos = await banco.mc_tempo_posicao(guild_id, coluna, valor)
                    falta = 0
                    if pos > TOP:
                        falta = max(0, await banco.mc_tempo_corte(guild_id, coluna, TOP) - valor)
                    dados["posicoes"][chave] = (pos, quantos, falta)
    minutos = (await banco.voz_minutos_de(guild_id, [user_id])).get(user_id, 0)
    dados["voz_min"] = minutos
    if minutos > 0:
        pos, quantos = await banco.voz_posicao(guild_id, minutos)
        falta = max(0, await banco.voz_corte(guild_id, TOP) - minutos) * 60 if pos > TOP else 0
        dados["posicoes"]["call"] = (pos, quantos, falta)
    dados["privado"] = user_id in await banco.site_privados(guild_id)
    dados["respeita"] = bool(await banco.ajuste(guild_id, "placares_respeitar_privacidade"))
    dados["no_top"] = any(pos <= TOP for pos, _q, _f in dados["posicoes"].values())
    return dados


def montar_embed(nome: str, dados: dict, voce: bool = True) -> discord.Embed:
    """O embed do /info a partir do que `coletar` devolveu."""
    e = embed(textos.INFO_TITULO.format(nome=nome))
    quem = "você" if voce else "essa pessoa"
    if dados["vinculo"] is None:
        e.add_field(name=textos.INFO_CAMPO_JOGO.format(nick="?"), value=textos.INFO_SEM_VINCULO.format(voce=quem), inline=False)
    elif dados["tempo"] is None:
        e.add_field(name=textos.INFO_CAMPO_JOGO.format(nick=dados["nick"]), value=textos.INFO_SEM_TEMPO.format(nick=dados["nick"]), inline=False)
    else:
        linhas = [textos.INFO_LINHA_TOTAL.format(valor=formatar_duracao(dados["total_s"])), textos.INFO_LINHA_MAIOR.format(valor=formatar_duracao(dados["maior_s"]))]
        if dados["online"]:
            linhas.append(textos.INFO_LINHA_AGORA.format(valor=formatar_duracao(dados["sessao_s"])))
        else:
            linhas.append(textos.INFO_LINHA_VISTO.format(quando=f"<t:{dados['visto_em']}:R>"))
        e.add_field(name=textos.INFO_CAMPO_JOGO.format(nick=dados["nick"]), value="\n".join(linhas), inline=False)
    e.add_field(
        name=textos.INFO_CAMPO_CALL,
        value=textos.INFO_LINHA_CALL.format(valor=formatar_duracao(dados["voz_min"] * 60)) if dados["voz_min"] > 0 else textos.INFO_CALL_NADA,
        inline=False,
    )
    posicoes = []
    for chave in ("total", "maior", "call"):
        if chave not in dados["posicoes"]:
            continue
        pos, quantos, falta = dados["posicoes"][chave]
        nome_pos = textos.INFO_POS_NOMES[chave]
        if pos <= TOP:
            posicoes.append(textos.INFO_POS_DENTRO.format(nome=nome_pos, posicao=pos, total=quantos, top=TOP))
        else:
            posicoes.append(textos.INFO_POS_FORA.format(nome=nome_pos, posicao=pos, total=quantos, top=TOP, falta=formatar_duracao(falta)))
    if posicoes:
        e.add_field(name=textos.INFO_CAMPO_POSICAO, value="\n".join(posicoes), inline=False)
    if dados["privado"] and dados["respeita"]:
        aparece = textos.INFO_PLACAR_PRIVADO
    elif dados["privado"]:
        aparece = textos.INFO_PLACAR_PRIVADO_SO_SITE
    elif dados["no_top"]:
        aparece = textos.INFO_PLACAR_APARECE.format(top=TOP)
    else:
        aparece = textos.INFO_PLACAR_ESCONDIDO.format(top=TOP)
    e.add_field(name=textos.INFO_CAMPO_PLACAR, value=aparece, inline=False)
    e.set_footer(text=textos.INFO_RODAPE)
    return e


def resumo_para_perfil(dados: dict) -> Optional[dict]:
    """O que o cartão do /perfil mostra do jogo (os mesmos números do /info), já formatado. None se não há tempo de jogo registrado."""
    if dados["vinculo"] is None or dados["tempo"] is None:
        return None
    pos = {chave: f"#{p} de {q}" for chave, (p, q, _f) in dados["posicoes"].items()}
    return {
        "nick": dados["nick"],
        "total": formatar_duracao(dados["total_s"]),
        "maior": formatar_duracao(dados["maior_s"]),
        "call": formatar_duracao(dados["voz_min"] * 60) if dados["voz_min"] > 0 else None,
        "agora": formatar_duracao(dados["sessao_s"]) if dados["online"] else None,
        "visto": None if dados["online"] else tempo_relativo(dados["visto_em"]),
        "posicoes": pos,
    }


def montar_imagem(nome: str, dados: dict, voce: bool, avatar: Optional[bytes]) -> bytes:
    """O painel de imagem do /info (utils/painel.py) a partir do que `coletar` devolveu."""
    quem = "você" if voce else "essa pessoa"
    total = maior = agora = visto = nick = sem_jogo = None
    if dados["vinculo"] is None:
        sem_jogo = textos.INFO_SEM_VINCULO.format(voce=quem)
    elif dados["tempo"] is None:
        nick = dados["nick"]
        sem_jogo = textos.INFO_SEM_TEMPO.format(nick=dados["nick"])
    else:
        nick = dados["nick"]
        total, maior = formatar_duracao(dados["total_s"]), formatar_duracao(dados["maior_s"])
        if dados["online"]:
            agora = formatar_duracao(dados["sessao_s"])
        else:
            visto = tempo_relativo(dados["visto_em"])
    posicoes = []
    for chave in ("total", "maior", "call"):
        if chave not in dados["posicoes"]:
            continue
        pos, quantos, falta = dados["posicoes"][chave]
        nota = f"no TOP {TOP}" if pos <= TOP else f"faltam {formatar_duracao(falta)} para o TOP {TOP}"
        posicoes.append((textos.INFO_POS_NOMES[chave], pos, quantos, nota))
    if dados["privado"] and dados["respeita"]:
        placar = textos.INFO_PLACAR_PRIVADO
    elif dados["privado"]:
        placar = textos.INFO_PLACAR_PRIVADO_SO_SITE
    elif dados["no_top"]:
        placar = textos.INFO_PLACAR_APARECE.format(top=TOP)
    else:
        placar = textos.INFO_PLACAR_ESCONDIDO.format(top=TOP)
    call = formatar_duracao(dados["voz_min"] * 60) if dados["voz_min"] > 0 else None
    return painel.info(nome=nome, nick=nick, total=total, maior=maior, agora=agora, visto=visto, call=call, posicoes=posicoes, placar=placar, sem_jogo=sem_jogo, avatar_bytes=avatar)


def tempo_relativo(ts: int) -> str:
    """'há 3 h' a partir de um timestamp em segundos (a imagem não renderiza <t:..:R> do Discord)."""
    seg = max(0, int(agora()) - int(ts))
    if seg < 90:
        return "agora há pouco"
    if seg < 5400:
        return f"há {seg // 60} min"
    if seg < 172800:
        return f"há {seg // 3600} h"
    return f"há {seg // 86400} dias"


class Info(commands.Cog):
    def __init__(self, bot: "Kiza") -> None:
        self.bot = bot

    @app_commands.command(name="info", description=textos.DESC_INFO)
    @app_commands.describe(membro="Só a equipe pode ver a info de outra pessoa")
    @app_commands.guild_only()
    @app_commands.checks.cooldown(1, 5.0)
    async def info(self, interaction: discord.Interaction, membro: Optional[discord.Member] = None) -> None:
        alvo = membro or interaction.user
        if alvo.id != interaction.user.id:
            nivel = await nivel_do_membro(self.bot, interaction.user) if isinstance(interaction.user, discord.Member) else 0
            if nivel < config.NIVEL_HELPER:
                await interaction.response.send_message(textos.INFO_SO_EQUIPE, ephemeral=True)
                return
        await interaction.response.defer(ephemeral=True)
        dados = await coletar(self.bot.banco, interaction.guild_id, alvo.id)
        voce = alvo.id == interaction.user.id
        try:
            avatar = await painel.avatar_de(alvo)
            png = await asyncio.to_thread(montar_imagem, alvo.display_name, dados, voce, avatar)
        except Exception:  # a imagem é o jeito bonito; se falhar, o embed de sempre responde
            log.exception("Falha ao desenhar o painel do /info")
            await interaction.followup.send(embed=montar_embed(alvo.display_name, dados, voce=voce), ephemeral=True)
            return
        await interaction.followup.send(content=textos.INFO_RODAPE, file=discord.File(BytesIO(png), filename="info-kiza.png"), ephemeral=True)


async def setup(bot: "Kiza") -> None:
    await bot.add_cog(Info(bot))
