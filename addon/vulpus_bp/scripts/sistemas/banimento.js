// @ts-check
// BANIMENTO: o "ban" do jogo é um KICK REPETIDO. O servidor Bedrock daqui não tem ban de verdade, então a lista de banidos (a fonte da verdade
// é o bot do Discord) fica guardada NO MUNDO e este sistema expulsa quem estiver nela:
//   * na entrada (playerSpawn) e numa varredura a cada 10 s (quem já estava online quando o ban chegou);
//   * por id estável da conta (player.id) E por nick normalizado (minúsculas, espaços colapsados): o nick sozinho é reforço, nunca a base.
// De onde vem a lista: a resposta do POST /mc/status (todo minuto, também de quem não ligou a conta). Guardada no mundo, ela vale com o bot
// fora do ar. De onde ela vai: /vulpus:ban e /vulpus:desban (equipe) aplicam AQUI na hora e mandam o pedido ao bot (POST /mc/eventos, tipos
// "ban" e "desban"), que cria o caso e bane/desbane o Discord ligado. O pedido fica guardado no mundo e é repetido até o bot aceitar
// (resposta `ban_ok` com a chave): bot reiniciando no meio não perde o ban. Repetir é inofensivo (o bot responde "já banido").
// Sem laço: quem nasce aqui vai ao bot uma vez; o bot nunca devolve o mesmo ban como evento, só na lista.
// Limites: a lista guarda até MAX_LISTA nomes (o mundo não grava acima de 30.000 caracteres). O kick usa /kick pelo servidor: se o comando
// falhar, o erro vai ao Content Log e a varredura tenta de novo 10 s depois.
import { world, system } from "@minecraft/server";
import { ICONES } from "../config.js";
import { registrarComando } from "../core/comandos.js";
import { ehDono } from "../core/dono.js";
import { alvoOffline } from "../core/equipe_conhecida.js";
import { Lista, perguntar } from "../core/forms.js";
import { lerMundo, salvarMundo } from "../core/db.js";
import { ehStaff } from "../core/permissoes.js";
import { chamar, ponteViva } from "../core/ponte_cliente.js";
import { erro, msg, ok, registrarErro } from "../core/util.js";
import * as textos from "../textos/banimento.js";
import { cargoDe } from "./identidade.js";
import { registrarLogEquipe } from "./log_equipe.js";

/** @typedef {{ id: string, n: string, nome: string, motivo: string, ate: number }} Banido  id = id da conta ("" se só se sabe o nick), n = nick normalizado, ate = fim do exílio em ms (0 = sem prazo) */
/** @typedef {{ t: "ban" | "desban", k: string, nome: string, id: string, por: string, motivo: string, prova: string, tentativas: number, tipo: "ban" | "exilio", dur: number }} Pendente  dur em segundos (só exílio) */

const CHAVE_LISTA = "vulpus:banidos";
const CHAVE_PENDENTES = "vulpus:banidos:pendentes";
const MAX_LISTA = 250;
const MAX_PENDENTES = 40;
const MAX_TENTATIVAS = 120;
const CARACTERES = 26000;
const TICKS_VARREDURA = 10 * 20;
const TICKS_ENVIO = 30 * 20;
const POR_ENVIO = 5;
/** Não repete o kick do mesmo jogador antes disso (ticks): o /kick leva um instante para valer. */
const TICKS_ENTRE_KICKS = 3 * 20;

/** Banimento permanente: só Admin e Dono. @param {import("@minecraft/server").Player} p */
export const podeBanir = (p) => ehDono(p) || cargoDe(p) === "admin";

/** Nick normalizado igual ao do bot (norm_mc): minúsculas e espaços repetidos viram um só. @param {unknown} nome */
export function normalizarNick(nome) {
  return String(nome ?? "")
    .toLowerCase()
    .split(/\s+/)
    .filter(Boolean)
    .join(" ");
}

/** @param {unknown} v @param {number} max */
const curto = (v, max) => (typeof v === "string" ? v.replace(/§./g, "").replace(/\s+/g, " ").trim().slice(0, max) : "");

/** @returns {Banido[]} */
export function lerLista() {
  const lido = lerMundo(CHAVE_LISTA, []);
  if (!Array.isArray(lido)) return [];
  /** @type {Banido[]} */
  const lista = [];
  for (const b of lido) {
    if (!b || typeof b !== "object") continue;
    const id = curto(b.id, 64);
    const nome = curto(b.nome, 40);
    const n = normalizarNick(b.n || nome);
    if (!id && !n) continue; // sem identidade nenhuma não dá para expulsar ninguém
    const ate = Number.isFinite(b.ate) && b.ate > 0 ? b.ate : 0;
    if (ate && ate <= Date.now()) continue; // exílio que já acabou: não vale mais (mesmo com o bot fora do ar)
    lista.push({ id, n, nome, motivo: curto(b.motivo, 80), ate });
  }
  return lista;
}

