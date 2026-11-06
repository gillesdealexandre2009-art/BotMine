// @ts-check
// Ferramenta de desenvolvimento (só console): exporta as construções da oficina do Arcade para o log, em texto, para o Claude regerar o
// .mcstructure a partir do que o dono reformou em jogo. Uso (no console do servidor): scriptevent vulpus:exportar <nome>
// Nomes: portal_arcade | ilha_pessoal | skybound_hub | arcade_hub. Cada linha do log começa com [EXP]. Não faz nada no jogo.
import { system, world } from "@minecraft/server";
import { registrarErro } from "../core/util.js";

/** Caixas salvas da oficina (canto mínimo e tamanho), na dimensão vulpus:arcade. */
const CAIXAS = Object.freeze({
  portal_arcade: { x: 190, y: 90, z: -10, sx: 35, sy: 42, sz: 27 },
  ilha_pessoal: { x: 250, y: 90, z: -10, sx: 45, sy: 54, sz: 49 },
  skybound_hub: { x: 320, y: 90, z: -10, sx: 64, sy: 71, sz: 63 },
  arcade_hub: { x: 429, y: 90, z: -1, sx: 63, sy: 50, sz: 63 },
});

const LINHA = 3000;

/** @param {string} nome @param {string} texto */
const saida = (nome, texto) => console.warn(`[EXP]|${nome}|${texto}`);

/** @param {string} nome */
async function exportar(nome) {
  const c = /** @type {any} */ (CAIXAS)[nome];
  if (!c) return console.warn(`[EXP] nome desconhecido: ${nome}`);
  const dim = world.getDimension("vulpus:arcade");
  const area = `exp_${nome}`;
  const gerente = world.tickingAreaManager;
  try {
    if (!gerente.getTickingArea(area)) await gerente.createTickingArea(area, { dimension: dim, from: { x: c.x, y: c.y, z: c.z }, to: { x: c.x + c.sx, y: c.y + c.sy, z: c.z + c.sz } });
  } catch (e) {
    registrarErro("Exportar: área", e);
  }
  saida(nome, `H|${c.x}|${c.y}|${c.z}|${c.sx}|${c.sy}|${c.sz}`);
  /** @type {Map<string, number>} */
  const paleta = new Map();
  /** @type {string[]} */
  const nomes = [];
  const indiceDe = (/** @type {import("@minecraft/server").BlockPermutation} */ perm) => {
    const chave = `${perm.type.id}|${JSON.stringify(perm.getAllStates())}`;
    let i = paleta.get(chave);
    if (i === undefined) {
      i = nomes.length;
      paleta.set(chave, i);
      nomes.push(chave);
    }
    return i;
  };
  let anterior = -1;
  let cont = 0;
  let buffer = "";
  let n = 0;
  const despejar = (/** @type {boolean} */ forcar) => {
    if (buffer.length >= LINHA || (forcar && buffer)) {
      saida(nome, `R|${n++}|${buffer}`);
      buffer = "";
    }
  };
  await new Promise((resolver) => {
    system.runJob(
      (function* () {
        for (let x = 0; x < c.sx; x++) {
          for (let y = 0; y < c.sy; y++) {
            for (let z = 0; z < c.sz; z++) {
              let i = 0;
              try {
                const b = dim.getBlock({ x: c.x + x, y: c.y + y, z: c.z + z });
                i = b ? indiceDe(b.permutation) : -1;
              } catch {
                i = -1;
              }
              if (i === anterior) cont++;
              else {
                if (anterior !== -2 && cont > 0) {
                  buffer += `${anterior}:${cont};`;
                  despejar(false);
                }
                anterior = i;
                cont = 1;
              }
            }
          }
          yield;
        }
        buffer += `${anterior}:${cont};`;
        despejar(true);
        resolver(undefined);
      })(),
    );
  });
  for (let i = 0; i < nomes.length; i += 40) saida(nome, `P|${i}|${JSON.stringify(nomes.slice(i, i + 40))}`);
  saida(nome, "FIM");
  try {
    gerente.removeTickingArea(area);
  } catch {
    // já removida
  }
}

system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id !== "vulpus:exportar") return;
  exportar(ev.message.trim()).catch((e) => registrarErro("Exportar", e));
});
