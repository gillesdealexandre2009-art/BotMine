"""Reorganização da equipe (fase B): simula o servidor ANTES (Cantinhos, midias, manuais...) e confere o DEPOIS.

O que importa: canais existentes mantêm o id (histórico fica), os que saem vão para o arquivo e não são apagados, categorias antigas só somem se
ficarem vazias, e rodar de novo não duplica nada.
"""
import asyncio
from types import SimpleNamespace

import discord

from cogs.administracao import Administracao
from utils import estrutura_equipe as estr

G = 99


class _Papel(discord.Role):
    def __init__(self, rid, nome="r"):
        self.id, self.name = rid, nome

    def __hash__(self):
        return self.id

    def __eq__(self, o):
        return isinstance(o, _Papel) and o.id == self.id

    def is_default(self):
        return self.id == 0


class _Base:
    _prox = 1000
    # sombreiam as propriedades do discord.py, que não têm setter
    overwrites = None
    position = 0
    category = None
    topic = None
    name = ""
    id = 0

    def _init(self, mundo, nome, categoria=None):
        _Base._prox += 1
        self.id, self.name, self.mundo, self.category, self.overwrites = _Base._prox, nome, mundo, categoria, {}
        self.enviadas = []
        mundo.canais[self.id] = self
        self.apagado = False

    async def edit(self, **kw):
        for k, v in kw.items():
            setattr(self, k, v)

    async def delete(self, **_kw):
        self.apagado = True
        self.mundo.canais.pop(self.id, None)


class _Texto(_Base, discord.TextChannel):
    mention = property(lambda s: f"<#{s.id}>")
    topic = None
    category = None

    def __init__(self, mundo, nome, categoria=None):
        self._init(mundo, nome, categoria)

    async def send(self, **kw):
        self.enviadas.append(kw)
        return SimpleNamespace(id=_Base._prox + 5000 + len(self.enviadas))

    async def fetch_message(self, mid):
        async def editar(**_kw):
            self.editadas = getattr(self, "editadas", 0) + 1

        return SimpleNamespace(id=mid, edit=editar)


class _Voz(_Base, discord.VoiceChannel):
    mention = property(lambda s: f"<#{s.id}>")
    category = None

    def __init__(self, mundo, nome, categoria=None):
        self._init(mundo, nome, categoria)


class _Cat(_Base, discord.CategoryChannel):
    category = None

    def __init__(self, mundo, nome):
        self._init(mundo, nome)

    @property
    def channels(self):
        return [c for c in self.mundo.canais.values() if c.category is self]

    async def create_text_channel(self, nome, **kw):
        c = _Texto(self.mundo, nome, self)
        c.overwrites, c.topic = kw.get("overwrites", {}), kw.get("topic")
        return c

    async def create_voice_channel(self, nome, **kw):
        c = _Voz(self.mundo, nome, self)
        c.overwrites = kw.get("overwrites", {})
        return c


class _Mundo:
    def __init__(self):
        self.canais, self.config = {}, {}

    def guild(self):
        mundo = self
        papeis = {i: _Papel(i) for i in range(0, 6)}

        async def criar_categoria(nome, **kw):
            c = _Cat(mundo, nome)
            c.overwrites = kw.get("overwrites", {})
            return c

        return SimpleNamespace(
            id=G, name="Vulpus", me=object(), owner=object(), owner_id=1, default_role=papeis[0], create_category=criar_categoria,
            get_channel=lambda cid: mundo.canais.get(cid), get_role=lambda rid: papeis.get(rid), get_member=lambda _i: None,
        )

    def bot(self):
        mundo = self
        auditorias = []

        class Banco:
            async def get_config_int(self, _g, chave):
                v = mundo.config.get(chave)
                return int(v) if v is not None and str(v).isdigit() else None

            async def set_config(self, _g, chave, valor):
                if valor is None:
                    mundo.config.pop(chave, None)
                else:
                    mundo.config[chave] = valor

            async def mapa_niveis(self, _g):
                return {1: 3, 2: 2, 3: 2, 4: 1, 5: 1}

            async def auditar(self, *_a, **kw):
                auditorias.append(kw)
                return 1

        return SimpleNamespace(banco=Banco(), get_cog=lambda _n: None, auditorias=auditorias, get_channel=lambda cid: mundo.canais.get(cid))


