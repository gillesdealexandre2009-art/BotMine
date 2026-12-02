"""Combate PvP de 30 s: regras puras (Node, sem o Minecraft). Prova a contagem, o reinício a cada golpe, o teto sem revide e a saída/morte.
Quem ouve o dano, mostra a actionbar e barra o teleporte (sistemas/combate_pvp.js) depende de teste no jogo."""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent
BP = RAIZ / "addon" / "vulpus_bp" / "scripts"
CORE = (BP / "core").as_uri()

SCRIPT = f"""
import * as C from "{CORE}/combate_regras.js";
const S = 20;
const out = {{}};
const novo = () => ({{ m: new Map(), g: new Map() }});
// ---- golpe simples: os dois entram, 30 s, e o aviso de "entrou" vem uma vez só
let {{ m, g }} = novo();
let r = C.golpe(m, g, "A", "B", 100, 30);
out.entraram = r.entraram.sort();
out.restante = [C.restanteS(m, "A", 100), C.restanteS(m, "B", 100), C.restanteS(m, "B", 100 + 15 * S), C.restanteS(m, "B", 100 + 30 * S), C.restanteS(m, "C", 100)];
r = C.golpe(m, g, "A", "B", 100 + 10 * S, 30);
out.segundoGolpe = [r.entraram.length, C.restanteS(m, "B", 100 + 10 * S)];   // reiniciou: 30 de novo, sem novo aviso
// ---- desligado e casos inválidos não marcam
({{ m, g }} = novo());
out.desligado = [C.golpe(m, g, "A", "B", 0, 0).entraram.length, C.golpe(m, g, "A", "A", 0, 30).entraram.length, C.golpe(m, g, "", "B", 0, 30).entraram.length, m.size];
// ---- anti-abuso: A bate de longe em B, que não revida; a marca de B não passa de 4x a duração
({{ m, g }} = novo());
let t = 0;
for (let i = 0; i < 40; i++) {{ C.golpe(m, g, "A", "B", t, 30); t += 20 * S; }}   // um golpe a cada 20 s durante 800 s
out.semRevide = [m.get("B").ate - m.get("B").inicio];
out.tetoTicks = 30 * S * C.TETO_FATOR;
// ---- combate de verdade: os dois se acertam, sem teto
({{ m, g }} = novo());
t = 0;
for (let i = 0; i < 40; i++) {{ C.golpe(m, g, i % 2 ? "A" : "B", i % 2 ? "B" : "A", t, 30); t += 15 * S; }}
out.mutuo = [m.get("B").ate > m.get("B").inicio + 30 * S * C.TETO_FATOR, C.restanteS(m, "A", t - 15 * S) > 0];
// ---- depois do teto, quem foi livre pode ser marcado de novo num combate novo
({{ m, g }} = novo());
C.golpe(m, g, "A", "B", 0, 30);
const livres = C.expirar(m, g, 31 * S, 30);
out.expirou = [livres.sort(), m.size, g.size];
r = C.golpe(m, g, "C", "B", 40 * S, 30);
out.novoCombate = [r.entraram.sort(), C.restanteS(m, "B", 40 * S)];
// ---- morreu / saiu: some a marca e os golpes da pessoa
({{ m, g }} = novo());
C.golpe(m, g, "A", "B", 0, 30);
C.golpe(m, g, "C", "D", 0, 30);
C.esquecer(m, g, "B");
out.esqueceu = [m.has("B"), m.has("A"), m.has("C"), [...g.keys()]];
// ---- a vítima que revida DEPOIS da janela não ganha a marca eterna de volta
({{ m, g }} = novo());
C.golpe(m, g, "A", "B", 0, 30);
C.golpe(m, g, "B", "A", 31 * S, 30);   // 31 s depois: a marca já tinha acabado, é um combate novo
out.revideTardio = [C.restanteS(m, "A", 31 * S), C.restanteS(m, "B", 31 * S)];
console.log(JSON.stringify(out));
"""


@pytest.fixture(scope="module")
def d() -> dict:
    node = shutil.which("node")
    if node is None:
        pytest.skip("Node não instalado")
    r = subprocess.run([node, "--input-type=module", "-e", SCRIPT], capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def test_golpe_marca_os_dois_por_30s_e_cada_golpe_reinicia(d):
    assert d["entraram"] == ["A", "B"]
    assert d["restante"] == [30, 30, 15, 0, 0]
    assert d["segundoGolpe"] == [0, 30]  # nada de novo aviso de "entrou"


def test_desligado_e_golpes_invalidos_nao_marcam(d):
    assert d["desligado"] == [0, 0, 0, 0]


def test_sem_revide_a_marca_tem_teto(d):
    assert d["semRevide"][0] <= d["tetoTicks"]  # ninguém fica preso para sempre só levando golpes


def test_combate_de_verdade_nao_tem_teto(d):
    assert d["mutuo"] == [True, True]


def test_marca_vence_e_um_combate_novo_comeca_do_zero(d):
    assert d["expirou"] == [["A", "B"], 0, 0]  # as duas marcas e o histórico de golpes foram embora
    assert d["novoCombate"] == [["B", "C"], 30]


def test_morte_e_saida_esquecem_a_pessoa(d):
    assert d["esqueceu"] == [False, True, True, ["C>D"]]


def test_revide_depois_da_janela_e_combate_novo(d):
    assert d["revideTardio"] == [30, 30]


def test_o_sistema_usa_o_gancho_do_teleporte_e_so_conta_jogador_contra_jogador():
    codigo = (BP / "sistemas" / "combate_pvp.js").read_text(encoding="utf-8")
    assert "registrarBloqueioTeleporte" in codigo  # barra o teleporte por onde o resto do servidor já passa
    assert re.search(r"vitima instanceof Player\) \|\| !\(agressor instanceof Player", codigo)  # mob e ambiente não marcam
    assert "emDuelo" in codigo and "emMinigame" in codigo and "emModoStaff" in codigo  # arenas e staff ficam de fora
    config = (BP / "config.js").read_text(encoding="utf-8")
    assert re.search(r"combatePvpSegundos: 30", config)  # padrão pedido pela comunidade
    assert 'import "./sistemas/combate_pvp.js";' in (BP / "main.js").read_text(encoding="utf-8")
