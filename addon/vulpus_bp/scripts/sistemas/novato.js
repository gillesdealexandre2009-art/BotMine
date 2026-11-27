// @ts-check
// Primeiros passos: reconhece quem acabou de chegar e mostra missões de apresentação (abrir o menu, diária, casa, clã,
// masmorra, Raposa Mãe). Tudo é lido dos sistemas que já existem, sem contador novo. Cada missão paga Caudas uma vez só
// por pessoa (não se repete, então não precisa de teto diário). Quem passou da janela de dias não é incomodado.
import { system, world } from "@minecraft/server";
import { ITEM_MENU } from "../config.js";
import { ehDono } from "../core/dono.js";
import { ehStaff } from "../core/permissoes.js";
import { TAG_TESTE_NOVATO, esquecerMarcos, fezMarco, marcarFeito, registrarTrancaTutorial } from "../core/tutorial_gate.js";
import { registrarComando } from "../core/comandos.js";
import { config, dadosJogador, lerMundo, salvarMundo } from "../core/db.js";
import { Lista } from "../core/forms.js";
import { online } from "../core/jogadores.js";
import { TAG_CHEGADA_PENDENTE } from "../core/ponte_estado.js";
import { mostrarTitulo } from "../core/tela.js";
import { msg, registrarErro, som } from "../core/util.js";
import { barra } from "../glyphs.js";
import * as textos from "../textos/novato.js";
import { adicionarCaudas } from "./caudas.js";
import { claDe } from "./cla_dados.js";
import { darConquista } from "./conquistas.js";
import { progresso, temSelo } from "./masm_estado.js";
import { emMinigame } from "./mg_estado.js";
import { darFicha } from "./pets_bonus.js";
import { irSpawn } from "./spawn.js";

/** @typedef {import("@minecraft/server").Player} Player */
/** @typedef {{ m: number, fim: boolean, a: boolean, l: boolean, p: boolean }} Estado  m = máscara das missões já pagas; a = já viu a chegada; l = a cela abriu (obrigatórias feitas); p = pulou o tutorial */

const PREFIXO = "vulpus:nv:";
const PASSO = 100;
const ENTRE_LEMBRETES = 3600;
const ESPERA_CHEGADA = 220;
const DIA_MS = 86_400_000;
const CONQUISTA = "passos";

/** @type {Map<string, Estado>} */
const cache = new Map();
/** @type {Map<string, number>} */
const lembrou = new Map();
/** Quem abriu o menu nesta sessão (missão do menu). */
const abriuMenu = new Set();

/** @param {string} id @returns {Estado} */
function estado(id) {
  let e = cache.get(id);
  if (!e) {
    const s = /** @type {any} */ (lerMundo(PREFIXO + id, {}));
    e = { m: Number.isFinite(s?.m) ? s.m : 0, fim: s?.fim === true, a: s?.a === true, l: s?.l === true, p: s?.p === true };
    cache.set(id, e);
  }
  return e;
}

/** @param {string} id */
function gravar(id) {
  const e = cache.get(id);
  if (e) salvarMundo(PREFIXO + id, e);
}

/** Chamado quando a pessoa abre o menu principal (item ou comando). @param {Player} player */
export function marcarMenu(player) {
  abriuMenu.add(player.id);
  system.run(() => conferir(player));
}

/**
 * @param {string} id
 * @param {Player} player
 */
function cumpriu(id, player) {
  switch (id) {
    case "menu":
      return abriuMenu.has(player.id);
    case "diaria":
      return dadosJogador(player).diaria.dia !== "";
    case "casa":
      return dadosJogador(player).casas.length > 0;
    case "cla":
      return !!claDe(player);
    case "masmorra": {
      const p = progresso(player.id);
      return p.selos > 0 || p.inicio.some((t) => t > 0);
    }
    case "guardiao":
      return temSelo(player.id, 1);
    case "esq":
    case "feira":
      return fezMarco(player.id, id);
    default:
      return false;
  }
}

/** Ainda está na janela dos primeiros passos? @param {Player} player */
export function ehNovato(player) {
  const cfg = config();
  if (!cfg.novatoLigado || estado(player.id).fim) return false;
  const primeira = dadosJogador(player).primeira;
  return primeira > 0 && Date.now() - primeira < cfg.novatoDias * DIA_MS;
}

