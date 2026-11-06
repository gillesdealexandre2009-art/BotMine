// @ts-check
// ARCADE e SKYBOUND da VULPUS.
//  - Um portal no spawn leva ao Arcade (dimensão vulpus:arcade): salão de fliperama com três máquinas (Skybound ligada; Backrooms e Hunter dormindo).
//  - Tocar na máquina do Skybound leva ao Skybound (dimensão vulpus:skybound): Praça (hub) com arcos para a ilha pessoal, visitas, ilhas públicas
//    (em breve) e a volta ao Arcade. Cada pessoa tem uma ilha pessoal, criada no primeiro acesso a partir da estrutura vulpus:ilha_pessoal.
//  - Tudo com transição (fade), título, guia da Kiza, actionbar, partículas, neblina própria, proteção e "o vento te traz de volta" (queda no vazio).
// As construções vêm de addon/tools/construcao/projetos (estruturas em vulpus_bp/structures/vulpus e pontos de referência em arcade_geo.js).
// Só o dono monta e coloca o portal (/vulpus:arcade ou Painel de Dono). A teoria completa do Skybound (voz, Núcleo, ilhas públicas) vem depois.
import { system, world } from "@minecraft/server";
import { registrarComando } from "../core/comandos.js";
import { lerMundo, salvarMundo } from "../core/db.js";
import { ehDono } from "../core/dono.js";
import { Lista } from "../core/forms.js";
import { posicoesOnline } from "../core/jogadores.js";
import { ehStaff } from "../core/permissoes.js";
import { erro, msg, ok, registrarErro, som } from "../core/util.js";
import * as t from "../textos/arcade.js";
import { GEO } from "./arcade_geo.js";
import { localSpawn } from "./spawn.js";

/** @typedef {import("@minecraft/server").Player} Player */
/** @typedef {import("@minecraft/server").Dimension} Dimension */
/** @typedef {{ x: number, y: number, z: number }} Ponto */
/** @typedef {{ x1: number, y1: number, z1: number, x2: number, y2: number, z2: number }} Caixa */
/** @typedef {{ n: number, nome: string, aberta: boolean }} Ilha */
/** @typedef {{ montado: boolean, portal: { d: string, x: number, y: number, z: number } | null, ilhas: Record<string, Ilha>, proxima: number }} Dados */

export const DIM_ARCADE = "vulpus:arcade";
export const DIM_SKY = "vulpus:skybound";
const CHAVE = "vulpus:arcade";
const FOG_ARCADE = { id: "vulpus:nevoa_arcade", nome: "vulpus_arcade" };
const FOG_SKY = { id: "vulpus:nevoa_skybound", nome: "vulpus_skybound" };

/** Onde cada construção é colocada (canto mínimo da estrutura). O Arcade e a Praça ficam perto da origem; as ilhas, numa grade longe dali. */
const ORIGEM_ARCADE = Object.freeze({ x: -30, y: 100, z: -30 });
const ORIGEM_HUB = Object.freeze({ x: -22, y: 60, z: -20 });
const ESPACO_ILHAS = 600; // distância entre ilhas (o território lógico de cada uma é maior que a ilha; ver a teoria do Skybound)
const COLUNAS_ILHAS = 10;
const Y_ILHAS = 60;
const RAIO_TERRITORIO = 100; // até onde o dono da ilha pode construir ao redor dela
const Y_QUEDA_SKY = 20;
const Y_QUEDA_ARCADE = 80;

// ---------------------------------------------------------------- registro das dimensões (só no startup)
let registradas = false;
let erroRegistro = "";
system.beforeEvents.startup.subscribe(({ dimensionRegistry }) => {
  if (!dimensionRegistry) return;
  try {
    dimensionRegistry.registerCustomDimension(DIM_ARCADE);
    dimensionRegistry.registerCustomDimension(DIM_SKY);
    registradas = true;
  } catch (e) {
    erroRegistro = String(e);
  }
});

// ---------------------------------------------------------------- dados
/** @type {Dados | undefined} */
let dadosCache;

/** @returns {Dados} */
function dados() {
  if (dadosCache) return dadosCache;
  const v = lerMundo(CHAVE) ?? {};
  dadosCache = {
    montado: v.montado === true,
    portal: v.portal && typeof v.portal.d === "string" && [v.portal.x, v.portal.y, v.portal.z].every(Number.isFinite) ? v.portal : null,
    ilhas: v.ilhas && typeof v.ilhas === "object" ? v.ilhas : {},
    proxima: Number.isFinite(v.proxima) ? v.proxima : 0,
  };
  return dadosCache;
}

