// @ts-check
// Arenas de combate COMPOSTAS. Antes as salas de combate recebiam peças sorteadas em lugares aleatórios (sem eixo, simetria nem
// foco), o que dava a cara de "monte de blocos". Aqui cada sala ganha um desenho: colunata, tablado central, abrigos em L ou
// ruínas simétricas, mais um desenho no piso. Regras que valem para todos os desenhos:
//  * a cruz central fica livre: os corredores chegam pelas linhas do meio da sala (largura até 7), então nada fica a menos de
//    FAIXA células dessas linhas (só o tablado central e a colunata, que deixa a abertura no meio);
//  * nada nasce a menos de 2 células da parede, e tudo respeita a forma da sala (oval, cruz, L...);
//  * tudo é determinístico: a mesma sala sempre sai igual (hash), mas salas diferentes recebem desenhos diferentes.
import { anel, centroDe, disco, escada, livre } from "./masm_pecas.js";

/** @typedef {import("./masm_pecas.js").Contexto} Contexto */
/** @typedef {import("./masm_plano.js").SalaPlano} Sala */

/**
 * @typedef {object} MaterialArena
 * @property {string} pilar  bloco do pilar (tronco, pedra, tora...)
 * @property {string} [topo]  capitel do pilar inteiro (sem ele o pilar termina reto)
 * @property {string} muro  mureta de cobertura (2 de altura)
 * @property {string} escada  degraus do tablado
 * @property {string} laje  piso do tablado
 * @property {string} borda  desenho do piso
 * @property {string} luz  lanterna
 * @property {string} entulho  pedaços no chão ao redor das colunas quebradas
 */

/** Metade da largura da faixa livre em volta das linhas centrais (corredores de até 7 de largura). */
export const FAIXA = 3;
/** Os desenhos que existem. */
export const ARENAS = Object.freeze(["colunata", "tablado", "abrigos", "ruinas"]);

/** A célula é da sala, está dentro da forma e a `folga` células da parede. @param {Contexto} c @param {Sala} s @param {number} gx @param {number} gz @param {number} [folga] */
const ok = (c, s, gx, gz, folga = 2) => livre(c, gx, gz) && c.salaDe(gx, gz) === s.id && c.dwDe(gx, gz) >= folga;

/** Pilar do chão ao teto com capitel opcional. @param {Contexto} c @param {Sala} s @param {number} gx @param {number} gz @param {MaterialArena} m */
function pilarInteiro(c, s, gx, gz, m) {
  if (!ok(c, s, gx, gz, 3)) return false; // 2 células de passagem atrás do pilar: nada de bolsão fechado junto da parede
  const tk = c.tetoK(gx, gz);
  c.fill(gx, 0, gz, gx, tk - (m.topo ? 2 : 1), gz, m.pilar);
  if (m.topo) c.set(gx, tk - 1, gz, m.topo);
  return true;
}

/** Pilar quebrado: altura h, com entulho em volta. @param {Contexto} c @param {Sala} s @param {number} gx @param {number} gz @param {number} h @param {MaterialArena} m */
function pilarQuebrado(c, s, gx, gz, h, m) {
  if (!ok(c, s, gx, gz, 3)) return false;
  c.fill(gx, 0, gz, gx, h - 1, gz, m.pilar);
  for (const [a, b] of [[1, 0], [-1, 0], [0, 1], [0, -1], [1, 1], [-1, -1]]) {
    if (ok(c, s, gx + a, gz + b) && c.hash(gx + a, gz + b, 61) < 0.6) c.set(gx + a, 0, gz + b, m.entulho);
  }
  return true;
}

/** Colunata: duas fileiras de pilares ao longo do lado maior, com a abertura no meio. @param {Contexto} c @param {Sala} s @param {MaterialArena} m */
function colunata(c, s, m) {
  const { x: cx, z: cz } = centroDe(s);
  const longoX = s.w >= s.h;
  const meio = (longoX ? s.w : s.h) >> 1;
  for (let t = FAIXA + 1; t <= meio - 2; t += 3) {
    for (const lado of [-1, 1]) {
      for (const sinal of [-1, 1]) {
        const dx = longoX ? sinal * t : lado * (FAIXA + 1), dz = longoX ? lado * (FAIXA + 1) : sinal * t;
        pilarInteiro(c, s, cx + dx, cz + dz, m);
      }
    }
  }
}

