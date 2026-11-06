// @ts-check
// Vitrines do spawn (só o dono coloca): entidades paradas que ficam trocando de visual para mostrar os mimos.
//  - bandeira_kitsune: uma bandeira que troca entre os estilos Kitsune (o nome do estilo aparece em cima);
//  - bandeira_booster: a bandeira Booster, com o texto em cima alternando;
//  - nomes_kitsune: um boneco (suporte de armadura) com o nome e a tag do clã trocando de cor, uma a uma, por todos os temas do Kitsune;
//  - nomes_booster: o mesmo para o Booster, com as cores animadas do nome e do clã e a mensagem em branco rosado (quartzo).
// Tudo é só enfeite: nada aqui mexe em clã, guerra ou bandeira de verdade (ctf.js ignora as de vitrine).
import { EquipmentSlot, ItemStack, system, world } from "@minecraft/server";
import { registrarComando } from "../core/comandos.js";
import { ehDono } from "../core/dono.js";
import { erro, ok, registrarErro } from "../core/util.js";
import { pintar, temasDoGrupo } from "../cores.js";
import { ESTILOS_BANDEIRA_INFO } from "../textos/clas.js";
import { ESTILOS_BANDEIRA } from "./cla_dados.js";

/** @typedef {import("@minecraft/server").Player} Player */
/** @typedef {import("@minecraft/server").Entity} Entity */

/** Tag de toda entidade de vitrine (a bandeira do clã de verdade nunca tem). */
export const TAG_VITRINE = "vulpus:vitrine";
const TAG_TIPO = "vulpus:vit:";
const TAG_TEXTO = "vulpus:vit_txt";
const DIMENSOES = ["minecraft:overworld", "minecraft:nether", "minecraft:the_end"];
const PASSO = 6; // ticks entre as atualizações (anima as cores "onda")
const TICKS_BANDEIRA = 120; // 6 s por estilo
const TICKS_NOME = 80; // 4 s por tema
const REBUSCA = 100;
const AMOSTRA_NOME = "Raposinha";
const AMOSTRA_CLA = "VUL";

/** @type {Readonly<Record<string, string>>} tipo → nome no painel */
export const TIPOS = Object.freeze({
  bandeira_kitsune: "Bandeira Kitsune (troca de estilo)",
  bandeira_booster: "Bandeira Booster",
  nomes_kitsune: "Boneco: cores de nome e clã Kitsune",
  nomes_booster: "Boneco: cores de nome e clã Booster",
});

/** @type {Map<string, Entity[]>} tipo → entidades principais (cache, refeito a cada REBUSCA ticks) */
const cache = new Map();
/** @type {Map<string, string>} id da entidade → último texto escrito (só escreve quando muda) */
const escrito = new Map();
let proximaBusca = 0;

/** Temas do Kitsune, na ordem do menu: normais e depois os animados. @returns {[string, { nome: string }][]} */
const temasKitsune = () => [...temasDoGrupo("comum"), ...temasDoGrupo("animado")];

/** @param {Entity} e @param {string} texto */
function escrever(e, texto) {
  if (escrito.get(e.id) === texto) return;
  escrito.set(e.id, texto);
  e.nameTag = texto;
}

/** @param {string} tipo @returns {Entity[]} */
function achar(tipo) {
  /** @type {Entity[]} */
  const todos = [];
  for (const d of DIMENSOES) {
    try {
      for (const e of world.getDimension(d).getEntities({ tags: [TAG_VITRINE, TAG_TIPO + tipo] })) if (!e.hasTag(TAG_TEXTO)) todos.push(e);
    } catch {
      // dimensão sem jogadores carregados
    }
  }
  return todos;
}

