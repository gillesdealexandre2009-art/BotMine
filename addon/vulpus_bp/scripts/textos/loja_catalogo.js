// @ts-check
// Catálogo da Loja: itens com preço fixo de compra (jogador compra da loja) e venda (loja paga ao jogador).
// Só itens vanilla sem NBT especial.
//
// Regras de economia (confira antes de mexer nos números):
//  1. venda <= ~1/3 da compra: comprar e revender sempre perde Caudas (a Loja é um dreno).
//  2. venda de um item feito de outros <= soma das vendas dos ingredientes: fabricar não dá lucro.
//  3. item que se farma sem fim (pedra, terra, areia, madeira, vidro, lã...) é "infinito": a Loja só VENDE (estoque sem fim) e nunca
//     compra, então não vira fonte de Caudas.
//  4. os demais têm teto de estoque (limite): a Loja só compra até ele e o estoque só abre vaga quando alguém compra.
//  5. cada pessoa vende no máximo `lojaVendaMaxDia` Caudas por dia (config), o que limita o ganho de farm por pessoa.
//  Poção "qualquer" ficou de fora: dava para vender garrafa d'água, que sai de graça do caldeirão.

/**
 * @typedef {object} ItemLoja
 * @property {string} id       typeId do Minecraft
 * @property {string} nome     nome curto em português
 * @property {string} categoria  "blocos"|"minerios"|"ferramentas"|"armas"|"armaduras"|"comida"|"plantacoes"|"drops"|"pocoes"|"outros"
 * @property {number} compra   preço para o jogador comprar 1 unidade
 * @property {number} venda    preço que a loja paga por 1 unidade (0 = a Loja não compra)
 * @property {number} [limite] teto do estoque (só para quem a Loja compra); sem valor vale LIMITE_PADRAO
 * @property {boolean} [infinito]  a Loja só vende e nunca acaba (venda 0)
 * @property {string} [icone]  textura do item nos botões; sem ela vale o ícone da categoria
 */

/**
 * @param {string} id @param {string} nome @param {string} categoria @param {number} compra @param {number} venda
 * @param {{ limite?: number, icone?: string }} [extra]
 * @returns {ItemLoja}
 */
const item = (id, nome, categoria, compra, venda, extra = {}) => ({ id: `minecraft:${id}`, nome, categoria, compra, venda, ...extra });

/**
 * Item que a Loja só vende (estoque sem fim).
 * @param {string} id @param {string} nome @param {string} categoria @param {number} compra @param {string} [icone]
 * @returns {ItemLoja}
 */
const livre = (id, nome, categoria, compra, icone) => ({ id: `minecraft:${id}`, nome, categoria, compra, venda: 0, infinito: true, ...(icone ? { icone } : {}) });

export const LIMITE_PADRAO = 128;

