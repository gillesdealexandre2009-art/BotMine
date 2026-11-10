// Cenários de falha das molduras no mundo falso. Imprime um JSON com o que aconteceu; o teste Python confere. O código de molduras.js é o de verdade.
import path from "node:path";
import { pathToFileURL } from "node:url";
import * as mc from "./mc.mjs";

const AQUI = path.dirname(new URL(import.meta.url).pathname.replace(/^\/([A-Za-z]:)/, "$1"));
const ALVO = process.env.MOLDURAS_JS ?? path.join(AQUI, "..", "..", "addon", "vulpus_bp", "scripts", "sistemas", "molduras.js");

globalThis.__m = { props: new Map(), mensagens: [], erros: [], entidades: [], blocos: new Map(), drops: [], intervalos: [], ouvintes: {}, dim: mc.novaDimensao() };
await import(pathToFileURL(ALVO).href); // registra os ouvintes e o laço de varredura
const ouv = globalThis.__m.ouvintes;
const laco = globalThis.__m.intervalos[0].fn;

const MOLDURA = "vulpus:moldura_invisivel";
const CHAVE = "minecraft:overworld|10|64|10";

/** Reinicia o mundo falso, cria a moldura em (10,64,10) e o jogador. */
function nova() {
  const m = globalThis.__m;
  m.props.clear(); m.mensagens.length = 0; m.erros.length = 0; m.entidades.length = 0; m.blocos.clear(); m.drops.length = 0;
  m.dim = mc.novaDimensao();
  const bloco = mc.novoBloco(m.dim, MOLDURA, 10, 64, 10);
  const jogador = mc.novoJogador(m.dim);
  return { m, bloco, jogador };
}
const exibidor = (m) => m.entidades.find((e) => e.valida && e.typeId === "vulpus:moldura_item");
const todos = (jogador) => jogador.container.slots.filter(Boolean);
const contar = (m, jogador, tipo, nome) => {
  const n = (it) => it && it.typeId === tipo && (nome === undefined || it.nameTag === nome);
  const noInv = todos(jogador).filter(n).reduce((s, i) => s + i.amount, 0);
  const noChao = m.drops.filter((d) => n(d.item)).reduce((s, d) => s + d.item.amount, 0);
  const naMoldura = m.entidades.filter((e) => e.valida && n(e.slot)).reduce((s, e) => s + e.slot.amount, 0);
  return { inv: noInv, chao: noChao, moldura: naMoldura, total: noInv + noChao + naMoldura };
};
function clicar(jogador, bloco, { agachado = false, mao } = {}) {
  jogador.isSneaking = agachado;
  jogador.container.slots[0] = mao?.clone();
  ouv.interagir({ player: jogador, block: bloco, itemStack: mao, isFirstEvent: true, cancel: false });
}
const espada = (nome, extra = {}) => mc.itemDe("minecraft:diamond_sword", 1, { nameTag: nome, lore: [`lore ${nome}`], ...extra });

const saida = {};

// 1) colocar uma espada com nome/lore numa moldura vazia: entra inteira e sai da mão
{
  const { m, bloco, jogador } = nova();
  clicar(jogador, bloco, { mao: espada("Lâmina", { marca: "m1" }) });
  const e = exibidor(m);
  saida.colocar = { naMoldura: e?.slot?.nameTag, maoVazia: !jogador.container.slots[0], drops: m.drops.length, registro: Object.keys(JSON.parse(m.props.get("vulpus:molduras_itens") ?? "{}")).length };
}

// 2) troca por item do MESMO tipo com gravação que "diz que gravou" mas não gravou (silêncio): antes só o tipo era conferido
{
  const { m, bloco, jogador } = nova();
  clicar(jogador, bloco, { mao: espada("A") });
  const e = exibidor(m);
  e.modoEscrita = "silencio";
  clicar(jogador, bloco, { mao: espada("B") });
  saida.trocaSilenciosa = {
    A: contar(m, jogador, "minecraft:diamond_sword", "A"),
    B: contar(m, jogador, "minecraft:diamond_sword", "B"),
    erros: m.erros.length,
  };
}

