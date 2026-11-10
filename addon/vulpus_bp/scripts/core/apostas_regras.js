// @ts-check
// Regras puras das apostas em duelos (sem nada do Minecraft): validação, limites, o pote e a MÁQUINA DE ESTADOS do cofre.
// O jogo (sistemas/apostas.js) só executa o que estas regras mandam e grava o registro; dá para testar tudo em Node puro.
//
// Ideia central: cada aposta é UM REGISTRO persistido (com uma "perna" por jogador). Nada é tirado de ninguém sem antes gravar a intenção
// ("retirando"), e nada é entregue sem antes gravar "liquidando". Assim, depois de uma queda do servidor, cada perna cai num estado que se
// resolve de forma segura (veja `reconciliarPerna`): o item e o pet deixam rastro verificável (estrutura / coleção / marca no item), então se
// sabe se saíram; as Caudas NÃO deixam rastro, então uma perna de Caudas parada em "retirando" ou "liquidando" vira "ambigua" e vai para a
// staff conferir. Escolha de projeto: errar para o lado de NÃO duplicar (a staff devolve à mão o raro caso de perda), nunca criar Caudas do nada.
// (Um livro-razão atômico dentro do registro do jogador eliminaria a dúvida das Caudas; NÃO foi feito agora. Veja a seção "Como fazer depois" do
// relatório da revisão.)

export const TIPOS = /** @type {const} */ (["caudas", "item", "pet"]);
/** @typedef {"caudas" | "item" | "pet"} TipoAposta */
/** @typedef {"a" | "b"} Lado */

/** Estados da aposta. */
export const ESTADOS = /** @type {const} */ (["acordada", "travando", "travada", "decidida", "paga", "devolvida", "cancelada"]);
/** @typedef {"acordada" | "travando" | "travada" | "decidida" | "paga" | "devolvida" | "cancelada"} EstadoAposta */
/** Estados finais (o registro sai da lista de abertas). */
export const FINAIS = /** @type {const} */ (["paga", "devolvida", "cancelada"]);

/** Estados de cada perna (o que foi feito com a garantia de UM jogador). */
/** @typedef {"pendente" | "retirando" | "retida" | "liquidando" | "liquidada" | "anulada" | "ambigua"} EstadoPerna */

/** Teto de Caudas por aposta, por mais que a staff configure (o saldo máximo do jogo é 1 bilhão). */
export const CAUDAS_TETO = 100_000_000;
/** Teto da taxa da casa (só em apostas de Caudas), em %. */
export const TAXA_TETO_PCT = 20;
export const HORA_MS = 3_600_000;

/**
 * @typedef {object} ItemGarantia
 * @property {string} t  typeId
 * @property {number} q  quantidade
 * @property {string} n  nameTag ("" = nenhum)
 * @property {string} r  resumo legível (nome, encantamentos...) para o adversário avaliar
 * @property {string} sig  assinatura para conferir que é o MESMO item na hora de travar
 * @property {string} est  nome curto da estrutura onde o item fica guardado (vazio até travar)
 * @property {boolean} [emp]  item empilhável (maxAmount > 1): não aceita marca (propriedade dinâmica só vale em item não empilhável)
 * @property {string} [mk]  marca gravada no item ao travar (vazio = sem marca); serve para saber, depois de uma queda, se ele já chegou ao destino
 */
/**
 * @typedef {object} PetGarantia
 * @property {string} id
 * @property {string} nome
 * @property {number} nivel
 * @property {number} frags
 */
/** @typedef {{ caudas?: number, item?: ItemGarantia, pet?: PetGarantia }} Garantia */
/**
 * @typedef {object} Perna
 * @property {string} id  id do jogador
 * @property {string} nome
 * @property {Garantia} g
 * @property {EstadoPerna} st
 * @property {Lado | ""} dest  para quem vai a garantia depois da decisão ("" = ainda não decidida)
 * @property {number} valor  Caudas que esta perna paga ao destino (já sem a taxa); só em apostas de Caudas
 * @property {string} nota
 */