// ---- a cela do novato (tutorial trancado): só para quem chegou DEPOIS que o recurso entrou no ar; quem já jogava não passa por isso
const CHAVE_DESDE = "vulpus:tutorial_desde";
let desdeMs = 0;

/** Quando o tutorial trancado passou a valer (gravado uma vez, na primeira subida com o recurso). */
function desde() {
  if (desdeMs > 0) return desdeMs;
  let v = Number(lerMundo(CHAVE_DESDE, 0));
  if (!Number.isFinite(v) || v <= 0) {
    v = Date.now();
    salvarMundo(CHAVE_DESDE, v);
  }
  return (desdeMs = v);
}

/** Está trancada na cela do novato (menu só com missões e portal de saída fechado)? Equipe nunca fica. @param {Player} player */
export function emTutorial(player) {
  try {
    if (!config().tutorialTrancado || ((ehStaff(player) || ehDono(player)) && !player.hasTag(TAG_TESTE_NOVATO))) return false;
    const e = estado(player.id);
    if (e.l || e.fim || e.p || !ehNovato(player)) return false;
    return dadosJogador(player).primeira >= desde();
  } catch {
    return false;
  }
}
registrarTrancaTutorial(emTutorial);
system.run(() => {
  try {
    desde();
  } catch (e) {
    registrarErro("Tutorial: início", e);
  }
});

/** Missões na ordem da tela, com o índice do bit. */
export function missoesOrdenadas() {
  return textos.MISSOES.map((m, i) => ({ m, i })).sort((a, b) => a.m.o - b.m.o);
}

/** Estado das missões de uma pessoa, para a tela da cela. @param {Player} player */
export function situacao(player) {
  conferir(player);
  const e = estado(player.id);
  const lista = missoesOrdenadas().map(({ m, i }) => ({ ...m, feita: (e.m & (1 << i)) !== 0 }));
  const proxima = lista.find((x) => !x.feita && x.obrig) ?? lista.find((x) => !x.feita);
  return { lista, proxima, feitas: lista.filter((x) => x.feita).length, total: lista.length, caudas: config().novatoCaudas };
}

/** Esquece, só na memória, o estado dos primeiros passos de uma pessoa (o reset já apagou o que estava gravado). @param {string} id */
export function esquecerNovato(id) {
  cache.delete(id);
  abriuMenu.delete(id);
  esquecerMarcos(id);
  lembrou.delete(id);
}

/** Zera os primeiros passos e a cela de uma pessoa (o Dono reinicia o progresso de um novato). Não mexe em Caudas nem em itens. @param {Player} player */
export function reiniciarNovato(player) {
  cache.set(player.id, { m: 0, fim: false, a: false, l: false, p: false });
  gravar(player.id);
  abriuMenu.delete(player.id);
  esquecerMarcos(player.id);
  lembrou.delete(player.id);
}

/** Pula o tutorial: abre a cela e termina os primeiros passos, SEM pagar as Caudas das missões. @param {Player} player */
export function pularTutorial(player) {
  const e = estado(player.id);
  e.p = true;
  e.l = true;
  e.fim = true;
  gravar(player.id);
  msg(player, textos.CELA_PULOU);
}

/**
 * Confere as missões e paga as que acabaram de ser cumpridas.
 * @param {Player} player
 */
function conferir(player) {
  if (!player.isValid || !ehNovato(player)) return;
  const cfg = config();
  const e = estado(player.id);
  let mudou = false;
  textos.MISSOES.forEach((m, i) => {
    const bit = 1 << i;
    if (e.m & bit || !cumpriu(m.id, player)) return;
    e.m |= bit;
    mudou = true;
    if (cfg.novatoCaudas > 0) adicionarCaudas(player, cfg.novatoCaudas);
    msg(player, textos.MISSAO_FEITA(m.nome, cfg.novatoCaudas));
    som(player, "random.levelup", { pitch: 1.2, volume: 0.6 });
  });
  if (!e.l && textos.MISSOES.every((m, i) => !m.obrig || e.m & (1 << i))) {
    e.l = true;
    mudou = true;
    if (cfg.tutorialTrancado) {
      mostrarTitulo(player, textos.CELA_TITULO_ABERTA, { subtitulo: textos.CELA_SUBTITULO_ABERTA });
      msg(player, textos.CELA_ABERTA);
      som(player, "random.levelup", { pitch: 0.9, volume: 0.8 });
    }
  }
  if (e.m === (1 << textos.MISSOES.length) - 1 && !e.fim) {
    e.fim = true;
    mudou = true;
    if (cfg.novatoBonus > 0) adicionarCaudas(player, cfg.novatoBonus);
    darConquista(player, CONQUISTA);
    darFicha(player, 1, "primeiros passos completos");
    mostrarTitulo(player, textos.TITULO_FINAL, { subtitulo: textos.SUBTITULO_FINAL });
    msg(player, textos.FINAL_FEITO(cfg.novatoBonus));
  }
  if (mudou) gravar(player.id);
}

