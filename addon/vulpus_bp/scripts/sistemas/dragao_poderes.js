// @ts-check
// PODERES DO CONJUNTO COMPLETO DA ARMADURA DO DRAGÃO (as 4 peças, todas do próprio dono). Só exploração e conforto: nenhum número de combate
// (a armadura tem a proteção e a durabilidade da Netherite) e nada vale em duelo nem em minijogo.
//  * REDE DO VAZIO (só no End): caiu no vazio, a armadura te SEGURA, a uns 13 blocos acima de onde o vazio machuca (bem abaixo das ilhas),
//    balançando de leve. Dá para: jogar pérola, colocar bloco, usar élitro, segurar PULAR para subir devagar (até o fundo do mundo, nunca até as
//    ilhas) e agachar para parar. Passados DURACAO_MAX ticks sobe sozinha até o fundo do mundo. Cada uso gasta 10% da durabilidade do peitoral
//    (nunca quebra) e tem recarga. Desligada enquanto houver um Ender Dragon vivo na dimensão (a luta continua difícil para todo mundo).
//  * QUEDA DO DRAGÃO (qualquer dimensão): caindo rápido, queda lenta (sem dano de queda).
//  * AURA: partículas do Fim ao correr; rugido e aviso na hora em que o conjunto fica completo.
//  * FÔLEGO DO FIM (só no End): o sopro do dragão e os golpes de Endermen e Endermites são devolvidos logo depois de levados (regras em dragao_folego_regras.js).
// O vazio machuca abaixo de (altura mínima da dimensão - 64): o código lê `dimension.heightRange` em vez de fixar o número; confirme no jogo.
import { EquipmentSlot, GameMode, Player, system, world } from "@minecraft/server";
import { emitir } from "../core/efeitos.js";
import { PECAS_DRAGAO, PREFIXO_DRAGAO, donoDe } from "../core/item_dono.js";
import { online } from "../core/jogadores.js";
import { registrarErro, som } from "../core/util.js";
import { folegoCobre, vidaDepois } from "./dragao_folego_regras.js";
import { emDuelo } from "./duelos.js";
import { emMinigame } from "./mg_estado.js";

/** Dimensões com Rede do Vazio. */
export const DIM_VAZIO = Object.freeze(["minecraft:the_end"]);
/** Quanto abaixo do mundo o vazio começa a machucar. */
export const PROFUNDIDADE_VAZIO = 64;
/** A armadura segura quando a pessoa chega a (linha do vazio + isto) caindo. */
export const FOLGA_GATILHO = 24;
/** Altura de flutuação acima da linha do vazio, e a faixa do balanço (de ALTURA a ALTURA + BANDA). */
export const ALTURA_FLUTUAR = 13;
export const BANDA = 3;
/** Tempo máximo flutuando antes de subir sozinha até o fundo do mundo (ticks). */
export const DURACAO_MAX = 20 * 25;
/** Recarga depois de um uso (ticks). */
export const RECARGA = 20 * 30;
/** Fração da durabilidade máxima do peitoral gasta por uso (nunca quebra a peça). */
export const CUSTO_DURABILIDADE = 0.1;
/** Sem a Rede do Vazio enquanto houver Ender Dragon vivo na dimensão. */
export const DESLIGA_COM_DRAGAO_VIVO = true;
/** Velocidade vertical (blocos por tick) para a Queda do Dragão entrar (~3 blocos de queda). */
export const VELOCIDADE_QUEDA = -0.55;
const PASSO = 4;

const SLOTS = /** @type {const} */ ([EquipmentSlot.Head, EquipmentSlot.Chest, EquipmentSlot.Legs, EquipmentSlot.Feet]);
/** @type {Map<string, { ativo: boolean, desde: number, recarga: number, tinha: boolean, visto: boolean, avisouDragao: number }>} */
const estados = new Map();

/** O conjunto completo e do próprio dono? @param {Player} p */
export function conjuntoCompleto(p) {
  const eq = p.getComponent("equippable");
  if (!eq) return false;
  for (let i = 0; i < SLOTS.length; i++) {
    const it = eq.getEquipment(SLOTS[i]);
    if (!it || it.typeId !== `${PREFIXO_DRAGAO}${PECAS_DRAGAO[i]}` || donoDe(it) !== p.id) return false;
  }
  return true;
}

/** @param {Player} p */
function estadoDe(p) {
  let e = estados.get(p.id);
  if (!e) estados.set(p.id, (e = { ativo: false, desde: 0, recarga: 0, tinha: false, visto: false, avisouDragao: -1e9 }));
  return e;
}

/** Fora de duelo, minijogo e modo espectador. @param {Player} p */
function permitido(p) {
  try {
    return !emMinigame(p) && !emDuelo(p) && p.getGameMode() !== GameMode.Spectator;
  } catch {
    return false;
  }
}

/** Gasta uma fração da durabilidade do peitoral, sem nunca quebrar. @param {Player} p */
function gastarPeitoral(p) {
  const eq = p.getComponent("equippable");
  const it = eq?.getEquipment(EquipmentSlot.Chest);
  const d = it?.getComponent("durability");
  if (!eq || !it || !d) return;
  d.damage = Math.min(d.maxDurability - 1, d.damage + Math.ceil(d.maxDurability * CUSTO_DURABILIDADE));
  eq.setEquipment(EquipmentSlot.Chest, it);
}

/** @param {Player} p @param {ReturnType<typeof estadoDe>} e @param {number} agora */
function encerrar(p, e, agora) {
  e.ativo = false;
  e.recarga = agora + RECARGA;
  try {
    p.removeEffect("levitation");
  } catch {
    // sem o efeito: tudo bem
  }
}

