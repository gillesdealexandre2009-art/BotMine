// @ts-check
// Textos dos Pontos de Habilidade.

export const TITULO = "⭐ Pontos de Habilidade";
export const CORPO = [
  "§7Cada atividade tem a sua habilidade. Faça a atividade e os pontos sobem; morrer tira um pouco de Combate (monstros) ou de PvP.",
  "§7Quanto mais nível, mais benefício na própria habilidade. Os benefícios funcionam §fagachado§7 com a ferramenta certa e podem ser desligados.",
  "§8Bloco que você mesmo colocou não rende ponto. Cada habilidade tem um teto de pontos por minuto (fazenda automática não conta como trabalho).",
].join("\n");
/** @param {string} cor @param {string} nome @param {number} n @param {string} prog */
export const BOTAO = (cor, nome, n, prog) => `${cor}${nome} §r· Nv §f${n}${prog ? `\n§7${prog}` : "\n§6máximo"}`;
/** @param {boolean} ok @param {number} nv @param {string} txt */
export const BENEFICIO = (ok, nv, txt) => `${ok ? "§a✔" : "§8🔒"} §7Nv ${nv}: ${ok ? "§f" : "§8"}${txt}`;
/** @param {number} pos @param {string} nome @param {number} nv @param {boolean} eu */
export const RANK_LINHA = (pos, nome, nv, eu) => `§e${pos}. ${eu ? "§a" : "§f"}${nome} §7· Nv ${nv}`;
/**
 * @param {string} cor @param {string} nome @param {number} n @param {number} pts @param {string} prog @param {string} como @param {string[]} benef @param {string[]} ranking
 */
export const DETALHE = (cor, nome, n, pts, prog, como, benef, ranking) =>
  [
    `${cor}${nome} §r· nível §f${n} §7· ${pts} pontos${prog ? ` §7(${prog} para o próximo)` : " §6(máximo)"}`,
    "",
    `§fComo ganhar: §7${como}`,
    "",
    "§fBenefícios:",
    ...benef,
    ranking.length ? "\n§fRanking:" : "",
    ...ranking,
  ].join("\n");
export const COMO_GANHAR = {
  min: "quebrar minérios (diamante e esmeralda valem mais).",
  len: "cortar troncos de árvores.",
  faz: "colher plantas maduras (trigo, cenoura, batata, beterraba, fungo do Nether), melancias e abóboras.",
  com: "vencer monstros (os mais fortes valem mais). Morrer para monstro tira 3 pontos.",
  pvp: "vencer outros jogadores no mundo (a mesma dupla vale no máximo 3 vezes por hora). Morrer em PvP tira 5 pontos.",
};
export const NOME_BENEFICIO = { veio: "VeinMiner", arvore: "Tree Capitator", colheita: "Colheita em área" };
/** @param {boolean} ligado @param {string} nome */
export const BOTAO_LIGAR = (ligado, nome) => `${nome}: ${ligado ? "§aligado" : "§cdesligado"}`;
/** @param {string} cor @param {string} nome @param {number} n */
export const SUBIU = (cor, nome, n) => `${cor}⭐ ${nome} nível ${n}!`;
export const SUBIU_SUB = "§7Veja os benefícios em Atividades › Habilidades";
/** @param {string} cor @param {string} nome @param {number} n @param {string} novo */
export const SUBIU_MSG = (cor, nome, n, novo) => `${cor}⭐ ${nome} subiu para o nível ${n}!${novo ? ` §fNovo benefício: §e${novo}§f.` : ""}`;
export const NAO_E_ARVORE = "§7O Tree Capitator só derruba árvores naturais (com folhas e sem blocos de construção encostados).";
/** @param {string} niveis @param {string} titulo */
export const LINHA_PERFIL = (niveis, titulo) => `\n§fHabilidades: ${niveis}${titulo ? ` §8· §d${titulo}` : ""}`;
