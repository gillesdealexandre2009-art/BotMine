// @ts-check
// Painel de Administração (Hub): 4 áreas (Justiça, Pessoas, Servidor, Sistema) + Dono, no lugar da lista única do /staff.
// Só ORGANIZA: toda a lógica continua nas funções que já existem. Item sem permissão NÃO aparece (slot vazio) e a
// permissão é conferida de novo a cada clique. Arquivo novo (não está ligado a nada até seguir INTEGRACAO.md).
import { ICONES } from "../config.js";
import { NIVEL, nivelPor, nomeNivel, visiveis as filtrarVisiveis } from "../core/admin_regras.js";
import { registrarComando } from "../core/comandos.js";
import { Hub, Lista } from "../core/forms.js";
import { ehDono } from "../core/dono.js";
import { ehStaff, emModoStaff } from "../core/permissoes.js";
import { erro } from "../core/util.js";
import { cargoDe, menuCargos } from "./identidade.js";
import { menuModoStaff, menuLogEquipe } from "./modo_staff.js";
import { menuModeracao } from "./banimento.js";
import { menuIncidentesAbertos } from "./denuncias.js";
import { menuPrisao } from "./prisao_menu.js";
import { BOTAO_PRISAO } from "../textos/prisao.js";
import { menuDuelosStaff } from "./duelos.js";
import { menuPlacarAbatesStaff } from "./placar_abates.js";
import { menuDesempenho } from "./desempenho.js";
import { menuObras } from "./obras.js";
import { menuFeiraStaff } from "./feira_staff.js";
import { menuDono } from "./dono.js";
import { menuEnd } from "./end_menu.js";
import { menuVerInventario } from "./inventario_staff.js";
import { menuSilenciar } from "./mute.js";
import { BOTAO_END } from "../textos/end.js";
import { garantirItem } from "./boas_vindas.js";
import { darVarinha, podeUsar as podeUsarVarinha } from "./varinha.js";
// Exportados de staff.js (veja INTEGRACAO.md, passo 1):
import { abrirConfig, menuClasGuerras, menuConfig, menuEconomia, menuMundo } from "./staff.js";

/** @typedef {import("@minecraft/server").Player} Player */
/** @typedef {() => any} Volta */

export { NIVEL };

/**
 * @param {Player} player
 * @returns {number}
 */
export function nivelDe(player) {
  return nivelPor({ dono: ehDono(player), cargo: cargoDe(player), ehStaff: ehStaff(player) });
}

const SO_AUTORIZADOS = "§cVocê não tem permissão para isso.";

/**
 * @typedef {object} Item
 * @property {string} texto
 * @property {string} [icone]
 * @property {number} minimo  nível mínimo para ver e usar
 * @property {(p: Player, voltar: Volta) => any} acao
 */

/**
 * Hub de uma área: mostra só os itens permitidos (até 9) e o "Voltar" no slot 9.
 * @param {Player} player
 * @param {string} titulo
 * @param {string} texto
 * @param {Item[]} itens
 * @param {Volta | undefined} voltar
 */
async function hubDeArea(player, titulo, texto, itens, voltar) {
  const nivel = nivelDe(player);
  const aqui = () => hubDeArea(player, titulo, texto, itens, voltar);
  const visiveis = filtrarVisiveis(itens, nivel);
  const hub = new Hub().titulo(titulo).texto(texto);
  visiveis.forEach((item, i) =>
    hub.slot(i, {
      texto: item.texto,
      icone: item.icone,
      acao: (p) => {
        if (nivelDe(p) < item.minimo) return erro(p, SO_AUTORIZADOS); // confere de novo ao clicar
        return item.acao(p, aqui);
      },
    }),
  );
  if (voltar) hub.slot(9, { texto: "§7Voltar", icone: ICONES.voltarNav, acao: () => voltar() });
  await hub.abrir(player);
}

