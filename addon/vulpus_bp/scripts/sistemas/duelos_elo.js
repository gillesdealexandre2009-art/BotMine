// @ts-check
// Duelos rankeados: as contas puras (ELO, divisões, colocação, temporada, pareamento, sorteio do kit e freio de farm).
// Nada aqui toca o jogo, então dá para testar sozinho (tests/test_addon_duelos.py roda este arquivo em Node).
//
// Decisões (pesquisa em servidores de duelo e no ranqueado do JJS, nov/2026):
//  * UMA fila rankeada para todos: com 10 a 15 pessoas online, separar a fila por kit deixa todo mundo esperando. O kit de cada partida
//    é sorteado entre os que NENHUM dos dois vetou (cada um pode vetar um kit), então ninguém cai no kit que odeia.
//  * Colocação: as 5 primeiras partidas da temporada valem mais (K alto) e a divisão só aparece depois delas.
//  * K que diminui: muda rápido no começo, devagar depois e mais devagar ainda no topo (estabilidade do ranking).
//  * Janela de ELO do pareamento começa estreita e cresce com a espera (poucos jogadores: em 90 s qualquer um serve).
//  * Abandonar (sair do jogo ou desistir) é derrota e ainda tira um pouco a mais.

export const ELO_INICIAL = 1000;
export const ELO_MIN = 100;
export const PARTIDAS_COLOCACAO = 5;
export const PENALIDADE_ABANDONO = 10;
/** Contra a mesma pessoa, a partir da N-ésima rankeada na janela, o ELO não muda mais (evita combinar vitória). */
export const MAX_MESMA_DUPLA = 3;
export const JANELA_DUPLA_MS = 60 * 60 * 1000;

/** Divisões (do menor para o maior). Cada uma tem 3 subdivisões de 67 pontos (III, II, I), menos a última. */
export const DIVISOES = Object.freeze([
  { id: "filhote", nome: "Filhote", cor: "§7", min: 0, sub: false },
  { id: "bronze", nome: "Bronze", cor: "§6", min: 1000, sub: true },
  { id: "prata", nome: "Prata", cor: "§f", min: 1200, sub: true },
  { id: "ouro", nome: "Ouro", cor: "§e", min: 1400, sub: true },
  { id: "platina", nome: "Platina", cor: "§b", min: 1600, sub: true },
  { id: "diamante", nome: "Diamante", cor: "§3", min: 1800, sub: true },
  { id: "nove_caudas", nome: "Nove Caudas", cor: "§c", min: 2000, sub: false },
]);
const ROMANOS = ["III", "II", "I"];

/** @param {number} elo */
export function divisaoDe(elo) {
  let atual = DIVISOES[0];
  for (const d of DIVISOES) if (elo >= d.min) atual = d;
  return atual;
}

/**
 * Nome completo com subdivisão ("Ouro II") e cor. Em colocação, mostra o progresso em vez da divisão.
 * @param {number} elo @param {number} [jogosTemporada] partidas rankeadas na temporada (undefined = não considerar colocação)
 */
export function rotuloDivisao(elo, jogosTemporada) {
  if (jogosTemporada !== undefined && jogosTemporada < PARTIDAS_COLOCACAO) return { cor: "§d", texto: `Colocação ${jogosTemporada}/${PARTIDAS_COLOCACAO}`, id: "colocacao" };
  const d = divisaoDe(elo);
  if (!d.sub) return { cor: d.cor, texto: d.nome, id: d.id };
  const prox = DIVISOES[DIVISOES.indexOf(d) + 1];
  const faixa = (prox ? prox.min : d.min + 200) - d.min;
  const i = Math.min(2, Math.floor(((elo - d.min) / faixa) * 3));
  return { cor: d.cor, texto: `${d.nome} ${ROMANOS[i]}`, id: d.id };
}

/** Probabilidade esperada de A vencer B. @param {number} ra @param {number} rb */
export function esperado(ra, rb) {
  return 1 / (1 + 10 ** ((rb - ra) / 400));
}

/** K de quem joga: alto na colocação, médio no começo, baixo no topo. @param {number} elo @param {number} jogosTemporada @param {number} jogosTotal */
export function fatorK(elo, jogosTemporada, jogosTotal) {
  if (jogosTemporada < PARTIDAS_COLOCACAO) return 48;
  if (jogosTotal < 20) return 32;
  if (elo >= 1800) return 16;
  return 24;
}

/**
 * Variação de ELO de A. `resultado`: 1 venceu, 0.5 empatou, 0 perdeu. Vencer sempre dá pelo menos +1 e perder tira pelo menos 1.
 * @param {number} ra @param {number} rb @param {number} resultado @param {number} k
 */
export function variacao(ra, rb, resultado, k) {
  let d = Math.round(k * (resultado - esperado(ra, rb)));
  if (resultado === 1 && d < 1) d = 1;
  if (resultado === 0 && d > -1) d = -1;
  return d;
}

/**
 * @typedef {{ elo: number, jt: number, j: number }} Lado  elo, jogos rankeados na temporada (jt) e no total (j)
 */
