// @ts-check
// REPARO DAS OBRAS: regras PURAS (sem o jogo) de como guardar e refazer o que não deu para escrever porque o trecho do mundo não estava carregado.
// O pincel (obras_pincel.js) anota cada `set` que falhou num trecho descarregado e cada `fill` que tocou trecho descarregado (o jogo pula esse pedaço
// sem avisar). No fim da obra, obras.js agrupa o que faltou por trecho (chunk de 16x16), carrega um trecho de cada vez e refaz.

/** Máximo de operações guardadas para o reparo (passou disso, as outras só são contadas). */
export const MAX_PENDENTES = 40_000;

/**
 * @typedef {{ k: "set", x: number, y: number, z: number, tipo: string, estados?: Record<string, string | number | boolean> }} OpSet
 * @typedef {{ k: "fill", x1: number, y1: number, z1: number, x2: number, y2: number, z2: number, tipo: string, soAr: boolean, estados?: Record<string, string | number | boolean> }} OpFill
 * @typedef {OpSet | OpFill} Op
 */

/** @param {number} n */
export const chunkDe = (n) => Math.floor(n / 16);

/** Os chunks (cx, cz) que um preenchimento toca. @param {{ x1: number, z1: number, x2: number, z2: number }} f */
export function chunksDoVolume(f) {
  const out = [];
  for (let cx = chunkDe(Math.min(f.x1, f.x2)); cx <= chunkDe(Math.max(f.x1, f.x2)); cx++) {
    for (let cz = chunkDe(Math.min(f.z1, f.z2)); cz <= chunkDe(Math.max(f.z1, f.z2)); cz++) out.push({ cx, cz });
  }
  return out;
}

/** Caixa (x, z) de um chunk. @param {number} cx @param {number} cz */
export const caixaDoChunk = (cx, cz) => ({ x1: cx * 16, z1: cz * 16, x2: cx * 16 + 15, z2: cz * 16 + 15 });

/**
 * Divide as operações por chunk: cada `set` vai para o chunk dele; cada `fill` vira um pedaço por chunk que ele toca (recortado nesse chunk), para
 * carregar um chunk pequeno de cada vez (uma área de carga de 1 chunk é muito menos recusada que uma janela grande).
 * @param {Op[]} ops
 * @returns {Map<string, { cx: number, cz: number, ops: Op[] }>}
 */
export function dividirPorChunk(ops) {
  /** @type {Map<string, { cx: number, cz: number, ops: Op[] }>} */
  const mapa = new Map();
  const pegar = (/** @type {number} */ cx, /** @type {number} */ cz) => {
    const chave = `${cx},${cz}`;
    let g = mapa.get(chave);
    if (!g) mapa.set(chave, (g = { cx, cz, ops: [] }));
    return g;
  };
  for (const op of ops) {
    if (op.k === "set") {
      pegar(chunkDe(op.x), chunkDe(op.z)).ops.push(op);
      continue;
    }
    for (const { cx, cz } of chunksDoVolume(op)) {
      const c = caixaDoChunk(cx, cz);
      pegar(cx, cz).ops.push({
        ...op,
        x1: Math.max(Math.min(op.x1, op.x2), c.x1), x2: Math.min(Math.max(op.x1, op.x2), c.x2),
        z1: Math.max(Math.min(op.z1, op.z2), c.z1), z2: Math.min(Math.max(op.z1, op.z2), c.z2),
      });
    }
  }
  return mapa;
}

/**
 * Resumo para a mensagem final: quantas operações, quantos chunks e alguns exemplos de onde.
 * @param {Op[]} ops
 */
export function resumirPendentes(ops) {
  const chunks = dividirPorChunk(ops);
  const exemplos = [...chunks.values()].slice(0, 3).map((g) => `${g.cx * 16}, ${g.cz * 16}`);
  return { total: ops.length, chunks: chunks.size, exemplos };
}
