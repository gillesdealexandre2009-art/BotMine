"""Painel da Kiza: seletores reais (canais, cargos, membros) e o editor de embeds (validação com os limites do Discord, salvar, publicar). Sem rede."""
import json
from types import SimpleNamespace

import discord

from parcerias_fakes import ADMIN_PARC, PARC1, FakeMembro
from test_portal_api import rodar, sessao
from utils import embed_kiza as EK


# ------------------------------------------------------------------ regras puras dos embeds
def test_validacao_usa_os_limites_do_discord():
    limpo, erros = EK.validar({"titulo": "Oi", "descricao": "texto", "cor": "#ABCDEF", "campos": [{"nome": "a", "valor": "b", "lado_a_lado": True}]})
    assert not erros and limpo["cor"] == "#abcdef" and limpo["campos"][0]["lado_a_lado"] is True
    _l, erros = EK.validar({"titulo": "x" * 257, "descricao": "y" * 4097})
    assert "titulo" in erros and "descricao" in erros
    _l, erros = EK.validar({"descricao": "a", "campos": [{"nome": "n", "valor": "v"}] * 26})
    assert "campos" in erros
    _l, erros = EK.validar({"descricao": "a", "campos": [{"nome": "", "valor": "v"}]})
    assert "campos.0" in erros
    _l, erros = EK.validar({"descricao": "a", "cor": "vermelho"})
    assert "cor" in erros
    _l, erros = EK.validar({})
    assert erros == {"vazio": "o embed está vazio"}


def test_validacao_so_aceita_https_e_nao_deixa_ficar_sem_o_texto_do_icone():
    for campo in ("imagem", "thumbnail"):
        _l, erros = EK.validar({"descricao": "a", campo: "http://exemplo.com/a.png"})
        assert campo in erros
        _l, erros = EK.validar({"descricao": "a", campo: "javascript:alert(1)"})
        assert campo in erros
    limpo, erros = EK.validar({"descricao": "a", "imagem": "https://exemplo.com/a.png", "titulo": "t", "titulo_url": "https://exemplo.com"})
    assert not erros and limpo["imagem"] == "https://exemplo.com/a.png"
    _l, erros = EK.validar({"descricao": "a", "autor": {"icone": "https://exemplo.com/i.png"}})
    assert "autor.nome" in erros
    _l, erros = EK.validar({"descricao": "a", "titulo_url": "https://exemplo.com"})
    assert "titulo" in erros


def test_soma_dos_textos_nao_passa_de_6000():
    _l, erros = EK.validar({"descricao": "a" * 4000, "campos": [{"nome": "n", "valor": "v" * 1000}, {"nome": "n", "valor": "v" * 1000}, {"nome": "n", "valor": "v" * 100}]})
    assert "total" in erros


def test_variaveis_e_montagem_do_embed():
    assert EK.trocar_variaveis("Oi {user}, bem-vindo ao {server}! Somos {count}. {outra}", {"{user}": "@Ana", "{server}": "Toca", "{count}": "7"}) == "Oi @Ana, bem-vindo ao Toca! Somos 7. {outra}"
    limpo, _ = EK.validar({"titulo": "Bem-vindo, {username}", "descricao": "Você é o {count}º", "cor": "#ff0000", "campos": [{"nome": "Servidor", "valor": "{server}", "lado_a_lado": True}],
                           "rodape": {"texto": "{server}"}, "timestamp": True, "autor": {"nome": "Kiza"}, "thumbnail": "https://exemplo.com/t.png"})
    e = EK.montar(limpo, {"{username}": "Ana", "{count}": "10", "{server}": "Toca"})
    assert e.title == "Bem-vindo, Ana" and e.description == "Você é o 10º" and e.colour.value == 0xFF0000
    assert e.fields[0].value == "Toca" and e.fields[0].inline is True and e.footer.text == "Toca" and e.timestamp is not None and e.author.name == "Kiza"


