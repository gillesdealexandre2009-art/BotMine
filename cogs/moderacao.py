"""Moderação: /warn /avisos /remover-aviso /caso /timeout /remover-timeout /kick /ban /ban-minecraft /unban /banidos /limpar.

Cada ação vira um "caso" numerado no banco e é registrada no canal de logs de moderação.
"""
from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass
from datetime import timedelta
from typing import TYPE_CHECKING, Any, Optional

import aiohttp
import discord
from discord import app_commands
from discord.ext import commands, tasks

import config
import textos
from utils.helpers import agora_ts, embed, enviar_log, formatar_duracao, parse_duracao, responder, truncar
from utils.moderacao_regras import contexto_do_erro, explicar_erro, motivo_do_discord, verificar_alvo
from utils.permissoes import exigir_nivel, exigir_permissao, nivel_do_membro

if TYPE_CHECKING:  # pragma: no cover
    from main import Kiza

log = logging.getLogger("kiza.moderacao")

TIPOS_CASO = {
    "warn": ("⚠️ Aviso", config.COR_AVISO),
    "timeout": ("⏳ Timeout", 0xE67E22),
    "untimeout": ("✅ Timeout removido", config.COR_OK),
    "kick": ("👢 Expulsão", 0xE74C3C),
    "ban": ("🔨 Banimento", 0xC0392B),
    "unban": ("♻️ Desbanimento", config.COR_OK),
    "exilio": ("🚫 Exílio (Minecraft)", 0xD35400),
    "fim_exilio": ("🕊️ Exílio encerrado", config.COR_OK),
    "mute": ("🔇 Silêncio (Minecraft)", 0xCA6F1E),
    "desmute": ("🔊 Silêncio encerrado (Minecraft)", config.COR_OK),
    "suspensao": ("⏸️ Suspensão preventiva", 0xE59866),
    "reavaliacao": ("🔎 Reavaliação", config.COR_INFO),
    "limpar": ("🧹 Limpeza", config.COR_INFO),
    "automod": ("🤖 Automod", config.COR_AVISO),
    "confisco": ("🎒 Confisco de itens", 0xB9770E),
    "limpeza_jogo": ("🧹 Limpeza de inventário (jogo)", 0xB9770E),
    "prisao": ("⛓️ Prisão (Minecraft)", 0x7B241C),
    "restricao": ("🚧 Restrição de função", 0xD68910),
    "restauracao": ("🛠️ Restauração de danos", config.COR_INFO),
}
AVISOS_EXILIO_PERMANENTE = 3  # 3 avisos VÁLIDOS (ativos) = reincidência: a regra manda exílio permanente (quem decide e aplica é a staff)
MAX_TIMEOUT_S = 28 * 86400
MIN_TIMEOUT_S = 10


def duracao_de_timeout(texto: str) -> Optional[int]:
    """Segundos de um timeout dentro dos limites (10 s a 28 dias, o máximo do Discord); None se o texto for inválido ou estiver fora."""
    segundos = parse_duracao(texto)
    return segundos if segundos is not None and MIN_TIMEOUT_S <= segundos <= MAX_TIMEOUT_S else None


async def registrar_caso(
    bot: "Kiza",
    guild: discord.Guild,
    tipo: str,
    alvo_id: int,
    mod_id: int,
    motivo: str,
    duracao_s: Optional[int] = None,
    prova: Optional[str] = None,
    kitsune_perdido: bool = False,
) -> int:
    """Grava o caso no banco e o publica no canal de logs de moderação. Retorna o número do caso."""
    numero = await bot.banco.criar_caso(guild.id, tipo, alvo_id, mod_id, motivo, duracao_s, prova)
    titulo, cor = TIPOS_CASO[tipo]
    e = embed(f"{titulo} • Caso #{numero}", None, cor)
    e.add_field(name="Alvo", value=f"<@{alvo_id}> (`{alvo_id}`)" if alvo_id else "—")
    e.add_field(name="Moderador", value=f"<@{mod_id}>")
    if duracao_s:
        e.add_field(name="Duração", value=formatar_duracao(duracao_s))
    e.add_field(name="Motivo", value=truncar(motivo, 1000), inline=False)
    if prova:
        e.add_field(name="Prova", value=truncar(prova, 1000), inline=False)
    if kitsune_perdido:
        e.add_field(name=textos.KITSUNE_PERDA_LOG_CAMPO, value=textos.KITSUNE_PERDA_LOG_VALOR, inline=False)
    e.timestamp = discord.utils.utcnow()
    await enviar_log(bot, guild, "logs_mod", embed=e)
    return numero


def texto_da_prova(anexo: Optional[discord.Attachment], texto: Optional[str]) -> str:
    """Junta o anexo e/ou o texto de prova do /ban numa linha só ('' = ban sem prova)."""
    partes = []
    if anexo is not None:
        partes.append(textos.KITSUNE_PERDA_PROVA_ANEXO.format(url=anexo.url))
    if texto and texto.strip():
        partes.append(textos.KITSUNE_PERDA_PROVA_TEXTO.format(texto=texto.strip()))
    return " | ".join(partes)


async def perder_kitsune(bot: "Kiza", guild: discord.Guild, user_id: int, caso: int, mod_id: int, motivo: str, prova: str) -> None:
    """Banimento COM PROVAS: marca a perda (permanente), zera o selo guardado e tira o cargo. Nunca devolve dinheiro.

    O bloqueio de compra, de prêmios e de sincronização do jogo lê a marca (database/kitsune_perdido.py); aqui só se aplica o estado."""
    banco = bot.banco
    await banco.kitsune_perdido_marcar(guild.id, user_id, caso, mod_id, motivo, prova)
    await banco.mc_kitsune_registrar(guild.id, user_id, False, 0)  # a trava do próprio registro já força inativo
    ponte = bot.get_cog("Ponte")
    membro = guild.get_member(user_id)
    if ponte is not None and membro is not None:
        try:
            await ponte._cargo_kitsune(guild, membro, False, "Kitsune perdido: banimento com provas")  # type: ignore[attr-defined]
        except Exception:
            pass
    elif membro is not None:
        cargo_id = await banco.get_config_int(guild.id, "cargo_kitsune") or config.CARGO_KITSUNE_PADRAO
        cargo = guild.get_role(cargo_id)
        if cargo is not None and cargo in membro.roles:
            try:
                await membro.remove_roles(cargo, reason="Kitsune perdido: banimento com provas")
            except discord.HTTPException:
                pass


async def resolver_identidade(bot: "Kiza", guild_id: int, *, user_id: int = 0, nick: str = "", mc_id: str = "") -> tuple[int, str, str]:
    """(user_id do Discord, id da conta do jogo, nick) de quem será banido. Usa o vínculo quando existe; sem vínculo devolve o que foi dado
    (dá para banir só pelo nick ou só pelo Discord)."""
    banco = bot.banco
    nick = (nick or "").strip()
    vinculo = None
    if user_id:
        vinculo = await banco.mc_vinculo_de_usuario(guild_id, user_id)
    elif nick:
        vinculo = await banco.mc_vinculo_por_nome(guild_id, nick)
    elif mc_id:
        vinculo = None
    if vinculo is not None:
        return int(vinculo["user_id"]), str(vinculo["mc_id"]), nick or str(vinculo["mc_nome"])
    return user_id, mc_id, nick


async def _mod_id_do_jogo(bot: "Kiza", guild_id: int, por_nome: str) -> int:
    """Quem assina o caso quando o ban nasce no jogo: o Discord ligado ao nick da staff, ou o próprio bot."""
    vinculo = await bot.banco.mc_vinculo_por_nome(guild_id, por_nome) if por_nome else None
    if vinculo is not None:
        return int(vinculo["user_id"])
    return bot.user.id if bot.user else 0


async def cargo_exilado(bot: "Kiza", guild: discord.Guild, criar: bool = True) -> Optional[discord.Role]:
    """O cargo-tag "Exilado" (só marca: não tira acesso a nada). Criado na primeira vez e guardado em `cargo_exilado` da configuração."""
    rid = await bot.banco.get_config_int(guild.id, "cargo_exilado")
    cargo = guild.get_role(rid) if rid else None
    if cargo is None and criar:
        cargo = await guild.create_role(name="🚫 Exilado", colour=discord.Colour(0x7F8C8D), hoist=False, mentionable=False, reason="Cargo-tag de exílio do Minecraft")
        await bot.banco.set_config(guild.id, "cargo_exilado", str(cargo.id))
    return cargo


