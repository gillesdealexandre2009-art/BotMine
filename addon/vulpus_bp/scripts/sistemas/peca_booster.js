// @ts-check
// Peças de booster em MODO RELATÓRIO: de tempos em tempos olha a armadura de quem está online e anota quem veste peça de booster sem ser booster.
// NÃO tira, NÃO bloqueia, NÃO avisa: só conta. A equipe vê com /vulpus:boosterrelatorio e decide a regra (estrita, avô ou prazo) com os números na mão.
import { EquipmentSlot, system, world } from "@minecraft/server";
import { registrarComando } from "../core/comandos.js";
import { lerMundo, salvarMundo } from "../core/db.js";
import { TAG_BOOSTER } from "../config.js";
import { msg, ok, registrarErro } from "../core/util.js";
import { observar, resumir, vazio } from "./peca_booster_regras.js";

const CHAVE = "vulpus:booster_relatorio";
const CICLO = 20 * 60; // a cada 1 minuto
const SLOTS = [EquipmentSlot.Head, EquipmentSlot.Chest, EquipmentSlot.Legs, EquipmentSlot.Feet];

/** @returns {import("./peca_booster_regras.js").Relatorio} */
function carregar() {
  const r = lerMundo(CHAVE, null);
  return r && typeof r === "object" && r.jogadores ? r : vazio(Date.now());
}

system.runInterval(() => {
  try {
    let rel = carregar();
    let mudou = false;
    for (const p of world.getAllPlayers()) {
      const equip = p.getComponent("minecraft:equippable");
      if (!equip) continue;
      const ids = SLOTS.map((s) => equip.getEquipment(s)?.typeId).filter((x) => !!x);
      const antes = JSON.stringify(rel.jogadores[p.id] ?? null);
      rel = observar(rel, p.id, p.name, /** @type {string[]} */ (ids), p.hasTag(TAG_BOOSTER), Date.now());
      if (JSON.stringify(rel.jogadores[p.id] ?? null) !== antes) mudou = true;
    }
    if (mudou) salvarMundo(CHAVE, rel);
  } catch (e) {
    registrarErro("Peças de booster: relatório", e);
  }
}, CICLO);

registrarComando(
  {
    nome: "boosterrelatorio",
    descricao: "Equipe: quem veste peça de booster sem ser booster (só relatório; nada é tirado de ninguém). Use 'zerar' para recomeçar.",
    staff: true,
    parametros: [{ nome: "acao", tipo: "texto", opcional: true }],
  },
  (p, [acao]) => {
    if (String(acao ?? "").trim().toLowerCase() === "zerar") {
      salvarMundo(CHAVE, vazio(Date.now()));
      return ok(p, "§7Relatório zerado.");
    }
    const r = resumir(carregar());
    msg(p, `§7Desde ${new Date(r.desde).toISOString().slice(0, 10)}: §f${r.pessoas}§7 pessoa(s) vestiram peça de booster sem ser booster (${r.observacoes} conferências). §8Modo relatório: nada foi tirado de ninguém.`);
    for (const [tema, n] of Object.entries(r.porTema)) msg(p, `§7 · ${tema}: ${n} peça(s)`);
    for (const l of r.lista) msg(p, `§8 ${l.nome}: ${l.pecas} peça(s) (${l.temas.join(", ")}), visto por último em ${new Date(l.ultima).toISOString().slice(0, 16).replace("T", " ")}`);
  },
);
