// @ts-check
// Molduras da VULPUS: a invisível (todos), as 12 Kitsune (bordas nos temas das bandeiras) e a de Booster.
// A moldura é um BLOCO de verdade (vulpus:moldura_<estilo>, gerado por tools/gerar_molduras.py): coloca e quebra como bloco, solta o
// próprio item e prende na parede, no chão ou no teto pela face clicada. O item que ela mostra vive numa entidade de exibição
// (vulpus:moldura_item) sem caixa, sem sombra e sem dano, criada e removida aqui junto com o bloco.
// - Clicar com um item na mão põe o item (se já tem, troca). Mão vazia gira o item (45 graus). Agachado + mão vazia tira o item.
// - Agachado com um bloco na mão, o clique constrói normalmente do lado da moldura.
// - Quebrar a moldura devolve a moldura e o item. Respeita as bases de clã e o lobby como qualquer construção (a staff e o dono passam).
// - O item de cada moldura fica também registrado no mundo: se algo tirar ou mover a entidade de exibição (limpeza, comando, outro
//   sistema), a varredura refaz a entidade no lugar certo.
// - As molduras antigas (entidade vulpus:moldura) viram bloco sozinhas (migração no fim deste arquivo).
import { BlockPermutation, EnchantmentType, EquipmentSlot, GameMode, ItemStack, Player, system, world } from "@minecraft/server";
import { lerMundo, salvarMundo } from "../core/db.js";
import { contarTipo, deveRefazer, encolherIndice, faltaNoBalanco, gravouIgual, indiceCabe, montarRegistro, registrarFalta } from "../core/moldura_regras.js";
import { ehStaff } from "../core/permissoes.js";
import { msg, registrarErro, som } from "../core/util.js";
import { ID_INVISIVEL, MOLDURAS } from "../textos/loja_molduras.js";
import { bloqueio } from "./cla_terreno.js";
import { dentro as noLobby } from "./lobby.js";

/** @typedef {import("@minecraft/server").Entity} Entity */
/** @typedef {import("@minecraft/server").Block} Block */
/** @typedef {import("@minecraft/server").Dimension} Dimension */

const EXIBIDOR = "vulpus:moldura_item";
const ANTIGA = "vulpus:moldura";
const TODAS = new Set([ID_INVISIVEL, ...MOLDURAS.map((m) => m.id)]);
/** id do item antigo -> índice do estilo da entidade antiga (0 = invisível). */
const ID_DO_ESTILO = new Map([[0, ID_INVISIVEL], ...MOLDURAS.map((m) => /** @type {[number, string]} */ ([m.estilo, m.id]))]);
const CHAVE_INDICE = "vulpus:molduras_itens";
/** Conferências seguidas em que a entidade de cada moldura não foi achada (só em memória). @type {Record<string, number>} */
const faltasDeEntidade = {};

/** Direção para onde a frente da moldura olha (a face clicada) -> [dx, dy, dz, giro da entidade (yaw)]. */
const FACES = /** @type {Record<string, [number, number, number, number]>} */ ({
  north: [0, 0, -1, 180],
  south: [0, 0, 1, 0],
  east: [1, 0, 0, 270],
  west: [-1, 0, 0, 90],
  up: [0, 1, 0, 0],
  down: [0, -1, 0, 0],
});
/** Giro da entidade pela direção do jogador (só vale no chão e no teto; é o mesmo desenho dos blocos de decoração). */
const GIRO_CARDINAL = /** @type {Record<string, number>} */ ({ north: 180, west: 90, south: 0, east: 270 });
/** Giro da moldura de antigamente (entidade) -> face em que ela estava: serve só para converter. */
const ANTIGA_LADOS = /** @type {Record<number, string>} */ ({ 180: "north", 0: "south", 270: "east", 90: "west" });

const mensagens = {
  protegido: "§cEsse lugar é protegido.",
  suporte: "§7A moldura precisa de um bloco para ficar presa.",
  tirou: "§7Item guardado de volta.",
  recusou: "§cA moldura não aceitou o item. Ele continua com você.",
  restaurado: "§eSeu item foi devolvido.",
};

