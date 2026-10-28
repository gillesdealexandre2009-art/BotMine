// @ts-check
// Textos do resgate de código (Miscelânea).

export const BOTAO = "Resgatar código";
export const TITULO = "Resgatar código";
export const ROTULO = "Digite o código (ex.: VULPUS-ABCD-EFGH)";
export const DICA = "VULPUS-XXXX-XXXX";
export const SEM_PONTE = "§cNão consegui falar com o servidor agora. Tente mais tarde.";
export const ESPERA = "§eCalma, espere alguns segundos para tentar de novo.";
export const MUITOS_ERROS = "§cMuitas tentativas erradas. Espere 10 minutos e tente de novo.";
export const VAZIO = "§cDigite um código.";
export const FALHA = "§cNão consegui resgatar agora. Tente mais tarde.";
export const SUCESSO = (/** @type {string} */ caudas) => `§a+${caudas} Caudas! §7Elas chegam à sua carteira em instantes.`;
export const BOTAO_CRIAR = "Criar código de resgate";
export const TITULO_CRIAR = "Criar código de resgate";
export const CRIAR_CAUDAS = "Caudas que o código rende";
export const CRIAR_USOS = "Quantas pessoas podem usar (0 = sem limite)";
export const CRIAR_DIAS = "Validade em dias (0 = não vence)";
export const CRIAR_CODIGO = "Código (vazio = o bot sorteia VULPUS-XXXX-XXXX)";
export const CRIAR_MOTIVO = "Motivo (opcional, fica no registro)";
export const CRIAR_SO_DONO = "§cSó o dono cria códigos.";
export const CRIAR_FALHA = "§cNão consegui criar o código agora. Tente mais tarde.";
export const CRIADO = (/** @type {string} */ codigo, /** @type {string} */ resumo) => `§aCódigo criado: §f${codigo}
§7${resumo}`;
export const RESUMO = (/** @type {string} */ caudas, /** @type {number} */ usos, /** @type {number} */ dias) =>
  `${caudas} Caudas · ${usos > 0 ? `${usos} uso${usos > 1 ? "s" : ""}` : "usos ilimitados"} · ${dias > 0 ? `vale ${dias} dia${dias > 1 ? "s" : ""}` : "não vence"}`;
export const ERRO_BOT = (/** @type {string} */ m) => `§c${m}`;
