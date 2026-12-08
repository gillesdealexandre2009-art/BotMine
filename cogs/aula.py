"""Aula de humanidade da Kiza: o professor (o dono) conversa com ela no PRIVADO, fingindo ser outra pessoa numa situação, e ensina a falar como gente.

Como funciona (tudo salvo no banco do bot, então continua sem ninguém com o Claude aberto):
- No privado, o professor manda "aula" (ou usa /memoria aula iniciar). A Kiza inventa uma cena (IA, ou da lista base) e responde à primeira fala.
- Em cada resposta dela há botões: Boa (vira exemplo), Editar (ele reescreve), Corrigir (diz o que está errado e ela refaz), Dica (regra geral e ela refaz),
  Refazer. Ele também pode continuar a conversa escrevendo como a pessoa, e usar atalhos digitados (dica:, certo:, corrige:, cena:, nova, progresso, licoes, sair).
- As lições (regras, exemplos e correções) voltam para o prompt da Kiza em toda conversa (cerebro._chamar_api) e podem ser vistas, editadas e apagadas em Lições.
- /memoria aula progresso (ou "progresso" no privado) mostra uma imagem com o nível, a nota por categoria e a evolução."""
from __future__ import annotations

import asyncio
import io
import logging
import time
from typing import TYPE_CHECKING, Any, Optional

import discord
from discord import app_commands
from discord.ext import commands

import config
from utils import aula as A
from utils.helpers import embed, responder, truncar

if TYPE_CHECKING:  # pragma: no cover
    from main import Kiza

log = logging.getLogger("kiza.aula")
COR = 0xF28C38
SEM_PINGS = discord.AllowedMentions.none()
TTL_BLOCO = 90.0
SO_PROFESSOR = "🎓 A aula é só para o professor da Kiza."

AJUDA = (
    "Eu faço o papel de uma pessoa do servidor e a **Kiza responde**. Em cada resposta dela você pode:\n"
    "✅ **Boa**: vira exemplo do que é certo\n"
    "✏️ **Editar**: você reescreve do jeito que seria\n"
    "🧭 **Corrigir**: diz o que está errado e ela refaz\n"
    "💡 **Dica**: uma regra geral que ela passa a seguir (e refaz)\n"
    "🔁 **Refazer**: outra tentativa, sem ensinar nada\n\n"
    "Pode também **continuar a conversa escrevendo como a pessoa**.\n"
    "Atalhos digitados: `dica: ...` · `certo: ...` (a resposta certa) · `corrige: ...` · `cena: ...` (sua situação) · "
    "`nova` · `progresso` · `licoes` · `sair`\n\n"
    "**Como ver que ela aprendeu de verdade:** 🧪 `prova` testa o que você ensinou em situações NOVAS (com outras palavras) e mostra, caso a caso, "
    "se ela aplicou ou errou. 🧠 `aprendi` faz ela explicar com as palavras dela. O que você ensina vale em **todo lugar** onde ela conversa."
)


def _eh_professor_id(user_id: int, guild_owner_ids: set[int] | None = None) -> bool:
    return user_id in config.AULA_PROFESSORES or (guild_owner_ids is not None and user_id in guild_owner_ids)


# ====================================================================== views e modais
class _ViewProfessor(discord.ui.View):
    def __init__(self, cog: "Aula") -> None:
        super().__init__(timeout=None)
        self.cog = cog

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if self.cog.professor(interaction.user.id):
            return True
        await responder(interaction, SO_PROFESSOR)
        return False


class TurnoView(_ViewProfessor):
    """Botões embaixo de cada resposta da Kiza na aula. Persistente: o turno é achado pelo id da mensagem."""

    @discord.ui.button(label="Boa", emoji="✅", style=discord.ButtonStyle.success, custom_id="aula:boa", row=0)
    async def boa(self, interaction: discord.Interaction, _b: discord.ui.Button) -> None:
        turno = await self.cog.turno_da(interaction)
        if turno is not None:
            await self.cog.marcar_boa(interaction, turno)

    @discord.ui.button(label="Editar", emoji="✏️", style=discord.ButtonStyle.primary, custom_id="aula:editar", row=0)
    async def editar(self, interaction: discord.Interaction, _b: discord.ui.Button) -> None:
        turno = await self.cog.turno_da(interaction)
        if turno is not None:
            await interaction.response.send_modal(EditarModal(self.cog, turno))

    @discord.ui.button(label="Corrigir", emoji="🧭", style=discord.ButtonStyle.primary, custom_id="aula:corrigir", row=0)
    async def corrigir(self, interaction: discord.Interaction, _b: discord.ui.Button) -> None:
        turno = await self.cog.turno_da(interaction)
        if turno is not None:
            await interaction.response.send_modal(TextoModal(self.cog, turno, "corrigir"))

    @discord.ui.button(label="Dica", emoji="💡", style=discord.ButtonStyle.primary, custom_id="aula:dica", row=0)
    async def dica(self, interaction: discord.Interaction, _b: discord.ui.Button) -> None:
        turno = await self.cog.turno_da(interaction)
        if turno is not None:
            await interaction.response.send_modal(TextoModal(self.cog, turno, "dica"))

    @discord.ui.button(label="Refazer", emoji="🔁", style=discord.ButtonStyle.secondary, custom_id="aula:refazer", row=0)
    async def refazer(self, interaction: discord.Interaction, _b: discord.ui.Button) -> None:
        turno = await self.cog.turno_da(interaction)
        if turno is not None:
            await interaction.response.defer()
            await self.cog.refazer(interaction.channel, interaction.user.id, turno, [], "refeita")

    @discord.ui.button(label="Nova cena", emoji="⏭️", style=discord.ButtonStyle.secondary, custom_id="aula:nova", row=1)
    async def nova(self, interaction: discord.Interaction, _b: discord.ui.Button) -> None:
        await interaction.response.defer()
        await self.cog.nova_cena(interaction.channel, interaction.user.id)

    @discord.ui.button(label="Progresso", emoji="📊", style=discord.ButtonStyle.secondary, custom_id="aula:progresso", row=1)
    async def progresso(self, interaction: discord.Interaction, _b: discord.ui.Button) -> None:
        await interaction.response.defer()
        await self.cog.enviar_progresso(interaction.channel)

    @discord.ui.button(label="Lições", emoji="📚", style=discord.ButtonStyle.secondary, custom_id="aula:licoes", row=1)
    async def licoes(self, interaction: discord.Interaction, _b: discord.ui.Button) -> None:
        await self.cog.abrir_licoes(interaction)


