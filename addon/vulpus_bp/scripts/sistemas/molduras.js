// @ts-check
// Molduras da VULPUS. A moldura é a NATIVA do jogo (`minecraft:frame`): ela guarda e desenha o item, gira ao clicar, solta o que tem dentro e
// tem a seleção, o funil e o comparador de sempre. A loja continua vendendo os mesmos itens (`vulpus:moldura_<estilo>`): ao COLOCAR, o bloco
// vira a moldura nativa e ganha por cima uma "pele" (entidade fina `vulpus:moldura_pele_<face>`) com a borda e o fundo do tema. A invisível
// vira `minecraft:glow_frame` (o resource pack a esconde, o item continua aparecendo) com uma pele-marcador transparente (estilo 0).
// Ao quebrar, a pele some e o item do jogo vira o item da VULPUS. Molduras antigas (blocos `vulpus:moldura_*` com a entidade de exibição)
// são convertidas quando alguém clica nelas ou quando a varredura as encontra, e o item que estava dentro é solto.
// A moldura comum do jogo (sem pele) nunca é tocada, só protegida nas áreas protegidas.
import { GameMode, ItemStack, system, world } from "@minecraft/server";
import { apoioDe, comandoDeColocar, ehNativa, entidadeDaPele, mapasDeEstilo, posicaoDaPele, tagDaPele, TIPOS_DE_PELE } from "../core/moldura_nativa.js";
import { ehStaff } from "../core/permissoes.js";
import { msg, registrarErro, som } from "../core/util.js";
import { ID_INVISIVEL, MOLDURAS } from "../textos/loja_molduras.js";
import { bloqueio } from "./cla_terreno.js";
import { dentro as noLobby } from "./lobby.js";

/** @typedef {import("@minecraft/server").Block} Block */
/** @typedef {import("@minecraft/server").Dimension} Dimension */
/** @typedef {import("@minecraft/server").Entity} Entity */
/** @typedef {import("@minecraft/server").Player} Player */

/** Entidade de exibição do sistema antigo (guardava o item); só é lida para soltar o que estiver dentro. */
const EXIBIDOR = "vulpus:moldura_item";
const { idParaEstilo: LEGADOS, estiloParaId: ITEM_DO_ESTILO } = mapasDeEstilo(MOLDURAS, ID_INVISIVEL);
const DIMENSOES = ["minecraft:overworld", "minecraft:nether", "minecraft:the_end"];

const mensagens = {
  protegido: "§cEsse lugar é protegido.",
  suporte: "§7A moldura precisa de um bloco para ficar presa.",
  atualizada: "§7Moldura atualizada para a nova versão. Clique de novo para usar.",
};

/** @param {{ x: number, y: number, z: number }} l */
const centro = (l) => ({ x: Math.floor(l.x) + 0.5, y: Math.floor(l.y) + 0.5, z: Math.floor(l.z) + 0.5 });

/** Face em que a moldura está presa (a face clicada). @param {Block} b */
const faceDe = (b) => String(b.permutation.getState("minecraft:block_face") ?? "north");

/** Esse lugar é protegido para esta pessoa? A staff e o dono mexem em qualquer lugar. @param {Player} p @param {Dimension} dim @param {{ x: number, y: number, z: number }} pos */
function protegido(p, dim, pos) {
  try {
    if (ehStaff(p)) return false;
    if (noLobby(dim.id, pos)) return true;
    return !!bloqueio(p, dim.id, pos, "construir");
  } catch (e) {
    registrarErro("Molduras: proteção", e);
    return true; // na dúvida, protege
  }
}

// ───────────────────────────── a pele (a camada visual por cima da moldura nativa)
/** As peles de uma moldura. @param {Dimension} dim @param {{ x: number, y: number, z: number }} pos @returns {Entity[]} */
function peles(dim, pos) {
  const tag = tagDaPele(dim.id, pos.x, pos.y, pos.z);
  return dim.getEntities({ tags: [tag], location: centro(pos), maxDistance: 1.5 }).filter((e) => e.isValid && TIPOS_DE_PELE.includes(e.typeId));
}