/** @param {Player} p @param {Dimension} dim @param {{ x: number, y: number, z: number }} pos */
function protegido(p, dim, pos) {
  try {
    if (ehStaff(p)) return false; // a staff e o dono mexem em qualquer lugar (inclusive no lobby)
    if (noLobby(dim.id, pos)) return true;
    return !!bloqueio(p, dim.id, pos, "construir");
  } catch {
    return true;
  }
}

/** @param {string | undefined} id */
const ehMoldura = (id) => !!id && TODAS.has(id);

/** Centro do bloco. @param {Block} b */
const centro = (b) => ({ x: b.location.x + 0.5, y: b.location.y + 0.5, z: b.location.z + 0.5 });

/** @param {Block} b @returns {string} face em que a moldura está presa (a face clicada) */
const faceDe = (b) => String(b.permutation.getState("minecraft:block_face") ?? "north");

/** Giro da entidade de exibição e o "lado" (0 parede, 1 chão, 2 teto) de um bloco de moldura. @param {Block} b */
function posturaDe(b) {
  const face = faceDe(b);
  if (face === "up" || face === "down") {
    const card = String(b.permutation.getState("minecraft:cardinal_direction") ?? "north");
    return { yaw: GIRO_CARDINAL[card] ?? 0, lado: face === "up" ? 1 : 2 };
  }
  return { yaw: (FACES[face] ?? FACES.north)[3], lado: 0 };
}

/** @param {Dimension} dim @param {{ x: number, y: number, z: number }} c @returns {Entity | undefined} */
function exibidorEm(dim, c) {
  for (const e of dim.getEntities({ type: EXIBIDOR, location: c, maxDistance: 0.45 })) if (e.isValid) return e;
  return undefined;
}

/** @param {Entity} e @returns {ItemStack | undefined} */
function itemDe(e) {
  try {
    return e.getComponent("minecraft:equippable")?.getEquipment(EquipmentSlot.Mainhand);
  } catch {
    return undefined;
  }
}

// ───────────────────────────── registro do item de cada moldura (para refazer a entidade se ela sumir)
/** @param {string} dimId @param {{ x: number, y: number, z: number }} p */
const chaveDe = (dimId, p) => `${dimId}|${Math.floor(p.x)}|${Math.floor(p.y)}|${Math.floor(p.z)}`;

/** @typedef {import("../core/moldura_regras.js").Registro} Registro */

/** @returns {Record<string, Registro>} */
function lerIndice() {
  const v = lerMundo(CHAVE_INDICE);
  return v && typeof v === "object" ? v : {};
}

/** @param {string} chave @param {Registro | undefined} reg @returns {boolean} se o índice foi gravado */
function gravarRegistro(chave, reg) {
  let indice = lerIndice();
  if (reg) indice[chave] = reg;
  else delete indice[chave];
  if (!indiceCabe(indice)) indice = encolherIndice(indice); // tira os detalhes dos mais antigos, nunca o registro
  if (indiceCabe(indice)) {
    salvarMundo(CHAVE_INDICE, indice);
    return true;
  }
  // sem espaço: a moldura continua com o item na entidade, mas SEM registro de reserva. Não é silencioso: fica no log para a staff ver.
  registrarErro("Molduras: registro não coube no índice (item sem cópia de reserva)", new Error(`${Object.keys(indice).length} registros, chave ${chave}`));
  return false;
}

/** O que identifica o item além do tipo (nome, lore, dano, encantos), para refazer a entidade sem "empobrecer" a espada. @param {ItemStack} item @param {number} giro @returns {Registro} */
function registroDe(item, giro) {
  /** @type {[string, number][]} */
  let ench = [];
  let dano = 0;
  let lore = /** @type {string[]} */ ([]);
  try {
    ench = (item.getComponent("minecraft:enchantable")?.getEnchantments() ?? []).map((e) => /** @type {[string, number]} */ ([e.type.id, e.level]));
  } catch {
    /* item sem encantamentos */
  }
  try {
    dano = item.getComponent("minecraft:durability")?.damage ?? 0;
  } catch {
    /* item sem durabilidade */
  }
  try {
    lore = item.getLore();
  } catch {
    /* sem lore */
  }
  return montarRegistro({ id: item.typeId, nome: item.nameTag ?? "", lore, dano, ench }, giro);
}

