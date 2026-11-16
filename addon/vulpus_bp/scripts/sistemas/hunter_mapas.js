// @ts-check
// THE HUNTER: geradores do LOBBY e da FLORESTA e os pontos de cada vaga. Só fala com o Pincel (testável sem o jogo:
// tools/hunter_previa.mjs constrói tudo em memória, confere cada bloco e estado com a lista oficial e grava a prévia).
// O lobby e as florestas são montados UMA vez pelo dono; na partida só se refazem as lanternas e o portão (lanternasMarcar / portao*).
//
// Paleta (60-30-10): lobby = ardósia escura (60) + carvalho-escuro e musgo (30) + vermelho e ciano (10, as cabines);
// floresta = musgo/grama e pinheiros (60), troncos escuros e pedra (30), luz de lanterna ciano e vermelho do portão (10).
import { CHAO, centroDaVaga, METADE, SALAS, sorteador } from "../core/hunter_regras.js";
import { GEO } from "./arcade_geo.js";
import { arbusto, betula, carvalho, carvalhoEscuro, pedregulho, pinheiro, troncoCaido } from "./obras_arvores.js";

/** @typedef {import("./obras_pincel.js").Pincel} Pincel */
/** @typedef {{ x: number, y: number, z: number }} Ponto */

// ============================================================================================================== LOBBY
/** y do topo do tronco da árvore do lobby, em relação ao chão (igual ao `topo` de hunter_lobby.py: COPA_Y + int((R + 1.6) * ALT) - 3). */
const ARVORE_TOPO_Y = 24;
// O lobby é uma ESTRUTURA feita com a biblioteca de construção (addon/tools/construcao/projetos/hunter_lobby.py: o Pavilhão da Floresta
// Silenciosa, com render e crítica), exportada para vulpus_bp/structures/vulpus/hunter_lobby.mcstructure. Aqui só se coloca a estrutura e
// se lê onde ficam as cabines (os pontos vêm de arcade_geo.js, gerado junto com a estrutura).
const L = GEO.hunter_lobby;
export const LOBBY_ESTRUTURA = "vulpus:hunter_lobby";
/** Canto mínimo da estrutura no mundo: escolhido para o "centro" do salão cair em (0, CHAO, 0). */
export const LOBBY_ORIGEM = Object.freeze({ x: -L.ancoras.centro[0], y: CHAO - L.ancoras.pad_solo1[1], z: -L.ancoras.centro[2] });
/** @param {number[]} a ponto local (x, y, z) @returns {Ponto} */
const mundo = (a) => ({ x: LOBBY_ORIGEM.x + a[0], y: LOBBY_ORIGEM.y + a[1], z: LOBBY_ORIGEM.z + a[2] });
/** Retângulo (com folga) para manter carregado/obra do lobby. */
export const LOBBY_AREA = Object.freeze({
  from: { x: LOBBY_ORIGEM.x - 8, z: LOBBY_ORIGEM.z - 8 },
  to: { x: LOBBY_ORIGEM.x + L.tamanho[0] + 8, z: LOBBY_ORIGEM.z + L.tamanho[2] + 8 },
});

/** Cabines: onde fica cada sala no lobby (centro do pad 3x3 onde se fica para ficar "pronto"). Oeste = SOLO (azul), leste = CAÇADA (vermelho). */
export const CABINES = Object.freeze(
  SALAS.map((s) => {
    const q = mundo(L.ancoras[`pad_${s.id}`]);
    return { sala: s.id, x: q.x, z: q.z, solo: s.modo === "solo" };
  }),
);

/** Onde a pessoa nasce ao chegar no lobby (olhando para o sul) e a faixa da saída (o véu ciano: volta ao Arcade). */
export const LOBBY_PONTOS = Object.freeze({
  chegada: { x: mundo(L.ancoras.chegada).x + 0.5, y: mundo(L.ancoras.chegada).y, z: mundo(L.ancoras.chegada).z + 0.5 },
  saida: { x1: mundo(L.ancoras.saida).x, x2: mundo([L.ancoras.saida[3], 0, 0]).x, z1: mundo(L.ancoras.saida).z, z2: mundo([0, 0, L.ancoras.saida[5]]).z },
  centro: { x: mundo(L.ancoras.centro).x + 0.5, y: mundo(L.ancoras.centro).y + 5, z: mundo(L.ancoras.centro).z + 0.5 },
});

