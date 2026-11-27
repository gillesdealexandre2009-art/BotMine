// @ts-check
// Jukebox Vulpus: bloco de 2 alturas (vulpus:jukebox_baixo + vulpus:jukebox_topo) que toca as músicas que a pessoa liberou
// derrotando os guardiões da masmorra. Fila, repetir, aleatório, favoritas e playlists por pessoa. As regras ficam em jukebox_regras.js.
// A música toca para quem está perto do bloco (playSound na posição; no modo lobby, som sem posição e com volume igual para todos no raio). O estado das jukeboxes vive só na memória: reiniciar o servidor para a música.
import { BlockPermutation, ItemStack, system, world } from "@minecraft/server";
import { ModalFormData } from "@minecraft/server-ui";
import { lerMundo, salvarMundo } from "../core/db.js";
import { ehDono } from "../core/dono.js";
import { ehStaff } from "../core/permissoes.js";
import { Lista, mostrar } from "../core/forms.js";
import { msg, registrarErro } from "../core/util.js";
import { DISCOS } from "../textos/discos_catalogo.js";
import * as t from "../textos/jukebox.js";
import { chavesLiberadas, discoNaMao, inserirDiscoDaMao } from "./discos_chefe.js";
import * as td from "../textos/discos.js";
import { oposta } from "./orientacao_regras.js";
import * as R from "./jukebox_regras.js";

/** @typedef {import("@minecraft/server").Player} Player */
/** @typedef {import("@minecraft/server").Dimension} Dimension */

const BAIXO = "vulpus:jukebox_baixo";
const TOPO = "vulpus:jukebox_topo";
const PASSO_TICKS = 20;

/** @type {Map<string, { juke: R.Juke, dim: Dimension, x: number, y: number, z: number }>} */
const jukes = new Map();

const faixa = (/** @type {string} */ chave) => DISCOS.find((d) => d.chave === chave);
const nomeDe = (/** @type {string} */ chave) => faixa(chave)?.nome ?? chave;
const duracaoMs = (/** @type {string} */ chave) => Math.round((faixa(chave)?.duracao ?? 180) * 1000);

// ---------------------------------------------------------------- biblioteca da pessoa
/** @param {Player} p */
const chaveBib = (p) => `vulpus:juke_bib:${p.id}`;
/** @param {Player} p @returns {R.Biblioteca} */
const lerBib = (p) => R.limparBiblioteca(lerMundo(chaveBib(p), null));
/** @param {Player} p @param {R.Biblioteca} b */
const gravarBib = (p, b) => salvarMundo(chaveBib(p), b);

/** Faixas que a pessoa pode tocar (equipe pode todas, para testar). @param {Player} p */
function liberadas(p) {
  return ehStaff(p) ? DISCOS.map((d) => d.chave) : chavesLiberadas(p);
}

// ---------------------------------------------------------------- som
/** Volume da música no modo lobby (fundo confortável, igual em todo o raio). */
export const VOLUME_LOBBY = 0.45;
/** Som sem posição (is3D false) da mesma faixa: não pende para um lado nem enfraquece com a distância. @param {string} som */
export const somLobby = (som) => som.replace("vulpus.musica_", "vulpus.lobby.musica_");

/** Quem está ouvindo cada jukebox de lobby agora: chave da jukebox -> (id da pessoa -> faixa). */
/** @type {Map<string, Map<string, string>>} */
const ouvintes = new Map();

/** Para o som de lobby de uma pessoa (se ela ainda está no jogo). @param {Dimension} dim @param {string} id @param {string} chave @param {boolean} [saiu] */
function pararLobbyDe(dim, id, chave, saiu = false) {
  const f = faixa(chave);
  if (!f) return;
  try {
    for (const p of world.getAllPlayers()) {
      if (p.id !== id) continue;
      p.runCommand(`stopsound @s ${somLobby(f.som)}`);
      // quem saiu do raio: garantia extra (em alguns clientes o stopsound por nome não corta música em streaming), tira todo som que sobrou
      if (saiu) p.runCommand("stopsound @s");
    }
  } catch {}
}