/**
 * Troca o bloco da VULPUS pela moldura nativa e põe a pele do estilo (a invisível ganha só o marcador transparente).
 * @param {Block} block o bloco `vulpus:moldura_*` @param {number} estilo 0 = invisível, 1..13 = peles
 */
export function converter(block, estilo) {
  const dim = block.dimension;
  const pos = block.location;
  const face = faceDe(block);
  const comando = comandoDeColocar(pos.x, pos.y, pos.z, estilo, face);
  if (!comando) throw new Error(`face desconhecida: ${face}`);
  for (const antiga of peles(dim, pos)) antiga.remove();
  dim.runCommand(comando); // o comando monta também a moldura (bloco + o que o jogo guarda nela), como se fosse a do jogo
  const onde = posicaoDaPele(pos, face);
  if (!onde) throw new Error(`face desconhecida: ${face}`);
  const pele = dim.spawnEntity(entidadeDaPele(face), onde); // no fundo da moldura nativa; a geometria da pele é centrada nele
  pele.setProperty("vulpus:pele", estilo);
  pele.addTag(tagDaPele(dim.id, pos.x, pos.y, pos.z));
}

/** O item que a entidade de exibição antiga guardava (cópia exata, do contêiner de 1 espaço). @param {Entity} e @returns {ItemStack | undefined} */
function itemDoExibidor(e) {
  return e.getComponent("minecraft:inventory")?.container?.getItem(0) ?? undefined;
}

/** Solta o item que a entidade de exibição antiga guardava e a remove. @param {Dimension} dim @param {Entity} e */
function soltarExibidor(dim, e) {
  try {
    const dentro = itemDoExibidor(e);
    if (dentro) dim.spawnItem(dentro, e.location); // primeiro solta (dados completos); se falhar, a entidade e o item continuam
    e.getComponent("minecraft:inventory")?.container?.setItem(0, undefined); // já solto: não fica guardado de novo
    e.remove();
  } catch (err) {
    registrarErro("Molduras: soltar exibidor", err);
  }
}

/** Converte uma moldura antiga (bloco da VULPUS) para a nativa, soltando o item da exibição antiga. @param {Block} block */
function converterLegado(block) {
  const estilo = LEGADOS.get(block.typeId);
  if (estilo === undefined) return;
  const dim = block.dimension;
  for (const e of dim.getEntities({ type: EXIBIDOR, location: centro(block.location), maxDistance: 0.6 })) soltarExibidor(dim, e);
  converter(block, estilo);
}

// ───────────────────────────── colocar: confere o apoio e a proteção e converte
world.afterEvents.playerPlaceBlock.subscribe(({ player, block }) => {
  try {
    const estilo = LEGADOS.get(block.typeId);
    if (estilo === undefined) return;
    const face = faceDe(block);
    const apoio = apoioDe(block.location, face);
    const bloco = apoio ? block.dimension.getBlock(apoio) : undefined;
    const semApoio = !bloco || bloco.isAir || bloco.isLiquid;
    const bloqueado = protegido(player, block.dimension, block.location);
    if (semApoio || bloqueado) {
      const id = block.typeId;
      block.setType("minecraft:air");
      if (player.getGameMode() !== GameMode.Creative) block.dimension.spawnItem(new ItemStack(id, 1), centro(block.location));
      msg(player, bloqueado ? mensagens.protegido : mensagens.suporte);
      return;
    }
    converter(block, estilo);
    som(player, "dig.wood", { volume: 0.8, pitch: 1.2 });
  } catch (e) {
    registrarErro("Molduras: colocar", e);
  }
});

