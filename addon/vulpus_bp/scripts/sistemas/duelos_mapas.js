// @ts-check
// Arenas de duelo v2: a dimensão própria (vazia) e os geradores dos 5 mapas. Cada "vaga" é uma arena num ponto fixo da dimensão, longe
// das outras; cada mapa existe em 2 vagas (10 duelos ao mesmo tempo). As arenas são montadas UMA vez pela staff e não mudam: no duelo
// ninguém quebra nem põe bloco, então não há "resetar a arena" (só se recolhem itens e flechas soltos).
//
// Desenho:
//  * área de luta de 43x43, chão liso e cobertura SIMÉTRICA nos dois eixos (nenhum lado leva vantagem);
//  * muro baixo e decorado + BARREIRA invisível até o alto: dá para ver o cenário de fora (arquibancada, cerejeiras, lava, montanhas)
//    sem poder sair nem jogar pérola por cima;
//  * luz invisível (light_block) no alto: tudo claro, sem tocha no caminho;
//  * nascimentos a 15 blocos do centro, em lados opostos, olhando um para o outro.
// Só fala com o Pincel (testável sem o jogo: tests/test_addon_duelos.py constrói tudo em memória e confere cada bloco e estado com a
// lista oficial do jogo; tools/duelos_previa.mjs + .py desenham as prévias em docs/previas/).

/** @typedef {import("./obras_pincel.js").Pincel} Pincel */

export const DIM_DUELOS = "vulpus:duelos";
/** Distância entre os centros das arenas (cada uma ocupa 69x69 com o cenário). */
export const PASSO = 128;
/** y do chão; a pessoa fica em y+1. */
export const CHAO = 100;
/** Meia largura jogável (dentro do muro). */
export const METADE = 21;
/** Altura da barreira (o muro visível é mais baixo). */
export const ALTURA_MURO = 14;
/** Abaixo disto a pessoa caiu da arena. */
export const Y_QUEDA = CHAO - 4;
/** Acima disto (pérola, vento) conta como fora da arena. */
export const Y_TETO = CHAO + ALTURA_MURO + 6;
const R = METADE + 1;
/** Até onde vai o cenário em volta. */
const FORA = R + 11;
const TOPO_LIMPEZA = CHAO + 26;

export const MAPAS = Object.freeze([
  { id: "coliseu", nome: "Coliseu Vulpino", desc: "Arena de arenito com arquibancadas, um sol no chão e colunas quebradas para se cobrir." },
  { id: "templo", nome: "Templo Kitsune", desc: "Pátio de pedra-negra com dois toriis vermelhos, lanternas de pedra e cerejeiras em volta." },
  { id: "ruinas", nome: "Ruínas da Floresta", desc: "Restos de uma torre no meio da mata: muros caídos e musgo. Muita cobertura para o arco." },
  { id: "forja", nome: "Forja do Nether", desc: "Salão de tijolo do Nether entre colunas de basalto, com rios de lava do lado de fora." },
  { id: "pico", nome: "Pico Gelado", desc: "Clareira de neve no alto da montanha, com pilares de gelo e pinheiros em volta." },
]);
export const COPIAS = 2;
export const VAGAS = MAPAS.length * COPIAS;

/** @param {number} vaga */
export const mapaDaVaga = (vaga) => MAPAS[vaga % MAPAS.length];

/** Vagas de um mapa. @param {string} mapaId */
export const vagasDoMapa = (mapaId) => Array.from({ length: VAGAS }, (_, i) => i).filter((i) => mapaDaVaga(i).id === mapaId);

/** Centro da arena da vaga. @param {number} vaga */
export const centro = (vaga) => ({ x: vaga * PASSO, y: CHAO, z: 0 });

