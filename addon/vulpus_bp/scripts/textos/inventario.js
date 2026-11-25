// @ts-check
// Textos do "ver inventário" da equipe.
export const TITULO = "Ver inventário";
export const DESC = "Mostra o inventário de alguém (equipe, só leitura): /vulpus:inventario <jogador>";
export const SO_EQUIPE = "Só a equipe usa isso.";
export const ESCOLHA = "§7Escolha quem você quer ver. É só leitura: nada sai nem entra no inventário da pessoa.";
export const NINGUEM_ONLINE = "§7Ninguém online.";
/** @param {string} nome */
export const TITULO_DE = (nome) => `Inventário de ${nome}`;
/** @param {string} nome @param {number} x @param {number} y @param {number} z @param {string} dim */
export const CABECALHO = (nome, x, y, z, dim) => `§f${nome} §7· ${dim.replace("minecraft:", "")} ${x}, ${y}, ${z}\n`;
export const OFFLINE = "§cEssa pessoa saiu do jogo.";
export const SO_ONLINE = "§7O ender chest e quem está offline não aparecem: o jogo só deixa ler quem está online.";
export const BOTAO_ATUALIZAR = "Atualizar";
