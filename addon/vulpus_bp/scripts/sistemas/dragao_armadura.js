// @ts-check
// A ARMADURA DO DRAGÃO É DE QUEM A FORJOU. A forja grava o dono no item (core/item_dono.js) e trava o item no inventário (não solta, não vai
// para baú, shulker, leilão nem comunidade, que só aceitam item sem trava) e o item não se perde na morte. Esta varredura cobre o resto:
//  * peça VESTIDA por quem não é o dono: sai do corpo e volta para o inventário (sem espaço, cai no chão), com um aviso;
//  * peça sem dono (entregue pela equipe com /give): fica presa a quem a segura primeiro;
//  * peça ou escama sem a trava (alguém tirou): a trava volta.
// A peça de outro dono que ficou no inventário de alguém não faz nada; o jeito de tirá-la do caminho é DESFAZER na Forja do Dragão (vira
// Netherite comum, mantendo os encantamentos; veja sistemas/forja_dragao.js).
import { EquipmentSlot, ItemLockMode, Player, system } from "@minecraft/server";
import { ESCAMA, donoDe, ehPecaDragao, prender } from "../core/item_dono.js";
import { online } from "../core/jogadores.js";
import { msg, registrarErro } from "../core/util.js";

/** @typedef {import("@minecraft/server").ItemStack} ItemStack */

const PASSO_VESTIDAS = 10;
const PASSO_INVENTARIO = 40;
/** Mesmo aviso para a mesma pessoa só a cada tanto (ticks). */
const AVISO_A_CADA = 20 * 60;
/** @type {Map<string, number>} */
const avisados = new Map();

const SLOTS = /** @type {const} */ ([EquipmentSlot.Head, EquipmentSlot.Chest, EquipmentSlot.Legs, EquipmentSlot.Feet]);

/** @param {Player} p @param {string} chave @param {string} texto */
function avisar(p, chave, texto) {
  const k = `${p.id}:${chave}`;
  const agora = system.currentTick;
  if (agora - (avisados.get(k) ?? -1e9) < AVISO_A_CADA) return;
  avisados.set(k, agora);
  msg(p, texto);
}

/** @param {ItemStack} item */
const comTrava = (item) => item.lockMode === ItemLockMode.inventory && item.keepOnDeath;

/** Peças vestidas: só do dono. @param {Player} p */
export function varrerVestidas(p) {
  const eq = p.getComponent("equippable");
  if (!eq) return;
  for (const slot of SLOTS) {
    const it = eq.getEquipment(slot);
    if (!it || !ehPecaDragao(it)) continue;
    const dono = donoDe(it);
    if (dono === undefined) {
      prender(it, p.id); // sem dono (entregue pela equipe): fica de quem vestiu
      eq.setEquipment(slot, it);
    } else if (dono !== p.id) {
      eq.setEquipment(slot, undefined);
      const container = p.getComponent("inventory")?.container;
      const sobra = container?.addItem(it);
      if (!container || sobra) {
        p.dimension.spawnItem(sobra ?? it, p.location);
        avisar(p, "caiu", "§cEssa peça do Dragão não é sua e não coube no inventário: caiu no chão.");
      } else avisar(p, "vestir", "§cEssa peça do Dragão pertence a outra pessoa: você não consegue vestir. Dá para desfazê-la na Forja do Dragão.");
    } else if (!comTrava(it)) {
      prender(it, p.id);
      eq.setEquipment(slot, it);
    }
  }
}

/** Inventário: adota peça sem dono e devolve a trava de peça e escama. @param {Player} p */
export function varrerInventario(p) {
  const container = p.getComponent("inventory")?.container;
  if (!container) return;
  for (let i = 0; i < container.size; i++) {
    const it = container.getItem(i);
    if (!it) continue;
    if (ehPecaDragao(it)) {
      const dono = donoDe(it);
      if (dono === undefined) {
        prender(it, p.id);
        container.setItem(i, it);
      } else if (dono === p.id && !comTrava(it)) {
        prender(it, p.id);
        container.setItem(i, it);
      } else if (dono !== p.id) {
        avisar(p, "alheia", "§7Você carrega uma peça do Dragão de outra pessoa: não dá para vestir. Na Forja do Dragão você pode desfazê-la (vira Netherite comum).");
      }
    } else if (it.typeId === ESCAMA && !comTrava(it)) {
      it.lockMode = ItemLockMode.inventory;
      it.keepOnDeath = true;
      container.setItem(i, it);
    }
  }
}

system.runInterval(() => {
  try {
    for (const p of online()) varrerVestidas(p);
  } catch (e) {
    registrarErro("Armadura do Dragão: vestidas", e);
  }
}, PASSO_VESTIDAS);

system.runInterval(() => {
  try {
    for (const p of online()) varrerInventario(p);
  } catch (e) {
    registrarErro("Armadura do Dragão: inventário", e);
  }
}, PASSO_INVENTARIO);

