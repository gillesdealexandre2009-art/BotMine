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