/** @type {readonly ItemLoja[]} */
export const CATALOGO = Object.freeze([
  // ── Blocos: o que se farma sem fim só é vendido
  livre("cobblestone", "Pedregulho", "blocos", 2, "textures/blocks/cobblestone"),
  livre("dirt", "Terra", "blocos", 2, "textures/blocks/dirt"),
  livre("sand", "Areia", "blocos", 3, "textures/blocks/sand"),
  livre("gravel", "Cascalho", "blocos", 3, "textures/blocks/gravel"),
  livre("stone", "Pedra", "blocos", 3, "textures/blocks/stone"),
  livre("stone_bricks", "Tijolos de Pedra", "blocos", 5, "textures/blocks/stonebrick"),
  livre("oak_log", "Tronco de Carvalho", "blocos", 5, "textures/blocks/log_oak"),
  livre("spruce_log", "Tronco de Pinheiro", "blocos", 5, "textures/blocks/log_spruce"),
  livre("birch_log", "Tronco de Bétula", "blocos", 5, "textures/blocks/log_birch"),
  livre("oak_planks", "Tábuas de Carvalho", "blocos", 3, "textures/blocks/planks_oak"),
  livre("glass", "Vidro", "blocos", 6, "textures/blocks/glass"),
  livre("bricks", "Tijolos", "blocos", 10, "textures/blocks/brick"),
  livre("terracotta", "Terracota", "blocos", 6, "textures/blocks/hardened_clay"),
  livre("white_wool", "Lã Branca", "blocos", 6, "textures/blocks/wool_colored_white"),
  item("obsidian", "Obsidiana", "blocos", 40, 6, { limite: 128, icone: "textures/blocks/obsidian" }),
  item("glowstone", "Pedra Luminosa", "blocos", 16, 3, { limite: 192, icone: "textures/blocks/glowstone" }),
  item("quartz_block", "Bloco de Quartzo", "blocos", 20, 4, { limite: 192, icone: "textures/blocks/quartz_block_side" }),

  // ── Minérios e materiais
  item("coal", "Carvão", "minerios", 5, 1, { limite: 640, icone: "textures/items/coal" }),
  item("raw_iron", "Ferro Bruto", "minerios", 10, 1, { limite: 512, icone: "textures/items/raw_iron" }),
  item("iron_ingot", "Barra de Ferro", "minerios", 14, 1, { limite: 512, icone: "textures/items/iron_ingot" }),
  item("raw_gold", "Ouro Bruto", "minerios", 14, 2, { limite: 256, icone: "textures/items/raw_gold" }),
  item("gold_ingot", "Barra de Ouro", "minerios", 24, 2, { limite: 256, icone: "textures/items/gold_ingot" }),
  item("copper_ingot", "Barra de Cobre", "minerios", 8, 1, { limite: 512, icone: "textures/items/copper_ingot" }),
  item("redstone", "Redstone", "minerios", 6, 1, { limite: 512, icone: "textures/items/redstone_dust" }),
  item("lapis_lazuli", "Lápis-Lazúli", "minerios", 8, 1, { limite: 512, icone: "textures/items/dye_powder_blue" }),
  item("quartz", "Quartzo", "minerios", 10, 2, { limite: 256, icone: "textures/items/quartz" }),
  item("amethyst_shard", "Fragmento de Ametista", "minerios", 12, 2, { limite: 256, icone: "textures/items/amethyst_shard" }),
  item("diamond", "Diamante", "minerios", 120, 20, { limite: 150, icone: "textures/items/diamond" }),
  item("emerald", "Esmeralda", "minerios", 80, 12, { limite: 120, icone: "textures/items/emerald" }),
  item("netherite_scrap", "Fragmento de Netherita", "minerios", 400, 50, { limite: 40, icone: "textures/items/netherite_scrap" }),

  // ── Ferramentas (ferro). Venda abaixo do que as barras valem (regra 2)
  item("iron_pickaxe", "Picareta de Ferro", "ferramentas", 45, 3, { limite: 64, icone: "textures/items/iron_pickaxe" }),
  item("iron_axe", "Machado de Ferro", "ferramentas", 45, 3, { limite: 64, icone: "textures/items/iron_axe" }),
  item("iron_shovel", "Pá de Ferro", "ferramentas", 20, 1, { limite: 64, icone: "textures/items/iron_shovel" }),
  item("iron_hoe", "Enxada de Ferro", "ferramentas", 30, 2, { limite: 64, icone: "textures/items/iron_hoe" }),
  item("shears", "Tesoura", "ferramentas", 28, 2, { limite: 64, icone: "textures/items/shears" }),
  item("flint_and_steel", "Isqueiro", "ferramentas", 18, 2, { limite: 64, icone: "textures/items/flint_and_steel" }),
  item("fishing_rod", "Vara de Pesca", "ferramentas", 15, 1, { limite: 64, icone: "textures/items/fishing_rod_uncast" }),
  item("bucket", "Balde", "ferramentas", 42, 3, { limite: 64, icone: "textures/items/bucket_empty" }),

  // ── Armas
  item("iron_sword", "Espada de Ferro", "armas", 30, 2, { limite: 64, icone: "textures/items/iron_sword" }),
  item("bow", "Arco", "armas", 20, 1, { limite: 64, icone: "textures/items/bow_standby" }),
  item("crossbow", "Besta", "armas", 30, 2, { limite: 64, icone: "textures/items/crossbow_standby" }),
  item("shield", "Escudo", "armas", 30, 3, { limite: 64 }),
  livre("arrow", "Flecha", "armas", 3, "textures/items/arrow"),

  // ── Armaduras
  item("iron_helmet", "Capacete de Ferro", "armaduras", 70, 5, { limite: 40, icone: "textures/items/iron_helmet" }),
  item("iron_chestplate", "Peitoral de Ferro", "armaduras", 112, 8, { limite: 40, icone: "textures/items/iron_chestplate" }),
  item("iron_leggings", "Calças de Ferro", "armaduras", 98, 7, { limite: 40, icone: "textures/items/iron_leggings" }),
  item("iron_boots", "Botas de Ferro", "armaduras", 56, 4, { limite: 40, icone: "textures/items/iron_boots" }),

  // ── Comida: farm de carne e de pão é fácil, então a venda é de 1
  item("bread", "Pão", "comida", 6, 1, { limite: 512, icone: "textures/items/bread" }),
  item("cooked_beef", "Bife", "comida", 8, 1, { limite: 512, icone: "textures/items/beef_cooked" }),
  item("cooked_porkchop", "Costeleta Assada", "comida", 8, 1, { limite: 512, icone: "textures/items/porkchop_cooked" }),
  item("cooked_chicken", "Frango Assado", "comida", 6, 1, { limite: 512, icone: "textures/items/chicken_cooked" }),
  item("cooked_salmon", "Salmão Assado", "comida", 7, 1, { limite: 512, icone: "textures/items/fish_salmon_cooked" }),
  item("apple", "Maçã", "comida", 5, 1, { limite: 512, icone: "textures/items/apple" }),
  item("cake", "Bolo", "comida", 20, 2, { limite: 64, icone: "textures/items/cake" }),
  item("golden_apple", "Maçã Dourada", "comida", 150, 10, { limite: 64, icone: "textures/items/apple_golden" }),

  // ── Plantações: as sementes e a farinha de osso só são vendidas; a colheita tem teto
  livre("wheat_seeds", "Sementes de Trigo", "plantacoes", 2, "textures/items/seeds_wheat"),
  livre("oak_sapling", "Muda de Carvalho", "plantacoes", 5, "textures/blocks/sapling_oak"),
  livre("bone_meal", "Farinha de Osso", "plantacoes", 8, "textures/items/dye_powder_white"),
  item("wheat", "Trigo", "plantacoes", 4, 1, { limite: 512, icone: "textures/items/wheat" }),
  item("carrot", "Cenoura", "plantacoes", 4, 1, { limite: 512, icone: "textures/items/carrot" }),
  item("potato", "Batata", "plantacoes", 4, 1, { limite: 512, icone: "textures/items/potato" }),
  item("sugar_cane", "Cana-de-açúcar", "plantacoes", 4, 1, { limite: 512, icone: "textures/items/reeds" }),
  item("melon_slice", "Fatia de Melancia", "plantacoes", 3, 1, { limite: 512, icone: "textures/items/melon" }),
  item("pumpkin", "Abóbora", "plantacoes", 6, 1, { limite: 256 }),

  // ── Drops de monstros: farm de mob rende muito, então a venda é bem baixa e o teto é curto
  item("string", "Linha", "drops", 8, 1, { limite: 256, icone: "textures/items/string" }),
  item("bone", "Osso", "drops", 6, 1, { limite: 256, icone: "textures/items/bone" }),
  item("gunpowder", "Pólvora", "drops", 12, 2, { limite: 256, icone: "textures/items/gunpowder" }),
  item("leather", "Couro", "drops", 10, 1, { limite: 256, icone: "textures/items/leather" }),
  item("feather", "Pena", "drops", 4, 1, { limite: 256, icone: "textures/items/feather" }),
  item("spider_eye", "Olho de Aranha", "drops", 6, 1, { limite: 256, icone: "textures/items/spider_eye" }),
  item("ink_sac", "Bolsa de Tinta", "drops", 6, 1, { limite: 256, icone: "textures/items/dye_powder_black" }),
  item("slime_ball", "Gosma", "drops", 15, 2, { limite: 128, icone: "textures/items/slimeball" }),
  item("ender_pearl", "Pérola do Ender", "drops", 60, 8, { limite: 128, icone: "textures/items/ender_pearl" }),
  item("blaze_rod", "Bastão de Blaze", "drops", 40, 5, { limite: 96, icone: "textures/items/blaze_rod" }),

  // ── Poções
  livre("glass_bottle", "Frasco de Vidro", "pocoes", 3, "textures/items/potion_bottle_empty"),
  item("nether_wart", "Fungo do Nether", "pocoes", 8, 1, { limite: 256, icone: "textures/items/nether_wart" }),
  item("blaze_powder", "Pó de Blaze", "pocoes", 25, 2, { limite: 128, icone: "textures/items/blaze_powder" }),
  item("glowstone_dust", "Pó de Pedra Luminosa", "pocoes", 8, 1, { limite: 256, icone: "textures/items/glowstone_dust" }),
  item("sugar", "Açúcar", "pocoes", 4, 1, { limite: 256, icone: "textures/items/sugar" }),

  // ── Outros: só vendidos
  livre("torch", "Tocha", "outros", 2, "textures/blocks/torch_on"),
  livre("crafting_table", "Mesa de Trabalho", "outros", 6, "textures/blocks/crafting_table_front"),
  livre("chest", "Baú", "outros", 10),
  livre("furnace", "Fornalha", "outros", 12, "textures/blocks/furnace_front_off"),
  livre("lead", "Guia", "outros", 20, "textures/items/lead"),
  livre("name_tag", "Etiqueta", "outros", 120, "textures/items/name_tag"),
  livre("saddle", "Sela", "outros", 120, "textures/items/saddle"),
]);

/** Indexa o catálogo por typeId. @type {ReadonlyMap<string, ItemLoja>} */
export const POR_ID = new Map(CATALOGO.map((i) => [i.id, i]));

/** @type {readonly string[]} */
export const CATEGORIAS = Object.freeze([...new Set(CATALOGO.map((i) => i.categoria))]);

/** Teto de estoque do item (a Loja só compra até ele). @param {ItemLoja} i */
export const limiteDe = (i) => i.limite ?? LIMITE_PADRAO;
/** O ícone do botão: o do item, ou undefined para usar o da categoria. @param {ItemLoja} i */
export const iconeDe = (i) => i.icone;
/** A Loja compra este item do jogador? (item "infinito" só é vendido) @param {ItemLoja} i */
export const compraDoJogador = (i) => !i.infinito && i.venda > 0;
