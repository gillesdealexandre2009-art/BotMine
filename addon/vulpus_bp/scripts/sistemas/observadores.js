// @ts-check
// OBSERVADORES: figuras humanoides ambientais (entidade vulpus:vulto, com uma de quatro peles Slim) que aparecem raramente ao longe,
// escondidas perto de árvores, paredes ou cavernas, observam o jogador, fogem para trás de uma cobertura quando percebidas e SÓ SÃO
// REMOVIDAS DO MUNDO quando NINGUÉM pode vê-las (todos os jogadores por perto, não só o alvo). Não causam dano, não atacam, não pegam nada,
// não dão recompensa e não mexem em nenhum outro sistema. As regras de decisão ficam em core/observadores_regras.js (puras e testadas);
// aqui ficam só a leitura do mundo (raios, blocos, luz) e a movimentação. Detalhes, limites e roteiro de teste: docs/OBSERVADORES.md.
//
// Regras duras (revisão técnica):
//  • A obstrução NUNCA usa o faceLocation da API (a documentação não deixa claro se é relativo ao bloco ou ao mundo): só a geometria do bloco acertado.
//  • Quem pode ver a figura = TODOS os jogadores em até 128 blocos (os mais próximos primeiro), no lugar de aparecer, na fuga e em toda remoção.
//  • Toda saída de cena (jogador saiu, trocou de dimensão, morreu, erro, "encerrar todos", varredura de órfãos, sistema desligado) passa pela mesma
//    remoção "só fora da vista": se alguém vê, a figura vira ÓRFÃ e continua fugindo até ficar oculta. A única remoção incondicional é o prazo
//    duro (vida máxima + 150 s, com todos a 90+ blocos) e o timer de segurança da própria entidade (900 s).
//
// Desempenho: sem observador ativo não roda nada por tick; só um intervalo de 10 s decide se vale tentar uma aparição. Com observadores,
// o "cérebro" roda a cada 10 ticks (com orçamento de raios por volta, e a busca de rota repartida em várias voltas), a cabeça a cada 4 ticks
// (sem raios) e o "movedor" a cada 2 ticks só enquanto alguém se move.
import { system, world } from "@minecraft/server";
import { config, dadosJogador, lerMundo, salvarConfig, salvarMundo, todosJogadores } from "../core/db.js";
import { donosRegistrados, ehDono, registrarLogDono } from "../core/dono.js";
import { Lista } from "../core/forms.js";
import { emModoStaff } from "../core/permissoes.js";
import { TAG_SUMIDO } from "../core/jogadores.js";
import {
  ESTADOS,
  PERSONALIDADES,
  VISTA_CFG,
  acumularOlhar,
  anguloVisao,
  atualizarForaDeCampo,
  classificarVista,
  criarBuscaRota,
  criarGovernador,
  distanciaReacao,
  distancia,
  distanciaXZ,
  escolherLocal,
  escolherNome,
  girarAte,
  intersecaoBloco,
  interpretarFace,
  leituraDoAcerto,
  limiteOlhar,
  linhaDebug,
  passouDaVida,
  pitchPara,
  pontuarLocal,
  proximaPele,
  proximoEstado,
  regiaoDe,
  remocaoDura,
  resumirObstrucao,
  sortearPersonalidade,
  todosOcultos,
  yawPara,
} from "../core/observadores_regras.js";
import { pontoEmZona } from "../core/arg_zona.js";
import { erro, ok, registrarErro } from "../core/util.js";
import { ICONES, TAG_PRESO } from "../config.js";
import { dentro as dentroDoLobby } from "./lobby.js";
import { emMinigame } from "./mg_estado.js";
import { emDuelo } from "./duelos.js";

/** @typedef {import("@minecraft/server").Player} Player */
/** @typedef {import("@minecraft/server").Entity} Entity */
/** @typedef {import("@minecraft/server").Dimension} Dimension */
/** @typedef {import("../core/observadores_regras.js").Vec} Vec */
/** @typedef {import("../core/observadores_regras.js").Personalidade} Personalidade */

const ID_ENTIDADE = "vulpus:vulto";
const TAG = "vulpus_vulto";
const DIM_PERMITIDA = "minecraft:overworld";
const CHAVE_PELES = "vulpus:obs_peles";
const DIMENSOES = ["minecraft:overworld", "minecraft:nether", "minecraft:the_end"];
const PASSO_OPORTUNIDADE = 200; // 10 s
const PASSO_CEREBRO = 10; // 0,5 s
const PASSO_MOVEDOR = 2;
const PASSO_CABECA = 4;
const DT_CEREBRO = PASSO_CEREBRO / 20;
/** Raios por volta só para medir quem vê a figura (o que passar espera 0,5 s). */
const MAX_RAIOS_POR_VOLTA = 60;
/** Raios por volta, somados entre TODOS os observadores, para as buscas de rota (a busca continua na volta seguinte). */
const ORCAMENTO_ROTA_POR_VOLTA = 180;
/** Quem está mais longe que isso não consegue ver a figura (e não entra nas contas). */
const DIST_VISTA = 128;
/** No máximo tantos jogadores avaliados por figura (os mais próximos). */
const MAX_VISTAS = 12;
/** Folga extra além do FOV amplo para NÃO nascer na frente de ninguém. */
const MARGEM_NASCER = 15;
/** Quantos candidatos chegam aos testes de raio (os caros). Mantém o pico de raios por volta baixo. */
const MAX_RAIOS_LUGAR = 12;
/** Distância em que uma figura longe demais para ser distinguida conta como fora de vista. */
const DIST_INVISIVEL = VISTA_CFG.distInvisivel;
/** Tempo agachada, sem cobertura e ainda encarada, até correr para longe em campo aberto. */
const ESPERA_FUGA_ABERTA_SEG = 40;
/** Depois de tantas buscas de rota sem achar, para de tentar cobertura por um tempo e se afasta em campo aberto. */
const FALHAS_ROTA_ABERTO = 2;
const PASSAVEL = /(^|:)(short_grass|tall_grass|grass|fern|large_fern|[a-z_]*flower|dandelion|poppy|[a-z_]*tulip|orchid|allium|azure_bluet|cornflower|lily_of_the_valley|sapling|vine|deadbush|dead_bush|snow_layer|snow|torch|redstone_torch|soul_torch|sugar_cane|tallgrass|double_plant|carpet|moss_carpet|web|cobweb|sweet_berry_bush|wheat|carrots|potatoes|beetroot)$/;
const TRANSPARENTE = /glass|ice$|iron_bars|chain|ladder|scaffolding|fence|trapdoor|door$|banner|sign|lantern|bed$/;
const FOLHA = /leaves$/;

/**
 * @typedef {object} VistaDe
 * @property {Player} p
 * @property {number} dist
 * @property {number} ang
 * @property {number | undefined} ob  obstrução medida (undefined = não medida)
 * @property {boolean} visivel
 * @property {boolean} ocultoSeguro
 * @property {boolean} olhando
 * @property {string} motivo
 */

/**
 * @typedef {object} Obs
 * @property {string} alvoId  jogador para quem apareceu ("" = órfã: o alvo foi embora e ela só foge até ficar oculta)
 * @property {Entity} ent
 * @property {Readonly<Personalidade>} perso
 * @property {string} estado
 * @property {number} nascTick
 * @property {number} estadoTick
 * @property {number} olharSeg
 * @property {number} ocultasSeguidas  voltas seguidas sem ninguém poder ver
 * @property {boolean} visto  já foi visto alguma vez
 * @property {number} vidaAlvoSeg
 * @property {Vec[] | null | undefined} rota  undefined = não calculada (ou em busca), null = nenhuma achada
 * @property {Vec[]} caminho  waypoints a percorrer agora
 * @property {number} velocidade  blocos por segundo
 * @property {number} movimento  0 parado, 1 andando, 2 agachado, 3 correndo (propriedade vulpus:movimento)
 * @property {boolean} deFrente  anda olhando para o jogador (recuo) em vez de olhar para onde vai
 * @property {number} yawAlvo
 * @property {number} yawCabeca  para onde a cabeça deve olhar (inclui o desvio das microações)
 * @property {number} pitchCabeca
 * @property {number} proximaMicro  tick da próxima microação
 * @property {number} microAte  tick em que a microação de virar a cabeça termina
 * @property {number} desvioYaw  desvio temporário da cabeça (graus)
 * @property {number} semProgresso  ticks sem avançar no caminho
 * @property {boolean} debug  mostra o estado na barra de ação de quem testou
 * @property {string | undefined} debugPara  id de quem vê o debug
 * @property {number} ultimoLos  0 livre, 1 parcial, 2 bloqueado (menor obstrução medida até o jogador mais próximo)
 * @property {number} confirmasFalhas  total de confirmações finais que falharam (escondida só de um ângulo)
 * @property {number} proximoCalculo  tick a partir do qual pode começar outra busca de rota
 * @property {number} falhasRota  buscas seguidas sem achar cobertura
 * @property {boolean} fugiuAberto  já correu para longe em campo aberto (último recurso)
 * @property {ReturnType<typeof criarBuscaRota> | null} busca  busca de rota em andamento (repartida em voltas)
 * @property {number} buscaDesde  tick em que a busca começou
 * @property {Map<string, { n: number, yaw: number }>} fora  por jogador: voltas seguidas "de costas e longe" (ocultação por ângulo)
 * @property {VistaDe[]} vistas  medição da última volta
 * @property {number} erros  exceções seguidas do cérebro nesta figura
 */

/** @type {Map<string, Obs>} */
const ativos = new Map();
/** @type {Map<string, Vec>} */
const ultimaPos = new Map();
/** @type {Map<string, number>} */
const ultimoPoll = new Map();
let ultimaAparicaoTick = -1;
let raiosNaVolta = 0;
let raiosRotaNaVolta = 0;
/** true enquanto uma busca de rota roda: os raios entram na conta da rota, não na da medição de vista. */
let modoRota = false;
/** @type {number | undefined} */
let cerebroId;
/** @type {number | undefined} */
let movedorId;
/** @type {number | undefined} */
let cabecaId;

const cfgFreq = { minMin: 25, maxMin: 60, chancePct: 40, regiaoMin: 20, maxGlobal: 3 };
const governador = criarGovernador(cfgFreq, Math.random);

const aleatorio = (/** @type {number} */ a, /** @type {number} */ b) => a + Math.random() * (b - a);