/** O texto que paira acima do boneco: acha (ou cria) a entidade de texto ligada a ele. @param {Entity} boneco @returns {Entity | undefined} */
function textoDe(boneco) {
  const marca = `${TAG_TEXTO}:${boneco.id}`;
  const dim = boneco.dimension;
  const l = boneco.location;
  for (const e of dim.getEntities({ type: "vulpus:texto", tags: [marca], location: l, maxDistance: 4 })) if (e.isValid) return e;
  try {
    const t = dim.spawnEntity("vulpus:texto", { x: l.x, y: l.y + 1.75, z: l.z });
    t.addTag(TAG_VITRINE);
    t.addTag(TAG_TEXTO);
    t.addTag(marca);
    return t;
  } catch (e) {
    registrarErro("Vitrine: texto", e);
    return undefined;
  }
}

/** @param {number} tick @param {number} passo */
const indice = (tick, passo) => Math.floor(tick / passo);

/** @param {string} tipo @param {Entity} e @param {number} tick */
function animar(tipo, e, tick) {
  const fase = Math.floor(tick / PASSO);
  if (tipo === "bandeira_kitsune") {
    const n = ESTILOS_BANDEIRA.length - 1; // o último ("booster") não entra: tem a bandeira só dele
    const i = indice(tick, TICKS_BANDEIRA) % n;
    if (e.getProperty("vulpus:estilo") !== i + 1) e.setProperty("vulpus:estilo", i + 1);
    escrever(e, `§6✦ ${ESTILOS_BANDEIRA_INFO[ESTILOS_BANDEIRA[i]]?.nome ?? ESTILOS_BANDEIRA[i]} ✦`);
  } else if (tipo === "bandeira_booster") {
    if (e.getProperty("vulpus:estilo") !== ESTILOS_BANDEIRA.length) e.setProperty("vulpus:estilo", ESTILOS_BANDEIRA.length);
    const frases = ["§d✦ Bandeira Booster ✦", "§7Para quem impulsiona o servidor", "§fCores animadas e frase de chegada"];
    escrever(e, frases[indice(tick, TICKS_BANDEIRA / 2) % frases.length]);
  } else if (tipo === "nomes_kitsune") {
    const temas = temasKitsune();
    if (temas.length === 0) return;
    const [id, tema] = temas[indice(tick, TICKS_NOME) % temas.length];
    const nome = pintar(AMOSTRA_NOME, id, fase) ?? AMOSTRA_NOME;
    const cla = pintar(AMOSTRA_CLA, id, fase) ?? AMOSTRA_CLA;
    const t = textoDe(e);
    if (t) escrever(t, `§6✦ §8[${cla}§8] ${nome}§r\n§7${tema.nome}`);
  } else if (tipo === "nomes_booster") {
    const pares = [["brilhoametista", "claametista"], ["brilhorose", "clarose"]];
    const [nomeId, claId] = pares[indice(tick, TICKS_NOME) % pares.length];
    const nome = pintar(AMOSTRA_NOME, nomeId, fase) ?? AMOSTRA_NOME;
    const cla = pintar(AMOSTRA_CLA, claId, fase) ?? AMOSTRA_CLA;
    const t = textoDe(e);
    if (t) escrever(t, `§d✦ §8[${cla}§8] ${nome}§r\n§h» Oi, toca! Cheguei!§r\n§7Booster: nome e clã animados`);
  }
}

system.runInterval(() => {
  try {
    const tick = system.currentTick;
    if (tick >= proximaBusca) {
      proximaBusca = tick + REBUSCA;
      for (const tipo of Object.keys(TIPOS)) cache.set(tipo, achar(tipo));
    }
    for (const [tipo, lista] of cache) {
      for (const e of lista) if (e.isValid) animar(tipo, e, tick);
    }
  } catch (e) {
    registrarErro("Vitrines: animação", e);
  }
}, PASSO);

