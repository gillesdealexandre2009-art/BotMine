const base = new URL("./", import.meta.url).href;
const MAPA = { "@minecraft/server": "stubs.mjs", "../core/db.js": "db.mjs", "../core/util.js": "util.mjs", "../core/efeitos.js": "efeitos.mjs" };
export async function resolve(esp, ctx, prox) {
  if (MAPA[esp] && ctx.parentURL?.includes("/sistemas/masm_")) return { url: base + MAPA[esp], shortCircuit: true };
  return prox(esp, ctx);
}
