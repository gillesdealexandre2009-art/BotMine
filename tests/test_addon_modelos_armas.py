"""Modelos das armas, ferramentas e armaduras 3D: nada de briga de textura (z-fighting), nada solto flutuando, tamanho seguro na tela, lança e tridente
no esquema do osso `pole` do jogo, e o tridente arremessável de cada tema (item, anexo, modelo voando, entidade e script)."""
import hashlib
import json
import sys
from pathlib import Path

import pytest
import shutil
import subprocess

RAIZ = Path(__file__).resolve().parent.parent
ADDON = RAIZ / "addon"
BP, RP = ADDON / "vulpus_bp", ADDON / "vulpus_rp"
sys.dont_write_bytecode = True
sys.path.insert(0, str(ADDON / "tools"))

import armas3d_designs as D  # noqa: E402
import conectividade as CO  # noqa: E402
import zfight as Z  # noqa: E402

TEMAS = ("kitsune", "caudas", "cristal", "mikudayo", "bocchi", "cavaleiro")
TIPOS = ("sword", "axe", "pickaxe", "shovel", "hoe", "spear", "trident")


def _json(p: Path):
    return json.loads(p.read_text(encoding="utf-8-sig"))


def _geos(arquivo: Path):
    return _json(arquivo)["minecraft:geometry"]


def test_nenhuma_briga_de_textura_nas_armas_e_nas_armaduras():
    """Dois cubos do mesmo osso com faces no mesmo plano, do mesmo lado e sobrepostas fazem a textura piscar. Vale dentro de cada peça e entre as peças
    de uma mesma armadura (capacete, peitoral, calça e botas vestidos juntos)."""
    ruins = []
    for f in sorted((RP / "models" / "entity").glob("armas3d_*.geo.json")) + [RP / "models" / "entity" / "tridente_lancado.geo.json"]:
        for g in _geos(f):
            for osso in g["bones"]:
                if Z.contar(osso.get("cubes", [])):
                    ruins.append((f.name, g["description"]["identifier"], osso["name"]))
    armaduras = sorted((RP / "models" / "entity").glob("armadura_*.geo.json")) + [RP / "models" / "entity" / "kitsune_armor.geo.json"]
    for f in armaduras:
        por_osso: dict = {}
        for g in _geos(f):
            for osso in g["bones"]:
                por_osso.setdefault("head" if osso["name"] in ("head", "hat") else osso["name"], []).extend(osso.get("cubes", []))
        for nome, cubos in por_osso.items():
            if Z.contar(cubos):
                ruins.append((f.name, "entre as peças", nome))
    assert not ruins, ruins


def test_nenhuma_peca_flutuando_em_nenhum_modelo():
    """Todo cubo encosta no resto até o cabo: nada de peça solta."""
    soltos = []
    for tema in TEMAS:
        for tipo in TIPOS:
            cubos = D.cubos(tema, tipo)
            s = CO.grupos_soltos(cubos)
            if s:
                soltos.append((tema, tipo, len(s)))
    assert not soltos, soltos


def test_machado_da_bocchi_e_espada_da_miku_nao_mudaram():
    """Esses dois desenhos foram pedidos para ficar como estão: o desenho dos cubos é o mesmo de antes (a correção da briga de textura só mexe no arquivo gerado)."""
    def hash_(tema, tipo):
        return hashlib.sha256(json.dumps(D.cubos(tema, tipo), sort_keys=True, default=list).encode()).hexdigest()[:16]
    assert hash_("bocchi", "axe") == "bee9565ad44af3e4"
    assert hash_("mikudayo", "sword") == "ccedaee3b353d048"


def test_ferramentas_de_cada_tema_sao_diferentes_entre_si():
    """Nenhum tema repete o desenho de outro: os conjuntos de cubos (sem a cor) têm silhuetas próprias."""
    def silhueta(tema, tipo):
        return json.dumps([[round(v, 2) for v in (*c["o"], *c["s"])] for c in D.cubos(tema, tipo)])
    for tipo in ("axe", "pickaxe", "shovel", "hoe", "spear", "trident"):
        assert len({silhueta(t, tipo) for t in TEMAS}) == len(TEMAS), tipo


