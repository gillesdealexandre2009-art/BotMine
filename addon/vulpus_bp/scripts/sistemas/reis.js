// @ts-check
// THE THREE CROWNS (Monarquia Dimensional) no jogo. Quem manda é o bot: ele soma o tempo ativo de cada jogador por dimensão e decide quem é rei.
// Aqui no addon: (1) dizer ao bot quem está ATIVO e em qual dimensão (AFK não soma), (2) avisar quando um jogador mata outro,
// (3) mostrar os reis (tag para o chat, linha no nameTag, /vulpus:king) e (4) dar os avisos de coroação e roubo no chat.
// A coroa que flutua na cabeça fica em reis_coroa.js.
import { system, world } from "@minecraft/server";
import { registrarComando } from "../core/comandos.js";
import { online } from "../core/jogadores.js";
import { chamar } from "../core/ponte_cliente.js";
import { erro, msg, registrarErro, som } from "../core/util.js";
import { glyph } from "../glyphs.js";
import * as T from "../textos/reis.js";
import { claDe } from "./cla_dados.js";
import { atualizarIdentidade, registrarMarcaNome } from "./identidade.js";
import { emMinigame } from "./mg_estado.js";

/** Tag lida pelo chat: "vulpus:rei:on" = rei do Overworld e do Nether (letras o, n, e, nessa ordem). */
const TAG_REI = "vulpus:rei:";
const TICKS_POSE = 20;
const TICKS_VARREDURA = 200;

/** @typedef {{ n: string, desde: number, s: number }} ReiEstado */
/** @typedef {{ ligado: boolean, afkS: number, coroas: boolean, particulas: boolean }} Cfg */

/** Estado mais recente vindo do bot (o /mc/status traz de novo a cada minuto). */
const estado = {
  /** @type {boolean} */ recebido: false,
  /** @type {Cfg} */ cfg: { ligado: true, afkS: 300, coroas: true, particulas: true },
  /** @type {Record<string, ReiEstado | null>} */ reis: { overworld: null, nether: null, end: null },
  /** @type {Record<string, { n: string, s: number }[]>} */ top: { overworld: [], nether: [], end: [] },
  /** @type {{ d: string, n: string, dur: number }[]} */ hist: [],
};

/** @type {Map<string, string>} nome em minúsculas → letras das dimensões que governa (ex.: "on") */
let letrasPorNome = new Map();
/** @type {Array<() => void>} */
const ouvintes = [];
/** @type {(() => void) | undefined} */
let pedirStatus;

const norm = (/** @type {string} */ nome) => nome.trim().toLowerCase();

/** Avisa quando os reis mudam (a coroa cosmética e as tags se atualizam). @param {() => void} fn */
export function aoMudarReis(fn) {
  ouvintes.push(fn);
}

/** O módulo da ponte entrega aqui a função que manda o status agora (depois de um roubo, para o jogo ver o novo rei sem esperar o minuto cheio). @param {() => void} fn */
export function registrarAtualizador(fn) {
  pedirStatus = fn;
}

export const sistemaLigado = () => estado.cfg.ligado;
export const coroasLigadas = () => estado.cfg.ligado && estado.cfg.coroas;
export const particulasLigadas = () => estado.cfg.particulas;

/**
 * Dimensões que o jogador governa (ids "overworld", "nether", "end"), na ordem fixa.
 * @param {{ name: string }} player
 * @returns {string[]}
 */
export function reisDe(player) {
  if (!estado.cfg.ligado) return [];
  const letras = letrasPorNome.get(norm(player.name)) ?? "";
  return T.DIMENSOES.filter((d) => letras.includes(d.letra)).map((d) => d.id);
}

// ---------------------------------------------------------------- atividade (AFK não soma tempo)
/** @type {Map<string, number>} id → último tick com atividade */
const ultimaAtividade = new Map();
/** @type {Map<string, string>} id → "pose" da última checagem */
const ultimaPose = new Map();

