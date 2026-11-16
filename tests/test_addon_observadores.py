"""Regras puras dos Observadores (cone de visão, olhar acumulado, estados, local de aparição, rota de fuga, frequência, peles, nomes), com o JS de verdade em Node."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

ARQUIVO = (Path(__file__).resolve().parent.parent / "addon/vulpus_bp/scripts/core/observadores_regras.js").as_uri()

SCRIPT = (
    r"""
import * as r from "__ARQUIVO__";
function semente(a) { return function () { a |= 0; a = (a + 0x6d2b79f5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
const rand = semente(12345);
const out = {};

// geometria
const o = { x: 0, y: 0, z: 0 };
out.angulos = [r.anguloVisao({ x: 0, y: 0, z: 1 }, o, { x: 0, y: 0, z: 10 }), r.anguloVisao({ x: 0, y: 0, z: 1 }, o, { x: 10, y: 0, z: 0 }), r.anguloVisao({ x: 0, y: 0, z: 1 }, o, { x: 0, y: 0, z: -3 }), r.anguloVisao({ x: 0, y: 0, z: 0 }, o, { x: 1, y: 0, z: 0 })].map((n) => Math.round(n));
out.yaws = [r.yawPara(o, { x: 0, y: 0, z: 5 }), r.yawPara(o, { x: 5, y: 0, z: 0 }), Math.abs(r.yawPara(o, { x: 0, y: 0, z: -5 }))].map((n) => Math.round(n));
out.giro = [r.girarAte(10, 350, 15), r.girarAte(0, 5, 15), r.difAngulo(170, -170)];
out.cone = [r.dentroDoCone({ x: 0, y: 0, z: 1 }, o, { x: 1, y: 0, z: 10 }, 10), r.dentroDoCone({ x: 0, y: 0, z: 1 }, o, { x: 10, y: 0, z: 10 }, 10)];

// olhar acumulado: só passa do limite depois de N segundos olhando; ao desviar, desce
const perso = r.PERSONALIDADES.parado;
const lim = r.limiteOlhar(perso, 3);
let s = 0, t = 0, quando = -1;
for (let i = 0; i < 100; i++) { s = r.acumularOlhar(s, true, 0.25); t += 0.25; if (s >= lim && quando < 0) quando = t; }
out.olhar = { lim, quando, aposDesviar: r.acumularOlhar(2, false, 1), imediato: r.limiteOlhar(r.PERSONALIDADES.imediato, 3), minimo: r.limiteOlhar(r.PERSONALIDADES.imediato, 0.1) };

// máquina: percebe o olhar só depois de acumular; foge; só some escondido
const base = { tSeg: 5, idadeSeg: 20, dist: 30, olhandoAgora: true, olharSeg: 0.5, visivel: true, escondido: false, vistoAlgumaVez: true, jogadorPerto: false, temRota: true, chegou: false, vidaAlvoSeg: 100, limiteOlharSeg: 3.6, esperaSemVerSeg: 90 };
out.fluxo = [
  r.proximoEstado("observando", base, perso, rand).estado,
  r.proximoEstado("percebendo", { ...base, olharSeg: 2 }, perso, rand).estado,
  r.proximoEstado("percebendo", { ...base, olharSeg: 3.7 }, perso, rand).estado,
  r.proximoEstado("sendo_observado", base, perso, rand).estado,
  r.proximoEstado("sendo_observado", { ...base, temRota: false }, perso, rand).estado,
  r.proximoEstado("sendo_observado", base, r.PERSONALIDADES.recuo_lento, rand).estado,
  r.proximoEstado("procurando_cobertura", { ...base, escondido: true, visivel: false }, perso, rand).estado,
  r.proximoEstado("desaparecendo", base, perso, rand).estado,
  r.proximoEstado("desaparecendo", { ...base, escondido: true, visivel: false }, perso, rand).estado,
  r.proximoEstado("observando", { ...base, jogadorPerto: true }, perso, rand).estado,
  r.proximoEstado("oculto", { ...base, olhandoAgora: false, visivel: false, idadeSeg: 200 }, perso, rand).estado,
  r.proximoEstado("observando", { ...base, olhandoAgora: false, idadeSeg: 500, vidaAlvoSeg: 100 }, perso, rand).estado,
];
out.remover = [r.podeRemover({ visivel: true, checagensOcultas: 5 }), r.podeRemover({ visivel: false, checagensOcultas: 1 }), r.podeRemover({ visivel: false, checagensOcultas: 2 })];

// invariante: AGUARDANDO (remoção) NUNCA com o jogador podendo ver
let violou = 0, total = 0;
const estados = Object.values(r.ESTADOS);
for (let i = 0; i < 20000; i++) {
  const c = { tSeg: rand() * 40, idadeSeg: rand() * 300, dist: 5 + rand() * 50, olhandoAgora: rand() < 0.5, olharSeg: rand() * 6, visivel: rand() < 0.5, escondido: rand() < 0.5, vistoAlgumaVez: rand() < 0.5, jogadorPerto: rand() < 0.2, temRota: [true, false, undefined][Math.floor(rand() * 3)], chegou: rand() < 0.3, vidaAlvoSeg: 20 + rand() * 100, limiteOlharSeg: 1 + rand() * 4, esperaSemVerSeg: 90 };
  const p = r.sortearPersonalidade(rand);
  for (const e of estados) { const n = r.proximoEstado(e, c, p, rand); total++; if (n.estado === "aguardando" && e === "desaparecendo" && (c.visivel || !c.escondido)) violou++; if (!estados.includes(n.estado)) violou++; }
}
out.invariante = { violou, total };

// local de aparição: nunca na frente, nunca fora da faixa, nunca protegido; prefere cobertura
const cfgL = { distMin: 24, distMax: 48, anguloMin: 95 };
let ruim = 0, validos = 0;
for (let i = 0; i < 20000; i++) {
  const c = { dist: rand() * 70, anguloGraus: rand() * 180, chao: rand() < 0.9, folga: rand() < 0.9, cobertura: Math.floor(rand() * 10), luz: Math.floor(rand() * 16), caverna: rand() < 0.2, corredor: rand() < 0.2, protegido: rand() < 0.1, outroVe: rand() < 0.1 };
  const n = r.pontuarLocal(c, cfgL, rand);
  if (Number.isFinite(n)) { validos++; if (c.anguloGraus < 95 || c.dist < 24 || c.dist > 48 || c.protegido || !c.chao || !c.folga || c.outroVe) ruim++; }
}
out.local = { ruim, validos };
let ganhaCobertura = 0;
for (let i = 0; i < 500; i++) {
  const a = r.pontuarLocal({ dist: 30, anguloGraus: 150, chao: true, folga: true, cobertura: 7, luz: 5, caverna: false, corredor: false, protegido: false }, cfgL, rand);
  const b = r.pontuarLocal({ dist: 30, anguloGraus: 150, chao: true, folga: true, cobertura: 0, luz: 5, caverna: false, corredor: false, protegido: false }, cfgL, rand);
  if (a > b) ganhaCobertura++;
}
out.coberturaGanha = ganhaCobertura;
out.escolher = [r.escolherLocal([], rand) ?? null, r.escolherLocal([{ c: "a", nota: -Infinity }], rand) ?? null, r.escolherLocal([{ c: "a", nota: 1 }, { c: "b", nota: 5 }], rand, 1)];

// rota de fuga: parede em x=3 (com vão em z=3); quem está em x=8 quer chegar a x>=11
const andavel = (x, z) => x >= -2 && x <= 12 && z >= -3 && z <= 3 && !(x === 3 && z >= -3 && z <= 2);
const viz = (x, y, z) => [[1, 0], [-1, 0], [0, 1], [0, -1]].map(([dx, dz]) => [x + dx, y, z + dz]).filter(([a, , b]) => andavel(a, b));
const rota = r.encontrarRota({ x: 8, y: 0, z: 0 }, viz, (x) => x >= 11, 200);
const sem = r.encontrarRota({ x: 8, y: 0, z: 0 }, viz, () => false, 200);
const curta = r.encontrarRota({ x: 8, y: 0, z: 0 }, viz, (x) => x >= 11, 2);
out.rota = { tam: rota ? rota.length : -1, fim: rota ? rota[rota.length - 1] : null, passosAdjacentes: rota ? rota.every((p, i) => Math.abs(p.x - (i ? rota[i - 1].x : 8)) + Math.abs(p.z - (i ? rota[i - 1].z : 0)) === 1) : false, sem, curta };

// frequência: simula 150 jogadores por 60 horas, passos de 10 s; aparições duram 90 s
const cfgF = { minMin: 25, maxMin: 60, chancePct: 40, regiaoMin: 20, maxGlobal: 3 };
const g = r.criarGovernador(cfgF, rand);
const ids = Array.from({ length: 150 }, (_, i) => "j" + i);
const aparicoes = {}; const fim = []; let maxSimultaneo = 0, regiaoViolou = 0;
const ultimaReg = {};
for (let agora = 0; agora < 60 * 3600; agora += 10) {
  while (fim.length && fim[0] <= agora) fim.shift();
  maxSimultaneo = Math.max(maxSimultaneo, fim.length);
  for (const id of ids) {
    g.jogou(id, 10);
    const reg = "r" + (Number(id.slice(1)) % 40);
    const v = g.avaliar(id, { agoraSeg: agora, ativosGlobal: fim.length, ativoDoJogador: false, regiao: reg, outroPerto: false });
    if (v === "tentar") {
      if (ultimaReg[reg] !== undefined && agora - ultimaReg[reg] < cfgF.regiaoMin * 60) regiaoViolou++;
      ultimaReg[reg] = agora;
      g.apareceu(id, agora, reg); fim.push(agora + 90); (aparicoes[id] ??= []).push(agora);
    }
  }
}
const intervalos = Object.values(aparicoes).flatMap((l) => l.slice(1).map((t, i) => (t - l[i]) / 60));
const media = intervalos.reduce((a, b) => a + b, 0) / intervalos.length;
const dp = Math.sqrt(intervalos.reduce((a, b) => a + (b - media) ** 2, 0) / intervalos.length);
out.freq = { n: intervalos.length, media, cv: dp / media, minimo: Math.min(...intervalos), maxSimultaneo, regiaoViolou };
const g2 = r.criarGovernador(cfgF, rand);
g2.jogou("novo", 60);
out.novato = g2.avaliar("novo", { agoraSeg: 60, ativosGlobal: 0, ativoDoJogador: false, regiao: "x", outroPerto: false });
const ctx = (extra) => ({ agoraSeg: 1e6, ativosGlobal: 0, ativoDoJogador: false, regiao: "x", outroPerto: false, ...extra });
const pronto = () => { const gg = r.criarGovernador({ ...cfgF, chancePct: 100 }, rand); gg.jogou("a", 1e6); return gg; };
out.motivos = [
  pronto().avaliar("a", ctx({ ativoDoJogador: true })),
  pronto().avaliar("a", ctx({ ativosGlobal: 3 })),
  pronto().avaliar("a", ctx({ outroPerto: true })),
  pronto().avaliar("a", ctx({})),
  (() => { const gg = pronto(); gg.apareceu("b", 1e6 - 60, "x"); return gg.avaliar("a", ctx({})); })(),
];
const gc = pronto();
gc.cancelada("a", 1e6);
out.cancelada = gc.avaliar("a", ctx({}));

// peles: nunca a mesma duas vezes seguidas, todas aparecem, bem distribuídas
const est = { sacola: [], ultima: -1 };
const seq = Array.from({ length: 20000 }, () => r.proximaPele(est, rand, 4));
const contagem = [0, 0, 0, 0]; let repetiu = 0;
seq.forEach((p, i) => { contagem[p]++; if (i && seq[i - 1] === p) repetiu++; });
out.peles = { repetiu, contagem, primeiras: seq.slice(0, 4).sort() };

// nomes: nunca iguais aos proibidos; só às vezes têm nome
const proibidos = new Set(["kaiwolf"]);
let comNome = 0, igual = 0;
for (let i = 0; i < 20000; i++) { const n = r.escolherNome(rand, 35, proibidos); if (n) comNome++; if (proibidos.has(n.toLowerCase())) igual++; }
out.nomes = { frac: comNome / 20000, igual, semChance: r.escolherNome(() => 0.99, 35, new Set()), comChance: r.escolherNome(() => 0.0, 35, new Set()).length > 0 };

const vistas = new Set();
for (let i = 0; i < 2000; i++) vistas.add(r.sortearPersonalidade(rand).id);
out.personalidades = [...vistas].sort();
out.regiao = [r.regiaoDe("minecraft:overworld", { x: 300, y: 64, z: -10 }), r.linhaDebug({ estado: "observando", dist: 31.2, olharSeg: 1.25, los: true, rota: 4, perso: "parado" })];
console.log(JSON.stringify(out));
"""
).replace("__ARQUIVO__", ARQUIVO)


def rodar() -> dict:
    node = shutil.which("node")
    if node is None:
        pytest.skip("Node não instalado")
    saida = subprocess.run([node, "--input-type=module", "-e", SCRIPT], capture_output=True, text=True, encoding="utf-8", timeout=120, check=True)
    return json.loads(saida.stdout)


@pytest.fixture(scope="module")
def d() -> dict:
    return rodar()


def test_geometria_do_olhar(d):
    assert d["angulos"] == [0, 90, 180, 0]
    assert d["yaws"] == [0, -90, 180]
    assert d["giro"] == [-5, 5, 20]  # 10 -> 350 gira pelo caminho curto; 170 -> -170 são 20 graus no sentido positivo
    assert d["cone"] == [True, False]


def test_olhar_acumulado_so_dispara_depois_do_tempo(d):
    o = d["olhar"]
    assert o["lim"] == pytest.approx(3.6)
    assert 3.6 <= o["quando"] <= 3.9  # só depois de ~3,6 s olhando direto
    assert o["aposDesviar"] == 0.5  # ao desviar o olhar, desce 1,5 vez mais rápido
    assert o["imediato"] == pytest.approx(0.9) and o["minimo"] == 0.6  # o "imediato" é arisco; nunca abaixo de 0,6 s


def test_maquina_de_estados_e_regra_de_nunca_ser_visto_sumindo(d):
    assert d["fluxo"] == [
        "percebendo",  # observando + olhado
        "percebendo",  # ainda acumulando (2 s < 3,6 s): continua percebendo
        "sendo_observado",  # passou do limite
        "procurando_cobertura",  # foge
        "agachado",  # sem rota de fuga: agacha na cobertura em vez de sumir
        "recuando",  # personalidade de recuo lento
        "desaparecendo",  # escondido
        "desaparecendo",  # visível: NÃO pode virar "aguardando" (remoção)
        "aguardando",  # escondido e fora de vista: aí sim
        "procurando_cobertura",  # jogador chegou perto
        "desaparecendo",  # ninguém o viu: some sozinho
        "desaparecendo",  # passou o tempo e ninguém olha
    ]
    assert d["remover"] == [False, False, True]
    assert d["invariante"]["violou"] == 0 and d["invariante"]["total"] == 20000 * 9


def test_local_de_aparicao_nunca_na_frente_nem_fora_da_faixa(d):
    assert d["local"]["ruim"] == 0 and d["local"]["validos"] > 500
    assert d["coberturaGanha"] > 450  # cobertura pesa muito mais que o sorteio
    assert d["escolher"] == [None, None, "b"]


def test_rota_de_fuga_por_chao(d):
    r = d["rota"]
    assert r["tam"] > 0 and r["fim"]["x"] >= 11 and r["passosAdjacentes"] is True
    assert r["sem"] is None and r["curta"] is None  # sem destino ou orçamento curto demais: sem rota (o jogo usa a alternativa de agachar)


def test_frequencia_rara_sem_periodo_e_com_limites(d):
    f = d["freq"]
    assert f["n"] > 300
    assert 28 <= f["media"] <= 95  # raro: uma aparição a cada ~meia hora ou mais de jogo, por jogador
    assert f["minimo"] >= 21  # nunca antes do prazo mínimo (25 min menos 10% de jitter)
    assert f["cv"] > 0.15  # sem período fixo para o jogador descobrir
    assert f["maxSimultaneo"] <= 3  # teto global respeitado em 60 h simuladas
    assert f["regiaoViolou"] == 0
    assert d["novato"] == "cedo"
    assert d["motivos"] == ["ja_ativo", "limite_global", "outro_perto", "tentar", "regiao_descansando"]
    assert d["cancelada"] == "adiado"  # lugar ruim: espera 1 a 4 minutos antes de tentar de novo


def test_peles_alternam_sem_repetir_e_nomes_sao_ficticios(d):
    p = d["peles"]
    assert p["repetiu"] == 0 and p["primeiras"] == [0, 1, 2, 3]
    assert all(abs(c - 5000) < 400 for c in p["contagem"])
    n = d["nomes"]
    assert 0.30 <= n["frac"] <= 0.40 and n["igual"] == 0 and n["semChance"] == "" and n["comChance"] is True
    assert d["personalidades"] == ["curto", "imediato", "parado", "parcial", "recuo_lento"]
    assert d["regiao"][0] == "minecraft:overworld:1,-1" and "observando" in d["regiao"][1]


def test_figura_parece_jogador_e_nao_vaza_nome_de_entidade():
    """O dono viu 'nome comum de entidade' em cima da figura. Para parecer gente: nome SEMPRE visível (um jogador tem),
    nome sempre sorteado e nenhuma chave crua de tradução sobrando."""
    import json as js
    raiz = Path(__file__).resolve().parent.parent / "addon"
    ent = js.loads((raiz / "vulpus_bp/entities/vulto.json").read_text(encoding="utf-8"))["minecraft:entity"]
    assert ent["components"]["minecraft:nameable"]["always_show"] is True
    assert "observadoresNomePct: 100" in (raiz / "vulpus_bp/scripts/config.js").read_text(encoding="utf-8")
    for idioma in ("pt_BR", "en_US"):
        linhas = (raiz / f"vulpus_rp/texts/{idioma}.lang").read_text(encoding="utf-8-sig").splitlines()
        assert "entity.vulpus:vulto.name=" in linhas, f"{idioma}: sem a chave, o jogo mostra 'entity.vulpus:vulto.name' na tela"


def test_truques_psicologicos_nao_gastam_sorteio_nem_deixam_tarefa():
    """O 'entrou no jogo' e o piscar do nome são decididos por hash do id e conferidos pelo cérebro. Se voltarem a usar
    Math.random ou runTimeout dentro de criarObservador, o mundo de teste muda de caminho e sobram tarefas penduradas."""
    src = (Path(__file__).resolve().parent.parent / "addon/vulpus_bp/scripts/sistemas/observadores.js").read_text(encoding="utf-8")
    bloco = src[src.index("export function criarObservador"):src.index("function virarOrfao")]
    assert "Math.random()" not in bloco.replace("escolherNome(Math.random", "")
    assert "runTimeout" not in bloco
    assert "multiplayer.player.joined" in src and "multiplayer.player.left" in src
    assert "hashDe(ent.id)" in src