function gravar() {
  salvarMundo(CHAVE, dados());
}

/** @param {string} nome @returns {Dimension | undefined} */
function dimensao(nome) {
  try {
    return world.getDimension(nome);
  } catch {
    return undefined;
  }
}

/** Canto mínimo (origem) da ilha de índice n. @param {number} n @returns {Ponto} */
const origemIlha = (n) => ({ x: ESPACO_ILHAS * (1 + (n % COLUNAS_ILHAS)), y: Y_ILHAS, z: ESPACO_ILHAS * Math.floor(n / COLUNAS_ILHAS) });

/** Soma a origem a uma coordenada local. @param {Ponto} o @param {number[]} l */
const somar = (o, l) => ({ x: o.x + l[0], y: o.y + l[1], z: o.z + l[2] });

/** Caixa do mundo para uma âncora de 6 números. @param {Ponto} o @param {number[]} a @returns {Caixa} */
const caixa = (o, a) => ({ x1: o.x + a[0], y1: o.y + a[1], z1: o.z + a[2], x2: o.x + a[3] + 1, y2: o.y + a[4] + 1, z2: o.z + a[5] + 1 });

/** @param {{ x: number, y: number, z: number }} p @param {Caixa} c */
const dentroDe = (p, c) => p.x >= c.x1 - 0.3 && p.x <= c.x2 + 0.3 && p.y >= c.y1 - 1 && p.y <= c.y2 + 0.5 && p.z >= c.z1 - 0.3 && p.z <= c.z2 + 0.3;

/** Centro de um ponto de chegada (meio do bloco). @param {Ponto} o @param {number[]} l */
const chegadaDe = (o, l) => ({ x: o.x + l[0] + 0.5, y: o.y + l[1], z: o.z + l[2] + 0.5 });

const ARCADE = () => GEO.arcade_hub;
const HUB = () => GEO.skybound_hub;
const ILHA = () => GEO.ilha_pessoal;
const PORTAL = () => GEO.portal_arcade;

// ---------------------------------------------------------------- viagem (fade, título, neblina, guia)
/** @type {Map<string, number>} */
const ultimoPortal = new Map();

/**
 * Fala da Kiza em sequência (uma linha por vez, com pausa).
 * @param {Player} player
 * @param {string[]} linhas
 */
function falar(player, linhas) {
  linhas.forEach((l, i) =>
    system.runTimeout(() => {
      try {
        if (player.isValid) {
          player.sendMessage(l);
          som(player, "random.pop", { volume: 0.4, pitch: 1.5 });
        }
      } catch {
        // saiu do jogo
      }
    }, 50 + i * 70),
  );
}

/** Guia mostrado uma vez por pessoa e por lugar. @param {Player} player @param {"arcade" | "sky" | "ilha"} qual @param {string[]} linhas */
function guiaUmaVez(player, qual, linhas) {
  try {
    let vistos = {};
    const bruto = player.getDynamicProperty("vulpus:arcade_guia");
    if (typeof bruto === "string") vistos = JSON.parse(bruto);
    if (/** @type {any} */ (vistos)[qual]) return;
    /** @type {any} */ (vistos)[qual] = 1;
    player.setDynamicProperty("vulpus:arcade_guia", JSON.stringify(vistos));
    falar(player, linhas);
  } catch (e) {
    registrarErro("Arcade: guia", e);
  }
}

/**
 * Leva a pessoa a um destino com transição suave. O fade cobre a troca de dimensão.
 * @param {Player} player
 * @param {{ d: string, x: number, y: number, z: number, ry?: number }} destino
 * @param {{ titulo?: string, subtitulo?: string, depois?: () => void }} [extra]
 */
function viajar(player, destino, extra = {}) {
  try {
    player.camera.fade({ fadeColor: { red: 0.08, green: 0.04, blue: 0.2 }, fadeTime: { fadeInTime: 0.45, holdTime: 0.7, fadeOutTime: 0.8 } });
  } catch {
    // câmera indisponível: segue sem fade
  }
  som(player, "portal.travel", { volume: 0.25, pitch: 1.6 });
  system.runTimeout(() => {
    try {
      if (!player.isValid) return;
      const dim = dimensao(destino.d);
      if (!dim) return erro(player, "Esse lugar ainda não existe no mundo.");
      player.teleport({ x: destino.x, y: destino.y, z: destino.z }, { dimension: dim, rotation: { x: 0, y: destino.ry ?? 180 }, keepVelocity: false });
      player.addEffect("slow_falling", 100, { amplifier: 0, showParticles: false });
      if (extra.titulo) {
        player.onScreenDisplay.setTitle(extra.titulo, { subtitle: extra.subtitulo ?? "", fadeInDuration: 10, stayDuration: 50, fadeOutDuration: 25 });
      }
      som(player, "random.levelup", { volume: 0.35, pitch: 1.3 });
      extra.depois?.();
    } catch (e) {
      registrarErro("Arcade: viagem", e);
    }
  }, 14);
}

