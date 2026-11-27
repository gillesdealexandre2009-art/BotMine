"""Mixin de `Banco`: servidores permitidos e sistema de parcerias (pedidos, códigos, destinos de divulgação, histórico, prospecção, relatório).

Tudo que precisa ser atômico (consumir código, reivindicar o próximo envio, marcar relatório como enviado) é uma única instrução condicional
(UPDATE ... WHERE) ou uma transação: repetir a chamada ou ter dois processos nunca duplica nada.
"""
from __future__ import annotations

import json
import sqlite3
from typing import Any, Iterable, Optional

from .util import agora

STATUS_VIVOS = ("em_analise", "ativa", "pausada")
_CAMPOS_PARCERIA = frozenset({
    "guild_id", "nome", "icone", "responsavel_id", "vinculado_por_id", "modalidade", "modalidade_pedida", "status", "promocao_pendente",
    "descricao", "descricao_pendente", "convite", "convite_pendente", "convite_vulpus_codigo", "canal_parceiro_id", "canal_vulpus_id",
    "kiza_presente", "pontuacao", "resumo", "membros_base", "ticket_id", "aprovacao_canal_id", "aprovacao_msg_id", "motivo", "nota",
    "vinculado_em", "aprovado_em", "aprovado_por", "forcada", "forcada_por", "forcada_em", "forcada_motivo", "encerrado_em", "revisao_proxima", "revisado_em",
    "cartao", "cartao_pendente", "post_canal_id", "post_msg_id", "postado_em", "renovado_em", "origem",
    "cartao_nos_dois", "post_parceiro_canal_id", "post_parceiro_msg_id", "kiza_canal_id", "movimento_aviso_em",
})
STATUS_PROSPECCAO = ("contatado", "interessado", "em_analise", "fechado", "descartado")


