// @ts-check
// Qual mapa as vagas do Hunter usam.
//  "instalacao" (em uso): o complexo industrial Instalação 7, 9 setores de 27x27 (hunter_mapas_instalacao.js).
//  "floresta": o mapa antigo, inteiro e funcionando (hunter_mapas.js). Voltar para ele = trocar a constante abaixo e rodar /vulpus:hunter atualizar.
// Trocar de mapa muda VERSAO_DO_MAPA, o que marca as arenas como "a refazer": o Hunter fica fechado ao público até o dono rodar
// /vulpus:hunter atualizar (o LOBBY nunca é refeito). É de propósito: nunca abre uma arena meio montada.
import * as floresta from "./hunter_mapas.js";
import * as instalacao from "./hunter_mapas_instalacao.js";

export const MAPA = /** @type {"floresta" | "instalacao"} */ ("instalacao");
const m = MAPA === "instalacao" ? instalacao : floresta;
export const { areaDaVaga, caixaDaVaga, lanternaPega, lanternasMarcar, marcarProgresso, pontosDaVaga, portao } = m;
/** Versão gravada no mundo junto às vagas montadas: trocar de mapa força remontar as vagas. */
export const VERSAO_DO_MAPA = MAPA === "instalacao" ? instalacao.MAPA_VERSAO : 2;
export const estruturasDaVaga = instalacao.estruturasDaVaga;
export const { construirInstalacao } = instalacao;
