// @ts-check
// QUEM MATOU O ENDER DRAGON. Cada pessoa que causou dano relevante ao dragão (DANO_MINIMO) ganha, quando ele morre, a tag permanente
// vulpus:matou_dragao e o título "Matador de Dragões" (que vai para o perfil e para o Discord pelo sistema de conquistas). A tag libera a
// Forja do Dragão (sistemas/forja_dragao.js) e a entrada do andar 6 da masmorra, O Fim (sistemas/masm_jogo.js).
// O jogo não guarda quem matou o dragão antes: só vale a partir de agora; a equipe concede à mão com /vulpus:dragao conceder <nome>.
// Quem está desconectado na hora da morte entra numa lista de pendentes e recebe ao voltar.
import { Player, system, world } from "@minecraft/server";
import { registrarComando } from "../core/comandos.js";
import { lerMundo, salvarMundo } from "../core/db.js";
import { online } from "../core/jogadores.js";
import { TAG_MATOU_DRAGAO } from "../core/item_dono.js";
import { erro, msg, ok, registrarErro, som } from "../core/util.js";
import { darConquista } from "./conquistas.js";

const DRAGAO = "minecraft:ender_dragon";
/** Dano mínimo (pontos de vida; o dragão tem 200) para contar como quem lutou. */
export const DANO_MINIMO = 10;
const CHAVE_PENDENTES = "vulpus:dragao:pendentes";
const CHAVE_HISTORICO = "vulpus:dragao:matadores";
const HISTORICO_MAX = 100;

/** @type {Map<string, { nome: string, dano: number }>} dano causado ao dragão vivo, por pessoa (some quando ele morre) */
const danos = new Map();

/** @returns {{ id: string, nome: string }[]} */
function pendentes() {
  const lido = lerMundo(CHAVE_PENDENTES, []);
  return Array.isArray(lido) ? lido.filter((x) => x && typeof x.id === "string") : [];
}

/** Dá o título e a tag. @param {Player} p @returns {boolean} true se era a primeira vez */
export function concederMatador(p) {
  const nova = !p.hasTag(TAG_MATOU_DRAGAO);
  if (nova) {
    p.addTag(TAG_MATOU_DRAGAO);
    p.onScreenDisplay.setActionBar("§5§lVocê matou o Ender Dragon §r§7· a Forja do Dragão e o Fim se abriram para você");
    som(p, "mob.enderdragon.growl", { volume: 0.7, pitch: 0.8 });
  }
  darConquista(p, "matou_dragao");
  return nova;
}

world.afterEvents.entityHurt.subscribe(({ hurtEntity, damageSource, damage }) => {
  try {
    if (hurtEntity.typeId !== DRAGAO || damage <= 0) return;
    const quem = damageSource.damagingEntity;
    if (!(quem instanceof Player)) return;
    const atual = danos.get(quem.id) ?? { nome: quem.name, dano: 0 };
    atual.dano += damage;
    atual.nome = quem.name;
    danos.set(quem.id, atual);
  } catch (e) {
    registrarErro("Dragão: dano", e);
  }
});

world.afterEvents.entityDie.subscribe(({ deadEntity }) => {
  try {
    if (deadEntity.typeId !== DRAGAO) return;
    /** @type {{ id: string, nome: string, t: number }[]} */
    const registro = [];
    const faltam = pendentes();
    const naFila = new Set(faltam.map((x) => x.id));
    for (const [id, { nome, dano }] of danos) {
      if (dano < DANO_MINIMO) continue;
      registro.push({ id, nome, t: Date.now() });
      const p = online().find((x) => x.id === id);
      if (p) concederMatador(p);
      else if (!naFila.has(id)) faltam.push({ id, nome });
    }
    danos.clear();
    if (registro.length) {
      const hist = lerMundo(CHAVE_HISTORICO, []);
      salvarMundo(CHAVE_HISTORICO, [...registro, ...(Array.isArray(hist) ? hist : [])].slice(0, HISTORICO_MAX));
    }
    salvarMundo(CHAVE_PENDENTES, faltam.length ? faltam : undefined);
  } catch (e) {
    registrarErro("Dragão: morte", e);
  }
});

// quem voltou depois da luta recebe o que ficou pendente
world.afterEvents.playerSpawn.subscribe(({ player, initialSpawn }) => {
  if (!initialSpawn) return;
  system.runTimeout(() => {
    try {
      if (!player.isValid) return;
      const lista = pendentes();
      if (!lista.some((x) => x.id === player.id)) return;
      concederMatador(player);
      const resto = lista.filter((x) => x.id !== player.id);
      salvarMundo(CHAVE_PENDENTES, resto.length ? resto : undefined);
    } catch (e) {
      registrarErro("Dragão: pendente", e);
    }
  }, 100);
});


// ───────────────────────────── comando da equipe ─────────────────────────────
/** @param {string} nome @returns {Player | undefined} */
const achar = (nome) => online().find((p) => p.name.toLowerCase() === nome.trim().toLowerCase());

registrarComando(
  {
    nome: "dragao",
    descricao: "Equipe: quem matou o Ender Dragon (status | conceder | tirar | lista)",
    staff: true,
    parametros: [
      { nome: "acao", tipo: "texto", opcional: true },
      { nome: "nome", tipo: "texto", opcional: true },
    ],
  },
  (p, [acao, nome]) => {
    const a = String(acao ?? "status").trim().toLowerCase();
    if (a === "lista") {
      const hist = lerMundo(CHAVE_HISTORICO, []);
      const linhas = (Array.isArray(hist) ? hist : []).slice(0, 10);
      if (!linhas.length) return msg(p, "§7Ninguém registrado ainda (só vale a partir de agora).");
      for (const l of linhas) msg(p, `§8${new Date(l.t).toISOString().slice(0, 16).replace("T", " ")} | ${l.nome}`);
      return;
    }
    const alvo = nome ? achar(String(nome)) : p;
    if (!alvo) return erro(p, "§cNão achei essa pessoa online.");
    if (a === "status") return msg(p, alvo.hasTag(TAG_MATOU_DRAGAO) ? `§a${alvo.name} §7já matou o Ender Dragon.` : `§7${alvo.name} ainda não matou o Ender Dragon.`);
    if (a === "conceder") return ok(p, concederMatador(alvo) ? `§a${alvo.name} §7recebeu o título e a tag.` : `§7${alvo.name} já tinha a tag.`);
    if (a === "tirar") {
      alvo.removeTag(TAG_MATOU_DRAGAO);
      return ok(p, `§7Tag de matador de dragão removida de §f${alvo.name}§7 (o título de conquista fica).`);
    }
    return erro(p, "§cUse: /vulpus:dragao status | conceder | tirar | lista [nome]");
  },
);