class MenuView(_ViewProfessor):
    @discord.ui.select(
        custom_id="aula:tema", placeholder="Escolha o tema da próxima cena…", row=0,
        options=[discord.SelectOption(label="Surpresa (qualquer tema)", value="*", emoji="🎲")]
        + [discord.SelectOption(label=nome, value=chave, emoji=emoji, description=treina[:100]) for chave, (nome, emoji, treina) in A.CATEGORIAS.items()],
    )
    async def tema(self, interaction: discord.Interaction, seletor: discord.ui.Select) -> None:
        await interaction.response.defer()
        escolha = seletor.values[0]
        await self.cog.nova_cena(interaction.channel, interaction.user.id, None if escolha == "*" else escolha)

    @discord.ui.button(label="Cena minha", emoji="📝", style=discord.ButtonStyle.primary, custom_id="aula:minha", row=1)
    async def minha(self, interaction: discord.Interaction, _b: discord.ui.Button) -> None:
        await interaction.response.send_modal(CenaModal(self.cog))

    @discord.ui.button(label="Progresso", emoji="📊", style=discord.ButtonStyle.secondary, custom_id="aula:menu_progresso", row=1)
    async def progresso(self, interaction: discord.Interaction, _b: discord.ui.Button) -> None:
        await interaction.response.defer()
        await self.cog.enviar_progresso(interaction.channel)

    @discord.ui.button(label="Lições", emoji="📚", style=discord.ButtonStyle.secondary, custom_id="aula:menu_licoes", row=1)
    async def licoes(self, interaction: discord.Interaction, _b: discord.ui.Button) -> None:
        await self.cog.abrir_licoes(interaction)

    @discord.ui.button(label="Prova", emoji="🧪", style=discord.ButtonStyle.success, custom_id="aula:prova", row=2)
    async def prova(self, interaction: discord.Interaction, _b: discord.ui.Button) -> None:
        await interaction.response.defer()
        await self.cog.prova(interaction.channel, interaction.user.id)

    @discord.ui.button(label="O que aprendi", emoji="🧠", style=discord.ButtonStyle.success, custom_id="aula:aprendi", row=2)
    async def aprendi(self, interaction: discord.Interaction, _b: discord.ui.Button) -> None:
        await interaction.response.defer()
        await self.cog.aprendi(interaction.channel)

    @discord.ui.button(label="Sair da aula", emoji="🏁", style=discord.ButtonStyle.danger, custom_id="aula:sair", row=2)
    async def sair(self, interaction: discord.Interaction, _b: discord.ui.Button) -> None:
        await interaction.response.defer()
        await self.cog.sair(interaction.channel, interaction.user.id)


class EditarModal(discord.ui.Modal, title="Como ela deveria ter dito?"):
    def __init__(self, cog: "Aula", turno: Any) -> None:
        super().__init__(timeout=900)
        self.cog, self.turno_id = cog, int(turno["id"])
        self.texto = discord.ui.TextInput(label="Resposta do jeito certo (uma linha por balão)", style=discord.TextStyle.paragraph,
                                          default=str(turno["kiza"])[:1500], max_length=1500, required=True)
        self.add_item(self.texto)

    async def on_submit(self, interaction: discord.Interaction) -> None:
        await self.cog.salvar_edicao(interaction, self.turno_id, str(self.texto.value))


class TextoModal(discord.ui.Modal):
    """Corrigir (o que está errado nesta resposta) ou Dica (regra geral). As duas salvam a lição e a Kiza refaz."""

    def __init__(self, cog: "Aula", turno: Any, modo: str) -> None:
        super().__init__(title="O que está errado?" if modo == "corrigir" else "Dica para a Kiza", timeout=900)
        self.cog, self.turno_id, self.modo = cog, int(turno["id"]), modo
        self.texto = discord.ui.TextInput(
            label="Explique com suas palavras" if modo == "corrigir" else "Regra para ela seguir daqui pra frente",
            placeholder="Ex.: muito formal, fala como gente; não explica, só reage" if modo == "corrigir" else "Ex.: quando alguém desabafa, não dê conselho antes de ouvir",
            style=discord.TextStyle.paragraph, max_length=600, required=True,
        )
        self.add_item(self.texto)

    async def on_submit(self, interaction: discord.Interaction) -> None:
        await interaction.response.defer()
        turno = await self.cog.bot.banco.aula_turno(self.turno_id)
        if turno is not None:
            await self.cog.ensinar_e_refazer(interaction.channel, interaction.user.id, turno, str(self.texto.value), self.modo)


class CenaModal(discord.ui.Modal, title="Sua cena"):
    situacao = discord.ui.TextInput(label="Situação", placeholder="Ex.: um amigo acabou de perder todos os itens num duelo", style=discord.TextStyle.paragraph, max_length=300)
    quem = discord.ui.TextInput(label="Quem é a pessoa (nome)", placeholder="Ex.: Caio", max_length=40, required=False)
    fala = discord.ui.TextInput(label="Primeira fala da pessoa", placeholder="Ex.: mano perdi tudo, quero chorar", style=discord.TextStyle.paragraph, max_length=500)

    def __init__(self, cog: "Aula") -> None:
        super().__init__(timeout=900)
        self.cog = cog

    async def on_submit(self, interaction: discord.Interaction) -> None:
        await interaction.response.defer()
        await self.cog.cena_manual(interaction.channel, interaction.user.id, str(self.situacao.value), str(self.quem.value), str(self.fala.value))


