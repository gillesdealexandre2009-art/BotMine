// @ts-check
// Montagem da linha do chat e saneamento da mensagem.
// Cópia própria das tabelas da spec (docs/spec/03_spec_fase2.md §4.2, §8.1 e §8.2) e dos temas de cor
// (vulpus_bp/scripts/cores.js, spec 04): packs não compartilham módulos. Mudou lá, mude aqui.

import { comEmojis, semEmojis } from "./emojis.js";

/** @typedef {import("./canal.js").Identidade} Identidade */

/** Códigos dos glyphs do RP usados no chat (tabela 4.2). */
const G = Object.freeze({
  BROTO: "\uE200", RAPOSA: "\uE201", FOLHA: "\uE202", LUA: "\uE203", BRILHO: "\uE204",
  ADMIN: "\uE205", STAFF: "\uE206", HELPER: "\uE207", KITSUNE: "\uE208",
  CAVEIRA: "\uE236",
  CORONA_VERDE: "\uE238", CORONA_RUBI: "\uE239", CORONA_VAZIO: "\uE23A",
});

/** THE THREE CROWNS: glyph da coroa de cada dimens\u00E3o (o = Overworld, n = Nether, e = End). Nunca o caractere de coroa Unicode: o Minecraft n\u00E3o o desenha. */
/** @type {Readonly<Record<string, string>>} */
const CORONA = Object.freeze({ o: G.CORONA_VERDE, n: G.CORONA_RUBI, e: G.CORONA_VAZIO });

/** Glyph do rank pelo índice (tabela 8.1): Filhote, Raposinha, Raposa Andarilha, Raposa Lunar, Raposa de Nove Caudas. */
const GLYPH_RANK = Object.freeze([G.BROTO, G.RAPOSA, G.FOLHA, G.LUA, G.BRILHO]);

/** Cargos pelo código do canal (tabela 8.2): 1 helper, 2 staff, 3 admin, 4 header helper, 5 header staff. */
/** @type {Readonly<Record<number, { glyph: string, cor: string }>>} */
const CARGOS = Object.freeze({
  1: { glyph: G.HELPER, cor: "§a" },
  2: { glyph: G.STAFF, cor: "§6" },
  3: { glyph: G.ADMIN, cor: "§c" },
  4: { glyph: G.HELPER, cor: "§2" },
  5: { glyph: G.STAFF, cor: "§e" },
});

/** Faixa de uso privado do BMP, onde moram os glyphs (ninguém falsifica selo pelo chat). */
const USO_PRIVADO = /[\uE000-\uF8FF]/g;
const QUEBRA_LINHA = /[\r\n]+/g;
/** Código de cor ou formatação digitado na mensagem (§ e a letra): ninguém pinta o próprio texto além do que o canal permite. */
const CODIGO_COR = /§.?/g;

/** Glyph com as cores originais. @param {string} codigo */
const glyph = (codigo) => `§f${codigo}§r`;

