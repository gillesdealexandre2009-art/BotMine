// @ts-check
// FORJA KITSUNE: troca a APARÊNCIA de um equipamento de Netherite pela da coleção Kitsune (armadura, armas e ferramentas inspiradas
// nos samurais). Zero pay-to-win: não custa nada além do próprio item, o item Kitsune tem as mesmas propriedades do original e a troca
// não tem volta. A coleção Kitsune e o Nove Caudas exigem o selo Kitsune (e as de Booster, a tag Booster): quem não tem o direito não vê a opção, a troca é cancelada
// sem consumir nada e, se uma peça dessas aparecer com quem não pode, ela volta a ser Netherite (equip_exclusivo.js).
//
// Como funciona: o bloco vulpus:forja_kitsune (a equipe coloca com /vulpus:forjakitsune) abre uma lista com os equipamentos de
// Netherite do inventário. Escolher um mostra a confirmação (de/para). Ao confirmar, o original é trocado, no mesmo slot, pelo item Kitsune.
//
// SEGURANÇA (tudo é conferido de novo NA CONFIRMAÇÃO, no mesmo tick da troca, sem nenhum await no meio):
//  * trava por jogador (ocupados) e fichas de sessão (token): abrir a forja de novo invalida a tela antiga; confirmação velha não vale;
//  * o slot precisa ainda ter EXATAMENTE o item mostrado (tipo, quantidade 1, durabilidade, encantamentos, nome, lore, travas, propriedades);
//  * o item novo é montado e CONFERIDO em memória antes de mexer no inventário: se a cópia não bater, nada é consumido;
//  * a troca é um único setItem no slot (nunca existem os dois ao mesmo tempo); se a leitura de volta falhar, o original é restaurado;
//  * jogador desconectado, forja removida ou jogador longe = a troca é cancelada sem consumir nada;
//  * a forja só pode ser quebrada pela equipe e não sofre explosão.
//
// Preservado: durabilidade (dano; escalado se o máximo for diferente), encantamentos, nome, lore, lockMode, keepOnDeath, canPlaceOn,
// canDestroy e as propriedades dinâmicas do item.
// LIMITAÇÕES CONHECIDAS: só valem peças no inventário (hotbar e mochila): peça vestida, na mão secundária ou dentro de baú/shulker
// não aparece (tire e deixe no inventário). Não há como ler/copiar dano de ataque, tenacidade, resistência a repulsão ou "fire resistant" pela
// API: esses valores vêm do JSON do item Kitsune (documentados no relatório da coleção) e a auditoria (/vulpus:kitsuneauditoria) compara
// só o que o jogo deixa ler. O caminho inverso (Kitsune -> Netherite) não existe. Nada da Netherite vai para o leilão como Kitsune e vice-versa:
// são itens diferentes. O bloco da forja não vai para o leilão.
import { EnchantmentTypes, ItemStack, Player, system, world } from "@minecraft/server";
import { registrarComando } from "../core/comandos.js";
import { confirmar, Lista } from "../core/forms.js";
import { lerMundo, salvarMundo } from "../core/db.js";
import { ehDono } from "../core/dono.js";
import { ehStaff } from "../core/permissoes.js";
import { erro, msg, ok, registrarErro, som } from "../core/util.js";
import { ICONES, TAG_BOOSTER } from "../config.js";
import { origemNetherite, PECAS_TEMA, SO_BOOSTER, TEMAS_EXTRAS } from "../textos/forja_temas.js";
import { ENCANTO } from "../textos/leilao.js";
import * as textos from "../textos/forja_kitsune.js";
import { SO_KITSUNE } from "../textos/equip_exclusivo.js";
import { infoDoItem, podeTer } from "./equip_exclusivo_regras.js";
import { temSelo } from "./kitsune.js";

/** @typedef {import("@minecraft/server").Container} Container */
/** @typedef {{ dim: string, x: number, y: number, z: number }} PosForja */
/** @typedef {{ peca: string, destino: string, icone: string }} Receita */
/** @typedef {{ slot: number, id: string, peca: string, destino: string, assinatura: string, nomeOrigem: string, nomeDestino: string, icone: string, booster: boolean, lore: readonly string[] }} Entrada */
/** @typedef {{ token: number, pos: PosForja, entradas: Entrada[] }} Sessao */

