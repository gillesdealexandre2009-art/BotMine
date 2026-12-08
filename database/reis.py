"""Mixin de `Banco`: THE THREE CROWNS (Monarquia Dimensional).

Fonte única da verdade: este banco. O jogo, o Discord e o site só LEEM daqui.
  * `reis_tempo`    tempo acumulado por jogador e dimensão (overworld, nether, end) desde o lançamento;
  * `reis_estado`   o rei atual de cada dimensão (um só) e quando foi coroado;
  * `reis_historico` os reinados já encerrados;
  * `reis_roubos`   cada roubo de tempo (matar um rei rouba metade do tempo dele), também usado no limite do mesmo par;
  * `reis_skins`    a skin que a própria pessoa enviou (o Bedrock não entrega skin).
Coroar e roubar acontecem DENTRO de uma transação: ou tudo vale, ou nada.
Desempate (determinístico): mais tempo vence; empatado, quem chegou àquele tempo primeiro; empatado de novo, o nome (ordem alfabética).
O rei atual só perde o trono para quem passar do tempo dele (empate mantém o rei).
"""
from __future__ import annotations

from typing import Any, Iterable, Optional

from .util import agora

DIMENSOES = ("overworld", "nether", "end")
JANELA_PAR_S = 6 * 3600  # o mesmo par (matador, vítima) só rouba uma vez a cada 6 h


