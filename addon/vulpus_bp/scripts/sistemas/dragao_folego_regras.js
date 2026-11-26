// @ts-check
// FÔLEGO DO FIM: regras PURAS do poder do conjunto completo da Armadura do Dragão. No End, o sopro do dragão (dano mágico sem atacante, enquanto o
// dragão vive) e os golpes de Endermen e Endermites não machucam: o dano é devolvido logo depois de levado. A API não deixa cancelar o dano antes
// (não há evento "antes do dano" para jogadores), então um golpe que mataria na hora não é evitado. Nunca vale em duelo, minijogo ou espectador.

/** Atacantes cujo golpe o Fôlego do Fim devolve. */
export const ATACANTES_DO_FIM = Object.freeze(["minecraft:enderman", "minecraft:endermite"]);

/**
 * O dano levado é coberto pelo Fôlego do Fim?
 * @param {{ causa: string, atacanteTipo?: string, dragaoVivo: boolean }} d
 */
export function folegoCobre({ causa, atacanteTipo, dragaoVivo }) {
  if (causa === "magic" && !atacanteTipo) return dragaoVivo; // sopro do dragão: nuvem de dano mágico sem dono
  if (causa === "entityAttack" && atacanteTipo) return ATACANTES_DO_FIM.includes(atacanteTipo);
  return false;
}

/** Vida depois de devolver o dano (nunca passa do máximo, nunca negativa). @param {number} vida @param {number} max @param {number} dano */
export function vidaDepois(vida, max, dano) {
  return Math.max(0, Math.min(max, vida + Math.max(0, dano)));
}
