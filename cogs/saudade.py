"""Saudade: a Kiza manda DM para quem sumiu (sem falar no Discord nem jogar) e, se a pessoa responder, conversa.

* 1ª DM com 10 dias de sumiço, 2ª com 20 (mais triste) e a despedida com 30, agradecendo o tempo que a pessoa ficou.
  Os dias são `saudade_dias` (1x, 2x e 3x). Contam a última mensagem no servidor OU a última vez online no jogo (conta ligada).
* Quem voltou (falou ou jogou depois da última DM) zera a contagem. Quem pediu para parar nunca mais recebe.
* O texto vem do cérebro da Kiza (soa humano e usa o que ela sabe da pessoa); sem IA ou sem limite, saem frases prontas.
* Nada de rajada: poucas DMs por rodada, com pausa, e a contagem começa só quando a Kiza passa a ver a pessoa (sem DM por passado).
* REENGAJAMENTO (utils/reengajamento.py): antes das frases prontas acima, cada ciclo de ausência dá à Kiza até 10 mensagens PRÓPRIAS (cérebro),
  espaçadas, uma conversa que avança (assuntos reais do servidor), com a 10ª sendo a despedida das palavras próprias. O contador vive no banco
  (`saudade_ciclo`), por pessoa e por ciclo. Depois da 10ª valem as frases prontas de sempre. Veja docs/REENGAJAMENTO_KIZA.md.
"""
from __future__ import annotations

import asyncio
import json
import logging
import random
import re
import time
from typing import TYPE_CHECKING, Optional

import discord
from discord.ext import commands, tasks

import config
import textos
from utils import reengajamento as reng
from utils.helpers import sem_acento

if TYPE_CHECKING:  # pragma: no cover
    from cogs.cerebro import Cerebro
    from main import Kiza

log = logging.getLogger("kiza.saudade")
DIA = 86400
MAX_POR_RODADA = 6  # DMs em massa podem derrubar a conta do bot: devagar e sempre
PAUSA_ENTRE_DMS = 20.0
JANELA_CONVERSA_DIAS = 14  # depois da DM, responde por este tempo
MAX_RESPOSTAS_DIA = 12
RE_PARAR = re.compile(
    r"\b(para de (me )?(mandar|enviar|chamar|perturbar|encher)|nao (quero|precisa) (mais )?(receber|mensagem|msg|dm)|"
    r"me (deixa|deixe) (em paz|quieto|quieta)|chega de (mensagem|msg|dm)|pode parar|pare|"
    r"nao (quero|tenho interesse em|preciso de) (mais )?(conversar|falar|papo)|sem interesse|nao me (procure|chame|mande)|deixa eu (quieto|quieta))\b"
)


# ------------------------------------------------------------------ funções puras (testáveis)
def ultima_atividade(msg_em: int, jogo_em: Optional[int]) -> int:
    """A mais recente entre a última fala no Discord e a última vez online no jogo."""
    return max(msg_em or 0, jogo_em or 0)


def estagio_devido(inativo_s: float, estagio: int, dias_base: int) -> int:
    """Maior passo (1, 2 ou 3) que já venceu e ainda não foi enviado; 0 se nenhum."""
    base = max(1, dias_base) * DIA
    vencido = 3 if inativo_s >= 3 * base else 2 if inativo_s >= 2 * base else 1 if inativo_s >= base else 0
    return vencido if vencido > estagio else 0


def quer_parar(texto: str) -> bool:
    return bool(RE_PARAR.search(sem_acento(texto)))


