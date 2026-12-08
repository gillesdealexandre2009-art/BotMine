// @ts-check
// Dimensão da Introdução (vulpus:intro): lugar vazio, isolado e com neblina onde o dono constrói a cena de chegada de quem entra pela
// primeira vez. Aqui só há o "lugar": registro, chão inicial para começar a construir, ida e volta do dono e a neblina de dentro.
// O fluxo de quem chega pela primeira vez (levar para cá, segurar, liberar para o lobby) está no fim deste arquivo e fica DESLIGADO até o
// dono marcar a saída (/vulpus:intro saida) e ligar (/vulpus:intro ligar).
import { BlockVolume, GameMode, system, world } from "@minecraft/server";
import { registrarBloqueioComando, registrarComando } from "../core/comandos.js";
import { TAG_CHEGADA_PENDENTE, adiarVinculoSe } from "../core/ponte_estado.js";
import { dadosJogador, editarJogador, lerMundo, salvarMundo } from "../core/db.js";
import { TAG_TESTE_NOVATO } from "../core/tutorial_gate.js";
import { ehDono } from "../core/dono.js";
import { emitir } from "../core/efeitos.js";
import { ehStaff } from "../core/permissoes.js";
import { registrarBloqueioTeleporte, teleportar } from "../core/teleporte.js";
import { erro, formatarCoords, msg, registrarErro, som } from "../core/util.js";
import { SO_DONO } from "../textos/dono.js";
import { DISCOS } from "../textos/discos_catalogo.js";
import * as textos from "../textos/intro.js";
import { localSpawn } from "./spawn.js";
import { emMinigame } from "./mg_estado.js";
import * as Z from "./intro_zonas.js";

/** @typedef {import("@minecraft/server").Player} Player */

/** Bichos que não podem existir na dimensão (monstros e passivos que aparecem sozinhos). */
const PASSIVOS = /^minecraft:(sheep|cow|pig|chicken|horse|donkey|mule|rabbit|llama|trader_llama|goat|bat|squid|glow_squid|cod|salmon|tropical_fish|pufferfish|turtle|panda|fox|parrot|axolotl|frog|tadpole|mooshroom|camel|sniffer|armadillo|polar_bear|strider|happy_ghast)$/;

/** É um bicho que não devia estar aqui? (Jogador, item, suporte de armadura e o que é do addon ficam.) @param {import("@minecraft/server").Entity} e */
function ehIntruso(e) {
  try {
    const id = e.typeId;
    if (id.startsWith("vulpus:") || id === "minecraft:player" || id === "minecraft:item" || id === "minecraft:armor_stand") return false;
    if (PASSIVOS.test(id)) return true;
    return e.matches({ families: ["monster"] });
  } catch {
    return false;
  }
}

/** Manda a pessoa para o spawn do servidor (ou o do mundo). @param {Player} player */
function mandarParaSpawn(player) {
  try {
    const s = localSpawn();
    if (s) player.teleport({ x: s.x, y: s.y, z: s.z }, { dimension: world.getDimension(s.d) });
    else {
      const d = world.getDefaultSpawnLocation();
      player.teleport({ x: d.x + 0.5, y: Math.max(d.y, 64), z: d.z + 0.5 }, { dimension: world.getDimension("minecraft:overworld") });
    }
    return true;
  } catch (e) {
    registrarErro("Introdução: mandar para o spawn", e);
    return false;
  }
}
/** @typedef {import("@minecraft/server").Dimension} Dimension */

export const DIM_INTRO = "vulpus:intro";
/** Neblina do resource pack (vulpus_rp/fogs/intro.json) e o nome com que ela é empurrada para a pessoa. */
/** Neblina de quem faz a introdução (curta: não deixa ver além das paredes, sem cegar) e a do dono construindo (longa, a de antes). */
const FOG_JOGO = "vulpus:nevoa_intro_jogo";
const FOG_OBRA = "vulpus:nevoa_intro";
const FOG_NOME = "vulpus_intro";
const CHAVE_CHAO = "vulpus:intro:chao";
/** Ponto de chegada (centro da plataforma, um bloco acima do chão). */
const CHEGADA = Object.freeze({ x: 0.5, y: 100, z: 0.5 });
const Y_CHAO = CHEGADA.y - 1;
/** Meia-largura da plataforma inicial: 17x17. */
const META = 8;
const PASSO_FOG = 20;
/** Quanto esperar os chunks da plataforma carregarem antes de desistir (ticks). */
const ESPERA_CHUNKS = 200;

// ------------------------------------------------------------------------------------ registro da dimensão
let erroDimensao = "";
// A dimensão só pode ser registrada na partida do sistema (startup).
system.beforeEvents.startup.subscribe(({ dimensionRegistry }) => {
  if (!dimensionRegistry) return;
  try {
    dimensionRegistry.registerCustomDimension(DIM_INTRO);
  } catch (e) {
    erroDimensao = String(e);
  }
});

/** A dimensão, ou undefined se o mundo não a tem. */
export function dimIntro() {
  try {
    return world.getDimension(DIM_INTRO);
  } catch {
    return undefined;
  }
}

/** @param {Player} p */
export const naIntro = (p) => p.dimension.id === DIM_INTRO;

/** @returns {{ x: number, y: number, z: number, d: string, ry: number }} */
export const chegadaIntro = () => ({ ...CHEGADA, d: DIM_INTRO, ry: 0 });

world.afterEvents.worldLoad.subscribe(() => {
  (erroDimensao ? console.warn : console.log)("[Vulpus] Intro: dimensão " + (dimIntro() ? "disponível" : "indisponível") + (erroDimensao ? " (" + erroDimensao + ")" : ""));
});

// ------------------------------------------------------------------------------------ chão inicial
let preparando = false;

