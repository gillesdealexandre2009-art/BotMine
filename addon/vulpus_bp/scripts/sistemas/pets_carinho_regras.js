// @ts-check
// Carinho nos pets: regras PURAS (sistemas/pets.js aplica no jogo). É só enfeite: nenhuma Cauda, XP, bônus ou item muda com o carinho,
// então não há o que explorar; a espera por pet só evita encher a tela de partículas.

/** Espera entre dois carinhos no mesmo pet (ticks). */
export const ESPERA_CARINHO_TICKS = 4 * 20;

/**
 * Pode fazer carinho agora? `ultimo` é o tick do último carinho neste pet (undefined = nunca).
 * @param {number | undefined} ultimo @param {number} agora @param {number} [espera]
 */
export function podeAcariciar(ultimo, agora, espera = ESPERA_CARINHO_TICKS) {
  return ultimo === undefined || agora - ultimo >= espera || agora < ultimo;
}

/**
 * Escolhe uma frase do carinho sem repetir a anterior (se houver mais de uma).
 * @param {number} total quantas frases existem @param {number} anterior índice da última dita (-1 = nenhuma) @param {() => number} aleatorio de 0 a 1
 */
export function proximaFrase(total, anterior, aleatorio) {
  if (total <= 1) return 0;
  let i = Math.floor(aleatorio() * total) % total;
  if (i === anterior) i = (i + 1) % total;
  return i;
}
