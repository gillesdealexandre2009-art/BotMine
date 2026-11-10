// Cenários do sistema de Observadores contra o mundo falso (stubs.mjs). Imprime um JSON com o que aconteceu; quem confere é o teste em Python.
// Rode com FACE=mundo para o faceLocation em coordenadas do mundo (o padrão é RELATIVO ao bloco, como o d.ts 2.10 documenta): o sistema não pode
// depender de nenhum dos dois.
import { register } from "node:module";

register("./loader.mjs", import.meta.url);
const S = await import("./stubs.mjs");
const { mundo, avancar, novoJogador, arvore, parede, blocoTipo, tarefasAtivas } = S;
if (process.env.SEED) Math.random = semente(Number(process.env.SEED)); // sorteios do sistema reproduzíveis
const OBS = await import(new URL("../../addon/vulpus_bp/scripts/sistemas/observadores.js", import.meta.url).href);

function semente(a) { return function () { a |= 0; a = (a + 0x6d2b79f5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }

// ---- verificador independente (não usa o código do sistema): amostra o segmento de 2 em 2 cm
function bloqueio(o, p) {
  const d = Math.hypot(p.x - o.x, p.y - o.y, p.z - o.z);
  const n = Math.ceil(d / 0.02);
  let folhas = 0, ultimaFolha = "";
  for (let i = 1; i < n; i++) {
    const t = i / n;
    const x = Math.floor(o.x + (p.x - o.x) * t), y = Math.floor(o.y + (p.y - o.y) * t), z = Math.floor(o.z + (p.z - o.z) * t);
    const tipo = blocoTipo(x, y, z);
    if (tipo === "minecraft:air") continue;
    if (tipo.endsWith("leaves")) { const k = `${x},${y},${z}`; if (k !== ultimaFolha) { folhas++; ultimaFolha = k; } continue; }
    return 2;
  }
  return folhas >= 3 ? 2 : folhas; // 3 ou mais folhas bloqueiam de vez (mesma regra do sistema)
}
/** Linha livre de verdade? A amostragem de 2 cm pode passar raspando no canto de um bloco (uma fresta de 1 cm que ninguém enxerga a 50 blocos): só conta
 * como livre se também ficar livre com o ponto de destino deslocado 1,5 cm para os lados e para cima/baixo. */
function livreRobusto(o, p) {
  if (bloqueio(o, p) >= 2) return false;
  const d = Math.hypot(p.x - o.x, p.y - o.y, p.z - o.z) || 1;
  const ux = (p.x - o.x) / d, uz = (p.z - o.z) / d;
  const hx = -uz, hz = ux; // perpendicular horizontal
  for (const [a, b] of [[0.015, 0], [-0.015, 0], [0, 0.015], [0, -0.015]]) {
    if (bloqueio(o, { x: p.x + hx * a, y: p.y + b, z: p.z + hz * a }) >= 2) return false;
  }
  return true;
}
function podeVer(j, ent, cone = 80) {
  const olho = j.getHeadLocation(), dir = j.getViewDirection();
  const cab = { x: ent.location.x, y: ent.location.y + 1.62, z: ent.location.z };
  const v = { x: cab.x - olho.x, y: cab.y - olho.y, z: cab.z - olho.z };
  const m = Math.hypot(v.x, v.y, v.z);
  const ang = (Math.acos(Math.max(-1, Math.min(1, (dir.x * v.x + dir.y * v.y + dir.z * v.z) / m))) * 180) / Math.PI;
  // mais rigoroso que o sistema: 3 alturas x 5 posições laterais, amostragem de 2 cm
  const dx = ent.location.x - olho.x, dz = ent.location.z - olho.z, nn = Math.hypot(dx, dz) || 1;
  let livre = false;
  for (const lado of [0, -0.3, -0.15, 0.15, 0.3]) for (const h of [1.7, 1.0, 0.2]) {
    if (!livre && livreRobusto(olho, { x: ent.location.x - (dz / nn) * lado, y: ent.location.y + h, z: ent.location.z + (dx / nn) * lado })) livre = true;
  }
  const longe = Math.hypot(ent.location.x - j.location.x, ent.location.z - j.location.z) >= 110; // último recurso documentado: longe demais para distinguir
  return { ang, visivel: ang <= cone && livre && !longe, livre, longe };
}
/** Quem (de TODOS os jogadores do mundo) poderia ver a entidade agora? */
function quemVe(ent) {
  return mundo.jogadores.filter((j) => j.isValid && j.dimension === ent.dimension && podeVer(j, ent).visivel).map((j) => j.name);
}
function olharPara(j, ent) {
  const olho = j.getHeadLocation();
  const dx = ent.location.x - olho.x, dz = ent.location.z - olho.z, dy = ent.location.y + 1.62 - olho.y;
  j.rot = { x: (-Math.atan2(dy, Math.hypot(dx, dz)) * 180) / Math.PI, y: (Math.atan2(-dx, dz) * 180) / Math.PI };
}

function reiniciar() {
  mundo.aoRemover = null; mundo.aoTeleportar = null; mundo.aoTick = null;
  for (const e of [...mundo.entidades]) e.isValid = false;
  mundo.entidades = []; mundo.jogadores = []; mundo.blocos.clear(); mundo.props = {}; mundo.cfg = {}; mundo.erros = []; mundo.mensagens = []; mundo.registrados = [];
  OBS.reiniciarObservadoresParaTeste();
}
function limparEntidades() {
  mundo.aoRemover = null; mundo.aoTeleportar = null; mundo.aoTick = null;
  OBS.reiniciarObservadoresParaTeste();
  for (const e of [...mundo.entidades]) e.isValid = false;
  mundo.entidades = []; mundo.jogadores = []; mundo.erros = []; mundo.mensagens = [];
}

function montarArvores(seed, n = 260, cx = 0, cz = 0) {
  const r = semente(seed);
  for (let i = 0; i < n; i++) {
    const ang = r() * Math.PI * 2, d = 14 + r() * 40;
    arvore(cx + Math.round(Math.sin(ang) * d), cz + Math.round(Math.cos(ang) * d), 5 + Math.floor(r() * 3));
  }
}

/**
 * Roda um cenário: `agir(tick, jogador, entidade|undefined, todos)` controla os jogadores a cada tick; `aoCriar(j, ent)` cria os outros jogadores depois
 * que a figura existe. Regra conferida em CADA remoção: ninguém (nenhum jogador) pode estar vendo a figura.
 */
function rodar({ nome, jogadorPos = [0, 64, 0, 0], abertoOk = false, maxTicks = 4000, agir, aoCriar, aoFinal }) {
  limparEntidades();
  const j = novoJogador("Tester", ...jogadorPos);
  const reg = { nome, criou: null, timeline: [], remocoes: [], atravessou: 0, erros: [], ticks: 0, orfaMax: 0 };
  mundo.aoRemover = (e) => {
    if (e.typeId !== "vulpus:vulto") return;
    const quem = quemVe(e);
    reg.remocoes.push({ tick: mundo.tick, visivelNoMomento: quem.length > 0, quemVe: quem });
  };
  mundo.aoTeleportar = (e, de, para) => {
    if (e.typeId !== "vulpus:vulto") return;
    const pe = blocoTipo(Math.floor(para.x), Math.floor(para.y + 0.5), Math.floor(para.z));
    const cab = blocoTipo(Math.floor(para.x), Math.floor(para.y + 1.5), Math.floor(para.z));
    if (pe !== "minecraft:air" || cab !== "minecraft:air") reg.atravessou++;
  };
  const criou = OBS.criarObservador(j, { abertoOk });
  reg.criou = criou;
  if (!criou.ok) return reg;
  const ent = () => mundo.entidades.find((e) => e.typeId === "vulpus:vulto");
  aoCriar?.(j, ent(), reg);
  const inicio = mundo.tick;
  let ultimo = "";
  mundo.aoTick = () => {
    const t = mundo.tick - inicio;
    agir?.(t, j, ent(), mundo.jogadores);
    if (t % 10 === 0) {
      const st = OBS.statusObservadores();
      reg.orfaMax = Math.max(reg.orfaMax, st.orfas);
      const e = st.estados[0] ?? "(nenhum)";
      if (e !== ultimo) { reg.timeline.push([t, e]); ultimo = e; }
    }
    if (process.env.DEPURAR && t % 400 === 0) console.error(nome, t, JSON.stringify(OBS.depurarObservadores()[0]));
  };
  for (let i = 0; i < maxTicks; i++) {
    avancar(1);
    reg.ticks = i + 1;
    if (!ent()) break;
  }
  mundo.aoTick = null;
  reg.vivoNoFim = !!ent();
  reg.ativosNoFim = OBS.statusObservadores().ativos;
  reg.erros = [...mundo.erros];
  aoFinal?.(reg, j, ent());
  return reg;
}

/** Terreno com árvores sorteado até a figura conseguir nascer (alguns terrenos não têm lugar bom). */
function comTerreno(seeds, fn, valido = () => true) {
  let r;
  for (const seed of seeds) {
    reiniciar();
    montarArvores(seed);
    r = fn();
    if (r.criou.ok && valido(r)) break;
  }
  return r;
}

/** Posições (relativas à figura) onde um segundo jogador costuma ter a figura à vista; a primeira em que o verificador independente confirma vale. */
const POSICOES_B = [[28, 6], [-28, 6], [6, 28], [6, -28], [20, 20], [-20, -20], [35, 0], [0, 35], [-45, 5], [12, 8], [-12, 8], [0, -30]];
function observadorQueVe(nome, ent, reg) {
  for (const [dx, dz] of POSICOES_B) {
    const q = observadorParado(nome, ent, dx, dz);
    if (podeVer(q, ent).visivel) { if (reg) reg.bVe = true; return q; }
    q.isValid = false;
    mundo.jogadores = mundo.jogadores.filter((x) => x.isValid);
  }
  if (reg) reg.bVe = false;
  return null;
}

/** Um segundo jogador parado a `dist` blocos da figura, olhando para ela o tempo todo. */
function observadorParado(nome, ent, dx, dz) {
  const q = novoJogador(nome, ent.location.x + dx, 64, ent.location.z + dz, 0);
  olharPara(q, ent);
  return q;
}

avancar(70); // a varredura inicial do sistema (tick 60) roda antes dos cenários
const out = {};

// A) árvores: o jogador encara a figura sem parar; ela deve fugir para trás de uma cobertura e só então sumir
out.arvores = [];
for (const seed of [1, 2, 3, 4, 5, 6]) {
  reiniciar();
  montarArvores(seed);
  out.arvores.push(rodar({
    nome: `arvores-${seed}`,
    agir: (t, j, e) => { if (e && t > 60) olharPara(j, e); },
  }));
}

// B) campo aberto, sem nenhuma cobertura: ela agacha em vez de sumir à vista. Depois que o jogador desvia o olhar ela se afasta andando; se o
// jogador não sair do lugar, o prazo de vida a manda embora (corre para longe) e some só longe demais ou fora da vista
out.aberto = (() => {
  reiniciar(); // sem nenhuma árvore ou parede
  let desviouEm = -1;
  const r = rodar({
    nome: "aberto",
    abertoOk: true,
    maxTicks: 12000,
    agir: (t, j, e) => {
      if (!e) return;
      if (t > 60 && t < 1500) olharPara(j, e);
      if (t === 1500) { j.rot = { x: 0, y: j.rot.y + 180 }; desviouEm = t; }
    },
  });
  r.desviouEm = desviouEm;
  return r;
})();

// C) aproximação: o jogador anda em direção à figura (que estava escondida atrás dele); ela reage pela distância, sem ser encarada
out.aproxima = comTerreno([11, 12, 13, 14, 15, 16], () => rodar({
  nome: "aproxima",
  maxTicks: 3500,
  agir: (t, j, e) => {
    if (!e) return;
    if (t < 40) return;
    // vira de costas para ela e só anda na direção dela
    const dx = e.location.x - j.location.x, dz = e.location.z - j.location.z, d = Math.hypot(dx, dz);
    j.rot = { x: 0, y: ((Math.atan2(-dx, dz) * 180) / Math.PI) + 180 };
    if (d > 5) { j.location = { x: j.location.x + (dx / d) * 0.25, y: 64, z: j.location.z + (dz / d) * 0.25 }; }
  },
}));

// D) o jogador sai: a figura some na hora (ninguém mais por perto) e o cérebro desliga (sem laços sobrando)
let jd, rd;
const basal = (() => { reiniciar(); return tarefasAtivas(); })();
for (const seed of [21, 22, 23, 24, 25]) {
  reiniciar();
  montarArvores(seed);
  jd = novoJogador("Saiu", 0, 64, 0, 0);
  rd = OBS.criarObservador(jd, {});
  if (rd.ok) break;
}
const antes = { criou: rd.ok, tarefas: tarefasAtivas(), entidades: mundo.entidades.length };
jd.isValid = false;
for (const h of mundo.handlers.playerLeave) h({ playerId: jd.id });
out.saiu = { antes, depois: { entidades: mundo.entidades.filter((e) => e.typeId === "vulpus:vulto").length, tarefas: tarefasAtivas(), basal } };

// E) limites: dono dispara contra vários; teto global e um por jogador; "encerrar todos" só tira o que ninguém vê (o resto sai sozinho, escondido)
let dono, alvos, resp;
for (const seed of [31, 32, 33, 34, 35]) {
  reiniciar();
  montarArvores(seed, 700);
  dono = novoJogador("Dono", 0, 64, 0, 0);
  alvos = [novoJogador("A", 5, 64, 5), novoJogador("B", -5, 64, 5), novoJogador("C", 5, 64, -5), novoJogador("D", -5, 64, -5)];
  resp = alvos.map((a) => OBS.chamarObservador(dono, a));
  if (resp.filter((r) => r.ok).length >= 3) break;
  OBS.reiniciarObservadoresParaTeste();
  for (const e of [...mundo.entidades]) e.remove();
}
const repetido = OBS.chamarObservador(dono, alvos[0]);
const ativosAntes = OBS.statusObservadores().ativos;
const enc = OBS.encerrarObservadores();
out.limites = { oks: resp.map((r) => r.ok), textos: resp.map((r) => r.texto.slice(0, 40)), repetido: repetido.texto, ativos: ativosAntes, encerrados: enc.removidos + enc.saindo, removidaAVista: 0 };
mundo.aoRemover = (e) => { if (e.typeId === "vulpus:vulto" && quemVe(e).length) out.limites.removidaAVista += 1; };
avancar(9000);
mundo.aoRemover = null;
out.limites.depois = OBS.statusObservadores().ativos;

// F) frequência com o sistema ligado: 6 horas de jogo de um explorador, tudo andando, ninguém encarando
reiniciar();
montarArvores(41, 300);
mundo.cfg = { observadoresLigado: true };
const jf = novoJogador("Explorador", 0, 64, 0, 0);
const aparicoes = [];
let removidasVisiveis = 0, ativosMax = 0;
mundo.aoRemover = (e) => { if (e.typeId === "vulpus:vulto" && quemVe(e).length) removidasVisiveis++; };
const vistos = new Set();
mundo.aoTick = () => {
  const t = mundo.tick;
  if (t % 200 === 100) jf.location = { x: ((t - 100) / 200) % 2 === 0 ? 0 : 4, y: 64, z: 0 };
  const st = OBS.statusObservadores();
  ativosMax = Math.max(ativosMax, st.ativos);
  for (const e of mundo.entidades) if (e.typeId === "vulpus:vulto" && !vistos.has(e.id)) { vistos.add(e.id); aparicoes.push(t / 20 / 60); }
};
avancar(6 * 72000);
mundo.aoTick = null;
out.frequencia = { aparicoesMin: aparicoes.map((m) => Math.round(m)), removidasVisiveis, ativosMax, restantes: mundo.entidades.filter((e) => e.typeId === "vulpus:vulto").length, erros: mundo.erros.length };

// ============================================================ VÁRIOS JOGADORES (a revisão achou furos só com mais de uma pessoa)

// G) o caso que travava: o alvo e OUTRO jogador encaram a figura parados. Nunca some à vista de nenhum dos dois e não fica presa até o timer da entidade
out.doisEncaram = [];
for (const [rotulo, dx, dz] of [["lateral", 30, 0], ["frente", 0, 30], ["longe", 45, 5], ["perto", -12, 8]]) {
  out.doisEncaram.push(comTerreno([3, 5, 8, 11, 12, 13, 14, 15, 16, 17, 18, 19], () => {
    return rodar({
      nome: `dois-encaram-${rotulo}`,
      maxTicks: 14000, // 700 s: bem abaixo do timer da entidade (900 s), mas além da vida máxima (240 s) + folga
      aoCriar: (j, e, reg) => { const q = observadorParado("B", e, dx, dz); reg.bVe = podeVer(q, e).visivel; },
      agir: (t, j, e, todos) => { if (e && t > 60) for (const q of todos) olharPara(q, e); },
    });
  }, (r) => r.bVe));
}

// H) onde aparecer: nenhum OUTRO jogador pode ver a figura nascer (o verificador independente confere no instante do nascimento)
{
  reiniciar();
  montarArvores(7);
  const A = novoJogador("A", 0, 64, 0, 0);
  const r = semente(99);
  const tentativas = [];
  for (let i = 0; i < 45; i++) {
    const ang = r() * Math.PI * 2, d = 12 + r() * 50;
    const B = novoJogador(`B${i}`, Math.sin(ang) * d, 64, Math.cos(ang) * d, r() * 360 - 180);
    const antesEnts = mundo.entidades.length;
    const cr = OBS.criarObservador(A, {});
    if (cr.ok) {
      const e = mundo.entidades.find((x) => x.typeId === "vulpus:vulto");
      const vendo = quemVe(e).filter((n) => n !== "A");
      tentativas.push({ vendoNoNascimento: vendo, distB: Math.round(d), ...(vendo.length ? { diag: { B: B.location, yaw: B.rot.y, ent: e.location, sistema: OBS.vistaDoJogador(B, e.location, 9), verificador: podeVer(B, e), blocoNoPeDeB: blocoTipo(Math.floor(B.location.x), 64, Math.floor(B.location.z)), blocoNoOlhoDeB: blocoTipo(Math.floor(B.location.x), 65, Math.floor(B.location.z)) } } : {}) });
      OBS.reiniciarObservadoresParaTeste();
      e.remove();
    }
    B.isValid = false;
    mundo.jogadores = mundo.jogadores.filter((x) => x.isValid);
    void antesEnts;
  }
  out.spawnOutros = { criados: tentativas.length, vistosPorOutro: tentativas.filter((t) => t.vendoNoNascimento.length > 0).length, amostra: tentativas.filter((t) => t.vendoNoNascimento.length > 0).slice(0, 3) };
}

// I) o alvo vai embora (sai, troca de dimensão ou morre) mas OUTRO jogador está vendo a figura: ela vira órfã e só some quando ninguém a vê
out.alvoSome = [];
for (const modo of ["sai", "dimensao", "morre"]) {
  out.alvoSome.push(comTerreno([3, 5, 8, 11, 12, 13, 14, 15, 16, 17, 18, 19], () => {
    let orfaLogo = null;
    const r = rodar({
      nome: `alvo-${modo}`,
      maxTicks: 14000,
      aoCriar: (j, e, reg) => { observadorQueVe("B", e, reg); },
      agir: (t, j, e, todos) => {
        if (!e) return;
        for (const q of todos) if (q.name !== "Tester" || t < 12) olharPara(q, e);
        if (t === 12) {
          if (modo === "sai") { j.isValid = false; for (const h of mundo.handlers.playerLeave) h({ playerId: j.id }); }
          else if (modo === "dimensao") { for (const h of mundo.handlers.playerDimensionChange) h({ player: j }); }
          else { for (const h of mundo.handlers.entityDie) h({ deadEntity: j }); }
          const st = OBS.statusObservadores();
          orfaLogo = { ativos: st.ativos, orfas: st.orfas, aindaExiste: !!mundo.entidades.find((x) => x.typeId === "vulpus:vulto") };
        }
      },
    });
    r.orfaLogo = orfaLogo;
    return r;
  }, (r) => r.bVe));
}

// J) erro dentro do cérebro com outro jogador olhando: sai pelo mesmo caminho seguro (vira órfã), nunca some à vista
out.erroCerebro = comTerreno([3, 5, 8, 11, 12, 13, 14, 15, 16, 17, 18, 19], () => {
  let orfaLogo = null;
  const r = rodar({
    nome: "erro-cerebro",
    maxTicks: 14000,
    aoCriar: (j, e, reg) => { observadorQueVe("B", e, reg); },
    agir: (t, j, e, todos) => {
      if (!e) return;
      for (const q of todos) olharPara(q, e);
      if (t === 1) {
        // a próxima volta do cérebro lança uma exceção na primeira leitura da direção do olhar do alvo
        const orig = j.getViewDirection.bind(j);
        let uma = false;
        j.getViewDirection = () => { if (!uma) { uma = true; throw new Error("falha de teste"); } return orig(); };
        j.getViewDirection.restaurar = () => { j.getViewDirection = orig; };
      }
      if (t === 15) { const st = OBS.statusObservadores(); orfaLogo = { orfas: st.orfas, aindaExiste: !!mundo.entidades.find((x) => x.typeId === "vulpus:vulto") }; }
    },
  });
  r.orfaLogo = orfaLogo;
  return r;
}, (r) => r.bVe);

// K) o sistema é desligado no meio (observadores em cena): TODOS os estados vão para DESAPARECENDO e saem só fora da vista
out.desligado = comTerreno([3, 5, 8, 11, 12, 13, 14, 15, 16, 17, 18, 19], () => rodar({
  nome: "desligado",
  maxTicks: 14000,
  aoCriar: (j, e, reg) => { observadorQueVe("B", e, reg); },
  agir: (t, j, e, todos) => {
    if (!e) return;
    for (const q of todos) olharPara(q, e);
    if (t === 12) mundo.cfg.observadoresLigado = false; // o padrão do stub é ligado; desliga agora
  },
}), (r) => r.bVe);

// L) figuras sem dono (queda do servidor, /reload, /summon): adotadas como órfãs, uma vez só, e removidas só fora da vista
{
  reiniciar();
  montarArvores(5);
  const A = novoJogador("A", 0, 64, 0, 0);
  const B = novoJogador("B", 40, 64, 0, 90);
  mundo.aoRemover = (e) => { if (e.typeId === "vulpus:vulto" && quemVe(e).length) out.varredura = { ...(out.varredura ?? {}), removidaAVista: true }; };
  const e = S.dimensao.spawnEntity("vulpus:vulto", { x: 14, y: 64, z: 6 }); // sem registro no sistema (como depois de um /reload)
  e.addTag("vulpus_vulto");
  const outro = S.dimensao.spawnEntity("minecraft:zombie", { x: 5, y: 64, z: 5 });
  for (const h of mundo.handlers.entityLoad) { h({ entity: e }); h({ entity: outro }); }
  for (const h of mundo.handlers.entitySpawn) h({ entity: e }); // evento repetido: não duplica
  for (const h of mundo.handlers.playerSpawn) h({ initialSpawn: true });
  const st = OBS.statusObservadores();
  out.varredura = { ...(out.varredura ?? {}), adotadas: st.ativos, orfas: st.orfas, zumbiIgnorado: outro.isValid };
  for (const q of [A, B]) olharPara(q, e);
  avancar(14000);
  out.varredura.restantes = mundo.entidades.filter((x) => x.typeId === "vulpus:vulto").length;
  out.varredura.ativosNoFim = OBS.statusObservadores().ativos;
  mundo.aoRemover = null;
}

// M) orçamento de raios: três observadores ao mesmo tempo em floresta densa, todos encarados; a busca de rota é repartida em várias voltas
{
  reiniciar();
  // três florestas longe umas das outras (ninguém vê a figura de outro): o teto global é de 3 observadores ao mesmo tempo
  montarArvores(31, 300, 0, 0); montarArvores(32, 300, 300, 0); montarArvores(33, 300, -300, 0);
  mundo.raiosPorTick = {};
  const alvosM = [novoJogador("M1", 0, 64, 0, 0), novoJogador("M2", 300, 64, 0, 0), novoJogador("M3", -300, 64, 0, 0)];
  const donoM = novoJogador("DonoM", 0, 64, 600, 0);
  const crs = alvosM.map((a) => OBS.chamarObservador(donoM, a));
  mundo.aoTick = () => { for (const a of alvosM) { const e = mundo.entidades.find((x) => x.typeId === "vulpus:vulto" && Math.hypot(x.location.x - a.location.x, x.location.z - a.location.z) < 60); if (e && mundo.tick > 100) olharPara(a, e); } };
  avancar(4000);
  mundo.aoTick = null;
  const porTick = Object.values(mundo.raiosPorTick);
  out.raios = { criados: crs.filter((c) => c.ok).length, maxPorTick: Math.max(0, ...porTick), total: porTick.reduce((a, b) => a + b, 0), erros: mundo.erros.length };
}

// N) nomes: a figura nunca usa o nome de um jogador REGISTRADO (inclusive offline). Mesma semente, duas vezes: com o nome sorteado na lista, o nome muda.
{
  const nomeSorteado = (registrados) => {
    for (const seed of [5, 6, 7, 8, 9, 10]) {
      reiniciar();
      montarArvores(seed);
      mundo.cfg = { observadoresNomePct: 100 };
      mundo.registrados = registrados;
      const guardado = Math.random;
      Math.random = semente(77);
      const A = novoJogador("A", 0, 64, 0, 0);
      const cr = OBS.criarObservador(A, {});
      Math.random = guardado;
      if (cr.ok) return mundo.entidades.find((e) => e.typeId === "vulpus:vulto").nameTag;
    }
    return null;
  };
  const livre = nomeSorteado([]);
  const bloqueado = nomeSorteado([{ id: "x", dados: { nome: livre } }, { id: "y", dados: { nome: "Outro Offline" } }]);
  out.nomes = { livre, bloqueado, diferente: livre !== null && bloqueado !== livre };
}

console.log(JSON.stringify(out));
