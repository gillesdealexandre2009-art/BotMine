import { T } from "./stubs.mjs";
export const registrarErro = (n, e) => T.erros.push(n + ": " + e);
export const som = (p, id) => T.sons.push([p.name, id]);