/** Põe todos que estão no raio ouvindo a faixa atual (ou nada) e tira quem saiu. Começa para quem entra e para quem sai. @param {string} k @param {{ dim: Dimension, x: number, y: number, z: number, juke: R.Juke }} e */
function sincronizarLobby(k, e) {
  const chave = e.juke.tocando?.chave ?? "";
  const f = chave ? faixa(chave) : undefined;
  const mapa = ouvintes.get(k) ?? new Map();
  ouvintes.set(k, mapa);
  const perto = e.dim.getPlayers({ location: { x: e.x, y: e.y, z: e.z }, maxDistance: R.alcance(e.juke) });
  const ids = new Set(perto.map((p) => p.id));
  for (const [id, ch] of [...mapa]) {
    if (!ids.has(id) || ch !== chave) {
      pararLobbyDe(e.dim, id, ch, !ids.has(id));
      mapa.delete(id);
    }
  }
  if (!f) return;
  for (const p of perto) {
    if (mapa.get(p.id) === chave) continue;
    try {
      p.playSound(somLobby(f.som), { volume: VOLUME_LOBBY });
      mapa.set(p.id, chave);
    } catch {}
  }
}

/** @param {{ dim: Dimension, x: number, y: number, z: number, juke: R.Juke }} e @param {string} chave */
function tocarSom(e, chave) {
  const f = faixa(chave);
  if (!f) return;
  if (e.juke.lobby) {
    sincronizarLobby(chaveDe(e.dim, e), e); // lobby: volume igual para todos no raio, sem direção
    return;
  }
  // O alcance vem do volume: no Bedrock o volume do playSound multiplica o raio audível (1 = ~16 blocos).
  e.dim.playSound(f.som, { x: e.x + 0.5, y: e.y + 1, z: e.z + 0.5 }, { volume: Math.max(1, R.alcance(e.juke) / 16) });
}
/** @param {{ dim: Dimension, x: number, y: number, z: number }} e @param {string} chave */
function pararSom(e, chave) {
  const f = faixa(chave);
  if (!f) return;
  const mapa = ouvintes.get(chaveDe(e.dim, e));
  if (mapa) {
    for (const [id, ch] of [...mapa]) pararLobbyDe(e.dim, id, ch);
    mapa.clear();
  }
  for (const p of e.dim.getPlayers({ location: { x: e.x, y: e.y, z: e.z }, maxDistance: Math.max(...Object.values(R.NIVEIS_VOLUME)) + 32 })) {
    try {
      p.runCommand(`stopsound @s ${f.som}`);
    } catch {}
  }
}

/** Aplica o resultado de uma regra (troca o estado e, se pediu, toca). */
function aplicar(/** @type {string} */ k, /** @type {R.Juke} */ novo, /** @type {string} */ tocar = "") {
  const e = jukes.get(k);
  if (!e) return;
  const eraLobby = e.juke.lobby;
  const mudouModo = novo.volume !== e.juke.volume || novo.aleatorio !== e.juke.aleatorio || novo.lobby !== e.juke.lobby;
  e.juke = novo;
  if (tocar) tocarSom(e, tocar);
  if (mudouModo && (novo.lobby || eraLobby)) salvarLobby();
}

// ---------------------------------------------------------------- modo lobby (persistente)
const CHAVE_LOBBY = "vulpus:jukebox_lobby";

/** Grava quais jukeboxes estão em modo lobby (posição, volume e aleatório). Sobrevive ao reinício. */
function salvarLobby() {
  const lista = [];
  for (const e of jukes.values()) {
    if (e.juke.lobby) lista.push({ dim: e.dim.id, x: e.x, y: e.y, z: e.z, volume: e.juke.volume, aleatorio: e.juke.aleatorio });
  }
  salvarMundo(CHAVE_LOBBY, lista);
}