class LicaoModal(discord.ui.Modal):
    """Editar uma lição salva (ou criar uma regra nova quando `licao` é None)."""

    def __init__(self, cog: "Aula", licao: Any = None) -> None:
        super().__init__(title="Editar lição" if licao is not None else "Nova regra", timeout=900)
        self.cog, self.licao = cog, licao
        tipo = licao["tipo"] if licao is not None else "dica"
        self.campos: dict[str, discord.ui.TextInput] = {}
        if tipo in ("exemplo", "correcao"):
            self._campo("contexto", "O que a pessoa disse / a situação", licao["contexto"], 400)
            self._campo("boa", "Como a Kiza deve responder", licao["boa"], 600)
        if tipo in ("dica", "correcao"):
            self._campo("texto", "Regra (nas suas palavras)", licao["texto"] if licao is not None else "", 600, obrigatorio=tipo == "dica")

    def _campo(self, nome: str, rotulo: str, valor: str, maximo: int, obrigatorio: bool = True) -> None:
        campo = discord.ui.TextInput(label=rotulo, default=(valor or "")[:maximo], style=discord.TextStyle.paragraph, max_length=maximo, required=obrigatorio)
        self.campos[nome] = campo
        self.add_item(campo)

    async def on_submit(self, interaction: discord.Interaction) -> None:
        banco = self.cog.bot.banco
        valores = {k: str(c.value).strip() for k, c in self.campos.items()}
        if self.licao is None:
            await banco.aula_licao_criar("dica", texto=valores.get("texto", ""))
            msg = "💡 Regra nova guardada. A Kiza já passa a seguir."
        else:
            await banco.aula_licao_editar(int(self.licao["id"]), **valores)
            msg = f"✏️ Lição #{self.licao['id']} atualizada."
        self.cog.limpar_cache()
        await responder(interaction, msg, ephemeral=interaction.guild is not None)


class LicoesView(discord.ui.View):
    """Lista de lições (25 por página) com escolha para editar ou apagar. Só vale por 10 minutos: é só chamar de novo."""

    POR_PAGINA = 20

    def __init__(self, cog: "Aula", professor: int, licoes: list[Any], pagina: int, total: int) -> None:
        super().__init__(timeout=600)
        self.cog, self.professor, self.pagina, self.total = cog, professor, pagina, total
        if licoes:
            seletor = discord.ui.Select(
                placeholder="Escolha uma lição para editar ou apagar…",
                options=[discord.SelectOption(label=truncar(f"#{lic['id']} {self.cog.resumo(lic)}", 100), value=str(lic["id"]), emoji=self.cog.emoji_tipo(lic["tipo"])) for lic in licoes],
                row=0,
            )
            seletor.callback = self._escolheu  # type: ignore[assignment]
            self.add_item(seletor)
        self.anterior.disabled = pagina <= 0
        self.proxima.disabled = (pagina + 1) * self.POR_PAGINA >= total

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id == self.professor:
            return True
        await responder(interaction, SO_PROFESSOR)
        return False

    async def _escolheu(self, interaction: discord.Interaction) -> None:
        licao = await self.cog.bot.banco.aula_licao(int(interaction.data["values"][0]))  # type: ignore[index]
        if licao is None:
            await responder(interaction, "Essa lição já foi apagada.")
            return
        await interaction.response.edit_message(embed=self.cog.embed_licao(licao), view=DetalheView(self.cog, self.professor, licao, self.pagina))

    @discord.ui.button(label="Anterior", emoji="⬅️", style=discord.ButtonStyle.secondary, row=1)
    async def anterior(self, interaction: discord.Interaction, _b: discord.ui.Button) -> None:
        await self.cog.mostrar_licoes(interaction, self.pagina - 1, editar=True)

    @discord.ui.button(label="Próxima", emoji="➡️", style=discord.ButtonStyle.secondary, row=1)
    async def proxima(self, interaction: discord.Interaction, _b: discord.ui.Button) -> None:
        await self.cog.mostrar_licoes(interaction, self.pagina + 1, editar=True)

    @discord.ui.button(label="Nova regra", emoji="➕", style=discord.ButtonStyle.success, row=1)
    async def nova(self, interaction: discord.Interaction, _b: discord.ui.Button) -> None:
        await interaction.response.send_modal(LicaoModal(self.cog))


class DetalheView(discord.ui.View):
    def __init__(self, cog: "Aula", professor: int, licao: Any, pagina: int) -> None:
        super().__init__(timeout=600)
        self.cog, self.professor, self.licao, self.pagina = cog, professor, licao, pagina

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id == self.professor:
            return True
        await responder(interaction, SO_PROFESSOR)
        return False

    @discord.ui.button(label="Editar", emoji="✏️", style=discord.ButtonStyle.primary)
    async def editar(self, interaction: discord.Interaction, _b: discord.ui.Button) -> None:
        await interaction.response.send_modal(LicaoModal(self.cog, self.licao))

    @discord.ui.button(label="Apagar", emoji="🗑️", style=discord.ButtonStyle.danger)
    async def apagar(self, interaction: discord.Interaction, _b: discord.ui.Button) -> None:
        await self.cog.bot.banco.aula_licao_apagar(int(self.licao["id"]))
        self.cog.limpar_cache()
        await self.cog.mostrar_licoes(interaction, self.pagina, editar=True)

    @discord.ui.button(label="Voltar", emoji="↩️", style=discord.ButtonStyle.secondary)
    async def voltar(self, interaction: discord.Interaction, _b: discord.ui.Button) -> None:
        await self.cog.mostrar_licoes(interaction, self.pagina, editar=True)