/** Assinatura comparável do item (tipo, quantidade, nome, lore, dano, encantos). @param {ItemStack} item */
function assinaturaDe(item) {
  const r = registroDe(item, 0);
  return { id: r.id, qtd: item.amount, nome: r.nome, lore: r.lore, dano: r.dano, ench: r.ench };
}

/** Grava o item no slot da entidade e FALHA se o jogo disser que não gravou (retorno false). @param {Entity} ex @param {ItemStack | undefined} item */
function gravarNoSlot(ex, item) {
  const eq = ex.getComponent("minecraft:equippable");
  if (!eq) throw new Error("entidade sem equippable");
  if (eq.setEquipment(EquipmentSlot.Mainhand, item) === false) throw new Error("setEquipment devolveu false");
}

/** Refaz o item a partir do registro. @param {Registro} reg @returns {ItemStack} */
function itemDoRegistro(reg) {
  const item = new ItemStack(reg.id, 1);
  if (reg.nome) item.nameTag = reg.nome;
  try {
    if (reg.lore?.length) item.setLore(reg.lore);
    if (reg.dano) {
      const d = item.getComponent("minecraft:durability");
      if (d) d.damage = Math.min(reg.dano, d.maxDurability);
    }
    const enc = item.getComponent("minecraft:enchantable");
    if (enc) for (const [id, level] of reg.ench ?? []) enc.addEnchantment({ type: new EnchantmentType(id), level });
  } catch (e) {
    registrarErro("Molduras: refazer item", e);
  }
  return item;
}

/** Estado "cheia" do bloco (a invisível some de vez quando tem item). @param {Block} b @param {boolean} cheia */
function marcarCheia(b, cheia) {
  try {
    const estado = /** @type {any} */ ("vulpus:cheia"); // estado próprio do bloco (fora da lista de estados do jogo nos tipos)
    if (b.permutation.getState(estado) !== cheia) b.setPermutation(b.permutation.withState(estado, cheia));
  } catch (e) {
    registrarErro("Molduras: estado", e);
  }
}

/** Cria a entidade de exibição já com o item. @param {Block} b @param {ItemStack} item @param {number} giro @returns {Entity} */
function criarExibidor(b, item, giro) {
  const { yaw, lado } = posturaDe(b);
  const ex = b.dimension.spawnEntity(EXIBIDOR, centro(b));
  try {
    ex.setRotation({ x: 0, y: yaw });
    ex.setProperty("vulpus:lado", lado);
    ex.setProperty("vulpus:giro", giro);
    gravarNoSlot(ex, item);
  } catch (e) {
    try {
      ex.remove(); // não deixa uma entidade vazia e sem registro para trás
    } catch {
      /* já inválida */
    }
    throw e;
  }
  return ex;
}

/**
 * Põe (ou troca) o item mostrado e CONFERE que o jogo aceitou: o retorno de setEquipment (false = não gravou) E uma leitura de volta que
 * compara tipo, quantidade, nome, lore, dano e encantos (só o tipo não distinguiria uma troca por item do mesmo tipo). Numa troca o slot
 * é esvaziado antes de gravar, para uma gravação que falhou aparecer como slot vazio e não como "o item antigo, que parece certo".
 * Se não aceitou, desfaz tudo e devolve ok=false: quem chamou NÃO pode tirar o item da mão.
 * `antes` é o item que estava na moldura (só vale com ok=true; quem chamou entrega ao jogador).
 * `orfao` é o item de antes quando NEM o desfazer conseguiu recolocá-lo (quem chamou entrega ao jogador: nunca se perde).
 * @param {Block} b @param {ItemStack} item
 * @returns {{ ok: boolean, antes: ItemStack | undefined, orfao?: ItemStack }}
 */
