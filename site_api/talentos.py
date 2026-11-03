"""Árvore de Talentos: escolhida SÓ no site (depois do login), guardada aqui e mandada para o jogo na soma do vínculo (/mc/sync).

Pontos: vêm só de jogar. Cada nível de habilidade (Mineração, Lenhador, Fazendeiro, Combate e PvP) dá 1 ponto, e o nível 10 dá +1
extra (55 no máximo, e a árvore inteira custa bem mais: é preciso escolher). VeinMiner, Tree Capitator e colheita em área se liberam
aqui (o nível da habilidade só aumenta o tamanho). Conta o MAIOR nível já alcançado (perder pontos ao morrer não tira talento de ninguém).
Gasto: cada talento tem níveis com custo crescente e pode pedir outro antes. Confirmar só adiciona; para trocar tudo, "Redistribuir"
(grátis, uma vez a cada 7 dias). Nenhum talento dá vantagem em PvP.

Os ids e os níveis máximos precisam bater com addon/vulpus_bp/scripts/sistemas/talentos_regras.js (o jogo aplica os efeitos);
tests/test_addon_talentos.py confere.
"""
from __future__ import annotations

import json
import logging
import time
from typing import TYPE_CHECKING, Any, Optional

from aiohttp import web

if TYPE_CHECKING:  # pragma: no cover
    from main import Kiza
    from site_api import Painel

log = logging.getLogger("kiza.talentos")

HABILIDADES = ("min", "len", "faz", "com", "pvp")
NOMES_HAB = {"min": "Mineração", "len": "Lenhador", "faz": "Fazendeiro", "com": "Combate", "pvp": "PvP"}
NIVEIS = (0, 60, 180, 400, 700, 1100, 1600, 2300, 3200, 4300, 5600)  # igual a habilidades_regras.js
NIVEL_MAX = len(NIVEIS) - 1
MARCOS = (10,)
REDISTRIBUIR_S = 7 * 86400

RAMOS: list[dict[str, str]] = [
    {"id": "min", "nome": "Mineração", "emoji": "⛏️", "cor": "#7fd3ff", "lema": "O VeinMiner, veios maiores, sorte no minério e ritmo de picareta."},
    {"id": "len", "nome": "Lenhador", "emoji": "🪓", "cor": "#ffb661", "lema": "O Tree Capitator, árvores maiores e a floresta que se replanta."},
    {"id": "faz", "nome": "Fazendeiro", "emoji": "🌾", "cor": "#9be37a", "lema": "A colheita em área, colheitas fartas e plantas que já nascem crescidas."},
    {"id": "com", "nome": "Combate", "emoji": "🗡️", "cor": "#ff8a7a", "lema": "Mais XP de monstro, menos perda ao morrer e fôlego de caçador."},
    {"id": "toca", "nome": "Toca", "emoji": "🦊", "cor": "#d7a8ff", "lema": "Bônus para tudo: embalo, o primeiro raio do dia e a raposa sábia."},
]

