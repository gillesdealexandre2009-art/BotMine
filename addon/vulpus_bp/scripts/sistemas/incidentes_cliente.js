// @ts-check
// Cliente dos incidentes: manda denúncias e alertas dos detectores ao bot (que guarda, limita, agrupa e avisa a equipe no Discord).
// O jogo nunca decide nada sobre punição: só junta e envia informação. Alerta que não chegou (bot fora do ar) espera numa fila curta e tenta de novo.
import { system } from "@minecraft/server";
import { chamar, ponteViva } from "../core/ponte_cliente.js";
import { registrarErro } from "../core/util.js";

/**
 * @typedef {object} RespostaIncidente
 * @property {boolean} ok
 * @property {number} [id]
 * @property {boolean} [novo]
 * @property {string} [erro]  limite_hora, intervalo, repetida, desligado, invalido..., sem_ponte, sem_resposta
 * @property {number} [espera]  segundos (erro "intervalo")
 */

const MAX_FILA = 40;
const MAX_TENTATIVAS = 5;
const PASSO_TICKS = 100;

/** @type {{ corpo: any, tentativas: number }[]} */
const fila = [];
let enviando = false;

/**
 * Envia um incidente e devolve a resposta do bot. Nunca lança.
 * @param {any} corpo
 * @returns {Promise<RespostaIncidente>}
 */
export async function enviarIncidente(corpo) {
  if (!ponteViva()) return { ok: false, erro: "sem_ponte" };
  try {
    const r = await chamar("POST", "/mc/incidentes", corpo);
    if (r.status === 200 && r.corpo && typeof r.corpo.ok === "boolean") return r.corpo;
    return { ok: false, erro: r.status === 0 ? "sem_resposta" : "falha" };
  } catch (e) {
    registrarErro("Incidentes: envio", e);
    return { ok: false, erro: "falha" };
  }
}

/**
 * Alerta de detector: vai para a fila e é enviado em segundo plano. Sem a ponte (mundo no cliente) é só registrado no console.
 * @param {any} corpo
 */
export function enviarAlerta(corpo) {
  if (!ponteViva()) {
    console.warn(`[Vulpus][Incidentes] alerta sem ponte (${corpo?.categoria}): ${corpo?.motivo ?? ""}`);
    return;
  }
  if (fila.length >= MAX_FILA) fila.shift();
  fila.push({ corpo, tentativas: 0 });
}

async function passo() {
  if (enviando || fila.length === 0) return;
  enviando = true;
  const item = fila[0];
  try {
    const r = await enviarIncidente(item.corpo);
    const definitivo = r.ok || (r.erro !== "sem_resposta" && r.erro !== "sem_ponte" && r.erro !== "falha");
    item.tentativas++;
    if (definitivo || item.tentativas >= MAX_TENTATIVAS) fila.shift();
  } finally {
    enviando = false;
  }
}

system.runInterval(() => void passo().catch((e) => registrarErro("Incidentes: fila", e)), PASSO_TICKS);

/**
 * Os incidentes abertos mais novos (para a equipe ver dentro do jogo). Vazio se o bot não respondeu.
 * @returns {Promise<{ id: number, origem: string, categoria: string, alvo: string, estado: string, confianca: string }[] | undefined>}
 */
export async function incidentesAbertos() {
  if (!ponteViva()) return undefined;
  const r = await chamar("GET", "/mc/incidentes/abertos");
  return r.status === 200 && r.corpo?.ok && Array.isArray(r.corpo.incidentes) ? r.corpo.incidentes : undefined;
}

/**
 * Números das denúncias do jogador que a equipe já analisou e ele ainda não soube (o resultado não vem: é privado).
 * @param {string} jogadorId
 * @returns {Promise<number[]>}
 */
export async function avisosDoDenunciante(jogadorId) {
  if (!ponteViva()) return [];
  const r = await chamar("POST", "/mc/incidentes/avisos", { id: jogadorId });
  return r.status === 200 && r.corpo?.ok && Array.isArray(r.corpo.avisos) ? r.corpo.avisos.map((/** @type {{ id: number }} */ a) => a.id).filter(Number.isInteger) : [];
}
