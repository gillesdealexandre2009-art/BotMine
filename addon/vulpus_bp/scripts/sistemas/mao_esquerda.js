// @ts-check
// Mão esquerda estilo Java (em testes): o jogador põe um item no espaço da mão esquerda do jogo e, ao clicar
// num bloco com a mão principal vazia (ou com picareta ou espada), o item da esquerda é colocado.
// Vale só para tochas, lanternas e blocos simples; fica desligado até cada pessoa ligar em Ajustes ou em /vulpus:maoesq.
// O jogo já cuida de pôr o item na mão esquerda em todas as plataformas (inventário, e a tecla de troca no PC).
// Este módulo é importado por último de propósito: se outro sistema (proteção de base, lobby, minigame...) já
// cancelou o clique, não colocamos nada.
import { BlockPermutation, BlockTypes, Direction, EquipmentSlot, GameMode, system, world } from "@minecraft/server";
import { registrarComando } from "../core/comandos.js";
import { alternarMaoEsq, mandarParaEsquerda, maoEsqLigada } from "../core/mao_esq.js";
import { ehStaff } from "../core/permissoes.js";
import { erro, ok, registrarErro, som } from "../core/util.js";
import * as textos from "../textos/mao_esquerda.js";
import { bloqueio } from "./cla_terreno.js";
import { dentro as noLobby } from "./lobby.js";
import { emMinigame } from "./mg_estado.js";

/** @typedef {import("@minecraft/server").Player} Player */
/** @typedef {import("@minecraft/server").Block} Block */
/** @typedef {import("@minecraft/server").Dimension} Dimension */
/** @typedef {import("@minecraft/server").Vector3} Vector3 */
/** @typedef {{ tipo: "tocha" | "lanterna" | "solido", id: string, base: BlockPermutation }} Colocavel */

const DIMENSOES = new Set(["minecraft:overworld", "minecraft:nether", "minecraft:the_end"]);
/** Mão principal que não faz nada ao clicar num bloco: vazia, picareta, espada. */
const MAO_LIVRE = /(?:^|_)(?:pickaxe|sword)$/;
/** Blocos que abrem ou mudam ao clicar: só colocamos neles com o jogador agachado. */
const INTERATIVOS =
  /(chest|barrel|shulker_box|furnace|smoker|crafting_table|anvil|enchanting_table|grindstone|loom|stonecutter|cartography_table|smithing_table|fletching_table|brewing_stand|hopper|dropper|dispenser|crafter|door|trapdoor|fence_gate|button|lever|bed$|sign|note_block|jukebox|cauldron|lectern|respawn_anchor|bell|composter|beacon|command_block|cake|flower_pot|decorated_pot|campfire|repeater|comparator|daylight_detector|frame|cake|lodestone|conduit)/;
/** Blocos simples (sem orientação nem função): a lista é de propósito curta. */
const SOLIDOS =
  /^minecraft:(?:stone|cobblestone|dirt|coarse_dirt|sand|red_sand|gravel|netherrack|obsidian|deepslate|cobbled_deepslate|tuff|andesite|diorite|granite|sandstone|red_sandstone|glass|clay|terracotta|glowstone|sea_lantern|hay_block|bookshelf|smooth_stone|blackstone|end_stone|prismarine|quartz_block|packed_ice|ice|snow|mud|mud_bricks|moss_block|bone_block|(?:copper|iron|gold|diamond|emerald|lapis|redstone|coal|netherite|amethyst|raw_iron|raw_gold|raw_copper)_block|[a-z_]+_(?:planks|wool|concrete|terracotta|stained_glass|bricks|ore))$/;
/** Plantas e neve fina: o bloco novo ocupa o lugar delas, como no jogo. */
const SUBSTITUIVEIS = new Set(["minecraft:short_grass", "minecraft:tall_grass", "minecraft:fern", "minecraft:snow_layer", "minecraft:deadbush"]);
const TICKS_RECARGA = 4;
/** 0 = ainda não sabemos como o estado da tocha de parede é escrito; 1 = nome do estado é o lado do apoio; 2 = invertido. */
const PROP_TOCHA = "vulpus:maoesq_tocha";
/** Lado em que fica o bloco de apoio, em relação à tocha, para cada face clicada. @type {Record<string, string>} */
const APOIO_DA_FACE = { [Direction.East]: "west", [Direction.West]: "east", [Direction.North]: "south", [Direction.South]: "north" };
/** @type {Record<string, string>} */
const OPOSTO = { west: "east", east: "west", north: "south", south: "north" };

/** @type {Map<string, number>} */
const ultimo = new Map();
/** @type {Map<string, Colocavel | null>} */
const cache = new Map();

