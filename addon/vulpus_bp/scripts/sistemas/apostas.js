// @ts-check
// Apostas em duelos (Caudas, um item ou um pet). Só no DESAFIO DIRETO e só se os dois aceitarem a mesma aposta; nunca no rankeado nem na fila.
// NASCE DESLIGADA (config duelosApostasLigado). Ligue só depois de testar no jogo (veja docs: "Apostas: o que falta provar").
//
// Como é guardado (leia core/apostas_regras.js para a máquina de estados): cada aposta é um registro persistido no mundo, com uma "perna" por
// jogador. A garantia sai do jogador ANTES do duelo (o guarda-volumes dos minigames copiaria o inventário inteiro) e fica:
//   • Caudas → só no registro (o saldo do jogador cai e é gravado na hora);
//   • item   → estrutura do armazém do leilão (leilao_armazem.js), com o NBT inteiro: encantamentos, nome, descrição, propriedades;
//   • pet    → sai da coleção do dono e fica no registro (nível e fragmentos incluídos).
// Quem ganha leva as duas garantias DEPOIS que o guarda-volumes devolveu o inventário (item precisa de jogador online, livre e com espaço;
// enquanto isso a perna espera "retida" e a entrega é tentada de novo a cada 5 s e quando a pessoa entra).
//
// O QUE A API NÃO GARANTE (e como isto lida) — nada disto foi provado dentro do jogo:
//   • Não há transação entre "tirar do jogador" e "gravar o registro". Por isso a ordem é: gravar a INTENÇÃO ("retirando"), tirar, gravar "retida".
//     Se o servidor cair no meio, o item e o pet deixam rastro (a estrutura existe / o pet saiu da coleção) e a reconciliação decide sozinha.
//   • As Caudas NÃO deixam rastro: uma perna de Caudas parada em "retirando" ou "liquidando" depois de uma queda vira "ambigua" e fica na tela da
//     staff para conferir o saldo (não se devolve nem se paga no escuro: preferimos NÃO duplicar Caudas, mesmo que isso exija um acerto manual).
//   • O saldo do jogador grava em lote (até 5 s). Chamamos descarregarJogadores() para gravar na hora, MAS a documentação do Bedrock não diz quando
//     o disco recebe a gravação nem se ela é atômica entre chaves (propriedades do mundo, estruturas e dados de jogador são gravações separadas).
//     Isso NÃO foi provado: por isso as apostas nascem desligadas.
//   • Gravação do registro que falha: nada é pago nem devolvido "de cabeça". A aposta fica CONGELADA ("em dúvida") para a staff conferir.
//   • Item em "liquidando" depois de uma queda: o item é marcado (propriedade dinâmica, só em item não empilhável) ao ir para o cofre; a
//     reconciliação procura a marca no inventário do vencedor antes de entregar de novo, então não duplica. Item empilhável não aceita marca:
//     nesse caso, com a estrutura ainda de pé, a perna vira "ambigua" (a staff confere) em vez de arriscar entregar duas vezes.
//   • Queda do servidor durante o duelo: ao voltar, toda aposta que perdeu o duelo é DEVOLVIDA (reconciliarTudo).
//   • Como acabar de vez com a dúvida das Caudas (NÃO feito): livro-razão dentro do registro do jogador. O débito e a marca da retenção na MESMA
//     gravação do dado do jogador; o pagamento e uma chave de idempotência também. A reconciliação então lê o dado do jogador em vez de "ambigua".
import { ItemLockMode, system, world } from "@minecraft/server";
import { config, dadosJogador, descarregarJogadores, lerMundo, salvarMundo } from "../core/db.js";
import * as R from "../core/apostas_regras.js";
import { Lista, confirmar, perguntar } from "../core/forms.js";
import { porId } from "../core/jogadores.js";
import { ehStaff } from "../core/permissoes.js";
import { erro, msg, ok, registrarErro } from "../core/util.js";
import * as textos from "../textos/apostas.js";
import { SALDO_MAXIMO, adicionarCaudas, saldo } from "./caudas.js";
import { apagarEstrutura, armazemPronto, entregar, existe, guardar, nomeEstrutura } from "./leilao_armazem.js";
import { registrarLogEquipe } from "./log_equipe.js";
import { infoNivel } from "./niveis.js";
import { CUSTO_NIVEL, FRAGMENTOS, dadosPet, esquecerPet, petPorId, salvarPet } from "./pets_bonus.js";

/** @typedef {import("@minecraft/server").Player} Player */
/** @typedef {import("@minecraft/server").ItemStack} ItemStack */
/** @typedef {import("../core/apostas_regras.js").Aposta} Aposta */
/** @typedef {import("../core/apostas_regras.js").Garantia} Garantia */
/** @typedef {import("../core/apostas_regras.js").ItemGarantia} ItemGarantia */
/** @typedef {import("../core/apostas_regras.js").Lado} Lado */
/** @typedef {import("../core/apostas_regras.js").TipoAposta} TipoAposta */
/**
 * A proposta de quem desafia: ainda NADA foi tirado dele.
 * @typedef {object} Proposta
 * @property {TipoAposta} tipo
 * @property {Garantia} g  a garantia de quem propõe
 * @property {number} caudas  só em apostas de Caudas (o valor que cada um põe)
 * @property {string} resumo  texto para o adversário ler
 */

const CH_INDICE = "vulpus:apostas:i";
const PREFIXO_REGISTRO = "vulpus:apostas:r:";
const CH_HISTORICO = "vulpus:apostas:h";
const CH_PARES = "vulpus:apostas:par";
const CH_DIA = "vulpus:apostas:dia";
const CH_QUEDAS = "vulpus:apostas:quedas";
const CH_MARCA = "vulpus:apostas:marca";
/** Propriedade dinâmica que marca o item no cofre (valor: "<idDaAposta>:<lado>"). */
const PROP_MARCA = "vulpus:ap";
const HISTORICO_MAX = 40;
const PASSO_PENDENCIAS = 100;
/** A confirmação do desafiante (depois de o outro escolher a parte dele) vale por este tempo. */
const CONFIRMACAO_MAX_MS = 60_000;
/** Quem deixa um formulário de aposta aberto por mais que isto perde a trava e o fluxo é cancelado quando o formulário voltar. */
const TRANSACAO_MAX_MS = 60_000;
const AVISO_ITEM_MS = 60_000;

// ------------------------------------------------------------------------------------------------ ganchos do duelo
/** @type {(p: Player) => boolean} */
let ocupado = () => false;
/** @type {(duelo: number) => boolean} */
let dueloVivo = () => false;

/**
 * O duelo diz quem está ocupado (na arena, com o inventário no guarda-volumes...) e quais duelos estão vivos.
 * @param {{ ocupado: (p: Player) => boolean, dueloVivo: (id: number) => boolean }} g
 */
export function definirGanchos(g) {
  ocupado = g.ocupado;
  dueloVivo = g.dueloVivo;
}

// ------------------------------------------------------------------------------------------------ trava "montando uma aposta"
/** Quem está no meio de montar/aceitar uma aposta (não pode começar outra coisa): id -> { desde, token }. @type {Map<string, { t: number, token: number }>} */
const emTransacao = new Map();
let tokenSeq = 0;

/** Esta pessoa está montando/aceitando uma aposta agora? (A trava vence sozinha depois de 60 s.) @param {string} id */
export const emTransacaoAposta = (id) => {
  const e = emTransacao.get(id);
  return !!e && Date.now() - e.t < TRANSACAO_MAX_MS;
};

/**
 * Toma a trava de alguém. Se outro fluxo a tem há menos de 60 s, devolve undefined; se a trava velha venceu (formulário esquecido aberto),
 * toma-a e o fluxo antigo, quando voltar, descobre pelo token que perdeu a vez e se cancela.
 * @param {string} id
 * @returns {number | undefined} token
 */
function tomar(id) {
  if (emTransacaoAposta(id)) return undefined;
  const token = ++tokenSeq;
  emTransacao.set(id, { t: Date.now(), token });
  return token;
}

/** @param {string} id @param {number} token */
const mantem = (id, token) => emTransacao.get(id)?.token === token;

/** @param {string} id @param {number | undefined} token */
function soltar(id, token) {
  if (token !== undefined && emTransacao.get(id)?.token === token) emTransacao.delete(id);
}

// ------------------------------------------------------------------------------------------------ registros no mundo
/** @type {Map<string, Aposta>} */
const registros = new Map();
/** Apostas congeladas: a gravação falhou, então nada é pago nem devolvido por conta própria até a staff conferir. Só em memória (a gravação não existe). @type {Set<string>} */
const congeladas = new Set();
let carregado = false;

/** @returns {{ seq: number, abertas: string[] }} */
function lerIndice() {
  const v = /** @type {any} */ (lerMundo(CH_INDICE, {}));
  return { seq: Number.isInteger(v?.seq) ? v.seq : 0, abertas: Array.isArray(v?.abertas) ? v.abertas.filter((/** @type {any} */ i) => typeof i === "string") : [] };
}

