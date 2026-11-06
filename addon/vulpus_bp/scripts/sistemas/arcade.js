// @ts-check
// ARCADE e SKYBOUND da VULPUS.
//  - Um portal no spawn leva ao Arcade (dimensão vulpus:arcade): salão de fliperama com três máquinas (Skybound ligada; Backrooms e Hunter dormindo).
//  - Tocar na máquina do Skybound leva ao Skybound (dimensão vulpus:skybound): Praça (hub) com arcos para a ilha pessoal, visitas, ilhas públicas
//    (em breve) e a volta ao Arcade. Cada pessoa tem uma ilha pessoal, criada no primeiro acesso a partir da estrutura vulpus:ilha_pessoal.
//  - Tudo com transição (fade), título, guia da Kiza, actionbar, partículas, neblina própria, proteção e "o vento te traz de volta" (queda no vazio).
// As construções vêm de addon/tools/construcao/projetos (estruturas em vulpus_bp/structures/vulpus e pontos de referência em arcade_geo.js).
// Só o dono monta e coloca o portal (/vulpus:arcade ou Painel de Dono). A teoria completa do Skybound (voz, Núcleo, ilhas públicas) vem depois.
import { BlockTypes, ItemStack, system, world } from "@minecraft/server";
import { registrarComando } from "../core/comandos.js";
import { lerMundo, salvarMundo } from "../core/db.js";
import { ehDono } from "../core/dono.js";
import { manterTexto } from "../core/flutuante.js";
import { Lista, perguntar } from "../core/forms.js";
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
/** @typedef {{ voar: boolean, construir: boolean, quebrar: boolean, usar: boolean }} Regras */
/** @typedef {{ n: number, nome: string, aberta: boolean, total?: number, saldo?: number, padrao?: Regras, pessoas?: Record<string, Regras & { nome: string }>, bloqueados?: Record<string, string> }} Ilha */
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
    ilha = { n, nome: player.name, aberta: false, total: 0, saldo: 0, padrao: { voar: false, construir: false, quebrar: false, usar: false }, pessoas: {}, bloqueados: {} };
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
  if (ilha.bloqueados?.[player.id] && !ehStaff(player)) return erro(player, t.VISITA_FECHADA);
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
    lista.botao("§dPainel da minha ilha\n§7quem pode voar, construir, quebrar...", "textures/ui/settings_glyph_color_2x", (p) => menuPainelIlha(p, () => menuSkybound(p, voltar)));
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
        if (j.x >= 300 && dentroDe(j, caixa(origemIlha(indiceDe(j.x, j.z)), ILHA().ancoras.pier))) {
          ultimoPortal.set(j.id, agora);
          msg(p, `${t.KIZA} Voltando para a Praça pelo píer... até já!`);
          irParaHub(p);
        } else if (dentroDe(j, arcos.ilha)) {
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
/**
 * A pessoa pode fazer essa ação nesse ponto? Staff sim; no Skybound, o dono da ilha sim e os outros conforme as regras que ele definiu
 * (padrão dos visitantes e exceções por pessoa); no Arcade e na Praça, ninguém.
 * @param {Player} player @param {string} dimId @param {Ponto} pos @param {"construir" | "quebrar" | "usar"} acao
 */
function pode(player, dimId, pos, acao) {
  if (ehStaff(player)) return true;
  if (dimId !== DIM_SKY || pos.x < 300) return false;
  const par = ilhaPorIndice(indiceDe(pos.x, pos.z));
  if (!par) return false;
  const [donoId, ilha] = par;
  const o = origemIlha(ilha.n);
  const g = ILHA().tamanho;
  if (Math.abs(pos.x - (o.x + g[0] / 2)) > RAIO_TERRITORIO || Math.abs(pos.z - (o.z + g[2] / 2)) > RAIO_TERRITORIO) return false;
  if (donoId === player.id) return true;
  const pessoa = ilha.pessoas?.[player.id];
  if (pessoa && typeof pessoa[acao] === "boolean") return pessoa[acao];
  return !!ilha.padrao?.[acao];
}

/** Pode voar (asas de nuvem) onde está? Na Praça todo mundo; na ilha, o dono e quem ele liberou. @param {Player} player @param {number} x @param {number} z */
function podeVoarAqui(player, x, z) {
  if (x < 400) return true;
  const par = ilhaPorIndice(indiceDe(x, z));
  if (!par) return false;
  if (par[0] === player.id || ehStaff(player)) return true;
  const pessoa = par[1].pessoas?.[player.id];
  return pessoa && typeof pessoa.voar === "boolean" ? pessoa.voar : !!par[1].padrao?.voar;
}

const ehDimensaoNossa = (/** @type {string} */ id) => id === DIM_ARCADE || id === DIM_SKY;

world.beforeEvents.playerBreakBlock.subscribe((ev) => {
  try {
    const dimId = ev.block.dimension.id;
    if (!ehDimensaoNossa(dimId) || pode(ev.player, dimId, ev.block.location, "quebrar")) return;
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
    if (nucleoEm(ev.block) !== undefined) return; // o Núcleo tem o seu próprio menu
    const item = ev.itemStack;
    const acao = item && BlockTypes.get(item.typeId) ? "construir" : "usar";
    if (pode(ev.player, dimId, ev.block.location, acao)) return;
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

// ---------------------------------------------------------------- sem monstros no Arcade e no Skybound
/** @param {import("@minecraft/server").Entity} e */
function ehMobIntruso(e) {
  try {
    if (e.typeId.startsWith("vulpus:") || e.typeId === "minecraft:player") return false;
    return !!e.getComponent("minecraft:type_family")?.hasTypeFamily("mob");
  } catch {
    return false;
  }
}

world.afterEvents.entitySpawn.subscribe(({ entity }) => {
  try {
    if (ehDimensaoNossa(entity.dimension.id) && ehMobIntruso(entity)) entity.remove();
  } catch {
    // entidade já removida
  }
});

system.runInterval(() => {
  try {
    for (const nome of [DIM_ARCADE, DIM_SKY]) {
      const dim = dimensao(nome);
      if (!dim) continue;
      for (const e of dim.getEntities({ families: ["monster"] })) if (ehMobIntruso(e)) e.remove();
    }
  } catch (e) {
    registrarErro("Arcade: monstros", e);
  }
}, 200);

// ---------------------------------------------------------------- textos flutuantes
/** @param {string} tag @param {Ponto} p @param {string} d @param {string} texto */
const texto = (tag, p, d, texto) => manterTexto(`vulpus:txt:${tag}`, { x: p.x, y: p.y, z: p.z, d }, texto);

function textosFixos() {
  const d = dados();
  if (!d.montado) return;
  const a = ARCADE().ancoras;
  /** @type {[string, string, number[]][]} */
  const maquinas = [
    ["skybound", "§b✦ Skybound ✦\n§7toque na máquina para jogar", a.maquina_skybound],
    ["backrooms", "§eThe Backrooms\n§8em breve", a.maquina_backrooms],
    ["hunter", "§cThe Hunter\n§8em breve", a.maquina_hunter],
  ];
  for (const [tema, tx, l] of maquinas) {
    const p = somar(ORIGEM_ARCADE, l);
    texto(`arcade:${tema}`, { x: p.x + 0.5, y: p.y + 3.4, z: p.z + 0.5 }, DIM_ARCADE, tx);
  }
  const c = somar(ORIGEM_ARCADE, a.centro);
  texto("arcade:centro", { x: c.x + 0.5, y: c.y + 12.5, z: c.z + 0.5 }, DIM_ARCADE, "§d✦ ARCADE ✦\n§7onde os sonhos viram fliperama");
  const s = caixa(ORIGEM_ARCADE, a.saida);
  texto("arcade:saida", { x: (s.x1 + s.x2) / 2, y: s.y1 + 8.5, z: s.z1 - 1 }, DIM_ARCADE, "§5Portal de saída\n§7volta ao spawn");
  const h = HUB().ancoras;
  /** @type {[string, string, number[]][]} */
  const arcos = [
    ["ilha", "§d✦ Minha ilha", h.arco_ilha],
    ["publicas", "§b✦ Ilhas públicas\n§8em breve", h.arco_publicas],
    ["visitas", "§e✦ Visitar um amigo", h.arco_visitas],
    ["arcade", "§5✦ Voltar ao Arcade", h.arco_arcade],
  ];
  for (const [nome, tx, l] of arcos) {
    const b = caixa(ORIGEM_HUB, l);
    texto(`hub:${nome}`, { x: (b.x1 + b.x2) / 2, y: b.y1 + 10.5, z: (b.z1 + b.z2) / 2 }, DIM_SKY, tx);
  }
  const n = somar(ORIGEM_HUB, h.centro);
  texto("hub:nucleo", { x: n.x + 0.5, y: n.y + 9.5, z: n.z + 0.5 }, DIM_SKY, "§d✦ Núcleo Celeste ✦\n§7cada ilha tem o seu");
  if (d.portal) {
    const o = { x: d.portal.x, y: d.portal.y, z: d.portal.z };
    texto("portal", { x: o.x + 7.5, y: o.y + 18.5, z: o.z + 3 }, d.portal.d, "§d✦ ARCADE ✦\n§7atravesse o véu para jogar");
  }
}

/** Texto do Núcleo de cada ilha onde há alguém por perto (nível e essência). */
function textosIlhas() {
  const d = dados();
  const perto = new Set();
  for (const j of posicoesOnline()) {
    if (j.d !== DIM_SKY || j.x < 300) continue;
    perto.add(Math.max(0, Math.round((j.x - ESPACO_ILHAS) / ESPACO_ILHAS) + Math.round(j.z / ESPACO_ILHAS) * COLUNAS_ILHAS));
  }
  for (const ilha of Object.values(d.ilhas)) {
    if (!perto.has(ilha.n)) continue;
    const nu = somar(origemIlha(ilha.n), ILHA().ancoras.nucleo);
    const prox = NIVEIS[nivelDe(ilha)] ?? undefined;
    const faltam = prox === undefined ? "§7no máximo" : `§7${Math.max(0, prox - (ilha.total ?? 0))} para o próximo nível`;
    texto(`ilha:${ilha.n}`, { x: nu.x + 0.5, y: nu.y + 9, z: nu.z + 0.5 }, DIM_SKY, `§d✦ Núcleo Celeste §fnível ${nivelDe(ilha)} §d✦\n${faltam}`);
  }
}

system.runInterval(() => {
  try {
    textosFixos();
    textosIlhas();
  } catch (e) {
    registrarErro("Arcade: textos", e);
  }
}, 100);

// ---------------------------------------------------------------- progressão: estrelas cadentes, Essência, Núcleo Celeste e a Loja do Núcleo
/** Essência acumulada para chegar a cada nível (índice 0 = nível 2). */
const NIVEIS = Object.freeze([8, 20, 40, 70, 110, 160, 230]);
const NIVEL_MAX = NIVEIS.length + 1;

/** @param {Ilha} ilha */
function nivelDe(ilha) {
  const total = ilha.total ?? 0;
  let n = 1;
  for (const meta of NIVEIS) if (total >= meta) n++;
  return Math.min(n, NIVEL_MAX);
}

/** O que o Núcleo vende: materiais de construção e de enfeite (nada de poder). nivel = nível do Núcleo que libera; custo em Essência. */
const LOJA = Object.freeze([
  { nivel: 1, id: "minecraft:cherry_planks", n: 16, custo: 2, nome: "Tábuas de cerejeira" },
  { nivel: 1, id: "minecraft:white_wool", n: 16, custo: 2, nome: "Lã branca (nuvem)" },
  { nivel: 1, id: "minecraft:glass", n: 8, custo: 2, nome: "Vidro" },
  { nivel: 1, id: "minecraft:dirt", n: 16, custo: 1, nome: "Terra" },
  { nivel: 1, id: "minecraft:pink_tulip", n: 4, custo: 1, nome: "Tulipas rosas" },
  { nivel: 1, id: "minecraft:oak_sapling", n: 2, custo: 2, nome: "Mudas de carvalho" },
  { nivel: 2, id: "minecraft:quartz_block", n: 16, custo: 3, nome: "Quartzo" },
  { nivel: 2, id: "minecraft:cherry_log", n: 8, custo: 3, nome: "Troncos de cerejeira" },
  { nivel: 2, id: "minecraft:lantern", n: 4, custo: 3, nome: "Lanternas" },
  { nivel: 3, id: "minecraft:calcite", n: 16, custo: 4, nome: "Calcita" },
  { nivel: 3, id: "minecraft:pink_stained_glass", n: 8, custo: 4, nome: "Vidro rosa" },
  { nivel: 3, id: "minecraft:cherry_sapling", n: 2, custo: 5, nome: "Mudas de cerejeira" },
  { nivel: 4, id: "minecraft:sea_lantern", n: 4, custo: 6, nome: "Lanternas do mar" },
  { nivel: 4, id: "minecraft:amethyst_block", n: 8, custo: 6, nome: "Ametista" },
  { nivel: 5, id: "minecraft:copper_block", n: 8, custo: 8, nome: "Cobre" },
  { nivel: 5, id: "minecraft:end_rod", n: 8, custo: 8, nome: "Hastes de luz" },
  { nivel: 6, id: "minecraft:smooth_quartz", n: 32, custo: 10, nome: "Quartzo liso" },
  { nivel: 7, id: "minecraft:glowstone", n: 8, custo: 12, nome: "Pedra luminosa" },
  { nivel: 8, id: "minecraft:gold_block", n: 4, custo: 20, nome: "Ouro (enfeite)" },
]);

/** Índice da ilha pela posição (a grade das ilhas). @param {number} x @param {number} z */
const indiceDe = (x, z) => Math.max(0, Math.round((x - ESPACO_ILHAS) / ESPACO_ILHAS) + Math.round(z / ESPACO_ILHAS) * COLUNAS_ILHAS);

/** @param {number} n @returns {[string, Ilha] | undefined} */
function ilhaPorIndice(n) {
  return Object.entries(dados().ilhas).find(([, i]) => i.n === n);
}

/** Dá Essência à ilha e avisa quando o Núcleo sobe de nível. @param {Player} player @param {Ilha} ilha @param {number} qtd */
function darEssencia(player, ilha, qtd) {
  const antes = nivelDe(ilha);
  ilha.total = (ilha.total ?? 0) + qtd;
  ilha.saldo = (ilha.saldo ?? 0) + qtd;
  gravar();
  const depois = nivelDe(ilha);
  player.onScreenDisplay.setActionBar(`§d✦ §f+${qtd} Essência §7(${ilha.saldo} guardadas)`);
  if (depois > antes) {
    player.onScreenDisplay.setTitle(`§d✦ §fO Núcleo despertou §d✦`, { subtitle: `§7nível ${depois}${depois < NIVEL_MAX ? "" : " (máximo)"}: novos materiais na loja`, fadeInDuration: 10, stayDuration: 70, fadeOutDuration: 25 });
    som(player, "beacon.activate", { volume: 0.7, pitch: 1.2 });
    const dim = player.dimension;
    const nu = somar(origemIlha(ilha.n), ILHA().ancoras.nucleo);
    for (let i = 0; i < 24; i++) {
      const a = (Math.PI * 2 * i) / 24;
      dim.spawnParticle("minecraft:endrod", { x: nu.x + 0.5 + Math.cos(a) * 2.5, y: nu.y + 3 + (i % 5) * 0.5, z: nu.z + 0.5 + Math.sin(a) * 2.5 });
    }
    msg(player, `${t.KIZA} O §dNúcleo Celeste§f subiu para o §dnível ${depois}§f! Toque nele para ver o que ficou disponível.`);
  }
}

// Estrelas cadentes: de tempos em tempos cai uma estrela (um cristal de ametista) na ilha de quem está nela. Quebrar dá Essência.
/** @type {Map<number, Set<string>>} índice da ilha -> estrelas no chão (posições) */
const estrelas = new Map();

system.runInterval(() => {
  try {
    const d = dados();
    if (!d.montado) return;
    for (const j of posicoesOnline()) {
      if (j.d !== DIM_SKY || j.x < 300 || Math.random() > 0.55) continue;
      const n = indiceDe(j.x, j.z);
      const par = ilhaPorIndice(n);
      if (!par || par[0] !== j.id) continue; // só na própria ilha
      const set = estrelas.get(n) ?? new Set();
      if (set.size >= 3) continue;
      const dim = j.p.dimension;
      const nu = somar(origemIlha(n), ILHA().ancoras.nucleo);
      const ang = Math.random() * Math.PI * 2;
      const r = 5 + Math.random() * 6;
      const x = Math.floor(nu.x + 0.5 + Math.cos(ang) * r);
      const z = Math.floor(nu.z + 0.5 + Math.sin(ang) * r);
      const topo = dim.getTopmostBlock({ x, z }, nu.y + 10);
      if (!topo || topo.typeId === "minecraft:air") continue;
      const alvo = topo.above();
      if (!alvo || !alvo.isAir || topo.isLiquid) continue;
      alvo.setType("minecraft:amethyst_cluster");
      set.add(`${x},${alvo.location.y},${z}`);
      estrelas.set(n, set);
      for (let i = 0; i < 12; i++) dim.spawnParticle("minecraft:endrod", { x: x + 0.5 + (Math.random() - 0.5), y: alvo.location.y + 0.5 + Math.random() * 3, z: z + 0.5 + (Math.random() - 0.5) });
      som(j.p, "random.orb", { volume: 0.6, pitch: 1.6 });
      j.p.onScreenDisplay.setActionBar("§d✦ §fUma estrela caiu na sua ilha! §7procure o brilho e quebre o cristal");
    }
  } catch (e) {
    registrarErro("Skybound: estrelas", e);
  }
}, 20 * 75);

world.afterEvents.playerBreakBlock.subscribe(({ player, brokenBlockPermutation, block, dimension }) => {
  try {
    if (dimension.id !== DIM_SKY || brokenBlockPermutation.type.id !== "minecraft:amethyst_cluster") return;
    const n = indiceDe(block.location.x, block.location.z);
    const par = ilhaPorIndice(n);
    if (!par || par[0] !== player.id) return;
    estrelas.get(n)?.delete(`${block.location.x},${block.location.y},${block.location.z}`);
    const ganho = Math.random() < 0.25 ? 2 : 1;
    darEssencia(player, par[1], ganho);
    som(player, "random.levelup", { volume: 0.5, pitch: 1.8 });
    for (let i = 0; i < 10; i++) dimension.spawnParticle("minecraft:endrod", { x: block.location.x + 0.5, y: block.location.y + 0.5 + Math.random(), z: block.location.z + 0.5 });
  } catch (e) {
    registrarErro("Skybound: coletar estrela", e);
  }
});

/** O Núcleo (blocos do centro da ilha)? Devolve o índice da ilha. @param {import("@minecraft/server").Block} b @returns {number | undefined} */
function nucleoEm(b) {
  if (b.dimension.id !== DIM_SKY || b.location.x < 300) return undefined;
  const n = indiceDe(b.location.x, b.location.z);
  const nu = somar(origemIlha(n), ILHA().ancoras.nucleo);
  const dist = Math.hypot(b.location.x - (nu.x + 0.5), b.location.z - (nu.z + 0.5));
  if (!/amethyst_block|sea_lantern|quartz|end_rod|glass/.test(b.typeId)) return undefined; // só os blocos do próprio Núcleo (o resto da ilha continua construível)
  return dist <= 4 && b.location.y >= nu.y - 1 && b.location.y <= nu.y + 8 ? n : undefined;
}

world.beforeEvents.playerInteractWithBlock.subscribe((ev) => {
  const n = nucleoEm(ev.block);
  if (n === undefined) return;
  ev.cancel = true;
  if (!ev.isFirstEvent) return;
  const player = ev.player;
  system.run(() => {
    try {
      if (player.isValid) menuNucleo(player, n);
    } catch (e) {
      registrarErro("Skybound: núcleo", e);
    }
  });
});

/** O Núcleo Celeste: nível, progresso e a loja de materiais (só o dono compra). @param {Player} player @param {number} n */
async function menuNucleo(player, n) {
  const par = ilhaPorIndice(n);
  if (!par) return;
  const [donoId, ilha] = par;
  const nivel = nivelDe(ilha);
  const eDono = donoId === player.id;
  const prox = NIVEIS[nivel - 1];
  const barra = prox === undefined ? "§dnível máximo" : `§7${ilha.total ?? 0}§8/§7${prox} §8de Essência para o nível ${nivel + 1}`;
  const lista = new Lista("§d✦ Núcleo Celeste").texto(
    `§f${eDono ? "Seu" : `O de ${ilha.nome}:`} Núcleo está no §dnível ${nivel}§f.\n${barra}\n\n§7Essência guardada: §f${ilha.saldo ?? 0}\n§8Quebre os cristais das estrelas cadentes para ganhar mais.${eDono ? "" : "\n\n§8Só quem é dono da ilha usa a loja."}`,
  );
  if (eDono) {
    lista.botao("§dPainel da minha ilha", "textures/ui/settings_glyph_color_2x", (p) => menuPainelIlha(p, () => menuNucleo(p, n)));
    for (const item of LOJA) {
      if (item.nivel > nivel) continue;
      lista.botao(`${item.nome} §8x${item.n}\n§d${item.custo} Essência`, "textures/ui/icon_recipe_nature", async (p) => {
        const i = dados().ilhas[p.id];
        if (!i || (i.saldo ?? 0) < item.custo) {
          erro(p, "Essência insuficiente.");
          return menuNucleo(p, n);
        }
        i.saldo = (i.saldo ?? 0) - item.custo;
        gravar();
        const sobra = p.getComponent("minecraft:inventory")?.container?.addItem(new ItemStack(item.id, item.n));
        if (sobra) p.dimension.spawnItem(sobra, p.location);
        som(p, "random.pop", { volume: 0.6, pitch: 1.4 });
        ok(p, `Recebeu ${item.n}x ${item.nome}.`);
        await menuNucleo(p, n);
      });
    }
    const bloqueados = LOJA.filter((x) => x.nivel > nivel);
    if (bloqueados.length) lista.rotulo(`§8+${bloqueados.length} materiais nos próximos níveis`);
  }
  await lista.abrir(player);
}


// ---------------------------------------------------------------- asas de nuvem (voar sem criativo)
// O servidor não tem o comando `ability` (mayfly) e o Script API não libera voo fora do criativo. Quem pode voar ganha "asas de nuvem":
// segurar o pulo sobe devagar, soltar flutua e desce de leve. Sem criativo, então sem materiais infinitos.
system.runInterval(() => {
  try {
    for (const j of posicoesOnline()) {
      if (j.d !== DIM_SKY) continue;
      const p = j.p;
      if (!podeVoarAqui(p, j.x, j.z)) continue;
      if (p.isJumping) p.addEffect("levitation", 6, { amplifier: 2, showParticles: false });
      else if (!p.isOnGround) p.addEffect("slow_falling", 10, { amplifier: 0, showParticles: false });
    }
  } catch (e) {
    registrarErro("Skybound: asas", e);
  }
}, 2);

// ---------------------------------------------------------------- painel da ilha (o dono administra tudo)
/** @type {readonly ["voar", "construir", "quebrar", "usar"]} */
const ACOES = ["voar", "construir", "quebrar", "usar"];
const ROTULO_ACAO = Object.freeze({ voar: "Voar (asas de nuvem)", construir: "Construir (colocar blocos)", quebrar: "Quebrar blocos", usar: "Usar portas, baús e botões" });

/** @param {Ilha} ilha @returns {Regras} */
function regrasPadrao(ilha) {
  return { voar: !!ilha.padrao?.voar, construir: !!ilha.padrao?.construir, quebrar: !!ilha.padrao?.quebrar, usar: !!ilha.padrao?.usar };
}

/** @param {Ilha} ilha @param {string} id @returns {Regras} */
function regrasDe(ilha, id) {
  const base = regrasPadrao(ilha);
  const p = ilha.pessoas?.[id];
  if (!p) return base;
  return { voar: typeof p.voar === "boolean" ? p.voar : base.voar, construir: typeof p.construir === "boolean" ? p.construir : base.construir, quebrar: typeof p.quebrar === "boolean" ? p.quebrar : base.quebrar, usar: typeof p.usar === "boolean" ? p.usar : base.usar };
}

/** Quem está na ilha agora (visitantes, sem o dono). @param {number} n @param {string} donoId */
function visitantesDe(n, donoId) {
  return posicoesOnline().filter((j) => j.d === DIM_SKY && j.x >= 300 && indiceDe(j.x, j.z) === n && j.id !== donoId);
}

/** @param {Player} player @param {() => any} [voltar] */
async function menuPainelIlha(player, voltar) {
  const ilha = dados().ilhas[player.id];
  if (!ilha) return erro(player, "Você ainda não tem uma ilha.");
  const aqui = () => menuPainelIlha(player, voltar);
  const reg = regrasPadrao(ilha);
  const visitantes = visitantesDe(ilha.n, player.id);
  const resumo = ACOES.map((a) => `${reg[a] ? "§a✔" : "§c✖"} §7${ROTULO_ACAO[a]}`).join("\n");
  const lista = new Lista("§d✦ Painel da ilha").texto(
    `§7Aqui você decide tudo o que acontece na sua ilha.\n\n§fVisitas: ${ilha.aberta ? "§aabertas" : "§cfechadas"}\n§fRegras para quem visita (padrão):\n${resumo}\n\n§7Visitantes agora: §f${visitantes.length}`,
  );
  lista.botao(`Visitas: ${ilha.aberta ? "§aabertas" : "§cfechadas"}\n§7toque para ${ilha.aberta ? "fechar" : "abrir"}`, "textures/ui/lock_color", async (p) => {
    ilha.aberta = !ilha.aberta;
    gravar();
    msg(p, ilha.aberta ? t.VISITAS_ABERTAS : t.VISITAS_FECHADAS);
    await aqui();
  });
  lista.botao("Regras padrão dos visitantes\n§7vale para todo mundo que visita", "textures/ui/settings_glyph_color_2x", async (p) => {
    const r = await perguntar(p, "Regras padrão dos visitantes", ACOES.map((a) => ({ tipo: "alternar", rotulo: ROTULO_ACAO[a], padrao: reg[a] })));
    if (r) {
      ilha.padrao = { voar: !!r[0], construir: !!r[1], quebrar: !!r[2], usar: !!r[3] };
      gravar();
      ok(p, "Regras padrão salvas.");
    }
    await aqui();
  });
  lista.botao("Regras por pessoa\n§7dar ou tirar permissões de alguém", "textures/ui/FriendsIcon", (p) => menuPessoas(p, ilha, aqui));
  lista.botao(`Expulsar quem está aqui (${visitantes.length})\n§7leva todos os visitantes para a Praça`, "textures/ui/cancel", async (p) => {
    for (const j of visitantesDe(ilha.n, p.id)) {
      if (ehStaff(j.p)) continue;
      j.p.sendMessage(`${t.KIZA} O dono da ilha pediu para você voltar à Praça.`);
      irParaHub(j.p);
    }
    ok(p, "Visitantes levados para a Praça.");
    await aqui();
  });
  const nb = Object.keys(ilha.bloqueados ?? {}).length;
  lista.botao(`Bloqueados (${nb})\n§7quem não pode visitar de jeito nenhum`, "textures/ui/hammer_l", (p) => menuBloqueados(p, ilha, aqui));
  await lista.voltar(voltar).abrir(player);
}

/** @param {Player} player @param {Ilha} ilha @param {() => any} voltar */
async function menuPessoas(player, ilha, voltar) {
  const aqui = () => menuPessoas(player, ilha, voltar);
  const lista = new Lista("Regras por pessoa").texto("§7Escolha alguém. Quem não aparece aqui usa as regras padrão.");
  /** @type {Map<string, string>} */
  const quem = new Map();
  for (const [id, pessoa] of Object.entries(ilha.pessoas ?? {})) quem.set(id, pessoa.nome);
  for (const p of world.getAllPlayers()) if (p.id !== player.id) quem.set(p.id, p.name);
  for (const [id, nome] of quem) {
    const r = regrasDe(ilha, id);
    const marcas = ACOES.filter((a) => r[a]).map((a) => a[0].toUpperCase()).join("") || "só olhar";
    lista.botao(`§f${nome}\n§7${marcas}`, "textures/ui/icon_steve", async (p) => {
      const resposta = await perguntar(p, `Regras de ${nome}`, ACOES.map((a) => ({ tipo: "alternar", rotulo: ROTULO_ACAO[a], padrao: r[a] })));
      if (resposta) {
        if (!ilha.pessoas) ilha.pessoas = {};
        ilha.pessoas[id] = { nome, voar: !!resposta[0], construir: !!resposta[1], quebrar: !!resposta[2], usar: !!resposta[3] };
        gravar();
        ok(p, `Regras de ${nome} salvas.`);
      }
      await aqui();
    });
  }
  await lista.voltar(voltar).abrir(player);
}

/** @param {Player} player @param {Ilha} ilha @param {() => any} voltar */
async function menuBloqueados(player, ilha, voltar) {
  const aqui = () => menuBloqueados(player, ilha, voltar);
  const lista = new Lista("Bloqueados").texto("§7Quem está bloqueado não consegue visitar a sua ilha.");
  if (!ilha.bloqueados) ilha.bloqueados = {};
  for (const [id, nome] of Object.entries(ilha.bloqueados)) {
    lista.botao(`§c${nome}\n§7toque para desbloquear`, "textures/ui/check", async (p) => {
      delete ilha.bloqueados?.[id];
      gravar();
      ok(p, `${nome} foi desbloqueado.`);
      await aqui();
    });
  }
  for (const p of world.getAllPlayers()) {
    if (p.id === player.id || ilha.bloqueados[p.id] || ehStaff(p)) continue;
    lista.botao(`Bloquear ${p.name}`, "textures/ui/cancel", async (q) => {
      if (!ilha.bloqueados) ilha.bloqueados = {};
      ilha.bloqueados[p.id] = p.name;
      gravar();
      if (visitantesDe(ilha.n, q.id).some((j) => j.id === p.id)) irParaHub(p);
      ok(q, `${p.name} foi bloqueado.`);
      await aqui();
    });
  }
  await lista.voltar(voltar).abrir(player);
}
