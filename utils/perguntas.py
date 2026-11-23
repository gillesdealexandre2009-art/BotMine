"""Perguntas do dia (sem IA, custo zero): banco curado de perguntas GERAIS (jogos, música, comida, "prefere..."), não só de Minecraft.

Regras puras (sem Discord): escolha sem repetir as últimas, horário de silêncio e contagem de votos.
"""
from __future__ import annotations

import random
from typing import Optional

# (tema, pergunta, opções de 2 a 4). O id da pergunta é o índice na lista: nunca reordenar, só acrescentar no fim.
BANCO: list[tuple[str, str, tuple[str, ...]]] = [
    ("prefere", "O que você prefere?", ("Pizza 🍕", "Hambúrguer 🍔")),
    ("prefere", "Dormir até tarde ou acordar cedo?", ("Dormir até tarde 😴", "Acordar cedo ☀️")),
    ("prefere", "Praia ou montanha?", ("Praia 🏖️", "Montanha ⛰️")),
    ("prefere", "Gatos ou cachorros?", ("Gatos 🐱", "Cachorros 🐶")),
    ("prefere", "Verão ou inverno?", ("Verão 🌞", "Inverno ❄️")),
    ("prefere", "Chocolate ao leite ou chocolate branco?", ("Ao leite 🍫", "Branco 🤍")),
    ("prefere", "Jogar sozinho ou com amigos?", ("Sozinho 🎮", "Com amigos 👯")),
    ("prefere", "Café ou chá?", ("Café ☕", "Chá 🍵")),
    ("prefere", "Ler um livro ou assistir ao filme dele?", ("Ler 📖", "Assistir 🎬")),
    ("prefere", "Doce ou salgado?", ("Doce 🍰", "Salgado 🧀")),
    ("prefere", "Noite ou manhã?", ("Noite 🌙", "Manhã 🌅")),
    ("prefere", "Superpoder: voar ou ficar invisível?", ("Voar 🕊️", "Invisível 👻")),
    ("jogos", "Que tipo de jogo você mais curte?", ("Aventura 🗺️", "Construção 🧱", "Tiro/ação 🔫", "Corrida 🏎️")),
    ("jogos", "Onde você mais joga?", ("Celular 📱", "Computador 💻", "Console 🎮")),
    ("jogos", "Você gosta mais de jogos de…", ("Terror 😱", "Fofos 🌸", "Competitivos 🏆", "Relaxantes 🍃")),
    ("jogos", "Prefere um jogo que…", ("Conta uma história 📚", "Deixa criar à vontade 🛠️")),
    ("jogos", "Final de semana ideal de jogo:", ("Maratona de um jogo só", "Jogar vários um pouquinho")),
    ("musica", "Qual estilo toca mais na sua playlist?", ("Pop 🎤", "Rock 🎸", "Funk/Rap 🎧", "Sertanejo/MPB 🪕")),
    ("musica", "Ouvir música enquanto joga ou jogar no silêncio?", ("Com música 🎶", "No silêncio 🤫")),
    ("musica", "Canta no chuveiro?", ("Canto alto 🚿", "Só cantarolo", "Nunca 😅")),
    ("comida", "Qual é a melhor sobremesa?", ("Sorvete 🍨", "Bolo 🍰", "Pudim 🍮", "Brigadeiro 🍫")),
    ("comida", "Qual é o melhor café da manhã?", ("Pão com manteiga 🥖", "Cuscuz/tapioca 🌽", "Frutas 🍓", "Só café ☕")),
    ("comida", "Pizza com…", ("Calabresa", "Frango com catupiry", "Quatro queijos", "Doce (chocolate)")),
    ("comida", "Comida de domingo:", ("Macarronada 🍝", "Churrasco 🥩", "Feijoada 🍲", "Lanche 🍔")),
    ("curiosidade", "Qual é o seu animal favorito?", ("Raposa 🦊", "Gato 🐱", "Cachorro 🐶", "Outro 🐾")),
    ("curiosidade", "Qual é o seu horário mais ativo?", ("Manhã", "Tarde", "Noite", "Madrugada")),
    ("curiosidade", "Você é mais…", ("Coruja 🦉", "Galo 🐓")),
    ("curiosidade", "Qual é a sua estação favorita?", ("Primavera 🌸", "Verão 🌞", "Outono 🍂", "Inverno ❄️")),
    ("curiosidade", "Quanto tempo de tela por dia (sendo sincero)?", ("Menos de 3 h", "3 a 6 h", "Mais de 6 h 😅")),
    ("curiosidade", "Fim de semana ideal:", ("Em casa descansando 🛋️", "Saindo com a galera 🎉", "Jogando 🎮", "Viajando ✈️")),
    ("prefere", "Aprender uma coisa nova hoje: um instrumento ou um idioma?", ("Instrumento 🎹", "Idioma 🌍")),
    ("prefere", "Casa na árvore ou casa na praia?", ("Na árvore 🌳", "Na praia 🏝️")),
    ("prefere", "Viajar no tempo: passado ou futuro?", ("Passado ⏳", "Futuro 🚀")),
    ("prefere", "Anime ou série?", ("Anime 🍥", "Série 📺")),
    ("prefere", "Chuva ou sol?", ("Chuva 🌧️", "Sol ☀️")),
    ("prefere", "Videochamada ou áudio?", ("Vídeo 📹", "Áudio 🎙️")),
    ("jogos", "Qual personagem você escolheria ser?", ("Herói 🛡️", "Mago 🔮", "Arqueiro 🏹", "Ladino 🗡️")),
    ("curiosidade", "Você guarda tudo ou joga fora?", ("Guardo tudo 📦", "Jogo fora 🗑️")),
    ("curiosidade", "Você planeja tudo ou improvisa?", ("Planejo 📅", "Improviso 🎲")),
    ("musica", "Música nova toda semana ou as mesmas de sempre?", ("Sempre novas 🆕", "As mesmas 🔁")),
]
MAX_OPCOES = 4


