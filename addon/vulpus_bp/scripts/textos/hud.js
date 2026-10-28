// @ts-check
// Linhas do scoreboard lateral (o título VULPUS é imagem do RP e não vai aqui).
import { formatarNumero, limitar } from "../core/util.js";
import { barra, G, glyph } from "../glyphs.js";

/** @typedef {import("../sistemas/niveis.js").Rank} Rank */
/** @typedef {import("../sistemas/identidade.js").InfoCargo} InfoCargo */

/**
 * @typedef {object} InfoSidebar
 * @property {string | null} nome  nome já pintado (só com apelido ou tema Kitsune; null = sem a linha)
 * @property {{ emblema: string, tag: string, nome: string } | null} cla  tag já pintada; null = sem a linha
 * @property {{ ativa: boolean, nossos: number, deles: number, tagDeles: string, minutos: number } | null} guerra
 * @property {import("../sistemas/ctf.js").InfoCtf | null} ctf  bandeiras (só em guerra ativa com elas)
 * @property {number} cabeca  recompensa da Caçada na cabeça de quem vê (0 = sem a linha)
 * @property {string | null} [minigame]  linha pronta do minigame (Spleef: fila ou partida); null/ausente = sem a linha
 * @property {Rank} rank
 * @property {InfoCargo | null} cargo  Admin, Staff ou Helper; null = sem cargo
 * @property {boolean} kitsune  selo Kitsune
 * @property {number} nivel
 * @property {number} fracao  progresso no nível, 0..1
 * @property {number} caudas
 * @property {number} mudanca  ganho (ou perda) recente de Caudas; 0 = nada em destaque
 * @property {number} online
 * @property {string[]} [durabilidade]  linhas de durabilidade (as que o jogador escolheu); ausente = sem elas
 * @property {string[]} [era]  linhas da Era (sistemas/eras_hud.js): 0, 1 ou 2; ausente = sem a linha
 * @property {number} [x]  ausente (modo Staff) = sem a linha de posição
 * @property {number} [y]
 * @property {number} [z]
 * @property {string} direcao  "N", "NE"...
 * @property {boolean} [modoStaff]  em modo Staff: mostra o aviso do modo e esconde a posição
 */

/**
 * "+5" verde ou "-5" vermelho; vazio sem mudança.
 * @param {number} mudanca
 */
const DESTAQUE = (mudanca) =>
  mudanca > 0 ? ` §a+${formatarNumero(mudanca)}` : mudanca < 0 ? ` §c${formatarNumero(mudanca)}` : "";

/**
 * Selo Kitsune no fim da primeira linha; vazio sem ele.
 * @param {boolean} kitsune
 */
const KITSUNE = (kitsune) => (kitsune ? ` ${glyph(G.KITSUNE)}` : "");

/** Nome do clã cortado para a linha caber em 28 caracteres visíveis. */
const NOME_CLA_MAX = 16;

/**
 * Linha do clã: emblema, [TAG] e o nome (cortado).
 * @param {{ emblema: string, tag: string, nome: string }} cla
 */
const LINHA_CLA = (cla) =>
  `${glyph(cla.emblema)} §8[${cla.tag}§8] §f${[...cla.nome].length > NOME_CLA_MAX ? `${[...cla.nome].slice(0, NOME_CLA_MAX - 2).join("")}..` : cla.nome}`;

/**
 * Linha da guerra: placar quando valendo, ou quanto falta para começar.
 * @param {{ ativa: boolean, nossos: number, deles: number, tagDeles: string, minutos: number }} g
 */
const LINHA_GUERRA = (g) =>
  g.ativa
    ? `${glyph(G.GUERRA)} §cGUERRA §f${g.nossos} §7x §f${g.deles} §8[§7${g.tagDeles}§8]`
    : `${glyph(G.GUERRA)} §eGuerra em ${g.minutos}min §8[§7${g.tagDeles}§8]`;

/**
 * Nome cortado com ".." para caber na linha.
 * @param {string} nome
 * @param {number} max
 */
const CORTAR = (nome, max) => ([...nome].length > max ? `${[...nome].slice(0, max - 2).join("")}..` : nome);

/**
 * Estado curto de uma bandeira. nossa = a do próprio clã (roubada é ruim); senão, a inimiga (com a gente é bom).
 * @param {import("../sistemas/ctf.js").ResumoBandeira} b
 * @param {boolean} nossa
 * @param {number} max  letras do nome de quem leva
 */
const ESTADO_BANDEIRA = (b, nossa, max) => {
  if (b.estado === "roubada") return `${nossa ? "§c" : "§a"}com ${CORTAR(b.quem ?? "?", max)}`;
  if (b.estado === "caida") return `§ecaída ${b.segundos ?? 0}s`;
  if (b.estado === "recarga") return `§7recarga ${b.segundos ?? 0}s`;
  return nossa ? "§aem casa" : "§fem casa";
};

/**
 * Linhas das bandeiras: a nossa e a inimiga, com a distância e a direção (N, NE, L...) até ela.
 * @param {import("../sistemas/ctf.js").InfoCtf} c
 */
const LINHAS_CTF = (c) => {
  const rumo = c.deles.longe ? "§8longe" : `§f${formatarNumero(c.deles.distancia)}m §7${c.deles.direcao}`;
  return [
    `${glyph(G.BANDEIRA)} §7Nossa: ${ESTADO_BANDEIRA(c.nossa, true, 12)}`,
    c.deles.levando
      ? `${glyph(G.BANDEIRA)} §8[§7${c.deles.tag}§8] §aleve p/ casa ${rumo}`
      : `${glyph(G.BANDEIRA)} §8[§7${c.deles.tag}§8] ${ESTADO_BANDEIRA(c.deles, false, 8)} ${rumo}`,
  ];
};