def _antes():
    m = _Mundo()
    cfg = m.config
    staff, helper, headers, adm = (_Cat(m, n) for n in ("🛡️ Cantinho STAFF", "🤝 Cantinho HELPER", "👑 Cantinho HEADERS", "🛡️ ADMINISTRAÇÃO"))
    cfg.update({"adm_categoria_staff": staff.id, "adm_categoria_helper": helper.id, "adm_categoria_headers": headers.id, "categoria_equipe_admin": adm.id})

    def txt(chave, nome, cat):
        c = _Texto(m, nome, cat)
        cfg[chave] = c.id
        return c

    for chave, nome in (("manual", "📖・manual"), ("chat", "💬・chat"), ("midias", "🎞️・midias"), ("incidentes", "🚨・incidentes")):
        txt(f"canal_adm_staff_{chave}", nome, staff)
    txt("canal_adm_modo", "📜・log-modo-staff", staff)
    txt("canal_equipe_painel_staff", "painel-staff", staff)
    txt("canal_equipe_guia_staff", "guia-staff", staff)
    txt("canal_equipe_fila_denuncias", "fila-denuncias", staff)
    cfg["canal_adm_staff_call"] = _Voz(m, "📞 Call Staff", staff).id
    for chave, nome in (("manual", "📖・manual"), ("chat", "💬・chat"), ("midias", "🎞️・midias")):
        txt(f"canal_adm_helper_{chave}", nome, helper)
    txt("canal_equipe_painel_helper", "painel-helper", helper)
    txt("canal_equipe_guia_helper", "guia-helper", helper)
    cfg["canal_adm_helper_call"] = _Voz(m, "📞 Call Helper", helper).id
    txt("canal_adm_headers_manual", "📖・manual", headers)
    txt("canal_adm_headers_chat", "💬・chat", headers)
    cfg["canal_adm_headers_call"] = _Voz(m, "📞 Call Headers", headers).id
    for chave, nome in (("painel_admin", "painel-admin"), ("logs_punicoes", "logs-punicoes"), ("aprovacoes", "aprovacoes"), ("dono", "canal-do-dono")):
        txt(f"canal_equipe_{chave}", nome, adm)
    return m, {"staff": staff, "helper": helper, "headers": headers, "adm": adm}


def _cog(m):
    return Administracao(m.bot())


