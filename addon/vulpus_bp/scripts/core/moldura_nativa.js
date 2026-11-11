// @ts-check
// Molduras NATIVAS da VULPUS: regras puras (sem Minecraft). A moldura é a do jogo (`minecraft:frame`); a VULPUS põe por cima uma "pele"
// (entidade fina) com a borda e o fundo do tema. A invisível é a `minecraft:glow_frame` (o resource pack a esconde), com uma entidade-marcador
// transparente (pele 0) só para o script saber que ela é da VULPUS.

/** Faces da moldura. O índice é o `facing_direction` do jogo (para onde a moldura olha; o apoio fica do lado oposto). */
export const FACES = Object.freeze(["down", "up", "north", "south", "west", "east"]);

/** Vetor que sai do apoio em direção a quem olha a moldura, por face. @type {Readonly<Record<string, readonly number[]>>} */
export const FRENTE = Object.freeze({
  down: Object.freeze([0, -1, 0]),
  up: Object.freeze([0, 1, 0]),
  north: Object.freeze([0, 0, -1]),
  south: Object.freeze([0, 0, 1]),
  west: Object.freeze([-1, 0, 0]),
  east: Object.freeze([1, 0, 0]),
});

export const ID_MOLDURA = "minecraft:frame";
export const ID_MOLDURA_BRILHANTE = "minecraft:glow_frame";

/** É uma moldura nativa do jogo? @param {string | undefined} id */
export const ehNativa = (id) => id === ID_MOLDURA || id === ID_MOLDURA_BRILHANTE;

/** `facing_direction` de uma face (−1 se não for face de moldura). @param {string} face */
export const facingDe = (face) => FACES.indexOf(face);

/** Tipo da entidade-pele de uma face. @param {string} face */
export const entidadeDaPele = (face) => `vulpus:moldura_pele_${face}`;

/** Todos os tipos de pele (uma por face). */
export const TIPOS_DE_PELE = Object.freeze(FACES.map(entidadeDaPele));

/**
 * Marca da pele que pertence a UM bloco (para achar de novo a pele de uma moldura).
 * @param {string} dimId @param {number} x @param {number} y @param {number} z
 */
export const tagDaPele = (dimId, x, y, z) => `vulpus:mp:${String(dimId).replace("minecraft:", "")}:${Math.floor(x)},${Math.floor(y)},${Math.floor(z)}`;

/**
 * Mapas entre o item vendido (`vulpus:moldura_<estilo>`) e o estilo: 1..13 = peles; 0 = invisível.
 * @param {readonly { id: string, estilo: number }[]} catalogo @param {string} idInvisivel
 */
export function mapasDeEstilo(catalogo, idInvisivel) {
  /** @type {Map<string, number>} */
  const idParaEstilo = new Map(catalogo.map((m) => [m.id, m.estilo]));
  idParaEstilo.set(idInvisivel, 0);
  /** @type {Map<number, string>} */
  const estiloParaId = new Map([...idParaEstilo].map(([id, estilo]) => [estilo, id]));
  return { idParaEstilo, estiloParaId };
}

/** Tipo nativo em que o estilo vira (0 = invisível = a brilhante). @param {number} estilo */
export const nativoDoEstilo = (estilo) => (estilo === 0 ? ID_MOLDURA_BRILHANTE : ID_MOLDURA);

/**
 * Comando que coloca a moldura nativa no lugar do bloco da VULPUS.
 * @param {number} x @param {number} y @param {number} z @param {number} estilo @param {string} face
 * @returns {string | undefined} undefined se a face não existe
 */
export function comandoDeColocar(x, y, z, estilo, face) {
  const facing = facingDe(face);
  if (facing < 0) return undefined;
  return `setblock ${Math.floor(x)} ${Math.floor(y)} ${Math.floor(z)} ${nativoDoEstilo(estilo)} ["facing_direction"=${facing}]`;
}

/** Distância, em pixels, do centro do bloco até o fundo da PELE: 0,12 px à frente do fundo da moldura nativa (7,45; no teto 7,35), para as duas texturas não brigarem no mesmo plano. @param {string} face */
export const profundidadeDoFundo = (face) => (face === "down" ? 7.23 : 7.33);

/**
 * Onde a pele nasce: o fundo da moldura nativa. A geometria da pele é centrada nesse ponto, então a posição não depende de como o jogo gira as entidades.
 * @param {{ x: number, y: number, z: number }} pos posição do bloco @param {string} face
 * @returns {{ x: number, y: number, z: number } | undefined}
 */
export function posicaoDaPele(pos, face) {
  const f = FRENTE[face];
  if (!f) return undefined;
  const d = profundidadeDoFundo(face) / 16;
  return { x: Math.floor(pos.x) + 0.5 - f[0] * d, y: Math.floor(pos.y) + 0.5 - f[1] * d, z: Math.floor(pos.z) + 0.5 - f[2] * d };
}

/**
 * Onde fica o apoio de uma moldura (o bloco onde ela está presa).
 * @param {{ x: number, y: number, z: number }} pos @param {string} face
 * @returns {{ x: number, y: number, z: number } | undefined}
 */
export function apoioDe(pos, face) {
  const f = FRENTE[face];
  return f ? { x: pos.x - f[0], y: pos.y - f[1], z: pos.z - f[2] } : undefined;
}
