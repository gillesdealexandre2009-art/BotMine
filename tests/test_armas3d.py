"""Armas 3D cosméticas (espada, machado, picareta, pá, enxada e lança de 6 temas; o tridente tem os testes em test_addon_modelos_armas.py): mesmos números da Netherite, modelo, attachable, ícone e textos."""
import json
from pathlib import Path

import pytest

ADDON = Path(__file__).resolve().parent.parent / "addon"
BP, RP = ADDON / "vulpus_bp", ADDON / "vulpus_rp"
TEMAS = ("kitsune", "caudas", "cristal", "mikudayo", "bocchi", "cavaleiro")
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
    assert geo["description"]["texture_width"] == 128
    if tipo == "spear":  # lança: osso `pole` preso à mão com as poses do tridente do jogo (ver test_addon_modelos_armas.py)
        assert [b["name"] for b in geo["bones"]] == ["pole"] and att["animations"]["empunhar"] == "controller.animation.vulpus.haste.empunhar"
        assert (RP / "textures/entity/armas" / f"{tema}.png").exists() and (RP / "textures/vulpus/itens" / f"{arq(tema, tipo)}.png").exists()
        return
    assert "root_item" in [b["name"] for b in geo["bones"]]
    ossos = {b["name"]: b for b in geo["bones"]}
    assert {"waist", "body", "rightArm", "item_3p", "root_item"} <= set(ossos)
    assert ossos["rightArm"]["parent"] == "body" and ossos["item_3p"]["parent"] == "rightArm"  # segue o braço do jogador (agachar, balançar)
    assert len(ossos["item_3p"]["cubes"]) == len(ossos["root_item"]["cubes"]) >= 12  # o mesmo modelo nas duas vistas
    assert (RP / "textures/entity/armas" / f"{tema}.png").exists()
    assert (RP / "textures/vulpus/itens" / f"{arq(tema, tipo)}.png").exists()
    anims = json.loads((RP / "animations/arma3d.animation.json").read_text(encoding="utf-8"))["animations"]
    assert att["animations"]["empunhar_primeira_pessoa"] in anims and att["animations"]["empunhar_terceira_pessoa"] in anims
    esperado = [{"empunhar_primeira_pessoa": "c.is_first_person"}, {"empunhar_terceira_pessoa": "!c.is_first_person"}]
    assert att["scripts"]["animate"] == esperado
    # 1ª pessoa: quadro "empunhadura na origem" — o pivô É a mão, então mudar a escala não tira a arma do lugar
    assert ossos["root_item"]["pivot"] == [0, 0, 0] and "rotation" not in ossos["root_item"]
    ys = [c["origin"][1] for c in ossos["root_item"]["cubes"]] + [c["origin"][1] + c["size"][1] for c in ossos["root_item"]["cubes"]]
    assert min(ys) <= 0 <= max(ys), "a empunhadura (y=0) tem de estar dentro do modelo"
    # e o tamanho na tela: uma arma de 1ª pessoa perto de um item de vanilla (16 px). Acima de 22 px ela cobre metade da tela.
    anim = anims[att["animations"]["empunhar_primeira_pessoa"]]["bones"]["root_item"]
    na_tela = (max(ys) - min(ys)) * anim["scale"]
    assert 14 <= na_tela <= 22, f"{tema}/{tipo}: {na_tela:.1f} px na tela"
    assert att["animations"]["empunhar_primeira_pessoa"] == f"animation.vulpus.arma.{tema}.{tipo}.primeira_pessoa"  # cada tema tem a escala do seu desenho
    for idioma in ("pt_BR", "en_US"):
        assert f"item.vulpus:{arq(tema, tipo)}.name=" in (RP / "texts" / f"{idioma}.lang").read_text(encoding="utf-8-sig")
    tex = json.loads((RP / "textures/item_texture.json").read_text(encoding="utf-8-sig"))["texture_data"]
    assert item["components"]["minecraft:icon"]["textures"]["default"] in tex


