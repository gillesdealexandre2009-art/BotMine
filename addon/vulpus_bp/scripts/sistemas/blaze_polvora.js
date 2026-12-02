// @ts-check
// Blaze solta Pólvora: depois de morto POR UM JOGADOR no Nether, tem `blazePolvoraPct`% (padrão 40) de chance de largar 1 Pólvora, além do que o jogo já
// solta. Só 1 unidade por Blaze e só com jogador envolvido (Blaze morto por lava, queda ou outro mob não solta): a Pólvora fica no ritmo do Blaze, sem
// explodir a economia. 0 desliga. Configuração: Staff > Mundo e locais > Drops.
import { ItemStack, Player, world } from "@minecraft/server";
import { config } from "../core/db.js";
import { registrarErro } from "../core/util.js";
import { sortear } from "../core/drops_regras.js";

world.afterEvents.entityDie.subscribe(({ deadEntity, damageSource }) => {
  try {
    if (deadEntity.typeId !== "minecraft:blaze") return;
    if (!(damageSource.damagingEntity instanceof Player)) return;
    if (!sortear(Number(config().blazePolvoraPct), Math.random)) return;
    deadEntity.dimension.spawnItem(new ItemStack("minecraft:gunpowder", 1), deadEntity.location);
  } catch (e) {
    registrarErro("Blaze: pólvora", e);
  }
});
