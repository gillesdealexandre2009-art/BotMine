// @ts-check
// "Pincel" das obras: a única parte que escreve blocos no mundo. Os geradores (montanha, masmorra) só falam com ele,
// então dá para testá-los com PincelMemoria sem o jogo.
import { BlockPermutation, BlockTypes, BlockVolume } from "@minecraft/server";
import { chunksDoVolume, MAX_PENDENTES } from "./obras_reparo.js";

/** @typedef {import("@minecraft/server").Dimension} Dimension */
/** @typedef {Record<string, string | number | boolean>} Estados */

export const Y_MIN = -64;
export const Y_MAX = 319;

/**
 * @typedef {object} Pincel
 * @property {number} ops  operações feitas (os geradores usam para saber a hora de ceder a vez)
 * @property {(x1: number, y1: number, z1: number, x2: number, y2: number, z2: number, tipo: string, soAr?: boolean, estados?: Estados) => void} fill
 * @property {(x: number, y: number, z: number, tipo: string, estados?: Estados) => void} set
 * @property {(x: number, y: number, z: number) => string | undefined} id  tipo do bloco (undefined = não carregado)
 * @property {(x: number, y: number, z: number) => Record<string, string | number | boolean> | undefined} estados  estados do bloco (undefined = não carregado ou sem estados)
 * @property {(x: number, z: number) => { y: number, id: string } | undefined} superficie  primeiro bloco sólido ou líquido de cima para baixo
 * @property {(x: number, y: number, z: number, linhas: string[]) => void} placa  escreve o texto de uma placa já posta
 * @property {(id: string) => boolean} existe  o jogo desta versão conhece esse bloco?
 */

/** Blocos que a superfície "atravessa": plantas, folhas, troncos e neve fina não são o chão. */
const NAO_CHAO = /(^minecraft:air$|leaves|_log$|_wood$|short_grass|tall_grass|fern|flower|poppy|dandelion|tulip|bluet|cornflower|daisy|allium|lily|bush|mushroom|vine|snow_layer|^minecraft:snow_layer$|sapling|cave_air|void_air|waterlily|reeds|deadbush|short_dry_grass|leaf_litter)/;

/** @param {string} id */
export function ehChao(id) {
  return !NAO_CHAO.test(id);
}

/** Pincel de verdade: escreve na dimensão. */
export class PincelMundo {
  /** @param {Dimension} dim */
  constructor(dim) {
    this.dim = dim;
    this.ops = 0;
    this.falhas = 0;
    /** colunas que ficaram sem terreno carregado (puladas) */
    this.semChao = 0;
    /** @type {string} */
    this.primeiraFalha = "";
    /** @type {Map<string, BlockPermutation>} */
    this.perms = new Map();
    /** O que não deu para escrever porque o trecho não estava carregado: a obra refaz no fim (ver obras_reparo.js). @type {import("./obras_reparo.js").Op[]} */
    this.pendentes = [];
    /** Quantas operações passaram do limite guardado (ficam sem reparo). */
    this.descartadas = 0;
  }

  /** @param {import("./obras_reparo.js").Op} op */
  anotar(op) {
    if (this.pendentes.length < MAX_PENDENTES) this.pendentes.push(op);
    else this.descartadas++;
  }

  /** Todos os chunks do volume estão carregados? @param {{ x1: number, z1: number, x2: number, z2: number }} v */
  carregado(v) {
    try {
      return chunksDoVolume(v).every(({ cx, cz }) => this.dim.isChunkLoaded({ x: cx * 16, y: 64, z: cz * 16 }));
    } catch {
      return true; // se não dá nem para perguntar, deixa o jogo decidir (a falha de um set é anotada)
    }
  }

