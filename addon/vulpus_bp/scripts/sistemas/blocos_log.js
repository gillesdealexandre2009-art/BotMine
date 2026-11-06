// @ts-check
// Histórico seletivo de blocos: quem colocou, quebrou ou abriu o que importa (baús, hoppers, pistões, TNT, placas, minérios raros),
// com jogador (id estável e nome), hora, dimensão e coordenadas. É um REGISTRO DE EVENTOS para a equipe consultar (/incidente blocos no Discord),
// não prova nem detector. Só ações de jogador têm autoria: pistão, hopper e TNT não dizem quem os usou, e nunca se inventa um autor por proximidade.
// Para não pesar: só blocos relevantes, repetições iguais em 1 s são ignoradas, tudo vai em lotes pequenos para o bot (que guarda no SQLite com retenção),
// e a fila tem teto (se o bot cair, as mais antigas se perdem).
import { GameMode, system, world } from "@minecraft/server";
import { config } from "../core/db.js";
import { ponteViva, chamar } from "../core/ponte_cliente.js";
import { chaveBloco } from "../core/incidentes_regras.js";
import { registrarErro } from "../core/util.js";
import { RARO } from "./xray.js";

const CONTEINERES = new Set([
  "minecraft:chest",
  "minecraft:trapped_chest",
  "minecraft:barrel",
  "minecraft:ender_chest",
  "minecraft:hopper",
  "minecraft:dropper",
  "minecraft:dispenser",
]);
const MECANISMOS = new Set(["minecraft:piston", "minecraft:sticky_piston", "minecraft:tnt"]);

const MAX_FILA = 400;
const LOTE = 40; // o pack da ponte limita o corpo a 8000 caracteres: 40 itens cabem folgados
const TICKS_ENVIO = 100;
const REPETIDO_TICKS = 20;
const MAX_COLOCACOES = 600;

/** @param {string} id */
const ehPlaca = (id) => id.endsWith("_sign");
/** @param {string} id */
const ehCaixa = (id) => id.endsWith("shulker_box");
/** @param {string} id */
export const ehContainer = (id) => CONTEINERES.has(id) || ehCaixa(id);
/** @param {string} id */
export const relevante = (id) => ehContainer(id) || MECANISMOS.has(id) || ehPlaca(id) || RARO.has(id);

/** @typedef {{ t: number, j: string, n: string, a: string, b: string, d: string, x: number, y: number, z: number }} Item */
/** @type {Item[]} */
let fila = [];
let enviando = false;
/** @type {Map<string, number>} chave do evento → tick (para ignorar o mesmo evento repetido) */
const vistos = new Map();
/** @type {Map<string, { j: string, n: string, t: number, b: string }>} última colocação por posição (para correlacionar alertas) */
const colocacoes = new Map();

/** @param {string} dim @param {number} x @param {number} y @param {number} z */
const chavePos = (dim, x, y, z) => `${dim}|${chaveBloco(x, y, z)}`;

/**
 * Último registro de colocação nessa posição (o que o jogo viu, não um palpite de autoria).
 * @param {string} dim @param {number} x @param {number} y @param {number} z
 */
export function colocacaoRecente(dim, x, y, z) {
  return colocacoes.get(chavePos(dim, x, y, z));
}

/**
 * @param {import("@minecraft/server").Player} player
 * @param {string} acao
 * @param {string} bloco
 * @param {import("@minecraft/server").Dimension} dimension
 * @param {{ x: number, y: number, z: number }} l
 */
function registrar(player, acao, bloco, dimension, l) {
  try {
    if (!config().blocosLogLigado) return;
    if (dimension.id.startsWith("vulpus:")) return; // dimensões do próprio jogo (minigames, Intervalo, duelos)
    if (player.getGameMode() === GameMode.Spectator) return;
    const agora = system.currentTick;
    const chave = `${player.id}|${acao}|${chavePos(dimension.id, l.x, l.y, l.z)}`;
    if (agora - (vistos.get(chave) ?? -1000) < REPETIDO_TICKS) return;
    vistos.set(chave, agora);
    if (vistos.size > 500) for (const [k, t] of vistos) if (agora - t > 200) vistos.delete(k);
    if (fila.length >= MAX_FILA) fila.shift();
    fila.push({ t: Date.now(), j: player.id, n: player.name, a: acao, b: bloco, d: dimension.id, x: Math.floor(l.x), y: Math.floor(l.y), z: Math.floor(l.z) });
    if (acao === "colocou") {
      colocacoes.set(chavePos(dimension.id, l.x, l.y, l.z), { j: player.id, n: player.name, t: Date.now(), b: bloco });
      if (colocacoes.size > MAX_COLOCACOES) colocacoes.delete(colocacoes.keys().next().value);
    }
  } catch (e) {
    registrarErro("Blocos: registrar", e);
  }
}

world.afterEvents.playerPlaceBlock.subscribe(({ player, block, dimension }) => {
  if (relevante(block.typeId)) registrar(player, "colocou", block.typeId, dimension, block.location);
});

world.afterEvents.playerBreakBlock.subscribe(({ player, block, dimension, brokenBlockPermutation }) => {
  const id = brokenBlockPermutation.type.id;
  if (relevante(id)) registrar(player, "quebrou", id, dimension, block.location);
});

world.afterEvents.playerInteractWithBlock.subscribe(({ player, block, isFirstEvent }) => {
  if (!isFirstEvent) return;
  const id = block.typeId;
  if (ehContainer(id)) registrar(player, "abriu", id, block.dimension, block.location);
  else if (ehPlaca(id)) registrar(player, "interagiu", id, block.dimension, block.location);
});

async function enviar() {
  if (enviando || fila.length === 0) return;
  if (!ponteViva()) {
    fila = fila.slice(-MAX_FILA); // sem a ponte (mundo no cliente) não há para onde mandar: não deixa crescer
    return;
  }
  enviando = true;
  const lote = fila.splice(0, LOTE);
  try {
    const r = await chamar("POST", "/mc/blocos", { itens: lote });
    if (r.status >= 200 && r.status < 300) return;
    if (r.status >= 400 && r.status < 500) return; // o bot recusou o lote: repetir não adianta
    fila = [...lote, ...fila].slice(-MAX_FILA); // sem resposta ou 5xx: volta para a fila (com teto)
  } catch (e) {
    registrarErro("Blocos: envio", e);
  } finally {
    enviando = false;
  }
}

system.runInterval(() => void enviar().catch((e) => registrarErro("Blocos: fila", e)), TICKS_ENVIO);
