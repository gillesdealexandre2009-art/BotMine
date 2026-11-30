"""Mixin de `Banco`: silêncios (mute) aplicados NO JOGO e idempotência dos eventos que o addon repete.

O jogo é quem aplica o silêncio (tag no jogador + lista no mundo). O bot só registra e usa a lista para barrar o chat do Discord para o jogo.
Identidade: `user_id` (Discord ligado), `mc_id` (id da conta) e `mc_nome_norm` (nick normalizado); qualquer uma basta para reconhecer a pessoa.
Nada se apaga: o fim do silêncio é uma marca (`ativo = 0`) e a linha fica no histórico.
"""
from __future__ import annotations

import sqlite3
from typing import Any, Optional

from .util import agora

EM_CURSO_VENCE_S = 120  # evento reservado há mais que isto e nunca concluído: o bot caiu no meio; a repetição do jogo reprocessa


class McMutesMixin:
    # ------------------------------------------------------------------ idempotência dos eventos do jogo
    async def mc_evento_reservar(self, guild_id: int, chave: str, tipo: str) -> str:
        """Reserva a chave de um evento. 'novo' = processe; 'feito' = já foi concluído (aceite sem repetir); 'em_curso' = outro processamento ainda roda."""
        try:
            async with self._tx() as conn:  # type: ignore[attr-defined]
                await conn.execute("INSERT INTO mc_eventos_vistos (guild_id, chave, tipo, estado, criado_em) VALUES (?, ?, ?, 'em_curso', ?)", (guild_id, chave, tipo, agora()))
            return "novo"
        except sqlite3.IntegrityError:
            pass
        linha = await self._um("SELECT estado, criado_em FROM mc_eventos_vistos WHERE guild_id = ? AND chave = ?", (guild_id, chave))  # type: ignore[attr-defined]
        if linha is None:  # sumiu entre as duas consultas: tenta de novo na próxima repetição
            return "em_curso"
        if linha["estado"] == "ok":
            return "feito"
        if agora() - int(linha["criado_em"]) > EM_CURSO_VENCE_S:  # reserva velha: assume (só quem ganhar a atualização reprocessa)
            n = await self._exec(  # type: ignore[attr-defined]
                "UPDATE mc_eventos_vistos SET criado_em = ? WHERE guild_id = ? AND chave = ? AND estado = 'em_curso' AND criado_em = ?",
                (agora(), guild_id, chave, int(linha["criado_em"])),
            )
            return "novo" if n else "em_curso"
        return "em_curso"

    async def mc_evento_concluir(self, guild_id: int, chave: str) -> None:
        await self._exec("UPDATE mc_eventos_vistos SET estado = 'ok' WHERE guild_id = ? AND chave = ?", (guild_id, chave))  # type: ignore[attr-defined]

    async def mc_evento_liberar(self, guild_id: int, chave: str) -> None:
        """O processamento falhou: solta a reserva para a próxima repetição do jogo tentar de novo (uma chave já concluída nunca é solta)."""
        await self._exec("DELETE FROM mc_eventos_vistos WHERE guild_id = ? AND chave = ? AND estado = 'em_curso'", (guild_id, chave))  # type: ignore[attr-defined]

    # ------------------------------------------------------------------ silêncios
    async def mc_mute_ativo_de(self, guild_id: int, *, user_id: int = 0, mc_id: str = "", nome: str = ""):
        """Silêncio em vigor (ativo e dentro do prazo) que bate com QUALQUER identidade dada. None se não há."""
        norm = self.norm_mc(nome) if nome else ""  # type: ignore[attr-defined]
        condicoes: list[str] = []
        params: list[Any] = [guild_id, agora()]
        if user_id:
            condicoes.append("user_id = ?")
            params.append(user_id)
        if mc_id:
            condicoes.append("mc_id = ?")
            params.append(mc_id)
        if norm:
            condicoes.append("mc_nome_norm = ?")
            params.append(norm)
        if not condicoes:
            return None
        return await self._um(  # type: ignore[attr-defined]
            f"SELECT * FROM mc_mutes WHERE guild_id = ? AND ativo = 1 AND expira_em > ? AND ({' OR '.join(condicoes)}) ORDER BY id DESC LIMIT 1", params
        )

    async def mc_mute_registrar(
        self, guild_id: int, *, user_id: int = 0, mc_id: str = "", mc_nome: str = "", motivo: str, aplicado_por: str, expira_em: int, caso_numero: int = 0
    ) -> int:
        """Registra um silêncio. Se a mesma pessoa já tinha um em vigor, o antigo é encerrado (renovado) e o novo vale. Devolve o id."""
        norm = self.norm_mc(mc_nome) if mc_nome else ""  # type: ignore[attr-defined]
        async with self._tx() as conn:  # type: ignore[attr-defined]
            condicoes, params = [], [guild_id, agora()]
            if user_id:
                condicoes.append("user_id = ?")
                params.append(user_id)
            if mc_id:
                condicoes.append("mc_id = ?")
                params.append(mc_id)
            if norm:
                condicoes.append("mc_nome_norm = ?")
                params.append(norm)
            if condicoes:
                await conn.execute(
                    f"UPDATE mc_mutes SET ativo = 0, encerrado_em = ?, encerrado_por = ?, encerrado_motivo = 'renovado' "
                    f"WHERE guild_id = ? AND ativo = 1 AND expira_em > ? AND ({' OR '.join(condicoes)})",
                    [agora(), aplicado_por[:60], *params],
                )
            cur = await conn.execute(
                "INSERT INTO mc_mutes (guild_id, mc_id, mc_nome, mc_nome_norm, user_id, motivo, aplicado_por, caso_numero, criado_em, expira_em) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (guild_id, mc_id, mc_nome, norm, user_id, motivo[:300], aplicado_por[:60], caso_numero, agora(), int(expira_em)),
            )
            novo = cur.lastrowid
            await cur.close()
        return int(novo or 0)

    async def mc_mute_atualizar_caso(self, mute_id: int, caso_numero: int) -> None:
        await self._exec("UPDATE mc_mutes SET caso_numero = ? WHERE id = ?", (caso_numero, mute_id))  # type: ignore[attr-defined]

    async def mc_mute_encerrar(self, guild_id: int, *, user_id: int = 0, mc_id: str = "", nome: str = "", por: str, motivo: str) -> Optional[dict[str, Any]]:
        """Encerra o silêncio em vigor da pessoa (a linha fica no histórico). Devolve a linha encerrada, ou None se não havia."""
        ativo = await self.mc_mute_ativo_de(guild_id, user_id=user_id, mc_id=mc_id, nome=nome)
        if ativo is None:
            return None
        n = await self._exec(  # type: ignore[attr-defined]
            "UPDATE mc_mutes SET ativo = 0, encerrado_em = ?, encerrado_por = ?, encerrado_motivo = ? WHERE id = ? AND ativo = 1",
            (agora(), por[:60], motivo[:300], ativo["id"]),
        )
        return dict(ativo) if n else None

    async def mc_mutes_ativos(self, guild_id: int, limite: int = 100):
        return await self._todos(  # type: ignore[attr-defined]
            "SELECT * FROM mc_mutes WHERE guild_id = ? AND ativo = 1 AND expira_em > ? ORDER BY id DESC LIMIT ?", (guild_id, agora(), limite)
        )
