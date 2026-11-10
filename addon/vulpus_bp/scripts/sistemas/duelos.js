// @ts-check
// Duelos 1x1 (v2): rankeado com ELO, casual, desafio direto, revanche e espectadores, numa dimensão própria (vulpus:duelos) com 10 arenas
// funcionando ao mesmo tempo.
//
// Segurança de quem joga: a pessoa entra pelo guarda-volumes dos minigames (sistemas/mg.js: admitir/liberar), que COPIA tudo para cofres,
// confere a cópia e só então limpa o inventário; ao sair devolve tudo (e recupera quem caiu no meio). O Sobrevivência não é tocado.
// Ninguém "morre" de verdade: o golpe fatal é cancelado e a luta acaba. Fogo amigo de clã não vale aqui (cla_guerra.js).
//
// Fluxo: fila (continua jogando no mundo) → pareamento → "duelo encontrado" (3 s) → admitir os dois → arena livre → kit → 5 s de preparo
// parado (VS) → luta (até 5 min) → resultado, ELO e resumo → devolve os dois (e oferece revanche no casual/desafio).
// Contas puras em duelos_elo.js; mapas em duelos_mapas.js.
import { EnchantmentType, EquipmentSlot, InputPermissionCategory, ItemStack, Player, system, world } from "@minecraft/server";
import { ICONES } from "../config.js";
import { registrarComando } from "../core/comandos.js";
import { lerMundo, salvarMundo } from "../core/db.js";
import { ehDono } from "../core/dono.js";
import { emitir } from "../core/eventos.js";
import { manterTexto } from "../core/flutuante.js";
import { Lista, confirmar, perguntar } from "../core/forms.js";
import { ehStaff } from "../core/permissoes.js";
import { emCombate, limparCombate } from "../core/teleporte.js";
import { mostrarTitulo } from "../core/tela.js";
import { erro, msg, ok, registrarErro } from "../core/util.js";
import * as textos from "../textos/duelos.js";
import {
  ELO_INICIAL,
  DIVISOES,
  PARTIDAS_COLOCACAO,
  anotarDupla,
  atualizarTop,
  chaveDupla,
  divisaoDe,
  duplaCongelada,
  eloNovaTemporada,
  kitCasual,
  parear,
  relogio,
  resolver,
  rotuloDivisao,
  sortearKit,
} from "./duelos_elo.js";
import { CHAO, DIM_DUELOS, MAPAS, VAGAS, areaDaVaga, construirArena, dentroDaArena, mapaDaVaga, nascimentos, vagasDoMapa } from "./duelos_mapas.js";
import { PincelMundo } from "./obras_pincel.js";
import { guardaDe } from "./mg_cofre.js";
import { emMinigame } from "./mg_estado.js";
import { admitir, esperarCarga, ganchos, liberar } from "./mg.js";
import { marcarDuelo, marcarTodos } from "./placar_ponte.js";
import { aceitarComAposta, cancelarAposta, decidirAposta, definirGanchos, emTransacaoAposta, ligarAoDuelo, menuApostasStaff, montarProposta, opcoesDeAposta, tentarPendencias, textosApostas } from "./apostas.js";

/** @typedef {import("@minecraft/server").Dimension} Dimension */
/**
 * @typedef {object} Reg  o que fica guardado de cada pessoa
 * @property {number} e  ELO
 * @property {number} v  vitórias rankeadas
 * @property {number} d  derrotas rankeadas
 * @property {number} x  empates rankeados
 * @property {number} s  sequência de vitórias (rankeado)
 * @property {number} ms  maior sequência
 * @property {number} m  maior ELO
 * @property {number} j  partidas rankeadas no total
 * @property {number} jt  partidas rankeadas nesta temporada
 * @property {number} t  temporada a que jt se refere
 * @property {number} cv  vitórias casuais/desafios
 * @property {number} cd  derrotas casuais/desafios
 * @property {Record<string, [number, number]>} k  por kit: [vitórias, derrotas] (rankeado e casual)
 * @property {string} veto  kit vetado no rankeado ("" = nenhum)
 * @property {string} n  último nome
 * @property {number} ts  último duelo (s)
 */
/** @typedef {{ dano: number, golpes: number, flechas: number, macas: number }} Stats */
/** @typedef {{ id: string, nome: string, elo: number, j: number, jt: number, ok: boolean, rot: string }} Part */
/**
 * @typedef {object} Duelo
 * @property {number} id
 * @property {number} vaga
 * @property {"rankeado" | "casual" | "desafio"} modo
 * @property {string} kit
 * @property {"encontrado" | "admitindo" | "preparo" | "luta" | "fim" | "cancelado"} estado
 * @property {Part} a
 * @property {Part} b
 * @property {number} t0
 * @property {number} tLuta
 * @property {number} ultimoSeg
 * @property {Record<string, Stats>} stats
 * @property {string} [aposta]  id da aposta (sistemas/apostas.js) deste duelo; só no desafio direto
 */

const CH_TOP = "vulpus:duelos:top";
const CH_TEMPORADA = "vulpus:duelos:temporada";
const CH_HIST = "vulpus:duelos:historico";
const CH_PLACAR = "vulpus:duelos:placar";
const TAG_PLACAR = "vulpus_duelos_placar";
const chReg = (/** @type {string} */ id) => `vulpus:duelos:p:${id}`;

const TICKS_PAREAR = 40;
const TICKS_PASSO = 10;
const AVISO_TICKS = 60;
const PREPARO_SEG = 5;
const LUTA_MAX_SEG = 300;
const FIM_TICKS = 100;
const ADMISSAO_MAX_TICKS = 20 * 25;
const DESAFIO_VALIDADE_MS = 45 * 1000;
const COOLDOWN_ABANDONO_TICKS = 20 * 120;
const VISITA_MAX_TICKS = 20 * 120;

// ------------------------------------------------------------------------------------------------ kits
/**
 * @typedef {{ item: string, n?: number, enc?: Record<string, number> }} ItemKit
 * @typedef {{ id: string, nome: string, icone: string, desc: string, capacete: ItemKit, peitoral: ItemKit, calca: ItemKit, botas: ItemKit, escudo?: boolean, itens: ItemKit[] }} Kit
 */
const FERRO = { capacete: { item: "minecraft:iron_helmet" }, peitoral: { item: "minecraft:iron_chestplate" }, calca: { item: "minecraft:iron_leggings" }, botas: { item: "minecraft:iron_boots" } };
const COMIDA = { item: "minecraft:cooked_beef", n: 8 };
/** @type {readonly Kit[]} */
export const KITS = Object.freeze([
  {
    id: "classico", nome: "Clássico", icone: "textures/items/iron_sword", desc: "Ferro, espada, arco e escudo: o equilíbrio de sempre.",
    ...FERRO, escudo: true,
    itens: [{ item: "minecraft:iron_sword" }, { item: "minecraft:bow" }, { item: "minecraft:golden_apple", n: 3 }, COMIDA, { item: "minecraft:arrow", n: 12 }],
  },
  {
    id: "diamante", nome: "Diamante", icone: "textures/items/diamond_sword", desc: "Armadura e espada de diamante. Luta longa, corpo a corpo.",
    capacete: { item: "minecraft:diamond_helmet" }, peitoral: { item: "minecraft:diamond_chestplate" }, calca: { item: "minecraft:diamond_leggings" }, botas: { item: "minecraft:diamond_boots" },
    escudo: true,
    itens: [{ item: "minecraft:diamond_sword" }, { item: "minecraft:golden_apple", n: 3 }, COMIDA],
  },
  {
    id: "machado", nome: "Machado", icone: "textures/items/diamond_axe", desc: "Machado de diamante contra escudo: quem acerta o tempo, quebra a defesa.",
    ...FERRO, escudo: true,
    itens: [{ item: "minecraft:diamond_axe" }, { item: "minecraft:golden_apple", n: 3 }, COMIDA],
  },
  {
    id: "arqueiro", nome: "Arqueiro", icone: "textures/items/bow_standby", desc: "Cota de malha, arco Força II e muitas flechas. Use a cobertura.",
    capacete: { item: "minecraft:chainmail_helmet" }, peitoral: { item: "minecraft:chainmail_chestplate" }, calca: { item: "minecraft:chainmail_leggings" }, botas: { item: "minecraft:chainmail_boots" },
    itens: [{ item: "minecraft:stone_sword" }, { item: "minecraft:bow", enc: { power: 2 } }, { item: "minecraft:golden_apple", n: 2 }, COMIDA, { item: "minecraft:arrow", n: 48 }],
  },
  {
    id: "maca", nome: "Maça e vento", icone: "textures/items/mace", desc: "Maça e cargas de vento: suba no ar e caia com tudo.",
    ...FERRO,
    itens: [{ item: "minecraft:mace" }, { item: "minecraft:wind_charge", n: 12 }, { item: "minecraft:iron_sword" }, { item: "minecraft:golden_apple", n: 2 }, COMIDA],
  },
  {
    id: "lanca", nome: "Lança", icone: "textures/items/trident", desc: "Lança de ferro e escudo: alcance e investida.",
    ...FERRO, escudo: true,
    itens: [{ item: "minecraft:iron_spear" }, { item: "minecraft:golden_apple", n: 3 }, COMIDA],
  },
]);
export const KITS_RANKEADO = KITS.map((k) => k.id);
const kitDe = (/** @type {string} */ id) => KITS.find((k) => k.id === id) ?? KITS[0];

/** @param {ItemKit} d */
function criarItem(d) {
  const it = new ItemStack(d.item, d.n ?? 1);
  if (d.enc) for (const [e, nivel] of Object.entries(d.enc)) it.getComponent("minecraft:enchantable")?.addEnchantment({ type: new EnchantmentType(e), level: nivel });
  return it;
}

/** Equipa, põe os itens e tira efeitos (a saturação dos minigames regeneraria vida rápido demais). @param {Player} p @param {Kit} k */
function darKit(p, k) {
  const eq = p.getComponent("minecraft:equippable");
  const inv = p.getComponent("minecraft:inventory")?.container;
  if (!eq || !inv) throw new Error("sem equipamento ou inventário");
  inv.clearAll();
  eq.setEquipment(EquipmentSlot.Head, criarItem(k.capacete));
  eq.setEquipment(EquipmentSlot.Chest, criarItem(k.peitoral));
  eq.setEquipment(EquipmentSlot.Legs, criarItem(k.calca));
  eq.setEquipment(EquipmentSlot.Feet, criarItem(k.botas));
  eq.setEquipment(EquipmentSlot.Offhand, k.escudo ? new ItemStack("minecraft:shield", 1) : undefined);
  k.itens.forEach((d, i) => inv.setItem(i, criarItem(d)));
  for (const e of p.getEffects()) p.removeEffect(e.typeId);
  p.getComponent("minecraft:health")?.resetToMaxValue();
}

