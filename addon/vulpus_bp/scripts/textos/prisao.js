// @ts-check
// Textos da prisão e das sentenças de itens.
export const TITULO = "§6⛓ Prisão";
export const CORPO = "§7Presos cumprem a pena dentro da área da prisão. A pena conta em tempo real, mesmo offline.\n§7Quem decide é a corte no Discord; aqui só se aplica e se acompanha.";
export const BOTAO_PRISAO = "Prisão\n§7presos e local";
export const BOTAO_PRESOS = (/** @type {number} */ n) => `Presos agora\n§7${n} online`;
export const BOTAO_DEFINIR = "Definir prisão aqui\n§7onde você está (Admin)";
export const SEM_LOCAL = "§7Nenhum local de prisão definido ainda. Um Admin precisa usar §fDefinir prisão aqui§7.";
export const LOCAL_ATUAL = (/** @type {string} */ coords, /** @type {number} */ raio) => `§7Local da prisão: §f${coords}§7 (raio ${raio})`;
export const NINGUEM_PRESO = "§7Ninguém está preso agora.";
export const PRESO_LINHA = (/** @type {string} */ nome, /** @type {string} */ resto) => `§f${nome}§7 — resta ${resto}`;
export const LIBERAR = (/** @type {string} */ nome) => `Liberar ${nome}`;
export const CONFIRMAR_LIBERAR = (/** @type {string} */ nome) => `Liberar §f${nome}§7 agora? Isso encerra a pena e fica registrado.`;
export const LIBERADO = (/** @type {string} */ nome) => `§a${nome} foi liberado.`;
export const SO_AUTORIZADOS = "§cVocê não tem permissão para isso.";
export const DEFINIDO = (/** @type {string} */ coords) => `§aPrisão definida em ${coords}.`;

export const PRESO_AVISO = (/** @type {string} */ resto, /** @type {string} */ motivo) => `§c⛓ Você está preso. §7Resta ${resto}.${motivo ? ` Motivo: ${motivo}` : ""}`;
export const PRESO_BARRA = (/** @type {string} */ resto) => `§c⛓ Preso §7— resta §f${resto}`;
export const PRESO_TRABALHO = (/** @type {number} */ tirado, /** @type {string} */ resto) => `§c⛓ §a-${tirado}s §7por trabalho — resta §f${resto}`;
export const PRESO_BLOQUEADO = "Você está preso e não pode fazer isso.";
export const PRESO_SOLTO = "§a⛓ Sua pena acabou. Você está livre. Siga as regras para não voltar.";
export const PRESO_SOLTO_STAFF = "§a⛓ A staff encerrou sua pena. Você está livre.";

export const ACAO_SEM_LOCAL = "Local da prisão não definido: um Admin precisa defini-lo no painel de Administração.";
export const ACAO_PRISAO_DESLIGADA = "A prisão está desligada nas configurações do jogo.";
export const ACAO_DURACAO_INVALIDA = "Duração da pena inválida (de 1 minuto a 365 dias).";
export const ACAO_TIPO_DESCONHECIDO = "Tipo de ação desconhecido para este servidor.";
export const ACAO_PRESO = (/** @type {string} */ resto) => `Preso. Pena restante: ${resto}.`;
export const ACAO_SOLTO = "Prisão encerrada.";
export const ACAO_NAO_PRESO = "O jogador não estava preso.";
export const ACAO_SEM_ITENS = "Nenhum dos itens pedidos foi encontrado no inventário, na armadura nem na mão secundária.";
export const ACAO_CONFISCO = (/** @type {number} */ n) => `Itens confiscados: ${n} no total.`;
export const ACAO_LIMPEZA = (/** @type {number} */ n) => `Inventário, armadura e mão secundária limpos (${n} itens).`;
export const AVISO_CONFISCO = "§c⚠ A staff removeu itens do seu inventário por decisão da corte.";
export const AVISO_LIMPEZA = "§c⚠ A staff limpou seu inventário por decisão da corte.";
