// @ts-check
// Vitrines do spawn (só o dono coloca): entidades paradas que ficam trocando de visual para mostrar os mimos.
//  - bandeira_kitsune: uma bandeira que troca entre os estilos Kitsune (o nome do estilo aparece em cima);
//  - bandeira_booster: a bandeira Booster, com o texto em cima alternando;
//  - nomes_kitsune: um boneco (suporte de armadura) com o nome e a tag do clã trocando de cor, uma a uma, por todos os temas do Kitsune;
//  - armaduras_kitsune: um boneco que troca entre as armaduras do selo Kitsune (Kitsune e Nove Caudas);
//  - armaduras_booster: o mesmo para as armaduras do Booster (Cristal, MikuDayo e Bocchi). Kitsune e Booster são coisas separadas, cada uma com a sua vitrine;
//  - nomes_booster: o mesmo para o Booster, com as cores animadas do nome, do clã e da mensagem (inclui MikuDayo e Bocchi).
// Tudo é só enfeite: nada aqui mexe em clã, guerra ou bandeira de verdade (ctf.js ignora as de vitrine).
import { system, world } from "@minecraft/server";
import { registrarComando } from "../core/comandos.js";
import { lerMundo, salvarMundo } from "../core/db.js";
import { ehDono } from "../core/dono.js";
import { erro, ok, registrarErro } from "../core/util.js";
import { pintar, temasDoGrupo } from "../cores.js";
import { ESTILOS_BANDEIRA_INFO } from "../textos/clas.js";
import { ESTILOS_BANDEIRA, ESTILOS_SO_BOOSTER } from "./cla_dados.js";

/** @typedef {import("@minecraft/server").Player} Player */
/** @typedef {import("@minecraft/server").Entity} Entity */
/** @typedef {import("@minecraft/server").Dimension} Dimension */

/** Tag de toda entidade de vitrine (a bandeira do clã de verdade nunca tem). */
export const TAG_VITRINE = "vulpus:vitrine";
const TAG_TIPO = "vulpus:vit:";
const TAG_TEXTO = "vulpus:vit_txt";
const TAG_ID = "vulpus:vit_id:";
const CHAVE_VITRINES = "vulpus:vitrines";
const DIMENSOES = ["minecraft:overworld", "minecraft:nether", "minecraft:the_end", "vulpus:intervalo", "vulpus:arcade", "vulpus:skybound"];
const PASSO = 6; // ticks entre as atualizações (anima as cores "onda")
const TICKS_BANDEIRA = 120; // 6 s por estilo
const TICKS_NOME = 80; // 4 s por tema
const TICKS_ARMADURA = 160; // 8 s por conjunto de armadura
const REBUSCA = 100;
const AMOSTRA_NOME = "Raposinha";
const AMOSTRA_CLA = "VUL";

/** @type {Readonly<Record<string, string>>} tipo → nome no painel */
export const TIPOS = Object.freeze({
  bandeira_kitsune: "Bandeira Kitsune (troca de estilo)",
  bandeira_booster: "Bandeira Booster",
  nomes_kitsune: "Boneco: cores de nome e clã Kitsune",
  nomes_booster: "Boneco: cores de nome e clã Booster",
  armaduras_kitsune: "Boneco: armaduras Kitsune (Kitsune e Nove Caudas)",
  armaduras_booster: "Boneco: armaduras Booster (Cristal, MikuDayo e Bocchi)",
});

/** @type {Map<string, Entity[]>} tipo → entidades principais (cache, refeito a cada REBUSCA ticks) */
const cache = new Map();
/** @type {Map<string, string>} id da entidade → último texto escrito (só escreve quando muda) */
const escrito = new Map();
let proximaBusca = 0;
let proximaConferencia = 0;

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

/** @param {Entity} e @returns {string | undefined} id do registro da vitrine */
const idDe = (e) => e.getTags().find((x) => x.startsWith(TAG_ID))?.slice(TAG_ID.length);

/** @returns {{ id: string, tipo: string, d: string, x: number, y: number, z: number, yaw: number }[]} */
function lerRegistros() {
  const v = lerMundo(CHAVE_VITRINES);
  return Array.isArray(v) ? v : [];
}

