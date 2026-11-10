export const GameMode = { Survival: "Survival", Creative: "Creative", Spectator: "Spectator" };
export const ItemLockMode = { none: "none", slot: "slot", inventory: "inventory" };
export const system = {
  currentTick: 0,
  runInterval(fn, t) { globalThis.__sim.intervalos.push({ fn, t }); return globalThis.__sim.intervalos.length; },
  runTimeout(fn) { globalThis.__sim.pendentes = globalThis.__sim.pendentes ?? []; globalThis.__sim.pendentes.push(fn); return 0; },
};
export const world = {
  afterEvents: {
    playerSpawn: { subscribe: (fn) => globalThis.__sim.ouvintes.playerSpawn.push(fn) },
    worldLoad: { subscribe: (fn) => globalThis.__sim.ouvintes.worldLoad.push(fn) },
  },
};
