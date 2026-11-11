// @ts-check
// Kits de apresentação (/vulpus:kit kitsune|booster): só o dono. Entrega, direto no inventário (o que não couber cai no chão), as plataformas
// de apresentação e as peças para montar uma vitrine do selo Kitsune ou do Booster no spawn. Tudo é decoração: nada disso dá vantagem.
import { ItemStack } from "@minecraft/server";
import { registrarComando } from "../core/comandos.js";
import { Lista } from "../core/forms.js";
import { colocarVitrine, removerVitrine, TIPOS as VITRINES } from "./vitrines.js";
import { ehDono } from "../core/dono.js";
import { erro, msg, registrarErro } from "../core/util.js";

/** @typedef {import("@minecraft/server").Player} Player */

/** @type {Readonly<Record<string, { nome: string, itens: readonly (readonly [string, number])[] }>>} */
const KITS = Object.freeze({
  kitsune: {
    nome: "§6Kit de Apresentação Kitsune",
    itens: [
      ["vulpus:plataforma_kitsune", 32],
      ["vulpus:decor_estatua_raposa", 2],
      ["vulpus:decor_torii_mini", 2],
      ["vulpus:decor_pagode_mini", 1],
      ["vulpus:decor_toro_pedra", 4],
      ["vulpus:decor_lanterna_papel", 6],
      ["vulpus:decor_candeeiro_raposa", 2],
      ["vulpus:decor_pelucia_kitsune", 2],
      ["vulpus:decor_shimenawa", 2],
      ["vulpus:decor_bonsai_sakura", 2],
      ["vulpus:moldura_caudas", 2],
      ["vulpus:moldura_sakura", 2],
      ["vulpus:moldura_lunar", 2],
    ],
  },
  booster: {
    nome: "§dKit de Apresentação Booster",
    itens: [
      ["vulpus:plataforma_booster", 32],
      ["vulpus:moldura_booster", 6],
      ["vulpus:decor_cristal_lua", 4],
      ["vulpus:decor_luminaria_lua", 4],
      ["vulpus:decor_espelho_lunar", 2],
      ["vulpus:decor_almofada_rosa", 4],
      ["vulpus:decor_almofada_lilas", 4],
      ["vulpus:decor_vaso_flores", 4],
      ["vulpus:decor_lampiao_sakura", 4],
      ["vulpus:decor_pelucia_kitsune", 2],
    ],
  },
});

/**
 * Entrega o kit.
 * @param {Player} player
 * @param {string} qual
 */
function entregar(player, qual) {
  const kit = KITS[qual.toLowerCase()];
  if (!kit) {
    erro(player, `Kits: ${Object.keys(KITS).join(", ")}. Use /vulpus:kit <nome>.`);
    return;
  }
  const inv = player.getComponent("minecraft:inventory")?.container;
  if (!inv) return;
  let fora = 0;
  for (const [id, quantidade] of kit.itens) {
    try {
      let resta = quantidade;
      while (resta > 0) {
        const n = Math.min(resta, 64);
        resta -= n;
        const sobra = inv.addItem(new ItemStack(id, n));
        if (sobra) {
          player.dimension.spawnItem(sobra, player.location);
          fora += sobra.amount;
        }
      }
    } catch (e) {
      registrarErro(`Kit ${qual}: ${id}`, e);
    }
  }
  msg(player, `${kit.nome}§r§7 entregue.${fora ? ` ${fora} peça(s) caíram no chão (inventário cheio).` : ""}`);
}

/**
 * Painel dos kits (no Painel de Dono).
 * @param {Player} player
 * @param {() => any} [voltar]
 */
export async function menuKits(player, voltar) {
  if (!ehDono(player)) {
    erro(player, "Só o dono usa isso.");
    return voltar?.();
  }
  const lista = new Lista("Kits de apresentação").texto("§7Plataformas e peças para montar as vitrines Kitsune e Booster no spawn. Vai direto para o seu inventário (o que não couber cai no chão).");
  for (const [id, kit] of Object.entries(KITS)) {
    lista.botao(`${kit.nome}\n§7${kit.itens.length} tipos de peça`, "textures/ui/plus", async (p) => {
      entregar(p, id);
      await menuKits(p, voltar);
    });
  }
  // Kitsune e Booster são coisas separadas: cada um tem a sua lista de vitrines (bandeira, nomes e armaduras)
  for (const [sufixo, titulo] of [["_kitsune", "Vitrines Kitsune (bandeira, nomes e armaduras)"], ["_booster", "Vitrines Booster (bandeira, nomes e armaduras)"]]) {
    lista.cabecalho(titulo);
    for (const [id, nome] of Object.entries(VITRINES).filter(([chave]) => chave.endsWith(sufixo))) {
      lista.botao("Colocar aqui: " + nome, "textures/ui/plus", async (p) => {
        colocarVitrine(p, id);
        await menuKits(p, voltar);
      });
    }
  }
  lista.botao("Remover a vitrine mais próxima", "textures/ui/cancel", async (p) => {
    removerVitrine(p);
    await menuKits(p, voltar);
  });
  await lista.voltar(voltar).abrir(player);
}

registrarComando(
  { nome: "kit", descricao: "Entrega um kit de apresentação (kitsune ou booster) para montar vitrines (só o dono)", parametros: [{ nome: "kit", tipo: "texto" }] },
  (p, [qual]) => {
    if (!ehDono(p)) {
      erro(p, "Só o dono usa esse comando.");
      return;
    }
    entregar(p, String(qual ?? ""));
  },
);
