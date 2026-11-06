// @ts-check
// Varinha da Administração (`vulpus:varinha_lamento`, que sobrou do evento de Finados): telecinese tipo "gravity gun", só para Admin e Dono.
// - Clique direito (ou segurar o botão): agarra o que está na mira. Soltar o botão arremessa; agachado ao soltar, só larga.
// - Agachado + clique (sem segurar nada): troca o modo entre "entidades e jogadores" e "blocos".
// - Sem limites: alcance de 128 blocos, segura o tempo que quiser, sem recarga, sem durabilidade, em qualquer lugar e dimensão,
//   pega jogadores (inclusive em combate ou minigame), bichos, itens e quase qualquer bloco.
// - A única regra que ficou: blocos que guardam itens ou dados (baú, placa, cabeça, bloco de comando, porta, cama...) não são pegos,
//   porque viram entidade e o que está dentro se perderia (varinha_blocos.js).
// Blocos viram a entidade `vulpus:ecos_bloco` (tipo e estados guardados nela) e voltam a ser bloco quando assentam. Enquanto alguém segura,
// um laço de 1 tick move o alvo à frente do olhar; sem ninguém segurando e sem nada voando, nada roda por tick.
import { BlockPermutation, EntityDamageCause, EquipmentSlot, ItemStack, system, world } from "@minecraft/server";
import { ehDono } from "../core/dono.js";
import { msg, registrarErro } from "../core/util.js";
import { particula } from "../core/visual.js";
import * as textos from "../textos/varinha.js";
import { cargoDe } from "./identidade.js";
import { ehChao } from "./obras_pincel.js";
import { blocoPegavel, indiceTextura } from "./varinha_blocos.js";

/** @typedef {import("@minecraft/server").Player} Player */
/** @typedef {import("@minecraft/server").Entity} Entity */
/** @typedef {import("@minecraft/server").Vector3} Vector3 */
/** @typedef {{ p: Player, alvo: Entity, dist: number, dy: number }} Segurada */

export const ITEM_VARINHA = "vulpus:varinha_lamento";
export const ENTIDADE_BLOCO = "vulpus:ecos_bloco";
const PROP_MODO = "vulpus:varinha_modo";
const ALCANCE = 128;
const DIST_MIN = 2;
const DIST_MAX = 64;
const FORCA = 3;
/** Coisas técnicas que não fazem sentido mover. */
const TECNICAS = new Set(["minecraft:lightning_bolt", "minecraft:leash_knot", "minecraft:fishing_hook", "minecraft:area_effect_cloud"]);
/** Dimensões onde procurar entidades-bloco que sobraram de um reinício. */
const DIMENSOES = ["minecraft:overworld", "minecraft:nether", "minecraft:the_end", "vulpus:minigames", "vulpus:intervalo", "vulpus:duelos", "vulpus:intro"];
const ORFA_TICKS = 200;
const PASSO_VARREDURA = 40;
/** Tempo máximo de um bloco voando antes de assentar (ticks): é física, não limite de uso. */
const VOO_MAX = 120;
const VOO_JOGADOR_MAX = 90;
const GRAVIDADE = 0.08;
const ATRITO = 0.98;

/** @type {Map<string, Segurada>} */
const segurando = new Map();
/** alvo -> quem segura @type {Map<string, string>} */
const seguradoPor = new Map();
/** jogador -> tick até quando não leva dano de queda @type {Map<string, number>} */
const semQueda = new Map();
/** entidade-bloco -> { e, ativoEm } @type {Map<string, { e: Entity, ativoEm: number }>} */
const blocos = new Map();
/** entidade-bloco solta no ar -> { e, desde } @type {Map<string, { e: Entity, desde: number }>} */
const voando = new Map();
/** Jogadores arremessados: o voo é simulado no servidor (o cliente ignora empurrão logo depois de teleporte). @type {Map<string, { e: Entity, pos: Vector3, v: Vector3, desde: number }>} */
const lancados = new Map();
/** Último tick em que o clique foi tratado (itemUse e itemStartUse chegam juntos). @type {Map<string, number>} */
const ultimoClique = new Map();
/** @type {number | undefined} */
let laco;