class ParceriasMixin:
    # ------------------------------------------------------------------ servidores permitidos
    async def servidores_todos(self):
        return await self._todos("SELECT * FROM servidores ORDER BY criado_em, guild_id")  # type: ignore[attr-defined]

    async def servidores_tipos(self) -> dict[int, str]:
        return {int(r["guild_id"]): r["tipo"] for r in await self.servidores_todos()}

    async def servidor_definir(self, guild_id: int, tipo: str, nome: str = "", origem: str = "") -> None:
        t = agora()
        await self._exec(  # type: ignore[attr-defined]
            "INSERT INTO servidores (guild_id, tipo, nome, origem, criado_em, atualizado_em) VALUES (?, ?, ?, ?, ?, ?) "
            "ON CONFLICT(guild_id) DO UPDATE SET tipo = excluded.tipo, "
            "nome = CASE WHEN excluded.nome = '' THEN servidores.nome ELSE excluded.nome END, atualizado_em = excluded.atualizado_em",
            (guild_id, tipo, nome, origem, t, t),
        )

    async def servidor_inserir_se_novo(self, guild_id: int, tipo: str, nome: str = "", origem: str = "") -> bool:
        """Registra o servidor só se ainda não existe (não rebaixa nem promove um que já está na lista)."""
        t = agora()
        n = await self._exec(  # type: ignore[attr-defined]
            "INSERT OR IGNORE INTO servidores (guild_id, tipo, nome, origem, criado_em, atualizado_em) VALUES (?, ?, ?, ?, ?, ?)",
            (guild_id, tipo, nome, origem, t, t),
        )
        return n == 1

    async def servidor_remover(self, guild_id: int) -> None:
        await self._exec("DELETE FROM servidores WHERE guild_id = ?", (guild_id,))  # type: ignore[attr-defined]

    async def servidor_tipo(self, guild_id: int) -> Optional[str]:
        linha = await self._um("SELECT tipo FROM servidores WHERE guild_id = ?", (guild_id,))  # type: ignore[attr-defined]
        return linha["tipo"] if linha else None

    async def estado_get(self, chave: str) -> Optional[str]:
        linha = await self._um("SELECT valor FROM parcerias_estado WHERE chave = ?", (chave,))  # type: ignore[attr-defined]
        return linha["valor"] if linha else None

    async def estado_set(self, chave: str, valor: str) -> None:
        await self._exec(  # type: ignore[attr-defined]
            "INSERT INTO parcerias_estado (chave, valor) VALUES (?, ?) ON CONFLICT(chave) DO UPDATE SET valor = excluded.valor", (chave, valor)
        )

    async def semear_casa(self, atuais: Iterable[tuple[int, str]], explicitos: Iterable[int] = ()) -> bool:
        """Seed ÚNICO e idempotente: adota como 'casa' os servidores em que o bot já está (ou só os de `SERVIDORES_CASA`, se algum deles
        estiver entre os atuais). Devolve True se rodou agora, False se já tinha rodado (não mexe em nada)."""
        async with self._tx() as conn:  # type: ignore[attr-defined]
            cur = await conn.execute("SELECT valor FROM parcerias_estado WHERE chave = 'seed_casa'")
            ja = await cur.fetchone()
            await cur.close()
            if ja:
                return False
            atuais = [(int(g), n) for g, n in atuais]
            explicitos = {int(x) for x in explicitos}
            ids_atuais = {g for g, _ in atuais}
            adotar = {g: n for g, n in atuais if g in explicitos} if explicitos & ids_atuais else dict(atuais)
            for g in explicitos:
                adotar.setdefault(g, "")
            t = agora()
            for g, n in adotar.items():
                await conn.execute(
                    "INSERT OR IGNORE INTO servidores (guild_id, tipo, nome, origem, criado_em, atualizado_em) VALUES (?, 'casa', ?, 'seed', ?, ?)",
                    (g, n, t, t),
                )
            await conn.execute("INSERT INTO parcerias_estado (chave, valor) VALUES ('seed_casa', ?)", (str(t),))
            return True

    async def servidores_pendentes_antigos(self, limite_ts: int):
        return await self._todos(  # type: ignore[attr-defined]
            "SELECT * FROM servidores WHERE tipo = 'pendente' AND criado_em <= ?", (limite_ts,)
        )

    # ------------------------------------------------------------------ pedidos e códigos
    async def parceria_criar(
        self, nome: str, modalidade: str, criado_por: int, responsavel_id: int, ticket_id: int, codigo_hash: str, validade_s: int
    ) -> int:
        t = agora()
        async with self._tx() as conn:  # type: ignore[attr-defined]
            cur = await conn.execute(
                "INSERT INTO parcerias (nome, modalidade_pedida, responsavel_id, ticket_id, criado_por, criado_em) VALUES (?, ?, ?, ?, ?, ?)",
                (nome, modalidade, responsavel_id, ticket_id, criado_por, t),
            )
            pid = int(cur.lastrowid)
            await cur.close()
            await conn.execute(
                "INSERT INTO parceria_codigos (parceria_id, hash, criado_por, criado_em, expira_em) VALUES (?, ?, ?, ?, ?)",
                (pid, codigo_hash, criado_por, t, t + validade_s),
            )
        return pid

    async def parceria_novo_codigo(self, parceria_id: int, codigo_hash: str, criado_por: int, validade_s: int) -> None:
        """Gera outro código para um pedido ainda sem vínculo; os anteriores deixam de valer."""
        t = agora()
        async with self._tx() as conn:  # type: ignore[attr-defined]
            await conn.execute("UPDATE parceria_codigos SET revogado = 1 WHERE parceria_id = ? AND usado_em = 0", (parceria_id,))
            await conn.execute(
                "INSERT INTO parceria_codigos (parceria_id, hash, criado_por, criado_em, expira_em) VALUES (?, ?, ?, ?, ?)",
                (parceria_id, codigo_hash, criado_por, t, t + validade_s),
            )
            await conn.execute("UPDATE parcerias SET status = 'aguardando_vinculo' WHERE id = ? AND status = 'expirada'", (parceria_id,))

    async def parceria_codigo_buscar(self, codigo_hash: str, quando: Optional[int] = None) -> tuple[str, Any]:
        """('ok'|'invalido'|'usado'|'expirado', linha do código). Não consome."""
        quando = agora() if quando is None else quando
        c = await self._um("SELECT * FROM parceria_codigos WHERE hash = ?", (codigo_hash,))  # type: ignore[attr-defined]
        if c is None or c["revogado"]:
            return "invalido", None
        if c["usado_em"]:
            return "usado", c
        if c["expira_em"] <= quando:
            return "expirado", c
        return "ok", c

    async def parceria_vincular(self, codigo_id: int, parceria_id: int, user_id: int, dados: dict[str, Any]) -> str:
        """Consome o código (uma vez só) e põe o pedido em análise com os dados do servidor. 'ok' | 'usado' | 'duplicado'."""
        t = agora()
        try:
            async with self._tx() as conn:  # type: ignore[attr-defined]
                cur = await conn.execute(
                    "UPDATE parceria_codigos SET usado_em = ?, usado_por = ?, usado_guild = ? "
                    "WHERE id = ? AND usado_em = 0 AND revogado = 0 AND expira_em > ?",
                    (t, user_id, dados["guild_id"], codigo_id, t),
                )
                ok = cur.rowcount == 1
                await cur.close()
                if not ok:
                    return "usado"
                campos = {**dados, "vinculado_por_id": user_id, "vinculado_em": t, "status": "em_analise"}
                nomes = [c for c in campos if c in _CAMPOS_PARCERIA]
                await conn.execute(
                    f"UPDATE parcerias SET {', '.join(c + ' = ?' for c in nomes)} WHERE id = ? AND status = 'aguardando_vinculo'",
                    [campos[c] for c in nomes] + [parceria_id],
                )
        except sqlite3.IntegrityError:
            return "duplicado"
        return "ok"

    # ------------------------------------------------------------------ leitura e edição
    async def parceria_obter(self, parceria_id: int):
        return await self._um("SELECT * FROM parcerias WHERE id = ?", (parceria_id,))  # type: ignore[attr-defined]

    async def parceria_viva_do_servidor(self, guild_id: int):
        """O pedido/parceria em análise, ativo ou pausado deste servidor (no máximo um, por causa do índice único)."""
        return await self._um(  # type: ignore[attr-defined]
            "SELECT * FROM parcerias WHERE guild_id = ? AND status IN ('em_analise', 'ativa', 'pausada')", (guild_id,)
        )

    async def parceria_mega_ativa(self, guild_id: int) -> bool:
        """O servidor tem uma Mega Parceria ATIVA (não pausada nem encerrada)? Só ela libera a Kiza conversar sozinha por lá."""
        r = await self._um(  # type: ignore[attr-defined]
            "SELECT 1 AS ok FROM parcerias WHERE guild_id = ? AND modalidade = 'mega' AND status = 'ativa' LIMIT 1", (guild_id,)
        )
        return r is not None

    async def parceria_do_servidor(self, guild_id: int):
        """A viva, ou a mais recente de qualquer estado."""
        viva = await self.parceria_viva_do_servidor(guild_id)
        if viva is not None:
            return viva
        return await self._um("SELECT * FROM parcerias WHERE guild_id = ? ORDER BY id DESC LIMIT 1", (guild_id,))  # type: ignore[attr-defined]

    async def parceria_listar(self, modalidade: Optional[str] = None, status: Optional[str] = None, limite: int = 50):
        sql, ps = "SELECT * FROM parcerias WHERE 1 = 1", []
        if modalidade:
            sql += " AND modalidade_pedida = ?"  # na aprovação, modalidade_pedida passa a ser igual a modalidade
            ps.append(modalidade)
        if status:
            sql += " AND status = ?"
            ps.append(status)
        return await self._todos(sql + " ORDER BY id DESC LIMIT ?", (*ps, limite))  # type: ignore[attr-defined]

    async def parceria_atualizar(self, parceria_id: int, **campos: Any) -> bool:
        nomes = [c for c in campos if c in _CAMPOS_PARCERIA]
        if len(nomes) != len(campos):
            raise ValueError(f"campo desconhecido: {set(campos) - _CAMPOS_PARCERIA}")
        if not nomes:
            return False
        n = await self._exec(  # type: ignore[attr-defined]
            f"UPDATE parcerias SET {', '.join(c + ' = ?' for c in nomes)} WHERE id = ?", [campos[c] for c in nomes] + [parceria_id]
        )
        return n == 1

    async def parceria_mudar_status(self, parceria_id: int, de: Iterable[str], para: str, onde: str = "", **campos: Any) -> bool:
        """Troca o status só se o atual estiver em `de` (evita dois cliques seguidos fazerem a coisa duas vezes)."""
        de = tuple(de)
        nomes = [c for c in campos if c in _CAMPOS_PARCERIA]
        sets = ", ".join(["status = ?"] + [c + " = ?" for c in nomes])
        marcas = ",".join("?" * len(de))
        try:
            n = await self._exec(  # type: ignore[attr-defined]
                f"UPDATE parcerias SET {sets} WHERE id = ? AND status IN ({marcas})" + (f" AND {onde}" if onde else ""), [para, *[campos[c] for c in nomes], parceria_id, *de]
            )
        except sqlite3.IntegrityError:
            return False
        return n == 1

    async def parcerias_mega_ativas(self) -> int:
        linha = await self._um("SELECT COUNT(*) AS n FROM parcerias WHERE modalidade = 'mega' AND status IN ('ativa', 'pausada')")  # type: ignore[attr-defined]
        return int(linha["n"])

    async def parcerias_ativas(self):
        return await self._todos("SELECT * FROM parcerias WHERE status = 'ativa' ORDER BY modalidade DESC, aprovado_em, id")  # type: ignore[attr-defined]

    async def parcerias_publicas(self):
        """Só mega ATIVAS (pausada e encerrada não aparecem), com descrição e convite já aprovados."""
        return await self._todos(  # type: ignore[attr-defined]
            "SELECT guild_id, nome, descricao, convite, icone, aprovado_em FROM parcerias "
            "WHERE modalidade = 'mega' AND status = 'ativa' AND descricao <> '' AND convite <> '' ORDER BY aprovado_em, id"
        )

    async def parcerias_para_revisar(self, ate: int):
        return await self._todos(  # type: ignore[attr-defined]
            "SELECT * FROM parcerias WHERE status = 'ativa' AND revisao_proxima > 0 AND revisao_proxima <= ? ORDER BY revisao_proxima", (ate,)
        )

    async def parcerias_codigo_expirado(self, ate: int):
        return await self._todos(  # type: ignore[attr-defined]
            "SELECT p.* FROM parcerias p WHERE p.status = 'aguardando_vinculo' AND NOT EXISTS "
            "(SELECT 1 FROM parceria_codigos c WHERE c.parceria_id = p.id AND c.revogado = 0 AND c.usado_em = 0 AND c.expira_em > ?)",
            (ate,),
        )

    async def parceria_por_convite_vulpus(self, codigo: str):
        return await self._um(  # type: ignore[attr-defined]
            "SELECT * FROM parcerias WHERE convite_vulpus_codigo = ? AND convite_vulpus_codigo <> '' AND status IN ('ativa', 'pausada')", (codigo,)
        )

    # ------------------------------------------------------------------ destinos (divulgação)
    async def destino_salvar(self, parceria_id: int, direcao: str, guild_id: int, canal_id: int, proximo_em: int) -> None:
        await self._exec(  # type: ignore[attr-defined]
            "INSERT INTO parceria_destinos (parceria_id, direcao, guild_id, canal_id, proximo_em) VALUES (?, ?, ?, ?, ?) "
            "ON CONFLICT(parceria_id, direcao) DO UPDATE SET guild_id = excluded.guild_id, canal_id = excluded.canal_id, proximo_em = excluded.proximo_em",
            (parceria_id, direcao, guild_id, canal_id, proximo_em),
        )

    async def destinos_da_parceria(self, parceria_id: int):
        return await self._todos("SELECT * FROM parceria_destinos WHERE parceria_id = ? ORDER BY direcao DESC", (parceria_id,))  # type: ignore[attr-defined]

    async def destino_obter(self, parceria_id: int, direcao: str):
        return await self._um(  # type: ignore[attr-defined]
            "SELECT * FROM parceria_destinos WHERE parceria_id = ? AND direcao = ?", (parceria_id, direcao)
        )

    async def destinos_apagar(self, parceria_id: int) -> None:
        await self._exec("DELETE FROM parceria_destinos WHERE parceria_id = ?", (parceria_id,))  # type: ignore[attr-defined]

    async def destino_reivindicar(self, token: str, quando: int, claim_s: int = 120):
        """Pega, de forma atômica, UM destino devido (de mega ativa, não pausado, sem reivindicação viva). None se não há."""
        n = await self._exec(  # type: ignore[attr-defined]
            "UPDATE parceria_destinos SET claim_token = ?, claim_ate = ? WHERE id = ("
            "SELECT d.id FROM parceria_destinos d JOIN parcerias p ON p.id = d.parceria_id "
            "WHERE d.proximo_em > 0 AND d.proximo_em <= ? AND d.pausado = 0 AND d.claim_ate <= ? "
            "AND p.status = 'ativa' AND p.modalidade = 'mega' ORDER BY d.proximo_em, d.id LIMIT 1)",
            (token, quando + claim_s, quando, quando),
        )
        if n != 1:
            return None
        return await self._um("SELECT * FROM parceria_destinos WHERE claim_token = ? AND claim_ate > ?", (token, quando))  # type: ignore[attr-defined]

    async def destino_concluir(
        self, destino_id: int, token: str, *, proximo_em: int, ultimo_envio: Optional[int] = None, templates: Optional[list[str]] = None
    ) -> bool:
        sets, ps = ["proximo_em = ?", "claim_token = ''", "claim_ate = 0"], [proximo_em]
        if ultimo_envio is not None:
            sets.append("ultimo_envio = ?")
            ps.append(ultimo_envio)
        if templates is not None:
            sets.append("ultimos_templates = ?")
            ps.append(json.dumps(templates[-3:]))
        n = await self._exec(  # type: ignore[attr-defined]
            f"UPDATE parceria_destinos SET {', '.join(sets)} WHERE id = ? AND claim_token = ?", [*ps, destino_id, token]
        )
        return n == 1

    async def destino_adiar_outro(self, parceria_id: int, direcao: str, minimo_em: int) -> None:
        """A outra direção nunca fica antes de `minimo_em` (é isso que faz as duas direções se alternarem)."""
        await self._exec(  # type: ignore[attr-defined]
            "UPDATE parceria_destinos SET proximo_em = ? WHERE parceria_id = ? AND direcao <> ? AND proximo_em < ?",
            (minimo_em, parceria_id, direcao, minimo_em),
        )

    async def destino_pausar(self, destino_id: int, motivo: str, erro: str = "") -> bool:
        """Pausa SÓ este destino. True se mudou agora (False se já estava pausado: o aviso à equipe só sai uma vez)."""
        n = await self._exec(  # type: ignore[attr-defined]
            "UPDATE parceria_destinos SET pausado = 1, pausa_motivo = ?, erro_ultimo = ?, erro_em = ?, claim_token = '', claim_ate = 0 "
            "WHERE id = ? AND pausado = 0",
            (motivo, erro[:300], agora(), destino_id),
        )
        return n == 1

    async def destino_retomar(self, destino_id: int, proximo_em: int) -> None:
        await self._exec(  # type: ignore[attr-defined]
            "UPDATE parceria_destinos SET pausado = 0, pausa_motivo = '', proximo_em = ?, claim_token = '', claim_ate = 0 WHERE id = ?",
            (proximo_em, destino_id),
        )

    async def destino_definir_canal(self, destino_id: int, canal_id: int) -> None:
        await self._exec("UPDATE parceria_destinos SET canal_id = ? WHERE id = ?", (canal_id, destino_id))  # type: ignore[attr-defined]

    # ------------------------------------------------------------------ histórico
    async def envio_registrar(
        self, parceria_id: int, direcao: str, guild_id: int, canal_id: int, template: str, resultado: str, erro: str = ""
    ) -> None:
        await self._exec(  # type: ignore[attr-defined]
            "INSERT INTO parceria_envios (parceria_id, direcao, guild_id, canal_id, template, resultado, erro, criado_em) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (parceria_id, direcao, guild_id, canal_id, template, resultado, erro[:300], agora()),
        )

    async def envios_da_parceria(self, parceria_id: int, limite: int = 15, so_erros: bool = False):
        extra = " AND resultado = 'erro'" if so_erros else ""
        return await self._todos(  # type: ignore[attr-defined]
            f"SELECT * FROM parceria_envios WHERE parceria_id = ?{extra} ORDER BY id DESC LIMIT ?", (parceria_id, limite)
        )

    async def envios_ok_desde(self, desde: int) -> int:
        linha = await self._um("SELECT COUNT(*) AS n FROM parceria_envios WHERE resultado = 'ok' AND criado_em >= ?", (desde,))  # type: ignore[attr-defined]
        return int(linha["n"])

    # ------------------------------------------------------------------ prospecção
    async def prospeccao_criar(self, nome: str, contato_por: str, canal_contato: str, nota: str, lembrete_em: int, criado_por: int) -> int:
        t = agora()
        async with self._tx() as conn:  # type: ignore[attr-defined]
            cur = await conn.execute(
                "INSERT INTO parceria_prospeccao (nome, contato_por, canal_contato, nota, lembrete_em, criado_por, criado_em, atualizado_em) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (nome, contato_por, canal_contato, nota, lembrete_em, criado_por, t, t),
            )
            pid = int(cur.lastrowid)
            await cur.close()
        return pid

    async def prospeccao_obter(self, pid: int):
        return await self._um("SELECT * FROM parceria_prospeccao WHERE id = ?", (pid,))  # type: ignore[attr-defined]

    async def prospeccao_listar(self, status: Optional[str] = None, limite: int = 25):
        if status:
            return await self._todos(  # type: ignore[attr-defined]
                "SELECT * FROM parceria_prospeccao WHERE status = ? ORDER BY atualizado_em DESC LIMIT ?", (status, limite)
            )
        return await self._todos("SELECT * FROM parceria_prospeccao ORDER BY atualizado_em DESC LIMIT ?", (limite,))  # type: ignore[attr-defined]

    async def prospeccao_atualizar(self, pid: int, status: Optional[str] = None, nota: Optional[str] = None, lembrete_em: Optional[int] = None) -> bool:
        sets, ps = ["atualizado_em = ?"], [agora()]
        if status is not None:
            sets.append("status = ?")
            ps.append(status)
        if nota is not None:
            sets.append("nota = ?")
            ps.append(nota)
        if lembrete_em is not None:
            sets += ["lembrete_em = ?", "lembrete_enviado_em = 0"]
            ps.append(lembrete_em)
        n = await self._exec(f"UPDATE parceria_prospeccao SET {', '.join(sets)} WHERE id = ?", [*ps, pid])  # type: ignore[attr-defined]
        return n == 1

    async def prospeccao_lembretes_devidos(self, quando: int):
        return await self._todos(  # type: ignore[attr-defined]
            "SELECT * FROM parceria_prospeccao WHERE lembrete_em > 0 AND lembrete_em <= ? AND lembrete_enviado_em = 0 "
            "AND status NOT IN ('fechado', 'descartado') ORDER BY lembrete_em",
            (quando,),
        )

    async def prospeccao_lembrete_marcar(self, pid: int) -> bool:
        n = await self._exec(  # type: ignore[attr-defined]
            "UPDATE parceria_prospeccao SET lembrete_enviado_em = ? WHERE id = ? AND lembrete_enviado_em = 0", (agora(), pid)
        )
        return n == 1

    # ------------------------------------------------------------------ relatório mensal (só contagens)
    async def entrada_registrar(self, parceria_id: int, mes: str) -> None:
        await self._exec(  # type: ignore[attr-defined]
            "INSERT INTO parceria_entradas (parceria_id, mes, entradas) VALUES (?, ?, 1) "
            "ON CONFLICT(parceria_id, mes) DO UPDATE SET entradas = entradas + 1",
            (parceria_id, mes),
        )

    async def entradas_do_mes(self, parceria_id: int, mes: str) -> int:
        linha = await self._um("SELECT entradas FROM parceria_entradas WHERE parceria_id = ? AND mes = ?", (parceria_id, mes))  # type: ignore[attr-defined]
        return int(linha["entradas"]) if linha else 0

    async def relatorio_reivindicar(self, parceria_id: int, mes: str, lado: str, entradas: int) -> bool:
        """Marca o relatório do mês como enviado para um lado ('equipe' ou 'parceiro') ANTES de enviar. True só na primeira vez."""
        assert lado in ("equipe", "parceiro")
        col = f"{lado}_enviado_em"
        await self._exec(  # type: ignore[attr-defined]
            "INSERT OR IGNORE INTO parceria_relatorios (parceria_id, mes, entradas) VALUES (?, ?, ?)", (parceria_id, mes, entradas)
        )
        n = await self._exec(  # type: ignore[attr-defined]
            f"UPDATE parceria_relatorios SET {col} = ? WHERE parceria_id = ? AND mes = ? AND {col} = 0", (agora(), parceria_id, mes)
        )
        return n == 1

    async def relatorio_desfazer(self, parceria_id: int, mes: str, lado: str) -> None:
        assert lado in ("equipe", "parceiro")
        await self._exec(  # type: ignore[attr-defined]
            f"UPDATE parceria_relatorios SET {lado}_enviado_em = 0 WHERE parceria_id = ? AND mes = ?", (parceria_id, mes)
        )

    async def relatorio_do_mes(self, parceria_id: int, mes: str):
        return await self._um("SELECT * FROM parceria_relatorios WHERE parceria_id = ? AND mes = ?", (parceria_id, mes))  # type: ignore[attr-defined]

    # ------------------------------------------------------------------ solicitação pelo painel público e ligação com a prospecção
    async def parceria_solicitar(self, nome: str, modalidade: str, user_id: int, convite_url: str, resumo: str) -> int:
        """Pedido vindo do painel "Pedir parceria": nasce PENDENTE (status 'solicitada'), ainda sem código. A equipe decide."""
        t = agora()
        async with self._tx() as conn:  # type: ignore[attr-defined]
            cur = await conn.execute(
                "INSERT INTO parcerias (nome, modalidade_pedida, responsavel_id, convite_pendente, resumo, status, criado_por, criado_em) "
                "VALUES (?, ?, ?, ?, ?, 'solicitada', ?, ?)",
                (nome, modalidade, user_id, convite_url, resumo, user_id, t),
            )
            pid = int(cur.lastrowid)
            await cur.close()
        return pid

    async def parceria_duplicada(self, nome: str, convite_url: str = "", guild_id: Optional[int] = None):
        """Algum pedido/parceria ainda vivo com o mesmo nome, o mesmo convite ou o mesmo servidor? (devolve a linha ou None)"""
        vivos = "('solicitada', 'aguardando_vinculo', 'em_analise', 'ativa', 'pausada')"
        linha = await self._um(  # type: ignore[attr-defined]
            f"SELECT * FROM parcerias WHERE status IN {vivos} AND (lower(nome) = lower(?) "
            f"OR (? <> '' AND (convite_pendente = ? OR convite = ?)) OR (? IS NOT NULL AND guild_id = ?)) LIMIT 1",
            (nome.strip(), convite_url, convite_url, convite_url, guild_id, guild_id),
        )
        return linha

    async def parceria_liberar_solicitacao(self, parceria_id: int, codigo_hash: str, criado_por: int, validade_s: int) -> bool:
        """'solicitada' -> 'aguardando_vinculo' com um código novo, numa transação só (clicar duas vezes não gera dois códigos)."""
        t = agora()
        async with self._tx() as conn:  # type: ignore[attr-defined]
            cur = await conn.execute("UPDATE parcerias SET status = 'aguardando_vinculo' WHERE id = ? AND status = 'solicitada'", (parceria_id,))
            ok = cur.rowcount == 1
            await cur.close()
            if not ok:
                return False
            await conn.execute(
                "INSERT INTO parceria_codigos (parceria_id, hash, criado_por, criado_em, expira_em) VALUES (?, ?, ?, ?, ?)",
                (parceria_id, codigo_hash, criado_por, t, t + validade_s),
            )
        return True

    async def prospeccao_ligar(self, pid: int, parceria_id: int) -> None:
        await self._exec(  # type: ignore[attr-defined]
            "UPDATE parceria_prospeccao SET parceria_id = ?, atualizado_em = ? WHERE id = ?", (parceria_id, agora(), pid)
        )

    async def prospeccao_da_parceria(self, parceria_id: int):
        return await self._um("SELECT * FROM parceria_prospeccao WHERE parceria_id = ?", (parceria_id,))  # type: ignore[attr-defined]

    async def prospeccao_avancar(self, parceria_id: int, de: Iterable[str], para: str) -> bool:
        """O funil anda sozinho: só muda se o status atual do contato estiver em `de`."""
        de = tuple(de)
        n = await self._exec(  # type: ignore[attr-defined]
            f"UPDATE parceria_prospeccao SET status = ?, atualizado_em = ? WHERE parceria_id = ? AND status IN ({','.join('?' * len(de))})",
            (para, agora(), parceria_id, *de),
        )
        return n >= 1

    async def parceria_reivindicar_revisao(self, parceria_id: int, esperado: int, novo: int) -> bool:
        """Compare-and-set: só um processo pega a revisão devida (quem perde não faz nada)."""
        n = await self._exec(  # type: ignore[attr-defined]
            "UPDATE parcerias SET revisao_proxima = ? WHERE id = ? AND revisao_proxima = ? AND status = 'ativa'", (novo, parceria_id, esperado)
        )
        return n == 1
