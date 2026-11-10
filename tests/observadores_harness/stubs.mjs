// Mundo FALSO para testar sistemas/observadores.js em Node, sem Minecraft: blocos em grade, raios (DDA), entidades, jogador, agendador de ticks.
// NÃO é o Minecraft: prova a lógica do sistema (estados, fuga, regra de remoção), não a aparência nem a física do jogo.

export const mundo = {
  tick: 0,
  proximoId: 1,
  tarefas: /** @type {{ id: number, fn: Function, cada: number, prox: number, uma: boolean }[]} */ ([]),
  blocos: /** @type {Map<string, string>} */ (new Map()),
  jogadores: /** @type {any[]} */ ([]),
  entidades: /** @type {any[]} */ ([]),
  props: /** @type {Record<string, any>} */ ({}),
  cfg: /** @type {Record<string, any>} */ ({}),
  aoRemover: /** @type {null | ((e: any) => void)} */ (null),
  aoTeleportar: /** @type {null | ((e: any, de: any, para: any) => void)} */ (null),
  // faceLocation como o d.ts 2.10 documenta (relativo ao canto do bloco) ou em coordenadas do mundo: o sistema tem que funcionar nos DOIS
  faceModo: process.env.FACE === 'mundo' ? 'mundo' : 'relativo',
  raios: 0,
  raiosPorTick: /** @type {Record<number, number>} */ ({}),
  handlers: /** @type {Record<string, Function[]>} */ ({ playerLeave: [], playerDimensionChange: [], entityDie: [], entityLoad: [], entitySpawn: [], playerSpawn: [] }),
  erros: /** @type {string[]} */ ([]),
  registrados: /** @type {any[]} */ ([]),
  mensagens: /** @type {string[]} */ ([]),
};

const chave = (x, y, z) => `${x},${y},${z}`;
export function blocoTipo(x, y, z) {
  const t = mundo.blocos.get(chave(x, y, z));
  if (t) return t;
  return y <= 63 ? "minecraft:stone" : "minecraft:air";
}
export const colocar = (x, y, z, t) => void mundo.blocos.set(chave(x, y, z), t);
export function arvore(x, z, altura = 6) {
  for (let y = 64; y < 64 + altura; y++) colocar(x, y, z, "minecraft:oak_log");
  for (let dx = -2; dx <= 2; dx++) for (let dz = -2; dz <= 2; dz++) for (let dy = altura - 2; dy <= altura; dy++) if (Math.abs(dx) + Math.abs(dz) < 4 && !(dx === 0 && dz === 0 && dy < altura)) colocar(x + dx, 64 + dy, z + dz, "minecraft:oak_leaves");
}
export function parede(x0, z0, x1, z1, altura = 5) {
  for (let x = x0; x <= x1; x++) for (let z = z0; z <= z1; z++) for (let y = 64; y < 64 + altura; y++) colocar(x, y, z, "minecraft:stone_bricks");
}

function bloco(x, y, z) {
  const typeId = blocoTipo(x, y, z);
  return { typeId, isAir: typeId === "minecraft:air", isLiquid: false, x, y, z, location: { x, y, z } };
}

function raio(o, d, maxDist) {
  mundo.raios++;
  mundo.raiosPorTick[mundo.tick] = (mundo.raiosPorTick[mundo.tick] ?? 0) + 1;
  let x = Math.floor(o.x), y = Math.floor(o.y), z = Math.floor(o.z);
  const passo = [Math.sign(d.x), Math.sign(d.y), Math.sign(d.z)];
  const delta = [d.x !== 0 ? Math.abs(1 / d.x) : Infinity, d.y !== 0 ? Math.abs(1 / d.y) : Infinity, d.z !== 0 ? Math.abs(1 / d.z) : Infinity];
  const orig = [o.x, o.y, o.z];
  const dir = [d.x, d.y, d.z];
  const cel = [x, y, z];
  const tMax = [0, 1, 2].map((i) => (dir[i] === 0 ? Infinity : (passo[i] > 0 ? cel[i] + 1 - orig[i] : orig[i] - cel[i]) / Math.abs(dir[i])));
  let t = 0;
  while (t <= maxDist) {
    const i = tMax[0] < tMax[1] ? (tMax[0] < tMax[2] ? 0 : 2) : tMax[1] < tMax[2] ? 1 : 2;
    t = tMax[i];
    if (t > maxDist) return undefined;
    cel[i] += passo[i];
    tMax[i] += delta[i];
    const b = bloco(cel[0], cel[1], cel[2]);
    if (!b.isAir && !b.isLiquid) {
      const w = { x: o.x + d.x * t, y: o.y + d.y * t, z: o.z + d.z * t };
      return { block: b, face: 0, faceLocation: mundo.faceModo === 'mundo' ? w : { x: w.x - b.x, y: w.y - b.y, z: w.z - b.z } };
    }
  }
  return undefined;
}

class Entidade {
  constructor(typeId, loc, dim) {
    this.id = `e${mundo.proximoId++}`;
    this.typeId = typeId;
    this.location = { ...loc };
    this.tags = new Set();
    this.props = new Map();
    this.nameTag = "";
    this.rot = { x: 0, y: 0 };
    this.isValid = true;
    this.dimension = dim;
  }
  addTag(t) { this.tags.add(t); return true; }
  hasTag(t) { return this.tags.has(t); }
  setProperty(k, v) { this.props.set(k, v); }
  getProperty(k) { return this.props.get(k); }
  teleport(loc, op) { const de = { ...this.location }; this.location = { x: loc.x, y: loc.y, z: loc.z }; if (op?.rotation) this.rot = { x: op.rotation.x, y: op.rotation.y }; mundo.aoTeleportar?.(this, de, this.location); }
  setRotation(r) { this.rot = { x: r.x, y: r.y }; }
  getRotation() { return { ...this.rot }; }
  remove() { if (!this.isValid) return; mundo.aoRemover?.(this); this.isValid = false; mundo.entidades = mundo.entidades.filter((e) => e !== this); }
}

