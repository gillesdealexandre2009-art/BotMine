// @ts-check
// TORRES PERSONALIZADAS DO END. As 10 torres do End (onde o jogo põe os pilares de obsidiana) viram uma única torre desenhada pela equipe.
// Como funciona: a equipe constrói UMA torre, marca dois cantos e salva (/vulpus:torres canto1, canto2, salvar). O script coloca essa cópia nas 10 posições
// e a recoloca quando a luta é reiniciada com os 4 cristais (o jogo reconstrói os pilares originais por cima) e enquanto o dragão voa e destrói blocos.
// O cristal de cada torre fica no topo da torre desenhada; os cristais que o jogo recria na altura do pilar antigo são trocados.
// Quebrar o cristal durante a luta continua valendo (ele só volta quando uma luta nova começa).
import { StructureSaveMode, system, world } from "@minecraft/server";
import { registrarComando } from "../core/comandos.js";
import { lerMundo, salvarMundo } from "../core/db.js";
import { erro, msg, ok, registrarErro } from "../core/util.js";
import { CENTROS_PADRAO, conferirTamanho, cristalDeForaDeLugar, origemDaTorre, posicaoDoCristal } from "./end_torres_regras.js";

/** @typedef {import("@minecraft/server").Dimension} Dimension */
/** @typedef {import("./end_torres_regras.js").ConfigTorre} ConfigTorre */

const DIM_END = "minecraft:the_end";
const DRAGAO = "minecraft:ender_dragon";
const CRISTAL = "minecraft:ender_crystal";
const ESTRUTURA = "vulpus:torre_end";
const CHAVE = "vulpus:end_torres";
/** Com o dragão vivo, uma torre é recolocada a cada REPARO_TICKS (as 10 se revezam). */
const REPARO_TICKS = 60;
/** Momentos (ticks depois de o dragão nascer) em que o jogo termina de recriar pilares e cristais; refazemos tudo neles. */
const DEPOIS_DO_NASCER = [60, 200, 600];

/** @type {{ cfg: ConfigTorre | null, ativa: boolean, canto1: { x: number, y: number, z: number } | null, canto2: { x: number, y: number, z: number } | null }} */
const estado = { cfg: null, ativa: false, canto1: null, canto2: null };
// As propriedades do mundo não podem ser lidas durante o carregamento do script ("early execution"): lê no primeiro tick.
system.run(() => {
  try {
    const lido = lerMundo(CHAVE, null);
    estado.cfg = lido && lido.cfg ? lido.cfg : null;
    estado.ativa = !!(lido && lido.ativa);
  } catch (e) {
    registrarErro("Torres do End: ler estado", e);
  }
});
const guardar = () => salvarMundo(CHAVE, { cfg: estado.cfg, ativa: estado.ativa });

/** @type {Set<number>} torres que não deu para colocar (trecho do mundo descarregado): tentamos de novo mais tarde */
const faltando = new Set();
let proxima = 0;

/** @returns {Dimension} */
const fim = () => world.getDimension(DIM_END);
const jogadoresNoFim = () => world.getAllPlayers().filter((p) => p.dimension.id === DIM_END);

/** O trecho do mundo da torre está carregado? Descarregado = não dá para colocar agora. */
function carregada(/** @type {number} */ i) {
  if (!estado.cfg) return false;
  const o = origemDaTorre(CENTROS_PADRAO[i], estado.cfg);
  const d = fim();
  return !!d.getBlock({ x: o.x, y: o.y, z: o.z }) && !!d.getBlock({ x: o.x + estado.cfg.sx - 1, y: o.y, z: o.z + estado.cfg.sz - 1 });
}

/** Coloca a cópia da torre i. @returns {boolean} */
function colocar(/** @type {number} */ i) {
  if (!estado.cfg) return false;
  try {
    if (!carregada(i)) {
      faltando.add(i);
      return false;
    }
    world.structureManager.place(ESTRUTURA, fim(), origemDaTorre(CENTROS_PADRAO[i], estado.cfg), { includeEntities: false });
    faltando.delete(i);
    return true;
  } catch (e) {
    registrarErro(`Torres do End: colocar ${i}`, e);
    return false;
  }
}

function colocarTodas() {
  let n = 0;
  for (let i = 0; i < CENTROS_PADRAO.length; i++) if (colocar(i)) n++;
  return n;
}

