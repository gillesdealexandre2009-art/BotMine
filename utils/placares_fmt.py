"""Formatação ÚNICA dos placares: os cinco quadros do Discord e os rankings do site usam estas funções (mesmo nome, mesma duração).

Regras:
- nome: o apelido do Discord quando a conta está ligada e a pessoa ainda está no servidor; senão o nick do Minecraft. Nunca vira @menção
  (menção de quem saiu aparece como "@desconhecido" no Discord). Sem caracteres invisíveis ou de controle, espaços colapsados, no máximo 28 letras.
- Kitsune: uma 🦊 DEPOIS do nome (antes ficava junto da medalha: "🥇🦊 nome").
- duração: "45min", "3h20" (menos de 24 h) e "2d 5h" (de 24 h para cima), igual em todos os quadros e no site.
"""
from __future__ import annotations

import re
from typing import Optional

import discord

LIMITE_NOME = 28
MEDALHAS = ("🥇", "🥈", "🥉")
# Invisíveis e de controle que não podem ficar no nome: controle, soft hyphen, marca de letra árabe, fillers do hangul, separador mongol,
# zero width (sem o ZWJ, tratado à parte), marcas LRM/RLM, separadores de linha, inversão de texto, word joiner, braille em branco, BOM.
_INVISIVEIS = re.compile("[\u0000-\u001f\u007f\u0085\u00ad\u061c\u115f\u1160\u180e\u200b\u200c\u200e\u200f\u2028\u2029\u202a-\u202e\u2060-\u2069\u2800\u3164\ufeff\uffa0]")
_QUEBRAS = re.compile("[\t\n\r\v\f\u0085\u2028\u2029]+")
_EMOJI_ISH = "[\u2190-\u2bff\ufe0f\U0001f000-\U0001faff]"
_ZWJ_SOLTO = re.compile("(?<!" + _EMOJI_ISH + ")\u200d|\u200d(?!" + _EMOJI_ISH + ")")  # ZWJ que NÃO está entre dois emojis


def limpar_nome(nome: object, limite: int = LIMITE_NOME) -> str:
    """Nome sem caracteres invisíveis/de controle, espaços colapsados e cortado em `limite` letras (com reticências).
    Quebra de linha e tab no meio do nome viram ESPAÇO (antes de tirar os invisíveis, para as duas palavras não grudarem).
    `<` e `>` viram `‹` e `›`: assim `<@123>`, `<@&1>`, `<#1>`, `<t:0:R>` e `<:emoji:1>` não viram menção, canal, data ou emoji.
    O ZWJ só fica entre emojis (sequências como família ou casal continuam inteiras)."""
    texto = _QUEBRAS.sub(" ", str(nome or ""))
    texto = _ZWJ_SOLTO.sub("", texto)
    texto = _INVISIVEIS.sub("", texto).replace("<", "‹").replace(">", "›")
    texto = " ".join(texto.split())
    if len(texto) > limite:
        texto = texto[: limite - 1].rstrip() + "…"
    return texto


def nome_exibicao(apelido_discord: Optional[str], nick_mc: Optional[str], kitsune: bool = False, escapar: bool = True) -> str:
    """O nome de uma pessoa nos placares. `apelido_discord` só quando a conta está ligada E a pessoa está no servidor."""
    base = limpar_nome(apelido_discord) or limpar_nome(nick_mc) or "jogador"
    if escapar:
        base = discord.utils.escape_markdown(base)
    return f"{base} 🦊" if kitsune and escapar else base


def formatar_duracao(segundos: int) -> str:
    """'45min', '3h20' ou '2d 5h'."""
    segundos = max(0, int(segundos))
    if segundos >= 86400:
        dias, resto = divmod(segundos, 86400)
        return f"{dias}d {resto // 3600}h"
    horas, resto = divmod(segundos // 60, 60)
    if horas == 0:
        return f"{resto}min"
    return f"{horas}h{resto:02d}" if resto else f"{horas}h"


def linhas_do_placar(itens: list[tuple[str, str]], vazio: str) -> str:
    """[(quem, valor)] em 'medalha quem · valor', uma por linha. Sem ninguém, devolve `vazio`."""
    if not itens:
        return vazio
    saida = []
    for i, (quem, valor) in enumerate(itens):
        marca = MEDALHAS[i] if i < len(MEDALHAS) else f"**{i + 1}.**"
        saida.append(f"{marca} {quem}: **{valor}**")
    return "\n".join(saida)


def linha_de_data(ts: int) -> str:
    """Linha 'Atualizado em ...' com as marcas de data do Discord (cada pessoa vê no próprio fuso; no Brasil, o horário de Brasília)."""
    return f"🕒 Atualizado em <t:{int(ts)}:f> (<t:{int(ts)}:R>)"
