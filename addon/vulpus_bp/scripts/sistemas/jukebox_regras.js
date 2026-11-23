// @ts-check
// Jukebox Vulpus: regras PURAS (fila, repetir, aleatório, favoritas e playlists). Nada aqui toca o jogo: o sistema (jukebox.js)
// só aplica o resultado. O estado de cada jukebox e a biblioteca de cada pessoa são objetos simples, sempre devolvidos novos.

export const MAX_FILA = 20;
export const MAX_PLAYLISTS = 6;
export const MAX_FAIXAS_PLAYLIST = 20;
export const MAX_NOME_PLAYLIST = 24;
export const MODOS_REPETIR = Object.freeze(["nenhum", "uma", "fila"]);
/** Alcance da música, em blocos, por nível de volume (quem constrói perto ouve; "longe" dá para uma base inteira). */
export const NIVEIS_VOLUME = Object.freeze({ perto: 40, normal: 80, longe: 130 });
export const ORDEM_VOLUME = Object.freeze(["perto", "normal", "longe"]);

/**
 * @typedef {{ chave: string, inicio: number, fim: number }} Tocando
 * @typedef {{ fila: string[], tocando: Tocando | null, repetir: "nenhum" | "uma" | "fila", aleatorio: boolean, historico: string[], volume: "perto" | "normal" | "longe", lobby: boolean }} Juke
 * @typedef {{ nome: string, faixas: string[] }} Playlist
 * @typedef {{ favoritas: string[], playlists: Playlist[] }} Biblioteca
 */

/** @returns {Juke} */
export const novoJuke = () => ({ fila: [], tocando: null, repetir: "nenhum", aleatorio: false, historico: [], volume: "normal", lobby: false });
/** @returns {Biblioteca} */
export const novaBiblioteca = () => ({ favoritas: [], playlists: [] });

/** Biblioteca vinda do disco, aceitando lixo. @param {any} b @returns {Biblioteca} */
export function limparBiblioteca(b) {
  const r = novaBiblioteca();
  if (!b || typeof b !== "object") return r;
  r.favoritas = [...new Set((Array.isArray(b.favoritas) ? b.favoritas : []).filter((x) => typeof x === "string"))];
  for (const p of Array.isArray(b.playlists) ? b.playlists : []) {
    if (r.playlists.length >= MAX_PLAYLISTS || !p || typeof p.nome !== "string") continue;
    r.playlists.push({ nome: p.nome.slice(0, MAX_NOME_PLAYLIST), faixas: (Array.isArray(p.faixas) ? p.faixas : []).filter((x) => typeof x === "string").slice(0, MAX_FAIXAS_PLAYLIST) });
  }
  return r;
}

// ------------------------------------------------------------ fila e reprodução

/** Põe uma faixa no fim da fila. @param {Juke} j @param {string} chave */
export function enfileirar(j, chave) {
  if (j.fila.length >= MAX_FILA) return { juke: j, ok: false, motivo: "fila_cheia" };
  return { juke: { ...j, fila: [...j.fila, chave] }, ok: true, motivo: "" };
}

/** Várias de uma vez (playlist, favoritas), respeitando o limite. @param {Juke} j @param {string[]} chaves */
export function enfileirarVarias(j, chaves) {
  const cabem = Math.max(0, MAX_FILA - j.fila.length);
  const entram = chaves.slice(0, cabem);
  return { juke: { ...j, fila: [...j.fila, ...entram] }, entraram: entram.length, sobraram: chaves.length - entram.length };
}

/** @param {Juke} j @param {number} i */
export const tirarDaFila = (j, i) => (i >= 0 && i < j.fila.length ? { ...j, fila: j.fila.filter((_x, k) => k !== i) } : j);
/** @param {Juke} j */
export const limparFila = (j) => ({ ...j, fila: [] });

/** Toca uma faixa agora; a que tocava vai para o histórico. @param {Juke} j @param {string} chave @param {number} agora @param {number} duracaoMs */
export function tocarAgora(j, chave, agora, duracaoMs) {
  const historico = j.tocando ? [...j.historico, j.tocando.chave].slice(-10) : j.historico;
  return { ...j, historico, tocando: { chave, inicio: agora, fim: agora + duracaoMs } };
}