/** @param {ReturnType<typeof lerRegistros>} lista */
function gravarRegistros(lista) {
  salvarMundo(CHAVE_VITRINES, lista);
}

/** O texto que paira acima do boneco: acha (ou cria) a entidade de texto ligada à vitrine pelo id do registro e a mantém no lugar. @param {Entity} boneco @returns {Entity | undefined} */
function textoDe(boneco) {
  const id = idDe(boneco);
  if (!id) return undefined;
  const marca = `${TAG_TEXTO}:${id}`;
  const dim = boneco.dimension;
  const l = boneco.location;
  const alvo = { x: l.x, y: l.y + 1.75, z: l.z };
  /** @type {Entity | undefined} */
  let achado;
  for (const e of dim.getEntities({ type: "vulpus:texto", tags: [marca] })) {
    if (!achado && e.isValid) achado = e;
    else e.remove(); // sobra
  }
  if (achado) {
    const m = achado.location;
    if (Math.hypot(m.x - alvo.x, m.y - alvo.y, m.z - alvo.z) > 0.3) achado.teleport(alvo, { dimension: dim }); // moveram o texto: volta
    return achado;
  }
  try {
    const t = dim.spawnEntity("vulpus:texto", alvo);
    t.addTag(TAG_VITRINE);
    t.addTag(TAG_TEXTO);
    t.addTag(marca);
    return t;
  } catch (e) {
    registrarErro("Vitrine: texto", e);
    return undefined;
  }
}

/** Conjuntos de armadura de cada vitrine: [tema, nome, cor do nome, prefixo do id]. A Kitsune guarda o id de sempre (vulpus:kitsune_<peça>). */
const CONJUNTOS = Object.freeze({
  armaduras_kitsune: /** @type {readonly (readonly [string, string, string, string])[]} */ ([
    ["kitsune", "Kitsune", "§c", "vulpus:kitsune_"],
    ["caudas", "Nove Caudas (upgrade)", "§6", "vulpus:caudas_"],
  ]),
  armaduras_booster: /** @type {readonly (readonly [string, string, string, string])[]} */ ([
    ["cristal", "Cristal Booster", "§d", "vulpus:cristal_"],
    ["mikudayo", "MikuDayo", "§b", "vulpus:mikudayo_"],
    ["bocchi", "Bocchi", "§d", "vulpus:bocchi_"],
    ["cavaleiro", "Cavaleiro KNT", "§6", "vulpus:cavaleiro_"],
  ]),
});
/** @type {Map<string, string>} id do boneco → conjunto que ele está vestindo */
const vestindo = new Map();

/**
 * Veste o boneco com as quatro peças de um conjunto e põe a espada do tema na mão (só enfeite). O suporte de armadura NÃO expõe o componente "minecraft:equippable" ao
 * script (medido no servidor de verdade), então a roupa vai por `replaceitem`, rodado como o próprio boneco.
 * @param {Entity} boneco @param {string} prefixo
 */
function vestirConjunto(boneco, prefixo) {
  for (const [slot, peca] of [["head", "helmet"], ["chest", "chestplate"], ["legs", "leggings"], ["feet", "boots"]]) {
    boneco.runCommand(`replaceitem entity @s slot.armor.${slot} 0 ${prefixo}${peca} 1`);
  }
  boneco.runCommand(`replaceitem entity @s slot.weapon.mainhand 0 ${prefixo}sword 1`); // a espada do mesmo tema (modelo 3D) na mão
}

/** @param {number} tick @param {number} passo */
const indice = (tick, passo) => Math.floor(tick / passo);

