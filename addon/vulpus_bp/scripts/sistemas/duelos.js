// @ts-check
// Duelos 1x1 rankeados (ELO) e casuais, numa dimensão própria (vulpus:duelos), com várias arenas funcionando ao mesmo tempo.
//
// Como protege quem joga: a pessoa entra pelo mesmo guarda-volumes dos minigames (sistemas/mg.js: admitir/liberar), que COPIA tudo para
// cofres, confere a cópia e só então limpa o inventário; ao sair devolve tudo e recupera quem caiu no meio. O Sobrevivência não é tocado.
// Ninguém "morre" de verdade: o golpe fatal é cancelado, a luta acaba e os dois voltam inteiros.
//
// Fluxo: fila (continua jogando) → pareamento por ELO → admitir os dois → arena livre (fixa, sem blocos que mudem) → kit → 5 s de preparo
// → luta (até 5 min) → resultado, ELO → liberar os dois. As contas do ELO ficam em duelos_elo.js; os mapas em duelos_mapas.js.
import { EnchantmentType, EquipmentSlot, ItemStack, Player, system, world } from "@minecraft/server";
import { ICONES } from "../config.js";
import { registrarComando } from "../core/comandos.js";
import { ehDono } from "../core/dono.js";
import { Lista, confirmar, perguntar } from "../core/forms.js";
import { ehStaff } from "../core/permissoes.js";
import { emCombate } from "../core/teleporte.js";
import { mostrarTitulo } from "../core/tela.js";
import { erro, msg, ok, registrarErro } from "../core/util.js";
import { lerMundo, salvarMundo } from "../core/db.js";
import * as textos from "../textos/duelos.js";
import { ELO_INICIAL, DIVISOES, anotarDupla, atualizarTop, divisaoDe, duplaCongelada, parear, resolver } from "./duelos_elo.js";
import { DIM_DUELOS, VAGAS, areaDaVaga, construirArena, dentroDaArena, mapaDaVaga, nascimentos } from "./duelos_mapas.js";
import { PincelMundo } from "./obras_pincel.js";
import { guardaDe } from "./mg_cofre.js";
import { emMinigame } from "./mg_estado.js";
import { admitir, esperarCarga, ganchos, liberar } from "./mg.js";

/** @typedef {import("@minecraft/server").Dimension} Dimension */
/** @typedef {{ e: number, v: number, d: number, x: number, s: number, m: number, j: number, n: string, t: number }} Reg  e = ELO, v/d/x = vitórias/derrotas/empates, s = sequência de vitórias, m = maior ELO, j = partidas rankeadas */
/** @typedef {{ id: string, nome: string, elo: number, j: number, ok: boolean }} Part */
/** @typedef {{ id: number, vaga: number, modo: "rankeado" | "casual", kit: string, estado: "admitindo" | "preparo" | "luta" | "fim" | "cancelado", a: Part, b: Part, t0: number, tLuta: number, ultimoSeg: number }} Duelo */

const CH_PRONTO = "vulpus:duelos:pronto";
const CH_TOP = "vulpus:duelos:top";
const chReg = (/** @type {string} */ id) => `vulpus:duelos:p:${id}`;

const TICKS_PAREAR = 40;
const TICKS_PASSO = 10;
const PREPARO_SEG = 5;
const LUTA_MAX_SEG = 300;
const FIM_TICKS = 80;
const ADMISSAO_MAX_TICKS = 20 * 25;

// ------------------------------------------------------------------------------------------------ kits
/**
 * @typedef {{ item: string, n?: number, enc?: Record<string, number> }} ItemKit
 * @typedef {{ id: string, nome: string, capacete: ItemKit, peitoral: ItemKit, calca: ItemKit, botas: ItemKit, escudo?: boolean, itens: ItemKit[] }} Kit
 */
/** @type {readonly Kit[]} */
export const KITS = Object.freeze([
  {
    id: "classico", nome: "Clássico",
    capacete: { item: "minecraft:iron_helmet" }, peitoral: { item: "minecraft:iron_chestplate" }, calca: { item: "minecraft:iron_leggings" }, botas: { item: "minecraft:iron_boots" },
    escudo: true,
    itens: [{ item: "minecraft:iron_sword" }, { item: "minecraft:bow" }, { item: "minecraft:golden_apple", n: 4 }, { item: "minecraft:arrow", n: 16 }],
  },
  {
    id: "diamante", nome: "Diamante",
    capacete: { item: "minecraft:diamond_helmet" }, peitoral: { item: "minecraft:diamond_chestplate" }, calca: { item: "minecraft:diamond_leggings" }, botas: { item: "minecraft:diamond_boots" },
    escudo: true,
    itens: [{ item: "minecraft:diamond_sword" }, { item: "minecraft:golden_apple", n: 3 }],
  },
  {
    id: "machado", nome: "Machado",
    capacete: { item: "minecraft:iron_helmet" }, peitoral: { item: "minecraft:iron_chestplate" }, calca: { item: "minecraft:iron_leggings" }, botas: { item: "minecraft:iron_boots" },
    escudo: true,
    itens: [{ item: "minecraft:diamond_axe" }, { item: "minecraft:golden_apple", n: 3 }],
  },
  {
    id: "arqueiro", nome: "Arqueiro",
    capacete: { item: "minecraft:chainmail_helmet" }, peitoral: { item: "minecraft:chainmail_chestplate" }, calca: { item: "minecraft:chainmail_leggings" }, botas: { item: "minecraft:chainmail_boots" },
    itens: [{ item: "minecraft:stone_sword" }, { item: "minecraft:bow", enc: { power: 2 } }, { item: "minecraft:arrow", n: 64 }, { item: "minecraft:golden_apple", n: 2 }],
  },
]);
const kitDe = (/** @type {string} */ id) => KITS.find((k) => k.id === id) ?? KITS[0];