/** Pontos de nascimento (A no oeste, B no leste) e o meio. @param {number} vaga */
export function nascimentos(vaga) {
  const c = centro(vaga);
  return {
    a: { x: c.x - 15 + 0.5, y: CHAO + 1, z: c.z + 0.5 },
    b: { x: c.x + 15 + 0.5, y: CHAO + 1, z: c.z + 0.5 },
    meio: { x: c.x + 0.5, y: CHAO + 1, z: c.z + 0.5 },
    camarote: { x: c.x + 0.5, y: CHAO + 12, z: c.z - 17.5 },
  };
}

/** A posição está dentro da área de luta da vaga? @param {number} vaga @param {{ x: number, y: number, z: number }} l */
export function dentroDaArena(vaga, l) {
  const c = centro(vaga);
  return Math.abs(l.x - (c.x + 0.5)) <= METADE + 0.6 && Math.abs(l.z - (c.z + 0.5)) <= METADE + 0.6 && l.y >= Y_QUEDA && l.y <= Y_TETO;
}

/** Retângulo para carregar (ticking area) durante a construção. @param {number} vaga */
export function areaDaVaga(vaga) {
  const c = centro(vaga);
  return { from: { x: c.x - FORA - 1, y: CHAO - 6, z: c.z - FORA - 1 }, to: { x: c.x + FORA + 1, y: TOPO_LIMPEZA, z: c.z + FORA + 1 } };
}

// ---------------------------------------------------------------------------------------------------- utilidades
/** Hash estável (para variar textura sem quebrar a simetria: chamado com |dx|, |dz|). @param {number} a @param {number} b */
const h = (a, b) => (((a * 73856093) ^ (b * 19349663)) >>> 0) % 997;

/** Preenche um volume grande em pedaços (o jogo recusa volumes enormes de uma vez). @param {Pincel} p */
function* encher(p, x1, y1, z1, x2, y2, z2, tipo) {
  for (let x = x1; x <= x2; x += 16) {
    for (let z = z1; z <= z2; z += 16) p.fill(x, y1, z, Math.min(x + 15, x2), y2, Math.min(z + 15, z2), tipo);
    yield;
  }
}

/**
 * Coloca nos 4 quadrantes espelhados (dx, dz), (-dx, dz), (dx, -dz), (-dx, -dz). Pontos repetidos (eixo) são colocados uma vez.
 * @param {(x: number, z: number) => void} f @param {number} cx @param {number} cz @param {number} dx @param {number} dz
 */
function espelhar(f, cx, cz, dx, dz) {
  const feitos = new Set();
  for (const [sx, sz] of [[1, 1], [-1, 1], [1, -1], [-1, -1]]) {
    const k = `${sx * dx},${sz * dz}`;
    if (feitos.has(k)) continue;
    feitos.add(k);
    f(cx + sx * dx, cz + sz * dz);
  }
}

/**
 * Bloco de cobertura 2x2 (ou maior) que cresce PARA FORA do centro (assim o espelho continua simétrico).
 * @param {Pincel} p @param {number} cx @param {number} cz @param {number} x @param {number} z @param {number} alt @param {string} tipo
 * @param {Record<string, string | number | boolean>} [estados] @param {number} [w] @param {number} [l]
 */
function cobertura(p, cx, cz, x, z, alt, tipo, estados, w = 2, l = 2) {
  const x2 = x + (x >= cx ? w - 1 : -(w - 1)), z2 = z + (z >= cz ? l - 1 : -(l - 1));
  p.fill(x, CHAO + 1, z, x2, CHAO + alt, z2, tipo, false, estados);
  return { x2, z2 };
}

/** Pilar 1x1 (de y0 por n blocos). @param {Pincel} p */
function coluna(p, x, z, y0, n, tipo, estados) {
  for (let y = y0; y < y0 + n; y++) p.set(x, y, z, tipo, estados);
}

/**
 * Base comum: limpa, faz o chão da luta, o chão do cenário, o muro decorado (com barreira por cima) e a luz invisível.
 * @param {Pincel} p @param {number} cx @param {number} cz
 * @param {{ chao: (adx: number, adz: number, dx: number, dz: number) => string, solo: string, sub: string, muro: (adx: number, adz: number, y: number) => string | null, alturaMuro: number }} t
 */
