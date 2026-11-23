import * as base from "./stubs.mjs";
export * from "./stubs.mjs";
export class ItemStack { constructor(id, n) { this.typeId = id; this.n = n; } setLore() {} }
export const ItemLockMode = { inventory: "inventory" };
// o addon só precisa do evento de entrada
base.world.afterEvents.playerSpawn = { subscribe(f) { base.T.spawn = f; } };
