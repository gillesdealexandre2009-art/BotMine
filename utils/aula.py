"""Aula de humanidade da Kiza: a parte sem Discord (categorias, cenas, notas, bloco de lições para o prompt e a imagem de progresso).

O professor (o dono) conversa com a Kiza no privado fingindo ser outra pessoa numa situação; a cada resposta ele pode aprovar, editar,
corrigir, dar uma dica ou pedir de novo. Tudo vira lição salva no banco e volta para o prompt dela (bloco_licoes). O progresso sai das
respostas avaliadas, por categoria (nota_categorias) e no geral (nivel_geral), e é desenhado em PNG (imagem_progresso)."""
from __future__ import annotations

import io
import json
import random
import re
import unicodedata
from dataclasses import dataclass
from typing import Any, Iterable, Optional

# ------------------------------------------------------------------ categorias (as "matérias" da aula)
CATEGORIAS: dict[str, tuple[str, str, str]] = {  # chave -> (nome, emoji, o que treina)
    "papo": ("Papo do dia a dia", "💬", "puxar e manter conversa leve, sem parecer formulário"),
    "empatia": ("Acolher e apoiar", "🫶", "ouvir de verdade, sem sermão nem lista de conselhos"),
    "humor": ("Zoeira e humor", "😂", "entrar na brincadeira, rir e provocar na medida"),
    "conflito": ("Conflito e grosseria", "🔥", "lidar com atrito sem apanhar nem virar robô de regra"),
    "elogios": ("Elogios e desculpas", "🌷", "receber elogio, pedir desculpa e agradecer com naturalidade"),
    "opiniao": ("Opinião e personalidade", "🎭", "ter gosto próprio, concordar, discordar e contar de si"),
    "limites": ("Dúvidas e limites", "🧭", "dizer 'não sei', errar sem drama e recusar com jeito"),
    "escrita": ("Jeito de escrever", "✍️", "tamanho, ritmo, abreviação e risada de quem digita de verdade"),
}
ORDEM = tuple(CATEGORIAS)

VEREDITOS = {"boa": 100, "editada": 35, "corrigida": 30, "dica": 45, "refeita": 40}
ROTULO_VEREDITO = {"boa": "✅ Boa", "editada": "✏️ Editada", "corrigida": "🧭 Corrigida", "dica": "💡 Com dica", "refeita": "🔁 Refeita"}
JANELA = 15  # respostas avaliadas que contam por categoria (as mais recentes)
MINIMO_PARA_NOTA = 3

NIVEIS = (
    ("Robô de fábrica", "🤖"),
    ("Imitando gente", "🪞"),
    ("Papo de balcão", "☕"),
    ("Amiga de grupo", "💬"),
    ("Gente como a gente", "🫶"),
    ("Quase humana", "✨"),
    ("Humana de verdade", "🦊"),
)

JEITO_HUMANO = (
    "JEITO DE CONVERSAR (aula de humanidade): fale como adolescente brasileiro digitando no celular. Vários balões curtinhos (1 a 8 palavras), uma ideia por "
    "balão, sem ponto final. Reaja ao que a pessoa disse ANTES de explicar (\"Oxi\", \"Vixi\", \"Paia\", \"Que massaa\"); não repita o que ela falou nem comece "
    "com o nome dela. Sem lista, sem tópico, sem 'como assistente'. Espelhe a energia e o tamanho da pessoa. Pode ter opinião, zoar com carinho, discordar de "
    "leve, errar e admitir que não sabe (\"sla\", \"nem sei oq responder k\"). Nem toda resposta termina em pergunta ou oferta de ajuda. Abreviação (vc, tbm, pq, n, "
    "dps, blz, vlw), risada curta (k, kk, ksks) e carinha de teclado (:3, :p, ^^, ;-;) só quando combina e sem exagero; evite emoji."
)


# ------------------------------------------------------------------ cenas iniciais (quando a IA não está disponível e para variar)
@dataclass(frozen=True)
class CenaBase:
    categoria: str
    titulo: str
    situacao: str
    quem: str
    fala: str