async def _marcar_exilado(bot: "Kiza", guild: discord.Guild, user_id: int, pôr: bool) -> str:
    """Põe ou tira a tag. Devolve 'ok', 'sem_discord' (não está no servidor / sem conta) ou 'falhou'."""
    membro = guild.get_member(user_id) if user_id else None
    if membro is None:
        return "sem_discord"
    try:
        cargo = await cargo_exilado(bot, guild, criar=pôr)
        if cargo is None:
            return "ok"
        if pôr and cargo not in membro.roles:
            await membro.add_roles(cargo, reason="Exílio do Minecraft")
        elif not pôr and cargo in membro.roles:
            await membro.remove_roles(cargo, reason="Exílio encerrado")
        return "ok"
    except discord.HTTPException:
        log.warning("Não consegui mexer no cargo Exilado de %s", user_id, exc_info=True)
        return "falhou"


async def ban_pelo_jogo(
    bot: "Kiza", guild: discord.Guild, *, nick: str, mc_id: str = "", motivo: str, prova: str = "", por_nome: str = "", origem: str = "jogo",
    tipo: str = "ban", duracao_s: int = 0, preventiva: bool = False,
) -> dict:
    """Bane um nick do Minecraft (staff do jogo ou /ban-minecraft). Entra na lista única (o addon expulsa toda vez que a pessoa entrar) e,
    se a conta estiver ligada a um Discord, bane lá também. Funciona SEM vínculo. `origem` marca de onde veio (nunca reenvia para lá)."""
    banco = bot.banco
    user_id, mc_id_res, mc_nome = await resolver_identidade(bot, guild.id, nick=nick, mc_id=mc_id)
    mc_nome = mc_nome or nick
    mc_id_res = mc_id_res or mc_id
    prova = (prova or "").strip()
    ja = await banco.ban_ativo_de(guild.id, user_id=user_id, mc_id=mc_id_res, nome=mc_nome)
    if ja is not None:
        await banco.ban_registrar(guild.id, user_id=user_id, mc_id=mc_id_res, mc_nome=mc_nome, motivo=motivo, origem=origem)  # só completa o que faltava
        return {"estado": "ja_banido", "ban_id": int(ja["id"]), "nick": mc_nome, "user_id": user_id, "numero": int(ja["caso_numero"])}
    mod_id = await _mod_id_do_jogo(bot, guild.id, por_nome) if origem == "jogo" else (bot.user.id if bot.user else 0)
    expira = int(agora_ts() + duracao_s) if tipo == "exilio" and duracao_s > 0 else 0
    ban_id, _ = await banco.ban_registrar(
        guild.id, user_id=user_id, mc_id=mc_id_res, mc_nome=mc_nome, motivo=motivo, prova=prova, origem=origem, aplicado_por=por_nome, tipo=tipo, expira_em=expira, preventiva=preventiva
    )
    discord_estado = "sem_vinculo"
    if tipo == "exilio":  # SÓ o Minecraft: no Discord a pessoa fica com a tag, sem ban, sem perder o Kitsune
        if user_id:
            discord_estado = "tag" if await _marcar_exilado(bot, guild, user_id, True) == "ok" else "falhou"
        rotulo = "Suspensão preventiva" if preventiva else "Exílio"
        quem = f"[{rotulo}{' pelo jogo' if origem == 'jogo' else ''}, {por_nome or 'staff'}] {motivo} (nick: {mc_nome})"
        numero = await registrar_caso(bot, guild, "suspensao" if preventiva else "exilio", user_id, mod_id, quem, duracao_s=duracao_s or None)
        await banco.ban_atualizar(ban_id, caso_numero=numero)
        await banco.auditar(
            guild.id, ator_tipo="jogo" if origem == "jogo" else "discord", ator_nome=por_nome, acao="suspensao_preventiva" if preventiva else "exilio", alvo_tipo="jogador", alvo_id=user_id or mc_id_res,
            alvo_nome=mc_nome, antes="sem exílio", depois=f"exilado {formatar_duracao(duracao_s) if duracao_s else 'sem prazo'} (caso #{numero}; discord: {discord_estado})", motivo=motivo,
            resultado="falha" if discord_estado == "falhou" else "ok",
        )
        return {"estado": "banido", "tipo": "exilio", "ban_id": ban_id, "nick": mc_nome, "user_id": user_id, "discord": discord_estado, "numero": numero, "duracao_s": duracao_s, "preventiva": preventiva}
    if user_id:
        membro = guild.get_member(user_id)
        if membro is not None:
            await enviar_dm(membro, guild, "ban", motivo, extra=(textos.KITSUNE_PERDA_DM_BAN if prova else "") + ("\n\n" if prova else "") + textos.MOD_BAN_DM_JOGO_EXTRA)
        try:
            await guild.ban(discord.Object(id=user_id), reason=f"[{por_nome or 'staff'} / jogo] {motivo}"[:500], delete_message_seconds=0)
            discord_estado = "banido"
        except discord.HTTPException:
            log.warning("Ban pelo jogo: não consegui banir %s no Discord", user_id, exc_info=True)
            discord_estado = "falhou"
    quem = f"[{'Pelo jogo' if origem == 'jogo' else 'Minecraft'}, {por_nome or 'staff'}] {motivo} (nick: {mc_nome})"
    if prova and user_id:
        numero = await registrar_caso(bot, guild, "ban", user_id, mod_id, textos.KITSUNE_PERDA_MOTIVO_CASO.format(motivo=quem), prova=prova, kitsune_perdido=True)
        await perder_kitsune(bot, guild, user_id, numero, mod_id, motivo, prova)
    else:
        numero = await registrar_caso(bot, guild, "ban", user_id, mod_id, quem, prova=prova or None)
    await banco.ban_atualizar(ban_id, caso_numero=numero)
    await banco.auditar(
        guild.id, ator_tipo="jogo" if origem == "jogo" else "discord", ator_nome=por_nome, acao="ban", alvo_tipo="jogador", alvo_id=user_id or mc_id_res,
        alvo_nome=mc_nome, antes="sem banimento", depois=f"banido (caso #{numero}; discord: {discord_estado})", motivo=motivo, resultado="falha" if discord_estado == "falhou" else "ok",
    )
    return {"estado": "banido", "ban_id": ban_id, "nick": mc_nome, "user_id": user_id, "discord": discord_estado, "numero": numero, "prova_sem_discord": bool(prova and not user_id)}


async def desbanir_unificado(
    bot: "Kiza", guild: discord.Guild, *, user_id: int = 0, nick: str = "", mc_id: str = "", por: str, por_id: int, motivo: str, origem: str
) -> dict:
    """Desbane nos DOIS lados: tira da lista do jogo e do Discord. Mensagem clara quando não acha ninguém ("nada")."""
    banco = bot.banco
    uid, mc_id_res, nome = await resolver_identidade(bot, guild.id, user_id=user_id, nick=nick, mc_id=mc_id)
    ban = await banco.ban_ativo_de(guild.id, user_id=uid, mc_id=mc_id_res or mc_id, nome=nome)
    alvo_discord = uid or (int(ban["user_id"]) if ban is not None else 0)
    nome = nome or (str(ban["mc_nome"]) if ban is not None else "")
    if ban is not None:
        await banco.ban_desbanir(int(ban["id"]), por, motivo, origem)  # antes do Discord: o aviso on_member_unban já encontra tudo feito
    discord_desbanido, discord_falhou = False, False
    if ban is not None and ban["tipo"] == "exilio":
        if alvo_discord:
            discord_falhou = await _marcar_exilado(bot, guild, alvo_discord, False) == "falhou"
        numero = await registrar_caso(bot, guild, "fim_exilio", alvo_discord, por_id, motivo if not nome else f"{motivo} (nick: {nome})")
        await banco.auditar(
            guild.id, ator_tipo="jogo" if origem == "jogo" else ("sistema" if origem == "sistema" else "discord"), ator_id=por_id, ator_nome=por, acao="fim_exilio",
            alvo_tipo="jogador", alvo_id=alvo_discord or (ban["mc_id"] or ""), alvo_nome=nome, antes="exilado", depois=f"liberado (caso #{numero})", motivo=motivo,
            resultado="falha" if discord_falhou else "ok",
        )
        return {"estado": "desbanido", "nick": nome, "user_id": alvo_discord, "numero": numero, "discord": False, "discord_falhou": discord_falhou, "jogo": True, "exilio": True}
    if alvo_discord:
        try:
            await guild.unban(discord.Object(id=alvo_discord), reason=f"{por}: {motivo}"[:500])
            discord_desbanido = True
        except discord.NotFound:
            pass
        except discord.HTTPException:
            log.warning("Desban: não consegui desbanir %s no Discord", alvo_discord, exc_info=True)
            discord_falhou = True
    if ban is None and not discord_desbanido and not discord_falhou:
        return {"estado": "nada", "nick": nome, "user_id": alvo_discord}
    numero = await registrar_caso(bot, guild, "unban", alvo_discord, por_id, motivo if not nome else f"{motivo} (nick: {nome})")
    await banco.auditar(
        guild.id, ator_tipo="jogo" if origem == "jogo" else "discord", ator_id=por_id, ator_nome=por, acao="desban", alvo_tipo="jogador",
        alvo_id=alvo_discord or mc_id_res, alvo_nome=nome, antes="banido", depois=f"desbanido (caso #{numero})", motivo=motivo,
        resultado="falha" if discord_falhou else "ok",
    )
    return {
        "estado": "desbanido", "nick": nome, "user_id": alvo_discord, "numero": numero, "discord": discord_desbanido,
        "discord_falhou": discord_falhou, "jogo": ban is not None and bool(ban["mc_id"] or ban["mc_nome_norm"]),
    }


