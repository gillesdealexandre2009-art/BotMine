"""Parcerias v2: cartão da VULPUS nos DOIS servidores (opt-in), "enviar agora", DM de "parceria ativa" e aviso de canal sem movimento.

Tudo aqui é aditivo e começa DESLIGADO para quem já é parceiro: nada muda sozinho em servidor de terceiros.
- Cartão nos dois lados: só vale para a parceria em que a equipe ligou (`/parceria dois_lados`); a Kiza só mexe na própria mensagem.
- Movimento do canal: só CONTA mensagens de pessoas (não lê nem guarda texto). Desligado por padrão (`parceria_movimento_ligado` = 0); ligado, começa em modo relatório
  (`parceria_movimento_so_relatorio` = 1: avisa só a equipe, não manda DM e não pausa).
- DM de "parceria ativa": uma única mensagem, para quem pediu a parceria (e já recebeu a DM do código), quando a equipe aprova. Falhou a DM: cai no histórico do portal.
"""
from __future__ import annotations

import json
import logging
from datetime import datetime, timedelta, timezone
from typing import TYPE_CHECKING, Any, Optional

import discord

import config
import textos_parcerias as tp
from database.util import agora
from utils import parcerias as regras
from utils.helpers import embed, truncar

if TYPE_CHECKING:  # pragma: no cover
    from main import Kiza

log = logging.getLogger(__name__)

ENVIAR_AGORA_S = 24 * 3600  # o parceiro pode pedir "enviar agora" uma vez por dia (a equipe não tem esse limite)
LIMITE_HISTORICO_MOVIMENTO = 600  # mensagens olhadas no máximo por canal em cada contagem


def avaliar_movimento(contagem: dict[str, int], min_msgs: int, min_pessoas: int) -> tuple[bool, str]:
    """(tem movimento, resumo). `contagem` = {id da pessoa: mensagens}. Pura, para testar sem o Discord."""
    msgs, pessoas = sum(contagem.values()), len(contagem)
    ok = msgs >= min_msgs and pessoas >= min_pessoas
    return ok, f"{msgs} mensagem(ns) de {pessoas} pessoa(s)"


