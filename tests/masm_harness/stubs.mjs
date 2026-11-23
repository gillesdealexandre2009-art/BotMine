export const T = { tick: 0, q: [], erros: [], blocos: new Map(), efeitos: [], mundo: {}, danos: [], kbs: [], jogadores: [], entidades: [] };
const k = (x, y, z) => `${x},${y},${z}`;
export const tipo = (x, y, z) => T.blocos.get(k(x, y, z)) ?? (y <= 63 ? "minecraft:stone" : "minecraft:air");
export const system = {
  get currentTick() { return T.tick; },
  runTimeout(fn, t = 0) { T.q.push({ at: T.tick + Math.max(0, t), fn }); return T.q.length; },
  runInterval(fn, t = 1) { T.q.push({ at: T.tick + t, fn, every: t }); return T.q.length; },
};
export function avancar(n) {
  for (let i = 0; i < n; i++) {
    T.tick++;
    for (const j of [...T.q]) if (!j.done && j.at <= T.tick) { if (j.every) j.at = T.tick + j.every; else j.done = true; try { j.fn(); } catch (e) { T.erros.push(String(e)); } }
  }
}
const mk = (x, y, z) => ({
  isAir: tipo(x, y, z) === "minecraft:air", isLiquid: false, get typeId() { return tipo(x, y, z); },
  setType(id) { T.blocos.set(k(x, y, z), id); },
});
const dist = (a, b) => Math.hypot(a.x - b.x, a.y - b.y, a.z - b.z);
export const dim = {
  id: "minecraft:overworld",
  getBlock: (p) => mk(Math.floor(p.x), Math.floor(p.y), Math.floor(p.z)),
  getEntities: (o) => T.entidades.concat(T.jogadores).filter((e) => !o?.location || dist(e.location, o.location) <= (o.maxDistance ?? 1e9)),
  getPlayers: (o) => T.jogadores.filter((p) => !o?.location || dist(p.location, o.location) <= (o.maxDistance ?? 1e9)),
};
export const world = { getDimension: () => dim, getAllPlayers: () => T.jogadores };
export class Player {}
export const EntityDamageCause = { entityAttack: "entityAttack" };
export function jogador(id, x, y, z) {
  const p = { id, typeId: "minecraft:player", location: { x, y, z }, dimension: dim, hp: 20, efeitos: [],
    applyDamage(v) { T.danos.push([id, v]); }, applyKnockback(h, v) { T.kbs.push([id, h, v]); this.location = { ...this.location, y: this.location.y + v * 4 }; },
    addEffect(n) { this.efeitos.push(n); }, onScreenDisplay: { setActionBar() {} }, isValid: true };
  T.jogadores.push(p); return p;
}
export function chefe(x, y, z) {
  const tags = new Set();
  const e = { id: "boss1", typeId: "vulpus:m_raposa_mae", location: { x, y, z }, dimension: dim, isValid: true, addTag: (t) => tags.add(t), removeTag: (t) => tags.delete(t), hasTag: (t) => tags.has(t), addEffect() {}, tags };
  T.entidades.push(e); return e;
}
