// @ts-check
// Regras puras das molduras (sem nada do Minecraft: dá para testar em Node). A moldura guarda o item numa entidade de exibição; o que
// importa aqui é NUNCA perder o item de ninguém: conferir que o jogo aceitou o item antes de tirá-lo da mão, conferir o balanço de itens
// no fim de cada interação (rede de segurança), não refazer a entidade por engano e não estourar o limite de gravação do mundo.

export const MAX_REGISTROS = 400;
/** Cada propriedade dinâmica do mundo aceita 30.000 caracteres; fica uma folga. */
export const LIMITE_INDICE = 28000;
/** Quantas conferências seguidas sem achar a entidade antes de refazê-la (a entidade pode só não ter carregado ainda). */
export const FALTAS_PARA_REFAZER = 2;

/**
 * @typedef {object} Registro
 * @property {string} id
 * @property {string} nome
 * @property {number} giro
 * @property {string[]} [lore]
 * @property {number} [dano]  durabilidade gasta
 * @property {[string, number][]} [ench]  encantamentos [id, nível]
 */

/**
 * Registro de uma moldura a partir do que o item tem (só grava o que existe, para o índice não crescer à toa).
 * @param {{ id: string, nome?: string, lore?: string[], dano?: number, ench?: [string, number][] }} item
 * @param {number} giro
 * @returns {Registro}
 */
export function montarRegistro(item, giro) {
  /** @type {Registro} */
  const reg = { id: item.id, nome: item.nome ?? "", giro: Number.isInteger(giro) ? giro : 0 };
  const lore = (item.lore ?? []).filter((l) => typeof l === "string").slice(0, 8).map((l) => l.slice(0, 80));
  if (lore.length > 0) reg.lore = lore;
  if (Number.isFinite(item.dano) && /** @type {number} */ (item.dano) > 0) reg.dano = Math.floor(/** @type {number} */ (item.dano));
  const ench = (item.ench ?? []).filter((e) => Array.isArray(e) && typeof e[0] === "string" && Number.isInteger(e[1]) && e[1] > 0).slice(0, 12);
  if (ench.length > 0) reg.ench = ench;
  return reg;
}

/**
 * O índice cabe no limite de gravação? (quantidade e tamanho)
 * @param {Record<string, unknown>} indice
 */
export function indiceCabe(indice) {
  return Object.keys(indice).length <= MAX_REGISTROS && JSON.stringify(indice).length <= LIMITE_INDICE;
}

/**
 * Tira os detalhes (lore, encantos, dano) dos registros mais antigos até caber. Nunca descarta o registro em si.
 * @param {Record<string, Registro>} indice
 * @returns {Record<string, Registro>}
 */
export function encolherIndice(indice) {
  if (JSON.stringify(indice).length <= LIMITE_INDICE) return indice;
  /** @type {Record<string, Registro>} */
  const saida = {};
  for (const [k, v] of Object.entries(indice)) saida[k] = { ...v };
  for (const k of Object.keys(saida)) {
    delete saida[k].lore;
    if (JSON.stringify(saida).length <= LIMITE_INDICE) break;
    delete saida[k].ench;
    if (JSON.stringify(saida).length <= LIMITE_INDICE) break;
  }
  return saida;
}

/**
 * O jogo aceitou o item na entidade? (setEquipment pode devolver false ou não fazer nada: nesse caso o item NÃO pode sair da mão)
 * @param {string} esperadoId
 * @param {string | undefined} lidoId  o que a entidade mostra depois de gravar
 */
export const colocouMesmo = (esperadoId, lidoId) => !!esperadoId && esperadoId === lidoId;

/**
 * @typedef {object} Assinatura
 * @property {string} id
 * @property {number} qtd
 * @property {string} [nome]
 * @property {string[]} [lore]
 * @property {number} [dano]
 * @property {[string, number][]} [ench]
 * @property {string[]} [props]  propriedades dinâmicas do item ("chave=valor"), quando legíveis
 */

/**
 * Forma comparável de um item (o que o jogador reconhece como "o mesmo item"): tipo, quantidade, nome, lore, dano e encantos (sem ordem).
 * @param {Assinatura | undefined} s
 */
export function normalizarAssinatura(s) {
  if (!s || typeof s.id !== "string" || !s.id) return undefined;
  return {
    id: s.id,
    qtd: Number.isFinite(s.qtd) ? Math.floor(s.qtd) : 1,
    nome: s.nome ?? "",
    lore: (s.lore ?? []).filter((l) => typeof l === "string"),
    dano: Number.isFinite(s.dano) ? Math.floor(/** @type {number} */ (s.dano)) : 0,
    ench: (s.ench ?? [])
      .filter((e) => Array.isArray(e) && typeof e[0] === "string")
      .map((e) => `${e[0]}:${e[1]}`)
      .sort(),
    props: (s.props ?? []).map(String).sort(),
  };
}

/**
 * O que a entidade mostra depois de gravar é MESMO o item que queríamos guardar? Só o tipo não basta: numa troca por um item do mesmo tipo,
 * uma gravação que falhou em silêncio deixaria o item antigo (mesmo tipo) e passaria como sucesso, perdendo o novo.
 * @param {Assinatura | undefined} esperada
 * @param {Assinatura | undefined} lida
 */
export function gravouIgual(esperada, lida) {
  const a = normalizarAssinatura(esperada);
  const b = normalizarAssinatura(lida);
  return !!a && !!b && JSON.stringify(a) === JSON.stringify(b);
}

/**
 * @param {{ id: string, qtd: number }[]} pilhas
 * @param {string} id
 */
export function contarTipo(pilhas, id) {
  let n = 0;
  for (const p of pilhas) if (p && p.id === id && Number.isFinite(p.qtd)) n += p.qtd;
  return n;
}

/**
 * Rede de segurança: depois da interação, quantos itens do tipo sumiram? (>0 = perdeu algo e precisa devolver)
 * @param {{ antes: number, depois: number, indoParaMoldura: number, voltandoDaMoldura: number, criativo: boolean, noChao?: number }} b
 *   antes/depois = quantos do tipo o jogador tinha; indoParaMoldura = quantos entraram na moldura (0 ou 1);
 *   voltandoDaMoldura = quantos da moldura foram entregues ao jogador (0 ou 1);
 *   noChao = quantos dos entregues caíram aos pés do jogador (inventário cheio): não estão no inventário, mas NÃO sumiram
 * @returns {number}
 */
export function faltaNoBalanco({ antes, depois, indoParaMoldura, voltandoDaMoldura, criativo, noChao = 0 }) {
  const gasto = criativo ? 0 : indoParaMoldura;
  const esperado = antes - gasto + voltandoDaMoldura;
  return Math.max(0, esperado - depois - Math.max(0, noChao));
}

/**
 * Conta de conferências seguidas sem a entidade (zera quando ela aparece).
 * @param {Record<string, number>} faltas
 * @param {string} chave
 * @param {boolean} existe
 * @returns {number} novo valor
 */
export function registrarFalta(faltas, chave, existe) {
  if (existe) {
    delete faltas[chave];
    return 0;
  }
  faltas[chave] = (faltas[chave] ?? 0) + 1;
  return faltas[chave];
}

/** @param {number} faltas */
export const deveRefazer = (faltas) => faltas >= FALTAS_PARA_REFAZER;
