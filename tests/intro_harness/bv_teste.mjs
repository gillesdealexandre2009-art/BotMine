import { T, avancar, dims } from "./bv_stubs.mjs";
await import("./bv_mods.mjs");
await import(new URL("../../addon/vulpus_bp/scripts/sistemas/boas_vindas.js", import.meta.url).href);
const ok = (c, m) => { console.log((c ? "OK   " : "FALHA"), m); if (!c) process.exitCode = 1; };
const TAG = "vulpus:chegada_pendente";
let n = 0;
function chega(primeira = true) {
  const tags = new Set();
  const inv = { isValid: true, addItem: () => undefined, getItem: () => undefined, size: 36 };
  const p = { id: "p" + ++n, name: "P" + n, isValid: true, dimension: dims["minecraft:overworld"], location: { x: 0, y: 70, z: 0 }, tags,
    addTag: (t) => tags.add(t), removeTag: (t) => tags.delete(t), hasTag: (t) => tags.has(t), sendMessage() {},
    getComponent: () => ({ container: inv }), onScreenDisplay: { setActionBar() {} }, camera: { fade() {} }, playSound() {} };
  T.jogadores.push(p);
  if (!primeira) T.bv.dados.set(p.id, { primeira: 1, ultimaVez: 1, recebeuItem: true, ajustes: { sons: true } });
  return p;
}
const entrar = (p) => { T.spawn({ player: p, initialSpawn: true }); };
const titulos = (p) => T.bv.titulos.filter((t) => t[0] === p.name).length;
const reset = () => { T.bv.titulos.length = 0; T.bv.prontinho.length = 0; T.bv.iniciar = false; T.bv.devida = false; T.bv.naIntro = false; T.bv.listeners.length === 0 || 0; };
const listener = T.bv.listeners[0];

// A) vínculo obrigatório e sem introdução: nada de boas-vindas enquanto a conta não for vinculada
T.bv.resolvido = false; T.bv.iniciar = false;
const a = chega(); entrar(a); avancar(45);
ok(a.hasTag(TAG) && T.bv.dados.get(a.id).primeira > 0, "1ª entrada: fica marcado como chegada pendente e registra a data");
avancar(300); ok(titulos(a) === 0 && !T.msgs.some((m) => m[0] === a.name && m[2]?.includes("chegou")), "sem vínculo: nenhum título, kit ou aviso (a pessoa não poderia responder)");
T.bv.resolvido = true; avancar(25);
ok(titulos(a) === 1 && !a.hasTag(TAG), "ao vincular a conta: a chegada completa acontece 1 vez e a pendência some");
avancar(100); ok(titulos(a) === 1, "e não se repete");
ok(T.bv.prontinho.includes(a.name), "pede a fala 'Prontinho' da Kiza (só toca para quem fez a introdução)");

// B) vínculo nem obrigatório: acontece na hora
T.bv.resolvido = true; const b = chega(); entrar(b); avancar(45 + 25);
ok(titulos(b) === 1 && !b.hasTag(TAG), "vínculo não obrigatório: a chegada completa vem logo, como antes");

// C) com introdução: a espera só começa ao sair dela
T.bv.resolvido = true; T.bv.iniciar = true; const c = chega(); entrar(c); avancar(45 + 60);
ok(c.hasTag(TAG) && titulos(c) === 0, "com introdução: durante a introdução nada de chegada completa, mesmo com o vínculo resolvido");
T.bv.resolvido = false; listener(c); avancar(100);
ok(titulos(c) === 0, "saiu da introdução mas ainda sem vincular: continua esperando");
T.bv.resolvido = true; avancar(25); ok(titulos(c) === 1 && !c.hasTag(TAG), "vinculou: a chegada completa acontece");

// D) fechou o jogo na tela do código e voltou: a pendência continua valendo
T.bv.iniciar = false; T.bv.resolvido = false;
const d = chega(false); d.addTag(TAG); entrar(d); avancar(45 + 100);
ok(titulos(d) === 0 && d.hasTag(TAG), "voltou sem vincular: segue pendente");
T.bv.resolvido = true; avancar(25); ok(titulos(d) === 1 && !d.hasTag(TAG), "vinculou na volta: recebe a chegada que ficou pendente");

// E) fechou o jogo no meio da introdução: continua nela, sem espera própria
T.bv.naIntro = true; T.bv.resolvido = true;
const e = chega(false); e.addTag(TAG); entrar(e); avancar(45 + 100);
ok(titulos(e) === 0 && e.hasTag(TAG), "voltou no meio da introdução: nada de chegada completa ainda");

// G) a introdução vale, mas o teletransporte foi recusado: NÃO pula a introdução, tenta de novo até conseguir
T.bv.naIntro = false; T.bv.devida = true; T.bv.iniciar = false; T.bv.resolvido = true;
const g = chega(); entrar(g); avancar(45 + 400);
ok(g.hasTag(TAG) && titulos(g) === 0, "teletransporte recusado: continua pendente, sem chegada completa (não pula a introdução)");
T.bv.iniciar = true; avancar(100);
ok(g.hasTag(TAG) && titulos(g) === 0, "na próxima tentativa a introdução leva a pessoa e a chegada completa fica para o fim dela");
T.bv.devida = false; T.bv.iniciar = false;

// F) jogador antigo (sem a tag): nada muda
T.bv.naIntro = false; const f = chega(false); entrar(f); avancar(45 + 100);
ok(titulos(f) === 0 && !f.hasTag(TAG), "jogador antigo não recebe a chegada de novo");
ok(T.erros.length === 0, "nenhum erro registrado" + (T.erros.length ? ": " + T.erros.slice(0, 2).join(" | ") : ""));
