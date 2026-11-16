// @ts-check
// THE HUNTER: caça assimétrica numa floresta silenciosa. Fluxo: Spawn > Arcade > máquina do Hunter > Lobby do Hunter > partida.
// Projeto e decisões: docs/hunter/DESIGN.md. Regras puras: core/hunter_regras.js. Mapas: sistemas/hunter_mapas.js. Textos: textos/hunter.js.
//
//  * Dimensão própria vulpus:hunter (registrada no startup). O lobby fica na origem; 5 florestas (2 SOLO e 3 CAÇADA) em vagas fixas.
//  * Entrada/saída pelo guarda-volumes dos minigames (admitir/liberar): o inventário é copiado, conferido e devolvido na saída.
//  * Ninguém morre de verdade: o golpe do monstro é cancelado e vira "ferida" / "capturada" (padrão dos Duelos).
//  * Nasce DESLIGADO (config.hunterLigado): o dono monta (/vulpus:hunter montar), confere e liga (/vulpus:hunter ligar).
//  * O monstro é uma pessoa (CAÇADA; vestida de "sombra") ou uma entidade com IA nativa de perseguição (SOLO e quando a pessoa-monstro sai).
import { GameMode, InputPermissionCategory, ItemLockMode, ItemStack, Player, system, world } from "@minecraft/server";
import { registrarComando } from "../core/comandos.js";
import { config, lerMundo, salvarConfig, salvarMundo } from "../core/db.js";
import { ehDono } from "../core/dono.js";
import { manterTexto } from "../core/flutuante.js";
import { Lista } from "../core/forms.js";
import { porId } from "../core/jogadores.js";
import { CACA, DIFICULDADES, HACK_QUEDA, HACK_TOTAL, etapaDoPainel, ganhoDeHack, LOBBY, PREPARO_MONSTRO, SALAS, centroDaVaga, dicaDeDirecao, DURACAO, faseDoJogo, golpeNaPresa, lanternasNecessarias, nivelDeVelocidade, naZonaDeFuga, passoDaContagem, planoDoCacador, pontoDeReposicionamento, presaEscondida, resultado, sortearMonstro, sortearPostes, sorteador, CHAO } from "../core/hunter_regras.js";
import { mostrarTitulo } from "../core/tela.js";
import { erro, msg, ok, registrarErro, som } from "../core/util.js";
import * as t from "../textos/hunter.js";
import { abrirEntrada, aprimorarCabines, consertarArvore, CABINES, construirFloresta, construirLobby, LOBBY_AREA, LOBBY_ESTRUTURA, LOBBY_ORIGEM, LOBBY_PONTOS } from "./hunter_mapas.js";
import { MAPA, VERSAO_DO_MAPA, areaDaVaga, caixaDaVaga, construirInstalacao, estruturasDaVaga, lanternaPega, lanternasMarcar, marcarProgresso, pontosDaVaga, portao } from "./hunter_mapa_ativo.js";
import { emMinigame } from "./mg_estado.js";
import { guardaDe } from "./mg_cofre.js";
import { construir as construirMinigames, hubPronto } from "./mg_motor.js";
import { admitir, esperarCarga, ganchos, liberar } from "./mg.js";
import { PincelMundo } from "./obras_pincel.js";

/** @typedef {import("@minecraft/server").Dimension} Dimension */
/** @typedef {import("@minecraft/server").Entity} Entity */
/** @typedef {import("../core/hunter_regras.js").Sala} Sala */
/**
 * @typedef {object} Jog
 * @property {string} id
 * @property {string} nome
 * @property {"presa" | "monstro"} papel
 * @property {"viva" | "ferida" | "preso" | "escapou" | "saiu"} estado
 * @property {number} feridas
 * @property {number} vidasExtras
 * @property {number} ultimoGolpe  tick do último golpe sofrido (imunidade curta)
 * @property {{ poste: number, ms: number, preso?: string } | null} canal
 * @property {number} capsula  cápsula em que está preso (-1 = nenhuma)
 * @property {number} batida  tick do próximo batimento de coração (perto do monstro)
 */
/**
 * @typedef {object} Partida
 * @property {Sala} sala
 * @property {number} vaga
 * @property {"preparo" | "jogando" | "fim"} estado
 * @property {string} dificuldade
 * @property {number} inicio  tick em que começou
 * @property {Map<string, Jog>} jog
 * @property {string} monstroId  "" = o monstro é a entidade com IA
 * @property {Entity | undefined} ia
 * @property {Entity | undefined} sombra
 * @property {number[]} ativos  postes com lanterna
 * @property {Set<number>} pegas
 * @property {number} necessarias
 * @property {boolean} portaoAberto
 * @property {boolean} tempestade
 * @property {number} capturas
 * @property {number} recFarejar  tick em que o Farejar volta
 * @property {number} recInvestida
 * @property {number} nivel
 * @property {boolean} soltou
 * @property {Map<number, number>} prog  progresso de cada computador (do computador, não da pessoa)
 * @property {Map<number, number>} ajudas  quem já aplicou o ganho neste ciclo
 * @property {{ longeDesde: number, paradoDesde: number, onde: { x: number, z: number }, avisou: number } | undefined} caca  rastreio do monstro com IA
 */
/** @typedef {{ restante: number, desde: number, antes: number, partida: Partida | undefined, prontos: Set<string>, areaAberta: boolean, vazioDesde: number, avisou: number }} EstadoSala */

export const DIM_HUNTER = "vulpus:hunter";
const CHAVE = "vulpus:hunter";
const LOBBY_VERSAO = 3;
const FLORESTA_VERSAO = VERSAO_DO_MAPA; // 2 = floresta densa com teto de copas, cápsulas de resgate e chão em manchas suaves; 101 = instalação (hunter_mapa_ativo.js)
const PROP_PREF = "vulpus:hunter:pref";
const PROP_STAT = "vulpus:hunter:stat";
const TAG_PRESA = "vulpus_presa";
const MONSTRO_ID = "vulpus:hunter_monstro";
const SOMBRA_ID = "vulpus:hunter_sombra";
const TICKS_CANAL = 60; // 3 s para pegar uma lanterna
const ALCANCE_POSTE = 2.7;
const RECARGA_FAREJAR = 40 * 20;
const RECARGA_INVESTIDA = 25 * 20;
const IMUNE_APOS_GOLPE = 40; // 2 s
const VOLTA_AO_LOBBY = 8 * 20;

// ---------------------------------------------------------------- registro da dimensão (só no startup)
let registrada = false;
let erroRegistro = "";
system.beforeEvents.startup.subscribe(({ dimensionRegistry }) => {
  if (!dimensionRegistry) return;
  try {
    dimensionRegistry.registerCustomDimension(DIM_HUNTER);
    registrada = true;
  } catch (e) {
    erroRegistro = String(e);
  }
});

/** @returns {Dimension | undefined} */
function dimHunter() {
  try {
    return world.getDimension(DIM_HUNTER);
  } catch {
    return undefined;
  }
}

// ---------------------------------------------------------------- dados
/** @returns {{ lobby: boolean, vagas: number[] }} */
function dados() {
  const d = lerMundo(CHAVE, undefined);
  // lobbyV 3 = o lobby da estrutura do Pavilhão da Floresta Silenciosa com as cabines viradas para o centro; versões antigas precisam ser refeitas
  return d && typeof d === "object" ? { lobby: d.lobbyV === LOBBY_VERSAO, vagas: d.florV === FLORESTA_VERSAO && Array.isArray(d.vagas) ? d.vagas : [] } : { lobby: false, vagas: [] };
}
/** Mantém o lobby carregado (o jogo só carrega uma dimensão própria quando há alguém ou uma área carregada nela). */
function abrirAreaLobby() {
  const dim = dimHunter();
  if (!dim) return;
  try {
    dim.runCommand(`tickingarea add ${LOBBY_AREA.from.x} ${CHAO} ${LOBBY_AREA.from.z} ${LOBBY_AREA.to.x} ${CHAO} ${LOBBY_AREA.to.z} vulpus_hunter_lobby`);
  } catch (e) {
    // "já existe" é normal; qualquer outra coisa (limite de áreas carregadas, por exemplo) vai para o log
    if (!/exist|already|j[aá] /i.test(String(e))) registrarErro("Hunter: área do lobby", e);
  }
}
world.afterEvents.worldLoad.subscribe(() => system.runTimeout(() => {
  if (config().hunterLigado && montado()) abrirAreaLobby();
}, 100));

/** O Hunter está aberto ao público? (ligado e com o lobby e as 5 florestas montados) */
export const hunterAberto = () => !!config().hunterLigado && montado();
const montado = () => {
  const d = dados();
  return d.lobby && SALAS.every((s) => d.vagas.includes(s.vaga));
};

/** @param {Player} p */
function pref(p) {
  try {
    const v = JSON.parse(String(p.getDynamicProperty(PROP_PREF) ?? "{}"));
    return { dif: v.dif in DIFICULDADES ? v.dif : "normal", quer: !!v.quer };
  } catch {
    return { dif: "normal", quer: false };
  }
}
/** @param {Player} p @param {{ dif: string, quer: boolean }} v */
const gravarPref = (p, v) => p.setDynamicProperty(PROP_PREF, JSON.stringify(v));

/** @param {Player} p */
function stats(p) {
  try {
    const v = JSON.parse(String(p.getDynamicProperty(PROP_STAT) ?? "{}"));
    return { j: v.j | 0, e: v.e | 0, c: v.c | 0, m: v.m | 0, u: v.u ?? 99 };
  } catch {
    return { j: 0, e: 0, c: 0, m: 0, u: 99 };
  }
}
/** @param {Player} p @param {(s: ReturnType<typeof stats>) => void} f */
function editarStats(p, f) {
  const s = stats(p);
  f(s);
  p.setDynamicProperty(PROP_STAT, JSON.stringify(s));
}

