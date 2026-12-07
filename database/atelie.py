"""Mixin de `Banco`: Ateliê da Toca (medalhas que cada pessoa escolhe exibir e o cargo pessoal de Apoiador, Kitsune e Booster)."""
from __future__ import annotations

from typing import Any, Optional

from .util import agora


class AtelieMixin:
    # ------------------------------------------------------------------ medalhas
    async def atelie_medalha_registrar(self, guild_id: int, user_id: int, role_id: int, exibindo: bool = True) -> None:
        """A pessoa passou a ter a medalha. Se já estava registrada, só volta a exibir (a equipe deu o cargo de novo)."""
        await self._exec(  # type: ignore[attr-defined]
            "INSERT INTO atelie_medalhas (guild_id, user_id, role_id, exibindo, desde) VALUES (?, ?, ?, ?, ?) "
            "ON CONFLICT (guild_id, user_id, role_id) DO UPDATE SET exibindo = excluded.exibindo",
            (guild_id, user_id, role_id, 1 if exibindo else 0, agora()),
        )

    async def atelie_medalha_garantir(self, guild_id: int, user_id: int, role_id: int) -> None:
        """Registra a medalha só se ainda não existe (usado ao sincronizar quem já tinha o cargo): não mexe em quem escondeu."""
        await self._exec(  # type: ignore[attr-defined]
            "INSERT OR IGNORE INTO atelie_medalhas (guild_id, user_id, role_id, exibindo, desde) VALUES (?, ?, ?, 1, ?)",
            (guild_id, user_id, role_id, agora()),
        )

    async def atelie_medalhas_do_membro(self, guild_id: int, user_id: int) -> list[Any]:
        return await self._todos(  # type: ignore[attr-defined]
            "SELECT role_id, exibindo, desde FROM atelie_medalhas WHERE guild_id = ? AND user_id = ? ORDER BY desde, role_id", (guild_id, user_id)
        )

    async def atelie_medalha_obter(self, guild_id: int, user_id: int, role_id: int) -> Optional[Any]:
        return await self._um(  # type: ignore[attr-defined]
            "SELECT role_id, exibindo FROM atelie_medalhas WHERE guild_id = ? AND user_id = ? AND role_id = ?", (guild_id, user_id, role_id)
        )

    async def atelie_medalha_exibir(self, guild_id: int, user_id: int, role_id: int, exibindo: bool) -> None:
        await self._exec(  # type: ignore[attr-defined]
            "UPDATE atelie_medalhas SET exibindo = ? WHERE guild_id = ? AND user_id = ? AND role_id = ?",
            (1 if exibindo else 0, guild_id, user_id, role_id),
        )

    async def atelie_medalha_revogar(self, guild_id: int, user_id: int, role_id: int) -> None:
        """A equipe tirou a medalha: a pessoa perde o direito de exibi-la."""
        await self._exec(  # type: ignore[attr-defined]
            "DELETE FROM atelie_medalhas WHERE guild_id = ? AND user_id = ? AND role_id = ?", (guild_id, user_id, role_id)
        )

    # ------------------------------------------------------------------ cargo pessoal
    async def atelie_cargo_obter(self, guild_id: int, user_id: int) -> Optional[dict[str, Any]]:
        linha = await self._um(  # type: ignore[attr-defined]
            "SELECT role_id, nome, cor1, cor2, holo, icone FROM atelie_cargos WHERE guild_id = ? AND user_id = ?", (guild_id, user_id)
        )
        if not linha:
            return None
        return {"role_id": int(linha["role_id"]), "nome": str(linha["nome"]), "cor1": int(linha["cor1"]), "cor2": int(linha["cor2"]),
                "holo": bool(linha["holo"]), "icone": str(linha["icone"])}

    async def atelie_cargo_salvar(self, guild_id: int, user_id: int, role_id: int, nome: str, cor1: int, cor2: int = 0, holo: bool = False, icone: str = "") -> None:
        ts = agora()
        await self._exec(  # type: ignore[attr-defined]
            "INSERT INTO atelie_cargos (guild_id, user_id, role_id, nome, cor1, cor2, holo, icone, criado_em, atualizado_em) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?) "
            "ON CONFLICT (guild_id, user_id) DO UPDATE SET role_id = excluded.role_id, nome = excluded.nome, cor1 = excluded.cor1, cor2 = excluded.cor2, "
            "holo = excluded.holo, icone = excluded.icone, atualizado_em = excluded.atualizado_em",
            (guild_id, user_id, role_id, nome, cor1, cor2, 1 if holo else 0, icone, ts, ts),
        )

    async def atelie_cargo_apagar(self, guild_id: int, user_id: int) -> None:
        await self._exec("DELETE FROM atelie_cargos WHERE guild_id = ? AND user_id = ?", (guild_id, user_id))  # type: ignore[attr-defined]

    async def atelie_cargos_todos(self, guild_id: int) -> list[Any]:
        return await self._todos("SELECT user_id, role_id FROM atelie_cargos WHERE guild_id = ?", (guild_id,))  # type: ignore[attr-defined]

    async def atelie_cargos_total(self, guild_id: int) -> int:
        linha = await self._um("SELECT COUNT(*) AS n FROM atelie_cargos WHERE guild_id = ?", (guild_id,))  # type: ignore[attr-defined]
        return int(linha["n"]) if linha else 0

    # ------------------------------------------------------------------ aparência do cartão de /perfil
    async def perfil_visual_obter(self, guild_id: int, user_id: int) -> dict[str, Any]:
        """{cor_nome (0 = padrão), cena ("" = padrão), tom ("" = padrão)}."""
        r = await self._um("SELECT cor_nome, cena, tom FROM perfil_visual WHERE guild_id = ? AND user_id = ?", (guild_id, user_id))  # type: ignore[attr-defined]
        return {"cor_nome": int(r["cor_nome"]), "cena": str(r["cena"]), "tom": str(r["tom"])} if r else {"cor_nome": 0, "cena": "", "tom": ""}

    async def perfil_visual_definir(self, guild_id: int, user_id: int, **campos: Any) -> dict[str, Any]:
        """Muda só o que veio (cor_nome, cena, tom) e devolve o estado novo."""
        atual = await self.perfil_visual_obter(guild_id, user_id)
        atual.update({k: v for k, v in campos.items() if k in atual})
        await self._exec(  # type: ignore[attr-defined]
            "INSERT INTO perfil_visual (guild_id, user_id, cor_nome, cena, tom) VALUES (?, ?, ?, ?, ?) "
            "ON CONFLICT (guild_id, user_id) DO UPDATE SET cor_nome = excluded.cor_nome, cena = excluded.cena, tom = excluded.tom",
            (guild_id, user_id, int(atual["cor_nome"]), str(atual["cena"]), str(atual["tom"])),
        )
        return atual

    # ------------------------------------------------------------------ Tag da Toca
    async def tag_bonus_registrar(self, guild_id: int, user_id: int) -> bool:
        """Marca que a pessoa recebeu o presente da tag. True só na primeira vez (atômico)."""
        async with self._tx() as conn:  # type: ignore[attr-defined]
            cur = await conn.execute(
                "INSERT OR IGNORE INTO tag_bonus (guild_id, user_id, recebido_em) VALUES (?, ?, ?)", (guild_id, user_id, agora())
            )
            novo = cur.rowcount > 0
            await cur.close()
        return novo
