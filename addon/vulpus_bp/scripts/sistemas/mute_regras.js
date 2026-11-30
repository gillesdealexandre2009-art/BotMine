// @ts-check
// Silenciar (mute): regras PURAS da lista de silenciados. O sistema (mute.js) guarda a lista no mundo e põe a tag `vulpus:mudo`; o pack do chat
// lê a tag e não deixa a mensagem passar. Silêncio sempre tem prazo (nada de silêncio eterno por engano).

/** @typedef {{ id: string, n: string, nome: string, ate: number, por: string, motivo: string }} Mudo  id = id da conta ("" se só se sabe o nick), n = nick normalizado, ate = fim (ms) */

export const MAX_MUDOS = 200;
export const DURACAO_MAXIMA_S = 30 * 86400;

/** Nick normalizado (minúsculas, espaços repetidos viram um só). @param {unknown} nome */
export const normalizar = (nome) => String(nome ?? "").toLowerCase().split(/\s+/).filter(Boolean).join(" ");

/** "30m", "2h", "1d2h" → segundos (0 se inválido ou acima do máximo). @param {unknown} texto */
export function lerDuracao(texto) {
  const s = String(texto ?? "").toLowerCase().replace(/\s+/g, "");
  if (!s) return 0;
  const mult = { d: 86400, h: 3600, m: 60 };
  let total = 0;
  let pos = 0;
  for (const m of s.matchAll(/(\d{1,4})([dhm])/g)) {
    if (m.index !== pos) return 0;
    total += Number(m[1]) * mult[/** @type {"d" | "h" | "m"} */ (m[2])];
    pos = m.index + m[0].length;
  }
  return pos === s.length && total > 0 && total <= DURACAO_MAXIMA_S ? total : 0;
}

/** Só os silêncios que ainda valem. @param {Mudo[]} lista @param {number} agora */
export const ativos = (lista, agora) => lista.filter((m) => m.ate > agora);

/** Coloca (ou renova) um silêncio; o mesmo id ou o mesmo nick ficam com um só. @param {Mudo[]} lista @param {Mudo} novo @param {number} agora */
export function adicionar(lista, novo, agora) {
  const sem = ativos(lista, agora).filter((m) => !((novo.id && m.id === novo.id) || (novo.n && m.n === novo.n)));
  return [novo, ...sem].slice(0, MAX_MUDOS);
}

/** Tira o silêncio pelo nick ou id. Devolve a lista nova e quantos saíram. @param {Mudo[]} lista @param {string} nickOuId */
export function remover(lista, nickOuId) {
  const n = normalizar(nickOuId);
  const sobra = lista.filter((m) => !(m.n === n || (m.id && m.id === nickOuId)));
  return { lista: sobra, removidos: lista.length - sobra.length };
}

/** Esta pessoa está silenciada agora? @param {Mudo[]} lista @param {string} id @param {string} nome @param {number} agora */
export function silenciado(lista, id, nome, agora) {
  const n = normalizar(nome);
  return lista.find((m) => m.ate > agora && ((m.id && m.id === id) || (!m.id && m.n === n) || m.n === n)) ?? null;
}

/** Tempo que falta, curto: "2h 10min", "45min", "30s". @param {number} ate @param {number} agora */
export function restante(ate, agora) {
  const s = Math.max(0, Math.round((ate - agora) / 1000));
  const d = Math.floor(s / 86400), h = Math.floor((s % 86400) / 3600), m = Math.floor((s % 3600) / 60);
  if (d) return `${d}d${h ? ` ${h}h` : ""}`;
  if (h) return `${h}h${m ? ` ${m}min` : ""}`;
  if (m) return `${m}min`;
  return `${s}s`;
}

/** Lista vinda do disco, aceitando lixo. @param {any} bruto @returns {Mudo[]} */
export function limpar(bruto) {
  if (!Array.isArray(bruto)) return [];
  /** @type {Mudo[]} */
  const saida = [];
  for (const m of bruto) {
    if (!m || typeof m !== "object" || typeof m.ate !== "number" || !Number.isFinite(m.ate)) continue;
    const n = normalizar(m.n || m.nome);
    if (!n && !m.id) continue;
    saida.push({ id: typeof m.id === "string" ? m.id.slice(0, 40) : "", n, nome: String(m.nome ?? n).slice(0, 32), ate: m.ate, por: String(m.por ?? "").slice(0, 32), motivo: String(m.motivo ?? "").replace(/§./g, "").slice(0, 80) });
    if (saida.length >= MAX_MUDOS) break;
  }
  return saida;
}

