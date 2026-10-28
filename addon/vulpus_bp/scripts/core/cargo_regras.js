// @ts-check
// Regra pura da ponte de cargos (Discord → jogo), sem nada do Minecraft: dá para testar em Node puro.

/** Do menor para o maior. */
export const ORDEM_CARGOS = Object.freeze(["helper", "helper_header", "staff", "staff_header"]);

/**
 * O que fazer com a pessoa, dado o cargo que ela tem pelas tags, se a ponte pôs esse cargo e o que o Discord diz.
 * - Discord sem cargo (null): só tira se a própria ponte tinha posto (marcado); cargo dado à mão fica.
 * - Discord com cargo: define, a não ser que a pessoa já tenha um cargo dado à mão igual ou maior (nunca rebaixa à mão).
 * @param {string | null} atual  maior cargo entre as 4 tags (null = nenhuma)
 * @param {boolean} marcado  a tag vulpus:cargo_discord está nela
 * @param {string | null} desejado  o que o Discord manda (null = sem cargo)
 * @returns {"nada" | "definir" | "tirar"}
 */
export function decidir(atual, marcado, desejado) {
  if (desejado === null) return marcado && atual !== null ? "tirar" : "nada";
  if (!ORDEM_CARGOS.includes(desejado)) return "nada";
  if (atual === desejado) return "nada";
  if (atual !== null && !marcado && ORDEM_CARGOS.indexOf(atual) >= ORDEM_CARGOS.indexOf(desejado)) return "nada";
  return "definir";
}