function* base(p, cx, cz, t) {
  yield* encher(p, cx - FORA - 1, CHAO - 6, cz - FORA - 1, cx + FORA + 1, TOPO_LIMPEZA, cz + FORA + 1, "minecraft:air");
  yield* encher(p, cx - FORA, CHAO - 4, cz - FORA, cx + FORA, CHAO - 1, cz + FORA, t.sub);
  // chão do cenário (fora do muro)
  yield* encher(p, cx - FORA, CHAO, cz - FORA, cx + FORA, CHAO, cz + FORA, t.solo);
  // chão da luta
  for (let dz = -METADE; dz <= METADE; dz++) {
    for (let dx = -METADE; dx <= METADE; dx++) p.set(cx + dx, CHAO, cz + dz, t.chao(Math.abs(dx), Math.abs(dz), dx, dz));
    if (dz % 4 === 0) yield;
  }
  // muro: anel em R, com o desenho do mapa até alturaMuro e barreira daí até o alto
  for (let i = -R; i <= R; i++) {
    for (const [x, z] of [[i, -R], [i, R], [-R, i], [R, i]]) {
      for (let y = 1; y <= t.alturaMuro; y++) {
        // onde o desenho do muro é mais baixo (ruínas), a fresta vira barreira: ninguém escapa por ali
        p.set(cx + x, CHAO + y, cz + z, t.muro(Math.abs(x), Math.abs(z), y) ?? "minecraft:barrier");
      }
      p.fill(cx + x, CHAO + t.alturaMuro + 1, cz + z, cx + x, CHAO + ALTURA_MURO, cz + z, "minecraft:barrier");
    }
    if (i % 8 === 0) yield;
  }
  // teto de barreira bem alto não é necessário (o limite de altura é conferido pelo script)
  for (let dz = -18; dz <= 18; dz += 6) for (let dx = -18; dx <= 18; dx += 6) p.set(cx + dx, CHAO + 9, cz + dz, "minecraft:light_block_15");
  yield;
}