// ---------------------------------------------------------------- Justiça
const GUIA_PUNICOES = [
  "§6Escala de punições §7(resumo; a versão oficial está no regulamento)",
  "",
  "§fAdvertência §7aviso registrado",
  "§fRestrição §7bloqueio temporário de uma função",
  "§fConfisco §7remove só os itens irregulares",
  "§fRestauração §7corrige os danos causados",
  "§fPrisão §7restrição temporária de participação",
  "§fSuspensão §7preventiva, até 7 dias (não é culpa)",
  "§fExílio §7temporário, resolvível",
  "§fBanimento §7por prazo ou permanente",
  "",
  "§7Suspeita não é prova. Toda punição leva motivo e prova.",
  "§7Limpeza de inventário/baú do End: só com evidência e 2º administrador.",
].join("\n");

/**
 * @param {Player} player
 * @param {Volta} voltar
 */
async function guiaDePunicoes(player, voltar) {
  await new Lista("§6Guia de punições").texto(GUIA_PUNICOES).voltar(voltar).abrir(player);
}

/** @param {Player} player @param {Volta} voltar */
const areaJustica = (player, voltar) =>
  hubDeArea(
    player,
    "§6⚖ Justiça",
    "§7Denúncias, casos e punições.\n§7Toda ação fica registrada com motivo.",
    [
      { texto: "Moderação\n§7exílio, suspensão e ban", icone: ICONES.nao, minimo: NIVEL.staff, acao: (p, v) => menuModeracao(p, v) },
      { texto: "Incidentes abertos\n§7denúncias e alertas", icone: ICONES.historico, minimo: NIVEL.staff, acao: (p, v) => menuIncidentesAbertos(p, v) },
      { texto: BOTAO_PRISAO, icone: ICONES.nao, minimo: NIVEL.staff, acao: (p, v) => menuPrisao(p, v) },
      { texto: "Guia de punições\n§7escala e regras", icone: ICONES.regras, minimo: NIVEL.helper, acao: (p, v) => guiaDePunicoes(p, v) },
    ],
    voltar,
  );

// ---------------------------------------------------------------- Pessoas
/** @param {Player} player @param {Volta} voltar */
const areaPessoas = (player, voltar) =>
  hubDeArea(
    player,
    "§6👥 Pessoas",
    "§7Equipe, cargos e acompanhamento.",
    [
      { texto: "Modo Staff\n§7observar sem coordenadas", icone: ICONES.jogador, minimo: NIVEL.helper_header, acao: (p, v) => menuModoStaff(p, v) },
      { texto: "Cargos e Kitsune", icone: ICONES.cargos, minimo: NIVEL.staff, acao: (p, v) => menuCargos(p, v) },
      { texto: "Log da equipe", icone: ICONES.historico, minimo: NIVEL.staff_header, acao: (p, v) => menuLogEquipe(p, v) },
      { texto: "Silenciar (mute)", icone: ICONES.nao, minimo: NIVEL.staff, acao: (p, v) => menuSilenciar(p, v) },
      { texto: "Ver inventário", icone: ICONES.jogador, minimo: NIVEL.staff, acao: (p, v) => menuVerInventario(p, v) },
    ],
    voltar,
  );

// ---------------------------------------------------------------- Servidor
/** @param {Player} player @param {Volta} voltar */
const areaServidor = (player, voltar) =>
  hubDeArea(
    player,
    "§6🎮 Servidor",
    "§7Economia, atividades, clãs e mundo.",
    [
      { texto: "Economia", icone: ICONES.caudas, minimo: NIVEL.staff, acao: (p, v) => menuEconomia(p, v) },
      { texto: "Feira e minigames", icone: ICONES.minigames, minimo: NIVEL.staff, acao: (p, v) => menuFeiraStaff(p, v, abrirConfig) },
      { texto: "Clãs e guerras", icone: ICONES.cla, minimo: NIVEL.staff, acao: (p, v) => menuClasGuerras(p, v) },
      { texto: "Mundo e locais", icone: ICONES.mundo, minimo: NIVEL.staff, acao: (p, v) => menuMundo(p, v) },
      { texto: "Obras", icone: ICONES.mundo, minimo: NIVEL.staff, acao: (p, v) => menuObras(p, v) },
      { texto: BOTAO_END, icone: ICONES.mundo, minimo: NIVEL.staff, acao: (p, v) => menuEnd(p, v) },
      { texto: "Duelos", icone: ICONES.trofeu, minimo: NIVEL.staff, acao: (p, v) => menuDuelosStaff(p, v) },
      { texto: "Placar de kills", icone: ICONES.trofeu, minimo: NIVEL.staff, acao: (p, v) => menuPlacarAbatesStaff(p, v) },
    ],
    voltar,
  );

