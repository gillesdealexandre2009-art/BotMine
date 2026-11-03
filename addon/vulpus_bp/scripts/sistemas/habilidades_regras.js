// @ts-check
// Pontos de Habilidade (sugestão da comunidade): as regras puras. Nada aqui toca o jogo (tests/test_addon_habilidades.py roda em Node).
//
// Cada habilidade sobe com a ação dela e pode cair quando se morre. Quanto mais nível, mais benefício na própria habilidade:
//  ⛏ Mineração → VeinMiner (agachado + picareta quebra o veio inteiro do minério)
//  🪓 Lenhador  → Tree Capitator (agachado + machado derruba a árvore inteira; casa de tronco NUNCA cai: veja ehArvoreNatural)
//  🌾 Fazendeiro → colheita em área (agachado + enxada colhe as plantas maduras em volta e replanta com a semente que caiu)
//  Os três se LIBERAM na Árvore de Talentos do site (talentos_regras.js); o nível só aumenta o tamanho.
//  🗡 Combate   → XP extra ao vencer monstros
//  ⚔ PvP        → títulos (só visual: PvP não ganha vantagem por nível)
// Anti-farm: cada habilidade tem um teto de pontos por minuto, bloco posto pela própria pessoa não rende e PvP tem o freio por dupla.

export const HABILIDADES = Object.freeze([
  { id: "min", nome: "Mineração", icone: "textures/items/iron_pickaxe", cor: "§b" },
  { id: "len", nome: "Lenhador", icone: "textures/items/iron_axe", cor: "§6" },
  { id: "faz", nome: "Fazendeiro", icone: "textures/items/wheat", cor: "§a" },
  { id: "com", nome: "Combate", icone: "textures/items/iron_sword", cor: "§c" },
  { id: "pvp", nome: "PvP", icone: "textures/items/diamond_sword", cor: "§d" },
]);
/** Pontos acumulados para chegar a cada nível (índice = nível). */
export const NIVEIS = Object.freeze([0, 60, 180, 400, 700, 1100, 1600, 2300, 3200, 4300, 5600]);
export const NIVEL_MAX = NIVEIS.length - 1;
/** Teto de pontos por minuto em cada habilidade (fazenda automática de monstro, de cana etc. não dispara ninguém). */
export const TETO_POR_MINUTO = Object.freeze({ min: 90, len: 60, faz: 60, com: 45, pvp: 30 });

/** @param {number} pontos */
export function nivelDe(pontos) {
  let n = 0;
  for (let i = 0; i < NIVEIS.length; i++) if (pontos >= NIVEIS[i]) n = i;
  return n;
}

/** Progresso dentro do nível: [pontos no nível, pontos para o próximo] (no máximo: [0, 0]). @param {number} pontos */
export function progresso(pontos) {
  const n = nivelDe(pontos);
  if (n >= NIVEL_MAX) return [0, 0];
  return [pontos - NIVEIS[n], NIVEIS[n + 1] - NIVEIS[n]];
}

// ---------------------------------------------------------------------------------------------- pontos por ação
/** Minérios: família (variantes de deepslate e o redstone aceso contam como o mesmo) e pontos. */
/** @type {Record<string, [string, number]>} */
export const MINERIOS = {
  coal_ore: ["carvao", 1], deepslate_coal_ore: ["carvao", 1],
  copper_ore: ["cobre", 1], deepslate_copper_ore: ["cobre", 1],
  iron_ore: ["ferro", 2], deepslate_iron_ore: ["ferro", 2],
  gold_ore: ["ouro", 3], deepslate_gold_ore: ["ouro", 3], nether_gold_ore: ["ouro_nether", 1],
  redstone_ore: ["redstone", 2], deepslate_redstone_ore: ["redstone", 2], lit_redstone_ore: ["redstone", 2], lit_deepslate_redstone_ore: ["redstone", 2],
  lapis_ore: ["lapis", 3], deepslate_lapis_ore: ["lapis", 3],
  diamond_ore: ["diamante", 8], deepslate_diamond_ore: ["diamante", 8],
  emerald_ore: ["esmeralda", 10], deepslate_emerald_ore: ["esmeralda", 10],
  quartz_ore: ["quartzo", 1], ancient_debris: ["detrito", 15],
};
/** XP que o minério daria (orbes), para o VeinMiner não tirar XP de ninguém. */
export const XP_MINERIO = Object.freeze({ carvao: 1, cobre: 0, ferro: 0, ouro: 0, ouro_nether: 1, redstone: 2, lapis: 3, diamante: 4, esmeralda: 4, quartzo: 2, detrito: 0 });

