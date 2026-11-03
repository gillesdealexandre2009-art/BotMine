// @ts-check
// Textos do canal Discord do clã (botão no menu do clã, nível 7+).

export const BOTAO_CRIAR = "Criar canal no Discord";
export const BOTAO_JA_TEM = "Canal no Discord (já criado)";
export const TITULO = "Canal do clã no Discord";

/** @param {string} nome */
export const CONFIRMA = (nome) =>
  `Criar o espaço do clã §e${nome}§r no Discord da VULPUS?\n\n` +
  `• Você recebe o cargo de §eLíder§r e os membros recebem o cargo do clã.\n` +
  `• Uma categoria só do clã (chat, avisos e voz), invisível para quem não é do clã.\n` +
  `• Só entra quem ligou a conta do jogo ao Discord. Quem entrar ou sair do clã é acompanhado depois.\n` +
  `• Só dá para criar uma vez por clã.`;
export const SIM = "Criar agora";

/** @param {number} n @param {string[]} semVinculo */
export const CRIADO = (n, semVinculo) =>
  `§a✔ Canal criado no Discord!§r ${n} membro(s) já receberam o cargo.` +
  (semVinculo.length ? `\n§eSem conta ligada (não receberam): §f${semVinculo.slice(0, 8).join(", ")}§e. Peça para vincularem em §f/minecraft vincular§e.` : "");
export const JA_EXISTE = "§eO seu clã já tem canal no Discord. Os cargos acompanham quem entra e sai do clã sozinhos.";
/** @param {number} nivel */
export const NIVEL_BAIXO = (nivel) => `§cO canal do Discord libera no nível ${nivel} do clã.`;
export const SO_LIDER = "§cSó o líder do clã pode criar o canal no Discord.";
export const SEM_PONTE = "§cO Discord está fora do ar agora. Tente de novo em alguns minutos.";
export const DONO_SEM_VINCULO = "§cLigue a sua conta ao Discord primeiro (§f/minecraft vincular§c): é com ela que você recebe o cargo de Líder.";
export const SEM_PERMISSAO = "§cA Kiza não tem permissão para criar cargos e canais no Discord. Avise a equipe.";
export const LIMITE = "§cO Discord chegou ao limite de cargos. Avise a equipe.";
export const ERRO_GERAL = "§cNão consegui criar o canal agora. Nada ficou pela metade: tente de novo mais tarde.";