/** @param {{ seq: number, abertas: string[] }} i */
const gravarIndice = (i) => salvarMundo(CH_INDICE, i);

function carregar() {
  if (carregado) return;
  carregado = true;
  const idx = lerIndice();
  const vivos = [];
  for (const id of idx.abertas) {
    const rec = lerMundo(PREFIXO_REGISTRO + id, undefined);
    if (rec && rec.v === 1 && rec.p?.a && rec.p?.b) {
      registros.set(id, /** @type {Aposta} */ (rec));
      vivos.push(id);
    }
  }
  if (vivos.length !== idx.abertas.length) gravarIndice({ seq: idx.seq, abertas: vivos });
}

/**
 * Grava o registro. Se o mundo recusar (tamanho), o registro em memória continua valendo e a staff é avisada.
 * @param {Aposta} rec
 * @returns {boolean}
 */
function gravar(rec) {
  let certo = false;
  try {
    certo = salvarMundo(PREFIXO_REGISTRO + rec.id, rec);
  } catch (e) {
    registrarErro(`Apostas: gravar ${rec.id}`, e);
  }
  if (!certo) registrarLogEquipe("Apostas", textos.LOG_ACAO.falha, `${rec.id}: não gravou o registro`);
  return certo;
}

/** Congela a aposta: nada mais é pago nem devolvido sozinho. @param {Aposta} rec @param {string} porque */
function congelar(rec, porque) {
  congeladas.add(rec.id);
  registrarLogEquipe("Apostas", textos.LOG_ACAO.duvida, `${rec.id}: ${porque}`);
}

/** Grava; se não der, congela e devolve false (quem chamou PARA ali: não paga, não devolve e não segue). @param {Aposta} rec @param {string} porque */
function gravarOuCongelar(rec, porque) {
  if (gravar(rec)) return true;
  congelar(rec, porque);
  return false;
}

/** @returns {string | undefined} id novo (undefined se não deu para reservar). O id leva um "_" no meio e nunca repete outro aberto. */
function reservarId() {
  carregar();
  const idx = lerIndice();
  let id = "";
  do {
    idx.seq++;
    id = `${idx.seq.toString(36)}_${Math.floor(Math.random() * 1296).toString(36)}`;
  } while (registros.has(id) || idx.abertas.includes(id));
  idx.abertas.push(id);
  return gravarIndice(idx) ? id : undefined;
}

/** Tira do índice, guarda no histórico e apaga o registro (o histórico fica pequeno e compacto). @param {Aposta} rec */
function encerrar(rec) {
  const idx = lerIndice();
  idx.abertas = idx.abertas.filter((i) => i !== rec.id);
  gravarIndice(idx);
  const hist = /** @type {any[]} */ (lerMundo(CH_HISTORICO, []));
  const lista = [R.resumoParaHistorico(rec), ...(Array.isArray(hist) ? hist : [])].slice(0, HISTORICO_MAX);
  salvarMundo(CH_HISTORICO, lista);
  salvarMundo(PREFIXO_REGISTRO + rec.id, undefined);
  registros.delete(rec.id);
  congeladas.delete(rec.id);
  viuSair.delete(rec.id);
  const acao = rec.estado === "paga" ? textos.LOG_ACAO.paga : rec.estado === "devolvida" ? textos.LOG_ACAO.devolvida : textos.LOG_ACAO.falha;
  registrarLogEquipe("Apostas", acao, `${rec.id} ${rec.p.a.nome} x ${rec.p.b.nome}: ${R.descreverGarantia(rec.tipo, rec.p.a.g)} / ${R.descreverGarantia(rec.tipo, rec.p.b.g)}${rec.motivo ? ` (${rec.motivo})` : ""}`);
}

// ------------------------------------------------------------------------------------------------ limites por dupla, por dia e quedas
/** @returns {Record<string, number[]>} */
function lerPares() {
  const v = /** @type {any} */ (lerMundo(CH_PARES, {}));
  return v && typeof v === "object" && !Array.isArray(v) ? v : {};
}

/** @param {string} a @param {string} b */
function duplaNoLimite(a, b) {
  const max = config().duelosApostaMaxPorHora;
  return R.duplaNoLimite(lerPares()[R.chaveDupla(a, b)] ?? [], Date.now(), max);
}

/** @param {string} a @param {string} b */
function anotarPar(a, b) {
  salvarMundo(CH_PARES, R.anotarDupla(lerPares(), a, b, Date.now()));
}

const lerDia = () => R.podarDia(lerMundo(CH_DIA, []), Date.now());

/**
 * A aposta de `v` Caudas (0 = item/pet) entre os dois cabe nos limites das últimas 24 h? Devolve o texto do aviso ou undefined.
 * @param {string} a @param {string} b @param {number} v
 */
function erroLimiteDia(a, b, v) {
  const c = config();
  const e = R.erroLimiteDia(lerDia(), a, b, v, { tetoJogador: c.duelosApostaTetoDiaJogador, tetoDupla: c.duelosApostaTetoDiaDupla, fluxoDupla: c.duelosApostaFluxoDiaDupla, maxDiaDupla: c.duelosApostaMaxDiaDupla }, Date.now());
  if (e === "quantidade") return textos.ERROS.limite_dia_quantidade(c.duelosApostaMaxDiaDupla);
  if (e === "jogador") return textos.ERROS.limite_dia_jogador;
  if (e === "dupla") return textos.ERROS.limite_dia_dupla;
  if (e === "fluxo") return textos.ERROS.limite_dia_fluxo;
  return undefined;
}

/** Anota a aposta recém-travada no livro do dia. @param {Aposta} rec */
function anotarDia(rec) {
  const v = rec.tipo === "caudas" ? rec.p.a.g.caudas ?? 0 : 0;
  salvarMundo(CH_DIA, R.anotarNoDia(lerDia(), { i: rec.id, t: Date.now(), a: rec.p.a.id, b: rec.p.b.id, v, w: "" }, Date.now()));
}

/** Anota quem venceu no livro do dia (vazio = devolvida). @param {Aposta} rec */
function anotarVencedorDia(rec) {
  salvarMundo(CH_DIA, R.marcarVencedorDia(lerDia(), rec.id, rec.vencedor ? rec.p[rec.vencedor].id : ""));
}

/** @returns {Record<string, number[]>} */
function lerQuedas() {
  const v = /** @type {any} */ (lerMundo(CH_QUEDAS, {}));
  return v && typeof v === "object" && !Array.isArray(v) ? v : {};
}

/** @param {string} id @param {number} agoraMs */
function usouQueda(id, agoraMs) {
  const mapa = lerQuedas();
  mapa[id] = [...(mapa[id] ?? []).filter((t) => agoraMs - t < R.DIA_MS), agoraMs];
  for (const k of Object.keys(mapa)) if (mapa[k].every((t) => agoraMs - t >= R.DIA_MS)) delete mapa[k];
  salvarMundo(CH_QUEDAS, mapa);
}

/** @param {string} id @param {number} agoraMs */
const podeUsarQueda = (id, agoraMs) => R.quedasUsadas(lerQuedas()[id], agoraMs) < R.QUEDAS_POR_DIA;

// ------------------------------------------------------------------------------------------------ validações com o jogo
/** O que a staff deixou ligado agora. */
export function apostasLigadas() {
  return config().duelosApostasLigado === true;
}

/** @returns {boolean} item e pet disponíveis agora (ligado na config e o armazém do leilão pronto) */
const itensDisponiveis = () => config().duelosApostaItensLigado === true && armazemPronto();

/**
 * Opções de aposta que a pessoa vê no desafio (sempre começa por "Sem aposta").
 * @returns {{ id: "nenhuma" | TipoAposta, rotulo: string }[]}
 */
export function opcoesDeAposta() {
  if (!apostasLigadas()) return [{ id: "nenhuma", rotulo: textos.OPCOES_APOSTA.nenhuma }];
  /** @type {{ id: "nenhuma" | TipoAposta, rotulo: string }[]} */
  const l = [{ id: "nenhuma", rotulo: textos.OPCOES_APOSTA.nenhuma }, { id: "caudas", rotulo: textos.OPCOES_APOSTA.caudas }];
  if (itensDisponiveis()) l.push({ id: "item", rotulo: textos.OPCOES_APOSTA.item }, { id: "pet", rotulo: textos.OPCOES_APOSTA.pet });
  return l;
}

/**
 * Por que ESTA pessoa não pode apostar agora (undefined = pode).
 * @param {Player} p
 * @returns {string | undefined}
 */
