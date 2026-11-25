// @ts-check
// Identidade: cargo (Admin/Staff/Helper), selo Kitsune, tag do clã, apelido, nameTag de 2 linhas e o canal
// que o pack "Vulpus Chat" lê (scoreboard da spec 03, §8.5, e as tags de entidade da spec 04). Só escreve o que mudou.
import { CommandPermissionLevel, Player, PlayerPermissionLevel, system, world } from "@minecraft/server";
import { ICONES, TAG_ADMIN, TAG_HELPER, TAG_HELPER_HEADER, TAG_KITSUNE, TAG_STAFF, TAG_STAFF_HEADER } from "../config.js";
import { registrarComando } from "../core/comandos.js";
import { Lista } from "../core/forms.js";
import { online, porId, TAG_SUMIDO } from "../core/jogadores.js";
import { ehStaff } from "../core/permissoes.js";
import { erro, msg, ok, registrarErro } from "../core/util.js";
import { TEMAS_COR } from "../cores.js";
import { G, glyph } from "../glyphs.js";
import * as geral from "../textos/geral.js";
import * as textos from "../textos/niveis.js";
import { config } from "../core/db.js";
import { aoMudarCla, tagDe, tagPintada } from "./cla_dados.js";
import { aoMudarVisual, apelidoDe, emojiNomeDe, nomeExibido, resetarVisual, temaNomeDe } from "./kitsune.js";
import { corMensagemDe, TAG_MSGCOR } from "./kitsune_extras.js";
import { aoSubirNivel, infoNivel } from "./niveis.js";

/** Ticks por "quadro" da onda de cores: o índice do quadro é tick / PASSO_ANIMACAO (a velocidade da onda). */
const PASSO_ANIMACAO = 5;
/** De quantos em quantos ticks o nome animado é reenviado (2 quadros por vez: mesma velocidade, metade dos pacotes). */
const INTERVALO_ANIMACAO = 10;
/** @type {Map<string, string>} id → as linhas do nameTag acima do nome (marcas + selo/nível), da última atualização completa */
const linhasFixas = new Map();

/** @typedef {"admin" | "staff_header" | "staff" | "helper_header" | "helper"} Cargo */
/** @typedef {{ nome: string, glyph: string, cor: string, codigo: number }} InfoCargo */
/** @typedef {import("@minecraft/server").ScoreboardObjective} ScoreboardObjective */

/** @type {Readonly<Record<Cargo, Readonly<InfoCargo>>>} */
export const CARGOS = Object.freeze({
  admin: Object.freeze({ nome: textos.NOMES_CARGO.admin, glyph: G.ADMIN, cor: "§c", codigo: 3 }),
  staff_header: Object.freeze({ nome: textos.NOMES_CARGO.staff_header, glyph: G.STAFF, cor: "§e", codigo: 5 }),
  staff: Object.freeze({ nome: textos.NOMES_CARGO.staff, glyph: G.STAFF, cor: "§6", codigo: 2 }),
  helper_header: Object.freeze({ nome: textos.NOMES_CARGO.helper_header, glyph: G.HELPER, cor: "§2", codigo: 4 }),
  helper: Object.freeze({ nome: textos.NOMES_CARGO.helper, glyph: G.HELPER, cor: "§a", codigo: 1 }),
});

/** Tag de cada cargo (o cargo mexe só nessas três). */
const TAGS_CARGO = /** @type {const} */ ([
  ["admin", TAG_ADMIN],
  ["staff_header", TAG_STAFF_HEADER],
  ["staff", TAG_STAFF],
  ["helper_header", TAG_HELPER_HEADER],
  ["helper", TAG_HELPER],
]);

/** Canal com o chat (versão 1): ids e nomes de exibição dos objectives. */
const CANAL = Object.freeze({ id: "vulpus_canal", nome: "Vulpus canal" });
const OBJ_NIVEL = Object.freeze({ id: "vulpus_nivel", nome: "Vulpus nível" });
const OBJ_RANK = Object.freeze({ id: "vulpus_rank", nome: "Vulpus rank" });
const OBJ_CARGO = Object.freeze({ id: "vulpus_cargo", nome: "Vulpus cargo" });
const OBJ_RECOMPENSA = Object.freeze({ id: "vulpus_recompensa", nome: "Vulpus recompensa" });
const VERSAO_CANAL = 1;
const PARTICIPANTE_VERSAO = "#versao";
/** Raio do chat local em blocos (0 = desligado), lido pelo pack do chat. */
const PARTICIPANTE_CHAT_RAIO = "#chat_raio";

