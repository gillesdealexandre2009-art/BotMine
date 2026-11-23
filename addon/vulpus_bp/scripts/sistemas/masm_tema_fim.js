// @ts-check
// Andar 6: O FIM. O andar do dragão: câmaras de pedra do End, purpúrea e obsidiana, com lanternas azuis penduradas e o Ninho do Herdeiro do Dragão
// no fundo. Só abre para quem matou o Ender Dragon (a trava está em masm_jogo.js; a Forja do Dragão fica na sala de entrada, perto do altar).
// Salas largas e de pé-direito alto (a arquitetura nova de salas grandes), arenas compostas (masm_arenas.js) e nada de "monte de blocos": o desenho
// vem de simetria (colunatas, tablados, abrigos) e a cruz central de cada sala fica livre para os corredores.
import { AR, anel, centroDe, disco, escada, livre, sorteio, tapete, arcoDePortal, coluna } from "./masm_pecas.js";
import { arena } from "./masm_arenas.js";

/** @typedef {import("./masm_construir.js").Tema} Tema */
/** @typedef {import("./masm_pecas.js").Contexto} Contexto */
/** @typedef {import("./masm_plano.js").SalaPlano} Sala */

const OBSIDIANA = "minecraft:obsidian";
const CHORONA = "minecraft:crying_obsidian";
const PURPURA = "minecraft:purpur_block";
const PILAR = "minecraft:purpur_pillar";
const PEDRA = "minecraft:end_stone";
const TIJOLO = "minecraft:end_bricks";
const LANTERNA = "minecraft:soul_lantern";
const ESCADA = "minecraft:purpur_stairs";

/** @type {import("./obras_masmorra_pal.js").Paleta} */
const BASE = {
  nome: "Câmaras do Fim",
  parede: [[TIJOLO, 5], [PEDRA, 3], [PURPURA, 2]],
  rodape: OBSIDIANA,
  friso: PILAR,
  pilar: PILAR,
  topo: PURPURA,
  piso: [[PEDRA, 4], [TIJOLO, 3], [OBSIDIANA, 1]],
  pisoCorredor: [[PEDRA, 5], [TIJOLO, 2], [OBSIDIANA, 1]],
  borda: OBSIDIANA,
  teto: TIJOLO,
  viga: OBSIDIANA,
  luz: LANTERNA,
  vitral: "minecraft:sea_lantern",
  escada: ESCADA,
  laje: "minecraft:purpur_slab",
  muro: "minecraft:blackstone_wall",
  sujo: PEDRA,
};

/** @type {import("./obras_masmorra_pal.js").Paleta} */
const NINHO = {
  ...BASE,
  nome: "Ninho do Dragão",
  parede: [[OBSIDIANA, 4], [TIJOLO, 2], [CHORONA, 1]],
  rodape: CHORONA,
  piso: [[OBSIDIANA, 4], [PEDRA, 2], [CHORONA, 1]],
  borda: CHORONA,
  teto: OBSIDIANA,
};

/** @type {import("./obras_masmorra_pal.js").Paleta} */
const TESOURO = {
  ...BASE,
  nome: "Relicário do Fim",
  parede: [[PURPURA, 4], [PILAR, 2], [TIJOLO, 2]],
  rodape: OBSIDIANA,
  piso: [[PURPURA, 3], [PEDRA, 2], [CHORONA, 1]],
  borda: "minecraft:amethyst_block",
  teto: PURPURA,
};

/** @type {import("./obras_masmorra_pal.js").Paleta} */
const CORREDOR = {
  ...BASE,
  nome: "Passagem do Fim",
  parede: [[TIJOLO, 5], [PEDRA, 3]],
  piso: [[PEDRA, 5], [TIJOLO, 2], [OBSIDIANA, 1]],
  teto: TIJOLO,
};

/** Material das arenas de combate do Fim. @type {import("./masm_arenas.js").MaterialArena} */
const ARENA_FIM = {
  pilar: PILAR,
  topo: PURPURA,
  muro: BASE.muro,
  escada: ESCADA,
  laje: BASE.laje,
  borda: CHORONA,
  luz: LANTERNA,
  entulho: PEDRA,
};

/** Lanterna pendurada no teto. @param {Contexto} c @param {number} gx @param {number} gz @param {number} cima  blocos abaixo do teto */
function pendurada(c, gx, gz, cima) {
  const tk = c.tetoK(gx, gz);
  c.bruto(gx, tk - 1, gz, OBSIDIANA);
  for (let k = 1; k < cima; k++) c.bruto(gx, tk - 1 - k, gz, c.CORRENTE);
  c.bruto(gx, tk - 1 - cima, gz, LANTERNA, { hanging: true });
}

/** Bancos de pedra purpúrea em volta de um ponto. @param {Contexto} c @param {number} cx @param {number} cz @param {number[][]} pontos [dx, dz, frente x, frente z] */
function bancos(c, cx, cz, pontos) {
  for (const [dx, dz, fx, fz] of pontos) if (livre(c, cx + dx, cz + dz)) escada(c, cx + dx, 0, cz + dz, ESCADA, fx, fz);
}

