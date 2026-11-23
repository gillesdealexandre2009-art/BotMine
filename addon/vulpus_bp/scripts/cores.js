// @ts-check
// Temas de cor (cosméticos): cores sólidas e degradês letra a letra com códigos §. Usados no nome dos
// Kitsunes e na tag/nome dos clãs. O pack do chat tem uma cópia desta tabela e de pintar()
// (vulpus_chat_bp/scripts/formato.js): mudou aqui, mude lá também (o teste teste_clas.mjs compara).

/**
 * cores: códigos § sem o §; modo "degrade" espalha as cores pelo texto, "ciclo" alterna letra a letra e "onda" é um
 * ciclo que anda com o tempo (o parâmetro fase de pintar; o nameTag é redesenhado a cada instante).
 * grupo: "animado" (Kitsune nível 20), "evento" (desbloqueado por um evento) ou "booster" (quem impulsiona o servidor, sem nível); sem grupo = Kitsune comum.
 * oculto: continua valendo para quem já tem, mas não aparece mais nas listas (era quase igual a outro).
 * familia: chave de FAMILIAS (só agrupa as listas; os escondidos não precisam).
 * @typedef {{ nome: string, cores: string[], modo: "degrade" | "ciclo" | "onda", grupo?: "animado" | "evento" | "booster", oculto?: boolean, familia?: string }} TemaCor
 */

/**
 * Famílias: só organizam as listas (cada tema tem uma, para achar rápido). Ordem = ordem nos menus.
 * @type {Readonly<Record<string, string>>}
 */
export const FAMILIAS = Object.freeze({
  lisas: "Cores lisas",
  ceu: "Céu e noite",
  fogo: "Fogo e terra",
  agua: "Água e gelo",
  natureza: "Flores e natureza",
  doces: "Doces e pastéis",
  magia: "Magia e energia",
  especial: "Especiais",
});