// ---------------------------------------------------------------------------------------------------- 1. Coliseu Vulpino
/** @param {Pincel} p @param {number} cx @param {number} cz */
function* coliseu(p, cx, cz) {
  yield* base(p, cx, cz, {
    chao: (ax, az) => {
      const d = Math.hypot(ax, az);
      if (d <= 1.5) return "minecraft:gold_block";
      if (d <= 3.5) return "minecraft:chiseled_sandstone";
      // raios do sol: 8 direções
      if (d <= 9 && (ax === 0 || az === 0 || ax === az)) return "minecraft:orange_terracotta";
      if (d > 9.5 && d <= 10.5) return "minecraft:cut_sandstone";
      if (d > 17.5 && d <= 18.5) return "minecraft:cut_sandstone";
      return h(ax, az) % 7 === 0 ? "minecraft:sandstone" : "minecraft:smooth_sandstone";
    },
    solo: "minecraft:smooth_sandstone",
    sub: "minecraft:sandstone",
    alturaMuro: 3,
    muro: (ax, az, y) => (y === 3 ? "minecraft:chiseled_sandstone" : (ax + az) % 4 === 0 ? "minecraft:cut_sandstone" : "minecraft:smooth_sandstone"),
  });
  // colunas quebradas (cobertura), alturas diferentes mas espelhadas
  for (const [dx, dz, alt] of [[8, 8, 4], [13, 4, 2], [4, 13, 3]]) {
    espelhar((x, z) => {
      const { x2, z2 } = cobertura(p, cx, cz, x, z, alt, "minecraft:cut_sandstone");
      p.fill(x, CHAO + alt + 1, z, x2, CHAO + alt + 1, z2, alt >= 4 ? "minecraft:chiseled_sandstone" : "minecraft:sandstone_slab");
    }, cx, cz, dx, dz);
  }
  // muretas no eixo central (proteção para quem cruza o meio)
  for (const s of [-1, 1]) p.fill(cx - 2, CHAO + 1, cz + s * 7, cx + 2, CHAO + 1, cz + s * 7, "minecraft:sandstone_wall");
  yield;
  // arquibancada: degraus que sobem para fora, com assentos coloridos e colunas com lanternas
  for (let anel = 1; anel <= 8; anel++) {
    const r = R + anel;
    const alto = Math.ceil(anel * 1.3) + 2;
    for (let i = -r; i <= r; i++) {
      for (const [x, z] of [[i, -r], [i, r], [-r, i], [r, i]]) {
        // portões (sem arquibancada) atrás de cada nascimento
        if (Math.abs(z) <= 2 && Math.abs(x) === r && anel <= 6) continue;
        p.fill(cx + x, CHAO + 1, cz + z, cx + x, CHAO + alto - 1, cz + z, "minecraft:smooth_sandstone");
        p.set(cx + x, CHAO + alto, cz + z, anel % 2 === 0 ? "minecraft:red_carpet" : "minecraft:cut_sandstone");
      }
    }
    yield;
  }
  for (let i = -R - 8; i <= R + 8; i += 7) {
    for (const [x, z] of [[i, -(R + 9)], [i, R + 9], [-(R + 9), i], [R + 9, i]]) {
      coluna(p, cx + x, cz + z, CHAO + 1, 15, "minecraft:chiseled_sandstone");
      p.set(cx + x, CHAO + 16, cz + z, "minecraft:lantern");
    }
  }
  // arcos dos portões
  for (const s of [-1, 1]) {
    const x = cx + s * (R + 4);
    for (const dz of [-3, 3]) coluna(p, x, cz + dz, CHAO + 1, 7, "minecraft:chiseled_sandstone");
    p.fill(x, CHAO + 8, cz - 3, x, CHAO + 8, cz + 3, "minecraft:cut_sandstone");
    p.set(x, CHAO + 7, cz, "minecraft:lantern", { hanging: true });
  }
  yield;
}

// ---------------------------------------------------------------------------------------------------- 2. Templo Kitsune
/** Cerejeira: tronco com galhos e copa rosa (folhas persistentes, não secam). @param {Pincel} p */
function cerejeira(p, x, z, alt) {
  const tronco = { pillar_axis: "y" };
  coluna(p, x, z, CHAO + 1, alt, "minecraft:cherry_log", tronco);
  for (let dy = -1; dy <= 2; dy++) {
    const r = dy === 2 ? 1.6 : dy === -1 ? 2.2 : 3.2;
    for (let dz = -3; dz <= 3; dz++) for (let dx = -3; dx <= 3; dx++) {
      if (Math.hypot(dx, dz) > r || (dx === 0 && dz === 0 && dy < 1)) continue;
      p.set(x + dx, CHAO + alt + dy, z + dz, "minecraft:cherry_leaves", { persistent_bit: true });
    }
  }
  for (const [dx, dz] of [[2, 1], [-1, 2], [-2, -1], [1, -2]]) p.set(x + dx, CHAO + 1, z + dz, "minecraft:pink_petals");
}

/** Lanterna de pedra (tōrō): base, poste, lanterna e "telhado". @param {Pincel} p */
function lanternaDePedra(p, x, z) {
  p.set(x, CHAO + 1, z, "minecraft:polished_blackstone_bricks");
  p.set(x, CHAO + 2, z, "minecraft:polished_blackstone_wall");
  p.set(x, CHAO + 3, z, "minecraft:soul_lantern");
  p.set(x, CHAO + 4, z, "minecraft:polished_blackstone_brick_slab");
}

