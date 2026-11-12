// @ts-check
// Regras puras da limpeza automática (sem API do jogo, para testar em Node): agenda em relógio de parede, janela de reinício,
// histórico das últimas limpezas e o resumo dos mobs removidos. Quem usa é sistemas/limpeza.js.

export const MINUTO = 60 * 1000;
export const FUSO_BRASILIA_MS = -3 * 60 * MINUTO;
export const DIA_MS = 24 * 60 * MINUTO;
/** Quantas limpezas o histórico guarda. */
export const HISTORICO_MAX = 50;

/**
 * Próxima hora marcada depois de `ms`: múltiplos do intervalo contados da meia-noite de Brasília (30 min = :00 e :30).
 * O último passo do dia termina à meia-noite.
 * @param {number} ms
 * @param {number} intervaloMin
 */
export function proximoSlot(ms, intervaloMin) {
  const passo = Math.max(1, Math.floor(intervaloMin)) * MINUTO;
  const local = ms + FUSO_BRASILIA_MS;
  const inicioDia = Math.floor(local / DIA_MS) * DIA_MS;
  const k = Math.floor((local - inicioDia) / passo) + 1;
  return Math.min(inicioDia + k * passo, inicioDia + DIA_MS) - FUSO_BRASILIA_MS;
}

/**
 * Se a hora cai perto do reinício do servidor (00:00 e 12:00 de Brasília; a hospedagem avisa às HH:55): de HH:55 a HH:05.
 * @param {number} ms
 */
export function emJanelaReinicio(ms) {
  const minuto = Math.floor((((ms + FUSO_BRASILIA_MS) % DIA_MS) + DIA_MS) % DIA_MS / MINUTO);
  return minuto >= 23 * 60 + 55 || minuto <= 5 || (minuto >= 11 * 60 + 55 && minuto <= 12 * 60 + 5);
}

/**
 * A próxima limpeza que de fato vai rodar: pula as marcadas que caem na janela de reinício (essas o sistema ignora).
 * @param {number} marcada  próxima hora marcada (ms)
 * @param {number} intervaloMin
 * @param {number} antecedenciaMs  tempo do aviso (a hora marcada é o fim da contagem)
 */
export function proximaQueRoda(marcada, intervaloMin, antecedenciaMs) {
  let p = marcada;
  for (let i = 0; i < 20 && emJanelaReinicio(p); i++) p = proximoSlot(p + antecedenciaMs, intervaloMin);
  return p;
}

/** "HH:MM" em Brasília. @param {number} ms */
export function formatarHora(ms) {
  const d = new Date(ms + FUSO_BRASILIA_MS);
  return `${String(d.getUTCHours()).padStart(2, "0")}:${String(d.getUTCMinutes()).padStart(2, "0")}`;
}

/** @typedef {"agendada" | "manual" | "imediata"} Origem */
/** @typedef {{ t: number, o: Origem, i: number, m: number, tp: string }} Registro */

/**
 * "zombie x3, creeper x1": os tipos de mob mais removidos (até `max`), do mais para o menos.
 * @param {Map<string, number> | Record<string, number>} contagem
 * @param {number} [max]
 */
export function resumoMobs(contagem, max = 3) {
  const pares = contagem instanceof Map ? [...contagem] : Object.entries(contagem);
  return pares
    .filter(([, n]) => n > 0)
    .sort((a, b) => b[1] - a[1] || (a[0] < b[0] ? -1 : 1))
    .slice(0, max)
    .map(([id, n]) => `${id.replace(/^minecraft:/, "")} x${n}`)
    .join(", ");
}

/**
 * Registro válido (ignora lixo de versões antigas ou dado corrompido).
 * @param {any} r
 * @returns {r is Registro}
 */
export function registroValido(r) {
  return !!r && typeof r.t === "number" && Number.isFinite(r.t) && ["agendada", "manual", "imediata"].includes(r.o) && Number.isFinite(r.i) && Number.isFinite(r.m);
}

/** O histórico guardado, só com registros válidos. @param {unknown} historico @returns {Registro[]} */
export function historicoValido(historico) {
  return Array.isArray(historico) ? historico.filter(registroValido) : [];
}

/**
 * Acrescenta uma limpeza ao histórico (mais nova primeiro), mantendo só as últimas `HISTORICO_MAX`.
 * @param {unknown} historico
 * @param {{ t: number, o: Origem, i: number, m: number, tp?: string }} nova
 * @returns {Registro[]}
 */
export function acrescentarHistorico(historico, nova) {
  const antigos = historicoValido(historico);
  const r = { t: nova.t, o: nova.o, i: Math.max(0, Math.floor(nova.i)), m: Math.max(0, Math.floor(nova.m)), tp: String(nova.tp ?? "").slice(0, 80) };
  return [r, ...antigos].slice(0, HISTORICO_MAX);
}
