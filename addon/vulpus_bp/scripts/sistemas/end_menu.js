// @ts-check
// Menu "End" da equipe: tudo do End num lugar só. Torres (oficina para editar e salvar a nova, colocar nas 10 posições, reparo), Matadores de
// Dragões e Armadura do Dragão (ver como funciona e, só para o Dono, pegar peças e escamas para testar). As ações do Dono conferem o Dono de novo.
import { ItemStack } from "@minecraft/server";
import { ICONES } from "../config.js";
import { lerMundo } from "../core/db.js";
import { ehDono, registrarLogDono } from "../core/dono.js";
import { Lista, confirmar, perguntar } from "../core/forms.js";
import { TAG_MATOU_DRAGAO } from "../core/item_dono.js";
import { online } from "../core/jogadores.js";
import { ehStaff } from "../core/permissoes.js";
import { erro, msg, ok, registrarErro } from "../core/util.js";
import * as geral from "../textos/geral.js";
import * as textos from "../textos/end.js";
import { concederMatador } from "./dragao_matador.js";
import { gerarOficina, mostrarCaixa, resumoOficina, salvarOficina } from "./end_oficina.js";
import { torres } from "./end_torres.js";

/** @typedef {import("@minecraft/server").Player} Player */

/** @param {Player} p */
function soDono(p) {
  if (ehDono(p)) return true;
  erro(p, textos.SO_DONO);
  return false;
}

/** @param {Player} p @param {string} typeId @param {number} qtd @param {string} nome */
function entregar(p, typeId, qtd, nome) {
  try {
    const item = new ItemStack(typeId, qtd);
    const sobra = p.getComponent("inventory")?.container?.addItem(item);
    if (sobra) p.dimension.spawnItem(sobra, p.location);
    ok(p, textos.RECEBEU(nome));
    registrarLogDono(p.name, `end: receber ${nome}`, `${qtd}`, true);
  } catch (e) {
    registrarErro("Menu do End: entregar", e);
    erro(p, textos.ITEM_FALTA);
  }
}

/** @param {Player} p @param {() => any} voltar */
async function menuCristais(p, voltar) {
  if (!ehStaff(p)) return;
  let texto = textos.SEM_CRISTAIS;
  try {
    const cs = torres.cristais();
    if (cs.length) texto = textos.CRISTAIS_TEXTO(cs, torres.centros);
  } catch (e) {
    registrarErro("Menu do End: cristais", e); // fora do End, sem nada carregado: fica o texto "nenhum cristal"
  }
  await new Lista(textos.TITULO_CRISTAIS).texto(texto).voltar(voltar).abrir(p);
}

/** @param {Player} p @param {() => any} voltar */
async function menuMatadores(p, voltar) {
  if (!ehStaff(p)) return;
  const aqui = () => menuMatadores(p, voltar);
  const hist = lerMundo("vulpus:dragao:matadores", []);
  const linhas = (Array.isArray(hist) ? hist : []).slice(0, 12).map((l) => `§8${new Date(l.t).toISOString().slice(0, 16).replace("T", " ")} §7| §f${l.nome}`);
  const lista = new Lista(textos.TITULO_MATADORES).texto(`${textos.MATADORES_CORPO}\n\n${linhas.length ? linhas.join("\n") : textos.MATADORES_VAZIO}`);
  if (ehDono(p)) {
    for (const [rotulo, dar] of /** @type {const} */ ([[textos.BOTAO_DAR_TAG, true], [textos.BOTAO_TIRAR_TAG, false]])) {
      lista.botao(rotulo, dar ? ICONES.sim : ICONES.nao, async (quem) => {
        if (!soDono(quem)) return;
        const nomes = online().map((x) => x.name);
        const r = await perguntar(quem, rotulo, [{ tipo: "lista", rotulo: textos.ROTULO_NICK, opcoes: nomes.length ? nomes : ["(ninguém online)"], padrao: 0 }]);
        if (r) {
          const alvo = online().find((x) => x.name === nomes[r[0]]);
          if (!alvo) erro(quem, textos.NAO_ACHEI);
          else if (dar) {
            msg(quem, textos.DEU_TAG(alvo.name, concederMatador(alvo)));
            registrarLogDono(quem.name, "end: dar tag de matador", alvo.name, true);
          } else {
            alvo.removeTag(TAG_MATOU_DRAGAO);
            msg(quem, textos.TIROU_TAG(alvo.name));
            registrarLogDono(quem.name, "end: tirar tag de matador", alvo.name, true);
          }
        }
        await aqui();
      });
    }
  }
  await lista.voltar(voltar).abrir(p);
}

