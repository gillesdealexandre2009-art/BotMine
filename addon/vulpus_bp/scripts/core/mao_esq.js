// @ts-check
// Opção "mão esquerda" de cada jogador. Fica no núcleo para o menu de Ajustes ligar e desligar sem importar o
// sistema (que precisa ser carregado por último, depois das proteções).
import { EquipmentSlot } from "@minecraft/server";
import * as textos from "../textos/mao_esquerda.js";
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

/**
 * Manda o item da mão principal para a mão esquerda (o que estava lá vai para a mão principal) e liga a opção.
 * Grava pelo script, então funciona mesmo quando o inventário do jogo não deixa arrastar para a mão esquerda.
 * @param {import("@minecraft/server").Player} player
 * @returns {{ ok: boolean, texto: string }}
 */
export function mandarParaEsquerda(player) {
  const equip = player.getComponent("minecraft:equippable");
  const principal = equip?.getEquipment(EquipmentSlot.Mainhand);
  if (!equip || !principal) return { ok: false, texto: textos.SEM_ITEM };
  const esquerda = equip.getEquipment(EquipmentSlot.Offhand);
  equip.setEquipment(EquipmentSlot.Offhand, principal);
  if (equip.getEquipment(EquipmentSlot.Offhand)?.typeId !== principal.typeId) {
    equip.setEquipment(EquipmentSlot.Offhand, esquerda);
    return { ok: false, texto: textos.RECUSOU };
  }
  equip.setEquipment(EquipmentSlot.Mainhand, esquerda);
  const ligou = !maoEsqLigada(player);
  if (ligou) alternarMaoEsq(player);
  return { ok: true, texto: textos.MANDOU(ligou) };
}