const agoraTick = () => system.currentTick;

/** Só Admin e Dono usam. @param {Player} p */
export function podeUsar(p) {
  try {
    return ehDono(p) || cargoDe(p) === "admin";
  } catch {
    return false;
  }
}

/** @param {Player} p */
function seguraVarinha(p) {
  try {
    return p.getComponent("minecraft:equippable")?.getEquipment(EquipmentSlot.Mainhand)?.typeId === ITEM_VARINHA;
  } catch {
    return false;
  }
}

/** Modo da varinha (1 = entidades e jogadores, 2 = blocos), guardado em cada pessoa. @param {Player} p */
const modoDe = (p) => (p.getDynamicProperty(PROP_MODO) === 2 ? 2 : 1);

/** Nome legível do alvo (para a barra). @param {Entity} e */
function nomeDe(e) {
  if (e.typeId === "minecraft:player") return /** @type {Player} */ (e).name;
  if (e.typeId === ENTIDADE_BLOCO) return String(e.getDynamicProperty("vulpus:b_tipo") ?? "bloco").replace(/^minecraft:/, "").replace(/_/g, " ");
  return e.nameTag || e.typeId.replace(/^.*:/, "").replace(/_/g, " ");
}

// ───────────────────────────── agarrar

/** Dá a varinha para um admin (painel da staff). @param {Player} p */
export function darVarinha(p) {
  if (!podeUsar(p)) return msg(p, textos.SO_ADMIN);
  const inv = p.getComponent("minecraft:inventory")?.container;
  if (!inv) return;
  for (let i = 0; i < inv.size; i++) if (inv.getItem(i)?.typeId === ITEM_VARINHA) return msg(p, textos.JA_TEM);
  if (inv.emptySlotsCount === 0) return msg(p, textos.INVENTARIO_CHEIO);
  inv.addItem(new ItemStack(ITEM_VARINHA, 1));
  msg(p, textos.PEGOU);
}

/** Clique com a varinha: agachado troca o modo; senão agarra. @param {Player} p */
function usar(p) {
  const agora = agoraTick();
  if (ultimoClique.get(p.id) === agora) return;
  ultimoClique.set(p.id, agora);
  if (!podeUsar(p)) {
    p.onScreenDisplay.setActionBar(textos.SO_ADMIN);
    return;
  }
  if (segurando.has(p.id)) return;
  if (p.isSneaking) {
    const proximo = modoDe(p) === 1 ? 2 : 1;
    p.setDynamicProperty(PROP_MODO, proximo);
    p.onScreenDisplay.setActionBar(textos.MODO(proximo));
    p.playSound("random.click");
    return;
  }
  if (modoDe(p) === 2 ? pegarBloco(p) : pegarEntidade(p)) garantirLaco();
}

/** @param {Player} p */
function pegarEntidade(p) {
  /** @type {{ entity: Entity, distance: number } | undefined} */
  let alvo;
  try {
    for (const h of p.getEntitiesFromViewDirection({ maxDistance: ALCANCE })) {
      if (!h.entity.isValid || h.entity.id === p.id || TECNICAS.has(h.entity.typeId)) continue;
      alvo = h;
      break;
    }
  } catch (e) {
    registrarErro("Varinha: mira", e);
  }
  if (!alvo) {
    p.onScreenDisplay.setActionBar(textos.SEM_ALVO);
    return false;
  }
  if (seguradoPor.has(alvo.entity.id) || segurando.has(alvo.entity.id)) {
    p.onScreenDisplay.setActionBar(textos.OCUPADO);
    return false;
  }
  segurar(p, alvo.entity, alvo.distance);
  return true;
}