// no primeiro tick (as propriedades do mundo não podem ser lidas durante o carregamento do script)
system.run(() => {
  try {
    const lista = lerMundo(CHAVE_LOBBY, []);
    for (const l of Array.isArray(lista) ? lista : []) {
      if (!l || typeof l.dim !== "string") continue;
      const dim = world.getDimension(l.dim);
      const juke = { ...R.novoJuke(), lobby: true, repetir: /** @type {"fila"} */ ("fila"), volume: ["perto", "normal", "longe"].includes(l.volume) ? l.volume : "normal", aleatorio: !!l.aleatorio };
      jukes.set(chaveDe(dim, l), { juke, dim, x: l.x, y: l.y, z: l.z });
    }
  } catch (err) {
    registrarErro("Jukebox: ler modo lobby", err);
  }
});

// ---------------------------------------------------------------- menus
/** @param {Player} p @param {string} k */
async function menuPrincipal(p, k) {
  const e = jukes.get(k);
  if (!e) return;
  const j = e.juke;
  let agora = t.AGORA_NADA;
  if (j.tocando) {
    const total = j.tocando.fim - j.tocando.inicio;
    const feito = Math.min(total, Date.now() - j.tocando.inicio);
    const cheio = Math.round((feito / Math.max(1, total)) * 12);
    agora = t.AGORA_TOCANDO(nomeDe(j.tocando.chave), faixa(j.tocando.chave)?.quem ?? "", R.mmss(feito), R.mmss(total), `§d${"█".repeat(cheio)}§8${"█".repeat(12 - cheio)}`);
  }
  if (j.lobby && !ehDono(p)) {
    await new Lista(t.TITULO).texto(`${agora}\n\n${t.LOBBY_AVISO}`).abrir(p);
    return;
  }
  const lista = new Lista(t.TITULO).texto(`${agora}\n\n${t.FILA_TAMANHO(j.fila.length)}\n${j.lobby ? t.LOBBY_AVISO : t.DICA_FAIXAS}\n${td.INSERIR_AJUDA}`);
  const naMao = discoNaMao(p);
  if (naMao) {
    lista.botao(td.BOTAO_INSERIR(naMao.nome), "textures/ui/icon_recipe_item", (pl) => {
      inserirDiscoDaMao(pl);
      return menuPrincipal(pl, k);
    });
  }
  lista.botao(t.BOTAO_TOCAR, "textures/ui/icon_recipe_item", (pl) => menuFaixas(pl, k, "todas"));
  lista.botao(t.BOTAO_FILA(j.fila.length), "textures/ui/icon_book_writable", (pl) => menuFila(pl, k));
  lista.botao(t.BOTAO_PLAYLISTS, "textures/ui/icon_recipe_equipment", (pl) => menuPlaylists(pl, k));
  lista.botao(t.BOTAO_FAVORITAS, "textures/ui/heart_new", (pl) => menuFavoritas(pl, k));
  if (j.tocando) {
    lista.botao(t.BOTAO_PULAR, "textures/ui/arrow_right", (pl) => {
      const r = R.pular(j, Date.now(), duracaoMs);
      if (j.tocando) pararSom(e, j.tocando.chave);
      aplicar(k, r.tocar ? r.juke : R.parar(r.juke), r.tocar);
      msg(pl, r.tocar ? t.OK_PULOU : t.OK_FIM_FILA);
      return menuPrincipal(pl, k);
    });
    lista.botao(t.BOTAO_PARAR, "textures/ui/cancel", (pl) => {
      if (j.tocando) pararSom(e, j.tocando.chave);
      aplicar(k, R.parar(j));
      msg(pl, t.OK_PAROU);
      return menuPrincipal(pl, k);
    });
  }
  lista.botao(t.BOTAO_REPETIR(j.repetir), "textures/ui/refresh", (pl) => {
    aplicar(k, R.proximoModoRepetir(j));
    return menuPrincipal(pl, k);
  });
  lista.botao(t.BOTAO_VOLUME(j.volume, R.alcance(j)), "textures/ui/speaker_on_light", (pl) => {
    aplicar(k, R.proximoVolume(j));
    msg(pl, t.AVISO_VOLUME);
    return menuPrincipal(pl, k);
  });
  if (ehDono(p)) {
    lista.botao(t.BOTAO_LOBBY(j.lobby), "textures/ui/world_glyph_color", (pl) => {
      const novo = R.alternarLobby(j);
      if (!novo.lobby && j.tocando) pararSom(e, j.tocando.chave);
      aplicar(k, novo.lobby ? novo : R.parar(R.limparFila(novo)));
      salvarLobby();
      msg(pl, novo.lobby ? t.LOBBY_LIGADO : t.LOBBY_DESLIGADO);
      return menuPrincipal(pl, k);
    });
  }
  lista.botao(t.BOTAO_ALEATORIO(j.aleatorio), "textures/ui/random_dice", (pl) => {
    aplicar(k, R.alternarAleatorio(j));
    return menuPrincipal(pl, k);
  });
  await lista.abrir(p);
}

