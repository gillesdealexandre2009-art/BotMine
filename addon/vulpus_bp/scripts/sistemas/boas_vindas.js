// @ts-check
// Boas-vindas: título na primeira entrada, "que bom te ver de novo" nas outras e o item do menu
// sempre no inventário (travado, fica na morte).
import { ItemLockMode, ItemStack, system, world } from "@minecraft/server";
import { ITEM_MENU } from "../config.js";
import { registrarComando } from "../core/comandos.js";
import { config, dadosJogador, editarJogador } from "../core/db.js";
import { anel, nuvem } from "../core/efeitos.js";
import { online } from "../core/jogadores.js";
import { TAG_CHEGADA_PENDENTE, vinculoResolvido } from "../core/ponte_estado.js";
import { mostrarTitulo } from "../core/tela.js";
import { diaBrasilia, erro, msg, ok, registrarErro, som } from "../core/util.js";
import * as textos from "../textos/boas_vindas.js";
import * as textosNovato from "../textos/novato.js";
import { adicionarCaudas } from "./caudas.js";
import { reiniciarNovato } from "./novato.js";
import { aoLiberarIntro, aoTesteDefinitivo, falaProntinho, introDevida, iniciarIntro, naIntro, refazerIntroSeListado, simularNovatoSeListado } from "./intro_dimensao.js";

/** @typedef {import("@minecraft/server").Player} Player */
/** @typedef {"entregue" | "tinha" | "cheio"} ResultadoItem */

/** Espera o cliente terminar de carregar antes do título (no tick da entrada ele não aparece). */
const TICKS_ATE_SAUDAR = 40;
/** Título: entrada, permanência e saída, em ticks. */
const TEMPOS_TITULO = { entrada: 10, fica: 80, saida: 20 };

/** Cores das chamas da cena de chegada (laranja e dourado, as da raposa). */
const CHAMAS = [
  { red: 1, green: 0.5, blue: 0.08 },
  { red: 1, green: 0.78, blue: 0.22 },
];
/** Kit de começo: modesto de propósito (só o básico de sobrevivência). @type {[string, number][]} */
const KIT = [
  ["minecraft:bread", 16],
  ["minecraft:torch", 16],
  ["minecraft:stone_pickaxe", 1],
  ["minecraft:stone_axe", 1],
  ["minecraft:stone_sword", 1],
];
/** Quanto cada pessoa pode ganhar cumprimentando por dia (a meta é incentivar o chat, não render). */
const CUMPRIMENTOS_DIA = 3;

/** Novato que acabou de chegar e quem já foi pago por cumprimentá-lo. @type {{ id: string, nome: string, ate: number, pagos: Set<string> } | undefined} */
let janela;
/** Cumprimentos pagos por pessoa no dia. @type {Map<string, { dia: string, n: number }>} */
const cumprimentosDoDia = new Map();

/**
 * Cena de chegada: tela que clareia, três pulsos de chamas e faíscas em volta, e sons da raposa.
 * @param {Player} player
 */
function cenaDeChegada(player) {
  try {
    player.camera.fade({ fadeColor: { red: 0.45, green: 0.2, blue: 0.04 }, fadeTime: { fadeInTime: 0, holdTime: 0.1, fadeOutTime: 1.2 } });
  } catch (e) {
    registrarErro("Boas-vindas: fade", e);
  }
  som(player, "mob.fox.ambient", { pitch: 1.4, volume: 0.8 });
  som(player, "firework.twinkle", { pitch: 1.2, volume: 0.7 });
  [0, 10, 20].forEach((atraso, i) => {
    system.runTimeout(() => {
      try {
        if (!player.isValid) return;
        const c = player.location;
        const dim = player.dimension;
        if (anel(dim, c, { raio: 1 + i * 0.5, n: 16, y: 0.05 + i * 0.3 }, "minecraft:colored_flame_particle", CHAMAS)) {
          nuvem(dim, c, { n: 8, largura: 0.7, y0: 0.6 + i * 0.4, alto: 1.4 }, "minecraft:endrod");
        }
        if (i === 1) som(player, "mob.fox.ambient", { pitch: 1.6, volume: 0.6 });
      } catch (e) {
        registrarErro("Boas-vindas: cena", e);
      }
    }, atraso);
  });
}