function motivoNaoAposta(p) {
  const cfg = config();
  if (!cfg.duelosApostasLigado) return textos.ERROS.desligado;
  if (!p.isValid) return textos.ERROS.ocupado;
  const modo = String(p.getGameMode());
  if (modo === "Creative" || modo === "Spectator") return textos.ERROS.modo;
  if (!cfg.duelosApostaStaffPode && ehStaff(p)) return textos.ERROS.staff;
  const d = dadosJogador(p);
  const e = R.erroElegibilidade({ primeiraMs: d.primeira, agoraMs: Date.now(), nivel: infoNivel(p).nivel, tempoSeg: d.tempo }, { idadeHoras: cfg.duelosApostaIdadeHoras, nivelMin: cfg.duelosApostaNivelMin, horasJogoMin: cfg.duelosApostaHorasJogoMin });
  if (e === "idade") return textos.ERROS.idade(cfg.duelosApostaIdadeHoras);
  if (e === "nivel") return textos.ERROS.nivel(cfg.duelosApostaNivelMin);
  if (e === "jogo") return textos.ERROS.jogo(cfg.duelosApostaHorasJogoMin);
  return undefined;
}

/** @param {"invalido" | "minimo" | "maximo"} e */
function textoErroCaudas(e) {
  const cfg = config();
  if (e === "minimo") return textos.ERROS.caudas_minimo(Math.max(1, cfg.duelosApostaCaudasMin));
  if (e === "maximo") return textos.ERROS.caudas_maximo(Math.min(R.CAUDAS_TETO, cfg.duelosApostaCaudasMax));
  return textos.ERROS.caudas_invalido;
}

/** @param {ItemStack} item */
function snapItem(item) {
  /** @type {{ id: string, nivel: number }[]} */
  const enc = [];
  const ench = item.getComponent("minecraft:enchantable");
  if (ench) for (const e of ench.getEnchantments()) enc.push({ id: e.type.id, nivel: e.level });
  const dur = item.getComponent("minecraft:durability");
  const poc = item.getComponent("minecraft:potion");
  const pot = poc ? `${poc.potionEffectType?.id ?? ""}:${poc.potionDeliveryType?.id ?? ""}` : "";
  return { t: item.typeId, q: item.amount, n: item.nameTag ?? "", enc, lore: item.getLore(), dano: dur ? dur.damage : 0, pot };
}

/**
 * Por que este item não pode ser apostado (undefined = pode): item da Vulpus, de minigame ou que volta depois da morte, travado, recipiente.
 * @param {Player} p @param {ItemStack} item
 */
function erroDoItem(p, item) {
  return R.erroItem({
    typeId: item.typeId,
    travado: item.lockMode !== ItemLockMode.none,
    modo: String(p.getGameMode()),
    conteudo: !!item.getComponent("minecraft:inventory"),
    servidor: R.loreDoServidor(item.getLore()) || item.keepOnDeath === true,
  });
}

/** Cópia (só em memória) do item escolhido e do slot: serve para conferir, na hora de travar, que é o MESMO item. @type {WeakMap<object, { ref: ItemStack, slot: number }>} */
const refs = new WeakMap();

/**
 * Garantia de item a partir de um ItemStack, ou o motivo de não poder.
 * @param {Player} p @param {ItemStack} item @param {number} [slot]
 * @returns {{ g?: Garantia, motivo?: string }}
 */
function garantiaDeItem(p, item, slot = -1) {
  const e = erroDoItem(p, item);
  if (e === "proprio") return { motivo: textos.ERROS.item_proprio };
  if (e === "servidor") return { motivo: textos.ERROS.item_servidor };
  if (e === "conteudo") return { motivo: textos.ERROS.item_conteudo };
  if (e === "travado") return { motivo: textos.ERROS.item_travado };
  if (e === "modo") return { motivo: textos.ERROS.modo };
  const s = snapItem(item);
  /** @type {ItemGarantia} */
  const gi = { t: s.t, q: s.q, n: s.n, r: R.resumirItem(s), sig: R.assinarItem(s), est: "", emp: !R.itemMarcavel(item.maxAmount), mk: "" };
  refs.set(gi, { ref: item.clone(), slot });
  return { g: { item: gi } };
}

/**
 * Escolhe de uma lista de botões (devolve o valor do botão clicado; undefined se fechar).
 * @template T
 * @param {Player} player @param {string} titulo @param {string} corpo @param {{ texto: string, icone?: string, valor: T }[]} opcoes
 * @returns {Promise<T | undefined>}
 */
async function escolher(player, titulo, corpo, opcoes) {
  /** @type {T | undefined} */
  let escolhido;
  const lista = new Lista(titulo).texto(corpo);
  for (const o of opcoes) lista.botao(o.texto, o.icone, () => {
    escolhido = o.valor;
  });
  await lista.abrir(player);
  return escolhido;
}

/**
 * O jogador escolhe um item do inventário (só os que podem ser apostados).
 * @param {Player} p
 * @returns {Promise<Garantia | undefined>}
 */
async function escolherItem(p) {
  const inv = p.getComponent("minecraft:inventory")?.container;
  if (!inv) return undefined;
  /** @type {{ texto: string, valor: Garantia }[]} */
  const opcoes = [];
  for (let i = 0; i < inv.size; i++) {
    const item = inv.getItem(i);
    if (!item) continue;
    const { g } = garantiaDeItem(p, item, i);
    if (g?.item) opcoes.push({ texto: textos.BOTAO_ITEM(`${g.item.q}× ${g.item.r}`, i), valor: g });
  }
  if (opcoes.length === 0) {
    erro(p, textos.SEM_ITENS);
    return undefined;
  }
  return escolher(p, textos.TITULO_ITEM, textos.CORPO_ITEM, opcoes);
}

/**
 * O jogador escolhe um pet que pode apostar (não equipado, não de vitrine, que o adversário ainda não tem).
 * @param {Player} p @param {string} adversarioId
 * @returns {Promise<Garantia | undefined>}
 */
async function escolherPet(p, adversarioId) {
  const d = dadosPet(p);
  const deles = dadosPet(adversarioId).own;
  /** @type {{ texto: string, valor: Garantia }[]} */
  const opcoes = [];
  for (const [id, x] of Object.entries(d.own)) {
    if (R.erroPet(d, id, deles)) continue;
    const pet = petPorId(id);
    if (pet) opcoes.push({ texto: textos.BOTAO_PET(pet.nome, x[0]), valor: { pet: { id, nome: pet.nome, nivel: x[0], frags: x[1] } } });
  }
  if (!online(adversarioId)) esquecerPet(adversarioId);
  if (opcoes.length === 0) {
    erro(p, textos.SEM_PETS);
    return undefined;
  }
  return escolher(p, textos.TITULO_PET, textos.CORPO_PET, opcoes);
}

/** @param {string} id */
const online = (id) => !!porId(id);

// ------------------------------------------------------------------------------------------------ montar a proposta (desafiante)
/**
 * Pergunta os detalhes da aposta e devolve a proposta. `null` = o jogador escolheu "sem aposta"; undefined = desistiu ou deu erro (já avisou).
 * @param {Player} p quem desafia  @param {Player} alvo  @param {"nenhuma" | TipoAposta} tipo  escolhido no formulário do desafio
 * @returns {Promise<Proposta | null | undefined>}
 */
export async function montarProposta(p, alvo, tipo) {
  if (tipo === "nenhuma") return null;
  const cfg = config();
  const motivo = motivoNaoAposta(p);
  if (motivo) return void erro(p, motivo);
  if (tipo !== "caudas" && !itensDisponiveis()) return void erro(p, cfg.duelosApostaItensLigado ? textos.ERROS.armazem : textos.ERROS.itens_desligados);
  if (duplaNoLimite(p.id, alvo.id)) return void erro(p, textos.ERROS.limite_dupla(cfg.duelosApostaMaxPorHora));
  const limite0 = erroLimiteDia(p.id, alvo.id, 0);
  if (limite0) return void erro(p, limite0);
  const token = tomar(p.id);
  if (token === undefined) return void erro(p, textos.ERROS.ocupado);
  try {
    if (tipo === "caudas") {
      const r = await perguntar(p, textos.TITULO_CAUDAS, [{ tipo: "numero", rotulo: textos.ROTULO_VALOR, min: Math.max(1, cfg.duelosApostaCaudasMin), max: Math.min(R.CAUDAS_TETO, cfg.duelosApostaCaudasMax), padrao: Math.max(1, cfg.duelosApostaCaudasMin) }]);
      if (!mantem(p.id, token)) return void erro(p, textos.ERROS.transacao_expirou);
      if (!r) return undefined;
      const n = /** @type {number} */ (r[0]);
      const e = R.erroCaudas(n, { min: cfg.duelosApostaCaudasMin, max: cfg.duelosApostaCaudasMax });
      if (e) return void erro(p, textoErroCaudas(e));
      if (saldo(p) < n) return void erro(p, textos.ERROS.sem_saldo(p.name));
      const limite = erroLimiteDia(p.id, alvo.id, n);
      if (limite) return void erro(p, limite);
      return { tipo, caudas: n, g: { caudas: n }, resumo: R.descreverGarantia("caudas", { caudas: n }) };
    }
    const g = tipo === "item" ? await escolherItem(p) : await escolherPet(p, alvo.id);
    if (!mantem(p.id, token)) return void erro(p, textos.ERROS.transacao_expirou);
    if (!g) return undefined;
    return { tipo, caudas: 0, g, resumo: R.descreverGarantia(tipo, g) };
  } finally {
    soltar(p.id, token);
  }
}

