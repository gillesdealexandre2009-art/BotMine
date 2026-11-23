"""Catálogo do PAINEL DA KIZA (lista única do diagnóstico, seção 15): cada módulo é uma chave que nasce DESLIGADA, com os números como padrões ajustáveis.

Regras (não mudam por servidor):
- Nada vem ligado por padrão em servidor de terceiros. Só o admin do servidor liga, e cada chave mostra o que faz e o que NÃO faz.
- Módulo marcado `disponivel = False` ainda não tem código por trás: o painel mostra "em breve" e a API recusa ligar (não prometer o que não existe).
- Todo valor passa por `validar_config` (limites fixos); nada de HTML cru, nada de segredo (a chave de IA fica em cofre próprio, nunca aqui).
"""
from __future__ import annotations

from typing import Any

# campo: (tipo, padrão, mínimo, máximo)  tipo: "int" | "canal" | "cargo" | "texto" | "bool"
Campo = tuple[str, Any, int, int]

MODULOS: dict[str, dict[str, Any]] = {
    "conversa": {
        "nome": "Conversa da Kiza",
        "aviso": "A Kiza responde SÓ quando alguém a menciona (ou chama \"kiza\" no canal que você escolher). Modo básico: respostas prontas, grátis. Com a sua chave de IA ligada, ela conversa melhor. Não lê o resto do servidor.",
        "escopo": "servidor", "disponivel": True,
        "campos": {"canal_id": ("canal", 0, 0, 0)},
    },
    "aprende": {
        "nome": "Aprende com este canal",
        "aviso": "A Kiza guarda, com aviso fixo no canal, respostas de pessoas para melhorar o armazém de respostas. Dá para apagar tudo e excluir pessoas. Só entra com a sua aprovação.",
        "escopo": "servidor", "disponivel": False,
        "campos": {"canal_id": ("canal", 0, 0, 0)},
    },
    "antivacuo": {
        "nome": "Antivácuo (cumprimentos sem resposta)",
        "aviso": "Se alguém cumprimenta e ninguém responde em alguns segundos, a Kiza responde. Só nos canais e horários escolhidos, com limite por pessoa e por hora.",
        "escopo": "servidor", "disponivel": True,
        "campos": {
            "canal_id": ("canal", 0, 0, 0), "hora_ini": ("int", 9, 0, 23), "hora_fim": ("int", 23, 1, 24), "espera_s": ("int", 60, 45, 90),
            "limite_pessoa_horas": ("int", 3, 1, 24), "teto_hora": ("int", 6, 1, 30),
        },
    },
    "boas_vindas": {
        "nome": "Boas-vindas, regras e cargos",
        "aviso": "Assistente de configuração em passos (canal, mensagem com prévia, cargo automático). Só mexe no que a Kiza criar, com botão de desfazer.",
        "escopo": "servidor", "disponivel": True,
        "campos": {"canal_id": ("canal", 0, 0, 0), "cargo_id": ("cargo", 0, 0, 0), "mensagem": ("texto", "Bem-vindo(a), {@user}, ao {guild.name}!", 0, 1500), "embed_id": ("embed", 0, 0, 0), "apagar_apos_s": ("int", 0, 0, 3600)},
    },
    "bump": {
        "nome": "Bump reminder (DISBOARD)",
        "aviso": "Quando alguém dá /bump no DISBOARD, a Kiza agradece e, 2 horas depois, avisa no canal escolhido (chamando o cargo que você escolher) que já dá para bumpar de novo. Precisa do DISBOARD no servidor. A Kiza não dá cargo a ninguém.",
        "escopo": "servidor", "disponivel": True,
        "campos": {
            "canal_id": ("canal", 0, 0, 0), "cargo_id": ("cargo", 0, 0, 0),
            "titulo": ("texto", "Hora do bump! 🚀", 0, 200),
            "mensagem": ("texto", "Já dá para bumpar de novo! Use {bump} e ajude o {guild.name} a aparecer.", 0, 1500),
            "agradecer": ("bool", True, 0, 1),
            "titulo_obrigado": ("texto", "Bump registrado! 💜", 0, 200),
            "mensagem_obrigado": ("texto", "Obrigada, {@user}! Vou avisar quando puder bumpar de novo: <t:{proximo}:R>.", 0, 1500),
        },
    },
    "saida": {
        "nome": "Mensagem de saída",
        "aviso": "Avisa no canal escolhido quando alguém sai do servidor. Pode usar um embed pronto e apagar sozinha depois de alguns segundos.",
        "escopo": "servidor", "disponivel": True,
        "campos": {"canal_id": ("canal", 0, 0, 0), "mensagem": ("texto", "{user.name} saiu de {guild.name}.", 0, 1500), "embed_id": ("embed", 0, 0, 0), "apagar_apos_s": ("int", 0, 0, 3600)},
    },
    "perguntas": {
        "nome": "Perguntas do dia",
        "aviso": "A Kiza lança 1 ou 2 perguntas por dia no canal escolhido (jogos, música, comida), com botões. Respeita o horário de silêncio. Não custa IA.",
        "escopo": "servidor", "disponivel": True,
        "campos": {"canal_id": ("canal", 0, 0, 0), "por_dia": ("int", 1, 1, 2), "silencio_ini": ("int", 22, 0, 23), "silencio_fim": ("int", 8, 0, 23)},
    },
    "ia_propria": {
        "nome": "Conversa com IA (sua própria chave)",
        "aviso": "Opcional: você cola a SUA chave de IA e o gasto é seu, com limite do mês e por pessoa. A chave fica cifrada, nunca volta para a tela e nunca vai para o Discord. Sem chave, a Kiza usa só as respostas prontas.",
        "escopo": "servidor", "disponivel": True,
        "campos": {"provedor": ("texto", "anthropic", 0, 20), "limite_mes_centavos": ("int", 200, 0, 20000), "max_pessoa_dia": ("int", 20, 1, 200)},
    },
    "limpeza_inativos": {
        "nome": "Limpeza de inativos (só da casa)",
        "aviso": "MODO RELATÓRIO: mostra quantos membros sairiam e por quê. Esta versão NUNCA expulsa ninguém.",
        "escopo": "equipe", "disponivel": True,
        "campos": {"dias": ("int", 45, 14, 365)},
    },
}


