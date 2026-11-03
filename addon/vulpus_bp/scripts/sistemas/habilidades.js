// @ts-check
// Pontos de Habilidade: o motor (eventos, benefícios e menus). As regras puras estão em habilidades_regras.js.
//
// Desempenho: os pontos ficam num cache em memória e são gravados em lote a cada 30 s (e quando a pessoa sai). O VeinMiner, o Tree
// Capitator e a colheita em área quebram poucos blocos por tick (system.runJob), um trabalho por pessoa de cada vez.
// Proteções: os blocos extras respeitam a base dos clãs (cla_terreno.bloqueio), o lobby e só valem no mundo normal (nada em minigame,
// duelo ou evento). Bloco posto pela própria pessoa não rende ponto nem puxa veio. Ferramenta gasta durabilidade (com Inquebrável) em
// cada bloco extra e para se quebrar. O saque vem da tabela do jogo com a ferramenta (Fortuna e Toque de Seda valem).
import { BlockPermutation, GameMode, Player, system, world } from "@minecraft/server";
import { ICONES } from "../config.js";
import { lerMundo, salvarMundo } from "../core/db.js";
import { Lista } from "../core/forms.js";
import { mostrarTitulo } from "../core/tela.js";
import { msg, registrarErro } from "../core/util.js";
import * as textos from "../textos/habilidades.js";
import { bloqueio } from "./cla_terreno.js";
import {
  BENEFICIOS,
  HABILIDADES,
  NIVEL_MAX,
  PERDA,
  PLANTAS,
  PONTOS_ABATE_PVP,
  SEMENTE,
  TETO_POR_MINUTO,
  XP_MINERIO,
  aplicarTeto,
  ehArvoreNatural,
  ehTronco,
  familiaMinerio,
  ligados,
  nivelDe,
  pontosDeBloco,
  pontosDeMonstro,
  progresso,
  raioColheita,
  tamanhoArvore,
  tamanhoVeio,
  tituloPvp,
  xpExtra,
} from "./habilidades_regras.js";
import { dentro as noLobby } from "./lobby.js";
import { emMinigame } from "./mg_estado.js";

/** @typedef {{ p: Record<string, number>, liga: Record<string, boolean>, n: string }} RegHab  pontos por habilidade, benefícios ligados, nome */
/** @typedef {import("@minecraft/server").Dimension} Dimension */
/** @typedef {{ x: number, y: number, z: number }} P */

const chReg = (/** @type {string} */ id) => `vulpus:hab:p:${id}`;
const CH_TOP = "vulpus:hab:top";
const MUNDO = new Set(["minecraft:overworld", "minecraft:nether", "minecraft:the_end"]);
const TICKS_GRAVAR = 30 * 20;
const POR_TICK = 4;
const MAX_COLOCADOS = 20000;
const BENEFICIO_DE = /** @type {Record<string, string>} */ ({ min: "veio", len: "arvore", faz: "colheita" });

/** @type {Map<string, RegHab>} */
const cache = new Map();
/** @type {Set<string>} */
const sujos = new Set();
/** @type {Map<string, Record<string, { min: number, soma: number }>>} */
const janelas = new Map();
/** Blocos que interessam (minério, tronco, abóbora, melancia) postos por jogadores: não rendem ponto nem entram em veio. */
const colocados = new Set();
/** @type {Set<string>} quem já tem um VeinMiner/Tree Capitator/colheita rodando */
const ocupados = new Set();
/** @type {Map<string, number[]>} freio do PvP por dupla */
const duplasPvp = new Map();

const chaveBloco = (/** @type {string} */ d, /** @type {P} */ p) => `${d}|${Math.floor(p.x)},${Math.floor(p.y)},${Math.floor(p.z)}`;
const semPrefixo = (/** @type {string} */ id) => id.replace(/^minecraft:/, "");

/** @param {string} id @returns {RegHab} */
export function habilidadesDe(id) {
  let r = cache.get(id);
  if (r) return r;
  const lido = lerMundo(chReg(id), undefined);
  /** @type {Record<string, number>} */
  const p = {};
  for (const h of HABILIDADES) p[h.id] = Number.isFinite(lido?.p?.[h.id]) ? Math.max(0, Math.floor(lido.p[h.id])) : 0;
  /** @type {Record<string, boolean>} */
  const liga = { veio: lido?.liga?.veio !== false, arvore: lido?.liga?.arvore !== false, colheita: lido?.liga?.colheita !== false };
  r = { p, liga, n: String(lido?.n ?? "").slice(0, 24) };
  cache.set(id, r);
  return r;
}

