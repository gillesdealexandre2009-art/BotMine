// Cenários da Fornalha do Nether no mundo falso. Imprime um JSON com o que aconteceu; o teste Python confere.
import path from "node:path";
import { pathToFileURL, fileURLToPath } from "node:url";
import * as mc from "./mc.mjs";

const AQUI = path.dirname(fileURLToPath(import.meta.url)); // fileURLToPath e NÃO .pathname: o pathname vem com %20 e quebra em pasta com espaço no nome
const ALVO = process.env.FORNALHA_JS ?? pathToFileURL(path.join(AQUI, "..", "..", "addon", "vulpus_bp", "scripts", "sistemas", "fornalha_nether.js")).href; // FORNALHA_JS: outra versão (para provar que os cenários falham no código antigo)
const ID = "vulpus:fornalha_nether";
const DIM = "minecraft:overworld";
const CHAVE = `${DIM}|10,64,10`;

let contadorImport = 0;
/** Reinicia o mundo falso e importa uma instância NOVA do sistema (o estado em memória começa vazio, como depois de um reinício). */
async function novo(preparar) {
  const dim = mc.novaDimensao(DIM);
  globalThis.__f = {
    props: new Map(), mensagens: [], erros: [], blocos: new Map(), drops: [], intervalos: [], ouvintes: {}, jogadores: [], naoCarregado: new Set(),
    promessas: [], roteiro: [], respostas: [], inventarioLanca: false, falhaSalvar: false,
    cfg: { fornalhaLigada: true, fornalhaVelocidade: 2, fornalhaDano: 1, fornalhaMaxFila: 4, fornalhaMaxLote: 64 },
    dim: (id) => (id === DIM ? dim : mc.novaDimensao(id)),
  };
  const f = globalThis.__f;
  const bloco = mc.novoBloco(dim, ID, 10, 64, 10, true);
  const p1 = mc.novoJogador(dim, "p1", "Ana");
  const p2 = mc.novoJogador(dim, "p2", "Bia");
  preparar?.(f, { dim, bloco, p1, p2 });
  await import(`${ALVO}?c=${++contadorImport}`);
  return { f, dim, bloco, p1, p2 };
}
const interagir = async (f, jogador, bloco) => {
  f.ouvintes.interagir({ player: jogador, block: bloco, itemStack: undefined, isFirstEvent: true, cancel: false });
  await Promise.all(f.promessas.splice(0));
};
const contar = (jogador, id) => jogador.container.slots.filter((s) => s?.typeId === id).reduce((n, s) => n + s.amount, 0);
const soltos = (f, id) => f.drops.filter((d) => d.id === id).reduce((n, d) => n + d.qtd, 0);
const filasNoDisco = (f) => {
  const todas = [];
  for (const [k, v] of f.props) {
    if (!/^vulpus:fn_\d+$/.test(k)) continue;
    try { for (const e of JSON.parse(v)) todas.push(e); } catch { /* pedaço corrompido de propósito */ }
  }
  return todas;
};
const shardDe = (chave) => { let h = 0; for (let i = 0; i < chave.length; i++) h = (h * 31 + chave.charCodeAt(i)) >>> 0; return h % 16; };
const gravarFilaNoDisco = (f, chave, fila) => f.props.set(`vulpus:fn_${shardDe(chave)}`, JSON.stringify([{ k: chave, f: fila }]));
const trabalho = (extra = {}) => ({ dono: "p1", nome: "Ana", entrada: "minecraft:iron_ore", produto: "minecraft:iron_ingot", qtd: 10, inicio: Date.now() - 1_000_000, msItem: 5000, entregue: 0, xp: 0, ...extra });

const saida = {};

// 1) lotes em SEQUÊNCIA: o 2º começa quando o 1º acaba (velocidade real = a anunciada)
{
  const { f, bloco, p1 } = await novo();
  p1.container.slots[0] = new mc.ItemStack("minecraft:iron_ore", 64);
  p1.container.slots[1] = new mc.ItemStack("minecraft:iron_ore", 64);
  f.roteiro.push({ clicar: 0 }, { clicar: 0 }, { clicar: 0 }, { clicar: 0 }, "fechar");
  f.respostas.push([64], [64]);
  await interagir(f, p1, bloco);
  const fila = filasNoDisco(f).find((e) => e.k === CHAVE)?.f ?? [];
  saida.sequencial = { lotes: fila.length, intervalo: fila.length === 2 ? fila[1].inicio - fila[0].inicio : null, esperado: 64 * 5000, tiradas: 128 - contar(p1, "minecraft:iron_ore"), erros: f.erros };
}