/** Preenche em pedaços de 16 (o jogo recusa volumes enormes). @param {Pincel} p */
function* encher(p, x1, y1, z1, x2, y2, z2, tipo) {
  for (let x = x1; x <= x2; x += 16) {
    for (let z = z1; z <= z2; z += 16) p.fill(x, y1, z, Math.min(x + 15, x2), y2, Math.min(z + 15, z2), tipo);
    yield;
  }
}

/**
 * Limpa a área do lobby (o lobby antigo, se houver). A estrutura é colocada em seguida por quem chama (hunter.js: structureManager.place
 * com LOBBY_ESTRUTURA em LOBBY_ORIGEM); este arquivo não importa o jogo para continuar testável em Node.
 * @param {Pincel} p
 */
export function* construirLobby(p) {
  const o = LOBBY_ORIGEM;
  yield* encher(p, o.x - 6, CHAO - 6, o.z - 6, o.x + L.tamanho[0] + 6, CHAO + L.tamanho[1] + 8, o.z + L.tamanho[2] + 6, "minecraft:air");
}

/**
 * Conserta a árvore do lobby: os galhos saíram ligados só pelas quinas e o bulbo de luz pendia no ar ("tronco voando"). Põe os blocos que faltam
 * para cada galho encostar no anterior por uma face e liga o bulbo ao fim do galho por uma corrente. Não remove nada; idempotente.
 * Constantes iguais às de hunter_lobby.py (topo do tronco, centro).
 * @param {Pincel} p
 * @returns {number} blocos colocados
 */
export function consertarArvore(p) {
  const cx = LOBBY_ORIGEM.x + L.ancoras.centro[0], cz = LOBBY_ORIGEM.z + L.ancoras.centro[2];
  const topo = CHAO + ARVORE_TOPO_Y;
  let n = 0;
  /** @param {number} x @param {number} y @param {number} z @param {string} id @param {Record<string, string | number | boolean>} [estados] */
  const por = (x, y, z, id, estados) => {
    if (p.id(x, y, z) !== id) {
      p.set(x, y, z, id, estados);
      n++;
    }
  };
  for (let k = 0; k < 8; k++) {
    const a = ((k * 45 + 22.5) * Math.PI) / 180;
    /** @type {number[] | null} */
    let ant = null;
    for (let i = 0; i < 8; i++) {
      const x = Math.round(cx + Math.cos(a) * (2 + i)), z = Math.round(cz + Math.sin(a) * (2 + i)), y = topo - 4 + Math.floor(i / 2);
      if (ant) {
        if (x !== ant[0]) por(x, ant[1], ant[2], "minecraft:dark_oak_log"); // anda em x, depois em z, depois sobe: sempre face com face
        if (z !== ant[2]) por(x, ant[1], z, "minecraft:dark_oak_log");
      }
      por(x, y, z, "minecraft:dark_oak_log");
      ant = [x, y, z];
    }
    if (ant) {
      // corrente contínua do fim do galho até o bulbo; apaga o bulbo/corrente soltos da versão antiga (a 1 e 2 blocos acima do bulbo antigo)
      for (const y of [topo - 6, topo - 5]) if (["minecraft:shroomlight", "minecraft:iron_chain"].includes(String(p.id(Math.round(cx + Math.cos(a) * 8), y, Math.round(cz + Math.sin(a) * 8))))) p.set(Math.round(cx + Math.cos(a) * 8), y, Math.round(cz + Math.sin(a) * 8), "minecraft:air");
      for (let y = ant[1] - 1; y > ant[1] - 4; y--) por(ant[0], y, ant[2], "minecraft:iron_chain", { pillar_axis: "y" });
      por(ant[0], ant[1] - 4, ant[2], "minecraft:shroomlight");
    }
  }
  return n;
}

