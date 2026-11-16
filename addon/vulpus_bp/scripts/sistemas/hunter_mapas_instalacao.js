// @ts-check
// THE HUNTER: mapa "Instalação 7" (complexo industrial de 9 setores, 81x81 por vaga). Mesma interface de hunter_mapas.js (pontosDaVaga, caixaDaVaga, areaDaVaga,
// lanternasMarcar, lanternaPega, portao) para entrar no lugar da floresta pela chave de hunter_mapa_ativo.js. Os setores são ESTRUTURAS (.mcstructure geradas por
// tools/construcao/projetos/hunter_instalacao/montar_complexo.py); as coordenadas vêm de hunter_instalacao_geo.js (gerado junto).
// Adaptações ao jogo atual (sem mudar suas regras): "postes de lanterna" = os 10 computadores (a lanterna aparece em cima do console); o "portão" = as saídas A (norte, setor Carga) e B (leste, setor Controle), abertas juntas;
// as zonas de fuga (`fugas`) ficam logo atrás de cada grade; as cápsulas são 4 pontos livres na câmara criogênica.
import { CHAO, centroDaVaga, METADE } from "../core/hunter_regras.js";
import { GEO_INSTALACAO as G } from "./hunter_instalacao_geo.js";

/** @typedef {import("./obras_pincel.js").Pincel} Pincel */
/** @typedef {{ x: number, y: number, z: number }} Ponto */

export const MAPA_VERSAO = 101;

/** Canto noroeste da arena (x,z mínimos). @param {number} vaga */
function origem(vaga) {
  const c = centroDaVaga(vaga);
  return { x: c.x - METADE, z: c.z - METADE };
}
/** @param {number} vaga @param {number} x @param {number} z @param {number} [y] @returns {Ponto} */
const pt = (vaga, x, z, y = 0) => ({ x: origem(vaga).x + x, y: CHAO + y, z: origem(vaga).z + z });

/** @param {number} vaga */
export function pontosDaVaga(vaga) {
  const c = centroDaVaga(vaga);
  const barras = [...G.saidaA.barras, ...G.saidaB.barras].map(([x, z]) => pt(vaga, x, z));
  const a = pt(vaga, 0, 0);
  const zona = (/** @type {number[]} */ r) => ({ x1: a.x + r[0], x2: a.x + r[1], z1: a.z + r[2], z2: a.z + r[3] });
  return {
    centro: pt(vaga, 40, 13), // só referência (carregar a área); a fuga usa `fugas`
    fugas: [zona(G.saidaA.zona), zona(G.saidaB.zona)],
    nascimentos: G.nascimentos.map(([x, z]) => pt(vaga, x, z)),
    postes: G.postes.map((q) => pt(vaga, q.parado[0], q.parado[2])),
    portao: { arco: pt(vaga, 40, 0), camara: pt(vaga, 40, 8), barras },
    capsulas: G.capsulas.map(([x, z]) => pt(vaga, x, z)),
    monstro: pt(vaga, G.monstro[0], G.monstro[1]),
    camarote: { x: c.x + 0.5, y: CHAO + 28, z: c.z + 0.5 },
  };
}

/** @param {number} vaga */
export function caixaDaVaga(vaga) {
  const c = centroDaVaga(vaga);
  return { x1: c.x - METADE - 1, x2: c.x + METADE + 1, z1: c.z - METADE - 1, z2: c.z + METADE + 1, y1: CHAO - 6, y2: CHAO + 40 };
}

/** @param {number} vaga */
export function areaDaVaga(vaga) {
  const c = centroDaVaga(vaga);
  const F = METADE + 4;
  return { from: { x: c.x - F, y: CHAO - 6, z: c.z - F }, to: { x: c.x + F, y: CHAO + 40, z: c.z + F } };
}

/**
 * Começo da partida: acende a lanterna nos computadores sorteados, apaga nos outros e DEVOLVE TODAS as faixas ao azul
 * (sem isso, a partida seguinte herdaria os painéis verdes da anterior).
 * @param {Pincel} p @param {number} vaga @param {readonly number[]} ativos
 */