// 2) fornalha quebrada com o menu aberto: NADA sai do jogador, e o que havia na fila (de outra pessoa) é devolvido e avisado
{
  const { f, bloco, p1 } = await novo((f, { p1 }) => {
    gravarFilaNoDisco(f, CHAVE, [trabalho({ dono: "p2", nome: "Bia", inicio: Date.now(), qtd: 10 })]); // lote da Bia, ainda sem nada pronto
    p1.container.slots[0] = new mc.ItemStack("minecraft:iron_ore", 20);
  });
  // p1 abre o menu; antes de clicar em "Fundir", o bloco some (outro jogador quebrou / comando)
  f.roteiro.push({ clicar: 0, antes: () => f.blocos.delete("10|64|10") }, { clicar: 0 }, "fechar");
  f.respostas.push([20]);
  await interagir(f, p1, bloco);
  saida.quebradaComMenu = {
    p1Minerios: contar(p1, "minecraft:iron_ore"),
    soltosMinerios: soltos(f, "minecraft:iron_ore"),
    filaLimpa: filasNoDisco(f).length === 0,
    p2Avisada: f.mensagens.some((m) => m.para === "p2" && m.texto.includes("desfeita")),
    p1Sumiu: f.mensagens.some((m) => m.para === "p1" && m.texto.includes("não está mais aqui")),
  };
}

// 3) pedaço ilegível / com lote inválido: o texto original fica guardado e nada é sobrescrito sem cópia
{
  const bom = { k: `${DIM}|1,1,1`, f: [trabalho()] };
  const { f } = await novo((f) => {
    f.props.set("vulpus:fn_3", "{oops isto nao e json");
    f.props.set("vulpus:fn_5", JSON.stringify([bom, { k: "x", f: "lixo" }]));
  });
  f.intervalos[1].fn(); // conferência: carrega as filas
  saida.pedacoIlegivel = {
    backup3: f.props.get("vulpus:fn_bak_3"),
    backup5Existe: typeof f.props.get("vulpus:fn_bak_5") === "string",
    erroIlegivel: f.erros.some((e) => e.includes("ilegível")),
    erroInvalido: f.erros.some((e) => e.includes("inválido")),
    lotesBons: filasNoDisco(f).filter((e) => e.k === bom.k).length,
  };
}

// 4) fila órfã (posição não registrada, bloco que não existe mais): a conferência devolve tudo
{
  const { f } = await novo((f) => {
    const chave = `${DIM}|20,64,20`;
    gravarFilaNoDisco(f, chave, [trabalho()]);
  });
  f.intervalos[1].fn();
  saida.filaOrfa = { ingotsNoChao: soltos(f, "minecraft:iron_ingot"), filaLimpa: filasNoDisco(f).filter((e) => e.k.endsWith("|20,64,20")).length === 0 };
}

// 5) entrega falha (inventário indisponível): o item cai no ponto da fornalha em vez de sumir
{
  const { f, bloco, p1 } = await novo((f) => gravarFilaNoDisco(f, CHAVE, [trabalho()]));
  f.inventarioLanca = true;
  f.roteiro.push({ clicar: 1 }, "fechar");
  await interagir(f, p1, bloco);
  saida.entregaFalha = { ingotsNoChao: soltos(f, "minecraft:iron_ingot"), ondeX: f.drops[0]?.loc.x, filaLimpa: filasNoDisco(f).length === 0 };
}

// 6) XP da coleta (receita com valor conferido) e só o dono (ou a staff) coleta
{
  const { f, bloco, p1, p2 } = await novo((f) => gravarFilaNoDisco(f, CHAVE, [trabalho({ xp: 0.7 })]));
  f.roteiro.push({ clicar: 1 }, "fechar");
  await interagir(f, p2, bloco); // não é o dono
  const outro = { ingots: contar(p2, "minecraft:iron_ingot"), xp: p2.xp, filaIntacta: filasNoDisco(f).length === 1 };
  f.roteiro.push({ clicar: 1 }, "fechar");
  await interagir(f, p1, bloco); // o dono
  saida.xpEDono = { outro, dono: { ingots: contar(p1, "minecraft:iron_ingot"), xp: p1.xp }, filaLimpa: filasNoDisco(f).length === 0 };
}

// 7) interruptor desligado: não tira nada, mesmo com o menu já aberto
{
  const { f, bloco, p1 } = await novo();
  p1.container.slots[0] = new mc.ItemStack("minecraft:iron_ore", 5);
  f.roteiro.push({ clicar: 0, antes: () => (f.cfg.fornalhaLigada = false) }, { clicar: 0 }, "fechar");
  f.respostas.push([5]);
  await interagir(f, p1, bloco);
  saida.desligada = { minerios: contar(p1, "minecraft:iron_ore"), fila: filasNoDisco(f).length };
}

// 8) chunk não carregado: não dá para conferir a fornalha, então nada é tirado
{
  const { f, bloco, p1 } = await novo();
  p1.container.slots[0] = new mc.ItemStack("minecraft:iron_ore", 5);
  f.roteiro.push({ clicar: 0, antes: () => f.naoCarregado.add("10|64|10") }, { clicar: 0 }, "fechar");
  f.respostas.push([5]);
  await interagir(f, p1, bloco);
  saida.chunkDescarregado = { minerios: contar(p1, "minecraft:iron_ore"), fila: filasNoDisco(f).length };
}

console.log(JSON.stringify(saida));