/** @param {string} id @param {string} hab */
export const nivelHab = (id, hab) => nivelDe(habilidadesDe(id).p[hab] ?? 0);

/**
 * Soma (ou tira) pontos, com o teto por minuto para ganhos. Avisa quando sobe de nível.
 * @param {Player} player @param {string} hab @param {number} pts
 */
function somar(player, hab, pts) {
  if (!pts) return;
  const r = habilidadesDe(player.id);
  let j = janelas.get(player.id);
  if (!j) janelas.set(player.id, (j = {}));
  const jan = j[hab] ?? (j[hab] = { min: 0, soma: 0 });
  const entra = aplicarTeto(jan, Math.floor(Date.now() / 60000), pts, /** @type {Record<string, number>} */ (TETO_POR_MINUTO)[hab] ?? 60);
  if (!entra) return;
  const antes = nivelDe(r.p[hab]);
  r.p[hab] = Math.max(0, (r.p[hab] ?? 0) + entra);
  r.n = player.name;
  sujos.add(player.id);
  const depois = nivelDe(r.p[hab]);
  if (depois > antes) avisarNivel(player, hab, depois);
}

/** @param {Player} player @param {string} hab @param {number} nivel */
function avisarNivel(player, hab, nivel) {
  const h = HABILIDADES.find((x) => x.id === hab);
  if (!h) return;
  mostrarTitulo(player, textos.SUBIU(h.cor, h.nome, nivel), { subtitulo: textos.SUBIU_SUB, entrada: 5, fica: 50, saida: 10 });
  const novo = /** @type {Record<string, [number, string][]>} */ (BENEFICIOS)[hab].find(([n]) => n === nivel);
  msg(player, textos.SUBIU_MSG(h.cor, h.nome, nivel, novo ? novo[1] : ""));
  try {
    player.playSound("random.levelup", { pitch: 1.2 });
  } catch {
    // sem som
  }
}

// ---------------------------------------------------------------------------------------------- gravação em lote e ranking
function gravar() {
  if (sujos.size === 0) return;
  const top = lerMundo(CH_TOP, {});
  /** @type {Record<string, { id: string, n: string, p: number }[]>} */
  const t = top && typeof top === "object" ? top : {};
  for (const id of sujos) {
    const r = cache.get(id);
    if (!r) continue;
    salvarMundo(chReg(id), r);
    for (const h of HABILIDADES) {
      const lista = (Array.isArray(t[h.id]) ? t[h.id] : []).filter((x) => x.id !== id);
      if (r.p[h.id] > 0) lista.push({ id, n: r.n, p: r.p[h.id] });
      lista.sort((a, b) => b.p - a.p);
      t[h.id] = lista.slice(0, 10);
    }
  }
  sujos.clear();
  salvarMundo(CH_TOP, t);
}
system.runInterval(() => {
  try {
    gravar();
  } catch (e) {
    registrarErro("Habilidades: gravar", e);
  }
}, TICKS_GRAVAR);
world.afterEvents.playerLeave.subscribe(({ playerId }) => {
  try {
    gravar();
  } catch (e) {
    registrarErro("Habilidades: gravar na saída", e);
  }
  cache.delete(playerId);
  janelas.delete(playerId);
  ocupados.delete(playerId);
});

// ---------------------------------------------------------------------------------------------- quem pode
/** @param {Player} p */
function vale(p) {
  try {
    const modo = p.getGameMode();
    return MUNDO.has(p.dimension.id) && !emMinigame(p) && modo !== GameMode.Creative && modo !== GameMode.Spectator;
  } catch {
    return false;
  }
}

/** Pode quebrar ali (base de clã alheia e lobby não)? @param {Player} p @param {string} dim @param {P} pos */
function podeQuebrar(p, dim, pos) {
  try {
    if (noLobby(dim, pos)) return false;
    return !bloqueio(p, dim, pos, "construir");
  } catch {
    return false;
  }
}

// ---------------------------------------------------------------------------------------------- ferramenta
/** @param {Player} p */
function ferramenta(p) {
  try {
    return p.getComponent("minecraft:inventory")?.container?.getItem(p.selectedSlotIndex);
  } catch {
    return undefined;
  }
}

/** Gasta 1 de durabilidade (com a chance de Inquebrável). Devolve false se a ferramenta quebrou ou mudou. @param {Player} p @param {string} tipo */
function gastar(p, tipo) {
  const inv = p.getComponent("minecraft:inventory")?.container;
  const slot = p.selectedSlotIndex;
  const it = inv?.getItem(slot);
  if (!inv || !it || it.typeId !== tipo) return false;
  const dur = it.getComponent("minecraft:durability");
  if (!dur) return true;
  const inq = it.getComponent("minecraft:enchantable")?.getEnchantment("unbreaking")?.level ?? 0;
  if (Math.random() * 100 < dur.getDamageChance(inq)) dur.damage += 1;
  if (dur.damage >= dur.maxDurability) {
    inv.setItem(slot, undefined);
    try {
      p.playSound("random.break");
    } catch {
      // sem som
    }
    return false;
  }
  inv.setItem(slot, it);
  return true;
}