/**
 * Abre o corredor da entrada/saída: a estrutura saiu com uma parede fechando a passagem entre o arco e o véu de volta ao Arcade (erro de construção).
 * Limpa só essa fileira de blocos (a do fim da faixa `saida`), sem tocar no resto do que o dono editou.
 * @param {Pincel} p
 * @returns {number} quantos blocos foram abertos
 */
export function abrirEntrada(p) {
  const s = LOBBY_PONTOS.saida;
  let n = 0;
  for (let x = s.x1 - 1; x <= s.x2 + 1; x++) {
    for (let y = CHAO + 1; y <= CHAO + 8; y++) {
      const id = p.id(x, y, s.z2);
      if (id && id !== "minecraft:air") {
        p.set(x, y, s.z2, "minecraft:air");
        n++;
      }
    }
  }
  return n;
}

/**
 * Aprimoramento das cabines (feito pelo dono à mão em UMA cabine; aqui o mesmo para TODAS): pés e capitéis de escada nos postes, forro com laje e
 * alçapão sob o teto, laje em cima das cercas (ninguém para em meio bloco e fica fora do pad) e o vitral iluminado por cogumelo brilhante em vez de
 * lanterna-do-mar. Idempotente; pula a cabine que já tem escada na base dos postes (a que o dono já fez).
 * @param {Pincel} p
 * @returns {{ sala: string, feita: boolean }[]}
 */
export function aprimorarCabines(p) {
  const resultado = [];
  for (const c of CABINES) {
    const lado = c.solo ? -1 : 1; // lado da parede de trás (oeste = -1, leste = +1)
    const y1 = CHAO + 1;
    const jaTem = [[-3, -2], [-2, -3], [3, 2], [2, 3], [3, -2], [-2, 3], [-3, 2], [2, -3]].some(([dx, dz]) => String(p.id(c.x + dx, y1, c.z + dz) ?? "").includes("stairs"));
    if (jaTem) {
      resultado.push({ sala: c.sala, feita: false });
      continue;
    }
    // escadas que "sobem" na direção do poste (a parte alta encosta nele): base (y+1) e capitel (y+6, de cabeça para baixo)
    for (const sx of [-1, 1]) {
      for (const sz of [-1, 1]) {
        const px = c.x + 2 * sx, pz = c.z + 2 * sz;
        const alvos = [
          { x: px + sx, z: pz, dir: sx === 1 ? 1 : 0 }, // fora do poste, no eixo x (1 = sobe para oeste, 0 = sobe para leste)
          { x: px, z: pz + sz, dir: sz === 1 ? 3 : 2 }, // fora do poste, no eixo z (3 = sobe para norte, 2 = sobe para sul)
        ];
        for (const a of alvos) {
          p.set(a.x, y1, a.z, "minecraft:dark_oak_stairs", { weirdo_direction: a.dir, upside_down_bit: false });
          p.set(a.x, CHAO + 6, a.z, "minecraft:dark_oak_stairs", { weirdo_direction: a.dir, upside_down_bit: true });
        }
      }
    }
    // forro: laje de abeto no alto do vão (y+6) e alçapões de carvalho-escuro sob o beiral (anel a 3 blocos do centro)
    for (let k = -1; k <= 1; k++) {
      p.set(c.x + k, CHAO + 6, c.z - 2, "minecraft:spruce_slab", { "minecraft:vertical_half": "top" });
      p.set(c.x + k, CHAO + 6, c.z + 2, "minecraft:spruce_slab", { "minecraft:vertical_half": "top" });
      p.set(c.x - 2, CHAO + 6, c.z + k, "minecraft:spruce_slab", { "minecraft:vertical_half": "top" });
      p.set(c.x + 2, CHAO + 6, c.z + k, "minecraft:spruce_slab", { "minecraft:vertical_half": "top" });
    }
    for (let k = -1; k <= 1; k++) {
      p.set(c.x + k, CHAO + 6, c.z - 3, "minecraft:dark_oak_trapdoor", { direction: 0, open_bit: false, upside_down_bit: true });
      p.set(c.x + k, CHAO + 6, c.z + 3, "minecraft:dark_oak_trapdoor", { direction: 0, open_bit: false, upside_down_bit: true });
    }
    // laje em cima das cercas: ninguém fica em meio bloco (nem no canto, fora do pad)
    for (let k = -1; k <= 1; k++) {
      for (const z of [c.z - 2, c.z + 2]) if (String(p.id(c.x + k, y1, z) ?? "").includes("fence")) p.set(c.x + k, CHAO + 2, z, "minecraft:spruce_slab", { "minecraft:vertical_half": "bottom" });
    }
    const bx = c.x - 4 * lado;
    if (String(p.id(bx, y1, c.z) ?? "").includes("fence")) {
      p.set(bx, CHAO + 2, c.z, "minecraft:spruce_slab", { "minecraft:vertical_half": "bottom" });
      p.set(bx, CHAO + 3, c.z, "minecraft:lantern", { hanging: false });
    }
    // luz de trás: cogumelo brilhante no lugar da lanterna-do-mar
    for (let dz = -1; dz <= 1; dz++) for (let dy = 1; dy <= 5; dy++) if (p.id(c.x + 3 * lado, CHAO + dy, c.z + dz) === "minecraft:sea_lantern") p.set(c.x + 3 * lado, CHAO + dy, c.z + dz, "minecraft:shroomlight");
    resultado.push({ sala: c.sala, feita: true });
  }
  return resultado;
}

