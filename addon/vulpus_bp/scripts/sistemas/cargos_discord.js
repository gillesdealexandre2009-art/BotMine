// @ts-check
// Ponte de cargos: o Discord manda. A cada soma (/mc/sync) o bot diz qual cargo do jogo a pessoa tem pelos cargos do Discord
// ("staff_header", "staff", "helper_header", "helper" ou null). Aqui a tag certa é posta ou tirada.
// Regras de segurança: Admin e Dono nunca vêm do Discord; só se tira o que a própria ponte pôs (tag vulpus:cargo_discord);
// e um cargo dado à mão, igual ou maior que o do Discord, nunca é rebaixado por ela.
import { Player } from "@minecraft/server";
import { TAG_CARGO_DISCORD, TAG_HELPER, TAG_HELPER_HEADER, TAG_STAFF, TAG_STAFF_HEADER } from "../config.js";
import { decidir, ORDEM_CARGOS } from "../core/cargo_regras.js";
import { config } from "../core/db.js";
import { porId } from "../core/jogadores.js";
import { msg, registrarErro } from "../core/util.js";
import * as textos from "../textos/cargos_discord.js";
import { atualizarIdentidade, CARGOS, cargoDe } from "./identidade.js";
import { registrarLogEquipe } from "./log_equipe.js";

/** @type {Readonly<Record<string, string>>} */
const TAGS = Object.freeze({ helper: TAG_HELPER, helper_header: TAG_HELPER_HEADER, staff: TAG_STAFF, staff_header: TAG_STAFF_HEADER });

/**
 * Maior cargo entre as quatro tags (as tags, não o nível de comando: Operador fica de fora).
 * @param {Player} player
 * @returns {string | null}
 */
export function cargoPelasTags(player) {
  for (let i = ORDEM_CARGOS.length - 1; i >= 0; i--) if (player.hasTag(TAGS[ORDEM_CARGOS[i]])) return ORDEM_CARGOS[i];
  return null;
}

/**
 * Aplica o cargo que o Discord mandou. Nunca lança.
 * @param {string} id  id do jogador
 * @param {unknown} desejado  o campo "cargo" da resposta do bot
 * @returns {boolean} se mudou algo
 */
export function aplicarCargoDiscord(id, desejado) {
  try {
    if (!config().cargosDiscordLigado) return false;
    const player = porId(id);
    if (!player || !player.isValid) return false;
    const alvo = desejado === null ? null : typeof desejado === "string" ? desejado : undefined;
    if (alvo === undefined) return false;
    if (cargoDe(player) === "admin") return false;
    const atual = cargoPelasTags(player);
    const acao = decidir(atual, player.hasTag(TAG_CARGO_DISCORD), alvo);
    if (acao === "nada") return false;
    for (const tag of Object.values(TAGS)) if (player.hasTag(tag)) player.removeTag(tag);
    if (acao === "tirar") {
      if (player.hasTag(TAG_CARGO_DISCORD)) player.removeTag(TAG_CARGO_DISCORD);
    } else if (alvo !== null) {
      player.addTag(TAGS[alvo]);
      if (!player.hasTag(TAG_CARGO_DISCORD)) player.addTag(TAG_CARGO_DISCORD);
    }
    atualizarIdentidade(player);
    const nome = alvo === null ? null : CARGOS[/** @type {keyof typeof CARGOS} */ (alvo)].nome;
    msg(player, textos.AVISO(nome));
    registrarLogEquipe(player.name, "cargo do Discord", nome ?? "nenhum");
    return true;
  } catch (e) {
    registrarErro("Cargo do Discord", e);
    return false;
  }
}