# linha = altura na árvore (1 no topo); requer = [[id, nível mínimo], ...]; valores[i] = efeito no nível i+1
NOS: list[dict[str, Any]] = [
    # Mineração
    {"id": "min_vein", "ramo": "min", "linha": 1, "nome": "VeinMiner", "emoji": "⛏️", "max": 1, "custos": [2], "requer": [],
     "efeito": "Agachado com picareta, quebra o veio inteiro do minério", "valores": [1],
     "nota": "Começa com 6 blocos e cresce com o nível de Mineração (até 48). Dá para desligar no jogo."},
    {"id": "min_olho", "ramo": "min", "linha": 1, "nome": "Olho de Garimpeiro", "emoji": "👁️", "max": 3, "custos": [1, 2, 3], "requer": [],
     "efeito": "+{v}% de pontos de Mineração", "valores": [10, 20, 30]},
    {"id": "min_veio", "ramo": "min", "linha": 2, "nome": "Veio Profundo", "emoji": "💎", "max": 3, "custos": [2, 3, 4], "requer": [["min_vein", 1]],
     "efeito": "VeinMiner quebra +{v} blocos", "valores": [4, 8, 12]},
    {"id": "min_pepita", "ramo": "min", "linha": 2, "nome": "Pepita da Sorte", "emoji": "🍀", "max": 3, "custos": [2, 3, 4], "requer": [["min_olho", 2]],
     "efeito": "{v}% de chance de o minério soltar 1 a mais", "valores": [3, 6, 9], "nota": "Vale no minério que você quebra (sem Toque de Seda)."},
    {"id": "min_ritmo", "ramo": "min", "linha": 3, "nome": "Ritmo de Picareta", "emoji": "⚡", "max": 1, "custos": [5], "requer": [["min_veio", 2], ["min_olho", 1]],
     "efeito": "12 minérios em 30 s dão Pressa I por 20 s", "valores": [1]},
    # Lenhador
    {"id": "len_capitator", "ramo": "len", "linha": 1, "nome": "Tree Capitator", "emoji": "🪓", "max": 1, "custos": [2], "requer": [],
     "efeito": "Agachado com machado, derruba a árvore inteira", "valores": [1],
     "nota": "Começa com 24 troncos e cresce com o nível de Lenhador (até 96). Casa de tronco nunca cai. Dá para desligar no jogo."},
    {"id": "len_olho", "ramo": "len", "linha": 1, "nome": "Mão de Lenhador", "emoji": "✋", "max": 3, "custos": [1, 2, 3], "requer": [],
     "efeito": "+{v}% de pontos de Lenhador", "valores": [10, 20, 30]},
    {"id": "len_copa", "ramo": "len", "linha": 2, "nome": "Copa Inteira", "emoji": "🌳", "max": 3, "custos": [2, 3, 4], "requer": [["len_capitator", 1]],
     "efeito": "Tree Capitator derruba +{v} troncos", "valores": [16, 32, 48]},
    {"id": "len_muda", "ramo": "len", "linha": 2, "nome": "Replantio", "emoji": "🌱", "max": 2, "custos": [3, 4], "requer": [["len_capitator", 1], ["len_olho", 1]],
     "efeito": "{v}% de chance de a muda voltar sozinha", "valores": [50, 100], "nota": "Depois de derrubar a árvore com o Tree Capitator."},
    {"id": "len_ritmo", "ramo": "len", "linha": 3, "nome": "Ritmo de Machado", "emoji": "⚡", "max": 1, "custos": [5], "requer": [["len_copa", 2], ["len_olho", 1]],
     "efeito": "24 troncos em 30 s dão Pressa I por 20 s", "valores": [1]},
    # Fazendeiro
    {"id": "faz_colheita", "ramo": "faz", "linha": 1, "nome": "Colheita em Área", "emoji": "🌾", "max": 1, "custos": [2], "requer": [],
     "efeito": "Agachado com enxada, colhe as plantas maduras em volta e replanta", "valores": [1],
     "nota": "3x3; no nível 6 de Fazendeiro vira 5x5. Dá para desligar no jogo."},
    {"id": "faz_olho", "ramo": "faz", "linha": 1, "nome": "Dedo Verde", "emoji": "🌿", "max": 3, "custos": [1, 2, 3], "requer": [],
     "efeito": "+{v}% de pontos de Fazendeiro", "valores": [10, 20, 30]},
    {"id": "faz_farta", "ramo": "faz", "linha": 2, "nome": "Colheita Farta", "emoji": "🧺", "max": 3, "custos": [2, 3, 4], "requer": [["faz_olho", 1]],
     "efeito": "{v}% de chance de colher 1 a mais", "valores": [5, 10, 15]},
    {"id": "faz_adubo", "ramo": "faz", "linha": 2, "nome": "Adubo Natural", "emoji": "✨", "max": 2, "custos": [3, 4], "requer": [["faz_colheita", 1]],
     "efeito": "{v}% de chance de a planta replantada já nascer crescida", "valores": [15, 30], "nota": "Na colheita em área (agachado com enxada)."},
    {"id": "faz_alcance", "ramo": "faz", "linha": 3, "nome": "Foice Larga", "emoji": "🌀", "max": 1, "custos": [5], "requer": [["faz_adubo", 1], ["faz_farta", 1]],
     "efeito": "Colheita em área com +1 de raio", "valores": [1], "nota": "3x3 vira 5x5; 5x5 vira 7x7."},
    # Combate
    {"id": "com_olho", "ramo": "com", "linha": 1, "nome": "Instinto de Caça", "emoji": "🎯", "max": 3, "custos": [1, 2, 3], "requer": [],
     "efeito": "+{v}% de pontos de Combate", "valores": [10, 20, 30]},
    {"id": "com_orbe", "ramo": "com", "linha": 2, "nome": "Essência", "emoji": "🟢", "max": 2, "custos": [2, 3], "requer": [["com_olho", 1]],
     "efeito": "+{v} orbe(s) de XP por monstro", "valores": [1, 2]},
    {"id": "com_couro", "ramo": "com", "linha": 2, "nome": "Couro Grosso", "emoji": "🛡️", "max": 3, "custos": [1, 2, 3], "requer": [["com_olho", 1]],
     "efeito": "-{v} ponto(s) de Combate perdido(s) ao morrer", "valores": [1, 2, 3], "nota": "No nível 3, morrer para monstro não tira nada."},
    {"id": "com_folego", "ramo": "com", "linha": 3, "nome": "Fôlego de Caçador", "emoji": "❤️", "max": 1, "custos": [5], "requer": [["com_orbe", 1], ["com_couro", 1]],
     "efeito": "8 monstros em 40 s dão Regeneração I por 8 s", "valores": [1]},
    # Toca (vale para tudo)
    {"id": "toca_embalo", "ramo": "toca", "linha": 1, "nome": "Embalo", "emoji": "🔥", "max": 3, "custos": [2, 4, 6], "requer": [],
     "efeito": "Ações seguidas aquecem até +{v}% de pontos", "valores": [4, 8, 12], "nota": "Sem parar mais de 8 s. Esquenta em 20 ações."},
    {"id": "toca_dia", "ramo": "toca", "linha": 1, "nome": "Primeiro Raio do Dia", "emoji": "🌅", "max": 2, "custos": [3, 4], "requer": [],
     "efeito": "Os primeiros {v} pontos de habilidade do dia valem em dobro", "valores": [150, 300]},
    {"id": "toca_sabia", "ramo": "toca", "linha": 2, "nome": "Raposa Sábia", "emoji": "🦊", "max": 1, "custos": [8], "requer": [["toca_embalo", 2], ["toca_dia", 1]],
     "efeito": "+{v}% de pontos em todas as habilidades", "valores": [5]},
]
POR_ID = {n["id"]: n for n in NOS}


