"""Fornalha do Nether e carne podre: regras puras (rodando o JS de verdade em Node) e a consistência dos arquivos do pack
(bloco, receitas, texturas, nomes). Nada disto roda dentro do Minecraft: o que depende do jogo está listado no relatório."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest
from PIL import Image

ADDON = Path(__file__).resolve().parent.parent / "addon"
BP = ADDON / "vulpus_bp"
RP = ADDON / "vulpus_rp"
REGRAS = (BP / "scripts/core/fornalha_regras.js").as_uri()

SCRIPT = rf"""
import * as v from "@minecraft/vanilla-data";
import * as r from "{REGRAS}";
const ids = new Set([...Object.values(v.MinecraftItemTypes), ...Object.values(v.MinecraftBlockTypes)]);
const s = {{}};
s.idsInexistentes = Object.entries(r.RECEITAS).flatMap(([e, x]) => [e, x.produto]).filter((i) => !ids.has(i));
s.tempos = [r.msPorItem(200, 1), r.msPorItem(200, 2), r.msPorItem(200, 10), r.msPorItem(200, 999), r.msPorItem(200, 0), r.msPorItem(200, NaN), r.msPorItem(40, 10)];
s.receitas = [r.receitaDe("minecraft:rotten_flesh"), r.receitaDe("minecraft:dirt") ?? null, r.receitaDe("minecraft:iron_ore").produto];
const base = {{ dono: "a", nome: "Ana", entrada: "minecraft:iron_ore", qtd: 10, velocidade: 2, agora: 1000, fila: [] }};
const t = r.criarTrabalho(base);
s.criar = [t.ok, t.trabalho.msItem, t.trabalho.produto, t.trabalho.entregue];
s.criarErros = [
  r.criarTrabalho({{ ...base, entrada: "minecraft:dirt" }}).motivo,
  r.criarTrabalho({{ ...base, fila: [1, 2, 3, 4] }}).motivo,
  r.criarTrabalho({{ ...base, qtd: 65 }}).motivo,
  r.criarTrabalho({{ ...base, qtd: 0 }}).motivo,
  r.criarTrabalho({{ ...base, qtd: 2.5 }}).motivo,
  r.criarTrabalho({{ ...base, fila: [1, 2, 3, 4], maxFila: 5 }}).ok,
];
const T = t.trabalho;
s.prontos = [r.prontosDe(T, 1000), r.prontosDe(T, 5999), r.prontosDe(T, 6000), r.prontosDe(T, 999999), r.prontosDe(T, 0)];
const fila = [T, {{ ...T, dono: "b", nome: "Bia" }}];
const copia = JSON.stringify(fila);
const c1 = r.coletar(fila, 1000 + 5000 * 4, "a");
s.coleta = [c1.entregar, c1.fila.map((x) => [x.dono, x.entregue]), c1.faltam, JSON.stringify(fila) === copia];
const c2 = r.coletar(c1.fila, 1000 + 5000 * 4, "a");
s.coleta2 = [c2.entregar, c2.faltam];
const c3 = r.coletar(fila, 1000 + 5000 * 10, "a");
s.coleta3 = [c3.entregar, c3.fila.map((x) => x.dono)];
const c4 = r.coletar(fila, 1000 + 5000 * 10, "x", true);
s.coleta4 = [c4.entregar, c4.fila.length];
s.liquidar = [r.liquidar(fila, 1000 + 5000 * 4), r.liquidar([], 5), r.liquidar([{{ ...T, entregue: 3 }}], 1000 + 5000 * 4)];
s.lerFila = [r.lerFila(undefined), r.lerFila([null, 3, {{}}, {{ ...T, qtd: 0 }}, {{ ...T, entregue: 10 }}, {{ ...T, msItem: "x" }}, T]).length, r.lerFila([{{ ...T, nome: 7 }}])[0].nome];
const bloco = {{ x: 10, y: 64, z: 10 }};
s.encosta = [
  r.encosta({{ x: 10.5, y: 64, z: 10.5 }}, bloco, 0.6, 1.8),
  r.encosta({{ x: 9.65, y: 64, z: 10.5 }}, bloco, 0.6, 1.8),
  r.encosta({{ x: 9.5, y: 64, z: 10.5 }}, bloco, 0.6, 1.8),
  r.encosta({{ x: 10.5, y: 65, z: 10.5 }}, bloco, 0.6, 1.8),
  r.encosta({{ x: 10.5, y: 62.1, z: 10.5 }}, bloco, 0.6, 1.8),
  r.encosta({{ x: 10.5, y: 62.3, z: 10.5 }}, bloco, 0.6, 1.8),
  r.encosta({{ x: 12, y: 64, z: 10.5 }}, bloco, 0.6, 1.8),
];
s.dano = [
  r.levaDano({{ temVida: true, ehJogador: true }}),
  r.levaDano({{ temVida: true, ehJogador: true, modo: "creative" }}),
  r.levaDano({{ temVida: true, ehJogador: true, modo: "spectator" }}),
  r.levaDano({{ temVida: true, ehJogador: true, modoStaff: true }}),
  r.levaDano({{ temVida: true, ehJogador: false }}),
  r.levaDano({{ temVida: false, ehJogador: false }}),
  r.levaDano({{ temVida: true, ehJogador: false, ehItem: true }}),
  r.levaDano({{ temVida: true, ehJogador: true, modo: "adventure" }}),
];
const p = (n) => ({{ d: "minecraft:overworld", x: n, y: 1, z: 2 }});
const a = r.adicionarPos([], p(1), 2);
const b = r.adicionarPos(a.lista, p(1), 2);
const c = r.adicionarPos(b.lista, p(2), 2);
const d = r.adicionarPos(c.lista, p(3), 2);
s.pos = [a.novo, b.novo, c.novo, d.cheio, d.lista.length, r.removerPos(c.lista, p(1)).length, r.chavePos(p(5)), r.lerPosicoes([p(1), {{ d: 1 }}, null, {{ ...p(2), x: 1.5 }}]).length];
s.espera = [r.formatarEspera(0), r.formatarEspera(1), r.formatarEspera(61000), r.formatarEspera(600000)];
s.limitar = [r.limitar(5, 1, 3), r.limitar(-1, 1, 3), r.limitar(NaN, 1, 3)];
// --- revisão: lotes em sequência, XP, tabela estendida, órfãs, pedaço ilegível
const A = r.criarTrabalho({{ ...base, qtd: 4, velocidade: 2, agora: 1000 }}).trabalho; // 4 × 5 s = 20 s
const B = r.criarTrabalho({{ ...base, qtd: 2, velocidade: 2, agora: 1500, fila: [A] }}).trabalho; // começa quando A acaba
const C = r.criarTrabalho({{ ...base, qtd: 2, velocidade: 2, agora: 99999, fila: [A] }}).trabalho; // fila já terminada: começa agora
s.sequencia = [A.inicio, B.inicio, r.fimDaFila([A, B]), C.inicio, r.fimDaFila([]), r.prontosDe(B, 1500), r.prontosDe(B, 21000 + 10000)];
s.xp = [A.xp, r.criarTrabalho({{ ...base, entrada: "minecraft:coal_ore" }}).trabalho.xp, r.criarTrabalho({{ ...base, entrada: "minecraft:cobblestone" }}).trabalho.xp];
const cx = r.coletar([{{ ...T, xp: 0.7 }}], 1000 + 5000 * 10, "a");
s.coletaXp = [cx.xp, r.xpDeColeta(7, 0.99), r.xpDeColeta(0.7, 0.5), r.xpDeColeta(0.7, 0.8), r.xpDeColeta(2.3, 0.2), r.xpDeColeta(2.3, 0.4), r.xpDeColeta(0, 0), r.xpDeColeta(NaN, 0), r.xpDeColeta(-3, 0)];
s.novasReceitas = [
  "minecraft:red_terracotta", "minecraft:light_gray_terracotta", "minecraft:stripped_oak_log", "minecraft:pale_oak_wood", "minecraft:stripped_cherry_wood",
  "minecraft:quartz_block", "minecraft:sandstone", "minecraft:red_sandstone", "minecraft:basalt", "minecraft:deepslate_bricks", "minecraft:deepslate_tiles", "minecraft:polished_blackstone_bricks",
].map((i) => r.receitaDe(i)?.produto ?? null);
s.totalReceitas = Object.keys(r.RECEITAS).length;
s.xpConferidos = Object.entries(r.XP_CONFERIDO).every(([k, v]) => r.RECEITAS[k]?.xp === v && v > 0);
s.chaves = [r.posDeChave("minecraft:overworld|10,64,-3"), r.posDeChave("lixo"), r.posDeChave("a|1,2"), r.posDeChave(undefined)];
s.orfas = r.posicoesOrfas(["minecraft:overworld|1,1,1", "minecraft:overworld|2,2,2", "invalida"], [{{ d: "minecraft:overworld", x: 1, y: 1, z: 1 }}]);
s.donos = r.donosDaFila([{{ ...T, dono: "a", nome: "Ana" }}, {{ ...T, dono: "b", nome: "" }}, {{ ...T, dono: "a", nome: "Ana2" }}]);
const bom = {{ k: "k1", f: [T] }};
s.shard = [
  r.lerShardBruto(undefined),
  r.lerShardBruto("{{oops"),
  r.lerShardBruto("123"),
  r.lerShardBruto(JSON.stringify([bom, {{ k: 5, f: [] }}, {{ k: "k2", f: [T, {{ lixo: true }}] }}])),
];
console.log(JSON.stringify(s));
"""


@pytest.fixture(scope="module")
def r():
    if not shutil.which("node"):
        pytest.skip("node não instalado")
    saida = subprocess.run(["node", "--input-type=module", "-e", SCRIPT], cwd=ADDON, capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert saida.returncode == 0, saida.stderr
    return json.loads(saida.stdout)


def test_ids_da_tabela_de_fundicao_existem_no_jogo(r):
    assert r["idsInexistentes"] == []


def test_tempo_de_fundicao_e_mais_rapido_que_a_fornalha_comum(r):
    comum, dobro, maximo, acima, zero, nan, minimo = r["tempos"]
    assert comum == 10000 and dobro == 5000 and maximo == 1000
    assert acima == maximo
    assert zero == comum and nan == comum  # velocidade inválida vira 1: nunca mais lenta, nunca instantânea
    assert minimo == 500  # mesmo no limite, meio segundo por item
    assert r["receitas"][0] == {"produto": "minecraft:leather", "ticks": 200, "xp": 0}  # receita não vanilla: sem XP
    assert r["receitas"][1] is None and r["receitas"][2] == "minecraft:iron_ingot"


def test_criar_trabalho_valida(r):
    assert r["criar"] == [True, 5000, "minecraft:iron_ingot", 0]
    assert r["criarErros"] == ["sem_receita", "fila_cheia", "quantidade", "quantidade", "quantidade", True]


def test_produtos_saem_aos_poucos_e_nada_se_perde(r):
    assert r["prontos"] == [0, 0, 1, 10, 0]
    assert r["coleta"] == [[{"id": "minecraft:iron_ingot", "qtd": 4}], [["a", 4], ["b", 0]], 6, True]  # a fila original não é alterada
    assert r["coleta2"] == [[], 6]
    assert r["coleta3"] == [[{"id": "minecraft:iron_ingot", "qtd": 10}], ["b"]]
    assert r["coleta4"] == [[{"id": "minecraft:iron_ingot", "qtd": 20}], 0]  # staff leva o de todos
    # quebrar a fornalha devolve produto pronto + entrada que não fundiu: 2 trabalhos de 10, 4 prontos cada
    assert r["liquidar"][0] == [{"id": "minecraft:iron_ingot", "qtd": 8}, {"id": "minecraft:iron_ore", "qtd": 12}]
    assert r["liquidar"][1] == []
    assert r["liquidar"][2] == [{"id": "minecraft:iron_ingot", "qtd": 1}, {"id": "minecraft:iron_ore", "qtd": 6}]


def test_fila_lida_do_disco_descarta_lixo(r):
    assert r["lerFila"] == [[], 1, ""]


def test_dano_ao_encostar_como_o_cacto(r):
    assert r["encosta"] == [True, True, False, False, False, True, False]
    assert r["dano"] == [True, False, False, False, True, False, False, True]


def test_registro_de_posicoes_tem_limite(r):
    assert r["pos"] == [True, False, True, True, 2, 1, "minecraft:overworld|5,1,2", 1]
    assert r["espera"] == ["0s", "1s", "1min 01s", "10min 00s"]
    assert r["limitar"] == [3, 1, 1]


# ---------------------------------------------------------------- arquivos do pack
def carregar(p: Path):
    return json.loads(p.read_text(encoding="utf-8"))


def test_receita_da_fornalha_e_a_do_pedido():
    d = carregar(BP / "recipes/fornalha_nether.json")["minecraft:recipe_shaped"]
    assert d["description"]["identifier"] == "vulpus:fornalha_nether"
    assert d["pattern"] == ["CCC", "C C", "NNN"]  # 5 pedregulhos em cima e nos lados, 3 rochas do Nether embaixo
    assert d["key"] == {"C": {"item": "minecraft:cobblestone"}, "N": {"item": "minecraft:netherrack"}}
    assert d["result"] == {"item": "vulpus:fornalha_nether", "count": 1}
    assert "crafting_table" in d["tags"]
    assert "".join(d["pattern"]).count("C") == 5 and "".join(d["pattern"]).count("N") == 3
    assert all(len(linha) == 3 for linha in d["pattern"])


def test_receitas_da_carne_podre():
    couro = carregar(BP / "recipes/carne_podre_para_couro.json")["minecraft:recipe_furnace"]
    assert couro["input"] == "minecraft:rotten_flesh" and couro["output"] == "minecraft:leather"
    assert {"furnace", "smoker", "campfire", "soul_campfire"} == set(couro["tags"])
    po = carregar(BP / "recipes/carne_podre_para_po_de_osso.json")["minecraft:recipe_shapeless"]
    assert po["ingredients"] == [{"item": "minecraft:rotten_flesh"}] * 4  # 4 carnes podres: sumidouro, não vira fazenda de pó de osso
    assert po["result"] == {"item": "minecraft:bone_meal", "count": 1}
    fonte = (BP / "scripts/core/fornalha_regras.js").read_text(encoding="utf-8")
    assert '["minecraft:rotten_flesh", "minecraft:leather"]' in fonte  # a fornalha do Nether funde igual às comuns


def test_identificadores_das_receitas_sao_unicos():
    ids = []
    for arq in sorted((BP / "recipes").glob("*.json")):
        d = carregar(arq)
        corpo = next(v for k, v in d.items() if k.startswith("minecraft:recipe_"))
        ids.append(corpo["description"]["identifier"])
    assert len(ids) == len(set(ids))


def test_bloco_texturas_e_nomes_batem():
    b = carregar(BP / "blocks/fornalha_nether.json")["minecraft:block"]
    assert b["description"]["identifier"] == "vulpus:fornalha_nether"
    assert b["description"]["states"] == {"vulpus:acesa": [False, True]}  # nasce apagada: acende com isqueiro
    terreno = carregar(RP / "textures/terrain_texture.json")["texture_data"]
    usadas = set()
    instancias = [b["components"]["minecraft:material_instances"]] + [p["components"]["minecraft:material_instances"] for p in b["permutations"] if "minecraft:material_instances" in p["components"]]
    for mi in instancias:
        assert set(mi) == {"up", "down", "north", "south", "east", "west"}
        usadas |= {v["texture"] for v in mi.values()}
    assert usadas and usadas <= set(terreno)
    for nome in usadas:
        png = RP / (terreno[nome]["textures"] + ".png")
        assert png.exists() and Image.open(png).size == (16, 16), png
    acesa = next(p for p in b["permutations"] if p["condition"] == "q.block_state('vulpus:acesa') == true")
    assert acesa["components"]["minecraft:light_emission"] > b["components"]["minecraft:light_emission"]
    assert acesa["components"]["minecraft:material_instances"]["north"]["texture"] == "vulpus_fornalha_nether_frente_acesa"
    assert b["components"]["minecraft:material_instances"]["north"]["texture"] == "vulpus_fornalha_nether_frente_apagada"
    rotacoes = {p["condition"].split("== ")[1].strip("'"): p["components"]["minecraft:transformation"]["rotation"][1] for p in b["permutations"] if "minecraft:transformation" in p["components"]}
    assert rotacoes == {"north": 180, "west": 270, "south": 0, "east": 90}
    for lang in ("pt_BR", "en_US"):
        assert "tile.vulpus:fornalha_nether.name=" in (RP / f"texts/{lang}.lang").read_text(encoding="utf-8")


def test_configuracoes_da_fornalha_estao_declaradas_em_todos_os_lugares():
    cfg = (BP / "scripts/config.js").read_text(encoding="utf-8")
    staff = (BP / "scripts/sistemas/staff.js").read_text(encoding="utf-8")
    textos = (BP / "scripts/textos/staff.js").read_text(encoding="utf-8")
    for chave in ("fornalhaLigada", "fornalhaVelocidade", "fornalhaDano", "fornalhaMaxFila", "fornalhaMaxLote"):
        assert f"  {chave}:" in cfg and f'"{chave}"' in staff and f"  {chave}:" in textos, chave
    assert 'import "./sistemas/fornalha_nether.js";' in (BP / "scripts/main.js").read_text(encoding="utf-8")


def test_lotes_na_fila_funcionam_um_de_cada_vez(r):
    inicioA, inicioB, fim, inicioC, fimVazia, prontosB0, prontosB1 = r["sequencia"]
    assert inicioA == 1000 and inicioB == 1000 + 4 * 5000  # B só começa quando A acaba (não junto)
    assert fim == inicioB + 2 * 5000 and inicioC == 99999 and fimVazia == 0
    assert prontosB0 == 0 and prontosB1 == 2


def test_xp_de_coleta_como_a_fornalha_comum(r):
    assert r["xp"] == [0.7, 0.1, 0]  # só receitas com valor conferido ganham XP; as demais ficam em 0 até alguém conferir
    xp_total, sete, a, b, c, d, zero, nan, neg = r["coletaXp"]
    assert xp_total == pytest.approx(7.0) and sete == 7
    assert (a, b) == (1, 0)  # 0,7: com sorteio abaixo de 0,7 dá 1; acima, 0
    assert (c, d) == (3, 2) and zero == 0 and nan == 0 and neg == 0
    assert r["xpConferidos"] is True


def test_tabela_estendida_com_receitas_vanilla(r):
    assert r["novasReceitas"] == [
        "minecraft:red_glazed_terracotta", "minecraft:silver_glazed_terracotta", "minecraft:charcoal", "minecraft:charcoal", "minecraft:charcoal",
        "minecraft:smooth_quartz", "minecraft:smooth_sandstone", "minecraft:smooth_red_sandstone", "minecraft:smooth_basalt",
        "minecraft:cracked_deepslate_bricks", "minecraft:cracked_deepslate_tiles", "minecraft:cracked_polished_blackstone_bricks",
    ]
    assert r["totalReceitas"] > 100  # (os ids foram conferidos contra o @minecraft/vanilla-data em test_ids_da_tabela_de_fundicao_existem_no_jogo)


def test_filas_orfas_pedacos_ilegiveis_e_donos(r):
    assert r["chaves"][0] == {"d": "minecraft:overworld", "x": 10, "y": 64, "z": -3} and r["chaves"][1:] == [None, None, None]
    assert r["orfas"] == [{"d": "minecraft:overworld", "x": 2, "y": 2, "z": 2}]  # a registrada e a chave inválida ficam de fora
    assert r["donos"] == [{"id": "a", "nome": "Ana"}, {"id": "b", "nome": "?"}]
    vazio, ilegivel, nao_lista, misto = r["shard"]
    assert vazio == {"legivel": True, "itens": [], "descartados": 0}
    assert ilegivel["legivel"] is False and nao_lista["legivel"] is False
    assert misto["legivel"] is True and misto["descartados"] == 2 and [i["k"] for i in misto["itens"]] == ["k1", "k2"]  # lote inválido e entrada inválida são contados


def test_bloco_e_imovel_para_pistoes_no_formato_certo():
    d = carregar(BP / "blocks/fornalha_nether.json")
    assert d["format_version"] == "1.21.100"  # minecraft:movable saiu do experimental nesta versão
    assert d["minecraft:block"]["components"]["minecraft:movable"] == {"movement_type": "immovable"}
