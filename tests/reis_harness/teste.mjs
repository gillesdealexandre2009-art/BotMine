// THE THREE CROWNS no addon: atividade/AFK, tags, marca do nameTag, abate, /king e a coroa cosmética. Mundo falso (stubs.mjs).
import { T } from "./stubs.mjs";
import { R } from "./mods.mjs";

const SCRIPTS = "../../addon/vulpus_bp/scripts/sistemas/";
const reis = await import(SCRIPTS + "reis.js");
const coroa = await import(SCRIPTS + "reis_coroa.js");
const mg = await import(SCRIPTS + "mg_estado.js");

let falhas = 0;
const ok = (cond, nome) => { if (!cond) { falhas++; console.log("FALHA:", nome); } };
const igual = (a, b, nome) => ok(JSON.stringify(a) === JSON.stringify(b), `${nome}: ${JSON.stringify(a)} != ${JSON.stringify(b)}`);

function jogador(nome, dim = "minecraft:overworld") {
  const tags = new Set();
  const p = {
    id: "id_" + nome, name: nome, isValid: true, recebidas: [], tags,
    dimension: { id: dim, spawnEntity: (tipo, loc) => novaEntidade(tipo, loc, p.dimension) },
    location: { x: 10, y: 64, z: 10 }, getRotation: () => ({ x: 0, y: 90 }), getVelocity: () => ({ x: 0, y: 0, z: 0 }),
    isSneaking: false, isSleeping: false, isSwimming: false, isGliding: false, isEmoting: false,
    getTags: () => [...tags], hasTag: (t) => tags.has(t), addTag: (t) => tags.add(t), removeTag: (t) => tags.delete(t),
    sendMessage: (t) => p.recebidas.push(t),
  };
  R.jogadores.push(p);
  return p;
}
let seq = 0;
function novaEntidade(tipo, loc, dimension) {
  const props = {};
  const e = { id: "e" + ++seq, typeId: tipo, isValid: true, dimension, loc, rot: null, props, teleports: 0,
    getProperty: (k) => props[k], setProperty: (k, v) => { props[k] = v; },
    teleport: (l, o) => { e.loc = l; e.rot = o?.rotation; e.teleports++; }, remove: () => { e.isValid = false; } };
  T.entidades.push(e);
  return e;
}
const rodar = (n) => { for (const i of T.intervalos) if (i.n === n) i.fn(); };
const tickAdiante = (t) => { T.tick += t; };
const estadoBot = (extra = {}) => ({
  v: 1, cfg: { ligado: 1, afk_s: 300, coroas: 1, particulas: 1 },
  reis: { overworld: { n: "Ana", desde: 1, s: 7200 }, nether: { n: "Ana", desde: 1, s: 3600 }, end: null },
  top: { overworld: [{ n: "Ana", s: 7200 }, { n: "Beto", s: 600 }], nether: [], end: [] }, hist: [{ d: "end", n: "Caio", dur: 5400 }], avisos: [], ...extra,
});

// ---------- atividade e AFK
const ana = jogador("Ana");
const beto = jogador("Beto", "minecraft:nether");
const lia = jogador("Lia", "vulpus:minigames");
const gabi = jogador("Gabi", "minecraft:the_end");
igual(reis.dimsAtivos(R.jogadores), {}, "ninguém ativo antes de qualquer atividade");
rodar(20); // a "pose" de cada um é nova: todos contam como ativos
igual(reis.dimsAtivos(R.jogadores), { Ana: "overworld", Beto: "nether", Gabi: "end" }, "ativos por dimensão (minigame fica de fora)");
tickAdiante(20 * 301);
igual(reis.dimsAtivos(R.jogadores), {}, "parado por mais de 300 s = AFK, não soma");
beto.location = { x: 11, y: 64, z: 10 };
rodar(20);
igual(reis.dimsAtivos(R.jogadores), { Beto: "nether" }, "andar volta a contar");
mg.marcarDentro(beto.id);
igual(reis.dimsAtivos(R.jogadores), {}, "em minigame não conta");
mg.marcarFora(beto.id);

// ---------- estado do bot: tag, marca, anúncios
ok(!reis.reisDe(ana).length, "sem estado ainda: ninguém é rei");
reis.aplicarReis(estadoBot({ avisos: ["§6UMA NOVA ERA COMECA!"] }));
igual(reis.reisDe(ana), ["overworld", "nether"], "Ana é rei de duas dimensões");
ok(ana.tags.has("vulpus:rei:on"), "tag do chat vulpus:rei:on");
ok(!beto.getTags().some((t) => t.startsWith("vulpus:rei:")), "quem não é rei não tem a tag");
igual(T.mensagens, ["§6UMA NOVA ERA COMECA!"], "aviso de coroação vai ao chat de todos");
ok(R.atualizacoes >= 1, "o nameTag foi redesenhado");
const marca = R.marcas[0](ana);
ok(marca.includes("REI") && marca.includes("OVERWORLD") && marca.includes("NETHER"), "marca do nameTag: " + marca);
ok(!/[♛👑]/.test(marca + ana.getTags().join("")), "nada de caractere de coroa Unicode no jogo");
igual(R.marcas[0](beto), "", "quem não é rei fica sem marca");

reis.aplicarReis(estadoBot({ reis: { overworld: { n: "Beto", desde: 2, s: 9000 }, nether: { n: "Ana", desde: 1, s: 3700 }, end: null } }));
ok(ana.tags.has("vulpus:rei:n") && !ana.tags.has("vulpus:rei:on"), "perdeu o Overworld: a tag vira só Nether");
ok(beto.tags.has("vulpus:rei:o"), "Beto virou rei do Overworld");
reis.aplicarReis(estadoBot({ cfg: { ligado: 0, afk_s: 300, coroas: 1, particulas: 1 } }));
ok(![...ana.tags].some((t) => t.startsWith("vulpus:rei:")), "sistema desligado: tags saem");
reis.aplicarReis(estadoBot());

