// @ts-check
// Detector de farms e modo emergência: regras PURAS (sem o jogo), para provar com teste.

/** @typedef {{ tipo: string, x: number, y: number, z: number, dim: string }} Ente */
/** @typedef {{ dim: string, x: number, y: number, z: number, total: number, tipos: [string, number][], natureza: "mobs" | "itens" }} Aglomerado */

export const CELULA = 32;
export const MIN_MOBS = 25;
export const MIN_ITENS = 60;

/** Tipos que nunca contam (jogadores, nossas entidades e molduras): só interessa o que pesa de verdade. @param {string} tipo */
export const ignorar = (tipo) =>
  tipo === "minecraft:player" || tipo.startsWith("vulpus:") || tipo === "minecraft:armor_stand" || tipo === "minecraft:item_frame" || tipo === "minecraft:glow_item_frame" ||
  tipo === "minecraft:painting" || tipo === "minecraft:xp_orb" || tipo === "minecraft:arrow";

/**
 * Agrupa as entidades por "quadra" de CELULA x CELULA blocos (por dimensão) e devolve as quadras cheias demais, da mais cheia para a menos:
 * "mobs" (muitos bichos juntos, cara de fazenda) e "itens" (pilha de itens soltos). Uma fazenda que cruza a divisa de duas quadras pode aparecer
 * dividida em duas (ou nem aparecer): é um detector, não uma contagem exata.
 * @param {Ente[]} entes
 * @param {{ celula?: number, minMobs?: number, minItens?: number, max?: number }} [opcoes]
 * @returns {Aglomerado[]}
 */
export function agrupar(entes, opcoes = {}) {
  const celula = opcoes.celula ?? CELULA;
  const minMobs = opcoes.minMobs ?? MIN_MOBS;
  const minItens = opcoes.minItens ?? MIN_ITENS;
  /** @type {Map<string, { dim: string, mobs: Ente[], itens: Ente[] }>} */
  const quadras = new Map();
  for (const e of entes) {
    if (ignorar(e.tipo)) continue;
    const k = `${e.dim}|${Math.floor(e.x / celula)}|${Math.floor(e.z / celula)}`;
    let q = quadras.get(k);
    if (!q) quadras.set(k, (q = { dim: e.dim, mobs: [], itens: [] }));
    (e.tipo === "minecraft:item" ? q.itens : q.mobs).push(e);
  }
  /** @type {Aglomerado[]} */
  const saida = [];
  for (const q of quadras.values()) {
    for (const [natureza, lista, minimo] of /** @type {const} */ ([["mobs", q.mobs, minMobs], ["itens", q.itens, minItens]])) {
      if (lista.length < minimo) continue;
      const conta = new Map();
      let sx = 0, sy = 0, sz = 0;
      for (const e of lista) {
        conta.set(e.tipo, (conta.get(e.tipo) ?? 0) + 1);
        sx += e.x; sy += e.y; sz += e.z;
      }
      saida.push({
        dim: q.dim, x: Math.round(sx / lista.length), y: Math.round(sy / lista.length), z: Math.round(sz / lista.length), total: lista.length, natureza,
        tipos: [...conta].sort((a, b) => b[1] - a[1]).slice(0, 3),
      });
    }
  }
  return saida.sort((a, b) => b.total - a.total).slice(0, opcoes.max ?? 12);
}

// ------------------------------------------------------------------------------------------------ registro periódico no log
/**
 * Uma linha de diagnóstico para o log do servidor (a cada 10 min, só com gente online): TPS, jogadores, entidades por dimensão e por tipo, e os aglomerados
 * que parecem farm. É só LEITURA: serve para descobrir de onde vem o lag antes de qualquer otimização (ex.: empilhar mobs).
 * @param {{ tps: { atual: number, media: number, pior: number }, jogadores: number, censo: { total: number, itens: number, porDim: Record<string, number>, top: [string, number][] }, aglomerados: Aglomerado[] }} d
 * @returns {string}
 */
export function linhaDesempenho(d) {
  const nome = (/** @type {string} */ t) => t.replace("minecraft:", "");
  const dims = Object.entries(d.censo.porDim).map(([k, v]) => `${k} ${v}`).join(", ");
  const top = d.censo.top.slice(0, 5).map(([t, n]) => `${nome(t)} ${n}`).join(", ") || "nenhum";
  const ag = d.aglomerados.slice(0, 3).map((a) => `${nome(a.dim)} (${a.x}, ${a.y}, ${a.z}) ${a.total} ${a.natureza} [${a.tipos.map(([t, n]) => `${nome(t)} ${n}`).join(", ")}]`).join("; ") || "nenhum";
  return (
    `[Vulpus] Desempenho: TPS ${d.tps.atual} (média 5min ${d.tps.media}, pior ${d.tps.pior}) · jogadores ${d.jogadores} · entidades ${d.censo.total} ` +
    `(itens ${d.censo.itens}; ${dims}) · top: ${top} · aglomerados: ${ag}`
  );
}

// ------------------------------------------------------------------------------------------------ modo emergência
/** @typedef {{ ativa: boolean, baixoDesde: number, altoDesde: number, ultimaEntrada: number }} EstadoEmergencia */
export const CFG_EMERGENCIA = Object.freeze({ entrarAbaixo: 12, tempoEntrarMs: 45_000, sairAcima: 18, tempoSairMs: 60_000, intervaloMinMs: 10 * 60_000 });

/** @returns {EstadoEmergencia} */
export const estadoInicial = () => ({ ativa: false, baixoDesde: 0, altoDesde: 0, ultimaEntrada: 0 });

/**
 * Um passo (uma vez por segundo): entra na emergência se o TPS ficou abaixo do limite por tempo suficiente (e fora do intervalo mínimo desde a
 * última); sai quando ficou bom por tempo suficiente. Nunca entra e sai no mesmo passo.
 * @param {EstadoEmergencia} e @param {number} tpsMedio @param {number} agora @param {typeof CFG_EMERGENCIA} [cfg]
 * @returns {{ estado: EstadoEmergencia, acao: "" | "entrar" | "sair" }}
 */
export function passo(e, tpsMedio, agora, cfg = CFG_EMERGENCIA) {
  if (!e.ativa) {
    if (tpsMedio >= cfg.entrarAbaixo) return { estado: e.baixoDesde ? { ...e, baixoDesde: 0 } : e, acao: "" };
    const desde = e.baixoDesde || agora;
    if (agora - desde >= cfg.tempoEntrarMs && agora - e.ultimaEntrada >= cfg.intervaloMinMs) return { estado: { ativa: true, baixoDesde: 0, altoDesde: 0, ultimaEntrada: agora }, acao: "entrar" };
    return { estado: { ...e, baixoDesde: desde }, acao: "" };
  }
  if (tpsMedio < cfg.sairAcima) return { estado: e.altoDesde ? { ...e, altoDesde: 0 } : e, acao: "" };
  const desde = e.altoDesde || agora;
  if (agora - desde >= cfg.tempoSairMs) return { estado: { ...e, ativa: false, altoDesde: 0, baixoDesde: 0 }, acao: "sair" };
  return { estado: { ...e, altoDesde: desde }, acao: "" };
}