// ------------------------------------------------------------------------------------------------ aceitar (alvo) e travar
/**
 * Confere uma garantia de verdade, agora, contra o que o jogo mostra (nada de confiar no que foi escolhido minutos atrás).
 * @param {Player} p @param {TipoAposta} tipo @param {Garantia} g @param {string} adversarioId
 * @returns {string | undefined} motivo de não valer
 */
function conferirGarantia(p, tipo, g, adversarioId) {
  const cfg = config();
  if (tipo === "caudas") {
    const n = g.caudas ?? 0;
    const e = R.erroCaudas(n, { min: cfg.duelosApostaCaudasMin, max: cfg.duelosApostaCaudasMax });
    if (e) return textoErroCaudas(e);
    return saldo(p) < n ? textos.ERROS.sem_saldo(p.name) : undefined;
  }
  if (tipo === "item") {
    const slot = g.item ? acharSlot(p, g.item) : -1;
    return slot < 0 ? textos.ERROS.item_mudou : undefined;
  }
  const pet = g.pet;
  if (!pet) return textos.ERROS.pet_nao_tem;
  const e = R.erroPet(dadosPet(p), pet.id, dadosPet(adversarioId).own);
  return e ? textos.ERROS[/** @type {"pet_nao_tem" | "pet_equipado" | "pet_vitrine" | "pet_adversario_tem"} */ (`pet_${e}`)] : undefined;
}

/**
 * Slot do inventário com O MESMO item da garantia (-1 = não tem mais). Confere o slot escolhido primeiro; exige a mesma assinatura (tipo, quantidade,
 * nome, encantos, descrição, desgaste, poção) e, se o item empilha, que a própria API diga que as pilhas são compatíveis (isStackableWith).
 * @param {Player} p @param {ItemGarantia} gi
 */
function acharSlot(p, gi) {
  const inv = p.getComponent("minecraft:inventory")?.container;
  if (!inv) return -1;
  const info = refs.get(gi);
  /** @param {ItemStack | undefined} item */
  const serve = (item) => !!item && R.assinarItem(snapItem(item)) === gi.sig && !erroDoItem(p, item) && (!info || info.ref.maxAmount === 1 || info.ref.isStackableWith(item));
  if (info && info.slot >= 0 && info.slot < inv.size && serve(inv.getItem(info.slot))) return info.slot;
  for (let i = 0; i < inv.size; i++) if (serve(inv.getItem(i))) return i;
  return -1;
}

/**
 * O alvo aceitou o desafio com aposta: escolhe a parte dele, o desafiante confirma, os dois são conferidos e a garantia é TRAVADA.
 * Só devolve o id da aposta se tudo deu certo (os dois têm a garantia guardada); senão avisa os dois e não mexe em nada.
 * @param {Player} alvo  quem aceitou  @param {Player} de  quem desafiou  @param {Proposta} prop
 * @param {() => string | undefined} podeComecar  confere (de novo) se o duelo ainda pode começar; devolve o motivo de não poder
 * @returns {Promise<string | undefined>}
 */
export async function aceitarComAposta(alvo, de, prop, podeComecar) {
  const tAlvo = tomar(alvo.id);
  const tDe = tomar(de.id);
  if (tAlvo === undefined || tDe === undefined) {
    soltar(alvo.id, tAlvo);
    soltar(de.id, tDe);
    return void erro(alvo, textos.ERROS.ocupado);
  }
  const vigente = () => mantem(alvo.id, tAlvo) && mantem(de.id, tDe);
  try {
    const t0 = Date.now();
    for (const p of [de, alvo]) {
      const m = motivoNaoAposta(p);
      if (m) return void (erro(alvo, m), erro(de, m));
    }
    if (duplaNoLimite(de.id, alvo.id)) {
      const m = textos.ERROS.limite_dupla(config().duelosApostaMaxPorHora);
      return void (erro(alvo, m), erro(de, m));
    }
    if (prop.tipo !== "caudas" && !itensDisponiveis()) return void (erro(alvo, textos.ERROS.armazem), erro(de, textos.ERROS.armazem));
    // a parte do alvo
    /** @type {Garantia | undefined} */
    let gAlvo;
    if (prop.tipo === "caudas") gAlvo = { caudas: prop.caudas };
    else {
      msg(alvo, textos.ESCOLHA_SUA_PARTE(de.name, prop.resumo));
      gAlvo = prop.tipo === "item" ? await escolherItem(alvo) : await escolherPet(alvo, de.id);
      if (!vigente()) return void (msg(alvo, textos.ERROS.transacao_expirou), msg(de, textos.ERROS.transacao_expirou));
      if (!gAlvo) return void msg(de, textos.APOSTA_RECUSADA(alvo.name));
      // o desafiante vê o que o outro põe e decide
      if (!de.isValid || !alvo.isValid) return void msg(alvo, textos.JOGADOR_SAIU);
      const sim = await confirmar(de, { titulo: textos.CONFIRMAR_CONTRAPARTE, texto: textos.CONFIRMAR_TEXTO(alvo.name, R.descreverGarantia(prop.tipo, gAlvo), prop.resumo), sim: textos.CONFIRMAR_SIM, nao: textos.CONFIRMAR_NAO });
      if (!vigente()) return void (msg(alvo, textos.ERROS.transacao_expirou), msg(de, textos.ERROS.transacao_expirou));
      if (!sim) return void (msg(alvo, textos.APOSTA_RECUSADA(de.name)), msg(de, textos.VOCE_RECUSOU));
      if (Date.now() - t0 > CONFIRMACAO_MAX_MS) return void (msg(alvo, textos.APOSTA_EXPIROU), msg(de, textos.APOSTA_EXPIROU));
    }
    if (!de.isValid || !alvo.isValid) return void msg(alvo.isValid ? alvo : de, textos.JOGADOR_SAIU);
    const impedimento = podeComecar();
    if (impedimento) return void (erro(alvo, impedimento), erro(de, impedimento));
    // limites das últimas 24 h (a conferência que vale: a da proposta pode ter ficado velha)
    const limite = erroLimiteDia(de.id, alvo.id, prop.tipo === "caudas" ? prop.caudas : 0);
    if (limite) return void (erro(alvo, limite), erro(de, limite));
    // conferência final, no jogo de agora
    for (const [p, g, outro] of /** @type {const} */ ([[de, prop.g, alvo], [alvo, gAlvo, de]])) {
      const m = conferirGarantia(p, prop.tipo, g, outro.id);
      if (m) return void (erro(alvo, m), erro(de, m));
    }
    const id = reservarId();
    if (!id) return void (erro(alvo, textos.NAO_TRAVOU), erro(de, textos.NAO_TRAVOU));
    const rec = R.novaAposta({
      id, tipo: prop.tipo, agoraMs: Date.now(), taxaPct: config().duelosApostaTaxaPct,
      a: { id: de.id, nome: de.name, g: prop.g }, b: { id: alvo.id, nome: alvo.name, g: gAlvo },
    });
    if (rec.p.a.g.item) rec.p.a.g.item.est = R.idEstrutura(id, "a");
    if (rec.p.b.g.item) rec.p.b.g.item.est = R.idEstrutura(id, "b");
    registros.set(id, rec);
    return travar(rec) ? id : undefined;
  } catch (e) {
    registrarErro("Apostas: aceitar", e);
    erro(alvo, textos.NAO_TRAVOU);
    erro(de, textos.NAO_TRAVOU);
    return undefined;
  } finally {
    soltar(alvo.id, tAlvo);
    soltar(de.id, tDe);
  }
}

// ------------------------------------------------------------------------------------------------ marca no item
/** A marca sobreviveu a uma ida e volta pelo armazém? (false = não: o auto-teste da primeira entrega viu que ela se perdeu.) */
const marcaFunciona = () => lerMundo(CH_MARCA, true) !== false;

/** @param {Player} p @param {string} marca */
function temMarca(p, marca) {
  const inv = p.getComponent("minecraft:inventory")?.container;
  if (!inv) return false;
  for (let i = 0; i < inv.size; i++) if (inv.getItem(i)?.getDynamicProperty(PROP_MARCA) === marca) return true;
  return false;
}

/** Tira a marca do item (se ainda estiver no inventário). Sem efeito se não achar. @param {Player} p @param {string} marca */
function limparMarca(p, marca) {
  try {
    const inv = p.getComponent("minecraft:inventory")?.container;
    if (!inv) return;
    for (let i = 0; i < inv.size; i++) {
      const it = inv.getItem(i);
      if (it?.getDynamicProperty(PROP_MARCA) === marca) {
        it.setDynamicProperty(PROP_MARCA, undefined);
        inv.setItem(i, it);
      }
    }
  } catch (e) {
    registrarErro("Apostas: limpar a marca do item", e);
  }
}

