// @ts-check
// Textos dos primeiros passos (missões de apresentação para quem acabou de chegar).

export const CMD_COMECAR = "Mostra os seus primeiros passos na Vulpus, com missões e recompensas";

/**
 * Missões. A posição no vetor vira o bit guardado no jogador (nunca reordene: só acrescente no fim); `o` é a ordem em que aparecem na tela.
 * `obrig: false` = bônus: não segura a saída da cela (o tutorial trancado libera quando todas as obrigatórias estiverem feitas).
 */
export const MISSOES = Object.freeze([
  { id: "menu", o: 1, obrig: true, nome: "Abrir o Menu do Vulpus", dica: "Segure o §6Menu do Vulpus §7(o item que veio no inventário) e use. Dele sai tudo." },
  { id: "diaria", o: 2, obrig: true, nome: "Resgatar a diária", dica: "No menu, abra §6Caudas §7e resgate a §6recompensa diária§7. Volte todo dia: a sequência rende mais." },
  { id: "casa", o: 3, obrig: true, nome: "Marcar a sua casa", dica: "No menu, abra §6Casas §7e marque o seu primeiro cantinho. Dá para voltar nele quando quiser." },
  { id: "cla", o: 6, obrig: true, nome: "Entrar ou criar um clã", dica: "No menu, abra §6Clã §7e entre num clã com amigos ou crie o seu. O terreno do clã é protegido." },
  { id: "masmorra", o: 7, obrig: true, nome: "Entrar na Masmorra", dica: "Suba a montanha, chegue à Sala dos Portais e atravesse o portal. Leve amigos: cabem até 4." },
  { id: "guardiao", o: 8, obrig: false, nome: "Vencer a Raposa Mãe (bônus)", dica: "No andar 1, derrote a §6Raposa Mãe §7e conquiste o §6Selo da Cauda §7para abrir o andar 2." },
  { id: "esq", o: 4, obrig: true, nome: "Usar o /esq (mão esquerda)", dica: "Segure um item e digite §6/esq§7: ele vai para a mão esquerda (tochas, lanternas...). Com a mão vazia, ele volta. Pouca gente sabe que existe!" },
  { id: "feira", o: 5, obrig: true, nome: "Jogar um jogo da Feira", dica: "Vá aos jogos da feira no lobby (Spleef, Tiro, Torre, Pescaria...) e entre numa partida, mesmo que seja só para conhecer." },
]);

export const TITULO = "Primeiros passos";
export const TITULO_CHEGADA = "§6Primeiros passos";
/** @param {string} nome */
export const SUBTITULO_CHEGADA = (nome) => `§f${nome}, use /vulpus:comecar para ver as missões`;
/**
 * @param {number} feitas
 * @param {number} total
 * @param {string} barra
 */
export const CORPO = (feitas, total, barra) =>
  [
    "§7Bem-vinde à toca! Aqui vai o caminho para aprender o jogo e ganhar Caudas no caminho.",
    "§7Você está no §fspawn§7: o ponto de partida. Os painéis e placares em volta mostram o que rola no servidor.",
    "",
    `${barra} §e${feitas}§7/${total} missões`,
  ].join("\n");
/** @param {string} nome */
export const FEITA = (nome) => `§a✔ §7${nome}`;
/** @param {string} nome */
export const PENDENTE = (nome) => `§c✘ §f${nome}`;
/** @param {string} dica */
export const PROXIMA = (dica) => `§e§lAgora: §r§7${dica}`;
export const TUDO_FEITO = "§aVocê completou todos os primeiros passos! Agora é com você: explore, jogue e faça amigos.";
export const BOTAO_SPAWN = "Me leve ao spawn";
/**
 * @param {string} nome
 * @param {number} caudas
 */
export const MISSAO_FEITA = (nome, caudas) => `§aMissão cumprida: §f${nome}§a${caudas > 0 ? `. §6+${caudas} Caudas` : ""}`;
/** @param {number} caudas */
export const FINAL_FEITO = (caudas) => `§6§lPrimeiros passos completos! §r§7${caudas > 0 ? `Bônus de §6${caudas} Caudas§7. ` : ""}A Kiza tem orgulho de você.`;
export const TITULO_FINAL = "§6Missões completas";
export const SUBTITULO_FINAL = "§7A Kiza tem orgulho de você";
/**
 * @param {string} nome
 * @param {string} dica
 */
export const LEMBRETE = (nome, dica) => `§6Missão: §f${nome} §8| §7${dica.replace(/§./g, "")}`;

// ---- a "cela" do novato: o menu vira um painel de missões até a pessoa cumprir o básico (ou pular)
export const CELA_TITULO = "§8⛓ §l§0Cela do Novato §r§8⛓";
/** @param {string} barra @param {number} feitas @param {number} total @param {number} caudas */
export const CELA_CORPO = (barra, feitas, total, caudas) =>
  [
    "§7A Kiza trancou a porta da toca de propósito: antes de sair para o mundo, você aprende o básico daqui.",
    `§7Cada missão rende §6${caudas} Caudas§7. Cumpra as que valem para abrir a cela.`,
    "",
    `${barra} §e${feitas}§7/${total} missões`,
  ].join("\n");
export const CELA_BOTAO_MISSAO = (nome, feita) => (feita ? `§a✔ §8${nome}` : `§c⛓ §0${nome}`);
export const CELA_BOTAO_SPAWN = "Voltar ao spawn";
export const CELA_BOTAO_PULAR = "§4Pular tutorial";
export const CELA_PULAR_TITULO = "Pular o tutorial?";
export const CELA_PULAR_TEXTO = "§7Você abre a cela agora e usa o menu e o portal de saída normalmente, mas §cnão ganha as Caudas das missões§7.\n\n§7Dá para aprender tudo depois pelo §f/vulpus:comecar§7... só sem o prêmio. Tem certeza?";
export const CELA_PULOU = "§7Tutorial pulado. A cela está aberta. Boa sorte lá fora!";
export const CELA_ABERTA = "§a§lA cela abriu! §r§7Você cumpriu o básico: o menu e o portal de saída estão liberados.";
export const CELA_TITULO_ABERTA = "§aCela aberta";
export const CELA_SUBTITULO_ABERTA = "§7O menu e a saída estão liberados";
/** @param {string} dica */
export const CELA_DICA = (dica) => `§e§lAgora: §r§7${dica}`;
export const CELA_VOLTAR = "Voltar à cela";
export const CELA_SAIDA_BLOQUEADA = "§cA cela ainda está fechada: cumpra as missões do Menu do Vulpus (ou use §fPular tutorial§c) para sair do lobby.";
export const CELA_ESTA_TRANCADO = "§7Você ainda está na cela do novato: o menu mostra só as missões.";
