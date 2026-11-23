// @ts-check
// Textos da Forja do Dragão (sistemas/forja_dragao.js).

export const NOME_TEMA = "Armadura do Dragão";
/** Escamas de cada peça (o conjunto inteiro custa 15). */
export const CUSTO = Object.freeze({ helmet: 3, chestplate: 5, leggings: 4, boots: 3 });

export const PECAS = Object.freeze({ helmet: "Capacete", chestplate: "Peitoral", leggings: "Calças", boots: "Botas" });
/** @param {keyof typeof PECAS} peca */
export const NOME_DRAGAO = (peca) => `${PECAS[peca]} do Dragão`;
/** @param {keyof typeof PECAS} peca */
export const NOME_NETHERITE = (peca) => `${PECAS[peca]} de Netherite`;

/** Lore da peça do Dragão (se a pessoa não escreveu outra). */
export const LORE_DRAGAO = Object.freeze([
  "§5Armadura do Dragão §7· o fim da jornada",
  "§7Conquistada por quem matou o Ender Dragon.",
  "§7Presa a quem a forjou: não solta, não troca, não dá.",
  "§7Os números são os da Netherite. O conjunto completo",
  "§7traz §dRede do Vazio §7(no End) e §dQueda do Dragão§7.",
]);

export const TITULO = "§5§lForja do Dragão";
export const TITULO_CONFIRMAR = "§5Confirmar";
/** @param {number} n @param {number} escamas */
export const CORPO_LISTA = (n, escamas) => `§7Você tem §d${escamas} Escamas do Dragão§7. Escolha o que fazer (§f${n}§7 opções).`;
export const SEM_ITENS = "§7Nada para a forja agora. Traga uma peça de §fNetherite §7no inventário (para forjar) ou uma peça do Dragão (para desfazer).";
export const SO_QUEM_MATOU = "§cEsta forja só obedece a quem matou o Ender Dragon.";
export const SO_STAFF_QUEBRAR = "§cA forja é do Fim: só a equipe quebra.";
export const MENU_ANTIGO = "§7Essa tela já não vale: abra a forja de novo.";
export const ITEM_MUDOU = "§cO item mudou desde que você escolheu. Nada foi gasto. Abra a forja de novo.";
export const MUITO_LONGE = "§cVocê se afastou da forja. Nada foi gasto.";
export const FORJA_SUMIU = "§cA forja sumiu. Nada foi gasto.";
export const FALHOU_COPIA = "§cNão deu para copiar tudo com segurança. Nada foi gasto.";
export const FALHOU_RESTAURADO = "§cA troca falhou e o seu item original foi devolvido. Nada foi gasto.";
export const FALHOU_TROCA = "§cA troca falhou. Veja se o seu item continua no inventário e avise a equipe.";
export const DAR_OK = "§aVocê recebeu a Forja do Dragão. Só a equipe consegue quebrar.";
export const DESC_DAR = "Equipe: recebe o bloco da Forja do Dragão";
/** @param {number} tem @param {number} precisa */
export const FALTAM_ESCAMAS = (tem, precisa) => `§cFaltam escamas: você tem §d${tem}§c e precisa de §d${precisa}§c. Nada foi gasto.`;
/** @param {string} nome */
export const SUCESSO_FORJAR = (nome) => `§5${nome} §aforjada! §7Ela é sua e de mais ninguém.`;
/** @param {string} nome */
export const SUCESSO_DESFAZER = (nome) => `§a${nome} §7voltou a ser Netherite comum. A armadura do Dragão se foi.`;

/** @param {string} nomeOrigem @param {string} nomeDestino @param {number} custo @param {string} detalhes */
export const CONFIRMAR_FORJAR = (nomeOrigem, nomeDestino, custo, detalhes) =>
  `§7De: §f${nomeOrigem}\n§7Para: §5${nomeDestino}\n§7Custo: §d${custo} Escamas do Dragão\n\n${detalhes}\n\n§eA peça fica PRESA a você: não dá para soltar, trocar nem dar. Se mudar de ideia, dá para desfazer na forja (você perde a peça do Dragão e as escamas).`;
/** @param {string} nomeOrigem @param {string} nomeDestino @param {string} detalhes */
export const CONFIRMAR_DESFAZER = (nomeOrigem, nomeDestino, detalhes) =>
  `§7De: §5${nomeOrigem}\n§7Para: §f${nomeDestino}\n\n${detalhes}\n\n§cVocê PERDE a peça do Dragão e as escamas que gastou. Encantamentos, nome e durabilidade ficam na Netherite. Não tem volta.`;
export const BOTAO_FORJAR = "§5Forjar";
export const BOTAO_DESFAZER = "§cDesfazer";
export const BOTAO_CANCELAR = "§7Cancelar";
/** @param {string} titulo @param {number | undefined} restam @param {number | undefined} max */
export const BOTAO_ITEM = (titulo, restam, max) => `§0${titulo}${restam === undefined ? "" : `\n§8${restam}/${max} usos`}`;
/** @param {number | undefined} restam @param {number | undefined} max @param {string[]} encantos @param {string | undefined} nome */
export const DETALHES = (restam, max, encantos, nome) =>
  `§7Durabilidade: §f${restam ?? "-"}/${max ?? "-"}\n§7Encantamentos: §f${encantos.length ? encantos.join("§7, §f") : "nenhum"}${nome ? `\n§7Nome: §f${nome}` : ""}`;
export const LOG_VAZIO = "§7Nenhuma troca registrada.";
/** @param {string} t */
export const LOG_LINHA = (t) => `§8${t}`;