// ---------------------------------------------------------------- destinos
function chegadaArcade() {
  return { d: DIM_ARCADE, ...chegadaDe(ORIGEM_ARCADE, ARCADE().ancoras.chegada), ry: 180 };
}
function chegadaHub() {
  return { d: DIM_SKY, ...chegadaDe(ORIGEM_HUB, HUB().ancoras.chegada), ry: 180 };
}
/** @param {number} n */
function chegadaIlha(n) {
  return { d: DIM_SKY, ...chegadaDe(origemIlha(n), ILHA().ancoras.chegada), ry: 180 };
}
function chegadaSpawn() {
  const d = dados();
  if (d.portal) {
    const o = { x: d.portal.x, y: d.portal.y, z: d.portal.z };
    return { d: d.portal.d, ...chegadaDe(o, PORTAL().ancoras.chegada), ry: 0 };
  }
  const s = localSpawn();
  if (s) return { d: s.d, x: s.x, y: s.y, z: s.z, ry: 0 };
  const w = world.getDefaultSpawnLocation();
  return { d: "minecraft:overworld", x: w.x + 0.5, y: Math.max(w.y, 64), z: w.z + 0.5, ry: 0 };
}

/** @param {Player} player */
function irParaArcade(player) {
  if (!dados().montado) return erro(player, t.SEM_ESTRUTURA);
  viajar(player, chegadaArcade(), {
    titulo: t.TITULO_ARCADE,
    subtitulo: t.SUBTITULO_ARCADE,
    depois: () => guiaUmaVez(player, "arcade", t.GUIA_ARCADE),
  });
}

/** @param {Player} player */
function irParaSpawn(player) {
  viajar(player, chegadaSpawn(), { titulo: t.TITULO_SPAWN, subtitulo: "§7volte sempre" });
}

/** @param {Player} player */
function irParaHub(player) {
  if (!dados().montado) return erro(player, t.SEM_ESTRUTURA);
  viajar(player, chegadaHub(), {
    titulo: t.TITULO_SKYBOUND,
    subtitulo: t.SUBTITULO_SKYBOUND,
    depois: () => guiaUmaVez(player, "sky", t.GUIA_SKYBOUND),
  });
}

// ---------------------------------------------------------------- ilhas pessoais
/**
 * Garante que a ilha da pessoa existe (cria a partir da estrutura, com a área carregada) e devolve o índice.
 * @param {Player} player
 * @returns {Promise<number | undefined>}
 */
async function garantirIlha(player) {
  const d = dados();
  let ilha = d.ilhas[player.id];
  if (ilha) return ilha.n;
  const dim = dimensao(DIM_SKY);
  if (!dim) return undefined;
  const n = d.proxima;
  const o = origemIlha(n);
  const g = ILHA().tamanho;
  const nome = `vulpus_ilha_${n}`;
  try {
    const gerente = world.tickingAreaManager;
    if (!gerente.getTickingArea(nome)) await gerente.createTickingArea(nome, { dimension: dim, from: { x: o.x, y: o.y, z: o.z }, to: { x: o.x + g[0], y: o.y + g[1], z: o.z + g[2] } });
    world.structureManager.place("vulpus:ilha_pessoal", dim, o, {});
    d.proxima = n + 1;
    ilha = { n, nome: player.name, aberta: false };
    d.ilhas[player.id] = ilha;
    gravar();
    system.runTimeout(() => {
      try {
        world.tickingAreaManager.removeTickingArea(nome);
      } catch {
        // já removida
      }
    }, 20 * 60);
    return n;
  } catch (e) {
    registrarErro("Skybound: criar ilha", e);
    return undefined;
  }
}

/** @param {Player} player */
async function irParaMinhaIlha(player) {
  const d = dados();
  const nova = !d.ilhas[player.id];
  if (nova) msg(player, t.CRIANDO_ILHA);
  const n = await garantirIlha(player);
  if (n === undefined) return erro(player, "Não consegui preparar a sua ilha agora. Tente de novo em instantes.");
  if (nova) ok(player, t.ILHA_PRONTA);
  viajar(player, chegadaIlha(n), {
    titulo: t.TITULO_ILHA,
    subtitulo: t.SUBTITULO_ILHA,
    depois: () => guiaUmaVez(player, "ilha", t.GUIA_ILHA),
  });
}