function guardar(b, item) {
  const c = centro(b);
  const ex = exibidorEm(b.dimension, c);
  const antes = ex ? itemDe(ex) : undefined;
  const esperada = assinaturaDe(item);
  let alvo = ex;
  let criado = false;
  let aceitou = false;
  try {
    if (alvo) {
      if (antes) gravarNoSlot(alvo, undefined); // esvazia primeiro: falha de gravação fica visível
      gravarNoSlot(alvo, item);
    } else {
      alvo = criarExibidor(b, item, 0);
      criado = true;
    }
    const lido = alvo ? itemDe(alvo) : undefined;
    aceitou = !!lido && gravouIgual(esperada, assinaturaDe(lido));
  } catch (e) {
    registrarErro("Molduras: guardar", e);
  }
  if (!aceitou) {
    // desfaz: a moldura volta a ficar como estava e o item continua com o jogador
    /** @type {ItemStack | undefined} */
    let orfao;
    try {
      if (criado && alvo) alvo.remove();
      else if (alvo && antes) {
        gravarNoSlot(alvo, antes);
        const lido = itemDe(alvo);
        if (!lido || !gravouIgual(assinaturaDe(antes), assinaturaDe(lido))) orfao = antes; // nem o desfazer gravou: o item de antes não pode se perder
      }
    } catch (e) {
      registrarErro("Molduras: desfazer", e);
      if (antes && !(alvo && itemDe(alvo))) orfao = antes;
    }
    return { ok: false, antes: undefined, orfao };
  }
  marcarCheia(b, true);
  const giro = ex ? Number(ex.getProperty("vulpus:giro") ?? 0) : 0;
  gravarRegistro(chaveDe(b.dimension.id, b.location), registroDe(item, giro));
  return { ok: true, antes };
}

/** Tira o item mostrado e some com a entidade (use depois de o item estar a salvo com o jogador). @param {Block} b */
function esvaziar(b) {
  const ex = exibidorEm(b.dimension, centro(b));
  gravarRegistro(chaveDe(b.dimension.id, b.location), undefined);
  marcarCheia(b, false);
  if (!ex) return;
  try {
    gravarNoSlot(ex, undefined); // limpa o slot antes de remover: se remove() falhar, a entidade que sobra está vazia (nada duplicado)
  } catch (e) {
    registrarErro("Molduras: esvaziar (slot)", e);
  }
  try {
    ex.remove();
  } catch (e) {
    registrarErro("Molduras: esvaziar (remover)", e);
  }
}

/**
 * Entrega o item ao jogador: inventário, o que não couber cai aos pés dele; se até isso falhar, tenta a mão e por fim o ponto da moldura.
 * Nunca descarta. @param {Player} p @param {ItemStack} item @param {{ x: number, y: number, z: number }} [ponto]
 * @returns {"inventario" | "chao" | false} onde o item ficou (no chão NÃO conta no inventário do jogador: a rede de segurança precisa saber)
 */
function devolver(p, item, ponto) {
  /** @type {ItemStack | undefined} */
  let sobra = item;
  try {
    sobra = p.getComponent("minecraft:inventory")?.container?.addItem(item);
  } catch (e) {
    registrarErro("Molduras: devolver (inventário)", e);
    sobra = item;
  }
  if (!sobra) return "inventario";
  for (const onde of [p.location, ponto]) {
    if (!onde) continue;
    try {
      p.dimension.spawnItem(sobra, onde);
      return "chao";
    } catch (e) {
      registrarErro("Molduras: devolver (chão)", e);
    }
  }
  return false;
}

/**
 * Quantos itens do tipo o jogador tem (inventário e equipamento).
 * @param {Player} p @param {string} id
 */
function contarDoJogador(p, id) {
  /** @type {{ id: string, qtd: number }[]} */
  const pilhas = [];
  try {
    const inv = p.getComponent("minecraft:inventory")?.container;
    if (inv) {
      for (let i = 0; i < inv.size; i++) {
        const it = inv.getItem(i);
        if (it) pilhas.push({ id: it.typeId, qtd: it.amount });
      }
    }
    const eq = p.getComponent("minecraft:equippable");
    if (eq) {
      for (const s of [EquipmentSlot.Head, EquipmentSlot.Chest, EquipmentSlot.Legs, EquipmentSlot.Feet, EquipmentSlot.Offhand]) {
        const it = eq.getEquipment(s);
        if (it) pilhas.push({ id: it.typeId, qtd: it.amount });
      }
    }
  } catch (e) {
    registrarErro("Molduras: contar", e);
  }
  return contarTipo(pilhas, id);
}