def catalogo(escopo: str) -> dict[str, dict[str, Any]]:
    """Os módulos que aparecem para `escopo` ("servidor": admin do servidor; "equipe": dono e staff, que veem os dois)."""
    return {k: v for k, v in MODULOS.items() if v["escopo"] == "servidor" or escopo == "equipe"}


def padrao(chave: str) -> dict[str, Any]:
    return {nome: c[1] for nome, c in MODULOS[chave]["campos"].items()}


def validar_config(chave: str, entrada: Any) -> tuple[dict[str, Any], dict[str, str]]:
    """(config limpa e completa, erros por campo). Campos desconhecidos são descartados; fora do limite vira erro e volta ao padrão."""
    erros: dict[str, str] = {}
    saida = padrao(chave)
    if not isinstance(entrada, dict):
        return saida, ({"config": "formato inválido"} if entrada not in (None, {}) else {})
    for nome, (tipo, base, lo, hi) in MODULOS[chave]["campos"].items():
        if nome not in entrada:
            continue
        v = entrada[nome]
        if tipo in ("int", "canal", "cargo", "embed"):
            if isinstance(v, bool):
                erros[nome] = "número inválido"
                continue
            try:
                n = int(str(v))
            except (TypeError, ValueError):
                erros[nome] = "número inválido"
                continue
            if tipo == "int" and not lo <= n <= hi:
                erros[nome] = f"use um valor entre {lo} e {hi}"
                continue
            if tipo in ("canal", "cargo", "embed") and n < 0:
                erros[nome] = "id inválido"
                continue
            saida[nome] = n
        elif tipo == "texto":
            if not isinstance(v, str) or len(v) > hi:
                erros[nome] = f"texto de até {hi} caracteres"
                continue
            saida[nome] = v.strip()
        elif tipo == "bool":
            saida[nome] = bool(v)
    return saida, erros
