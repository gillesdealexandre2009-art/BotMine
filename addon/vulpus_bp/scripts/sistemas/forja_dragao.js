// @ts-check
// FORJA DO DRAGÃO: transforma uma peça de Netherite do seu inventário na peça da Armadura do Dragão (e desfaz). Só quem matou o Ender Dragon
// (tag vulpus:matou_dragao) forja, e cada peça custa Escamas do Dragão (as do chefe do andar 6 da masmorra). A peça fica PRESA a quem forjou
// (core/item_dono.js). Diferente da Forja Kitsune (só visual, de graça, sem volta): aqui a armadura é conquistada, custa e dá poderes de
// exploração do conjunto completo (sistemas/dragao_poderes.js), nunca números a mais: a peça tem a proteção e a durabilidade da Netherite.
//
// SEGURANÇA (a mesma disciplina da Forja Kitsune; tudo conferido de novo NA CONFIRMAÇÃO, no mesmo tick da troca, sem await no meio):
//  * trava por jogador (ocupados) e ficha de sessão (token): abrir de novo invalida a tela antiga; confirmação velha não vale;
//  * o slot precisa ter EXATAMENTE o item mostrado (core/item_copia.js: assinaturaDe); as escamas são contadas de novo;
//  * o item novo é montado e CONFERIDO em memória antes de mexer no inventário (copiarConferido); se não bater, nada é gasto;
//  * a troca é um setItem no slot; só depois as escamas são gastas; se algo falhar, o original e as escamas voltam;
//  * jogador desconectado, forja removida ou jogador longe = cancelado sem gastar nada; a forja só a equipe quebra e a explosão não leva.
// DESFAZER: a peça do Dragão (de quem for, inclusive de outro dono, para ninguém ficar com um item morto) vira Netherite comum, sem aparência,
// com os mesmos encantamentos, nome e durabilidade; o dono, a trava e as escamas gastas não voltam.
// LIMITAÇÕES: só peças no inventário (hotbar e mochila), não vestidas nem em baú; marcas de armadura (trim) e outros dados que a API não lê
// não são copiados.
import { ItemStack, Player, system, world } from "@minecraft/server";
import { registrarComando } from "../core/comandos.js";
import { confirmar, Lista } from "../core/forms.js";
import { lerMundo, salvarMundo } from "../core/db.js";
import { ESCAMA, ehPecaDragao, PECAS_DRAGAO, PREFIXO_DRAGAO, TAG_MATOU_DRAGAO } from "../core/item_dono.js";
import { assinaturaDe, copiarConferido, encantosDe, maximoDe, restamDe } from "../core/item_copia.js";
import { ehStaff } from "../core/permissoes.js";
import { erro, msg, ok, registrarErro, som } from "../core/util.js";
import { ENCANTO } from "../textos/leilao.js";
import * as textos from "../textos/forja_dragao.js";

/** @typedef {import("@minecraft/server").Container} Container */
/** @typedef {import("@minecraft/server").ItemStack} ItemStackT */
/** @typedef {{ dim: string, x: number, y: number, z: number }} PosForja */
/** @typedef {{ slot: number, id: string, peca: keyof typeof textos.PECAS, destino: string, assinatura: string, modo: "forjar" | "desfazer", custo: number, nomeOrigem: string, nomeDestino: string, icone: string }} Entrada */
/** @typedef {{ token: number, pos: PosForja, entradas: Entrada[] }} Sessao */

export const BLOCO_FORJA = "vulpus:forja_dragao";
const DISTANCIA_MAX = 8;
const ESPERA_ABRIR = 10;
const CHAVE_LOG = "vulpus:forja_dragao:log";
const LOG_MAX = 40;
const LOG_CARACTERES = 20000;

/** @type {Map<string, Sessao>} */
const sessoes = new Map();
/** @type {Set<string>} */
const ocupados = new Set();
/** @type {Map<string, number>} */
const ultimaAbertura = new Map();
let proximoToken = 1;

/** @param {Player} player @returns {Container | undefined} */
const inventarioDe = (player) => player.getComponent("inventory")?.container;

/** Quantas Escamas do Dragão há no inventário (só pilhas sem outra trava além da própria escama). @param {Container} container */
export function contarEscamas(container) {
  let n = 0;
  for (let i = 0; i < container.size; i++) {
    const it = container.getItem(i);
    if (it && it.typeId === ESCAMA) n += it.amount;
  }
  return n;
}

/**
 * Plano para gastar `n` escamas: [slot, quantidade que sobra] em cada pilha usada, ou undefined se não há o bastante. Não mexe em nada.
 * @param {Container} container @param {number} n @returns {[number, number][] | undefined}
 */
