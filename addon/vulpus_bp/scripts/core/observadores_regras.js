// @ts-check
// Regras puras dos Observadores (sem nada do Minecraft: dá para testar em Node puro). Os Observadores são figuras humanoides ambientais,
// raras, que observam de longe e somem sem serem vistas sumindo. Nunca causam dano, nunca dão recompensa e nunca interferem em nada.
// Toda aleatoriedade entra por `rand` (uma função 0..1) para os testes serem reproduzíveis.

/** @typedef {{ x: number, y: number, z: number }} Vec */
/** @typedef {() => number} Rand */

export const ESTADOS = Object.freeze({
  OCULTO: "oculto",
  OBSERVANDO: "observando",
  PERCEBENDO: "percebendo",
  SENDO_OBSERVADO: "sendo_observado",
  RECUANDO: "recuando",
  PROCURANDO_COBERTURA: "procurando_cobertura",
  AGACHADO: "agachado",
  DESAPARECENDO: "desaparecendo",
  AGUARDANDO: "aguardando",
});

/**
 * Personalidades: cada observador tem uma, sorteada ao aparecer. Tempos em segundos.
 * @typedef {object} Personalidade
 * @property {string} id
 * @property {number} peso  chance relativa de ser sorteada
 * @property {number[]} vida  quanto tempo pretende ficar: [min, max]
 * @property {number} olharMult  multiplica os segundos de olhar até perceber (menor = mais arisco)
 * @property {boolean} recuaAntes  recua devagar, de frente, antes de procurar cobertura
 * @property {number} velocidade  blocos por segundo ao fugir
 * @property {boolean} parcial  fica colado numa cobertura, só meio à mostra
 * @property {number} reacaoMult  multiplica a distância de reação à aproximação
 */
/** @type {Readonly<Record<string, Readonly<Personalidade>>>} */
export const PERSONALIDADES = Object.freeze({
  parado: Object.freeze({ id: "parado", peso: 3, vida: [70, 150], olharMult: 1.2, recuaAntes: false, velocidade: 3.2, parcial: false, reacaoMult: 0.8 }),
  curto: Object.freeze({ id: "curto", peso: 3, vida: [8, 22], olharMult: 1, recuaAntes: false, velocidade: 3.6, parcial: false, reacaoMult: 1 }),
  imediato: Object.freeze({ id: "imediato", peso: 2, vida: [25, 60], olharMult: 0.3, recuaAntes: false, velocidade: 5.2, parcial: false, reacaoMult: 1.2 }),
  recuo_lento: Object.freeze({ id: "recuo_lento", peso: 2, vida: [40, 90], olharMult: 0.9, recuaAntes: true, velocidade: 3, parcial: false, reacaoMult: 1 }),
  parcial: Object.freeze({ id: "parcial", peso: 3, vida: [45, 110], olharMult: 0.8, recuaAntes: false, velocidade: 3.4, parcial: true, reacaoMult: 0.9 }),
});

/**
 * @param {Rand} rand
 * @returns {Readonly<Personalidade>}
 */
export function sortearPersonalidade(rand) {
  const lista = Object.values(PERSONALIDADES);
  const total = lista.reduce((s, p) => s + p.peso, 0);
  let r = rand() * total;
  for (const p of lista) {
    r -= p.peso;
    if (r < 0) return p;
  }
  return lista[lista.length - 1];
}

// ------------------------------------------------------------------------------------ geometria
/** @param {Vec} a @param {Vec} b */
export const distancia = (a, b) => Math.hypot(b.x - a.x, b.y - a.y, b.z - a.z);
/** @param {Vec} a @param {Vec} b */
export const distanciaXZ = (a, b) => Math.hypot(b.x - a.x, b.z - a.z);

/**
 * Ângulo, em graus, entre para onde alguém olha e a direção até um ponto (0 = bem na frente, 180 = atrás).
 * @param {Vec} olhar  direção do olhar (não precisa estar normalizada)
 * @param {Vec} de  posição dos olhos
 * @param {Vec} para
 */
export function anguloVisao(olhar, de, para) {
  const dx = para.x - de.x;
  const dy = para.y - de.y;
  const dz = para.z - de.z;
  const m1 = Math.hypot(olhar.x, olhar.y, olhar.z);
  const m2 = Math.hypot(dx, dy, dz);
  if (m1 === 0 || m2 === 0) return 0;
  const c = (olhar.x * dx + olhar.y * dy + olhar.z * dz) / (m1 * m2);
  return (Math.acos(Math.max(-1, Math.min(1, c))) * 180) / Math.PI;
}

/** Está dentro de um cone de visão de `grausMeio` para cada lado? @param {Vec} olhar @param {Vec} de @param {Vec} para @param {number} grausMeio */
export const dentroDoCone = (olhar, de, para, grausMeio) => anguloVisao(olhar, de, para) <= grausMeio;

