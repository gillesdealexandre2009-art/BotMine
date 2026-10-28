// @ts-check
// Loja de preço fixo: itens do dia a dia com estoque compartilhado (jogadores reabastecem vendendo), com teto por item
// (loja_catalogo.js: LIMITE_ITEM) para que farm de item barato não vire Caudas sem fim.
// Compra e venda pelo menu; encantados pedem confirmação extra antes de vender.
import { ItemStack } from "@minecraft/server";
import { ICONES } from "../config.js";
import { registrarComando } from "../core/comandos.js";
import { config, lerMundo, salvarMundo } from "../core/db.js";
import { confirmar, Lista, perguntar } from "../core/forms.js";
import { diaBrasilia, erro, msg, ok, registrarErro, som } from "../core/util.js";
import { adicionarCaudas, saldo } from "./caudas.js";
import { CATALOGO, CATEGORIAS, compraDoJogador, iconeDe, limiteDe, POR_ID } from "../textos/loja_catalogo.js";
import * as textos from "../textos/loja.js";

/** @typedef {import("@minecraft/server").Player} Player */

const CHAVE_ESTOQUE = "vulpus:loja:estoque";

// ───────────────────────────── estoque ─────────────────────────────

/** @type {Map<string, number> | null} */
let cache = null;
let sujo = false;

function carregar() {
  if (cache) return cache;
  /** @type {Record<string, number>} */
  const raw = lerMundo(CHAVE_ESTOQUE, {});
  cache = new Map(Object.entries(raw));
  return cache;
}

function salvar() {
  if (!cache || !sujo) return;
  /** @type {Record<string, number>} */
  const obj = {};
  for (const [k, v] of cache) if (v > 0) obj[k] = v;
  salvarMundo(CHAVE_ESTOQUE, obj);
  sujo = false;
}

/** @param {string} id @returns {number} */
function estoque(id) {
  if (POR_ID.get(id)?.infinito) return Infinity;
  return carregar().get(id) ?? 0;
}

/** @param {string} id @param {number} delta @param {boolean} [gravar]  false: quem chama grava depois (venda em lote) */
function alterarEstoque(id, delta, gravar = true) {
  if (POR_ID.get(id)?.infinito) return;
  const m = carregar();
  const atual = m.get(id) ?? 0;
  m.set(id, Math.max(0, atual + delta));
  sujo = true;
  if (gravar) salvar();
}

// ───────────────────────────── teto diário de venda por pessoa ─────────────────────────────

const CHAVE_VENDAS = "vulpus:loja:vendas";

/** @returns {Record<string, { dia: string, v: number }>} */
function lerVendas() {
  const lido = lerMundo(CHAVE_VENDAS, {});
  return lido && typeof lido === "object" && !Array.isArray(lido) ? lido : {};
}

/** Quantas Caudas a pessoa ainda pode ganhar vendendo hoje (Infinity = sem limite). @param {string} id */
function restanteHoje(id) {
  const teto = config().lojaVendaMaxDia;
  if (!(teto > 0)) return Infinity;
  const r = lerVendas()[id];
  const hoje = r && r.dia === diaBrasilia(Date.now()) ? Number(r.v) || 0 : 0;
  return Math.max(0, teto - hoje);
}

/** @param {string} id @param {number} valor Caudas que a pessoa acabou de ganhar vendendo */
function registrarVenda(id, valor) {
  const dia = diaBrasilia(Date.now());
  const todos = lerVendas();
  const antes = todos[id] && todos[id].dia === dia ? Number(todos[id].v) || 0 : 0;
  for (const [k, x] of Object.entries(todos)) if (x.dia !== dia) delete todos[k];
  todos[id] = { dia, v: antes + valor };
  salvarMundo(CHAVE_VENDAS, todos);
}

// ───────────────────────────── ícones por categoria ─────────────────────────────

