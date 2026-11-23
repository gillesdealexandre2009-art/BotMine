"""Mixin de `Banco`: Painel da Kiza (módulos por servidor, todos DESLIGADOS por padrão) e registro de quem mudou o quê (sem segredos)."""
from __future__ import annotations

import json
from typing import Any, Optional

from .util import agora


class KizaPainelMixin:
    async def kiza_modulos(self, guild_id: int) -> dict[str, dict[str, Any]]:
        """{chave: {"ligada": bool, "config": dict, "atualizado_por": int, "atualizado_em": int}} só do que já foi mexido."""
        linhas = await self._todos("SELECT * FROM kiza_modulos WHERE guild_id = ?", (guild_id,))  # type: ignore[attr-defined]
        saida: dict[str, dict[str, Any]] = {}
        for r in linhas:
            try:
                cfg = json.loads(r["config"] or "{}")
            except ValueError:
                cfg = {}
            saida[r["chave"]] = {"ligada": bool(r["ligada"]), "config": cfg if isinstance(cfg, dict) else {}, "atualizado_por": int(r["atualizado_por"]), "atualizado_em": int(r["atualizado_em"])}
        return saida

    async def kiza_modulo_ligado(self, guild_id: int, chave: str) -> bool:
        r = await self._um("SELECT ligada FROM kiza_modulos WHERE guild_id = ? AND chave = ?", (guild_id, chave))  # type: ignore[attr-defined]
        return bool(r and r["ligada"])

    async def kiza_modulo_config(self, guild_id: int, chave: str) -> Optional[dict[str, Any]]:
        r = await self._um("SELECT config FROM kiza_modulos WHERE guild_id = ? AND chave = ?", (guild_id, chave))  # type: ignore[attr-defined]
        if r is None:
            return None
        try:
            v = json.loads(r["config"] or "{}")
        except ValueError:
            return {}
        return v if isinstance(v, dict) else {}

    async def kiza_modulo_salvar(self, guild_id: int, chave: str, ligada: bool, config: dict[str, Any], user_id: int) -> None:
        """Grava o módulo e a linha de auditoria na MESMA transação (nunca um sem o outro). A auditoria guarda o antes e o depois, nunca segredos."""
        t = agora()
        async with self._tx() as conn:  # type: ignore[attr-defined]
            cur = await conn.execute("SELECT ligada, config FROM kiza_modulos WHERE guild_id = ? AND chave = ?", (guild_id, chave))
            antes = await cur.fetchone()
            ant = json.dumps({"ligada": bool(antes[0]), "config": json.loads(antes[1] or "{}")}, ensure_ascii=False) if antes else "{}"
            novo = json.dumps(config, ensure_ascii=False)
            await conn.execute(
                "INSERT INTO kiza_modulos (guild_id, chave, ligada, config, atualizado_por, atualizado_em) VALUES (?, ?, ?, ?, ?, ?) "
                "ON CONFLICT(guild_id, chave) DO UPDATE SET ligada = excluded.ligada, config = excluded.config, atualizado_por = excluded.atualizado_por, atualizado_em = excluded.atualizado_em",
                (guild_id, chave, 1 if ligada else 0, novo, user_id, t),
            )
            await conn.execute(
                "INSERT INTO kiza_auditoria (guild_id, user_id, chave, antes, depois, quando) VALUES (?, ?, ?, ?, ?, ?)",
                (guild_id, user_id, chave, ant[:1500], json.dumps({"ligada": bool(ligada), "config": config}, ensure_ascii=False)[:1500], t),
            )

    async def kiza_auditoria(self, guild_id: int, limite: int = 30):
        return await self._todos(  # type: ignore[attr-defined]
            "SELECT * FROM kiza_auditoria WHERE guild_id = ? ORDER BY id DESC LIMIT ?", (guild_id, max(1, min(limite, 100)))
        )

    async def kiza_apagar_servidor(self, guild_id: int) -> None:
        """Chamado quando a Kiza sai do servidor: apaga módulos e auditoria daquele servidor (privacidade)."""
        await self._exec("DELETE FROM kiza_modulos WHERE guild_id = ?", (guild_id,))  # type: ignore[attr-defined]
        await self._exec("DELETE FROM kiza_auditoria WHERE guild_id = ?", (guild_id,))  # type: ignore[attr-defined]
        await self._exec("DELETE FROM kiza_chaves_ia WHERE guild_id = ?", (guild_id,))  # type: ignore[attr-defined]
        await self._exec("DELETE FROM kiza_ia_uso WHERE guild_id = ?", (guild_id,))  # type: ignore[attr-defined]
        await self._exec("DELETE FROM perguntas_envios WHERE guild_id = ?", (guild_id,))  # type: ignore[attr-defined]
        await self._exec("DELETE FROM perguntas_votos WHERE guild_id = ?", (guild_id,))  # type: ignore[attr-defined]
        await self._exec("DELETE FROM kiza_embeds WHERE guild_id = ?", (guild_id,))  # type: ignore[attr-defined]

    # ------------------------------------------------------------------ limpeza de inativos (SÓ relatório): quem a equipe marcou como isento
    async def limpeza_isentos(self, guild_id: int) -> set[int]:
        linhas = await self._todos("SELECT user_id FROM limpeza_isentos WHERE guild_id = ?", (guild_id,))  # type: ignore[attr-defined]
        return {int(r["user_id"]) for r in linhas}

    async def limpeza_isentar(self, guild_id: int, user_id: int, por_id: int, isentar: bool) -> None:
        if isentar:
            await self._exec(  # type: ignore[attr-defined]
                "INSERT OR REPLACE INTO limpeza_isentos (guild_id, user_id, por_id, quando) VALUES (?, ?, ?, ?)", (guild_id, user_id, por_id, agora())
            )
        else:
            await self._exec("DELETE FROM limpeza_isentos WHERE guild_id = ? AND user_id = ?", (guild_id, user_id))  # type: ignore[attr-defined]

    async def limpeza_atividade(self, guild_id: int) -> dict[int, int]:
        """{user_id: última atividade registrada} (0 = nunca registrada)."""
        linhas = await self._todos("SELECT user_id, ativo_em FROM perfis WHERE guild_id = ?", (guild_id,))  # type: ignore[attr-defined]
        return {int(r["user_id"]): int(r["ativo_em"] or 0) for r in linhas}

    async def limpeza_avisados(self, guild_id: int) -> set[int]:
        """Quem já recebeu pelo menos a 1ª mensagem da saudade (que traz a regra dos dias)."""
        linhas = await self._todos("SELECT user_id FROM saudade WHERE guild_id = ? AND estagio >= 1", (guild_id,))  # type: ignore[attr-defined]
        return {int(r["user_id"]) for r in linhas}

    async def limpeza_vinculados(self, guild_id: int) -> set[int]:
        linhas = await self._todos("SELECT user_id FROM mc_vinculos WHERE guild_id = ?", (guild_id,))  # type: ignore[attr-defined]
        return {int(r["user_id"]) for r in linhas if r["user_id"]}

    # ------------------------------------------------------------------ chave de IA própria do servidor (sempre cifrada; ver utils/cofre.py)
    async def kiza_chave_salvar(self, guild_id: int, provedor: str, cifrada: str, ultimos4: str, user_id: int, estado: str) -> None:
        t = agora()
        await self._exec(  # type: ignore[attr-defined]
            "INSERT INTO kiza_chaves_ia (guild_id, provedor, chave_cifrada, ultimos4, salvo_por, salvo_em, estado, testada_em) VALUES (?, ?, ?, ?, ?, ?, ?, ?) "
            "ON CONFLICT(guild_id) DO UPDATE SET provedor = excluded.provedor, chave_cifrada = excluded.chave_cifrada, ultimos4 = excluded.ultimos4, "
            "salvo_por = excluded.salvo_por, salvo_em = excluded.salvo_em, estado = excluded.estado, testada_em = excluded.testada_em",
            (guild_id, provedor, cifrada, ultimos4, user_id, t, estado, t),
        )

    async def kiza_chave_obter(self, guild_id: int):
        return await self._um("SELECT * FROM kiza_chaves_ia WHERE guild_id = ?", (guild_id,))  # type: ignore[attr-defined]

    async def kiza_chave_estado(self, guild_id: int, estado: str) -> None:
        await self._exec("UPDATE kiza_chaves_ia SET estado = ? WHERE guild_id = ?", (estado, guild_id))  # type: ignore[attr-defined]

    async def kiza_chave_apagar(self, guild_id: int) -> None:
        await self._exec("DELETE FROM kiza_chaves_ia WHERE guild_id = ?", (guild_id,))  # type: ignore[attr-defined]

    async def kiza_ia_uso_mes(self, guild_id: int, mes: str) -> dict[str, float]:
        r = await self._um("SELECT centavos, respostas FROM kiza_ia_uso WHERE guild_id = ? AND mes = ?", (guild_id, mes))  # type: ignore[attr-defined]
        return {"centavos": float(r["centavos"]) if r else 0.0, "respostas": int(r["respostas"]) if r else 0}

    async def kiza_ia_uso_somar(self, guild_id: int, mes: str, centavos: float) -> None:
        await self._exec(  # type: ignore[attr-defined]
            "INSERT INTO kiza_ia_uso (guild_id, mes, centavos, respostas) VALUES (?, ?, ?, 1) "
            "ON CONFLICT(guild_id, mes) DO UPDATE SET centavos = centavos + excluded.centavos, respostas = respostas + 1",
            (guild_id, mes, centavos),
        )

    # ------------------------------------------------------------------ perguntas do dia
    async def pergunta_registrar_envio(self, guild_id: int, dia: str, pergunta: int, mensagem_id: int) -> None:
        await self._exec(  # type: ignore[attr-defined]
            "INSERT INTO perguntas_envios (guild_id, dia, pergunta, mensagem_id, criado_em) VALUES (?, ?, ?, ?, ?)", (guild_id, dia, pergunta, mensagem_id, agora())
        )

    async def perguntas_do_dia(self, guild_id: int, dia: str) -> int:
        r = await self._um("SELECT COUNT(*) AS n FROM perguntas_envios WHERE guild_id = ? AND dia = ?", (guild_id, dia))  # type: ignore[attr-defined]
        return int(r["n"]) if r else 0

    async def perguntas_usadas(self, guild_id: int, limite: int = 60) -> list[int]:
        linhas = await self._todos("SELECT pergunta FROM perguntas_envios WHERE guild_id = ? ORDER BY id DESC LIMIT ?", (guild_id, limite))  # type: ignore[attr-defined]
        return [int(r["pergunta"]) for r in reversed(linhas)]

    async def pergunta_da_mensagem(self, guild_id: int, mensagem_id: int):
        return await self._um("SELECT * FROM perguntas_envios WHERE guild_id = ? AND mensagem_id = ?", (guild_id, mensagem_id))  # type: ignore[attr-defined]

    async def pergunta_votar(self, guild_id: int, mensagem_id: int, user_id: int, opcao: int) -> None:
        await self._exec(  # type: ignore[attr-defined]
            "INSERT INTO perguntas_votos (guild_id, mensagem_id, user_id, opcao) VALUES (?, ?, ?, ?) "
            "ON CONFLICT(guild_id, mensagem_id, user_id) DO UPDATE SET opcao = excluded.opcao",
            (guild_id, mensagem_id, user_id, opcao),
        )

    async def pergunta_votos(self, guild_id: int, mensagem_id: int) -> list[int]:
        linhas = await self._todos("SELECT opcao FROM perguntas_votos WHERE guild_id = ? AND mensagem_id = ?", (guild_id, mensagem_id))  # type: ignore[attr-defined]
        return [int(r["opcao"]) for r in linhas]

    # ------------------------------------------------------------------ embeds salvos no painel
    async def kiza_embeds_listar(self, guild_id: int):
        return await self._todos("SELECT id, nome, dados, atualizado_em FROM kiza_embeds WHERE guild_id = ? ORDER BY atualizado_em DESC LIMIT 100", (guild_id,))  # type: ignore[attr-defined]

    async def kiza_embed_obter(self, guild_id: int, embed_id: int):
        return await self._um("SELECT * FROM kiza_embeds WHERE guild_id = ? AND id = ?", (guild_id, embed_id))  # type: ignore[attr-defined]

    async def kiza_embed_salvar(self, guild_id: int, embed_id: int, nome: str, dados: str, user_id: int) -> int:
        """Cria (embed_id = 0) ou atualiza. Devolve o id. Máximo de 100 embeds por servidor."""
        t = agora()
        if embed_id:
            n = await self._exec("UPDATE kiza_embeds SET nome = ?, dados = ?, atualizado_por = ?, atualizado_em = ? WHERE guild_id = ? AND id = ?", (nome, dados, user_id, t, guild_id, embed_id))  # type: ignore[attr-defined]
            return embed_id if n == 1 else 0
        r = await self._um("SELECT COUNT(*) AS n FROM kiza_embeds WHERE guild_id = ?", (guild_id,))  # type: ignore[attr-defined]
        if r and int(r["n"]) >= 100:
            return 0
        async with self._tx() as conn:  # type: ignore[attr-defined]
            cur = await conn.execute("INSERT INTO kiza_embeds (guild_id, nome, dados, atualizado_por, atualizado_em) VALUES (?, ?, ?, ?, ?)", (guild_id, nome, dados, user_id, t))
            return int(cur.lastrowid)

    async def kiza_embed_apagar(self, guild_id: int, embed_id: int) -> bool:
        return await self._exec("DELETE FROM kiza_embeds WHERE guild_id = ? AND id = ?", (guild_id, embed_id)) == 1  # type: ignore[attr-defined]