/** Yaw do Minecraft para olhar de `de` a `para` (frente = +z = 0°; +x = -90°). @param {Vec} de @param {Vec} para */
export const yawPara = (de, para) => (Math.atan2(-(para.x - de.x), para.z - de.z) * 180) / Math.PI;

/** Pitch para olhar de `de` a `para` (positivo = para baixo). @param {Vec} de @param {Vec} para */
export function pitchPara(de, para) {
  const h = Math.hypot(para.x - de.x, para.z - de.z);
  return (-Math.atan2(para.y - de.y, h) * 180) / Math.PI;
}

/** Diferença de ângulo mais curta, em (-180, 180]. @param {number} de @param {number} para */
export function difAngulo(de, para) {
  let d = (para - de) % 360;
  if (d > 180) d -= 360;
  if (d <= -180) d += 360;
  return d;
}

/** Gira `atual` em direção a `alvo` no máximo `passo` graus (cabeça humana: sem estalos). @param {number} atual @param {number} alvo @param {number} passo */
export function girarAte(atual, alvo, passo) {
  const d = difAngulo(atual, alvo);
  if (Math.abs(d) <= passo) return alvo;
  return atual + Math.sign(d) * passo;
}

/**
 * Soma o tempo em que o observador está sendo olhado: sobe devagar quando olham e desce mais rápido quando param.
 * @param {number} seg  acumulado atual
 * @param {boolean} olhando
 * @param {number} dt  segundos desde a última conta
 */
export function acumularOlhar(seg, olhando, dt) {
  return Math.max(0, olhando ? seg + dt : seg - dt * 1.5);
}

/** Segundos de olhar até o observador se sentir descoberto. @param {Readonly<Personalidade>} perso @param {number} baseSeg */
export const limiteOlhar = (perso, baseSeg) => Math.max(0.6, baseSeg * perso.olharMult);

/** Distância em que a aproximação do jogador faz o observador reagir. @param {Readonly<Personalidade>} perso @param {number} baseBlocos */
export const distanciaReacao = (perso, baseBlocos) => Math.max(4, baseBlocos * perso.reacaoMult);

// ------------------------------------------------------------------------------------ máquina de estados
/**
 * @typedef {object} Contexto
 * @property {number} tSeg  tempo no estado atual
 * @property {number} idadeSeg  tempo desde que apareceu
 * @property {number} dist  distância até o jogador
 * @property {boolean} olhandoAgora  o jogador olha direto para ele, com linha de visão
 * @property {number} olharSeg  olhar acumulado
 * @property {boolean} visivel  o jogador poderia vê-lo (linha de visão e dentro do campo de visão amplo)
 * @property {boolean} escondido  fora da vista do jogador (e de todos por perto), confirmado em checagens seguidas
 * @property {boolean} vistoAlgumaVez
 * @property {boolean} jogadorPerto  o jogador chegou na distância de reação
 * @property {boolean | undefined} temRota  há rota de fuga? (undefined = ainda não calculada)
 * @property {boolean} chegou  chegou na cobertura escolhida
 * @property {number} vidaAlvoSeg  quanto pretende ficar
 * @property {number} limiteOlharSeg
 * @property {number} esperaSemVerSeg  desiste se ninguém o viu nesse tempo
 * @property {boolean} [forcarSaida]  vida máxima estourada ou sistema desligado: sai de cena de qualquer estado (sempre pela remoção só-fora-da-vista)
 */

/**
 * Próximo estado. Puro: o mundo (rota, linha de visão) já vem calculado no contexto. Nunca devolve AGUARDANDO (remoção) com `visivel`.
 * @param {string} estado
 * @param {Contexto} c
 * @param {Readonly<Personalidade>} perso
 * @param {Rand} rand
 * @returns {{ estado: string, motivo: string }}
 */