// ---------------------------------------------------------------- estado em memória
/** @type {Map<string, EstadoSala>} */
const salas = new Map(SALAS.map((s) => [s.id, { restante: -1, desde: 0, antes: 0, partida: undefined, prontos: new Set(), areaAberta: false, vazioDesde: 0, avisou: -9999 }]));
/** quem está no Hunter (lobby ou partida): id → sala (ou "" no lobby) @type {Map<string, string>} */
const noHunter = new Map();
/** @type {Map<string, string>} jogador → partida em que está (id da sala) */
const emPartida = new Map();

/** @param {string} id */
const jog = (id) => porId(id);
/** @param {string} id */
const salaDef = (id) => /** @type {Sala} */ (SALAS.find((s) => s.id === id));

/** @param {Player} p @param {boolean} livre */
function andar(p, livre) {
  try {
    p.inputPermissions.setPermissionCategory(InputPermissionCategory.Movement, livre);
  } catch {
    // saindo
  }
}
/** @param {Player} p @param {string} id @param {number} [tom] */
function tocar(p, id, tom = 1) {
  try {
    p.playSound(id, { volume: 0.8, pitch: tom });
  } catch {
    // saindo
  }
}
/** @param {Player} p */
function limparEfeitos(p) {
  try {
    for (const e of p.getEffects?.() ?? []) p.removeEffect(e.typeId);
  } catch {
    // saindo
  }
}
/** @param {Player} p */
function aventura(p) {
  try {
    p.setGameMode(GameMode.Adventure);
    p.getComponent("minecraft:health")?.resetToMaxValue();
    limparEfeitos(p);
    p.addEffect("saturation", 20 * 600, { amplifier: 0, showParticles: false });
  } catch (e) {
    registrarErro("Hunter: modo aventura", e);
  }
}

// ---------------------------------------------------------------- entrada e lobby
/**
 * Chamado pela máquina do Arcade. Admite pelo guarda-volumes e leva ao lobby.
 * @param {Player} player
 */
export function entrarNoHunter(player) {
  if (!config().hunterLigado) return void msg(player, t.DESLIGADO);
  if (!montado() || !dimHunter()) {
    msg(player, t.NAO_MONTADO);
    // o dono não pode ficar adivinhando: a troca de mapa marca as arenas como "a refazer" e é um comando só para resolver
    if (ehDono(player)) msg(player, `§7(dono) mapa §f${MAPA}§7: rode §e/vulpus:hunter atualizar§7 para refazer as arenas, ou §e/vulpus:fix§7 se algo mais estiver faltando.`);
    return;
  }
  if (noHunter.has(player.id)) return;
  abrirAreaLobby();
  if (emMinigame(player) || guardaDe(player.id)) return void erro(player, t.OCUPADO);
  noHunter.set(player.id, "");
  admitir(player, (certo, motivo) => {
    if (!certo) {
      noHunter.delete(player.id);
      if (player.isValid) erro(player, motivo ?? t.FALHA_ENTRADA);
      return;
    }
    irAoLobby(player, true);
  });
}

/** Leva a pessoa ao lobby (depois de esperar a área carregar). @param {Player} p @param {boolean} primeira */
function irAoLobby(p, primeira) {
  const dim = dimHunter();
  if (!dim) return void sair(p);
  const c = LOBBY_PONTOS.chegada;
  esperarCarga(dim, [c], 40, (carregou) => {
    if (!p.isValid) return;
    // se a área não abriu a tempo, teleporta mesmo assim: o próprio teleporte carrega o lobby (o Arcade faz assim)
    if (!carregou) registrarErro("Hunter: lobby ainda não carregado, entrando mesmo assim", new Error("sem área carregada"));
    try {
      noHunter.set(p.id, "");
      p.teleport(c, { dimension: dim, rotation: { x: 8, y: 0 } });
      aventura(p);
      andar(p, true);
      mostrarTitulo(p, t.TITULO_LOBBY, { subtitulo: t.SUB_LOBBY, entrada: 10, fica: 50, saida: 15 });
      if (primeira) {
        msg(p, t.BOAS_VINDAS);
        msg(p, t.DICA_MENU);
      }
    } catch (e) {
      registrarErro("Hunter: ir ao lobby", e);
      sair(p);
    }
  });
}

/** Sai do Hunter de vez (devolve o inventário e volta ao Arcade). @param {Player} p */
export function sair(p) {
  const sala = noHunter.get(p.id);
  noHunter.delete(p.id);
  if (sala !== undefined && sala !== "") tirarDaPartida(p, sala);
  for (const e of salas.values()) e.prontos.delete(p.id);
  emPartida.delete(p.id);
  try {
    p.removeTag(TAG_PRESA);
    andar(p, true);
  } catch {
    // saindo
  }
  liberar(p, () => {
    if (p.isValid) {
      limparEfeitos(p);
      andar(p, true);
    }
  });
}

// ---------------------------------------------------------------- loop do lobby: cabines (pad 3x3) e porta de saída
/** @param {{ x: number, y: number, z: number }} l */
function cabineEm(l) {
  return CABINES.find((c) => l.x >= c.x - 1 && l.x < c.x + 2 && l.z >= c.z - 1 && l.z < c.z + 2 && l.y >= CHAO && l.y < CHAO + 3);
}

system.runInterval(() => {
  try {
    const dim = dimHunter();
    if (!dim) return;
    for (const e of salas.values()) {
      e.antes = e.prontos.size;
      if (!e.partida) e.prontos.clear();
    }
    for (const [id, sala] of noHunter) {
      if (sala !== "") continue; // em partida
      const p = jog(id);
      if (!p || !p.isValid) continue;
      if (p.dimension.id !== DIM_HUNTER) continue;
      const l = p.location;
      // porta de saída: volta ao Arcade
      if (l.x >= LOBBY_PONTOS.saida.x1 && l.x <= LOBBY_PONTOS.saida.x2 + 1 && l.z >= LOBBY_PONTOS.saida.z1 && l.z <= LOBBY_PONTOS.saida.z2 + 1 && l.y >= CHAO && l.y < CHAO + 4) {
        sair(p);
        continue;
      }
      if (l.y < CHAO - 6) {
        p.teleport(LOBBY_PONTOS.chegada, { dimension: dim });
        continue;
      }
      const c = cabineEm(l);
      if (!c) continue;
      const e = salas.get(c.sala);
      if (!e || e.partida || !abertaPara(c.sala)) {
        p.onScreenDisplay.setActionBar(t.SALA_CHEIA);
        continue;
      }
      if (e.prontos.size >= salaDef(c.sala).max && !e.prontos.has(id)) {
        p.onScreenDisplay.setActionBar(t.SALA_CHEIA);
        continue;
      }
      if (!e.prontos.has(id)) {
        p.onScreenDisplay.setActionBar(t.NA_CABINE(salaDef(c.sala).nome));
        // quem entra numa caçada vazia avisa o lobby: ninguém precisa ficar sozinho esperando (e ninguém é tirado do lobby por falta de gente)
        const def = salaDef(c.sala);
        if (def.modo === "multi" && e.prontos.size + 1 < def.min && system.currentTick - e.avisou > 20 * 25) {
          e.avisou = system.currentTick;
          for (const [oid, os] of noHunter) {
            const q = oid !== id && os === "" ? jog(oid) : undefined;
            if (q?.isValid) msg(q, t.CHAMADA(p.name, def.nome, e.prontos.size + 1, def.min));
          }
        }
      }
      e.prontos.add(id);
    }
  } catch (e) {
    registrarErro("Hunter: lobby", e);
  }
}, 10);

/** A sala está aberta (arena montada)? @param {string} id */
const abertaPara = (id) => dados().vagas.includes(salaDef(id).vaga);

// ---------------------------------------------------------------- contagem das salas (1 s) e textos das cabines
system.runInterval(() => {
  try {
    const dim = dimHunter();
    if (!dim) return;
    for (const s of SALAS) {
      const e = /** @type {EstadoSala} */ (salas.get(s.id));
      const cab = /** @type {typeof CABINES[number]} */ (CABINES.find((c) => c.sala === s.id));
      const ponto = { x: cab.x + 0.5, y: CHAO + 4.2, z: cab.z + 0.5, d: DIM_HUNTER };
      if (e.partida) {
        const seg = Math.floor((system.currentTick - e.partida.inicio) / 20);
        manterTexto(`vulpus_hunter_cab_${s.id}`, ponto, t.CAB_PARTIDA(s.nome, s.modo, seg), 32);
        continue;
      }
      if (!abertaPara(s.id)) {
        manterTexto(`vulpus_hunter_cab_${s.id}`, ponto, t.CAB_FECHADA(s.nome, s.modo), 32);
        continue;
      }
      const n = e.prontos.size;
      if (n > 0 && !e.areaAberta) {
        e.areaAberta = true;
        abrirAreaComando(dim, `vulpus_hunter_${s.vaga}`, s.vaga);
      }
      if (n > 0) e.vazioDesde = 0;
      else if (e.areaAberta) {
        if (e.vazioDesde === 0) e.vazioDesde = system.currentTick;
        else if (system.currentTick - e.vazioDesde > 20 * 60) {
          e.areaAberta = false;
          soltarArea(`vulpus_hunter_${s.vaga}`);
        }
      }
      const novo = passoDaContagem(s, { restante: e.restante, desde: e.desde }, n, e.antes);
      e.restante = novo.restante;
      e.desde = novo.desde;
      let texto;
      if (novo.restante < 0) texto = n === 0 ? t.CAB_LIVRE(s.nome, s.modo, s.min, s.max) : t.CAB_ESPERA(s.nome, s.modo, n, s.min, s.max);
      else texto = t.CAB_CONTAGEM(s.nome, s.modo, n, s.max, Math.max(0, novo.restante));
      manterTexto(`vulpus_hunter_cab_${s.id}`, ponto, texto, 32);
      for (const id of e.prontos) {
        const p = jog(id);
        if (p && novo.restante > 0 && novo.restante <= 5) tocar(p, "random.click", 1 + (5 - novo.restante) * 0.1);
      }
      if (novo.iniciar && n >= s.min) iniciarPartida(s, [...e.prontos]);
    }
  } catch (e) {
    registrarErro("Hunter: contagem", e);
  }
}, 20);

