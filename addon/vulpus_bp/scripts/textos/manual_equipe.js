// Manuais da equipe dentro do jogo (os completos, com embed, ficam no Discord, na central de documentação, no guia-staff e no guia-lideranca).
// Cada manual diz só o que existe de verdade no jogo e no bot; mudou um comando, mude aqui e em textos_admin.py.

export const TITULO = "Manual da equipe";
export const DESC_COMANDO = "Abre o manual da equipe (Helper, Staff e Headers)";
export const CORPO = "§7Escolha o manual. Você vê os da sua categoria e os de baixo dela.";
export const SO_EQUIPE = "O manual da equipe é de quem tem cargo de Helper, Staff ou Header.";

/**
 * @typedef {object} Manual
 * @property {string} id
 * @property {string} titulo
 * @property {string} texto
 */

/** @type {Manual} */
export const HELPER = {
  id: "helper",
  titulo: "Manual do Helper",
  texto: [
    "§6Você é a primeira ajuda de quem chega.",
    "",
    "§eNo jogo",
    "§f• Seu selo verde aparece no chat e acima do nome. Ele é um sinal de confiança: cuide dele.",
    "§f• Quem tem dúvida: mostre o botão §eDúvidas§f do menu (são 50 respostas) e as §eRegras§f (Menu → Servidor).",
    "§f• Novatos: indique §e/vulpus:comecar§f, que ensina os primeiros passos e dá Caudas.",
    "§f• Quem precisa denunciar alguém usa §e/vulpus:denunciar§f (ou o botão Denunciar em Menu → Servidor). A Staff analisa.",
    "",
    "§eQuando algo está errado",
    "§f• Não discuta nem puna sozinho no jogo. Chame a Staff e, se for grave, abra um tíquete §eDenúncia§f no Discord com prova (print ou vídeo).",
    "",
    "§eNo Discord",
    "§f• §e/warn§f dá um aviso, §e/avisos§f mostra o histórico de alguém e §e/caso§f mostra um caso.",
    "§f• Para subir de cargo, acompanhe suas metas no tíquete §eSolicitar rank§f.",
    "",
    "§7Dica: seja gentil. Quem pede ajuda quase sempre está perdido, não de má-fé.",
  ].join("\n"),
};

/** @type {Manual} */
export const STAFF = {
  id: "staff",
  titulo: "Manual da Staff",
  texto: [
    "§6A Staff cuida do servidor e das pessoas.",
    "",
    "§eModo Staff §7(/vulpus:modostaff)",
    "§f• Vira espectador, guarda seu lugar e §ecoordenadas somem§f da tela. Você vai até um jogador escolhendo o nome na lista.",
    "§f• Ao sair, volta ao lugar de antes. Entrar, sair e cada visita ficam no log e no Discord.",
    "§f• Use para acompanhar denúncias e ajudar. Nunca para espiar bases ou passar localização a alguém.",
    "",
    "§eIncidentes §7(denúncias e alertas)",
    "§f• Denúncia e alerta são §einformação para investigar§f, não prova. Várias denúncias sobre a mesma pessoa também não bastam.",
    "§f• Painel da Staff › §eIncidentes (abertos)§f mostra os mais novos. Para assumir, concluir (com justificativa) ou consultar blocos, use o Discord: §e/incidente§f.",
    "",
    "§ePainel da Staff §7(/vulpus:staff)",
    "§f• Dar Caudas, Cargos e Kitsune, Configurações, Economia, Leilão, Clãs e guerras, Caçada, Lobby, Mundo, Obras, Hollow e Ecos.",
    "",
    "§eComandos só da Staff",
    "§f• §e/vulpus:darcaudas§f, §e/vulpus:tirarrecompensa§f, §e/vulpus:kitsune§f, §e/vulpus:resetapelido§f, §e/vulpus:clabypass§f, §e/vulpus:definirspawn§f e §e/vulpus:ruas§f.",
    "",
    "§eNo Discord",
    "§f• §e/timeout§f, §e/remover-timeout§f, §e/kick§f, §e/limpar§f, §e/remover-aviso§f e os de segurança (§e/seguranca status§f).",
    "",
    "§7Seu cargo vem do Discord: se você perder o cargo lá, perde aqui em instantes.",
  ].join("\n"),
};

/** @type {Manual} */
export const HEADERS = {
  id: "headers",
  titulo: "Manual dos Headers",
  texto: [
    "§6Header é quem lidera a categoria: Header Staff lidera a Staff e Header Helper lidera os Helpers.",
    "",
    "§eO que muda para você",
    "§f• Selo e nome próprios no chat, no placar e acima da cabeça.",
    "§f• No Discord, §e/equipe§f mostra quem está na equipe, quem ligou a conta do jogo e quanto cada um usou o modo Staff na semana.",
    "§f• O Header Staff também lê o §eLog da equipe§f no jogo (Painel da Staff).",
    "§f• Vocês também usam o modo Staff (§e/vulpus:modostaff§f), com as mesmas regras de todo mundo.",
    "",
    "§eComo os cargos funcionam",
    "§f• O Discord manda: dar ou tirar o cargo lá muda o cargo no jogo em até 1 minuto (a conta do jogo precisa estar ligada).",
    "§f• Admin e Dono nunca vêm do Discord: só o Dono e os Admins dão, dentro do jogo.",
    "",
    "§eSeu papel",
    "§f• Treinar quem entra, olhar o log, conversar com quem foge das regras e levar casos difíceis ao Admin.",
    "§f• Promover Helper pelo tíquete §eSolicitar rank§f no Discord (a Kiza dá o cargo).",
  ].join("\n"),
};

/** Quais manuais cada cargo vê, do mais básico ao mais alto. */
export const POR_CARGO = Object.freeze({
  helper: ["helper"],
  helper_header: ["helper", "headers"],
  staff: ["helper", "staff"],
  staff_header: ["helper", "staff", "headers"],
  admin: ["helper", "staff", "headers"],
});
