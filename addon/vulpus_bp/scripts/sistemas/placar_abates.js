// @ts-check
// Placar de kills PvP (sugestão da comunidade): quem mais venceu outros jogadores NO MUNDO. Minigames, duelos e eventos não contam (lá
// ninguém morre de verdade, e cada modo tem o seu ranking). A mesma dupla (quem matou, quem morreu) vale no máximo 3 vezes por hora:
// combinar mortes entre amigos não sobe ninguém no placar.
// Quem leva a kill: quem deu o golpe final; se a pessoa morreu de queda, lava, fogo, void etc. até 10 s depois de apanhar de alguém,
// a kill é de quem bateu por último (como no Minecraft Java).
// Este é o placar oficial: o Discord e o site recebem estes mesmos números (placar_ponte.js).
import { Player, system, world } from "@minecraft/server";
import { ICONES } from "../config.js";
import { lerMundo, salvarMundo } from "../core/db.js";
import { manterTexto } from "../core/flutuante.js";
import { Lista } from "../core/forms.js";
import { ehStaff } from "../core/permissoes.js";
import { erro, ok, registrarErro } from "../core/util.js";
import * as textos from "../textos/placar_abates.js";
import { emMinigame } from "./mg_estado.js";
import { marcarKills } from "./placar_ponte.js";

const CH_TOP = "vulpus:abates:top";
const CH_PLACAR = "vulpus:abates:placar";
const TAG_PLACAR = "vulpus_abates_placar";
const chReg = (/** @type {string} */ id) => `vulpus:abates:p:${id}`;
const MAX_DUPLA = 3;
const JANELA_MS = 60 * 60 * 1000;
const TOP = 15;
const MUNDO = new Set(["minecraft:overworld", "minecraft:nether", "minecraft:the_end"]);

/** @typedef {{ k: number, m: number, s: number, ms: number, n: string }} RegAbates  abates, mortes PvP, sequência atual, maior sequência, nome */

/** @param {string} id @returns {RegAbates} */
export function abatesDe(id) {
  const r = lerMundo(chReg(id), undefined);
  const num = (/** @type {any} */ v) => (Number.isFinite(v) ? Math.max(0, Math.floor(v)) : 0);
  return r && typeof r === "object" ? { k: num(r.k), m: num(r.m), s: num(r.s), ms: num(r.ms), n: String(r.n ?? "").slice(0, 24) } : { k: 0, m: 0, s: 0, ms: 0, n: "" };
}

/** @returns {{ id: string, n: string, k: number }[]} */
export function topAbates() {
  const t = lerMundo(CH_TOP, []);
  return Array.isArray(t) ? t.filter((x) => x && typeof x.id === "string" && Number.isFinite(x.k)) : [];
}

/**
 * Atualiza o top (puro: testável).
 * @param {{ id: string, n: string, k: number }[]} top @param {{ id: string, n: string, k: number }} reg @param {number} [max]
 */
export function atualizarTopAbates(top, reg, max = TOP) {
  const resto = top.filter((t) => t.id !== reg.id);
  if (reg.k > 0) resto.push(reg);
  resto.sort((a, b) => b.k - a.k || a.n.localeCompare(b.n));
  return resto.slice(0, max);
}

/** @type {Map<string, number[]>} */
const duplas = new Map();
/** Último golpe de outro jogador que cada pessoa levou: vítima → { quem, tick }. @type {Map<string, { id: string, t: number }>} */
const ultimoGolpe = new Map();
/** Até quanto tempo depois do golpe a morte ainda é kill de quem bateu. */
export const TICKS_CREDITO = 10 * 20;

world.afterEvents.entityHurt.subscribe(({ hurtEntity, damageSource }) => {
  try {
    if (!(hurtEntity instanceof Player)) return;
    const a = damageSource.damagingEntity;
    if (a instanceof Player && a.id !== hurtEntity.id) ultimoGolpe.set(hurtEntity.id, { id: a.id, t: system.currentTick });
  } catch {
    // não essencial
  }
});
world.afterEvents.playerSpawn.subscribe(({ player }) => ultimoGolpe.delete(player.id));
world.afterEvents.playerLeave.subscribe(({ playerId }) => ultimoGolpe.delete(playerId));

/**
 * Quem leva a kill desta morte: o jogador que deu o golpe final ou, se a morte veio de outra coisa (queda, lava, fogo, void),
 * quem bateu por último nos últimos 10 s. @param {Player} vitima @param {import("@minecraft/server").EntityDamageSource} fonte
 * @returns {Player | undefined}
 */
