// @ts-check
// EQUIPAMENTO EXCLUSIVO: a coleção Kitsune (e o upgrade Nove Caudas) é só de quem tem o selo Kitsune; as armaduras e armas de Booster (Cristal, MikuDayo, Bocchi,
// Cavaleiro KNT) são só de quem é Booster. Quem tem uma peça dessas SEM ter o direito (nunca teve, ou o selo/boost venceu, ou ganhou de outra pessoa) a vê voltar a ser
// NETHERITE, no mesmo lugar, com a mesma durabilidade, os mesmos encantamentos, o mesmo nome e a lore que a própria pessoa tenha escrito.
//
// Onde confere (tudo do jogador ONLINE): a mochila e a barra, a armadura vestida (cabeça, peito, pernas, pés) e a mão esquerda. A mão principal já está na barra.
//  * a cada 1 s (varredura) e no momento em que um item entra no inventário (evento);
//  * só converte se a pessoa continuar sem o direito por pelo menos 1 s (20 ticks) depois da primeira vez que a viu assim (evita trocar a peça por causa de um
//    instante em que o selo ou a tag ainda não carregou);
//  * a conversão é montada e CONFERIDA em memória (durabilidade e encantamentos) antes de trocar; se não for possível copiar tudo com segurança, a peça NÃO é mexida
//    (nunca some nem fica pela metade) e o problema vai para o log do servidor;
//  * é um único setItem no mesmo slot: nunca existem a peça exclusiva e a Netherite ao mesmo tempo.
// Exceção: o Dono. A Forja também recusa a troca para quem não tem o direito (forja_kitsune.js), para ninguém gastar uma Netherite à toa.
// NÃO alcança: baús, barris, shulkers, baú do Fim, itens no chão e quem está offline; assim que a peça cair no inventário de quem não pode, volta a ser Netherite.
import { EquipmentSlot, ItemStack, Player, system, world } from "@minecraft/server";
import { TAG_BOOSTER } from "../config.js";
import { ehDono } from "../core/dono.js";
import { erro, registrarErro, som } from "../core/util.js";
import * as textos from "../textos/equip_exclusivo.js";
import { infoDoItem, loreAposConverter, netheriteDe, podeTer } from "./equip_exclusivo_regras.js";
import { temSelo } from "./kitsune.js";

/** Há quantos ticks a pessoa precisa estar sem o direito (desde a primeira vez que foi vista assim) antes de converter. */
const GRACA_TICKS = 20;
/** De quanto em quanto tempo (ticks) a varredura roda. */
const PASSO = 20;
const SLOTS_VESTIDOS = [EquipmentSlot.Head, EquipmentSlot.Chest, EquipmentSlot.Legs, EquipmentSlot.Feet, EquipmentSlot.Offhand];

/** @type {Map<string, number>} chave (jogador, lugar, item) -> tick em que foi vista sem o direito pela primeira vez */
const pendentes = new Map();
/** @type {Map<string, number>} chave -> tick da última tentativa que falhou: não tenta de novo na hora (poupa CPU) nem repete o mesmo aviso no log */
const falhasVistas = new Map();
/** Motivo da última falha de cópia (vai junto do aviso no log). */
let ultimoErro = "";
/** Espera (ticks) antes de tentar de novo uma peça que não deu para converter. */
const ESPERA_APOS_FALHA = 20 * 30;
/** Ticks entre dois avisos iguais no log. */
const ESPERA_AVISO = 20 * 60 * 5;

/** @param {ItemStack} item @returns {[string, number][]} */
function encantosDe(item) {
  const lista = item.getComponent("enchantable")?.getEnchantments() ?? [];
  return lista.map((e) => /** @type {[string, number]} */ ([e.type.id.replace(/^minecraft:/, ""), e.level])).sort((a, b) => a[0].localeCompare(b[0]));
}

/** @param {ItemStack} item @returns {string[]} */
function idsDePropriedades(item) {
  try {
    return item.getDynamicPropertyIds().sort();
  } catch {
    return [];
  }
}

