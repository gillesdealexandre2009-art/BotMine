"""Textos do /perfilconfig e das frases do cartão de /perfil."""
from __future__ import annotations

TITULO = "⚙️ Configurar o seu /perfil"
CORPO = (
    "O seu cartão do `/perfil` mostra, além de Caudas, nível e XP: o **Instagram** (se a equipe aprovou), o **tempo de jogo** no Minecraft "
    "(o que o `/info` mostra: tempo total, maior sessão, call e posição nos placares) e uma **frase sua**.\n\n"
    "**Como mudar** (use `/perfilconfig` com o que quiser mudar):\n"
    "• `bio`: sua frase (até 100 letras, sem links nem menções)\n"
    "• `limpar_bio`: apaga a frase\n"
    "• `instagram`: mostrar ou ocultar o Instagram no cartão\n"
    "• `jogo`: mostrar ou ocultar o tempo de jogo no cartão"
)
CAMPO_BIO = "Frase"
CAMPO_INSTA = "Instagram"
CAMPO_JOGO = "Tempo de jogo"
SEM_BIO = "(nenhuma)"
MOSTRA = "à mostra"
OCULTO = "oculto"
INSTA_NADA = "não ligado: use `/instagram vincular @seu_usuario`"
INSTA_PENDENTE = "**@{usuario}** aguardando a equipe (código `{codigo}` na bio do Instagram)"
INSTA_APROVADO = "**@{usuario}** ✅ aprovado pela equipe ({estado})"
BIO_MUITO_LONGA = "Sua frase passou de 100 letras e foi cortada."
BIO_VAZIA_DEPOIS = "Sobrou nada na frase depois de tirar links e menções. Escreva um texto simples."
SALVO = "✅ Perfil atualizado. Veja como ficou com `/perfil`."
NADA_MUDOU = "Você não escolheu nada para mudar. Aqui está como está agora:"
SO_EQUIPE_MEMBRO = "Só a equipe limpa a frase de outra pessoa."
BIO_LIMPA_DE = "Frase de {pessoa} apagada."
JOGO_SEM_VINCULO_VOCE = "Ligue a conta com /minecraft vincular para ver o seu tempo de jogo aqui."
JOGO_SEM_VINCULO_ELE = "{nome} ainda não ligou a conta do Minecraft."
JOGO_SEM_TEMPO = "Ainda sem tempo de jogo registrado para {nick}."
JOGO_OCULTO = "{nome} escondeu o tempo de jogo."
JOGO_PRIVADO = "O tempo de jogo de {nome} é privado."

ROTULO_CAUSA = {
    "pvp": "outros jogadores", "mob": "monstros", "queda": "queda", "lava": "lava", "fogo": "fogo", "afogou": "afogamento", "vazio": "vazio",
    "explosao": "explosão", "fome": "fome", "sufocou": "sufocamento", "raio": "raio", "frio": "frio", "magia": "magia", "outro": "outros",
}
MORTES_SEM = "sem mortes registradas"


def linha_mortes(total: int, comum: str, comum_n: int) -> str:
    """'37 mortes · mais comum: queda (12)' para o canto de mortes do cartão."""
    base = f"{total} {'morte' if total == 1 else 'mortes'}"
    if comum and comum_n and total > 1:
        return f"{base} · mais comum: {ROTULO_CAUSA.get(comum, comum)} ({comum_n})"
    return base
