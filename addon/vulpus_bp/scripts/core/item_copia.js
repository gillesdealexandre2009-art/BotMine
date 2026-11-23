// @ts-check
// Cópia CONFERIDA de um item para outro tipo (forja do Dragão): preserva tudo o que a API deixa ler (durabilidade, encantamentos, nome, lore,
// travas, o que pode colocar/quebrar e as propriedades dinâmicas) e só devolve o item novo se a cópia bater com o original. Não mexe em inventário.
// LIMITAÇÃO: marcas de armadura (trim), custo de reparo da bigorna e outros dados que a API não lê não são copiados.
import { ItemLockMode, ItemStack } from "@minecraft/server";
import { PROP_DONO, prender } from "./item_dono.js";
import { registrarErro } from "./util.js";

/** @param {ItemStack} item @returns {[string, number][]} id sem prefixo e nível, em ordem */
export function encantosDe(item) {
  const lista = item.getComponent("enchantable")?.getEnchantments() ?? [];
  return lista.map((e) => /** @type {[string, number]} */ ([e.type.id.replace(/^minecraft:/, ""), e.level])).sort((a, b) => a[0].localeCompare(b[0]));
}

/** @param {ItemStack} item @returns {[string, string][]} propriedades dinâmicas em ordem (sem a do dono) */
export function propriedadesDe(item) {
  try {
    return item
      .getDynamicPropertyIds()
      .filter((id) => id !== PROP_DONO)
      .sort()
      .map((id) => /** @type {[string, string]} */ ([id, JSON.stringify(item.getDynamicProperty(id))]));
  } catch {
    return [];
  }
}

/** @param {ItemStack} item */
export const danoDe = (item) => item.getComponent("durability")?.damage;
/** @param {ItemStack} item */
export const maximoDe = (item) => item.getComponent("durability")?.maxDurability;
/** Usos que ainda restam, ou undefined se o item não gasta. @param {ItemStack} item */
export function restamDe(item) {
  const d = item.getComponent("durability");
  return d ? d.maxDurability - d.damage : undefined;
}

/** Tudo o que a troca precisa preservar, numa string comparável (se mudar entre a lista e a confirmação, a troca é recusada). @param {ItemStack} item */
export function assinaturaDe(item) {
  return JSON.stringify([
    item.typeId, item.amount, item.nameTag ?? "", item.getLore(), danoDe(item) ?? -1, encantosDe(item), item.lockMode, item.keepOnDeath,
    item.getCanPlaceOn(), item.getCanDestroy(), propriedadesDe(item), item.getDynamicProperty(PROP_DONO) ?? "",
  ]);
}

/**
 * @typedef {object} OpcoesCopia
 * @property {readonly string[]} lore  lore do item novo
 * @property {string} [donoId]  prende o item novo a esta pessoa
 * @property {boolean} [soltar]  tira o dono e as travas (ao desfazer a armadura)
 */

/**
 * Monta o item novo com as propriedades do original e CONFERE o resultado antes de devolver.
 * @param {ItemStack} original @param {string} destino @param {OpcoesCopia} opc
 * @returns {ItemStack | undefined} undefined se não deu para copiar tudo com segurança
 */
export function copiarConferido(original, destino, opc) {
  try {
    const novo = new ItemStack(destino, 1);
    if (original.nameTag) novo.nameTag = original.nameTag;
    novo.setLore([...opc.lore]);
    const lockEsperado = opc.donoId ? ItemLockMode.inventory : opc.soltar ? ItemLockMode.none : original.lockMode;
    const keepEsperado = opc.donoId ? true : opc.soltar ? false : original.keepOnDeath;
    novo.lockMode = lockEsperado;
    novo.keepOnDeath = keepEsperado;
    const colocar = original.getCanPlaceOn();
    if (colocar.length) novo.setCanPlaceOn(colocar);
    const quebrar = original.getCanDestroy();
    if (quebrar.length) novo.setCanDestroy(quebrar);
    for (const [id] of propriedadesDe(original)) {
      const valor = original.getDynamicProperty(id);
      if (valor !== undefined) novo.setDynamicProperty(id, valor);
    }
    if (opc.donoId) prender(novo, opc.donoId);
    const encantos = original.getComponent("enchantable")?.getEnchantments() ?? [];
    if (encantos.length) {
      const alvo = novo.getComponent("enchantable");
      if (!alvo) return undefined;
      alvo.addEnchantments(encantos);
    }
    const dOrig = original.getComponent("durability");
    const dNovo = novo.getComponent("durability");
    if (dOrig && dNovo && dOrig.maxDurability > 0) {
      dNovo.damage = dOrig.maxDurability === dNovo.maxDurability ? dOrig.damage : Math.round((dOrig.damage * dNovo.maxDurability) / dOrig.maxDurability);
    }
    // conferência: o que foi copiado precisa bater com o original
    const danoEsperado = dOrig && dNovo ? (dOrig.maxDurability === dNovo.maxDurability ? dOrig.damage : Math.round((dOrig.damage * dNovo.maxDurability) / dOrig.maxDurability)) : undefined;
    const igualEncantos = JSON.stringify(encantosDe(novo)) === JSON.stringify(encantosDe(original));
    const igualProp = JSON.stringify(propriedadesDe(novo)) === JSON.stringify(propriedadesDe(original));
    const igualDano = danoEsperado === undefined || danoDe(novo) === danoEsperado;
    const donoNovo = novo.getDynamicProperty(PROP_DONO);
    const igualDono = opc.donoId ? donoNovo === opc.donoId : donoNovo === undefined;
    const igualMeta =
      (novo.nameTag ?? "") === (original.nameTag ?? "") &&
      JSON.stringify(novo.getLore()) === JSON.stringify([...opc.lore]) &&
      novo.lockMode === lockEsperado &&
      novo.keepOnDeath === keepEsperado &&
      JSON.stringify(novo.getCanPlaceOn()) === JSON.stringify(original.getCanPlaceOn()) &&
      JSON.stringify(novo.getCanDestroy()) === JSON.stringify(original.getCanDestroy());
    return igualEncantos && igualProp && igualDano && igualDono && igualMeta && novo.amount === 1 ? novo : undefined;
  } catch (e) {
    registrarErro("Item: copiar conferido", e);
    return undefined;
  }
}