/**
 * Kit de começo (uma vez, na primeira entrada). O que não couber cai aos pés.
 * @param {Player} player
 */
function entregarKit(player) {
  const inventario = player.getComponent("minecraft:inventory")?.container;
  if (!inventario?.isValid) return;
  let caiu = false;
  for (const [id, qtd] of KIT) {
    const sobra = inventario.addItem(new ItemStack(id, qtd));
    if (sobra) {
      player.dimension.spawnItem(sobra, player.location);
      caiu = true;
    }
  }
  msg(player, textos.KIT_ENTREGUE);
  if (caiu) msg(player, textos.KIT_CHAO);
}

/**
 * Teste do painel do dono: mostra para o próprio dono tudo o que um jogador novo vê (cena, título, mensagem, aviso e kit),
 * sem entregar item, pagar Caudas, abrir a janela de cumprimentos, avisar os outros nem gravar dado nenhum.
 * @param {Player} player
 */
export function simularChegada(player) {
  const cfg = config();
  msg(player, textos.TESTE_INICIO);
  cenaDeChegada(player);
  mostrarTitulo(player, textos.TITULO_PRIMEIRA, { ...TEMPOS_TITULO, subtitulo: textos.SUBTITULO_PRIMEIRA(player.name) });
  msg(player, textos.CHAT_PRIMEIRA(player.name));
  /** @param {number} tick @param {() => void} fn */
  const depois = (tick, fn) =>
    system.runTimeout(() => {
      try {
        if (player.isValid) fn();
      } catch (e) {
        registrarErro("Boas-vindas: teste", e);
      }
    }, tick);
  depois(60, () => msg(player, textos.TESTE_ANUNCIO(player.name) + textos.DICA_CUMPRIMENTO(cfg.boasVindasMax > 0 ? cfg.boasVindasCaudas : 0)));
  depois(90, () => msg(player, textos.TESTE_KIT(KIT.map(([id, qtd]) => `${qtd}x ${id.replace("minecraft:", "")}`).join(", "))));
  depois(120, () => msg(player, textos.TESTE_CUMPRIMENTO("Novato", cfg.boasVindasCaudas)));
  depois(150, () => mostrarTitulo(player, textosNovato.TITULO_CHEGADA, { subtitulo: textosNovato.SUBTITULO_CHEGADA(player.name) }));
  depois(260, () => msg(player, textos.TESTE_FIM));
}

/**
 * Avisa o servidor e abre a janela em que quem cumprimenta no chat ganha Caudas.
 * @param {Player} novo
 */
function anunciarChegada(novo) {
  const cfg = config();
  if (!cfg.boasVindasLigada) return;
  const tempo = Math.max(10, cfg.boasVindasSeg) * 1000;
  const bonus = cfg.boasVindasMax > 0 && cfg.boasVindasCaudas > 0 ? cfg.boasVindasCaudas : 0;
  janela = { id: novo.id, nome: novo.name, ate: Date.now() + tempo, pagos: new Set() };
  for (const p of online()) {
    if (p.id === novo.id) continue;
    p.sendMessage(textos.ANUNCIO_NOVO(novo.name) + textos.DICA_CUMPRIMENTO(bonus));
  }
}

/**
 * Chamado a cada mensagem do chat global: paga quem cumprimenta o novato (só os primeiros, uma vez cada, com teto por dia).
 * Ignora quem também é novo (contas novas não se cumprimentam para ganhar Caudas).
 * @param {Player} autor
 */
