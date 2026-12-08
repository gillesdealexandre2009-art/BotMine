const base = new URL("./", import.meta.url).href;
const MAPA = {
  "@minecraft/server": "bv_stubs.mjs", "../config.js": "bv_mods.mjs", "../core/comandos.js": "bv_mods.mjs", "../core/db.js": "bv_mods.mjs",
  "../core/efeitos.js": "bv_mods.mjs", "../core/jogadores.js": "bv_mods.mjs", "../core/ponte_estado.js": "bv_mods.mjs", "../core/tela.js": "bv_mods.mjs",
  "../core/util.js": "bv_mods.mjs", "./caudas.js": "bv_mods.mjs", "./intro_dimensao.js": "bv_mods.mjs", "./novato.js": "bv_mods.mjs",
};
export async function resolve(esp, ctx, prox) {
  if (MAPA[esp] && ctx.parentURL?.endsWith("/sistemas/boas_vindas.js")) return { url: base + MAPA[esp], shortCircuit: true };
  return prox(esp, ctx);
}
