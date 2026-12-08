// @ts-check
// Textos da dimensão da Introdução (vulpus:intro).

export const NOME_DESTINO = "Introdução";
export const CMD_INTRO = "Dono: vai para a dimensão da Introdução (se já estiver lá, volta ao spawn)";
export const BOTAO_PAINEL = "Introdução (construir e configurar)";
export const SEM_DIMENSAO = "A dimensão da Introdução não está disponível neste mundo (veja o console do servidor).";
export const EM_MINIGAME = "Saia do minigame antes de ir para a Introdução.";
/** @param {string} coords */
export const CHEGOU = (coords) =>
  `§aVocê está na dimensão da Introdução (§e${coords}§a). A plataforma é só para começar: construa à vontade. §7Use /gamemode creative para voar. Para voltar: /vulpus:intro`;
export const SAIU = "§aVocê saiu da Introdução.";
/** @param {string} coords */
export const COMANDO_IR = (coords) => `§7Pelo chat do jogo: §f/execute in vulpus:intro run tp @s ${coords}`;

// ---- fluxo de quem chega pela primeira vez (sistemas/intro_dimensao.js)
export const CMD_INTRO_ACOES = "Dono: /vulpus:intro ligar | desligar | ponto1 [raio] | ponto2 [raio] | saida [raio] | testar | status";
export const ACAO_INVALIDA = "§cUse: §f/vulpus:intro §7(ir/voltar), §fligar§7, §fdesligar§7, §fponto1 [raio]§7, §fponto2 [raio]§7, §fsaida [raio]§7, §ftestar §7ou §fstatus§7.";
export const SO_NA_INTRO = "§cEntre na dimensão da Introdução antes (/vulpus:intro).";
export const BLOQUEIO = "§cTermine a introdução primeiro: siga a luz até o fim do caminho.";

/**
 * As falas da Kiza. O áudio de cada uma está em vulpus_rp/sounds/vulpus/intro_kiza_*.ogg (evento em sound_definitions.json); o texto é a
 * legenda no chat e na barra de ação. `seg` é a duração do áudio (para encadear as falas sem uma atropelar a outra).
 * `vulpus_alt` é a outra gravação da fala "vulpus" (troque o som de `vulpus` por ela se preferir).
 */
export const FALAS = Object.freeze({
  boas_vindas: { som: "vulpus.intro.kiza_boas_vindas", seg: 6.4, texto: "§6Kiza§7: §fOlá, que bom que você chegou. Eu sou a Kiza. Pode ficar tranquila, eu vou te mostrar tudo por aqui." },
  vulpus: { som: "vulpus.intro.kiza_vulpus", seg: 10, texto: "§6Kiza§7: §fEssa aqui é a Vulpus, um servidor feito pela comunidade com muita coisa para fazer. Dá para construir, explorar, fazer um clã e até mesmo entrar em guerra." },
  regras: { som: "vulpus.intro.kiza_regras", seg: 9, texto: "§6Kiza§7: §fE antes de você ir, dá uma lida nas regras: respeito é básico por aqui. E depois faça as missões de começo, elas rendem Caudas e te ensinam o resto." },
  procurado: { som: "vulpus.intro.kiza_procurado", seg: 9.5, texto: "§6Kiza§7: §fAh, e fica de olho: quem mata muito vira procurado. Aí tem recompensa pela sua cabeça. Então jogue limpo ou corra bem rápido." },
  vincular: { som: "vulpus.intro.kiza_vincular", seg: 11.2, texto: "§6Kiza§7: §fAgora só falta uma coisa: vincular a sua conta do jogo com o Discord. Assim eu te reconheço, guardo o seu progresso e você recebe os seus prêmios. Siga o passo a passo na tela, é rapidinho." },
  prontinho: { som: "vulpus.intro.kiza_prontinho", seg: 6.9, texto: "§6Kiza§7: §fProntinho, jogador. Agora é com você. Qualquer dúvida é só me chamar no Discord. Boa sorte e divirta-se." },
});

/**
 * Quando cada fala toca (e em que ordem). `chegada`: logo que a pessoa aparece. `ponto1`, `ponto2` e `saida`: quando ela entra na zona que o
 * dono marcou com /vulpus:intro ponto1, ponto2 e saida. A fala `prontinho` toca depois que a conta é vinculada (boas_vindas.js).
 * @type {Readonly<Record<"chegada" | "ponto1" | "ponto2" | "saida", readonly (keyof typeof FALAS)[]>>}
 */
export const ROTEIRO = Object.freeze({
  chegada: ["boas_vindas"],
  ponto1: ["vulpus"],
  ponto2: ["procurado", "regras"],
  saida: ["vincular"],
});
/** Respiro entre uma fala e a seguinte, e antes da primeira fala da chegada e do fim (ticks; 20 = 1 s). */
export const PAUSA_ENTRE_FALAS = 30;
export const ATRASO_CHEGADA = 60;
export const ATRASO_FIM = 20;

