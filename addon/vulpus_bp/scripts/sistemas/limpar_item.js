// @ts-check
// /vulpus:limparitem <item> [jogador] [confirmar]  (só o Dono): tira TODAS as unidades de um item do inventário, da armadura vestida e da mão esquerda dos jogadores ONLINE
// (todos, ou só o jogador dado). Existe porque o /clear do console do servidor não aceita o nome de alguns itens do addon (ex.: vulpus:dragao_boots).
//  * Sem "confirmar" só CONTA quem tem o item (nada muda). Com "confirmar" tira e avisa quantas unidades saíram de cada pessoa.
//  * Só mexe no item pedido. Não mexe em baús, barris, baú do Fim nem em quem está offline.
//  * Exemplo: /vulpus:limparitem vulpus:dragao_boots   (sem o prefixo, vale minecraft:)
import { EquipmentSlot, world } from "@minecraft/server";
import { registrarComando } from "../core/comandos.js";
import { ehDono } from "../core/dono.js";
import { erro, msg, ok, registrarErro } from "../core/util.js";

/** @typedef {import("@minecraft/server").Player} Player */

const PECAS = [EquipmentSlot.Head, EquipmentSlot.Chest, EquipmentSlot.Legs, EquipmentSlot.Feet, EquipmentSlot.Offhand];

/** "vulpus:dragao_boots" fica como está; "stick" vira "minecraft:stick". @param {string} bruto */
export function idDoItem(bruto) {
  const id = bruto.trim().toLowerCase();
  return id.includes(":") ? id : `minecraft:${id}`;
}

/**
 * Quantas unidades da pessoa são desse item (e, se `tirar`, tira). Conta o inventário (barra incluída), a armadura e a mão esquerda.
 * @param {Player} p @param {string} id @param {boolean} tirar @returns {number}
 */
export function itemDe(p, id, tirar) {
  let total = 0;
  const inv = p.getComponent("minecraft:inventory")?.container;
  if (inv?.isValid) {
    for (let i = 0; i < inv.size; i++) {
      const it = inv.getItem(i);
      if (it?.typeId !== id) continue;
      total += it.amount;
      if (tirar) inv.setItem(i, undefined);
    }
  }
  const eq = p.getComponent("minecraft:equippable");
  if (eq) {
    for (const slot of PECAS) {
      const it = eq.getEquipment(slot);
      if (it?.typeId !== id) continue;
      total += it.amount;
      if (tirar) eq.setEquipment(slot, undefined);
    }
  }
  return total;
}

registrarComando(
  {
    nome: "limparitem",
    descricao: "(Dono) Tira todas as unidades de um item do inventário e da armadura dos jogadores online. Sem 'confirmar', só conta quem tem",
    parametros: [
      { nome: "item", tipo: "texto" },
      { nome: "jogador", tipo: "texto", opcional: true },
      { nome: "confirmar", tipo: "texto", opcional: true },
    ],
  },
  (p, args) => {
    try {
      if (!ehDono(p)) return erro(p, "§cSó o Dono pode usar isto.");
      const id = idDoItem(String(args[0] ?? ""));
      if (id === "minecraft:") return erro(p, "§cDiga o item, por exemplo: /vulpus:limparitem vulpus:dragao_boots");
      const filtro = String(args[1] ?? "").trim().toLowerCase();
      const confirmou = [args[1], args[2]].some((a) => String(a ?? "").toLowerCase() === "confirmar");
      const alvos = world.getAllPlayers().filter((j) => !filtro || filtro === "confirmar" || j.name.toLowerCase() === filtro);
      if (!alvos.length) return erro(p, "§cNão achei esse jogador online.");
      /** @type {[string, number][]} */
      const achados = [];
      for (const j of alvos) {
        const n = itemDe(j, id, confirmou);
        if (n > 0) achados.push([j.name, n]);
      }
      const soma = achados.reduce((s, [, n]) => s + n, 0);
      if (!achados.length) return msg(p, `§7Ninguém online tem §f${id}§7.`);
      const lista = achados.map(([nome, n]) => `§f${nome}§7 (${n})`).join(", ");
      if (!confirmou) {
        msg(p, `§e${achados.length} jogador(es) online com §f${id}§e, ${soma} unidade(s): ${lista}`);
        msg(p, `§7Para tirar de verdade: §f/vulpus:limparitem ${id} confirmar`);
        return;
      }
      console.warn(`[Vulpus] limparitem por ${p.name}: ${id} tirado de ${achados.map(([nome, n]) => `${nome}=${n}`).join(", ")}`);
      ok(p, `§aTirei §f${soma}§a unidade(s) de §f${id}§a de ${achados.length} jogador(es): ${lista}`);
    } catch (e) {
      registrarErro("Limpar item", e);
      erro(p, "§cDeu erro (veja o log do servidor).");
    }
  },
);
