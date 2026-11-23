// @ts-check
// Cantinho Booster (/vulpus:booster): os mimos de quem impulsiona o servidor, todos só visuais e sem nível nem selo Kitsune:
// cor animada do nome e da tag do clã, bandeira Booster do clã, cor da mensagem (quartzo, o branco rosado) e a frase de chegada.
import { ICONES, TAG_BOOSTER } from "../config.js";
import { registrarComando } from "../core/comandos.js";
import { dadosJogador } from "../core/db.js";
import { Lista, perguntar } from "../core/forms.js";
import { erro } from "../core/util.js";
import { pintar, temasDoGrupo } from "../cores.js";
import * as acoes from "./cla_acoes.js";
import { claDe, ESTILOS_SO_BOOSTER, pode } from "./cla_dados.js";
import { ESTILOS_BANDEIRA_INFO } from "../textos/clas.js";
import { CHEGADA_DICA } from "../textos/kitsune_extras.js";
import * as textosArmadura from "../textos/forja_temas.js";
import { alternarChegada, CHEGADA_MAX, definirChegadaTexto, menuCorMensagem, nomeCorMensagem } from "./kitsune_extras.js";
import { definirTemaNome, temaNomeDe } from "./kitsune.js";

/** @typedef {import("@minecraft/server").Player} Player */
/** @typedef {() => any} Volta */

const TITULO = "§d✦ Cantinho Booster";
const CORPO = "§7Obrigada por impulsionar a toca! Aqui ficam os seus mimos, todos só de estilo (nada de vantagem em combate nem na economia).";
const VITRINE =
  "§7Quem impulsiona o servidor do Discord ganha, só de estilo e conforto:\n§d✦ §fselo ✦ no chat e mensagem em branco rosado\n§d✦ §f4 cores de nome e 4 de clã, animadas (sem nível), com a MikuDayo e a Bocchi\n§d✦ §fbandeira Booster para o clã\n§d✦ §fMoldura Booster e +2 casas\n§d✦ §fsua própria frase de chegada\n\n§7O canal #seja-um-kitsune explica como impulsionar.";
const SEM_CLA = "§7Entre num clã para usar isso no clã.";
const SEM_PERMISSAO = "§7Só quem pode editar o clã mexe nisso.";

/** Os temas do Booster que começam com o prefixo (nome ou clã). @param {"brilho" | "cla"} tipo */
const temasDo = (tipo) => temasDoGrupo("booster").filter(([id]) => id.startsWith(tipo));

/**
 * Abre o Cantinho Booster.
 * @param {Player} player
 * @param {Volta} [voltar]
 */
export async function menuBooster(player, voltar) {
  if (!player.hasTag(TAG_BOOSTER)) {
    // quem ainda não impulsiona vê o que ganha (nada de erro: o cantinho é uma vitrine)
    await new Lista(TITULO).texto(VITRINE).voltar(voltar).abrir(player);
    return;
  }
  const aqui = () => menuBooster(player, voltar);
  const extras = dadosJogador(player).extras;
  const lista = new Lista(TITULO).texto(CORPO);
  lista.botao(`Cor do nome (animada)\n§7${temaNomeDe(player) ? "em uso" : "nenhuma"}`, ICONES.tema, (p) => menuCorNome(p, aqui));
  lista.botao("Cor do clã (animada)\n§7tag e nome do clã", ICONES.tema, (p) => menuCorCla(p, aqui));
  lista.botao("Bandeira Booster do clã", ICONES.bandeira, (p) => menuBandeira(p, aqui));
  lista.botao(textosArmadura.BOTAO_ARMADURAS_BOOSTER, ICONES.kitsune, async (p) => {
    await new Lista(textosArmadura.TITULO_ARMADURAS_BOOSTER).texto(textosArmadura.INFO_ARMADURAS_BOOSTER).voltar(aqui).abrir(p);
  });
  lista.botao(`Cor da mensagem\n§7${nomeCorMensagem(player) || "branco"}`, ICONES.tema, (p) => menuCorMensagem(p, aqui));
  lista.botao(`Frase de chegada\n§7${extras.chegadaTexto || "(sorteia as da toca)"}`, ICONES.kitsune, async (p) => {
    const resposta = await perguntar(p, "Frase de chegada", [
      { tipo: "texto", rotulo: `Aparece no chat quando você entra (até ${CHEGADA_MAX} letras; vazio = sorteio). Use {user} para o seu nome.`, dica: CHEGADA_DICA, padrao: dadosJogador(p).extras.chegadaTexto },
      { tipo: "alternar", rotulo: "Efeito e frase de chegada e saída ligados", padrao: dadosJogador(p).extras.chegada },
    ]);
    if (resposta) {
      definirChegadaTexto(p, String(resposta[0] ?? ""));
      if (Boolean(resposta[1]) !== dadosJogador(p).extras.chegada) alternarChegada(p);
    }
    await aqui();
  });
  await lista.voltar(voltar).abrir(player);
}

