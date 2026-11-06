// @ts-check
import { CommandPermissionLevel, PlayerPermissionLevel } from "@minecraft/server";
import { TAG_ADMIN, TAG_MODO_STAFF, TAG_STAFF, TAG_STAFF_HEADER } from "../config.js";
import { donoPelaConfig } from "./dono.js";

/**
 * Staff = operador, nível de comando de operador ou as tags vulpus:staff, vulpus:staff_header (Header Staff) e vulpus:admin.
 * Helper e Header Helper (vulpus:helper, vulpus:helper_header) são só selo e não contam.
 * O dono da config (DONOS) também passa: é staff em tudo, inclusive no spawn e nas bases de clã.
 * Pode ser chamada em modo restrito (só lê propriedades).
 * @param {import("@minecraft/server").Player} player
 * @returns {boolean}
 */
export function ehStaff(player) {
  try {
    return (
      donoPelaConfig(player.name) ||
      player.playerPermissionLevel === PlayerPermissionLevel.Operator ||
      player.commandPermissionLevel >= CommandPermissionLevel.GameDirectors ||
      player.hasTag(TAG_STAFF) ||
      player.hasTag(TAG_STAFF_HEADER) ||
      player.hasTag(TAG_ADMIN)
    );
  } catch {
    return false;
  }
}

/**
 * Está no modo Staff (espectador sem coordenadas, sistemas/modo_staff.js)? Lê só a tag, então pode ser chamada em modo restrito.
 * @param {import("@minecraft/server").Player} player
 * @returns {boolean}
 */
export function emModoStaff(player) {
  try {
    return player.hasTag(TAG_MODO_STAFF);
  } catch {
    return false;
  }
}