/** Temas de cor (cópia de cores.js do BP, só o que pinta). */
/** @type {Readonly<Record<string, { cores: string[], modo: "degrade" | "ciclo" | "onda" }>>} */
const TEMAS_COR = Object.freeze({
  rosa: { cores: ["d"], modo: "degrade" },
  ciano: { cores: ["b"], modo: "degrade" },
  verde: { cores: ["a"], modo: "degrade" },
  amarelo: { cores: ["e"], modo: "degrade" },
  vermelho: { cores: ["c"], modo: "degrade" },
  roxo: { cores: ["5"], modo: "degrade" },
  laranja: { cores: ["6"], modo: "degrade" },
  azulroyal: { cores: ["9"], modo: "degrade" },
  vinho: { cores: ["4"], modo: "degrade" },
  pordosol: { cores: ["e", "6", "c", "d"], modo: "degrade" },
  aurora: { cores: ["a", "3", "9", "5"], modo: "degrade" },
  crepusculo: { cores: ["9", "5", "d", "c"], modo: "degrade" },
  noiteestrelada: { cores: ["1", "9", "f"], modo: "degrade" },
  eclipse: { cores: ["8", "7", "g"], modo: "degrade" },
  lava: { cores: ["e", "6", "c", "4"], modo: "degrade" },
  outono: { cores: ["g", "6", "4", "8"], modo: "degrade" },
  ouro: { cores: ["g", "e", "6"], modo: "degrade" },
  areia: { cores: ["f", "6", "8"], modo: "degrade" },
  girassol: { cores: ["e", "6", "2"], modo: "degrade" },
  oceano: { cores: ["b", "3", "9"], modo: "degrade" },
  gelo: { cores: ["f", "b"], modo: "degrade" },
  lagoa: { cores: ["3", "b", "a"], modo: "degrade" },
  nevoa: { cores: ["f", "7", "8"], modo: "degrade" },
  sakura: { cores: ["f", "d", "5"], modo: "degrade" },
  floresta: { cores: ["a", "2"], modo: "degrade" },
  lotus: { cores: ["f", "b", "9"], modo: "degrade" },
  melancia: { cores: ["c", "f", "a", "2"], modo: "degrade" },
  limao: { cores: ["a", "e"], modo: "degrade" },
  algodaodoce: { cores: ["d", "f", "b"], modo: "degrade" },
  menta: { cores: ["a", "f", "b"], modo: "degrade" },
  cereja: { cores: ["4", "c", "d"], modo: "degrade" },
  pessego: { cores: ["6", "d", "f"], modo: "degrade" },
  lavanda: { cores: ["9", "5", "f"], modo: "degrade" },
  arcoiris: { cores: ["c", "6", "e", "a", "b", "9", "d"], modo: "ciclo" },
  ametista: { cores: ["d", "5"], modo: "degrade" },
  lunar: { cores: ["f", "7", "b"], modo: "degrade" },
  brasa: { cores: ["6", "c", "4"], modo: "degrade" },
  chamaviva: { cores: ["e", "6", "c", "4", "c", "6"], modo: "onda" },
  eletrico: { cores: ["e", "f", "b", "9", "b", "f"], modo: "onda" },
  pocao: { cores: ["5", "d", "a", "2", "a", "d"], modo: "onda" },
  gosma: { cores: ["5", "2", "a", "5", "2", "a"], modo: "onda" },
  retroneon: { cores: ["d", "5", "d", "b", "9", "b"], modo: "onda" },
  fogos: { cores: ["c", "e", "b", "a", "d", "f"], modo: "onda" },
  batida: { cores: ["c", "d", "c", "4", "c", "f"], modo: "onda" },
  ondadomar: { cores: ["f", "b", "3", "9", "3", "b"], modo: "onda" },
  nevasca: { cores: ["f", "f", "b", "f", "7", "f"], modo: "onda" },
  auroraboreal: { cores: ["a", "b", "9", "d", "9", "b"], modo: "onda" },
  galaxia: { cores: ["5", "d", "9", "3", "9", "d"], modo: "onda" },
  estrelacadente: { cores: ["f", "e", "6", "8", "8", "8"], modo: "onda" },
  cinzas: { cores: ["8", "7", "8", "4", "8", "c"], modo: "onda" },
  petalas: { cores: ["f", "d", "5", "d", "f", "d"], modo: "onda" },
  vagalume: { cores: ["2", "a", "e", "f", "e", "a"], modo: "onda" },
  borboleta: { cores: ["b", "9", "5", "d", "f", "e"], modo: "onda" },
  brilhoametista: { cores: ["5", "9", "d", "5", "d", "f"], modo: "onda" },
  brilhorose: { cores: ["d", "f", "d", "d", "5", "d"], modo: "onda" },
  claametista: { cores: ["5", "d", "5", "9", "5", "d"], modo: "onda" },
  clarose: { cores: ["d", "5", "d", "f", "d", "c"], modo: "onda" },
  brilhomiku: { cores: ["3", "b", "f", "b", "3", "9"], modo: "onda" },
  brilhobocchi: { cores: ["d", "f", "d", "b", "d", "e"], modo: "onda" },
  brilhoknt: { cores: ["6", "e", "6", "9", "6", "f"], modo: "onda" },
  clamiku: { cores: ["b", "3", "b", "f", "3", "b"], modo: "onda" },
  clabocchi: { cores: ["d", "e", "d", "b", "f", "d"], modo: "onda" },
  claknt: { cores: ["6", "e", "9", "6", "f", "e"], modo: "onda" },
  msgmiku: { cores: ["b", "f", "3", "b", "9", "3", "b", "f"], modo: "onda" },
  msgbocchi: { cores: ["d", "f", "d", "b", "d", "e", "d", "f"], modo: "onda" },
  inauguracao: { cores: ["f", "b", "3", "9"], modo: "degrade" },
});

/**
 * Pinta o texto com o tema (igual ao pintar() do BP). Tema desconhecido: undefined.
 * @param {string} texto
 * @param {string} temaId
 * @param {number} [fase]  só para temas "onda"
 * @returns {string | undefined}
 */
