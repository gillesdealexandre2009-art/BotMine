// @ts-check
// THE HUNTER: regras puras (sem Minecraft). Grade de salas, sorteio do monstro, contagem, tempestade, velocidade e vitória.
// Nada aqui toca o jogo: tests/test_addon_hunter.py roda este arquivo no Node.

/** @typedef {"solo" | "multi"} Modo */
/** @typedef {{ id: string, nome: string, modo: Modo, vaga: number, min: number, max: number }} Sala */
/** @typedef {{ x: number, y: number, z: number }} Ponto */

/** As 5 salas: 2 SOLO e 3 CAÇADA. A vaga é o lugar da arena na dimensão (ver centroDaVaga). */
export const SALAS = Object.freeze(
  /** @type {readonly Sala[]} */ ([
    { id: "solo1", nome: "Solo I", modo: "solo", vaga: 0, min: 1, max: 1 },
    { id: "solo2", nome: "Solo II", modo: "solo", vaga: 1, min: 1, max: 1 },
    { id: "caca1", nome: "Caçada I", modo: "multi", vaga: 2, min: 3, max: 5 },
    { id: "caca2", nome: "Caçada II", modo: "multi", vaga: 3, min: 3, max: 5 },
    { id: "caca3", nome: "Caçada III", modo: "multi", vaga: 4, min: 3, max: 5 },
  ]),
);

/** Distância entre os centros das arenas (cada floresta tem 81x81 mais o cenário). */
export const PASSO = 192;
/** y do chão de toda a dimensão. */
export const CHAO = 100;
/** Meia largura jogável da floresta. */
export const METADE = 40;
/** O lobby fica na origem; as arenas começam longe dele, em x. */
export const LOBBY = Object.freeze({ x: 0, y: CHAO, z: 0 });
/** @param {number} vaga @returns {Ponto} */
export const centroDaVaga = (vaga) => ({ x: 1000 + vaga * PASSO, y: CHAO, z: 0 });

/** Quantas lanternas são precisas: 3 no solo; na caçada, 4 (3 se só houver 2 presas). @param {Modo} modo @param {number} presas */
export const lanternasNecessarias = (modo, presas) => (modo === "solo" ? 3 : presas <= 2 ? 3 : 4);

// ------------------------------------------------------------------------------------------------ tempo e fases
/** Duração da partida (segundos) e quando a tempestade começa. */
export const DURACAO = Object.freeze({ solo: 420, multi: 480 });
export const TEMPESTADE_EM = Object.freeze({ solo: 300, multi: 360 });
/** Segundos em que o monstro fica parado e cego no começo (as presas se espalham). */
export const PREPARO_MONSTRO = 15;

/** @param {Modo} modo @param {number} seg segundos desde o começo da partida @returns {"preparo" | "normal" | "tempestade" | "fim"} */
export function faseDoJogo(modo, seg) {
  if (seg >= DURACAO[modo]) return "fim";
  if (seg >= TEMPESTADE_EM[modo]) return "tempestade";
  if (seg < PREPARO_MONSTRO) return "preparo";
  return "normal";
}

// ------------------------------------------------------------------------------------------------ contagem da sala
export const CONTAGEM = Object.freeze({ multi: 20, teto: 45, cheia: 5, solo: 5 });

/**
 * Um passo (1 s) da contagem de uma sala. Devolve o estado novo.
 *  - solo: 5 s e começa;
 *  - multi: espera o mínimo; com o mínimo a contagem é de 20 s e REINICIA a cada entrada, mas nunca passa de 45 s desde o primeiro "pronto";
 *    sala cheia = 5 s; se cair abaixo do mínimo, volta a aguardar.
 * @param {{ modo: Modo, min: number, max: number }} sala
 * @param {{ restante: number, desde: number }} est  restante: segundos que faltam (-1 = aguardando); desde: segundos desde o primeiro pronto
 * @param {number} prontos pessoas na cabine agora
 * @param {number} antes pessoas na cabine no passo anterior
 * @returns {{ restante: number, desde: number, iniciar: boolean }}
 */
export function passoDaContagem(sala, est, prontos, antes) {
  if (prontos < sala.min) return { restante: -1, desde: 0, iniciar: false };
  if (sala.modo === "solo") {
    const restante = est.restante < 0 ? CONTAGEM.solo : est.restante - 1;
    return { restante, desde: est.desde + 1, iniciar: restante <= 0 };
  }
  const desde = est.restante < 0 ? 0 : est.desde + 1;
  let restante = est.restante < 0 ? CONTAGEM.multi : est.restante - 1;
  if (prontos > antes && est.restante >= 0) restante = Math.max(restante, Math.min(CONTAGEM.multi, CONTAGEM.teto - desde)); // entrou alguém: reinicia (com teto)
  if (prontos >= sala.max) restante = Math.min(restante, CONTAGEM.cheia);
  if (desde >= CONTAGEM.teto) restante = Math.min(restante, 1);
  return { restante, desde, iniciar: restante <= 0 };
}

