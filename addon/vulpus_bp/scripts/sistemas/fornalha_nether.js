// @ts-check
// Fornalha do Nether: bloco próprio (vulpus:fornalha_nether) que se acende com isqueiro, nunca apaga, funde mais rápido que a comum
// e machuca quem encosta (como o cacto).
//
// COMO FUNCIONA (e por quê): o Bedrock NÃO deixa um bloco custom ter a tela de fornalha nem um inventário próprio. Por isso:
//  • tocar no bloco abre um menu do addon: escolhe-se o item e a quantidade; os itens SAEM do inventário e ficam numa fila guardada no mundo;
//  • cada fundição tem hora de início e tempo por item; os produtos vão ficando prontos com o tempo (mesmo com o jogador offline);
//  • "Coletar" entrega o que já saiu. Quebrar a fornalha (ou ela sumir) devolve TUDO: produtos prontos e as entradas que não fundiram;
//  • o dano ao encostar vem de um laço de script (o bloco custom não tem componente de dano), só nas fornalhas perto de jogadores.
// Regras puras e testadas em Node: core/fornalha_regras.js.
import { EntityDamageCause, EquipmentSlot, ItemStack, system, world } from "@minecraft/server";
import { ICONES } from "../config.js";
import { config, lerMundo, salvarMundo } from "../core/db.js";
import { Lista, perguntar } from "../core/forms.js";
import {
  ESTADO_ACESA, ID_BLOCO, ID_ISQUEIRO, adicionarPos, chavePos, coletar, criarTrabalho, donosDaFila, encosta, formatarEspera, lerPosicoes, lerShardBruto,
  levaDano, liquidar, msAteAcabar, posicoesOrfas, prontosDe, receitaDe, removerPos, RECEITAS, xpDeColeta,
} from "../core/fornalha_regras.js";
import { emModoStaff, ehStaff } from "../core/permissoes.js";
import { erro, msg, ok, registrarErro, rodarSeguro } from "../core/util.js";
import * as textos from "../textos/fornalha.js";

/** @typedef {import("@minecraft/server").Player} Player */
/** @typedef {import("@minecraft/server").Block} Block */
/** @typedef {import("@minecraft/server").Dimension} Dimension */
/** @typedef {import("../core/fornalha_regras.js").Pos} Pos */
/** @typedef {import("../core/fornalha_regras.js").Trabalho} Trabalho */

const CHAVE_POS = "vulpus:fn_pos";
const PREFIXO_FILA = "vulpus:fn_";
const PREFIXO_BACKUP = "vulpus:fn_bak_"; // cópia do texto de um pedaço ilegível/com lotes inválidos, antes de qualquer gravação por cima
const SHARDS = 16; // as filas ficam em 16 chaves do mundo (cada chave guarda até ~30 mil caracteres)
const MAX_POSICOES = 500;
const PASSO_DANO_TICKS = 10;
const PASSO_CONFERIR_TICKS = 200;
const RAIO_ATIVO = 48; // só mexe nas fornalhas a até tantos blocos de algum jogador
const ALCANCE_BUSCA = 2.6;
const NAO_MACHUCA = ["minecraft:item", "minecraft:xp_orb", "minecraft:arrow", "minecraft:armor_stand", "minecraft:painting", "minecraft:falling_block", "minecraft:tnt"];

/** @type {Pos[] | undefined} */
let posicoes;
/** @type {Map<string, Trabalho[]> | undefined} */
let filas;
/** Pedaços cujo texto original NÃO pôde ser guardado de reserva: não se grava por cima deles (senão as filas se perderiam). @type {Set<number>} */
const pedacosTravados = new Set();

/**
 * Lê um pedaço das filas pelo texto bruto. Se ele está ilegível ou teve lotes descartados, GUARDA o texto original numa chave de reserva
 * (vulpus:fn_bak_<n>) e registra o erro: a fornalha continua funcionando, mas nada é sobrescrito sem cópia.
 * @param {number} i
 */
