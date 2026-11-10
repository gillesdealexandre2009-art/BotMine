// @ts-check
// Regras puras da prisão e das sentenças de itens (sem nada do Minecraft): dá para testar em Node puro.
// A prisão é uma restrição de PARTICIPAÇÃO decidida pela equipe (corte no Discord); o jogo só aplica e conta o tempo.

/** Duração mínima e máxima de uma pena, em segundos. */
export const PENA_MIN_S = 60;
export const PENA_MAX_S = 365 * 86400;

/**
 * Duração válida em segundos: inteiro entre 60 s e 365 dias; null se inválida.
 * @param {unknown} bruto
 * @returns {number | null}
 */
export function validarDuracao(bruto) {
  const n = typeof bruto === "number" ? bruto : Number.NaN;
  if (!Number.isFinite(n)) return null;
  const s = Math.floor(n);
  return s >= PENA_MIN_S && s <= PENA_MAX_S ? s : null;
}

/**
 * Estado de uma pena: fim em tempo REAL (continua contando com o jogador offline) e o total já reduzido por trabalho.
 * @typedef {{ fim: number, total: number, reduzido: number }} Pena  fim em ms (Date.now), total e reduzido em segundos
 */

/**
 * Pena nova a partir de agora.
 * @param {number} agoraMs
 * @param {number} duracaoS  já validada
 * @returns {Pena}
 */
export const novaPena = (agoraMs, duracaoS) => ({ fim: agoraMs + duracaoS * 1000, total: duracaoS, reduzido: 0 });

/**
 * Segundos que faltam (arredondados para cima, nunca negativo).
 * @param {Pena} pena
 * @param {number} agoraMs
 */
export const restanteS = (pena, agoraMs) => Math.max(0, Math.ceil((pena.fim - agoraMs) / 1000));

/** @param {Pena} pena @param {number} agoraMs */
export const cumpriu = (pena, agoraMs) => agoraMs >= pena.fim;

/**
 * Reduz a pena por trabalho (bloco quebrado na prisão). A redução total nunca passa de `maxPct`% da pena original e a pena nunca
 * termina só por trabalho no mesmo instante: sobra pelo menos 1 s (quem encerra é o relógio ou a staff).
 * @param {Pena} pena
 * @param {number} segPorBloco  segundos tirados por bloco (>= 0)
 * @param {number} maxPct  0 a 100
 * @param {number} agoraMs
 * @returns {{ pena: Pena, tirado: number }}
 */
export function reduzirPorTrabalho(pena, segPorBloco, maxPct, agoraMs) {
  const pct = Math.min(100, Math.max(0, Number.isFinite(maxPct) ? maxPct : 0));
  const porBloco = Number.isFinite(segPorBloco) ? Math.max(0, segPorBloco) : 0;
  const teto = Math.floor((pena.total * pct) / 100);
  const folga = Math.max(0, teto - pena.reduzido);
  const sobra = Math.max(0, restanteS(pena, agoraMs) - 1);
  const tirado = Math.floor(Math.min(porBloco, folga, sobra));
  if (tirado <= 0) return { pena, tirado: 0 };
  return { pena: { fim: pena.fim - tirado * 1000, total: pena.total, reduzido: pena.reduzido + tirado }, tirado };
}

/**
 * Valida o que veio do disco (propriedade dinâmica): devolve a pena ou null.
 * @param {any} bruto
 * @returns {Pena | null}
 */
export function lerPena(bruto) {
  if (!bruto || typeof bruto !== "object") return null;
  const { fim, total, reduzido } = bruto;
  if (![fim, total, reduzido].every((v) => typeof v === "number" && Number.isFinite(v))) return null;
  if (total < 0 || reduzido < 0) return null;
  return { fim, total, reduzido };
}

/**
 * Local da prisão: dimensão, centro e raio (blocos).
 * @typedef {{ d: string, x: number, y: number, z: number, r: number }} LocalPrisao
 */

