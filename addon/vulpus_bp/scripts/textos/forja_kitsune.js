// @ts-check
// Textos da FORJA KITSUNE: aparência exclusiva (coleção Kitsune) em troca de um equipamento de Netherite.
// Nada aqui promete vantagem: os itens Kitsune têm as mesmas propriedades da Netherite, só muda o visual.

export const TITULO = "FORJA KITSUNE";
/** Aviso fixo mostrado na lista e na confirmação. */
export const AVISO_VISUAL = "§7Só a aparência muda: o item Kitsune tem as mesmas propriedades do original de Netherite.";

/** @param {number} n */
export const CORPO_LISTA = (n) =>
  `§7Troque a aparência de um equipamento de §fNetherite§7 pela da coleção §cKitsune§7, inspirada nas armaduras dos samurais.\n${AVISO_VISUAL}\n§7O original é consumido e o item Kitsune vem com a mesma durabilidade, encantamentos e nome.\n§7A troca não tem volta.\n\n§fPeças elegíveis no seu inventário: §e${n}`;

/** @param {string} nome @param {number | undefined} restam @param {number | undefined} max @param {number} encantos */
export const BOTAO_ITEM = (nome, restam, max, encantos) => {
  const durab = restam !== undefined && max !== undefined ? `§7${restam}/${max}` : "";
  const enc = encantos > 0 ? ` §d${encantos} enc.` : "";
  return `§f${nome}\n${durab}${enc}`.trimEnd();
};

export const TITULO_CONFIRMAR = "Confirmar transformação";
/** @param {string} origem @param {string} destino @param {string} detalhes */
export const CONFIRMAR = (origem, destino, detalhes) =>
  `§fDe: §7${origem}\n§fPara: §c${destino}\n\n${detalhes}\n\n${AVISO_VISUAL}\n§cO original será consumido. A troca não tem volta.`;
/** @param {number | undefined} restam @param {number | undefined} max @param {string[]} encantos @param {string | undefined} nome */
export const DETALHES = (restam, max, encantos, nome) => {
  const linhas = [];
  if (restam !== undefined && max !== undefined) linhas.push(`§7Durabilidade: §f${restam}/${max}`);
  if (nome) linhas.push(`§7Nome: §f${nome}`);
  linhas.push(encantos.length ? `§7Encantamentos: §d${encantos.join("§7, §d")}` : "§7Sem encantamentos");
  return linhas.join("\n");
};
export const BOTAO_FORJAR = "§l§cForjar";
export const BOTAO_CANCELAR = "Cancelar";

// ── resultados
/** @param {string} destino */
export const SUCESSO = (destino) => `§aA forja terminou: você recebeu §f${destino}§a. Durabilidade, encantamentos e nome foram mantidos.`;
export const SEM_ITENS =
  "§7Você não tem equipamento de Netherite no inventário para transformar. §8(Peças vestidas não contam: tire do corpo e deixe no inventário.)";
export const OCUPADO = "§7A forja está trabalhando na sua última troca. Espere um instante.";
export const MUITO_LONGE = "§cVocê se afastou da forja. A troca foi cancelada e nada foi consumido.";
export const FORJA_SUMIU = "§cA forja não está mais ali. A troca foi cancelada e nada foi consumido.";
export const ITEM_MUDOU = "§cO item mudou de lugar ou de estado enquanto você decidia. Nada foi consumido: abra a forja de novo.";
export const MENU_ANTIGO = "§7Essa tela ficou velha (você abriu a forja outra vez). Nada foi consumido.";
export const FALHOU_COPIA =
  "§cNão consegui copiar todas as propriedades do item com segurança. Nada foi consumido, seu equipamento continua com você.";
export const FALHOU_TROCA = "§cA troca falhou por um erro. Seu equipamento original foi mantido.";
export const FALHOU_RESTAURADO = "§cA troca falhou, mas seu equipamento original foi devolvido ao mesmo lugar.";
export const SO_STAFF_QUEBRAR = "§7A forja é da toca: só a equipe pode retirá-la.";

// ── comandos da equipe
export const DESC_DAR = "(Equipe) Dá o bloco da Forja Kitsune para você colocar no mundo. Com 'log', mostra as últimas trocas.";
export const DAR_OK = "§aVocê recebeu a §fForja Kitsune§a. Coloque no chão; qualquer jogador abre clicando nela.";
export const LOG_VAZIO = "§7Ainda não houve nenhuma troca na forja.";
/** @param {string} linha */
export const LOG_LINHA = (linha) => `§8- §7${linha}`;
export const DESC_AUDITORIA =
  "(Equipe) Compara, DENTRO do jogo, cada equipamento Kitsune com o seu equivalente de Netherite (durabilidade, encantamentos aceitos, pilha, tags, dano de durabilidade).";
export const AUDITORIA_TITULO = "§l§6Auditoria Kitsune x Netherite";
/** @param {string} nome @param {string} motivo */
export const AUDITORIA_SEM_ITEM = (nome, motivo) => `§e? §f${nome}§7: ${motivo}`;
/** @param {string} nome @param {string} resumo */
export const AUDITORIA_OK = (nome, resumo) => `§a✔ §f${nome}§7: ${resumo}`;
/** @param {string} nome @param {string[]} diferencas */
export const AUDITORIA_DIFERENTE = (nome, diferencas) => `§c✘ §f${nome}§7: DIFERENTE → §c${diferencas.join("§7; §c")}`;
/** @param {number} ok @param {number} dif @param {number} sem */
export const AUDITORIA_RESUMO = (ok, dif, sem) =>
  `§fResultado: §a${ok} iguais§7, §c${dif} diferentes§7, §e${sem} sem item para comparar§7. §8(Dano de ataque e velocidade não são legíveis pela API: veja o relatório da coleção.)`;

/** Nomes por peça (sem a marca): usados na lista, na confirmação e na auditoria. */
export const PECAS = Object.freeze({
  helmet: "Capacete",
  chestplate: "Peitoral",
  leggings: "Calças",
  boots: "Botas",
  sword: "Espada",
  axe: "Machado",
  pickaxe: "Picareta",
  shovel: "Pá",
  hoe: "Enxada",
  spear: "Lança",
  trident: "Tridente",
});
/** @param {string} peca */
export const NOME_NETHERITE = (peca) => (peca === "trident" ? "Tridente" : `${PECAS[/** @type {keyof typeof PECAS} */ (peca)] ?? peca} de Netherite`);
/** @param {string} peca */
export const NOME_KITSUNE = (peca) => `${PECAS[/** @type {keyof typeof PECAS} */ (peca)] ?? peca} Kitsune`;

/** Lore dos itens Kitsune criados na Forja (se o original não tinha lore própria). Sem nenhuma promessa de atributo. */
export const LORE_COLECAO = ["§7Uma peça da coleção Kitsune. Sua aparência carrega a tradição", "§7de antigos guerreiros, sem alterar o poder do equipamento original.", "§8Coleção cosmética VULPUS"];