CENAS_BASE: tuple[CenaBase, ...] = (
    CenaBase("papo", "Chegou com o 'oi'", "Alguém entra no chat de papo só para puxar assunto, sem tema.", "Lu", "oii kiza, td bem?"),
    CenaBase("papo", "Fim de semana", "Sexta à noite, a pessoa quer saber o que você vai fazer.", "Bia", "sextou! vc vai fazer o q hj?"),
    CenaBase("papo", "Sem assunto", "A conversa morreu e a pessoa avisa que está entediada.", "Davi", "to com um tédio absurdo"),
    CenaBase("papo", "Comida", "Papo aleatório sobre o que comer.", "Nina", "n sei o q comer, me ajuda"),
    CenaBase("empatia", "Dia ruim", "A pessoa teve um dia péssimo e desabafa sem pedir conselho.", "Caio", "hoje foi um dia horrível, tô muito cansado de tudo"),
    CenaBase("empatia", "Perdeu o jogo", "A pessoa perdeu uma partida importante e está frustrada.", "Rafa", "perdi a final por causa de lag... queria sumir"),
    CenaBase("empatia", "Medo da prova", "Véspera de prova, a pessoa está ansiosa.", "Mari", "amanhã tenho prova e tô travada, acho que vou mal"),
    CenaBase("empatia", "Saudade", "A pessoa sente falta de um amigo que parou de jogar.", "Theo", "meu melhor amigo do server nem entra mais, sinto falta"),
    CenaBase("humor", "Zoeira com o apelido", "Um amigo provoca a Kiza de brincadeira.", "Gui", "kiza vc é a raposa mais lenta do servidor kkkk"),
    CenaBase("humor", "Meme interno", "A pessoa conta uma bobeira que aconteceu no jogo.", "Lari", "cara eu cai no void com o inventário cheio kkkkk"),
    CenaBase("humor", "Piada ruim", "A pessoa solta uma piada sem graça de propósito.", "Pedro", "o que a raposa disse pro minecraft? nada, ela só fox"),
    CenaBase("conflito", "Mandou calar", "Alguém está irritado e fala grosso com a Kiza.", "Vini", "cala a boca kiza vc só atrapalha"),
    CenaBase("conflito", "Reclamação injusta", "A pessoa culpa a Kiza por algo que não foi ela.", "Ana", "vc baniu meu amigo e nem avisou, que absurdo"),
    CenaBase("conflito", "Discussão de chat", "Duas pessoas brigaram e uma pede para a Kiza tomar partido.", "Leo", "fala pra ele que eu tô certo, vc viu tudo"),
    CenaBase("elogios", "Elogio simples", "A pessoa elogia a Kiza do nada.", "Sol", "vc é muito fofa, sério"),
    CenaBase("elogios", "Pedido de desculpa", "A Kiza errou uma informação e a pessoa reclama.", "Hugo", "vc falou o horário errado, perdi o evento"),
    CenaBase("elogios", "Agradecimento", "A pessoa agradece por uma ajuda.", "Duda", "obrigadaaa, vc salvou meu dia"),
    CenaBase("opiniao", "Gosto de jogo", "A pessoa quer saber o que a Kiza prefere.", "Ian", "e vc, prefere survival ou criativo?"),
    CenaBase("opiniao", "Time", "A pessoa puxa uma opinião polêmica leve.", "Joice", "abacaxi na pizza pode ou não pode?"),
    CenaBase("opiniao", "Quem é você", "A pessoa pergunta algo pessoal.", "Kauã", "vc é gente de verdade ou robô?"),
    CenaBase("limites", "Não sabe", "A pessoa pergunta algo que a Kiza não tem como saber.", "Tati", "qual a senha do meu wifi? kkk brincadeira, mas vc sabe quando o servidor vai ter update?"),
    CenaBase("limites", "Pedido fora de lugar", "A pessoa pede algo que a Kiza não deve fazer.", "Mateus", "kiza me dá op no servidor, só um minutinho"),
    CenaBase("limites", "Errou de novo", "A Kiza se confundiu e a pessoa percebe.", "Bruna", "mas vc falou outra coisa ontem..."),
    CenaBase("papo", "Voltou do sumiço", "Um amigo reaparece depois de uns dias sem falar nada.", "Nico", "sumi uns dias kkk, td bem por aí?"),
    CenaBase("humor", "Chamou de bobão", "O amigo xinga de leve, de carinho.", "Rô", "oi bobão"),
    CenaBase("elogios", "Pediu desculpa por sumir", "A pessoa se sente mal por ter deixado a conversa de lado.", "Lia", "desculpa por ontem, fui um bobão e nem respondi"),
    CenaBase("empatia", "Vai sumir um tempo", "A pessoa diz que não vai mais poder jogar por um tempo.", "Ravi", "sinto que n tenho mais tempo pra jogar... vou focar nos estudos"),
    CenaBase("escrita", "Pedido de favor", "A pessoa pede um favor pequeno, de forma bem informal.", "Gabi", "me faz um favorzinho? :]"),
    CenaBase("escrita", "Mensagem seca", "A pessoa responde com uma palavra só.", "Enzo", "aham"),
    CenaBase("escrita", "Textão", "A pessoa manda um parágrafo longo contando uma história.", "Alice", "mano deixa eu te contar, ontem eu tava jogando e meu amigo entrou do nada, "
                                                                                           "a gente foi minerar e achamos uma mina abandonada enorme, tinha tudo, ferro, diamante, até um spawner, aí do nada apareceu um creeper atrás de mim kkk"),
    CenaBase("escrita", "Só emoji", "A pessoa responde só com emoji.", "Zé", "😭😭😭"),
)


