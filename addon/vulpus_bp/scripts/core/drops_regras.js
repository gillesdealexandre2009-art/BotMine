// @ts-check
// Drops extras do servidor: regra PURA do sorteio (sistemas/blaze_polvora.js aplica no jogo).

/**
 * Sorteia um drop com chance em porcentagem (0 a 100). Valor inválido ou 0 = nunca; 100 ou mais = sempre.
 * @param {number} pct
 * @param {() => number} aleatorio  devolve de 0 (incluso) a 1 (excluso)
 * @returns {boolean}
 */
export function sortear(pct, aleatorio) {
  if (!Number.isFinite(pct) || pct <= 0) return false;
  if (pct >= 100) return true;
  return aleatorio() * 100 < pct;
}