function lerPedaco(i) {
  const chave = `${PREFIXO_FILA}${i}`;
  const bruto = world.getDynamicProperty(chave);
  const r = lerShardBruto(bruto);
  if ((!r.legivel || r.descartados > 0) && typeof bruto === "string") {
    let guardou = false;
    for (const sufixo of ["", "_b", "_c"]) {
      const bak = `${PREFIXO_BACKUP}${i}${sufixo}`;
      const atual = world.getDynamicProperty(bak);
      if (atual === bruto) {
        guardou = true;
        break;
      }
      if (atual === undefined) {
        try {
          world.setDynamicProperty(bak, bruto);
          guardou = true;
        } catch (e) {
          registrarErro(`Fornalha: não consegui guardar a cópia do pedaço ${i}`, e);
        }
        break;
      }
    }
    if (!guardou) pedacosTravados.add(i);
    registrarErro(
      `Fornalha: pedaço ${i} das filas ${r.legivel ? `com ${r.descartados} lote(s) inválido(s)` : "ilegível"}; texto original ${guardou ? "guardado em " + PREFIXO_BACKUP + i : "NÃO guardado (gravação nesse pedaço travada)"}`,
      new Error("dados das filas da Fornalha do Nether"),
    );
  }
  return r;
}

function carregar() {
  if (posicoes && filas) return { posicoes, filas };
  posicoes = lerPosicoes(lerMundo(CHAVE_POS));
  filas = new Map();
  for (let i = 0; i < SHARDS; i++) {
    for (const e of lerPedaco(i).itens) filas.set(e.k, e.f);
  }
  return { posicoes, filas };
}

/** @param {string} chave */
function shardDe(chave) {
  let h = 0;
  for (let i = 0; i < chave.length; i++) h = (h * 31 + chave.charCodeAt(i)) >>> 0;
  return h % SHARDS;
}

/** @param {number} shard @returns {boolean} */
function gravarShard(shard) {
  if (pedacosTravados.has(shard)) return false; // texto original sem cópia de reserva: não sobrescreve
  const { filas: f } = carregar();
  /** @type {{ k: string, f: Trabalho[] }[]} */
  const itens = [];
  for (const [k, fila] of f) if (shardDe(k) === shard && fila.length > 0) itens.push({ k, f: fila });
  return salvarMundo(`${PREFIXO_FILA}${shard}`, itens.length > 0 ? itens : undefined);
}

/**
 * Troca a fila de uma fornalha e grava. Se não coube no mundo, desfaz e devolve false (nada se perde).
 * @param {string} chave @param {Trabalho[]} fila
 */
function gravarFila(chave, fila) {
  const { filas: f } = carregar();
  const antes = f.get(chave);
  if (fila.length > 0) f.set(chave, fila);
  else f.delete(chave);
  if (gravarShard(shardDe(chave))) return true;
  if (antes) f.set(chave, antes);
  else f.delete(chave);
  return false;
}

/** @param {Block} b @returns {Pos} */
const posDe = (b) => ({ d: b.dimension.id, x: b.location.x, y: b.location.y, z: b.location.z });

/** @param {Pos} p */
const centro = (p) => ({ x: p.x + 0.5, y: p.y + 0.5, z: p.z + 0.5 });

/** @param {string} id */
function nomeBonito(id) {
  const s = id.replace(/^[a-z0-9_.-]+:/, "").replace(/_/g, " ");
  return s.charAt(0).toUpperCase() + s.slice(1);
}

/** @param {string} id */
function maxPilha(id) {
  try {
    return new ItemStack(id, 1).maxAmount;
  } catch {
    return 64;
  }
}

/**
 * Larga itens no chão (em pilhas do tamanho certo).
 * @param {Dimension} dim @param {{x:number,y:number,z:number}} loc @param {{ id: string, qtd: number }[]} itens
 */
