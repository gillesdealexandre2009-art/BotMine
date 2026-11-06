// @ts-check
// LOJA DECORATIVA dos Kitsunes (fica no Cantinho Kitsune): blocos de enfeite feitos pela Vulpus, comprados com Caudas.
// A loja só VENDE (não compra de volta) e os blocos não dão vantagem nenhuma no jogo.
//
// Regra do item: só quem tem o selo Kitsune (ou é da equipe) pode ter um bloco decorativo. Se ele cair nas mãos de outra pessoa
// (presente, troca, baú, chão), o item some do inventário dela, como um /clear, com o aviso "Apenas Kitsunes podem ter esse item".
// Também não dá para vender no leilão (leilao.js), para ninguém perder Caudas comprando algo que vai sumir.
//
// Para testar antes de subir: /vulpus:decordar (dá os blocos) e /vulpus:decorvitrine (monta uma vitrine com todos).
import { BlockPermutation, BlockVolume, EquipmentSlot, ItemStack, Player, system, world } from "@minecraft/server";
import { registrarComando } from "../core/comandos.js";
import { confirmar, Lista, perguntar } from "../core/forms.js";
import { ehStaff } from "../core/permissoes.js";
import { erro, msg, ok, registrarErro, som } from "../core/util.js";
import { adicionarCaudas, saldo } from "./caudas.js";
import { temSelo } from "./kitsune.js";
import { CATALOGO_DECOR } from "../textos/loja_decor_catalogo.js";
import { MOLDURAS } from "../textos/loja_molduras.js";
import { TAG_BOOSTER } from "../config.js";
import { NOME_CONQUISTA } from "../textos/conquistas.js";
import { temConquista } from "./conquistas.js";
import * as textos from "../textos/loja_decor.js";

/** @typedef {import("../textos/loja_decor_catalogo.js").ItemDecor} ItemDecor */

const PREFIXO = "vulpus:decor_";
const IDS = new Set([...CATALOGO_DECOR.map((i) => i.id), ...MOLDURAS.filter((m) => !m.soBooster).map((m) => m.id)]); // a invisível (receita) e a de Booster ficam de fora da regra "só Kitsune"
/** Molduras Kitsune como itens da loja (algumas pedem uma conquista para comprar). */
const ITENS_MOLDURA = MOLDURAS.map((m) => ({ id: m.id, nome: m.nome, preco: m.preco, icone: m.icone, dica: m.dica, luz: 0, conquista: m.conquista, soBooster: m.soBooster }));
const CHAVE_VITRINE = "vulpus:decor:vitrine";
/** De quanto em quanto tempo (ticks) a varredura de segurança confere quem não pode ter o item. */
const PASSO_VARREDURA = 100;
const MAX_COMPRA = 64;

/** É um bloco decorativo da loja? @param {string} typeId */
export const ehItemDecor = (typeId) => IDS.has(typeId);

/** Pode ter/comprar/usar: selo Kitsune ou equipe (a equipe precisa para testar). @param {Player} player */
export const podeTerDecor = (player) => temSelo(player) || ehStaff(player);

// ───────────────────────────── loja ─────────────────────────────

/**
 * @param {Player} player
 * @param {() => any} [voltar]
 */
export async function menuLojaDecor(player, voltar) {
  if (!podeTerDecor(player)) {
    erro(player, textos.SO_KITSUNE);
    await voltar?.();
    return;
  }
  const aqui = () => menuLojaDecor(player, voltar);
  const lista = new Lista(textos.TITULO).texto(textos.CORPO(saldo(player)));
  for (const item of CATALOGO_DECOR) {
    lista.botao(textos.BOTAO_ITEM(item.nome, item.preco), item.icone, (p) => comprar(p, item, aqui));
  }
  lista.cabecalho("§dMolduras Kitsune (bordas nos temas das bandeiras)");
  for (const item of ITENS_MOLDURA) {
    if (item.soBooster && !player.hasTag(TAG_BOOSTER)) continue; // a Moldura Booster só aparece para Booster
    const trancado = item.conquista && !temConquista(player, item.conquista);
    if (trancado) lista.rotulo(`§8✖ ${item.nome}: precisa da conquista ${NOME_CONQUISTA(item.conquista)}`);
    else lista.botao(textos.BOTAO_ITEM(item.nome, item.preco), item.icone, (p) => comprar(p, item, aqui));
  }
  await lista.voltar(voltar).abrir(player);
}

/**
 * @param {Player} player
 * @param {ItemDecor} item
 * @param {() => any} voltar
 */