// ------------------------------------------------------------------------------------ leitura do mundo
/** @param {Dimension} dim @param {number} x @param {number} y @param {number} z */
function blocoEm(dim, x, y, z) {
  try {
    return dim.getBlock({ x: Math.floor(x), y: Math.floor(y), z: Math.floor(z) });
  } catch {
    return undefined;
  }
}

/** Bloco por onde se anda através (ar, grama, flor). @param {import("@minecraft/server").Block | undefined} b */
const ehPassavel = (b) => !!b && (b.isAir || (!b.isLiquid && PASSAVEL.test(b.typeId)));
/** Bloco que serve de cobertura (sólido de verdade: tronco, folha, pedra, parede). @param {import("@minecraft/server").Block | undefined} b */
const ehCobertura = (b) => !!b && !b.isAir && !b.isLiquid && !PASSAVEL.test(b.typeId) && !TRANSPARENTE.test(b.typeId);

/**
 * Altura (y do pé) onde uma figura pode ficar em (x, z), perto de `y0`: chão firme com 2 blocos livres em cima. undefined se não há.
 * @param {Dimension} dim @param {number} x @param {number} z @param {number} y0 @param {number} [acima] @param {number} [abaixo]
 */
function chaoPerto(dim, x, z, y0, acima = 8, abaixo = 14) {
  for (let y = Math.floor(y0) + acima; y >= Math.floor(y0) - abaixo; y--) {
    const chao = blocoEm(dim, x, y - 1, z);
    // copa de árvore não é chão (a figura nunca aparece em cima das folhas)
    if (!chao || chao.isAir || chao.isLiquid || PASSAVEL.test(chao.typeId) || TRANSPARENTE.test(chao.typeId) || FOLHA.test(chao.typeId)) continue;
    if (ehPassavel(blocoEm(dim, x, y, z)) && ehPassavel(blocoEm(dim, x, y + 1, z)) && blocoEm(dim, x, y + 2, z)?.isLiquid !== true) return y;
  }
  return undefined;
}

/**
 * O quanto os blocos atrapalham a vista entre dois pontos: 0 livre, 1 só folhas/vidro (ainda dá para ver pelos buracos), 2 bloqueado de verdade.
 * Vidro e grades não bloqueiam; 3 ou mais folhas seguidas bloqueiam. NÃO usa o `faceLocation` do acerto (semântica incerta na API): lê só a posição
 * do bloco acertado e a geometria do raio contra ele. Se o raio devolve o bloco da própria origem, ele conta (e é atravessado). Esgotar as tentativas
 * nunca devolve "bloqueado": o lado inseguro é afirmar que alguém está escondido sem ter certeza.
 * @param {Dimension} dim @param {Vec} de @param {Vec} para
 * @returns {number}
 */
function obstrucao(dim, de, para) {
  if (modoRota) raiosRotaNaVolta++;
  else raiosNaVolta++;
  if (Math.hypot(para.x - de.x, para.y - de.y, para.z - de.z) < 0.6) return 0;
  let origem = { ...de };
  /** @type {{ folha: boolean }[]} */
  const passagens = [];
  for (let i = 0; i < 8; i++) {
    const dx = para.x - origem.x;
    const dy = para.y - origem.y;
    const dz = para.z - origem.z;
    const n = Math.hypot(dx, dy, dz);
    if (n < 0.3) return resumirObstrucao(passagens, "fim");
    const dir = { x: dx / n, y: dy / n, z: dz / n };
    let hit;
    try {
      hit = dim.getBlockFromRay(origem, dir, { maxDistance: n, includeLiquidBlocks: false, includePassableBlocks: false });
    } catch {
      return 0; // chunk não carregado: não bloqueia (a remoção exige 2 voltas seguidas, então isso só atrasa)
    }
    if (!hit) return resumirObstrucao(passagens, "fim");
    const lei = leituraDoAcerto(origem, dir, hit.block.location, para, n);
    if (lei.alvoNoBloco) return resumirObstrucao(passagens, "fim"); // o bloco é o do próprio alvo
    const t = hit.block.typeId;
    if (FOLHA.test(t)) passagens.push({ folha: true });
    else if (!TRANSPARENTE.test(t)) return 2;
    else passagens.push({ folha: false });
    // atravessa o bloco e continua do outro lado
    origem = { x: origem.x + dir.x * lei.avancar, y: origem.y + dir.y * lei.avancar, z: origem.z + dir.z * lei.avancar };
  }
  return resumirObstrucao(passagens, "esgotou");
}

/** Cabeça e pés de uma figura em `pos`. @param {Vec} pos */
const cabecaDe = (pos) => ({ x: pos.x, y: pos.y + 1.62, z: pos.z });

/**
 * Obstrução mínima entre o olho e QUALQUER parte do corpo da figura: 3 alturas (cabeça, tronco, pés) x 5 posições laterais (±0,3 do centro).
 * Um raio só raspando no canto de um tronco não esconde ninguém: a figura só conta como oculta se TODOS os pontos estiverem bloqueados.
 * Para no primeiro ponto livre (0), então ver alguém custa pouco; esconder custa até 15 raios.
 * @param {Dimension} dim @param {Vec} olho @param {Vec} pos
 * @returns {number} 0 livre, 1 parcial (folhas/vidro), 2 oculto de verdade
 */
function obstrucaoCorpo(dim, olho, pos) {
  const dx = pos.x - olho.x;
  const dz = pos.z - olho.z;
  const n = Math.hypot(dx, dz) || 1;
  const px = -dz / n;
  const pz = dx / n;
  let pior = 2;
  for (const lado of [0, -0.3, 0.3, -0.15, 0.15]) {
    for (const h of [1.7, 1.0, 0.2]) {
      const o = obstrucao(dim, olho, { x: pos.x + px * lado, y: pos.y + h, z: pos.z + pz * lado });
      if (o < pior) pior = o;
      if (pior === 0) return 0;
    }
  }
  return pior;
}

/**
 * Oculto de forma ROBUSTA: escondido do olho e também de olhos deslocados 30 cm para cada lado (o jogador anda e mexe a câmera). É o critério dos
 * destinos de fuga: assim a figura chega a um lugar de onde dá para removê-la com segurança, e não a um canto de tronco que só esconde de um ângulo.
 * @param {Dimension} dim @param {Vec} olho @param {Vec} pos
 */
function ocultoRobusto(dim, olho, pos) {
  const dx = pos.x - olho.x;
  const dz = pos.z - olho.z;
  const n = Math.hypot(dx, dz) || 1;
  for (const lado of [0, 0.3, -0.3]) {
    if (obstrucaoCorpo(dim, { x: olho.x - (dz / n) * lado, y: olho.y, z: olho.z + (dx / n) * lado }, pos) < 2) return false;
  }
  return true;
}

/**
 * Vista de UM jogador até uma figura: ângulo, obstrução (só medida quando a conta por ângulo/distância não basta), se pode vê-la, se é seguro dizer
 * que não pode (cobertura real, longe demais, ou de costas e longe por checagens seguidas) e se olha direto para ela.
 * @param {Player} q @param {Vec} pos @param {number} dist @param {number} ang @param {number} foraSeguidas @param {number} coneOlhar
 */
function vistaDe(q, pos, dist, ang, foraSeguidas, coneOlhar) {
  const olho = q.getHeadLocation();
  const porLonge = dist >= VISTA_CFG.distInvisivel;
  const porAngulo = dist > VISTA_CFG.distAngulo && ang > VISTA_CFG.angOculto && foraSeguidas >= VISTA_CFG.checagensAngulo;
  /** @type {number | undefined} */
  let ob;
  if (!porLonge && !porAngulo) ob = obstrucaoCorpo(q.dimension, olho, pos);
  const cls = classificarVista({ dist, ang, ob, foraSeguidas });
  return { ang, ob, visivel: cls.visivel, ocultoSeguro: cls.ocultoSeguro, motivo: cls.motivo, olhando: cls.visivel && ang <= coneOlhar };
}

/**
 * Vista do jogador até uma figura em `pos` (uso do painel e dos testes).
 * @param {Player} p @param {Vec} pos @param {number} coneOlhar @param {number} [foraSeguidas]
 */
export function vistaDoJogador(p, pos, coneOlhar, foraSeguidas = 0) {
  const ang = anguloVisao(p.getViewDirection(), p.getHeadLocation(), cabecaDe(pos));
  const v = vistaDe(p, pos, distancia(p.location, pos), ang, foraSeguidas, coneOlhar);
  return { ang, ob: v.ob ?? 2, visivel: v.visivel, olhando: v.olhando, ocultoSeguro: v.ocultoSeguro };
}

/**
 * Mede a vista de TODOS os jogadores em até DIST_VISTA blocos da figura (os mais próximos primeiro, no máximo MAX_VISTAS), na mesma dimensão.
 * @param {Obs} o @param {Player[]} jogadores @param {Vec} pos @param {number} coneOlhar @param {boolean} atualizar  false = só lê os contadores (fora do ciclo)
 * @returns {VistaDe[]}
 */
function medirVistas(o, jogadores, pos, coneOlhar, atualizar) {
  const dimId = o.ent.dimension.id;
  /** @type {{ q: Player, d: number }[]} */
  const lista = [];
  for (const q of jogadores) {
    if (!q.isValid || q.dimension.id !== dimId) continue;
    const d = distancia(q.location, pos);
    if (d <= DIST_VISTA) lista.push({ q, d });
  }
  lista.sort((a, b) => a.d - b.d);
  /** @type {VistaDe[]} */
  const vistas = [];
  for (const { q, d } of lista.slice(0, MAX_VISTAS)) {
    const ang = anguloVisao(q.getViewDirection(), q.getHeadLocation(), cabecaDe(pos));
    const antes = o.fora.get(q.id);
    const f = atualizar ? atualizarForaDeCampo(antes, { dist: d, ang, yawJogador: q.getRotation().y, dtSeg: DT_CEREBRO }) : (antes ?? { n: 0, yaw: 0 });
    if (atualizar) o.fora.set(q.id, f);
    vistas.push({ p: q, dist: d, ...vistaDe(q, pos, d, ang, f.n, coneOlhar) });
  }
  return vistas;
}

/**
 * Confirmação final antes de remover: de várias posições de olho em volta da cabeça do jogador (ele pode inclinar a câmera, andar de lado ou
 * agachar entre dois instantes), a figura continua totalmente escondida? Gasta raios só uma vez, na hora da remoção. Longe demais ou de costas e
 * longe (já exigiram checagens seguidas) dispensam.
 * @param {VistaDe} v @param {Vec} pos
 */
