// @ts-check
// Vira para o jogador a frente de cada bloco com frente (ver orientacao_regras.js) no momento em que ele é colocado.
// Só vale para o que o jogador coloca: o que já existe no mundo e o que as estruturas colocam não muda. A jukebox faz o próprio acerto (jukebox.js).
import { world } from "@minecraft/server";
import { registrarErro } from "../core/util.js";
import { oposta, temFrente } from "./orientacao_regras.js";

world.afterEvents.playerPlaceBlock.subscribe((ev) => {
  try {
    const b = ev.block;
    if (!temFrente(b.typeId) || b.typeId === "vulpus:jukebox_baixo") return;
    const dir = b.permutation.getState("minecraft:cardinal_direction");
    if (typeof dir !== "string") return;
    b.setPermutation(b.permutation.withState("minecraft:cardinal_direction", /** @type {any} */ (oposta(dir))));
  } catch (e) {
    registrarErro("Orientação do bloco", e);
  }
});
