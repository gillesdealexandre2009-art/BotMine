// @ts-check
// Textos da detecção de xray.

/** @typedef {import("../sistemas/xray.js").AlertaXray} AlertaXray */
import { formatarData } from "../core/util.js";

/**
 * @param {string} nome
 * @param {number} minerios
 * @param {number} blocos
 * @param {number} minutos
 * @param {string} onde
 * @param {number} ocultos  minérios raros sem ar natural ao lado
 * @param {"indicio" | "padrao"} nivel
 */
export const AVISO_STAFF = (nome, minerios, blocos, minutos, onde, ocultos, nivel) =>
  `§6[Xray? ${nivel === "padrao" ? "padrão suspeito" : "indício"}] §f${nome} §7quebrou §e${minerios} §7minérios raros (§e${ocultos} §7ocultos) em §e${blocos} §7blocos (últimos ${minutos} min) em §f${onde}§7. Pode ser só sorte: confira o incidente e o histórico antes de decidir.`;
export const TITULO = "Alerta de xray";
export const BOTAO_ALERTAS = "Ver alertas";
export const BOTAO_CONFIG = "Ajustar a detecção";
export const CORPO = "§7Só avisa a staff e abre um incidente no Discord: não pune, não muda blocos e não impede o xray. Conta diamante, esmeralda e detritos antigos em relação a todos os blocos quebrados, e quantos estavam sem ar natural ao lado.";
export const TITULO_ALERTAS = "Alertas de xray";
export const ALERTAS_VAZIO = "§7Nenhum alerta ainda.";
/** @param {AlertaXray} a */
export const LINHA_ALERTA = (a) =>
  `§8${formatarData(a.t)} ${new Date(a.t - 3 * 3600000).toISOString().slice(11, 16)} §f${a.n} §7${a.o} minérios/${a.b} blocos §8(${a.l})`;
