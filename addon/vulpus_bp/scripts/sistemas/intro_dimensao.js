// @ts-check
// Dimensão da Introdução (vulpus:intro): lugar vazio, isolado e com neblina onde o dono constrói a cena de chegada de quem entra pela
// primeira vez. Aqui só há o "lugar": registro, chão inicial para começar a construir, ida e volta do dono e a neblina de dentro.
// O fluxo do onboarding (levar para cá, segurar, liberar para o lobby) entra depois, quando a construção estiver pronta.
import { BlockVolume, system, world } from "@minecraft/server";
import { registrarComando } from "../core/comandos.js";
import { lerMundo, salvarMundo } from "../core/db.js";
import { ehDono } from "../core/dono.js";
import { teleportar } from "../core/teleporte.js";
import { erro, formatarCoords, msg, registrarErro } from "../core/util.js";
import { SO_DONO } from "../textos/dono.js";
import * as textos from "../textos/intro.js";
import { localSpawn } from "./spawn.js";
import { emMinigame } from "./mg_estado.js";

/** @typedef {import("@minecraft/server").Player} Player */

/** Bichos que não podem existir na dimensão (monstros e passivos que aparecem sozinhos). */
const PASSIVOS = /^minecraft:(sheep|cow|pig|chicken|horse|donkey|mule|rabbit|llama|trader_llama|goat|bat|squid|glow_squid|cod|salmon|tropical_fish|pufferfish|turtle|panda|fox|parrot|axolotl|frog|tadpole|mooshroom|camel|sniffer|armadillo|polar_bear|strider|happy_ghast)$/;

/** É um bicho que não devia estar aqui? (Jogador, item, suporte de armadura e o que é do addon ficam.) @param {import("@minecraft/server").Entity} e */
function ehIntruso(e) {
  try {
    const id = e.typeId;
    if (id.startsWith("vulpus:") || id === "minecraft:player" || id === "minecraft:item" || id === "minecraft:armor_stand") return false;
    if (PASSIVOS.test(id)) return true;
    return e.matches({ families: ["monster"] });
  } catch {
    return false;
  }
}

/** Manda a pessoa para o spawn do servidor (ou o do mundo). @param {Player} player */
function mandarParaSpawn(player) {
  try {
    const s = localSpawn();
    if (s) player.teleport({ x: s.x, y: s.y, z: s.z }, { dimension: world.getDimension(s.d) });
    else {
      const d = world.getDefaultSpawnLocation();
      player.teleport({ x: d.x + 0.5, y: Math.max(d.y, 64), z: d.z + 0.5 }, { dimension: world.getDimension("minecraft:overworld") });
    }
    return true;
  } catch (e) {
    registrarErro("Introdução: mandar para o spawn", e);
    return false;
  }
}
/** @typedef {import("@minecraft/server").Dimension} Dimension */

export const DIM_INTRO = "vulpus:intro";
/** Neblina do resource pack (vulpus_rp/fogs/intro.json) e o nome com que ela é empurrada para a pessoa. */
const FOG = "vulpus:nevoa_intro";
const FOG_NOME = "vulpus_intro";
const CHAVE_CHAO = "vulpus:intro:chao";
/** Ponto de chegada (centro da plataforma, um bloco acima do chão). */
const CHEGADA = Object.freeze({ x: 0.5, y: 100, z: 0.5 });
const Y_CHAO = CHEGADA.y - 1;
/** Meia-largura da plataforma inicial: 17x17. */
const META = 8;
const PASSO_FOG = 20;
/** Quanto esperar os chunks da plataforma carregarem antes de desistir (ticks). */
const ESPERA_CHUNKS = 200;

// ------------------------------------------------------------------------------------ registro da dimensão
let erroDimensao = "";
// A dimensão só pode ser registrada na partida do sistema (startup).
system.beforeEvents.startup.subscribe(({ dimensionRegistry }) => {
  if (!dimensionRegistry) return;
  try {
    dimensionRegistry.registerCustomDimension(DIM_INTRO);
  } catch (e) {
    erroDimensao = String(e);
  }
});

/** A dimensão, ou undefined se o mundo não a tem. */
export function dimIntro() {
  try {
    return world.getDimension(DIM_INTRO);
  } catch {
    return undefined;
  }
}

/** @param {Player} p */
export const naIntro = (p) => p.dimension.id === DIM_INTRO;

/** @returns {{ x: number, y: number, z: number, d: string, ry: number }} */
export const chegadaIntro = () => ({ ...CHEGADA, d: DIM_INTRO, ry: 0 });

world.afterEvents.worldLoad.subscribe(() => {
  (erroDimensao ? console.warn : console.log)("[Vulpus] Intro: dimensão " + (dimIntro() ? "disponível" : "indisponível") + (erroDimensao ? " (" + erroDimensao + ")" : ""));
});

// ------------------------------------------------------------------------------------ chão inicial
let preparando = false;

