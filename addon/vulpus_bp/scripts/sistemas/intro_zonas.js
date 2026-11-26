// @ts-check
// Zonas da Introdução (onde a Kiza fala e onde a introdução termina): regras PURAS (sem o jogo), com teste em Node.
// Uma zona é um CÍRCULO (centro x, y, z e raio r) ou uma CAIXA de dois cantos (x1, y1, z1 até x2, y2, z2).

/** @typedef {{ x: number, y: number, z: number, r: number }} Circulo */
/** @typedef {{ x1: number, y1: number, z1: number, x2: number, y2: number, z2: number }} Caixa */
/** @typedef {Circulo | Caixa} Zona */

export const RAIO_MIN = 1;
export const RAIO_MAX = 8;
/** Até onde um lado da caixa pode ir (a Introdução não precisa de zona maior que isto). */
export const LADO_MAX = 64;

/** @param {unknown} z @returns {z is Caixa} */
export const eCaixa = (z) => !!z && typeof z === "object" && "x1" in z;

/** @param {unknown} v */
const num = (v) => typeof v === "number" && Number.isFinite(v);

/** Lê do que está guardado no mundo: círculo ou caixa válidos, ou undefined. @param {any} z @returns {Zona | undefined} */
export function lerZona(z) {
  if (!z || typeof z !== "object") return undefined;
  if (["x1", "y1", "z1", "x2", "y2", "z2"].every((k) => num(z[k]))) return { x1: z.x1, y1: z.y1, z1: z.z1, x2: z.x2, y2: z.y2, z2: z.z2 };
  if (["x", "y", "z", "r"].every((k) => num(z[k]))) return { x: z.x, y: z.y, z: z.z, r: z.r };
  return undefined;
}

/** O raio de um círculo é um inteiro de 1 a 8? @param {unknown} r */
export const raioValido = (r) => Number.isInteger(r) && /** @type {number} */ (r) >= RAIO_MIN && /** @type {number} */ (r) <= RAIO_MAX;

/** Dois cantos quaisquer viram a caixa ordenada (x1 ≤ x2 etc., em blocos inteiros). @param {{ x: number, y: number, z: number }} a @param {{ x: number, y: number, z: number }} b @returns {Caixa} */
export function normalizarCaixa(a, b) {
  const f = Math.floor;
  return {
    x1: Math.min(f(a.x), f(b.x)), y1: Math.min(f(a.y), f(b.y)), z1: Math.min(f(a.z), f(b.z)),
    x2: Math.max(f(a.x), f(b.x)), y2: Math.max(f(a.y), f(b.y)), z2: Math.max(f(a.z), f(b.z)),
  };
}

/** Tamanho da caixa em blocos (inclui os dois cantos). @param {Caixa} c */
export const tamanhoDaCaixa = (c) => ({ x: c.x2 - c.x1 + 1, y: c.y2 - c.y1 + 1, z: c.z2 - c.z1 + 1 });

/** A caixa cabe nos limites? Devolve o motivo do problema, ou "". @param {Caixa} c */
export function problemaDaCaixa(c) {
  const t = tamanhoDaCaixa(c);
  if (t.x > LADO_MAX || t.z > LADO_MAX) return `A zona passa de ${LADO_MAX} blocos de lado (tem ${t.x} x ${t.z}). Diminua.`;
  if (t.y > 32) return `A zona passa de 32 blocos de altura (tem ${t.y}). Diminua.`;
  return "";
}

/**
 * A pessoa está dentro da zona? Círculo: distância horizontal até o raio e até 4 blocos de diferença de altura. Caixa: dentro dos dois cantos
 * (o bloco do canto vai até o fim dele), com 1 bloco de folga embaixo e 2 em cima.
 * @param {{ x: number, y: number, z: number }} p @param {Zona} z
 */
export function dentroDaZona(p, z) {
  if (eCaixa(z)) return p.x >= z.x1 && p.x <= z.x2 + 1 && p.z >= z.z1 && p.z <= z.z2 + 1 && p.y >= z.y1 - 1 && p.y <= z.y2 + 2;
  return Math.hypot(p.x - z.x, p.z - z.z) <= z.r && Math.abs(p.y - z.y) <= 4;
}

/** Texto curto da zona para o status. @param {Zona | undefined} z @param {(p: { x: number, y: number, z: number }) => string} fmt */
export function descreverZona(z, fmt) {
  if (!z) return null;
  if (eCaixa(z)) {
    const t = tamanhoDaCaixa(z);
    return `caixa de ${fmt({ x: z.x1, y: z.y1, z: z.z1 })} até ${fmt({ x: z.x2, y: z.y2, z: z.z2 })} (${t.x}x${t.y}x${t.z})`;
  }
  return `${fmt(z)}, raio ${z.r}`;
}

/**
 * "10 64 -20", "10, 64, -20" ou "10,64,-20" → { x, y, z } (inteiros); null se não tem exatamente 3 números.
 * @param {string} texto
 */
export function lerCanto(texto) {
  const partes = String(texto ?? "").trim().replace(/,/g, " ").split(/\s+/).filter(Boolean);
  if (partes.length !== 3) return null;
  const n = partes.map((p) => (/^-?\d+(\.\d+)?$/.test(p) ? Math.floor(Number(p)) : NaN));
  return n.every(Number.isFinite) ? { x: n[0], y: n[1], z: n[2] } : null;
}

/**
 * Pontos para mostrar a zona com partículas (o dono vê): círculo = anel; caixa = contorno de baixo e 4 pilares nos cantos.
 * @param {Zona} z @param {number} [passo]
 */
export function pontosDoContorno(z, passo = 2) {
  /** @type {{ x: number, y: number, z: number }[]} */
  const pts = [];
  if (!eCaixa(z)) {
    for (let i = 0; i < 20; i++) {
      const a = (i / 20) * Math.PI * 2;
      pts.push({ x: z.x + Math.cos(a) * z.r, y: z.y + 0.1, z: z.z + Math.sin(a) * z.r });
    }
    return pts;
  }
  const y = z.y1 + 0.1;
  const x2 = z.x2 + 1, z2 = z.z2 + 1;
  for (let x = z.x1; x <= x2; x += passo) pts.push({ x, y, z: z.z1 }, { x, y, z: z2 });
  for (let zz = z.z1; zz <= z2; zz += passo) pts.push({ x: z.x1, y, z: zz }, { x: x2, y, z: zz });
  for (const [cx, cz] of [[z.x1, z.z1], [x2, z.z1], [z.x1, z2], [x2, z2]]) for (let k = 0; k < 3; k++) pts.push({ x: cx, y: y + k, z: cz });
  return pts;
}

/** Ponto central da zona (para teleportar o dono até ela). @param {Zona} z */
export function centroDaZona(z) {
  return eCaixa(z) ? { x: (z.x1 + z.x2 + 1) / 2, y: z.y1, z: (z.z1 + z.z2 + 1) / 2 } : { x: z.x, y: z.y, z: z.z };
}
