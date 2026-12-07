"""Mixin de `Banco`: VULPUS Forgotten Depths (Daily Aventura). Partidas, perfil de recordes e o teto diário de Caudas.

Regras de integridade (tudo em transação única, `BEGIN IMMEDIATE` do `_tx`):
- uma partida ativa por pessoa, e no máximo uma partida do tipo "daily" por dia (a escolha consome o Daily tradicional);
- a limpeza de sala é conferida DENTRO da transação com o estado fresco (dois pedidos ao mesmo tempo não pagam duas vezes);
- o encerramento só acontece se o estado ainda é "ativa" (UPDATE ... WHERE estado = 'ativa' e conferência de rowcount): repetir não paga de novo;
- as Caudas garantidas saem na MESMA transação que fecha a partida e grava o consumo do dia (teto diário).
"""
from __future__ import annotations

import json
from typing import Any, Callable, Optional

from .util import agora

ESTADOS_FIM = ("extraida", "morte", "vitoria", "expirada")


def _json(bruto: Any, padrao: Any) -> Any:
    try:
        v = json.loads(bruto or "")
        return v if isinstance(v, type(padrao)) else padrao
    except (ValueError, TypeError):
        return padrao


def partida(r: Any) -> Optional[dict[str, Any]]:
    if not r:
        return None
    return {
        "id": str(r["id"]), "guild_id": int(r["guild_id"]), "user_id": int(r["user_id"]), "modo": str(r["modo"]), "dia": str(r["dia"]), "semente": int(r["semente"]),
        "estado": str(r["estado"]), "criado_em": int(r["criado_em"]), "ultimo_ckpt": int(r["ultimo_ckpt"]), "encerrado_em": int(r["encerrado_em"]),
        "limpas": [int(x) for x in _json(r["limpas"], [])], "reliquias": [str(x) for x in _json(r["reliquias"], [])], "hp": int(r["hp"]), "hp_max": int(r["hp_max"]),
        "inimigos": int(r["inimigos"]), "tesouros": int(r["tesouros"]), "acumulado": int(r["acumulado"]), "garantido": int(r["garantido"]), "perdido": int(r["perdido"]),
        "limitado": int(r["limitado"]), "expira_em": int(r["expira_em"]), "daily_liquidado": int(r["daily_liquidado"]),
    }


