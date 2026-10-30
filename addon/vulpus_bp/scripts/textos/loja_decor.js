// @ts-check
// Textos da LOJA DECORATIVA dos Kitsunes (blocos de enfeite comprados com Caudas; a loja só vende).

export const TITULO = "LOJA DECORATIVA";
/** @param {number} saldo */
export const CORPO = (saldo) =>
  `§7Blocos de enfeite só para Kitsunes, feitos à mão pela Vulpus.\n§7Não dão nenhuma vantagem no jogo e a loja só vende: ela não compra de volta.\n\n§fSeu saldo: §6${saldo} Caudas`;
/** @param {string} nome @param {number} preco */
export const BOTAO_ITEM = (nome, preco) => `§f${nome}\n§6${preco} Caudas`;
export const BOTAO_CANTO = "LOJA DECORATIVA";

/** @param {string} nome */
export const TITULO_QUANTIDADE = (nome) => `Comprar — ${nome}`;
export const ROTULO_QUANTIDADE = "Quantidade";
export const CONFIRMAR_TITULO = "Confirmar compra";
/** @param {string} nome @param {number} qtd @param {number} total */
export const CONFIRMAR = (nome, qtd, total) => `§7Comprar §f${qtd}x ${nome} §7por §6${total} Caudas§7?\n§7A loja não compra de volta.`;
export const SEM_SALDO = "§cVocê não tem Caudas suficientes.";
export const SO_KITSUNE = "§7A loja decorativa é exclusiva de quem tem o selo Kitsune.";
export const INVENTARIO_CHEIO = "§7Seu inventário encheu: o resto caiu no chão, perto de você.";
/** @param {string} nome @param {number} qtd */
export const COMPROU = (nome, qtd) => `§aVocê comprou §f${qtd}x ${nome}§a.`;

/** Quem não tem o selo (nem é da equipe) e fica com um bloco decorativo: o item some e aparece este aviso. */
export const APENAS_KITSUNE = "§cApenas Kitsunes podem ter esse item.";

// ── Comandos da equipe (para testar antes de subir)
export const DESC_DAR = "(Equipe) Dá blocos decorativos Kitsune para você testar: um nome (ou parte), ou 'todos'.";
/** @param {string[]} nomes */
export const DAR_NAO_ACHEI = (nomes) => `§cNão achei esse bloco. Alguns: §f${nomes.slice(0, 8).join(", ")}§c... ou use §ftodos§c.`;
/** @param {number} n */
export const DAR_OK = (n) => `§aRecebeu ${n} tipo(s) de bloco decorativo.`;
export const DESC_VITRINE = "(Equipe) Monta uma vitrine com todos os blocos decorativos à sua frente; 'limpar' remove a última vitrine.";
export const VITRINE_CONFIRMAR_TITULO = "Montar vitrine";
/** @param {number} larg @param {number} prof */
export const VITRINE_CONFIRMAR = (larg, prof) =>
  `§7Vai montar uma plataforma de §f${larg}x${prof}§7 blocos à sua frente (para o norte) e §cdeixar o ar livre acima dela§7. Use num lugar vazio.`;
/** @param {number} n */
export const VITRINE_OK = (n) => `§aVitrine pronta com ${n} blocos. Fique ao sul e olhe para o norte. Use §f/vulpus:decorvitrine limpar§a para remover.`;
export const VITRINE_LIMPA = "§aVitrine removida.";
export const VITRINE_NENHUMA = "§7Não há vitrine para remover.";

// ── Sentar nos blocos (banco, almofadas, tatame e tapetes)
export const SENTOU = "§7Você se sentou. §fAgache§7 para levantar.";
export const ASSENTO_OCUPADO = "§7Alguém já está sentado aqui.";
export const NAO_SENTOU = "§cNão consegui te sentar aqui. Tente de novo.";