/** @param {string} tipo @param {Entity} e @param {number} tick */
function animar(tipo, e, tick) {
  const fase = Math.floor(tick / PASSO);
  if ((tipo === "nomes_kitsune" || tipo === "nomes_booster") && !vestindo.has(e.id)) {
    vestindo.set(e.id, "nomes"); // os bonecos de nomes ganham a armadura do tema (os já colocados antes também)
    try {
      vestirConjunto(e, tipo === "nomes_booster" ? "vulpus:cristal_" : "vulpus:kitsune_");
    } catch (err) {
      registrarErro("Vitrine: armadura do boneco de nomes", err);
    }
  }
  if (tipo === "bandeira_kitsune") {
    const kitsune = ESTILOS_BANDEIRA.filter((x) => !ESTILOS_SO_BOOSTER.includes(x)); // as do Booster têm a vitrine só delas
    const nome = kitsune[indice(tick, TICKS_BANDEIRA) % kitsune.length];
    const i = ESTILOS_BANDEIRA.indexOf(nome);
    if (e.getProperty("vulpus:estilo") !== i + 1) e.setProperty("vulpus:estilo", i + 1);
    escrever(e, `§6✦ ${ESTILOS_BANDEIRA_INFO[nome]?.nome ?? nome} ✦`);
  } else if (tipo === "bandeira_booster") {
    const boosters = ESTILOS_SO_BOOSTER.map((x) => ESTILOS_BANDEIRA.indexOf(x) + 1);
    const vez = indice(tick, TICKS_BANDEIRA) % boosters.length;
    if (e.getProperty("vulpus:estilo") !== boosters[vez]) e.setProperty("vulpus:estilo", boosters[vez]);
    const frases = [`§d✦ ${ESTILOS_BANDEIRA_INFO[ESTILOS_SO_BOOSTER[vez]]?.nome ?? "Bandeira Booster"} ✦`, "§7Para quem impulsiona o servidor", "§fCores animadas e frase de chegada"];
    escrever(e, frases[indice(tick, TICKS_BANDEIRA / 2) % frases.length]);
  } else if (tipo === "nomes_kitsune") {
    const temas = temasKitsune();
    if (temas.length === 0) return;
    const [id, tema] = temas[indice(tick, TICKS_NOME) % temas.length];
    const nome = pintar(AMOSTRA_NOME, id, fase) ?? AMOSTRA_NOME;
    const cla = pintar(AMOSTRA_CLA, id, fase) ?? AMOSTRA_CLA;
    const t = textoDe(e);
    if (t) escrever(t, `§6✦ §8[${cla}§8] ${nome}§r\n§7${tema.nome}`);
  } else if (tipo === "armaduras_kitsune" || tipo === "armaduras_booster") {
    const lista = CONJUNTOS[tipo];
    const [tema, nome, cor, prefixo] = lista[indice(tick, TICKS_ARMADURA) % lista.length];
    if (vestindo.get(e.id) !== tema) {
      vestindo.set(e.id, tema);
      try {
        vestirConjunto(e, prefixo);
      } catch (err) {
        registrarErro("Vitrine: armadura do boneco", err);
      }
    }
    const t = textoDe(e);
    if (t) escrever(t, `${cor}✦ ${nome} ✦§r\n§7Só visual: o poder é o da Netherite`);
  } else if (tipo === "nomes_booster") {
    const pares = [["brilhoametista", "claametista", ""], ["brilhorose", "clarose", ""], ["brilhomiku", "clamiku", "msgmiku"], ["brilhobocchi", "clabocchi", "msgbocchi"], ["brilhoknt", "claknt", ""]];
    const [nomeId, claId, msgId] = pares[indice(tick, TICKS_NOME) % pares.length];
    const nome = pintar(AMOSTRA_NOME, nomeId, fase) ?? AMOSTRA_NOME;
    const cla = pintar(AMOSTRA_CLA, claId, fase) ?? AMOSTRA_CLA;
    const frase = msgId ? `${pintar("» Oi, toca! Cheguei!", msgId, fase) ?? "» Oi, toca! Cheguei!"}§r` : "§h» Oi, toca! Cheguei!§r";
    const t = textoDe(e);
    if (t) escrever(t, `§d✦ §8[${cla}§8] ${nome}§r\n${frase}\n§7Booster: nome, clã e mensagem animados`);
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
    if (tick >= proximaConferencia) {
      proximaConferencia = tick + REBUSCA;
      conferirRegistros();
    }
  } catch (e) {
    registrarErro("Vitrines: animação", e);
  }
}, PASSO);

/** Cria a entidade de uma vitrine. @param {Dimension} dim @param {ReturnType<typeof lerRegistros>[number]} r @returns {Entity} */
function criar(dim, r) {
  const bandeira = r.tipo.startsWith("bandeira");
  const e = dim.spawnEntity(bandeira ? "vulpus:bandeira" : "minecraft:armor_stand", { x: r.x, y: r.y, z: r.z });
  e.addTag(TAG_VITRINE);
  e.addTag(TAG_TIPO + r.tipo);
  e.addTag(TAG_ID + r.id);
  e.setRotation({ x: 0, y: r.yaw });
  if (bandeira) e.setProperty("vulpus:cor", 0);
  else if (!r.tipo.startsWith("armaduras")) vestirConjunto(e, r.tipo === "nomes_booster" ? "vulpus:cristal_" : "vulpus:kitsune_");
  return e;
}

