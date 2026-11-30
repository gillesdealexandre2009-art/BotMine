export const T = { tick: 0, intervalos: [], timeouts: [], erros: [], sons: [], ev: {}, jogadores: [], entidades: [], itensNoChao: [] };
export const system = {
  get currentTick() { return T.tick; },
  runInterval(fn, t = 1) { T.intervalos.push({ fn, t, prox: T.tick + t }); return T.intervalos.length; },
  runTimeout(fn, t = 0) { T.timeouts.push({ fn, quando: T.tick + t }); },
};
export function avancar(n) {
  for (let i = 0; i < n; i++) {
    T.tick++;
    for (const j of T.intervalos) if (j.prox <= T.tick) { j.prox = T.tick + j.t; try { j.fn(); } catch (e) { T.erros.push(String(e.stack || e)); } }
    for (const t of [...T.timeouts]) if (t.quando <= T.tick) { T.timeouts.splice(T.timeouts.indexOf(t), 1); try { t.fn(); } catch (e) { T.erros.push(String(e.stack || e)); } }
  }
}
export const GameMode = { Creative: "Creative", Survival: "Survival" };
export const EnchantmentTypes = { get: (id) => ({ id }) };
export class ItemStack {
  constructor(typeId, amount = 1) { this.typeId = typeId; this.amount = amount; this.nameTag = undefined; this.lockMode = "none"; this.keepOnDeath = false; this._lore = []; this._enc = []; this._dano = 0; }
  getLore() { return [...this._lore]; }
  setLore(l) { this._lore = [...l]; }
  getComponent(nome) {
    const item = this;
    if (nome === "enchantable") return { getEnchantments: () => item._enc.map((e) => ({ type: { id: e.type.id }, level: e.level })), addEnchantment(e) { item._enc.push({ type: { id: e.type.id }, level: e.level }); } };
    if (nome === "durability") return { maxDurability: 250, get damage() { return item._dano; }, set damage(v) { item._dano = v; } };
    return undefined;
  }
}
function dimensao(nome) {
  return {
    id: nome,
    spawnEntity(id, pos) { return novaEntidade(id, pos, this); },
    spawnItem(it, pos) { T.itensNoChao.push({ it, pos }); },
    getEntities: ({ type }) => T.entidades.filter((e) => e.valida && e.typeId === type && e.dimension.id === nome),
  };
}
const DIMS = { overworld: dimensao("overworld"), nether: dimensao("nether"), the_end: dimensao("the_end") };
function novaEntidade(id, pos, dimension) {
  const props = new Map();
  const e = {
    typeId: id.split("<")[0], spawnId: id, location: pos, dimension, valida: true, tiros: [],
    get isValid() { return this.valida; },
    remove() { this.valida = false; },
    getDynamicProperty: (k) => props.get(k),
    setDynamicProperty: (k, v) => props.set(k, v),
    getComponent(c) {
      if (c !== "minecraft:projectile") return undefined;
      const ent = this;
      return { owner: undefined, shoot(v) { ent.tiros.push(v); } };
    },
  };
  T.entidades.push(e);
  return e;
}
export const world = {
  getAllPlayers: () => T.jogadores.filter((p) => p.isValid),
  getDimension: (n) => DIMS[n],
  afterEvents: Object.fromEntries(["itemStartUse", "itemReleaseUse", "playerLeave", "projectileHitEntity", "projectileHitBlock"].map((n) => [n, { subscribe(f) { T.ev[n] = f; } }])),
};
export function jogador(nome, { criativo = false } = {}) {
  const inv = new Array(36).fill(undefined);
  let cheio = false;
  const container = {
    size: 36, getItem: (i) => inv[i], setItem: (i, it) => { inv[i] = it; },
    addItem(it) { if (cheio) return it; const k = inv.findIndex((x) => !x); if (k < 0) return it; inv[k] = it; return undefined; },
  };
  const p = {
    id: "id_" + nome, name: nome, isValid: true, selectedSlotIndex: 0, inv, location: { x: 0, y: 64, z: 0 }, dimension: DIMS.overworld,
    getComponent: (c) => (c === "inventory" ? { container } : undefined),
    getGameMode: () => (criativo ? "Creative" : "Survival"),
    getViewDirection: () => ({ x: 0, y: 0, z: 1 }),
    getHeadLocation: () => ({ x: 0, y: 65.6, z: 0 }),
    encher() { cheio = true; },
  };
  T.jogadores.push(p);
  return p;
}
export function tridente(id, { dano = 0, nome, lore, encantos = [] } = {}) {
  const it = new ItemStack(id, 1);
  it._dano = dano;
  if (nome) it.nameTag = nome;
  if (lore) it.setLore(lore);
  for (const [tipo, nivel] of encantos) it._enc.push({ type: { id: tipo }, level: nivel });
  return it;
}
