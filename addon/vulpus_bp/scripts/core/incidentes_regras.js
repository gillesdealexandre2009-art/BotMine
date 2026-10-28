// @ts-check
// Regras puras dos incidentes (denúncias e detectores), sem nada do Minecraft: dá para testar em Node puro.
// Um incidente é INFORMAÇÃO PARA INVESTIGAR, não prova. Nada aqui pune.

export const CATEGORIAS_DENUNCIA = Object.freeze([
  ["xray", "Suspeita de X-ray"],
  ["dupe", "Suspeita de dupe ou exploração de bug"],
  ["cheat", "Uso de cheats ou ferramentas externas"],
  ["conduta", "Comportamento inadequado"],
  ["abuso", "Abuso ou exploração de falhas"],
  ["outra", "Outra situação"],
]);

export const LIMITE_DESCRICAO = 300;
export const MINIMO_DESCRICAO = 10;

/**
 * Texto seguro para enviar ao bot: sem códigos § do jogo, sem caracteres de controle ou de inversão de texto, espaços colapsados, cortado.
 * (O bot limpa de novo: o jogo nunca é a única barreira.)
 * @param {unknown} texto
 * @param {number} max
 */
export function limparTexto(texto, max) {
  if (typeof texto !== "string") return "";
  return texto
    .replace(/§./g, "")
    .replace(/[\u0000-\u0008\u000b-\u001f\u007f​-‏‪-‮⁦-⁩]/g, "")
    .replace(/\s+/g, " ")
    .trim()
    .slice(0, max);
}

/**
 * Arredonda uma coordenada para o múltiplo de `passo` (localização APROXIMADA de quem denuncia: nunca a posição exata).
 * @param {number} n
 * @param {number} [passo]
 */
export const aproximar = (n, passo = 16) => Math.round(n / passo) * passo;

/**
 * Valida o que o jogador preencheu na denúncia (antes de enviar).
 * @param {{ categoria: string, descricao: string }} d
 * @returns {{ ok: true, descricao: string } | { ok: false, motivo: "categoria" | "curta" }}
 */
export function validarDenuncia({ categoria, descricao }) {
  if (!CATEGORIAS_DENUNCIA.some(([chave]) => chave === categoria)) return { ok: false, motivo: "categoria" };
  const limpa = limparTexto(descricao, LIMITE_DESCRICAO);
  if (limpa.length < MINIMO_DESCRICAO) return { ok: false, motivo: "curta" };
  return { ok: true, descricao: limpa };
}

/**
 * Chave de um bloco, para lembrar o que o próprio jogador já quebrou.
 * @param {number} x @param {number} y @param {number} z
 */
export const chaveBloco = (x, y, z) => `${Math.floor(x)},${Math.floor(y)},${Math.floor(z)}`;

/**
 * Nível de um alerta de X-ray. Duas evidências independentes (proporção de minérios raros E minérios sem ar natural ao lado) valem mais que uma:
 * "padrao"; uma só: "indicio"; nenhuma: null. Nunca devolve "confirmada" (só a equipe confirma).
 * @param {{ blocos: number, minerios: number, ocultos: number }} tot
 * @param {{ minMinerios: number, pct: number, minBlocos: number, minOcultos: number, pctOcultos: number }} lim
 * @returns {"indicio" | "padrao" | null}
 */
export function nivelXray(tot, lim) {
  const proporcao = tot.minerios >= lim.minMinerios && tot.blocos >= lim.minBlocos && (tot.minerios / tot.blocos) * 100 >= lim.pct;
  const ocultos = tot.ocultos >= lim.minOcultos && tot.minerios > 0 && (tot.ocultos / tot.minerios) * 100 >= lim.pctOcultos;
  if (proporcao && ocultos) return "padrao";
  return proporcao || ocultos ? "indicio" : null;
}

/**
 * Grupo do alerta (alertas repetidos do mesmo jogador no mesmo dia viram um incidente só).
 * @param {string} detector  "xray", "dupe_ilegal"...
 * @param {string} jogadorId
 * @param {number} agoraMs
 */
export function grupoDoAlerta(detector, jogadorId, agoraMs) {
  const dia = new Date(agoraMs - 3 * 3600000).toISOString().slice(0, 10); // dia de Brasília
  return `${detector}:${String(jogadorId).replace(/[^A-Za-z0-9_\-.]/g, "").slice(0, 40)}:${dia}`;
}

/**
 * Célula de 16x16 blocos de uma região (agrupa alertas do mesmo lugar).
 * @param {string} dim @param {number} x @param {number} z
 */
export const celula = (dim, x, z) => `${dim.replace(/[^a-z0-9_]/g, "")}|${Math.floor(x / 16)}|${Math.floor(z / 16)}`;
