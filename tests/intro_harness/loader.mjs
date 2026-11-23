const base = new URL("./", import.meta.url).href;
const MAPA = {
  "@minecraft/server": "stubs.mjs", "../core/comandos.js": "mods.mjs", "../core/db.js": "mods.mjs", "../core/dono.js": "mods.mjs",
  "../core/efeitos.js": "mods.mjs", "../core/permissoes.js": "mods.mjs", "../core/teleporte.js": "mods.mjs", "../core/util.js": "mods.mjs", "../core/ponte_estado.js": "mods.mjs",
  "../textos/dono.js": "mods.mjs", "./spawn.js": "mods.mjs", "./mg_estado.js": "mods.mjs",
};
export async function resolve(esp, ctx, prox) {
  if (MAPA[esp] && ctx.parentURL?.endsWith("/sistemas/intro_dimensao.js")) return { url: base + MAPA[esp], shortCircuit: true };
  return prox(esp, ctx);
}