/** Tablado central: disco elevado de 1 bloco com degraus nos quatro lados, lanterna no meio e pilares nas diagonais. @param {Contexto} c @param {Sala} s @param {MaterialArena} m */
function tablado(c, s, m) {
  const { x: cx, z: cz } = centroDe(s);
  const menor = Math.min(s.w, s.h);
  const r = menor >= 25 ? 4 : menor >= 19 ? 3 : 2;
  for (let dz = -r; dz <= r; dz++) for (let dx = -r; dx <= r; dx++) {
    if (Math.hypot(dx, dz) <= r + 0.3 && ok(c, s, cx + dx, cz + dz, 1)) c.set(cx + dx, 0, cz + dz, m.laje.endsWith("_slab") ? m.borda : m.laje);
  }
  for (const [dx, dz] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) {
    for (const o of [-1, 0, 1]) {
      const gx = cx + (dx === 0 ? o : dx * (r + 1)), gz = cz + (dz === 0 ? o : dz * (r + 1));
      if (ok(c, s, gx, gz, 1)) escada(c, gx, 0, gz, m.escada, -dx, -dz);
    }
  }
  if (ok(c, s, cx, cz, 1)) c.set(cx, 1, cz, m.luz);
  const d = r + 3;
  for (const sx of [-1, 1]) for (const sz of [-1, 1]) pilarInteiro(c, s, cx + sx * d, cz + sz * d, m);
}

/** Abrigos em L nas quatro diagonais: muretas de 2 de altura para se esconder de projéteis. @param {Contexto} c @param {Sala} s @param {MaterialArena} m */
function abrigos(c, s, m) {
  const { x: cx, z: cz } = centroDe(s);
  const d = Math.max(FAIXA + 1, Math.floor(Math.min(s.w, s.h) / 4));
  for (const sx of [-1, 1]) for (const sz of [-1, 1]) {
    /** @type {[number, number][]} */
    const celulas = [];
    for (let i = 0; i < 4; i++) celulas.push([cx + sx * (d + i), cz + sz * d]);
    for (let j = 1; j < 4; j++) celulas.push([cx + sx * d, cz + sz * (d + j)]);
    // só constrói o L inteiro e com 2 células de passagem atrás dele (folga 3), senão sobra um bolsão fechado junto da parede
    if (!celulas.every(([gx, gz]) => ok(c, s, gx, gz, 3))) continue;
    for (const [gx, gz] of celulas) c.fill(gx, 0, gz, gx, 1, gz, m.muro);
    c.set(cx + sx * d, 2, cz + sz * d, m.luz);
  }
}

/** Ruínas simétricas: pilares em pares espelhados, cada par com a sua altura, uns inteiros e outros quebrados. @param {Contexto} c @param {Sala} s @param {MaterialArena} m */
function ruinas(c, s, m) {
  const { x: cx, z: cz } = centroDe(s);
  const maxX = (s.w >> 1) - 2, maxZ = (s.h >> 1) - 2;
  for (let a = FAIXA + 1; a <= maxX; a += 3) for (let b = FAIXA + 1; b <= maxZ; b += 3) {
    const v = c.hash(a, b, s.id + 17);
    for (const sx of [-1, 1]) for (const sz of [-1, 1]) {
      if (v < 0.4) pilarInteiro(c, s, cx + sx * a, cz + sz * b, m);
      else pilarQuebrado(c, s, cx + sx * a, cz + sz * b, 2 + Math.floor(v * 3), m);
    }
  }
}

/** Desenho no piso: anel e medalhão no centro (só no nível do piso, não atrapalha ninguém). @param {Contexto} c @param {Sala} s @param {MaterialArena} m */
function pisoDesenhado(c, s, m) {
  const { x: cx, z: cz } = centroDe(s);
  const menor = Math.min(s.w, s.h);
  const r = Math.max(3, (menor >> 1) - 3);
  anel(c, cx, cz, r, r + 1, -1, m.borda);
  disco(c, cx, cz, 1.6, -1, m.borda);
}

/**
 * Decora uma sala de combate com um dos desenhos. @param {Contexto} c @param {Sala} s @param {MaterialArena} m
 * @param {string} [tipo]  um de ARENAS; sem ele, sorteia pela posição da sala
 * @returns {string} o desenho usado
 */
export function arena(c, s, m, tipo) {
  const escolhido = tipo ?? ARENAS[Math.floor(c.hash(s.x, s.z, 21) * ARENAS.length)];
  pisoDesenhado(c, s, m);
  switch (escolhido) {
    case "colunata": colunata(c, s, m); break;
    case "tablado": tablado(c, s, m); break;
    case "abrigos": abrigos(c, s, m); break;
    default: ruinas(c, s, m);
  }
  return escolhido;
}