/**
 * Chão para começar a construir (uma vez): o mundo vazio não tem onde pisar. Espera os chunks carregarem (quem chegou é quem os carrega),
 * preenche a plataforma e marca o ponto de chegada com um bloco de ouro. Quem caiu enquanto isso volta para a chegada.
 * @param {Dimension} dim
 */
function prepararChao(dim) {
  if (preparando || lerMundo(CHAVE_CHAO, false) === true) return;
  preparando = true;
  const cantos = [-META, META].flatMap((x) => [-META, META].map((z) => ({ x, y: Y_CHAO, z })));
  let ticks = 0;
  const run = system.runInterval(() => {
    try {
      ticks += 2;
      if (!cantos.every((c) => dim.isChunkLoaded(c))) {
        if (ticks < ESPERA_CHUNKS) return;
        system.clearRun(run);
        preparando = false;
        registrarErro("Intro: chão", "os chunks da plataforma não carregaram a tempo");
        return;
      }
      system.clearRun(run);
      dim.fillBlocks(new BlockVolume({ x: -META, y: Y_CHAO, z: -META }, { x: META, y: Y_CHAO, z: META }), "minecraft:smooth_stone");
      dim.setBlockType({ x: 0, y: Y_CHAO, z: 0 }, "minecraft:gold_block");
      salvarMundo(CHAVE_CHAO, true);
      preparando = false;
      for (const p of dim.getPlayers()) {
        if (p.location.y < Y_CHAO) p.teleport(CHEGADA, { dimension: dim, keepVelocity: false });
      }
    } catch (e) {
      system.clearRun(run);
      preparando = false;
      registrarErro("Intro: chão", e);
    }
  }, 2);
}

// ------------------------------------------------------------------------------------ ida e volta (só o dono)
/**
 * Leva o dono à Introdução. Sem espera; guarda a origem (o /voltar funciona).
 * @param {Player} player
 * @returns {boolean}
 */
export function irParaIntro(player) {
  if (!ehDono(player)) {
    erro(player, SO_DONO);
    return false;
  }
  const dim = dimIntro();
  if (!dim) {
    erro(player, textos.SEM_DIMENSAO);
    return false;
  }
  if (emMinigame(player)) {
    erro(player, textos.EM_MINIGAME);
    return false;
  }
  const ok = teleportar(player, chegadaIntro(), {
    nome: textos.NOME_DESTINO,
    semEspera: true,
    tema: "spawn",
    aoChegar: (p) => {
      const d = dimIntro();
      if (d) prepararChao(d);
      msg(p, textos.CHEGOU(formatarCoords(CHEGADA)) + "\n" + textos.COMANDO_IR(formatarCoords(CHEGADA)));
    },
  });
  // o chão só precisa existir quando alguém chega; começa a conferir já (o 1º chunk costuma carregar em poucos ticks)
  if (ok) prepararChao(dim);
  return ok;
}

/** Volta ao spawn do servidor. @param {Player} player */
export function sairDaIntro(player) {
  if (emDefinitivo.has(player.id)) return pararDefinitivo(player);
  if (!naIntro(player)) return false;
  pararMusica(player);
  const ok = mandarParaSpawn(player);
  if (ok) msg(player, textos.SAIU);
  return ok;
}


// ------------------------------------------------------------------------------------ neblina
/** @type {Map<string, string>} quem está com a neblina da Introdução e qual (a curta ou a de obra) */
const comFog = new Map();
/** Qual neblina a pessoa deve ver agora: o dono construindo vê a longa; todo o resto (jogador, teste simples e teste definitivo) vê a curta. @param {Player} p */
const fogDe = (p) => (donoLivre(p) && !emTeste.has(p.id) ? FOG_OBRA : FOG_JOGO);

/** @param {Player} player */
function tirarFog(player) {
  try {
    player.runCommand(`fog @s remove "${FOG_NOME}"`);
  } catch {
    // jogador saindo
  }
}

function atualizarFog() {
  const dim = dimIntro();
  const dentro = dim ? dim.getPlayers() : [];
  const ids = new Set(dentro.map((p) => p.id));
  // quem saiu da dimensão perde a neblina
  for (const id of [...comFog.keys()]) {
    if (ids.has(id)) continue;
    comFog.delete(id);
    const p = world.getAllPlayers().find((x) => x.id === id);
    if (p) tirarFog(p);
  }
  for (const player of dentro) {
    const fog = fogDe(player);
    if (comFog.get(player.id) === fog) continue; // já está com a neblina certa (troca quando o dono começa ou termina um teste)
    comFog.set(player.id, fog);
    tirarFog(player);
    try {
      player.runCommand(`fog @s push ${fog} "${FOG_NOME}"`);
    } catch (e) {
      registrarErro("Intro: neblina", e);
    }
  }
}

system.runInterval(() => {
  // varredura leve: só mexe em alguém se há gente na dimensão ou se sobrou neblina para tirar
  if (comFog.size > 0 || dimIntro()?.getPlayers().length) atualizarFog();
}, PASSO_FOG);

world.afterEvents.playerLeave.subscribe(({ playerId }) => {
  comFog.delete(playerId);
});

// ------------------------------------------------------------------------------------ sem monstros nem bichos naturais
world.afterEvents.entitySpawn.subscribe(({ entity }) => {
  try {
    if (entity.dimension.id !== DIM_INTRO || !ehIntruso(entity)) return;
    entity.remove();
  } catch {
    // já saiu
  }
});