export const BLOCO_FORJA = "vulpus:forja_kitsune";
/** Distância máxima (blocos) entre a pessoa e a forja na hora de confirmar. */
const DISTANCIA_MAX = 8;
/** Ticks mínimos entre duas aberturas da mesma pessoa (evita clique repetido). */
const ESPERA_ABRIR = 10;
const CHAVE_LOG = "vulpus:forja:log";
const LOG_MAX = 40;
const LOG_CARACTERES = 20000;

const PECAS = Object.keys(textos.PECAS);

/**
 * Netherite -> Kitsune. Só nesta direção.
 * @type {Readonly<Record<string, Receita>>}
 */
export const RECEITAS = Object.freeze(
  Object.fromEntries(
    PECAS.map((peca) => [
      origemNetherite(peca),
      { peca, destino: `vulpus:kitsune_${peca}`, icone: peca === "spear" || peca === "trident" ? ICONES.kitsune : `textures/items/netherite_${peca}` },
    ]),
  ),
);

/** @type {Map<string, Sessao>} jogador -> a tela aberta (uma por pessoa) */
const sessoes = new Map();
/** @type {Set<string>} quem está com uma troca em andamento */
const ocupados = new Set();
/** @type {Map<string, number>} jogador -> tick da última abertura */
const ultimaAbertura = new Map();
let proximoToken = 1;

// ───────────────────────────── leitura e cópia das propriedades ─────────────────────────────

/** @param {ItemStack} item @returns {[string, number][]} id sem prefixo e nível, em ordem */
function encantosDe(item) {
  const lista = item.getComponent("enchantable")?.getEnchantments() ?? [];
  return lista.map((e) => /** @type {[string, number]} */ ([e.type.id.replace(/^minecraft:/, ""), e.level])).sort((a, b) => a[0].localeCompare(b[0]));
}

/** @param {ItemStack} item @returns {[string, string][]} propriedades dinâmicas em ordem */
function propriedadesDe(item) {
  try {
    return item
      .getDynamicPropertyIds()
      .sort()
      .map((id) => /** @type {[string, string]} */ ([id, JSON.stringify(item.getDynamicProperty(id))]));
  } catch {
    return [];
  }
}

/** @param {ItemStack} item */
const danoDe = (item) => item.getComponent("durability")?.damage;
/** @param {ItemStack} item */
const maximoDe = (item) => item.getComponent("durability")?.maxDurability;
/** Usos que ainda restam (máximo - dano), ou undefined se o item não gasta. @param {ItemStack} item */
function restamDe(item) {
  const d = item.getComponent("durability");
  return d ? d.maxDurability - d.damage : undefined;
}

/**
 * Tudo o que a troca precisa preservar, numa string comparável. Se mudar entre a lista e a confirmação, a troca é recusada.
 * @param {ItemStack} item
 */
function assinaturaDe(item) {
  return JSON.stringify([
    item.typeId,
    item.amount,
    item.nameTag ?? "",
    item.getLore(),
    danoDe(item) ?? -1,
    encantosDe(item),
    item.lockMode,
    item.keepOnDeath,
    item.getCanPlaceOn(),
    item.getCanDestroy(),
    propriedadesDe(item),
  ]);
}

/**
 * Lore do item novo: a do original, se a pessoa já escreveu uma; senão a descrição da coleção ("só visual, mesmas propriedades").
 * @param {ItemStack} original
 * @param {readonly string[]} [padrao]
 * @returns {readonly string[]}
 */
function loreEsperada(original, padrao = textos.LORE_COLECAO) {
  const lore = original.getLore();
  return lore.length ? lore : padrao;
}

/**
 * Monta o item Kitsune com as propriedades do original e CONFERE o resultado antes de devolver. Não mexe em inventário nenhum.
 * @param {ItemStack} original
 * @param {string} destino
 * @param {readonly string[]} [lorePadrao] lore se o original não tinha
 * @returns {ItemStack | undefined} undefined se não deu para copiar tudo com segurança
 */