/** Pontos de armadura de cada peça (Bedrock: cada ponto tira 4% do dano, no máximo 80%). */
const PONTOS_ARMADURA = /** @type {Record<string, number>} */ ({
  leather_helmet: 1, leather_chestplate: 3, leather_leggings: 2, leather_boots: 1,
  chainmail_helmet: 2, chainmail_chestplate: 5, chainmail_leggings: 4, chainmail_boots: 1,
  iron_helmet: 2, iron_chestplate: 6, iron_leggings: 5, iron_boots: 2,
  golden_helmet: 2, golden_chestplate: 5, golden_leggings: 3, golden_boots: 1,
  diamond_helmet: 3, diamond_chestplate: 8, diamond_leggings: 6, diamond_boots: 3,
  netherite_helmet: 3, netherite_chestplate: 8, netherite_leggings: 6, netherite_boots: 3,
});
const PECAS = [EquipmentSlot.Head, EquipmentSlot.Chest, EquipmentSlot.Legs, EquipmentSlot.Feet];

/** Quanto a armadura vestida tira do golpe (0 a 0,8). @param {Player} p */
function reducaoArmadura(p) {
  let pontos = 0;
  try {
    const eq = p.getComponent("minecraft:equippable");
    for (const s of PECAS) pontos += PONTOS_ARMADURA[(eq?.getEquipment(s)?.typeId ?? "").replace("minecraft:", "")] ?? 0;
  } catch {
    pontos = 0;
  }
  return Math.min(0.8, pontos * 0.04);
}

/** Veste de novo a armadura do kit que faltar (algo do jogo às vezes tira a peça no teleporte). @param {Player} p @param {Kit} k */
function garantirArmadura(p, k) {
  try {
    const eq = p.getComponent("minecraft:equippable");
    if (!eq) return;
    const pecas = /** @type {const} */ ([[EquipmentSlot.Head, k.capacete], [EquipmentSlot.Chest, k.peitoral], [EquipmentSlot.Legs, k.calca], [EquipmentSlot.Feet, k.botas]]);
    for (const [slot, d] of pecas) if (eq.getEquipment(slot)?.typeId !== d.item) eq.setEquipment(slot, criarItem(d));
    if (k.escudo && eq.getEquipment(EquipmentSlot.Offhand)?.typeId !== "minecraft:shield") eq.setEquipment(EquipmentSlot.Offhand, new ItemStack("minecraft:shield", 1));
  } catch (e) {
    registrarErro("Duelos: conferir armadura", e);
  }
}

/** Linha legível de um item do kit. @param {ItemKit} d */
const nomeItem = (d) => `${d.n && d.n > 1 ? `${d.n}x ` : ""}${textos.NOME_ITEM[d.item.replace("minecraft:", "")] ?? d.item.replace("minecraft:", "")}${d.enc ? ` §d(${Object.entries(d.enc).map(([e, n]) => `${textos.NOME_ENCANTO[e] ?? e} ${n}`).join(", ")})§r` : ""}`;

// ------------------------------------------------------------------------------------------------ dados guardados
export const temporadaAtual = () => {
  const t = lerMundo(CH_TEMPORADA, 1);
  return Number.isInteger(t) && t >= 1 ? t : 1;
};

/** Registro da pessoa (aplica a virada de temporada na primeira leitura depois dela). @param {string} id @returns {Reg} */
export function regDe(id) {
  const r = lerMundo(chReg(id), undefined);
  const num = (/** @type {any} */ v, /** @type {number} */ pad) => (Number.isFinite(v) ? Math.floor(v) : pad);
  const temp = temporadaAtual();
  /** @type {Reg} */
  const reg = !r || typeof r !== "object"
    ? { e: ELO_INICIAL, v: 0, d: 0, x: 0, s: 0, ms: 0, m: ELO_INICIAL, j: 0, jt: 0, t: temp, cv: 0, cd: 0, k: {}, veto: "", n: "", ts: 0 }
    : {
      e: num(r.e, ELO_INICIAL), v: num(r.v, 0), d: num(r.d, 0), x: num(r.x, 0), s: num(r.s, 0), ms: num(r.ms, 0), m: num(r.m, ELO_INICIAL),
      j: num(r.j, 0), jt: num(r.jt, num(r.j, 0)), t: num(r.t, temp), cv: num(r.cv, 0), cd: num(r.cd, 0),
      k: r.k && typeof r.k === "object" ? r.k : {}, veto: typeof r.veto === "string" && KITS_RANKEADO.includes(r.veto) ? r.veto : "", n: String(r.n ?? "").slice(0, 24), ts: num(r.ts, 0),
    };
  if (reg.t !== temp) {
    reg.e = eloNovaTemporada(reg.e);
    reg.jt = 0;
    reg.t = temp;
  }
  return reg;
}
/** @param {string} id @param {Reg} r */
const gravarReg = (id, r) => {
  salvarMundo(chReg(id), r);
  marcarDuelo(id); // o Discord e o site recebem os mesmos números (placar_ponte.js)
};

/** @returns {{ id: string, n: string, e: number }[]} */
export function topDuelos() {
  const t = lerMundo(CH_TOP, []);
  return Array.isArray(t) ? t.filter((x) => x && typeof x.id === "string" && Number.isFinite(x.e)) : [];
}

/** Rótulo colorido da divisão da pessoa ("§eOuro II" ou "§dColocação 2/5"). @param {Reg} r */
const divisao = (r) => {
  const d = rotuloDivisao(r.e, r.jt);
  return `${d.cor}${d.texto}`;
};

