"""Armaduras cosméticas da VULPUS (Kitsune, Nove Caudas, Booster Cristal e MikuDayo): números iguais aos da Netherite, nada de volume inchado,
sem z-fighting e arquivos todos no lugar. Aprendido com os addons de exemplo: sem inflate, vários cubos pequenos e justos ao corpo."""
import json
from pathlib import Path

import pytest

ADDON = Path(__file__).resolve().parent.parent / "addon"
BP, RP = ADDON / "vulpus_bp", ADDON / "vulpus_rp"
PECAS = ("helmet", "chestplate", "leggings", "boots")
TEMAS = ("kitsune", "caudas", "cristal", "mikudayo", "bocchi", "dragao", "cavaleiro")
PROTECAO = {"helmet": 3, "chestplate": 8, "leggings": 6, "boots": 3}
USOS = {"helmet": 408, "chestplate": 593, "leggings": 556, "boots": 482}  # Netherite (wiki Bedrock); JSON = usos - 2
PERMITIDOS = {"minecraft:icon", "minecraft:display_name", "minecraft:max_stack_size", "minecraft:fire_resistant", "minecraft:wearable", "minecraft:durability", "minecraft:enchantable", "minecraft:repairable", "minecraft:tags"}
SLOT = {"helmet": "slot.armor.head", "chestplate": "slot.armor.chest", "leggings": "slot.armor.legs", "boots": "slot.armor.feet"}


def arq(tema, peca):
    return f"kitsune_{peca}" if tema == "kitsune" else f"{tema}_{peca}"


def ident(tema, peca):
    return f"vulpus:{arq(tema, peca)}"


def geo_de(tema):
    p = RP / "models" / "entity" / ("kitsune_armor.geo.json" if tema == "kitsune" else f"armadura_{tema}.geo.json")
    return {g["description"]["identifier"]: g for g in json.loads(p.read_text(encoding="utf-8"))["minecraft:geometry"]}


@pytest.mark.parametrize("tema", TEMAS)
@pytest.mark.parametrize("peca", PECAS)
def test_item_tem_os_numeros_da_netherite_e_nada_escondido(tema, peca):
    item = json.loads((BP / "items" / f"{arq(tema, peca)}.json").read_text(encoding="utf-8"))["minecraft:item"]
    assert item["description"]["identifier"] == ident(tema, peca)
    comp = item["components"]
    assert set(comp) <= PERMITIDOS, set(comp) - PERMITIDOS
    assert comp["minecraft:wearable"] == {"slot": SLOT[peca], "protection": PROTECAO[peca]}
    assert comp["minecraft:durability"]["max_durability"] == USOS[peca] - 2
    assert comp["minecraft:enchantable"]["value"] == 15
    texto = json.dumps(comp).lower()
    for proibido in ("speed_boost", "regeneration", "effect", "strength", "resistance", "haste", "particle", "script"):
        assert proibido not in texto
    for idioma in ("pt_BR", "en_US"):
        assert f"item.{ident(tema, peca)}.name=" in (RP / "texts" / f"{idioma}.lang").read_text(encoding="utf-8-sig")
    tex = json.loads((RP / "textures" / "item_texture.json").read_text(encoding="utf-8-sig"))["texture_data"]
    assert comp["minecraft:icon"]["textures"]["default"] in tex


