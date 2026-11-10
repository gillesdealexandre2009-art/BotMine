// Hook de resolução do Node: troca os módulos do Minecraft e do projeto, quando importados por sistemas/observadores.js, pelo mundo falso (stubs.mjs).
const MAPA = new Set(["@minecraft/server", "../core/db.js", "../core/dono.js", "../core/forms.js", "../core/permissoes.js", "../core/jogadores.js", "../core/arg_zona.js", "../core/util.js", "../config.js", "./lobby.js", "./mg_estado.js", "./duelos.js"]);
const STUBS = new URL("./stubs.mjs", import.meta.url).href;

export async function resolve(especificador, contexto, proximo) {
  if (contexto.parentURL?.endsWith("/sistemas/observadores.js") && MAPA.has(especificador)) return { url: STUBS, shortCircuit: true };
  return proximo(especificador, contexto);
}