/** @param {Player} player @param {string} donoId */
function visitar(player, donoId) {
  const ilha = dados().ilhas[donoId];
  if (!ilha) return;
  if (!ilha.aberta && donoId !== player.id && !ehStaff(player)) return erro(player, t.VISITA_FECHADA);
  viajar(player, chegadaIlha(ilha.n), { titulo: `§d✦ §f${ilha.nome} §d✦`, subtitulo: "§7ilha visitada", depois: () => msg(player, t.VISITANDO(ilha.nome)) });
}

// ---------------------------------------------------------------- menus
/** @param {Player} player @param {() => any} [voltar] */
async function menuSkybound(player, voltar) {
  const d = dados();
  const minha = d.ilhas[player.id];
  const lista = new Lista(t.MENU_SKY_TITULO).texto("§7Escolha para onde ir.");
  lista.botao(t.BOTAO_MINHA_ILHA, "textures/ui/icon_recipe_nature", async (p) => irParaMinhaIlha(p));
  lista.botao(t.BOTAO_HUB, "textures/ui/world_glyph_color_2x", (p) => irParaHub(p));
  lista.botao(t.BOTAO_VISITAR, "textures/ui/FriendsIcon", (p) => menuVisitar(p, () => menuSkybound(p, voltar)));
  if (minha) {
    lista.botao(t.BOTAO_ABRIR_ILHA(minha.aberta), "textures/ui/lock_color", async (p) => {
      const i = dados().ilhas[p.id];
      if (i) {
        i.aberta = !i.aberta;
        gravar();
        msg(p, i.aberta ? t.VISITAS_ABERTAS : t.VISITAS_FECHADAS);
      }
      await menuSkybound(p, voltar);
    });
  }
  lista.botao(t.BOTAO_ARCADE, "textures/ui/arrow_left", (p) => irParaArcade(p));
  await lista.voltar(voltar).abrir(player);
}

/** @param {Player} player @param {() => any} voltar */
async function menuVisitar(player, voltar) {
  const d = dados();
  const lista = new Lista(t.BOTAO_VISITAR).texto("§7Ilhas abertas de quem está online:");
  let tem = false;
  for (const p of world.getAllPlayers()) {
    const ilha = d.ilhas[p.id];
    if (!ilha || !ilha.aberta || p.id === player.id) continue;
    tem = true;
    lista.botao(`§f${ilha.nome}`, "textures/ui/icon_steve", (q) => visitar(q, p.id));
  }
  if (!tem) lista.texto(t.SEM_AMIGOS);
  await lista.voltar(voltar).abrir(player);
}

/** A máquina de cada jogo: o menu de apresentação. @param {Player} player @param {string} tema */
async function menuMaquina(player, tema) {
  if (tema === "skybound") {
    await new Lista(t.MENU_MAQUINA_TITULO("SKYBOUND"))
      .texto(t.MENU_SKYBOUND_CORPO)
      .botao(t.BOTAO_ENTRAR, "textures/ui/icon_recipe_nature", (p) => irParaHub(p))
      .botao(t.BOTAO_COMO, "textures/ui/book_metatag_default", (p) => comoFunciona(p))
      .abrir(player);
    return;
  }
  const nome = tema === "backrooms" ? "THE BACKROOMS" : "THE HUNTER";
  const frase = tema === "backrooms" ? t.FRASE_BACKROOMS : t.FRASE_HUNTER;
  som(player, "block.beacon.deactivate", { volume: 0.5, pitch: 1.2 });
  await new Lista(t.MENU_MAQUINA_TITULO(nome)).texto(t.BREVE_CORPO(nome, frase)).abrir(player);
}

/** @param {Player} player */
async function comoFunciona(player) {
  await new Lista(t.MENU_MAQUINA_TITULO("SKYBOUND")).texto(t.COMO_FUNCIONA).botao(t.BOTAO_ENTRAR, "textures/ui/icon_recipe_nature", (p) => irParaHub(p)).abrir(player);
}

// ---------------------------------------------------------------- interação com as máquinas
world.beforeEvents.playerInteractWithBlock.subscribe((ev) => {
  const id = ev.block.typeId;
  if (!id.startsWith("vulpus:maquina_")) return;
  ev.cancel = true;
  if (!ev.isFirstEvent) return;
  const tema = id.split("_")[1];
  const player = ev.player;
  system.run(() => {
    try {
      if (player.isValid) menuMaquina(player, tema);
    } catch (e) {
      registrarErro("Arcade: máquina", e);
    }
  });
});

