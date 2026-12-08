"""API pública da Comunidade do site: números ao vivo, rankings, perfis públicos, busca, mural (novidades e transparência) e enquetes.

Regras:
  * só dados REAIS do bot (nada inventado); o que não existe não aparece;
  * privacidade: quem desligou o perfil público em "Minha conta" some dos rankings, da busca e do perfil público. Punições, Caudas e
    dados da conta nunca são públicos;
  * cache curto em memória (60 s; enquetes 15 s) para o site não pesar o banco;
  * votar pelo site segue a regra do Discord: só quem tem o selo Kitsune vota, um voto por pessoa (pode trocar até o fim), e a
    mensagem da enquete no Discord é atualizada.
"""
from __future__ import annotations

import json
import logging
import re
import time
from typing import TYPE_CHECKING, Any, Awaitable, Callable, Optional

import discord
from aiohttp import web

import textos
from utils.helpers import nivel_por_xp, rank_do_nivel
from utils.placares_fmt import formatar_duracao, limpar_nome, nome_exibicao

if TYPE_CHECKING:  # pragma: no cover
    from main import Kiza
    from site_api import Painel

log = logging.getLogger("kiza.comunidade")

TOP = 25
TTL = 60.0
TTL_ENQUETES = 15.0
TIPOS_RANKING = {
    "nivel": "Nível (XP)",
    "tempo": "Tempo de jogo",
    "sessao": "Maior sessão",
    "call": "Tempo em call",
    "duelos": "Duelos (ELO)",
    "abates": "Kills PvP",
}
_DATA_MC = re.compile(r"mc_(\d{4})_(\d{2})_(\d{2})")


def duracao_curta(seg: int) -> str:
    """Mesma formatação dos placares do Discord (utils/placares_fmt.py): '45min', '3h20', '2d 5h'."""
    return formatar_duracao(seg)