export function pintar(texto, temaId, fase = 0) {
  if (!Object.prototype.hasOwnProperty.call(TEMAS_COR, temaId)) return undefined;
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

/** Cores de mensagem em gradiente do Booster: o código guardado na tag ("x" = MikuDayo, "y" = Bocchi) vira um tema (nunca vai cru para o chat). */
export const GRADIENTE_MSG = Object.freeze({ x: "msgmiku", y: "msgbocchi" });

/**
 * Pinta só as letras do texto com o tema, sem mexer em códigos de cor (§x) nem nos glyphs dos emojis do servidor (área de uso privado).
 * @param {string} texto @param {string} temaId @param {number} [fase]
 */
export function pintarTexto(texto, temaId, fase = 0) {
  if (!Object.prototype.hasOwnProperty.call(TEMAS_COR, temaId)) return texto;
  const { cores } = TEMAS_COR[temaId];
  let saida = "";
  let anterior = "";
  let n = 0;
  const letras = [...texto];
  for (let i = 0; i < letras.length; i++) {
    const letra = letras[i];
    const codigo = letra.codePointAt(0) ?? 0;
    if (letra === "§" && i + 1 < letras.length) {
      saida += letra + letras[i + 1];
      i++;
      anterior = "";
      continue;
    }
    if (codigo >= 0xe000 && codigo <= 0xf8ff) {
      saida += letra;
      continue;
    }
    const cor = cores[(((n + Math.floor(fase)) % cores.length) + cores.length) % cores.length];
    if (letra !== " ") n++;
    if (cor !== anterior && letra !== " ") saida += `§${cor}`;
    if (letra !== " ") anterior = cor;
    saida += letra;
  }
  return saida;
}

/**
 * Valor curto da recompensa (cópia de curto() em vulpus_bp/scripts/textos/cacada.js): 950, "1,2k", "14k", "1,5M".
 * @param {number} n
 */
export function curto(n) {
  const v = Math.max(0, Math.floor(n));
  if (v < 1000) return String(v);
  const [divisor, sufixo] = v < 1_000_000 ? [1000, "k"] : [1_000_000, "M"];
  const x = v / divisor;
  const texto = x < 10 ? (Math.floor(x * 10) / 10).toFixed(1).replace(".", ",").replace(",0", "") : String(Math.floor(x));
  return texto + sufixo;
}

/**
 * Tira glyphs colados, códigos de cor (§) e quebras de linha. Devolve "" se não sobrou nada além de espaço.
 * @param {string} mensagem
 */
export function sanear(mensagem) {
  // o painel de emojis escreve o glyph na caixa: volta a ser emoji/":nome:" antes de limpar a faixa privada (senão a mensagem só de emoji sumia)
  const limpa = semEmojis(mensagem).replace(USO_PRIVADO, "").replace(CODIGO_COR, "").replace(QUEBRA_LINHA, " ");
  return limpa.trim() === "" ? "" : limpa;
}

/**
 * "{selo}[ {kitsune}] [§8[{caveira}§c{recompensa}§8] ][§8[{TAG}§8] ]{nome}§8 » §f{mensagem}" (spec 03 §10.2 + spec 04).
 * A recompensa (Caçada) só aparece com cabeça a prêmio.
 * O cargo substitui o rank no selo e pinta o nome; sem cargo, o nome fica branco. O apelido e o tema
 * Kitsune trocam o nome e a cor dele; a tag do clã vem com a cor (ou o tema) do clã. A cor da mensagem
 * (só Kitsune) é uma das 8 fixas do canal; o texto da mensagem não passa por nenhum código de cor.
 * @param {string} nome  nome da conta
 * @param {Identidade} identidade
 * @param {string} mensagem já saneada
 * @param {string} [marca]  prefixo da linha (ex.: "§8[§bLocal§8] " no chat local); "" = chat global
 */
export function montarLinha(nome, identidade, mensagem, marca = "") {
  const cargo = CARGOS[identidade.cargo];
  const selo = glyph(cargo ? cargo.glyph : GLYPH_RANK[identidade.rank]);
  const kitsune = (identidade.kitsune ? ` ${glyph(G.KITSUNE)}` : "") + (identidade.booster ? " §d✦§r" : ""); // ✦ rosa = Booster do servidor
  const corNome = cargo ? cargo.cor : "§f";
  const visivel = identidade.apelido || nome;
  const emojiNome = identidade.emoji ? `§f${identidade.emoji}§r ` : ""; // emoji que o Kitsune escolheu, antes do nome
  const nomeFinal = emojiNome + (pintar(visivel, identidade.tema, Math.floor(Date.now() / 250)) ?? corNome + visivel);
  const cla = identidade.cla
    ? `§8[${pintar(identidade.cla.tag, identidade.cla.tema, Math.floor(Date.now() / 250)) ?? `§${identidade.cla.cor}${identidade.cla.tag}`}§8] `
    : "";
  const gradienteMsg = /** @type {Record<string, string>} */ (GRADIENTE_MSG)[identidade.msgCor];
  const corMensagem = identidade.msgCor && !gradienteMsg ? `§${identidade.msgCor}` : "§f";
  const coroas = [...(identidade.reis ?? "")].map((d) => (CORONA[d] ? ` ${glyph(CORONA[d])}` : "")).join(""); // quem é rei de uma dimensão leva a coroa dela depois do selo
  const recompensa = identidade.recompensa > 0 ? `§8[${glyph(G.CAVEIRA)}§c${curto(identidade.recompensa)}§8] ` : "";
  // emojis do servidor (:nome:) viram glyph DEPOIS do saneamento: ninguém cola glyph à mão, só os da tabela gerada
  return `${marca}${selo}${kitsune}${coroas} ${recompensa}${cla}${nomeFinal}§8 » ${corMensagem}${gradienteMsg ? pintarTexto(comEmojis(mensagem, corMensagem), gradienteMsg, Math.floor(Date.now() / 250)) : comEmojis(mensagem, corMensagem)}`;
}
