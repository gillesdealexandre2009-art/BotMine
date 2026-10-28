// @ts-check
// Detecção de xray: não mexe em blocos nem pune, e NÃO impede o X-ray (o servidor manda os blocos reais ao cliente; isso o addon não muda).
// Só junta indícios para a equipe investigar. Cada pessoa tem uma janela de tempo com os blocos que quebrou; duas evidências independentes:
//  1) proporção: minérios raros (diamante, esmeralda, detritos antigos) acima do mínimo e da porcentagem configurados;
//  2) ocultos: minérios raros que estavam SEM ar natural ao lado (descontado o túnel que a própria pessoa cavou há pouco).
// Uma evidência = indício; as duas juntas = padrão suspeito (nunca "confirmado": isso é da equipe). A staff online recebe o aviso, o caso entra no log
// e vai como incidente ao Discord (alertas do mesmo jogador no dia viram um só). A staff e quem está no criativo não contam.
import { GameMode, system, world } from "@minecraft/server";
import { config, lerMundo, salvarMundo } from "../core/db.js";
import { online } from "../core/jogadores.js";
import { ehStaff } from "../core/permissoes.js";
import { Lista } from "../core/forms.js";
import { grupoDoAlerta, nivelXray, chaveBloco } from "../core/incidentes_regras.js";
import { erro, formatarCoords, registrarErro } from "../core/util.js";
import { SO_STAFF } from "../textos/geral.js";
import * as textos from "../textos/xray.js";
import { enviarAlerta } from "./incidentes_cliente.js";

/** @typedef {import("@minecraft/server").Player} Player */
/** @typedef {{ t: number, n: string, o: number, b: number, l: string, h?: number }} AlertaXray */

export const RARO = new Set([
  "minecraft:diamond_ore",
  "minecraft:deepslate_diamond_ore",
  "minecraft:emerald_ore",
  "minecraft:deepslate_emerald_ore",
  "minecraft:ancient_debris",
]);
const CHAVE_LOG = "vulpus:xray_log";
const LOG_MAXIMO = 40;
/** Para a memória não crescer: no máximo isso de quebras guardadas por pessoa. */
const MAX_QUEBRAS = 800;
/** Mínimo de blocos quebrados na janela para a porcentagem fazer sentido. */
const MINIMO_BLOCOS = 30;
/** Depois de avisar sobre alguém, fica esse tempo sem avisar de novo (ms). */
const ESPERA_AVISO = 5 * 60 * 1000;
const DIMENSOES = new Set(["minecraft:overworld", "minecraft:nether"]);

/** Quanto tempo o túnel que a própria pessoa cavou "conta" como ar feito por ela, e quantas posições guardar. */
const TUNEL_MS = 60 * 1000;
const MAX_TUNEL = 300;
/** Porcentagem mínima de minérios ocultos entre os raros para valer como evidência de "ocultos". */
const PCT_OCULTOS = 60;
const VIZINHOS = [
  { x: 1, y: 0, z: 0 },
  { x: -1, y: 0, z: 0 },
  { x: 0, y: 1, z: 0 },
  { x: 0, y: -1, z: 0 },
  { x: 0, y: 0, z: 1 },
  { x: 0, y: 0, z: -1 },
];

/** @type {Map<string, { t: number, raro: boolean, oculto: boolean }[]>} id → quebras recentes */
const quebras = new Map();
/** @type {Map<string, Map<string, number>>} id → posições que a própria pessoa quebrou há pouco (o túnel dela) */
const tuneis = new Map();
/** @type {Map<string, number>} id → quando foi o último aviso */
const avisados = new Map();

/** @returns {AlertaXray[]} */
export function alertasXray() {
  const lido = lerMundo(CHAVE_LOG, []);
  return (Array.isArray(lido) ? lido : []).filter((a) => a && typeof a.t === "number" && typeof a.n === "string");
}

/** @param {AlertaXray} alerta */
function guardar(alerta) {
  try {
    salvarMundo(CHAVE_LOG, [alerta, ...alertasXray()].slice(0, LOG_MAXIMO));
  } catch (e) {
    registrarErro("Xray: log", e);
  }
}

/**
 * Registra uma quebra e devolve os totais da janela.
 * @param {string} id
 * @param {boolean} raro
 * @param {number} agora
 * @param {number} janelaMs
 * @param {boolean} [oculto]  minério raro sem ar natural ao lado
 */
export function registrarQuebra(id, raro, agora, janelaMs, oculto = false) {
  const lista = quebras.get(id) ?? [];
  lista.push({ t: agora, raro, oculto: raro && oculto });
  while (lista.length && (agora - lista[0].t > janelaMs || lista.length > MAX_QUEBRAS)) lista.shift();
  quebras.set(id, lista);
  return { blocos: lista.length, minerios: lista.filter((q) => q.raro).length, ocultos: lista.filter((q) => q.oculto).length };
}

/**
 * Guarda a posição quebrada: o ar que a pessoa fez cavando não conta como "ar natural" do minério ao lado.
 * @param {string} id
 * @param {{ x: number, y: number, z: number }} l
 * @param {number} agora
 */
function marcarTunel(id, l, agora) {
  const mapa = tuneis.get(id) ?? new Map();
  mapa.set(chaveBloco(l.x, l.y, l.z), agora);
  if (mapa.size > MAX_TUNEL) for (const [k, t] of mapa) if (agora - t > TUNEL_MS || mapa.size > MAX_TUNEL) mapa.delete(k);
  tuneis.set(id, mapa);
}