/**
 * Linha da Caçada: quanto vale a própria cabeça.
 * @param {number} valor
 */
const LINHA_CABECA = (valor) => `${glyph(G.CAVEIRA)} §cSua cabeça vale §6${formatarNumero(valor)}`;

/** A linha de posição e direção (o loop da sidebar a reconhece para espaçar os envios quando só ela muda). */
export const LINHA_LOCAL = (/** @type {number} */ x, /** @type {number} */ y, /** @type {number} */ z, /** @type {string} */ direcao) =>
  `${glyph(G.LOCAL)} §f${Math.floor(x)} ${Math.floor(y)} ${Math.floor(z)} §7${direcao}`;

/**
 * Sidebar de quem está num minigame: as linhas do jogo (já com cor, até 28 caracteres visíveis) e as Caudas embaixo.
 * @param {string[]} linhas
 * @param {number} caudas
 * @param {number} mudanca
 */
export const LINHAS_MINIGAME = (linhas, caudas, mudanca) => [...linhas.slice(0, 13), `${glyph(G.CAUDAS)} §6${formatarNumero(caudas)}${DESTAQUE(mudanca)}`];

/**
 * @typedef {object} InfoEcos
 * @property {string} area  nome da área atual ("" = passagem entre áreas)
 * @property {number | null} restanteMs  quanto falta para a janela fechar; null = janela fechada (staff testando)
 * @property {number} fragmentos  fragmentos ganhos (progresso)
 * @property {number} totalFragmentos
 * @property {number} bolsa  fragmentos no inventário agora
 * @property {number} objetivos  concluídos
 * @property {number} totalObjetivos
 */

/**
 * "3h 12min" ou "12min" (arredonda para cima: só chega a 0 quando fecha).
 * @param {number} ms
 */
export const TEMPO_RESTANTE = (ms) => {
  const min = Math.ceil(ms / 60000);
  if (min < 1) return "<1min";
  return min >= 60 ? `${Math.floor(min / 60)}h ${String(min % 60).padStart(2, "0")}min` : `${min}min`;
};

/**
 * Sidebar de quem está na dimensão do Ecos dos Ausentes (azul-noite, violeta e pérola; até 28 caracteres visíveis por linha).
 * @param {InfoEcos} e
 * @param {{ nivel: number, caudas: number, mudanca: number, online: number }} g
 */
export const LINHAS_ECOS = (e, g) => [
  "§9✦ §3§lECOS DOS AUSENTES",
  `§d✦ §7${e.area || "Passagem"}`,
  `${glyph(G.TEMPO)} §7Janela §f${e.restanteMs === null ? "fechada" : TEMPO_RESTANTE(e.restanteMs)}`,
  `§b✦ §7Fragmentos §f${e.fragmentos}§7/${e.totalFragmentos}`,
  ...(e.bolsa > 0 ? [`§8  na bolsa §f${e.bolsa}`] : []),
  `§d✦ §7Objetivos §f${e.objetivos}§7/${e.totalObjetivos}`,
  `${glyph(G.CAUDAS)} §6${formatarNumero(g.caudas)}${DESTAQUE(g.mudanca)}`,
  `§7Nv §f${formatarNumero(g.nivel)} §8• ${glyph(G.ONLINE)} §f${formatarNumero(g.online)}`,
];

/**
 * As linhas da sidebar (até 28 caracteres visíveis cada): 6 fixas, mais nome Kitsune e cargo em cima, a
 * cabeça a prêmio depois das Caudas, o minigame depois do online e clã, guerra e bandeiras embaixo (até 14; o label do
 * RP cabe 16).
 * @param {InfoSidebar} info
 * @returns {string[]}
 */
export const LINHAS = ({ nome, cla, guerra, ctf, cabeca, minigame, durabilidade, era, rank, cargo, kitsune, nivel, fracao, caudas, mudanca, online, x, y, z, direcao, modoStaff }) => [
  ...(nome ? [nome] : []),
  ...(cargo ? [`${glyph(cargo.glyph)} ${cargo.cor}${cargo.nome}${KITSUNE(kitsune)}`] : []),
  ...(modoStaff ? ["§9✦ §fMODO STAFF"] : []),
  `${glyph(rank.glyph)} ${rank.cor}${rank.nome}${cargo ? "" : KITSUNE(kitsune)}`,
  `§7Nível §f${formatarNumero(nivel)} §8• §7${Math.floor(limitar(fracao, 0, 1) * 100)}%`,
  barra(fracao, 10),
  `${glyph(G.CAUDAS)} §6${formatarNumero(caudas)}${DESTAQUE(mudanca)}`,
  ...(cabeca > 0 ? [LINHA_CABECA(cabeca)] : []),
  `${glyph(G.ONLINE)} §f${formatarNumero(online)} §7online`,
  ...(era ?? []),
  ...(minigame ? [minigame] : []),
  ...(durabilidade ?? []),
  ...(typeof x === "number" && typeof y === "number" && typeof z === "number" ? [LINHA_LOCAL(x, y, z, direcao)] : []),
  ...(cla ? [LINHA_CLA(cla)] : []),
  ...(guerra ? [LINHA_GUERRA(guerra)] : []),
  ...(ctf ? LINHAS_CTF(ctf) : []),
];