# ------------------------------------------------------------------ API: seletores com dados reais
def montar_servidor(cen):
    """Dá ao servidor falso canais, cargos e membros de verdade (objetos no formato do discord.py)."""
    perm_ok = SimpleNamespace(view_channel=True, send_messages=True, embed_links=True)
    perm_sem_enviar = SimpleNamespace(view_channel=True, send_messages=False, embed_links=True)
    perm_invisivel = SimpleNamespace(view_channel=False, send_messages=False, embed_links=False)

    def canal(cid, nome, tipo, perms, cat="Geral", pos=0):
        return SimpleNamespace(id=cid, name=nome, type=tipo, category=SimpleNamespace(name=cat) if cat else None, position=pos, permissions_for=lambda _m, p=perms: p,
                               async_enviados=[])

    enviados = []

    async def send(**kw):
        enviados.append(kw)
        return SimpleNamespace(jump_url="https://discord.com/channels/1/2/3", id=999)

    c_chat = canal(21, "chat", discord.ChannelType.text, perm_ok, "Comunidade", 1)
    c_chat.send = send
    c_leitura = canal(22, "regras", discord.ChannelType.text, perm_sem_enviar, "Comunidade", 0)
    c_voz = canal(23, "sala", discord.ChannelType.voice, perm_ok, "Voz", 0)
    c_oculto = canal(24, "staff", discord.ChannelType.text, perm_invisivel, "Staff", 0)
    c_cat = canal(25, "Comunidade", discord.ChannelType.category, perm_ok, "", 0)
    cen.p1.channels = [c_chat, c_leitura, c_voz, c_oculto, c_cat]
    cen.p1.canais = {c.id: c for c in cen.p1.channels}  # o FakeGuild resolve por .canais
    cen.p1.me = SimpleNamespace(top_role=SimpleNamespace(position=5), guild_permissions=SimpleNamespace(manage_roles=True))
    cor = lambda v: SimpleNamespace(value=v)  # noqa: E731
    cen.p1.roles = [
        SimpleNamespace(id=1, name="@everyone", colour=cor(0), position=0, managed=False, is_default=lambda: True),
        SimpleNamespace(id=31, name="Membro", colour=cor(0x3498DB), position=2, managed=False, is_default=lambda: False),
        SimpleNamespace(id=32, name="Admin", colour=cor(0xE74C3C), position=9, managed=False, is_default=lambda: False),  # acima do cargo da Kiza
        SimpleNamespace(id=33, name="Bot", colour=cor(0), position=1, managed=True, is_default=lambda: False),
    ]
    ana = SimpleNamespace(id=77, display_name="Ana Lima", name="analima", bot=False, display_avatar=SimpleNamespace(url="https://cdn.exemplo/a.png"))
    cen.p1.members = [ana]

    async def query_members(query, limit):
        return [m for m in cen.p1.members if query.lower() in m.display_name.lower()][:limit]

    cen.p1.query_members = query_members
    cen.p1.membros = {ADMIN_PARC: FakeMembro(ADMIN_PARC, cen.p1, manage_guild=True)}
    return enviados


def test_seletor_de_canais_mostra_so_o_que_a_kiza_enxerga_com_tipo_e_permissao():
    async def corpo(cen, c):
        montar_servidor(cen)
        h = await sessao(cen)
        d = await (await c.get(f"/painel/api/kiza/canais?guild_id={PARC1}", headers=h)).json()
        nomes = {x["nome"]: x for x in d["canais"]}
        assert set(nomes) == {"chat", "regras"}  # voz, categoria e canal invisível não são opções de envio
        assert nomes["chat"]["pode_enviar"] and nomes["chat"]["tipo"] == "texto" and nomes["chat"]["categoria"] == "Comunidade"
        assert not nomes["regras"]["pode_enviar"] and nomes["regras"]["faltas"] == ["Enviar Mensagens"]
        d = await (await c.get(f"/painel/api/kiza/canais?guild_id={PARC1}&tipo=todos", headers=h)).json()
        assert {x["nome"] for x in d["canais"]} == {"chat", "regras", "sala"}  # o canal que a Kiza não vê continua fora
        # sem permissão de Gerenciar Servidor ao vivo: 403
        cen.p1.membros[ADMIN_PARC] = FakeMembro(ADMIN_PARC, cen.p1, manage_guild=False)
        assert (await c.get(f"/painel/api/kiza/canais?guild_id={PARC1}", headers=h)).status == 403

    rodar(corpo)


