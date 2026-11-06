// @ts-check
// Sentar nos blocos decorativos (banco de jardim, almofadas, tatame e tapetes): clicar com a mão (sem agachar) cria um assento
// invisível (vulpus:assento_decor) e a pessoa monta nele, virada para a FRENTE do bloco. Agachar levanta. Agachado, o clique
// funciona normal (dá para colocar bloco em cima). O assento some sozinho quando ninguém está nele ou o bloco é quebrado.
// Entidade própria, e não a vulpus:assento das mesas: o mesas.js apaga todo "vulpus:assento" que não é de uma mesa.
import { Player, system, world } from "@minecraft/server";
import { erro, registrarErro, som } from "../core/util.js";
import * as textos from "../textos/loja_decor.js";

/** @typedef {import("@minecraft/server").Block} Block */
/** @typedef {import("@minecraft/server").Entity} Entity */

const ENTIDADE = "vulpus:assento_decor";
const TAG = "vulpus_sentar_";
/** Mesmo ajuste das mesas (mesasAssentoAlturaCm): o assento fica 25 cm abaixo da superfície para a pessoa não ficar "no ar". */
const AJUSTE_Y = -0.25;
const PASSO_FAXINA = 20;
/** Um assento recém-criado ainda pode estar sem ninguém por um instante: só some depois disto (ticks). */
const CARENCIA = 40;
const DIMENSOES = ["minecraft:overworld", "minecraft:nether", "minecraft:the_end"];

/** Altura da superfície onde se senta, em blocos, a partir da base do bloco. @type {Record<string, number>} */
const SENTAVEIS = {
  "vulpus:decor_banco_jardim": 6.5 / 16,
  "vulpus:decor_banco_praca": 9 / 16,
  "vulpus:decor_almofada_rosa": 2.5 / 16,
  "vulpus:decor_almofada_lilas": 2.5 / 16,
  "vulpus:decor_almofada_laranja": 2.5 / 16,
  "vulpus:decor_tatame": 1 / 16,
  "vulpus:decor_tapete_ondas": 1 / 16,
  "vulpus:decor_tapete_sakura": 1 / 16,
};

/** Para onde a pessoa olha (yaw do Minecraft) quando a frente do bloco aponta para cada direção. */
const YAW = { south: 0, west: 90, north: 180, east: -90 };

/** @type {Map<string, number>} entidade -> tick em que foi criada nesta sessão */
const nascidos = new Map();

/** @param {string} dim @param {number} x @param {number} y @param {number} z */
const tagDe = (dim, x, y, z) => `${TAG}${dim}|${x}|${y}|${z}`;

/**
 * @param {Player} player
 * @param {Block} block
 */
function sentar(player, block) {
  try {
    const topo = SENTAVEIS[block.typeId];
    if (topo === undefined || !player.isValid) return;
    if (player.getComponent("minecraft:riding")?.entityRidingOn) return; // já está montado/sentado
    const dim = block.dimension;
    const tag = tagDe(dim.id, block.x, block.y, block.z);
    let seat = dim.getEntities({ type: ENTIDADE, tags: [tag] })[0];
    if (seat && (seat.getComponent("minecraft:rideable")?.getRiders().length ?? 0) > 0) {
      erro(player, textos.ASSENTO_OCUPADO);
      return;
    }
    const frente = String(block.permutation.getState("minecraft:cardinal_direction") ?? "north");
    const yaw = YAW[/** @type {keyof typeof YAW} */ (frente)] ?? 180;
    if (!seat) {
      seat = dim.spawnEntity(ENTIDADE, { x: block.x + 0.5, y: block.y + topo + AJUSTE_Y, z: block.z + 0.5 });
      seat.addTag(tag);
    }
    seat.setRotation({ x: 0, y: yaw });
    nascidos.set(seat.id, system.currentTick);
    if (!seat.getComponent("minecraft:rideable")?.addRider(player)) {
      seat.remove();
      erro(player, textos.NAO_SENTOU);
      return;
    }
    player.setRotation({ x: 0, y: yaw });
    player.sendMessage(textos.SENTOU);
    som(player, "random.click", { pitch: 1.2, volume: 0.5 });
  } catch (e) {
    registrarErro("Sentar nos blocos decorativos", e);
  }
}

world.beforeEvents.playerInteractWithBlock.subscribe((ev) => {
  if (!ev.isFirstEvent || ev.player.isSneaking || SENTAVEIS[ev.block.typeId] === undefined) return;
  ev.cancel = true;
  const { player, block } = ev;
  system.run(() => sentar(player, block));
});

/** Tira o assento de quem já levantou ou cujo bloco foi quebrado. */
system.runInterval(() => {
  try {
    const agora = system.currentTick;
    for (const dimId of DIMENSOES) {
      for (const seat of world.getDimension(dimId).getEntities({ type: ENTIDADE })) {
        const tag = seat.getTags().find((t) => t.startsWith(TAG));
        const partes = tag ? tag.slice(TAG.length).split("|") : [];
        const bloco = partes.length === 4 ? seat.dimension.getBlock({ x: Number(partes[1]), y: Number(partes[2]), z: Number(partes[3]) }) : undefined;
        const semBloco = !bloco || SENTAVEIS[bloco.typeId] === undefined;
        const vazio = (seat.getComponent("minecraft:rideable")?.getRiders().length ?? 0) === 0;
        const desde = nascidos.get(seat.id);
        const velho = desde === undefined || agora - desde > CARENCIA;
        if (semBloco || (vazio && velho)) {
          nascidos.delete(seat.id);
          seat.remove();
        }
      }
    }
  } catch (e) {
    registrarErro("Faxina dos assentos decorativos", e);
  }
}, PASSO_FAXINA);