/** @param {{ id: string } | undefined} player */
export function marcarAtividade(player) {
  if (player) ultimaAtividade.set(player.id, system.currentTick);
}

/** @param {{ id: string }} player */
function ativo(player) {
  const t = ultimaAtividade.get(player.id);
  return t !== undefined && system.currentTick - t <= estado.cfg.afkS * 20;
}

world.afterEvents.playerBreakBlock.subscribe(({ player }) => marcarAtividade(player));
world.afterEvents.playerPlaceBlock.subscribe(({ player }) => marcarAtividade(player));
world.afterEvents.itemUse.subscribe(({ source }) => marcarAtividade(source));
world.afterEvents.playerInteractWithBlock.subscribe(({ player }) => marcarAtividade(player));
world.afterEvents.playerInteractWithEntity.subscribe(({ player }) => marcarAtividade(player));
world.afterEvents.entityHitEntity.subscribe(({ damagingEntity }) => {
  if (damagingEntity.typeId === "minecraft:player") marcarAtividade(damagingEntity);
});
world.afterEvents.playerSpawn.subscribe(({ player }) => marcarAtividade(player));
world.afterEvents.playerLeave.subscribe(({ playerId }) => {
  ultimaAtividade.delete(playerId);
  ultimaPose.delete(playerId);
});

// Andar, pular ou mexer a câmera também é atividade: compara a "pose" a cada segundo.
system.runInterval(() => {
  try {
    for (const p of online()) {
      const l = p.location;
      const r = p.getRotation();
      const pose = `${Math.round(l.x * 10)}|${Math.round(l.y * 10)}|${Math.round(l.z * 10)}|${Math.round(r.x)}|${Math.round(r.y)}`;
      if (ultimaPose.get(p.id) !== pose) {
        ultimaPose.set(p.id, pose);
        marcarAtividade(p);
      }
    }
  } catch (e) {
    registrarErro("Reis: pose", e);
  }
}, TICKS_POSE);

/**
 * Quem está ATIVO e em uma das três dimensões do mundo: { nick: "overworld" | "nether" | "end" }. Minigame, duelo, introdução e AFK ficam de fora.
 * @param {import("@minecraft/server").Player[]} jogadores
 * @returns {Record<string, string>}
 */
export function dimsAtivos(jogadores) {
  /** @type {Record<string, string>} */
  const dims = {};
  for (const p of jogadores) {
    const d = T.DIMENSOES.find((x) => x.mc === p.dimension?.id);
    if (d && !emMinigame(p) && ativo(p)) dims[p.name] = d.id;
  }
  return dims;
}

// ---------------------------------------------------------------- estado vindo do bot
/** @param {unknown} v */
const inteiro = (v) => (typeof v === "number" && Number.isFinite(v) ? Math.max(0, Math.floor(v)) : 0);

/**
 * Aplica o bloco `reis` da resposta do /mc/status: configuração, reis, top, histórico e os avisos do chat.
 * @param {any} r
 */