/**
 * A peça exclusiva vira a Netherite equivalente, copiando durabilidade, encantamentos, nome, lore própria, travas e propriedades. CONFERE antes de devolver.
 * @param {ItemStack} original
 * @returns {ItemStack | undefined} undefined se não deu para copiar tudo com segurança
 */
export function montarNetherite(original) {
  try {
    const destino = netheriteDe(original.typeId);
    if (!destino) return undefined;
    const novo = new ItemStack(destino, original.amount);
    if (original.nameTag) novo.nameTag = original.nameTag;
    const lore = loreAposConverter(original.getLore());
    if (lore.length) novo.setLore(lore);
    novo.lockMode = original.lockMode;
    novo.keepOnDeath = original.keepOnDeath;
    const colocar = original.getCanPlaceOn();
    if (colocar.length) novo.setCanPlaceOn(colocar);
    const quebrar = original.getCanDestroy();
    if (quebrar.length) novo.setCanDestroy(quebrar);
    for (const id of idsDePropriedades(original)) {
      const valor = original.getDynamicProperty(id);
      if (valor !== undefined) novo.setDynamicProperty(id, valor);
    }
    const encantos = original.getComponent("enchantable")?.getEnchantments() ?? [];
    if (encantos.length) {
      const alvo = novo.getComponent("enchantable");
      if (!alvo) return undefined;
      alvo.addEnchantments(encantos);
    }
    const dOrig = original.getComponent("durability");
    const dNovo = novo.getComponent("durability");
    let danoEsperado;
    if (dOrig && dNovo && dOrig.maxDurability > 0) {
      // máximos iguais: copia o dano; se um dia diferirem, mantém a MESMA fração de desgaste
      danoEsperado = dOrig.maxDurability === dNovo.maxDurability ? dOrig.damage : Math.round((dOrig.damage * dNovo.maxDurability) / dOrig.maxDurability);
      dNovo.damage = danoEsperado;
    }
    // conferência: o que foi copiado precisa bater com o original
    const igualEncantos = JSON.stringify(encantosDe(novo)) === JSON.stringify(encantosDe(original));
    const igualDano = danoEsperado === undefined || novo.getComponent("durability")?.damage === danoEsperado;
    const igualProp = JSON.stringify(idsDePropriedades(novo)) === JSON.stringify(idsDePropriedades(original));
    const igualMeta =
      (novo.nameTag ?? "") === (original.nameTag ?? "") &&
      novo.lockMode === original.lockMode &&
      novo.keepOnDeath === original.keepOnDeath &&
      JSON.stringify(novo.getLore()) === JSON.stringify(lore) &&
      novo.amount === original.amount;
    return igualEncantos && igualDano && igualProp && igualMeta ? novo : undefined;
  } catch (e) {
    ultimoErro = String(e); // quem chama decide se avisa (com espera), para um item impossível não encher o log a cada segundo
    return undefined;
  }
}

/** @param {Player} player */
function quemE(player) {
  return { selo: temSelo(player), booster: player.hasTag(TAG_BOOSTER), dono: ehDono(player) };
}

/**
 * Confere uma pessoa e converte o que ela não pode ter. Devolve quantas peças converteu.
 * @param {Player} player
 * @returns {number}
 */
