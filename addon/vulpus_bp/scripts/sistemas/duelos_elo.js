// @ts-check
// Duelos rankeados: as contas puras (ELO, divisões, pareamento e freio de farm). Nada aqui toca o jogo, então dá para testar sozinho.

export const ELO_INICIAL = 1000;
export const ELO_MIN = 100;
/** Quantas partidas rankeadas valem K alto (o ELO sobe e desce mais rápido enquanto a pessoa "se acha"). */
export const PARTIDAS_NOVATO = 10;
export const K_NOVATO = 40;
export const K_NORMAL = 24;
/** Contra a mesma pessoa, a partir da N-ésima rankeada na janela, o ELO não muda mais (evita combinar vitória). */
export const MAX_MESMA_DUPLA = 3;
export const JANELA_DUPLA_MS = 60 * 60 * 1000;

/** Divisões do ELO (do menor para o maior). `min` é o ELO mínimo da divisão. */
export const DIVISOES = Object.freeze([
  { id: "filhote", nome: "Filhote", cor: "§7", min: 0 },
  { id: "bronze", nome: "Bronze", cor: "§6", min: 1000 },
  { id: "prata", nome: "Prata", cor: "§f", min: 1200 },
  { id: "ouro", nome: "Ouro", cor: "§e", min: 1400 },
  { id: "platina", nome: "Platina", cor: "§b", min: 1600 },
  { id: "diamante", nome: "Diamante", cor: "§3", min: 1800 },
  { id: "nove_caudas", nome: "Nove Caudas", cor: "§c", min: 2000 },
]);

/** @param {number} elo */
export function divisaoDe(elo) {
  let atual = DIVISOES[0];
  for (const d of DIVISOES) if (elo >= d.min) atual = d;
  return atual;
}

/** Probabilidade esperada de A vencer B. @param {number} ra @param {number} rb */
export function esperado(ra, rb) {
  return 1 / (1 + 10 ** ((rb - ra) / 400));
}

/**
 * Variação de ELO de A. `resultado`: 1 venceu, 0.5 empatou, 0 perdeu. Vencer sempre dá pelo menos +1 e perder tira pelo menos 1.
 * @param {number} ra @param {number} rb @param {number} resultado @param {number} partidasRankeadas partidas de A
 */
export function variacao(ra, rb, resultado, partidasRankeadas) {
  const k = partidasRankeadas < PARTIDAS_NOVATO ? K_NOVATO : K_NORMAL;
  let d = Math.round(k * (resultado - esperado(ra, rb)));
  if (resultado === 1 && d < 1) d = 1;
  if (resultado === 0 && d > -1) d = -1;
  return d;
}

/**
 * Aplica o resultado de um duelo rankeado e devolve os dois novos ELOs e as variações.
 * `congelado` (treino contra a mesma pessoa demais) deixa tudo como está.
 * @param {{ elo: number, j: number }} a @param {{ elo: number, j: number }} b @param {1 | 0.5 | 0} resA resultado de A (B é o oposto)
 * @param {boolean} [congelado]
 */
export function resolver(a, b, resA, congelado = false) {
  if (congelado) return { a: a.elo, b: b.elo, da: 0, db: 0, congelado: true };
  const da = variacao(a.elo, b.elo, resA, a.j);
  const db = variacao(b.elo, a.elo, /** @type {1 | 0.5 | 0} */ (1 - resA), b.j);
  const na = Math.max(ELO_MIN, a.elo + da);
  const nb = Math.max(ELO_MIN, b.elo + db);
  return { a: na, b: nb, da: na - a.elo, db: nb - b.elo, congelado: false };
}

/** @param {string} a @param {string} b */
export const chaveDupla = (a, b) => (a < b ? `${a}|${b}` : `${b}|${a}`);

/**
 * Esta dupla já jogou rankeado vezes demais na janela? (`historico`: chave da dupla → instantes em ms)
 * @param {Map<string, number[]>} historico @param {string} a @param {string} b @param {number} agora
 */
export function duplaCongelada(historico, a, b, agora) {
  const k = chaveDupla(a, b);
  const recentes = (historico.get(k) ?? []).filter((t) => agora - t < JANELA_DUPLA_MS);
  if (recentes.length === 0) historico.delete(k);
  else historico.set(k, recentes);
  return recentes.length >= MAX_MESMA_DUPLA;
}

/** @param {Map<string, number[]>} historico @param {string} a @param {string} b @param {number} agora */
export function anotarDupla(historico, a, b, agora) {
  const k = chaveDupla(a, b);
  const l = (historico.get(k) ?? []).filter((t) => agora - t < JANELA_DUPLA_MS);
  l.push(agora);
  historico.set(k, l);
}

/** Janela de ELO aceita no pareamento: começa em 100 e cresce 50 a cada 10 s de espera (sem teto depois de 90 s). @param {number} esperaSeg */
export function janela(esperaSeg) {
  return esperaSeg >= 90 ? Infinity : 100 + Math.floor(esperaSeg / 10) * 50;
}

/**
 * Forma os pares da fila (mesma chave de modo+kit). Rankeado: o mais antigo escolhe o oponente de ELO mais próximo dentro da janela
 * dele E da janela do outro. Casual: ordem de chegada. Nunca devolve a mesma pessoa duas vezes.
 * @param {{ id: string, elo: number, espera: number }[]} fila  `espera` em segundos, na ordem de chegada
 * @param {boolean} rankeado
 * @returns {[string, string][]}
 */
export function parear(fila, rankeado) {
  /** @type {[string, string][]} */
  const pares = [];
  const usados = new Set();
  for (const a of fila) {
    if (usados.has(a.id)) continue;
    /** @type {typeof fila[number] | undefined} */
    let melhor;
    for (const b of fila) {
      if (b.id === a.id || usados.has(b.id)) continue;
      if (rankeado) {
        const dif = Math.abs(a.elo - b.elo);
        if (dif > janela(a.espera) || dif > janela(b.espera)) continue;
        if (!melhor || dif < Math.abs(a.elo - melhor.elo)) melhor = b;
      } else {
        melhor = b;
        break;
      }
    }
    if (melhor) {
      usados.add(a.id);
      usados.add(melhor.id);
      pares.push([a.id, melhor.id]);
    }
  }
  return pares;
}

/**
 * Atualiza a lista do ranking (top N) com a pessoa. Só entra quem tem partidas rankeadas suficientes.
 * @param {{ id: string, n: string, e: number }[]} top @param {{ id: string, n: string, e: number }} reg @param {number} max
 */
export function atualizarTop(top, reg, max = 15) {
  const resto = top.filter((t) => t.id !== reg.id);
  resto.push({ id: reg.id, n: reg.n, e: reg.e });
  resto.sort((x, y) => y.e - x.e || x.n.localeCompare(y.n));
  return resto.slice(0, max);
}