export function proximoEstado(estado, c, perso, rand) {
  const E = ESTADOS;
  const mesmo = { estado, motivo: "" };
  // saída forçada (vida máxima estourada, sistema desligado): de QUALQUER estado vai para DESAPARECENDO e dali só sai quando ninguém vê
  if (c.forcarSaida && estado !== E.DESAPARECENDO && estado !== E.AGUARDANDO) return { estado: E.DESAPARECENDO, motivo: "saída forçada" };
  switch (estado) {
    case E.OCULTO:
      if (c.jogadorPerto) return { estado: E.PROCURANDO_COBERTURA, motivo: "jogador perto" };
      if (c.visivel) return { estado: E.OBSERVANDO, motivo: "foi visto" };
      if (c.idadeSeg > c.esperaSemVerSeg) return { estado: E.DESAPARECENDO, motivo: "ninguém viu" };
      return mesmo;
    case E.OBSERVANDO:
      if (c.jogadorPerto) return { estado: perso.recuaAntes && c.dist > 8 ? E.RECUANDO : E.PROCURANDO_COBERTURA, motivo: "aproximação" };
      if (c.olhandoAgora && c.olharSeg > 0.2) return { estado: E.PERCEBENDO, motivo: "olhado" };
      // some sozinho: passou o tempo e ninguém está olhando (ou perdeu o interesse por estar fora de vista)
      if (c.idadeSeg > c.vidaAlvoSeg && !c.olhandoAgora) return { estado: E.DESAPARECENDO, motivo: "espontâneo" };
      if (!c.visivel && c.tSeg > 6 && rand() < 0.04) return { estado: E.DESAPARECENDO, motivo: "jogador desviou" };
      return mesmo;
    case E.PERCEBENDO:
      if (c.jogadorPerto) return { estado: E.PROCURANDO_COBERTURA, motivo: "aproximação" };
      if (c.olharSeg >= c.limiteOlharSeg) return { estado: E.SENDO_OBSERVADO, motivo: "olhar prolongado" };
      if (!c.olhandoAgora && c.olharSeg <= 0.05) return { estado: E.OBSERVANDO, motivo: "olhar passou" };
      return mesmo;
    case E.SENDO_OBSERVADO:
      if (perso.recuaAntes && c.dist > 8) return { estado: E.RECUANDO, motivo: "recuo lento" };
      if (c.temRota === false) return { estado: E.AGACHADO, motivo: "sem rota de fuga" };
      return { estado: E.PROCURANDO_COBERTURA, motivo: "fugir" };
    case E.RECUANDO:
      if (c.escondido) return { estado: E.DESAPARECENDO, motivo: "escondido ao recuar" };
      if (c.tSeg > 3 + rand() * 3 || c.jogadorPerto) return { estado: c.temRota === false ? E.AGACHADO : E.PROCURANDO_COBERTURA, motivo: "terminou de recuar" };
      return mesmo;
    case E.PROCURANDO_COBERTURA:
      if (c.escondido) return { estado: E.DESAPARECENDO, motivo: "fora da vista" };
      if (c.temRota === false) return { estado: E.AGACHADO, motivo: "sem rota" };
      if (c.tSeg > 25) return { estado: E.AGACHADO, motivo: "rota longa demais" };
      return mesmo;
    case E.AGACHADO:
      if (c.escondido) return { estado: E.DESAPARECENDO, motivo: "escondido agachado" };
      if (c.tSeg > 10 && c.temRota === true && !c.olhandoAgora) return { estado: E.PROCURANDO_COBERTURA, motivo: "rota apareceu" };
      return mesmo;
    case E.DESAPARECENDO:
      // regra dura: só vira AGUARDANDO (e será removido) se NINGUÉM o vê
      if (c.escondido && !c.visivel) return { estado: E.AGUARDANDO, motivo: "oculto: pode remover" };
      if (c.visivel && c.tSeg > 20 && c.temRota !== false && !c.olhandoAgora) return { estado: E.PROCURANDO_COBERTURA, motivo: "ainda visível" };
      return mesmo;
    default:
      return mesmo;
  }
}

/**
 * Pode ser removido do mundo agora? Só se estiver oculto em checagens seguidas (o jogador nunca vê a remoção).
 * @param {{ visivel: boolean, checagensOcultas: number }} c
 */
export const podeRemover = (c) => !c.visivel && c.checagensOcultas >= 2;

// ------------------------------------------------------------------------------------ onde aparecer
/**
 * @typedef {object} Candidato
 * @property {number} dist  distância até o jogador
 * @property {number} anguloGraus  ângulo em relação ao olhar do jogador (180 = atrás)
 * @property {boolean} chao  chão firme
 * @property {boolean} folga  2 blocos de ar acima
 * @property {number} cobertura  quantos blocos de cobertura (tronco, folha, pedra, parede) há por perto
 * @property {number} luz  luz do bloco, 0 a 15
 * @property {boolean} caverna  sem céu aberto
 * @property {boolean} corredor  espaço estreito entre paredes
 * @property {boolean} protegido  dentro do lobby, do spawn, de minigame ou de outra zona proibida
 * @property {boolean} [outroVe]  alguém mais poderia vê-lo ali
 */

/**
 * Nota de um lugar para aparecer. -Infinity = proibido. Nunca na frente do jogador, nunca fora da faixa de distância.
 * @param {Candidato} c
 * @param {{ distMin: number, distMax: number, anguloMin: number }} cfg  anguloMin: abaixo disso é "na frente" (campo de visão + folga)
 * @param {Rand} rand
 */
