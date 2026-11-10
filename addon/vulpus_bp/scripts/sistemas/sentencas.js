// @ts-check
// Sentenças da corte que dependem do jogo: confisco de itens, limpeza de inventário e prisão.
// O bot (Discord) decide e guarda a fila; aqui só APLICAMOS e devolvemos o que REALMENTE foi feito. Nada é decidido por conta própria.
//
// Ponte (rotas do bot):  GET /mc/acoes  →  {ok, acoes:[{id, tipo, alvo_nome, dados}]}   (pendentes, até 20)
//                        POST /mc/acoes/resultado  {id, estado:"aplicada"|"falhou", resultado:{texto, itens:[{id, qtd}]}}
// Regras:
//  • O alvo precisa estar ONLINE; offline, a ação fica pendente e a próxima volta (a cada ~20 s) tenta de novo.
//  • Nunca aplica o mesmo id duas vezes: os ids aplicados (últimos 200) e os resultados mais recentes ficam no mundo. Se o POST do resultado
//    falhar, a próxima volta só REENVIA o resultado guardado.
//  • LIMITE DA API: o baú do End não é acessível por script. "limpeza_completa" limpa inventário, armadura e mão secundária e AVISA no resultado
//    que o baú do End precisa ser tratado à mão pela staff.
import { EquipmentSlot, system } from "@minecraft/server";
import { lerMundo, salvarMundo } from "../core/db.js";
import { online, porNome } from "../core/jogadores.js";
import { chamar, ponteViva } from "../core/ponte_cliente.js";
import { MAX_ACOES_POR_VEZ, MAX_IDS_LEMBRADOS, MAX_RESULTADOS_GUARDADOS, lembrar, montarResultado, planejarRemocao, somarPorId, textoLimpezaCompleta, validarPedidoItens } from "../core/prisao_regras.js";
import { msg, registrarErro } from "../core/util.js";
import * as textos from "../textos/prisao.js";
import { aplicarPrisao, liberar } from "./prisao.js";

/** @typedef {import("@minecraft/server").Player} Player */
/** @typedef {import("../core/prisao_regras.js").PedidoItem} PedidoItem */

const CHAVE_APLICADAS = "vulpus:acoes_aplicadas";
const PASSO_TICKS = 400;
const LIMITE_RESULTADO_GUARDADO = 1500;
/** Mão secundária e armadura (a mão principal já está no inventário). */
const SLOTS_EQUIPAMENTO = /** @type {const} */ ([
  ["Head", EquipmentSlot.Head],
  ["Chest", EquipmentSlot.Chest],
  ["Legs", EquipmentSlot.Legs],
  ["Feet", EquipmentSlot.Feet],
  ["Offhand", EquipmentSlot.Offhand],
]);

/** @returns {{ ids: { id: number }[], res: { id: number, corpo: any }[] }} */
function lerAplicadas() {
  const bruto = lerMundo(CHAVE_APLICADAS);
  const ids = Array.isArray(bruto?.ids) ? bruto.ids.filter((/** @type {any} */ i) => i && Number.isInteger(i.id)) : [];
  const res = Array.isArray(bruto?.res) ? bruto.res.filter((/** @type {any} */ r) => r && Number.isInteger(r.id) && r.corpo) : [];
  return { ids, res };
}

/**
 * @param {number} id
 * @param {any} corpo  resultado montado
 */
function guardarAplicada(id, corpo) {
  const atual = lerAplicadas();
  const compacto = montarResultado(id, corpo.estado, corpo.resultado.texto, corpo.resultado.itens, LIMITE_RESULTADO_GUARDADO);
  salvarMundo(CHAVE_APLICADAS, {
    ids: lembrar(atual.ids, { id }, MAX_IDS_LEMBRADOS),
    res: lembrar(atual.res, { id, corpo: compacto }, MAX_RESULTADOS_GUARDADOS),
  });
}