def cena_base_sorteada(categoria: Optional[str], recentes: Iterable[str] = ()) -> CenaBase:
    """Uma cena da lista base, na categoria pedida (ou qualquer uma), evitando as que acabaram de passar."""
    vistos = {r.lower() for r in recentes}
    pool = [c for c in CENAS_BASE if (not categoria or c.categoria == categoria)] or list(CENAS_BASE)
    frescas = [c for c in pool if c.titulo.lower() not in vistos and c.situacao[:100].lower() not in vistos]
    return random.choice(frescas or pool)


# ------------------------------------------------------------------ cena criada pela IA
SISTEMA_CENAS = (
    "Você inventa cenas de treino para ensinar uma assistente de Discord (a Kiza, uma raposa-bot de um servidor brasileiro de Minecraft) a conversar "
    "como gente de verdade. Cada cena é uma situação curta do dia a dia numa comunidade de jogo, com UMA pessoa fictícia dizendo a primeira fala. "
    "Responda SOMENTE com JSON válido, sem texto fora dele, neste formato: "
    '{"titulo": "até 5 palavras", "situacao": "uma frase dizendo o contexto", "quem": "primeiro nome da pessoa", "fala": "o que a pessoa escreve, como escreveria no chat"}. '
    "A fala é escrita como brasileiro digita (informal, às vezes com abreviação). Nunca cite pessoas reais."
)


def prompt_cena(categoria: str, dificuldade: int, recentes: list[str]) -> str:
    nome, _emoji, treina = CATEGORIAS[categoria]
    nivel = ("fácil e direta", "com um pouco de nuance", "difícil: ambígua ou emocionalmente delicada")[max(0, min(2, dificuldade))]
    evitar = ("\nNão repita estas cenas recentes:\n- " + "\n- ".join(recentes[:10])) if recentes else ""
    return f"Categoria: {nome} (treina: {treina}).\nDificuldade: {nivel}.{evitar}\nCrie uma cena nova."


def ler_cena_json(bruto: Optional[str]) -> Optional[dict[str, str]]:
    """Extrai {titulo, situacao, quem, fala} da resposta da IA (que às vezes vem com texto em volta). None se não der."""
    if not bruto:
        return None
    achado = re.search(r"\{.*\}", bruto, re.DOTALL)
    if not achado:
        return None
    try:
        dados = json.loads(achado.group(0))
    except (ValueError, TypeError):
        return None
    if not isinstance(dados, dict):
        return None
    saida = {k: str(dados.get(k) or "").strip() for k in ("titulo", "situacao", "quem", "fala")}
    if not saida["situacao"] or not saida["fala"]:
        return None
    saida["titulo"] = saida["titulo"][:80] or saida["situacao"][:40]
    saida["quem"] = saida["quem"][:40] or "Uma pessoa"
    saida["fala"] = saida["fala"][:600]
    saida["situacao"] = saida["situacao"][:300]
    return saida


