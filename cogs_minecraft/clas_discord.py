"""Canal Discord dos clãs (nível 7+): o líder aperta um botão no jogo e o clã ganha 2 cargos e uma categoria própria no Discord.

Regras:
  * UM clã (id estável do jogo) = UMA linha em `cla_discord` = 1 categoria + cargo de Líder + cargo de Membro. Apertar de novo não cria nada
    ("ja_existe"); a tabela tem UNIQUE(guild, cla_id) e há uma trava por clã, então eventos repetidos ou simultâneos nunca duplicam.
  * Só o líder (quem aparece como `dono` e como `por`) cria. O nível mínimo é conferido aqui também, não só no jogo.
  * Quem não ligou a conta do jogo ao Discord não recebe cargo (a resposta lista os nomes, para o líder avisar).
  * `sync` (o jogo manda de tempos em tempos, só quando algo mudou) acompanha entradas, saídas, troca de líder e recria o que foi apagado à mão.
  * `arquivar` (clã dissolvido): tira e apaga os cargos e tranca a categoria para a staff. Não apaga canais nem histórico.
Toda operação vai para a auditoria imutável. O bot precisa de Gerenciar Cargos e Gerenciar Canais; sem isso a resposta é `sem_permissao`.
"""
from __future__ import annotations

import asyncio
import hashlib
import logging
import re
from typing import TYPE_CHECKING, Any, Optional

import discord

from database.cla_discord import canais_de
from utils.helpers import enviar_log, embed, truncar

if TYPE_CHECKING:  # pragma: no cover
    from main import Kiza

log = logging.getLogger("kiza.clas_discord")

NIVEL_MINIMO = 7
MAX_MEMBROS = 40
LIMITE_CARGOS = 235  # o Discord aceita 250; deixa folga para o resto do servidor
_ID = re.compile(r"^[A-Za-z0-9_-]{1,32}$")
_travas: dict[tuple[int, str], asyncio.Lock] = {}


def _txt(v: Any, n: int) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[\x00-\x1f\x7f]", " ", str(v or ""))).strip()[:n]


def validar(corpo: Any) -> Optional[dict[str, Any]]:
    """Normaliza o pedido do jogo. None = inválido."""
    if not isinstance(corpo, dict):
        return None
    acao = corpo.get("acao")
    cla_id = str(corpo.get("cla_id", ""))
    if acao not in ("criar", "sync", "arquivar") or not _ID.match(cla_id):
        return None
    p: dict[str, Any] = {"acao": acao, "cla_id": cla_id, "tag": _txt(corpo.get("tag"), 8), "nome": _txt(corpo.get("nome"), 40)}
    if acao == "arquivar":
        return p
    try:
        p["nivel"] = int(corpo.get("nivel", 0))
    except (TypeError, ValueError):
        return None
    dono = corpo.get("dono") if isinstance(corpo.get("dono"), dict) else {}
    p["dono"] = {"id": _txt(dono.get("id"), 64), "nome": _txt(dono.get("nome"), 40)}
    por = corpo.get("por") if isinstance(corpo.get("por"), dict) else {}
    p["por"] = {"id": _txt(por.get("id"), 64), "nome": _txt(por.get("nome"), 40)}
    membros, vistos = [], set()
    for m in (corpo.get("membros") if isinstance(corpo.get("membros"), list) else [])[:MAX_MEMBROS]:
        if not isinstance(m, dict):
            continue
        mid = _txt(m.get("id"), 64)
        if mid and mid not in vistos:
            vistos.add(mid)
            membros.append({"id": mid, "nome": _txt(m.get("nome"), 40)})
    p["membros"] = membros
    if not p["tag"] or not p["nome"] or not p["dono"]["id"]:
        return None
    return p


