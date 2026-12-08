"""Mixin de `Banco`: a aula de humanidade da Kiza (cenas de treino, jogadas avaliadas e lições do professor).

As lições valem para a Kiza inteira (não são por servidor): ela é uma só. Nada daqui some sozinho; o professor apaga/edita pelas Lições."""
from __future__ import annotations

from typing import Any, Optional

from .util import agora

LIMITE_TEXTO = 1500


def _t(valor: Optional[str]) -> str:
    return (valor or "").strip()[:LIMITE_TEXTO]


class AulaMixin:
    # ------------------------------------------------------------------ cenas
    async def aula_cena_criar(self, professor: int, categoria: str, titulo: str, situacao: str, quem: str, origem: str) -> int:
        async with self._tx() as conn:  # type: ignore[attr-defined]
            await conn.execute("UPDATE aula_cenas SET fim = ? WHERE professor = ? AND fim IS NULL", (agora(), professor))
            cur = await conn.execute(
                "INSERT INTO aula_cenas (professor, categoria, titulo, situacao, quem, origem, criada_em) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (professor, categoria, _t(titulo)[:120], _t(situacao), _t(quem)[:60] or "Uma pessoa", origem, agora()),
            )
            novo = int(cur.lastrowid)
            await cur.close()
            return novo

    async def aula_cena(self, cena_id: int):
        return await self._um("SELECT * FROM aula_cenas WHERE id = ?", (cena_id,))  # type: ignore[attr-defined]

    async def aula_cena_ativa(self, professor: int):
        return await self._um(  # type: ignore[attr-defined]
            "SELECT * FROM aula_cenas WHERE professor = ? AND fim IS NULL ORDER BY id DESC LIMIT 1", (professor,)
        )

    async def aula_cena_encerrar(self, professor: int) -> None:
        await self._exec("UPDATE aula_cenas SET fim = ? WHERE professor = ? AND fim IS NULL", (agora(), professor))  # type: ignore[attr-defined]

    async def aula_situacoes_recentes(self, professor: int, limite: int = 12) -> list[str]:
        linhas = await self._todos(  # type: ignore[attr-defined]
            "SELECT titulo, situacao FROM aula_cenas WHERE professor = ? ORDER BY id DESC LIMIT ?", (professor, limite)
        )
        return [(r["titulo"] or r["situacao"])[:100] for r in linhas]

    # ------------------------------------------------------------------ jogadas
    async def aula_turno_criar(self, cena_id: int, ordem: int, categoria: str, pessoa: str, kiza: str, mensagem_id: int = 0) -> int:
        async with self._tx() as conn:  # type: ignore[attr-defined]
            cur = await conn.execute(
                "INSERT INTO aula_turnos (cena_id, ordem, categoria, pessoa, kiza, mensagem_id, criado_em) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (cena_id, ordem, categoria, _t(pessoa), _t(kiza), mensagem_id, agora()),
            )
            novo = int(cur.lastrowid)
            await cur.close()
            return novo

    async def aula_turno_mensagem(self, turno_id: int, mensagem_id: int) -> None:
        await self._exec("UPDATE aula_turnos SET mensagem_id = ? WHERE id = ?", (mensagem_id, turno_id))  # type: ignore[attr-defined]

    async def aula_turno_por_mensagem(self, mensagem_id: int):
        return await self._um("SELECT * FROM aula_turnos WHERE mensagem_id = ? ORDER BY id DESC LIMIT 1", (mensagem_id,))  # type: ignore[attr-defined]

    async def aula_turno(self, turno_id: int):
        return await self._um("SELECT * FROM aula_turnos WHERE id = ?", (turno_id,))  # type: ignore[attr-defined]

    async def aula_ultimo_turno(self, cena_id: int):
        return await self._um("SELECT * FROM aula_turnos WHERE cena_id = ? ORDER BY id DESC LIMIT 1", (cena_id,))  # type: ignore[attr-defined]

    async def aula_turnos_da_cena(self, cena_id: int, limite: int = 12) -> list[Any]:
        """A conversa da cena, na ordem: só a última tentativa de cada fala da pessoa (as refeitas não entram no histórico)."""
        linhas = await self._todos(  # type: ignore[attr-defined]
            "SELECT t.* FROM aula_turnos t WHERE t.cena_id = ? AND t.id = (SELECT MAX(id) FROM aula_turnos WHERE cena_id = t.cena_id AND ordem = t.ordem) "
            "ORDER BY t.ordem DESC LIMIT ?",
            (cena_id, limite),
        )
        return list(reversed(linhas))

    async def aula_turno_atualizar(self, turno_id: int, *, kiza: Optional[str] = None, veredito: Optional[str] = None) -> None:
        if kiza is not None:
            await self._exec("UPDATE aula_turnos SET kiza = ? WHERE id = ?", (_t(kiza), turno_id))  # type: ignore[attr-defined]
        if veredito is not None:
            await self._exec("UPDATE aula_turnos SET veredito = ? WHERE id = ?", (veredito, turno_id))  # type: ignore[attr-defined]

    async def aula_vereditos(self, limite: int = 400) -> list[Any]:
        """(categoria, veredito, quando) das jogadas avaliadas, da mais antiga para a mais nova."""
        linhas = await self._todos(  # type: ignore[attr-defined]
            "SELECT categoria, veredito, criado_em FROM aula_turnos WHERE veredito IS NOT NULL ORDER BY id DESC LIMIT ?", (limite,)
        )
        return list(reversed(linhas))

    async def aula_contagens(self) -> dict[str, int]:
        cenas = await self._um("SELECT COUNT(*) AS n FROM aula_cenas")  # type: ignore[attr-defined]
        jogadas = await self._um("SELECT COUNT(*) AS n FROM aula_turnos")  # type: ignore[attr-defined]
        licoes = await self._todos("SELECT tipo, COUNT(*) AS n FROM aula_licoes WHERE ativa = 1 GROUP BY tipo")  # type: ignore[attr-defined]
        saida = {"cenas": int(cenas["n"]), "jogadas": int(jogadas["n"]), "dica": 0, "exemplo": 0, "correcao": 0}
        for r in licoes:
            saida[r["tipo"]] = int(r["n"])
        return saida

    # ------------------------------------------------------------------ lições
    async def aula_licao_criar(self, tipo: str, categoria: str = "", contexto: str = "", ruim: str = "", boa: str = "", texto: str = "") -> int:
        async with self._tx() as conn:  # type: ignore[attr-defined]
            cur = await conn.execute(
                "INSERT INTO aula_licoes (tipo, categoria, contexto, ruim, boa, texto, criada_em) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (tipo, categoria, _t(contexto), _t(ruim), _t(boa), _t(texto), agora()),
            )
            novo = int(cur.lastrowid)
            await cur.close()
            return novo

    async def aula_licao(self, licao_id: int):
        return await self._um("SELECT * FROM aula_licoes WHERE id = ? AND ativa = 1", (licao_id,))  # type: ignore[attr-defined]

    async def aula_licoes(self, limite: int = 25, deslocar: int = 0, tipo: Optional[str] = None) -> list[Any]:
        if tipo:
            return list(await self._todos(  # type: ignore[attr-defined]
                "SELECT * FROM aula_licoes WHERE ativa = 1 AND tipo = ? ORDER BY id DESC LIMIT ? OFFSET ?", (tipo, limite, deslocar)
            ))
        return list(await self._todos(  # type: ignore[attr-defined]
            "SELECT * FROM aula_licoes WHERE ativa = 1 ORDER BY id DESC LIMIT ? OFFSET ?", (limite, deslocar)
        ))

    async def aula_licao_editar(self, licao_id: int, *, contexto: Optional[str] = None, boa: Optional[str] = None, texto: Optional[str] = None) -> None:
        for campo, valor in (("contexto", contexto), ("boa", boa), ("texto", texto)):
            if valor is not None:
                await self._exec(f"UPDATE aula_licoes SET {campo} = ? WHERE id = ?", (_t(valor), licao_id))  # type: ignore[attr-defined]

    async def aula_licao_apagar(self, licao_id: int) -> None:
        await self._exec("UPDATE aula_licoes SET ativa = 0 WHERE id = ?", (licao_id,))  # type: ignore[attr-defined]

    async def aula_licao_completar(self, contexto: str, boa: str) -> bool:
        """A Kiza acertou depois de uma correção: guarda o 'como deve ser' na correção mais recente dessa mesma fala, que ainda não tinha. True se completou."""
        linha = await self._um(  # type: ignore[attr-defined]
            "SELECT id FROM aula_licoes WHERE ativa = 1 AND tipo = 'correcao' AND boa = '' AND contexto = ? ORDER BY id DESC LIMIT 1", (_t(contexto),)
        )
        if linha is None:
            return False
        await self._exec("UPDATE aula_licoes SET boa = ? WHERE id = ?", (_t(boa), int(linha["id"])))  # type: ignore[attr-defined]
        return True

    # ------------------------------------------------------------------ provas (o teste do que ela aprendeu)
    async def aula_prova_salvar(self, total: int, seguiu: int, errou: int, sem_juiz: int) -> int:
        async with self._tx() as conn:  # type: ignore[attr-defined]
            cur = await conn.execute(
                "INSERT INTO aula_provas (em, total, seguiu, errou, sem_juiz) VALUES (?, ?, ?, ?, ?)", (agora(), total, seguiu, errou, sem_juiz)
            )
            novo = int(cur.lastrowid)
            await cur.close()
            return novo

    async def aula_provas(self, limite: int = 12) -> list[Any]:
        """As últimas provas, da mais antiga para a mais nova."""
        linhas = await self._todos("SELECT * FROM aula_provas ORDER BY id DESC LIMIT ?", (limite,))  # type: ignore[attr-defined]
        return list(reversed(linhas))