/** Cada vitrine registrada precisa ter a sua entidade, parada no ponto certo: se algo a apagar ou mover (limpeza, comando, outro sistema), volta. */
function conferirRegistros() {
  for (const r of lerRegistros()) {
    try {
      const dim = world.getDimension(r.d);
      if (!dim.isChunkLoaded({ x: r.x, y: r.y, z: r.z })) continue;
      const achadas = dim.getEntities({ tags: [TAG_ID + r.id] }).filter((e) => !e.hasTag(TAG_TEXTO));
      const [principal, ...sobras] = achadas;
      for (const s of sobras) s.remove();
      if (!principal) {
        criar(dim, r);
        proximaBusca = 0;
        continue;
      }
      const l = principal.location;
      if (Math.hypot(l.x - r.x, l.y - r.y, l.z - r.z) > 0.3) principal.teleport({ x: r.x, y: r.y, z: r.z }, { dimension: dim, rotation: { x: 0, y: r.yaw } });
    } catch (e) {
      registrarErro("Vitrine: conferir", e);
    }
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
    const yawRad = (player.getRotation().y * Math.PI) / 180;
    // 2 blocos à frente de quem coloca (e não em cima dela), olhando para ela
    const pos = { x: Math.floor(l.x - Math.sin(yawRad) * 2) + 0.5, y: Math.floor(l.y), z: Math.floor(l.z + Math.cos(yawRad) * 2) + 0.5 };
    const dim = player.dimension;
    const registro = { id: `${Date.now().toString(36)}${Math.floor(Math.random() * 1296).toString(36)}`, tipo, d: dim.id, x: pos.x, y: pos.y, z: pos.z, yaw: player.getRotation().y + 180 };
    const lista = lerRegistros();
    lista.push(registro);
    gravarRegistros(lista);
    const entidade = criar(dim, registro);
    proximaBusca = 0; // entra na animação já
    ok(player, `Vitrine colocada: ${TIPOS[tipo]}. Para tirar, chegue perto e use /vulpus:vitrine remover.`);
    // confere logo depois que a entidade continua lá (se algum sistema do spawn a apagar, a dona fica sabendo em vez de achar que não funcionou)
    system.runTimeout(() => {
      try {
        if (!entidade.isValid && player.isValid) erro(player, "A vitrine sumiu logo depois de criada: algo neste lugar a removeu. Me avise o que fica aqui perto (lobby, zona protegida).");
      } catch {
        // jogador saiu
      }
    }, 40);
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
    const id = idDe(alvo);
    if (id) {
      gravarRegistros(lerRegistros().filter((r) => r.id !== id));
      for (const t of dim.getEntities({ tags: [`${TAG_TEXTO}:${id}`] })) t.remove();
    }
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

// Vitrine é só para olhar: ninguém (nem a dona, sem querer) tira a armadura, troca peça ou derruba o boneco. Vale em qualquer lugar, com ou sem lobby.
world.beforeEvents.playerInteractWithEntity.subscribe((ev) => {
  try {
    if (ev.target.hasTag(TAG_VITRINE)) ev.cancel = true;
  } catch (e) {
    registrarErro("Vitrines: interação", e);
  }
});
world.beforeEvents.entityHurt.subscribe((ev) => {
  try {
    if (ev.hurtEntity.hasTag(TAG_VITRINE)) ev.cancel = true;
  } catch (e) {
    registrarErro("Vitrines: dano", e);
  }
});

registrarComando(
  { nome: "vitrine", descricao: "Coloca ou remove vitrines do spawn (bandeiras e bonecos que trocam de visual), só o dono", parametros: [{ nome: "tipo", tipo: "texto" }] },
  (p, [tipo]) => {
    const t = String(tipo ?? "").toLowerCase();
    if (t === "remover") removerVitrine(p);
    else colocarVitrine(p, t);
  },
);