/**
 * Chão para começar a construir (uma vez): o mundo vazio não tem onde pisar. Espera os chunks carregarem (quem chegou é quem os carrega),
 * preenche a plataforma e marca o ponto de chegada com um bloco de ouro. Quem caiu enquanto isso volta para a chegada.
 * @param {Dimension} dim
 */
function prepararChao(dim) {
  if (preparando || lerMundo(CHAVE_CHAO, false) === true) return;
  preparando = true;
  const cantos = [-META, META].flatMap((x) => [-META, META].map((z) => ({ x, y: Y_CHAO, z })));
  let ticks = 0;
  const run = system.runInterval(() => {
    try {
      ticks += 2;
      if (!cantos.every((c) => dim.isChunkLoaded(c))) {
        if (ticks < ESPERA_CHUNKS) return;
        system.clearRun(run);
        preparando = false;
        registrarErro("Intro: chão", "os chunks da plataforma não carregaram a tempo");
        return;
      }
      system.clearRun(run);
      dim.fillBlocks(new BlockVolume({ x: -META, y: Y_CHAO, z: -META }, { x: META, y: Y_CHAO, z: META }), "minecraft:smooth_stone");
      dim.setBlockType({ x: 0, y: Y_CHAO, z: 0 }, "minecraft:gold_block");
      salvarMundo(CHAVE_CHAO, true);
      preparando = false;
      for (const p of dim.getPlayers()) {
        if (p.location.y < Y_CHAO) p.teleport(CHEGADA, { dimension: dim, keepVelocity: false });
      }
    } catch (e) {
      system.clearRun(run);
      preparando = false;
      registrarErro("Intro: chão", e);
    }
  }, 2);
}

// ------------------------------------------------------------------------------------ ida e volta (só o dono)
/**
 * Leva o dono à Introdução. Sem espera; guarda a origem (o /voltar funciona).
 * @param {Player} player
 * @returns {boolean}
 */
export function irParaIntro(player) {
  if (!ehDono(player)) {
    erro(player, SO_DONO);
    return false;
  }
  const dim = dimIntro();
  if (!dim) {
    erro(player, textos.SEM_DIMENSAO);
    return false;
  }
  if (emMinigame(player)) {
    erro(player, textos.EM_MINIGAME);
    return false;
  }
  const ok = teleportar(player, chegadaIntro(), {
    nome: textos.NOME_DESTINO,
    semEspera: true,
    tema: "spawn",
    aoChegar: (p) => {
      const d = dimIntro();
      if (d) prepararChao(d);
      msg(p, textos.CHEGOU(formatarCoords(CHEGADA)) + "\n" + textos.COMANDO_IR(formatarCoords(CHEGADA)));
    },
  });
  // o chão só precisa existir quando alguém chega; começa a conferir já (o 1º chunk costuma carregar em poucos ticks)
  if (ok) prepararChao(dim);
  return ok;
}

/** Volta ao spawn do servidor. @param {Player} player */
export function sairDaIntro(player) {
  if (!naIntro(player)) return false;
  const ok = mandarParaSpawn(player);
  if (ok) msg(player, textos.SAIU);
  return ok;
}

registrarComando({ nome: "intro", descricao: textos.CMD_INTRO }, (p) => (naIntro(p) ? sairDaIntro(p) : irParaIntro(p)));

// ------------------------------------------------------------------------------------ neblina
/** @type {Set<string>} quem já está com a neblina da Introdução */
const comFog = new Set();

/** @param {Player} player */
function tirarFog(player) {
  try {
    player.runCommand(`fog @s remove "${FOG_NOME}"`);
  } catch {
    // jogador saindo
  }
}

function atualizarFog() {
  const dim = dimIntro();
  const dentro = dim ? dim.getPlayers() : [];
  const ids = new Set(dentro.map((p) => p.id));
  // quem saiu da dimensão perde a neblina
  for (const id of [...comFog]) {
    if (ids.has(id)) continue;
    comFog.delete(id);
    const p = world.getAllPlayers().find((x) => x.id === id);
    if (p) tirarFog(p);
  }
  for (const player of dentro) {
    if (comFog.has(player.id)) continue;
    comFog.add(player.id);
    tirarFog(player);
    try {
      player.runCommand(`fog @s push ${FOG} "${FOG_NOME}"`);
    } catch (e) {
      registrarErro("Intro: neblina", e);
    }
  }
}

system.runInterval(() => {
  // varredura leve: só mexe em alguém se há gente na dimensão ou se sobrou neblina para tirar
  if (comFog.size > 0 || dimIntro()?.getPlayers().length) atualizarFog();
}, PASSO_FOG);

world.afterEvents.playerLeave.subscribe(({ playerId }) => {
  comFog.delete(playerId);
});

// ------------------------------------------------------------------------------------ sem monstros nem bichos naturais
world.afterEvents.entitySpawn.subscribe(({ entity }) => {
  try {
    if (entity.dimension.id !== DIM_INTRO || !ehIntruso(entity)) return;
    entity.remove();
  } catch {
    // já saiu
  }
});