/**
 * @param {any} bruto
 * @returns {LocalPrisao | null}
 */
export function lerLocalPrisao(bruto) {
  if (!bruto || typeof bruto !== "object") return null;
  const { d, x, y, z, r } = bruto;
  if (typeof d !== "string" || !d) return null;
  if (![x, y, z, r].every((v) => typeof v === "number" && Number.isFinite(v))) return null;
  return { d, x, y, z, r: Math.min(200, Math.max(2, r)) };
}

/**
 * Está dentro da prisão? Mesma dimensão e distância horizontal <= raio (e vertical <= raio, para não fugir por cima ou por baixo).
 * @param {LocalPrisao} local
 * @param {{ d: string, x: number, y: number, z: number }} pos
 */
export function dentroDaPrisao(local, pos) {
  if (pos.d !== local.d) return false;
  const dx = pos.x - local.x;
  const dz = pos.z - local.z;
  return Math.hypot(dx, dz) <= local.r && Math.abs(pos.y - local.y) <= local.r;
}

/**
 * Comandos /vulpus:<nome> que um preso não pode usar (saem da prisão, levam a outro lugar ou abrem ajuda de fora).
 * Cobre também o teleporte do addon (spawn, casas, voltar, TPA, RTP), que passa por `teleportar` e usa o bloqueio central.
 */
export const COMANDOS_BLOQUEADOS_PRESO = Object.freeze(["tpa", "tpaceitar", "tpanegar", "tpaqui", "rtp", "spawn", "voltar", "cla", "skybound", "minigames", "aceitarduelo", "duelos", "cacada"]);

/**
 * @param {string} nomeComando  sem o namespace (ex.: "rtp")
 * @param {boolean} preso
 * @param {boolean} imune  staff e admin não são barrados
 */
export const comandoBloqueado = (nomeComando, preso, imune) => preso && !imune && COMANDOS_BLOQUEADOS_PRESO.includes(nomeComando);

/**
 * @typedef {{ id: string, qtd: number }} PedidoItem
 */

/**
 * Valida a lista de confisco: ids "namespace:nome", quantidade inteira 1..2304 (36 pilhas de 64), até 30 itens. Junta ids repetidos.
 * @param {unknown} bruto
 * @returns {PedidoItem[]}
 */
export function validarPedidoItens(bruto) {
  if (!Array.isArray(bruto)) return [];
  /** @type {Map<string, number>} */
  const mapa = new Map();
  for (const item of bruto) {
    if (!item || typeof item !== "object") continue;
    const id = typeof item.id === "string" ? item.id.trim().toLowerCase() : "";
    const qtd = typeof item.qtd === "number" && Number.isFinite(item.qtd) ? Math.floor(item.qtd) : 0;
    if (!/^[a-z0-9_.-]+:[a-z0-9_./-]+$/.test(id) || qtd < 1) continue;
    mapa.set(id, Math.min(2304, (mapa.get(id) ?? 0) + qtd));
    if (mapa.size >= 30) break;
  }
  return [...mapa].map(([id, qtd]) => ({ id, qtd }));
}

/**
 * Planeja o que remover: para cada pedido, tira das pilhas (na ordem dada) até a quantidade pedida ou até acabar.
 * @param {{ slot: string, id: string, qtd: number }[]} pilhas  slot é só um rótulo opaco devolvido ao chamador
 * @param {PedidoItem[]} pedidos
 * @returns {{ remocoes: { slot: string, id: string, tirar: number, restante: number }[], totais: PedidoItem[] }}
 *   `restante` = quanto sobra na pilha (0 = esvazia o slot); `totais` = o que REALMENTE sai, por id
 */
