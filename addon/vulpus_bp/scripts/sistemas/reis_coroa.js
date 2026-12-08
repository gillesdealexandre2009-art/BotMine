// @ts-check
// A coroa cosmética dos reis (THE THREE CROWNS): uma entidade "vulpus:coroa_rei" que paira sobre a cabeça do rei e o segue a cada tick.
// Quem é rei de mais de uma dimensão usa a coroa da dimensão em que está (ou a primeira). O modelo é o "vestível" (pontas mais baixas).
// Na primeira pessoa o resource pack esconde a coroa (distância da câmera), então ela nunca tapa a visão do dono.
import { system, world } from "@minecraft/server";
import { online, TAG_SUMIDO } from "../core/jogadores.js";
import { registrarErro } from "../core/util.js";
import { particula } from "../core/visual.js";
import { DIMENSOES } from "../textos/reis.js";
import { aoMudarReis, coroasLigadas, particulasLigadas, reisDe } from "./reis.js";

const ID_COROA = "vulpus:coroa_rei";
/** Altura da coroa acima dos pés: topo da cabeça (1,875) + a folga do modelo. Agachado, a cabeça desce. */
const ALTURA = 1.96;
const DESCE_AGACHADO = 0.25;
/** Quantos ticks à frente a coroa aponta (acompanha a corrida sem ficar para trás). */
const ADIANTE_TICKS = 1.6;
const TICKS_VARREDURA = 100;
const TICKS_PARTICULA = 8;

/** @type {Map<string, import("@minecraft/server").Entity>} id do jogador → coroa */
const coroas = new Map();

/** @param {import("@minecraft/server").Entity} e */
function sumir(e) {
  try {
    if (e.isValid) e.remove();
  } catch {
    // já foi embora junto com o chunk
  }
}

/** Dimensão cuja coroa o jogador veste agora, ou undefined. @param {import("@minecraft/server").Player} p */
function coroaDe(p) {
  const meus = reisDe(p);
  if (!meus.length) return undefined;
  const aqui = DIMENSOES.find((d) => d.mc === p.dimension.id);
  if (!aqui) return undefined; // minigame, duelo, introdução: sem coroa
  const id = meus.includes(aqui.id) ? aqui.id : meus[0];
  return DIMENSOES.findIndex((d) => d.id === id);
}

/** Em pé, vestindo o modelo na cabeça? Deitado, nadando ou planando a coroa some. @param {import("@minecraft/server").Player} p */
const escondida = (p) => p.isSleeping || p.isSwimming || p.isGliding || p.isEmoting;

/**
 * @param {import("@minecraft/server").Player} p
 * @param {number} idx
 */
function garantir(p, idx) {
  let e = coroas.get(p.id);
  if (e && (!e.isValid || e.dimension.id !== p.dimension.id)) {
    sumir(e);
    coroas.delete(p.id);
    e = undefined;
  }
  if (!e) {
    e = p.dimension.spawnEntity(ID_COROA, p.location);
    coroas.set(p.id, e);
  }
  if (e.getProperty("vulpus:dim") !== idx) e.setProperty("vulpus:dim", idx);
  return e;
}

function limparTodas() {
  for (const e of coroas.values()) sumir(e);
  coroas.clear();
}

system.runInterval(() => {
  try {
    if (!coroasLigadas()) {
      if (coroas.size) limparTodas();
      return;
    }
    const tick = system.currentTick;
    /** @type {Set<string>} */
    const vistos = new Set();
    for (const p of online()) {
      if (p.hasTag(TAG_SUMIDO)) continue;
      const idx = coroaDe(p);
      if (idx === undefined) continue;
      const e = garantir(p, idx);
      vistos.add(p.id);
      const oculta = escondida(p);
      if (e.getProperty("vulpus:oculto") !== oculta) e.setProperty("vulpus:oculto", oculta);
      const l = p.location;
      const v = p.getVelocity();
      const flutua = Math.sin(tick * 0.1) * 0.03;
      const y = l.y + ALTURA + flutua - (p.isSneaking ? DESCE_AGACHADO : 0);
      e.teleport({ x: l.x + v.x * ADIANTE_TICKS, y, z: l.z + v.z * ADIANTE_TICKS }, { rotation: { x: 0, y: p.getRotation().y } });
      if (particulasLigadas() && !oculta && tick % TICKS_PARTICULA === 0) {
        const topo = { x: l.x + (Math.random() - 0.5) * 0.9, y: y + 0.15 + Math.random() * 0.5, z: l.z + (Math.random() - 0.5) * 0.9 };
        try {
          particula(p.dimension, DIMENSOES[idx].particula, topo);
        } catch {
          // chunk não carregado: some sem ruído
        }
      }
    }
    for (const [id, e] of coroas) {
      if (vistos.has(id)) continue;
      sumir(e);
      coroas.delete(id);
    }
  } catch (e) {
    registrarErro("Reis: coroa", e);
  }
}, 1);

// Entidades de coroa sem dono (reinício, queda do servidor, chunk que voltou): saem na varredura.
function varrer() {
  try {
    const donas = new Set([...coroas.values()].map((e) => e.id));
    for (const d of DIMENSOES) {
      for (const e of world.getDimension(d.mc).getEntities({ type: ID_COROA })) if (!donas.has(e.id)) sumir(e);
    }
  } catch (e) {
    registrarErro("Reis: varredura de coroas", e);
  }
}
system.runInterval(varrer, TICKS_VARREDURA);
world.afterEvents.worldLoad.subscribe(() => system.runTimeout(varrer, 40));
world.afterEvents.playerLeave.subscribe(({ playerId }) => {
  const e = coroas.get(playerId);
  if (e) sumir(e);
  coroas.delete(playerId);
});
// troca de rei: quem perdeu a coroa a perde já (o laço de cima trata); aqui só o fim do sistema, se for desligado
aoMudarReis(() => {
  if (!coroasLigadas()) limparTodas();
});