export function aoFalarNoChat(autor) {
  try {
    const cfg = config();
    if (!janela || Date.now() > janela.ate || autor.id === janela.id || janela.pagos.has(autor.id)) return;
    if (!cfg.boasVindasLigada || cfg.boasVindasCaudas <= 0 || janela.pagos.size >= cfg.boasVindasMax) return;
    const primeira = dadosJogador(autor).primeira;
    if (!primeira || Date.now() - primeira < 86_400_000) return;
    const dia = diaBrasilia(Date.now());
    const hoje = cumprimentosDoDia.get(autor.id);
    const n = hoje && hoje.dia === dia ? hoje.n : 0;
    if (n >= CUMPRIMENTOS_DIA) return;
    janela.pagos.add(autor.id);
    cumprimentosDoDia.set(autor.id, { dia, n: n + 1 });
    adicionarCaudas(autor, cfg.boasVindasCaudas);
    msg(autor, textos.CUMPRIMENTOU(janela.nome, cfg.boasVindasCaudas));
    som(autor, "random.orb", { volume: 0.6 });
  } catch (e) {
    registrarErro("Boas-vindas: cumprimento", e);
  }
}

/**
 * Tem algum item do menu no inventário.
 * @param {import("@minecraft/server").Container} inventario
 */
function temItem(inventario) {
  for (let i = 0; i < inventario.size; i++) {
    if (inventario.getItem(i)?.typeId === ITEM_MENU) return true;
  }
  return false;
}

/**
 * Entrega o item do menu se não houver um no inventário. Avisa quando entrega ou quando falta espaço.
 * @param {Player} player
 * @returns {ResultadoItem}
 */
export function garantirItem(player) {
  const inventario = player.getComponent("minecraft:inventory")?.container;
  if (!inventario?.isValid) return "cheio";
  if (temItem(inventario)) return "tinha";
  const item = new ItemStack(ITEM_MENU, 1);
  item.lockMode = ItemLockMode.inventory;
  item.keepOnDeath = true;
  item.setLore([textos.LORE_ITEM]);
  if (inventario.addItem(item)) {
    erro(player, textos.ITEM_SEM_ESPACO);
    return "cheio";
  }
  editarJogador(player, (d) => {
    d.recebeuItem = true;
  });
  msg(player, textos.ITEM_ENTREGUE);
  return "entregue";
}

// TAG_CHEGADA_PENDENTE: quem entrou pela primeira vez e ainda não recebeu a chegada completa. Vale entre sessões: quem fecha o jogo na tela do
// código a recebe ao voltar e vincular.

/**
 * A chegada completa da primeira vez: título, aviso no chat, cena, kit e anúncio para o servidor. Só acontece DEPOIS que a conta é
 * vinculada (antes disso a pessoa está com a tela preta e não consegue conversar; o "bem-vindo" do chat ficaria sem resposta).
 * @param {Player} player
 */
function concluirChegada(player) {
  if (!player.hasTag(TAG_CHEGADA_PENDENTE)) return; // já foi feita
  player.removeTag(TAG_CHEGADA_PENDENTE);
  mostrarTitulo(player, textos.TITULO_PRIMEIRA, { ...TEMPOS_TITULO, subtitulo: textos.SUBTITULO_PRIMEIRA(player.name) });
  msg(player, textos.CHAT_PRIMEIRA(player.name));
  cenaDeChegada(player);
  if (config().kitBoasVindas) entregarKit(player);
  anunciarChegada(player);
  falaProntinho(player); // quem fez a introdução ouve o "Prontinho" da Kiza
}

