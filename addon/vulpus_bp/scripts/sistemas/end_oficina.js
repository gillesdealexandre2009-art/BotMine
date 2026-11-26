// @ts-check
// OFICINA DA TORRE DO END (Dono). Gera, onde o Dono está no End, uma oficina grande (chão de cimento branco, torre padrão no meio e espaço de sobra)
// para ele editar a torre à vontade; depois SALVA o que ele construiu como a torre nova (a que vai para as 10 posições).
// Ao salvar, o ar vira "sem bloco" na estrutura: colocar a torre nunca apaga a pedra do End do chão, ela se enterra. Regras puras em end_oficina_regras.js.
import { BlockVolume, StructureSaveMode, system, world } from "@minecraft/server";
import { lerMundo, salvarMundo } from "../core/db.js";
import { ehDono, registrarLogDono } from "../core/dono.js";
import { confirmar } from "../core/forms.js";
import { erro, ok, registrarErro } from "../core/util.js";
import * as textos from "../textos/end.js";
import { torres } from "./end_torres.js";
import * as R from "./end_oficina_regras.js";

/** @typedef {import("@minecraft/server").Player} Player */
/** @typedef {{ cx: number, cz: number, y0: number }} Oficina */

const TEMP = "vulpus:torre_end_oficina";
let ocupado = false;

/** @returns {Oficina | null} */
export function lerOficina() {
  const o = lerMundo(R.CHAVE_OFICINA, null);
  return o && [o.cx, o.cz, o.y0].every((n) => Number.isInteger(n)) ? { cx: o.cx, cz: o.cz, y0: o.y0 } : null;
}

/** @param {Player} p */
function soDono(p) {
  if (ehDono(p)) return true;
  erro(p, textos.SO_DONO);
  return false;
}

/** @param {Player} p */
function noFim(p) {
  if (p.dimension.id === torres.DIM_END) return true;
  erro(p, textos.SO_NO_FIM);
  return false;
}

/** Texto curto do estado da oficina, para o menu. */
export function resumoOficina() {
  const o = lerOficina();
  if (!o) return textos.SEM_OFICINA;
  const c = R.caixaDaOficina(o.cx, o.cz, o.y0);
  return textos.OFICINA_ONDE(c.x1, c.z1, c.x2, c.z2, c.y1, c.y2);
}

/**
 * Gera a oficina onde a pessoa está (centro = o bloco dos pés; a torre afunda `fundo` camadas abaixo dos pés).
 * @param {Player} p
 */
export async function gerarOficina(p) {
  if (!soDono(p) || !noFim(p)) return;
  if (ocupado) return erro(p, textos.OCUPADO);
  const dim = p.dimension;
  const cx = Math.floor(p.location.x), cz = Math.floor(p.location.z);
  const y0 = Math.floor(p.location.y) - R.OFICINA.fundo;
  const { min, max } = dim.heightRange;
  if (y0 < min + 1 || y0 + R.OFICINA.alto > max) return erro(p, textos.ALTURA_RUIM(min, max));
  const antiga = lerOficina();
  const txt = textos.CONFIRMA_GERAR(cx, cz, y0, antiga !== null);
  if (!(await confirmar(p, { titulo: textos.TITULO_GERAR, texto: txt }))) return;
  if (!ehDono(p) || ocupado) return;
  ocupado = true;
  const projeto = R.projetoDaOficina(cx, cz, y0);
  system.runJob(
    (function* () {
      let falhas = 0;
      try {
        for (const f of projeto) {
          try {
            dim.fillBlocks(new BlockVolume({ x: f.x1, y: f.y1, z: f.z1 }, { x: f.x2, y: f.y2, z: f.z2 }), f.bloco, f.soAr ? { blockFilter: { includeTypes: ["minecraft:air"] } } : undefined);
          } catch (e) {
            falhas++;
            registrarErro("Oficina do End: gerar", e);
          }
          yield;
        }
        salvarMundo(R.CHAVE_OFICINA, { cx, cz, y0 });
        registrarLogDono(p.name, "end: gerar oficina da torre", `${cx}, ${y0}, ${cz}`, falhas === 0);
        if (p.isValid) {
          if (falhas) erro(p, textos.GEROU_COM_FALHAS(falhas));
          else ok(p, textos.GEROU(R.OFICINA.lado, R.OFICINA.alto));
          mostrarCaixa(p);
        }
      } finally {
        ocupado = false;
      }
    })(),
  );
}

/**
 * Mostra a caixa da oficina com partículas por uns 25 segundos.
 * @param {Player} p
 */
export function mostrarCaixa(p) {
  const o = lerOficina();
  if (!o) return erro(p, textos.SEM_OFICINA);
  const pts = R.pontosDaCaixa(R.caixaDaOficina(o.cx, o.cz, o.y0), 4);
  const dim = p.dimension;
  let n = 0;
  const id = system.runInterval(() => {
    try {
      if (!p.isValid || p.dimension.id !== dim.id || ++n > 25) return system.clearRun(id);
      for (const pt of pts) dim.spawnParticle("minecraft:villager_happy", { x: pt.x, y: pt.y, z: pt.z });
    } catch (e) {
      registrarErro("Oficina do End: caixa", e);
      system.clearRun(id);
    }
  }, 20);
  ok(p, textos.CAIXA_MOSTRADA);
}