  fill(x1, y1, z1, x2, y2, z2, tipo, soAr = false, estados = undefined) {
    const ya = Math.max(Y_MIN, Math.min(y1, y2)), yb = Math.min(Y_MAX, Math.max(y1, y2));
    if (ya > yb) return;
    this.ops++;
    // o jogo PULA, sem avisar, o pedaço do preenchimento que cai em chunk descarregado: anota para refazer
    if (!this.carregado({ x1, z1, x2, z2 })) this.anotar({ k: "fill", x1, y1, z1, x2, y2, z2, tipo, soAr, estados });
    try {
      const vol = new BlockVolume({ x: Math.min(x1, x2), y: ya, z: Math.min(z1, z2) }, { x: Math.max(x1, x2), y: yb, z: Math.max(z1, z2) });
      /** @type {any} */
      let alvo = tipo;
      if (estados) {
        const chave = tipo + JSON.stringify(estados);
        alvo = this.perms.get(chave);
        if (!alvo) {
          try {
            alvo = BlockPermutation.resolve(tipo, estados);
            this.perms.set(chave, alvo);
          } catch (e) {
            this.falha(`estado de ${tipo}`, e);
            alvo = tipo;
          }
        }
      }
      this.dim.fillBlocks(vol, alvo, soAr ? { blockFilter: { includeTypes: ["minecraft:air"] }, ignoreChunkBoundErrors: true } : { ignoreChunkBoundErrors: true });
    } catch (e) {
      this.falha(`fill ${tipo}`, e);
    }
  }

  /** Conta e guarda a primeira falha de cada tipo (a obra segue: um bloco ruim não derruba a geração). @param {string} onde @param {unknown} e */
  falha(onde, e) {
    this.falhas++;
    if (!this.primeiraFalha) this.primeiraFalha = `${onde}: ${e instanceof Error ? e.message : String(e)}`;
  }

  set(x, y, z, tipo, estados) {
    if (y < Y_MIN || y > Y_MAX) return;
    this.ops++;
    try {
      if (!estados) {
        this.dim.setBlockType({ x, y, z }, tipo);
        return;
      }
      const chave = tipo + JSON.stringify(estados);
      let perm = this.perms.get(chave);
      if (!perm) {
        try {
          perm = BlockPermutation.resolve(tipo, estados);
        } catch (e) {
          this.falha(`estado de ${tipo}`, e);
          this.dim.setBlockType({ x, y, z }, tipo);
          return;
        }
        this.perms.set(chave, perm);
      }
      this.dim.setBlockPermutation({ x, y, z }, perm);
    } catch (e) {
      this.falha(`set ${tipo}`, e);
      try {
        if (!this.dim.isChunkLoaded({ x, y: 64, z })) this.anotar({ k: "set", x, y, z, tipo, estados });
      } catch {
        // sem como saber: fica como falha comum
      }
    }
  }

  id(x, y, z) {
    return this.dim.getBlock({ x, y, z })?.typeId;
  }

  estados(x, y, z) {
    try {
      return this.dim.getBlock({ x, y, z })?.permutation.getAllStates();
    } catch {
      return undefined;
    }
  }

  superficie(x, z) {
    let topo;
    try {
      topo = this.dim.getTopmostBlock({ x, z });
    } catch {
      topo = undefined;
    }
    if (!topo) {
      this.semChao++;
      return undefined;
    }
    let y = topo.location.y;
    for (let i = 0; i < 40 && y > Y_MIN; i++) {
      const b = this.dim.getBlock({ x, y, z });
      if (!b) {
        this.semChao++;
        return undefined;
      }
      if (ehChao(b.typeId)) return { y, id: b.typeId };
      y--;
    }
    return { y, id: this.dim.getBlock({ x, y, z })?.typeId ?? "minecraft:stone" };
  }

  existe(id) {
    try {
      return BlockTypes.get(id) !== undefined;
    } catch {
      return false;
    }
  }

  placa(x, y, z, linhas) {
    try {
      const sinal = this.dim.getBlock({ x, y, z })?.getComponent("minecraft:sign");
      if (sinal && "setText" in sinal) /** @type {any} */ (sinal).setText(linhas.join("\n"));
    } catch {
      // a placa é só informação: sem ela a obra continua
    }
  }
}

/** Pincel de memória, para os testes: guarda os blocos num mapa e simula um terreno plano. */
export class PincelMemoria {
  /**
   * @param {{ chao?: (x: number, z: number) => { y: number, id: string } }} [opcoes]
   */
  constructor(opcoes = {}) {
    this.ops = 0;
    /** @type {Map<string, string>} */
    this.blocos = new Map();
    /** estados dos blocos postos com set() @type {Map<string, Estados>} */
    this.estadosMem = new Map();
    /** @type {Map<string, string[]>} */
    this.placas = new Map();
    this.chao = opcoes.chao ?? (() => ({ y: 64, id: "minecraft:grass_block" }));
  }