/**
 * Quebra um bloco "como o jogador": saque da tabela do jogo com a ferramenta na mão (Fortuna e Toque de Seda valem).
 * @param {Dimension} dim @param {P} pos @param {Player} p @returns {import("@minecraft/server").ItemStack[] | undefined}
 */
function quebrar(dim, pos, p) {
  const b = dim.getBlock(pos);
  if (!b || b.isAir) return undefined;
  const loot = world.getLootTableManager().generateLootFromBlock(b, ferramenta(p)) ?? [];
  b.setType("minecraft:air");
  return loot;
}

/** @param {Dimension} dim @param {import("@minecraft/server").ItemStack[]} itens @param {P} onde */
function soltar(dim, itens, onde) {
  for (const it of itens) {
    try {
      dim.spawnItem(it, { x: onde.x + 0.5, y: onde.y + 0.5, z: onde.z + 0.5 });
    } catch {
      // chunk saindo
    }
  }
}

/** @param {Dimension} dim @param {number} n @param {P} onde */
function orbes(dim, n, onde) {
  for (let i = 0; i < n; i++) {
    try {
      dim.spawnEntity("minecraft:xp_orb", { x: onde.x + 0.5, y: onde.y + 0.5, z: onde.z + 0.5 });
    } catch {
      // chunk saindo
    }
  }
}

// ---------------------------------------------------------------------------------------------- benefícios
/**
 * Roda a quebra dos blocos extras em pedaços (POR_TICK por tick). Para se a pessoa sair, trocar de ferramenta ou ela quebrar.
 * @param {Player} p @param {Dimension} dim @param {P[]} alvos @param {P} origem @param {string} tipoFerr
 * @param {(pos: P, itens: import("@minecraft/server").ItemStack[]) => void} cadaUm
 */
function rodarQuebra(p, dim, alvos, origem, tipoFerr, cadaUm) {
  if (alvos.length === 0) return;
  ocupados.add(p.id);
  system.runJob(
    (function* () {
      try {
        let n = 0;
        for (const pos of alvos) {
          if (!p.isValid || ferramenta(p)?.typeId !== tipoFerr) break;
          const itens = quebrar(dim, pos, p);
          if (itens) cadaUm(pos, itens);
          if (!gastar(p, tipoFerr)) break;
          if (++n % POR_TICK === 0) yield;
        }
      } catch (e) {
        registrarErro("Habilidades: quebra em série", e);
      } finally {
        ocupados.delete(p.id);
      }
    })(),
  );
}

/** @param {Player} p @param {Dimension} dim @param {P} origem @param {string} id */
function veinMiner(p, dim, origem, id) {
  const max = tamanhoVeio(nivelHab(p.id, "min"));
  const fam = familiaMinerio(id);
  if (!max || !fam) return;
  const d = dim.id;
  const alvos = ligados(origem, (q) => {
    const b = dim.getBlock(q);
    return !!b && familiaMinerio(semPrefixo(b.typeId)) === fam && !colocados.has(chaveBloco(d, q)) && podeQuebrar(p, d, q);
  }, max, true, 6);
  const tipo = ferramenta(p)?.typeId ?? "";
  rodarQuebra(p, dim, alvos, origem, tipo, (_pos, itens) => {
    soltar(dim, itens, origem); // tudo cai onde a pessoa quebrou: fácil de pegar
    orbes(dim, /** @type {Record<string, number>} */ (XP_MINERIO)[fam] ?? 0, origem);
    somar(p, "min", pontosDeBloco(id)?.pts ?? 0);
  });
}

/** @param {Player} p @param {Dimension} dim @param {P} origem @param {string} id */
function treeCapitator(p, dim, origem, id) {
  const max = tamanhoArvore(nivelHab(p.id, "len"));
  if (!max) return;
  const d = dim.id;
  const alvos = ligados(origem, (q) => {
    const b = dim.getBlock(q);
    return !!b && semPrefixo(b.typeId) === id && !colocados.has(chaveBloco(d, q)) && podeQuebrar(p, d, q);
  }, max, true, 6);
  const idEm = (/** @type {P} */ q) => {
    try {
      const b = dim.getBlock(q);
      return b && !b.isAir ? semPrefixo(b.typeId) : "";
    } catch {
      return "";
    }
  };
  if (!ehArvoreNatural([origem, ...alvos], idEm)) return void msg(p, textos.NAO_E_ARVORE);
  const tipo = ferramenta(p)?.typeId ?? "";
  rodarQuebra(p, dim, alvos, origem, tipo, (_pos, itens) => {
    soltar(dim, itens, origem);
    somar(p, "len", 1);
  });
}

