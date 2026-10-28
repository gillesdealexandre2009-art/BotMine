// @ts-check
// Anti-dupe NATIVO (da Vulpus, sem pack de terceiros): detectores pequenos e específicos que só juntam EVIDÊNCIA para a equipe.
// Não bloqueiam redstone, hoppers, observers, pistões nem fazendas: a presença deles não é prova de nada. Não punem e não apagam itens.
// Cada detector tem id e versão, nível (indício ou padrão suspeito, nunca "confirmado": só a equipe confirma) e vai como incidente ao Discord.
//
// Pesquisa (out/2026): não há nota oficial confirmando dupes em 1.26.x, e os eventos da API não mostram item movido por hopper nem o
// momento do salvamento do chunk. Por isso só entram aqui sinais que a API realmente observa:
//  • dupe_ilegal_v1   — pilha com quantidade fora de 1..máximo do item (ligado: antiDupeLigado). Baixo risco de falso positivo.
//  • dupe_planta_v1   — pistão estendendo ao lado de planta alta de 2 blocos (EXPERIMENTAL, desligado: antiDupePlantaPistao). Só vale depois de
//                       confirmar num mundo de teste que esse dupe existe nesta versão; até lá é só registro de contexto.
// Detectores que dependem de eventos que a API não entrega (relog, borda de chunk, hopper movendo item) NÃO são implementados: seria falsa proteção.
import { GameMode, system, world } from "@minecraft/server";
import { config } from "../core/db.js";
import { celula, grupoDoAlerta } from "../core/incidentes_regras.js";
import { online } from "../core/jogadores.js";
import { ehStaff } from "../core/permissoes.js";
import { registrarErro } from "../core/util.js";
import { colocacaoRecente } from "./blocos_log.js";
import { enviarAlerta } from "./incidentes_cliente.js";

const PLANTAS_ALTAS = new Set([
  "minecraft:tall_grass",
  "minecraft:large_fern",
  "minecraft:sunflower",
  "minecraft:rose_bush",
  "minecraft:peony",
  "minecraft:lilac",
  "minecraft:tall_seagrass",
]);
const ESPERA_PILHA_MS = 5 * 60 * 1000;
const ESPERA_CELULA_MS = 60 * 1000;
const MAX_VARREDURAS_POR_SEGUNDO = 4;
const RAIO_H = 2;
const RAIO_V = 1;
const RAIO_CONTEXTO = 16;

/** @type {Map<string, number>} */
const ultimaPilha = new Map();
/** @type {Map<string, number>} */
const ultimaCelula = new Map();
let varreduras = 0;
system.runInterval(() => {
  varreduras = 0;
}, 20);

/** Avisa a staff online no chat (curto) além do incidente no Discord. @param {string} texto */
function avisarStaff(texto) {
  for (const p of online()) if (ehStaff(p)) p.sendMessage(texto);
}

// ------------------------------------------------------------------ dupe_ilegal_v1
world.afterEvents.playerInventoryItemChange.subscribe(({ player, itemStack, slot }) => {
  try {
    if (!itemStack || !config().antiDupeLigado) return;
    const max = itemStack.maxAmount;
    const qtd = itemStack.amount;
    if (qtd >= 1 && qtd <= max) return;
    if (player.getGameMode() === GameMode.Spectator) return;
    const chave = `${player.id}|${itemStack.typeId}`;
    const agora = Date.now();
    if (agora - (ultimaPilha.get(chave) ?? 0) < ESPERA_PILHA_MS) return;
    ultimaPilha.set(chave, agora);
    if (ultimaPilha.size > 300) for (const [k, t] of ultimaPilha) if (agora - t > ESPERA_PILHA_MS) ultimaPilha.delete(k);
    const l = player.location;
    const motivo = `Pilha ilegal: ${itemStack.typeId} x${qtd} (máximo ${max})`;
    console.warn(`[Vulpus][AntiDupe] ${player.name} | ${motivo}`);
    avisarStaff(`§6[Anti-dupe? indício] §f${player.name} §7tem ${motivo}. Registrado como incidente: confira antes de decidir.`);
    enviarAlerta({
      origem: "antidupe",
      categoria: "dupe_ilegal",
      alvo: { id: player.id, nome: player.name },
      confianca: "indicio",
      grupo: grupoDoAlerta("dupe_ilegal", player.id, agora),
      motivo,
      contexto: { dim: player.dimension.id, x: Math.floor(l.x), y: Math.floor(l.y), z: Math.floor(l.z) },
      dados: { regra: "dupe_ilegal_v1", item: itemStack.typeId, quantidade: qtd, maximo: max, slot, modo: String(player.getGameMode()) },
    });
  } catch (e) {
    registrarErro("AntiDupe: pilha", e);
  }
});

