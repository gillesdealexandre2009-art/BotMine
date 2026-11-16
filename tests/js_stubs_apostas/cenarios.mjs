// Cenários do motor das apostas (sistemas/apostas.js) com o mundo falso desta pasta. Imprime um JSON com o que aconteceu.
import path from "node:path";
import { pathToFileURL, fileURLToPath } from "node:url";
import { itemFalso, jogadorFalso, novoSim } from "./sim.mjs";

const AQUI = path.dirname(fileURLToPath(import.meta.url)); // fileURLToPath e NÃO .pathname: o pathname vem com %20 e quebra em pasta com espaço no nome
const URL_APOSTAS = pathToFileURL(path.resolve(AQUI, "../../addon/vulpus_bp/scripts/sistemas/apostas.js")).href;
let versao = 0;
const carregar = () => import(`${URL_APOSTAS}?v=${++versao}`);

const out = {};
const lerRec = (sim, id) => (sim.props.has(`vulpus:apostas:r:${id}`) ? JSON.parse(sim.props.get(`vulpus:apostas:r:${id}`)) : null);
const indice = (sim) => (sim.props.has("vulpus:apostas:i") ? JSON.parse(sim.props.get("vulpus:apostas:i")).abertas : []);
const historico = (sim) => (sim.props.has("vulpus:apostas:h") ? JSON.parse(sim.props.get("vulpus:apostas:h")) : []);
const caudas = (sim, id) => sim.jogadores.get(id).caudas;
const itensDe = (p) => p.inv.slots.filter(Boolean).map((i) => `${i.typeId}x${i.amount}`);
const textos = (sim, id) => sim.mensagens.filter((m) => m.para === id).map((m) => m.texto);

async function mundo() {
  const sim = novoSim();
  globalThis.__sim = sim;
  const A = await carregar();
  A.definirGanchos({ ocupado: (p) => sim.ocupados.has(p.id), dueloVivo: () => false });
  return { sim, A };
}
const propCaudas = (n) => ({ tipo: "caudas", caudas: n, g: { caudas: n }, resumo: `${n} Caudas` });
const livre = () => undefined;

// 1) Caudas: travar, pagar o vencedor, histórico, idempotência
{
  const { sim, A } = await mundo();
  const ana = jogadorFalso(sim, "A", "Ana", { caudas: 500 });
  const bia = jogadorFalso(sim, "B", "Bia", { caudas: 300 });
  const id = await A.aceitarComAposta(bia, ana, propCaudas(100), livre);
  const r = {};
  r.id = typeof id;
  r.saldoTravado = [caudas(sim, "A"), caudas(sim, "B")];
  r.persistidoTravado = [sim.persistidoCaudas.get("A"), sim.persistidoCaudas.get("B")]; // o saldo novo foi para o "disco" na hora
  r.estadoTravada = lerRec(sim, id).estado;
  r.indiceTravada = indice(sim);
  A.ligarAoDuelo(id, 7);
  r.dueloGravado = lerRec(sim, id).duelo;
  A.decidirAposta(id, "A");
  r.saldoPago = [caudas(sim, "A"), caudas(sim, "B")];
  r.registroApagado = lerRec(sim, id) === null && indice(sim).length === 0;
  r.hist = historico(sim).map((h) => [h.estado, h.v]);
  A.decidirAposta(id, "B"); A.decidirAposta(id, null);
  r.idempotente = [caudas(sim, "A"), caudas(sim, "B")];
  r.msgGanhou = textos(sim, "A").some((t) => t.includes("ganhou")) && textos(sim, "B").some((t) => t.includes("perdeu"));
  r.log = sim.log.map((l) => l.split(" | ")[1]);
  out.caudasVence = r;
}

// 2) Taxa da casa só nas Caudas, arredondada para baixo
{
  const { sim, A } = await mundo();
  sim.cfg.duelosApostaTaxaPct = 10;
  const ana = jogadorFalso(sim, "A", "Ana", { caudas: 500 });
  const bia = jogadorFalso(sim, "B", "Bia", { caudas: 500 });
  const id = await A.aceitarComAposta(bia, ana, propCaudas(100), livre);
  A.decidirAposta(id, "B");
  out.taxa = { saldos: [caudas(sim, "A"), caudas(sim, "B")], somaFinal: caudas(sim, "A") + caudas(sim, "B") };
}