/** @param {ItemKit} d */
function criarItem(d) {
  const it = new ItemStack(d.item, d.n ?? 1);
  if (d.enc) for (const [e, nivel] of Object.entries(d.enc)) it.getComponent("minecraft:enchantable")?.addEnchantment({ type: new EnchantmentType(e), level: nivel });
  return it;
}

/** Equipa e põe os itens na hotbar (a pessoa chega com o inventário vazio, guardado no cofre). @param {Player} p @param {Kit} k */
function darKit(p, k) {
  const eq = p.getComponent("minecraft:equippable");
  const inv = p.getComponent("minecraft:inventory")?.container;
  if (!eq || !inv) throw new Error("sem equipamento ou inventário");
  inv.clearAll();
  eq.setEquipment(EquipmentSlot.Head, criarItem(k.capacete));
  eq.setEquipment(EquipmentSlot.Chest, criarItem(k.peitoral));
  eq.setEquipment(EquipmentSlot.Legs, criarItem(k.calca));
  eq.setEquipment(EquipmentSlot.Feet, criarItem(k.botas));
  if (k.escudo) eq.setEquipment(EquipmentSlot.Offhand, new ItemStack("minecraft:shield", 1));
  k.itens.forEach((d, i) => inv.setItem(i, criarItem(d)));
}

// ------------------------------------------------------------------------------------------------ dados (ELO guardado no mundo)
/** @param {string} id @returns {Reg} */
export function regDe(id) {
  const r = lerMundo(chReg(id), undefined);
  const num = (/** @type {any} */ v, /** @type {number} */ pad) => (Number.isFinite(v) ? Math.floor(v) : pad);
  if (!r || typeof r !== "object") return { e: ELO_INICIAL, v: 0, d: 0, x: 0, s: 0, m: ELO_INICIAL, j: 0, n: "", t: 0 };
  return { e: num(r.e, ELO_INICIAL), v: num(r.v, 0), d: num(r.d, 0), x: num(r.x, 0), s: num(r.s, 0), m: num(r.m, ELO_INICIAL), j: num(r.j, 0), n: String(r.n ?? "").slice(0, 24), t: num(r.t, 0) };
}
/** @param {string} id @param {Reg} r */
function gravarReg(id, r) {
  salvarMundo(chReg(id), r);
}
/** @returns {{ id: string, n: string, e: number }[]} */
export function topDuelos() {
  const t = lerMundo(CH_TOP, []);
  return Array.isArray(t) ? t.filter((x) => x && typeof x.id === "string" && Number.isFinite(x.e)) : [];
}

/** Linha para o perfil (vazia se a pessoa nunca duelou). @param {string} id */
export function linhaPerfilDuelos(id) {
  const r = regDe(id);
  if (r.v + r.d + r.x === 0) return "";
  const dv = divisaoDe(r.e);
  return textos.LINHA_PERFIL(`${dv.cor}${dv.nome}`, r.e, r.v, r.d);
}

// ------------------------------------------------------------------------------------------------ estado em memória
/** @type {Map<string, { id: string, nome: string, modo: "rankeado" | "casual", kit: string, desde: number }>} */
const fila = new Map();
/** @type {Map<number, Duelo>} */
const duelos = new Map();
/** @type {Map<string, number>} jogador → id do duelo */
const porJogador = new Map();
/** @type {Set<number>} */
const vagasUsadas = new Set();
/** @type {Map<string, number[]>} */
const historicoDuplas = new Map();
let seq = 0;
let construindo = false;

export const emDuelo = (/** @type {{ id: string }} */ p) => porJogador.has(p.id);
const pronto = () => lerMundo(CH_PRONTO, false) === true;
function dimDuelos() {
  try {
    return world.getDimension(DIM_DUELOS);
  } catch {
    return undefined;
  }
}

let registrada = false;
system.beforeEvents.startup.subscribe(({ dimensionRegistry }) => {
  if (!dimensionRegistry) return;
  try {
    dimensionRegistry.registerCustomDimension(DIM_DUELOS);
    registrada = true;
  } catch (e) {
    registrarErro("Duelos: registrar dimensão", e);
  }
});