export function varrer(player) {
  if (!player.isValid) return 0;
  const quem = quemE(player);
  if (quem.dono || (quem.selo && quem.booster)) {
    for (const k of [...pendentes.keys()]) if (k.startsWith(`${player.id}|`)) pendentes.delete(k);
    return 0;
  }
  /** @type {Set<string>} */
  const vistos = new Set();
  /** @type {{ kitsune: number, booster: number }} */
  const convertidas = { kitsune: 0, booster: 0 };
  /** @type {string[]} */
  const detalhe = [];

  /**
   * @param {ItemStack | undefined} item @param {string} lugar @param {(novo: ItemStack) => void} trocar
   */
  const conferir = (item, lugar, trocar) => {
    if (!item) return;
    const info = infoDoItem(item.typeId);
    if (!info || podeTer(info.familia, quem)) return;
    const chave = `${player.id}|${lugar}|${item.typeId}`;
    vistos.add(chave);
    const agora = system.currentTick;
    const desde = pendentes.get(chave) ?? agora;
    pendentes.set(chave, desde);
    if (agora - desde < GRACA_TICKS) return;
    const ultima = falhasVistas.get(chave);
    if (ultima !== undefined && agora - ultima < ESPERA_APOS_FALHA) return;
    const novo = montarNetherite(item);
    if (!novo) {
      const ultimoAviso = falhasVistas.get(`${chave}|aviso`) ?? -1e9;
      falhasVistas.set(chave, agora);
      if (agora - ultimoAviso > ESPERA_AVISO) {
        falhasVistas.set(`${chave}|aviso`, agora);
        console.warn(`[Vulpus] Equipamento exclusivo: não consegui converter ${item.typeId} de ${player.name} (${lugar}) com segurança; a peça ficou como está. Motivo: ${ultimoErro || "a cópia não bateu com o original"}`);
      }
      return;
    }
    falhasVistas.delete(chave);
    falhasVistas.delete(`${chave}|aviso`);
    trocar(novo);
    pendentes.delete(chave);
    vistos.delete(chave);
    convertidas[info.familia] += item.amount;
    detalhe.push(`${item.typeId}x${item.amount}@${lugar}`);
  };

  try {
    const inv = player.getComponent("inventory")?.container;
    if (inv?.isValid) {
      for (let slot = 0; slot < inv.size; slot++) conferir(inv.getItem(slot), `i${slot}`, (novo) => inv.setItem(slot, novo));
    }
    const equip = player.getComponent("equippable");
    if (equip) {
      for (const slot of SLOTS_VESTIDOS) conferir(equip.getEquipment(slot), `e${slot}`, (novo) => equip.setEquipment(slot, novo));
    }
  } catch (e) {
    registrarErro("Equipamento exclusivo: varrer", e);
  }
  for (const k of [...pendentes.keys()]) if (k.startsWith(`${player.id}|`) && !vistos.has(k)) pendentes.delete(k); // o que saiu do inventário (ou virou outra coisa) para de contar

  const total = convertidas.kitsune + convertidas.booster;
  if (total > 0) {
    console.warn(`[Vulpus] Equipamento exclusivo: ${player.name} sem direito (selo Kitsune: ${quem.selo ? "sim" : "não"}, Booster: ${quem.booster ? "sim" : "não"}); voltou a Netherite: ${detalhe.join(", ")}`);
    if (convertidas.kitsune > 0) erro(player, textos.VOLTOU_NETHERITE(convertidas.kitsune, "kitsune"));
    if (convertidas.booster > 0) erro(player, textos.VOLTOU_NETHERITE(convertidas.booster, "booster"));
    som(player, "random.break", { volume: 0.8 });
  }
  return total;
}

// o item acabou de entrar no inventário de alguém (compra, troca, baú, chão...): confere logo
world.afterEvents.playerInventoryItemChange.subscribe(({ player, itemStack }) => {
  try {
    if (itemStack && infoDoItem(itemStack.typeId)) varrer(player);
  } catch (e) {
    registrarErro("Equipamento exclusivo: evento", e);
  }
});

// rede de segurança: roupa vestida, mão esquerda e selo/boost que venceu com a peça já no corpo
system.runInterval(() => {
  for (const player of world.getAllPlayers()) {
    try {
      varrer(player);
    } catch (e) {
      registrarErro("Equipamento exclusivo: varredura", e);
    }
  }
}, PASSO);

world.afterEvents.playerLeave.subscribe(({ playerId }) => {
  for (const k of [...pendentes.keys()]) if (k.startsWith(`${playerId}|`)) pendentes.delete(k);
});