// ---------- abate
R.chamadas.length = 0;
const vit = jogador("Vitima");
const mataFora = jogador("Valentao");
R.clas[ana.id] = { id: "c1" };
R.clas[vit.id] = { id: "c1" };
await reis.notificarAbate(ana, vit);
igual(R.chamadas.length, 0, "mesmo clã: o jogo nem avisa o bot");
await reis.notificarAbate(ana, ana);
igual(R.chamadas.length, 0, "suicídio não conta");
mg.marcarDentro(mataFora.id);
await reis.notificarAbate(mataFora, ana);
igual(R.chamadas.length, 0, "minigame não conta");
mg.marcarFora(mataFora.id);
const noMg = jogador("Duelista", "vulpus:duelos");
await reis.notificarAbate(noMg, ana);
igual(R.chamadas.length, 0, "dimensão vulpus: (duelo) não conta");
R.respostaAbate = { status: 200, corpo: { ok: true, avisos: ["§eA COROA MUDOU DE MAOS!"] } };
let pediu = 0;
reis.registrarAtualizador(() => { pediu++; });
T.mensagens.length = 0;
await reis.notificarAbate(mataFora, ana);
igual(R.chamadas, [["POST", "/mc/reis/abate", { matador: "Valentao", vitima: "Ana" }]], "abate válido vai ao bot");
igual(T.mensagens, ["§eA COROA MUDOU DE MAOS!"], "aviso do roubo vai ao chat");
igual(pediu, 1, "pede o status na hora para ver o novo rei");
R.respostaAbate = { status: 500, corpo: undefined };
await reis.notificarAbate(mataFora, ana); // bot fora do ar: não quebra
ok(R.erros.length === 0, "erros: " + R.erros.join(";"));

// ---------- /king
const k = R.comandos.king.fn;
k(ana, [undefined]);
ok(ana.recebidas.some((l) => l.includes("Overworld") && l.includes("Ana")), "/king lista os reis");
ok(ana.recebidas.some((l) => l.includes("Você é rei")), "/king diz que a Ana é rei");
ana.recebidas.length = 0;
k(ana, ["top"]);
ok(ana.recebidas.some((l) => l.includes("Beto")), "/king top mostra o top 3");
ana.recebidas.length = 0;
k(ana, ["histórico"]);
ok(ana.recebidas.some((l) => l.includes("Caio")), "/king historico mostra os reinados");
ok(typeof R.comandos.rei?.fn === "function", "alias /rei");

// ---------- coroa cosmética
for (const e of T.entidades) e.isValid = false;
T.entidades.length = 0;
rodar(1);
const coroas = () => T.entidades.filter((e) => e.isValid && e.typeId === "vulpus:coroa_rei");
igual(coroas().length, 1, "uma coroa para Ana (a única que é rei e está ativa em dimensão do mundo)");
const c = coroas()[0];
igual(c.props["vulpus:dim"], 0, "Ana está no Overworld: coroa verde (0)");
ok(c.loc.y > ana.location.y + 1.7 && c.loc.y < ana.location.y + 2.2, "coroa sobre a cabeça: y=" + c.loc.y);
igual(c.rot, { x: 0, y: 90 }, "a coroa olha para onde o rei olha");
ana.isSneaking = true;
rodar(1);
ok(c.loc.y < ana.location.y + 1.9, "agachado a coroa desce");
ana.isSneaking = false;
ana.isSleeping = true;
rodar(1);
igual(c.props["vulpus:oculto"], true, "dormindo a coroa some");
ana.isSleeping = false;
rodar(1);
igual(c.props["vulpus:oculto"], false, "acordou: volta");
ana.dimension = { ...ana.dimension, id: "minecraft:nether" };
rodar(1);
ok(!c.isValid && coroas().length === 1 && coroas()[0].props["vulpus:dim"] === 1, "mudou de dimensão: coroa nova do Nether (1)");
ana.dimension = { ...ana.dimension, id: "vulpus:minigames" };
rodar(1);
igual(coroas().length, 0, "em minigame não leva a coroa");
ana.dimension = { ...ana.dimension, id: "minecraft:overworld" };
rodar(1);
const orfa = novaEntidade("vulpus:coroa_rei", { x: 0, y: 0, z: 0 }, ana.dimension);
rodar(100);
ok(!orfa.isValid, "coroa sem dono é removida na varredura");
ok(coroas().length === 1, "a coroa da Ana continua");
reis.aplicarReis(estadoBot({ reis: { overworld: { n: "Beto", desde: 2, s: 9000 }, nether: null, end: null } }));
rodar(1);
igual(coroas().filter((e) => e.dimension.id === "minecraft:overworld").length, 0, "Ana perdeu os dois tronos: some a coroa dela");
reis.aplicarReis(estadoBot({ cfg: { ligado: 1, afk_s: 300, coroas: 0, particulas: 1 }, reis: { overworld: { n: "Beto", desde: 2, s: 9000 }, nether: null, end: null } }));
beto.dimension = { ...beto.dimension, id: "minecraft:overworld" };
rodar(1);
igual(coroas().length, 0, "coroas desligadas no ajuste: ninguém usa");

console.log(falhas ? `${falhas} falha(s)` : "tudo certo");
process.exit(falhas ? 1 : 0);
