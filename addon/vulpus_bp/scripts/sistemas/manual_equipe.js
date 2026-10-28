// @ts-check
// Manual da equipe dentro do jogo: cada cargo vê o manual da sua categoria e os de baixo dela. Abre com /vulpus:manual,
// ou pelo modo Staff.
import { Player } from "@minecraft/server";
import { ICONES } from "../config.js";
import { registrarComando } from "../core/comandos.js";
import { ehDono } from "../core/dono.js";
import { Lista } from "../core/forms.js";
import { ehStaff } from "../core/permissoes.js";
import { erro } from "../core/util.js";
import * as textos from "../textos/manual_equipe.js";
import { cargoDe } from "./identidade.js";

const TODOS = [textos.HELPER, textos.STAFF, textos.HEADERS];

/**
 * Manuais que a pessoa pode ler (Dono e operador vêem todos).
 * @param {Player} player
 * @returns {import("../textos/manual_equipe.js").Manual[]}
 */
export function manuaisDe(player) {
  const cargo = cargoDe(player);
  const ids = cargo ? textos.POR_CARGO[cargo] : ehDono(player) || ehStaff(player) ? textos.POR_CARGO.admin : [];
  return TODOS.filter((m) => ids.includes(m.id));
}

/**
 * @param {Player} player
 * @param {() => any} [voltar]
 */
export async function menuManual(player, voltar) {
  const manuais = manuaisDe(player);
  if (!manuais.length) {
    erro(player, textos.SO_EQUIPE);
    return;
  }
  const aqui = () => menuManual(player, voltar);
  const lista = new Lista(textos.TITULO).texto(textos.CORPO);
  for (const m of manuais) {
    lista.botao(m.titulo, ICONES.lore, (p) => new Lista(m.titulo).texto(m.texto).voltar(aqui).abrir(p));
  }
  await lista.voltar(voltar).abrir(player);
}

registrarComando({ nome: "manual", descricao: textos.DESC_COMANDO }, (p) => menuManual(p));
