// @ts-check
// Peças de booster, MODO RELATÓRIO (diagnóstico, seções 20 e 20.1): regras puras de quem veste peça de booster sem ser booster.
// Esta versão só OBSERVA e conta. Não tira peça, não bloqueia, não avisa ninguém: a regra (estrita, avô ou prazo) e o "dormir" e "desfazer" só entram depois que a equipe olhar os números.

/** Prefixos de id das peças dos temas de booster (armadura; as ferramentas 3D entram aqui quando o tema delas for ligado). O tema KNT só vale depois da aprovação do booster. */
export const PREFIXOS_BOOSTER = ["vulpus:cristal_", "vulpus:mikudayo_", "vulpus:bocchi_", "vulpus:cavaleiro_"];
const PEDACOS = ["helmet", "chestplate", "leggings", "boots"];

/** Id de uma peça de armadura de booster? */
export function ehPecaBooster(/** @type {string} */ typeId) {
  return PREFIXOS_BOOSTER.some((p) => typeId.startsWith(p) && PEDACOS.includes(typeId.slice(p.length)));
}

/** O tema de uma peça ("cristal", "mikudayo", ...) ou "". */
export function temaDaPeca(/** @type {string} */ typeId) {
  const p = PREFIXOS_BOOSTER.find((x) => typeId.startsWith(x));
  return p ? p.slice("vulpus:".length, -1) : "";
}

/**
 * Registra uma observação: quem (id), com que peças, sendo booster ou não. Devolve o novo estado (não muda o antigo).
 * @typedef {{ nome: string, pecas: string[], primeira: number, ultima: number, vezes: number }} Linha
 * @typedef {{ jogadores: Record<string, Linha>, observacoes: number, desde: number }} Relatorio
 * @param {Relatorio} rel
 */
export function observar(rel, /** @type {string} */ id, /** @type {string} */ nome, /** @type {string[]} */ idsEquipados, /** @type {boolean} */ ehBooster, /** @type {number} */ agora) {
  const novo = { ...rel, jogadores: { ...rel.jogadores }, observacoes: rel.observacoes + 1 };
  const pecas = idsEquipados.filter(ehPecaBooster);
  if (ehBooster || !pecas.length) return novo; // só interessa quem veste peça de booster SEM a tag
  const atual = novo.jogadores[id];
  const junto = Array.from(new Set([...(atual?.pecas ?? []), ...pecas]));
  novo.jogadores[id] = { nome, pecas: junto, primeira: atual?.primeira ?? agora, ultima: agora, vezes: (atual?.vezes ?? 0) + 1 };
  return novo;
}

export function vazio(/** @type {number} */ agora) {
  return /** @type {Relatorio} */ ({ jogadores: {}, observacoes: 0, desde: agora });
}

/** Resumo para a equipe: quantas pessoas, por tema e a lista (até `max`). */
export function resumir(/** @type {Relatorio} */ rel, max = 10) {
  const lista = Object.entries(rel.jogadores).sort((a, b) => b[1].ultima - a[1].ultima);
  /** @type {Record<string, number>} */
  const porTema = {};
  for (const [, l] of lista) for (const p of l.pecas) porTema[temaDaPeca(p)] = (porTema[temaDaPeca(p)] ?? 0) + 1;
  return { pessoas: lista.length, porTema, lista: lista.slice(0, max).map(([id, l]) => ({ id, nome: l.nome, pecas: l.pecas.length, temas: Array.from(new Set(l.pecas.map(temaDaPeca))), primeira: l.primeira, ultima: l.ultima })), observacoes: rel.observacoes, desde: rel.desde };
}

/** O pedaço de uma peça ("helmet", "chestplate", "leggings", "boots") ou "". */
export function pedacoDe(/** @type {string} */ typeId) {
  const p = PREFIXOS_BOOSTER.find((x) => typeId.startsWith(x));
  const resto = p ? typeId.slice(p.length) : "";
  return PEDACOS.includes(resto) ? resto : "";
}

/** Para onde a peça volta no "desfazer": a Netherite comum do mesmo pedaço (ou "" se não é peça de booster). */
export function destinoNetherite(/** @type {string} */ typeId) {
  const pedaco = pedacoDe(typeId);
  return pedaco ? `minecraft:netherite_${pedaco}` : "";
}

/** No modo "dormir", a peça só veste quem é booster. @returns {boolean} true se a peça deve ser tirada do corpo agora. */
export function deveDormir(/** @type {string} */ modo, /** @type {string} */ typeId, /** @type {boolean} */ ehBooster) {
  return modo === "dormir" && ehPecaBooster(typeId) && !ehBooster;
}
