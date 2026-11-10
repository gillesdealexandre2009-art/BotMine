// @ts-check
// Textos das apostas em duelos (sistemas/apostas.js).

export const TITULO_APOSTA = "Aposta no duelo";
export const ROTULO_APOSTA = "Aposta";
export const OPCOES_APOSTA = Object.freeze({ nenhuma: "Sem aposta", caudas: "Caudas", item: "Um item", pet: "Um pet" });

// ---- montar a proposta (quem desafia)
export const TITULO_CAUDAS = "Aposta em Caudas";
export const ROTULO_VALOR = "Quanto cada um põe";
export const TITULO_ITEM = "Aposta: escolha o item";
export const CORPO_ITEM = "§7Só o item inteiro da pilha vai para o cofre do duelo (com os encantamentos).\n§7O vencedor leva os dois itens. Se o duelo não acontecer ou empatar, cada um recebe o seu de volta.";
export const TITULO_PET = "Aposta: escolha o pet";
export const CORPO_PET = "§7O vencedor leva os dois pets (com nível e fragmentos). Pet equipado ou de vitrine não pode: tire-o antes.\n§7Se o duelo não acontecer ou empatar, cada um recebe o seu de volta.";
export const SEM_ITENS = "§cVocê não tem itens que possam ser apostados no inventário.";
export const SEM_PETS = "§cVocê não tem pets que possam ser apostados (equipados e de vitrine ficam de fora).";
export const BOTAO_ITEM = (/** @type {string} */ r, /** @type {number} */ slot) => `${r}\n§7slot ${slot + 1}`;
export const BOTAO_PET = (/** @type {string} */ nome, /** @type {number} */ nivel) => `${nome}\n§7nível ${nivel}`;

// ---- avisos de quem não pode
export const ERROS = Object.freeze({
  desligado: "§cAs apostas em duelos estão desligadas.",
  itens_desligados: "§cApostas com item ou pet estão desligadas.",
  armazem: "§cO armazém do servidor não está pronto: apostas com item ficam indisponíveis agora.",
  idade: (/** @type {number} */ h) => `§cPara apostar a conta precisa existir há pelo menos ${h} h (contando da 1ª entrada no servidor).`,
  jogo: (/** @type {number} */ h) => `§cPara apostar é preciso ter pelo menos ${h} h de jogo de verdade (tempo online contado pelo servidor).`,
  staff: "§cA equipe em modo sobrevivência não aposta em duelos.",
  nivel: (/** @type {number} */ n) => `§cPara apostar é preciso ser nível ${n} ou mais.`,
  limite_dupla: (/** @type {number} */ n) => `§cVocês dois já fizeram ${n} apostas na última hora. Esperem um pouco.`,
  limite_dia_quantidade: (/** @type {number} */ n) => `§cVocês dois já fizeram ${n} apostas nas últimas 24 h. Voltem amanhã.`,
  limite_dia_jogador: "§cUm de vocês já apostou o máximo de Caudas permitido nas últimas 24 h.",
  limite_dia_dupla: "§cVocês dois já apostaram o máximo de Caudas juntos nas últimas 24 h.",
  limite_dia_fluxo: "§cO saldo de Caudas que passou de um para o outro nas últimas 24 h já está no limite.",
  modo: "§cApostar não vale no criativo nem como espectador.",
  caudas_invalido: "§cValor de Caudas inválido.",
  caudas_minimo: (/** @type {number} */ n) => `§cA aposta mínima é ${n} Caudas.`,
  caudas_maximo: (/** @type {number} */ n) => `§cA aposta máxima é ${n} Caudas.`,
  sem_saldo: (/** @type {string} */ quem) => `§c${quem} não tem Caudas suficientes para essa aposta.`,
  item_proprio: "§cItens próprios da Vulpus (menu, Kitsune, decoração...) não podem ser apostados.",
  item_travado: "§cEsse item está travado e não pode ser apostado.",
  item_servidor: "§cItens dos minigames e itens que voltam sozinhos depois da morte não podem ser apostados.",
  item_conteudo: "§cCaixas de shulker e trouxas não podem ser apostadas (o que tem dentro não dá para conferir).",
  transacao_expirou: "§cA aposta demorou demais e foi cancelada. Nada foi tirado de ninguém.",
  item_mudou: "§cO item mudou de lugar ou de quantidade. Aposta cancelada.",
  pet_nao_tem: "§cVocê não tem esse pet.",
  pet_equipado: "§cTire o pet do equipamento antes de apostar.",
  pet_vitrine: "§cTire o pet da vitrine antes de apostar.",
  pet_adversario_tem: "§cO adversário já tem esse pet; escolha outro.",
  ocupado: "§cJogador ocupado agora.",
});