/** @type {Readonly<Record<string, Readonly<TemaCor>>>} */
export const TEMAS_COR = Object.freeze({
  // ---- lisas (uma cor só)
  rosa: { nome: "Rosa", cores: ["d"], modo: "degrade", familia: "lisas" },
  ciano: { nome: "Ciano", cores: ["b"], modo: "degrade", familia: "lisas" },
  verde: { nome: "Verde", cores: ["a"], modo: "degrade", familia: "lisas" },
  amarelo: { nome: "Amarelo", cores: ["e"], modo: "degrade", familia: "lisas" },
  vermelho: { nome: "Vermelho", cores: ["c"], modo: "degrade", familia: "lisas" },
  roxo: { nome: "Roxo", cores: ["5"], modo: "degrade", familia: "lisas" },
  laranja: { nome: "Laranja", cores: ["6"], modo: "degrade", familia: "lisas" },
  azulroyal: { nome: "Azul-royal", cores: ["9"], modo: "degrade", familia: "lisas" },
  vinho: { nome: "Vinho", cores: ["4"], modo: "degrade", familia: "lisas" },
  // ---- céu e noite
  pordosol: { nome: "Pôr do sol", cores: ["e", "6", "c", "d"], modo: "degrade", familia: "ceu" },
  aurora: { nome: "Neon tropical", cores: ["a", "3", "9", "5"], modo: "degrade", familia: "ceu" },
  crepusculo: { nome: "Crepúsculo", cores: ["9", "5", "d", "c"], modo: "degrade", familia: "ceu" },
  noiteestrelada: { nome: "Noite estrelada", cores: ["1", "9", "f"], modo: "degrade", familia: "ceu" },
  eclipse: { nome: "Eclipse", cores: ["8", "7", "g"], modo: "degrade", familia: "ceu" },
  // ---- fogo e terra
  lava: { nome: "Lava", cores: ["e", "6", "c", "4"], modo: "degrade", familia: "fogo" },
  outono: { nome: "Outono", cores: ["g", "6", "4", "8"], modo: "degrade", familia: "fogo" },
  ouro: { nome: "Ouro", cores: ["g", "e", "6"], modo: "degrade", familia: "fogo" },
  areia: { nome: "Duna", cores: ["f", "6", "8"], modo: "degrade", familia: "fogo" },
  girassol: { nome: "Girassol", cores: ["e", "6", "2"], modo: "degrade", familia: "fogo" },
  // ---- água e gelo
  oceano: { nome: "Oceano", cores: ["b", "3", "9"], modo: "degrade", familia: "agua" },
  gelo: { nome: "Gelo", cores: ["f", "b"], modo: "degrade", familia: "agua" },
  lagoa: { nome: "Lagoa", cores: ["3", "b", "a"], modo: "degrade", familia: "agua" },
  nevoa: { nome: "Névoa", cores: ["f", "7", "8"], modo: "degrade", familia: "agua" },
  // ---- flores e natureza
  sakura: { nome: "Sakura", cores: ["f", "d", "5"], modo: "degrade", familia: "natureza" },
  floresta: { nome: "Floresta", cores: ["a", "2"], modo: "degrade", familia: "natureza" },
  lotus: { nome: "Lótus azul", cores: ["f", "b", "9"], modo: "degrade", familia: "natureza" },
  melancia: { nome: "Melancia", cores: ["c", "f", "a", "2"], modo: "degrade", familia: "natureza" },
  limao: { nome: "Limão", cores: ["a", "e"], modo: "degrade", familia: "natureza" },
  // ---- doces e pastéis
  algodaodoce: { nome: "Algodão-doce", cores: ["d", "f", "b"], modo: "degrade", familia: "doces" },
  menta: { nome: "Menta", cores: ["a", "f", "b"], modo: "degrade", familia: "doces" },
  cereja: { nome: "Cereja", cores: ["4", "c", "d"], modo: "degrade", familia: "doces" },
  pessego: { nome: "Pêssego", cores: ["6", "d", "f"], modo: "degrade", familia: "doces" },
  lavanda: { nome: "Lavanda", cores: ["9", "5", "f"], modo: "degrade", familia: "doces" },
  // ---- especiais
  arcoiris: { nome: "Arco-íris", cores: ["c", "6", "e", "a", "b", "9", "d"], modo: "ciclo", familia: "especial" },
  // ---- escondidos: continuam valendo para quem já tem, mas não aparecem nas listas (eram quase iguais a outro)
  ametista: { nome: "Ametista", cores: ["d", "5"], modo: "degrade", oculto: true },
  lunar: { nome: "Lunar", cores: ["f", "7", "b"], modo: "degrade", oculto: true },
  brasa: { nome: "Brasa", cores: ["6", "c", "4"], modo: "degrade", oculto: true },
  // ---- animados (Kitsune nível 20; dono usa quando quiser)
  chamaviva: { nome: "Chama viva", cores: ["e", "6", "c", "4", "c", "6"], modo: "onda", grupo: "animado", familia: "magia" },
  eletrico: { nome: "Elétrico", cores: ["e", "f", "b", "9", "b", "f"], modo: "onda", grupo: "animado", familia: "magia" },
  pocao: { nome: "Poção mágica", cores: ["5", "d", "a", "2", "a", "d"], modo: "onda", grupo: "animado", familia: "magia" },
  gosma: { nome: "Gosma tóxica", cores: ["5", "2", "a", "5", "2", "a"], modo: "onda", grupo: "animado", familia: "magia" },
  retroneon: { nome: "Retrô neon", cores: ["d", "5", "d", "b", "9", "b"], modo: "onda", grupo: "animado", familia: "magia" },
  fogos: { nome: "Fogos de artifício", cores: ["c", "e", "b", "a", "d", "f"], modo: "onda", grupo: "animado", familia: "especial" },
  batida: { nome: "Batida de coração", cores: ["c", "d", "c", "4", "c", "f"], modo: "onda", grupo: "animado", familia: "especial" },
  ondadomar: { nome: "Onda do mar", cores: ["f", "b", "3", "9", "3", "b"], modo: "onda", grupo: "animado", familia: "agua" },
  nevasca: { nome: "Nevasca", cores: ["f", "f", "b", "f", "7", "f"], modo: "onda", grupo: "animado", familia: "agua" },
  auroraboreal: { nome: "Aurora boreal", cores: ["a", "b", "9", "d", "9", "b"], modo: "onda", grupo: "animado", familia: "ceu" },
  galaxia: { nome: "Galáxia", cores: ["5", "d", "9", "3", "9", "d"], modo: "onda", grupo: "animado", familia: "ceu" },
  estrelacadente: { nome: "Estrela cadente", cores: ["f", "e", "6", "8", "8", "8"], modo: "onda", grupo: "animado", familia: "ceu" },
  cinzas: { nome: "Cinzas e brasas", cores: ["8", "7", "8", "4", "8", "c"], modo: "onda", grupo: "animado", familia: "ceu" },
  petalas: { nome: "Pétalas ao vento", cores: ["f", "d", "5", "d", "f", "d"], modo: "onda", grupo: "animado", familia: "natureza" },
  vagalume: { nome: "Vaga-lume", cores: ["2", "a", "e", "f", "e", "a"], modo: "onda", grupo: "animado", familia: "natureza" },
  borboleta: { nome: "Borboleta", cores: ["b", "9", "5", "d", "f", "e"], modo: "onda", grupo: "animado", familia: "natureza" },
  // ---- do Booster (quem impulsiona o servidor; animados, sem nível): dois para o nome e dois para a tag do clã
  brilhoametista: { nome: "Brilho Ametista", cores: ["5", "9", "d", "5", "d", "f"], modo: "onda", grupo: "booster", familia: "especial" },
  brilhorose: { nome: "Brilho Rosé", cores: ["d", "f", "d", "d", "5", "d"], modo: "onda", grupo: "booster", familia: "especial" },
  claametista: { nome: "Clã Ametista", cores: ["5", "d", "5", "9", "5", "d"], modo: "onda", grupo: "booster", familia: "especial" },
  clarose: { nome: "Clã Rosé", cores: ["d", "5", "d", "f", "d", "c"], modo: "onda", grupo: "booster", familia: "especial" },
  brilhomiku: { nome: "Brilho MikuDayo", cores: ["3", "b", "f", "b", "3", "9"], modo: "onda", grupo: "booster", familia: "especial" },
  brilhobocchi: { nome: "Brilho Bocchi", cores: ["d", "f", "d", "b", "d", "e"], modo: "onda", grupo: "booster", familia: "especial" },
  brilhoknt: { nome: "Brilho KNT", cores: ["6", "e", "6", "9", "6", "f"], modo: "onda", grupo: "booster", familia: "especial" },
  clamiku: { nome: "Clã MikuDayo", cores: ["b", "3", "b", "f", "3", "b"], modo: "onda", grupo: "booster", familia: "especial" },
  clabocchi: { nome: "Clã Bocchi", cores: ["d", "e", "d", "b", "f", "d"], modo: "onda", grupo: "booster", familia: "especial" },
  claknt: { nome: "Clã KNT", cores: ["6", "e", "9", "6", "f", "e"], modo: "onda", grupo: "booster", familia: "especial" },
  // pinceladas da cor da MENSAGEM do Booster (turquesa da Miku e rosa da Bocchi); só o chat usa, por isso ficam fora das listas
  msgmiku: { nome: "Mensagem MikuDayo", cores: ["b", "f", "3", "b", "9", "3", "b", "f"], modo: "onda", grupo: "booster", oculto: true },
  msgbocchi: { nome: "Mensagem Bocchi", cores: ["d", "f", "d", "b", "d", "e", "d", "f"], modo: "onda", grupo: "booster", oculto: true },
  // ---- do Evento de inauguração: do branco ao azul
  inauguracao: { nome: "Céu da inauguração", cores: ["f", "b", "3", "9"], modo: "degrade", grupo: "evento", familia: "especial" },
});

