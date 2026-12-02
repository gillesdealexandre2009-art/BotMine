// @ts-check
// COMBATE PvP (marca de 30 s): quem dá ou leva dano de OUTRO JOGADOR fica "em combate"; cada golpe novo recomeça a contagem e, enquanto dura, o
// teleporte do addon (spawn, casa, TPA, RTP, /voltar, casa do clã) é barrado pelo gancho de bloqueio do teleporte. Aparece na actionbar.
// O que NÃO marca: mob, queda, fogo, afogamento, dano em si mesmo, duelo, minigame, quem está no modo Staff e golpe sem dano (bola de neve).
// Anti-abuso: sem revide, a marca não passa de 4× a duração (regras em core/combate_regras.js). Morrer encerra a marca de quem morreu.
// Sair do jogo em combate não é punido por script (a API não garante matar antes da saída): fica no log da equipe e o adversário é avisado.
// Configuração: `combatePvpSegundos` (Staff > Teleporte; 0 desliga). O marcador genérico de 10 s (`combateSegundos`, qualquer entidade) continua.
import { Player, system, world } from "@minecraft/server";
import { config } from "../core/db.js";
import { emModoStaff } from "../core/permissoes.js";
import { registrarBloqueioTeleporte } from "../core/teleporte.js";
import { msg, registrarErro } from "../core/util.js";
import * as R from "../core/combate_regras.js";
import * as textos from "../textos/combate.js";
import { emDuelo } from "./duelos.js";
import { registrarLogEquipe } from "./log_equipe.js";
import { emMinigame } from "./mg_estado.js";

/** @typedef {import("@minecraft/server").Entity} Entity */

/** De quantos em quantos ticks a contagem aparece na actionbar e as marcas vencidas saem. */
const TICKS_BARRA = 10;

/** @type {R.Marcas} */
const marcas = new Map();
/** @type {R.Golpes} */
const golpes = new Map();
/** id → nome (para o aviso de saída, que só traz o id) @type {Map<string, string>} */
const nomes = new Map();

/** Duração configurada em segundos (0 = desligado). */
const duracaoS = () => {
  const v = Number(config().combatePvpSegundos);
  return Number.isFinite(v) && v > 0 ? v : 0;
};

/** Regras extras de isenção registradas por outros sistemas. @type {((p: Player) => boolean)[]} */
const isencoes = [];

/**
 * Quem está numa situação em que o combate PvP não vale (outro sistema cuida do PvP ali).
 * @param {(p: Player) => boolean} regra
 */
export function registrarIsencaoCombatePvp(regra) {
  isencoes.push(regra);
}

/** @param {Player} p */
function isento(p) {
  try {
    if (emModoStaff(p) || emDuelo(p) || emMinigame(p)) return true;
    return isencoes.some((regra) => regra(p));
  } catch {
    return false;
  }
}

/** Segundos que faltam para a pessoa ficar livre (0 = livre). @param {{ id: string }} p */
export function restantePvp(p) {
  return R.restanteS(marcas, p.id, system.currentTick);
}

/** Está em combate com outro jogador? @param {{ id: string }} p */
export const emCombatePvp = (p) => restantePvp(p) > 0;

/** @param {string} id @returns {Player | undefined} */
const jogador = (id) => world.getAllPlayers().find((p) => p.id === id);

// O teleporte do addon pergunta antes de começar e de novo na hora de teleportar.
registrarBloqueioTeleporte((player) => {
  const falta = restantePvp(player);
  return falta > 0 ? textos.TP_COMBATE_PVP(falta) : undefined;
});

/**
 * Golpe válido? Só entre dois jogadores diferentes, com dano de verdade, e fora das isenções.
 * @param {Entity} vitima @param {Entity | undefined} agressor @param {number} dano
 */
function golpeValido(vitima, agressor, dano) {
  if (!(vitima instanceof Player) || !(agressor instanceof Player)) return false;
  if (vitima.id === agressor.id || !(dano > 0)) return false;
  return !isento(vitima) && !isento(agressor);
}

world.afterEvents.entityHurt.subscribe(({ hurtEntity, damageSource, damage }) => {
  try {
    const agressor = damageSource.damagingEntity;
    if (!golpeValido(hurtEntity, agressor, damage) || !(hurtEntity instanceof Player) || !(agressor instanceof Player)) return;
    const duracao = duracaoS();
    const { entraram } = R.golpe(marcas, golpes, agressor.id, hurtEntity.id, system.currentTick, duracao);
    nomes.set(agressor.id, agressor.name);
    nomes.set(hurtEntity.id, hurtEntity.name);
    for (const id of entraram) {
      const p = id === agressor.id ? agressor : hurtEntity;
      const outro = id === agressor.id ? hurtEntity : agressor;
      msg(p, textos.ENTROU(outro.name, duracao));
    }
  } catch (e) {
    registrarErro("Combate PvP: golpe", e);
  }
});

// Morreu: acabou o combate de quem morreu. Quem matou fica livre se o último adversário era a vítima.
world.afterEvents.entityDie.subscribe(({ deadEntity, damageSource }) => {
  try {
    if (!(deadEntity instanceof Player)) return;
    const matador = damageSource.damagingEntity;
    if (matador instanceof Player && marcas.get(matador.id)?.com === deadEntity.id) R.esquecer(marcas, golpes, matador.id);
    R.esquecer(marcas, golpes, deadEntity.id);
    for (const id of [deadEntity.id, matador?.id ?? ""]) {
      const p = id ? jogador(id) : undefined;
      if (p && !emCombatePvp(p) && id) msg(p, textos.SAIU);
    }
  } catch (e) {
    registrarErro("Combate PvP: morte", e);
  }
});

// Saiu do jogo no meio do combate: fica no log da equipe e o adversário é avisado.
world.afterEvents.playerLeave.subscribe(({ playerId, playerName }) => {
  try {
    const falta = R.restanteS(marcas, playerId, system.currentTick);
    const com = marcas.get(playerId)?.com ?? "";
    R.esquecer(marcas, golpes, playerId);
    nomes.delete(playerId);
    if (falta <= 0) return;
    const adversario = com ? jogador(com) : undefined;
    registrarLogEquipe(playerName, "saiu em combate", textos.LOG_SAIU_EM_COMBATE(playerName, adversario?.name ?? "?", falta));
    if (adversario) msg(adversario, textos.AVISO_FUGIU(playerName));
  } catch (e) {
    registrarErro("Combate PvP: saída", e);
  }
});

system.runInterval(() => {
  try {
    if (marcas.size === 0) return;
    const agora = system.currentTick;
    for (const id of R.expirar(marcas, golpes, agora, duracaoS() || 30)) {
      const p = jogador(id);
      if (p) msg(p, textos.SAIU);
    }
    for (const id of marcas.keys()) {
      const p = jogador(id);
      if (p) p.onScreenDisplay.setActionBar(textos.BARRA(R.restanteS(marcas, id, agora)));
    }
  } catch (e) {
    registrarErro("Combate PvP: contagem", e);
  }
}, TICKS_BARRA);