/** @param {Player} p @param {Dimension} dim @param {P} origem */
function colheitaEmArea(p, dim, origem) {
  const r = raioColheita(nivelHab(p.id, "faz"));
  if (!r) return;
  const d = dim.id;
  /** @type {P[]} */
  const alvos = [];
  for (let dx = -r; dx <= r; dx++) {
    for (let dz = -r; dz <= r; dz++) {
      if (!dx && !dz) continue;
      const q = { x: origem.x + dx, y: origem.y, z: origem.z + dz };
      const b = dim.getBlock(q);
      if (!b) continue;
      const id = semPrefixo(b.typeId);
      const pl = /** @type {Record<string, [string, number]>} */ (PLANTAS)[id];
      if (!pl || id === "sweet_berry_bush" || Number(b.permutation.getState(/** @type {any} */ (pl[0])) ?? 0) < pl[1] || !podeQuebrar(p, d, q)) continue;
      alvos.push(q);
    }
  }
  const tipo = ferramenta(p)?.typeId ?? "";
  // as plantas são lidas antes de quebrar (para saber qual replantar)
  const tipos = new Map(alvos.map((q) => [`${q.x},${q.z}`, semPrefixo(dim.getBlock(q)?.typeId ?? "")]));
  rodarQuebra(p, dim, alvos, origem, tipo, (pos, itens) => {
    const planta = tipos.get(`${pos.x},${pos.z}`) ?? "";
    const semente = /** @type {Record<string, string>} */ (SEMENTE)[planta];
    let replantou = false;
    if (semente) {
      for (const it of itens) {
        if (it.typeId === `minecraft:${semente}` && it.amount > 0) {
          if (it.amount === 1) itens.splice(itens.indexOf(it), 1);
          else it.amount -= 1;
          replantou = true;
          break;
        }
      }
    }
    if (replantou) {
      try {
        const estado = /** @type {Record<string, [string, number]>} */ (PLANTAS)[planta][0];
        dim.getBlock(pos)?.setPermutation(BlockPermutation.resolve(`minecraft:${planta}`, { [estado]: 0 }));
      } catch {
        // sem solo ou sem chunk: a semente fica no chão
      }
    }
    soltar(dim, itens, pos);
    somar(p, "faz", 1);
  });
}

// ---------------------------------------------------------------------------------------------- eventos
world.afterEvents.playerPlaceBlock.subscribe(({ player, block }) => {
  try {
    const id = semPrefixo(block.typeId);
    if (!pontosDeBloco(id, {}) && !familiaMinerio(id) && id !== "melon_block" && id !== "pumpkin") return;
    colocados.add(chaveBloco(block.dimension.id, block.location));
    if (colocados.size > MAX_COLOCADOS) colocados.delete(colocados.values().next().value ?? "");
    void player;
  } catch {
    // não essencial
  }
});

world.afterEvents.playerBreakBlock.subscribe(({ player, block, brokenBlockPermutation, itemStackBeforeBreak }) => {
  try {
    if (!vale(player)) return;
    const id = semPrefixo(brokenBlockPermutation.type.id);
    const chave = chaveBloco(block.dimension.id, block.location);
    if (colocados.delete(chave)) return; // posto pela própria pessoa (ou por outra): não rende e não puxa veio
    const r = pontosDeBloco(id, brokenBlockPermutation.getAllStates());
    if (!r) return;
    somar(player, r.hab, r.pts);
    if (!player.isSneaking || ocupados.has(player.id)) return;
    const ferr = itemStackBeforeBreak?.typeId ?? "";
    const reg = habilidadesDe(player.id);
    const origem = { x: block.location.x, y: block.location.y, z: block.location.z };
    if (r.hab === "min" && ferr.endsWith("_pickaxe") && reg.liga.veio) veinMiner(player, block.dimension, origem, id);
    else if (r.hab === "len" && ferr.endsWith("_axe") && reg.liga.arvore && ehTronco(id)) treeCapitator(player, block.dimension, origem, id);
    else if (r.hab === "faz" && ferr.endsWith("_hoe") && reg.liga.colheita) colheitaEmArea(player, block.dimension, origem);
  } catch (e) {
    registrarErro("Habilidades: quebra", e);
  }
});

