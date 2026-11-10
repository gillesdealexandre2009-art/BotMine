// @ts-check
// Prisão: restrição temporária de PARTICIPAÇÃO, decidida pela equipe (corte no Discord) e aplicada aqui.
//
// • Estado: tag vulpus:preso + propriedade dinâmica do jogador com a pena (fim em tempo REAL: continua contando offline).
// • Local: definido por um Admin (dimensão, centro, raio), guardado no mundo.
// • Confinamento: a cada segundo, quem está fora do raio volta para o centro (também ao entrar e ao renascer).
// • Fuga: o teleporte do addon (spawn, casas, voltar, TPA, RTP, casa do clã) e os comandos /vulpus:* de saída ficam barrados. Staff é imune.
// • Trabalho: quebrar blocos DENTRO da prisão reduz a pena (segundos por bloco e teto em % da pena original, nas configurações).
//
// LIMITES (não escondidos): comandos do próprio jogo executados por operadores (/tp) não passam pelo addon; uma pérola do Ender ou outro
// efeito que mova o jogador é desfeito pelo confinamento em até ~1 s, mas não é impedido; quem sai do jogo e volta é levado de novo à prisão
// ao entrar. Este sistema NÃO decide nada: só aplica o que a corte mandou e conta o tempo.
import { system, world } from "@minecraft/server";
import { TAG_PRESO, CHAVE_PRISAO } from "../config.js";
import { registrarBloqueioComando } from "../core/comandos.js";
import { config, lerMundo, salvarMundo } from "../core/db.js";
import { ehDono } from "../core/dono.js";
import { online } from "../core/jogadores.js";
import { ehStaff } from "../core/permissoes.js";
import { NIVEL, nivelPor } from "../core/admin_regras.js";
import { comandoBloqueado, cumpriu, dentroDaPrisao, formatarRestante, lerLocalPrisao, lerPena, novaPena, reduzirPorTrabalho, restanteS, validarDuracao } from "../core/prisao_regras.js";
import { registrarBloqueioTeleporte } from "../core/teleporte.js";
import { formatarCoords, msg, ok, registrarErro } from "../core/util.js";
import * as textos from "../textos/prisao.js";
import { cargoDe } from "./identidade.js";
import { localSpawn } from "./spawn.js";

/** @typedef {import("@minecraft/server").Player} Player */
/** @typedef {import("../core/prisao_regras.js").Pena} Pena */
/** @typedef {import("../core/prisao_regras.js").LocalPrisao} LocalPrisao */

const PROP_PENA = "vulpus:pena";
const PROP_MOTIVO = "vulpus:pena_motivo";
const PASSO_TICKS = 20;
const BARRA_A_CADA = 2; // passos (2 s)

/** @param {Player} p */
export const estaPreso = (p) => {
  try {
    return p.hasTag(TAG_PRESO);
  } catch {
    return false;
  }
};

/** @param {Player} p quem pode sair da prisão sozinho: staff e admin (ehStaff cobre os cargos de staff e o dono da config). */
const imune = (p) => ehStaff(p);

/** @returns {LocalPrisao | null} */
export const localDaPrisao = () => lerLocalPrisao(lerMundo(CHAVE_PRISAO));

/** @param {Player} p @returns {Pena | null} */
export function penaDe(p) {
  try {
    const bruto = p.getDynamicProperty(PROP_PENA);
    return typeof bruto === "string" ? lerPena(JSON.parse(bruto)) : null;
  } catch {
    return null;
  }
}

/** @param {Player} p @param {Pena} pena */
const guardarPena = (p, pena) => p.setDynamicProperty(PROP_PENA, JSON.stringify(pena));

/** @param {Player} p */
const motivoDe = (p) => {
  const m = p.getDynamicProperty(PROP_MOTIVO);
  return typeof m === "string" ? m : "";
};

/**
 * Presos que estão online, com o tempo que falta.
 * @returns {{ jogador: Player, restante: number }[]}
 */
export function presosOnline() {
  const agora = Date.now();
  return online()
    .filter(estaPreso)
    .map((jogador) => {
      const pena = penaDe(jogador);
      return { jogador, restante: pena ? restanteS(pena, agora) : 0 };
    });
}

/**
 * Leva o jogador ao centro da prisão.
 * @param {Player} p
 * @param {LocalPrisao} local
 */
function levarParaPrisao(p, local) {
  p.teleport({ x: local.x + 0.5, y: local.y, z: local.z + 0.5 }, { dimension: world.getDimension(local.d), checkForBlocks: false, keepVelocity: false });
}

/**
 * Define o local da prisão onde o Admin está, com o raio das configurações.
 * @param {Player} p
 * @returns {boolean} false se não for Admin
 */
export function definirLocalPrisao(p) {
  const nivel = nivelPor({ dono: ehDono(p), cargo: cargoDe(p), ehStaff: ehStaff(p) });
  if (nivel < NIVEL.admin) return false;
  const { x, y, z } = p.location;
  const local = { d: p.dimension.id, x: Math.floor(x), y: Math.floor(y), z: Math.floor(z), r: config().prisaoRaio };
  salvarMundo(CHAVE_PRISAO, local);
  ok(p, textos.DEFINIDO(formatarCoords({ x: local.x, y: local.y, z: local.z })));
  return true;
}