def test_seletor_de_cargos_mostra_cor_e_se_a_kiza_consegue_dar():
    async def corpo(cen, c):
        montar_servidor(cen)
        h = await sessao(cen)
        d = await (await c.get(f"/painel/api/kiza/cargos?guild_id={PARC1}", headers=h)).json()
        por_nome = {x["nome"]: x for x in d["cargos"]}
        assert "@everyone" not in por_nome and d["kiza_gerencia_cargos"] is True
        assert por_nome["Membro"]["cor"] == "#3498db" and por_nome["Membro"]["gerenciavel"] is True
        assert por_nome["Admin"]["gerenciavel"] is False and por_nome["Bot"]["gerenciavel"] is False  # acima da Kiza / cargo de integração
        assert [x["nome"] for x in d["cargos"]][0] == "Admin"  # do mais alto para o mais baixo

    rodar(corpo)


def test_busca_de_membros_e_real_e_exige_2_letras():
    async def corpo(cen, c):
        montar_servidor(cen)
        h = await sessao(cen)
        assert (await (await c.get(f"/painel/api/kiza/membros?guild_id={PARC1}&q=a", headers=h)).json())["membros"] == []
        d = await (await c.get(f"/painel/api/kiza/membros?guild_id={PARC1}&q=ana", headers=h)).json()
        assert d["membros"] == [{"id": "77", "nome": "Ana Lima", "usuario": "analima", "bot": False, "avatar": "https://cdn.exemplo/a.png"}]
        assert (await (await c.get(f"/painel/api/kiza/membros?guild_id={PARC1}&q=zzz", headers=h)).json())["membros"] == []

    rodar(corpo)


# ------------------------------------------------------------------ API: embeds
def test_embeds_criar_editar_listar_apagar_e_publicar():
    async def corpo(cen, c):
        enviados = montar_servidor(cen)
        h = await sessao(cen)
        dados = {"titulo": "Regras", "descricao": "Seja gentil com {server}", "cor": "#e5731c", "campos": [{"nome": "1", "valor": "Respeito", "lado_a_lado": False}]}
        r = await c.put("/painel/api/kiza/embeds", json={"guild_id": str(PARC1), "nome": "Regras", "dados": dados}, headers=h)
        d = await r.json()
        assert r.status == 200 and d["id"] > 0
        eid = d["id"]
        r = await c.put("/painel/api/kiza/embeds", json={"guild_id": str(PARC1), "nome": "Regras", "dados": {"titulo": "x" * 300}}, headers=h)
        assert r.status == 400 and "titulo" in (await r.json())["erros"]  # limite do Discord
        r = await c.put("/painel/api/kiza/embeds", json={"guild_id": str(PARC1), "nome": "", "dados": dados}, headers=h)
        assert r.status == 400
        r = await c.put("/painel/api/kiza/embeds", json={"guild_id": str(PARC1), "id": eid, "nome": "Regras v2", "dados": {**dados, "titulo": "Regras da toca"}}, headers=h)
        assert r.status == 200 and (await r.json())["id"] == eid
        lista = await (await c.get(f"/painel/api/kiza/embeds?guild_id={PARC1}", headers=h)).json()
        assert [(x["id"], x["nome"], x["titulo"]) for x in lista["embeds"]] == [(eid, "Regras v2", "Regras da toca")]
        ver = await (await c.get(f"/painel/api/kiza/embeds/{eid}?guild_id={PARC1}", headers=h)).json()
        assert ver["dados"]["titulo"] == "Regras da toca" and ver["dados"]["campos"][0]["valor"] == "Respeito"
        # publicar: canal sem permissão de enviar é recusado; canal bom manda UMA mensagem, sem menções, com as variáveis trocadas
        r = await c.post("/painel/api/kiza/embeds/publicar", json={"guild_id": str(PARC1), "canal_id": "22", "embed_id": eid}, headers=h)
        assert r.status == 400 and "Enviar Mensagens" in (await r.json())["faltas"]
        r = await c.post("/painel/api/kiza/embeds/publicar", json={"guild_id": str(PARC1), "canal_id": "23", "embed_id": eid}, headers=h)
        assert r.status == 400  # canal de voz não serve
        r = await c.post("/painel/api/kiza/embeds/publicar", json={"guild_id": str(PARC1), "canal_id": "21", "embed_id": eid, "conteudo": "Atenção, {server}!"}, headers=h)
        d = await r.json()
        assert r.status == 200 and d["link"].startswith("https://discord.com/") and len(enviados) == 1
        e = enviados[0]["embed"]
        assert e.title == "Regras da toca" and e.description == "Seja gentil com Toca do Lobo" and enviados[0]["content"] == "Atenção, Toca do Lobo!"
        assert enviados[0]["allowed_mentions"].everyone is False and enviados[0]["allowed_mentions"].users is False
        # publicar um rascunho que ainda não foi salvo
        r = await c.post("/painel/api/kiza/embeds/publicar", json={"guild_id": str(PARC1), "canal_id": "21", "dados": {"descricao": "Rascunho"}}, headers=h)
        assert r.status == 200 and len(enviados) == 2
        r = await c.post("/painel/api/kiza/embeds/publicar", json={"guild_id": str(PARC1), "canal_id": "21", "dados": {"imagem": "http://inseguro.com/a.png", "descricao": "a"}}, headers=h)
        assert r.status == 400  # só https
        r = await c.delete(f"/painel/api/kiza/embeds/{eid}?guild_id={PARC1}", headers=h)
        assert (await r.json())["ok"] is True
        assert (await c.get(f"/painel/api/kiza/embeds/{eid}?guild_id={PARC1}", headers=h)).status == 404

    rodar(corpo)