def hash_do_pedido(p: dict[str, Any]) -> str:
    """Muda só quando algo que importa muda (o jogo usa a mesma conta para decidir se manda o sync)."""
    base = "|".join([p["tag"], p["nome"], p["dono"]["id"], ",".join(sorted(m["id"] for m in p["membros"]))])
    return hashlib.sha1(base.encode("utf-8")).hexdigest()[:16]


def _lock(guild_id: int, cla_id: str) -> asyncio.Lock:
    return _travas.setdefault((guild_id, cla_id), asyncio.Lock())


async def _staff_roles(bot: "Kiza", guild: discord.Guild) -> list[discord.Role]:
    import config

    mapa = await bot.banco.mapa_niveis(guild.id)
    return [r for rid, nivel in mapa.items() if nivel >= config.NIVEL_STAFF and (r := guild.get_role(rid)) is not None]


def _perms_categoria(guild: discord.Guild, lider: discord.Role, membro: discord.Role, staff: list[discord.Role]) -> dict[Any, discord.PermissionOverwrite]:
    ow: dict[Any, discord.PermissionOverwrite] = {
        guild.default_role: discord.PermissionOverwrite(view_channel=False),
        membro: discord.PermissionOverwrite(
            view_channel=True, send_messages=True, read_message_history=True, attach_files=True, embed_links=True, add_reactions=True, connect=True, speak=True
        ),
        lider: discord.PermissionOverwrite(view_channel=True, manage_messages=True, move_members=True, mute_members=True),
        guild.me: discord.PermissionOverwrite(view_channel=True, send_messages=True, manage_channels=True, manage_roles=True, connect=True),
    }
    for r in staff:
        ow[r] = discord.PermissionOverwrite(view_channel=True, read_message_history=True, send_messages=True, manage_messages=True, connect=True)
    return ow


async def _garantir_cargo(guild: discord.Guild, cargo_id: int, nome: str, motivo: str) -> tuple[discord.Role, bool]:
    r = guild.get_role(cargo_id) if cargo_id else None
    if r is not None:
        if r.name != nome:
            await r.edit(name=nome, reason=motivo)
        return r, False
    if len(guild.roles) >= LIMITE_CARGOS:
        raise LimiteCargos()
    return await guild.create_role(name=nome, mentionable=False, hoist=False, reason=motivo), True


class LimiteCargos(Exception):
    pass