export function pontuarLocal(c, cfg, rand) {
  if (!c.chao || !c.folga || c.protegido || c.outroVe) return -Infinity;
  if (c.dist < cfg.distMin || c.dist > cfg.distMax) return -Infinity;
  if (c.anguloGraus < cfg.anguloMin) return -Infinity;
  let nota = Math.min(c.cobertura, 8) * 2;
  nota += ((15 - Math.max(0, Math.min(15, c.luz))) / 15) * 2.5;
  if (c.caverna) nota += 1.5;
  if (c.corredor) nota += 1;
  nota += Math.max(0, 1 - Math.abs(c.anguloGraus - 125) / 80) * 1.2; // melhor de lado (~125°): o jogador percebe ao virar a câmera, sem a figura estar na frente
  nota += rand() * 1.2; // não escolher sempre o mesmo tipo de lugar
  return nota;
}

/**
 * Escolhe entre os melhores (não o primeiro): sorteia entre o top `n`. undefined se nenhum serve.
 * @template T
 * @param {{ c: T, nota: number }[]} lista
 * @param {Rand} rand
 * @param {number} [n]
 * @returns {T | undefined}
 */
export function escolherLocal(lista, rand, n = 3) {
  const bons = lista.filter((x) => Number.isFinite(x.nota)).sort((a, b) => b.nota - a.nota).slice(0, n);
  if (bons.length === 0) return undefined;
  return bons[Math.min(bons.length - 1, Math.floor(rand() * bons.length))].c;
}

// ------------------------------------------------------------------------------------ rota de fuga
/**
 * Busca em largura (o destino mais perto primeiro) por uma rota de fuga andando no chão. Puro: o mundo vem em callbacks.
 * @param {{ x: number, y: number, z: number }} inicio
 * @param {(x: number, y: number, z: number) => [number, number, number][]} vizinhos  passos possíveis a partir de uma célula (já filtrados: chão, folga, subida de 1)
 * @param {(x: number, y: number, z: number) => boolean} ehDestino  célula que quebra a linha de visão do jogador
 * @param {number} [maxExpansoes]
 * @returns {Vec[] | null} caminho sem a célula inicial
 */
export function encontrarRota(inicio, vizinhos, ehDestino, maxExpansoes = 160) {
  const chave = (/** @type {number} */ x, /** @type {number} */ y, /** @type {number} */ z) => `${x},${y},${z}`;
  const ini = [Math.floor(inicio.x), Math.floor(inicio.y), Math.floor(inicio.z)];
  /** @type {Map<string, string | null>} */
  const veio = new Map([[chave(ini[0], ini[1], ini[2]), null]]);
  /** @type {number[][]} */
  const fila = [ini];
  let expansoes = 0;
  while (fila.length && expansoes < maxExpansoes) {
    const atual = /** @type {number[]} */ (fila.shift());
    expansoes++;
    const ka = chave(atual[0], atual[1], atual[2]);
    if (ka !== chave(ini[0], ini[1], ini[2]) && ehDestino(atual[0], atual[1], atual[2])) {
      /** @type {Vec[]} */
      const rota = [];
      /** @type {string | null | undefined} */
      let k = ka;
      while (k) {
        const [x, y, z] = k.split(",").map(Number);
        if (k !== chave(ini[0], ini[1], ini[2])) rota.unshift({ x, y, z });
        k = veio.get(k);
      }
      return rota;
    }
    for (const [x, y, z] of vizinhos(atual[0], atual[1], atual[2])) {
      const k = chave(x, y, z);
      if (veio.has(k)) continue;
      veio.set(k, ka);
      fila.push([x, y, z]);
    }
  }
  return null;
}

// ------------------------------------------------------------------------------------ frequência
/**
 * @typedef {object} CfgFrequencia
 * @property {number} minMin  mínimo de minutos JOGADOS entre aparições de um mesmo jogador
 * @property {number} maxMin
 * @property {number} chancePct  chance de aparecer quando já pode (senão adia alguns minutos)
 * @property {number} regiaoMin  minutos de descanso de uma região (célula de 256 blocos) depois de uma aparição
 * @property {number} maxGlobal  máximo de observadores ao mesmo tempo no mundo
 */

/**
 * Governador de frequência. Conta só tempo realmente jogado e embaralha os prazos para não existir período a descobrir.
 * @param {CfgFrequencia} cfg
 * @param {Rand} rand
 */
