// @ts-check
// Modo Staff: Staff, Headers e Admin viram espectadores para acompanhar o servidor SEM ver coordenadas.
// Ao entrar, o lugar e o modo de jogo de antes são guardados (no mundo, sobrevive a reinício) e a pessoa volta neles ao sair.
// Dentro do modo: coordenadas somem do placar (hud.js), só este menu abre (menu.js, staff.js, dono.js) e a pessoa vai até um
// jogador online escolhendo o NOME na lista, sem ver onde ele está. Cada entrada, saída e visita vai para o log da equipe e para o Discord.
import { GameMode, Player, system, world } from "@minecraft/server";
import { ICONES, TAG_MODO_STAFF } from "../config.js";
import { registrarComando } from "../core/comandos.js";
import { lerMundo, salvarMundo } from "../core/db.js";
import { ehDono } from "../core/dono.js";
import { emitir } from "../core/eventos.js";
import { confirmar, Lista } from "../core/forms.js";
import { online, outros, porId, TAG_SUMIDO } from "../core/jogadores.js";
import { ehStaff, emModoStaff } from "../core/permissoes.js";
import { erro, msg, nomeDimensao, ok, registrarErro, som } from "../core/util.js";
import * as textos from "../textos/modo_staff.js";
import { CARGOS, cargoDe } from "./identidade.js";
import { logEquipe, registrarLogEquipe } from "./log_equipe.js";
import { menuManual } from "./manual_equipe.js";
import { emMinigame } from "./mg_estado.js";

/** @typedef {{ x: number, y: number, z: number, d: string, rx: number, ry: number, gm: string, t: number }} Guardado */

const CHAVE = "vulpus:modostaff";
const TICKS_VIGIA = 40;

/** Cargos que usam o modo: Admin, Header Staff, Staff e Header Helper (Helper comum não). */
const CARGOS_COM_MODO = new Set(["admin", "staff_header", "staff", "helper_header"]);

/**
 * Pode usar o modo Staff? Pelo cargo, por ser staff (operador, tag) ou dono.
 * @param {Player} player
 */
export function podeModoStaff(player) {
  const cargo = cargoDe(player);
  return (cargo !== null && CARGOS_COM_MODO.has(cargo)) || ehStaff(player) || ehDono(player);
}

/** @returns {Record<string, Guardado>} */
function lerGuardados() {
  const lido = lerMundo(CHAVE, {});
  return lido && typeof lido === "object" && !Array.isArray(lido) ? lido : {};
}

/** @param {string} id @param {Guardado | null} valor */
function gravar(id, valor) {
  const todos = lerGuardados();
  if (valor) todos[id] = valor;
  else delete todos[id];
  salvarMundo(CHAVE, todos);
}

/** @param {string} id @returns {Guardado | undefined} */
function guardadoDe(id) {
  return lerGuardados()[id];
}

/** Chave do cargo para o Discord (staff_header, staff...); "" se for só permissão de mundo. @param {Player} player */
const chaveDoCargo = (player) => cargoDe(player) ?? "";

/**
 * @param {Player} player
 * @returns {boolean} se entrou
 */
export function entrarModoStaff(player) {
  if (!podeModoStaff(player)) {
    erro(player, textos.SO_EQUIPE);
    return false;
  }
  if (emModoStaff(player)) {
    msg(player, textos.JA_ESTA);
    return false;
  }
  if (emMinigame(player)) {
    erro(player, textos.EM_MINIGAME);
    return false;
  }
  try {
    const p = player.location;
    const r = player.getRotation();
    const gm = String(player.getGameMode());
    gravar(player.id, {
      x: p.x,
      y: p.y,
      z: p.z,
      d: player.dimension.id,
      rx: r.x,
      ry: r.y,
      gm: gm === GameMode.Spectator ? GameMode.Survival : gm,
      t: Date.now(),
    });
    player.addTag(TAG_MODO_STAFF);
    player.setGameMode(GameMode.Spectator);
  } catch (e) {
    registrarErro("Modo Staff: entrar", e);
    erro(player, "Não consegui entrar no modo Staff agora. Tente de novo.");
    return false;
  }
  ok(player, textos.ENTROU);
  som(player, "random.orb", { volume: 0.6 });
  registrarLogEquipe(player.name, "entrou no modo Staff");
  emitir("staff_modo", { nome: player.name, acao: "entrou", cargo: chaveDoCargo(player) });
  return true;
}

