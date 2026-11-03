// @ts-check
// Árvore de Talentos: as regras puras. Nada aqui toca o jogo (tests/test_addon_talentos.py roda em Node).
//
// Os talentos são escolhidos SÓ no site (depois do login); o bot guarda e manda para o jogo na soma (/mc/sync). O jogo só aplica.
// A árvore com nomes, custos e requisitos fica no bot (site_api/talentos.py); aqui ficam os ids, o nível máximo de cada um e a conta
// dos efeitos. O teste confere que os dois lados batem.
// Nada é pay-to-win: os pontos vêm só de jogar (níveis das habilidades) e nenhum talento dá vantagem em PvP.

/** id → nível máximo */
export const TALENTOS = Object.freeze({
  min_vein: 1, min_olho: 3, min_veio: 3, min_pepita: 3, min_ritmo: 1,
  len_capitator: 1, len_olho: 3, len_copa: 3, len_muda: 2, len_ritmo: 1,
  faz_colheita: 1, faz_olho: 3, faz_farta: 3, faz_adubo: 2, faz_alcance: 1,
  com_olho: 3, com_orbe: 2, com_couro: 3, com_folego: 1,
  toca_embalo: 3, toca_dia: 2, toca_sabia: 1,
});

/** Nível de um talento (0 se não tem ou se veio algo estranho). @param {Record<string, number> | undefined} t @param {string} id */
export function nivelTal(t, id) {
  const max = /** @type {Record<string, number>} */ (TALENTOS)[id];
  const n = Number(t?.[id] ?? 0);
  return max && Number.isInteger(n) ? Math.max(0, Math.min(max, n)) : 0;
}

/** Só os ids conhecidos, com o nível dentro do limite. @param {any} t @returns {Record<string, number>} */
export function limparTalentos(t) {
  /** @type {Record<string, number>} */
  const r = {};
  if (!t || typeof t !== "object") return r;
  for (const id of Object.keys(TALENTOS)) {
    const n = nivelTal(t, id);
    if (n > 0) r[id] = n;
  }
  return r;
}

/**
 * Os números que o motor usa.
 * @param {Record<string, number> | undefined} t
 */
export function efeitos(t) {
  const n = (/** @type {string} */ id) => nivelTal(t, id);
  const geral = 0.05 * n("toca_sabia");
  return {
    /** multiplicador extra de pontos por habilidade (0.1 = +10%) */
    /** VeinMiner, Tree Capitator e colheita em área: liberados na árvore (o nível da habilidade aumenta o tamanho) */
    veinMiner: n("min_vein") > 0,
    capitator: n("len_capitator") > 0,
    colheitaArea: n("faz_colheita") > 0,
    ganho: { min: 0.1 * n("min_olho") + geral, len: 0.1 * n("len_olho") + geral, faz: 0.1 * n("faz_olho") + geral, com: 0.1 * n("com_olho") + geral, pvp: geral },
    veioExtra: 4 * n("min_veio"),
    pepita: 0.03 * n("min_pepita"),
    ritmoMin: n("min_ritmo") > 0,
    arvoreExtra: 16 * n("len_copa"),
    muda: [0, 0.5, 1][n("len_muda")],
    ritmoLen: n("len_ritmo") > 0,
    farta: 0.05 * n("faz_farta"),
    adubo: 0.15 * n("faz_adubo"),
    raioExtra: n("faz_alcance"),
    orbeExtra: n("com_orbe"),
    couro: n("com_couro"),
    folego: n("com_folego") > 0,
    embalo: 0.04 * n("toca_embalo"),
    dia: 150 * n("toca_dia"),
  };
}

// ---------------------------------------------------------------------------------------------- Embalo (combo)
/** Ações seguidas com no máximo este intervalo aquecem o Embalo. */
export const EMBALO_JANELA_MS = 8000;
/** Ações para o Embalo chegar ao máximo. */
export const EMBALO_CHEIO = 20;

/**
 * Conta mais uma ação no Embalo e devolve o multiplicador (1 = sem bônus). Muda `estado`.
 * @param {{ ultimo: number, combo: number }} estado @param {number} agora ms @param {number} bonusMax 0.15 = até +15%
 */
export function embalar(estado, agora, bonusMax) {
  estado.combo = agora - estado.ultimo <= EMBALO_JANELA_MS ? Math.min(EMBALO_CHEIO, estado.combo + 1) : 1;
  estado.ultimo = agora;
  return 1 + bonusMax * Math.min(1, estado.combo / EMBALO_CHEIO);
}

// ---------------------------------------------------------------------------------------------- Primeiro Raio do Dia
/**
 * Pontos extras do bônus do dia (dobra os primeiros `limite` pontos de cada dia). Muda `estado`.
 * @param {{ d: string, s: number }} estado @param {string} hoje @param {number} pts @param {number} limite
 */
export function bonusDoDia(estado, hoje, pts, limite) {
  if (estado.d !== hoje) {
    estado.d = hoje;
    estado.s = 0;
  }
  if (pts <= 0 || limite <= 0) return 0;
  const extra = Math.max(0, Math.min(pts, limite - estado.s));
  estado.s += extra;
  return extra;
}