export function planoDeEscamas(container, n) {
  /** @type {[number, number][]} */
  const plano = [];
  let falta = n;
  for (let i = 0; i < container.size && falta > 0; i++) {
    const it = container.getItem(i);
    if (!it || it.typeId !== ESCAMA) continue;
    const tira = Math.min(it.amount, falta);
    plano.push([i, it.amount - tira]);
    falta -= tira;
  }
  return falta > 0 ? undefined : plano;
}

/** @param {Player} player @returns {Entrada[]} */
function elegiveis(player) {
  const container = inventarioDe(player);
  /** @type {Entrada[]} */
  const saida = [];
  if (!container) return saida;
  const mereceForjar = player.hasTag(TAG_MATOU_DRAGAO);
  for (let slot = 0; slot < container.size; slot++) {
    const item = container.getItem(slot);
    if (!item || item.amount !== 1) continue;
    for (const peca of PECAS_DRAGAO) {
      const k = /** @type {keyof typeof textos.PECAS} */ (peca);
      if (mereceForjar && item.typeId === `minecraft:netherite_${peca}`) {
        saida.push({
          slot, id: item.typeId, peca: k, destino: `${PREFIXO_DRAGAO}${peca}`, assinatura: assinaturaDe(item), modo: "forjar", custo: textos.CUSTO[k],
          nomeOrigem: textos.NOME_NETHERITE(k), nomeDestino: textos.NOME_DRAGAO(k), icone: `textures/vulpus/itens/dragao_${peca}`,
        });
      } else if (item.typeId === `${PREFIXO_DRAGAO}${peca}`) {
        saida.push({
          slot, id: item.typeId, peca: k, destino: `minecraft:netherite_${peca}`, assinatura: assinaturaDe(item), modo: "desfazer", custo: 0,
          nomeOrigem: textos.NOME_DRAGAO(k), nomeDestino: textos.NOME_NETHERITE(k), icone: `textures/items/netherite_${peca}`,
        });
      }
    }
  }
  return saida;
}

/** @param {ItemStackT} item */
const resumoEncantos = (item) => encantosDe(item).map(([id, nivel]) => ENCANTO(id, nivel));

/** @param {Player} player @param {PosForja} pos */
async function abrirForja(player, pos) {
  try {
    if (!player.isValid || ocupados.has(player.id)) return;
    const agora = system.currentTick;
    if (agora - (ultimaAbertura.get(player.id) ?? -1e9) < ESPERA_ABRIR) return;
    ultimaAbertura.set(player.id, agora);
    const container = inventarioDe(player);
    const entradas = elegiveis(player);
    if (entradas.length === 0) {
      msg(player, player.hasTag(TAG_MATOU_DRAGAO) ? textos.SEM_ITENS : textos.SO_QUEM_MATOU);
      return;
    }
    /** @type {Sessao} */
    const sessao = { token: proximoToken++, pos, entradas };
    sessoes.set(player.id, sessao);
    const lista = new Lista(textos.TITULO).texto(textos.CORPO_LISTA(entradas.length, container ? contarEscamas(container) : 0));
    for (const entrada of entradas) {
      const item = container?.getItem(entrada.slot);
      const titulo = entrada.modo === "forjar" ? `${entrada.nomeOrigem} → ${entrada.nomeDestino} (${entrada.custo} escamas)` : `Desfazer: ${entrada.nomeOrigem} → ${entrada.nomeDestino}`;
      lista.botao(textos.BOTAO_ITEM(titulo, item ? restamDe(item) : undefined, item ? maximoDe(item) : undefined), entrada.icone, (p) => escolher(p, sessao.token, entrada));
    }
    await lista.abrir(player);
  } catch (e) {
    registrarErro("Forja do Dragão: abrir", e);
  }
}

/** @param {Player} player @param {number} token @param {Entrada} entrada */
async function escolher(player, token, entrada) {
  try {
    if (sessoes.get(player.id)?.token !== token) {
      msg(player, textos.MENU_ANTIGO);
      return;
    }
    const item = inventarioDe(player)?.getItem(entrada.slot);
    if (!item || assinaturaDe(item) !== entrada.assinatura) {
      erro(player, textos.ITEM_MUDOU);
      sessoes.delete(player.id);
      return;
    }
    const detalhes = textos.DETALHES(restamDe(item), maximoDe(item), resumoEncantos(item), item.nameTag);
    const aceito = await confirmar(player, {
      titulo: textos.TITULO_CONFIRMAR,
      texto: entrada.modo === "forjar" ? textos.CONFIRMAR_FORJAR(entrada.nomeOrigem, entrada.nomeDestino, entrada.custo, detalhes) : textos.CONFIRMAR_DESFAZER(entrada.nomeOrigem, entrada.nomeDestino, detalhes),
      sim: entrada.modo === "forjar" ? textos.BOTAO_FORJAR : textos.BOTAO_DESFAZER,
      nao: textos.BOTAO_CANCELAR,
    });
    if (aceito) trocar(player, token, entrada);
  } catch (e) {
    registrarErro("Forja do Dragão: escolher", e);
  }
}

