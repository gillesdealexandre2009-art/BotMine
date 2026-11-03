"""Duelos rankeados: ELO, divisões, pareamento, freio de farm (JS de verdade em Node) e as regras de segurança do motor (leitura do código)."""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parent.parent / "addon/vulpus_bp/scripts"
ELO = (SCRIPTS / "sistemas/duelos_elo.js").as_uri()

SCRIPT = rf"""
import * as e from "{ELO}";
const s = {{}};
// iguais: o vencedor ganha metade de K (novato K=40 -> +20, o outro -20); simétrico
s.iguais = e.resolver({{ elo: 1000, j: 0 }}, {{ elo: 1000, j: 0 }}, 1);
// favorito que vence ganha pouco (mas pelo menos 1); zebra que vence ganha muito
s.favorito = e.resolver({{ elo: 1800, j: 50 }}, {{ elo: 1000, j: 50 }}, 1);
s.zebra = e.resolver({{ elo: 1000, j: 50 }}, {{ elo: 1800, j: 50 }}, 1);
s.empate = e.resolver({{ elo: 1200, j: 50 }}, {{ elo: 1200, j: 50 }}, 0.5);
// piso do ELO
s.piso = e.resolver({{ elo: 100, j: 50 }}, {{ elo: 1500, j: 50 }}, 0);
s.congelado = e.resolver({{ elo: 1000, j: 0 }}, {{ elo: 1000, j: 0 }}, 1, true);
s.divisoes = [0, 999, 1000, 1399, 1400, 1999, 2000, 3500].map((x) => e.divisaoDe(x).id);
// pareamento rankeado: respeita a janela (100 no início) e escolhe o mais próximo
s.p1 = e.parear([{{ id: "a", elo: 1000, espera: 0 }}, {{ id: "b", elo: 1500, espera: 0 }}, {{ id: "c", elo: 1080, espera: 0 }}], true);
// quem espera 90 s aceita qualquer um
s.p2 = e.parear([{{ id: "a", elo: 1000, espera: 95 }}, {{ id: "b", elo: 2500, espera: 95 }}], true);
// longe demais dos dois lados: ninguém é pareado
s.p3 = e.parear([{{ id: "a", elo: 1000, espera: 0 }}, {{ id: "b", elo: 2500, espera: 0 }}], true);
// casual: ordem de chegada, sem repetir ninguém
s.p4 = e.parear([{{ id: "a", elo: 1, espera: 0 }}, {{ id: "b", elo: 3000, espera: 0 }}, {{ id: "c", elo: 5, espera: 0 }}], false);
// freio: a 3a vez contra a mesma pessoa na janela congela; depois de 1 hora libera
const h = new Map();
const t0 = 1_000_000;
s.freio = [];
for (let i = 0; i < 4; i++) {{
  s.freio.push(e.duplaCongelada(h, "x", "y", t0 + i));
  e.anotarDupla(h, "x", "y", t0 + i);
}}
s.freioOutraDupla = e.duplaCongelada(h, "x", "z", t0 + 10);
s.freioDepois = e.duplaCongelada(h, "y", "x", t0 + e.JANELA_DUPLA_MS + 100);
// ranking: ordena, não duplica a pessoa e corta no máximo
let top = [];
top = e.atualizarTop(top, {{ id: "a", n: "Ana", e: 1100 }});
top = e.atualizarTop(top, {{ id: "b", n: "Bia", e: 1300 }});
top = e.atualizarTop(top, {{ id: "a", n: "Ana", e: 1500 }});
s.top = top.map((x) => x.id + ":" + x.e);
s.corte = e.atualizarTop(Array.from({{ length: 15 }}, (_, i) => ({{ id: "p" + i, n: "p" + i, e: 1000 + i }})), {{ id: "novo", n: "N", e: 1 }}, 15).length;
console.log(JSON.stringify(s));
"""