/** @param {Banido[]} lista */
function salvarLista(lista) {
  let l = lista.slice(0, MAX_LISTA);
  while (l.length > 1 && JSON.stringify(l).length > CARACTERES) l = l.map((b) => ({ ...b, motivo: b.motivo.slice(0, Math.max(0, b.motivo.length - 20)) }));
  try {
    salvarMundo(CHAVE_LISTA, l);
  } catch (e) {
    registrarErro("Banimento: salvar lista", e);
  }
}

/** @returns {Pendente[]} */
function lerPendentes() {
  const lido = lerMundo(CHAVE_PENDENTES, []);
  if (!Array.isArray(lido)) return [];
  return lido
    .filter((p) => p && (p.t === "ban" || p.t === "desban") && typeof p.k === "string" && p.k)
    .map((p) => ({ t: p.t, k: p.k, nome: curto(p.nome, 40), id: curto(p.id, 64), por: curto(p.por, 40), motivo: curto(p.motivo, 300), prova: curto(p.prova, 500), tentativas: Number.isFinite(p.tentativas) ? p.tentativas : 0, tipo: p.tipo === "exilio" ? "exilio" : "ban", dur: Number.isFinite(p.dur) && p.dur > 0 ? p.dur : 0 }));
}

/** @param {Pendente[]} lista */
function salvarPendentes(lista) {
  try {
    salvarMundo(CHAVE_PENDENTES, lista.slice(-MAX_PENDENTES));
  } catch (e) {
    registrarErro("Banimento: salvar pendentes", e);
  }
}

/**
 * Mesma pessoa? Pelo id da conta quando os dois têm; senão pelo nick normalizado.
 * @param {{ id?: string, n?: string, nome?: string }} a
 * @param {{ id?: string, n?: string, nome?: string }} b
 */
function mesmaPessoa(a, b) {
  const idA = a.id ?? "";
  const idB = b.id ?? "";
  if (idA && idB) return idA === idB;
  const nA = a.n ?? normalizarNick(a.nome);
  const nB = b.n ?? normalizarNick(b.nome);
  return !!nA && nA === nB;
}

/**
 * O jogador está na lista? (id da conta primeiro, nick como reforço)
 * @param {import("@minecraft/server").Player} player
 * @param {Banido[]} [lista]
 * @returns {Banido | undefined}
 */
export function banidoPor(player, lista = lerLista()) {
  const eu = { id: player.id, n: normalizarNick(player.name) };
  return lista.find((b) => (b.id && b.id === eu.id) || (b.n && b.n === eu.n));
}

/** @type {Map<string, number>} */
const ultimoKick = new Map();

/**
 * Expulsa. Nunca lança.
 * @param {import("@minecraft/server").Player} player
 * @param {Banido} b
 */
