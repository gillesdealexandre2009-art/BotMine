// @ts-check
// Ver inventário (staff): formatação PURA das linhas. Só leitura: nada aqui pega, move ou apaga item de ninguém.

/** "minecraft:diamond_sword" → "Diamond Sword". @param {string} typeId */
export function nomeBonito(typeId) {
  const base = String(typeId).replace(/^[a-z0-9_.-]+:/, "").replace(/_/g, " ").trim();
  return base.replace(/\b[a-z]/g, (c) => c.toUpperCase()) || String(typeId);
}

/**
 * Uma linha do inventário. extra: { nome, encantos, durabilidadePct }.
 * @param {string} rotulo  "Slot 3", "Cabeça"...
 * @param {{ typeId: string, amount: number, nome?: string, encantos?: number, durabilidadePct?: number } | null} item
 */
export function linha(rotulo, item) {
  if (!item) return `§8${rotulo}: (vazio)`;
  const nome = item.nome ? `§f${item.nome.replace(/§./g, "")} §8(${nomeBonito(item.typeId)})` : `§f${nomeBonito(item.typeId)}`;
  const qtd = item.amount > 1 ? ` §7x${item.amount}` : "";
  const enc = item.encantos ? ` §d✦${item.encantos}` : "";
  const dur = typeof item.durabilidadePct === "number" ? ` §${item.durabilidadePct <= 20 ? "c" : item.durabilidadePct <= 60 ? "e" : "a"}${item.durabilidadePct}%` : "";
  return `§7${rotulo}: ${nome}${qtd}${enc}${dur}`;
}

/**
 * Texto completo: equipamento, mão de trás, barra de atalhos e mochila. Slots vazios da mochila ficam de fora (só a contagem).
 * @param {{ equip: { rotulo: string, item: any }[], hotbar: any[], mochila: any[] }} inv
 */
export function texto(inv) {
  const linhas = ["§l§eEquipamento"];
  for (const e of inv.equip) linhas.push(linha(e.rotulo, e.item));
  linhas.push("", "§l§eBarra de atalhos");
  inv.hotbar.forEach((it, i) => linhas.push(linha(`${i + 1}`, it)));
  const cheios = inv.mochila.map((it, i) => ({ it, i })).filter((x) => x.it);
  linhas.push("", `§l§eMochila §r§7(${cheios.length} de ${inv.mochila.length} slots)`);
  if (cheios.length === 0) linhas.push("§8(vazia)");
  for (const { it, i } of cheios) linhas.push(linha(`${i + 1}`, it));
  return linhas.join("\n");
}
