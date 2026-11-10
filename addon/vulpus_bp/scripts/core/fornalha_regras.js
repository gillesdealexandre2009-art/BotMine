// @ts-check
// Regras puras da Fornalha do Nether (sem nada do Minecraft: dá para testar em Node puro).
// A fornalha é um bloco próprio que nunca apaga e funde mais rápido que a comum; quem encosta leva dano, como no cacto.
// Princípio: o jogador NUNCA perde item. A fila de fundição guarda a entrada e o quanto já saiu; ao quebrar, tudo volta.

export const ID_BLOCO = "vulpus:fornalha_nether";
export const ESTADO_ACESA = "vulpus:acesa";
export const ID_ISQUEIRO = "minecraft:flint_and_steel";

/** Tempo da fornalha comum por item (200 ticks = 10 s). Todas as receitas de fornalha do jogo usam esse valor. */
export const TICKS_BASE = 200;
export const TICKS_POR_SEGUNDO = 20;

/** @typedef {{ produto: string, ticks: number, xp: number }} Receita  xp = experiência por item fundido (0 = não conferida) */

/**
 * Experiência por item fundido (vanilla). SÓ entram valores conferidos em fonte externa durante a revisão: ferro-minério 0,7, ouro-minério 1,
 * detrito ancestral 2 e carvão-minério 0,1. Os demais ficam em 0 (sem XP) até alguém conferir na wiki e preencher; o código de coleta já
 * entrega o XP de qualquer receita que ganhe valor aqui. A carne podre → couro não é receita vanilla (não há valor oficial): sem XP.
 * @type {Readonly<Record<string, number>>}
 */
export const XP_CONFERIDO = Object.freeze({
  "minecraft:iron_ore": 0.7,
  "minecraft:gold_ore": 1,
  "minecraft:ancient_debris": 2,
  "minecraft:coal_ore": 0.1,
});

const CORES = ["white", "orange", "magenta", "light_blue", "yellow", "lime", "pink", "gray", "light_gray", "cyan", "purple", "blue", "brown", "green", "red", "black"];
const MADEIRAS = ["oak", "spruce", "birch", "jungle", "acacia", "dark_oak", "mangrove", "cherry", "pale_oak"];