/** Tags de entidade lidas pelo chat: clã ("vulpus:cla:ABC:6[:tema]"), apelido e tema do nome (Kitsune). */
const TAG_CLA = "vulpus:cla:";
const TAG_NOME = "vulpus:nome:";
const TAG_EMO = "vulpus:emo:";
const TAG_TEMA = "vulpus:tema:";

const TICKS_PRIMEIRA = 20;
const TICKS_VARREDURA = 600;

/** @type {{ versao: ScoreboardObjective, nivel: ScoreboardObjective, rank: ScoreboardObjective, cargo: ScoreboardObjective, recompensa: ScoreboardObjective } | undefined} */
let canal;
let mundoCarregado = false;
/** @type {(player: Player) => number} Valor da recompensa na cabeça (a Caçada registra); 0 = sem recompensa. */
let valorRecompensa = () => 0;
/** @type {((player: Player) => string)[]} Linhas extras em cima do nameTag (ex.: a caveira da Caçada); "" = sem linha. */
const marcasNome = [];

/**
 * Objective pelo id, criando se não existir.
 * @param {{ id: string, nome: string }} def
 */
function objetivo(def) {
  return world.scoreboard.getObjective(def.id) ?? world.scoreboard.addObjective(def.id, def.nome);
}

/** Cria (ou reencontra) os objectives do canal e grava a versão. */
function garantirCanal() {
  const versao = objetivo(CANAL);
  gravarScore(versao, PARTICIPANTE_VERSAO, VERSAO_CANAL);
  canal = { versao, nivel: objetivo(OBJ_NIVEL), rank: objetivo(OBJ_RANK), cargo: objetivo(OBJ_CARGO), recompensa: objetivo(OBJ_RECOMPENSA) };
}

/** Canal pronto para escrever (recria se alguém apagou um objective com /scoreboard; sem o vulpus_canal o chat fica vanilla). */
function canalValido() {
  if (!mundoCarregado) return undefined;
  if (!canal || !Object.values(canal).every((obj) => obj.isValid)) garantirCanal();
  return canal;
}

/**
 * Cargo pela primeira regra que valer: Admin (operador ou tag), Staff (tag ou nível de comando), Helper (tag).
 * @param {Player} player
 * @returns {Cargo | null}
 */
export function cargoDe(player) {
  try {
    if (player.playerPermissionLevel === PlayerPermissionLevel.Operator || player.hasTag(TAG_ADMIN)) return "admin";
    if (player.hasTag(TAG_STAFF_HEADER)) return "staff_header";
    if (player.hasTag(TAG_STAFF) || player.commandPermissionLevel >= CommandPermissionLevel.GameDirectors) return "staff";
    if (player.hasTag(TAG_HELPER_HEADER)) return "helper_header";
    if (player.hasTag(TAG_HELPER)) return "helper";
  } catch {
    return null;
  }
  return null;
}

/**
 * @param {Player} player
 * @returns {boolean} tag vulpus:kitsune
 */
export function ehKitsune(player) {
  try {
    return player.hasTag(TAG_KITSUNE);
  } catch {
    return false;
  }
}

/**
 * Selo do prefixo (glyph do cargo ou do rank, + kitsune), com §f…§r.
 * @param {Player} player
 * @returns {string}
 */
export function selo(player) {
  const cargo = cargoDe(player);
  const base = glyph(cargo ? CARGOS[cargo].glyph : infoNivel(player).rank.glyph);
  return ehKitsune(player) ? `${base} ${glyph(G.KITSUNE)}` : base;
}

/**
 * Grava o score só quando mudou.
 * @param {ScoreboardObjective} obj
 * @param {Player | string} participante  jogador ou jogador falso ("#versao")
 * @param {number} valor
 */
function gravarScore(obj, participante, valor) {
  let atual;
  try {
    atual = obj.getScore(participante);
  } catch {
    // Quem ainda não tem score lança ("Failed to resolve identity") em vez de devolver undefined.
    atual = undefined;
  }
  if (atual !== valor) obj.setScore(participante, valor);
}

/**
 * Registra uma linha extra em cima do nameTag (quem registra chama atualizarIdentidade quando ela muda).
 * Fica aqui para o sistema dono da linha importar este arquivo, e não o contrário (sem import circular).
 * @param {(player: Player) => string} fn  "" = sem a linha
 */
export function registrarMarcaNome(fn) {
  marcasNome.push(fn);
}

/**
 * Quem sabe o valor da recompensa na cabeça (Caçada) o informa aqui; o chat mostra em vermelho ao lado do nível.
 * @param {(player: Player) => number} fn
 */