function soltar(dim, loc, itens) {
  for (const { id, qtd } of itens) {
    let resta = qtd;
    const max = maxPilha(id);
    while (resta > 0) {
      const n = Math.min(resta, max);
      try {
        dim.spawnItem(new ItemStack(id, n), loc);
      } catch (e) {
        registrarErro(`Fornalha: soltar ${id}`, e);
      }
      resta -= n;
    }
  }
}

/**
 * Põe itens no inventário do jogador; o que não couber cai aos pés dele. Se algo falhar (jogador inválido, spawn recusado), cada pilha tem um
 * plano B: soltar no ponto da fornalha. Nunca engole item em silêncio.
 * @param {Player} player @param {{ id: string, qtd: number }[]} itens @param {Pos} [pos]  fornalha (plano B)
 */
function entregar(player, itens, pos) {
  for (const { id, qtd } of itens) {
    let resta = qtd;
    const max = maxPilha(id);
    while (resta > 0) {
      const n = Math.min(resta, max);
      resta -= n;
      try {
        const inv = player.getComponent("minecraft:inventory")?.container;
        const pilha = new ItemStack(id, n);
        const sobrou = inv ? inv.addItem(pilha) : pilha;
        if (sobrou) player.dimension.spawnItem(sobrou, player.location);
      } catch (e) {
        registrarErro(`Fornalha: entregar ${n}× ${id}`, e);
        if (pos) soltar(world.getDimension(pos.d), centro(pos), [{ id, qtd: n }]);
      }
    }
  }
}

/**
 * O que existe na posição agora: a fornalha, outro bloco (a fornalha sumiu) ou "desconhecido" (chunk não carregado).
 * @param {Pos} pos @returns {"fornalha" | "outro" | "desconhecido"}
 */
function situacao(pos) {
  try {
    const b = world.getDimension(pos.d).getBlock({ x: pos.x, y: pos.y, z: pos.z });
    if (!b) return "desconhecido";
    return b.typeId === ID_BLOCO ? "fornalha" : "outro";
  } catch {
    return "desconhecido";
  }
}

/**
 * Garante a posição na lista de fornalhas registradas (dano e conferência).
 * @param {Pos} pos @returns {"ok" | "cheio"}
 */
function garantirPos(pos) {
  const { posicoes: lista } = carregar();
  const r = adicionarPos(lista, pos, MAX_POSICOES);
  if (r.cheio) return "cheio";
  if (r.novo) {
    posicoes = r.lista;
    salvarMundo(CHAVE_POS, posicoes);
  }
  return "ok";
}

// ---------------------------------------------------------------- registro e devolução

/**
 * A fornalha sumiu (quebrada, explodida ou removida): devolve tudo o que havia nela (no chão, no ponto da fornalha) e esquece a posição.
 * Quem teve itens na fornalha (e quem a quebrou, se for outra pessoa) fica sabendo onde eles caíram.
 * @param {Pos} pos @param {Player} [quem]  quem quebrou, se foi um jogador
 */
function desfazer(pos, quem) {
  const { posicoes: lista, filas: f } = carregar();
  const chave = chavePos(pos);
  const fila = f.get(chave) ?? [];
  const itens = liquidar(fila, Date.now());
  if (itens.length > 0) {
    try {
      soltar(world.getDimension(pos.d), centro(pos), itens);
    } catch (e) {
      registrarErro("Fornalha: devolução", e);
      return; // não esquece a fila se não conseguiu devolver: tenta de novo na próxima conferência
    }
  }
  if (fila.length > 0) gravarFila(chave, []);
  posicoes = removerPos(lista, pos);
  salvarMundo(CHAVE_POS, posicoes);
  if (fila.length === 0) return;
  try {
    const onde = `${pos.x}, ${pos.y}, ${pos.z}`;
    const donos = donosDaFila(fila);
    const quemNome = quem?.name ?? "alguém ou uma explosão";
    for (const d of donos) {
      const dono = world.getAllPlayers().find((j) => j.id === d.id);
      if (dono && dono.id !== quem?.id) msg(dono, textos.DESFEITA_DONO(quemNome, onde));
    }
    if (quem && donos.some((d) => d.id !== quem.id)) msg(quem, textos.DESFEITA_AVISO(donos.filter((d) => d.id !== quem.id).map((d) => d.nome).join(", ")));
  } catch (e) {
    registrarErro("Fornalha: aviso da devolução", e);
  }
}