// ---------------------------------------------------------------- começo da partida
/**
 * @param {Sala} s @param {string[]} ids
 */
function iniciarPartida(s, ids) {
  const e = /** @type {EstadoSala} */ (salas.get(s.id));
  if (e.partida) return;
  const dim = dimHunter();
  if (!dim) return;
  const jogadores = ids.map((id) => jog(id)).filter((p) => !!p && p.isValid);
  if (jogadores.length < s.min) {
    e.restante = -1;
    e.desde = 0;
    return;
  }
  const rng = sorteador(Date.now() & 0x7fffffff);
  /** @type {Partida} */
  const partida = {
    sala: s, vaga: s.vaga, estado: "preparo", dificuldade: "normal", inicio: system.currentTick, jog: new Map(), monstroId: "", ia: undefined, sombra: undefined,
    ativos: [], pegas: new Set(), necessarias: 0, portaoAberto: false, tempestade: false, capturas: 0, recFarejar: 0, recInvestida: 0, nivel: 0, soltou: false, caca: undefined, prog: new Map(), ajudas: new Map(),
  };
  if (s.modo === "multi") {
    const cands = jogadores.map((p) => ({ id: p.id, desdeUltimo: stats(p).u, quer: pref(p).quer }));
    partida.monstroId = sortearMonstro(cands, rng);
  } else {
    partida.dificuldade = pref(/** @type {Player} */ (jogadores[0])).dif;
  }
  for (const p of jogadores) {
    const monstro = p.id === partida.monstroId;
    partida.jog.set(p.id, {
      id: p.id, nome: p.name, papel: monstro ? "monstro" : "presa", estado: "viva", feridas: 0,
      vidasExtras: s.modo === "solo" ? DIFICULDADES[/** @type {keyof typeof DIFICULDADES} */ (partida.dificuldade)].vidasExtras : 0, ultimoGolpe: -9999, canal: null, capsula: -1, batida: 0,
    });
    noHunter.set(p.id, s.id);
    emPartida.set(p.id, s.id);
  }
  const presas = [...partida.jog.values()].filter((j) => j.papel === "presa").length;
  partida.necessarias = lanternasNecessarias(s.modo, presas);
  partida.ativos = sortearPostes(partida.necessarias, pontosDaVaga(s.vaga).postes.length, rng);
  e.partida = partida;
  e.prontos.clear();
  e.restante = -1;
  e.desde = 0;
  e.areaAberta = true;
  abrirAreaComando(dim, `vulpus_hunter_${s.vaga}`, s.vaga); // (se já está aberta pela contagem, o comando só falha e segue)
  const pts = pontosDaVaga(s.vaga);
  esperarCarga(dim, [pts.centro, pts.monstro, ...pts.nascimentos], 100, (carregou) => {
    if (!carregou) registrarErro("Hunter: floresta ainda não carregada, começando mesmo assim", new Error("sem área carregada"));
    const preparar = (/** @type {number} */ tentativa) => {
      try {
        const pincel = new PincelMundo(dim);
        lanternasMarcar(pincel, s.vaga, partida.ativos);
        portao(pincel, s.vaga, false);
        if (pincel.falhas > 0 && tentativa < 6) system.runTimeout(() => preparar(tentativa + 1), 20); // os blocos só entram com o chão carregado: tenta de novo
      } catch (err) {
        registrarErro("Hunter: preparar floresta", err);
      }
    };
    preparar(0);
    let i = 0;
    for (const j of partida.jog.values()) {
      const p = jog(j.id);
      if (!p || !p.isValid) {
        j.estado = "saiu";
        continue;
      }
      try {
        aventura(p);
        if (j.papel === "monstro") {
          p.teleport({ x: pts.monstro.x + 0.5, y: pts.monstro.y + 1, z: pts.monstro.z + 0.5 }, { dimension: dim, rotation: { x: 0, y: 0 } });
          andar(p, false);
          p.addEffect("blindness", PREPARO_MONSTRO * 20, { amplifier: 0, showParticles: false });
          msg(p, t.PAPEL_MONSTRO);
          mostrarTitulo(p, t.TITULO_COMECO, { subtitulo: t.SUB_MONSTRO, entrada: 5, fica: 50, saida: 10 });
        } else {
          const q = pts.nascimentos[i++ % pts.nascimentos.length];
          p.teleport({ x: q.x + 0.5, y: q.y + 1, z: q.z + 0.5 }, { dimension: dim, rotation: { x: 0, y: 0 } });
          p.addTag(TAG_PRESA);
          msg(p, s.modo === "solo" ? t.PAPEL_SOLO.replace("{n}", String(partida.necessarias)) : t.PAPEL_PRESA);
          mostrarTitulo(p, t.TITULO_COMECO, { subtitulo: t.SUB_PRESA, entrada: 5, fica: 50, saida: 10 });
        }
        aplicarNevoa(p);
      } catch (err) {
        registrarErro("Hunter: entrar na floresta", err);
      }
    }
    partida.inicio = system.currentTick;
  });
}

/** Neblina da floresta (mesmo recurso do Arcade/Skybound). @param {Player} p */
function aplicarNevoa(p) {
  try {
    p.runCommand('fog @s push vulpus:nevoa_hunter "vulpus_hunter"');
  } catch {
    // sem a definição de neblina: segue sem
  }
}
/** @param {Player} p */
function tirarNevoa(p) {
  try {
    p.runCommand('fog @s remove "vulpus_hunter"');
  } catch {
    // sem neblina
  }
}

/** Abre a área carregada da floresta por comando (o createTickingArea do script pendura em certas dimensões próprias). @param {Dimension} dim @param {string} nome @param {number} vaga */
function abrirAreaComando(dim, nome, vaga) {
  try {
    const a = areaDaVaga(vaga);
    dim.runCommand(`tickingarea add ${a.from.x} ${CHAO} ${a.from.z} ${a.to.x} ${CHAO} ${a.to.z} ${nome}`);
  } catch (e) {
    registrarErro("Hunter: área carregada", e);
  }
}
/** @param {string} nome */
function soltarArea(nome) {
  try {
    dimHunter()?.runCommand(`tickingarea remove ${nome}`);
  } catch {
    // já solta
  }
}

// ---------------------------------------------------------------- ciclo da partida (4x por segundo)
/** @param {Partida} p */
const segundos = (p) => Math.floor((system.currentTick - p.inicio) / 20);
/** @param {Partida} partida */
const presasVivas = (partida) => [...partida.jog.values()].filter((j) => j.papel === "presa" && (j.estado === "viva" || j.estado === "ferida"));
/** @param {Partida} partida @returns {Entity | Player | undefined} */
function monstroDe(partida) {
  if (partida.monstroId) {
    const m = partida.jog.get(partida.monstroId);
    const p = m && m.estado !== "saiu" ? jog(partida.monstroId) : undefined;
    if (p?.isValid) return p;
  }
  return partida.ia?.isValid ? partida.ia : undefined;
}

system.runInterval(() => {
  for (const e of salas.values()) {
    const partida = e.partida;
    if (!partida || partida.estado === "fim") continue;
    try {
      cicloPartida(partida);
    } catch (err) {
      registrarErro("Hunter: partida", err);
    }
  }
}, 5);