/**
 * Sai do modo e devolve a pessoa ao lugar guardado.
 * @param {Player} player
 * @param {string} [aviso]  mensagem no lugar da padrão (ex.: o cargo mudou)
 * @returns {boolean} se saiu
 */
export function sairModoStaff(player, aviso) {
  if (!emModoStaff(player)) {
    msg(player, textos.NAO_ESTA);
    return false;
  }
  const g = guardadoDe(player.id);
  let semLugar = false;
  try {
    if (g) {
      try {
        player.teleport({ x: g.x, y: g.y, z: g.z }, { dimension: world.getDimension(g.d), rotation: { x: g.rx, y: g.ry } });
      } catch (e) {
        registrarErro("Modo Staff: voltar ao lugar", e);
        semLugar = true;
      }
    } else semLugar = true;
    if (semLugar) {
      const s = world.getDefaultSpawnLocation();
      player.teleport({ x: s.x + 0.5, y: s.y, z: s.z + 0.5 }, { dimension: world.getDimension("minecraft:overworld") });
    }
    const anterior = g ? /** @type {any} */ (GameMode)[g.gm] : undefined;
    player.setGameMode(anterior ?? GameMode.Survival);
    player.removeTag(TAG_MODO_STAFF);
    gravar(player.id, null);
  } catch (e) {
    registrarErro("Modo Staff: sair", e);
    erro(player, "Não consegui sair do modo Staff agora. Tente de novo.");
    return false;
  }
  const segundos = g ? Math.max(0, Math.floor((Date.now() - g.t) / 1000)) : 0;
  if (aviso) msg(player, aviso);
  else ok(player, textos.SAIU(segundos));
  if (semLugar) msg(player, textos.SAIU_SEM_LUGAR);
  som(player, "random.orb", { volume: 0.6 });
  registrarLogEquipe(player.name, "saiu do modo Staff", `${Math.round(segundos / 60)} min`);
  emitir("staff_modo", { nome: player.name, acao: "saiu", cargo: chaveDoCargo(player), dur: segundos });
  return true;
}

/**
 * Vai até um jogador online, sem mostrar onde ele está.
 * @param {Player} player
 * @param {string} alvoId
 * @returns {boolean}
 */
export function irAteJogador(player, alvoId) {
  if (!emModoStaff(player)) {
    msg(player, textos.NAO_ESTA);
    return false;
  }
  const alvo = porId(alvoId);
  if (!alvo || !alvo.isValid || alvo.id === player.id) {
    erro(player, textos.ALVO_SUMIU);
    return false;
  }
  try {
    player.teleport(alvo.location, { dimension: alvo.dimension });
  } catch (e) {
    registrarErro("Modo Staff: teleporte", e);
    erro(player, "Não consegui ir até lá agora. Tente de novo.");
    return false;
  }
  ok(player, textos.FOI_ATE(alvo.name));
  registrarLogEquipe(player.name, "foi até", alvo.name);
  emitir("staff_modo", { nome: player.name, acao: "tp", cargo: chaveDoCargo(player), alvo: alvo.name });
  return true;
}

/**
 * Menu do modo Staff: fora dele convida a entrar; dentro dele lista os jogadores e o botão de sair.
 * @param {Player} player
 * @param {() => any} [voltar]
 */