/**
 * O que o item é para a mão esquerda (ou undefined se não for suportado).
 * @param {string} typeId
 * @returns {Colocavel | undefined}
 */
function classificar(typeId) {
  if (cache.has(typeId)) return cache.get(typeId) ?? undefined;
  /** @type {Colocavel | null} */
  let achado = null;
  try {
    if (BlockTypes.get(typeId)) {
      const base = BlockPermutation.resolve(typeId);
      const estados = base.getAllStates();
      if ("torch_facing_direction" in estados) achado = { tipo: "tocha", id: typeId, base };
      else if (typeId.endsWith("lantern") && "hanging" in estados) achado = { tipo: "lanterna", id: typeId, base };
      else if (SOLIDOS.test(typeId)) achado = { tipo: "solido", id: typeId, base };
    }
  } catch (e) {
    registrarErro(`Mão esquerda: ${typeId}`, e);
  }
  cache.set(typeId, achado);
  return achado ?? undefined;
}

/**
 * Bloco do outro lado da face clicada.
 * @param {Block} bloco
 * @param {Direction} face
 * @returns {Block | undefined}
 */
function vizinho(bloco, face) {
  switch (face) {
    case Direction.Up:
      return bloco.above();
    case Direction.Down:
      return bloco.below();
    case Direction.North:
      return bloco.north();
    case Direction.South:
      return bloco.south();
    case Direction.East:
      return bloco.east();
    default:
      return bloco.west();
  }
}

/**
 * O lugar aceita o bloco? Tocha e lanterna só entram no ar; blocos também podem trocar de lugar com plantas ou água.
 * @param {Block} alvo
 * @param {Colocavel["tipo"]} tipo
 */
function livre(alvo, tipo) {
  if (alvo.isAir || SUBSTITUIVEIS.has(alvo.typeId)) return true;
  return tipo === "solido" && alvo.isLiquid;
}

/** @param {Player} player @param {string} itemId */
function consumir(player, itemId) {
  if (!player.isValid || player.getGameMode() === GameMode.Creative) return;
  const equip = player.getComponent("minecraft:equippable");
  const atual = equip?.getEquipment(EquipmentSlot.Offhand);
  if (!equip || !atual || atual.typeId !== itemId) return;
  if (atual.amount > 1) {
    atual.amount -= 1;
    equip.setEquipment(EquipmentSlot.Offhand, atual);
  } else {
    equip.setEquipment(EquipmentSlot.Offhand, undefined);
  }
}

/** @param {Dimension} dimensao @param {Vector3} pos @param {string} id */
function tocarSom(dimensao, pos, id) {
  try {
    dimensao.playSound(id, { x: pos.x + 0.5, y: pos.y + 0.5, z: pos.z + 0.5 });
  } catch (e) {
    registrarErro("Mão esquerda (som)", e);
  }
}

/** Estado de parede/chão da tocha: nome do estado = lado do bloco de apoio (ou o oposto, se invertido).
 * @param {Direction} face @param {boolean} invertido */
function estadoTocha(face, invertido) {
  if (face === Direction.Up) return "top";
  const lado = APOIO_DA_FACE[face];
  if (!lado) return undefined;
  return invertido ? OPOSTO[lado] : lado;
}

/**
 * Põe a tocha. Se ainda não sabemos como o jogo escreve o estado da tocha de parede, tenta uma forma, espera 3 ticks
 * e, se a tocha caiu, tenta a outra (guardando a que funcionou). Item que cair no teste some.
 * @param {Player} player
 * @param {Dimension} dimensao
 * @param {Vector3} pos
 * @param {Colocavel} info
 * @param {Direction} face
 */
function colocarTocha(player, dimensao, pos, info, face) {
  if (face === Direction.Down) return;
  const salvo = Number(world.getDynamicProperty(PROP_TOCHA) ?? 0);
  /** @param {boolean} invertido */
  const por = (invertido) => {
    const alvo = dimensao.getBlock(pos);
    const estado = estadoTocha(face, invertido);
    if (!alvo || !estado) return false;
    alvo.setPermutation(BlockPermutation.resolve(info.id, { torch_facing_direction: estado }));
    return true;
  };
  if (face === Direction.Up || salvo !== 0) {
    if (por(salvo === 2)) {
      consumir(player, info.id);
      tocarSom(dimensao, pos, "dig.wood");
    }
    return;
  }
  /** @param {number} tentativa */
  const testar = (tentativa) => {
    if (tentativa > 1 || !por(tentativa === 1)) return;
    system.runTimeout(() => {
      const agora = dimensao.getBlock(pos);
      if (agora?.typeId === info.id) {
        world.setDynamicProperty(PROP_TOCHA, tentativa === 0 ? 1 : 2);
        consumir(player, info.id);
        tocarSom(dimensao, pos, "dig.wood");
        return;
      }
      for (const e of dimensao.getEntities({ type: "minecraft:item", location: pos, maxDistance: 2 })) {
        if (e.getComponent("minecraft:item")?.itemStack?.typeId === info.id) e.remove();
      }
      testar(tentativa + 1);
    }, 3);
  };
  testar(0);
}

