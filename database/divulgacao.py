"""Mixin de `Banco`: Central de Divulgação (envio de vídeos, aprovação, campanhas de 30 dias, métricas, recompensas e auditoria).

Tudo que muda de estado passa por uma transação (`_tx`) que confere o estado ANTES de mudar, então clique repetido, dois aprovadores ao
mesmo tempo ou evento reprocessado nunca duplicam nada: o UPDATE só vale se o estado ainda for o esperado, e a recompensa tem
UNIQUE por campanha. Os prazos são datas gravadas (segundos), nunca temporizadores em memória: o bot pode cair e voltar que a conta
continua certa. Nada daqui se apaga.
"""
from __future__ import annotations

import sqlite3
from typing import Any, Optional

from utils import divulgacao as regras

from .util import agora

RASCUNHO_VALE_S = 2 * 3600
CAMPOS_RASCUNHO = ("plataforma", "autoria", "usuario_plataforma", "legenda", "hashtags", "musica", "criador", "observacoes", "meta_desejada")
CAMPOS_REENVIO = ("usuario_plataforma", "legenda", "hashtags", "musica", "criador", "observacoes", "meta_desejada")
RECOMPENSA_PADRAO = ("Vídeo de sucesso: 1.000 visualizações", 1000, 7)  # nome, meta de visualizações (0 = vale ao publicar), dias de Kitsune


def _marcas(n: int) -> str:
    return ",".join("?" * n)


