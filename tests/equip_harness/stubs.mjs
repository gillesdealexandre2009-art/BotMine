export const T = { tick: 0, intervalos: [], msgs: [], erros: [], sons: [], avisos: [], eventoInv: null, jogadores: [], falharEncanto: false };
const aviso = console.warn;
console.warn = (...a) => T.avisos.push(a.join(" "));
export const system = {
  get currentTick() { return T.tick; },
  runInterval(fn, t = 1) { T.intervalos.push({ fn, t, prox: T.tick + t }); return T.intervalos.length; },
  runTimeout() {},
};
export function avancar(n) {
  for (let i = 0; i < n; i++) {
    T.tick++;
    for (const j of T.intervalos) if (j.prox <= T.tick) { j.prox = T.tick + j.t; try { j.fn(); } catch (e) { T.erros.push(String(e.stack || e)); } }
  }
}
export const EquipmentSlot = { Head: "Head", Chest: "Chest", Legs: "Legs", Feet: "Feet", Offhand: "Offhand", Mainhand: "Mainhand" };
export class ItemStack {
  constructor(typeId, amount = 1) {
    this.typeId = typeId; this.amount = amount; this.nameTag = undefined; this.lockMode = "none"; this.keepOnDeath = false;
    this._lore = []; this._place = []; this._destroy = []; this._props = new Map(); this._enc = []; this._dano = 0;
  }
  getLore() { return [...this._lore]; }
  setLore(l) { this._lore = [...l]; }
  getCanPlaceOn() { return [...this._place]; } setCanPlaceOn(l) { this._place = [...l]; }
  getCanDestroy() { return [...this._destroy]; } setCanDestroy(l) { this._destroy = [...l]; }
  getDynamicPropertyIds() { return [...this._props.keys()]; }
  getDynamicProperty(k) { return this._props.get(k); }
  setDynamicProperty(k, v) { this._props.set(k, v); }
  getComponent(nome) {
    const item = this;
    if (nome === "enchantable") return { getEnchantments: () => item._enc.map((e) => ({ type: { id: e.type.id }, level: e.level })), addEnchantments(l) { if (T.falharEncanto) throw new Error("encanto incompatível"); for (const e of l) item._enc.push({ type: { id: e.type.id }, level: e.level }); } };
    if (nome === "durability") return { maxDurability: 1000, get damage() { return item._dano; }, set damage(v) { item._dano = v; } };
    return undefined;
  }
}
export class Player {}
export const world = {
  getAllPlayers: () => T.jogadores,
  afterEvents: { playerInventoryItemChange: { subscribe(f) { T.eventoInv = f; } }, playerLeave: { subscribe() {} } },
};
export function jogador(nome, { tags = [], dono = false } = {}) {
  const tg = new Set(tags);
  const inv = new Array(36).fill(undefined);
  const container = { size: 36, isValid: true, getItem: (i) => inv[i], setItem: (i, it) => { inv[i] = it; } };
  const eq = {};
  const p = {
    id: "id_" + nome, name: nome, dono, isValid: true, tags: tg, hasTag: (t) => tg.has(t), addTag: (t) => tg.add(t), removeTag: (t) => tg.delete(t), inv,
    getComponent(c) {
      if (c === "inventory") return { container };
      if (c === "equippable") return { getEquipment: (s) => eq[s], setEquipment: (s, it) => { eq[s] = it; } };
      return undefined;
    }, eq,
  };
  T.jogadores.push(p);
  return p;
}
export function peca(id, { dano = 0, nome, lore, encantos = [], amount = 1 } = {}) {
  const it = new ItemStack(id, amount);
  it._dano = dano; if (nome) it.nameTag = nome; if (lore) it.setLore(lore);
  for (const [tipo, nivel] of encantos) it._enc.push({ type: { id: tipo }, level: nivel });
  return it;
}