world.afterEvents.playerPlaceBlock.subscribe((ev) => {
  try {
    if (ev.block.typeId !== ID_BLOCO) return;
    if (garantirPos(posDe(ev.block)) === "cheio") {
      // não dá para registrar (limite do servidor): desfaz a colocação e devolve o bloco, sem perder nada
      ev.block.setType("minecraft:air");
      entregar(ev.player, [{ id: ID_BLOCO, qtd: 1 }]);
      erro(ev.player, "§cO servidor já tem fornalhas do Nether demais. Quebre uma antes de colocar outra.");
    }
  } catch (e) {
    registrarErro("Fornalha: colocar", e);
  }
});

world.afterEvents.playerBreakBlock.subscribe((ev) => {
  try {
    if (ev.brokenBlockPermutation.type.id !== ID_BLOCO) return;
    desfazer(posDe(ev.block), ev.player);
  } catch (e) {
    registrarErro("Fornalha: quebrar", e);
  }
});

world.afterEvents.blockExplode.subscribe((ev) => {
  try {
    if (ev.explodedBlockPermutation.type.id !== ID_BLOCO) return;
    desfazer(posDe(ev.block));
  } catch (e) {
    registrarErro("Fornalha: explosão", e);
  }
});

// ---------------------------------------------------------------- acender e usar

/**
 * Gasta 1 de durabilidade do isqueiro na mão (fora do criativo).
 * @param {Player} player
 */
function gastarIsqueiro(player) {
  if (String(player.getGameMode()).toLowerCase() === "creative") return;
  const equip = player.getComponent("minecraft:equippable");
  const item = equip?.getEquipment(EquipmentSlot.Mainhand);
  if (!equip || !item || item.typeId !== ID_ISQUEIRO) return;
  const dur = item.getComponent("minecraft:durability");
  if (!dur) return;
  if (dur.damage + 1 >= dur.maxDurability) {
    equip.setEquipment(EquipmentSlot.Mainhand, undefined);
    player.playSound("random.break");
  } else {
    dur.damage += 1;
    equip.setEquipment(EquipmentSlot.Mainhand, item);
  }
}

/** @param {Player} player @param {Block} block */
function acender(player, block) {
  block.setPermutation(block.permutation.withState(/** @type {any} */ (ESTADO_ACESA), true));
  gastarIsqueiro(player);
  player.playSound("fire.ignite");
  try {
    block.dimension.spawnParticle("minecraft:basic_flame_particle", { x: block.location.x + 0.5, y: block.location.y + 1.05, z: block.location.z + 0.5 });
  } catch {
    // partícula é só enfeite
  }
  ok(player, textos.ACESA_MSG);
}

/**
 * Itens do inventário que a fornalha sabe fundir (agrupados por tipo; itens com nome ou descrição própria ficam de fora).
 * @param {Player} player
 * @returns {[string, number][]}
 */
function fundiveis(player) {
  const inv = player.getComponent("minecraft:inventory")?.container;
  /** @type {Map<string, number>} */
  const mapa = new Map();
  if (!inv) return [];
  for (let i = 0; i < inv.size; i++) {
    const item = inv.getItem(i);
    if (!item || !receitaDe(item.typeId) || item.nameTag !== undefined || item.getLore().length > 0) continue;
    mapa.set(item.typeId, (mapa.get(item.typeId) ?? 0) + item.amount);
  }
  return [...mapa];
}

