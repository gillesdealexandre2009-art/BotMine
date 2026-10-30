// @ts-check
// Registro de atalhos do Cantinho Kitsune. Quem tem um recurso de Kitsune em outro lugar (clã, Eras...) registra aqui um atalho
// e o hub do Cantinho (ajustes.js) só chama pelo nome. O recurso original continua onde está: o atalho é uma cópia de acesso.
// Este arquivo não importa nada de propósito (evita dependência circular entre ajustes, clãs e Eras).

/** @typedef {import("@minecraft/server").Player} Player */
/** @typedef {(player: Player, voltar: () => any) => any} Atalho */

/** @type {Map<string, Atalho>} */
const atalhos = new Map();

/**
 * @param {string} id  nome do atalho (ex.: "cla", "era")
 * @param {Atalho} abrir  abre o menu; deve chamar `voltar` ao sair
 */
export function registrarAtalhoKitsune(id, abrir) {
  atalhos.set(id, abrir);
}

/**
 * Abre um atalho; se ninguém registrou (módulo desligado), só volta.
 * @param {string} id @param {Player} player @param {() => any} voltar
 */
export function abrirAtalhoKitsune(id, player, voltar) {
  const abrir = atalhos.get(id);
  return abrir ? abrir(player, voltar) : voltar();
}
