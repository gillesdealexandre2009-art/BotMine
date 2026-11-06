// @ts-check
// Booster do servidor (quem impulsiona o Discord): só cosmético e conforto, nada de vantagem em combate ou economia.
// O bot diz na soma do vínculo (`booster: true/false`); aqui vira a tag `vulpus:booster`, que o chat usa para o selo rosa (✦),
// as casas (+2 em casas.js) e a entrada com efeito. A Moldura Booster fica na loja decorativa, só para quem tem a tag.
import { system, world } from "@minecraft/server";
import { TAG_BOOSTER } from "../config.js";
import { porId } from "../core/jogadores.js";
import { msg, registrarErro, som } from "../core/util.js";
import { avisarMudanca } from "./kitsune.js";

/** @typedef {import("@minecraft/server").Player} Player */

/** É Booster agora? @param {Player} p */
export const ehBooster = (p) => p.hasTag(TAG_BOOSTER);

/**
 * O bot mandou como está o boost da pessoa. Liga ou desliga a tag e avisa só quando mudou.
 * @param {string} id @param {boolean} ativo
 */
export function receberBooster(id, ativo) {
  try {
    const p = porId(id);
    if (!p || !p.isValid || p.hasTag(TAG_BOOSTER) === ativo) return;
    if (ativo) {
      p.addTag(TAG_BOOSTER);
      avisarMudanca(p); // refaz as tags do chat (cor da mensagem quartzo, cores do nome)
      msg(p, "§d✦ Obrigada por impulsionar a toca! §7Você ganhou o selo Booster no chat, +2 casas, a Moldura Booster, cores animadas, a bandeira Booster e a frase de chegada. Abra o §fCantinho Booster§d em /vulpus:booster (ou em Ajustes).");
      brilho(p);
    } else {
      p.removeTag(TAG_BOOSTER);
      avisarMudanca(p);
      msg(p, "§7O seu boost acabou, então o selo Booster saiu. Obrigada por ter ajudado a toca 🦊");
    }
  } catch (e) {
    registrarErro("Booster: aplicar", e);
  }
}

/** Efeito de chegada: anel de partículas rosa e um som suave. @param {Player} p */
function brilho(p) {
  try {
    const l = p.location;
    for (let i = 0; i < 16; i++) {
      const a = (Math.PI * 2 * i) / 16;
      p.dimension.spawnParticle("minecraft:heart_particle", { x: l.x + Math.cos(a) * 1.2, y: l.y + 0.3 + (i % 4) * 0.35, z: l.z + Math.sin(a) * 1.2 });
    }
    som(p, "random.levelup", { volume: 0.5, pitch: 1.4 });
  } catch (e) {
    registrarErro("Booster: brilho", e);
  }
}

// ao entrar no servidor, quem é Booster chega com o brilho (o aviso do chat fica por conta da boas-vindas)
world.afterEvents.playerSpawn.subscribe(({ player, initialSpawn }) => {
  if (initialSpawn) system.runTimeout(() => player.isValid && ehBooster(player) && brilho(player), 100);
});
