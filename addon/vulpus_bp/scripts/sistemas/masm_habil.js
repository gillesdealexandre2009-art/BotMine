// @ts-check
// Habilidades dos inimigos da masmorra. Todo golpe forte avisa antes (anel, linha ou círculo de partículas no chão) para dar tempo de
// desviar, e o dano é escalonado pelo andar e pela dificuldade configurada pela staff (masmDanoPct), então o andar 1 é suave.
// Cada habilidade recebe o inimigo, a pessoa-alvo e os ganchos do jogo (nascer um aliado e registrá-lo na sala).
import { EntityDamageCause, system } from "@minecraft/server";
import { config } from "../core/db.js";
import { emitir } from "../core/efeitos.js";
import { registrarErro, som } from "../core/util.js";
import { BLOCO_DO_ANDAR, erguerColuna } from "./masm_terreno.js";

/** @typedef {import("@minecraft/server").Entity} Entity */
/** @typedef {import("@minecraft/server").Player} Player */
/** @typedef {import("@minecraft/server").Dimension} Dimension */
/** @typedef {{ x: number, y: number, z: number }} Ponto */
/** @typedef {{ t: string, cd: number, id?: string, n?: number, fase?: number, expoe?: number }} Habilidade  fase = só vale a partir desta fase do chefe (0 a 2); expoe = ticks que o chefe fica exposto (leva mais dano) depois do golpe */
/** @typedef {{ nascer: (dim: Dimension, id: string, l: Ponto) => Entity | undefined }} Ganchos  nascer cria o aliado e já o põe na sala do invocador */

/** Habilidades que existem (para testes e para os dados dos inimigos). */
export const TIPOS = Object.freeze([
  "investida", "pisao", "convocar", "uivo", "salto", "onda", "nevoa", "raio", "teleporte", "escudo", "cura",
  "feixe", "salva", "puxar", "anel", "poca", "meteoro", "roubo", "sombra",
  // golpes que mexem no terreno (masm_terreno.js): blocos sobem do chão e voltam sozinhos
  "tremor", "sismo", "colunas", "erupcao",
]);

/** Recargas por inimigo e habilidade. @type {Map<string, number>} */
const recargas = new Map();

const VERMELHO = { red: 1, green: 0.25, blue: 0.2 };
const ROXO = { red: 0.7, green: 0.3, blue: 1 };
const AMARELO = { red: 1, green: 0.85, blue: 0.2 };

/** Fator de dano do andar (suave no 1, cheio no 5) vezes a dificuldade da staff. @param {number} andar */
export function fatorDano(andar) {
  const pct = Math.max(0, Math.min(300, Number(config().masmDanoPct ?? 60))) / 100;
  return (0.45 + 0.14 * (Math.max(1, Math.min(5, andar)) - 1)) * pct;
}

/** @param {string} chave @param {number} cd segundos @param {number} agora */
function pronta(chave, cd, agora) {
  const t = recargas.get(chave) ?? 0;
  if (agora < t) return false;
  recargas.set(chave, agora + cd * 1000);
  return true;
}

/** @param {Dimension} dim @param {Ponto} c @param {number} raio @param {{ red: number, green: number, blue: number }} cor @param {number} [n] */
function circulo(dim, c, raio, cor, n = 18) {
  for (let i = 0; i < n; i++) {
    const a = (i / n) * Math.PI * 2;
    emitir(dim, "minecraft:colored_flame_particle", { x: c.x + Math.cos(a) * raio, y: c.y + 0.15, z: c.z + Math.sin(a) * raio }, cor);
  }
}

/** Linha de partículas de a até b. @param {Dimension} dim @param {Ponto} a @param {Ponto} b @param {{ red: number, green: number, blue: number }} cor */
function linha(dim, a, b, cor) {
  const d = Math.hypot(b.x - a.x, b.z - a.z) || 1;
  const passos = Math.min(24, Math.ceil(d / 0.9));
  for (let i = 1; i <= passos; i++) {
    const t = i / passos;
    emitir(dim, "minecraft:colored_flame_particle", { x: a.x + (b.x - a.x) * t, y: a.y + 1 + (b.y - a.y) * t, z: a.z + (b.z - a.z) * t }, cor);
  }
}

/** Distância de um ponto ao segmento a-b no plano XZ. @param {Ponto} p @param {Ponto} a @param {Ponto} b */
function distSegmento(p, a, b) {
  const vx = b.x - a.x, vz = b.z - a.z;
  const l2 = vx * vx + vz * vz || 1;
  const t = Math.max(0, Math.min(1, ((p.x - a.x) * vx + (p.z - a.z) * vz) / l2));
  return Math.hypot(p.x - (a.x + vx * t), p.z - (a.z + vz * t));
}

