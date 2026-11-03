// @ts-check
// Textos do painel de desempenho.

export const TITULO = "Desempenho do servidor";
export const SO_EQUIPE = "Só a equipe usa este painel.";
/** @param {number} v */
const corTps = (v) => (v >= 19 ? "§a" : v >= 15 ? "§e" : "§c");
/**
 * @param {{ atual: number, media: number, pior: number }} t
 * @param {{ total: number, itens: number, porDim: Record<string, number>, top: [string, number][] }} c
 * @param {number} online
 */
export const CORPO = (t, c, online) =>
  [
    `§fTPS: ${corTps(t.atual)}${t.atual} §7agora · média ${corTps(t.media)}${t.media} §7· pior ${corTps(t.pior)}${t.pior} §7(5 min; 20 = perfeito)`,
    `§fJogadores: §f${online}`,
    `§fEntidades carregadas: §f${c.total} §7(Overworld ${c.porDim.overworld ?? 0}, Nether ${c.porDim.nether ?? 0}, End ${c.porDim.the_end ?? 0})`,
    `§fItens no chão: ${c.itens > 300 ? "§c" : c.itens > 100 ? "§e" : "§a"}${c.itens}`,
    "",
    "§fTipos que mais aparecem:",
    ...(c.top.length ? c.top.map(([tipo, n]) => `§8- §7${tipo.replace("minecraft:", "")}: ${n > 150 ? "§c" : n > 60 ? "§e" : "§f"}${n}`) : ["§7(nada carregado)"]),
    "",
    "§8TPS abaixo de 18 por vários minutos = lag de servidor. Veja os tipos acima: fazendas de mob e itens soltos são os vilões mais comuns.",
  ].join("\n");
export const BOTAO_ATUALIZAR = "Atualizar";
export const BOTAO_LIMPAR = "Limpar itens soltos no chão";
/** @param {number} n */
export const CONFIRMA_LIMPAR = (n) => `Remover os ${n} item(ns) soltos no chão das três dimensões? Todo mundo recebe um aviso e a limpeza acontece 15 segundos depois (dá tempo de pegar o que é seu).`;
export const AVISO_LIMPEZA = "§e[Vulpus] Limpeza de itens no chão em 15 segundos para reduzir o lag. Pegue o que é seu!";
/** @param {number} n */
export const LIMPOU = (n) => `§7[Vulpus] Limpeza concluída: ${n} item(ns) removido(s).`;
export const JA_LIMPANDO = "Já há uma limpeza marcada.";
export const BOTAO_DICAS = "O que pesa no Bedrock";
export const DICAS = [
  "§fO OptiFine não existe no Bedrock (é do Java e mexe no cliente). No servidor o que pesa é:",
  "§e1.§f Entidades: fazendas de mob, muitos animais num cercado, itens no chão. O censo deste painel mostra o tipo que mais pesa.",
  "§e2.§f Redstone rápida (relógios, observadores em cadeia) e muitos funis.",
  "§e3.§f Distância de simulação alta no server.properties (tick-distance): 4 já basta para 15 pessoas.",
  "§e4.§f Scripts: os sistemas da Vulpus gravam em lote e rodam em pedaços; o TPS mostra se algo travou.",
  "§e5.§f Para o cliente (cada jogador): distância de renderização 8 a 12, partículas e nuvens desligadas e o pacote de recursos sem texturas gigantes.",
].join("\n");
