// @ts-check
// Textos da dimensão da Introdução (vulpus:intro).

export const NOME_DESTINO = "Introdução";
export const CMD_INTRO = "Dono: vai para a dimensão da Introdução (se já estiver lá, volta ao spawn)";
export const BOTAO_PAINEL = "Construir a Introdução";
export const SEM_DIMENSAO = "A dimensão da Introdução não está disponível neste mundo (veja o console do servidor).";
export const EM_MINIGAME = "Saia do minigame antes de ir para a Introdução.";
/** @param {string} coords */
export const CHEGOU = (coords) =>
  `§aVocê está na dimensão da Introdução (§e${coords}§a). A plataforma é só para começar: construa à vontade. §7Use /gamemode creative para voar. Para voltar: /vulpus:intro`;
export const SAIU = "§aVocê saiu da Introdução.";
/** @param {string} coords */
export const COMANDO_IR = (coords) => `§7Pelo chat do jogo: §f/execute in vulpus:intro run tp @s ${coords}`;