/**
 * @typedef {object} Aposta
 * @property {1} v
 * @property {string} id
 * @property {TipoAposta} tipo
 * @property {EstadoAposta} estado
 * @property {number} criada  ms
 * @property {number} duelo  id do duelo (0 = ainda sem)
 * @property {number} taxaPct
 * @property {Lado | ""} vencedor
 * @property {string} motivo
 * @property {{ a: Perna, b: Perna }} p
 * @property {Queda} [queda]  saída do jogo no meio da luta: o pagamento espera a janela de reconexão
 */
/** @typedef {{ quem: string, ate: number, vencedor: Lado }} Queda */

/** @param {unknown} n */
const inteiro = (n) => (typeof n === "number" && Number.isFinite(n) ? Math.floor(n) : 0);

// ---------------------------------------------------------------- validações

/**
 * Valor de Caudas válido (inteiro) e dentro dos limites da staff; devolve o motivo do erro ou undefined.
 * @param {unknown} valor
 * @param {{ min: number, max: number }} lim
 * @returns {"invalido" | "minimo" | "maximo" | undefined}
 */
export function erroCaudas(valor, lim) {
  if (typeof valor !== "number" || !Number.isInteger(valor) || valor <= 0) return "invalido";
  if (valor < Math.max(1, lim.min)) return "minimo";
  if (valor > Math.min(CAUDAS_TETO, lim.max)) return "maximo";
  return undefined;
}

/**
 * Quem pode apostar: conta com idade, tempo de jogo e nível mínimos (contas novas são o jeito mais fácil de passar itens ou Caudas para si mesmo).
 * "idade" = tempo desde a 1ª entrada (conta velha mas parada passa); "jogo" = horas REAIS jogadas (`tempoSeg`, o contador do jogo).
 * @param {{ primeiraMs: number, agoraMs: number, nivel: number, tempoSeg?: number }} j  primeiraMs = 1ª entrada (0 = desconhecida: não passa)
 * @param {{ idadeHoras: number, nivelMin: number, horasJogoMin?: number }} lim
 * @returns {"idade" | "nivel" | "jogo" | undefined}
 */
export function erroElegibilidade(j, lim) {
  if (lim.idadeHoras > 0 && (!(j.primeiraMs > 0) || j.agoraMs - j.primeiraMs < lim.idadeHoras * HORA_MS)) return "idade";
  if (j.nivel < lim.nivelMin) return "nivel";
  if ((lim.horasJogoMin ?? 0) > 0 && !((j.tempoSeg ?? 0) >= lim.horasJogoMin * 3600)) return "jogo";
  return undefined;
}

/** Recipientes (caixa de shulker, trouxa): o conteúdo não aparece na assinatura nem para o adversário, então nunca entram. @param {string} typeId */
export const ehRecipiente = (typeId) => /(?:^|[:_])(?:shulker_box|bundle)$/.test(typeId);

/** Linha de descrição que os itens dos minigames carregam ("§8mgfrasco:", "§8mghub:", "§8mgesp:"...): item do servidor, não vale como garantia. @param {string[]} lore */
export const loreDoServidor = (lore) => lore.some((l) => l.startsWith("§8mg"));

/**
 * Item que NUNCA entra numa aposta: itens próprios da Vulpus (menu, Kitsune, decoração, varinha...), itens dos minigames e que voltam sozinhos
 * depois da morte, itens travados, recipientes (shulker, trouxa) e quem está no criativo ou espectador (o item pode ter vindo de graça).
 * @param {{ typeId: string, travado: boolean, modo: string, conteudo?: boolean, servidor?: boolean }} i
 * @returns {"proprio" | "servidor" | "conteudo" | "travado" | "modo" | undefined}
 */