/** @param {string} nome */
export const LIBERADO = (nome) => `§aBoa, ${nome}! §7A Toca te espera.`;

export const LIGADA = "§aIntrodução LIGADA: quem entra pela primeira vez passa por ela antes do lobby.";
export const DESLIGADA = "§eIntrodução DESLIGADA: quem entra pela primeira vez vai direto ao spawn, como antes. Quem estava lá dentro foi mandado ao spawn.";
/** @param {string[]} faltas */
export const NAO_PODE_LIGAR = (faltas) => `§cAinda não dá para ligar. Falta:\n§7- ${faltas.join("\n- ")}`;
export const FALTA_DIMENSAO = "a dimensão da Introdução não está disponível neste mundo (veja o console do servidor)";
export const FALTA_SAIDA = "marcar a saída: vá ao fim do caminho e use §f/vulpus:intro saida";
/** @param {string} coords @param {number} r */
export const SAIDA_MARCADA = (coords, r) => `§aSaída marcada em §e${coords} §a(raio ${r}). §7Quem chegar aqui é liberado para o lobby. Faça §f/vulpus:intro testar §7para ver.`;
/** @param {number} n @param {string} coords @param {number} r */
export const PONTO_MARCADO = (n, coords, r) => `§aPonto ${n} marcado em §e${coords} §a(raio ${r}). §7Quem entrar aqui ouve a fala do ponto ${n}. Faça §f/vulpus:intro testar §7para ver.`;
export const SAIDA_RAIO = "§cO raio da saída vai de 1 a 8 blocos.";
export const TESTE_COMECOU = "§eTeste: a Kiza vai falar a chegada. Ande pelos pontos e pela saída (as rodas de chamas no chão) para ouvir cada fala. Nada é gravado.";
export const TESTE_SEM_SAIDA = "§cMarque a saída antes de testar: §f/vulpus:intro saida";
export const TESTE_FIM = "§aTeste: depois da fala do vínculo, um jogador novo seria levado ao spawn para ligar a conta (nada foi gravado).";
/** @param {{ dimensao: boolean, chao: boolean, saida: string | null, ponto1: string | null, ponto2: string | null, ligada: boolean }} e */
export const STATUS = (e) =>
  [
    "§6§lIntrodução: situação",
    `${e.dimensao ? "§a✔" : "§c✖"} §7Dimensão disponível`,
    `${e.chao ? "§a✔" : "§e…"} §7Plataforma inicial ${e.chao ? "pronta" : "(é feita na primeira visita)"}`,
    `${e.ponto1 ? "§a✔" : "§e…"} §7Ponto 1 (fala "Essa aqui é a Vulpus"; a casa das 4 janelas)${e.ponto1 ? ` (${e.ponto1})` : ": use /vulpus:intro ponto1"}`,
    `${e.ponto2 ? "§a✔" : "§e…"} §7Ponto 2 (falas das regras e do procurado; depois da pedra)${e.ponto2 ? ` (${e.ponto2})` : ": use /vulpus:intro ponto2"}`,
    `${e.saida ? "§a✔" : "§c✖"} §7Saída marcada (fala do vínculo; é obrigatória)${e.saida ? ` (${e.saida})` : ": use /vulpus:intro saida"}`,
    `${e.ligada ? "§a✔" : "§e…"} §7Fluxo ${e.ligada ? "LIGADO" : "desligado (/vulpus:intro ligar quando estiver pronto)"}`,
  ].join("\n");

