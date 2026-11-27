"""Rede da Kiza (casa + Mega parceiros): memória única, "te vi lá", persona de visita e resposta segura em servidor parceiro."""
import asyncio
import os
import tempfile
from types import SimpleNamespace

import config
from cerebro import provedores as P
from cogs.cerebro import Cerebro, persona_parceiro
from database import Banco
from utils import rede, servidores

CASA, PARC = 100, 200


def test_memoria_fica_sempre_na_casa():
    assert rede.guild_de_memoria(PARC, [CASA]) == CASA and rede.guild_de_memoria(CASA, [CASA]) == CASA
    assert rede.guild_de_memoria(PARC, []) == PARC  # sem casa conhecida: no próprio servidor


def test_linha_de_vistos_e_vazia_sem_outro_servidor():
    assert rede.linha_vistos("Ana", []) == ""
    linha = rede.linha_vistos("Ana", ["VULPUS", "Toca do Lobo"])
    assert "VULPUS" in linha and "Toca do Lobo" in linha and "te vi lá no VULPUS" in linha and "UMA vez" in linha


def test_resposta_de_parceiro_nao_leva_link_convite_nem_mencao():
    limpo = rede.sanear_parceiro("entra lá https://vulpus.com/x e discord.gg/abc, @everyone <@123> oi <#9>")
    assert "http" not in limpo and "discord.gg" not in limpo and "@everyone" not in limpo and "<@" not in limpo and "<#" not in limpo and "oi" in limpo


def test_persona_de_visita_tem_a_voz_mas_nao_a_base_da_casa():
    p = persona_parceiro("Toca {do} Lobo")
    assert "Toca do Lobo" in p and "PARCEIRO" in p and "ZERO CRINGE" in p and "#lembrar" in p
    for so_da_casa in ("plus-01.bedhosting", "27151", "/vulpus:menu", "BASE DO SERVIDOR VULPUS"):
        assert so_da_casa not in p, so_da_casa
    assert "{" not in p.replace("{", "", 0) or "{SERVIDOR}" not in p and "{APARENCIA}" not in p


def _banco(d):
    return Banco(os.path.join(d, "r.db"))


def test_banco_guarda_onde_viu_e_esquece():
    async def c():
        with tempfile.TemporaryDirectory() as d:
            b = _banco(d)
            await b.conectar()
            await b.registrar_visto(7, CASA, "VULPUS")
            await b.registrar_visto(7, PARC, "Toca do Lobo")
            await b.registrar_visto(8, PARC, "Toca do Lobo")
            assert await b.vistos_do_usuario(7, exceto_guild=PARC) == ["VULPUS"]
            assert await b.vistos_do_usuario(7, exceto_guild=0) in (["Toca do Lobo", "VULPUS"], ["VULPUS", "Toca do Lobo"])
            await b.registrar_visto(7, PARC, "Toca do Lobo 2")  # renomeou o servidor: atualiza, não duplica
            assert len(await b.vistos_do_usuario(7)) == 2
            assert await b.esquecer_vistos(7) == 2 and await b.vistos_do_usuario(7) == []
            assert await b.vistos_do_usuario(8) == ["Toca do Lobo"]  # não mexe nas outras pessoas
            await b.fechar()

    asyncio.run(c())


def test_mega_parceria_ativa_so_conta_ativa_e_mega():
    async def c():
        with tempfile.TemporaryDirectory() as d:
            b = _banco(d)
            await b.conectar()
            assert not await b.parceria_mega_ativa(PARC)
            await b._exec(  # noqa: SLF001
                "INSERT INTO parcerias (guild_id, nome, modalidade, modalidade_pedida, status, criado_em) VALUES (?, 'Toca', 'mega', 'mega', 'ativa', 1)", (PARC,)
            )
            assert await b.parceria_mega_ativa(PARC)
            await b._exec("UPDATE parcerias SET status = 'pausada' WHERE guild_id = ?", (PARC,))  # noqa: SLF001
            assert not await b.parceria_mega_ativa(PARC)
            await b._exec("UPDATE parcerias SET status = 'ativa', modalidade = 'normal' WHERE guild_id = ?", (PARC,))  # noqa: SLF001
            assert not await b.parceria_mega_ativa(PARC)
            await b.fechar()

    asyncio.run(c())


