// @ts-check
// Calibração do item mostrado dentro das molduras (posição, giro, deslocamento e tamanho), feita pelo Dono dentro do jogo, ao vivo.
// Regras puras (sem Minecraft): faixas, padrões, leitura segura do que está guardado no mundo, migração e troca de versão.
// A animação do cliente (vulpus_rp/animations/moldura_item.animation.json) lê estas propriedades da entidade:
//   cx, cy, cz = posição do CENTRO do giro, em pixels (1/16 de bloco);  rx, ry, rz = giro em graus (em volta desse centro);
//   sg = sentido do giro ao clicar (1 ou -1);  ox, oy, oz = deslocamento do item dentro do giro (para o item ficar centrado nele);
//   esc = tamanho do item em % (100 = tamanho de segurar na mão).

/** Ordem fixa dos 11 valores de cada lado. */
export const NOMES = Object.freeze(["cx", "cy", "cz", "rx", "ry", "rz", "sg", "ox", "oy", "oz", "esc"]);

/** [mínimo, máximo] de cada valor (o mesmo das propriedades da entidade). */
export const FAIXAS = Object.freeze({
  cx: [-64, 64],
  cy: [-64, 64],
  cz: [-64, 64],
  rx: [-180, 180],
  ry: [-180, 180],
  rz: [-180, 180],
  sg: [-1, 1],
  ox: [-64, 64],
  oy: [-64, 64],
  oz: [-64, 64],
  esc: [10, 300],
});

/** Rótulos do formulário do Dono. */
export const ROTULOS = Object.freeze({
  cx: "Centro: esquerda(-) / direita(+) (px)",
  cy: "Centro: baixo(-) / cima(+) (px)",
  cz: "Centro: frente(-) / fundo da moldura(+) (px)",
  rx: "Giro X: inclinação (graus)",
  ry: "Giro Y: de lado (graus)",
  rz: "Giro Z: no plano da moldura (graus)",
  sg: "Sentido do giro ao clicar (1 ou -1)",
  ox: "Item no giro: esquerda(-) / direita(+) (px)",
  oy: "Item no giro: baixo(-) / cima(+) (px)",
  oz: "Item no giro: frente(-) / fundo(+) (px)",
  esc: "Tamanho do item (%)",
});

/** Os 3 lados em que a moldura pode estar presa. */
export const LADOS = Object.freeze(["Parede", "Chão", "Teto"]);

/** Padrão dos 3 lados: item pequeno (45%), no fundo da moldura, sem deslocamento. Ajustado pelo Dono no jogo. @type {readonly (readonly number[])[]} */
export const PADRAO = Object.freeze([
  Object.freeze([0, 0, 6, 0, 0, 0, 1, 0, 0, 0, 45]),
  Object.freeze([0, 0, 6, 0, 0, 0, 1, 0, 0, 0, 45]),
  Object.freeze([0, 0, 6, 0, 0, 0, 1, 0, 0, 0, 45]),
]);

export const VERSAO_MAX = 30000;
/** Formato guardado no mundo: 1 = 7 valores (antes de existir deslocamento e tamanho); 2 = 11 valores. */
export const FORMATO = 2;
/** Na migração do formato 1: o ponto de giro andou 6 px para o fundo, então o cz antigo diminui 6; o tamanho antigo (120%) vira 50%. */
const MIGRA_CZ = -6;
const MIGRA_ESC = 50;

/**
 * @param {unknown} n @param {number} min @param {number} max @param {number} padrao
 */
function inteiro(n, min, max, padrao) {
  const v = typeof n === "number" && Number.isFinite(n) ? Math.round(n) : padrao;
  return Math.max(min, Math.min(max, v));
}

/**
 * Onze valores válidos (inteiros dentro da faixa; o que faltar ou estiver ruim volta ao padrão do lado). O sentido nunca é 0.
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
 * Lê o que está guardado no mundo, sem confiar nele. Sem nada guardado: o padrão, na versão 1. Guardado no formato antigo (7 valores):
 * migra (mesma aparência de antes, só menor) e sobe a versão para as entidades já criadas receberem os valores novos.
 * @param {unknown} bruto
 * @returns {EstadoCalibracao}
 */
export function lerEstado(bruto) {
  const o = bruto && typeof bruto === "object" ? /** @type {any} */ (bruto) : {};
  let v = inteiro(o.v, 1, VERSAO_MAX, 1);
  const antigo = Array.isArray(o.lados) && o.s !== FORMATO;
  if (antigo) v = (v % VERSAO_MAX) + 1;
  const lados = [0, 1, 2].map((l) => {
    const bruta = Array.isArray(o.lados) ? o.lados[l] : undefined;
    if (!antigo || !Array.isArray(bruta)) return limparValores(bruta, l);
    const base = PADRAO[l] ?? PADRAO[0];
    const sete = limparValores([...bruta.slice(0, 7), 0, 0, 0, MIGRA_ESC], l);
    sete[2] = inteiro(sete[2] + MIGRA_CZ, FAIXAS.cz[0], FAIXAS.cz[1], base[2]);
    return sete;
  });
  return { v, lados };
}

/** O que vai para o mundo (com o formato). @param {EstadoCalibracao} e */
export const paraGuardar = (e) => ({ s: FORMATO, v: e.v, lados: e.lados });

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