/**
 * Marca o item que vai para o cofre (só item não empilhável aceita). Guarda a marca na garantia (`mk`) para a reconciliação.
 * @param {Player} p @param {number} slot @param {ItemGarantia} gi @param {string} marca
 * @returns {boolean} se marcou
 */
function marcarItem(p, slot, gi, marca) {
  gi.mk = "";
  if (gi.emp || !marcaFunciona()) return false;
  try {
    const inv = p.getComponent("minecraft:inventory")?.container;
    const it = inv?.getItem(slot);
    if (!inv || !it || !R.itemMarcavel(it.maxAmount)) return false;
    it.setDynamicProperty(PROP_MARCA, marca);
    inv.setItem(slot, it);
    gi.mk = marca;
    return true;
  } catch (e) {
    registrarErro("Apostas: marcar o item", e);
    return false;
  }
}

/**
 * Depois de uma entrega, confere que a marca chegou ao inventário do destino. Se não chegou, a marca não sobrevive ao armazém neste servidor:
 * deixa de usar marcas (o caminho conservador, "ambigua", passa a valer).
 * @param {Player} dest @param {string} marca
 */
function conferirMarcaDepoisDaEntrega(dest, marca) {
  if (temMarca(dest, marca)) return;
  salvarMundo(CH_MARCA, false);
  registrarLogEquipe("Apostas", textos.LOG_ACAO.falha, `a marca do item não sobreviveu ao armazém; marcas desligadas (itens em "liquidando" voltam a depender da staff)`);
}

/**
 * Tira a garantia de UM jogador (síncrono). A intenção já está gravada. Devolve se saiu inteira.
 * @param {Aposta} rec @param {Lado} lado
 * @returns {boolean}
 */
function tirarPerna(rec, lado) {
  const perna = rec.p[lado];
  const p = porId(perna.id);
  if (!p) return false;
  if (rec.tipo === "caudas") {
    const n = perna.g.caudas ?? 0;
    if (n <= 0 || saldo(p) < n) return false;
    adicionarCaudas(p, -n);
    descarregarJogadores(); // pede a gravação já (a documentação não garante QUANDO o disco recebe; veja o cabeçalho)
    return true;
  }
  if (rec.tipo === "item") {
    const item = perna.g.item;
    if (!item) return false;
    const slot = acharSlot(p, item);
    if (slot < 0) return false;
    const marcou = marcarItem(p, slot, item, R.marcaDe(rec.id, lado));
    const certo = guardar(p, slot, nomeEstrutura(item.est), (it) => R.assinarItem(snapItem(it)) === item.sig && !erroDoItem(p, it));
    if (!certo && marcou) limparMarca(p, item.mk ?? "");
    if (!certo) item.mk = "";
    return certo;
  }
  const pet = perna.g.pet;
  if (!pet) return false;
  const d = dadosPet(p);
  const x = d.own[pet.id];
  if (!x || R.erroPet(d, pet.id, {})) return false;
  perna.g.pet = { id: pet.id, nome: pet.nome, nivel: x[0], frags: x[1] }; // o que valer na hora de tirar
  delete d.own[pet.id];
  salvarPet(p);
  return true;
}

/**
 * Trava as duas garantias. Qualquer falha desfaz tudo e devolve o que já saiu. Nunca lança.
 * Se o MUNDO recusar uma gravação depois de a garantia ter saído, a aposta é congelada (nada devolve nem paga de cabeça).
 * @param {Aposta} rec
 * @returns {boolean} se as duas garantias ficaram retidas
 */
function travar(rec) {
  /** @type {Lado[]} */
  const lados = ["a", "b"];
  try {
    R.comecarTravamento(rec);
    if (!gravar(rec)) throw new Error("não consegui gravar a intenção da aposta");
    for (const lado of lados) {
      R.moverPerna(rec, lado, "retirando");
      if (!gravar(rec)) { // a intenção vai para o disco ANTES de mexer no jogador; sem ela, nada sai
        R.moverPerna(rec, lado, "pendente");
        throw new Error("não consegui gravar a intenção de retirar a garantia");
      }
      let certo = false;
      try {
        certo = tirarPerna(rec, lado);
      } catch (e) {
        registrarErro(`Apostas: tirar ${rec.id}/${lado}`, e);
      }
      if (!certo) {
        R.moverPerna(rec, lado, "pendente");
        throw new Error(`a garantia de ${rec.p[lado].nome} não saiu`);
      }
      R.moverPerna(rec, lado, "retida");
      if (!gravarOuCongelar(rec, `a garantia de ${rec.p[lado].nome} saiu, mas o registro não gravou`)) throw new Error("registro não gravou depois de retirar");
    }
    R.concluirTravamento(rec);
    if (!gravarOuCongelar(rec, "as duas garantias saíram, mas o registro final não gravou")) throw new Error("registro final não gravou");
    anotarPar(rec.p.a.id, rec.p.b.id);
    anotarDia(rec);
    registrarLogEquipe("Apostas", textos.LOG_ACAO.travou, `${rec.id} ${rec.p.a.nome} x ${rec.p.b.nome}: ${R.descreverGarantia(rec.tipo, rec.p.a.g)} / ${R.descreverGarantia(rec.tipo, rec.p.b.g)}`);
    for (const lado of lados) msg(porId(rec.p[lado].id), textos.TRAVADA(`${R.descreverGarantia(rec.tipo, rec.p.a.g)} x ${R.descreverGarantia(rec.tipo, rec.p.b.g)}`));
    return true;
  } catch (e) {
    registrarErro(`Apostas: travar ${rec.id}`, e);
    for (const lado of lados) {
      const j = porId(rec.p[lado].id);
      if (j) erro(j, congeladas.has(rec.id) ? textos.CONGELADA : textos.NAO_TRAVOU);
    }
    if (congeladas.has(rec.id)) return false; // o mundo não gravou: não devolve nem paga de cabeça, a staff confere
    R.decidirReembolso(rec, textos.MOTIVOS.cancelado);
    gravar(rec);
    liquidar(rec);
    return false;
  }
}

// ------------------------------------------------------------------------------------------------ resultado do duelo
/**
 * O duelo acabou. `vencedorId` null = empate/erro/saída antes da luta: a aposta é devolvida. Idempotente.
 * `saiuId` = quem saiu do jogo no meio da luta: o pagamento espera a janela de reconexão (config duelosApostaGraceSeg); se a pessoa voltar a
 * tempo a aposta é DEVOLVIDA (no máximo 2 vezes por dia por pessoa, para ninguém "cair" de propósito); se não, a desistência vale.
 * @param {string} apostaId @param {string | null} vencedorId @param {keyof typeof textos.MOTIVOS} [motivo] @param {string} [saiuId]
 */
export function decidirAposta(apostaId, vencedorId, motivo = "empate", saiuId) {
  carregar();
  const rec = registros.get(apostaId);
  if (!rec || rec.estado === "decidida" || rec.queda || congeladas.has(apostaId)) return; // já decidida/esperando/congelada (decidir duas vezes é ignorado)
  try {
    /** @type {Lado | ""} */
    const lado = vencedorId ? (rec.p.a.id === vencedorId ? "a" : rec.p.b.id === vencedorId ? "b" : "") : "";
    const grace = Math.max(0, Math.floor(Number(config().duelosApostaGraceSeg) || 0));
    const saiu = saiuId && (saiuId === rec.p.a.id || saiuId === rec.p.b.id) && saiuId !== vencedorId ? saiuId : "";
    if (saiu && lado !== "" && grace > 0 && rec.estado === "travada" && podeUsarQueda(saiu, Date.now())) {
      rec.queda = { quem: saiu, ate: Date.now() + grace * 1000, vencedor: lado };
      if (!gravarOuCongelar(rec, "a espera pela volta de quem caiu não gravou")) return;
      const nome = rec.p.a.id === saiu ? rec.p.a.nome : rec.p.b.nome;
      msg(porId(/** @type {string} */ (vencedorId)), textos.QUEDA_ESPERA(nome, grace));
      registrarLogEquipe("Apostas", textos.LOG_ACAO.queda, `${rec.id}: ${nome} saiu; espera ${grace} s`);
      return;
    }
    const venceu = lado !== "" && R.decidirVencedor(rec, lado, "duelo");
    if (!venceu) R.decidirReembolso(rec, textos.MOTIVOS[motivo]);
    if (/** @type {string} */ (rec.estado) !== "decidida") return; // (as funções acima mudam o estado; o TS não enxerga)
    if (!gravarOuCongelar(rec, "a decisão da aposta não gravou")) return;
    anotarVencedorDia(rec);
    anunciar(rec);
    liquidar(rec);
  } catch (e) {
    registrarErro(`Apostas: decidir ${apostaId}`, e);
  }
}

/**
 * O duelo não aconteceu (cancelado antes de começar): devolve tudo. Idempotente.
 * @param {string} apostaId @param {keyof typeof textos.MOTIVOS} [motivo]
 */
export function cancelarAposta(apostaId, motivo = "cancelado") {
  decidirAposta(apostaId, null, motivo);
}