// ------------------------------------------------------------------------------------------------ fila
/** @param {Player} p @returns {string | undefined} motivo de não poder */
function impedimento(p) {
  if (!pronto() || !dimDuelos()) return textos.NAO_PODE.desligado;
  if (emMinigame(p)) return textos.NAO_PODE.minigame;
  if (guardaDe(p.id)) return textos.NAO_PODE.guarda;
  if (emCombate(p)) return textos.NAO_PODE.combate;
  if (!["minecraft:overworld", "minecraft:nether", "minecraft:the_end"].includes(p.dimension.id)) return textos.NAO_PODE.dimensao;
  if (String(p.getGameMode()) === "Spectator") return textos.NAO_PODE.espectador;
  return undefined;
}

/** @param {Player} p @param {"rankeado" | "casual"} modo @param {string} kitId */
export function entrarNaFila(p, modo, kitId) {
  if (porJogador.has(p.id)) return erro(p, textos.JA_EM_DUELO);
  if (fila.has(p.id)) return erro(p, textos.JA_NA_FILA);
  const imp = impedimento(p);
  if (imp) return erro(p, imp);
  const kit = kitDe(kitId);
  fila.set(p.id, { id: p.id, nome: p.name, modo, kit: kit.id, desde: system.currentTick });
  ok(p, textos.ENTROU_FILA(textos.MODOS[modo], kit.nome));
}

/** @param {Player} p */
export function sairDaFilaOuDesistir(p) {
  if (fila.delete(p.id)) return msg(p, textos.SAIU_FILA);
  const d = duelos.get(porJogador.get(p.id) ?? -1);
  if (!d) return erro(p, "Você não está na fila nem em duelo.");
  if (d.estado === "luta" || d.estado === "preparo") {
    msg(p, textos.DESISTIU);
    terminar(d, p.id === d.a.id ? d.b.id : d.a.id, "desistiu");
  } else erro(p, "Aguarde: o duelo ainda está sendo preparado.");
}

// ------------------------------------------------------------------------------------------------ pareamento e início
system.runInterval(() => {
  try {
    pareamento();
  } catch (e) {
    registrarErro("Duelos: pareamento", e);
  }
}, TICKS_PAREAR);

function pareamento() {
  if (fila.size === 0) return;
  const agora = system.currentTick;
  /** @type {Map<string, typeof fila extends Map<any, infer V> ? V[] : never>} */
  const grupos = new Map();
  for (const e of [...fila.values()]) {
    const p = jogadorPorId(e.id);
    if (!p || porJogador.has(e.id) || impedimento(p)) {
      fila.delete(e.id);
      if (p) msg(p, textos.SAIU_FILA);
      continue;
    }
    const k = `${e.modo}:${e.kit}`;
    const g = grupos.get(k) ?? [];
    g.push(e);
    grupos.set(k, g);
    if (agora - e.desde > 0 && (agora - e.desde) % (20 * 30) < TICKS_PAREAR) {
      p.sendMessage(textos.NA_FILA(textos.MODOS[e.modo], kitDe(e.kit).nome, g.length));
    }
  }
  for (const lista of grupos.values()) {
    const rank = lista[0].modo === "rankeado";
    const itens = lista.map((e) => ({ id: e.id, elo: regDe(e.id).e, espera: Math.floor((agora - e.desde) / 20) }));
    for (const [ida, idb] of parear(itens, rank)) {
      const vaga = vagaLivre();
      if (vaga < 0) return; // sem arena livre: continuam na fila
      const a = fila.get(ida);
      const b = fila.get(idb);
      if (!a || !b) continue;
      iniciar(a, b, vaga);
    }
  }
}

/** @param {string} id */
function jogadorPorId(id) {
  for (const p of world.getAllPlayers()) if (p.id === id) return p;
  return undefined;
}
function vagaLivre() {
  for (let i = 0; i < VAGAS; i++) if (!vagasUsadas.has(i)) return i;
  return -1;
}

/**
 * @param {{ id: string, nome: string, modo: "rankeado" | "casual", kit: string }} ea
 * @param {{ id: string, nome: string }} eb
 * @param {number} vaga
 */
function iniciar(ea, eb, vaga) {
  const pa = jogadorPorId(ea.id), pb = jogadorPorId(eb.id);
  if (!pa || !pb) return;
  fila.delete(ea.id);
  fila.delete(eb.id);
  const ra = regDe(ea.id), rb = regDe(eb.id);
  /** @type {Duelo} */
  const d = {
    id: ++seq, vaga, modo: ea.modo, kit: ea.kit, estado: "admitindo", t0: system.currentTick, tLuta: 0, ultimoSeg: -1,
    a: { id: ea.id, nome: pa.name, elo: ra.e, j: ra.j, ok: false }, b: { id: eb.id, nome: pb.name, elo: rb.e, j: rb.j, ok: false },
  };
  duelos.set(d.id, d);
  vagasUsadas.add(vaga);
  porJogador.set(ea.id, d.id);
  porJogador.set(eb.id, d.id);
  msg(pa, textos.ACHOU(pb.name, rb.e, d.modo === "rankeado"));
  msg(pb, textos.ACHOU(pa.name, ra.e, d.modo === "rankeado"));
  for (const [parte, p] of /** @type {const} */ ([[d.a, pa], [d.b, pb]])) {
    admitir(p, (certo, motivo) => {
      if (d.estado === "cancelado") {
        if (certo && p.isValid) liberar(p); // chegou tarde: o duelo já foi desfeito, devolve na hora
        return;
      }
      if (!certo) {
        if (p.isValid) erro(p, motivo ?? textos.FALHA_ENTRADA);
        return cancelar(d, parte.id);
      }
      parte.ok = true;
      if (d.a.ok && d.b.ok) preparar(d);
    });
  }
}

