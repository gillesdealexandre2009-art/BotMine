"""Consistência do mapa 'Instalação 7' do Hunter: geo gerado, estruturas presentes, pontos dentro da arena, zona de fuga atrás da saída A,
e o mapa ativo padrão continua sendo a floresta (a troca é decisão do dono)."""
import json
import re
from pathlib import Path

BP = Path(__file__).resolve().parents[1] / "addon" / "vulpus_bp"
GEO = BP / "scripts" / "sistemas" / "hunter_instalacao_geo.js"


def geo():
    texto = GEO.read_text(encoding="utf-8")
    return json.loads(texto[texto.index("= ") + 2:].rstrip().rstrip(";"))


def test_estruturas_existem_e_cobrem_81x81():
    g = geo()
    assert g["lado"] == 81 and len(g["setores"]) == 9
    cobertos = set()
    for s in g["setores"]:
        assert (BP / "structures" / "vulpus" / (s["estrutura"].split(":")[1] + ".mcstructure")).exists(), s["estrutura"]
        assert s["tamanho"][0] == 27 and s["tamanho"][2] == 27
        cobertos.add((s["origem"][0], s["origem"][2]))
    assert cobertos == {(x, z) for x in (0, 27, 54) for z in (0, 27, 54)}


def test_pontos_dentro_da_arena():
    g = geo()
    pts = [p["parado"] for p in g["postes"]] + [[x, 0, z] for x, z in g["nascimentos"] + g["capsulas"] + [g["monstro"]]]
    # o jogo sorteia 3 ou 4 computadores entre TODOS os do mapa (hunter.js usa postes.length): 10 no mapa = 10 sorteáveis
    assert len(g["postes"]) == 10 and len(g["nascimentos"]) == 5 and len(g["capsulas"]) == 4
    for x, _, z in [(p[0], 0, p[2]) if len(p) == 3 else (p[0], 0, p[1]) for p in pts]:
        assert 2 <= x <= 78 and 2 <= z <= 78


def test_saidas_e_zonas_de_fuga():
    g = geo()
    A, B = g["saidaA"], g["saidaB"]
    assert len(A["barras"]) == 4 and all(z == 0 for _, z in A["barras"])
    assert len(B["barras"]) == 4 and all(x == 80 for x, _ in B["barras"])
    xa = sorted(x for x, _ in A["barras"])
    assert xa == list(range(xa[0], xa[0] + 4)) and 27 <= xa[0] and xa[-1] < 54
    za = sorted(z for _, z in B["barras"])
    assert za == list(range(za[0], za[0] + 4)) and 27 <= za[0] and za[-1] < 54
    # zonas atrás das grades e dentro do setor (interior: 2..24 locais)
    x1, x2, z1, z2 = A["zona"]
    assert 27 + 2 <= x1 and x2 <= 54 + 0 and 2 <= z1 <= z2 <= 9
    x1, x2, z1, z2 = B["zona"]
    assert 54 + 2 <= x1 <= x2 <= 78 and 27 + 2 <= z1 and z2 <= 53


def test_mapa_ativo_e_a_instalacao_com_a_floresta_preservada():
    """O mapa em uso é a Instalação 7; a floresta continua inteira e volta trocando uma constante."""
    src = (BP / "scripts" / "sistemas" / "hunter_mapa_ativo.js").read_text(encoding="utf-8")
    assert '("instalacao")' in src
    assert "hunter_mapas.js" in src, "a floresta tem de continuar importada (volta sem reescrever nada)"
    assert (BP / "scripts" / "sistemas" / "hunter_mapas.js").exists()


def test_nenhum_ponto_de_spawn_fora_da_recepcao_ou_atrio():
    g = geo()
    for x, z in g["nascimentos"]:
        assert 27 <= x < 54 and 54 <= z < 81
    mx, mz = g["monstro"]
    assert 27 <= mx < 54 and 27 <= mz < 54


NODE_FUGA = """
import * as r from "__REGRAS__";
import * as m from "__MAPA__";
const p = m.pontosDaVaga(2);
const A = p.portao.barras[0], B = p.portao.barras[4];
const dentroA = { x: A.x + 1, y: 101, z: A.z + 4 };
const dentroB = { x: B.x - 4, y: 101, z: B.z + 1 };
const longe = { x: p.monstro.x, y: 101, z: p.monstro.z };
const floresta = { centro: { x: 1000, z: 0 } };
console.log(JSON.stringify({
  a: r.naZonaDeFuga(p, dentroA), b: r.naZonaDeFuga(p, dentroB), longe: r.naZonaDeFuga(p, longe), baixo: r.naZonaDeFuga(p, { ...dentroA, y: 90 }),
  florestaDentro: r.naZonaDeFuga(floresta, { x: 1000, y: 101, z: -7 }), florestaFora: r.naZonaDeFuga(floresta, { x: 1000, y: 101, z: 5 }),
  barras: p.portao.barras.length, postes: p.postes.length,
}));
"""