def test_embed_de_outro_servidor_nao_aparece_e_sem_sessao_barra():
    async def corpo(cen, c):
        montar_servidor(cen)
        h = await sessao(cen)
        r = await c.put("/painel/api/kiza/embeds", json={"guild_id": str(PARC1), "nome": "A", "dados": {"descricao": "x"}}, headers=h)
        eid = (await r.json())["id"]
        # o mesmo id em outro servidor: o painel só procura dentro do servidor pedido
        assert await cen.banco.kiza_embed_obter(999, eid) is None
        assert (await c.get(f"/painel/api/kiza/canais?guild_id={PARC1}")).status == 401
        assert (await c.options("/painel/api/kiza/embeds/publicar", headers={"Origin": "https://site-production-f47b.up.railway.app", "Access-Control-Request-Method": "POST"})).status == 204

    rodar(corpo)


def test_boas_vindas_usam_o_embed_salvo_com_as_variaveis_da_entrada():
    import asyncio

    from cogs import boas_vindas_servidor as BV

    async def corpo():
        class Banco:
            async def kiza_embed_obter(self, g, i):
                return {"dados": json.dumps({"titulo": "Oi {username}", "descricao": "Você é o {count}º em {server}", "cor": "#e5731c"})} if i == 5 else None

        enviados = []

        class Canal:
            id = 10

            async def send(self, texto=None, **kw):
                enviados.append((texto, kw))

        guild = SimpleNamespace(id=1, name="Toca", member_count=12, get_channel=lambda i: Canal() if i == 10 else None, get_role=lambda i: None)

        async def add_roles(*a, **k):
            return None

        membro = SimpleNamespace(mention="<@9>", display_name="Ana", add_roles=add_roles)
        cog = BV.BoasVindasServidor(SimpleNamespace(banco=Banco()))
        assert await cog.aplicar(guild, membro, {"canal_id": 10, "mensagem": "", "embed_id": 5})
        texto, kw = enviados[0]
        assert texto is None and kw["embed"].title == "Oi Ana" and kw["embed"].description == "Você é o 12º em Toca"
        enviados.clear()
        assert await cog.aplicar(guild, membro, {"canal_id": 10, "mensagem": "Oi {@user}", "embed_id": 404})  # embed apagado: só o texto
        assert enviados[0][0] == "Oi <@9>" and enviados[0][1]["embed"] is None

    asyncio.run(corpo())