class AventuraMixin:
    # ------------------------------------------------------------------ leitura
    async def aventura_obter(self, partida_id: str) -> Optional[dict[str, Any]]:
        return partida(await self._um("SELECT * FROM aventura_partidas WHERE id = ?", (partida_id,)))  # type: ignore[attr-defined]

    async def aventura_ativa(self, guild_id: int, user_id: int) -> Optional[dict[str, Any]]:
        return partida(await self._um(  # type: ignore[attr-defined]
            "SELECT * FROM aventura_partidas WHERE guild_id = ? AND user_id = ? AND estado = 'ativa' ORDER BY criado_em DESC LIMIT 1", (guild_id, user_id)))

    async def aventura_daily_do_dia(self, guild_id: int, user_id: int, dia: str) -> Optional[dict[str, Any]]:
        """A partida de Daily (qualquer estado) que a pessoa já fez nesse dia."""
        return partida(await self._um(  # type: ignore[attr-defined]
            "SELECT * FROM aventura_partidas WHERE guild_id = ? AND user_id = ? AND modo = 'daily' AND dia = ? ORDER BY criado_em DESC LIMIT 1", (guild_id, user_id, dia)))

    async def aventura_dia_usado(self, guild_id: int, user_id: int, dia: str) -> int:
        r = await self._um("SELECT caudas FROM aventura_dia WHERE guild_id = ? AND user_id = ? AND dia = ?", (guild_id, user_id, dia))  # type: ignore[attr-defined]
        return int(r["caudas"]) if r else 0

    async def aventura_historico(self, guild_id: int, user_id: int, limite: int = 10) -> list[dict[str, Any]]:
        linhas = await self._todos(  # type: ignore[attr-defined]
            "SELECT * FROM aventura_partidas WHERE guild_id = ? AND user_id = ? AND estado != 'ativa' ORDER BY criado_em DESC LIMIT ?", (guild_id, user_id, limite))
        return [partida(r) for r in linhas]  # type: ignore[misc]

    async def aventura_perfil(self, guild_id: int, user_id: int) -> dict[str, Any]:
        r = await self._um("SELECT * FROM aventura_perfil WHERE guild_id = ? AND user_id = ?", (guild_id, user_id))  # type: ignore[attr-defined]
        base = {"partidas": 0, "vitorias": 0, "mortes": 0, "extracoes": 0, "melhor_salas": 0, "maior_acumulado": 0, "inimigos_total": 0, "tesouros_total": 0,
                "tempo_total_s": 0, "melhor_tempo_s": 0, "caudas_total": 0, "conquistas": []}
        if not r:
            return base
        for k in base:
            if k != "conquistas":
                base[k] = int(r[k])
        base["conquistas"] = [str(x) for x in _json(r["conquistas"], [])]
        return base

    async def aventura_conquistas_dar(self, guild_id: int, user_id: int, novas: list[str]) -> None:
        if not novas:
            return
        async with self._tx() as conn:  # type: ignore[attr-defined]
            await conn.execute("INSERT OR IGNORE INTO aventura_perfil (guild_id, user_id) VALUES (?, ?)", (guild_id, user_id))
            r = await self._fetchone(conn, "SELECT conquistas FROM aventura_perfil WHERE guild_id = ? AND user_id = ?", (guild_id, user_id))  # type: ignore[attr-defined]
            atuais = [str(x) for x in _json(r["conquistas"], [])]
            for n in novas:
                if n not in atuais:
                    atuais.append(n)
            await conn.execute("UPDATE aventura_perfil SET conquistas = ? WHERE guild_id = ? AND user_id = ?", (json.dumps(atuais), guild_id, user_id))

    # ------------------------------------------------------------------ início
    async def aventura_criar(self, guild_id: int, user_id: int, partida_id: str, modo: str, dia: str, semente: int, duracao_s: int, hp: int) -> tuple[Optional[str], Optional[dict[str, Any]]]:
        """Cria a partida. (erro, partida): erro 'ja_ativa' / 'daily_feito' quando não pode. Tudo na mesma transação."""
        agora_ = agora()
        async with self._tx() as conn:  # type: ignore[attr-defined]
            ativa = await self._fetchone(conn, "SELECT id FROM aventura_partidas WHERE guild_id = ? AND user_id = ? AND estado = 'ativa'", (guild_id, user_id))  # type: ignore[attr-defined]
            if ativa:
                return "ja_ativa", None
            if modo == "daily":
                feito = await self._fetchone(conn, "SELECT id FROM aventura_partidas WHERE guild_id = ? AND user_id = ? AND modo = 'daily' AND dia = ?", (guild_id, user_id, dia))  # type: ignore[attr-defined]
                if feito:
                    return "daily_feito", None
            await conn.execute(
                "INSERT INTO aventura_partidas (id, guild_id, user_id, modo, dia, semente, estado, criado_em, ultimo_ckpt, expira_em, hp, hp_max) VALUES (?, ?, ?, ?, ?, ?, 'ativa', ?, ?, ?, ?, ?)",
                (partida_id, guild_id, user_id, modo, dia, semente, agora_, agora_ * 1000, agora_ + duracao_s, hp, hp),
            )
            r = await self._fetchone(conn, "SELECT * FROM aventura_partidas WHERE id = ?", (partida_id,))  # type: ignore[attr-defined]
            return None, partida(r)

    # ------------------------------------------------------------------ sala limpa
    async def aventura_sala(self, partida_id: str, guild_id: int, user_id: int, validar: Callable[[dict[str, Any], int], tuple[Optional[str], Optional[dict[str, Any]]]],
                            agora_ms: int, hp: int, hp_max: int, reliquias: list[str], reliquia_nova: Optional[str]) -> tuple[Optional[str], Optional[dict[str, Any]]]:
        """Registra a limpeza de uma sala. `validar(partida, decorrido_ms)` roda com o estado FRESCO dentro da transação e devolve (erro, resumo da sala)."""
        async with self._tx() as conn:  # type: ignore[attr-defined]
            r = await self._fetchone(conn, "SELECT * FROM aventura_partidas WHERE id = ? AND guild_id = ? AND user_id = ?", (partida_id, guild_id, user_id))  # type: ignore[attr-defined]
            p = partida(r)
            if p is None:
                return "partida_inexistente", None
            if p["estado"] != "ativa":
                return "partida_encerrada", p
            if agora_ms // 1000 > p["expira_em"]:
                return "expirada", p
            erro, sala = validar(p, agora_ms - p["ultimo_ckpt"])
            if erro or sala is None:
                return erro or "invalida", p
            limpas = p["limpas"] + [int(sala["id"])]
            inimigos = p["inimigos"] + int(sala["inimigos"])
            tesouros = p["tesouros"] + (1 if sala["tipo"] == "tesouro" else 0)
            acumulado = p["acumulado"] + int(sala["valor"])
            guardadas = list(p["reliquias"])
            if reliquia_nova and reliquia_nova not in guardadas:
                guardadas.append(reliquia_nova)
            await conn.execute(
                "UPDATE aventura_partidas SET limpas = ?, inimigos = ?, tesouros = ?, acumulado = ?, reliquias = ?, hp = ?, hp_max = ?, ultimo_ckpt = ? WHERE id = ? AND estado = 'ativa'",
                (json.dumps(limpas), inimigos, tesouros, acumulado, json.dumps(guardadas), max(0, min(hp, 40)), max(1, min(hp_max, 40)), agora_ms, partida_id),
            )
            return None, partida(await self._fetchone(conn, "SELECT * FROM aventura_partidas WHERE id = ?", (partida_id,)))  # type: ignore[attr-defined]

    # ------------------------------------------------------------------ fim
    async def aventura_encerrar(self, partida_id: str, guild_id: int, user_id: int, desfecho: str, limite_dia: int, bonus_vitoria: int,
                                chefe_limpo: bool, agora_s: Optional[int] = None) -> tuple[Optional[str], Optional[dict[str, Any]], bool]:
        """Fecha a partida e paga as Caudas garantidas, tudo ou nada. Devolve (erro, partida, fechou_agora).

        desfecho: 'extraida' (parou por aqui), 'morte', 'vitoria' (precisa do chefe limpo) ou 'expirada'. Repetir devolve o resultado já gravado, sem pagar de novo.
        """
        agora_ = agora_s if agora_s is not None else agora()
        if desfecho not in ("extraida", "morte", "vitoria", "expirada"):
            return "desfecho_invalido", None, False
        async with self._tx() as conn:  # type: ignore[attr-defined]
            r = await self._fetchone(conn, "SELECT * FROM aventura_partidas WHERE id = ? AND guild_id = ? AND user_id = ?", (partida_id, guild_id, user_id))  # type: ignore[attr-defined]
            p = partida(r)
            if p is None:
                return "partida_inexistente", None, False
            if p["estado"] != "ativa":
                return None, p, False  # já fechada: devolve o que foi gravado (idempotente)
            if desfecho == "vitoria" and not chefe_limpo:
                return "chefe_vivo", p, False
            acumulado = p["acumulado"] + (bonus_vitoria if desfecho == "vitoria" else 0)
            garantido = limitado = 0
            if desfecho in ("extraida", "vitoria"):
                if p["modo"] == "daily":
                    usado = await self._fetchone(conn, "SELECT caudas FROM aventura_dia WHERE guild_id = ? AND user_id = ? AND dia = ?", (guild_id, user_id, p["dia"]))  # type: ignore[attr-defined]
                    restante = max(0, limite_dia - (int(usado["caudas"]) if usado else 0))
                    garantido = min(acumulado, restante)
                    limitado = acumulado - garantido
                else:
                    limitado = acumulado  # treino: não paga Caudas
            perdido = acumulado if desfecho in ("morte", "expirada") else 0
            cur = await conn.execute(
                "UPDATE aventura_partidas SET estado = ?, encerrado_em = ?, acumulado = ?, garantido = ?, perdido = ?, limitado = ? WHERE id = ? AND estado = 'ativa'",
                (desfecho, agora_, acumulado, garantido, perdido, limitado, partida_id),
            )
            fechou = cur.rowcount == 1
            await cur.close()
            if not fechou:  # alguém fechou no meio: não paga
                return None, partida(await self._fetchone(conn, "SELECT * FROM aventura_partidas WHERE id = ?", (partida_id,))), False  # type: ignore[attr-defined]
            if garantido > 0:
                await self._mov(conn, guild_id, user_id, garantido, "aventura", partida_id)  # type: ignore[attr-defined]
                await conn.execute(
                    "INSERT INTO aventura_dia (guild_id, user_id, dia, caudas) VALUES (?, ?, ?, ?) ON CONFLICT(guild_id, user_id, dia) DO UPDATE SET caudas = caudas + excluded.caudas",
                    (guild_id, user_id, p["dia"], garantido),
                )
            await conn.execute("INSERT OR IGNORE INTO aventura_perfil (guild_id, user_id) VALUES (?, ?)", (guild_id, user_id))
            duracao = max(0, agora_ - p["criado_em"])
            salas = len(p["limpas"])
            await conn.execute(
                "UPDATE aventura_perfil SET partidas = partidas + 1, vitorias = vitorias + ?, mortes = mortes + ?, extracoes = extracoes + ?, "
                "melhor_salas = MAX(melhor_salas, ?), maior_acumulado = MAX(maior_acumulado, ?), inimigos_total = inimigos_total + ?, tesouros_total = tesouros_total + ?, "
                "tempo_total_s = tempo_total_s + ?, caudas_total = caudas_total + ?, "
                "melhor_tempo_s = CASE WHEN ? = 1 AND (melhor_tempo_s = 0 OR ? < melhor_tempo_s) THEN ? ELSE melhor_tempo_s END WHERE guild_id = ? AND user_id = ?",
                (1 if desfecho == "vitoria" else 0, 1 if desfecho in ("morte", "expirada") else 0, 1 if desfecho == "extraida" else 0, salas, acumulado, p["inimigos"], p["tesouros"],
                 duracao, garantido, 1 if desfecho == "vitoria" else 0, duracao, duracao, guild_id, user_id),
            )
            return None, partida(await self._fetchone(conn, "SELECT * FROM aventura_partidas WHERE id = ?", (partida_id,))), True  # type: ignore[attr-defined]

    # ------------------------------------------------------------------ rotina de limpeza e liquidação do Daily
    async def aventura_expiradas(self, agora_s: Optional[int] = None) -> list[dict[str, Any]]:
        linhas = await self._todos("SELECT * FROM aventura_partidas WHERE estado = 'ativa' AND expira_em < ?", (agora_s if agora_s is not None else agora(),))  # type: ignore[attr-defined]
        return [partida(r) for r in linhas]  # type: ignore[misc]

    async def aventura_daily_pendentes(self) -> list[dict[str, Any]]:
        """Partidas de Daily já fechadas cujo Daily tradicional (Caudas base e Jornada) ainda não foi liquidado."""
        linhas = await self._todos("SELECT * FROM aventura_partidas WHERE modo = 'daily' AND estado != 'ativa' AND daily_liquidado = 0 LIMIT 200")  # type: ignore[attr-defined]
        return [partida(r) for r in linhas]  # type: ignore[misc]

    async def aventura_daily_liquidado(self, partida_id: str) -> None:
        await self._exec("UPDATE aventura_partidas SET daily_liquidado = 1 WHERE id = ?", (partida_id,))  # type: ignore[attr-defined]

    async def aventura_estatisticas(self, guild_id: int) -> dict[str, int]:
        r = await self._um(  # type: ignore[attr-defined]
            "SELECT COUNT(*) AS n, COALESCE(SUM(garantido), 0) AS pagas, COALESCE(SUM(perdido), 0) AS perdidas, COALESCE(SUM(limitado), 0) AS limitadas "
            "FROM aventura_partidas WHERE guild_id = ? AND estado != 'ativa'", (guild_id,))
        return {"partidas": int(r["n"]), "pagas": int(r["pagas"]), "perdidas": int(r["perdidas"]), "limitadas": int(r["limitadas"])}