/** @param {Partida} partida */
function cicloPartida(partida) {
  const dim = dimHunter();
  if (!dim) return;
  const s = partida.sala;
  const agora = system.currentTick;
  const seg = segundos(partida);
  const fase = faseDoJogo(s.modo, seg);
  const pts = pontosDaVaga(s.vaga);
  const caixa = caixaDaVaga(s.vaga);
  // 1) quem saiu do jogo ou do mundo
  for (const j of partida.jog.values()) {
    if (j.estado === "saiu") continue;
    const p = jog(j.id);
    if (!p || !p.isValid) tirarDaPartidaPorId(partida, j.id);
  }
  // 2) o monstro acorda (depois do preparo)
  if (partida.estado === "preparo" && fase !== "preparo") {
    partida.estado = "jogando";
    soltarMonstro(partida, dim, pts);
  }
  // 3) fora da arena / caiu: volta ao ponto de nascimento
  for (const j of partida.jog.values()) {
    if (j.estado === "preso" || j.estado === "escapou" || j.estado === "saiu") continue;
    const p = jog(j.id);
    if (!p) continue;
    const l = p.location;
    if (l.x < caixa.x1 || l.x > caixa.x2 || l.z < caixa.z1 || l.z > caixa.z2 || l.y < CHAO - 6 || l.y > CHAO + 40) {
      const q = j.papel === "monstro" ? pts.monstro : pts.nascimentos[0];
      p.teleport({ x: q.x + 0.5, y: q.y + 1, z: q.z + 0.5 }, { dimension: dim });
    }
  }
  // 4) tempestade
  if (fase === "tempestade" && !partida.tempestade) {
    partida.tempestade = true;
    for (const j of partida.jog.values()) {
      const p = jog(j.id);
      if (p && j.estado !== "saiu") {
        msg(p, t.TEMPESTADE);
        tocar(p, "ambient.weather.thunder", 0.8);
      }
    }
    if (!partida.portaoAberto) abrirPortao(partida, dim);
  }
  // 5) nível de velocidade do monstro
  const base = s.modo === "solo" ? DIFICULDADES[/** @type {keyof typeof DIFICULDADES} */ (partida.dificuldade)].base : 1;
  const nivel = nivelDeVelocidade({ base, lanternas: partida.pegas.size, capturas: partida.capturas, fase });
  if (nivel !== partida.nivel) {
    partida.nivel = nivel;
    aplicarVelocidade(partida);
  }
  // 6) lanternas (canal de 3 s), fuga e HUD
  if (partida.estado === "jogando") {
    partida.ajudas.clear();
    for (const j of partida.jog.values()) if (j.papel === "presa" && (j.estado === "viva" || j.estado === "ferida")) cuidarDaPresa(partida, j, dim, pts, agora);
    // computador sem ninguém volta devagar (sair não apaga o que já foi feito, mas também não dá para largar e esquecer)
    for (const [i, v] of [...partida.prog]) {
      if (partida.ajudas.has(i)) continue;
      const novo = v - HACK_QUEDA;
      const etapa = etapaDoPainel(Math.max(0, novo), HACK_TOTAL);
      if (etapa !== etapaDoPainel(v, HACK_TOTAL)) pintarPainel(partida, dim, i, etapa);
      if (novo <= 0) partida.prog.delete(i);
      else partida.prog.set(i, novo);
    }
  }
  const hudAgora = agora % 20 < 5;
  if (hudAgora) hud(partida, seg, fase);
  ambiente(partida, agora);
  // 7) a sombra segue o monstro-pessoa; a IA mostra a animação certa e caça de verdade
  atualizarMonstro(partida);
  if (partida.estado === "jogando" && agora % 20 < 5) cacarComIA(partida, dim, pts, agora);
  // 8) fim?
  const jogadores = [...partida.jog.values()].filter((j) => j.papel === "presa");
  const escaparam = jogadores.filter((j) => j.estado === "escapou").length;
  const capturados = jogadores.filter((j) => j.estado === "preso" || j.estado === "saiu").length;
  const fim = resultado({ presas: jogadores.length, escaparam, capturados, tempoAcabou: fase === "fim" });
  if (fim) encerrar(partida, fim, escaparam, capturados);
}

/** @param {Partida} partida @param {Dimension} dim */
function abrirPortao(partida, dim) {
  partida.portaoAberto = true;
  try {
    portao(new PincelMundo(dim), partida.vaga, true);
  } catch (e) {
    registrarErro("Hunter: abrir portão", e);
  }
  for (const j of partida.jog.values()) {
    const p = jog(j.id);
    if (!p || j.estado === "saiu") continue;
    tocar(p, "random.anvil_land", 0.6);
    if (j.papel === "monstro") p.onScreenDisplay.setActionBar(t.PORTAO_ABRIU_MONSTRO);
    else msg(p, t.PORTAO_ABRIU);
    if (j.papel === "presa") mostrarTitulo(p, "§a§lPORTÃO ABERTO", { subtitulo: "§7Corra para o centro!", entrada: 3, fica: 40, saida: 10 });
  }
}

/** Trata uma presa viva: pegar lanterna e escapar. @param {Partida} partida @param {Jog} j @param {Dimension} dim @param {ReturnType<typeof pontosDaVaga>} pts @param {number} agora */
function cuidarDaPresa(partida, j, dim, pts, agora) {
  const p = jog(j.id);
  if (!p || !p.isValid) return;
  const l = p.location;
  // resgate: parada perto de uma cápsula com alguém preso, por 3 s
  /** @type {Jog | undefined} */
  let preso;
  for (const o of partida.jog.values()) {
    if (o.estado !== "preso" || o.capsula < 0) continue;
    const c = pts.capsulas[o.capsula];
    if (Math.hypot(l.x - (c.x + 0.5), l.z - (c.z + 0.5)) <= 3.4 && Math.abs(l.y - c.y) <= 3) preso = o;
  }
  if (preso) {
    if (!j.canal || j.canal.preso !== preso.id) j.canal = { poste: -1, ms: 0, preso: preso.id };
    j.canal.ms += 5;
    p.onScreenDisplay.setActionBar(t.RESGATE(Math.min(100, Math.round((j.canal.ms / TICKS_CANAL) * 100)), preso.nome));
    if (j.canal.ms >= TICKS_CANAL) {
      j.canal = null;
      resgatar(partida, preso, p, dim);
    }
    return;
  }
  if (j.canal?.preso) j.canal = null;
  // fuga: dentro da câmara com o portão aberto
  if (partida.portaoAberto && naZonaDeFuga(pts, l)) {
    escapar(partida, j, p);
    return;
  }
  // computador: parada em cima de um painel ativo. O progresso é DO COMPUTADOR (não da pessoa): várias presas no mesmo
  // painel aceleram, e quem sai não perde tudo (o painel só volta devagar). É o que torna cooperar melhor que correr sozinho.
  if (partida.portaoAberto) return;
  let alvo = -1;
  for (const i of partida.ativos) {
    if (partida.pegas.has(i)) continue;
    const q = pts.postes[i];
    if (Math.hypot(l.x - (q.x + 0.5), l.z - (q.z + 0.5)) <= ALCANCE_POSTE && Math.abs(l.y - (q.y + 1)) <= 3) alvo = i;
  }
  if (alvo < 0) {
    j.canal = null;
    return;
  }
  const equipe = contarNoPainel(partida, pts, alvo);
  p.onScreenDisplay.setActionBar(t.CANAL(Math.round(((partida.prog.get(alvo) ?? 0) / HACK_TOTAL) * 100), equipe));
  if (partida.ajudas.has(alvo)) return; // outra presa já aplicou o ganho deste ciclo neste mesmo painel
  partida.ajudas.set(alvo, equipe);
  const antes = partida.prog.get(alvo) ?? 0;
  const feito = Math.min(HACK_TOTAL, antes + ganhoDeHack(equipe));
  partida.prog.set(alvo, feito);
  const etapa = etapaDoPainel(feito, HACK_TOTAL);
  if (etapa !== etapaDoPainel(antes, HACK_TOTAL)) pintarPainel(partida, dim, alvo, etapa);
  if (agora % 20 < 5) {
    const mon = partida.monstroId ? jog(partida.monstroId) : undefined;
    if (mon?.isValid) mon.onScreenDisplay.setActionBar(t.PING(dicaDeDirecao(mon.location, pts.postes[alvo]).direcao));
  }
  if (agora % 10 < 5) {
    try {
      const q = pts.postes[alvo];
      dim.spawnParticle("minecraft:endrod", { x: q.x + 0.5, y: q.y + 1.9, z: q.z + 0.5 });
    } catch {
      // longe demais para a partícula
    }
  }
  if (feito < HACK_TOTAL) return;
  j.canal = null;
  partida.pegas.add(alvo);
  partida.prog.delete(alvo);
  try {
    lanternaPega(new PincelMundo(dim), partida.vaga, alvo);
  } catch (e) {
    registrarErro("Hunter: computador pronto", e);
  }
  const mostrar = partida.pegas.size;
  const ultimo = mostrar >= partida.necessarias;
  for (const o of partida.jog.values()) {
    const q = jog(o.id);
    if (!q || o.estado === "saiu") continue;
    if (o.papel === "presa") msg(q, t.LANTERNA_PEGA(mostrar, partida.necessarias));
    tocar(q, ultimo ? "beacon.power_select" : "beacon.activate", 1.2);
    if (o.papel === "monstro") q.onScreenDisplay.setActionBar(t.AVISO_LANTERNA_MONSTRO(dicaDeDirecao(q.location, pts.postes[alvo]).direcao));
  }
  if (ultimo) abrirPortao(partida, dim);
}

/** Quantas presas vivas estão em cima do computador `i` agora. @param {Partida} partida @param {ReturnType<typeof pontosDaVaga>} pts @param {number} i */
function contarNoPainel(partida, pts, i) {
  const q = pts.postes[i];
  let n = 0;
  for (const o of presasVivas(partida)) {
    const r = jog(o.id);
    if (!r?.isValid) continue;
    if (Math.hypot(r.location.x - (q.x + 0.5), r.location.z - (q.z + 0.5)) <= ALCANCE_POSTE && Math.abs(r.location.y - (q.y + 1)) <= 3) n++;
  }
  return n;
}

/** Pinta o painel do computador `i` conforme a etapa (0 a 3): dá para ver de longe quem está quase pronto. @param {Partida} partida @param {Dimension} dim @param {number} i @param {number} etapa */
function pintarPainel(partida, dim, i, etapa) {
  try {
    marcarProgresso(new PincelMundo(dim), partida.vaga, i, etapa);
  } catch (e) {
    registrarErro("Hunter: painel", e);
  }
}

