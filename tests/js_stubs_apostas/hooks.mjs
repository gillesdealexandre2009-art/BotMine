// Loader do Node para testar sistemas/apostas.js SEM o Minecraft: troca os módulos que falam com o jogo pelos stubs desta pasta.
// O estado do "mundo falso" fica em globalThis.__sim (criado por sim.mjs). Só o motor das apostas e as regras puras são o código de verdade.
import { pathToFileURL, fileURLToPath } from "node:url";
import path from "node:path";

const AQUI = path.dirname(fileURLToPath(import.meta.url)); // fileURLToPath e NÃO .pathname: o pathname vem com %20 e quebra em pasta com espaço no nome
const stub = (nome) => pathToFileURL(path.join(AQUI, nome)).href;

/** Sufixo do caminho do módulo real -> stub. */
const TROCAS = [
  ["/scripts/core/db.js", "db.mjs"],
  ["/scripts/core/forms.js", "forms.mjs"],
  ["/scripts/core/jogadores.js", "jogadores.mjs"],
  ["/scripts/core/permissoes.js", "permissoes.mjs"],
  ["/scripts/core/util.js", "util.mjs"],
  ["/scripts/sistemas/caudas.js", "caudas.mjs"],
  ["/scripts/sistemas/leilao_armazem.js", "armazem.mjs"],
  ["/scripts/sistemas/log_equipe.js", "log_equipe.mjs"],
  ["/scripts/sistemas/niveis.js", "niveis.mjs"],
  ["/scripts/sistemas/pets_bonus.js", "pets.mjs"],
];

export async function resolve(specifier, context, next) {
  if (specifier === "@minecraft/server") return { url: stub("mc_server.mjs"), shortCircuit: true };
  const r = await next(specifier, context);
  const url = decodeURIComponent(r.url).split("?")[0];
  for (const [sufixo, arquivo] of TROCAS) if (url.endsWith(sufixo)) return { url: stub(arquivo), shortCircuit: true };
  return r;
}