/** @type {[string, string][]} */
const BASE = [
  // minérios e metais
  ["minecraft:iron_ore", "minecraft:iron_ingot"],
  ["minecraft:deepslate_iron_ore", "minecraft:iron_ingot"],
  ["minecraft:raw_iron", "minecraft:iron_ingot"],
  ["minecraft:gold_ore", "minecraft:gold_ingot"],
  ["minecraft:deepslate_gold_ore", "minecraft:gold_ingot"],
  ["minecraft:nether_gold_ore", "minecraft:gold_ingot"],
  ["minecraft:raw_gold", "minecraft:gold_ingot"],
  ["minecraft:copper_ore", "minecraft:copper_ingot"],
  ["minecraft:deepslate_copper_ore", "minecraft:copper_ingot"],
  ["minecraft:raw_copper", "minecraft:copper_ingot"],
  ["minecraft:ancient_debris", "minecraft:netherite_scrap"],
  ["minecraft:coal_ore", "minecraft:coal"],
  ["minecraft:deepslate_coal_ore", "minecraft:coal"],
  ["minecraft:lapis_ore", "minecraft:lapis_lazuli"],
  ["minecraft:deepslate_lapis_ore", "minecraft:lapis_lazuli"],
  ["minecraft:redstone_ore", "minecraft:redstone"],
  ["minecraft:deepslate_redstone_ore", "minecraft:redstone"],
  ["minecraft:diamond_ore", "minecraft:diamond"],
  ["minecraft:deepslate_diamond_ore", "minecraft:diamond"],
  ["minecraft:emerald_ore", "minecraft:emerald"],
  ["minecraft:deepslate_emerald_ore", "minecraft:emerald"],
  ["minecraft:quartz_ore", "minecraft:quartz"],
  // blocos
  ["minecraft:cobblestone", "minecraft:stone"],
  ["minecraft:cobbled_deepslate", "minecraft:deepslate"],
  ["minecraft:stone", "minecraft:smooth_stone"],
  ["minecraft:sand", "minecraft:glass"],
  ["minecraft:red_sand", "minecraft:glass"],
  ["minecraft:clay", "minecraft:hardened_clay"],
  ["minecraft:clay_ball", "minecraft:brick"],
  ["minecraft:netherrack", "minecraft:netherbrick"],
  ["minecraft:stone_bricks", "minecraft:cracked_stone_bricks"],
  ["minecraft:nether_brick", "minecraft:cracked_nether_bricks"],
  ["minecraft:deepslate_bricks", "minecraft:cracked_deepslate_bricks"],
  ["minecraft:deepslate_tiles", "minecraft:cracked_deepslate_tiles"],
  ["minecraft:polished_blackstone_bricks", "minecraft:cracked_polished_blackstone_bricks"],
  ["minecraft:quartz_block", "minecraft:smooth_quartz"],
  ["minecraft:sandstone", "minecraft:smooth_sandstone"],
  ["minecraft:red_sandstone", "minecraft:smooth_red_sandstone"],
  ["minecraft:basalt", "minecraft:smooth_basalt"],
  ["minecraft:wet_sponge", "minecraft:sponge"],
  ["minecraft:cactus", "minecraft:green_dye"],
  ["minecraft:sea_pickle", "minecraft:lime_dye"],
  ["minecraft:kelp", "minecraft:dried_kelp"],
  ["minecraft:chorus_fruit", "minecraft:popped_chorus_fruit"],
  // comida
  ["minecraft:beef", "minecraft:cooked_beef"],
  ["minecraft:porkchop", "minecraft:cooked_porkchop"],
  ["minecraft:chicken", "minecraft:cooked_chicken"],
  ["minecraft:mutton", "minecraft:cooked_mutton"],
  ["minecraft:rabbit", "minecraft:cooked_rabbit"],
  ["minecraft:cod", "minecraft:cooked_cod"],
  ["minecraft:salmon", "minecraft:cooked_salmon"],
  ["minecraft:potato", "minecraft:baked_potato"],
  // carne podre vira couro (mesma receita das fornalhas comuns: recipes/carne_podre_para_couro.json)
  ["minecraft:rotten_flesh", "minecraft:leather"],
  // terracota colorida → terracota vidrada (no Bedrock a cinza-clara vidrada se chama "silver")
  ...CORES.map(/** @returns {[string, string]} */ (c) => [`minecraft:${c}_terracotta`, `minecraft:${c === "light_gray" ? "silver" : c}_glazed_terracotta`]),
  // toda madeira que queima (tronco, tronco descascado, "wood" e "wood" descascada) vira carvão vegetal
  ...MADEIRAS.flatMap(/** @returns {[string, string][]} */ (m) => [`${m}_log`, `stripped_${m}_log`, `${m}_wood`, `stripped_${m}_wood`].map((id) => [`minecraft:${id}`, "minecraft:charcoal"])),
];

/** @type {Readonly<Record<string, Receita>>} */
export const RECEITAS = Object.freeze(Object.fromEntries(BASE.map(([entrada, produto]) => [entrada, { produto, ticks: TICKS_BASE, xp: XP_CONFERIDO[entrada] ?? 0 }])));

export const VELOCIDADE_MIN = 1;
export const VELOCIDADE_MAX = 10;
export const MAX_FILA_PADRAO = 4;
export const MAX_LOTE_PADRAO = 64;
export const TICKS_MINIMO_POR_ITEM = 10; // meio segundo: mesmo no máximo, a fundição não é instantânea

/** @param {string} id */
export const receitaDe = (id) => RECEITAS[id];

/**
 * Quanto cada item demora (ms), dado o tempo base e o fator de velocidade (2 = o dobro da fornalha comum).
 * @param {number} ticksBase
 * @param {number} velocidade
 */
export function msPorItem(ticksBase, velocidade) {
  const v = limitar(Number(velocidade) || VELOCIDADE_MIN, VELOCIDADE_MIN, VELOCIDADE_MAX);
  const ticks = Math.max(TICKS_MINIMO_POR_ITEM, Math.round(ticksBase / v));
  return Math.round((ticks / TICKS_POR_SEGUNDO) * 1000);
}

/**
 * @param {number} n @param {number} min @param {number} max
 */
export const limitar = (n, min, max) => Math.min(max, Math.max(min, Number.isFinite(n) ? n : min));

