// Cenários de falha das molduras no mundo falso (item no contêiner da entidade + exibição por comando). Imprime um JSON com o que aconteceu; o teste
// Python confere. O código de molduras.js e moldura_armazem.js é o de verdade.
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

/** Reinicia o mundo falso, cria a moldura em (10,64,10) e o jogador. `modo` é aplicado a TODA entidade de exibição criada (injeção de falha). */
function nova(modo = {}) {
  const m = globalThis.__m;
  m.props.clear(); m.mensagens.length = 0; m.erros.length = 0; m.entidades.length = 0; m.blocos.clear(); m.drops.length = 0;
  m.dim = mc.novaDimensao();
  const original = m.dim.spawnEntity;
  m.dim.spawnEntity = (tipo, loc) => { const e = original(tipo, loc); if (tipo === "vulpus:moldura_item") Object.assign(e, modo); return e; };
  const bloco = mc.novoBloco(m.dim, MOLDURA, 10, 64, 10);
  const jogador = mc.novoJogador(m.dim);
  return { m, bloco, jogador };
}
const exibidor = (m) => m.entidades.find((e) => e.valida && e.typeId === "vulpus:moldura_item");
/** Entidades de exibição "pela metade": contêiner e exibição não combinam (item sem exibição, exibição sem item ou tipos diferentes). */
const meiasCheias = (m) => m.entidades.filter((e) => e.valida && e.typeId === "vulpus:moldura_item" && (e.item?.typeId ?? null) !== (e.mao ?? null)).length;
const todos = (jogador) => jogador.container.slots.filter(Boolean);
const contar = (m, jogador, tipo, nome) => {
  const n = (it) => it && it.typeId === tipo && (nome === undefined || it.nameTag === nome);
  const noInv = todos(jogador).filter(n).reduce((s, i) => s + i.amount, 0);
  const noChao = m.drops.filter((d) => n(d.item)).reduce((s, d) => s + d.item.amount, 0);
  const naMoldura = m.entidades.filter((e) => e.valida && n(e.item)).reduce((s, e) => s + e.item.amount, 0);
  return { inv: noInv, chao: noChao, moldura: naMoldura, total: noInv + noChao + naMoldura };
};
const assinatura = (it) => it && JSON.stringify({ id: it.typeId, qtd: it.amount, nome: it.nameTag, lore: it.lore, dano: it.dano, enc: it.enc.map((e) => `${e.id}:${e.level}`).sort(), props: [...it.props.entries()].map(([k, v]) => `${k}=${JSON.stringify(v)}`).sort() });
function clicar(jogador, bloco, { agachado = false, mao } = {}) {
  jogador.isSneaking = agachado;
  jogador.container.slots[0] = mao?.clone();
  ouv.interagir({ player: jogador, block: bloco, itemStack: mao, isFirstEvent: true, cancel: false });
}
const espada = (nome, extra = {}) => mc.itemDe("minecraft:diamond_sword", 1, { nameTag: nome, lore: [`lore ${nome}`], ...extra });
const registro = (m) => JSON.parse(m.props.get("vulpus:molduras_itens") ?? "{}");

const saida = {};

// 1) colocar uma espada com nome/lore/propriedade dinâmica numa moldura vazia: entra inteira no contêiner, aparece na mão da entidade e sai da mão do jogador
{
  const { m, bloco, jogador } = nova();
  clicar(jogador, bloco, { mao: espada("Lâmina", { props: { marca: "m1" } }) });
  const e = exibidor(m);
  saida.colocar = { naMoldura: e?.item?.nameTag, marca: e?.item?.props.get("marca"), mao: e?.mao, maoVazia: !jogador.container.slots[0], drops: m.drops.length, registro: Object.keys(registro(m)).length, meiasCheias: meiasCheias(m) };
}

// 2) troca por item do MESMO tipo com gravação que "diz que gravou" mas não gravou (silêncio): ninguém perde nem duplica
{
  const { m, bloco, jogador } = nova();
  clicar(jogador, bloco, { mao: espada("A") });
  exibidor(m).modoContainer = "silencio";
  clicar(jogador, bloco, { mao: espada("B") });
  saida.trocaSilenciosa = { A: contar(m, jogador, "minecraft:diamond_sword", "A"), B: contar(m, jogador, "minecraft:diamond_sword", "B"), meiasCheias: meiasCheias(m) };
}

// 3) moldura NOVA com falha no armazém: o item continua na mão e nenhuma entidade fica para trás (nem pela metade)
saida.falhaNova = {};
for (const [nome, modo] of Object.entries({
  containerLanca: { modoContainer: "lanca" },
  displayRecusa: { modoDisplay: "falha" },
  displayLanca: { modoDisplay: "lanca" },
  leituraDiferente: { modoContainer: "corrompe" },
  entidadeInvalida: { valida: false },
  semContainer: { semContainer: true },
})) {
  const { m, bloco, jogador } = nova(modo);
  clicar(jogador, bloco, { mao: espada("C") });
  saida.falhaNova[nome] = {
    espadas: contar(m, jogador, "minecraft:diamond_sword", "C").total,
    maoTem: jogador.container.slots[0]?.nameTag ?? null,
    entidades: m.entidades.filter((e) => e.valida).length,
    meiasCheias: meiasCheias(m),
    recusou: m.mensagens.some((t) => t.includes("não aceitou")),
    registro: Object.keys(registro(m)).length,
  };
}

