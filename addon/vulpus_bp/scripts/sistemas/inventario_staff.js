// @ts-check
// Ver inventário (equipe): mostra, SÓ PARA LER, o equipamento, a barra de atalhos e a mochila de quem está online. Não pega, não move e não apaga
// nada. Cada consulta fica no registro da equipe (quem olhou o inventário de quem). Formatação pura em inventario_regras.js.
import { EquipmentSlot, Player, world } from "@minecraft/server";
import { ICONES } from "../config.js";
import { registrarComando } from "../core/comandos.js";
import { Lista } from "../core/forms.js";
import { online } from "../core/jogadores.js";
import { ehStaff } from "../core/permissoes.js";
import { erro, registrarErro } from "../core/util.js";
import * as geral from "../textos/geral.js";
import * as textos from "../textos/inventario.js";
import * as R from "./inventario_regras.js";
import { registrarLogEquipe } from "./log_equipe.js";

/** @param {import("@minecraft/server").ItemStack | undefined} i */
function resumo(i) {
  if (!i) return null;
  let encantos = 0;
  let durabilidadePct;
  try {
    encantos = i.getComponent("enchantable")?.getEnchantments().length ?? 0;
  } catch {}
  try {
    const d = i.getComponent("durability");
    if (d && d.maxDurability > 0) durabilidadePct = Math.max(0, Math.round((100 * (d.maxDurability - d.damage)) / d.maxDurability));
  } catch {}
  return { typeId: i.typeId, amount: i.amount, nome: i.nameTag, encantos, durabilidadePct };
}

/** Lê o inventário de uma pessoa online. @param {Player} alvo */
export function lerInventario(alvo) {
  const eq = alvo.getComponent("equippable");
  const slots = [["Cabeça", EquipmentSlot.Head], ["Peito", EquipmentSlot.Chest], ["Pernas", EquipmentSlot.Legs], ["Pés", EquipmentSlot.Feet], ["Mão de trás", EquipmentSlot.Offhand]];
  const equip = slots.map(([rotulo, slot]) => {
    let item;
    try {
      item = eq?.getEquipment(/** @type {any} */ (slot));
    } catch {}
    return { rotulo: String(rotulo), item: resumo(item) };
  });
  const cont = alvo.getComponent("inventory")?.container;
  const hotbar = [];
  const mochila = [];
  if (cont) {
    for (let i = 0; i < cont.size; i++) (i < 9 ? hotbar : mochila).push(resumo(cont.getItem(i)));
  }
  return { equip, hotbar, mochila };
}

/** @param {Player} staff @param {Player} alvo @param {() => any} [voltar] */
export async function mostrarInventario(staff, alvo, voltar) {
  if (!ehStaff(staff)) return erro(staff, textos.SO_EQUIPE);
  if (!alvo?.isValid) return erro(staff, textos.OFFLINE);
  const l = alvo.location;
  const corpo = textos.CABECALHO(alvo.name, Math.floor(l.x), Math.floor(l.y), Math.floor(l.z), alvo.dimension.id) + R.texto(lerInventario(alvo)) + `\n\n§8${textos.SO_ONLINE}`;
  registrarLogEquipe(staff.name, "ver inventário", alvo.name);
  const lista = new Lista(textos.TITULO_DE(alvo.name)).texto(corpo);
  lista.botao(textos.BOTAO_ATUALIZAR, ICONES.voltar, (p) => mostrarInventario(p, alvo, voltar));
  await lista.voltar(voltar).abrir(staff);
}

/** @param {Player} staff @param {() => any} [voltar] */
export async function menuVerInventario(staff, voltar) {
  if (!ehStaff(staff)) return erro(staff, textos.SO_EQUIPE);
  const aqui = () => menuVerInventario(staff, voltar);
  const pessoas = online().sort((a, b) => a.name.localeCompare(b.name));
  const lista = new Lista(textos.TITULO).texto(pessoas.length ? textos.ESCOLHA : textos.NINGUEM_ONLINE);
  for (const pessoa of pessoas) {
    lista.botao(pessoa.name, ICONES.jogador, async (p) => {
      if (!pessoa.isValid) {
        erro(p, geral.JOGADOR_OFFLINE);
        return aqui();
      }
      await mostrarInventario(p, pessoa, aqui);
    });
  }
  await lista.voltar(voltar).abrir(staff);
}

registrarComando({ nome: "inventario", descricao: textos.DESC, staff: true, parametros: [{ nome: "jogador", tipo: "jogador" }] }, (p, [alvo]) => {
  if (!(alvo instanceof Player)) return erro(p, geral.JOGADOR_OFFLINE);
  return mostrarInventario(p, alvo);
});
void world;
void registrarErro;
