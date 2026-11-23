// @ts-check
// Textos dos discos dos guardiões da masmorra (coleção e avisos).
export const DESC_DISCOS = "Mostra a sua coleção de discos musicais dos guardiões da masmorra.";
export const TITULO_COLECAO = "Discos dos Guardiões";
export const INTRO_COLECAO = "§7Cada guardião da masmorra guarda um disco musical. Você ganha cada disco uma vez só, ao derrotar o guardião. Segure o disco e abra uma Jukebox Vulpus para inseri-lo: o disco é usado e a música fica liberada para você em qualquer jukebox (fila, playlists e favoritas).\n";
/** @param {string} nome @param {number} andar */
export const LINHA_TEM = (nome, andar) => `§e● §f${nome} §7(andar ${andar}): §eno seu inventário, insira na Jukebox`;
/** @param {string} nome @param {number} andar */
export const LINHA_INSERIDO = (nome, andar) => `§a✔ §f${nome} §7(andar ${andar}): §aliberada em todas as jukeboxes`;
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

// inserir na jukebox
/** @param {string} nome */
export const BOTAO_INSERIR = (nome) => `§aInserir o disco: ${nome}`;
/** @param {string} nome */
export const OK_INSERIDO = (nome) => `§d♪ §f${nome} §ffoi liberada. Agora ela toca em qualquer Jukebox Vulpus. O disco foi usado.`;
export const ERRO_JA_INSERIDO = "§eVocê já liberou essa música. O disco continua com você.";
export const ERRO_NAO_GANHOU = "§cEsse disco não foi ganho por você ao derrotar o guardião, então não libera a música.";
export const INSERIR_AJUDA = "§7Para liberar uma música, segure o disco dela na mão e abra a jukebox.";