function confirmaOculto(v, pos) {
  if (v.motivo === "longe" || v.motivo === "de costas, longe") return true;
  const olho = v.p.getHeadLocation();
  for (const [dx, dy, dz] of [[0.3, 0, 0], [-0.3, 0, 0], [0, 0.25, 0], [0, -0.4, 0], [0, 0, 0.3], [0, 0, -0.3]]) {
    if (obstrucaoCorpo(v.p.dimension, { x: olho.x + dx, y: olho.y + dy, z: olho.z + dz }, pos) < 2) return false;
  }
  return true;
}

/** Jogadores vivos e válidos. */
const jogadoresValidos = () => world.getAllPlayers().filter((p) => p.isValid);

// ------------------------------------------------------------------------------------ elegibilidade
/**
 * Pode receber um observador? (zonas e estados em que o sistema nunca age). Devolve o motivo em português quando não pode.
 * @param {Player} p
 * @returns {string} "" se pode
 */
function motivoInelegivel(p) {
  try {
    if (!p.isValid) return "jogador inválido";
    if (p.dimension.id !== DIM_PERMITIDA) return "só funciona no Overworld";
    if (emModoStaff(p)) return "está no modo staff";
    if (p.hasTag(TAG_SUMIDO)) return "está 'sumido'";
    if (p.hasTag(TAG_PRESO)) return "está preso";
    if (emMinigame(p)) return "está num minigame";
    if (emDuelo(p)) return "está num duelo";
    if (String(p.getGameMode()).toLowerCase() === "spectator") return "está em modo espectador";
    if (dentroDoLobby(p.dimension.id, p.location)) return "está no lobby ou no spawn protegido";
    if (pontoEmZona({ x: p.location.x, y: p.location.y, z: p.location.z, d: p.dimension.id })) return "está numa zona especial";
    if (!dadosJogador(p).ajustes.pegadinhas) return "desligou as pegadinhas em Ajustes";
  } catch (e) {
    registrarErro("Observadores: elegibilidade", e);
    return "erro ao verificar";
  }
  return "";
}

// ------------------------------------------------------------------------------------ peles e nomes
/** @returns {Record<string, { sacola: number[], ultima: number }>} */
function lerPeles() {
  const v = lerMundo(CHAVE_PELES, {});
  return v && typeof v === "object" && !Array.isArray(v) ? /** @type {any} */ (v) : {};
}

/** Pele da vez para esse jogador (nunca a mesma duas vezes seguidas; guardada no mundo). @param {string} id */
function peleDe(id) {
  const todos = lerPeles();
  const est = todos[id] && Array.isArray(todos[id].sacola) ? { sacola: todos[id].sacola.filter((/** @type {any} */ n) => Number.isInteger(n) && n >= 0 && n < 4), ultima: Number.isInteger(todos[id].ultima) ? todos[id].ultima : -1 } : { sacola: [], ultima: -1 };
  const p = proximaPele(est, Math.random, 4);
  todos[id] = est;
  const chaves = Object.keys(todos);
  if (chaves.length > 200) delete todos[chaves[0]];
  try {
    salvarMundo(CHAVE_PELES, todos);
  } catch (e) {
    registrarErro("Observadores: salvar peles", e);
  }
  return p;
}

/** Nomes que um observador nunca pode usar: quem está online, os donos e TODOS os jogadores já registrados no servidor (inclusive offline). */
function nomesProibidos() {
  /** @type {Set<string>} */
  const s = new Set();
  for (const p of world.getAllPlayers()) s.add(p.name.toLowerCase());
  try {
    for (const d of donosRegistrados()) s.add(String(d.nome ?? "").toLowerCase());
  } catch {
    // sem lista de donos
  }
  try {
    for (const j of todosJogadores()) {
      const nome = String(j.dados?.nome ?? "").trim().toLowerCase();
      if (nome) s.add(nome);
    }
  } catch (e) {
    registrarErro("Observadores: nomes registrados", e);
  }
  return s;
}

// ------------------------------------------------------------------------------------ onde aparecer
/**
 * Algum jogador (além do alvo) poderia ver a figura nesse ponto? Conservador: dentro do campo amplo + margem e sem bloqueio total.
 * @param {Player[]} outros @param {Vec} pos
 */
function algumOutroVeria(outros, pos) {
  for (const q of outros) {
    const d = distancia(q.location, pos);
    if (d > DIST_VISTA || d >= DIST_INVISIVEL) continue;
    const ang = anguloVisao(q.getViewDirection(), q.getHeadLocation(), cabecaDe(pos));
    if (ang > VISTA_CFG.fovAmplo + MARGEM_NASCER) continue;
    if (obstrucaoCorpo(q.dimension, q.getHeadLocation(), pos) < 2) return true;
  }
  return false;
}

/**
 * Acha um lugar para a figura: fora do campo de visão de TODOS, na faixa de distância, colado numa cobertura, em chão válido e fora de zonas.
 * Sorteia pontos de lado ou atrás do jogador e, em volta de cada um, procura o melhor "encostado" numa árvore, parede ou caverna.
 * @param {Player} p
 * @param {{ abertoOk?: boolean }} [opcoes]
 * @returns {{ pos?: Vec, motivo: string }}
 */
function acharLugar(p, opcoes = {}) {
  const dim = p.dimension;
  const cfg = config();
  const dMin = Math.min(cfg.observadoresDistMin, cfg.observadoresDistMax - 4);
  const dMax = cfg.observadoresDistMax;
  const anguloMin = VISTA_CFG.fovAmplo + MARGEM_NASCER;
  const loc = p.location;
  const dir = p.getViewDirection();
  const olho = p.getHeadLocation();
  const yawJ = (p.getRotation().y * Math.PI) / 180;
  // os outros jogadores por perto (os mais próximos do alvo): nenhum deles pode ver a figura nascer
  const outros = jogadoresValidos()
    .filter((q) => q.id !== p.id && q.dimension.id === dim.id && distancia(q.location, loc) <= DIST_VISTA + dMax)
    .sort((a, b) => distancia(a.location, loc) - distancia(b.location, loc))
    .slice(0, MAX_VISTAS);
  /** @type {{ c: { pos: Vec, cobertura: number }, nota: number }[]} */
  const avaliados = [];
  const falhas = { chunk: 0, chao: 0, cobertura: 0, oculto: 0, protegido: 0, geral: 0, outro: 0 };

  /** Avalia um ponto (x, z): devolve a nota e a cobertura, ou undefined (e conta o motivo). @param {number} x @param {number} z */
  const avaliar = (x, z) => {
    try {
      if (!dim.isChunkLoaded({ x, y: loc.y, z })) {
        falhas.chunk++;
        return undefined;
      }
    } catch {
      falhas.chunk++;
      return undefined;
    }
    const y = chaoPerto(dim, x, z, loc.y);
    if (y === undefined) {
      falhas.chao++;
      return undefined;
    }
    const pos = { x: Math.floor(x) + 0.5, y, z: Math.floor(z) + 0.5 };
    if (dentroDoLobby(dim.id, pos)) {
      falhas.protegido++;
      return undefined;
    }
    // cobertura: blocos sólidos em volta, à altura do corpo
    let cob = 0;
    for (const [dx, dz] of [[1, 0], [-1, 0], [0, 1], [0, -1], [1, 1], [-1, -1], [1, -1], [-1, 1], [2, 0], [-2, 0], [0, 2], [0, -2]]) {
      if (ehCobertura(blocoEm(dim, pos.x + dx, y + 1, pos.z + dz))) cob++;
      if (ehCobertura(blocoEm(dim, pos.x + dx, y + 2, pos.z + dz))) cob++;
    }
    const cobertura = Math.min(8, Math.round(cob / 2));
    // (antes exigia `cobertura < 2`, ou seja 3 dos 24 blocos: em bioma aberto matava os 70 pontos. 2 já dá o canto de parede/árvore
    // de que a figura precisa para sumir depois — abaixo disso ela fica sem para onde fugir e trava à vista.)
    if (cobertura < 2 && !opcoes.abertoOk) {
      falhas.cobertura++;
      return undefined;
    }
    const luz = (() => {
      try {
        return dim.getLightLevel({ x: pos.x, y: y + 1, z: pos.z });
      } catch {
        return 15;
      }
    })();
    const ceu = (() => {
      try {
        return dim.getSkyLightLevel({ x: pos.x, y: y + 1, z: pos.z });
      } catch {
        return 15;
      }
    })();
    const corredor = (ehCobertura(blocoEm(dim, pos.x + 1, y + 1, pos.z)) && ehCobertura(blocoEm(dim, pos.x - 1, y + 1, pos.z))) || (ehCobertura(blocoEm(dim, pos.x, y + 1, pos.z + 1)) && ehCobertura(blocoEm(dim, pos.x, y + 1, pos.z - 1)));
    const ang = anguloVisao(dir, olho, cabecaDe(pos));
    const nota = pontuarLocal({ dist: distancia(loc, pos), anguloGraus: ang, chao: true, folga: true, cobertura: opcoes.abertoOk ? Math.max(cobertura, 1) : cobertura, luz, caverna: ceu === 0, corredor, protegido: false }, { distMin: dMin, distMax: dMax + 4, anguloMin }, Math.random);
    if (!Number.isFinite(nota)) {
      falhas.geral++;
      return undefined;
    }
    return { c: { pos, cobertura }, nota };
  };

  // 14 amostras na primeira leva; se NENHUMA vingar, mais 10 antes de desistir (antes era uma leva só e a próxima chance vinha 1 a 4 min
  // depois). A segunda leva só roda no caso que antes já falhava, então não muda o comportamento normal.
  for (let i = 0; i < 24; i++) {
    if (i === 14 && avaliados.length) break;
    // de lado ou atrás (100° a 165° para cada lado do olhar): quanto mais de lado, mais fácil o jogador perceber ao virar
    const rel = ((100 + Math.random() * 65) * (Math.random() < 0.5 ? -1 : 1) * Math.PI) / 180;
    const d = aleatorio(dMin, dMax);
    const a = yawJ + rel;
    const bx = loc.x - Math.sin(a) * d;
    const bz = loc.z + Math.cos(a) * d;
    // em volta do ponto sorteado, tenta alguns vizinhos (até 5 blocos): acha o canto encostado na árvore ou na parede
    /** @type {{ c: { pos: Vec, cobertura: number }, nota: number } | undefined} */
    let melhor;
    for (let k = 0; k < 5; k++) {
      let vx = bx, vz = bz;
      if (k > 0) {
        // vizinho com jitter, mas REPROJETADO para a faixa de distância (antes o -5 derrubava o ponto para dentro do mínimo e ele morria calado)
        vx = bx + aleatorio(-5, 5);
        vz = bz + aleatorio(-5, 5);
        const dd = Math.hypot(vx - loc.x, vz - loc.z) || 1;
        const alvo = Math.min(dMax, Math.max(dMin + 0.5, dd));
        vx = loc.x + ((vx - loc.x) / dd) * alvo;
        vz = loc.z + ((vz - loc.z) / dd) * alvo;
      }
      const v = avaliar(vx, vz);
      if (v && (!melhor || v.nota > melhor.nota)) melhor = v;
    }
    if (melhor) avaliados.push(melhor);
  }
  // FASE 2 (cara: raios). Só os melhores candidatos da fase 1 passam pelos testes de visibilidade — antes TODOS os ~110 pontos gastavam
  // 15 raios cada, o que estourava o orçamento por volta e dava pico de lag.
  avaliados.sort((a, b) => b.nota - a.nota);
  /** @type {typeof avaliados} */
  const bons = [];
  for (const cand of avaliados.slice(0, MAX_RAIOS_LUGAR)) {
    if (!opcoes.abertoOk && obstrucaoCorpo(dim, olho, cand.c.pos) >= 2) {
      falhas.oculto++;
      continue;
    }
    if (outros.length && algumOutroVeria(outros, cand.c.pos)) {
      falhas.outro++;
      continue;
    }
    bons.push(cand);
    if (bons.length >= 6) break;
  }
  const escolhido = escolherLocal(bons, Math.random, 3);
  if (!escolhido) {
    /** @type {[keyof typeof falhas, string][]} */
    const nomes = ([
      ["cobertura", "sem cobertura (árvores, paredes) por perto"],
      ["oculto", "os lugares com cobertura ficam totalmente fora da sua vista"],
      ["outro", "outro jogador por perto veria a figura aparecer"],
      ["chao", "sem chão livre por perto"],
      ["geral", "os pontos caíram fora da faixa de distância ou perto demais do seu olhar"],
      ["protegido", "a área em volta é protegida (lobby/zona)"],
      ["chunk", "área descarregada"],
    ]);
    let campeao = nomes[0];
    for (const n of nomes) if (falhas[n[0]] > falhas[campeao[0]]) campeao = n;
    return { motivo: `${campeao[1]} §8(${nomes.map((n) => `${n[0]}:${falhas[n[0]]}`).join(" ")})` };
  }
  return { pos: escolhido.pos, motivo: "" };
}

