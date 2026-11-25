// @ts-check
// Silenciar (mute) da equipe. A lista fica no mundo (vale offline e depois de reiniciar); quem está silenciado ganha a tag `vulpus:mudo`, que o
// pack do chat lê para barrar a mensagem (nada sai nem para o Discord). Sempre com prazo. Regras puras em mute_regras.js.
import { system, world } from "@minecraft/server";
import { ICONES } from "../config.js";
import { registrarComando } from "../core/comandos.js";
import { lerMundo, salvarMundo } from "../core/db.js";
import { ehDono } from "../core/dono.js";
import { Lista, perguntar } from "../core/forms.js";
import { porNome } from "../core/jogadores.js";
import { ehStaff } from "../core/permissoes.js";
import { erro, msg, ok, registrarErro } from "../core/util.js";
import * as textos from "../textos/mute.js";
import { cargoDe } from "./identidade.js";
import { registrarLogEquipe } from "./log_equipe.js";
import * as R from "./mute_regras.js";

/** @typedef {import("@minecraft/server").Player} Player */

const CHAVE = "vulpus:mudos";
export const TAG_MUDO = "vulpus:mudo";
const TICKS_SINCRONIA = 5 * 20;

/** @returns {R.Mudo[]} */
const ler = () => R.limpar(lerMundo(CHAVE, []));
/** @param {R.Mudo[]} lista */
const gravar = (lista) => salvarMundo(CHAVE, lista);

/** Admin e Dono silenciam alguém da equipe; a equipe comum só silencia membro. @param {Player} staff */
const podeSilenciarEquipe = (staff) => ehDono(staff) || cargoDe(staff) === "admin";

/**
 * Silencia alguém (online ou só pelo nick).
 * @param {Player} staff @param {string} nome @param {number} segundos @param {string} motivo
 * @returns {boolean}
 */
export function silenciar(staff, nome, segundos, motivo) {
  if (!ehStaff(staff)) return erro(staff, textos.SO_EQUIPE), false;
  const digitado = String(nome ?? "").trim();
  if (!digitado) return erro(staff, textos.SEM_NICK), false;
  if (!segundos) return erro(staff, textos.DURACAO_INVALIDA), false;
  const alvo = porNome(digitado);
  if (alvo && ehDono(alvo)) return erro(staff, textos.NAO_PODE_DONO), false;
  if (alvo && ehStaff(alvo) && !podeSilenciarEquipe(staff)) return erro(staff, textos.NAO_PODE_EQUIPE), false;
  const agora = Date.now();
  const limpo = String(motivo ?? "").replace(/§./g, "").replace(/\s+/g, " ").trim().slice(0, 80);
  /** @type {R.Mudo} */
  const mudo = { id: alvo?.id ?? "", n: R.normalizar(alvo?.name ?? digitado), nome: (alvo?.name ?? digitado).slice(0, 32), ate: agora + segundos * 1000, por: staff.name, motivo: limpo };
  gravar(R.adicionar(ler(), mudo, agora));
  const tempo = R.restante(mudo.ate, agora);
  if (alvo?.isValid) {
    try {
      alvo.addTag(TAG_MUDO);
    } catch {}
    msg(alvo, textos.AVISO_SILENCIADO(tempo, limpo));
  }
  ok(staff, textos.OK_SILENCIOU(mudo.nome, tempo));
  registrarLogEquipe(staff.name, "silenciar", `${mudo.nome} ${tempo}${limpo ? ` · ${limpo}` : ""}`);
  return true;
}

/** Tira o silêncio. @param {Player} staff @param {string} nome @returns {boolean} */
export function liberar(staff, nome) {
  if (!ehStaff(staff)) return erro(staff, textos.SO_EQUIPE), false;
  const r = R.remover(ler(), String(nome ?? "").trim());
  if (r.removidos === 0) return erro(staff, textos.NINGUEM), false;
  gravar(r.lista);
  const alvo = porNome(String(nome));
  if (alvo?.isValid) {
    try {
      alvo.removeTag(TAG_MUDO);
    } catch {}
    msg(alvo, textos.AVISO_LIBERADO);
  }
  ok(staff, textos.OK_LIBEROU(String(nome).trim()));
  registrarLogEquipe(staff.name, "liberar fala", String(nome).trim());
  return true;
}