// ---------------------------------------------------------------- Sistema
/** @param {Player} player @param {Volta} voltar */
const areaSistema = (player, voltar) =>
  hubDeArea(
    player,
    "§6🛠 Sistema",
    "§7Configurações, desempenho e segurança.",
    [
      { texto: "Configurações", icone: ICONES.ajustes, minimo: NIVEL.admin, acao: (p, v) => menuConfig(p, v) },
      { texto: "Desempenho\n§7TPS e lag", icone: ICONES.tempo, minimo: NIVEL.staff, acao: (p, v) => menuDesempenho(p, v) },
      { texto: "Segurança\n§7denúncias, blocos, anti-dupe", icone: ICONES.conferir, minimo: NIVEL.admin, acao: async (p, v) => (await abrirConfig(p, "seguranca"), v()) },
      { texto: "Detector de X-ray", icone: ICONES.buscar, minimo: NIVEL.admin, acao: async (p, v) => (await abrirConfig(p, "xray"), v()) },
      { texto: "Item do menu", icone: ICONES.nova, minimo: NIVEL.staff, acao: (p, v) => (garantirItem(p), v()) },
      { texto: "Varinha da Administração", icone: ICONES.nova, minimo: NIVEL.admin, acao: (p, v) => (podeUsarVarinha(p) ? darVarinha(p) : erro(p, SO_AUTORIZADOS), v()) },
    ],
    voltar,
  );

// ---------------------------------------------------------------- Painel principal
/**
 * Painel de Administração. Substitui o menuStaff (a lista longa).
 * @param {Player} player
 * @param {Volta} [voltar]
 */
export async function menuAdmin(player, voltar) {
  if (nivelDe(player) < NIVEL.helper) {
    erro(player, SO_AUTORIZADOS);
    return;
  }
  if (emModoStaff(player)) {
    await menuModoStaff(player);
    return;
  }
  const aqui = () => menuAdmin(player, voltar);
  const nivel = nivelDe(player);
  const hub = new Hub().titulo("§6✦ Administração").texto(`§7Painel da equipe VULPUS.\n§7Seu acesso: §f${nomeNivel(nivel)}`);
  // Helper (sem nível de staff) só vê o guia e o modo Helper; o resto fica vazio.
  hub.slot(0, nivel >= NIVEL.helper ? { texto: "§6⚖ Justiça", icone: ICONES.regras, acao: (p) => areaJustica(p, aqui) } : undefined);
  hub.slot(1, nivel >= NIVEL.helper_header ? { texto: "§6👥 Pessoas", icone: ICONES.cargos, acao: (p) => areaPessoas(p, aqui) } : undefined);
  hub.slot(2, nivel >= NIVEL.staff ? { texto: "§6🎮 Servidor", icone: ICONES.mundo, acao: (p) => areaServidor(p, aqui) } : undefined);
  hub.slot(3, nivel >= NIVEL.staff ? { texto: "§6🛠 Sistema", icone: ICONES.ajustes, acao: (p) => areaSistema(p, aqui) } : undefined);
  hub.slot(4, nivel >= NIVEL.dono ? { texto: "§e👑 Dono", icone: ICONES.dono, acao: (p) => (ehDono(p) ? menuDono(p, aqui) : erro(p, SO_AUTORIZADOS)) } : undefined);
  if (voltar) hub.slot(9, { texto: "§7Voltar", icone: ICONES.retornar, acao: () => voltar() });
  await hub.abrir(player);
}
// Comando /staff (era registrado em staff.js; aqui evita import circular).
registrarComando({ nome: "staff", descricao: "Abre o painel de administração", staff: true }, (p) => menuAdmin(p));
