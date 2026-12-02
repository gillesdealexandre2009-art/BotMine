"""Kiza — bot do servidor VULPUS.

Uso: python main.py   (variáveis: DISCORD_TOKEN e DATABASE_PATH; veja .env.example)
"""
from __future__ import annotations

import logging
import math
import sys

import discord
from discord import app_commands
from discord.ext import commands

import config
import textos
import textos_divulgacao
import textos_parcerias
from database import Banco
from utils import servidores
from utils.helpers import enviar_log, registrar_erro, responder
from utils.permissoes import NaoConfigurado, NaoEMembro, SemPermissao, SoAprovador

log = logging.getLogger("kiza")


class ServidorNaoPermitido(app_commands.CheckFailure):
    """Comando usado num servidor onde a Kiza não age (fora da casa, só os comandos de parceria valem)."""


class KizaTree(app_commands.CommandTree):
    """Árvore de comandos com tratamento global de erros, na voz da Kiza."""

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        # Fora da casa, só /parceria vincular e os comandos de parceria que cabem a um parceiro. O resto nem executa.
        nome = interaction.command.qualified_name if interaction.command else ""
        if not servidores.comando_permitido(interaction.guild_id, nome):
            raise ServidorNaoPermitido()
        return True

    async def on_error(self, interaction: discord.Interaction, error: app_commands.AppCommandError) -> None:
        original = getattr(error, "original", error)
        if isinstance(error, SemPermissao):
            texto = textos.SEM_PERMISSAO.format(nivel=config.NOMES_NIVEL[error.nivel])
        elif isinstance(error, NaoEMembro):
            texto = textos.NAO_E_MEMBRO
        elif isinstance(error, NaoConfigurado):
            texto = textos.NAO_CONFIGURADO
        elif isinstance(error, ServidorNaoPermitido):
            texto = textos_parcerias.SERVIDOR_NAO_PERMITIDO
        elif isinstance(error, SoAprovador):
            texto = textos_divulgacao.SO_APROVADOR
        elif isinstance(error, app_commands.CommandOnCooldown):
            texto = textos.COOLDOWN.format(seg=math.ceil(error.retry_after))
        elif isinstance(error, app_commands.NoPrivateMessage):
            texto = textos.SO_SERVIDOR
        elif isinstance(error, app_commands.BotMissingPermissions):
            texto = textos.SEM_PERMISSAO_BOT
        elif isinstance(error, app_commands.CommandNotFound):
            texto = textos.COMANDO_DESATUALIZADO
        elif isinstance(error, app_commands.CheckFailure):
            texto = textos.CHECK_FALHOU
        elif isinstance(original, discord.Forbidden):
            texto = textos.SEM_PERMISSAO_BOT
        else:
            codigo = registrar_erro(original)
            texto = textos.ERRO_GENERICO.format(codigo=codigo)
        await responder(interaction, texto)