/**
 * @param {Player} p @param {string} k @param {"todas" | "playlist-add"} modo
 * @param {number} [destino] índice da playlist (modo playlist-add)
 */
async function menuFaixas(p, k, modo, destino = -1) {
  const libs = liberadas(p);
  const bib = lerBib(p);
  const lista = new Lista(t.TITULO).texto(libs.length ? t.DICA_FAIXAS : t.SEM_FAIXAS);
  for (const c of libs) {
    const marca = R.ehFavorita(bib, c) ? "§c♥ §f" : "";
    lista.botao(`${marca}${nomeDe(c)}\n§7${R.mmss(duracaoMs(c))}`, "textures/ui/icon_recipe_item", async (pl) => {
      if (modo === "playlist-add") {
        const r = R.adicionarNaPlaylist(lerBib(pl), destino, c);
        if (r.ok) gravarBib(pl, r.bib);
        msg(pl, r.ok ? t.OK_NA_PLAYLIST : t.ERRO_PLAYLIST[/** @type {keyof typeof t.ERRO_PLAYLIST} */ (r.motivo)] ?? t.ERRO_PLAYLIST.limite);
        return menuPlaylist(pl, k, destino);
      }
      return menuFaixa(pl, k, c);
    });
  }
  lista.voltar((pl) => (modo === "playlist-add" ? menuPlaylist(pl, k, destino) : menuPrincipal(pl, k)));
  await lista.abrir(p);
}

/** Uma música: tocar, fila, favoritar, playlist. @param {Player} p @param {string} k @param {string} c */
async function menuFaixa(p, k, c) {
  const e = jukes.get(k);
  if (!e) return;
  const bib = lerBib(p);
  const f = faixa(c);
  const lista = new Lista(nomeDe(c)).texto(`§7${f?.quem ?? ""}\n§7Duração: §f${R.mmss(duracaoMs(c))}`);
  lista.botao(t.BOTAO_TOCAR_AGORA, "textures/ui/icon_recipe_item", (pl) => {
    if (e.juke.tocando) pararSom(e, e.juke.tocando.chave);
    aplicar(k, R.tocarAgora(e.juke, c, Date.now(), duracaoMs(c)), c);
    msg(pl, t.OK_TOCANDO(nomeDe(c)));
    return menuPrincipal(pl, k);
  });
  lista.botao(t.BOTAO_ENFILEIRAR, "textures/ui/icon_book_writable", (pl) => {
    const r = R.enfileirar(e.juke, c);
    if (r.ok && !e.juke.tocando) {
      // nada tocando: a primeira da fila começa já
      const prox = R.proxima(r.juke);
      aplicar(k, R.tocarAgora(prox.juke, prox.proxima, Date.now(), duracaoMs(prox.proxima)), prox.proxima);
      msg(pl, t.OK_TOCANDO(nomeDe(prox.proxima)));
    } else {
      if (r.ok) aplicar(k, r.juke);
      msg(pl, r.ok ? t.OK_FILA(nomeDe(c)) : t.ERRO_FILA_CHEIA);
    }
    return menuPrincipal(pl, k);
  });
  lista.botao(t.BOTAO_FAVORITAR(R.ehFavorita(bib, c)), "textures/ui/heart_new", (pl) => {
    const antes = lerBib(pl);
    gravarBib(pl, R.alternarFavorita(antes, c));
    msg(pl, R.ehFavorita(antes, c) ? t.OK_DESFAVORITOU(nomeDe(c)) : t.OK_FAVORITOU(nomeDe(c)));
    return menuFaixa(pl, k, c);
  });
  lista.botao(t.BOTAO_NA_PLAYLIST, "textures/ui/icon_recipe_equipment", (pl) => escolherPlaylist(pl, k, c));
  lista.voltar((pl) => menuFaixas(pl, k, "todas"));
  await lista.abrir(p);
}

