import { T } from "./stubs.mjs";
export const lerMundo = (c, p) => (T.mundo[c] === undefined ? p : JSON.parse(T.mundo[c]));
export const salvarMundo = (c, v) => { if (v === undefined) delete T.mundo[c]; else T.mundo[c] = JSON.stringify(v); return true; };
export const config = () => ({ masmDanoPct: 60 });
