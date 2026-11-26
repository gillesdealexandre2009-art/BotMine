// @ts-check
// Textos do menu do End (torres, oficina, Matador de Dragões e Armadura do Dragão).

export const TITULO = "End: torres, dragão e armadura";
export const BOTAO_END = "End: torres, dragão e armadura";
export const SO_DONO = "§cSó o Dono usa isso.";
export const SO_NO_FIM = "§cFaça isso no End.";
export const OCUPADO = "§cJá tem uma obra da oficina rodando. Espere acabar.";
export const SEM_OFICINA = "§7Ainda não existe oficina. Vá ao End, fique na altura do chão e use §fGerar torre para editar§7.";
/** @param {number} x1 @param {number} z1 @param {number} x2 @param {number} z2 @param {number} y1 @param {number} y2 */
export const OFICINA_ONDE = (x1, z1, x2, z2, y1, y2) => `§7Oficina: de §f${x1}, ${z1}§7 até §f${x2}, ${z2}§7, alturas §f${y1}§7 a §f${y2}§7.`;

export const CORPO = (/** @type {string} */ torre, /** @type {string} */ oficina) =>
  [
    "§fTorres do End: §7uma torre desenhada pela equipe vai para as 10 posições dos pilares.",
    torre,
    oficina,
    "",
    "§7Passo a passo: §f1§7 Gerar torre para editar (no End, na altura do chão) · §f2§7 edite à vontade · §f3§7 Salvar como a nova · §f4§7 Colocar nas 10 posições · §f5§7 Ligar o reparo.",
  ].join("\n");

/** @param {{ sx: number, sy: number, sz: number, baseY: number } | null} cfg @param {boolean} ativa @param {number} pend */
export const TORRE_RESUMO = (cfg, ativa, pend) =>
  cfg
    ? `§7Torre salva: §f${cfg.sx}x${cfg.sy}x${cfg.sz}§7, base y=§f${cfg.baseY}§7, reparo ${ativa ? "§aligado" : "§cdesligado"}§7${pend ? `, ${pend} pendente(s)` : ""}.`
    : "§7Nenhuma torre salva ainda.";

export const BOTAO_GERAR = "Gerar torre para editar (onde estou)";
export const BOTAO_CAIXA = "Mostrar a caixa de edição";
export const BOTAO_SALVAR = "Salvar a torre editada como a nova";
export const BOTAO_COLOCAR = "Colocar a torre nas 10 posições";
export const BOTAO_REPARO_LIGAR = "Ligar o reparo automático";
export const BOTAO_REPARO_DESLIGAR = "Desligar o reparo automático";
export const BOTAO_CRISTAIS = "Ver os cristais e as 10 posições";
export const BOTAO_MATADORES = "Matadores de Dragões";
export const BOTAO_ARMADURA = "Armadura do Dragão";

export const TITULO_GERAR = "Gerar a oficina da torre?";
/** @param {number} x @param {number} z @param {number} y0 @param {boolean} jaTem */
export const CONFIRMA_GERAR = (x, z, y0, jaTem) =>
  `Vou montar a oficina centrada em §f${x}, ${z}§r, com a camada mais baixa em y §f${y0}§r (3 abaixo dos seus pés): uma caixa de 41x41 de base e 110 de altura, chão de cimento branco (só onde é ar: a pedra do End fica) e uma torre padrão de obsidiana no meio.\n\n§7Fique na altura do chão da ilha do End e longe dos pilares (mais de 25 blocos), senão os pilares entram na caixa.${jaTem ? "\n§eA oficina anterior continua no mundo; só esta passa a valer." : ""}`;
/** @param {number} lado @param {number} alto */
export const GEROU = (lado, alto) => `§aOficina pronta (${lado}x${lado}x${alto}). §7O contorno aparece em partículas verdes. Edite à vontade; o chão de cimento branco não entra na torre.`;
/** @param {number} n */
export const GEROU_COM_FALHAS = (n) => `§cA oficina saiu com ${n} falha(s) (trecho descarregado?). Chegue perto, espere carregar e gere de novo.`;
/** @param {number} min @param {number} max */
export const ALTURA_RUIM = (min, max) => `§cEssa altura não cabe: a oficina precisa de 110 camadas entre y ${min} e ${max}. Fique mais baixo.`;
export const CAIXA_MOSTRADA = "§7Contorno da oficina nas partículas verdes (uns 25 segundos).";