export function registrarRecompensaCanal(fn) {
  valorRecompensa = fn;
}

/**
 * Linhas extras do nameTag (uma marca que falha só fica de fora).
 * @param {Player} player
 */
function marcasDe(player) {
  return marcasNome
    .map((fn) => {
      try {
        return fn(player);
      } catch (e) {
        registrarErro("Marca do nameTag", e);
        return "";
      }
    })
    .filter((linha) => linha !== "");
}

/**
 * nameTag (2 linhas: selo + cargo ou rank + nível / nome, mais as marcas registradas em cima) e canal do
 * chat, só o que mudou.
 * @param {Player} player
 */
export function atualizarIdentidade(player) {
  if (!player.isValid) return;
  const info = infoNivel(player);
  const cargo = cargoDe(player);
  const kitsune = ehKitsune(player);
  const marca = cargo ? CARGOS[cargo] : info.rank;
  const cla = tagDe(player);
  const prefixoCla = cla ? `§8[${tagPintada(cla)}§8]§r ` : "";
  const linha1 = `${prefixoCla}${glyph(marca.glyph)} ${marca.cor}${marca.nome} §7Nv ${info.nivel}${kitsune ? ` ${glyph(G.KITSUNE)}` : ""}`;
  const fixas = [...marcasDe(player), linha1].join("\n");
  linhasFixas.set(player.id, fixas);
  const nameTag = `${fixas}\n${nomeExibido(player, "§f", Math.floor(system.currentTick / PASSO_ANIMACAO))}`;
  const nomeFinal = player.hasTag(TAG_SUMIDO) ? "" : nameTag; // quem está "fora" fica sem nome em cima da cabeça
  if (player.nameTag !== nomeFinal) player.nameTag = nomeFinal;
  const apelido = apelidoDe(player);
  const temaNome = temaNomeDe(player);
  sincronizarTags(player, [
    cla ? `${TAG_CLA}${cla.tag}:${cla.cor}${cla.tema ? `:${cla.tema}` : ""}` : "",
    apelido ? TAG_NOME + encodeURIComponent(apelido) : "",
    temaNome ? TAG_TEMA + temaNome : "",
    emojiNomeDe(player) ? TAG_EMO + emojiNomeDe(player).charCodeAt(0).toString(16) : "",
    corMensagemDe(player) ? TAG_MSGCOR + corMensagemDe(player) : "",
  ]);
  const c = canalValido();
  if (!c) return;
  gravarScore(c.nivel, player, info.nivel);
  gravarScore(c.rank, player, info.rank.indice);
  gravarScore(c.cargo, player, cargo ? CARGOS[cargo].codigo : 0);
  gravarScore(c.recompensa, player, Math.max(0, Math.floor(valorRecompensa(player))));
  gravarScore(c.versao, PARTICIPANTE_CHAT_RAIO, config().chatLocalRaio);
}

/**
 * Deixa no jogador só as tags de clã, apelido e tema desejadas ("" = nenhuma daquele tipo).
 * @param {Player} player
 * @param {string[]} desejadas
 */
function sincronizarTags(player, desejadas) {
  const atuais = player.getTags().filter((t) => t.startsWith(TAG_CLA) || t.startsWith(TAG_NOME) || t.startsWith(TAG_TEMA) || t.startsWith(TAG_EMO) || t.startsWith(TAG_MSGCOR));
  for (const tag of atuais) if (!desejadas.includes(tag)) player.removeTag(tag);
  for (const tag of desejadas) if (tag && !atuais.includes(tag)) player.addTag(tag);
}

/**
 * atualizarIdentidade sem deixar erro escapar.
 * @param {Player} player
 */
function atualizarSeguro(player) {
  try {
    atualizarIdentidade(player);
  } catch (e) {
    registrarErro("Identidade", e);
  }
}

/**
 * Admin troca o cargo de alguém online: deixa só a tag do cargo escolhido (ou nenhuma).
 * @param {Player} autor
 * @param {Player} alvo
 * @param {Cargo | null} cargo  null = nenhum
 * @returns {boolean} se aplicou
 */