// ---------------------------------------------------------------- portais por região (spawn, saída do Arcade, arcos do Skybound)
system.runInterval(() => {
  try {
    const d = dados();
    if (!d.montado) return;
    const agora = system.currentTick;
    const ancArcade = ARCADE().ancoras;
    const saida = caixa(ORIGEM_ARCADE, ancArcade.saida);
    const arcos = {
      ilha: caixa(ORIGEM_HUB, HUB().ancoras.arco_ilha),
      publicas: caixa(ORIGEM_HUB, HUB().ancoras.arco_publicas),
      visitas: caixa(ORIGEM_HUB, HUB().ancoras.arco_visitas),
      arcade: caixa(ORIGEM_HUB, HUB().ancoras.arco_arcade),
    };
    const veu = d.portal ? caixa({ x: d.portal.x, y: d.portal.y, z: d.portal.z }, PORTAL().ancoras.veu) : undefined;
    for (const j of posicoesOnline()) {
      if ((ultimoPortal.get(j.id) ?? 0) > agora - 60) continue;
      const p = j.p;
      if (veu && d.portal && j.d === d.portal.d && dentroDe(j, veu)) {
        ultimoPortal.set(j.id, agora);
        irParaArcade(p);
      } else if (j.d === DIM_ARCADE && dentroDe(j, saida)) {
        ultimoPortal.set(j.id, agora);
        irParaSpawn(p);
      } else if (j.d === DIM_SKY) {
        if (dentroDe(j, arcos.ilha)) {
          ultimoPortal.set(j.id, agora);
          irParaMinhaIlha(p);
        } else if (dentroDe(j, arcos.arcade)) {
          ultimoPortal.set(j.id, agora);
          irParaArcade(p);
        } else if (dentroDe(j, arcos.visitas)) {
          ultimoPortal.set(j.id, agora);
          p.teleport({ x: arcos.visitas.x2 + 3, y: j.y, z: (arcos.visitas.z1 + arcos.visitas.z2) / 2 }, { rotation: { x: 0, y: 270 } });
          menuVisitar(p, () => {});
        } else if (dentroDe(j, arcos.publicas)) {
          ultimoPortal.set(j.id, agora);
          p.teleport({ x: arcos.publicas.x1 - 3, y: j.y, z: (arcos.publicas.z1 + arcos.publicas.z2) / 2 }, { rotation: { x: 0, y: 90 } });
          msg(p, `${t.KIZA} As §bilhas públicas§f ainda estão sendo desenhadas nas nuvens. Em breve!`);
        }
      }
    }
  } catch (e) {
    registrarErro("Arcade: portais", e);
  }
}, 5);

// ---------------------------------------------------------------- atmosfera: actionbar, partículas, neblina
/** @type {Map<string, string>} */
const fogAplicado = new Map();

/** @param {Player} player @param {string} qual */
function aplicarFog(player, qual) {
  try {
    if (fogAplicado.get(player.id) === qual) return;
    for (const f of [FOG_ARCADE, FOG_SKY]) player.runCommand(`fog @s remove "${f.nome}"`);
    const f = qual === "arcade" ? FOG_ARCADE : qual === "sky" ? FOG_SKY : undefined;
    if (f) player.runCommand(`fog @s push ${f.id} "${f.nome}"`);
    fogAplicado.set(player.id, qual);
  } catch (e) {
    registrarErro("Arcade: neblina", e);
  }
}

