// @ts-check
// Itens presos ao dono: a Armadura do Dragão e as Escamas do Dragão. O id de quem é o dono fica numa propriedade do próprio item.
// "Preso" quer dizer: trava de inventário (não solta, não vai para baú, shulker, leilão nem comunidade, que só aceitam item sem trava) e
// não se perde na morte. A varredura de sistemas/dragao_armadura.js impede quem não é o dono de vestir; a forja do Dragão cria e desfaz.
import { ItemLockMode } from "@minecraft/server";

/** @typedef {import("@minecraft/server").ItemStack} ItemStack */

/** Propriedade dinâmica do item com o id (player.id) do dono. */
export const PROP_DONO = "vulpus:dono";
export const PREFIXO_DRAGAO = "vulpus:dragao_";
export const PECAS_DRAGAO = Object.freeze(["helmet", "chestplate", "leggings", "boots"]);
export const ESCAMA = "vulpus:escama_dragao";
/** Tag permanente de quem já matou o Ender Dragon (sistemas/dragao_matador.js). Libera a Forja do Dragão e o andar 6 da masmorra. */
export const TAG_MATOU_DRAGAO = "vulpus:matou_dragao";

/** É uma peça da Armadura do Dragão? @param {ItemStack | undefined} item */
export const ehPecaDragao = (item) => !!item && item.typeId.startsWith(PREFIXO_DRAGAO) && PECAS_DRAGAO.includes(item.typeId.slice(PREFIXO_DRAGAO.length));

/** Id do dono gravado no item, ou undefined. @param {ItemStack} item @returns {string | undefined} */
export function donoDe(item) {
  try {
    const d = item.getDynamicProperty(PROP_DONO);
    return typeof d === "string" && d ? d : undefined;
  } catch {
    return undefined;
  }
}

/** Prende o item a uma pessoa (dono, trava de inventário, não perde na morte). @param {ItemStack} item @param {string} jogadorId */
export function prender(item, jogadorId) {
  item.setDynamicProperty(PROP_DONO, jogadorId);
  item.lockMode = ItemLockMode.inventory;
  item.keepOnDeath = true;
}

/** Tira o dono e as travas (usado só ao desfazer a armadura na forja). @param {ItemStack} item */
export function soltar(item) {
  item.setDynamicProperty(PROP_DONO, undefined);
  item.lockMode = ItemLockMode.none;
  item.keepOnDeath = false;
}