export function quemMatou(vitima, fonte) {
  const direto = fonte.damagingEntity;
  if (direto instanceof Player) return direto.id === vitima.id ? undefined : direto;
  const g = ultimoGolpe.get(vitima.id);
  if (!g || system.currentTick - g.t > TICKS_CREDITO) return undefined;
  return world.getPlayers().find((p) => p.id === g.id);
}
/**
 * A dupla ainda pode contar? (e anota). Puro sobre o mapa dado.
 * @param {Map<string, number[]>} mapa @param {string} matador @param {string} vitima @param {number} agora
 */
export function contaAbate(mapa, matador, vitima, agora) {
  const k = `${matador}>${vitima}`;
  const l = (mapa.get(k) ?? []).filter((t) => agora - t < JANELA_MS);
  if (l.length >= MAX_DUPLA) {
    mapa.set(k, l);
    return false;
  }
  l.push(agora);
  mapa.set(k, l);
  if (mapa.size > 3000) for (const [chave, v] of mapa) if (!v.length || agora - v[v.length - 1] > JANELA_MS) mapa.delete(chave);
  return true;
}

world.afterEvents.entityDie.subscribe(({ deadEntity, damageSource }) => {
  try {
    if (!(deadEntity instanceof Player)) return;
    const matador = quemMatou(deadEntity, damageSource);
    if (!matador) return;
    if (!MUNDO.has(deadEntity.dimension.id) || emMinigame(deadEntity) || emMinigame(matador)) return;
    const vit = abatesDe(deadEntity.id);
    vit.m++;
    vit.s = 0;
    vit.n = deadEntity.name;
    salvarMundo(chReg(deadEntity.id), vit);
    marcarKills(deadEntity.id);
    if (!contaAbate(duplas, matador.id, deadEntity.id, Date.now())) return;
    const r = abatesDe(matador.id);
    r.k++;
    r.s++;
    r.ms = Math.max(r.ms, r.s);
    r.n = matador.name;
    salvarMundo(chReg(matador.id), r);
    marcarKills(matador.id);
    salvarMundo(CH_TOP, atualizarTopAbates(topAbates(), { id: matador.id, n: r.n, k: r.k }));
    atualizarPlacar();
  } catch (e) {
    registrarErro("Placar de abates", e);
  }
});

/** Linha para o perfil (vazia se a pessoa nunca venceu nem perdeu em PvP). @param {string} id */
export function linhaPerfilAbates(id) {
  const r = abatesDe(id);
  return r.k + r.m ? textos.LINHA_PERFIL(r.k, r.m, r.ms) : "";
}

function textoPlacar() {
  return textos.PLACAR(topAbates().slice(0, 10).map((t, i) => textos.PLACAR_LINHA(i + 1, t.n, t.k)));
}
function atualizarPlacar() {
  const pt = lerMundo(CH_PLACAR, undefined);
  if (pt && typeof pt === "object") manterTexto(TAG_PLACAR, pt, textoPlacar());
}
world.afterEvents.worldLoad.subscribe(() => system.runTimeout(atualizarPlacar, 220));

/** @param {Player} player @param {() => any} [voltar] */
export async function menuPlacarAbates(player, voltar) {
  const top = topAbates();
  const eu = abatesDe(player.id);
  const pos = top.findIndex((t) => t.id === player.id);
  const corpo = textos.CORPO(top.map((t, i) => textos.LINHA(i + 1, t.n, t.k, t.id === player.id)), eu.k, eu.m, eu.s, eu.ms, pos >= 0 ? pos + 1 : 0);
  await new Lista(textos.TITULO).texto(corpo).voltar(voltar).abrir(player);
}

/** Staff: pôr ou tirar o placar flutuante. @param {Player} player @param {() => any} [voltar] */
export async function menuPlacarAbatesStaff(player, voltar) {
  if (!ehStaff(player)) return erro(player, textos.SO_EQUIPE);
  const aqui = () => menuPlacarAbatesStaff(player, voltar);
  const lista = new Lista(textos.TITULO_STAFF).texto(textos.CORPO_STAFF(topAbates().length, !!lerMundo(CH_PLACAR, undefined)));
  lista.botao(textos.BOTAO_AQUI, ICONES.spawn, async (p) => {
    const l = p.location;
    salvarMundo(CH_PLACAR, { x: Math.floor(l.x) + 0.5, y: Math.floor(l.y) + 2.2, z: Math.floor(l.z) + 0.5, d: p.dimension.id });
    atualizarPlacar();
    ok(p, textos.POSTO);
    await aqui();
  });
  if (lerMundo(CH_PLACAR, undefined)) {
    lista.botao(textos.BOTAO_TIRAR, ICONES.apagar, async (p) => {
      salvarMundo(CH_PLACAR, undefined);
      manterTexto(TAG_PLACAR, undefined, "");
      ok(p, textos.TIRADO);
      await aqui();
    });
  }
  await lista.voltar(voltar).abrir(player);
}
