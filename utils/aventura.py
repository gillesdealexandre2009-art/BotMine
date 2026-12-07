"""VULPUS: Forgotten Depths (Daily Aventura): as regras que o SERVIDOR confere. Funções puras, sem banco e sem Discord.

O jogo roda no navegador (SiteMine/js/aventura-*.js), mas o navegador nunca decide recompensa: o servidor sorteia a semente, gera a MESMA masmorra
(este arquivo e SiteMine/js/aventura-nucleo.js têm o mesmo algoritmo; tests/test_aventura.py compara os dois com Node) e só credita o que a
masmorra tem de verdade: salas vizinhas de uma já limpa, tempo mínimo para limpar cada uma, valor de cada sala vindo da semente.

LIMITAÇÃO CONHECIDA (documentada, não escondida): o combate acontece no navegador. Um jogador que automatize o cliente pode "limpar" as salas
na velocidade mínima permitida, mas nunca passa do teto diário de Caudas, nunca pula sala nem inventa valor. O teto e o tempo mínimo são a defesa.
"""
from __future__ import annotations

from typing import Any, Callable, Optional

M32 = 0xFFFFFFFF
LARGURA = 7
ALTURA = 7
DIRS = ((1, 0), (-1, 0), (0, 1), (0, -1))

# tipos de sala
INICIO, COMBATE, TESOURO, RECOMPENSA, DESAFIO, CHEFE = "inicio", "combate", "tesouro", "recompensa", "desafio", "chefe"

# relíquias: id -> raridade. Efeitos só existem dentro da partida (o navegador aplica); nada disso vale fora dela.
RELIQUIAS: dict[str, str] = {
    "brasa_raposa": "comum",
    "cauda_veloz": "comum",
    "lanterna_dourada": "comum",
    "folha_cura": "rara",
    "talisma_kitsune": "rara",
    "pelagem_runica": "rara",
    "pedra_lunar": "rara",
    "selo_dobrado": "epica",
    "espirito_orbital": "epica",
}
IDS_RELIQUIAS = tuple(RELIQUIAS)

# limites de segurança (os valores de economia ficam nos ajustes do servidor: aventura_*)
TEMPO_MINIMO_BASE_MS = 2000
TEMPO_MINIMO_POR_INIMIGO_MS = 1200
TEMPO_MINIMO_CHEFE_MS = 12000
MAX_SALAS = 11


def mulberry32(semente: int) -> Callable[[], float]:
    """Mesmo gerador do JavaScript (mulberry32): float em [0, 1)."""
    a = semente & M32

    def prox() -> float:
        nonlocal a
        a = (a + 0x6D2B79F5) & M32
        t = ((a ^ (a >> 15)) * (a | 1)) & M32
        t = (((t + (((t ^ (t >> 7)) * (t | 61)) & M32)) & M32) ^ t) & M32
        return ((t ^ (t >> 14)) & M32) / 4294967296

    return prox


class Rng:
    def __init__(self, semente: int) -> None:
        self._f = mulberry32(semente)

    def prox(self) -> float:
        return self._f()

    def inteiro(self, n: int) -> int:
        return int(self._f() * n)


def semente_da_sala(semente: int, sala: int) -> int:
    return (semente ^ (((sala + 1) * 0x9E3779B1) & M32)) & M32


def gerar(semente: int) -> dict[str, Any]:
    """A masmorra da semente: salas ligadas por portas (vizinhança na grade). Toda sala é alcançável a partir da sala 0."""
    r = Rng(semente)
    alvo = 9 + r.inteiro(3)
    salas: list[dict[str, Any]] = [{"id": 0, "x": 3, "y": 3}]
    mapa: dict[tuple[int, int], int] = {(3, 3): 0}
    tent = 0
    while len(salas) < alvo and tent < 600:
        tent += 1
        base = salas[r.inteiro(len(salas))]
        dx, dy = DIRS[r.inteiro(4)]
        x, y = base["x"] + dx, base["y"] + dy
        if x < 0 or y < 0 or x >= LARGURA or y >= ALTURA or (x, y) in mapa:
            continue
        viz = sum(1 for ex, ey in DIRS if (x + ex, y + ey) in mapa)
        if viz > 1 and not (viz == 2 and r.prox() < 0.25):
            continue
        mapa[(x, y)] = len(salas)
        salas.append({"id": len(salas), "x": x, "y": y})
    for s in salas:
        s["viz"] = [mapa[(s["x"] + ex, s["y"] + ey)] for ex, ey in DIRS if (s["x"] + ex, s["y"] + ey) in mapa]
    # distância da sala inicial (busca em largura)
    dist = {0: 0}
    fila = [0]
    while fila:
        i = fila.pop(0)
        for v in salas[i]["viz"]:
            if v not in dist:
                dist[v] = dist[i] + 1
                fila.append(v)
    for s in salas:
        s["dist"] = dist[s["id"]]
    folhas = [s["id"] for s in salas if s["id"] != 0 and len(s["viz"]) == 1]
    pool = folhas or [s["id"] for s in salas if s["id"] != 0]
    chefe = sorted(pool, key=lambda i: (-dist[i], i))[0]
    tipos: dict[int, str] = {0: INICIO, chefe: CHEFE}

    def escolher(lista: list[int]) -> Optional[int]:
        return lista[r.inteiro(len(lista))] if lista else None

    livres_folha = [i for i in folhas if i not in tipos]
    t = escolher(livres_folha)
    if t is not None:
        tipos[t] = TESOURO
    livres_folha = [i for i in folhas if i not in tipos]
    rec = escolher(livres_folha)
    if rec is None:
        rec = escolher([s["id"] for s in salas if s["id"] not in tipos and dist[s["id"]] >= 2])
    if rec is not None:
        tipos[rec] = RECOMPENSA
    des = escolher([s["id"] for s in salas if s["id"] not in tipos and dist[s["id"]] >= 2])
    if des is not None:
        tipos[des] = DESAFIO
    for s in salas:
        tipo = tipos.get(s["id"], COMBATE)
        s["tipo"] = tipo
        if tipo == COMBATE:
            s["inimigos"] = 3 + r.inteiro(3) + (1 if s["dist"] >= 3 else 0)
            s["valor"] = 3 + r.inteiro(3)
        elif tipo == TESOURO:
            s["inimigos"], s["valor"] = 0, 8 + r.inteiro(5)
        elif tipo == DESAFIO:
            s["inimigos"] = 6 + r.inteiro(3)
            s["valor"] = 12 + r.inteiro(5)
        elif tipo == CHEFE:
            s["inimigos"], s["valor"] = 1, 20
        else:
            s["inimigos"], s["valor"] = 0, 0
    return {"semente": semente, "salas": salas, "chefe": chefe}


