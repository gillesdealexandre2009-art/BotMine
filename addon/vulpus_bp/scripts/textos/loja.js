// @ts-check
// Textos da Loja (preço fixo, estoque compartilhado).

export const TITULO = "Loja";
export const CORPO = "§7Compre e venda itens do dia a dia por preços fixos.\n§7O estoque é compartilhado — jogadores abastecem a loja!";

export const BOTAO_COMPRAR = "Comprar";
export const BOTAO_VENDER = "Vender item da mão";

// ── Categorias
/** @type {Record<string, string>} */
export const NOMES_CAT = {
  blocos: "Blocos",
  minerios: "Minérios",
  ferramentas: "Ferramentas",
  armas: "Armas",
  armaduras: "Armaduras",
  comida: "Comida",
  plantacoes: "Plantações",
  drops: "Drops de monstros",
  pocoes: "Poções",
  outros: "Outros",
};

// ── Comprar
export const TITULO_CATEGORIAS = "Comprar — Categorias";
export const CORPO_CATEGORIAS = "§7Escolha uma categoria:";

/** @param {string} cat */
export const TITULO_CAT = (cat) => `Comprar — ${cat}`;
/** @param {string} cat */
export const CORPO_CAT = (cat) => `§7Itens disponíveis em §f${cat}§7. O preço é por unidade.`;

/** @param {string} nome @param {number} preco @param {number} estoque @param {number} limite */
export const BOTAO_ITEM = (nome, preco, estoque, limite) => `${nome}\n§6${preco} ★§r  §7${limite < 0 ? "sempre tem" : `×${estoque}§8/${limite}`}`;

export const TITULO_QUANTIDADE = "Quantidade";
export const ROTULO_QUANTIDADE = "Quantas unidades?";

/** @param {string} nome @param {number} qtd @param {number} total */
export const CONFIRMAR_COMPRA_TITULO = "Confirmar compra";
/** @param {string} nome @param {number} qtd @param {number} total */
export const CONFIRMAR_COMPRA = (nome, qtd, total) =>
  `§fComprar §e${qtd}x ${nome}§f por §6${total} Caudas§f?\n\n§7O valor será descontado do seu saldo.`;

/** @param {string} nome @param {number} qtd */
export const COMPROU = (nome, qtd) => `§a✔ §fComprou §e${qtd}x ${nome}§f!`;
export const SEM_ESTOQUE = "Esse item está fora de estoque.";
/** @param {number} tem @param {number} pediu */
export const ESTOQUE_INSUFICIENTE = (tem, pediu) => `Só tem §f${tem}§c em estoque (você pediu ${pediu}).`;
/** @param {string} nome @param {number} limite */
export const LOJA_CHEIA = (nome, limite) => `A Loja já está cheia de ${nome} (limite de ${limite}). Volte quando alguém comprar.`;
export const LOJA_CHEIA_TUDO = "A Loja está cheia de tudo o que você tem. Volte quando alguém comprar.";
/** @param {string} nome @param {number} limite @param {number} sobra */
export const AVISO_LIMITE = (nome, limite, sobra) => `\n\n§e⚠ A Loja só aceita até ${limite} de ${nome}: §f${sobra}§e ficam com você.`;
/** @param {number} excesso @param {number} cheios */
export const AVISO_LIMITE_TUDO = (excesso, cheios) =>
  `\n\n§e⚠ O estoque da Loja tem teto por item: ${excesso > 0 ? `§f${excesso}§e unidades` : ""}${excesso > 0 && cheios > 0 ? " e " : ""}${cheios > 0 ? `§f${cheios}§e pilha(s) inteira(s)` : ""} ficam com você.`;
export const SO_VENDE = "Esse item a Loja só vende, não compra."
export const TETO_DIA_CHEIO = (/** @type {number} */ teto) => `Você já vendeu o máximo de hoje para a Loja (${teto} Caudas). Volte amanhã.`;
export const AVISO_TETO_DIA = (/** @type {number} */ teto, /** @type {number} */ sobra) => `\n\n§e⚠ Limite diário da Loja: ${teto} Caudas por pessoa. §f${sobra}§e unidade(s) ficam com você.`;
/** @param {number} teto */
export const AVISO_TETO_DIA_TUDO = (teto) => `\n\n§e⚠ Limite diário da Loja: ${teto} Caudas por pessoa. O que passar disso fica com você.`;
export const SEM_SALDO = "Você não tem Caudas suficientes.";
export const INVENTARIO_CHEIO = "§eSeu inventário está cheio — os itens caíram no chão.";

// ── Vender
export const TITULO_VENDER = "Vender";
export const MAO_VAZIA = "Segure o item que quer vender na mão.";
export const ITEM_SEM_PRECO = "Esse item não é aceito pela Loja.";

/** @param {string} nome @param {number} qtd @param {number} unitario @param {number} total */
export const CONFIRMAR_VENDA = (nome, qtd, unitario, total) =>
  `§fVender §e${qtd}x ${nome}§f?\n\n§7Preço por unidade: §6${unitario} ★\n§7Total: §6${total} Caudas`;

export const AVISO_ENCANTADO =
  "\n\n§c⚠ Este item está encantado!\n§7Você receberá apenas o preço base, sem valor extra pelos encantamentos. Tem certeza?";

/** @param {string} nome @param {number} qtd @param {number} total */
export const VENDEU = (nome, qtd, total) => `§a✔ §fVendeu §e${qtd}x ${nome}§f por §6${total} Caudas§f!`;

// ── Vender tudo (/ultravender)
export const TITULO_VENDER_TUDO = "Vender inventário";
export const NADA_PARA_VENDER = "Nada no seu inventário é aceito pela Loja (encantados e com nome não entram).";
/** @param {number} pilhas @param {number} unidades @param {number} total @param {number} ignorados */
export const CONFIRMAR_VENDA_TUDO = (pilhas, unidades, total, ignorados) =>
  `§fVender §e${unidades} itens§f (${pilhas} ${pilhas === 1 ? "pilha" : "pilhas"}) por §6${total} Caudas§f?` +
  (ignorados > 0
    ? `\n\n§7${ignorados} ${ignorados === 1 ? "item encantado ou com nome fica" : "itens encantados ou com nome ficam"} com você, sem vender.`
    : "");
/** @param {number} unidades @param {number} total */
export const VENDEU_TUDO = (unidades, total) => `§a✔ §fVendeu §e${unidades} itens§f por §6${total} Caudas§f!`;
export const MUDOU_INVENTARIO = "Seu inventário mudou durante a venda. Nada foi vendido.";

// ── Comandos
export const DESC_ULTRAVENDER = "Vende o inventário todo para a Loja (menos encantados e itens com nome)";

// ── Geral
export const LOJA_FECHADA = "A loja está fechada no momento.";
export const NADA_NA_CATEGORIA = "§7Nenhum item nessa categoria.";
