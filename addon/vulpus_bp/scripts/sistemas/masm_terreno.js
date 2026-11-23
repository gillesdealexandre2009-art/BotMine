// @ts-check
// Terreno temporário da masmorra: colunas de bloco que SOBEM do chão (golpes dos chefes: tremor, sismo, colunas, erupção) e voltam
// ao ar sozinhas. Regras de segurança, porque isto mexe no mundo de verdade:
//  * só se põe bloco onde há AR e chão firme embaixo; nunca onde há gente ou criatura (quem estiver ali é arremessado pelo golpe);
//  * na hora de remover, só vira ar o bloco que AINDA é o bloco temporário (o que a pessoa trocou fica como está);
//  * tudo o que está de pé fica anotado no mundo (vulpus:masm_terreno); se o servidor cair no meio de uma luta, a limpeza roda ao
//    ligar de novo e a cada minuto, e tenta de novo se o pedaço do mundo ainda não carregou;
//  * teto de blocos ao mesmo tempo (MAX_BLOCOS): uma luta nunca enche a sala.
import { system, world } from "@minecraft/server";
import { lerMundo, salvarMundo } from "../core/db.js";
import { registrarErro } from "../core/util.js";

/** @typedef {import("@minecraft/server").Dimension} Dimension */
/** @typedef {{ d: string, x: number, y: number, z: number, id: string, ate: number }} Bloco */

const CHAVE = "vulpus:masm_terreno";
/** Máximo de blocos temporários de pé ao mesmo tempo (no mundo todo). */
export const MAX_BLOCOS = 500;
/** Depois deste tempo além do previsto, uma sobra é removida de qualquer jeito. */
const SOBRA_MS = 15_000;

/** Bloco temporário de cada andar (bate com a arquitetura do andar). */
export const BLOCO_DO_ANDAR = Object.freeze([
  "minecraft:packed_mud",
  "minecraft:red_nether_bricks",
  "minecraft:deepslate_bricks",
  "minecraft:calcite",
  "minecraft:crimson_planks",
]);

/** @type {Map<string, Bloco>} */
const ativos = new Map();
let carregado = false;
let sujo = false;

/** @param {string} d @param {number} x @param {number} y @param {number} z */
const chaveDe = (d, x, y, z) => `${d}|${x},${y},${z}`;

function carregar() {
  if (carregado) return;
  carregado = true;
  const lista = lerMundo(CHAVE, []);
  if (!Array.isArray(lista)) return;
  for (const b of lista) {
    if (b && typeof b.d === "string" && [b.x, b.y, b.z, b.ate].every(Number.isFinite) && typeof b.id === "string") ativos.set(chaveDe(b.d, b.x, b.y, b.z), b);
  }
}

function gravar() {
  if (!sujo) return;
  sujo = false;
  salvarMundo(CHAVE, ativos.size ? [...ativos.values()] : undefined);
}

/**
 * Tira um bloco temporário de pé (vira ar só se ainda for o bloco temporário).
 * @param {Bloco} b
 * @returns {boolean} true se resolvido (removido ou já diferente); false se o pedaço do mundo não está carregado (tentar de novo)
 */
function remover(b) {
  const dim = world.getDimension(b.d);
  const bloco = dim.getBlock({ x: b.x, y: b.y, z: b.z });
  if (!bloco) return false;
  if (bloco.typeId === b.id) bloco.setType("minecraft:air");
  return true;
}

/** @param {string} chave */
function soltar(chave) {
  const b = ativos.get(chave);
  if (!b) return;
  try {
    if (remover(b)) {
      ativos.delete(chave);
      sujo = true;
    }
  } catch (e) {
    registrarErro("Terreno: remover", e);
  }
}

/** Alguém (jogador ou criatura) ocupa o espaço da célula? @param {Dimension} dim @param {number} x @param {number} y @param {number} z */
function ocupada(dim, x, y, z) {
  try {
    return dim.getEntities({ location: { x: x + 0.5, y: y + 1, z: z + 0.5 }, maxDistance: 1.1 }).some((e) => e.typeId !== "minecraft:item");
  } catch {
    return true;
  }
}

/**
 * Faz uma coluna subir do chão, com `altura` blocos, e a devolve ao ar depois de `ticks`. Cada bloco cai um pouco depois do de baixo
 * para a coluna "descer" suavemente.
 * @param {Dimension} dim @param {number} x @param {number} baseY  y do primeiro bloco (o chão fica em baseY - 1)
 * @param {number} z @param {number} altura @param {string} id @param {number} ticks
 * @returns {boolean} se subiu (false se o lugar não serve: sem chão firme, bloco no caminho, gente em cima ou teto de blocos)
 */
export function erguerColuna(dim, x, baseY, z, altura, id, ticks) {
  carregar();
  if (ativos.size + altura > MAX_BLOCOS) return false;
  try {
    const chao = dim.getBlock({ x, y: baseY - 1, z });
    if (!chao || chao.isAir || chao.isLiquid) return false;
    for (let h = 0; h < altura; h++) {
      const b = dim.getBlock({ x, y: baseY + h, z });
      if (!b || !b.isAir) return false;
    }
    if (ocupada(dim, x, baseY, z)) return false;
    for (let h = 0; h < altura; h++) {
      const y = baseY + h;
      dim.getBlock({ x, y, z })?.setType(id);
      const chave = chaveDe(dim.id, x, y, z);
      ativos.set(chave, { d: dim.id, x, y, z, id, ate: Date.now() + ticks * 50 + (altura - h) * 100 });
      system.runTimeout(() => soltar(chave), ticks + (altura - 1 - h) * 2);
    }
    sujo = true;
    return true;
  } catch (e) {
    registrarErro("Terreno: erguer", e);
    return false;
  }
}

/** Remove o que passou do prazo (ou já devia ter caído). Roda ao ligar e a cada minuto. */
export function limparSobras() {
  carregar();
  const agora = Date.now();
  for (const [chave, b] of [...ativos]) {
    if (agora < b.ate + SOBRA_MS) continue;
    soltar(chave);
  }
  gravar();
}

/** Remove TODO o terreno temporário (comando da staff / desligar a masmorra). @returns {number} quantos blocos tentou remover */
export function limparTudo() {
  carregar();
  const n = ativos.size;
  for (const chave of [...ativos.keys()]) soltar(chave);
  gravar();
  return n;
}

/** Quantos blocos temporários estão de pé agora. */
export const contarAtivos = () => (carregar(), ativos.size);

system.runTimeout(() => {
  try {
    // tudo o que sobrou de antes de reiniciar já devia ter caído: limpa já (o que estiver em área descarregada tenta de novo no minuto seguinte)
    carregar();
    for (const b of ativos.values()) b.ate = 0;
    limparSobras();
  } catch (e) {
    registrarErro("Terreno: limpeza inicial", e);
  }
}, 100);

system.runInterval(() => {
  try {
    limparSobras();
  } catch (e) {
    registrarErro("Terreno: limpeza", e);
  }
}, 20 * 60);

system.runInterval(() => {
  try {
    gravar();
  } catch (e) {
    registrarErro("Terreno: gravar", e);
  }
}, 40);