system.runInterval(() => {
  try {
    const d = dados();
    const agora = system.currentTick;
    for (const j of posicoesOnline()) {
      const p = j.p;
      const qual = j.d === DIM_ARCADE ? "arcade" : j.d === DIM_SKY ? "sky" : "";
      if (agora % 40 === 0) aplicarFog(p, qual);
      if (!qual || !d.montado) continue;
      /** @type {string | undefined} */
      let barra;
      /** @type {Ponto[]} */
      let brilhos = [];
      if (qual === "arcade") {
        const a = ARCADE().ancoras;
        const maquinas = [
          ["skybound", somar(ORIGEM_ARCADE, a.maquina_skybound)],
          ["backrooms", somar(ORIGEM_ARCADE, a.maquina_backrooms)],
          ["hunter", somar(ORIGEM_ARCADE, a.maquina_hunter)],
        ];
        for (const [tema, m] of /** @type {[string, Ponto][]} */ (maquinas)) {
          const dist = Math.hypot(j.x - m.x, j.z - m.z);
          if (dist < 30) brilhos.push({ x: m.x + 0.5, y: m.y + 3.2, z: m.z + 0.5 });
          if (dist < 5 && Math.abs(j.y - m.y) < 4) barra = tema === "skybound" ? t.BARRA_MAQUINA : t.BARRA_MAQUINA_BREVE;
        }
        const sv = caixa(ORIGEM_ARCADE, a.saida);
        if (Math.hypot(j.x - (sv.x1 + sv.x2) / 2, j.z - sv.z1) < 7) barra = t.BARRA_SAIDA;
        brilhos.push(somar(ORIGEM_ARCADE, [a.centro[0], 9, a.centro[2]]));
      } else {
        const h = HUB().ancoras;
        const lista = /** @type {[string, number[]][]} */ ([
          [t.BARRA_ARCO_ILHA, h.arco_ilha], [t.BARRA_ARCO_PUBLICAS, h.arco_publicas], [t.BARRA_ARCO_VISITAS, h.arco_visitas], [t.BARRA_ARCO_ARCADE, h.arco_arcade],
        ]);
        for (const [texto, a] of lista) {
          const c = caixa(ORIGEM_HUB, a);
          if (Math.hypot(j.x - (c.x1 + c.x2) / 2, j.z - (c.z1 + c.z2) / 2) < 7 && Math.abs(j.y - c.y1) < 5) barra = texto;
          brilhos.push({ x: (c.x1 + c.x2) / 2, y: c.y1 + 8.5, z: (c.z1 + c.z2) / 2 });
        }
        brilhos.push(somar(ORIGEM_HUB, [h.centro[0], h.centro[1] + 6, h.centro[2]]));
        // na ilha pessoal: o Núcleo
        if (j.x > 300) {
          const n = Math.round((j.x - ESPACO_ILHAS) / ESPACO_ILHAS) + Math.round(j.z / ESPACO_ILHAS) * COLUNAS_ILHAS;
          const o = origemIlha(Math.max(0, n));
          const nu = somar(o, ILHA().ancoras.nucleo);
          brilhos = [{ x: nu.x + 0.5, y: nu.y + 5, z: nu.z + 0.5 }];
          if (Math.hypot(j.x - nu.x, j.z - nu.z) < 6) barra = t.BARRA_NUCLEO;
        }
      }
      if (barra && agora % 10 === 0) p.onScreenDisplay.setActionBar(barra);
      if (agora % 20 === 0) {
        const dim = p.dimension;
        for (const b of brilhos) {
          if (Math.hypot(j.x - b.x, j.z - b.z) > 40) continue;
          dim.spawnParticle("minecraft:endrod", { x: b.x + (Math.random() - 0.5) * 1.4, y: b.y + Math.random() * 1.2, z: b.z + (Math.random() - 0.5) * 1.4 });
        }
      }
    }
    // véu do portal do spawn: partículas rosadas
    if (d.portal && agora % 20 === 0) {
      const dim = dimensao(d.portal.d);
      const v = caixa({ x: d.portal.x, y: d.portal.y, z: d.portal.z }, PORTAL().ancoras.veu);
      if (dim && posicoesOnline().some((j) => j.d === d.portal?.d && Math.hypot(j.x - v.x1, j.z - v.z1) < 40)) {
        for (let i = 0; i < 3; i++) {
          dim.spawnParticle("minecraft:endrod", { x: v.x1 + Math.random() * (v.x2 - v.x1), y: v.y1 + Math.random() * 6, z: v.z1 + 0.4 + Math.random() * 0.4 });
        }
      }
    }
  } catch (e) {
    registrarErro("Arcade: atmosfera", e);
  }
}, 10);