/** Gasta 1 do que está na mão, SE ainda for o item esperado (o criativo não gasta). @param {Player} p @param {string} esperadoId @returns {boolean} se gastou (ou criativo) */
function gastarDaMao(p, esperadoId) {
  if (p.getGameMode() === GameMode.Creative) return true;
  try {
    const eq = p.getComponent("minecraft:equippable");
    const it = eq?.getEquipment(EquipmentSlot.Mainhand);
    if (!eq || !it || it.typeId !== esperadoId) return false;
    if (it.amount <= 1) eq.setEquipment(EquipmentSlot.Mainhand, undefined);
    else {
      it.amount -= 1;
      eq.setEquipment(EquipmentSlot.Mainhand, it);
    }
    return true;
  } catch (e) {
    registrarErro("Molduras: gastar da mão", e);
    return false;
  }
}

// ───────────────────────────── colocar: confere o apoio e a proteção
world.afterEvents.playerPlaceBlock.subscribe(({ player, block }) => {
  try {
    if (!ehMoldura(block.typeId)) return;
    const [dx, dy, dz] = FACES[faceDe(block)] ?? FACES.north;
    const apoio = block.dimension.getBlock({ x: block.location.x - dx, y: block.location.y - dy, z: block.location.z - dz });
    const semApoio = !apoio || apoio.isAir || apoio.isLiquid;
    const bloqueado = protegido(player, block.dimension, block.location);
    if (!semApoio && !bloqueado) {
      som(player, "dig.wood", { volume: 0.8, pitch: 1.2 });
      return;
    }
    const id = block.typeId;
    block.setType("minecraft:air");
    if (player.getGameMode() !== GameMode.Creative) block.dimension.spawnItem(new ItemStack(id, 1), centro(block));
    msg(player, bloqueado ? mensagens.protegido : mensagens.suporte);
  } catch (e) {
    registrarErro("Molduras: colocar", e);
  }
});