export function definirCargo(autor, alvo, cargo) {
  if (cargoDe(autor) !== "admin") {
    erro(autor, textos.CARGO_SO_ADMIN);
    return false;
  }
  if (!alvo.isValid) {
    erro(autor, geral.JOGADOR_OFFLINE);
    return false;
  }
  if (alvo.id === autor.id && cargo !== "admin") {
    erro(autor, textos.CARGO_PROPRIO_ADMIN);
    return false;
  }
  for (const [nome, tag] of TAGS_CARGO) {
    if (nome === cargo) {
      if (!alvo.hasTag(tag)) alvo.addTag(tag);
    } else if (alvo.hasTag(tag)) alvo.removeTag(tag);
  }
  atualizarIdentidade(alvo);
  const real = cargoDe(alvo);
  const nomeReal = real ? CARGOS[real].nome : null;
  ok(autor, textos.CARGO_OK(alvo.name, cargo ? CARGOS[cargo].nome : null));
  if (real !== cargo && nomeReal) msg(autor, textos.CARGO_CONTINUA(alvo.name, nomeReal));
  if (alvo.id !== autor.id) msg(alvo, textos.CARGO_AVISO(nomeReal));
  return true;
}

/**
 * Staff liga ou desliga o selo Kitsune de alguém online (só cosmético).
 * @param {Player} autor
 * @param {Player} alvo
 * @returns {boolean} se aplicou
 */
export function alternarKitsune(autor, alvo) {
  if (!ehStaff(autor)) {
    erro(autor, geral.SO_STAFF);
    return false;
  }
  if (!alvo.isValid) {
    erro(autor, geral.JOGADOR_OFFLINE);
    return false;
  }
  const ligado = !ehKitsune(alvo);
  if (ligado) alvo.addTag(TAG_KITSUNE);
  else alvo.removeTag(TAG_KITSUNE);
  atualizarIdentidade(alvo);
  ok(autor, textos.KITSUNE_OK(alvo.name, ligado));
  if (alvo.id !== autor.id) msg(alvo, textos.KITSUNE_AVISO(ligado));
  return true;
}

/**
 * Nome do cargo atual, ou null.
 * @param {Player} player
 */
function nomeCargo(player) {
  const cargo = cargoDe(player);
  return cargo ? CARGOS[cargo].nome : null;
}

/**
 * Lista online → escolher cargo (Admin/Staff/Helper/Nenhum) e alternar Kitsune.
 * Só admin muda cargo; staff alterna Kitsune.
 * @param {Player} player
 * @param {() => any} [voltar]
 */
export async function menuCargos(player, voltar) {
  if (!ehStaff(player)) {
    erro(player, geral.SO_STAFF);
    return;
  }
  const aqui = () => menuCargos(player, voltar);
  const pessoas = online().sort((a, b) => a.name.localeCompare(b.name));
  const lista = new Lista(textos.TITULO_CARGOS).texto(
    pessoas.length ? textos.CARGOS_ESCOLHA(cargoDe(player) === "admin") : textos.CARGOS_NINGUEM,
  );
  for (const pessoa of pessoas) {
    const id = pessoa.id;
    lista.botao(textos.BOTAO_PESSOA(selo(pessoa), pessoa.name, nomeCargo(pessoa)), ICONES.jogador, (p) =>
      menuPessoa(p, id, aqui),
    );
  }
  await lista.voltar(voltar).abrir(player);
}

/**
 * Cargo e Kitsune de uma pessoa online.
 * @param {Player} player
 * @param {string} alvoId
 * @param {() => any} voltar
 */
async function menuPessoa(player, alvoId, voltar) {
  const alvo = porId(alvoId);
  if (!alvo) {
    erro(player, geral.JOGADOR_OFFLINE);
    return voltar();
  }
  if (!ehStaff(player)) {
    erro(player, geral.SO_STAFF);
    return;
  }
  const aqui = () => menuPessoa(player, alvoId, voltar);
  const admin = cargoDe(player) === "admin";
  const atual = cargoDe(alvo);
  const lista = new Lista(textos.TITULO_CARGO_DE(alvo.name)).texto(
    textos.CORPO_CARGO({ nome: alvo.name, cargo: nomeCargo(alvo), kitsune: ehKitsune(alvo), admin }),
  );
  if (admin) {
    /** @type {[Cargo | null, string, string][]} */
    const opcoes = [
      ["admin", CARGOS.admin.nome, ICONES.staff],
      ["staff_header", CARGOS.staff_header.nome, ICONES.cargos],
      ["staff", CARGOS.staff.nome, ICONES.cargos],
      ["helper_header", CARGOS.helper_header.nome, ICONES.cargos],
      ["helper", CARGOS.helper.nome, ICONES.cargos],
      [null, textos.NENHUM, ICONES.nao],
    ];
    for (const [cargo, nome, icone] of opcoes) {
      lista.botao(textos.BOTAO_CARGO(nome, atual === cargo), icone, async (p) => {
        const pessoa = porId(alvoId);
        if (pessoa) definirCargo(p, pessoa, cargo);
        else erro(p, geral.JOGADOR_OFFLINE);
        await aqui();
      });
    }
  }
  lista.botao(textos.BOTAO_KITSUNE(ehKitsune(alvo)), ICONES.ranks, async (p) => {
    const pessoa = porId(alvoId);
    if (pessoa) alternarKitsune(p, pessoa);
    else erro(p, geral.JOGADOR_OFFLINE);
    await aqui();
  });
  if (apelidoDe(alvo) || temaNomeDe(alvo)) {
    lista.botao(textos.BOTAO_RESETAR_VISUAL, ICONES.apelido, async (p) => {
      resetarVisual(p, alvoId);
      await aqui();
    });
  }
  await lista.voltar(voltar).abrir(player);
}