/**
 * Desfaz um duelo que não chegou a começar. Quem já foi admitido é devolvido e volta para a fila.
 * @param {Duelo} d @param {string} [culpado] quem falhou (não volta para a fila)
 */
function cancelar(d, culpado) {
  if (d.estado === "cancelado" || d.estado === "fim") return;
  d.estado = "cancelado";
  for (const parte of [d.a, d.b]) {
    porJogador.delete(parte.id);
    const p = jogadorPorId(parte.id);
    if (!p) continue;
    if (parte.ok) {
      liberar(p, () => {
        if (parte.id !== culpado && p.isValid) {
          msg(p, textos.REENTRA);
          if (!fila.has(p.id) && !impedimento(p)) fila.set(p.id, { id: p.id, nome: p.name, modo: d.modo, kit: d.kit, desde: system.currentTick });
        }
      });
    }
  }
  liberarVaga(d);
}

/** @param {Duelo} d */
function liberarVaga(d) {
  duelos.delete(d.id);
  vagasUsadas.delete(d.vaga);
}

/** Os dois estão guardados e no hub dos minigames: leva para a arena, dá o kit e começa o preparo. @param {Duelo} d */
function preparar(d) {
  const dim = dimDuelos();
  const pa = jogadorPorId(d.a.id), pb = jogadorPorId(d.b.id);
  if (!dim || !pa || !pb) return cancelar(d);
  const sp = nascimentos(d.vaga);
  // O chão da arena só existe carregado quando alguém está perto: primeiro leva as duas pessoas (o jogo carrega a área ao chegar) e SÓ DEPOIS
  // espera a carga. Enquanto o duelo está "admitindo", ninguém leva nem causa dano.
  try {
    pa.teleport(sp.a, { dimension: dim, facingLocation: sp.meio });
    pb.teleport(sp.b, { dimension: dim, facingLocation: sp.meio });
  } catch (e) {
    registrarErro("Duelos: teleportar para a arena", e);
    return cancelar(d);
  }
  esperarCarga(dim, [sp.a, sp.b], 60, (carregou) => {
    try {
      if (d.estado !== "admitindo") return;
      const a = jogadorPorId(d.a.id), b = jogadorPorId(d.b.id);
      if (!carregou || !a || !b) return cancelar(d);
      const kit = kitDe(d.kit);
      for (const [p, ponto] of /** @type {const} */ ([[a, sp.a], [b, sp.b]])) {
        p.teleport(ponto, { dimension: dim, facingLocation: sp.meio });
        darKit(p, kit);
        p.getComponent("minecraft:health")?.resetToMaxValue();
        p.addEffect("slowness", 20 * (PREPARO_SEG + 2), { amplifier: 250, showParticles: false });
        p.addEffect("jump_boost", 20 * (PREPARO_SEG + 2), { amplifier: 200, showParticles: false });
        mostrarTitulo(p, textos.TITULO, { subtitulo: textos.ABERTURA(p.id === a.id ? d.b.nome : d.a.nome, kit.nome, mapaDaVaga(d.vaga).nome), entrada: 5, fica: 50, saida: 10 });
      }
      d.estado = "preparo";
      d.t0 = system.currentTick;
    } catch (e) {
      registrarErro("Duelos: preparar", e);
      cancelar(d);
    }
  });
}

// ------------------------------------------------------------------------------------------------ passo do duelo (a cada 0,5 s)
system.runInterval(() => {
  const agora = system.currentTick;
  for (const d of [...duelos.values()]) {
    try {
      passo(d, agora);
    } catch (e) {
      registrarErro("Duelos: passo", e);
      terminar(d, null, "erro");
    }
  }
}, TICKS_PASSO);