/** @type {Tema} */
export const TEMA_FIM = {
  id: "fim",
  nome: "O Fim",
  rocha: PEDRA,
  paletas: [BASE, NINHO, TESOURO, CORREDOR],
  alturaCorredor: 6,
  abobada: 1,
  forma: (s) => (s.papel === "boss" || s.papel === "entrada" || s.papel === "miniboss" ? "oval" : "ret"),
  vela: "minecraft:purple_candle",
  comum(c, s) {
    // pilares purpúreos encostados nas paredes e lanternas azuis penduradas por correntes em grade; o chefe ganha as dele na peça
    if (s.papel === "boss") return;
    for (let gz = s.z + 2; gz < s.z + s.h - 1; gz++) {
      for (let gx = s.x + 2; gx < s.x + s.w - 1; gx++) {
        if (!livre(c, gx, gz)) continue;
        if (c.dwDe(gx, gz) === 2 && ((gx - s.x) + (gz - s.z)) % 6 === 0) coluna(c, gx, gz, PILAR, PURPURA);
        else if ((gx - s.x) % 6 === 3 && (gz - s.z) % 6 === 3 && c.dwDe(gx, gz) >= 3 && c.hash(gx, gz, 21) < 0.8) pendurada(c, gx, gz, 2 + Math.floor(c.hash(gx, gz, 22) * 3));
      }
    }
  },
  pecas: {
    entrada(c, s) {
      // o Altar do Fim: plataforma de obsidiana com o altar (bloco interativo), o arco de volta, a Forja do Dragão e bancos de purpúrea
      const { x: cx, z: cz } = centroDe(s);
      disco(c, cx, cz, 6.5, -1, OBSIDIANA);
      anel(c, cx, cz, 6.5, 7.5, -1, CHORONA);
      anel(c, cx, cz, 3.5, 4.5, -1, "minecraft:purple_concrete");
      const ax = cx, az = cz - 3;
      c.fill(ax - 1, 0, az - 1, ax + 1, 0, az + 1, TIJOLO);
      for (const [dx, dz, fx, fz] of [[0, 2, 0, -1], [0, -2, 0, 1], [2, 0, -1, 0], [-2, 0, 1, 0]]) {
        for (const o of [-1, 0, 1]) escada(c, dx === 0 ? ax + o : ax + dx, 0, dx === 0 ? az + dz : az + o, ESCADA, fx, fz);
      }
      c.set(ax, 1, az, CHORONA);
      c.set(ax, 2, az, LANTERNA);
      for (const [dx, dz] of [[-1, -1], [1, -1], [-1, 1], [1, 1]]) c.set(ax + dx, 1, az + dz, "minecraft:purple_candle", { candles: 2, lit: true });
      c.meta.altar = { x: c.wx(ax), y: c.wy(1), z: c.wz(az) };
      // arco de volta, à direita (mesma distância dos outros andares: o ponto de chegada fica longe dele)
      const zona = arcoDePortal(c, cx + 8, cz, "z", { pilar: PILAR, topo: PURPURA, brilho: CHORONA, luz: LANTERNA });
      c.portal(zona, "volta");
      c.meta.chegadas = { ...(c.meta.chegadas ?? {}), volta: { x: c.wx(cx + 5) + 0.5, y: c.wy(0), z: c.wz(cz + 2) + 0.5 } };
      c.meta.chegada = { x: c.wx(cx) + 0.5, y: c.wy(0), z: c.wz(cz + 2) + 0.5 };
      // a Forja do Dragão: só quem matou o Ender Dragon consegue usar
      if (livre(c, cx - 6, cz + 1)) c.set(cx - 6, 0, cz + 1, "vulpus:forja_dragao", { "minecraft:cardinal_direction": "east" });
      bancos(c, cx, cz, [[-5, -3, 1, 0], [5, -3, -1, 0], [-5, 3, 1, 0], [5, 3, -1, 0]]);
      tapete(c, cx - 1, cz, cx + 1, cz + 3, "minecraft:purple_carpet");
    },
    combate(c, s) {
      arena(c, s, ARENA_FIM);
    },
    armadilha(c, s) {
      // emboscada: colunata nas laterais e, na cruz do meio, placas de pressão sobre obsidiana chorona
      const { x: cx, z: cz } = centroDe(s);
      arena(c, s, ARENA_FIM, "colunata");
      for (let dz = -3; dz <= 3; dz += 2) for (let dx = -3; dx <= 3; dx += 2) if (livre(c, cx + dx, cz + dz)) {
        c.set(cx + dx, -1, cz + dz, CHORONA);
        c.set(cx + dx, 0, cz + dz, "minecraft:stone_pressure_plate");
      }
    },
    elite(c, s) {
      // tablado do guardião: o baú do elite no alto
      const { x: cx, z: cz } = centroDe(s);
      arena(c, s, ARENA_FIM, "tablado");
      c.bau(cx, 1, cz, "south", "elite");
    },
    miniboss(c, s) {
      // câmara do guardião da chave: obelisco de obsidiana no centro, anel de obsidiana chorona e a chave
      const { x: cx, z: cz } = centroDe(s);
      disco(c, cx, cz, 6.5, -1, OBSIDIANA);
      anel(c, cx, cz, 6.5, 7.5, -1, CHORONA);
      for (let dz = -1; dz <= 1; dz++) for (let dx = -1; dx <= 1; dx++) c.fill(cx + dx, 0, cz + dz, cx + dx, c.tetoK(cx, cz) - 1, cz + dz, OBSIDIANA);
      for (let i = 0; i < 8; i++) {
        const a = (i * Math.PI) / 4;
        const gx = cx + Math.round(Math.cos(a) * 4), gz = cz + Math.round(Math.sin(a) * 4);
        if (livre(c, gx, gz)) c.fill(gx, 0, gz, gx, 1 + (i % 2), gz, PILAR);
      }
      c.bau(cx + 5, 0, cz, "west", "chave");
      c.set(cx + 5, 1, cz, LANTERNA);
      for (const [dx, dz] of [[-6, -3], [-6, 3], [6, -3], [6, 3]]) coluna(c, cx + dx, cz + dz, PILAR, PURPURA);
    },
    boss(c, s) {
      // o Ninho do Herdeiro do Dragão: plataforma de obsidiana em anéis, oito pilares de alturas diferentes e o teto aberto em luz de lanternas
      const { x: cx, z: cz } = centroDe(s);
      const raio = Math.min(s.w, s.h) / 2;
      disco(c, cx, cz, raio - 2, -1, OBSIDIANA);
      anel(c, cx, cz, raio - 4, raio - 3, -1, CHORONA);
      anel(c, cx, cz, 7, 8, -1, "minecraft:purple_concrete");
      disco(c, cx, cz, 4, -1, CHORONA);
      for (let i = 0; i < 8; i++) {
        const a = (i / 8) * Math.PI * 2 + Math.PI / 8;
        const gx = cx + Math.round(Math.cos(a) * (raio - 5)), gz = cz + Math.round(Math.sin(a) * (raio - 5));
        if (!livre(c, gx, gz)) continue;
        const alto = i % 2 === 0 ? c.tetoK(gx, gz) - 2 : 4 + (i % 3);
        c.fill(gx, 0, gz, gx, alto, gz, PILAR);
        c.set(gx, alto + 1, gz, i % 2 === 0 ? PURPURA : CHORONA);
        if (i % 2 === 1) c.set(gx, alto + 2, gz, LANTERNA);
      }
      for (let i = 0; i < 12; i++) {
        const [gx, gz] = sorteio(c, s, 3);
        if (livre(c, gx, gz) && c.dwDe(gx, gz) >= 3 && Math.hypot(gx - cx, gz - cz) > 9) pendurada(c, gx, gz, 3 + (i % 3));
      }
      c.meta.arena = { x: c.wx(cx) + 0.5, y: c.wy(0), z: c.wz(cz) + 0.5, raio: raio - 2, sala: s.id };
    },
    tesouro(c, s) {
      // relicário: dois baús, pedestais de purpúrea com velas roxas e geodos de ametista
      const { x: cx, z: cz } = centroDe(s);
      for (let i = 0; i < 8; i++) {
        const [gx, gz] = sorteio(c, s, 1);
        if (livre(c, gx, gz) && c.bloco(gx, 0, gz) === AR) c.set(gx, 0, gz, "minecraft:amethyst_cluster", { facing_direction: 1 });
      }
      c.fill(cx - 3, 0, cz + 2, cx - 1, 0, cz + 2, PURPURA);
      c.fill(cx + 1, 0, cz + 2, cx + 3, 0, cz + 2, PURPURA);
      c.bau(cx - 2, 1, cz + 2, "north", "tesouro");
      c.bau(cx + 2, 1, cz + 2, "north", "tesouro");
      for (const [dx, dz] of [[-2, -2], [2, -2]]) {
        c.set(cx + dx, 0, cz + dz, CHORONA);
        c.set(cx + dx, 1, cz + dz, "minecraft:purple_candle", { candles: 3, lit: true });
      }
    },
    secreta(c, s) {
      this.tesouro(c, s);
      const { x: cx, z: cz } = centroDe(s);
      c.bau(cx, 1, cz - 2, "south", "tesouro");
    },
    descanso(c, s) {
      // oásis do Fim: plataforma de pedra do End, fogueira de almas e bancos. Aqui a vida volta aos poucos (regra no tempo de execução)
      const { x: cx, z: cz } = centroDe(s);
      disco(c, cx, cz, Math.min(s.w, s.h) / 2 - 1, -1, PEDRA);
      anel(c, cx, cz, 3, 4, -1, CHORONA);
      c.set(cx, 0, cz, "minecraft:soul_campfire");
      bancos(c, cx, cz, [[2, 0, -1, 0], [-2, 0, 1, 0], [0, 2, 0, -1], [0, -2, 0, 1]]);
      c.meta.extra = { ...(c.meta.extra ?? {}), descanso: s.id };
    },
  },
};
