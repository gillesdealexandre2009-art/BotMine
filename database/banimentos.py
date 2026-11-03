"""Mixin de `Banco`: a lista ÚNICA de banimentos (Discord e Minecraft).

O bot é a fonte da verdade. No jogo o "ban" é um KICK REPETIDO: o addon recebe esta lista (resposta do /mc/status) e expulsa quem estiver nela
toda vez que entrar. Uma linha vale mesmo sem vínculo: dá para banir só pelo nick do jogo (quem não está no Discord) ou só pelo Discord.
Identidade: `user_id` (Discord, 0 = não sabemos), `mc_id` (id estável da conta no jogo, '' = não sabemos) e `mc_nome_norm` (nick normalizado).
"""
from __future__ import annotations

from typing import Any, Optional

from .util import agora

LIMITE_LISTA_JOGO = 250  # igual ao MAX_LISTA do addon (o mundo não grava acima de 30.000 caracteres)


class BanimentosMixin:
    async def ban_ativo_de(self, guild_id: int, *, user_id: int = 0, mc_id: str = "", nome: str = ""):
        """Banimento ATIVO que bate com qualquer uma das identidades (a mais antiga primeiro). None se não há."""
        norm = self.norm_mc(nome) if nome else ""  # type: ignore[attr-defined]
        condicoes, params = [], [guild_id]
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
            f"SELECT * FROM banimentos WHERE guild_id = ? AND ativo = 1 AND ({' OR '.join(condicoes)}) ORDER BY id LIMIT 1", params
        )

    async def ban_registrar(
        self, guild_id: int, *, user_id: int = 0, mc_id: str = "", mc_nome: str = "", motivo: str, prova: str = "",
        caso_numero: int = 0, origem: str, aplicado_por: str = "", tipo: str = "ban", expira_em: int = 0, preventiva: bool = False,
    ) -> tuple[int, bool]:
        """Põe na lista. Devolve (id, novo). Se já havia um ativo da mesma pessoa, completa o que faltava (id da conta, Discord) e não duplica."""
        if origem not in ("discord", "jogo"):
            raise ValueError("origem inválida")
        if tipo not in ("ban", "exilio"):
            raise ValueError("tipo inválido")
        norm = self.norm_mc(mc_nome) if mc_nome else ""  # type: ignore[attr-defined]
        existente = await self.ban_ativo_de(guild_id, user_id=user_id, mc_id=mc_id, nome=mc_nome)
        if existente is not None:
            await self._exec(  # type: ignore[attr-defined]
                "UPDATE banimentos SET "
                "user_id = CASE WHEN user_id = 0 THEN ? ELSE user_id END, "
                "mc_id = CASE WHEN mc_id = '' THEN ? ELSE mc_id END, "
                "mc_nome = CASE WHEN mc_nome = '' THEN ? ELSE mc_nome END, "
                "mc_nome_norm = CASE WHEN mc_nome_norm = '' THEN ? ELSE mc_nome_norm END WHERE id = ?",
                (user_id, mc_id, mc_nome, norm, existente["id"]),
            )
            return int(existente["id"]), False
        async with self._tx() as conn:  # type: ignore[attr-defined]
            cur = await conn.execute(
                "INSERT INTO banimentos (guild_id, mc_id, mc_nome, mc_nome_norm, user_id, motivo, prova, caso_numero, origem, aplicado_por, criado_em, tipo, expira_em, preventiva) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (guild_id, mc_id, mc_nome, norm, user_id, motivo, prova, caso_numero, origem, aplicado_por, agora(), tipo, max(0, int(expira_em)), 1 if preventiva else 0),
            )
            novo_id = cur.lastrowid
            await cur.close()
        return int(novo_id), True

    async def ban_atualizar(self, ban_id: int, *, caso_numero: Optional[int] = None, motivo: Optional[str] = None, prova: Optional[str] = None) -> None:
        if caso_numero is not None:
            await self._exec("UPDATE banimentos SET caso_numero = ? WHERE id = ?", (caso_numero, ban_id))  # type: ignore[attr-defined]
        if motivo is not None:
            await self._exec("UPDATE banimentos SET motivo = ? WHERE id = ?", (motivo, ban_id))  # type: ignore[attr-defined]
        if prova is not None:
            await self._exec("UPDATE banimentos SET prova = ? WHERE id = ?", (prova, ban_id))  # type: ignore[attr-defined]

    async def ban_remover(self, ban_id: int) -> None:
        """Desfaz um registro que nunca valeu (o ban do Discord falhou depois de a linha ser criada)."""
        await self._exec("DELETE FROM banimentos WHERE id = ?", (ban_id,))  # type: ignore[attr-defined]

    async def ban_desbanir(self, ban_id: int, por: str, motivo: str, origem: str) -> bool:
        """Marca como desbanido (a linha fica no histórico). False se já estava desbanido."""
        n = await self._exec(  # type: ignore[attr-defined]
            "UPDATE banimentos SET ativo = 0, desbanido_em = ?, desbanido_por = ?, desbanido_motivo = ?, desbanido_origem = ? WHERE id = ? AND ativo = 1",
            (agora(), por, motivo, origem, ban_id),
        )
        return bool(n)

    async def ban_ativos(self, guild_id: int, limite: int = 100):
        return await self._todos(  # type: ignore[attr-defined]
            "SELECT * FROM banimentos WHERE guild_id = ? AND ativo = 1 ORDER BY id DESC LIMIT ?", (guild_id, limite)
        )

    async def ban_lista_jogo(self, guild_id: int) -> list[dict[str, Any]]:
        """O que o addon recebe: só quem tem alguma identidade de jogo (id da conta ou nick). Ban só de Discord, sem conta ligada, não vai."""
        linhas = await self._todos(  # type: ignore[attr-defined]
            "SELECT mc_id, mc_nome, mc_nome_norm, motivo, expira_em FROM banimentos WHERE guild_id = ? AND ativo = 1 AND (expira_em = 0 OR expira_em > strftime('%s','now')) AND (mc_id != '' OR mc_nome_norm != '') ORDER BY id LIMIT ?",
            (guild_id, LIMITE_LISTA_JOGO),
        )
        return [{"id": r["mc_id"], "n": r["mc_nome_norm"], "nome": r["mc_nome"], "motivo": (r["motivo"] or "")[:80], "ate": int(r["expira_em"]) * 1000} for r in linhas]

    async def ban_vencidos(self, limite: int = 50):
        """Exílios ativos cujo prazo acabou (a rotina do bot desexila e tira o cargo)."""
        return await self._todos(  # type: ignore[attr-defined]
            "SELECT * FROM banimentos WHERE ativo = 1 AND expira_em > 0 AND expira_em <= ? ORDER BY expira_em LIMIT ?", (agora(), limite)
        )