def pontos_de(niveis: dict[str, int]) -> int:
    """Pontos ganhos: 1 por nível e +1 no nível 10 de cada habilidade."""
    total = 0
    for h in HABILIDADES:
        v = max(0, min(NIVEL_MAX, int(niveis.get(h, 0) or 0)))
        total += v + sum(1 for m in MARCOS if v >= m)
    return total


def custo_de(escolhas: dict[str, int]) -> int:
    return sum(sum(POR_ID[i]["custos"][:n]) for i, n in escolhas.items() if i in POR_ID)


def limpar(bruto: Any) -> Optional[dict[str, int]]:
    """Só ids conhecidos e níveis inteiros dentro do limite; None se veio algo inválido."""
    if not isinstance(bruto, dict) or len(bruto) > len(NOS):
        return None
    r: dict[str, int] = {}
    for i, n in bruto.items():
        if i not in POR_ID or not isinstance(n, int) or isinstance(n, bool) or not 0 <= n <= POR_ID[i]["max"]:
            return None
        if n:
            r[i] = n
    return r


def validar(novas: dict[str, int], atuais: dict[str, int], total: int) -> Optional[str]:
    """Erro (código) ou None. Confirmar só adiciona (para tirar, redistribuir)."""
    for i, n in atuais.items():
        if novas.get(i, 0) < n:
            return "so_adiciona"
    for i, n in novas.items():
        for req, minimo in POR_ID[i]["requer"]:
            if novas.get(req, 0) < minimo:
                return "requisito"
    if custo_de(novas) > total:
        return "sem_pontos"
    return None


def arvore_publica() -> dict[str, Any]:
    """A árvore para o site desenhar (igual para todos)."""
    return {
        "ramos": RAMOS, "nos": NOS, "marcos": list(MARCOS), "nivel_max": NIVEL_MAX,
        "niveis_hab": list(NIVEIS), "habilidades": [{"id": h, "nome": NOMES_HAB[h]} for h in HABILIDADES],
        "redistribuir_dias": REDISTRIBUIR_S // 86400,
    }