/**
 * O minério quebrado estava cercado de pedra? Nenhum dos 6 vizinhos era ar ou líquido, a não ser ar que a própria pessoa cavou há pouco.
 * Bloco de vizinho não carregado = não dá para saber = não conta como oculto. Só é chamada em minério raro (barato).
 * @param {string} id
 * @param {import("@minecraft/server").Dimension} dimension
 * @param {{ x: number, y: number, z: number }} l
 * @param {number} agora
 */
function estavaOculto(id, dimension, l, agora) {
  const meu = tuneis.get(id);
  for (const v of VIZINHOS) {
    const pos = { x: l.x + v.x, y: l.y + v.y, z: l.z + v.z };
    let b;
    try {
      b = dimension.getBlock(pos);
    } catch {
      return false;
    }
    if (!b) return false;
    if (b.isAir || b.isLiquid) {
      const quando = meu?.get(chaveBloco(pos.x, pos.y, pos.z));
      if (quando === undefined || agora - quando > TUNEL_MS) return false; // ar natural (caverna, outro túnel)
    }
  }
  return true;
}

/**
 * Passou do limite? (porcentagem de minérios raros entre os blocos quebrados)
 * @param {{ blocos: number, minerios: number }} tot
 * @param {number} minimo
 * @param {number} pct
 */
export function suspeito(tot, minimo, pct) {
  return tot.minerios >= minimo && tot.blocos >= MINIMO_BLOCOS && (tot.minerios / tot.blocos) * 100 >= pct;
}

world.afterEvents.playerBreakBlock.subscribe(({ player, block, brokenBlockPermutation, dimension }) => {
  try {
    const cfg = config();
    if (!cfg.xrayLigado || !DIMENSOES.has(dimension.id) || ehStaff(player)) return;
    if (player.getGameMode() === GameMode.Creative) return;
    const agora = Date.now();
    const raro = RARO.has(brokenBlockPermutation.type.id);
    const oculto = raro && estavaOculto(player.id, dimension, block.location, agora);
    const tot = registrarQuebra(player.id, raro, agora, cfg.xrayJanelaMin * 60000, oculto);
    marcarTunel(player.id, block.location, agora);
    if (!raro) return;
    const nivel = nivelXray(tot, { minMinerios: cfg.xrayMinerios, pct: cfg.xrayPct, minBlocos: MINIMO_BLOCOS, minOcultos: cfg.xrayOcultosMin, pctOcultos: PCT_OCULTOS });
    if (!nivel) return;
    if (agora - (avisados.get(player.id) ?? 0) < ESPERA_AVISO) return;
    avisados.set(player.id, agora);
    const onde = `${dimension.id.replace("minecraft:", "")} ${formatarCoords(block.location)}`;
    guardar({ t: agora, n: player.name, o: tot.minerios, b: tot.blocos, l: onde, h: tot.ocultos });
    console.warn(`[Vulpus][Xray] ${player.name} | ${tot.minerios} minérios (${tot.ocultos} ocultos) em ${tot.blocos} blocos | ${nivel} | ${onde}`);
    const aviso = textos.AVISO_STAFF(player.name, tot.minerios, tot.blocos, cfg.xrayJanelaMin, onde, tot.ocultos, nivel);
    for (const p of online()) if (ehStaff(p)) p.sendMessage(aviso);
    const l = block.location;
    enviarAlerta({
      origem: "antixray",
      categoria: "xray",
      alvo: { id: player.id, nome: player.name },
      confianca: nivel,
      grupo: grupoDoAlerta("xray", player.id, agora),
      motivo: `${tot.minerios} minérios raros em ${tot.blocos} blocos (${tot.ocultos} sem ar natural ao lado) em ${cfg.xrayJanelaMin} min`,
      contexto: { dim: dimension.id, x: Math.floor(l.x), y: Math.floor(l.y), z: Math.floor(l.z) },
      dados: { regra: "xray_v2", minerios: tot.minerios, blocos: tot.blocos, ocultos: tot.ocultos, janela_min: cfg.xrayJanelaMin, nivel },
    });
  } catch (e) {
    registrarErro("Xray: quebra", e);
  }
});

world.afterEvents.playerLeave.subscribe(({ playerId }) => {
  quebras.delete(playerId);
  tuneis.delete(playerId);
  avisados.delete(playerId);
});

// limpeza leve: quem parou de minerar não precisa ficar na memória
system.runInterval(() => {
  try {
    const limite = Date.now() - config().xrayJanelaMin * 60000;
    for (const [id, lista] of quebras) {
      if (!lista.length || lista[lista.length - 1].t < limite) {
        quebras.delete(id);
        tuneis.delete(id);
      }
    }
  } catch (e) {
    registrarErro("Xray: limpeza", e);
  }
}, 1200);

/**
 * Painel da staff: ajustar a detecção e ver os alertas.
 * @param {Player} player
 * @param {(p: Player) => Promise<any>} configurar  abre o formulário das configurações
 */
export async function menuXrayStaff(player, configurar) {
  if (!ehStaff(player)) {
    erro(player, SO_STAFF);
    return;
  }
  const aqui = () => menuXrayStaff(player, configurar);
  await new Lista(textos.TITULO)
    .texto(textos.CORPO)
    .botao(textos.BOTAO_CONFIG, "", async (p) => {
      if (!ehStaff(p)) return;
      await configurar(p);
      await aqui();
    })
    .botao(textos.BOTAO_ALERTAS, "", async (p) => {
      if (!ehStaff(p)) return;
      const lista = alertasXray();
      await new Lista(textos.TITULO_ALERTAS)
        .texto(lista.length ? lista.map(textos.LINHA_ALERTA).join("\n") : textos.ALERTAS_VAZIO)
        .voltar(aqui)
        .abrir(p);
    })
    .abrir(player);
}