function montarKitsune(original, destino, lorePadrao = textos.LORE_COLECAO) {
  try {
    const novo = new ItemStack(destino, 1);
    if (original.nameTag) novo.nameTag = original.nameTag;
    const lore = loreEsperada(original, lorePadrao);
    novo.setLore([...lore]);
    novo.lockMode = original.lockMode;
    novo.keepOnDeath = original.keepOnDeath;
    const colocar = original.getCanPlaceOn();
    if (colocar.length) novo.setCanPlaceOn(colocar);
    const quebrar = original.getCanDestroy();
    if (quebrar.length) novo.setCanDestroy(quebrar);
    for (const [id] of propriedadesDe(original)) {
      const valor = original.getDynamicProperty(id);
      if (valor !== undefined) novo.setDynamicProperty(id, valor);
    }
    const encantos = original.getComponent("enchantable")?.getEnchantments() ?? [];
    if (encantos.length) {
      const alvo = novo.getComponent("enchantable");
      if (!alvo) return undefined;
      alvo.addEnchantments(encantos);
    }
    const dOrig = original.getComponent("durability");
    const dNovo = novo.getComponent("durability");
    if (dOrig && dNovo && dOrig.maxDurability > 0) {
      // máximos iguais: copia o dano; se um dia diferirem, mantém a MESMA fração de desgaste
      dNovo.damage = dOrig.maxDurability === dNovo.maxDurability ? dOrig.damage : Math.round((dOrig.damage * dNovo.maxDurability) / dOrig.maxDurability);
    }
    // conferência: o que foi copiado precisa bater com o original
    const igualEncantos = JSON.stringify(encantosDe(novo)) === JSON.stringify(encantosDe(original));
    const igualProp = JSON.stringify(propriedadesDe(novo)) === JSON.stringify(propriedadesDe(original));
    const danoEsperado = dOrig && dNovo ? (dOrig.maxDurability === dNovo.maxDurability ? dOrig.damage : Math.round((dOrig.damage * dNovo.maxDurability) / dOrig.maxDurability)) : undefined;
    const igualDano = danoEsperado === undefined || danoDe(novo) === danoEsperado;
    const igualMeta =
      (novo.nameTag ?? "") === (original.nameTag ?? "") &&
      JSON.stringify(novo.getLore()) === JSON.stringify(loreEsperada(original, lorePadrao)) &&
      novo.lockMode === original.lockMode &&
      novo.keepOnDeath === original.keepOnDeath &&
      JSON.stringify(novo.getCanPlaceOn()) === JSON.stringify(original.getCanPlaceOn()) &&
      JSON.stringify(novo.getCanDestroy()) === JSON.stringify(original.getCanDestroy());
    return igualEncantos && igualProp && igualDano && igualMeta && novo.amount === 1 ? novo : undefined;
  } catch (e) {
    registrarErro("Forja Kitsune: montar item", e);
    return undefined;
  }
}

// ───────────────────────────── abrir, escolher e confirmar ─────────────────────────────

/** @param {Player} player @returns {Container | undefined} */
const inventarioDe = (player) => player.getComponent("inventory")?.container;

