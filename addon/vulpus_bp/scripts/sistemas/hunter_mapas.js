// @ts-check
// THE HUNTER: geradores do LOBBY e da FLORESTA e os pontos de cada vaga. Só fala com o Pincel (testável sem o jogo:
// tools/hunter_previa.mjs constrói tudo em memória, confere cada bloco e estado com a lista oficial e grava a prévia).
// O lobby e as florestas são montados UMA vez pelo dono; na partida só se refazem as lanternas e o portão (lanternasMarcar / portao*).
//
// Paleta (60-30-10): lobby = ardósia escura (60) + carvalho-escuro e musgo (30) + vermelho e ciano (10, as cabines);
// floresta = musgo/grama e pinheiros (60), troncos escuros e pedra (30), luz de lanterna ciano e vermelho do portão (10).
import { CHAO, centroDaVaga, METADE, SALAS, sorteador } from "../core/hunter_regras.js";
import { arbusto, betula, carvalho, carvalhoEscuro, pedregulho, pinheiro, troncoCaido } from "./obras_arvores.js";

/** @typedef {import("./obras_pincel.js").Pincel} Pincel */
/** @typedef {{ x: number, y: number, z: number }} Ponto */

// ============================================================================================================== LOBBY
/** Meia largura do salão do lobby (interior 41x41) e altura do teto. */
export const LOBBY_R = 20;
const TETO = CHAO + 12;
const ARDOSIA = ["minecraft:deepslate_bricks", "minecraft:deepslate_bricks", "minecraft:deepslate_tiles", "minecraft:cracked_deepslate_bricks"];

/** Cabines: onde fica cada sala no lobby (pad 3x3 onde se fica para ficar "pronto"). Oeste = SOLO (ciano), leste = CAÇADA (vermelho). */
export const CABINES = Object.freeze(
  SALAS.map((s, i) => {
    const solo = s.modo === "solo";
    const idx = solo ? i : i - 2; // posição dentro da fileira
    const z = solo ? (idx === 0 ? -7 : 7) : [-12, 0, 12][idx];
    const x = solo ? -LOBBY_R + 3 : LOBBY_R - 3;
    return { sala: s.id, x, z, lado: solo ? -1 : 1, solo };
  }),
);

/** Onde a pessoa nasce ao chegar no lobby, e a faixa da saída (volta ao Arcade). */
export const LOBBY_PONTOS = Object.freeze({
  chegada: { x: 0.5, y: CHAO + 1, z: -LOBBY_R + 5.5 },
  saida: { x1: -2, x2: 2, z1: -LOBBY_R, z2: -LOBBY_R + 2 },
  centro: { x: 0.5, y: CHAO + 6, z: 0.5 },
});

/** Escolha de bloco por peso estável (sem Math.random: a obra sai igual todas as vezes). @param {string[]} lista @param {number} a @param {number} b */
const mistura = (lista, a, b) => lista[(((a * 73856093) ^ (b * 19349663)) >>> 0) % lista.length];

/** Preenche em pedaços de 16 (o jogo recusa volumes enormes). @param {Pincel} p */
function* encher(p, x1, y1, z1, x2, y2, z2, tipo) {
  for (let x = x1; x <= x2; x += 16) {
    for (let z = z1; z <= z2; z += 16) p.fill(x, y1, z, Math.min(x + 15, x2), y2, Math.min(z + 15, z2), tipo);
    yield;
  }
}