async def _garantir_recursos(bot: "Kiza", guild: discord.Guild, linha: Any, p: dict[str, Any]) -> list[str]:
    """Cria o que falta (cargos, categoria, canais) e atualiza nomes. Devolve o que foi criado. Guarda cada id assim que existe."""
    motivo = f"Clã {p['nome']} [{p['tag']}] (canal Discord do clã)"
    criados: list[str] = []
    cid = p["cla_id"]
    lider, novo = await _garantir_cargo(guild, int(linha["cargo_lider"]), f"👑 Líder · {p['nome']}"[:100], motivo)
    if novo:
        criados.append("cargo_lider")
        await bot.banco.cla_dc_atualizar(guild.id, cid, cargo_lider=lider.id)
    membro, novo = await _garantir_cargo(guild, int(linha["cargo_membro"]), f"{p['nome']} [{p['tag']}]"[:100], motivo)
    if novo:
        criados.append("cargo_membro")
        await bot.banco.cla_dc_atualizar(guild.id, cid, cargo_membro=membro.id)
    staff = await _staff_roles(bot, guild)
    ow = _perms_categoria(guild, lider, membro, staff)
    nome_cat = f"🦊 {p['nome']} [{p['tag']}]"[:100]
    cat = guild.get_channel(int(linha["categoria_id"])) if linha["categoria_id"] else None
    if not isinstance(cat, discord.CategoryChannel):
        cat = await guild.create_category(nome_cat, overwrites=ow, reason=motivo)
        criados.append("categoria")
        await bot.banco.cla_dc_atualizar(guild.id, cid, categoria_id=cat.id)
    else:
        await cat.edit(name=nome_cat, overwrites=ow, reason=motivo)
    canais = canais_de(linha)
    defs = {
        "chat": ("💬・chat", "texto", {}),
        "avisos": ("📢・avisos", "texto", {membro: discord.PermissionOverwrite(send_messages=False), lider: discord.PermissionOverwrite(send_messages=True)}),
        "voz": ("🔊 Voz do clã", "voz", {}),
        # só o líder (e a equipe) vê: o painel de gerenciamento do clã (cogs_minecraft/clas_painel.py)
        "painel": ("🛠️・painel-do-líder", "texto", {membro: discord.PermissionOverwrite(view_channel=False), lider: discord.PermissionOverwrite(view_channel=True, send_messages=False, read_message_history=True)}),
    }
    for chave, (nome, tipo, extra) in defs.items():
        canal = guild.get_channel(canais.get(chave, 0)) if canais.get(chave) else None
        if canal is None or canal.category_id != cat.id:
            if tipo == "texto":
                canal = await guild.create_text_channel(nome, category=cat, overwrites={**ow, **extra}, reason=motivo)
            else:
                canal = await guild.create_voice_channel(nome, category=cat, overwrites={**ow, **extra}, reason=motivo)
            canais[chave] = canal.id
            criados.append(chave)
            await bot.banco.cla_dc_atualizar(guild.id, cid, canais=canais)
    await bot.banco.cla_dc_atualizar(guild.id, cid, cla_tag=p["tag"], cla_nome=p["nome"])
    painel = guild.get_channel(canais.get("painel", 0))
    if isinstance(painel, discord.TextChannel):
        from cogs_minecraft.clas_painel import garantir_painel  # import tardio: o painel importa este pacote

        try:
            await garantir_painel(bot, guild, await bot.banco.cla_dc_obter(guild.id, cid), painel)
        except discord.HTTPException:
            log.warning("Não consegui postar o painel do líder do clã %s", cid, exc_info=True)
    return criados


async def _aplicar_cargos(bot: "Kiza", guild: discord.Guild, linha: Any, p: dict[str, Any]) -> dict[str, Any]:
    """Cargo de Líder para o líder e de Membro para todos os membros com conta ligada; tira de quem saiu."""
    lider = guild.get_role(int(linha["cargo_lider"]))
    membro = guild.get_role(int(linha["cargo_membro"]))
    quer_lider: set[int] = set()
    quer_membro: set[int] = set()
    sem_vinculo, fora = [], []
    for m in p["membros"] + ([p["dono"]] if all(m["id"] != p["dono"]["id"] for m in p["membros"]) else []):
        v = await bot.banco.mc_vinculo_de_jogador(guild.id, m["id"], m["nome"])
        if v is None:
            sem_vinculo.append(m["nome"] or m["id"])
            continue
        uid = int(v["user_id"])
        if guild.get_member(uid) is None:
            fora.append(m["nome"] or m["id"])
            continue
        quer_membro.add(uid)
        if m["id"] == p["dono"]["id"]:
            quer_lider.add(uid)
    from cogs_minecraft.clas_painel import resumo_de

    await bot.banco.cla_dc_atualizar(guild.id, p["cla_id"], resumo=resumo_de(p, sem_vinculo, fora))
    mudou = {"deu": 0, "tirou": 0}
    for cargo, quer in ((lider, quer_lider), (membro, quer_membro)):
        if cargo is None:
            continue
        for uid in quer:
            mem = guild.get_member(uid)
            if mem is not None and cargo not in mem.roles:
                await mem.add_roles(cargo, reason=f"Clã {p['nome']}")
                mudou["deu"] += 1
        for mem in list(cargo.members):
            if mem.id not in quer:
                await mem.remove_roles(cargo, reason=f"Saiu do clã {p['nome']}")
                mudou["tirou"] += 1
    return {"vinculados": len(quer_membro), "sem_vinculo": sem_vinculo, "fora": fora, **mudou}