/**
 * @typedef {object} Trabalho
 * @property {string} dono   id do jogador que colocou
 * @property {string} nome   nome do jogador (só para mostrar no menu)
 * @property {string} entrada  typeId do item posto
 * @property {string} produto  typeId do resultado
 * @property {number} qtd    quantos itens foram postos
 * @property {number} inicio  ms (Date.now) em que começou
 * @property {number} msItem  ms por item
 * @property {number} entregue  quantos produtos já foram coletados
 * @property {number} [xp]  experiência por item (0 se a receita não tem valor conferido)
 */

/**
 * Cria um trabalho novo (ou explica por que não dá).
 * @param {{ dono: string, nome?: string, entrada: string, qtd: number, velocidade: number, agora: number, fila: Trabalho[], maxFila?: number, maxLote?: number }} p
 * @returns {{ ok: true, trabalho: Trabalho } | { ok: false, motivo: "sem_receita" | "fila_cheia" | "quantidade" }}
 */
export function criarTrabalho({ dono, nome = "", entrada, qtd, velocidade, agora, fila, maxFila = MAX_FILA_PADRAO, maxLote = MAX_LOTE_PADRAO }) {
  const rec = receitaDe(entrada);
  if (!rec) return { ok: false, motivo: "sem_receita" };
  if (fila.length >= maxFila) return { ok: false, motivo: "fila_cheia" };
  if (!Number.isInteger(qtd) || qtd < 1 || qtd > maxLote) return { ok: false, motivo: "quantidade" };
  // UM LOTE POR VEZ: o novo começa quando o último da fila acaba (senão 4 lotes fundiriam juntos e a velocidade real seria 4× a anunciada)
  const inicio = Math.max(agora, fimDaFila(fila));
  return { ok: true, trabalho: { dono, nome, entrada, produto: rec.produto, qtd, inicio, msItem: msPorItem(rec.ticks, velocidade), entregue: 0, xp: rec.xp } };
}

/**
 * Quando o último lote da fila acaba (ms). Fila vazia = 0.
 * @param {Trabalho[]} fila
 */
export function fimDaFila(fila) {
  let fim = 0;
  for (const t of fila) if (t && Number.isFinite(t.inicio) && Number.isFinite(t.msItem) && Number.isFinite(t.qtd)) fim = Math.max(fim, t.inicio + t.qtd * t.msItem);
  return fim;
}

/**
 * Quantos produtos do trabalho já estão prontos (inclui os já coletados).
 * @param {Trabalho} t @param {number} agora
 */
export function prontosDe(t, agora) {
  if (t.msItem <= 0) return t.qtd;
  return limitar(Math.floor((agora - t.inicio) / t.msItem), 0, t.qtd);
}

/**
 * Coleta o que já saiu. Quem coleta só leva o que é seu (dono), a menos que `qualquer` seja true (a staff).
 * Devolve o que entregar, a fila nova e quantos ainda faltam. Não muda a fila recebida.
 * @param {Trabalho[]} fila @param {number} agora @param {string} dono @param {boolean} [qualquer]
 * `xp` é a experiência (fracionária) do que saiu; use xpDeColeta para virar inteiro.
 * @returns {{ entregar: { id: string, qtd: number }[], fila: Trabalho[], faltam: number, xp: number }}
 */
export function coletar(fila, agora, dono, qualquer = false) {
  /** @type {Map<string, number>} */
  const soma = new Map();
  /** @type {Trabalho[]} */
  const nova = [];
  let faltam = 0;
  let xp = 0;
  for (const t of fila) {
    if (!qualquer && t.dono !== dono) {
      nova.push(t);
      continue;
    }
    const pronto = prontosDe(t, agora);
    const sai = pronto - t.entregue;
    if (sai > 0) {
      soma.set(t.produto, (soma.get(t.produto) ?? 0) + sai);
      xp += sai * (Number.isFinite(t.xp) ? /** @type {number} */ (t.xp) : 0);
    }
    const resto = { ...t, entregue: pronto };
    if (pronto < t.qtd) {
      nova.push(resto);
      faltam += t.qtd - pronto;
    }
  }
  return { entregar: [...soma].map(([id, qtd]) => ({ id, qtd })), fila: nova, faltam, xp };
}

/**
 * XP inteiro de uma coleta, como a fornalha comum: a parte inteira sempre, e a fração vira +1 com essa probabilidade.
 * @param {number} xpTotal  XP fracionário (soma de qtd × xp por item)
 * @param {number} aleatorio  número em [0, 1) (injetado: dá para testar)
 */
