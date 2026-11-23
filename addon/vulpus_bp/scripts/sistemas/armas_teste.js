// @ts-check
// ITENS DE TESTE da empunhadura das armas 3D (machado e lança Kitsune). Só a equipe pega, com /vulpus:armasteste. Servem para o dono segurar cada
// variante, em 1ª e 3ª pessoa, e dizer qual está certa; a resposta vira uma linha em tools/gerar_armas3d.py (veja tools/gerar_armas_teste.py).
// Quando a empunhadura estiver certa, esta ferramenta e os itens `vulpus:teste_*` podem ser apagados.
import { ItemStack } from "@minecraft/server";
import { registrarComando } from "../core/comandos.js";
import { msg, ok } from "../core/util.js";

export const ITENS_TESTE = Object.freeze([
  ["teste_machado_a", "§eMachado A§7: sem espelhar em z (como era antes)"],
  ["teste_machado_b", "§eMachado B§7: espelhado em z (o que vale hoje)"],
  ["teste_machado_c", "§eMachado C§7: espelhado em z e girado 180°"],
  ["teste_machado_d", "§eMachado D§7: sem espelhar e girado 180°"],
  ["teste_lanca_1", "§eLança 1§7: apontar 1ª pessoa +1, 3ª pessoa -1 (o que vale hoje)"],
  ["teste_lanca_2", "§eLança 2§7: apontar 1ª pessoa -1, 3ª pessoa -1"],
  ["teste_lanca_3", "§eLança 3§7: apontar 1ª pessoa +1, 3ª pessoa +1"],
  ["teste_lanca_4", "§eLança 4§7: apontar 1ª pessoa -1, 3ª pessoa +1"],
]);

registrarComando(
  { nome: "armasteste", descricao: "Equipe: pega os 8 itens de teste da empunhadura (machados A a D, lanças 1 a 4) ou a legenda", staff: true, parametros: [{ nome: "acao", tipo: "texto", opcional: true }] },
  (p, [acao]) => {
    if (String(acao ?? "").trim().toLowerCase() !== "legenda") {
      const container = p.getComponent("inventory")?.container;
      if (!container) return;
      for (const [id] of ITENS_TESTE) {
        const sobra = container.addItem(new ItemStack(`vulpus:${id}`, 1));
        if (sobra) p.dimension.spawnItem(sobra, p.location);
      }
      ok(p, "§aVocê recebeu os 8 itens de teste. §7Segure cada um em 1ª e 3ª pessoa (F5) e veja o machado e a lança apontando para o alvo.");
    }
    for (const [, texto] of ITENS_TESTE) msg(p, texto);
    msg(p, "§7Diga qual machado fica com o gume para a frente e qual lança sobe ao carregar e aponta para o alvo.");
  },
);
