// @ts-check
// Mão esquerda estilo Java: o que cada jogador guarda nela e o que pode ir para lá. O jogo recusa tocha no espaço da
// mão esquerda de verdade, então a pilha fica guardada por jogador (propriedade do jogador) e é usada ao clicar num bloco.
// Fica no núcleo para o menu de Ajustes não importar o sistema (que precisa ser carregado por último, depois das proteções).
import { BlockPermutation, BlockTypes, ItemStack } from "@minecraft/server";
import * as textos from "../textos/mao_esquerda.js";
import { dadosJogador, editarJogador } from "./db.js";
import { registrarErro } from "./util.js";

/** @typedef {import("@minecraft/server").Player} Player */
/** @typedef {{ tipo: "tocha" | "lanterna" | "luz", id: string, base: BlockPermutation }} Colocavel */
/** @typedef {{ id: string, n: number }} Guardado */

const PROP_ITEM = "vulpus:maoesq_item";
/** Uma pilha, como a mão esquerda do Java. */
const LIMITE = 64;
/** Blocos de iluminação simples (sem orientação nem função). */
const LUZ = /^minecraft:(?:glowstone|sea_lantern|shroomlight|ochre_froglight|verdant_froglight|pearlescent_froglight)$/;

/** @type {Map<string, Colocavel | null>} */
const cache = new Map();

/** @param {Player} player */
export const maoEsqLigada = (player) => dadosJogador(player).ajustes.maoEsq;

/**
 * Liga ou desliga para a pessoa e devolve o novo valor.
 * @param {Player} player
 */
export function alternarMaoEsq(player) {
  const agora = !maoEsqLigada(player);
  editarJogador(player, (d) => {
    d.ajustes.maoEsq = agora;
  });
  return agora;
}

/**
 * O que o item é para a mão esquerda (ou undefined se não for tocha, lanterna ou bloco de iluminação).
 * @param {string} typeId
 * @returns {Colocavel | undefined}
 */
export function classificar(typeId) {
  if (cache.has(typeId)) return cache.get(typeId) ?? undefined;
  /** @type {Colocavel | null} */
  let achado = null;
  try {
    if (BlockTypes.get(typeId)) {
      const base = BlockPermutation.resolve(typeId);
      const estados = base.getAllStates();
      if ("torch_facing_direction" in estados) achado = { tipo: "tocha", id: typeId, base };
      else if (typeId.endsWith("lantern") && "hanging" in estados) achado = { tipo: "lanterna", id: typeId, base };
      else if (LUZ.test(typeId)) achado = { tipo: "luz", id: typeId, base };
    }
  } catch (e) {
    registrarErro(`Mão esquerda: ${typeId}`, e);
  }
  cache.set(typeId, achado);
  return achado ?? undefined;
}

/** "minecraft:soul_torch" vira "soul torch". @param {string} id */
export const nomeDoItem = (id) => id.replace(/^minecraft:/, "").replace(/_/g, " ");

/**
 * A pilha guardada na mão esquerda da pessoa, se houver.
 * @param {Player} player
 * @returns {Guardado | undefined}
 */
export function lerGuardado(player) {
  try {
    const texto = player.getDynamicProperty(PROP_ITEM);
    if (typeof texto !== "string") return undefined;
    const g = JSON.parse(texto);
    if (typeof g?.id !== "string" || !Number.isInteger(g.n) || g.n < 1) return undefined;
    return { id: g.id, n: Math.min(LIMITE, g.n) };
  } catch {
    return undefined;
  }
}

/** @param {Player} player @param {Guardado | undefined} g */
function gravarGuardado(player, g) {
  player.setDynamicProperty(PROP_ITEM, g ? JSON.stringify(g) : undefined);
}

/**
 * Tira um item da pilha guardada (depois de colocar um bloco). Devolve o que sobrou.
 * @param {Player} player
 * @param {string} id
 * @returns {Guardado | undefined}
 */
export function tirarUm(player, id) {
  const g = lerGuardado(player);
  if (!g || g.id !== id) return undefined;
  const sobra = g.n > 1 ? { id, n: g.n - 1 } : undefined;
  gravarGuardado(player, sobra);
  return sobra;
}

/**
 * /esq: guarda a pilha da mão principal na mão esquerda (trocando com a que já estava lá) e liga a opção.
 * Com a mão vazia, traz de volta a pilha guardada. Só tochas, lanternas e blocos de iluminação.
 * @param {Player} player
 * @returns {{ ok: boolean, texto: string }}
 */
export function mandarParaEsquerda(player) {
  const inv = player.getComponent("minecraft:inventory")?.container;
  if (!inv) return { ok: false, texto: textos.SEM_ITEM };
  const casinha = player.selectedSlotIndex;
  const mao = inv.getItem(casinha);
  const guardado = lerGuardado(player);
  if (!mao) {
    if (!guardado) return { ok: false, texto: textos.SEM_ITEM };
    inv.setItem(casinha, new ItemStack(guardado.id, guardado.n));
    gravarGuardado(player, undefined);
    return { ok: true, texto: textos.DEVOLVEU(nomeDoItem(guardado.id), guardado.n) };
  }
  if (!classificar(mao.typeId)) return { ok: false, texto: textos.SO_ILUMINACAO };
  const ligou = !maoEsqLigada(player);
  if (ligou) alternarMaoEsq(player);
  if (guardado && guardado.id === mao.typeId) {
    const cabe = Math.min(mao.amount, LIMITE - guardado.n);
    if (cabe <= 0) return { ok: false, texto: textos.CHEIA };
    gravarGuardado(player, { id: guardado.id, n: guardado.n + cabe });
    if (cabe >= mao.amount) {
      inv.setItem(casinha, undefined);
    } else {
      mao.amount -= cabe;
      inv.setItem(casinha, mao);
    }
    return { ok: true, texto: textos.GUARDOU(nomeDoItem(guardado.id), guardado.n + cabe, ligou) };
  }
  gravarGuardado(player, { id: mao.typeId, n: mao.amount });
  inv.setItem(casinha, guardado ? new ItemStack(guardado.id, guardado.n) : undefined);
  return { ok: true, texto: textos.GUARDOU(nomeDoItem(mao.typeId), mao.amount, ligou) };
}