def test_migracao_preserva_historico_arquiva_e_nao_duplica():
    m, cats = _antes()
    ids_antes = {k: v for k, v in m.config.items()}
    cog, guild = _cog(m), m.guild()
    asyncio.run(cog.aplicar(guild, None, None))

    por_id = m.canais
    # as cinco áreas existem e a Staff/Liderança/Administração mantêm o id da categoria antiga (renomeada)
    nomes_cat = {c.name for c in por_id.values() if isinstance(c, _Cat)}
    assert {"📌 CENTRAL DA EQUIPE", "🌿 OPERAÇÕES — HELPERS", "🛡️ OPERAÇÕES — STAFF", "👑 LIDERANÇA", "🔐 ADMINISTRAÇÃO", "📦 ARQUIVO DA EQUIPE"} <= nomes_cat
    assert por_id[cats["staff"].id].name == "🛡️ OPERAÇÕES — STAFF" and por_id[cats["headers"].id].name == "👑 LIDERANÇA" and por_id[cats["adm"].id].name == "🔐 ADMINISTRAÇÃO"
    # canais existentes: mesmo id, nome novo, na categoria certa (a conversa e o histórico ficam)
    inc = por_id[ids_antes["canal_adm_staff_incidentes"]]
    assert inc.name == "🔎・investigacoes" and inc.category.name == "🛡️ OPERAÇÕES — STAFF"
    assert por_id[ids_antes["canal_equipe_fila_denuncias"]].name == "📥・escalonamentos"
    assert por_id[ids_antes["canal_adm_modo"]].category is por_id[ids_antes["canal_adm_staff_call"]].category  # log e call na área Staff
    assert por_id[ids_antes["canal_adm_headers_manual"]].name == "📖・guia-lideranca" and por_id[ids_antes["canal_adm_headers_chat"]].name == "💬・chat-lideranca"
    # a call do Helper foi para a área dos Helpers
    assert por_id[ids_antes["canal_adm_helper_call"]].category.name == "🌿 OPERAÇÕES — HELPERS"
    # os canais que saíram NÃO foram apagados: estão no arquivo, sem escrita, e o bot não os procura mais
    arquivo = next(c for c in por_id.values() if isinstance(c, _Cat) and c.name.startswith("📦"))
    for chave in estr.CANAIS_PARA_ARQUIVAR:
        canal = por_id[ids_antes[chave]]
        assert canal.category is arquivo and not canal.apagado
        assert chave not in m.config
    assert len(arquivo.channels) == len(estr.CANAIS_PARA_ARQUIVAR) == 6
    # a categoria antiga dos Helpers ficou vazia e foi removida; as que viraram área ficam
    assert cats["helper"].id not in por_id and "adm_categoria_helper" not in m.config
    assert all(cats[k].id in por_id for k in ("staff", "headers", "adm"))
    # todo canal da estrutura existe, tem chave no banco e fica na categoria da área
    for cat, canal in estr.todos_os_canais():
        cid = int(m.config[canal.chave_config])
        assert por_id[cid].name == canal.nome and por_id[cid].category.name == cat.nome
    # o canal do Dono só tem o dono (nenhum cargo); a Administração não deixa Header ver as aprovações
    dono = por_id[int(m.config["canal_equipe_dono"])]
    assert not [alvo for alvo in dono.overwrites if isinstance(alvo, _Papel) and alvo.id != 0]
    aprov = por_id[int(m.config["canal_equipe_aprovacoes"])]
    assert {a.id for a in aprov.overwrites if isinstance(a, _Papel)} == {0, 1}

    # rodar de novo: nada novo, nada duplicado, nada apagado
    total = len(por_id)
    asyncio.run(cog.aplicar(guild, None, None))
    assert len(m.canais) == total
    assert [a["acao"] for a in cog.bot.auditorias] == ["equipe_reorganizada", "equipe_reorganizada"]


def test_categoria_antiga_com_canal_desconhecido_nao_e_apagada():
    m, cats = _antes()
    intruso = _Texto(m, "canal-que-alguem-criou", cats["helper"])  # um canal que a Kiza não conhece, dentro da categoria antiga
    asyncio.run(_cog(m).aplicar(m.guild(), None, None))
    # a categoria antiga dos Helpers fica (não perde o canal alheio) e o canal desconhecido não é mexido
    assert intruso.id in m.canais and not intruso.apagado
    assert cats["helper"].id in m.canais and intruso.category is cats["helper"]


def test_servidor_novo_sem_nada_cria_as_cinco_areas_sem_arquivo():
    m = _Mundo()
    asyncio.run(_cog(m).aplicar(m.guild(), None, None))
    categorias = [c.name for c in m.canais.values() if isinstance(c, _Cat)]
    assert len(categorias) == 5 and not any(n.startswith("📦") for n in categorias)  # só cria o arquivo quando há o que arquivar
    assert len([c for c in m.canais.values() if not isinstance(c, _Cat)]) == sum(len(c.canais) for c in estr.CATEGORIAS)
