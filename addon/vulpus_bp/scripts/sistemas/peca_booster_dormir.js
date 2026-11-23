// @ts-check
// Peças de booster: modo "dormir" e "desfazer" (diagnóstico, seção 20.1). DESLIGADO por padrão: o modo vem em "relatorio" (só observa, ver peca_booster.js).
// Em "dormir": a peça de booster NUNCA some. Se quem veste deixou de ser booster, ela sai do corpo e vai para o inventário (ou fica onde está, com aviso, se o inventário estiver cheio)
// e volta a poder ser vestida sozinha quando o direito voltar. "Desfazer": qualquer pessoa troca a peça que segura por Netherite comum, mantendo encantamentos, nome e desgaste.
import { EquipmentSlot, system, world } from "@minecraft/server";
import { registrarComando } from "../core/comandos.js";
import { lerMundo, salvarMundo } from "../core/db.js";
import { TAG_BOOSTER } from "../config.js";
import { assinaturaDe, copiarConferido } from "../core/item_copia.js";
import { erro, msg, ok, registrarErro } from "../core/util.js";
import { deveDormir, destinoNetherite } from "./peca_booster_regras.js";

const CHAVE_MODO = "vulpus:booster_modo";
const SLOTS = [EquipmentSlot.Head, EquipmentSlot.Chest, EquipmentSlot.Legs, EquipmentSlot.Feet];
const CICLO = 40; // 2 s
const AVISO_A_CADA_MS = 60_000;
/** @type {Map<string, number>} último aviso por pessoa */
const avisados = new Map();

const modo = () => (lerMundo(CHAVE_MODO, "relatorio") === "dormir" ? "dormir" : "relatorio");

system.runInterval(() => {
  try {
    if (modo() !== "dormir") return;
    for (const p of world.getAllPlayers()) {
      const equip = p.getComponent("minecraft:equippable");
      const inv = p.getComponent("minecraft:inventory")?.container;
      if (!equip || !inv) continue;
      const booster = p.hasTag(TAG_BOOSTER);
      for (const slot of SLOTS) {
        const item = equip.getEquipment(slot);
        if (!item || !deveDormir("dormir", item.typeId, booster)) continue;
        if (inv.emptySlotsCount > 0) {
          inv.addItem(item);
          equip.setEquipment(slot, undefined);
          const agora = Date.now();
          if (agora - (avisados.get(p.id) ?? 0) > AVISO_A_CADA_MS) {
            avisados.set(p.id, agora);
            msg(p, "§7Essa peça é exclusiva de quem impulsiona o servidor no Discord, então ela ficou guardada no seu inventário. Se você voltar a impulsionar, ela volta a funcionar. Nada foi apagado.");
          }
        }
      }
    }
  } catch (e) {
    registrarErro("Peças de booster: dormir", e);
  }
}, CICLO);

registrarComando(
  {
    nome: "boostermodo",
    descricao: "Equipe: modo das peças de booster (relatorio = só observa; dormir = a peça fica guardada de quem não é booster)",
    staff: true,
    parametros: [{ nome: "modo", tipo: "texto", opcional: true }],
  },
  (p, [novo]) => {
    const pedido = String(novo ?? "").trim().toLowerCase();
    if (pedido === "relatorio" || pedido === "dormir") {
      salvarMundo(CHAVE_MODO, pedido);
      return ok(p, pedido === "dormir" ? "§aModo dormir ligado: quem não é booster tem a peça guardada no inventário (nada some)." : "§7Modo relatório: só observa.");
    }
    msg(p, `§7Modo atual: §f${modo()}§7. Use /vulpus:boostermodo relatorio | dormir.`);
  },
);

/** @type {Map<string, { assinatura: string, ate: number }>} */
const pendentes = new Map();

registrarComando(
  { nome: "desfazerpeca", descricao: "Troca a peça de booster que você segura por Netherite comum (mantém encantamentos, nome e desgaste). Use duas vezes para confirmar." },
  (p) => {
    const inv = p.getComponent("minecraft:inventory")?.container;
    if (!inv) return;
    const slot = p.selectedSlotIndex;
    const item = inv.getItem(slot);
    const destino = item ? destinoNetherite(item.typeId) : "";
    if (!item || !destino) return erro(p, "§cSegure uma peça de armadura de booster na mão.");
    const assinatura = assinaturaDe(item);
    const pend = pendentes.get(p.id);
    if (!pend || pend.assinatura !== assinatura || Date.now() > pend.ate) {
      pendentes.set(p.id, { assinatura, ate: Date.now() + 20_000 });
      return msg(p, "§eIsso troca a peça por Netherite comum (a aparência de booster se perde; encantamentos, nome e desgaste ficam). Se tem certeza, use §f/vulpus:desfazerpeca§e de novo em até 20 segundos.");
    }
    pendentes.delete(p.id);
    const novo = copiarConferido(item, destino, { lore: [], soltar: false });
    if (!novo) return erro(p, "§cNão deu para copiar tudo com segurança, então não troquei nada.");
    const atual = inv.getItem(slot);
    if (!atual || assinaturaDe(atual) !== assinatura) return erro(p, "§cO item mudou durante a troca. Nada foi alterado.");
    inv.setItem(slot, novo);
    ok(p, "§aPronto: a peça virou Netherite comum, com seus encantamentos, nome e desgaste. (Marcas de armadura não são copiadas.)");
  },
);
