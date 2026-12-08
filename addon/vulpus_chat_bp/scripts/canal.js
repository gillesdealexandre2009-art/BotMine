// @ts-check
// Leitura do canal que o pack principal escreve: scoreboard (docs/spec/03_spec_fase2.md §8.5) e as tags de
// entidade do clã e do visual Kitsune (docs/spec/04_spec_clas.md). Só lê, nunca escreve.
import { world } from "@minecraft/server";

/** @typedef {import("@minecraft/server").Player} Player */
/** @typedef {import("@minecraft/server").ScoreboardObjective} ScoreboardObjective */

/** Versão do formato do canal que este pack entende. */
const VERSAO_CANAL = 1;
const TAG_KITSUNE = "vulpus:kitsune";
const TAG_BOOSTER = "vulpus:booster";
const NIVEL_MAXIMO = 1000;
const RANK_MAXIMO = 4;
const CARGO_MAXIMO = 5;
const RECOMPENSA_MAXIMA = 100_000_000;
/** "vulpus:cla:ABC:6" ou "vulpus:cla:ABC:6:pordosol" */
const TAG_CLA = /^vulpus:cla:([A-Z0-9]{3}):([0-9a-g])(?::([a-z]{1,16}))?$/;
const TAG_NOME = "vulpus:nome:";
/** "vulpus:emo:e508": o glyph do emoji antes do nome (só da faixa de emojis E400 a E5FF). */
const TAG_EMO = /^vulpus:emo:(e[4-5][0-9a-f]{2})$/;
const TAG_TEMA = /^vulpus:tema:([a-z]{1,16})$/;
/** "vulpus:msgcor:b": cor da mensagem do Kitsune (só uma das CORES_MENSAGEM vale; qualquer outra coisa é ignorada). */
const TAG_MSGCOR = /^vulpus:msgcor:([0-9a-hxy])$/;
/** "vulpus:rei:on": THE THREE CROWNS, as dimensões que o jogador governa (o = Overworld, n = Nether, e = End; sem repetir, nessa ordem). */
const TAG_REI = /^vulpus:rei:([one]{1,3})$/;
/** As 8 cores que o Kitsune escolhe para a mensagem (cópia de CORES_MENSAGEM em vulpus_bp/scripts/sistemas/kitsune_extras.js). */
const CORES_MENSAGEM = Object.freeze(["b", "a", "e", "d", "c", "6", "9", "3"]);
const APELIDO_MAX = 16;
/** Letras do apelido (cópia de LETRAS_APELIDO em vulpus_bp/scripts/sistemas/kitsune.js): latino, números, espaço e _ . - */
const LETRAS_APELIDO = /^[A-Za-z0-9À-ÖØ-öø-ÿ _.-]+$/;

/**
 * cla = tag, cor e tema do clã (null sem clã); o tema do nome e o apelido valem quando o addon pôs a tag (selo Kitsune, tema de evento
 * ou tema liberado para todos, ou apelido de um dono; "" = nenhum); msgCor = cor da mensagem (só com o selo; "" = branco).
 * recompensa = Caudas na cabeça (Caçada; 0 = nenhuma).
 * @typedef {{ nivel: number, rank: number, cargo: number, recompensa: number, kitsune: boolean,
 *   cla: { tag: string, cor: string, tema: string } | null, apelido: string, tema: string, msgCor: string, emoji?: string, booster?: boolean, reis?: string }} Identidade
 */

/**
 * Score do participante, ou undefined se ele ainda não tem score (o jogo lança
 * "Failed to resolve identity" em vez de devolver undefined).
 * @param {ScoreboardObjective | undefined} objective
 * @param {Player | string} participante
 */
function lerScore(objective, participante) {
  try {
    return objective?.getScore(participante);
  } catch {
    return undefined;
  }
}

/**
 * Score inteiro do jogador no objective, limitado a 0..maximo. Sem objective ou sem score dá 0.
 * @param {ScoreboardObjective | undefined} objective
 * @param {Player} player
 * @param {number} maximo
 */
function scoreDe(objective, player, maximo) {
  const valor = lerScore(objective, player);
  if (typeof valor !== "number" || !Number.isInteger(valor)) return 0;
  return Math.min(maximo, Math.max(0, valor));
}

/**
 * Identidade do jogador pelo canal, ou undefined se o canal não existe ou está noutra versão
 * (aí o chat fica vanilla). Jogador ainda sem score: nível 0, rank 0, sem cargo.
 * @param {Player} player
 * @returns {Identidade | undefined}
 */