/** @param {Player} p */
function pegarBloco(p) {
  /** @type {import("@minecraft/server").Block | undefined} */
  let bloco;
  try {
    bloco = p.getBlockFromViewDirection({ maxDistance: ALCANCE, includeLiquidBlocks: false, includePassableBlocks: true })?.block;
  } catch (e) {
    registrarErro("Varinha: mira de blocos", e);
  }
  if (!bloco || bloco.isAir || bloco.isLiquid) {
    p.onScreenDisplay.setActionBar(textos.SEM_BLOCO);
    return false;
  }
  let inventario = false;
  try {
    inventario = !!bloco.getComponent("minecraft:inventory");
  } catch {
    inventario = false;
  }
  if (inventario || !blocoPegavel(bloco.typeId)) {
    p.onScreenDisplay.setActionBar(textos.BLOCO_COM_DADOS);
    return false;
  }
  const loc = bloco.location;
  const tipo = bloco.typeId;
  const estados = bloco.permutation.getAllStates();
  /** @type {Entity | undefined} */
  let ent;
  try {
    ent = bloco.dimension.spawnEntity(ENTIDADE_BLOCO, { x: loc.x + 0.5, y: loc.y, z: loc.z + 0.5 });
    ent.setDynamicProperty("vulpus:b_tipo", tipo);
    ent.setDynamicProperty("vulpus:b_estados", JSON.stringify(estados));
    ent.setProperty("vulpus:tipo", indiceTextura(tipo));
    bloco.setType("minecraft:air");
  } catch (e) {
    registrarErro("Varinha: criar entidade-bloco", e);
    try {
      ent?.remove();
    } catch {
      // some sozinha
    }
    return false;
  }
  blocos.set(ent.id, { e: ent, ativoEm: agoraTick() });
  const o = p.getHeadLocation();
  segurar(p, ent, Math.hypot(loc.x + 0.5 - o.x, loc.y + 0.5 - o.y, loc.z + 0.5 - o.z));
  return true;
}

/** @param {Player} p @param {Entity} alvo @param {number} distancia */
function segurar(p, alvo, distancia) {
  const compacto = alvo.typeId === "minecraft:item" || alvo.typeId === ENTIDADE_BLOCO;
  segurando.set(p.id, { p, alvo, dist: Math.max(DIST_MIN, Math.min(DIST_MAX, distancia)), dy: compacto ? 0.5 : 1 });
  seguradoPor.set(alvo.id, p.id);
  const b = blocos.get(alvo.id);
  if (b) b.ativoEm = agoraTick();
  voando.delete(alvo.id);
  lancados.delete(alvo.id);
  try {
    if (alvo.typeId === "minecraft:player") {
      /** @type {Player} */ (alvo).sendMessage(textos.AGARRADO(p.name));
      semQueda.set(alvo.id, agoraTick() + 40);
    }
    p.dimension.playSound("mob.evocation_illager.prepare_summon", p.location, { volume: 0.7, pitch: 1.5 });
  } catch (e) {
    registrarErro("Varinha: efeitos de agarrar", e);
  }
}

// ───────────────────────────── soltar

/**
 * Solta o que a pessoa segura. arremessar = com impulso; sem isso, só larga.
 * @param {string} holderId @param {boolean} arremessar @returns {boolean} true se segurava algo
 */
export function soltar(holderId, arremessar) {
  const s = segurando.get(holderId);
  if (!s) return false;
  segurando.delete(holderId);
  seguradoPor.delete(s.alvo.id);
  const agora = agoraTick();
  const { p, alvo } = s;
  try {
    if (alvo.isValid) {
      if (arremessar && p.isValid) lancar(p, alvo);
      if (alvo.typeId === "minecraft:player") {
        // quem foi solto cai devagar e não leva dano de queda
        semQueda.set(alvo.id, agora + 80);
        alvo.addEffect("slow_falling", 60, { amplifier: 0, showParticles: false });
      }
      if (alvo.typeId === ENTIDADE_BLOCO) {
        voando.set(alvo.id, { e: alvo, desde: agora });
        const b = blocos.get(alvo.id);
        if (b) b.ativoEm = agora;
      }
    }
    if (p.isValid) {
      p.onScreenDisplay.setActionBar("§7...");
      p.dimension.playSound(arremessar ? "mob.ghast.fireball" : "mob.endermen.portal", p.location, { volume: 0.6, pitch: arremessar ? 1.6 : 1.2 });
    }
  } catch (e) {
    registrarErro("Varinha: soltar", e);
  }
  return true;
}