// ------------------------------------------------------------------------------------ fluxo de quem chega pela primeira vez
// Desligado por padrão. Só começa a valer com TRÊS coisas: a dimensão disponível, a saída marcada e o dono ter ligado. Até lá, quem entra
// pela primeira vez continua indo direto ao spawn (boas_vindas.js). Quem já jogou antes nunca passa por aqui (só a 1ª entrada conta).
//
// O caminho de quem chega: a Kiza fala ao aparecer (chegada), no ponto 1 e no ponto 2 (zonas que o dono marca), e na saída. Na saída ela
// fala do vínculo ("agora só falta vincular a conta") e SÓ ENTÃO a pessoa vai ao spawn, onde aparece a tela do código. Nada de tela preta
// antes: o vínculo espera a introdução acabar (adiarVinculoSe). E a chegada completa (título, kit, aviso para o servidor) só acontece
// depois que a conta é vinculada (boas_vindas.js), para quem recebe o "bem-vindo" poder conversar de volta.

/** Quem já terminou a introdução (tag no jogador, vale para sempre e não mexe no formato dos dados). */
const TAG_INTRO_FEITA = "vulpus:intro_feita";
/** Quem está em modo aventura por causa da introdução (para ninguém quebrar a construção); a tag garante que o modo volta mesmo se o jogo for fechado. */
const TAG_AVENTURA = "vulpus:intro_aventura";
const CHAVE_LIGADA = "vulpus:intro:ligada";
/** Zonas marcadas pelo dono: onde a Kiza fala (ponto1, ponto2) e onde a introdução termina (saida). */
const CHAVES_ZONA = Object.freeze({ ponto1: "vulpus:intro:ponto1", ponto2: "vulpus:intro:ponto2", saida: "vulpus:intro:saida" });
export const RAIO_PADRAO = Object.freeze({ ponto1: 4, ponto2: 4, saida: 2 });
/** Nome de cada zona para as mensagens. */
export const NOMES_ZONA = Object.freeze({ ponto1: "Ponto 1", ponto2: "Ponto 2", saida: "Saída" });
/** Passou disto abaixo do chão (queda no vazio): volta para a chegada. */
const QUEDA_MAXIMA = 40;
const PASSO_FLUXO = 10;

/** @type {Map<string, Set<string>>} gatilhos já tocados nesta visita à dimensão, por pessoa */
const tocados = new Map();
/** @type {Set<string>} quem já deu o primeiro passo nesta visita (a 1ª fala e a música só começam depois: enquanto o jogo carrega, o som e a mensagem se perdem) */
const passou = new Set();
/** @type {Map<string, number>} quem ainda espera o primeiro passo (tick em que começou a esperar; serve para não esperar para sempre) */
const esperando = new Map();
/** Quanto a pessoa precisa andar (em blocos, na horizontal) a partir do ponto de chegada para contar como "deu um passo". */
const PASSO_MINIMO = 0.6;
/** Se a pessoa não se mexer em 30 s, a introdução começa mesmo assim. */
const ESPERA_MAXIMA = 600;

/** @param {string} id */
function esquecerPasso(id) {
  passou.delete(id);
  esperando.delete(id);
}

/** A pessoa já deu o primeiro passo desde que chegou (ou esperou demais)? Antes disso o cliente ainda pode estar carregando. @param {Player} p */
function deuPasso(p) {
  if (passou.has(p.id)) return true;
  const l = p.location;
  const dx = l.x - CHEGADA.x, dz = l.z - CHEGADA.z;
  const comeco = esperando.get(p.id) ?? system.currentTick;
  esperando.set(p.id, comeco);
  if (dx * dx + dz * dz > PASSO_MINIMO * PASSO_MINIMO || system.currentTick - comeco >= ESPERA_MAXIMA) {
    passou.add(p.id);
    esperando.delete(p.id);
    return true;
  }
  return false;
}

/** @type {Set<string>} quem está ouvindo a fala final (vai ser liberado quando ela acabar) */
const saindo = new Set();
/** @type {Set<string>} donos/staff fazendo o teste (as falas tocam, mas nada é gravado e ninguém sai da dimensão) */
const emTeste = new Set();
/** @type {Set<string>} dono fazendo o TESTE DEFINITIVO: tratado como jogador novo (leva ao spawn no fim; nada é gravado) */
const emDefinitivo = new Set();
/** @type {Set<string>} quem está numa SIMULAÇÃO de jogador novo (staff que entra e passa pelo processo todo): no fim fica em sobrevivência, como um novato de verdade */
const simulando = new Set();
/** Quem passa pela introdução como jogador novo toda vez que entra (a pessoa é da equipe; nada é gravado nem entregue). Nomes em minúsculas. */
const SIMULAR_AO_ENTRAR = Object.freeze(["baibai2337"]);
/** Jogadores de verdade que perderam a introdução e a refazem UMA vez na próxima entrada (nomes em minúsculas). Depois da vez fica a tag abaixo. */
const REFAZER_AO_ENTRAR = Object.freeze(["foguinho1974"]);
const TAG_INTRO_REFEITA = "vulpus:intro_refeita";
/** @type {Map<string, string>} modo de jogo de antes do teste definitivo (volta igual no fim) */
const modoAntes = new Map();
/** @type {((p: Player) => void)[]} o que acontece quando o teste definitivo termina (boas_vindas.js mostra a chegada completa simulada) */
const ouvintesTeste = [];
/** Dono livre = pode construir à vontade; no teste definitivo ele é tratado como jogador novo. @param {Player} p */
const donoLivre = (p) => (ehDono(p) || ehStaff(p)) && !emDefinitivo.has(p.id);

/** @param {(p: Player) => void} fn */
export function aoTesteDefinitivo(fn) {
  ouvintesTeste.push(fn);
}

// ---- música de fundo: as músicas do servidor em loop, volume constante, da chegada até sair
/** @type {Map<string, { i: number, timer: number | undefined }>} */
const musicas = new Map();