/**
 * Tira `qtd` itens do tipo do inventário. Devolve quantos saíram de verdade.
 * @param {Player} player @param {string} id @param {number} qtd
 */
function tirar(player, id, qtd) {
  const inv = player.getComponent("minecraft:inventory")?.container;
  if (!inv) return 0;
  let falta = qtd;
  for (let i = 0; i < inv.size && falta > 0; i++) {
    const item = inv.getItem(i);
    if (!item || item.typeId !== id || item.nameTag !== undefined || item.getLore().length > 0) continue;
    const t = Math.min(falta, item.amount);
    if (t === item.amount) inv.setItem(i, undefined);
    else {
      item.amount -= t;
      inv.setItem(i, item);
    }
    falta -= t;
  }
  return qtd - falta;
}

/** @param {{ id: string, qtd: number }[]} itens */
const resumo = (itens) => itens.map((i) => `${i.qtd}× ${nomeBonito(i.id)}`).join(", ");

/**
 * Escolha do item e da quantidade.
 * @param {Player} player @param {Pos} pos @param {() => any} voltar
 */
async function escolherItem(player, pos, voltar) {
  const cfg = config();
  const lista = new Lista(textos.ESCOLHA_TITULO).texto(textos.ESCOLHA_CORPO);
  const itens = fundiveis(player);
  if (itens.length === 0) lista.texto(textos.SEM_ITENS);
  for (const [id, tenho] of itens) {
    const produto = RECEITAS[id].produto;
    lista.botao(textos.OPCAO_ITEM(nomeBonito(id), tenho, nomeBonito(produto)), ICONES.nova, async (p) => {
      const max = Math.min(tenho, cfg.fornalhaMaxLote);
      const r = await perguntar(p, textos.TITULO, [{ tipo: "numero", rotulo: textos.PERGUNTA_QTD(nomeBonito(id)), padrao: max, min: 1, max }]);
      if (r) await iniciar(p, pos, id, Number(r[0]));
      await voltar();
    });
  }
  await lista.voltar(voltar).abrir(player);
}

/**
 * Começa uma fundição: confere tudo ANTES de tirar os itens e, se a gravação falhar, devolve.
 * @param {Player} player @param {Pos} pos @param {string} id @param {number} qtd
 */
async function iniciar(player, pos, id, qtd) {
  const cfg = config();
  if (!cfg.fornalhaLigada) {
    msg(player, textos.DESLIGADA);
    return;
  }
  if (!(await blocoConfere(player, pos))) return; // a fornalha sumiu (ou não dá para saber): nada é tirado do jogador
  if (garantirPos(pos) === "cheio") {
    erro(player, textos.SEM_REGISTRO);
    return;
  }
  const chave = chavePos(pos);
  const { filas: f } = carregar();
  const fila = f.get(chave) ?? [];
  const novo = criarTrabalho({ dono: player.id, nome: player.name, entrada: id, qtd, velocidade: cfg.fornalhaVelocidade, agora: Date.now(), fila, maxFila: cfg.fornalhaMaxFila, maxLote: cfg.fornalhaMaxLote });
  if (novo.ok === false) {
    erro(player, novo.motivo === "fila_cheia" ? textos.FILA_CHEIA : textos.QTD_INVALIDA);
    return;
  }
  const saiu = tirar(player, id, qtd);
  if (saiu < qtd) {
    if (saiu > 0) entregar(player, [{ id, qtd: saiu }]);
    erro(player, textos.FALTOU_ITEM);
    return;
  }
  if (!gravarFila(chave, [...fila, novo.trabalho])) {
    entregar(player, [{ id, qtd }]);
    erro(player, "§cA fornalha não conseguiu guardar a fundição agora. Seus itens foram devolvidos.");
    return;
  }
  ok(player, textos.COMECOU(qtd, nomeBonito(id), formatarEspera(msAteAcabar(novo.trabalho, Date.now()))));
}