class ParceriasV2:
    """Mistura (mixin) do cog Parcerias. Usa `self.bot`, `self.guild_casa()`, `self._enviar`, `self._avisar_equipe`, `self._resolver_canal`, `self._montar_divulgacao`."""

    bot: "Kiza"

    # ------------------------------------------------------------------ cartão da VULPUS no servidor do parceiro
    def _embed_vulpus_para_parceiro(self, casa: discord.Guild, p: Any) -> tuple[discord.Embed, str]:
        """O cartão da VULPUS que fica no canal do parceiro (o convite vai solto, fora do embed, para o Discord desenhar o cartão do servidor)."""
        convite = f"https://discord.gg/{p['convite_vulpus_codigo']}" if p["convite_vulpus_codigo"] else ""
        e = embed(
            "VULPUS",
            "Servidor de Minecraft Bedrock feito pela comunidade: dá para construir, explorar, entrar num clã e até entrar em guerra. "
            f"Parceira de **{p['nome']}**. Venha jogar com a gente! 🦊",
        )
        if casa.icon:
            e.set_thumbnail(url=str(casa.icon.url))
        e.set_footer(text=f"{tp.NOME_MODALIDADE[p['modalidade']]} · desde {regras.data_curta(p['aprovado_em'])}" if p["aprovado_em"] else "Parceira")
        return e, convite

    async def publicar_post_parceiro(self, parceria_id: int, renovar: bool = False) -> tuple[bool, str]:
        """Posta (ou renova: apaga o antigo e posta de novo) o cartão da VULPUS no canal do parceiro. Só se a equipe ligou `cartao_nos_dois`."""
        banco = self.bot.banco
        p = await banco.parceria_obter(parceria_id)
        casa = self.guild_casa()
        if p is None or casa is None or p["status"] != "ativa" or not p["cartao_nos_dois"]:
            return False, "cartão nos dois lados não está ligado nesta parceria"
        guild = self.bot.get_guild(p["guild_id"]) if p["guild_id"] else None
        canal = guild.get_channel(int(p["canal_parceiro_id"])) if guild is not None and p["canal_parceiro_id"] else None
        if canal is None:
            return False, "o canal de parcerias do parceiro não está definido"
        faltas = self.faltas_no_canal(guild, canal)  # type: ignore[attr-defined]
        if faltas:
            return False, "falta permissão no canal do parceiro: " + ", ".join(faltas)
        e, convite = self._embed_vulpus_para_parceiro(casa, p)
        antigo = None
        if p["post_parceiro_msg_id"] and p["post_parceiro_canal_id"] == canal.id:
            try:
                antigo = await canal.fetch_message(int(p["post_parceiro_msg_id"]))
            except discord.HTTPException:
                antigo = None
        try:
            if antigo is not None and not renovar:
                await antigo.edit(content=convite or None, embeds=[e], allowed_mentions=discord.AllowedMentions.none())
                return True, "cartão atualizado no servidor do parceiro"
            msg = await canal.send(content=convite or None, embed=e, allowed_mentions=discord.AllowedMentions.none())
        except discord.HTTPException as erro:
            return False, f"{getattr(erro, 'status', '?')}: {truncar(str(getattr(erro, 'text', '') or erro), 100)}"
        if antigo is not None:
            try:
                await antigo.delete()
            except discord.HTTPException:
                pass
        await banco.parceria_atualizar(p["id"], post_parceiro_canal_id=canal.id, post_parceiro_msg_id=msg.id)
        return True, "cartão renovado no servidor do parceiro" if renovar else "cartão publicado no servidor do parceiro"

    async def ligar_dois_lados(self, parceria_id: int, ligar: bool, por_id: int) -> tuple[bool, str]:
        banco = self.bot.banco
        p = await banco.parceria_obter(parceria_id)
        if p is None:
            return False, "🦊 Não achei essa parceria."
        await banco.parceria_atualizar(parceria_id, cartao_nos_dois=1 if ligar else 0)
        if not ligar:
            return True, f"🦊 Cartão nos dois lados desligado na parceria #{parceria_id} (o que já está lá continua; não será renovado)."
        if p["status"] != "ativa":
            return True, f"🦊 Ligado na parceria #{parceria_id}; o cartão sai quando ela estiver ativa."
        ok, motivo = await self.publicar_post_parceiro(parceria_id)
        if ok:
            if p["guild_id"]:
                await banco.phist_add(int(p["guild_id"]), parceria_id, "A equipe ligou o cartão da VULPUS no seu canal de parcerias. Ele é renovado junto com o seu.")
            return True, f"🦊 Ligado: {motivo}."
        return True, f"🦊 Ligado, mas ainda não consegui postar ({motivo}). Ajuste o canal e use `/parceria dois_lados` de novo."

    # ------------------------------------------------------------------ canal da Kiza (conversa) e contrato dos dois canais
    async def definir_canal_kiza(self, guild_id: int, canal_id: int) -> tuple[bool, str]:
        """Guarda o canal da Kiza (conversa) da parceria do servidor. Confere que existe, que é de texto e que a Kiza pode falar nele."""
        banco = self.bot.banco
        guild = self.bot.get_guild(guild_id)
        canal = guild.get_channel(canal_id) if guild is not None else None
        if canal is None or not hasattr(canal, "send"):
            return False, "Não achei esse canal de texto. A Kiza precisa estar no servidor."
        faltas = self.faltas_no_canal(guild, canal)  # type: ignore[attr-defined]
        if faltas:
            return False, "A Kiza não consegue falar nesse canal (faltam: " + ", ".join(faltas) + ")."
        p = await banco.parceria_viva_do_servidor(guild_id)
        if p is None:
            return False, "Esse servidor não tem parceria em andamento."
        await banco.parceria_atualizar(p["id"], kiza_canal_id=canal_id)
        await banco.phist_add(guild_id, p["id"], "O canal da Kiza (conversa) foi definido.")
        return True, "Canal da Kiza definido."

    def contrato_dos_canais(self) -> str:
        from site_api import url_site

        return tp.renderizar("CONTRATO_CANAIS", painel=f"{url_site()}/kiza/painel/")

    # ------------------------------------------------------------------ aviso aos parceiros que já existem (prévia por padrão; só envia quando a equipe manda)
    async def aviso_parceiros(self, enviar: bool) -> tuple[list[str], int]:
        """(linhas da prévia, quantos foram enviados). Cada parceria ativa recebe NO MÁXIMO UMA vez, no canal que ela mesma escolheu, sem menção. `enviar=False` só lista."""
        from site_api import url_site

        banco = self.bot.banco
        texto = tp.renderizar("AVISO_PARCEIROS_V2", painel=f"{url_site()}/kiza/painel/")
        linhas, enviados = [], 0
        for p in await banco.parcerias_ativas():
            chave = f"aviso_v2:{p['id']}"
            if await banco.estado_get(chave):
                linhas.append(f"#{p['id']} {p['nome']}: já avisado")
                continue
            guild = self.bot.get_guild(p["guild_id"]) if p["guild_id"] else None
            canal = guild.get_channel(int(p["canal_parceiro_id"])) if guild is not None and p["canal_parceiro_id"] else None
            if canal is None:
                linhas.append(f"#{p['id']} {p['nome']}: sem canal definido (não dá para avisar)")
                continue
            if not enviar:
                linhas.append(f"#{p['id']} {p['nome']}: receberia o aviso em #{canal.name}")
                continue
            msg, erro = await self._enviar(canal, embed=embed("Novidades da Kiza", texto))  # type: ignore[attr-defined]
            if msg is not None:
                await banco.estado_set(chave, str(agora()))
                await banco.phist_add(int(p["guild_id"]), p["id"], "A Kiza avisou no canal de parcerias sobre as novidades (dois canais e Painel da Kiza).")
                enviados += 1
                linhas.append(f"#{p['id']} {p['nome']}: enviado")
            else:
                linhas.append(f"#{p['id']} {p['nome']}: não consegui enviar ({erro})")
        return linhas, enviados

    # ------------------------------------------------------------------ enviar agora
    async def enviar_agora(self, parceria_id: int, por_id: int, quem: str = "equipe") -> tuple[bool, str]:
        """Manda agora as divulgações da Mega (uma por direção), fora do horário agendado. Normal: renova o cartão. O parceiro pode 1x por dia; nunca em rajada."""
        banco = self.bot.banco
        p = await banco.parceria_obter(parceria_id)
        if p is None or p["status"] != "ativa":
            return False, "🦊 Só dá para enviar agora numa parceria ativa."
        chave = f"enviar_agora:{parceria_id}"
        if quem == "parceiro":
            ultimo = int(await banco.estado_get(chave) or 0)
            if agora() < ultimo + ENVIAR_AGORA_S:
                return False, "🦊 Você já pediu um envio há pouco. Dá para pedir de novo amanhã."
        await banco.estado_set(chave, str(agora()))
        destinos = await banco.destinos_da_parceria(parceria_id)
        if p["modalidade"] != "mega" or not destinos:
            ok, motivo = await self.publicar_post(parceria_id, renovar=True)  # type: ignore[attr-defined]
            if p["cartao_nos_dois"]:
                await self.publicar_post_parceiro(parceria_id, renovar=True)
            return ok, ("🦊 A parceria normal não tem divulgação repetida; renovei o cartão." if ok else f"🦊 Não consegui renovar o cartão ({motivo}).")
        casa = self.guild_casa()
        feitos, erros = 0, []
        for d in destinos:
            if d["pausado"]:
                erros.append(f"{regras.ROTULO_DIRECAO[d['direcao']]}: pausado ({d['pausa_motivo'] or 'erro no canal'})")
                continue
            canal, motivo = await self._resolver_canal(d, p)  # type: ignore[attr-defined]
            if canal is None:
                erros.append(f"{regras.ROTULO_DIRECAO[d['direcao']]}: {motivo}")
                continue
            ultimos = json.loads(d["ultimos_templates"] or "[]")
            vid, e = self._montar_divulgacao(d, p, casa, ultimos)  # type: ignore[attr-defined]
            msg, erro = await self._enviar(canal, embed=e)  # type: ignore[attr-defined]
            guild_dest = canal.guild.id if getattr(canal, "guild", None) is not None else 0
            if msg is not None:
                await banco.envio_registrar(p["id"], d["direcao"], guild_dest, canal.id, vid, "ok")
                feitos += 1
            else:
                await banco.envio_registrar(p["id"], d["direcao"], guild_dest, canal.id, vid, "erro", erro)
                erros.append(f"{regras.ROTULO_DIRECAO[d['direcao']]}: {erro}")
        await banco.phist_add(int(p["guild_id"] or 0), parceria_id, f"Envio imediato pedido por {'você' if quem == 'parceiro' else 'a equipe'}: {feitos} divulgação(ões) enviada(s).")
        extra = (" Problemas: " + "; ".join(erros)) if erros else ""
        return feitos > 0, f"🦊 Enviei {feitos} divulgação(ões) agora.{extra}"

    # ------------------------------------------------------------------ DM de "parceria ativa"
    async def dm_parceria_ativa(self, p: Any) -> bool:
        """Uma DM ao responsável (quem pediu e já recebeu a DM do código). Falhou: o texto vai para o histórico do portal e nada é marcado em canal público."""
        banco = self.bot.banco
        casa = self.guild_casa()
        if casa is None or not p["responsavel_id"]:
            return False
        if not await banco.ajuste(casa.id, "parceria_dm_ativa"):
            return False
        guild = self.bot.get_guild(p["guild_id"]) if p["guild_id"] else None
        canal_deles = f"<#{p['canal_parceiro_id']}>" if p["canal_parceiro_id"] else "o canal de parcerias que você escolheu"
        canal_vulpus = f"<#{p['post_canal_id']}>" if p["post_canal_id"] else "o canal de parcerias da VULPUS"
        linha_mega = ""
        if p["modalidade"] == "mega":
            prox = await banco._um("SELECT MIN(proximo_em) AS t FROM parceria_destinos WHERE parceria_id = ? AND pausado = 0 AND proximo_em > 0", (p["id"],))  # type: ignore[attr-defined]
            quando = f"<t:{int(prox['t'])}:f>" if prox and prox["t"] else "em breve"
            linha_mega = f" As divulgações da Mega seguem o horário combinado; a próxima está prevista para {quando}."
        texto = tp.renderizar(
            "PARCERIA_ATIVA_DM", servidor=p["nome"], modalidade=tp.NOME_MODALIDADE[p["modalidade"]], canal_deles=canal_deles, canal_vulpus=canal_vulpus,
            linha_mega=linha_mega, portal=f"{config.MC_SITE_URL}/parceiros/portal/",
        )
        try:
            user = self.bot.get_user(int(p["responsavel_id"])) or await self.bot.fetch_user(int(p["responsavel_id"]))
            await user.send(texto)
            await banco.phist_add(int(p["guild_id"] or 0), p["id"], "Mandei por mensagem privada o resumo da parceria ativa e o combinado do canal.")
            return True
        except (discord.HTTPException, AttributeError):
            await banco.phist_add(int(p["guild_id"] or 0), p["id"], truncar(f"Parceria ativa! Não consegui te mandar mensagem privada. O cartão da VULPUS aparece em {canal_deles.replace('<#', '#').replace('>', '')} e o seu na VULPUS. Combinado: o canal precisa ter gente conversando (só conto mensagens, não leio nada).", 400))
            return False

    # ------------------------------------------------------------------ canal com movimento (só conta, não lê)
    async def contar_movimento(self, p: Any, dias: int) -> Optional[dict[str, int]]:
        """{pessoa: mensagens} no canal onde o cartão aparece (o canal do parceiro) nos últimos `dias`. Só ids e contagens: o texto nunca é lido nem guardado. None se não dá para ver o canal."""
        guild = self.bot.get_guild(p["guild_id"]) if p["guild_id"] else None
        canal = guild.get_channel(int(p["canal_parceiro_id"])) if guild is not None and p["canal_parceiro_id"] else None
        if canal is None or not hasattr(canal, "history"):
            return None
        desde = datetime.now(timezone.utc) - timedelta(days=dias)
        cont: dict[str, int] = {}
        try:
            async for m in canal.history(limit=LIMITE_HISTORICO_MOVIMENTO, after=desde):
                if m.author.bot:
                    continue
                cont[str(m.author.id)] = cont.get(str(m.author.id), 0) + 1
        except discord.HTTPException:
            return None
        return cont

    async def verificar_movimento(self, p: Any, quando: Optional[int] = None) -> str:
        """Uma conferência de movimento de UMA parceria. Devolve o que aconteceu (texto curto para a equipe). Respeita o modo relatório."""
        banco = self.bot.banco
        casa = self.guild_casa()
        if casa is None:
            return "sem servidor da casa"
        a = {k: await banco.ajuste(casa.id, k) for k in ("parceria_movimento_dias", "parceria_movimento_min_msgs", "parceria_movimento_min_pessoas", "parceria_movimento_prazo_dias", "parceria_movimento_so_relatorio")}
        quando = quando or agora()
        cont = await self.contar_movimento(p, a["parceria_movimento_dias"])
        if cont is None:
            return "não consegui ver o canal (permissão ou canal apagado)"
        ok, resumo = avaliar_movimento(cont, a["parceria_movimento_min_msgs"], a["parceria_movimento_min_pessoas"])
        if ok:
            if p["movimento_aviso_em"]:
                await banco.parceria_atualizar(p["id"], movimento_aviso_em=0)
            return f"com movimento ({resumo} em {a['parceria_movimento_dias']} dias)"
        if a["parceria_movimento_so_relatorio"]:
            return f"SEM movimento ({resumo} em {a['parceria_movimento_dias']} dias) — modo relatório: ninguém foi avisado"
        prazo = a["parceria_movimento_prazo_dias"] * 86400
        if not p["movimento_aviso_em"]:
            await banco.parceria_atualizar(p["id"], movimento_aviso_em=quando)
            await self._dm_movimento(p, resumo, a)
            return f"sem movimento ({resumo}): avisei o responsável, prazo de {a['parceria_movimento_prazo_dias']} dias"
        if quando - int(p["movimento_aviso_em"]) >= prazo:
            if await banco.parceria_mudar_status(p["id"], ("ativa",), "pausada", motivo="canal sem movimento depois do prazo de aviso"):
                await self._avisar_equipe(f"Parceria #{p['id']} (**{p['nome']}**) pausada: o canal continuou sem movimento ({resumo}) depois do prazo de aviso.")  # type: ignore[attr-defined]
                return "pausada: continuou sem movimento depois do prazo"
        return f"ainda sem movimento ({resumo}); dentro do prazo de aviso"

    async def _dm_movimento(self, p: Any, resumo: str, a: dict[str, int]) -> None:
        texto = tp.renderizar("PARCERIA_SEM_MOVIMENTO_DM", servidor=p["nome"], resumo=resumo, dias=a["parceria_movimento_dias"], prazo=a["parceria_movimento_prazo_dias"])
        try:
            user = self.bot.get_user(int(p["responsavel_id"])) or await self.bot.fetch_user(int(p["responsavel_id"]))
            await user.send(texto)
        except (discord.HTTPException, AttributeError):
            await self.bot.banco.phist_add(int(p["guild_id"] or 0), p["id"], texto.replace("**", ""))
        await self._avisar_equipe(f"Aviso de canal sem movimento enviado: #{p['id']} (**{p['nome']}**), {resumo}.")  # type: ignore[attr-defined]

    async def rodada_movimento(self, agora_ts: Optional[int] = None) -> int:
        """Junto da revisão: só roda se `parceria_movimento_ligado` = 1 e olha cada parceria ativa no máximo 1x por ciclo de revisão."""
        banco = self.bot.banco
        casa = self.guild_casa()
        if casa is None or not await banco.ajuste(casa.id, "parceria_movimento_ligado"):
            return 0
        quando = agora() if agora_ts is None else agora_ts
        feitas = 0
        for p in await banco.parcerias_ativas():
            if not p["guild_id"] or p["modalidade"] == "normal" and not p["kiza_presente"]:
                continue
            chave = f"movimento_visto:{p['id']}"
            if quando - int(await banco.estado_get(chave) or 0) < 6 * 86400:
                continue
            await banco.estado_set(chave, str(quando))
            await self.verificar_movimento(p, quando)
            feitas += 1
        return feitas