/** Espera o vínculo da conta ser resolvido (ligada, ou nem obrigatório) e então roda `fn`. Para se a pessoa sair. @param {Player} player @param {(p: Player) => void} fn */
function aguardarVinculo(player, fn) {
  const run = system.runInterval(() => {
    try {
      if (!player.isValid) return system.clearRun(run);
      if (!vinculoResolvido(player)) return;
      system.clearRun(run);
      fn(player);
    } catch (e) {
      system.clearRun(run);
      registrarErro("Boas-vindas: espera do vínculo", e);
    }
  }, 20);
}
// com a introdução, a espera só começa quando a pessoa sai dela
aoLiberarIntro((p) => aguardarVinculo(p, concluirChegada));
// o teste DEFINITIVO do dono termina mostrando a chegada completa de mentira (sem entregar kit, pagar nem avisar o servidor)
aoTesteDefinitivo((p) => simularChegada(p));

/** De quanto em quanto tempo a introdução tenta de novo quando o teletransporte foi recusado (ticks). */
const TICKS_RETENTAR_INTRO = 80;

/**
 * Leva a pessoa à introdução. Se ela DEVE fazê-la (fluxo valendo) e o teletransporte foi recusado (combate, minigame, espera...), tenta de novo
 * a cada 4 s até conseguir ou ela sair do jogo (a chegada continua pendente e volta a tentar na próxima entrada). Só cai no fluxo antigo (chegada
 * direto, sem introdução) quando a introdução não vale para a pessoa: desligada, equipe ou já feita. Antes, UMA recusa fazia o novato pular a introdução.
 * @param {Player} player
 * @param {number} [tentativa]
 */
function levarParaIntro(player, tentativa = 0) {
  try {
    if (!player.isValid || !player.hasTag(TAG_CHEGADA_PENDENTE) || naIntro(player)) return;
    if (!introDevida(player)) return aguardarVinculo(player, concluirChegada);
    if (iniciarIntro(player)) return;
    if (tentativa === 0) console.warn(`[Vulpus] Introdução: ${player.name} ainda não foi levado; vou tentar de novo a cada 4 s`);
    system.runTimeout(() => levarParaIntro(player, tentativa + 1), TICKS_RETENTAR_INTRO);
  } catch (e) {
    registrarErro("Boas-vindas: levar para a introdução", e);
  }
}

/**
 * Entrada no mundo: registra as datas, saúda e confere o item.
 * @param {Player} player
 */
function receber(player) {
  const agora = Date.now();
  const primeiraVez = !dadosJogador(player).primeira;
  editarJogador(player, (d) => {
    if (primeiraVez) d.primeira = agora;
    d.ultimaVez = agora;
  });
  if (primeiraVez) player.addTag(TAG_CHEGADA_PENDENTE);
  else if (refazerIntroSeListado(player)) reiniciarNovato(player); // perdeu a introdução: refaz tudo, uma vez (intro_dimensao.js)
  else player.onScreenDisplay.setActionBar(textos.BARRA_RETORNO(player.name));
  if (player.hasTag(TAG_CHEGADA_PENDENTE)) {
    // com a introdução ligada a pessoa vai primeiro para ela (ou continua nela, se fechou o jogo no meio). Quem já tinha entrado antes mas
    // ainda não terminou a chegada (fechou o jogo na tela do código, ou entrou antes da introdução ser ligada) também é levado, não só quem entra pela primeira vez
    levarParaIntro(player);
  }
  garantirItem(player);
}

world.afterEvents.playerSpawn.subscribe(({ player, initialSpawn }) => {
  system.runTimeout(() => {
    if (!player.isValid) return;
    try {
      if (initialSpawn) {
        receber(player);
        system.runTimeout(() => player.isValid && simularNovatoSeListado(player), 20); // staff da lista passa pela introdução como jogador novo
      } else garantirItem(player);
    } catch (e) {
      registrarErro("Boas-vindas", e);
    }
  }, initialSpawn ? TICKS_ATE_SAUDAR : 1);
});

registrarComando({ nome: "item", descricao: textos.DESC_ITEM }, (p) => {
  if (garantirItem(p) === "tinha") ok(p, textos.ITEM_JA_TEM);
});