export function erroItem(i) {
  if (i.modo === "Creative" || i.modo === "Spectator") return "modo";
  if (i.typeId.startsWith("vulpus:")) return "proprio";
  if (i.servidor) return "servidor";
  if (i.conteudo || ehRecipiente(i.typeId)) return "conteudo";
  if (i.travado) return "travado";
  return undefined;
}

/**
 * Pet que pode ser apostado: a pessoa tem, NÃO está equipado nem de vitrine (precisa tirar antes), e o adversário ainda não tem esse pet
 * (cada pessoa só tem um de cada; sem isso o prêmio viraria fragmentos e a aposta ficaria desigual).
 * @param {{ own: Record<string, [number, number]>, ativos: string[], vitrine: string }} dono
 * @param {string} petId
 * @param {Record<string, unknown>} adversarioOwn
 * @returns {"nao_tem" | "equipado" | "vitrine" | "adversario_tem" | undefined}
 */
export function erroPet(dono, petId, adversarioOwn) {
  if (!dono.own[petId]) return "nao_tem";
  if (dono.ativos.includes(petId)) return "equipado";
  if (dono.vitrine === petId) return "vitrine";
  if (adversarioOwn[petId]) return "adversario_tem";
  return undefined;
}

// ---------------------------------------------------------------- limite por dupla (anti-combinação)

/** Chave da dupla, sem importar a ordem. @param {string} a @param {string} b */
export const chaveDupla = (a, b) => (a < b ? `${a}|${b}` : `${b}|${a}`);

/**
 * Quantas apostas a dupla fez na última hora (só conta as timestamps dentro da janela).
 * @param {number[]} lista  ms de cada aposta anterior
 * @param {number} agoraMs
 * @param {number} [janelaMs]
 */
export const contarNaJanela = (lista, agoraMs, janelaMs = HORA_MS) => lista.filter((t) => Number.isFinite(t) && agoraMs - t < janelaMs && t <= agoraMs).length;

/**
 * A dupla já bateu o limite de apostas por hora? (0 = sem limite.)
 * @param {number[]} lista @param {number} agoraMs @param {number} maxPorHora
 */
export const duplaNoLimite = (lista, agoraMs, maxPorHora) => maxPorHora > 0 && contarNaJanela(lista, agoraMs) >= maxPorHora;

/**
 * Registra uma aposta da dupla e descarta o que já saiu da janela (o mapa não cresce sem fim).
 * @param {Record<string, number[]>} mapa  muda e devolve o mesmo objeto
 * @param {string} a @param {string} b @param {number} agoraMs
 */
export function anotarDupla(mapa, a, b, agoraMs) {
  const chave = chaveDupla(a, b);
  mapa[chave] = [...(mapa[chave] ?? []).filter((t) => agoraMs - t < HORA_MS), agoraMs];
  for (const k of Object.keys(mapa)) {
    mapa[k] = mapa[k].filter((t) => agoraMs - t < HORA_MS);
    if (mapa[k].length === 0) delete mapa[k];
  }
  return mapa;
}

// ---------------------------------------------------------------- limites do dia (anti-lavagem entre contas)

export const DIA_MS = 24 * HORA_MS;
export const QUEDAS_POR_DIA = 2;
/** @typedef {{ i: string, t: number, a: string, b: string, v: number, w: string }} EntradaDia  i = id da aposta, v = Caudas de CADA um, w = quem venceu ("" = ainda não decidiu ou devolveu) */

/**
 * Só o que ainda está dentro das últimas 24 h (e um teto de entradas, para o registro não crescer sem fim).
 * @param {unknown} lista @param {number} agoraMs @param {number} [max]
 * @returns {EntradaDia[]}
 */
export function podarDia(lista, agoraMs, max = 400) {
  if (!Array.isArray(lista)) return [];
  return lista.filter((e) => e && typeof e.a === "string" && typeof e.b === "string" && Number.isFinite(e.t) && agoraMs - e.t < DIA_MS && e.t <= agoraMs + HORA_MS).slice(-max);
}

