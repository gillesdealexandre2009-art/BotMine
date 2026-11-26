// @ts-check
// OFICINA DA TORRE DO END: regras PURAS (sem o jogo) do espaço onde o Dono edita a torre e salva a nova. Os testes rodam isto direto no Node.
//  * A oficina é uma caixa grande (41 x 41 de base, 110 de altura) com chão de cimento branco, uma torre padrão no meio e espaço de sobra.
//  * Ao salvar, a torre é MEDIDA (menor caixa ímpar que cabe o que foi construído, centrada no meio) e os blocos de ar viram "sem bloco" (void da
//    estrutura): ao colocar a torre nas 10 posições o ar NÃO apaga a pedra do End do chão, a torre se enterra nela.
//  * O que não entra na torre: o chão da oficina (cimento branco) e a pedra do End do próprio chão (as camadas de baixo, `fundo`).

/** Medidas da oficina e da torre padrão. `fundo` = camadas de baixo, enterradas no chão. */
export const OFICINA = Object.freeze({ lado: 41, alto: 110, fundo: 3, alturaTorre: 72 });
/** Bloco do chão da oficina (nunca entra na torre salva). */
export const PISO = "minecraft:white_concrete";
export const PEDRA = "minecraft:end_stone";
export const OBSIDIANA = "minecraft:obsidian";
export const TOPO = "minecraft:bedrock";
/** Chave do mundo onde a oficina fica guardada. */
export const CHAVE_OFICINA = "vulpus:end_oficina";

/** @param {string | undefined} id */
export const eAr = (id) => !id || id === "minecraft:air" || id === "minecraft:cave_air" || id === "minecraft:void_air";

/**
 * Caixa da oficina: centro (cx, cz) e y0 = camada mais baixa.
 * @param {number} cx @param {number} cz @param {number} y0
 */
export function caixaDaOficina(cx, cz, y0) {
  const m = (OFICINA.lado - 1) / 2;
  return { x1: cx - m, x2: cx + m, z1: cz - m, z2: cz + m, y1: y0, y2: y0 + OFICINA.alto - 1 };
}

/**
 * Esse bloco entra na torre salva? ry = camada contada a partir do fundo da oficina (0 = a mais baixa).
 * @param {string | undefined} tipoId @param {number} ry
 */
export function entraNaTorre(tipoId, ry) {
  if (eAr(tipoId) || tipoId === PISO) return false;
  if (ry < OFICINA.fundo && tipoId === PEDRA) return false; // a pedra do End do próprio chão fica de fora
  return true;
}

/**
 * Do que foi achado (extremos dos blocos que entram), a torre a salvar: largura e comprimento ÍMPARES e centrados no meio da oficina.
 * @param {{ minY: number, maxY: number, maxDx: number, maxDz: number } | null} ext  distâncias do centro, em blocos
 * @returns {{ sx: number, sy: number, sz: number, camadaBase: number } | null}
 */
export function medir(ext) {
  if (!ext) return null;
  return { sx: 2 * ext.maxDx + 1, sz: 2 * ext.maxDz + 1, sy: ext.maxY - ext.minY + 1, camadaBase: ext.minY };
}

/**
 * Acumula um bloco nos extremos. Devolve o novo objeto (ou o mesmo, se o bloco não entra).
 * @param {{ minY: number, maxY: number, maxDx: number, maxDz: number } | null} ext @param {number} dx @param {number} ry @param {number} dz
 */
export function acumular(ext, dx, ry, dz) {
  const ax = Math.abs(dx), az = Math.abs(dz);
  if (!ext) return { minY: ry, maxY: ry, maxDx: ax, maxDz: az };
  if (ry < ext.minY) ext.minY = ry;
  if (ry > ext.maxY) ext.maxY = ry;
  if (ax > ext.maxDx) ext.maxDx = ax;
  if (az > ext.maxDz) ext.maxDz = az;
  return ext;
}

/** @typedef {{ x1: number, y1: number, z1: number, x2: number, y2: number, z2: number, bloco: string, soAr: boolean }} Preenchimento */

/**
 * A oficina inicial: chão de cimento branco (só onde é ar: nunca apaga a pedra do End), torre octogonal de obsidiana (9 de largura)
 * enterrada `fundo` camadas, e um bloco de bedrock no topo para o cristal.
 * @param {number} cx @param {number} cz @param {number} y0
 * @returns {Preenchimento[]}
 */
export function projetoDaOficina(cx, cz, y0) {
  const m = (OFICINA.lado - 1) / 2;
  const topo = y0 + OFICINA.alturaTorre - 1;
  /** @type {Preenchimento[]} */
  const lista = [{ x1: cx - m, y1: y0, z1: cz - m, x2: cx + m, y2: y0 + OFICINA.fundo - 1, z2: cz + m, bloco: PISO, soAr: true }];
  for (const [rx, rz] of /** @type {const} */ ([[4, 2], [2, 4], [3, 3]])) {
    lista.push({ x1: cx - rx, y1: y0, z1: cz - rz, x2: cx + rx, y2: topo, z2: cz + rz, bloco: OBSIDIANA, soAr: false });
  }
  lista.push({ x1: cx, y1: topo + 1, z1: cz, x2: cx, y2: topo + 1, z2: cz, bloco: TOPO, soAr: false });
  return lista;
}

/**
 * Pontos das arestas da caixa para mostrar com partículas (de `passo` em `passo` blocos): 4 pilares e os contornos de baixo e de cima.
 * @param {ReturnType<typeof caixaDaOficina>} c @param {number} passo
 */
export function pontosDaCaixa(c, passo = 4) {
  /** @type {{ x: number, y: number, z: number }[]} */
  const pts = [];
  for (let x = c.x1; x <= c.x2; x += passo) for (const y of [c.y1, c.y2 + 1]) for (const z of [c.z1, c.z2 + 1]) pts.push({ x, y, z });
  for (let z = c.z1; z <= c.z2; z += passo) for (const y of [c.y1, c.y2 + 1]) for (const x of [c.x1, c.x2 + 1]) pts.push({ x, y, z });
  for (let y = c.y1; y <= c.y2 + 1; y += passo) for (const x of [c.x1, c.x2 + 1]) for (const z of [c.z1, c.z2 + 1]) pts.push({ x, y, z });
  return pts;
}

/** A estrutura salva continua ímpar e dentro do limite de uma estrutura (64 x 256 x 64)? Devolve o motivo do problema, ou "". @param {{ sx: number, sy: number, sz: number } | null} m */
export function problemaDaMedida(m) {
  if (!m) return "A oficina está vazia: construa a torre antes de salvar (o chão de cimento branco e a pedra do End do chão não contam).";
  if (m.sx > 64 || m.sz > 64) return `A torre tem ${m.sx}x${m.sz} de base e passa de 64x64. Diminua a largura (o limite de uma estrutura é 64x256x64).`;
  if (m.sy > 256) return "A torre passa de 256 de altura.";
  return "";
}
