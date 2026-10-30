// @ts-check
// Textos do Voltar.
import { formatarNumero } from "../core/util.js";

export const DESTINO = "seu último lugar";
export const SEM_LOCAL = "Ainda não tenho um lugar para te levar de volta.";
/** @param {number} custo  Caudas por uso (0 = grátis) */
export const DICA_MORTE = (custo) =>
  `§7Caiu? Use §eVoltar§7 no menu ou §e/vulpus:voltar§7 para buscar suas coisas${custo > 0 ? ` §7(custa §6${formatarNumero(custo)} Caudas§7)` : ""}.`;

/** Texto fixo (o comando é registrado no começo, antes de a config existir): o valor aparece nas mensagens e nos botões. */
export const CMD_VOLTAR = "Te leva de volta para onde morreu ou de onde teleportou (custa Caudas; o valor está no botão Retornar)";

/** Complemento do botão "Retornar" dos menus. @param {number} custo */
export const ROTULO_CUSTO = (custo) => (custo > 0 ? ` §7(${formatarNumero(custo)} Caudas)` : "");

/** @param {number} custo @param {number} saldo */
export const SEM_SALDO = (custo, saldo) =>
  `Voltar custa §6${formatarNumero(custo)} Caudas§c e você tem §6${formatarNumero(saldo)}§c. Junte mais Caudas (diária, jogar, missões) ou vá a pé.`;
/** @param {number} custo @param {number} saldo */
export const COBRADO = (custo, saldo) => `§7-${formatarNumero(custo)} Caudas §7pelo Voltar. Saldo: §6${formatarNumero(saldo)}`;
