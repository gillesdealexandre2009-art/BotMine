// @ts-check
// Textos do banimento (kick repetido) e dos comandos /vulpus:ban, /vulpus:desban e /vulpus:banidos.

export const MOTIVO_PADRAO = "Banimento pela equipe";
/** Mensagem que o jogador banido vê ao ser expulso. @param {string} motivo */
export const TELA_KICK = (motivo) => `Você está impedido de entrar na VULPUS. Motivo: ${motivo}. Para contestar, abra um ticket no Discord e peça a revisão.`;

export const DESC_BAN = "(Equipe) Bane um jogador: ele é expulso toda vez que entrar, e o Discord ligado a ele também é banido. Motivo entre aspas se tiver espaços";
export const DESC_DESBAN = "(Equipe) Desbane um jogador no Minecraft e no Discord";
export const DESC_BANIDOS = "(Equipe) Mostra quem está banido neste servidor";

export const SEM_NICK = "Diga o nick de quem será banido.";
export const NAO_BANE_STAFF = "Não dá para banir alguém da equipe por aqui. Peça a um Admin pelo Discord.";
export const NAO_BANE_SI = "Você não pode banir você mesmo.";
/** @param {string} nome */
export const JA_BANIDO = (nome) => `§e${nome}§r já está na lista de banidos.`;
/** @param {string} nome @param {boolean} online */
export const BANIDO_OK = (nome, online) =>
  `§a✔ §e${nome}§a banido.§r ${online ? "Foi expulso agora e " : ""}será expulso toda vez que entrar. O Discord está sendo avisado (o caso fica no log da moderação).`;
/** @param {string} nome @param {boolean} achou */
export const DESBANIDO_OK = (nome, achou) =>
  achou ? `§a✔ §e${nome}§a desbanido.§r O Discord está sendo avisado.` : `§eNão achei §f${nome}§e na lista deste servidor, mas avisei o bot para conferir no Discord.`;
export const PENDENTE_AVISO = "§7O bot do Discord está fora do ar ou sem resposta: a ação vale aqui e será repetida até chegar lá.";
export const LISTA_VAZIA = "Ninguém banido agora.";
/** @param {number} n */
export const LISTA_TITULO = (n) => `§6Banidos (${n}):`;
/** @param {string} nome @param {string} motivo */
export const LISTA_LINHA = (nome, motivo) => `§f- ${nome}§7: ${motivo || MOTIVO_PADRAO}`;
/** @param {string} nome @param {string} motivo */
export const AVISO_EQUIPE_KICK = (nome, motivo) => `§c[Banimento]§r ${nome} tentou entrar e foi expulso (${motivo || MOTIVO_PADRAO}).`;

export const DESC_EXILIO = "(Equipe) Exila do Minecraft por um tempo (ex.: 3d, 12h). No Discord a pessoa só ganha o cargo Exilado. Libere com /vulpus:desban";
export const DURACAO_INVALIDA = "Duração inválida. Use algo como 3d, 12h, 1d12h ou 30m (máximo 365 dias).";
/** @param {number} seg */
const prazo = (seg) => (seg >= 86400 ? `${Math.floor(seg / 86400)} dia(s)` : seg >= 3600 ? `${Math.floor(seg / 3600)} hora(s)` : `${Math.max(1, Math.floor(seg / 60))} minuto(s)`);
/** @param {string} nome @param {boolean} online @param {number} seg */
export const EXILADO_OK = (nome, online, seg) =>
  `§a✔ §e${nome}§a exilado(a) por ${prazo(seg)}.§r ${online ? "Foi expulso agora e " : ""}será expulso até o prazo acabar. No Discord ele(a) só ganha a tag Exilado.`;

export const TITULO_PAINEL = "Moderação: ban e exílio";
/** @param {number} n @param {boolean} podeBanir */
export const CORPO_PAINEL = (n, podeBanir) =>
  `§7Impedidos de entrar agora: §f${n}\n§7Exílio é temporário e pode ser resolvido; banimento é permanente${podeBanir ? "" : " (só Admin e Dono banem)"}.\n§7Tudo fica registrado no log da equipe e na auditoria do Discord. Suspeita não é prova: registre o motivo com clareza.`;
export const BOTAO_EXILAR = "Exilar (temporário)";
export const BOTAO_BANIR = "Banir (permanente)";
export const BOTAO_LIBERAR = "Liberar (desexilar ou desbanir)";
export const BOTAO_VER_LISTA = "Ver quem está impedido";
export const SEM_MOTIVO = "Informe o motivo: toda medida precisa de justificativa.";
export const SO_ADMIN_BANE = "Banimento permanente é decisão de Admin ou Dono. Use o exílio, ou peça a um Admin.";
/** @param {number} ms */
const dataCurta = (ms) => {
  const d = new Date(ms - 3 * 3600_000); // Brasília
  return `${String(d.getUTCDate()).padStart(2, "0")}/${String(d.getUTCMonth() + 1).padStart(2, "0")} ${String(d.getUTCHours()).padStart(2, "0")}h`;
};
/** @param {string} nome @param {string} motivo @param {number} ate */
export const LISTA_LINHA_PAINEL = (nome, motivo, ate) => `§f- ${nome}§7: ${motivo || MOTIVO_PADRAO}${ate ? ` §e(exílio até ${dataCurta(ate)})` : " §c(permanente)"}`;
