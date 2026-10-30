// @ts-check
// Luz na mão (em testes): quem tem a opção da mão esquerda ligada e segura (na mão direita ou na esquerda) tocha, lanterna
// ou bloco de iluminação ilumina em volta, como no Java com mods. A luz é um bloco invisível de luz posto SÓ onde há ar (nunca
// troca um bloco de verdade) na altura da cabeça. Sai quando a pessoa larga o item, anda, sai do jogo ou morre. As posições
// ficam guardadas no mundo: se o jogo cair, a limpeza roda na próxima abertura.
import { EquipmentSlot, system, world } from "@minecraft/server";
import { classificar, maoEsqLigada } from "../core/mao_esq.js";
import { registrarErro } from "../core/util.js";
import { emMinigame } from "./mg_estado.js";

/** @typedef {import("@minecraft/server").Player} Player */
/** @typedef {{ d: string, x: number, y: number, z: number }} Posicao */

const DIMENSOES = new Set(["minecraft:overworld", "minecraft:nether", "minecraft:the_end"]);
const PROP_LISTA = "vulpus:luz_mao";
const TICKS = 5;
const TICKS_LIMPEZA = 100;
const PREFIXO = "minecraft:light_block";
/** Nível de luz de cada item (o jogo dá 14 à tocha, 10 à da alma, 7 à de redstone); o resto vale 12. @type {Record<string, number>} */
const NIVEL = {
  "minecraft:torch": 14,
  "minecraft:soul_torch": 10,
  "minecraft:redstone_torch": 7,
  "minecraft:lantern": 15,
  "minecraft:soul_lantern": 10,
  "minecraft:glowstone": 15,
  "minecraft:sea_lantern": 15,
  "minecraft:shroomlight": 15,
  "minecraft:ochre_froglight": 15,
  "minecraft:verdant_froglight": 15,
  "minecraft:pearlescent_froglight": 15,
};

/** Luz de cada jogador agora. @type {Map<string, Posicao>} */
const ativas = new Map();
/** Luzes de quem saiu ou de antes de um reinício, ainda por tirar (o bloco pode estar num trecho descarregado). @type {Posicao[]} */
let pendentes = [];

function salvar() {
  try {
    world.setDynamicProperty(PROP_LISTA, JSON.stringify([...ativas.values(), ...pendentes]));
  } catch (e) {
    registrarErro("Luz na mão (salvar)", e);
  }
}

/** @returns {Posicao[]} */
function lerSalvas() {
  try {
    const texto = world.getDynamicProperty(PROP_LISTA);
    const lista = typeof texto === "string" ? JSON.parse(texto) : [];
    return Array.isArray(lista) ? lista.filter((p) => typeof p?.d === "string" && Number.isFinite(p.x) && Number.isFinite(p.y) && Number.isFinite(p.z)) : [];
  } catch {
    return [];
  }
}

/**
 * Tira o bloco de luz dali. Devolve false se o lugar não está carregado (tenta de novo depois).
 * Só mexe se o bloco for mesmo de luz: nunca apaga um bloco de verdade.
 * @param {Posicao} p
 */
function tirar(p) {
  try {
    const bloco = world.getDimension(p.d).getBlock({ x: p.x, y: p.y, z: p.z });
    if (!bloco) return false;
    if (bloco.typeId.startsWith(PREFIXO)) bloco.setType("minecraft:air");
    return true;
  } catch {
    return false;
  }
}

/** @param {string} playerId */
function apagar(playerId) {
  const p = ativas.get(playerId);
  if (!p) return;
  ativas.delete(playerId);
  if (!tirar(p)) pendentes.push(p);
  salvar();
}

/**
 * Maior nível de luz entre as duas mãos (0 se nenhuma segura item de iluminação).
 * @param {Player} player
 */
function nivelDasMaos(player) {
  const equip = player.getComponent("minecraft:equippable");
  let nivel = 0;
  for (const slot of [EquipmentSlot.Mainhand, EquipmentSlot.Offhand]) {
    const id = equip?.getEquipment(slot)?.typeId;
    if (id && classificar(id)) nivel = Math.max(nivel, NIVEL[id] ?? 12);
  }
  return nivel;
}

/** A pessoa pode ter luz agora? @param {Player} player */
function podeTer(player) {
  if (!player.isValid || !maoEsqLigada(player) || !DIMENSOES.has(player.dimension.id)) return false;
  if (String(player.getGameMode()) === "Spectator" || emMinigame(player)) return false;
  return (player.getComponent("minecraft:health")?.currentValue ?? 1) > 0;
}

/** @param {Player} player */
function atualizar(player) {
  const nivel = podeTer(player) ? nivelDasMaos(player) : 0;
  if (nivel === 0) {
    apagar(player.id);
    return;
  }
  const dimensao = player.dimension;
  const { x, y, z } = player.location;
  const atual = ativas.get(player.id);
  // cabeça primeiro; se não for ar (teto, água), os pés
  for (const alto of [Math.floor(y) + 1, Math.floor(y)]) {
    const pos = { d: dimensao.id, x: Math.floor(x), y: alto, z: Math.floor(z) };
    const minha = atual && atual.d === pos.d && atual.x === pos.x && atual.y === pos.y && atual.z === pos.z;
    const bloco = dimensao.getBlock(pos);
    if (!bloco || !(bloco.isAir || (minha && bloco.typeId.startsWith(PREFIXO)))) continue;
    const id = `${PREFIXO}_${nivel}`;
    if (bloco.typeId !== id) bloco.setType(id);
    if (atual && !minha) apagar(player.id);
    if (!minha) {
      ativas.set(player.id, pos);
      salvar();
    }
    return;
  }
  apagar(player.id);
}

system.runInterval(() => {
  try {
    for (const player of world.getAllPlayers()) {
      try {
        atualizar(player);
      } catch (e) {
        registrarErro("Luz na mão", e);
      }
    }
    for (const id of [...ativas.keys()]) if (!world.getAllPlayers().some((p) => p.id === id)) apagar(id);
  } catch (e) {
    registrarErro("Luz na mão (ciclo)", e);
  }
}, TICKS);

// limpeza: luzes que sobraram de um reinício e de quem saiu em trecho descarregado
system.runInterval(() => {
  if (pendentes.length === 0) return;
  const antes = pendentes.length;
  pendentes = pendentes.filter((p) => !tirar(p));
  if (pendentes.length !== antes) salvar();
}, TICKS_LIMPEZA);

world.afterEvents.playerLeave.subscribe(({ playerId }) => apagar(playerId));
world.afterEvents.worldLoad.subscribe(() => {
  pendentes = lerSalvas();
});