/** @param {Player} p @param {string} k @param {string} c */
async function escolherPlaylist(p, k, c) {
  const bib = lerBib(p);
  const lista = new Lista(t.ESCOLHA_PLAYLIST).texto(bib.playlists.length ? "" : t.SEM_PLAYLIST_PARA_ADD);
  bib.playlists.forEach((pl, i) => {
    lista.botao(t.PLAYLIST_BOTAO(pl.nome, pl.faixas.length), "textures/ui/icon_recipe_equipment", (jog) => {
      const r = R.adicionarNaPlaylist(lerBib(jog), i, c);
      if (r.ok) gravarBib(jog, r.bib);
      msg(jog, r.ok ? t.OK_NA_PLAYLIST : t.ERRO_PLAYLIST[/** @type {keyof typeof t.ERRO_PLAYLIST} */ (r.motivo)] ?? t.ERRO_PLAYLIST.limite);
      return menuFaixa(jog, k, c);
    });
  });
  lista.voltar((pl) => menuFaixa(pl, k, c));
  await lista.abrir(p);
}

/** @param {Player} p @param {string} k */
async function menuFila(p, k) {
  const e = jukes.get(k);
  if (!e) return;
  const j = e.juke;
  const lista = new Lista(t.FILA_TITULO).texto(j.fila.length ? t.FILA_AJUDA : t.FILA_VAZIA);
  j.fila.forEach((c, i) => {
    lista.botao(`§7${i + 1}. §f${nomeDe(c)}`, "textures/ui/icon_recipe_item", (pl) => {
      aplicar(k, R.tirarDaFila(e.juke, i));
      return menuFila(pl, k);
    });
  });
  if (j.fila.length) {
    lista.botao(t.BOTAO_LIMPAR_FILA, "textures/ui/trash", (pl) => {
      aplicar(k, R.limparFila(e.juke));
      return menuFila(pl, k);
    });
  }
  lista.voltar((pl) => menuPrincipal(pl, k));
  await lista.abrir(p);
}

/** Coloca várias faixas na fila e começa a tocar se estiver parado. @param {Player} p @param {string} k @param {string[]} chaves */
function enfileirarEComecar(p, k, chaves) {
  const e = jukes.get(k);
  if (!e) return;
  const ok = R.soLiberadas(chaves, liberadas(p));
  if (!ok.length) return msg(p, t.ERRO_SEM_LIBERADAS);
  const r = R.enfileirarVarias(e.juke, ok);
  let juke = r.juke;
  let tocar = "";
  if (!juke.tocando) {
    const prox = R.proxima(juke);
    if (prox.proxima) {
      juke = R.tocarAgora(prox.juke, prox.proxima, Date.now(), duracaoMs(prox.proxima));
      tocar = prox.proxima;
    }
  }
  aplicar(k, juke, tocar);
  msg(p, t.OK_FILA_VARIAS(r.entraram, r.sobraram));
}

/** @param {Player} p @param {string} k */
async function menuPlaylists(p, k) {
  const bib = lerBib(p);
  const lista = new Lista(t.PLAYLISTS_TITULO).texto(bib.playlists.length ? "" : t.PLAYLISTS_VAZIA);
  bib.playlists.forEach((pl, i) => lista.botao(t.PLAYLIST_BOTAO(pl.nome, pl.faixas.length), "textures/ui/icon_recipe_equipment", (jog) => menuPlaylist(jog, k, i)));
  lista.botao(t.BOTAO_NOVA_PLAYLIST, "textures/ui/color_plus", async (jog) => {
    const f = new ModalFormData().title(t.MODAL_NOVA_TITULO).textField(t.MODAL_NOVA_CAMPO, t.MODAL_NOVA_DICA);
    const r = /** @type {import("@minecraft/server-ui").ModalFormResponse | undefined} */ (await mostrar(jog, f));
    if (r && !r.canceled) {
      const nova = R.criarPlaylist(lerBib(jog), String(r.formValues?.[0] ?? ""));
      if (nova.ok) {
        gravarBib(jog, nova.bib);
        msg(jog, t.OK_PLAYLIST_CRIADA(nova.bib.playlists[nova.bib.playlists.length - 1].nome));
        return menuPlaylist(jog, k, nova.bib.playlists.length - 1);
      }
      msg(jog, t.ERRO_PLAYLIST[/** @type {keyof typeof t.ERRO_PLAYLIST} */ (nova.motivo)]);
    }
    return menuPlaylists(jog, k);
  });
  lista.voltar((pl) => menuPrincipal(pl, k));
  await lista.abrir(p);
}