/** @param {Player} p @param {() => any} voltar */
async function menuArmadura(p, voltar) {
  if (!ehStaff(p)) return;
  const aqui = () => menuArmadura(p, voltar);
  const lista = new Lista(textos.TITULO_ARMADURA).texto(textos.ARMADURA_CORPO);
  if (ehDono(p)) {
    const itens = /** @type {const} */ ([
      [textos.BOTAO_ESCAMAS, [["vulpus:escama_dragao", 15]], "Escamas do Dragão"],
      [textos.BOTAO_FORJA, [["vulpus:forja_dragao", 1]], "Forja do Dragão"],
      [textos.BOTAO_CONJUNTO, [["vulpus:dragao_helmet", 1], ["vulpus:dragao_chestplate", 1], ["vulpus:dragao_leggings", 1], ["vulpus:dragao_boots", 1]], "Conjunto do Dragão"],
    ]);
    for (const [rotulo, pecas, nome] of itens) {
      lista.botao(rotulo, ICONES.nova, async (quem) => {
        if (!soDono(quem)) return;
        for (const [id, qtd] of pecas) entregar(quem, id, qtd, nome);
        await aqui();
      });
    }
  }
  await lista.voltar(voltar).abrir(p);
}

/** @param {Player} player @param {() => any} [voltar] */
export async function menuEnd(player, voltar) {
  if (!ehStaff(player)) return erro(player, geral.SO_STAFF);
  const aqui = () => menuEnd(player, voltar);
  /** @param {(p: Player) => any} fn */
  const eVolta = (fn) => async (/** @type {Player} */ p) => {
    if (!ehStaff(p)) return;
    await fn(p);
    await aqui();
  };
  const cfg = torres.cfg();
  const lista = new Lista(textos.TITULO).texto(textos.CORPO(textos.TORRE_RESUMO(cfg, torres.ativa(), torres.pendentes()), resumoOficina()));
  if (ehDono(player)) {
    lista
      .botao(textos.BOTAO_GERAR, ICONES.nova, eVolta((p) => gerarOficina(p)))
      .botao(textos.BOTAO_CAIXA, ICONES.buscar, eVolta((p) => mostrarCaixa(p)))
      .botao(textos.BOTAO_SALVAR, ICONES.sim, eVolta((p) => salvarOficina(p)))
      .botao(
        textos.BOTAO_COLOCAR,
        ICONES.mundo,
        eVolta(async (p) => {
          if (!soDono(p)) return;
          if (!torres.cfg()) return erro(p, textos.SEM_TORRE);
          if (!(await confirmar(p, { titulo: textos.TITULO_COLOCAR, texto: textos.CONFIRMA_COLOCAR }))) return;
          if (!ehDono(p)) return;
          const n = torres.colocarNas10();
          registrarLogDono(p.name, "end: colocar torres", `${n}/10`, n > 0);
          ok(p, textos.COLOCOU(n, torres.pendentes()));
        }),
      )
      .botao(
        torres.ativa() ? textos.BOTAO_REPARO_DESLIGAR : textos.BOTAO_REPARO_LIGAR,
        ICONES.tempo,
        eVolta((p) => {
          if (!soDono(p)) return;
          if (!torres.ativa() && !torres.cfg()) return erro(p, textos.SEM_TORRE);
          torres.ligar(!torres.ativa());
          registrarLogDono(p.name, "end: reparo das torres", torres.ativa() ? "ligou" : "desligou", true);
          msg(p, torres.ativa() ? textos.REPARO_LIGADO : textos.REPARO_DESLIGADO);
        }),
      );
  }
  lista
    .botao(textos.BOTAO_CRISTAIS, ICONES.buscar, (p) => menuCristais(p, aqui))
    .botao(textos.BOTAO_MATADORES, ICONES.trofeu, (p) => menuMatadores(p, aqui))
    .botao(textos.BOTAO_ARMADURA, ICONES.jogador, (p) => menuArmadura(p, aqui));
  await lista.voltar(voltar).abrir(player);
}