// ------------------------------------------------------------------------------------ criar e remover
/** @param {Entity} e */
function remover(e) {
  try {
    if (e.isValid) {
      const f = fantasmas.get(e.id);
      if (f?.fingiu) avisoFantasma(f.alvoId, f.nome, false);
      fantasmas.delete(e.id);
      e.remove();
    }
  } catch {
    // já foi
  }
}

// ------------------------------------------------------------------------------------ "será que é bug?"
// A figura já parecia uma pessoa de longe; o que faltava era a dúvida DEPOIS. Estes dois truques fazem a pessoa desconfiar do servidor,
// não de um monstro: um "entrou no jogo" igualzinho ao do jogo (mesma chave de tradução, então sai no idioma de cada um) e um piscar do
// nome como se a fonte tivesse corrompido. Quem desligou as pegadinhas em Ajustes nunca chega aqui (motivoInelegivel barra antes).
/** @type {Map<string, { nome: string, alvoId: string, fingiu: boolean, avisarEm: number, glitchEm: number, voltarEm: number }>} */
const fantasmas = new Map();
/** De cada 100 aparições com nome, quantas fingem entrar no jogo. */
const CHANCE_FINGIR = 45;

/** Número estável de 0 a 99 tirado de um texto (o id da entidade): decide os truques sem gastar sorteio. @param {string} t */
function hashDe(t) {
  let h = 0;
  for (let i = 0; i < t.length; i++) h = (h * 31 + t.charCodeAt(i)) % 100003;
  return h % 100;
}

/** @param {string} alvoId @param {string} nome @param {boolean} entrou */
function avisoFantasma(alvoId, nome, entrou) {
  try {
    const p = jogadoresValidos().find((q) => q.id === alvoId);
    if (!p?.isValid) return;
    // a MESMA chave que o jogo usa para quem entra e sai: sai idêntico ao aviso de verdade, no idioma de quem lê
    p.sendMessage({ rawtext: [{ translate: entrou ? "multiplayer.player.joined" : "multiplayer.player.left", with: [nome] }] });
  } catch {
    // pessoa saiu
  }
}

/** Roda os truques da figura (chamado pelo cérebro, 2x por segundo). @param {Obs} o @param {number} agora */
function efeitosFantasma(o, agora) {
  if (!o.ent.isValid) return;
  const f = fantasmas.get(o.ent.id);
  if (!f) return;
  if (f.fingiu && f.avisarEm && agora >= f.avisarEm) {
    f.avisarEm = 0;
    avisoFantasma(f.alvoId, f.nome, true);
  }
  if (f.glitchEm && agora >= f.glitchEm) {
    f.glitchEm = 0;
    f.voltarEm = agora + 4;
    try {
      if (o.ent.nameTag === f.nome) o.ent.nameTag = `§k${f.nome}`;
    } catch {
      // saiu
    }
  } else if (f.voltarEm && agora >= f.voltarEm) {
    f.voltarEm = 0;
    try {
      o.ent.nameTag = f.nome;
    } catch {
      // saiu
    }
  }
}

/** Liga o cérebro (e a cabeça, o movedor se preciso) só enquanto existir observador. */
function ligarLacos() {
  if (cerebroId === undefined) cerebroId = system.runInterval(() => cerebro(), PASSO_CEREBRO);
  if (cabecaId === undefined) cabecaId = system.runInterval(() => cabeca(), PASSO_CABECA);
}
function desligarLacos() {
  if (ativos.size === 0) fantasmas.clear();
  if (ativos.size > 0) return;
  if (cerebroId !== undefined) system.clearRun(cerebroId);
  if (movedorId !== undefined) system.clearRun(movedorId);
  if (cabecaId !== undefined) system.clearRun(cabecaId);
  cerebroId = undefined;
  movedorId = undefined;
  cabecaId = undefined;
}
function garantirMovedor() {
  if (movedorId === undefined) movedorId = system.runInterval(() => movedor(), PASSO_MOVEDOR);
}

/**
 * Registro novo de uma figura (criada pelo sistema ou adotada como órfã).
 * @param {Entity} ent @param {string} alvoId @param {Readonly<Personalidade>} perso @param {string} estado @param {number} yaw @param {number} vidaAlvoSeg
 * @returns {Obs}
 */
function novoObs(ent, alvoId, perso, estado, yaw, vidaAlvoSeg) {
  const agora = system.currentTick;
  return {
    alvoId,
    ent,
    perso,
    estado,
    nascTick: agora,
    estadoTick: agora,
    olharSeg: 0,
    ocultasSeguidas: 0,
    visto: false,
    vidaAlvoSeg,
    rota: undefined,
    caminho: [],
    velocidade: perso.velocidade,
    movimento: 0,
    deFrente: false,
    yawAlvo: yaw,
    yawCabeca: yaw,
    pitchCabeca: 0,
    proximaMicro: agora + Math.floor(aleatorio(60, 160)),
    microAte: 0,
    desvioYaw: 0,
    semProgresso: 0,
    debug: false,
    debugPara: undefined,
    ultimoLos: 2,
    confirmasFalhas: 0,
    proximoCalculo: 0,
    falhasRota: 0,
    fugiuAberto: false,
    busca: null,
    buscaDesde: 0,
    fora: new Map(),
    vistas: [],
    erros: 0,
  };
}

/**
 * Cria um observador para `p` (o caminho real: o sorteio da frequência e os testes do dono usam este).
 * @param {Player} p
 * @param {{ abertoOk?: boolean, debugPara?: string, ignorarAjuste?: boolean }} [opcoes]
 * @returns {{ ok: boolean, texto: string }}
 */
export function criarObservador(p, opcoes = {}) {
  if (ativos.has(p.id)) return { ok: false, texto: "Já existe um observador para essa pessoa." };
  const motivo = motivoInelegivel(p);
  if (motivo && !(opcoes.ignorarAjuste && motivo === "desligou as pegadinhas em Ajustes")) return { ok: false, texto: `Não dá agora: ${motivo}.` };
  const lugar = acharLugar(p, { abertoOk: opcoes.abertoOk });
  if (!lugar.pos) return { ok: false, texto: `Sem lugar bom para aparecer: ${lugar.motivo}.` };
  let ent;
  try {
    ent = p.dimension.spawnEntity(ID_ENTIDADE, lugar.pos);
  } catch (e) {
    registrarErro("Observadores: spawn", e);
    return { ok: false, texto: "Não consegui criar a figura (veja o log do servidor)." };
  }
  const yaw = yawPara(lugar.pos, p.location);
  try {
    ent.addTag(TAG);
    ent.setProperty("vulpus:pele", peleDe(p.id));
    ent.setProperty("vulpus:movimento", 0);
    const nome = escolherNome(Math.random, config().observadoresNomePct, nomesProibidos());
    if (nome) {
      ent.nameTag = nome;
      const h = hashDe(ent.id);
      const fingiu = !opcoes.abertoOk && !opcoes.debugPara && h < CHANCE_FINGIR;
      // o "entrou no jogo" chega alguns segundos DEPOIS: a pessoa vê a figura e só então lê o aviso (ou o contrário, e vai procurar o nome)
      const agora = system.currentTick;
      fantasmas.set(ent.id, { nome, alvoId: p.id, fingiu, avisarEm: agora + 60 + (h % 7) * 20, glitchEm: agora + 220 + (h % 23) * 40, voltarEm: 0 });
    }
    ent.setRotation({ x: 0, y: yaw });
  } catch (e) {
    registrarErro("Observadores: preparar", e);
    remover(ent);
    return { ok: false, texto: "Não consegui preparar a figura (veja o log do servidor)." };
  }
  const perso = sortearPersonalidade(Math.random);
  const cfg = config();
  const o = novoObs(ent, p.id, perso, ESTADOS.OCULTO, yaw, Math.min(aleatorio(perso.vida[0], perso.vida[1]), cfg.observadoresVidaMaxSeg));
  o.debug = !!opcoes.debugPara || cfg.observadoresDebug;
  o.debugPara = opcoes.debugPara;
  ativos.set(p.id, o);
  ultimaAparicaoTick = system.currentTick;
  ligarLacos();
  return { ok: true, texto: `Observador criado (${perso.id}) a ${distancia(p.location, lugar.pos).toFixed(0)} blocos.` };
}

