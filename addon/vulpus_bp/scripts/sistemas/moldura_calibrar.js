// @ts-check
// Painel do Dono para calibrar, olhando a moldura, onde e como o item aparece dentro dela (posição e giro).
// Vale na hora para todas as molduras carregadas e fica guardado no mundo. Atalho: /vulpus:calibrarmoldura.
import { ICONES } from "../config.js";
import { registrarComando } from "../core/comandos.js";
import { ehDono } from "../core/dono.js";
import { confirmar, Lista, perguntar } from "../core/forms.js";
import { FAIXAS, LADOS, NOMES, ROTULOS, valoresDoLado } from "../core/moldura_calibracao.js";
import { erro, ok } from "../core/util.js";
import { estadoCalibracao, salvarCalibracao } from "./molduras.js";

/** @typedef {import("@minecraft/server").Player} Player */
/** @typedef {(() => any) | undefined} Volta */

const TITULO = "§eCalibrar moldura";
const CORPO = [
  "§7Ajuste onde e como o item aparece dentro da moldura. Vale na hora para todas as molduras carregadas.",
  "§7Posição em pixels (16 pixels = 1 bloco), giro em graus, tamanho em %. O item gira em volta do CENTRO; use Item no giro para centrar o item nesse ponto.",
  "§7Dica: coloque um item na moldura, ajuste, aperte ESC para olhar e use §f/vulpus:calibrarmoldura§7 para voltar.",
  "§7Cada lado (parede, chão, teto) tem os seus valores.",
].join("\n");

/** @param {Player} player */
function soDono(player) {
  if (ehDono(player)) return true;
  erro(player, "§cSó o Dono usa a calibração das molduras.");
  return false;
}

/**
 * @param {Player} player
 * @param {Volta} voltar
 */
export async function menuCalibrarMoldura(player, voltar) {
  if (!soDono(player)) return;
  const aqui = () => menuCalibrarMoldura(player, voltar);
  const lista = new Lista(TITULO).texto(CORPO);
  LADOS.forEach((nome, lado) => {
    const v = valoresDoLado(estadoCalibracao(), lado);
    lista.botao(`${nome}\n§7centro ${v[0]}, ${v[1]}, ${v[2]} · giro ${v[3]}, ${v[4]}, ${v[5]} · tamanho ${v[10]}%`, ICONES.ajustes, (p) => editar(p, lado, aqui));
  });
  lista.botao("§cVoltar ao padrão (os 3 lados)", ICONES.apagar, async (p) => {
    if (!soDono(p)) return;
    if (await confirmar(p, { titulo: TITULO, texto: "Voltar a posição e o giro dos 3 lados ao padrão?" })) {
      const n = salvarCalibracao(-1);
      ok(p, `Padrão restaurado (${n} molduras ajustadas).`);
    }
    return aqui();
  });
  await lista.voltar(voltar).abrir(player);
}

/**
 * @param {Player} player
 * @param {number} lado
 * @param {Volta} voltar
 */
async function editar(player, lado, voltar) {
  if (!soDono(player)) return;
  const atual = valoresDoLado(estadoCalibracao(), lado);
  const campos = NOMES.map((nome, i) => ({ tipo: /** @type {const} */ ("numero"), rotulo: ROTULOS[nome], padrao: atual[i], min: FAIXAS[nome][0], max: FAIXAS[nome][1], casas: 0 }));
  const resposta = await perguntar(player, `${TITULO}: ${LADOS[lado]}`, campos);
  if (resposta) {
    const n = salvarCalibracao(lado, resposta);
    ok(player, `Moldura (${LADOS[lado]}) ajustada: ${n} carregada(s) mudaram na hora. Valores: ${resposta.join(", ")}`);
  }
  if (voltar) await voltar();
}

registrarComando({ nome: "calibrarmoldura", descricao: "Calibra a posição e o giro do item dentro das molduras (só o Dono)" }, (p) => menuCalibrarMoldura(p, undefined));