// ---- proposta e aceite
export const PROPOSTA_ENVIADA = (/** @type {string} */ alvo, /** @type {string} */ aposta) => `§aDesafio enviado a §f${alvo} §acom aposta: §f${aposta}§a.`;
export const PROPOSTA_RECEBIDA = (/** @type {string} */ de, /** @type {string} */ aposta) => `§6${de} §fquer apostar: §e${aposta}§f. Ao aceitar, o que vale a aposta fica guardado até o fim do duelo.`;
export const ESCOLHA_SUA_PARTE = (/** @type {string} */ de, /** @type {string} */ aposta) => `§f${de} propõe: §e${aposta}§f.\n§7Escolha a sua parte; ${de} vai poder ver e aceitar ou recusar.`;
export const CONFIRMAR_CONTRAPARTE = "Confirmar a aposta";
export const CONFIRMAR_TEXTO = (/** @type {string} */ nome, /** @type {string} */ dele, /** @type {string} */ seu) => `§f${nome} aceitou o duelo e põe: §e${dele}§f.\n§fVocê põe: §e${seu}§f.\n\n§7Os dois ficam guardados e o vencedor leva tudo. Empate ou duelo cancelado devolve a cada um o seu.`;
export const CONFIRMAR_SIM = "Valer a aposta";
export const CONFIRMAR_NAO = "Recusar";
export const APOSTA_RECUSADA = (/** @type {string} */ quem) => `§c${quem} não aceitou a aposta. Nada foi tirado de ninguém.`;
export const VOCE_RECUSOU = "§7Você recusou a aposta. Nada foi tirado de ninguém.";
export const APOSTA_EXPIROU = "§cA confirmação da aposta demorou demais. Nada foi tirado de ninguém.";
export const JOGADOR_SAIU = "§cO outro jogador saiu. Nada foi tirado de ninguém.";
export const NAO_TRAVOU = "§cNão deu para guardar a aposta; nada foi tirado (ou já foi devolvido). O duelo não começa.";
export const CONGELADA = "§cA aposta ficou em dúvida (o servidor não conseguiu gravá-la). O que já foi guardado continua guardado e a staff vai conferir. O duelo não começa.";
export const SALDO_CHEIO = "§eSeu saldo de Caudas está no limite do jogo: gaste algumas Caudas e o prêmio da aposta chega sozinho.";
export const QUEDA_ESPERA = (/** @type {string} */ quem, /** @type {number} */ seg) => `§e${quem} saiu no meio da luta. A aposta espera ${seg} s para ele voltar; se ele não voltar, a desistência vale.`;
export const TRAVADA = (/** @type {string} */ aposta) => `§6Aposta valendo: §f${aposta}§6. Está guardada até o fim do duelo.`;

// ---- resultado
export const GANHOU = (/** @type {string} */ aposta) => `§aVocê ganhou a aposta: §f${aposta}§a.`;
export const PERDEU = (/** @type {string} */ aposta) => `§cVocê perdeu a aposta: §f${aposta}§c.`;
export const DEVOLVIDA = (/** @type {string} */ motivo) => `§eAposta devolvida (${motivo}). Cada um recebe o seu de volta.`;
export const ITEM_AGUARDA = "§eSeu item de aposta espera por você: libere espaço no inventário (ele chega sozinho em instantes).";
export const ENTREGA_ITEM = (/** @type {string} */ r) => `§aVocê recebeu: §f${r}`;
export const RECEBEU_CAUDAS = (/** @type {number} */ n) => `§a+${n} Caudas da aposta`;
export const RECEBEU_PET = (/** @type {string} */ nome) => `§aVocê recebeu o pet §f${nome} §ada aposta.`;
export const MOTIVOS = Object.freeze({
  empate: "empate", cancelado: "o duelo não aconteceu", erro: "erro no duelo", preparo: "alguém saiu antes da luta começar", reinicio: "o servidor reiniciou durante o duelo", staff: "devolvida pela staff",
  queda: "queda de conexão: a pessoa voltou a tempo", semDuelo: "a aposta ficou sem duelo",
});