/**
 * Pilhas do jogador: inventário e equipamento, com um rótulo de slot para voltar a achar cada uma.
 * @param {Player} p
 * @returns {{ slot: string, id: string, qtd: number }[]}
 */
function pilhasDe(p) {
  /** @type {{ slot: string, id: string, qtd: number }[]} */
  const pilhas = [];
  const inv = p.getComponent("minecraft:inventory")?.container;
  if (inv) {
    for (let i = 0; i < inv.size; i++) {
      const item = inv.getItem(i);
      if (item) pilhas.push({ slot: `i:${i}`, id: item.typeId, qtd: item.amount });
    }
  }
  const equip = p.getComponent("minecraft:equippable");
  if (equip) {
    for (const [nome, slot] of SLOTS_EQUIPAMENTO) {
      const item = equip.getEquipment(slot);
      if (item) pilhas.push({ slot: `e:${nome}`, id: item.typeId, qtd: item.amount });
    }
  }
  return pilhas;
}

/**
 * Deixa `restante` no slot (0 = esvazia). Confere o id antes de mexer (o jogador pode ter mexido no inventário no meio).
 * @param {Player} p
 * @param {string} slot
 * @param {string} id
 * @param {number} tirar
 * @returns {number} quanto saiu de verdade
 */
function tirarDoSlot(p, slot, id, tirar) {
  const [tipo, ref] = slot.split(":");
  if (tipo === "i") {
    const inv = p.getComponent("minecraft:inventory")?.container;
    const item = inv?.getItem(Number(ref));
    if (!inv || !item || item.typeId !== id) return 0;
    const real = Math.min(tirar, item.amount);
    if (real >= item.amount) inv.setItem(Number(ref), undefined);
    else {
      item.amount -= real;
      inv.setItem(Number(ref), item);
    }
    return real;
  }
  const equip = p.getComponent("minecraft:equippable");
  const par = SLOTS_EQUIPAMENTO.find(([nome]) => nome === ref);
  const item = par ? equip?.getEquipment(par[1]) : undefined;
  if (!equip || !par || !item || item.typeId !== id) return 0;
  const real = Math.min(tirar, item.amount);
  if (real >= item.amount) equip.setEquipment(par[1], undefined);
  else {
    item.amount -= real;
    equip.setEquipment(par[1], item);
  }
  return real;
}

/**
 * Confisco seletivo: tira só o que foi pedido.
 * @param {Player} p
 * @param {PedidoItem[]} pedidos
 * @returns {{ estado: "aplicada" | "falhou", texto: string, itens: PedidoItem[] }}
 */
function confiscar(p, pedidos) {
  if (pedidos.length === 0) return { estado: "falhou", texto: "Lista de itens vazia ou inválida.", itens: [] };
  const plano = planejarRemocao(pilhasDe(p), pedidos);
  /** @type {PedidoItem[]} */
  const feitos = [];
  for (const r of plano.remocoes) {
    const saiu = tirarDoSlot(p, r.slot, r.id, r.tirar);
    if (saiu > 0) feitos.push({ id: r.id, qtd: saiu });
  }
  const itens = somarPorId(feitos);
  const total = itens.reduce((s, i) => s + i.qtd, 0);
  if (total === 0) return { estado: "falhou", texto: textos.ACAO_SEM_ITENS, itens: [] };
  msg(p, textos.AVISO_CONFISCO);
  return { estado: "aplicada", texto: textos.ACAO_CONFISCO(total), itens };
}

/**
 * Limpa inventário, armadura e mão secundária.
 * @param {Player} p
 * @param {boolean} completa  só muda o texto do resultado (o baú do End não é acessível)
 * @returns {{ estado: "aplicada" | "falhou", texto: string, itens: PedidoItem[] }}
 */