// 3) Empate / duelo cancelado / saída no preparo devolvem tudo
{
  const r = {};
  for (const [nome, vencedor, motivo] of [["empate", null, "empate"], ["cancelado", null, "cancelado"], ["preparo", null, "preparo"], ["erro", null, "erro"]]) {
    const { sim, A } = await mundo();
    const ana = jogadorFalso(sim, "A", "Ana", { caudas: 500 });
    const bia = jogadorFalso(sim, "B", "Bia", { caudas: 300 });
    const id = await A.aceitarComAposta(bia, ana, propCaudas(100), livre);
    A.decidirAposta(id, vencedor, motivo);
    r[nome] = { saldos: [caudas(sim, "A"), caudas(sim, "B")], hist: historico(sim).map((h) => [h.estado, h.v]), aberta: indice(sim).length };
  }
  { // cancelarAposta (duelo cancelado antes da luta)
    const { sim, A } = await mundo();
    const ana = jogadorFalso(sim, "A", "Ana", { caudas: 500 });
    const bia = jogadorFalso(sim, "B", "Bia", { caudas: 300 });
    const id = await A.aceitarComAposta(bia, ana, propCaudas(50), livre);
    A.cancelarAposta(id);
    r.cancelarAposta = [caudas(sim, "A"), caudas(sim, "B"), indice(sim).length];
  }
  out.reembolsos = r;
}

// 4) Recusas e falhas ANTES de travar não tiram nada
{
  const r = {};
  { // saldo insuficiente do alvo
    const { sim, A } = await mundo();
    const ana = jogadorFalso(sim, "A", "Ana", { caudas: 500 });
    const bia = jogadorFalso(sim, "B", "Bia", { caudas: 50 });
    const id = await A.aceitarComAposta(bia, ana, propCaudas(100), livre);
    r.semSaldo = { id: id ?? null, saldos: [caudas(sim, "A"), caudas(sim, "B")], indice: indice(sim), msg: textos(sim, "B").some((t) => t.includes("Caudas suficientes")) };
  }
  { // o duelo não pode mais começar
    const { sim, A } = await mundo();
    const ana = jogadorFalso(sim, "A", "Ana", { caudas: 500 });
    const bia = jogadorFalso(sim, "B", "Bia", { caudas: 500 });
    const id = await A.aceitarComAposta(bia, ana, propCaudas(100), () => "Sem arena livre.");
    r.semArena = { id: id ?? null, saldos: [caudas(sim, "A"), caudas(sim, "B")], indice: indice(sim) };
  }
  { // valor fora dos limites
    const { sim, A } = await mundo();
    const ana = jogadorFalso(sim, "A", "Ana", { caudas: 50000 });
    const bia = jogadorFalso(sim, "B", "Bia", { caudas: 50000 });
    const abaixo = await A.aceitarComAposta(bia, ana, propCaudas(5), livre);
    const acima = await A.aceitarComAposta(bia, ana, propCaudas(99999), livre);
    r.limites = { abaixo: abaixo ?? null, acima: acima ?? null, saldos: [caudas(sim, "A"), caudas(sim, "B")] };
  }
  { // a gravação do registro falha: nada pode sair dos jogadores
    const { sim, A } = await mundo();
    const ana = jogadorFalso(sim, "A", "Ana", { caudas: 500 });
    const bia = jogadorFalso(sim, "B", "Bia", { caudas: 500 });
    sim.falhaSalvar = true;
    const id = await A.aceitarComAposta(bia, ana, propCaudas(100), livre);
    r.semGravar = { id: id ?? null, saldos: [caudas(sim, "A"), caudas(sim, "B")] };
  }
  out.antesDeTravar = r;
}