def test_zonas_de_fuga_em_node():
    import subprocess
    mapa = (BP / "scripts" / "sistemas" / "hunter_mapas_instalacao.js").as_uri()
    regras = (BP / "scripts" / "core" / "hunter_regras.js").as_uri()
    r = subprocess.run(["node", "--input-type=module", "-e", NODE_FUGA.replace("__REGRAS__", regras).replace("__MAPA__", mapa)], capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr
    d = json.loads(r.stdout.strip().splitlines()[-1])
    assert d == {"a": True, "b": True, "longe": False, "baixo": False, "florestaDentro": True, "florestaFora": False, "barras": 8, "postes": 10}


NODE_CACA = """
import * as r from "__REGRAS__";
const C = r.CACA;
const esc = (d, ag, co) => r.presaEscondida({ dist: d, agachada: ag, correndo: co });
const plano = (d, sl, sp) => r.planoDoCacador({ dist: d, segLonge: sl, segParado: sp });
const pontos = [{ x: 0, y: 0, z: 0 }, { x: 20, y: 0, z: 0 }, { x: 40, y: 0, z: 0 }, { x: 5, y: 0, z: 0 }];
console.log(JSON.stringify({
  escondeLonge: esc(20, true, false), naoEscondePerto: esc(3, true, false), naoEscondeCorrendo: esc(20, true, true),
  naoEscondeEmPe: esc(20, false, false),
  perseguePerto: plano(10, 0, 0), procuraLonge: plano(50, 2, 0), reposLonge: plano(50, C.longeDemais, 0),
  reposParado: plano(20, 0, C.paradoDemais), naoReposGrudado: plano(3, 99, 99),
  repos: r.pontoDeReposicionamento({ x: 0, y: 0, z: 0 }, pontos),
  semFaixa: r.pontoDeReposicionamento({ x: 0, y: 0, z: 0 }, [{ x: 2, y: 0, z: 0 }]) ?? null,
}));
"""


def test_caca_da_ia_em_node():
    import subprocess
    regras = (BP / "scripts" / "core" / "hunter_regras.js").as_uri()
    r = subprocess.run(["node", "--input-type=module", "-e", NODE_CACA.replace("__REGRAS__", regras)], capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr
    d = json.loads(r.stdout.strip().splitlines()[-1])
    assert d["escondeLonge"] is True and d["naoEscondePerto"] is False
    assert d["naoEscondeCorrendo"] is False and d["naoEscondeEmPe"] is False
    assert d["perseguePerto"] == "perseguir" and d["procuraLonge"] == "procurar"
    assert d["reposLonge"] == "reposicionar" and d["reposParado"] == "reposicionar"
    assert d["naoReposGrudado"] == "perseguir", "grudado na presa nunca teleporta"
    assert d["repos"] == {"x": 20, "y": 0, "z": 0}, "o mais longe dentro da faixa 15..28"
    assert d["semFaixa"] is None


def test_monstro_enxerga_atraves_da_parede_e_e_rapido():
    import json as js
    e = js.loads((BP / "entities" / "hunter_monstro.json").read_text(encoding="utf-8"))["minecraft:entity"]
    alvo = e["components"]["minecraft:behavior.nearest_attackable_target"]
    assert alvo["must_see"] is False, "numa instalação de paredes, must_see=true deixa o monstro cego"
    assert alvo["entity_types"][0]["max_dist"] >= 48
    assert e["components"]["minecraft:follow_range"]["value"] >= 48
    vel = [e["component_groups"][f"vulpus:vel_{i}"]["minecraft:movement"]["value"] for i in range(4)]
    assert vel == sorted(vel) and vel[0] >= 0.25, "nível 0 não pode ser mais lento que uma presa correndo"


NODE_HACK = """
import * as r from "__REGRAS__";
import * as m from "__MAPA__";
const g = (n) => r.ganhoDeHack(n);
const e = (f) => r.etapaDoPainel(f, r.HACK_TOTAL);
// quantos ciclos (5 ticks cada) para terminar um computador com N presas juntas
const ciclos = (n) => { let v = 0, c = 0; while (v < r.HACK_TOTAL && c < 999) { v += g(n); c++; } return c; };
const p = m.pontosDaVaga(0);
console.log(JSON.stringify({
  ganhos: [g(0), g(1), g(2), g(3), g(4), g(9)],
  segSozinho: ciclos(1) * 0.25, segDupla: ciclos(2) * 0.25, segQuarteto: ciclos(4) * 0.25,
  etapas: [e(0), e(1), e(r.HACK_TOTAL * 0.7), e(r.HACK_TOTAL)],
  barras: p.portao.barras.length,
  saidas: p.fugas.length,
}));
"""


def test_hack_dos_computadores_em_node():
    import subprocess
    mapa = (BP / "scripts" / "sistemas" / "hunter_mapas_instalacao.js").as_uri()
    regras = (BP / "scripts" / "core" / "hunter_regras.js").as_uri()
    r = subprocess.run(["node", "--input-type=module", "-e", NODE_HACK.replace("__REGRAS__", regras).replace("__MAPA__", mapa)], capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr
    d = json.loads(r.stdout.strip().splitlines()[-1])
    assert d["ganhos"] == [0, 5, 8, 10, 11, 11], "ganho decrescente e com teto"
    assert 7 <= d["segSozinho"] <= 9, d["segSozinho"]
    assert d["segDupla"] < d["segSozinho"] and d["segQuarteto"] < d["segDupla"], "juntar gente tem de acelerar"
    assert d["segQuarteto"] >= d["segSozinho"] / 3, "mas nunca a ponto de acabar a partida na hora"
    assert d["etapas"] == [0, 1, 2, 3]
    assert d["barras"] == 8 and d["saidas"] == 2, "as duas saídas abrem juntas"


def test_geo_tem_a_faixa_de_cada_painel():
    g = geo()
    for p in g["postes"]:
        assert len(p["faixa"]) == 3, "a faixa de status tem 3 blocos"
        assert {f[1] for f in p["faixa"]} == {3}, "fica no alto da tela (y local 3)"
        assert all(2 <= f[0] <= 78 and 2 <= f[2] <= 78 for f in p["faixa"])