/** Garante UM cristal por torre (no topo da torre nossa) e tira os do jogo que ficaram na altura do pilar antigo. Só roda quando uma luta começa. */
function acertarCristais() {
  if (!estado.cfg) return;
  const cfg = estado.cfg;
  const d = fim();
  for (const c of d.getEntities({ type: CRISTAL })) {
    if (cristalDeForaDeLugar(CENTROS_PADRAO, cfg, c.location)) c.remove();
  }
  const restantes = d.getEntities({ type: CRISTAL });
  for (const centro of CENTROS_PADRAO) {
    const alvo = posicaoDoCristal(centro, cfg);
    const jaTem = restantes.some((c) => Math.abs(c.location.x - alvo.x) < 1.5 && Math.abs(c.location.z - alvo.z) < 1.5 && Math.abs(c.location.y - alvo.y) < 1.5);
    if (!jaTem && d.getBlock({ x: centro.x, y: cfg.baseY, z: centro.z })) d.spawnEntity(CRISTAL, alvo);
  }
}

/** Uma luta começou (o dragão nasceu, inclusive no reinício com os 4 cristais). */
world.afterEvents.entitySpawn.subscribe(({ entity }) => {
  try {
    if (!estado.ativa || !estado.cfg || entity.typeId !== DRAGAO) return;
    for (const t of DEPOIS_DO_NASCER) {
      system.runTimeout(() => {
        try {
          colocarTodas();
          acertarCristais();
        } catch (e) {
          registrarErro("Torres do End: nascer do dragão", e);
        }
      }, t);
    }
  } catch (e) {
    registrarErro("Torres do End: spawn", e);
  }
});

/** A luta acabou: devolve as torres inteiras. */
world.afterEvents.entityDie.subscribe(({ deadEntity }) => {
  try {
    if (!estado.ativa || !estado.cfg || deadEntity.typeId !== DRAGAO) return;
    system.runTimeout(() => colocarTodas(), 100);
  } catch (e) {
    registrarErro("Torres do End: morte do dragão", e);
  }
});

/** Reparo enquanto o dragão voa (ele quebra blocos): uma torre por vez, só se há alguém no End. Também refaz as que ficaram descarregadas. */
system.runInterval(() => {
  try {
    if (!estado.ativa || !estado.cfg || !jogadoresNoFim().length) return;
    if (faltando.size) {
      const i = faltando.values().next().value;
      if (i !== undefined) colocar(i);
      return;
    }
    if (!fim().getEntities({ type: DRAGAO }).length) return;
    colocar(proxima);
    proxima = (proxima + 1) % CENTROS_PADRAO.length;
  } catch (e) {
    registrarErro("Torres do End: reparo", e);
  }
}, REPARO_TICKS);

// ───────────────────────────── comando da equipe ─────────────────────────────
const posInt = (/** @type {{x:number,y:number,z:number}} */ l) => ({ x: Math.floor(l.x), y: Math.floor(l.y), z: Math.floor(l.z) });