/** @param {Player} p @param {{ i: number, timer: number | undefined }} e */
function tocarFaixa(p, e) {
  if (musicas.get(p.id) !== e) return;
  if (!p.isValid) {
    musicas.delete(p.id);
    return;
  }
  const f = textos.MUSICAS[e.i % textos.MUSICAS.length];
  som(p, f.som, { volume: textos.VOLUME_MUSICA, pitch: 1 });
  e.timer = system.runTimeout(() => {
    e.i++;
    tocarFaixa(p, e);
  }, Math.round((f.seg + textos.PAUSA_MUSICA_S) * 20));
}

/** Começa a música (sempre pela primeira); não faz nada se já está tocando. @param {Player} p */
function iniciarMusica(p) {
  if (musicas.has(p.id)) return;
  const e = { i: 0, timer: /** @type {number | undefined} */ (undefined) };
  musicas.set(p.id, e);
  tocarFaixa(p, e);
}

/** Para a música dessa pessoa (corta o que estiver tocando). @param {Player} p */
function pararMusica(p) {
  const e = musicas.get(p.id);
  if (!e) return;
  musicas.delete(p.id);
  if (e.timer !== undefined) system.clearRun(e.timer);
  pararTodosOsSons(p);
}

/** Corta qualquer música que ainda esteja tocando para a pessoa (a da introdução e a da jukebox do lobby): na saída e na chegada da introdução. @param {Player} p */
function pararTodosOsSons(p) {
  for (const f of textos.MUSICAS) {
    try {
      p.runCommand(`stopsound @s ${f.som}`);
    } catch {
      // sem som tocando ou jogador saindo: tudo bem
    }
  }
  for (const d of DISCOS) {
    for (const id of [d.som, d.som.replace("vulpus.musica_", "vulpus.lobby.musica_")]) {
      try {
        p.runCommand(`stopsound @s ${id}`);
      } catch {
        // idem
      }
    }
  }
  try {
    p.runCommand("stopsound @s"); // garantia: tira tudo que sobrou (a próxima fala ou música começa depois)
  } catch {
    // idem
  }
}
/** @type {((p: Player) => void)[]} o que acontece quando alguém termina a introdução (a chegada completa vem de boas_vindas.js) */
const ouvintesLiberar = [];

/** @param {(p: Player) => void} fn */
export function aoLiberarIntro(fn) {
  ouvintesLiberar.push(fn);
}

/** @typedef {import("./intro_zonas.js").Zona} Zona */
/** @typedef {keyof typeof CHAVES_ZONA} NomeZona */
/** A zona marcada (círculo de centro e raio, ou caixa de dois cantos) ou undefined. @param {NomeZona} nome @returns {Zona | undefined} */
export function zonaIntro(nome) {
  return Z.lerZona(lerMundo(CHAVES_ZONA[nome], null));
}
export const saidaIntro = () => zonaIntro("saida");

/** O fluxo está valendo? (ligado, dimensão disponível e saída marcada) */
export const introLigada = () => lerMundo(CHAVE_LIGADA, false) === true && !!dimIntro() && !!saidaIntro();

/** @param {Player} p */
export const introFeita = (p) => {
  try {
    return p.hasTag(TAG_INTRO_FEITA);
  } catch {
    return true;
  }
};

/** @param {Player} p */
const dono = (p) => (ehDono(p) || ehStaff(p)) && !p.hasTag(TAG_TESTE_NOVATO);

/** @param {Player} p @param {Zona} z */
const dentroDaZona = (p, z) => Z.dentroDaZona(p.location, z);

/**
 * A pessoa ainda vai fazer (ou está fazendo) a introdução? Enquanto for verdade, o vínculo não a trava (tela preta): ela liga a conta só
 * no fim. Vale para quem acabou de entrar pela primeira vez (ainda não foi levada) e para quem está na dimensão sem ter terminado.
 * @param {Player} p
 */
export function introPendente(p) {
  try {
    if (!introLigada() || dono(p) || introFeita(p)) return false;
    // quem ainda tem a chegada pendente (o teletransporte foi recusado e a introdução tenta de novo) também segue sem a tela do código
    return naIntro(p) || !dadosJogador(p).primeira || p.hasTag(TAG_CHEGADA_PENDENTE);
  } catch {
    return false;
  }
}
adiarVinculoSe(introPendente);

/** Esta pessoa DEVE passar pela introdução (fluxo valendo, não é equipe sem tag de teste e ainda não terminou)? @param {Player} p */
export const introDevida = (p) => introLigada() && !dono(p) && !introFeita(p);

/** Modo aventura enquanto estiver na introdução. @param {Player} p */
function colocarAventura(p) {
  try {
    if (!p.hasTag(TAG_AVENTURA)) p.addTag(TAG_AVENTURA);
    if (p.getGameMode() !== GameMode.Adventure) p.setGameMode(GameMode.Adventure);
  } catch (e) {
    registrarErro("Introdução: modo aventura", e);
  }
}

/** Devolve o modo de jogo (sobrevivência) a quem estava em aventura por causa da introdução. @param {Player} p */
function restaurarModo(p) {
  try {
    if (!p.hasTag(TAG_AVENTURA)) return;
    p.removeTag(TAG_AVENTURA);
    p.setGameMode(GameMode.Survival);
  } catch (e) {
    registrarErro("Introdução: devolver o modo de jogo", e);
  }
}

/**
 * Leva quem entrou pela primeira vez à introdução. @param {Player} player
 * @returns {boolean} true se levou (a boas_vindas só faz a chegada completa depois que a conta for vinculada); false: segue o fluxo antigo
 */