@pytest.mark.parametrize("tema", TEMAS)
def test_geometria_justa_sem_inflate(tema):
    """Sem inflate; a casca base passa só ~0,15 a 0,7 do corpo de cada lado; tudo dentro do atlas."""
    geo = geo_de(tema)
    corpo = {"helmet": ("head", [8, 8, 8]), "chestplate": ("body", [8, 12, 4]), "leggings": ("rightLeg", [4, 12, 4]), "boots": ("rightLeg", [4, 12, 4])}
    for peca in PECAS:
        g = geo[f"geometry.vulpus.{tema}_{peca}"]
        assert g["description"]["texture_width"] == 128 and g["description"]["texture_height"] == 128
        osso_base, tam = corpo[peca]
        osso = next(o for o in g["bones"] if o["name"] == osso_base)
        if not osso.get("cubes"):  # peça só de saia (Bocchi): a casca base fica no corpo
            osso = next(o for o in g["bones"] if o["name"] == "body")
            tam = [8, 12, 4]
        cubos = [c for o in g["bones"] for c in o.get("cubes", [])]
        assert cubos, (tema, peca)
        for c in cubos:
            assert "inflate" not in c, (tema, peca)  # a armadura padrão infla 1,0; aqui o volume vem dos cubos
            for face, uv in c["uv"].items():
                x, y = uv["uv"]
                w, h = uv["uv_size"]
                assert 0 <= x and 0 <= y and x + w <= 128 + 1e-6 and y + h <= 128 + 1e-6, (tema, peca, face)
                assert w <= 16 + 1e-6 and h <= 16 + 1e-6
        base = osso["cubes"][0]
        if peca == "helmet":
            largos = [c for c in osso["cubes"] if c["size"][0] >= 8 and c["size"][2] >= 8]
            assert largos and all(c["size"][0] <= 9.6 and c["size"][2] <= 9.6 for c in largos), (tema, peca)
        else:
            for eixo in (0, 2):  # largura e profundidade (a altura depende do pedaço da peça)
                assert tam[eixo] + 0.3 <= base["size"][eixo] <= tam[eixo] + 1.4, (tema, peca, eixo, base["size"])


def _coplanares(a, b):
    """Duas caixas (sem giro) com faces no mesmo plano e se sobrepondo nos outros dois eixos (piscaria)."""
    for i in range(3):
        for lado in (0, 1):
            fa = a["origin"][i] + (a["size"][i] if lado else 0)
            fb = b["origin"][i] + (b["size"][i] if lado else 0)
            if abs(fa - fb) > 0.015:
                continue
            outros = [j for j in range(3) if j != i]
            if all(min(a["origin"][j] + a["size"][j], b["origin"][j] + b["size"][j]) - max(a["origin"][j], b["origin"][j]) > 0.05 for j in outros):
                return True
    return False


@pytest.mark.parametrize("tema", TEMAS)
def test_nenhuma_face_fica_no_mesmo_plano_de_outra_peca(tema):
    """Peças diferentes (capacete, peitoral, calças, botas) não dividem o mesmo plano num mesmo osso: nada de z-fighting."""
    geo = geo_de(tema)
    por_osso = {}
    for peca in PECAS:
        for o in geo[f"geometry.vulpus.{tema}_{peca}"]["bones"]:
            for c in o.get("cubes", []):
                if "rotation" not in c:
                    por_osso.setdefault(o["name"], []).append((peca, c))
    for osso, lista in por_osso.items():
        for i, (pa, a) in enumerate(lista):
            for pb, b in lista[i + 1:]:
                if pa != pb:
                    assert not _coplanares(a, b), (tema, osso, pa, pb, a["origin"], b["origin"])


@pytest.mark.parametrize("tema", TEMAS)
@pytest.mark.parametrize("peca", PECAS)
def test_attachables_e_atlas(tema, peca):
    from PIL import Image

    geo = geo_de(tema)
    for sufixo, jogador in (("", False), (".player", True)):
        att = json.loads((RP / "attachables" / f"{arq(tema, peca)}{sufixo}.json").read_text(encoding="utf-8"))["minecraft:attachable"]["description"]
        assert att["geometry"]["default"] in geo
        assert (RP / (att["textures"]["default"] + ".png")).exists()
        assert ("item" in att) == jogador
        assert att["identifier"] == ident(tema, peca) + (".player" if jogador else "")
        if jogador:
            assert att["animations"]["offset"] == f"animation.armor.{peca}.offset"  # ajuste de Steve/Alex e skins personalizadas, como no jogo
    im = Image.open(RP / "textures" / "models" / "armor" / f"{tema}.png")
    assert im.size == (128, 128) and im.mode == "RGBA" and im.getchannel("A").getextrema()[0] == 0  # os blocos de material são opacos; o resto é vazio
    assert Image.open(RP / "textures" / "vulpus" / "itens" / f"{arq(tema, peca)}.png").size == (16, 16)


