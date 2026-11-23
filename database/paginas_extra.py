"""Mixin de `Banco`: páginas v2 — mídias, analytics (só contagens), aliases, modelos, favoritos, mural e badges concedidos.

Nada aqui guarda IP: o "visitante único do dia" é um hash (feito na API, com sal que muda) que é apagado depois de 2 dias.
"""
from __future__ import annotations

import json
import sqlite3
from datetime import date, timedelta
from typing import Any, Iterable, Optional

from .util import agora


def _hoje() -> str:
    return date.today().isoformat()


# as medalhas que a VULPUS já tinha quando o sistema nasceu (cargo -> nome, emoji); a equipe edita pelo /setup
MEDALHAS_INICIAIS = (
    (1571501152862871586, "Anjo Caído", "💀"), (1563546260663701566, "Halloween 2026", "🎖️"), (1565322841027641447, "OS 100", "🎖️"), (1556358026900930581, "Medalha de Guerra", "🎖️"),
    (1556105217865551892, "Builder", "🎖️"), (1556105175163207800, "Beta Tester", "🎖️"), (1561367707914604594, "Sugestor", "🎖️"), (1554136978734325821, "Heian", "🎖️"),
)


class PaginasExtraMixin:
    async def _inserir_id(self, sql: str, params: tuple) -> int:
        """INSERT que devolve o id criado (o _exec devolve só o rowcount)."""
        async with self._tx() as conn:  # type: ignore[attr-defined]
            cur = await conn.execute(sql, params)
            novo = int(cur.lastrowid or 0)
            await cur.close()
        return novo

    # ------------------------------------------------------------------ mídias
    async def midia_criar(self, midia_id: str, user_id: int, tipo: str, mime: str, nome: str, pasta: str, tamanho: int, largura: int, altura: int, arquivo: str) -> None:
        await self._exec(  # type: ignore[attr-defined]
            "INSERT INTO midias (id, user_id, tipo, mime, nome, pasta, tamanho, largura, altura, arquivo, criada_em) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (midia_id, user_id, tipo, mime, nome, pasta, tamanho, largura, altura, arquivo, agora()),
        )

    async def midia_obter(self, midia_id: str):
        return await self._um("SELECT * FROM midias WHERE id = ?", (midia_id,))  # type: ignore[attr-defined]

    async def midias_da_pessoa(self, user_id: int, tipo: Optional[str] = None, pasta: Optional[str] = None):
        sql, ps = "SELECT * FROM midias WHERE user_id = ?", [user_id]
        if tipo:
            sql += " AND tipo = ?"
            ps.append(tipo)
        if pasta is not None:
            sql += " AND pasta = ?"
            ps.append(pasta)
        return await self._todos(sql + " ORDER BY criada_em DESC, id", tuple(ps))  # type: ignore[attr-defined]

    async def midia_total(self, user_id: int) -> tuple[int, int]:
        r = await self._um("SELECT COUNT(*) AS n, COALESCE(SUM(tamanho), 0) AS b FROM midias WHERE user_id = ?", (user_id,))  # type: ignore[attr-defined]
        return int(r["n"]), int(r["b"])

    async def midia_apagar(self, midia_id: str, user_id: int) -> bool:
        return await self._exec("DELETE FROM midias WHERE id = ? AND user_id = ?", (midia_id, user_id)) == 1  # type: ignore[attr-defined]

    async def midia_editar(self, midia_id: str, user_id: int, nome: Optional[str] = None, pasta: Optional[str] = None) -> bool:
        sets, ps = [], []
        if nome is not None:
            sets.append("nome = ?")
            ps.append(nome)
        if pasta is not None:
            sets.append("pasta = ?")
            ps.append(pasta)
        if not sets:
            return False
        return await self._exec(f"UPDATE midias SET {', '.join(sets)} WHERE id = ? AND user_id = ?", (*ps, midia_id, user_id)) == 1  # type: ignore[attr-defined]

    async def midia_em_uso(self, user_id: int, midia_id: str) -> bool:
        """A mídia aparece em alguma página da pessoa (rascunho ou publicada)?"""
        r = await self._um("SELECT 1 AS ok FROM paginas WHERE user_id = ? AND dados LIKE ?", (user_id, f"%{midia_id}%"))  # type: ignore[attr-defined]
        return r is not None

    # ------------------------------------------------------------------ analytics
    async def visita_registrar(self, slug: str, hash_unico: str, ref_host: str, disp: str, dia: Optional[str] = None) -> bool:
        """Conta uma visualização. Devolve True se foi a primeira do visitante no dia (visitante único). Referência e dispositivo contam por visita."""
        dia = dia or _hoje()
        async with self._tx() as conn:  # type: ignore[attr-defined]
            cur = await conn.execute("INSERT OR IGNORE INTO pagina_unicos (slug, dia, hash) VALUES (?, ?, ?)", (slug, dia, hash_unico))
            novo = cur.rowcount == 1
            await cur.close()
            await conn.execute(
                "INSERT INTO pagina_dia (slug, dia, views, unicos) VALUES (?, ?, 1, ?) ON CONFLICT(slug, dia) DO UPDATE SET views = views + 1, unicos = unicos + ?",
                (slug, dia, 1 if novo else 0, 1 if novo else 0),
            )
            if ref_host:
                await conn.execute("INSERT INTO pagina_refs (slug, dia, host, n) VALUES (?, ?, ?, 1) ON CONFLICT(slug, dia, host) DO UPDATE SET n = n + 1", (slug, dia, ref_host[:80]))
            await conn.execute("INSERT INTO pagina_disp (slug, dia, disp, n) VALUES (?, ?, ?, 1) ON CONFLICT(slug, dia, disp) DO UPDATE SET n = n + 1", (slug, dia, disp))
        return novo

    async def clique_registrar(self, slug: str, link: str, dia: Optional[str] = None) -> None:
        await self._exec(  # type: ignore[attr-defined]
            "INSERT INTO pagina_cliques (slug, dia, link, n) VALUES (?, ?, ?, 1) ON CONFLICT(slug, dia, link) DO UPDATE SET n = n + 1", (slug, dia or _hoje(), link[:40])
        )

    async def estatisticas(self, slug: str, dias: int = 30) -> dict[str, Any]:
        """Séries diárias do período atual e do período anterior (para comparar), mais cliques por link, referências e dispositivos do período atual."""
        hoje = date.today()
        ini = (hoje - timedelta(days=dias - 1)).isoformat()
        ini_ant = (hoje - timedelta(days=2 * dias - 1)).isoformat()
        fim_ant = (hoje - timedelta(days=dias)).isoformat()
        linhas = await self._todos("SELECT dia, views, unicos FROM pagina_dia WHERE slug = ? AND dia >= ? ORDER BY dia", (slug, ini_ant))  # type: ignore[attr-defined]
        por_dia = {r["dia"]: (int(r["views"]), int(r["unicos"])) for r in linhas}
        cliq = await self._todos("SELECT dia, SUM(n) AS n FROM pagina_cliques WHERE slug = ? AND dia >= ? GROUP BY dia", (slug, ini_ant))  # type: ignore[attr-defined]
        cliq_dia = {r["dia"]: int(r["n"]) for r in cliq}
        serie = []
        for i in range(dias):
            d = (hoje - timedelta(days=dias - 1 - i)).isoformat()
            v, u = por_dia.get(d, (0, 0))
            serie.append({"dia": d, "views": v, "unicos": u, "cliques": cliq_dia.get(d, 0)})
        atual = {"views": sum(s["views"] for s in serie), "unicos": sum(s["unicos"] for s in serie), "cliques": sum(s["cliques"] for s in serie)}
        ant = {"views": 0, "unicos": 0, "cliques": 0}
        for d, (v, u) in por_dia.items():
            if ini_ant <= d <= fim_ant:
                ant["views"] += v
                ant["unicos"] += u
        ant["cliques"] = sum(n for d, n in cliq_dia.items() if ini_ant <= d <= fim_ant)
        links = await self._todos("SELECT link, SUM(n) AS n FROM pagina_cliques WHERE slug = ? AND dia >= ? GROUP BY link ORDER BY n DESC LIMIT 20", (slug, ini))  # type: ignore[attr-defined]
        refs = await self._todos("SELECT host, SUM(n) AS n FROM pagina_refs WHERE slug = ? AND dia >= ? GROUP BY host ORDER BY n DESC LIMIT 10", (slug, ini))  # type: ignore[attr-defined]
        disp = await self._todos("SELECT disp, SUM(n) AS n FROM pagina_disp WHERE slug = ? AND dia >= ? GROUP BY disp ORDER BY n DESC", (slug, ini))  # type: ignore[attr-defined]
        total = await self._um("SELECT COALESCE(SUM(views), 0) AS v FROM pagina_dia WHERE slug = ?", (slug,))  # type: ignore[attr-defined]
        return {
            "dias": dias, "serie": serie, "atual": atual, "anterior": ant, "media_diaria": round(atual["views"] / dias, 1), "total_geral": int(total["v"]),
            "taxa_cliques": round(100 * atual["cliques"] / atual["views"], 1) if atual["views"] else 0.0,
            "links": [{"id": r["link"], "cliques": int(r["n"])} for r in links], "referencias": [{"host": r["host"], "visitas": int(r["n"])} for r in refs],
            "dispositivos": [{"tipo": r["disp"], "visitas": int(r["n"])} for r in disp],
        }

    async def analytics_podar(self, manter_unicos_dias: int = 2, manter_dias: int = 400) -> None:
        corte_u = (date.today() - timedelta(days=manter_unicos_dias)).isoformat()
        corte = (date.today() - timedelta(days=manter_dias)).isoformat()
        await self._exec("DELETE FROM pagina_unicos WHERE dia < ?", (corte_u,))  # type: ignore[attr-defined]
        for tabela in ("pagina_dia", "pagina_cliques", "pagina_refs", "pagina_disp"):
            await self._exec(f"DELETE FROM {tabela} WHERE dia < ?", (corte,))  # type: ignore[attr-defined]

    # ------------------------------------------------------------------ aliases
    async def alias_criar(self, alias: str, slug: str) -> bool:
        try:
            await self._exec("INSERT INTO pagina_aliases (alias, slug, criado_em) VALUES (?, ?, ?)", (alias, slug, agora()))  # type: ignore[attr-defined]
        except sqlite3.IntegrityError:
            return False
        return True

    async def alias_apagar(self, alias: str, slug: str) -> bool:
        return await self._exec("DELETE FROM pagina_aliases WHERE alias = ? AND slug = ?", (alias, slug)) == 1  # type: ignore[attr-defined]

    async def aliases_da_pagina(self, slug: str) -> list[str]:
        return [r["alias"] for r in await self._todos("SELECT alias FROM pagina_aliases WHERE slug = ? ORDER BY criado_em", (slug,))]  # type: ignore[attr-defined]

    async def alias_resolver(self, alias: str) -> Optional[str]:
        r = await self._um("SELECT slug FROM pagina_aliases WHERE alias = ?", (alias,))  # type: ignore[attr-defined]
        return r["slug"] if r else None

    async def alias_trocar_principal(self, slug_atual: str, novo: str) -> bool:
        """O alias vira o endereço principal e o antigo vira alias (os links antigos continuam funcionando)."""
        try:
            async with self._tx() as conn:  # type: ignore[attr-defined]
                cur = await conn.execute("DELETE FROM pagina_aliases WHERE alias = ? AND slug = ?", (novo, slug_atual))
                ok = cur.rowcount == 1
                await cur.close()
                if not ok:
                    return False
                await conn.execute("UPDATE paginas SET slug = ? WHERE slug = ?", (novo, slug_atual))
                await conn.execute("UPDATE pagina_aliases SET slug = ? WHERE slug = ?", (novo, slug_atual))
                await conn.execute("INSERT INTO pagina_aliases (alias, slug, criado_em) VALUES (?, ?, ?)", (slug_atual, novo, agora()))
                for tabela in ("pagina_dia", "pagina_cliques", "pagina_refs", "pagina_disp", "pagina_unicos", "pagina_mural"):
                    await conn.execute(f"UPDATE {tabela} SET slug = ? WHERE slug = ?", (novo, slug_atual))
                await conn.execute("UPDATE pagina_favoritos SET slug = ? WHERE slug = ?", (novo, slug_atual))
        except sqlite3.IntegrityError:
            return False
        return True

    # ------------------------------------------------------------------ publicar na descoberta
    async def pagina_definir_publico(self, slug: str, publico: bool) -> None:
        await self._exec("UPDATE paginas SET publico = ? WHERE slug = ?", (1 if publico else 0, slug))  # type: ignore[attr-defined]

    async def paginas_para_explorar(self, q: str = "", ordem: str = "novas", limite: int = 24, offset: int = 0, tipo: str = ""):
        sql = "SELECT slug, tipo, user_id, guild_id, dados, publicada_em FROM paginas WHERE status = 'publicada' AND publico = 1"
        ps: list[Any] = []
        if tipo in ("parceiro", "kitsune"):
            sql += " AND tipo = ?"
            ps.append(tipo)
        if q:
            sql += " AND (slug LIKE ? OR dados LIKE ?)"
            ps += [f"%{q}%", f"%{q}%"]
        if ordem == "destaques":
            sql += " AND user_id IN (SELECT user_id FROM badges_concedidos WHERE badge = 'destaque')"
        if ordem == "curtidas":
            sql += " ORDER BY (SELECT COUNT(*) FROM pagina_favoritos f WHERE f.slug = paginas.slug) DESC, publicada_em DESC"
        else:
            sql += " ORDER BY RANDOM()" if ordem == "aleatorio" else " ORDER BY publicada_em DESC"
        return await self._todos(sql + " LIMIT ? OFFSET ?", (*ps, limite, offset))  # type: ignore[attr-defined]

    # ------------------------------------------------------------------ favoritos
    async def favorito_alternar(self, user_id: int, slug: str) -> bool:
        """Devolve True se ficou favoritada, False se foi removida."""
        existe = await self._um("SELECT 1 AS ok FROM pagina_favoritos WHERE user_id = ? AND slug = ?", (user_id, slug))  # type: ignore[attr-defined]
        if existe:
            await self._exec("DELETE FROM pagina_favoritos WHERE user_id = ? AND slug = ?", (user_id, slug))  # type: ignore[attr-defined]
            return False
        await self._exec("INSERT INTO pagina_favoritos (user_id, slug, criado_em) VALUES (?, ?, ?)", (user_id, slug, agora()))  # type: ignore[attr-defined]
        return True

    async def favoritos_total(self, slug: str) -> int:
        """Quantas pessoas curtiram (favoritaram) a página."""
        r = await self._um("SELECT COUNT(*) AS n FROM pagina_favoritos WHERE slug = ?", (slug,))  # type: ignore[attr-defined]
        return int(r["n"]) if r else 0

    async def favoritos_da_pessoa(self, user_id: int) -> list[str]:
        return [r["slug"] for r in await self._todos("SELECT slug FROM pagina_favoritos WHERE user_id = ? ORDER BY criado_em DESC", (user_id,))]  # type: ignore[attr-defined]

    # ------------------------------------------------------------------ mural de visitas
    async def mural_add(self, slug: str, autor_id: int, autor_nome: str, texto: str) -> int:
        return await self._inserir_id(
            "INSERT INTO pagina_mural (slug, autor_id, autor_nome, texto, criado_em) VALUES (?, ?, ?, ?, ?)", (slug, autor_id, autor_nome[:40], texto, agora())
        )

    async def mural_lista(self, slug: str, limite: int = 30):
        return await self._todos("SELECT id, autor_id, autor_nome, texto, criado_em FROM pagina_mural WHERE slug = ? AND oculto = 0 ORDER BY id DESC LIMIT ?", (slug, limite))  # type: ignore[attr-defined]

    async def mural_recente_do_autor(self, slug: str, autor_id: int, desde: int) -> int:
        r = await self._um("SELECT COUNT(*) AS n FROM pagina_mural WHERE slug = ? AND autor_id = ? AND criado_em >= ?", (slug, autor_id, desde))  # type: ignore[attr-defined]
        return int(r["n"])

    async def mural_ocultar(self, msg_id: int, slug: str) -> bool:
        return await self._exec("UPDATE pagina_mural SET oculto = 1 WHERE id = ? AND slug = ? AND oculto = 0", (msg_id, slug)) == 1  # type: ignore[attr-defined]

    # ------------------------------------------------------------------ badges concedidos pela equipe
    async def badge_conceder(self, user_id: int, badge: str, motivo: str, por: int) -> bool:
        try:
            await self._exec("INSERT INTO badges_concedidos (user_id, badge, motivo, por, em) VALUES (?, ?, ?, ?, ?)", (user_id, badge, motivo[:120], por, agora()))  # type: ignore[attr-defined]
        except sqlite3.IntegrityError:
            return False
        return True

    async def badge_remover(self, user_id: int, badge: str) -> bool:
        return await self._exec("DELETE FROM badges_concedidos WHERE user_id = ? AND badge = ?", (user_id, badge)) == 1  # type: ignore[attr-defined]

    async def badges_da_pessoa(self, user_id: int) -> list[str]:
        return [r["badge"] for r in await self._todos("SELECT badge FROM badges_concedidos WHERE user_id = ? ORDER BY em", (user_id,))]  # type: ignore[attr-defined]

    # ------------------------------------------------------------------ modelos (templates)
    async def template_criar(self, user_id: int, nome: str, descricao: str, tags: list[str], visibilidade: str, dados: dict[str, Any], imagem: str = "") -> int:
        t = agora()
        return await self._inserir_id(
            "INSERT INTO pagina_templates (user_id, nome, descricao, tags, visibilidade, dados, imagem, criado_em, atualizado_em) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (user_id, nome, descricao, json.dumps(tags, ensure_ascii=False), visibilidade, json.dumps(dados, ensure_ascii=False), imagem, t, t),
        )

    async def template_obter(self, template_id: int):
        return await self._um("SELECT * FROM pagina_templates WHERE id = ?", (template_id,))  # type: ignore[attr-defined]

    async def templates_listar(self, q: str = "", tag: str = "", ordem: str = "novos", user_id: int = 0, meus: bool = False, favoritos: bool = False, limite: int = 30, offset: int = 0):
        sql = "SELECT t.*, (SELECT COUNT(*) FROM pagina_template_fav f WHERE f.template_id = t.id) AS favs FROM pagina_templates t WHERE 1 = 1"
        ps: list[Any] = []
        if meus:
            sql += " AND t.user_id = ?"
            ps.append(user_id)
        elif favoritos:
            sql += " AND t.id IN (SELECT template_id FROM pagina_template_fav WHERE user_id = ?) AND (t.visibilidade <> 'privado' OR t.user_id = ?)"
            ps += [user_id, user_id]
        else:
            sql += " AND t.visibilidade = 'publico'"
        if q:
            sql += " AND (t.nome LIKE ? OR t.descricao LIKE ? OR t.tags LIKE ?)"
            ps += [f"%{q}%"] * 3
        if tag:
            sql += " AND t.tags LIKE ?"
            ps.append(f'%"{tag}"%')
        sql += {"usos": " ORDER BY t.usos DESC, t.id DESC", "favoritos": " ORDER BY favs DESC, t.id DESC", "aleatorio": " ORDER BY RANDOM()"}.get(ordem, " ORDER BY t.id DESC")
        return await self._todos(sql + " LIMIT ? OFFSET ?", (*ps, limite, offset))  # type: ignore[attr-defined]

    async def template_atualizar(self, template_id: int, user_id: int, **campos: Any) -> bool:
        permitidos = {"nome", "descricao", "tags", "visibilidade", "dados", "imagem"}
        sets, ps = [], []
        for k, v in campos.items():
            if k not in permitidos:
                raise ValueError(k)
            sets.append(f"{k} = ?")
            ps.append(json.dumps(v, ensure_ascii=False) if k in ("tags", "dados") else v)
        if not sets:
            return False
        sets.append("atualizado_em = ?")
        ps.append(agora())
        return await self._exec(f"UPDATE pagina_templates SET {', '.join(sets)} WHERE id = ? AND user_id = ?", (*ps, template_id, user_id)) == 1  # type: ignore[attr-defined]

    async def template_apagar(self, template_id: int, user_id: int) -> bool:
        ok = await self._exec("DELETE FROM pagina_templates WHERE id = ? AND user_id = ?", (template_id, user_id)) == 1  # type: ignore[attr-defined]
        if ok:
            await self._exec("DELETE FROM pagina_template_fav WHERE template_id = ?", (template_id,))  # type: ignore[attr-defined]
        return ok

    async def template_fav_alternar(self, user_id: int, template_id: int) -> bool:
        existe = await self._um("SELECT 1 AS ok FROM pagina_template_fav WHERE user_id = ? AND template_id = ?", (user_id, template_id))  # type: ignore[attr-defined]
        if existe:
            await self._exec("DELETE FROM pagina_template_fav WHERE user_id = ? AND template_id = ?", (user_id, template_id))  # type: ignore[attr-defined]
            return False
        await self._exec("INSERT INTO pagina_template_fav (user_id, template_id) VALUES (?, ?)", (user_id, template_id))  # type: ignore[attr-defined]
        return True

    async def template_favoritos_ids(self, user_id: int) -> set[int]:
        return {int(r["template_id"]) for r in await self._todos("SELECT template_id FROM pagina_template_fav WHERE user_id = ?", (user_id,))}  # type: ignore[attr-defined]

    async def template_usar(self, template_id: int) -> None:
        await self._exec("UPDATE pagina_templates SET usos = usos + 1 WHERE id = ?", (template_id,))  # type: ignore[attr-defined]

    # ------------------------------------------------------------------ medalhas por cargo
    async def medalhas_listar(self, guild_id: int):
        await self._medalhas_semear(guild_id)
        return await self._todos("SELECT role_id, rotulo, emoji, descricao FROM medalhas_cargo WHERE guild_id = ? ORDER BY criado_em, role_id", (guild_id,))  # type: ignore[attr-defined]

    async def _medalhas_semear(self, guild_id: int) -> None:
        """Na primeira vez que o servidor usa medalhas, entram as 8 que já existiam. Depois disso a equipe manda (inclusive apagar)."""
        if await self.get_config(guild_id, "medalhas_semeadas"):  # type: ignore[attr-defined]
            return
        for role_id, rotulo, emoji in MEDALHAS_INICIAIS:
            await self._exec("INSERT OR IGNORE INTO medalhas_cargo (guild_id, role_id, rotulo, emoji, descricao, criado_em) VALUES (?, ?, ?, ?, '', ?)", (guild_id, role_id, rotulo, emoji, agora()))  # type: ignore[attr-defined]
        await self.set_config(guild_id, "medalhas_semeadas", "1")  # type: ignore[attr-defined]

    async def medalha_salvar(self, guild_id: int, role_id: int, rotulo: str, emoji: str, descricao: str) -> None:
        await self._medalhas_semear(guild_id)
        await self._exec(  # type: ignore[attr-defined]
            "INSERT INTO medalhas_cargo (guild_id, role_id, rotulo, emoji, descricao, criado_em) VALUES (?, ?, ?, ?, ?, ?) "
            "ON CONFLICT(guild_id, role_id) DO UPDATE SET rotulo = excluded.rotulo, emoji = excluded.emoji, descricao = excluded.descricao",
            (guild_id, role_id, rotulo[:40], emoji[:8] or "🎖️", descricao[:140], agora()),
        )

    async def medalha_remover(self, guild_id: int, role_id: int) -> bool:
        await self._medalhas_semear(guild_id)
        return await self._exec("DELETE FROM medalhas_cargo WHERE guild_id = ? AND role_id = ?", (guild_id, role_id)) == 1  # type: ignore[attr-defined]

    async def templates_oficiais_semear(self, modelos: list[dict[str, Any]]) -> None:
        """Modelos prontos da VULPUS (user_id 0): entram uma vez e são atualizados se o texto do código mudar."""
        for m in modelos:
            ex = await self._um("SELECT id FROM pagina_templates WHERE user_id = 0 AND nome = ?", (m["nome"],))  # type: ignore[attr-defined]
            if ex is None:
                await self.template_criar(0, m["nome"], m["descricao"], m["tags"], "publico", m["dados"])
            else:
                await self.template_atualizar(int(ex["id"]), 0, descricao=m["descricao"], tags=m["tags"], dados=m["dados"])