// ============================================================================================================== FLORESTA
/** Escolha de bloco por peso estável (sem Math.random: a obra sai igual todas as vezes). @param {string[]} lista @param {number} a @param {number} b */
const mistura = (lista, a, b) => lista[(((a * 73856093) ^ (b * 19349663)) >>> 0) % lista.length];
const NASCEDOURO_R = 34; // raio dos pontos de nascimento das presas
const POSTE_R = 27; // raio dos postes de lanterna
const PRACA_R = 9; // praça central (chão liso)
/** Até onde vai a mata fechada em volta da área jogável (a barreira invisível fica em METADE + 1). */
const FORA = METADE + 14;
/** Altura do teto de copas (acima do chão): esconde o céu e a borda do mundo. */
const TETO_Y = 21;
const FOLHA = { persistent_bit: true, update_bit: false };

/** Altura do relevo (0 ou 1) numa posição RELATIVA ao centro da arena: ondulação larga e suave; a praça fica lisa. @param {number} dx @param {number} dz */
export function relevo(dx, dz) {
  const d = Math.hypot(dx, dz);
  if (d < PRACA_R + 3) return 0;
  const v = 0.5 + 0.8 * Math.sin(dx / 11.3 + 1.1) * Math.cos(dz / 13.7 - 0.4) + 0.35 * Math.sin((dx + dz) / 8.1);
  return v > 0.78 ? 1 : 0;
}

/** Que chão vai numa coluna: manchas largas de grama, musgo, podzol e terra solta (ruído suave, nada de xadrez). @param {number} dx @param {number} dz */
export function tipoDeChao(dx, dz) {
  const v = Math.sin(dx * 0.27 + 1.7) * Math.sin(dz * 0.23 - 0.6) + 0.6 * Math.sin((dx - dz) * 0.17) + 0.3 * Math.sin(dx * 0.61 + dz * 0.43);
  if (v > 1.0) return "minecraft:moss_block";
  if (v < -0.95) return "minecraft:podzol";
  if (v < -0.62) return "minecraft:coarse_dirt";
  return "minecraft:grass_block";
}

/** @param {number} vaga */
export function chaoDaVaga(vaga) {
  const c = centroDaVaga(vaga);
  return { cx: c.x, cz: c.z, y: (dx, dz) => CHAO + relevo(dx, dz) };
}