export function iniciarIntro(player) {
  try {
    // o motivo de NÃO levar fica no log do servidor (antes era silencioso e ninguém sabia por que o novato não foi para a introdução)
    if (!introLigada()) {
      console.warn(`[Vulpus] Introdução: ${player.name} não foi levado: o fluxo não está valendo (ligada? dimensão? saída marcada?)`);
      return false;
    }
    if (introFeita(player)) return false;
    if (dono(player)) return false;
    const dim = dimIntro();
    if (!dim) return false;
    prepararChao(dim);
    const ok = teleportar(player, chegadaIntro(), { nome: textos.NOME_DESTINO, semEspera: true, tema: "spawn", salvarVoltar: false });
    if (!ok) console.warn(`[Vulpus] Introdução: ${player.name} não foi levado: o teletransporte foi recusado (combate, minigame ou espera?)`);
    if (ok) colocarAventura(player);
    return ok;
  } catch (e) {
    registrarErro("Introdução: iniciar", e);
    return false;
  }
}

/**
 * Toca falas da Kiza em sequência (áudio + legenda no chat; sem som quando a pessoa desligou os sons). Uma não atropela a outra.
 * @param {Player} player @param {readonly (keyof typeof textos.FALAS)[]} chaves
 * @param {{ exigirNaIntro?: boolean, atraso?: number }} [o]  exigirNaIntro: só toca se a pessoa ainda estiver na dimensão
 * @returns {number} ticks até a última fala acabar
 */
function tocarFalas(player, chaves, o = {}) {
  const exigir = o.exigirNaIntro !== false;
  let t = o.atraso ?? 0;
  for (const chave of chaves) {
    const f = textos.FALAS[chave];
    system.runTimeout(() => {
      try {
        if (!player.isValid || (exigir && !naIntro(player))) return;
        msg(player, f.texto);
        som(player, f.som, { volume: 1 });
      } catch (e) {
        registrarErro("Introdução: fala", e);
      }
    }, t);
    t += Math.round(f.seg * 20) + textos.PAUSA_ENTRE_FALAS;
  }
  return t;
}

/**
 * Toca as falas de um gatilho (uma vez por visita). @param {Player} player @param {keyof typeof textos.ROTEIRO} gatilho
 * @returns {number} ticks até acabar (0 se já tinha tocado)
 */
function tocarGatilho(player, gatilho) {
  if (gatilho === "chegada" && !deuPasso(player)) return 0; // ainda carregando: espera o primeiro passo
  let feitos = tocados.get(player.id);
  if (!feitos) tocados.set(player.id, (feitos = new Set()));
  if (feitos.has(gatilho)) return 0;
  feitos.add(gatilho);
  return tocarFalas(player, textos.ROTEIRO[gatilho], { atraso: gatilho === "chegada" ? textos.ATRASO_CHEGADA : 0 });
}

/** A fala "Prontinho": toca depois que a conta é vinculada, para quem fez a introdução (chamada por boas_vindas.js). @param {Player} player */
export function falaProntinho(player) {
  if (introFeita(player)) tocarFalas(player, ["prontinho"], { exigirNaIntro: false, atraso: 60 });
}

/** Avisa quem espera (boas_vindas.js) que a pessoa saiu da introdução, um instante depois, com a mudança de dimensão já assentada. @param {Player} player */
function notificarLiberacao(player) {
  system.runTimeout(() => {
    if (!player.isValid) return;
    for (const fn of ouvintesLiberar) {
      try {
        fn(player);
      } catch (e) {
        registrarErro("Introdução: liberar", e);
      }
    }
  }, 10);
}

/**
 * Reinicia a introdução de UMA pessoa (o Dono usa quando um novato não passou por ela): volta a ser "recém-chegada" (data da primeira entrada = agora, chegada
 * pendente, introdução por fazer) e é levada para a introdução. Não mexe em Caudas, itens nem conquistas. @param {Player} player
 * @returns {boolean} true se foi levada
 */
export function reiniciarIntroDe(player) {
  if (emDefinitivo.has(player.id)) limparDefinitivo(player);
  pararMusica(player);
  tocados.delete(player.id);
  esquecerPasso(player.id);
  saindo.delete(player.id);
  emTeste.delete(player.id);
  for (const tag of [TAG_INTRO_FEITA, TAG_AVENTURA]) {
    try {
      if (player.hasTag(tag)) player.removeTag(tag);
    } catch {
      // jogador saindo
    }
  }
  editarJogador(player, (j) => {
    j.primeira = Date.now();
  });
  player.addTag(TAG_CHEGADA_PENDENTE);
  return iniciarIntro(player);
}

/** Fim da introdução: marca como feita, leva ao spawn (onde o vínculo mostra o código) e avisa quem espera. @param {Player} player */
function liberarDaIntro(player) {
  try {
    player.addTag(TAG_INTRO_FEITA);
    pararMusica(player);
    tocados.delete(player.id);
    esquecerPasso(player.id);
    saindo.delete(player.id);
    restaurarModo(player);
    if (!mandarParaSpawn(player)) return;
    msg(player, textos.LIBERADO(player.name));
    notificarLiberacao(player);
  } catch (e) {
    registrarErro("Introdução: liberar", e);
  }
}

/** Limpa tudo do teste definitivo e devolve o modo de jogo de antes. @param {Player} p */
function limparDefinitivo(p) {
  const modo = simulando.has(p.id) ? GameMode.Survival : modoAntes.get(p.id);
  simulando.delete(p.id);
  emDefinitivo.delete(p.id);
  modoAntes.delete(p.id);
  tocados.delete(p.id);
  esquecerPasso(p.id);
  saindo.delete(p.id);
  pararMusica(p);
  try {
    if (p.hasTag(TAG_AVENTURA)) p.removeTag(TAG_AVENTURA);
    if (modo !== undefined) p.setGameMode(/** @type {any} */ (modo));
  } catch (e) {
    registrarErro("Introdução: fim do teste definitivo", e);
  }
}