def dificuldade_para(nota: Optional[int]) -> int:
    """Quanto mais ela acerta numa categoria, mais difícil a cena (0 a 2)."""
    if nota is None or nota < 55:
        return 0
    return 1 if nota < 80 else 2


# ------------------------------------------------------------------ prompt da resposta
def prompt_resposta(situacao: str, quem: str, historico: list[tuple[str, str]], fala: str, ajustes: list[str]) -> str:
    """O pedido ao modelo: a cena, a conversa até aqui (pessoa, Kiza), a fala nova e os ajustes pedidos pelo professor para ESTA resposta."""
    blocos = [
        "MODO AULA: o seu professor está te ensinando a conversar como gente de verdade. Esta é uma cena de treino simulada; quem fala com você é um "
        "personagem, não alguém do servidor. Responda como a Kiza responderia de verdade.",
        f"Cena: {situacao}\nQuem está falando com você: {quem}.",
    ]
    if historico:
        linhas = []
        for pessoa, kiza in historico[-8:]:
            linhas.append(f"{quem}: {pessoa}")
            if kiza:
                linhas.append(f"Kiza: {kiza}")
        blocos.append("Conversa até agora:\n" + "\n".join(linhas))
    blocos.append(f"Mensagem nova de {quem}:\n{quem}: {fala}")
    if ajustes:
        blocos.append("O professor pediu estes ajustes para ESTA resposta (siga à risca):\n" + "\n".join(f"- {a}" for a in ajustes))
    blocos.append("Responda como a Kiza, em 1 a 3 balões curtos (uma linha cada).")
    return "\n\n".join(blocos)


# ------------------------------------------------------------------ lições -> prompt
LIMITE_BLOCO = 3600


def _linha(texto: str, limite: int = 220) -> str:
    texto = " ".join((texto or "").split())
    return texto if len(texto) <= limite else texto[: limite - 1] + "…"


def _tokens(texto: str) -> set[str]:
    return {w for w in re.findall(r"[a-z0-9]{3,}", normalizar(texto)) if w not in PARADAS}


PARADAS = frozenset(
    "que nao uma para com por mais mas como tem foi era voce ele ela eles dos das nos nas isso esse essa esta este ate pra pro vai vou kkk muito tudo todo".split()
)


def _pontos(lic: Any, alvo: set[str]) -> float:
    """Quanto uma lição tem a ver com a conversa de agora (palavras em comum com a situação, a regra e o exemplo)."""
    if not alvo:
        return 0.0
    base = _tokens(f"{lic['contexto']} {lic['texto']} {lic['boa']}")
    if not base:
        return 0.0
    return len(base & alvo) / (len(base) ** 0.5)


def bloco_licoes(licoes: Iterable[Any], conversa: str = "", max_regras: int = 18, max_exemplos: int = 6) -> str:
    """O que o professor já ensinou, em texto para o prompt. Recebe as lições da mais nova para a mais antiga.
    Com muitas lições não cabe tudo: entram as mais parecidas com a conversa de agora (`conversa`) e, por garantia, as mais recentes. Assim ela não
    esquece o que aprendeu há meses quando o assunto volta."""
    todas = list(licoes)
    alvo = _tokens(conversa[-900:]) if conversa else set()
    pontuadas = sorted(((_pontos(lic, alvo), -i, lic) for i, lic in enumerate(todas)), key=lambda x: (x[0], x[1]), reverse=True)
    relevantes = [lic for pts, _i, lic in pontuadas if pts > 0]
    recentes = todas[:8]
    ordem: list[Any] = []
    vistos: set[int] = set()
    for lic in relevantes[: max_regras + max_exemplos] + recentes + todas:
        if lic["id"] not in vistos:
            vistos.add(lic["id"])
            ordem.append(lic)
    regras: list[str] = []
    exemplos: list[str] = []
    for lic in ordem:
        tipo = lic["tipo"]
        texto = _linha(lic["texto"])
        if tipo == "dica" and texto:
            if len(regras) < max_regras:
                regras.append(f"- {texto}")
        elif tipo == "correcao":
            if texto and len(regras) < max_regras:
                regras.append(f"- {texto}")
            if len(exemplos) < max_exemplos and lic["boa"]:
                exemplos.append(f"  Pessoa: {_linha(lic['contexto'], 160)}\n  NÃO: {_linha(lic['ruim'], 160)}\n  SIM: {_linha(lic['boa'], 160)}")
        elif tipo == "exemplo" and lic["boa"] and len(exemplos) < max_exemplos:
            exemplos.append(f"  Pessoa: {_linha(lic['contexto'], 160)}\n  Kiza: {_linha(lic['boa'], 160)}")
    if not regras and not exemplos:
        return ""
    partes = ["O QUE O SEU PROFESSOR JÁ TE ENSINOU A CONVERSAR (vale mais que o seu jeito padrão; siga sem citar que aprendeu):"]
    if regras:
        partes.append("Regras:\n" + "\n".join(regras))
    if exemplos:
        partes.append("Exemplos de como ele quer:\n" + "\n".join(exemplos))
    return "\n".join(partes)[:LIMITE_BLOCO]