class Talentos:
    def __init__(self, bot: "Kiza", painel: "Painel") -> None:
        self.bot, self.painel = bot, painel

    def json(self, dados: Any, status: int = 200) -> web.Response:
        return self.painel.json(dados, status)

    async def _estado(self, gid: int, uid: int) -> dict[str, Any]:
        banco = self.bot.banco
        t = await banco.talentos_obter(gid, uid)
        vinculo = await banco._um("SELECT mc_nome FROM mc_vinculos WHERE guild_id = ? AND user_id = ?", (gid, uid))
        total = pontos_de(t["niveis"])
        gastos = custo_de(t["escolhas"])
        livre_em = int(t["redistribuido_em"]) + REDISTRIBUIR_S if t["redistribuido_em"] else 0
        return {
            "ok": True, "vinculado": vinculo is not None, "nick": vinculo["mc_nome"] if vinculo else "",
            "niveis": {h: int(t["niveis"].get(h, 0)) for h in HABILIDADES}, "escolhas": t["escolhas"], "versao": int(t["versao"]),
            "pontos": {"total": total, "gastos": gastos, "livres": max(0, total - gastos)},
            "redistribuir_em": livre_em if livre_em > time.time() else 0, "atualizado": int(t["atualizado"]),
        }

    async def arvore(self, request: web.Request) -> web.Response:
        if not self.painel.limite_api.permitir(self.painel.ip(request)):
            return self.json({"ok": False, "erro": "muitos_pedidos"}, 429)
        return self.json({"ok": True, **arvore_publica()})

    async def meus(self, request: web.Request) -> web.Response:
        if not self.painel.limite_api.permitir(self.painel.ip(request)):
            return self.json({"ok": False, "erro": "muitos_pedidos"}, 429)
        s = await self.painel.sessao(request)
        if s is None:
            return self.json({"ok": False, "erro": "sem_sessao"}, 401)
        return self.json(await self._estado(int(s["guild_id"]), int(s["user_id"])))

    async def salvar(self, request: web.Request) -> web.Response:
        if not self.painel.limite_api.permitir(self.painel.ip(request)):
            return self.json({"ok": False, "erro": "muitos_pedidos"}, 429)
        s = await self.painel.sessao(request)
        if s is None:
            return self.json({"ok": False, "erro": "sem_sessao"}, 401)
        try:
            corpo = await request.json()
        except Exception:
            corpo = None
        novas = limpar(corpo.get("escolhas") if isinstance(corpo, dict) else None)
        if novas is None:
            return self.json({"ok": False, "erro": "pedido_invalido"}, 400)
        gid, uid = int(s["guild_id"]), int(s["user_id"])
        t = await self.bot.banco.talentos_obter(gid, uid)
        erro = validar(novas, t["escolhas"], pontos_de(t["niveis"]))
        if erro:
            return self.json({"ok": False, "erro": erro, **(await self._estado(gid, uid))}, 409)
        if novas != t["escolhas"]:
            await self.bot.banco.talentos_definir(gid, uid, novas)
            await self.bot.banco.auditar(gid, ator_tipo="discord", ator_id=uid, ator_nome=s["nome"], acao="talentos_salvar", alvo_tipo="site",
                                         antes=json.dumps(t["escolhas"], sort_keys=True), depois=json.dumps(novas, sort_keys=True))
        return self.json(await self._estado(gid, uid))

    async def redistribuir(self, request: web.Request) -> web.Response:
        if not self.painel.limite_api.permitir(self.painel.ip(request)):
            return self.json({"ok": False, "erro": "muitos_pedidos"}, 429)
        s = await self.painel.sessao(request)
        if s is None:
            return self.json({"ok": False, "erro": "sem_sessao"}, 401)
        gid, uid = int(s["guild_id"]), int(s["user_id"])
        t = await self.bot.banco.talentos_obter(gid, uid)
        if t["redistribuido_em"] and int(t["redistribuido_em"]) + REDISTRIBUIR_S > time.time():
            return self.json({"ok": False, "erro": "espera", **(await self._estado(gid, uid))}, 409)
        if t["escolhas"]:
            await self.bot.banco.talentos_definir(gid, uid, {}, redistribuir=True)
            await self.bot.banco.auditar(gid, ator_tipo="discord", ator_id=uid, ator_nome=s["nome"], acao="talentos_redistribuir", alvo_tipo="site",
                                         antes=json.dumps(t["escolhas"], sort_keys=True), depois="{}")
        return self.json(await self._estado(gid, uid))


async def para_o_jogo(banco: Any, gid: int, uid: int, niveis_brutos: Any) -> dict[str, Any]:
    """Na soma do vínculo: guarda os níveis que o jogo mandou (o maior de cada um) e devolve os talentos para o jogo aplicar."""
    if isinstance(niveis_brutos, dict):
        niveis = {h: v for h in HABILIDADES if isinstance((v := niveis_brutos.get(h)), int) and not isinstance(v, bool) and 0 <= v <= NIVEL_MAX}
        if niveis:
            await banco.talentos_niveis(gid, uid, niveis)
    t = await banco.talentos_obter(gid, uid)
    return {"v": int(t["versao"]), "t": t["escolhas"], "livres": max(0, pontos_de(t["niveis"]) - custo_de(t["escolhas"]))}


def registrar(app: web.Application, bot: "Kiza", painel: "Painel") -> Talentos:
    t = Talentos(bot, painel)
    app.add_routes(
        [
            web.get("/painel/api/publico/talentos", t.arvore),
            web.get("/painel/api/talentos", t.meus),
            web.post("/painel/api/talentos/salvar", t.salvar),
            web.post("/painel/api/talentos/redistribuir", t.redistribuir),
            web.options("/painel/api/talentos/{qualquer}", painel.preflight),
        ]
    )
    return t
