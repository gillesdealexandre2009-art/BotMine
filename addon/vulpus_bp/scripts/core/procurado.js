// @ts-check
// Bônus de quem está "Procurado" (cabeça a prêmio alta): um pouco mais de XP e Caudas pelo tempo ativo, para a pessoa não querer perder a
// recompensa e para valer a pena a visibilidade. O bônus é uma PORCENTAGEM do que a pessoa já ganha jogando (não um valor fixo por hora), então
// não "imprime dinheiro parado": um amigo que paga a recompensa por ela só rende uma fração do que ela mesma já ganha.
// A Caçada (sistemas/cacada.js) diz qual é a porcentagem; aqui só fica o cálculo, sem importar nada dela (evita ciclo de import).

/** @type {(player: import("@minecraft/server").Player) => number} porcentagem de bônus (0 = nenhum) */
let provedor = () => 0;

/** @type {(player: import("@minecraft/server").Player) => number} faixa de Procurado (0 a 3) */
let provedorFaixa = () => 0;

/** @param {(player: import("@minecraft/server").Player) => number} fn */
export function registrarFaixaProcurado(fn) {
  provedorFaixa = fn;
}

/**
 * Faixa de Procurado (0 a 3) de quem está online. Falha do provedor = 0 (a diária nunca quebra por causa da Caçada).
 * @param {import("@minecraft/server").Player} player
 * @returns {number}
 */
export function faixaDoJogador(player) {
  try {
    const f = provedorFaixa(player);
    return Number.isFinite(f) ? Math.min(3, Math.max(0, Math.floor(f))) : 0;
  } catch {
    return 0;
  }
}

/** @type {Map<string, number>} pedaço fracionário que sobrou do bônus de cada pessoa e tipo (para o bônus pequeno não se perder no arredondamento) */
const sobras = new Map();

/** @param {(player: import("@minecraft/server").Player) => number} fn */
export function registrarBonusProcurado(fn) {
  provedor = fn;
}

/**
 * Bônus inteiro (≥ 0) a somar a `base`. Frações se acumulam por pessoa até virar 1.
 * @param {import("@minecraft/server").Player} player
 * @param {number} base  o que a pessoa já ganharia
 * @param {"xp" | "caudas"} tipo
 * @returns {number}
 */
export function bonusProcurado(player, base, tipo) {
  let pct = 0;
  try {
    pct = provedor(player);
  } catch {
    pct = 0;
  }
  if (!(pct > 0) || !(base > 0)) return 0;
  const chave = `${player.id}|${tipo}`;
  const total = (sobras.get(chave) ?? 0) + (base * pct) / 100;
  const inteiro = Math.floor(total);
  sobras.set(chave, total - inteiro);
  return inteiro;
}

/** Esquece as sobras de quem saiu. @param {string} id */
export function esquecerProcurado(id) {
  sobras.delete(`${id}|xp`);
  sobras.delete(`${id}|caudas`);
}

/**
 * Faixa de "Procurado" pelo valor da cabeça: 0 (nenhuma) a 3.
 * @param {number} valor
 * @param {{ procuradoLigado: boolean, procuradoFaixa1: number, procuradoFaixa2: number, procuradoFaixa3: number }} cfg
 * @returns {0 | 1 | 2 | 3}
 */
export function faixaDeProcurado(valor, cfg) {
  if (!cfg.procuradoLigado) return 0;
  if (valor >= cfg.procuradoFaixa3) return 3;
  if (valor >= cfg.procuradoFaixa2) return 2;
  if (valor >= cfg.procuradoFaixa1) return 1;
  return 0;
}