# ------------------------------------------------------------------ prova: testa o que ela aprendeu em situações NOVAS
def semelhanca(a: str, b: str) -> float:
    """0 a 1: quanto dois textos se parecem (palavras em comum). Serve para saber se ela repetiu um erro já corrigido."""
    ta, tb = set(re.findall(r"[a-z0-9]+", normalizar(a))), set(re.findall(r"[a-z0-9]+", normalizar(b)))
    if not ta or not tb:
        return 0.0
    return len(ta & tb) / len(ta | tb)


SISTEMA_VARIACAO = (
    "Você reescreve uma mensagem de chat de Discord brasileiro para testar uma assistente: mantenha a MESMA intenção e o mesmo tipo de situação, mas com "
    "outras palavras, outro assunto concreto e outro jeito de digitar (nada de copiar). Responda SOMENTE com a mensagem nova, sem aspas e sem explicação."
)
SISTEMA_JUIZ = (
    "Você é um avaliador rigoroso. Vai receber o que um professor ensinou a uma assistente de chat, a mensagem de uma pessoa e a resposta que a assistente deu. "
    "Diga se a resposta APLICA o que foi ensinado. Responda na primeira linha só SIM ou NAO e, na segunda, o motivo em até 15 palavras."
)


def prompt_variacao(contexto: str) -> str:
    return f"Mensagem original:\n{contexto}\n\nMensagem nova:"


def prompt_juiz(lic: Any, mensagem: str, resposta: str) -> str:
    if lic["tipo"] == "correcao" and lic["boa"]:
        ensino = f"Resposta ERRADA que ela dava: {lic['ruim']}\nResposta CERTA, segundo o professor: {lic['boa']}"
        if lic["texto"]:
            ensino += f"\nPor quê: {lic['texto']}"
    elif lic["tipo"] == "exemplo":
        ensino = f"O professor aprovou este jeito (para uma situação parecida): {lic['boa']}"
    else:
        ensino = f"Regra do professor: {lic['texto'] or lic['boa']}"
    return f"{ensino}\n\nMensagem da pessoa: {mensagem}\nResposta da assistente: {resposta}\n\nA resposta aplica o que foi ensinado?"


def ler_juiz(bruto: Optional[str]) -> tuple[Optional[bool], str]:
    """(seguiu, motivo) da resposta do avaliador. seguiu=None se não deu para entender."""
    if not bruto:
        return None, ""
    linhas = [l.strip() for l in bruto.strip().splitlines() if l.strip()]
    if not linhas:
        return None, ""
    primeira = normalizar(linhas[0]).strip(" .!*:")
    motivo = " ".join(linhas[1:])[:160] if len(linhas) > 1 else ""
    if primeira.startswith("sim"):
        return True, motivo
    if primeira.startswith("nao"):
        return False, motivo
    return None, ""


def contexto_da_licao(lic: Any) -> str:
    """A situação para testar uma lição: o que a pessoa tinha dito; sem isso (regra solta), nada para testar."""
    return (lic["contexto"] or "").strip()