/** @param {string} id sem "minecraft:" */
export const ehTronco = (id) => /(_log|_stem)$/.test(id) && !id.startsWith("stripped_");
/** @param {string} id */
export const ehFolha = (id) => /(_leaves|_leaves_flowered|_wart_block)$/.test(id) || id === "shroomlight";
/** Blocos de construção: perto do tronco, é casa (Tree Capitator não age). @param {string} id */
export const ehConstrucao = (id) => /(_planks|_stairs|_slab|_fence|_fence_gate|_door|_trapdoor|_wall|glass|_pane|^torch|_torch|lantern|chest|crafting_table|furnace|barrel|bookshelf|_sign|carpet|wool|_bed|bricks?$|concrete|terracotta|ladder)/.test(id);

/** Plantas: estado da idade e o valor maduro. */
/** @type {Record<string, [string, number]>} */
export const PLANTAS = {
  wheat: ["growth", 7], carrots: ["growth", 7], potatoes: ["growth", 7], beetroot: ["growth", 7], nether_wart: ["age", 3], sweet_berry_bush: ["growth", 3],
};
/** Semente que replanta cada planta. */
export const SEMENTE = Object.freeze({ wheat: "wheat_seeds", carrots: "carrot", potatoes: "potato", beetroot: "beetroot_seeds", nether_wart: "nether_wart" });

/**
 * Pontos de quebrar um bloco (0 = não conta). `estados` só importa para plantas.
 * @param {string} id sem "minecraft:" @param {Record<string, any>} [estados]
 * @returns {{ hab: "min" | "len" | "faz", pts: number } | null}
 */
export function pontosDeBloco(id, estados = {}) {
  const m = /** @type {Record<string, [string, number]>} */ (MINERIOS)[id];
  if (m) return { hab: "min", pts: m[1] };
  if (ehTronco(id)) return { hab: "len", pts: 1 };
  const pl = /** @type {Record<string, [string, number]>} */ (PLANTAS)[id];
  if (pl) return Number(estados[pl[0]] ?? 0) >= pl[1] ? { hab: "faz", pts: 1 } : null;
  if (id === "melon_block" || id === "pumpkin") return { hab: "faz", pts: 1 };
  return null;
}

/** Pontos por monstro vencido (o resto dos hostis vale 1). */
export const MONSTROS = Object.freeze({
  creeper: 2, enderman: 3, blaze: 3, witch: 3, wither_skeleton: 4, ravager: 6, evocation_illager: 6, vindicator: 3, pillager: 2, piglin_brute: 5,
  guardian: 3, elder_guardian: 25, warden: 40, wither: 60, ender_dragon: 80, breeze: 4, phantom: 2, ghast: 4, shulker: 3, hoglin: 2, zoglin: 3,
});
/** @param {string} id sem "minecraft:" */
export const pontosDeMonstro = (id) => /** @type {Record<string, number>} */ (MONSTROS)[id] ?? 1;
/** Quanto se perde ao morrer. */
export const PERDA = Object.freeze({ morte_pve: { hab: "com", pts: 3 }, morte_pvp: { hab: "pvp", pts: 5 } });
export const PONTOS_ABATE_PVP = 5;

// ---------------------------------------------------------------------------------------------- benefícios por nível
/** Tamanho máximo do veio (0 = ainda não liberado). @param {number} nivel */
export const tamanhoVeio = (nivel) => (nivel >= 10 ? 48 : nivel >= 8 ? 32 : nivel >= 6 ? 20 : nivel >= 4 ? 12 : nivel >= 2 ? 6 : 0);
/** Troncos máximos do Tree Capitator. @param {number} nivel */
export const tamanhoArvore = (nivel) => (nivel >= 8 ? 96 : nivel >= 5 ? 48 : nivel >= 2 ? 24 : 0);
/** Raio da colheita em área (1 = 3x3, 2 = 5x5). @param {number} nivel */
export const raioColheita = (nivel) => (nivel >= 6 ? 2 : nivel >= 2 ? 1 : 0);
/** Orbes de XP extras por monstro. @param {number} nivel */
export const xpExtra = (nivel) => (nivel >= 8 ? 3 : nivel >= 5 ? 2 : nivel >= 2 ? 1 : 0);
/** Título do PvP (só visual). @param {number} nivel */
export const tituloPvp = (nivel) => ["", "", "Brigão", "Brigão", "Duelista", "Duelista", "Gladiador", "Gladiador", "Campeão", "Campeão", "Lenda da Toca"][Math.min(nivel, 10)];