/** @param {Pincel} p @param {number} cx @param {number} cz */
function* templo(p, cx, cz) {
  yield* base(p, cx, cz, {
    chao: (ax, az) => {
      const d = Math.hypot(ax, az);
      if (d <= 2.5) return "minecraft:gilded_blackstone";
      if (d <= 4.5) return "minecraft:red_nether_brick";
      if (az <= 1 && ax >= 5) return "minecraft:red_nether_brick"; // caminho de cada nascimento até o centro
      if (Math.max(ax, az) >= METADE - 1) return "minecraft:polished_blackstone";
      return (ax + az) % 2 === 0 ? "minecraft:polished_blackstone_bricks" : "minecraft:cracked_polished_blackstone_bricks";
    },
    solo: "minecraft:moss_block",
    sub: "minecraft:blackstone",
    alturaMuro: 3,
    muro: (ax, az, y) => (y === 3 ? ((ax + az) % 3 === 0 ? "minecraft:gilded_blackstone" : "minecraft:polished_blackstone_brick_slab") : "minecraft:polished_blackstone_bricks"),
  });
  // dois toriis (x = ±9): pilares vermelhos, viga dupla e lanternas penduradas
  for (const s of [-1, 1]) {
    const x = cx + s * 9;
    for (const dz of [-3, 3]) coluna(p, x, cz + dz, CHAO + 1, 5, "minecraft:stripped_crimson_stem", { pillar_axis: "y" });
    p.fill(x, CHAO + 6, cz - 5, x, CHAO + 6, cz + 5, "minecraft:crimson_planks");
    p.set(x, CHAO + 7, cz - 5, "minecraft:crimson_slab");
    p.set(x, CHAO + 7, cz + 5, "minecraft:crimson_slab");
    p.fill(x, CHAO + 4, cz - 2, x, CHAO + 4, cz + 2, "minecraft:blackstone_slab");
    p.set(x, CHAO + 3, cz, "minecraft:soul_lantern", { hanging: true });
    yield;
  }
  // lanternas de pedra e blocos de cobertura (espelhados)
  for (const [dx, dz] of [[5, 7], [13, 11], [16, 4]]) espelhar((x, z) => lanternaDePedra(p, x, z), cx, cz, dx, dz);
  for (const [dx, dz] of [[3, 12], [11, 15]]) {
    espelhar((x, z) => p.fill(x, CHAO + 1, z, x, CHAO + 2, z + (z > cz ? 1 : -1), "minecraft:polished_blackstone_bricks"), cx, cz, dx, dz);
  }
  // altar no centro: um degrau baixo (não atrapalha a luta)
  p.set(cx, CHAO + 1, cz, "minecraft:polished_blackstone_brick_slab");
  yield;
  // cenário: cerejeiras e pagodes nos cantos
  for (const [dx, dz] of [[R + 5, 6], [R + 6, 17], [6, R + 5], [17, R + 7], [R + 8, R + 8]]) espelhar((x, z) => cerejeira(p, x, z, 5 + (h(dx, dz) % 2)), cx, cz, dx, dz);
  yield;
  for (const [sx, sz] of [[1, 1], [-1, 1], [1, -1], [-1, -1]]) {
    const x = cx + sx * (R + 3), z = cz + sz * (R + 3);
    coluna(p, x, z, CHAO + 1, 9, "minecraft:stripped_crimson_stem", { pillar_axis: "y" });
    for (const [y, r] of [[CHAO + 6, 2], [CHAO + 10, 1]]) p.fill(x - r, y, z - r, x + r, y, z + r, "minecraft:crimson_slab");
    p.set(x, CHAO + 9, z, "minecraft:soul_lantern");
  }
  yield;
}

