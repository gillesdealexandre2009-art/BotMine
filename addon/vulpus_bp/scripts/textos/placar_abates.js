// @ts-check
// Textos do placar de kills PvP.

export const TITULO = "Placar de kills";
export const TITULO_STAFF = "Placar de kills (staff)";
export const SO_EQUIPE = "Só a equipe usa este painel.";
/** @param {string[]} linhas @param {number} k @param {number} m @param {number} s @param {number} ms @param {number} pos */
export const CORPO = (linhas, k, m, s, ms, pos) =>
  [
    `§fVocê: §a${k} kill(s) §7· §c${m} morte(s) em PvP §7· sequência §f${s} §7(maior §f${ms}§7)${pos ? ` §7· §e#${pos}` : ""}`,
    "",
    ...(linhas.length ? linhas : ["§7Ninguém ainda."]),
    "",
    "§7Só contam kills em outros jogadores no mundo (minigames, duelos e eventos não). Morreu de queda, lava ou void até 10 s depois de apanhar? A kill é de quem bateu. A mesma dupla vale no máximo 3 vezes por hora.",
    "§8Os mesmos números aparecem no Discord e no site.",
  ].join("\n");
/** @param {number} pos @param {string} nome @param {number} k @param {boolean} eu */
export const LINHA = (pos, nome, k, eu) => `${pos <= 3 ? ["§6", "§f", "§c"][pos - 1] : "§e"}${pos}. ${eu ? "§a" : "§f"}${nome} §7· §f${k}`;
/** @param {number} k @param {number} m @param {number} ms */
export const LINHA_PERFIL = (k, m, ms) => `\n§fPvP: §a${k} kill(s) §7· §c${m} morte(s)${ms > 1 ? ` §7· maior sequência §f${ms}` : ""}`;
/** @param {string[]} linhas */
export const PLACAR = (linhas) => ["§c§l🗡 PLACAR DE KILLS", "§7PvP no mundo", ...(linhas.length ? linhas : ["§7Ninguém ainda."])].join("\n");
/** @param {number} pos @param {string} nome @param {number} k */
export const PLACAR_LINHA = (pos, nome, k) => `${pos <= 3 ? ["§6", "§f", "§c"][pos - 1] : "§e"}${pos}. §f${nome} §7· §f${k}`;
/** @param {number} n @param {boolean} posto */
export const CORPO_STAFF = (n, posto) => `§7Jogadores no placar: §f${n}\n§7Placar flutuante: ${posto ? "§aposto" : "§7não posto"}\n§7Ele aparece onde você estiver, um pouco acima da cabeça, e atualiza sozinho.`;
export const BOTAO_AQUI = "Pôr o placar de kills aqui";
export const BOTAO_TIRAR = "Tirar o placar de kills";
export const POSTO = "Placar de kills posto aqui.";
export const TIRADO = "Placar de kills retirado.";