@pytest.fixture(scope="module")
def s():
    if shutil.which("node") is None:
        pytest.skip("Node não instalado")
    r = subprocess.run(["node", "--input-type=module", "-e", SCRIPT], capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def test_elo_basico(s):
    assert (s["iguais"]["da"], s["iguais"]["db"]) == (20, -20)
    assert s["favorito"]["da"] >= 1 and s["favorito"]["da"] < 5  # favorito vencendo ganha pouco, mas ganha
    assert s["zebra"]["da"] > 18
    assert s["empate"]["da"] == 0 and s["empate"]["db"] == 0
    assert s["piso"]["a"] == 100  # ninguém cai abaixo do piso
    assert s["congelado"]["da"] == 0 and s["congelado"]["db"] == 0 and s["congelado"]["congelado"] is True


def test_divisoes(s):
    assert s["divisoes"] == ["filhote", "filhote", "bronze", "prata", "ouro", "diamante", "nove_caudas", "nove_caudas"]


def test_pareamento(s):
    assert s["p1"] == [["a", "c"]]  # b está longe demais; c é o mais próximo
    assert s["p2"] == [["a", "b"]]  # esperou 90 s: aceita qualquer ELO
    assert s["p3"] == []
    assert s["p4"] == [["a", "b"]]  # c sobra: ninguém entra duas vezes


def test_freio_de_farm_por_dupla(s):
    assert s["freio"] == [False, False, False, True]  # a partir da 3a partida registrada, congela
    assert s["freioOutraDupla"] is False
    assert s["freioDepois"] is False  # passou a janela de 1 hora


def test_ranking(s):
    assert s["top"] == ["a:1500", "b:1300"]
    assert s["corte"] == 15


# ------------------------------------------------------------------ segurança do motor (leitura do código)
def codigo(nome):
    return (SCRIPTS / "sistemas" / nome).read_text(encoding="utf-8")


def test_motor_protege_os_itens_e_o_sobrevivencia():
    js = codigo("duelos.js")
    assert "admitir(p," in js and "liberar(p" in js  # guarda-volumes dos minigames: copia, confere e só então limpa
    assert js.count("ev.cancel = true") >= 5  # dano fora da luta, golpe fatal, quebrar, interagir, explodir
    assert 'estado !== "luta"' in js and "terminar(d, oponente" in js  # ninguém morre de verdade
    assert "d.estado === \"cancelado\"" in js and "liberar(p); // chegou tarde" in js  # admissão que chega depois do cancelamento é devolvida
    assert "playerLeave" in js and "ganchos.sair" in js
    assert "e.remove()" in js and "PERMITIDOS" in js  # monstros somem da dimensão
    assert "Kitsune" not in js  # kits não incluem itens da coleção cosmética (zero P2W)


def test_mapas_fechados_e_simetricos():
    js = codigo("duelos_mapas.js")
    assert 'DIM_DUELOS = "vulpus:duelos"' in js and "VAGAS = 6" in js
    # nascimentos simétricos em x e dentro da arena
    m = re.search(r"METADE = (\d+)", js)
    assert m and int(m.group(1)) >= 15 + 3
    assert "ALTURA_MURO" in js and "construirArena" in js


def test_kits_sem_itens_proibidos():
    js = codigo("duelos.js")
    kits = js[js.index("export const KITS"):js.index("const kitDe")]
    assert "vulpus:" not in kits  # só itens do jogo base, nenhum item customizado
    assert "netherite" not in kits  # sem vantagem de equipamento raro
    assert kits.count('id: "') >= 4


def test_pacote_registra_modulo_e_perfil_mostra_elo():
    assert 'import "./sistemas/duelos.js";' in (SCRIPTS / "main.js").read_text(encoding="utf-8")
    assert "linhaPerfilDuelos(id)" in codigo("perfil.js")
    assert "menuDuelos" in codigo("menu_atividades.js")


def test_todos_os_ids_de_blocos_e_itens_existem_no_jogo():
    """O erro real do servidor ("377 blocos não puderam ser colocados") foi um id errado (red_nether_bricks). Confere tudo contra a lista oficial."""
    if shutil.which("node") is None:
        pytest.skip("Node não instalado")
    script = r"""
import fs from "node:fs";
import * as v from "@minecraft/vanilla-data";
const B = new Set(Object.values(v.MinecraftBlockTypes)), I = new Set(Object.values(v.MinecraftItemTypes));
const ids = (t) => [...new Set([...t.matchAll(/"(minecraft:[a-z_0-9]+)"/g)].map((x) => x[1]))];
const mapas = fs.readFileSync("vulpus_bp/scripts/sistemas/duelos_mapas.js", "utf8");
const motor = fs.readFileSync("vulpus_bp/scripts/sistemas/duelos.js", "utf8");
const kits = motor.slice(motor.indexOf("export const KITS"), motor.indexOf("const kitDe"));
console.log(JSON.stringify({ blocos: ids(mapas).filter((x) => !B.has(x)), itens: ids(kits).filter((x) => !I.has(x)), n: ids(mapas).length }));
"""
    r = subprocess.run(["node", "--input-type=module", "-e", script], capture_output=True, text=True, encoding="utf-8", timeout=60, cwd=SCRIPTS.parent.parent)
    assert r.returncode == 0, r.stderr
    s = json.loads(r.stdout)
    assert s["blocos"] == [] and s["itens"] == [] and s["n"] > 15


def test_paineis_de_moderacao_e_duelos_no_menu_da_staff():
    staff = codigo("staff.js")
    assert "menuModeracao" in staff and "menuDuelosStaff" in staff
    ban = codigo("banimento.js")
    assert "export async function menuModeracao" in ban and "podeBanir" in ban and "SO_ADMIN_BANE" in ban  # ban permanente só Admin/Dono, como no Discord
    assert "export async function menuDuelosStaff" in codigo("duelos.js")


def test_motor_leva_as_pessoas_antes_de_esperar_a_carga_da_arena():
    """A arena só carrega com alguém perto: esperar a carga ANTES de teleportar nunca termina (o duelo seria cancelado sempre)."""
    js = codigo("duelos.js")
    corpo = js[js.index("function preparar(d)"):js.index("// ---", js.index("function preparar(d)"))]
    assert corpo.index("pa.teleport(sp.a") < corpo.index("esperarCarga(dim")