/** @param {Partida} partida @param {Jog} j @param {Player} p */
function escapar(partida, j, p) {
  j.estado = "escapou";
  p.removeTag(TAG_PRESA);
  editarStats(p, (s) => {
    s.e++;
  });
  mostrarTitulo(p, t.ESCAPOU, { subtitulo: "§7Assista os outros", entrada: 3, fica: 50, saida: 10 });
  tocar(p, "random.totem", 1);
  virarEspectador(partida, p);
  for (const o of partida.jog.values()) {
    const q = jog(o.id);
    if (q && o.id !== j.id && o.estado !== "saiu") msg(q, t.ESCAPOU_AVISO(j.nome));
  }
}

/** A pessoa capturada/escapada assiste: modo espectador no alto da arena. @param {Partida} partida @param {Player} p */
function virarEspectador(partida, p) {
  try {
    const cam = pontosDaVaga(partida.vaga).camarote;
    p.setGameMode(/** @type {any} */ (GameMode).Spectator ?? "Spectator");
    p.teleport(cam, { dimension: /** @type {Dimension} */ (dimHunter()) });
    limparEfeitos(p);
  } catch (e) {
    registrarErro("Hunter: espectador", e);
  }
}

/** HUD (barra de ação) de cada um. @param {Partida} partida @param {number} seg @param {string} fase */
function hud(partida, seg, fase) {
  const restante = DURACAO[partida.sala.modo] - seg;
  const vivas = presasVivas(partida).length;
  const totalPresas = [...partida.jog.values()].filter((j) => j.papel === "presa").length;
  for (const j of partida.jog.values()) {
    const p = jog(j.id);
    if (!p || !p.isValid || j.estado === "saiu") continue;
    if (partida.estado === "preparo") {
      const falta = Math.max(0, PREPARO_MONSTRO - seg);
      p.onScreenDisplay.setActionBar(j.papel === "monstro" ? t.HUD_PREPARO_MONSTRO(falta) : t.HUD_PREPARO(falta));
    } else if (j.papel === "monstro") p.onScreenDisplay.setActionBar(t.HUD_MONSTRO(vivas, totalPresas, restante, fase));
    else if (j.estado === "preso") p.onScreenDisplay.setActionBar(t.HUD_PRESO);
    else if (!j.canal) p.onScreenDisplay.setActionBar(t.HUD_PRESA(partida.pegas.size, partida.necessarias, restante, fase, j.estado, [...partida.jog.values()].filter((o) => o.estado === "preso").length));
  }
}

// ---------------------------------------------------------------- o monstro
/** @param {Partida} partida @param {Dimension} dim @param {ReturnType<typeof pontosDaVaga>} pts */
function soltarMonstro(partida, dim, pts) {
  partida.soltou = true;
  for (const j of partida.jog.values()) {
    const p = jog(j.id);
    if (!p || j.estado === "saiu") continue;
    tocar(p, "mob.wither.spawn", 0.5);
    if (j.papel === "monstro") {
      andar(p, true);
      p.removeEffect("blindness");
      daPoderes(p);
      aplicarVelocidade(partida);
      p.addEffect("invisibility", 20 * 600, { amplifier: 0, showParticles: false });
      criarSombra(partida, p);
    } else mostrarTitulo(p, t.SOLTO, { entrada: 3, fica: 35, saida: 8 });
  }
  if (!partida.monstroId) criarIA(partida, dim, pts.monstro);
}

/** Os dois itens de poder do monstro-pessoa (presos ao slot). @param {Player} p */
function daPoderes(p) {
  try {
    const inv = p.getComponent("minecraft:inventory")?.container;
    if (!inv) return;
    for (const [slot, id, nome] of /** @type {const} */ ([[0, "minecraft:compass", t.ITEM_FAREJAR], [1, "minecraft:feather", t.ITEM_INVESTIDA]])) {
      const item = new ItemStack(id, 1);
      item.nameTag = nome;
      item.lockMode = ItemLockMode.slot;
      inv.setItem(slot, item);
    }
  } catch (e) {
    registrarErro("Hunter: poderes", e);
  }
}

/** @param {Partida} partida @param {Dimension} dim @param {{ x: number, y: number, z: number }} q */
function criarIA(partida, dim, q) {
  try {
    const e = dim.spawnEntity(MONSTRO_ID, { x: q.x + 0.5, y: q.y + 1, z: q.z + 0.5 });
    partida.ia = e;
    aplicarVelocidade(partida);
  } catch (err) {
    registrarErro("Hunter: criar o monstro", err);
  }
}

/** @param {Partida} partida @param {Player} p */
function criarSombra(partida, p) {
  try {
    const e = p.dimension.spawnEntity(SOMBRA_ID, p.location);
    partida.sombra = e;
  } catch (err) {
    registrarErro("Hunter: criar a sombra", err);
  }
}

/** @param {Partida} partida */
function aplicarVelocidade(partida) {
  try {
    if (partida.ia?.isValid) partida.ia.triggerEvent(`vulpus:vel_${partida.nivel}`);
    const m = partida.monstroId ? jog(partida.monstroId) : undefined;
    if (m?.isValid && partida.soltou) {
      m.removeEffect("speed");
      m.addEffect("speed", 20 * 600, { amplifier: Math.min(2, partida.nivel), showParticles: false });
    }
  } catch (e) {
    registrarErro("Hunter: velocidade", e);
  }
}

/**
 * A caçada do monstro com IA (1x por segundo). Faz três coisas:
 *  1. FARO: só quem está dentro do faro e não escondida leva a marca que a IA persegue (agachar longe = sumir do radar).
 *  2. REPOSICIONAMENTO: se ninguém fica perto por muito tempo, ou se ele empacou na geometria, o jogo o traz de volta
 *     para um computador a 15-28 blocos da presa, com um som alto (ninguém é pego de surpresa sem aviso).
 *  3. Avisa a presa quando ela ganha ou perde o rastro (é assim que se aprende a mecânica, sem tutorial).
 * @param {Partida} partida @param {Dimension} dim @param {ReturnType<typeof pontosDaVaga>} pts @param {number} agora
 */
function cacarComIA(partida, dim, pts, agora) {
  const ia = partida.ia;
  if (partida.monstroId || !ia?.isValid) return;
  try {
    const vivas = presasVivas(partida).map((j) => ({ j, p: jog(j.id) })).filter((o) => !!o.p && o.p.isValid);
    if (!vivas.length) return;
    const lugar = ia.location;
    let maisPerto = Number.POSITIVE_INFINITY;
    /** @type {Player | undefined} */
    let presaPerto;
    for (const { j, p } of vivas) {
      const q = /** @type {Player} */ (p);
      const d = Math.hypot(q.location.x - lugar.x, q.location.z - lugar.z);
      if (d < maisPerto) {
        maisPerto = d;
        presaPerto = q;
      }
      const escondida = presaEscondida({ dist: d, agachada: q.isSneaking, correndo: q.isSprinting });
      const tinha = q.hasTag(TAG_PRESA);
      if (escondida && tinha) {
        q.removeTag(TAG_PRESA);
        tocar(q, "mob.wolf.whine", 0.6);
        q.onScreenDisplay.setActionBar(t.FARO_PERDEU);
      } else if (!escondida && !tinha) {
        q.addTag(TAG_PRESA);
        if (d <= CACA.faro) {
          tocar(q, "mob.wolf.growl", 0.8);
          q.onScreenDisplay.setActionBar(t.FARO_ACHOU);
        }
      }
      void j;
    }
    const c = partida.caca ?? (partida.caca = { longeDesde: agora, paradoDesde: agora, onde: { x: lugar.x, z: lugar.z }, avisou: 0 });
    if (maisPerto <= CACA.faro) c.longeDesde = agora;
    if (Math.hypot(lugar.x - c.onde.x, lugar.z - c.onde.z) > 3) {
      c.onde = { x: lugar.x, z: lugar.z };
      c.paradoDesde = agora;
    }
    const plano = planoDoCacador({
      dist: maisPerto,
      segLonge: (agora - c.longeDesde) / 20,
      segParado: (agora - c.paradoDesde) / 20,
    });
    if (plano !== "reposicionar" || !presaPerto) return;
    const destino = pontoDeReposicionamento(presaPerto.location, pts.postes);
    if (!destino) return;
    ia.teleport({ x: destino.x + 0.5, y: destino.y + 1, z: destino.z + 0.5 }, { dimension: dim });
    c.longeDesde = agora;
    c.paradoDesde = agora;
    c.onde = { x: destino.x, z: destino.z };
    for (const { p } of vivas) {
      const q = /** @type {Player} */ (p);
      tocar(q, "mob.wither.spawn", 0.45);
      q.onScreenDisplay.setActionBar(t.CACADOR_VOLTOU(dicaDeDirecao(q.location, destino).direcao));
    }
  } catch (e) {
    registrarErro("Hunter: caçada da IA", e);
  }
}

/** A sombra acompanha o monstro-pessoa; a animação (parado/andar/correr) vem da velocidade. @param {Partida} partida */
function atualizarMonstro(partida) {
  try {
    if (partida.monstroId) {
      const p = jog(partida.monstroId);
      if (p?.isValid && partida.sombra?.isValid) {
        partida.sombra.teleport(p.location, { rotation: { x: 0, y: p.getRotation().y } });
        const v = p.getVelocity();
        const rap = Math.hypot(v.x, v.z);
        partida.sombra.setProperty("vulpus:movimento", rap < 0.03 ? 0 : rap > 0.2 ? 3 : 1);
      }
    } else if (partida.ia?.isValid) {
      const v = partida.ia.getVelocity();
      const rap = Math.hypot(v.x, v.z);
      partida.ia.setProperty("vulpus:movimento", rap < 0.03 ? 0 : rap > 0.18 ? 3 : 1);
    }
  } catch {
    // entidade saindo
  }
}

