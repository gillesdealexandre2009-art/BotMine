// @ts-check
// Log da equipe: o que a Staff e os Headers fazem pelo sistema (modo Staff, cargo vindo do Discord). Fica no mundo (as últimas
// 150 linhas, as mais novas primeiro) e no Content Log com o prefixo [Vulpus][Equipe]. O Discord recebe o resumo pelo evento staff_modo.
import { lerMundo, salvarMundo } from "../core/db.js";
import { registrarErro } from "../core/util.js";

/** @typedef {{ t: number, a: string, x: string, d: string }} LinhaEquipe  t = ms, a = quem, x = ação, d = detalhe */

const CHAVE = "vulpus:equipe:log";
const MAXIMO = 150;
/** O db.js não grava acima de 30.000 caracteres: as linhas mais velhas saem antes. */
const CARACTERES = 26000;

/** @param {unknown} v @param {number} max */
const curto = (v, max) => (typeof v === "string" ? v.replace(/§./g, "").replace(/\s+/g, " ").trim().slice(0, max) : "");

/**
 * @param {string} quem
 * @param {string} acao
 * @param {string} [detalhe]
 */
export function registrarLogEquipe(quem, acao, detalhe = "") {
  /** @type {LinhaEquipe} */
  const linha = { t: Date.now(), a: curto(quem, 32) || "?", x: curto(acao, 40), d: curto(detalhe, 80) };
  console.warn(`[Vulpus][Equipe] ${linha.a} | ${linha.x}${linha.d ? ` | ${linha.d}` : ""}`);
  const lista = [linha, ...logEquipe()].slice(0, MAXIMO);
  while (lista.length > 1 && JSON.stringify(lista).length > CARACTERES) lista.pop();
  try {
    salvarMundo(CHAVE, lista);
  } catch (e) {
    registrarErro("Log da equipe", e);
  }
}

/** @returns {LinhaEquipe[]} o mais novo primeiro (linhas quebradas ficam de fora) */
export function logEquipe() {
  const lido = lerMundo(CHAVE, []);
  return (Array.isArray(lido) ? lido : [])
    .filter((l) => l && typeof l.t === "number" && typeof l.a === "string" && typeof l.x === "string")
    .map((l) => ({ t: l.t, a: l.a, x: l.x, d: typeof l.d === "string" ? l.d : "" }));
}
