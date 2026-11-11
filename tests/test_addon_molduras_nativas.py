"""Molduras nativas da VULPUS: regras puras (Node de verdade) e consistência entre o JS, as entidades-pele, a geometria, as texturas e o resource pack."""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent
BP, RP = RAIZ / "addon/vulpus_bp", RAIZ / "addon/vulpus_rp"
NATIVA = (BP / "scripts/core/moldura_nativa.js").as_uri()
CATALOGO = (BP / "scripts/textos/loja_molduras.js").as_uri()

SCRIPT = r"""
import * as n from "__NATIVA__";
import { MOLDURAS, ID_INVISIVEL } from "__CATALOGO__";
const { idParaEstilo, estiloParaId } = n.mapasDeEstilo(MOLDURAS, ID_INVISIVEL);
console.log(JSON.stringify({
  faces: n.FACES, frente: n.FRENTE,
  facing: n.FACES.map((f) => n.facingDe(f)), semFace: n.facingDe("norte"),
  tags: [n.tagDaPele("minecraft:overworld", 10, 64, -3), n.tagDaPele("minecraft:the_end", 10.9, 64.2, -2.5)],
  comandos: [n.comandoDeColocar(1, 2, 3, 5, "north"), n.comandoDeColocar(1.9, 2, 3, 0, "up"), n.comandoDeColocar(0, 0, 0, 13, "down"), n.comandoDeColocar(0, 0, 0, 1, "norte") ?? null],
  apoio: [n.apoioDe({ x: 5, y: 70, z: 5 }, "north"), n.apoioDe({ x: 5, y: 70, z: 5 }, "up"), n.apoioDe({ x: 5, y: 70, z: 5 }, "east"), n.apoioDe({ x: 5, y: 70, z: 5 }, "nada") ?? null],
  ehNativa: [n.ehNativa("minecraft:frame"), n.ehNativa("minecraft:glow_frame"), n.ehNativa("vulpus:moldura_sakura"), n.ehNativa(undefined)],
  tipos: n.TIPOS_DE_PELE,
  posicoes: n.FACES.map((f) => n.posicaoDaPele({ x: 10, y: 64, z: -3 }, f)), semPos: n.posicaoDaPele({ x: 0, y: 0, z: 0 }, "norte") ?? null,
  estilos: [...idParaEstilo.entries()], itens: [...estiloParaId.entries()],
  nativoDoEstilo: [n.nativoDoEstilo(0), n.nativoDoEstilo(1), n.nativoDoEstilo(13)],
}));
"""


def rodar() -> dict:
    node = shutil.which("node")
    if node is None:
        pytest.skip("Node não instalado")
    s = subprocess.run([node, "--input-type=module", "-e", SCRIPT.replace("__NATIVA__", NATIVA).replace("__CATALOGO__", CATALOGO)], capture_output=True, text=True, encoding="utf-8", timeout=30, check=True)
    return json.loads(s.stdout)


def test_regras_puras():
    d = rodar()
    assert d["faces"] == ["down", "up", "north", "south", "west", "east"] and d["facing"] == [0, 1, 2, 3, 4, 5] and d["semFace"] == -1
    assert d["tags"] == ["vulpus:mp:overworld:10,64,-3", "vulpus:mp:the_end:10,64,-3"]
    assert d["comandos"] == [
        'setblock 1 2 3 minecraft:frame ["facing_direction"=2]',
        'setblock 1 2 3 minecraft:glow_frame ["facing_direction"=1]',  # estilo 0 = invisível = a brilhante
        'setblock 0 0 0 minecraft:frame ["facing_direction"=0]',
        None,
    ]
    assert d["apoio"] == [{"x": 5, "y": 70, "z": 6}, {"x": 5, "y": 69, "z": 5}, {"x": 4, "y": 70, "z": 5}, None]  # o apoio fica do lado oposto ao que a moldura olha
    assert d["semPos"] is None and len(d["posicoes"]) == 6
    assert d["ehNativa"] == [True, True, False, False]
    assert d["tipos"] == [f"vulpus:moldura_pele_{f}" for f in d["faces"]]
    assert d["nativoDoEstilo"] == ["minecraft:glow_frame", "minecraft:frame", "minecraft:frame"]
    estilos = dict(d["estilos"])
    assert estilos["vulpus:moldura_invisivel"] == 0 and sorted(estilos.values()) == list(range(0, 14))  # 13 peles + a invisível
    assert dict(d["itens"])[0] == "vulpus:moldura_invisivel" and len(d["itens"]) == 14


