"""JORNADA VULPUS: o painel do /daily (streak, Shards, Selos de Proteção, conquistas, loja, histórico) e o /jornada-admin.

- `/daily` (em cogs/economia.py) abre este painel. O botão "Resgatar Daily" faz o resgate da Jornada (Shards, moeda própria) e o das Caudas (como sempre foi),
  cada um na sua transação. O dia vira à meia-noite de America/Sao_Paulo.
- O painel é só de quem abriu (efêmero) e se atualiza a cada clique. Nada aqui dá vantagem em jogo.
- Toda ação administrativa deixa linha na auditoria do servidor E no histórico da pessoa.
"""
from __future__ import annotations

import asyncio
import io
import logging
from datetime import date, datetime, timedelta
from typing import TYPE_CHECKING, Any, Optional

import discord
from discord import app_commands
from discord.ext import commands

import config
import textos_jornada as TJ
from utils import aventura_servico as S
from utils import jornada as J
from utils.helpers import TZ, embed, responder
from utils.jornada_cartao import renderizar
from utils.permissoes import exigir_permissao
from utils.views import BaseView

if TYPE_CHECKING:  # pragma: no cover
    from main import Kiza

log = logging.getLogger(__name__)
PERMISSAO = "jornada.admin"
ABAS = ("inicio", "carteira", "protecoes", "conquistas", "loja", "historico")


def hoje_sp() -> date:
    return datetime.now(TZ).date()


class PainelView(BaseView):
    """Os 6 botões do painel (+ menus da loja). Só quem abriu usa; expira em 10 minutos (é só abrir /daily de novo)."""

    def __init__(self, cog: "Jornada", dono: discord.Member) -> None:
        super().__init__(timeout=600)
        self.cog, self.dono = cog, dono
        self.aba = "inicio"
        self.categoria = "protecao"
        self.pendente: Optional[str] = None  # item da loja esperando confirmação
        self.aviso = ""  # mensagem de destaque (resultado do último clique)
        self._montar()

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id != self.dono.id:
            await responder(interaction, "Esse painel é de outra pessoa. Use `/daily` para abrir o seu.")
            return False
        return True

    def _botao(self, rotulo: str, aba: str, linha: int, primario: bool = False) -> None:
        b = discord.ui.Button(label=rotulo, row=linha, style=discord.ButtonStyle.primary if primario else (discord.ButtonStyle.success if aba == self.aba else discord.ButtonStyle.secondary))

        async def cb(interaction: discord.Interaction, aba=aba) -> None:
            if aba == "resgatar":
                await self.cog.resgatar(interaction, self)
            else:
                self.aba, self.pendente, self.aviso = aba, None, ""
                await self.cog.atualizar(interaction, self)

        b.callback = cb
        self.add_item(b)

    def _montar(self) -> None:
        self.clear_items()
        self.add_item(discord.ui.Button(label=TJ.BOTAO_AVENTURA, emoji=TJ.EMOJI_AVENTURA, style=discord.ButtonStyle.link, url=config.MC_SITE_URL.rstrip("/") + "/aventura/", row=0))
        self._botao("Resgatar Daily", "resgatar", 0, primario=True)
        self._botao("Minha Carteira", "carteira", 0)
        self._botao("Minhas Proteções", "protecoes", 0)
        self._botao("Conquistas", "conquistas", 1)
        self._botao("Loja", "loja", 1)
        self._botao("Histórico", "historico", 1)
        if self.aba == "loja":
            sel = discord.ui.Select(placeholder="Categoria da loja", row=2, options=[discord.SelectOption(label=nome, value=k, default=k == self.categoria) for k, nome in J.CATEGORIAS.items()])

            async def troca(interaction: discord.Interaction) -> None:
                self.categoria, self.pendente = sel.values[0], None
                await self.cog.atualizar(interaction, self)

            sel.callback = troca
            self.add_item(sel)
            itens = [i for i in J.ITENS.values() if i.tipo == self.categoria and i.preco > 0]
            if itens:
                sel2 = discord.ui.Select(placeholder="Escolha um item para ver e comprar", row=3, options=[
                    discord.SelectOption(label=f"{i.nome} · {i.preco} Shards", value=i.chave, description=i.descricao[:95]) for i in itens[:25]])

                async def escolhe(interaction: discord.Interaction) -> None:
                    self.pendente = sel2.values[0]
                    await self.cog.atualizar(interaction, self)

                sel2.callback = escolhe
                self.add_item(sel2)
            if self.pendente:
                ok = discord.ui.Button(label="Confirmar compra", style=discord.ButtonStyle.success, row=4)
                nao = discord.ui.Button(label="Cancelar", style=discord.ButtonStyle.secondary, row=4)

                async def confirma(interaction: discord.Interaction) -> None:
                    await self.cog.comprar(interaction, self)

                async def cancela(interaction: discord.Interaction) -> None:
                    self.pendente = None
                    await self.cog.atualizar(interaction, self)

                ok.callback, nao.callback = confirma, cancela
                self.add_item(ok)
                self.add_item(nao)