// ───────────────────────────── pôr, girar e tirar o item
let avisosDeDiagnostico = 0;
world.beforeEvents.playerInteractWithBlock.subscribe((ev) => {
  const { player, block, itemStack } = ev;
  if (!ehMoldura(block.typeId)) return;
  const agachado = player.isSneaking;
  if (agachado && itemStack) return; // agachado com algo na mão: constrói normalmente do lado da moldura
  ev.cancel = true;
  if (!ev.isFirstEvent) return; // segurar o toque repete o evento: só o primeiro vale (senão o item entra e já gira ou troca)
  if (avisosDeDiagnostico < 12) {
    avisosDeDiagnostico++;
    console.warn(`[Vulpus][Moldura] clique de ${player.name} em ${block.typeId} com ${itemStack?.typeId ?? "a mão vazia"} (agachado: ${agachado})`);
  }
  system.run(() => {
    /** Cópia exata do que foi tirado da mão e ainda não está garantido na moldura: se algo der errado, volta para o jogador. @type {ItemStack | undefined} */
    let emRisco;
    /** Cópia exata do item que muda de mãos nesta interação (para a rede de segurança). @type {ItemStack | undefined} */
    let copia;
    let tipoRisco = "";
    let antesRisco = 0;
    let colocou = 0;
    let voltou = 0;
    /** Quantos dos itens entregues caíram aos pés (inventário cheio): não estão no inventário, mas não sumiram. */
    let noChao = 0;
    try {
      if (!player.isValid || !block.isValid) return;
      if (protegido(player, block.dimension, block.location)) return msg(player, mensagens.protegido);
      const c = centro(block);
      const dentro = exibidorEm(block.dimension, c);
      const atual = player.getComponent("minecraft:equippable")?.getEquipment(EquipmentSlot.Mainhand);
      if (atual) {
        if (ehMoldura(atual.typeId)) return; // moldura na mão não vira item da moldura
        const um = atual.clone(); // clone mantém encantos, lore, dano e dados do item
        um.amount = 1;
        tipoRisco = atual.typeId;
        copia = um;
        antesRisco = contarDoJogador(player, tipoRisco);
        // 1) a moldura aceita o item? (confere lendo de volta; se não aceitou, NADA sai da mão)
        const r = guardar(block, um);
        if (!r.ok) {
          if (r.orfao) {
            // nem o desfazer recolocou o item que estava na moldura: ele vai para o jogador e a moldura fica vazia
            esvaziar(block);
            const onde = devolver(player, r.orfao, c);
            if (!onde) emRisco = r.orfao;
            msg(player, mensagens.restaurado);
            return;
          }
          msg(player, mensagens.recusou);
          return;
        }
        colocou = 1;
        emRisco = um;
        // 2) só então gasta da mão (e só se ainda for o mesmo item). Se não deu para gastar, desfaz a moldura: nada duplica nem some.
        if (!gastarDaMao(player, tipoRisco)) {
          // a mão não pôde ser gasta: a moldura volta ao que era. Se nem isso for possível, esvazia e entrega o item de antes ao jogador.
          colocou = 0;
          emRisco = undefined;
          if (r.antes) {
            const volta = guardar(block, r.antes);
            if (!volta.ok) {
              esvaziar(block);
              emRisco = r.antes;
            }
          } else esvaziar(block);
          msg(player, mensagens.recusou);
          return;
        }
        emRisco = r.antes; // está na moldura e saiu da mão; falta só entregar o item que estava lá antes (se trocou)
        if (r.antes) {
          const onde = devolver(player, r.antes, c);
          if (onde) {
            emRisco = undefined; // trocou: o de antes volta para a pessoa
            if (r.antes.typeId === tipoRisco) {
              voltou = 1;
              noChao = onde === "chao" ? 1 : 0;
            }
          }
        } else emRisco = undefined;
        som(player, "random.pop", { volume: 0.6, pitch: 1.3 });
      } else if (dentro && agachado) {
        const item = itemDe(dentro);
        if (item) {
          tipoRisco = item.typeId;
          const exata = item.clone(); // cópia exata (todos os dados) do que vai para o jogador
          copia = exata;
          antesRisco = contarDoJogador(player, tipoRisco);
          // 1) tira o item da ENTIDADE e confere que saiu (assim, se a entidade não puder ser removida depois, ela não fica com o item também)
          let limpou = false;
          try {
            gravarNoSlot(dentro, undefined);
            limpou = !itemDe(dentro);
          } catch (e) {
            registrarErro("Molduras: retirar (limpar)", e);
          }
          if (!limpou) {
            // pode ter limpado pela metade: se o slot ficou vazio mas deu erro, o item precisa ir para o jogador; senão continua na moldura
            if (!itemDe(dentro)) emRisco = exata;
            return msg(player, mensagens.recusou);
          }
          // 2) entrega ao jogador; se não for possível, o item volta para a moldura
          const onde = devolver(player, exata, c);
          if (!onde) {
            try {
              gravarNoSlot(dentro, exata);
            } catch (e) {
              registrarErro("Molduras: retirar (voltar)", e);
            }
            if (!itemDe(dentro)) emRisco = exata;
            return msg(player, mensagens.recusou);
          }
          voltou = 1;
          noChao = onde === "chao" ? 1 : 0;
          esvaziar(block); // só agora some com a entidade (já vazia)
          msg(player, mensagens.tirou);
        } else {
          esvaziar(block);
        }
      } else if (dentro) {
        const giro = (Number(dentro.getProperty("vulpus:giro") ?? 0) + 1) % 8;
        dentro.setProperty("vulpus:giro", giro);
        const reg = lerIndice()[chaveDe(block.dimension.id, block.location)];
        if (reg) gravarRegistro(chaveDe(block.dimension.id, block.location), { ...reg, giro });
        som(player, "random.click", { volume: 0.5, pitch: 1 + giro * 0.08 });
      }
    } catch (e) {
      registrarErro("Molduras: item", e);
      msg(player, "§cA moldura deu um erro. Avise a staff (ficou no registro).");
    } finally {
      // Rede de segurança (roda mesmo com return ou erro no meio): se o jogador ficou com MENOS itens do tipo do que o esperado, devolve.
      try {
        if (emRisco) {
          if (!devolver(player, emRisco, block.location)) block.dimension.spawnItem(emRisco, block.location);
          msg(player, mensagens.restaurado);
        } else if (copia && tipoRisco && player.isValid) {
          const depois = contarDoJogador(player, tipoRisco);
          const falta = faltaNoBalanco({ antes: antesRisco, depois, indoParaMoldura: colocou, voltandoDaMoldura: voltou, criativo: player.getGameMode() === GameMode.Creative, noChao });
          if (falta > 0) {
            const devolvido = copia.clone();
            devolvido.amount = 1;
            registrarErro("Molduras: item sumiu na interação (restaurado)", new Error(`${player.name} perdeu ${falta}× ${tipoRisco}`));
            if (!devolver(player, devolvido, block.location)) block.dimension.spawnItem(devolvido, block.location);
            msg(player, mensagens.restaurado);
          }
        }
      } catch (e) {
        registrarErro("Molduras: rede de segurança", e);
      }
    }
  });
});