// ---------------------------------------------------------------------------------------------------- 3. Ruínas da Floresta
/** Carvalho com copa arredondada. @param {Pincel} p */
function carvalho(p, x, z, alt) {
  coluna(p, x, z, CHAO + 1, alt, "minecraft:oak_log", { pillar_axis: "y" });
  for (let dy = -2; dy <= 1; dy++) {
    const r = dy === 1 ? 1.5 : dy === -2 ? 2.2 : 2.8;
    for (let dz = -3; dz <= 3; dz++) for (let dx = -3; dx <= 3; dx++) {
      if (Math.hypot(dx, dz) > r || (dx === 0 && dz === 0 && dy < 1)) continue;
      p.set(x + dx, CHAO + alt + dy, z + dz, h(dx + 9, dz + 9) % 5 === 0 ? "minecraft:azalea_leaves_flowered" : "minecraft:oak_leaves", { persistent_bit: true });
    }
  }
}

/** @param {Pincel} p @param {number} cx @param {number} cz */
function* ruinas(p, cx, cz) {
  yield* base(p, cx, cz, {
    chao: (ax, az) => {
      if (ax <= 1 || az <= 1) return h(ax, az) % 3 === 0 ? "minecraft:mossy_cobblestone" : "minecraft:cobblestone"; // trilhas em cruz
      const v = h(ax, az) % 9;
      if (v === 0 || v === 4) return "minecraft:moss_block";
      if (v === 2) return "minecraft:coarse_dirt";
      return "minecraft:grass_block";
    },
    solo: "minecraft:grass_block",
    sub: "minecraft:dirt",
    alturaMuro: 4,
    muro: (ax, az, y) => {
      const alto = 2 + (h(Math.min(ax, az), Math.max(ax, az)) % 3);
      if (y > alto) return null;
      return y === alto ? "minecraft:mossy_cobblestone" : h(ax + y, az) % 4 === 0 ? "minecraft:cracked_stone_bricks" : "minecraft:mossy_stone_bricks";
    },
  });
  // torre quebrada no centro: anel de raio 4 com 4 aberturas
  for (let dz = -4; dz <= 4; dz++) for (let dx = -4; dx <= 4; dx++) {
    const d = Math.hypot(dx, dz);
    if (d < 3.5 || d > 4.5 || Math.abs(dx) <= 1 || Math.abs(dz) <= 1) continue;
    const alto = 2 + (h(Math.abs(dx), Math.abs(dz)) % 3);
    p.fill(cx + dx, CHAO + 1, cz + dz, cx + dx, CHAO + alto, cz + dz, h(Math.abs(dx), Math.abs(dz)) % 2 ? "minecraft:mossy_stone_bricks" : "minecraft:cracked_stone_bricks");
  }
  yield;
  // muros caídos e pilares (espelhados)
  for (const [dx, dz, w, l, alt] of [[9, 6, 4, 1, 2], [13, 12, 1, 4, 3], [6, 15, 3, 1, 2], [17, 3, 1, 2, 1]]) {
    espelhar((x, z) => {
      const x2 = x + (x > cx ? w - 1 : -(w - 1)), z2 = z + (z > cz ? l - 1 : -(l - 1));
      p.fill(x, CHAO + 1, z, x2, CHAO + alt, z2, "minecraft:mossy_stone_bricks");
      p.fill(x, CHAO + alt + 1, z, x2, CHAO + alt + 1, z2, "minecraft:mossy_stone_brick_slab");
    }, cx, cz, dx, dz);
  }
  // samambaias e grama alta pelo chão (não atrapalham o golpe, só enfeitam)
  for (const [dx, dz] of [[7, 10], [11, 8], [15, 15], [3, 9], [10, 18], [18, 10]]) espelhar((x, z) => p.set(x, CHAO + 1, z, h(dx, dz) % 2 ? "minecraft:fern" : "minecraft:short_grass"), cx, cz, dx, dz);
  yield;
  // cenário: mata em volta
  for (const [dx, dz] of [[R + 4, 4], [R + 7, 13], [R + 3, 22], [5, R + 4], [15, R + 6], [R + 9, R + 8]]) espelhar((x, z) => carvalho(p, x, z, 5 + (h(dx, dz) % 3)), cx, cz, dx, dz);
  yield;
  for (const [dx, dz] of [[R + 2, 10], [10, R + 2], [R + 5, R + 2]]) espelhar((x, z) => p.set(x, CHAO + 1, z, "minecraft:azalea"), cx, cz, dx, dz);
  yield;
}