/** @param {EntradaDia[]} lista @param {string} a @param {string} b */
const daDupla = (lista, a, b) => lista.filter((e) => (e.a === a && e.b === b) || (e.a === b && e.b === a));

/** Caudas que a pessoa colocou em apostas nas últimas 24 h. @param {EntradaDia[]} lista @param {string} id @param {number} agoraMs */
export const somaJogadorDia = (lista, id, agoraMs) => podarDia(lista, agoraMs).filter((e) => e.a === id || e.b === id).reduce((s, e) => s + (e.v || 0), 0);

/** Caudas colocadas pela dupla nas últimas 24 h. @param {EntradaDia[]} lista @param {string} a @param {string} b @param {number} agoraMs */
export const somaDuplaDia = (lista, a, b, agoraMs) => daDupla(podarDia(lista, agoraMs), a, b).reduce((s, e) => s + (e.v || 0), 0);

/** Quantas apostas (de qualquer tipo) a dupla fez nas últimas 24 h. @param {EntradaDia[]} lista @param {string} a @param {string} b @param {number} agoraMs */
export const contagemDuplaDia = (lista, a, b, agoraMs) => daDupla(podarDia(lista, agoraMs), a, b).length;

/**
 * Fluxo líquido das últimas 24 h entre a dupla, do ponto de vista de `a`: positivo = `a` ganhou Caudas de `b` (já decididas).
 * @param {EntradaDia[]} lista @param {string} a @param {string} b @param {number} agoraMs
 */
export const fluxoLiquidoDia = (lista, a, b, agoraMs) => daDupla(podarDia(lista, agoraMs), a, b).reduce((s, e) => s + (e.w === a ? e.v || 0 : e.w === b ? -(e.v || 0) : 0), 0);

/**
 * Uma aposta nova de `v` Caudas (cada um) entre `a` e `b` cabe nos limites do dia? Cada limite 0 = desligado. O fluxo líquido conta o PIOR caso:
 * se a aposta mudar de mãos, o saldo entre a dupla não pode passar do limite.
 * @param {EntradaDia[]} lista
 * @param {string} a @param {string} b @param {number} v
 * @param {{ tetoJogador: number, tetoDupla: number, fluxoDupla: number, maxDiaDupla: number }} lim
 * @param {number} agoraMs
 * @returns {"jogador" | "dupla" | "fluxo" | "quantidade" | undefined}
 */
export function erroLimiteDia(lista, a, b, v, lim, agoraMs) {
  if (lim.maxDiaDupla > 0 && contagemDuplaDia(lista, a, b, agoraMs) >= lim.maxDiaDupla) return "quantidade";
  if (v > 0) {
    if (lim.tetoJogador > 0 && (somaJogadorDia(lista, a, agoraMs) + v > lim.tetoJogador || somaJogadorDia(lista, b, agoraMs) + v > lim.tetoJogador)) return "jogador";
    if (lim.tetoDupla > 0 && somaDuplaDia(lista, a, b, agoraMs) + v > lim.tetoDupla) return "dupla";
    if (lim.fluxoDupla > 0 && Math.abs(fluxoLiquidoDia(lista, a, b, agoraMs)) + v > lim.fluxoDupla) return "fluxo";
  }
  return undefined;
}

/**
 * Anota uma aposta travada no livro do dia (devolve a lista nova, já podada).
 * @param {EntradaDia[]} lista @param {EntradaDia} e @param {number} agoraMs
 */
export const anotarNoDia = (lista, e, agoraMs) => podarDia([...podarDia(lista, agoraMs), e], agoraMs);

/** Marca quem venceu a aposta `id` no livro do dia ("" = devolvida). @param {EntradaDia[]} lista @param {string} id @param {string} vencedorId */
export const marcarVencedorDia = (lista, id, vencedorId) => lista.map((e) => (e.i === id ? { ...e, w: vencedorId } : e));