async function comprar(player, item, voltar) {
  const resp = await perguntar(player, textos.TITULO_QUANTIDADE(item.nome), [
    { tipo: "numero", rotulo: textos.ROTULO_QUANTIDADE, padrao: 1, min: 1, max: MAX_COMPRA },
  ]);
  if (!resp) return voltar();
  const qtd = Math.max(1, Math.min(MAX_COMPRA, Math.floor(Number(resp[0]) || 1)));
  const total = item.preco * qtd;
  const aceito = await confirmar(player, { titulo: textos.CONFIRMAR_TITULO, texto: textos.CONFIRMAR(item.nome, qtd, total) });
  if (!aceito) return voltar();
  // confere de novo na hora de cobrar (o selo pode ter vencido e o saldo mudou enquanto o menu estava aberto)
  if (!podeTerDecor(player)) {
    erro(player, textos.SO_KITSUNE);
    return voltar();
  }
  if (saldo(player) < total) {
    erro(player, textos.SEM_SALDO);
    return voltar();
  }
  if ("soBooster" in item && item.soBooster && !player.hasTag(TAG_BOOSTER)) {
    erro(player, "§cEssa moldura é só para quem impulsiona o servidor.");
    return voltar();
  }
  if ("conquista" in item && item.conquista && !temConquista(player, String(item.conquista))) {
    erro(player, `§cPrecisa da conquista ${NOME_CONQUISTA(String(item.conquista))}§c para comprar.`);
    return voltar();
  }
  adicionarCaudas(player, -total);
  entregar(player, item.id, qtd);
  ok(player, textos.COMPROU(item.nome, qtd));
  som(player, "random.orb", { volume: 0.7 });
  return voltar();
}

/**
 * Coloca o item no inventário; o que não couber cai no chão perto da pessoa.
 * @param {Player} player @param {string} id @param {number} qtd
 */
function entregar(player, id, qtd) {
  try {
    const container = player.getComponent("inventory")?.container;
    if (!container) return;
    let falta = qtd;
    let cheio = false;
    while (falta > 0) {
      const lote = Math.min(64, falta);
      const sobra = container.addItem(new ItemStack(id, lote));
      if (sobra) {
        player.dimension.spawnItem(sobra, player.location);
        cheio = true;
      }
      falta -= lote;
    }
    if (cheio) msg(player, textos.INVENTARIO_CHEIO);
  } catch (e) {
    registrarErro("Loja decorativa: entregar item", e);
  }
}

// ───────────────────────────── só Kitsune pode ter ─────────────────────────────

/**
 * Tira do inventário de quem não pode todo bloco decorativo (como um /clear) e avisa.
 * @param {Player} player
 * @returns {number} quantos itens sumiram
 */
export function limparDeQuemNaoPode(player) {
  if (podeTerDecor(player)) return 0;
  let n = 0;
  try {
    const container = player.getComponent("inventory")?.container;
    if (container) {
      for (let i = 0; i < container.size; i++) {
        const it = container.getItem(i);
        if (it && ehItemDecor(it.typeId)) {
          n += it.amount;
          container.setItem(i, undefined);
        }
      }
    }
    const equip = player.getComponent("equippable");
    const mao = equip?.getEquipment(EquipmentSlot.Offhand);
    if (equip && mao && ehItemDecor(mao.typeId)) {
      n += mao.amount;
      equip.setEquipment(EquipmentSlot.Offhand, undefined);
    }
  } catch (e) {
    registrarErro("Loja decorativa: limpar item de quem não pode", e);
  }
  if (n > 0) {
    erro(player, textos.APENAS_KITSUNE);
    som(player, "random.break", { volume: 0.8 });
  }
  return n;
}

// o item acabou de entrar no inventário de alguém (compra, troca, baú, chão...)
world.afterEvents.playerInventoryItemChange.subscribe(({ player, itemStack }) => {
  if (itemStack && ehItemDecor(itemStack.typeId)) limparDeQuemNaoPode(player);
});

// nem chega a pegar do chão quem não pode (o aviso vem pela própria limpeza, se algo escapar)
world.beforeEvents.entityItemPickup.subscribe((ev) => {
  try {
    if (!(ev.entity instanceof Player)) return;
    const stack = ev.item.getComponent("item")?.itemStack;
    if (stack && ehItemDecor(stack.typeId) && !podeTerDecor(ev.entity)) ev.cancel = true;
  } catch {
    /* entidade já removida: nada a fazer */
  }
});

// rede de segurança: pega o que escapar dos eventos (ex.: selo que venceu com o item já no inventário)
system.runInterval(() => {
  for (const player of world.getAllPlayers()) limparDeQuemNaoPode(player);
}, PASSO_VARREDURA);

// ───────────────────────────── comandos da equipe (teste) ─────────────────────────────

/** Tira acento e põe em minúsculas. @param {string} s */
const simples = (s) => s.normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase();

registrarComando(
  {
    nome: "decordar",
    descricao: textos.DESC_DAR,
    staff: true,
    parametros: [
      { nome: "bloco", tipo: "texto", opcional: true },
      { nome: "quantidade", tipo: "inteiro", opcional: true },
    ],
  },
  (p, [busca, qtd]) => {
    const q = simples(String(busca ?? "todos").trim());
    const lote = Math.max(1, Math.min(64, Number(qtd) || 1));
    const achados = q === "" || q === "todos" ? [...CATALOGO_DECOR] : CATALOGO_DECOR.filter((i) => simples(i.nome).includes(q) || i.id.includes(q));
    if (!achados.length) {
      erro(p, textos.DAR_NAO_ACHEI(CATALOGO_DECOR.map((i) => i.nome)));
      return;
    }
    for (const item of achados) entregar(p, item.id, lote);
    ok(p, textos.DAR_OK(achados.length));
  },
);

