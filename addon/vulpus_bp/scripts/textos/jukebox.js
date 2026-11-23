// @ts-check
// Textos da Jukebox Vulpus.
export const TITULO = "Jukebox Vulpus";
export const SEM_FAIXAS = "§7Você ainda não liberou nenhuma música. Derrote os guardiões da masmorra (andares 1, 2 e 3) para liberar as faixas. Veja o progresso em /vulpus:discos.";
export const DICA_FAIXAS = "§7As faixas liberadas por você ficam na sua biblioteca. A música toca para quem está perto desta jukebox.";

export const AGORA_NADA = "§7Nada tocando.";
/** @param {string} nome @param {string} quem @param {string} decorrido @param {string} total @param {string} barra */
export const AGORA_TOCANDO = (nome, quem, decorrido, total, barra) => `§d♪ §f${nome}\n§7${quem}\n§f${decorrido} ${barra} §7${total}`;
/** @param {number} n */
export const FILA_TAMANHO = (n) => (n === 0 ? "§7Fila vazia" : n === 1 ? "§71 faixa na fila" : `§7${n} faixas na fila`);

export const BOTAO_TOCAR = "Escolher uma música";
/** @param {number} n */
export const BOTAO_FILA = (n) => `Fila (${n})`;
export const BOTAO_PLAYLISTS = "Minhas playlists";
export const BOTAO_FAVORITAS = "Favoritas";
export const BOTAO_PULAR = "Pular";
export const BOTAO_PARAR = "Parar";
/** @param {string} modo */
export const BOTAO_REPETIR = (modo) => `Repetir: ${modo === "uma" ? "§aesta música" : modo === "fila" ? "§atoda a fila" : "§7desligado"}`;
/** @param {boolean} on */
export const BOTAO_ALEATORIO = (on) => `Aleatório: ${on ? "§aligado" : "§7desligado"}`;
export const BOTAO_VOLTAR = "Voltar";
/** @param {boolean} on */
export const BOTAO_LOBBY = (on) => `Modo lobby (só dono): ${on ? "§aligado" : "§7desligado"}`;
export const LOBBY_AVISO = "§6Modo lobby: esta jukebox toca todas as músicas em loop, sozinha. Só o dono controla.";
export const LOBBY_LIGADO = "§aModo lobby ligado: a lista toda toca em loop quando houver gente por perto.";
export const LOBBY_DESLIGADO = "§7Modo lobby desligado.";
export const SO_DONO = "§cSó o dono controla esta jukebox (modo lobby).";
/** @param {string} nivel @param {number} blocos */
export const BOTAO_VOLUME = (nivel, blocos) => `Alcance: §a${nivel === "perto" ? "perto" : nivel === "longe" ? "longe" : "normal"} §7(~${blocos} blocos)`;
export const AVISO_VOLUME = "§7O novo alcance vale a partir da próxima faixa.";

// faixa
export const BOTAO_TOCAR_AGORA = "Tocar agora";
export const BOTAO_ENFILEIRAR = "Adicionar à fila";
/** @param {boolean} fav */
export const BOTAO_FAVORITAR = (fav) => (fav ? "§cTirar das favoritas" : "§cFavoritar §f♥");
export const BOTAO_NA_PLAYLIST = "Adicionar a uma playlist";

// fila
export const FILA_TITULO = "Fila";
export const FILA_VAZIA = "§7A fila está vazia. Escolha músicas e use \"Adicionar à fila\".";
export const BOTAO_LIMPAR_FILA = "§cLimpar a fila";
export const FILA_AJUDA = "§7Toque em uma faixa para tirá-la da fila.";

// playlists
export const PLAYLISTS_TITULO = "Minhas playlists";
export const PLAYLISTS_VAZIA = "§7Você não tem playlists. Crie uma e monte a sua ordem preferida.";
export const BOTAO_NOVA_PLAYLIST = "§aNova playlist";
export const MODAL_NOVA_TITULO = "Nova playlist";
export const MODAL_NOVA_CAMPO = "Nome da playlist";
export const MODAL_NOVA_DICA = "Ex.: Calmas, Treino, Madrugada";
/** @param {string} nome @param {number} n */
export const PLAYLIST_BOTAO = (nome, n) => `${nome}\n§7${n} ${n === 1 ? "faixa" : "faixas"}`;
export const BOTAO_TOCAR_PLAYLIST = "Tocar a playlist";
export const BOTAO_ADD_FAIXA = "Adicionar música";
export const BOTAO_APAGAR_PLAYLIST = "§cApagar a playlist";
export const PLAYLIST_SEM_FAIXAS = "§7Playlist vazia.";
export const PLAYLIST_AJUDA = "§7Toque em uma faixa para tirá-la da playlist.";
export const ESCOLHA_PLAYLIST = "Em qual playlist?";

// favoritas
export const FAVORITAS_TITULO = "Favoritas";
export const FAVORITAS_VAZIA = "§7Nenhuma favorita ainda. Abra uma música e toque em Favoritar.";
export const BOTAO_TOCAR_FAVORITAS = "Tocar todas as favoritas";

// avisos
/** @param {string} nome */
export const OK_TOCANDO = (nome) => `§d♪ §fTocando §d${nome}§f.`;
/** @param {string} nome */
export const OK_FILA = (nome) => `§aAdicionada à fila: §f${nome}§a.`;
/** @param {number} n @param {number} sobraram */
export const OK_FILA_VARIAS = (n, sobraram) => `§a${n} ${n === 1 ? "faixa entrou" : "faixas entraram"} na fila.${sobraram ? ` §e${sobraram} não couberam (limite da fila).` : ""}`;
export const ERRO_FILA_CHEIA = "§cA fila está cheia (20 faixas).";
export const OK_PAROU = "§7Música parada.";
export const OK_PULOU = "§7Pulou para a próxima.";
export const OK_FIM_FILA = "§7A fila acabou.";
/** @param {string} nome */
export const OK_FAVORITOU = (nome) => `§c♥ §f${nome} §7entrou nas favoritas.`;
/** @param {string} nome */
export const OK_DESFAVORITOU = (nome) => `§7${nome} saiu das favoritas.`;
/** @param {string} nome */
export const OK_PLAYLIST_CRIADA = (nome) => `§aPlaylist §f${nome}§a criada.`;
export const ERRO_PLAYLIST = Object.freeze({
  sem_nome: "§cDê um nome para a playlist.",
  limite: "§cLimite atingido (6 playlists, 20 faixas em cada).",
  repetido: "§cVocê já tem uma playlist com esse nome.",
  ja_tem: "§eEssa música já está na playlist.",
  sem_playlist: "§cPlaylist não encontrada.",
});
export const OK_NA_PLAYLIST = "§aAdicionada à playlist.";
export const SEM_PLAYLIST_PARA_ADD = "§7Crie uma playlist primeiro (Minhas playlists).";
export const OK_APAGADA = "§7Playlist apagada.";
export const ERRO_SEM_LIBERADAS = "§cVocê ainda não liberou músicas para tocar.";
export const ERRO_MUITO_LONGE = "§cChegue mais perto da jukebox.";
