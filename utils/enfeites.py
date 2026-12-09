"""Enfeites da Kiza no chat da VULPUS: emojis e figurinhas (stickers) do servidor, usados RARAMENTE e conforme o clima da conversa.

A Kiza escreve `:nome:` (emoji) ou `[figurinha: Nome]` (figurinha) na resposta; aqui o marcador vira o emoji de verdade, ou a figurinha é separada para ser
enviada em seguida. Só entra o que existe no servidor (nome conferido na hora, então emoji apagado nunca vaza como texto) e há limites para não exagerar:
no máximo 1 emoji e 1 figurinha por resposta e um intervalo mínimo por canal. Funções sem Discord: fáceis de testar."""
from __future__ import annotations

import re
import time
import unicodedata
from typing import Any, Optional

# reação -> nomes de emoji do servidor (os que existirem entram no prompt; os demais são ignorados)
EMOJIS_POR_REACAO: dict[str, tuple[str, ...]] = {
    "rir (ksks)": ("vulpus_ksks", "hu_tao_morrendo_de_rir", "gato_rindo_da_sua_cara"),
    "surpresa": ("vulpus_uau", "anya_chocada_com_a_fofoca", "freddy_chocado", "kirby_what"),
    "triste ou dó": ("vulpus_lagrima", "BobTriste", "kirby_chorando_baldes", "sapo_triste_no_impostor", "vulpus_coracao_partido"),
    "carinho": ("vulpus_coracao", "kirby_te_ama_placa", "raposinha_coracao_aberto", "creeper_apaixonado"),
    "desconfiança": ("raposa_suspeita_sus", "kanna_com_lupa_detetive", "itachi_te_observa", "diglett_suspeito"),
    "dúvida ou não entendi": ("kanna_nao_entendi", "mario_hmmm", "charizard_duvidando", "vulpus_hmf"),
    "sono": ("vulpus_zzz", "sapo_dormindo_zzz", "kaguya_bocejando"),
    "raiva de brincadeira": ("vulpus_raiva", "kirby_cala_a_boca"),
    "joinha ou ok": ("gato_okay_joinha", "numero_um_campeao"),
    "zoando": ("raposinha_lingua_de_fora", "pikachu_sorriso_safado"),
    "parabéns ou comemoração": ("vulpus_festa", "vulpus_gg", "vulpus_trofeu"),
    "vergonha": ("ganyu_timida", "naruto_timido_dattebayo", "macaco_constrangedor"),
    "nervoso ou suor": ("vulpus_suor",),
    "Minecraft": ("mc_creeper", "mc_diamante", "diamante_achei_achei"),
    "respeito (F)": ("aperte_f_para_prestar_respeito",),
    "café ou fome": ("vulpus_cafe", "kirby_hamburguer"),
}
# reação -> nomes de figurinha do servidor
FIGURINHAS_POR_REACAO: dict[str, tuple[str, ...]] = {
    "achar graça": ("ahuahuahua", "hsjahahahauahauauauah", "Ki alegria :3"),
    "dó ou consolo": ("Tadinho..", "que fofo"),
    "surpresa ou susto": ("Oq..?", "Holee sheet", "Gato impressionado", "Popcat na veia"),
    "sem graça ou vergonha": ("Whoops", "Cachorrinho corado", "Hello Kitty sem graça"),
    "desconfiança": ("..?", "Vi o que apagou", "Realmente-mente"),
    "ironia ou sem paciência": ("...", "Ninguém perguntou", "Perdão?", "Bleh"),
    "concordar ou apoiar": ("Tmj", "Gato aprova", "Tome"),
    "zoeira": ("Palhaço detectado", "Bruh nível gato", "ERA BAIT CALMA"),
    "pedir calma": ("Para de briga", "Se aquiete", "Deixa o gato cozinhar"),
    "chamar pra jogar": ("Bora pra aventura", "Vem pro x1", "O trio fenomenal"),
}

INTERVALO_EMOJI_S = 90.0
INTERVALO_FIGURINHA_S = 600.0
RE_EMOJI = re.compile(r":([A-Za-z0-9_]{2,32}):")
RE_CODIGO_CRU = re.compile(r"<(a?):([A-Za-z0-9_]{2,32}):(\d{15,25})>|<(\d{15,25})>")  # código de emoji escrito à mão pelo modelo (nome/ID chutado)
RE_PEDIDO = re.compile(r"\b(emoji|emote|figurinha|sticker)s?\b", re.IGNORECASE)
RE_FIGURINHA = re.compile(r"\[\s*figurinha\s*:\s*([^\]\n]{1,60}?)\s*\]", re.IGNORECASE)


def normalizar(texto: str) -> str:
    base = "".join(c for c in unicodedata.normalize("NFD", texto or "") if unicodedata.category(c) != "Mn").lower()
    return " ".join(base.split())


def _emoji_texto(e: Any) -> str:
    return f"<{'a' if getattr(e, 'animated', False) else ''}:{e.name}:{e.id}>"


def catalogo(guild: Any) -> tuple[dict[str, str], dict[str, Any]]:
    """(emojis, figurinhas) que a Kiza pode usar neste servidor: nome em minúsculas -> texto pronto do emoji; nome normalizado -> figurinha."""
    emojis = {e.name.lower(): _emoji_texto(e) for e in getattr(guild, "emojis", []) or [] if getattr(e, "available", True)}
    figurinhas = {normalizar(s.name): s for s in getattr(guild, "stickers", []) or [] if getattr(s, "available", True)}
    return emojis, figurinhas