function limpar(p, completa) {
  /** @type {PedidoItem[]} */
  const feitos = [];
  for (const pilha of pilhasDe(p)) {
    const saiu = tirarDoSlot(p, pilha.slot, pilha.id, pilha.qtd);
    if (saiu > 0) feitos.push({ id: pilha.id, qtd: saiu });
  }
  const itens = somarPorId(feitos);
  const total = itens.reduce((s, i) => s + i.qtd, 0);
  msg(p, textos.AVISO_LIMPEZA);
  return { estado: "aplicada", texto: completa ? textoLimpezaCompleta(itens) : textos.ACAO_LIMPEZA(total), itens };
}

/**
 * Aplica uma ação no jogador online.
 * @param {{ id: number, tipo: string, dados: any }} acao
 * @param {Player} alvo
 * @returns {{ estado: "aplicada" | "falhou", texto: string, itens: PedidoItem[] }}
 */
function aplicar(acao, alvo) {
  switch (acao.tipo) {
    case "confisco":
      return confiscar(alvo, validarPedidoItens(acao.dados?.itens));
    case "limpeza_inventario":
      return limpar(alvo, false);
    case "limpeza_completa":
      return limpar(alvo, true);
    case "prisao": {
      const r = aplicarPrisao(alvo, acao.dados?.duracao_s, String(acao.dados?.motivo ?? ""));
      return { estado: r.ok ? "aplicada" : "falhou", texto: r.texto, itens: [] };
    }
    case "liberar_prisao":
      return { estado: "aplicada", texto: liberar(alvo, true) ? textos.ACAO_SOLTO : textos.ACAO_NAO_PRESO, itens: [] };
    default:
      return { estado: "falhou", texto: textos.ACAO_TIPO_DESCONHECIDO, itens: [] };
  }
}

/** @param {any} corpo */
async function enviarResultado(corpo) {
  const r = await chamar("POST", "/mc/acoes/resultado", corpo);
  return r.status === 200;
}

let ocupado = false;

async function passo() {
  if (ocupado || !ponteViva() || online().length === 0) return;
  ocupado = true;
  try {
    const r = await chamar("GET", "/mc/acoes");
    if (r.status !== 200 || !r.corpo?.ok || !Array.isArray(r.corpo.acoes)) return;
    const lista = r.corpo.acoes.slice(0, MAX_ACOES_POR_VEZ);
    for (const bruta of lista) {
      if (!bruta || !Number.isInteger(bruta.id) || typeof bruta.tipo !== "string") continue;
      const acao = { id: bruta.id, tipo: bruta.tipo, dados: bruta.dados && typeof bruta.dados === "object" ? bruta.dados : {} };
      const aplicadas = lerAplicadas();
      if (aplicadas.ids.some((i) => i.id === acao.id)) {
        // já aplicada: só reenvia o resultado guardado (ou um aviso, se ele foi descartado da lista curta)
        const guardado = aplicadas.res.find((x) => x.id === acao.id)?.corpo ?? montarResultado(acao.id, "aplicada", "Aplicada antes; o resultado detalhado foi descartado.", []);
        await enviarResultado(guardado);
        continue;
      }
      const alvo = typeof bruta.alvo_nome === "string" ? porNome(bruta.alvo_nome) : undefined;
      if (!alvo) continue; // offline: continua pendente
      /** @type {{ estado: "aplicada" | "falhou", texto: string, itens: PedidoItem[] }} */
      let feito;
      try {
        feito = aplicar(acao, alvo);
      } catch (e) {
        registrarErro(`Sentenças: ação ${acao.id} (${acao.tipo})`, e);
        feito = { estado: "falhou", texto: "Erro ao aplicar no jogo; veja o log do servidor.", itens: [] };
      }
      const corpo = montarResultado(acao.id, feito.estado, feito.texto, feito.itens);
      guardarAplicada(acao.id, corpo); // ANTES de enviar: se o envio falhar, nunca aplica de novo
      await enviarResultado(corpo);
    }
  } catch (e) {
    registrarErro("Sentenças: passo", e);
  } finally {
    ocupado = false;
  }
}

system.runInterval(() => void passo(), PASSO_TICKS);