export function aplicarReis(r) {
  if (!r || typeof r !== "object") return;
  try {
    const cfg = r.cfg ?? {};
    estado.cfg = {
      ligado: cfg.ligado !== 0 && cfg.ligado !== false,
      afkS: Math.min(3600, Math.max(60, inteiro(cfg.afk_s) || 300)),
      coroas: cfg.coroas !== 0 && cfg.coroas !== false,
      particulas: cfg.particulas !== 0 && cfg.particulas !== false,
    };
    for (const d of T.DIMENSOES) {
      const x = r.reis?.[d.id];
      estado.reis[d.id] = x && typeof x.n === "string" && x.n ? { n: x.n.slice(0, 40), desde: inteiro(x.desde), s: inteiro(x.s) } : null;
      const lista = Array.isArray(r.top?.[d.id]) ? r.top[d.id] : [];
      estado.top[d.id] = lista.slice(0, 3).filter((/** @type {any} */ t) => t && typeof t.n === "string").map((/** @type {any} */ t) => ({ n: t.n.slice(0, 40), s: inteiro(t.s) }));
    }
    estado.hist = (Array.isArray(r.hist) ? r.hist : [])
      .slice(0, 8)
      .filter((/** @type {any} */ h) => h && typeof h.n === "string")
      .map((/** @type {any} */ h) => ({ d: String(h.d), n: h.n.slice(0, 40), dur: inteiro(h.dur) }));
    estado.recebido = true;
    // quem governa o quê (a chave é o nome do jogo em minúsculas)
    const mapa = new Map();
    for (const d of T.DIMENSOES) {
      const rei = estado.reis[d.id];
      if (rei) mapa.set(norm(rei.n), (mapa.get(norm(rei.n)) ?? "") + d.letra);
    }
    letrasPorNome = mapa;
    // só "quem é rei" conta como mudança (o tempo de reinado muda a cada minuto e não mexe em tag nem coroa)
    const chave = T.DIMENSOES.map((d) => estado.reis[d.id]?.n ?? "").join("|");
    const mudou = chave !== ultimaChave;
    ultimaChave = chave;
    if (mudou || !tagsEmDia) sincronizarTodos();
    if (mudou) for (const fn of ouvintes) fn();
    if (Array.isArray(r.avisos)) anunciar(r.avisos);
  } catch (e) {
    registrarErro("Reis: aplicar", e);
  }
}

let ultimaChave = "";
let tagsEmDia = false;

/** Avisos de coroação e roubo no chat de todos. @param {unknown[]} avisos */
function anunciar(avisos) {
  const textos = avisos.filter((a) => typeof a === "string" && a).slice(0, 10);
  if (!textos.length) return;
  for (const a of textos) world.sendMessage(/** @type {string} */ (a).slice(0, 400));
  for (const p of online()) som(p, "random.totem", { volume: 0.4, pitch: 1.2 });
}

// ---------------------------------------------------------------- tag do chat e linha do nameTag
/** Deixa no jogador só a tag de rei certa (ou nenhuma). @param {import("@minecraft/server").Player} p */
function sincronizarTag(p) {
  const letras = estado.cfg.ligado ? letrasPorNome.get(norm(p.name)) ?? "" : "";
  const certa = letras ? TAG_REI + T.DIMENSOES.filter((d) => letras.includes(d.letra)).map((d) => d.letra).join("") : "";
  let mudou = false;
  for (const tag of p.getTags()) {
    if (tag.startsWith(TAG_REI) && tag !== certa) {
      p.removeTag(tag);
      mudou = true;
    }
  }
  if (certa && !p.hasTag(certa)) {
    p.addTag(certa);
    mudou = true;
  }
  if (mudou) atualizarIdentidade(p);
}

function sincronizarTodos() {
  for (const p of online()) {
    try {
      sincronizarTag(p);
    } catch (e) {
      registrarErro("Reis: tag", e);
    }
  }
  tagsEmDia = true;
}

registrarMarcaNome((player) => {
  const ids = reisDe(player);
  if (!ids.length) return "";
  const dims = T.DIMENSOES.filter((d) => ids.includes(d.id));
  return T.MARCA_NOME(
    dims.map((d) => glyph(d.glyph)).join(""),
    dims.map((d) => `${d.cor}§l${d.nome.toUpperCase()}§r`).join("§7/"),
  );
});

world.afterEvents.playerSpawn.subscribe(({ player }) => {
  system.runTimeout(() => {
    try {
      if (player.isValid) sincronizarTag(player);
    } catch (e) {
      registrarErro("Reis: tag ao entrar", e);
    }
  }, 40);
});
system.runInterval(() => {
  try {
    sincronizarTodos();
  } catch (e) {
    registrarErro("Reis: varredura", e);
  }
}, TICKS_VARREDURA);

