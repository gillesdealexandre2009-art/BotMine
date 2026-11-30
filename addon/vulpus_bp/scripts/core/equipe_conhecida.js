// @ts-check
// Equipe conhecida (persistência): quem já foi visto online como equipe, para proteger a equipe também quando o alvo do /silenciar ou do /ban é
// digitado pelo nick e está OFFLINE. Regras puras em equipe_regras.js. Atualiza na entrada e numa varredura leve; só grava quando algo muda.
import { system, world } from "@minecraft/server";
import { DONOS } from "../config.js";
import { lerMundo, salvarMundo } from "./db.js";
import { donosRegistrados, ehDono } from "./dono.js";
import { ehStaff } from "./permissoes.js";
import { registrarErro } from "./util.js";
import * as R from "./equipe_regras.js";

const CHAVE = "vulpus:equipe:conhecida";
const TICKS_VARREDURA = 15 * 20;

/** @type {R.Conhecido[] | undefined} */
let cache;

/** @returns {R.Conhecido[]} */
export function conhecidos() {
  if (!cache) cache = R.limpar(lerMundo(CHAVE, []));
  return cache;
}

/** @param {R.Conhecido[]} lista */
function gravar(lista) {
  try {
    if (salvarMundo(CHAVE, lista)) cache = lista;
  } catch (e) {
    registrarErro("Equipe conhecida: gravar", e);
  }
}

/** Anota (equipe) ou esquece (deixou de ser) uma pessoa online. @param {import("@minecraft/server").Player} player */
export function anotarJogador(player) {
  if (!player.isValid) return;
  const lista = conhecidos();
  const r = ehStaff(player) ? R.anotar(lista, { id: player.id, nome: player.name, dono: ehDono(player) }, Date.now()) : R.esquecer(lista, player.id, player.name);
  if (r.mudou) gravar(r.lista);
}

/**
 * O que se sabe de um nick que NÃO está online: dono (nome na config, dono registrado ou visto como dono) e equipe (qualquer um desses ou visto com cargo).
 * Nick nunca visto com cargo devolve `{ dono: false, equipe: false }`: não há como saber.
 * @param {string} nome
 */
export function alvoOffline(nome) {
  const n = R.normalizar(nome);
  const visto = R.buscar(conhecidos(), "", nome);
  const donoConfig = DONOS.some((d) => R.normalizar(d) === n);
  const donoRegistrado = donosRegistrados().some((d) => R.normalizar(d.nome) === n || (!!visto?.id && d.id === visto.id));
  const dono = donoConfig || donoRegistrado || !!visto?.dono;
  return { dono, equipe: dono || !!visto };
}

system.runInterval(() => {
  try {
    for (const p of world.getAllPlayers()) anotarJogador(p);
  } catch (e) {
    registrarErro("Equipe conhecida: varredura", e);
  }
}, TICKS_VARREDURA);

world.afterEvents.playerSpawn.subscribe(({ player }) => {
  try {
    anotarJogador(player);
  } catch (e) {
    registrarErro("Equipe conhecida: entrada", e);
  }
});
