const base = new URL("./", import.meta.url).href;
const STUBS = ["/core/comandos.js", "/core/forms.js", "/core/db.js", "/core/jogadores.js", "/core/permissoes.js", "/core/util.js", "/core/efeitos.js", "/textos/leilao.js", "/sistemas/conquistas.js", "/sistemas/duelos.js", "/sistemas/mg_estado.js"];
export async function resolve(esp, ctx, prox) {
  if (!ctx.parentURL?.includes("/vulpus_bp/scripts/")) return prox(esp, ctx);
  if (esp === "@minecraft/server") return { url: base + "stubs.mjs", shortCircuit: true };
  if (esp.startsWith(".")) {
    const alvo = new URL(esp, ctx.parentURL).href;
    if (STUBS.some((s) => alvo.endsWith(s))) return { url: base + "mods.mjs", shortCircuit: true };
  }
  return prox(esp, ctx);
}