/** @param {Player} p @param {Entity} alvo */
function lancar(p, alvo) {
  const d = p.getViewDirection();
  try {
    alvo.clearVelocity();
  } catch {
    // jogadores não aceitam
  }
  if (alvo.typeId === "minecraft:player") {
    const vel = FORCA * 0.5;
    lancados.set(alvo.id, { e: alvo, pos: { ...alvo.location }, v: { x: d.x * vel, y: d.y * vel + 0.25, z: d.z * vel }, desde: agoraTick() });
    garantirLaco();
    return;
  }
  if (alvo.typeId === "minecraft:item" || alvo.typeId === ENTIDADE_BLOCO) alvo.applyImpulse({ x: d.x * FORCA * 0.4, y: d.y * FORCA * 0.4 + 0.1, z: d.z * FORCA * 0.4 });
  else alvo.applyKnockback({ x: d.x * FORCA, z: d.z * FORCA }, Math.max(0.2, d.y * FORCA * 0.6 + 0.25));
}

/** O bloco barra o corpo de quem voa? @param {import("@minecraft/server").Block} b */
const barra = (b) => !b.isAir && !b.isLiquid && (ehChao(b.typeId) || /leaves/.test(b.typeId));

/** O ponto está livre para uma pessoa (corpo de 1,8 de altura)? @param {import("@minecraft/server").Dimension} dim @param {Vector3} q */
function livrePara(dim, q) {
  for (const dy of [0, 0.9, 1.7]) {
    const b = dim.getBlock({ x: Math.floor(q.x), y: Math.floor(q.y + dy), z: Math.floor(q.z) });
    if (!b || barra(b)) return false;
  }
  return true;
}

/** Um tick do voo de um jogador arremessado. @param {string} id @param {{ e: Entity, pos: Vector3, v: Vector3, desde: number }} l @param {number} agora */
function voarJogador(id, l, agora) {
  try {
    const e = l.e;
    if (!e.isValid || agora - l.desde > VOO_JOGADOR_MAX) return void lancados.delete(id);
    l.v.y -= GRAVIDADE;
    l.v.x *= ATRITO;
    l.v.y *= ATRITO;
    l.v.z *= ATRITO;
    const q = { x: l.pos.x + l.v.x, y: l.pos.y + l.v.y, z: l.pos.z + l.v.z };
    if (!livrePara(e.dimension, q)) return void lancados.delete(id);
    e.teleport(q);
    l.pos = q;
    semQueda.set(id, agora + 40);
    if (agora % 3 === 0) particula(e.dimension, "minecraft:endrod", q);
    if (l.v.y < 0 && agora - l.desde > 4) {
      const abaixo = e.dimension.getBlock({ x: Math.floor(q.x), y: Math.floor(q.y - 0.3), z: Math.floor(q.z) });
      if (abaixo && barra(abaixo)) lancados.delete(id);
    }
  } catch (err) {
    lancados.delete(id);
    registrarErro("Varinha: voo do jogador", err);
  }
}

// ───────────────────────────── laço

function garantirLaco() {
  if (laco === undefined) laco = system.runInterval(passo, 1);
}

function passo() {
  try {
    const agora = agoraTick();
    for (const [id, s] of [...segurando]) {
      try {
        segurarUm(id, s, agora);
      } catch (e) {
        registrarErro("Varinha: segurando", e);
        soltar(id, false);
      }
    }
    if (agora % 2 === 0) for (const [id, v] of [...voando]) voarUm(id, v, agora);
    for (const [id, l] of [...lancados]) voarJogador(id, l, agora);
  } catch (e) {
    registrarErro("Varinha: laço", e);
  }
  if (laco !== undefined && segurando.size === 0 && voando.size === 0 && lancados.size === 0) {
    system.clearRun(laco);
    laco = undefined;
  }
}