// ───────────────────────────── quebrar: o bloco solta a si mesmo; o item de dentro também
world.afterEvents.playerBreakBlock.subscribe(({ block, brokenBlockPermutation, player }) => {
  try {
    if (!ehMoldura(brokenBlockPermutation.type.id)) return;
    const c = centro(block);
    const chave = chaveDe(block.dimension.id, block.location);
    const ex = exibidorEm(block.dimension, c);
    if (ex) {
      const dentro = itemDe(ex);
      if (dentro) block.dimension.spawnItem(dentro, c); // primeiro solta o item (dados completos); se soltar falhar, o registro e a entidade continuam
      try {
        gravarNoSlot(ex, undefined); // já solto: a entidade que sobrar (se remove() falhar) não guarda o item de novo
      } catch {
        /* a entidade vai ser removida logo abaixo */
      }
      ex.remove();
    } else {
      // entidade não achada (descarregada ou inválida): o item NÃO pode se perder. Solta a cópia do registro (pode ter menos dados que o
      // original) antes de apagar o registro. Risco conhecido: se a entidade reaparecer depois, a varredura solta o item dela também.
      const reg = lerIndice()[chave];
      if (reg) {
        block.dimension.spawnItem(itemDoRegistro(reg), c);
        registrarErro("Molduras: quebrar sem entidade (item solto pelo registro)", new Error(chave));
      }
    }
    gravarRegistro(chave, undefined); // só depois de o item estar solto
    som(player, "dig.wood", { volume: 0.7, pitch: 0.9 });
  } catch (e) {
    registrarErro("Molduras: quebrar", e);
  }
});

// ───────────────────────────── varredura: refaz a entidade que sumiu ou saiu do lugar; exibidor sem moldura solta o item; moldura antiga vira bloco
/** @param {Entity} e a moldura antiga (entidade) */
function converterAntiga(e) {
  const dim = e.dimension;
  const loc = e.location;
  const estilo = Number(e.getProperty("vulpus:estilo") ?? 0);
  const id = ID_DO_ESTILO.get(estilo) ?? ID_INVISIVEL;
  let dentro;
  try {
    dentro = e.getComponent("minecraft:equippable")?.getEquipment(EquipmentSlot.Mainhand);
  } catch {
    dentro = undefined;
  }
  const rot = Math.round(((e.getRotation().y % 360) + 360) % 360);
  const face = ANTIGA_LADOS[rot] ?? "south";
  const [dx, , dz] = FACES[face];
  // a entidade antiga ficava colada na face de fora do bloco da parede: o bloco novo é o vizinho, na direção em que ela olha
  const alvo = { x: Math.floor(loc.x) + dx, y: Math.floor(loc.y), z: Math.floor(loc.z) + dz };
  const bloco = dim.getBlock(alvo);
  e.remove();
  if (bloco && bloco.isAir) {
    bloco.setPermutation(BlockPermutation.resolve(id, { "minecraft:block_face": face, "minecraft:cardinal_direction": "north", "vulpus:cheia": false }));
    if (dentro && !guardar(bloco, dentro).ok) dim.spawnItem(dentro, loc); // a moldura nova não aceitou: nada se perde
  } else {
    // sem lugar para o bloco: nada se perde, cai no chão
    dim.spawnItem(new ItemStack(id, 1), loc);
    if (dentro) dim.spawnItem(dentro, loc);
  }
}

/**
 * Uma moldura próxima (até 3 blocos) que o registro diz ter o item `tipo` mas está sem entidade de exibição. Só olha o registro (barato).
 * @param {Dimension} dim @param {{ x: number, y: number, z: number }} l @param {string} tipo @returns {Block | undefined}
 */