/** @param {Player} p @param {string} k @param {number} i */
async function menuPlaylist(p, k, i) {
  const bib = lerBib(p);
  const pl = bib.playlists[i];
  if (!pl) return menuPlaylists(p, k);
  const lista = new Lista(pl.nome).texto(pl.faixas.length ? t.PLAYLIST_AJUDA : t.PLAYLIST_SEM_FAIXAS);
  if (pl.faixas.length) {
    lista.botao(t.BOTAO_TOCAR_PLAYLIST, "textures/ui/icon_recipe_item", (jog) => {
      enfileirarEComecar(jog, k, lerBib(jog).playlists[i]?.faixas ?? []);
      return menuPrincipal(jog, k);
    });
  }
  lista.botao(t.BOTAO_ADD_FAIXA, "textures/ui/color_plus", (jog) => menuFaixas(jog, k, "playlist-add", i));
  pl.faixas.forEach((c) => {
    lista.botao(`§f${nomeDe(c)} §8(tirar)`, "textures/ui/icon_recipe_item", (jog) => {
      gravarBib(jog, R.tirarDaPlaylist(lerBib(jog), i, c));
      return menuPlaylist(jog, k, i);
    });
  });
  lista.botao(t.BOTAO_APAGAR_PLAYLIST, "textures/ui/trash", (jog) => {
    gravarBib(jog, R.apagarPlaylist(lerBib(jog), i));
    msg(jog, t.OK_APAGADA);
    return menuPlaylists(jog, k);
  });
  lista.voltar((jog) => menuPlaylists(jog, k));
  await lista.abrir(p);
}

/** @param {Player} p @param {string} k */
async function menuFavoritas(p, k) {
  const libs = new Set(liberadas(p));
  const favs = lerBib(p).favoritas.filter((c) => libs.has(c));
  const lista = new Lista(t.FAVORITAS_TITULO).texto(favs.length ? "" : t.FAVORITAS_VAZIA);
  if (favs.length) {
    lista.botao(t.BOTAO_TOCAR_FAVORITAS, "textures/ui/icon_recipe_item", (jog) => {
      enfileirarEComecar(jog, k, favs);
      return menuPrincipal(jog, k);
    });
  }
  for (const c of favs) lista.botao(`§c♥ §f${nomeDe(c)}`, "textures/ui/heart_new", (jog) => menuFaixa(jog, k, c));
  lista.voltar((jog) => menuPrincipal(jog, k));
  await lista.abrir(p);
}

// ---------------------------------------------------------------- bloco: interação, colocar, quebrar
/** Chave da jukebox pelo bloco de baixo. @param {Dimension} dim @param {{ x: number, y: number, z: number }} l */
const chaveDe = (dim, l) => `${dim.id}|${l.x}|${l.y}|${l.z}`;

world.beforeEvents.playerInteractWithBlock.subscribe((ev) => {
  const id = ev.block.typeId;
  if (id !== BAIXO && id !== TOPO) return;
  ev.cancel = true;
  if (!ev.isFirstEvent) return;
  const player = ev.player;
  const dim = ev.block.dimension;
  const l = ev.block.location;
  const base = { x: l.x, y: id === TOPO ? l.y - 1 : l.y, z: l.z };
  system.run(() => {
    try {
      if (!player.isValid) return;
      const k = chaveDe(dim, base);
      if (!jukes.has(k)) jukes.set(k, { juke: R.novoJuke(), dim, ...base });
      menuPrincipal(player, k);
    } catch (e) {
      registrarErro("Jukebox: abrir", e);
    }
  });
});