def test_tamanho_seguro_na_tela_em_primeira_pessoa():
    """A arma não pode cobrir a tela: ferramentas e espada têm o comprimento na tela calculado (<= 20 px); armas de haste ficam dentro da faixa do tridente do jogo
    (pé em y = -3, ponta até ~28)."""
    for tipo in ("sword", "axe", "pickaxe", "shovel", "hoe"):
        comprimento = D.comprimento(tipo)
        assert comprimento * D.ESCALA_1P[tipo] <= 20.5, tipo
    for tema in TEMAS:
        for tipo in ("spear", "trident"):
            g = [g for g in _geos(RP / "models" / "entity" / f"armas3d_{tema}.geo.json") if g["description"]["identifier"] == f"geometry.vulpus.arma_{tema}_{tipo}"][0]
            cubos = g["bones"][0]["cubes"]
            assert min(c["origin"][1] for c in cubos) >= -4.0 and max(c["origin"][1] + c["size"][1] for c in cubos) <= 28.6, (tema, tipo)
            assert max(abs(v) for c in cubos for v in (c["origin"][0], c["origin"][0] + c["size"][0])) <= 5.0, (tema, tipo)


def test_lanca_e_tridente_usam_o_osso_pole_com_a_mao_e_as_poses_do_jogo():
    anims = _json(RP / "animations" / "arma3d.animation.json")["animations"]
    ctrl = _json(RP / "animation_controllers" / "arma3d_lanca.animation_controllers.json")["animation_controllers"]
    assert "controller.animation.vulpus.haste.empunhar" in ctrl and "controller.animation.vulpus.arma.spear.hit" in ctrl
    for nome in ("primeira_pessoa", "primeira_pessoa_carregando", "primeira_pessoa_tremor", "terceira_pessoa", "terceira_pessoa_carregando", "hit"):
        assert f"animation.vulpus.haste.{nome}" in anims
    # a pose na mão é a do tridente do jogo (bedrock-samples)
    assert anims["animation.vulpus.haste.primeira_pessoa"]["bones"]["pole"] == {"position": [-7.0, -3.0, -2.0], "rotation": [152.0, -9.0, 25.0]}
    assert anims["animation.vulpus.haste.terceira_pessoa"]["bones"]["pole"] == {"position": [1.5, -2.5, -10.5], "rotation": [97.0, -1.5, -49.0]}
    for tema in TEMAS:
        geos = {g["description"]["identifier"]: g for g in _geos(RP / "models" / "entity" / f"armas3d_{tema}.geo.json")}
        for tipo in ("spear", "trident"):
            arq = f"{'kitsune' if tema == 'kitsune' else tema}_{tipo}"
            att = _json(RP / "attachables" / f"{arq}.json")["minecraft:attachable"]["description"]
            assert att["identifier"] == f"vulpus:{arq}"
            geo = geos[att["geometry"]["default"]]
            assert [b["name"] for b in geo["bones"]] == ["pole"] and geo["bones"][0]["binding"] == "q.item_slot_to_bone_name(c.item_slot)" and geo["bones"][0]["pivot"] == [0, 24, 0]
            assert att["animations"]["empunhar"] == "controller.animation.vulpus.haste.empunhar"
            assert "variable.charge_amount" in att["scripts"]["pre_animation"][0]
            for chave, valor in att["animations"].items():
                if valor.startswith("animation."):
                    assert valor in anims, (arq, chave)
            assert ("hit_controller" in att["animations"]) == (tipo == "spear")


