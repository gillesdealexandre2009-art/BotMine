// @ts-check
// Arenas de duelo: a dimensão própria (vazia) e os geradores dos 3 mapas. Cada "vaga" é uma arena fechada de 45x45 num ponto fixo da
// dimensão, longe das outras. As arenas são montadas UMA vez pela staff e não mudam: dentro do duelo ninguém quebra nem põe bloco,
// então não existe "limpar a arena" entre duelos (só os itens e flechas soltos).
// Só fala com o Pincel (testável sem o jogo).

/** @typedef {import("./obras_pincel.js").Pincel} Pincel */

export const DIM_DUELOS = "vulpus:duelos";
export const VAGAS = 6;
/** Distância entre os centros das arenas (cada uma tem 45 de largura: sobra espaço para ninguém ver a vizinha). */
export const PASSO = 128;
/** y do chão; a pessoa fica em y+1. */
export const CHAO = 100;
/** Meia largura jogável (dentro do muro). */
export const METADE = 21;
export const ALTURA_MURO = 14;
/** Abaixo disto a pessoa caiu da arena. */
export const Y_QUEDA = CHAO - 4;
/** Acima disto (voo, pérola) conta como fora da arena. */
export const Y_TETO = CHAO + ALTURA_MURO + 8;

export const MAPAS = Object.freeze([
  { id: "coliseu", nome: "Coliseu" },
  { id: "templo", nome: "Templo Kitsune" },
  { id: "ruinas", nome: "Ruínas" },
]);

/** @param {number} vaga */
export const mapaDaVaga = (vaga) => MAPAS[vaga % MAPAS.length];

/** Centro da arena da vaga. @param {number} vaga */
export const centro = (vaga) => ({ x: vaga * PASSO, y: CHAO, z: 0 });

/** Pontos de nascimento (A no oeste, B no leste). @param {number} vaga */
export function nascimentos(vaga) {
  const c = centro(vaga);
  return { a: { x: c.x - 15 + 0.5, y: CHAO + 1, z: c.z + 0.5 }, b: { x: c.x + 15 + 0.5, y: CHAO + 1, z: c.z + 0.5 }, meio: { x: c.x + 0.5, y: CHAO + 1, z: c.z + 0.5 } };
}

/** A posição está dentro da arena da vaga? @param {number} vaga @param {{ x: number, y: number, z: number }} l */
export function dentroDaArena(vaga, l) {
  const c = centro(vaga);
  return Math.abs(l.x - (c.x + 0.5)) <= METADE + 0.5 && Math.abs(l.z - (c.z + 0.5)) <= METADE + 0.5 && l.y >= Y_QUEDA && l.y <= Y_TETO;
}

/** Retângulo para carregar (ticking area) durante a construção. @param {number} vaga */
export function areaDaVaga(vaga) {
  const c = centro(vaga);
  return { from: { x: c.x - METADE - 3, y: CHAO - 6, z: c.z - METADE - 3 }, to: { x: c.x + METADE + 3, y: CHAO + ALTURA_MURO + 4, z: c.z + METADE + 3 } };
}

/**
 * Base comum: limpa o volume, põe a camada de baixo, o chão e o muro (fechado, sem teto).
 * @param {Pincel} p @param {number} cx @param {number} cz @param {{ chao: (dx: number, dz: number) => string, muro: string, topo: string }} t
 */
function* base(p, cx, cz, t) {
  const R = METADE + 1;
  p.fill(cx - R - 1, CHAO - 5, cz - R - 1, cx + R + 1, CHAO + ALTURA_MURO + 3, cz + R + 1, "minecraft:air");
  yield;
  p.fill(cx - R, CHAO - 3, cz - R, cx + R, CHAO - 1, cz + R, "minecraft:stone_bricks");
  yield;
  for (let dz = -METADE; dz <= METADE; dz++) {
    for (let dx = -METADE; dx <= METADE; dx++) p.set(cx + dx, CHAO, cz + dz, t.chao(dx, dz));
    if (dz % 5 === 0) yield;
  }
  // muro de 1 bloco de espessura em volta, do chão até o topo
  p.fill(cx - R, CHAO, cz - R, cx + R, CHAO + ALTURA_MURO, cz - R, t.muro);
  p.fill(cx - R, CHAO, cz + R, cx + R, CHAO + ALTURA_MURO, cz + R, t.muro);
  p.fill(cx - R, CHAO, cz - R, cx - R, CHAO + ALTURA_MURO, cz + R, t.muro);
  p.fill(cx + R, CHAO, cz - R, cx + R, CHAO + ALTURA_MURO, cz + R, t.muro);
  p.fill(cx - R, CHAO + ALTURA_MURO, cz - R, cx + R, CHAO + ALTURA_MURO, cz - R, t.topo);
  p.fill(cx - R, CHAO + ALTURA_MURO, cz + R, cx + R, CHAO + ALTURA_MURO, cz + R, t.topo);
  p.fill(cx - R, CHAO + ALTURA_MURO, cz - R, cx - R, CHAO + ALTURA_MURO, cz + R, t.topo);
  p.fill(cx + R, CHAO + ALTURA_MURO, cz - R, cx + R, CHAO + ALTURA_MURO, cz + R, t.topo);
  yield;
}

