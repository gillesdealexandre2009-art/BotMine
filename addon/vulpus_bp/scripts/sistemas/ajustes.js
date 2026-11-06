// @ts-check
// Ajustes de cada jogador: scoreboard lateral (e a linha do clã nela), tema do painel (5; 3 do selo
// Kitsune), pedidos de TPA, sons do menu e o visual Kitsune.
// Não importa hud.js: a sidebar percebe a troca sozinha no próximo ciclo.
import { ICONES, TAG_BOOSTER } from "../config.js";
import { registrarComando } from "../core/comandos.js";
import { config, dadosJogador, editarJogador, PECAS_DURABILIDADE, TEMAS_MENU } from "../core/db.js";
import { Hub, Lista, podeUsarTema, temaDoPainel } from "../core/forms.js";
import { erro, ok } from "../core/util.js";
import * as textos from "../textos/ajustes.js";
import * as textosChat from "../textos/chat_modo.js";
import * as textosDur from "../textos/durabilidade.js";
import * as textosExtras from "../textos/kitsune_extras.js";
import * as textosTempo from "../textos/kitsune_tempo.js";
import { menuAbate } from "./abate.js";
import { menuKitsune, temSelo } from "./kitsune.js";
import { menuLojaDecor } from "./loja_decor.js";
import { abrirAtalhoKitsune } from "./kitsune_atalhos.js";
import * as textosDecor from "../textos/loja_decor.js";
import { menuBooster } from "./booster_menu.js";
import { alternarChegada, menuCorMensagem, menuLooks, nomeCorMensagem } from "./kitsune_extras.js";
import { alternarEsconderPets, menuColecao, menuVitrine, petsEscondidos, vitrineDe } from "./pets.js";
import { menuChat, modoChat } from "./chat_modo.js";
import { MODOS } from "./durabilidade.js";
import { alternarMusica } from "./musica.js";
import { alternarEfeitos } from "../core/visual.js";
import { alternarPegadinhas } from "./pegadinhas.js";
import { alternarMaoEsq, mandarParaEsquerda, maoEsqLigada } from "../core/mao_esq.js";
import * as textosMao from "../textos/mao_esquerda.js";

/** @typedef {import("@minecraft/server").Player} Player */
/** @typedef {import("../core/db.js").Tema} Tema */

/** Raposinha de cada tema na escolha. @type {Readonly<Record<Tema, string>>} */
const ICONE_TEMA = Object.freeze({
  laranja: ICONES.temaLaranja,
  black: ICONES.temaBlack,
  sakura: ICONES.temaSakura,
  lunar: ICONES.temaLunar,
  espirito: ICONES.temaEspirito,
});

/**
 * Scoreboard lateral ligada para o jogador (sem escolha própria, vale o hudPadrao da staff).
 * @param {Player | string} player
 * @returns {boolean}
 */
export function hudLigada(player) {
  return dadosJogador(player).ajustes.hud ?? config().hudPadrao;
}

/**
 * Liga ou desliga a scoreboard lateral e avisa.
 * @param {Player} player
 */
function alternarHud(player) {
  const ligada = !hudLigada(player);
  editarJogador(player, (d) => {
    d.ajustes.hud = ligada;
  });
  ok(player, textos.HUD_MUDOU(ligada));
}

/** @param {boolean} ligado */
const icone = (ligado) => (ligado ? ICONES.sim : ICONES.nao);

/**
 * Escolha do tema do painel: os 5, com os de Kitsune travados (cadeado) para quem não tem o selo.
 * Escolher reabre a lista já no tema novo; o travado explica que é cosmético de quem apoia no Discord.
 * @param {Player} player
 * @param {() => any} [voltar]
 */
export async function menuTemas(player, voltar) {
  const atual = temaDoPainel(player);
  const aqui = (/** @type {Player} */ p) => menuTemas(p, voltar);
  const lista = new Lista(textos.TITULO_TEMAS).texto(textos.CORPO_TEMAS(podeUsarTema(player, "sakura")));
  for (const tema of TEMAS_MENU) {
    const livre = podeUsarTema(player, tema);
    lista.botao(textos.BOTAO_ESCOLHA_TEMA(tema, tema === atual, livre), livre ? ICONE_TEMA[tema] : ICONES.cadeado, async (p) => {
      if (!podeUsarTema(p, tema)) {
        await new Lista(textos.TITULO_TEMA_KITSUNE).texto(textos.TEMA_SO_KITSUNE).voltar(aqui).abrir(p);
        return;
      }
      if (tema !== temaDoPainel(p)) {
        editarJogador(p, (d) => {
          d.ajustes.tema = tema;
        });
        ok(p, textos.TEMA_MUDOU(tema));
      }
      await aqui(p);
    });
  }
  await lista.voltar(voltar).abrir(player);
}