// ---- staff
export const TITULO_STAFF = "Apostas em duelos";
export const CORPO_STAFF = (/** @type {number} */ abertas, /** @type {number} */ ambiguas) => `§7Abertas: §f${abertas} §7· precisam de conferência: §f${ambiguas}\n§7Cada aposta é um registro gravado antes de mexer em qualquer coisa. Item e pet deixam rastro e se resolvem sozinhos depois de uma queda; as Caudas NÃO deixam rastro: se o servidor cair exatamente no meio de um pagamento, a aposta fica "em dúvida" para a staff conferir.`;
export const BOTAO_STAFF = "Apostas (abertas e histórico)";
export const SEM_ABERTAS = "§7Nenhuma aposta aberta.";
export const SEM_HISTORICO = "§7Nenhuma aposta no histórico.";
export const LINHA_ABERTA = (/** @type {string} */ id, /** @type {string} */ estado, /** @type {string} */ a, /** @type {string} */ b) => `§f${id} §7(${estado})\n§8${a} §7x §8${b}`;
export const AMBIGUA_AVISO = (/** @type {string} */ nome, /** @type {number} */ n) => `§c${nome}: ${n} Caudas em dúvida depois de uma queda. Confira o saldo (e o histórico) e só credite se faltou.`;
export const DEVOLVER_TUDO = "Devolver tudo (aposta presa)";
export const RETOMAR = "Tentar gravar de novo e seguir";
export const AINDA_NAO_GRAVA = "§cO mundo ainda não grava este registro. Nada foi mudado.";
export const DEVOLVER_TODAS = "Devolver TODAS as apostas abertas";
export const CONFIRMA_DEVOLVER_TODAS = (/** @type {number} */ n) => `Devolver as ${n} apostas abertas? Cada pessoa recebe a sua garantia de volta. Apostas num duelo ao vivo, já decididas ou em dúvida não são mexidas.`;
export const RESULTADO_DEVOLVER_TODAS = (/** @type {number} */ dev, /** @type {number} */ uso, /** @type {number} */ duv) => `§aDevolvidas: ${dev}. §7No duelo agora: ${uso}. Em dúvida (confira à mão): ${duv}.`;
export const REENTREGAR_ITEM = (/** @type {string} */ nome) => `Resolver ${nome}: entregar o item de novo`;
export const CONFIRMA_REENTREGAR = "Entregar o item de novo? Confira ANTES o inventário do vencedor: se ele já tem o item, isto duplica.";
export const JA_ESTA_COM_ELE = "§cA marca do item está no inventário do vencedor: ele já recebeu. Use \"já estava certo\".";
export const SEM_ESTRUTURA = "§cA estrutura do item não existe mais: não há o que entregar. Use \"já estava certo\" se ele já recebeu.";
export const JA_MUDOU = "§eEssa dúvida já foi resolvida por outra pessoa.";
export const CONGELADA_AVISO = "§cEm dúvida: o servidor não conseguiu gravar esta aposta. Nada é pago nem devolvido sozinho. Confira o que já saiu de cada um e use \"Devolver tudo\".";
export const CONFIRMA_DEVOLVER = (/** @type {string} */ id) => `Devolver a aposta ${id}? Cada um recebe a sua garantia de volta.`;
export const EM_USO = "§cEssa aposta está num duelo agora.";
export const LOG_ACAO = Object.freeze({
  travou: "aposta travada", paga: "aposta paga", devolvida: "aposta devolvida", ambigua: "aposta em dúvida", recuperada: "aposta recuperada", staff: "aposta devolvida pela staff", falha: "aposta com falha",
  duvida: "aposta congelada em dúvida", vigia: "aposta devolvida (sem duelo)", queda: "aposta: queda de conexão",
});
// (os rótulos da configuração ficam em textos/staff.js, junto com os das outras chaves)
