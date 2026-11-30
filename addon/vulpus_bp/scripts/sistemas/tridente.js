// @ts-check
// TRIDENTES DOS TEMAS (Kitsune, Nove Caudas, Cristal, MikuDayo, Bocchi, Cavaleiro KNT): arremessáveis como o do jogo, com o desenho de cada tema voando.
//
// Como funciona: o item só carrega a mira (segurar o botão de usar, igual ao tridente do jogo: a pose de carregar é a da animação do attachable). Ao SOLTAR depois de
// pelo menos meio segundo, este script tira o tridente da mão e lança a entidade `vulpus:tridente_lancado` (projétil com o dano do tridente: 8) na direção do olhar.
// O item (com durabilidade, encantamentos, nome e lore) viaja guardado na própria entidade; quando ela acerta algo (ou passa de 8 s no ar, ou fica parada) o tridente
// VOLTA para o inventário de quem o jogou (como o Retorno do tridente do jogo), com 1 de durabilidade a menos. Sem espaço, cai aos pés da pessoa.
//
// Segurança do item: ele nunca some. Se a pessoa saiu do jogo, ou o mundo foi recarregado com o tridente no ar, ele cai no chão onde a entidade estava; ao ligar o
// servidor toda entidade que sobrou de antes é devolvida. No criativo nada é gasto nem devolvido (a entidade só some).
// Limitação: o tridente do jogo tem Retorno, Correnteza e Condutividade; aqui o "sempre volta" é de série e Correnteza/Condutividade não existem.
import { EnchantmentTypes, GameMode, ItemStack, system, world } from "@minecraft/server";
import { registrarErro, som } from "../core/util.js";

const ENTIDADE = "vulpus:tridente_lancado";
const TEMAS = ["kitsune", "caudas", "cristal", "mikudayo", "bocchi", "cavaleiro"];
/** Carga mínima (ticks) para arremessar: meio segundo, como o tridente do jogo. */
const CARGA_MIN = 10;
const VELOCIDADE = 2.5;
/** Tempo máximo no ar antes de voltar (ticks). */
const VOO_MAX = 20 * 8;
/** Espera (ticks) entre acertar e voltar. */
const ESPERA_VOLTAR = 12;
const CHAVE_ITEM = "vulpus:tridente_item";
const CHAVE_DONO = "vulpus:tridente_dono";
const CHAVE_NASCEU = "vulpus:tridente_nasceu";
const CHAVE_ACERTOU = "vulpus:tridente_acertou";
const ER = /^vulpus:(kitsune|caudas|cristal|mikudayo|bocchi|cavaleiro)_trident$/;

/** @param {string} typeId */
export const ehTridenteDeTema = (typeId) => ER.test(typeId);

/** @param {string} typeId @returns {number} índice do tema (a variante do modelo voando) ou -1 */
export const temaDoTridente = (typeId) => {
  const m = ER.exec(typeId);
  return m ? TEMAS.indexOf(m[1]) : -1;
};

/** @typedef {{ id: string, dano: number, nome: string, lore: string[], encantos: [string, number][], trava: string, mantem: boolean }} Guardado */

/**
 * Tudo o que precisa viajar com o tridente, para voltar igual.
 * @param {ItemStack} item @returns {Guardado}
 */
export function guardar(item) {
  return {
    id: item.typeId,
    dano: item.getComponent("durability")?.damage ?? 0,
    nome: item.nameTag ?? "",
    lore: item.getLore(),
    encantos: (item.getComponent("enchantable")?.getEnchantments() ?? []).map((e) => /** @type {[string, number]} */ ([e.type.id, e.level])),
    trava: String(item.lockMode),
    mantem: item.keepOnDeath,
  };
}

/**
 * Recria o tridente guardado, gastando 1 de durabilidade (o arremesso). Devolve undefined se ele quebrou.
 * @param {Guardado} g @returns {ItemStack | undefined}
 */
export function restaurar(g) {
  const item = new ItemStack(g.id, 1);
  const dur = item.getComponent("durability");
  if (dur) {
    const dano = g.dano + 1;
    if (dano >= dur.maxDurability) return undefined; // quebrou no arremesso
    dur.damage = dano;
  }
  if (g.nome) item.nameTag = g.nome;
  if (g.lore.length) item.setLore(g.lore);
  try {
    item.lockMode = /** @type {any} */ (g.trava);
  } catch {
    /* mantém o padrão */
  }
  item.keepOnDeath = g.mantem;
  const ench = item.getComponent("enchantable");
  if (ench) {
    for (const [id, nivel] of g.encantos) {
      try {
        const tipo = EnchantmentTypes.get(id);
        if (tipo) ench.addEnchantment({ type: tipo, level: nivel });
      } catch {
        /* encantamento que o item não aceita mais: deixa de fora */
      }
    }
  }
  return item;
}

/** @type {Map<string, number>} jogador -> tick em que começou a segurar o tridente */
const comecou = new Map();

world.afterEvents.itemStartUse.subscribe(({ source, itemStack }) => {
  if (itemStack && ehTridenteDeTema(itemStack.typeId)) comecou.set(source.id, system.currentTick);
});