// ---------------------------------------------------------------------------------------------------- 4. Forja do Nether
/** @param {Pincel} p @param {number} cx @param {number} cz */
function* forja(p, cx, cz) {
  yield* base(p, cx, cz, {
    chao: (ax, az) => {
      const d = Math.hypot(ax, az);
      if (d <= 2.5) return "minecraft:shroomlight";
      if (d <= 5) return "minecraft:polished_blackstone";
      if (ax === az || ax <= 0 || az <= 0) return "minecraft:red_nether_brick";
      if (ax % 6 === 3 && az % 6 === 3) return "minecraft:shroomlight"; // luz embutida no chão (sem pisar em magma)
      return h(ax, az) % 5 === 0 ? "minecraft:cracked_nether_bricks" : "minecraft:nether_brick";
    },
    solo: "minecraft:blackstone",
    sub: "minecraft:netherrack",
    alturaMuro: 4,
    muro: (ax, az, y) => (y === 4 ? "minecraft:nether_brick_fence" : y === 3 && (ax + az) % 5 === 0 ? "minecraft:chiseled_nether_bricks" : "minecraft:nether_brick"),
  });
  // colunas de basalto (cobertura alta) e pilares baixos
  for (const [dx, dz, alt] of [[9, 9, 7], [14, 3, 3], [4, 14, 3]]) {
    espelhar((x, z) => {
      cobertura(p, cx, cz, x, z, alt, "minecraft:polished_basalt", { pillar_axis: "y" });
      if (alt >= 7) p.set(x, CHAO + alt + 1, z, "minecraft:soul_lantern");
    }, cx, cz, dx, dz);
  }
  for (const s of [-1, 1]) p.fill(cx - 3, CHAO + 1, cz + s * 6, cx + 3, CHAO + 1, cz + s * 6, "minecraft:nether_brick_fence");
  yield;
  // cenário: rios de lava em bacias fechadas (longe do alcance), basalto e fungos
  for (const s of [-1, 1]) {
    const z = cz + s * (R + 5);
    p.fill(cx - R, CHAO - 1, z - 1, cx + R, CHAO - 1, z + 1, "minecraft:blackstone");
    p.fill(cx - R, CHAO, z - 1, cx + R, CHAO, z + 1, "minecraft:lava");
    const x = cx + s * (R + 5);
    p.fill(x - 1, CHAO - 1, cz - R, x + 1, CHAO - 1, cz + R, "minecraft:blackstone");
    p.fill(x - 1, CHAO, cz - R, x + 1, CHAO, cz + R, "minecraft:lava");
  }
  yield;
  for (const [dx, dz, alt] of [[R + 9, 4, 9], [R + 8, 15, 12], [6, R + 9, 10], [16, R + 9, 8], [R + 9, R + 9, 14]]) {
    espelhar((x, z) => {
      p.fill(x, CHAO + 1, z, x + 1, CHAO + alt, z + 1, "minecraft:basalt", false, { pillar_axis: "y" });
      p.set(x, CHAO + alt + 1, z, "minecraft:magma");
    }, cx, cz, dx, dz);
  }
  for (const [dx, dz] of [[R + 2, 8], [8, R + 2], [R + 2, R + 2], [R + 3, 14]]) {
    espelhar((x, z) => {
      p.set(x, CHAO, z, "minecraft:crimson_nylium");
      p.set(x, CHAO + 1, z, h(dx, dz) % 2 ? "minecraft:crimson_fungus" : "minecraft:crimson_roots");
    }, cx, cz, dx, dz);
  }
  yield;
}