function expulsar(player, b) {
  try {
    if (!player.isValid) return;
    const agora = system.currentTick;
    if (agora - (ultimoKick.get(player.id) ?? -1e9) < TICKS_ENTRE_KICKS) return;
    ultimoKick.set(player.id, agora);
    const motivo = (b.motivo || textos.MOTIVO_PADRAO).replace(/["\\]/g, "");
    const nome = player.name.replace(/["\\]/g, "");
    console.warn(`[Vulpus][Ban] expulsando ${player.name} (${b.motivo || textos.MOTIVO_PADRAO})`);
    world.getDimension("overworld").runCommand(`kick "${nome}" ${textos.TELA_KICK(motivo)}`);
    for (const p of world.getAllPlayers()) if (p.id !== player.id && ehStaff(p)) msg(p, textos.AVISO_EQUIPE_KICK(player.name, b.motivo));
  } catch (e) {
    registrarErro("Banimento: kick", e);
  }
}

/** Confere um jogador contra a lista e expulsa se for o caso. @param {import("@minecraft/server").Player} player @returns {boolean} se estava banido */
export function conferir(player) {
  const b = banidoPor(player);
  if (!b) return false;
  expulsar(player, b);
  return true;
}

/** Varre todo mundo online. */
export function varrer() {
  const lista = lerLista();
  if (lista.length === 0) return;
  for (const player of world.getAllPlayers()) {
    const b = banidoPor(player, lista);
    if (b) expulsar(player, b);
  }
}

/**
 * Recebe a lista do bot (resposta do /mc/status). O bot manda a lista inteira e vale mais que a local, EXCETO pelos pedidos que esta
 * ponta ainda não conseguiu entregar: um desban pendente tira a pessoa da lista e um ban pendente a mantém.
 * @param {unknown} recebida
 */
export function aplicarListaDoBot(recebida) {
  if (!Array.isArray(recebida)) return;
  const pend = lerPendentes();
  /** @type {Banido[]} */
  let nova = [];
  for (const b of recebida) {
    if (!b || typeof b !== "object") continue;
    const id = curto(b.id, 64);
    const nome = curto(b.nome, 40);
    const n = normalizarNick(b.n || nome);
    if (!id && !n) continue;
    nova.push({ id, n, nome, motivo: curto(b.motivo, 80), ate: Number.isFinite(b.ate) && b.ate > 0 ? b.ate : 0 });
  }
  nova = nova.filter((b) => !pend.some((p) => p.t === "desban" && mesmaPessoa(p, b)));
  for (const p of pend) {
    if (p.t === "ban" && !nova.some((b) => mesmaPessoa(p, b))) nova.push({ id: p.id, n: normalizarNick(p.nome), nome: p.nome, motivo: p.motivo, ate: p.tipo === "exilio" && p.dur ? Date.now() + p.dur * 1000 : 0 });
  }
  salvarLista(nova);
  varrer();
}

// ---- envio dos pedidos da equipe ao bot (com repetição até o aceite)
let enviando = false;
async function enviarPendentes() {
  if (enviando || !ponteViva()) return;
  const pend = lerPendentes();
  if (pend.length === 0) return;
  enviando = true;
  try {
    const lote = pend.slice(0, POR_ENVIO);
    const r = await chamar("POST", "/mc/eventos", { eventos: lote.map(({ t, k, nome, id, por, motivo, prova, tipo, dur }) => ({ t, k, nome, id, por, motivo, prova, tipo, dur })) });
    const aceitos = new Set(r.status === 200 && r.corpo?.ok === true && Array.isArray(r.corpo.ban_ok) ? r.corpo.ban_ok.map(String) : []);
    const restantes = [];
    for (const p of lerPendentes()) {
      if (aceitos.has(p.k)) continue;
      if (lote.some((l) => l.k === p.k)) {
        p.tentativas++;
        if (p.tentativas > MAX_TENTATIVAS) {
          console.warn(`[Vulpus][Ban] desisti de avisar o Discord: ${p.t} ${p.nome}`);
          continue;
        }
      }
      restantes.push(p);
    }
    salvarPendentes(restantes);
  } catch (e) {
    registrarErro("Banimento: enviar pedidos", e);
  } finally {
    enviando = false;
  }
}

/** @returns {string} */
const novaChave = () => `${Date.now().toString(36)}${Math.floor(Math.random() * 1e6).toString(36)}`;

/**
 * @param {import("@minecraft/server").Player} staff
 * @param {string} nick
 * @param {string} motivo
 * @param {string} prova
 * @param {"ban" | "exilio"} [tipo]  exílio = temporário e resolvível (no Discord a pessoa só ganha a tag Exilado)
 * @param {number} [durSeg]  duração do exílio em segundos (0 = até a staff liberar)
 */
export function banir(staff, nick, motivo, prova, tipo = "ban", durSeg = 0) {
  // Banimento permanente é de Admin e Dono (igual ao /ban do Discord); exílio e liberação são da equipe.
  if (tipo === "ban" && !podeBanir(staff)) return erro(staff, textos.SO_ADMIN_BANE);
  const nome = curto(nick, 40);
  if (!nome) return erro(staff, textos.SEM_NICK);
  const alvo = world.getAllPlayers().find((p) => normalizarNick(p.name) === normalizarNick(nome));
  if (alvo && alvo.id === staff.id) return erro(staff, textos.NAO_BANE_SI);
  if (alvo && ehStaff(alvo)) return erro(staff, textos.NAO_BANE_STAFF);
  if (!alvo && alvoOffline(nome).equipe) return erro(staff, textos.NAO_BANE_STAFF); // equipe offline (nick digitado) é protegida igual à online
  const entrada = { id: alvo?.id ?? "", n: normalizarNick(alvo?.name ?? nome), nome: alvo?.name ?? nome, motivo: curto(motivo, 80) || textos.MOTIVO_PADRAO, ate: tipo === "exilio" && durSeg > 0 ? Date.now() + durSeg * 1000 : 0 };
  const lista = lerLista();
  if (lista.some((b) => mesmaPessoa(b, entrada))) return msg(staff, textos.JA_BANIDO(entrada.nome));
  lista.push(entrada);
  salvarLista(lista);
  const pend = lerPendentes();
  pend.push({ t: "ban", k: novaChave(), nome: entrada.nome, id: entrada.id, por: staff.name, motivo: curto(motivo, 300) || textos.MOTIVO_PADRAO, prova: curto(prova, 500), tentativas: 0, tipo, dur: durSeg });
  salvarPendentes(pend);
  registrarLogEquipe(staff.name, tipo === "exilio" ? "exilio" : "ban", `${entrada.nome}: ${entrada.motivo}`);
  ok(staff, tipo === "exilio" ? textos.EXILADO_OK(entrada.nome, !!alvo, durSeg) : textos.BANIDO_OK(entrada.nome, !!alvo));
  if (alvo) expulsar(alvo, entrada);
  if (!ponteViva()) msg(staff, textos.PENDENTE_AVISO);
  void enviarPendentes();
}

/**
 * @param {import("@minecraft/server").Player} staff
 * @param {string} nick
 * @param {string} motivo
 */
export function desbanir(staff, nick, motivo) {
  const nome = curto(nick, 40);
  if (!nome) return erro(staff, textos.SEM_NICK);
  const alvo = { id: "", n: normalizarNick(nome), nome };
  const lista = lerLista();
  const resto = lista.filter((b) => !mesmaPessoa(b, alvo));
  const achou = resto.length !== lista.length;
  const id = lista.find((b) => mesmaPessoa(b, alvo))?.id ?? "";
  salvarLista(resto);
  const pend = lerPendentes().filter((p) => !(p.t === "ban" && mesmaPessoa(p, { id, n: alvo.n })));
  pend.push({ t: "desban", k: novaChave(), nome, id, por: staff.name, motivo: curto(motivo, 300) || "Desbanimento pela equipe", prova: "", tentativas: 0, tipo: "ban", dur: 0 });
  salvarPendentes(pend);
  registrarLogEquipe(staff.name, "desban", nome);
  ok(staff, textos.DESBANIDO_OK(nome, achou));
  if (!ponteViva()) msg(staff, textos.PENDENTE_AVISO);
  void enviarPendentes();
}

registrarComando(
  {
    nome: "ban",
    descricao: textos.DESC_BAN,
    staff: true,
    parametros: [
      { nome: "nick", tipo: "texto" },
      { nome: "motivo", tipo: "texto" },
      { nome: "prova", tipo: "texto", opcional: true },
    ],
  },
  (p, [nick, motivo, prova]) => banir(p, String(nick ?? ""), String(motivo ?? ""), prova === undefined ? "" : String(prova)),
);

/** "3d", "12h", "1d12h", "30m" → segundos (0 = inválido). @param {string} texto */
export function lerDuracao(texto) {
  const s = String(texto ?? "").toLowerCase().replace(/\s+/g, "");
  if (!s) return 0;
  const mult = { d: 86400, h: 3600, m: 60 };
  let total = 0;
  let pos = 0;
  for (const m of s.matchAll(/(\d{1,4})([dhm])/g)) {
    if (m.index !== pos) return 0;
    total += Number(m[1]) * mult[/** @type {"d" | "h" | "m"} */ (m[2])];
    pos = m.index + m[0].length;
  }
  return pos === s.length && total > 0 && total <= 365 * 86400 ? total : 0;
}

registrarComando(
  {
    nome: "exilio",
    descricao: textos.DESC_EXILIO,
    staff: true,
    parametros: [
      { nome: "nick", tipo: "texto" },
      { nome: "duracao", tipo: "texto" },
      { nome: "motivo", tipo: "texto" },
    ],
  },
  (p, [nick, duracao, motivo]) => {
    const dur = lerDuracao(String(duracao ?? ""));
    if (!dur) return erro(p, textos.DURACAO_INVALIDA);
    banir(p, String(nick ?? ""), String(motivo ?? ""), "", "exilio", dur);
  },
);

registrarComando(
  {
    nome: "desban",
    descricao: textos.DESC_DESBAN,
    staff: true,
    parametros: [
      { nome: "nick", tipo: "texto" },
      { nome: "motivo", tipo: "texto", opcional: true },
    ],
  },
  (p, [nick, motivo]) => desbanir(p, String(nick ?? ""), motivo === undefined ? "" : String(motivo)),
);

registrarComando({ nome: "banidos", descricao: textos.DESC_BANIDOS, staff: true }, (p) => {
  const lista = lerLista();
  if (lista.length === 0) return msg(p, textos.LISTA_VAZIA);
  msg(p, textos.LISTA_TITULO(lista.length));
  for (const b of lista.slice(0, 25)) msg(p, textos.LISTA_LINHA(b.nome || b.n || b.id, b.motivo));
});

// entrada: expulsa antes de a pessoa jogar; e a varredura pega quem já estava online quando o ban chegou
world.afterEvents.playerSpawn.subscribe(({ player }) => {
  try {
    conferir(player);
  } catch (e) {
    registrarErro("Banimento: entrada", e);
  }
});
system.runInterval(() => {
  try {
    varrer();
  } catch (e) {
    registrarErro("Banimento: varredura", e);
  }
}, TICKS_VARREDURA);
system.runInterval(() => void enviarPendentes(), TICKS_ENVIO);

// ------------------------------------------------------------------------------------------------ painel (tudo que é comando, em menu)
/** Nome escolhido na lista dos online OU digitado (o digitado vale mais). @param {string[]} online @param {number} indice @param {string} digitado */
const escolherNick = (online, indice, digitado) => digitado.trim() || (indice > 0 ? online[indice - 1] : "");

/** @param {import("@minecraft/server").Player} staff @param {() => any} [voltar] */
export async function menuModeracao(staff, voltar) {
  if (!ehStaff(staff)) return erro(staff, "Só a equipe usa este painel.");
  const aqui = () => menuModeracao(staff, voltar);
  const lista = new Lista(textos.TITULO_PAINEL).texto(textos.CORPO_PAINEL(lerLista().length, podeBanir(staff)));
  const campos = () => {
    const nomes = world.getAllPlayers().map((p) => p.name);
    return { nomes, nick: [{ tipo: "lista", rotulo: "Jogador online", opcoes: ["(digitar o nick abaixo)", ...nomes], padrao: 0 }, { tipo: "texto", rotulo: "Ou digite o nick", dica: "nick exato" }] };
  };
  lista.botao(textos.BOTAO_EXILAR, ICONES.nao, async (p) => {
    if (!ehStaff(p)) return;
    const { nomes, nick } = campos();
    const r = await perguntar(p, textos.BOTAO_EXILAR, [...nick, { tipo: "texto", rotulo: "Duração (3d, 12h, 30m)", padrao: "3d" }, { tipo: "texto", rotulo: "Motivo", dica: "obrigatório" }]);
    if (r) {
      const alvo = escolherNick(nomes, r[0], String(r[1]));
      const dur = lerDuracao(String(r[2]));
      if (!dur) erro(p, textos.DURACAO_INVALIDA);
      else if (!String(r[3]).trim()) erro(p, textos.SEM_MOTIVO);
      else banir(p, alvo, String(r[3]), "", "exilio", dur);
    }
    await aqui();
  });
  if (podeBanir(staff)) {
    lista.botao(textos.BOTAO_BANIR, ICONES.apagar, async (p) => {
      if (!podeBanir(p)) return;
      const { nomes, nick } = campos();
      const r = await perguntar(p, textos.BOTAO_BANIR, [...nick, { tipo: "texto", rotulo: "Motivo", dica: "obrigatório" }, { tipo: "texto", rotulo: "Prova (opcional: link ou descrição)" }]);
      if (r) {
        if (!String(r[2]).trim()) erro(p, textos.SEM_MOTIVO);
        else banir(p, escolherNick(nomes, r[0], String(r[1])), String(r[2]), String(r[3] ?? ""));
      }
      await aqui();
    });
  }
  lista.botao(textos.BOTAO_LIBERAR, ICONES.sim, async (p) => {
    if (!ehStaff(p)) return;
    const r = await perguntar(p, textos.BOTAO_LIBERAR, [{ tipo: "texto", rotulo: "Nick de quem será liberado", dica: "exilado ou banido" }, { tipo: "texto", rotulo: "Motivo", padrao: "Revisão pela equipe" }]);
    if (r && String(r[0]).trim()) desbanir(p, String(r[0]), String(r[1]));
    await aqui();
  });
  lista.botao(textos.BOTAO_VER_LISTA, ICONES.historico, async (p) => {
    const l = lerLista();
    const corpo = l.length === 0 ? textos.LISTA_VAZIA : l.slice(0, 40).map((b) => textos.LISTA_LINHA_PAINEL(b.nome || b.n || b.id, b.motivo, b.ate)).join("\n");
    await new Lista(textos.TITULO_PAINEL).texto(corpo).voltar(aqui).abrir(p);
  });
  await lista.voltar(voltar).abrir(staff);
}
