// @ts-check
// Temas EXTRAS da Forja (armadura e ferramentas, só visual): o upgrade Nove Caudas (de uma peça Kitsune) e as duas armaduras exclusivas de Booster (de uma
// peça de Netherite). Mesmos números da Netherite, sem custo e sem volta, como a coleção Kitsune.

/** As peças de armadura que têm temas extras. */
export const ARMADURAS = Object.freeze(["helmet", "chestplate", "leggings", "boots"]);
/** Armaduras e ferramentas: todas as peças que têm temas extras (as ferramentas ganham modelo 3D na mão). */
export const PECAS_TEMA = Object.freeze([...ARMADURAS, "sword", "axe", "pickaxe", "shovel", "hoe", "spear", "trident"]);

/** O item de origem de cada peça: a Netherite da peça, ou o tridente do jogo (não existe tridente de Netherite). @param {string} peca */
export const origemNetherite = (peca) => (peca === "trident" ? "minecraft:trident" : `minecraft:netherite_${peca}`);

/**
 * @typedef {{ tema: string, nome: string, origem: string, destino: string, booster: boolean, lore: readonly string[] }} TemaExtra
 * origem/destino são prefixos de id (o nome da peça vem depois: helmet, chestplate, leggings, boots).
 * @type {readonly TemaExtra[]}
 */
export const TEMAS_EXTRAS = Object.freeze([
  { tema: "caudas", nome: "Nove Caudas", origem: "vulpus:kitsune_", destino: "vulpus:caudas_", booster: false, lore: ["§7Upgrade visual da coleção Kitsune: nove caudas nas costas.", "§7Só a aparência muda, o poder é o do equipamento original.", "§8Coleção cosmética VULPUS"] },
  { tema: "cristal", nome: "Cristal Booster", origem: "minecraft:netherite_", destino: "vulpus:cristal_", booster: true, lore: ["§7Armadura exclusiva de Booster. Só a aparência muda,", "§7o poder é o do equipamento original.", "§8Coleção cosmética VULPUS"] },
  { tema: "bocchi", nome: "Bocchi", origem: "minecraft:netherite_", destino: "vulpus:bocchi_", booster: true, lore: ["§7Armadura exclusiva de Booster, sugestão do TrsKev. Só a aparência muda,", "§7o poder é o do equipamento original.", "§8Coleção cosmética VULPUS"] },
  { tema: "cavaleiro", nome: "Cavaleiro KNT", origem: "minecraft:netherite_", destino: "vulpus:cavaleiro_", booster: true, lore: ["§7Armadura exclusiva de Booster, dos Cavaleiros KNT. Só a aparência muda,", "§7o poder é o do equipamento original.", "§8Coleção cosmética VULPUS"] },
  { tema: "mikudayo", nome: "MikuDayo", origem: "minecraft:netherite_", destino: "vulpus:mikudayo_", booster: true, lore: ["§7Armadura exclusiva de Booster. Só a aparência muda,", "§7o poder é o do equipamento original.", "§8Coleção cosmética VULPUS"] },
]);

export const SO_BOOSTER = "§cEssa armadura é exclusiva de quem impulsiona o servidor do Discord. A troca foi cancelada e nada foi consumido.";

export const BOTAO_ARMADURAS_KITSUNE = "Armaduras e armas Kitsune\n§7Kitsune e Nove Caudas";
export const BOTAO_ARMADURAS_BOOSTER = "Armaduras e armas Booster\n§7Cristal, MikuDayo, Bocchi e Cavaleiro KNT";
export const TITULO_ARMADURAS_KITSUNE = "Armaduras Kitsune";
export const TITULO_ARMADURAS_BOOSTER = "Armaduras Booster";
export const INFO_ARMADURAS_KITSUNE =
  "§7Armaduras e armas (espada, machado, picareta, pá, enxada, lança e tridente arremessável) só visuais, com os mesmos números da Netherite.\n\n§c• Kitsune§7: samurai-raposa, preta e vermelha.\n§6• Nove Caudas§7: o upgrade, branca e dourada, com nove caudas nas costas.\n\n§7Como conseguir: leve uma peça de §fNetherite§7 (ou um §ftridente§7) à §fForja Kitsune§7 do spawn e escolha Kitsune. Depois, na mesma forja, uma peça Kitsune pode virar Nove Caudas. Durabilidade e encantamentos são mantidos; não tem volta.\n\n§cExige o selo Kitsune§7: quem não tem (ou perde o selo) vê a peça voltar a ser Netherite.";
export const INFO_ARMADURAS_BOOSTER =
  "§7Armaduras e armas (espada, machado, picareta, pá, enxada, lança e tridente arremessável) só visuais, exclusivas de quem impulsiona o servidor, com os mesmos números da Netherite.\n\n§d• Cristal Booster§7: coroa, ombreiras e gema de cristal.\n§b• MikuDayo§7: fones, tranças azul-turquesa, gravata e saia.\n§d• Bocchi§7 (sugestão do TrsKev): cabelo rosa com presilhas, jaqueta esportiva e alça de guitarra.\n§6• Cavaleiro KNT§7: armadura de cavaleiro azul-marinho e dourada, com tabardo do sol dos Cavaleiros KNT.\n\n§7Como conseguir: leve uma peça de §fNetherite§7 (ou um §ftridente§7) à §fForja Kitsune§7 do spawn e escolha a armadura Booster. Durabilidade e encantamentos são mantidos; não tem volta.";
