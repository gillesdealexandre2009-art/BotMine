// @ts-check
// Textos do THE THREE CROWNS (Monarquia Dimensional) dentro do jogo. Mexa aqui para mudar qualquer frase.
// NUNCA usar o caractere de coroa do Unicode nem outros símbolos fora do alfabeto: o Minecraft não os desenha (só texto, § e os glyphs do pack).
import { G, glyph } from "../glyphs.js";

export const DESC_KING = "THE THREE CROWNS: quem reina em cada dimensão. Use: king, king top ou king historico";
export const SUBTITULO = "Three dimensions. Three rulers. One world.";

/** Os três tronos: nome, cor, glyph da coroa e nome da coroa. */
export const DIMENSOES = Object.freeze([
  { id: "overworld", letra: "o", mc: "minecraft:overworld", nome: "Overworld", cor: "§a", glyph: G.CORONA_VERDE, coroa: "Verdant Regalia", particula: "minecraft:villager_happy" },
  { id: "nether", letra: "n", mc: "minecraft:nether", nome: "Nether", cor: "§c", glyph: G.CORONA_RUBI, coroa: "Infernal Sovereign", particula: "minecraft:basic_flame_particle" },
  { id: "end", letra: "e", mc: "minecraft:the_end", nome: "The End", cor: "§d", glyph: G.CORONA_VAZIO, coroa: "Void Emperor", particula: "minecraft:endrod" },
]);

/** @param {string} codigo */
const G_ = (codigo) => glyph(codigo);

export const TITULO = `§6§lTHE THREE CROWNS`;
export const DESLIGADO = "§cO THE THREE CROWNS está desligado no momento.";
export const SEM_DADOS = "§7Ainda não recebi os reis do servidor. Tente de novo em alguns segundos.";
export const TRONO_VAZIO = "§7trono vazio";
export const COMO = "§7Mais tempo ativo numa dimensão = rei dela. Mate um rei (fora do time dele) e leve metade do tempo.";

/** @param {{ nome: string, cor: string, glyph: string }} d @param {string | null} rei @param {string} tempo */
export const LINHA_TRONO = (d, rei, tempo) => `${G_(d.glyph)} ${d.cor}§l${d.nome}§r §8» ${rei ? `§f${rei} §7· ${tempo} acumulados` : TRONO_VAZIO}`;

/** @param {{ nome: string, cor: string, glyph: string }} d */
export const TITULO_TOP = (d) => `${G_(d.glyph)} ${d.cor}§lTop 3 do ${d.nome}`;
/** @param {number} pos @param {string} nome @param {string} tempo */
export const LINHA_TOP = (pos, nome, tempo) => `§8${pos}. §f${nome} §7· ${tempo}`;
export const TOP_VAZIO = "§8ninguém ainda";

export const HISTORICO_TITULO = "§6§lÚltimos reinados";
export const HISTORICO_VAZIO = "§7Nenhum reinado encerrado ainda.";
/** @param {{ nome: string, cor: string }} d @param {string} nome @param {string} duracao */
export const LINHA_HISTORICO = (d, nome, duracao) => `${d.cor}${d.nome} §8» §f${nome} §7reinou por ${duracao}`;

/** @param {string} nomes */
export const VOCE_E_REI = (nomes) => `§e§lVocê é rei: §r${nomes}§7. Cuidado: quem te derrotar leva metade do seu tempo.`;
export const VOCE_NAO_E_REI = "§7Você ainda não é rei. Seja o mais ativo em uma dimensão para ganhar a coroa.";

/** Marca em cima do nome (nameTag) de quem é rei. @param {string} glifos @param {string} dimensoes */
export const MARCA_NOME = (glifos, dimensoes) => `${glifos} §6§lREI§r ${dimensoes}`;

/** @param {string} nome */
export const AVISO_ABATE = (nome) => `§7Você derrotou o rei §f${nome}§7!`;

/** Formata segundos como "2d 4h", "5h 12min" ou "8min". @param {number} s */
export function tempo(s) {
  const t = Math.max(0, Math.floor(s));
  const d = Math.floor(t / 86400);
  const h = Math.floor((t % 86400) / 3600);
  const m = Math.floor((t % 3600) / 60);
  if (d > 0) return `${d}d ${h}h`;
  if (h > 0) return `${h}h ${m}min`;
  return `${Math.max(1, m)}min`;
}
