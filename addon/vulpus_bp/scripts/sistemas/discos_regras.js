// @ts-check
// Discos dos guardiões da masmorra: regras PURAS (sem o jogo), para provar com teste que ninguém ganha o mesmo disco duas vezes.
// Cada andar tem no máximo um disco. Para ligar um disco novo basta uma linha em RECOMPENSAS (e o item em discos_catalogo.js).

/**
 * @typedef {{ andar: number, disco: string }} Recompensa
 * @typedef {{ obtidos: Record<string, number>, pendentes: string[], inseridos: Record<string, number> }} Registro
 */

/** Andar do guardião → id do item do disco. Do andar 1 ao 6 há um disco por guardião. @type {readonly Recompensa[]} */
export const RECOMPENSAS = Object.freeze([
  Object.freeze({ andar: 1, disco: "vulpus:disco_laco_ambar" }),
  Object.freeze({ andar: 2, disco: "vulpus:disco_ecos_cidade" }),
  Object.freeze({ andar: 3, disco: "vulpus:disco_canto_aguas" }),
  Object.freeze({ andar: 4, disco: "vulpus:disco_brisa_timida" }),
  Object.freeze({ andar: 5, disco: "vulpus:disco_ultima_danca" }),
  Object.freeze({ andar: 6, disco: "vulpus:disco_pedido_onix" }),
]);

/** Discos que não caem de guardião: a equipe entrega em eventos e sorteios (/vulpus:discodar). */
export const DISCOS_DE_EVENTO = Object.freeze(["vulpus:disco_flor_rasa", "vulpus:disco_dama_cristal", "vulpus:disco_baka_neon"]);

/** @returns {Registro} */
export const vazio = () => ({ obtidos: {}, pendentes: [], inseridos: {} });

/** Registro vindo do disco, aceitando lixo. @param {any} bruto @returns {Registro} */
export function limpar(bruto) {
  const r = vazio();
  if (bruto && typeof bruto === "object") {
    for (const [id, t] of Object.entries(bruto.obtidos ?? {})) if (typeof t === "number") r.obtidos[id] = t;
    for (const [id, t] of Object.entries(bruto.inseridos ?? {})) if (typeof t === "number") r.inseridos[id] = t;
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
  return { reg: { ...reg, obtidos: { ...reg.obtidos, [disco]: agora } }, entregar: disco };
}

/** O inventário estava cheio: o disco fica guardado para entregar depois. @param {Registro} reg @param {string} disco @returns {Registro} */
export const guardarPendente = (reg, disco) => (reg.pendentes.includes(disco) ? reg : { ...reg, pendentes: [...reg.pendentes, disco] });

/** Entregou um pendente. @param {Registro} reg @param {string} disco @returns {Registro} */
export const baixarPendente = (reg, disco) => ({ ...reg, pendentes: reg.pendentes.filter((d) => d !== disco) });

/** O disco é um dos discos dos guardiões? @param {string} typeId */
export const ehDisco = (typeId) => RECOMPENSAS.some((r) => r.disco === typeId) || DISCOS_DE_EVENTO.includes(typeId);

/**
 * A equipe entrega um disco (evento, sorteio): registra como ganho, sem repetir. Devolve se deve entregar o item.
 * @param {Registro} reg @param {string} disco @param {number} agora
 * @returns {{ reg: Registro, entregar: boolean, motivo: "" | "nao_e_disco" | "ja_tem" }}
 */
export function conceder(reg, disco, agora) {
  if (!ehDisco(disco)) return { reg, entregar: false, motivo: "nao_e_disco" };
  if (reg.obtidos[disco] !== undefined) return { reg, entregar: false, motivo: "ja_tem" };
  return { reg: { ...reg, obtidos: { ...reg.obtidos, [disco]: agora } }, entregar: true, motivo: "" };
}

/**
 * Insere o disco na Jukebox: a música fica liberada para sempre, em qualquer jukebox (uso único: o disco é consumido).
 * Só vale para disco que a pessoa ganhou ao derrotar o guardião (registro de ganhos): disco dado por fora não libera música.
 * @param {Registro} reg @param {string} disco @param {number} agora
 * @returns {{ reg: Registro, ok: boolean, motivo: "" | "nao_e_disco" | "ja_inserido" | "nao_ganhou" }}
 */
export function inserir(reg, disco, agora) {
  if (!ehDisco(disco)) return { reg, ok: false, motivo: "nao_e_disco" };
  if (reg.inseridos[disco] !== undefined) return { reg, ok: false, motivo: "ja_inserido" };
  if (reg.obtidos[disco] === undefined) return { reg, ok: false, motivo: "nao_ganhou" };
  return { reg: { ...reg, inseridos: { ...reg.inseridos, [disco]: agora } }, ok: true, motivo: "" };
}

/** Situação de cada disco para a tela de coleção. @param {Registro} reg @returns {{ disco: string, andar: number, estado: "inserido" | "tem" | "pendente" | "falta" }[]} */
export function colecao(reg) {
  const todos = [...RECOMPENSAS, ...DISCOS_DE_EVENTO.map((disco) => ({ andar: 0, disco }))];
  return todos.map((r) => ({
    disco: r.disco, andar: r.andar,
    estado: reg.inseridos[r.disco] !== undefined ? "inserido" : reg.pendentes.includes(r.disco) ? "pendente" : reg.obtidos[r.disco] !== undefined ? "tem" : "falta",
  }));
}