world.afterEvents.entityDie.subscribe(({ deadEntity, damageSource }) => {
  try {
    const matador = damageSource.damagingEntity;
    if (deadEntity instanceof Player) {
      if (!MUNDO.has(deadEntity.dimension.id) || emMinigame(deadEntity)) return;
      if (matador instanceof Player && matador.id !== deadEntity.id) {
        somar(deadEntity, PERDA.morte_pvp.hab, -PERDA.morte_pvp.pts);
        if (!vale(matador)) return;
        const k = `${matador.id}>${deadEntity.id}`;
        const agora = Date.now();
        const l = (duplasPvp.get(k) ?? []).filter((t) => agora - t < 3600000);
        if (l.length < 3) {
          l.push(agora);
          somar(matador, "pvp", PONTOS_ABATE_PVP);
        }
        duplasPvp.set(k, l);
      } else somar(deadEntity, PERDA.morte_pve.hab, -PERDA.morte_pve.pts);
      return;
    }
    if (!(matador instanceof Player) || !vale(matador)) return;
    let monstro = false;
    try {
      monstro = deadEntity.matches({ families: ["monster"] });
    } catch {
      monstro = false;
    }
    if (!monstro) return;
    somar(matador, "com", pontosDeMonstro(semPrefixo(deadEntity.typeId)));
    const extra = xpExtra(nivelHab(matador.id, "com"));
    if (extra) orbes(deadEntity.dimension, extra, deadEntity.location);
  } catch (e) {
    registrarErro("Habilidades: abate", e);
  }
});

// ---------------------------------------------------------------------------------------------- perfil e menus
/** Linha para o perfil. @param {string} id */
export function linhaPerfilHabilidades(id) {
  const r = habilidadesDe(id);
  if (HABILIDADES.every((h) => !r.p[h.id])) return "";
  const titulo = tituloPvp(nivelDe(r.p.pvp));
  return textos.LINHA_PERFIL(HABILIDADES.map((h) => `${h.cor}${h.nome.slice(0, 3)} ${nivelDe(r.p[h.id])}`).join(" §8· "), titulo);
}

/** @param {Player} player @param {() => any} [voltar] */
export async function menuHabilidades(player, voltar) {
  const aqui = () => menuHabilidades(player, voltar);
  const r = habilidadesDe(player.id);
  const lista = new Lista(textos.TITULO).texto(textos.CORPO);
  for (const h of HABILIDADES) {
    const n = nivelDe(r.p[h.id]);
    const [atual, falta] = progresso(r.p[h.id]);
    lista.botao(textos.BOTAO(h.cor, h.nome, n, n >= NIVEL_MAX ? "" : `${atual}/${falta}`), h.icone, (p) => menuHabilidade(p, h.id, aqui));
  }
  await lista.voltar(voltar).abrir(player);
}

/** @param {Player} player @param {string} hab @param {() => any} voltar */
async function menuHabilidade(player, hab, voltar) {
  const aqui = () => menuHabilidade(player, hab, voltar);
  const h = HABILIDADES.find((x) => x.id === hab) ?? HABILIDADES[0];
  const r = habilidadesDe(player.id);
  const n = nivelDe(r.p[hab]);
  const [atual, falta] = progresso(r.p[hab]);
  const benef = /** @type {Record<string, [number, string][]>} */ (BENEFICIOS)[hab].map(([nv, txt]) => textos.BENEFICIO(nv <= n, nv, txt));
  const top = lerMundo(CH_TOP, {})?.[hab];
  const ranking = Array.isArray(top) ? top.map((x, i) => textos.RANK_LINHA(i + 1, x.n, nivelDe(x.p), x.id === player.id)) : [];
  const lista = new Lista(`${h.nome} · Nv ${n}`).texto(textos.DETALHE(h.cor, h.nome, n, r.p[hab], n >= NIVEL_MAX ? "" : `${atual}/${falta}`, /** @type {Record<string, string>} */ (textos.COMO_GANHAR)[hab], benef, ranking));
  const ben = BENEFICIO_DE[hab];
  if (ben) {
    const ligado = r.liga[ben] !== false;
    lista.botao(textos.BOTAO_LIGAR(ligado, /** @type {Record<string, string>} */ (textos.NOME_BENEFICIO)[ben]), ligado ? ICONES.sim : ICONES.nao, (p) => {
      const reg = habilidadesDe(p.id);
      reg.liga[ben] = !ligado;
      sujos.add(p.id);
      return aqui();
    });
  }
  await lista.voltar(voltar).abrir(player);
}
