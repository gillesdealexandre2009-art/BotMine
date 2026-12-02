// @ts-check
// Textos do combate PvP (marca de 30 s). Curtos; o erro do teleporte sai em §c.

/** @param {string} nome @param {number} segundos */
export const ENTROU = (nome, segundos) => `§c⚔ §fVocê entrou em combate com §e${nome}§f. Por §e${segundos}s§f (a cada golpe novo recomeça) não dá para teleportar. Sair do jogo agora fica registrado para a equipe.`;
export const SAIU = "§a✔ §fVocê saiu de combate. Já pode teleportar.";
/** @param {number} segundos */
export const BARRA = (segundos) => `§c⚔ Em combate §f${segundos}s`;
/** @param {number} segundos */
export const TP_COMBATE_PVP = (segundos) => `Você está em combate com outro jogador. Espere mais ${segundos}s para teleportar.`;
/** @param {string} nome */
export const AVISO_FUGIU = (nome) => `§c⚔ §e${nome}§f saiu do jogo no meio do combate.`;
/** @param {string} nome @param {string} com @param {number} segundos */
export const LOG_SAIU_EM_COMBATE = (nome, com, segundos) => `${nome} saiu do jogo em combate com ${com} (faltavam ${segundos}s)`;