// ---------------------------------------------------------------- abate: matar um rei rouba metade do tempo (o bot decide)
/**
 * O jogo avisa o bot de TODA morte de jogador por outro jogador (a regra do roubo é do bot: o rei, o time, o par e as 6 horas).
 * Fora daqui: minigame, duelo e qualquer dimensão "vulpus:" (o bot nunca vê esses abates), suicídio e gente do mesmo clã.
 * @param {import("@minecraft/server").Player} matador
 * @param {import("@minecraft/server").Player} vitima
 */
export async function notificarAbate(matador, vitima) {
  try {
    if (!estado.cfg.ligado || matador.id === vitima.id) return;
    if (emMinigame(matador) || emMinigame(vitima)) return;
    if (matador.dimension.id.startsWith("vulpus:") || vitima.dimension.id.startsWith("vulpus:")) return;
    const a = claDe(matador);
    const b = claDe(vitima);
    if (a && b && a.id === b.id) return;
    const r = await chamar("POST", "/mc/reis/abate", { matador: matador.name, vitima: vitima.name });
    if (r.status !== 200 || !r.corpo?.ok) return;
    if (Array.isArray(r.corpo.avisos) && r.corpo.avisos.length) {
      anunciar(r.corpo.avisos);
      pedirStatus?.(); // o novo rei (se houve troca) aparece na hora
      if (matador.isValid) msg(matador, T.AVISO_ABATE(vitima.name));
    }
  } catch (e) {
    registrarErro("Reis: abate", e);
  }
}

// ---------------------------------------------------------------- /vulpus:king
/** @param {import("@minecraft/server").Player} p */
function mostrarTronos(p) {
  p.sendMessage(`${T.TITULO} §8· §7${T.SUBTITULO}`);
  for (const d of T.DIMENSOES) {
    const rei = estado.reis[d.id];
    p.sendMessage(T.LINHA_TRONO(d, rei ? rei.n : null, rei ? T.tempo(rei.s) : ""));
  }
  const meus = reisDe(p);
  p.sendMessage(meus.length ? T.VOCE_E_REI(T.DIMENSOES.filter((d) => meus.includes(d.id)).map((d) => `${d.cor}${d.nome}`).join("§7, ")) : T.VOCE_NAO_E_REI);
  p.sendMessage(T.COMO);
}

/** @param {import("@minecraft/server").Player} p */
function mostrarTop(p) {
  for (const d of T.DIMENSOES) {
    p.sendMessage(T.TITULO_TOP(d));
    const lista = estado.top[d.id];
    if (!lista.length) p.sendMessage(T.TOP_VAZIO);
    lista.forEach((t, i) => p.sendMessage(T.LINHA_TOP(i + 1, t.n, T.tempo(t.s))));
  }
}

/** @param {import("@minecraft/server").Player} p */
function mostrarHistorico(p) {
  p.sendMessage(T.HISTORICO_TITULO);
  if (!estado.hist.length) {
    p.sendMessage(T.HISTORICO_VAZIO);
    return;
  }
  for (const h of estado.hist) {
    const d = T.DIMENSOES.find((x) => x.id === h.d);
    if (d) p.sendMessage(T.LINHA_HISTORICO(d, h.n, T.tempo(h.dur)));
  }
}

for (const nome of ["king", "rei"]) {
  registrarComando({ nome, descricao: T.DESC_KING, parametros: [{ nome: "opcao", tipo: "texto", opcional: true }] }, (p, [opcao]) => {
    if (!estado.recebido) {
      erro(p, T.SEM_DADOS);
      return;
    }
    if (!estado.cfg.ligado) {
      erro(p, T.DESLIGADO);
      return;
    }
    const o = String(opcao ?? "")
      .normalize("NFD")
      .replace(/[̀-ͯ]/g, "")
      .trim()
      .toLowerCase();
    if (o === "top") mostrarTop(p);
    else if (o === "historico" || o === "history" || o === "hist") mostrarHistorico(p);
    else mostrarTronos(p);
  });
}