// ---- pedidos ao bot (mute / desmute): regras puras da fila que o jogo repete até o aceite

/** @typedef {{ t: "mute" | "desmute", k: string, nome: string, id: string, por: string, motivo: string, dur: number, ate: number, tentativas: number }} PedidoMute  k = chave única; dur em segundos; ate em ms */

/** @param {unknown} v @param {number} max */
const curto = (v, max) => (typeof v === "string" ? v.replace(/§./g, "").replace(/\s+/g, " ").trim().slice(0, max) : "");

/**
 * Pedido novo, com chave única (hora em base 36 + sorteio). `sorteio` existe para os testes.
 * @param {"mute" | "desmute"} t
 * @param {{ nome: string, id?: string, por: string, motivo?: string, dur?: number, ate?: number }} c
 * @param {number} agora
 * @param {() => number} [sorteio]
 * @returns {PedidoMute}
 */
export function novoPedido(t, c, agora, sorteio = Math.random) {
  const k = `${agora.toString(36)}${Math.floor(sorteio() * 1e9).toString(36)}`.slice(0, 40);
  return { t, k, nome: curto(c.nome, 40), id: curto(c.id ?? "", 64), por: curto(c.por, 40), motivo: curto(c.motivo ?? "", 300), dur: Number.isFinite(c.dur) && /** @type {number} */ (c.dur) > 0 ? Math.floor(/** @type {number} */ (c.dur)) : 0, ate: Number.isFinite(c.ate) && /** @type {number} */ (c.ate) > 0 ? Math.floor(/** @type {number} */ (c.ate)) : 0, tentativas: 0 };
}

/** Fila vinda do disco, aceitando lixo (pedido sem chave ou sem identidade é descartado). @param {any} bruto @returns {PedidoMute[]} */
export function limparPedidos(bruto) {
  if (!Array.isArray(bruto)) return [];
  /** @type {PedidoMute[]} */
  const saida = [];
  for (const p of bruto) {
    if (!p || (p.t !== "mute" && p.t !== "desmute") || typeof p.k !== "string" || !/^[A-Za-z0-9_-]{6,40}$/.test(p.k)) continue;
    const nome = curto(p.nome, 40);
    const id = curto(p.id, 64);
    if (!nome && !id) continue;
    saida.push({ t: p.t, k: p.k, nome, id, por: curto(p.por, 40), motivo: curto(p.motivo, 300), dur: Number.isFinite(p.dur) && p.dur > 0 ? p.dur : 0, ate: Number.isFinite(p.ate) && p.ate > 0 ? p.ate : 0, tentativas: Number.isFinite(p.tentativas) ? p.tentativas : 0 });
  }
  return saida;
}

/**
 * Depois de um envio: tira os aceitos; conta uma tentativa nos enviados que o bot não aceitou; desiste (e avisa) dos que passaram do limite.
 * @param {PedidoMute[]} fila fila ATUAL (pode ter ganhado pedidos durante o envio)
 * @param {string[]} enviados chaves do lote
 * @param {Set<string>} aceitos chaves que o bot aceitou
 * @param {number} limite
 * @returns {{ restantes: PedidoMute[], desistiu: string[] }}
 */
export function aposEnvio(fila, enviados, aceitos, limite) {
  /** @type {PedidoMute[]} */
  const restantes = [];
  /** @type {string[]} */
  const desistiu = [];
  for (const p of fila) {
    if (aceitos.has(p.k)) continue;
    if (enviados.includes(p.k)) {
      const tentativas = p.tentativas + 1;
      if (tentativas > limite) {
        desistiu.push(`${p.t} ${p.nome || p.id}`);
        continue;
      }
      restantes.push({ ...p, tentativas });
    } else restantes.push(p);
  }
  return { restantes, desistiu };
}
