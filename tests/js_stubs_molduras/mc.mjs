// Mundo falso mínimo para molduras.js: dimensão, blocos, entidades de exibição, itens e jogador. NÃO é o Minecraft: só deixa o código de verdade rodar
// e permite injetar falhas (setEquipment que não grava, remove() que lança, inventário cheio...).
const M = () => globalThis.__m;

export class ItemStack {
  constructor(typeId, amount = 1) {
    this.typeId = typeId;
    this.amount = amount;
    this.nameTag = "";
    this.lore = [];
    this.dano = 0;
    this.enc = [];
    this.marca = undefined; // "dado extra" (propriedade dinâmica) que só o item original tem: some em qualquer cópia empobrecida
  }
  getLore() { return this.lore; }
  setLore(l) { this.lore = l ?? []; }
  clone() {
    const c = new ItemStack(this.typeId, this.amount);
    c.nameTag = this.nameTag; c.lore = [...this.lore]; c.dano = this.dano; c.enc = this.enc.map((e) => ({ ...e })); c.marca = this.marca;
    return c;
  }
  getComponent(nome) {
    if (nome === "minecraft:enchantable") return { getEnchantments: () => this.enc.map((e) => ({ type: { id: e.id }, level: e.level })), addEnchantment: (e) => this.enc.push({ id: e.type.id, level: e.level }) };
    if (nome === "minecraft:durability") return { get damage() { return 0; }, set damage(v) {}, maxDurability: 1000 };
    return undefined;
  }
}
export class EnchantmentType { constructor(id) { this.id = id; } }
export const BlockPermutation = { resolve: (id, estados) => ({ id, estados }) };
export const EquipmentSlot = { Head: "Head", Chest: "Chest", Legs: "Legs", Feet: "Feet", Offhand: "Offhand", Mainhand: "Mainhand" };
export const GameMode = { Survival: "Survival", Creative: "Creative", Spectator: "Spectator" };
export class Player {}

export const system = {
  currentTick: 0,
  run: (fn) => fn(), // síncrono: o código de verdade também roda tudo no mesmo tick
  runInterval(fn, t) { M().intervalos.push({ fn, t }); return 1; },
  runTimeout(fn) { fn(); return 0; },
};

export const world = {
  afterEvents: {
    playerPlaceBlock: { subscribe: (fn) => (M().ouvintes.colocar = fn) },
    playerBreakBlock: { subscribe: (fn) => (M().ouvintes.quebrar = fn) },
  },
  beforeEvents: { playerInteractWithBlock: { subscribe: (fn) => (M().ouvintes.interagir = fn) } },
  getDimension: (nome) => (nome === M().dim.id ? M().dim : { id: nome, getEntities: () => [], getBlock: () => undefined, isChunkLoaded: () => true }),
};

const dist = (a, b) => Math.hypot(a.x - b.x, a.y - b.y, a.z - b.z);

export class Entidade {
  constructor(tipo, loc) {
    this.typeId = tipo; this.location = { ...loc }; this.valida = true; this.props = new Map(); this.rot = { x: 0, y: 0 };
    this.slot = undefined; this.modoEscrita = "ok"; this.removeLanca = false;
    const dono = this;
    this.eq = {
      getEquipment: (s) => (s === "Mainhand" ? dono.slot?.clone() : undefined),
      setEquipment(s, item) {
        if (s !== "Mainhand") return false;
        if (item !== undefined) {
          if (dono.modoEscrita === "false") return false;
          if (dono.modoEscrita === "silencio") return true; // diz que gravou, mas NÃO gravou
        }
        dono.slot = item?.clone();
        return true;
      },
    };
  }
  get isValid() { return this.valida; }
  getComponent(n) { return n === "minecraft:equippable" ? this.eq : undefined; }
  getProperty(k) { return this.props.get(k); }
  setProperty(k, v) { this.props.set(k, v); }
  setRotation(r) { this.rot = r; }
  getRotation() { return this.rot; }
  teleport(loc) { this.location = { ...loc }; }
  remove() { if (this.removeLanca) throw new Error("remove falhou"); this.valida = false; }
}

export function novaDimensao() {
  const dim = {
    id: "minecraft:overworld",
    getEntities({ type, location, maxDistance } = {}) {
      return M().entidades.filter((e) => e.valida && (!type || e.typeId === type) && (!location || dist(e.location, location) <= maxDistance));
    },
    spawnEntity(tipo, loc) { const e = new Entidade(tipo, loc); M().entidades.push(e); return e; },
    spawnItem(item, loc) { M().drops.push({ item: item.clone(), loc }); return {}; },
    getBlock(p) {
      const k = `${Math.floor(p.x)}|${Math.floor(p.y)}|${Math.floor(p.z)}`;
      // posição sem bloco = AR (o jogo só devolve undefined se o chunk não está carregado)
      return M().blocos.get(k) ?? { typeId: "minecraft:air", location: { x: Math.floor(p.x), y: Math.floor(p.y), z: Math.floor(p.z) }, dimension: dim, isAir: true, isLiquid: false, isValid: true };
    },
    isChunkLoaded: () => true,
  };
  return dim;
}

export function novoBloco(dim, tipo, x, y, z, face = "north") {
  const estados = { "minecraft:block_face": face, "minecraft:cardinal_direction": "north", "vulpus:cheia": false };
  const b = {
    typeId: tipo, location: { x, y, z }, dimension: dim, isAir: false, isLiquid: false, isValid: true,
    permutation: { getState: (n) => estados[n], withState: (n, v) => ({ withState: null, estados: { ...estados, [n]: v } }) },
    setPermutation(p) { Object.assign(estados, p.estados ?? {}); },
    setType(t) { b.typeId = t; },
    estados,
  };
  M().blocos.set(`${x}|${y}|${z}`, b);
  return b;
}

/** Jogador falso: o slot 0 do container é a mão (o Mainhand é o slot selecionado, como no jogo). */
export function novoJogador(dim, nome = "Ana") {
  const slots = new Array(36).fill(undefined);
  const container = {
    size: 36,
    getItem: (i) => slots[i]?.clone(),
    setItem: (i, it) => { slots[i] = it?.clone(); },
    addItem(item) {
      let resto = item.clone();
      for (let i = 0; i < 36 && resto.amount > 0; i++) { // empilha em pilhas iguais
        const s = slots[i];
        if (s && s.typeId === resto.typeId && s.nameTag === resto.nameTag && s.amount < 64) { const n = Math.min(64 - s.amount, resto.amount); s.amount += n; resto.amount -= n; }
      }
      for (let i = 0; i < 36 && resto.amount > 0; i++) if (!slots[i]) { slots[i] = resto.clone(); resto.amount = 0; }
      return resto.amount > 0 ? resto : undefined;
    },
    slots,
  };
  const armadura = new Map();
  const eq = {
    getEquipment: (s) => (s === "Mainhand" ? slots[0]?.clone() : armadura.get(s)?.clone()),
    setEquipment(s, it) { if (s === "Mainhand") slots[0] = it?.clone(); else armadura.set(s, it?.clone()); return true; },
  };
  const p = {
    name: nome, isValid: true, isSneaking: false, location: { x: 10, y: 64, z: 14 }, dimension: dim, modo: "Survival",
    getGameMode: () => p.modo,
    getComponent: (n) => (n === "minecraft:inventory" ? { container } : n === "minecraft:equippable" ? eq : undefined),
    container,
  };
  return p;
}

export const itemDe = (tipo, qtd = 1, extra = {}) => Object.assign(new ItemStack(tipo, qtd), extra);