export function planejarRemocao(pilhas, pedidos) {
  /** @type {{ slot: string, id: string, tirar: number, restante: number }[]} */
  const remocoes = [];
  /** @type {PedidoItem[]} */
  const totais = [];
  for (const pedido of pedidos) {
    let falta = pedido.qtd;
    let total = 0;
    for (const pilha of pilhas) {
      if (falta <= 0) break;
      if (pilha.id !== pedido.id || pilha.qtd <= 0) continue;
      const jaTirado = remocoes.filter((r) => r.slot === pilha.slot).reduce((s, r) => s + r.tirar, 0);
      const disponivel = pilha.qtd - jaTirado;
      if (disponivel <= 0) continue;
      const tirar = Math.min(disponivel, falta);
      remocoes.push({ slot: pilha.slot, id: pilha.id, tirar, restante: disponivel - tirar });
      falta -= tirar;
      total += tirar;
    }
    if (total > 0) totais.push({ id: pedido.id, qtd: total });
  }
  return { remocoes, totais };
}

/**
 * Soma pilhas por id (resultado de uma limpeza).
 * @param {{ id: string, qtd: number }[]} pilhas
 * @returns {PedidoItem[]}
 */
export function somarPorId(pilhas) {
  /** @type {Map<string, number>} */
  const mapa = new Map();
  for (const p of pilhas) if (p.qtd > 0) mapa.set(p.id, (mapa.get(p.id) ?? 0) + p.qtd);
  return [...mapa].map(([id, qtd]) => ({ id, qtd })).sort((a, b) => b.qtd - a.qtd);
}

/**
 * Corpo do resultado para o bot, cabendo em ~8000 caracteres (a ponte recusa corpo maior): corta a lista de itens se preciso.
 * @param {number} id
 * @param {"aplicada" | "falhou"} estado
 * @param {string} texto
 * @param {PedidoItem[]} itens
 * @param {number} [limite]  tamanho máximo do JSON (padrão 7500; ao guardar no mundo use menos)
 */
export function montarResultado(id, estado, texto, itens, limite = 7500) {
  const lista = [...itens];
  const montar = () => ({ id, estado, resultado: { texto: texto.slice(0, 500), itens: lista } });
  while (lista.length > 0 && JSON.stringify(montar()).length > limite) lista.pop();
  return montar();
}

/**
 * Texto do resultado de uma limpeza completa: deixa claro o que o jogo NÃO consegue fazer.
 * @param {PedidoItem[]} removidos
 */
export function textoLimpezaCompleta(removidos) {
  const n = removidos.reduce((s, i) => s + i.qtd, 0);
  return `Inventário, armadura e mão secundária limpos (${n} itens). O baú do End NÃO é acessível pela API de script: a staff precisa tratá-lo manualmente.`;
}

/** Formata segundos como "2h 05min", "3min 10s" ou "45s". @param {number} s */
export function formatarRestante(s) {
  const t = Math.max(0, Math.floor(s));
  const d = Math.floor(t / 86400);
  const h = Math.floor((t % 86400) / 3600);
  const m = Math.floor((t % 3600) / 60);
  const seg = t % 60;
  if (d > 0) return `${d}d ${h}h`;
  if (h > 0) return `${h}h ${String(m).padStart(2, "0")}min`;
  if (m > 0) return `${m}min ${String(seg).padStart(2, "0")}s`;
  return `${seg}s`;
}

/** Quantas ações o bot pode entregar por vez, quantos ids aplicados o jogo lembra e quantos resultados completos ele guarda. */
export const MAX_ACOES_POR_VEZ = 20;
export const MAX_IDS_LEMBRADOS = 200;
export const MAX_RESULTADOS_GUARDADOS = 15;

/**
 * Acrescenta ao fim de uma lista limitada (sem repetir o mesmo id): guarda só os últimos `max`.
 * @template {{ id: number }} T
 * @param {T[]} lista
 * @param {T} item
 * @param {number} max
 * @returns {T[]}
 */
export function lembrar(lista, item, max) {
  const sem = lista.filter((a) => a.id !== item.id);
  sem.push(item);
  return sem.slice(-max);
}