export function criarGovernador(cfg, rand) {
  /** @type {Map<string, { jogadoSeg: number, limiarSeg: number, bloqueadoAte: number, historico: number[] }>} */
  const jogadores = new Map();
  /** @type {Map<string, number>} */
  const regioes = new Map();

  const novoLimiar = () => {
    const base = cfg.minMin + (cfg.maxMin - cfg.minMin) * rand();
    return Math.round(base * 60 * (0.9 + rand() * 0.25));
  };
  /** @param {string} id */
  const de = (id) => {
    let j = jogadores.get(id);
    if (!j) {
      // quem acaba de entrar começa do zero: nunca ganha aparição na hora
      j = { jogadoSeg: 0, limiarSeg: novoLimiar(), bloqueadoAte: 0, historico: [] };
      jogadores.set(id, j);
    }
    return j;
  };

  return {
    /** Soma tempo jogado (só chame quando a pessoa está de fato explorando num lugar elegível). @param {string} id @param {number} dtSeg */
    jogou(id, dtSeg) {
      de(id).jogadoSeg += dtSeg;
    },
    /**
     * Pode tentar aparecer para essa pessoa agora?
     * @param {string} id
     * @param {{ agoraSeg: number, ativosGlobal: number, ativoDoJogador: boolean, regiao: string, outroPerto: boolean }} ctx
     * @returns {string} "tentar" ou o motivo de não
     */
    avaliar(id, ctx) {
      const j = de(id);
      if (ctx.ativoDoJogador) return "ja_ativo";
      if (ctx.ativosGlobal >= cfg.maxGlobal) return "limite_global";
      if (j.jogadoSeg < j.limiarSeg) return "cedo";
      if (ctx.agoraSeg < j.bloqueadoAte) return "adiado";
      if (ctx.outroPerto) return "outro_perto";
      const ultimaRegiao = regioes.get(ctx.regiao);
      if (ultimaRegiao !== undefined && ctx.agoraSeg - ultimaRegiao < cfg.regiaoMin * 60) return "regiao_descansando";
      if (rand() * 100 >= cfg.chancePct) {
        j.bloqueadoAte = ctx.agoraSeg + 120 + Math.floor(rand() * 360); // adia 2 a 8 minutos
        return "sorteio_adiou";
      }
      return "tentar";
    },
    /** Apareceu de verdade: zera a contagem e sorteia um novo prazo. @param {string} id @param {number} agoraSeg @param {string} regiao */
    apareceu(id, agoraSeg, regiao) {
      const j = de(id);
      j.jogadoSeg = 0;
      j.limiarSeg = novoLimiar();
      j.historico.push(agoraSeg);
      if (j.historico.length > 20) j.historico.shift();
      regioes.set(regiao, agoraSeg);
    },
    /** Não achou lugar bom: tenta de novo daqui a 1 a 4 minutos (sem zerar a contagem). @param {string} id @param {number} agoraSeg */
    cancelada(id, agoraSeg) {
      de(id).bloqueadoAte = agoraSeg + 60 + Math.floor(rand() * 180);
    },
    /** @param {string} id */
    sair(id) {
      jogadores.delete(id);
    },
    /** @param {string} id */
    historico: (id) => (jogadores.get(id)?.historico ?? []).slice(),
    /** Esquece regiões antigas. @param {number} agoraSeg */
    limpar(agoraSeg) {
      for (const [k, t] of regioes) if (agoraSeg - t > cfg.regiaoMin * 60 * 2) regioes.delete(k);
    },
  };
}

/** Região (célula de 256 blocos) de uma posição. @param {string} dim @param {Vec} pos */
export const regiaoDe = (dim, pos) => `${dim}:${Math.floor(pos.x / 256)},${Math.floor(pos.z / 256)}`;

// ------------------------------------------------------------------------------------ peles e nomes
/**
 * Próxima pele (0..total-1) numa sacola embaralhada: nunca a mesma duas vezes seguidas e todas aparecem antes de repetir.
 * @param {{ sacola: number[], ultima: number }} estado  mutado
 * @param {Rand} rand
 * @param {number} [total]
 */
export function proximaPele(estado, rand, total = 4) {
  if (estado.sacola.length === 0) {
    const nova = Array.from({ length: total }, (_, i) => i);
    for (let i = nova.length - 1; i > 0; i--) {
      const j = Math.floor(rand() * (i + 1));
      [nova[i], nova[j]] = [nova[j], nova[i]];
    }
    // a próxima a sair é o fim da lista: não pode ser igual à última usada
    if (nova[nova.length - 1] === estado.ultima && nova.length > 1) [nova[0], nova[nova.length - 1]] = [nova[nova.length - 1], nova[0]];
    estado.sacola = nova;
  }
  const p = /** @type {number} */ (estado.sacola.pop());
  estado.ultima = p;
  return p;
}

const PREFIXOS = ["Kai", "Nox", "Zeph", "Lumi", "Taro", "Vex", "Rin", "Ogu", "Mira", "Dax", "Yuki", "Bram", "Sol", "Tiko", "Ren"];
const MEIOS = ["_", "", "x", "_x_", "o"];
const SUFIXOS = ["Wolf", "Mine", "Pix", "Nete", "Craft", "Zin", "Alt", "Lun", "Roc", "Vik"];