def ofertas(semente: int, sala: int) -> list[str]:
    """As 3 relíquias do altar da sala (sempre as mesmas para a mesma semente)."""
    r = Rng(semente_da_sala(semente, sala))
    pool = list(IDS_RELIQUIAS)
    saida = []
    for _ in range(3):
        saida.append(pool.pop(r.inteiro(len(pool))))
    return saida


def tempo_minimo_ms(sala: dict[str, Any]) -> int:
    """Tempo mínimo humano para dar a sala por limpa, contado desde a limpeza da sala anterior."""
    if sala["tipo"] == CHEFE:
        return TEMPO_MINIMO_CHEFE_MS
    if sala["tipo"] in (TESOURO, RECOMPENSA):
        return 1200
    return TEMPO_MINIMO_BASE_MS + TEMPO_MINIMO_POR_INIMIGO_MS * int(sala["inimigos"])


def validar_sala(masmorra: dict[str, Any], limpas: list[int], sala_id: Any, decorrido_ms: int, reliquia: Optional[str]) -> tuple[Optional[str], Optional[dict[str, Any]]]:
    """Confere um pedido de "limpei a sala X". Devolve (erro, sala). erro None = aceito."""
    if not isinstance(sala_id, int) or isinstance(sala_id, bool) or not 0 <= sala_id < len(masmorra["salas"]):
        return "sala_invalida", None
    sala = masmorra["salas"][sala_id]
    if sala_id == 0 or sala_id in limpas:
        return "sala_repetida", None
    if not any(v in limpas or v == 0 for v in sala["viz"]):
        return "sala_inacessivel", None
    if decorrido_ms < tempo_minimo_ms(sala):
        return "rapido_demais", None
    if sala["tipo"] == RECOMPENSA:
        if reliquia not in ofertas(masmorra["semente"], sala_id):
            return "reliquia_invalida", None
    elif reliquia is not None:
        return "reliquia_invalida", None
    return None, sala


def valor_da_sala(sala: dict[str, Any]) -> int:
    return int(sala["valor"])


def conquistas_novas(stats: dict[str, Any], ja: set[str]) -> list[str]:
    """Conquistas liberadas pelos números do perfil (calculadas só no servidor)."""
    regras = {
        "primeira_descida": stats["partidas"] >= 1,
        "volta_segura": stats["extracoes"] >= 1,
        "vencedor": stats["vitorias"] >= 1,
        "persistente": stats["partidas"] >= 5,
        "cacador": stats["inimigos_total"] >= 100,
        "tesoureiro": stats["tesouros_total"] >= 10,
        "mestre_da_toca": stats["vitorias"] >= 3,
        "fundo_do_poco": stats["melhor_salas"] >= 8,
    }
    return [k for k, ok in regras.items() if ok and k not in ja]


NOMES_CONQUISTAS = {
    "primeira_descida": ("Primeira descida", "Terminou a primeira partida."),
    "volta_segura": ("Volta segura", "Parou por aqui e levou as Caudas para casa."),
    "vencedor": ("Guardião vencido", "Derrotou o Guardião da Raiz Antiga."),
    "persistente": ("Persistente", "Jogou 5 partidas."),
    "cacador": ("Caçador", "Derrotou 100 inimigos."),
    "tesoureiro": ("Tesoureiro", "Abriu 10 baús."),
    "mestre_da_toca": ("Mestre da Toca", "Venceu 3 vezes."),
    "fundo_do_poco": ("Fundo do poço", "Limpou 8 salas numa só partida."),
}