/**
 * Anota o duelo de uma aposta (para a staff saber que ela está numa luta ao vivo). @param {string} apostaId @param {number} dueloId
 */
export function ligarAoDuelo(apostaId, dueloId) {
  carregar();
  const rec = registros.get(apostaId);
  if (!rec) return;
  rec.duelo = dueloId;
  gravar(rec);
}

/** @param {Aposta} rec */
function anunciar(rec) {
  for (const lado of /** @type {Lado[]} */ (["a", "b"])) {
    const j = porId(rec.p[lado].id);
    if (!j) continue;
    const outro = rec.p[lado === "a" ? "b" : "a"];
    if (!rec.vencedor) msg(j, textos.DEVOLVIDA(rec.motivo));
    else if (rec.vencedor === lado) msg(j, textos.GANHOU(rec.tipo === "caudas" ? `${R.calcularPote(rec.p[lado].g.caudas ?? 0, rec.taxaPct).premio} Caudas` : R.descreverGarantia(rec.tipo, outro.g)));
    else msg(j, textos.PERDEU(R.descreverGarantia(rec.tipo, rec.p[lado].g)));
  }
}

/** Apostas cuja pessoa que caiu já foi vista OFFLINE (só então "online" significa que voltou). @type {Set<string>} */
const viuSair = new Set();

/**
 * Janela de reconexão: depois de a pessoa voltar (devolve) ou do prazo acabar (paga), fecha a decisão.
 * @param {Aposta} rec
 */
function resolverQueda(rec) {
  const q = rec.queda;
  if (!q) return;
  if (rec.estado !== "travada") {
    delete rec.queda;
    return;
  }
  const agora = Date.now();
  const on = !!porId(q.quem);
  if (!on) viuSair.add(rec.id);
  const acao = R.resolverQueda(q, agora, on && viuSair.has(rec.id), podeUsarQueda(q.quem, agora));
  if (acao === "esperar") return;
  delete rec.queda;
  viuSair.delete(rec.id);
  if (acao === "devolver") {
    usouQueda(q.quem, agora);
    R.decidirReembolso(rec, textos.MOTIVOS.queda);
  } else R.decidirVencedor(rec, q.vencedor, "duelo (saída)");
  if (/** @type {string} */ (rec.estado) !== "decidida") return;
  if (!gravarOuCongelar(rec, "a decisão depois da espera pela volta não gravou")) return;
  anotarVencedorDia(rec);
  anunciar(rec);
  liquidar(rec);
}

// ------------------------------------------------------------------------------------------------ liquidar (entregar o que está retido)
/** @type {Map<string, number>} */
const ultimoAviso = new Map();

/** @param {Aposta} rec */
function liquidar(rec) {
  if (congeladas.has(rec.id)) return;
  reconciliarLiquidando(rec);
  for (const lado of R.pernasAEntregar(rec)) {
    try {
      liquidarPerna(rec, lado);
    } catch (e) {
      registrarErro(`Apostas: liquidar ${rec.id}/${lado}`, e);
    }
    if (congeladas.has(rec.id)) return;
  }
  if (R.fecharSeConcluida(rec)) {
    // se nada chegou a sair de ninguém (todas as pernas "anuladas"), fechar não depende de gravar o registro final
    const nadaSaiu = /** @type {Lado[]} */ (["a", "b"]).every((l) => rec.p[l].st === "anulada");
    if (!nadaSaiu && !gravarOuCongelar(rec, "a aposta concluída não gravou")) return;
    encerrar(rec);
  }
}

/**
 * Avisa uma vez por minuto (por pessoa) que algo espera por ela.
 * @param {string} id @param {string} texto
 */
function avisarAguardando(id, texto) {
  const alvo = porId(id);
  if (!alvo) return;
  const agora = Date.now();
  if (agora - (ultimoAviso.get(id) ?? 0) <= AVISO_ITEM_MS) return;
  ultimoAviso.set(id, agora);
  msg(alvo, texto);
}

/**
 * Entrega a garantia de uma perna ao destino. A intenção ("liquidando") é gravada ANTES de entregar; se ela não gravar, nada é entregue.
 * @param {Aposta} rec @param {Lado} lado
 */
function liquidarPerna(rec, lado) {
  const perna = rec.p[lado];
  if (perna.st !== "retida" || perna.dest === "") return;
  const dest = rec.p[perna.dest];
  if (rec.tipo === "item") {
    const item = perna.g.item;
    const alvo = porId(dest.id);
    if (!item || !alvo) return; // fora do jogo: espera ele entrar
    if (ocupado(alvo) || !armazemPronto()) return;
    const inv = alvo.getComponent("minecraft:inventory")?.container;
    if (!inv || inv.emptySlotsCount < 1) {
      avisarAguardando(alvo.id, textos.ITEM_AGUARDA);
      return;
    }
    R.moverPerna(rec, lado, "liquidando");
    if (!gravar(rec)) { // nada foi entregue ainda: volta atrás e congela
      R.moverPerna(rec, lado, "retida");
      congelar(rec, `${rec.id}/${lado}: a intenção de entregar o item não gravou`);
      return;
    }
    const estrutura = nomeEstrutura(item.est);
    const r = entregar(alvo, estrutura, { t: item.t, q: item.q, n: item.n });
    if (r === "ok") {
      if (item.mk) conferirMarcaDepoisDaEntrega(alvo, item.mk);
      // a estrutura PRECISA ter sumido antes de gravar "liquidada": se sobrar uma, depois de uma queda ela seria entregue outra vez
      const sobrou = existe(estrutura) && !apagarEstrutura(estrutura);
      if (!sobrou) {
        R.moverPerna(rec, lado, "liquidada");
        msg(alvo, textos.ENTREGA_ITEM(item.r));
        if (item.mk) limparMarca(alvo, item.mk);
      } else if (!item.mk) {
        R.moverPerna(rec, lado, "ambigua"); // o item chegou, mas não dá para provar nem apagar a estrutura: a staff confere
        msg(alvo, textos.ENTREGA_ITEM(item.r));
        registrarLogEquipe("Apostas", textos.LOG_ACAO.ambigua, `${rec.id}/${lado}: item entregue, mas a estrutura não apagou`);
      } else {
        msg(alvo, textos.ENTREGA_ITEM(item.r)); // fica "liquidando": a reconciliação acha a marca no inventário e apaga a sobra
      }
    } else if (r === "sem_espaco" || r === "indisponivel") {
      R.moverPerna(rec, lado, "retida"); // nada saiu da estrutura: tenta de novo depois
    } else {
      R.moverPerna(rec, lado, "ambigua"); // "divergente" ou "falhou_depois": a staff confere
      registrarLogEquipe("Apostas", textos.LOG_ACAO.ambigua, `${rec.id}/${lado}: entrega do item deu "${r}"`);
    }
    gravarOuCongelar(rec, `${rec.id}/${lado}: o resultado da entrega do item não gravou`);
    return;
  }
  if (rec.tipo === "pet") {
    const pet = perna.g.pet;
    if (!pet) return;
    R.moverPerna(rec, lado, "liquidando");
    if (!gravar(rec)) {
      R.moverPerna(rec, lado, "retida");
      congelar(rec, `${rec.id}/${lado}: a intenção de entregar o pet não gravou`);
      return;
    }
    const d = dadosPet(dest.id);
    const existente = d.own[pet.id];
    if (existente) {
      // não deveria acontecer (o adversário não podia ter esse pet), mas se aconteceu nada se perde: viram fragmentos
      const investido = CUSTO_NIVEL.slice(0, Math.max(0, pet.nivel - 1)).reduce((s, n) => s + n, 0);
      existente[1] += pet.frags + investido + (FRAGMENTOS[petPorId(pet.id)?.rar ?? "comum"] ?? 1);
    } else d.own[pet.id] = [pet.nivel, pet.frags];
    salvarPet(dest.id);
    if (!porId(dest.id)) esquecerPet(dest.id);
    R.moverPerna(rec, lado, "liquidada");
    gravarOuCongelar(rec, `${rec.id}/${lado}: o pet foi entregue, mas o registro não gravou`);
    msg(porId(dest.id), textos.RECEBEU_PET(pet.nome));
    return;
  }
  // Caudas: grava "liquidando" antes de creditar (se cair no meio, a staff confere; nunca se credita duas vezes)
  if (perna.valor > 0 && saldo(dest.id) + perna.valor > SALDO_MAXIMO) {
    avisarAguardando(dest.id, textos.SALDO_CHEIO); // o prêmio espera "retido" até caber no saldo (o jogo limita o saldo e jogaria o excesso fora)
    return;
  }
  R.moverPerna(rec, lado, "liquidando");
  if (!gravar(rec)) {
    R.moverPerna(rec, lado, "retida");
    congelar(rec, `${rec.id}/${lado}: a intenção de pagar não gravou`);
    return;
  }
  if (perna.valor > 0) {
    adicionarCaudas(dest.id, perna.valor);
    descarregarJogadores();
  }
  R.moverPerna(rec, lado, "liquidada");
  gravarOuCongelar(rec, `${rec.id}/${lado}: as Caudas foram pagas, mas o registro não gravou (depois de uma queda vira "em dúvida", nunca paga duas vezes)`);
}