/** Uma cabine: nicho de 7 de largura por 5 de fundo, pad 3x3 colorido, lanternas e arco de entrada. @param {Pincel} p @param {{ x: number, z: number, lado: number, solo: boolean }} c */
function cabine(p, c) {
  const { x: cx, z: cz, lado, solo } = c;
  const lume = solo ? "minecraft:soul_lantern" : "minecraft:lantern";
  const pad = solo ? "minecraft:light_blue_concrete" : "minecraft:red_concrete";
  const borda = solo ? "minecraft:cyan_terracotta" : "minecraft:crimson_planks";
  const fundoX = cx + lado * 2; // parede do fundo do nicho (junto à parede do salão)
  // piso do nicho e o pad 3x3
  p.fill(Math.min(cx - 2, cx + 2), CHAO, cz - 3, Math.max(cx - 2, cx + 2), CHAO, cz + 3, "minecraft:polished_blackstone");
  p.fill(cx - 1, CHAO, cz - 1, cx + 1, CHAO, cz + 1, pad);
  for (let d = -2; d <= 2; d++) {
    p.set(cx + d, CHAO, cz - 2, borda);
    p.set(cx + d, CHAO, cz + 2, borda);
    p.set(cx - 2, CHAO, cz + d, borda);
    p.set(cx + 2, CHAO, cz + d, borda);
  }
  // fundo e laterais do nicho (mais alto que o salão: 6)
  p.fill(fundoX, CHAO + 1, cz - 3, fundoX, CHAO + 6, cz + 3, "minecraft:polished_deepslate");
  p.fill(cx - 2, CHAO + 1, cz - 3, cx + 2, CHAO + 6, cz - 3, "minecraft:deepslate_bricks");
  p.fill(cx - 2, CHAO + 1, cz + 3, cx + 2, CHAO + 6, cz + 3, "minecraft:deepslate_bricks");
  p.fill(cx - 2, CHAO + 6, cz - 3, cx + 2, CHAO + 6, cz + 3, "minecraft:stripped_dark_oak_log");
  // vitral no fundo (luz atrás do vitral) e lanternas nos cantos do nicho
  p.fill(fundoX, CHAO + 2, cz - 1, fundoX, CHAO + 4, cz + 1, solo ? "minecraft:light_blue_stained_glass" : "minecraft:red_stained_glass");
  p.fill(fundoX + lado, CHAO + 2, cz - 1, fundoX + lado, CHAO + 4, cz + 1, "minecraft:sea_lantern");
  for (const dz of [-2, 2]) p.set(cx + lado, CHAO + 3, cz + dz, lume, { hanging: false });
  // arco de entrada (do lado do salão): dois pilares de carvalho-escuro e viga
  const frente = cx - lado * 3;
  for (const dz of [-3, 3]) p.fill(frente, CHAO + 1, cz + dz, frente, CHAO + 5, cz + dz, "minecraft:stripped_dark_oak_log");
  p.fill(frente, CHAO + 5, cz - 3, frente, CHAO + 5, cz + 3, "minecraft:dark_oak_planks");
  p.fill(frente, CHAO + 6, cz - 3, frente, CHAO + 6, cz + 3, "minecraft:crimson_planks");
  p.set(frente, CHAO + 4, cz - 2, lume, { hanging: true });
  p.set(frente, CHAO + 4, cz + 2, lume, { hanging: true });
  // fecha o resto do nicho no teto
  p.fill(Math.min(cx - 2, cx + 2), CHAO + 7, cz - 3, Math.max(cx - 2, cx + 2), CHAO + 7, cz + 3, "minecraft:deepslate_tiles");
}

/**
 * O lobby: salão de ardósia escura com cinco cabines (2 SOLO a oeste, 3 CAÇADA a leste), monólito verde no centro, entrada/saída ao norte.
 * @param {Pincel} p
 */
