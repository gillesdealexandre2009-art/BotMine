export const infoNivel = (alvo) => ({ nivel: globalThis.__sim.niveis.get(typeof alvo === "string" ? alvo : alvo.id) ?? 1 });
