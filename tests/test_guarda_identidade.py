"""Guarda de identidade: nomes que imitam a equipe (letras trocadas, símbolos, acentos, tags) são pegos; nomes diferentes não."""
import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from cogs.guarda_identidade import NOME_NOVO, GuardaIdentidade
from utils.identidade_nome import forma, parecido


def test_parecido():
    assert parecido("Lucas", "L.u.c.a.s") and parecido("[KNT] Kope", "K0pe") and parecido("Kope", "Kopee") and parecido("Lucas", "L0cas")
    assert parecido("[VTX] GodTrollzin", "GodTr0llzin") and parecido("Rafael", "R4fael")
    assert not parecido("Kope", "Pedro") and not parecido("Luiz", "Luis")  # 4 letras: só forma igual
    assert not parecido("Ana", "Anna") and not parecido("Rafa", "Rafael")  # curtos não casam por aproximação
    assert forma("[KNT] Kope") == "kope" and forma("StaffLuiza") == "luiza"  # enfeite de cargo não conta


def membro(uid, nome, usuario=None):
    return SimpleNamespace(id=uid, bot=False, display_name=nome, name=usuario or nome, nick=None, created_at=__import__("datetime").datetime(2026, 11, 1, tzinfo=__import__("datetime").timezone.utc),
                           joined_at=None, mention=f"<@{uid}>", edit=AsyncMock(), send=AsyncMock(), guild=None)


def test_imitando_a_equipe_troca_apelido_e_avisa():
    async def c():
        staff = membro(1, "Kope")
        intruso = membro(2, "K0pe")
        comum = membro(3, "Mariana")
        guild = SimpleNamespace(id=9, members=[staff, intruso, comum], get_member=lambda i: {1: staff, 2: intruso, 3: comum}.get(i))
        for m in (staff, intruso, comum):
            m.guild = guild
        niveis = {1: 3, 2: 0, 3: 0}
        banco = SimpleNamespace(ajuste=AsyncMock(return_value=1))
        cog = GuardaIdentidade(SimpleNamespace(banco=banco))
        alertas = []
        with patch("cogs.guarda_identidade.nivel_do_membro", AsyncMock(side_effect=lambda bot, m: niveis[m.id])), \
                patch("cogs.guarda_identidade.seg.enviar_alerta", AsyncMock(side_effect=lambda *a, **k: alertas.append(a[2]) or True)):
            await cog._conferir(comum)
            intruso.edit.assert_not_called() and alertas == []
            assert not intruso.edit.called and alertas == []
            await cog._conferir(intruso)
            intruso.edit.assert_awaited_once()
            assert intruso.edit.await_args.kwargs["nick"] == NOME_NOVO and len(alertas) == 1 and intruso.send.await_count == 1
            await cog._conferir(intruso)  # não repete na mesma hora
            assert len(alertas) == 1
            await cog._conferir(staff)  # a própria equipe nunca é alvo
            assert len(alertas) == 1

    asyncio.run(c())
