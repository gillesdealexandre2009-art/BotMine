// @ts-check
// Mão esquerda estilo Java: o que cada jogador tem nela e o que pode ir para lá. O script não consegue pôr tocha no
// espaço da mão esquerda (o jogo recusa), mas o comando /replaceitem consegue, e assim o item aparece na mão do personagem.
// Fica no núcleo para o menu de Ajustes não importar o sistema (que precisa ser carregado por último, depois das proteções).
import { BlockPermutation, BlockTypes, EquipmentSlot } from "@minecraft/server";
import * as textos from "../textos/mao_esquerda.js";
import { dadosJogador, editarJogador } from "./db.js";
import { registrarErro } from "./util.js";

/** @typedef {import("@minecraft/server").Player} Player */
/** @typedef {import("@minecraft/server").ItemStack} ItemStack */
/** @typedef {{ tipo: "tocha" | "lanterna" | "luz", id: string, base: BlockPermutation }} Colocavel */
/** @typedef {{ id: string, n: number }} Guardado */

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

/** O que há no espaço da mão esquerda do jogo. @param {Player} player */
const naEsquerda = (player) => player.getComponent("minecraft:equippable")?.getEquipment(EquipmentSlot.Offhand);

/**
 * Grava (ou limpa, com n 0) o espaço da mão esquerda pelo comando e confere se o jogo aceitou.
 * @param {Player} player
 * @param {string} id
 * @param {number} n
 */
function gravarEsquerda(player, id, n) {
  try {
    player.runCommand(n > 0 ? `replaceitem entity @s slot.weapon.offhand 0 ${id} ${n}` : "replaceitem entity @s slot.weapon.offhand 0 air");
  } catch {
    return false;
  }
  const agora = naEsquerda(player);
  return n > 0 ? agora?.typeId === id && agora.amount === n : !agora;
}

/**
 * A pilha de iluminação na mão esquerda, se houver (outro item lá, como escudo, não conta).
 * @param {Player} player
 * @returns {Guardado | undefined}
 */
export function lerGuardado(player) {
  const item = naEsquerda(player);
  return item && classificar(item.typeId) ? { id: item.typeId, n: item.amount } : undefined;
}

/**
 * Tira um item da pilha da mão esquerda (depois de colocar um bloco). Devolve o que sobrou.
 * @param {Player} player
 * @param {string} id
 * @returns {Guardado | undefined}
 */
export function tirarUm(player, id) {
  const g = lerGuardado(player);
  if (!g || g.id !== id) return undefined;
  const sobra = g.n - 1;
  if (!gravarEsquerda(player, id, Math.max(0, sobra))) return g;
  return sobra > 0 ? { id, n: sobra } : undefined;
}

/**
 * /esq: manda a pilha da mão principal para a mão esquerda (o que estava lá vai para a mão principal) e liga a opção.
 * Com a mão vazia, traz de volta a pilha da esquerda. Só tochas, lanternas e blocos de iluminação.
 * @param {Player} player
 * @returns {{ ok: boolean, texto: string }}
 */
export function mandarParaEsquerda(player) {
  const inv = player.getComponent("minecraft:inventory")?.container;
  if (!inv) return { ok: false, texto: textos.SEM_ITEM };
  const casinha = player.selectedSlotIndex;
  const mao = inv.getItem(casinha);
  const previo = naEsquerda(player);
  if (!mao) {
    const g = lerGuardado(player);
    if (!previo || !g) return { ok: false, texto: textos.SEM_ITEM };
    if (!gravarEsquerda(player, g.id, 0)) return { ok: false, texto: textos.RECUSOU };
    inv.setItem(casinha, previo);
    return { ok: true, texto: textos.DEVOLVEU(nomeDoItem(g.id), g.n) };
  }
  if (!classificar(mao.typeId)) return { ok: false, texto: textos.SO_ILUMINACAO };
  const ligou = !maoEsqLigada(player);
  if (ligou) alternarMaoEsq(player);
  if (previo && previo.typeId === mao.typeId) {
    const cabe = Math.min(mao.amount, LIMITE - previo.amount);
    if (cabe <= 0) return { ok: false, texto: textos.CHEIA };
    if (!gravarEsquerda(player, previo.typeId, previo.amount + cabe)) return { ok: false, texto: textos.RECUSOU };
    if (cabe >= mao.amount) {
      inv.setItem(casinha, undefined);
    } else {
      mao.amount -= cabe;
      inv.setItem(casinha, mao);
    }
    return { ok: true, texto: textos.GUARDOU(nomeDoItem(mao.typeId), previo.amount + cabe, ligou) };
  }
  if (!gravarEsquerda(player, mao.typeId, mao.amount)) return { ok: false, texto: textos.RECUSOU };
  inv.setItem(casinha, previo);
  return { ok: true, texto: textos.GUARDOU(nomeDoItem(mao.typeId), mao.amount, ligou) };
}