// 5) Item: guarda no armazém, entrega só depois que o vencedor está livre e com espaço; falha no 2º item devolve o 1º
{
  const espada = () => itemFalso("minecraft:diamond_sword", 1, { enc: [{ id: "minecraft:sharpness", nivel: 5 }], dano: 3, lore: ["x"] });
  const cajado = () => itemFalso("minecraft:stick", 1, { nameTag: "Cajado" });
  const r = {};
  {
    const { sim, A } = await mundo();
    const ana = jogadorFalso(sim, "A", "Ana", { itens: { 0: espada() } });
    const bia = jogadorFalso(sim, "B", "Bia", { itens: { 3: cajado(), 4: itemFalso("vulpus:menu"), 5: itemFalso("minecraft:stick", 1, { lock: "slot" }) } });
    sim.escolhas = [0];
    const prop = await A.montarProposta(ana, bia, "item");
    r.proposta = prop ? [prop.tipo, prop.resumo] : null;
    sim.escolhas = [0]; // o alvo escolhe (só o Cajado aparece: o item da Vulpus e o travado ficam de fora)
    r.opcoesDoAlvo = null;
    const id = await A.aceitarComAposta(bia, ana, prop, livre);
    r.opcoesDoAlvo = sim.ultimaLista.botoes.length;
    r.id = typeof id;
    r.inventariosTravados = [itensDe(ana), itensDe(bia)];
    r.estruturas = [...sim.estruturas.keys()].length;
    const rec = lerRec(sim, id);
    r.pernas = [rec.p.a.st, rec.p.b.st, rec.estado];
    // Bia vence, mas está na arena (ocupada): nada é entregue ainda
    sim.ocupados.add("B");
    A.decidirAposta(id, "B");
    r.depoisDeDecidir = { estado: lerRec(sim, id).estado, estruturas: sim.estruturas.size, biaItens: itensDe(bia) };
    A.tentarPendencias();
    r.aindaOcupada = { estruturas: sim.estruturas.size, aberta: indice(sim).length };
    // inventário cheio: espera
    sim.ocupados.delete("B");
    const cheio = bia.inv.slots.map((x, i) => (x ? x : itemFalso("minecraft:dirt", 1)));
    const guardados = bia.inv.slots.slice();
    for (let i = 0; i < 36; i++) bia.inv.slots[i] = bia.inv.slots[i] ?? itemFalso("minecraft:dirt", 1);
    A.tentarPendencias();
    r.cheio = { estruturas: sim.estruturas.size, aberta: indice(sim).length, aviso: textos(sim, "B").some((t) => t.includes("libere espaço")) };
    // libera 2 espaços: entrega as duas garantias (a dele volta e a da Ana chega)
    bia.inv.slots[10] = undefined; bia.inv.slots[11] = undefined;
    A.tentarPendencias();
    r.entregue = { estruturas: sim.estruturas.size, aberta: indice(sim).length, hist: historico(sim).map((h) => [h.estado, h.v]), temEspada: bia.inv.slots.some((i) => i?.typeId === "minecraft:diamond_sword" && i.extra.enc?.[0]?.nivel === 5), temCajado: bia.inv.slots.some((i) => i?.nameTag === "Cajado"), anaItens: itensDe(ana) };
  }
  { // a garantia do 2º jogador não consegue ser guardada: o 1º item volta e nada fica aberto
    const { sim, A } = await mundo();
    const ana = jogadorFalso(sim, "A", "Ana", { itens: { 0: espada() } });
    const bia = jogadorFalso(sim, "B", "Bia", { itens: { 3: cajado() } });
    sim.escolhas = [0];
    const prop = await A.montarProposta(ana, bia, "item");
    sim.escolhas = [0];
    sim.falhaNaChamada = 2; // a 2ª chamada de guardar() (o item da Bia) falha
    const id = await A.aceitarComAposta(bia, ana, prop, livre);
    r.falhaNoSegundo = { id: id ?? null, anaVolta: itensDe(ana), biaTem: itensDe(bia), estruturas: sim.estruturas.size, aberta: indice(sim).length, hist: historico(sim).map((h) => h.estado) };
  }
  { // o item mudou de lugar/quantidade entre a escolha e o travamento
    const { sim, A } = await mundo();
    const ana = jogadorFalso(sim, "A", "Ana", { itens: { 0: espada() } });
    const bia = jogadorFalso(sim, "B", "Bia", { itens: { 3: cajado() } });
    sim.escolhas = [0];
    const prop = await A.montarProposta(ana, bia, "item");
    ana.inv.slots[0] = itemFalso("minecraft:diamond_sword", 1, { enc: [{ id: "minecraft:sharpness", nivel: 1 }] }); // trocou por outra espada
    sim.escolhas = [0];
    const id = await A.aceitarComAposta(bia, ana, prop, livre);
    r.itemMudou = { id: id ?? null, estruturas: sim.estruturas.size, anaTem: itensDe(ana) };
  }
  { // empate devolve cada item ao dono
    const { sim, A } = await mundo();
    const ana = jogadorFalso(sim, "A", "Ana", { itens: { 0: espada() } });
    const bia = jogadorFalso(sim, "B", "Bia", { itens: { 3: cajado() } });
    sim.escolhas = [0];
    const prop = await A.montarProposta(ana, bia, "item");
    sim.escolhas = [0];
    const id = await A.aceitarComAposta(bia, ana, prop, livre);
    A.decidirAposta(id, null, "empate");
    r.empateItens = { ana: itensDe(ana), bia: itensDe(bia), estruturas: sim.estruturas.size, hist: historico(sim).map((h) => h.estado) };
  }
  { // o desafiante recusa o item que o outro ofereceu
    const { sim, A } = await mundo();
    const ana = jogadorFalso(sim, "A", "Ana", { itens: { 0: espada() } });
    const bia = jogadorFalso(sim, "B", "Bia", { itens: { 3: cajado() } });
    sim.escolhas = [0];
    const prop = await A.montarProposta(ana, bia, "item");
    sim.escolhas = [0];
    sim.confirmacoes = [false];
    const id = await A.aceitarComAposta(bia, ana, prop, livre);
    r.recusou = { id: id ?? null, ana: itensDe(ana), bia: itensDe(bia), estruturas: sim.estruturas.size };
  }
  { // só itens proibidos no inventário
    const { sim, A } = await mundo();
    const ana = jogadorFalso(sim, "A", "Ana", { itens: { 0: itemFalso("vulpus:kitsune_sword"), 1: itemFalso("minecraft:stick", 1, { lock: "inventory" }) } });
    const bia = jogadorFalso(sim, "B", "Bia");
    sim.escolhas = [0];
    const prop = await A.montarProposta(ana, bia, "item");
    r.soProibidos = { prop: prop ?? null, aviso: textos(sim, "A").some((t) => t.includes("não tem itens")) };
  }
  out.item = r;
}