async def processar(bot: "Kiza", guild: discord.Guild, p: dict[str, Any]) -> dict[str, Any]:
    """Executa criar | sync | arquivar. Nunca lança: devolve {"ok": False, "erro": ...}."""
    gid, cid = guild.id, p["cla_id"]
    por = p.get("por", {}) if p["acao"] == "criar" else {}
    async with _lock(gid, cid):
        try:
            return await _processar(bot, guild, p, por)
        except discord.Forbidden:
            await bot.banco.auditar(gid, ator_tipo="jogo", ator_id=por.get("id", ""), ator_nome=por.get("nome", ""), acao=f"cla_discord_{p['acao']}", alvo_tipo="cla", alvo_id=cid, alvo_nome=p.get("nome", ""), resultado="falha", motivo="sem permissão no Discord")
            return {"ok": False, "erro": "sem_permissao"}
        except LimiteCargos:
            await bot.banco.auditar(gid, ator_tipo="jogo", acao=f"cla_discord_{p['acao']}", alvo_tipo="cla", alvo_id=cid, alvo_nome=p.get("nome", ""), resultado="falha", motivo="limite de cargos")
            return {"ok": False, "erro": "limite_cargos"}
        except Exception:
            log.exception("Erro no canal Discord do clã %s", cid)
            await bot.banco.auditar(gid, ator_tipo="jogo", acao=f"cla_discord_{p['acao']}", alvo_tipo="cla", alvo_id=cid, alvo_nome=p.get("nome", ""), resultado="falha", motivo="erro interno")
            return {"ok": False, "erro": "erro_interno"}


async def _processar(bot: "Kiza", guild: discord.Guild, p: dict[str, Any], por: dict[str, Any]) -> dict[str, Any]:
    gid, cid = guild.id, p["cla_id"]
    banco = bot.banco
    linha = await banco.cla_dc_obter(gid, cid)
    if p["acao"] == "arquivar":
        if linha is None or linha["estado"] == "arquivado":
            return {"ok": True, "estado": "nada"}
        await _arquivar(bot, guild, linha)
        await banco.auditar(gid, ator_tipo="sistema", acao="cla_discord_arquivar", alvo_tipo="cla", alvo_id=cid, alvo_nome=linha["cla_nome"], antes="ativo", depois="arquivado")
        return {"ok": True, "estado": "arquivado"}
    if p["nivel"] < NIVEL_MINIMO:
        return {"ok": False, "erro": "nivel_baixo"}
    if p["acao"] == "criar":
        if por.get("id") != p["dono"]["id"]:
            await banco.auditar(gid, ator_tipo="jogo", ator_id=por.get("id", ""), ator_nome=por.get("nome", ""), acao="cla_discord_criar", alvo_tipo="cla", alvo_id=cid, alvo_nome=p["nome"], resultado="negado", motivo="só o líder cria")
            return {"ok": False, "erro": "so_lider"}
        if linha is not None and linha["estado"] == "ativo":
            return {"ok": True, "estado": "ja_existe"}
        vd = await banco.mc_vinculo_de_jogador(gid, p["dono"]["id"], p["dono"]["nome"])
        if vd is None or guild.get_member(int(vd["user_id"])) is None:
            return {"ok": False, "erro": "dono_sem_vinculo"}
        novo = await banco.cla_dc_criar(gid, cid, p["tag"], p["nome"], f"{por.get('nome', '')}")
        if not novo:  # outro pedido venceu a corrida
            return {"ok": True, "estado": "ja_existe"}
        linha = await banco.cla_dc_obter(gid, cid)
        try:
            criados = await _garantir_recursos(bot, guild, linha, p)
            linha = await banco.cla_dc_obter(gid, cid)
            resumo = await _aplicar_cargos(bot, guild, linha, p)
        except BaseException:
            await _desfazer(bot, guild, await banco.cla_dc_obter(gid, cid))  # nada de recurso órfão: ou cria tudo ou nada
            raise
        await banco.cla_dc_atualizar(gid, cid, hash_sync=hash_do_pedido(p))
        await banco.auditar(gid, ator_tipo="jogo", ator_id=por.get("id", ""), ator_nome=por.get("nome", ""), acao="cla_discord_criar", alvo_tipo="cla", alvo_id=cid, alvo_nome=p["nome"], depois=f"criados={','.join(criados)} vinculados={resumo['vinculados']}")
        await enviar_log(bot, guild, "logs_gerais", embed=embed("🦊 Canal Discord de clã criado", f"**{p['nome']}** [{p['tag']}] · líder **{p['dono']['nome']}** · {resumo['vinculados']} membro(s) com cargo.", None))
        return {"ok": True, "estado": "criado", **resumo}
    # sync
    if linha is None or linha["estado"] != "ativo":
        return {"ok": True, "estado": "nada"}
    h = hash_do_pedido(p)
    criados = await _garantir_recursos(bot, guild, linha, p)
    linha = await banco.cla_dc_obter(gid, cid)
    resumo = await _aplicar_cargos(bot, guild, linha, p)
    await banco.cla_dc_atualizar(gid, cid, hash_sync=h)
    if criados or resumo["deu"] or resumo["tirou"]:
        await banco.auditar(gid, ator_tipo="sistema", acao="cla_discord_sync", alvo_tipo="cla", alvo_id=cid, alvo_nome=p["nome"], depois=f"recriados={','.join(criados)} +{resumo['deu']} -{resumo['tirou']}")
    return {"ok": True, "estado": "atualizado", **resumo}