export function lerIdentidade(player) {
  const scoreboard = world.scoreboard;
  const canal = scoreboard.getObjective("vulpus_canal");
  if (!canal || lerScore(canal, "#versao") !== VERSAO_CANAL) return undefined;
  const kitsune = player.hasTag(TAG_KITSUNE);
  const booster = player.hasTag(TAG_BOOSTER);
  return {
    nivel: scoreDe(scoreboard.getObjective("vulpus_nivel"), player, NIVEL_MAXIMO),
    rank: scoreDe(scoreboard.getObjective("vulpus_rank"), player, RANK_MAXIMO),
    cargo: scoreDe(scoreboard.getObjective("vulpus_cargo"), player, CARGO_MAXIMO),
    recompensa: scoreDe(scoreboard.getObjective("vulpus_recompensa"), player, RECOMPENSA_MAXIMA),
    kitsune,
    booster,
    ...lerTags(player.getTags(), kitsune, booster),
  };
}

/** "vulpus:chat:local" ou "vulpus:chat:time" (modo do chat; sem tag = global). */
const TAG_MODO = "vulpus:chat:";
/** Teto do raio do chat local (o canal é escrito pelo pack principal; qualquer valor maior que isso é ignorado). */
const RAIO_MAXIMO = 200;

/**
 * Modo do chat do jogador: "global", "local" ou "time".
 * @param {Player} player
 * @returns {"global" | "local" | "time"}
 */
export function lerModo(player) {
  for (const tag of player.getTags()) {
    if (!tag.startsWith(TAG_MODO)) continue;
    const modo = tag.slice(TAG_MODO.length);
    if (modo === "local" || modo === "time") return modo;
  }
  return "global";
}

/** Raio do chat local em blocos; 0 = desligado (ou sem canal). */
export function lerRaioLocal() {
  const valor = lerScore(world.scoreboard.getObjective("vulpus_canal"), "#chat_raio");
  return typeof valor === "number" && Number.isInteger(valor) ? Math.min(RAIO_MAXIMO, Math.max(0, valor)) : 0;
}

/**
 * Tag do clã (3 letras) do jogador, ou "" sem clã.
 * @param {Player} player
 */
export function lerTagCla(player) {
  for (const tag of player.getTags()) {
    const cla = TAG_CLA.exec(tag);
    if (cla) return cla[1];
  }
  return "";
}

/**
 * Tem cargo (helper, staff ou admin) pelo canal: lê o chat local de todo mundo.
 * @param {Player} player
 */
export function temCargo(player) {
  return scoreDe(world.scoreboard.getObjective("vulpus_cargo"), player, CARGO_MAXIMO) >= 1;
}

/**
 * Clã, apelido e tema pelas tags de entidade. Apelido estranho (símbolos, § ou grande demais) é ignorado.
 * @param {string[]} tags
 * @param {boolean} kitsune
 * @param {boolean} [booster]  o Booster também escolhe a cor da mensagem (e só ele pode a "h", o branco rosado/quartzo)
 * @returns {{ cla: { tag: string, cor: string, tema: string } | null, apelido: string, tema: string, msgCor: string, emoji: string, reis: string }}
 */
export function lerTags(tags, kitsune, booster = false) {
  /** @type {{ cla: { tag: string, cor: string, tema: string } | null, apelido: string, tema: string, msgCor: string, emoji: string, reis: string }} */
  const saida = { cla: null, apelido: "", tema: "", msgCor: "", emoji: "", reis: "" };
  for (const tag of tags) {
    const cla = TAG_CLA.exec(tag);
    if (cla) saida.cla = { tag: cla[1], cor: cla[2], tema: cla[3] ?? "" };
    // O apelido vale sem selo também: o addon só põe a tag quando é de um dono (sem selo) ou de quem tem o selo.
    if (tag.startsWith(TAG_NOME)) saida.apelido = decodificar(tag.slice(TAG_NOME.length));
    const emo = TAG_EMO.exec(tag);
    if (emo) saida.emoji = String.fromCharCode(parseInt(emo[1], 16)); // o addon só põe a tag de quem pode (selo Kitsune ou dono), como no apelido
    // O tema também vale sem selo (de evento, ou liberado para todos): o addon só põe a tag de quem pode usar.
    const tema = TAG_TEMA.exec(tag);
    if (tema) saida.tema = tema[1];
    // A cor da mensagem é só do selo e só entre as fixas: o texto de quem fala nunca vira código de cor.
    const rei = TAG_REI.exec(tag);
    if (rei) saida.reis = ["o", "n", "e"].filter((d) => rei[1].includes(d)).join(""); // só as três letras, na ordem: nada de texto livre no chat
    const cor = TAG_MSGCOR.exec(tag);
    if (cor && (kitsune || booster) && (CORES_MENSAGEM.includes(cor[1]) || (booster && (cor[1] === "h" || cor[1] === "x" || cor[1] === "y")))) saida.msgCor = cor[1];
  }
  return saida;
}

/**
 * Apelido gravado com encodeURIComponent; "" se não for um apelido válido.
 * @param {string} codificado
 */
function decodificar(codificado) {
  try {
    const nome = decodeURIComponent(codificado);
    return [...nome].length <= APELIDO_MAX && LETRAS_APELIDO.test(nome) ? nome : "";
  } catch {
    return "";
  }
}