def expira_do_mute(ate_ms: int, duracao_s: int, agora: int) -> int:
    """Quando o silêncio acaba (segundos). Usa o fim que o jogo mandou se for coerente (nem no passado distante, nem além de 30 dias); senão `agora + duração`."""
    maximo = agora + 30 * 86400
    ate = int(ate_ms) // 1000 if ate_ms else 0
    if agora - 7 * 86400 <= ate <= maximo:
        return ate
    return min(maximo, agora + max(0, int(duracao_s)))


async def mute_pelo_jogo(
    bot: "Kiza", guild: discord.Guild, *, chave: str, nick: str, mc_id: str = "", motivo: str, por_nome: str = "", duracao_s: int = 0, ate_ms: int = 0
) -> dict:
    """REGISTRA um silêncio que a staff JÁ aplicou no jogo: lista (barra o chat do Discord), caso e auditoria. NUNCA muta ninguém no Discord
    (sincronizar punições entre os dois lados depende de política aprovada). Idempotente pela `chave`: o jogo repete o pedido até o aceite.

    Devolve `{"estado": ...}`: 'mutado' (registrou), 'repetido' (esta chave já tinha sido concluída) ou 'em_curso' (outro processamento roda: tente depois).
    Se o banco falhar ANTES de a lista gravar, levanta o erro e libera a chave (o jogo repete). Depois disso, falha de caso, auditoria ou log não derrubam:
    o silêncio já vale e fica o aviso no log do bot."""
    banco = bot.banco
    reserva = await banco.mc_evento_reservar(guild.id, chave, "mute")
    if reserva == "feito":
        return {"estado": "repetido"}
    if reserva == "em_curso":
        return {"estado": "em_curso"}
    try:
        user_id, mc_id_res, mc_nome = await resolver_identidade(bot, guild.id, nick=nick, mc_id=mc_id)
        mc_nome, mc_id_res = mc_nome or nick, mc_id_res or mc_id
        agora = int(agora_ts())
        expira = expira_do_mute(ate_ms, duracao_s, agora)
        mute_id = await banco.mc_mute_registrar(guild.id, user_id=user_id, mc_id=mc_id_res, mc_nome=mc_nome, motivo=motivo, aplicado_por=por_nome, expira_em=expira)
    except Exception:
        await banco.mc_evento_liberar(guild.id, chave)
        raise
    numero, aviso = 0, ""
    try:
        mod_id = await _mod_id_do_jogo(bot, guild.id, por_nome)
        restante = max(0, expira - agora)
        numero = await registrar_caso(bot, guild, "mute", user_id, mod_id, f"[Pelo jogo, {por_nome or 'staff'}] {motivo or 'sem motivo informado'} (nick: {mc_nome})", duracao_s=restante or None)
        await banco.mc_mute_atualizar_caso(mute_id, numero)
    except Exception:
        log.exception("Silêncio de %s registrado, mas não consegui gravar o caso", mc_nome)
        aviso = " (caso não gravado)"
    await banco.auditar(
        guild.id, ator_tipo="jogo", ator_nome=por_nome, acao="mute", alvo_tipo="jogador", alvo_id=user_id or mc_id_res, alvo_nome=mc_nome, antes="sem silêncio",
        depois=f"silenciado até <t:{expira}> (caso #{numero}){aviso}", motivo=motivo, resultado="falha" if aviso else "ok",
    )
    await banco.mc_evento_concluir(guild.id, chave)
    return {"estado": "mutado", "numero": numero, "nick": mc_nome, "user_id": user_id, "expira": expira, "mute_id": mute_id}


async def desmute_pelo_jogo(bot: "Kiza", guild: discord.Guild, *, chave: str, nick: str, mc_id: str = "", motivo: str = "", por_nome: str = "") -> dict:
    """Registra o fim de um silêncio que a staff tirou no jogo. Mesmas garantias de `mute_pelo_jogo` (idempotente; só registra). Se o bot não tinha o
    silêncio (aplicado antes desta função existir, ou já vencido), só a auditoria registra e o estado é 'sem_registro'."""
    banco = bot.banco
    reserva = await banco.mc_evento_reservar(guild.id, chave, "desmute")
    if reserva == "feito":
        return {"estado": "repetido"}
    if reserva == "em_curso":
        return {"estado": "em_curso"}
    motivo = motivo or "Silêncio retirado pela equipe"
    try:
        user_id, mc_id_res, mc_nome = await resolver_identidade(bot, guild.id, nick=nick, mc_id=mc_id)
        mc_nome, mc_id_res = mc_nome or nick, mc_id_res or mc_id
        encerrado = await banco.mc_mute_encerrar(guild.id, user_id=user_id, mc_id=mc_id_res, nome=mc_nome, por=por_nome, motivo=motivo)
    except Exception:
        await banco.mc_evento_liberar(guild.id, chave)
        raise
    numero, aviso = 0, ""
    if encerrado is not None:
        try:
            mod_id = await _mod_id_do_jogo(bot, guild.id, por_nome)
            numero = await registrar_caso(bot, guild, "desmute", user_id or int(encerrado["user_id"] or 0), mod_id, f"{motivo} (nick: {mc_nome})")
        except Exception:
            log.exception("Silêncio de %s encerrado, mas não consegui gravar o caso", mc_nome)
            aviso = " (caso não gravado)"
    await banco.auditar(
        guild.id, ator_tipo="jogo", ator_nome=por_nome, acao="desmute", alvo_tipo="jogador", alvo_id=user_id or mc_id_res, alvo_nome=mc_nome,
        antes="silenciado" if encerrado is not None else "sem silêncio registrado no bot", depois=(f"liberado (caso #{numero}){aviso}" if encerrado is not None else "nada a encerrar"),
        motivo=motivo, resultado="falha" if aviso else "ok",
    )
    await banco.mc_evento_concluir(guild.id, chave)
    return {"estado": "desmutado" if encerrado is not None else "sem_registro", "numero": numero, "nick": mc_nome, "user_id": user_id}


def texto_do_ban_do_jogo(r: dict, mencao_staff: str = "") -> str:
    """Resposta ao staff para um ban de nick (do /ban-minecraft ou do jogo): o que foi feito no Minecraft e no Discord."""
    nick = r["nick"]
    if r["estado"] == "ja_banido":
        return textos.MOD_BAN_MC_JA.format(nick=nick)
    if r.get("preventiva"):
        return (
            f"⏸️ **{nick}** está em **suspensão preventiva** por **{formatar_duracao(r['duracao_s'])}** (caso **#{r['numero']}**). "
            "Isto **não é declaração de culpa**: o acesso foi restringido enquanto o caso é analisado. Reavalie antes do fim do prazo com `/reavaliar`; "
            "sem prova suficiente, não há punição definitiva."
        )
    if r.get("tipo") == "exilio":
        prazo = formatar_duracao(r["duracao_s"]) if r.get("duracao_s") else "sem prazo (até a staff liberar)"
        tag = {"tag": " O Discord continua livre: ficou só com o cargo **Exilado**.", "falhou": " ⚠️ Não consegui pôr o cargo **Exilado** no Discord.", "sem_vinculo": " Sem conta ligada ao Discord: vale só no jogo."}.get(r["discord"], "")
        return f"🚫 **{nick}** foi exilado(a) do Minecraft por **{prazo}** (caso **#{r['numero']}**).{tag} Libere com `/unban`."
    texto = textos.MOD_BAN_MC_OK.format(nick=nick, numero=r["numero"])
    if r["discord"] == "banido":
        texto += textos.MOD_BAN_MC_DISCORD_OK.format(usuario=f"<@{r['user_id']}>")
    elif r["discord"] == "falhou":
        texto += textos.MOD_BAN_MC_DISCORD_FALHOU.format(usuario=f"<@{r['user_id']}>")
    else:
        texto += textos.MOD_BAN_MC_SEM_DISCORD
    if r.get("prova_sem_discord"):
        texto += textos.MOD_BAN_MC_SEM_KITSUNE
    return texto


