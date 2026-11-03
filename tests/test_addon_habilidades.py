"""Pontos de Habilidade: níveis, pontos por ação, teto por minuto, VeinMiner (busca do veio), Tree Capitator (só árvore natural: casa de
tronco nunca cai) e ids de blocos, itens, estados e monstros conferidos contra a lista oficial do jogo."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

ADDON = Path(__file__).resolve().parent.parent / "addon"
SCRIPTS = ADDON / "vulpus_bp/scripts"
REGRAS = (SCRIPTS / "sistemas/habilidades_regras.js").as_uri()

SCRIPT = rf"""
import fs from "node:fs";
import * as v from "@minecraft/vanilla-data";
import * as h from "{REGRAS}";
const s = {{}};
s.niveis = [0, 59, 60, 179, 180, 5599, 5600, 99999].map(h.nivelDe);
s.progresso = [h.progresso(100), h.progresso(5600)];
s.pontos = [
  h.pontosDeBloco("diamond_ore"), h.pontosDeBloco("deepslate_coal_ore"), h.pontosDeBloco("oak_log"), h.pontosDeBloco("stripped_oak_log"),
  h.pontosDeBloco("wheat", {{ growth: 7 }}), h.pontosDeBloco("wheat", {{ growth: 3 }}), h.pontosDeBloco("nether_wart", {{ age: 3 }}), h.pontosDeBloco("stone"),
];
s.monstros = [h.pontosDeMonstro("zombie"), h.pontosDeMonstro("warden"), h.pontosDeMonstro("creeper")];
const jan = {{ min: 0, soma: 0 }};
s.teto = [h.aplicarTeto(jan, 1, 50, 90), h.aplicarTeto(jan, 1, 50, 90), h.aplicarTeto(jan, 1, 50, 90), h.aplicarTeto(jan, 2, 50, 90), h.aplicarTeto(jan, 2, -5, 90)];
s.beneficios = [0, 1, 2, 4, 6, 8, 10].map((n) => [h.tamanhoVeio(n), h.tamanhoArvore(n), h.raioColheita(n), h.xpExtra(n), h.tituloPvp(n)]);
// mundo de mentira: veio de diamante em L (5 blocos) e um de carvão encostado
const mundo = new Map();
const por = (x, y, z, id) => mundo.set(`${{x}},${{y}},${{z}}`, id);
for (const [x, y, z] of [[1, 0, 0], [2, 0, 0], [2, 1, 0], [2, 1, 1], [3, 2, 1]]) por(x, y, z, "diamond_ore");
por(4, 2, 1, "coal_ore");
const idEm = (p) => mundo.get(`${{p.x}},${{p.y}},${{p.z}}`) ?? "";
s.veio = h.ligados({{ x: 0, y: 0, z: 0 }}, (q) => h.familiaMinerio(idEm(q)) === "diamante", 20, true).length;
s.veioMax = h.ligados({{ x: 0, y: 0, z: 0 }}, (q) => h.familiaMinerio(idEm(q)) === "diamante", 3, true).length;
s.veioSemDiag = h.ligados({{ x: 0, y: 0, z: 0 }}, (q) => h.familiaMinerio(idEm(q)) === "diamante", 20, false).length;
s.familias = [h.familiaMinerio("lit_redstone_ore") === h.familiaMinerio("redstone_ore"), h.familiaMinerio("deepslate_iron_ore") === h.familiaMinerio("iron_ore")];
// árvore natural: tronco de 5 com folhas em volta do topo
const arv = new Map();
const tr = [];
for (let y = 0; y < 5; y++) {{ arv.set(`0,${{y}},0`, "oak_log"); tr.push({{ x: 0, y, z: 0 }}); }}
for (const [x, z] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) for (const y of [3, 4]) arv.set(`${{x}},${{y}},${{z}}`, "oak_leaves");
const idArv = (p) => arv.get(`${{p.x}},${{p.y}},${{p.z}}`) ?? "";
s.arvore = h.ehArvoreNatural(tr, idArv);
// casa: parede de troncos com tábuas e vidro encostados
const casa = new Map();
const tc = [];
for (let x = 0; x < 6; x++) for (let y = 0; y < 3; y++) {{ casa.set(`${{x}},${{y}},0`, "oak_log"); tc.push({{ x, y, z: 0 }}); }}
casa.set("2,1,1", "oak_planks"); casa.set("3,1,-1", "glass");
for (const [x, z] of [[0, 1], [1, 1], [0, -1], [1, -1]]) casa.set(`${{x}},2,${{z}}`, "oak_leaves");
s.casa = h.ehArvoreNatural(tc, (p) => casa.get(`${{p.x}},${{p.y}},${{p.z}}`) ?? "");
// tronco sem folha nenhuma (cerca de tronco) também não cai
s.semFolha = h.ehArvoreNatural(tr, () => "");
// tronco largo e baixo (piso de tronco) não é árvore
const piso = [];
for (let x = 0; x < 9; x++) piso.push({{ x, y: 0, z: 0 }});
s.piso = h.ehArvoreNatural(piso, (p) => (p.y === 1 ? "oak_leaves" : ""));
// ids contra a lista oficial
const B = new Set(Object.values(v.MinecraftBlockTypes)), I = new Set(Object.values(v.MinecraftItemTypes)), E = new Set(Object.values(v.MinecraftEntityTypes));
const dts = fs.readFileSync("node_modules/@minecraft/vanilla-data/lib/mojang-block.d.ts", "utf8");
const tipos = new Map();
for (const m of dts.matchAll(/export type (\w+States) = Pick<BlockStateSuperset, ([^>]+)>;/g)) tipos.set(m[1], [...m[2].matchAll(/'([^']+)'/g)].map((x) => x[1]));
const estados = new Map();
for (const m of dts.matchAll(/'(minecraft:[a-z0-9_]+)': (\w+States);/g)) estados.set(m[1], tipos.get(m[2]) ?? []);
s.blocosInvalidos = [...Object.keys(h.MINERIOS), ...Object.keys(h.PLANTAS), "melon_block", "pumpkin"].filter((x) => !B.has("minecraft:" + x));
s.estadosInvalidos = Object.entries(h.PLANTAS).filter(([id, [est]]) => !(estados.get("minecraft:" + id) ?? []).includes(est)).map(([id]) => id);
s.sementesInvalidas = Object.values(h.SEMENTE).filter((x) => !I.has("minecraft:" + x));
s.monstrosInvalidos = Object.keys(h.MONSTROS).filter((x) => !E.has("minecraft:" + x));
console.log(JSON.stringify(s));
"""


@pytest.fixture(scope="module")
def s():
    if shutil.which("node") is None:
        pytest.skip("Node não instalado")
    r = subprocess.run(["node", "--input-type=module", "-e", SCRIPT], capture_output=True, text=True, encoding="utf-8", timeout=60, cwd=ADDON)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def test_niveis_e_progresso(s):
    assert s["niveis"] == [0, 0, 1, 1, 2, 9, 10, 10]
    assert s["progresso"] == [[40, 120], [0, 0]]


def test_pontos_por_acao(s):
    dia, carvao, tronco, descascado, trigo, trigo_verde, fungo, pedra = s["pontos"]
    assert dia == {"hab": "min", "pts": 8} and carvao == {"hab": "min", "pts": 1}
    assert tronco == {"hab": "len", "pts": 1} and descascado is None  # tronco descascado é de construção
    assert trigo == {"hab": "faz", "pts": 1} and trigo_verde is None and fungo == {"hab": "faz", "pts": 1}  # só planta madura conta
    assert pedra is None
    assert s["monstros"] == [1, 40, 2]


def test_teto_por_minuto(s):
    assert s["teto"] == [50, 40, 0, 50, -5]  # 90 por minuto; o minuto seguinte começa do zero; perder pontos não tem teto


def test_beneficios_por_nivel(s):
    assert s["beneficios"][0] == [0, 0, 0, 0, ""]
    assert s["beneficios"][2] == [6, 24, 1, 1, "Brigão"]  # nível 2 libera VeinMiner, Tree Capitator e colheita 3x3
    assert s["beneficios"][-1] == [48, 96, 2, 3, "Lenda da Toca"]


def test_veinminer_segue_so_o_mesmo_minerio_e_respeita_o_limite(s):
    assert s["veio"] == 5  # o carvão encostado fica
    assert s["veioMax"] == 3
    assert s["veioSemDiag"] == 4  # sem diagonais o último bloco (só na diagonal) fica de fora
    assert s["familias"] == [True, True]


def test_tree_capitator_nunca_derruba_construcao(s):
    assert s["arvore"] is True
    assert s["casa"] is False  # tábua e vidro encostados = casa
    assert s["semFolha"] is False
    assert s["piso"] is False  # largo e baixo


def test_ids_existem_no_jogo(s):
    assert s["blocosInvalidos"] == [] and s["estadosInvalidos"] == [] and s["sementesInvalidas"] == [] and s["monstrosInvalidos"] == []


def test_motor_respeita_protecoes_e_nao_pesa():
    js = (SCRIPTS / "sistemas/habilidades.js").read_text(encoding="utf-8")
    assert "bloqueio(p, dim, pos, \"construir\")" in js and "noLobby(dim, pos)" in js  # base de clã alheia e lobby
    assert "emMinigame(p)" in js and "GameMode.Creative" in js  # nada em minigame/duelo nem no criativo
    assert "generateLootFromBlock(b, ferramenta(p))" in js  # Fortuna e Toque de Seda valem
    assert "getDamageChance(inq)" in js  # durabilidade com Inquebrável
    assert "TICKS_GRAVAR" in js and "sujos" in js  # grava em lote, não a cada bloco
    assert "system.runJob" in js and "ocupados" in js  # quebra em pedaços, um trabalho por pessoa
    assert "colocados.delete(chave)" in js  # bloco posto pela pessoa não rende
    main = (SCRIPTS / "main.js").read_text(encoding="utf-8")
    assert 'import "./sistemas/habilidades.js";' in main
    assert "menuHabilidades" in (SCRIPTS / "sistemas/menu_atividades.js").read_text(encoding="utf-8")
    assert "linhaPerfilHabilidades(id)" in (SCRIPTS / "sistemas/perfil.js").read_text(encoding="utf-8")