class Kiza(commands.Bot):
    def __init__(self) -> None:
        intents = discord.Intents.default()
        intents.members = True  # privilegiada: ative no Developer Portal
        intents.message_content = True  # privilegiada: ative no Developer Portal
        super().__init__(
            command_prefix=commands.when_mentioned,
            intents=intents,
            tree_cls=KizaTree,
            help_command=None,
            # everyone e cargos NUNCA são mencionados por padrão; quem precisa pingar cargo pede explicitamente.
            allowed_mentions=discord.AllowedMentions(everyone=False, roles=False, users=True, replied_user=False),
            activity=discord.Activity(type=discord.ActivityType.watching, name="a toca do VULPUS 🦊"),
        )
        self.banco = Banco(config.DATABASE_PATH)
        self.iniciou_em = discord.utils.utcnow()
        # Falhas da inicialização (módulo que não carregou, comandos que não sincronizaram): ninguém olha o log do Railway o tempo todo, então a Kiza
        # avisa a administração quando fica online e mostra em /seguranca auditoria enquanto durar. Cada item: (chave, titulo, explicacao, sugestao).
        self.problemas_de_inicio: list[tuple[str, str, str, str]] = []

    @property
    def guilds(self) -> list[discord.Guild]:  # type: ignore[override]
        """SÓ os servidores permitidos (a casa): é por aqui que passam todos os loops dos cogs. Para ver todos use `todas_guilds`."""
        return [g for g in self._connection.guilds if servidores.servidor_permitido(g.id)]

    @property
    def todas_guilds(self) -> list[discord.Guild]:
        return list(self._connection.guilds)

    def dispatch(self, event_name: str, /, *args, **kwargs) -> None:  # type: ignore[override]
        """Evento de servidor que não é da casa não chega a nenhum listener (XP, automod, IA, logs...). Só entrada/saída do bot passam."""
        if not servidores.evento_permitido(event_name, args):
            self._rotear_modulos_de_parceiro(event_name, args)
            return
        super().dispatch(event_name, *args, **kwargs)

    def _rotear_modulos_de_parceiro(self, nome: str, args: tuple) -> None:
        """Mensagem e entrada de membro em servidor PARCEIRO chegam só aos módulos opt-in (antivácuo, conversa, boas-vindas); eles mesmos conferem se o admin ligou."""
        alvos = servidores.ROTAS_DE_MODULOS.get(nome)
        if not alvos or not args:
            return
        gid = servidores.guild_id_do_evento(args)
        if not servidores.eh_parceiro(gid):
            return
        metodo = {"message": "on_message", "message_edit": "on_message_edit", "member_join": "on_member_join", "member_remove": "on_member_remove"}[nome]
        alvo = args[-1] if nome == "message_edit" else args[0]  # na edição vêm (antes, depois): o que vale é o depois
        for cog_nome in alvos:
            cog = self.get_cog(cog_nome)
            fn = getattr(cog, metodo, None) if cog is not None else None
            if fn is not None:
                self.loop.create_task(fn(alvo))

    async def setup_hook(self) -> None:
        await self.banco.conectar()
        await servidores.carregar_do_banco(self.banco, config.SERVIDORES_CASA)
        reembolsos = await self.banco.reembolsar_jogos_pendentes()
        if reembolsos:
            log.info("Devolvi %d aposta(s) de jogos interrompidos por reinício", len(reembolsos))

        for nome in config.COGS:
            try:
                await self.load_extension(f"cogs.{nome}")
                log.info("Cog carregado: %s", nome)
            except Exception as erro:
                log.exception("Falha ao carregar o cog %s", nome)
                self.problemas_de_inicio.append((
                    f"cog_{nome}", f"O módulo «{nome}» não carregou ({type(erro).__name__})",
                    f"Os comandos e as rotinas do módulo «{nome}» estão fora do ar desde a última inicialização.",
                    f"Veja o log do Railway («Falha ao carregar o cog {nome}») para o erro completo; corrigir o código e reiniciar resolve.",
                ))

        if config.ENABLE_MINECRAFT:
            try:
                await self.load_extension("cogs_minecraft")
            except Exception as erro:
                log.exception("ENABLE_MINECRAFT=true, mas cogs_minecraft não pôde ser carregado")
                self.problemas_de_inicio.append((
                    "cogs_minecraft", f"A ponte com o Minecraft não carregou ({type(erro).__name__})",
                    "Chat-bridge, vínculo de contas, bans e silêncios do jogo estão fora do ar.",
                    "Veja o log do Railway («cogs_minecraft não pôde ser carregado») e reinicie depois de corrigir.",
                ))

        # Views persistentes: registradas aqui, com custom_id estáveis, para os botões
        # antigos continuarem funcionando depois de um reinício.
        for cog in self.cogs.values():
            fabrica = getattr(cog, "views_persistentes", None)
            if fabrica is not None:
                for view in fabrica():
                    self.add_view(view)

        try:
            if config.DEV_GUILD_ID:
                guild = discord.Object(id=config.DEV_GUILD_ID)
                self.tree.copy_global_to(guild=guild)
                await self.tree.sync(guild=guild)
            else:
                await self.tree.sync()
        except discord.HTTPException as erro:
            log.exception("Não consegui sincronizar os comandos")
            self.problemas_de_inicio.append((
                "sync_comandos", f"Os comandos não sincronizaram com o Discord (HTTP {getattr(erro, 'status', '?')}, código {getattr(erro, 'code', '?')})",
                "Comandos novos ou alterados podem não aparecer ou aparecer desatualizados até a próxima sincronização bem-sucedida.",
                "Veja o log do Railway («Não consegui sincronizar os comandos»). Se for o limite de 100 comandos raiz, junte comandos em grupos; senão reinicie a Kiza.",
            ))

    async def on_command_error(self, ctx: commands.Context, erro: commands.CommandError) -> None:
        # Só há comandos de barra; "@Kiza oi" cairia aqui como comando de prefixo inexistente.
        if isinstance(erro, commands.CommandNotFound):
            return
        log.error("Erro em comando de prefixo", exc_info=erro)

    async def _bio_com_link_do_site(self) -> None:
        """Bio (Sobre mim) da Kiza: garante o link da página principal do site, SEM apagar o texto que já está lá. Roda uma vez por inicialização; falhar só vai para o log."""
        try:
            site = config.MC_SITE_URL.rstrip("/")
            info = await self.application_info()
            atual = (info.description or "").strip()
            if site in atual:
                return
            linha = textos.KIZA_BIO_SITE.format(site=site)
            nova = (atual + "\n" + linha).strip() if atual else linha
            if len(nova) > 400:  # limite do Discord: sem espaço, o link entra no lugar do fim do texto antigo
                nova = (atual[: 400 - len(linha) - 1].rstrip() + "\n" + linha).strip()
            await info.edit(description=nova)
            log.info("Bio da Kiza atualizada com o link do site")
        except Exception:
            log.warning("Não consegui pôr o link do site na bio da Kiza (dá para colar a mão no Portal do Desenvolvedor)", exc_info=True)

    async def on_ready(self) -> None:
        log.info("Kiza online como %s em %d servidor(es) (%d da casa)", self.user, len(self.todas_guilds), len(self.guilds))
        if not getattr(self, "_bio_feita", False):  # on_ready pode vir várias vezes: a bio é conferida uma vez por inicialização
            self._bio_feita = True
            self.loop.create_task(self._bio_com_link_do_site())
            self.loop.create_task(self._avisar_problemas_de_inicio())

    async def _avisar_problemas_de_inicio(self) -> None:
        """Uma vez por inicialização: se algo essencial falhou, o canal de logs gerais recebe o aviso (e `/seguranca auditoria` continua mostrando)."""
        if not self.problemas_de_inicio:
            return
        for guild in self.guilds:
            try:
                e = discord.Embed(title="⚠️ A Kiza iniciou com problemas", color=0xE67E22)
                for _chave, titulo, explicacao, sugestao in self.problemas_de_inicio[:6]:
                    e.add_field(name=titulo[:250], value=f"{explicacao}\n**O que fazer:** {sugestao}"[:1000], inline=False)
                await enviar_log(self, guild, "logs_gerais", embed=e)
            except Exception:
                log.exception("Não consegui avisar os problemas de inicialização")

    async def close(self) -> None:
        await super().close()
        await self.banco.fechar()


def configurar_logs() -> None:
    logging.basicConfig(
        level=getattr(logging, config.LOG_LEVEL, logging.INFO),
        format="%(asctime)s %(levelname)-7s %(name)s: %(message)s",
        stream=sys.stdout,
    )
    logging.getLogger("discord.http").setLevel(logging.WARNING)


def main() -> None:
    configurar_logs()
    if not config.DISCORD_TOKEN:
        log.critical("DISCORD_TOKEN não definido. Copie .env.example para .env e preencha.")
        sys.exit(1)
    Kiza().run(config.DISCORD_TOKEN, log_handler=None)


if __name__ == "__main__":
    main()
