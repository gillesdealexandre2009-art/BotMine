"""Reengajamento da Kiza: regras puras do ciclo de inatividade (sem Discord, sem banco, sem IA). Testadas em tests/test_reengajamento.py.

Ideia: quando alguém passa dias sem aparecer, a Kiza tem direito a até 10 mensagens PRÓPRIAS (geradas pelo cérebro) por CICLO de inatividade,
espaçadas e sem spam. A 10ª é a despedida das palavras próprias; depois dela volta o sistema de frases prontas de sempre (cogs/saudade.py).

Ciclo (uma linha em `saudade_ciclo` por pessoa e por ciclo):
  ativo      mandando mensagens próprias (proprias = quantas já foram, 0..máximo)
  esgotado   as 10 já foram; a partir daqui valem as frases prontas (contando os dias desde a despedida)
  respondeu  a pessoa respondeu na DM: a sequência automática PAROU de vez (conversa normal)
  parado     pediu para parar (ou a DM está fechada): nada mais neste ciclo
  encerrado  a pessoa voltou DE VERDADE (ficou ativa por `retorno_dias`): só então um ciclo novo pode começar (depois da pausa)

Voltar uma vez e sumir de novo NÃO zera o contador: o ciclo continua de onde parou.
"""
from __future__ import annotations

import random
import re
import unicodedata
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any, Mapping, Optional, Sequence

from utils.memoria import parecido

DIA = 86400
BRT = timezone(timedelta(hours=-3), "BRT")  # o Brasil não tem horário de verão desde 2019

# quantas vezes o intervalo-base (dias) se espera ANTES de cada mensagem a partir da 2ª (índice 0 = antes da 2ª)
MULTIPLICADORES = (1, 1, 1, 2, 2, 2, 3, 3, 3)
FALHAS_IA_PARA_PRONTA = 3  # rodadas seguidas sem conseguir gerar: manda uma frase pronta (sem gastar as 10)
MAX_PRONTAS_POR_CICLO = 3

ESTADOS_TERMINAIS = ("respondeu", "parado")


# ------------------------------------------------------------------ parâmetros e decisão
@dataclass(frozen=True)
class Params:
    dias: int = 10  # dias sem aparecer até a 1ª mensagem (ajuste existente `saudade_dias`)
    maximo: int = 10  # mensagens próprias por ciclo (0 = desligado: só o sistema antigo)
    intervalo_dias: int = 2  # intervalo-base entre mensagens
    retorno_dias: int = 7  # quanto tempo ativa a pessoa precisa ficar para o ciclo acabar
    pausa_dias: int = 21  # mínimo entre o último envio de um ciclo e o início do próximo
    hora_ini: int = 9  # só manda entre estas horas (Brasília)
    hora_fim: int = 22


@dataclass(frozen=True)
class Decisao:
    acao: str  # nada | iniciar | proprio | marcar_retorno | fechar | legado
    passo: int = 0  # número da mensagem própria (1..maximo) quando acao == "proprio"
    motivo: str = ""
    ativ: int = 0  # atividade a usar no sistema antigo quando acao == "legado"


def espera_s(passo: int, intervalo_dias: int) -> int:
    """Segundos a esperar depois da mensagem anterior antes da mensagem `passo` (2..10)."""
    if passo < 2:
        return 0
    i = min(passo - 2, len(MULTIPLICADORES) - 1)
    return max(1, intervalo_dias) * DIA * MULTIPLICADORES[i]


def hora_permitida(ts: float, ini: int, fim: int) -> bool:
    """Está no horário em que a Kiza pode mandar DM? (horas de Brasília; ini <= hora < fim; aceita janela que vira a noite)"""
    h = datetime.fromtimestamp(ts, BRT).hour
    if ini == fim:
        return True
    return ini <= h < fim if ini < fim else (h >= ini or h < fim)