// ───────────────────────────── clicar: moldura antiga vira nativa; a nativa respeita as áreas protegidas
world.beforeEvents.playerInteractWithBlock.subscribe((ev) => {
  const { player, block } = ev;
  const id = block.typeId;
  const dim = block.dimension;
  const loc = block.location;
  if (LEGADOS.has(id)) {
    ev.cancel = true;
    system.run(() => {
      try {
        const b = dim.getBlock(loc);
        if (!b || !LEGADOS.has(b.typeId)) return;
        converterLegado(b);
        msg(player, mensagens.atualizada);
      } catch (e) {
        registrarErro("Molduras: converter ao clicar", e);
      }
    });
    return;
  }
  if (ehNativa(id) && protegido(player, dim, loc)) {
    ev.cancel = true;
    system.run(() => msg(player, mensagens.protegido));
  }
});

// ───────────────────────────── quebrar: a pele some e o item do jogo vira o item da VULPUS
/**
 * Troca o item de moldura do jogo que acabou de cair pelo da VULPUS do mesmo estilo.
 * @param {Dimension} dim @param {{ x: number, y: number, z: number }} loc @param {string} idNativo @param {number} estilo
 */
function trocarDrop(dim, loc, idNativo, estilo) {
  const id = ITEM_DO_ESTILO.get(estilo);
  if (!id) return;
  const c = centro(loc);
  for (const e of dim.getEntities({ type: "minecraft:item", location: c, maxDistance: 2 })) {
    if (!e.isValid) continue;
    const pilha = e.getComponent("minecraft:item")?.itemStack;
    if (pilha?.typeId !== idNativo) continue;
    e.remove();
    dim.spawnItem(new ItemStack(id, 1), c);
    return;
  }
}

/** @param {Dimension} dim @param {{ x: number, y: number, z: number }} loc @param {string} idNativo @param {boolean} dropar */
function aoQuebrarNativa(dim, loc, idNativo, dropar) {
  const lista = peles(dim, loc);
  if (lista.length === 0) return; // moldura comum do jogo: intocada
  const estilo = Number(lista[0].getProperty("vulpus:pele") ?? 0);
  for (const p of lista) p.remove();
  if (dropar) system.runTimeout(() => trocarDrop(dim, loc, idNativo, estilo), 2); // o jogo solta o item no instante seguinte
}

world.afterEvents.playerBreakBlock.subscribe(({ block, brokenBlockPermutation, player }) => {
  try {
    const id = brokenBlockPermutation.type.id;
    const dim = block.dimension;
    if (ehNativa(id)) {
      aoQuebrarNativa(dim, block.location, id, player.getGameMode() !== GameMode.Creative);
      return;
    }
    if (LEGADOS.has(id)) {
      for (const e of dim.getEntities({ type: EXIBIDOR, location: centro(block.location), maxDistance: 0.6 })) soltarExibidor(dim, e);
    }
  } catch (e) {
    registrarErro("Molduras: quebrar", e);
  }
});

// ───────────────────────────── varredura: converte as antigas e limpa pele sem moldura
system.runInterval(() => {
  try {
    for (const nome of DIMENSOES) {
      const dim = world.getDimension(nome);
      for (const tipo of TIPOS_DE_PELE) {
        for (const e of dim.getEntities({ type: tipo })) {
          if (!e.isValid) continue;
          const b = dim.getBlock(e.location);
          if (!b || ehNativa(b.typeId)) continue; // bloco ainda não carregado, ou está tudo certo
          const estilo = Number(e.getProperty("vulpus:pele") ?? 0);
          const onde = e.location;
          e.remove(); // a moldura sumiu (explosão, pistão, comando...): a pele não fica solta
          trocarDrop(dim, onde, estilo === 0 ? "minecraft:glow_frame" : "minecraft:frame", estilo);
        }
      }
      for (const e of dim.getEntities({ type: EXIBIDOR })) {
        if (!e.isValid) continue;
        const b = dim.getBlock(e.location);
        if (!b) continue;
        if (LEGADOS.has(b.typeId)) converterLegado(b);
        else soltarExibidor(dim, e); // exibidor sem moldura antiga: solta o item e some
      }
    }
  } catch (e) {
    registrarErro("Molduras: varredura", e);
  }
}, 100);