class Comunidade:
    def __init__(self, bot: "Kiza", painel: "Painel") -> None:
        self.bot, self.painel = bot, painel
        self._cache: dict[str, tuple[float, Any]] = {}

    # ------------------------------------------------------------------ utilidades
    async def _em_cache(self, chave: str, ttl: float, fazer: Callable[[], Awaitable[Any]]) -> Any:
        agora = time.monotonic()
        achado = self._cache.get(chave)
        if achado and agora - achado[0] < ttl:
            return achado[1]
        valor = await fazer()
        self._cache[chave] = (agora, valor)
        if len(self._cache) > 400:
            self._cache = {k: v for k, v in self._cache.items() if agora - v[0] < ttl * 3}
        return valor

    async def _privados(self, gid: int) -> set[int]:
        linhas = await self.bot.banco._todos("SELECT user_id FROM site_preferencias WHERE guild_id = ? AND publico = 0", (gid,))
        return {int(r["user_id"]) for r in linhas}

    async def _vinculos(self, gid: int) -> dict[str, Any]:
        """nick normalizado → vínculo (para ligar ranking do jogo a uma pessoa do Discord)."""
        return {str(v["mc_nome_norm"]): v for v in await self.bot.banco._todos("SELECT * FROM mc_vinculos WHERE guild_id = ?", (gid,))}

    @staticmethod
    def _pessoa(guild: discord.Guild, uid: int, nick: str = "") -> Optional[dict[str, Any]]:
        m = guild.get_member(uid)
        if m is None:
            return None
        return {"nome": nome_exibicao(m.display_name, nick, escapar=False), "avatar": str(m.display_avatar.url), "id": str(uid), "nick": nick}

    def _guild(self) -> Optional[discord.Guild]:
        return self.painel.guild()

    async def _kitsunes(self, guild: discord.Guild) -> set[int]:
        import config

        cid = await self.bot.banco.get_config_int(guild.id, "cargo_kitsune") or config.CARGO_KITSUNE_PADRAO
        cargo = guild.get_role(cid)
        return {m.id for m in cargo.members} if cargo is not None else set()

    def json(self, dados: Any, status: int = 200) -> web.Response:
        return self.painel.json(dados, status)

    def _limite(self, request: web.Request) -> bool:
        return self.painel.limite_api.permitir(self.painel.ip(request))

    # ------------------------------------------------------------------ rankings
    async def _ranking(self, tipo: str, guild: discord.Guild) -> list[dict[str, Any]]:
        b = self.bot.banco
        gid = guild.id
        privados = await self._privados(gid)
        kit = await self._kitsunes(guild)
        itens: list[dict[str, Any]] = []

        def por(uid: int, valor: str, detalhe: str = "", nick: str = "") -> None:
            if uid in privados:
                return
            p = self._pessoa(guild, uid, nick)
            if p is None:
                return
            itens.append({**p, "valor": valor, "detalhe": detalhe, "kitsune": uid in kit})

        if tipo == "nivel":
            for r in await b._todos("SELECT user_id, xp FROM perfis WHERE guild_id = ? AND xp > 0 ORDER BY xp DESC, user_id LIMIT ?", (gid, TOP * 3)):
                nivel, _, _ = nivel_por_xp(int(r["xp"]))
                emoji, rank = rank_do_nivel(nivel)
                por(int(r["user_id"]), f"Nv {nivel}", f"{emoji} {rank}")
                if len(itens) >= TOP:
                    break
        elif tipo == "call":
            linhas_voz = await b.voz_ranking(gid, TOP * 3)
            vinculos_voz = await b.mc_vinculos_por_usuarios(gid, [r["user_id"] for r in linhas_voz])
            for r in linhas_voz:
                uid = int(r["user_id"])
                valor = duracao_curta(int(r["minutos"]) * 60)
                if guild.get_member(uid) is None and uid in vinculos_voz and uid not in privados:
                    # saiu do servidor mas tinha conta ligada: aparece pelo nick do Minecraft (igual ao placar do Discord)
                    nick = limpar_nome(vinculos_voz[uid]["mc_nome"])
                    itens.append({"nome": nick, "avatar": "", "id": "", "nick": nick, "valor": valor, "detalhe": "", "kitsune": False})
                else:
                    por(uid, valor)
                if len(itens) >= TOP:
                    break
        else:
            vinc = await self._vinculos(gid)
            if tipo in ("tempo", "sessao"):
                coluna = "total_s" if tipo == "tempo" else "maior_s"
                linhas = [(r["nome_norm"], r["nome"], duracao_curta(int(r[coluna])), "") for r in await b.mc_tempo_ranking(gid, coluna, TOP * 3)]
            elif tipo == "duelos":
                linhas = [(r["nome_norm"], r["nome"], f"{r['elo']} ELO", f"{r['divisao']} · {r['v']}V {r['d']}D") for r in await b.duelos_ranking(gid, TOP * 3)]
            elif tipo == "abates":
                linhas = [(r["nome_norm"], r["nome"], f"{r['kills']}", f"{r['mortes']} morte(s)") for r in await b.abates_ranking(gid, TOP * 3)]
            else:
                return []
            for norm, nome, valor, detalhe in linhas:
                v = vinc.get(str(norm))
                if v is not None:
                    uid = int(v["user_id"])
                    if uid in privados:
                        continue
                    p = self._pessoa(guild, uid, str(nome))
                    if p is not None:
                        itens.append({**p, "valor": valor, "detalhe": detalhe, "kitsune": uid in kit})
                        if len(itens) >= TOP:
                            break
                        continue
                # sem conta ligada: aparece só o nick do jogo (o mesmo dado que o Discord já mostra nos placares)
                itens.append({"nome": limpar_nome(nome), "avatar": "", "id": "", "nick": limpar_nome(nome), "valor": valor, "detalhe": detalhe, "kitsune": False})
                if len(itens) >= TOP:
                    break
        for i, it in enumerate(itens, 1):
            it["pos"] = i
        return itens

    async def rankings(self, request: web.Request) -> web.Response:
        if not self._limite(request):
            return self.json({"ok": False, "erro": "muitos_pedidos"}, 429)
        tipo = request.query.get("tipo", "nivel")
        if tipo not in TIPOS_RANKING:
            return self.json({"ok": False, "erro": "tipo_invalido"}, 400)
        guild = self._guild()
        if guild is None:
            return self.json({"ok": False, "erro": "servidor"}, 503)
        itens = await self._em_cache(f"rank:{tipo}", TTL, lambda: self._ranking(tipo, guild))
        return self.json({"ok": True, "tipo": tipo, "titulo": TIPOS_RANKING[tipo], "tipos": TIPOS_RANKING, "itens": itens})

    # ------------------------------------------------------------------ resumo (home e topo da comunidade)
    async def _resumo(self, guild: discord.Guild) -> dict[str, Any]:
        b = self.bot.banco
        gid = guild.id
        ponte = self.bot.get_cog("Ponte")
        st = getattr(ponte, "status", None) or {}
        import config

        online = st.get("ts", 0) > 0 and (time.time() - st.get("ts", 0)) < config.MC_STATUS_VALIDADE
        privados = await self._privados(gid)
        vinc = await self._vinculos(gid)
        nomes_online = []
        for nome in (st.get("online", []) if online else [])[:24]:
            v = vinc.get(" ".join(str(nome).casefold().split()))
            if v is not None and int(v["user_id"]) in privados:
                continue
            nomes_online.append(str(nome))

        async def contar(sql: str) -> int:
            r = await b._um(sql, (gid,))
            return int(r["n"]) if r else 0

        destaques = {}
        for tipo in ("nivel", "duelos", "abates"):
            destaques[tipo] = (await self._em_cache(f"rank:{tipo}", TTL, lambda t=tipo: self._ranking(t, guild)))[:3]
        novidade = None
        if textos.CHANGELOG_MC:
            cid, titulo, _ = textos.CHANGELOG_MC[0]
            novidade = {"titulo": titulo, "data": _data_mc(cid)}
        abertas = await contar("SELECT COUNT(*) AS n FROM votacoes WHERE guild_id = ? AND encerrada = 0 AND encerra_em > strftime('%s','now')")
        return {
            "membros": guild.member_count or 0,
            "contas_ligadas": await contar("SELECT COUNT(*) AS n FROM mc_vinculos WHERE guild_id = ?"),
            "jogadores": await contar("SELECT COUNT(*) AS n FROM mc_tempo WHERE guild_id = ?"),
            "servidor_online": bool(online),
            "online": len(st.get("online", []) if online else []),
            "online_nomes": nomes_online,
            "maximo": st.get("max", 0) if online else 0,
            "destaques": destaques,
            "novidade": novidade,
            "enquetes_abertas": abertas,
        }

    async def resumo(self, request: web.Request) -> web.Response:
        if not self._limite(request):
            return self.json({"ok": False, "erro": "muitos_pedidos"}, 429)
        guild = self._guild()
        if guild is None:
            return self.json({"ok": False, "erro": "servidor"}, 503)
        return self.json({"ok": True, **(await self._em_cache("resumo", TTL, lambda: self._resumo(guild)))})

    # ------------------------------------------------------------------ THE THREE CROWNS (reis das dimensões)
    async def reis(self, request: web.Request) -> web.Response:
        """Os três reis, o desde-quando do sistema e o Legacy of Kings. Só dado real do banco (sem rei = null)."""
        if not self._limite(request):
            return self.json({"ok": False, "erro": "muitos_pedidos"}, 429)
        guild = self._guild()
        cog = self.bot.get_cog("Reis")
        if guild is None or cog is None:
            return self.json({"ok": False, "erro": "servidor"}, 503)
        dados = await self._em_cache("reis", 20.0, lambda: cog.dados_publicos(guild))  # type: ignore[attr-defined]
        return self.json({"ok": True, **dados})

    async def reis_skin(self, request: web.Request) -> web.Response:
        """A skin (PNG 64x64) que um REI ATUAL enviou. Qualquer outro nome dá 404: a rota não serve de depósito público de skins."""
        if not self._limite(request):
            return self.json({"ok": False, "erro": "muitos_pedidos"}, 429)
        guild = self._guild()
        nome = (request.query.get("nome") or "")[:40]
        if guild is None or not nome:
            return self.json({"ok": False, "erro": "nao_achei"}, 404)
        banco = self.bot.banco
        norm = banco.norm_mc(nome)
        estado = await banco.rei_estado(guild.id)
        if not any(r["nome_norm"] == norm for r in estado.values()):
            return self.json({"ok": False, "erro": "nao_achei"}, 404)
        v = await banco.mc_vinculo_por_nome(guild.id, nome)
        if v is not None and int(v["user_id"]) in await self._privados(guild.id):
            return self.json({"ok": False, "erro": "nao_achei"}, 404)
        png = await banco.rei_skin_obter(guild.id, nome)
        if png is None:
            return self.json({"ok": False, "erro": "nao_achei"}, 404)
        return web.Response(body=png, content_type="image/png", headers={"Cache-Control": "public, max-age=300", "X-Content-Type-Options": "nosniff", **self.painel.cors()})

    # ------------------------------------------------------------------ perfil público e busca
    async def _perfil(self, guild: discord.Guild, uid: int, nick: str) -> Optional[dict[str, Any]]:
        b = self.bot.banco
        gid = guild.id
        vinculo = await b.mc_vinculo_de_usuario(gid, uid) if uid else await b.mc_vinculo_por_nome(gid, nick)
        if vinculo is not None:
            uid = int(vinculo["user_id"])
            nick = str(vinculo["mc_nome"])
        if uid and not await b.site_publico(gid, uid):
            return {"privado": True}
        pessoa = self._pessoa(guild, uid, nick) if uid else None
        if uid and pessoa is None:
            return None
        if not uid:
            # só o nick do jogo (sem conta ligada): só aparece se houver dado público do jogo
            if not await b.mc_tempo_de(gid, nick) and not await b.duelo_de_jogador(gid, "", nick) and not await b.abates_de(gid, nick):
                return None
            pessoa = {"nome": nick, "avatar": "", "id": "", "nick": nick}
        perfil_xp = await b.obter_perfil(gid, uid) if uid else None
        out: dict[str, Any] = {"privado": False, **pessoa, "kitsune": False, "equipe": "", "desde": None, "nivel": None}
        if uid:
            from utils.permissoes import nivel_do_membro

            m = guild.get_member(uid)
            out["kitsune"] = uid in await self._kitsunes(guild)
            if isinstance(m, discord.Member):
                n = await nivel_do_membro(self.bot, m)
                out["equipe"] = {1: "Helper", 2: "Staff", 3: "Admin"}.get(n, "")
                out["desde"] = int(m.joined_at.timestamp()) if m.joined_at else None
            if perfil_xp is not None:
                nivel, xp_no, xp_prox = nivel_por_xp(int(perfil_xp["xp"]))
                emoji, rank = rank_do_nivel(nivel)
                out["nivel"] = {"nivel": nivel, "rank": rank, "emoji": emoji, "xp": int(perfil_xp["xp"]), "no_nivel": xp_no, "proximo": xp_prox}
            voz = await b._um("SELECT minutos FROM voz_tempo WHERE guild_id = ? AND user_id = ?", (gid, uid))
            out["call_s"] = int(voz["minutos"]) * 60 if voz else 0
        if nick:
            t = await b.mc_tempo_de(gid, nick)
            out["minecraft"] = {"nick": nick, "tempo_total_s": int(t["total_s"]) if t else 0, "maior_sessao_s": int(t["maior_s"]) if t else 0}
            d = await b.duelo_de_jogador(gid, str(vinculo["mc_id"]) if vinculo is not None else "", nick)
            out["duelos"] = {"divisao": d["divisao"], "elo": int(d["elo"]), "v": int(d["v"]), "d": int(d["d"])} if d else None
            a = await b.abates_de(gid, nick)
            out["abates"] = {"kills": int(a["kills"]), "mortes": int(a["mortes"])} if a else None
        # posições nos rankings (dos que já estão em cache ou são montados agora)
        posicoes = {}
        for tipo in TIPOS_RANKING:
            lista = await self._em_cache(f"rank:{tipo}", TTL, lambda t=tipo: self._ranking(t, guild))
            for it in lista:
                if (uid and it["id"] == str(uid)) or (not uid and it["nick"] and it["nick"].casefold() == nick.casefold()):
                    posicoes[tipo] = it["pos"]
                    break
        out["posicoes"] = posicoes
        return out

    async def jogador(self, request: web.Request) -> web.Response:
        if not self._limite(request):
            return self.json({"ok": False, "erro": "muitos_pedidos"}, 429)
        guild = self._guild()
        if guild is None:
            return self.json({"ok": False, "erro": "servidor"}, 503)
        uid_txt = request.query.get("id", "").strip()
        nick = request.query.get("nick", "").strip()[:40]
        if uid_txt and not uid_txt.isdigit():
            return self.json({"ok": False, "erro": "pedido_invalido"}, 400)
        uid = int(uid_txt) if uid_txt else 0
        if not uid and len(nick) < 2:
            return self.json({"ok": False, "erro": "pedido_invalido"}, 400)
        p = await self._em_cache(f"perfil:{uid}:{nick.casefold()}", TTL, lambda: self._perfil(guild, uid, nick))
        if p is None:
            return self.json({"ok": False, "erro": "nao_encontrado"}, 404)
        if p.get("privado"):
            return self.json({"ok": False, "erro": "privado"}, 403)
        return self.json({"ok": True, **p})

    async def busca(self, request: web.Request) -> web.Response:
        if not self._limite(request):
            return self.json({"ok": False, "erro": "muitos_pedidos"}, 429)
        q = " ".join(request.query.get("q", "").casefold().split())[:32]
        if len(q) < 2:
            return self.json({"ok": True, "itens": []})
        guild = self._guild()
        if guild is None:
            return self.json({"ok": False, "erro": "servidor"}, 503)
        privados = await self._privados(guild.id)
        vinc = await self._vinculos(guild.id)
        por_uid = {int(v["user_id"]): str(v["mc_nome"]) for v in vinc.values()}
        achados: list[dict[str, Any]] = []
        vistos: set[int] = set()
        for v in vinc.values():  # primeiro: nick do jogo
            if q in str(v["mc_nome_norm"]):
                uid = int(v["user_id"])
                p = self._pessoa(guild, uid, str(v["mc_nome"])) if uid not in privados else None
                if p:
                    achados.append(p)
                    vistos.add(uid)
            if len(achados) >= 10:
                break
        if len(achados) < 10:
            for m in guild.members:  # depois: nome no Discord (só de quem ligou a conta ou tem algum dado)
                if m.bot or m.id in vistos or m.id in privados or q not in m.display_name.casefold():
                    continue
                achados.append({"nome": m.display_name, "avatar": str(m.display_avatar.url), "id": str(m.id), "nick": por_uid.get(m.id, "")})
                if len(achados) >= 10:
                    break
        return self.json({"ok": True, "itens": achados})

    # ------------------------------------------------------------------ mural
    async def _mural(self, guild: discord.Guild) -> dict[str, Any]:
        jogo = [{"titulo": t, "texto": x, "data": _data_mc(i)} for i, t, x in textos.CHANGELOG_MC[:8]]
        bot = [{"versao": v, "titulo": t, "itens": list(itens)} for v, t, itens in textos.CHANGELOG[:6]]
        from cogs.transparencia import CATEGORIAS, SITUACAO

        transp = [
            {
                "id": int(r["id"]), "titulo": r["titulo"], "categoria": CATEGORIAS.get(r["categoria"], r["categoria"]), "situacao": SITUACAO.get(r["situacao"], r["situacao"]),
                "contexto": r["contexto"], "decisao": r["decisao"], "justificativa": r["justificativa"], "referencias": r["referencias"], "data": int(r["criado_em"]),
            }
            for r in await self.bot.banco.transp_listar(guild.id, 0, 10)
        ]
        return {"jogo": jogo, "bot": bot, "transparencia": transp}

    async def mural(self, request: web.Request) -> web.Response:
        if not self._limite(request):
            return self.json({"ok": False, "erro": "muitos_pedidos"}, 429)
        guild = self._guild()
        if guild is None:
            return self.json({"ok": False, "erro": "servidor"}, 503)
        return self.json({"ok": True, **(await self._em_cache("mural", TTL, lambda: self._mural(guild)))})

    # ------------------------------------------------------------------ emojis do servidor (para o jogo mostrar como glyph)
    async def emojis(self, request: web.Request) -> web.Response:
        """Lista pública dos emojis do servidor (id, nome, animado). As imagens são do CDN público do Discord; com isto, a folha de
        glyphs do Minecraft (addon/tools/emojis_mc.py --api) é gerada sem precisar do token do bot."""
        if not self._limite(request):
            return self.json({"ok": False, "erro": "muitos_pedidos"}, 429)
        guild = self._guild()
        if guild is None:
            return self.json({"ok": False, "erro": "servidor"}, 503)

        async def montar() -> list[dict[str, Any]]:
            return [{"id": str(e.id), "name": e.name, "animated": bool(e.animated), "available": bool(e.available)} for e in guild.emojis]

        return self.json({"ok": True, "emojis": await self._em_cache("emojis", 600, montar)})

    # ------------------------------------------------------------------ enquetes
    async def _enquetes(self, gid: int) -> dict[str, Any]:
        b = self.bot.banco
        agora_s = int(time.time())

        async def montar(v: Any) -> dict[str, Any]:
            opcoes = json.loads(v["opcoes"])
            cont = await b.votos_contagem(int(v["id"]))
            total = sum(cont.values())
            return {
                "id": int(v["id"]), "titulo": v["titulo"], "encerra_em": int(v["encerra_em"]), "total": total,
                "opcoes": [{"texto": o, "votos": cont.get(i, 0)} for i, o in enumerate(opcoes)],
            }

        abertas = await b._todos("SELECT * FROM votacoes WHERE guild_id = ? AND encerrada = 0 AND encerra_em > ? ORDER BY encerra_em LIMIT 10", (gid, agora_s))
        fechadas = await b._todos("SELECT * FROM votacoes WHERE guild_id = ? AND (encerrada = 1 OR encerra_em <= ?) ORDER BY id DESC LIMIT 5", (gid, agora_s))
        return {"abertas": [await montar(v) for v in abertas], "encerradas": [await montar(v) for v in fechadas]}

    async def enquetes(self, request: web.Request) -> web.Response:
        if not self._limite(request):
            return self.json({"ok": False, "erro": "muitos_pedidos"}, 429)
        guild = self._guild()
        if guild is None:
            return self.json({"ok": False, "erro": "servidor"}, 503)
        dados = await self._em_cache("enquetes", TTL_ENQUETES, lambda: self._enquetes(guild.id))
        extra: dict[str, Any] = {"logado": False, "pode_votar": False, "meus_votos": {}}
        s = await self.painel.sessao(request)
        if s is not None:
            uid = int(s["user_id"])
            extra["logado"] = True
            extra["pode_votar"] = uid in await self._kitsunes(guild)
            ids = [e["id"] for e in dados["abertas"]]
            if ids:
                marcas = ",".join("?" * len(ids))
                votos = await self.bot.banco._todos(f"SELECT votacao_id, opcao FROM votos WHERE user_id = ? AND votacao_id IN ({marcas})", (uid, *ids))
                extra["meus_votos"] = {str(r["votacao_id"]): int(r["opcao"]) for r in votos}
        return self.json({"ok": True, **dados, **extra})

    async def votar(self, request: web.Request) -> web.Response:
        if not self._limite(request):
            return self.json({"ok": False, "erro": "muitos_pedidos"}, 429)
        s = await self.painel.sessao(request)
        if s is None:
            return self.json({"ok": False, "erro": "sem_sessao"}, 401)
        guild = self._guild()
        if guild is None:
            return self.json({"ok": False, "erro": "servidor"}, 503)
        try:
            corpo = await request.json()
            vid, opcao = int(corpo.get("id")), int(corpo.get("opcao"))
        except Exception:
            return self.json({"ok": False, "erro": "pedido_invalido"}, 400)
        uid = int(s["user_id"])
        if uid not in await self._kitsunes(guild):
            return self.json({"ok": False, "erro": "so_kitsune"}, 403)
        v = await self.bot.banco.votacao_obter(vid)
        if v is None or int(v["guild_id"]) != guild.id:
            return self.json({"ok": False, "erro": "inexistente"}, 404)
        r = await self.bot.banco.votar(vid, uid, opcao)
        if r in ("encerrada", "inexistente"):
            return self.json({"ok": False, "erro": r}, 409)
        self._cache.pop("enquetes", None)
        if r in ("ok", "mudou"):
            await self._atualizar_discord(guild, vid)
        return self.json({"ok": True, "resultado": r})

    async def _atualizar_discord(self, guild: discord.Guild, vid: int) -> None:
        """A mensagem da enquete no Discord mostra a contagem nova (igual a quando se vota por lá)."""
        try:
            from cogs.kitsune_extras import embed_votacao, view_votacao

            v = await self.bot.banco.votacao_obter(vid)
            canal = guild.get_channel(int(v["canal_id"]))
            if not isinstance(canal, discord.TextChannel) or not int(v["mensagem_id"]):
                return
            opcoes = json.loads(v["opcoes"])
            cog = self.bot.get_cog("KitsuneExtras")
            enquete = await cog._eh_enquete(guild, int(v["canal_id"])) if cog is not None else False  # type: ignore[attr-defined]
            msg = canal.get_partial_message(int(v["mensagem_id"]))
            await msg.edit(embed=embed_votacao(v["titulo"], opcoes, await self.bot.banco.votos_contagem(vid), int(v["encerra_em"]), False, enquete), view=view_votacao(vid, opcoes))
        except Exception:
            log.warning("Não consegui atualizar a enquete %s no Discord", vid, exc_info=True)


def _data_mc(cid: str) -> Optional[str]:
    m = _DATA_MC.match(cid or "")
    return f"{m.group(3)}/{m.group(2)}/{m.group(1)}" if m else None


def registrar(app: web.Application, bot: "Kiza", painel: "Painel") -> Comunidade:
    c = Comunidade(bot, painel)
    app.add_routes(
        [
            web.get("/painel/api/publico/resumo", c.resumo),
            web.get("/painel/api/publico/rankings", c.rankings),
            web.get("/painel/api/publico/jogador", c.jogador),
            web.get("/painel/api/publico/busca", c.busca),
            web.get("/painel/api/publico/mural", c.mural),
            web.get("/painel/api/publico/enquetes", c.enquetes),
            web.get("/painel/api/publico/emojis", c.emojis),
            web.get("/painel/api/publico/reis", c.reis),
            web.get("/painel/api/publico/reis/skin", c.reis_skin),
            web.post("/painel/api/enquetes/votar", c.votar),
            web.options("/painel/api/publico/{qualquer}", painel.preflight),
            web.options("/painel/api/enquetes/{qualquer}", painel.preflight),
        ]
    )
    return c