def test_kiza_lembra_a_pessoa_entre_servidores_e_cita_onde_viu(monkeypatch):
    """Conta um fato no servidor parceiro, ele vira memória da casa; na casa ela lembra, e no parceiro ela cita onde já viu a pessoa."""
    monkeypatch.setattr(config, "SERVIDORES_CASA", (CASA,))
    servidores.descarregar()
    pedidos = []

    async def postar(url, cab, corpo):
        pedidos.append(corpo["messages"][1]["content"])
        return 200, {}, {"choices": [{"message": {"content": "que legal, o Pipoca! https://x.com/y" + chr(10) + "#lembrar: tem um gato chamado Pipoca"}}], "usage": {}}

    async def c():
        with tempfile.TemporaryDirectory() as d:
            b = _banco(d)
            await b.conectar()
            cog = Cerebro(SimpleNamespace(banco=b, guilds=[]))
            cog._rot = P.Roteador(P.montar_cadeia({"GOOGLE_API_KEY": "AIzaFAKE"}), {"GOOGLE_API_KEY": "AIzaFAKE"}, postar=postar)
            await b.registrar_visto(7, CASA, "VULPUS")  # ela já conversou com a pessoa na casa
            guild = SimpleNamespace(id=PARC, name="Toca do Lobo")
            autor = SimpleNamespace(id=7)
            baloes = await cog.responder_na_rede(guild, autor, "Ana", "tenho um gato chamado Pipoca")
            assert baloes == ["que legal, o Pipoca!"]  # sem link, sem a linha #lembrar
            assert "te vi lá no VULPUS" in pedidos[0] and "Toca do Lobo (parceiro da VULPUS)" in pedidos[0]
            assert await b.memorias_cerebro(CASA, 7) == ["tem um gato chamado Pipoca"]  # guardado na casa: vale na rede toda
            assert await b.memorias_cerebro(PARC, 7) == []
            # de volta ao parceiro: ela já sabe do gato
            await cog.responder_na_rede(guild, autor, "Ana", "e aí")
            assert "tem um gato chamado Pipoca" in pedidos[1]
            assert await b.vistos_do_usuario(7, exceto_guild=CASA) == ["Toca do Lobo"]
            await b.fechar()

    asyncio.run(c())


# ------------------------------------------------------------------ bio com o link do site
def _kiza_com_bio(descricao):
    import config as cfg
    from main import Kiza

    class Info:
        def __init__(self, d):
            self.description = d
            self.novas = []

        async def edit(self, **kw):
            self.novas.append(kw["description"])

    info = Info(descricao)
    kiza = Kiza.__new__(Kiza)

    async def application_info():
        return info

    kiza.application_info = application_info  # type: ignore[method-assign]
    return kiza, info, cfg.MC_SITE_URL.rstrip("/")


def test_bio_ganha_o_link_do_site_sem_apagar_o_texto():
    kiza, info, site = _kiza_com_bio("Mascote da VULPUS.")
    asyncio.run(kiza._bio_com_link_do_site())
    assert info.novas == [f"Mascote da VULPUS.\nSite: {site}"]


def test_bio_vazia_ou_que_ja_tem_o_link_e_respeitada():
    kiza, info, site = _kiza_com_bio("")
    asyncio.run(kiza._bio_com_link_do_site())
    assert info.novas == [f"Site: {site}"]
    kiza, info, site = _kiza_com_bio(f"oi {site}")
    asyncio.run(kiza._bio_com_link_do_site())
    assert info.novas == []  # já tem: não mexe
    kiza, info, site = _kiza_com_bio("x" * 395)  # sem espaço: o link entra e o total fica em 400
    asyncio.run(kiza._bio_com_link_do_site())
    assert len(info.novas[0]) <= 400 and info.novas[0].endswith(f"Site: {site}")