/**
 * TESTE DEFINITIVO (Dono): faz a introdução inteira como um jogador novo (teletransporte, modo aventura, comandos e teleportes bloqueados, música e
 * falas, e no fim vai ao spawn). Nada é gravado e nada é entregue. Para sair antes: /vulpus:intro parar.
 * @param {Player} p
 */
export function testarDefinitivo(p) {
  if (!ehDono(p)) return erro(p, SO_DONO);
  if (emDefinitivo.has(p.id)) return erro(p, textos.DEFINITIVO_JA);
  const dim = dimIntro();
  if (!dim) return erro(p, textos.SEM_DIMENSAO);
  if (!saidaIntro()) return erro(p, textos.TESTE_SEM_SAIDA);
  if (emMinigame(p)) return erro(p, textos.EM_MINIGAME);
  comecarDefinitivo(p, dim, textos.DEFINITIVO_COMECOU);
}

/**
 * Leva a pessoa pela introdução como se fosse nova: teletransporte, modo aventura, comandos bloqueados, música e falas, e no fim o spawn.
 * @param {Player} p @param {Dimension} dim @param {string} aviso
 */
function comecarDefinitivo(p, dim, aviso) {
  modoAntes.set(p.id, String(p.getGameMode()));
  emDefinitivo.add(p.id);
  emTeste.delete(p.id);
  tocados.delete(p.id);
  esquecerPasso(p.id);
  saindo.delete(p.id);
  prepararChao(dim);
  const ok = teleportar(p, chegadaIntro(), { nome: textos.NOME_DESTINO, semEspera: true, tema: "spawn", salvarVoltar: false });
  if (!ok) {
    emDefinitivo.delete(p.id);
    modoAntes.delete(p.id);
    return;
  }
  colocarAventura(p);
  msg(p, aviso);
}

/**
 * Quando alguém da lista SIMULAR_AO_ENTRAR entra no jogo, passa pela introdução inteira como jogador novo (levada à dimensão, aventura, música, falas da
 * Kiza, saída para o spawn em sobrevivência e a chegada simulada). Nada é gravado nem entregue. Sem dimensão ou saída marcada, não faz nada.
 * @param {Player} p
 */
export function simularNovatoSeListado(p) {
  try {
    if (!SIMULAR_AO_ENTRAR.includes(p.name.toLowerCase()) || emDefinitivo.has(p.id) || naIntro(p)) return;
    const dim = dimIntro();
    if (!dim || !saidaIntro()) {
      console.warn(`[Vulpus] Introdução: a simulação de ${p.name} não começou (dimensão disponível? saída marcada?)`);
      return;
    }
    if (emMinigame(p)) return;
    simulando.add(p.id);
    comecarDefinitivo(p, dim, textos.SIMULACAO_COMECOU);
    if (!emDefinitivo.has(p.id)) simulando.delete(p.id); // o teletransporte foi recusado
  } catch (e) {
    registrarErro("Introdução: simulação de novato", e);
  }
}

/**
 * Quem está na lista REFAZER_AO_ENTRAR e ainda não refez: volta a ser "recém-chegado" (introdução por fazer, chegada pendente) e é levado a ela.
 * Vale uma vez só (tag). Chamado na entrada, antes de a chegada ser decidida. @param {Player} p
 * @returns {boolean} true se foi marcado para refazer (o chamador também reinicia os primeiros passos)
 */
export function refazerIntroSeListado(p) {
  try {
    if (!REFAZER_AO_ENTRAR.includes(p.name.toLowerCase()) || p.hasTag(TAG_INTRO_REFEITA)) return false;
    p.addTag(TAG_INTRO_REFEITA);
    reiniciarIntroDe(p);
    return true;
  } catch (e) {
    registrarErro("Introdução: refazer ao entrar", e);
    return false;
  }
}

/** Encerra o teste definitivo antes do fim. @param {Player} p @returns {boolean} */
export function pararDefinitivo(p) {
  if (!emDefinitivo.has(p.id)) {
    erro(p, textos.DEFINITIVO_NAO);
    return false;
  }
  limparDefinitivo(p);
  const ok = mandarParaSpawn(p);
  msg(p, textos.DEFINITIVO_PARADO);
  return ok;
}

/** O teste definitivo chegou ao fim: como na vida real (spawn, "Boa!", chegada completa e o "Prontinho"), sem gravar nem entregar nada. @param {Player} p */
function finalizarDefinitivo(p) {
  const eraSimulacao = simulando.has(p.id);
  limparDefinitivo(p);
  if (!mandarParaSpawn(p)) return;
  msg(p, textos.LIBERADO(p.name));
  system.runTimeout(() => {
    if (!p.isValid) return;
    for (const fn of ouvintesTeste) {
      try {
        fn(p);
      } catch (e) {
        registrarErro("Introdução: chegada simulada", e);
      }
    }
    tocarFalas(p, ["prontinho"], { exigirNaIntro: false, atraso: 60 });
    system.runTimeout(() => {
      if (p.isValid) msg(p, textos.DEFINITIVO_FIM);
    }, 300);
    if (eraSimulacao) {
      system.runTimeout(() => {
        if (p.isValid) p.sendMessage(textos.RECADO_KOPE); // recado de carinho depois da simulação (só para quem está na lista)
      }, 380);
    }
  }, 10);
}

/**
 * A pessoa chegou na saída: a Kiza fala do vínculo e, quando termina, a pessoa vai ao spawn (e o vínculo pede o código).
 * No teste do dono, só mostra o fim. @param {Player} player
 */
