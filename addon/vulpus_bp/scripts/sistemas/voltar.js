// @ts-check
// Voltar: o último lugar salvo (onde morreu ou de onde saiu no último teleporte).
// CUSTO: cada uso gasta `voltarCusto` Caudas (padrão 1.000; staff não paga; 0 = grátis). A diária vale 25 a 60 Caudas, então 1.000 já é um
// custo alto de propósito (voltar é um atalho de conveniência, não um direito); se for demais, a equipe ajusta em Ajustes da staff. A cobrança
// só acontece quando o teleporte REALMENTE vai acontecer (core/teleporte.js chama `cobrar` na chegada, depois de todas as checagens): espera
// cancelada, combate, recarga ou destino inválido não cobram; se o jogo falhar ao teleportar depois de cobrar, `estornar` devolve o valor.
import { Player, world } from "@minecraft/server";
import { registrarComando } from "../core/comandos.js";
import { config, dadosJogador, editarJogador } from "../core/db.js";
import { ehStaff } from "../core/permissoes.js";
import { localDe, teleportar } from "../core/teleporte.js";
import { erro, msg, registrarErro } from "../core/util.js";
import { adicionarCaudas, saldo } from "./caudas.js";
import * as textos from "../textos/voltar.js";

/**
 * Teleporta para o local de "Voltar". O destino é lido na hora de chegar (pode mudar na espera).
 * @param {Player} player
 */
export function irVoltar(player) {
  if (!dadosJogador(player).voltar) {
    erro(player, textos.SEM_LOCAL);
    return;
  }
  const custo = custoVoltar(player);
  if (custo > 0 && saldo(player) < custo) {
    erro(player, textos.SEM_SALDO(custo, saldo(player)));
    return;
  }
  teleportar(player, () => dadosJogador(player).voltar ?? undefined, {
    nome: textos.DESTINO,
    tema: "voltar",
    cobrar: cobrarVoltar,
    estornar: estornarVoltar,
  });
}

/**
 * Custo do /voltar para esta pessoa: `voltarCusto` Caudas, 0 para a staff ou se a config for 0.
 * @param {Player} player
 * @returns {number}
 */
export function custoVoltar(player) {
  const custo = Math.max(0, Math.floor(Number(config().voltarCusto) || 0));
  return custo > 0 && !ehStaff(player) ? custo : 0;
}

/** Complemento do botão "Retornar" com o custo ("" se for grátis). @param {Player} player */
export const rotuloCustoVoltar = (player) => textos.ROTULO_CUSTO(custoVoltar(player));

/** Quanto foi cobrado e ainda não estornado, por pessoa (um estorno só devolve o que esta cobrança tirou). @type {Map<string, number>} */
const cobrados = new Map();

/**
 * Cobra o Voltar na hora do teleporte (chamada uma vez por `concluir`). Confere o saldo de novo: pode ter mudado na espera.
 * @param {Player} player
 * @returns {boolean}
 */
function cobrarVoltar(player) {
  const custo = custoVoltar(player);
  if (custo <= 0) return true;
  const atual = saldo(player);
  if (atual < custo) {
    erro(player, textos.SEM_SALDO(custo, atual));
    return false;
  }
  const novo = adicionarCaudas(player, -custo);
  cobrados.set(player.id, custo);
  msg(player, textos.COBRADO(custo, novo));
  return true;
}

/** @param {Player} player */
function estornarVoltar(player) {
  const custo = cobrados.get(player.id) ?? 0;
  cobrados.delete(player.id);
  if (custo > 0) adicionarCaudas(player, custo);
}

registrarComando({ nome: "voltar", descricao: textos.CMD_VOLTAR }, (p) => irVoltar(p));

// Morte: guarda o local (menos no vazio, que mataria de novo) e conta a morte.
world.afterEvents.entityDie.subscribe(
  ({ deadEntity }) => {
    if (!(deadEntity instanceof Player) || !deadEntity.isValid) return;
    try {
      const local = localDe(deadEntity);
      const noVazio = local.y < deadEntity.dimension.heightRange.min;
      editarJogador(deadEntity, (dados) => {
        dados.mortes++;
        if (!noVazio) dados.voltar = local;
      });
      if (!noVazio) msg(deadEntity, textos.DICA_MORTE(custoVoltar(deadEntity)));
    } catch (e) {
      registrarErro("Morte do jogador", e);
    }
  },
  { entityTypes: ["minecraft:player"] },
);