/** Veste o boneco: peças de couro tingidas. @param {Entity} boneco @param {{ red: number, green: number, blue: number }} cor */
function vestir(boneco, cor) {
  try {
    const eq = boneco.getComponent("minecraft:equippable");
    if (!eq) return;
    /** @type {[EquipmentSlot, string][]} */
    const pecas = [
      [EquipmentSlot.Head, "minecraft:leather_helmet"],
      [EquipmentSlot.Chest, "minecraft:leather_chestplate"],
      [EquipmentSlot.Legs, "minecraft:leather_leggings"],
      [EquipmentSlot.Feet, "minecraft:leather_boots"],
    ];
    for (const [slot, id] of pecas) {
      const item = new ItemStack(id, 1);
      const tinta = item.getComponent("minecraft:dyeable");
      if (tinta) tinta.color = { red: cor.red, green: cor.green, blue: cor.blue };
      eq.setEquipment(slot, item);
    }
  } catch (e) {
    registrarErro("Vitrine: roupa do boneco", e);
  }
}

/**
 * Coloca uma vitrine onde o dono está, olhando para ele.
 * @param {Player} player
 * @param {string} tipo
 * @returns {boolean}
 */
export function colocarVitrine(player, tipo) {
  if (!ehDono(player)) {
    erro(player, "Só o dono usa isso.");
    return false;
  }
  if (!Object.hasOwn(TIPOS, tipo)) {
    erro(player, `Vitrines: ${Object.keys(TIPOS).join(", ")}.`);
    return false;
  }
  try {
    const l = player.location;
    const pos = { x: Math.floor(l.x) + 0.5, y: Math.floor(l.y), z: Math.floor(l.z) + 0.5 };
    const dim = player.dimension;
    const giro = player.getRotation().y + 180;
    const bandeira = tipo.startsWith("bandeira");
    const e = dim.spawnEntity(bandeira ? "vulpus:bandeira" : "minecraft:armor_stand", pos);
    e.addTag(TAG_VITRINE);
    e.addTag(TAG_TIPO + tipo);
    e.setRotation({ x: 0, y: giro });
    if (bandeira) e.setProperty("vulpus:cor", 0);
    else vestir(e, tipo === "nomes_booster" ? { red: 255, green: 126, blue: 182 } : { red: 240, green: 130, blue: 40 });
    proximaBusca = 0; // entra na animação já
    ok(player, `Vitrine colocada: ${TIPOS[tipo]}. Para tirar, chegue perto e use /vulpus:vitrine remover.`);
    return true;
  } catch (e) {
    registrarErro("Vitrine: colocar", e);
    erro(player, "Não consegui colocar a vitrine aqui.");
    return false;
  }
}

/** @param {Entity} a @param {Entity} b */
const dist = (a, b) => Math.hypot(a.location.x - b.location.x, a.location.y - b.location.y, a.location.z - b.location.z);

/**
 * Remove a vitrine mais próxima (até 6 blocos), com o texto dela.
 * @param {Player} player
 * @returns {boolean}
 */
export function removerVitrine(player) {
  if (!ehDono(player)) {
    erro(player, "Só o dono usa isso.");
    return false;
  }
  try {
    const dim = player.dimension;
    const perto = dim.getEntities({ tags: [TAG_VITRINE], location: player.location, maxDistance: 6 }).filter((e) => !e.hasTag(TAG_TEXTO));
    if (perto.length === 0) {
      erro(player, "Nenhuma vitrine por perto (até 6 blocos).");
      return false;
    }
    const alvo = perto.sort((a, b) => dist(a, player) - dist(b, player))[0];
    for (const t of dim.getEntities({ tags: [`${TAG_TEXTO}:${alvo.id}`], location: alvo.location, maxDistance: 5 })) t.remove();
    escrito.delete(alvo.id);
    alvo.remove();
    proximaBusca = 0;
    ok(player, "Vitrine removida.");
    return true;
  } catch (e) {
    registrarErro("Vitrine: remover", e);
    return false;
  }
}

registrarComando(
  { nome: "vitrine", descricao: "Coloca ou remove vitrines do spawn (bandeiras e bonecos que trocam de visual), só o dono", parametros: [{ nome: "tipo", tipo: "texto" }] },
  (p, [tipo]) => {
    const t = String(tipo ?? "").toLowerCase();
    if (t === "remover") removerVitrine(p);
    else colocarVitrine(p, t);
  },
);