/**
 * Confere que a fornalha ainda existe antes de mexer nos itens do jogador. Se o bloco foi trocado por outro (quebrado, movido, comando), devolve
 * o que a fila guardava e avisa; se o chunk não está carregado, não dá para saber e a ação é recusada (nada se perde).
 * @param {Player} player @param {Pos} pos @returns {Promise<boolean>} true = pode continuar
 */
async function blocoConfere(player, pos) {
  const s = situacao(pos);
  if (s === "fornalha") return true;
  if (s === "outro") {
    desfazer(pos, undefined);
    msg(player, textos.SUMIU);
  } else {
    msg(player, textos.SEM_CONFERIR);
  }
  return false;
}

/** @param {Player} player @param {Pos} pos */
async function coletarDe(player, pos) {
  if (!(await blocoConfere(player, pos))) return;
  const chave = chavePos(pos);
  const { filas: f } = carregar();
  const fila = f.get(chave) ?? [];
  const r = coletar(fila, Date.now(), player.id, ehStaff(player));
  if (r.entregar.length === 0) {
    msg(player, textos.NADA_PRONTO);
    return;
  }
  // grava a fila nova ANTES de entregar: se não gravar, nada sai (não há como duplicar)
  if (!gravarFila(chave, r.fila)) {
    erro(player, "§cNão consegui atualizar a fornalha agora. Tente de novo.");
    return;
  }
  entregar(player, r.entregar, pos);
  // XP como na fornalha comum (só das receitas com valor conferido; veja XP_CONFERIDO em core/fornalha_regras.js)
  const xp = xpDeColeta(r.xp, Math.random());
  if (xp > 0) {
    try {
      player.addExperience(xp);
    } catch (e) {
      registrarErro("Fornalha: XP", e);
    }
  }
  ok(player, textos.COLETOU(resumo(r.entregar)) + (xp > 0 ? textos.XP_GANHO(xp) : ""));
}

/**
 * Menu da fornalha.
 * @param {Player} player @param {Pos} pos
 */
async function menu(player, pos) {
  if (!(await blocoConfere(player, pos))) return;
  const cfg = config();
  const agora = Date.now();
  const { filas: f } = carregar();
  const fila = f.get(chavePos(pos)) ?? [];
  const meus = coletar(fila, agora, player.id, ehStaff(player)).entregar.reduce((s, i) => s + i.qtd, 0);
  const linhas = fila.map((t) => textos.LINHA_FILA(t.nome || "?", prontosDe(t, agora), t.qtd, nomeBonito(t.produto), formatarEspera(msAteAcabar(t, agora))));
  const aqui = () => menu(player, pos);
  await new Lista(textos.TITULO)
    .texto(`${textos.CORPO(cfg.fornalhaVelocidade, cfg.fornalhaMaxFila, cfg.fornalhaMaxLote)}\n\n${linhas.length > 0 ? linhas.join("\n") : textos.FILA_VAZIA}`)
    .botao(textos.BOTAO_FUNDIR, ICONES.nova, (p) => escolherItem(p, pos, aqui))
    .botao(textos.BOTAO_COLETAR(meus), ICONES.sim, async (p) => {
      await coletarDe(p, pos);
      await menu(p, pos);
    })
    .botao(textos.BOTAO_ATUALIZAR, ICONES.tempo, aqui)
    .abrir(player);
}