// ------------------------------------------------------------------------------------------------ sorteio e semente
/** Gerador pseudoaleatório pequeno e estável (xorshift32): a mesma semente dá sempre a mesma sequência. @param {number} semente */
export function sorteador(semente) {
  let s = (semente | 0) || 0x9e3779b9;
  return () => {
    s ^= s << 13;
    s ^= s >>> 17;
    s ^= s << 5;
    return (s >>> 0) / 4294967296;
  };
}

/**
 * Quem vira o monstro: sorteio com peso. Quem nunca foi (ou foi há mais partidas) pesa mais; quem pediu ganha um bônus, nunca a garantia.
 * @param {readonly { id: string, desdeUltimo: number, quer: boolean }[]} candidatos desdeUltimo = partidas desde que foi monstro (99 = nunca)
 * @param {() => number} rng
 * @returns {string} id escolhido
 */
export function sortearMonstro(candidatos, rng) {
  if (candidatos.length === 0) throw new Error("sem candidatos");
  const pesos = candidatos.map((c) => 1 + Math.min(10, Math.max(0, c.desdeUltimo)) + (c.quer ? 3 : 0));
  const total = pesos.reduce((a, b) => a + b, 0);
  let alvo = rng() * total;
  for (let i = 0; i < candidatos.length; i++) {
    alvo -= pesos[i];
    if (alvo < 0) return candidatos[i].id;
  }
  return candidatos[candidatos.length - 1].id;
}

/**
 * A pessoa está numa zona de fuga? Mapas com várias saídas dão `pts.fugas` (retângulos x1..x2, z1..z2 no mundo); sem isso vale a regra da floresta
 * (a câmara ao norte do centro: 4 a 11 blocos, até 4 de lado).
 * @param {{ centro: { x: number, z: number }, fugas?: { x1: number, x2: number, z1: number, z2: number }[] }} pts @param {{ x: number, y: number, z: number }} l
 */
export function naZonaDeFuga(pts, l) {
  if (l.y < CHAO - 1) return false;
  if (pts.fugas) return pts.fugas.some((z) => l.x >= z.x1 && l.x <= z.x2 && l.z >= z.z1 && l.z <= z.z2);
  return l.z < pts.centro.z - 4 && Math.abs(l.x - pts.centro.x) <= 4 && l.z > pts.centro.z - 11;
}

/** Escolhe `n` de `de` postes de lanterna (índices), sem repetir, pela semente. @param {number} n @param {number} de @param {() => number} rng */
export function sortearPostes(n, de, rng) {
  const idx = Array.from({ length: de }, (_, i) => i);
  for (let i = de - 1; i > 0; i--) {
    const j = Math.floor(rng() * (i + 1));
    [idx[i], idx[j]] = [idx[j], idx[i]];
  }
  return idx.slice(0, n).sort((a, b) => a - b);
}

// ------------------------------------------------------------------------------------------------ monstro
/** Dificuldades do solo: velocidade-base do monstro (nível 0 a 3), vidas extras e se há sustos de som alto. */
export const DIFICULDADES = Object.freeze({
  suave: { nome: "Suave", base: 0, vidasExtras: 2, susto: false },
  normal: { nome: "Normal", base: 1, vidasExtras: 1, susto: true },
  dificil: { nome: "Difícil", base: 2, vidasExtras: 0, susto: true },
});

/**
 * Nível de velocidade do monstro (0 a 3): sobe com as lanternas já pegas, com as capturas e na tempestade.
 * @param {{ base: number, lanternas: number, capturas: number, fase: string }} e
 */
export function nivelDeVelocidade({ base, lanternas, capturas, fase }) {
  let n = base + Math.floor(lanternas / 2) + Math.min(2, capturas) * 0.5 + (fase === "tempestade" ? 1 : 0);
  n = Math.floor(n);
  return Math.max(0, Math.min(3, n));
}

// ---------------------------------------------------- computadores (os objetivos)
/** Tempo total de um computador, em ticks do laço (o laço anda de 5 em 5). */
export const HACK_TOTAL = 160; // 8 s sozinho
/** Quanto o progresso cai por ciclo quando ninguém está no computador (volta devagar: sair não apaga tudo). */
export const HACK_QUEDA = 1;

/**
 * Quanto um computador avança neste ciclo com `ajudantes` presas em cima dele. Juntar gente acelera, mas com ganho
 * decrescente: 1 pessoa 5, 2 pessoas 8, 3 pessoas 10, 4+ 11. Assim cooperar compensa sem acabar a partida em 2 s.
 * @param {number} ajudantes
 */
export function ganhoDeHack(ajudantes) {
  if (ajudantes <= 0) return 0;
  return [0, 5, 8, 10, 11][Math.min(4, ajudantes)];
}

/**
 * Etapa do painel do computador (o que a gente vê de longe): 0 parado, 1 começou, 2 quase, 3 pronto.
 * @param {number} feito @param {number} total
 */