// ---------------------------------------------------------------- queda no vazio: o vento traz de volta
system.runInterval(() => {
  try {
    if (!dados().montado) return;
    for (const j of posicoesOnline()) {
      if (j.d === DIM_SKY && j.y < Y_QUEDA_SKY) {
        const dest = j.x < 400 ? chegadaHub() : chegadaIlha(Math.max(0, Math.round((j.x - ESPACO_ILHAS) / ESPACO_ILHAS) + Math.round(j.z / ESPACO_ILHAS) * COLUNAS_ILHAS));
        j.p.teleport({ x: dest.x, y: dest.y, z: dest.z }, { dimension: world.getDimension(DIM_SKY), rotation: { x: 0, y: 180 } });
        j.p.addEffect("slow_falling", 60, { amplifier: 0, showParticles: false });
        j.p.onScreenDisplay.setActionBar(t.TITULO_VOLTA);
        som(j.p, "random.orb", { volume: 0.4, pitch: 0.8 });
      } else if (j.d === DIM_ARCADE && j.y < Y_QUEDA_ARCADE) {
        const dest = chegadaArcade();
        j.p.teleport({ x: dest.x, y: dest.y, z: dest.z }, { dimension: world.getDimension(DIM_ARCADE), rotation: { x: 0, y: 180 } });
      }
    }
  } catch (e) {
    registrarErro("Arcade: queda", e);
  }
}, 20);

// ---------------------------------------------------------------- proteção
/** A pessoa pode construir/mexer nesse ponto? Staff sim; no Skybound, só o dono dentro da sua ilha; no Arcade, ninguém. @param {Player} player @param {string} dimId @param {Ponto} pos */
function pode(player, dimId, pos) {
  if (ehStaff(player)) return true;
  if (dimId === DIM_SKY) {
    const ilha = dados().ilhas[player.id];
    if (!ilha) return false;
    const o = origemIlha(ilha.n);
    const g = ILHA().tamanho;
    return Math.abs(pos.x - (o.x + g[0] / 2)) <= RAIO_TERRITORIO && Math.abs(pos.z - (o.z + g[2] / 2)) <= RAIO_TERRITORIO;
  }
  return false;
}

const ehDimensaoNossa = (/** @type {string} */ id) => id === DIM_ARCADE || id === DIM_SKY;

world.beforeEvents.playerBreakBlock.subscribe((ev) => {
  try {
    const dimId = ev.block.dimension.id;
    if (!ehDimensaoNossa(dimId) || pode(ev.player, dimId, ev.block.location)) return;
    ev.cancel = true;
    const player = ev.player;
    system.run(() => player.isValid && player.onScreenDisplay.setActionBar(dimId === DIM_SKY ? t.ILHA_ALHEIA : t.AREA_PROTEGIDA));
  } catch (e) {
    registrarErro("Arcade: proteção (quebrar)", e);
  }
});

world.beforeEvents.playerInteractWithBlock.subscribe((ev) => {
  try {
    const dimId = ev.block.dimension.id;
    if (!ehDimensaoNossa(dimId) || ev.block.typeId.startsWith("vulpus:maquina_")) return;
    if (pode(ev.player, dimId, ev.block.location)) return;
    // olhar não custa nada: só barra o que muda o mundo (colocar bloco, usar itens de obra, abrir portas e baús)
    ev.cancel = true;
    if (!ev.isFirstEvent) return;
    const player = ev.player;
    system.run(() => player.isValid && player.onScreenDisplay.setActionBar(dimId === DIM_SKY ? t.ILHA_ALHEIA : t.AREA_PROTEGIDA));
  } catch (e) {
    registrarErro("Arcade: proteção (interagir)", e);
  }
});

world.beforeEvents.explosion.subscribe((ev) => {
  if (ehDimensaoNossa(ev.dimension.id)) ev.cancel = true;
});

// sem briga entre jogadores nessas dimensões
world.beforeEvents.entityHurt.subscribe((ev) => {
  try {
    if (!ehDimensaoNossa(ev.hurtEntity.dimension.id)) return;
    if (ev.hurtEntity.typeId === "minecraft:player" && ev.damageSource.damagingEntity?.typeId === "minecraft:player") ev.cancel = true;
  } catch {
    // entidade saindo
  }
});

world.afterEvents.playerLeave.subscribe(({ playerId }) => {
  ultimoPortal.delete(playerId);
  fogAplicado.delete(playerId);
});

// ---------------------------------------------------------------- o dono monta tudo
/**
 * Carrega a área, põe a estrutura e solta a área.
 * @param {string} dimNome
 * @param {string} estrutura
 * @param {Ponto} origem
 * @param {number[]} tamanho
 */
async function colocarEstrutura(dimNome, estrutura, origem, tamanho) {
  const dim = dimensao(dimNome);
  if (!dim) throw new Error(`dimensão ${dimNome} não existe (o servidor precisa reiniciar para registrá-la)`);
  const nome = `vulpus_montagem_${estrutura.replace(":", "_")}`;
  const gerente = world.tickingAreaManager;
  if (!gerente.getTickingArea(nome)) await gerente.createTickingArea(nome, { dimension: dim, from: origem, to: { x: origem.x + tamanho[0], y: origem.y + tamanho[1], z: origem.z + tamanho[2] } });
  world.structureManager.place(estrutura, dim, origem, {});
  system.runTimeout(() => {
    try {
      gerente.removeTickingArea(nome);
    } catch {
      // já removida
    }
  }, 20 * 30);
}