/**
 * Lista de alternâncias; cada clique troca o valor e reabre o menu com o estado novo
 * (o tema abre a escolha, que já reabre no tema novo).
 * @param {Player} player
 * @param {() => any} [voltar]
 */
export async function menuAjustes(player, voltar) {
  const { tpa, sons, cla, pegadinhas, musica, efeitos, durabilidade } = dadosJogador(player).ajustes;
  const tema = temaDoPainel(player);
  const hud = hudLigada(player);
  /** @param {(p: Player) => void} trocar */
  const eReabrir = (trocar) => async (/** @type {Player} */ p) => {
    trocar(p);
    await menuAjustes(p, voltar);
  };
  const lista = new Lista(textos.TITULO)
    .texto(textos.CORPO)
    .botao(textos.BOTAO_HUD(hud), icone(hud), eReabrir(alternarHud))
    .botao(textosDur.BOTAO_DURABILIDADE(durabilidade), icone(durabilidade !== "desligado"), (p) => menuDurabilidade(p, () => menuAjustes(p, voltar)))
    .botao(textosChat.BOTAO_AJUSTE(modoChat(player)), ICONES.sim, (p) => menuChat(p, () => menuAjustes(p, voltar)))
    .botao(textos.BOTAO_TEMA(tema), ICONE_TEMA[tema], (p) => menuTemas(p, () => menuAjustes(p, voltar)))
    .botao(
      textos.BOTAO_TPA(tpa),
      icone(tpa),
      eReabrir((p) => {
        editarJogador(p, (d) => {
          d.ajustes.tpa = !tpa;
        });
        ok(p, textos.TPA_MUDOU(!tpa));
      }),
    )
    .botao(
      textos.BOTAO_SONS(sons),
      icone(sons),
      eReabrir((p) => {
        editarJogador(p, (d) => {
          d.ajustes.sons = !sons;
        });
        ok(p, textos.SONS_MUDOU(!sons));
      }),
    )
    .botao(
      textos.BOTAO_PEGADINHAS(pegadinhas),
      icone(pegadinhas),
      eReabrir((p) => {
        ok(p, textos.PEGADINHAS_MUDOU(alternarPegadinhas(p)));
      }),
    )
    .botao(
      textos.BOTAO_MUSICA(musica),
      icone(musica),
      eReabrir((p) => {
        ok(p, textos.MUSICA_MUDOU(alternarMusica(p)));
      }),
    )
    .botao(
      textos.BOTAO_EFEITOS(efeitos),
      icone(efeitos),
      eReabrir((p) => {
        ok(p, textos.EFEITOS_MUDOU(alternarEfeitos(p)));
      }),
    )
    .botao(
      textosMao.BOTAO(maoEsqLigada(player)),
      icone(maoEsqLigada(player)),
      eReabrir((p) => {
        const ligada = alternarMaoEsq(p);
        ok(p, textosMao.MUDOU(ligada));
        if (ligada) p.sendMessage(textosMao.COMO_USAR);
      }),
    )
    .botao(
      textosMao.BOTAO_ESQ,
      ICONES.sim,
      eReabrir((p) => {
        const r = mandarParaEsquerda(p);
        if (r.ok) ok(p, r.texto);
        else erro(p, r.texto);
      }),
    )
    .botao(
      textos.BOTAO_CLA(cla),
      icone(cla),
      eReabrir((p) => {
        editarJogador(p, (d) => {
          d.ajustes.cla = !cla;
        });
        ok(p, textos.CLA_MUDOU(!cla));
      }),
    )
    .botao(textos.BOTAO_KITSUNE, ICONES.kitsune, (p) => menuCantoKitsune(p, () => menuAjustes(p, voltar)));
  // o Cantinho Booster fica logo abaixo do Kitsune (cada um tem o seu: Booster não é Kitsune e Kitsune não é Booster); quem ainda não é vê o que ganha
  lista.botao(`§d✦ Cantinho Booster${player.hasTag(TAG_BOOSTER) ? "" : " §8(veja os mimos)"}`, ICONES.kitsune, (p) => menuBooster(p, () => menuAjustes(p, voltar)));
  await lista.voltar(voltar).abrir(player);
}

