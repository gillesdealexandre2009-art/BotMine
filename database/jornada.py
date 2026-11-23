"""Mixin de `Banco`: JORNADA VULPUS (daily com sequência, Shards, Selos de Proteção, conquistas, loja).

Tudo que muda saldo, selo ou sequência acontece DENTRO de uma transação (`_tx`, exclusiva). O resgate do dia é protegido pela chave primária de `jornada_dias`
(um dia por pessoa): dois cliques ao mesmo tempo nunca pagam duas vezes. Saldos nunca ficam negativos. Isolado por servidor (`guild_id` em tudo).
"""
from __future__ import annotations

import json
from datetime import date
from typing import Any, Optional

from utils import jornada as J

from .util import agora


class JornadaMixin:
    # ------------------------------------------------------------------ configuração editável (o que o servidor mudou vale mais que o padrão)
    async def jornada_config(self, guild_id: int) -> dict[str, Any]:
        cfg = await self.cfg(guild_id)  # type: ignore[attr-defined]
        shards = dict(J.SHARDS_POR_DIA_PADRAO)
        try:
            for k, v in json.loads(cfg.get("jornada_shards") or "{}").items():
                if str(k).isdigit() and 1 <= int(k) <= J.TAMANHO_CICLO and isinstance(v, int) and 0 <= v <= 100000:
                    shards[int(k)] = v
        except ValueError:
            pass
        conquistas = {k: dict(v) for k, v in J.CONQUISTAS_PADRAO.items()}
        try:
            for k, v in json.loads(cfg.get("jornada_conquistas") or "{}").items():
                if str(k).isdigit() and int(k) in conquistas and isinstance(v, dict):
                    if isinstance(v.get("shards"), int) and 0 <= v["shards"] <= 1000000:
                        conquistas[int(k)]["shards"] = v["shards"]
        except ValueError:
            pass
        maximo = await self.ajuste(guild_id, "jornada_max_protecoes")  # type: ignore[attr-defined]
        return {"shards": shards, "conquistas": conquistas, "max_protecoes": max(0, min(maximo, 10))}

    async def jornada_definir_shards_do_dia(self, guild_id: int, posicao: int, valor: int) -> None:
        cfg = await self.cfg(guild_id)  # type: ignore[attr-defined]
        try:
            atual = json.loads(cfg.get("jornada_shards") or "{}")
        except ValueError:
            atual = {}
        atual[str(int(posicao))] = int(valor)
        await self.set_config(guild_id, "jornada_shards", json.dumps(atual))  # type: ignore[attr-defined]

    # ------------------------------------------------------------------ leitura
    async def jornada_perfil(self, guild_id: int, user_id: int) -> dict[str, Any]:
        r = await self._um("SELECT * FROM jornada_perfis WHERE guild_id = ? AND user_id = ?", (guild_id, user_id))  # type: ignore[attr-defined]
        if r is None:
            return {"streak": 0, "recorde": 0, "ultimo_dia": "", "shards": 0, "protecoes": 0, "total_resgates": 0, "primeiro_dia": ""}
        return {k: r[k] for k in ("streak", "recorde", "ultimo_dia", "shards", "protecoes", "total_resgates", "primeiro_dia")}

    async def jornada_dias(self, guild_id: int, user_id: int, desde: str) -> dict[str, str]:
        linhas = await self._todos("SELECT dia, resultado FROM jornada_dias WHERE guild_id = ? AND user_id = ? AND dia >= ?", (guild_id, user_id, desde))  # type: ignore[attr-defined]
        return {r["dia"]: r["resultado"] for r in linhas}

    async def jornada_historico(self, guild_id: int, user_id: int, limite: int = 15):
        return await self._todos(  # type: ignore[attr-defined]
            "SELECT * FROM jornada_historico WHERE guild_id = ? AND user_id = ? ORDER BY id DESC LIMIT ?", (guild_id, user_id, max(1, min(limite, 50)))
        )

    async def jornada_conquistadas(self, guild_id: int, user_id: int) -> dict[int, int]:
        linhas = await self._todos("SELECT dia, em FROM jornada_conquistas WHERE guild_id = ? AND user_id = ?", (guild_id, user_id))  # type: ignore[attr-defined]
        return {int(r["dia"]): int(r["em"]) for r in linhas}

    async def jornada_posse(self, guild_id: int, user_id: int) -> dict[str, dict[str, Any]]:
        linhas = await self._todos("SELECT item, qtd, equipado FROM jornada_posse WHERE guild_id = ? AND user_id = ?", (guild_id, user_id))  # type: ignore[attr-defined]
        return {r["item"]: {"qtd": int(r["qtd"]), "equipado": bool(r["equipado"])} for r in linhas}

    # ------------------------------------------------------------------ helpers dentro da transação
    @staticmethod
    async def _jperfil(conn, guild_id: int, user_id: int) -> dict[str, Any]:
        await conn.execute("INSERT OR IGNORE INTO jornada_perfis (guild_id, user_id, criado_em) VALUES (?, ?, ?)", (guild_id, user_id, agora()))
        cur = await conn.execute("SELECT * FROM jornada_perfis WHERE guild_id = ? AND user_id = ?", (guild_id, user_id))
        try:
            r = await cur.fetchone()
        finally:
            await cur.close()
        return dict(r)

    @staticmethod
    async def _jhist(conn, guild_id: int, user_id: int, tipo: str, texto: str, shards: int = 0, streak: int = 0, dia: str = "", ator: int = 0) -> None:
        await conn.execute(
            "INSERT INTO jornada_historico (guild_id, user_id, tipo, texto, shards, streak, dia, ator, criado_em) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (guild_id, user_id, tipo, texto[:300], shards, streak, dia, ator, agora()),
        )

    # ------------------------------------------------------------------ o resgate do dia
    async def jornada_resgatar(self, guild_id: int, user_id: int, hoje: date) -> Optional[dict[str, Any]]:
        """Resgata a Jornada de hoje. None se já resgatou hoje (inclusive dois cliques ao mesmo tempo). Tudo ou nada, numa transação."""
        cfg = await self.jornada_config(guild_id)
        async with self._tx() as conn:  # type: ignore[attr-defined]
            p = await self._jperfil(conn, guild_id, user_id)
            ja = await self._fetchall(conn, "SELECT dia FROM jornada_conquistas WHERE guild_id = ? AND user_id = ?", (guild_id, user_id))  # type: ignore[attr-defined]
            plano = J.planejar_resgate(p["ultimo_dia"] or None, hoje, int(p["streak"]), int(p["protecoes"]), {int(r["dia"]) for r in ja}, cfg["shards"], cfg["conquistas"])
            if plano.duplicado:
                return None
            hoje_s = J.dia_str(hoje)
            # a chave primária é a trava contra resgate duplicado: se o dia já existe, nada é pago
            cur = await conn.execute("INSERT OR IGNORE INTO jornada_dias (guild_id, user_id, dia, resultado) VALUES (?, ?, ?, 'resgatou')", (guild_id, user_id, hoje_s))
            inseriu = cur.rowcount == 1
            await cur.close()
            if not inseriu:
                return None
            for d in plano.dias_protegidos:
                await conn.execute("INSERT OR IGNORE INTO jornada_dias (guild_id, user_id, dia, resultado) VALUES (?, ?, ?, 'protegido')", (guild_id, user_id, d))
            if plano.dias_protegidos:
                await self._jhist(conn, guild_id, user_id, "protecao_usada", f"{plano.protecoes_gastas} Selo(s) de Proteção cobriram {plano.protecoes_gastas} dia(s) perdido(s).", 0, plano.nova_sequencia, hoje_s)
            if plano.perdeu_sequencia:
                await self._jhist(conn, guild_id, user_id, "sequencia_perdida", f"A sequência de {plano.sequencia_anterior} dia(s) se apagou.", 0, 0, hoje_s)
            protecoes = int(p["protecoes"]) - plano.protecoes_gastas
            ganhas = min(plano.protecoes_ganhas, max(0, cfg["max_protecoes"] - protecoes))  # respeita o limite
            protecoes += ganhas
            shards = int(p["shards"]) + plano.shards
            recorde = max(int(p["recorde"]), plano.nova_sequencia)
            await conn.execute(
                "UPDATE jornada_perfis SET streak = ?, recorde = ?, ultimo_dia = ?, shards = ?, protecoes = ?, total_resgates = total_resgates + 1, "
                "primeiro_dia = CASE WHEN primeiro_dia = '' THEN ? ELSE primeiro_dia END WHERE guild_id = ? AND user_id = ?",
                (plano.nova_sequencia, recorde, hoje_s, shards, protecoes, hoje_s, guild_id, user_id),
            )
            extra_conquistas = sum(int(cfg["conquistas"][d].get("shards", 0)) for d in plano.conquistas)  # cada conquista tem a sua linha; o daily guarda só o dele
            await self._jhist(conn, guild_id, user_id, "daily", f"Dia {plano.nova_sequencia} da Jornada.", plano.shards - extra_conquistas, plano.nova_sequencia, hoje_s)
            itens_novos: list[str] = []
            for dia in plano.conquistas:
                c = cfg["conquistas"][dia]
                await conn.execute("INSERT OR IGNORE INTO jornada_conquistas (guild_id, user_id, dia, em) VALUES (?, ?, ?, ?)", (guild_id, user_id, dia, agora()))
                await self._jhist(conn, guild_id, user_id, "conquista", f"Conquista: {c['nome']} ({dia} dias).", int(c.get("shards", 0)), plano.nova_sequencia, hoje_s)
                for chave in ("item", "item2"):
                    if c.get(chave):
                        await conn.execute(
                            "INSERT INTO jornada_posse (guild_id, user_id, item, qtd, equipado) VALUES (?, ?, ?, 1, 0) ON CONFLICT(guild_id, user_id, item) DO NOTHING", (guild_id, user_id, c[chave])
                        )
                        itens_novos.append(c[chave])
            return {
                "streak": plano.nova_sequencia, "recorde": recorde, "shards_ganhos": plano.shards, "shards_do_dia": plano.shards - extra_conquistas, "shards": shards, "protecoes": protecoes, "posicao_ciclo": plano.posicao_ciclo,
                "protecoes_gastas": plano.protecoes_gastas, "perdeu_sequencia": plano.perdeu_sequencia, "sequencia_anterior": plano.sequencia_anterior,
                "protecoes_ganhas": ganhas, "conquistas": plano.conquistas, "itens_novos": itens_novos,
            }

    # ------------------------------------------------------------------ loja
    async def jornada_comprar(self, guild_id: int, user_id: int, chave: str, hoje: date) -> tuple[bool, str, dict[str, Any]]:
        """(ok, motivo, dados). Motivos de recusa: item, indisponivel, ja_tem, limite, saldo. O saldo nunca fica negativo e o preço sai na mesma transação do item."""
        item = J.ITENS.get(chave)
        if item is None:
            return False, "item", {}
        if not J.disponivel(item, hoje):
            return False, "indisponivel", {}
        cfg = await self.jornada_config(guild_id)
        async with self._tx() as conn:  # type: ignore[attr-defined]
            p = await self._jperfil(conn, guild_id, user_id)
            if item.empilha:
                if int(p["protecoes"]) >= cfg["max_protecoes"]:
                    return False, "limite", {"max": cfg["max_protecoes"]}
            else:
                ja = await self._fetchone(conn, "SELECT 1 AS x FROM jornada_posse WHERE guild_id = ? AND user_id = ? AND item = ?", (guild_id, user_id, chave))  # type: ignore[attr-defined]
                if ja is not None:
                    return False, "ja_tem", {}
            if int(p["shards"]) < item.preco:
                return False, "saldo", {"faltam": item.preco - int(p["shards"])}
            await conn.execute("UPDATE jornada_perfis SET shards = shards - ? WHERE guild_id = ? AND user_id = ? AND shards >= ?", (item.preco, guild_id, user_id, item.preco))
            if item.empilha:
                await conn.execute("UPDATE jornada_perfis SET protecoes = protecoes + 1 WHERE guild_id = ? AND user_id = ?", (guild_id, user_id))
            else:
                await conn.execute("INSERT INTO jornada_posse (guild_id, user_id, item, qtd, equipado) VALUES (?, ?, ?, 1, 0)", (guild_id, user_id, chave))
            await conn.execute("INSERT INTO jornada_compras (guild_id, user_id, item, preco, criado_em) VALUES (?, ?, ?, ?, ?)", (guild_id, user_id, chave, item.preco, agora()))
            await self._jhist(conn, guild_id, user_id, "compra", f"Comprou {item.nome}.", -item.preco)
            novo = await self._jperfil(conn, guild_id, user_id)
            return True, "ok", {"shards": int(novo["shards"]), "protecoes": int(novo["protecoes"]), "item": item.nome}

    async def jornada_equipar(self, guild_id: int, user_id: int, chave: str, equipar: bool = True) -> bool:
        """Equipa (um por tipo: título, insígnia ou tema) ou desequipa. Só vale para o que a pessoa tem."""
        item = J.ITENS.get(chave)
        if item is None or item.tipo not in ("titulo", "insignia", "cosmetico", "sazonal"):
            return False
        async with self._tx() as conn:  # type: ignore[attr-defined]
            if await self._fetchone(conn, "SELECT 1 AS x FROM jornada_posse WHERE guild_id = ? AND user_id = ? AND item = ?", (guild_id, user_id, chave)) is None:  # type: ignore[attr-defined]
                return False
            if equipar:
                grupos = {"titulo": ("titulo",), "insignia": ("insignia", "sazonal"), "sazonal": ("insignia", "sazonal"), "cosmetico": ("cosmetico",)}
                iguais = [k for k, v in J.ITENS.items() if v.tipo in grupos[item.tipo]]
                for k in iguais:
                    await conn.execute("UPDATE jornada_posse SET equipado = 0 WHERE guild_id = ? AND user_id = ? AND item = ?", (guild_id, user_id, k))
            await conn.execute("UPDATE jornada_posse SET equipado = ? WHERE guild_id = ? AND user_id = ? AND item = ?", (1 if equipar else 0, guild_id, user_id, chave))
            return True

    # ------------------------------------------------------------------ administração (cada ação deixa linha no histórico da pessoa)
    async def jornada_admin_shards(self, guild_id: int, user_id: int, delta: int, admin_id: int, motivo: str = "") -> dict[str, int]:
        """Soma ou tira Shards. Tirar nunca passa do que a pessoa tem (não fica negativo). Devolve o que foi aplicado e o saldo."""
        async with self._tx() as conn:  # type: ignore[attr-defined]
            p = await self._jperfil(conn, guild_id, user_id)
            aplicado = delta if delta >= 0 else -min(-delta, int(p["shards"]))
            await conn.execute("UPDATE jornada_perfis SET shards = shards + ? WHERE guild_id = ? AND user_id = ?", (aplicado, guild_id, user_id))
            await self._jhist(conn, guild_id, user_id, "admin", f"Admin ajustou Shards ({aplicado:+d}). {motivo}".strip(), aplicado, ator=admin_id)
            return {"aplicado": aplicado, "shards": int(p["shards"]) + aplicado}

    async def jornada_admin_protecoes(self, guild_id: int, user_id: int, delta: int, admin_id: int, motivo: str = "") -> dict[str, int]:
        cfg = await self.jornada_config(guild_id)
        async with self._tx() as conn:  # type: ignore[attr-defined]
            p = await self._jperfil(conn, guild_id, user_id)
            atual = int(p["protecoes"])
            novo = max(0, min(atual + delta, cfg["max_protecoes"]))
            await conn.execute("UPDATE jornada_perfis SET protecoes = ? WHERE guild_id = ? AND user_id = ?", (novo, guild_id, user_id))
            await self._jhist(conn, guild_id, user_id, "admin", f"Admin ajustou Selos de Proteção ({novo - atual:+d}). {motivo}".strip(), 0, ator=admin_id)
            return {"aplicado": novo - atual, "protecoes": novo}

    async def jornada_admin_resetar(self, guild_id: int, user_id: int, admin_id: int) -> None:
        """Apaga TUDO da pessoa na Jornada (perfil, dias, conquistas, posse, compras, histórico). A ação fica na auditoria geral do servidor (quem chama registra)."""
        async with self._tx() as conn:  # type: ignore[attr-defined]
            for tabela in ("jornada_perfis", "jornada_dias", "jornada_conquistas", "jornada_posse", "jornada_compras", "jornada_historico"):
                await conn.execute(f"DELETE FROM {tabela} WHERE guild_id = ? AND user_id = ?", (guild_id, user_id))
            await self._jhist(conn, guild_id, user_id, "admin", "A Jornada foi reiniciada por um admin.", 0, ator=admin_id)

    async def jornada_estatisticas(self, guild_id: int, hoje: date) -> dict[str, Any]:
        r = await self._um(  # type: ignore[attr-defined]
            "SELECT COUNT(*) AS pessoas, COALESCE(SUM(shards), 0) AS shards, COALESCE(MAX(recorde), 0) AS recorde, COALESCE(MAX(streak), 0) AS maior_atual, "
            "COALESCE(SUM(total_resgates), 0) AS resgates, COALESCE(SUM(protecoes), 0) AS protecoes FROM jornada_perfis WHERE guild_id = ?", (guild_id,))
        compras = await self._um("SELECT COUNT(*) AS n, COALESCE(SUM(preco), 0) AS shards FROM jornada_compras WHERE guild_id = ?", (guild_id,))  # type: ignore[attr-defined]
        ativos = await self._um(  # type: ignore[attr-defined]
            "SELECT COUNT(*) AS n FROM jornada_perfis WHERE guild_id = ? AND streak > 0 AND ultimo_dia >= ?", (guild_id, J.dia_str(hoje)))
        return {**{k: int(r[k]) for k in r.keys()}, "compras": int(compras["n"]), "shards_gastos": int(compras["shards"]), "ativos_hoje": int(ativos["n"]) if ativos else 0}

    async def jornada_apagar_servidor(self, guild_id: int) -> None:
        for tabela in ("jornada_perfis", "jornada_dias", "jornada_conquistas", "jornada_posse", "jornada_compras", "jornada_historico"):
            await self._exec(f"DELETE FROM {tabela} WHERE guild_id = ?", (guild_id,))  # type: ignore[attr-defined]
