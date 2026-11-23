"""Conjuntos de mobília em escala real: formas, rotação, checagem de espaço e que todo bloco usado existe no addon."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent
BP = RAIZ / "addon" / "vulpus_bp"
MODULO = (BP / "scripts" / "sistemas" / "decor_conjuntos_regras.js").as_uri()

pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="precisa do Node")


def js(corpo: str):
    codigo = f'import * as R from "{MODULO}"; console.log(JSON.stringify((() => {{ {corpo} }})()));'
    r = subprocess.run(["node", "--input-type=module", "-e", codigo], capture_output=True, text=True, encoding="utf-8", timeout=30, check=True)
    return json.loads(r.stdout)


def test_todo_bloco_dos_conjuntos_existe_e_os_bancos_dao_para_sentar():
    blocos = {p["bloco"] for c in js("return R.CONJUNTOS;").values() for p in c["pecas"]}
    for b in blocos:
        assert (BP / "blocks" / (b.split(":")[1] + ".json")).exists(), b
    sentar = (BP / "scripts" / "sistemas" / "sentar_decor.js").read_text(encoding="utf-8")
    assert "vulpus:decor_banco_jardim" in sentar and "vulpus:decor_banco_praca" in sentar  # os bancos dos conjuntos são sentáveis


def test_formas_e_lugares():
    c = js("return R.CONJUNTOS;")
    assert len(c["piquenique_compacto"]["pecas"]) == 3 and c["piquenique_compacto"]["lugares"] == 2
    assert len(c["piquenique_familia"]["pecas"]) == 6 and c["piquenique_familia"]["lugares"] == 4
    assert len(c["cha_almofadas"]["pecas"]) == 5 and len(c["praca"]["pecas"]) == 5
    for conj in c.values():  # nenhuma peça cai em cima de outra
        pos = [(p["dx"], p["dz"]) for p in conj["pecas"]]
        assert len(pos) == len(set(pos))


def test_rotacao_segue_o_olhar_da_pessoa():
    assert js("return [0, 90, 180, -90, 270].map(R.passosDoYaw);") == [0, 1, 2, 3, 3]
    # olhando para o sul (yaw 0): a mesa fica 1 bloco ao sul do banco; olhando para o norte (yaw 180): 1 ao norte; a frente do banco gira junto
    sul = js('return R.planejar("piquenique_compacto", {x: 10, y: 64, z: 10}, 0);')
    assert [(p["x"], p["z"]) for p in sul] == [(10, 10), (10, 11), (10, 12)] and sul[0]["olha"] == "south" and sul[2]["olha"] == "north"
    norte = js('return R.planejar("piquenique_compacto", {x: 10, y: 64, z: 10}, 2);')
    assert [(p["x"], p["z"]) for p in norte] == [(10, 10), (10, 9), (10, 8)] and norte[0]["olha"] == "north" and norte[2]["olha"] == "south"
    oeste = js('return R.planejar("piquenique_compacto", {x: 10, y: 64, z: 10}, 1);')
    assert [(p["x"], p["z"]) for p in oeste] == [(10, 10), (9, 10), (8, 10)] and oeste[0]["olha"] == "west"


def test_confere_espaco_livre_e_chao_firme():
    ok = js("""const pos = R.planejar("piquenique_compacto", {x:0,y:5,z:0}, 0);
      return [R.conferirEspaco(pos, () => true, () => true),
              R.conferirEspaco(pos, (x,y,z) => z !== 1, () => true),
              R.conferirEspaco(pos, () => true, (x,y,z) => z !== 2)];""")
    assert ok[0] == {"ok": True, "motivos": []}
    assert ok[1]["ok"] is False and "ocupado em 0 5 1" in ok[1]["motivos"][0]
    assert ok[2]["ok"] is False and "sem chão firme" in ok[2]["motivos"][0]
    assert js('return R.planejar("nao_existe", {x:0,y:0,z:0}, 0);') == []