/** @typedef {{ dim: string, x0: number, x1: number, z0: number, z1: number, y: number }} Vitrine */
const COLUNAS = 6;
const PASSO = 4;

registrarComando(
  { nome: "decorvitrine", descricao: textos.DESC_VITRINE, staff: true, parametros: [{ nome: "acao", tipo: "texto", opcional: true }] },
  async (p, [acao]) => {
    const quer = simples(String(acao ?? "").trim());
    if (quer === "limpar" || quer === "remover") return limparVitrine(p);
    const linhas = Math.ceil(CATALOGO_DECOR.length / COLUNAS);
    const larg = COLUNAS * PASSO + 1;
    const prof = linhas * PASSO + 1;
    const aceito = await confirmar(p, { titulo: textos.VITRINE_CONFIRMAR_TITULO, texto: textos.VITRINE_CONFIRMAR(larg, prof) });
    if (!aceito) return;
    montarVitrine(p, linhas);
  },
);

/** @param {Player} p @param {number} linhas */
function montarVitrine(p, linhas) {
  const dim = p.dimension;
  const px = Math.floor(p.location.x);
  const pz = Math.floor(p.location.z);
  const y = Math.floor(p.location.y);
  const x0 = px - (COLUNAS * PASSO) / 2;
  const x1 = x0 + COLUNAS * PASSO;
  const z1 = pz - 1;
  const z0 = z1 - linhas * PASSO;
  try {
    dim.fillBlocks(new BlockVolume({ x: x0, y, z: z0 }, { x: x1, y: y + 9, z: z1 }), "minecraft:air");
    dim.fillBlocks(new BlockVolume({ x: x0, y: y - 1, z: z0 }, { x: x1, y: y - 1, z: z1 }), "minecraft:smooth_quartz");
    // faixa de pedra clara em volta, só para a vitrine ter borda
    dim.fillBlocks(new BlockVolume({ x: x0, y: y - 1, z: z0 }, { x: x1, y: y - 1, z: z0 }), "minecraft:polished_andesite");
    dim.fillBlocks(new BlockVolume({ x: x0, y: y - 1, z: z1 }, { x: x1, y: y - 1, z: z1 }), "minecraft:polished_andesite");
  } catch (e) {
    registrarErro("Loja decorativa: montar vitrine", e);
    erro(p, "§cA área não está carregada. Chegue mais perto e tente de novo.");
    return;
  }
  let n = 0;
  CATALOGO_DECOR.forEach((item, i) => {
    const col = i % COLUNAS;
    const lin = Math.floor(i / COLUNAS);
    const x = x0 + 2 + col * PASSO;
    const z = z1 - 2 - lin * PASSO;
    try {
      // de frente para quem olha do sul: a frente do modelo é o norte, então o estado "south" gira o bloco 180°
      dim.getBlock({ x, y, z })?.setPermutation(BlockPermutation.resolve(item.id, { "minecraft:cardinal_direction": "south" }));
      n++;
    } catch {
      try {
        dim.setBlockType({ x, y, z }, item.id);
        n++;
      } catch (e) {
        registrarErro(`Loja decorativa: colocar ${item.id}`, e);
      }
    }
    try {
      const placa = dim.getBlock({ x, y, z: z + 1 });
      placa?.setPermutation(BlockPermutation.resolve("minecraft:standing_sign", { ground_sign_direction: 0 }));
      placa?.getComponent("minecraft:sign")?.setText(`§l${item.nome}\n§6${item.preco} Caudas`);
    } catch {
      /* sem placa: o nome aparece na lista da loja */
    }
  });
  /** @type {Vitrine} */
  const info = { dim: dim.id, x0, x1, z0, z1, y };
  world.setDynamicProperty(CHAVE_VITRINE, JSON.stringify(info));
  ok(p, textos.VITRINE_OK(n));
}

/** @param {Player} p */
function limparVitrine(p) {
  const bruto = world.getDynamicProperty(CHAVE_VITRINE);
  if (typeof bruto !== "string") {
    msg(p, textos.VITRINE_NENHUMA);
    return;
  }
  try {
    /** @type {Vitrine} */
    const v = JSON.parse(bruto);
    const dim = world.getDimension(v.dim);
    dim.fillBlocks(new BlockVolume({ x: v.x0, y: v.y, z: v.z0 }, { x: v.x1, y: v.y + 9, z: v.z1 }), "minecraft:air");
    dim.fillBlocks(new BlockVolume({ x: v.x0, y: v.y - 1, z: v.z0 }, { x: v.x1, y: v.y - 1, z: v.z1 }), "minecraft:grass_block");
    world.setDynamicProperty(CHAVE_VITRINE, undefined);
    ok(p, textos.VITRINE_LIMPA);
  } catch (e) {
    registrarErro("Loja decorativa: limpar vitrine", e);
    erro(p, "§cNão consegui remover (a área pode estar descarregada). Chegue perto e tente de novo.");
  }
}