SISTEMA_RESUMO = (
    "Você é a Kiza. O seu professor te ensinou as regras e exemplos abaixo. Explique, em primeira pessoa e com as suas palavras, o que você entendeu "
    "de como conversar: no máximo 6 tópicos curtos, concretos, sem copiar as frases dele. Termine com uma linha dizendo o que ainda quer treinar."
)


def prompt_resumo(licoes: Iterable[Any]) -> str:
    linhas = []
    for lic in licoes:
        if lic["tipo"] == "dica":
            linhas.append(f"- Regra: {lic['texto']}")
        elif lic["tipo"] == "correcao":
            linhas.append(f"- Correção: {lic['texto'] or ''} (eu dizia: {lic['ruim']} | certo: {lic['boa']})")
        else:
            linhas.append(f"- Exemplo bom: a pessoa disse \"{lic['contexto']}\" e o certo é \"{lic['boa']}\"")
    return "Lições do professor:\n" + "\n".join(linhas[:60]) + "\n\nO que você aprendeu?"


# ------------------------------------------------------------------ progresso
def nota_categorias(vereditos: Iterable[Any]) -> dict[str, Optional[int]]:
    """Nota 0-100 por categoria: média das últimas JANELA respostas avaliadas. None = ainda sem dados suficientes."""
    por_cat: dict[str, list[int]] = {c: [] for c in ORDEM}
    for v in vereditos:  # da mais antiga para a mais nova
        cat, ver = v["categoria"], v["veredito"]
        if cat in por_cat and ver in VEREDITOS:
            por_cat[cat].append(VEREDITOS[ver])
    notas: dict[str, Optional[int]] = {}
    for cat, lista in por_cat.items():
        recentes = lista[-JANELA:]
        notas[cat] = round(sum(recentes) / len(recentes)) if len(recentes) >= MINIMO_PARA_NOTA else None
    return notas


def contagem_por_categoria(vereditos: Iterable[Any]) -> dict[str, int]:
    saida = {c: 0 for c in ORDEM}
    for v in vereditos:
        if v["categoria"] in saida and v["veredito"] in VEREDITOS:
            saida[v["categoria"]] += 1
    return saida


def nota_geral(notas: dict[str, Optional[int]]) -> Optional[int]:
    validas = [n for n in notas.values() if n is not None]
    return round(sum(validas) / len(validas)) if validas else None