/** @param {Juke} j */
export const parar = (j) => ({ ...j, tocando: null });

/**
 * Qual é a próxima faixa e como fica o estado depois de tirá-la.
 *  - repetir "uma": repete a atual;
 *  - fila com itens: aleatório sorteia, senão a primeira;
 *  - fila vazia com repetir "fila": recomeça pelo que já tocou, na mesma ordem; senão acaba.
 * @param {Juke} j @param {() => number} [rng]
 * @returns {{ juke: Juke, proxima: string }}
 */
export function proxima(j, rng = Math.random) {
  if (j.repetir === "uma" && j.tocando) return { juke: j, proxima: j.tocando.chave };
  if (j.fila.length) {
    const i = j.aleatorio ? Math.floor(rng() * j.fila.length) : 0;
    return { juke: { ...j, fila: j.fila.filter((_x, k) => k !== i) }, proxima: j.fila[i] };
  }
  if (j.repetir === "fila") {
    const todas = [...j.historico, ...(j.tocando ? [j.tocando.chave] : [])];
    if (todas.length) {
      const [primeira, ...resto] = todas;
      return { juke: { ...j, fila: resto, historico: [], tocando: null }, proxima: primeira };
    }
  }
  return { juke: j, proxima: "" };
}

/**
 * A cada passo do relógio: se a faixa acabou, vai para a próxima (ou para).
 * @param {Juke} j @param {number} agora @param {(chave: string) => number} duracaoMs @param {() => number} [rng]
 * @returns {{ juke: Juke, tocar: string }}
 */
export function passo(j, agora, duracaoMs, rng = Math.random) {
  if (!j.tocando || agora < j.tocando.fim) return { juke: j, tocar: "" };
  const { juke, proxima: prox } = proxima(j, rng);
  if (!prox) return { juke: { ...juke, tocando: null }, tocar: "" };
  return { juke: tocarAgora(juke, prox, agora, duracaoMs(prox)), tocar: prox };
}

/** Pular vai para a próxima mesmo com "repetir uma". @param {Juke} j @param {number} agora @param {(chave: string) => number} duracaoMs @param {() => number} [rng] */
export function pular(j, agora, duracaoMs, rng = Math.random) {
  if (!j.tocando) return { juke: j, tocar: "" };
  const sem = { ...j, repetir: /** @type {Juke["repetir"]} */ (j.repetir === "uma" ? "nenhum" : j.repetir), tocando: { ...j.tocando, fim: agora } };
  const { juke, tocar } = passo(sem, agora, duracaoMs, rng);
  return { juke: { ...juke, repetir: j.repetir }, tocar };
}

/** @param {Juke} j */
export const proximoModoRepetir = (j) => ({ ...j, repetir: /** @type {Juke["repetir"]} */ (MODOS_REPETIR[(MODOS_REPETIR.indexOf(j.repetir) + 1) % MODOS_REPETIR.length]) });
/** Próximo nível de volume/alcance. @param {Juke} j */
export const proximoVolume = (j) => ({ ...j, volume: /** @type {Juke["volume"]} */ (ORDEM_VOLUME[(ORDEM_VOLUME.indexOf(j.volume) + 1) % ORDEM_VOLUME.length]) });
/** Alcance em blocos do nível atual. @param {Juke} j */
export const alcance = (j) => NIVEIS_VOLUME[j.volume] ?? NIVEIS_VOLUME.normal;

/**
 * Modo lobby: a jukebox toca TODAS as faixas em loop, sozinha (só o dono liga). Quando nada está tocando, recomeça a lista toda
 * (na ordem, ou sorteada se o aleatório estiver ligado). Fora do modo lobby não faz nada.
 * @param {Juke} j @param {string[]} todas @param {number} agora @param {(chave: string) => number} duracaoMs @param {() => number} [rng]
 * @returns {{ juke: Juke, tocar: string }}
 */