/**
 * Durabilidade no HUD: o modo (placar e aviso / só aviso / desligado) e quais itens ganham linha.
 * Cada clique troca e reabre.
 * @param {Player} player
 * @param {() => any} [voltar]
 */
export async function menuDurabilidade(player, voltar) {
  const { durabilidade, durabilidadePecas } = dadosJogador(player).ajustes;
  const aqui = (/** @type {Player} */ p) => menuDurabilidade(p, voltar);
  const lista = new Lista(textosDur.TITULO_MENU).texto(textosDur.CORPO_MENU(durabilidade, durabilidadePecas.length));
  lista.botao(textosDur.BOTAO_MODO(durabilidade), icone(durabilidade !== "desligado"), async (p) => {
    const proximo = MODOS[(MODOS.indexOf(durabilidade) + 1) % MODOS.length];
    editarJogador(p, (d) => {
      d.ajustes.durabilidade = proximo;
    });
    ok(p, textosDur.DURABILIDADE_MUDOU(proximo));
    await aqui(p);
  });
  for (const id of PECAS_DURABILIDADE) {
    const ligado = durabilidadePecas.includes(id);
    lista.botao(textosDur.BOTAO_PECA(id, ligado), icone(ligado), async (p) => {
      editarJogador(p, (d) => {
        const atual = d.ajustes.durabilidadePecas;
        d.ajustes.durabilidadePecas = PECAS_DURABILIDADE.filter((x) => (x === id ? !ligado : atual.includes(x)));
      });
      await aqui(p);
    });
  }
  const todos = durabilidadePecas.length === PECAS_DURABILIDADE.length;
  lista.botao(todos ? textosDur.BOTAO_NADA : textosDur.BOTAO_TUDO, icone(!todos), async (p) => {
    editarJogador(p, (d) => {
      d.ajustes.durabilidadePecas = todos ? [] : [...PECAS_DURABILIDADE];
    });
    await aqui(p);
  });
  await lista.voltar(voltar).abrir(player);
}

/**
 * Cantinho Kitsune: o hub do selo, no mesmo formato do menu inicial. Reúne tudo o que é de Kitsune; o que vive em outros lugares
 * (clã, Eras) aparece aqui como atalho, e o original continua onde sempre esteve.
 * @param {Player} player
 * @param {() => any} [voltar]
 */
export async function menuCantoKitsune(player, voltar) {
  const tem = temSelo(player);
  const aqui = () => menuCantoKitsune(player, voltar);
  /** Só quem tem o selo usa; os outros recebem o aviso e voltam ao hub. @param {(p: Player) => any} fn */
  const so = (fn) => async (/** @type {Player} */ p) => {
    if (!temSelo(p)) {
      erro(p, textos.BLOQUEADO_KITSUNE);
      return aqui();
    }
    return fn(p);
  };
  // selo com prazo (dado por um dono ou comprado): mostra quando expira
  const ate = player.getDynamicProperty("vulpus:kitsune_ate");
  const aviso = typeof ate === "number" && ate > Date.now() ? `\n\n${textosTempo.LINHA_MENU(ate - Date.now(), ate)}` : "";
  const corpo = `${textos.CANTO_INTRO}${tem ? "" : textos.CANTO_SEM_SELO}${aviso}`;
  await new Hub()
    .titulo(textos.TITULO_CANTO)
    .texto(corpo)
    .slot(0, { texto: textos.HUB_NOME, icone: ICONES.apelido, acao: (p) => menuKitsune(p, aqui) })
    .slot(1, { texto: textos.HUB_LOOKS, icone: "textures/items/leather_chestplate", acao: (p) => menuLooks(p, aqui) })
    .slot(2, { texto: textos.HUB_PAINEL, icone: ICONES.temaSakura, acao: (p) => menuTemas(p, aqui) })
    .slot(3, { texto: textos.HUB_CHAT, icone: ICONES.anuncios, acao: (p) => menuChatKitsune(p, aqui) })
    .slot(4, { texto: textos.HUB_PETS, icone: ICONES.perfil, acao: (p) => menuPetsKitsune(p, aqui) })
    .slot(5, { texto: textosDecor.BOTAO_CANTO, icone: "textures/vulpus/decor/torii_mini", acao: so((p) => menuLojaDecor(p, aqui)) })
    .slot(6, { texto: textos.HUB_CLA, icone: ICONES.claHub, acao: (p) => abrirAtalhoKitsune("cla", p, aqui) })
    .slot(7, { texto: textos.HUB_ERA, icone: ICONES.tempo, acao: (p) => abrirAtalhoKitsune("era", p, aqui) })
    .slot(8, { texto: textos.HUB_VANTAGENS, icone: ICONES.ranks, acao: (p) => menuVantagens(p, aqui) })
    .slot(9, voltar ? { texto: textos.HUB_VOLTAR, icone: ICONES.retornar, acao: () => voltar() } : undefined)
    .abrir(player);
}

