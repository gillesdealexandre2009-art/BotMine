// Textos do modo Staff.
import { formatarData, formatarTempo } from "../core/util.js";

export const TITULO = "Modo Staff";
export const DESC_COMANDO = "Abre o modo Staff: espectador sem coordenadas, com teleporte até jogadores online";

export const CORPO_FORA = [
  "§7Vire espectador para acompanhar o servidor sem ser visto e sem mexer em nada.",
  "",
  "§f• Seu lugar de agora fica §eguardado§f e você volta nele ao sair.",
  "§f• Suas §ecoordenadas somem§f da tela enquanto estiver no modo.",
  "§f• Você vai até um jogador online escolhendo o nome na lista.",
  "§f• Entradas, saídas e teleportes ficam no §elog da equipe§f e no Discord.",
].join("\n");

/** @param {{ desde: number, agora: number }} i */
export const CORPO_DENTRO = ({ desde, agora }) =>
  [
    `§aVocê está no modo Staff §7(${formatarTempo(Math.max(0, Math.floor((agora - desde) / 1000)))}, desde ${formatarData(desde)}).`,
    "§7Escolha um jogador para ir até ele, ou saia para voltar ao lugar de antes.",
  ].join("\n");

export const BOTAO_ENTRAR = "Entrar no modo Staff";
export const BOTAO_SAIR = "Sair e voltar ao meu lugar";
export const BOTAO_MANUAL = "Manual da equipe";
export const BOTAO_LOG = "Log da equipe";
export const TITULO_CONFIRMAR = "Entrar no modo Staff?";
export const CONFIRMAR = "§7Você vira espectador e seu lugar de agora é guardado. As coordenadas somem da tela até você sair.";
export const NINGUEM = "§7Não tem mais ninguém online para visitar.";
export const CABECALHO_JOGADORES = "Jogadores online";

/** @param {string} nome @param {string} cargo @param {string} dimensao */
export const BOTAO_JOGADOR = (nome, cargo, dimensao) => `§f${nome}\n§7${cargo ? `${cargo} • ` : ""}${dimensao}`;

export const SO_EQUIPE = "O modo Staff é só da equipe (Staff, Headers e Admin).";
export const EM_MINIGAME = "Saia do minigame antes de entrar no modo Staff.";
export const JA_ESTA = "Você já está no modo Staff.";
export const NAO_ESTA = "Você não está no modo Staff.";
export const ENTROU = "§a✔ §fVocê entrou no modo Staff. Use §e/vulpus:modostaff§f para escolher um jogador ou sair.";
/** @param {number} segundos */
export const SAIU = (segundos) => `§a✔ §fVocê saiu do modo Staff e voltou ao seu lugar. Ficou §e${formatarTempo(segundos)}§f.`;
export const SAIU_SEM_LUGAR = "§eNão achei seu lugar guardado: você voltou ao spawn do mundo.";
/** @param {string} nome */
export const FOI_ATE = (nome) => `§a✔ §fVocê foi até §e${nome}§f.`;
export const ALVO_SUMIU = "Esse jogador saiu do jogo.";
export const SEM_PERMISSAO_SAIU = "§eSeu cargo mudou e você saiu do modo Staff automaticamente.";
export const CONTINUA = "§7Você continua no modo Staff. Use §e/vulpus:modostaff§7 para sair.";
export const BLOQUEADO = "Você está no modo Staff: só este menu fica disponível. Saia para usar os outros.";

// Log da equipe (Staff e Headers)
export const TITULO_LOG = "Log da equipe";
export const LOG_VAZIO = "§7Nada no log ainda.";
/** @param {{ t: number, a: string, x: string, d: string }} l */
export const LOG_LINHA = (l) => `§8${formatarData(l.t)} §f${l.a} §7${l.x}${l.d ? ` §8» §f${l.d}` : ""}`;