/**
 * A figura perdeu o alvo (ele saiu, morreu, trocou de dimensão) ou deu erro, mas AINDA há quem possa vê-la: vira órfã. Continua em cena só para
 * fugir até ficar oculta de todos e então sai pelo caminho normal.
 * @param {string} chave @param {Obs} o
 */
function virarOrfao(chave, o) {
  const nova = chave.startsWith("orfao:") ? chave : `orfao:${o.ent.id}`;
  if (nova !== chave) {
    ativos.delete(chave);
    ativos.set(nova, o);
  }
  o.alvoId = "";
  o.vidaAlvoSeg = 0;
  if (o.estado !== ESTADOS.DESAPARECENDO && o.estado !== ESTADOS.AGUARDANDO) {
    o.estado = ESTADOS.DESAPARECENDO;
    o.estadoTick = system.currentTick;
  }
  ligarLacos();
}

/**
 * Tira a figura de cena AGORA, mas só se ninguém puder vê-la (todos os jogadores por perto ocultos de forma segura e confirmados por várias posições
 * de olho). Se alguém vê, ela vira órfã e segue fugindo. Todos os caminhos "imediatos" passam por aqui.
 * @param {string} chave
 * @returns {number} 1 se havia figura nessa chave (removida ou em saída), 0 se não havia
 */
function sairDeCena(chave) {
  const o = ativos.get(chave);
  if (!o) return 0;
  if (!o.ent.isValid) {
    ativos.delete(chave);
    desligarLacos();
    return 1;
  }
  const pos = o.ent.location;
  const vistas = medirVistas(o, jogadoresValidos(), pos, 9, false);
  const oculta = vistas.length === 0 || (todosOcultos(vistas, 2) && vistas.every((v) => confirmaOculto(v, pos)));
  if (oculta) {
    remover(o.ent);
    ativos.delete(chave);
    desligarLacos();
  } else virarOrfao(chave, o);
  return 1;
}

/**
 * Encerra o observador de um jogador (sem nunca sumir à vista): usado quando a pessoa sai, morre, troca de dimensão ou a pegadinha é parada.
 * @param {string} alvoId
 */
export function pararObservadoresDe(alvoId) {
  return sairDeCena(alvoId);
}

/**
 * Manda TODOS os observadores saírem de cena (botão do dono): somem os que ninguém vê; os que alguém vê viram órfãos e somem assim que ficarem ocultos.
 * @returns {{ removidos: number, saindo: number }}
 */
export function encerrarObservadores() {
  varrerOrfas(); // o que existe no mundo e ninguém rastreia entra no mesmo caminho (como órfã)
  const total = ativos.size;
  for (const chave of [...ativos.keys()]) sairDeCena(chave);
  const saindo = ativos.size;
  desligarLacos();
  return { removidos: total - saindo, saindo };
}

/** Só para os testes: esquece tudo (os testes recriam o mundo falso entre cenários). */
export function reiniciarObservadoresParaTeste() {
  ativos.clear();
  ultimaAparicaoTick = -1;
  desligarLacos();
}

/** Quantos estão ativos e quando foi a última aparição (para o painel do dono). */
export function statusObservadores() {
  const ticks = ultimaAparicaoTick < 0 ? undefined : system.currentTick - ultimaAparicaoTick;
  return { ativos: ativos.size, orfas: [...ativos.values()].filter((o) => o.alvoId === "").length, haSegundos: ticks === undefined ? undefined : Math.floor(ticks / 20), estados: [...ativos.values()].map((o) => o.estado) };
}

/** Interno de cada observador (para testes e para depurar no jogo). */
export function depurarObservadores() {
  return [...ativos.values()].map((o) => ({ estado: o.estado, rota: o.rota === undefined ? (o.busca ? "buscando" : "?") : o.rota === null ? "nenhuma" : o.rota.length, caminho: o.caminho.length, ocultas: o.ocultasSeguidas, olharSeg: Number(o.olharSeg.toFixed(1)), confirmasFalhas: o.confirmasFalhas, fugiuAberto: o.fugiuAberto, perso: o.perso.id, los: o.ultimoLos, mov: o.movimento, orfa: o.alvoId === "", vistas: o.vistas.length, falhasRota: o.falhasRota, pos: o.ent.isValid ? [Number(o.ent.location.x.toFixed(1)), Number(o.ent.location.y.toFixed(1)), Number(o.ent.location.z.toFixed(1))] : null }));
}

/** Liga ou desliga o debug do observador ativo de `alvoId` para quem testa. @param {string} alvoId @param {string} paraId */
export function alternarDebugObservador(alvoId, paraId) {
  const o = ativos.get(alvoId);
  if (!o) return undefined;
  o.debug = !o.debug;
  o.debugPara = o.debug ? paraId : undefined;
  return o.debug;
}

/**
 * Figuras que existem no mundo mas ninguém rastreia (sobraram de uma queda, de um /reload, ou foram invocadas por /summon): entram como órfãs.
 * Elas fogem e só saem quando ninguém as vê; nunca são removidas na cara de alguém.
 * @param {Entity} ent
 */
function adotarSeNaoRastreado(ent) {
  try {
    if (!ent.isValid || ent.typeId !== ID_ENTIDADE) return;
    for (const o of ativos.values()) if (o.ent.id === ent.id) return;
    const rot = ent.getRotation();
    const o = novoObs(ent, "", PERSONALIDADES.imediato, ESTADOS.DESAPARECENDO, rot.y, 0);
    ativos.set(`orfao:${ent.id}`, o);
    ligarLacos();
  } catch (e) {
    registrarErro("Observadores: adotar órfã", e);
  }
}

/** Varre todas as dimensões atrás de figuras sem dono. */
function varrerOrfas() {
  for (const d of DIMENSOES) {
    try {
      for (const e of world.getDimension(d).getEntities({ type: ID_ENTIDADE })) adotarSeNaoRastreado(e);
    } catch (e) {
      registrarErro("Observadores: varredura de órfãs", e);
    }
  }
}

// ------------------------------------------------------------------------------------ movimento
/** @param {Obs} o @param {number} m */
function definirMovimento(o, m) {
  if (o.movimento === m) return;
  o.movimento = m;
  try {
    o.ent.setProperty("vulpus:movimento", m);
  } catch {
    // entidade inválida: o cérebro limpa
  }
}

/** @param {Obs} o @param {Vec[]} caminho @param {number} velocidade @param {boolean} deFrente */
function seguir(o, caminho, velocidade, deFrente) {
  o.caminho = caminho.slice();
  o.velocidade = velocidade;
  o.deFrente = deFrente;
  o.semProgresso = 0;
  if (caminho.length) {
    definirMovimento(o, velocidade >= 4.5 ? 3 : 1);
    garantirMovedor();
  } else definirMovimento(o, 0);
}

function movedor() {
  let algum = false;
  const jogadores = jogadoresValidos();
  for (const o of ativos.values()) {
    if (o.caminho.length === 0) continue;
    algum = true;
    try {
      if (!o.ent.isValid) continue;
      const pos = o.ent.location;
      const alvo = { x: o.caminho[0].x + 0.5, y: o.caminho[0].y, z: o.caminho[0].z + 0.5 };
      const dx = alvo.x - pos.x;
      const dz = alvo.z - pos.z;
      const d = Math.hypot(dx, dz);
      const passo = (o.velocidade * PASSO_MOVEDOR) / 20;
      const novo = d <= passo ? alvo : { x: pos.x + (dx / d) * passo, y: pos.y + (alvo.y - pos.y) * Math.min(1, passo / Math.max(d, 0.01)), z: pos.z + (dz / d) * passo };
      // o caminho foi planejado no chão, mas o jogador pode ter mudado o mundo: não atravessa bloco
      const corpo = blocoEm(o.ent.dimension, novo.x, novo.y + 0.5, novo.z);
      const cabeca = blocoEm(o.ent.dimension, novo.x, novo.y + 1.5, novo.z);
      if (!ehPassavel(corpo) || !ehPassavel(cabeca)) {
        o.caminho = [];
        o.rota = undefined;
        definirMovimento(o, o.estado === ESTADOS.AGACHADO ? 2 : 0);
        continue;
      }
      const yawMov = yawPara(pos, alvo);
      const ref = o.vistas[0]?.p ?? jogadores.find((x) => x.id === o.alvoId);
      o.yawAlvo = o.deFrente && ref ? yawPara(novo, ref.location) : yawMov;
      const yawNovo = girarAte(o.ent.getRotation().y, o.yawAlvo, 38);
      // posição e rotação na MESMA chamada (um pacote só: sem a cabeça e o corpo chegando em tempos diferentes)
      try {
        o.ent.teleport(novo, { rotation: { x: 0, y: yawNovo } });
      } catch {
        o.ent.teleport(novo);
        o.ent.setRotation({ x: 0, y: yawNovo });
      }
      o.yawCabeca = yawNovo;
      if (d <= passo) o.caminho.shift();
      o.semProgresso = d > passo ? o.semProgresso + 1 : 0;
      if (o.semProgresso > 40) {
        o.caminho = [];
        o.rota = undefined;
      }
      if (o.caminho.length === 0) definirMovimento(o, o.estado === ESTADOS.AGACHADO ? 2 : 0);
    } catch (e) {
      registrarErro("Observadores: movedor", e);
      o.caminho = [];
    }
  }
  if (!algum && movedorId !== undefined) {
    system.clearRun(movedorId);
    movedorId = undefined;
  }
}

/** Cabeça: acompanha o jogador mais próximo (com os desvios das microações) a cada 4 ticks, sem raios, só enquanto a figura está parada. */
function cabeca() {
  for (const o of ativos.values()) {
    try {
      if (!o.ent.isValid || o.caminho.length > 0) continue;
      const E = ESTADOS;
      if (o.estado !== E.OCULTO && o.estado !== E.OBSERVANDO && o.estado !== E.PERCEBENDO && o.estado !== E.AGACHADO) continue;
      const atual = o.ent.getRotation();
      const x = atual.x + Math.max(-4, Math.min(4, o.pitchCabeca - atual.x));
      o.ent.setRotation({ x, y: girarAte(atual.y, o.yawCabeca, 12) });
    } catch {
      // inválida: o cérebro limpa
    }
  }
}

