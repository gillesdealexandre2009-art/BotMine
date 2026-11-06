// @ts-check
// Casas do jogador: criar, ir, mover, renomear e apagar, com limite configurável pela staff.
import { pontoEmZona } from "../core/arg_zona.js";
import * as textosArg from "../textos/arg.js";
import { CASAS_BOOSTER, ICONES, TAG_BOOSTER } from "../config.js";
import { registrarComando } from "../core/comandos.js";
import { config, dadosJogador, editarJogador } from "../core/db.js";
import { confirmar, Lista, perguntar } from "../core/forms.js";
import { localDe, teleportar } from "../core/teleporte.js";
import { entrarNoIntervalo, intervaloConstruido } from "./intervalo.js";
import { erro, formatarCoords, msg, nomeDimensao, ok } from "../core/util.js";
import * as textos from "../textos/casas.js";

/** @typedef {import("@minecraft/server").Player} Player */
/** @typedef {import("../core/db.js").Casa} Casa */

const MAX_NOME = 16;

/** A casa que aparece depois da ligação do telefone: não conta no limite, não se move, renomeia nem apaga. @param {Casa} c */
const ehCorrompida = (c) => c.nome === textosArg.CASA_CORROMPIDA;

/** @param {string} nome */
const chave = (nome) => nome.toLowerCase();

/** Espaços nas pontas saem e espaços repetidos viram um só. @param {string} nome */
const limparNome = (nome) => nome.trim().replace(/\s+/g, " ");

/**
 * Casa pelo nome, sem diferenciar maiúsculas.
 * @param {Player} player
 * @param {string} nome
 * @returns {Casa | undefined}
 */
function acharCasa(player, nome) {
  return dadosJogador(player).casas.find((c) => chave(c.nome) === chave(nome));
}

/**
 * Por que o nome não serve (undefined se servir).
 * @param {Player} player
 * @param {string} nome  já limpo
 * @param {Casa} [propria]  a casa sendo renomeada (pode trocar só as maiúsculas)
 * @returns {string | undefined}
 */
function problemaNoNome(player, nome, propria) {
  if (nome === "") return textos.NOME_VAZIO;
  if ([...nome].length > MAX_NOME) return textos.NOME_LONGO(MAX_NOME);
  if (nome.includes("§")) return textos.NOME_COM_SECAO;
  if (chave(nome) === chave(textosArg.CASA_CORROMPIDA)) return textosArg.CASA_FIXA;
  const outra = acharCasa(player, nome);
  if (outra && outra !== propria) return textos.NOME_REPETIDO(outra.nome);
  return undefined;
}

/** Primeiro "Casa N" livre. @param {Player} player */
function nomePadrao(player) {
  let n = dadosJogador(player).casas.length + 1;
  while (acharCasa(player, textos.NOME_PADRAO(n))) n++;
  return textos.NOME_PADRAO(n);
}

/**
 * Onde o jogador está, no formato de casa (sem rotação).
 * @param {Player} player
 * @param {string} nome
 * @returns {Casa}
 */
function casaAqui(player, nome) {
  const { x, y, z, d } = localDe(player);
  return { nome, x, y, z, d };
}

/**
 * Cria uma casa onde o jogador está, conferindo nome e limite.
 * @param {Player} player
 * @param {string} nomeDigitado
 * @returns {boolean} se criou
 */
function criarCasa(player, nomeDigitado) {
  if (pontoEmZona({ ...localDe(player) })) {
    erro(player, textosArg.LUGAR_NAO_EXISTE);
    return false;
  }
  const nome = limparNome(nomeDigitado);
  const problema = problemaNoNome(player, nome);
  if (problema) {
    erro(player, problema);
    return false;
  }
  const limite = config().limiteCasas + (player.hasTag(TAG_BOOSTER) ? CASAS_BOOSTER : 0); // Booster: +2 casas
  if (dadosJogador(player).casas.filter((c) => !ehCorrompida(c)).length >= limite) {
    erro(player, textos.LIMITE(limite));
    return false;
  }
  editarJogador(player, (dados) => {
    dados.casas.push(casaAqui(player, nome));
  });
  ok(player, textos.CRIADA(nome));
  return true;
}

/**
 * Leva a casa para onde o jogador está.
 * @param {Player} player
 * @param {Casa} casa
 */
function moverCasa(player, casa) {
  if (ehCorrompida(casa)) {
    erro(player, textosArg.CASA_FIXA);
    return;
  }
  if (pontoEmZona({ ...localDe(player) })) {
    erro(player, textosArg.LUGAR_NAO_EXISTE);
    return;
  }
  if (!dadosJogador(player).casas.includes(casa)) {
    erro(player, textos.NAO_EXISTE(casa.nome));
    return;
  }
  const { x, y, z, d } = casaAqui(player, casa.nome);
  editarJogador(player, () => Object.assign(casa, { x, y, z, d }));
  ok(player, textos.MOVIDA(casa.nome));
}

