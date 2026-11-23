// @ts-check
// Orientação dos blocos que o jogador coloca. O estado `minecraft:cardinal_direction` guarda para onde o JOGADOR olha, e o desenho dos
// nossos blocos tem a frente voltada para o lado "north" do estado: sem acerto, a frente apontava para onde a pessoa olhava (de costas).
// Aqui a frente passa a ficar virada para quem colocou: troca pelo lado oposto.

/** Blocos com frente (prefixos do identificador depois de "vulpus:"). */
export const PREFIXOS_COM_FRENTE = Object.freeze(["decor_", "forja_", "fornalha_", "maquina_", "jukebox_baixo"]);
const OPOSTO = Object.freeze({ north: "south", south: "north", east: "west", west: "east" });

/** @param {string} dir @returns {string} o lado oposto (ou o mesmo, se não for um lado conhecido) */
export const oposta = (dir) => /** @type {Record<string, string>} */ (OPOSTO)[dir] ?? dir;

/** @param {string} typeId */
export function temFrente(typeId) {
  if (!typeId.startsWith("vulpus:")) return false;
  const nome = typeId.slice("vulpus:".length);
  return PREFIXOS_COM_FRENTE.some((p) => nome.startsWith(p));
}