/** @type {Record<string, string>} */
const ICONE_CAT = {
  blocos: ICONES.catBlocos,
  ferramentas: ICONES.catFerramentas,
  armas: ICONES.catArmas,
  armaduras: ICONES.catArmaduras,
  minerios: ICONES.catMinerios,
  plantacoes: ICONES.catPlantacoes,
  drops: ICONES.catDrops,
  comida: ICONES.catComida,
  pocoes: ICONES.catPocoes,
  outros: ICONES.catOutros,
};

// ───────────────────────────── menu principal ─────────────────────────────

/**
 * @param {Player} player
 * @param {() => any} [voltar]
 */
export async function menuLoja(player, voltar) {
  const aqui = () => menuLoja(player, voltar);
  await new Lista(textos.TITULO)
    .texto(textos.CORPO)
    .botao(textos.BOTAO_COMPRAR, ICONES.comprar, (p) => menuCategorias(p, aqui))
    .botao(textos.BOTAO_VENDER, ICONES.vender, (p) => fluxoVenda(p, aqui))
    .voltar(voltar)
    .abrir(player);
}

// ───────────────────────────── compra ─────────────────────────────

/** @param {Player} player @param {() => any} voltar */
async function menuCategorias(player, voltar) {
  const aqui = () => menuCategorias(player, voltar);
  const lista = new Lista(textos.TITULO_CATEGORIAS).texto(textos.CORPO_CATEGORIAS);
  for (const cat of CATEGORIAS) {
    const nome = textos.NOMES_CAT[cat] ?? cat;
    const total = CATALOGO.filter((i) => i.categoria === cat).reduce((s, i) => s + (i.infinito ? 0 : estoque(i.id)), 0);
    const soVende = CATALOGO.filter((i) => i.categoria === cat).every((i) => i.infinito);
    lista.botao(soVende ? nome : `${nome} §7(${total})`, ICONE_CAT[cat], (p) => menuCategoria(p, cat, aqui));
  }
  lista.voltar(voltar);
  await lista.abrir(player);
}

/** @param {Player} player @param {string} cat @param {() => any} voltar */
async function menuCategoria(player, cat, voltar) {
  const aqui = () => menuCategoria(player, cat, voltar);
  const nome = textos.NOMES_CAT[cat] ?? cat;
  const itens = CATALOGO.filter((i) => i.categoria === cat);
  if (!itens.length) {
    msg(player, textos.NADA_NA_CATEGORIA);
    voltar();
    return;
  }
  const lista = new Lista(textos.TITULO_CAT(nome)).texto(textos.CORPO_CAT(nome));
  for (const item of itens) {
    const est = estoque(item.id);
    lista.botao(textos.BOTAO_ITEM(item.nome, item.compra, est, item.infinito ? -1 : limiteDe(item)), iconeDe(item) ?? ICONE_CAT[item.categoria], (p) => menuQuantidade(p, item, aqui));
  }
  lista.voltar(voltar);
  await lista.abrir(player);
}

/**
 * @param {Player} player
 * @param {import("../textos/loja_catalogo.js").ItemLoja} item
 * @param {() => any} voltar
 */
async function menuQuantidade(player, item, voltar) {
  const est = estoque(item.id);
  if (est <= 0) {
    erro(player, textos.SEM_ESTOQUE);
    voltar();
    return;
  }
  const max = Math.min(Number.isFinite(est) ? est : 64, 64);
  const resp = await perguntar(player, textos.TITULO_QUANTIDADE, [
    { tipo: "numero", rotulo: textos.ROTULO_QUANTIDADE, padrao: 1, min: 1, max },
  ]);
  if (!resp) {
    voltar();
    return;
  }
  const qtd = /** @type {number} */ (resp[0]);
  if (qtd < 1) {
    voltar();
    return;
  }

  const estAtual = estoque(item.id);
  if (estAtual < qtd) {
    if (estAtual <= 0) {
      erro(player, textos.SEM_ESTOQUE);
    } else {
      erro(player, textos.ESTOQUE_INSUFICIENTE(estAtual, qtd));
    }
    voltar();
    return;
  }

  const total = item.compra * qtd;
  const aceito = await confirmar(player, {
    titulo: textos.CONFIRMAR_COMPRA_TITULO,
    texto: textos.CONFIRMAR_COMPRA(item.nome, qtd, total),
  });
  if (!aceito) {
    voltar();
    return;
  }

  if (saldo(player) < total) {
    erro(player, textos.SEM_SALDO);
    voltar();
    return;
  }
  if (estoque(item.id) < qtd) {
    erro(player, textos.SEM_ESTOQUE);
    voltar();
    return;
  }

  adicionarCaudas(player, -total);
  alterarEstoque(item.id, -qtd);

  try {
    const stack = new ItemStack(item.id, qtd);
    const container = player.getComponent("inventory")?.container;
    if (container) {
      const sobra = container.addItem(stack);
      if (sobra) {
        player.dimension.spawnItem(sobra, player.location);
        msg(player, textos.INVENTARIO_CHEIO);
      }
    }
  } catch (e) {
    registrarErro("Loja: entregar item", e);
  }

  ok(player, textos.COMPROU(item.nome, qtd));
  som(player, "random.orb", { volume: 0.7 });
  voltar();
}

