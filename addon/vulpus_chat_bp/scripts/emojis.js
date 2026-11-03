// @ts-check
// Emojis do servidor do Discord como glyphs do RP (font/glyph_E4.png). Arquivo GERADO por tools/emojis_mc.py: não edite à mão.
// Sem a folha gerada, a tabela fica vazia e ":nome:" continua como texto (nada quebra).

/** @type {Readonly<Record<string, string>>} nome (minúsculo) → caractere do glyph */
export const EMOJIS = Object.freeze({});

/**
 * Troca ":nome:" pelo glyph do emoji (só nomes da tabela) e volta para a cor do texto depois de cada um.
 * @param {string} texto @param {string} [corDepois]
 */
export function comEmojis(texto, corDepois = "§f") {
  if (!texto.includes(":")) return texto;
  return texto.replace(/:([a-z0-9_]{2,32}):/gi, (tudo, nome) => {
    const g = EMOJIS[String(nome).toLowerCase()];
    return g ? `§f${g}§r${corDepois}` : tudo;
  });
}
