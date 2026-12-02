// @ts-check
// Combate PvP (regras PURAS): a marca de 30 s que vale só entre JOGADORES. O sistema (sistemas/combate_pvp.js) guarda as marcas e aplica.
//  * Quem dá ou leva dano de outro jogador fica marcado; cada golpe novo reinicia a contagem.
//  * Mob, queda, fogo, afogamento e dano em si mesmo NÃO marcam (nem mantêm a marca).
//  * Anti-abuso (prender alguém só batendo de longe, de vez em quando): se a vítima NÃO revida, a marca dela não passa de TETO_FATOR vezes a
//    duração desde o começo do combate. Combate de verdade (os dois se acertam dentro da janela) não tem teto.

export const TICKS_POR_SEGUNDO = 20;
/** Sem revide, a marca não passa de 4× a duração (30 s → 2 min contados do primeiro golpe). */
export const TETO_FATOR = 4;

/** @typedef {{ inicio: number, ate: number, com: string }} Marca  ticks; com = id de quem acertou/foi acertado por último */
/** @typedef {Map<string, Marca>} Marcas */
/** @typedef {Map<string, number>} Golpes  "agressor>vitima" → tick do último golpe (serve para saber se houve revide) */

/**
 * Segundos que faltam (arredondados para cima); 0 = livre.
 * @param {Marcas} marcas @param {string} id @param {number} agora
 */
export function restanteS(marcas, id, agora) {
  const m = marcas.get(id);
  if (!m || m.ate <= agora) return 0;
  return Math.ceil((m.ate - agora) / TICKS_POR_SEGUNDO);
}

/**
 * Um golpe válido entre dois jogadores. Atualiza as marcas dos dois e devolve quem ENTROU em combate agora (para o aviso de "entrou").
 * `duracaoS` 0 desliga o sistema (nada é marcado).
 * @param {Marcas} marcas @param {Golpes} golpes @param {string} agressor @param {string} vitima @param {number} agora @param {number} duracaoS
 * @returns {{ entraram: string[] }}
 */
export function golpe(marcas, golpes, agressor, vitima, agora, duracaoS) {
  if (!(duracaoS > 0) || !agressor || !vitima || agressor === vitima) return { entraram: [] };
  const duracao = Math.round(duracaoS * TICKS_POR_SEGUNDO);
  const teto = duracao * TETO_FATOR;
  const revide = (golpes.get(`${vitima}>${agressor}`) ?? -Infinity) + duracao > agora;
  golpes.set(`${agressor}>${vitima}`, agora);
  /** @type {string[]} */
  const entraram = [];
  for (const [id, outro] of /** @type {[string, string][]} */ ([[agressor, vitima], [vitima, agressor]])) {
    const atual = marcas.get(id);
    const ativa = !!atual && atual.ate > agora;
    const inicio = ativa && atual ? atual.inicio : agora;
    const limite = revide ? Infinity : inicio + teto;
    const ate = Math.max(ativa && atual ? atual.ate : 0, Math.min(agora + duracao, limite));
    marcas.set(id, { inicio, ate, com: outro });
    if (!ativa) entraram.push(id);
  }
  return { entraram };
}

/**
 * Tira as marcas vencidas (e os golpes velhos) e devolve quem acabou de ficar livre.
 * @param {Marcas} marcas @param {Golpes} golpes @param {number} agora @param {number} duracaoS
 * @returns {string[]}
 */
export function expirar(marcas, golpes, agora, duracaoS) {
  /** @type {string[]} */
  const livres = [];
  for (const [id, m] of marcas) {
    if (m.ate <= agora) {
      marcas.delete(id);
      livres.push(id);
    }
  }
  const janela = Math.round(Math.max(1, duracaoS) * TICKS_POR_SEGUNDO);
  for (const [chave, tick] of golpes) if (tick + janela <= agora) golpes.delete(chave);
  return livres;
}

/**
 * Esquece a pessoa (morreu, saiu do jogo ou entrou numa partida): some a marca dela e os golpes em que ela aparece.
 * @param {Marcas} marcas @param {Golpes} golpes @param {string} id
 */
export function esquecer(marcas, golpes, id) {
  marcas.delete(id);
  for (const chave of [...golpes.keys()]) {
    const [a, b] = chave.split(">");
    if (a === id || b === id) golpes.delete(chave);
  }
}