/**
 * Nome fictício (ou vazio, na maioria das vezes). Nunca igual ao de quem está online ou de gente conhecida.
 * @param {Rand} rand
 * @param {number} chancePct  chance de ter nome
 * @param {Set<string>} proibidos  nomes em minúsculas (online, equipe, donos)
 * @returns {string} "" = sem nome acima da cabeça
 */
export function escolherNome(rand, chancePct, proibidos) {
  if (rand() * 100 >= chancePct) return "";
  for (let i = 0; i < 12; i++) {
    const nome = `${PREFIXOS[Math.floor(rand() * PREFIXOS.length)]}${MEIOS[Math.floor(rand() * MEIOS.length)]}${SUFIXOS[Math.floor(rand() * SUFIXOS.length)]}${rand() < 0.5 ? Math.floor(rand() * 99) : ""}`;
    if (!proibidos.has(nome.toLowerCase())) return nome;
  }
  return "";
}

/** Linha do modo debug (só o dono vê, na barra de ação). @param {{ estado: string, dist: number, olharSeg: number, los: boolean, rota: number, perso: string }} d */
export const linhaDebug = (d) => `§8[obs] §f${d.estado} §7d=${d.dist.toFixed(0)} olhar=${d.olharSeg.toFixed(1)}s los=${d.los ? "sim" : "não"} rota=${d.rota} (${d.perso})`;

// ------------------------------------------------------------------------------------ raio contra um bloco (sem depender de faceLocation)
/**
 * Onde um raio (origem + direção unitária) entra e sai da caixa de UM bloco. Usa só a posição inteira do bloco (canto), nunca o `faceLocation`
 * da API (cuja semântica, relativa ao bloco ou ao mundo, não está confirmada). Se a origem já está dentro do bloco, `entra` é 0.
 * @param {Vec} origem @param {Vec} dir  unitária @param {number} bx @param {number} by @param {number} bz  canto mínimo do bloco
 * @returns {{ entra: number, sai: number } | null}  null se o raio não toca o bloco (para frente)
 */
export function intersecaoBloco(origem, dir, bx, by, bz) {
  let entra = -Infinity;
  let sai = Infinity;
  const o = [origem.x, origem.y, origem.z];
  const d = [dir.x, dir.y, dir.z];
  const b = [bx, by, bz];
  for (let i = 0; i < 3; i++) {
    if (Math.abs(d[i]) < 1e-9) {
      if (o[i] < b[i] || o[i] > b[i] + 1) return null;
      continue;
    }
    let t1 = (b[i] - o[i]) / d[i];
    let t2 = (b[i] + 1 - o[i]) / d[i];
    if (t1 > t2) [t1, t2] = [t2, t1];
    entra = Math.max(entra, t1);
    sai = Math.min(sai, t2);
    if (entra > sai) return null;
  }
  if (sai < 0) return null;
  return { entra: Math.max(0, entra), sai };
}

/**
 * Lê UM acerto de raio pela geometria do bloco, nunca pelo faceLocation: o alvo está dentro do bloco achado? O raio devolveu o próprio bloco da
 * origem? Quanto avançar para atravessar o bloco e continuar do outro lado.
 * @param {Vec} origem @param {Vec} dir  unitária @param {{ x: number, y: number, z: number }} bloco  canto mínimo @param {Vec} alvo @param {number} distAlvo
 * @returns {{ alvoNoBloco: boolean, daOrigem: boolean, avancar: number }}
 */
export function leituraDoAcerto(origem, dir, bloco, alvo, distAlvo) {
  const dentro = (/** @type {Vec} */ p) => p.x >= bloco.x && p.x <= bloco.x + 1 && p.y >= bloco.y && p.y <= bloco.y + 1 && p.z >= bloco.z && p.z <= bloco.z + 1;
  const alvoNoBloco = dentro(alvo);
  const x = intersecaoBloco(origem, dir, bloco.x, bloco.y, bloco.z);
  if (!x) {
    // a API achou um bloco que a geometria não confirma (arredondamento): avança até depois do centro do bloco, no mínimo um passo
    const c = { x: bloco.x + 0.5, y: bloco.y + 0.5, z: bloco.z + 0.5 };
    const t = (c.x - origem.x) * dir.x + (c.y - origem.y) * dir.y + (c.z - origem.z) * dir.z;
    return { alvoNoBloco, daOrigem: false, avancar: Math.min(Math.max(t + 0.5, 0.6), Math.max(distAlvo, 0.6)) };
  }
  return { alvoNoBloco, daOrigem: x.entra === 0, avancar: x.sai + 0.05 };
}