/**
 * Quantas vezes a pessoa já usou a janela de reconexão nas últimas 24 h (para ninguém "cair" de propósito toda vez que está perdendo).
 * @param {unknown} lista  ms de cada uso @param {number} agoraMs
 */
export function quedasUsadas(lista, agoraMs) {
  return Array.isArray(lista) ? lista.filter((t) => Number.isFinite(t) && agoraMs - t < DIA_MS && t <= agoraMs).length : 0;
}

/**
 * O que fazer com uma aposta cujo jogador saiu no meio da luta, depois da janela de reconexão.
 * "devolver" = ele voltou dentro da janela (e ainda tem direito); "pagar" = a janela acabou ou ele não pode mais usar; "esperar" = ainda dentro.
 * @param {Queda} q @param {number} agoraMs @param {boolean} voltou @param {boolean} podeUsar
 * @returns {"esperar" | "devolver" | "pagar"}
 */
export function resolverQueda(q, agoraMs, voltou, podeUsar) {
  if (voltou && podeUsar && agoraMs <= q.ate) return "devolver";
  if (voltou && !podeUsar) return "pagar";
  return agoraMs > q.ate ? "pagar" : "esperar";
}

// ---------------------------------------------------------------- vigia: aposta travada sem duelo
export const WATCHDOG_MS = 120_000;

/**
 * Aposta travada que ficou sem duelo vivo por mais de 2 minutos (o duelo deu erro antes de começar ou terminou sem avisar): deve ser devolvida.
 * @param {Aposta} a @param {number} agoraMs @param {boolean} dueloVivo
 */
export function travadaSemDuelo(a, agoraMs, dueloVivo) {
  if (a.estado !== "travada" || a.queda) return false;
  if (a.duelo > 0 && dueloVivo) return false;
  return agoraMs - a.criada > WATCHDOG_MS;
}

// ---------------------------------------------------------------- marca no item

/** Item não empilhável aceita propriedade dinâmica (a API só deixa nesse caso). @param {number} maxAmount */
export const itemMarcavel = (maxAmount) => maxAmount === 1;

/** Marca de uma perna (única por aposta e lado). @param {string} apostaId @param {Lado} lado */
export const marcaDe = (apostaId, lado) => `${apostaId}:${lado}`;

// ---------------------------------------------------------------- pote

/**
 * Pote de uma aposta de Caudas: cada um põe `caudas`. A taxa (só aqui, e arredondada PARA BAIXO, a favor dos jogadores) sai do pote do vencedor.
 * @param {number} caudas  por jogador
 * @param {number} taxaPct  0 a TAXA_TETO_PCT
 * @returns {{ pote: number, taxa: number, premio: number }}
 */
export function calcularPote(caudas, taxaPct) {
  const n = Math.max(0, inteiro(caudas));
  const pct = Math.min(TAXA_TETO_PCT, Math.max(0, Number.isFinite(taxaPct) ? taxaPct : 0));
  const pote = n * 2;
  const taxa = Math.min(n, Math.floor((pote * pct) / 100));
  return { pote, taxa, premio: pote - taxa };
}

// ---------------------------------------------------------------- a máquina de estados

/**
 * Cria a aposta já acordada pelos dois. Nada foi tirado de ninguém ainda.
 * @param {{ id: string, tipo: TipoAposta, agoraMs: number, taxaPct: number, a: { id: string, nome: string, g: Garantia }, b: { id: string, nome: string, g: Garantia } }} d
 * @returns {Aposta}
 */
