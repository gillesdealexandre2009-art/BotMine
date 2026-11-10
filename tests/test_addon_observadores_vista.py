"""Regras puras novas dos Observadores (revisão técnica): geometria do raio contra o bloco (sem faceLocation), obstrução que nunca "esconde" por esgotar tentativas,
classificação de vista por jogador (cobertura, longe, de costas), prazo de vida, busca de rota repartida em voltas e a saída forçada da máquina de estados. Node de verdade."""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent
ARQUIVO = (RAIZ / "addon/vulpus_bp/scripts/core/observadores_regras.js").as_uri()

SCRIPT = (
    r"""
import * as r from "__ARQUIVO__";
const out = {};
const un = (x, y, z) => { const n = Math.hypot(x, y, z); return { x: x / n, y: y / n, z: z / n }; };

// ---- raio contra a caixa de um bloco (canto mínimo), sem depender do faceLocation
const A = r.intersecaoBloco({ x: 0.5, y: 64.5, z: 0.5 }, { x: 0, y: 0, z: 1 }, 0, 64, 5); // bloco em z 5..6, raio andando em +z
out.caixa = [A.entra, A.sai, r.intersecaoBloco({ x: 0.5, y: 64.5, z: 0.5 }, { x: 0, y: 0, z: 1 }, 3, 64, 5), r.intersecaoBloco({ x: 0.5, y: 64.5, z: 0.5 }, { x: 0, y: 0, z: -1 }, 0, 64, 5)];
const dentro = r.intersecaoBloco({ x: 0.5, y: 64.5, z: 5.5 }, { x: 0, y: 0, z: 1 }, 0, 64, 5); // origem dentro do bloco
out.dentro = [dentro.entra, dentro.sai];
const diag = r.intersecaoBloco({ x: 0, y: 64.5, z: 0 }, un(1, 0, 1), 3, 64, 3);
out.diag = [Number(diag.entra.toFixed(4)), Number(diag.sai.toFixed(4))];

// leitura de um acerto: alvo dentro do bloco achado, bloco da própria origem, quanto avançar
const o0 = { x: 0.5, y: 64.5, z: 0.5 };
out.leitura = {
  alvoNoBloco: r.leituraDoAcerto(o0, { x: 0, y: 0, z: 1 }, { x: 0, y: 64, z: 5 }, { x: 0.5, y: 64.5, z: 5.4 }, 4.9).alvoNoBloco,
  alvoLonge: r.leituraDoAcerto(o0, { x: 0, y: 0, z: 1 }, { x: 0, y: 64, z: 5 }, { x: 0.5, y: 64.5, z: 9 }, 8.5).alvoNoBloco,
  daOrigem: r.leituraDoAcerto({ x: 0.5, y: 64.5, z: 5.5 }, { x: 0, y: 0, z: 1 }, { x: 0, y: 64, z: 5 }, { x: 0.5, y: 64.5, z: 9 }, 3.5).daOrigem,
  avanca: Number(r.leituraDoAcerto(o0, { x: 0, y: 0, z: 1 }, { x: 0, y: 64, z: 5 }, { x: 0.5, y: 64.5, z: 9 }, 8.5).avancar.toFixed(3)),
  // a API achou um bloco que a geometria não confirma: avança mesmo assim (nunca fica parado em loop)
  semGeometria: r.leituraDoAcerto(o0, { x: 0, y: 0, z: 1 }, { x: 40, y: 64, z: 5 }, { x: 0.5, y: 64.5, z: 9 }, 8.5).avancar > 0,
};

// ---- obstrução: folhas só bloqueiam de vez com 3 ou mais; esgotar as tentativas NUNCA devolve "bloqueado"
const f = (n) => Array.from({ length: n }, () => ({ folha: true }));
out.obstrucao = [r.resumirObstrucao([], "fim"), r.resumirObstrucao(f(1), "fim"), r.resumirObstrucao(f(2), "fim"), r.resumirObstrucao(f(3), "fim"), r.resumirObstrucao([{ folha: false }], "fim"), r.resumirObstrucao([], "solido"), r.resumirObstrucao([], "esgotou"), r.resumirObstrucao(f(2), "esgotou"), r.resumirObstrucao(f(4), "esgotou")];

// ---- o debug do dono: faceLocation relativo ao bloco ou em coordenadas do mundo?
out.face = [
  r.interpretarFace({ x: 200, y: 65, z: -40 }, { x: 0.5, y: 0.2, z: 1 }),
  r.interpretarFace({ x: 200, y: 65, z: -40 }, { x: 200.5, y: 65.2, z: -39 }),
  r.interpretarFace({ x: 0, y: 0, z: 0 }, { x: 0.5, y: 0.5, z: 0 }),
  r.interpretarFace({ x: 200, y: 65, z: -40 }, { x: 500, y: 9, z: 9 }),
];

// ---- vista por jogador: cobertura real, longe demais, ou de costas + longe + checagens seguidas + câmera parada
const C = r.classificarVista;
out.vista = {
  livre: C({ dist: 30, ang: 20, ob: 0, foraSeguidas: 0 }),
  coberta: C({ dist: 30, ang: 20, ob: 2, foraSeguidas: 0 }),
  longe: C({ dist: 115, ang: 5, ob: undefined, foraSeguidas: 0 }),
  deCostasPerto: C({ dist: 30, ang: 160, ob: 0, foraSeguidas: 10 }),
  deCostasLongeCedo: C({ dist: 70, ang: 160, ob: undefined, foraSeguidas: 2 }),
  deCostasLonge: C({ dist: 70, ang: 160, ob: undefined, foraSeguidas: 3 }),
  foraDoCampoSemCobertura: C({ dist: 30, ang: 120, ob: 0, foraSeguidas: 0 }),
  limiteDistancia: [C({ dist: 109.9, ang: 5, ob: 0, foraSeguidas: 0 }).visivel, C({ dist: 110, ang: 5, ob: 0, foraSeguidas: 0 }).ocultoSeguro],
};
// contador de "de costas": só soma com distância > 60 e ângulo > 120 E a câmera quase parada
let est; const passos = [];
const entradas = [{ dist: 70, ang: 150, yawJogador: 10 }, { dist: 70, ang: 150, yawJogador: 11 }, { dist: 70, ang: 150, yawJogador: 12 }, { dist: 70, ang: 150, yawJogador: 120 }, { dist: 70, ang: 150, yawJogador: 121 }, { dist: 40, ang: 150, yawJogador: 121 }];
for (const e of entradas) { est = r.atualizarForaDeCampo(est, { ...e, dtSeg: 0.5 }); passos.push(est.n); }
out.fora = passos; // 1,2,3, giro rápido zera, 1, perto zera

// ---- remover só com TODOS ocultos em voltas seguidas
const oc = { ocultoSeguro: true }, nao = { ocultoSeguro: false };
out.todos = [r.todosOcultos([oc, oc, oc], 2), r.todosOcultos([oc, nao, oc], 5), r.todosOcultos([oc, oc], 1), r.todosOcultos([], 2)];

// ---- vida máxima e prazo duro
out.vida = [r.passouDaVida(270, 240), r.passouDaVida(271, 240), r.remocaoDura(500, 240, 95), r.remocaoDura(500, 240, 60), r.remocaoDura(300, 240, 200)];
out.timer = [r.TIMER_ENTIDADE_SEG, r.VISTA_CFG.distInvisivel, r.VISTA_CFG.angOculto, r.VISTA_CFG.distAngulo, r.VISTA_CFG.checagensAngulo];

// ---- máquina de estados: saída forçada de QUALQUER estado vai para DESAPARECENDO (e de lá só sai oculta)
const perso = r.PERSONALIDADES.parado;
const ctx = (extra = {}) => ({ tSeg: 1, idadeSeg: 10, dist: 30, olhandoAgora: true, olharSeg: 1, visivel: true, escondido: false, vistoAlgumaVez: true, jogadorPerto: false, temRota: false, chegou: true, vidaAlvoSeg: 100, limiteOlharSeg: 3.6, esperaSemVerSeg: 100, ...extra });
out.forcada = Object.values(r.ESTADOS).map((e) => [e, r.proximoEstado(e, ctx({ forcarSaida: true }), perso, () => 0.5).estado]);
// forçada + visível: DESAPARECENDO NÃO vira aguardando (remoção)
out.forcadaVisivel = r.proximoEstado(r.ESTADOS.DESAPARECENDO, ctx({ forcarSaida: true, visivel: true, escondido: true }), perso, () => 0.5).estado;
out.forcadaOculta = r.proximoEstado(r.ESTADOS.DESAPARECENDO, ctx({ forcarSaida: true, visivel: false, escondido: true }), perso, () => 0.5).estado;

// ---- busca de rota repartida em voltas: mesmo resultado que a busca de uma vez, sem perder célula quando o orçamento acaba no meio
const grade = (x, y, z) => [[x + 1, y, z], [x - 1, y, z], [x, y, z + 1], [x, y, z - 1]].filter(([a, , c]) => a >= 0 && a <= 12 && c >= 0 && c <= 12);
const destino = (x, y, z) => x === 9 && z === 3;
const direta = r.encontrarRota({ x: 0, y: 64, z: 0 }, grade, destino, 400);
let gasto = 0, chamadas = 0;
const comOrcamento = (x, y, z) => { gasto++; return destino(x, y, z); };
const busca = r.criarBuscaRota({ x: 0, y: 64, z: 0 }, grade, comOrcamento, 400);
let res; let cont = 0;
do { gasto = 0; chamadas++; res = busca.avancar(() => gasto >= 6); cont++; } while (res.estado === "continua" && cont < 500);
out.busca = { achou: res.estado, mesmaRota: JSON.stringify(res.rota) === JSON.stringify(direta), chamadas: chamadas > 3, tam: res.rota?.length };
// ehDestino sem orçamento (undefined): a célula é testada de novo depois, sem ser descartada
let liberado = false; const vistas = [];
const sem = (x, y, z) => { vistas.push(`${x},${z}`); if (!liberado) return undefined; return destino(x, y, z); };
const b2 = r.criarBuscaRota({ x: 0, y: 64, z: 0 }, grade, sem, 400);
const a1 = b2.avancar(() => false); // sem orçamento: devolve "continua" na primeira célula testada
liberado = true;
let a2 = b2.avancar(() => false);
out.semOrcamento = { primeira: a1.estado, depois: a2.estado, testouDeNovo: vistas.length >= 2 && vistas[0] === vistas[1], achou: a2.estado === "achou" };
// sem destino alcançável
out.semRota = r.criarBuscaRota({ x: 0, y: 64, z: 0 }, grade, () => false, 50).avancar(() => false).estado;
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


def test_raio_contra_o_bloco_usa_so_a_geometria(d):
    assert d["caixa"][0] == 4.5 and d["caixa"][1] == 5.5  # entra a 4,5 blocos e sai a 5,5 (bloco em z 5..6, olho em z 0,5)
    assert d["caixa"][2] is None and d["caixa"][3] is None  # fora do caminho / para trás: não toca
    assert d["dentro"] == [0, 0.5]  # origem dentro do bloco: entra em 0
    assert d["diag"][0] < d["diag"][1]
    L = d["leitura"]
    assert L["alvoNoBloco"] is True and L["alvoLonge"] is False and L["daOrigem"] is True
    assert L["avanca"] == pytest.approx(5.55, abs=0.01)  # sai do bloco (5,5) e mais 5 cm and L["semGeometria"] is True


def test_obstrucao_folhas_e_esgotar_tentativas_nunca_escondem(d):
    # 0 livre, 1 uma folha, 1 duas folhas, 2 três folhas, 1 vidro, 2 sólido, 1 esgotou, 1 esgotou com 2 folhas, 2 esgotou com 4 folhas
    assert d["obstrucao"] == [0, 1, 1, 2, 1, 2, 1, 1, 2]


def test_debug_do_dono_distingue_faceLocation_relativo_do_mundo(d):
    assert d["face"] == ["relativo", "mundo", "indefinido", "indefinido"]


def test_vista_por_jogador(d):
    v = d["vista"]
    assert v["livre"]["visivel"] is True and v["livre"]["ocultoSeguro"] is False
    assert v["coberta"] == {"visivel": False, "ocultoSeguro": True, "motivo": "cobertura"}
    assert v["longe"]["ocultoSeguro"] is True and v["longe"]["motivo"] == "longe"
    # de costas só esconde LONGE (mais de 60 blocos), com checagens seguidas; perto, só com cobertura real
    assert v["deCostasPerto"]["ocultoSeguro"] is False
    assert v["deCostasLongeCedo"]["ocultoSeguro"] is False and v["deCostasLonge"]["ocultoSeguro"] is True
    assert v["foraDoCampoSemCobertura"]["ocultoSeguro"] is False and v["foraDoCampoSemCobertura"]["visivel"] is False
    assert v["limiteDistancia"] == [True, True]  # 109,9 ainda vê; 110 já não distingue
    assert d["fora"] == [1, 2, 3, 0, 1, 0]  # giro rápido da câmera e jogador perto zeram a contagem


def test_remover_exige_todos_ocultos_e_prazos(d):
    assert d["todos"] == [True, False, False, True]  # lista vazia (ninguém por perto) também pode, com as checagens seguidas
    assert d["vida"] == [False, True, True, False, False]
    assert d["timer"] == [900, 110, 120, 60, 3]


def test_saida_forcada_de_qualquer_estado_so_sai_oculta(d):
    for estado, novo in d["forcada"]:
        # AGUARDANDO é a própria remoção (só chega lá oculta); todos os outros vão para DESAPARECENDO
        assert novo == ("aguardando" if estado == "aguardando" else "desaparecendo"), (estado, novo)
    assert len(d["forcada"]) == 9
    assert d["forcadaVisivel"] == "desaparecendo"  # visível: continua; nunca vira "aguardando" (remoção)
    assert d["forcadaOculta"] == "aguardando"


def test_busca_de_rota_repartida_em_voltas(d):
    b = d["busca"]
    assert b["achou"] == "achou" and b["mesmaRota"] is True and b["chamadas"] is True and b["tam"] > 0
    s = d["semOrcamento"]
    assert s["primeira"] == "continua" and s["testouDeNovo"] is True and s["achou"] is True
    assert d["semRota"] == "sem_rota"


def test_timer_da_entidade_e_so_rede_de_seguranca(d):
    """O timer remove a figura SEM esconder: por isso fica bem acima da vida máxima configurável e do prazo duro do cérebro."""
    ent = json.loads((RAIZ / "addon/vulpus_bp/entities/vulto.json").read_text(encoding="utf-8"))
    tempo = ent["minecraft:entity"]["components"]["minecraft:timer"]["time"]
    assert tempo == d["timer"][0] == 900
    faixas = (RAIZ / "addon/vulpus_bp/scripts/sistemas/staff.js").read_text(encoding="utf-8")
    m = re.search(r"observadoresVidaMaxSeg:\s*\[(\d+),\s*(\d+)\]", faixas)
    assert m is not None
    assert int(m.group(2)) + 30 + 150 < tempo  # vida máxima + folga de saída forçada + prazo duro cabem antes do timer