/** Pilar de cobertura 2x2. @param {Pincel} p @param {number} x @param {number} z @param {number} alto @param {string} bloco @param {string} [topo] */
function pilar(p, x, z, alto, bloco, topo) {
  p.fill(x, CHAO + 1, z, x + 1, CHAO + alto, z + 1, bloco);
  if (topo) {
    p.set(x, CHAO + alto + 1, z, topo);
    p.set(x + 1, CHAO + alto + 1, z + 1, topo);
  }
}

/** @param {Pincel} p @param {number} cx @param {number} cz */
function* coliseu(p, cx, cz) {
  yield* base(p, cx, cz, {
    chao: (dx, dz) => {
      const d = Math.hypot(dx, dz);
      if (d <= 3.5) return "minecraft:gold_block";
      if (d > 7.5 && d <= 8.5) return "minecraft:polished_andesite";
      if (d > 15.5 && d <= 16.5) return "minecraft:cut_copper";
      return (dx + dz) % 2 === 0 ? "minecraft:stone_bricks" : "minecraft:cracked_stone_bricks";
    },
    muro: "minecraft:stone_bricks",
    topo: "minecraft:chiseled_stone_bricks",
  });
  for (const [dx, dz] of [[-9, -9], [8, -9], [-9, 8], [8, 8]]) {
    pilar(p, cx + dx, cz + dz, 4, "minecraft:polished_andesite", "minecraft:lantern");
    p.set(cx + dx, CHAO + 4, cz + dz, "minecraft:chiseled_stone_bricks");
  }
  // quatro tochas altas nos cantos do muro, só decoração
  for (const [dx, dz] of [[-21, -21], [21, -21], [-21, 21], [21, 21]]) p.set(cx + dx, CHAO + ALTURA_MURO + 1, cz + dz, "minecraft:lantern");
  yield;
}

/** @param {Pincel} p @param {number} cx @param {number} cz */
function* templo(p, cx, cz) {
  yield* base(p, cx, cz, {
    chao: (dx, dz) => {
      const d = Math.hypot(dx, dz);
      if (d <= 2.5) return "minecraft:gilded_blackstone";
      if (d <= 4.5) return "minecraft:red_nether_bricks";
      if (Math.max(Math.abs(dx), Math.abs(dz)) >= METADE - 1) return "minecraft:red_nether_bricks";
      return (dx + dz) % 2 === 0 ? "minecraft:polished_blackstone_bricks" : "minecraft:polished_blackstone";
    },
    muro: "minecraft:blackstone",
    topo: "minecraft:gilded_blackstone",
  });
  // dois "toriis" (pórticos) entre o centro e cada ponto de nascimento
  for (const sx of [-1, 1]) {
    const x = cx + sx * 8;
    for (const dz of [-4, 4]) p.fill(x, CHAO + 1, cz + dz, x, CHAO + 5, cz + dz, "minecraft:stripped_crimson_stem");
    p.fill(x, CHAO + 5, cz - 5, x, CHAO + 5, cz + 5, "minecraft:crimson_planks");
    p.fill(x, CHAO + 4, cz - 3, x, CHAO + 4, cz + 3, "minecraft:blackstone_slab");
    p.set(x, CHAO + 3, cz - 3, "minecraft:soul_lantern", { hanging: true });
    p.set(x, CHAO + 3, cz + 3, "minecraft:soul_lantern", { hanging: true });
    yield;
  }
  // blocos de cobertura nas laterais
  for (const [dx, dz] of [[-2, -12], [1, -12], [-2, 11], [1, 11]]) pilar(p, cx + dx, cz + dz, 3, "minecraft:polished_blackstone_bricks", "minecraft:soul_lantern");
  yield;
}

/** @param {Pincel} p @param {number} cx @param {number} cz */
function* ruinas(p, cx, cz) {
  yield* base(p, cx, cz, {
    chao: (dx, dz) => {
      const h = (dx * 7 + dz * 13 + dx * dz) % 9;
      if (h === 0 || h === 4) return "minecraft:mossy_cobblestone";
      if (h === 2) return "minecraft:coarse_dirt";
      return "minecraft:grass_block";
    },
    muro: "minecraft:mossy_stone_bricks",
    topo: "minecraft:mossy_cobblestone",
  });
  // paredes baixas e pilares espalhados: cobertura para o arco e para o corpo a corpo
  const paredes = [[-7, -6, 5, 1], [3, 5, 5, 1], [-1, -13, 1, 5], [-1, 9, 1, 5], [-12, 3, 1, 4], [11, -6, 1, 4]];
  for (const [dx, dz, w, l] of paredes) {
    p.fill(cx + dx, CHAO + 1, cz + dz, cx + dx + w - 1, CHAO + 3, cz + dz + l - 1, "minecraft:mossy_stone_bricks");
    p.fill(cx + dx, CHAO + 4, cz + dz, cx + dx + w - 1, CHAO + 4, cz + dz + l - 1, "minecraft:mossy_stone_brick_slab");
  }
  pilar(p, cx - 1, cz - 1, 5, "minecraft:mossy_cobblestone", "minecraft:lantern");
  yield;
}

const GERADORES = /** @type {Record<string, (p: Pincel, cx: number, cz: number) => Generator>} */ ({ coliseu, templo, ruinas });

/**
 * Constrói a arena da vaga (mapa pelo número da vaga).
 * @param {Pincel} p @param {number} vaga
 */
export function* construirArena(p, vaga) {
  const c = centro(vaga);
  yield* GERADORES[mapaDaVaga(vaga).id](p, c.x, c.z);
}
