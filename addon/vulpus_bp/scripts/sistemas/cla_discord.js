// @ts-check
// Canal Discord do clã: no nível 7 o líder aperta "Criar canal no Discord" e o bot cria a categoria e os cargos (Líder e Membro).
// O bot é quem decide e guarda (cogs_minecraft/clas_discord.py: UNIQUE por clã, então apertar de novo não duplica). Aqui só ficam
// o botão, a confirmação e o acompanhamento: a cada poucos minutos o jogo manda "sync" dos clãs que já têm canal, MAS só se algo mudou
// (membros, líder, nome ou tag), e "arquivar" quando o clã some. Sem a ponte, nada acontece e nada quebra.
import { system } from "@minecraft/server";
import { lerMundo, salvarMundo } from "../core/db.js";
import { confirmar } from "../core/forms.js";
import { chamar, ponteViva } from "../core/ponte_cliente.js";
import { msg, registrarErro } from "../core/util.js";
import * as textos from "../textos/cla_discord.js";
import { claPorId, todosClas } from "./cla_dados.js";

export const NIVEL_CANAL_DISCORD = 7;
const CHAVE = "vulpus:cla_discord";
const TICKS_CONFERIR = 5 * 60 * 20;

/** @returns {Record<string, string>} id do clã → resumo do último pedido aceito pelo bot */
function lerEstado() {
  const v = lerMundo(CHAVE, {});
  return v && typeof v === "object" && !Array.isArray(v) ? v : {};
}
/** @param {Record<string, string>} e */
function salvarEstado(e) {
  try {
    salvarMundo(CHAVE, e);
  } catch (err) {
    registrarErro("ClaDiscord: salvar estado", err);
  }
}

/** @param {string} claId */
export const claTemCanal = (claId) => claId in lerEstado();

/** @param {any} cla */
function resumo(cla) {
  return [cla.tag, cla.nome, cla.dono, cla.membros.map((/** @type {any} */ m) => m.id).sort().join(",")].join("|");
}

/** @param {any} cla @param {{ id: string, name: string }} por @param {"criar" | "sync"} acao */
function pedido(cla, por, acao) {
  const dono = cla.membros.find((/** @type {any} */ m) => m.id === cla.dono);
  return {
    acao,
    cla_id: cla.id,
    tag: cla.tag,
    nome: cla.nome,
    nivel: cla.nivel,
    dono: { id: cla.dono, nome: dono?.nome ?? "" },
    por: { id: por.id, nome: por.name },
    membros: cla.membros.map((/** @type {any} */ m) => ({ id: m.id, nome: m.nome })),
  };
}

/** @type {Record<string, string>} */
const ERROS = {
  nivel_baixo: textos.NIVEL_BAIXO(NIVEL_CANAL_DISCORD),
  so_lider: textos.SO_LIDER,
  dono_sem_vinculo: textos.DONO_SEM_VINCULO,
  sem_permissao: textos.SEM_PERMISSAO,
  limite_cargos: textos.LIMITE,
};

/**
 * Fluxo do botão (só o líder, nível 7+): confirma e pede ao bot.
 * @param {import("@minecraft/server").Player} player
 * @param {() => any} voltar
 */
export async function fluxoCanalDiscord(player, voltar) {
  const cla = todosClas().find((c) => c.membros.some((m) => m.id === player.id));
  if (!cla) return voltar();
  if (cla.dono !== player.id) {
    msg(player, textos.SO_LIDER);
    return voltar();
  }
  if (cla.nivel < NIVEL_CANAL_DISCORD) {
    msg(player, textos.NIVEL_BAIXO(NIVEL_CANAL_DISCORD));
    return voltar();
  }
  if (claTemCanal(cla.id)) {
    msg(player, textos.JA_EXISTE);
    return voltar();
  }
  if (!(await confirmar(player, { titulo: textos.TITULO, texto: textos.CONFIRMA(cla.nome), sim: textos.SIM }))) return voltar();
  if (!ponteViva()) {
    msg(player, textos.SEM_PONTE);
    return voltar();
  }
  const atual = claPorId(cla.id); // reconfere: o form pode ter ficado aberto e o clã mudou
  if (!atual || atual.dono !== player.id) return voltar();
  const r = await chamar("POST", "/mc/cla/discord", pedido(atual, player, "criar"));
  const c = r.corpo;
  if (r.status === 200 && c?.ok === true) {
    if (c.estado === "criado" || c.estado === "ja_existe") {
      const e = lerEstado();
      e[atual.id] = c.estado === "criado" ? resumo(atual) : "";
      salvarEstado(e);
    }
    msg(player, c.estado === "criado" ? textos.CRIADO(Number(c.vinculados) || 0, Array.isArray(c.sem_vinculo) ? c.sem_vinculo.map(String) : []) : textos.JA_EXISTE);
  } else {
    msg(player, ERROS[String(c?.erro)] ?? (r.status === 0 ? textos.SEM_PONTE : textos.ERRO_GERAL));
  }
  return voltar();
}

let conferindo = false;
/** Manda sync dos clãs com canal que mudaram e arquivar dos que sumiram. */
async function conferir() {
  if (conferindo || !ponteViva()) return;
  conferindo = true;
  try {
    const estado = lerEstado();
    let mudou = false;
    for (const claId of Object.keys(estado)) {
      const cla = claPorId(claId);
      if (!cla) {
        const r = await chamar("POST", "/mc/cla/discord", { acao: "arquivar", cla_id: claId });
        if (r.status === 200 && r.corpo?.ok === true) {
          delete estado[claId];
          mudou = true;
        }
        continue;
      }
      const atual = resumo(cla);
      if (estado[claId] === atual) continue;
      const r = await chamar("POST", "/mc/cla/discord", pedido(cla, { id: cla.dono, name: "" }, "sync"));
      if (r.status === 200 && r.corpo?.ok === true) {
        estado[claId] = atual;
        mudou = true;
      }
    }
    if (mudou) salvarEstado(estado);
  } catch (e) {
    registrarErro("ClaDiscord: conferir", e);
  } finally {
    conferindo = false;
  }
}
system.runInterval(() => void conferir(), TICKS_CONFERIR);