export function* construirLobby(p) {
  const R = LOBBY_R;
  yield* encher(p, -R - 3, CHAO - 4, -R - 3, R + 3, TETO + 4, R + 3, "minecraft:air");
  yield* encher(p, -R - 2, CHAO - 4, -R - 2, R + 2, CHAO - 1, R + 2, "minecraft:deepslate");
  // piso: xadrez discreto de ladrilho e ardósia polida, com um anel de carvalho-escuro e um círculo de musgo no centro
  for (let z = -R; z <= R; z++) {
    for (let x = -R; x <= R; x++) {
      const d = Math.hypot(x, z);
      let b = (x + z) % 2 === 0 ? "minecraft:deepslate_tiles" : "minecraft:polished_deepslate";
      if (d < 6.5) b = d < 4.5 ? "minecraft:moss_block" : "minecraft:mossy_stone_bricks";
      else if (d >= 12.5 && d < 13.5) b = "minecraft:dark_oak_planks";
      p.set(x, CHAO, z, b);
    }
    if (z % 4 === 0) yield;
  }
  // paredes (3 camadas: fundo recuado, plano de ladrilho, pilares salientes) e teto
  for (let i = -R - 1; i <= R + 1; i++) {
    for (const [x, z] of [[i, -R - 1], [i, R + 1], [-R - 1, i], [R + 1, i]]) {
      for (let y = CHAO + 1; y <= TETO; y++) p.set(x, y, z, mistura(ARDOSIA, x + y, z));
    }
    if (i % 4 === 0) yield;
  }
  yield* encher(p, -R - 1, TETO + 1, -R - 1, R + 1, TETO + 1, R + 1, "minecraft:deepslate_tiles");
  // pilares salientes a cada 5 blocos, com lanterna pendurada no alto
  for (let i = -R + 4; i <= R - 4; i += 5) {
    for (const [x, z] of [[i, -R], [i, R]]) {
      p.fill(x, CHAO + 1, z, x, TETO - 1, z, "minecraft:stripped_dark_oak_log");
      p.set(x, TETO - 2, z + (z < 0 ? 1 : -1), "minecraft:lantern", { hanging: false });
    }
  }
  // vigas do teto (carvalho-escuro) e lanternas penduradas em correntes
  for (let z = -R + 5; z <= R - 5; z += 10) {
    p.fill(-R, TETO, z, R, TETO, z, "minecraft:dark_oak_planks");
    for (let x = -R + 5; x <= R - 5; x += 10) {
      p.set(x, TETO - 1, z, "minecraft:iron_chain", { pillar_axis: "y" });
      p.set(x, TETO - 2, z, "minecraft:iron_chain", { pillar_axis: "y" });
      p.set(x, TETO - 3, z, "minecraft:lantern", { hanging: true });
    }
  }
  // janelas altas de vidro verde na parede sul (luz atrás do vitral)
  for (let x = -14; x <= 14; x += 7) {
    p.fill(x - 1, CHAO + 4, R + 1, x + 1, CHAO + 9, R + 1, "minecraft:green_stained_glass");
    p.fill(x - 1, CHAO + 4, R + 2, x + 1, CHAO + 9, R + 2, "minecraft:sea_lantern");
  }
  // monólito central: pilar de ardósia com um "olho" vermelho no alto e luzes verdes no pé (ponto focal)
  p.fill(-1, CHAO + 1, -1, 1, CHAO + 1, 1, "minecraft:polished_blackstone");
  p.fill(0, CHAO + 2, 0, 0, CHAO + 7, 0, "minecraft:polished_deepslate");
  p.fill(-1, CHAO + 2, 0, 1, CHAO + 2, 0, "minecraft:deepslate_bricks");
  p.fill(0, CHAO + 2, -1, 0, CHAO + 2, 1, "minecraft:deepslate_bricks");
  p.set(0, CHAO + 8, 0, "minecraft:shroomlight");
  p.set(0, CHAO + 9, 0, "minecraft:crying_obsidian");
  for (const [dx, dz] of [[2, 2], [-2, 2], [2, -2], [-2, -2]]) {
    p.set(dx, CHAO + 1, dz, "minecraft:moss_carpet");
    p.set(dx, CHAO + 2, dz, "minecraft:soul_lantern", { hanging: false });
  }
  yield;
  // as cabines
  for (const c of CABINES) cabine(p, c);
  // porta de saída ao norte (volta ao Arcade): arco de carvalho-escuro com cortina de ciano
  const zN = -R;
  for (const x of [-3, 3]) p.fill(x, CHAO + 1, zN, x, CHAO + 5, zN, "minecraft:stripped_dark_oak_log");
  p.fill(-3, CHAO + 6, zN, 3, CHAO + 6, zN, "minecraft:dark_oak_planks");
  p.fill(-2, CHAO + 1, zN, 2, CHAO + 5, zN, "minecraft:cyan_stained_glass");
  p.fill(-2, CHAO + 1, zN - 1, 2, CHAO + 5, zN - 1, "minecraft:sea_lantern");
  p.set(-3, CHAO + 4, zN + 1, "minecraft:soul_lantern", { hanging: true });
  p.set(3, CHAO + 4, zN + 1, "minecraft:soul_lantern", { hanging: true });
  // luz escondida: nada fica no escuro (ninguém nasce mob aqui, é só conforto)
  for (let z = -R + 3; z <= R - 3; z += 6) for (let x = -R + 3; x <= R - 3; x += 6) p.set(x, CHAO + 9, z, "minecraft:light_block_12");
  yield;
}