// ───────────────────────────── venda ─────────────────────────────

/** @param {Player} player @param {() => any} voltar */
async function fluxoVenda(player, voltar) {
  const container = player.getComponent("inventory")?.container;
  const slot = player.selectedSlotIndex;
  const itemNaMao = container?.getItem(slot);

  if (!itemNaMao) {
    erro(player, textos.MAO_VAZIA);
    voltar();
    return;
  }

  const dado = POR_ID.get(itemNaMao.typeId);
  if (!dado) {
    erro(player, textos.ITEM_SEM_PRECO);
    voltar();
    return;
  }
  if (!compraDoJogador(dado)) {
    erro(player, textos.SO_VENDE);
    voltar();
    return;
  }

  const unitario = dado.venda;
  const teto = restanteHoje(player.id);
  if (teto < unitario) {
    erro(player, textos.TETO_DIA_CHEIO(config().lojaVendaMaxDia));
    voltar();
    return;
  }
  const livre = Math.max(0, limiteDe(dado) - estoque(dado.id));
  if (livre <= 0) {
    erro(player, textos.LOJA_CHEIA(dado.nome, limiteDe(dado)));
    voltar();
    return;
  }
  const porTeto = Number.isFinite(teto) ? Math.floor(teto / unitario) : Infinity;
  const qtd = Math.min(itemNaMao.amount, livre, porTeto);
  const sobra = itemNaMao.amount - qtd;
  const total = unitario * qtd;

  const encantos = itemNaMao.getComponent("enchantable")?.getEnchantments() ?? [];
  const textoExtra = encantos.length ? textos.AVISO_ENCANTADO : "";

  const aceito = await confirmar(player, {
    titulo: textos.TITULO_VENDER,
    texto: textos.CONFIRMAR_VENDA(dado.nome, qtd, unitario, total) + (sobra > 0 ? (porTeto < Math.min(itemNaMao.amount, livre) ? textos.AVISO_TETO_DIA(config().lojaVendaMaxDia, sobra) : textos.AVISO_LIMITE(dado.nome, limiteDe(dado), sobra)) : "") + textoExtra,
  });
  if (!aceito) {
    voltar();
    return;
  }

  const agora = container?.getItem(slot);
  if (!agora || agora.typeId !== itemNaMao.typeId || agora.amount !== itemNaMao.amount) {
    erro(player, "O item na sua mão mudou.");
    voltar();
    return;
  }
  if (estoque(dado.id) + qtd > limiteDe(dado)) {
    erro(player, textos.LOJA_CHEIA(dado.nome, limiteDe(dado)));
    voltar();
    return;
  }

  if (sobra > 0) {
    agora.amount = sobra;
    container.setItem(slot, agora);
  } else container.setItem(slot, undefined);
  adicionarCaudas(player, total);
  registrarVenda(player.id, total);
  alterarEstoque(dado.id, qtd);

  ok(player, textos.VENDEU(dado.nome, qtd, total));
  som(player, "random.orb", { volume: 0.7 });
  voltar();
}

