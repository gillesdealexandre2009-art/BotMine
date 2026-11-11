// @ts-check
// Textos do Arcade e do Skybound: tom acolhedor e sonhador da VULPUS, na voz da Kiza. Cores: §d rosa (destaque), §b azul-céu, §7 cinza (apoio).

export const KIZA = "§dKiza §8»§f";
export const SO_DONO = "Só o dono usa isso.";

// ---------------------------------------------------------------- chegada e transições
export const TITULO_ARCADE = "§d✦ §fARCADE §d✦";
export const SUBTITULO_ARCADE = "§7onde os sonhos viram fliperama";
export const TITULO_SKYBOUND = "§b✦ §fSKYBOUND §b✦";
export const SUBTITULO_SKYBOUND = "§7seu pequeno mundo no céu";
export const TITULO_ILHA = "§d✦ §fSua ilha §d✦";
export const SUBTITULO_ILHA = "§7um cantinho só seu, no céu";
export const TITULO_VOLTA = "§7O vento te trouxe de volta";
export const TITULO_SPAWN = "§d✦ §fAté já! §d✦";

/** Fala da Kiza na primeira vez no Arcade (uma linha por vez, com pausa). */
export const GUIA_ARCADE = [
  `${KIZA} Oi, oi! Bem-vinda(o) ao §dArcade§f! Aqui é onde a gente guarda os jogos que ficam na cabeça.`,
  `${KIZA} Cada §dmáquina§f leva a um mundo diferente. É só tocar nela. Ela fica no cantinho com a cor do jogo.`,
  `${KIZA} Por enquanto só a máquina §bSkybound§f está ligada. As outras estão dormindo... mas já piscam, né? 👀`,
  `${KIZA} Quando quiser voltar, é só atravessar o portal roxo no fim do corredor, ao sul. Ele te leva de volta ao spawn.`,
];
export const GUIA_SKYBOUND = [
  `${KIZA} Esse é o §bSkybound§f: o lugar mais tranquilo da toca. Não tem pressa, nem missão. Só nuvens. ☁`,
  `${KIZA} A §dilha pessoal§f é sua e de mais ninguém. O arco §drosa§f ao norte leva até ela.`,
  `${KIZA} O arco §eamarelo§f é para visitar amigos e o §bazul§f, para as ilhas públicas (em breve!).`,
  `${KIZA} Se cair no vazio, não se preocupe: o vento te traz de volta. Use §d/vulpus:skybound§f para o menu.`,
];
export const GUIA_ILHA = [
  `${KIZA} Pronto! Essa é a sua ilha. De vez em quando cai uma §destrela cadente§f por aqui: quebre o cristal para juntar §dEssência§f e subir de nível.`,
  `${KIZA} Só você constrói aqui. Quem visitar só olha, a não ser que você libere (em breve).`,
];

// ---------------------------------------------------------------- actionbar
export const BARRA_MAQUINA = "§d✦ §fToque na máquina §7para jogar §d✦";
export const BARRA_MAQUINA_BREVE = "§7Essa máquina ainda está dormindo... §8(em breve)";
export const BARRA_SAIDA = "§7Portal roxo: volta ao §fspawn";
export const BARRA_ARCO_ILHA = "§d✦ §fMinha ilha §7(atravesse o arco)";
export const BARRA_ARCO_PUBLICAS = "§b✦ §fIlhas públicas §7(em breve)";
export const BARRA_ARCO_VISITAS = "§e✦ §fVisitar um amigo §7(atravesse o arco)";
export const BARRA_ARCO_ARCADE = "§5✦ §fVoltar ao Arcade";

// ---------------------------------------------------------------- menus
export const MENU_MAQUINA_TITULO = (/** @type {string} */ nome) => `§d✦ ${nome}`;
export const MENU_SKYBOUND_CORPO =
  "§7Uma ilha só sua, flutuando no céu.\n§7Construa, receba amigos e suba de nível no seu ritmo.\n\n§8Sem pressa. Sem competição.";