/**
 * Os pontos da arena de uma vaga (em coordenadas do mundo): nascimentos das presas, postes de lanterna, portão, câmara de fuga, monstro e as
 * 4 cápsulas (onde as presas capturadas ficam presas até serem resgatadas).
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
  const capsulas = [pt(-8, 3), pt(8, 3), pt(-6, 11), pt(6, 11)];
  return { centro: pt(0, 0), nascimentos: nasc, postes, portao, capsulas, monstro: pt(0, 6), camarote: { x: cx + 0.5, y: CHAO + 28, z: cz + 0.5 } };
}

/** Os dois lados da arena em coordenadas do mundo (para `dentro`). @param {number} vaga */
export function caixaDaVaga(vaga) {
  const c = centroDaVaga(vaga);
  return { x1: c.x - METADE - 1, x2: c.x + METADE + 1, z1: c.z - METADE - 1, z2: c.z + METADE + 1, y1: CHAO - 6, y2: CHAO + 40 };
}

/** @param {number} vaga */
export function areaDaVaga(vaga) {
  const c = centroDaVaga(vaga);
  const F = FORA + 3;
  return { from: { x: c.x - F, y: CHAO - 6, z: c.z - F }, to: { x: c.x + F, y: CHAO + 40, z: c.z + F } };
}

/** Marca (ou apaga) as lanternas dos postes sorteados. ativos = índices dos postes que têm lanterna agora. @param {Pincel} p @param {number} vaga @param {readonly number[]} ativos */
export function lanternasMarcar(p, vaga, ativos) {
  const { postes } = pontosDaVaga(vaga);
  postes.forEach((q, i) => {
    p.set(q.x, q.y + 4, q.z, ativos.includes(i) ? "minecraft:soul_lantern" : "minecraft:air", ativos.includes(i) ? { hanging: false } : undefined);
  });
}

/**
 * Mostra de longe o quanto o computador (aqui, o poste) já foi feito: 0 parado (lanterna de alma), 1 começou (lanterna comum),
 * 2 quase (lâmpada acesa), 3 pronto (apaga). @param {Pincel} p @param {number} vaga @param {number} i @param {number} etapa
 */