// ---------------------------------------------------------------------------------------------- Ritmo (sequência rápida)
/** Quantas ações em quanto tempo disparam o efeito, e qual efeito. */
export const RITMO = Object.freeze({
  min: { n: 12, janela: 30000, efeito: "haste", seg: 20 },
  len: { n: 24, janela: 30000, efeito: "haste", seg: 20 },
  com: { n: 8, janela: 40000, efeito: "regeneration", seg: 8 },
});

/**
 * Registra uma ação; true quando completa a sequência (e recomeça a contagem). Muda `lista`.
 * @param {number[]} lista @param {number} agora @param {{ n: number, janela: number }} regra
 */
export function contarRitmo(lista, agora, regra) {
  while (lista.length && agora - lista[0] > regra.janela) lista.shift();
  lista.push(agora);
  if (lista.length < regra.n) return false;
  lista.length = 0;
  return true;
}

// ---------------------------------------------------------------------------------------------- tabelas
/** Muda que nasce de cada tronco (Replantio). */
export const MUDA_DE = Object.freeze({
  oak_log: "oak_sapling", birch_log: "birch_sapling", spruce_log: "spruce_sapling", jungle_log: "jungle_sapling", acacia_log: "acacia_sapling",
  dark_oak_log: "dark_oak_sapling", cherry_log: "cherry_sapling", pale_oak_log: "pale_oak_sapling", mangrove_log: "mangrove_propagule",
  crimson_stem: "crimson_fungus", warped_stem: "warped_fungus",
});
/** Solo onde cada muda pega. */
export const SOLO_DA_MUDA = Object.freeze({
  crimson_fungus: ["crimson_nylium", "warped_nylium", "soul_soil", "grass_block", "dirt", "podzol", "mycelium", "moss_block"],
  warped_fungus: ["crimson_nylium", "warped_nylium", "soul_soil", "grass_block", "dirt", "podzol", "mycelium", "moss_block"],
  _: ["grass_block", "dirt", "coarse_dirt", "podzol", "dirt_with_roots", "moss_block", "mud", "muddy_mangrove_roots", "farmland", "mycelium"],
});
/** O que a Colheita Farta solta a mais. */
export const PRODUTO_PLANTA = Object.freeze({
  wheat: "wheat", carrots: "carrot", potatoes: "potato", beetroot: "beetroot", nether_wart: "nether_wart", sweet_berry_bush: "sweet_berries",
  melon_block: "melon_slice", pumpkin: "pumpkin",
});
/** O que a Pepita da Sorte solta a mais, por família de minério (detrito antigo não duplica). */
export const PRODUTO_MINERIO = Object.freeze({
  carvao: "coal", cobre: "raw_copper", ferro: "raw_iron", ouro: "raw_gold", ouro_nether: "gold_nugget", redstone: "redstone", lapis: "lapis_lazuli",
  diamante: "diamond", esmeralda: "emerald", quartzo: "quartz",
});

/** Pontos de talento ganhos pelos níveis (igual ao bot): 1 por nível e +1 no nível 10. @param {Record<string, number>} niveis */
export function pontosDeTalento(niveis) {
  let t = 0;
  for (const n of Object.values(niveis)) {
    const v = Math.max(0, Math.min(10, Math.floor(Number(n) || 0)));
    t += v + (v >= 10 ? 1 : 0);
  }
  return t;
}

/**
 * Linhas dos talentos ativos (para o menu do jogo).
 * @param {Record<string, number> | undefined} t @returns {string[]}
 */
export function resumoTalentos(t) {
  const e = efeitos(t);
  const pct = (/** @type {number} */ x) => `${Math.round(x * 100)}%`;
  /** @type {string[]} */
  const l = [];
  const nomes = /** @type {const} */ ([["min", "Mineração"], ["len", "Lenhador"], ["faz", "Fazendeiro"], ["com", "Combate"]]);
  if (e.veinMiner) l.push("VeinMiner liberado");
  if (e.capitator) l.push("Tree Capitator liberado");
  if (e.colheitaArea) l.push("Colheita em área liberada");
  for (const [h, nome] of nomes) if (e.ganho[h] > 0) l.push(`+${pct(e.ganho[h])} de pontos de ${nome}`);
  if (e.veioExtra) l.push(`VeinMiner +${e.veioExtra} blocos`);
  if (e.pepita) l.push(`${pct(e.pepita)} de chance de minério extra`);
  if (e.ritmoMin) l.push("Ritmo de Picareta (Pressa)");
  if (e.arvoreExtra) l.push(`Tree Capitator +${e.arvoreExtra} troncos`);
  if (e.muda) l.push(`Replantio ${pct(e.muda)}`);
  if (e.ritmoLen) l.push("Ritmo de Machado (Pressa)");
  if (e.farta) l.push(`${pct(e.farta)} de chance de colheita extra`);
  if (e.adubo) l.push(`Adubo Natural ${pct(e.adubo)}`);
  if (e.raioExtra) l.push(`Colheita em área +${e.raioExtra} de raio`);
  if (e.orbeExtra) l.push(`+${e.orbeExtra} orbe(s) de XP por monstro`);
  if (e.couro) l.push(`-${e.couro} ponto(s) perdidos ao morrer`);
  if (e.folego) l.push("Fôlego de Caçador (Regeneração)");
  if (e.embalo) l.push(`Embalo até +${pct(e.embalo)}`);
  if (e.dia) l.push(`Primeiros ${e.dia} pontos do dia em dobro`);
  return l;
}