export function etapaDoPainel(feito, total) {
  const f = total > 0 ? feito / total : 0;
  if (f >= 1) return 3;
  if (f >= 0.6) return 2;
  if (f > 0) return 1;
  return 0;
}

// ---------------------------------------------------- caçada do monstro com IA (modo SOLO)
/** Raios e tempos da caçada, em blocos e segundos. */
export const CACA = Object.freeze({
  faro: 34, // dentro disso o monstro sabe onde a presa está (atravessa parede: é o faro dele)
  perto: 7, // tão perto que não adianta se agachar
  longeDemais: 18, // segundos longe do faro antes de ele se reposicionar
  paradoDemais: 12, // segundos sem sair do lugar (preso na geometria) antes de se reposicionar
  reposMin: 15, // o reposicionamento cai entre 15 e 28 blocos da presa (nunca em cima dela)
  reposMax: 28,
});

/**
 * A presa se escondeu do monstro com IA? Agachada e longe = o faro perde o rastro; correndo ou muito perto, não adianta.
 * @param {{ dist: number, agachada: boolean, correndo: boolean }} e
 */
export function presaEscondida({ dist, agachada, correndo }) {
  if (dist <= CACA.perto || correndo) return false;
  return agachada;
}

/**
 * O que o monstro com IA faz agora. "perseguir" = o vanilla cuida; "procurar" = anda à toa; "reposicionar" = o jogo
 * o leva para perto de novo (a partida não pode virar um passeio sem ninguém atrás).
 * @param {{ dist: number, segLonge: number, segParado: number }} e
 * @returns {"perseguir" | "procurar" | "reposicionar"}
 */
export function planoDoCacador({ dist, segLonge, segParado }) {
  if (segParado >= CACA.paradoDemais && dist > CACA.perto) return "reposicionar";
  if (dist <= CACA.faro) return "perseguir";
  if (segLonge >= CACA.longeDemais) return "reposicionar";
  return "procurar";
}

/**
 * Para onde reposicionar: o candidato mais longe dentro da faixa [reposMin, reposMax] da presa (atrás dela, se der).
 * Sem nenhum na faixa, o mais perto que passe do mínimo; sem isso, nada (não se mexe).
 * @param {Ponto} alvo @param {readonly Ponto[]} candidatos
 * @returns {Ponto | undefined}
 */
export function pontoDeReposicionamento(alvo, candidatos) {
  const com = candidatos.map((q) => ({ q, d: Math.hypot(q.x - alvo.x, q.z - alvo.z) }));
  const naFaixa = com.filter((c) => c.d >= CACA.reposMin && c.d <= CACA.reposMax).sort((a, b) => b.d - a.d);
  if (naFaixa.length) return naFaixa[0].q;
  const acima = com.filter((c) => c.d >= CACA.reposMin).sort((a, b) => a.d - b.d);
  return acima.length ? acima[0].q : undefined;
}

/** Quanto o monstro sente de "pista" de uma presa: a direção geral (8 pontos) e a distância arredondada de 10 em 10. @param {Ponto} de @param {Ponto} para */
export function dicaDeDirecao(de, para) {
  const dx = para.x - de.x, dz = para.z - de.z;
  const ang = (Math.atan2(dx, -dz) * 180) / Math.PI; // 0 = norte (-z), 90 = leste
  const nomes = ["norte", "nordeste", "leste", "sudeste", "sul", "sudoeste", "oeste", "noroeste"];
  const i = Math.round(((ang + 360) % 360) / 45) % 8;
  return { direcao: nomes[i], distancia: Math.round(Math.hypot(dx, dz) / 10) * 10 };
}

// ------------------------------------------------------------------------------------------------ resultado
/**
 * Quem ganhou. `escaparam` e `capturados` contam presas; `tempoAcabou` encerra a partida.
 * @param {{ presas: number, escaparam: number, capturados: number, tempoAcabou: boolean }} e
 * @returns {"presas" | "monstro" | "parcial" | undefined} undefined = continua
 */
export function resultado({ presas, escaparam, capturados, tempoAcabou }) {
  const resolvidas = escaparam + capturados;
  if (resolvidas >= presas || tempoAcabou) {
    if (escaparam === 0) return "monstro";
    return escaparam >= presas ? "presas" : "parcial";
  }
  return undefined;
}

/** O golpe do monstro numa presa: 1º = ferida; 2º = capturada (as vidas extras do solo absorvem golpes). @param {{ feridas: number, vidasExtras: number }} presa */
export function golpeNaPresa(presa) {
  if (presa.vidasExtras > 0) return { estado: "ferida", feridas: presa.feridas, vidasExtras: presa.vidasExtras - 1, capturada: false };
  const feridas = presa.feridas + 1;
  return { estado: feridas >= 2 ? "capturada" : "ferida", feridas, vidasExtras: 0, capturada: feridas >= 2 };
}