def decidir(c: Optional[Mapping[str, Any]], ativ: int, agora: int, p: Params) -> Decisao:
    """O que fazer com esta pessoa agora. `c` é o ciclo mais recente (ou None), `ativ` a última atividade dela (Discord ou jogo)."""
    inativo = agora - ativ
    limite = p.dias * DIA
    if p.maximo <= 0:
        return Decisao("legado", ativ=ativ, motivo="mensagens próprias desligadas")
    if c is None:
        if inativo >= limite and hora_permitida(agora, p.hora_ini, p.hora_fim):
            return Decisao("iniciar", motivo="primeira ausência longa")
        return Decisao("nada")
    estado = c["estado"]
    ultimo = int(c["ultimo_envio_em"] or 0)
    inicio = int(c["iniciado_em"] or 0)
    retorno = int(c["retorno_em"] or 0)

    if estado == "encerrado":
        base = max(ultimo, inicio)
        if inativo >= limite and agora - base >= p.pausa_dias * DIA:
            return Decisao("iniciar", motivo="novo ciclo depois de voltar e ficar ativo") if hora_permitida(agora, p.hora_ini, p.hora_fim) else Decisao("nada", motivo="fora do horário")
        return Decisao("nada", motivo="cooldown" if inativo >= limite else "")

    # "voltou" = teve atividade depois do último envio (ou depois da abertura do ciclo, se nada foi enviado ainda; no esgotado, depois da décima)
    marco = int(c["exaustao_em"] or ultimo or inicio) if estado == "esgotado" else max(ultimo, inicio)
    voltou = ativ > marco
    sustentada = retorno > 0 and ativ - retorno >= p.retorno_dias * DIA

    if estado in ESTADOS_TERMINAIS:
        if retorno == 0:
            return Decisao("marcar_retorno", ativ=ativ) if voltou else Decisao("nada", motivo="ciclo parado")
        return Decisao("fechar", motivo="voltou e ficou ativo") if sustentada else Decisao("nada", motivo="ciclo parado")

    if estado == "esgotado":
        ex = int(c["exaustao_em"] or ultimo or inicio)
        if voltou and retorno == 0:
            return Decisao("marcar_retorno", ativ=ativ)
        if voltou and sustentada:
            return Decisao("fechar", motivo="voltou e ficou ativo")
        return Decisao("legado", ativ=max(ativ, ex), motivo="depois da décima: frases prontas")

    # estado == "ativo"
    if voltou and retorno == 0:
        return Decisao("marcar_retorno", ativ=ativ)
    if voltou and sustentada:
        return Decisao("fechar", motivo="voltou e ficou ativo")
    passo = int(c["proprias"]) + 1
    if passo > p.maximo:
        return Decisao("nada", motivo="sem passos restantes")
    if inativo < limite:
        return Decisao("nada", motivo="ainda ativa")
    if passo > 1 and agora < ultimo + espera_s(passo, p.intervalo_dias):
        return Decisao("nada", motivo="intervalo")
    if not hora_permitida(agora, p.hora_ini, p.hora_fim):
        return Decisao("nada", motivo="fora do horário")
    return Decisao("proprio", passo=passo)


# ------------------------------------------------------------------ o que a Kiza pode dizer (fatos REAIS, conferidos em tests/test_reengajamento.py)
# Cada tópico: (descrição segura para o prompt, palavras-âncora que precisam existir nos textos do projeto)
FATOS: dict[str, tuple[str, tuple[str, ...]]] = {
    "saude": ("Perguntar, sem cobrar, se aconteceu alguma coisa ou se a pessoa só está ocupada.", ()),
    "novidades": ("Contar UMA novidade real e recente do servidor (veja 'NOVIDADE RECENTE' abaixo) e perguntar se a pessoa já viu.", ()),
    "arcade": (
        "O Arcade: um portal no spawn leva a um salão de fliperama em penumbra com máquinas. Hoje só a máquina do Skybound está ligada.",
        ("Arcade", "fliperama", "Skybound"),
    ),
    "skybound": (
        "O Skybound: cada pessoa tem uma ilha pessoal flutuando no céu (casinha, jardim; estrelas cadentes dão Essência e o Núcleo Celeste "
        "sobe de nível). Só o dono constrói nela; visitas só olham. Menu: /vulpus:skybound.",
        ("Skybound", "ilha pessoal", "Núcleo Celeste", "Essência"),
    ),
    "the_hunter": (
        "The Hunter: a máquina já existe no Arcade, mas está 'dormindo' (ainda não abriu, é para breve). Cite só como novidade futura, NUNCA como algo que dá para jogar hoje.",
        ("The Hunter", "dormindo"),
    ),
    "construcao": ("Perguntar se a pessoa tem algum projeto ou construção em andamento (no servidor ou em outro lugar) e se quer ideias.", ()),
    "comunidade": ("Sugerir bater papo com o pessoal da comunidade no Discord ou no chat do jogo.", ()),
    "desejo": ("Perguntar se há algo que a pessoa gostaria de fazer ou ver no servidor.", ()),
    "duelos": ("Duelos rankeados (menu ou /vulpus:duelos): ELO, divisões, temporadas; /vulpus:desafiar chama alguém para um amistoso.", ("Duelos rankeados", "ELO")),
    "masmorra": ("A Masmorra: 5 andares com guardiões, pela Sala dos Portais perto do spawn.", ("Masmorra", "Sala dos Portais")),
    "clas": ("Clãs: território protegido, casa do clã, guerras e alianças, bandeira.", ("Clãs", "alianças")),
    "pets": ("Pets: máquinas de cápsulas no lobby, 7 raridades, bônus.", ("Pets", "cápsulas")),
    "habilidades": ("Habilidades (Mineração, Lenhador, Fazendeiro, Combate, PvP) e a Árvore de Talentos no site.", ("Habilidades", "Árvore de Talentos")),
    "minigames": ("Minigames: Spleef, Corrida de Raposas, Pescaria, Bedwars e Bandeira (/vulpus:minigames).", ("Spleef", "Bedwars", "Pescaria")),
    "leilao": ("O Leilão no Mercado do menu, para vender e comprar entre jogadores.", ("Leilão",)),
    "yuki": ("As quests diárias da Yuki, a raposa branca do templo no topo da montanha.", ("Yuki", "quests")),
    "eras": ("Eras: temporadas semanais com modificadores.", ("Eras",)),
    "saudade": ("Dizer com leveza que a convivência dela faz falta, sem exagero e sem cobrar.", ()),
    "porta_aberta": ("Lembrar que o servidor continua aqui, sem pressa, para quando ela quiser voltar.", ()),
}

