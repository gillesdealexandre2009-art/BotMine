// @ts-check
// Regras puras (sem o jogo) das TORRES DO END: onde ficam as 10, onde a torre é colocada e quais cristais são "do jogo" (para trocar pelos nossos).
// O módulo sistemas/end_torres.js usa isto; os testes rodam isto direto no Node.

/** Os 10 pilares do End no jogo normal: círculo de raio 42 ao redor de (0, 0), um a cada 36° (x = floor(42·cos), z = floor(42·sin)).
 *  [A CONFIRMAR no servidor: o comando /vulpus:torres centros lista onde os cristais do jogo estão de verdade.] */
export const CENTROS_PADRAO = Array.from({ length: 10 }, (_, i) => {
  const a = (i * 36 * Math.PI) / 180;
  return { x: Math.floor(42 * Math.cos(a)), z: Math.floor(42 * Math.sin(a)) };
});

/** Distância horizontal máxima (blocos) entre um cristal e o centro de uma torre para contar como "o cristal dela". */
export const RAIO_CRISTAL = 3;

/** @typedef {{ sx: number, sy: number, sz: number, baseY: number }} ConfigTorre */

/** Canto mínimo onde a estrutura é colocada para o centro dela cair em (x, z) do centro. */
export function origemDaTorre(/** @type {{x:number,z:number}} */ c, /** @type {ConfigTorre} */ cfg) {
  return { x: c.x - Math.floor(cfg.sx / 2), y: cfg.baseY, z: c.z - Math.floor(cfg.sz / 2) };
}

/** Onde o cristal da torre fica: no meio do bloco central, em cima do último bloco da torre. */
export function posicaoDoCristal(/** @type {{x:number,z:number}} */ c, /** @type {ConfigTorre} */ cfg) {
  return { x: c.x + 0.5, y: cfg.baseY + cfg.sy, z: c.z + 0.5 };
}

/** Que torre (índice) está debaixo desse ponto, ou -1. */
export function torreDoPonto(/** @type {{x:number,z:number}[]} */ centros, /** @type {number} */ x, /** @type {number} */ z) {
  let melhor = -1;
  let md = RAIO_CRISTAL + 0.01;
  centros.forEach((c, i) => {
    const d = Math.hypot(c.x + 0.5 - x, c.z + 0.5 - z);
    if (d < md) {
      md = d;
      melhor = i;
    }
  });
  return melhor;
}

/** Cristal que está no pilar de uma torre MAS na altura errada (é o do jogo, recriado na altura do pilar antigo): deve sair. */
export function cristalDeForaDeLugar(/** @type {{x:number,z:number}[]} */ centros, /** @type {ConfigTorre} */ cfg, /** @type {{x:number,y:number,z:number}} */ pos) {
  if (torreDoPonto(centros, pos.x, pos.z) < 0) return false;
  return Math.abs(pos.y - (cfg.baseY + cfg.sy)) > 1.5;
}

/** Confere o tamanho salvo (a torre precisa ter largura e comprimento ímpares para ter um bloco central). Devolve o motivo do problema ou "". */
export function conferirTamanho(/** @type {number} */ sx, /** @type {number} */ sy, /** @type {number} */ sz) {
  if (![sx, sy, sz].every((n) => Number.isInteger(n) && n > 0)) return "tamanho inválido";
  if (sx > 64 || sz > 64 || sy > 256) return "a torre passa de 64x256x64 (limite de uma estrutura)";
  if (sx % 2 === 0 || sz % 2 === 0) return "a largura e o comprimento precisam ser ímpares (para a torre ter um bloco no centro)";
  return "";
}
