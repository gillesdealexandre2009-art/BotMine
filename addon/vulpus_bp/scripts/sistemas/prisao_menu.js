// @ts-check
// Menu da prisão no painel de Administração: presos agora, liberar e definir o local (Admin). Só mostra e aciona o que prisao.js já faz.
import { ICONES } from "../config.js";
import { NIVEL, nivelPor } from "../core/admin_regras.js";
import { ehDono } from "../core/dono.js";
import { confirmar, Lista } from "../core/forms.js";
import { ehStaff } from "../core/permissoes.js";
import { formatarRestante } from "../core/prisao_regras.js";
import { erro, formatarCoords, ok } from "../core/util.js";
import * as textos from "../textos/prisao.js";
import { cargoDe } from "./identidade.js";
import { definirLocalPrisao, liberar, localDaPrisao, presosOnline } from "./prisao.js";

/** @typedef {import("@minecraft/server").Player} Player */

/** @param {Player} p */
const nivelDe = (p) => nivelPor({ dono: ehDono(p), cargo: cargoDe(p), ehStaff: ehStaff(p) });

/**
 * @param {Player} player
 * @param {(() => any) | undefined} voltar
 */
export async function menuPrisao(player, voltar) {
  if (nivelDe(player) < NIVEL.staff) {
    erro(player, textos.SO_AUTORIZADOS);
    return;
  }
  const aqui = () => menuPrisao(player, voltar);
  const presos = presosOnline();
  const local = localDaPrisao();
  const linhas = [textos.CORPO, "", local ? textos.LOCAL_ATUAL(formatarCoords(local), local.r) : textos.SEM_LOCAL, ""];
  linhas.push(...(presos.length ? presos.map((s) => textos.PRESO_LINHA(s.jogador.name, formatarRestante(s.restante))) : [textos.NINGUEM_PRESO]));
  const lista = new Lista(textos.TITULO).texto(linhas.join("\n"));
  for (const { jogador } of presos) {
    const nome = jogador.name;
    lista.botao(textos.LIBERAR(nome), ICONES.sim, async (p) => {
      if (nivelDe(p) < NIVEL.staff) return erro(p, textos.SO_AUTORIZADOS); // confere de novo ao clicar
      if (await confirmar(p, { titulo: textos.TITULO, texto: textos.CONFIRMAR_LIBERAR(nome) })) {
        if (jogador.isValid && liberar(jogador, true)) ok(p, textos.LIBERADO(nome));
      }
      return aqui();
    });
  }
  if (nivelDe(player) >= NIVEL.admin) {
    lista.botao(textos.BOTAO_DEFINIR, ICONES.spawn, async (p) => {
      if (nivelDe(p) < NIVEL.admin) return erro(p, textos.SO_AUTORIZADOS);
      definirLocalPrisao(p);
      return aqui();
    });
  }
  await lista.voltar(voltar).abrir(player);
}
