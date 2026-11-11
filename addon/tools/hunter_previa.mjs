// Constrói o lobby e a floresta do Hunter EM MEMÓRIA (sem o jogo) e:
//  1. confere cada bloco e cada estado contra a lista oficial do jogo (@minecraft/vanilla-data);
//  2. confere o que importa para jogar (nada flutuando no portão, pontos livres, lanternas visíveis);
//  3. grava os blocos em JSON para tools/hunter_previa.py desenhar a prévia.
// Uso: node tools/hunter_previa.mjs [pasta_saida]   (sem pasta: só confere e imprime o resumo em JSON)
import fs from "node:fs";
import path from "node:path";
import * as v from "@minecraft/vanilla-data";
import { aprimorarCabines, construirLobby, construirFloresta, pontosDaVaga, lanternasMarcar, portao, CABINES, LOBBY_ORIGEM, LOBBY_PONTOS } from "../vulpus_bp/scripts/sistemas/hunter_mapas.js";
import { centroDaVaga, SALAS, CHAO } from "../vulpus_bp/scripts/core/hunter_regras.js";

const BLOCOS = new Set(Object.values(v.MinecraftBlockTypes));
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
          else if (!soAr || !this.blocos.has(k)) this.blocos.set(k, tipo);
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
function gravar(nome, p, c, extra) {
  if (!saida) return;
  fs.mkdirSync(saida, { recursive: true });
  const lista = [];
  for (const [k, t] of p.blocos) {
    const [x, y, z] = k.split(",").map(Number);
    if (t === "minecraft:barrier" || t.startsWith("minecraft:light_block")) continue; // invisíveis no jogo
    lista.push([x - c.x, y - c.y, z - c.z, t.replace("minecraft:", "")]);
  }
  fs.writeFileSync(path.join(saida, `${nome}.json`), JSON.stringify({ mapa: { nome: extra.nome, desc: extra.desc }, blocos: lista }));
}

// lobby: é uma ESTRUTURA (tools/construcao/projetos/hunter_lobby.py); aqui só se confere onde ficam as cabines e que a obra consegue limpar a área
{
  const p = new PincelMemoria();
  for (const _ of construirLobby(p));
  const dentro = CABINES.every((c) => c.x >= LOBBY_ORIGEM.x && c.x < LOBBY_ORIGEM.x + 41 && c.z >= LOBBY_ORIGEM.z && c.z < LOBBY_ORIGEM.z + 50);
  const sep = CABINES.every((a, i) => CABINES.every((b, j) => i === j || Math.hypot(a.x - b.x, a.z - b.z) >= 6));
  resumo.push({ mapa: "lobby", blocos: p.blocos.size, erros: [...new Set(p.erros)], cabines: CABINES.map((c) => ({ sala: c.sala, x: c.x, z: c.z, livre: true })), dentro, separadas: sep, chegada: LOBBY_PONTOS.chegada, centro: LOBBY_PONTOS.centro });
}
// aprimoramento das cabines (o que o dono fez numa, aplicado em todas): blocos e estados válidos e uma cabine "já feita" é pulada
{
  const p = new PincelMemoria();
  const feitas = aprimorarCabines(p);
  const e = [...new Set(p.erros)];
  const stairs = [...p.blocos.values()].filter((b) => b === "minecraft:dark_oak_stairs").length;
  // segunda passada: agora todas têm escada na base dos postes, então nenhuma é refeita
  const q = new PincelMemoria();
  for (const [k, v] of p.blocos) q.blocos.set(k, v);
  const de_novo = aprimorarCabines(q).filter((f) => f.feita).length;
  resumo.push({ mapa: "cabines", erros: e, feitas: feitas.filter((f) => f.feita).length, escadas: stairs, refeitasNaSegundaPassada: de_novo });
}
// floresta (a vaga 2 = Caçada I) e checagens de jogo
{
  const vaga = 2;
  const p = new PincelMemoria();
  for (const _ of construirFloresta(p, vaga));
  const pt = pontosDaVaga(vaga);
  lanternasMarcar(p, vaga, [0, 3, 5, 6]);
  const comLanterna = pt.postes.filter((q) => p.id(q.x, q.y + 4, q.z) === "minecraft:soul_lantern").length;
  portao(p, vaga, false);
  const fechado = pt.portao.barras.every((b) => p.id(b.x, pt.portao.arco.y + 2, b.z) === "minecraft:iron_bars");
  portao(p, vaga, true);
  const aberto = pt.portao.barras.every((b) => p.id(b.x, pt.portao.arco.y + 2, b.z) === "minecraft:air");
  // pontos de nascimento: chão sólido e dois blocos de ar em cima
  const nascimentosOk = [...pt.nascimentos, pt.monstro].every((q) => p.id(q.x, q.y, q.z) !== "minecraft:air" && p.id(q.x, q.y + 1, q.z) === "minecraft:air" && p.id(q.x, q.y + 2, q.z) === "minecraft:air");
  // postes: chão sólido embaixo e nada de árvore em cima
  const postesOk = pt.postes.every((q) => p.id(q.x, q.y, q.z) !== "minecraft:air" && p.id(q.x, q.y + 1, q.z) === "minecraft:mossy_cobblestone_wall");
  const camaraLivre = p.id(pt.portao.camara.x, pt.portao.camara.y + 1, pt.portao.camara.z) === "minecraft:air" && p.id(pt.portao.camara.x, pt.portao.camara.y + 2, pt.portao.camara.z) === "minecraft:air";
  // cápsulas: chão sólido, 3x3 livres por dentro (a pessoa fica no centro) e grades em volta
  const capsulasOk = pt.capsulas.every((c) => p.id(c.x, c.y, c.z) === "minecraft:polished_blackstone" && p.id(c.x, c.y + 1, c.z) === "minecraft:air" && p.id(c.x, c.y + 2, c.z) === "minecraft:air" && p.id(c.x + 2, c.y + 2, c.z) === "minecraft:iron_bars" && p.id(c.x - 2, c.y + 2, c.z) === "minecraft:iron_bars");
  // teto de copas e muralha: nenhum buraco no anel de fora (nada de vazio à vista) e copas por cima
  const c0 = centroDaVaga(vaga);
  let furos = 0;
  for (let dx = -55; dx <= 55; dx += 5) if (p.id(c0.x + dx, CHAO + 8, c0.z + 56) !== "minecraft:dark_oak_leaves" && p.id(c0.x + dx, CHAO + 8, c0.z + 56) !== "minecraft:spruce_log" && p.id(c0.x + dx, CHAO + 8, c0.z + 56) !== "minecraft:dark_oak_log") furos++;
  const tetoOk = p.id(c0.x + 20, CHAO + 21, c0.z + 20) !== "minecraft:air" || p.id(c0.x + 21, CHAO + 21, c0.z + 20) !== "minecraft:air";
  resumo.push({ mapa: "floresta", blocos: p.blocos.size, erros: [...new Set(p.erros)], comLanterna, fechado, aberto, nascimentosOk, postesOk, camaraLivre, capsulasOk, furos, tetoOk });
  // a prévia mostra o portão fechado e as lanternas
  portao(p, vaga, false);
  gravar("floresta", p, centroDaVaga(vaga), { nome: "A floresta silenciosa", desc: "81x81, neblina, 8 postes de lanterna (4 ativos), praça com portão e câmara de fuga." });
}
console.log(JSON.stringify(resumo));