/** Depois de n ticks, roda fn sem deixar o erro escapar. @param {number} ticks @param {() => void} fn */
function depois(ticks, fn) {
  system.runTimeout(() => {
    try {
      fn();
    } catch {
      /* a entidade ou a pessoa saiu */
    }
  }, ticks);
}

/** @param {Player} p @param {Entity} e @param {number} v */
function ferir(p, e, v) {
  if (v > 0) p.applyDamage(v, { cause: EntityDamageCause.entityAttack, damagingEntity: e });
}

/** @param {Entity} e @param {Player} p @param {number} f força */
function empurrar(e, p, f) {
  const dx = p.location.x - e.location.x, dz = p.location.z - e.location.z;
  const d = Math.hypot(dx, dz) || 1;
  p.applyKnockback({ x: (dx / d) * f, z: (dz / d) * f }, 0.35);
}

/** Pessoas vivas num raio. @param {Dimension} dim @param {Ponto} c @param {number} r */
const perto = (dim, c, r) => dim.getPlayers({ location: c, maxDistance: r });

const ALTURA_JOGAR = 0.55;

/** Altura do chão (y do primeiro bloco livre) onde a criatura pisa. @param {Entity} e */
const baseDe = (e) => Math.floor(e.location.y + 0.05);

/**
 * Deixa o chefe EXPOSTO por `ticks`: lento, com aura dourada e levando +50% de dano (o bônus está em masm_golpes.js). É a janela
 * para contra-atacar depois de um golpe forte, em vez de só trocar pancada.
 * @param {Entity} e @param {number} ticks
 */
export function expor(e, ticks) {
  try {
    if (!e.isValid) return;
    e.addTag("masm_exposto");
    e.addEffect("slowness", ticks, { amplifier: 2, showParticles: false });
    const dim = e.dimension;
    for (const p of perto(dim, e.location, 24)) {
      p.onScreenDisplay.setActionBar("§e§l⚡ EXPOSTO! §r§7Ataque agora: ele leva mais dano");
      som(p, "random.orb", { volume: 0.8, pitch: 0.6 });
    }
    const passo = 6;
    for (let t = 0; t < ticks; t += passo) {
      depois(t, () => {
        if (!e.isValid) return;
        circulo(dim, e.location, 1.4, AMARELO, 10);
      });
    }
    depois(ticks, () => {
      if (e.isValid) e.removeTag("masm_exposto");
    });
  } catch (err) {
    registrarErro("Masmorra: expor", err);
  }
}

/** Joga a pessoa para cima (e um pouco para o lado) se ela estava no chão. @param {Player} p @param {number} baseY @param {number} fx @param {number} fz @param {number} vert */
function arremessar(p, baseY, fx, fz, vert) {
  if (p.location.y <= baseY + ALTURA_JOGAR) p.applyKnockback({ x: fx, z: fz }, vert);
}

/**
 * Usa a habilidade se a recarga permitir.
 * @param {Entity} e @param {Player} alvo @param {Habilidade} h @param {number} agora @param {number} andar @param {Ganchos} g
 * @param {number} [ritmo]  multiplica a recarga (0,7 = golpes 30% mais frequentes, usado na fúria do chefe)
 */