// ---- menu da Introdução
/** @param {string} nome @param {string} onde */
export const CAIXA_MARCADA = (nome, onde) => `§a${nome} marcado: §e${onde}§a. §7Faça §f/vulpus:intro testar §7para ver.`;
/** @param {string} nome */
export const ZONA_NAO_EXISTE = (nome) => `§c${nome} ainda não foi marcado.`;
/** @param {string} nome */
export const ZONA_APAGADA = (nome) => `§7${nome} apagado.`;
export const MENU_TITULO = "Introdução";
export const MENU_CORPO = "§7Marque onde a Kiza fala e onde a introdução termina. Cada zona pode ser um §fcírculo§7 (onde você está + raio) ou uma §fcaixa§7 (dois cantos, ou digitando as coordenadas).";
export const BOTAO_IR = "Ir para a Introdução";
export const BOTAO_SAIR = "Voltar ao spawn";
export const BOTAO_TESTAR = "Testar o fluxo (nada é gravado)";
export const BOTAO_LIGAR = "Ligar a Introdução";
export const BOTAO_DESLIGAR = "Desligar a Introdução";
export const BOTAO_STATUS = "Ver a situação (checklist)";
/** @param {string} nome @param {string | null} onde */
export const BOTAO_ZONA = (nome, onde) => `${nome}: ${onde ? "§a✔ " + onde : "§e… marcar"}`;
export const ZONA_TITULO = (/** @type {string} */ nome) => `Introdução · ${nome}`;
/** @param {string} nome @param {string | null} onde @param {string} fala */
export const ZONA_CORPO = (nome, onde, fala) => `§7${fala}\n\n§fAgora: §7${onde ?? "não marcado"}`;
export const FALA_PONTO1 = "Aqui a Kiza fala: \"Essa aqui é a Vulpus…\" (a casa das 4 janelas).";
export const FALA_PONTO2 = "Aqui a Kiza fala das regras e do procurado (depois da pedra).";
export const FALA_SAIDA = "Fim do caminho: a Kiza fala do vínculo e a pessoa é liberada para o spawn. É obrigatória para ligar.";
export const BOTAO_CIRCULO = "Marcar um círculo onde estou";
export const BOTAO_CANTO1 = "Canto 1 da caixa: aqui";
export const BOTAO_CANTO2 = "Canto 2 da caixa: aqui";
export const BOTAO_DIGITAR = "Digitar as coordenadas (x y z e x2 y2 z2)";
export const BOTAO_IR_ZONA = "Ir até o meio da zona";
export const BOTAO_APAGAR_ZONA = "Apagar esta zona";
export const ROTULO_RAIO = "Raio (1 a 8 blocos)";
export const ROTULO_CANTO1 = "Canto 1 (x y z)";
export const ROTULO_CANTO2 = "Canto 2 (x2 y2 z2)";
export const COORD_INVALIDA = "§cNão entendi as coordenadas. Use três números por canto, por exemplo: 10 64 -20";
export const CANTO1_GUARDADO = (/** @type {string} */ onde) => `§aCanto 1 guardado em §e${onde}§a. §7Vá ao canto oposto e toque em §fCanto 2 da caixa: aqui§7.`;
export const SEM_CANTO1 = "§cMarque primeiro o canto 1 (e esteja na Introdução).";
export const SO_NA_DIM = "§cEntre na Introdução antes (botão Ir para a Introdução).";

// ---- música de fundo (as músicas que o servidor já tem, em loop: Maré, a da chuva de arroz e Sobre Nós 2)
/**
 * Toca uma depois da outra e volta ao começo; `seg` é a duração do arquivo (para emendar). Os sons ficam em sound_definitions.json
 * (`vulpus.intro.musica_*`, sem 3D: o volume é o mesmo em qualquer lugar da Introdução).
 * "Chuva de arroz": a faixa que a equipe indicou não está no servidor; por enquanto toca Aliança (Tribalistas). Para trocar, é só mudar o `som` e a `seg`.
 */
export const MUSICAS = Object.freeze([
  { som: "vulpus.intro.musica_mare", seg: 230.77, nome: "Taka - Maré" },
  { som: "vulpus.intro.musica_chuva_arroz", seg: 251.01, nome: "Aliança (no lugar da Chuva de Arroz)" },
  { som: "vulpus.intro.musica_sobre_nos", seg: 481.72, nome: "Poesia Acústica #2 - Sobre Nós" },
]);
/** Volume constante da música (as falas da Kiza ficam em 1): bem baixinho, por baixo da voz (já foi 0,3: atrapalhava). A Maré tem uma entrada suave gravada no próprio arquivo (tools/gerar_musica_intro.py). */
export const VOLUME_MUSICA = 0.14;
/** Respiro entre uma música e a seguinte (segundos). */
export const PAUSA_MUSICA_S = 1.5;

// ---- teste definitivo
export const BOTAO_DEFINITIVO = "Testar DEFINITIVO (como jogador novo)";
export const DEFINITIVO_COMECOU = "§eTeste DEFINITIVO: você é tratado como um jogador novo (teletransporte, modo aventura, comandos bloqueados, música e falas). Para parar a qualquer hora: §f/vulpus:intro parar§e. Nada é gravado.";
export const SIMULACAO_COMECOU = "§eVocê vai passar pela introdução como uma jogadora nova: modo aventura, comandos e teleportes bloqueados, música e falas da Kiza. No fim você vai ao spawn em sobrevivência (nada é gravado nem entregue).";
export const RECADO_KOPE = "KOPE> eu te amo meu amor ksks, espero q tenha curtido OwO";
export const DEFINITIVO_PARADO = "§7Teste definitivo encerrado. Você voltou ao spawn e ao seu modo de jogo.";
export const DEFINITIVO_FIM = "§aTeste definitivo completo: um jogador novo teria visto a tela do código do vínculo agora (nada foi gravado nem entregue).";
export const DEFINITIVO_JA = "§cVocê já está num teste definitivo. Use §f/vulpus:intro parar§c.";
export const DEFINITIVO_NAO = "§7Você não está num teste definitivo.";