// 6) Pet: sai da coleção, vai inteiro (nível e fragmentos) para o vencedor
{
  const r = {};
  const base = async () => {
    const { sim, A } = await mundo();
    const ana = jogadorFalso(sim, "A", "Ana");
    const bia = jogadorFalso(sim, "B", "Bia");
    sim.pets.set("A", { own: { raposa: [2, 3], coruja: [1, 0], gato: [1, 0] }, ativos: ["coruja"], vitrine: "gato" });
    sim.pets.set("B", { own: { gato: [1, 5], rato: [1, 0] }, ativos: [], vitrine: "" });
    return { sim, A, ana, bia };
  };
  {
    const { sim, A, ana, bia } = await base();
    sim.escolhas = [0];
    const prop = await A.montarProposta(ana, bia, "pet");
    r.opcoesDoDesafiante = sim.ultimaLista.botoes.length; // raposa (a coruja está equipada, o gato é de vitrine e a Bia já tem o gato)
    sim.escolhas = [0];
    const id = await A.aceitarComAposta(bia, ana, prop, livre);
    r.travado = { id: typeof id, opcoesDoAlvo: sim.ultimaLista.botoes.length, ana: Object.keys(sim.pets.get("A").own).sort(), bia: Object.keys(sim.pets.get("B").own).sort() };
    A.decidirAposta(id, "B");
    r.venceuB = { ana: Object.keys(sim.pets.get("A").own).sort(), bia: Object.entries(sim.pets.get("B").own).sort().map(([k, v]) => `${k}:${v.join("/")}`), hist: historico(sim).map((h) => [h.estado, h.v]) };
  }
  {
    const { sim, A, ana, bia } = await base();
    sim.escolhas = [0];
    const prop = await A.montarProposta(ana, bia, "pet");
    sim.escolhas = [0];
    const id = await A.aceitarComAposta(bia, ana, prop, livre);
    A.decidirAposta(id, null, "empate");
    r.empate = { ana: Object.entries(sim.pets.get("A").own).sort().map(([k, v]) => `${k}:${v.join("/")}`), bia: Object.entries(sim.pets.get("B").own).sort().map(([k, v]) => `${k}:${v.join("/")}`) };
  }
  { // sem nenhum pet que possa apostar
    const { sim, A, ana, bia } = await base();
    sim.pets.set("A", { own: { coruja: [1, 0] }, ativos: ["coruja"], vitrine: "" });
    sim.escolhas = [0];
    const prop = await A.montarProposta(ana, bia, "pet");
    r.semPets = { prop: prop ?? null, aviso: textos(sim, "A").some((t) => t.includes("não tem pets")) };
  }
  out.pet = r;
}