// ============================================================================================================== FLORESTA
const NASCEDOURO_R = 34; // raio dos pontos de nascimento das presas
const POSTE_R = 27; // raio dos postes de lanterna
const PRACA_R = 9; // praça central (chão liso)

/** Altura do relevo (0 a 2) numa posição RELATIVA ao centro da arena: ondulação suave, praça central lisa. @param {number} dx @param {number} dz */
export function relevo(dx, dz) {
  const d = Math.hypot(dx, dz);
  if (d < PRACA_R + 3) return 0;
  const v = 1 + 0.9 * Math.sin(dx / 8.3 + 1.1) * Math.cos(dz / 10.7 - 0.4) + 0.5 * Math.sin((dx + dz) / 6.1);
  return Math.max(0, Math.min(2, Math.round(v)));
}

/** @param {number} vaga */
export function chaoDaVaga(vaga) {
  const c = centroDaVaga(vaga);
  return { cx: c.x, cz: c.z, y: (dx, dz) => CHAO + relevo(dx, dz) };
}

/**
 * Os pontos da arena de uma vaga (em coordenadas do mundo): nascimentos das presas, postes, portão, câmara de fuga e monstro.
 * @param {number} vaga
 */
export function pontosDaVaga(vaga) {
  const { cx, cz, y } = chaoDaVaga(vaga);
  /** @param {number} dx @param {number} dz @returns {Ponto} */
  const pt = (dx, dz) => ({ x: cx + dx, y: y(dx, dz), z: cz + dz });
  const nasc = Array.from({ length: 5 }, (_, i) => {
    const a = (i / 5) * Math.PI * 2 + 0.6;
    return pt(Math.round(Math.cos(a) * NASCEDOURO_R), Math.round(Math.sin(a) * NASCEDOURO_R));
  });
  const postes = Array.from({ length: 8 }, (_, i) => {
    const a = (i / 8) * Math.PI * 2 + Math.PI / 8;
    return pt(Math.round(Math.cos(a) * POSTE_R), Math.round(Math.sin(a) * POSTE_R));
  });
  const portao = { arco: pt(0, -3), camara: pt(0, -9), barras: [-2, -1, 0, 1, 2].map((dx) => pt(dx, -3)) };
  return { centro: pt(0, 0), nascimentos: nasc, postes, portao, monstro: pt(0, 8), camarote: { x: cx + 0.5, y: CHAO + 28, z: cz + 0.5 } };
}

/** Os dois lados da arena em coordenadas do mundo (para `dentro`). @param {number} vaga */
export function caixaDaVaga(vaga) {
  const c = centroDaVaga(vaga);
  return { x1: c.x - METADE - 1, x2: c.x + METADE + 1, z1: c.z - METADE - 1, z2: c.z + METADE + 1, y1: CHAO - 6, y2: CHAO + 40 };
}

