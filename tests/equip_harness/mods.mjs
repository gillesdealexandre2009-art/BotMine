import { T } from "./stubs.mjs";
export const TAG_BOOSTER = "vulpus:booster";
export const ehDono = (p) => !!p?.dono;
export const temSelo = (p) => p.hasTag("vulpus:kitsune");
export const erro = (p, t) => T.msgs.push([p.name, "erro", t]);
export const registrarErro = (n, e) => T.erros.push(n + ": " + e);
export const som = (p, id) => T.sons.push([p.name, id]);