export function novaAposta(d) {
  const perna = (/** @type {{ id: string, nome: string, g: Garantia }} */ x) => ({ id: x.id, nome: x.nome, g: x.g, st: /** @type {EstadoPerna} */ ("pendente"), dest: /** @type {Lado | ""} */ (""), valor: 0, nota: "" });
  return { v: 1, id: d.id, tipo: d.tipo, estado: "acordada", criada: d.agoraMs, duelo: 0, taxaPct: d.tipo === "caudas" ? Math.min(TAXA_TETO_PCT, Math.max(0, d.taxaPct)) : 0, vencedor: "", motivo: "", p: { a: perna(d.a), b: perna(d.b) } };
}

/** Transições permitidas de cada perna. */
const PERNA_PODE = /** @type {Record<EstadoPerna, EstadoPerna[]>} */ ({
  pendente: ["retirando", "anulada"],
  retirando: ["retida", "pendente", "ambigua"],
  retida: ["liquidando"],
  liquidando: ["liquidada", "retida", "ambigua"],
  liquidada: [],
  anulada: [],
  ambigua: ["retida", "liquidada", "pendente", "anulada"], // só a staff ou a reconciliação mexem aqui
});

/**
 * Muda o estado de uma perna se a transição for permitida. Idempotente: pedir o estado em que ela já está não é erro e não muda nada.
 * @param {Aposta} a @param {Lado} lado @param {EstadoPerna} para
 * @returns {boolean} se a perna ficou em `para`
 */
export function moverPerna(a, lado, para) {
  const perna = a.p[lado];
  if (perna.st === para) return true;
  if (!PERNA_PODE[perna.st].includes(para)) return false;
  perna.st = para;
  return true;
}

/**
 * Começa a travar: grava a INTENÇÃO antes de tirar qualquer coisa de alguém.
 * @param {Aposta} a @returns {boolean}
 */
export function comecarTravamento(a) {
  if (a.estado === "travando") return true;
  if (a.estado !== "acordada") return false;
  a.estado = "travando";
  return true;
}

/**
 * As duas garantias estão retidas: a aposta vale.
 * @param {Aposta} a @param {number} [duelo]
 * @returns {boolean}
 */
export function concluirTravamento(a, duelo = 0) {
  if (a.estado === "travada") return true;
  if (a.estado !== "travando" || a.p.a.st !== "retida" || a.p.b.st !== "retida") return false;
  a.estado = "travada";
  if (duelo) a.duelo = duelo;
  return true;
}

/**
 * Decide o vencedor. Só vale numa aposta TRAVADA (as duas garantias retidas); decidir de novo é ignorado (idempotente).
 * Define o destino de cada garantia: a do vencedor volta para ele e a do perdedor vai para ele; nas Caudas, a taxa sai do que o perdedor paga.
 * @param {Aposta} a @param {Lado} vencedor @param {string} [motivo]
 * @returns {boolean}
 */
export function decidirVencedor(a, vencedor, motivo = "") {
  if (a.estado === "decidida" && a.vencedor === vencedor) return true;
  if (a.estado !== "travada") return false;
  const perdedor = vencedor === "a" ? "b" : "a";
  const n = a.p[vencedor].g.caudas ?? 0;
  const { taxa } = a.tipo === "caudas" ? calcularPote(n, a.taxaPct) : { taxa: 0 };
  a.p[vencedor].dest = vencedor;
  a.p[perdedor].dest = vencedor;
  a.p[vencedor].valor = a.tipo === "caudas" ? n : 0;
  a.p[perdedor].valor = a.tipo === "caudas" ? Math.max(0, (a.p[perdedor].g.caudas ?? 0) - taxa) : 0;
  a.vencedor = vencedor;
  a.motivo = motivo;
  a.estado = "decidida";
  return true;
}

/**
 * Desfaz a aposta: cada garantia volta para quem a pôs (empate, erro, duelo cancelado, queda do servidor...). Vale em qualquer estado
 * antes do pagamento; pernas que nunca saíram do dono ficam "anuladas" (não há nada a devolver).
 * @param {Aposta} a @param {string} [motivo]
 * @returns {boolean}
 */