registrarComando(
  {
    nome: "torres",
    descricao: "Equipe: torres personalizadas do End (canto1 | canto2 | salvar | colocar | ligar | desligar | status | centros)",
    staff: true,
    parametros: [{ nome: "acao", tipo: "texto", opcional: true }],
  },
  (p, [acao]) => {
    const a = String(acao ?? "status").trim().toLowerCase();
    if (a === "canto1" || a === "canto2") {
      const pos = posInt(p.location);
      estado[a] = pos;
      return ok(p, `§7${a} marcado em §f${pos.x} ${pos.y} ${pos.z}§7. Fique no bloco do canto (pés); use dois cantos opostos da caixa da torre.`);
    }
    if (a === "salvar") {
      if (p.dimension.id !== DIM_END) return erro(p, "§cFaça isso no End, onde a torre está construída.");
      const { canto1, canto2 } = estado;
      if (!canto1 || !canto2) return erro(p, "§cMarque antes: /vulpus:torres canto1 e /vulpus:torres canto2.");
      const x1 = Math.min(canto1.x, canto2.x), x2 = Math.max(canto1.x, canto2.x);
      const y1 = Math.min(canto1.y, canto2.y), y2 = Math.max(canto1.y, canto2.y);
      const z1 = Math.min(canto1.z, canto2.z), z2 = Math.max(canto1.z, canto2.z);
      const sx = x2 - x1 + 1, sy = y2 - y1 + 1, sz = z2 - z1 + 1;
      const problema = conferirTamanho(sx, sy, sz);
      if (problema) return erro(p, `§c${problema} (a caixa tem ${sx}x${sy}x${sz}).`);
      try {
        world.structureManager.createFromWorld(ESTRUTURA, p.dimension, { x: x1, y: y1, z: z1 }, { x: x2, y: y2, z: z2 }, { includeEntities: false, includeBlocks: true, saveMode: StructureSaveMode.World });
      } catch (e) {
        registrarErro("Torres do End: salvar", e);
        return erro(p, "§cNão consegui salvar (trecho descarregado? chegue perto da torre e tente de novo).");
      }
      estado.cfg = { sx, sy, sz, baseY: y1 };
      guardar();
      return ok(p, `§aTorre salva (${sx}x${sy}x${sz}). §7O cristal fica em y=${y1 + sy}. Use §f/vulpus:torres colocar §7para pôr nas 10 posições e §f/vulpus:torres ligar §7para o reparo automático.`);
    }
    if (a === "colocar") {
      if (!estado.cfg) return erro(p, "§cSalve a torre antes (/vulpus:torres salvar).");
      const n = colocarTodas();
      acertarCristais();
      return ok(p, `§aColoquei a torre em §f${n}§a de 10 posições${faltando.size ? ` §7(${faltando.size} ficaram descarregadas: vá ao centro do End e repita)` : ""}. §7Cristais acertados.`);
    }
    if (a === "ligar" || a === "desligar") {
      if (a === "ligar" && !estado.cfg) return erro(p, "§cSalve a torre antes (/vulpus:torres salvar).");
      estado.ativa = a === "ligar";
      guardar();
      return ok(p, estado.ativa ? "§aReparo automático ligado (refaz a cada luta e enquanto o dragão voa)." : "§7Reparo automático desligado.");
    }
    if (a === "centros") {
      const cs = fim().getEntities({ type: CRISTAL });
      if (!cs.length) return msg(p, "§7Nenhum cristal carregado no End (chegue perto do centro).");
      msg(p, "§7Cristais no End (compare com as 10 posições da torre):");
      for (const c of cs.slice(0, 20)) msg(p, `§8x ${Math.floor(c.location.x)} y ${Math.floor(c.location.y)} z ${Math.floor(c.location.z)}`);
      return msg(p, `§7Posições usadas: ${CENTROS_PADRAO.map((c) => `${c.x},${c.z}`).join(" | ")}`);
    }
    if (a === "status") {
      const c = estado.cfg;
      return msg(p, c ? `§7Torre salva ${c.sx}x${c.sy}x${c.sz}, base y=${c.baseY}, reparo ${estado.ativa ? "§aligado" : "§cdesligado"}§7${faltando.size ? `, ${faltando.size} pendente(s)` : ""}.` : "§7Nenhuma torre salva ainda.");
    }
    return erro(p, "§cUse: /vulpus:torres canto1 | canto2 | salvar | colocar | ligar | desligar | status | centros");
  },
);

// ───────────────────────────── ganchos para o menu do End (end_menu.js e end_oficina.js)
export const torres = {
  ESTRUTURA,
  DIM_END,
  fim,
  /** @returns {ConfigTorre | null} */
  cfg: () => estado.cfg,
  /** @param {ConfigTorre} cfg */
  definirCfg(cfg) {
    estado.cfg = cfg;
    guardar();
  },
  ativa: () => estado.ativa,
  /** @param {boolean} ligado */
  ligar(ligado) {
    estado.ativa = ligado;
    guardar();
  },
  pendentes: () => faltando.size,
  /** Coloca a torre salva nas 10 posições e acerta os cristais. Devolve quantas ficaram no lugar. */
  colocarNas10() {
    const n = colocarTodas();
    acertarCristais();
    return n;
  },
  cristais: () => fim().getEntities({ type: CRISTAL }).map((c) => ({ x: Math.floor(c.location.x), y: Math.floor(c.location.y), z: Math.floor(c.location.z) })),
  centros: CENTROS_PADRAO,
};