// 4) moldura EXISTENTE (com A) e falha ao gravar B: B fica na mão, A não se perde e nada fica pela metade
saida.falhaTroca = {};
for (const [nome, modo] of Object.entries({
  containerLanca: { modoContainer: "lanca" },
  displayRecusa: { modoDisplay: "falha" },
  leituraDiferente: { modoContainer: "corrompe" },
})) {
  const { m, bloco, jogador } = nova();
  clicar(jogador, bloco, { mao: espada("A") });
  Object.assign(exibidor(m), modo);
  clicar(jogador, bloco, { mao: espada("B") });
  saida.falhaTroca[nome] = { A: contar(m, jogador, "minecraft:diamond_sword", "A").total, B: contar(m, jogador, "minecraft:diamond_sword", "B").total, meiasCheias: meiasCheias(m) };
}

// 5) troca com inventário CHEIO: o item de antes cai aos pés; a rede de segurança não pode devolver uma cópia a mais
{
  const { m, bloco, jogador } = nova();
  clicar(jogador, bloco, { mao: mc.itemDe("minecraft:stick", 1, { nameTag: "X" }) });
  for (let i = 1; i < 36; i++) jogador.container.slots[i] = mc.itemDe("minecraft:dirt", 64);
  clicar(jogador, bloco, { mao: mc.itemDe("minecraft:stick", 5) });
  saida.trocaCheio = { totalX: contar(m, jogador, "minecraft:stick", "X").total, totalComuns: contar(m, jogador, "minecraft:stick", "").total, drops: m.drops.length };
}

// 6) retirar (agachado, mão vazia) com remove() que lança: o item não pode ficar no jogador E na moldura; a entidade que sobra está vazia
{
  const { m, bloco, jogador } = nova();
  clicar(jogador, bloco, { mao: espada("D") });
  exibidor(m).removeLanca = true;
  clicar(jogador, bloco, { agachado: true });
  saida.retirarRemoveLanca = { D: contar(m, jogador, "minecraft:diamond_sword", "D"), meiasCheias: meiasCheias(m), maoDaEntidade: exibidor(m)?.mao ?? null };
}

// 7) quebrar com a entidade sumida: o item sai do registro
{
  const { m, bloco, jogador } = nova();
  clicar(jogador, bloco, { mao: espada("E") });
  exibidor(m).valida = false;
  ouv.quebrar({ block: bloco, brokenBlockPermutation: { type: { id: MOLDURA } }, player: jogador });
  saida.quebrarSemEntidade = { soltou: m.drops.filter((d) => d.item.typeId === "minecraft:diamond_sword").length, nome: m.drops[0]?.item.nameTag, registroLimpo: !registro(m)[CHAVE] };
}

// 8) exibidor solto num ponto sem moldura, com registro compactado: solta o item ORIGINAL do contêiner (dados completos), uma vez só
{
  const { m } = nova();
  m.blocos.delete("10|64|10");
  const e = m.dim.spawnEntity("vulpus:moldura_item", { x: 10.5, y: 64.5, z: 10.5 });
  e.item = espada("F", { props: { marca: "original" } });
  e.mao = "minecraft:diamond_sword";
  m.props.set("vulpus:molduras_itens", JSON.stringify({ [CHAVE]: { id: "minecraft:diamond_sword", nome: "F", giro: 0, lore: ["lore F"] } }));
  laco(); laco(); laco(); laco();
  const swords = m.drops.filter((d) => d.item.typeId === "minecraft:diamond_sword");
  saida.exibidorSolto = { soltos: swords.length, marcas: swords.map((d) => d.item.props.get("marca") ?? null), registroLimpo: !registro(m)[CHAVE], entidadeViva: m.entidades.filter((x) => x.valida).length };
}

// 9) fidelidade: encantos, lore, durabilidade e propriedades dinâmicas atravessam colocar -> retirar -> colocar -> quebrar sem perder nada
{
  const { m, bloco, jogador } = nova();
  const original = espada("Lâmina", { dano: 123, enc: [{ id: "sharpness", level: 5 }, { id: "unbreaking", level: 3 }], props: { marca: "x", n: 5 } });
  clicar(jogador, bloco, { mao: original });
  clicar(jogador, bloco, { agachado: true }); // retirar
  const voltou = todos(jogador).find((s) => s.typeId === "minecraft:diamond_sword");
  clicar(jogador, bloco, { mao: voltou }); // colocar de novo
  ouv.quebrar({ block: bloco, brokenBlockPermutation: { type: { id: MOLDURA } }, player: jogador });
  const solto = m.drops.find((d) => d.item.typeId === "minecraft:diamond_sword")?.item;
  saida.fidelidade = { retirar: assinatura(voltou) === assinatura(original), quebrar: assinatura(solto) === assinatura(original), assinatura: assinatura(original) };
}

// 10) moldura ANTIGA cujo item não dá para ler: NÃO é removida (o item se perderia) e o aviso sai uma vez só
{
  const { m } = nova();
  const velha = m.dim.spawnEntity("vulpus:moldura", { x: 10.5, y: 64.5, z: 11.5 });
  velha.semContainer = true; // a entidade antiga não expõe equipamento nem contêiner: item ilegível
  laco(); laco(); laco();
  saida.antigaIlegivel = { viva: velha.valida, avisos: m.erros.filter((e) => e.includes("antiga")).length };
}

console.log(JSON.stringify(saida));