/** @param {Player} player @param {PosForja} pos */
function forjaValida(player, pos) {
  const bloco = world.getDimension(pos.dim).getBlock({ x: pos.x, y: pos.y, z: pos.z });
  if (!bloco || bloco.typeId !== BLOCO_FORJA) return "sumiu";
  if (player.dimension.id !== pos.dim) return "longe";
  const dx = player.location.x - (pos.x + 0.5);
  const dy = player.location.y - (pos.y + 0.5);
  const dz = player.location.z - (pos.z + 0.5);
  return dx * dx + dy * dy + dz * dz > DISTANCIA_MAX * DISTANCIA_MAX ? "longe" : "ok";
}

/**
 * A troca em si. TUDO síncrono: do último teste até o setItem não há await, então nada muda no meio.
 * @param {Player} player @param {number} token @param {Entrada} entrada
 */
function trocar(player, token, entrada) {
  if (!player.isValid) return;
  if (ocupados.has(player.id)) return;
  ocupados.add(player.id);
  try {
    const sessao = sessoes.get(player.id);
    if (!sessao || sessao.token !== token) {
      msg(player, textos.MENU_ANTIGO);
      return;
    }
    sessoes.delete(player.id); // a confirmação vale uma vez só
    if (entrada.modo === "forjar" && !player.hasTag(TAG_MATOU_DRAGAO)) {
      erro(player, textos.SO_QUEM_MATOU);
      return;
    }
    const estado = forjaValida(player, sessao.pos);
    if (estado !== "ok") {
      erro(player, estado === "sumiu" ? textos.FORJA_SUMIU : textos.MUITO_LONGE);
      return;
    }
    const container = inventarioDe(player);
    const atual = container?.getItem(entrada.slot);
    if (!container || !atual || atual.typeId !== entrada.id || assinaturaDe(atual) !== entrada.assinatura) {
      erro(player, textos.ITEM_MUDOU);
      return;
    }
    /** @type {[number, number][] | undefined} */
    let plano;
    if (entrada.modo === "forjar") {
      plano = planoDeEscamas(container, entrada.custo);
      if (!plano) {
        erro(player, textos.FALTAM_ESCAMAS(contarEscamas(container), entrada.custo));
        return;
      }
    }
    const lore = entrada.modo === "forjar" ? (atual.getLore().length ? atual.getLore() : textos.LORE_DRAGAO) : JSON.stringify(atual.getLore()) === JSON.stringify(textos.LORE_DRAGAO) ? [] : atual.getLore();
    const novo = copiarConferido(atual, entrada.destino, entrada.modo === "forjar" ? { lore, donoId: player.id } : { lore, soltar: true });
    if (!novo) {
      erro(player, textos.FALHOU_COPIA);
      registrarForja(player, "cópia recusada", `${entrada.id} slot ${entrada.slot}`);
      return;
    }
    // guarda as pilhas de escama como estão, para devolver se algo falhar
    /** @type {[number, ItemStack | undefined][]} */
    const guardadas = (plano ?? []).map(([slot]) => [slot, container.getItem(slot)]);
    let trocou = false;
    try {
      container.setItem(entrada.slot, novo);
      const depois = container.getItem(entrada.slot);
      trocou = !!depois && depois.typeId === entrada.destino;
      if (trocou && plano) {
        for (const [slot, sobra] of plano) {
          const pilha = container.getItem(slot);
          if (!pilha || pilha.typeId !== ESCAMA) throw new Error("pilha de escamas mudou");
          if (sobra > 0) {
            pilha.amount = sobra;
            container.setItem(slot, pilha);
          } else container.setItem(slot, undefined);
        }
      }
    } catch (e) {
      trocou = false;
      registrarErro("Forja do Dragão: setItem", e);
    }
    if (!trocou) {
      let restaurou = false;
      try {
        container.setItem(entrada.slot, atual);
        for (const [slot, pilha] of guardadas) container.setItem(slot, pilha);
        restaurou = container.getItem(entrada.slot)?.typeId === entrada.id;
      } catch (e) {
        registrarErro("Forja do Dragão: restaurar original", e);
      }
      erro(player, restaurou ? textos.FALHOU_RESTAURADO : textos.FALHOU_TROCA);
      registrarForja(player, restaurou ? "falha (original devolvido)" : "FALHA GRAVE", `${entrada.id} slot ${entrada.slot}`);
      return;
    }
    ok(player, entrada.modo === "forjar" ? textos.SUCESSO_FORJAR(entrada.nomeDestino) : textos.SUCESSO_DESFAZER(entrada.nomeDestino));
    som(player, entrada.modo === "forjar" ? "mob.enderdragon.growl" : "random.anvil_use", { volume: 0.7 });
    registrarForja(player, entrada.modo === "forjar" ? "forjou" : "desfez", `${entrada.id} -> ${entrada.destino} | dur ${restamDe(atual) ?? "?"}/${maximoDe(atual) ?? "?"} | ${encantosDe(atual).length} enc. | custo ${entrada.custo}`);
  } catch (e) {
    registrarErro("Forja do Dragão: trocar", e);
    erro(player, textos.FALHOU_TROCA);
  } finally {
    ocupados.delete(player.id);
  }
}