/** @param {Player} player */
async function montar(player) {
  if (!ehDono(player)) return erro(player, t.SO_DONO);
  msg(player, t.DONO_MONTANDO);
  try {
    await colocarEstrutura(DIM_ARCADE, "vulpus:arcade_hub", ORIGEM_ARCADE, ARCADE().tamanho);
    await colocarEstrutura(DIM_SKY, "vulpus:skybound_hub", ORIGEM_HUB, HUB().tamanho);
    dados().montado = true;
    gravar();
    ok(player, t.DONO_MONTADO);
  } catch (e) {
    registrarErro("Arcade: montar", e);
    erro(player, `Não consegui montar: ${e}`);
  }
}

/** Põe o portal do Arcade onde o dono está (virado para o sul). @param {Player} player */
async function colocarPortal(player) {
  if (!ehDono(player)) return erro(player, t.SO_DONO);
  const l = player.location;
  const c = PORTAL().ancoras.chegada;
  const origem = { x: Math.floor(l.x) - c[0], y: Math.floor(l.y) - c[1], z: Math.floor(l.z) - c[2] };
  try {
    const dim = player.dimension;
    world.structureManager.place("vulpus:portal_arcade", dim, origem, {});
    dados().portal = { d: dim.id, x: origem.x, y: origem.y, z: origem.z };
    gravar();
    ok(player, t.DONO_PORTAL_OK(`${origem.x}, ${origem.y}, ${origem.z}`));
  } catch (e) {
    registrarErro("Arcade: portal", e);
    erro(player, `Não consegui colocar o portal: ${e}`);
  }
}

/** @param {Player} player */
function status(player) {
  const d = dados();
  msg(player, `§7Dimensões registradas: §f${registradas ? "sim" : "não"}${erroRegistro ? ` §c(${erroRegistro})` : ""}§7 | montado: §f${d.montado ? "sim" : "não"}§7 | portal: §f${d.portal ? `${d.portal.x} ${d.portal.y} ${d.portal.z}` : "—"}§7 | ilhas: §f${Object.keys(d.ilhas).length}`);
}

/** Painel do dono. @param {Player} player @param {() => any} [voltar] */
export async function menuArcadeDono(player, voltar) {
  if (!ehDono(player)) return erro(player, t.SO_DONO);
  const aqui = () => menuArcadeDono(player, voltar);
  await new Lista("§d✦ Arcade e Skybound")
    .texto("§7Montar as construções, colocar o portal do spawn e testar. O portal fica virado para o sul, onde você está.")
    .botao("Montar Arcade + Skybound\n§7(uma vez; leva uns segundos)", "textures/ui/plus", async (p) => {
      await montar(p);
      await aqui();
    })
    .botao("Colocar o portal aqui\n§7(virado para o sul)", "textures/ui/icon_recipe_nature", async (p) => {
      await colocarPortal(p);
      await aqui();
    })
    .botao("Ir ao Arcade", "textures/ui/arrow_right", (p) => {
      irParaArcade(p);
    })
    .botao("Ir à Praça do Skybound", "textures/ui/world_glyph_color_2x", (p) => {
      irParaHub(p);
    })
    .botao("Ver o status", "textures/ui/magnifyingGlass", async (p) => {
      status(p);
      await aqui();
    })
    .voltar(voltar)
    .abrir(player);
}

registrarComando(
  { nome: "arcade", descricao: "Monta e testa o Arcade e o Skybound (só o dono): montar, portal, ir, status", parametros: [{ nome: "acao", tipo: "texto", opcional: true }] },
  async (p, [acao]) => {
    if (!ehDono(p)) return erro(p, t.SO_DONO);
    switch (String(acao ?? "").toLowerCase()) {
      case "montar":
        return montar(p);
      case "portal":
        return colocarPortal(p);
      case "ir":
        return irParaArcade(p);
      case "status":
        return status(p);
      default:
        return menuArcadeDono(p);
    }
  },
);

registrarComando({ nome: "skybound", descricao: "Abre o menu do Skybound (ilha, visitas, voltar ao Arcade)" }, (p) => {
  if (!ehDimensaoNossa(p.dimension.id) && !ehStaff(p)) return erro(p, t.SO_AQUI);
  return menuSkybound(p);
});