// 7) Depois de uma queda do servidor
{
  const r = {};
  { // aposta travada de Caudas: o duelo sumiu, tudo volta
    const { sim, A } = await mundo();
    const ana = jogadorFalso(sim, "A", "Ana", { caudas: 500 });
    const bia = jogadorFalso(sim, "B", "Bia", { caudas: 300 });
    const id = await A.aceitarComAposta(bia, ana, propCaudas(100), livre);
    A.ligarAoDuelo(id, 3);
    globalThis.__sim = sim; // o mundo persiste; o módulo recomeça do zero
    const B = await carregar();
    B.definirGanchos({ ocupado: () => false, dueloVivo: () => false });
    B.reconciliarTudo();
    r.travada = { saldos: [caudas(sim, "A"), caudas(sim, "B")], aberta: indice(sim).length, hist: historico(sim).map((h) => h.estado), log: sim.log.some((l) => l.includes("aposta recuperada")) };
  }
  { // aposta travada de item com o vencedor ocupado, depois a queda: a entrega continua
    const espada = itemFalso("minecraft:diamond_sword", 1, { enc: [{ id: "minecraft:sharpness", nivel: 5 }] });
    const { sim, A } = await mundo();
    const ana = jogadorFalso(sim, "A", "Ana", { itens: { 0: espada } });
    const bia = jogadorFalso(sim, "B", "Bia", { itens: { 3: itemFalso("minecraft:stick", 1, { nameTag: "Cajado" }) } });
    sim.escolhas = [0];
    const prop = await A.montarProposta(ana, bia, "item");
    sim.escolhas = [0];
    const id = await A.aceitarComAposta(bia, ana, prop, livre);
    sim.ocupados.add("B");
    A.decidirAposta(id, "B");
    sim.ocupados.clear();
    const B = await carregar();
    B.definirGanchos({ ocupado: () => false, dueloVivo: () => false });
    B.reconciliarTudo();
    r.decididaContinua = { estruturas: sim.estruturas.size, aberta: indice(sim).length, biaTemEspada: bia.inv.slots.some((i) => i?.typeId === "minecraft:diamond_sword"), hist: historico(sim).map((h) => [h.estado, h.v]) };
  }
  const gravar = (sim, rec) => {
    sim.props.set(`vulpus:apostas:r:${rec.id}`, JSON.stringify(rec));
    sim.props.set("vulpus:apostas:i", JSON.stringify({ seq: 9, abertas: [rec.id] }));
  };
  const perna = (id, nome, g, st, dest = "", valor = 0) => ({ id, nome, g, st, dest, valor, nota: "" });
  { // queda no meio de tirar Caudas: sem rastro, vai para a staff (não devolve nem paga no escuro)
    const { sim } = await mundo();
    jogadorFalso(sim, "A", "Ana", { caudas: 400 });
    jogadorFalso(sim, "B", "Bia", { caudas: 300 });
    gravar(sim, { v: 1, id: "q1", tipo: "caudas", estado: "travando", criada: 1, duelo: 0, taxaPct: 0, vencedor: "", motivo: "", p: { a: perna("A", "Ana", { caudas: 100 }, "retirando"), b: perna("B", "Bia", { caudas: 100 }, "pendente") } });
    const B = await carregar();
    B.definirGanchos({ ocupado: () => false, dueloVivo: () => false });
    B.reconciliarTudo();
    const rec = lerRec(sim, "q1");
    r.caudasAmbigua = { estado: rec.estado, pernas: [rec.p.a.st, rec.p.b.st], saldos: [caudas(sim, "A"), caudas(sim, "B")], aberta: indice(sim), log: sim.log.some((l) => l.includes("aposta em dúvida")) };
  }
  { // queda no meio de guardar o item: a estrutura existe, então o item volta para o dono
    const { sim } = await mundo();
    const ana = jogadorFalso(sim, "A", "Ana");
    jogadorFalso(sim, "B", "Bia");
    const item = { t: "minecraft:diamond_sword", q: 1, n: "", r: "espada", sig: "s", est: "ap_q2_a" };
    sim.estruturas.set("vulpus:ah_ap_q2_a", itemFalso("minecraft:diamond_sword", 1));
    gravar(sim, { v: 1, id: "q2", tipo: "item", estado: "travando", criada: 1, duelo: 0, taxaPct: 0, vencedor: "", motivo: "", p: { a: perna("A", "Ana", { item }, "retirando"), b: perna("B", "Bia", { item: { ...item, est: "ap_q2_b" } }, "pendente") } });
    const B = await carregar();
    B.definirGanchos({ ocupado: () => false, dueloVivo: () => false });
    B.reconciliarTudo();
    r.itemRetirando = { anaTem: itensDe(ana), estruturas: sim.estruturas.size, aberta: indice(sim).length, hist: historico(sim).map((h) => h.estado) };
  }
  { // a estrutura não existe: o item nunca saiu do dono (nada a devolver)
    const { sim } = await mundo();
    const ana = jogadorFalso(sim, "A", "Ana", { itens: { 0: itemFalso("minecraft:diamond_sword", 1) } });
    jogadorFalso(sim, "B", "Bia");
    const item = { t: "minecraft:diamond_sword", q: 1, n: "", r: "espada", sig: "s", est: "ap_q3_a" };
    gravar(sim, { v: 1, id: "q3", tipo: "item", estado: "travando", criada: 1, duelo: 0, taxaPct: 0, vencedor: "", motivo: "", p: { a: perna("A", "Ana", { item }, "retirando"), b: perna("B", "Bia", { item: { ...item, est: "ap_q3_b" } }, "pendente") } });
    const B = await carregar();
    B.definirGanchos({ ocupado: () => false, dueloVivo: () => false });
    B.reconciliarTudo();
    r.itemNaoSaiu = { anaTem: itensDe(ana), aberta: indice(sim).length, hist: historico(sim).map((h) => h.estado) };
  }
  { // pet: tirado da coleção mas o registro ficou "retirando" -> volta; pet que nunca saiu -> nada a devolver
    const { sim } = await mundo();
    jogadorFalso(sim, "A", "Ana");
    jogadorFalso(sim, "B", "Bia");
    sim.pets.set("A", { own: {}, ativos: [], vitrine: "" }); // o pet SAIU da coleção da Ana
    sim.pets.set("B", { own: { gato: [1, 0] }, ativos: [], vitrine: "" }); // o da Bia continua com ela
    gravar(sim, { v: 1, id: "q4", tipo: "pet", estado: "travando", criada: 1, duelo: 0, taxaPct: 0, vencedor: "", motivo: "", p: { a: perna("A", "Ana", { pet: { id: "raposa", nome: "Raposa", nivel: 2, frags: 3 } }, "retirando"), b: perna("B", "Bia", { pet: { id: "gato", nome: "Gato", nivel: 1, frags: 0 } }, "retirando") } });
    const B = await carregar();
    B.definirGanchos({ ocupado: () => false, dueloVivo: () => false });
    B.reconciliarTudo();
    r.petRetirando = { ana: Object.entries(sim.pets.get("A").own).map(([k, v]) => `${k}:${v.join("/")}`), bia: Object.keys(sim.pets.get("B").own), aberta: indice(sim).length, hist: historico(sim).map((h) => h.estado) };
  }
  out.queda = r;
}

