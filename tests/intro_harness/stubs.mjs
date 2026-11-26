export const T = { tick: 0, q: [], msgs: [], erros: [], mundo: {}, comandos: {}, blqCmd: [], blqTp: [], sons: 0, aneis: 0, jogadores: [], liberados: [], adiadores: [], sonsTocados: [], cmds: [] };
export const system = {
  get currentTick() { return T.tick; },
  runTimeout(fn, t = 0) { T.q.push({ at: T.tick + t, fn }); },
  runInterval(fn, t = 1) { T.q.push({ at: T.tick + t, fn, every: t }); return T.q.length; },
  clearRun(id) { const j = T.q[id - 1]; if (j) j.done = true; },
  beforeEvents: { startup: { subscribe() {} } },
};
export function avancar(n) {
  for (let i = 0; i < n; i++) {
    T.tick++;
    for (const j of [...T.q]) if (!j.done && j.at <= T.tick) { if (j.every) j.at = T.tick + j.every; else j.done = true; try { j.fn(); } catch (e) { T.erros.push(String(e.stack || e)); } }
  }
}
export const dims = { "minecraft:overworld": null, "vulpus:intro": null };
const mkdim = (id) => ({ id, getPlayers: () => T.jogadores.filter((p) => p.dimension.id === id), isChunkLoaded: () => true, fillBlocks() {}, setBlockType() {} });
for (const id of Object.keys(dims)) dims[id] = mkdim(id);
export const world = {
  afterEvents: { playerSpawn: { subscribe(f) { T.spawnIntro = f; } }, worldLoad: { subscribe() {} }, playerLeave: { subscribe(f) { T.leave = f; } }, entitySpawn: { subscribe() {} } },
  getDimension: (id) => { if (!dims[id]) throw new Error("sem dimensão " + id); return dims[id]; },
  getAllPlayers: () => T.jogadores,
  getDefaultSpawnLocation: () => ({ x: 0, y: 70, z: 0 }),
};
export class BlockVolume { constructor() {} }
export const GameMode = { Adventure: "adventure", Survival: "survival", Creative: "creative" };
export function jogador(nome, { dono = false, dim = "minecraft:overworld", x = 0, y = 70, z = 0 } = {}) {
  const tags = new Set();
  const p = { id: "id_" + nome, name: nome, dono, isValid: true, dimension: dims[dim], location: { x, y, z }, tags,
    addTag: (t) => tags.add(t), removeTag: (t) => tags.delete(t), hasTag: (t) => tags.has(t), modo: "survival", getGameMode() { return this.modo; }, setGameMode(m) { this.modo = m; },
    teleport(loc, o = {}) { this.location = { x: loc.x, y: loc.y, z: loc.z }; if (o.dimension) this.dimension = o.dimension; },
    onScreenDisplay: { setActionBar: (t) => T.msgs.push([nome, "barra", t]) }, runCommand(c) { T.cmds.push([nome, c]); } };
  T.jogadores.push(p); return p;
}