/**
 * Obstrução (0 livre, 1 só folhas/vidro: ainda dá para ver, 2 bloqueado de verdade) a partir do que os raios encontraram.
 * Folhas só bloqueiam de vez com 3 ou mais; esgotar as tentativas NUNCA devolve "bloqueado" (esse é o lado inseguro: autorizaria remover).
 * @param {{ folha: boolean }[]} passagens  blocos atravessados (transparentes ou folhas), em ordem
 * @param {"fim" | "solido" | "esgotou"} fim  como terminou: chegou ao alvo, bateu num sólido, ou acabaram as tentativas
 * @returns {number}
 */
export function resumirObstrucao(passagens, fim) {
  if (fim === "solido") return 2;
  const folhas = passagens.filter((p) => p.folha).length;
  if (folhas >= 3) return 2;
  if (fim === "esgotou") return 1;
  return passagens.length > 0 ? 1 : 0;
}

/**
 * Descobre, a partir de UM acerto de raio, se o `faceLocation` veio relativo ao bloco (0..1 em cada eixo) ou em coordenadas do mundo.
 * Serve ao botão de debug do dono: um teste no jogo resolve a dúvida que a documentação deixa. Use um bloco longe da origem do mundo.
 * @param {{ x: number, y: number, z: number }} bloco  canto mínimo do bloco acertado
 * @param {Vec} face  faceLocation cru
 * @returns {"relativo" | "mundo" | "indefinido"}
 */
export function interpretarFace(bloco, face) {
  const eps = 1e-6;
  const rel = [face.x, face.y, face.z].every((v) => v >= -eps && v <= 1 + eps);
  const mundo = face.x >= bloco.x - eps && face.x <= bloco.x + 1 + eps && face.y >= bloco.y - eps && face.y <= bloco.y + 1 + eps && face.z >= bloco.z - eps && face.z <= bloco.z + 1 + eps;
  if (rel && mundo) return "indefinido"; // bloco perto da origem do mundo: os dois coincidem
  if (rel) return "relativo";
  if (mundo) return "mundo";
  return "indefinido";
}

// ------------------------------------------------------------------------------------ vista de cada jogador (várias pessoas, ocultação por ângulo)
export const FOV_AMPLO_GRAUS = 80;
export const VISTA_CFG = Object.freeze({ fovAmplo: FOV_AMPLO_GRAUS, distInvisivel: 110, distAngulo: 60, angOculto: 120, checagensAngulo: 3, velAngMax: 90 });

/**
 * Acompanha o quanto um jogador está "de costas" para a figura, para a ocultação por ângulo: só vale com checagens SEGUIDAS e a câmera quase parada.
 * @param {{ n: number, yaw: number } | undefined} antes
 * @param {{ dist: number, ang: number, yawJogador: number, dtSeg: number }} c
 * @param {typeof VISTA_CFG} [cfg]
 * @returns {{ n: number, yaw: number }}
 */
export function atualizarForaDeCampo(antes, c, cfg = VISTA_CFG) {
  const vel = antes ? Math.abs(difAngulo(antes.yaw, c.yawJogador)) / Math.max(c.dtSeg, 0.05) : 0;
  if (c.dist > cfg.distAngulo && c.ang > cfg.angOculto && vel <= cfg.velAngMax) return { n: (antes?.n ?? 0) + 1, yaw: c.yawJogador };
  return { n: 0, yaw: c.yawJogador };
}

/**
 * Esse jogador pode estar vendo a figura? E é seguro dizer que NÃO está? (duas perguntas diferentes)
 *  - `visivel`: tem linha de vista (obstrução < 2), está dentro do campo de visão amplo e a figura não está longe demais para distinguir.
 *  - `ocultoSeguro`: dá para remover sem ele ver: há cobertura real (obstrução 2), ou está longe demais (>= distInvisivel), ou está a mais de
 *    distAngulo de distância, de costas (ângulo > angOculto) por `checagensAngulo` checagens seguidas com a câmera quase parada.
 * `ob` é a obstrução medida (undefined = não medida, porque o ângulo já descartava a vista sem gastar raios).
 * @param {{ dist: number, ang: number, ob: number | undefined, foraSeguidas: number }} c
 * @param {typeof VISTA_CFG} [cfg]
 * @returns {{ visivel: boolean, ocultoSeguro: boolean, motivo: string }}
 */
