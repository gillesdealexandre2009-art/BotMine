"""Modelo 3D da bandeira (o estandarte Kitsune): geometria, animações, materiais e texturas coerentes entre si."""
import json
import sys
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent
ADDON = RAIZ / "addon"
RP = ADDON / "vulpus_rp"
sys.path.insert(0, str(ADDON / "tools"))
sys.dont_write_bytecode = True
import bandeira_modelo as M  # noqa: E402


def geo():
    return json.loads((RP / "models/entity/bandeira.geo.json").read_text(encoding="utf-8"))["minecraft:geometry"][0]


def test_geometria_coerente_e_dentro_da_textura():
    g = geo()
    nomes = {b["name"] for b in g["bones"]}
    for b in g["bones"]:
        if "parent" in b:
            assert b["parent"] in nomes, b["name"]
        for c in b.get("cubes", []):
            for face, uv in c["uv"].items():
                x, y = uv["uv"]
                w, h = uv["uv_size"]
                assert 0 <= x <= 64 and 0 <= y <= 64 and 0 <= x + w <= 64 and 0 <= y + h <= 64, (b["name"], face, uv)
    # o estandarte: pedestal, mastro facetado (2 hastes) com 3 anéis e a ponta, travessa, 2 borlas, 4 panos com franja, caudas, orelhas, enfeite em cruz, lança, hitodama com rastro
    cubos = {b["name"]: len(b.get("cubes", [])) for b in g["bones"]}
    assert cubos["mastro"] == 6 and cubos["pedestal"] == 2 and cubos["travessa"] == 1 and cubos["borla_e"] == 2 and cubos["borla_d"] == 2
    assert all(cubos[f"pano{i}"] == 1 and cubos[f"franja{i}"] == 1 for i in range(1, 5)) and cubos["caudas"] == 1 and cubos["topo"] == 2 and cubos["lanca"] == 3 and cubos["orbe_corpo"] == 2
    assert sum(cubos.values()) <= 40  # leve
    mastro = next(b for b in g["bones"] if b["name"] == "mastro")
    assert mastro["cubes"][1]["rotation"] == [0, 45, 0]  # a segunda haste cruzada faz o mastro facetado
    topo = next(b for b in g["bones"] if b["name"] == "topo")
    assert topo["cubes"][1]["size"] == [0, 7, 7] and topo["cubes"][0]["size"] == [7, 7, 0]  # enfeite em duas placas cruzadas


def test_animacoes_materiais_e_render_controllers():
    anim = json.loads((RP / "animations/bandeira.animation.json").read_text(encoding="utf-8"))["animations"]
    assert {"animation.vulpus.bandeira.tremular", "animation.vulpus.bandeira.tremular_k", "animation.vulpus.bandeira.kitsune", "animation.vulpus.bandeira.balanco"} <= set(anim)
    assert "orbe_corpo" in anim["animation.vulpus.bandeira.kitsune"]["bones"] and "borla_e" in anim["animation.vulpus.bandeira.balanco"]["bones"]
    for a in anim.values():
        for osso, canais in a["bones"].items():
            for canal, v in canais.items():
                txt = json.dumps(v)
                assert "query.life_time" in txt, (osso, canal)
    cli = json.loads((RP / "entity/bandeira.entity.json").read_text(encoding="utf-8"))["minecraft:client_entity"]["description"]
    assert cli["materials"] == {"default": "entity_alphatest", "brilho": "entity_emissive_alpha", "brilho_cheio": "entity_emissive"}
    assert "balanco" in cli["scripts"]["animate"]
    assert len(cli["textures"]) == 12 + 15
    for caminho in cli["textures"].values():
        assert (RP / (caminho + ".png")).exists(), caminho
    rc = json.loads((RP / "render_controllers/bandeira.render_controllers.json").read_text(encoding="utf-8"))["render_controllers"]
    normal, kitsune = rc["controller.render.vulpus.bandeira"], rc["controller.render.vulpus.bandeira_kitsune"]
    assert len(normal["arrays"]["textures"]["Array.panos"]) == 27 and len(kitsune["arrays"]["textures"]["Array.estilos"]) == 15
    assert {"orbe_corpo": "Material.brilho_cheio"} in normal["materials"] and kitsune["materials"] == [{"*": "Material.brilho"}]
    vis = {k: v for d in normal["part_visibility"] for k, v in d.items()}
    assert vis["lanca"] == "query.property('vulpus:estilo') > 0" and vis["orbe"] == "query.property('vulpus:estilo') > 0"  # lança e hitodama só nas Kitsune
    assert vis["caudas"] is False and vis["pano1"] == "query.property('vulpus:estilo') == 0"
    # tudo que o controller Kitsune desenha (com uv_anim por quadros) tem as 4 cópias na textura: só pano e caudas; a franja fica fora dele
    vis_k = {k: v for d in kitsune["part_visibility"] for k, v in d.items()}
    assert set(vis_k) == {"*", "raiz", "pano1", "pano2", "pano3", "pano4", "caudas"} and vis_k["*"] is False


def test_texturas_pintam_as_regioes_novas_e_o_brilho():
    from PIL import Image

    u = M.UV
    comum = Image.open(RP / "textures/vulpus/entidades/bandeira_6.png").convert("RGBA")
    for chave in ("anel_lado", "travessa", "corrente", "borla", "ped1_topo", "ped2_lado"):
        assert comum.getpixel(u[chave])[3] == 255, chave
    assert comum.getpixel(u["franja"])[3] == 0 and comum.getpixel(u["orelha_frente"])[3] == 0  # na bandeira comum a franja e as orelhas ficam invisíveis
    k = Image.open(RP / "textures/vulpus/entidades/bandeira_k_estelar.png").convert("RGBA")
    for chave in ("anel_lado", "travessa", "corrente", "borla", "ped1_topo", "ped2_lado", "franja", "lanca_ponta_lado", "orelha_frente", "orelha_lado"):
        assert k.getpixel((u[chave][0] * 2, u[chave][1] * 2))[3] == 255, chave
    assert k.getpixel((u["rastro"][0] * 2, u["rastro"][1] * 2))[3] == 24 and k.getpixel((72, 52))[3] == 24  # hitodama: brilho cheio
    enfeite = [k.getpixel((x, y))[3] for y in range(32, 46) for x in range(72, 86) if k.getpixel((x, y))[3]]
    assert enfeite and set(enfeite) == {140}  # enfeite do topo: brilho parcial
    estrelas = sum(1 for y in range(32) for x in range(56) if k.getpixel((x, y))[3] == 140)
    assert 0 < estrelas < 56 * 32 * 0.25  # no Estelar só as estrelas brilham, não o pano inteiro
    sakura = Image.open(RP / "textures/vulpus/entidades/bandeira_k_sakura.png").convert("RGBA")
    assert all(sakura.getpixel((x, y))[3] == 255 for y in range(32) for x in range(56))  # pano claro: sem brilho


def test_previa_e_modelo_vem_do_mesmo_gerador():
    assert (ADDON / "docs/previas/bandeiras.png").exists()
    src = (ADDON / "tools/gerar_bandeira.py").read_text(encoding="utf-8")
    assert "bandeira_modelo.escrever(" in src and "from bandeira_modelo import UV" in src