/** Encantado ou com nome: nunca entra na venda em lote (perderia o valor extra). @param {import("@minecraft/server").ItemStack} item */
function ehEspecial(item) {
  return Boolean(item.nameTag) || (item.getComponent("enchantable")?.getEnchantments() ?? []).length > 0;
}

/** Vende o inventário todo (menos encantados e com nome), com uma confirmação só. @param {Player} player */
async function fluxoVendaTudo(player) {
  const container = player.getComponent("inventory")?.container;
  if (!container) return;

  /** @type {{ slot: number, tipo: string, qtd: number, vende: number, dado: import("../textos/loja_catalogo.js").ItemLoja }[]} */
  const pilhas = [];
  /** Quanto ainda cabe no estoque de cada item, descontando o que as pilhas anteriores já vão ocupar. @type {Map<string, number>} */
  const livres = new Map();
  let ignorados = 0;
  let cheios = 0;
  let teto = restanteHoje(player.id);
  let limitadoDia = false;
  for (let slot = 0; slot < container.size; slot++) {
    const item = container.getItem(slot);
    if (!item) continue;
    const dado = POR_ID.get(item.typeId);
    if (!dado || !compraDoJogador(dado)) continue;
    if (ehEspecial(item)) {
      ignorados++;
      continue;
    }
    const livre = livres.get(dado.id) ?? Math.max(0, limiteDe(dado) - estoque(dado.id));
    const porTeto = Number.isFinite(teto) ? Math.floor(teto / dado.venda) : Infinity;
    const vende = Math.min(item.amount, livre, porTeto);
    if (porTeto < Math.min(item.amount, livre)) limitadoDia = true;
    livres.set(dado.id, livre - vende);
    if (vende <= 0) {
      if (livre > 0) continue; // só o teto do dia segurou
      cheios++;
      continue;
    }
    teto -= vende * dado.venda;
    pilhas.push({ slot, tipo: item.typeId, qtd: item.amount, vende, dado });
  }
  if (!pilhas.length) {
    erro(player, limitadoDia ? textos.TETO_DIA_CHEIO(config().lojaVendaMaxDia) : cheios > 0 ? textos.LOJA_CHEIA_TUDO : textos.NADA_PARA_VENDER);
    return;
  }

  const unidades = pilhas.reduce((s, p) => s + p.vende, 0);
  const total = pilhas.reduce((s, p) => s + p.vende * p.dado.venda, 0);
  const excesso = pilhas.reduce((s, p) => s + (p.qtd - p.vende), 0);
  const aceito = await confirmar(player, {
    titulo: textos.TITULO_VENDER_TUDO,
    texto: textos.CONFIRMAR_VENDA_TUDO(pilhas.length, unidades, total, ignorados) + (excesso > 0 || cheios > 0 ? textos.AVISO_LIMITE_TUDO(excesso, cheios) : "") + (limitadoDia ? textos.AVISO_TETO_DIA_TUDO(config().lojaVendaMaxDia) : ""),
  });
  if (!aceito) return;

  for (const p of pilhas) {
    const agora = container.getItem(p.slot);
    if (!agora || agora.typeId !== p.tipo || agora.amount !== p.qtd || ehEspecial(agora)) {
      erro(player, textos.MUDOU_INVENTARIO);
      return;
    }
  }
  for (const p of pilhas) {
    const restante = p.qtd - p.vende;
    if (restante > 0) {
      const atual = container.getItem(p.slot);
      if (atual) {
        atual.amount = restante;
        container.setItem(p.slot, atual);
      }
    } else container.setItem(p.slot, undefined);
    alterarEstoque(p.dado.id, p.vende, false);
  }
  salvar();
  adicionarCaudas(player, total);
  registrarVenda(player.id, total);

  ok(player, textos.VENDEU_TUDO(unidades, total));
  som(player, "random.orb", { volume: 0.7 });
}

/** /vender sem preço (o comando fica no leilao.js, que também aceita o preço do anúncio). @param {Player} player */
export const venderItemDaMao = (player) => fluxoVenda(player, () => {});

registrarComando({ nome: "ultravender", descricao: textos.DESC_ULTRAVENDER }, (p) => fluxoVendaTudo(p));