/** @param {Duelo} d @param {number} agora */
function passo(d, agora) {
  if (d.estado === "admitindo") {
    if (agora - d.t0 > ADMISSAO_MAX_TICKS) cancelar(d);
    return;
  }
  const pa = jogadorPorId(d.a.id), pb = jogadorPorId(d.b.id);
  if (d.estado === "preparo") {
    if (!pa || !pb) return terminar(d, pa ? d.a.id : pb ? d.b.id : null, "saiu");
    const sp = nascimentos(d.vaga);
    for (const [p, ponto] of /** @type {const} */ ([[pa, sp.a], [pb, sp.b]])) {
      if (Math.hypot(p.location.x - ponto.x, p.location.z - ponto.z) > 1.5) p.teleport(ponto, { dimension: p.dimension, facingLocation: sp.meio });
    }
    const resta = PREPARO_SEG - Math.floor((agora - d.t0) / 20);
    if (resta !== d.ultimoSeg) {
      d.ultimoSeg = resta;
      if (resta > 0) for (const p of [pa, pb]) mostrarTitulo(p, `§e${resta}`, { entrada: 0, fica: 18, saida: 2 });
      else comecarLuta(d, pa, pb);
    }
    return;
  }
  if (d.estado !== "luta") return;
  if (!pa || !pb) return terminar(d, pa ? d.a.id : pb ? d.b.id : null, "saiu");
  const dentroA = dentroDaArena(d.vaga, pa.location), dentroB = dentroDaArena(d.vaga, pb.location);
  if (!dentroA || !dentroB) {
    const queda = (/** @type {Player} */ p) => p.location.y < nascimentos(d.vaga).a.y - 4;
    const perdeu = !dentroA ? pa : pb;
    return terminar(d, perdeu.id === d.a.id ? d.b.id : d.a.id, queda(perdeu) ? "queda" : "fora");
  }
  const decorrido = Math.floor((agora - d.tLuta) / 20);
  if (decorrido >= LUTA_MAX_SEG) return terminar(d, null, "tempo");
  if (agora % 20 < TICKS_PASSO) {
    const resta = LUTA_MAX_SEG - decorrido;
    const tempo = `${Math.floor(resta / 60)}:${String(resta % 60).padStart(2, "0")}`;
    pa.onScreenDisplay.setActionBar(textos.HUD(d.b.nome, tempo));
    pb.onScreenDisplay.setActionBar(textos.HUD(d.a.nome, tempo));
  }
}

/** @param {Duelo} d @param {Player} pa @param {Player} pb */
function comecarLuta(d, pa, pb) {
  d.estado = "luta";
  d.tLuta = system.currentTick;
  for (const p of [pa, pb]) {
    for (const e of ["slowness", "jump_boost"]) p.removeEffect(e);
    mostrarTitulo(p, textos.VALENDO, { entrada: 0, fica: 20, saida: 5 });
    try {
      p.playSound("random.levelup", { volume: 0.6 });
    } catch {}
  }
}

// ------------------------------------------------------------------------------------------------ resultado
/**
 * Fecha a luta. `vencedorId` null = empate.
 * @param {Duelo} d @param {string | null} vencedorId @param {keyof typeof textos.MOTIVOS} motivo
 */
export function terminar(d, vencedorId, motivo) {
  if (d.estado === "fim" || d.estado === "cancelado" || d.estado === "admitindo") return;
  d.estado = "fim";
  const rank = d.modo === "rankeado";
  const empate = vencedorId === null;
  const [v, p] = empate ? [d.a, d.b] : vencedorId === d.a.id ? [d.a, d.b] : [d.b, d.a];
  const ra = regDe(d.a.id), rb = regDe(d.b.id);
  ra.n = d.a.nome;
  rb.n = d.b.nome;
  const agora = Date.now();
  let dA = 0, dB = 0, treino = false;
  if (rank && motivo !== "erro") {
    treino = duplaCongelada(historicoDuplas, d.a.id, d.b.id, agora);
    const r = resolver({ elo: ra.e, j: ra.j }, { elo: rb.e, j: rb.j }, empate ? 0.5 : vencedorId === d.a.id ? 1 : 0, treino);
    dA = r.da;
    dB = r.db;
    const antesA = divisaoDe(ra.e), antesB = divisaoDe(rb.e);
    ra.e = r.a;
    rb.e = r.b;
    if (!treino) {
      ra.j++;
      rb.j++;
      anotarDupla(historicoDuplas, d.a.id, d.b.id, agora);
    }
    ra.m = Math.max(ra.m, ra.e);
    rb.m = Math.max(rb.m, rb.e);
    anunciarSubida(antesA, ra, d.a.nome);
    anunciarSubida(antesB, rb, d.b.nome);
  }
  if (!treino || !rank) {
    if (empate) {
      ra.x++;
      rb.x++;
      ra.s = rb.s = 0;
    } else {
      const rv = v.id === d.a.id ? ra : rb, rp = v.id === d.a.id ? rb : ra;
      rv.v++;
      rv.s++;
      rp.d++;
      rp.s = 0;
    }
  }
  ra.t = rb.t = Math.floor(agora / 1000);
  try {
    gravarReg(d.a.id, ra);
    gravarReg(d.b.id, rb);
    if (rank && !treino && (ra.j >= 1 || rb.j >= 1)) {
      let top = topDuelos();
      top = atualizarTop(top, { id: d.a.id, n: ra.n, e: ra.e });
      top = atualizarTop(top, { id: d.b.id, n: rb.n, e: rb.e });
      salvarMundo(CH_TOP, top);
    }
  } catch (e) {
    registrarErro("Duelos: gravar", e);
  }
  for (const [parte, reg, delta] of /** @type {const} */ ([[d.a, ra, dA], [d.b, rb, dB]])) {
    const jog = jogadorPorId(parte.id);
    if (!jog) continue;
    const venceu = !empate && v.id === parte.id;
    mostrarTitulo(jog, empate ? textos.EMPATE : venceu ? textos.VITORIA : textos.DERROTA, { subtitulo: rank && !treino ? textos.VAR_ELO(delta, reg.e, `${divisaoDe(reg.e).cor}${divisaoDe(reg.e).nome}`) : "", entrada: 3, fica: 50, saida: 10 });
    jog.sendMessage(empate ? `§6[Duelo] §fEmpate (${textos.MOTIVOS[motivo]}).` : textos.FIM_LINHA(v.nome, p.nome, textos.MOTIVOS[motivo]));
    jog.sendMessage(rank ? (treino ? textos.TREINO : textos.VAR_ELO(delta, reg.e, `${divisaoDe(reg.e).cor}${divisaoDe(reg.e).nome}`)) : textos.CASUAL_FIM);
  }
  system.runTimeout(() => finalizar(d), FIM_TICKS);
}

