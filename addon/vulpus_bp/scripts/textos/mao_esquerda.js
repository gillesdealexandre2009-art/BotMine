// @ts-check
// Textos da mão esquerda (pilha guardada por jogador, usada como no Java).

/** @param {boolean} ligada */
export const BOTAO = (ligada) => `Mão esquerda (como no Java): ${ligada ? "§aligada" : "§cdesligada"}`;
export const BOTAO_ESQ = "Mandar o item da mão para a esquerda";

/** @param {boolean} ligada */
export const MUDOU = (ligada) =>
  ligada
    ? "Mão esquerda ligada! Segure uma tocha, lanterna ou bloco de iluminação e digite /esq."
    : "Mão esquerda desligada.";

export const COMO_USAR =
  "§7Como usar:\n" +
  "§f- Segure uma tocha, lanterna ou bloco de iluminação e digite §b/esq§f: a pilha vai para a mão esquerda.\n" +
  "§f- Com a mão vazia, picareta ou espada, clique num bloco: um item da esquerda é colocado.\n" +
  "§f- §b/esq§f com a mão vazia traz a pilha de volta. Segurando outro item, troca.\n" +
  "§f- Em caixas, portas e botões, agache para colocar em vez de abrir.\n" +
  "§7Por enquanto só tochas, lanternas e blocos de iluminação. Em fase de testes.";

export const SEM_ITEM = "Segure uma tocha, lanterna ou bloco de iluminação e digite /esq.";
export const SO_ILUMINACAO = "Por enquanto só tochas, lanternas e blocos de iluminação vão para a mão esquerda.";
export const CHEIA = "A mão esquerda já está com a pilha cheia.";
/** @param {string} nome @param {number} n @param {boolean} ligou  a opção estava desligada e foi ligada */
export const GUARDOU = (nome, n, ligou) =>
  `Mão esquerda: §e${n}§r ${nome}.${ligou ? " Opção ligada." : ""} Clique num bloco com a mão vazia, picareta ou espada para colocar.`;
/** @param {string} nome @param {number} n */
export const DEVOLVEU = (nome, n) => `Mão esquerda vazia: §e${n}§r ${nome} voltou para a sua mão.`;
/** @param {string} nome @param {number} n */
export const RESTANTE = (nome, n) => `§7Esquerda: §f${nome} §ex${n}`;
export const ACABOU = "§7Esquerda: §cacabou";
export const PROTEGIDO = "§cAqui não dá para construir.";
export const NO_MINIGAME = "Nos minijogos não dá para usar a mão esquerda.";
