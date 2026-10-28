// @ts-check
// Efeitos especiais de cada jogador: "Ajustes › Efeitos especiais" desliga as partículas só na tela dele (e esconde os pets dele)
// para aliviar o lag, sem mudar nada para os outros. Quem está no modo Staff também não vê efeitos nem pets.
// Toda partícula do addon passa por particula(): com ninguém desligado (o normal) é a chamada de sempre da dimensão.
import { system } from "@minecraft/server";
import { dadosJogador, editarJogador } from "./db.js";
import { online } from "./jogadores.js";
import { emModoStaff } from "./permissoes.js";
import { registrarErro } from "./util.js";

/** @typedef {import("@minecraft/server").Player} Player */
/** @typedef {import("@minecraft/server").Dimension} Dimension */
/** @typedef {import("@minecraft/server").Vector3} Vector3 */
/** @typedef {import("@minecraft/server").MolangVariableMap} MolangVariableMap */

/** Distância em que alguém ainda vê uma partícula (o jogo não desenha além disso). */
const ALCANCE = 64;
const TICKS_ATUALIZAR = 10;

/** Ids de quem não quer ver efeitos (ajuste desligado ou modo Staff), conferidos a cada TICKS_ATUALIZAR. @type {Set<string>} */
const ocultos = new Set();

/**
 * Esta pessoa não vê efeitos especiais (ajuste desligado ou modo Staff)? Vale para pets e partículas.
 * @param {Player} player
 */
export function semEfeitos(player) {
  return ocultos.has(player.id) || emModoStaff(player);
}

/** @param {Player} player */
function recalcular(player) {
  if (emModoStaff(player) || dadosJogador(player).ajustes.efeitos === false) ocultos.add(player.id);
  else ocultos.delete(player.id);
}

/**
 * Liga ou desliga os efeitos especiais da pessoa. Devolve se ficaram ligados.
 * @param {Player} player
 */
export function alternarEfeitos(player) {
  const ligados = dadosJogador(player).ajustes.efeitos === false;
  editarJogador(player, (d) => {
    d.ajustes.efeitos = ligados;
  });
  if (ligados) ocultos.delete(player.id);
  else ocultos.add(player.id);
  return ligados;
}

/**
 * Partícula na dimensão, só para quem não desligou os efeitos. Mesmos erros de dimension.spawnParticle
 * (chunk não carregado, fora do mundo): quem chama já trata.
 * @param {Dimension} dim
 * @param {string} id
 * @param {Vector3} pos
 * @param {MolangVariableMap} [mapa]
 */
export function particula(dim, id, pos, mapa) {
  if (ocultos.size === 0) {
    dim.spawnParticle(id, pos, mapa);
    return;
  }
  /** @type {unknown} */
  let falha;
  for (const p of dim.getPlayers({ location: pos, maxDistance: ALCANCE })) {
    if (ocultos.has(p.id)) continue;
    try {
      p.spawnParticle(id, pos, mapa);
    } catch (e) {
      falha ??= e;
    }
  }
  if (falha) throw falha;
}

system.runInterval(() => {
  try {
    const vivos = new Set();
    for (const p of online()) {
      vivos.add(p.id);
      recalcular(p);
    }
    for (const id of ocultos) if (!vivos.has(id)) ocultos.delete(id);
  } catch (e) {
    registrarErro("Efeitos especiais: atualizar", e);
  }
}, TICKS_ATUALIZAR);