/** Peças de Netherite do inventário que dá para transformar (quantidade 1). @param {Player} player @returns {Entrada[]} */
function elegiveis(player) {
  const container = inventarioDe(player);
  /** @type {Entrada[]} */
  const saida = [];
  if (!container) return saida;
  const quem = { selo: temSelo(player), booster: player.hasTag(TAG_BOOSTER), dono: ehDono(player) };
  for (let slot = 0; slot < container.size; slot++) {
    const item = container.getItem(slot);
    const receita = item ? RECEITAS[item.typeId] : undefined;
    if (item && receita && item.amount === 1 && podeTer("kitsune", quem)) {
      saida.push({ slot, id: item.typeId, peca: receita.peca, destino: receita.destino, assinatura: assinaturaDe(item), nomeOrigem: textos.NOME_NETHERITE(receita.peca), nomeDestino: textos.NOME_KITSUNE(receita.peca), icone: receita.icone, booster: false, lore: textos.LORE_COLECAO });
    }
    // temas extras das armaduras: upgrade Nove Caudas (de uma peça Kitsune) e as duas de Booster (de uma de Netherite)
    for (const extra of TEMAS_EXTRAS) {
      const doJogo = extra.origem.startsWith("minecraft:");
      if (!item || item.amount !== 1 || !podeTer(extra.booster ? "booster" : "kitsune", quem)) continue;
      const peca = doJogo && item.typeId === origemNetherite("trident") ? "trident" : item.typeId.startsWith(extra.origem) ? item.typeId.slice(extra.origem.length) : "";
      if (!PECAS_TEMA.includes(peca)) continue;
      const origem = extra.origem.startsWith("minecraft:") ? textos.NOME_NETHERITE(peca) : textos.NOME_KITSUNE(peca);
      saida.push({ slot, id: item.typeId, peca, destino: extra.destino + peca, assinatura: assinaturaDe(item), nomeOrigem: origem, nomeDestino: `${textos.PECAS[/** @type {keyof typeof textos.PECAS} */ (peca)]} ${extra.nome}`, icone: `textures/vulpus/itens/${extra.tema}_${peca}`, booster: extra.booster, lore: extra.lore });
    }
  }
  return saida;
}

/** @param {ItemStack} item */
function resumoEncantos(item) {
  return encantosDe(item).map(([id, nivel]) => ENCANTO(id, nivel));
}

/**
 * @param {Player} player
 * @param {PosForja} pos
 */
async function abrirForja(player, pos) {
  try {
    if (!player.isValid || ocupados.has(player.id)) return;
    const agora = system.currentTick;
    if (agora - (ultimaAbertura.get(player.id) ?? -1e9) < ESPERA_ABRIR) return;
    ultimaAbertura.set(player.id, agora);
    const entradas = elegiveis(player);
    if (entradas.length === 0) {
      msg(player, textos.SEM_ITENS);
      return;
    }
    /** @type {Sessao} */
    const sessao = { token: proximoToken++, pos, entradas };
    sessoes.set(player.id, sessao); // uma tela por pessoa: abrir de novo deixa a anterior sem validade
    const container = inventarioDe(player);
    const lista = new Lista(textos.TITULO).texto(textos.CORPO_LISTA(entradas.length));
    for (const entrada of entradas) {
      const item = container?.getItem(entrada.slot);
      lista.botao(
        textos.BOTAO_ITEM(entrada.destino === RECEITAS[entrada.id]?.destino ? entrada.nomeOrigem : `${entrada.nomeOrigem} → ${entrada.nomeDestino}`, item ? restamDe(item) : undefined, item ? maximoDe(item) : undefined, item ? encantosDe(item).length : 0),
        entrada.icone,
        (p) => escolher(p, sessao.token, entrada),
      );
    }
    await lista.abrir(player);
  } catch (e) {
    registrarErro("Forja Kitsune: abrir", e);
  }
}

