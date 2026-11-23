import { T } from "./stubs.mjs";
export const registrarComando = (def, fn) => { T.comandos[def.nome] = { def, fn }; };
export const lerMundo = (c, p) => (T.mundo[c] === undefined ? p : JSON.parse(T.mundo[c]));
export const salvarMundo = (c, v) => { if (v === undefined) delete T.mundo[c]; else T.mundo[c] = JSON.stringify(v); return true; };
export const online = () => T.jogadores;
export const ehStaff = (p) => !!p?.staff;
export const erro = (p, t) => T.msgs.push([p.name, "erro", t]);
export const msg = (p, t) => T.msgs.push([p.name, "msg", t]);
export const ok = (p, t) => T.msgs.push([p.name, "ok", t]);
export const registrarErro = (n, e) => T.erros.push(n + ": " + e);
export const som = (p, id) => T.sons.push([p.name, id]);
export const emitir = (d, id) => T.efeitos.push(id);
export const ENCANTO = (id, n) => `${id} ${n}`;
export const darConquista = (p, id) => { T.conquistas.push([typeof p === "string" ? p : p.name, id]); return true; };
export const emDuelo = (p) => !!p.noDuelo;
export const emMinigame = (p) => !!p.noMinigame;
export class Lista {
  constructor(t) { this.botoes = []; T.listas.push(this); this.titulo = t; }
  texto() { return this; }
  botao(txt, icone, acao) { this.botoes.push({ txt, acao }); return this; }
  async abrir() { return true; }
}
export async function confirmar() { return T.confirma; }