export function usarHabilidade(e, alvo, h, agora, andar, g, ritmo = 1) {
  const chave = `${e.id}:${h.t}`;
  if (!pronta(chave, h.cd * ritmo, agora)) return;
  const dim = e.dimension;
  const l = { x: e.location.x, y: e.location.y, z: e.location.z };
  const dx = alvo.location.x - l.x, dz = alvo.location.z - l.z;
  const d = Math.hypot(dx, dz) || 1;
  const F = fatorDano(andar);
  const cancelar = () => recargas.set(chave, 0);
  try {
    switch (h.t) {
      case "investida":
        if (d < 4 || d > 14) return cancelar();
        circulo(dim, l, 1.2, AMARELO, 8);
        depois(8, () => {
          e.applyKnockback({ x: (dx / d) * 2, z: (dz / d) * 2 }, 0.2);
        });
        break;
      case "salto":
        if (d < 5 || d > 16) return cancelar();
        e.applyKnockback({ x: (dx / d) * 1.6, z: (dz / d) * 1.6 }, 0.85);
        break;
      case "pisao": {
        circulo(dim, l, 4, VERMELHO);
        depois(16, () => {
          const c = e.location;
          emitir(dim, "minecraft:large_explosion", { x: c.x, y: c.y + 0.3, z: c.z });
          for (const p of perto(dim, c, 4.2)) {
            if (p.location.y > c.y + 1.3) continue;
            ferir(p, e, 3.5 * F);
            empurrar(e, p, 0.6);
          }
          if (h.expoe) expor(e, h.expoe);
        });
        break;
      }
      case "onda": {
        const r = h.n ?? 7;
        circulo(dim, l, r, VERMELHO, 26);
        depois(20, () => {
          const c = e.location;
          emitir(dim, "minecraft:large_explosion", { x: c.x, y: c.y + 0.2, z: c.z });
          for (const p of perto(dim, c, r)) {
            if (p.location.y > c.y + 1.2) continue;
            ferir(p, e, 4 * F);
            empurrar(e, p, 0.5);
          }
          if (h.expoe) expor(e, h.expoe);
        });
        break;
      }
      case "raio": {
        const pos = { x: alvo.location.x, y: alvo.location.y, z: alvo.location.z };
        circulo(dim, pos, 2, AMARELO, 12);
        depois(24, () => {
          emitir(dim, "minecraft:large_explosion", pos);
          for (const p of perto(dim, pos, 2.2)) ferir(p, e, 4.5 * F);
        });
        break;
      }
      case "meteoro": {
        const n = h.n ?? 3;
        for (let i = 0; i < n; i++) {
          const a = Math.random() * Math.PI * 2, r = i === 0 ? 0 : 2 + Math.random() * 4;
          const pos = { x: alvo.location.x + Math.cos(a) * r, y: alvo.location.y, z: alvo.location.z + Math.sin(a) * r };
          depois(i * 6, () => circulo(dim, pos, 2.2, VERMELHO, 14));
          depois(30 + i * 6, () => {
            emitir(dim, "minecraft:large_explosion", pos);
            for (const p of perto(dim, pos, 2.4)) ferir(p, e, 5 * F);
          });
        }
        if (h.expoe) depois(30 + n * 6 + 2, () => expor(e, h.expoe ?? 0));
        break;
      }
      case "feixe":
      case "salva": {
        if (d > 22) return cancelar();
        const tiros = h.t === "salva" ? 3 : 1;
        for (let i = 0; i < tiros; i++) {
          depois(i * 9, () => {
            const o = e.location;
            const a0 = Math.atan2(alvo.location.z - o.z, alvo.location.x - o.x) + (tiros > 1 ? (i - 1) * 0.22 : 0);
            const fim = { x: o.x + Math.cos(a0) * Math.min(20, d + 4), y: o.y, z: o.z + Math.sin(a0) * Math.min(20, d + 4) };
            linha(dim, o, fim, ROXO);
            depois(12, () => {
              linha(dim, e.location, fim, VERMELHO);
              for (const p of perto(dim, e.location, 24)) if (distSegmento(p.location, e.location, fim) < 1.1) ferir(p, e, 3 * F);
            });
          });
        }
        break;
      }
      case "puxar": {
        if (d < 5 || d > 16) return cancelar();
        linha(dim, l, alvo.location, ROXO);
        alvo.applyKnockback({ x: (-dx / d) * 1.5, z: (-dz / d) * 1.5 }, 0.25);
        alvo.addEffect("slowness", 40, { amplifier: 1, showParticles: false });
        som(alvo, "mob.guardian.attack_loop", { volume: 0.4 });
        break;
      }
      case "anel": {
        for (let k = 1; k <= 3; k++) {
          depois(k * 10, () => {
            const c = e.location;
            circulo(dim, c, k * 3, VERMELHO, 12 + k * 6);
            for (const p of perto(dim, c, k * 3 + 0.9)) {
              const dd = Math.hypot(p.location.x - c.x, p.location.z - c.z);
              if (dd >= k * 3 - 0.9 && p.location.y <= c.y + 1.1) {
                ferir(p, e, 2.5 * F);
                empurrar(e, p, 0.35);
              }
            }
          });
        }
        break;
      }
      case "poca": {
        const pos = { x: alvo.location.x, y: alvo.location.y, z: alvo.location.z };
        for (let t = 0; t < 8; t++) {
          depois(t * 10, () => {
            circulo(dim, pos, 2.5, ROXO, 14);
            for (const p of perto(dim, pos, 2.5)) {
              p.addEffect("poison", 30, { amplifier: 0, showParticles: false });
              p.addEffect("slowness", 20, { amplifier: 0, showParticles: false });
            }
          });
        }
        break;
      }
      case "nevoa":
        for (const p of perto(dim, l, h.n ?? 8)) {
          p.addEffect("blindness", 30, { amplifier: 0, showParticles: false });
          p.addEffect("poison", 50, { amplifier: 0 });
        }
        circulo(dim, l, h.n ?? 8, ROXO, 24);
        break;
      case "roubo":
        if (d > 3.2) return cancelar();
        ferir(alvo, e, 2.5 * F);
        e.addEffect("regeneration", 40, { amplifier: 2, showParticles: true });
        break;
      case "sombra":
        e.addEffect("invisibility", 60, { amplifier: 0, showParticles: false });
        e.addEffect("speed", 60, { amplifier: 2, showParticles: false });
        break;
      case "teleporte":
        if (d < 6) return cancelar();
        emitir(dim, "minecraft:large_explosion", { x: l.x, y: l.y + 0.5, z: l.z });
        e.teleport({ x: alvo.location.x - (dx / d) * 2, y: alvo.location.y, z: alvo.location.z - (dz / d) * 2 });
        break;
      case "escudo":
        e.addEffect("resistance", 80, { amplifier: 3, showParticles: true });
        break;
      case "cura":
        for (const a of dim.getEntities({ families: ["vulpus_inimigo"], location: l, maxDistance: 10 })) a.addEffect("regeneration", 60, { amplifier: 2 });
        break;
      case "convocar":
        for (let i = 0; i < (h.n ?? 3); i++) {
          const ang = (i / (h.n ?? 3)) * Math.PI * 2;
          const f = g.nascer(dim, h.id ?? "cria_ninho", { x: l.x + Math.cos(ang) * 3, y: l.y, z: l.z + Math.sin(ang) * 3 });
          void f;
        }
        break;
      case "uivo":
        for (const p of perto(dim, l, 18)) {
          p.addEffect("slowness", 50, { amplifier: 0, showParticles: false });
          p.addEffect("weakness", 80, { amplifier: 0, showParticles: false });
          som(p, "mob.wolf.howl", { volume: 1, pitch: 0.7 });
        }
        circulo(dim, l, 6, AMARELO, 18);
        break;
      case "tremor": {
        // o chefe bate no chão: três anéis de blocos sobem em onda a partir dele (raio n, n+3, n+6). Pule para não levar dano.
        const bloco = BLOCO_DO_ANDAR[Math.min(andar, BLOCO_DO_ANDAR.length) - 1];
        const base = baseDe(e), r0 = h.n ?? 3;
        const cx = Math.floor(l.x), cz = Math.floor(l.z);
        for (let w = 0; w < 3; w++) circulo(dim, l, r0 + w * 3, VERMELHO, 16 + w * 8);
        for (let w = 0; w < 3; w++) {
          const raio = r0 + w * 3;
          depois(22 + w * 8, () => {
            const atingidos = new Set();
            const R = Math.ceil(raio + 1);
            for (let dzc = -R; dzc <= R; dzc++) for (let dxc = -R; dxc <= R; dxc++) {
              if (Math.abs(Math.hypot(dxc, dzc) - raio) <= 0.6) erguerColuna(dim, cx + dxc, base, cz + dzc, 1, bloco, 50 + w * 4);
            }
            const c = e.location;
            for (let q = 0; q < 4; q++) emitir(dim, "minecraft:large_explosion", { x: c.x + Math.cos(q * 1.57) * raio, y: c.y + 0.3, z: c.z + Math.sin(q * 1.57) * raio });
            for (const p of perto(dim, c, raio + 1.3)) {
              const dd = Math.hypot(p.location.x - c.x, p.location.z - c.z);
              if (Math.abs(dd - raio) > 1.1 || atingidos.has(p.id)) continue;
              atingidos.add(p.id);
              if (p.location.y > base + ALTURA_JOGAR) continue; // pulou: desviou
              ferir(p, e, 3.5 * F);
              arremessar(p, base + 1, ((p.location.x - c.x) / (dd || 1)) * 0.3, ((p.location.z - c.z) / (dd || 1)) * 0.3, 0.55);
            }
          });
        }
        if (h.expoe) depois(22 + 16 + 10, () => expor(e, h.expoe ?? 0));
        break;
      }
      case "sismo": {
        // linha de tremor que avança até você: uma muralha de 3 de largura sobe pelo caminho. Saia da linha para desviar.
        if (d < 4) return cancelar();
        const bloco = BLOCO_DO_ANDAR[Math.min(andar, BLOCO_DO_ANDAR.length) - 1];
        const base = baseDe(e);
        const ux = dx / d, uz = dz / d;
        const comp = Math.min(18, Math.ceil(d) + 3);
        const fim = { x: l.x + ux * comp, y: l.y, z: l.z + uz * comp };
        linha(dim, l, fim, VERMELHO);
        depois(10, () => linha(dim, e.location, fim, VERMELHO));
        const atingidos = new Set();
        for (let i = 1; i <= comp; i++) {
          depois(22 + i, () => {
            const px = l.x + ux * i, pz = l.z + uz * i;
            for (const lado of [-1, 0, 1]) {
              erguerColuna(dim, Math.floor(px - uz * lado), base, Math.floor(pz + ux * lado), 2, bloco, 70 + i);
            }
            if (i % 3 === 0) emitir(dim, "minecraft:large_explosion", { x: px, y: l.y + 0.4, z: pz });
            for (const p of perto(dim, { x: px, y: l.y, z: pz }, 1.9)) {
              if (atingidos.has(p.id) || p.location.y > base + ALTURA_JOGAR) continue;
              atingidos.add(p.id);
              ferir(p, e, 4 * F);
              arremessar(p, base + 1, ux * 0.3, uz * 0.3, 0.8);
            }
          });
        }
        break;
      }
      case "colunas": {
        // colunas de 3 de altura sobem sob você e em volta (aviso amarelo no chão); quem está em cima é lançado, e elas ficam de abrigo
        const bloco = BLOCO_DO_ANDAR[Math.min(andar, BLOCO_DO_ANDAR.length) - 1];
        const base = baseDe(e);
        /** @type {Ponto[]} */
        const pontos = [{ x: alvo.location.x, y: l.y, z: alvo.location.z }];
        for (let i = 1; i < (h.n ?? 4); i++) {
          const a = Math.random() * Math.PI * 2, r = 3 + Math.random() * 3;
          pontos.push({ x: alvo.location.x + Math.cos(a) * r, y: l.y, z: alvo.location.z + Math.sin(a) * r });
        }
        for (const pt of pontos) {
          circulo(dim, pt, 1.7, AMARELO, 12);
          depois(12, () => circulo(dim, pt, 1.7, AMARELO, 12));
        }
        depois(26, () => {
          for (const pt of pontos) {
            emitir(dim, "minecraft:large_explosion", { x: pt.x, y: pt.y + 0.3, z: pt.z });
            for (const p of perto(dim, pt, 1.8)) {
              ferir(p, e, 4 * F);
              arremessar(p, base + 1, 0, 0, 0.95);
            }
          }
        });
        // as colunas sobem um instante depois, já com quem estava em cima no ar (senão a coluna pularia a célula ocupada)
        depois(30, () => {
          for (const pt of pontos) {
            const cx = Math.floor(pt.x), cz = Math.floor(pt.z);
            for (const [ox, oz] of [[0, 0], [1, 0], [-1, 0], [0, 1], [0, -1]]) erguerColuna(dim, cx + ox, base, cz + oz, 3, bloco, 140);
          }
        });
        break;
      }
      case "erupcao": {
        // anel de espinhos em volta de você: o miolo é seguro. Fique no meio ou fora do anel.
        const bloco = BLOCO_DO_ANDAR[Math.min(andar, BLOCO_DO_ANDAR.length) - 1];
        const base = baseDe(e);
        const centro = { x: alvo.location.x, y: l.y, z: alvo.location.z };
        const raio = h.n ?? 3, pontos = 10;
        circulo(dim, centro, raio, ROXO, 28);
        for (let i = 0; i < pontos; i++) {
          const a = (i / pontos) * Math.PI * 2;
          circulo(dim, { x: centro.x + Math.cos(a) * raio, y: l.y, z: centro.z + Math.sin(a) * raio }, 0.9, VERMELHO, 6);
        }
        depois(28, () => {
          for (let i = 0; i < pontos; i++) {
            const a = (i / pontos) * Math.PI * 2;
            const px = centro.x + Math.cos(a) * raio, pz = centro.z + Math.sin(a) * raio;
            erguerColuna(dim, Math.floor(px), base, Math.floor(pz), 2, bloco, 60);
            emitir(dim, "minecraft:large_explosion", { x: px, y: l.y + 0.3, z: pz });
          }
          for (const p of perto(dim, centro, raio + 1.6)) {
            const dd = Math.hypot(p.location.x - centro.x, p.location.z - centro.z);
            if (dd < raio - 1.4 || p.location.y > base + ALTURA_JOGAR + 0.4) continue; // no miolo ou no ar: seguro
            ferir(p, e, 4.5 * F);
            arremessar(p, base + 1, ((p.location.x - centro.x) / (dd || 1)) * 0.5, ((p.location.z - centro.z) / (dd || 1)) * 0.5, 0.6);
          }
        });
        break;
      }
      default:
        break;
    }
  } catch (err) {
    registrarErro(`Masmorra: habilidade ${h.t}`, err);
  }
}
