// @ts-check
// Opção "mão esquerda" de cada jogador. Fica no núcleo para o menu de Ajustes ligar e desligar sem importar o
// sistema (que precisa ser carregado por último, depois das proteções).
import { dadosJogador, editarJogador } from "./db.js";

/** @param {import("@minecraft/server").Player} player */
export const maoEsqLigada = (player) => dadosJogador(player).ajustes.maoEsq;

/**
 * Liga ou desliga para a pessoa e devolve o novo valor.
 * @param {import("@minecraft/server").Player} player
 */
export function alternarMaoEsq(player) {
  const agora = !maoEsqLigada(player);
  editarJogador(player, (d) => {
    d.ajustes.maoEsq = agora;
  });
  return agora;
}
