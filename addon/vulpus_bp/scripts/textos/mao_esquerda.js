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
  "§f- §bPC§f: tecla de trocar a mão esquerda (F) ou arraste o item no inventário.\n" +
  "§f- §bCelular e videogame§f: abra o inventário e ponha o item no espaço da mão esquerda.\n" +
  "§f- Clique num bloco com a mão vazia, picareta ou espada: o item da mão esquerda é colocado.\n" +
  "§f- Em caixas, portas e botões, agache para colocar em vez de abrir.\n" +
  "§7Serve para tochas, lanternas e blocos simples. Em fase de testes.";

export const PROTEGIDO = "§cAqui não dá para construir.";