/**
 * Tenta colocar o item da mão esquerda (roda fora do modo restrito).
 * @param {Player} player
 * @param {Dimension} dimensao
 * @param {Vector3} posApoio
 * @param {Direction} face
 * @param {string} itemId
 */
function colocar(player, dimensao, posApoio, face, itemId) {
  if (!player.isValid) return;
  const equip = player.getComponent("minecraft:equippable");
  const mao = equip?.getEquipment(EquipmentSlot.Offhand);
  if (!mao || mao.typeId !== itemId) return;
  const info = classificar(itemId);
  const apoio = dimensao.getBlock(posApoio);
  const alvo = apoio ? vizinho(apoio, face) : undefined;
  if (!info || !alvo || !livre(alvo, info.tipo)) return;
  const pos = alvo.location;
  if (pos.y < dimensao.heightRange.min || pos.y >= dimensao.heightRange.max) return;
  if ((!ehStaff(player) && noLobby(dimensao.id, pos)) || bloqueio(player, dimensao.id, pos, "construir")) {
    player.onScreenDisplay.setActionBar(textos.PROTEGIDO);
    return;
  }
  if (info.tipo === "solido") {
    if (dimensao.getEntitiesAtBlockLocation(pos).length > 0) return;
    alvo.setPermutation(info.base);
    consumir(player, itemId);
    tocarSom(dimensao, pos, "dig.stone");
  } else if (info.tipo === "lanterna") {
    if (face !== Direction.Up && face !== Direction.Down) return;
    alvo.setPermutation(BlockPermutation.resolve(itemId, { hanging: face === Direction.Down }));
    consumir(player, itemId);
    tocarSom(dimensao, pos, "dig.chain");
  } else {
    colocarTocha(player, dimensao, pos, info, face);
  }
}

world.beforeEvents.playerInteractWithBlock.subscribe((ev) => {
  try {
    if (ev.cancel || !ev.isFirstEvent) return;
    const { player, block, blockFace, itemStack } = ev;
    if (itemStack && !MAO_LIVRE.test(itemStack.typeId)) return;
    if (!maoEsqLigada(player) || !DIMENSOES.has(block.dimension.id)) return;
    const modo = player.getGameMode();
    if (modo !== GameMode.Survival && modo !== GameMode.Creative) return;
    const mao = player.getComponent("minecraft:equippable")?.getEquipment(EquipmentSlot.Offhand);
    if (!mao || !classificar(mao.typeId)) return;
    if (!player.isSneaking && INTERATIVOS.test(block.typeId)) return;
    if (emMinigame(player)) return;
    const agora = system.currentTick;
    if (agora - (ultimo.get(player.id) ?? -TICKS_RECARGA) < TICKS_RECARGA) {
      ev.cancel = true;
      return;
    }
    ultimo.set(player.id, agora);
    ev.cancel = true;
    const dimensao = block.dimension;
    const pos = block.location;
    const itemId = mao.typeId;
    system.run(() => {
      try {
        colocar(player, dimensao, pos, blockFace, itemId);
      } catch (e) {
        registrarErro("Mão esquerda (colocar)", e);
      }
    });
  } catch (e) {
    registrarErro("Mão esquerda (clique)", e);
  }
});

world.afterEvents.playerLeave.subscribe(({ playerId }) => ultimo.delete(playerId));

registrarComando({ nome: "maoesq", descricao: "Liga ou desliga a mão esquerda estilo Java (tochas, lanternas e blocos)" }, (p) => {
  const ligada = alternarMaoEsq(p);
  ok(p, textos.MUDOU(ligada));
  if (ligada) p.sendMessage(textos.COMO_USAR);
  som(p, "random.pop");
});

registrarComando({ nome: "esq", descricao: "Manda o item da sua mão para a mão esquerda" }, (p) => {
  if (emMinigame(p)) {
    erro(p, textos.NO_MINIGAME);
    return;
  }
  const { ok: certo, texto } = mandarParaEsquerda(p);
  if (certo) ok(p, texto);
  else erro(p, texto);
});
