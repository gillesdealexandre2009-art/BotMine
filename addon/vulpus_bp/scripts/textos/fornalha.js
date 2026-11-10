// @ts-check
// Textos da Fornalha do Nether.

export const TITULO = "§6Fornalha do Nether";
export const APAGADA = "§7A fornalha está apagada. Acenda com um §fisqueiro§7: depois disso ela nunca mais apaga.";
export const ACESA_MSG = "§6A fornalha do Nether foi acesa. Ela nunca mais apaga!";
export const DESLIGADA = "§7A Fornalha do Nether está desligada pela staff. Nada foi perdido.";
export const CORPO = (/** @type {number} */ vel, /** @type {number} */ maxFila, /** @type {number} */ maxLote) =>
  `§7Funde sem combustível, §f${vel}× §7mais rápido que a fornalha comum, um lote de cada vez.\n§7Até §f${maxFila} §7lotes na fila, §f${maxLote} §7itens cada.\n§cCuidado: encostar nela machuca, como um cacto.`;
export const FILA_VAZIA = "§7Nenhuma fundição em andamento.";
export const LINHA_FILA = (/** @type {string} */ dono, /** @type {number} */ prontos, /** @type {number} */ total, /** @type {string} */ produto, /** @type {string} */ espera) =>
  `§f${produto} §7${prontos}/${total} §8• §7${dono} §8• §7${espera}`;
export const BOTAO_FUNDIR = "Fundir itens";
export const BOTAO_COLETAR = (/** @type {number} */ n) => (n > 0 ? `§aColetar o que ficou pronto §f(${n})` : "Coletar (nada pronto ainda)");
export const BOTAO_ATUALIZAR = "Atualizar";
export const ESCOLHA_TITULO = "§6Fundir: escolha o item";
export const ESCOLHA_CORPO = "§7Só aparecem itens que a fornalha sabe fundir. Itens com nome ou descrição própria ficam de fora.";
export const SEM_ITENS = "§7Você não tem nenhum item que dê para fundir aqui.";
export const OPCAO_ITEM = (/** @type {string} */ nome, /** @type {number} */ qtd, /** @type {string} */ produto) => `${nome} §8×${qtd}\n§7vira ${produto}`;
export const PERGUNTA_QTD = (/** @type {string} */ nome) => `Quantos ${nome} fundir?`;
export const FILA_CHEIA = "§cEsta fornalha já está com todas as fundições ocupadas. Colete o que está pronto ou espere.";
export const QTD_INVALIDA = "§cQuantidade inválida.";
export const FALTOU_ITEM = "§cVocê não tem mais essa quantidade; nada foi usado.";
export const COMECOU = (/** @type {number} */ qtd, /** @type {string} */ nome, /** @type {string} */ espera) => `§aFundindo §f${qtd}× ${nome}§a. Pronto em até §f${espera}§a.`;
export const COLETOU = (/** @type {string} */ resumo) => `§aVocê pegou: §f${resumo}`;
export const NADA_PRONTO = "§7Ainda não saiu nada. Volte daqui a pouco.";
export const DEVOLVIDO = "§eA fornalha foi desfeita: os itens que estavam nela foram devolvidos.";
export const SUMIU = "§eA fornalha não está mais aqui: o que havia nela foi devolvido no chão, no lugar onde ela estava. Nada foi tirado de você.";
export const SEM_CONFERIR = "§7Não consegui conferir a fornalha agora (área ainda carregando). Tente de novo em instantes; nada foi tirado de você.";
export const SEM_REGISTRO = "§cO servidor já tem fornalhas do Nether demais para registrar esta. Nada foi tirado de você.";
export const XP_GANHO = (/** @type {number} */ n) => ` §8• §a+${n} XP`;
export const DESFEITA_DONO = (/** @type {string} */ quem, /** @type {string} */ onde) => `§eSua fornalha do Nether foi desfeita por §f${quem}§e. Os itens que estavam nela caíram em §f${onde}§e.`;
export const DESFEITA_AVISO = (/** @type {string} */ donos) => `§7Havia itens de §f${donos}§7 nessa fornalha. Eles caíram no chão aí perto: devolva a quem é de direito.`;