# ------------------------------------------------------------------ variáveis reais e modelos prontos
def test_variaveis_com_valores_reais_do_servidor_e_da_pessoa():
    from datetime import datetime, timezone

    from utils import variaveis as VAR

    guild = SimpleNamespace(id=55, name="S O N H E", member_count=6, icon=SimpleNamespace(url="https://cdn.discordapp.com/icons/55/x.png"), owner=SimpleNamespace(display_name="Dona"),
                            premium_subscription_count=3, channels=[1, 2, 3])
    membro = SimpleNamespace(id=1532908192269602958, name="c0brzs", display_name="¿ | K O P E †", mention="<@1532908192269602958>", discriminator="0",
                             display_avatar=SimpleNamespace(url="https://cdn.discordapp.com/avatars/1/a.png"), created_at=datetime(2026, 11, 1, 12, tzinfo=timezone.utc), joined_at=datetime(2026, 11, 20, 15, tzinfo=timezone.utc))
    v = VAR.valores_membro(guild, membro, agora=datetime(2026, 11, 23, 12, tzinfo=timezone.utc))
    assert v["{@user}"] == "<@1532908192269602958>" and v["{user.name}"] == v["{user}"] == "¿ | K O P E †" and v["{user.tag}"] == "@c0brzs" and v["{user.discriminator}"] == "0"
    assert v["{user.avatar}"].endswith("/a.png") and v["{user.id}"] == "1532908192269602958" and v["{user.age}"] == "22 dias" and v["{user.created}"] == "01/11/2026" and v["{user.joined}"] == "20/11/2026"
    assert v["{guild.name}"] == v["{guild}"] == "S O N H E" and v["{guild.size}"] == "6" and v["{guild.icon}"].endswith("x.png") and v["{guild.owner}"] == "Dona"
    assert v["{guild.boosts}"] == "3" and v["{guild.channels}"] == "3" and v["{date}"] == "23/11/2026" and v["{time}"] == "09:00" and v["{user.position}"] == "6º"
    # as mais longas primeiro: {user.name} nunca vira "{user}" + ".name"
    assert VAR.trocar("{user.name}|{user}|{guild.size}|{x}", v) == "¿ | K O P E †|¿ | K O P E †|6|{x}"
    assert set(VAR.CHAVES) >= {"{@user}", "{user.name}", "{user}", "{user.avatar}", "{user.id}", "{user.discriminator}", "{user.tag}", "{guild.name}", "{guild}", "{guild.size}", "{guild.icon}"}


def test_embed_aceita_avatar_e_icone_como_variavel_e_some_se_nao_houver():
    limpo, erros = EK.validar({"descricao": "oi", "thumbnail": "{user.avatar}", "imagem": "{guild.icon}", "rodape": {"texto": "x", "icone": "{guild.icon}"}})
    assert not erros
    e = EK.montar(limpo, {"{user.avatar}": "https://cdn.exemplo/a.png", "{guild.icon}": ""})  # servidor sem ícone: a imagem some, não quebra
    assert e.thumbnail.url == "https://cdn.exemplo/a.png" and e.image.url is None and e.footer.icon_url is None
    _l, erros = EK.validar({"descricao": "oi", "thumbnail": "{outra.coisa}"})
    assert "thumbnail" in erros  # só essas duas variáveis valem como link


def test_todos_os_modelos_prontos_sao_validos_e_so_usam_variaveis_que_existem():
    import re

    from utils import modelos_embed as ME
    from utils import variaveis as VAR

    modelos = ME.listar()
    assert len(modelos) >= 12 and len({m["id"] for m in modelos}) == len(modelos)
    assert {m["uso"] for m in modelos} >= {"boas_vindas", "saida", "geral"}
    for m in modelos:
        if m["embed"]:
            limpo, erros = EK.validar(m["embed"])
            assert not erros, (m["id"], erros)
        assert m["embed"] or m["conteudo"], m["id"]
        texto = m["conteudo"] + json.dumps(m["embed"] or {}, ensure_ascii=False)
        for var in set(re.findall(r"\{[@\w.]+\}", texto)):
            assert var in VAR.CHAVES, (m["id"], var)


def test_api_variaveis_e_modelos_vem_do_servidor_real():
    async def corpo(cen, c):
        montar_servidor(cen)
        cen.p1.member_count = 42
        h = await sessao(cen)
        d = await (await c.get(f"/painel/api/kiza/variaveis?guild_id={PARC1}", headers=h)).json()
        por = {x["chave"]: x for x in d["variaveis"]}
        assert por["{guild.name}"]["valor"] == "Toca do Lobo" and por["{guild.size}"]["valor"] == "42" and por["{@user}"]["de_pessoa"] is True and por["{guild}"]["de_pessoa"] is False
        assert "{user.avatar}" in d["so_link"] and d["exemplo"]["{guild.size}"] == "42"
        m = await (await c.get(f"/painel/api/kiza/modelos?guild_id={PARC1}", headers=h)).json()
        assert any(x["id"] == "boas_vindas_cartao" for x in m["modelos"])
        assert (await c.get(f"/painel/api/kiza/modelos?guild_id={PARC1}")).status == 401

    rodar(corpo)
