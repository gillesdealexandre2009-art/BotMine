// @ts-check
// Emojis do servidor do Discord como glyphs do RP (font/glyph_E4.png). Arquivo GERADO por tools/emojis_mc.py: não edite à mão.
// Sem a folha gerada, a tabela fica vazia e ":nome:" continua como texto (nada quebra).

/** @type {Readonly<Record<string, string>>} nome (minúsculo) → caractere do glyph */
export const EMOJIS = Object.freeze({
  "emoji_10": "\uE400",
  "emoji_11": "\uE401",
  "emoji_12": "\uE402",
  "emoji_14": "\uE403",
  "emoji_16": "\uE404",
  "emoji_17": "\uE405",
  "emoji_18": "\uE406",
  "emoji_19": "\uE407",
  "emoji_2": "\uE408",
  "emoji_22": "\uE409",
  "emoji_26": "\uE40A",
  "emoji_27": "\uE40B",
  "emoji_29": "\uE40C",
  "emoji_3": "\uE40D",
  "emoji_30": "\uE40E",
  "emoji_32": "\uE40F",
  "emoji_34": "\uE410",
  "emoji_35": "\uE411",
  "emoji_37": "\uE412",
  "emoji_39": "\uE413",
  "emoji_4": "\uE414",
  "emoji_41": "\uE415",
  "emoji_43": "\uE416",
  "emoji_44": "\uE417",
  "emoji_46": "\uE418",
  "emoji_47": "\uE419",
  "emoji_48": "\uE41A",
  "emoji_49": "\uE41B",
  "emoji_5": "\uE41C",
  "emoji_50": "\uE41D",
  "emoji_6": "\uE41E",
  "emoji_7": "\uE41F",
  "emoji_8": "\uE420",
  "emoji_9": "\uE421",
  "emoji_13": "\uE422",
  "emoji_15": "\uE423",
  "emoji_21": "\uE424",
  "emoji_24": "\uE425",
  "emoji_25": "\uE426",
  "emoji_31": "\uE427",
  "emoji_38": "\uE428",
  "emoji_40": "\uE429",
  "emoji_51": "\uE42A",
  "kidilia": "\uE42B",
});

import { PADRAO } from "./emojis_padrao.js";

const UNICODE = new RegExp(`(${Object.keys(PADRAO).sort((a, b) => b.length - a.length).join("|")})\uFE0F?`, "gu");
const VOLTA_SERVIDOR = Object.freeze(Object.fromEntries(Object.entries(EMOJIS).map(([nome, g]) => [g, `:${nome}:`])));
const VOLTA_PADRAO = Object.freeze(Object.fromEntries(Object.entries(PADRAO).map(([e, g]) => [g, e])));

/**
 * Troca ":nome:" (emoji do servidor) e o emoji do teclado (😀) pelo glyph e volta para a cor do texto depois de cada um.
 * @param {string} texto @param {string} [corDepois]
 */
export function comEmojis(texto, corDepois = "§f") {
  let t = texto;
  if (t.includes(":")) {
    t = t.replace(/:([a-z0-9_]{2,32}):/gi, (tudo, nome) => {
      const g = EMOJIS[String(nome).toLowerCase()];
      return g ? `§f${g}§r${corDepois}` : tudo;
    });
  }
  return t.replace(UNICODE, (tudo, e) => (PADRAO[e] ? `§f${PADRAO[e]}§r${corDepois}` : tudo));
}

/**
 * O contrário, para mandar ao Discord: o glyph do servidor volta a ser ":nome:" e o do teclado volta a ser o emoji.
 * @param {string} texto
 */
export function semEmojis(texto) {
  return texto.replace(/[\uE400-\uE5FF]/g, (g) => VOLTA_SERVIDOR[g] ?? VOLTA_PADRAO[g] ?? "");
}