class Jornada(commands.Cog):
    jornada_admin = app_commands.Group(name="jornada-admin", description="(Equipe) Administrar a Jornada Vulpus.", guild_only=True)

    def __init__(self, bot: "Kiza") -> None:
        self.bot = bot

    # ------------------------------------------------------------------ montar o painel
    async def _dados(self, guild_id: int, user_id: int) -> dict[str, Any]:
        banco = self.bot.banco
        hoje = hoje_sp()
        cfg = await banco.jornada_config(guild_id)
        perfil = await banco.jornada_perfil(guild_id, user_id)
        desde = J.dia_str(hoje - timedelta(days=6))
        dias = await banco.jornada_dias(guild_id, user_id, desde)
        posse = await banco.jornada_posse(guild_id, user_id)
        return {"hoje": hoje, "cfg": cfg, "perfil": perfil, "dias": dias, "posse": posse, "conquistadas": await banco.jornada_conquistadas(guild_id, user_id),
                "aventura": await self._aventura(guild_id, user_id, hoje)}

    async def _aventura(self, guild_id: int, user_id: int, hoje: date) -> str:
        """O texto de destaque da Aventura no topo do painel: muda conforme o dia da pessoa."""
        try:
            banco = self.bot.banco
            cfg = await S.configuracao(self.bot, guild_id)
            if not cfg["ligado"]:
                return TJ.AVENTURA_FECHADA
            dia = hoje.isoformat()
            if await banco.aventura_ativa(guild_id, user_id) is not None:
                return TJ.AVENTURA_EM_ANDAMENTO
            usado = await banco.aventura_dia_usado(guild_id, user_id, dia)
            if await banco.aventura_daily_do_dia(guild_id, user_id, dia) is not None:
                return TJ.AVENTURA_FEITA.format(usado=usado, limite=cfg["limite_dia"])
            if await S.daily_resgatado_hoje(self.bot, guild_id, user_id):
                return TJ.AVENTURA_TREINO
            return TJ.AVENTURA_CONVITE.format(limite=cfg["limite_dia"])
        except Exception:
            log.exception("Erro ao montar o destaque da Aventura")
            return TJ.AVENTURA_CONVITE.format(limite=60)

    @staticmethod
    def _equipados(posse: dict[str, dict[str, Any]]) -> dict[str, str]:
        saida = {"titulo": "", "insignia": "", "tema": "padrao"}
        for chave, v in posse.items():
            it = J.ITENS.get(chave)
            if not it or not v["equipado"]:
                continue
            if it.tipo == "titulo":
                saida["titulo"] = it.nome.replace("Título: ", "")
            elif it.tipo in ("insignia", "sazonal"):
                saida["insignia"] = it.nome.replace("Insígnia ", "")
            elif it.tipo == "cosmetico":
                saida["tema"] = it.cor or "padrao"
        return saida

    async def _imagem(self, membro: discord.Member, d: dict[str, Any]) -> discord.File:
        p, eq = d["perfil"], self._equipados(d["posse"])
        proximo = J.proximo_marco(int(p["streak"]), d["cfg"]["conquistas"])
        png = await asyncio.to_thread(
            renderizar, nome=membro.display_name, sequencia=int(p["streak"]), recorde=int(p["recorde"]), shards=int(p["shards"]), protecoes=int(p["protecoes"]),
            max_protecoes=d["cfg"]["max_protecoes"], calendario=J.calendario(d["hoje"], d["dias"], 7), hoje=d["hoje"], proximo=proximo, titulo=eq["titulo"], insignia=eq["insignia"],
            tema=eq["tema"], resgatado_hoje=p["ultimo_dia"] == J.dia_str(d["hoje"]),
        )
        return discord.File(io.BytesIO(png), filename="jornada.png")

    def _embed(self, aba: str, d: dict[str, Any], membro: discord.Member, view: PainelView, historico: Any = None) -> discord.Embed:
        p, cfg = d["perfil"], d["cfg"]
        e = discord.Embed(title=TJ.TITULO, color=TJ.COR)
        if view.aviso:
            e.description = view.aviso
        if aba == "inicio":
            e.add_field(name=TJ.AVENTURA_TITULO, value=d["aventura"], inline=False)
            ultimo = p["ultimo_dia"]
            ja = ultimo == J.dia_str(d["hoje"])
            prox_dia = int(p["streak"]) + (0 if ja else 1)
            prox_shards = J.shards_do_dia(max(1, prox_dia), cfg["shards"])
            e.add_field(name="Sequência", value=f"**{p['streak']}** (recorde **{p['recorde']}**)", inline=True)
            e.add_field(name="Shards", value=f"**{p['shards']}**", inline=True)
            e.add_field(name="Proteções", value=f"**{p['protecoes']}/{cfg['max_protecoes']}**", inline=True)
            e.add_field(name="Último resgate", value=ultimo or "ainda não", inline=True)
            e.add_field(name="Próxima recompensa", value=("amanhã: " if ja else "hoje: ") + f"**{prox_shards} Shards**", inline=True)
            mar = J.proximo_marco(int(p["streak"]), cfg["conquistas"])
            e.add_field(name="Próximo marco", value=f"{mar[1]} (dia {mar[0]})" if mar else "todos conquistados", inline=True)
            e.set_image(url="attachment://jornada.png")
        elif aba == "carteira":
            e.add_field(name="Shards", value=f"**{p['shards']}**", inline=True)
            e.add_field(name="Selos de Proteção", value=f"**{p['protecoes']}/{cfg['max_protecoes']}**", inline=True)
            e.add_field(name="Dias resgatados", value=f"**{p['total_resgates']}**", inline=True)
            posse = [f"{J.ITENS[k].nome}{' (em uso)' if v['equipado'] else ''}" for k, v in d["posse"].items() if k in J.ITENS]
            e.add_field(name="Seus itens", value="\n".join(posse) or "Nada ainda. Veja a Loja.", inline=False)
            e.set_footer(text="Os Shards são só da Jornada: não se misturam com as Caudas. " + TJ.RODAPE)
        elif aba == "protecoes":
            e.description = (view.aviso + "\n\n" if view.aviso else "") + (
                f"Você tem **{p['protecoes']} de {cfg['max_protecoes']}** Selos de Proteção.\n\n"
                "**Como funcionam:** se você perder um ou mais dias, os Selos são usados **sozinhos** no seu próximo resgate e a sequência continua. "
                "Se não houver Selos para cobrir todos os dias perdidos, a sequência recomeça e **nenhum Selo é gasto**. Não dá para recuperar dias já perdidos depois.\n\n"
                f"**Onde ganhar:** o dia 7 de cada semana, as conquistas especiais, eventos ou a Loja ({J.ITENS['selo_protecao'].preco} Shards).")
        elif aba == "conquistas":
            linhas = []
            for dia in sorted(cfg["conquistas"]):
                c = cfg["conquistas"][dia]
                ganha = dia in d["conquistadas"]
                extra = f" +{c['shards']} Shards" + (f", +{c['protecoes']} Selo(s)" if c.get("protecoes") else "")
                linhas.append(f"**{dia} dias · {c['nome']}** ({'conquistada' if ganha else 'bloqueada'}){extra if ganha else ''}\n{c['texto'] if ganha else 'Continue a Jornada para desbloquear.'}")
            e.description = (view.aviso + "\n\n" if view.aviso else "") + "\n\n".join(linhas)
        elif aba == "loja":
            partes = [f"Seus Shards: **{p['shards']}**\n"]
            hoje = d["hoje"]
            for it in J.ITENS.values():
                if it.tipo != view.categoria or it.preco <= 0:
                    continue
                tem = it.chave in d["posse"] and not it.empilha
                estado = "já adquirido" if tem else ("indisponível agora" if not J.disponivel(it, hoje) else f"**{it.preco} Shards**")
                partes.append(f"**{it.nome}** — {estado}\n_{it.descricao}_")
            if len(partes) == 1:
                partes.append("Nada à venda nessa categoria por enquanto.")
            if view.pendente:
                it = J.ITENS[view.pendente]
                partes.append(f"\n**Confirmar:** comprar **{it.nome}** por **{it.preco} Shards**?")
            e.description = (view.aviso + "\n\n" if view.aviso else "") + "\n".join(partes)
            e.set_footer(text="A loja não vende vantagem em jogo: só proteção da sequência e itens de enfeite e prestígio.")
        elif aba == "historico":
            linhas = []
            for h in historico or []:
                s = f" ({h['shards']:+d} Shards)" if h["shards"] else ""
                linhas.append(f"`{datetime.fromtimestamp(h['criado_em'], TZ).strftime('%d/%m %H:%M')}` {h['texto']}{s}")
            e.description = (view.aviso + "\n\n" if view.aviso else "") + ("\n".join(linhas) or "Nada por aqui ainda. Use **Resgatar Daily** para começar.")
        e.set_author(name=membro.display_name, icon_url=membro.display_avatar.url if membro.display_avatar else None)
        if aba != "carteira":
            e.set_footer(text=e.footer.text or TJ.RODAPE)
        return e

    async def renderizar(self, view: PainelView) -> dict[str, Any]:
        guild, membro = view.dono.guild, view.dono
        d = await self._dados(guild.id, membro.id)
        historico = await self.bot.banco.jornada_historico(guild.id, membro.id, 12) if view.aba == "historico" else None
        view._montar()
        if view.aba == "carteira":
            await self._equipar_menu(view, d)
        emb = self._embed(view.aba, d, membro, view, historico)
        kwargs: dict[str, Any] = {"embed": emb, "view": view}
        if view.aba == "inicio":
            kwargs["attachments"] = [await self._imagem(membro, d)]
        else:
            kwargs["attachments"] = []
        return kwargs

    async def _equipar_menu(self, view: PainelView, d: dict[str, Any]) -> None:
        tem = [(k, J.ITENS[k]) for k, v in d["posse"].items() if k in J.ITENS and J.ITENS[k].tipo in ("titulo", "insignia", "cosmetico", "sazonal")]
        if not tem:
            return
        opcoes = [discord.SelectOption(label=("Tirar: " if d["posse"][k]["equipado"] else "Usar: ") + it.nome[:80], value=k, description=it.descricao[:90]) for k, it in tem[:25]]
        sel = discord.ui.Select(placeholder="Usar ou tirar um título, insígnia ou tema", row=2, options=opcoes)

        async def cb(interaction: discord.Interaction) -> None:
            chave = sel.values[0]
            equipado = d["posse"][chave]["equipado"]
            ok = await self.bot.banco.jornada_equipar(view.dono.guild.id, view.dono.id, chave, not equipado)
            view.aviso = ("Tirado: " if equipado else "Agora em uso: ") + J.ITENS[chave].nome if ok else "Não consegui mexer nesse item."
            await self.atualizar(interaction, view)

        sel.callback = cb
        view.add_item(sel)

    async def atualizar(self, interaction: discord.Interaction, view: PainelView) -> None:
        try:
            kw = await self.renderizar(view)
            await interaction.response.edit_message(**kw)
        except discord.InteractionResponded:
            await interaction.edit_original_response(**await self.renderizar(view))
        except Exception:
            log.exception("Erro ao atualizar o painel da Jornada")
            await responder(interaction, "Tropecei aqui. Tente `/daily` de novo.")

    # ------------------------------------------------------------------ ações
    async def abrir(self, interaction: discord.Interaction) -> None:
        membro = interaction.user
        if interaction.guild is None or not isinstance(membro, discord.Member):
            await responder(interaction, TJ.SEM_KIZA)
            return
        view = PainelView(self, membro)
        await interaction.response.defer(ephemeral=True)
        kw = await self.renderizar(view)
        await interaction.followup.send(ephemeral=True, embed=kw["embed"], view=view, files=kw["attachments"])

    async def resgatar(self, interaction: discord.Interaction, view: PainelView) -> None:
        membro, guild = view.dono, view.dono.guild
        banco = self.bot.banco
        view.aba, view.pendente = "inicio", None
        ativa = await banco.aventura_ativa(guild.id, membro.id)
        if ativa is not None and ativa["modo"] == "daily":  # o Daily de hoje já foi escolhido no modo Aventura: ele é pago no fim da partida, nunca em dobro
            view.aviso = TJ.AVENTURA_ATIVA
            await self.atualizar(interaction, view)
            return
        r = await banco.jornada_resgatar(guild.id, membro.id, hoje_sp())
        partes: list[str] = []
        if r is None:
            partes.append(TJ.DAILY_JA)
        else:
            partes.append(TJ.texto_daily(r))
            for dia in r["conquistas"]:
                c = (await banco.jornada_config(guild.id))["conquistas"][dia]
                rec = f"+{c['shards']} Shards" + (f", +{c['protecoes']} Selo(s)" if c.get("protecoes") else "") + (", item exclusivo" if c.get("item") else "")
                partes.append(TJ.CONQUISTA.format(nome=c["nome"], texto=c["texto"], recompensa=rec))
        # as Caudas continuam funcionando como sempre: o mesmo resgate de antes, na própria transação
        economia = self.bot.get_cog("Economia")
        if economia is not None and hasattr(economia, "resgatar_caudas"):
            try:
                caudas = await economia.resgatar_caudas(guild, membro)
                if caudas:
                    partes.append(caudas)
            except Exception:
                log.exception("Erro no daily de Caudas dentro da Jornada")
        view.aviso = "\n\n".join(partes)
        await self.atualizar(interaction, view)

    async def comprar(self, interaction: discord.Interaction, view: PainelView) -> None:
        chave = view.pendente
        view.pendente = None
        if not chave:
            return await self.atualizar(interaction, view)
        ok, motivo, dados = await self.bot.banco.jornada_comprar(view.dono.guild.id, view.dono.id, chave, hoje_sp())
        if ok:
            view.aviso = TJ.COMPRA_OK.format(item=dados["item"], shards=dados["shards"])
        else:
            view.aviso = {"saldo": TJ.COMPRA_SALDO.format(faltam=dados.get("faltam", 0)), "ja_tem": TJ.COMPRA_JA_TEM, "limite": TJ.COMPRA_LIMITE.format(max=dados.get("max", 0)),
                          "indisponivel": TJ.COMPRA_INDISPONIVEL, "item": TJ.COMPRA_ITEM}.get(motivo, TJ.COMPRA_ITEM)
        await self.atualizar(interaction, view)

    # ------------------------------------------------------------------ administração (cada ação: auditoria geral + histórico da pessoa)
    async def _auditar(self, interaction: discord.Interaction, acao: str, alvo: Optional[discord.Member], depois: str, motivo: str = "") -> None:
        await self.bot.banco.auditar(
            interaction.guild.id, ator_tipo="discord", ator_id=interaction.user.id, ator_nome=str(interaction.user), acao=f"jornada_{acao}",
            alvo_tipo="membro" if alvo else "servidor", alvo_id=alvo.id if alvo else "", alvo_nome=str(alvo) if alvo else "", depois=depois, motivo=motivo,
        )

    @jornada_admin.command(name="consultar", description="Mostra a Jornada de uma pessoa.")
    @exigir_permissao(PERMISSAO)
    async def adm_consultar(self, interaction: discord.Interaction, membro: discord.Member) -> None:
        await interaction.response.defer(ephemeral=True)
        d = await self._dados(interaction.guild.id, membro.id)
        p = d["perfil"]
        await responder(interaction, f"**{membro.display_name}**: sequência **{p['streak']}** (recorde {p['recorde']}), **{p['shards']} Shards**, **{p['protecoes']}/{d['cfg']['max_protecoes']}** Selos, "
                                     f"último resgate: {p['ultimo_dia'] or 'nunca'}, {len(d['conquistadas'])} conquista(s), {len(d['posse'])} item(ns).")

    @jornada_admin.command(name="shards", description="Soma ou tira Shards de uma pessoa (use valor negativo para tirar).")
    @exigir_permissao(PERMISSAO)
    async def adm_shards(self, interaction: discord.Interaction, membro: discord.Member, valor: app_commands.Range[int, -1000000, 1000000], motivo: Optional[str] = None) -> None:
        await interaction.response.defer(ephemeral=True)
        r = await self.bot.banco.jornada_admin_shards(interaction.guild.id, membro.id, int(valor), interaction.user.id, motivo or "")
        await self._auditar(interaction, "shards", membro, f"{r['aplicado']:+d} -> {r['shards']}", motivo or "")
        await responder(interaction, f"{membro.display_name}: {r['aplicado']:+d} Shards (saldo **{r['shards']}**).")

    @jornada_admin.command(name="protecoes", description="Soma ou tira Selos de Proteção (valor negativo tira; respeita o limite).")
    @exigir_permissao(PERMISSAO)
    async def adm_protecoes(self, interaction: discord.Interaction, membro: discord.Member, valor: app_commands.Range[int, -10, 10], motivo: Optional[str] = None) -> None:
        await interaction.response.defer(ephemeral=True)
        r = await self.bot.banco.jornada_admin_protecoes(interaction.guild.id, membro.id, int(valor), interaction.user.id, motivo or "")
        await self._auditar(interaction, "protecoes", membro, f"{r['aplicado']:+d} -> {r['protecoes']}", motivo or "")
        await responder(interaction, f"{membro.display_name}: {r['aplicado']:+d} Selo(s) (agora **{r['protecoes']}**).")

    @jornada_admin.command(name="resetar", description="Apaga TODA a Jornada de uma pessoa (sequência, Shards, itens, histórico).")
    @exigir_permissao(PERMISSAO)
    async def adm_resetar(self, interaction: discord.Interaction, membro: discord.Member, confirmar: bool = False) -> None:
        await interaction.response.defer(ephemeral=True)
        if not confirmar:
            await responder(interaction, f"Isso apaga TUDO de {membro.display_name} na Jornada. Rode de novo com `confirmar: True` se tem certeza.")
            return
        await self.bot.banco.jornada_admin_resetar(interaction.guild.id, membro.id, interaction.user.id)
        await self._auditar(interaction, "resetar", membro, "tudo apagado")
        await responder(interaction, f"A Jornada de {membro.display_name} foi reiniciada.")

    @jornada_admin.command(name="recompensa", description="Muda os Shards de um dia do ciclo semanal (1 a 7).")
    @exigir_permissao(PERMISSAO)
    async def adm_recompensa(self, interaction: discord.Interaction, dia: app_commands.Range[int, 1, 7], shards: app_commands.Range[int, 0, 100000]) -> None:
        await interaction.response.defer(ephemeral=True)
        await self.bot.banco.jornada_definir_shards_do_dia(interaction.guild.id, int(dia), int(shards))
        await self._auditar(interaction, "recompensa", None, f"dia {dia} = {shards}")
        await responder(interaction, f"O dia {dia} do ciclo agora paga **{shards} Shards**.")

    @jornada_admin.command(name="estatisticas", description="Números gerais da Jornada neste servidor.")
    @exigir_permissao(PERMISSAO)
    async def adm_estatisticas(self, interaction: discord.Interaction) -> None:
        await interaction.response.defer(ephemeral=True)
        s = await self.bot.banco.jornada_estatisticas(interaction.guild.id, hoje_sp())
        await responder(interaction, f"**Jornada:** {s['pessoas']} pessoa(s), {s['ativos_hoje']} com a chama viva hoje, maior sequência atual {s['maior_atual']}, recorde {s['recorde']}, "
                                     f"{s['resgates']} resgates, {s['shards']} Shards em circulação, {s['compras']} compras ({s['shards_gastos']} Shards gastos), {s['protecoes']} Selos guardados.")

    @jornada_admin.command(name="historico", description="Últimos eventos da Jornada de uma pessoa.")
    @exigir_permissao(PERMISSAO)
    async def adm_historico(self, interaction: discord.Interaction, membro: discord.Member) -> None:
        await interaction.response.defer(ephemeral=True)
        linhas = await self.bot.banco.jornada_historico(interaction.guild.id, membro.id, 15)
        txt = "\n".join(f"`{datetime.fromtimestamp(h['criado_em'], TZ).strftime('%d/%m %H:%M')}` [{h['tipo']}] {h['texto']}" + (f" ({h['shards']:+d})" if h["shards"] else "") for h in linhas)
        await responder(interaction, f"**{membro.display_name}**\n{txt or 'Sem histórico.'}"[:1900])


async def setup(bot: "Kiza") -> None:
    await bot.add_cog(Jornada(bot))
