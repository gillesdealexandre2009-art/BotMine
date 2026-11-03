"""Duelos v2: ELO, colocação, divisões, temporada, pareamento em fila única, sorteio de kit com veto, freio de farm (JS de verdade em
Node), mapas (construídos em memória e conferidos contra a lista oficial de blocos e estados) e as regras de segurança do motor."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

ADDON = Path(__file__).resolve().parent.parent / "addon"
SCRIPTS = ADDON / "vulpus_bp/scripts"
ELO = (SCRIPTS / "sistemas/duelos_elo.js").as_uri()
MAPAS = (SCRIPTS / "sistemas/duelos_mapas.js").as_uri()

SCRIPT = rf"""
import * as e from "{ELO}";
import * as m from "{MAPAS}";
const s = {{}};
const L = (elo, jt, j) => ({{ elo, jt, j }});
// colocação (K=48): iguais -> +24/-24
s.colocacao = e.resolver(L(1000, 0, 0), L(1000, 0, 0), 1);
// fora da colocação e com mais de 20 jogos: K=24
s.normal = e.resolver(L(1200, 10, 40), L(1200, 10, 40), 1);
// topo (>=1800): K=16
s.topo = e.resolver(L(1900, 10, 40), L(1900, 10, 40), 1);
s.favorito = e.resolver(L(1800, 10, 50), L(1000, 10, 50), 1);
s.empate = e.resolver(L(1200, 10, 50), L(1200, 10, 50), 0.5);
s.piso = e.resolver(L(100, 10, 50), L(1500, 10, 50), 0);
s.abandono = e.resolver(L(1200, 10, 50), L(1200, 10, 50), 0, {{ abandonou: "a" }});
s.congelado = e.resolver(L(1000, 0, 0), L(1000, 0, 0), 1, {{ congelado: true }});
s.rotulos = [[0, 9], [1000, 9], [1066, 9], [1067, 9], [1150, 9], [1450, 9], [2100, 9], [1500, 2]].map(([x, jt]) => e.rotuloDivisao(x, jt).texto);
s.temporada = [2000, 1000, 600].map(e.eloNovaTemporada);
// pareamento: fila única, janela começa em 150
s.p1 = e.parear([{{ id: "a", elo: 1000, espera: 0 }}, {{ id: "b", elo: 1500, espera: 0 }}, {{ id: "c", elo: 1120, espera: 0 }}], true);
s.p2 = e.parear([{{ id: "a", elo: 1000, espera: 65 }}, {{ id: "b", elo: 2500, espera: 65 }}], true);
s.p3 = e.parear([{{ id: "a", elo: 1000, espera: 0 }}, {{ id: "b", elo: 2500, espera: 0 }}], true);
// evita a dupla repetida quando há alternativa
s.p4 = e.parear([{{ id: "a", elo: 1000, espera: 0 }}, {{ id: "b", elo: 1010, espera: 0 }}, {{ id: "c", elo: 1100, espera: 0 }}], true, (x, y) => (x === "a" && y === "b") || (x === "b" && y === "a"));
s.p5 = e.parear([{{ id: "a", elo: 1, espera: 0 }}, {{ id: "b", elo: 3000, espera: 0 }}, {{ id: "c", elo: 5, espera: 0 }}], false);
// sorteio do kit com veto: nunca sai kit vetado; com tudo vetado ainda sai algo; evita repetir o último
const kits = ["k1", "k2", "k3"];
let r = 0;
const rng = () => ((r = (r * 9301 + 49297) % 233280) / 233280);
s.kits = Array.from({{ length: 300 }}, () => e.sortearKit(kits, "k1", "k2", rng));
s.kitsUltimo = Array.from({{ length: 200 }}, () => e.sortearKit(kits, "", "", rng, "k3"));
s.kitTudoVetado = e.sortearKit(["k1"], "k1", "k1", rng);
s.casual = [e.kitCasual("k1", "k1", kits, rng), e.kitCasual("qualquer", "k2", kits, rng), e.kitCasual("k3", "qualquer", kits, rng)];
s.casualDiferente = Array.from({{ length: 100 }}, () => e.kitCasual("k1", "k2", kits, rng));
// freio de farm
const h = new Map();
s.freio = [];
for (let i = 0; i < 4; i++) {{ s.freio.push(e.duplaCongelada(h, "x", "y", 1e6 + i)); e.anotarDupla(h, "x", "y", 1e6 + i); }}
s.freioDepois = e.duplaCongelada(h, "y", "x", 1e6 + e.JANELA_DUPLA_MS + 100);
// mapas
s.vagas = m.VAGAS;
s.mapas = m.MAPAS.map((x) => x.id);
s.porMapa = m.MAPAS.map((x) => m.vagasDoMapa(x.id).length);
s.ns = [0, 1, 7].map((v) => m.nascimentos(v));
s.dentro = [m.dentroDaArena(0, m.nascimentos(0).a), m.dentroDaArena(0, {{ x: 30, y: 101, z: 0 }}), m.dentroDaArena(0, {{ x: 0, y: 90, z: 0 }}), m.dentroDaArena(1, m.nascimentos(0).a)];
s.relogio = [e.relogio(65), e.relogio(0), e.relogio(299.9)];
console.log(JSON.stringify(s));
"""


@pytest.fixture(scope="module")
def s():
    if shutil.which("node") is None:
        pytest.skip("Node não instalado")
    r = subprocess.run(["node", "--input-type=module", "-e", SCRIPT], capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def test_elo_k_dinamico_abandono_e_piso(s):
    assert (s["colocacao"]["da"], s["colocacao"]["db"]) == (24, -24)  # colocação: K=48
    assert (s["normal"]["da"], s["normal"]["db"]) == (12, -12)  # K=24
    assert s["topo"]["da"] == 8  # topo: K=16, ranking estável
    assert 1 <= s["favorito"]["da"] < 5  # favorito que vence ganha pouco, mas ganha
    assert s["empate"]["da"] == 0
    assert s["piso"]["a"] == 100
    assert s["abandono"]["da"] == -12 - 10 and s["abandono"]["db"] == 12  # abandonar tira 10 a mais; o outro não ganha a mais
    assert s["congelado"]["da"] == 0 and s["congelado"]["congelado"] is True


def test_divisoes_com_subdivisao_e_colocacao(s):
    assert s["rotulos"] == ["Filhote", "Bronze III", "Bronze III", "Bronze II", "Bronze I", "Ouro III", "Nove Caudas", "Colocação 2/5"]


def test_temporada_puxa_metade_do_caminho(s):
    assert s["temporada"] == [1500, 1000, 800]


def test_fila_unica_e_pareamento(s):
    assert s["p1"] == [["a", "c"]]
    assert s["p2"] == [["a", "b"]]  # 60 s de espera: aceita qualquer ELO (poucos jogadores online)
    assert s["p3"] == []
    assert s["p4"] == [["a", "c"]]  # a dupla repetida é evitada quando há outra opção
    assert s["p5"] == [["a", "b"]]


def test_kit_sorteado_respeita_os_vetos(s):
    assert set(s["kits"]) == {"k3"}  # k1 e k2 vetados: só sobra k3
    assert "k3" not in s["kitsUltimo"] and set(s["kitsUltimo"]) == {"k1", "k2"}  # não repete o último kit da dupla
    assert s["kitTudoVetado"] == "k1"  # nunca trava a partida
    assert s["casual"] == ["k1", "k2", "k3"]
    assert set(s["casualDiferente"]) == {"k1", "k2"}  # escolhas diferentes: sorteia entre as duas


def test_freio_de_farm(s):
    assert s["freio"] == [False, False, False, True]
    assert s["freioDepois"] is False


def test_mapas_vagas_e_nascimentos(s):
    assert s["vagas"] == 10 and s["mapas"] == ["coliseu", "templo", "ruinas", "forja", "pico"] and s["porMapa"] == [2] * 5
    for ns in s["ns"]:
        assert ns["a"]["y"] == ns["b"]["y"] and ns["b"]["x"] - ns["a"]["x"] == 30 and ns["a"]["z"] == ns["b"]["z"]  # simétricos
    assert s["dentro"] == [True, False, False, False]  # fora do muro, abaixo do chão ou em outra arena não vale
    assert s["relogio"] == ["1:05", "0:00", "4:59"]


def test_todos_os_blocos_e_estados_das_arenas_existem_no_jogo():
    """O erro real do servidor ("377 blocos não puderam ser colocados") foi um id errado. Constrói as 5 arenas em memória e confere tudo."""
    if shutil.which("node") is None:
        pytest.skip("Node não instalado")
    r = subprocess.run(["node", "tools/duelos_previa.mjs"], capture_output=True, text=True, encoding="utf-8", timeout=120, cwd=ADDON)
    assert r.returncode == 0, r.stderr
    resumo = json.loads(r.stdout)
    assert len(resumo) == 5
    for m in resumo:
        assert m["erros"] == [], m
        assert m["blocos"] > 20000, m  # arena + cenário de verdade, não um chão vazio


def test_kits_existem_e_sao_justos():
    if shutil.which("node") is None:
        pytest.skip("Node não instalado")
    script = r"""