// 8) Limites, elegibilidade e chaves da staff
{
  const r = {};
  {
    const { sim, A } = await mundo();
    jogadorFalso(sim, "B", "Bia", { caudas: 500 });
    const ana = jogadorFalso(sim, "A", "Ana", { caudas: 500, nivel: 2 });
    const bia = sim.online.get("B");
    r.nivelBaixo = { id: (await A.aceitarComAposta(bia, ana, propCaudas(100), livre)) ?? null, saldo: caudas(sim, "A"), aviso: textos(sim, "B").some((t) => t.includes("nível 5")) };
  }
  {
    const { sim, A } = await mundo();
    const ana = jogadorFalso(sim, "A", "Ana", { caudas: 500, primeira: Date.now() - 3600_000 });
    const bia = jogadorFalso(sim, "B", "Bia", { caudas: 500 });
    r.contaNova = { id: (await A.aceitarComAposta(bia, ana, propCaudas(100), livre)) ?? null, aviso: textos(sim, "B").some((t) => t.includes("24 h")) };
  }
  {
    const { sim, A } = await mundo();
    const ana = jogadorFalso(sim, "A", "Ana", { caudas: 500, modo: "Creative" });
    const bia = jogadorFalso(sim, "B", "Bia", { caudas: 500 });
    r.criativo = { id: (await A.aceitarComAposta(bia, ana, propCaudas(100), livre)) ?? null };
  }
  {
    const { sim, A } = await mundo();
    const ana = jogadorFalso(sim, "A", "Ana", { caudas: 5000 });
    const bia = jogadorFalso(sim, "B", "Bia", { caudas: 5000 });
    const ids = [];
    for (let i = 0; i < 4; i++) {
      const id = await A.aceitarComAposta(bia, ana, propCaudas(10), livre);
      ids.push(id ?? null);
      if (id) A.decidirAposta(id, i % 2 ? "A" : "B");
    }
    r.paresPorHora = { feitas: ids.filter(Boolean).length, quartaBarrada: ids[3] === null, aviso: textos(sim, "B").some((t) => t.includes("última hora")) };
  }
  {
    const { sim, A } = await mundo();
    jogadorFalso(sim, "A", "Ana"); jogadorFalso(sim, "B", "Bia");
    r.opcoes = A.opcoesDeAposta().map((o) => o.id);
    sim.armazemPronto = false;
    r.semArmazem = A.opcoesDeAposta().map((o) => o.id);
    sim.armazemPronto = true;
    sim.cfg.duelosApostaItensLigado = false;
    r.itensDesligados = A.opcoesDeAposta().map((o) => o.id);
    sim.cfg.duelosApostasLigado = false;
    r.tudoDesligado = A.opcoesDeAposta().map((o) => o.id);
    const ana = sim.online.get("A"), bia = sim.online.get("B");
    r.propostaDesligada = (await A.montarProposta(ana, bia, "caudas")) ?? null;
    r.aceitarDesligada = (await A.aceitarComAposta(bia, ana, propCaudas(100), livre)) ?? null;
  }
  {
    const { sim, A } = await mundo();
    const ana = jogadorFalso(sim, "A", "Ana", { caudas: 500 });
    const bia = jogadorFalso(sim, "B", "Bia", { caudas: 500 });
    sim.respostas = [[200]];
    const prop = await A.montarProposta(ana, bia, "caudas");
    r.montarCaudas = prop ? [prop.tipo, prop.caudas, prop.resumo] : null;
    sim.respostas = [[999999]];
    r.montarCaudasAlto = (await A.montarProposta(ana, bia, "caudas")) ?? null;
    sim.respostas = [undefined];
    r.montarCancelou = (await A.montarProposta(ana, bia, "caudas")) ?? null;
    r.semAposta = (await A.montarProposta(ana, bia, "nenhuma"));
    r.emTransacaoDepois = A.emTransacaoAposta("A");
  }
  out.limites = r;
}

console.log(JSON.stringify(out));