export function decidirReembolso(a, motivo = "") {
  if (a.estado === "decidida" && a.vencedor === "") return true;
  if (!["acordada", "travando", "travada"].includes(a.estado)) return false;
  for (const lado of /** @type {Lado[]} */ (["a", "b"])) {
    const perna = a.p[lado];
    perna.dest = lado;
    perna.valor = a.tipo === "caudas" ? (perna.g.caudas ?? 0) : 0;
    if (perna.st === "pendente") perna.st = "anulada";
  }
  a.vencedor = "";
  a.motivo = motivo;
  a.estado = "decidida";
  return true;
}

/**
 * Cancela uma aposta que ainda não tirou nada de ninguém (os dois desistiram antes de travar).
 * @param {Aposta} a @returns {boolean}
 */
export function cancelarAntesDeTravar(a) {
  if (a.estado === "cancelada") return true;
  if (a.estado !== "acordada" || a.p.a.st !== "pendente" || a.p.b.st !== "pendente") return false;
  a.estado = "cancelada";
  a.p.a.st = a.p.b.st = "anulada";
  return true;
}

/**
 * Pernas com garantia retida e destino definido: é o que falta entregar.
 * @param {Aposta} a
 * @returns {Lado[]}
 */
export function pernasAEntregar(a) {
  if (a.estado !== "decidida") return [];
  return /** @type {Lado[]} */ (["a", "b"]).filter((l) => a.p[l].st === "retida" && a.p[l].dest !== "");
}

/**
 * Fecha a aposta quando não resta nada a entregar. Se alguma perna ficou "ambigua", a aposta continua aberta para a staff.
 * @param {Aposta} a
 * @returns {boolean} se fechou
 */
export function fecharSeConcluida(a) {
  if (a.estado !== "decidida") return FINAIS.includes(/** @type {any} */ (a.estado));
  const aberta = /** @type {Lado[]} */ (["a", "b"]).some((l) => !["liquidada", "anulada"].includes(a.p[l].st));
  if (aberta) return false;
  a.estado = a.vencedor ? "paga" : "devolvida";
  return true;
}

/** @param {Aposta} a */
export const emAberto = (a) => !FINAIS.includes(/** @type {any} */ (a.estado));

/**
 * Depois de uma queda: o que se SABE (rastro verificável) decide o estado da perna. `fato` vem do jogo.
 * Item: a estrutura da garantia existe? Pet: o pet continua com o dono original / já está com o destino?
 * Caudas não deixam rastro: "retirando" e "liquidando" viram "ambigua".
 *
 * Item em "liquidando": a estrutura sumiu = já foi entregue. Se a estrutura AINDA existe, o item pode ter chegado ao destino antes da queda
 * (entregar move o item e só depois apaga a estrutura) e entregar de novo DUPLICARIA. Por isso nunca se volta para "retida" no escuro:
 *   • `marcaNoDestino` true  = a marca da aposta está no inventário do destino: já foi entregue (liquidada; a estrutura sobrando é apagada);
 *   • `marcaNoDestino` false = o destino foi conferido e não tem a marca: pode entregar de novo (retida);
 *   • `adiar` = o item tem marca mas o destino está offline: não dá para conferir ainda, a perna espera;
 *   • sem marca (item empilhável, ou a marca não sobrevive ao armazém) = "ambigua": a staff confere o inventário.
 * @param {Perna} perna
 * @param {TipoAposta} tipo
 * @param {{ estruturaExiste?: boolean, petComDono?: boolean, petComDestino?: boolean, marcaNoDestino?: boolean, adiar?: boolean }} fato
 * @returns {EstadoPerna} o estado em que a perna deve ficar (o mesmo, se não havia dúvida)
 */