# tópicos candidatos por passo (a escolha dentro do passo é sorteada, sem repetir o que já foi usado no ciclo)
PLANO: dict[int, tuple[str, ...]] = {
    1: ("saude",),
    2: ("novidades", "arcade"),
    3: ("skybound", "arcade", "minigames"),
    4: ("construcao", "habilidades"),
    5: ("comunidade", "clas"),
    6: ("duelos", "masmorra", "pets", "minigames", "leilao", "yuki", "eras"),
    7: ("desejo", "construcao", "comunidade"),
    8: ("the_hunter", "novidades", "pets", "skybound"),
    9: ("saudade", "porta_aberta"),
}
RE_CONSTRUCAO = re.compile(r"constru|casa|ilha|projeto|farm|base", re.IGNORECASE)


def escolher_topico(passo: int, usados: Sequence[str], fatos_pessoa: Sequence[str], rng: random.Random) -> str:
    """Tópico da mensagem `passo` (1..9): sorteia entre os do plano que ainda não foram usados neste ciclo. O 10 é sempre a despedida."""
    if passo in (3, 4, 5) and "construcao" not in usados and any(RE_CONSTRUCAO.search(f) for f in fatos_pessoa):
        return "construcao"  # ela já contou que constrói algo: vale perguntar
    pool = [t for t in PLANO.get(min(passo, 9), PLANO[9]) if t not in usados]
    if not pool:
        pool = [t for t in FATOS if t not in usados and t not in ("saude", "the_hunter")] or ["porta_aberta"]
    return rng.choice(pool)


def montar_prompt(
    nome: str, dias: int, passo: int, maximo: int, topico: str, anteriores: Sequence[str], fatos_pessoa: Sequence[str], novidade: str = "",
) -> str:
    """Instruções para o cérebro escrever UMA mensagem própria (1 a 3 balões). A persona/voz da Kiza vai no prompt de sistema."""
    despedida = passo >= maximo
    blocos = [f"Você vai mandar uma DM para {nome}, que está há {dias} dias sem falar no servidor nem jogar. Esta é a mensagem {passo} de {maximo} (palavras suas, escritas na hora)."]
    if despedida:
        blocos.append(
            "ESTA É A ÚLTIMA com palavras suas desta tentativa de reaproximação. Diga, do seu jeito, que você chegou no limite de mensagens próprias "
            "que podia mandar por enquanto e que depois disso só vai mandar as mensagens habituais; que sente um pouquinho de tristeza, sem drama; "
            "que gostaria de ver a pessoa por aqui de novo; que o VULPUS ainda tem muita coisa para descobrir; e que quando ela quiser voltar você "
            "estará por aqui. Sem cobrar, sem culpa, sem pergunta no fim, sem despedida de filme."
        )
    else:
        fato = FATOS[topico][0]
        blocos.append(f"Assunto desta mensagem: {fato}")
        if topico == "novidades" and novidade:
            blocos.append(f"NOVIDADE RECENTE (real): {novidade}")
        blocos.append(
            "Faça uma conversa que avança: não repita o assunto, a pergunta nem o jeito de começar das mensagens anteriores. "
            "No máximo uma pergunta simples, e só se couber."
        )
    if anteriores:
        blocos.append("O que você JÁ disse a esta pessoa neste ciclo (não repita nem reformule):\n" + "\n".join(f"- {a[:220]}" for a in anteriores[-9:]))
    if fatos_pessoa:
        blocos.append(f"O que você sabe de {nome}:\n" + "\n".join(f"- {f}" for f in fatos_pessoa))
    blocos.append(
        "Regras: escreva como uma amiga de verdade mandando mensagem, curta (1 a 3 balões de 1 a 2 frases), sem parecer aviso automático, sem lista, "
        "no máximo 1 emoji. NUNCA cobre presença, nunca faça a pessoa se sentir culpada, não seja carente nem dramática, não insista. "
        "Não fale só de kitsunes. Só cite coisas do servidor que estejam na descrição acima ou no que você já sabe do servidor; não invente "
        "funcionalidades, eventos, datas nem números. Sem links e sem @menções. Se for sugerir algo, sugira uma coisa só."
    )
    blocos.append("Responda como a Kiza.")
    return "\n\n".join(blocos)