/**
 * Aplica o resultado de um duelo rankeado. `congelado` (treino contra a mesma pessoa demais) deixa tudo como está.
 * `abandonou`: "a" ou "b" — quem abandonou perde PENALIDADE_ABANDONO a mais.
 * @param {Lado} a @param {Lado} b @param {1 | 0.5 | 0} resA resultado de A (B é o oposto)
 * @param {{ congelado?: boolean, abandonou?: "a" | "b" }} [op]
 */
export function resolver(a, b, resA, op = {}) {
  if (op.congelado) return { a: a.elo, b: b.elo, da: 0, db: 0, congelado: true };
  let da = variacao(a.elo, b.elo, resA, fatorK(a.elo, a.jt, a.j));
  let db = variacao(b.elo, a.elo, /** @type {1 | 0.5 | 0} */ (1 - resA), fatorK(b.elo, b.jt, b.j));
  if (op.abandonou === "a") da -= PENALIDADE_ABANDONO;
  if (op.abandonou === "b") db -= PENALIDADE_ABANDONO;
  const na = Math.max(ELO_MIN, a.elo + da);
  const nb = Math.max(ELO_MIN, b.elo + db);
  return { a: na, b: nb, da: na - a.elo, db: nb - b.elo, congelado: false };
}

/** Nova temporada: o ELO volta metade do caminho até o inicial (quem estava no topo continua na frente). @param {number} elo */
export function eloNovaTemporada(elo) {
  return Math.max(ELO_MIN, Math.round(ELO_INICIAL + (elo - ELO_INICIAL) / 2));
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

/** Janela de ELO aceita no pareamento: começa em 150 e cresce 75 a cada 10 s de espera (sem teto depois de 60 s). @param {number} esperaSeg */
export function janela(esperaSeg) {
  return esperaSeg >= 60 ? Infinity : 150 + Math.floor(esperaSeg / 10) * 75;
}

/**
 * Forma os pares da fila. Rankeado: o mais antigo escolhe o oponente de ELO mais próximo dentro da janela dele E da do outro (e que ele
 * não tenha enfrentado demais na última hora, se houver outra opção). Casual: ordem de chegada. Ninguém aparece duas vezes.
 * @param {{ id: string, elo: number, espera: number }[]} fila  `espera` em segundos, na ordem de chegada
 * @param {boolean} rankeado
 * @param {(a: string, b: string) => boolean} [evitar]  duplas a evitar (se houver alternativa)
 * @returns {[string, string][]}
 */
export function parear(fila, rankeado, evitar = () => false) {
  /** @type {[string, string][]} */
  const pares = [];
  const usados = new Set();
  for (const a of fila) {
    if (usados.has(a.id)) continue;
    /** @type {typeof fila[number] | undefined} */
    let melhor;
    let melhorEvitado = true;
    for (const b of fila) {
      if (b.id === a.id || usados.has(b.id)) continue;
      if (!rankeado) {
        melhor = b;
        break;
      }
      const dif = Math.abs(a.elo - b.elo);
      if (dif > janela(a.espera) || dif > janela(b.espera)) continue;
      const ev = evitar(a.id, b.id);
      if (!melhor || (melhorEvitado && !ev) || (ev === melhorEvitado && dif < Math.abs(a.elo - melhor.elo))) {
        melhor = b;
        melhorEvitado = ev;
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
 * Kit da partida rankeada: sorteado entre os que nenhum dos dois vetou, evitando repetir o último kit da dupla quando há outra opção.
 * @param {string[]} kits ids dos kits do rankeado @param {string} vetoA @param {string} vetoB @param {() => number} rng @param {string} [ultimo]
 */
export function sortearKit(kits, vetoA, vetoB, rng, ultimo = "") {
  let pool = kits.filter((k) => k !== vetoA && k !== vetoB);
  if (pool.length === 0) pool = kits.slice();
  if (pool.length > 1 && ultimo) pool = pool.filter((k) => k !== ultimo);
  return pool[Math.floor(rng() * pool.length) % pool.length];
}

/**
 * Kit da partida casual: igual para os dois se escolheram o mesmo; "qualquer" aceita o do outro; senão sorteia entre as duas escolhas.
 * @param {string} ka @param {string} kb @param {string[]} kits @param {() => number} rng
 */
export function kitCasual(ka, kb, kits, rng) {
  if (ka === kb) return ka === "qualquer" ? kits[Math.floor(rng() * kits.length) % kits.length] : ka;
  if (ka === "qualquer") return kb;
  if (kb === "qualquer") return ka;
  return rng() < 0.5 ? ka : kb;
}

/**
 * Atualiza a lista do ranking (top N) com a pessoa.
 * @param {{ id: string, n: string, e: number }[]} top @param {{ id: string, n: string, e: number }} reg @param {number} max
 */
export function atualizarTop(top, reg, max = 15) {
  const resto = top.filter((t) => t.id !== reg.id);
  resto.push({ id: reg.id, n: reg.n, e: reg.e });
  resto.sort((x, y) => y.e - x.e || x.n.localeCompare(y.n));
  return resto.slice(0, max);
}

/** "1:05" @param {number} seg */
export function relogio(seg) {
  const s = Math.max(0, Math.floor(seg));
  return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;
}