export function classificarVista(c, cfg = VISTA_CFG) {
  if (c.dist >= cfg.distInvisivel) return { visivel: false, ocultoSeguro: true, motivo: "longe" };
  if (c.ob !== undefined && c.ob >= 2) return { visivel: false, ocultoSeguro: true, motivo: "cobertura" };
  if (c.ob !== undefined && c.ang <= cfg.fovAmplo) return { visivel: true, ocultoSeguro: false, motivo: "vista livre" };
  if (c.dist > cfg.distAngulo && c.ang > cfg.angOculto && c.foraSeguidas >= cfg.checagensAngulo) return { visivel: false, ocultoSeguro: true, motivo: "de costas, longe" };
  return { visivel: false, ocultoSeguro: false, motivo: "fora do campo de visão, sem cobertura" };
}

/**
 * Pode sair do mundo? SÓ se TODOS os jogadores por perto estão ocultos de forma segura, em checagens seguidas.
 * @param {{ ocultoSeguro: boolean }[]} vistas  uma por jogador por perto (vazio = ninguém por perto)
 * @param {number} checagensOcultas  voltas seguidas assim
 */
export const todosOcultos = (vistas, checagensOcultas) => vistas.every((v) => v.ocultoSeguro) && checagensOcultas >= 2;

/** Depois da vida máxima (mais uma folga) a saída é forçada. @param {number} idadeSeg @param {number} vidaMaxSeg @param {number} [folgaSeg] */
export const passouDaVida = (idadeSeg, vidaMaxSeg, folgaSeg = 30) => idadeSeg > vidaMaxSeg + folgaSeg;

/**
 * Prazo duro: só então, e só com TODOS a pelo menos `distMin` blocos, a remoção deixa de exigir ocultação (ninguém distingue uma figura a 90+ blocos).
 * @param {number} idadeSeg @param {number} vidaMaxSeg @param {number} menorDistancia @param {number} [distMin] @param {number} [folgaSeg]
 */
export const remocaoDura = (idadeSeg, vidaMaxSeg, menorDistancia, distMin = 90, folgaSeg = 150) => idadeSeg > vidaMaxSeg + folgaSeg && menorDistancia >= distMin;

/** Timer de segurança da entidade (segundos): rede contra vazamento, bem acima da vida máxima configurável (que vai até 300). */
export const TIMER_ENTIDADE_SEG = 900;

// ------------------------------------------------------------------------------------ busca de rota repartida em várias voltas
/**
 * Como `encontrarRota`, mas retomável: cada chamada a `avancar` trabalha até `deveParar()` (orçamento de raios da volta) e devolve o estado.
 * Uma célula cujo teste de destino ficou sem orçamento volta a ser testada na chamada seguinte (nada se perde nem se conta duas vezes).
 * @param {{ x: number, y: number, z: number }} inicio
 * @param {(x: number, y: number, z: number) => [number, number, number][]} vizinhos
 * @param {(x: number, y: number, z: number) => boolean | undefined} ehDestino  undefined = sem orçamento agora (a célula é testada de novo depois)
 * @param {number} [maxExpansoes]
 */
export function criarBuscaRota(inicio, vizinhos, ehDestino, maxExpansoes = 160) {
  const chave = (/** @type {number} */ x, /** @type {number} */ y, /** @type {number} */ z) => `${x},${y},${z}`;
  const ini = [Math.floor(inicio.x), Math.floor(inicio.y), Math.floor(inicio.z)];
  const kIni = chave(ini[0], ini[1], ini[2]);
  /** @type {Map<string, string | null>} */
  const veio = new Map([[kIni, null]]);
  /** @type {number[][]} */
  const fila = [ini];
  let expansoes = 0;
  /** @type {number[] | null} */
  let emCurso = null;
  return {
    /**
     * @param {() => boolean} deveParar  consultada antes de cada expansão
     * @returns {{ estado: "achou", rota: Vec[] } | { estado: "sem_rota" } | { estado: "continua" }}
     */
    avancar(deveParar) {
      while ((emCurso || fila.length) && expansoes < maxExpansoes) {
        if (deveParar()) return { estado: "continua" };
        const atual = emCurso ?? /** @type {number[]} */ (fila.shift());
        emCurso = atual;
        const ka = chave(atual[0], atual[1], atual[2]);
        const destino = ka === kIni ? false : ehDestino(atual[0], atual[1], atual[2]);
        if (destino === undefined) return { estado: "continua" };
        if (destino) {
          /** @type {Vec[]} */
          const rota = [];
          /** @type {string | null | undefined} */
          let k = ka;
          while (k) {
            const [x, y, z] = k.split(",").map(Number);
            if (k !== kIni) rota.unshift({ x, y, z });
            k = veio.get(k);
          }
          return { estado: "achou", rota };
        }
        expansoes++;
        emCurso = null;
        for (const [x, y, z] of vizinhos(atual[0], atual[1], atual[2])) {
          const k = chave(x, y, z);
          if (veio.has(k)) continue;
          veio.set(k, ka);
          fila.push([x, y, z]);
        }
      }
      return { estado: "sem_rota" };
    },
  };
}