/** @param {number} vaga */
export function areaDaVaga(vaga) {
  const c = centroDaVaga(vaga);
  const F = METADE + 12;
  return { from: { x: c.x - F, y: CHAO - 6, z: c.z - F }, to: { x: c.x + F, y: CHAO + 40, z: c.z + F } };
}

/** Marca (ou apaga) as lanternas dos postes sorteados. ativos = índices dos postes que têm lanterna agora. @param {Pincel} p @param {number} vaga @param {readonly number[]} ativos */
export function lanternasMarcar(p, vaga, ativos) {
  const { postes } = pontosDaVaga(vaga);
  postes.forEach((q, i) => {
    p.set(q.x, q.y + 4, q.z, ativos.includes(i) ? "minecraft:soul_lantern" : "minecraft:air", ativos.includes(i) ? { hanging: false } : undefined);
  });
}

/** Apaga a lanterna de um poste (alguém a pegou). @param {Pincel} p @param {number} vaga @param {number} i */
export function lanternaPega(p, vaga, i) {
  const q = pontosDaVaga(vaga).postes[i];
  p.set(q.x, q.y + 4, q.z, "minecraft:air");
}

/** Fecha o portão (grades de ferro) ou o abre. @param {Pincel} p @param {number} vaga @param {boolean} aberto */
export function portao(p, vaga, aberto) {
  const { portao: g } = pontosDaVaga(vaga);
  for (const b of g.barras) {
    for (let dy = 1; dy <= 4; dy++) p.set(b.x, g.arco.y + dy, b.z, aberto ? "minecraft:air" : "minecraft:iron_bars");
  }
}

/** Praça central, portão e câmara de fuga. @param {Pincel} p @param {number} vaga */
function* pracaEPortao(p, vaga) {
  const { cx, cz } = chaoDaVaga(vaga);
  const Y = CHAO;
  // praça circular de pedra musgosa
  for (let dz = -PRACA_R; dz <= PRACA_R; dz++) {
    for (let dx = -PRACA_R; dx <= PRACA_R; dx++) {
      const d = Math.hypot(dx, dz);
      if (d > PRACA_R) continue;
      const b = d > PRACA_R - 1.2 ? "minecraft:cobblestone" : mistura(["minecraft:mossy_stone_bricks", "minecraft:stone_bricks", "minecraft:mossy_cobblestone", "minecraft:cracked_stone_bricks"], dx, dz);
      p.set(cx + dx, Y, cz + dz, b);
    }
  }
  // arco do portão: pilares de pedra, viga e grades; atrás, a câmara de luz
  const az = cz - 3;
  for (const dx of [-3, 3]) {
    p.fill(cx + dx, Y + 1, az, cx + dx, Y + 6, az, "minecraft:stone_bricks");
    p.set(cx + dx, Y + 7, az, "minecraft:soul_lantern", { hanging: false });
  }
  p.fill(cx - 3, Y + 5, az, cx + 3, Y + 5, az, "minecraft:mossy_stone_bricks");
  p.fill(cx - 4, Y + 6, az, cx + 4, Y + 6, az, "minecraft:stone_brick_slab", false, { "minecraft:vertical_half": "bottom" });
  p.set(cx, Y + 6, az, "minecraft:chiseled_stone_bricks");
  p.set(cx - 1, Y + 7, az, "minecraft:red_candle");
  p.set(cx + 1, Y + 7, az, "minecraft:red_candle");
  for (const dx of [-2, -1, 0, 1, 2]) for (let dy = 1; dy <= 4; dy++) p.set(cx + dx, Y + dy, az, "minecraft:iron_bars");
  // câmara de fuga: caixa de pedra de 7x6 aberta só pelo arco, forrada de luz
  const z0 = cz - 10, z1 = cz - 4;
  p.fill(cx - 4, Y, z0, cx + 4, Y, z1, "minecraft:polished_andesite");
  p.fill(cx - 4, Y + 1, z0, cx - 4, Y + 6, z1, "minecraft:stone_bricks");
  p.fill(cx + 4, Y + 1, z0, cx + 4, Y + 6, z1, "minecraft:stone_bricks");
  p.fill(cx - 4, Y + 1, z0, cx + 4, Y + 6, z0, "minecraft:stone_bricks");
  p.fill(cx - 4, Y + 7, z0, cx + 4, Y + 7, z1, "minecraft:stone_bricks");
  p.fill(cx - 3, Y + 1, z0 + 1, cx + 3, Y + 6, z1 - 1, "minecraft:air");
  p.fill(cx - 1, Y + 6, z0 + 2, cx + 1, Y + 6, z1 - 2, "minecraft:sea_lantern");
  yield;
}