/** @param {string} id @param {Segurada} s @param {number} agora */
function segurarUm(id, s, agora) {
  const { p, alvo } = s;
  if (!p.isValid || !alvo.isValid || !seguraVarinha(p) || alvo.dimension.id !== p.dimension.id) return void soltar(id, false);
  const o = p.getHeadLocation();
  const d = p.getViewDirection();
  const alvoPos = { x: o.x + d.x * s.dist, y: o.y + d.y * s.dist - s.dy, z: o.z + d.z * s.dist };
  alvo.teleport(alvoPos);
  try {
    alvo.clearVelocity();
  } catch {
    // jogadores não aceitam
  }
  if (alvo.typeId === "minecraft:player") semQueda.set(alvo.id, agora + 40);
  const b = blocos.get(alvo.id);
  if (b) b.ativoEm = agora;
  if (agora % 3 === 0) fio(p, o, d, alvoPos);
  if (agora % 10 === 0) p.onScreenDisplay.setActionBar(textos.SEGURANDO(nomeDe(alvo)));
}

/** Três pontinhos de luz entre a varinha e o alvo. @param {Player} p @param {Vector3} o @param {Vector3} d @param {Vector3} alvo */
function fio(p, o, d, alvo) {
  try {
    const ini = { x: o.x + d.x * 0.8, y: o.y - 0.25 + d.y * 0.8, z: o.z + d.z * 0.8 };
    for (const t of [0.3, 0.6, 0.9]) particula(p.dimension, "minecraft:endrod", { x: ini.x + (alvo.x - ini.x) * t, y: ini.y + (alvo.y + 0.5 - ini.y) * t, z: ini.z + (alvo.z - ini.z) * t });
  } catch {
    // partícula é só enfeite
  }
}

/** Entidade-bloco solta: assenta quando para (ou depois de um tempo). @param {string} id @param {{ e: Entity, desde: number }} v @param {number} agora */
function voarUm(id, v, agora) {
  const e = v.e;
  if (!e.isValid) {
    voando.delete(id);
    blocos.delete(id);
    return;
  }
  const dec = agora - v.desde;
  if (dec < 6) return;
  let parou = false;
  let sabe = false;
  try {
    if (typeof e.isOnGround === "boolean") {
      sabe = true;
      parou = e.isOnGround;
    }
    const vel = e.getVelocity?.();
    if (vel) {
      sabe = true;
      parou = parou || Math.hypot(vel.x, vel.y, vel.z) < 0.03;
    }
  } catch {
    sabe = false;
  }
  if (parou || dec >= VOO_MAX || (!sabe && dec >= 20)) assentar(e);
}

// ───────────────────────────── assentar entidade-bloco

/** Vira bloco de novo no ar livre mais próximo; sem lugar, cai como item. @param {Entity} ent */
export function assentar(ent) {
  voando.delete(ent.id);
  blocos.delete(ent.id);
  seguradoPor.delete(ent.id);
  if (!ent.isValid) return;
  const tipo = /** @type {string | undefined} */ (ent.getDynamicProperty("vulpus:b_tipo"));
  /** @type {Record<string, string | number | boolean>} */
  let estados = {};
  try {
    estados = JSON.parse(String(ent.getDynamicProperty("vulpus:b_estados") ?? "{}"));
  } catch {
    estados = {};
  }
  const dim = ent.dimension;
  const l = ent.location;
  let feito = false;
  try {
    if (tipo) {
      const cx = Math.floor(l.x), cy = Math.floor(l.y + 0.25), cz = Math.floor(l.z);
      /** @type {Vector3[]} */
      const candidatos = [{ x: cx, y: cy, z: cz }];
      for (let dy = 1; dy <= 3; dy++) candidatos.push({ x: cx, y: cy + dy, z: cz });
      for (const [dx, dz] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) candidatos.push({ x: cx + dx, y: cy, z: cz + dz }, { x: cx + dx, y: cy + 1, z: cz + dz });
      for (const c of candidatos) {
        const b = dim.getBlock(c);
        if (!b || !b.isAir) continue;
        try {
          b.setPermutation(BlockPermutation.resolve(tipo, estados));
        } catch {
          b.setType(tipo);
        }
        feito = true;
        break;
      }
    }
  } catch (e) {
    registrarErro("Varinha: assentar bloco", e);
  }
  if (!feito && tipo) {
    try {
      dim.spawnItem(new ItemStack(tipo, 1), { x: l.x, y: l.y + 0.5, z: l.z });
    } catch {
      // bloco sem item: se perde (melhor que ficar para sempre)
    }
  }
  try {
    ent.remove();
  } catch (e) {
    registrarErro("Varinha: remover entidade-bloco", e);
  }
}

