const base = new URL("./", import.meta.url).href;
const MAPA = { "@minecraft/server": "stubs.mjs", "../core/util.js": "util.mjs" };
export async function resolve(esp, ctx, prox) {
  if (MAPA[esp] && ctx.parentURL?.endsWith("/sistemas/tridente.js")) return { url: base + MAPA[esp], shortCircuit: true };
  return prox(esp, ctx);
}
