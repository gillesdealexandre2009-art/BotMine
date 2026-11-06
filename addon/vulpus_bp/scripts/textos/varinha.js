// @ts-check
// Textos da Varinha da Administração (telecinese de entidades, jogadores e blocos).

export const NOME_MODO = ["", "entidades e jogadores", "blocos"];
/** @param {number} modo */
export const MODO = (modo) => `§dVarinha: §f${NOME_MODO[modo] ?? NOME_MODO[1]}`;
export const SO_ADMIN = "§cSó a administração (Admin e Dono) usa esta varinha.";
export const SEM_ALVO = "§7Nada para agarrar na mira.";
export const SEM_BLOCO = "§7Nenhum bloco na mira.";
export const OCUPADO = "§cAlguém já está segurando isso.";
export const BLOCO_COM_DADOS = "§cEsse bloco guarda itens ou dados (ou é metade de algo): pegar apagaria o que está dentro.";
/** @param {string} nome */
export const AGARRADO = (nome) => `§d${nome}§f te agarrou com a varinha.`;
/** @param {string} alvo */
export const SEGURANDO = (alvo) => `§dSegurando §f${alvo} §7· solte o botão para arremessar · agache para largar`;
export const BOTAO_PEGAR = "Varinha da Administração";
export const PEGOU = "§aVarinha na mão. Clique para agarrar; agachado + clique troca entre entidades/jogadores e blocos.";
export const JA_TEM = "§7Você já tem a varinha no inventário.";
export const INVENTARIO_CHEIO = "§cInventário cheio.";