// ---------------------------------------------------------------------------------------------------- 5. Pico Gelado
/** Pinheiro em cone. @param {Pincel} p */
function pinheiro(p, x, z, alt) {
  coluna(p, x, z, CHAO + 1, alt, "minecraft:spruce_log", { pillar_axis: "y" });
  for (let dy = 2; dy <= alt + 1; dy++) {
    const r = Math.max(0.6, ((alt + 1 - dy) / alt) * 3.2);
    for (let dz = -3; dz <= 3; dz++) for (let dx = -3; dx <= 3; dx++) {
      if (Math.hypot(dx, dz) > r || (dx === 0 && dz === 0 && dy <= alt)) continue;
      p.set(x + dx, CHAO + dy, z + dz, "minecraft:spruce_leaves", { persistent_bit: true });
    }
  }
  p.set(x, CHAO + alt + 2, z, "minecraft:spruce_leaves", { persistent_bit: true });
}

/** @param {Pincel} p @param {number} cx @param {number} cz */
function* pico(p, cx, cz) {
  yield* base(p, cx, cz, {
    chao: (ax, az) => {
      const d = Math.hypot(ax, az);
      if (d <= 2.5) return "minecraft:calcite";
      if (d > 7.5 && d <= 8.5) return "minecraft:polished_diorite";
      return h(ax, az) % 6 === 0 ? "minecraft:calcite" : "minecraft:snow";
    },
    solo: "minecraft:snow",
    sub: "minecraft:stone",
    alturaMuro: 3,
    muro: (ax, az, y) => (y === 3 ? "minecraft:spruce_fence" : (ax + az) % 4 === 0 ? "minecraft:stripped_spruce_log" : "minecraft:spruce_planks"),
  });
  // pilares de gelo compactado e pilhas de toras (cobertura)
  for (const [dx, dz, alt] of [[8, 8, 4], [14, 5, 2], [5, 14, 2]]) {
    espelhar((x, z) => {
      const { x2, z2 } = cobertura(p, cx, cz, x, z, alt, "minecraft:packed_ice");
      p.fill(x, CHAO + alt + 1, z, x2, CHAO + alt + 1, z2, "minecraft:snow_layer");
    }, cx, cz, dx, dz);
  }
  for (const s of [-1, 1]) p.fill(cx - 2, CHAO + 1, cz + s * 11, cx + 2, CHAO + 1, cz + s * 11, "minecraft:stripped_spruce_log", false, { pillar_axis: "x" });
  // lanternas nas toras
  for (const s of [-1, 1]) p.set(cx, CHAO + 2, cz + s * 11, "minecraft:lantern");
  yield;
  // cenário: pinheiros e espinhos de gelo
  for (const [dx, dz] of [[R + 4, 5], [R + 6, 15], [5, R + 4], [15, R + 6], [R + 7, R + 6]]) espelhar((x, z) => pinheiro(p, x, z, 6 + (h(dx, dz) % 3)), cx, cz, dx, dz);
  yield;
  for (const [dx, dz, alt] of [[R + 9, 10, 11], [10, R + 9, 9], [R + 9, R + 9, 13]]) {
    espelhar((x, z) => {
      p.fill(x, CHAO + 1, z, x + 1, CHAO + alt - 3, z + 1, "minecraft:packed_ice");
      p.fill(x, CHAO + alt - 2, z, x, CHAO + alt, z, "minecraft:packed_ice");
    }, cx, cz, dx, dz);
  }
  yield;
}

const GERADORES = /** @type {Record<string, (p: Pincel, cx: number, cz: number) => Generator>} */ ({ coliseu, templo, ruinas, forja, pico });

/**
 * Constrói a arena da vaga (mapa pelo número da vaga).
 * @param {Pincel} p @param {number} vaga
 */
export function* construirArena(p, vaga) {
  const c = centro(vaga);
  yield* GERADORES[mapaDaVaga(vaga).id](p, c.x, c.z);
}
