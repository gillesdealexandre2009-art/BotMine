// @ts-check
// Textos do THE HUNTER (lobby, salas, partida, menus). Voz da Kiza como no resto do Arcade.
import { KIZA } from "./arcade.js";

export const NOME = "THE HUNTER";

// ---------------------------------------------------------------- entrada
export const DESLIGADO = "§7The Hunter ainda não abriu. Em breve!";
export const NAO_MONTADO = "§7The Hunter está sendo preparado. Volte daqui a pouco!";
export const OCUPADO = "§cVocê já está em outro minigame. Saia dele antes de entrar aqui.";
export const FALHA_ENTRADA = "Não consegui abrir o Hunter agora. Tente de novo em instantes.";
export const BOAS_VINDAS = `${KIZA} Bem-vinda(o) ao Lobby do Hunter! Entre numa cabine para ficar pronta(o): §bSOLO§f é só você contra o monstro; §cCAÇADA§f é com mais gente (e alguém vira o monstro!).`;
export const DICA_MENU = "§8Dica: /vulpus:hunter abre o menu (dificuldade do solo, querer ser o monstro, estatísticas).";
export const TITULO_LOBBY = "§2THE HUNTER";
export const SUB_LOBBY = "§7Uma floresta silenciosa demais...";

// ---------------------------------------------------------------- cabines (texto flutuante)
/** @param {string} nome @param {string} modo */
const cab = (nome, modo) => `${modo === "solo" ? "§b" : "§c"}§l${nome}§r`;
export const CAB_LIVRE = (nome, modo, min, max) => `${cab(nome, modo)}
§7${modo === "solo" ? "§alivre§7 · entre para jogar sozinha(o)" : `0/${max} · mínimo ${min}`}`;
export const CAB_ESPERA = (nome, modo, n, min, max) => `${cab(nome, modo)}\n§e${n}/${max} §7· faltam ${Math.max(0, min - n)} para começar`;
export const CAB_CONTAGEM = (nome, modo, n, max, s) => `${cab(nome, modo)}\n§a${n}/${max} §7· começa em §f${s} s`;
export const CAB_PARTIDA = (nome, modo, s) => `${cab(nome, modo)}\n§8em partida · ${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;
export const CAB_FECHADA = (nome, modo) => `${cab(nome, modo)}\n§8fechada (o dono ainda não montou)`;
export const SALA_CHEIA = "§cEssa sala está cheia ou já em partida.";
export const NA_CABINE = (nome) => `§aVocê está pronta(o) em ${nome}. §7Saia da cabine para cancelar.`;

// ---------------------------------------------------------------- partida
export const PAPEL_PRESA = `${KIZA} Você é uma §aPRESA§f. Ache as lanternas, abra o portão e escape. Se o monstro te pegar duas vezes você vai para uma §dcápsula§f: os outros podem te §aresgatar§f ficando perto dela por 3 s!`;
export const PAPEL_MONSTRO = `${KIZA} Você é o §cMONSTRO§f. Ficará parado por alguns segundos. Depois, caçe as presas: o §6Farejar§f (bússola) mostra a direção, a §6Investida§f (pena) dá um arranque.`;
export const PAPEL_SOLO = `${KIZA} Sozinha(o) contra o monstro da floresta. Pegue §b{n}§f lanternas e escape pelo portão.`;
export const TITULO_COMECO = "§cA CAÇADA";
export const SUB_PRESA = "§7Ache as lanternas. Fique em silêncio.";
export const SUB_MONSTRO = "§7Espere... e então cace.";
export const SOLTO = "§c§lO monstro foi solto!";
export const HUD_PRESA = (pegas, total, seg, fase, estado, presos = 0) =>
  `§b${pegas}/${total} lanternas §8| §f${Math.floor(Math.max(0, seg) / 60)}:${String(Math.max(0, seg) % 60).padStart(2, "0")} §8| ${fase === "tempestade" ? "§5§lTEMPESTADE" : "§7floresta"}${estado === "ferida" ? " §8| §cferida(o)" : ""}${presos > 0 ? ` §8| §d${presos} presa(s) na cápsula` : ""}`;
export const HUD_MONSTRO = (vivas, total, seg, fase) => `§c${vivas}/${total} presas livres §8| §f${Math.floor(Math.max(0, seg) / 60)}:${String(Math.max(0, seg) % 60).padStart(2, "0")} §8| ${fase === "tempestade" ? "§5§lTEMPESTADE" : "§7caçada"}`;
export const HUD_PREPARO = (s) => `§7Espalhem-se... o monstro acorda em §f${s} s`;
export const HUD_PREPARO_MONSTRO = (s) => `§7Você acorda em §f${s} s`;
/** @param {number} pct @param {number} equipe quantas presas estão no mesmo computador */
export const CANAL = (pct, equipe = 1) =>
  `§bInvadindo o computador §f${"█".repeat(Math.floor(pct / 10))}§8${"█".repeat(10 - Math.floor(pct / 10))} §f${pct}%` + (equipe > 1 ? ` §a+${equipe} juntos` : "");
export const LANTERNA_PEGA = (pegas, total) => `${KIZA} §bLanterna pega! §f${pegas}/${total}`;
export const AVISO_LANTERNA_MONSTRO = (dir) => `§6Uma luz se apagou ao §f${dir}§6.`;
export const PORTAO_ABRIU = `${KIZA} §a§lO PORTÃO ABRIU!§f Corram para o centro da floresta!`;
export const PORTAO_ABRIU_MONSTRO = "§c§lO portão abriu! §7Elas vão correr para o centro.";
export const FEIDA = "§cO monstro te acertou! Você está ferida(o) e mais lenta(o). Mais um golpe e é o fim.";
export const CAPTURADA = "§4Você foi capturada(o)! §7Agora é só assistir.";
export const GOLPE_OK = "§cGolpe certeiro!";
export const ESCAPOU = "§a§lVocê escapou!";
export const ESCAPOU_AVISO = (nome) => `${KIZA} §a${nome}§f escapou!`;
export const CAPTURADA_AVISO = (nome) => `${KIZA} §c${nome}§f foi capturada(o).`;
export const TEMPESTADE = `${KIZA} §5§lA TEMPESTADE CHEGOU!§f A neblina fecha, o portão abre sozinho e o monstro corre mais.`;
export const FAREJAR = (dir, dist) => `§6Farejar: §fa presa mais próxima está ao §e${dir}§f, a uns §e${dist}§f blocos.`;
export const FAREJAR_NINGUEM = "§7Você não sente nenhuma presa por perto.";
export const RECARGA = (s) => `§7Recarregando... §f${s} s`;
export const INVESTIDA_ERROU = "§cVocê errou a investida e ficou tonto!";
export const MONSTRO_SAIU = `${KIZA} O monstro saiu da caçada. O monstro da floresta assumiu!`;
export const ITEM_FAREJAR = "§6Farejar §7(clique)";
export const ITEM_INVESTIDA = "§6Investida §7(clique)";

// ---------------------------------------------------------------- fim
export const FIM = {
  presas: "§a§lAS PRESAS ESCAPARAM!",
  parcial: "§e§lALGUMAS PRESAS ESCAPARAM",
  monstro: "§c§lO MONSTRO VENCEU",
};
export const FIM_SUB = {
  presas: "§7Ninguém ficou para trás.",
  parcial: "§7Quem escapou venceu.",
  monstro: "§7A floresta ficou em silêncio de novo...",
};
export const RESUMO = (resultadoTxt, escaparam, capturadas, seg) => `${KIZA} ${resultadoTxt}§f ${escaparam} escaparam, ${capturadas} capturadas, ${Math.floor(seg / 60)}:${String(seg % 60).padStart(2, "0")}.`;
export const VOLTANDO = "§7Voltando ao lobby em instantes...";
export const SALA_CANCELADA = `${KIZA} A caçada foi cancelada (gente demais saiu). Tentem de novo!`;

// ---------------------------------------------------------------- menu
export const MENU_TITULO = "THE HUNTER";
export const MENU_CORPO = (dif, quer) => `§7Dificuldade do Solo: §f${dif}\n§7Querer ser o monstro: §f${quer ? "sim" : "não"}\n\n§8Ser o monstro dá mais chance de ser sorteada(o), mas nunca garante.`;
export const MENU_DIF = (nome, atual) => `Dificuldade: ${nome}${atual ? " §a✔" : ""}`;
export const MENU_QUERO = (quer) => `Quero ser o monstro: ${quer ? "§asim" : "§7não"}`;
export const MENU_STATS = "Minhas estatísticas";
export const MENU_SAIR = "Sair do Hunter";
export const STATS = (s) => `§7Partidas: §f${s.j}\n§7Fugas: §a${s.e}\n§7Capturas como monstro: §c${s.c}\n§7Vezes como monstro: §f${s.m}`;

// ---------------------------------------------------------------- dono
export const DONO_MONTANDO = (passo, total) => `§7Hunter: montando... §f${passo}/${total}`;
export const DONO_PRONTO = "§aHunter montado! Use /vulpus:hunter ligar para abrir ao público.";
export const DONO_LIGADO = "§aThe Hunter está LIGADO: a máquina do Arcade já leva ao lobby.";
export const DONO_DESLIGADO = "§7The Hunter está desligado.";
export const DONO_SO_DONO = "Só o dono usa isso.";

/** @param {string} nome @param {string} sala @param {number} n @param {number} min */
export const CHAMADA = (nome, sala, n, min) => `${KIZA} §e${nome}§f está esperando em §c${sala}§f (${n}/${min}). Entrem na cabine para a caçada começar!`;

// ---------------------------------------------------------------- cápsulas e resgate
export const PRESO = "§d§lVOCÊ FOI CAPTURADA(O)";
export const PRESO_SUB = "§7Espere: alguém pode te resgatar!";
export const HUD_PRESO = "§dVocê está na cápsula. §7Torça para um amigo te resgatar...";
/** @param {number} pct @param {string} nome */
export const RESGATE = (pct, nome) => `§aResgatando §f${nome}§a... §f${"█".repeat(Math.floor(pct / 10))}§8${"█".repeat(10 - Math.floor(pct / 10))}`;
/** @param {string} quem */
export const RESGATADA = (quem) => `${KIZA} §a${quem}§f te resgatou! Corra!`;
/** @param {string} nome */
export const RESGATOU = (nome) => `${KIZA} Você resgatou §a${nome}§f!`;
/** @param {string} dir */
export const PING = (dir) => `§6Alguém está mexendo numa lanterna ao §f${dir}§6!`;

// --- caçada do monstro com IA (modo solo)
export const FARO_PERDEU = "§8Você sumiu do faro dele. §7(agachada e longe)";
export const FARO_ACHOU = "§cEle sentiu você de novo!";
/** @param {string} direcao */
export const CACADOR_VOLTOU = (direcao) => `§4O caçador voltou a rondar §c(${direcao})§4...`;
