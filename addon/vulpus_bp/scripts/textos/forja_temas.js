// @ts-check
// Temas EXTRAS da Forja (só armadura, só visual): o upgrade Nove Caudas (de uma peça Kitsune) e as duas armaduras exclusivas de Booster (de uma
// peça de Netherite). Mesmos números da Netherite, sem custo e sem volta, como a coleção Kitsune.

/** As peças de armadura que têm temas extras. */
export const ARMADURAS = Object.freeze(["helmet", "chestplate", "leggings", "boots"]);

/**
 * @typedef {{ tema: string, nome: string, origem: string, destino: string, booster: boolean, lore: readonly string[] }} TemaExtra
 * origem/destino são prefixos de id (o nome da peça vem depois: helmet, chestplate, leggings, boots).
 * @type {readonly TemaExtra[]}
 */
export const TEMAS_EXTRAS = Object.freeze([
  { tema: "caudas", nome: "Nove Caudas", origem: "vulpus:kitsune_", destino: "vulpus:caudas_", booster: false, lore: ["§7Upgrade visual da coleção Kitsune: nove caudas nas costas.", "§7Só a aparência muda, o poder é o do equipamento original.", "§8Coleção cosmética VULPUS"] },
  { tema: "cristal", nome: "Cristal Booster", origem: "minecraft:netherite_", destino: "vulpus:cristal_", booster: true, lore: ["§7Armadura exclusiva de Booster. Só a aparência muda,", "§7o poder é o do equipamento original.", "§8Coleção cosmética VULPUS"] },
  { tema: "mikudayo", nome: "MikuDayo", origem: "minecraft:netherite_", destino: "vulpus:mikudayo_", booster: true, lore: ["§7Armadura exclusiva de Booster. Só a aparência muda,", "§7o poder é o do equipamento original.", "§8Coleção cosmética VULPUS"] },
]);

export const SO_BOOSTER = "§cEssa armadura é exclusiva de quem impulsiona o servidor do Discord. A troca foi cancelada e nada foi consumido.";