class DivulgacaoMixin:
    # ------------------------------------------------------------------ auditoria
    @staticmethod
    async def _div_aud(conn: Any, guild_id: int, ator_id: int, acao: str, alvo_tipo: str, alvo_id: int, detalhe: str, ts: int) -> None:
        await conn.execute(
            "INSERT INTO div_auditoria (guild_id, ts, ator_id, acao, alvo_tipo, alvo_id, detalhe) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (guild_id, ts, ator_id, acao, alvo_tipo, alvo_id, (detalhe or "")[:500]),
        )

    async def div_auditar(
        self, guild_id: int, ator_id: int, acao: str, alvo_tipo: str = "", alvo_id: int = 0, detalhe: str = "", ts: Optional[int] = None
    ) -> None:
        await self._exec(  # type: ignore[attr-defined]
            "INSERT INTO div_auditoria (guild_id, ts, ator_id, acao, alvo_tipo, alvo_id, detalhe) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (guild_id, agora() if ts is None else ts, ator_id, acao, alvo_tipo, alvo_id, (detalhe or "")[:500]),
        )

    async def div_auditoria(self, guild_id: int, limite: int = 15, alvo_tipo: Optional[str] = None, alvo_id: Optional[int] = None):
        sql, params = "SELECT * FROM div_auditoria WHERE guild_id = ?", [guild_id]
        if alvo_tipo is not None and alvo_id is not None:
            sql += " AND alvo_tipo = ? AND alvo_id = ?"
            params += [alvo_tipo, alvo_id]
        return await self._todos(sql + " ORDER BY id DESC LIMIT ?", (*params, max(1, min(100, limite))))  # type: ignore[attr-defined]

    # ------------------------------------------------------------------ recompensas (configuráveis)
    async def div_semear(self, guild_id: int) -> Optional[int]:
        """Cria a recompensa inicial UMA vez por servidor (depois disso o dono muda, desativa ou cria outras). Devolve o id, ou None se
        já tinha semeado."""
        novo: Optional[int] = None
        async with self._tx() as conn:  # type: ignore[attr-defined]
            feito = await self._fetchone(  # type: ignore[attr-defined]
                conn, "SELECT valor FROM config_guild WHERE guild_id = ? AND chave = 'div_semeado'", (guild_id,)
            )
            if feito is None:
                nome, meta, valor = RECOMPENSA_PADRAO
                cur = await conn.execute(
                    "INSERT INTO div_recompensas (guild_id, nome, meta_views, tipo, valor, ativa, criada_em) VALUES (?, ?, ?, 'kitsune_dias', ?, 1, ?)",
                    (guild_id, nome, meta, valor, agora()),
                )
                novo = int(cur.lastrowid or 0)
                await cur.close()
                for chave, valor_cfg in (("div_semeado", "1"), ("div_recompensa_padrao", str(novo))):
                    await conn.execute(
                        "INSERT INTO config_guild (guild_id, chave, valor) VALUES (?, ?, ?) ON CONFLICT(guild_id, chave) DO UPDATE SET valor = excluded.valor",
                        (guild_id, chave, valor_cfg),
                    )
        self._cfg.pop(guild_id, None)  # type: ignore[attr-defined]
        return novo

    async def div_recompensas(self, guild_id: int, so_ativas: bool = True):
        extra = " AND ativa = 1" if so_ativas else ""
        return await self._todos(  # type: ignore[attr-defined]
            f"SELECT * FROM div_recompensas WHERE guild_id = ?{extra} ORDER BY meta_views, id", (guild_id,)
        )

    async def div_recompensa(self, recompensa_id: int):
        return await self._um("SELECT * FROM div_recompensas WHERE id = ?", (recompensa_id,))  # type: ignore[attr-defined]

    async def div_recompensa_criar(self, guild_id: int, nome: str, meta_views: int, dias: int) -> int:
        async with self._tx() as conn:  # type: ignore[attr-defined]
            cur = await conn.execute(
                "INSERT INTO div_recompensas (guild_id, nome, meta_views, tipo, valor, ativa, criada_em) VALUES (?, ?, ?, 'kitsune_dias', ?, 1, ?)",
                (guild_id, nome[:80], max(0, int(meta_views)), max(1, int(dias)), agora()),
            )
            novo = int(cur.lastrowid or 0)
            await cur.close()
            await self._div_aud(conn, guild_id, 0, "recompensa_criada", "recompensa", novo, f"{nome} | meta {meta_views} | {dias} dias", agora())
            return novo

    async def div_recompensa_ativar(self, guild_id: int, recompensa_id: int, ativa: bool) -> bool:
        n = await self._exec(  # type: ignore[attr-defined]
            "UPDATE div_recompensas SET ativa = ? WHERE id = ? AND guild_id = ? AND ativa != ?",
            (1 if ativa else 0, recompensa_id, guild_id, 1 if ativa else 0),
        )
        return n > 0

    # ------------------------------------------------------------------ envio (rascunho -> aguardando análise)
    async def div_rascunho_salvar(self, guild_id: int, user_id: int, user_tag: str, dados: dict[str, Any], ts: Optional[int] = None) -> int:
        """Um rascunho por pessoa (o novo substitui o anterior, que ainda não foi enviado)."""
        agora_s = agora() if ts is None else ts
        campos = {c: dados.get(c, "" if c not in ("meta_desejada",) else 0) for c in CAMPOS_RASCUNHO}
        async with self._tx() as conn:  # type: ignore[attr-defined]
            await conn.execute("DELETE FROM div_submissoes WHERE guild_id = ? AND user_id = ? AND estado = 'rascunho'", (guild_id, user_id))
            cur = await conn.execute(
                "INSERT INTO div_submissoes (guild_id, user_id, user_tag, plataforma, autoria, usuario_plataforma, legenda, hashtags, musica, "
                "criador, observacoes, meta_desejada, estado, criada_em, atualizada_em) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'rascunho', ?, ?)",
                (guild_id, user_id, user_tag[:80], campos["plataforma"], campos["autoria"], campos["usuario_plataforma"], campos["legenda"],
                 campos["hashtags"], campos["musica"], campos["criador"], campos["observacoes"], int(campos["meta_desejada"] or 0), agora_s, agora_s),
            )
            novo = int(cur.lastrowid or 0)
            await cur.close()
            return novo

    async def div_rascunho_atualizar(self, sub_id: int, user_id: int, **campos: Any) -> bool:
        """Muda campos do rascunho (só do dono dele e só enquanto é rascunho)."""
        validos = {c: v for c, v in campos.items() if c in CAMPOS_RASCUNHO}
        if not validos:
            return False
        sets = ", ".join(f"{c} = ?" for c in validos)
        n = await self._exec(  # type: ignore[attr-defined]
            f"UPDATE div_submissoes SET {sets}, atualizada_em = ? WHERE id = ? AND user_id = ? AND estado = 'rascunho'",
            (*validos.values(), agora(), sub_id, user_id),
        )
        return n > 0

    async def div_rascunho_de(self, guild_id: int, user_id: int, ts: Optional[int] = None):
        agora_s = agora() if ts is None else ts
        return await self._um(  # type: ignore[attr-defined]
            "SELECT * FROM div_submissoes WHERE guild_id = ? AND user_id = ? AND estado = 'rascunho' AND atualizada_em >= ? "
            "ORDER BY id DESC LIMIT 1",
            (guild_id, user_id, agora_s - RASCUNHO_VALE_S),
        )

    async def div_enviar(
        self, sub_id: int, user_id: int, arquivo_nome: str, arquivo_tamanho: int, arquivo_link: str, capa_nome: str,
        limite_pendentes: int, limite_dia: int, ts: Optional[int] = None,
    ) -> tuple[str, Any]:
        """Rascunho -> aguardando análise, UMA vez só. Devolve (resultado, linha): 'ok', 'sem_rascunho', 'limite_pendentes' ou 'limite_dia'."""
        agora_s = agora() if ts is None else ts
        async with self._tx() as conn:  # type: ignore[attr-defined]
            sub = await self._fetchone(conn, "SELECT * FROM div_submissoes WHERE id = ?", (sub_id,))  # type: ignore[attr-defined]
            if sub is None or int(sub["user_id"]) != user_id or sub["estado"] != "rascunho":
                return "sem_rascunho", None
            pend = await self._fetchone(  # type: ignore[attr-defined]
                conn,
                f"SELECT COUNT(*) AS n FROM div_submissoes WHERE guild_id = ? AND user_id = ? AND estado IN ({_marcas(len(regras.PENDENTES))})",
                (sub["guild_id"], user_id, *regras.PENDENTES),
            )
            if int(pend["n"]) >= limite_pendentes:
                return "limite_pendentes", sub
            hoje = await self._fetchone(  # type: ignore[attr-defined]
                conn, "SELECT COUNT(*) AS n FROM div_submissoes WHERE guild_id = ? AND user_id = ? AND enviada_em > ?",
                (sub["guild_id"], user_id, agora_s - regras.DIA_S),
            )
            if int(hoje["n"]) >= limite_dia:
                return "limite_dia", sub
            await conn.execute(
                "UPDATE div_submissoes SET estado = 'aguardando_analise', arquivo_nome = ?, arquivo_tamanho = ?, arquivo_link = ?, capa_nome = ?, "
                "enviada_em = ?, atualizada_em = ? WHERE id = ?",
                (arquivo_nome[:120], max(0, int(arquivo_tamanho)), arquivo_link[:400], capa_nome[:120], agora_s, agora_s, sub_id),
            )
            await self._div_aud(conn, int(sub["guild_id"]), user_id, "envio", "submissao", sub_id, f"{sub['plataforma']} | {arquivo_nome}", agora_s)
            return "ok", await self._fetchone(conn, "SELECT * FROM div_submissoes WHERE id = ?", (sub_id,))  # type: ignore[attr-defined]

    async def div_pode_enviar(self, guild_id: int, user_id: int, limite_pendentes: int, limite_dia: int, ts: Optional[int] = None) -> str:
        """'' se a pessoa ainda pode enviar; senão 'limite_pendentes' ou 'limite_dia' (a conta definitiva é a de div_enviar, na transação)."""
        agora_s = agora() if ts is None else ts
        pend = await self._um(  # type: ignore[attr-defined]
            f"SELECT COUNT(*) AS n FROM div_submissoes WHERE guild_id = ? AND user_id = ? AND estado IN ({_marcas(len(regras.PENDENTES))})",
            (guild_id, user_id, *regras.PENDENTES),
        )
        if int(pend["n"]) >= limite_pendentes:
            return "limite_pendentes"
        hoje = await self._um(  # type: ignore[attr-defined]
            "SELECT COUNT(*) AS n FROM div_submissoes WHERE guild_id = ? AND user_id = ? AND enviada_em > ?", (guild_id, user_id, agora_s - regras.DIA_S)
        )
        return "limite_dia" if int(hoje["n"]) >= limite_dia else ""

    async def div_desfazer_envio(self, sub_id: int) -> bool:
        """A Kiza não conseguiu entregar o pedido à equipe: volta a ser rascunho (a pessoa tenta de novo, sem gastar o limite)."""
        n = await self._exec(  # type: ignore[attr-defined]
            "UPDATE div_submissoes SET estado = 'rascunho', enviada_em = 0, atualizada_em = ? WHERE id = ? AND estado = 'aguardando_analise' AND admin_msg_id = 0",
            (agora(), sub_id),
        )
        return n > 0

    async def div_admin_msg(self, sub_id: int, canal_id: int, msg_id: int) -> None:
        await self._exec(  # type: ignore[attr-defined]
            "UPDATE div_submissoes SET admin_canal_id = ?, admin_msg_id = ? WHERE id = ?", (canal_id, msg_id, sub_id)
        )

    async def div_sub(self, sub_id: int):
        return await self._um("SELECT * FROM div_submissoes WHERE id = ?", (sub_id,))  # type: ignore[attr-defined]

    async def div_subs_do_usuario(self, guild_id: int, user_id: int, limite: int = 50):
        """Só as da própria pessoa (a consulta sempre filtra pelo user_id de quem clicou, nunca por um id vindo da interface)."""
        return await self._todos(  # type: ignore[attr-defined]
            "SELECT * FROM div_submissoes WHERE guild_id = ? AND user_id = ? AND estado != 'rascunho' ORDER BY id DESC LIMIT ?",
            (guild_id, user_id, limite),
        )

    async def div_subs_por_estado(self, guild_id: int, estado: str, limite: int = 25):
        return await self._todos(  # type: ignore[attr-defined]
            "SELECT * FROM div_submissoes WHERE guild_id = ? AND estado = ? ORDER BY enviada_em, id LIMIT ?", (guild_id, estado, limite)
        )

    async def div_subs_aprovadas_sem_campanha(self, guild_id: int, limite: int = 25):
        return await self._todos(  # type: ignore[attr-defined]
            "SELECT * FROM div_submissoes WHERE guild_id = ? AND estado = 'aprovada' ORDER BY id DESC LIMIT ?", (guild_id, limite)
        )

    async def div_decidir_sub(self, sub_id: int, novo: str, ator_id: int, motivo: str = "", ts: Optional[int] = None) -> tuple[bool, str, Any]:
        """Aprovar, recusar ou pedir alterações. Devolve (ok, erro, linha). Só vale se o estado de agora permite (clique repetido: erro)."""
        agora_s = agora() if ts is None else ts
        motivo = regras.motivo_limpo(motivo)
        async with self._tx() as conn:  # type: ignore[attr-defined]
            sub = await self._fetchone(conn, "SELECT * FROM div_submissoes WHERE id = ?", (sub_id,))  # type: ignore[attr-defined]
            if sub is None:
                return False, "inexistente", None
            ok, erro = regras.sub_pode_ir(sub["estado"], novo, motivo)
            if not ok:
                return False, erro, sub
            await conn.execute(
                "UPDATE div_submissoes SET estado = ?, motivo = ?, decidido_por = ?, decidido_em = ?, atualizada_em = ? WHERE id = ?",
                (novo, motivo, ator_id, agora_s, agora_s, sub_id),
            )
            await self._div_aud(conn, int(sub["guild_id"]), ator_id, f"submissao_{novo}", "submissao", sub_id, motivo, agora_s)
            return True, "", await self._fetchone(conn, "SELECT * FROM div_submissoes WHERE id = ?", (sub_id,))  # type: ignore[attr-defined]

    async def div_reenviar(self, sub_id: int, user_id: int, campos: dict[str, Any], ts: Optional[int] = None) -> tuple[bool, str, Any]:
        """A pessoa corrigiu o que a equipe pediu: volta para a análise (o arquivo já enviado continua valendo)."""
        agora_s = agora() if ts is None else ts
        validos = {c: v for c, v in campos.items() if c in CAMPOS_REENVIO}
        async with self._tx() as conn:  # type: ignore[attr-defined]
            sub = await self._fetchone(conn, "SELECT * FROM div_submissoes WHERE id = ?", (sub_id,))  # type: ignore[attr-defined]
            if sub is None or int(sub["user_id"]) != user_id:
                return False, "inexistente", None
            if sub["estado"] != "alteracoes_solicitadas":
                return False, "transicao", sub
            sets = "".join(f", {c} = ?" for c in validos)
            await conn.execute(
                f"UPDATE div_submissoes SET estado = 'aguardando_analise', revisoes = revisoes + 1, atualizada_em = ?{sets} WHERE id = ?",
                (agora_s, *validos.values(), sub_id),
            )
            await self._div_aud(conn, int(sub["guild_id"]), user_id, "submissao_reenviada", "submissao", sub_id, "", agora_s)
            return True, "", await self._fetchone(conn, "SELECT * FROM div_submissoes WHERE id = ?", (sub_id,))  # type: ignore[attr-defined]

    # ------------------------------------------------------------------ publicação -> campanha
    async def div_registrar_publicacao(
        self, sub_id: int, ator_id: int, url: str, plataforma: str, video_id: str, publicado_em: int, meta_views: int, recompensa_id: int,
        observacoes: str, dias: int, ts: Optional[int] = None,
    ) -> tuple[bool, str, Any]:
        """O dono publicou à mão e registrou: nasce a campanha (30 dias a partir daqui). Meta e recompensa são copiadas agora e não mudam
        mais. Devolve (ok, erro, campanha). Erros: 'inexistente', 'nao_aprovada', 'ja_registrada', 'recompensa_invalida'."""
        agora_s = agora() if ts is None else ts
        async with self._tx() as conn:  # type: ignore[attr-defined]
            sub = await self._fetchone(conn, "SELECT * FROM div_submissoes WHERE id = ?", (sub_id,))  # type: ignore[attr-defined]
            if sub is None:
                return False, "inexistente", None
            if await self._fetchone(conn, "SELECT id FROM div_campanhas WHERE submissao_id = ?", (sub_id,)):  # type: ignore[attr-defined]
                return False, "ja_registrada", None
            if sub["estado"] != "aprovada":
                return False, "nao_aprovada", sub
            rec = None
            if recompensa_id > 0:
                rec = await self._fetchone(  # type: ignore[attr-defined]
                    conn, "SELECT * FROM div_recompensas WHERE id = ? AND guild_id = ? AND ativa = 1", (recompensa_id, sub["guild_id"])
                )
                if rec is None:
                    return False, "recompensa_invalida", sub
            meta = int(meta_views) if int(meta_views) > 0 else (int(rec["meta_views"]) if rec is not None else 0)
            imediata = rec is not None and meta <= 0  # recompensa "ao publicar": já nasce esperando a decisão do dono
            estado = "aguardando_recompensa" if imediata else "em_andamento"
            estado_rec = "aguardando_aprovacao" if imediata else ("prevista" if rec is not None else "nenhuma")
            cur = await conn.execute(
                "INSERT INTO div_campanhas (guild_id, user_id, submissao_id, plataforma, url, video_id, publicado_em, inicio, fim, meta_views, "
                "recompensa_id, recompensa_nome, recompensa_tipo, recompensa_valor, estado, estado_recompensa, meta_atingida_em, observacoes, "
                "registrado_por, criada_em) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (sub["guild_id"], sub["user_id"], sub_id, plataforma, url[:300], video_id[:40], publicado_em, publicado_em,
                 regras.fim_da_campanha(publicado_em, dias), meta, rec["id"] if rec is not None else 0, rec["nome"] if rec is not None else "",
                 rec["tipo"] if rec is not None else "", rec["valor"] if rec is not None else 0, estado, estado_rec, agora_s if imediata else 0,
                 regras.limpar_linha(observacoes, regras.MAX_OBS), ator_id, agora_s),
            )
            novo = int(cur.lastrowid or 0)
            await cur.close()
            await conn.execute(
                "UPDATE div_submissoes SET estado = 'publicada', atualizada_em = ? WHERE id = ?", (agora_s, sub_id)
            )
            await self._div_aud(
                conn, int(sub["guild_id"]), ator_id, "publicacao_registrada", "campanha", novo,
                f"sub {sub_id} | {plataforma} | meta {meta} | recompensa {rec['nome'] if rec is not None else 'nenhuma'}", agora_s,
            )
            return True, "", await self._fetchone(conn, "SELECT * FROM div_campanhas WHERE id = ?", (novo,))  # type: ignore[attr-defined]

    # ------------------------------------------------------------------ consultas de campanha
    async def div_campanha(self, campanha_id: int):
        return await self._um("SELECT * FROM div_campanhas WHERE id = ?", (campanha_id,))  # type: ignore[attr-defined]

    async def div_campanha_da_sub(self, sub_id: int):
        return await self._um("SELECT * FROM div_campanhas WHERE submissao_id = ?", (sub_id,))  # type: ignore[attr-defined]

    async def div_campanhas_do_usuario(self, guild_id: int, user_id: int, limite: int = 50):
        """Só as da própria pessoa (filtro SEMPRE pelo user_id de quem clicou)."""
        return await self._todos(  # type: ignore[attr-defined]
            "SELECT * FROM div_campanhas WHERE guild_id = ? AND user_id = ? ORDER BY id DESC LIMIT ?", (guild_id, user_id, limite)
        )

    async def div_campanhas_por_estado(self, guild_id: int, estados: tuple[str, ...], limite: int = 25):
        return await self._todos(  # type: ignore[attr-defined]
            f"SELECT * FROM div_campanhas WHERE guild_id = ? AND estado IN ({_marcas(len(estados))}) ORDER BY fim, id LIMIT ?",
            (guild_id, *estados, limite),
        )

    async def div_campanhas_para_conferir(self, guild_id: int, ts: int, intervalo_s: int, limite: int = 200):
        """Em andamento, ainda no prazo e não conferidas há pelo menos `intervalo_s`."""
        return await self._todos(  # type: ignore[attr-defined]
            "SELECT * FROM div_campanhas WHERE guild_id = ? AND estado = 'em_andamento' AND fim > ? AND ultima_verificacao <= ? "
            "ORDER BY ultima_verificacao LIMIT ?",
            (guild_id, ts, ts - intervalo_s, limite),
        )

    async def div_metricas_da_campanha(self, campanha_id: int, limite: int = 10):
        return await self._todos(  # type: ignore[attr-defined]
            "SELECT * FROM div_metricas WHERE campanha_id = ? ORDER BY id DESC LIMIT ?", (campanha_id, limite)
        )

    async def div_tentativa(self, ids: list[int], ts: Optional[int] = None) -> None:
        """Marca que a Kiza tentou consultar (deu certo ou não): evita bater na plataforma toda hora."""
        if not ids:
            return
        await self._exec(  # type: ignore[attr-defined]
            f"UPDATE div_campanhas SET ultima_verificacao = ? WHERE id IN ({_marcas(len(ids))})", (agora() if ts is None else ts, *ids)
        )

    # ------------------------------------------------------------------ métricas e meta
    async def div_registrar_metrica(
        self, campanha_id: int, views: int, origem: str, fonte: str = "", responsavel_id: int = 0, ts: Optional[int] = None, reavaliar: bool = False
    ) -> dict[str, Any]:
        """Guarda uma leitura de visualizações e, se bateu a meta, muda o estado UMA vez só.
        Devolve {ok, erro, campanha, meta_atingida, no_prazo}. `reavaliar` (só o dono): aceita a evidência mesmo com a campanha expirada
        ou suspensa."""
        agora_s = agora() if ts is None else ts
        views = max(0, int(views))
        if origem not in ("api", "manual"):
            return {"ok": False, "erro": "origem", "campanha": None, "meta_atingida": False, "no_prazo": False}
        async with self._tx() as conn:  # type: ignore[attr-defined]
            c = await self._fetchone(conn, "SELECT * FROM div_campanhas WHERE id = ?", (campanha_id,))  # type: ignore[attr-defined]
            if c is None:
                return {"ok": False, "erro": "inexistente", "campanha": None, "meta_atingida": False, "no_prazo": False}
            no_prazo = agora_s <= int(c["fim"])
            await conn.execute(
                "INSERT INTO div_metricas (campanha_id, views, origem, fonte, responsavel_id, criada_em) VALUES (?, ?, ?, ?, ?, ?)",
                (campanha_id, views, origem, (fonte or "")[:300], responsavel_id, agora_s),
            )
            maior = max(int(c["views_max"]), views)
            await conn.execute(
                "UPDATE div_campanhas SET views_atuais = ?, views_max = ?, metrica_em = ?, metrica_origem = ?, ultima_verificacao = ? WHERE id = ?",
                (views, maior, agora_s, origem, agora_s, campanha_id),
            )
            validos = ("em_andamento", "expirada", "suspensa") if reavaliar else ("em_andamento",)
            atingiu = False
            if c["estado"] in validos and int(c["meta_views"]) > 0 and maior >= int(c["meta_views"]) and (no_prazo or reavaliar):
                tem_rec = int(c["recompensa_id"]) > 0 and c["recompensa_tipo"] != ""
                cur = await conn.execute(
                    f"UPDATE div_campanhas SET estado = ?, estado_recompensa = ?, meta_atingida_em = ? WHERE id = ? AND estado IN ({_marcas(len(validos))})",
                    ("aguardando_recompensa" if tem_rec else "meta_atingida", "aguardando_aprovacao" if tem_rec else "nenhuma", agora_s, campanha_id, *validos),
                )
                atingiu = cur.rowcount == 1
                await cur.close()
            if reavaliar:
                await self._div_aud(conn, int(c["guild_id"]), responsavel_id, "reavaliacao", "campanha", campanha_id, f"{views} visualizações | {fonte}"[:500], agora_s)
            elif origem == "manual":
                await self._div_aud(conn, int(c["guild_id"]), responsavel_id, "metrica_manual", "campanha", campanha_id, f"{views} | {fonte}"[:500], agora_s)
            if atingiu:
                await self._div_aud(conn, int(c["guild_id"]), responsavel_id, "meta_atingida", "campanha", campanha_id, f"{maior} de {c['meta_views']}", agora_s)
            nova = await self._fetchone(conn, "SELECT * FROM div_campanhas WHERE id = ?", (campanha_id,))  # type: ignore[attr-defined]
            return {"ok": True, "erro": "", "campanha": nova, "meta_atingida": atingiu, "no_prazo": no_prazo}

    async def div_expirar_vencidas(self, ts: Optional[int] = None):
        """Campanhas em andamento cujo prazo acabou sem a meta: viram 'expirada' (o histórico fica). Devolve as que expiraram agora."""
        agora_s = agora() if ts is None else ts
        async with self._tx() as conn:  # type: ignore[attr-defined]
            linhas = await self._fetchall(  # type: ignore[attr-defined]
                conn, "SELECT * FROM div_campanhas WHERE estado = 'em_andamento' AND fim <= ?", (agora_s,)
            )
            for c in linhas:
                await conn.execute(
                    "UPDATE div_campanhas SET estado = 'expirada', estado_recompensa = 'nenhuma' WHERE id = ? AND estado = 'em_andamento'", (c["id"],)
                )
                await self._div_aud(conn, int(c["guild_id"]), 0, "campanha_expirada", "campanha", int(c["id"]), f"{c['views_max']} de {c['meta_views']}", agora_s)
            return list(linhas)

    async def div_suspender(self, campanha_id: int, ator_id: int, motivo: str, ts: Optional[int] = None) -> tuple[bool, str]:
        agora_s = agora() if ts is None else ts
        async with self._tx() as conn:  # type: ignore[attr-defined]
            c = await self._fetchone(conn, "SELECT * FROM div_campanhas WHERE id = ?", (campanha_id,))  # type: ignore[attr-defined]
            if c is None:
                return False, "inexistente"
            if c["estado"] not in ("em_andamento", "aguardando_recompensa"):
                return False, "estado_invalido"
            await conn.execute("UPDATE div_campanhas SET estado = 'suspensa' WHERE id = ?", (campanha_id,))
            await self._div_aud(conn, int(c["guild_id"]), ator_id, "campanha_suspensa", "campanha", campanha_id, regras.motivo_limpo(motivo), agora_s)
            return True, ""

    async def div_retomar(self, campanha_id: int, ator_id: int, ts: Optional[int] = None) -> tuple[bool, str, Optional[str]]:
        """Tira da suspensão: volta a esperar a recompensa (se era isso), ou a andar, ou expira se o prazo já passou."""
        agora_s = agora() if ts is None else ts
        async with self._tx() as conn:  # type: ignore[attr-defined]
            c = await self._fetchone(conn, "SELECT * FROM div_campanhas WHERE id = ?", (campanha_id,))  # type: ignore[attr-defined]
            if c is None:
                return False, "inexistente", None
            if c["estado"] != "suspensa":
                return False, "estado_invalido", None
            if c["estado_recompensa"] == "aguardando_aprovacao":
                novo = "aguardando_recompensa"
            elif int(c["fim"]) <= agora_s:
                novo = "expirada"
            else:
                novo = "em_andamento"
            await conn.execute("UPDATE div_campanhas SET estado = ? WHERE id = ?", (novo, campanha_id))
            await self._div_aud(conn, int(c["guild_id"]), ator_id, "campanha_retomada", "campanha", campanha_id, novo, agora_s)
            return True, "", novo

    # ------------------------------------------------------------------ avisos sem repetir
    async def div_campanhas_aguardando_aviso_meta(self):
        return await self._todos(  # type: ignore[attr-defined]
            "SELECT * FROM div_campanhas WHERE estado = 'aguardando_recompensa' AND estado_recompensa = 'aguardando_aprovacao' AND notificado_meta = 0"
        )

    async def div_marcar_aviso_meta(self, campanha_id: int) -> bool:
        """True só na primeira vez (garante UM aviso à equipe por campanha)."""
        return await self._exec(  # type: ignore[attr-defined]
            "UPDATE div_campanhas SET notificado_meta = 1 WHERE id = ? AND notificado_meta = 0", (campanha_id,)
        ) == 1

    async def div_desmarcar_aviso_meta(self, campanha_id: int) -> None:
        """Ninguém recebeu o aviso (sem destino ou falha do Discord): devolve a marca para tentar de novo."""
        await self._exec("UPDATE div_campanhas SET notificado_meta = 0 WHERE id = ?", (campanha_id,))  # type: ignore[attr-defined]

    async def div_campanhas_aguardando_aviso_fim(self):
        return await self._todos("SELECT * FROM div_campanhas WHERE estado = 'expirada' AND aviso_fim = 0")  # type: ignore[attr-defined]

    async def div_marcar_aviso_fim(self, campanha_id: int) -> bool:
        return await self._exec(  # type: ignore[attr-defined]
            "UPDATE div_campanhas SET aviso_fim = 1 WHERE id = ? AND aviso_fim = 0", (campanha_id,)
        ) == 1

    # ------------------------------------------------------------------ recompensa (decisão do dono)
    async def _div_base_kitsune(self, conn: Any, guild_id: int, user_id: int, agora_ms: int) -> int:
        """De onde o prazo novo começa: do que a pessoa já tem (selo atual, compras por PIX, prêmios anteriores) ou de agora."""
        atual = await self._fetchone(conn, "SELECT ate FROM mc_kitsune WHERE guild_id = ? AND user_id = ? AND ativo = 1", (guild_id, user_id))
        pix = await self._fetchone(
            conn, "SELECT COALESCE(MAX(kitsune_ate), 0) AS ate FROM pagamentos WHERE guild_id = ? AND user_id = ? AND tipo = 'kitsune' AND status = 'pago'",
            (guild_id, user_id),
        )
        premios = await self._fetchone(
            conn, "SELECT COALESCE(MAX(kitsune_ate), 0) AS ate FROM div_concessoes WHERE guild_id = ? AND user_id = ?", (guild_id, user_id)
        )
        return max(agora_ms, int(atual["ate"]) if atual is not None else 0, int(pix["ate"]), int(premios["ate"]))

    async def div_decidir_recompensa(
        self, campanha_id: int, aprovar: bool, ator_id: int, motivo: str = "", ts: Optional[int] = None, agora_ms: Optional[int] = None
    ) -> dict[str, Any]:
        """Aprovar ou recusar a recompensa de uma campanha que bateu a meta. Só vale com a campanha esperando a decisão; a concessão é
        UNIQUE por campanha. Devolve {ok, erro, campanha, concessao}. A campanha só vira 'premiada' em div_concessao_aplicada()."""
        agora_s = agora() if ts is None else ts
        agora_ms = agora_s * 1000 if agora_ms is None else agora_ms
        motivo = regras.motivo_limpo(motivo)
        async with self._tx() as conn:  # type: ignore[attr-defined]
            c = await self._fetchone(conn, "SELECT * FROM div_campanhas WHERE id = ?", (campanha_id,))  # type: ignore[attr-defined]
            if c is None:
                return {"ok": False, "erro": "inexistente", "campanha": None, "concessao": None}
            if c["estado"] != "aguardando_recompensa" or c["estado_recompensa"] != "aguardando_aprovacao":
                return {"ok": False, "erro": "estado_invalido", "campanha": c, "concessao": None}
            if not aprovar:
                if len(motivo) < regras.MOTIVO_MIN:
                    return {"ok": False, "erro": "falta_motivo", "campanha": c, "concessao": None}
                await conn.execute("UPDATE div_campanhas SET estado = 'meta_atingida', estado_recompensa = 'recusada' WHERE id = ?", (campanha_id,))
                await self._div_aud(conn, int(c["guild_id"]), ator_id, "recompensa_recusada", "campanha", campanha_id, motivo, agora_s)
                return {"ok": True, "erro": "", "campanha": await self._fetchone(conn, "SELECT * FROM div_campanhas WHERE id = ?", (campanha_id,)), "concessao": None}  # type: ignore[attr-defined]
            base = await self._div_base_kitsune(conn, int(c["guild_id"]), int(c["user_id"]), agora_ms)
            ate = base + int(c["recompensa_valor"]) * regras.DIA_MS
            try:
                await conn.execute(
                    "INSERT INTO div_concessoes (campanha_id, guild_id, user_id, tipo, valor, kitsune_ate, aprovado_por, aprovado_em, observacao) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    (campanha_id, c["guild_id"], c["user_id"], c["recompensa_tipo"], c["recompensa_valor"], ate, ator_id, agora_s, motivo),
                )
            except sqlite3.IntegrityError:
                return {"ok": False, "erro": "duplicada", "campanha": c, "concessao": None}
            await conn.execute("UPDATE div_campanhas SET estado_recompensa = 'aprovada' WHERE id = ?", (campanha_id,))
            await self._div_aud(conn, int(c["guild_id"]), ator_id, "recompensa_aprovada", "campanha", campanha_id, f"{c['recompensa_nome']} | até {ate}", agora_s)
            return {
                "ok": True, "erro": "",
                "campanha": await self._fetchone(conn, "SELECT * FROM div_campanhas WHERE id = ?", (campanha_id,)),  # type: ignore[attr-defined]
                "concessao": await self._fetchone(conn, "SELECT * FROM div_concessoes WHERE campanha_id = ?", (campanha_id,)),  # type: ignore[attr-defined]
            }

    async def div_concessao(self, campanha_id: int):
        return await self._um("SELECT * FROM div_concessoes WHERE campanha_id = ?", (campanha_id,))  # type: ignore[attr-defined]

    async def div_concessao_aplicada(self, campanha_id: int, ts: Optional[int] = None) -> bool:
        """O Kitsune foi mesmo entregue (cargo e selo): só agora a campanha vira 'premiada'. UMA vez."""
        agora_s = agora() if ts is None else ts
        async with self._tx() as conn:  # type: ignore[attr-defined]
            c = await self._fetchone(conn, "SELECT * FROM div_campanhas WHERE id = ?", (campanha_id,))  # type: ignore[attr-defined]
            if c is None or c["estado_recompensa"] != "aprovada":
                return False
            await conn.execute("UPDATE div_concessoes SET aplicado = 1 WHERE campanha_id = ?", (campanha_id,))
            await conn.execute("UPDATE div_campanhas SET estado = 'premiada', estado_recompensa = 'entregue' WHERE id = ?", (campanha_id,))
            await self._div_aud(conn, int(c["guild_id"]), 0, "recompensa_entregue", "campanha", campanha_id, c["recompensa_nome"], agora_s)
            return True

    async def div_concessoes_a_entregar(self, guild_id: int):
        """Aprovadas pelo dono mas ainda não entregues (a Kiza caiu no meio ou o Discord falhou): o dono manda tentar de novo."""
        return await self._todos(  # type: ignore[attr-defined]
            "SELECT c.* FROM div_concessoes c JOIN div_campanhas k ON k.id = c.campanha_id WHERE c.guild_id = ? AND k.estado_recompensa = 'aprovada' ORDER BY c.id",
            (guild_id,),
        )

    # ------------------------------------------------------------------ Kitsune no jogo (vai junto na sincronização da ponte)
    async def div_kitsune_pendentes_jogo(self, guild_id: int, user_id: int):
        return await self._todos(  # type: ignore[attr-defined]
            "SELECT * FROM div_concessoes WHERE guild_id = ? AND user_id = ? AND tipo = 'kitsune_dias' AND jogo_ok = 0 ORDER BY id", (guild_id, user_id)
        )

    async def div_jogo_ok(self, guild_id: int, user_id: int, ids_do_jogo: list[int]) -> int:
        """O jogo confirmou o selo destes prêmios (ids do jogo = ID_JOGO_BASE + id da concessão). Só vale para prêmios da própria pessoa."""
        total = 0
        for i in ids_do_jogo[:50]:
            if i < regras.ID_JOGO_BASE:
                continue
            total += await self._exec(  # type: ignore[attr-defined]
                "UPDATE div_concessoes SET jogo_ok = 1 WHERE id = ? AND guild_id = ? AND user_id = ? AND tipo = 'kitsune_dias'",
                (i - regras.ID_JOGO_BASE, guild_id, user_id),
            )
        return total

    async def div_maior_kitsune_ate(self, guild_id: int, user_id: int) -> int:
        """Fim do prazo mais longo entre os prêmios da divulgação (a compra por PIX usa isto para somar certo)."""
        linha = await self._um(  # type: ignore[attr-defined]
            "SELECT COALESCE(MAX(kitsune_ate), 0) AS ate FROM div_concessoes WHERE guild_id = ? AND user_id = ?", (guild_id, user_id)
        )
        return int(linha["ate"])
