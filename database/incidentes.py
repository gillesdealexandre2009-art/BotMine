"""Banco da Kiza: incidentes (denúncias, alertas automáticos e investigações da equipe). Mixin de `Banco`.

Um incidente é informação para investigar, não prova. Toda mudança fica no histórico (quem, quando, de onde para onde, justificativa).
"""
from __future__ import annotations

from typing import Any, Iterable, Optional

from utils import incidentes as regras

from .util import agora

LIMITE_ABUSOS = 2000  # linhas por servidor
LIMITE_EVIDENCIAS = 60  # por incidente: alertas repetidos do mesmo grupo não crescem sem fim


class IncidentesMixin:
    @staticmethod
    def _norm_inc(nome: str) -> str:
        return " ".join(str(nome).casefold().split())

    # ------------------------------------------------------------------ criar
    async def inc_criar(
        self,
        guild_id: int,
        origem: str,
        categoria: str,
        *,
        denunciante_id: str = "",
        denunciante_nome: str = "",
        alvo_id: str = "",
        alvo_nome: str = "",
        descricao: str = "",
        dados: Optional[dict[str, Any]] = None,
        confianca: str = "",
        grupo: str = "",
    ) -> tuple[int, bool]:
        """Cria um incidente. Com `grupo` e um incidente ABERTO do mesmo grupo, não cria outro: junta o alerta como evidência do servidor
        e devolve (id existente, False). Devolve (id, True) quando criou."""
        agora_s = agora()
        dados_json = regras.dados_em_json(dados)
        async with self._tx() as conn:
            if grupo:
                existente = await self._fetchone(
                    conn,
                    "SELECT id FROM incidentes WHERE guild_id = ? AND grupo = ? AND estado IN ('pendente', 'em_analise') ORDER BY id DESC LIMIT 1",
                    (guild_id, grupo),
                )
                if existente is not None:
                    await self._evidencia_na_conexao(conn, int(existente["id"]), "servidor", "alerta", dados_json, agora_s)
                    await conn.execute("UPDATE incidentes SET atualizado_em = ? WHERE id = ?", (agora_s, existente["id"]))
                    return int(existente["id"]), False
            if origem in regras.ORIGENS_AUTOMATICAS and (alvo_nome or alvo_id):
                # mesmo jogador e mesma categoria, ainda aberto e com atividade recente: é o mesmo caso, não uma ocorrência nova
                por_nome = bool(self._norm_inc(alvo_nome))
                existente = await self._fetchone(
                    conn,
                    "SELECT id FROM incidentes WHERE guild_id = ? AND origem = ? AND categoria = ? AND " + ("alvo_norm = ?" if por_nome else "alvo_id = ?")
                    + " AND estado IN ('pendente', 'em_analise') AND atualizado_em >= ? ORDER BY id DESC LIMIT 1",
                    (guild_id, origem, categoria, self._norm_inc(alvo_nome) if por_nome else alvo_id[:64], agora_s - regras.JANELA_UNIR_ALERTAS_S),
                )
                if existente is not None:
                    await self._evidencia_na_conexao(conn, int(existente["id"]), "servidor", "alerta", dados_json, agora_s)
                    await conn.execute("UPDATE incidentes SET atualizado_em = ? WHERE id = ?", (agora_s, existente["id"]))
                    return int(existente["id"]), False
            cur = await conn.execute(
                "INSERT INTO incidentes (guild_id, origem, categoria, confianca, denunciante_id, denunciante_nome, alvo_id, alvo_nome, alvo_norm, "
                "descricao, dados, grupo, criado_em, atualizado_em) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    guild_id,
                    origem,
                    categoria,
                    confianca,
                    denunciante_id[:64],
                    regras.nome_limpo(denunciante_nome),
                    alvo_id[:64],
                    regras.nome_limpo(alvo_nome),
                    self._norm_inc(alvo_nome),
                    regras.limpar(descricao, regras.LIMITE_DESCRICAO),
                    dados_json,
                    grupo[:80],
                    agora_s,
                    agora_s,
                ),
            )
            novo = int(cur.lastrowid)
            await cur.close()
            ator = regras.nome_limpo(denunciante_nome) or "servidor"
            await self._historico_na_conexao(conn, novo, ator, "criou", "", "pendente", regras.ORIGENS.get(origem, origem), agora_s)
            return novo, True

    # ------------------------------------------------------------------ ler
    async def inc_obter(self, incidente_id: int):
        return await self._um("SELECT * FROM incidentes WHERE id = ?", (incidente_id,))

    async def inc_listar(
        self,
        guild_id: int,
        *,
        estados: Optional[Iterable[str]] = None,
        categoria: str = "",
        alvo: str = "",
        origem: str = "",
        desde: int = 0,
        limite: int = 15,
    ):
        sql = "SELECT * FROM incidentes WHERE guild_id = ? AND criado_em >= ?"
        params: list[Any] = [guild_id, desde]
        if estados:
            lista = [e for e in estados if e in regras.ESTADOS]
            if lista:
                sql += f" AND estado IN ({','.join('?' * len(lista))})"
                params += lista
        if categoria:
            sql += " AND categoria = ?"
            params.append(categoria)
        if origem:
            sql += " AND origem = ?"
            params.append(origem)
        if alvo:
            sql += " AND alvo_norm = ?"
            params.append(self._norm_inc(alvo))
        sql += " ORDER BY id DESC LIMIT ?"
        params.append(max(1, min(50, int(limite))))
        return await self._todos(sql, params)

    async def inc_historico(self, incidente_id: int):
        return await self._todos("SELECT * FROM incidente_historico WHERE incidente_id = ? ORDER BY id", (incidente_id,))

    async def inc_evidencias(self, incidente_id: int):
        return await self._todos("SELECT * FROM incidente_evidencias WHERE incidente_id = ? ORDER BY id", (incidente_id,))

    async def inc_relacionados(self, incidente_id: int):
        """Incidentes ligados a este (nos dois sentidos), com o tipo da relação."""
        return await self._todos(
            "SELECT i.*, r.tipo AS rel FROM incidente_relacoes r JOIN incidentes i ON i.id = CASE WHEN r.a = ? THEN r.b ELSE r.a END "
            "WHERE r.a = ? OR r.b = ? ORDER BY i.id",
            (incidente_id, incidente_id, incidente_id),
        )

    # ------------------------------------------------------------------ escrever
    async def _historico_na_conexao(self, conn, incidente_id: int, ator: str, acao: str, de: str, para: str, nota: str, quando: int) -> None:
        await conn.execute(
            "INSERT INTO incidente_historico (incidente_id, quando, ator, acao, de, para, nota) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (incidente_id, quando, regras.nome_limpo(ator) or "?", acao, de, para, regras.limpar(nota, regras.LIMITE_NOTA)),
        )

    async def _evidencia_na_conexao(self, conn, incidente_id: int, fonte: str, tipo: str, conteudo: str, quando: int) -> None:
        await conn.execute(
            "INSERT INTO incidente_evidencias (incidente_id, quando, fonte, tipo, conteudo) VALUES (?, ?, ?, ?, ?)",
            (incidente_id, quando, fonte, tipo[:30], conteudo[: regras.LIMITE_DADOS]),
        )
        await conn.execute(
            "DELETE FROM incidente_evidencias WHERE incidente_id = ? AND id NOT IN "
            "(SELECT id FROM incidente_evidencias WHERE incidente_id = ? ORDER BY id DESC LIMIT ?)",
            (incidente_id, incidente_id, LIMITE_EVIDENCIAS),
        )

    async def inc_evidencia(self, incidente_id: int, fonte: str, tipo: str, conteudo: str, ator: str = "") -> bool:
        if fonte not in {"denunciante", "servidor", "equipe"}:
            return False
        async with self._tx() as conn:
            existe = await self._fetchone(conn, "SELECT id FROM incidentes WHERE id = ?", (incidente_id,))
            if existe is None:
                return False
            quando = agora()
            await self._evidencia_na_conexao(conn, incidente_id, fonte, tipo, regras.limpar(conteudo, regras.LIMITE_NOTA), quando)
            await self._historico_na_conexao(conn, incidente_id, ator or fonte, "evidencia", "", tipo, "", quando)
            await conn.execute("UPDATE incidentes SET atualizado_em = ? WHERE id = ?", (quando, incidente_id))
            return True

    async def inc_mudar_estado(self, incidente_id: int, estado: str, ator: str, nota: str = "") -> tuple[bool, str]:
        """Muda o estado (com justificativa nas conclusões) e registra no histórico. Devolve (ok, motivo do erro)."""
        nota = regras.limpar(nota, regras.LIMITE_NOTA)
        async with self._tx() as conn:
            atual = await self._fetchone(conn, "SELECT estado FROM incidentes WHERE id = ?", (incidente_id,))
            if atual is None:
                return False, "nao_existe"
            ok, motivo = regras.estado_pode_ir(atual["estado"], estado, nota)
            if not ok:
                return False, motivo
            quando = agora()
            await conn.execute(
                "UPDATE incidentes SET estado = ?, atualizado_em = ?, avisado = CASE WHEN ? IN ('pendente', 'em_analise') THEN 1 ELSE 0 END WHERE id = ?",
                (estado, quando, estado, incidente_id),
            )
            await self._historico_na_conexao(conn, incidente_id, ator, "estado", atual["estado"], estado, nota, quando)
            return True, ""

    async def inc_atribuir(self, incidente_id: int, user_id: int, ator: str) -> bool:
        """A pessoa assume o incidente (e, se estava pendente, ele passa a Em análise)."""
        async with self._tx() as conn:
            atual = await self._fetchone(conn, "SELECT estado, responsavel_id FROM incidentes WHERE id = ?", (incidente_id,))
            if atual is None:
                return False
            quando = agora()
            novo_estado = "em_analise" if atual["estado"] == "pendente" else atual["estado"]
            await conn.execute(
                "UPDATE incidentes SET responsavel_id = ?, estado = ?, atualizado_em = ? WHERE id = ?", (user_id, novo_estado, quando, incidente_id)
            )
            await self._historico_na_conexao(conn, incidente_id, ator, "assumiu", str(atual["responsavel_id"] or ""), str(user_id), "", quando)
            if novo_estado != atual["estado"]:
                await self._historico_na_conexao(conn, incidente_id, ator, "estado", atual["estado"], novo_estado, "", quando)
            return True

    async def inc_nota(self, incidente_id: int, ator: str, nota: str) -> bool:
        nota = regras.limpar(nota, regras.LIMITE_NOTA)
        if not nota:
            return False
        return await self.inc_evidencia(incidente_id, "equipe", "nota", nota, ator)

    async def inc_relacionar(self, a: int, b: int, ator: str, tipo: str = "relacionada") -> str:
        """Liga dois incidentes sem apagar nenhum. Devolve "ok", "mesmo", "nao_existe" ou "ja_ligados"."""
        if a == b:
            return "mesmo"
        x, y = sorted((a, b))
        async with self._tx() as conn:
            for i in (x, y):
                if await self._fetchone(conn, "SELECT id FROM incidentes WHERE id = ?", (i,)) is None:
                    return "nao_existe"
            if await self._fetchone(conn, "SELECT 1 FROM incidente_relacoes WHERE a = ? AND b = ?", (x, y)) is not None:
                return "ja_ligados"
            quando = agora()
            await conn.execute("INSERT INTO incidente_relacoes (a, b, tipo) VALUES (?, ?, ?)", (x, y, tipo))
            await self._historico_na_conexao(conn, a, ator, "relacionou", "", f"#{b}", tipo, quando)
            await self._historico_na_conexao(conn, b, ator, "relacionou", "", f"#{a}", tipo, quando)
            return "ok"

    async def inc_duplicada(self, incidente_id: int, original: int, ator: str) -> str:
        """Encerra `incidente_id` como duplicada de `original`, mantendo o vínculo e o registro. Devolve "ok" ou o motivo do erro."""
        if incidente_id == original:
            return "mesmo"
        async with self._tx() as conn:
            for i in (incidente_id, original):
                if await self._fetchone(conn, "SELECT id FROM incidentes WHERE id = ?", (i,)) is None:
                    return "nao_existe"
            atual = await self._fetchone(conn, "SELECT estado FROM incidentes WHERE id = ?", (incidente_id,))
            quando = agora()
            x, y = sorted((incidente_id, original))
            await conn.execute("INSERT OR REPLACE INTO incidente_relacoes (a, b, tipo) VALUES (?, ?, 'duplicada')", (x, y))
            await conn.execute(
                "UPDATE incidentes SET estado = 'encerrada', duplicado_de = ?, atualizado_em = ?, avisado = 0 WHERE id = ?", (original, quando, incidente_id)
            )
            await self._historico_na_conexao(
                conn, incidente_id, ator, "duplicada", atual["estado"], "encerrada", f"duplicada do incidente #{original}", quando
            )
            await self._historico_na_conexao(conn, original, ator, "relacionou", "", f"#{incidente_id}", "duplicada", quando)
            return "ok"

    async def inc_guardar_mensagem(self, incidente_id: int, canal_id: int, mensagem_id: int) -> None:
        await self._exec("UPDATE incidentes SET canal_id = ?, mensagem_id = ? WHERE id = ?", (canal_id, mensagem_id, incidente_id))

    # ------------------------------------------------------------------ limites e abuso
    async def inc_contar_denuncias(self, guild_id: int, denunciante_id: str, desde: int) -> int:
        linha = await self._um(
            "SELECT COUNT(*) AS n FROM incidentes WHERE guild_id = ? AND origem = 'denuncia' AND denunciante_id = ? AND criado_em >= ?",
            (guild_id, denunciante_id, desde),
        )
        return int(linha["n"]) if linha else 0

    async def inc_ultima_denuncia(self, guild_id: int, denunciante_id: str) -> int:
        linha = await self._um(
            "SELECT MAX(criado_em) AS t FROM incidentes WHERE guild_id = ? AND origem = 'denuncia' AND denunciante_id = ?", (guild_id, denunciante_id)
        )
        return int(linha["t"] or 0) if linha else 0

    async def inc_denuncia_repetida(self, guild_id: int, denunciante_id: str, alvo_id: str, categoria: str, desde: int) -> Optional[int]:
        """Id de uma denúncia igual (mesmo denunciante, alvo e categoria) feita depois de `desde`, se houver."""
        linha = await self._um(
            "SELECT id FROM incidentes WHERE guild_id = ? AND origem = 'denuncia' AND denunciante_id = ? AND alvo_id = ? AND categoria = ? AND criado_em >= ? "
            "ORDER BY id DESC LIMIT 1",
            (guild_id, denunciante_id, alvo_id, categoria, desde),
        )
        return int(linha["id"]) if linha else None

    async def inc_registrar_abuso(self, guild_id: int, jogador_id: str, nome: str, motivo: str) -> None:
        async with self._tx() as conn:
            await conn.execute(
                "INSERT INTO incidente_abusos (guild_id, jogador_id, nome, motivo, criado_em) VALUES (?, ?, ?, ?, ?)",
                (guild_id, jogador_id[:64], regras.nome_limpo(nome), motivo[:60], agora()),
            )
            await conn.execute(
                "DELETE FROM incidente_abusos WHERE guild_id = ? AND id NOT IN (SELECT id FROM incidente_abusos WHERE guild_id = ? ORDER BY id DESC LIMIT ?)",
                (guild_id, guild_id, LIMITE_ABUSOS),
            )

    async def inc_abusos(self, guild_id: int, desde: int = 0, limite: int = 20):
        return await self._todos(
            "SELECT * FROM incidente_abusos WHERE guild_id = ? AND criado_em >= ? ORDER BY id DESC LIMIT ?", (guild_id, desde, max(1, min(50, limite)))
        )

    # ------------------------------------------------------------------ aviso ao denunciante (sem detalhes da investigação)
    async def inc_avisos_pendentes(self, guild_id: int, denunciante_id: str):
        """Denúncias deste jogador que já saíram de Pendente/Em análise e ainda não foram avisadas a ele."""
        return await self._todos(
            "SELECT id, categoria, estado FROM incidentes WHERE guild_id = ? AND origem = 'denuncia' AND denunciante_id = ? AND avisado = 0 "
            "AND estado NOT IN ('pendente', 'em_analise') ORDER BY id LIMIT 10",
            (guild_id, denunciante_id),
        )

    async def inc_marcar_avisados(self, ids: Iterable[int]) -> None:
        lista = [int(i) for i in ids]
        if lista:
            await self._exec(f"UPDATE incidentes SET avisado = 1 WHERE id IN ({','.join('?' * len(lista))})", lista)

    # ------------------------------------------------------------------ retenção
    async def inc_anonimizar(self, antes: int) -> int:
        """Incidentes ENCERRADOS (ou concluídos) e parados desde antes de `antes`: apaga quem denunciou e o que a pessoa escreveu.
        Mantém o alvo, o estado e o histórico de decisões (precisam continuar auditáveis)."""
        return await self._exec(
            "UPDATE incidentes SET denunciante_id = '', denunciante_nome = '', descricao = '' "
            "WHERE estado NOT IN ('pendente', 'em_analise') AND atualizado_em < ? AND (denunciante_id != '' OR descricao != '')",
            (antes,),
        )