# ====================================================================== cog
class Aula(commands.Cog):
    def __init__(self, bot: "Kiza") -> None:
        self.bot = bot
        self._ocupados: set[int] = set()
        self._lista: Optional[tuple[float, list[Any]]] = None
        self._usos_novos = 0

    def views_persistentes(self) -> list[discord.ui.View]:
        return [TurnoView(self), MenuView(self)]

    # ------------------------------------------------------------------ quem é professor
    def professor(self, user_id: int) -> bool:
        if _eh_professor_id(user_id):
            return True
        return any(g.owner_id == user_id for g in self.bot.guilds)

    # ------------------------------------------------------------------ lições para o prompt (usado pelo cérebro em toda conversa)
    def limpar_cache(self) -> None:
        self._lista = None

    async def bloco_global(self, guild_id: int = 0, conversa: str = "") -> str:
        """O bloco de lições que entra no prompt da Kiza em TODA conversa (servidor, Minecraft, parceiros, privado). Vazio se desligado (ajuste
        aula_aplicar) ou sem lições. Com muitas lições, entram as mais parecidas com a conversa (`conversa`). A lista fica 90 s em memória."""
        banco = self.bot.banco
        gid = guild_id or self._gid()
        if gid and await banco.ajuste(gid, "aula_aplicar") != 1:
            return ""
        agora = time.monotonic()
        if self._lista is None or agora - self._lista[0] >= TTL_BLOCO:
            self._lista = (agora, await banco.aula_licoes(limite=400))
        bloco = A.bloco_licoes(self._lista[1], conversa)
        if bloco:
            self._usos_novos += 1
            if self._usos_novos >= 20:
                await self._gravar_usos(banco)
        return bloco

    async def _gravar_usos(self, banco: Any) -> None:
        try:
            total = int(await banco.get_config(0, "aula_usos", "0") or 0) + self._usos_novos
            self._usos_novos = 0
            await banco.set_config(0, "aula_usos", str(total))
        except Exception:
            log.warning("Não consegui gravar o contador de uso das lições", exc_info=True)

    async def total_de_usos(self) -> int:
        try:
            guardado = int(await self.bot.banco.get_config(0, "aula_usos", "0") or 0)
        except (TypeError, ValueError):
            guardado = 0
        return guardado + self._usos_novos

    # ------------------------------------------------------------------ privado
    @commands.Cog.listener()
    async def on_message(self, mensagem: discord.Message) -> None:
        if mensagem.guild is not None or mensagem.author.bot or not self.professor(mensagem.author.id):
            return
        texto = (mensagem.content or "").strip()
        if not texto or mensagem.author.id in self._ocupados:
            return
        acao, arg = A.interpretar(texto)
        banco = self.bot.banco
        cena = await banco.aula_cena_ativa(mensagem.author.id)
        if cena is None and acao != "menu":
            if acao in ("progresso", "licoes", "nova", "nova_cat", "cena", "prova", "aprendi"):
                pass  # esses funcionam sem cena
            else:
                return  # conversa normal no privado (ou saudade): não é com a aula
        self._ocupados.add(mensagem.author.id)
        try:
            await self._atender(mensagem, acao, arg, cena)
        except discord.HTTPException:
            log.warning("Falha ao falar na aula", exc_info=True)
        except Exception:
            log.exception("Falha na aula")
            try:
                await mensagem.channel.send("⚠️ Deu um erro aqui na aula. Tenta de novo; se repetir, veja o log do Railway («Falha na aula»).")
            except discord.HTTPException:
                pass
        finally:
            self._ocupados.discard(mensagem.author.id)

    async def _atender(self, mensagem: discord.Message, acao: str, arg: str, cena: Any) -> None:
        canal, prof = mensagem.channel, mensagem.author.id
        if acao == "menu":
            await self.enviar_menu(canal)
        elif acao == "nova":
            await self.nova_cena(canal, prof)
        elif acao == "nova_cat":
            await self.nova_cena(canal, prof, arg)
        elif acao == "progresso":
            await self.enviar_progresso(canal)
        elif acao == "licoes":
            await self.enviar_licoes(canal, prof)
        elif acao == "prova":
            await self.prova(canal, prof)
        elif acao == "aprendi":
            await self.aprendi(canal)
        elif acao == "sair":
            await self.sair(canal, prof)
        elif acao == "cena":
            await self.cena_manual(canal, prof, arg, "", "")
        elif acao in ("dica", "certo", "corrige"):
            turno = await self.bot.banco.aula_ultimo_turno(int(cena["id"])) if cena is not None else None
            if turno is None:
                await canal.send("Ainda não tem resposta minha para ajustar. Manda uma fala como se fosse a pessoa da cena. 🦊")
            elif acao == "certo":
                await self._editar_turno(canal, turno, arg)
            else:
                await self.ensinar_e_refazer(canal, prof, turno, arg, "dica" if acao == "dica" else "corrigir")
        else:  # fala: o professor faz o papel da pessoa
            await self.responder_fala(canal, prof, cena, arg)

    # ------------------------------------------------------------------ menu e cenas
    async def enviar_menu(self, canal: discord.abc.Messageable) -> None:
        cena = await self.bot.banco.aula_cena_ativa(canal_dono(canal))
        e = embed("🎓 Aula de humanidade", AJUDA, COR)
        if cena is not None:
            e.set_footer(text=f"Cena em andamento: {cena['titulo'] or cena['situacao'][:40]} · mande 'nova' para trocar")
        await canal.send(embed=e, view=MenuView(self))

    async def nova_cena(self, canal: discord.abc.Messageable, prof: int, categoria: Optional[str] = None) -> None:
        banco = self.bot.banco
        recentes = await banco.aula_situacoes_recentes(prof)
        if categoria not in A.CATEGORIAS:
            categoria = self._categoria_mais_fraca_ou_sorteada(await banco.aula_vereditos())
        notas = A.nota_categorias(await banco.aula_vereditos())
        dados, origem = None, "ia"
        cerebro = self.bot.get_cog("Cerebro")
        if cerebro is not None:
            async with _digitando(canal):
                bruto = await cerebro._chamar_api(A.SISTEMA_CENAS, A.prompt_cena(categoria, A.dificuldade_para(notas.get(categoria)), recentes), 500, guild_id=self._gid())
            dados = A.ler_cena_json(bruto)
        if dados is None:
            base = A.cena_base_sorteada(categoria, recentes)
            dados, origem = {"titulo": base.titulo, "situacao": base.situacao, "quem": base.quem, "fala": base.fala}, "base"
        cena_id = await banco.aula_cena_criar(prof, categoria, dados["titulo"], dados["situacao"], dados["quem"], origem)
        await self._abrir_cena(canal, prof, cena_id, categoria, dados)

    async def cena_manual(self, canal: discord.abc.Messageable, prof: int, situacao: str, quem: str, fala: str) -> None:
        situacao = (situacao or "").strip()
        if not situacao:
            await canal.send("Manda assim: `cena: um amigo perdeu tudo num duelo e está bravo`. Depois escreva a primeira fala dele.")
            return
        banco = self.bot.banco
        cena_id = await banco.aula_cena_criar(prof, "papo", situacao[:60], situacao, (quem or "").strip() or "Uma pessoa", "manual")
        if (fala or "").strip():
            await self._abrir_cena(canal, prof, cena_id, "papo", {"titulo": situacao[:60], "situacao": situacao, "quem": (quem or "").strip() or "Uma pessoa", "fala": fala.strip()})
        else:
            e = embed("🎭 Cena sua", situacao, COR)
            e.set_footer(text="Agora escreva a primeira fala da pessoa, como se fosse ela.")
            await canal.send(embed=e)

    async def _abrir_cena(self, canal: discord.abc.Messageable, prof: int, cena_id: int, categoria: str, dados: dict[str, str]) -> None:
        nome, emoji, _t = A.CATEGORIAS[categoria]
        e = embed(f"🎭 Cena: {dados['titulo']}", dados["situacao"], COR)
        e.add_field(name=f"{emoji} {nome}", value=f"💬 **{dados['quem']}:** {truncar(dados['fala'], 500)}", inline=False)
        e.set_footer(text="Responda como a pessoa para continuar a conversa · 'nova' troca de cena")
        await canal.send(embed=e)
        cena = await self.bot.banco.aula_cena(cena_id)
        await self.responder_fala(canal, prof, cena, dados["fala"])

    async def sair(self, canal: discord.abc.Messageable, prof: int) -> None:
        await self.bot.banco.aula_cena_encerrar(prof)
        await canal.send("🏁 Aula encerrada. Tudo o que você ensinou ficou guardado. Quando quiser continuar, manda **aula**. 🦊")
        await self.enviar_progresso(canal)

    # ------------------------------------------------------------------ respostas da Kiza
    def _gid(self) -> int:
        return self.bot.guilds[0].id if self.bot.guilds else 0

    @staticmethod
    def _categoria_mais_fraca_ou_sorteada(vereditos: list[Any]) -> str:
        import random

        notas = A.nota_categorias(vereditos)
        sem_dados = [c for c, n in notas.items() if n is None]
        if sem_dados:
            return random.choice(sem_dados)
        fracas = sorted(notas, key=lambda c: notas[c] or 0)[:3]
        return random.choice(fracas) if random.random() < 0.6 else random.choice(A.ORDEM)

    async def gerar_resposta(self, cena: Any, fala: str, ajustes: list[str]) -> Optional[list[str]]:
        """A resposta da Kiza à fala (balões), usando a persona e tudo o que ela já aprendeu. None = sem cérebro agora."""
        cerebro = self.bot.get_cog("Cerebro")
        if cerebro is None:
            return None
        from cogs.cerebro import PERSONA, limpar_resposta

        turnos = await self.bot.banco.aula_turnos_da_cena(int(cena["id"]))
        historico = [(t["pessoa"], t["kiza"].replace("\n", " / ")) for t in turnos]
        pedido = A.prompt_resposta(cena["situacao"], cena["quem"], historico, fala, ajustes)
        bruto = await cerebro._chamar_api(PERSONA, pedido, 700, guild_id=self._gid(), extra=A.JEITO_HUMANO)
        if not bruto:
            return None
        baloes, _fatos = limpar_resposta(bruto)  # a aula não grava memórias de personagens
        return baloes or None

    async def responder_fala(self, canal: discord.abc.Messageable, prof: int, cena: Any, fala: str, ajustes: Optional[list[str]] = None, ordem: Optional[int] = None) -> None:
        banco = self.bot.banco
        async with _digitando(canal):
            baloes = await self.gerar_resposta(cena, fala, ajustes or [])
        if not baloes:
            await canal.send("😵 Estou sem cérebro agora (sem chave ou provedor respondendo). Tenta de novo daqui a pouco.")
            return
        if ordem is None:
            ultimo = await banco.aula_ultimo_turno(int(cena["id"]))
            ordem = (int(ultimo["ordem"]) + 1) if ultimo is not None else 1
        texto = "\n".join(baloes)
        turno_id = await banco.aula_turno_criar(int(cena["id"]), ordem, cena["categoria"], fala, texto)
        nome, emoji, _t = A.CATEGORIAS.get(cena["categoria"], A.CATEGORIAS["papo"])
        tentativa = len([t for t in await banco.aula_turnos_da_cena(int(cena["id"]), 50) if int(t["ordem"]) == ordem])
        e = discord.Embed(description=texto, color=COR)
        e.set_author(name="Kiza")
        e.set_footer(text=f"{emoji} {nome} · fala {ordem} · tente avaliar: ✅ ✏️ 🧭 💡 🔁")
        msg = await canal.send(embed=e, view=TurnoView(self))
        await banco.aula_turno_mensagem(turno_id, msg.id)

    async def refazer(self, canal: discord.abc.Messageable, prof: int, turno: Any, ajustes: list[str], veredito: str) -> None:
        """Marca a tentativa anterior e pede outra para a mesma fala da pessoa."""
        banco = self.bot.banco
        cena = await banco.aula_cena(int(turno["cena_id"]))
        if cena is None:
            return
        await banco.aula_turno_atualizar(int(turno["id"]), veredito=veredito)
        extras = list(ajustes)
        if not ajustes:
            extras.append(f"Escreva de um jeito diferente desta tentativa anterior (não repita): {truncar(str(turno['kiza']).replace(chr(10), ' / '), 300)}")
        await self.responder_fala(canal, prof, cena, str(turno["pessoa"]), extras, ordem=int(turno["ordem"]))

    # ------------------------------------------------------------------ ensinar
    async def turno_da(self, interaction: discord.Interaction) -> Any:
        turno = await self.bot.banco.aula_turno_por_mensagem(interaction.message.id) if interaction.message else None
        if turno is None:
            await responder(interaction, "Não achei essa resposta na aula (talvez de uma aula apagada).")
        return turno

    async def marcar_boa(self, interaction: discord.Interaction, turno: Any) -> None:
        banco = self.bot.banco
        if turno["veredito"] != "boa":
            await banco.aula_turno_atualizar(int(turno["id"]), veredito="boa")
            completou = await banco.aula_licao_completar(str(turno["pessoa"]), str(turno["kiza"]))
            if not completou:
                await banco.aula_licao_criar("exemplo", turno["categoria"], contexto=str(turno["pessoa"]), boa=str(turno["kiza"]))
            self.limpar_cache()
        await interaction.response.send_message("✅ Guardei como exemplo do que é certo.", ephemeral=interaction.guild is not None, delete_after=6 if interaction.guild is None else None)

    async def salvar_edicao(self, interaction: discord.Interaction, turno_id: int, novo: str) -> None:
        banco = self.bot.banco
        turno = await banco.aula_turno(turno_id)
        novo = "\n".join(l.strip() for l in novo.splitlines() if l.strip())
        if turno is None or not novo:
            await responder(interaction, "Nada para salvar.")
            return
        if novo != turno["kiza"]:
            await banco.aula_licao_criar("correcao", turno["categoria"], contexto=str(turno["pessoa"]), ruim=str(turno["kiza"]), boa=novo)
            await banco.aula_turno_atualizar(turno_id, kiza=novo, veredito="editada")
            msg = "✏️ Editei e guardei: ela vai lembrar do errado e do certo."
        else:
            await banco.aula_turno_atualizar(turno_id, veredito="boa")
            await banco.aula_licao_criar("exemplo", turno["categoria"], contexto=str(turno["pessoa"]), boa=novo)
            msg = "✅ Estava igual: guardei como exemplo bom."
        self.limpar_cache()
        if interaction.message is not None and novo != turno["kiza"]:
            e = interaction.message.embeds[0] if interaction.message.embeds else discord.Embed(color=COR)
            e.description = novo
            await interaction.response.edit_message(embed=e)
            await interaction.followup.send(msg, ephemeral=interaction.guild is not None)
        else:
            await responder(interaction, msg, ephemeral=interaction.guild is not None)

    async def _editar_turno(self, canal: discord.abc.Messageable, turno: Any, novo: str) -> None:
        banco = self.bot.banco
        novo = "\n".join(l.strip() for l in novo.splitlines() if l.strip())
        if not novo:
            await canal.send("Manda assim: `certo: como ela deveria ter respondido`.")
            return
        await banco.aula_licao_criar("correcao", turno["categoria"], contexto=str(turno["pessoa"]), ruim=str(turno["kiza"]), boa=novo)
        await banco.aula_turno_atualizar(int(turno["id"]), kiza=novo, veredito="editada")
        self.limpar_cache()
        try:
            msg = await canal.fetch_message(int(turno["mensagem_id"]))
            e = msg.embeds[0] if msg.embeds else discord.Embed(color=COR)
            e.description = novo
            await msg.edit(embed=e)
        except discord.HTTPException:
            pass
        await canal.send("✏️ Anotado: errado e certo ficaram guardados.", delete_after=8)

    async def ensinar_e_refazer(self, canal: discord.abc.Messageable, prof: int, turno: Any, texto: str, modo: str) -> None:
        """Corrigir (lição ligada a esta resposta) ou Dica (regra geral): salva e a Kiza tenta de novo já seguindo."""
        banco = self.bot.banco
        texto = (texto or "").strip()
        if not texto:
            await canal.send("Escreve o que mudar depois do `:`. Ex.: `dica: reage antes de explicar`.")
            return
        if modo == "dica":
            await banco.aula_licao_criar("dica", turno["categoria"], contexto=str(turno["pessoa"]), texto=texto)
            veredito = "dica"
        else:
            await banco.aula_licao_criar("correcao", turno["categoria"], contexto=str(turno["pessoa"]), ruim=str(turno["kiza"]), texto=texto)
            veredito = "corrigida"
        self.limpar_cache()
        await canal.send("📝 Anotado. Vou tentar de novo seguindo isso.", delete_after=8)
        await self.refazer(canal, prof, turno, [texto], veredito)

    # ------------------------------------------------------------------ progresso
    async def enviar_progresso(self, destino: Any) -> None:
        banco = self.bot.banco
        vereditos = await banco.aula_vereditos()
        notas = A.nota_categorias(vereditos)
        geral = A.nota_geral(notas)
        avaliadas = len(vereditos)
        nivel = A.nivel_geral(geral, avaliadas)
        licoes = await banco.aula_contagens()
        provas = await banco.aula_provas(10)
        ultima = (int(provas[-1]["seguiu"]), int(provas[-1]["total"])) if provas else None
        png = await asyncio.to_thread(
            A.imagem_progresso, notas, A.contagem_por_categoria(vereditos), A.serie_evolucao(vereditos), nivel, geral, licoes, avaliadas, A.sequencia_de_boas(vereditos), ultima,
        )
        nome, emoji = A.NIVEIS[nivel]
        e = embed(f"{emoji} Kiza: nível {nivel} · {nome}", A.proximo_nivel_texto(nivel, geral, avaliadas), COR)
        com_nota = {c: n for c, n in notas.items() if n is not None}
        if com_nota:
            fraca = min(com_nota, key=lambda c: com_nota[c])
            forte = max(com_nota, key=lambda c: com_nota[c])
            e.add_field(name="Mais forte", value=f"{A.CATEGORIAS[forte][1]} {A.CATEGORIAS[forte][0]} ({com_nota[forte]}%)", inline=True)
            e.add_field(name="Precisa de treino", value=f"{A.CATEGORIAS[fraca][1]} {A.CATEGORIAS[fraca][0]} ({com_nota[fraca]}%)", inline=True)
        sem = [A.CATEGORIAS[c][0] for c, n in notas.items() if n is None]
        if sem:
            e.add_field(name="Ainda sem avaliação suficiente", value=", ".join(sem)[:300], inline=False)
        if provas:
            hist = " → ".join(f"{round(100 * int(p['seguiu']) / max(1, int(p['total'])))}%" for p in provas[-6:])
            e.add_field(name="🧪 Provas (acerto em situações novas)", value=hist, inline=False)
        usos = await self.total_de_usos()
        if usos:
            e.add_field(name="🌍 Respostas em que usei as lições", value=f"{usos} (servidor, Minecraft, parceiros e privado)", inline=False)
        e.add_field(name="Cenas", value=str(licoes["cenas"]), inline=True)
        e.add_field(name="Lições guardadas", value=f"{licoes['dica']} regras · {licoes['exemplo']} exemplos · {licoes['correcao']} correções", inline=True)
        e.set_image(url="attachment://progresso.png")
        arquivo = discord.File(io.BytesIO(png), filename="progresso.png")
        if isinstance(destino, discord.Interaction):
            await responder(destino, embed=e, file=arquivo, ephemeral=destino.guild is not None)
        else:
            await destino.send(embed=e, file=arquivo)

    # ------------------------------------------------------------------ prova: ela aprendeu mesmo?
    async def prova(self, canal: discord.abc.Messageable, prof: int) -> None:
        """Testa lições antigas em situações NOVAS: reescreve a fala da pessoa com outras palavras, a Kiza responde (com tudo o que sabe) e um avaliador
        confere se ela aplicou o que foi ensinado. O resultado de cada caso aparece na hora e o total fica guardado (evolução nas provas)."""
        import random

        banco = self.bot.banco
        cerebro = self.bot.get_cog("Cerebro")
        todas = [l for l in await banco.aula_licoes(limite=200) if A.contexto_da_licao(l) and (l["boa"] or l["texto"])]
        if cerebro is None or not todas:
            await canal.send("🧪 Para ter prova preciso de pelo menos **uma lição com situação** (use ✅ Boa, ✏️ Editar, 🧭 Corrigir ou 💡 Dica em alguma resposta).")
            return
        amostra = random.sample(todas, min(5, len(todas)))
        await canal.send(f"🧪 **Prova!** Vou responder **{len(amostra)}** situação(ões) NOVA(S), parecidas com as que você ensinou, e depois conferir se apliquei.")
        from cogs.cerebro import PERSONA, limpar_resposta

        seguiu = errou = sem_juiz = 0
        e = embed("🧪 Resultado da prova", None, COR)
        for n, lic in enumerate(amostra, 1):
            async with _digitando(canal):
                nova = await cerebro._chamar_api(A.SISTEMA_VARIACAO, A.prompt_variacao(A.contexto_da_licao(lic)), 200, guild_id=self._gid(), esforco="low")
                mensagem = (nova or "").strip().strip('"“”')[:400] or A.contexto_da_licao(lic)
                cena = {"id": 0, "situacao": "Prova: uma pessoa do servidor puxa conversa com a Kiza.", "quem": "Alguém", "categoria": lic["categoria"] or "papo"}
                pedido = A.prompt_resposta(cena["situacao"], cena["quem"], [], mensagem, [])
                bruto = await cerebro._chamar_api(PERSONA, pedido, 500, guild_id=self._gid(), extra=A.JEITO_HUMANO)
                baloes, _f = limpar_resposta(bruto) if bruto else ([], [])
                resposta = "\n".join(baloes)
                ok, motivo = (None, "")
                if resposta:
                    juiz = await cerebro._chamar_api(A.SISTEMA_JUIZ, A.prompt_juiz(lic, mensagem, resposta), 120, guild_id=self._gid(), esforco="low")
                    ok, motivo = A.ler_juiz(juiz)
                    if lic["tipo"] == "correcao" and lic["ruim"] and A.semelhanca(resposta, str(lic["ruim"])) >= 0.75:
                        ok, motivo = False, "repetiu quase igual a resposta que já tinha sido corrigida"
            if ok is True:
                seguiu += 1
            elif ok is False:
                errou += 1
            else:
                sem_juiz += 1
            marca = {True: "✅ Aplicou", False: "❌ Errou", None: "❔ Sem julgamento"}[ok]
            ensino = truncar(self.resumo(lic), 120)
            e.add_field(
                name=f"{n}. {marca} · lição #{lic['id']}",
                value=f"📚 *{ensino}*\n💬 Pessoa (nova): {truncar(mensagem, 160)}\n🦊 Kiza: {truncar(resposta or '(sem resposta)', 220)}" + (f"\n🔎 {motivo}" if motivo else ""),
                inline=False,
            )
        total = len(amostra)
        await banco.aula_prova_salvar(total, seguiu, errou, sem_juiz)
        julgados = seguiu + errou
        pct = f"{round(100 * seguiu / julgados)}%" if julgados else "—"
        e.description = f"**{seguiu} de {total}** aplicaram o ensinado ({pct} dos julgados)" + (f" · {sem_juiz} sem julgamento" if sem_juiz else "")
        e.set_footer(text="Errou? Corrija na aula (✏️/🧭) e peça 'prova' de novo: o acerto aparece no 'progresso'.")
        await canal.send(embed=e)

    async def aprendi(self, canal: discord.abc.Messageable) -> None:
        """A Kiza explica, com as palavras dela, o que entendeu das lições: o professor confere se ela de fato entendeu."""
        banco = self.bot.banco
        licoes = await banco.aula_licoes(limite=60)
        if not licoes:
            await canal.send("Ainda não aprendi nada na aula. Me dá uma 💡 **Dica** ou ✏️ **edita** uma resposta minha! 🦊")
            return
        cerebro = self.bot.get_cog("Cerebro")
        texto = None
        if cerebro is not None:
            from cogs.cerebro import PERSONA

            async with _digitando(canal):
                texto = await cerebro._chamar_api(PERSONA, A.prompt_resumo(licoes), 700, guild_id=self._gid(), extra=A.SISTEMA_RESUMO)
        if not texto:
            regras = [f"• {l['texto']}" for l in licoes if l["tipo"] in ("dica", "correcao") and l["texto"]][:8]
            texto = "Estou sem cérebro agora, mas as regras que guardei são:\n" + ("\n".join(regras) or "(só exemplos por enquanto)")
        await canal.send(embed=embed("🧠 O que eu aprendi até agora", truncar(texto, 3900), COR))

    # ------------------------------------------------------------------ lições (ver, editar, apagar)
    @staticmethod
    def emoji_tipo(tipo: str) -> str:
        return {"dica": "💡", "exemplo": "✅", "correcao": "🧭"}.get(tipo, "📌")

    @staticmethod
    def resumo(lic: Any) -> str:
        if lic["tipo"] == "dica":
            return lic["texto"]
        if lic["tipo"] == "exemplo":
            return f"{lic['contexto']} → {lic['boa']}"
        return lic["texto"] or f"{lic['ruim']} → {lic['boa']}"

    def embed_licao(self, lic: Any) -> discord.Embed:
        nomes = {"dica": "Regra", "exemplo": "Exemplo bom", "correcao": "Correção"}
        e = embed(f"{self.emoji_tipo(lic['tipo'])} Lição #{lic['id']} · {nomes.get(lic['tipo'], lic['tipo'])}", None, COR)
        if lic["contexto"]:
            e.add_field(name="A pessoa disse", value=truncar(lic["contexto"], 1000), inline=False)
        if lic["ruim"]:
            e.add_field(name="Ela tinha dito (errado)", value=truncar(lic["ruim"], 1000), inline=False)
        if lic["boa"]:
            e.add_field(name="Como deve ser", value=truncar(lic["boa"], 1000), inline=False)
        if lic["texto"]:
            e.add_field(name="Regra", value=truncar(lic["texto"], 1000), inline=False)
        return e

    async def _pagina_licoes(self, professor: int, pagina: int) -> tuple[discord.Embed, discord.ui.View]:
        banco = self.bot.banco
        contagens = await banco.aula_contagens()
        total = contagens["dica"] + contagens["exemplo"] + contagens["correcao"]
        pagina = max(0, min(pagina, max(0, (total - 1) // LicoesView.POR_PAGINA)))
        licoes = await banco.aula_licoes(limite=LicoesView.POR_PAGINA, deslocar=pagina * LicoesView.POR_PAGINA)
        if licoes:
            linhas = [f"{self.emoji_tipo(l['tipo'])} **#{l['id']}** {truncar(self.resumo(l), 110)}" for l in licoes]
            desc = "\n".join(linhas)
        else:
            desc = "Ainda não tem lição. Dê uma **Dica**, **Edite** uma resposta ou aperte **Nova regra**."
        e = embed(f"📚 O que a Kiza já aprendeu ({total})", desc[:4000], COR)
        e.set_footer(text=f"Página {pagina + 1} · escolha uma lição na lista para editar ou apagar")
        return e, LicoesView(self, professor, licoes, pagina, total)

    async def enviar_licoes(self, canal: discord.abc.Messageable, professor: int) -> None:
        e, view = await self._pagina_licoes(professor, 0)
        await canal.send(embed=e, view=view)

    async def mostrar_licoes(self, interaction: discord.Interaction, pagina: int, editar: bool = False) -> None:
        e, view = await self._pagina_licoes(interaction.user.id, pagina)
        if editar:
            await interaction.response.edit_message(embed=e, view=view)
        else:
            await responder(interaction, embed=e, view=view, ephemeral=interaction.guild is not None)

    async def abrir_licoes(self, interaction: discord.Interaction) -> None:
        await self.mostrar_licoes(interaction, 0)

    # ------------------------------------------------------------------ chamados pelos comandos /memoria aula
    async def slash_iniciar(self, interaction: discord.Interaction) -> None:
        if not self.professor(interaction.user.id):
            await responder(interaction, SO_PROFESSOR)
            return
        try:
            canal = await interaction.user.create_dm()
            await self.enviar_menu(canal)
        except discord.HTTPException:
            await responder(interaction, "Não consegui te chamar no privado. Libere mensagens diretas deste servidor e tente de novo.")
            return
        await responder(interaction, "🎓 Te chamei no privado: a aula começa lá.")

    async def slash_progresso(self, interaction: discord.Interaction) -> None:
        if not self.professor(interaction.user.id):
            await responder(interaction, SO_PROFESSOR)
            return
        await interaction.response.defer(ephemeral=True)
        await self.enviar_progresso(interaction)

    async def slash_prova(self, interaction: discord.Interaction) -> None:
        if not self.professor(interaction.user.id):
            await responder(interaction, SO_PROFESSOR)
            return
        try:
            canal = await interaction.user.create_dm()
        except discord.HTTPException:
            await responder(interaction, "Não consegui te chamar no privado. Libere mensagens diretas deste servidor e tente de novo.")
            return
        await responder(interaction, "🧪 Prova rodando no seu privado.")
        await self.prova(canal, interaction.user.id)

    async def slash_licoes(self, interaction: discord.Interaction) -> None:
        if not self.professor(interaction.user.id):
            await responder(interaction, SO_PROFESSOR)
            return
        await self.mostrar_licoes(interaction, 0)


def canal_dono(canal: Any) -> int:
    """Id do professor num privado (o outro lado do canal)."""
    recipient = getattr(canal, "recipient", None)
    return int(recipient.id) if recipient is not None else 0


class _digitando:
    """Mostra 'digitando…' enquanto a Kiza pensa, sem quebrar se o canal não deixar."""

    def __init__(self, canal: Any) -> None:
        self.cm = canal.typing() if hasattr(canal, "typing") else None

    async def __aenter__(self) -> None:
        if self.cm is not None:
            try:
                await self.cm.__aenter__()
            except discord.HTTPException:
                self.cm = None

    async def __aexit__(self, *args: Any) -> None:
        if self.cm is not None:
            try:
                await self.cm.__aexit__(*args)
            except discord.HTTPException:
                pass


async def setup(bot: "Kiza") -> None:
    await bot.add_cog(Aula(bot))