export async function menuModoStaff(player, voltar) {
  if (!podeModoStaff(player)) {
    erro(player, textos.SO_EQUIPE);
    return;
  }
  const aqui = () => menuModoStaff(player, voltar);
  if (!emModoStaff(player)) {
    await new Lista(textos.TITULO)
      .texto(textos.CORPO_FORA)
      .botao(textos.BOTAO_ENTRAR, ICONES.jogador, async (p) => {
        if (await confirmar(p, { titulo: textos.TITULO_CONFIRMAR, texto: textos.CONFIRMAR })) entrarModoStaff(p);
      })
      .botao(textos.BOTAO_MANUAL, ICONES.lore, (p) => menuManual(p, aqui))
      .voltar(voltar)
      .abrir(player);
    return;
  }
  const guardado = guardadoDe(player.id);
  const lista = new Lista(textos.TITULO).texto(textos.CORPO_DENTRO({ desde: guardado?.t ?? Date.now(), agora: Date.now() }));
  lista.botao(textos.BOTAO_SAIR, ICONES.voltar, (p) => {
    sairModoStaff(p);
  });
  const pessoas = outros(player)
    .filter((p) => !p.hasTag(TAG_SUMIDO))
    .sort((a, b) => a.name.localeCompare(b.name));
  lista.cabecalho(textos.CABECALHO_JOGADORES);
  if (!pessoas.length) lista.rotulo(textos.NINGUEM);
  for (const pessoa of pessoas) {
    const id = pessoa.id;
    const cargo = cargoDe(pessoa);
    lista.botao(textos.BOTAO_JOGADOR(pessoa.name, cargo ? CARGOS[cargo].nome : "", nomeDimensao(pessoa.dimension.id)), ICONES.jogador, (p) => {
      irAteJogador(p, id);
    });
  }
  lista.botao(textos.BOTAO_MANUAL, ICONES.lore, (p) => menuManual(p, aqui));
  await lista.abrir(player);
}

/**
 * Log da equipe (Header Staff e Admin).
 * @param {Player} player
 * @param {() => any} voltar
 */
export async function menuLogEquipe(player, voltar) {
  const cargo = cargoDe(player);
  if (cargo !== "admin" && cargo !== "staff_header" && !ehDono(player)) {
    erro(player, "O log da equipe é do Header Staff e do Admin.");
    return;
  }
  const linhas = logEquipe().slice(0, 40);
  const lista = new Lista(textos.TITULO_LOG);
  if (!linhas.length) lista.rotulo(textos.LOG_VAZIO);
  for (const l of linhas) lista.rotulo(textos.LOG_LINHA(l));
  await lista.voltar(voltar).abrir(player);
}

// ------------------------------------------------------------------------------------ ganchos
registrarComando({ nome: "modostaff", descricao: textos.DESC_COMANDO }, (p) => menuModoStaff(p));

// Vigia: quem perdeu o cargo sai do modo; quem está no modo continua espectador.
system.runInterval(() => {
  for (const p of online()) {
    try {
      if (!emModoStaff(p)) continue;
      if (!podeModoStaff(p)) {
        sairModoStaff(p, textos.SEM_PERMISSAO_SAIU);
        continue;
      }
      if (p.getGameMode() !== GameMode.Spectator) p.setGameMode(GameMode.Spectator);
    } catch (e) {
      registrarErro("Modo Staff: vigia", e);
    }
  }
}, TICKS_VIGIA);

// Entrou no jogo: continua no modo (o lugar guardado vale) ou limpa uma tag sem lugar guardado.
world.afterEvents.playerSpawn.subscribe(({ player, initialSpawn }) => {
  if (!initialSpawn) return;
  system.runTimeout(() => {
    try {
      if (!player.isValid) return;
      const g = guardadoDe(player.id);
      if (g && !emModoStaff(player)) player.addTag(TAG_MODO_STAFF);
      if (emModoStaff(player)) {
        if (!g) {
          player.removeTag(TAG_MODO_STAFF);
          return;
        }
        if (player.getGameMode() !== GameMode.Spectator) player.setGameMode(GameMode.Spectator);
        msg(player, textos.CONTINUA);
      }
    } catch (e) {
      registrarErro("Modo Staff: entrada", e);
    }
  }, 40);
});