function moldurasSemExibidorPerto(dim, l, tipo) {
  for (const [chave, reg] of Object.entries(lerIndice())) {
    if (reg.id !== tipo) continue;
    const [dimId, sx, sy, sz] = chave.split("|");
    if (dimId !== dim.id) continue;
    const pos = { x: Number(sx), y: Number(sy), z: Number(sz) };
    if (Math.hypot(l.x - (pos.x + 0.5), l.y - (pos.y + 0.5), l.z - (pos.z + 0.5)) > 3) continue;
    const b = dim.getBlock(pos);
    if (b && ehMoldura(b.typeId) && !exibidorEm(dim, centro(b))) return b;
  }
  return undefined;
}

/** Confere o registro: a entidade de cada moldura com item precisa existir, no centro do bloco. */
function conferirRegistros() {
  const indice = lerIndice();
  for (const [chave, reg] of Object.entries(indice)) {
    try {
      const [dimId, sx, sy, sz] = chave.split("|");
      const pos = { x: Number(sx), y: Number(sy), z: Number(sz) };
      const dim = world.getDimension(dimId);
      if (!dim.isChunkLoaded(pos)) continue;
      const b = dim.getBlock(pos);
      if (!b) continue;
      if (!ehMoldura(b.typeId)) {
        // a moldura não está mais lá (explosão, comando): o item cai e o registro some
        const meio = { x: pos.x + 0.5, y: pos.y + 0.5, z: pos.z + 0.5 };
        const ex = exibidorEm(dim, meio);
        const dentro = ex ? itemDe(ex) : undefined;
        dim.spawnItem(dentro ?? itemDoRegistro(reg), meio); // se a entidade ainda tem o item original, solta ele (com todos os dados); senão, refaz pelo registro
        if (ex) ex.remove();
        gravarRegistro(chave, undefined);
        delete faltasDeEntidade[chave];
        continue;
      }
      // a entidade pode só não ter carregado ainda junto com o chunk: só refaz depois de faltar em conferências seguidas (evita item duplicado)
      const existe = !!exibidorEm(dim, centro(b));
      if (!deveRefazer(registrarFalta(faltasDeEntidade, chave, existe))) continue;
      delete faltasDeEntidade[chave];
      criarExibidor(b, itemDoRegistro(reg), reg.giro ?? 0);
      marcarCheia(b, true);
    } catch (e) {
      registrarErro("Molduras: registro", e);
    }
  }
}

let rodada = 0;
system.runInterval(() => {
  try {
    rodada++;
    for (const nome of ["minecraft:overworld", "minecraft:nether", "minecraft:the_end"]) {
      const dim = world.getDimension(nome);
      for (const e of dim.getEntities({ type: ANTIGA })) {
        if (e.isValid) converterAntiga(e);
      }
      for (const e of dim.getEntities({ type: EXIBIDOR })) {
        if (!e.isValid) continue;
        const l = e.location;
        const b = dim.getBlock({ x: Math.floor(l.x), y: Math.floor(l.y), z: Math.floor(l.z) });
        if (!b || !ehMoldura(b.typeId)) {
          if (!b) continue; // chunk sem bloco carregado
          try {
            const dentro = itemDe(e);
            // algo moveu a entidade? Se uma moldura próxima está sem exibidor e espera ESTE item, a entidade volta para ela (nada solta, nada duplica)
            const destino = dentro ? moldurasSemExibidorPerto(dim, l, dentro.typeId) : undefined;
            if (destino) {
              e.teleport(centro(destino), { dimension: dim });
              continue;
            }
            // senão: solta o item da PRÓPRIA entidade (dados completos) antes de removê-la e apaga o registro desse ponto, para a conferência
            // não soltar de novo a cópia compactada (duplicaria). Se soltar falhar, cai no catch e a entidade continua com o item.
            if (dentro) dim.spawnItem(dentro, l);
            gravarRegistro(chaveDe(dim.id, l), undefined);
            e.remove();
          } catch (err) {
            registrarErro("Molduras: exibidor solto", err);
          }
          continue;
        }
        const c = centro(b);
        if (Math.hypot(l.x - c.x, l.y - c.y, l.z - c.z) > 0.2) e.teleport(c, { dimension: dim }); // moveram a entidade: volta para o centro
      }
    }
    if (rodada % 2 === 0) conferirRegistros();
  } catch (e) {
    registrarErro("Molduras: varredura", e);
  }
}, 100);
