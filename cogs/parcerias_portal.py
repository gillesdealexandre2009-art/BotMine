"""Parte do cog de parcerias que atende o PORTAL DO PARCEIRO (site): checagem ao vivo, envio do pedido, post por parceiro no canal
`parcerias` (com renovação), edição aguardando aprovação e histórico. Sem IA: mensagens prontas e regras fixas.

É um mixin do cog `Parcerias` (usa self.bot, self.rng e os helpers do cog). A API do site (site_api/portal.py) só valida a sessão e
chama estes métodos; a lógica de negócio fica aqui, perto do resto do sistema de parcerias.
"""
from __future__ import annotations

import json
import logging
from typing import Any, Optional

import discord

import config
import textos_parcerias as tp
from database.util import agora
from utils import parcerias as regras
from utils import portal as P
from utils import servidores
from utils.helpers import canal_da_funcao, embed, truncar

log = logging.getLogger("kiza.parcerias.portal")

RENOVAR_MIN_S = 7 * 86400  # o parceiro renova sozinho no máximo 1 vez por semana


def _json(texto: Any) -> dict[str, Any]:
    try:
        v = json.loads(texto or "{}")
    except (TypeError, ValueError):
        return {}
    return v if isinstance(v, dict) else {}


class PortalParcerias:
    # ================================================================== leitura do servidor (com a Kiza ou só pelo convite)
    async def _info_convite(self, texto: str) -> dict[str, Any]:
        """Convite lido DE VERDADE no Discord, com contagens. valido=False se não existe; falha de rede também conta como inválido."""
        codigo = regras.extrair_codigo_convite(texto)
        vazio = {"codigo": codigo or "", "url": regras.url_convite(codigo) if codigo else "", "valido": False, "permanente": False, "guild_id": None, "membros": 0, "online": 0, "verificacao": 0}
        if not codigo:
            return vazio
        try:
            inv = await self.bot.fetch_invite(codigo, with_counts=True)
        except discord.HTTPException:
            return vazio
        g = getattr(inv, "guild", None)
        return {
            **vazio, "valido": True,
            "permanente": getattr(inv, "expires_at", None) is None and not getattr(inv, "temporary", False),
            "guild_id": getattr(g, "id", None), "membros": int(getattr(inv, "approximate_member_count", 0) or 0),
            "online": int(getattr(inv, "approximate_presence_count", 0) or 0),
            "verificacao": int(getattr(getattr(g, "verification_level", 0), "value", getattr(g, "verification_level", 0)) or 0),
        }

    async def portal_dados(self, guild_id: int, rasc: dict[str, Any]) -> tuple[regras.DadosServidor, dict[str, Any]]:
        """Fatos do servidor para a checagem. Com a Kiza lá, vêm do próprio servidor; sem ela, do convite (contagem e idade pelo id do servidor)."""
        guild = self.bot.get_guild(guild_id)
        inv = await self._info_convite(rasc.get("convite") or "") if rasc.get("convite") else await self._info_convite("")
        outro = bool(inv["guild_id"] is not None and inv["guild_id"] != guild_id)
        membros = int(guild.member_count or 0) if guild is not None else inv["membros"]
        criado = discord.utils.snowflake_time(guild_id)
        idade = max(0, (discord.utils.utcnow() - criado).days)
        verificacao = int(getattr(guild.verification_level, "value", guild.verification_level) or 0) if guild is not None else inv["verificacao"]
        canal = guild.get_channel(int(rasc["canal_id"])) if guild is not None and rasc.get("canal_id") else None
        mega = rasc.get("modalidade_pedida") == "mega"
        if guild is None:
            faltas = ["a Kiza ainda não está no servidor"] if mega else []
        elif canal is not None:
            faltas = self.faltas_no_canal(guild, canal)
        else:
            faltas = ["escolha o canal"] if mega else []
        dados = regras.DadosServidor(
            membros=membros, idade_dias=idade, verificacao=verificacao, convite_valido=inv["valido"] and not outro, convite_permanente=inv["permanente"] and not outro,
            permissoes_faltando=faltas, idioma_ptbr=bool(rasc.get("sem_vetos")), sem_vetos=bool(rasc.get("sem_vetos")), equipe_ativa=bool(rasc.get("equipe_ativa")),
        )
        return dados, {"guild": guild, "convite": inv, "outro": outro, "canal": canal}

    async def portal_checagem(self, guild_id: int) -> dict[str, Any]:
        """O que o assistente mostra na etapa de revisão: itens ok/não ok, pontuação, presença da Kiza e canais onde ela pode falar."""
        banco = self.bot.banco
        rasc = (await banco.rascunho_obter(guild_id) or {}).get("dados", {})
        casa = self.guild_casa()
        a = await self.ajustes(casa.id if casa else guild_id)
        modalidade = rasc.get("modalidade_pedida", "normal")
        dados, extra = await self.portal_dados(guild_id, rasc)
        av = regras.avaliar_requisitos(regras.Requisitos.de_ajustes(modalidade, a), dados)
        guild = extra["guild"]
        itens = []
        for i in av.itens:
            ok: Optional[bool] = i.ok
            detalhe = i.detalhe
            if i.chave == "permissoes" and guild is None and modalidade != "mega":
                ok, detalhe = None, "confere depois que a Kiza entrar (opcional na Parceria)"
            elif i.chave == "verificacao" and guild is None and not extra["convite"]["valido"]:
                ok, detalhe = None, "não deu para conferir"
            itens.append({"id": i.chave, "rotulo": i.rotulo, "ok": ok, "detalhe": detalhe})
        canais = []
        if guild is not None:
            for c in list(getattr(guild, "text_channels", []))[:60]:
                canais.append({"id": str(c.id), "nome": c.name, "pode_enviar": not self.faltas_no_canal(guild, c)})
        return {
            "kiza_presente": guild is not None, "convite_valido": dados.convite_valido and dados.convite_permanente, "pontuacao": av.pontuacao,
            "itens": itens, "canais": canais, "membros": dados.membros, "idade_dias": dados.idade_dias,
        }

    # ================================================================== envio do pedido
    async def portal_enviar(self, user_id: int, nome_usuario: str, guild_id: int) -> tuple[int, dict[str, Any]]:
        """Cria o pedido EM ANÁLISE (mesmo registro do /parceria vincular, sem código: o login provou quem é). Devolve (status HTTP, corpo)."""
        banco = self.bot.banco
        if not await banco.ug_gerencia(user_id, guild_id):
            return 403, {"erro": "sem_permissao", "mensagem": "Você precisa ter a permissão Gerenciar Servidor nesse servidor."}
        casa = self.guild_casa()
        if casa is None:
            return 503, {"erro": "sem_casa", "mensagem": "A VULPUS está indisponível agora. Tente de novo daqui a pouco."}
        if guild_id == casa.id:
            return 400, {"erro": "servidor_da_casa", "mensagem": "Esse é o servidor da própria VULPUS."}
        rasc = await banco.rascunho_obter(guild_id)
        if rasc is None:
            return 400, {"erro": "sem_rascunho", "mensagem": "Preencha o assistente antes de enviar."}
        dados = rasc["dados"]
        faltando = P.faltando_para_enviar(dados)
        if faltando:
            return 400, {"erro": "incompleto", "mensagem": "Ainda faltam informações.", "faltando": faltando}
        if await banco.parceria_viva_do_servidor(guild_id) is not None:
            return 409, {"erro": "duplicado", "mensagem": "Esse servidor já tem um pedido ou parceria em andamento."}
        modalidade = dados["modalidade_pedida"]
        a = await self.ajustes(casa.id)
        dados_srv, extra = await self.portal_dados(guild_id, dados)
        guild = extra["guild"]
        if extra["outro"]:
            return 400, {"erro": "convite_outro", "mensagem": "Esse convite é de outro servidor. Use um convite permanente deste servidor."}
        if not (dados_srv.convite_valido and dados_srv.convite_permanente):
            return 400, {"erro": "convite_invalido", "mensagem": "O convite não está válido ou não é permanente. Crie um convite sem validade."}
        if modalidade == "mega":
            if guild is None:
                return 400, {"erro": "kiza_ausente", "mensagem": "Para a Mega Parceria a Kiza precisa estar no seu servidor. Convide-a e tente de novo."}
            if extra["canal"] is None or dados_srv.permissoes_faltando:
                return 400, {"erro": "canal_invalido", "mensagem": "Escolha um canal onde a Kiza consiga enviar mensagens e incorporar links."}
        av = regras.avaliar_requisitos(regras.Requisitos.de_ajustes(modalidade, a), dados_srv)
        linha_ug = next((r for r in await banco.ug_gerenciados(user_id) if int(r["guild_id"]) == guild_id), None)
        icone = (str(guild.icon.url) if guild is not None and getattr(guild, "icon", None) else (linha_ug["icone"] if linha_ug else "")) or ""
        resumo = {**av.como_dict(), "declarado": {"idioma_ptbr": bool(dados.get("sem_vetos")), "sem_vetos": bool(dados.get("sem_vetos")), "equipe_ativa": bool(dados.get("equipe_ativa"))},
                  "membros": dados_srv.membros, "idade_dias": dados_srv.idade_dias, "origem": "portal"}
        campos = dict(
            guild_id=guild_id, nome=dados["nome"][:80], icone=icone, canal_parceiro_id=int(dados["canal_id"]) if dados.get("canal_id") else 0,
            convite_pendente=dados["convite"], descricao_pendente=dados["descricao"], cartao_pendente=json.dumps(P.cartao_do_rascunho(dados), ensure_ascii=False),
            pontuacao=av.pontuacao, resumo=json.dumps(resumo, ensure_ascii=False), membros_base=dados_srv.membros, modalidade_pedida=modalidade,
            kiza_presente=1 if (guild is not None) else 0, nota=truncar(dados.get("contato") or "", 120),
        )
        estado, pid = await banco.parceria_criar_portal(campos, user_id)
        if estado != "ok":
            return 409, {"erro": "duplicado", "mensagem": "Esse servidor já tem um pedido ou parceria em andamento."}
        if guild is not None:
            await banco.servidor_definir(guild_id, servidores.PARCEIRO, guild.name, "portal")
            servidores.definir(guild_id, servidores.PARCEIRO)
        await banco.prospeccao_avancar(pid, ("contatado", "interessado"), "em_analise")
        await banco.phist_add(guild_id, pid, "Pedido enviado. A equipe vai analisar.")
        p = await banco.parceria_obter(pid)
        await self._avisar_equipe_do_pedido(p, nome_usuario, user_id, dados, dados_srv)
        await self._log("🤝 Pedido pelo portal", f"#{pid} **{p['nome']}** ({modalidade}), pontuação {av.pontuacao}%")
        return 200, {"ok": True, "id": pid, "status": "em_analise"}

    async def _imagens_para_equipe(self, cartao: dict[str, Any]) -> list[discord.File]:
        """As imagens do pedido, para a equipe ver antes de aprovar (a imagem só vira pública depois)."""
        import io

        arquivos = []
        for chave, nome in (("banner_id", "banner.webp"), ("logo_id", "logo.webp")):
            ident = cartao.get(chave)
            img = await self.bot.banco.imagem_obter(ident) if ident else None
            if img is not None:
                arquivos.append(discord.File(io.BytesIO(bytes(img["dados"])), filename=nome))
        return arquivos

    async def _avisar_equipe_do_pedido(self, p: Any, nome_usuario: str, user_id: int, dados: dict[str, Any], dados_srv: regras.DadosServidor) -> None:
        from cogs.parcerias import ViewAprovacao  # import tardio: o cog define a view

        canal = await self.canal_equipe()
        if canal is None:
            log.warning("Pedido #%s do portal sem canal da equipe configurado", p["id"])
            return
        e = self._embed_parceria(p, True)
        e.title = f"Parceria #{p['id']} para aprovar — {p['nome']} (pelo portal)"
        e.add_field(name="Quem pediu", value=f"<@{user_id}> ({truncar(nome_usuario, 40)})", inline=False)
        e.add_field(name="Membros", value=str(dados_srv.membros), inline=True)
        e.add_field(name="Idade", value=f"{dados_srv.idade_dias} dias", inline=True)
        if dados.get("texto"):
            e.add_field(name="Apresentação proposta", value=truncar(dados["texto"], 900), inline=False)
        if dados.get("contato"):
            e.add_field(name="Contato", value=truncar(dados["contato"], 200), inline=False)
        arquivos = await self._imagens_para_equipe({"banner_id": dados.get("banner_id"), "logo_id": dados.get("logo_id")})
        if arquivos and arquivos[0].filename == "banner.webp":
            e.set_image(url="attachment://banner.webp")
        e.set_footer(text="A decisão é de uma pessoa da equipe; a pontuação só ajuda.")
        msg, _erro = await self._enviar(canal, embed=e, view=ViewAprovacao(), **({"files": arquivos} if arquivos else {}))
        if msg is not None:
            await self.bot.banco.parceria_atualizar(p["id"], aprovacao_canal_id=canal.id, aprovacao_msg_id=msg.id)

    # ================================================================== cartão público e post por parceiro
    async def aplicar_cartao(self, p: Any) -> Any:
        """Ao APROVAR (pedido, promoção ou edição): o cartão pendente vira o cartão público, as imagens ficam públicas e a descrição/convite valem."""
        banco = self.bot.banco
        pend = _json(p["cartao_pendente"])
        atual = _json(p["cartao"])
        if not pend:
            if not atual:  # pedido vindo do Discord (sem portal): o cartão nasce só da descrição
                atual = {"descricao": p["descricao"], "texto": "", "cor": "#e5731c", "banner_id": None, "logo_id": None, "convite": p["convite"]}
                await banco.parceria_atualizar(p["id"], cartao=json.dumps(atual, ensure_ascii=False))
            return await banco.parceria_obter(p["id"])
        novo = {**atual, **{k: v for k, v in pend.items() if k in ("descricao", "texto", "cor", "banner_id", "logo_id", "convite")}}
        for chave in ("banner_id", "logo_id"):
            if novo.get(chave):
                await banco.imagem_aprovar(novo[chave])
        await banco.parceria_atualizar(p["id"], cartao=json.dumps(novo, ensure_ascii=False), cartao_pendente="{}")
        if p["guild_id"]:  # não acumula lixo no volume: some o que não está em uso (cartão, pendente ou rascunho)
            rasc = (await banco.rascunho_obter(int(p["guild_id"])) or {}).get("dados", {})
            usadas = [novo.get("banner_id"), novo.get("logo_id"), rasc.get("banner_id"), rasc.get("logo_id")]
            await banco.imagens_podar(int(p["guild_id"]), usadas)
        return await banco.parceria_obter(p["id"])

    async def _montar_post(self, p: Any) -> tuple[discord.Embed, str, list[discord.File]]:
        import io

        cartao = _json(p["cartao"])
        texto = cartao.get("texto") or cartao.get("descricao") or p["descricao"] or ""
        e = discord.Embed(title=p["nome"][:256], description=truncar(texto, 3900) or None, color=P.cor_para_int(cartao.get("cor") or "#e5731c"))
        arquivos: list[discord.File] = []
        banner = await self.bot.banco.imagem_obter(cartao["banner_id"]) if cartao.get("banner_id") else None
        logo = await self.bot.banco.imagem_obter(cartao["logo_id"]) if cartao.get("logo_id") else None
        if banner is not None and banner["aprovada"]:
            arquivos.append(discord.File(io.BytesIO(bytes(banner["dados"])), filename="banner.webp"))
            e.set_image(url="attachment://banner.webp")
        if logo is not None and logo["aprovada"]:
            arquivos.append(discord.File(io.BytesIO(bytes(logo["dados"])), filename="logo.webp"))
            e.set_thumbnail(url="attachment://logo.webp")
        elif p["icone"]:
            e.set_thumbnail(url=p["icone"])
        e.set_footer(text=f"{tp.NOME_MODALIDADE[p['modalidade']]} da VULPUS · desde {regras.data_curta(p['aprovado_em'])}" if p["aprovado_em"] else "Parceira da VULPUS")
        convite = cartao.get("convite") or p["convite"] or ""
        return e, convite, arquivos  # o convite vai SOLTO, fora do embed: o Discord desenha o cartão do servidor embaixo

    async def remover_post(self, p: Any) -> None:
        if not (p["post_canal_id"] and p["post_msg_id"]):
            return
        casa = self.guild_casa()
        canal = casa.get_channel(int(p["post_canal_id"])) if casa is not None else None
        if canal is not None:
            try:
                msg = await canal.fetch_message(int(p["post_msg_id"]))
                await msg.delete()
            except discord.HTTPException:
                pass
        await self.bot.banco.parceria_atualizar(p["id"], post_canal_id=0, post_msg_id=0)

    async def publicar_post(self, parceria_id: int, renovar: bool = False) -> tuple[bool, str]:
        """Posta (ou edita) o cartão da parceria no canal `parcerias`. `renovar`: apaga o antigo e posta de novo no fim do canal.
        Sem canal configurado, ou sem permissão, devolve o motivo e avisa a equipe UMA vez; nunca derruba o fluxo de quem chamou."""
        banco = self.bot.banco
        p = await banco.parceria_obter(parceria_id)
        casa = self.guild_casa()
        if p is None or casa is None or p["status"] != "ativa":
            return False, "parceria não está ativa"
        canal = await self._canal_cfg(casa, "parcerias")
        if canal is None:
            canal = await canal_da_funcao(self.bot, casa, "parcerias")
        if canal is None:
            return False, "o canal de parcerias não está configurado"
        e, convite, arquivos = await self._montar_post(p)
        conteudo = convite or None
        quando = agora()
        antigo = None
        if p["post_msg_id"] and p["post_canal_id"] == canal.id:
            try:
                antigo = await canal.fetch_message(int(p["post_msg_id"]))
            except discord.HTTPException:
                antigo = None
        try:
            if antigo is not None and not renovar:
                await antigo.edit(content=conteudo, embeds=[e], attachments=arquivos, allowed_mentions=discord.AllowedMentions.none())
                if p["cartao_nos_dois"]:
                    await self.publicar_post_parceiro(p["id"])  # type: ignore[attr-defined]
                return True, "post atualizado"
            msg = await canal.send(content=conteudo, embed=e, files=arquivos, allowed_mentions=discord.AllowedMentions.none())
        except discord.HTTPException as erro:
            texto = f"{getattr(erro, 'status', '?')}: {truncar(str(getattr(erro, 'text', '') or erro), 100)}"
            if not p["nota"].startswith("post_erro"):
                await banco.parceria_atualizar(p["id"], nota="post_erro: " + texto[:80])
                await self._avisar_equipe(f"Não consegui postar o cartão da parceria #{p['id']} (**{p['nome']}**) em {canal.mention}: {texto}. Confira minhas permissões nesse canal.")
            return False, texto
        if antigo is not None:
            try:
                await antigo.delete()
            except discord.HTTPException:
                pass
        campos = dict(post_canal_id=canal.id, post_msg_id=msg.id, postado_em=quando)
        if renovar:
            campos["renovado_em"] = quando
        if p["nota"].startswith("post_erro"):
            campos["nota"] = ""
        await banco.parceria_atualizar(p["id"], **campos)
        if p["cartao_nos_dois"]:  # renovação nos DOIS servidores (só onde a equipe ligou)
            await self.publicar_post_parceiro(p["id"], renovar=renovar)  # type: ignore[attr-defined]
        return True, "post renovado" if renovar else "post publicado"

    async def renovar_posts_vencidos(self, agora_ts: Optional[int] = None) -> int:
        """Renovação automática: a cada ciclo de revisão (30 dias por padrão) o post é reposto no fim do canal, atualizado."""
        banco = self.bot.banco
        quando = agora() if agora_ts is None else agora_ts
        casa = self.guild_casa()
        if casa is None:
            return 0
        dias = (await self.ajustes(casa.id))["parceria_revisao_dias"]
        n = 0
        for p in await banco.parcerias_ativas():
            ultimo = max(int(p["postado_em"]), int(p["renovado_em"]))
            if ultimo and quando - ultimo >= dias * 86400:
                ok, _ = await self.publicar_post(p["id"], renovar=True)
                n += 1 if ok else 0
            elif not ultimo and p["post_msg_id"] == 0:  # aprovada antes desta função existir: ganha o primeiro post
                ok, _ = await self.publicar_post(p["id"])
                n += 1 if ok else 0
        return n

    # ================================================================== o parceiro mexe na própria parceria (portal)
    async def portal_renovar(self, p: Any) -> tuple[int, dict[str, Any]]:
        if p["status"] != "ativa":
            return 409, {"erro": "status", "mensagem": "Só dá para renovar uma parceria ativa."}
        liberado = max(int(p["renovado_em"]), int(p["postado_em"])) + RENOVAR_MIN_S
        if agora() < liberado:
            return 429, {"erro": "cedo_demais", "mensagem": "Você já renovou há pouco. Dá para renovar de novo na data indicada.", "liberado_em": liberado}
        ok, motivo = await self.publicar_post(p["id"], renovar=True)
        if not ok:
            return 503, {"erro": "falha_post", "mensagem": f"Não consegui repostar agora ({motivo}). A equipe já foi avisada."}
        await self.bot.banco.phist_add(int(p["guild_id"]), p["id"], "Você renovou o cartão no canal de parcerias.")
        return 200, {"ok": True, "liberado_em": agora() + RENOVAR_MIN_S}

    async def portal_editar(self, user_id: int, p: Any, entrada: dict[str, Any]) -> tuple[int, dict[str, Any]]:
        """Edição de parceiro ATIVO/pausado: vira pendente até a equipe aprovar (o que está no ar continua como estava)."""
        from cogs.parcerias import ViewEdicao

        if p["status"] not in ("ativa", "pausada", "em_analise"):
            return 409, {"erro": "status", "mensagem": "Essa parceria não aceita edição agora."}
        atual = _json(p["cartao_pendente"]) or _json(p["cartao"])
        base = {"nome": p["nome"], "convite": atual.get("convite") or p["convite"], "descricao": atual.get("descricao") or p["descricao"], "texto": atual.get("texto", ""),
                "cor": atual.get("cor", "#e5731c"), "banner_id": atual.get("banner_id"), "logo_id": atual.get("logo_id"), "modalidade_pedida": p["modalidade"]}
        permitido = {k: v for k, v in entrada.items() if k in ("descricao", "texto", "cor", "banner_id", "logo_id", "convite")}
        dados, erros = P.validar_rascunho(permitido, base)
        if erros:
            return 400, {"erro": "invalido", "erros": erros}
        if dados["convite"] != (atual.get("convite") or p["convite"]):
            inv = await self._info_convite(dados["convite"])
            if not inv["valido"] or not inv["permanente"] or (inv["guild_id"] not in (None, p["guild_id"])):
                return 400, {"erro": "convite_invalido", "erros": {"convite": "O convite precisa ser válido, permanente e deste servidor."}}
        cartao = {k: dados.get(k) for k in ("descricao", "texto", "cor", "banner_id", "logo_id", "convite")}
        await self.bot.banco.parceria_atualizar(p["id"], cartao_pendente=json.dumps(cartao, ensure_ascii=False), descricao_pendente=dados["descricao"], convite_pendente=dados["convite"])
        if p["status"] != "em_analise":
            novo = await self.bot.banco.parceria_obter(p["id"])
            e = self._embed_parceria(novo, True)
            e.title = f"Edição pedida pelo portal — parceria #{p['id']} — {p['nome']}"
            if dados.get("texto"):
                e.add_field(name="Apresentação proposta", value=truncar(dados["texto"], 900), inline=False)
            arquivos = await self._imagens_para_equipe(cartao)
            if arquivos and arquivos[0].filename == "banner.webp":
                e.set_image(url="attachment://banner.webp")
            canal = await self.canal_equipe()
            if canal is not None:
                msg, _erro = await self._enviar(canal, embed=e, view=ViewEdicao(), **({"files": arquivos} if arquivos else {}))
                if msg is not None:
                    await self.bot.banco.estado_set(f"edicao_msg:{msg.id}", str(p["id"]))
        await self.bot.banco.phist_add(int(p["guild_id"]), p["id"], "Edição enviada. Enquanto a equipe não aprovar, continua valendo o que estava antes.")
        return 200, {"ok": True, "pendente": True}

    async def portal_previa(self, guild_id: int) -> dict[str, Any]:
        """Como o post vai aparecer: usa o cartão pendente, o público ou o rascunho (nessa ordem)."""
        banco = self.bot.banco
        p = await banco.parceria_do_servidor(guild_id)
        rasc = await banco.rascunho_obter(guild_id)
        cartao: dict[str, Any] = {}
        nome = ""
        if p is not None:
            nome = p["nome"]
            cartao = _json(p["cartao_pendente"]) or _json(p["cartao"])
            if not cartao.get("texto") and not cartao.get("descricao"):
                cartao = {"descricao": p["descricao"], "texto": "", "cor": "#e5731c", "convite": p["convite"]}
        if (p is None or p["status"] in ("recusada", "encerrada")) and rasc is not None:
            d = rasc["dados"]
            nome, cartao = d.get("nome", ""), P.cartao_do_rascunho(d)
        def url(ident: Optional[str]) -> Optional[str]:
            return f"/painel/api/parceiros/imagem/{ident}" if ident else None
        return {"embed": {"titulo": nome, "descricao": cartao.get("texto") or cartao.get("descricao") or "", "cor": cartao.get("cor") or "#e5731c",
                          "banner": url(cartao.get("banner_id")), "logo": url(cartao.get("logo_id")), "convite": cartao.get("convite") or ""}}

    async def portal_estatisticas(self, p: Any) -> dict[str, Any]:
        """Só contagens: entradas pelo convite da parceria por mês, divulgações feitas e a próxima agendada."""
        banco = self.bot.banco
        linhas = await banco._todos("SELECT mes, entradas FROM parceria_entradas WHERE parceria_id = ? ORDER BY mes DESC LIMIT 12", (p["id"],))  # type: ignore[attr-defined]
        envios = await banco._um("SELECT COUNT(*) AS n FROM parceria_envios WHERE parceria_id = ?", (p["id"],))  # type: ignore[attr-defined]
        proxima = await banco._um(  # type: ignore[attr-defined]
            "SELECT MIN(proximo_em) AS t FROM parceria_destinos WHERE parceria_id = ? AND pausado = 0 AND proximo_em > 0", (p["id"],)
        )
        destinos = await banco.destinos_da_parceria(p["id"])
        ultimo_erro = await banco._um(  # type: ignore[attr-defined]
            "SELECT erro, criado_em FROM parceria_envios WHERE parceria_id = ? AND resultado = 'erro' ORDER BY id DESC LIMIT 1", (p["id"],)
        )
        return {
            "entradas_mes": [{"mes": r["mes"], "vulpus_no_parceiro": 0, "parceiro_na_vulpus": int(r["entradas"])} for r in linhas],
            "divulgacoes": int(envios["n"]) if envios else 0, "proxima": int(proxima["t"]) if proxima and proxima["t"] else None,
            # estado visível (o que o parceiro vê no portal): por direção, se está funcionando, quando é a próxima e por que pausou
            "destinos": [
                {"direcao": d["direcao"], "rotulo": regras.ROTULO_DIRECAO[d["direcao"]], "pausado": bool(d["pausado"]), "motivo": d["pausa_motivo"] or d["erro_ultimo"] or "",
                 "proxima": int(d["proximo_em"]) or None, "ultimo_envio": int(d["ultimo_envio"]) or None}
                for d in destinos
            ],
            "ultimo_erro": {"texto": ultimo_erro["erro"], "em": int(ultimo_erro["criado_em"])} if ultimo_erro else None,
            "cartao_nos_dois": bool(p["cartao_nos_dois"]), "modalidade": p["modalidade"],
            "canal_kiza_id": str(p["kiza_canal_id"]) if p["kiza_canal_id"] else None, "contrato": self.contrato_dos_canais(),  # type: ignore[attr-defined]
        }