// 3) setEquipment devolve false numa moldura vazia: o item continua na mão e não sobra entidade
{
  const { m, bloco, jogador } = nova();
  const orig = mc.novaDimensao;
  const antigo = m.dim.spawnEntity;
  m.dim.spawnEntity = (t, l) => { const e = antigo(t, l); e.modoEscrita = "false"; return e; };
  clicar(jogador, bloco, { mao: espada("C") });
  saida.escritaFalse = { espadas: contar(m, jogador, "minecraft:diamond_sword", "C"), maoTem: jogador.container.slots[0]?.nameTag ?? null, entidades: m.entidades.filter((e) => e.valida).length, recusou: m.mensagens.some((t) => t.includes("não aceitou")) };
}

// 4) troca com inventário CHEIO: o item de antes cai aos pés; a rede de segurança não pode devolver uma cópia a mais
{
  const { m, bloco, jogador } = nova();
  clicar(jogador, bloco, { mao: mc.itemDe("minecraft:stick", 1, { nameTag: "X" }) }); // moldura com um graveto "X"
  for (let i = 1; i < 36; i++) jogador.container.slots[i] = mc.itemDe("minecraft:dirt", 64);
  clicar(jogador, bloco, { mao: mc.itemDe("minecraft:stick", 5) }); // mão: 5 gravetos comuns; a troca devolve o "X"
  saida.trocaCheio = { totalX: contar(m, jogador, "minecraft:stick", "X").total, totalComuns: contar(m, jogador, "minecraft:stick", "").total, drops: m.drops.length };
}

// 5) retirar (agachado, mão vazia) com remove() que lança: o item não pode ficar no jogador E na moldura
{
  const { m, bloco, jogador } = nova();
  clicar(jogador, bloco, { mao: espada("D") });
  exibidor(m).removeLanca = true;
  clicar(jogador, bloco, { agachado: true });
  saida.retirarRemoveLanca = { D: contar(m, jogador, "minecraft:diamond_sword", "D") };
}

// 6) quebrar com a entidade sumida: o item sai do registro
{
  const { m, bloco, jogador } = nova();
  clicar(jogador, bloco, { mao: espada("E") });
  exibidor(m).valida = false; // a entidade "não foi achada"
  ouv.quebrar({ block: bloco, brokenBlockPermutation: { type: { id: MOLDURA } }, player: jogador });
  saida.quebrarSemEntidade = { soltou: m.drops.filter((d) => d.item.typeId === "minecraft:diamond_sword").length, nome: m.drops[0]?.item.nameTag, registroLimpo: !(JSON.parse(m.props.get("vulpus:molduras_itens") ?? "{}"))[CHAVE] };
}

// 7) exibidor solto num ponto sem moldura, com registro compactado: solta o item ORIGINAL da entidade (dados completos), uma vez só
{
  const { m, bloco, jogador } = nova();
  m.blocos.delete("10|64|10"); // a moldura sumiu (explosão/comando)
  const e = m.dim.spawnEntity("vulpus:moldura_item", { x: 10.5, y: 64.5, z: 10.5 });
  e.slot = espada("F", { marca: "original" });
  m.props.set("vulpus:molduras_itens", JSON.stringify({ [CHAVE]: { id: "minecraft:diamond_sword", nome: "F", giro: 0, lore: ["lore F"] } }));
  laco(); laco(); laco(); laco();
  const swords = m.drops.filter((d) => d.item.typeId === "minecraft:diamond_sword");
  saida.exibidorSolto = { soltos: swords.length, marcas: swords.map((d) => d.item.marca ?? null), registroLimpo: !(JSON.parse(m.props.get("vulpus:molduras_itens") ?? "{}"))[CHAVE], entidadeViva: m.entidades.filter((x) => x.valida).length };
}

console.log(JSON.stringify(saida));