function iniciarSaida(player) {
  if (saindo.has(player.id)) return;
  saindo.add(player.id);
  const t = tocarFalas(player, textos.ROTEIRO.saida);
  system.runTimeout(() => {
    saindo.delete(player.id);
    if (!player.isValid || !naIntro(player)) return;
    if (emTeste.has(player.id)) {
      emTeste.delete(player.id);
      msg(player, textos.TESTE_FIM);
      return;
    }
    if (emDefinitivo.has(player.id)) return finalizarDefinitivo(player);
    liberarDaIntro(player);
  }, t + textos.ATRASO_FIM);
}

// quem está fazendo a introdução não usa comando nem teleporte para pular (o dono e a staff são livres)
registrarBloqueioComando((p, nome) => (naIntro(p) && !donoLivre(p) && !(emDefinitivo.has(p.id) && nome === "intro") ? textos.BLOQUEIO : undefined));
registrarBloqueioTeleporte((p) => (naIntro(p) && !donoLivre(p) ? textos.BLOQUEIO : undefined));

/** Cor das rodas de chamas que o dono vê no chão: dourada na saída, azul nos pontos. */
const COR_SAIDA = [{ red: 1, green: 0.78, blue: 0.22 }];
const COR_PONTO = [{ red: 0.3, green: 0.7, blue: 1 }];

system.runInterval(() => {
  try {
    const d = dimIntro();
    if (!d) return;
    const jogadores = d.getPlayers();
    for (const id of [...tocados.keys()]) if (!jogadores.some((p) => p.id === id)) tocados.delete(id); // saiu da dimensão: na próxima visita fala de novo
    for (const id of [...passou, ...esperando.keys()]) if (!jogadores.some((p) => p.id === id)) esquecerPasso(id);
    if (!jogadores.length) {
      passou.clear();
      esperando.clear();
      return;
    }
    const ligada = introLigada();
    const saida = saidaIntro();
    const p1 = zonaIntro("ponto1"), p2 = zonaIntro("ponto2");
    // quem saiu da dimensão sem passar pelas funções de saída (desconectou, teleporte por fora) perde a música
    for (const id of [...musicas.keys()]) {
      if (jogadores.some((p) => p.id === id)) continue;
      const fora = world.getAllPlayers().find((q) => q.id === id);
      if (fora) pararMusica(fora);
      else musicas.delete(id);
    }
    for (const p of jogadores) {
      if (donoLivre(p)) {
        if (p.hasTag(TAG_AVENTURA)) restaurarModo(p); // sobrou do teste definitivo (fechou o jogo no meio)
        // música: o dono construindo fica em silêncio; no teste simples ela toca
        if (emTeste.has(p.id)) iniciarMusica(p);
        else pararMusica(p);
        // dono e staff constroem à vontade; as zonas aparecem como rodas de chamas no chão; no teste, as falas tocam
        if (system.currentTick % 20 === 0) {
          for (const [z, cor] of /** @type {[Zona | undefined, typeof COR_SAIDA][]} */ ([[saida, COR_SAIDA], [p1, COR_PONTO], [p2, COR_PONTO]])) {
            if (z) for (const pt of Z.pontosDoContorno(z)) emitir(d, "minecraft:colored_flame_particle", pt, cor[0]);
          }
        }
        if (emTeste.has(p.id)) {
          tocarGatilho(p, "chegada");
          if (p1 && dentroDaZona(p, p1)) tocarGatilho(p, "ponto1");
          if (p2 && dentroDaZona(p, p2)) tocarGatilho(p, "ponto2");
          if (saida && dentroDaZona(p, saida)) iniciarSaida(p);
        }
        continue;
      }
      if (!emDefinitivo.has(p.id) && (!ligada || introFeita(p))) {
        // desligaram com gente dentro, ou quem já terminou voltou por algum caminho; quem não tinha terminado ainda precisa da chegada completa
        const faltava = !introFeita(p);
        restaurarModo(p);
        if (sairDaIntro(p) && faltava) notificarLiberacao(p);
        continue;
      }
      if (!musicas.has(p.id)) pararTodosOsSons(p); // a música do lobby (jukebox) não segue para dentro da introdução
      if (deuPasso(p)) iniciarMusica(p); // a música de fundo (e a 1ª fala) começam no primeiro passo: com o jogo ainda carregando, o som se perde
      colocarAventura(p); // confere a cada ciclo (quem voltou no meio da introdução, por exemplo)
      tocarGatilho(p, "chegada");
      if (p.location.y < Y_CHAO - QUEDA_MAXIMA) {
        p.teleport(CHEGADA, { dimension: d, keepVelocity: false });
        continue;
      }
      if (saindo.has(p.id)) continue;
      if (p1 && dentroDaZona(p, p1)) tocarGatilho(p, "ponto1");
      if (p2 && dentroDaZona(p, p2)) tocarGatilho(p, "ponto2");
      if (saida && dentroDaZona(p, saida)) iniciarSaida(p);
    }
  } catch (e) {
    registrarErro("Introdução: fluxo", e);
  }
}, PASSO_FLUXO);

// quem entra no jogo com a tag de aventura mas fora da introdução (o servidor caiu, ou saiu por fora do fluxo): devolve o modo de jogo
world.afterEvents.playerSpawn.subscribe(({ player }) => {
  system.runTimeout(() => {
    if (player.isValid && player.hasTag(TAG_AVENTURA) && !naIntro(player)) restaurarModo(player);
  }, 20);
});

world.afterEvents.playerLeave.subscribe(({ playerId }) => {
  tocados.delete(playerId);
  esquecerPasso(playerId);
  saindo.delete(playerId);
  emTeste.delete(playerId);
  emDefinitivo.delete(playerId);
  simulando.delete(playerId);
  modoAntes.delete(playerId);
  const m = musicas.get(playerId);
  if (m?.timer !== undefined) system.clearRun(m.timer);
  musicas.delete(playerId);
});

