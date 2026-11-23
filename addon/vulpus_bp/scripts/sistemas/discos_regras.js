// @ts-check
// Discos dos guardiões da masmorra: regras PURAS (sem o jogo), para provar com teste que ninguém ganha o mesmo disco duas vezes.
// Cada andar tem no máximo um disco. Para ligar um disco novo basta uma linha em RECOMPENSAS (e o item em discos_catalogo.js).

/**
 * @typedef {{ andar: number, disco: string }} Recompensa
 * @typedef {{ obtidos: Record<string, number>, pendentes: string[] }} Registro
 */

/** Andar do guardião → id do item do disco. Só os três primeiros andares têm disco por enquanto. @type {readonly Recompensa[]} */
export const RECOMPENSAS = Object.freeze([
  Object.freeze({ andar: 1, disco: "vulpus:disco_laco_ambar" }),
  Object.freeze({ andar: 2, disco: "vulpus:disco_ecos_cidade" }),
  Object.freeze({ andar: 3, disco: "vulpus:disco_canto_aguas" }),
]);

/** @returns {Registro} */
export const vazio = () => ({ obtidos: {}, pendentes: [] });

/** Registro vindo do disco, aceitando lixo. @param {any} bruto @returns {Registro} */
export function limpar(bruto) {
  const r = vazio();
  if (bruto && typeof bruto === "object") {
    for (const [id, t] of Object.entries(bruto.obtidos ?? {})) if (typeof t === "number") r.obtidos[id] = t;
    if (Array.isArray(bruto.pendentes)) r.pendentes = [...new Set(bruto.pendentes.filter((x) => typeof x === "string"))];
  }
  return r;
}

/** @param {number} andar @returns {string} o disco do andar ou "" */
export const discoDoAndar = (andar) => RECOMPENSAS.find((r) => r.andar === andar)?.disco ?? "";

/**
 * Guardião do andar derrotado: devolve o novo registro e o disco a entregar (ou "" se não há ou se a pessoa já ganhou esse disco um dia).
 * O registro é marcado ANTES de entregar: se algo falhar na entrega, o disco vira pendente em vez de ser dado de novo depois.
 * @param {Registro} reg @param {number} andar @param {number} agora
 * @returns {{ reg: Registro, entregar: string }}
 */
export function planejar(reg, andar, agora) {
  const disco = discoDoAndar(andar);
  if (!disco || reg.obtidos[disco] !== undefined) return { reg, entregar: "" };
  return { reg: { obtidos: { ...reg.obtidos, [disco]: agora }, pendentes: reg.pendentes }, entregar: disco };
}

/** O inventário estava cheio: o disco fica guardado para entregar depois. @param {Registro} reg @param {string} disco @returns {Registro} */
export const guardarPendente = (reg, disco) => (reg.pendentes.includes(disco) ? reg : { obtidos: reg.obtidos, pendentes: [...reg.pendentes, disco] });

/** Entregou um pendente. @param {Registro} reg @param {string} disco @returns {Registro} */
export const baixarPendente = (reg, disco) => ({ obtidos: reg.obtidos, pendentes: reg.pendentes.filter((d) => d !== disco) });

/** Situação de cada disco para a tela de coleção. @param {Registro} reg @returns {{ disco: string, andar: number, estado: "tem" | "pendente" | "falta" }[]} */
export function colecao(reg) {
  return RECOMPENSAS.map((r) => ({ disco: r.disco, andar: r.andar, estado: reg.pendentes.includes(r.disco) ? "pendente" : reg.obtidos[r.disco] !== undefined ? "tem" : "falta" }));
}
