// @ts-check
// Bola de fogo de fora não queima base de clã: se uma bola de fogo (ou crânio de wither) de quem não pode construir ali, ou de uma fonte
// sem dono (dispensador, mob), acertar um bloco dentro de uma base, o fogo que ela acender some e quem atirou recebe o aviso de guerra.
// Clã dono, quem tem permissão e clã em guerra declarada passam (a regra é a mesma de quebrar bloco: `bloqueio`).
import { Player, system, world } from "@minecraft/server";
import { SONS } from "../config.js";
import { registrarErro, som } from "../core/util.js";
import * as textos from "../textos/clas.js";
import { claPorId } from "./cla_dados.js";
import { baseEm, bloqueio } from "./cla_terreno.js";

const PROJETEIS = /^minecraft:(?:small_fireball|fireball|dragon_fireball|wither_skull(?:_dangerous)?)$/;
const FOGOS = new Set(["minecraft:fire", "minecraft:soul_fire"]);
const RAIO = 2;
const TICKS_AVISO = 40;
/** @type {Map<string, number>} */
const ultimoAviso = new Map();

/** @param {import("@minecraft/server").Dimension} dim @param {import("@minecraft/server").Vector3} c */
function apagar(dim, c) {
  for (let dx = -RAIO; dx <= RAIO; dx++)
    for (let dy = -RAIO; dy <= RAIO; dy++)
      for (let dz = -RAIO; dz <= RAIO; dz++) {
        const b = dim.getBlock({ x: Math.floor(c.x) + dx, y: Math.floor(c.y) + dy, z: Math.floor(c.z) + dz });
        if (b && FOGOS.has(b.typeId)) b.setType("minecraft:air");
      }
}

world.afterEvents.projectileHitBlock.subscribe((ev) => {
  try {
    const { projectile, dimension } = ev;
    const tipo = projectile.typeId;
    if (!PROJETEIS.test(tipo)) return;
    const local = ev.getBlockHit().block.location;
    const area = baseEm(dimension.id, local.x, local.z);
    if (!area) return;
    const origem = ev.source;
    const atirador = origem instanceof Player ? origem : undefined;
    if (atirador && !bloqueio(atirador, dimension.id, local, "construir")) return; // dono, confiança ou guerra: pode
    const ponto = { x: local.x, y: local.y, z: local.z };
    for (const atraso of [1, 3, 10]) system.runTimeout(() => { try { apagar(dimension, ponto); } catch (e) { registrarErro("Fogo: apagar", e); } }, atraso);
    if (atirador) {
      const agora = system.currentTick;
      if (agora - (ultimoAviso.get(atirador.id) ?? -Infinity) < TICKS_AVISO) return;
      ultimoAviso.set(atirador.id, agora);
      const dona = claPorId(area.claId);
      if (dona) {
        atirador.onScreenDisplay.setActionBar(textos.BASE_PROTEGIDA(dona));
        som(atirador, SONS.erro);
      }
    }
  } catch (e) {
    registrarErro("Fogo: bola de fogo", e);
  }
});

world.afterEvents.playerLeave.subscribe(({ playerId }) => ultimoAviso.delete(playerId));
