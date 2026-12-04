"""Categorias da equipe: layout puro (quem vê o quê) e painéis persistentes (custom_id únicos e estáveis)."""
import asyncio
from types import SimpleNamespace

import config
from utils import equipe_layout as lay


def test_cargos_que_veem_respeita_o_nivel_e_os_headers():
    por_nivel = {0: [10], 1: [11], 2: [12], 3: [13]}
    assert lay.cargos_que_veem(3, por_nivel, 20, 21) == [13]  # Admin: só Admin (headers não entram)
    assert lay.cargos_que_veem(2, por_nivel, 20, 21) == [12, 13, 20]  # Staff + Header Staff
    assert lay.cargos_que_veem(1, por_nivel, 20, 21) == [11, 12, 13, 20, 21]
    assert lay.cargos_que_veem(1, por_nivel, None, None) == [11, 12, 13]
    assert lay.cargos_que_veem(1, {1: [5], 2: [5]}, 5, 5) == [5]  # sem repetir


def test_paineis_persistentes_tem_custom_id_unico_e_valido():
    from cogs import painel_equipe as pe

    assert "painel_equipe" not in config.COGS_PADRAO  # saiu da Kiza; o módulo fica no código

    async def corpo():
        bot = SimpleNamespace()
        ids = []
        for view in pe.PainelEquipe(bot).views_persistentes():
            assert view.timeout is None
            for item in view.children:
                assert item.custom_id and len(item.custom_id) <= 100
                ids.append(item.custom_id)
        assert len(ids) == len(set(ids)) and all(i.startswith("equipe:") for i in ids)
        return ids

    ids = asyncio.run(corpo())
    assert "equipe:admin:banir" in ids and "equipe:helper:escalar" in ids
    # Helper não tem nenhum botão de punir
    assert not [i for i in ids if i.startswith("equipe:helper:") and i.rsplit(":", 1)[1] in ("exilar", "suspender", "banir", "liberar")]