def test_geometria_de_cada_face_fica_no_lado_do_apoio():
    d = rodar()
    geos = json.loads((RP / "models/entity/moldura_pele.geo.json").read_text(encoding="utf-8"))["minecraft:geometry"]
    por_face = {g["description"]["identifier"].rsplit("_", 1)[1]: g for g in geos}
    assert set(por_face) == set(d["faces"])
    for face in d["faces"]:
        cubos = por_face[face]["bones"][0]["cubes"]
        fundo = cubos[-1]
        centro = [fundo["origin"][i] + fundo["size"][i] / 2 for i in range(3)]
        assert centro == pytest.approx([0, 0, 0], abs=0.02), face  # a geometria é centrada no fundo da moldura; o script põe a entidade ali
        # o fundo da moldura nativa fica 0,55 px para dentro da face (0,65 no teto): é onde a entidade nasce
        fundo_px = 7.23 if face == "down" else 7.33
        esperado = [10.5 - d["frente"][face][0] * fundo_px / 16, 64.5 - d["frente"][face][1] * fundo_px / 16, -2.5 - d["frente"][face][2] * fundo_px / 16]
        assert d["posicoes"][d["faces"].index(face)] == pytest.approx(dict(zip("xyz", esperado)), abs=1e-6), face
        espessura = min(fundo["size"])
        assert espessura == pytest.approx(0.02)
        assert sorted(fundo["size"]) == pytest.approx([0.02, 10.0, 10.0])  # 10 x 10 px
        for c in cubos:  # tudo dentro do bloco (16 px) e nada atravessa o apoio, já na posição da entidade
            for i in range(3):
                deslocamento = -d["frente"][face][i] * fundo_px
                assert -8.0 - 1e-6 <= c["origin"][i] + deslocamento and c["origin"][i] + c["size"][i] + deslocamento <= 8.0 + 1e-6, (face, c)
        # o anel é mais largo que o fundo (cobre a madeira nativa de 12 px) e fica à frente do fundo, em direção a quem olha
        anel = cubos[:4]
        eixo = [i for i in range(3) if d["frente"][face][i] != 0][0]
        sinal = d["frente"][face][eixo]
        frente_anel = max(a["origin"][eixo] + a["size"][eixo] for a in anel) if sinal > 0 else min(a["origin"][eixo] for a in anel)
        frente_fundo = fundo["origin"][eixo] + fundo["size"][eixo] if sinal > 0 else fundo["origin"][eixo]
        assert (frente_anel - frente_fundo) * sinal > 0, face
        largura = [max(a["origin"][i] + a["size"][i] for a in anel) - min(a["origin"][i] for a in anel) for i in range(3) if i != eixo]
        assert largura == pytest.approx([12.1, 12.1])
        uv = cubos[0]["uv"]
        assert set(uv) == {"north", "south", "east", "west", "up", "down"}  # textura 16x16 em todas as faces do cubo


def test_entidades_texturas_e_resource_pack():
    d = rodar()
    for face in d["faces"]:
        bp = json.loads((BP / f"entities/moldura_pele_{face}.json").read_text(encoding="utf-8"))["minecraft:entity"]
        assert bp["description"]["identifier"] == f"vulpus:moldura_pele_{face}" and bp["description"]["is_spawnable"] is False
        pele = bp["description"]["properties"]["vulpus:pele"]
        assert pele["type"] == "int" and pele["range"] == [0, 13] and pele["client_sync"] is True
        cli = json.loads((RP / f"entity/moldura_pele_{face}.entity.json").read_text(encoding="utf-8"))["minecraft:client_entity"]["description"]
        assert cli["identifier"] == f"vulpus:moldura_pele_{face}" and cli["geometry"]["default"] == f"geometry.vulpus.moldura_pele_{face}"
        assert cli["render_controllers"] == ["controller.render.vulpus.moldura_pele"] and len(cli["textures"]) == 14
        for caminho in cli["textures"].values():
            assert (RP / (caminho + ".png")).exists(), caminho
    rc = json.loads((RP / "render_controllers/moldura_pele.render_controllers.json").read_text(encoding="utf-8"))["render_controllers"]["controller.render.vulpus.moldura_pele"]
    assert len(rc["arrays"]["textures"]["Array.pele"]) == 14 and "query.property('vulpus:pele')" in rc["textures"][0]
    from PIL import Image

    assert Image.open(RP / "textures/vulpus/entidades/moldura_pele_0.png").getextrema()[3] == (0, 0)  # a pele 0 (marcador da invisível) é transparente
    for i in range(1, 14):
        im = Image.open(RP / f"textures/vulpus/entidades/moldura_pele_{i}.png")
        assert im.size == (32, 32) and im.getextrema()[3][1] == 255
    # só a moldura brilhante fica invisível, no servidor inteiro; a comum continua visível
    blocos = json.loads((RP / "blocks.json").read_text(encoding="utf-8"))
    assert list(blocos) == ["glow_frame"] and blocos["glow_frame"]["blockshape"] == "invisible"


def test_os_blocos_antigos_continuam_definidos_para_converter():
    cat = (BP / "scripts/textos/loja_molduras.js").read_text(encoding="utf-8")
    ids = re.findall(r'id: "vulpus:moldura_([a-z]+)"', cat)
    assert len(ids) == 13
    for e in ids + ["invisivel"]:
        assert (BP / f"blocks/moldura_{e}.json").exists()  # bloco antigo precisa existir: molduras já colocadas e itens já comprados
    assert (BP / "entities/moldura_item.json").exists()  # a exibição antiga, só para soltar o item que ela guardava
