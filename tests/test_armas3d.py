"""Armas 3D cosméticas (espada, machado, picareta, pá, enxada e lança de 5 temas): mesmos números da Netherite, modelo, attachable, ícone e textos."""
import json
from pathlib import Path

import pytest

ADDON = Path(__file__).resolve().parent.parent / "addon"
BP, RP = ADDON / "vulpus_bp", ADDON / "vulpus_rp"
TEMAS = ("kitsune", "caudas", "cristal", "mikudayo", "bocchi")
TIPOS = ("sword", "axe", "pickaxe", "shovel", "hoe", "spear")


def arq(tema, tipo):
    return f"kitsune_{tipo}" if tema == "kitsune" else f"{tema}_{tipo}"


@pytest.mark.parametrize("tema", TEMAS)
@pytest.mark.parametrize("tipo", TIPOS)
def test_item_igual_ao_kitsune_e_tudo_no_lugar(tema, tipo):
    item = json.loads((BP / "items" / f"{arq(tema, tipo)}.json").read_text(encoding="utf-8"))["minecraft:item"]
    base = json.loads((BP / "items" / f"kitsune_{tipo}.json").read_text(encoding="utf-8"))["minecraft:item"]
    assert item["description"]["identifier"] == f"vulpus:{arq(tema, tipo)}"
    ignora = {"minecraft:icon", "minecraft:display_name", "minecraft:repairable"}
    assert {k: v for k, v in item["components"].items() if k not in ignora} == {k: v for k, v in base["components"].items() if k not in ignora}
    assert item["components"]["minecraft:hand_equipped"] == {"value": True}
    # attachable e modelo
    att = json.loads((RP / "attachables" / f"{arq(tema, tipo)}.json").read_text(encoding="utf-8"))["minecraft:attachable"]["description"]
    assert att["identifier"] == f"vulpus:{arq(tema, tipo)}"
    geos = {g["description"]["identifier"]: g for g in json.loads((RP / "models/entity" / f"armas3d_{tema}.geo.json").read_text(encoding="utf-8"))["minecraft:geometry"]}
    geo = geos[att["geometry"]["default"]]
    assert geo["description"]["texture_width"] == 128 and geo["bones"][0]["name"] == "pole"
    assert len(geo["bones"][0]["cubes"]) >= 12  # modelo de verdade, não um desenho plano
    assert (RP / "textures/entity/armas" / f"{tema}.png").exists()
    assert (RP / "textures/vulpus/itens" / f"{arq(tema, tipo)}.png").exists()
    anims = json.loads((RP / "animations/arma3d.animation.json").read_text(encoding="utf-8"))["animations"]
    assert att["animations"]["wield_first_person"] in anims and att["animations"]["wield_third_person"] in anims
    for idioma in ("pt_BR", "en_US"):
        assert f"item.vulpus:{arq(tema, tipo)}.name=" in (RP / "texts" / f"{idioma}.lang").read_text(encoding="utf-8-sig")
    tex = json.loads((RP / "textures/item_texture.json").read_text(encoding="utf-8-sig"))["texture_data"]
    assert item["components"]["minecraft:icon"]["textures"]["default"] in tex


@pytest.mark.parametrize("tema", TEMAS)
def test_geometria_sem_inflate_e_dentro_do_atlas(tema):
    for g in json.loads((RP / "models/entity" / f"armas3d_{tema}.geo.json").read_text(encoding="utf-8"))["minecraft:geometry"]:
        for c in g["bones"][0]["cubes"]:
            assert "inflate" not in c
            for uv in c["uv"].values():
                x, y = uv["uv"]
                w, h = uv["uv_size"]
                assert 0 <= x and 0 <= y and x + w <= 128 + 1e-6 and y + h <= 128 + 1e-6


def test_forja_conhece_as_ferramentas_dos_temas():
    forja = (BP / "scripts/sistemas/forja_kitsune.js").read_text(encoding="utf-8")
    temas = (BP / "scripts/textos/forja_temas.js").read_text(encoding="utf-8")
    assert "PECAS_TEMA" in forja and '"spear"' in temas and "TrsKev" in temas
    for t in ("caudas", "cristal", "mikudayo", "bocchi"):
        assert f'tema: "{t}"' in temas
