// @ts-check
// Conquistas (selos de perfil). Cada uma tem um id curto (guardado no jogador) e o texto que aparece.

/** @type {Readonly<Record<string, { nome: string, cor: string }>>} */
export const CONQUISTAS = Object.freeze({
  cheguedo: { nome: "Chegou cedo hein!", cor: "§b" },
  branco: { nome: "Desperto no Branco", cor: "§f" },
  hollow: { nome: "O Último Outono", cor: "§6" },
  // Ecos dos Ausentes: o mesmo selo, com o título mudando pela escolha final (soltar, guardar ou lutar).
  ecos_soltar: { nome: "Ecos dos Ausentes: Descanso", cor: "§b" },
  ecos_guardar: { nome: "Ecos dos Ausentes: Memória", cor: "§d" },
  ecos_lutar: { nome: "Ecos dos Ausentes: Vigília", cor: "§c" },
  passos: { nome: "Raposinha Esperta", cor: "§6" },
  // Caçada: cabeça a prêmio alta (faixas configuráveis, sistemas/cacada.js)
  procurado_1: { nome: "Procurado", cor: "§c" },
  procurado_2: { nome: "Muito Procurado", cor: "§6" },
  procurado_3: { nome: "Cabeça Lendária", cor: "§e" },
  // Masmorra (sistemas/masm_jogo.js): um título por guardião derrotado e quatro de desafio. Vão para o perfil e para o Discord.
  masm_chefe_1: { nome: "Quebrou a Toca", cor: "§6" },
  masm_chefe_2: { nome: "Fim de Festa", cor: "§d" },
  masm_chefe_3: { nome: "General Sem Exército", cor: "§c" },
  masm_chefe_4: { nome: "Acordou do Sonho", cor: "§b" },
  masm_chefe_5: { nome: "Coração das Nove Caudas", cor: "§e" },
  masm_intocavel: { nome: "Intocável", cor: "§a" },
  masm_relampago: { nome: "Relâmpago da Masmorra", cor: "§e" },
  masm_cinco_selos: { nome: "Mestre dos Cinco Selos", cor: "§6" },
  masm_cacador: { nome: "Caçador de Sombras", cor: "§7" },
  masm_chefe_6: { nome: "Fim da Jornada", cor: "§5" },
  matou_dragao: { nome: "Matador de Dragões", cor: "§5" },
});

/** @param {string} id */
export const NOME_CONQUISTA = (id) => (CONQUISTAS[id] ? `${CONQUISTAS[id].cor}[${CONQUISTAS[id].nome}]` : "");
/** @param {string} nome */
export const CONQUISTA_NOVA = (nome) => `§6Nova conquista: ${nome}§6!`;
