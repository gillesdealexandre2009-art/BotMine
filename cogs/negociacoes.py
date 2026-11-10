"""#negociações: fórum onde todos veem anúncios de venda, compra e troca (em Caudas ou em troca de algo).

A Kiza só organiza a vitrine: valida o anúncio (dica, nunca apaga), limita quantos cada pessoa mantém abertos, dá o botão "Fechar negócio" e
arquiva o que ficou parado. NÃO guarda Caudas nem itens (o trato é no jogo: Leilão, Loja ou troca direta). Convites, golpes e @everyone
continuam por conta do automod, que já olha todas as mensagens, inclusive as dos tópicos.
"""
from __future__ import annotations

import asyncio
import logging
from typing import TYPE_CHECKING, Optional

import discord
from discord import app_commands
from discord.ext import commands, tasks

import config
import utils.negociacoes as regras
from utils.equipe_layout import cargos_que_veem
from utils.helpers import agora_ts, embed, formatar_moeda, publicar_ou_editar_forum, responder
from utils.permissoes import exigir_nivel, ids_header, nivel_do_membro

if TYPE_CHECKING:  # pragma: no cover
    from main import Kiza

log = logging.getLogger("kiza.negociacoes")
CHAVE_CANAL = "canal_negociacoes"
CHAVE_REGRAS = "negociacoes_regras"
AUTO_ARQUIVO_MIN = 10080  # 7 dias: o Discord só arquiva o post do fórum depois disto (o padrão dele é bem menor)
PAGINA_JOB = 100


async def _pausa(segundos: float) -> None:
    """Pausa entre chamadas ao Discord (um ponto só, para os testes não esperarem de verdade)."""
    await asyncio.sleep(segundos)
TOPICO = "Anuncie o que vende, quer comprar ou quer trocar. Escolha a etiqueta, diga o preço em Caudas ou o que aceita em troca. Leia o post fixado."


# ---------------------------------------------------------------- botão persistente
class BotaoFechar(discord.ui.DynamicItem[discord.ui.Button], template=r"negociacao:fechar:(?P<id>\d+)"):
    def __init__(self, thread_id: int) -> None:
        super().__init__(discord.ui.Button(label="Fechar negócio", emoji="🔒", style=discord.ButtonStyle.secondary, custom_id=regras.id_do_botao(thread_id)))
        self.thread_id = thread_id

    @classmethod
    async def from_custom_id(cls, interaction: discord.Interaction, item: discord.ui.Button, match, /):  # type: ignore[override]
        return cls(int(match["id"]))

    async def callback(self, interaction: discord.Interaction) -> None:
        cog = interaction.client.get_cog("Negociacoes")
        if cog is None:
            await responder(interaction, "⚠️ O módulo de negociações está desligado.")
            return
        await cog.fechar(interaction, self.thread_id)  # type: ignore[attr-defined]


def view_fechar(thread_id: int) -> discord.ui.View:
    view = discord.ui.View(timeout=None)
    view.add_item(BotaoFechar(thread_id))
    return view