world.beforeEvents.playerInteractWithBlock.subscribe((ev) => {
  try {
    if (ev.block.typeId !== ID_BLOCO) return;
    const player = ev.player;
    const seguraIsqueiro = ev.itemStack?.typeId === ID_ISQUEIRO;
    // agachado com um bloco/item na mão: deixa colocar o bloco ao lado, como em qualquer outro bloco
    if (player.isSneaking && ev.itemStack && !seguraIsqueiro) return;
    ev.cancel = true;
    if (!ev.isFirstEvent) return;
    const block = ev.block;
    const pos = posDe(block);
    system.run(() => {
      rodarSeguro(player, "Fornalha do Nether", async () => {
        if (!player.isValid) return;
        if (!config().fornalhaLigada) {
          msg(player, textos.DESLIGADA);
          return;
        }
        if (block.permutation.getState(/** @type {any} */ (ESTADO_ACESA)) !== true) {
          if (seguraIsqueiro) acender(player, block);
          else msg(player, textos.APAGADA);
          return;
        }
        await menu(player, pos);
      });
    });
  } catch (e) {
    registrarErro("Fornalha: interação", e);
  }
});

// ---------------------------------------------------------------- dano ao encostar (como o cacto)

/** @param {import("@minecraft/server").Entity} ent */
function aplicavel(ent) {
  const ehJogador = ent.typeId === "minecraft:player";
  let modo = "survival";
  if (ehJogador) modo = String(/** @type {Player} */ (ent).getGameMode()).toLowerCase();
  return levaDano({
    temVida: ent.getComponent("minecraft:health") !== undefined,
    ehJogador,
    modo,
    modoStaff: ehJogador && emModoStaff(/** @type {Player} */ (ent)),
  });
}

system.runInterval(() => {
  try {
    const cfg = config();
    if (!cfg.fornalhaLigada || cfg.fornalhaDano <= 0) return;
    const { posicoes: lista } = carregar();
    if (lista.length === 0) return;
    const jogadores = world.getAllPlayers();
    if (jogadores.length === 0) return;
    for (const pos of lista) {
      // só as fornalhas perto de algum jogador (poupa o servidor)
      const perto = jogadores.some((j) => j.dimension.id === pos.d && Math.abs(j.location.x - pos.x) < RAIO_ATIVO && Math.abs(j.location.z - pos.z) < RAIO_ATIVO && Math.abs(j.location.y - pos.y) < RAIO_ATIVO);
      if (!perto) continue;
      const dim = world.getDimension(pos.d);
      for (const ent of dim.getEntities({ location: centro(pos), maxDistance: ALCANCE_BUSCA, excludeTypes: NAO_MACHUCA })) {
        if (!ent.isValid || !aplicavel(ent)) continue;
        const ehJogador = ent.typeId === "minecraft:player";
        if (encosta(ent.location, pos, ehJogador ? 0.6 : 0.5, ehJogador ? 1.8 : 1.0)) ent.applyDamage(cfg.fornalhaDano, { cause: EntityDamageCause.contact });
      }
    }
  } catch (e) {
    registrarErro("Fornalha: dano", e);
  }
}, PASSO_DANO_TICKS);

// ---------------------------------------------------------------- conferência: fornalha que sumiu por outro meio (pistão, comando)

system.runInterval(() => {
  try {
    const { posicoes: lista, filas: f } = carregar();
    // filas guardadas cuja posição NÃO está registrada (bloco colocado por comando/estrutura, ou posição perdida): se o bloco não existe mais,
    // devolve tudo; se existe, passa a registrá-lo (dano e conferência)
    for (const pos of posicoesOrfas(f.keys(), lista)) {
      const s = situacao(pos);
      if (s === "outro") desfazer(pos);
      else if (s === "fornalha") garantirPos(pos);
    }
    for (const pos of [...lista]) {
      /** @type {Block | undefined} */
      let b;
      try {
        b = world.getDimension(pos.d).getBlock({ x: pos.x, y: pos.y, z: pos.z });
      } catch {
        continue; // chunk descarregado: não dá para saber
      }
      if (b && b.typeId !== ID_BLOCO) desfazer(pos);
    }
  } catch (e) {
    registrarErro("Fornalha: conferência", e);
  }
}, PASSO_CONFERIR_TICKS);
