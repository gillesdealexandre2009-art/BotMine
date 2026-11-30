// @ts-check
// Equipamento EXCLUSIVO (regras PURAS, sem o jogo): quais itens são de Kitsune e quais são de Booster, em qual Netherite cada um volta e como fica a lore.
// Tudo sai das mesmas tabelas da Forja (textos/forja_temas.js), então um tema novo entra aqui sozinho.
import { LORE_COLECAO } from "../textos/forja_kitsune.js";
import { origemNetherite, PECAS_TEMA, TEMAS_EXTRAS } from "../textos/forja_temas.js";

/** @typedef {"kitsune" | "booster"} Familia */

/** @type {Map<string, { familia: Familia, peca: string }>} id do item -> família e peça */
const MAPA = new Map();
for (const peca of PECAS_TEMA) MAPA.set(`vulpus:kitsune_${peca}`, { familia: "kitsune", peca }); // a coleção Kitsune (vem da Netherite)
for (const t of TEMAS_EXTRAS) {
  for (const peca of PECAS_TEMA) MAPA.set(`${t.destino}${peca}`, { familia: t.booster ? "booster" : "kitsune", peca }); // Nove Caudas = Kitsune; o resto = Booster
}

/** Todos os ids exclusivos. */
export const IDS_EXCLUSIVOS = Object.freeze([...MAPA.keys()]);

/** @param {string} typeId @returns {{ familia: Familia, peca: string } | undefined} */
export const infoDoItem = (typeId) => MAPA.get(typeId);

/** A Netherite em que a peça volta. @param {string} typeId @returns {string | undefined} */
export function netheriteDe(typeId) {
  const i = MAPA.get(typeId);
  return i ? origemNetherite(i.peca) : undefined;
}

/** Textos de lore que a Forja põe sozinha (a da coleção Kitsune e a de cada tema). */
const LORES_DA_FORJA = new Set([...LORE_COLECAO, ...TEMAS_EXTRAS.flatMap((t) => [...t.lore])]);

/**
 * Lore da peça convertida: se a lore era só a que a Forja põe, some (a Netherite não tem); se a pessoa escreveu a dela (mesmo parcial), fica como está.
 * @param {readonly string[]} lore @returns {string[]}
 */
export function loreAposConverter(lore) {
  return lore.length > 0 && lore.every((linha) => LORES_DA_FORJA.has(linha)) ? [] : [...lore];
}

/**
 * Pode ter o item? Kitsune: selo (tag) ou Dono. Booster: tag de Booster ou Dono. Qualquer outra família: sim (nada a barrar).
 * @param {Familia | undefined} familia
 * @param {{ selo: boolean, booster: boolean, dono: boolean }} quem
 */
export function podeTer(familia, quem) {
  if (!familia || quem.dono) return true;
  return familia === "kitsune" ? quem.selo : quem.booster;
}