// ---------------------------------------------------------------- poderes (itens do monstro-pessoa)
world.afterEvents.itemUse.subscribe(({ source, itemStack }) => {
  try {
    if (!(source instanceof Player)) return;
    const sala = emPartida.get(source.id);
    const partida = sala ? salas.get(sala)?.partida : undefined;
    if (!partida || partida.estado !== "jogando" || partida.monstroId !== source.id) return;
    const agora = system.currentTick;
    if (itemStack.typeId === "minecraft:compass") {
      if (agora < partida.recFarejar) return void source.onScreenDisplay.setActionBar(t.RECARGA(Math.ceil((partida.recFarejar - agora) / 20)));
      partida.recFarejar = agora + RECARGA_FAREJAR;
      const alvo = presasVivas(partida).map((j) => jog(j.id)).filter((x) => !!x && x.isValid).sort((a, b) => dist(source, /** @type {Player} */ (a)) - dist(source, /** @type {Player} */ (b)))[0];
      if (!alvo) return void source.onScreenDisplay.setActionBar(t.FAREJAR_NINGUEM);
      const d = dicaDeDirecao(source.location, alvo.location);
      source.onScreenDisplay.setActionBar(t.FAREJAR(d.direcao, d.distancia));
      tocar(source, "mob.wolf.growl", 0.7);
      source.dimension.spawnParticle("minecraft:basic_smoke_particle", { x: alvo.location.x, y: alvo.location.y + 2.2, z: alvo.location.z });
    } else if (itemStack.typeId === "minecraft:feather") {
      if (agora < partida.recInvestida) return void source.onScreenDisplay.setActionBar(t.RECARGA(Math.ceil((partida.recInvestida - agora) / 20)));
      partida.recInvestida = agora + RECARGA_INVESTIDA;
      const v = source.getViewDirection();
      source.applyKnockback({ x: v.x * 2.4, z: v.z * 2.4 }, 0.15);
      tocar(source, "mob.ghast.fireball", 1.4);
      // se não encostar em ninguém em 1,2 s, fica tonto
      system.runTimeout(() => {
        try {
          if (!source.isValid || partida.estado !== "jogando") return;
          const perto = presasVivas(partida).some((j) => {
            const q = jog(j.id);
            return q && dist(source, q) < 2.5;
          });
          if (!perto) {
            source.addEffect("slowness", 30, { amplifier: 3, showParticles: false });
            source.onScreenDisplay.setActionBar(t.INVESTIDA_ERROU);
          }
        } catch {
          // saiu
        }
      }, 24);
    }
  } catch (e) {
    registrarErro("Hunter: poderes", e);
  }
});

/** @param {Player} a @param {Player} b */
const dist = (a, b) => Math.hypot(a.location.x - b.location.x, a.location.y - b.location.y, a.location.z - b.location.z);

// ---------------------------------------------------------------- dano: ninguém morre; o golpe do monstro vira ferida/captura
world.beforeEvents.entityHurt.subscribe((ev) => {
  try {
    const alvo = ev.hurtEntity;
    if (alvo.dimension.id !== DIM_HUNTER) return;
    if (!(alvo instanceof Player)) return;
    ev.cancel = true; // nada machuca de verdade no Hunter
    const quem = ev.damageSource.damagingEntity;
    if (!quem) return;
    const sala = emPartida.get(alvo.id);
    const partida = sala ? salas.get(sala)?.partida : undefined;
    if (!partida || partida.estado !== "jogando") return;
    const ehMonstro = quem.typeId === MONSTRO_ID || (quem instanceof Player && quem.id === partida.monstroId);
    if (!ehMonstro) return;
    const id = alvo.id;
    system.run(() => golpear(partida, id, quem));
  } catch (e) {
    registrarErro("Hunter: dano", e);
  }
});

/** @param {Partida} partida @param {string} id @param {Entity} quem */
function golpear(partida, id, quem) {
  const j = partida.jog.get(id);
  const p = jog(id);
  if (!j || !p || !p.isValid || j.papel !== "presa" || (j.estado !== "viva" && j.estado !== "ferida")) return;
  const agora = system.currentTick;
  if (agora - j.ultimoGolpe < IMUNE_APOS_GOLPE) return;
  j.ultimoGolpe = agora;
  const r = golpeNaPresa({ feridas: j.feridas, vidasExtras: j.vidasExtras });
  j.feridas = r.feridas;
  j.vidasExtras = r.vidasExtras;
  tocar(p, "mob.player.hurt", 1);
  // o monstro dá um tempinho para a presa fugir
  try {
    if (quem instanceof Player) quem.addEffect("slowness", 30, { amplifier: 2, showParticles: false });
    else quem.addEffect("slowness", 30, { amplifier: 5, showParticles: false });
    if (quem instanceof Player) quem.onScreenDisplay.setActionBar(t.GOLPE_OK);
  } catch {
    // monstro saindo
  }
  if (r.capturada) {
    partida.capturas++;
    prender(partida, j, p);
    const m = partida.monstroId ? jog(partida.monstroId) : undefined;
    if (m) editarStats(m, (s) => {
      s.c++;
    });
    for (const o of partida.jog.values()) {
      const q = jog(o.id);
      if (q && o.id !== id && o.estado !== "saiu") msg(q, t.CAPTURADA_AVISO(j.nome));
    }
  } else {
    j.estado = "ferida";
    msg(p, t.FEIDA);
    p.addEffect("slowness", 20 * 8, { amplifier: 0, showParticles: true });
  }
}

// ---------------------------------------------------------------- cápsulas (captura e resgate, como no Flee the Facility)
/** O 2º golpe prende a presa numa cápsula (não a elimina): as outras podem resgatar. @param {Partida} partida @param {Jog} j @param {Player} p */
function prender(partida, j, p) {
  const dim = dimHunter();
  if (!dim) return;
  const usadas = new Set([...partida.jog.values()].filter((o) => o.estado === "preso").map((o) => o.capsula));
  const k = [0, 1, 2, 3].find((i) => !usadas.has(i)) ?? 0;
  j.estado = "preso";
  j.capsula = k;
  j.canal = null;
  try {
    p.removeTag(TAG_PRESA); // o monstro com IA não persegue quem está preso
    limparEfeitos(p);
    p.addEffect("saturation", 20 * 600, { amplifier: 0, showParticles: false });
    const c = pontosDaVaga(partida.vaga).capsulas[k];
    p.teleport({ x: c.x + 0.5, y: c.y + 1, z: c.z + 0.5 }, { dimension: dim, rotation: { x: 10, y: 0 } });
    andar(p, false);
    mostrarTitulo(p, t.PRESO, { subtitulo: t.PRESO_SUB, entrada: 3, fica: 60, saida: 10 });
    tocar(p, "random.anvil_land", 0.8);
  } catch (e) {
    registrarErro("Hunter: prender", e);
  }
}

/** Solta quem estava preso: volta ferida(o), imune por 3 s e solta do lado de fora da cápsula. @param {Partida} partida @param {Jog} j @param {Player} quem @param {Dimension} dim */
function resgatar(partida, j, quem, dim) {
  const p = jog(j.id);
  const k = j.capsula;
  if (!p || !p.isValid || j.estado !== "preso") return;
  j.estado = "ferida";
  j.feridas = 1;
  j.vidasExtras = 0;
  j.capsula = -1;
  j.ultimoGolpe = system.currentTick + 60; // imune por 5 s no total (IMUNE_APOS_GOLPE conta a partir do golpe)
  try {
    const c = pontosDaVaga(partida.vaga).capsulas[Math.max(0, k)];
    p.teleport({ x: c.x + 0.5, y: c.y + 1, z: c.z + 3.6 }, { dimension: dim });
    andar(p, true);
    p.addTag(TAG_PRESA);
    p.addEffect("slowness", 20 * 5, { amplifier: 0, showParticles: false });
    msg(p, t.RESGATADA(quem.name));
    msg(quem, t.RESGATOU(j.nome));
    tocar(p, "random.levelup", 1.2);
    tocar(quem, "random.levelup", 1.4);
  } catch (e) {
    registrarErro("Hunter: resgatar", e);
  }
}

// ---------------------------------------------------------------- atmosfera: batimentos perto do monstro e sons da floresta
/** @param {Partida} partida @param {number} agora */
function ambiente(partida, agora) {
  const m = monstroDe(partida);
  for (const j of partida.jog.values()) {
    if (j.estado === "saiu") continue;
    const p = jog(j.id);
    if (!p || !p.isValid) continue;
    // som da floresta, de tempos em tempos (cada um no seu ritmo)
    if ((agora + (j.id.length * 37) % 400) % 400 < 5) tocar(p, "ambient.cave", 0.6);
    if (j.papel !== "presa" || (j.estado !== "viva" && j.estado !== "ferida") || !m || partida.estado !== "jogando") continue;
    const ml = m.location;
    const d = Math.hypot(p.location.x - ml.x, p.location.z - ml.z);
    if (d > 22 || agora < j.batida) continue;
    j.batida = agora + (d < 9 ? 12 : d < 15 ? 22 : 34); // quanto mais perto, mais rápido bate
    tocar(p, "mob.warden.heartbeat", d < 9 ? 1.3 : 0.9);
    if (d < 9 && partida.sala.modo === "solo" && DIFICULDADES[/** @type {keyof typeof DIFICULDADES} */ (partida.dificuldade)].susto) p.addEffect("darkness", 30, { amplifier: 0, showParticles: false });
  }
}