def test_tridente_de_cada_tema_item_texto_icone_e_catalogo():
    textos = {i: (RP / "texts" / f"{i}.lang").read_text(encoding="utf-8-sig") for i in ("pt_BR", "en_US")}
    tex = _json(RP / "textures" / "item_texture.json")["texture_data"]
    catalogo = json.dumps(_json(BP / "item_catalog" / "crafting_item_catalog.json"))
    for tema in TEMAS:
        nome = f"{tema}_trident"
        item = _json(BP / "items" / f"{nome}.json")["minecraft:item"]
        assert item["description"]["identifier"] == f"vulpus:{nome}"
        assert item["description"]["menu_category"]["group"] == f"vulpus:itemGroup.name.vulpus_{tema}"
        c = item["components"]
        assert c["minecraft:max_stack_size"] == 1 and c["minecraft:durability"]["max_durability"] == 250 and c["minecraft:damage"]["value"] == 9
        assert c["minecraft:use_modifiers"]["use_duration"] > 0  # sem isto não dá para carregar o arremesso
        assert f"vulpus_{nome}" in tex and (RP / "textures" / "vulpus" / "itens" / f"{nome}.png").exists()
        assert f"vulpus:{nome}" in catalogo
        for idioma, t in textos.items():
            assert f"item.vulpus:{nome}.name=" in t, (nome, idioma)


def test_tridente_voando_entidade_modelo_e_script():
    comp = _json(BP / "entities" / "tridente_lancado.json")["minecraft:entity"]
    assert comp["description"]["identifier"] == "vulpus:tridente_lancado"
    assert set(comp["events"]) == {f"vulpus:tema_{i}" for i in range(6)}
    assert comp["components"]["minecraft:projectile"]["on_hit"]["impact_damage"]["damage"] == {"min": 8, "max": 8}
    cliente = _json(RP / "entity" / "tridente_lancado.entity.json")["minecraft:client_entity"]["description"]
    assert len(cliente["geometry"]) == 6 and len(cliente["textures"]) == 6
    geos = {g["description"]["identifier"] for g in _geos(RP / "models" / "entity" / "tridente_lancado.geo.json")}
    assert set(cliente["geometry"].values()) == geos
    rc = _json(RP / "render_controllers" / "tridente_lancado.render_controllers.json")["render_controllers"]["controller.render.vulpus.tridente_lancado"]
    assert rc["geometry"] == "Array.geo[query.variant]" and len(rc["arrays"]["geometries"]["Array.geo"]) == 6
    # o modelo voando tem a ponta para -z (como a flecha): o ponto mais a frente é a ponta da lança central
    for g in _geos(RP / "models" / "entity" / "tridente_lancado.geo.json"):
        cubos = g["bones"][0]["cubes"]
        zmin, zmax = min(c["origin"][2] for c in cubos), max(c["origin"][2] + c["size"][2] for c in cubos)
        assert -17 < zmin < -14 and 13 < zmax < 17, (zmin, zmax)
    js = (BP / "scripts" / "sistemas" / "tridente.js").read_text(encoding="utf-8")
    assert "itemReleaseUse" in js and "itemStartUse" in js and "projectile.shoot" not in js and "proj.shoot" in js
    assert "projectileHitEntity" in js and "projectileHitBlock" in js and "inv.setItem(slot, undefined)" in js
    assert "sistemas/tridente.js" in (BP / "scripts" / "main.js").read_text(encoding="utf-8").replace('"./', '"')


@pytest.mark.parametrize("tema", TEMAS)
def test_tridente_cabe_no_quadro_do_jogo(tema):
    cubos = D.cubos(tema, "trident")
    assert min(c["o"][1] for c in cubos) == pytest.approx(10.0, abs=0.3)
    assert max(c["o"][1] + c["s"][1] for c in cubos) <= 41.5
    assert not any(c["r"] for c in cubos)  # sem giro: o mesmo desenho vira o modelo voando sem depender do sinal de rotação


@pytest.mark.skipif(not shutil.which("node"), reason="node não instalado")
def test_arremesso_e_retorno_do_tridente_no_node():
    """Roda sistemas/tridente.js no Node com um jogo falso (tests/tridente_harness): carga mínima, tema certo, item que viaja na entidade, retorno com dano+1,
    inventário cheio, dono offline, quebra, criativo, troca de item e vigia. Prova a lógica, NÃO o jogo de verdade."""
    pasta = RAIZ / "tests" / "tridente_harness"
    saida = subprocess.run(["node", "--import", "./registro.mjs", "teste.mjs"], cwd=pasta, capture_output=True, text=True, encoding="utf-8", timeout=120)
    assert saida.returncode == 0 and "FALHA" not in saida.stdout and saida.stdout.count("OK") >= 17, saida.stdout[-2500:] + saida.stderr[-1500:]