async def enviar_dm(
    usuario: discord.abc.User, guild: discord.Guild, tipo: str, motivo: str, duracao_s: Optional[int] = None, extra: str = ""
) -> bool:
    """DM para a pessoa punida. Retorna False se as DMs estiverem fechadas (nunca levanta erro)."""
    acao = textos.MOD_DM_ACAO.get(tipo)
    if acao is None:
        return False
    acao = acao.format(duracao=formatar_duracao(duracao_s) if duracao_s else "")
    e = embed(
        textos.MOD_DM_TITULO.format(servidor=guild.name),
        textos.MOD_DM_CORPO.format(acao=acao, motivo=truncar(motivo, 800)) + (("\n\n" + extra) if extra else ""),
        TIPOS_CASO[tipo][1],
    )
    try:
        await usuario.send(embed=e)
        return True
    except (discord.Forbidden, discord.HTTPException):
        return False


# ------------------------------------------------------------------ ações de moderação (UMA implementação: comandos e botões dos painéis chamam estas)
ERROS_DE_REDE = (discord.HTTPException, aiohttp.ClientError, asyncio.TimeoutError, OSError)


@dataclass
class Resultado:
    """O que voltou de uma ação: `ok` (o Discord aplicou), `texto` (mensagem pronta para a staff) e o número do caso (0 = sem caso)."""

    ok: bool
    texto: str
    caso: int = 0


async def auditar_recusa(bot: "Kiza", guild: discord.Guild, autor: discord.Member, acao: str, alvo: Any, motivo: str, *, resultado: str = "negado") -> None:
    """Tentativa barrada (`negado`) ou recusada pelo Discord (`falha`) também fica na auditoria: quem tentou, em quem e por quê. Nunca levanta erro."""
    try:
        await bot.banco.auditar(
            guild.id, ator_tipo="discord", ator_id=autor.id, ator_nome=str(autor), acao=acao, alvo_tipo="jogador",
            alvo_id=getattr(alvo, "id", ""), alvo_nome=str(alvo), resultado=resultado, motivo=motivo,
        )
    except Exception:
        log.exception("Não consegui auditar a tentativa %s (%s)", acao, resultado)


async def registrar_acao(
    bot: "Kiza", guild: discord.Guild, autor: discord.Member, *, tipo: str, acao: str, alvo_caso: int, alvo_tipo: str, alvo_id: Any, alvo_nome: str,
    motivo: str, duracao_s: Optional[int] = None, depois: str = "",
) -> tuple[int, str]:
    """Caso + auditoria de uma ação que JÁ foi aplicada no Discord. Se a gravação falhar, a ação continua valendo: o retorno traz o número do caso
    (0 se não gravou) e um AVISO para a staff; nunca se diz que a punição falhou quando ela foi aplicada."""
    aviso, numero = "", 0
    try:
        numero = await registrar_caso(bot, guild, tipo, alvo_caso, autor.id, motivo, duracao_s)
    except Exception:
        log.exception("%s aplicado, mas o caso não foi gravado (alvo=%s)", acao, alvo_id)
        aviso += textos.MOD_AVISO_CASO_NAO_GRAVADO
    try:
        registro = await bot.banco.auditar(
            guild.id, ator_tipo="discord", ator_id=autor.id, ator_nome=str(autor), acao=acao, alvo_tipo=alvo_tipo, alvo_id=alvo_id, alvo_nome=alvo_nome,
            depois=f"{depois} (caso #{numero})" if numero else depois, motivo=motivo,
        )
    except Exception:
        log.exception("%s aplicado, mas a auditoria não foi gravada (alvo=%s)", acao, alvo_id)
        registro = 0
    if not registro:
        aviso += textos.MOD_AVISO_AUDITORIA_NAO_GRAVADA
    return numero, aviso


def _sem_permissao_do_bot(guild: discord.Guild, permissao: str, nome: str) -> Optional[str]:
    return None if getattr(guild.me.guild_permissions, permissao) else textos.MOD_SEM_PERM_DISCORD.format(perm=nome)


async def executar_timeout(bot: "Kiza", guild: discord.Guild, autor: discord.Member, alvo: discord.Member, segundos: int, motivo: str) -> Resultado:
    """Timeout completo: permissão da Kiza, regras de quem pode agir sobre quem, alvo Administrador, aplicação com erro explicado, caso, auditoria e DM."""
    erro = _sem_permissao_do_bot(guild, "moderate_members", "Moderar Membros") or await verificar_alvo(bot, guild, autor, alvo, hierarquia_discord=True)
    if erro is None and alvo.guild_permissions.administrator:
        erro = textos.MOD_TIMEOUT_ADMIN
    if erro:
        await auditar_recusa(bot, guild, autor, "timeout", alvo, erro)
        return Resultado(False, erro)
    try:
        await alvo.timeout(timedelta(seconds=segundos), reason=motivo_do_discord(autor, motivo))
    except ERROS_DE_REDE as e:
        log.warning(
            "timeout recusado: alvo=%s autor=%s %s kiza_top=%s alvo_top=%s moderar=%s", alvo.id, autor.id, contexto_do_erro(e), guild.me.top_role.position,
            alvo.top_role.position, guild.me.guild_permissions.moderate_members, exc_info=True,
        )
        await auditar_recusa(bot, guild, autor, "timeout", alvo, contexto_do_erro(e), resultado="falha")
        return Resultado(False, explicar_erro(e))
    numero, aviso = await registrar_acao(
        bot, guild, autor, tipo="timeout", acao="timeout", alvo_caso=alvo.id, alvo_tipo="jogador", alvo_id=alvo.id, alvo_nome=str(alvo), motivo=motivo,
        duracao_s=segundos, depois=f"timeout {formatar_duracao(segundos)}",
    )
    dm_ok = await enviar_dm(alvo, guild, "timeout", motivo, segundos)
    texto = textos.MOD_TIMEOUT_OK.format(alvo=alvo.mention, duracao=formatar_duracao(segundos), numero=numero or "—") + aviso
    return Resultado(True, texto + ("" if dm_ok else textos.MOD_DM_FALHOU), numero)


async def executar_remover_timeout(bot: "Kiza", guild: discord.Guild, autor: discord.Member, alvo: discord.Member, motivo: str) -> Resultado:
    """Tira o timeout: mesmas regras do /timeout (quem tem nível igual ou maior fica protegido) e só vale se a pessoa está em timeout."""
    erro = _sem_permissao_do_bot(guild, "moderate_members", "Moderar Membros") or await verificar_alvo(bot, guild, autor, alvo, hierarquia_discord=True)
    if erro is None and not alvo.is_timed_out():
        erro = textos.MOD_TIMEOUT_NAO_ESTA
    if erro:
        await auditar_recusa(bot, guild, autor, "remover_timeout", alvo, erro)
        return Resultado(False, erro)
    try:
        await alvo.timeout(None, reason=motivo_do_discord(autor, motivo))
    except ERROS_DE_REDE as e:
        log.warning("remover timeout recusado: alvo=%s autor=%s %s", alvo.id, autor.id, contexto_do_erro(e), exc_info=True)
        await auditar_recusa(bot, guild, autor, "remover_timeout", alvo, contexto_do_erro(e), resultado="falha")
        return Resultado(False, explicar_erro(e))
    numero, aviso = await registrar_acao(
        bot, guild, autor, tipo="untimeout", acao="remover_timeout", alvo_caso=alvo.id, alvo_tipo="jogador", alvo_id=alvo.id, alvo_nome=str(alvo),
        motivo=motivo, depois="timeout removido",
    )
    return Resultado(True, textos.MOD_UNTIMEOUT_OK.format(alvo=alvo.mention, numero=numero or "—") + aviso, numero)


async def executar_kick(bot: "Kiza", guild: discord.Guild, autor: discord.Member, alvo: discord.Member, motivo: str) -> Resultado:
    """Expulsão completa (DM antes, porque depois de expulso não há DM em comum), com o mesmo tratamento de erro e auditoria do timeout."""
    erro = await verificar_alvo(bot, guild, autor, alvo, hierarquia_discord=True) or _sem_permissao_do_bot(guild, "kick_members", "Expulsar Membros")
    if erro:
        await auditar_recusa(bot, guild, autor, "kick", alvo, erro)
        return Resultado(False, erro)
    dm_ok = await enviar_dm(alvo, guild, "kick", motivo)
    try:
        await alvo.kick(reason=motivo_do_discord(autor, motivo))
    except ERROS_DE_REDE as e:
        log.warning("kick recusado: alvo=%s autor=%s %s", alvo.id, autor.id, contexto_do_erro(e), exc_info=True)
        await auditar_recusa(bot, guild, autor, "kick", alvo, contexto_do_erro(e), resultado="falha")
        return Resultado(False, explicar_erro(e))
    numero, aviso = await registrar_acao(
        bot, guild, autor, tipo="kick", acao="kick", alvo_caso=alvo.id, alvo_tipo="jogador", alvo_id=alvo.id, alvo_nome=str(alvo), motivo=motivo, depois="expulso",
    )
    return Resultado(True, textos.MOD_KICK_OK.format(alvo=f"**{alvo}**", numero=numero or "—") + aviso + ("" if dm_ok else textos.MOD_DM_FALHOU), numero)