# ------------------------------------------------------------------ validação do que o modelo escreveu
def _sem_acento(t: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", t.lower()) if not unicodedata.combining(c))


RE_MENCAO = re.compile(r"@(everyone|here)|<@|<#|<@&", re.IGNORECASE)
RE_LINK = re.compile(r"https?://|www\.|discord\.gg|\.com\b", re.IGNORECASE)
RE_CULPA = re.compile(
    r"\b(culpa|abandon\w*|ingrat\w*|esquec\w+ de mim|ninguem (liga|se importa)|voce precisa voltar|tem que voltar|deveria (ter )?(voltar|aparecer)|"
    r"nunca mais (volta|aparece)|me deixou)\b"
)
RE_ESTICADO = re.compile(r"(!{3,}|\?{3,}|\.{5,})")
RE_HUNTER_FUTURO = re.compile(r"\b(breve|dormindo|ainda nao|futuro|logo mais|vai chegar|vem ai|em construcao)\b")
RE_LIMITE = re.compile(r"\b(limite|palavras|mensagens?|usei)\b")
RE_VOLTA = re.compile(r"\b(volt\w*|quando (voce )?quiser|por aqui|porta|te espero|aqui)\b")


def validar_mensagem(baloes: Sequence[str], anteriores: Sequence[str], despedida: bool) -> tuple[bool, str]:
    """(ok, motivo). Barra o que o modelo não deveria ter escrito: menção, link, culpa, funcionalidade inexistente, repetição, drama."""
    if not baloes or len(baloes) > 3:
        return False, "quantidade de balões"
    juntos = " ".join(b.strip() for b in baloes)
    if len(juntos) < (60 if despedida else 12) or len(juntos) > 750 or any(len(b) > 400 for b in baloes):
        return False, "tamanho"
    sa = _sem_acento(juntos)
    if RE_MENCAO.search(juntos):
        return False, "menção"
    if RE_LINK.search(juntos):
        return False, "link"
    if RE_CULPA.search(sa):
        return False, "culpa"
    if RE_ESTICADO.search(juntos):
        return False, "drama"
    if "backrooms" in sa:
        return False, "funcionalidade inexistente (Backrooms ainda não abriu)"
    if "hunter" in sa and not RE_HUNTER_FUTURO.search(sa):
        return False, "The Hunter ainda não é jogável"
    for ant in anteriores:
        if parecido(juntos, ant) or sa[:28] == _sem_acento(ant)[:28]:
            return False, "repetição"
    if despedida:
        if "?" in juntos:
            return False, "a despedida não termina em pergunta"
        if not (RE_LIMITE.search(sa) and RE_VOLTA.search(sa)):
            return False, "a despedida precisa falar do limite e da porta aberta"
    elif re.search(r"\b(ultima mensagem|limite d[eao]s? mensagens?|todas as (minhas )?palavras|usei todas)\b", sa):
        return False, "despedida antes da hora"
    return True, ""


def bolhas_do_texto(texto: str) -> list[str]:
    """Texto guardado no ciclo (balões separados por ' / ') de volta para a lista de balões."""
    return [b.strip() for b in texto.split(" / ") if b.strip()]


def novidade_recente(changelog_mc: Sequence[Sequence[str]]) -> str:
    """Título da novidade mais nova do Minecraft (changelog do addon), sem markdown, para a Kiza comentar."""
    for item in changelog_mc:
        titulo = str(item[1]) if len(item) > 1 else ""
        limpo = re.sub(r"[*`_]", "", titulo).strip()
        if limpo:
            return limpo
    return ""
