// @ts-check
// /vulpus:containers [raio]: procura blocos de guardar item (baús, barris, shulkers, funis...) em volta de quem pediu, só nos
// chunks já carregados. Teste da equipe: conta por tipo e mostra os mais perto. Um pedaço de 32x32 colunas por tick, então não pesa.
// Em modo Staff não mostra coordenadas (só a distância), como o resto do modo.
import { BlockVolume, system } from "@minecraft/server";
import { registrarComando } from "../core/comandos.js";
import { emModoStaff } from "../core/permissoes.js";
import { erro, msg, registrarErro } from "../core/util.js";

/** @typedef {import("@minecraft/server").Player} Player */
/** @typedef {import("@minecraft/server").Vector3} Vector3 */

const RAIO_PADRAO = 200;
const RAIO_MAXIMO = 200;
const LADO = 32;
const MOSTRAR = 5;

const CORES = ["white", "orange", "magenta", "light_blue", "yellow", "lime", "pink", "gray", "light_gray", "cyan", "purple", "blue", "brown", "green", "red", "black"];
/** Tipos de bloco que guardam itens. */
const TIPOS = Object.freeze([
  "minecraft:chest",
  "minecraft:trapped_chest",
  "minecraft:barrel",
  "minecraft:ender_chest",
  "minecraft:undyed_shulker_box",
  ...CORES.map((c) => `minecraft:${c}_shulker_box`),
  "minecraft:furnace",
  "minecraft:blast_furnace",
  "minecraft:smoker",
  "minecraft:hopper",
  "minecraft:dropper",
  "minecraft:dispenser",
  "minecraft:brewing_stand",
  "minecraft:crafter",
  "minecraft:chiseled_bookshelf",
  "minecraft:decorated_pot",
]);

/** Quem está com uma busca em andamento. @type {Set<string>} */
const buscando = new Set();

/** @param {string} id */
const nomeCurto = (id) => id.replace("minecraft:", "").replace(/_shulker_box$/, "_shulker");

/**
 * @param {Player} player
 * @param {number | undefined} pedido
 */
function procurar(player, pedido) {
  if (buscando.has(player.id)) return msg(player, "§eJá estou procurando para você. Espere terminar.");
  const raio = Math.min(RAIO_MAXIMO, Math.max(8, Math.floor(pedido ?? RAIO_PADRAO)));
  const dim = player.dimension;
  const origem = player.location;
  const { min, max } = dim.heightRange;
  /** @type {{ x: number, z: number }[]} */
  const pedacos = [];
  for (let x = Math.floor(origem.x) - raio; x <= origem.x + raio; x += LADO) {
    for (let z = Math.floor(origem.z) - raio; z <= origem.z + raio; z += LADO) pedacos.push({ x, z });
  }
  const escondeCoordenadas = emModoStaff(player);
  /** @type {Record<string, number>} */
  const contagem = {};
  /** @type {{ tipo: string, dist: number, x: number, y: number, z: number }[]} */
  const achados = [];
  let total = 0;
  let falhas = 0;
  let i = 0;
  buscando.add(player.id);
  msg(player, `§7Procurando blocos de guardar item em §f${raio}§7 blocos (só chunks carregados)...`);

  const passo = system.runInterval(() => {
    try {
      if (!player.isValid || i >= pedacos.length) {
        system.clearRun(passo);
        buscando.delete(player.id);
        if (player.isValid) resumo();
        return;
      }
      const { x, z } = pedacos[i++];
      const volume = new BlockVolume({ x, y: min, z }, { x: x + LADO - 1, y: max - 1, z: z + LADO - 1 });
      let lista;
      try {
        lista = dim.getBlocks(volume, { includeTypes: [...TIPOS] }, true);
      } catch {
        falhas++;
        return;
      }
      for (const loc of lista.getBlockLocationIterator()) {
        const dx = loc.x + 0.5 - origem.x;
        const dz = loc.z + 0.5 - origem.z;
        const dist = Math.hypot(dx, dz);
        if (dist > raio) continue;
        const tipo = dim.getBlock(loc)?.typeId;
        if (!tipo) continue;
        total++;
        contagem[tipo] = (contagem[tipo] ?? 0) + 1;
        achados.push({ tipo, dist, x: loc.x, y: loc.y, z: loc.z });
      }
    } catch (e) {
      system.clearRun(passo);
      buscando.delete(player.id);
      registrarErro("Achar containers", e);
    }
  }, 1);

  function resumo() {
    if (total === 0) {
      msg(player, `§aNenhum bloco de guardar item em ${raio} blocos.${falhas ? ` §7(${falhas} pedaços não puderam ser lidos)` : ""}`);
      return;
    }
    const porTipo = Object.entries(contagem)
      .sort((a, b) => b[1] - a[1])
      .map(([t, n]) => `§f${nomeCurto(t)}§7: ${n}`)
      .join("§8, ");
    achados.sort((a, b) => a.dist - b.dist);
    const perto = achados
      .slice(0, MOSTRAR)
      .map((a) => `§8• §f${nomeCurto(a.tipo)} §7a ${Math.round(a.dist)} blocos${escondeCoordenadas ? "" : ` §8(${a.x} ${a.y} ${a.z})`}`);
    msg(player, [`§aAchei §f${total}§a bloco(s) de guardar item em ${raio} blocos.`, porTipo, `§7Mais perto:`, ...perto].join("\n"));
  }
}

registrarComando(
  { nome: "containers", descricao: "Procura baús, barris e outros blocos de guardar item em volta (até 200 blocos).", staff: true, parametros: [{ nome: "raio", tipo: "inteiro", opcional: true }] },
  (p, args) => {
    try {
      procurar(p, typeof args[0] === "number" ? args[0] : undefined);
    } catch (e) {
      registrarErro("Achar containers", e);
      erro(p, "Não consegui procurar agora.");
    }
  },
);
