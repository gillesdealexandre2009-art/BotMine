// Mundo falso mínimo para rodar sistemas/reis.js e reis_coroa.js no Node.
export const T = { intervalos: [], adiados: [], tick: 0, mensagens: [], entidades: [], dimensoes: {} };
const evento = () => ({ subscribe: () => {} });
export const world = {
  afterEvents: { playerBreakBlock: evento(), playerPlaceBlock: evento(), itemUse: evento(), playerInteractWithBlock: evento(), playerInteractWithEntity: evento(), entityHitEntity: evento(), playerSpawn: evento(), playerLeave: evento(), worldLoad: evento() },
  sendMessage: (t) => T.mensagens.push(t),
  getDimension: (id) => ({ id, getEntities: ({ type }) => T.entidades.filter((e) => e.typeId === type && e.isValid && e.dimension.id === id) }),
};
export const system = {
  get currentTick() { return T.tick; },
  runInterval: (fn, n) => { T.intervalos.push({ fn, n }); return T.intervalos.length; },
  runTimeout: (fn, n) => { T.adiados.push({ fn, n }); return T.adiados.length; },
};