/** Rede do Vazio. @param {Player} p @param {ReturnType<typeof estadoDe>} e @param {number} agora */
function vazio(p, e, agora) {
  const dim = p.dimension;
  const minimo = dim.heightRange.min;
  const linha = minimo - PROFUNDIDADE_VAZIO;
  const y = p.location.y;
  const fundoDoMundo = minimo - 2;
  if (!e.ativo) {
    if (y > linha + FOLGA_GATILHO || y <= linha + 2 || agora < e.recarga) return;
    if (p.getVelocity().y > -0.15) return; // só quando está caindo
    if (DESLIGA_COM_DRAGAO_VIVO && dim.getEntities({ type: "minecraft:ender_dragon" }).length > 0) {
      if (agora - e.avisouDragao > 20 * 30) {
        e.avisouDragao = agora;
        p.onScreenDisplay.setActionBar("§7A armadura não te segura enquanto o dragão vive.");
      }
      return;
    }
    e.ativo = true;
    e.desde = agora;
    gastarPeitoral(p);
    p.onScreenDisplay.setActionBar("§5A armadura te segurou do vazio §7· §fpular §7sobe devagar · §fagachar §7para");
    som(p, "mob.endermen.portal", { volume: 0.8, pitch: 0.7 });
    emitir(dim, "minecraft:dragon_breath_trail", { x: p.location.x, y: p.location.y + 1, z: p.location.z });
  }
  // flutuando
  if (y >= fundoDoMundo || p.isOnGround || y <= linha + 2) return encerrar(p, e, agora);
  const piso = linha + ALTURA_FLUTUAR;
  const teto = piso + BANDA;
  const sobeSozinha = agora - e.desde > DURACAO_MAX;
  const duracao = PASSO + 4;
  p.addEffect("slow_falling", duracao * 2, { amplifier: 0, showParticles: false });
  if (sobeSozinha || p.isJumping) p.addEffect("levitation", duracao, { amplifier: sobeSozinha ? 0 : 1, showParticles: false });
  else if (y < piso) p.addEffect("levitation", duracao, { amplifier: y < linha + 6 ? 2 : 0, showParticles: false });
  else if (y > teto || p.isSneaking) p.removeEffect("levitation");
}

/** Queda do Dragão. @param {Player} p */
function queda(p) {
  if (p.isOnGround || p.isFlying) return;
  if (p.getVelocity().y < VELOCIDADE_QUEDA) p.addEffect("slow_falling", 40, { amplifier: 0, showParticles: false });
}

system.runInterval(() => {
  try {
    const agora = system.currentTick;
    for (const p of online()) {
      const e = estadoDe(p);
      const completo = conjuntoCompleto(p);
      if (!e.visto) {
        e.visto = true; // primeira conferência da pessoa nesta sessão: só registra, sem rugir
        e.tinha = completo;
      }
      if (completo && !e.tinha) {
        // acabou de completar o conjunto
        som(p, "mob.enderdragon.growl", { volume: 0.7, pitch: 0.9 });
        p.onScreenDisplay.setActionBar("§5§lConjunto do Dragão completo §r§7· Rede do Vazio, Queda do Dragão e Fôlego do Fim");
      }
      e.tinha = completo;
      if (!completo || !permitido(p)) {
        if (e.ativo) encerrar(p, e, agora);
        continue;
      }
      queda(p);
      if (DIM_VAZIO.includes(p.dimension.id)) vazio(p, e, agora);
      else if (e.ativo) encerrar(p, e, agora);
      if (p.isSprinting && agora % 10 < PASSO) emitir(p.dimension, "minecraft:dragon_breath_trail", { x: p.location.x, y: p.location.y + 0.2, z: p.location.z });
    }
  } catch (err) {
    registrarErro("Armadura do Dragão: poderes", err);
  }
}, PASSO);

// FÔLEGO DO FIM: devolve o dano do sopro do dragão e de Endermen/Endermites a quem veste o conjunto completo, no End.
let ultimoAvisoFolego = -1e9;
world.afterEvents.entityHurt.subscribe(({ hurtEntity, damage, damageSource }) => {
  try {
    if (!(hurtEntity instanceof Player) || !hurtEntity.isValid || damage <= 0) return;
    if (!DIM_VAZIO.includes(hurtEntity.dimension.id)) return;
    const atacante = damageSource.damagingEntity?.typeId;
    const dragaoVivo = hurtEntity.dimension.getEntities({ type: "minecraft:ender_dragon" }).length > 0;
    if (!folegoCobre({ causa: String(damageSource.cause), atacanteTipo: atacante, dragaoVivo })) return;
    if (!permitido(hurtEntity) || !conjuntoCompleto(hurtEntity)) return;
    const vida = hurtEntity.getComponent("health");
    if (!vida) return;
    vida.setCurrentValue(vidaDepois(vida.currentValue, vida.effectiveMax, damage));
    const agora = system.currentTick;
    if (agora - ultimoAvisoFolego > 20 * 6) {
      ultimoAvisoFolego = agora;
      hurtEntity.onScreenDisplay.setActionBar("§5Fôlego do Fim §7· a armadura absorveu o golpe");
      emitir(hurtEntity.dimension, "minecraft:dragon_breath_trail", { x: hurtEntity.location.x, y: hurtEntity.location.y + 1, z: hurtEntity.location.z });
    }
  } catch (err) {
    registrarErro("Armadura do Dragão: Fôlego do Fim", err);
  }
});