/** Põe e tira a tag de cada pessoa online conforme a lista (e apaga o que venceu). */
function sincronizar() {
  const agora = Date.now();
  const lista = ler();
  const vivos = R.ativos(lista, agora);
  if (vivos.length !== lista.length) gravar(vivos);
  for (const p of world.getAllPlayers()) {
    const m = R.silenciado(vivos, p.id, p.name, agora);
    const tem = p.hasTag(TAG_MUDO);
    if (m && !tem) p.addTag(TAG_MUDO);
    else if (!m && tem) {
      p.removeTag(TAG_MUDO);
      msg(p, textos.AVISO_LIBERADO);
    }
  }
}

system.runInterval(() => {
  try {
    sincronizar();
  } catch (e) {
    registrarErro("Silenciar: sincronia", e);
  }
}, TICKS_SINCRONIA);

world.afterEvents.playerSpawn.subscribe(({ player }) => {
  try {
    const m = R.silenciado(ler(), player.id, player.name, Date.now());
    if (m && !player.hasTag(TAG_MUDO)) player.addTag(TAG_MUDO);
  } catch (e) {
    registrarErro("Silenciar: entrada", e);
  }
});

/** @param {Player} staff @param {() => any} [voltar] */
export async function menuSilenciar(staff, voltar) {
  if (!ehStaff(staff)) return erro(staff, textos.SO_EQUIPE);
  const aqui = () => menuSilenciar(staff, voltar);
  const agora = Date.now();
  const lista = new Lista(textos.TITULO).texto(textos.CORPO(R.ativos(ler(), agora).length));
  lista.botao(textos.BOTAO_SILENCIAR, ICONES.nao, async (p) => {
    const nomes = world.getAllPlayers().map((j) => j.name);
    const r = await perguntar(p, textos.BOTAO_SILENCIAR, [
      { tipo: "lista", rotulo: textos.ROTULO_ONLINE, opcoes: [textos.OPCAO_DIGITAR, ...nomes], padrao: 0 },
      { tipo: "texto", rotulo: textos.ROTULO_NICK },
      { tipo: "texto", rotulo: textos.ROTULO_DURACAO, padrao: "30m" },
      { tipo: "texto", rotulo: textos.ROTULO_MOTIVO },
    ]);
    if (r) {
      const alvo = String(r[1]).trim() || (r[0] > 0 ? nomes[r[0] - 1] : "");
      if (!String(r[3]).trim()) erro(p, textos.SEM_MOTIVO);
      else silenciar(p, alvo, R.lerDuracao(String(r[2])), String(r[3]));
    }
    await aqui();
  });
  lista.botao(textos.BOTAO_LIBERAR, ICONES.sim, async (p) => {
    const r = await perguntar(p, textos.BOTAO_LIBERAR, [{ tipo: "texto", rotulo: textos.ROTULO_NICK }]);
    if (r && String(r[0]).trim()) liberar(p, String(r[0]));
    await aqui();
  });
  lista.botao(textos.BOTAO_LISTA, ICONES.historico, async (p) => {
    const ativos = R.ativos(ler(), Date.now());
    const corpo = ativos.length === 0 ? textos.LISTA_VAZIA : ativos.map((m) => textos.LISTA_LINHA(m.nome, R.restante(m.ate, Date.now()), m.por, m.motivo)).join("\n");
    await new Lista(textos.TITULO).texto(corpo).voltar(aqui).abrir(p);
  });
  await lista.voltar(voltar).abrir(staff);
}

registrarComando(
  { nome: "silenciar", descricao: textos.DESC_SILENCIAR, staff: true, parametros: [{ nome: "nick", tipo: "texto" }, { nome: "duracao", tipo: "texto" }, { nome: "motivo", tipo: "texto", opcional: true }] },
  (p, [nick, duracao, motivo]) => {
    if (!motivo) return erro(p, textos.SEM_MOTIVO);
    silenciar(p, String(nick), R.lerDuracao(String(duracao)), String(motivo));
  },
);
registrarComando({ nome: "dessilenciar", descricao: textos.DESC_LIBERAR, staff: true, parametros: [{ nome: "nick", tipo: "texto" }] }, (p, [nick]) => void liberar(p, String(nick)));