/** @param {ReturnType<typeof divisaoDe>} antes @param {Reg} reg @param {string} nome */
function anunciarSubida(antes, reg, nome) {
  const depois = divisaoDe(reg.e);
  if (DIVISOES.indexOf(depois) > DIVISOES.indexOf(antes) && DIVISOES.indexOf(depois) >= 3) world.sendMessage(textos.SUBIU_DIVISAO(nome, `${depois.cor}${depois.nome}`));
}

/** Tira o que sobrou na arena e devolve os dois a onde estavam. @param {Duelo} d */
function finalizar(d) {
  limparArena(d.vaga);
  let faltam = 0;
  const concluir = () => {
    if (--faltam > 0) return;
    liberarVaga(d);
  };
  for (const parte of [d.a, d.b]) {
    porJogador.delete(parte.id);
    const p = jogadorPorId(parte.id);
    if (!p) continue; // saiu do jogo: as coisas voltam no próximo login (recuperação do guarda-volumes)
    faltam++;
    liberar(p, () => concluir());
  }
  if (faltam === 0) liberarVaga(d);
  else system.runTimeout(() => liberarVaga(d), 20 * 30); // se algo travar, a arena não fica presa para sempre
}

/** Remove itens, flechas e pérolas soltos da arena. @param {number} vaga */
function limparArena(vaga) {
  const dim = dimDuelos();
  if (!dim) return;
  const c = nascimentos(vaga).meio;
  try {
    for (const e of dim.getEntities({ location: c, maxDistance: 40 })) if (!(e instanceof Player)) e.remove();
  } catch (e) {
    registrarErro("Duelos: limpar arena", e);
  }
}

// ------------------------------------------------------------------------------------------------ regras dentro da dimensão
const livre = (/** @type {Player} */ p) => ehStaff(p) && !porJogador.has(p.id) && String(p.getGameMode()) === "Creative";

/** Dano: só o oponente fere, só durante a luta; o golpe fatal vira fim de duelo (ninguém morre de verdade). */
world.beforeEvents.entityHurt.subscribe((ev) => {
  try {
    const alvo = ev.hurtEntity;
    if (!(alvo instanceof Player)) return;
    const did = porJogador.get(alvo.id);
    if (did === undefined) return;
    const d = duelos.get(did);
    if (!d || d.estado !== "luta") {
      ev.cancel = true;
      return;
    }
    const atq = ev.damageSource.damagingEntity;
    const oponente = alvo.id === d.a.id ? d.b.id : d.a.id;
    if (atq instanceof Player && atq.id !== oponente) {
      ev.cancel = true;
      return;
    }
    const vida = alvo.getComponent("minecraft:health");
    if (vida && vida.currentValue - ev.damage <= 0) {
      ev.cancel = true;
      system.run(() => terminar(d, oponente, "morte"));
    }
  } catch (e) {
    registrarErro("Duelos: dano", e);
  }
});

world.beforeEvents.playerBreakBlock.subscribe((ev) => {
  if (ev.dimension.id === DIM_DUELOS && !livre(ev.player)) ev.cancel = true;
});
world.beforeEvents.playerInteractWithBlock.subscribe((ev) => {
  if (ev.block.dimension.id === DIM_DUELOS && !livre(ev.player)) ev.cancel = true; // nada de portas, baús, baldes nem colocar blocos
});
world.beforeEvents.explosion.subscribe((ev) => {
  if (ev.dimension.id === DIM_DUELOS) ev.cancel = true;
});

/** O que pode existir na dimensão: o resto (monstros) some ao nascer. */
const PERMITIDOS = new Set(["minecraft:item", "minecraft:xp_orb", "minecraft:arrow", "minecraft:ender_pearl", "minecraft:snowball", "minecraft:egg", "minecraft:thrown_trident", "minecraft:splash_potion"]);
world.afterEvents.entitySpawn.subscribe((ev) => {
  try {
    const e = ev.entity;
    if (!e.isValid || e.dimension.id !== DIM_DUELOS) return;
    if (e.typeId === "minecraft:player" || e.typeId.startsWith("vulpus:") || PERMITIDOS.has(e.typeId)) return;
    e.remove();
  } catch {
    // já sumiu
  }
});

