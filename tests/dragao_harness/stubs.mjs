export const T = { tick: 0, q: [], msgs: [], erros: [], mundo: {}, comandos: {}, sons: [], efeitos: [], conquistas: [], jogadores: [], drops: [], listas: [], confirma: true, ev: {}, pendente: null, dragoes: 0 };
export const system = {
  get currentTick() { return T.tick; },
  runTimeout(fn, t = 0) { T.q.push({ at: T.tick + Math.max(0, t), fn }); },
  run(fn) { T.q.push({ at: T.tick, fn }); },
  runInterval(fn, t = 1) { T.q.push({ at: T.tick + t, fn, every: t }); return T.q.length; },
  clearRun() {},
};
export function avancar(n) {
  for (let i = 0; i < n; i++) {
    T.tick++;
    for (const j of [...T.q]) if (!j.done && j.at <= T.tick) { if (j.every) j.at = T.tick + j.every; else j.done = true; try { j.fn(); } catch (e) { T.erros.push(String(e.stack || e)); } }
  }
}
const ev = (nome) => ({ subscribe(f) { (T.ev[nome] ??= []).push(f); } });
export const disparar = (nome, arg) => { for (const f of T.ev[nome] ?? []) f(arg); };
export const world = {
  afterEvents: { entityHurt: ev("entityHurt"), entityDie: ev("entityDie"), playerSpawn: ev("playerSpawn"), playerLeave: ev("playerLeave") },
  beforeEvents: { playerInteractWithBlock: ev("interact"), playerBreakBlock: ev("quebrar"), explosion: ev("explosao") },
  getDimension: (id) => dims[id],
};
export const ItemLockMode = { none: "none", inventory: "inventory", slot: "slot" };
export const EquipmentSlot = { Head: "head", Chest: "chest", Legs: "legs", Feet: "feet", Mainhand: "mainhand" };
export const GameMode = { Survival: "survival", Creative: "creative", Spectator: "spectator", Adventure: "adventure" };
export class Player {}
const MAX = { helmet: 407, chestplate: 592, leggings: 555, boots: 481 };
export class ItemStack {
  constructor(typeId, amount = 1) {
    this.typeId = typeId; this.amount = amount; this.nameTag = undefined; this.lore = []; this.lockMode = "none"; this.keepOnDeath = false;
    this.place = []; this.destroy = []; this.props = new Map(); this.enc = []; this.dano = 0;
    const peca = Object.keys(MAX).find((p) => typeId.endsWith("_" + p));
    this.max = peca ? MAX[peca] : 0;
  }
  clone() { const n = new ItemStack(this.typeId, this.amount); Object.assign(n, { nameTag: this.nameTag, lore: [...this.lore], lockMode: this.lockMode, keepOnDeath: this.keepOnDeath, place: [...this.place], destroy: [...this.destroy], enc: this.enc.map((e) => ({ ...e, type: { ...e.type } })), dano: this.dano, max: this.max }); n.props = new Map(this.props); return n; }
  getLore() { return [...this.lore]; } setLore(l) { this.lore = [...l]; }
  getCanPlaceOn() { return [...this.place]; } setCanPlaceOn(l) { this.place = [...l]; }
  getCanDestroy() { return [...this.destroy]; } setCanDestroy(l) { this.destroy = [...l]; }
  getDynamicPropertyIds() { return [...this.props.keys()]; }
  getDynamicProperty(k) { return this.props.get(k); }
  setDynamicProperty(k, v) { if (v === undefined) this.props.delete(k); else this.props.set(k, v); }
  getComponent(nome) {
    const it = this;
    if (nome === "enchantable") return { getEnchantments: () => it.enc.map((e) => ({ type: { id: e.type.id }, level: e.level })), addEnchantments(l) { for (const e of l) it.enc.push({ type: { id: e.type.id }, level: e.level }); } };
    if (nome === "durability" && it.max) return { get damage() { return it.dano; }, set damage(v) { it.dano = v; }, get maxDurability() { return it.max; } };
    return undefined;
  }
}
export function container(tam = 36) {
  const slots = new Array(tam).fill(undefined);
  return {
    size: tam, slots,
    getItem: (i) => slots[i]?.clone(),
    setItem(i, it) { if (T.falhaSetItem && it && T.falhaSetItem(i, it)) throw new Error("falha simulada"); slots[i] = it ? it.clone() : undefined; },
    addItem(it) { const livre = slots.findIndex((x) => !x); if (livre < 0) return it; slots[livre] = it.clone(); return undefined; },
  };
}
export const dims = {};
export function dimensao(id, { minimo = 0, dragoes = 0 } = {}) {
  const d = { id, heightRange: { min: minimo, max: 256 }, blocos: new Map(), getBlock: (p) => d.blocos.get(`${p.x},${p.y},${p.z}`) ?? undefined, getEntities: (o) => (o?.type === "minecraft:ender_dragon" ? new Array(T.dragoes).fill({}) : []), spawnItem: (it, l) => T.drops.push([it.typeId, l]) };
  dims[id] = d; return d;
}
export function jogador(nome, { dim = "minecraft:overworld", y = 70, dono = false } = {}) {
  const tags = new Set(); const inv = container(); const equip = {};
  const efeitos = new Map();
  const p = { id: "id_" + nome, name: nome, isValid: true, dimension: dims[dim], location: { x: 0, y, z: 0 }, vel: { x: 0, y: 0, z: 0 }, tags, efeitos, estado: { chao: false, pulando: false, agachado: false, correndo: false, voando: false },
    addTag: (t) => tags.add(t), removeTag: (t) => tags.delete(t), hasTag: (t) => tags.has(t),
    getVelocity() { return this.vel; }, get isOnGround() { return this.estado.chao; }, get isJumping() { return this.estado.pulando; }, get isSneaking() { return this.estado.agachado; }, get isSprinting() { return this.estado.correndo; }, get isFlying() { return this.estado.voando; },
    getGameMode() { return this.modo ?? "survival"; },
    addEffect(n, d, o) { efeitos.set(n, { d, ...o, desde: T.tick }); }, removeEffect(n) { efeitos.delete(n); },
    onScreenDisplay: { setActionBar: (t) => T.msgs.push([nome, "barra", t]) },
    getComponent(n) {
      if (n === "inventory") return { container: inv };
      if (n === "equippable") return { getEquipment: (s) => equip[s]?.clone(), setEquipment(s, it) { equip[s] = it ? it.clone() : undefined; } };
      return undefined;
    },
    inv, equip };
  Object.setPrototypeOf(p, Player.prototype);
  T.jogadores.push(p); return p;
}
