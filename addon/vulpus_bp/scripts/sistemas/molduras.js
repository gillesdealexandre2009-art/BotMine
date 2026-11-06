// @ts-check
// Molduras da VULPUS (entidade `vulpus:moldura`): a invisível (todos) e as 12 Kitsune com borda no tema de cada bandeira.
// - Usar o item numa PAREDE (lado de um bloco) prende a moldura ali. Vazia, a invisível mostra só um contorno fraquinho; com item, só o item.
// - Clicar com um item na mão põe o item dentro (se já tem, troca); clicar de mão vazia tira o item de volta.
// - Bater na moldura recolhe tudo (a moldura e o item voltam para as suas mãos, ou caem no chão).
// - Respeita as bases de clã e o lobby como qualquer construção. Quem não pode usar o item (Kitsune) não chega a ter a moldura Kitsune
//   (loja_decor.js limpa do inventário, igual aos blocos decorativos).
// A arte, os estilos e o catálogo vêm de tools/gerar_molduras.py.
import { EquipmentSlot, GameMode, ItemStack, Player, system, world } from "@minecraft/server";
import { msg, registrarErro, som } from "../core/util.js";
import { ID_INVISIVEL, MOLDURAS } from "../textos/loja_molduras.js";
import { bloqueio } from "./cla_terreno.js";
import { dentro as noLobby } from "./lobby.js";

/** @typedef {import("@minecraft/server").Entity} Entity */

const TIPO = "vulpus:moldura";
/** id do item -> índice do estilo (0 = invisível). */
const ESTILO_DO_ITEM = new Map([[ID_INVISIVEL, 0], ...MOLDURAS.map((m) => /** @type {[string, number]} */ ([m.id, m.estilo]))]);
const ITEM_DO_ESTILO = new Map([[0, ID_INVISIVEL], ...MOLDURAS.map((m) => /** @type {[number, string]} */ ([m.estilo, m.id]))]);

/** Direção do lado do bloco em que se clicou -> [dx, dz, giro (graus) para a moldura olhar para fora]. */
const LADOS = /** @type {Record<string, [number, number, number]>} */ ({
  North: [0, -1, 180],
  South: [0, 1, 0],
  East: [1, 0, 270],
  West: [-1, 0, 90],
});
/** Distância da parede (blocos): a moldura fica colada, na frente da face. */
const COLADA = 0.46;

const mensagens = {
  parede: "§7A moldura só prende em parede (lado de um bloco).",
  protegido: "§cEsse lugar é protegido.",
  ocupado: "§7Já tem uma moldura aí.",
  tirou: "§7Item guardado de volta.",
};

/** @param {import("@minecraft/server").Player} p @param {import("@minecraft/server").Dimension} dim @param {{ x: number, y: number, z: number }} pos */
function protegido(p, dim, pos) {
  try {
    if (noLobby(dim.id, pos)) return true;
    return !!bloqueio(p, dim.id, pos, "construir");
  } catch {
    return true;
  }
}

/** @param {Entity} e */
const estiloDe = (e) => Number(e.getProperty("vulpus:estilo") ?? 0);

/** @param {Entity} e @returns {ItemStack | undefined} */
function itemDe(e) {
  try {
    return e.getComponent("minecraft:equippable")?.getEquipment(EquipmentSlot.Mainhand);
  } catch {
    return undefined;
  }
}

/** @param {Entity} e @param {ItemStack | undefined} item */
function guardar(e, item) {
  e.getComponent("minecraft:equippable")?.setEquipment(EquipmentSlot.Mainhand, item);
  e.setProperty("vulpus:vazia", !item);
}

/** Devolve o item (ao inventário; o que não couber cai no chão). @param {Player} p @param {ItemStack} item */
function devolver(p, item) {
  const sobra = p.getComponent("minecraft:inventory")?.container?.addItem(item);
  if (sobra) p.dimension.spawnItem(sobra, p.location);
}

/** @param {Player} p */
const naMao = (p) => p.getComponent("minecraft:equippable")?.getEquipment(EquipmentSlot.Mainhand);

/** Gasta 1 do que está na mão (o criativo não gasta). @param {Player} p */
function gastarDaMao(p) {
  if (p.getGameMode() === GameMode.Creative) return;
  const eq = p.getComponent("minecraft:equippable");
  const it = eq?.getEquipment(EquipmentSlot.Mainhand);
  if (!eq || !it) return;
  if (it.amount <= 1) eq.setEquipment(EquipmentSlot.Mainhand, undefined);
  else {
    it.amount -= 1;
    eq.setEquipment(EquipmentSlot.Mainhand, it);
  }
}

