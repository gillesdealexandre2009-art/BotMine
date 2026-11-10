// Loader do Node para testar sistemas/molduras.js SEM o Minecraft: troca os módulos que falam com o jogo pelos stubs desta pasta.
// Só molduras.js e core/moldura_regras.js são o código de verdade; o mundo (blocos, entidades, itens, jogador) é simulado em mc.mjs.
import { pathToFileURL } from "node:url";
import path from "node:path";

const AQUI = path.dirname(new URL(import.meta.url).pathname.replace(/^\/([A-Za-z]:)/, "$1"));
const stub = (nome) => pathToFileURL(path.join(AQUI, nome)).href;

const TROCAS = [
  ["/scripts/core/db.js", "db.mjs"],
  ["/scripts/core/permissoes.js", "permissoes.mjs"],
  ["/scripts/core/util.js", "util.mjs"],
  ["/scripts/sistemas/cla_terreno.js", "terreno.mjs"],
  ["/scripts/sistemas/lobby.js", "lobby.mjs"],
];

export async function resolve(specifier, context, next) {
  if (specifier === "@minecraft/server") return { url: stub("mc.mjs"), shortCircuit: true };
  const r = await next(specifier, context);
  const url = decodeURIComponent(r.url).split("?")[0];
  for (const [sufixo, arquivo] of TROCAS) if (url.endsWith(sufixo)) return { url: stub(arquivo), shortCircuit: true };
  return r;
}
