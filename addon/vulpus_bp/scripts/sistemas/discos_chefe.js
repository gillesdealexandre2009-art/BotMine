// @ts-check
// Discos dos guardiões da masmorra: entrega por pessoa depois de um abate de verdade (masm_jogo.js chama `entregarDiscoDoGuardiao`),
// registro por pessoa (nada de disco repetido), entrega segura (inventário cheio vira "pendente") e a tela /vulpus:discos.
import { ItemStack, system, world } from "@minecraft/server";
import { ActionFormData } from "@minecraft/server-ui";
import { registrarComando } from "../core/comandos.js";
import { mostrar } from "../core/forms.js";
import { msg, registrarErro, som } from "../core/util.js";
import { DISCOS } from "../textos/discos_catalogo.js";
import * as textos from "../textos/discos.js";
import * as estado from "./masm_estado.js";
import * as R from "./discos_regras.js";

/** @typedef {import("@minecraft/server").Player} Player */

const TAG_PENDENTE = "vulpus_disco_pendente";
const TICKS_CONFERIR = 200;

/** @param {string} id @returns {string} */
const nomeDo = (id) => DISCOS.find((d) => d.id === id)?.nome ?? id;

/** @param {Player} p @returns {R.Registro} */
function ler(p) {
  const pr = /** @type {any} */ (estado.progresso(p.id));
  pr.discos = R.limpar(pr.discos);
  return pr.discos;
}

/** @param {Player} p @param {R.Registro} reg */
function gravar(p, reg) {
  /** @type {any} */ (estado.progresso(p.id)).discos = reg;
  estado.salvarProgresso(p.id);
  try {
    if (reg.pendentes.length) p.addTag(TAG_PENDENTE);
    else p.removeTag(TAG_PENDENTE);
  } catch {}
}

/** Tenta pôr o disco no inventário. @param {Player} p @param {string} disco @returns {boolean} */
function colocar(p, disco) {
  const inv = p.getComponent("inventory")?.container;
  if (!inv) return false;
  return inv.addItem(new ItemStack(disco, 1)) === undefined;
}

/**
 * Chamado UMA vez por pessoa que participou do abate do guardião (quem bateu e estava perto, como o resto do loot).
 * @param {Player} p @param {number} andar
 */
export function entregarDiscoDoGuardiao(p, andar) {
  try {
    const { reg, entregar } = R.planejar(ler(p), andar, Date.now());
    if (!entregar) return;
    gravar(p, reg); // primeiro o registro: mesmo que a entrega falhe, o disco nunca é dado duas vezes
    if (colocar(p, entregar)) {
      msg(p, textos.GANHOU(nomeDo(entregar)));
    } else {
      gravar(p, R.guardarPendente(reg, entregar));
      msg(p, textos.GANHOU_CHEIO(nomeDo(entregar)));
    }
    som(p, "random.levelup", { volume: 0.7 });
  } catch (e) {
    registrarErro("Disco do guardião", e);
  }
}

/** Entrega o que estava guardado, o que couber. @param {Player} p @returns {number} quantos chegaram */
export function entregarPendentes(p) {
  let reg = ler(p);
  let n = 0;
  for (const disco of [...reg.pendentes]) {
    if (!colocar(p, disco)) break;
    reg = R.baixarPendente(reg, disco);
    msg(p, textos.ENTREGUE_DEPOIS(nomeDo(disco)));
    n++;
  }
  if (n) gravar(p, reg);
  return n;
}

/** Chaves (ex.: "laco_ambar") das faixas que a pessoa liberou ao derrotar guardiões. @param {Player} p @returns {string[]} */
export function chavesLiberadas(p) {
  const reg = ler(p);
  return DISCOS.filter((d) => reg.inseridos[d.id] !== undefined).map((d) => d.chave);
}

/** O disco que a pessoa segura na mão principal (id do item e nome), ou null. @param {Player} p @returns {{ id: string, nome: string } | null} */
export function discoNaMao(p) {
  const item = p.getComponent("inventory")?.container?.getItem(p.selectedSlotIndex);
  if (!item || !R.ehDisco(item.typeId)) return null;
  return { id: item.typeId, nome: nomeDo(item.typeId) };
}