// ------------------------------------------------------------------------------------------------ reconciliação (rastro verificável)
/**
 * Confere UMA perna que ficou "no meio" (retirando/liquidando) pelo rastro que deixou e a leva ao estado certo.
 * @param {Aposta} rec @param {Lado} lado
 * @returns {import("../core/apostas_regras.js").EstadoPerna} o estado final da perna
 */
function reconciliarPernaDe(rec, lado) {
  const perna = rec.p[lado];
  const pet = perna.g.pet;
  const item = perna.g.item;
  const dest = perna.dest ? rec.p[perna.dest] : undefined;
  /** @type {boolean | undefined} */
  let marcaNoDestino;
  let adiar = false;
  if (perna.st === "liquidando" && item && dest && item.mk && marcaFunciona()) {
    const j = porId(dest.id);
    if (!j) adiar = true; // o destino está offline: não dá para conferir a marca ainda
    else marcaNoDestino = temMarca(j, item.mk);
  }
  const estruturaExiste = item ? existe(nomeEstrutura(item.est)) : false;
  const novo = R.reconciliarPerna(perna, rec.tipo, {
    estruturaExiste,
    petComDono: pet ? !!dadosPet(perna.id).own[pet.id] : false,
    petComDestino: pet && dest ? !!dadosPet(dest.id).own[pet.id] : false,
    marcaNoDestino,
    adiar,
  });
  if (novo !== perna.st) {
    const antes = perna.st;
    R.moverPerna(rec, lado, novo);
    registrarLogEquipe("Apostas", novo === "ambigua" ? textos.LOG_ACAO.ambigua : textos.LOG_ACAO.recuperada, `${rec.id}/${lado} ${perna.nome}: ${antes} → ${novo}`);
    if (novo === "liquidada" && item) {
      if (estruturaExiste) apagarEstrutura(nomeEstrutura(item.est)); // o item já está com o vencedor: a estrutura que sobrou não pode ser entregue de novo
      const j = dest ? porId(dest.id) : undefined;
      if (j && item.mk) limparMarca(j, item.mk);
    }
  }
  return perna.st;
}

/** Pernas paradas em "liquidando" (só existem depois de uma queda): confere pelo rastro assim que der. @param {Aposta} rec */
function reconciliarLiquidando(rec) {
  let mudou = false;
  for (const lado of /** @type {Lado[]} */ (["a", "b"])) {
    if (rec.p[lado].st !== "liquidando") continue;
    const antes = rec.p[lado].st;
    if (reconciliarPernaDe(rec, lado) !== antes) mudou = true;
  }
  if (mudou) gravar(rec);
}

/** Tenta entregar tudo o que está esperando (itens para quem não estava livre, jogador que entrou depois...) e roda o vigia. */
export function tentarPendencias() {
  carregar();
  const agora = Date.now();
  for (const rec of [...registros.values()]) {
    try {
      if (congeladas.has(rec.id)) continue;
      // vigia: travada sem duelo vivo por mais de 2 minutos (o duelo deu erro antes de começar ou terminou sem avisar) = devolve
      if (R.travadaSemDuelo(rec, agora, rec.duelo > 0 && dueloVivo(rec.duelo))) {
        registrarLogEquipe("Apostas", textos.LOG_ACAO.vigia, rec.id);
        devolverRegistro(rec, textos.MOTIVOS.semDuelo);
        continue;
      }
      if (rec.queda) resolverQueda(rec);
      if (rec.estado === "decidida") liquidar(rec);
    } catch (e) {
      registrarErro(`Apostas: pendência ${rec.id}`, e);
    }
  }
}
system.runInterval(() => {
  try {
    if (registros.size > 0 || !carregado) tentarPendencias();
  } catch (e) {
    registrarErro("Apostas: pendências", e);
  }
}, PASSO_PENDENCIAS);

world.afterEvents.playerSpawn.subscribe(({ initialSpawn }) => {
  if (initialSpawn) system.runTimeout(() => {
    try {
      tentarPendencias();
    } catch (e) {
      registrarErro("Apostas: pendências ao entrar", e);
    }
  }, 60);
});

// ------------------------------------------------------------------------------------------------ depois de uma queda
/**
 * Roda uma vez quando o mundo carrega: confere cada perna que ficou "no meio" pelo rastro que ela deixou e devolve toda aposta cujo duelo
 * deixou de existir. Nunca apaga nada sem rastro: o que for dúvida (Caudas) vai para a staff.
 */
export function reconciliarTudo() {
  carregar();
  for (const rec of [...registros.values()]) {
    try {
      for (const lado of /** @type {Lado[]} */ (["a", "b"])) reconciliarPernaDe(rec, lado);
      if (R.recuperarOrfa(rec)) registrarLogEquipe("Apostas", textos.LOG_ACAO.recuperada, `${rec.id}: devolvida (${textos.MOTIVOS.reinicio})`);
      gravar(rec);
      liquidar(rec);
    } catch (e) {
      registrarErro(`Apostas: reconciliar ${rec.id}`, e);
    }
  }
}
world.afterEvents.worldLoad.subscribe(() => system.runTimeout(() => {
  try {
    reconciliarTudo();
  } catch (e) {
    registrarErro("Apostas: reconciliação", e);
  }
}, 100));

// ------------------------------------------------------------------------------------------------ devolver (vigia, staff)
/**
 * Devolve uma aposta ainda não decidida: confere as pernas pelo rastro, decide o reembolso, grava e entrega. Idempotente
 * (aposta já decidida ou encerrada não é mexida).
 * @param {Aposta} rec @param {string} motivo @param {boolean} [forcar]  a staff manda mesmo com a aposta congelada em dúvida
 * @returns {"devolvida" | "em_uso" | "ja_decidida" | "em_duvida"}
 */
function devolverRegistro(rec, motivo, forcar = false) {
  if (rec.estado === "decidida" || R.FINAIS.includes(/** @type {any} */ (rec.estado))) return "ja_decidida";
  if (congeladas.has(rec.id) && !forcar) return "em_duvida";
  if (rec.estado === "travada" && rec.duelo > 0 && dueloVivo(rec.duelo)) return "em_uso";
  if (forcar) congeladas.delete(rec.id);
  delete rec.queda;
  viuSair.delete(rec.id);
  for (const lado of /** @type {Lado[]} */ (["a", "b"])) if (["retirando", "liquidando"].includes(rec.p[lado].st)) reconciliarPernaDe(rec, lado);
  R.decidirReembolso(rec, motivo);
  if (/** @type {string} */ (rec.estado) !== "decidida") return "ja_decidida";
  if (!gravarOuCongelar(rec, "a devolução não gravou")) return "em_duvida";
  anotarVencedorDia(rec);
  anunciar(rec);
  liquidar(rec);
  return "devolvida";
}

/**
 * Staff: o mundo voltou a gravar? Grava o registro de novo (a memória tem o estado certo, já com o efeito feito) e segue de onde parou.
 * @param {Aposta} rec
 * @returns {"nada" | "nao_gravou" | "retomada"}
 */
function retomarRegistro(rec) {
  if (!congeladas.has(rec.id)) return "nada";
  if (!gravar(rec)) return "nao_gravou";
  congeladas.delete(rec.id);
  liquidar(rec);
  return "retomada";
}

/**
 * Staff: devolve TODAS as apostas abertas que podem ser devolvidas com segurança. Idempotente: rodar de novo não muda nada.
 * Não mexe em aposta no duelo ao vivo, já decidida (essa se resolve sozinha) nem em dúvida (a staff confere à mão).
 * @param {string} quem nome de quem mandou (vai para o log)
 * @returns {{ devolvidas: number, emUso: number, emDuvida: number, jaDecididas: number }}
 */
export function devolverTodasAbertas(quem) {
  carregar();
  const r = { devolvidas: 0, emUso: 0, emDuvida: 0, jaDecididas: 0 };
  for (const rec of [...registros.values()]) {
    const duvida = rec.p.a.st === "ambigua" || rec.p.b.st === "ambigua";
    if (duvida) {
      r.emDuvida++;
      continue;
    }
    const x = devolverRegistro(rec, textos.MOTIVOS.staff);
    if (x === "devolvida") r.devolvidas++;
    else if (x === "em_uso") r.emUso++;
    else if (x === "em_duvida") r.emDuvida++;
    else r.jaDecididas++;
  }
  registrarLogEquipe(quem, textos.LOG_ACAO.staff, `devolver todas: ${r.devolvidas} devolvidas, ${r.emUso} em duelo, ${r.emDuvida} em dúvida, ${r.jaDecididas} já decididas`);
  return r;
}

// ------------------------------------------------------------------------------------------------ painel da staff
/** @param {Aposta} rec */
const emDuvida = (rec) => congeladas.has(rec.id) || rec.p.a.st === "ambigua" || rec.p.b.st === "ambigua";

