// Textos das denúncias dentro do jogo e dos incidentes para a equipe.
import { CATEGORIAS_DENUNCIA } from "../core/incidentes_regras.js";

export const TITULO = "Denunciar";
export const DESC_COMANDO = "Denuncia um jogador à equipe, sem sair do Minecraft";
export const BOTAO_MENU = "Denunciar";

export const ROTULO_JOGADOR = "Quem você quer denunciar?";
export const ROTULO_CATEGORIA = "O que aconteceu?";
export const ROTULO_DESCRICAO = "Conte com detalhes (mín. 10 letras)";
export const DICA_DESCRICAO = "O quê, onde e quando";
export const CATEGORIAS_ROTULOS = CATEGORIAS_DENUNCIA.map(([, rotulo]) => rotulo);

export const TITULO_CONFIRMAR = "Enviar denúncia?";
/** @param {string} alvo @param {string} categoria @param {string} descricao */
export const CONFIRMAR = (alvo, categoria, descricao) =>
  `§7Jogador: §f${alvo}\n§7Motivo: §f${categoria}\n§7Você escreveu:\n§f${descricao}\n\n§8A equipe vai analisar. Denúncia não é punição: é um aviso para investigar. Denúncia falsa ou em excesso é infração.`;

export const NINGUEM = "Não tem mais ninguém online para denunciar agora. Para denunciar quem saiu, abra um ticket no Discord.";
export const DESLIGADO = "As denúncias dentro do jogo estão desligadas no momento. Abra um ticket no Discord.";
export const SEM_PONTE = "Não consegui falar com o sistema de denúncias agora. Tente de novo em instantes, ou abra um ticket no Discord.";
/** @param {number} segundos */
export const ESPERA = (segundos) => `Calma! Espere mais ${segundos} s antes de fazer outra denúncia.`;
export const LIMITE_HORA = "Você já fez muitas denúncias na última hora. Tente de novo mais tarde, ou abra um ticket no Discord se for urgente.";
/** @param {number} id */
export const REPETIDA = (id) => `Você já denunciou isso há pouco (denúncia #${id}). A equipe já foi avisada.`;
export const DESCRICAO_CURTA = "A descrição está muito curta. Conte o que aconteceu, onde e quando (mínimo 10 letras).";
export const INVALIDA = "Não consegui enviar: confira os dados e tente de novo.";
/** @param {number} id */
export const ENVIADA = (id) => `§a✔ §fDenúncia §e#${id}§f registrada. A equipe vai analisar. Obrigado por ajudar a deixar a VULPUS justa!`;
/** @param {number} id @param {string} categoria @param {string} alvo */
export const AVISO_STAFF = (id, categoria, alvo) => `§6[Denúncia #${id}] §7${categoria} §8• §f${alvo}§7. Detalhes e botões no Discord (canal de incidentes).`;
/** @param {number} id */
export const AVISO_ANALISADA = (id) => `§7Sua denúncia §f#${id}§7 foi analisada e encerrada pela equipe. Obrigado por ajudar!`;

// Painel da equipe no jogo
export const TITULO_ABERTOS = "Incidentes abertos";
export const BOTAO_ABERTOS = "Incidentes (abertos)";
export const CORPO_ABERTOS = "§7Os mais novos. Para assumir, mudar o estado ou concluir (com justificativa), use o Discord: §f/incidente§7 e os botões do canal de incidentes.";
export const ABERTOS_VAZIO = "§7Nenhum incidente aberto.";
export const ABERTOS_INDISPONIVEL = "Não consegui falar com o bot agora.";
/** @param {{ id: number, categoria: string, alvo: string, estado: string, confianca: string }} i */
export const LINHA_ABERTO = (i) => `§f#${i.id} §7${i.estado}${i.confianca ? ` §8• §e${i.confianca}` : ""}\n§7${i.categoria} §8• §f${i.alvo || "?"}`;
