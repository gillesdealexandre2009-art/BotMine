// @ts-check
// Desempenho: medir antes de otimizar. O OptiFine é do Java e mexe no cliente; no Bedrock o que pesa no SERVIDOR é quantidade de
// entidades (fazendas de mob, itens no chão), redstone e scripts. Este módulo:
//  * mede o TPS de verdade (ticks por segundo do servidor: 20 = perfeito) a cada segundo, com média e pior valor dos últimos 5 minutos;
//  * conta as entidades carregadas por tipo e dimensão (sob demanda, no painel da staff), para achar a fazenda que está pesando;
//  * limpa itens soltos no chão com aviso de 15 s (opcional, botão da staff);
//  * manda o TPS no status da ponte (a Central da Administração no Discord mostra).
import { system, world } from "@minecraft/server";
import { ICONES } from "../config.js";
import { lerMundo, salvarMundo } from "../core/db.js";
import { confirmar, Lista } from "../core/forms.js";
import { ehStaff } from "../core/permissoes.js";
import { erro, registrarErro } from "../core/util.js";
import * as textos from "../textos/desempenho.js";
import * as F from "./farms_regras.js";
import { limparAgora } from "./limpeza.js";
import { registrarLogEquipe } from "./log_equipe.js";

const JANELA = 300; // amostras de 1 s (5 min)
/** @type {number[]} */
const amostras = [];
let ultimo = Date.now();

system.runInterval(() => {
  const agora = Date.now();
  const dt = agora - ultimo;
  ultimo = agora;
  if (dt <= 0) return;
  amostras.push(Math.min(20, 20000 / dt));
  if (amostras.length > JANELA) amostras.shift();
}, 20);

/** TPS atual (média dos últimos 5 s), média e pior dos últimos 5 minutos. */
export function tps() {
  if (amostras.length === 0) return { atual: 20, media: 20, pior: 20 };
  const ult = amostras.slice(-5);
  const media = (/** @type {number[]} */ l) => l.reduce((a, b) => a + b, 0) / l.length;
  return { atual: +media(ult).toFixed(1), media: +media(amostras).toFixed(1), pior: +Math.min(...amostras).toFixed(1) };
}

/** Contagem das entidades carregadas: total, itens no chão e os tipos que mais aparecem. */
export function censo() {
  /** @type {Map<string, number>} */
  const porTipo = new Map();
  let total = 0, itens = 0;
  /** @type {Record<string, number>} */
  const porDim = {};
  for (const d of ["minecraft:overworld", "minecraft:nether", "minecraft:the_end"]) {
    let n = 0;
    try {
      for (const e of world.getDimension(d).getEntities()) {
        n++;
        if (e.typeId === "minecraft:item") itens++;
        porTipo.set(e.typeId, (porTipo.get(e.typeId) ?? 0) + 1);
      }
    } catch (e) {
      registrarErro("Desempenho: censo", e);
    }
    porDim[d.replace("minecraft:", "")] = n;
    total += n;
  }
  const top = [...porTipo].filter(([t]) => t !== "minecraft:player").sort((a, b) => b[1] - a[1]).slice(0, 10);
  return { total, itens, porDim, top };
}

let limpando = false;
/** Avisa todo mundo e, 15 s depois, remove os itens soltos no chão das três dimensões. @param {import("@minecraft/server").Player} quem */
function limparItens(quem) {
  if (limpando) return erro(quem, textos.JA_LIMPANDO);
  limpando = true;
  world.sendMessage(textos.AVISO_LIMPEZA);
  system.runTimeout(() => {
    let n = 0;
    for (const d of ["minecraft:overworld", "minecraft:nether", "minecraft:the_end"]) {
      try {
        for (const e of world.getDimension(d).getEntities({ type: "minecraft:item" })) {
          e.remove();
          n++;
        }
      } catch (e) {
        registrarErro("Desempenho: limpar itens", e);
      }
    }
    limpando = false;
    world.sendMessage(textos.LIMPOU(n));
  }, 15 * 20);
}

// ------------------------------------------------------------------------------------------------ detector de farms
const DIMENSOES = ["minecraft:overworld", "minecraft:nether", "minecraft:the_end"];

/** Procura aglomerados de bichos e de itens (sob demanda). @returns {F.Aglomerado[]} */
export function acharFarms() {
  /** @type {F.Ente[]} */
  const entes = [];
  for (const d of DIMENSOES) {
    try {
      for (const e of world.getDimension(d).getEntities()) {
        if (F.ignorar(e.typeId)) continue;
        const l = e.location;
        entes.push({ tipo: e.typeId, x: l.x, y: l.y, z: l.z, dim: d });
      }
    } catch (e) {
      registrarErro("Desempenho: farms", e);
    }
  }
  return F.agrupar(entes);
}

// ------------------------------------------------------------------------------------------------ registro periódico (só leitura)
const INTERVALO_REGISTRO = 20 * 60 * 10; // 10 min
system.runInterval(() => {
  try {
    const jogadores = world.getAllPlayers().length;
    if (jogadores === 0) return; // servidor vazio: nada a medir
    console.log(F.linhaDesempenho({ tps: tps(), jogadores, censo: censo(), aglomerados: acharFarms() }));
  } catch (e) {
    registrarErro("Desempenho: registro", e);
  }
}, INTERVALO_REGISTRO);

// ------------------------------------------------------------------------------------------------ modo emergência
const CHAVE_EMERGENCIA = "vulpus:emergencia";
let estado = F.estadoInicial();
/** @returns {{ spawn: boolean } | undefined} */
const lerEmergencia = () => lerMundo(CHAVE_EMERGENCIA, undefined);
export const emergenciaAtiva = () => estado.ativa;