// Ao colocar a parte de baixo, o script coloca a de cima (se não houver espaço, devolve a jukebox).
world.afterEvents.playerPlaceBlock.subscribe((ev) => {
  try {
    if (ev.block.typeId !== BAIXO) return;
    const acima = ev.block.above();
    const dir0 = ev.block.permutation.getState("minecraft:cardinal_direction");
    // a frente fica virada para quem colocou (o estado guarda para onde a pessoa olha)
    const dir = typeof dir0 === "string" ? oposta(dir0) : dir0;
    if (acima && acima.isAir) {
      if (typeof dir === "string") ev.block.setPermutation(ev.block.permutation.withState("minecraft:cardinal_direction", /** @type {any} */ (dir)));
      acima.setPermutation(BlockPermutation.resolve(TOPO, typeof dir === "string" ? { "minecraft:cardinal_direction": dir } : {}));
    } else {
      ev.block.setType("minecraft:air");
      ev.block.dimension.spawnItem(new ItemStack(BAIXO, 1), ev.block.location);
      msg(ev.player, "§cA jukebox precisa de 2 blocos de altura livres.");
    }
  } catch (e) {
    registrarErro("Jukebox: colocar", e);
  }
});

// Quebrar uma das partes remove a outra e para a música (a jukebox volta pelo bloco de baixo ou pela tabela de saque do de cima).
world.afterEvents.playerBreakBlock.subscribe((ev) => {
  try {
    const id = ev.brokenBlockPermutation.type.id;
    if (id !== BAIXO && id !== TOPO) return;
    const l = ev.block.location;
    const dim = ev.block.dimension;
    const outro = dim.getBlock({ x: l.x, y: id === BAIXO ? l.y + 1 : l.y - 1, z: l.z });
    if (outro && outro.typeId === (id === BAIXO ? TOPO : BAIXO)) outro.setType("minecraft:air");
    const base = { x: l.x, y: id === TOPO ? l.y - 1 : l.y, z: l.z };
    const k = chaveDe(dim, base);
    const e = jukes.get(k);
    if (e) {
      if (e.juke.tocando) pararSom(e, e.juke.tocando.chave);
      jukes.delete(k);
      ouvintes.delete(k);
    }
  } catch (e) {
    registrarErro("Jukebox: quebrar", e);
  }
});

// ---------------------------------------------------------------- relógio: passa para a próxima faixa
system.runInterval(() => {
  try {
    const agora = Date.now();
    for (const [k, e] of [...jukes]) {
      if (e.juke.lobby) {
        // a jukebox de lobby some se o bloco foi removido; recomeça a lista toda quando nada toca e há gente perto
        let bloco;
        try {
          bloco = e.dim.getBlock({ x: e.x, y: e.y, z: e.z });
        } catch {
          bloco = undefined; // trecho do mundo descarregado: tenta de novo depois
        }
        if (bloco && bloco.typeId !== BAIXO) {
          jukes.delete(k);
          salvarLobby();
          continue;
        }
        if (!bloco) continue;
      }
      if (e.juke.lobby) sincronizarLobby(k, e); // entra/sai gente: o som acompanha o raio
      if (!e.juke.tocando) {
        if (e.juke.lobby && e.dim.getPlayers({ location: { x: e.x, y: e.y, z: e.z }, maxDistance: R.alcance(e.juke) }).length) {
          const rl = R.reabastecerLobby(e.juke, DISCOS.map((d) => d.chave), agora, duracaoMs);
          if (rl.tocar) aplicar(k, rl.juke, rl.tocar);
        }
        continue;
      }
      const r = R.passo(e.juke, agora, duracaoMs);
      if (r.juke !== e.juke) aplicar(k, r.juke, r.tocar);
    }
  } catch (err) {
    registrarErro("Jukebox: relógio", err);
  }
}, PASSO_TICKS);
