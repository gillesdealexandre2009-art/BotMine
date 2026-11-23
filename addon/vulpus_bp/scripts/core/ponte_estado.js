// @ts-check
// Estado compartilhado entre o vínculo (sistemas/vinculo.js) e a ponte do chat (sistemas/ponte_chat.js), sem import circular.
// O pack da ponte e o do chat (betas, que veem o chat antes de sair) leem a TAG para calar quem está com a tela preta.

/** Tag de quem está com a tela preta esperando ligar a conta. Os packs de chat conferem esta tag (mantenha igual lá). */
export const TAG_TRAVADO = "vulpus:travado";

/** Ids de quem está com a tela preta esperando ligar a conta. @type {Set<string>} */
export const travados = new Set();

/** @param {import("@minecraft/server").Player} p */
export function marcarTravado(p) {
  travados.add(p.id);
  try {
    if (!p.hasTag(TAG_TRAVADO)) p.addTag(TAG_TRAVADO);
  } catch {
    /* sem tag, só o estado em memória vale */
  }
}

/** @param {import("@minecraft/server").Player} p */
export function desmarcarTravado(p) {
  travados.delete(p.id);
  try {
    if (p.hasTag(TAG_TRAVADO)) p.removeTag(TAG_TRAVADO);
  } catch {
    /* jogador saindo */
  }
}

// ---- ligação entre o vínculo e quem precisa saber dele (sem import circular)

/** @type {((p: import("@minecraft/server").Player) => boolean) | null} */
let verificadorDeVinculo = null;
/** @type {((p: import("@minecraft/server").Player) => boolean)[]} */
const adiadores = [];

/** O sistema do vínculo diz como saber se a pessoa já está resolvida (ligada, ou a obrigatoriedade está desligada). @param {(p: import("@minecraft/server").Player) => boolean} fn */
export function definirVerificadorDeVinculo(fn) {
  verificadorDeVinculo = fn;
}

/**
 * O vínculo desta pessoa já foi resolvido (conta ligada, ou o vínculo não é obrigatório agora)? Quem espera a pessoa poder conversar
 * (boas-vindas, anúncio de novato) usa isto. Sem o sistema do vínculo carregado, vale como resolvido.
 * @param {import("@minecraft/server").Player} p
 */
export function vinculoResolvido(p) {
  try {
    return verificadorDeVinculo ? verificadorDeVinculo(p) : true;
  } catch {
    return true;
  }
}

/** Outro sistema (a introdução) pede para o vínculo NÃO travar a pessoa por enquanto. @param {(p: import("@minecraft/server").Player) => boolean} fn */
export function adiarVinculoSe(fn) {
  adiadores.push(fn);
}

/** Alguém pediu para adiar o travamento desta pessoa? @param {import("@minecraft/server").Player} p */
export function vinculoAdiado(p) {
  return adiadores.some((f) => {
    try {
      return f(p);
    } catch {
      return false;
    }
  });
}

/**
 * Tag de quem entrou pela primeira vez e ainda não recebeu a chegada completa (título, kit, anúncio). Sai quando a conta é vinculada
 * (sistemas/boas_vindas.js). Os "primeiros passos" (sistemas/novato.js) esperam a tag sair.
 */
export const TAG_CHEGADA_PENDENTE = "vulpus:chegada_pendente";