/** Descrição dos benefícios de cada habilidade por nível (para o menu). */
/** @type {Record<string, [number, string][]>} */
export const BENEFICIOS = {
  min: [[1, "VeinMiner (libere na Árvore de Talentos do site): veio de até 6"], [4, "VeinMiner até 12"], [6, "VeinMiner até 20"], [8, "VeinMiner até 32"], [10, "VeinMiner até 48"]],
  len: [[1, "Tree Capitator (libere na Árvore de Talentos do site): até 24 troncos"], [5, "Tree Capitator até 48"], [8, "Tree Capitator até 96"]],
  faz: [[1, "Colheita em área (libere na Árvore de Talentos do site): 3x3, replantando"], [6, "Colheita em área 5x5"]],
  com: [[2, "+1 orbe de XP por monstro"], [5, "+2 orbes"], [8, "+3 orbes"]],
  pvp: [[2, "Título Brigão"], [4, "Título Duelista"], [6, "Título Gladiador"], [8, "Título Campeão"], [10, "Título Lenda da Toca"]],
};

// ---------------------------------------------------------------------------------------------- teto por minuto
/**
 * Quanto realmente entra, respeitando o teto do minuto. Muda `janela` (minuto → já somado).
 * @param {{ min: number, soma: number }} janela @param {number} minutoAtual @param {number} pts @param {number} teto
 */
export function aplicarTeto(janela, minutoAtual, pts, teto) {
  if (janela.min !== minutoAtual) {
    janela.min = minutoAtual;
    janela.soma = 0;
  }
  if (pts <= 0) return pts;
  const entra = Math.max(0, Math.min(pts, teto - janela.soma));
  janela.soma += entra;
  return entra;
}

// ---------------------------------------------------------------------------------------------- busca do veio e da árvore
/** @typedef {{ x: number, y: number, z: number }} P */
const VIZ6 = [[1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1]];
const VIZ26 = [];
for (let dx = -1; dx <= 1; dx++) for (let dy = -1; dy <= 1; dy++) for (let dz = -1; dz <= 1; dz++) if (dx || dy || dz) VIZ26.push([dx, dy, dz]);

/**
 * Blocos ligados ao inicial que passam no filtro (busca em largura, mais perto primeiro), sem o inicial. Para no `max`.
 * @param {P} ini @param {(p: P) => boolean} igual @param {number} max @param {boolean} diagonais @param {number} [raio] distância máxima de cada eixo
 */
export function ligados(ini, igual, max, diagonais, raio = 8) {
  const viz = diagonais ? VIZ26 : VIZ6;
  const vistos = new Set([`${ini.x},${ini.y},${ini.z}`]);
  /** @type {P[]} */
  const fila = [ini];
  /** @type {P[]} */
  const achados = [];
  while (fila.length && achados.length < max) {
    const p = /** @type {P} */ (fila.shift());
    for (const [dx, dy, dz] of viz) {
      const q = { x: p.x + dx, y: p.y + dy, z: p.z + dz };
      const k = `${q.x},${q.y},${q.z}`;
      if (vistos.has(k)) continue;
      vistos.add(k);
      if (Math.abs(q.x - ini.x) > raio || Math.abs(q.y - ini.y) > raio * 3 || Math.abs(q.z - ini.z) > raio) continue;
      if (!igual(q)) continue;
      achados.push(q);
      fila.push(q);
      if (achados.length >= max) break;
    }
  }
  return achados;
}

/**
 * É uma árvore natural? Só então o Tree Capitator age. Regras: tem folhas encostadas nos troncos (pelo menos 4), nenhum bloco de
 * construção encosta em nenhum tronco, e os troncos não se espalham demais na horizontal (casa de tronco é larga, árvore é alta).
 * @param {P[]} troncos inclui o inicial @param {(p: P) => string} idEm id sem "minecraft:" ("" = ar ou fora de carga)
 */
export function ehArvoreNatural(troncos, idEm) {
  if (troncos.length === 0) return false;
  let folhas = 0;
  const xs = troncos.map((t) => t.x), zs = troncos.map((t) => t.z), ys = troncos.map((t) => t.y);
  const largura = Math.max(Math.max(...xs) - Math.min(...xs), Math.max(...zs) - Math.min(...zs));
  const altura = Math.max(...ys) - Math.min(...ys);
  if (largura > 8 || (largura > 4 && altura < largura)) return false;
  const conjunto = new Set(troncos.map((t) => `${t.x},${t.y},${t.z}`));
  for (const t of troncos) {
    for (const [dx, dy, dz] of VIZ6) {
      const q = { x: t.x + dx, y: t.y + dy, z: t.z + dz };
      if (conjunto.has(`${q.x},${q.y},${q.z}`)) continue;
      const id = idEm(q);
      if (!id) continue;
      if (ehConstrucao(id)) return false;
      if (ehFolha(id)) folhas++;
    }
  }
  return folhas >= 4;
}

/** Família do minério (para o veio só seguir o mesmo minério). @param {string} id */
export const familiaMinerio = (id) => /** @type {Record<string, [string, number]>} */ (MINERIOS)[id]?.[0] ?? "";