export function lanternasMarcar(p, vaga, ativos) {
  G.postes.forEach((q, i) => {
    const o = pt(vaga, q.console[0], q.console[2], q.console[1] + 1);
    p.set(o.x, o.y, o.z, ativos.includes(i) ? "minecraft:soul_lantern" : "minecraft:air", ativos.includes(i) ? { hanging: false } : undefined);
    for (const [fx, fy, fz] of q.faixa) {
      const b = pt(vaga, fx, fz, fy);
      p.set(b.x, b.y, b.z, "minecraft:light_blue_concrete");
    }
  });
}

/**
 * O painel do computador visto de longe: a lanterna em cima do console e a FAIXA no alto da tela mudam de cor.
 * 0 = parado (azul), 1 = rodando (âmbar), 2 = quase (vermelho), 3 = pronto (verde-lima, o código de cor do mapa).
 * @param {Pincel} p @param {number} vaga @param {number} i @param {number} etapa
 */
export function marcarProgresso(p, vaga, i, etapa) {
  const e = Math.max(0, Math.min(3, etapa));
  const q = G.postes[i];
  const alto = pt(vaga, q.console[0], q.console[2], q.console[1] + 1);
  const luz = ["minecraft:soul_lantern", "minecraft:lantern", "minecraft:redstone_lamp", "minecraft:air"][e];
  p.set(alto.x, alto.y, alto.z, luz, luz.endsWith("lantern") ? { hanging: false } : undefined);
  const cor = ["minecraft:light_blue_concrete", "minecraft:orange_concrete", "minecraft:red_concrete", "minecraft:lime_concrete"][e];
  for (const [fx, fy, fz] of q.faixa) {
    const b = pt(vaga, fx, fz, fy);
    p.set(b.x, b.y, b.z, cor);
  }
}

/** @param {Pincel} p @param {number} vaga @param {number} i */
export function lanternaPega(p, vaga, i) {
  const q = G.postes[i];
  const o = pt(vaga, q.console[0], q.console[2], q.console[1] + 1);
  p.set(o.x, o.y, o.z, "minecraft:air");
}

/**
 * Fecha ou abre AS DUAS saídas (A ao norte, B a leste): tira a grade de ferro e acende a moldura em verde-lima com lanterna do mar.
 * Fechada, a moldura é vermelha: o código de cor do mapa diz de longe se já dá para fugir (docs/hunter/mapa/01_SINTESE_REFERENCIAS.md).
 * @param {Pincel} p @param {number} vaga @param {boolean} aberto
 */
export function portao(p, vaga, aberto) {
  const barras = pontosDaVaga(vaga).portao.barras;
  for (const b of barras) {
    for (let dy = 1; dy <= 3; dy++) p.set(b.x, CHAO + dy, b.z, aberto ? "minecraft:air" : "minecraft:iron_bars");
    p.set(b.x, CHAO + 4, b.z, aberto ? "minecraft:sea_lantern" : "minecraft:red_concrete");
  }
  // ombreiras: os dois blocos ao lado de cada vão (o primeiro e o último da fileira dão a direção do vão)
  for (const lado of [barras.slice(0, 4), barras.slice(4)]) {
    if (lado.length < 4) continue;
    const horizontal = lado[0].z === lado[3].z;
    const cor = aberto ? "minecraft:lime_concrete" : "minecraft:red_concrete";
    for (const [a, passo] of /** @type {const} */ ([[lado[0], -1], [lado[3], 1]])) {
      const x = horizontal ? a.x + passo : a.x;
      const z = horizontal ? a.z : a.z + passo;
      for (let dy = 1; dy <= 3; dy++) p.set(x, CHAO + dy, z, cor);
    }
  }
}

/** Estruturas a colocar numa vaga (cada uma com o canto mínimo no mundo). @param {number} vaga */
export function estruturasDaVaga(vaga) {
  return G.setores.map((s) => ({ nome: s.nome, estrutura: s.estrutura, x: origem(vaga).x + s.origem[0], y: CHAO, z: origem(vaga).z + s.origem[2] }));
}

/** Limpa a arena (ar) em pedaços de 16, antes de colocar as estruturas. @param {Pincel} p @param {number} vaga */
export function* construirInstalacao(p, vaga) {
  const a = areaDaVaga(vaga);
  for (let x = a.from.x; x <= a.to.x; x += 16) {
    for (let z = a.from.z; z <= a.to.z; z += 16) p.fill(x, a.from.y, z, Math.min(x + 15, a.to.x), a.to.y, Math.min(z + 15, a.to.z), "minecraft:air");
    yield;
  }
}