// ------------------------------------------------------------------ dupe_planta_v1 (experimental)
world.afterEvents.pistonActivate.subscribe(({ block, dimension, isExpanding }) => {
  try {
    if (!isExpanding || !config().antiDupePlantaPistao) return;
    if (dimension.id.startsWith("vulpus:")) return;
    if (varreduras >= MAX_VARREDURAS_POR_SEGUNDO) return;
    const l = block.location;
    const cel = celula(dimension.id, l.x, l.z);
    const agora = Date.now();
    if (agora - (ultimaCelula.get(cel) ?? 0) < ESPERA_CELULA_MS) return;
    varreduras++;
    /** @type {{ tipo: string, x: number, y: number, z: number } | undefined} */
    let achada;
    for (let dx = -RAIO_H; dx <= RAIO_H && !achada; dx++) {
      for (let dz = -RAIO_H; dz <= RAIO_H && !achada; dz++) {
        for (let dy = -RAIO_V; dy <= RAIO_V && !achada; dy++) {
          if (dx === 0 && dy === 0 && dz === 0) continue;
          const pos = { x: l.x + dx, y: l.y + dy, z: l.z + dz };
          let b;
          try {
            b = dimension.getBlock(pos);
          } catch {
            continue;
          }
          if (b && PLANTAS_ALTAS.has(b.typeId)) achada = { tipo: b.typeId, ...pos };
        }
      }
    }
    if (!achada) return;
    ultimaCelula.set(cel, agora);
    if (ultimaCelula.size > 300) for (const [k, t] of ultimaCelula) if (agora - t > ESPERA_CELULA_MS) ultimaCelula.delete(k);
    // Autoria: NUNCA por proximidade. O que existe é o registro de quem colocou esse pistão (se o jogo viu), e a lista de jogadores por perto
    // vai só como contexto, claramente separada.
    const registro = colocacaoRecente(dimension.id, l.x, l.y, l.z);
    const perto = online()
      .filter((p) => p.dimension.id === dimension.id && Math.hypot(p.location.x - l.x, p.location.z - l.z) <= RAIO_CONTEXTO)
      .map((p) => p.name)
      .slice(0, 8);
    const motivo = `Pistão estendendo perto de ${achada.tipo.replace("minecraft:", "")} (padrão do dupe de planta alta; experimental)`;
    console.warn(`[Vulpus][AntiDupe] ${motivo} em ${dimension.id} ${Math.floor(l.x)} ${Math.floor(l.y)} ${Math.floor(l.z)}`);
    enviarAlerta({
      origem: "antidupe",
      categoria: "dupe_planta",
      alvo: { nome: registro?.n ?? "autor desconhecido", id: registro?.j },
      confianca: "indicio",
      grupo: `dupe_planta:${cel}`.slice(0, 80),
      motivo,
      contexto: { dim: dimension.id, x: Math.floor(l.x), y: Math.floor(l.y), z: Math.floor(l.z) },
      dados: {
        regra: "dupe_planta_v1",
        planta: achada.tipo,
        registro_colocacao: registro ? `${registro.n} colocou há ${Math.round((agora - registro.t) / 60000)} min (registro, não prova de autoria da ativação)` : "sem registro",
        contexto_perto: perto,
      },
    });
  } catch (e) {
    registrarErro("AntiDupe: pistão", e);
  }
});

world.afterEvents.playerLeave.subscribe(({ playerId }) => {
  for (const k of ultimaPilha.keys()) if (k.startsWith(`${playerId}|`)) ultimaPilha.delete(k);
});
