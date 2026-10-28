// Textos da ponte de cargos (Discord → jogo).

/** @param {string | null} cargo  nome do cargo, ou null se a pessoa ficou sem */
export const AVISO = (cargo) =>
  cargo
    ? `§a✔ §fSeu cargo no jogo agora é §6${cargo}§f, igual ao seu cargo no Discord.`
    : "§7Seu cargo de equipe no jogo foi retirado, porque você não tem mais o cargo no Discord.";
