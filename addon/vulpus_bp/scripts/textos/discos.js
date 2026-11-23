// @ts-check
// Textos dos discos dos guardiões da masmorra (coleção e avisos).
export const DESC_DISCOS = "Mostra a sua coleção de discos musicais dos guardiões da masmorra.";
export const TITULO_COLECAO = "Discos dos Guardiões";
export const INTRO_COLECAO = "§7Cada guardião da masmorra guarda um disco musical. Você ganha cada disco uma vez só, ao derrotar o guardião. Toque as músicas na Jukebox Vulpus (fila, playlists e favoritas).\n";
/** @param {string} nome @param {number} andar */
export const LINHA_TEM = (nome, andar) => `§a✔ §f${nome} §7(guardião do andar ${andar})`;
/** @param {string} nome @param {number} andar */
export const LINHA_PENDENTE = (nome, andar) => `§e● §f${nome} §7(andar ${andar}): §eesperando espaço no inventário`;
/** @param {number} andar */
export const LINHA_FALTA = (andar) => `§8✖ §7Disco secreto: derrote o guardião do andar ${andar}`;
export const BOTAO_PENDENTES = "Receber discos guardados";
export const BOTAO_FECHAR = "Fechar";
/** @param {string} nome */
export const GANHOU = (nome) => `§d♪ §fO guardião deixou cair o disco §d${nome}§f. Está no seu inventário.`;
/** @param {string} nome */
export const GANHOU_CHEIO = (nome) => `§d♪ §fVocê ganhou o disco §d${nome}§f, mas o inventário está cheio. Ele fica guardado: abra espaço que ele chega sozinho (ou use /vulpus:discos).`;
/** @param {string} nome */
export const ENTREGUE_DEPOIS = (nome) => `§d♪ §fO disco §d${nome}§f que estava guardado chegou ao seu inventário.`;
export const SEM_PENDENTES = "§7Você não tem discos esperando.";
