// @ts-check
// Armazém do item de uma moldura: onde o item de verdade fica guardado e como ele é mostrado. Módulo pequeno, só com primitivas, para que
// sistemas/molduras.js nunca fale direto com o equipamento da entidade.
//
// POR QUÊ (evidência no BDS 1.26.60.6, ver addon/docs/MOLDURAS.md): para entidades custom, getComponent("minecraft:equippable") devolve
// undefined (só existe para jogadores). Por isso o código antigo, que usava `?.setEquipment(...)`, não gravava nada e engolia a falha: o item
// saía da mão e sumia. Aqui:
//   • a VERDADE é o contêiner "minecraft:inventory" da entidade (1 slot): setItem/getItem guardam o ItemStack exato (tipo, nome, lore,
//     encantos, durabilidade e propriedades dinâmicas);
//   • a EXIBIÇÃO é o item na mão da entidade, colocado por comando (replaceitem ... slot.weapon.mainhand): o cliente desenha o item de
//     quem tem item na mão (a geometria tem rightItem).
// gravarItem só dá ok depois de conferir os DOIS (leitura de volta completa do contêiner e a exibição por testfor hasitem). Em QUALQUER falha ele
// limpa o contêiner e a exibição e devolve ok=false: quem chamou mantém o item (não o tira da mão do jogador).
//
// Sem import em tempo de execução de @minecraft/server (só tipos): dá para importar este arquivo num script de diagnóstico dentro do BDS.
import { gravouIgual } from "./moldura_regras.js";

/** @typedef {import("@minecraft/server").Entity} Entity */
/** @typedef {import("@minecraft/server").ItemStack} ItemStack */
/** @typedef {import("./moldura_regras.js").Assinatura} Assinatura */

export const SLOT_COMANDO = "slot.weapon.mainhand";
const ID_VALIDO = /^[a-z0-9_.-]+:[a-z0-9_./-]+$/i;

/**
 * Assinatura completa do item: tipo, quantidade, nome, lore, dano, encantos e propriedades dinâmicas (chave=valor), quando legíveis.
 * @param {ItemStack} item
 * @returns {Assinatura}
 */
export function assinaturaCompleta(item) {
  /** @type {string[]} */
  let lore = [];
  let dano = 0;
  /** @type {[string, number][]} */
  let ench = [];
  /** @type {string[]} */
  let props = [];
  try {
    lore = item.getLore();
  } catch {
    /* sem lore */
  }
  try {
    dano = item.getComponent("minecraft:durability")?.damage ?? 0;
  } catch {
    /* sem durabilidade */
  }
  try {
    ench = (item.getComponent("minecraft:enchantable")?.getEnchantments() ?? []).map((e) => /** @type {[string, number]} */ ([e.type.id, e.level]));
  } catch {
    /* sem encantamentos */
  }
  try {
    props = item.getDynamicPropertyIds().map((id) => `${id}=${JSON.stringify(item.getDynamicProperty(id))}`);
  } catch {
    /* propriedades dinâmicas ilegíveis */
  }
  return { id: item.typeId, qtd: item.amount, nome: item.nameTag ?? "", lore, dano, ench, props };
}

/** O contêiner de 1 slot da entidade (undefined se a entidade não tem). @param {Entity} ex */
function conteinerDe(ex) {
  try {
    return ex.getComponent("minecraft:inventory")?.container;
  } catch {
    return undefined;
  }
}

/**
 * O item guardado (cópia EXATA, com todos os dados) ou null se vazio/inválido.
 * @param {Entity} ex
 * @returns {ItemStack | null}
 */
export function lerItem(ex) {
  try {
    if (!ex || !ex.isValid) return null;
    const item = conteinerDe(ex)?.getItem(0);
    return item ? item.clone() : null;
  } catch {
    return null;
  }
}

/**
 * O item aparece na mão da entidade? (testfor hasitem: é o que o cliente desenha)
 * @param {Entity} ex @param {string} typeId
 */
export function exibicaoConfere(ex, typeId) {
  try {
    if (!ID_VALIDO.test(typeId)) return false;
    return ex.runCommand(`testfor @s[hasitem={item=${typeId},location=${SLOT_COMANDO}}]`).successCount >= 1;
  } catch {
    return false;
  }
}

/** @param {Entity} ex @param {string} typeId @returns {boolean} se o comando foi aceito */
function mostrar(ex, typeId) {
  try {
    if (!ID_VALIDO.test(typeId)) return false;
    return ex.runCommand(`replaceitem entity @s ${SLOT_COMANDO} 0 ${typeId} 1`).successCount >= 1;
  } catch {
    return false;
  }
}

/** @param {Entity} ex @returns {boolean} se o comando foi aceito */
function apagarExibicao(ex) {
  try {
    return ex.runCommand(`replaceitem entity @s ${SLOT_COMANDO} 0 air`).successCount >= 1;
  } catch {
    return false;
  }
}

/**
 * Esvazia o contêiner e a exibição. Devolve true só se os dois ficaram vazios.
 * @param {Entity} ex
 */
export function limparItem(ex) {
  let conteinerVazio = false;
  try {
    const c = conteinerDe(ex);
    if (c) {
      c.setItem(0, undefined);
      conteinerVazio = !c.getItem(0);
    }
  } catch {
    conteinerVazio = false;
  }
  const exibicaoLimpa = apagarExibicao(ex);
  return conteinerVazio && exibicaoLimpa;
}

/**
 * Guarda o item (amount 1) no contêiner, mostra na mão da entidade e CONFERE os dois. Qualquer falha limpa tudo e devolve ok=false
 * (nunca lança). O item que estava antes (se havia) some desta entidade: quem chama o leu antes com lerItem e o recoloca se precisar.
 * @param {Entity} ex @param {ItemStack} item
 * @returns {{ ok: true } | { ok: false, motivo: string }}
 */
export function gravarItem(ex, item) {
  /** @param {string} motivo */
  const falha = (motivo) => {
    limparItem(ex);
    return /** @type {{ ok: false, motivo: string }} */ ({ ok: false, motivo });
  };
  try {
    if (!ex || !ex.isValid) return { ok: false, motivo: "entidade_invalida" };
    const c = conteinerDe(ex);
    if (!c) return falha("sem_conteiner");
    if (!item || typeof item.typeId !== "string" || !ID_VALIDO.test(item.typeId)) return falha("item_invalido");
    const um = item.clone();
    um.amount = 1;
    const esperada = assinaturaCompleta(um);
    c.setItem(0, undefined); // esvazia antes: uma gravação que falhou aparece como vazio, não como "o item antigo"
    c.setItem(0, um);
    const lido = c.getItem(0);
    if (!lido || !gravouIgual(esperada, assinaturaCompleta(lido))) return falha("leitura_diferente");
    if (!mostrar(ex, um.typeId)) return falha("exibicao_recusada");
    if (!exibicaoConfere(ex, um.typeId)) return falha("exibicao_nao_confere");
    return { ok: true };
  } catch (e) {
    return falha(`erro: ${e}`);
  }
}