/**
 * Prende o jogador (online) por `duracaoS`. Já preso: vale a pena que terminar mais tarde.
 * @param {Player} p
 * @param {unknown} duracaoS
 * @param {string} motivo
 * @returns {{ ok: boolean, texto: string }}
 */
export function aplicarPrisao(p, duracaoS, motivo) {
  if (!config().prisaoLigada) return { ok: false, texto: textos.ACAO_PRISAO_DESLIGADA };
  const duracao = validarDuracao(duracaoS);
  if (duracao === null) return { ok: false, texto: textos.ACAO_DURACAO_INVALIDA };
  const local = localDaPrisao();
  if (!local) return { ok: false, texto: textos.ACAO_SEM_LOCAL };
  const agora = Date.now();
  const nova = novaPena(agora, duracao);
  const atual = estaPreso(p) ? penaDe(p) : null;
  const final = atual && atual.fim > nova.fim ? atual : nova;
  guardarPena(p, final);
  p.setDynamicProperty(PROP_MOTIVO, String(motivo ?? "").slice(0, 200));
  p.addTag(TAG_PRESO);
  levarParaPrisao(p, local);
  msg(p, textos.PRESO_AVISO(formatarRestante(restanteS(final, agora)), motivoDe(p)));
  return { ok: true, texto: textos.ACAO_PRESO(formatarRestante(restanteS(final, agora))) };
}

/**
 * Encerra a pena e leva ao spawn (direto, sem as regras de teleporte, que barrariam um preso).
 * @param {Player} p
 * @param {boolean} pelaStaff
 */
export function liberar(p, pelaStaff) {
  const estava = estaPreso(p);
  p.removeTag(TAG_PRESO);
  p.setDynamicProperty(PROP_PENA, undefined);
  p.setDynamicProperty(PROP_MOTIVO, undefined);
  if (!estava) return false;
  try {
    const s = localSpawn();
    p.teleport({ x: s.x, y: s.y, z: s.z }, { dimension: world.getDimension(s.d), checkForBlocks: false, keepVelocity: false });
  } catch (e) {
    registrarErro("Prisão: levar ao spawn", e);
  }
  msg(p, pelaStaff ? textos.PRESO_SOLTO_STAFF : textos.PRESO_SOLTO);
  return true;
}

// ------------------------------------------------------------------ bloqueios de fuga
registrarBloqueioTeleporte((p) => (estaPreso(p) && !imune(p) ? textos.PRESO_BLOQUEADO : undefined));
registrarBloqueioComando((p, nome) => (comandoBloqueado(nome, estaPreso(p), imune(p)) ? textos.PRESO_BLOQUEADO : undefined));

// ------------------------------------------------------------------ confinamento, tempo e fim da pena
let passo = 0;
system.runInterval(() => {
  passo++;
  const local = localDaPrisao();
  const agora = Date.now();
  for (const p of online()) {
    if (!estaPreso(p)) continue;
    try {
      const pena = penaDe(p);
      if (!pena || cumpriu(pena, agora)) {
        liberar(p, false);
        continue;
      }
      if (local && !dentroDaPrisao(local, { d: p.dimension.id, x: p.location.x, y: p.location.y, z: p.location.z })) levarParaPrisao(p, local);
      if (passo % BARRA_A_CADA === 0) p.onScreenDisplay.setActionBar(textos.PRESO_BARRA(formatarRestante(restanteS(pena, agora))));
    } catch (e) {
      registrarErro("Prisão: passo", e);
    }
  }
}, PASSO_TICKS);

// Entrou ou renasceu: preso volta para a prisão (no tick seguinte, quando o jogador já está no mundo).
world.afterEvents.playerSpawn.subscribe(({ player }) => {
  system.run(() => {
    try {
      if (!player.isValid || !estaPreso(player)) return;
      const pena = penaDe(player);
      if (!pena || cumpriu(pena, Date.now())) {
        liberar(player, false);
        return;
      }
      const local = localDaPrisao();
      if (local) levarParaPrisao(player, local);
      msg(player, textos.PRESO_AVISO(formatarRestante(restanteS(pena, Date.now())), motivoDe(player)));
    } catch (e) {
      registrarErro("Prisão: entrada", e);
    }
  });
});

// Trabalho: bloco quebrado dentro da prisão reduz a pena (com teto).
world.afterEvents.playerBreakBlock.subscribe(({ player, block }) => {
  try {
    if (!estaPreso(player)) return;
    const local = localDaPrisao();
    const pena = penaDe(player);
    if (!local || !pena) return;
    if (!dentroDaPrisao(local, { d: block.dimension.id, x: block.location.x, y: block.location.y, z: block.location.z })) return;
    const cfg = config();
    const agora = Date.now();
    const { pena: nova, tirado } = reduzirPorTrabalho(pena, cfg.prisaoSegPorBloco, cfg.prisaoReducaoMaxPct, agora);
    if (tirado <= 0) return;
    guardarPena(player, nova);
    player.onScreenDisplay.setActionBar(textos.PRESO_TRABALHO(tirado, formatarRestante(restanteS(nova, agora))));
  } catch (e) {
    registrarErro("Prisão: trabalho", e);
  }
});