@pytest.mark.parametrize("tema", TEMAS)
def test_geometria_sem_inflate_e_dentro_do_atlas(tema):
    for g in json.loads((RP / "models/entity" / f"armas3d_{tema}.geo.json").read_text(encoding="utf-8"))["minecraft:geometry"]:
        for c in [c for b in g["bones"] for c in b.get("cubes", [])]:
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


@pytest.mark.parametrize("tema", TEMAS)
def test_machado_e_enxada_estao_com_o_gume_para_a_frente(tema):
    """No quadro da mão o gume tem de ficar em -z (para a frente). Machado e enxada são assimétricos: o desenho tem a cabeça em +z, então precisam ser espelhados
    ao ir para a mão (antes só a espada era, e ela é simétrica). Picareta, pá e lança são simétricas em z e ficam como estão."""
    geos = {g["description"]["identifier"]: g for g in json.loads((RP / "models/entity" / f"armas3d_{tema}.geo.json").read_text(encoding="utf-8"))["minecraft:geometry"]}

    def centro_z_da_cabeca(tipo, osso):
        cubos = next(b for b in geos[f"geometry.vulpus.arma_{tema}_{tipo}"]["bones"] if b["name"] == osso)["cubes"]
        topo_y = max(c["origin"][1] + c["size"][1] for c in cubos)
        cabeca = [c for c in cubos if c["origin"][1] + c["size"][1] >= topo_y - 9]
        return sum(c["origin"][2] + c["size"][2] / 2 for c in cabeca) / len(cabeca)

    for tipo in ("axe", "hoe"):
        assert centro_z_da_cabeca(tipo, "root_item") < -0.5, f"{tema}/{tipo}: a cabeça está para trás na 1ª pessoa"
        # na 3ª pessoa o modelo é o mesmo, deslocado para a mão: o centro em z acompanha o da 1ª pessoa
        assert centro_z_da_cabeca(tipo, "item_3p") < centro_z_da_cabeca(tipo, "root_item") + 1.5 + 1.0
    for tipo in ("pickaxe", "shovel"):
        if tema in ("cavaleiro", "bocchi") and tipo == "pickaxe":
            continue  # o martelo de guerra do Cavaleiro (espigão de um lado, martelo do outro) e a picareta-guitarra da Bocchi não são simétricos
        assert abs(centro_z_da_cabeca(tipo, "root_item")) < 1.6


def test_lanca_toca_o_golpe_e_usa_as_poses_do_jogo():
    """A lança é do jogo (kinetic_weapon: o jogo calcula o golpe) e usa o osso `pole` com as poses do tridente do jogo; só ela toca a animação do golpe."""
    anims = json.loads((RP / "animations/arma3d.animation.json").read_text(encoding="utf-8"))["animations"]
    golpe = anims["animation.vulpus.haste.hit"]
    assert golpe["loop"] is False and golpe["override_previous_animation"] is False and golpe["sound_effects"]["0.0"] == {"effect": "hit"}
    assert set(golpe["bones"]) == {"pole"}
    ctrl = json.loads((RP / "animation_controllers/arma3d_lanca.animation_controllers.json").read_text(encoding="utf-8"))["animation_controllers"]
    estados = ctrl["controller.animation.vulpus.arma.spear.hit"]["states"]
    assert estados["hit"]["animations"] == ["hit"] and "ticks_since_last_kinetic_weapon_hit" in json.dumps(estados["default"])
    for tema in TEMAS:
        att = json.loads((RP / "attachables" / f"{arq(tema, 'spear')}.json").read_text(encoding="utf-8"))["minecraft:attachable"]["description"]
        assert att["animations"]["hit"] == "animation.vulpus.haste.hit" and att["animations"]["hit_controller"] == "controller.animation.vulpus.arma.spear.hit"
        assert att["sound_effects"] == {"hit": "item.spear.hit"} and "hit_controller" in att["scripts"]["animate"]
        sem = json.loads((RP / "attachables" / f"{arq(tema, 'axe')}.json").read_text(encoding="utf-8"))["minecraft:attachable"]["description"]
        assert "hit_controller" not in sem["animations"] and "sound_effects" not in sem