// ───────────────────────────── colocar
world.beforeEvents.playerInteractWithBlock.subscribe((ev) => {
  const estilo = ev.itemStack ? ESTILO_DO_ITEM.get(ev.itemStack.typeId) : undefined;
  if (estilo === undefined) return;
  ev.cancel = true; // o item não é bloco: nada de colocar por cima
  const { player, block, blockFace } = ev;
  const lado = LADOS[String(blockFace)];
  const loc = block.location;
  const dim = block.dimension;
  system.run(() => {
    try {
      if (!player.isValid) return;
      if (!lado) return msg(player, mensagens.parede);
      const [dx, dz, giro] = lado;
      const pos = { x: loc.x + 0.5 + dx * COLADA, y: loc.y, z: loc.z + 0.5 + dz * COLADA };
      if (protegido(player, dim, { x: loc.x + dx, y: loc.y, z: loc.z + dz })) return msg(player, mensagens.protegido);
      for (const e of dim.getEntities({ type: TIPO, location: pos, maxDistance: 0.6 })) if (e.isValid) return msg(player, mensagens.ocupado);
      const moldura = dim.spawnEntity(TIPO, pos);
      moldura.setProperty("vulpus:estilo", estilo);
      moldura.setProperty("vulpus:vazia", true);
      moldura.setRotation({ x: 0, y: giro });
      gastarDaMao(player);
      som(player, "dig.wood", { volume: 0.8, pitch: 1.2 });
    } catch (e) {
      registrarErro("Molduras: colocar", e);
    }
  });
});

// ───────────────────────────── pôr e tirar o item
world.beforeEvents.playerInteractWithEntity.subscribe((ev) => {
  if (ev.target.typeId !== TIPO) return;
  ev.cancel = true;
  const { player, target } = ev;
  system.run(() => {
    try {
      if (!player.isValid || !target.isValid) return;
      if (protegido(player, target.dimension, target.location)) return msg(player, mensagens.protegido);
      const mao = naMao(player);
      const dentro = itemDe(target);
      if (mao && ESTILO_DO_ITEM.has(mao.typeId)) return; // moldura na mão não vira item da moldura
      if (mao) {
        const um = mao.clone();
        um.amount = 1;
        guardar(target, um);
        gastarDaMao(player);
        if (dentro) devolver(player, dentro); // trocou: o de antes volta para a pessoa
        som(player, "random.pop", { volume: 0.6, pitch: 1.3 });
      } else if (dentro) {
        guardar(target, undefined);
        devolver(player, dentro);
        msg(player, mensagens.tirou);
      }
    } catch (e) {
      registrarErro("Molduras: item", e);
    }
  });
});

// ───────────────────────────── recolher
world.afterEvents.entityHitEntity.subscribe(({ damagingEntity, hitEntity }) => {
  try {
    if (hitEntity.typeId !== TIPO || !(damagingEntity instanceof Player)) return;
    const p = damagingEntity;
    if (protegido(p, hitEntity.dimension, hitEntity.location)) return msg(p, mensagens.protegido);
    const dentro = itemDe(hitEntity);
    const item = ITEM_DO_ESTILO.get(estiloDe(hitEntity)) ?? ID_INVISIVEL;
    const loc = hitEntity.location;
    const dim = hitEntity.dimension;
    hitEntity.remove();
    if (dentro) dim.spawnItem(dentro, loc);
    if (p.getGameMode() !== GameMode.Creative) dim.spawnItem(new ItemStack(item, 1), loc);
    som(p, "dig.wood", { volume: 0.7, pitch: 0.9 });
  } catch (e) {
    registrarErro("Molduras: recolher", e);
  }
});

// moldura sem parede (o bloco foi quebrado): cai como item com o que tinha dentro
system.runInterval(() => {
  try {
    for (const nome of ["minecraft:overworld", "minecraft:nether", "minecraft:the_end"]) {
      const dim = world.getDimension(nome);
      for (const e of dim.getEntities({ type: TIPO })) {
        if (!e.isValid) continue;
        const rot = e.getRotation().y;
        const lado = Object.values(LADOS).find((l) => Math.abs(((rot - l[2] + 540) % 360) - 180) < 1);
        if (!lado) continue;
        const l = e.location;
        const parede = dim.getBlock({ x: Math.floor(l.x - lado[0] * COLADA * 1.1), y: Math.floor(l.y), z: Math.floor(l.z - lado[1] * COLADA * 1.1) });
        if (!parede || !parede.isAir) continue;
        const dentro = itemDe(e);
        const item = ITEM_DO_ESTILO.get(estiloDe(e)) ?? ID_INVISIVEL;
        e.remove();
        if (dentro) dim.spawnItem(dentro, l);
        dim.spawnItem(new ItemStack(item, 1), l);
      }
    }
  } catch (e) {
    registrarErro("Molduras: varredura", e);
  }
}, 100);