export const TITULO_SALVAR = "Salvar a torre?";
/** @param {boolean} jaTem */
export const CONFIRMA_SALVAR = (jaTem) =>
  `Vou medir o que você construiu na oficina e salvar como a torre nova.\n\n§7Não entram: o chão de cimento branco e a pedra do End do próprio chão. Acima do chão tudo entra. O ar não apaga nada ao colocar: a torre se enterra na pedra do End.${jaTem ? "\n§eA torre salva antes será substituída (as torres já colocadas só mudam quando você colocar de novo)." : ""}`;
/** @param {number} sx @param {number} sy @param {number} sz @param {number} yCristal */
export const SALVOU = (sx, sy, sz, yCristal) => `§aTorre salva (${sx}x${sy}x${sz}). §7O cristal fica em y=${yCristal}. Use §fColocar a torre nas 10 posições§7 e depois ligue o reparo.`;
export const FALHA_SALVAR = "§cNão consegui salvar (fique perto da oficina, no End, e tente de novo).";

export const TITULO_COLOCAR = "Colocar nas 10 posições?";
export const CONFIRMA_COLOCAR = "Vou pôr a torre salva nas 10 posições dos pilares do End e acertar os cristais do topo. O ar da torre não apaga a pedra do End.\n\n§7Faça com o dragão morto e, de preferência, perto do centro do End (trechos descarregados ficam pendentes).";
/** @param {number} n @param {number} pend */
export const COLOCOU = (n, pend) => `§aColoquei a torre em §f${n}§a de 10 posições${pend ? ` §7(${pend} pendente(s): vá ao centro do End e repita)` : ""}. §7Cristais acertados.`;
export const SEM_TORRE = "§cSalve uma torre antes.";
export const REPARO_LIGADO = "§aReparo automático ligado (refaz a cada luta e enquanto o dragão voa).";
export const REPARO_DESLIGADO = "§7Reparo automático desligado.";

export const TITULO_CRISTAIS = "Cristais do End";
export const SEM_CRISTAIS = "§7Nenhum cristal carregado no End (chegue perto do centro).";
/** @param {{ x: number, y: number, z: number }[]} cs @param {{ x: number, z: number }[]} centros */
export const CRISTAIS_TEXTO = (cs, centros) =>
  [`§7Cristais carregados: §f${cs.length}`, ...cs.slice(0, 20).map((c) => `§8x ${c.x} y ${c.y} z ${c.z}`), "", `§7Posições das torres: ${centros.map((c) => `${c.x},${c.z}`).join(" | ")}`].join("\n");

export const TITULO_MATADORES = "Matadores de Dragões";
export const MATADORES_CORPO = "§7Quem causou 10 ou mais de dano ao dragão ganha a tag e o título, que abrem a Forja do Dragão e o andar 6. O jogo não guarda quem matou antes: aqui você concede à mão.";
export const MATADORES_VAZIO = "§7Ninguém registrado ainda (só vale a partir de agora).";
export const BOTAO_DAR_TAG = "Dar a tag de Matador a alguém";
export const BOTAO_TIRAR_TAG = "Tirar a tag de alguém";
export const ROTULO_NICK = "Nick (online)";
export const NAO_ACHEI = "§cNão achei essa pessoa online.";
/** @param {string} nome @param {boolean} nova */
export const DEU_TAG = (nome, nova) => (nova ? `§a${nome} §7recebeu o título e a tag.` : `§7${nome} já tinha a tag.`);
/** @param {string} nome */
export const TIROU_TAG = (nome) => `§7Tag de matador removida de §f${nome}§7 (o título de conquista fica).`;

export const TITULO_ARMADURA = "Armadura do Dragão";
export const ARMADURA_CORPO = [
  "§fComo se consegue: §7quem matou o dragão (tem a tag) usa a §fForja do Dragão§7 com uma peça de Netherite e Escamas: capacete 3, peitoral 5, calças 4, botas 3. Cada peça fica presa a quem forjou.",
  "§fConjunto completo (as 4 peças, suas): §7Rede do Vazio (no End, a armadura te segura do vazio), Queda do Dragão (sem dano de queda), §fFôlego do Fim§7 (no End o sopro do dragão e os Endermen não machucam), aura e rugido. Nada vale em duelo, minijogo ou espectador.",
  "§7Escamas e peças não entram no leilão nem na comunidade. Desfazer: na forja, a peça volta a Netherite comum.",
].join("\n\n");
export const BOTAO_ESCAMAS = "Receber 15 Escamas do Dragão (teste)";
export const BOTAO_FORJA = "Receber a Forja do Dragão (bloco)";
export const BOTAO_CONJUNTO = "Receber o conjunto do Dragão (4 peças, teste)";
/** @param {string} o */
export const RECEBEU = (o) => `§a${o} §7no seu inventário (o que não coube caiu no chão).`;
export const ITEM_FALTA = "§cEsse item não existe nesta versão do addon.";