/**
 * @param {Player} player
 * @param {Casa} casa
 */
function apagarCasa(player, casa) {
  if (ehCorrompida(casa)) {
    erro(player, textosArg.CASA_FIXA);
    return;
  }
  editarJogador(player, (dados) => {
    dados.casas = dados.casas.filter((c) => c !== casa);
  });
  ok(player, textos.APAGADA(casa.nome));
}

/**
 * Teleporta para a casa. A posição é relida na chegada: se a casa sumir no meio da espera, cancela.
 * @param {Player} player
 * @param {Casa} casa
 */
function irCasa(player, casa) {
  if (ehCorrompida(casa)) {
    // leva na hora para o Intervalo (o lugar "não existe" para o painel: nada de espera de teleporte)
    if (!intervaloConstruido()) return void erro(player, textosArg.CASA_VAZIA);
    entrarNoIntervalo(player);
    return;
  }
  teleportar(
    player,
    () => {
      const atual = acharCasa(player, casa.nome);
      return atual && { x: atual.x, y: atual.y, z: atual.z, d: atual.d };
    },
    { nome: casa.nome, tema: "casa" },
  );
}

/**
 * Pede um nome até ele servir. Nome inválido mostra o erro e reabre o form com o que foi digitado.
 * @param {Player} player
 * @param {string} titulo
 * @param {string} sugestao
 * @param {Casa} [propria]
 * @returns {Promise<string | undefined>} undefined se fechou o form
 */
async function pedirNome(player, titulo, sugestao, propria) {
  for (;;) {
    const respostas = await perguntar(player, titulo, [
      { tipo: "texto", rotulo: textos.CAMPO_NOME, dica: textos.DICA_NOME(MAX_NOME), padrao: sugestao },
    ]);
    if (!respostas) return undefined;
    const nome = limparNome(String(respostas[0]));
    const problema = problemaNoNome(player, nome, propria);
    if (!problema) return nome;
    erro(player, problema);
    sugestao = nome;
  }
}

/**
 * Nova casa pelo menu; depois volta para a lista.
 * @param {Player} player
 * @param {() => any} voltarCasas
 */
async function novaCasa(player, voltarCasas) {
  const nome = await pedirNome(player, textos.FORM_NOVA, nomePadrao(player));
  if (nome === undefined) return;
  criarCasa(player, nome);
  return voltarCasas();
}

/**
 * @param {Player} player
 * @param {Casa} casa
 * @param {(nome: string) => any} voltarCasa  reabre o menu da casa (pelo nome novo)
 */
async function renomearCasa(player, casa, voltarCasa) {
  if (ehCorrompida(casa)) {
    erro(player, textosArg.CASA_FIXA);
    return voltarCasa(casa.nome);
  }
  const nome = await pedirNome(player, textos.FORM_RENOMEAR, casa.nome, casa);
  if (nome === undefined) return;
  // Pode ter sido apagada enquanto o form estava aberto.
  if (!dadosJogador(player).casas.includes(casa)) {
    erro(player, textos.NAO_EXISTE(casa.nome));
    return;
  }
  if (nome !== casa.nome) {
    const antigo = casa.nome;
    editarJogador(player, () => {
      casa.nome = nome;
    });
    ok(player, textos.RENOMEADA(antigo, nome));
  }
  return voltarCasa(nome);
}

/**
 * @param {Player} player
 * @param {Casa} casa
 * @param {() => any} voltarCasas
 * @param {() => any} voltarCasa
 */
async function confirmarApagar(player, casa, voltarCasas, voltarCasa) {
  const sim = await confirmar(player, {
    titulo: casa.nome,
    texto: textos.CONFIRMAR_APAGAR(casa.nome),
    sim: textos.SIM_APAGAR,
    nao: textos.NAO_APAGAR,
  });
  if (!sim) return voltarCasa();
  if (dadosJogador(player).casas.includes(casa)) apagarCasa(player, casa);
  return voltarCasas();
}

/**
 * Pede confirmação antes de levar a casa para onde a pessoa está (a posição antiga se perde). Devolve se mudou.
 * @param {Player} player
 * @param {Casa} casa
 * @returns {Promise<boolean>}
 */