async def _desfazer(bot: "Kiza", guild: discord.Guild, linha: Any) -> None:
    """Criação que falhou no meio: apaga o que já nasceu e a linha, para o próximo clique recomeçar limpo."""
    if linha is None:
        return
    try:
        for cid in canais_de(linha).values():
            c = guild.get_channel(cid)
            if c is not None:
                await c.delete(reason="Criação do canal do clã falhou")
        for rid in (int(linha["categoria_id"]),):
            c = guild.get_channel(rid) if rid else None
            if c is not None:
                await c.delete(reason="Criação do canal do clã falhou")
        for rid in (int(linha["cargo_lider"]), int(linha["cargo_membro"])):
            r = guild.get_role(rid) if rid else None
            if r is not None:
                await r.delete(reason="Criação do canal do clã falhou")
    except Exception:
        log.exception("Falha ao desfazer a criação do clã %s", linha["cla_id"])
    await bot.banco.cla_dc_apagar(guild.id, linha["cla_id"])


async def _arquivar(bot: "Kiza", guild: discord.Guild, linha: Any) -> None:
    staff = await _staff_roles(bot, guild)
    cat = guild.get_channel(int(linha["categoria_id"])) if linha["categoria_id"] else None
    if isinstance(cat, discord.CategoryChannel):
        ow: dict[Any, discord.PermissionOverwrite] = {guild.default_role: discord.PermissionOverwrite(view_channel=False), guild.me: discord.PermissionOverwrite(view_channel=True, manage_channels=True)}
        for r in staff:
            ow[r] = discord.PermissionOverwrite(view_channel=True, read_message_history=True)
        await cat.edit(name=truncar(f"📦 arquivado · {linha['cla_nome']}", 100), overwrites=ow, reason="Clã dissolvido")
        for canal in cat.channels:  # canais herdam o trancamento (sem overwrites próprios sobrando)
            await canal.edit(sync_permissions=True, reason="Clã dissolvido")
    for rid in (int(linha["cargo_lider"]), int(linha["cargo_membro"])):
        r = guild.get_role(rid) if rid else None
        if r is not None:
            await r.delete(reason="Clã dissolvido")
    await bot.banco.cla_dc_atualizar(guild.id, linha["cla_id"], estado="arquivado", cargo_lider=0, cargo_membro=0)