// Varredura: nenhum bicho fica no Hunter (lobby ou floresta), nem os que nasceram antes de a regra existir ou que vieram da geração do chunk.
system.runInterval(() => {
  try {
    const dim = dimHunter();
    if (!dim) return;
    for (const e of dim.getEntities()) {
      const id = e.typeId;
      if (id === "minecraft:player" || id.startsWith("vulpus:") || id === "minecraft:item" || id === "minecraft:xp_orb" || id === "minecraft:armor_stand") continue;
      e.remove();
    }
  } catch (err) {
    registrarErro("Hunter: varredura de bichos", err);
  }
}, 100);

// nenhum bicho nasce sozinho na floresta escura (só o que é do addon)
world.afterEvents.entitySpawn.subscribe(({ entity }) => {
  try {
    if (entity.dimension.id !== DIM_HUNTER) return;
    const id = entity.typeId;
    if (id === "minecraft:player" || id.startsWith("vulpus:") || id === "minecraft:item" || id === "minecraft:xp_orb" || id === "minecraft:armor_stand") return;
    entity.remove();
  } catch {
    // já saiu
  }
});

// ---------------------------------------------------------------- fim da partida
/** @param {Partida} partida @param {"presas" | "monstro" | "parcial"} fim @param {number} escaparam @param {number} capturados */
function encerrar(partida, fim, escaparam, capturados) {
  if (partida.estado === "fim") return;
  partida.estado = "fim";
  const seg = segundos(partida);
  try {
    if (partida.sombra?.isValid) partida.sombra.remove();
    if (partida.ia?.isValid) partida.ia.remove();
  } catch {
    // já saiu
  }
  const resultadoTxt = t.FIM[fim];
  for (const j of partida.jog.values()) {
    const p = jog(j.id);
    if (!p || !p.isValid || j.estado === "saiu") continue;
    try {
      p.removeTag(TAG_PRESA);
      limparEfeitos(p);
      andar(p, true);
      mostrarTitulo(p, resultadoTxt, { subtitulo: t.FIM_SUB[fim], entrada: 5, fica: 90, saida: 20 });
      msg(p, t.RESUMO(resultadoTxt, escaparam, capturados, seg));
      msg(p, t.VOLTANDO);
      editarStats(p, (s) => {
        s.j++;
        if (j.papel === "monstro") {
          s.m++;
          s.u = 0;
        } else if (s.u < 99) s.u++;
      });
      tocar(p, fim === "monstro" ? "mob.wither.death" : "random.levelup", 1);
    } catch (e) {
      registrarErro("Hunter: fim", e);
    }
  }
  system.runTimeout(() => devolverAoLobby(partida), VOLTA_AO_LOBBY);
}

/** @param {Partida} partida */
function devolverAoLobby(partida) {
  for (const j of partida.jog.values()) {
    emPartida.delete(j.id);
    const p = jog(j.id);
    if (!p || !p.isValid || j.estado === "saiu" || !noHunter.has(j.id)) continue;
    tirarNevoa(p);
    noHunter.set(j.id, "");
    irAoLobby(p, false);
  }
  const e = salas.get(partida.sala.id);
  if (e && e.partida === partida) {
    e.partida = undefined;
    e.prontos.clear();
    e.restante = -1;
  }
  if (e) e.areaAberta = false;
  soltarArea(`vulpus_hunter_${partida.vaga}`);
}

/** A caçada não pôde começar/continuar: devolve todo mundo ao lobby. @param {Partida} partida @param {string} motivo */
function cancelarPartida(partida, motivo) {
  registrarErro("Hunter: caçada cancelada", new Error(motivo));
  partida.estado = "fim";
  for (const j of partida.jog.values()) {
    const p = jog(j.id);
    if (p?.isValid) msg(p, t.SALA_CANCELADA);
  }
  devolverAoLobby(partida);
}

// ---------------------------------------------------------------- saída no meio da partida
/** @param {Player} p @param {string} sala */
function tirarDaPartida(p, sala) {
  const partida = salas.get(sala)?.partida;
  if (partida) tirarDaPartidaPorId(partida, p.id);
}

/** @param {Partida} partida @param {string} id */
function tirarDaPartidaPorId(partida, id) {
  const j = partida.jog.get(id);
  if (!j || j.estado === "saiu" || partida.estado === "fim") return;
  const eraMonstro = j.papel === "monstro";
  j.estado = "saiu";
  emPartida.delete(id);
  const p = jog(id);
  try {
    p?.removeTag(TAG_PRESA);
  } catch {
    // saindo
  }
  if (eraMonstro) {
    try {
      if (partida.sombra?.isValid) partida.sombra.remove();
    } catch {
      // já saiu
    }
    partida.sombra = undefined;
    partida.monstroId = "";
    const dim = dimHunter();
    if (dim && /** @type {string} */ (partida.estado) !== "fim") {
      criarIA(partida, dim, pontosDaVaga(partida.vaga).monstro);
      for (const o of partida.jog.values()) {
        const q = jog(o.id);
        if (q && o.estado !== "saiu") msg(q, t.MONSTRO_SAIU);
      }
    }
  }
  // gente demais saiu: a caçada acaba (quem sobrou volta ao lobby)
  const vivos = [...partida.jog.values()].filter((o) => o.estado !== "saiu");
  if (vivos.length === 0 || (partida.sala.modo === "multi" && vivos.filter((o) => o.papel === "presa").length === 0)) {
    partida.estado = "fim";
    devolverAoLobby(partida);
  }
}

world.afterEvents.playerLeave.subscribe(({ playerId }) => {
  const sala = noHunter.get(playerId);
  noHunter.delete(playerId);
  if (sala) {
    const partida = salas.get(sala)?.partida;
    if (partida) tirarDaPartidaPorId(partida, playerId);
  }
  for (const e of salas.values()) e.prontos.delete(playerId);
  emPartida.delete(playerId);
});

// quem entra no servidor já dentro do Hunter (queda no meio da partida): devolve o inventário e leva embora
world.afterEvents.playerSpawn.subscribe(({ player, initialSpawn }) => {
  try {
    if (initialSpawn && player.dimension.id === DIM_HUNTER && !noHunter.has(player.id)) {
      andar(player, true);
      system.runTimeout(() => {
        if (player.isValid && !noHunter.has(player.id)) liberar(player);
      }, 40);
    }
  } catch (e) {
    registrarErro("Hunter: entrada no servidor", e);
  }
});

// /vulpus:sairminigame também sai do Hunter
const sairAntigo = ganchos.sair;
ganchos.sair = (p) => (noHunter.has(p.id) ? sair(p) : sairAntigo(p));

// ---------------------------------------------------------------- proteção da dimensão: só o jogo mexe
world.beforeEvents.explosion.subscribe((ev) => {
  if (ev.dimension.id === DIM_HUNTER) ev.cancel = true;
});

// ---------------------------------------------------------------- menu e comandos
/** @param {Player} p @param {() => any} [voltar] */
export async function menuHunter(p, voltar) {
  const pr = pref(p);
  const lista = new Lista(t.MENU_TITULO).texto(t.MENU_CORPO(DIFICULDADES[/** @type {keyof typeof DIFICULDADES} */ (pr.dif)].nome, pr.quer));
  const aqui = () => menuHunter(p, voltar);
  for (const [id, d] of Object.entries(DIFICULDADES)) {
    lista.botao(t.MENU_DIF(d.nome, pr.dif === id), "textures/vulpus/ui/bandeira", async () => {
      gravarPref(p, { ...pref(p), dif: id });
      await aqui();
    });
  }
  lista.botao(t.MENU_QUERO(pr.quer), "textures/vulpus/ui/bandeira", async () => {
    gravarPref(p, { ...pref(p), quer: !pref(p).quer });
    await aqui();
  });
  lista.botao(t.MENU_STATS, "textures/vulpus/ui/bandeira", async () => {
    await new Lista(t.MENU_TITULO).texto(t.STATS(stats(p))).voltar(aqui).abrir(p);
  });
  if (noHunter.has(p.id)) lista.botao(t.MENU_SAIR, "textures/ui/cancel", async () => sair(p));
  await lista.voltar(voltar).abrir(p);
}