// ------------------------------------------------------------------------------------ rota de fuga (repartida em voltas)
/**
 * Começa uma busca de rota: caminhando no chão até a célula mais próxima onde nem cabeça nem pés ficam visíveis para NENHUM dos jogadores por perto
 * (os 4 mais próximos). A busca é retomada nas voltas seguintes, dentro do orçamento de raios (ORCAMENTO_ROTA_POR_VOLTA somado entre figuras).
 * @param {Obs} o @param {VistaDe[]} vistas
 */
function iniciarBusca(o, vistas) {
  const dim = o.ent.dimension;
  const inicio = o.ent.location;
  const refs = vistas.slice(0, 4);
  o.rota = undefined;
  if (refs.length === 0) {
    o.busca = null;
    return;
  }
  const olhos = refs.map((v) => v.p.getHeadLocation());
  const perto = refs[0].p.location;
  const distAtual = distanciaXZ(perto, inicio);
  /** @type {Map<string, boolean>} */
  const memoDestino = new Map();
  /** @param {number} x @param {number} y @param {number} z */
  const vizinhos = (x, y, z) => {
    /** @type {[number, number, number][]} */
    const res = [];
    for (const [dx, dz] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) {
      const nx = x + dx;
      const nz = z + dz;
      if (Math.hypot(nx - inicio.x, nz - inicio.z) > 18) continue;
      // não corre para o jogador: a distância até ele não pode encurtar
      if (distanciaXZ(perto, { x: nx + 0.5, y: 0, z: nz + 0.5 }) < Math.min(distAtual, 40) - 1.2) continue;
      for (const ny of [y + 1, y, y - 1, y - 2]) {
        const chao = blocoEm(dim, nx, ny - 1, nz);
        if (!chao || chao.isAir || chao.isLiquid || PASSAVEL.test(chao.typeId) || TRANSPARENTE.test(chao.typeId) || FOLHA.test(chao.typeId)) continue;
        if (ehPassavel(blocoEm(dim, nx, ny, nz)) && ehPassavel(blocoEm(dim, nx, ny + 1, nz))) {
          // subir 1 bloco exige espaço livre acima da célula de onde sai
          if (ny > y && !ehPassavel(blocoEm(dim, x, y + 2, z))) break;
          res.push([nx, ny, nz]);
          break;
        }
      }
    }
    return res;
  };
  /** @param {number} x @param {number} y @param {number} z @returns {boolean | undefined} undefined = sem orçamento agora */
  const ehDestino = (x, y, z) => {
    const k = `${x},${y},${z}`;
    const memo = memoDestino.get(k);
    if (memo !== undefined) return memo;
    // só vale a pena gastar raios se há alguma cobertura encostada na célula
    const encostada = [[1, 0], [-1, 0], [0, 1], [0, -1]].some(([dx, dz]) => ehCobertura(blocoEm(dim, x + dx, y + 1, z + dz)));
    if (!encostada) {
      memoDestino.set(k, false);
      return false;
    }
    if (raiosRotaNaVolta >= ORCAMENTO_ROTA_POR_VOLTA) return undefined;
    const pos = { x: x + 0.5, y, z: z + 0.5 };
    const r = olhos.every((olho) => ocultoRobusto(dim, olho, pos));
    memoDestino.set(k, r);
    return r;
  };
  o.busca = criarBuscaRota(inicio, vizinhos, ehDestino, 70);
  o.buscaDesde = system.currentTick;
}

/** Continua a busca de rota dentro do orçamento da volta. @param {Obs} o @param {number} agora */
function avancarBusca(o, agora) {
  if (!o.busca) return;
  if (agora - o.buscaDesde > 100) {
    // busca velha demais (o jogador já mudou de lugar): recomeça depois com os olhos de agora
    o.busca = null;
    o.rota = undefined;
    return;
  }
  /** @type {ReturnType<ReturnType<typeof criarBuscaRota>["avancar"]>} */
  let r;
  modoRota = true;
  try {
    r = o.busca.avancar(() => raiosRotaNaVolta >= ORCAMENTO_ROTA_POR_VOLTA);
  } finally {
    modoRota = false;
  }
  if (r.estado === "continua") return;
  o.busca = null;
  if (r.estado === "achou" && r.rota.length) {
    o.rota = r.rota;
    o.falhasRota = 0;
    seguir(o, r.rota, velocidadeDeFuga(o), false);
  } else {
    o.rota = null;
    o.falhasRota++;
    o.proximoCalculo = agora + 100;
  }
}

/** Velocidade de fuga: mais rápida quando alguém está perto. @param {Obs} o */
function velocidadeDeFuga(o) {
  const perto = (o.vistas[0]?.dist ?? 99) < 10;
  return perto ? Math.max(o.perso.velocidade, 4.8) : o.perso.velocidade;
}

// ------------------------------------------------------------------------------------ cérebro
/** Caminho em linha reta para longe de `ref`, no chão (recuo curto, afastamento ou fuga em campo aberto). @param {Obs} o @param {Vec} ref @param {number} [passos] @param {number} [desvioGraus]  gira a direção (contorna obstáculos) */
function caminhoDeRecuo(o, ref, passos = 5, desvioGraus = 0) {
  const dim = o.ent.dimension;
  const pos = o.ent.location;
  const bx = pos.x - ref.x;
  const bz = pos.z - ref.z;
  const rad = (desvioGraus * Math.PI) / 180;
  const dx = bx * Math.cos(rad) - bz * Math.sin(rad);
  const dz = bx * Math.sin(rad) + bz * Math.cos(rad);
  const n = Math.hypot(dx, dz) || 1;
  /** @type {Vec[]} */
  const caminho = [];
  let y = Math.floor(pos.y);
  for (let i = 1; i <= passos; i++) {
    const x = Math.floor(pos.x + (dx / n) * i);
    const z = Math.floor(pos.z + (dz / n) * i);
    const ny = chaoPerto(dim, x, z, y, 1, 2);
    if (ny === undefined) break;
    y = ny;
    caminho.push({ x, y: ny, z });
  }
  return caminho;
}

/** Microações naturais enquanto observa: virar a cabeça, ajustar a posição um pouco, ou ficar imóvel. @param {Obs} o @param {Vec} ref @param {number} agora */
function microacao(o, ref, agora) {
  if (agora < o.proximaMicro) return;
  o.proximaMicro = agora + Math.floor(aleatorio(50, 200));
  const r = Math.random();
  if (r < 0.4) {
    // vira a cabeça para o lado e volta
    o.desvioYaw = (Math.random() < 0.5 ? -1 : 1) * aleatorio(18, 40);
    o.microAte = agora + Math.floor(aleatorio(16, 40));
  } else if (r < 0.62 && o.caminho.length === 0) {
    // ajusta a posição: 1 a 2 blocos de lado, só se continuar com cobertura e chão
    const dim = o.ent.dimension;
    const pos = o.ent.location;
    const lado = ((Math.random() < 0.5 ? 1 : -1) * Math.PI) / 2 + (yawPara(pos, ref) * Math.PI) / 180;
    const x = Math.floor(pos.x - Math.sin(lado) * aleatorio(1, 2));
    const z = Math.floor(pos.z + Math.cos(lado) * aleatorio(1, 2));
    const y = chaoPerto(dim, x, z, pos.y, 1, 1);
    if (y !== undefined && Math.abs(y - pos.y) < 1.1) seguir(o, [{ x, y, z }], 1.4, true);
  }
  // senão: fica imóvel (também é uma escolha)
}

/** Estado de partida de uma fuga. @param {Obs} o @param {Vec} ref */
function iniciarFuga(o, ref) {
  if (o.rota === undefined && !o.busca) iniciarBusca(o, o.vistas);
  if (o.estado === ESTADOS.RECUANDO) {
    seguir(o, caminhoDeRecuo(o, ref), 1.7, true);
    return;
  }
  if (o.estado === ESTADOS.AGACHADO || !o.rota) {
    // sem rota (ainda buscando, ou nenhuma): fica quieta, agachada; a busca segue nas próximas voltas
    seguir(o, [], 0, false);
    definirMovimento(o, 2);
    return;
  }
  seguir(o, o.rota, velocidadeDeFuga(o), false);
}

/**
 * Uma volta do cérebro para UMA figura. Lança em caso de erro (quem chama trata sem nunca remover à vista).
 * @param {string} chave @param {Obs} o @param {Player[]} jogadores @param {Map<string, Player>} porId @param {ReturnType<typeof config>} cfg @param {number} agora
 */
