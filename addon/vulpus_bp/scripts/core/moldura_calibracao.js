// @ts-check
// Calibração do item mostrado dentro das molduras (posição e giro), feita pelo Dono dentro do jogo, ao vivo.
// Regras puras (sem Minecraft): faixas, padrões, leitura segura do que está guardado no mundo e troca de versão.
// A animação do cliente (vulpus_rp/animations/moldura_item.animation.json) lê estas propriedades da entidade:
//   cx, cy, cz = posição do item em pixels (1/16 de bloco); rx, ry, rz = giro em graus; sg = sentido do giro ao clicar (1 ou -1).

/** Ordem fixa dos 7 valores de cada lado. */
export const NOMES = Object.freeze(["cx", "cy", "cz", "rx", "ry", "rz", "sg"]);

/** [mínimo, máximo] de cada valor (o mesmo das propriedades da entidade). */
export const FAIXAS = Object.freeze({
  cx: [-64, 64],
  cy: [-64, 64],
  cz: [-64, 64],
  rx: [-180, 180],
  ry: [-180, 180],
  rz: [-180, 180],
  sg: [-1, 1],
});

/** Rótulos do formulário do Dono. */
export const ROTULOS = Object.freeze({
  cx: "Posição: esquerda(-) / direita(+) (px)",
  cy: "Posição: baixo(-) / cima(+) (px)",
  cz: "Posição: frente(-) / fundo da moldura(+) (px)",
  rx: "Giro X: inclinação (graus)",
  ry: "Giro Y: de lado (graus)",
  rz: "Giro Z: no plano da moldura (graus)",
  sg: "Sentido do giro ao clicar (1 ou -1)",
});

/** Os 3 lados em que a moldura pode estar presa. */
export const LADOS = Object.freeze(["Parede", "Chão", "Teto"]);

/** Padrão inicial dos 3 lados (o item um pouco para o fundo, onde fica o painel). Ajustado pelo Dono no jogo. @type {readonly (readonly number[])[]} */
export const PADRAO = Object.freeze([
  Object.freeze([0, 0, 12, 0, 0, 0, 1]),
  Object.freeze([0, 0, 12, 0, 0, 0, 1]),
  Object.freeze([0, 0, 12, 0, 0, 0, 1]),
]);

export const VERSAO_MAX = 30000;

/**
 * @param {unknown} n @param {number} min @param {number} max @param {number} padrao
 */
function inteiro(n, min, max, padrao) {
  const v = typeof n === "number" && Number.isFinite(n) ? Math.round(n) : padrao;
  return Math.max(min, Math.min(max, v));
}

/**
 * Sete valores válidos (inteiros dentro da faixa; o que faltar ou estiver ruim volta ao padrão do lado). O sentido nunca é 0.
 * @param {unknown} bruto @param {number} lado
 * @returns {number[]}
 */
export function limparValores(bruto, lado) {
  const base = PADRAO[lado] ?? PADRAO[0];
  const lista = Array.isArray(bruto) ? bruto : [];
  const saida = NOMES.map((nome, i) => inteiro(lista[i], FAIXAS[nome][0], FAIXAS[nome][1], base[i]));
  if (saida[6] === 0) saida[6] = 1;
  return saida;
}

/**
 * @typedef {{ v: number, lados: number[][] }} EstadoCalibracao  v = versão (sobe a cada mudança; as entidades comparam com ela)
 */

/**
 * Lê o que está guardado no mundo, sem confiar nele. Sem nada guardado: o padrão, na versão 1.
 * @param {unknown} bruto
 * @returns {EstadoCalibracao}
 */
export function lerEstado(bruto) {
  const o = bruto && typeof bruto === "object" ? /** @type {any} */ (bruto) : {};
  const v = inteiro(o.v, 1, VERSAO_MAX, 1);
  const lados = [0, 1, 2].map((l) => limparValores(Array.isArray(o.lados) ? o.lados[l] : undefined, l));
  return { v, lados };
}

/** Valores de um lado (0 parede, 1 chão, 2 teto). @param {EstadoCalibracao} estado @param {number} lado */
export const valoresDoLado = (estado, lado) => estado.lados[lado] ?? estado.lados[0];

/**
 * Novo estado com os valores de UM lado trocados e a versão acrescida (volta a 1 depois do máximo).
 * @param {EstadoCalibracao} estado @param {number} lado @param {unknown} valores
 * @returns {EstadoCalibracao}
 */
export function comLado(estado, lado, valores) {
  const lados = estado.lados.map((l, i) => (i === lado ? limparValores(valores, i) : l.slice()));
  return { v: (estado.v % VERSAO_MAX) + 1, lados };
}

/** Estado de fábrica com a versão acrescida (as entidades já ajustadas recebem o padrão). @param {EstadoCalibracao} estado @returns {EstadoCalibracao} */
export const restaurado = (estado) => ({ v: (estado.v % VERSAO_MAX) + 1, lados: [0, 1, 2].map((l) => limparValores(undefined, l)) });

/** As propriedades da entidade que valem para os valores de um lado. @param {number[]} valores @returns {Record<string, number>} */
export function propriedadesDe(valores) {
  /** @type {Record<string, number>} */
  const p = {};
  NOMES.forEach((nome, i) => {
    p[`vulpus:${nome}`] = valores[i];
  });
  return p;
}
