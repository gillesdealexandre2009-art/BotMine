// @ts-check
// Textos da primeira entrada, do retorno e do item do menu.
import { G, glyph } from "../glyphs.js";

export const TITULO_PRIMEIRA = "§6Vulpus";
/** @param {string} nome */
export const SUBTITULO_PRIMEIRA = (nome) => `§fQue bom te ver na toca, §e${nome}§f!`;
/** @param {string} nome */
export const CHAT_PRIMEIRA = (nome) =>
  `${glyph(G.TITULO)}\nOi, §e${nome}§r! Eu sou a Kiza, a raposa que cuida desta toca. ` +
  "Use o §6Menu do Vulpus§r no seu inventário (ou §e/vulpus:menu§r) para ver tudo o que dá para fazer.";
/** @param {string} nome */
export const BARRA_RETORNO = (nome) => `§6Que bom te ver de novo, §e${nome}§6!`;

/** Aviso no chat quando alguém entra pela primeira vez. @param {string} nome */
export const ANUNCIO_NOVO = (nome) => `§6§l🦊 §r§e${nome}§f chegou pela primeira vez na toca! §7Dê as boas-vindas no chat.`;
/** @param {number} caudas */
export const DICA_CUMPRIMENTO = (caudas) => (caudas > 0 ? ` §6(os primeiros a cumprimentar ganham ${caudas} Caudas)` : "");
/** @param {string} nome @param {number} caudas */
export const CUMPRIMENTOU = (nome, caudas) => `§a+${caudas} Caudas §7por dar as boas-vindas a §f${nome}§7!`;
export const KIT_ENTREGUE = "§6Kit de começo§f: pão, tochas e ferramentas de pedra. Boa sorte na toca!";
export const KIT_CHAO = "§eSeu inventário encheu: parte do kit caiu no chão.";

// ── Teste do painel do dono (simula a chegada de um jogador novo sem mexer em nada)
export const BOTAO_TESTE = "Testar chegada de jogador novo";
export const TESTE_INICIO = "§d[Teste]§f Simulando a chegada de um jogador novo. §7Só você vê, nada é entregue e nenhum dado muda.";
/** @param {string} nome */
export const TESTE_ANUNCIO = (nome) => `§d[Teste]§f Os outros veem no chat:\n${ANUNCIO_NOVO(nome)}`;
/** @param {string} lista */
export const TESTE_KIT = (lista) => `§d[Teste]§f O kit de começo teria: §e${lista}§f. §7(não entreguei nada)`;
/** @param {string} nome @param {number} caudas */
export const TESTE_CUMPRIMENTO = (nome, caudas) => `§d[Teste]§f Quem cumprimentasse veria:\n${CUMPRIMENTOU(nome, caudas)}`;
export const TESTE_FIM = "§d[Teste]§f Fim da simulação. Nada do jogo atual foi alterado.";

export const LORE_ITEM = "§7Use para abrir o menu";
export const ITEM_ENTREGUE = "Coloquei o §6Menu do Vulpus§r no seu inventário.";
export const ITEM_JA_TEM = "Você já tem o §6Menu do Vulpus§r. Dá uma olhadinha no inventário!";
export const ITEM_SEM_ESPACO = "Seu inventário está lotado! Abre um espacinho e usa §e/vulpus:item§c.";
export const DESC_ITEM = "Devolve o item do menu, se você não tiver";