/** @param {Player} player @param {Volta} voltar */
async function menuCorNome(player, voltar) {
  const aqui = () => menuCorNome(player, voltar);
  const atual = temaNomeDe(player);
  const lista = new Lista("Cor do nome").texto("§7Cores animadas só do Booster: sem nível e sem selo Kitsune.");
  lista.botao(`${player.name}${atual === "" ? " §a✔" : ""}\n§7sem cor`, ICONES.nao, async (p) => {
    definirTemaNome(p, "");
    await aqui();
  });
  for (const [id, tema] of temasDo("brilho")) {
    lista.botao(`${pintar(player.name, id) ?? player.name}${atual === id ? " §a✔" : ""}\n§7${tema.nome} • animada`, ICONES.tema, async (p) => {
      definirTemaNome(p, id);
      await aqui();
    });
  }
  await lista.voltar(voltar).abrir(player);
}

/** @param {Player} player @param {Volta} voltar */
async function menuCorCla(player, voltar) {
  const cla = claDe(player);
  if (!cla) {
    await new Lista("Cor do clã").texto(SEM_CLA).voltar(voltar).abrir(player);
    return;
  }
  const aqui = () => menuCorCla(player, voltar);
  const editar = pode(cla, player.id, "editar");
  const lista = new Lista("Cor do clã").texto(`§7Cores animadas da tag e do nome do clã.${editar ? "" : `\n${SEM_PERMISSAO}`}`);
  for (const [id, tema] of temasDo("cla")) {
    lista.botao(`${pintar(cla.tag, id) ?? cla.tag}${cla.tema === id ? " §a✔" : ""}\n§7${tema.nome} • animada`, ICONES.tema, async (p) => {
      if (!editar) erro(p, SEM_PERMISSAO);
      else acoes.mudarTemaCla(p, id);
      await aqui();
    });
  }
  await lista.voltar(voltar).abrir(player);
}

/** @param {Player} player @param {Volta} voltar */
async function menuBandeira(player, voltar) {
  const cla = claDe(player);
  if (!cla) {
    await new Lista("Bandeira Booster").texto(SEM_CLA).voltar(voltar).abrir(player);
    return;
  }
  const aqui = () => menuBandeira(player, voltar);
  const editar = pode(cla, player.id, "editar");
  const lista = new Lista("Bandeira Booster").texto(`§7Escolha a bandeira do seu clã: a Booster (cristal com coroa), a MikuDayo (azul, com a Miku), a Bocchi (rosa, com guitarras) ou a dos Cavaleiros KNT (azul e dourada, com um sol).${editar ? "" : `\n${SEM_PERMISSAO}`}`);
  for (const estilo of ESTILOS_SO_BOOSTER) {
    lista.botao(`${ESTILOS_BANDEIRA_INFO[estilo]?.nome ?? estilo}${cla.estiloBandeira === estilo ? " §a✔" : ""}`, `textures/vulpus/ui/bandeira_${estilo}`, async (p) => {
      if (!editar) erro(p, SEM_PERMISSAO);
      else acoes.mudarEstiloBandeira(p, estilo);
      await aqui();
    });
  }
  lista.botao(`Bandeira padrão${cla.estiloBandeira === "" ? " §a✔" : ""}`, ICONES.nao, async (p) => {
    if (!editar) erro(p, SEM_PERMISSAO);
    else acoes.mudarEstiloBandeira(p, "");
    await aqui();
  });
  await lista.voltar(voltar).abrir(player);
}

registrarComando({ nome: "booster", descricao: "Abre o Cantinho Booster (mimos de quem impulsiona o servidor)" }, (p) => menuBooster(p));