/** Um poste de lanterna: pé de pedra musgosa, haste e (quando sorteado) a lanterna fica por `lanternasMarcar`. @param {Pincel} p @param {number} x @param {number} y @param {number} z */
function poste(p, x, y, z) {
  p.fill(x - 1, y, z - 1, x + 1, y, z + 1, "minecraft:mossy_cobblestone");
  p.fill(x, y + 1, z, x, y + 3, z, "minecraft:mossy_cobblestone_wall");
  p.set(x, y + 4, z, "minecraft:air");
  p.set(x - 1, y + 1, z, "minecraft:moss_carpet");
  p.set(x + 1, y + 1, z + 1, "minecraft:fern");
}

/**
 * A floresta de uma vaga. Árvores de 4 espécies por semente (a vaga), arbustos (esconderijos), pedras, troncos caídos, praça com portão,
 * 8 postes de lanterna, barreira invisível no limite e luz fraca escondida.
 * @param {Pincel} p @param {number} vaga
 */
export function* construirFloresta(p, vaga) {
  const { cx, cz } = chaoDaVaga(vaga);
  const rng = sorteador(7919 * (vaga + 3));
  const F = METADE + 11;
  yield* encher(p, cx - F, CHAO - 6, cz - F, cx + F, CHAO + 40, cz + F, "minecraft:air");
  yield* encher(p, cx - F, CHAO - 5, cz - F, cx + F, CHAO - 1, cz + F, "minecraft:dirt");
  // chão com relevo; manchas de musgo, podzol e terra
  for (let dz = -F; dz <= F; dz++) {
    for (let dx = -F; dx <= F; dx++) {
      const h = Math.abs(dx) <= METADE + 1 && Math.abs(dz) <= METADE + 1 ? relevo(dx, dz) : 0;
      const y = CHAO + h;
      if (h > 0) p.fill(cx + dx, CHAO, cz + dz, cx + dx, y - 1, cz + dz, "minecraft:dirt");
      const r = mistura(["minecraft:grass_block", "minecraft:grass_block", "minecraft:grass_block", "minecraft:podzol", "minecraft:moss_block", "minecraft:coarse_dirt"], dx * 3 + 11, dz * 5 + 7);
      p.set(cx + dx, y, cz + dz, r);
    }
    if (dz % 3 === 0) yield;
  }
  yield* pracaEPortao(p, vaga);
  // postes de lanterna e nascimentos livres de árvore
  const pts = pontosDaVaga(vaga);
  const proibidos = [...pts.postes, ...pts.nascimentos, pts.monstro].map((q) => ({ x: q.x, z: q.z }));
  for (const q of pts.postes) poste(p, q.x, q.y, q.z);
  const longe = (x, z, r) => proibidos.every((q) => Math.hypot(q.x - x, q.z - z) > r);
  // árvores: grade de 5x5 com variação, mais densas perto da borda; trilhas livres até a praça (8 braços)
  const trilha = (dx, dz) => {
    const a = Math.atan2(dz, dx);
    const k = (a / (Math.PI / 4) + 16) % 1;
    return Math.hypot(dx, dz) > PRACA_R && Math.min(k, 1 - k) < 0.07 + 0.012 * (Math.hypot(dx, dz) / 10) ? false : true;
  };
  let n = 0;
  for (let gz = -METADE; gz <= METADE; gz += 5) {
    for (let gx = -METADE; gx <= METADE; gx += 5) {
      const d = Math.hypot(gx, gz);
      if (d < PRACA_R + 5) continue;
      const dens = 0.42 + 0.25 * (d / METADE);
      if (rng() > dens) continue;
      const dx = gx + Math.floor(rng() * 3) - 1, dz = gz + Math.floor(rng() * 3) - 1;
      const x = cx + dx, z = cz + dz;
      if (!longe(x, z, 4) || !trilha(dx, dz)) continue;
      const y = CHAO + relevo(dx, dz);
      const t = rng();
      if (t < 0.34) carvalhoEscuro(p, x, y, z, rng);
      else if (t < 0.64) pinheiro(p, x, y, z, rng, 3);
      else if (t < 0.8) betula(p, x, y, z, rng);
      else carvalho(p, x, y, z, rng);
      n++;
      if (n % 6 === 0) yield;
    }
  }
  // arbustos (esconderijos), pedras e troncos caídos entre as árvores
  for (let i = 0; i < 90; i++) {
    const dx = Math.floor(rng() * (2 * METADE - 4)) - METADE + 2, dz = Math.floor(rng() * (2 * METADE - 4)) - METADE + 2;
    if (Math.hypot(dx, dz) < PRACA_R + 3 || !longe(cx + dx, cz + dz, 3) || !trilha(dx, dz)) continue;
    const x = cx + dx, z = cz + dz, y = CHAO + relevo(dx, dz);
    const t = rng();
    if (t < 0.55) arbusto(p, x, y, z, rng);
    else if (t < 0.8) pedregulho(p, x, y, z, rng, ["minecraft:mossy_cobblestone", "minecraft:cobblestone", "minecraft:stone"]);
    else troncoCaido(p, x, y, z, rng);
    if (i % 12 === 0) yield;
  }
  // flores e samambaias no chão (só em grama, nunca em cima de bloco)
  for (let i = 0; i < 260; i++) {
    const dx = Math.floor(rng() * (2 * METADE)) - METADE, dz = Math.floor(rng() * (2 * METADE)) - METADE;
    if (Math.hypot(dx, dz) < PRACA_R + 1) continue;
    const x = cx + dx, z = cz + dz, y = CHAO + relevo(dx, dz);
    if (p.id(x, y + 1, z) === "minecraft:air" && p.id(x, y, z) === "minecraft:grass_block") p.set(x, y + 1, z, rng() < 0.5 ? "minecraft:fern" : "minecraft:short_grass");
  }
  yield;
  // borda: muro de pinheiros densos e a barreira invisível até o alto (ninguém sai, ninguém joga pérola por cima)
  for (let i = -METADE - 1; i <= METADE + 1; i++) {
    for (const [dx, dz] of [[i, -METADE - 1], [i, METADE + 1], [-METADE - 1, i], [METADE + 1, i]]) {
      p.fill(cx + dx, CHAO, cz + dz, cx + dx, CHAO + 32, cz + dz, "minecraft:barrier");
    }
    if (i % 3 === 0 && i % 2 === 0) {
      for (const [dx, dz] of [[i, -METADE - 3], [i, METADE + 3], [-METADE - 3, i], [METADE + 3, i]]) pinheiro(p, cx + dx, CHAO, cz + dz, rng, 3);
    }
    if (i % 8 === 0) yield;
  }
  // luz fraca e escondida nas copas (dá para enxergar um pouco na neblina; os postes e o portão são as luzes de verdade)
  for (let dz = -METADE + 6; dz <= METADE - 6; dz += 12) for (let dx = -METADE + 6; dx <= METADE - 6; dx += 12) p.set(cx + dx, CHAO + 14, cz + dz, "minecraft:light_block_3");
  yield;
}
