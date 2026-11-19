"""Base de conhecimento da Kiza sobre a VULPUS: carrega kiza/conhecimento/*.md uma vez e monta os blocos do prompt.

- NÚCLEO: sempre presente no prompt de sistema (estável, vai no prefixo em cache). Regras, canais/cargos, comandos e FAQ.
- MÓDULOS: assuntos maiores, escolhidos por palavra-chave na mensagem e mandados num segundo bloco de sistema (também em cache,
  em ordem fixa, então a mesma combinação de assuntos reaproveita o cache).
Nada aqui muda com o tempo (sem data, nome, contagem): dado variável quebraria o cache. Os .md trazem a fonte de cada fato no
comentário da primeira linha e em linhas "Fonte:" (removidas do prompt para poupar tokens).
"""
from __future__ import annotations

import re
from functools import lru_cache
from pathlib import Path

import config
from utils.helpers import sem_acento

PASTA = Path(__file__).resolve().parent.parent / "kiza" / "conhecimento"

NUCLEO = ("regras", "canais_e_cargos", "comandos_discord", "faq_detalhes")
# módulo -> palavras-chave (sem acento, minúsculas; casam como início de palavra)
MODULOS: dict[str, tuple[str, ...]] = {
    "moderacao": ("ban", "bani", "punic", "castigo", "timeout", "aviso", "warn", "kick", "expuls", "automod", "raid", "ticket",
                  "denunc", "report", "hack", "cheat", "xingar", "apel", "mute", "silenc", "staff", "moderador"),
    "economia_caudas": ("cauda", "daily", "saldo", "pagar", "loja", "mines", "forca", "quiz", "missa", "missoe", "figurinha",
                        "colecao", "casamento", "casar", "aposta", "perfil", "vitrine", "mural", "moeda", "dinheiro", "ganhar",
                        "negoci", "troca", "preco", "custa"),
    "xp_kitsune_eventos": ("xp", "nivel", "rank", "bump", "kitsune", "vip", "pix", "doa", "apoi", "booster", "boost", "nitro",
                           "fidelidade", "helper", "sorteio", "evento", "aniversario", "ping", "divulg", "sugest", "enquete",
                           "convite", "cor ", "cores", "sala", "meta", "pagamento", "comprar", "plano"),
    "kitsune_minecraft": ("kitsune", "cantinho", "cosmetic", "forja", "samurai", "apelido", "booster", "tema", "pet", "capsula",
                          "selo", "vip"),
    "minecraft_geral": ("minecraft", "jogo", "servidor", "ip", "porta", "entrar", "vincular", "menu", "lobby", "spawn", "casa",
                        "tpa", "rtp", "teleport", "leilao", "loja", "quiosque", "vulpus:", "/vulpus", "comando", "regra",
                        "mundo", "celular", "console", "bedrock", "chat", "voltar", "limite", "borda", "limpeza", "reinicio",
                        "denunciar", "pet", "capsula", "conquista", "yuki", "codigo", "preso", "prisao", "procurado", "hack", "cheat", "xray", "x-ray", "griefing", "dupe"),
    "minecraft_sistemas": ("habilidade", "mineracao", "lenhador", "fazendeiro", "combate", "pvp", "talento", "veinminer",
                           "capitator", "colheita", "duelo", "elo", "divisao", "temporada", "masmorra", "hunter", "arcade",
                           "skybound", "intervalo", "minigame", "spleef", "bedwars", "bandeira", "ctf", "corrida", "pescaria",
                           "pesca", "cacada", "caçada", "era", "eras", "fornalha", "nether", "end", "aventura", "feira", "roleta",
                           "torre", "tiro", "guardia", "selo"),
    "clas": ("cla", "clas", "territorio", "alianca", "guerra", "bandeira", "banco do", "lider"),
    "site": ("site", "pagina", "link", "painel", "login", "ranking", "rankings", "mural", "colecao", "conta", "perfil", "talento",
             "habilidades"),
    "parcerias": ("parceri", "parceir", "mega", "portal", "divulga", "pagina personal", "pagina propria", "minha pagina", "renovar",
                  "pedir parceria", "seja parceiro", "requisito", "cargo parceiro"),
}
# pergunta sem assunto claro: leva o básico do jogo e da economia (a ordem no prompt segue ORDEM)
PADRAO = ("economia_caudas", "minecraft_geral")
MAX_MODULOS = 3  # no máximo 3 módulos por pergunta (tokens e cache sob controle)
ORDEM = tuple(MODULOS)  # ordem fixa dos módulos no prompt (estabilidade do cache)