export function reconciliarPerna(perna, tipo, fato) {
  if (perna.st === "retirando") {
    if (tipo === "item") return fato.estruturaExiste ? "retida" : "pendente";
    if (tipo === "pet") return fato.petComDono ? "pendente" : "retida";
    return "ambigua";
  }
  if (perna.st === "liquidando") {
    if (tipo === "item") {
      if (!fato.estruturaExiste) return "liquidada";
      if (fato.adiar) return "liquidando";
      if (fato.marcaNoDestino === true) return "liquidada";
      if (fato.marcaNoDestino === false) return "retida";
      return "ambigua";
    }
    if (tipo === "pet") return fato.petComDestino ? "liquidada" : "retida";
    return "ambigua";
  }
  return perna.st;
}

/**
 * Depois de reconciliar as pernas de uma aposta que perdeu o duelo (o servidor caiu): desfaz tudo.
 * @param {Aposta} a
 * @returns {boolean}
 */
export function recuperarOrfa(a) {
  if (FINAIS.includes(/** @type {any} */ (a.estado)) || a.estado === "decidida") return false;
  return decidirReembolso(a, "servidor reiniciou durante a aposta");
}

// ---------------------------------------------------------------- textos neutros (sem § nem Minecraft)

/**
 * Descrição curta da garantia.
 * @param {TipoAposta} tipo @param {Garantia} g
 */
export function descreverGarantia(tipo, g) {
  if (tipo === "caudas") return `${g.caudas ?? 0} Caudas`;
  if (tipo === "item") return g.item ? `${g.item.q}× ${g.item.r}` : "item";
  return g.pet ? `${g.pet.nome} (nível ${g.pet.nivel})` : "pet";
}

/**
 * Resumo de um item para o adversário avaliar: nome, quantidade, encantamentos e dano de durabilidade.
 * @param {{ t: string, q: number, n: string, enc: { id: string, nivel: number }[], lore: string[], dano: number, pot?: string }} i
 */
export function resumirItem(i) {
  const nome = i.n || i.t.replace(/^minecraft:/, "").replace(/_/g, " ");
  const enc = i.enc.map((e) => `${e.id.replace(/^minecraft:/, "").replace(/_/g, " ")} ${e.nivel}`).join(", ");
  const partes = [nome];
  if (i.pot) partes.push(`(poção ${i.pot.replace(/minecraft:/g, "").replace(/_/g, " ")})`);
  if (enc) partes.push(`[${enc}]`);
  if (i.dano > 0) partes.push(`(desgaste ${i.dano})`);
  if (i.lore.length) partes.push("(com descrição)");
  return partes.join(" ");
}

/**
 * Assinatura estável do item (para conferir que o item travado é o mesmo que foi oferecido). Inclui o efeito e o tipo de entrega da poção
 * (`pot`): sem isso, "uma poção" de cura e uma de veneno teriam a mesma assinatura.
 * @param {{ t: string, q: number, n: string, enc: { id: string, nivel: number }[], lore: string[], dano: number, pot?: string }} i
 */
export function assinarItem(i) {
  const enc = [...i.enc].sort((x, y) => (x.id < y.id ? -1 : 1)).map((e) => `${e.id}:${e.nivel}`).join(",");
  return [i.t, i.q, i.n, enc, i.lore.join("\u0001"), i.dano, i.pot ?? ""].join("|");
}

/** Nome da estrutura (sem o prefixo do armazém) de uma garantia. @param {string} apostaId @param {Lado} lado */
export const idEstrutura = (apostaId, lado) => `ap_${apostaId}_${lado}`;

/** Registro compacto para o histórico da staff. @param {Aposta} a */
export function resumoParaHistorico(a) {
  return {
    id: a.id, t: a.criada, tipo: a.tipo, estado: a.estado, v: a.vencedor,
    a: `${a.p.a.nome}: ${descreverGarantia(a.tipo, a.p.a.g)}`, b: `${a.p.b.nome}: ${descreverGarantia(a.tipo, a.p.b.g)}`, m: a.motivo,
  };
}
