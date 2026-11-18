"""Mixin de `Banco`: Portal do parceiro (servidores da pessoa, rascunho, imagens, histórico) e páginas personalizadas (parceiro e Kitsune).

Tudo o que precisa ser atômico (criar o pedido sem duplicar, trocar o status de uma página) é uma instrução condicional ou uma transação.
"""
from __future__ import annotations

import json
import sqlite3
from typing import Any, Iterable, Optional

from .util import agora


def _json(texto: Any) -> dict[str, Any]:
    try:
        valor = json.loads(texto or "{}")
    except (TypeError, ValueError):
        return {}
    return valor if isinstance(valor, dict) else {}


class PortalMixin:
    # ------------------------------------------------------------------ servidores que a pessoa gerencia (vêm do OAuth guilds)
    async def ug_salvar(self, user_id: int, servidores: Iterable[tuple[int, str, str, bool]]) -> None:
        """Troca a lista da pessoa pela do login mais recente: (guild_id, nome, ícone, gerencia)."""
        t = agora()
        async with self._tx() as conn:  # type: ignore[attr-defined]
            await conn.execute("DELETE FROM parceria_user_guilds WHERE user_id = ?", (user_id,))
            for gid, nome, icone, gerencia in servidores:
                await conn.execute(
                    "INSERT OR REPLACE INTO parceria_user_guilds (user_id, guild_id, nome, icone, gerencia, atualizado_em) VALUES (?, ?, ?, ?, ?, ?)",
                    (user_id, int(gid), nome[:100], icone[:200], 1 if gerencia else 0, t),
                )

    async def ug_gerenciados(self, user_id: int):
        return await self._todos(  # type: ignore[attr-defined]
            "SELECT * FROM parceria_user_guilds WHERE user_id = ? AND gerencia = 1 ORDER BY nome COLLATE NOCASE", (user_id,)
        )

    async def ug_gerencia(self, user_id: int, guild_id: int) -> bool:
        linha = await self._um(  # type: ignore[attr-defined]
            "SELECT 1 AS ok FROM parceria_user_guilds WHERE user_id = ? AND guild_id = ? AND gerencia = 1", (user_id, guild_id)
        )
        return linha is not None

    # ------------------------------------------------------------------ rascunho do assistente
    async def rascunho_obter(self, guild_id: int) -> Optional[dict[str, Any]]:
        r = await self._um("SELECT * FROM parceria_rascunhos WHERE guild_id = ?", (guild_id,))  # type: ignore[attr-defined]
        if r is None:
            return None
        return {"guild_id": int(r["guild_id"]), "user_id": int(r["user_id"]), "dados": _json(r["dados"]), "etapa": int(r["etapa"]), "atualizado_em": int(r["atualizado_em"])}

    async def rascunho_salvar(self, guild_id: int, user_id: int, dados: dict[str, Any], etapa: int) -> None:
        t = agora()
        await self._exec(  # type: ignore[attr-defined]
            "INSERT INTO parceria_rascunhos (guild_id, user_id, dados, etapa, criado_em, atualizado_em) VALUES (?, ?, ?, ?, ?, ?) "
            "ON CONFLICT(guild_id) DO UPDATE SET user_id = excluded.user_id, dados = excluded.dados, etapa = excluded.etapa, atualizado_em = excluded.atualizado_em",
            (guild_id, user_id, json.dumps(dados, ensure_ascii=False), etapa, t, t),
        )

    async def rascunho_apagar(self, guild_id: int) -> None:
        await self._exec("DELETE FROM parceria_rascunhos WHERE guild_id = ?", (guild_id,))  # type: ignore[attr-defined]

    # ------------------------------------------------------------------ imagens
    async def imagem_salvar(self, imagem_id: str, guild_id: int, user_id: int, tipo: str, mime: str, dados: bytes) -> None:
        await self._exec(  # type: ignore[attr-defined]
            "INSERT INTO parceria_imagens (id, guild_id, user_id, tipo, mime, dados, aprovada, criada_em) VALUES (?, ?, ?, ?, ?, ?, 0, ?)",
            (imagem_id, guild_id, user_id, tipo, mime, dados, agora()),
        )

    async def imagem_obter(self, imagem_id: str):
        return await self._um("SELECT * FROM parceria_imagens WHERE id = ?", (imagem_id,))  # type: ignore[attr-defined]

    async def imagem_aprovar(self, imagem_id: str) -> None:
        await self._exec("UPDATE parceria_imagens SET aprovada = 1 WHERE id = ?", (imagem_id,))  # type: ignore[attr-defined]

    async def imagem_apagar(self, imagem_id: str) -> None:
        await self._exec("DELETE FROM parceria_imagens WHERE id = ?", (imagem_id,))  # type: ignore[attr-defined]

    async def imagens_do_servidor(self, guild_id: int, tipo: Optional[str] = None) -> int:
        sql, ps = "SELECT COUNT(*) AS n FROM parceria_imagens WHERE guild_id = ?", [guild_id]
        if tipo:
            sql += " AND tipo = ?"
            ps.append(tipo)
        return int((await self._um(sql, tuple(ps)))["n"])  # type: ignore[attr-defined]

    async def imagens_podar(self, guild_id: int, manter: Iterable[str]) -> int:
        """Apaga as imagens do servidor que não estão em uso (nem no rascunho, nem no cartão): não acumula lixo no volume."""
        manter = [m for m in manter if m]
        marcas = ",".join("?" * len(manter)) or "''"
        return await self._exec(  # type: ignore[attr-defined]
            f"DELETE FROM parceria_imagens WHERE guild_id = ? AND id NOT IN ({marcas}) AND criada_em < ?", (guild_id, *manter, agora() - 3600)
        )

    # ------------------------------------------------------------------ histórico (o parceiro vê no portal)
    async def phist_add(self, guild_id: int, parceria_id: int, texto: str) -> None:
        await self._exec(  # type: ignore[attr-defined]
            "INSERT INTO parceria_historico (guild_id, parceria_id, texto, quando) VALUES (?, ?, ?, ?)", (guild_id, parceria_id, texto[:400], agora())
        )

    async def phist_lista(self, guild_id: int, limite: int = 20):
        return await self._todos(  # type: ignore[attr-defined]
            "SELECT texto, quando FROM parceria_historico WHERE guild_id = ? ORDER BY quando DESC, id DESC LIMIT ?", (guild_id, limite)
        )

    # ------------------------------------------------------------------ pedido criado pelo portal (sem código: o login prova quem é)
    async def parceria_criar_portal(self, dados: dict[str, Any], user_id: int) -> tuple[str, int]:
        """Cria o pedido já EM ANÁLISE. 'ok' (com o id) ou 'duplicado' (o servidor já tem pedido/parceria viva: o índice único decide)."""
        from .parcerias import _CAMPOS_PARCERIA

        t = agora()
        campos = {**dados, "responsavel_id": user_id, "vinculado_por_id": user_id, "vinculado_em": t, "criado_por": user_id, "criado_em": t,
                  "status": "em_analise", "origem": "portal"}
        nomes = [c for c in campos if c in _CAMPOS_PARCERIA or c in ("criado_por", "criado_em")]
        try:
            async with self._tx() as conn:  # type: ignore[attr-defined]
                cur = await conn.execute(
                    f"INSERT INTO parcerias ({', '.join(nomes)}) VALUES ({', '.join('?' * len(nomes))})", [campos[c] for c in nomes]
                )
                pid = int(cur.lastrowid)
                await cur.close()
        except sqlite3.IntegrityError:
            return "duplicado", 0
        return "ok", pid

    # ------------------------------------------------------------------ páginas personalizadas
    async def pagina_obter(self, slug: str):
        return await self._um("SELECT * FROM paginas WHERE slug = ?", (slug,))  # type: ignore[attr-defined]

    async def pagina_da_pessoa(self, tipo: str, user_id: int, guild_id: int = 0):
        return await self._um(  # type: ignore[attr-defined]
            "SELECT * FROM paginas WHERE tipo = ? AND user_id = ? AND guild_id = ?", (tipo, user_id, guild_id)
        )

    async def pagina_slug_livre(self, slug: str, ignorar_dono: Optional[tuple[str, int, int]] = None) -> bool:
        linha = await self._um("SELECT tipo, user_id, guild_id FROM paginas WHERE slug = ?", (slug,))  # type: ignore[attr-defined]
        if linha is None:
            return True
        return ignorar_dono is not None and (linha["tipo"], int(linha["user_id"]), int(linha["guild_id"])) == ignorar_dono

    async def pagina_salvar(self, slug: str, tipo: str, user_id: int, guild_id: int, dados: dict[str, Any]) -> str:
        """Cria ou atualiza a página da pessoa (uma por tipo/servidor). A publicada continua no ar com o conteúdo antigo até a pessoa
        publicar de novo: o rascunho em edição vive em `dados["rascunho"]` e `dados["publicado"]` guarda o que está no ar."""
        t = agora()
        existente = await self.pagina_da_pessoa(tipo, user_id, guild_id)
        try:
            if existente is None:
                await self._exec(  # type: ignore[attr-defined]
                    "INSERT INTO paginas (slug, tipo, user_id, guild_id, status, dados, criado_em, atualizado_em) VALUES (?, ?, ?, ?, 'rascunho', ?, ?, ?)",
                    (slug, tipo, user_id, guild_id, json.dumps(dados, ensure_ascii=False), t, t),
                )
                return "criada"
            if existente["slug"] != slug:
                if existente["status"] in ("publicada", "pendente"):
                    return "slug_travado"  # mudar o endereço de uma página no ar quebraria os links de quem a divulgou
                await self._exec("UPDATE paginas SET slug = ? WHERE slug = ?", (slug, existente["slug"]))  # type: ignore[attr-defined]
            await self._exec(  # type: ignore[attr-defined]
                "UPDATE paginas SET dados = ?, atualizado_em = ? WHERE slug = ?", (json.dumps(dados, ensure_ascii=False), t, slug)
            )
            return "salva"
        except sqlite3.IntegrityError:
            return "slug_ocupado"

    async def pagina_mudar_status(self, slug: str, de: Iterable[str], para: str, motivo: str = "", publicar: bool = False) -> bool:
        de = tuple(de)
        marcas = ",".join("?" * len(de))
        n = await self._exec(  # type: ignore[attr-defined]
            f"UPDATE paginas SET status = ?, motivo = ?, atualizado_em = ?, publicada_em = CASE WHEN ? THEN ? ELSE publicada_em END "
            f"WHERE slug = ? AND status IN ({marcas})",
            (para, motivo[:200], agora(), 1 if publicar else 0, agora(), slug, *de),
        )
        return n == 1

    async def pagina_publica(self, slug: str):
        return await self._um("SELECT * FROM paginas WHERE slug = ? AND status = 'publicada'", (slug,))  # type: ignore[attr-defined]

    async def paginas_por_status(self, status: str, limite: int = 50):
        return await self._todos("SELECT * FROM paginas WHERE status = ? ORDER BY atualizado_em LIMIT ?", (status, limite))  # type: ignore[attr-defined]

    async def pagina_do_parceiro(self, guild_id: int):
        """Página publicada do servidor parceiro (para o link na lista do site)."""
        return await self._um(  # type: ignore[attr-defined]
            "SELECT slug FROM paginas WHERE tipo = 'parceiro' AND guild_id = ? AND status = 'publicada'", (guild_id,)
        )

    async def denuncia_add(self, slug: str, motivo: str, ip_hash: str) -> bool:
        """Registra a denúncia; o mesmo IP não denuncia a mesma página duas vezes seguidas. Devolve False se já havia."""
        ja = await self._um(  # type: ignore[attr-defined]
            "SELECT 1 AS ok FROM pagina_denuncias WHERE slug = ? AND ip_hash = ? AND resolvida = 0", (slug, ip_hash)
        )
        if ja is not None:
            return False
        await self._exec(  # type: ignore[attr-defined]
            "INSERT INTO pagina_denuncias (slug, motivo, ip_hash, criada_em) VALUES (?, ?, ?, ?)", (slug, motivo[:200], ip_hash, agora())
        )
        return True

    async def denuncias_abertas(self, slug: Optional[str] = None):
        if slug:
            return await self._todos("SELECT * FROM pagina_denuncias WHERE slug = ? AND resolvida = 0 ORDER BY id", (slug,))  # type: ignore[attr-defined]
        return await self._todos(  # type: ignore[attr-defined]
            "SELECT slug, COUNT(*) AS n, MAX(criada_em) AS ultima FROM pagina_denuncias WHERE resolvida = 0 GROUP BY slug ORDER BY n DESC, ultima DESC"
        )

    async def denuncias_resolver(self, slug: str) -> int:
        return await self._exec("UPDATE pagina_denuncias SET resolvida = 1 WHERE slug = ? AND resolvida = 0", (slug,))  # type: ignore[attr-defined]