async function confirmarMover(player, casa) {
  const sim = await confirmar(player, {
    titulo: casa.nome,
    texto: textos.CONFIRMAR_MOVER(casa.nome, formatarCoords(casa)),
    sim: textos.SIM_MOVER,
    nao: textos.NAO_MOVER,
  });
  if (!sim || !dadosJogador(player).casas.includes(casa)) return false;
  moverCasa(player, casa);
  return true;
}

/**
 * Menu de uma casa: ir, mover, renomear, apagar.
 * @param {Player} player
 * @param {string} nome
 * @param {() => any} voltarCasas
 */
async function menuCasa(player, nome, voltarCasas) {
  const casa = acharCasa(player, nome);
  if (!casa) {
    erro(player, textos.NAO_EXISTE(nome));
    return voltarCasas();
  }
  const reabrir = (nomeAtual = casa.nome) => menuCasa(player, nomeAtual, voltarCasas);
  if (ehCorrompida(casa)) {
    await new Lista(casa.nome).texto(textosArg.CASA_FIXA).botao(textos.IR, ICONES.tpa, () => irCasa(player, casa)).voltar(voltarCasas).abrir(player);
    return;
  }
  await new Lista(casa.nome)
    .texto(textos.INFO_CASA(nomeDimensao(casa.d), formatarCoords(casa)))
    .botao(textos.IR, ICONES.tpa, () => irCasa(player, casa))
    .botao(textos.MOVER, ICONES.mundo, async () => {
      await confirmarMover(player, casa);
      return reabrir();
    })
    .botao(textos.RENOMEAR, ICONES.editar, () => renomearCasa(player, casa, reabrir))
    .botao(textos.APAGAR, ICONES.apagar, () => confirmarApagar(player, casa, voltarCasas, reabrir))
    .voltar(voltarCasas)
    .abrir(player);
}

/**
 * Lista de casas com o botão de nova casa (se houver vaga).
 * @param {Player} player
 * @param {(() => any)} [voltar]
 */
export async function menuCasas(player, voltar) {
  const reabrir = () => menuCasas(player, voltar);
  const { casas } = dadosJogador(player);
  const limite = config().limiteCasas + (player.hasTag(TAG_BOOSTER) ? CASAS_BOOSTER : 0); // Booster: +2 casas
  const proprias = casas.filter((c) => !ehCorrompida(c));
  const corpo = [textos.CONTAGEM(proprias.length, limite), casas.length ? textos.DICA_LISTA : textos.NENHUMA];
  const lista = new Lista(textos.TITULO).texto(corpo.join("\n"));
  for (const casa of casas) {
    const rotulo = textos.BOTAO_CASA(casa.nome, nomeDimensao(casa.d), formatarCoords(casa));
    lista.botao(rotulo, ICONES.casas, () => menuCasa(player, casa.nome, reabrir));
  }
  if (proprias.length < limite) lista.botao(textos.NOVA, ICONES.nova, () => novaCasa(player, reabrir));
  else lista.rotulo(textos.NO_LIMITE(limite));
  await lista.voltar(voltar).abrir(player);
}

/**
 * Casa pelo nome digitado num comando; se não achar, avisa e mostra as que existem.
 * @param {Player} player
 * @param {string} nome
 * @returns {Casa | undefined}
 */
function casaDoComando(player, nome) {
  const casa = acharCasa(player, limparNome(nome));
  if (casa) return casa;
  const { casas } = dadosJogador(player);
  if (!casas.length) {
    erro(player, textos.SEM_CASAS);
    return undefined;
  }
  erro(player, textos.NAO_EXISTE(limparNome(nome)));
  msg(player, textos.SUAS_CASAS(casas.filter((c) => !ehCorrompida(c)).map((c) => c.nome).join(", ")));
  return undefined;
}

registrarComando(
  { nome: "casa", descricao: textos.CMD_CASA, parametros: [{ nome: "nome", tipo: "texto", opcional: true }] },
  (p, [nome]) => {
    if (!nome || !limparNome(nome)) return menuCasas(p);
    const casa = casaDoComando(p, nome);
    if (casa) irCasa(p, casa);
  },
);

registrarComando(
  { nome: "definircasa", descricao: textos.CMD_DEFINIRCASA, parametros: [{ nome: "nome", tipo: "texto" }] },
  (p, [nome]) => {
    const existente = acharCasa(p, limparNome(nome));
    if (existente) confirmarMover(p, existente);
    else criarCasa(p, nome);
  },
);

registrarComando(
  { nome: "apagarcasa", descricao: textos.CMD_APAGARCASA, parametros: [{ nome: "nome", tipo: "texto" }] },
  (p, [nome]) => {
    const casa = casaDoComando(p, nome);
    if (casa) confirmarApagar(p, casa, () => {}, () => {});
  },
);
