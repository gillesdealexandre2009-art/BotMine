// Constrói as arenas de duelo EM MEMÓRIA (sem o jogo) e:
//  1. confere cada bloco e cada estado contra a lista oficial do jogo (@minecraft/vanilla-data);
//  2. grava os blocos de cada mapa em JSON para o tools/duelos_previa.py desenhar a prévia.
// Uso: node tools/duelos_previa.mjs [pasta_saida]   (sem pasta: só confere e imprime o resumo em JSON)
import fs from "node:fs";
import path from "node:path";
import * as v from "@minecraft/vanilla-data";
import { MAPAS, construirArena, centro, vagasDoMapa } from "../vulpus_bp/scripts/sistemas/duelos_mapas.js";

const BLOCOS = new Set(Object.values(v.MinecraftBlockTypes));
// estados permitidos por bloco, lidos das tipagens oficiais (Pick<BlockStateSuperset, 'a' | 'b'>)
const dts = fs.readFileSync(new URL("../node_modules/@minecraft/vanilla-data/lib/mojang-block.d.ts", import.meta.url), "utf8");
const tipos = new Map();
for (const m of dts.matchAll(/export type (\w+States) = Pick<BlockStateSuperset, ([^>]+)>;/g)) tipos.set(m[1], [...m[2].matchAll(/'([^']+)'/g)].map((x) => x[1]));
const estadosDe = new Map();
for (const m of dts.matchAll(/'(minecraft:[a-z0-9_]+)': (\w+States);/g)) estadosDe.set(m[1], tipos.get(m[2]) ?? []);

class PincelMemoria {
  constructor() {
    this.ops = 0;
    this.blocos = new Map();
    this.erros = [];
  }
  checar(tipo, estados) {
    if (!BLOCOS.has(tipo)) this.erros.push(`bloco inexistente: ${tipo}`);
    if (estados) {
      const ok = estadosDe.get(tipo) ?? [];
      for (const k of Object.keys(estados)) if (!ok.includes(k)) this.erros.push(`estado ${k} não existe em ${tipo}`);
    }
  }
  fill(x1, y1, z1, x2, y2, z2, tipo, soAr = false, estados = undefined) {
    this.ops++;
    this.checar(tipo, estados);
    for (let x = Math.min(x1, x2); x <= Math.max(x1, x2); x++)
      for (let y = Math.min(y1, y2); y <= Math.max(y1, y2); y++)
        for (let z = Math.min(z1, z2); z <= Math.max(z1, z2); z++) {
          const k = `${x},${y},${z}`;
          if (tipo === "minecraft:air") this.blocos.delete(k);
          else this.blocos.set(k, tipo);
        }
  }
  set(x, y, z, tipo, estados) {
    this.ops++;
    this.checar(tipo, estados);
    const k = `${x},${y},${z}`;
    if (tipo === "minecraft:air") this.blocos.delete(k);
    else this.blocos.set(k, tipo);
  }
  id(x, y, z) {
    return this.blocos.get(`${x},${y},${z}`) ?? "minecraft:air";
  }
  estados() {
    return undefined;
  }
  superficie() {
    return undefined;
  }
  placa() {}
  existe(id) {
    return BLOCOS.has(id);
  }
}

const saida = process.argv[2];
const resumo = [];
for (const m of MAPAS) {
  const vaga = vagasDoMapa(m.id)[0];
  const p = new PincelMemoria();
  for (const _ of construirArena(p, vaga));
  const c = centro(vaga);
  resumo.push({ mapa: m.id, blocos: p.blocos.size, erros: [...new Set(p.erros)] });
  if (saida) {
    fs.mkdirSync(saida, { recursive: true });
    const lista = [];
    for (const [k, t] of p.blocos) {
      const [x, y, z] = k.split(",").map(Number);
      if (t === "minecraft:barrier" || t.startsWith("minecraft:light_block")) continue; // invisíveis no jogo
      lista.push([x - c.x, y - c.y, z - c.z, t.replace("minecraft:", "")]);
    }
    fs.writeFileSync(path.join(saida, `${m.id}.json`), JSON.stringify({ mapa: m, blocos: lista }));
  }
}
console.log(JSON.stringify(resumo));
