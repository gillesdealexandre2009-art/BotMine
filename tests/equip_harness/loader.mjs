const base = new URL("./", import.meta.url).href;
const MAPA = { "@minecraft/server": "stubs.mjs", "../config.js": "mods.mjs", "../core/dono.js": "mods.mjs", "../core/util.js": "mods.mjs", "./kitsune.js": "mods.mjs" };
export async function resolve(esp, ctx, prox) {
  if (MAPA[esp] && ctx.parentURL?.endsWith("/sistemas/equip_exclusivo.js")) return { url: base + MAPA[esp], shortCircuit: true };
  return prox(esp, ctx);
}