// quem sai do jogo no meio: perde (rankeado) ou cancela (se ainda nem entrou). As coisas voltam no próximo login.
world.afterEvents.playerLeave.subscribe(({ playerId }) => {
  try {
    fila.delete(playerId);
    const d = duelos.get(porJogador.get(playerId) ?? -1);
    if (!d) return;
    if (d.estado === "admitindo") return cancelar(d, playerId);
    if (d.estado === "preparo" || d.estado === "luta") terminar(d, playerId === d.a.id ? d.b.id : d.a.id, "saiu");
    else porJogador.delete(playerId);
  } catch (e) {
    registrarErro("Duelos: saída", e);
  }
});

// renascimento inesperado (algo matou de verdade): não deixa a pessoa presa, encerra e devolve
world.afterEvents.playerSpawn.subscribe(({ player, initialSpawn }) => {
  if (initialSpawn) return;
  const d = duelos.get(porJogador.get(player.id) ?? -1);
  if (!d || d.estado === "admitindo") return;
  if (d.estado === "luta" || d.estado === "preparo") terminar(d, player.id === d.a.id ? d.b.id : d.a.id, "erro");
});

// /vulpus:sairminigame também desiste do duelo
const sairAntigo = ganchos.sair;
ganchos.sair = (p) => (emDuelo(p) || fila.has(p.id) ? sairDaFilaOuDesistir(p) : sairAntigo(p));

// ------------------------------------------------------------------------------------------------ construção das arenas (Dono)
/** @param {Dimension} dim @param {{ x: number, y: number, z: number }[]} pontos @returns {Promise<boolean>} */
const carregar = (dim, pontos) => new Promise((resolve) => esperarCarga(dim, pontos, 75, resolve));

/** @param {Dimension} dim @param {number} vaga @returns {Promise<{ falhas: number, primeira: string }>} */
function executarArena(dim, vaga) {
  return new Promise((resolve, reject) => {
    const pincel = new PincelMundo(dim);
    const gen = construirArena(pincel, vaga);
    system.runJob(
      (function* () {
        try {
          for (const _ of gen) yield;
          resolve({ falhas: pincel.falhas, primeira: pincel.primeiraFalha });
        } catch (e) {
          reject(e);
        }
      })(),
    );
  });
}

/** @param {Player} quem */
export async function construirArenas(quem) {
  if (!ehDono(quem)) return erro(quem, textos.SO_DONO);
  if (construindo || duelos.size > 0) return erro(quem, textos.OCUPADO);
  const dim = dimDuelos();
  if (!dim) return erro(quem, textos.SEM_DIMENSAO);
  construindo = true;
  salvarMundo(CH_PRONTO, false);
  msg(quem, textos.CONSTRUINDO);
  const gerente = world.tickingAreaManager;
  let feitas = 0;
  try {
    for (let vaga = 0; vaga < VAGAS; vaga++) {
      const nome = `vulpus_duelo_${vaga}`;
      const a = areaDaVaga(vaga);
      if (!gerente.getTickingArea(nome)) await gerente.createTickingArea(nome, { dimension: dim, from: a.from, to: a.to });
      try {
        if (!(await carregar(dim, [nascimentos(vaga).meio]))) throw new Error(`a arena ${vaga + 1} não carregou`);
        const { falhas, primeira } = await executarArena(dim, vaga);
        if (falhas > 60) throw new Error(`${falhas} blocos não puderam ser colocados na arena ${vaga + 1} (primeira falha: ${primeira || "?"})`);
        feitas++;
      } finally {
        try {
          gerente.removeTickingArea(nome);
        } catch {
          // já removida
        }
      }
      if (quem.isValid) quem.onScreenDisplay.setActionBar(`§7Arenas de duelo: §f${feitas}/${VAGAS}`);
    }
    salvarMundo(CH_PRONTO, true);
    if (quem.isValid) ok(quem, textos.CONSTRUIDO(feitas));
  } catch (e) {
    registrarErro("Duelos: construção", e);
    if (quem.isValid) erro(quem, textos.CONSTRUCAO_FALHOU(String(e)));
  } finally {
    construindo = false;
  }
}