  /** @param {number} x @param {number} y @param {number} z */
  chave(x, y, z) {
    return `${x},${y},${z}`;
  }

  fill(x1, y1, z1, x2, y2, z2, tipo, soAr = false) {
    this.ops++;
    for (let x = Math.min(x1, x2); x <= Math.max(x1, x2); x++) {
      for (let y = Math.max(Y_MIN, Math.min(y1, y2)); y <= Math.min(Y_MAX, Math.max(y1, y2)); y++) {
        for (let z = Math.min(z1, z2); z <= Math.max(z1, z2); z++) {
          if (soAr && (this.id(x, y, z) ?? "minecraft:air") !== "minecraft:air") continue;
          this.blocos.set(this.chave(x, y, z), tipo);
        }
      }
    }
  }

  set(x, y, z, tipo, estados) {
    this.ops++;
    this.blocos.set(this.chave(x, y, z), tipo);
    if (estados) this.estadosMem.set(this.chave(x, y, z), estados);
    else this.estadosMem.delete(this.chave(x, y, z));
  }

  estados(x, y, z) {
    return this.estadosMem.get(this.chave(x, y, z));
  }

  id(x, y, z) {
    const k = this.chave(x, y, z);
    if (this.blocos.has(k)) return this.blocos.get(k);
    const c = this.chao(x, z);
    if (y === c.y) return c.id;
    return y < c.y ? "minecraft:stone" : "minecraft:air";
  }

  superficie(x, z) {
    for (let y = 300; y > Y_MIN; y--) {
      const id = this.id(x, y, z);
      if (id && id !== "minecraft:air" && ehChao(id)) return { y, id };
    }
    return undefined;
  }

  existe() {
    return true;
  }

  placa(x, y, z, linhas) {
    this.placas.set(this.chave(x, y, z), linhas);
  }
}

/**
 * Pincel recortado: repassa ao pincel de baixo só o que cai dentro de uma caixa (x e z; y livre). O resto é ignorado e
 * `id`/`superficie` fora dela respondem `undefined` ("não carregado"). Serve para construir uma obra grande em janelas:
 * cada janela abre só a sua área de ticking e roda o MESMO gerador, e o que cai fora dela fica para a janela vizinha.
 * Como cada bloco só é escrito pela janela que o contém e na mesma ordem do gerador, o resultado é igual ao de uma obra só.
 * `ops` conta toda chamada (até as ignoradas) para os geradores cederem a vez no mesmo ritmo.
 * @implements {Pincel}
 */
export class PincelRecortado {
  /** @param {Pincel} base @param {{ x1: number, x2: number, z1: number, z2: number }} caixa */
  constructor(base, caixa) {
    this.base = base;
    this.c = caixa;
    this.ops = 0;
  }

  /** @param {number} x @param {number} z */
  dentro(x, z) {
    return x >= this.c.x1 && x <= this.c.x2 && z >= this.c.z1 && z <= this.c.z2;
  }

  fill(x1, y1, z1, x2, y2, z2, tipo, soAr = false, estados = undefined) {
    this.ops++;
    const xa = Math.max(Math.min(x1, x2), this.c.x1), xb = Math.min(Math.max(x1, x2), this.c.x2);
    const za = Math.max(Math.min(z1, z2), this.c.z1), zb = Math.min(Math.max(z1, z2), this.c.z2);
    if (xa > xb || za > zb) return;
    this.base.fill(xa, Math.min(y1, y2), za, xb, Math.max(y1, y2), zb, tipo, soAr, estados);
  }

  set(x, y, z, tipo, estados) {
    this.ops++;
    if (this.dentro(x, z)) this.base.set(x, y, z, tipo, estados);
  }

  id(x, y, z) {
    return this.dentro(x, z) ? this.base.id(x, y, z) : undefined;
  }

  estados(x, y, z) {
    return this.dentro(x, z) ? this.base.estados(x, y, z) : undefined;
  }

  superficie(x, z) {
    return this.dentro(x, z) ? this.base.superficie(x, z) : undefined;
  }

  existe(id) {
    return this.base.existe(id);
  }

  placa(x, y, z, linhas) {
    if (this.dentro(x, z)) this.base.placa(x, y, z, linhas);
  }
}