world.beforeEvents.playerInteractWithBlock.subscribe((ev) => {
  if (ev.block.typeId !== BLOCO_FORJA || !ev.isFirstEvent || ev.player.isSneaking) return;
  ev.cancel = true;
  const { player, block } = ev;
  /** @type {PosForja} */
  const pos = { dim: block.dimension.id, x: block.x, y: block.y, z: block.z };
  system.run(() => void abrirForja(player, pos));
});

world.afterEvents.playerLeave.subscribe(({ playerId }) => {
  sessoes.delete(playerId);
  ocupados.delete(playerId);
  ultimaAbertura.delete(playerId);
});

// a forja é do Fim: só a equipe quebra e a explosão não leva
world.beforeEvents.playerBreakBlock.subscribe((ev) => {
  if (ev.block.typeId !== BLOCO_FORJA || ehStaff(ev.player)) return;
  ev.cancel = true;
  const player = ev.player;
  system.run(() => erro(player, textos.SO_STAFF_QUEBRAR));
});
try {
  world.beforeEvents.explosion.subscribe((ev) => {
    ev.setImpactedBlocks(ev.getImpactedBlocks().filter((b) => b.typeId !== BLOCO_FORJA));
  });
} catch (e) {
  registrarErro("Forja do Dragão: proteger da explosão", e);
}

// ───────────────────────────── registro das trocas ─────────────────────────────
/** @typedef {{ t: number, a: string, o: string, d: string }} LinhaForja */

/** @param {Player} player @param {string} acao @param {string} detalhe */
function registrarForja(player, acao, detalhe) {
  console.warn(`[Vulpus][ForjaDragao] ${player.name} | ${acao} | ${detalhe}`);
  try {
    /** @type {LinhaForja[]} */
    const lista = [{ t: Date.now(), a: player.name.slice(0, 32), o: acao.slice(0, 40), d: detalhe.slice(0, 100) }, ...linhasForja()].slice(0, LOG_MAX);
    while (lista.length > 1 && JSON.stringify(lista).length > LOG_CARACTERES) lista.pop();
    salvarMundo(CHAVE_LOG, lista);
  } catch (e) {
    registrarErro("Forja do Dragão: log", e);
  }
}

/** @returns {LinhaForja[]} */
function linhasForja() {
  const lido = lerMundo(CHAVE_LOG, []);
  return (Array.isArray(lido) ? lido : []).filter((l) => l && typeof l.t === "number" && typeof l.a === "string" && typeof l.o === "string");
}

// ───────────────────────────── comandos da equipe ─────────────────────────────
registrarComando(
  { nome: "forjadragao", descricao: textos.DESC_DAR, staff: true, parametros: [{ nome: "acao", tipo: "texto", opcional: true }] },
  (p, [acao]) => {
    if (String(acao ?? "").trim().toLowerCase() === "log") {
      const linhas = linhasForja().slice(0, 10);
      if (!linhas.length) msg(p, textos.LOG_VAZIO);
      for (const l of linhas) msg(p, textos.LOG_LINHA(`${new Date(l.t).toISOString().slice(0, 16).replace("T", " ")} | ${l.a} | ${l.o} | ${l.d}`));
      return;
    }
    const container = inventarioDe(p);
    if (!container) return;
    const sobra = container.addItem(new ItemStack(BLOCO_FORJA, 1));
    if (sobra) p.dimension.spawnItem(sobra, p.location);
    ok(p, textos.DAR_OK);
  },
);

