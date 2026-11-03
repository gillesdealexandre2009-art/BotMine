// @ts-check
// Textos dos duelos rankeados.

export const TITULO = "Duelos";
export const CMD_DUELOS = "Duelos 1x1 rankeados e casuais, com kits e arenas próprias";
export const CMD_SAIR = "Sai da fila ou desiste do duelo atual";
export const CMD_CONSTRUIR = "(Dono) Constrói as arenas de duelo na dimensão própria";

export const MODOS = Object.freeze({ rankeado: "Rankeado", casual: "Casual" });

/** @param {string} divisao @param {number} elo @param {number} v @param {number} d @param {number} e @param {number} seq */
export const CORPO_MENU = (divisao, elo, v, d, e, seq) =>
  `${divisao} §7· §f${elo} ELO\n§aVitórias: §f${v}  §cDerrotas: §f${d}  §eEmpates: §f${e}` + (seq > 1 ? `\n§6Sequência de vitórias: §f${seq}` : "") +
  `\n\n§7Duelos 1x1 em arenas separadas do mundo: o que você leva fica guardado e volta inteiro no fim. Ninguém perde item, e o Sobrevivência não é afetado.`;
/** @param {string} modo @param {string} kit @param {number} n */
export const NA_FILA = (modo, kit, n) => `§7Na fila: §f${modo} §7· §f${kit} §7· ${n} procurando`;
export const BOTAO_RANKEADO = "Entrar na fila rankeada";
export const BOTAO_CASUAL = "Entrar na fila casual";
export const BOTAO_SAIR_FILA = "Sair da fila";
export const BOTAO_RANKING = "Ranking de duelos";
export const BOTAO_COMO = "Como funciona";
export const ESCOLHA_KIT = "Escolha o kit do duelo";
export const COMO = [
  "§e1.§f Escolha rankeado (vale ELO) ou casual (só treino) e o kit.",
  "§e2.§f Quando achar um oponente de ELO parecido, você é levado para uma arena. Tudo que você carrega fica guardado.",
  "§e3.§f Cinco segundos de preparo, depois luta até um dos dois cair. Cinco minutos sem vencedor é empate.",
  "§e4.§f Sair do jogo, cair da arena ou desistir conta como derrota.",
  "§e5.§f No rankeado, jogar várias vezes seguidas contra a mesma pessoa deixa de valer ELO (treino). Combinar resultado é infração.",
  "§e6.§f Divisões: Filhote, Bronze, Prata, Ouro, Platina, Diamante e Nove Caudas (2000+).",
].join("\n");
export const RANKING_TITULO = "Ranking de duelos";
export const RANKING_VAZIO = "Ninguém no ranking ainda. Jogue partidas rankeadas para aparecer aqui.";
/** @param {number} pos @param {string} nome @param {string} divisao @param {number} elo */
export const RANKING_LINHA = (pos, nome, divisao, elo) => `§e${pos}. §f${nome} §7· ${divisao} §7· §f${elo}`;

export const ENTROU_FILA = (/** @type {string} */ modo, /** @type {string} */ kit) => `§aVocê entrou na fila §f${modo} §a(kit §f${kit}§a). Continue jogando: avisamos quando achar um oponente.`;
export const SAIU_FILA = "§7Você saiu da fila de duelos.";
export const JA_NA_FILA = "§eVocê já está na fila. Use /vulpus:sairduelo para sair.";
export const JA_EM_DUELO = "§cVocê já está em um duelo.";
export const NAO_PODE = {
  minigame: "Você está em um minigame ou evento. Saia dele antes de entrar na fila.",
  combate: "Você está em combate. Espere alguns segundos.",
  dimensao: "Só dá para entrar na fila estando no mundo normal (Overworld, Nether ou End).",
  espectador: "Espectador não entra em duelos.",
  desligado: "Os duelos ainda não foram montados. Avise a equipe.",
  guarda: "Você tem itens guardados de outro modo. Use /vulpus:sairminigame primeiro.",
};
/** @param {string} nome @param {number} elo @param {boolean} rank */
export const ACHOU = (nome, elo, rank) => `§aOponente encontrado: §f${nome}${rank ? ` §7(${elo} ELO)` : ""}§a. Levando vocês para a arena...`;
export const FALHA_ENTRADA = "§cNão consegui preparar o duelo. Você voltou para onde estava e nada foi perdido.";
export const REENTRA = "§7O oponente não conseguiu entrar. Você continua na fila.";
export const PREPARO = (/** @type {number} */ s) => `§eComeça em ${s}...`;
export const VALENDO = "§c§lLUTEM!";
/** @param {string} nome @param {string} kit @param {string} mapa */
export const ABERTURA = (nome, kit, mapa) => `§fContra §e${nome} §7· kit §f${kit} §7· §f${mapa}`;
export const HUD = (/** @type {string} */ nome, /** @type {string} */ tempo) => `§cVS §f${nome} §7| §e${tempo}`;
export const DESISTIU = "§7Você desistiu do duelo.";
export const MOTIVOS = Object.freeze({
  morte: "morreu",
  queda: "caiu da arena",
  fora: "saiu da arena",
  saiu: "saiu do jogo",
  desistiu: "desistiu",
  tempo: "o tempo acabou",
  erro: "erro no duelo",
});
/** @param {string} vencedor @param {string} perdedor @param {string} motivo */
export const FIM_LINHA = (vencedor, perdedor, motivo) => `§6[Duelo] §f${vencedor} §7venceu §f${perdedor} §7(${motivo}).`;
/** @param {number} delta @param {number} elo @param {string} divisao */
export const VAR_ELO = (delta, elo, divisao) => `§${delta >= 0 ? "a" : "c"}${delta >= 0 ? "+" : ""}${delta} ELO §7→ §f${elo} §7(${divisao}§7)`;
export const TREINO = "§7Treino: vocês já se enfrentaram vezes demais na última hora. Este duelo não alterou o ELO.";
export const CASUAL_FIM = "§7Duelo casual: o ELO não muda.";
export const VITORIA = "§a§lVITÓRIA";
export const DERROTA = "§c§lDERROTA";
export const EMPATE = "§e§lEMPATE";
/** @param {string} nome @param {string} divisao */
export const SUBIU_DIVISAO = (nome, divisao) => `§6[Duelo] §f${nome} §7chegou à divisão ${divisao}§7!`;

export const CONSTRUINDO = "§7Construindo as arenas de duelo. Isso leva um tempo; avisamos quando terminar.";
export const CONSTRUIDO = (/** @type {number} */ n) => `§a✔ ${n} arena(s) de duelo prontas.`;
export const CONSTRUCAO_FALHOU = (/** @type {string} */ m) => `§cA construção das arenas falhou: ${m}`;
export const SO_DONO = "Só o Dono monta as arenas.";
export const SEM_DIMENSAO = "A dimensão de duelos não existe neste mundo (o servidor precisa reiniciar com o pacote atualizado).";
export const OCUPADO = "Há duelos em andamento ou uma construção em curso. Tente depois.";

/** @param {string} divisao @param {number} elo @param {number} v @param {number} d */
export const LINHA_PERFIL = (divisao, elo, v, d) => `\n§fDuelos: ${divisao} §7· §f${elo} ELO §7(${v}V ${d}D)`;