export function reabastecerLobby(j, todas, agora, duracaoMs, rng = Math.random) {
  if (!j.lobby || j.tocando || !todas.length) return { juke: j, tocar: "" };
  const ordem = j.aleatorio ? [...todas].sort(() => rng() - 0.5) : [...todas];
  const [primeira, ...resto] = ordem;
  return { juke: { ...tocarAgora({ ...j, fila: resto, repetir: "fila", historico: [] }, primeira, agora, duracaoMs(primeira)) }, tocar: primeira };
}

/** @param {Juke} j */
export const alternarLobby = (j) => ({ ...j, lobby: !j.lobby, ...(j.lobby ? {} : { repetir: /** @type {Juke["repetir"]} */ ("fila") }) });

/** @param {Juke} j */
export const alternarAleatorio = (j) => ({ ...j, aleatorio: !j.aleatorio });

// ------------------------------------------------------------ favoritas e playlists

/** @param {Biblioteca} b @param {string} chave */
export const ehFavorita = (b, chave) => b.favoritas.includes(chave);
/** @param {Biblioteca} b @param {string} chave @returns {Biblioteca} */
export const alternarFavorita = (b, chave) => ({ ...b, favoritas: ehFavorita(b, chave) ? b.favoritas.filter((x) => x !== chave) : [...b.favoritas, chave] });

/** Nome limpo (sem códigos de cor nem espaços sobrando). @param {string} nome */
export const limparNome = (nome) => String(nome ?? "").replace(/§./g, "").replace(/\s+/g, " ").trim().slice(0, MAX_NOME_PLAYLIST);

/** @param {Biblioteca} b @param {string} nome @returns {{ bib: Biblioteca, ok: boolean, motivo: string }} */
export function criarPlaylist(b, nome) {
  const n = limparNome(nome);
  if (!n) return { bib: b, ok: false, motivo: "sem_nome" };
  if (b.playlists.length >= MAX_PLAYLISTS) return { bib: b, ok: false, motivo: "limite" };
  if (b.playlists.some((p) => p.nome.toLowerCase() === n.toLowerCase())) return { bib: b, ok: false, motivo: "repetido" };
  return { bib: { ...b, playlists: [...b.playlists, { nome: n, faixas: [] }] }, ok: true, motivo: "" };
}

/** @param {Biblioteca} b @param {number} i @param {string} chave @returns {{ bib: Biblioteca, ok: boolean, motivo: string }} */
export function adicionarNaPlaylist(b, i, chave) {
  const p = b.playlists[i];
  if (!p) return { bib: b, ok: false, motivo: "sem_playlist" };
  if (p.faixas.includes(chave)) return { bib: b, ok: false, motivo: "ja_tem" };
  if (p.faixas.length >= MAX_FAIXAS_PLAYLIST) return { bib: b, ok: false, motivo: "limite" };
  return { bib: { ...b, playlists: b.playlists.map((x, k) => (k === i ? { ...x, faixas: [...x.faixas, chave] } : x)) }, ok: true, motivo: "" };
}

/** @param {Biblioteca} b @param {number} i @param {string} chave @returns {Biblioteca} */
export const tirarDaPlaylist = (b, i, chave) => ({ ...b, playlists: b.playlists.map((x, k) => (k === i ? { ...x, faixas: x.faixas.filter((f) => f !== chave) } : x)) });
/** @param {Biblioteca} b @param {number} i @returns {Biblioteca} */
export const apagarPlaylist = (b, i) => ({ ...b, playlists: b.playlists.filter((_x, k) => k !== i) });

/** Só as faixas que a pessoa tem liberadas (a liberação pode mudar). @param {string[]} chaves @param {Iterable<string>} liberadas */
export const soLiberadas = (chaves, liberadas) => {
  const s = new Set(liberadas);
  return chaves.filter((c) => s.has(c));
};

/** @param {number} ms @returns {string} mm:ss */
export const mmss = (ms) => {
  const t = Math.max(0, Math.round(ms / 1000));
  return `${Math.floor(t / 60)}:${String(t % 60).padStart(2, "0")}`;
};
