// Mundo falso mínimo para sistemas/fornalha_nether.js (NÃO é o Minecraft): dimensão com blocos, propriedades dinâmicas do mundo, jogadores e itens.
const M = () => globalThis.__f;

export class ItemStack {
  constructor(typeId, amount = 1) { this.typeId = typeId; this.amount = amount; this.nameTag = undefined; this.lore = []; this.maxAmount = 64; }
  getLore() { return this.lore; }
  clone() { const c = new ItemStack(this.typeId, this.amount); c.nameTag = this.nameTag; c.lore = [...this.lore]; return c; }
  getComponent() { return undefined; }
}
export const EquipmentSlot = { Mainhand: "Mainhand" };
export const EntityDamageCause = { contact: "contact" };

export const system = {
  run: (fn) => fn(),
  runInterval(fn, t) { M().intervalos.push({ fn, t }); return 1; },
};

export const world = {
  afterEvents: {
    playerPlaceBlock: { subscribe: (fn) => (M().ouvintes.colocar = fn) },
    playerBreakBlock: { subscribe: (fn) => (M().ouvintes.quebrar = fn) },
    blockExplode: { subscribe: (fn) => (M().ouvintes.explodir = fn) },
  },
  beforeEvents: { playerInteractWithBlock: { subscribe: (fn) => (M().ouvintes.interagir = fn) } },
  getDimension: (id) => M().dim(id),
  getAllPlayers: () => [...M().jogadores],
  getDynamicProperty: (k) => M().props.get(k),
  setDynamicProperty(k, v) { if (v === undefined) M().props.delete(k); else M().props.set(k, v); },
};

export function novaDimensao(id = "minecraft:overworld") {
  return {
    id,
    getBlock(p) {
      const k = `${Math.floor(p.x)}|${Math.floor(p.y)}|${Math.floor(p.z)}`;
      if (M().naoCarregado.has(k)) return undefined;
      return M().blocos.get(k) ?? { typeId: "minecraft:air", location: { x: p.x, y: p.y, z: p.z }, dimension: this, isAir: true };
    },
    spawnItem(item, loc) { M().drops.push({ id: item.typeId, qtd: item.amount, loc: { ...loc } }); return {}; },
    getEntities: () => [],
    spawnParticle() {},
  };
}

export function novoBloco(dim, tipo, x, y, z, acesa = true) {
  const estados = { "vulpus:acesa": acesa };
  const b = {
    typeId: tipo, location: { x, y, z }, dimension: dim, isAir: false,
    permutation: { getState: (n) => estados[n], withState: (n, v) => ({ estados: { ...estados, [n]: v } }) },
    setPermutation(p) { Object.assign(estados, p.estados ?? {}); },
    setType(t) { b.typeId = t; },
  };
  M().blocos.set(`${x}|${y}|${z}`, b);
  return b;
}

/** Jogador falso com inventário de 36 slots. */
export function novoJogador(dim, id = "p1", nome = "Ana") {
  const slots = new Array(36).fill(undefined);
  const container = {
    size: 36,
    getItem: (i) => slots[i]?.clone(),
    setItem: (i, it) => { slots[i] = it?.clone(); },
    addItem(item) {
      if (M().inventarioLanca) throw new Error("inventário indisponível");
      let resto = item.clone();
      for (let i = 0; i < 36 && resto.amount > 0; i++) {
        const s = slots[i];
        if (s && s.typeId === resto.typeId && s.amount < 64) { const n = Math.min(64 - s.amount, resto.amount); s.amount += n; resto.amount -= n; }
      }
      for (let i = 0; i < 36 && resto.amount > 0; i++) if (!slots[i]) { slots[i] = resto.clone(); resto.amount = 0; }
      return resto.amount > 0 ? resto : undefined;
    },
    slots,
  };
  const p = {
    id, name: nome, isValid: true, isSneaking: false, typeId: "minecraft:player", location: { x: 5, y: 64, z: 5 }, dimension: dim, staff: false, xp: 0,
    getGameMode: () => "survival",
    getComponent: (n) => (n === "minecraft:inventory" ? { container } : undefined),
    playSound() {}, addExperience(n) { p.xp += n; return n; },
    container,
  };
  M().jogadores.push(p);
  return p;
}