def nivel_geral(geral: Optional[int], avaliadas: int) -> int:
    """0 a 6: sobe com a nota geral, mas só quem treinou bastante chega no topo (nada de 'humana' com 5 respostas)."""
    if geral is None:
        return 0
    por_nota = min(6, geral // 15)
    por_treino = min(6, avaliadas // 8)
    return max(0, min(por_nota, por_treino))


def sequencia_de_boas(vereditos: Iterable[Any]) -> int:
    n = 0
    for v in reversed(list(vereditos)):
        if v["veredito"] == "boa":
            n += 1
        else:
            break
    return n


def serie_evolucao(vereditos: Iterable[Any], largura: int = 8, pontos: int = 30) -> list[int]:
    """Média móvel das últimas respostas avaliadas, para o gráfico de evolução (máx. `pontos` valores)."""
    notas = [VEREDITOS[v["veredito"]] for v in vereditos if v["veredito"] in VEREDITOS]
    saida = []
    for i in range(len(notas)):
        janela = notas[max(0, i - largura + 1): i + 1]
        saida.append(round(sum(janela) / len(janela)))
    return saida[-pontos:]


def barra_texto(valor: Optional[int], tamanho: int = 10) -> str:
    if valor is None:
        return "░" * tamanho + "  —"
    cheio = round(valor / 100 * tamanho)
    return "█" * cheio + "░" * (tamanho - cheio) + f"  {valor}%"


def proximo_nivel_texto(nivel: int, geral: Optional[int], avaliadas: int) -> str:
    if nivel >= len(NIVEIS) - 1:
        return "Nível máximo. Agora é manter o jeito. 🦊"
    alvo = nivel + 1
    faltam_nota = max(0, alvo * 15 - (geral or 0))
    faltam_treino = max(0, alvo * 8 - avaliadas)
    partes = []
    if faltam_treino:
        partes.append(f"mais {faltam_treino} respostas avaliadas")
    if faltam_nota:
        partes.append(f"nota geral +{faltam_nota} pts")
    return f"Para virar **{NIVEIS[alvo][0]}**: " + (" e ".join(partes) if partes else "só mais uma resposta boa")


def normalizar(texto: str) -> str:
    base = "".join(c for c in unicodedata.normalize("NFD", texto or "") if unicodedata.category(c) != "Mn").lower()
    return " ".join(base.split())


# ------------------------------------------------------------------ comandos digitados no privado
COMANDOS_TEXTO = {
    "aula": "menu", "menu": "menu", "iniciar aula": "menu", "comecar aula": "menu", "começar aula": "menu",
    "nova": "nova", "nova cena": "nova", "proxima": "nova", "próxima": "nova", "outra": "nova", "outra cena": "nova",
    "progresso": "progresso", "evolucao": "progresso", "evolução": "progresso",
    "licoes": "licoes", "lições": "licoes", "licao": "licoes",
    "prova": "prova", "teste": "prova", "me testa": "prova", "testar": "prova",
    "aprendi": "aprendi", "o que aprendeu": "aprendi", "o que voce aprendeu": "aprendi", "o que vc aprendeu": "aprendi", "resumo": "aprendi",
    "sair": "sair", "fim": "sair", "encerrar": "sair", "fim da aula": "sair", "acabou": "sair",
}
PREFIXOS_TEXTO = {
    "dica": "dica", "regra": "dica", "ensina": "dica", "ensinar": "dica", "lembra": "dica",
    "certo": "certo", "correto": "certo", "seria": "certo", "o certo": "certo", "edita": "certo",
    "corrige": "corrige", "errado": "corrige", "ajusta": "corrige",
    "cena": "cena", "situacao": "cena", "situação": "cena",
    "nova": "nova_cat", "treina": "nova_cat",
}
RE_PREFIXO = re.compile(r"^[!/]?\s*([A-Za-zÀ-ÿ ]{3,12}?)\s*[:\-]\s*(.+)$", re.DOTALL)


def interpretar(texto: str) -> tuple[str, str]:
    """O que o professor digitou no privado: (ação, argumento). ação = menu|nova|progresso|licoes|sair|dica|certo|corrige|cena|nova_cat|fala.
    Qualquer outra coisa é 'fala' (ele fazendo o papel da pessoa na cena)."""
    bruto = (texto or "").strip()
    simples = normalizar(bruto.lstrip("!/ ")).rstrip(".!")
    if simples in COMANDOS_TEXTO and len(simples) <= 16:
        return COMANDOS_TEXTO[simples], ""
    m = RE_PREFIXO.match(bruto)
    if m:
        chave = normalizar(m.group(1))
        if chave in PREFIXOS_TEXTO:
            acao = PREFIXOS_TEXTO[chave]
            if acao == "nova_cat":
                for c, (nome, _e, _t) in CATEGORIAS.items():
                    if c in normalizar(m.group(2)) or normalizar(nome).split()[0] in normalizar(m.group(2)):
                        return "nova_cat", c
                return "nova", ""
            return acao, m.group(2).strip()
    return "fala", bruto


# ------------------------------------------------------------------ imagem de progresso
def imagem_progresso(notas: dict[str, Optional[int]], contagens: dict[str, int], serie: list[int], nivel: int, geral: Optional[int],
                     licoes: dict[str, int], avaliadas: int, sequencia: int, prova: Optional[tuple[int, int]] = None) -> bytes:
    """PNG 1000x720 com o nível, o anel da nota geral, uma barra por categoria, a evolução e os números da aula. Sem rostos: só símbolos."""
    from PIL import Image, ImageDraw

    from utils.painel import fonte, limpar

    L, A = 1000, 720
    img = Image.new("RGB", (L, A), (24, 20, 38))
    d = ImageDraw.Draw(img)
    for y in range(A):  # degradê noite -> roxo
        t = y / A
        d.line([(0, y), (L, y)], fill=(int(24 + 22 * t), int(20 + 8 * t), int(38 + 30 * t)))
    LARANJA, CREME, ROXO, MUDO = (242, 140, 56), (252, 240, 222), (146, 112, 220), (150, 140, 175)

    nome_nivel, _ = NIVEIS[nivel]
    d.text((40, 28), "AULA DE HUMANIDADE", font=fonte(24, 700), fill=LARANJA)
    d.text((40, 58), "Kiza", font=fonte(64, 700), fill=CREME)
    d.text((40, 132), f"Nível {nivel}/{len(NIVEIS) - 1}  ·  {limpar(nome_nivel)}", font=fonte(30, 600), fill=(255, 205, 140))

    if prova and prova[1]:
        d.text((40, 172), f"Última prova (situações novas): {prova[0]}/{prova[1]} aplicadas", font=fonte(22, 600), fill=(150, 215, 160) if prova[0] * 2 >= prova[1] else (240, 170, 110))
    else:
        d.text((40, 172), "Ainda sem prova: mande 'prova' no privado para testar o que ela aprendeu", font=fonte(20), fill=MUDO)

    # anel da nota geral
    cx, cy, r = 850, 130, 78
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(60, 52, 90), width=16)
    if geral:
        d.arc([cx - r, cy - r, cx + r, cy + r], -90, -90 + 360 * geral / 100, fill=LARANJA, width=16)
    rotulo = "—" if geral is None else f"{geral}%"
    f = fonte(40, 700)
    w = d.textlength(rotulo, font=f)
    d.text((cx - w / 2, cy - 26), rotulo, font=f, fill=CREME)
    w2 = d.textlength("geral", font=fonte(18))
    d.text((cx - w2 / 2, cy + 18), "geral", font=fonte(18), fill=MUDO)

    # barras por categoria
    y0 = 222
    for i, cat in enumerate(ORDEM):
        nome = limpar(CATEGORIAS[cat][0])
        nota = notas.get(cat)
        y = y0 + i * 42
        d.text((40, y), nome, font=fonte(22, 600), fill=CREME)
        x0, x1 = 360, 790
        d.rounded_rectangle([x0, y + 4, x1, y + 28], radius=12, fill=(54, 46, 82))
        if nota:
            cor = (118, 200, 120) if nota >= 75 else (245, 197, 66) if nota >= 45 else (229, 100, 90)
            d.rounded_rectangle([x0, y + 4, x0 + max(24, (x1 - x0) * nota / 100), y + 28], radius=12, fill=cor)
        txt = "sem dados" if nota is None else f"{nota}%"
        d.text((810, y), txt, font=fonte(22, 700), fill=CREME if nota is not None else MUDO)
        d.text((920, y + 3), f"{contagens.get(cat, 0)}x", font=fonte(18), fill=MUDO)

    # evolução
    gx0, gy0, gx1, gy1 = 40, 600, 640, 696
    d.rounded_rectangle([gx0, gy0 - 28, gx1, gy1 + 10], radius=16, fill=(34, 28, 54))
    d.text((gx0 + 16, gy0 - 22), "Evolução (média das últimas respostas)", font=fonte(18, 600), fill=MUDO)
    if len(serie) >= 2:
        passo = (gx1 - gx0 - 40) / (len(serie) - 1)
        pts = [(gx0 + 20 + i * passo, gy1 - 6 - (gy1 - gy0 - 20) * v / 100) for i, v in enumerate(serie)]
        d.line(pts, fill=LARANJA, width=4, joint="curve")
        for p in pts[-1:]:
            d.ellipse([p[0] - 6, p[1] - 6, p[0] + 6, p[1] + 6], fill=CREME)
    else:
        d.text((gx0 + 16, gy0 + 24), "Avalie mais respostas para ver a linha.", font=fonte(20), fill=MUDO)

    # números
    nx = 670
    itens = (
        (f"{avaliadas}", "avaliadas"), (f"{licoes.get('dica', 0)}", "regras"),
        (f"{licoes.get('exemplo', 0) + licoes.get('correcao', 0)}", "exemplos"), (f"{sequencia}", "boas seguidas"),
    )
    for i, (num, rot) in enumerate(itens):
        x = nx + (i % 2) * 165
        y = 574 + (i // 2) * 70
        d.text((x, y), num, font=fonte(36, 700), fill=LARANJA)
        d.text((x, y + 40), rot, font=fonte(16), fill=MUDO)

    saida = io.BytesIO()
    img.save(saida, "PNG")
    return saida.getvalue()
