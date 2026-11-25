// @ts-check
// Textos do silenciar (mute) da equipe.
export const TITULO = "Silenciar (mute)";
export const DESC_SILENCIAR = "Silencia alguém no chat por um tempo (equipe): /vulpus:silenciar <nick> <30m|2h|1d> [motivo]";
export const DESC_LIBERAR = "Tira o silêncio de alguém (equipe): /vulpus:dessilenciar <nick>";
export const SO_EQUIPE = "Só a equipe usa isso.";
/** @param {number} n */
export const CORPO = (n) => `§7Quem está silenciado continua jogando, mas as mensagens dele no chat não saem para ninguém. Sempre com prazo (de 1 minuto a 30 dias).\n\n§fSilenciados agora: §e${n}`;
export const BOTAO_SILENCIAR = "Silenciar alguém";
export const BOTAO_LIBERAR = "Liberar a fala de alguém";
export const BOTAO_LISTA = "Quem está silenciado";
export const ROTULO_ONLINE = "Jogador online";
export const OPCAO_DIGITAR = "(digitar o nick abaixo)";
export const ROTULO_NICK = "Ou digite o nick";
export const ROTULO_DURACAO = "Duração (30m, 2h, 1d)";
export const ROTULO_MOTIVO = "Motivo";
export const DURACAO_INVALIDA = "§cDuração inválida. Use por exemplo 30m, 2h ou 1d (de 1 minuto a 30 dias).";
export const SEM_NICK = "§cDiga quem será silenciado.";
export const SEM_MOTIVO = "§cDiga o motivo (fica no registro da equipe).";
export const NAO_PODE_DONO = "§cNão dá para silenciar um dono.";
export const NAO_PODE_EQUIPE = "§cSó Admin e Dono silenciam alguém da equipe.";
/** @param {string} nome @param {string} tempo */
export const OK_SILENCIOU = (nome, tempo) => `§aSilenciei §f${nome}§a por §f${tempo}§a.`;
/** @param {string} tempo @param {string} motivo */
export const AVISO_SILENCIADO = (tempo, motivo) => `§cA equipe silenciou você no chat por ${tempo}.${motivo ? `\n§7Motivo: §f${motivo}` : ""}`;
/** @param {string} nome */
export const OK_LIBEROU = (nome) => `§aLiberei a fala de §f${nome}§a.`;
export const NINGUEM = "§7Não encontrei essa pessoa silenciada.";
export const AVISO_LIBERADO = "§aVocê pode falar no chat de novo.";
export const LISTA_VAZIA = "§7Ninguém está silenciado agora.";
/** @param {string} nome @param {string} tempo @param {string} por @param {string} motivo */
export const LISTA_LINHA = (nome, tempo, por, motivo) => `§f${nome} §7· falta §e${tempo} §7· por ${por}${motivo ? ` · ${motivo}` : ""}`;
