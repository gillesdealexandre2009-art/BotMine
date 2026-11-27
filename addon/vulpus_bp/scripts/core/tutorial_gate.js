// @ts-check
// Ponte do tutorial (a "cela" do novato): quem precisa saber se a pessoa ainda está trancada no tutorial (rtp.js, menu.js) e quem avisa de
// um feito (mao_esquerda.js) conversa por aqui, sem importar o sistema do novato (evita ciclo de módulos).

/** @typedef {import("@minecraft/server").Player} Player */

/** Tag que faz o Dono ou alguém da equipe ser tratado como jogador COMUM na introdução e na cela (para testar a chegada de novatos). */
export const TAG_TESTE_NOVATO = "vulpus:teste_novato";

/** @type {((p: Player) => boolean)[]} */
const bloqueios = [];
/** @type {Map<string, Set<string>>} id da pessoa -> feitos avisados nesta sessão ("esq", "feira"...) */
const marcos = new Map();

/** O sistema do novato registra aqui a regra "esta pessoa está trancada no tutorial". @param {(p: Player) => boolean} fn */
export function registrarTrancaTutorial(fn) {
  bloqueios.push(fn);
}

/** Esta pessoa está trancada no tutorial (não pode sair do lobby nem usar o menu inteiro)? @param {Player} p */
export function trancadaNoTutorial(p) {
  return bloqueios.some((fn) => {
    try {
      return fn(p);
    } catch {
      return false;
    }
  });
}

/** Avisa que a pessoa fez algo que conta para uma missão. @param {Player} p @param {string} chave */
export function marcarFeito(p, chave) {
  let s = marcos.get(p.id);
  if (!s) marcos.set(p.id, (s = new Set()));
  s.add(chave);
}

/** @param {string} id @param {string} chave */
export function fezMarco(id, chave) {
  return marcos.get(id)?.has(chave) === true;
}

/** @param {string} id */
export function esquecerMarcos(id) {
  marcos.delete(id);
}
