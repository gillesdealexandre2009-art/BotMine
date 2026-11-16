// Loader do Node para testar sistemas/fornalha_nether.js SEM o Minecraft. O código de fornalha_nether.js e core/fornalha_regras.js é o de verdade.
import { pathToFileURL, fileURLToPath } from "node:url";
import path from "node:path";

const AQUI = path.dirname(fileURLToPath(import.meta.url)); // fileURLToPath e NÃO .pathname: o pathname vem com %20 e quebra em pasta com espaço no nome
const stub = (nome) => pathToFileURL(path.join(AQUI, nome)).href;

const TROCAS = [
  ["/scripts/core/db.js", "db.mjs"],
  ["/scripts/core/forms.js", "forms.mjs"],
  ["/scripts/core/permissoes.js", "permissoes.mjs"],
  ["/scripts/core/util.js", "util.mjs"],
];

export async function resolve(specifier, context, next) {
  if (specifier === "@minecraft/server") return { url: stub("mc.mjs"), shortCircuit: true };
  const r = await next(specifier, context);
  const url = decodeURIComponent(r.url).split("?")[0];
  for (const [sufixo, arquivo] of TROCAS) if (url.endsWith(sufixo)) return { url: stub(arquivo), shortCircuit: true };
  return r;
}