class Jogador extends Entidade {
  constructor(nome, loc, dim) { super("minecraft:player", loc, dim); this.name = nome; this.onScreenDisplay = { setActionBar: (t) => void (this.barra = t) }; this.barra = ""; }
  getHeadLocation() { return { x: this.location.x, y: this.location.y + 1.62, z: this.location.z }; }
  getViewDirection() {
    const y = (this.rot.y * Math.PI) / 180, p = (this.rot.x * Math.PI) / 180;
    return { x: -Math.sin(y) * Math.cos(p), y: -Math.sin(p), z: Math.cos(y) * Math.cos(p) };
  }
  getGameMode() { return "survival"; }
}

export const dimensao = {
  id: "minecraft:overworld",
  getBlock: (l) => bloco(Math.floor(l.x), Math.floor(l.y), Math.floor(l.z)),
  getBlockFromRay: (o, d, op) => raio(o, d, op?.maxDistance ?? 16),
  isChunkLoaded: () => true,
  getLightLevel: () => 6,
  getSkyLightLevel: () => 15,
  spawnEntity: (id, loc) => { const e = new Entidade(id, loc, dimensao); mundo.entidades.push(e); return e; },
  getEntities: (f = {}) => mundo.entidades.filter((e) => e.isValid && (!f.type || e.typeId === f.type) && (!f.tags || f.tags.every((t) => e.tags.has(t)))),
};

export function novoJogador(nome, x, y, z, yaw = 0) {
  const j = new Jogador(nome, { x, y, z }, dimensao);
  j.rot = { x: 0, y: yaw };
  mundo.jogadores.push(j);
  return j;
}

// ------------------------------------------------------------ agendador
export const system = {
  get currentTick() { return mundo.tick; },
  runInterval(fn, cada) { const id = mundo.proximoId++; mundo.tarefas.push({ id, fn, cada, prox: mundo.tick + cada, uma: false }); return id; },
  runTimeout(fn, em) { const id = mundo.proximoId++; mundo.tarefas.push({ id, fn, cada: 0, prox: mundo.tick + Math.max(1, em), uma: true }); return id; },
  clearRun(id) { mundo.tarefas = mundo.tarefas.filter((t) => t.id !== id); },
};
export function avancar(ticks) {
  for (let i = 0; i < ticks; i++) {
    mundo.tick++;
    for (const t of [...mundo.tarefas]) {
      if (!mundo.tarefas.includes(t) || t.prox > mundo.tick) continue;
      if (t.uma) mundo.tarefas = mundo.tarefas.filter((x) => x !== t);
      else t.prox = mundo.tick + t.cada;
      t.fn();
    }
    mundo.aoTick?.();
  }
}
export const tarefasAtivas = () => mundo.tarefas.length;

const sub = (nome) => ({ subscribe: (fn) => void mundo.handlers[nome].push(fn) });
export const world = {
  getAllPlayers: () => mundo.jogadores.filter((j) => j.isValid),
  getDimension: () => dimensao,
  afterEvents: { playerLeave: sub("playerLeave"), playerDimensionChange: sub("playerDimensionChange"), entityDie: sub("entityDie"), entityLoad: sub("entityLoad"), entitySpawn: sub("entitySpawn"), playerSpawn: sub("playerSpawn") },
  beforeEvents: {},
};

// ------------------------------------------------------------ módulos do projeto, mínimos
const PADRAO = { observadoresLigado: true, observadoresDebug: false, observadoresMinMin: 25, observadoresMaxMin: 60, observadoresChance: 40, observadoresRegiaoMin: 20, observadoresMaxGlobal: 3, observadoresDistMin: 24, observadoresDistMax: 48, observadoresOlharSeg: 3, observadoresConeOlhar: 9, observadoresReacao: 14, observadoresVidaMaxSeg: 240, observadoresNomePct: 35 };
export const config = () => ({ ...PADRAO, ...mundo.cfg });
export const dadosJogador = () => ({ ajustes: { pegadinhas: true } });
export const lerMundo = (k, padrao) => (k in mundo.props ? JSON.parse(JSON.stringify(mundo.props[k])) : padrao);
export const salvarMundo = (k, v) => void (mundo.props[k] = JSON.parse(JSON.stringify(v)));
export const salvarConfig = (p) => void Object.assign(mundo.cfg, p);
export const todosJogadores = () => mundo.registrados ?? [];
export const donosRegistrados = () => [];
export const ehDono = () => true;
export const registrarLogDono = () => {};
export class Lista { texto() { return this; } botao() { return this; } voltar() { return this; } async abrir() {} }
export const emModoStaff = () => false;
export const TAG_SUMIDO = "vulpus_sumido";
export const pontoEmZona = () => false;
export const erro = (_p, t) => void mundo.mensagens.push(`erro:${t}`);
export const ok = (_p, t) => void mundo.mensagens.push(`ok:${t}`);
export const registrarErro = (ctx, e) => void mundo.erros.push(`${ctx}: ${e?.stack ?? e}`);
export const ICONES = new Proxy({}, { get: () => "icone" });
export const TAG_PRESO = "vulpus:preso";
export const dentro = () => false;
export const emMinigame = () => false;
export const emDuelo = () => false;