/**
 * @param {Player} player
 * @param {number} token
 * @param {Entrada} entrada
 */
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
      texto: textos.CONFIRMAR(entrada.nomeOrigem, entrada.nomeDestino, detalhes),
      sim: textos.BOTAO_FORJAR,
      nao: textos.BOTAO_CANCELAR,
    });
    if (aceito) trocar(player, token, entrada);
  } catch (e) {
    registrarErro("Forja Kitsune: escolher", e);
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
 * @param {Player} player
 * @param {number} token
 * @param {Entrada} entrada
 */
function trocar(player, token, entrada) {
  if (!player.isValid) return; // desconectou: nada acontece
  if (ocupados.has(player.id)) return;
  ocupados.add(player.id);
  try {
    const sessao = sessoes.get(player.id);
    if (!sessao || sessao.token !== token) {
      msg(player, textos.MENU_ANTIGO);
      return;
    }
    sessoes.delete(player.id); // a confirmação vale uma vez só
    const familia = infoDoItem(entrada.destino)?.familia;
    if (familia && !podeTer(familia, { selo: temSelo(player), booster: player.hasTag(TAG_BOOSTER), dono: ehDono(player) })) {
      erro(player, familia === "booster" ? SO_BOOSTER : SO_KITSUNE);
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
    const novo = montarKitsune(atual, entrada.destino, entrada.lore);
    if (!novo) {
      erro(player, textos.FALHOU_COPIA);
      registrarForja(player, "cópia recusada", `${entrada.id} slot ${entrada.slot}`);
      return;
    }
    let trocou = false;
    try {
      container.setItem(entrada.slot, novo);
      const depois = container.getItem(entrada.slot);
      trocou = !!depois && depois.typeId === entrada.destino;
    } catch (e) {
      registrarErro("Forja Kitsune: setItem", e);
    }
    if (!trocou) {
      let restaurou = false;
      try {
        container.setItem(entrada.slot, atual);
        restaurou = container.getItem(entrada.slot)?.typeId === entrada.id;
      } catch (e) {
        registrarErro("Forja Kitsune: restaurar original", e);
      }
      erro(player, restaurou ? textos.FALHOU_RESTAURADO : textos.FALHOU_TROCA);
      registrarForja(player, restaurou ? "falha (original devolvido)" : "FALHA GRAVE", `${entrada.id} slot ${entrada.slot}`);
      return;
    }
    ok(player, textos.SUCESSO(entrada.nomeDestino));
    som(player, "random.anvil_use", { volume: 0.8 });
    registrarForja(player, "forjou", `${entrada.id} -> ${entrada.destino} | dur ${restamDe(atual) ?? "?"}/${maximoDe(atual) ?? "?"} | ${encantosDe(atual).length} enc.`);
  } catch (e) {
    registrarErro("Forja Kitsune: trocar", e);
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

// quem sai do jogo perde a sessão: uma confirmação pendente nunca vale
world.afterEvents.playerLeave.subscribe(({ playerId }) => {
  sessoes.delete(playerId);
  ocupados.delete(playerId);
  ultimaAbertura.delete(playerId);
});

// a forja é da toca: só a equipe quebra e a explosão não leva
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
  registrarErro("Forja Kitsune: proteger da explosão", e);
}

// ───────────────────────────── registro das trocas ─────────────────────────────

/** @typedef {{ t: number, a: string, o: string, d: string }} LinhaForja */

/** @param {Player} player @param {string} acao @param {string} detalhe */
function registrarForja(player, acao, detalhe) {
  console.warn(`[Vulpus][Forja] ${player.name} | ${acao} | ${detalhe}`);
  try {
    /** @type {LinhaForja[]} */
    const lista = [{ t: Date.now(), a: player.name.slice(0, 32), o: acao.slice(0, 40), d: detalhe.slice(0, 100) }, ...linhasForja()].slice(0, LOG_MAX);
    while (lista.length > 1 && JSON.stringify(lista).length > LOG_CARACTERES) lista.pop();
    salvarMundo(CHAVE_LOG, lista);
  } catch (e) {
    registrarErro("Forja Kitsune: log", e);
  }
}

/** @returns {LinhaForja[]} o mais novo primeiro */
function linhasForja() {
  const lido = lerMundo(CHAVE_LOG, []);
  return (Array.isArray(lido) ? lido : []).filter((l) => l && typeof l.t === "number" && typeof l.a === "string" && typeof l.o === "string");
}

// ───────────────────────────── comandos da equipe ─────────────────────────────

registrarComando(
  { nome: "forjakitsune", descricao: textos.DESC_DAR, staff: true, parametros: [{ nome: "acao", tipo: "texto", opcional: true }] },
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

/**
 * Compara dois itens recém-criados em memória, só com o que a API deixa ler. @param {string} peca
 * @returns {{ estado: "ok" | "diferente" | "sem", linhas: string[], resumo: string }}
 */
function compararPar(peca) {
  const idO = origemNetherite(peca);
  const idK = `vulpus:kitsune_${peca}`;
  /** @type {ItemStack} */
  let o;
  /** @type {ItemStack} */
  let k;
  try {
    o = new ItemStack(idO, 1);
  } catch {
    return { estado: "sem", linhas: ["o item de Netherite não existe nesta versão"], resumo: "" };
  }
  try {
    k = new ItemStack(idK, 1);
  } catch {
    return { estado: "sem", linhas: [`${idK} ainda não existe`], resumo: "" };
  }
  /** @type {string[]} */
  const dif = [];
  if (o.maxAmount !== k.maxAmount) dif.push(`pilha ${o.maxAmount} x ${k.maxAmount}`);
  const dO = o.getComponent("durability");
  const dK = k.getComponent("durability");
  if (!!dO !== !!dK) dif.push("durabilidade: um dos dois não tem");
  if (dO && dK) {
    if (dO.maxDurability !== dK.maxDurability) dif.push(`durabilidade máx. ${dO.maxDurability} x ${dK.maxDurability}`);
    for (const nivel of [0, 1, 2, 3]) {
      if (dO.getDamageChance(nivel) !== dK.getDamageChance(nivel)) dif.push(`chance de dano (inquebrável ${nivel}): ${dO.getDamageChance(nivel)} x ${dK.getDamageChance(nivel)}`);
    }
  }
  const eO = o.getComponent("enchantable");
  const eK = k.getComponent("enchantable");
  let aceitos = 0;
  if (!!eO !== !!eK) dif.push("encantável: um dos dois não é");
  if (eO && eK) {
    const slotsO = [...eO.slots].map(String).sort().join(",");
    const slotsK = [...eK.slots].map(String).sort().join(",");
    if (slotsO !== slotsK) dif.push(`grupo de encantamento ${slotsO} x ${slotsK}`);
    /** @type {string[]} */
    const trocados = [];
    for (const tipo of EnchantmentTypes.getAll()) {
      const a = eO.canAddEnchantment({ type: tipo, level: 1 });
      const b = eK.canAddEnchantment({ type: tipo, level: 1 });
      if (a) aceitos++;
      if (a !== b) trocados.push(tipo.id.replace(/^minecraft:/, ""));
    }
    if (trocados.length) dif.push(`encantamentos aceitos diferentes: ${trocados.slice(0, 6).join(", ")}`);
  }
  const tagsO = o.getTags().sort().join(",");
  const tagsK = k.getTags().filter((t) => !t.startsWith("vulpus:")).sort().join(",");
  if (tagsO !== tagsK) dif.push(`tags ${tagsO || "-"} x ${tagsK || "-"}`);
  const cO = o.getComponent("cooldown");
  const cK = k.getComponent("cooldown");
  if (!!cO !== !!cK) dif.push("cooldown: um dos dois não tem");
  if (cO && cK && (cO.cooldownCategory !== cK.cooldownCategory || cO.cooldownTicks !== cK.cooldownTicks)) {
    dif.push(`cooldown ${cO.cooldownCategory}/${cO.cooldownTicks} x ${cK.cooldownCategory}/${cK.cooldownTicks}`);
  }
  const resumo = `dur. ${dO?.maxDurability ?? "-"}, ${aceitos} encantamentos aceitos, pilha ${o.maxAmount}, ${o.getTags().length} tags`;
  return { estado: dif.length ? "diferente" : "ok", linhas: dif, resumo };
}

registrarComando({ nome: "kitsuneauditoria", descricao: textos.DESC_AUDITORIA, staff: true }, (p) => {
  msg(p, textos.AUDITORIA_TITULO);
  let nOk = 0;
  let nDif = 0;
  let nSem = 0;
  for (const peca of PECAS) {
    const nome = textos.NOME_KITSUNE(peca);
    try {
      const r = compararPar(peca);
      if (r.estado === "sem") {
        nSem++;
        msg(p, textos.AUDITORIA_SEM_ITEM(nome, r.linhas[0]));
      } else if (r.estado === "ok") {
        nOk++;
        msg(p, textos.AUDITORIA_OK(nome, r.resumo));
      } else {
        nDif++;
        msg(p, textos.AUDITORIA_DIFERENTE(nome, r.linhas));
      }
    } catch (e) {
      nSem++;
      registrarErro(`Forja Kitsune: auditoria de ${peca}`, e);
      msg(p, textos.AUDITORIA_SEM_ITEM(nome, "erro ao comparar (veja o Content Log)"));
    }
  }
  msg(p, textos.AUDITORIA_RESUMO(nOk, nDif, nSem));
});