function cerebroDe(chave, o, jogadores, porId, cfg, agora) {
  if (!o.ent.isValid) {
    ativos.delete(chave); // sumiu sozinha (chunk descarregado, comando): não há o que esconder
    return;
  }
  const alvo = o.alvoId ? porId.get(o.alvoId) : undefined;
  if (o.alvoId && !(alvo && alvo.dimension.id === o.ent.dimension.id)) {
    sairDeCena(chave); // alvo foi embora: remove se ninguém vê, senão vira órfã (a próxima volta cuida dela)
    return;
  }
  if (raiosNaVolta >= MAX_RAIOS_POR_VOLTA) return; // orçamento da volta: o resto espera 0,5 s
  efeitosFantasma(o, agora);
  const pos = o.ent.location;
  const idade = (agora - o.nascTick) / 20;
  const vistas = medirVistas(o, jogadores, pos, cfg.observadoresConeOlhar, true);
  o.vistas = vistas;
  if (vistas.length === 0) {
    // ninguém em 128 blocos: ninguém consegue ver a figura
    remover(o.ent);
    ativos.delete(chave);
    return;
  }
  const maisPerto = vistas[0];
  const ref = maisPerto.p;
  const distRef = maisPerto.dist;
  // prazo duro: depois dele, com TODOS a 90+ blocos, sai sem exigir ocultação (ninguém distingue uma figura tão longe)
  if (remocaoDura(idade, cfg.observadoresVidaMaxSeg, distRef)) {
    remover(o.ent);
    ativos.delete(chave);
    return;
  }
  const forcar = (!cfg.observadoresLigado && !o.debugPara) || passouDaVida(idade, cfg.observadoresVidaMaxSeg);
  o.ultimoLos = Math.min(...vistas.map((v) => v.ob ?? 2));
  const visivelAlgum = vistas.some((v) => v.visivel);
  const olhandoAlgum = vistas.some((v) => v.olhando);
  const todosSeguros = vistas.every((v) => v.ocultoSeguro);
  o.ocultasSeguidas = todosSeguros ? o.ocultasSeguidas + 1 : 0;
  o.olharSeg = acumularOlhar(o.olharSeg, olhandoAlgum, DT_CEREBRO);
  if (visivelAlgum) o.visto = true;
  const reacao = distanciaReacao(o.perso, cfg.observadoresReacao);
  const tEstado = (agora - o.estadoTick) / 20;
  const ctx = {
    tSeg: tEstado,
    idadeSeg: idade,
    dist: distRef,
    olhandoAgora: olhandoAlgum,
    olharSeg: o.olharSeg,
    visivel: visivelAlgum,
    escondido: todosOcultos(vistas, o.ocultasSeguidas),
    vistoAlgumaVez: o.visto,
    jogadorPerto: vistas.some((v) => v.dist < reacao),
    temRota: o.rota === undefined ? undefined : o.rota !== null,
    chegou: o.caminho.length === 0,
    vidaAlvoSeg: forcar ? 0 : Math.min(o.vidaAlvoSeg, cfg.observadoresVidaMaxSeg),
    limiteOlharSeg: limiteOlhar(o.perso, cfg.observadoresOlharSeg),
    esperaSemVerSeg: 100,
    forcarSaida: forcar,
  };
  let n = proximoEstado(o.estado, ctx, o.perso, Math.random);
  let guarda = 0;
  while (n.estado !== o.estado && guarda++ < 3) {
    entrarNoEstado(o, ref.location, n.estado, agora);
    // estados de decisão (sendo_observado) resolvem na mesma volta
    ctx.tSeg = 0;
    ctx.temRota = o.rota === undefined ? undefined : o.rota !== null;
    n = proximoEstado(o.estado, ctx, o.perso, Math.random);
  }
  if (o.estado === ESTADOS.AGUARDANDO) {
    // regra dura: só aqui, oculta de TODOS em voltas seguidas e confirmada por várias posições de olho, a figura sai do mundo
    if (todosOcultos(vistas, o.ocultasSeguidas) && vistas.every((v) => confirmaOculto(v, pos))) {
      remover(o.ent);
      ativos.delete(chave);
      return;
    }
    o.ocultasSeguidas = 0;
    o.estado = ESTADOS.DESAPARECENDO; // alguém voltou a ver (ou quase): adia
    o.confirmasFalhas++;
    if (o.confirmasFalhas >= 2 && o.caminho.length === 0 && !o.busca) {
      o.confirmasFalhas = 0;
      iniciarBusca(o, vistas);
    }
  }
  comportamentoDoEstado(o, ref, vistas, agora, forcar);
  o.erros = 0;
  if (o.debug) mostrarDebug(o, ref, distRef, vistas);
}

function cerebro() {
  raiosNaVolta = 0;
  raiosRotaNaVolta = 0;
  const agora = system.currentTick;
  const cfg = config();
  const jogadores = jogadoresValidos();
  /** @type {Map<string, Player>} */
  const porId = new Map(jogadores.map((p) => [p.id, p]));
  for (const [chave, o] of [...ativos]) {
    try {
      cerebroDe(chave, o, jogadores, porId, cfg, agora);
    } catch (e) {
      registrarErro("Observadores: cérebro", e);
      o.erros++;
      try {
        sairDeCena(chave); // erro: sai pelo mesmo caminho seguro (se alguém vê, vira órfã); a rede de segurança é o timer da entidade
      } catch (e2) {
        registrarErro("Observadores: saída após erro", e2);
      }
    }
  }
  modoRota = false;
  desligarLacos();
}

/** @param {Obs} o @param {Vec} ref @param {string} novo @param {number} agora */
function entrarNoEstado(o, ref, novo, agora) {
  o.estado = novo;
  o.estadoTick = agora;
  const E = ESTADOS;
  switch (novo) {
    case E.OBSERVANDO:
    case E.PERCEBENDO:
      definirMovimento(o, o.caminho.length ? o.movimento : 0);
      break;
    case E.SENDO_OBSERVADO:
      if (!o.busca) iniciarBusca(o, o.vistas);
      break;
    case E.RECUANDO:
      if (o.rota === undefined && !o.busca) iniciarBusca(o, o.vistas);
      iniciarFuga(o, ref);
      break;
    case E.PROCURANDO_COBERTURA:
      iniciarFuga(o, ref);
      break;
    case E.AGACHADO:
      seguir(o, [], 0, false);
      definirMovimento(o, 2);
      break;
    default:
      break;
  }
}

/**
 * O que fazer a cada volta dentro de um estado: cabeça, microações, continuar a busca de rota, e a fuga/afastamento quando não há cobertura.
 * Nenhum estado depende só de "rota === null": a busca recomeça de tempos em tempos, e sem cobertura a figura se afasta (agachada enquanto
 * encarada, andando devagar quando ninguém a vê) até ficar longe demais para ser distinguida.
 * @param {Obs} o @param {Player} ref @param {VistaDe[]} vistas @param {number} agora @param {boolean} forcar
 */
function comportamentoDoEstado(o, ref, vistas, agora, forcar) {
  const E = ESTADOS;
  const pos = o.ent.location;
  const visivelAlgum = vistas.some((v) => v.visivel);
  const todosSeguros = vistas.every((v) => v.ocultoSeguro);
  // a cabeça acompanha o jogador mais próximo, com desvios curtos de "olhar para o lado" (o laço da cabeça aplica a cada 4 ticks)
  let alvoYaw = yawPara(pos, ref.location);
  if (o.estado === E.OBSERVANDO || o.estado === E.OCULTO || o.estado === E.PERCEBENDO) {
    if (agora < o.microAte) alvoYaw += o.desvioYaw;
    if (o.estado === E.OBSERVANDO) microacao(o, ref.location, agora);
  }
  o.yawCabeca = alvoYaw;
  o.pitchCabeca = Math.max(-30, Math.min(30, pitchPara(cabecaDe(pos), ref.getHeadLocation())));
  const fugindo = o.estado === E.PROCURANDO_COBERTURA || o.estado === E.AGACHADO || o.estado === E.DESAPARECENDO || o.estado === E.RECUANDO;
  // busca de rota em andamento: continua (o orçamento de raios é repartido entre as voltas)
  if (o.busca) avancarBusca(o, agora);
  else if (fugindo && !todosSeguros && o.caminho.length === 0 && agora >= o.proximoCalculo && o.falhasRota < FALHAS_ROTA_ABERTO + 1) {
    // o caminho acabou (ou foi cancelado) e ainda dá para alguém ver a figura: uma busca nova, com os olhos de agora, no máximo a cada 3 s
    o.proximoCalculo = agora + 60;
    iniciarBusca(o, vistas);
    avancarBusca(o, agora);
  } else if (fugindo && o.falhasRota > FALHAS_ROTA_ABERTO && agora >= o.proximoCalculo) {
    // várias buscas sem achar cobertura: dá uma pausa e volta a tentar depois (o mundo e os jogadores mudam)
    o.falhasRota = FALHAS_ROTA_ABERTO;
  }
  const semCobertura = o.rota === null || o.falhasRota >= FALHAS_ROTA_ABERTO;
  if (fugindo && o.caminho.length === 0 && !o.busca && !todosSeguros && (semCobertura || forcar)) {
    if (visivelAlgum) {
      // sem nenhuma cobertura e ainda vista: agacha; passado o tempo (ou na saída forçada), sai correndo para longe e some quando estiver longe demais
      if (forcar || (agora - o.estadoTick) / 20 > ESPERA_FUGA_ABERTA_SEG || o.confirmasFalhas >= 4) {
        o.fugiuAberto = true;
        seguir(o, caminhoDeRecuo(o, ref.location, 110), 5.2, false);
      } else definirMovimento(o, 2);
    } else {
      // ninguém a vê, mas também não é seguro remover (campo aberto, só fora do campo de visão): se afasta andando, sem pressa
      seguir(o, caminhoDeRecuo(o, ref.location, 30), 2.6, false);
    }
  }
  if (o.fugiuAberto && o.caminho.length === 0 && !todosSeguros && vistas[0].dist < DIST_INVISIVEL) {
    // a corrida em linha reta bateu num obstáculo: tenta outro rumo (até 70° para cada lado) e continua se afastando
    for (let tentativa = 0; tentativa < 4; tentativa++) {
      const c = caminhoDeRecuo(o, ref.location, 40, (Math.random() < 0.5 ? -1 : 1) * aleatorio(15, 70));
      if (c.length >= 6) {
        seguir(o, c, 5.2, false);
        break;
      }
    }
  }
}

/** @param {Obs} o @param {Player} ref @param {number} dist @param {VistaDe[]} vistas */
function mostrarDebug(o, ref, dist, vistas) {
  const alvo = jogadoresValidos().find((x) => x.id === (o.debugPara ?? (ehDono(ref) ? ref.id : "")));
  if (!alvo) return;
  try {
    const base = linhaDebug({ estado: o.estado, dist, olharSeg: o.olharSeg, los: o.ultimoLos < 2, rota: o.rota === undefined ? -1 : o.rota?.length ?? 0, perso: o.perso.id });
    alvo.onScreenDisplay.setActionBar(`${base} §7vendo=${vistas.filter((v) => v.visivel).length}/${vistas.length}${o.alvoId === "" ? " órfã" : ""}`);
  } catch {
    // sem barra de ação
  }
}