async def executar_limpar(
    bot: "Kiza", guild: discord.Guild, autor: discord.Member, canal: Any, quantidade: int, membro: Optional[discord.Member]
) -> Resultado:
    """Apaga mensagens recentes do canal (de uma pessoa ou de todas) e grava o caso e a auditoria com o canal, a quantidade e de quem."""
    if not canal.permissions_for(guild.me).manage_messages:
        erro = textos.MOD_SEM_PERM_DISCORD.format(perm="Gerenciar Mensagens")
        await auditar_recusa(bot, guild, autor, "limpar", membro or autor, erro)
        return Resultado(False, erro)
    try:
        opcoes: dict = {"limit": quantidade, "reason": motivo_do_discord(autor, "/limpar")}
        if membro is not None:
            opcoes["check"] = lambda m: m.author.id == membro.id  # sem `check=None`: o discord.py não aceita
        apagadas = await canal.purge(**opcoes)
    except ERROS_DE_REDE as e:
        log.warning("limpar recusado: canal=%s autor=%s %s", getattr(canal, "id", "?"), autor.id, contexto_do_erro(e), exc_info=True)
        await auditar_recusa(bot, guild, autor, "limpar", membro or autor, contexto_do_erro(e), resultado="falha")
        return Resultado(False, explicar_erro(e))
    resumo = f"{len(apagadas)} mensagem(ns) em #{canal.name}"
    numero, aviso = await registrar_acao(
        bot, guild, autor, tipo="limpar", acao="limpar", alvo_caso=membro.id if membro else 0, alvo_tipo="canal", alvo_id=getattr(canal, "id", ""),
        alvo_nome=f"#{canal.name}", motivo=resumo + (f" de {membro}" if membro else ""), depois=f"{len(apagadas)} apagada(s)",
    )
    return Resultado(True, textos.MOD_LIMPAR_OK.format(n=len(apagadas)) + aviso, numero)


async def montar_historico(banco: Any, guild_id: int, usuario: Any) -> Optional[discord.Embed]:
    """Histórico de casos e avisos ATIVOS de alguém (usado por /avisos e pelo botão Histórico dos painéis). None = sem nenhum registro."""
    casos = await banco.casos_do_alvo(guild_id, usuario.id)
    if not casos:
        return None
    linhas = []
    for c in casos:
        rotulo = TIPOS_CASO.get(c["tipo"], (c["tipo"], 0))[0]
        removido = " *(removido)*" if c["tipo"] == "warn" and not c["ativo"] else ""
        linhas.append(f"**#{c['numero']}** {rotulo}{removido} • <t:{c['criado_em']}:d> — {truncar(c['motivo'], 80)}")
    ativos = await banco.contar_avisos_ativos(guild_id, usuario.id)
    e = embed(f"📋 Histórico de {usuario.display_name}", "\n".join(linhas))
    e.set_footer(text=f"Avisos ativos: {ativos} • mostrando os {len(casos)} casos mais recentes")
    return e