PELE = [  # corpo e segunda camada da pele do jogador, em repouso: (mínimo, máximo)
    ((-4, 24, -4), (4, 32, 4)), ((-4.25, 23.75, -4.25), (4.25, 32.25, 4.25)), ((-4, 12, -2), (4, 24, 2)), ((-4.25, 11.75, -2.25), (4.25, 24.25, 2.25)),
    ((-8, 12, -2), (-4, 24, 2)), ((-8.25, 11.75, -2.25), (-3.75, 24.25, 2.25)), ((4, 12, -2), (8, 24, 2)), ((3.75, 11.75, -2.25), (8.25, 24.25, 2.25)),
    ((-3.9, 0, -2), (0.1, 12, 2)), ((-4.15, -0.25, -2.25), (0.35, 12.25, 2.25)), ((-0.1, 0, -2), (3.9, 12, 2)), ((-0.35, -0.25, -2.25), (4.15, 12.25, 2.25)),
]


def _caixa(c):
    lo = c["origin"]
    return lo, [lo[i] + c["size"][i] for i in range(3)]


def _briga(alo, ahi, blo, bhi, tol=0.06):
    """Faces que olham para o mesmo lado, quase no mesmo plano, com sobreposição nos outros dois eixos (piscam no jogo)."""
    for eixo in range(3):
        if not all(min(ahi[j], bhi[j]) - max(alo[j], blo[j]) > 0.05 for j in range(3) if j != eixo):
            continue
        if abs(alo[eixo] - blo[eixo]) < tol or abs(ahi[eixo] - bhi[eixo]) < tol:
            return True
    return False


@pytest.mark.parametrize("tema", TEMAS)
def test_nenhuma_face_briga_com_outra_nem_com_a_pele_do_jogador(tema):
    """Entre QUAISQUER cubos (ossos e peças diferentes, como braço x tronco) e contra a pele do jogador: o que piscava nas capturas."""
    geo = geo_de(tema)
    cubos = []
    for peca in PECAS:
        for o in geo[f"geometry.vulpus.{tema}_{peca}"]["bones"]:
            for c in o.get("cubes", []):
                if "rotation" not in c:
                    cubos.append((peca, o["name"], c))
    for i, (pa, oa, a) in enumerate(cubos):
        alo, ahi = _caixa(a)
        for lo, hi in PELE:
            assert not _briga(alo, ahi, lo, hi), (tema, pa, oa, a["origin"], "pele")
        for pb, ob, b in cubos[i + 1:]:
            blo, bhi = _caixa(b)
            assert not _briga(alo, ahi, blo, bhi), (tema, pa, oa, pb, ob, a["origin"], b["origin"])


@pytest.mark.parametrize("tema", TEMAS)
def test_nenhuma_face_briga_nem_nos_cubos_girados(tema):
    """Mesma conferência, em 3D de verdade (caixas orientadas): inclui os cubos GIRADOS (cristais, caudas, fones) e a pele do jogador."""
    import sys

    sys.path.insert(0, str(ADDON / "tools"))
    sys.dont_write_bytecode = True
    import armaduras_temas as T

    cubos = [c for lista in T.TEMAS[tema]["cubos"]().values() for c in lista]
    obbs = [T._obb(c) for c in cubos]
    peles = [T._pele_obb(lo, hi) for lo, hi in T.PELE_JOGADOR]
    for i, A in enumerate(obbs):
        for P in peles:
            assert not T._briga_obb(A, P), (tema, cubos[i]["b"], cubos[i]["o"])
        for j in range(i + 1, len(obbs)):
            assert not T._briga_obb(A, obbs[j]), (tema, cubos[i]["b"], cubos[i]["o"], cubos[j]["b"], cubos[j]["o"])