// ------------------------------------------------------------------------------------ frequência (aparições raras e imprevisíveis)
function oportunidade() {
  const cfg = config();
  if (!cfg.observadoresLigado) return;
  cfgFreq.minMin = Math.min(cfg.observadoresMinMin, cfg.observadoresMaxMin);
  cfgFreq.maxMin = Math.max(cfg.observadoresMinMin, cfg.observadoresMaxMin);
  cfgFreq.chancePct = cfg.observadoresChance;
  cfgFreq.regiaoMin = cfg.observadoresRegiaoMin;
  cfgFreq.maxGlobal = cfg.observadoresMaxGlobal;
  const tick = system.currentTick;
  const agoraSeg = Math.floor(tick / 20);
  let tentou = false;
  for (const p of world.getAllPlayers()) {
    try {
      if (!p.isValid) continue;
      const antes = ultimoPoll.get(p.id);
      ultimoPoll.set(p.id, tick);
      const pos = p.location;
      const prev = ultimaPos.get(p.id);
      ultimaPos.set(p.id, { x: pos.x, y: pos.y, z: pos.z });
      if (motivoInelegivel(p)) continue;
      // só conta tempo de quem está explorando (andou pelo menos alguns blocos desde a última checagem)
      if (antes !== undefined && prev && distanciaXZ(prev, pos) >= 3) governador.jogou(p.id, Math.min(60, (tick - antes) / 20));
      if (tentou) continue;
      let outroPerto = false;
      for (const o of ativos.values()) if (o.ent.isValid && o.ent.dimension.id === p.dimension.id && distancia(o.ent.location, pos) < 90) outroPerto = true;
      const v = governador.avaliar(p.id, { agoraSeg, ativosGlobal: ativos.size, ativoDoJogador: ativos.has(p.id), regiao: regiaoDe(p.dimension.id, pos), outroPerto });
      if (v !== "tentar") continue;
      tentou = true; // no máximo uma tentativa por volta
      const r = criarObservador(p, {});
      if (r.ok) governador.apareceu(p.id, agoraSeg, regiaoDe(p.dimension.id, pos));
      else governador.cancelada(p.id, agoraSeg);
    } catch (e) {
      registrarErro("Observadores: oportunidade", e);
    }
  }
  governador.limpar(agoraSeg);
}

system.runInterval(oportunidade, PASSO_OPORTUNIDADE);

// ------------------------------------------------------------------------------------ limpeza (sempre pela saída "só fora da vista")
world.afterEvents.playerLeave.subscribe(({ playerId }) => {
  sairDeCena(playerId);
  governador.sair(playerId);
  ultimaPos.delete(playerId);
  ultimoPoll.delete(playerId);
});
world.afterEvents.playerDimensionChange?.subscribe(({ player }) => {
  sairDeCena(player.id);
});
world.afterEvents.entityDie.subscribe(({ deadEntity }) => {
  try {
    if (deadEntity.typeId === "minecraft:player") sairDeCena(deadEntity.id);
  } catch {
    // entidade já inválida
  }
});
// figuras sem dono (sobraram de uma queda, /reload ou /summon) entram como órfãs assim que carregam, aparecem ou alguém entra no mundo
world.afterEvents.entityLoad?.subscribe(({ entity }) => adotarSeNaoRastreado(entity));
world.afterEvents.entitySpawn?.subscribe(({ entity }) => adotarSeNaoRastreado(entity));
world.afterEvents.playerSpawn?.subscribe(({ initialSpawn }) => {
  if (initialSpawn) varrerOrfas();
});
// ao ligar: o que sobrou de antes de uma queda ou /reload é adotado (foge e só sai quando ninguém vê)
system.runTimeout(varrerOrfas, 60);

// ------------------------------------------------------------------------------------ painel do dono e pegadinha
/** @type {Map<string, number>} último disparo manual por alvo (evita metralhar a mesma pessoa) */
const ultimoManual = new Map();
const ESPERA_MANUAL_TICKS = 45 * 20;

/**
 * Dispara um observador contra uma pessoa ESCOLHIDA (pegadinha do dono): o mesmo caminho real (lugar com cobertura, fuga, remoção só fora da vista),
 * com limite global, espera de 45 s por alvo e sem avisar a pessoa de nada. Quem chama já conferiu que é o dono.
 * @param {Player} autor
 * @param {Player} alvo
 * @returns {{ ok: boolean, texto: string }}
 */
export function chamarObservador(autor, alvo) {
  if (!ehDono(autor)) return { ok: false, texto: "Só o dono usa isso." };
  const agora = system.currentTick;
  if (agora - (ultimoManual.get(alvo.id) ?? -1e9) < ESPERA_MANUAL_TICKS) return { ok: false, texto: `Espere um pouco para repetir em ${alvo.name}.` };
  if (ativos.size >= config().observadoresMaxGlobal && !ativos.has(alvo.id)) return { ok: false, texto: "Limite de observadores ao mesmo tempo atingido." };
  const r = criarObservador(alvo, {});
  if (r.ok) ultimoManual.set(alvo.id, agora);
  return r.ok ? { ok: true, texto: `Observador enviado para ${alvo.name}. ${r.texto}` } : r;
}

/**
 * Debug do dono: dispara um raio da cabeça na direção do olhar e mostra o que a API devolveu CRU (faceLocation, posição do bloco) e como interpretamos.
 * Um teste em cima de um bloco longe da origem do mundo (ex.: um tronco em x=200) responde se o faceLocation é relativo ao bloco ou ao mundo.
 * @param {Player} p
 * @returns {string[]} linhas para o chat do dono
 */
export function depurarFaceLocation(p) {
  if (!ehDono(p)) return ["Só o dono usa isso."];
  const olho = p.getHeadLocation();
  const dir = p.getViewDirection();
  let hit;
  try {
    hit = p.dimension.getBlockFromRay(olho, dir, { maxDistance: 24, includeLiquidBlocks: false, includePassableBlocks: false });
  } catch (e) {
    return [`Erro no raio: ${e}`];
  }
  if (!hit) return ["Nenhum bloco no olhar (até 24 blocos). Olhe para um tronco ou uma pedra."];
  const b = hit.block.location;
  const f = hit.faceLocation;
  const x = intersecaoBloco(olho, dir, b.x, b.y, b.z);
  const f3 = (/** @type {{ x: number, y: number, z: number }} */ v) => `${v.x.toFixed(3)}, ${v.y.toFixed(3)}, ${v.z.toFixed(3)}`;
  const linhas = [
    `§7[faceLocation] bloco §f${hit.block.typeId} §7em §f${b.x}, ${b.y}, ${b.z}`,
    `§7faceLocation cru: §f${f3(f)}`,
    `§7interpretação: §f${interpretarFace(b, f)} §7(relativo = 0 a 1 em cada eixo; mundo = dentro do bloco, em coordenadas do mundo)`,
    x ? `§7pela geometria: o raio entra no bloco a §f${x.entra.toFixed(2)} §7e sai a §f${x.sai.toFixed(2)} §7blocos do olho` : "§7pela geometria: o raio não toca a caixa do bloco (arredondamento)",
  ];
  console.warn(`[Vulpus][Observadores] ${linhas.join(" | ")}`);
  return linhas;
}

/** Texto de status do painel. */
function linhaStatus() {
  const s = statusObservadores();
  const cfg = config();
  return [
    `§7Sistema: ${cfg.observadoresLigado ? "§aligado" : "§cdesligado §7(o botão de teste funciona mesmo assim)"}`,
    `§7Ativos agora: §f${s.ativos}${s.orfas ? ` §7(${s.orfas} saindo de cena)` : ""}${s.estados.length ? ` §7(${s.estados.join(", ")})` : ""}`,
    `§7Última aparição: §f${s.haSegundos === undefined ? "nenhuma desde que o servidor ligou" : `há ${Math.floor(s.haSegundos / 60)} min ${s.haSegundos % 60} s`}`,
  ].join("\n");
}

/**
 * Painel do dono: testar um observador em si mesmo, ligar o debug, encerrar todos e ligar/desligar o sistema.
 * @param {Player} player
 * @param {() => any} [voltar]
 */
export async function menuObservadoresDono(player, voltar) {
  if (!ehDono(player)) {
    registrarLogDono(player.name, "abrir observadores", "", false, "não é dono");
    erro(player, "Só o dono usa os Observadores.");
    return;
  }
  const aqui = () => menuObservadoresDono(player, voltar);
  /** @param {string} acao @param {{ ok: boolean, texto: string }} r */
  const resultado = (acao, r) => {
    registrarLogDono(player.name, `observador: ${acao}`, player.name, r.ok, r.ok ? "" : r.texto);
    if (r.ok) ok(player, `§a${r.texto} Olhe em volta (de lado ou para trás): ela espera você virar.`);
    else erro(player, r.texto);
  };
  const lista = new Lista("Observadores")
    .texto(`§7Figuras humanoides raras que observam de longe e somem escondidas. O teste usa o caminho real (cobertura, fuga, remoção fora da vista), só ignora a raridade.\n\n${linhaStatus()}`)
    .botao("§bTestar em mim (com cobertura)", ICONES.spawn, async (p) => {
      resultado("testar", criarObservador(p, { debugPara: p.id, ignorarAjuste: true }));
      await aqui();
    })
    .botao("§bTestar em campo aberto §7(sem exigir cobertura)", ICONES.spawn, async (p) => {
      resultado("testar aberto", criarObservador(p, { abertoOk: true, debugPara: p.id, ignorarAjuste: true }));
      await aqui();
    })
    .botao("Debug: estado na barra de ação (liga/desliga)", ICONES.ajustes, async (p) => {
      const r = alternarDebugObservador(p.id, p.id);
      if (r === undefined) erro(p, "Não há observador ativo para você. Use um teste primeiro.");
      else ok(p, r ? "§aDebug ligado: o estado aparece na barra de ação." : "§aDebug desligado.");
      await aqui();
    })
    .botao("Debug: faceLocation (olhe para um tronco ou pedra)", ICONES.buscar, async (p) => {
      registrarLogDono(p.name, "observador: debug faceLocation", "", true);
      for (const l of depurarFaceLocation(p)) ok(p, l);
      await aqui();
    })
    .botao("§cEncerrar todos os observadores (só fora da vista)", ICONES.nao, async (p) => {
      const r = encerrarObservadores();
      registrarLogDono(p.name, "observador: encerrar todos", "", true);
      ok(p, r.saindo > 0 ? `§a${r.saindo} observador(es) ainda em cena: alguém os vê, então eles se escondem antes de sair.` : "§aNenhum observador em cena.");
      await aqui();
    })
    .botao(config().observadoresLigado ? "§cDesligar o sistema (para as aparições automáticas)" : "§aLigar o sistema (aparições raras para todos)", ICONES.ajustes, async (p) => {
      if (!ehDono(p)) return;
      const novo = !config().observadoresLigado;
      salvarConfig({ observadoresLigado: novo });
      registrarLogDono(p.name, `observador: sistema ${novo ? "ligado" : "desligado"}`, "", true);
      ok(p, novo ? "§aObservadores ligados: aparecem raramente para quem está explorando." : "§aObservadores desligados (os que estão em cena saem de forma natural, sem sumir à vista).");
      await aqui();
    });
  await lista.voltar(voltar).abrir(player);
}
