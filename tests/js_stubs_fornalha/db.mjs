import { world } from "./mc.mjs";

const M = () => globalThis.__f;
export const config = () => M().cfg;
export function lerMundo(chave, padrao) {
  const bruto = world.getDynamicProperty(chave);
  if (typeof bruto !== "string") return padrao;
  try { return JSON.parse(bruto); } catch { return padrao; }
}
export function salvarMundo(chave, valor) {
  if (M().falhaSalvar) return false;
  world.setDynamicProperty(chave, valor === undefined ? undefined : JSON.stringify(valor));
  return true;
}