world.afterEvents.itemReleaseUse.subscribe(({ source, itemStack }) => {
  try {
    if (!itemStack || !ehTridenteDeTema(itemStack.typeId)) return;
    const inicio = comecou.get(source.id);
    comecou.delete(source.id);
    if (inicio === undefined || system.currentTick - inicio < CARGA_MIN) return;
    arremessar(source, itemStack);
  } catch (e) {
    registrarErro("Tridente: arremessar", e);
  }
});

world.afterEvents.playerLeave.subscribe(({ playerId }) => comecou.delete(playerId));

/** @param {import("@minecraft/server").Player} player @param {ItemStack} usado */
function arremessar(player, usado) {
  const indice = temaDoTridente(usado.typeId);
  const inv = player.getComponent("inventory")?.container;
  if (indice < 0 || !inv) return;
  const slot = player.selectedSlotIndex;
  const naMao = inv.getItem(slot);
  if (!naMao || naMao.typeId !== usado.typeId) return; // trocou de item no meio: não arremessa
  const criativo = player.getGameMode() === GameMode.Creative;
  const guardado = guardar(naMao);
  const dir = player.getViewDirection();
  const cabeca = player.getHeadLocation();
  const pos = { x: cabeca.x + dir.x * 0.9, y: cabeca.y - 0.15 + dir.y * 0.9, z: cabeca.z + dir.z * 0.9 };
  const ent = player.dimension.spawnEntity(/** @type {any} */ (`${ENTIDADE}<vulpus:tema_${indice}>`), pos);
  const proj = ent.getComponent("minecraft:projectile");
  if (!proj) {
    ent.remove();
    return;
  }
  proj.owner = player;
  ent.setDynamicProperty(CHAVE_NASCEU, system.currentTick);
  ent.setDynamicProperty(CHAVE_DONO, player.id);
  if (!criativo) {
    ent.setDynamicProperty(CHAVE_ITEM, JSON.stringify(guardado));
    inv.setItem(slot, undefined); // um único setItem: o tridente passa da mão para a entidade
  }
  proj.shoot({ x: dir.x * VELOCIDADE, y: dir.y * VELOCIDADE, z: dir.z * VELOCIDADE });
  som(player, "item.trident.throw", { volume: 1 });
}

/**
 * Devolve o tridente de uma entidade lançada (e remove a entidade). Sem dono online, o item cai onde ela estava.
 * @param {import("@minecraft/server").Entity} ent
 */
export function devolver(ent) {
  try {
    if (!ent.isValid) return;
    const bruto = ent.getDynamicProperty(CHAVE_ITEM);
    const donoId = ent.getDynamicProperty(CHAVE_DONO);
    const dim = ent.dimension;
    const loc = ent.location;
    ent.remove();
    if (typeof bruto !== "string") return; // criativo: nada a devolver
    /** @type {Guardado} */
    const guardado = JSON.parse(bruto);
    const item = restaurar(guardado);
    const dono = typeof donoId === "string" ? world.getAllPlayers().find((p) => p.id === donoId && p.isValid) : undefined;
    if (!item) {
      if (dono) som(dono, "random.break", { volume: 0.8 });
      return;
    }
    const sobra = dono?.getComponent("inventory")?.container?.addItem(item);
    if (dono && !sobra) {
      som(dono, "item.trident.return", { volume: 1 });
      return;
    }
    dim.spawnItem(sobra ?? item, dono && dono.isValid ? dono.location : loc);
  } catch (e) {
    registrarErro("Tridente: devolver", e);
  }
}

/** @param {import("@minecraft/server").Entity} proj */
function agendarVolta(proj) {
  if (proj.typeId !== ENTIDADE || proj.getDynamicProperty(CHAVE_ACERTOU) !== undefined) return;
  proj.setDynamicProperty(CHAVE_ACERTOU, system.currentTick);
  system.runTimeout(() => devolver(proj), ESPERA_VOLTAR);
}

world.afterEvents.projectileHitEntity.subscribe(({ projectile }) => agendarVolta(projectile));
world.afterEvents.projectileHitBlock.subscribe(({ projectile }) => agendarVolta(projectile));

const DIMENSOES = ["overworld", "nether", "the_end"];

/** Rede de segurança: o que passou do tempo no ar (ou ficou parado sem avisar o acerto) volta mesmo assim. */
system.runInterval(() => {
  for (const nome of DIMENSOES) {
    try {
      for (const ent of world.getDimension(nome).getEntities({ type: ENTIDADE })) {
        const nasceu = ent.getDynamicProperty(CHAVE_NASCEU);
        if (typeof nasceu !== "number" || system.currentTick - nasceu > VOO_MAX) devolver(ent);
      }
    } catch (e) {
      registrarErro("Tridente: vigia", e);
    }
  }
}, 10);

// ao ligar o servidor: tudo o que estava no ar quando ele parou volta (o item nunca se perde)
system.runTimeout(() => {
  for (const nome of DIMENSOES) {
    try {
      for (const ent of world.getDimension(nome).getEntities({ type: ENTIDADE })) devolver(ent);
    } catch (e) {
      registrarErro("Tridente: recuperação no início", e);
    }
  }
}, 60);