// ------------------------------------------------------------------------------------------------ menus e comandos
/** @param {Player} player @param {() => any} [voltar] */
export async function menuDuelos(player, voltar) {
  const aqui = () => menuDuelos(player, voltar);
  const r = regDe(player.id);
  const dv = divisaoDe(r.e);
  const naFila = fila.get(player.id);
  const lista = new Lista(textos.TITULO).texto(textos.CORPO_MENU(`${dv.cor}${dv.nome}`, r.e, r.v, r.d, r.x, r.s) + (naFila ? `\n\n${textos.NA_FILA(textos.MODOS[naFila.modo], kitDe(naFila.kit).nome, fila.size)}` : ""));
  if (naFila || emDuelo(player)) lista.botao(textos.BOTAO_SAIR_FILA, ICONES.voltar, (p) => sairDaFilaOuDesistir(p));
  else {
    lista.botao(textos.BOTAO_RANKEADO, ICONES.trofeu, (p) => escolherKit(p, "rankeado", aqui));
    lista.botao(textos.BOTAO_CASUAL, ICONES.nova, (p) => escolherKit(p, "casual", aqui));
  }
  lista.botao(textos.BOTAO_RANKING, ICONES.trofeu, (p) => menuRankingDuelos(p, aqui));
  lista.botao(textos.BOTAO_COMO, ICONES.regras, (p) => new Lista(textos.BOTAO_COMO).texto(textos.COMO).voltar(aqui).abrir(p));
  await lista.voltar(voltar).abrir(player);
}

/** @param {Player} player @param {"rankeado" | "casual"} modo @param {() => any} voltar */
async function escolherKit(player, modo, voltar) {
  const r = await perguntar(player, textos.ESCOLHA_KIT, [{ tipo: "lista", rotulo: "Kit", opcoes: KITS.map((k) => k.nome), padrao: 0 }]);
  if (!r) return voltar();
  entrarNaFila(player, modo, KITS[r[0]].id);
}

/** @param {Player} player @param {() => any} voltar */
async function menuRankingDuelos(player, voltar) {
  const top = topDuelos();
  const corpo = top.length ? top.map((t, i) => textos.RANKING_LINHA(i + 1, t.n, `${divisaoDe(t.e).cor}${divisaoDe(t.e).nome}`, t.e)).join("\n") : textos.RANKING_VAZIO;
  await new Lista(textos.RANKING_TITULO).texto(corpo).voltar(voltar).abrir(player);
}

/** Painel da staff: estado, construir arenas (Dono), encerrar duelos, limpar a fila e visitar uma arena. @param {Player} player @param {() => any} [voltar] */
export async function menuDuelosStaff(player, voltar) {
  if (!ehStaff(player)) return erro(player, "Só a equipe usa este painel.");
  const aqui = () => menuDuelosStaff(player, voltar);
  const ativos = [...duelos.values()];
  const corpo = [
    `§7Arenas: ${pronto() ? "§aprontas" : "§cnão construídas"}§7 · dimensão: ${dimDuelos() ? "§aok" : "§causente (reinicie o servidor)"}`,
    `§7Duelos em andamento: §f${ativos.length}§7/${VAGAS} · na fila: §f${fila.size}`,
    ...ativos.map((d) => `§8- §f${d.a.nome} §7x §f${d.b.nome} §7(${textos.MODOS[d.modo]}, ${d.estado}, arena ${d.vaga + 1})`),
  ].join("\n");
  const lista = new Lista("Duelos (staff)").texto(corpo);
  if (ehDono(player)) {
    lista.botao("Construir ou reconstruir as arenas", ICONES.nova, async (p) => {
      if (!ehDono(p)) return;
      if (await confirmar(p, { titulo: "Construir arenas", texto: "Isto reescreve as 6 arenas de duelo (leva um tempo). Só é possível sem duelos em andamento. Continuar?" })) await construirArenas(p);
      await aqui();
    });
  }
  lista.botao("Encerrar duelos em andamento", ICONES.apagar, async (p) => {
    if (!ehStaff(p)) return;
    let n = 0;
    for (const d of [...duelos.values()]) {
      if (d.estado === "admitindo") cancelar(d);
      else terminar(d, null, "erro");
      n++;
    }
    msg(p, n ? `§7${n} duelo(s) encerrado(s) como empate sem ELO; os jogadores estão voltando.` : "§7Nenhum duelo em andamento.");
    await aqui();
  });
  lista.botao("Limpar a fila", ICONES.voltar, async (p) => {
    const n = fila.size;
    fila.clear();
    msg(p, `§7Fila limpa (${n}).`);
    await aqui();
  });
  lista.botao("Visitar uma arena", ICONES.tpa, async (p) => {
    const dim = dimDuelos();
    if (!dim || !pronto()) {
      erro(p, textos.NAO_PODE.desligado);
      return aqui();
    }
    const r = await perguntar(p, "Visitar arena", [{ tipo: "lista", rotulo: "Arena", opcoes: Array.from({ length: VAGAS }, (_, i) => `${i + 1}: ${mapaDaVaga(i).nome}`), padrao: 0 }]);
    if (r) p.teleport({ x: nascimentos(r[0]).meio.x, y: nascimentos(r[0]).meio.y + 10, z: nascimentos(r[0]).meio.z }, { dimension: dim });
  });
  await lista.voltar(voltar).abrir(player);
}

registrarComando({ nome: "duelos", descricao: textos.CMD_DUELOS }, (p) => menuDuelos(p));
registrarComando({ nome: "sairduelo", descricao: textos.CMD_SAIR }, (p) => sairDaFilaOuDesistir(p));
registrarComando({ nome: "duelosconstruir", descricao: textos.CMD_CONSTRUIR, staff: true }, (p) => construirArenas(p));