/**
 * Insere na jukebox o disco da mão: libera a música para sempre e gasta o disco (uso único). Não gasta se não liberou.
 * @param {Player} p @returns {boolean} se liberou
 */
export function inserirDiscoDaMao(p) {
  const d = discoNaMao(p);
  if (!d) return false;
  const r = R.inserir(ler(p), d.id, Date.now());
  if (!r.ok) {
    msg(p, r.motivo === "ja_inserido" ? textos.ERRO_JA_INSERIDO : textos.ERRO_NAO_GANHOU);
    return false;
  }
  gravar(p, r.reg); // primeiro o registro; depois gasta o disco
  const inv = p.getComponent("inventory")?.container;
  const item = inv?.getItem(p.selectedSlotIndex);
  if (inv && item) {
    if (item.amount > 1) {
      item.amount -= 1;
      inv.setItem(p.selectedSlotIndex, item);
    } else inv.setItem(p.selectedSlotIndex, undefined);
  }
  msg(p, textos.OK_INSERIDO(d.nome));
  som(p, "random.levelup", { volume: 0.8 });
  return true;
}

/** @param {Player} p */
async function abrirColecao(p) {
  const reg = ler(p);
  const linhas = R.colecao(reg).map((c) => (c.estado === "inserido" ? textos.LINHA_INSERIDO(nomeDo(c.disco), c.andar) : c.estado === "tem" ? textos.LINHA_TEM(nomeDo(c.disco), c.andar) : c.estado === "pendente" ? textos.LINHA_PENDENTE(nomeDo(c.disco), c.andar) : textos.LINHA_FALTA(c.andar)));
  const f = new ActionFormData().title(textos.TITULO_COLECAO).body(`${textos.INTRO_COLECAO}\n${linhas.join("\n")}`);
  if (reg.pendentes.length) f.button(textos.BOTAO_PENDENTES);
  f.button(textos.BOTAO_FECHAR);
  const r = await mostrar(p, f);
  if (r && !r.canceled && reg.pendentes.length && r.selection === 0) {
    if (!entregarPendentes(p)) msg(p, textos.SEM_PENDENTES);
  }
}

registrarComando({ nome: "discos", descricao: textos.DESC_DISCOS }, (p) => abrirColecao(p));

registrarComando(
  { nome: "discodar", descricao: textos.DESC_DISCODAR, staff: true, parametros: [{ nome: "jogador", tipo: "jogador" }, { nome: "disco", tipo: "texto" }] },
  (staff, [alvo, chave]) => {
    if (!alvo || typeof alvo.getComponent !== "function") return msg(staff, "§cNão achei essa pessoa online.");
    const d = DISCOS.find((x) => x.chave === String(chave).trim());
    if (!d) return msg(staff, textos.ERRO_DISCO_DESCONHECIDO);
    const r = R.conceder(ler(alvo), d.id, Date.now());
    if (!r.entregar) return msg(staff, r.motivo === "ja_tem" ? textos.ERRO_JA_TEM(alvo.name) : textos.ERRO_DISCO_DESCONHECIDO);
    gravar(alvo, r.reg); // primeiro o registro (nunca repete), depois a entrega
    if (colocar(alvo, d.id)) msg(alvo, textos.GANHOU(d.nome));
    else {
      gravar(alvo, R.guardarPendente(r.reg, d.id));
      msg(alvo, textos.GANHOU_CHEIO(d.nome));
    }
    msg(staff, textos.OK_DISCODAR(d.nome, alvo.name));
  },
);

// quem entra com disco guardado recebe quando tiver espaço; um conferidor leve só olha quem tem a marca
system.runInterval(() => {
  try {
    for (const p of world.getPlayers({ tags: [TAG_PENDENTE] })) {
      if (entregarPendentes(p) === 0 && !ler(p).pendentes.length) p.removeTag(TAG_PENDENTE);
    }
  } catch (e) {
    registrarErro("Discos pendentes", e);
  }
}, TICKS_CONFERIR);