// ───────────────────────────── varredura de órfãs (bloco que ninguém segura nem está voando volta a ser bloco)

system.runInterval(() => {
  try {
    if (blocos.size === 0) return;
    const agora = agoraTick();
    for (const [id, b] of [...blocos]) {
      if (!b.e.isValid) {
        blocos.delete(id);
        continue;
      }
      if (seguradoPor.has(id) || voando.has(id)) continue;
      if (agora - b.ativoEm > ORFA_TICKS) assentar(b.e);
    }
  } catch (e) {
    registrarErro("Varinha: varredura de blocos órfãos", e);
  }
}, PASSO_VARREDURA);

world.afterEvents.worldLoad.subscribe(() => {
  for (const d of DIMENSOES) {
    try {
      for (const e of world.getDimension(d).getEntities({ type: ENTIDADE_BLOCO })) if (!blocos.has(e.id)) blocos.set(e.id, { e, ativoEm: agoraTick() });
    } catch {
      // dimensão que este mundo não tem
    }
  }
});

// ───────────────────────────── eventos

world.afterEvents.itemUse.subscribe(({ source, itemStack }) => {
  try {
    if (itemStack?.typeId === ITEM_VARINHA && source?.typeId === "minecraft:player") usar(source);
  } catch (e) {
    registrarErro("Varinha: uso", e);
  }
});
world.afterEvents.itemStartUse.subscribe(({ source, itemStack }) => {
  try {
    if (itemStack?.typeId === ITEM_VARINHA && source?.typeId === "minecraft:player") usar(source);
  } catch (e) {
    registrarErro("Varinha: começo do uso", e);
  }
});
/** Soltar o botão: arremessa (agachado, só larga). @param {{ source?: any, itemStack?: any }} ev */
const eventoSoltar = (ev) => {
  try {
    if (ev.itemStack?.typeId !== ITEM_VARINHA || !ev.source) return;
    soltar(ev.source.id, !ev.source.isSneaking);
  } catch (e) {
    registrarErro("Varinha: soltar pelo botão", e);
  }
};
world.afterEvents.itemStopUse.subscribe(eventoSoltar);
world.afterEvents.itemReleaseUse.subscribe(eventoSoltar);

world.afterEvents.playerLeave.subscribe(({ playerId }) => {
  try {
    soltar(playerId, false);
    for (const [id, s] of [...segurando]) if (s.alvo.id === playerId) soltar(id, false);
    semQueda.delete(playerId);
    ultimoClique.delete(playerId);
  } catch (e) {
    registrarErro("Varinha: jogador saiu", e);
  }
});

// Quem foi agarrado e arremessado não morre de queda.
world.beforeEvents.entityHurt.subscribe((ev) => {
  try {
    if (ev.damageSource.cause !== EntityDamageCause.fall) return;
    const ate = semQueda.get(ev.hurtEntity.id);
    if (ate !== undefined && ate > agoraTick()) ev.cancel = true;
  } catch (e) {
    registrarErro("Varinha: queda", e);
  }
});

/** Para testes e painéis. */
export const estado = () => ({ segurando: segurando.size, blocos: blocos.size, voando: voando.size });