/**
 * Tela dos primeiros passos.
 * @param {Player} player
 */
export async function abrirComecar(player) {
  conferir(player);
  const e = estado(player.id);
  const total = textos.MISSOES.length;
  const feitas = textos.MISSOES.filter((_, i) => e.m & (1 << i)).length;
  const proxima = situacao(player).proxima;
  const linhas = [textos.CORPO(feitas, total, barra(feitas / total, 10)), ""];
  for (const { m, i } of missoesOrdenadas()) linhas.push(e.m & (1 << i) ? textos.FEITA(m.nome) : textos.PENDENTE(m.nome));
  linhas.push("", proxima ? textos.PROXIMA(proxima.dica) : textos.TUDO_FEITO);
  await new Lista(textos.TITULO).texto(linhas.join("\n")).botao(textos.BOTAO_SPAWN, undefined, irSpawn).abrir(player);
}

registrarComando({ nome: "comecar", descricao: textos.CMD_COMECAR }, (p) => abrirComecar(p));

// Quem entra pela primeira vez vê o título dos primeiros passos depois do de boas-vindas, que só acontece depois que a conta é vinculada
// (boas_vindas.js tira a tag de chegada pendente). A primeira conferência é aos 60 ticks: a tag é posta aos 40.
world.afterEvents.playerSpawn.subscribe(({ player, initialSpawn }) => {
  if (!initialSpawn) return;
  system.runTimeout(() => {
    const espera = system.runInterval(() => {
      try {
        if (!player.isValid) return system.clearRun(espera);
        if (player.hasTag(TAG_CHEGADA_PENDENTE)) return;
        system.clearRun(espera);
        system.runTimeout(() => {
          try {
            if (!player.isValid || !ehNovato(player)) return;
            const e = estado(player.id);
            if (e.a) return;
            e.a = true;
            gravar(player.id);
            mostrarTitulo(player, textos.TITULO_CHEGADA, { subtitulo: textos.SUBTITULO_CHEGADA(player.name) });
          } catch (err) {
            registrarErro("Primeiros passos (chegada)", err);
          }
        }, ESPERA_CHEGADA);
      } catch (err) {
        system.clearRun(espera);
        registrarErro("Primeiros passos (espera)", err);
      }
    }, 20);
  }, 60);
});

// Usar o item do menu conta como abrir o menu.
world.afterEvents.itemUse.subscribe(({ itemStack, source }) => {
  if (itemStack.typeId === ITEM_MENU) abriuMenu.add(source.id);
});

// Entrar numa partida da feira conta como jogar (confere de segundo em segundo só quem ainda está nos primeiros passos).
system.runInterval(() => {
  try {
    for (const p of online()) {
      if (!emMinigame(p) || fezMarco(p.id, "feira") || !ehNovato(p)) continue;
      marcarFeito(p, "feira");
      conferir(p);
    }
  } catch (e) {
    registrarErro("Primeiros passos (feira)", e);
  }
}, 20);

// De tempos em tempos confere as missões de quem está na janela e lembra a próxima.
system.runInterval(() => {
  try {
    const agora = system.currentTick;
    for (const p of online()) {
      if (!ehNovato(p)) continue;
      conferir(p);
      const e = estado(p.id);
      if (e.fim || agora - (lembrou.get(p.id) ?? 0) < ENTRE_LEMBRETES) continue;
      lembrou.set(p.id, agora);
      const proxima = situacao(p).proxima;
      if (proxima) p.onScreenDisplay.setActionBar(textos.LEMBRETE(proxima.nome, proxima.dica));
    }
  } catch (e) {
    registrarErro("Primeiros passos", e);
  }
}, PASSO);

world.afterEvents.playerLeave.subscribe(({ playerId }) => {
  abriuMenu.delete(playerId);
  esquecerMarcos(playerId);
  lembrou.delete(playerId);
  cache.delete(playerId);
});