export const BOTAO_ENTRAR = "§dEntrar no Skybound";
export const BOTAO_COMO = "Como funciona";
export const COMO_FUNCIONA =
  "§d✦ Skybound\n\n§f• Você tem uma §dilha pessoal§f, só sua.\n§f• Estrelas cadentes dão §dEssência§f e a ilha sobe de nível.\n§f• Quem te visita só olha; você decide o resto.\n§f• Cair no vazio não machuca: o vento te traz de volta.\n\n§7Comando: §d/vulpus:skybound";
export const BREVE_CORPO = (/** @type {string} */ jogo, /** @type {string} */ frase) => `§7${frase}\n\n§8${jogo} ainda está em construção. Em breve!`;
export const FRASE_BACKROOMS = "Um lugar que parece um sonho bom... e que sabe que você está lá.";
export const FRASE_HUNTER = "Uma floresta silenciosa demais. Só dá para escapar se você for esperta(o).";

export const MENU_SKY_TITULO = "§b✦ Skybound";
export const BOTAO_MINHA_ILHA = "Minha ilha";
export const BOTAO_HUB = "Praça do Skybound";
export const BOTAO_VISITAR = "Visitar um amigo";
export const BOTAO_ARCADE = "Voltar ao Arcade";
export const BOTAO_ABRIR_ILHA = (/** @type {boolean} */ aberta) => `Visitas: ${aberta ? "§aabertas" : "§cfechadas"}\n§7toque para ${aberta ? "fechar" : "abrir"}`;
export const VISITAS_ABERTAS = "Sua ilha agora recebe visitas. Quem entrar só olha.";
export const VISITAS_FECHADAS = "Sua ilha agora está fechada para visitas.";
export const SEM_AMIGOS = "Ninguém com a ilha aberta está online agora. Peça para um amigo abrir as visitas no §d/vulpus:skybound§7.";
export const VISITA_FECHADA = "A ilha dessa pessoa está fechada para visitas.";
export const VISITANDO = (/** @type {string} */ nome) => `§7Visitando a ilha de §f${nome}§7. Só olhar, tá?`;
export const CRIANDO_ILHA = "§7O céu está ajeitando a sua ilha... §8(só um instante)";
export const ILHA_PRONTA = "§dSua ilha ficou pronta!";
export const SEM_ESTRUTURA = "§cO Arcade ainda não foi montado. Avise a staff.";
export const SO_AQUI = "§7Isso só funciona dentro do Arcade e do Skybound.";

// ---------------------------------------------------------------- proteção
export const ILHA_ALHEIA = "§7Essa ilha é de outra pessoa: aqui só dá para olhar.";
export const AREA_PROTEGIDA = "§7Esse lugar é protegido.";

// ---------------------------------------------------------------- dono
export const DONO_MONTANDO = "§7Montando o Arcade e o Skybound... não saia daqui.";
export const DONO_MONTADO = "§aArcade e Skybound montados.";
export const DONO_PORTAL_OK = (/** @type {string} */ onde) => `§aPortal do Arcade colocado em §f${onde}§a (virado para o sul).`;
export const DONO_AJUDA = "Use: /vulpus:arcade montar | portal | ir | status";

export const MENU_HUNTER_CORPO = "§7Uma floresta silenciosa demais. Só dá para escapar se você for esperta(o).\n\n§bSOLO§7: você contra o monstro da floresta.\n§cCAÇADA§7: um jogador vira o monstro e caça os outros. Ache as lanternas, abra o portão e escape!";
export const COMO_HUNTER =
  "§7No lobby há cabines: entre numa para ficar pronta(o). §bSOLO§7 começa em segundos; §cCAÇADA§7 precisa de 3 pessoas.\n\n§fPresas: §7achem as lanternas (fique parada perto de uma por 3 s), o portão abre e vocês escapam. O monstro te acerta 2 vezes e você é capturada(o).\n§fMonstro: §7espere, depois cace. Use o Farejar e a Investida.\n\n§8Tudo aqui é só diversão: ninguém perde itens nem vida de verdade.";