/**
 * @param {unknown} id
 * @returns {id is string} se é um tema que existe
 */
export function temaValido(id) {
  return typeof id === "string" && Object.prototype.hasOwnProperty.call(TEMAS_COR, id);
}

/**
 * Temas de um grupo, sem os ocultos: "comum" (sem grupo), "animado" ou "evento".
 * @param {"comum" | "animado" | "evento" | "booster"} grupo
 * @returns {[string, Readonly<TemaCor>][]}
 */
export function temasDoGrupo(grupo) {
  return Object.entries(TEMAS_COR).filter(([, t]) => !t.oculto && (t.grupo ?? "comum") === grupo);
}

/**
 * Temas de um grupo separados por família, na ordem de FAMILIAS (para os menus mostrarem um cabeçalho por família).
 * @param {"comum" | "animado" | "evento" | "booster"} grupo
 * @returns {{ familia: string, nome: string, temas: [string, Readonly<TemaCor>][] }[]}
 */
export function temasPorFamilia(grupo) {
  const todos = temasDoGrupo(grupo);
  return Object.entries(FAMILIAS)
    .map(([familia, nome]) => ({ familia, nome, temas: todos.filter(([, t]) => t.familia === familia) }))
    .filter((f) => f.temas.length > 0);
}

/**
 * Pinta o texto com o tema (sem §r no fim). Tema desconhecido: devolve undefined.
 * Temas "onda" andam: a cor da letra i é a (i + fase) do ciclo; fase 0 = parado.
 * @param {string} texto
 * @param {string} temaId
 * @param {number} [fase]
 * @returns {string | undefined}
 */
export function pintar(texto, temaId, fase = 0) {
  if (!temaValido(temaId)) return undefined;
  const { cores, modo } = TEMAS_COR[temaId];
  const letras = [...texto];
  let saida = "";
  let anterior = "";
  letras.forEach((letra, i) => {
    const cor =
      modo === "onda"
        ? cores[(((i + Math.floor(fase)) % cores.length) + cores.length) % cores.length]
        : modo === "ciclo"
          ? cores[i % cores.length]
          : cores[Math.min(cores.length - 1, Math.floor((i * cores.length) / letras.length))];
    if (cor !== anterior) saida += `§${cor}`;
    anterior = cor;
    saida += letra;
  });
  return saida;
}