class Saudade(commands.Cog):
    def __init__(self, bot: "Kiza") -> None:
        self.bot = bot
        self._ultimo_registro: dict[tuple[int, int], float] = {}
        self._respostas: dict[int, tuple[str, int]] = {}  # user_id -> (dia, quantas respostas hoje)
        self._ocupados: set[int] = set()
        self._lock = asyncio.Lock()  # uma rodada por vez (duas ao mesmo tempo nunca mandam duas vezes)
        self._rng = random.Random()

    async def cog_load(self) -> None:
        self.ciclo.start()

    async def cog_unload(self) -> None:
        self.ciclo.cancel()

    def _cerebro(self) -> Optional["Cerebro"]:
        return self.bot.get_cog("Cerebro")  # type: ignore[return-value]

    # ------------------------------------------------------------------ rastreio
    @commands.Cog.listener()
    async def on_message(self, mensagem: discord.Message) -> None:
        if mensagem.author.bot:
            return
        if mensagem.guild is None:
            await self._conversar_na_dm(mensagem)
            return
        chave = (mensagem.guild.id, mensagem.author.id)
        agora = time.monotonic()
        if agora - self._ultimo_registro.get(chave, -1e9) < 600:  # no máximo uma gravação a cada 10 min por pessoa
            return
        self._ultimo_registro[chave] = agora
        try:
            await self.bot.banco.saudade_msg(mensagem.guild.id, mensagem.author.id)
        except Exception:
            log.warning("Falha ao registrar atividade", exc_info=True)

    # ------------------------------------------------------------------ rodada
    @tasks.loop(minutes=30)
    async def ciclo(self) -> None:
        try:
            for guild in list(self.bot.guilds):
                await self._rodada(guild)
        except Exception:
            log.exception("Erro na rodada de saudade")

    @ciclo.before_loop
    async def _antes(self) -> None:
        await self.bot.wait_until_ready()
        await asyncio.sleep(120)  # deixa o bot terminar de subir

    async def _params(self, guild: discord.Guild) -> reng.Params:
        aj = self.bot.banco.ajuste
        return reng.Params(
            dias=await aj(guild.id, "saudade_dias"),
            maximo=await aj(guild.id, "saudade_proprias"),
            intervalo_dias=await aj(guild.id, "saudade_intervalo_dias"),
            retorno_dias=await aj(guild.id, "saudade_retorno_dias"),
            pausa_dias=await aj(guild.id, "saudade_pausa_dias"),
            hora_ini=await aj(guild.id, "saudade_hora_ini"),
            hora_fim=await aj(guild.id, "saudade_hora_fim"),
        )

    async def _rodada(self, guild: discord.Guild) -> None:
        if self._lock.locked():
            log.info("Rodada de saudade anterior ainda em andamento: pulando esta")
            return
        async with self._lock:
            await self._rodada_interna(guild)

    async def _rodada_interna(self, guild: discord.Guild) -> None:
        banco = self.bot.banco
        if await banco.ajuste(guild.id, "saudade_ligada") != 1:
            return
        params = await self._params(guild)
        dias = params.dias
        cerebro = self._cerebro()
        # mensagens próprias precisam do cérebro; sem ele (ou desligado) o sistema de sempre (frases prontas) segue sozinho
        proprias_ok = params.maximo > 0 and cerebro is not None and await cerebro.ativo(guild.id)
        so_kitsune = await banco.ajuste(guild.id, "saudade_so_kitsune") == 1
        await banco.saudade_semear(guild.id, [m.id for m in guild.members if not m.bot])
        jogo = await banco.saudade_ultimo_jogo(guild.id)
        agora = int(time.time())
        enviadas = 0
        for linha in await banco.saudade_linhas(guild.id):
            uid = int(linha["user_id"])
            membro = guild.get_member(uid)
            if membro is None or membro.bot:
                continue
            ativ = ultima_atividade(int(linha["msg_em"]), jogo.get(uid))
            estagio = int(linha["estagio"])
            ciclo = await banco.ciclo_atual(guild.id, uid) if params.maximo > 0 else None
            elegivel = proprias_ok and (not so_kitsune or await cerebro.pode_conversar(membro, guild))  # type: ignore[union-attr]
            if elegivel and not (ciclo is None and estagio > 0):  # quem já está no meio das frases prontas continua nelas
                d = reng.decidir(ciclo, ativ, agora, params)
            elif ciclo is not None and ciclo["estado"] == "ativo":
                continue  # o cérebro está fora do ar: o ciclo espera (não gasta nada)
            elif ciclo is not None and ciclo["estado"] in reng.ESTADOS_TERMINAIS:
                continue
            elif ciclo is not None and ciclo["estado"] == "esgotado":
                d = reng.Decisao("legado", ativ=max(ativ, int(ciclo["exaustao_em"] or 0)))
            else:
                d = reng.Decisao("legado", ativ=ativ)
            if d.acao == "nada":
                continue
            if d.acao == "marcar_retorno":
                await banco.ciclo_marcar_retorno(guild.id, uid, int(ciclo["ciclo"]), d.ativ)  # type: ignore[index]
                continue
            if d.acao == "fechar":
                await banco.ciclo_fechar(guild.id, uid, int(ciclo["ciclo"]), "encerrado", d.motivo)  # type: ignore[index]
                continue
            if d.acao == "iniciar":
                if await banco.ciclo_abrir(guild.id, uid, agora) is None:
                    continue
                ciclo = await banco.ciclo_atual(guild.id, uid)
                d = reng.Decisao("proprio", passo=1)
            if d.acao == "proprio":
                if enviadas >= MAX_POR_RODADA:
                    break
                if await self._enviar_proprio(guild, membro, ciclo, d.passo, (agora - ativ) // DIA, params):
                    enviadas += 1
                    await asyncio.sleep(PAUSA_ENTRE_DMS)
                continue
            # ---- sistema de sempre (frases prontas em 3 passos); depois da décima mensagem própria os dias contam desde a despedida
            ativ = d.ativ
            if estagio and ativ > int(linha["enviado_em"]):
                await banco.saudade_zerar(guild.id, uid)  # voltou: recomeça do zero se sumir de novo
                estagio = 0
            devido = estagio_devido(agora - ativ, estagio, dias)
            if not devido:
                continue
            if enviadas >= MAX_POR_RODADA:
                break
            if await self._enviar(guild, membro, devido, (agora - ativ) // DIA):
                enviadas += 1
                await asyncio.sleep(PAUSA_ENTRE_DMS)

    # ------------------------------------------------------------------ envio
    async def _contexto(self, guild: discord.Guild, membro: discord.Member, estagio: int, dias: int) -> str:
        fatos = await self.bot.banco.memorias_cerebro(guild.id, membro.id)
        nome = membro.display_name.replace("\n", " ")[:32]
        passo = {
            1: "Primeira mensagem: leve, curiosa, preocupada de leve. Pergunte se está tudo bem e diga que sentiu falta.",
            2: "Segunda mensagem (a primeira não teve volta): mais saudosa e um pouco triste, sem cobrar nem culpar.",
            3: "ÚLTIMA mensagem: você vai parar de insistir para não incomodar. Triste mas gentil, agradeça de coração o tempo que a pessoa "
               "participou e deixe a porta aberta para voltar quando quiser. Despedida carinhosa.",
        }[estagio]
        blocos = [f"Você vai mandar uma DM para {nome}, que está há {dias} dias sem falar no servidor nem jogar.", passo]
        if fatos:
            blocos.append(f"O que você sabe de {nome}:\n" + "\n".join(f"- {f}" for f in fatos))
        blocos.append(
            "Regras: escreva como uma amiga de verdade mandando mensagem, curta (2 a 4 balões de 1 a 2 frases), sem parecer aviso automático, "
            "sem lista, sem emoji em excesso e sem repetir 'sinto sua falta' mil vezes. Convide a pessoa de volta para o servidor sem pressionar "
            "e termine abrindo conversa (uma pergunta simples), exceto na última mensagem. Pode citar algo que você sabe dela, se couber. "
            "Não invente fatos nem eventos."
        )
        blocos.append("Responda como a Kiza.")
        return "\n\n".join(blocos)

    async def _texto(self, guild: discord.Guild, membro: discord.Member, estagio: int, dias: int) -> list[str]:
        cerebro = self._cerebro()
        # IA só para quem é Kitsune (custo); os outros recebem a frase pronta, que também é carinhosa
        if cerebro is not None and await cerebro.ativo(guild.id) and await cerebro.pode_conversar(membro, guild):
            try:
                from cogs.cerebro import PERSONA, limpar_resposta

                bruto = await cerebro._chamar_api(PERSONA, await self._contexto(guild, membro, estagio, dias), 1500, guild_id=guild.id)
                if bruto:
                    baloes, _ = limpar_resposta(bruto)
                    if baloes:
                        return baloes
            except Exception:
                log.warning("IA falhou na saudade; usando frase pronta", exc_info=True)
        frase = random.choice(textos.SAUDADE_FRASES[estagio])
        return [b for b in frase.format(nome=membro.display_name, dias=dias, servidor=guild.name).split("|") if b]

    async def _enviar(self, guild: discord.Guild, membro: discord.Member, estagio: int, dias: int) -> bool:
        banco = self.bot.banco
        baloes = await self._texto(guild, membro, estagio, dias)
        # marca ANTES de mandar: se a DM falhar (fechada) não tenta de novo a cada 30 minutos
        await banco.saudade_enviada(guild.id, membro.id, estagio)
        try:
            dm = await membro.create_dm()
            for i, texto in enumerate(baloes):
                async with dm.typing():
                    await asyncio.sleep(min(3.5, 0.6 + len(texto) / 25))
                await dm.send(texto, allowed_mentions=discord.AllowedMentions.none())
        except discord.HTTPException:
            log.info("DM de saudade não entregue a %s (DMs fechadas)", membro.id)
            return False
        log.info("DM de saudade (passo %s) enviada a %s", estagio, membro.id)
        return True

    # ------------------------------------------------------------------ mensagens próprias (reengajamento)
    async def _digitar(self, canal, texto: str) -> None:
        async with canal.typing():
            await asyncio.sleep(min(3.5, 0.6 + len(texto) / 25))

    async def _gerar_proprio(self, guild: discord.Guild, membro: discord.Member, ciclo, passo: int, dias: int, params: reng.Params) -> tuple[Optional[list[str]], str]:
        """Escreve a mensagem `passo` com o cérebro e confere o resultado. Devolve (balões, tópico); balões None = não deu (o passo NÃO é gasto)."""
        banco = self.bot.banco
        anteriores = [m for m in json.loads(ciclo["mensagens"]) if not m.startswith("[pronta]")]
        usados = json.loads(ciclo["topicos"])
        despedida = passo >= params.maximo
        fatos = await banco.memorias_cerebro(guild.id, membro.id)
        nome = membro.display_name.replace("\n", " ")[:32]
        topico = "despedida" if despedida else reng.escolher_topico(passo, usados, fatos, self._rng)
        cerebro = self._cerebro()
        baloes: Optional[list[str]] = None
        if cerebro is not None and await cerebro.ativo(guild.id):
            from cogs.cerebro import PERSONA, limpar_resposta

            prompt = reng.montar_prompt(nome, dias, passo, params.maximo, topico, anteriores, fatos, reng.novidade_recente(textos.CHANGELOG_MC))
            for _ in range(2):  # uma segunda chance se o texto for reprovado
                try:
                    bruto = await cerebro._chamar_api(PERSONA, prompt, 1500, guild_id=guild.id)
                except Exception:
                    log.warning("IA falhou numa mensagem própria de saudade", exc_info=True)
                    bruto = None
                if not bruto:
                    break
                candidatos, _ = limpar_resposta(bruto)
                ok, motivo = reng.validar_mensagem(candidatos, anteriores, despedida)
                if ok:
                    baloes = candidatos
                    break
                log.info("Mensagem própria de saudade reprovada (%s)", motivo)
        if baloes is None and despedida:  # a despedida nunca deixa de sair: texto de reserva
            baloes = [b for b in random.choice(textos.SAUDADE_DESPEDIDA_PRONTA).format(nome=membro.display_name, servidor=guild.name).split("|") if b]
        return baloes, topico

    async def _entregar(self, membro: discord.Member, baloes: list[str]) -> tuple[int, Optional[Exception]]:
        """Manda os balões por DM. Devolve (quantos saíram, erro)."""
        entregues = 0
        try:
            dm = await membro.create_dm()
            for texto in baloes:
                await self._digitar(dm, texto)
                await dm.send(texto, allowed_mentions=discord.AllowedMentions.none())
                entregues += 1
        except discord.HTTPException as erro:
            return entregues, erro
        return entregues, None

    async def _enviar_proprio(self, guild: discord.Guild, membro: discord.Member, ciclo, passo: int, dias: int, params: reng.Params) -> bool:
        """Uma mensagem própria. O passo é CONTADO NO BANCO ANTES de a DM sair: se o bot cair no meio, a mensagem se perde, nunca se repete
        (o contador nunca passa de 10 e a 10ª nunca sai duas vezes). Falha da API antes de qualquer balão devolve o passo."""
        banco = self.bot.banco
        uid, num = membro.id, int(ciclo["ciclo"])
        baloes, topico = await self._gerar_proprio(guild, membro, ciclo, passo, dias, params)
        if baloes is None:
            falhas = await banco.ciclo_falha_ia(guild.id, uid, num)
            if falhas >= reng.FALHAS_IA_PARA_PRONTA and int(ciclo["prontas"]) < reng.MAX_PRONTAS_POR_CICLO:
                return await self._enviar_pronta(guild, membro, ciclo, passo, dias)
            return False  # o cérebro não conseguiu: tenta de novo na próxima rodada, sem gastar nenhuma das 10
        anterior = int(ciclo["ultimo_envio_em"] or 0)
        if not await banco.ciclo_passo(guild.id, uid, num, passo - 1, " / ".join(baloes), topico, params.maximo, int(time.time())):
            return False  # outra execução já mandou esta
        entregues, erro = await self._entregar(membro, baloes)
        if isinstance(erro, discord.Forbidden):
            await banco.ciclo_fechar(guild.id, uid, num, "parado", "dm_fechada")
            log.info("DM de saudade não entregue a %s (DMs fechadas): ciclo parado", uid)
            return False
        if erro is not None:
            if entregues == 0:
                await banco.ciclo_desfazer(guild.id, uid, num, passo, anterior)
            log.info("DM de saudade (mensagem %s) falhou para %s: %s", passo, uid, erro)
            return entregues > 0
        log.info("DM de saudade (mensagem própria %s/%s) enviada a %s", passo, params.maximo, uid)
        return True

    async def _enviar_pronta(self, guild: discord.Guild, membro: discord.Member, ciclo, passo: int, dias: int) -> bool:
        """Cérebro indisponível por várias rodadas: manda UMA frase pronta no lugar, sem gastar as 10 (no máximo 3 por ciclo)."""
        banco = self.bot.banco
        frase = random.choice(textos.SAUDADE_FRASES[1 if passo <= 5 else 2])
        baloes = [b for b in frase.format(nome=membro.display_name, dias=dias, servidor=guild.name).split("|") if b]
        if not await banco.ciclo_pronta(guild.id, membro.id, int(ciclo["ciclo"]), " / ".join(baloes), int(ciclo["prontas"]), int(time.time())):
            return False
        entregues, erro = await self._entregar(membro, baloes)
        if isinstance(erro, discord.Forbidden):
            await banco.ciclo_fechar(guild.id, membro.id, int(ciclo["ciclo"]), "parado", "dm_fechada")
        return entregues > 0

    # ------------------------------------------------------------------ conversa na DM
    async def _conversar_na_dm(self, mensagem: discord.Message) -> None:
        texto = mensagem.content.strip()
        if not texto or mensagem.author.id in self._ocupados:
            return
        aula = self.bot.get_cog("Aula") if hasattr(self.bot, "get_cog") else None
        if aula is not None and aula.professor(mensagem.author.id):
            return  # o professor conversa com ela na aula de humanidade (cogs/aula.py), não na saudade
        banco = self.bot.banco
        alvo = None
        for guild in self.bot.guilds:
            linha = await banco.saudade_usuario(guild.id, mensagem.author.id)
            ciclo = await banco.ciclo_atual(guild.id, mensagem.author.id)
            envio = max(int(linha["enviado_em"]) if linha else 0, int(ciclo["ultimo_envio_em"]) if ciclo else 0)
            if envio and time.time() - envio < JANELA_CONVERSA_DIAS * DIA:
                alvo = (guild, linha, ciclo)
                break
        if alvo is None:
            return  # DM que não é resposta a uma saudade: não é com a gente
        guild, linha, ciclo = alvo
        if linha is not None and int(linha["optout"]):
            return
        agora = int(time.time())
        if quer_parar(texto):
            await banco.saudade_parar(guild.id, mensagem.author.id)
            if ciclo is not None:
                await banco.ciclo_fechar(guild.id, mensagem.author.id, int(ciclo["ciclo"]), "parado", "opted_out", agora)
            await mensagem.channel.send(random.choice(textos.SAUDADE_PARAR), allowed_mentions=discord.AllowedMentions.none())
            return
        if ciclo is not None and ciclo["estado"] in ("ativo", "esgotado"):
            # a pessoa respondeu: a sequência automática PARA e a conversa passa a ser normal (um ciclo novo só depois de ela ficar ativa de verdade)
            await banco.ciclo_fechar(guild.id, mensagem.author.id, int(ciclo["ciclo"]), "respondeu", "replied", agora)
        dia = time.strftime("%Y-%m-%d")
        d, n = self._respostas.get(mensagem.author.id, (dia, 0))
        if d != dia:
            n = 0
        if n >= MAX_RESPOSTAS_DIA:
            return
        self._respostas[mensagem.author.id] = (dia, n + 1)
        self._ocupados.add(mensagem.author.id)
        try:
            despedida = ciclo is not None and int(ciclo["proprias"]) >= max(1, (await self._params(guild)).maximo)
            baloes = await self._resposta(guild, mensagem, 3 if despedida else (int(linha["estagio"]) if linha else 0))
            for texto_b in baloes:
                async with mensagem.channel.typing():
                    await asyncio.sleep(min(3.5, 0.5 + len(texto_b) / 25) * random.uniform(0.8, 1.2))
                await mensagem.channel.send(texto_b, allowed_mentions=discord.AllowedMentions.none())
        except discord.HTTPException:
            pass
        except Exception:
            log.exception("Falha ao responder DM de saudade")
        finally:
            self._ocupados.discard(mensagem.author.id)

    async def _resposta(self, guild: discord.Guild, mensagem: discord.Message, estagio: int) -> list[str]:
        cerebro = self._cerebro()
        if cerebro is None or not await cerebro.ativo(guild.id) or not await cerebro.pode_conversar(mensagem.author, guild):
            return [random.choice(textos.SAUDADE_RESPOSTAS)]
        from cogs.cerebro import PERSONA, limpar_resposta

        eu = self.bot.user
        historico: list[str] = []
        async for m in mensagem.channel.history(limit=12):
            if m.content.strip():
                historico.append(f"{'Kiza' if eu and m.author.id == eu.id else 'Pessoa'}: {m.clean_content[:400]}")
        historico.reverse()
        nome = mensagem.author.display_name.replace("\n", " ")[:32]
        fatos = await self.bot.banco.memorias_cerebro(guild.id, mensagem.author.id)
        blocos = [
            f"Você está conversando no PRIVADO com {nome}, a quem mandou uma mensagem de saudade porque sumiu do servidor"
            f"{' (era a despedida)' if estagio >= 3 else ''}. A pessoa respondeu.",
            "Converse como amiga de verdade: ouça, responda ao que ela disse, seja calorosa e natural. Se ela estiver bem e der brecha, "
            "convide de volta ao servidor sem pressionar, e se ela contar um problema, acolha primeiro. Nunca cobre nem faça a pessoa se sentir "
            "culpada. Respostas curtas (1 a 3 balões). Se ela pedir para você parar de mandar mensagens, respeite.",
        ]
        if fatos:
            blocos.append(f"O que você sabe de {nome}:\n" + "\n".join(f"- {f}" for f in fatos))
        blocos.append("Conversa até agora (mais antiga primeiro):\n" + "\n".join(historico))
        blocos.append("Responda como a Kiza.")
        bruto = await cerebro._chamar_api(PERSONA, "\n\n".join(blocos), 1500, guild_id=guild.id)
        baloes, _ = limpar_resposta(bruto) if bruto else ([], [])
        return baloes or [random.choice(textos.SAUDADE_RESPOSTAS)]


async def setup(bot: "Kiza") -> None:
    await bot.add_cog(Saudade(bot))