def escolher(usadas: list[int], rng: Optional[random.Random] = None) -> int:
    """O índice de uma pergunta que NÃO esteja entre as últimas usadas (se todas foram usadas, recomeça pela mais antiga)."""
    rng = rng or random
    recentes = usadas[-min(len(BANCO) // 2, 30):]
    livres = [i for i in range(len(BANCO)) if i not in recentes]
    return rng.choice(livres or list(range(len(BANCO))))


def em_silencio(hora: int, ini: int, fim: int) -> bool:
    """`hora` dentro do horário de silêncio [ini, fim) (vira a noite se ini > fim)."""
    if ini == fim:
        return False
    return ini <= hora < fim if ini < fim else (hora >= ini or hora < fim)


def contar(votos: list[int], n_opcoes: int) -> list[int]:
    total = [0] * n_opcoes
    for v in votos:
        if 0 <= v < n_opcoes:
            total[v] += 1
    return total


def barra(qtd: int, total: int, largura: int = 10) -> str:
    cheio = round(largura * qtd / total) if total else 0
    return "█" * cheio + "░" * (largura - cheio)


def horas_alvo(guild_id: int, dia: str, sil_ini: int, sil_fim: int, quantas: int) -> list[int]:
    """As horas (BRT) do dia em que as perguntas saem: sorteadas de forma estável por servidor e dia, só fora do silêncio e separadas por pelo menos 4 horas."""
    ativas = [h for h in range(24) if not em_silencio(h, sil_ini, sil_fim)]
    if not ativas:
        return []
    rng = random.Random(f"{guild_id}-{dia}")
    if quantas <= 1 or len(ativas) < 8:
        return [rng.choice(ativas)]
    metade = len(ativas) // 2
    a = rng.choice(ativas[:metade])
    candidatos = [h for h in ativas[metade:] if h - a >= 4] or ativas[metade:]
    return sorted([a, rng.choice(candidatos)])
