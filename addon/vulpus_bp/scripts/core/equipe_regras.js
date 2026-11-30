// @ts-check
// Equipe conhecida: regras PURAS. O cargo (Admin, Staff...) vive em TAGS do jogador, e tag só se lê com a pessoa online. Para o /silenciar e o /ban
// não deixarem a equipe desprotegida quando o alvo está OFFLINE (digitando o nick), o jogo guarda quem já foi visto como equipe (id + nick + se é
// dono). Quem nunca foi visto online com cargo não tem como ser reconhecido: o limite é este (documentado no manual da equipe).

/** @typedef {{ id: string, n: string, nome: string, dono: boolean, t: number }} Conhecido  n = nick normalizado, t = última vez visto (ms) */

export const MAX_EQUIPE = 120;
/** Só regrava a "última vez visto" depois disto (ms): evita gravar no mundo a cada varredura. */
export const REFRESCO_MS = 12 * 3600 * 1000;

/** Nick normalizado (minúsculas, espaços repetidos viram um só). @param {unknown} nome */
export const normalizar = (nome) => String(nome ?? "").toLowerCase().split(/\s+/).filter(Boolean).join(" ");

/** Lista vinda do disco, aceitando lixo. @param {any} bruto @returns {Conhecido[]} */
export function limpar(bruto) {
  if (!Array.isArray(bruto)) return [];
  /** @type {Conhecido[]} */
  const saida = [];
  for (const c of bruto) {
    if (!c || typeof c !== "object") continue;
    const id = typeof c.id === "string" ? c.id.slice(0, 64) : "";
    const n = normalizar(c.n || c.nome);
    if (!id && !n) continue;
    saida.push({ id, n, nome: String(c.nome ?? n).slice(0, 32), dono: c.dono === true, t: Number.isFinite(c.t) ? c.t : 0 });
    if (saida.length >= MAX_EQUIPE) break;
  }
  return saida;
}

/**
 * Procura pelo id da conta (vale mais) e, sem id, pelo nick normalizado.
 * @param {Conhecido[]} lista @param {string} id @param {string} nome
 * @returns {Conhecido | undefined}
 */
export function buscar(lista, id, nome) {
  if (id) {
    const porId = lista.find((c) => c.id === id);
    if (porId) return porId;
  }
  const n = normalizar(nome);
  return n ? lista.find((c) => c.n === n) : undefined;
}

/**
 * Anota (ou atualiza) alguém visto agora como equipe. Devolve a lista nova e se mudou algo que valha gravar.
 * @param {Conhecido[]} lista @param {{ id: string, nome: string, dono: boolean }} pessoa @param {number} agora
 * @returns {{ lista: Conhecido[], mudou: boolean }}
 */
export function anotar(lista, pessoa, agora) {
  const n = normalizar(pessoa.nome);
  const atual = buscar(lista, pessoa.id, pessoa.nome);
  if (atual && atual.id === pessoa.id && atual.n === n && atual.dono === pessoa.dono && agora - atual.t < REFRESCO_MS) return { lista, mudou: false };
  const sem = lista.filter((c) => c !== atual && !(pessoa.id && c.id === pessoa.id) && c.n !== n);
  const novo = { id: pessoa.id, n, nome: pessoa.nome.slice(0, 32), dono: pessoa.dono, t: agora };
  return { lista: [novo, ...sem].slice(0, MAX_EQUIPE), mudou: true };
}

/**
 * Tira da lista quem foi visto online SEM cargo de equipe (saiu da equipe).
 * @param {Conhecido[]} lista @param {string} id @param {string} nome
 * @returns {{ lista: Conhecido[], mudou: boolean }}
 */
export function esquecer(lista, id, nome) {
  const n = normalizar(nome);
  const sobra = lista.filter((c) => !((id && c.id === id) || (!c.id && c.n === n)));
  return { lista: sobra, mudou: sobra.length !== lista.length };
}

/**
 * Quem pode ser silenciado (ou banido) por quem. Dono nunca; equipe só por Admin ou Dono; os demais por qualquer um da equipe.
 * @param {{ dono: boolean, admin: boolean }} autor @param {{ dono: boolean, equipe: boolean }} alvo
 * @returns {"ok" | "dono" | "equipe"}
 */
export function decidirAlvo(autor, alvo) {
  if (alvo.dono) return "dono";
  if (alvo.equipe && !(autor.dono || autor.admin)) return "equipe";
  return "ok";
}