/**
 * Salva o que está na oficina como a torre nova: mede, recorta no tamanho certo, troca o ar por "sem bloco" e grava como estrutura.
 * @param {Player} p
 */
export async function salvarOficina(p) {
  if (!soDono(p) || !noFim(p)) return;
  if (ocupado) return erro(p, textos.OCUPADO);
  const o = lerOficina();
  if (!o) return erro(p, textos.SEM_OFICINA);
  if (!(await confirmar(p, { titulo: textos.TITULO_SALVAR, texto: textos.CONFIRMA_SALVAR(torres.cfg() !== null) }))) return;
  if (!ehDono(p) || ocupado) return;
  ocupado = true;
  const dim = p.dimension;
  const cx = o.cx, cz = o.cz, y0 = o.y0;
  const cai = R.caixaDaOficina(cx, cz, y0);
  const gerenciador = world.structureManager;
  system.runJob(
    (function* () {
      let finalizado = false;
      try {
        // 1) copia a oficina inteira (na memória) e mede o que foi construído
        gerenciador.createFromWorld(TEMP, dim, { x: cai.x1, y: cai.y1, z: cai.z1 }, { x: cai.x2, y: cai.y2, z: cai.z2 }, { includeEntities: false, includeBlocks: true, saveMode: StructureSaveMode.Memory });
        const grande = gerenciador.get(TEMP);
        if (!grande) throw new Error("estrutura temporária não encontrada");
        const m = (R.OFICINA.lado - 1) / 2;
        /** @type {{ minY: number, maxY: number, maxDx: number, maxDz: number } | null} */
        let ext = null;
        let passos = 0;
        for (let ry = 0; ry < R.OFICINA.alto; ry++) {
          for (let rx = 0; rx < R.OFICINA.lado; rx++) {
            for (let rz = 0; rz < R.OFICINA.lado; rz++) {
              const id = grande.getBlockPermutation({ x: rx, y: ry, z: rz })?.type.id;
              if (R.entraNaTorre(id, ry)) ext = R.acumular(ext, rx - m, ry, rz - m);
              if (++passos % 3000 === 0) yield;
            }
          }
        }
        gerenciador.delete(TEMP);
        const medida = R.medir(ext);
        const problema = R.problemaDaMedida(medida);
        if (problema || !medida || !ext) {
          if (p.isValid) erro(p, `§c${problema}`);
          return;
        }
        yield;
        // 2) grava só o recorte (largura e comprimento ímpares, centrado)
        const yBase = y0 + medida.camadaBase;
        const meioX = Math.floor(medida.sx / 2), meioZ = Math.floor(medida.sz / 2);
        const de = { x: cx - meioX, y: yBase, z: cz - meioZ };
        const ate = { x: cx + meioX, y: yBase + medida.sy - 1, z: cz + meioZ };
        gerenciador.createFromWorld(torres.ESTRUTURA, dim, de, ate, { includeEntities: false, includeBlocks: true, saveMode: StructureSaveMode.World });
        const nova = gerenciador.get(torres.ESTRUTURA);
        if (!nova) throw new Error("torre salva não encontrada");
        // 3) o que não entra na torre (ar, chão da oficina, pedra do End do chão) vira "sem bloco": a torre se enterra em vez de apagar
        let voids = 0;
        for (let ty = 0; ty < medida.sy; ty++) {
          for (let tx = 0; tx < medida.sx; tx++) {
            for (let tz = 0; tz < medida.sz; tz++) {
              const loc = { x: tx, y: ty, z: tz };
              const id = nova.getBlockPermutation(loc)?.type.id;
              if (!R.entraNaTorre(id, medida.camadaBase + ty)) {
                nova.setBlockPermutation(loc, undefined);
                voids++;
              }
              if (++passos % 3000 === 0) yield;
            }
          }
        }
        nova.saveToWorld();
        torres.definirCfg({ sx: medida.sx, sy: medida.sy, sz: medida.sz, baseY: yBase });
        finalizado = true;
        registrarLogDono(p.name, "end: salvar torre da oficina", `${medida.sx}x${medida.sy}x${medida.sz}`, true);
        if (p.isValid) ok(p, textos.SALVOU(medida.sx, medida.sy, medida.sz, yBase + medida.sy));
        void voids;
      } catch (e) {
        registrarErro("Oficina do End: salvar", e);
        try {
          gerenciador.delete(TEMP);
        } catch {
          // já não existia
        }
        if (p.isValid && !finalizado) erro(p, textos.FALHA_SALVAR);
      } finally {
        ocupado = false;
      }
    })(),
  );
}