// ------------------------------------------------------------------------------------ comando do dono
/** @param {Zona | undefined} z */
const textoZona = (z) => Z.descreverZona(z, formatarCoords);

/** @param {Player} p */
function statusIntro(p) {
  msg(p, textos.STATUS({
    dimensao: !!dimIntro(),
    chao: lerMundo(CHAVE_CHAO, false) === true,
    saida: textoZona(zonaIntro("saida")),
    ponto1: textoZona(zonaIntro("ponto1")),
    ponto2: textoZona(zonaIntro("ponto2")),
    ligada: lerMundo(CHAVE_LIGADA, false) === true,
  }));
}

/** Marca um CÍRCULO onde o dono está. @param {Player} p @param {NomeZona} nome @param {number | undefined} raio */
export function marcarZona(p, nome, raio) {
  if (!naIntro(p)) return erro(p, textos.SO_NA_INTRO);
  const r = raio === undefined ? RAIO_PADRAO[nome] : raio;
  if (!Z.raioValido(r)) return erro(p, textos.SAIDA_RAIO);
  const l = p.location;
  const z = { x: Math.round(l.x * 2) / 2, y: Math.round(l.y * 2) / 2, z: Math.round(l.z * 2) / 2, r };
  salvarMundo(CHAVES_ZONA[nome], z);
  return msg(p, nome === "saida" ? textos.SAIDA_MARCADA(formatarCoords(z), r) : textos.PONTO_MARCADO(nome === "ponto1" ? 1 : 2, formatarCoords(z), r));
}

/** Marca uma CAIXA de dois cantos (em qualquer lugar: dá para digitar as coordenadas). @param {Player} p @param {NomeZona} nome @param {{ x: number, y: number, z: number }} a @param {{ x: number, y: number, z: number }} b */
export function marcarCaixa(p, nome, a, b) {
  const caixa = Z.normalizarCaixa(a, b);
  const problema = Z.problemaDaCaixa(caixa);
  if (problema) return erro(p, `§c${problema}`);
  salvarMundo(CHAVES_ZONA[nome], caixa);
  return msg(p, textos.CAIXA_MARCADA(NOMES_ZONA[nome], Z.descreverZona(caixa, formatarCoords) ?? ""));
}

/** Apaga uma zona. @param {Player} p @param {NomeZona} nome */
export function apagarZona(p, nome) {
  if (!zonaIntro(nome)) return erro(p, textos.ZONA_NAO_EXISTE(NOMES_ZONA[nome]));
  salvarMundo(CHAVES_ZONA[nome], undefined);
  return msg(p, textos.ZONA_APAGADA(NOMES_ZONA[nome]));
}

/** Leva o dono até o meio de uma zona (para conferir). @param {Player} p @param {NomeZona} nome */
export function irParaZona(p, nome) {
  const z = zonaIntro(nome);
  if (!z) return erro(p, textos.ZONA_NAO_EXISTE(NOMES_ZONA[nome]));
  const dim = dimIntro();
  if (!dim) return erro(p, textos.SEM_DIMENSAO);
  const c = Z.centroDaZona(z);
  try {
    p.teleport({ x: c.x, y: c.y + 0.5, z: c.z }, { dimension: dim });
  } catch (e) {
    registrarErro("Introdução: ir até a zona", e);
  }
}

/** Liga o fluxo (precisa da dimensão e da saída). @param {Player} p */
export function ligarIntro(p) {
  /** @type {string[]} */
  const faltas = [];
  if (!dimIntro()) faltas.push(textos.FALTA_DIMENSAO);
  if (!saidaIntro()) faltas.push(textos.FALTA_SAIDA);
  if (faltas.length) return erro(p, textos.NAO_PODE_LIGAR(faltas));
  salvarMundo(CHAVE_LIGADA, true);
  return msg(p, textos.LIGADA);
}

/** @param {Player} p */
export function desligarIntro(p) {
  salvarMundo(CHAVE_LIGADA, false);
  return msg(p, textos.DESLIGADA);
}

/** Começa o teste (as falas tocam, nada é gravado). @param {Player} p */
export function testarIntro(p) {
  if (!naIntro(p)) return erro(p, textos.SO_NA_INTRO);
  if (!saidaIntro()) return erro(p, textos.TESTE_SEM_SAIDA);
  emTeste.add(p.id);
  tocados.delete(p.id);
  esquecerPasso(p.id);
  saindo.delete(p.id);
  return msg(p, textos.TESTE_COMECOU);
}

export const introEstaLigada = () => lerMundo(CHAVE_LIGADA, false) === true;
export { statusIntro };

registrarComando(
  {
    nome: "intro",
    descricao: textos.CMD_INTRO + ". " + textos.CMD_INTRO_ACOES,
    parametros: [
      { nome: "acao", tipo: "texto", opcional: true },
      { nome: "raio", tipo: "inteiro", opcional: true },
    ],
  },
  (p, [acao, raio]) => {
    if (!ehDono(p)) return erro(p, SO_DONO);
    const a = acao === undefined ? "" : String(acao).trim().toLowerCase();
    switch (a) {
      case "":
        return naIntro(p) || emDefinitivo.has(p.id) ? sairDaIntro(p) : irParaIntro(p);
      case "definitivo":
        return testarDefinitivo(p);
      case "parar":
        return pararDefinitivo(p);
      case "status":
        return statusIntro(p);
      case "ligar":
        return ligarIntro(p);
      case "desligar":
        return desligarIntro(p);
      case "saida":
      case "ponto1":
      case "ponto2":
        return marcarZona(p, a, raio);
      case "testar":
        return testarIntro(p);
      default:
        return erro(p, textos.ACAO_INVALIDA);
    }
  },
);