export function xpDeColeta(xpTotal, aleatorio) {
  if (!Number.isFinite(xpTotal) || xpTotal <= 0) return 0;
  const inteiro = Math.floor(xpTotal);
  return inteiro + (aleatorio < xpTotal - inteiro ? 1 : 0);
}

/**
 * Ao quebrar a fornalha (ou perdê-la): devolve TUDO. O que já saiu e não foi coletado vira produto; o que ainda não fundiu volta como entrada.
 * @param {Trabalho[]} fila @param {number} agora
 * @returns {{ id: string, qtd: number }[]}
 */
export function liquidar(fila, agora) {
  /** @type {Map<string, number>} */
  const soma = new Map();
  const add = (/** @type {string} */ id, /** @type {number} */ n) => {
    if (n > 0) soma.set(id, (soma.get(id) ?? 0) + n);
  };
  for (const t of fila) {
    const pronto = prontosDe(t, agora);
    add(t.produto, pronto - t.entregue);
    add(t.entrada, t.qtd - pronto);
  }
  return [...soma].map(([id, qtd]) => ({ id, qtd }));
}

/**
 * Normaliza uma fila lida do disco (descarta lixo, nunca lança).
 * @param {unknown} bruto
 * @returns {Trabalho[]}
 */
export function lerFila(bruto) {
  if (!Array.isArray(bruto)) return [];
  /** @type {Trabalho[]} */
  const fila = [];
  for (const t of bruto) {
    if (
      t && typeof t.dono === "string" && typeof t.entrada === "string" && typeof t.produto === "string" &&
      Number.isInteger(t.qtd) && t.qtd >= 1 && Number.isFinite(t.inicio) && Number.isFinite(t.msItem) && Number.isInteger(t.entregue) && t.entregue >= 0 && t.entregue < t.qtd
    ) {
      fila.push({ dono: t.dono, nome: typeof t.nome === "string" ? t.nome.slice(0, 32) : "", entrada: t.entrada, produto: t.produto, qtd: t.qtd, inicio: t.inicio, msItem: t.msItem, entregue: t.entregue, xp: Number.isFinite(t.xp) && t.xp > 0 ? t.xp : 0 });
    }
  }
  return fila;
}

/** Quanto falta para o primeiro produto novo ou para o trabalho acabar (texto para o menu). @param {Trabalho} t @param {number} agora */
export function msAteAcabar(t, agora) {
  return Math.max(0, t.inicio + t.qtd * t.msItem - agora);
}

// ---------------------------------------------------------------- dano ao encostar (como o cacto)

export const FOLGA_TOQUE = 0.07; // além da largura da entidade, o que ainda conta como "encostar"

/**
 * A entidade encosta no bloco (1×1×1 em x,y,z inteiros)? `pos` são os PÉS da entidade.
 * @param {{ x: number, y: number, z: number }} pos
 * @param {{ x: number, y: number, z: number }} bloco
 * @param {number} largura  largura da caixa da entidade (jogador: 0,6)
 * @param {number} altura   altura da caixa (jogador: 1,8)
 */
export function encosta(pos, bloco, largura, altura) {
  const meia = largura / 2 + FOLGA_TOQUE;
  const dentroX = pos.x > bloco.x - meia && pos.x < bloco.x + 1 + meia;
  const dentroZ = pos.z > bloco.z - meia && pos.z < bloco.z + 1 + meia;
  const dentroY = pos.y < bloco.y + 1 && pos.y + altura > bloco.y;
  return dentroX && dentroZ && dentroY;
}

/**
 * Pode levar dano? Só quem tem vida; jogador em criativo/espectador e em modo staff não leva.
 * @param {{ temVida: boolean, ehJogador: boolean, modo?: string, modoStaff?: boolean, ehItem?: boolean }} e
 */
export function levaDano({ temVida, ehJogador, modo = "survival", modoStaff = false, ehItem = false }) {
  if (ehItem || !temVida) return false;
  if (!ehJogador) return true;
  return !(modo === "creative" || modo === "spectator" || modoStaff);
}

// ---------------------------------------------------------------- posições registradas (para o laço de dano e a limpeza)

/**
 * @typedef {{ d: string, x: number, y: number, z: number }} Pos
 */

/** @param {Pos} p */
export const chavePos = (p) => `${p.d}|${p.x},${p.y},${p.z}`;