# ---------------------------------------------------------------- cog
class Negociacoes(commands.Cog):
    def __init__(self, bot: "Kiza") -> None:
        self.bot = bot

    async def cog_load(self) -> None:
        self.bot.add_dynamic_items(BotaoFechar)
        self.arquivar_parados.start()

    async def cog_unload(self) -> None:
        self.arquivar_parados.cancel()
        self.bot.remove_dynamic_items(BotaoFechar)

    # ------------------------------------------------------------ utilidades
    async def _forum_id(self, guild: discord.Guild) -> Optional[int]:
        return await self.bot.banco.get_config_int(guild.id, CHAVE_CANAL)

    @staticmethod
    def _tag_fechado(forum: Optional[discord.ForumChannel]) -> Optional[discord.ForumTag]:
        if forum is None:
            return None
        return next((t for t in forum.available_tags if t.name.lower() == regras.TAG_FECHADO[0].lower()), None)

    async def _texto_inicial(self, thread: discord.Thread) -> str:
        """Primeira mensagem do tópico (pode demorar um instante para existir)."""
        for _ in range(4):
            msg = thread.starter_message
            if msg is None:
                try:
                    msg = await thread.fetch_message(thread.id)
                except discord.HTTPException:
                    msg = None
            if msg is not None:
                return msg.content or ""
            await _pausa(1)
        return ""

    async def _trancar(self, thread: discord.Thread, *, trancar: bool, motivo: str, aviso=None) -> bool:
        """Põe a etiqueta Fechado (se existir), tranca (opcional), manda o `aviso` (corrotina opcional) e só então arquiva. Nunca apaga nada.
        Devolve se a etiqueta/trava foram aplicadas. Thread já arquivada não aceita edição: desarquiva antes. O aviso vem ANTES de arquivar
        porque mandar mensagem num post arquivado o reabre."""
        tag = self._tag_fechado(thread.parent if isinstance(thread.parent, discord.ForumChannel) else None)
        tags = list(thread.applied_tags)
        if tag is not None and tag not in tags and len(tags) < 5:
            tags.append(tag)
        try:
            if getattr(thread, "archived", False):
                await thread.edit(archived=False, reason=motivo[:200])
            await thread.edit(applied_tags=tags, locked=trancar, reason=motivo[:200])
        except discord.HTTPException:
            log.warning("Não consegui trancar o anúncio %s", thread.id, exc_info=True)
            return False
        if aviso is not None:
            try:
                await aviso()
            except discord.HTTPException:
                log.warning("Não consegui avisar no anúncio %s", thread.id, exc_info=True)
        try:
            await thread.edit(archived=True, reason=motivo[:200])
        except discord.HTTPException:
            log.warning("Anúncio %s ficou trancado, mas não arquivou (o Discord arquiva sozinho)", thread.id, exc_info=True)
        return True

    # ------------------------------------------------------------ anúncio novo
    @commands.Cog.listener()
    async def on_thread_create(self, thread: discord.Thread) -> None:
        guild = thread.guild
        forum_id = await self._forum_id(guild)
        if not forum_id or thread.parent_id != forum_id or thread.owner_id == (self.bot.user.id if self.bot.user else 0):
            return
        banco = self.bot.banco
        if thread.id == await banco.get_config_int(guild.id, f"msg_{CHAVE_REGRAS}"):
            return
        autor_id = int(thread.owner_id or 0)
        membro = guild.get_member(autor_id)
        staff = membro is not None and await nivel_do_membro(self.bot, membro) >= config.NIVEL_STAFF
        tipo: Optional[str] = next((t for t in (regras.tipo_da_tag(tag.name) for tag in thread.applied_tags) if t), None)

        # conferir o limite e registrar são UMA transação: dois anúncios ao mesmo tempo não passam juntos (a staff não tem limite)
        aviso, criou = await banco.neg_tentar_registrar(
            thread.id, guild.id, autor_id, tipo or "", thread.name, None if staff else (lambda abertos, ultimo: regras.checar_limite(abertos, ultimo, agora_ts()))
        )
        if not criou:
            return
        if aviso:
            async def avisar() -> None:
                await thread.send(f"<@{autor_id}> ⛔ {aviso}\nEste anúncio foi trancado. Nada foi apagado.", allowed_mentions=discord.AllowedMentions(users=[discord.Object(id=autor_id)]))

            await self._trancar(thread, trancar=True, motivo="Limite de anúncios", aviso=avisar)
            return
        analise = regras.analisar_anuncio(tipo, thread.name, await self._texto_inicial(thread))
        linhas = []
        if analise.valores:
            linhas.append("💰 **Preço entendido:** " + ", ".join(formatar_moeda(v) for v in analise.valores[:3]))
        if analise.dicas:
            linhas.append("💡 **Dicas para o seu anúncio:**\n" + "\n".join(f"• {d}" for d in analise.dicas))
        linhas.append("O negócio é feito **no jogo** (Leilão, Loja ou troca direta). Nunca pague antes. Quando terminar, feche com o botão.")
        try:
            await thread.send(
                content=f"<@{autor_id}>",
                embed=embed("📢 Anúncio registrado", "\n\n".join(linhas), config.COR_INFO if not analise.dicas else config.COR_AVISO),
                view=view_fechar(thread.id),
                allowed_mentions=discord.AllowedMentions(users=[discord.Object(id=autor_id)]),
            )
        except discord.HTTPException:
            log.warning("Não consegui responder ao anúncio %s", thread.id, exc_info=True)

    @commands.Cog.listener()
    async def on_raw_thread_delete(self, payload: discord.RawThreadDeleteEvent) -> None:
        await self.bot.banco.neg_encerrar(payload.thread_id, "removido")

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message) -> None:
        """Alguém escreveu num anúncio que a rotina arquivou ("mande uma mensagem para reabrir"): ele volta a contar nos abertos da pessoa,
        mas só se ela ainda couber no limite. Mensagem de bot nunca reabre (a própria rotina manda um aviso ao arquivar)."""
        thread = message.channel
        if getattr(message.author, "bot", False) or not isinstance(thread, discord.Thread) or message.guild is None:
            return
        banco = self.bot.banco
        linha = await banco.neg_obter(thread.id)
        if linha is None or linha["estado"] != "arquivado":
            return
        membro = message.guild.get_member(int(linha["autor_id"]))
        staff = membro is not None and await nivel_do_membro(self.bot, membro) >= config.NIVEL_STAFF
        resultado = await banco.neg_reabrir(thread.id, 0 if staff else regras.MAX_ABERTOS)
        if resultado == "limite":
            async def avisar() -> None:
                await thread.send(
                    f"<@{linha['autor_id']}> ⛔ Você já tem {regras.MAX_ABERTOS} anúncios abertos (o limite). Feche um negócio concluído e depois reabra este.",
                    allowed_mentions=discord.AllowedMentions(users=[discord.Object(id=int(linha["autor_id"]))]),
                )

            await self._trancar(thread, trancar=False, motivo="Limite de anúncios ao reabrir", aviso=avisar)

    # ------------------------------------------------------------ fechar negócio
    async def fechar(self, interaction: discord.Interaction, thread_id: int) -> None:
        banco = self.bot.banco
        linha = await banco.neg_obter(thread_id)
        if linha is None:
            await responder(interaction, "⚠️ Este anúncio não está registrado.")
            return
        if linha["estado"] != "aberto":
            await responder(interaction, "ℹ️ Este negócio já foi fechado.")
            return
        eh_autor = interaction.user.id == linha["autor_id"]
        if not eh_autor and not (isinstance(interaction.user, discord.Member) and await nivel_do_membro(self.bot, interaction.user) >= config.NIVEL_STAFF):
            await responder(interaction, "⛔ Só quem anunciou (ou a staff) pode fechar este negócio.")
            return
        thread = interaction.channel if isinstance(interaction.channel, discord.Thread) and interaction.channel.id == thread_id else None
        if thread is None and interaction.guild is not None:
            thread = interaction.guild.get_thread(thread_id)
        if thread is None:
            await responder(interaction, "⚠️ Não encontrei o tópico.")
            return
        if not await banco.neg_encerrar(thread_id, "fechado", interaction.user.id):
            await responder(interaction, "ℹ️ Outra pessoa fechou primeiro.")  # dois cliques ao mesmo tempo: só um vence
            return
        await interaction.response.defer(ephemeral=True)
        quem = "o próprio anunciante" if eh_autor else f"a staff ({interaction.user.mention})"

        async def avisar() -> None:
            await thread.send(embed=embed("🔒 Negócio fechado", f"Fechado por {quem}. Obrigada por negociar na toca!", config.COR_OK), allowed_mentions=discord.AllowedMentions.none())

        if not await self._trancar(thread, trancar=True, motivo=f"Negócio fechado por {interaction.user}", aviso=avisar):
            await banco.neg_desfazer_encerramento(thread_id, "fechado")  # o banco não afirma o que o Discord não fez
            await interaction.followup.send("⚠️ Não consegui trancar o tópico (faltam permissões do bot ou o Discord recusou). O anúncio continua aberto; chame a staff.", ephemeral=True)
            return
        await interaction.followup.send("✅ Negócio fechado.", ephemeral=True)

    # ------------------------------------------------------------ arquivar parados
    @tasks.loop(hours=6)
    async def arquivar_parados(self) -> None:
        """Arquiva anúncios sem mensagem há DIAS_PARADO dias. Poucas consultas: só olha os registros antigos e espaça as chamadas."""
        agora = agora_ts()
        corte = agora - regras.DIAS_PARADO * regras.DIA
        for guild in self.bot.guilds:
            try:
                ultimo_id = 0
                while True:  # páginas por thread_id: chega aos parados mesmo que muitos antigos e movimentados ocupem a frente da fila
                    pagina = await self.bot.banco.neg_antigos(guild.id, corte, ultimo_id, PAGINA_JOB)
                    if not pagina:
                        break
                    for linha in pagina:
                        ultimo_id = int(linha["thread_id"])
                        try:
                            await self._arquivar_se_parado(guild, linha, agora)
                        except Exception:  # um tópico com problema não derruba os outros nem o loop
                            log.exception("Erro ao conferir o anúncio %s (a próxima volta tenta de novo)", linha["thread_id"])
                    if len(pagina) < PAGINA_JOB:
                        break
            except Exception:
                log.exception("Erro ao arquivar anúncios parados de %s", guild.id)

    async def _arquivar_se_parado(self, guild: discord.Guild, linha, agora: int) -> None:
        banco = self.bot.banco
        try:
            thread = guild.get_thread(linha["thread_id"]) or await guild.fetch_channel(linha["thread_id"])
        except discord.NotFound:
            await banco.neg_encerrar(linha["thread_id"], "removido")
            return
        except discord.HTTPException:
            return
        if not isinstance(thread, discord.Thread):
            return
        ultima = discord.utils.snowflake_time(thread.last_message_id).timestamp() if thread.last_message_id else (thread.created_at.timestamp() if thread.created_at else agora)
        if not regras.esta_parado(int(ultima), agora) or not await banco.neg_encerrar(thread.id, "arquivado"):
            return

        async def avisar() -> None:
            await thread.send(embed=embed("🗃️ Anúncio arquivado", f"Sem novidades há {regras.DIAS_PARADO} dias. Se ainda vale, é só mandar uma mensagem aqui para reabrir.", config.COR_AVISO))

        if not await self._trancar(thread, trancar=False, motivo="Anúncio parado", aviso=avisar):
            await banco.neg_desfazer_encerramento(thread.id, "arquivado")  # não deu certo no Discord: tenta de novo na próxima volta
        await _pausa(1)

    @arquivar_parados.error
    async def _erro_arquivar(self, erro: BaseException) -> None:
        """Erro que escapou do corpo da rotina: registra e a recoloca no ar depois de um minuto (o loop do discord.py não volta sozinho)."""
        log.error("A rotina de arquivar anúncios parados parou: %r", erro, exc_info=erro)
        asyncio.get_running_loop().create_task(self._reiniciar_arquivador())

    async def _reiniciar_arquivador(self) -> None:
        await _pausa(60)
        if not self.arquivar_parados.is_running():
            self.arquivar_parados.start()

    @arquivar_parados.before_loop
    async def _antes_de_arquivar(self) -> None:
        await self.bot.wait_until_ready()

    # ------------------------------------------------------------ criar o canal
    async def _overwrites(self, guild: discord.Guild) -> dict:
        """Todos os membros veem e participam; só a Kiza e a staff gerenciam. Sem cargo Membro configurado, vale o @everyone.
        Em fórum, quem CRIA o post precisa de SEND_MESSAGES (create_public_threads não vale); responder dentro do post é SEND_MESSAGES_IN_THREADS."""
        banco = self.bot.banco
        membro_id = await banco.get_config_int(guild.id, "cargo_membro")
        cargo_membro = guild.get_role(membro_id) if membro_id else None
        participa = discord.PermissionOverwrite(
            view_channel=True, read_message_history=True, send_messages=True, create_public_threads=True, send_messages_in_threads=True,
            add_reactions=True, attach_files=True, embed_links=True, mention_everyone=False, create_private_threads=False,
        )
        ow: dict = {}
        if cargo_membro is not None:
            ow[guild.default_role] = discord.PermissionOverwrite(view_channel=False)
            ow[cargo_membro] = participa
        else:
            ow[guild.default_role] = participa
        header_staff, header_helper = await ids_header(self.bot, guild.id)
        for rid in cargos_que_veem(config.NIVEL_STAFF, await banco.cargos_por_nivel(guild.id), header_staff, header_helper):
            cargo = guild.get_role(rid)
            if cargo is not None:
                ow[cargo] = discord.PermissionOverwrite(view_channel=True, read_message_history=True, manage_threads=True, manage_messages=True, send_messages=True, send_messages_in_threads=True, create_public_threads=True)
        if guild.me is not None:
            ow[guild.me] = discord.PermissionOverwrite(view_channel=True, send_messages=True, send_messages_in_threads=True, create_public_threads=True, manage_threads=True, manage_channels=True, embed_links=True)
        return ow

    @staticmethod
    def _tags_necessarias(existentes: list[discord.ForumTag]) -> list[discord.ForumTag]:
        """As tags que já existem (com id) mais as que faltam (Venda, Compra, Troca e Fechado)."""
        nomes = {t.name.lower() for t in existentes}
        novas = [discord.ForumTag(name=nome, emoji=emoji) for nome, emoji in (*regras.TIPOS.values(), regras.TAG_FECHADO) if nome.lower() not in nomes]
        return [*existentes, *novas]

    async def preparar_forum(self, guild: discord.Guild) -> tuple[discord.ForumChannel, bool]:
        """Cria o fórum se faltar (ou ajusta o que já está configurado), com as etiquetas, a regra de etiqueta obrigatória e o post fixado.
        Devolve (fórum, se foi criado agora). Um fórum que já existe NÃO tem as permissões mexidas."""
        banco = self.bot.banco
        fid = await self._forum_id(guild)
        forum = guild.get_channel(fid) if fid else None
        if fid and forum is not None and not isinstance(forum, discord.ForumChannel):
            raise ValueError("O canal configurado em 'negociações' não é um fórum. Escolha um fórum no /setup ou apague a configuração.")
        criado = False
        if not isinstance(forum, discord.ForumChannel):
            if "COMMUNITY" not in getattr(guild, "features", ()):
                raise ValueError("Este servidor não tem o modo **Comunidade** ligado, e o Discord só cria fórum em servidor de Comunidade (Configurações do servidor → Ativar Comunidade). Ligue e rode o comando de novo.")
            forum = await guild.create_forum(
                "negociações", topic=TOPICO, overwrites=await self._overwrites(guild), default_layout=discord.ForumLayoutType.list_view,
                default_sort_order=discord.ForumOrderType.latest_activity, available_tags=self._tags_necessarias([]), default_auto_archive_duration=AUTO_ARQUIVO_MIN, reason="Canal de negociações",
            )
            await banco.set_config(guild.id, CHAVE_CANAL, str(forum.id))
            criado = True
        else:
            await forum.edit(available_tags=self._tags_necessarias(list(forum.available_tags)), reason="Etiquetas de negociações")
        # o post fixado é criado SEM etiqueta, então a etiqueta obrigatória só vale depois dele
        if forum.flags.require_tag:
            await forum.edit(require_tag=False)
        regras_embed = embed(regras.REGRAS_TITULO, regras.REGRAS_TEXTO, config.COR_PRINCIPAL)
        await publicar_ou_editar_forum(self.bot, guild, forum, CHAVE_REGRAS, regras.REGRAS_TITULO, embeds=[regras_embed])
        await forum.edit(require_tag=True, reason="Etiqueta obrigatória em negociações")
        return forum, criado

    negociacoes = app_commands.Group(name="negociacoes", description="Canal de negociações (anúncios de venda, compra e troca).", guild_only=True)

    @negociacoes.command(name="criar-canal", description="(Admin) Cria ou ajusta o fórum #negociações e publica as regras.")
    @exigir_nivel(config.NIVEL_ADMIN)
    async def cmd_criar(self, interaction: discord.Interaction) -> None:
        guild = interaction.guild
        assert guild is not None
        await interaction.response.defer(ephemeral=True)
        try:
            forum, criado = await self.preparar_forum(guild)
        except ValueError as erro:
            await interaction.followup.send(f"⚠️ {erro}", ephemeral=True)
            return
        except discord.Forbidden:
            await interaction.followup.send("⛔ Faltam permissões ao bot (Gerenciar Canais e Gerenciar Tópicos).", ephemeral=True)
            return
        except discord.HTTPException:
            log.exception("Falha ao preparar o fórum de negociações")
            await interaction.followup.send("⚠️ O Discord recusou a configuração do fórum. Veja os logs do bot.", ephemeral=True)
            return
        await self.bot.banco.auditar(
            guild.id, ator_tipo="discord", ator_id=interaction.user.id, ator_nome=str(interaction.user), acao="negociacoes_canal", alvo_tipo="canal", alvo_id=forum.id, alvo_nome=forum.name,
            depois="criado" if criado else "ajustado", motivo="Fórum de negociações",
        )
        quando = "criado" if criado else "ajustado (as permissões que já existiam não foram mexidas)"
        await interaction.followup.send(f"✅ Fórum {forum.mention} {quando}. Etiquetas: Venda, Compra, Troca e Fechado; regras publicadas e fixadas.", ephemeral=True)


async def setup(bot: "Kiza") -> None:
    await bot.add_cog(Negociacoes(bot))