class ReisMixin:
    # ------------------------------------------------------------------ tempo
    async def rei_somar(self, guild_id: int, por_dimensao: Iterable[tuple[str, str, str]], segundos: int, agora_s: int | None = None) -> None:
        """`por_dimensao`: (dimensão, nome normalizado, nome) de quem está ATIVO agora; soma `segundos` a cada um na dimensão em que está."""
        if segundos <= 0:
            return
        ts = agora() if agora_s is None else agora_s
        async with self._tx() as conn:  # type: ignore[attr-defined]
            for dim, norm, nome in por_dimensao:
                if dim not in DIMENSOES:
                    continue
                await conn.execute(
                    "INSERT INTO reis_tempo (guild_id, dimensao, nome_norm, nome, segundos, atualizado) VALUES (?, ?, ?, ?, ?, ?) "
                    "ON CONFLICT (guild_id, dimensao, nome_norm) DO UPDATE SET nome = excluded.nome, segundos = segundos + excluded.segundos, atualizado = excluded.atualizado",
                    (guild_id, dim, norm, nome, segundos, ts),
                )

    async def rei_topo(self, guild_id: int, dimensao: str, limite: int = 3):
        """Os que mais acumularam tempo numa dimensão (o primeiro lidera). Desempate: quem chegou primeiro, depois o nome."""
        return await self._todos(  # type: ignore[attr-defined]
            "SELECT nome_norm, nome, segundos FROM reis_tempo WHERE guild_id = ? AND dimensao = ? AND segundos > 0 "
            "ORDER BY segundos DESC, atualizado ASC, nome_norm LIMIT ?",
            (guild_id, dimensao, limite),
        )

    async def rei_tempo_de(self, guild_id: int, norm: str) -> dict[str, int]:
        """Tempo de uma pessoa em cada dimensão (0 onde não tem)."""
        linhas = await self._todos("SELECT dimensao, segundos FROM reis_tempo WHERE guild_id = ? AND nome_norm = ?", (guild_id, norm))  # type: ignore[attr-defined]
        saida = {d: 0 for d in DIMENSOES}
        for r in linhas:
            saida[r["dimensao"]] = int(r["segundos"])
        return saida

    async def rei_posicao(self, guild_id: int, dimensao: str, segundos: int) -> int:
        """Posição (1 = rei) de quem tem `segundos` na dimensão (ignora o desempate fino)."""
        r = await self._um("SELECT COUNT(*) AS n FROM reis_tempo WHERE guild_id = ? AND dimensao = ? AND segundos > ?", (guild_id, dimensao, segundos))  # type: ignore[attr-defined]
        return int(r["n"]) + 1 if r else 1

    # ------------------------------------------------------------------ rei atual e coroação
    async def rei_estado(self, guild_id: int) -> dict[str, Any]:
        """{dimensao: linha de reis_estado + segundos atuais} dos tronos que têm rei."""
        linhas = await self._todos(  # type: ignore[attr-defined]
            "SELECT e.dimensao, e.nome_norm, e.nome, e.coroado_em, e.maximo_s, COALESCE(t.segundos, 0) AS segundos "
            "FROM reis_estado e LEFT JOIN reis_tempo t ON t.guild_id = e.guild_id AND t.dimensao = e.dimensao AND t.nome_norm = e.nome_norm "
            "WHERE e.guild_id = ?",
            (guild_id,),
        )
        return {r["dimensao"]: dict(r) for r in linhas}

    async def _avaliar(self, conn, guild_id: int, ts: int) -> list[dict[str, Any]]:
        """Dentro de uma transação: coroa quem passou o rei de cada dimensão. Devolve só o que MUDOU (coroações novas)."""
        eventos: list[dict[str, Any]] = []
        for dim in DIMENSOES:
            cur = await conn.execute(
                "SELECT nome_norm, nome, segundos FROM reis_tempo WHERE guild_id = ? AND dimensao = ? AND segundos > 0 "
                "ORDER BY segundos DESC, atualizado ASC, nome_norm LIMIT 1",
                (guild_id, dim),
            )
            topo = await cur.fetchone()
            await cur.close()
            cur = await conn.execute("SELECT nome_norm, nome, coroado_em, maximo_s FROM reis_estado WHERE guild_id = ? AND dimensao = ?", (guild_id, dim))
            atual = await cur.fetchone()
            await cur.close()
            if topo is None:
                continue  # ninguém com tempo: o trono fica como está (vazio, ou com o último rei)
            if atual is not None:
                cur = await conn.execute("SELECT segundos FROM reis_tempo WHERE guild_id = ? AND dimensao = ? AND nome_norm = ?", (guild_id, dim, atual["nome_norm"]))
                linha = await cur.fetchone()
                await cur.close()
                seg_atual = int(linha["segundos"]) if linha else 0
                if atual["nome_norm"] == topo["nome_norm"] or int(topo["segundos"]) <= seg_atual:
                    if seg_atual > int(atual["maximo_s"]):  # o rei segue: guarda o recorde dele neste reinado
                        await conn.execute("UPDATE reis_estado SET maximo_s = ? WHERE guild_id = ? AND dimensao = ?", (seg_atual, guild_id, dim))
                    continue
                maximo = max(int(atual["maximo_s"]), seg_atual)
                await conn.execute(
                    "INSERT INTO reis_historico (guild_id, dimensao, nome_norm, nome, coroado_em, fim, duracao_s, maximo_s) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                    (guild_id, dim, atual["nome_norm"], atual["nome"], int(atual["coroado_em"]), ts, max(0, ts - int(atual["coroado_em"])), maximo),
                )
                await conn.execute("DELETE FROM reis_estado WHERE guild_id = ? AND dimensao = ?", (guild_id, dim))
            await conn.execute(
                "INSERT INTO reis_estado (guild_id, dimensao, nome_norm, nome, coroado_em, maximo_s) VALUES (?, ?, ?, ?, ?, ?)",
                (guild_id, dim, topo["nome_norm"], topo["nome"], ts, int(topo["segundos"])),
            )
            eventos.append(
                {
                    "dimensao": dim,
                    "novo": {"nome_norm": topo["nome_norm"], "nome": topo["nome"], "segundos": int(topo["segundos"])},
                    "antigo": {"nome_norm": atual["nome_norm"], "nome": atual["nome"]} if atual is not None else None,
                }
            )
        return eventos

    async def rei_avaliar(self, guild_id: int, agora_s: int | None = None) -> list[dict[str, Any]]:
        ts = agora() if agora_s is None else agora_s
        async with self._tx() as conn:  # type: ignore[attr-defined]
            return await self._avaliar(conn, guild_id, ts)

    # ------------------------------------------------------------------ roubo de tempo
    async def rei_roubar(
        self, guild_id: int, matador: str, vitima: str, agora_s: int | None = None, janela_s: int = JANELA_PAR_S
    ) -> dict[str, Any]:
        """Quem matou um rei leva METADE do tempo dele (de cada dimensão que a vítima governa). Vale em qualquer lugar.
        O jogo já filtra: só morte feita por jogador de FORA do time da vítima chega aqui. Aqui valem: a vítima ser rei, matador != vítima
        e o limite do mesmo par (uma vez a cada `janela_s`, nos dois sentidos).
        Devolve {"ok": bool, "motivo": str, "roubos": [{dimensao, segundos}], "coroacoes": [...]}."""
        ts = agora() if agora_s is None else agora_s
        norm = self.norm_mc  # type: ignore[attr-defined]
        m_norm, v_norm = norm(matador), norm(vitima)
        if not m_norm or not v_norm or m_norm == v_norm:
            return {"ok": False, "motivo": "invalido", "roubos": [], "coroacoes": []}
        async with self._tx() as conn:  # type: ignore[attr-defined]
            cur = await conn.execute("SELECT dimensao, nome FROM reis_estado WHERE guild_id = ? AND nome_norm = ?", (guild_id, v_norm))
            reinos = await cur.fetchall()
            await cur.close()
            if not reinos:
                return {"ok": False, "motivo": "nao_e_rei", "roubos": [], "coroacoes": []}
            cur = await conn.execute(
                "SELECT 1 FROM reis_roubos WHERE guild_id = ? AND em > ? AND ((matador_norm = ? AND vitima_norm = ?) OR (matador_norm = ? AND vitima_norm = ?)) LIMIT 1",
                (guild_id, ts - janela_s, m_norm, v_norm, v_norm, m_norm),
            )
            recente = await cur.fetchone()
            await cur.close()
            if recente is not None:
                return {"ok": False, "motivo": "limite_do_par", "roubos": [], "coroacoes": []}
            roubos: list[dict[str, Any]] = []
            for r in reinos:
                dim = r["dimensao"]
                cur = await conn.execute("SELECT segundos FROM reis_tempo WHERE guild_id = ? AND dimensao = ? AND nome_norm = ?", (guild_id, dim, v_norm))
                linha = await cur.fetchone()
                await cur.close()
                metade = (int(linha["segundos"]) // 2) if linha else 0
                if metade <= 0:
                    continue
                await conn.execute("UPDATE reis_tempo SET segundos = segundos - ? WHERE guild_id = ? AND dimensao = ? AND nome_norm = ?", (metade, guild_id, dim, v_norm))
                await conn.execute(
                    "INSERT INTO reis_tempo (guild_id, dimensao, nome_norm, nome, segundos, atualizado) VALUES (?, ?, ?, ?, ?, ?) "
                    "ON CONFLICT (guild_id, dimensao, nome_norm) DO UPDATE SET nome = excluded.nome, segundos = segundos + excluded.segundos, atualizado = excluded.atualizado",
                    (guild_id, dim, m_norm, matador, metade, ts),
                )
                await conn.execute(
                    "INSERT INTO reis_roubos (guild_id, em, dimensao, matador_norm, matador, vitima_norm, vitima, segundos) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                    (guild_id, ts, dim, m_norm, matador, v_norm, r["nome"], metade),
                )
                roubos.append({"dimensao": dim, "segundos": metade, "vitima": r["nome"]})
            if not roubos:
                return {"ok": False, "motivo": "sem_tempo", "roubos": [], "coroacoes": []}
            coroacoes = await self._avaliar(conn, guild_id, ts)
            return {"ok": True, "motivo": "", "roubos": roubos, "coroacoes": coroacoes}

    # ------------------------------------------------------------------ histórico
    async def rei_historico(self, guild_id: int, limite: int = 30):
        return await self._todos(  # type: ignore[attr-defined]
            "SELECT dimensao, nome_norm, nome, coroado_em, fim, duracao_s, maximo_s FROM reis_historico WHERE guild_id = ? ORDER BY fim DESC, id DESC LIMIT ?",
            (guild_id, limite),
        )

    async def rei_roubos_recentes(self, guild_id: int, limite: int = 10):
        return await self._todos(  # type: ignore[attr-defined]
            "SELECT em, dimensao, matador, vitima, segundos FROM reis_roubos WHERE guild_id = ? ORDER BY em DESC, id DESC LIMIT ?", (guild_id, limite)
        )

    # ------------------------------------------------------------------ skins enviadas pela própria pessoa
    async def rei_skin_gravar(self, guild_id: int, nome: str, png: bytes, user_id: int = 0) -> None:
        norm = self.norm_mc(nome)  # type: ignore[attr-defined]
        await self._exec(  # type: ignore[attr-defined]
            "INSERT INTO reis_skins (guild_id, nome_norm, nome, png, user_id, enviado_em) VALUES (?, ?, ?, ?, ?, ?) "
            "ON CONFLICT (guild_id, nome_norm) DO UPDATE SET nome = excluded.nome, png = excluded.png, user_id = excluded.user_id, enviado_em = excluded.enviado_em",
            (guild_id, norm, nome, png, user_id, agora()),
        )

    async def rei_skin_obter(self, guild_id: int, nome: str) -> Optional[bytes]:
        r = await self._um("SELECT png FROM reis_skins WHERE guild_id = ? AND nome_norm = ?", (guild_id, self.norm_mc(nome)))  # type: ignore[attr-defined]
        return bytes(r["png"]) if r else None

    async def rei_skin_remover(self, guild_id: int, nome: str) -> bool:
        return bool(await self._exec("DELETE FROM reis_skins WHERE guild_id = ? AND nome_norm = ?", (guild_id, self.norm_mc(nome))))  # type: ignore[attr-defined]

    async def rei_skin_tem(self, guild_id: int, nome: str) -> bool:
        return await self._um("SELECT 1 AS x FROM reis_skins WHERE guild_id = ? AND nome_norm = ?", (guild_id, self.norm_mc(nome))) is not None  # type: ignore[attr-defined]