/** Linha para o perfil (vazia se a pessoa nunca duelou). @param {string} id */
export function linhaPerfilDuelos(id) {
  const r = regDe(id);
  if (r.v + r.d + r.x + r.cv + r.cd === 0) return "";
  return textos.LINHA_PERFIL(divisao(r), r.e, r.v, r.d, r.m);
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
/** @type {Map<string, string>} dupla → último kit rankeado */
const ultimoKit = new Map();
/** @type {Map<string, { de: string, deNome: string, kit: string, mapa: string, expira: number, aposta?: import("./apostas.js").Proposta }>} alvo → desafio */
const desafios = new Map();
/** @type {Map<string, { duelo: number, ate: number }>} espectador → duelo (-1 = só visitando a arena) */
const espectadores = new Map();
/** @type {Map<string, number>} quem abandonou → tick até poder voltar à fila rankeada */
const castigo = new Map();
/** @type {Set<string>} */
const admitindoEspectador = new Set();
let seq = 0;
let construindo = false;

export const emDuelo = (/** @type {{ id: string }} */ p) => porJogador.has(p.id);
// As apostas precisam saber quem está "ocupado" (arena, guarda-volumes) para entregar o item só depois que o inventário voltou.
definirGanchos({
  ocupado: (p) => porJogador.has(p.id) || espectadores.has(p.id) || admitindoEspectador.has(p.id) || !!guardaDe(p.id) || emMinigame(p) || p.dimension.id === DIM_DUELOS,
  dueloVivo: (id) => duelos.has(id),
});
/** Arenas prontas (cada uma vale sozinha: os duelos começam assim que a primeira fica pronta). */
const CH_VAGAS = "vulpus:duelos:vagas2";
function vagasProntas() {
  const l = lerMundo(CH_VAGAS, []);
  return new Set(Array.isArray(l) ? l.filter((v) => Number.isInteger(v) && v >= 0 && v < VAGAS) : []);
}
/** @param {number} vaga @param {boolean} sim */
function marcarVaga(vaga, sim) {
  const s = vagasProntas();
  if (sim) s.add(vaga);
  else s.delete(vaga);
  salvarMundo(CH_VAGAS, [...s].sort((a, b) => a - b));
}
const pronto = () => vagasProntas().size > 0;
function dimDuelos() {
  try {
    return world.getDimension(DIM_DUELOS);
  } catch {
    return undefined;
  }
}

system.beforeEvents.startup.subscribe(({ dimensionRegistry }) => {
  if (!dimensionRegistry) return;
  try {
    dimensionRegistry.registerCustomDimension(DIM_DUELOS);
  } catch (e) {
    registrarErro("Duelos: registrar dimensão", e);
  }
});

/** @param {string} id */
function jogadorPorId(id) {
  for (const p of world.getAllPlayers()) if (p.id === id) return p;
  return undefined;
}

/** Trava ou solta o andar (preparo). Nunca lança. @param {Player} p @param {boolean} livre */
function andar(p, livre) {
  try {
    p.inputPermissions.setPermissionCategory(InputPermissionCategory.Movement, livre);
  } catch {
    // jogador saindo
  }
}

/** @param {Player | undefined} p @param {string} id @param {number} [tom] */
function tocar(p, id, tom = 1) {
  try {
    p?.playSound(id, { volume: 0.8, pitch: tom });
  } catch {
    // sem som
  }
}

// ------------------------------------------------------------------------------------------------ fila e desafios
/** @param {Player} p @param {boolean} [dentroDaAposta]  true = quem pergunta é o próprio fluxo da aposta (não conta como "ocupado") @returns {string | undefined} motivo de não poder */
function impedimento(p, dentroDaAposta = false) {
  if (!pronto() || !dimDuelos()) return textos.NAO_PODE.desligado;
  if (porJogador.has(p.id)) return textos.JA_EM_DUELO;
  if (espectadores.has(p.id) || admitindoEspectador.has(p.id)) return textos.NAO_PODE.assistindo;
  if (emMinigame(p)) return textos.NAO_PODE.minigame;
  if (guardaDe(p.id)) return textos.NAO_PODE.guarda;
  if (!dentroDaAposta && emTransacaoAposta(p.id)) return textosApostas.ERROS.ocupado;
  if (emCombate(p)) return textos.NAO_PODE.combate;
  if (!["minecraft:overworld", "minecraft:nether", "minecraft:the_end"].includes(p.dimension.id)) return textos.NAO_PODE.dimensao;
  if (String(p.getGameMode()) === "Spectator") return textos.NAO_PODE.espectador;
  return undefined;
}

/** @param {Player} p @param {"rankeado" | "casual"} modo @param {string} [kitId] ("qualquer" no casual) */
export function entrarNaFila(p, modo, kitId = "qualquer") {
  if (fila.has(p.id)) return erro(p, textos.JA_NA_FILA);
  const imp = impedimento(p);
  if (imp) return erro(p, imp);
  const c = castigo.get(p.id) ?? 0;
  if (modo === "rankeado" && c > system.currentTick) return erro(p, textos.CASTIGO(Math.ceil((c - system.currentTick) / 20)));
  fila.set(p.id, { id: p.id, nome: p.name, modo, kit: modo === "rankeado" ? "" : kitId, desde: system.currentTick });
  const veto = regDe(p.id).veto;
  ok(p, modo === "rankeado" ? textos.ENTROU_RANK(veto ? kitDe(veto).nome : "") : textos.ENTROU_CASUAL(kitId === "qualquer" ? textos.QUALQUER : kitDe(kitId).nome));
  tocar(p, "random.orb", 1.4);
}

/** Sai da fila, desiste do duelo (conta como abandono) ou para de assistir. @param {Player} p */
export function sairDaFilaOuDesistir(p) {
  if (fila.delete(p.id)) return msg(p, textos.SAIU_FILA);
  if (espectadores.has(p.id)) return pararDeAssistir(p);
  const d = duelos.get(porJogador.get(p.id) ?? -1);
  if (!d) return erro(p, textos.NADA_PARA_SAIR);
  if (d.estado === "luta" || d.estado === "preparo") {
    msg(p, textos.DESISTIU);
    terminar(d, p.id === d.a.id ? d.b.id : d.a.id, "desistiu", p.id);
  } else if (d.estado === "encontrado") {
    cancelar(d, p.id);
    msg(p, textos.SAIU_FILA);
  } else erro(p, textos.AGUARDE_PREPARO);
}

/** @param {Player} de @param {Player} alvo @param {string} kitId @param {string} mapaId ("" = aleatório) @param {import("./apostas.js").Proposta} [aposta]  nada foi tirado de ninguém ainda */
export function desafiar(de, alvo, kitId, mapaId, aposta) {
  if (alvo.id === de.id) return erro(de, textos.DESAFIO_SI);
  const imp = impedimento(de) ?? (fila.has(de.id) ? textos.SAIA_DA_FILA : undefined);
  if (imp) return erro(de, imp);
  if (impedimento(alvo) || fila.has(alvo.id)) return erro(de, textos.ALVO_OCUPADO(alvo.name));
  desafios.set(alvo.id, { de: de.id, deNome: de.name, kit: kitId, mapa: mapaId, expira: Date.now() + DESAFIO_VALIDADE_MS, ...(aposta ? { aposta } : {}) });
  ok(de, aposta ? textosApostas.PROPOSTA_ENVIADA(alvo.name, aposta.resumo) : textos.DESAFIO_ENVIADO(alvo.name));
  msg(alvo, textos.DESAFIO_RECEBIDO(de.name, kitDe(kitId).nome, mapaId ? MAPAS.find((m) => m.id === mapaId)?.nome ?? "" : textos.ALEATORIO));
  if (aposta) msg(alvo, textosApostas.PROPOSTA_RECEBIDA(de.name, aposta.resumo));
  tocar(alvo, "note.pling", 1.2);
  mostrarTitulo(alvo, textos.TITULO_DESAFIO, { subtitulo: textos.SUB_DESAFIO(de.name), entrada: 5, fica: 50, saida: 10 });
}

/** @param {Player} alvo @param {boolean} aceitar */
export function responderDesafio(alvo, aceitar) {
  const dsf = desafios.get(alvo.id);
  desafios.delete(alvo.id);
  if (!dsf || dsf.expira < Date.now()) return erro(alvo, textos.DESAFIO_EXPIROU);
  const de = jogadorPorId(dsf.de);
  if (!de) return erro(alvo, textos.DESAFIANTE_SAIU);
  if (!aceitar) {
    msg(alvo, textos.DESAFIO_RECUSOU_VOCE);
    return msg(de, textos.DESAFIO_RECUSADO(alvo.name));
  }
  const imp = impedimento(de) ?? impedimento(alvo);
  if (imp) return erro(alvo, imp);
  const vaga = vagaLivre(dsf.mapa);
  if (vaga < 0) return erro(alvo, textos.SEM_ARENA);
  if (dsf.aposta) return void comecarComAposta(de, alvo, dsf);
  fila.delete(de.id);
  iniciar({ id: de.id, nome: de.name }, { id: alvo.id, nome: alvo.name }, { modo: "desafio", kit: dsf.kit, vaga });
}

/**
 * Desafio COM aposta: o alvo escolhe a parte dele, o desafiante confirma, a garantia dos dois é travada (sai dos jogadores ANTES do
 * guarda-volumes) e só então o duelo começa. Qualquer recusa ou falha desfaz tudo antes de começar.
 * @param {Player} de @param {Player} alvo @param {{ kit: string, mapa: string, aposta?: import("./apostas.js").Proposta }} dsf
 */
async function comecarComAposta(de, alvo, dsf) {
  const proposta = dsf.aposta;
  if (!proposta) return;
  try {
    const podeComecar = () => impedimento(de, true) ?? impedimento(alvo, true) ?? (vagaLivre(dsf.mapa) < 0 ? textos.SEM_ARENA : undefined);
    const id = await aceitarComAposta(alvo, de, proposta, podeComecar);
    if (!id) return;
    const vaga = vagaLivre(dsf.mapa);
    if (vaga < 0 || !de.isValid || !alvo.isValid) {
      cancelarAposta(id, "cancelado");
      if (alvo.isValid) erro(alvo, textos.SEM_ARENA);
      return;
    }
    fila.delete(de.id);
    iniciar({ id: de.id, nome: de.name }, { id: alvo.id, nome: alvo.name }, { modo: "desafio", kit: dsf.kit, vaga, aposta: id });
  } catch (e) {
    registrarErro("Duelos: desafio com aposta", e);
  }
}

// ------------------------------------------------------------------------------------------------ pareamento
system.runInterval(() => {
  try {
    pareamento();
  } catch (e) {
    registrarErro("Duelos: pareamento", e);
  }
}, TICKS_PAREAR);

function pareamento() {
  const agora = system.currentTick;
  for (const [alvo, dsf] of desafios) if (dsf.expira < Date.now()) desafios.delete(alvo);
  if (fila.size === 0) return;
  /** @type {Record<string, { id: string, nome: string, modo: "rankeado" | "casual", kit: string, desde: number }[]>} */
  const grupos = { rankeado: [], casual: [] };
  for (const e of [...fila.values()]) {
    const p = jogadorPorId(e.id);
    const imp = p ? impedimento(p) : "saiu";
    if (!p || imp) {
      fila.delete(e.id);
      if (p) msg(p, `${textos.SAIU_FILA_MOTIVO} ${imp}`);
      continue;
    }
    grupos[e.modo].push(e);
    const espera = agora - e.desde;
    if (espera > 0 && espera % (20 * 20) < TICKS_PAREAR) p.onScreenDisplay.setActionBar(textos.NA_FILA(textos.MODOS[e.modo], relogio(espera / 20)));
  }
  const rng = Math.random;
  const tem = Date.now();
  for (const [modo, lista] of Object.entries(grupos)) {
    if (lista.length < 2) continue;
    const rank = modo === "rankeado";
    const itens = lista.map((e) => ({ id: e.id, elo: regDe(e.id).e, espera: Math.floor((agora - e.desde) / 20) }));
    for (const [ida, idb] of parear(itens, rank, (a, b) => duplaCongelada(historicoDuplas, a, b, tem))) {
      const ea = fila.get(ida), eb = fila.get(idb);
      if (!ea || !eb) continue;
      const vaga = vagaLivre("");
      if (vaga < 0) return; // sem arena livre: continuam na fila
      const kit = rank ? sortearKit(KITS_RANKEADO, regDe(ida).veto, regDe(idb).veto, rng, ultimoKit.get(chaveDupla(ida, idb))) : kitCasual(ea.kit || "qualquer", eb.kit || "qualquer", KITS_RANKEADO, rng);
      iniciar(ea, eb, { modo: rank ? "rankeado" : "casual", kit, vaga });
    }
  }
}

/** Vaga livre (de um mapa, ou de qualquer um, sorteando entre as livres). @param {string} mapaId */
function vagaLivre(mapaId) {
  const prontas = vagasProntas();
  const livres = (mapaId ? vagasDoMapa(mapaId) : Array.from({ length: VAGAS }, (_, i) => i)).filter((i) => prontas.has(i) && !vagasUsadas.has(i));
  if (livres.length === 0) return -1;
  return livres[Math.floor(Math.random() * livres.length)];
}

/**
 * Anuncia o duelo e, 3 s depois, leva os dois.
 * @param {{ id: string, nome: string }} ea @param {{ id: string, nome: string }} eb
 * @param {{ modo: "rankeado" | "casual" | "desafio", kit: string, vaga: number, aposta?: string }} op
 */
function iniciar(ea, eb, op) {
  const pa = jogadorPorId(ea.id), pb = jogadorPorId(eb.id);
  if (!pa || !pb) {
    if (op.aposta) cancelarAposta(op.aposta, "cancelado"); // a aposta já estava travada: devolve
    return;
  }
  fila.delete(ea.id);
  fila.delete(eb.id);
  const ra = regDe(ea.id), rb = regDe(eb.id);
  /** @type {Duelo} */
  const d = {
    id: ++seq, vaga: op.vaga, modo: op.modo, kit: op.kit, estado: "encontrado", t0: system.currentTick, tLuta: 0, ultimoSeg: -1, stats: {}, ...(op.aposta ? { aposta: op.aposta } : {}),
    a: { id: ea.id, nome: pa.name, elo: ra.e, j: ra.j, jt: ra.jt, ok: false, rot: divisao(ra) },
    b: { id: eb.id, nome: pb.name, elo: rb.e, j: rb.j, jt: rb.jt, ok: false, rot: divisao(rb) },
  };
  d.stats[d.a.id] = { dano: 0, golpes: 0, flechas: 0, macas: 0 };
  d.stats[d.b.id] = { dano: 0, golpes: 0, flechas: 0, macas: 0 };
  duelos.set(d.id, d);
  if (op.aposta) ligarAoDuelo(op.aposta, d.id);
  vagasUsadas.add(op.vaga);
  porJogador.set(ea.id, d.id);
  porJogador.set(eb.id, d.id);
  const rank = d.modo === "rankeado";
  for (const [p, outro] of /** @type {const} */ ([[pa, d.b], [pb, d.a]])) {
    mostrarTitulo(p, textos.ENCONTRADO, { subtitulo: textos.ENCONTRADO_SUB(outro.nome, rank ? outro.rot : ""), entrada: 3, fica: 50, saida: 8 });
    msg(p, textos.ACHOU(outro.nome, rank ? `${outro.rot} §7· ${outro.elo}` : "", kitDe(d.kit).nome, mapaDaVaga(d.vaga).nome));
    tocar(p, "random.levelup", 1.6);
  }
  system.runTimeout(() => admitirDupla(d), AVISO_TICKS);
}

/** @param {Duelo} d */
function admitirDupla(d) {
  if (d.estado !== "encontrado") return;
  const pa = jogadorPorId(d.a.id), pb = jogadorPorId(d.b.id);
  for (const [parte, p] of /** @type {const} */ ([[d.a, pa], [d.b, pb]])) {
    if (!p || emMinigame(p) || guardaDe(p.id)) return cancelar(d, parte.id);
  }
  d.estado = "admitindo";
  d.t0 = system.currentTick;
  for (const [parte, p] of /** @type {const} */ ([[d.a, pa], [d.b, pb]])) {
    if (!p) continue;
    admitir(p, (certo, motivo) => {
      if (d.estado === "cancelado" || d.estado === "fim") {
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
 * Desfaz um duelo que não chegou a começar. Quem não teve culpa volta para a fila (na frente).
 * @param {Duelo} d @param {string} [culpado]
 */
function cancelar(d, culpado) {
  if (d.estado === "cancelado" || d.estado === "fim") return;
  const estavaAdmitindo = d.estado !== "encontrado";
  d.estado = "cancelado";
  if (d.aposta) cancelarAposta(d.aposta, "cancelado"); // a garantia volta para cada um (item só depois que o guarda-volumes devolver o inventário)
  for (const parte of [d.a, d.b]) {
    porJogador.delete(parte.id);
    const p = jogadorPorId(parte.id);
    if (!p) continue;
    andar(p, true);
    const volta = () => {
      if (parte.id === culpado || !p.isValid || d.modo === "desafio") return;
      msg(p, textos.REENTRA);
      if (!fila.has(p.id) && !impedimento(p)) fila.set(p.id, { id: p.id, nome: p.name, modo: d.modo === "rankeado" ? "rankeado" : "casual", kit: d.modo === "rankeado" ? "" : d.kit, desde: system.currentTick - 20 * 60 });
    };
    if (estavaAdmitindo && parte.ok) liberar(p, volta);
    else volta();
  }
  liberarVaga(d);
}

/** @param {Duelo} d */
function liberarVaga(d) {
  duelos.delete(d.id);
  vagasUsadas.delete(d.vaga);
}

/** Leva os dois (o chão só carrega com alguém perto), espera a carga, dá o kit e trava o andar para o preparo. @param {Duelo} d */
function preparar(d) {
  const dim = dimDuelos();
  const pa = jogadorPorId(d.a.id), pb = jogadorPorId(d.b.id);
  if (!dim || !pa || !pb) return cancelar(d);
  const sp = nascimentos(d.vaga);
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
      const mapa = mapaDaVaga(d.vaga).nome;
      for (const [p, ponto, eu, outro] of /** @type {const} */ ([[a, sp.a, d.a, d.b], [b, sp.b, d.b, d.a]])) {
        p.teleport(ponto, { dimension: dim, facingLocation: sp.meio });
        darKit(p, kit);
        system.runTimeout(() => p.isValid && garantirArmadura(p, kit), 10);
        andar(p, false);
        mostrarTitulo(p, textos.VS(eu.nome, outro.nome), { subtitulo: textos.VS_SUB(d.modo === "rankeado" ? `${outro.rot} §7(${outro.elo})` : textos.MODOS[d.modo], kit.nome, mapa), entrada: 5, fica: 50, saida: 10 });
        msg(p, textos.ABERTURA(outro.nome, kit.nome, mapa, textos.MODOS[d.modo]));
      }
      d.estado = "preparo";
      d.t0 = system.currentTick;
    } catch (e) {
      registrarErro("Duelos: preparar", e);
      cancelar(d);
    }
  });
}

// ------------------------------------------------------------------------------------------------ passo (a cada 0,5 s)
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
  for (const [id, e] of espectadores) {
    if (e.duelo === -1 && agora > e.ate) {
      const p = jogadorPorId(id);
      if (p) pararDeAssistir(p);
      else espectadores.delete(id);
    }
  }
}, TICKS_PASSO);

/** @param {Duelo} d @param {number} agora */
function passo(d, agora) {
  if (d.estado === "encontrado" || d.estado === "fim" || d.estado === "cancelado") return;
  if (d.estado === "admitindo") {
    if (agora - d.t0 > ADMISSAO_MAX_TICKS) cancelar(d);
    return;
  }
  const pa = jogadorPorId(d.a.id), pb = jogadorPorId(d.b.id);
  if (!pa || !pb) return terminar(d, pa ? d.a.id : pb ? d.b.id : null, "saiu", pa ? d.b.id : d.a.id);
  if (d.estado === "preparo") {
    const sp = nascimentos(d.vaga);
    for (const [p, ponto] of /** @type {const} */ ([[pa, sp.a], [pb, sp.b]])) {
      if (Math.hypot(p.location.x - ponto.x, p.location.z - ponto.z) > 1.5) p.teleport(ponto, { dimension: p.dimension, facingLocation: sp.meio });
    }
    const resta = PREPARO_SEG - Math.floor((agora - d.t0) / 20);
    if (resta !== d.ultimoSeg) {
      d.ultimoSeg = resta;
      if (resta > 0 && resta <= 3) {
        for (const p of [pa, pb]) {
          mostrarTitulo(p, `§e${resta}`, { entrada: 0, fica: 18, saida: 2 });
          tocar(p, "note.hat", 0.8 + (3 - resta) * 0.2);
        }
      } else if (resta <= 0) comecarLuta(d, pa, pb);
    }
    return;
  }
  // luta
  const dentroA = dentroDaArena(d.vaga, pa.location), dentroB = dentroDaArena(d.vaga, pb.location);
  if (!dentroA || !dentroB) {
    const perdeu = !dentroA ? pa : pb;
    const caiu = perdeu.location.y < nascimentos(d.vaga).a.y - 4;
    return terminar(d, perdeu.id === d.a.id ? d.b.id : d.a.id, caiu ? "queda" : "fora");
  }
  const decorrido = Math.floor((agora - d.tLuta) / 20);
  if (decorrido >= LUTA_MAX_SEG) return terminar(d, null, "tempo");
  if (agora % 20 < TICKS_PASSO) {
    const tempo = relogio(LUTA_MAX_SEG - decorrido);
    pa.onScreenDisplay.setActionBar(textos.HUD(d.b.nome, vida(pb), tempo));
    pb.onScreenDisplay.setActionBar(textos.HUD(d.a.nome, vida(pa), tempo));
    for (const [id, e] of espectadores) {
      if (e.duelo !== d.id) continue;
      jogadorPorId(id)?.onScreenDisplay.setActionBar(textos.HUD_ESPECTADOR(d.a.nome, vida(pa), d.b.nome, vida(pb), tempo));
    }
  }
}

/** @param {Player} p */
function vida(p) {
  const v = p.getComponent("minecraft:health");
  return v ? Math.max(0, Math.ceil(v.currentValue)) : 0;
}

/** @param {Duelo} d @param {Player} pa @param {Player} pb */
function comecarLuta(d, pa, pb) {
  d.estado = "luta";
  d.tLuta = system.currentTick;
  for (const p of [pa, pb]) {
    garantirArmadura(p, kitDe(d.kit));
    p.getComponent("minecraft:health")?.resetToMaxValue(); // os dois começam a luta com a vida cheia
    andar(p, true);
    mostrarTitulo(p, textos.VALENDO, { entrada: 0, fica: 20, saida: 5 });
    tocar(p, "mob.wither.spawn", 1.6);
  }
}

// ------------------------------------------------------------------------------------------------ resultado
/**
 * Fecha a luta. `vencedorId` null = empate. `abandonouId`: quem saiu ou desistiu (perde um pouco mais e espera para a próxima rankeada).
 * @param {Duelo} d @param {string | null} vencedorId @param {keyof typeof textos.MOTIVOS} motivo @param {string} [abandonouId]
 */
export function terminar(d, vencedorId, motivo, abandonouId) {
  if (d.estado !== "luta" && d.estado !== "preparo") return;
  const eraLuta = d.estado === "luta";
  d.estado = "fim";
  // Aposta: só paga o vencedor de uma luta que de fato aconteceu; empate, erro ou saída durante o preparo (antes do "valendo") devolvem tudo.
  // (quem SAIU do jogo no meio da luta: o pagamento espera a janela de reconexão; se a pessoa voltar a tempo a aposta é devolvida, veja apostas.js)
  if (d.aposta) decidirAposta(d.aposta, eraLuta && motivo !== "erro" ? vencedorId : null, !eraLuta ? "preparo" : motivo === "erro" ? "erro" : "empate", eraLuta && motivo === "saiu" ? abandonouId : undefined);
  const rank = d.modo === "rankeado";
  const empate = vencedorId === null;
  const venceA = vencedorId === d.a.id;
  const ra = regDe(d.a.id), rb = regDe(d.b.id);
  ra.n = d.a.nome;
  rb.n = d.b.nome;
  const agora = Date.now();
  let dA = 0, dB = 0, treino = false;
  const antesA = rotuloDivisao(ra.e, ra.jt).texto, antesB = rotuloDivisao(rb.e, rb.jt).texto;
  if (rank && motivo !== "erro") {
    treino = duplaCongelada(historicoDuplas, d.a.id, d.b.id, agora);
    const r = resolver({ elo: ra.e, jt: ra.jt, j: ra.j }, { elo: rb.e, jt: rb.jt, j: rb.j }, empate ? 0.5 : venceA ? 1 : 0, {
      congelado: treino, abandonou: abandonouId === d.a.id ? "a" : abandonouId === d.b.id ? "b" : undefined,
    });
    dA = r.da;
    dB = r.db;
    ra.e = r.a;
    rb.e = r.b;
    if (!treino) {
      ra.j++;
      rb.j++;
      ra.jt++;
      rb.jt++;
      anotarDupla(historicoDuplas, d.a.id, d.b.id, agora);
      ultimoKit.set(chaveDupla(d.a.id, d.b.id), d.kit);
    }
    ra.m = Math.max(ra.m, ra.e);
    rb.m = Math.max(rb.m, rb.e);
  }
  if (abandonouId && rank) castigo.set(abandonouId, system.currentTick + COOLDOWN_ABANDONO_TICKS);
  if (motivo !== "erro" && !(rank && treino)) {
    for (const [reg, eu] of /** @type {const} */ ([[ra, d.a.id], [rb, d.b.id]])) {
      const venceu = !empate && vencedorId === eu;
      const kitReg = Array.isArray(reg.k[d.kit]) ? reg.k[d.kit] : /** @type {[number, number]} */ ([0, 0]);
      if (!empate) kitReg[venceu ? 0 : 1]++;
      reg.k[d.kit] = kitReg;
      if (rank) {
        if (empate) reg.x++;
        else if (venceu) {
          reg.v++;
          reg.s++;
          reg.ms = Math.max(reg.ms, reg.s);
        } else {
          reg.d++;
          reg.s = 0;
        }
      } else if (!empate) {
        if (venceu) reg.cv++;
        else reg.cd++;
      }
    }
  }
  ra.ts = rb.ts = Math.floor(agora / 1000);
  try {
    gravarReg(d.a.id, ra);
    gravarReg(d.b.id, rb);
    if (rank && !treino) {
      let top = topDuelos();
      for (const [id, reg] of /** @type {const} */ ([[d.a.id, ra], [d.b.id, rb]])) if (reg.jt >= PARTIDAS_COLOCACAO) top = atualizarTop(top, { id, n: reg.n, e: reg.e });
      salvarMundo(CH_TOP, top);
      atualizarPlacar();
    }
  } catch (e) {
    registrarErro("Duelos: gravar", e);
  }
  const duracao = d.tLuta ? Math.floor((system.currentTick - d.tLuta) / 20) : 0;
  const nomeV = empate ? "" : venceA ? d.a.nome : d.b.nome, nomeP = empate ? "" : venceA ? d.b.nome : d.a.nome;
  for (const [parte, reg, delta, antes, outro] of /** @type {const} */ ([[d.a, ra, dA, antesA, d.b], [d.b, rb, dB, antesB, d.a]])) {
    const jog = jogadorPorId(parte.id);
    if (!jog) continue;
    andar(jog, true);
    const venceu = !empate && vencedorId === parte.id;
    const novaDiv = divisao(reg);
    const subiu = rank && !treino && rotuloDivisao(reg.e, reg.jt).texto !== antes;
    mostrarTitulo(jog, empate ? textos.EMPATE : venceu ? textos.VITORIA : textos.DERROTA, {
      subtitulo: rank ? (treino ? textos.SUB_TREINO : textos.VAR_ELO(delta, reg.e, novaDiv)) : textos.MODOS[d.modo], entrada: 3, fica: 60, saida: 10,
    });
    tocar(jog, venceu ? "random.totem" : empate ? "note.bass" : "mob.villager.no", 1);
    const s = d.stats[parte.id], so = d.stats[outro.id];
    jog.sendMessage(textos.RESUMO({
      empate, venceu, motivo: textos.MOTIVOS[motivo], oponente: outro.nome, kit: kitDe(d.kit).nome, mapa: mapaDaVaga(d.vaga).nome, duracao: relogio(duracao),
      dano: Math.round(s.dano), danoOutro: Math.round(so.dano), golpes: s.golpes, flechas: s.flechas, macas: s.macas,
      elo: rank ? (treino ? textos.TREINO : textos.VAR_ELO(delta, reg.e, novaDiv)) : textos.CASUAL_FIM,
    }));
    if (subiu) jog.sendMessage(textos.NOVA_DIVISAO(novaDiv));
  }
  for (const [id, e] of espectadores) if (e.duelo === d.id) msg(jogadorPorId(id), empate ? textos.ESP_EMPATE : textos.FIM_LINHA(nomeV, nomeP, textos.MOTIVOS[motivo]));
  if (rank && !treino) {
    for (const [reg, nome, antes] of /** @type {const} */ ([[ra, d.a.nome, antesA], [rb, d.b.nome, antesB]])) {
      const dv = divisaoDe(reg.e);
      if (reg.jt >= PARTIDAS_COLOCACAO && DIVISOES.indexOf(dv) >= 3 && !antes.startsWith(dv.nome)) world.sendMessage(textos.SUBIU_DIVISAO(nome, `${dv.cor}${dv.nome}`));
    }
  }
  emitir("duelo", {
    modo: d.modo, kit: kitDe(d.kit).nome, mapa: mapaDaVaga(d.vaga).nome, motivo, dur: duracao, treino,
    a: { id: d.a.id, nome: d.a.nome, elo: ra.e, d: dA, div: rotuloDivisao(ra.e, ra.jt).texto, v: ra.v, p: ra.d },
    b: { id: d.b.id, nome: d.b.nome, elo: rb.e, d: dB, div: rotuloDivisao(rb.e, rb.jt).texto, v: rb.v, p: rb.d },
    vencedor: empate ? "" : venceA ? "a" : "b",
  });
  system.runTimeout(() => finalizar(d), FIM_TICKS);
}

/** Recolhe o que sobrou na arena, devolve os dois (e quem assistia) e oferece a revanche fora do rankeado. @param {Duelo} d */
function finalizar(d) {
  limparArena(d.vaga);
  let faltam = 0;
  const voltaram = new Set();
  const concluir = () => {
    if (--faltam > 0) return;
    liberarVaga(d);
    if (d.aposta) system.runTimeout(() => tentarPendencias(), 10); // o inventário voltou: já dá para entregar o item da aposta
    if (d.modo !== "rankeado" && voltaram.size === 2) void oferecerRevanche(d);
  };
  for (const parte of [d.a, d.b]) {
    porJogador.delete(parte.id);
    const p = jogadorPorId(parte.id);
    if (!p) continue; // saiu do jogo: as coisas voltam no próximo login (recuperação do guarda-volumes)
    faltam++;
    andar(p, true);
    liberar(p, (certo) => {
      if (certo && p.isValid) {
        limparCombate(p);
        voltaram.add(p.id);
      }
      concluir();
    });
  }
  for (const [id, e] of [...espectadores]) {
    if (e.duelo !== d.id) continue;
    const p = jogadorPorId(id);
    if (p) pararDeAssistir(p);
    else espectadores.delete(id);
  }
  if (faltam === 0) {
    liberarVaga(d);
    if (d.aposta) system.runTimeout(() => tentarPendencias(), 10);
  } else system.runTimeout(() => liberarVaga(d), 20 * 30); // se algo travar, a arena não fica presa para sempre
}

/** Os dois de volta e online: pergunta a cada um se quer revanche (vale se os dois aceitarem em 20 s). @param {Duelo} d */
async function oferecerRevanche(d) {
  const pa = jogadorPorId(d.a.id), pb = jogadorPorId(d.b.id);
  if (!pa || !pb) return;
  const pergunta = (/** @type {Player} */ p, /** @type {string} */ outro) => confirmar(p, { titulo: textos.REVANCHE_TITULO, texto: textos.REVANCHE_TEXTO(outro, kitDe(d.kit).nome), sim: textos.REVANCHE_SIM, nao: textos.REVANCHE_NAO });
  const t0 = Date.now();
  const [sa, sb] = await Promise.all([pergunta(pa, d.b.nome), pergunta(pb, d.a.nome)]);
  if (!sa || !sb || Date.now() - t0 > 20000) {
    for (const p of [pa, pb]) if (p.isValid) msg(p, textos.REVANCHE_NAO_ROLOU);
    return;
  }
  const a = jogadorPorId(d.a.id), b = jogadorPorId(d.b.id);
  if (!a || !b) return;
  const imp = impedimento(a) ?? impedimento(b);
  if (imp) return msg(a, imp);
  const vaga = vagaLivre(mapaDaVaga(d.vaga).id);
  if (vaga < 0) return msg(a, textos.SEM_ARENA);
  iniciar({ id: a.id, nome: a.name }, { id: b.id, nome: b.name }, { modo: d.modo === "casual" ? "casual" : "desafio", kit: d.kit, vaga });
}

/** Remove itens, flechas, pérolas e cargas de vento soltos da arena. @param {number} vaga */
function limparArena(vaga) {
  const dim = dimDuelos();
  if (!dim) return;
  try {
    for (const e of dim.getEntities({ location: nascimentos(vaga).meio, maxDistance: 40 })) if (!(e instanceof Player)) e.remove();
  } catch (e) {
    registrarErro("Duelos: limpar arena", e);
  }
}

// ------------------------------------------------------------------------------------------------ espectadores
/**
 * Assiste um duelo (`duelo` = id) ou só visita uma arena livre (`duelo` = -1, por 2 minutos). Entra pelo guarda-volumes, como espectador.
 * @param {Player} p @param {number} duelo @param {number} vaga
 */
export function assistir(p, duelo, vaga) {
  const imp = impedimento(p) ?? (fila.has(p.id) ? textos.SAIA_DA_FILA : undefined);
  if (imp) return erro(p, imp);
  const dim = dimDuelos();
  if (!dim) return erro(p, textos.NAO_PODE.desligado);
  admitindoEspectador.add(p.id);
  admitir(p, (certo, motivo) => {
    admitindoEspectador.delete(p.id);
    if (!certo) return erro(p, motivo ?? textos.FALHA_ENTRADA);
    if (duelo !== -1 && !duelos.has(duelo)) {
      erro(p, textos.DUELO_ACABOU);
      return liberar(p);
    }
    try {
      const sp = nascimentos(vaga);
      p.setGameMode(/** @type {any} */ ("Spectator"));
      p.teleport(sp.camarote, { dimension: dim, facingLocation: sp.meio });
      espectadores.set(p.id, { duelo, ate: system.currentTick + VISITA_MAX_TICKS });
      msg(p, duelo === -1 ? textos.VISITANDO(mapaDaVaga(vaga).nome) : textos.ASSISTINDO);
    } catch (e) {
      registrarErro("Duelos: assistir", e);
      liberar(p);
    }
  });
}

/** @param {Player} p */
function pararDeAssistir(p) {
  espectadores.delete(p.id);
  liberar(p, () => {
    if (p.isValid) msg(p, textos.PAROU_DE_ASSISTIR);
  });
}

// ------------------------------------------------------------------------------------------------ estatísticas da luta
world.afterEvents.entityHurt.subscribe(({ hurtEntity, damageSource, damage }) => {
  try {
    if (!(hurtEntity instanceof Player)) return;
    const atq = damageSource.damagingEntity;
    if (!(atq instanceof Player)) return;
    const d = duelos.get(porJogador.get(hurtEntity.id) ?? -1);
    if (!d || d.estado !== "luta" || porJogador.get(atq.id) !== d.id) return;
    const s = d.stats[atq.id];
    if (!s) return;
    s.dano += damage;
    if (String(damageSource.cause) === "projectile") s.flechas++;
    else s.golpes++;
  } catch {
    // estatística não é essencial
  }
});
world.afterEvents.itemCompleteUse.subscribe(({ source, itemStack }) => {
  try {
    if (itemStack.typeId !== "minecraft:golden_apple") return;
    const d = duelos.get(porJogador.get(source.id) ?? -1);
    if (d?.stats[source.id]) d.stats[source.id].macas++;
  } catch {
    // idem
  }
});

// ------------------------------------------------------------------------------------------------ regras dentro da dimensão
const livre = (/** @type {Player} */ p) => ehStaff(p) && !porJogador.has(p.id) && !espectadores.has(p.id) && String(p.getGameMode()) === "Creative";

/** Dano: só o oponente fere, só durante a luta; o golpe fatal vira fim de duelo (ninguém morre de verdade). */
world.beforeEvents.entityHurt.subscribe((ev) => {
  try {
    const alvo = ev.hurtEntity;
    if (!(alvo instanceof Player)) return;
    const did = porJogador.get(alvo.id);
    if (did === undefined) {
      if (alvo.dimension.id === DIM_DUELOS && !livre(alvo)) ev.cancel = true; // espectador ou visitante nunca leva dano
      return;
    }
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
    const vidaC = alvo.getComponent("minecraft:health");
    if (!vidaC) return;
    const efetivo = ev.damage * (1 - reducaoArmadura(alvo)); // o jogo tira a armadura do dano depois deste evento
    if (vidaC.currentValue - efetivo <= 0) {
      ev.cancel = true;
      system.run(() => terminar(d, oponente, "morte"));
    } else if (vidaC.currentValue - ev.damage <= 0) {
      ev.damage = Math.max(0, vidaC.currentValue - 1); // segurança: ninguém morre de verdade no duelo (o próximo golpe decide)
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
const PERMITIDOS = new Set(["minecraft:item", "minecraft:xp_orb", "minecraft:arrow", "minecraft:ender_pearl", "minecraft:snowball", "minecraft:egg", "minecraft:thrown_trident", "minecraft:splash_potion", "minecraft:wind_charge_projectile", "minecraft:breeze_wind_charge_projectile"]);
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

// quem sai do jogo no meio: perde (e no rankeado leva a penalidade de abandono). As coisas voltam no próximo login.
world.afterEvents.playerLeave.subscribe(({ playerId }) => {
  try {
    fila.delete(playerId);
    desafios.delete(playerId);
    espectadores.delete(playerId);
    admitindoEspectador.delete(playerId);
    const d = duelos.get(porJogador.get(playerId) ?? -1);
    if (!d) return;
    if (d.estado === "encontrado" || d.estado === "admitindo") return cancelar(d, playerId);
    if (d.estado === "preparo" || d.estado === "luta") terminar(d, playerId === d.a.id ? d.b.id : d.a.id, "saiu", playerId);
    else porJogador.delete(playerId);
  } catch (e) {
    registrarErro("Duelos: saída", e);
  }
});

// entrada no servidor: garante que ninguém fique com o andar travado (servidor caiu no meio do preparo)
world.afterEvents.playerSpawn.subscribe(({ player, initialSpawn }) => {
  if (initialSpawn) return void andar(player, true);
  // renascimento inesperado (algo matou de verdade): não deixa a pessoa presa, encerra e devolve
  const d = duelos.get(porJogador.get(player.id) ?? -1);
  if (d && (d.estado === "luta" || d.estado === "preparo")) terminar(d, player.id === d.a.id ? d.b.id : d.a.id, "erro");
});

// /vulpus:sairminigame também sai da fila, desiste ou para de assistir
const sairAntigo = ganchos.sair;
ganchos.sair = (p) => (emDuelo(p) || fila.has(p.id) || espectadores.has(p.id) ? sairDaFilaOuDesistir(p) : sairAntigo(p));

// ------------------------------------------------------------------------------------------------ placar flutuante (a staff põe no lobby)
function textoPlacar() {
  const top = topDuelos().slice(0, 10);
  const linhas = top.map((t, i) => textos.PLACAR_LINHA(i + 1, t.n, `${divisaoDe(t.e).cor}${rotuloDivisao(t.e).texto}`, t.e));
  return textos.PLACAR(temporadaAtual(), linhas);
}
function atualizarPlacar() {
  const pt = lerMundo(CH_PLACAR, undefined);
  if (pt && typeof pt === "object") manterTexto(TAG_PLACAR, pt, textoPlacar());
}
world.afterEvents.worldLoad.subscribe(() => system.runTimeout(atualizarPlacar, 200));

// ------------------------------------------------------------------------------------------------ construção das arenas (Dono)

/** Promessa com tempo-limite (a criação da área carregada às vezes nunca responde). @template T @param {Promise<T>} p @param {number} ms @param {string} oque */
function comLimite(p, ms, oque) {
  return new Promise((resolve, reject) => {
    const id = system.runTimeout(() => reject(new Error(`${oque}: sem resposta em ${Math.round(ms / 1000)} s`)), Math.ceil(ms / 50));
    p.then(
      (v) => {
        system.clearRun(id);
        resolve(v);
      },
      (e) => {
        system.clearRun(id);
        reject(e);
      },
    );
  });
}

/**
 * Constrói uma arena em pedaços (system.runJob), contando os passos para mostrar o progresso. Para sozinha se passar do limite.
 * @param {Dimension} dim @param {number} vaga @param {(passo: number) => void} aoPasso @returns {Promise<{ falhas: number, primeira: string }>}
 */
function executarArena(dim, vaga, aoPasso) {
  /** @type {number | undefined} */
  let job;
  const trabalho = new Promise((resolve, reject) => {
    const pincel = new PincelMundo(dim);
    const gen = construirArena(pincel, vaga);
    job = system.runJob(
      (function* () {
        try {
          let passo = 0;
          for (const _ of gen) {
            aoPasso(++passo);
            yield;
          }
          resolve({ falhas: pincel.falhas, primeira: pincel.primeiraFalha });
        } catch (e) {
          reject(e);
        }
      })(),
    );
  });
  return comLimite(trabalho, 4 * 60 * 1000, `arena ${vaga + 1}`).catch((e) => {
    try {
      if (job !== undefined) system.clearJob(job);
    } catch {
      // já acabou
    }
    throw e;
  });
}

/**
 * Abre a área carregada da arena por COMANDO (o createTickingArea do script fica pendurado em certos chunks da dimensão própria, como
 * nos Ecos). Nunca lança. `folga`: blocos a mais em cada lado.
 * @param {Dimension} dim @param {string} nome @param {{ from: { x: number, z: number }, to: { x: number, z: number } }} a @param {number} [folga]
 */
function abrirArea(dim, nome, a, folga = 16) {
  try {
    // folga de 1 chunk em cada lado: a borda da caixa às vezes fica de fora (8x8 = 64 chunks, abaixo do limite de 100)
    const r = dim.runCommand(`tickingarea add ${a.from.x - folga} ${CHAO} ${a.from.z - folga} ${a.to.x + folga} ${CHAO} ${a.to.z + folga} ${nome}`);
    return r && r.successCount > 0 ? { ok: true, erro: "" } : { ok: false, erro: "o comando tickingarea não foi aceito" };
  } catch (e) {
    return { ok: false, erro: String(e).slice(0, 80) };
  }
}

/** Solta a área da arena (pelo comando e pelo script). @param {Dimension} dim @param {string} nome */
function soltarArea(dim, nome) {
  try {
    dim.runCommand(`tickingarea remove ${nome}`);
  } catch {
    // não existia
  }
  try {
    if (world.tickingAreaManager.getTickingArea(nome)) world.tickingAreaManager.removeTickingArea(nome);
  } catch {
    // já saiu
  }
}

/**
 * Espera todos os chunks da área carregarem (lê um bloco no meio de cada chunk a cada 4 ticks). Devolve os que faltaram (vazio = tudo pronto).
 * @param {Dimension} dim @param {{ from: { x: number, z: number }, to: { x: number, z: number } }} a @param {number} ticks
 */
function esperarArea(dim, a, ticks) {
  /** @type {{ x: number, y: number, z: number }[]} */
  const pontos = [];
  for (let cx = Math.floor(a.from.x / 16); cx <= Math.floor(a.to.x / 16); cx++) {
    for (let cz = Math.floor(a.from.z / 16); cz <= Math.floor(a.to.z / 16); cz++) pontos.push({ x: cx * 16 + 8, y: CHAO, z: cz * 16 + 8 });
  }
  const max = Math.max(1, Math.ceil(ticks / 4));
  /** @type {Promise<{ x: number, y: number, z: number }[]>} */
  return new Promise((resolve) => {
    let n = 0;
    const confere = () => {
      let faltam = pontos;
      try {
        faltam = pontos.filter((p) => !(dim.isChunkLoaded(p) && !!dim.getBlock(p)));
      } catch {
        faltam = pontos;
      }
      if (faltam.length === 0 || ++n >= max) return resolve(faltam);
      system.runTimeout(confere, 4);
    };
    confere();
  });
}

/** Passos aproximados de cada arena (para a porcentagem do progresso). */
const PASSOS_ESTIMADOS = 60;
let progressoTexto = "";

/**
 * Constrói as arenas. `todas`: reconstrói tudo; senão só as que faltam. Cada arena é independente: uma que falhar é avisada e a
 * construção segue para a próxima; as prontas já valem para duelar.
 * Sem `quem` (console do servidor: `scriptevent vulpus:dev duelos`), os avisos vão para o log.
 * @param {Player | undefined} quem @param {boolean} [todas]
 */
export async function construirArenas(quem, todas = false) {
  /** @param {(p: Player, texto: string) => any} fn @param {string} texto */
  const diz = (fn, texto) => (quem?.isValid ? fn(quem, texto) : console.warn(`[Duelos] ${texto.replace(/§./g, "")}`));
  if (quem && !ehDono(quem)) return diz(erro, textos.SO_DONO);
  if (construindo) return diz(erro, textos.OCUPADO);
  if (todas && (duelos.size > 0 || espectadores.size > 0)) return diz(erro, textos.OCUPADO);
  const dim = dimDuelos();
  if (!dim) return diz(erro, textos.SEM_DIMENSAO);
  const prontas = vagasProntas();
  const alvo = Array.from({ length: VAGAS }, (_, i) => i).filter((v) => todas || !prontas.has(v));
  if (alvo.length === 0) return diz(ok, textos.TODAS_PRONTAS(VAGAS));
  construindo = true;
  if (todas) salvarMundo(CH_VAGAS, []);
  diz(msg, textos.CONSTRUINDO(alvo.length));
  const gerente = world.tickingAreaManager;
  let feitas = 0;
  /** @type {string[]} */
  const falhas = [];
  const mostrar = () => {
    if (quem?.isValid && progressoTexto) quem.onScreenDisplay.setActionBar(progressoTexto);
  };
  const relogio = system.runInterval(mostrar, 20);
  try {
    /** @type {string[]} áreas de 1 chunk abertas para a arena atual */
    const extras = [];
    for (const [i, vaga] of alvo.entries()) {
      const nome = `vulpus_duelo_${vaga}`;
      const a = areaDaVaga(vaga);
      const mapa = mapaDaVaga(vaga).nome;
      progressoTexto = textos.PROGRESSO(i + 1, alvo.length, mapa, 0, "carregando a área");
      try {
        soltarArea(dim, nome); // sobra de uma tentativa anterior (as áreas sobrevivem a um reinício)
        const aberta = abrirArea(dim, nome, a);
        if (!aberta.ok) {
          // sem o comando: tenta pelo script (com tempo-limite; na dimensão própria ele às vezes nunca responde)
          try {
            await comLimite(gerente.createTickingArea(nome, { dimension: dim, from: a.from, to: a.to }), 20000, "área carregada");
          } catch (e) {
            throw new Error(`não consegui carregar a área (${aberta.erro}; ${String(e).slice(0, 60)})`);
          }
        }
        // só constrói com TODOS os chunks da arena carregados (antes conferia só o meio, e os cantos falhavam)
        let faltam = await esperarArea(dim, a, 20 * 30);
        if (faltam.length > 0) {
          // segunda tentativa (como nos Ecos): uma área de 1 chunk para cada chunk que não carregou
          for (const f of faltam) {
            const cx = Math.floor(f.x / 16), cz = Math.floor(f.z / 16);
            const um = `${nome}_c${cx}_${cz}`;
            soltarArea(dim, um);
            if (abrirArea(dim, um, { from: { x: cx * 16, z: cz * 16 }, to: { x: cx * 16 + 15, z: cz * 16 + 15 } }, 0).ok) extras.push(um);
          }
          faltam = await esperarArea(dim, a, 20 * 90);
        }
        if (faltam.length > 0) throw new Error(`a área não terminou de carregar (${faltam.length} chunk(s) faltando, ex.: x ${faltam[0].x} z ${faltam[0].z}); tente de novo`);
        const r = await executarArena(dim, vaga, (passo) => {
          progressoTexto = textos.PROGRESSO(i + 1, alvo.length, mapa, Math.min(99, Math.round((passo / PASSOS_ESTIMADOS) * 100)), "construindo");
        });
        if (r.falhas > 60) throw new Error(`${r.falhas} blocos falharam (primeira: ${r.primeira || "?"})`);
        marcarVaga(vaga, true);
        feitas++;
        diz(msg, textos.ARENA_PRONTA(vaga + 1, mapa, feitas, alvo.length));
      } catch (e) {
        registrarErro(`Duelos: arena ${vaga + 1}`, e);
        falhas.push(`${vaga + 1} (${mapa}): ${String(e).slice(0, 80)}`);
        diz(erro, textos.ARENA_FALHOU(vaga + 1, mapa, String(e).slice(0, 120)));
      } finally {
        soltarArea(dim, nome);
        for (const um of extras.splice(0)) soltarArea(dim, um);
      }
    }
    if (falhas.length === 0) diz(ok, textos.CONSTRUIDO(feitas));
    else diz(erro, textos.CONSTRUCAO_PARCIAL(feitas, alvo.length));
  } finally {
    system.clearRun(relogio);
    progressoTexto = "";
    construindo = false;
  }
}

/** Destrava uma construção que ficou presa (servidor caiu no meio, por exemplo). @param {Player} quem */
export function destravarConstrucao(quem) {
  if (!ehDono(quem)) return erro(quem, textos.SO_DONO);
  construindo = false;
  progressoTexto = "";
  ok(quem, textos.DESTRAVADO);
}

/** Nova temporada (Dono): guarda o top 3, zera o ranking; cada ELO volta metade do caminho a 1000 na próxima vez que a pessoa jogar. @param {Player} quem */
export function novaTemporada(quem) {
  if (!ehDono(quem)) return erro(quem, textos.SO_DONO);
  const t = temporadaAtual();
  const hist = lerMundo(CH_HIST, []);
  const lista = Array.isArray(hist) ? hist : [];
  lista.unshift({ t, top: topDuelos().slice(0, 3).map((x) => ({ n: x.n, e: x.e })), fim: Date.now() });
  salvarMundo(CH_HIST, lista.slice(0, 12));
  salvarMundo(CH_TOP, []);
  salvarMundo(CH_TEMPORADA, t + 1);
  marcarTodos(false, true); // na temporada nova todo mundo volta para a colocação: o Discord e o site também
  atualizarPlacar();
  world.sendMessage(textos.TEMPORADA_NOVA(t + 1, lista[0].top));
}

// ------------------------------------------------------------------------------------------------ menus do jogador
/** @param {Player} player @param {() => any} [voltar] */
export async function menuDuelos(player, voltar) {
  const aqui = () => menuDuelos(player, voltar);
  const r = regDe(player.id);
  const naFila = fila.get(player.id);
  const top = topDuelos();
  const pos = top.findIndex((t) => t.id === player.id);
  const dsf = desafios.get(player.id);
  const lista = new Lista(textos.TITULO).texto(
    textos.CORPO_MENU({
      divisao: divisao(r), elo: r.e, v: r.v, d: r.d, x: r.x, seq: r.s, temporada: temporadaAtual(), pos: pos >= 0 ? pos + 1 : 0,
      fila: naFila ? textos.NA_FILA(textos.MODOS[naFila.modo], relogio((system.currentTick - naFila.desde) / 20)) : "", ativos: duelos.size,
    }),
  );
  if (dsf && dsf.expira > Date.now()) {
    lista.botao(textos.BOTAO_ACEITAR(dsf.deNome), ICONES.sim, (p) => responderDesafio(p, true));
    lista.botao(textos.BOTAO_RECUSAR, ICONES.nao, (p) => responderDesafio(p, false));
  }
  if (naFila || emDuelo(player) || espectadores.has(player.id)) lista.botao(textos.BOTAO_SAIR_FILA, ICONES.voltar, (p) => sairDaFilaOuDesistir(p));
  else {
    lista.botao(textos.BOTAO_RANKEADO, ICONES.trofeu, (p) => entrarNaFila(p, "rankeado"));
    lista.botao(textos.BOTAO_CASUAL, ICONES.nova, (p) => escolherKitCasual(p, aqui));
    lista.botao(textos.BOTAO_DESAFIAR, ICONES.jogador, (p) => menuDesafiar(p, aqui));
  }
  lista.botao(textos.BOTAO_ASSISTIR(duelos.size), ICONES.online, (p) => menuAssistir(p, aqui));
  lista.botao(textos.BOTAO_KITS, ICONES.nova, (p) => menuKits(p, aqui));
  lista.botao(textos.BOTAO_ARENAS, ICONES.mundo, (p) => menuArenas(p, aqui));
  lista.botao(textos.BOTAO_RANKING, ICONES.trofeu, (p) => menuRankingDuelos(p, aqui));
  lista.botao(textos.BOTAO_STATS, ICONES.perfil, (p) => menuEstatisticas(p, aqui));
  lista.botao(textos.BOTAO_COMO, ICONES.regras, (p) => new Lista(textos.BOTAO_COMO).texto(textos.COMO).voltar(aqui).abrir(p));
  await lista.voltar(voltar).abrir(player);
}

/** @param {Player} player @param {() => any} voltar */
async function escolherKitCasual(player, voltar) {
  const opcoes = [textos.QUALQUER, ...KITS.map((k) => k.nome)];
  const r = await perguntar(player, textos.ESCOLHA_KIT, [{ tipo: "lista", rotulo: textos.ROTULO_KIT, opcoes, padrao: 0 }]);
  if (!r) return voltar();
  entrarNaFila(player, "casual", r[0] === 0 ? "qualquer" : KITS[r[0] - 1].id);
}

/** @param {Player} player @param {() => any} voltar */
async function menuDesafiar(player, voltar) {
  const outros = world.getAllPlayers().filter((p) => p.id !== player.id && !porJogador.has(p.id) && !espectadores.has(p.id));
  if (outros.length === 0) {
    erro(player, textos.NINGUEM_PARA_DESAFIAR);
    return voltar();
  }
  /** @type {import("../core/forms.js").Campo[]} */
  const campos = [
    { tipo: "lista", rotulo: textos.ROTULO_JOGADOR, opcoes: outros.map((p) => p.name), padrao: 0 },
    { tipo: "lista", rotulo: textos.ROTULO_KIT, opcoes: KITS.map((k) => k.nome), padrao: 0 },
    { tipo: "lista", rotulo: textos.ROTULO_MAPA, opcoes: [textos.ALEATORIO, ...MAPAS.map((m) => m.nome)], padrao: 0 },
  ];
  const opcoesAposta = opcoesDeAposta(); // só tem mais que "Sem aposta" se a staff deixou ligado
  if (opcoesAposta.length > 1) campos.push({ tipo: "lista", rotulo: textosApostas.ROTULO_APOSTA, opcoes: opcoesAposta.map((o) => o.rotulo), padrao: 0 });
  const r = await perguntar(player, textos.BOTAO_DESAFIAR, campos);
  if (!r) return voltar();
  const alvo = outros[r[0]];
  if (!alvo?.isValid) return erro(player, textos.ALVO_OCUPADO("?"));
  const tipoAposta = opcoesAposta.length > 1 ? opcoesAposta[r[3]]?.id ?? "nenhuma" : "nenhuma";
  const aposta = tipoAposta === "nenhuma" ? undefined : await montarProposta(player, alvo, tipoAposta);
  if (tipoAposta !== "nenhuma" && !aposta) return voltar(); // desistiu ou não podia apostar (já foi avisado); nada foi tirado
  if (!alvo.isValid) return erro(player, textos.ALVO_OCUPADO(alvo.name));
  desafiar(player, alvo, KITS[r[1]].id, r[2] === 0 ? "" : MAPAS[r[2] - 1].id, aposta ?? undefined);
}

/** @param {Player} player @param {() => any} voltar */
async function menuAssistir(player, voltar) {
  const ativos = [...duelos.values()].filter((d) => d.estado === "preparo" || d.estado === "luta");
  const lista = new Lista(textos.TITULO_ASSISTIR).texto(ativos.length ? textos.ASSISTIR_CORPO : textos.NENHUM_DUELO);
  for (const d of ativos) {
    lista.botao(textos.LINHA_DUELO(d.a.nome, d.b.nome, kitDe(d.kit).nome, mapaDaVaga(d.vaga).nome, textos.MODOS[d.modo]), ICONES.online, (p) => assistir(p, d.id, d.vaga));
  }
  await lista.voltar(voltar).abrir(player);
}

/** Prévia dos kits e o veto do rankeado. @param {Player} player @param {() => any} voltar */
async function menuKits(player, voltar) {
  const aqui = () => menuKits(player, voltar);
  const r = regDe(player.id);
  const lista = new Lista(textos.TITULO_KITS).texto(textos.KITS_CORPO(r.veto ? kitDe(r.veto).nome : ""));
  for (const k of KITS) {
    const [v, d] = Array.isArray(r.k[k.id]) ? r.k[k.id] : /** @type {[number, number]} */ ([0, 0]);
    lista.botao(textos.BOTAO_KIT(k.nome, k.id === r.veto, v, d), k.icone, (p) => menuKit(p, k, aqui));
  }
  await lista.voltar(voltar).abrir(player);
}

/** @param {Player} player @param {Kit} k @param {() => any} voltar */
async function menuKit(player, k, voltar) {
  const r = regDe(player.id);
  const vetado = r.veto === k.id;
  const itens = [nomeItem(k.capacete), nomeItem(k.peitoral), nomeItem(k.calca), nomeItem(k.botas), ...(k.escudo ? [textos.NOME_ITEM.shield] : []), ...k.itens.map(nomeItem)];
  const lista = new Lista(k.nome).texto(textos.KIT_DETALHE(k.desc, itens));
  lista.botao(vetado ? textos.BOTAO_TIRAR_VETO : textos.BOTAO_VETAR, vetado ? ICONES.sim : ICONES.nao, (p) => {
    const reg = regDe(p.id);
    reg.veto = vetado ? "" : k.id;
    gravarReg(p.id, reg);
    msg(p, vetado ? textos.VETO_TIRADO : textos.VETO_POSTO(k.nome));
    return voltar();
  });
  await lista.voltar(voltar).abrir(player);
}

/** Prévia das arenas: descrição e visita (espectador) a uma arena livre. @param {Player} player @param {() => any} voltar */
async function menuArenas(player, voltar) {
  const lista = new Lista(textos.TITULO_ARENAS).texto(textos.ARENAS_CORPO);
  for (const m of MAPAS) {
    lista.botao(m.nome, ICONES.mundo, async (p) => {
      const tela = new Lista(m.nome).texto(`§f${m.desc}\n\n${textos.ARENA_VISITA}`);
      tela.botao(textos.BOTAO_VISITAR, ICONES.tpa, (q) => {
        const vaga = vagaLivre(m.id);
        if (vaga < 0) return erro(q, textos.ARENA_OCUPADA);
        assistir(q, -1, vaga);
      });
      await tela.voltar(() => menuArenas(p, voltar)).abrir(p);
    });
  }
  await lista.voltar(voltar).abrir(player);
}

/** @param {Player} player @param {() => any} voltar */
async function menuRankingDuelos(player, voltar) {
  const top = topDuelos();
  const linhas = top.map((t, i) => textos.RANKING_LINHA(i + 1, t.n, `${divisaoDe(t.e).cor}${rotuloDivisao(t.e).texto}`, t.e, t.id === player.id));
  const hist = lerMundo(CH_HIST, []);
  const anterior = Array.isArray(hist) && hist[0] ? textos.TEMPORADA_ANTERIOR(hist[0].t, hist[0].top) : "";
  await new Lista(textos.RANKING_TITULO(temporadaAtual())).texto((linhas.length ? linhas.join("\n") : textos.RANKING_VAZIO) + anterior).voltar(voltar).abrir(player);
}

/** @param {Player} player @param {() => any} voltar */
async function menuEstatisticas(player, voltar) {
  const r = regDe(player.id);
  const porKit = KITS.map((k) => {
    const [v, d] = Array.isArray(r.k[k.id]) ? r.k[k.id] : /** @type {[number, number]} */ ([0, 0]);
    return v + d ? textos.STATS_KIT(k.nome, v, d) : "";
  }).filter(Boolean);
  await new Lista(textos.BOTAO_STATS).texto(textos.STATS({ divisao: divisao(r), elo: r.e, m: r.m, v: r.v, d: r.d, x: r.x, s: r.s, ms: r.ms, cv: r.cv, cd: r.cd, jt: r.jt, j: r.j, porKit })).voltar(voltar).abrir(player);
}

// ------------------------------------------------------------------------------------------------ painel da staff
/** @param {Player} player @param {() => any} [voltar] */
export async function menuDuelosStaff(player, voltar) {
  if (!ehStaff(player)) return erro(player, textos.SO_EQUIPE);
  const aqui = () => menuDuelosStaff(player, voltar);
  const ativos = [...duelos.values()];
  const corpo = [
    textos.STATUS_ARENAS(vagasProntas().size, VAGAS, [...Array.from({ length: VAGAS }, (_, i) => i)].filter((v) => !vagasProntas().has(v)).map((v) => v + 1), construindo, progressoTexto),
    `§7Dimensão: ${dimDuelos() ? "§aok" : "§causente (reinicie o servidor)"} §7· temporada §f${temporadaAtual()}`,
    `§7Duelos: §f${ativos.length}§7/${VAGAS} · fila: §f${fila.size}§7 · assistindo: §f${espectadores.size}`,
    ...ativos.map((d) => `§8- §f${d.a.nome} §7x §f${d.b.nome} §7(${textos.MODOS[d.modo]}, ${d.estado}, ${mapaDaVaga(d.vaga).nome})`),
  ].join("\n");
  const lista = new Lista(textos.TITULO_STAFF).texto(corpo);
  if (ehDono(player)) {
    if (vagasProntas().size < VAGAS) {
      lista.botao(textos.BOTAO_CONSTRUIR_FALTAM(VAGAS - vagasProntas().size), ICONES.nova, async (p) => {
        if (!ehDono(p)) return;
        if (await confirmar(p, { titulo: textos.BOTAO_CONSTRUIR, texto: textos.CONFIRMA_FALTAM(VAGAS - vagasProntas().size) })) await construirArenas(p, false);
      });
    }
    lista.botao(textos.BOTAO_RECONSTRUIR, ICONES.nova, async (p) => {
      if (!ehDono(p)) return;
      if (await confirmar(p, { titulo: textos.BOTAO_RECONSTRUIR, texto: textos.CONFIRMA_CONSTRUIR(VAGAS) })) await construirArenas(p, true);
    });
    if (construindo) lista.botao(textos.BOTAO_DESTRAVAR, ICONES.apagar, async (p) => destravarConstrucao(p));
    lista.botao(textos.BOTAO_TEMPORADA, ICONES.trofeu, async (p) => {
      if (!ehDono(p)) return;
      if (await confirmar(p, { titulo: textos.BOTAO_TEMPORADA, texto: textos.CONFIRMA_TEMPORADA(temporadaAtual()) })) novaTemporada(p);
      await aqui();
    });
  }
  lista.botao(textosApostas.BOTAO_STAFF, ICONES.trofeu, (p) => menuApostasStaff(p, aqui));
  lista.botao(textos.BOTAO_PLACAR_AQUI, ICONES.spawn, async (p) => {
    const l = p.location;
    salvarMundo(CH_PLACAR, { x: Math.floor(l.x) + 0.5, y: Math.floor(l.y) + 2.2, z: Math.floor(l.z) + 0.5, d: p.dimension.id });
    atualizarPlacar();
    ok(p, textos.PLACAR_POSTO);
    await aqui();
  });
  if (lerMundo(CH_PLACAR, undefined)) {
    lista.botao(textos.BOTAO_PLACAR_TIRAR, ICONES.apagar, async (p) => {
      salvarMundo(CH_PLACAR, undefined);
      manterTexto(TAG_PLACAR, undefined, "");
      ok(p, textos.PLACAR_TIRADO);
      await aqui();
    });
  }
  lista.botao(textos.BOTAO_ENCERRAR, ICONES.apagar, async (p) => {
    if (!ehStaff(p)) return;
    let n = 0;
    for (const d of [...duelos.values()]) {
      if (d.estado === "encontrado" || d.estado === "admitindo") cancelar(d);
      else terminar(d, null, "erro");
      n++;
    }
    msg(p, n ? textos.ENCERRADOS(n) : textos.NENHUM_DUELO);
    await aqui();
  });
  lista.botao(textos.BOTAO_LIMPAR_FILA, ICONES.voltar, async (p) => {
    const n = fila.size;
    fila.clear();
    msg(p, textos.FILA_LIMPA(n));
    await aqui();
  });
  lista.botao(textos.BOTAO_VISITAR_STAFF, ICONES.tpa, async (p) => {
    const dim = dimDuelos();
    if (!dim || !pronto()) {
      erro(p, textos.NAO_PODE.desligado);
      return aqui();
    }
    const r = await perguntar(p, textos.BOTAO_VISITAR_STAFF, [{ tipo: "lista", rotulo: textos.ROTULO_MAPA, opcoes: Array.from({ length: VAGAS }, (_, i) => `${i + 1}: ${mapaDaVaga(i).nome}`), padrao: 0 }]);
    if (r) p.teleport(nascimentos(r[0]).camarote, { dimension: dim, facingLocation: nascimentos(r[0]).meio });
  });
  await lista.voltar(voltar).abrir(player);
}

registrarComando({ nome: "duelos", descricao: textos.CMD_DUELOS }, (p) => menuDuelos(p));
registrarComando({ nome: "sairduelo", descricao: textos.CMD_SAIR }, (p) => sairDaFilaOuDesistir(p));
registrarComando({ nome: "desafiar", descricao: textos.CMD_DESAFIAR, parametros: [{ nome: "jogador", tipo: "jogador" }] }, (p, [alvo]) => {
  if (!(alvo instanceof Player)) return erro(p, textos.ALVO_OCUPADO("?"));
  desafiar(p, alvo, KITS[0].id, "");
});
registrarComando({ nome: "aceitarduelo", descricao: textos.CMD_ACEITAR }, (p) => responderDesafio(p, true));
registrarComando({ nome: "duelosconstruir", descricao: textos.CMD_CONSTRUIR, staff: true }, (p) => construirArenas(p, false));