def pediu_enfeite(texto: str) -> bool:
    """A pessoa pediu emoji/figurinha de forma explícita: aí vale mesmo dentro do intervalo mínimo."""
    return bool(RE_PEDIDO.search(texto or "")) or bool(re.search(r"\busa o d[oa]\b", normalizar(texto)))


def bloco_prompt(guild: Any, figurinhas_ok: bool = True) -> str:
    """Instruções + catálogo curado para o prompt. Vazio quando o servidor não tem nenhum (parceiros, testes)."""
    emojis, figurinhas = catalogo(guild)
    if not figurinhas_ok:  # em outro servidor o bot só manda emoji (figurinha só vale no servidor dono dela)
        figurinhas = {}
    linhas_e = []
    for reacao, nomes in EMOJIS_POR_REACAO.items():
        achados = [n for n in nomes if n.lower() in emojis]
        if achados:
            linhas_e.append(f"{reacao}: " + " ".join(f":{n}:" for n in achados))
    linhas_f = []
    for reacao, nomes in FIGURINHAS_POR_REACAO.items():
        achados = [n for n in nomes if normalizar(n) in figurinhas]
        if achados:
            linhas_f.append(f"{reacao}: " + " | ".join(achados))
    if not linhas_e and not linhas_f:
        return ""
    partes = [
        "ENFEITES DO SERVIDOR (emojis e figurinhas da VULPUS). Use RARAMENTE e só quando combina de verdade com o clima: a grande maioria das respostas vai sem nenhum. "
        "Nunca em assunto sério, bronca, desabafo pesado ou dúvida técnica; nunca mais de 1 por resposta; não repita o mesmo seguido. "
        "Se a pessoa PEDIR um emoji ou figurinha, use na hora o da lista que mais combina com o pedido (ex.: \"freddy assustado\" = :freddy_chocado:). Nunca escreva códigos <...> nem números: só :nome: da lista."
    ]
    if linhas_e:
        partes.append("Emojis (escreva exatamente :nome: no fim do último balão):\n" + "\n".join(linhas_e))
    if linhas_f:
        partes.append(
            "Figurinhas (escreva [figurinha: Nome] sozinha numa linha no fim; ainda mais raro que emoji, só em momento de reação clara, como rir de algo, dó, susto ou zoeira):\n"
            + "\n".join(linhas_f)
        )
    return "\n".join(partes)


def extrair(baloes: list[str], guild: Any) -> tuple[list[str], Optional[str], Optional[Any]]:
    """Tira os marcadores dos balões. Devolve (balões limpos, texto do emoji ou None, figurinha ou None). Só vale o 1º de cada tipo e só se existir no servidor."""
    emojis, figurinhas = catalogo(guild)
    ids_validos = {m.group(1): t for t in emojis.values() if (m := re.search(r":(\d+)>$", t))}
    emoji: Optional[str] = None
    figurinha: Optional[Any] = None
    saida: list[str] = []
    for balao in baloes:
        def troca_emoji(m: re.Match) -> str:
            nonlocal emoji
            achado = emojis.get(m.group(1).lower())
            if achado is None:
                return m.group(0)  # não é emoji do servidor (pode ser outra coisa): deixa como veio
            if emoji is None:
                emoji = achado
            return ""

        def troca_figurinha(m: re.Match) -> str:
            nonlocal figurinha
            achada = figurinhas.get(normalizar(m.group(1)))
            if achada is not None and figurinha is None:
                figurinha = achada
            return ""  # marcador de figurinha nunca aparece como texto, exista ou não

        def troca_cru(m: re.Match) -> str:
            nonlocal emoji
            achado = ids_validos.get(m.group(3) or m.group(4))
            if achado is not None and emoji is None:
                emoji = achado  # ID de verdade do servidor: vira o emoji certo; ID inventado some, nunca aparece como código
            return ""

        balao = RE_CODIGO_CRU.sub(troca_cru, balao)
        texto = RE_FIGURINHA.sub(troca_figurinha, RE_EMOJI.sub(troca_emoji, balao))
        texto = re.sub(r"[ \t]{2,}", " ", texto).strip()
        if texto:
            saida.append(texto)
    return saida, emoji, figurinha


class Limites:
    """Intervalo mínimo entre enfeites por canal (para a Kiza não encher o chat). Guarda só horários."""

    def __init__(self) -> None:
        self._emoji: dict[int, float] = {}
        self._figurinha: dict[int, float] = {}

    def emoji_livre(self, canal: int, agora: Optional[float] = None) -> bool:
        agora = time.monotonic() if agora is None else agora
        if agora - self._emoji.get(canal, -1e9) < INTERVALO_EMOJI_S:
            return False
        self._emoji[canal] = agora
        if len(self._emoji) > 500:
            self._emoji.pop(next(iter(self._emoji)))
        return True

    def figurinha_livre(self, canal: int, agora: Optional[float] = None) -> bool:
        agora = time.monotonic() if agora is None else agora
        if agora - self._figurinha.get(canal, -1e9) < INTERVALO_FIGURINHA_S:
            return False
        self._figurinha[canal] = agora
        if len(self._figurinha) > 500:
            self._figurinha.pop(next(iter(self._figurinha)))
        return True
