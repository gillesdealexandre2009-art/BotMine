const base = new URL("./", import.meta.url).href;
const MAPA = {
  "@minecraft/server": "stubs.mjs", "../core/comandos.js": "mods.mjs", "../core/jogadores.js": "mods.mjs", "../core/ponte_cliente.js": "mods.mjs",
  "../core/util.js": "mods.mjs", "../core/visual.js": "mods.mjs", "./cla_dados.js": "mods.mjs", "./identidade.js": "mods.mjs",
};
export async function resolve(esp, ctx, prox) {
  const pai = ctx.parentURL ?? "";
  if (MAPA[esp] && (pai.endsWith("/sistemas/reis.js") || pai.endsWith("/sistemas/reis_coroa.js"))) return { url: base + MAPA[esp], shortCircuit: true };
  return prox(esp, ctx);
}
