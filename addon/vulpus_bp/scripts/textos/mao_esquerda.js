// @ts-check
// Textos da mão esquerda (item do espaço da mão esquerda usado como no Java).

/** @param {boolean} ligada */
export const BOTAO = (ligada) => `Mão esquerda (como no Java): ${ligada ? "§aligada" : "§cdesligada"}`;

/** @param {boolean} ligada */
export const MUDOU = (ligada) =>
  ligada
    ? "Mão esquerda ligada! Ponha uma tocha, lanterna ou bloco no espaço da mão esquerda e clique num bloco com a mão vazia, picareta ou espada."
    : "Mão esquerda desligada.";

export const COMO_USAR =
  "§7Como usar:\n" +
  "§f- Segure o item (tocha, lanterna ou bloco) e digite §b/esq§f: ele vai para a mão esquerda.\n" +
  "§f- Depois, com a mão vazia, picareta ou espada, clique num bloco: o item da esquerda é colocado.\n" +
  "§f- Em caixas, portas e botões, agache para colocar em vez de abrir.\n" +
  "§7Serve para tochas, lanternas e blocos simples. Em fase de testes.";

export const BOTAO_ESQ = "Mandar o item da mão para a esquerda";
export const SEM_ITEM = "Segure um item na mão para mandar para a esquerda.";
export const RECUSOU = "O jogo não aceitou esse item na mão esquerda.";
/** @param {boolean} ligou  a opção estava desligada e foi ligada */
export const MANDOU = (ligou) => `Item na mão esquerda!${ligou ? " Mão esquerda ligada." : ""} Clique num bloco com a mão vazia, picareta ou espada para colocar.`;

export const PROTEGIDO = "§cAqui não dá para construir.";
export const NO_MINIGAME = "Nos minijogos não dá para usar a mão esquerda.";