const ALIAS_CARGO = /** @type {Record<string, Cargo>} */ ({ header_staff: "staff_header", header_helper: "helper_header" });

/**
 * "admin", "staff_header", "staff", "helper_header", "helper" ou "nenhum" (sem acento nem maiúscula; espaço e hífen valem como _) → cargo;
 * undefined se não for nenhum desses.
 * @param {unknown} texto
 * @returns {Cargo | null | undefined}
 */
function lerCargo(texto) {
  const limpo = String(texto ?? "")
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .trim()
    .toLowerCase();
  if (limpo === "nenhum") return null;
  const chave = limpo.replace(/[\s-]+/g, "_");
  if (ALIAS_CARGO[chave]) return ALIAS_CARGO[chave];
  return chave === "admin" || chave === "staff" || chave === "helper" || chave === "staff_header" || chave === "helper_header" ? chave : undefined;
}

aoSubirNivel((player) => atualizarIdentidade(player));
aoMudarVisual((player) => atualizarSeguro(player));
aoMudarCla((ids) => {
  for (const id of ids) {
    const player = porId(id);
    if (player) atualizarSeguro(player);
  }
});

world.afterEvents.worldLoad.subscribe(() => {
  try {
    mundoCarregado = true;
    garantirCanal();
  } catch (e) {
    registrarErro("Canal do chat", e);
  }
  for (const player of online()) atualizarSeguro(player);
});

world.afterEvents.playerSpawn.subscribe(({ player, initialSpawn }) => {
  if (!initialSpawn) {
    atualizarSeguro(player);
    return;
  }
  system.runTimeout(() => {
    if (player.isValid) atualizarSeguro(player);
  }, TICKS_PRIMEIRA);
});

system.runInterval(() => {
  for (const player of online()) atualizarSeguro(player);
}, TICKS_VARREDURA);

registrarComando(
  {
    nome: "cargo",
    descricao: textos.DESC_CARGO,
    staff: true,
    parametros: [
      { nome: "jogador", tipo: "jogador" },
      { nome: "cargo", tipo: "texto" },
    ],
  },
  (p, [alvo, texto]) => {
    if (!(alvo instanceof Player)) {
      erro(p, geral.JOGADOR_OFFLINE);
      return;
    }
    const cargo = lerCargo(texto);
    if (cargo === undefined) {
      erro(p, textos.CARGO_INVALIDO);
      return;
    }
    definirCargo(p, alvo, cargo);
  },
);

registrarComando(
  { nome: "kitsune", descricao: textos.DESC_KITSUNE, staff: true, parametros: [{ nome: "jogador", tipo: "jogador" }] },
  (p, [alvo]) => {
    if (!(alvo instanceof Player)) {
      erro(p, geral.JOGADOR_OFFLINE);
      return;
    }
    alternarKitsune(p, alvo);
  },
);

// Cores de nome animadas: redesenha o nameTag de quem usa uma, andando a onda de cores.
system.runInterval(() => {
  try {
    for (const p of online()) {
      const tema = temaNomeDe(p);
      if (!tema || TEMAS_COR[tema].modo !== "onda") continue;
      const fixas = linhasFixas.get(p.id);
      if (fixas === undefined) {
        atualizarIdentidade(p);
        continue;
      }
      // Só o nome anda: as linhas de cima vêm da última atualização completa (níveis, clã e cargo a refazem por evento).
      const nameTag = `${fixas}\n${nomeExibido(p, "§f", Math.floor(system.currentTick / PASSO_ANIMACAO))}`;
      if (p.nameTag !== nameTag) p.nameTag = nameTag;
    }
  } catch (e) {
    registrarErro("Identidade: animação do nome", e);
  }
}, INTERVALO_ANIMACAO);

world.afterEvents.playerLeave.subscribe(({ playerId }) => {
  linhasFixas.delete(playerId);
});