/**
 * @param {Pos[]} lista @param {Pos} p @param {number} max
 * @returns {{ lista: Pos[], novo: boolean, cheio: boolean }}
 */
export function adicionarPos(lista, p, max) {
  if (lista.some((q) => chavePos(q) === chavePos(p))) return { lista, novo: false, cheio: false };
  if (lista.length >= max) return { lista, novo: false, cheio: true };
  return { lista: [...lista, p], novo: true, cheio: false };
}

/** @param {Pos[]} lista @param {Pos} p */
export const removerPos = (lista, p) => lista.filter((q) => chavePos(q) !== chavePos(p));

/**
 * Posições vindas do disco (descarta lixo).
 * @param {unknown} bruto
 * @returns {Pos[]}
 */
export function lerPosicoes(bruto) {
  if (!Array.isArray(bruto)) return [];
  return bruto.filter((p) => p && typeof p.d === "string" && Number.isInteger(p.x) && Number.isInteger(p.y) && Number.isInteger(p.z)).map((p) => ({ d: p.d, x: p.x, y: p.y, z: p.z }));
}

/** Formata ms como "1min 30s". @param {number} ms */
export function formatarEspera(ms) {
  const s = Math.max(0, Math.ceil(ms / 1000));
  const m = Math.floor(s / 60);
  return m > 0 ? `${m}min ${String(s % 60).padStart(2, "0")}s` : `${s}s`;
}

/**
 * Inverso de chavePos: "dim|x,y,z" -> posição (ou undefined se a chave não é válida).
 * @param {string} chave
 * @returns {Pos | undefined}
 */
export function posDeChave(chave) {
  const m = /^([^|]+)\|(-?\d+),(-?\d+),(-?\d+)$/.exec(String(chave));
  return m ? { d: m[1], x: Number(m[2]), y: Number(m[3]), z: Number(m[4]) } : undefined;
}

/**
 * Chaves de filas guardadas que NÃO estão na lista de posições registradas (filas órfãs: bloco colocado por comando/estrutura ou perdido).
 * @param {Iterable<string>} chavesDasFilas @param {Pos[]} registradas
 * @returns {Pos[]}
 */
export function posicoesOrfas(chavesDasFilas, registradas) {
  const conhecidas = new Set(registradas.map(chavePos));
  /** @type {Pos[]} */
  const orfas = [];
  for (const k of chavesDasFilas) {
    if (conhecidas.has(k)) continue;
    const p = posDeChave(k);
    if (p) orfas.push(p);
  }
  return orfas;
}

/**
 * Nomes distintos dos donos dos lotes (para avisar quem teve a fornalha desfeita).
 * @param {Trabalho[]} fila
 * @returns {{ id: string, nome: string }[]}
 */
export function donosDaFila(fila) {
  /** @type {Map<string, string>} */
  const m = new Map();
  for (const t of fila) if (!m.has(t.dono)) m.set(t.dono, t.nome || "?");
  return [...m].map(([id, nome]) => ({ id, nome }));
}

/**
 * Lê o texto bruto de um pedaço (shard) das filas sem perder nada: devolve as filas válidas e quantos itens/lotes foram descartados.
 * `legivel` = false quando o texto não é um JSON de lista (nesse caso quem chamou guarda o texto bruto de reserva antes de qualquer gravação).
 * @param {unknown} bruto  texto da propriedade (string) ou undefined
 * @returns {{ legivel: boolean, itens: { k: string, f: Trabalho[] }[], descartados: number }}
 */
export function lerShardBruto(bruto) {
  if (bruto === undefined || bruto === null) return { legivel: true, itens: [], descartados: 0 };
  /** @type {unknown} */
  let obj;
  try {
    obj = typeof bruto === "string" ? JSON.parse(bruto) : bruto;
  } catch {
    return { legivel: false, itens: [], descartados: 0 };
  }
  if (!Array.isArray(obj)) return { legivel: false, itens: [], descartados: 0 };
  /** @type {{ k: string, f: Trabalho[] }[]} */
  const itens = [];
  let descartados = 0;
  for (const e of obj) {
    if (!e || typeof e.k !== "string" || !Array.isArray(e.f)) {
      descartados++;
      continue;
    }
    const f = lerFila(e.f);
    descartados += e.f.length - f.length;
    if (f.length > 0) itens.push({ k: e.k, f });
  }
  return { legivel: true, itens, descartados };
}