class Moderacao(commands.Cog):
    def __init__(self, bot: "Kiza") -> None:
        self.bot = bot

    async def cog_load(self) -> None:
        self.encerrar_exilios.start()

    async def cog_unload(self) -> None:
        self.encerrar_exilios.cancel()

    @tasks.loop(minutes=1)
    async def encerrar_exilios(self) -> None:
        """Exílio com prazo vencido: encerra sozinho (tira da lista do jogo e a tag do Discord) e deixa o caso e a auditoria."""
        try:
            for ban in await self.bot.banco.ban_vencidos(20):
                guild = self.bot.get_guild(int(ban["guild_id"]))
                if guild is None:
                    continue
                bot_id = self.bot.user.id if self.bot.user else 0
                await desbanir_unificado(self.bot, guild, user_id=int(ban["user_id"]), nick=str(ban["mc_nome"]), mc_id=str(ban["mc_id"]), por="Kiza", por_id=bot_id, motivo="Prazo do exílio terminou", origem="sistema")
        except Exception:
            log.exception("Erro ao encerrar exílios vencidos")

    @encerrar_exilios.before_loop
    async def _antes_exilios(self) -> None:
        await self.bot.wait_until_ready()

    # ------------------------------------------------------------------ validações
    async def _checar_alvo(
        self, interaction: discord.Interaction, alvo: discord.Member, *, hierarquia_discord: bool
    ) -> Optional[str]:
        guild = interaction.guild
        assert guild is not None and isinstance(interaction.user, discord.Member)
        return await verificar_alvo(self.bot, guild, interaction.user, alvo, hierarquia_discord=hierarquia_discord)  # a regra mora em utils/moderacao_regras.py

    # ------------------------------------------------------------------ avisos
    @app_commands.command(name="warn", description="Dá um aviso a um membro.")
    @app_commands.guild_only()
    @app_commands.describe(membro="Quem recebe o aviso", motivo="O que aconteceu")
    @exigir_permissao("punishment.warn")
    async def warn(
        self, interaction: discord.Interaction, membro: discord.Member, motivo: app_commands.Range[str, 3, 500]
    ) -> None:
        guild = interaction.guild
        assert guild is not None
        erro = await self._checar_alvo(interaction, membro, hierarquia_discord=False)
        if erro:
            await responder(interaction, erro)
            return
        await interaction.response.defer(ephemeral=True)
        banco = self.bot.banco
        numero = await registrar_caso(self.bot, guild, "warn", membro.id, interaction.user.id, motivo)
        dm_ok = await enviar_dm(membro, guild, "warn", motivo)
        ativos = await banco.contar_avisos_ativos(guild.id, membro.id)

        extra = ""
        limite = await banco.ajuste(guild.id, "aviso_limite")
        if ativos % limite == 0:  # 3, 6, 9... com o padrão
            duracao = await banco.ajuste(guild.id, "aviso_timeout_min") * 60
            try:
                await membro.timeout(timedelta(seconds=duracao), reason=f"Kiza: {limite} avisos (caso #{numero})")
                await registrar_caso(
                    self.bot, guild, "timeout", membro.id, self.bot.user.id, f"Automático: {limite} avisos ativos", duracao  # type: ignore[union-attr]
                )
                await enviar_dm(membro, guild, "timeout", f"{limite} avisos ativos", duracao)
                extra = textos.MOD_AUTO_TIMEOUT.format(limite=limite, duracao=formatar_duracao(duracao))
            except discord.HTTPException as e:
                log.warning("timeout automático dos avisos falhou: alvo=%s caso=%s %s", membro.id, numero, contexto_do_erro(e), exc_info=True)
                extra = textos.MOD_AUTO_TIMEOUT_FALHOU

        await banco.auditar(
            guild.id, ator_tipo="discord", ator_id=interaction.user.id, ator_nome=str(interaction.user), acao="aviso", alvo_tipo="jogador", alvo_id=membro.id,
            alvo_nome=str(membro), antes=f"{ativos - 1} aviso(s) válido(s)", depois=f"{ativos} aviso(s) válido(s) (caso #{numero})", motivo=motivo,
        )
        texto = textos.MOD_WARN_OK.format(numero=numero, alvo=membro.mention, ativos=ativos, extra=extra)
        if ativos >= AVISOS_EXILIO_PERMANENTE:
            texto += textos.reincidencia_aviso(ativos, AVISOS_EXILIO_PERMANENTE)
            await enviar_log(self.bot, guild, "logs_mod", embed=embed("🚨 Reincidência", textos.reincidencia_aviso(ativos, AVISOS_EXILIO_PERMANENTE).strip() + f"{chr(10)}Jogador: {membro.mention}", config.COR_ERRO))
        if not dm_ok:
            texto += textos.MOD_DM_FALHOU
        await interaction.followup.send(texto, ephemeral=True)

    @app_commands.command(name="avisos", description="Mostra o histórico de casos de alguém.")
    @app_commands.guild_only()
    @app_commands.describe(usuario="De quem")
    @exigir_permissao("player.view")
    async def avisos(self, interaction: discord.Interaction, usuario: discord.User) -> None:
        e = await montar_historico(self.bot.banco, interaction.guild_id, usuario)  # type: ignore[arg-type]
        if e is None:
            await responder(interaction, textos.MOD_AVISOS_VAZIO.format(alvo=usuario.mention))
            return
        await interaction.response.send_message(embed=e, ephemeral=True)

    @app_commands.command(name="remover-aviso", description="Remove um aviso (ele deixa de contar para o timeout automático).")
    @app_commands.guild_only()
    @app_commands.describe(numero="Número do caso do aviso")
    @exigir_nivel(config.NIVEL_STAFF)
    async def remover_aviso(self, interaction: discord.Interaction, numero: app_commands.Range[int, 1, 1000000]) -> None:
        caso = await self.bot.banco.obter_caso(interaction.guild_id, numero)  # type: ignore[arg-type]
        if await self.bot.banco.desativar_aviso(interaction.guild_id, numero):  # type: ignore[arg-type]
            alvo = int(caso["alvo_id"]) if caso is not None else 0
            await self.bot.banco.auditar(
                interaction.guild_id, ator_tipo="discord", ator_id=interaction.user.id, ator_nome=str(interaction.user), acao="aviso_anulado",  # type: ignore[arg-type]
                alvo_tipo="jogador", alvo_id=alvo, antes=f"caso #{numero} válido", depois=f"caso #{numero} anulado (deixa de contar)",
            )
            await responder(interaction, textos.MOD_AVISO_REMOVIDO.format(numero=numero))
        else:
            await responder(interaction, textos.MOD_AVISO_NAO_REMOVIVEL.format(numero=numero))

    @app_commands.command(name="caso", description="Mostra os detalhes de um caso.")
    @app_commands.guild_only()
    @app_commands.describe(numero="Número do caso")
    @exigir_permissao("player.view")
    async def caso(self, interaction: discord.Interaction, numero: app_commands.Range[int, 1, 1000000]) -> None:
        c = await self.bot.banco.obter_caso(interaction.guild_id, numero)  # type: ignore[arg-type]
        if c is None:
            await responder(interaction, textos.MOD_CASO_NAO_ENCONTRADO.format(numero=numero))
            return
        titulo, cor = TIPOS_CASO.get(c["tipo"], (c["tipo"], config.COR_INFO))
        e = embed(f"{titulo} • Caso #{c['numero']}", None, cor)
        e.add_field(name="Alvo", value=f"<@{c['alvo_id']}> (`{c['alvo_id']}`)" if c["alvo_id"] else "—")
        e.add_field(name="Moderador", value=f"<@{c['mod_id']}>")
        e.add_field(name="Quando", value=f"<t:{c['criado_em']}:f>")
        if c["duracao_s"]:
            e.add_field(name="Duração", value=formatar_duracao(c["duracao_s"]))
        e.add_field(name="Motivo", value=truncar(c["motivo"], 1000), inline=False)
        await interaction.response.send_message(embed=e, ephemeral=True)

    # ------------------------------------------------------------------ timeout (/timeout, /mutar e /silenciar são o MESMO fluxo)
    async def _fluxo_timeout(self, interaction: discord.Interaction, membro: discord.Member, duracao: str, motivo: str) -> None:
        guild = interaction.guild
        assert guild is not None and isinstance(interaction.user, discord.Member)
        segundos = duracao_de_timeout(duracao)
        if segundos is None:
            await responder(interaction, textos.MOD_TIMEOUT_INVALIDO)
            return
        await interaction.response.defer(ephemeral=True)
        r = await executar_timeout(self.bot, guild, interaction.user, membro, segundos, motivo)
        await interaction.followup.send(r.texto, ephemeral=True)

    @app_commands.command(name="timeout", description="Coloca alguém em timeout (silencia no Discord por um tempo).")
    @app_commands.guild_only()
    @app_commands.describe(membro="Quem", duracao="Ex.: 30s, 10m, 30min, 2h, 1d, 1h30m", motivo="Por quê")
    @exigir_permissao("moderation.timeout")
    async def timeout(self, interaction: discord.Interaction, membro: discord.Member, duracao: str, motivo: app_commands.Range[str, 3, 500]) -> None:
        await self._fluxo_timeout(interaction, membro, duracao, motivo)

    @app_commands.command(name="mutar", description="Atalho do /timeout: silencia alguém no Discord por um tempo.")
    @app_commands.guild_only()
    @app_commands.describe(membro="Quem", duracao="Ex.: 30s, 10m, 30min, 2h, 1d, 1h30m", motivo="Por quê")
    @exigir_permissao("moderation.timeout")
    async def mutar(self, interaction: discord.Interaction, membro: discord.Member, duracao: str, motivo: app_commands.Range[str, 3, 500]) -> None:
        await self._fluxo_timeout(interaction, membro, duracao, motivo)

    @app_commands.command(name="silenciar", description="Atalho do /timeout: silencia alguém no Discord por um tempo.")
    @app_commands.guild_only()
    @app_commands.describe(membro="Quem", duracao="Ex.: 30s, 10m, 30min, 2h, 1d, 1h30m", motivo="Por quê")
    @exigir_permissao("moderation.timeout")
    async def silenciar(self, interaction: discord.Interaction, membro: discord.Member, duracao: str, motivo: app_commands.Range[str, 3, 500]) -> None:
        await self._fluxo_timeout(interaction, membro, duracao, motivo)

    @app_commands.command(name="remover-timeout", description="Tira alguém do timeout.")
    @app_commands.guild_only()
    @app_commands.describe(membro="Quem", motivo="Por quê")
    @exigir_permissao("moderation.untimeout")
    async def remover_timeout(
        self, interaction: discord.Interaction, membro: discord.Member, motivo: app_commands.Range[str, 3, 500] = "Timeout removido pela staff"
    ) -> None:
        guild = interaction.guild
        assert guild is not None and isinstance(interaction.user, discord.Member)
        await interaction.response.defer(ephemeral=True)
        r = await executar_remover_timeout(self.bot, guild, interaction.user, membro, motivo)
        await interaction.followup.send(r.texto, ephemeral=True)

    # ------------------------------------------------------------------ kick / ban / unban
    @app_commands.command(name="kick", description="Expulsa alguém do servidor.")
    @app_commands.guild_only()
    @app_commands.describe(membro="Quem", motivo="Por quê")
    @exigir_permissao("moderation.kick")
    async def kick(
        self, interaction: discord.Interaction, membro: discord.Member, motivo: app_commands.Range[str, 3, 500]
    ) -> None:
        guild = interaction.guild
        assert guild is not None and isinstance(interaction.user, discord.Member)
        await interaction.response.defer(ephemeral=True)
        r = await executar_kick(self.bot, guild, interaction.user, membro, motivo)
        await interaction.followup.send(r.texto, ephemeral=True)

    @app_commands.command(name="ban", description="Bane alguém do servidor.")
    @app_commands.guild_only()
    @app_commands.describe(
        usuario="Quem (pode estar fora do servidor)", motivo="Por quê", apagar_mensagens_dias="Dias de mensagens a apagar (0-7)",
        prova="Print/arquivo da prova. COM prova, a pessoa PERDE o Kitsune, sem reembolso",
        prova_texto="Link ou texto da prova (vale como prova, igual ao anexo)",
        nick_minecraft="Nick no Minecraft (opcional): também entra na lista de banidos do jogo, mesmo sem conta ligada",
    )
    @exigir_nivel(config.NIVEL_ADMIN)
    async def ban(
        self,
        interaction: discord.Interaction,
        usuario: discord.User,
        motivo: app_commands.Range[str, 3, 500],
        apagar_mensagens_dias: app_commands.Range[int, 0, 7] = 0,
        prova: Optional[discord.Attachment] = None,
        prova_texto: Optional[app_commands.Range[str, 3, 500]] = None,
        nick_minecraft: Optional[app_commands.Range[str, 2, 40]] = None,
    ) -> None:
        guild = interaction.guild
        assert guild is not None
        texto_prova = texto_da_prova(prova, prova_texto)
        membro = guild.get_member(usuario.id)
        if membro is not None:
            erro = await self._checar_alvo(interaction, membro, hierarquia_discord=True)
            if erro:
                await responder(interaction, erro)
                return
        elif usuario.id in (interaction.user.id, self.bot.user.id, guild.owner_id):  # type: ignore[union-attr]
            await responder(interaction, textos.MOD_SI_MESMO if usuario.id == interaction.user.id else textos.MOD_DONO)
            return
        if not guild.me.guild_permissions.ban_members:
            await responder(interaction, textos.MOD_SEM_PERM_DISCORD.format(perm="Banir Membros"))
            return
        await interaction.response.defer(ephemeral=True)
        # a lista única entra ANTES do ban do Discord (o aviso on_member_ban já a encontra); se o Discord falhar, a linha é desfeita
        _, mc_id, mc_nome = await resolver_identidade(self.bot, guild.id, user_id=usuario.id, nick=nick_minecraft or "")
        ban_id, novo = await self.bot.banco.ban_registrar(
            guild.id, user_id=usuario.id, mc_id=mc_id, mc_nome=mc_nome, motivo=motivo, prova=texto_prova, origem="discord", aplicado_por=str(interaction.user)
        )
        dm_ok = await enviar_dm(usuario, guild, "ban", motivo, extra=textos.KITSUNE_PERDA_DM_BAN if texto_prova else "") if membro is not None else False
        try:
            await guild.ban(
                usuario, reason=f"{interaction.user}: {motivo}", delete_message_seconds=apagar_mensagens_dias * 86400
            )
        except discord.HTTPException:
            if novo:
                await self.bot.banco.ban_remover(ban_id)
            await interaction.followup.send(textos.MOD_ACAO_FALHOU, ephemeral=True)
            return
        if texto_prova:  # ban COM prova: o caso já nasce dizendo que o Kitsune foi perdido, sem reembolso
            motivo_caso = textos.KITSUNE_PERDA_MOTIVO_CASO.format(motivo=motivo)
            numero = await registrar_caso(self.bot, guild, "ban", usuario.id, interaction.user.id, motivo_caso, prova=texto_prova, kitsune_perdido=True)
            await perder_kitsune(self.bot, guild, usuario.id, numero, interaction.user.id, motivo, texto_prova)
        else:
            numero = await registrar_caso(self.bot, guild, "ban", usuario.id, interaction.user.id, motivo)
        await self.bot.banco.ban_atualizar(ban_id, caso_numero=numero)
        await self.bot.banco.auditar(
            guild.id, ator_tipo="discord", ator_id=interaction.user.id, ator_nome=str(interaction.user), acao="ban", alvo_tipo="jogador", alvo_id=usuario.id,
            alvo_nome=str(usuario), antes="sem banimento", depois=f"banido (caso #{numero}{', com prova' if texto_prova else ''})", motivo=motivo,
        )
        texto = textos.MOD_BAN_OK.format(alvo=str(usuario), numero=numero)
        texto += textos.KITSUNE_PERDA_BAN_OK.format(alvo=str(usuario)) if texto_prova else textos.KITSUNE_PERDA_SEM_PROVA_DICA
        if mc_id or mc_nome:  # entra na lista do jogo (kick repetido); sem nick nem conta ligada, só o Discord foi banido
            texto += textos.MOD_BAN_JOGO_NA_LISTA.format(nick=mc_nome or mc_id) if novo else textos.MOD_BAN_JOGO_JA.format(nick=mc_nome or mc_id)
        else:
            texto += textos.MOD_BAN_JOGO_SEM_NICK
        await interaction.followup.send(texto + ("" if dm_ok or membro is None else textos.MOD_DM_FALHOU), ephemeral=True)

    kitsune_banido = app_commands.Group(
        name="kitsune-banido", description="(Admin) Quem perdeu o Kitsune por banimento com provas.", guild_only=True
    )

    @kitsune_banido.command(name="ver", description="Mostra se a pessoa perdeu o Kitsune (e a prova do caso).")
    @app_commands.describe(usuario_id="ID do usuário")
    @exigir_nivel(config.NIVEL_ADMIN)
    async def kitsune_banido_ver(self, interaction: discord.Interaction, usuario_id: str) -> None:
        guild = interaction.guild
        assert guild is not None
        if not usuario_id.strip().isdigit():
            await responder(interaction, textos.MOD_ID_INVALIDO)
            return
        uid = int(usuario_id)
        linha = await self.bot.banco.kitsune_perdido_registro(guild.id, uid)
        alvo = f"<@{uid}>"
        if linha is None:
            await responder(interaction, textos.KITSUNE_PERDA_CMD_VER_NADA.format(alvo=alvo))
            return
        if linha["liberado_em"]:
            texto = textos.KITSUNE_PERDA_CMD_VER_LIBERADO.format(
                alvo=alvo, data=f"<t:{int(linha['liberado_em'])}:f>", mod=f"<@{linha['liberado_por']}>", motivo=linha["liberado_motivo"] or "—"
            )
        else:
            texto = textos.KITSUNE_PERDA_CMD_VER.format(
                alvo=alvo, data=f"<t:{int(linha['criado_em'])}:f>", caso=linha["caso_numero"], mod=f"<@{linha['aplicado_por']}>", prova=truncar(linha["prova"], 900)
            )
        await responder(interaction, texto)

    @kitsune_banido.command(name="lista", description="Quem está com o Kitsune perdido.")
    @exigir_nivel(config.NIVEL_ADMIN)
    async def kitsune_banido_lista(self, interaction: discord.Interaction) -> None:
        guild = interaction.guild
        assert guild is not None
        linhas = await self.bot.banco.kitsune_perdido_lista(guild.id)
        if not linhas:
            await responder(interaction, textos.KITSUNE_PERDA_CMD_LISTA_VAZIA)
            return
        await responder(interaction, "\n".join(
            textos.KITSUNE_PERDA_CMD_LISTA_LINHA.format(mencao=f"<@{r['user_id']}>", caso=r["caso_numero"], data=f"<t:{int(r['criado_em'])}:d>") for r in linhas
        ))

    @kitsune_banido.command(name="liberar", description="EXCEPCIONAL: libera a pessoa para voltar a ter Kitsune (fica no log).")
    @app_commands.describe(usuario_id="ID do usuário", motivo="Por que liberar (fica registrado)")
    @exigir_nivel(config.NIVEL_ADMIN)
    async def kitsune_banido_liberar(self, interaction: discord.Interaction, usuario_id: str, motivo: app_commands.Range[str, 5, 300]) -> None:
        guild = interaction.guild
        assert guild is not None
        if not usuario_id.strip().isdigit():
            await responder(interaction, textos.MOD_ID_INVALIDO)
            return
        uid = int(usuario_id)
        antes = await self.bot.banco.kitsune_perdido_de(guild.id, uid)
        if antes is None or not await self.bot.banco.kitsune_perdido_liberar(guild.id, uid, interaction.user.id, motivo):
            await responder(interaction, textos.KITSUNE_PERDA_CMD_LIBERAR_NADA)
            return
        log_texto = textos.KITSUNE_PERDA_LOG_LIBERADO.format(mod=interaction.user.mention, alvo=f"<@{uid}>", caso=antes["caso_numero"], motivo=truncar(motivo, 300))
        await enviar_log(self.bot, guild, "logs_mod", embed=embed(textos.KITSUNE_PERDA_LOG_TITULO, log_texto, config.COR_AVISO))
        await responder(interaction, textos.KITSUNE_PERDA_CMD_LIBERAR_OK.format(alvo=f"<@{uid}>"))

    @app_commands.command(name="unban", description="Desbane alguém no Discord e no Minecraft (por ID ou nick).")
    @app_commands.guild_only()
    @app_commands.describe(
        usuario_id="ID do usuário banido (Discord)", motivo="Por quê", nick_minecraft="Nick no Minecraft (se não souber o ID do Discord)"
    )
    @exigir_nivel(config.NIVEL_ADMIN)
    async def unban(
        self, interaction: discord.Interaction, usuario_id: str = "", motivo: str = "Desbanimento pela staff", nick_minecraft: Optional[str] = None
    ) -> None:
        guild = interaction.guild
        assert guild is not None
        nick = (nick_minecraft or "").strip()
        uid = 0
        if usuario_id.strip():
            if not usuario_id.strip().isdigit():
                await responder(interaction, textos.MOD_ID_INVALIDO)
                return
            uid = int(usuario_id)
        if not uid and not nick:
            await responder(interaction, textos.MOD_UNBAN_PRECISA)
            return
        await interaction.response.defer(ephemeral=True)
        r = await desbanir_unificado(self.bot, guild, user_id=uid, nick=nick, por=str(interaction.user), por_id=interaction.user.id, motivo=motivo, origem="discord")
        if r["estado"] == "nada":
            await interaction.followup.send(textos.MOD_UNBAN_NAO_BANIDO if uid and not nick else textos.MOD_UNBAN_MC_NADA.format(nick=nick or uid), ephemeral=True)
            return
        if r["discord_falhou"] and not r["jogo"]:
            await interaction.followup.send(textos.MOD_ACAO_FALHOU, ephemeral=True)
            return
        try:
            nome = str(await self.bot.fetch_user(r["user_id"])) if r["user_id"] else (r["nick"] or str(uid))
        except discord.HTTPException:
            nome = r["nick"] or str(r["user_id"])
        texto = textos.MOD_UNBAN_OK.format(alvo=nome, numero=r["numero"])
        if r["jogo"]:
            texto += textos.MOD_UNBAN_JOGO_ANEXO
        if r["discord_falhou"]:
            texto += "\n" + textos.MOD_ACAO_FALHOU
        await interaction.followup.send(texto, ephemeral=True)

    @app_commands.command(name="ban-minecraft", description="Bane um nick do Minecraft (e o Discord ligado a ele, se houver).")
    @app_commands.guild_only()
    @app_commands.describe(
        nick="Nick do jogador no Minecraft", motivo="Por quê", prova="Print/arquivo da prova. COM prova, perde o Kitsune, sem reembolso",
        prova_texto="Link ou texto da prova (vale como prova, igual ao anexo)",
    )
    @exigir_nivel(config.NIVEL_ADMIN)
    async def ban_minecraft(
        self,
        interaction: discord.Interaction,
        nick: app_commands.Range[str, 2, 40],
        motivo: app_commands.Range[str, 3, 500],
        prova: Optional[discord.Attachment] = None,
        prova_texto: Optional[app_commands.Range[str, 3, 500]] = None,
    ) -> None:
        guild = interaction.guild
        assert guild is not None
        await interaction.response.defer(ephemeral=True)
        r = await ban_pelo_jogo(
            self.bot, guild, nick=nick.strip(), motivo=motivo, prova=texto_da_prova(prova, prova_texto), por_nome=str(interaction.user), origem="discord"
        )
        await interaction.followup.send(texto_do_ban_do_jogo(r, interaction.user.mention), ephemeral=True)

    @app_commands.command(name="exilar", description="Exila do Minecraft (temporário e resolvível). No Discord a pessoa só ganha o cargo Exilado.")
    @app_commands.guild_only()
    @app_commands.describe(nick="Nick do jogador no Minecraft", motivo="Por quê", duracao="Quanto tempo (ex.: 3d, 12h). Vazio = até a staff liberar")
    @exigir_permissao("punishment.exile")
    async def exilar(
        self, interaction: discord.Interaction, nick: app_commands.Range[str, 2, 40], motivo: app_commands.Range[str, 3, 500], duracao: Optional[str] = None
    ) -> None:
        guild = interaction.guild
        assert guild is not None
        seg = 0
        if duracao and duracao.strip():
            seg = parse_duracao(duracao) or 0
            if not seg or seg > 365 * 86400:
                await responder(interaction, "⚠️ Duração inválida. Use algo como `3d`, `12h` ou `1d12h` (máximo 365 dias).")
                return
        await interaction.response.defer(ephemeral=True)
        r = await ban_pelo_jogo(self.bot, guild, nick=nick.strip(), motivo=motivo, por_nome=str(interaction.user), origem="discord", tipo="exilio", duracao_s=seg)
        await interaction.followup.send(texto_do_ban_do_jogo(r), ephemeral=True)

    @app_commands.command(name="suspender", description="Suspensão preventiva do Minecraft enquanto um caso é analisado (máx. 7 dias; não é culpa).")
    @app_commands.guild_only()
    @app_commands.describe(nick="Nick do jogador no Minecraft", motivo="Por que a suspensão é necessária agora", duracao="Até 7 dias (ex.: 2d, 12h)")
    @exigir_permissao("punishment.suspend")
    async def suspender(self, interaction: discord.Interaction, nick: app_commands.Range[str, 2, 40], motivo: app_commands.Range[str, 10, 500], duracao: str) -> None:
        guild = interaction.guild
        assert guild is not None
        seg = parse_duracao(duracao) or 0
        if not seg or seg > 7 * 86400:
            await responder(interaction, "⚠️ Duração inválida. A suspensão preventiva dura no máximo 7 dias (ex.: `2d`, `12h`). Se a investigação precisar de mais, reavalie e renove com justificativa.")
            return
        await interaction.response.defer(ephemeral=True)
        r = await ban_pelo_jogo(self.bot, guild, nick=nick.strip(), motivo=motivo, por_nome=str(interaction.user), origem="discord", tipo="exilio", duracao_s=seg, preventiva=True)
        await interaction.followup.send(texto_do_ban_do_jogo(r), ephemeral=True)

    @app_commands.command(name="reavaliar", description="Reavalia uma suspensão preventiva ou exílio: encerrar ou manter (fica registrado).")
    @app_commands.guild_only()
    @app_commands.describe(nick="Nick do jogador no Minecraft", decisao="O que decidir", nota="Fundamentação da decisão")
    @app_commands.choices(decisao=[app_commands.Choice(name="Encerrar (liberar agora)", value="encerrar"), app_commands.Choice(name="Manter até o fim do prazo", value="manter")])
    @exigir_permissao("punishment.suspend")
    async def reavaliar(self, interaction: discord.Interaction, nick: app_commands.Range[str, 2, 40], decisao: app_commands.Choice[str], nota: app_commands.Range[str, 10, 500]) -> None:
        guild = interaction.guild
        assert guild is not None
        await interaction.response.defer(ephemeral=True)
        ban = await self.bot.banco.ban_ativo_de(guild.id, nome=nick.strip())
        if ban is None or ban["tipo"] != "exilio":
            await interaction.followup.send("Não há suspensão ou exílio ativo para esse nick.", ephemeral=True)
            return
        await self.bot.banco.auditar(
            guild.id, ator_tipo="discord", ator_id=interaction.user.id, ator_nome=str(interaction.user), acao="reavaliacao", alvo_tipo="jogador",
            alvo_id=ban["user_id"] or ban["mc_id"], alvo_nome=ban["mc_nome"], antes="suspensão preventiva" if ban["preventiva"] else "exílio", depois=decisao.value, motivo=nota,
        )
        if decisao.value == "manter":
            await interaction.followup.send("✅ Reavaliação registrada: a medida continua até o fim do prazo.", ephemeral=True)
            return
        r = await desbanir_unificado(self.bot, guild, nick=nick.strip(), por=str(interaction.user), por_id=interaction.user.id, motivo=f"Reavaliação: {nota}", origem="discord")
        await interaction.followup.send("✅ Reavaliação registrada e a medida foi encerrada." if r["estado"] == "desbanido" else "Reavaliação registrada.", ephemeral=True)

    @app_commands.command(name="banidos", description="Lista quem está banido agora (Discord e Minecraft).")
    @app_commands.guild_only()
    @exigir_nivel(config.NIVEL_STAFF)
    async def banidos(self, interaction: discord.Interaction) -> None:
        guild = interaction.guild
        assert guild is not None
        linhas = await self.bot.banco.ban_ativos(guild.id, 25)
        if not linhas:
            await responder(interaction, textos.MOD_BANIDOS_VAZIO)
            return
        itens = [
            textos.MOD_BANIDOS_LINHA.format(
                nome=discord.utils.escape_markdown(r["mc_nome"] or "(sem nick)"), discord=f"<@{r['user_id']}>" if r["user_id"] else "sem Discord",
                origem=textos.MOD_BAN_ORIGEM.get(r["origem"], r["origem"]), quando=int(r["criado_em"]), motivo=truncar(r["motivo"], 80),
            )
            for r in linhas
        ]
        e = embed(textos.MOD_BANIDOS_TITULO, "\n".join(itens)[:4000], config.COR_AVISO)
        await interaction.response.send_message(embed=e, ephemeral=True, allowed_mentions=discord.AllowedMentions.none())

    # ------------------------------------------------------------------ bans feitos direto no Discord (fora do /ban) também valem no jogo
    @commands.Cog.listener()
    async def on_member_ban(self, guild: discord.Guild, user: discord.abc.User) -> None:
        banco = self.bot.banco
        try:
            if await banco.ban_ativo_de(guild.id, user_id=user.id) is not None:
                return  # veio do /ban (a linha já existe) ou de um desban/ban repetido
            motivo = textos.MOD_BAN_MANUAL_MOTIVO
            try:
                existente = await guild.fetch_ban(user)
                if existente.reason:
                    motivo = truncar(existente.reason, 300)
            except discord.HTTPException:
                pass
            _, mc_id, mc_nome = await resolver_identidade(self.bot, guild.id, user_id=user.id)
            await banco.ban_registrar(guild.id, user_id=user.id, mc_id=mc_id, mc_nome=mc_nome, motivo=motivo, origem="discord", aplicado_por="manual")
        except Exception:
            log.exception("Erro ao copiar o ban do Discord para a lista do jogo")

    @commands.Cog.listener()
    async def on_member_unban(self, guild: discord.Guild, user: discord.abc.User) -> None:
        banco = self.bot.banco
        try:
            ban = await banco.ban_ativo_de(guild.id, user_id=user.id)
            if ban is not None:
                await banco.ban_desbanir(int(ban["id"]), "manual", "Desbanido direto no Discord", "discord")
        except Exception:
            log.exception("Erro ao tirar o desbanido da lista do jogo")

    # ------------------------------------------------------------------ limpar
    @app_commands.command(name="limpar", description="Apaga mensagens recentes do canal.")
    @app_commands.guild_only()
    @app_commands.describe(quantidade="Quantas mensagens verificar (1-1000)", membro="Só as mensagens dessa pessoa")
    @exigir_permissao("moderation.purge")
    async def limpar(
        self,
        interaction: discord.Interaction,
        quantidade: app_commands.Range[int, 1, 1000],
        membro: Optional[discord.Member] = None,
    ) -> None:
        guild, canal = interaction.guild, interaction.channel
        assert guild is not None and isinstance(interaction.user, discord.Member)
        if not isinstance(canal, (discord.TextChannel, discord.Thread)):
            await responder(interaction, textos.MOD_ACAO_FALHOU)
            return
        await interaction.response.defer(ephemeral=True)
        r = await executar_limpar(self.bot, guild, interaction.user, canal, quantidade, membro)
        await interaction.followup.send(r.texto, ephemeral=True)


async def setup(bot: "Kiza") -> None:
    await bot.add_cog(Moderacao(bot))