/**
 * Cor da mensagem do chat e efeito de chegada e saída.
 * @param {Player} player
 * @param {() => any} voltar
 */
async function menuChatKitsune(player, voltar) {
  const aqui = () => menuChatKitsune(player, voltar);
  /** @param {(p: Player) => any} fn */
  const so = (fn) => async (/** @type {Player} */ p) => {
    if (!temSelo(p)) {
      erro(p, textos.BLOQUEADO_KITSUNE);
      return aqui();
    }
    return fn(p);
  };
  await new Lista(textos.TITULO_CHAT_KITSUNE)
    .texto(textos.CORPO_CHAT_KITSUNE)
    .botao(textosExtras.BOTAO_COR_MSG(nomeCorMensagem(player)), ICONES.tema, so((p) => menuCorMensagem(p, aqui)))
    .botao(textosExtras.BOTAO_CHEGADA(dadosJogador(player).extras.chegada), ICONES.kitsune, so(async (p) => {
      alternarChegada(p);
      await aqui();
    }))
    .voltar(voltar)
    .abrir(player);
}

/**
 * Pets: esconder ou mostrar, coleção e pet de vitrine.
 * @param {Player} player
 * @param {() => any} voltar
 */
async function menuPetsKitsune(player, voltar) {
  const aqui = () => menuPetsKitsune(player, voltar);
  const escondidos = petsEscondidos(player);
  /** @param {(p: Player) => any} fn */
  const so = (fn) => async (/** @type {Player} */ p) => {
    if (!temSelo(p)) {
      erro(p, textos.BLOQUEADO_KITSUNE);
      return aqui();
    }
    return fn(p);
  };
  await new Lista(textos.TITULO_PETS_KITSUNE)
    .texto(textos.CORPO_PETS_KITSUNE)
    .botao(textos.BOTAO_CANTO_PETS(escondidos), ICONES.perfil, so(async (p) => {
      alternarEsconderPets(p);
      await aqui();
    }))
    .botao(textos.BOTAO_CANTO_PETS_COLECAO, ICONES.perfil, (p) => menuColecao(p, aqui))
    .botao(textosExtras.BOTAO_VITRINE(vitrineDe(player)?.nome ?? ""), ICONES.perfil, so((p) => menuVitrine(p, aqui)))
    .voltar(voltar)
    .abrir(player);
}

/**
 * Lista de tudo o que o selo libera, para quem tem e para quem ainda não tem.
 * @param {Player} player
 * @param {() => any} voltar
 */
async function menuVantagens(player, voltar) {
  const tem = temSelo(player);
  const lote = config().petKitsuneLote;
  const escondidos = petsEscondidos(player);
  await new Lista(textos.TITULO_VANTAGENS)
    .texto(`${textos.CANTO_LISTA(tem, lote, escondidos)}${textos.VANTAGENS_RODAPE}${tem ? "" : textos.CANTO_SEM_SELO}`)
    .voltar(voltar)
    .abrir(player);
}

registrarComando({ nome: "hud", descricao: textos.DESC_HUD }, (p) => alternarHud(p));
registrarComando({ nome: "cantinho", descricao: textos.DESC_KITSUNE }, (p) => menuCantoKitsune(p));