import fs from "node:fs";
import * as v from "@minecraft/vanilla-data";
const I = new Set(Object.values(v.MinecraftItemTypes));
const t = fs.readFileSync("vulpus_bp/scripts/sistemas/duelos.js", "utf8");
const kits = t.slice(t.indexOf("const FERRO"), t.indexOf("export const KITS_RANKEADO"));
const ids = [...new Set([...kits.matchAll(/"(minecraft:[a-z_0-9]+)"/g)].map((x) => x[1]))];
console.log(JSON.stringify({ invalidos: ids.filter((x) => !I.has(x)), n: [...kits.matchAll(/id: "/g)].length }));
"""
    r = subprocess.run(["node", "--input-type=module", "-e", script], capture_output=True, text=True, encoding="utf-8", timeout=60, cwd=ADDON)
    assert r.returncode == 0, r.stderr
    d = json.loads(r.stdout)
    assert d["invalidos"] == [] and d["n"] >= 6
    js = (SCRIPTS / "sistemas/duelos.js").read_text(encoding="utf-8")
    kits = js[js.index("const FERRO"):js.index("export const KITS_RANKEADO")]
    assert "vulpus:" not in kits and "netherite" not in kits and "Kitsune" not in kits  # sem item customizado nem vantagem rara


# ------------------------------------------------------------------ motor (leitura do código)
def codigo(nome):
    return (SCRIPTS / "sistemas" / nome).read_text(encoding="utf-8")


def test_motor_protege_os_itens_e_o_sobrevivencia():
    js = codigo("duelos.js")
    assert "admitir(p," in js and "liberar(p" in js
    assert 'd.estado !== "luta"' in js and "terminar(d, oponente" in js  # ninguém morre de verdade
    assert "liberar(p); // chegou tarde" in js
    assert "playerLeave" in js and "ganchos.sair" in js and "e.remove()" in js
    assert "InputPermissionCategory.Movement" in js and "if (initialSpawn) return void andar(player, true)" in js  # nunca fica travado
    assert "limparCombate(p)" in js  # duelo não deixa a pessoa "em combate" no mundo
    assert "removeEffect" in js  # sem a saturação dos minigames (regeneração rápida)


def test_motor_ordem_teleporte_e_fila_unica():
    js = codigo("duelos.js")
    corpo = js[js.index("function preparar(d)"):js.index("// ---", js.index("function preparar(d)"))]
    assert corpo.index("pa.teleport(sp.a") < corpo.index("esperarCarga(dim")
    assert "grupos = { rankeado: [], casual: [] }" in js  # UMA fila rankeada (não separa por kit)
    assert "sortearKit(KITS_RANKEADO, regDe(ida).veto, regDe(idb).veto" in js


def test_fogo_amigo_de_cla_nao_vale_em_minigame_nem_duelo():
    """Bug real: no Bedwars quem era do mesmo clã não conseguia bater no outro."""
    js = codigo("cla_guerra.js")
    assert 'if (emMinigame(vitima) || emMinigame(atacante) || vitima.dimension.id.startsWith("vulpus:")) return;' in js


def test_paineis_e_integracoes():
    staff = codigo("staff.js")
    assert "menuModeracao" in staff and "menuDuelosStaff" in staff
    assert 'import "./sistemas/duelos.js";' in (SCRIPTS / "main.js").read_text(encoding="utf-8")
    assert "linhaPerfilDuelos(id)" in codigo("perfil.js") and "menuDuelos" in codigo("menu_atividades.js")
    assert '"duelo"]' in codigo("ponte_chat.js")  # o resultado vai para o Discord
    js = codigo("duelos.js")
    for f in ("export function desafiar", "export function assistir", "async function oferecerRevanche", "export function novaTemporada", "function atualizarPlacar"):
        assert f in js, f