/** Monta o lobby e as florestas (dono). @param {Player} p */
async function montar(p) {
  const dim = dimHunter();
  if (!dim) return erro(p, `A dimensão do Hunter não existe (${registrada ? "sem erro" : erroRegistro || "registro falhou"}). Reinicie o servidor uma vez.`);
  const etapas = [
    { nome: "lobby", gerador: construirLobby, area: LOBBY_AREA, vaga: -1 },
    ...SALAS.map((s) => ({ nome: s.nome, gerador: (/** @type {any} */ pincel) => (MAPA === "instalacao" ? construirInstalacao(pincel, s.vaga) : construirFloresta(pincel, s.vaga)), area: areaDaVaga(s.vaga), vaga: s.vaga })),
  ];
  const feitos = dados();
  for (let i = 0; i < etapas.length; i++) {
    const et = etapas[i];
    if ((et.vaga < 0 && feitos.lobby) || (et.vaga >= 0 && feitos.vagas.includes(et.vaga))) continue;
    msg(p, t.DONO_MONTANDO(i + 1, etapas.length) + ` §8(${et.nome})`);
    const nomeArea = `vulpus_hunter_obra_${i}`;
    try {
      dim.runCommand(`tickingarea remove ${nomeArea}`);
    } catch {
      // não existia
    }
    try {
      dim.runCommand(`tickingarea add ${et.area.from.x} ${CHAO} ${et.area.from.z} ${et.area.to.x} ${CHAO} ${et.area.to.z} ${nomeArea}`);
    } catch (e) {
      return erro(p, `Não abri a área de ${et.nome}: ${String(e).slice(0, 80)}`);
    }
    const centro = et.vaga < 0 ? { x: 0, y: CHAO, z: 0 } : centroDaVaga(et.vaga);
    const carregou = await new Promise((r) => esperarCarga(dim, [{ x: centro.x, y: CHAO, z: centro.z }, { x: et.area.from.x + 2, y: CHAO, z: et.area.from.z + 2 }, { x: et.area.to.x - 2, y: CHAO, z: et.area.to.z - 2 }], 60, r));
    if (!carregou) return erro(p, `A área de ${et.nome} não carregou. Tente de novo (a obra continua de onde parou).`);
    await new Promise((resolve) => {
      const pincel = new PincelMundo(dim);
      const gen = et.gerador(pincel);
      system.runJob(
        (function* () {
          try {
            for (const _ of gen) yield;
          } catch (e) {
            registrarErro(`Hunter: obra ${et.nome}`, e);
          }
          resolve(undefined);
        })(),
      );
    });
    if (et.vaga < 0) {
      try {
        world.structureManager.place(LOBBY_ESTRUTURA, dim, { x: LOBBY_ORIGEM.x, y: LOBBY_ORIGEM.y, z: LOBBY_ORIGEM.z });
      } catch (e) {
        registrarErro("Hunter: colocar o lobby", e);
        return erro(p, `Não consegui colocar a estrutura do lobby (${LOBBY_ESTRUTURA}): ${String(e).slice(0, 80)}`);
      }
    }
    if (et.vaga >= 0 && MAPA === "instalacao") {
      for (const e of estruturasDaVaga(et.vaga)) {
        try {
          world.structureManager.place(e.estrutura, dim, { x: e.x, y: e.y, z: e.z });
        } catch (err) {
          registrarErro(`Hunter: colocar ${e.estrutura}`, err);
          return erro(p, `Não consegui colocar a estrutura ${e.estrutura}: ${String(err).slice(0, 80)}`);
        }
      }
    }
    const d = dados();
    if (et.vaga < 0) d.lobby = true;
    else if (!d.vagas.includes(et.vaga)) d.vagas.push(et.vaga);
    salvarMundo(CHAVE, { lobbyV: d.lobby ? LOBBY_VERSAO : 0, florV: FLORESTA_VERSAO, vagas: d.vagas });
    try {
      dim.runCommand(`tickingarea remove ${nomeArea}`);
    } catch {
      // já solta
    }
  }
  ok(p, t.DONO_PRONTO);
}

// /vulpus:fix (dono): conserta a entrada no Hunter. Mostra o estado, liga o Hunter e monta o que falta (lobby/vagas do mapa ativo; o que já está pronto é pulado).
registrarComando({ nome: "fix", descricao: "Dono: conserta a entrada no Hunter (liga e monta o que falta). /vulpus:fix refazer = esquece as vagas e monta de novo", parametros: [{ nome: "acao", tipo: "texto", opcional: true }] }, (p, [acao]) => {
  if (!ehDono(p)) return erro(p, t.DONO_SO_DONO);
  if (String(acao ?? "").toLowerCase() === "refazer") {
    const d0 = dados();
    salvarMundo(CHAVE, { lobbyV: d0.lobby ? LOBBY_VERSAO : 0, florV: FLORESTA_VERSAO, vagas: [] });
    msg(p, `§eVagas esquecidas (mapa ${MAPA}). Montando de novo...`);
  }
  const d = dados();
  msg(p, `§7Fix: mapa=${MAPA}, ligado=${config().hunterLigado}, lobby=${d.lobby}, vagas prontas=${d.vagas.join(",") || "nenhuma"} de ${SALAS.map((x) => x.vaga).join(",")}`);
  if (!config().hunterLigado) {
    salvarConfig({ hunterLigado: true });
    msg(p, "§aHunter ligado.");
  }
  abrirAreaLobby();
  if (!hubPronto()) {
    // sem a sala de cofres dos minigames o guarda-volumes recusa a entrada ("sem cofre livre"): constrói o hub e os cofres primeiro
    msg(p, "§eFalta o hub e a sala de cofres dos minigames (o guarda-volumes precisa deles). Construindo; quando aparecer \"Construído\", rode /vulpus:fix outra vez.");
    void construirMinigames(p, true); // termina sozinho (mostra "Construído"); depois rode /vulpus:fix de novo
    return;
  }
  if (montado()) return ok(p, "§aTudo já está montado. Entre pelo Arcade; se ainda voltar, rode /vulpus:hunter status e me mande o texto.");
  msg(p, "§eMontando o que falta (pode levar alguns minutos)...");
  void montar(p);
});

registrarComando(
  { nome: "hunter", descricao: "The Hunter: menu (dificuldade, ser o monstro, estatísticas). Dono: montar, atualizar, ligar, desligar, status", parametros: [{ nome: "acao", tipo: "texto", opcional: true }] },
  (p, [acao]) => {
    const a = String(acao ?? "").toLowerCase();
    if (a === "") return void menuHunter(p);
    if (!ehDono(p)) return erro(p, t.DONO_SO_DONO);
    if (a === "montar") return void montar(p);
    if (a === "atualizar") {
      // pega as novidades do mapa: esquece as vagas montadas (o LOBBY fica, que é obra sua) e refaz as arenas com a versão de agora
      if (salas.values().next().value?.partida) return erro(p, "Tem partida rolando. Espere acabar (ou /vulpus:hunter desligar) e tente de novo.");
      const d0 = dados();
      salvarMundo(CHAVE, { lobbyV: d0.lobby ? LOBBY_VERSAO : 0, florV: FLORESTA_VERSAO, vagas: [] });
      msg(p, `§eAtualizando as ${SALAS.length} arenas para a versão de agora do mapa §7(${MAPA})§e. O lobby não é tocado.`);
      return void montar(p);
    }
    if (a === "consertar") {
      const dim = dimHunter();
      if (!dim) return erro(p, "A dimensão do Hunter não existe.");
      abrirAreaLobby();
      return void esperarCarga(dim, [{ x: LOBBY_PONTOS.saida.x1, y: CHAO, z: LOBBY_PONTOS.saida.z2 }, { x: LOBBY_PONTOS.centro.x, y: CHAO, z: LOBBY_PONTOS.centro.z }], 60, (carregou) => {
        if (!carregou) return erro(p, "O lobby não carregou. Entre no Hunter e tente de novo.");
        try {
          const pincel = new PincelMundo(dim);
          const aberta = abrirEntrada(pincel);
          const arvore = consertarArvore(pincel);
          msg(p, `§aLobby consertado: §7corredor da entrada (${aberta} blocos abertos) e galhos da árvore (${arvore} blocos colocados). Nada do que você construiu foi removido.`);
        } catch (e) {
          registrarErro("Hunter: consertar o lobby", e);
          erro(p, "Não consegui consertar o lobby (veja o log).");
        }
      });
    }
    if (a === "entrada") {
      const dim = dimHunter();
      if (!dim) return erro(p, "A dimensão do Hunter não existe.");
      abrirAreaLobby();
      return void esperarCarga(dim, [{ x: LOBBY_PONTOS.saida.x1, y: CHAO, z: LOBBY_PONTOS.saida.z2 }], 60, (carregou) => {
        if (!carregou) return erro(p, "O lobby não carregou. Entre no Hunter e tente de novo.");
        try {
          const n = abrirEntrada(new PincelMundo(dim));
          msg(p, n > 0 ? `§aCorredor da entrada aberto (${n} blocos). §7Agora dá para ir do arco até o véu de volta ao Arcade.` : "§7O corredor da entrada já estava aberto.");
        } catch (e) {
          registrarErro("Hunter: abrir entrada", e);
          erro(p, "Não consegui abrir o corredor (veja o log).");
        }
      });
    }
    if (a === "cabines") {
      const dim = dimHunter();
      if (!dim) return erro(p, "A dimensão do Hunter não existe.");
      abrirAreaLobby();
      return void esperarCarga(dim, CABINES.map((c) => ({ x: c.x, y: CHAO, z: c.z })), 60, (carregou) => {
        if (!carregou) return erro(p, "O lobby não carregou. Entre no Hunter e tente de novo.");
        try {
          const feitas = aprimorarCabines(new PincelMundo(dim));
          msg(p, `§7Cabines aprimoradas: §a${feitas.filter((f) => f.feita).map((f) => f.sala).join(", ") || "nenhuma"}§7. Já estavam do seu jeito: §f${feitas.filter((f) => !f.feita).map((f) => f.sala).join(", ") || "nenhuma"}§7.`);
        } catch (e) {
          registrarErro("Hunter: aprimorar cabines", e);
          erro(p, "Não consegui aprimorar as cabines (veja o log).");
        }
      });
    }
    if (a === "ligar") {
      salvarConfig({ hunterLigado: true });
      abrirAreaLobby();
      return ok(p, t.DONO_LIGADO);
    }
    if (a === "desligar") {
      salvarConfig({ hunterLigado: false });
      return ok(p, t.DONO_DESLIGADO);
    }
    if (a === "status") {
      const d = dados();
      return msg(p, `§7Hunter: ligado=${config().hunterLigado}, lobby=${d.lobby}, vagas=${d.vagas.join(",") || "-"}, dentro=${noHunter.size}, dimensão=${registrada ? "ok" : erroRegistro || "?"}`);
    }
    erro(p, "Uso: /vulpus:hunter [montar | atualizar | cabines | consertar | entrada | ligar | desligar | status]");
  },
);