/** @param {Aposta} rec */
const linhaDe = (rec) => textos.LINHA_ABERTA(rec.id, `${rec.estado}${emDuvida(rec) ? " · EM DÚVIDA" : ""}`, `${rec.p.a.nome}: ${R.descreverGarantia(rec.tipo, rec.p.a.g)}`, `${rec.p.b.nome}: ${R.descreverGarantia(rec.tipo, rec.p.b.g)}`);

/**
 * Apostas abertas e o histórico (para a staff conferir), com a saída para devolver uma aposta presa ou todas de uma vez.
 * @param {Player} player @param {() => any} [voltar]
 */
export async function menuApostasStaff(player, voltar) {
  carregar();
  const aqui = () => menuApostasStaff(player, voltar);
  const abertas = [...registros.values()];
  const duvidas = abertas.filter(emDuvida);
  const hist = /** @type {any[]} */ (lerMundo(CH_HISTORICO, []));
  const historico = (Array.isArray(hist) ? hist : []).slice(0, 8).map((h) => `§8${h.id} §7${h.estado}${h.v ? ` (venceu ${h.v === "a" ? "o 1º" : "o 2º"})` : ""}\n§8${h.a} §7x §8${h.b}`).join("\n");
  const corpo = [textos.CORPO_STAFF(abertas.length, duvidas.length), abertas.length ? "" : textos.SEM_ABERTAS, "", historico || textos.SEM_HISTORICO].join("\n");
  const lista = new Lista(textos.TITULO_STAFF).texto(corpo);
  if (abertas.length > 0) {
    lista.botao(textos.DEVOLVER_TODAS, undefined, async (p) => {
      if (!(await confirmar(p, { titulo: textos.DEVOLVER_TODAS, texto: textos.CONFIRMA_DEVOLVER_TODAS(registros.size) }))) return aqui();
      const r = devolverTodasAbertas(p.name);
      ok(p, textos.RESULTADO_DEVOLVER_TODAS(r.devolvidas, r.emUso, r.emDuvida));
      return aqui();
    });
  }
  for (const rec of abertas.slice(0, 20)) {
    lista.botao(linhaDe(rec), undefined, (p) => detalheStaff(p, rec.id, aqui));
  }
  await lista.voltar(voltar).abrir(player);
}

/** @param {Player} player @param {string} id @param {() => any} voltar */
async function detalheStaff(player, id, voltar) {
  const rec = registros.get(id);
  if (!rec) return voltar();
  const aqui = () => detalheStaff(player, id, voltar);
  const emUso = rec.duelo > 0 && dueloVivo(rec.duelo) && rec.estado === "travada";
  const linhas = [linhaDe(rec)];
  if (congeladas.has(rec.id)) linhas.push(textos.CONGELADA_AVISO);
  for (const lado of /** @type {Lado[]} */ (["a", "b"])) {
    const perna = rec.p[lado];
    linhas.push(`§7${perna.nome}: §f${R.descreverGarantia(rec.tipo, perna.g)} §7[${perna.st}${perna.dest ? ` → ${rec.p[perna.dest].nome}` : ""}]`);
    if (perna.st === "ambigua" && rec.tipo === "caudas") linhas.push(textos.AMBIGUA_AVISO(perna.nome, perna.valor || (perna.g.caudas ?? 0)));
  }
  const lista = new Lista(`${textos.TITULO_STAFF} · ${rec.id}`).texto(linhas.join("\n"));
  if (congeladas.has(rec.id)) {
    lista.botao(textos.RETOMAR, undefined, async (p) => {
      const atual = registros.get(id);
      const x = atual ? retomarRegistro(atual) : "nada";
      registrarLogEquipe(p.name, textos.LOG_ACAO.staff, `${id}: retomar → ${x}`);
      if (x === "retomada") ok(p, "§aGravou e a aposta segue.");
      else erro(p, x === "nao_gravou" ? textos.AINDA_NAO_GRAVA : textos.JA_MUDOU);
      return voltar();
    });
  }
  if ((rec.estado === "decidida" && !congeladas.has(rec.id)) || emUso) {
    // nada: a aposta segue sozinha (decidida) ou está num duelo ao vivo
  } else {
    lista.botao(textos.DEVOLVER_TUDO, undefined, async (p) => {
      const atual = registros.get(id);
      if (!atual) return voltar();
      if (atual.duelo > 0 && dueloVivo(atual.duelo)) return erro(p, textos.EM_USO);
      if (!(await confirmar(p, { titulo: textos.DEVOLVER_TUDO, texto: textos.CONFIRMA_DEVOLVER(atual.id) }))) return aqui();
      const x = devolverRegistro(atual, textos.MOTIVOS.staff, true); // a staff decidiu (mesmo em dúvida)
      registrarLogEquipe(p.name, textos.LOG_ACAO.staff, `${atual.id}: ${x}`);
      if (x === "devolvida") ok(p, "§aAposta devolvida.");
      else if (x === "em_uso") erro(p, textos.EM_USO);
      else erro(p, textos.JA_MUDOU);
      return voltar();
    });
  }
  for (const lado of /** @type {Lado[]} */ (["a", "b"])) {
    const perna = rec.p[lado];
    if (perna.st !== "ambigua") continue;
    lista.botao(`Resolver ${perna.nome}: já estava certo`, undefined, async (p) => {
      const r = registros.get(id);
      if (!r || r.p[lado].st !== "ambigua") return void (msg(p, textos.JA_MUDOU), voltar());
      R.moverPerna(r, lado, "liquidada"); // a staff conferiu: nada a fazer
      registrarLogEquipe(p.name, textos.LOG_ACAO.staff, `${r.id}/${lado}: dúvida resolvida sem ajuste`);
      gravar(r);
      liquidar(r);
      return voltar();
    });
    if (rec.tipo === "item" && perna.dest && perna.g.item) {
      lista.botao(textos.REENTREGAR_ITEM(perna.nome), undefined, async (p) => {
        const confirmou = await confirmar(p, { titulo: textos.REENTREGAR_ITEM(perna.nome), texto: textos.CONFIRMA_REENTREGAR });
        if (!confirmou) return aqui();
        // o formulário ficou aberto: confere de novo o estado de agora
        const r = registros.get(id);
        const x = r?.p[lado];
        if (!r || !x || x.st !== "ambigua" || !x.dest || !x.g.item) return void (msg(p, textos.JA_MUDOU), voltar());
        if (!existe(nomeEstrutura(x.g.item.est))) return void (erro(p, textos.SEM_ESTRUTURA), voltar());
        const j = porId(r.p[x.dest].id);
        if (x.g.item.mk && marcaFunciona() && j && temMarca(j, x.g.item.mk)) return void (erro(p, textos.JA_ESTA_COM_ELE), voltar());
        R.moverPerna(r, lado, "retida"); // volta a ser entregável
        registrarLogEquipe(p.name, textos.LOG_ACAO.staff, `${r.id}/${lado}: item será entregue de novo`);
        gravar(r);
        liquidar(r);
        return voltar();
      });
    }
    if (rec.tipo === "caudas" && perna.dest) {
      const valor = perna.valor;
      lista.botao(`Resolver ${perna.nome}: creditar ${valor} Caudas a ${rec.p[perna.dest].nome}`, undefined, async (p) => {
        const confirmou = await confirmar(p, { titulo: "Creditar Caudas", texto: `Creditar ${valor} Caudas a ${rec.p[perna.dest || "a"].nome}? Confira o saldo antes: isto cria Caudas.` });
        if (!confirmou) return aqui();
        // o formulário ficou aberto: outra pessoa da staff pode ter resolvido enquanto isso. Confere o estado de AGORA, antes de qualquer efeito.
        const r = registros.get(id);
        const x = r?.p[lado];
        if (!r || !x || x.st !== "ambigua" || !x.dest) return void (msg(p, textos.JA_MUDOU), voltar());
        const dest = r.p[x.dest];
        if (saldo(dest.id) + x.valor > SALDO_MAXIMO) return void (erro(p, textos.SALDO_CHEIO), voltar());
        // grava "liquidada" ANTES de creditar: se o servidor cair no meio, no pior caso a staff credita à mão; nunca duas vezes
        R.moverPerna(r, lado, "liquidada");
        if (!gravar(r)) {
          R.moverPerna(r, lado, "ambigua");
          return void (erro(p, "§cNão consegui gravar: nada foi creditado."), voltar());
        }
        adicionarCaudas(dest.id, x.valor);
        descarregarJogadores();
        registrarLogEquipe(p.name, textos.LOG_ACAO.staff, `${r.id}/${lado}: creditou ${x.valor} Caudas`);
        liquidar(r);
        return voltar();
      });
    }
  }
  await lista.voltar(voltar).abrir(player);
}

/** Resumo para o texto do desafio ("200 Caudas", "1× diamond sword [sharpness 5]", "Raposinha-Mel (nível 2)"). @param {Proposta} prop */
export const descreverProposta = (prop) => prop.resumo;
export { textos as textosApostas };