/** Avisa só a equipe online. @param {string} texto */
function avisarEquipe(texto) {
  for (const p of world.getAllPlayers()) if (ehStaff(p)) p.sendMessage(texto);
}

function entrarEmergencia() {
  try {
    salvarMundo(CHAVE_EMERGENCIA, { spawn: world.gameRules.doMobSpawning });
    world.gameRules.doMobSpawning = false;
  } catch (e) {
    registrarErro("Desempenho: emergência (entrar)", e);
  }
  let limpeza = "";
  try {
    limpeza = limparAgora("imediato");
  } catch (e) {
    registrarErro("Desempenho: emergência (limpar)", e);
  }
  avisarEquipe(textos.EMERGENCIA_LIGOU(limpeza));
  registrarLogEquipe("sistema", "modo emergência", "ligou: TPS baixo");
}

function sairEmergencia() {
  try {
    const salvo = lerEmergencia();
    world.gameRules.doMobSpawning = salvo ? salvo.spawn : true;
    salvarMundo(CHAVE_EMERGENCIA, undefined);
  } catch (e) {
    registrarErro("Desempenho: emergência (sair)", e);
  }
  avisarEquipe(textos.EMERGENCIA_DESLIGOU);
  registrarLogEquipe("sistema", "modo emergência", "desligou: TPS normal");
}

/** Reinício com a emergência ligada: continua ligada até o TPS voltar (quem desliga é o passo). */
system.run(() => {
  try {
    if (lerEmergencia()) estado = { ...estado, ativa: true, ultimaEntrada: Date.now() };
  } catch (e) {
    registrarErro("Desempenho: emergência (retomar)", e);
  }
});

system.runInterval(() => {
  try {
    if (world.getAllPlayers().length === 0) return;
    const r = F.passo(estado, tps().atual, Date.now());
    estado = r.estado;
    if (r.acao === "entrar") entrarEmergencia();
    else if (r.acao === "sair") sairEmergencia();
  } catch (e) {
    registrarErro("Desempenho: emergência", e);
  }
}, 20);

/** Liga ou desliga na mão (botão da staff). @param {import("@minecraft/server").Player} quem */
function alternarEmergencia(quem) {
  if (estado.ativa) {
    estado = { ...estado, ativa: false, altoDesde: 0, baixoDesde: 0 };
    sairEmergencia();
  } else {
    estado = { ativa: true, baixoDesde: 0, altoDesde: 0, ultimaEntrada: Date.now() };
    entrarEmergencia();
  }
  registrarLogEquipe(quem.name, "modo emergência", estado.ativa ? "ligou na mão" : "desligou na mão");
}

/** @param {import("@minecraft/server").Player} player @param {() => any} [voltar] */
async function menuFarms(player, voltar) {
  if (!ehStaff(player)) return erro(player, textos.SO_EQUIPE);
  const aqui = () => menuFarms(player, voltar);
  const a = acharFarms();
  const lista = new Lista(textos.FARMS_TITULO).texto(textos.FARMS_CORPO(a));
  lista.botao(textos.BOTAO_ATUALIZAR, ICONES.voltar, () => aqui());
  for (const x of a.slice(0, 6)) {
    lista.botao(textos.FARMS_IR(x), ICONES.mundo, async (p) => {
      if (!ehStaff(p)) return;
      try {
        p.teleport({ x: x.x, y: x.y + 2, z: x.z }, { dimension: world.getDimension(x.dim) });
        registrarLogEquipe(p.name, "ir a aglomerado", `${x.natureza} ${x.total} em ${x.x} ${x.y} ${x.z}`);
      } catch (e) {
        registrarErro("Desempenho: ir ao farm", e);
      }
    });
  }
  await lista.voltar(voltar).abrir(player);
}

/** @param {import("@minecraft/server").Player} player @param {() => any} [voltar] */
export async function menuDesempenho(player, voltar) {
  if (!ehStaff(player)) return erro(player, textos.SO_EQUIPE);
  const aqui = () => menuDesempenho(player, voltar);
  const t = tps();
  const c = censo();
  const lista = new Lista(textos.TITULO).texto(textos.CORPO(t, c, world.getAllPlayers().length) + (estado.ativa ? `\n\n${textos.EMERGENCIA_LINHA}` : ""));
  lista.botao(textos.BOTAO_ATUALIZAR, ICONES.voltar, (p) => aqui());
  lista.botao(textos.BOTAO_LIMPAR, ICONES.apagar, async (p) => {
    if (!ehStaff(p)) return;
    if (await confirmar(p, { titulo: textos.BOTAO_LIMPAR, texto: textos.CONFIRMA_LIMPAR(c.itens) })) limparItens(p);
    else await aqui();
  });
  lista.botao(textos.BOTAO_FARMS, ICONES.mundo, (p) => menuFarms(p, aqui));
  lista.botao(estado.ativa ? textos.BOTAO_EMERGENCIA_OFF : textos.BOTAO_EMERGENCIA_ON, ICONES.tempo, async (p) => {
    if (!ehStaff(p)) return;
    if (await confirmar(p, { titulo: textos.TITULO_EMERGENCIA, texto: textos.CONFIRMA_EMERGENCIA(estado.ativa) })) alternarEmergencia(p);
    await aqui();
  });
  lista.botao(textos.BOTAO_DICAS, ICONES.regras, (p) => new Lista(textos.BOTAO_DICAS).texto(textos.DICAS).voltar(aqui).abrir(p));
  await lista.voltar(voltar).abrir(player);
}