_RE_COMENTARIO = re.compile(r"<!--.*?-->\s*", re.DOTALL)
_RE_FONTE = re.compile(r"^\s*Fontes?:.*$\n?", re.MULTILINE)


def _limpar(texto: str) -> str:
    texto = _RE_COMENTARIO.sub("", texto)
    texto = _RE_FONTE.sub("", texto)
    return re.sub(r"\n{3,}", "\n\n", texto).strip()


@lru_cache(maxsize=None)
def ler(nome: str) -> str:
    """Texto de um arquivo da base, sem comentários de fonte. Vazio se o arquivo não existir."""
    caminho = PASTA / f"{nome}.md"
    try:
        return _limpar(caminho.read_text(encoding="utf-8"))
    except OSError:
        return ""


def endereco_servidor() -> str:
    """IP e porta vindos do config (fonte única da verdade)."""
    linhas = [f"- {rotulo}: {ip}, porta {porta}" for rotulo, ip, porta in config.MC_SERVIDORES]
    return "Endereços do servidor de Minecraft (Bedrock):\n" + "\n".join(linhas) + f"\nSite: {config.MC_SITE_URL}"


@lru_cache(maxsize=None)
def nucleo() -> str:
    """Bloco estável que fica SEMPRE no prompt."""
    partes = [endereco_servidor()]
    for nome in NUCLEO:
        texto = ler(nome)
        if texto:
            partes.append(f"=== {nome.upper()} ===\n{texto}")
    return "\n\n".join(partes)


def _normalizar(texto: str) -> str:
    return " " + re.sub(r"[^a-z0-9:/ ]+", " ", sem_acento(texto).lower()) + " "


def modulos_para(texto: str) -> list[str]:
    """Módulos que combinam com a mensagem (ordem fixa). Pergunta sem assunto claro recebe o PADRAO."""
    t = _normalizar(texto)

    def casa(k: str) -> bool:
        k = k.strip()
        return (f" {k} " if len(k) <= 3 else f" {k}") in t  # palavra curta: exata; longa: início de palavra

    pontos = {m: sum(1 for k in MODULOS[m] if casa(k)) for m in ORDEM}
    achados = [m for m in ORDEM if pontos[m]]
    if len(achados) > MAX_MODULOS:  # pergunta que toca em tudo não leva tudo: fica com os assuntos mais citados (cada módulo custa token)
        achados = sorted(achados, key=lambda m: (-pontos[m], ORDEM.index(m)))[:MAX_MODULOS]
    if not achados and "?" in texto:
        achados = list(PADRAO)
    return [m for m in ORDEM if m in achados]


def bloco_modulos(nomes: list[str]) -> str:
    """Texto dos módulos pedidos (ordem fixa). Vazio se nenhum."""
    partes = [f"=== {n.upper()} ===\n{ler(n)}" for n in ORDEM if n in nomes and ler(n)]
    if not partes:
        return ""
    return "DETALHES POR ASSUNTO (mesma regra: só isto vale; o que faltar, diga que não sabe)\n\n" + "\n\n".join(partes)


def estimar_tokens(texto: str) -> int:
    """Estimativa grosseira para português (~3,6 caracteres por token)."""
    return int(len(texto) / 3.6)
