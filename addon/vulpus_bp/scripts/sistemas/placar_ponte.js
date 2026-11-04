// @ts-check
// Placar do jogo → Discord e site. O JOGO é a fonte da verdade das kills PvP e dos duelos: o que muda aqui vai para o bot como
// evento "placar" (cogs_minecraft/ponte.py), com os números exatos de cada jogador. Assim o placar do Discord, o /perfil e o site
// mostram exatamente o mesmo que o placar do jogo (antes o bot contava sozinho pelas mensagens de morte, e não batia).
//
// Quem mudou fica marcado ("sujo") e sai em lotes pequenos (a mensagem para a ponte tem tamanho limitado) a cada 30 s. Sem resposta
// do bot, tenta de novo no ciclo seguinte. Na primeira vez (ou depois de uma versão nova deste formato) manda todo mundo, e o
// primeiro lote leva "ini" para o bot apagar o placar de kills antigo.
import { system, world } from "@minecraft/server";
import { lerMundo, salvarMundo } from "../core/db.js";
import { chamar, ponteViva } from "../core/ponte_cliente.js";
import { registrarErro } from "../core/util.js";
import { abatesDe } from "./placar_abates.js";
import { regDe, temporadaAtual } from "./duelos.js";
import { rotuloDivisao } from "./duelos_elo.js";

const PREFIXO_KILLS = "vulpus:abates:p:";
const PREFIXO_DUELOS = "vulpus:duelos:p:";
const CH_VERSAO = "vulpus:placar_ponte:v";
const VERSAO = 1;
const TICKS_CICLO = 30 * 20;
/** A mensagem para a ponte vai dentro de outro JSON (as aspas dobram): este é o teto do corpo. */
const TETO_CORPO = 1500;
const LOTES_POR_CICLO = 15;

/** @type {Set<string>} */
const sujosKills = new Set();
/** @type {Set<string>} */
const sujosDuelos = new Set();
let copiaCompleta = false;
let enviando = false;

/** As kills/mortes de alguém mudaram. @param {string} id */
export const marcarKills = (id) => void sujosKills.add(id);
/** O registro de duelos de alguém mudou. @param {string} id */
export const marcarDuelo = (id) => void sujosDuelos.add(id);

/** Todos os registros guardados (nova temporada, cópia completa). @param {boolean} kills @param {boolean} duelos */
export function marcarTodos(kills, duelos) {
  for (const chave of world.getDynamicPropertyIds()) {
    if (kills && chave.startsWith(PREFIXO_KILLS)) sujosKills.add(chave.slice(PREFIXO_KILLS.length));
    else if (duelos && chave.startsWith(PREFIXO_DUELOS)) sujosDuelos.add(chave.slice(PREFIXO_DUELOS.length));
  }
}

/** Tamanho do corpo como ele viaja até a ponte. @param {unknown} corpo */
const tamanho = (corpo) => JSON.stringify(JSON.stringify(corpo)).length;

/** Monta um lote que cabe na mensagem. Devolve o evento e os ids que entraram. */
function montarLote() {
  const temporada = temporadaAtual();
  /** @type {{ t: string, tp: number, ini?: boolean, k: any[], du: any[] }} */
  const ev = { t: "placar", tp: temporada, k: [], du: [] };
  if (copiaCompleta) ev.ini = true;
  /** @type {string[]} */
  const ks = [];
  /** @type {string[]} */
  const ds = [];
  /** @type {string[]} registros sem nome: não há o que mandar */
  const vazios = [];
  const cabe = () => tamanho({ eventos: [ev] }) <= TETO_CORPO;
  for (const id of sujosKills) {
    const r = abatesDe(id);
    if (!r.n) {
      vazios.push(id);
      continue;
    }
    ev.k.push({ i: id, n: r.n, k: r.k, m: r.m, s: r.ms });
    if (!cabe()) {
      ev.k.pop();
      break;
    }
    ks.push(id);
  }
  for (const id of sujosDuelos) {
    const r = regDe(id);
    if (!r.n) {
      vazios.push(`d:${id}`);
      continue;
    }
    ev.du.push({ i: id, n: r.n, e: r.e, v: r.v, d: r.d, j: r.jt, dv: rotuloDivisao(r.e, r.jt).texto.replace(/§./g, "") });
    if (!cabe()) {
      ev.du.pop();
      break;
    }
    ds.push(id);
  }
  for (const v of vazios) {
    if (v.startsWith("d:")) sujosDuelos.delete(v.slice(2));
    else sujosKills.delete(v);
  }
  return { ev, ks, ds };
}

async function enviar() {
  if (enviando || !ponteViva() || (sujosKills.size === 0 && sujosDuelos.size === 0)) return;
  enviando = true;
  try {
    for (let n = 0; n < LOTES_POR_CICLO && (sujosKills.size > 0 || sujosDuelos.size > 0); n++) {
      const { ev, ks, ds } = montarLote();
      if (ks.length === 0 && ds.length === 0) break;
      const r = await chamar("POST", "/mc/eventos", { eventos: [ev] });
      // só conta como entregue quando o bot confirma que aplicou (um bot antigo responderia 200 sem guardar nada)
      if (r.status !== 200 || r.corpo?.placar_ok !== true) break; // os mesmos ficam marcados e vão no próximo ciclo
      for (const id of ks) sujosKills.delete(id);
      for (const id of ds) sujosDuelos.delete(id);
      copiaCompleta = false;
    }
    if (sujosKills.size === 0 && sujosDuelos.size === 0 && lerMundo(CH_VERSAO, 0) !== VERSAO) salvarMundo(CH_VERSAO, VERSAO);
  } catch (e) {
    registrarErro("Placar para o Discord", e);
  } finally {
    enviando = false;
  }
}

world.afterEvents.worldLoad.subscribe(() => {
  system.runTimeout(() => {
    try {
      if (lerMundo(CH_VERSAO, 0) !== VERSAO) {
        // primeira vez com este formato: manda o placar inteiro, e o bot troca o que tinha pelo do jogo
        marcarTodos(true, true);
        copiaCompleta = true;
      }
    } catch (e) {
      registrarErro("Placar para o Discord (cópia completa)", e);
    }
  }, 200);
});
system.runInterval(() => void enviar(), TICKS_CICLO);