export function marcarProgresso(p, vaga, i, etapa) {
  const q = pontosDaVaga(vaga).postes[i];
  const bloco = ["minecraft:soul_lantern", "minecraft:lantern", "minecraft:redstone_lamp", "minecraft:air"][Math.max(0, Math.min(3, etapa))];
  p.set(q.x, q.y + 4, q.z, bloco, bloco.endsWith("lantern") ? { hanging: false } : undefined);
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

/** Praça central, portão, câmara de fuga e as cápsulas de captura. @param {Pincel} p @param {number} vaga */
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
  // cápsulas de captura: cela 5x5 de grades de ferro com chão de pedra negra e uma luz de alma dentro (a pessoa fica no centro)
  for (const q of pontosDaVaga(vaga).capsulas) {
    const y0 = q.y;
    p.fill(q.x - 2, y0, q.z - 2, q.x + 2, y0, q.z + 2, "minecraft:polished_blackstone");
    p.fill(q.x - 1, y0 + 1, q.z - 1, q.x + 1, y0 + 4, q.z + 1, "minecraft:air");
    for (let i = -2; i <= 2; i++) {
      for (let dy = 1; dy <= 4; dy++) {
        p.set(q.x + i, y0 + dy, q.z - 2, "minecraft:iron_bars");
        p.set(q.x + i, y0 + dy, q.z + 2, "minecraft:iron_bars");
        p.set(q.x - 2, y0 + dy, q.z + i, "minecraft:iron_bars");
        p.set(q.x + 2, y0 + dy, q.z + i, "minecraft:iron_bars");
      }
    }
    p.fill(q.x - 2, y0 + 5, q.z - 2, q.x + 2, y0 + 5, q.z + 2, "minecraft:polished_blackstone");
    p.set(q.x, y0 + 4, q.z, "minecraft:soul_lantern", { hanging: true });
    for (const [dx, dz] of [[-2, -2], [2, -2], [-2, 2], [2, 2]]) p.fill(q.x + dx, y0 + 1, q.z + dz, q.x + dx, y0 + 4, q.z + dz, "minecraft:polished_blackstone");
  }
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
 * A floresta de uma vaga: chão em manchas suaves, árvores de 4 espécies (mais densas para a borda), arbustos (esconderijos), pedras, troncos
 * caídos, praça com portão e cápsulas, 8 postes de lanterna, MATA FECHADA em volta + muralha de folhas + TETO DE COPAS (nada de céu nem de
 * vazio à vista), barreira invisível no limite e luz fraca escondida.
 * @param {Pincel} p @param {number} vaga
 */
export function* construirFloresta(p, vaga) {
  const { cx, cz } = chaoDaVaga(vaga);
  const rng = sorteador(7919 * (vaga + 3));
  const F = FORA + 2;
  yield* encher(p, cx - F, CHAO - 6, cz - F, cx + F, CHAO + 40, cz + F, "minecraft:air");
  yield* encher(p, cx - F, CHAO - 5, cz - F, cx + F, CHAO - 1, cz + F, "minecraft:dirt");
  // chão com relevo largo e manchas suaves
  for (let dz = -F; dz <= F; dz++) {
    for (let dx = -F; dx <= F; dx++) {
      const h = Math.abs(dx) <= METADE + 1 && Math.abs(dz) <= METADE + 1 ? relevo(dx, dz) : 0;
      if (h > 0) p.set(cx + dx, CHAO, cz + dz, "minecraft:dirt");
      p.set(cx + dx, CHAO + h, cz + dz, tipoDeChao(dx, dz));
    }
    if (dz % 3 === 0) yield;
  }
  yield* pracaEPortao(p, vaga);
  const pts = pontosDaVaga(vaga);
  const proibidos = [...pts.postes, ...pts.nascimentos, pts.monstro].map((q) => ({ x: q.x, z: q.z, r: 4 }));
  for (const q of pts.capsulas) proibidos.push({ x: q.x, z: q.z, r: 5 });
  for (const q of pts.postes) poste(p, q.x, q.y, q.z);
  const longe = (/** @type {number} */ x, /** @type {number} */ z, /** @type {number} */ r) => proibidos.every((q) => Math.hypot(q.x - x, q.z - z) > Math.max(r, q.r));
  // trilhas livres de árvore: 8 braços a partir da praça (por onde se corre)
  const trilha = (/** @type {number} */ dx, /** @type {number} */ dz) => {
    const a = Math.atan2(dz, dx);
    const k = (a / (Math.PI / 4) + 16) % 1;
    const rr = Math.hypot(dx, dz);
    return !(rr > PRACA_R && rr < METADE - 3 && Math.min(k, 1 - k) < 0.07 + 0.012 * (rr / 10));
  };
  let n = 0;
  // mata: árvores em grade de 3x3 com variação, ESPESSAS da borda para fora (a barreira fica em METADE + 1)
  for (let gz = -F + 1; gz <= F - 1; gz += 3) {
    for (let gx = -F + 1; gx <= F - 1; gx += 3) {
      const d = Math.hypot(gx, gz);
      if (d < PRACA_R + 4) continue;
      const bordaX = Math.max(Math.abs(gx), Math.abs(gz));
      const fora = bordaX > METADE - 2;
      const dens = fora ? 0.97 : 0.3 + 0.28 * (d / METADE);
      if (rng() > dens) continue;
      const dx = gx + Math.floor(rng() * 3) - 1, dz = gz + Math.floor(rng() * 3) - 1;
      const x = cx + dx, z = cz + dz;
      if (!fora && (!longe(x, z, 4) || !trilha(dx, dz))) continue;
      const y = CHAO + (fora ? 0 : relevo(dx, dz));
      const t = rng();
      if (fora) {
        if (t < 0.55) pinheiro(p, x, y, z, rng, 3);
        else carvalhoEscuro(p, x, y, z, rng);
      } else if (t < 0.34) carvalhoEscuro(p, x, y, z, rng);
      else if (t < 0.64) pinheiro(p, x, y, z, rng, 3);
      else if (t < 0.8) betula(p, x, y, z, rng);
      else carvalho(p, x, y, z, rng);
      n++;
      if (n % 6 === 0) yield;
    }
  }
  // arbustos (esconderijos), pedras e troncos caídos entre as árvores
  for (let i = 0; i < 110; i++) {
    const dx = Math.floor(rng() * (2 * METADE - 4)) - METADE + 2, dz = Math.floor(rng() * (2 * METADE - 4)) - METADE + 2;
    if (Math.hypot(dx, dz) < PRACA_R + 3 || !longe(cx + dx, cz + dz, 3) || !trilha(dx, dz)) continue;
    const x = cx + dx, z = cz + dz, y = CHAO + relevo(dx, dz);
    const t = rng();
    if (t < 0.55) arbusto(p, x, y, z, rng);
    else if (t < 0.8) pedregulho(p, x, y, z, rng, ["minecraft:mossy_cobblestone", "minecraft:cobblestone", "minecraft:stone"]);
    else troncoCaido(p, x, y, z, rng);
    if (i % 12 === 0) yield;
  }
  // samambaias, grama alta e cogumelos no chão (só onde há grama e ar em cima)
  for (let i = 0; i < 420; i++) {
    const dx = Math.floor(rng() * (2 * METADE)) - METADE, dz = Math.floor(rng() * (2 * METADE)) - METADE;
    if (Math.hypot(dx, dz) < PRACA_R + 1) continue;
    const x = cx + dx, z = cz + dz, y = CHAO + relevo(dx, dz);
    if (p.id(x, y + 1, z) === "minecraft:air" && p.id(x, y, z) === "minecraft:grass_block") {
      const r = rng();
      p.set(x, y + 1, z, r < 0.45 ? "minecraft:fern" : r < 0.9 ? "minecraft:short_grass" : "minecraft:brown_mushroom");
    }
  }
  yield;
  // muralha de folhas (do chão ao teto) no anel mais de fora, e o TETO DE COPAS por cima de tudo: nada de céu nem de vazio à vista
  const folha = "minecraft:dark_oak_leaves";
  for (let dz = -F; dz <= F; dz++) {
    for (let dx = -F; dx <= F; dx++) {
      const borda = Math.max(Math.abs(dx), Math.abs(dz)) >= F - 1;
      if (borda) p.fill(cx + dx, CHAO + 1, cz + dz, cx + dx, CHAO + TETO_Y + 1, cz + dz, folha, false, FOLHA);
      else if (rng() > 0.06 || Math.max(Math.abs(dx), Math.abs(dz)) > METADE) p.fill(cx + dx, CHAO + TETO_Y, cz + dz, cx + dx, CHAO + TETO_Y + 1, cz + dz, mistura([folha, folha, "minecraft:spruce_leaves", "minecraft:azalea_leaves"], dx, dz), false, FOLHA);
    }
    if (dz % 2 === 0) yield;
  }
  // barreira invisível no limite da área jogável (ninguém sai, ninguém joga pérola por cima)
  for (let i = -METADE - 1; i <= METADE + 1; i++) {
    for (const [dx, dz] of [[i, -METADE - 1], [i, METADE + 1], [-METADE - 1, i], [METADE + 1, i]]) {
      p.fill(cx + dx, CHAO, cz + dz, cx + dx, CHAO + TETO_Y, cz + dz, "minecraft:barrier");
    }
    if (i % 8 === 0) yield;
  }
  // luz fraca escondida debaixo das copas (dá para ver um pouco; os postes, o portão e as cápsulas são as luzes de verdade)
  for (let dz = -METADE + 5; dz <= METADE - 5; dz += 9) for (let dx = -METADE + 5; dx <= METADE - 5; dx += 9) p.set(cx + dx, CHAO + 12, cz + dz, "minecraft:light_block_5");
  yield;
}
