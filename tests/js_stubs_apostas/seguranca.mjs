// Cenários de SEGURANÇA do motor das apostas (sistemas/apostas.js): interruptor desligado, "devolver todas", ids, corrida da staff, reentrega de item,
// vigia, teto de saldo, identidade do item, marca (duplicação), falha de gravação, limites do dia, janela de reconexão e trava de formulário.
// Mundo falso em tests/js_stubs_apostas (o Minecraft é simulado: isto NÃO prova que funciona dentro do jogo). Imprime um JSON.
import path from "node:path";
import { pathToFileURL, fileURLToPath } from "node:url";
import { itemFalso, jogadorFalso, novoSim } from "./sim.mjs";

const AQUI = path.dirname(fileURLToPath(import.meta.url)); // fileURLToPath e NÃO .pathname: o pathname vem com %20 e quebra em pasta com espaço no nome
const URL_APOSTAS = pathToFileURL(path.resolve(AQUI, "../../addon/vulpus_bp/scripts/sistemas/apostas.js")).href;
let versao = 0;
const carregar = () => import(`${URL_APOSTAS}?s=${++versao}`);

// relógio controlável: avança sem esperar
const agoraReal = Date.now.bind(Date);
Date.now = () => agoraReal() + (globalThis.__off ?? 0);
const avancar = (ms) => { globalThis.__off = (globalThis.__off ?? 0) + ms; };

const out = {};
const lerRec = (sim, id) => (sim.props.has(`vulpus:apostas:r:${id}`) ? JSON.parse(sim.props.get(`vulpus:apostas:r:${id}`)) : null);
const indice = (sim) => (sim.props.has("vulpus:apostas:i") ? JSON.parse(sim.props.get("vulpus:apostas:i")).abertas : []);
const historico = (sim) => (sim.props.has("vulpus:apostas:h") ? JSON.parse(sim.props.get("vulpus:apostas:h")) : []);
const caudas = (sim, id) => sim.jogadores.get(id).caudas;
const itensDe = (p) => p.inv.slots.filter(Boolean).map((i) => `${i.typeId}x${i.amount}`);
const textos = (sim, id) => sim.mensagens.filter((m) => m.para === id).map((m) => m.texto);
const propCaudas = (n) => ({ tipo: "caudas", caudas: n, g: { caudas: n }, resumo: `${n} Caudas` });
const livre = () => undefined;
const espada = (extra = {}) => itemFalso("minecraft:diamond_sword", 1, { enc: [{ id: "minecraft:sharpness", nivel: 5 }], ...extra });
const cajado = () => itemFalso("minecraft:stick", 1, { nameTag: "Cajado" });

async function mundo(cfg = {}) {
  const sim = novoSim();
  Object.assign(sim.cfg, { duelosApostaMaxPorHora: 0, duelosApostaMaxDiaDupla: 0, ...cfg });
  sim.duelosVivos = new Set();
  globalThis.__sim = sim;
  globalThis.__off = 0;
  const A = await carregar();
  A.definirGanchos({ ocupado: (p) => sim.ocupados.has(p.id), dueloVivo: (id) => sim.duelosVivos.has(id) });
  return { sim, A };
}
async function reiniciar(sim) { // o mundo persiste; o módulo recomeça do zero (queda do servidor)
  globalThis.__sim = sim;
  const B = await carregar();
  B.definirGanchos({ ocupado: (p) => sim.ocupados.has(p.id), dueloVivo: (id) => sim.duelosVivos.has(id) });
  return B;
}
const pernaDe = (id, nome, g, st, dest = "", valor = 0) => ({ id, nome, g, st, dest, valor, nota: "" });
function gravarRec(sim, rec) {
  sim.props.set(`vulpus:apostas:r:${rec.id}`, JSON.stringify(rec));
  const idx = sim.props.has("vulpus:apostas:i") ? JSON.parse(sim.props.get("vulpus:apostas:i")) : { seq: 9, abertas: [] };
  idx.abertas.push(rec.id);
  sim.props.set("vulpus:apostas:i", JSON.stringify(idx));
}
const recBase = (id, tipo, estado, a, b, extra = {}) => ({ v: 1, id, tipo, estado, criada: Date.now(), duelo: 0, taxaPct: 0, vencedor: "", motivo: "", p: { a, b }, ...extra });

// 1) Interruptor desligado: nada novo, o que já está aberto segue; "devolver todas" é seguro e idempotente
{
  const { sim, A } = await mundo();
  sim.duelosVivos.add(99);
  const ana = jogadorFalso(sim, "A", "Ana", { caudas: 500 });
  const bia = jogadorFalso(sim, "B", "Bia", { caudas: 300 });
  const cris = jogadorFalso(sim, "C", "Cris", { itens: { 0: espada() } });
  const dani = jogadorFalso(sim, "D", "Dani", { itens: { 3: cajado() } });
  const edu = jogadorFalso(sim, "E", "Edu");
  const fia = jogadorFalso(sim, "F", "Fia");
  sim.pets.set("E", { own: { raposa: [2, 3] }, ativos: [], vitrine: "" });
  sim.pets.set("F", { own: { gato: [1, 0] }, ativos: [], vitrine: "" });
  const gus = jogadorFalso(sim, "G", "Gus", { caudas: 500 });
  const hal = jogadorFalso(sim, "H", "Hal", { caudas: 500 });
  jogadorFalso(sim, "I", "Ivo", { caudas: 400 });
  jogadorFalso(sim, "J", "Jo", { caudas: 400 });
  // uma aposta em dúvida (Caudas sem rastro), montada à mão como depois de uma queda
  gravarRec(sim, recBase("z9", "caudas", "decidida", pernaDe("I", "Ivo", { caudas: 50 }, "ambigua", "b", 50), pernaDe("J", "Jo", { caudas: 50 }, "liquidada", "b", 0), { vencedor: "b" }));
  const id1 = await A.aceitarComAposta(bia, ana, propCaudas(100), livre);
  sim.escolhas = [0];
  const propItem = await A.montarProposta(cris, dani, "item");
  sim.escolhas = [0];
  const id2 = await A.aceitarComAposta(dani, cris, propItem, livre);
  sim.escolhas = [0];
  const propPet = await A.montarProposta(edu, fia, "pet");
  sim.escolhas = [0];
  const id3 = await A.aceitarComAposta(fia, edu, propPet, livre);
  const id4 = await A.aceitarComAposta(hal, gus, propCaudas(50), livre);
  A.ligarAoDuelo(id4, 99);
  const r = { travadas: [id1, id2, id3, id4].map((i) => typeof i) };
  sim.cfg.duelosApostasLigado = false; // a staff desligou
  r.novaProposta = (await A.montarProposta(ana, bia, "caudas")) ?? null;
  r.novoAceite = (await A.aceitarComAposta(bia, ana, propCaudas(10), livre)) ?? null;
  r.avisoDesligado = textos(sim, "A").some((t) => t.includes("desligadas"));
  A.decidirAposta(id1, "A"); // o que já estava aberto continua valendo e paga
  r.pagaComDesligado = [caudas(sim, "A"), caudas(sim, "B")];
  const x1 = A.devolverTodasAbertas("staff");
  r.devolver1 = { ...x1, cris: itensDe(cris), dani: itensDe(dani), edu: Object.keys(sim.pets.get("E").own), fia: Object.keys(sim.pets.get("F").own), gus: caudas(sim, "G"), hal: caudas(sim, "H") };
  r.aposDevolver = [...indice(sim)].sort();
  const x2 = A.devolverTodasAbertas("staff"); // idempotente
  r.devolver2 = x2;
  r.estruturas = sim.estruturas.size;
  r.depoisDoDuelo = (() => { A.decidirAposta(id4, null, "empate"); return [caudas(sim, "G"), caudas(sim, "H"), [...indice(sim)].sort()]; })();
  r.id4 = id4;
  out.desligado = r;
}

// 2) ids: com separador e sem colisão
{
  const { sim, A } = await mundo();
  const ana = jogadorFalso(sim, "A", "Ana", { caudas: 100000 });
  const bia = jogadorFalso(sim, "B", "Bia", { caudas: 100000 });
  const ids = [];
  for (let i = 0; i < 12; i++) {
    const id = await A.aceitarComAposta(bia, ana, propCaudas(10), livre);
    ids.push(id);
    if (id) A.decidirAposta(id, i % 2 ? "A" : "B");
  }
  const r = { unicos: new Set(ids).size === ids.length, comSeparador: ids.every((i) => typeof i === "string" && /^[0-9a-z]+_[0-9a-z]+$/.test(i)), n: ids.length };
  // colisão forçada: o índice já tem "6_0" e o sorteio vai dar 0
  const w = await mundo();
  jogadorFalso(w.sim, "A", "Ana", { caudas: 1000 });
  jogadorFalso(w.sim, "B", "Bia", { caudas: 1000 });
  gravarRec(w.sim, recBase("6_0", "caudas", "decidida", pernaDe("A", "Ana", { caudas: 1 }, "liquidada"), pernaDe("B", "Bia", { caudas: 1 }, "liquidada"), { vencedor: "a" }));
  const idx = JSON.parse(w.sim.props.get("vulpus:apostas:i")); idx.seq = 4; w.sim.props.set("vulpus:apostas:i", JSON.stringify(idx));
  const sorteio = Math.random;
  Math.random = () => 0;
  const id = await w.A.aceitarComAposta(w.sim.online.get("B"), w.sim.online.get("A"), propCaudas(10), livre);
  Math.random = sorteio;
  r.colisao = { novo: id, diferente: id !== "6_0", antigoIntacto: lerRec(w.sim, "6_0")?.id === "6_0" };
  out.ids = r;
}

// 3) Corrida de duas pessoas da staff: só um credita
{
  const { sim, A } = await mundo();
  jogadorFalso(sim, "A", "Ana", { caudas: 500 });
  const bia = jogadorFalso(sim, "B", "Bia", { caudas: 500 });
  const s1 = jogadorFalso(sim, "S1", "Staff1");
  const s2 = jogadorFalso(sim, "S2", "Staff2");
  gravarRec(sim, recBase("r1", "caudas", "decidida", pernaDe("A", "Ana", { caudas: 40 }, "ambigua", "b", 40), pernaDe("B", "Bia", { caudas: 40 }, "liquidada", "b", 0), { vencedor: "b" }));
  sim.escolhas = [1, 1]; // staff 1: abre a aposta e escolhe "creditar"
  sim.aoConfirmar = async () => { // enquanto o formulário da staff 1 está aberto, a staff 2 faz tudo
    sim.escolhas.unshift(1, 1);
    await A.menuApostasStaff(s2);
  };
  await A.menuApostasStaff(s1);
  out.corridaStaff = { biaSaldo: caudas(sim, "B"), aberta: indice(sim), hist: historico(sim).map((h) => h.estado), s1Avisado: textos(sim, "S1").some((t) => t.includes("já foi resolvida")), log: sim.log.filter((l) => l.includes("creditou")).length };
}

// 4) Reentregar o item de uma perna em dúvida
{
  const monta = async (cenario) => {
    const { sim, A } = await mundo();
    const ana = jogadorFalso(sim, "A", "Ana");
    const bia = jogadorFalso(sim, "B", "Bia");
    jogadorFalso(sim, "S1", "Staff1");
    const item = (est) => ({ t: "minecraft:diamond_sword", q: 1, n: "", r: "espada", sig: "s", est, mk: "r2:a" });
    gravarRec(sim, recBase("r2", "item", "decidida", pernaDe("A", "Ana", { item: item("ap_r2_a") }, "ambigua", "b"), pernaDe("B", "Bia", { item: { ...item("ap_r2_b"), mk: "" } }, "liquidada", "b"), { vencedor: "b" }));
    if (cenario !== "sem_estrutura") sim.estruturas.set("vulpus:ah_ap_r2_a", itemFalso("minecraft:diamond_sword", 1, { props: [["vulpus:ap", "r2:a"]] }));
    if (cenario === "ja_entregue") bia.inv.slots[5] = itemFalso("minecraft:diamond_sword", 1, { props: [["vulpus:ap", "r2:a"]] });
    sim.escolhas = [1, 1];
    await A.menuApostasStaff(sim.online.get("S1"));
    const rec = lerRec(sim, "r2");
    return { sim, bia, ana, rec };
  };
  const r = {};
  { const { sim, bia, rec } = await monta("ja_entregue"); r.jaEntregue = { bia: itensDe(bia), perna: rec?.p.a.st, estruturas: sim.estruturas.size, aviso: textos(sim, "S1").some((t) => t.includes("já recebeu")) }; }
  { const { sim, bia, rec } = await monta("sem_estrutura"); r.semEstrutura = { bia: itensDe(bia), perna: rec?.p.a.st, aviso: textos(sim, "S1").some((t) => t.includes("não existe mais")) }; }
  { const { sim, bia, rec } = await monta("ok"); r.reentrega = { bia: itensDe(bia), estruturas: sim.estruturas.size, fechou: rec === null, hist: historico(sim).map((h) => [h.estado, h.v]) }; }
  out.reentregar = r;
}

// 5) Vigia: travada sem duelo vivo por mais de 2 minutos é devolvida
{
  const { sim, A } = await mundo();
  const mk = (id, nome) => jogadorFalso(sim, id, nome, { caudas: 500 });
  const [a1, b1, a2, b2, a3, b3] = [mk("A", "Ana"), mk("B", "Bia"), mk("C", "Cris"), mk("D", "Dani"), mk("E", "Edu"), mk("F", "Fia")];
  const i1 = await A.aceitarComAposta(b1, a1, propCaudas(100), livre); A.ligarAoDuelo(i1, 5); // duelo 5 nunca existiu (deu erro)
  const i2 = await A.aceitarComAposta(b2, a2, propCaudas(100), livre); A.ligarAoDuelo(i2, 6); sim.duelosVivos.add(6); // duelo vivo
  const i3 = await A.aceitarComAposta(b3, a3, propCaudas(100), livre); // nunca ligou a duelo nenhum
  const r = {};
  avancar(60_000); A.tentarPendencias();
  r.aos60s = { abertas: indice(sim).length, saldos: [caudas(sim, "A"), caudas(sim, "B")] };
  avancar(70_000); A.tentarPendencias(); // 130 s
  r.aos130s = { abertas: indice(sim).sort(), i2, saldos1: [caudas(sim, "A"), caudas(sim, "B")], saldos3: [caudas(sim, "E"), caudas(sim, "F")], saldos2: [caudas(sim, "C"), caudas(sim, "D")], hist: historico(sim).map((h) => h.estado), log: sim.log.filter((l) => l.includes("sem duelo")).length };
  avancar(3_600_000); A.tentarPendencias(); // 1 h depois, o duelo 6 ainda vive
  r.duelo6Vivo = { aberta: indice(sim) };
  out.vigia = r;
}

// 6) Teto de saldo: o prêmio espera "retido" em vez de ser jogado fora
{
  const { sim, A } = await mundo();
  const ana = jogadorFalso(sim, "A", "Ana", { caudas: 500 });
  const bia = jogadorFalso(sim, "B", "Bia", { caudas: 999_999_950 });
  const id = await A.aceitarComAposta(bia, ana, propCaudas(100), livre);
  A.decidirAposta(id, "B");
  const r = { depoisDePagar: [caudas(sim, "A"), caudas(sim, "B")], aberta: indice(sim).length, pernas: lerRec(sim, id).p ? [lerRec(sim, id).p.a.st, lerRec(sim, id).p.b.st] : null, aviso: textos(sim, "B").some((t) => t.includes("limite do jogo")) };
  sim.jogadores.get("B").caudas -= 200; // ela gastou
  A.tentarPendencias();
  r.final = { saldos: [caudas(sim, "A"), caudas(sim, "B")], aberta: indice(sim).length, hist: historico(sim).map((h) => [h.estado, h.v]) };
  out.tetoSaldo = r;
}

// 7) Identidade do item
{
  const r = {};
  { // poção trocada entre a proposta e o aceite (mesmo tipo, outro efeito)
    const { sim, A } = await mundo();
    const ana = jogadorFalso(sim, "A", "Ana", { itens: { 0: itemFalso("minecraft:potion", 1, { pocao: ["minecraft:healing", "drink"] }) } });
    const bia = jogadorFalso(sim, "B", "Bia", { itens: { 3: cajado() } });
    sim.escolhas = [0];
    const prop = await A.montarProposta(ana, bia, "item");
    r.resumo = prop?.resumo ?? null;
    ana.inv.slots[0] = itemFalso("minecraft:potion", 1, { pocao: ["minecraft:poison", "drink"] });
    sim.escolhas = [0];
    const id = await A.aceitarComAposta(bia, ana, prop, livre);
    r.pocaoTrocada = { id: id ?? null, estruturas: sim.estruturas.size, anaTem: ana.inv.slots[0]?.getComponent("minecraft:potion")?.potionEffectType.id };
  }
  { // recipientes, itens de minigame e itens que voltam sozinhos ficam de fora
    const { sim, A } = await mundo();
    const ana = jogadorFalso(sim, "A", "Ana", { itens: {
      0: itemFalso("minecraft:white_shulker_box", 1), 1: itemFalso("minecraft:bundle", 1), 2: itemFalso("minecraft:stick", 1, { conteudo: true }),
      3: itemFalso("minecraft:glass_bottle", 1, { lore: ["§8mgfrasco:x", "§7Use para beber."] }), 4: itemFalso("minecraft:stick", 1, { keep: true }), 5: itemFalso("minecraft:stick", 1, { nameTag: "Cajado" }),
    } });
    const bia = jogadorFalso(sim, "B", "Bia");
    sim.escolhas = [0];
    const prop = await A.montarProposta(ana, bia, "item");
    r.opcoes = sim.ultimaLista.botoes.length; // só o Cajado
    r.escolhida = prop?.resumo ?? null;
  }
  { // item que empilha: o slot e a compatibilidade da pilha são conferidos na hora de travar
    const { sim, A } = await mundo();
    const faixa = (variante, q = 1) => itemFalso("minecraft:banner", q, { nameTag: "Faixa", variante, max: 16 });
    const ana = jogadorFalso(sim, "A", "Ana", { itens: { 0: faixa("A") } });
    const bia = jogadorFalso(sim, "B", "Bia", { itens: { 3: cajado() } });
    sim.escolhas = [0];
    const prop = await A.montarProposta(ana, bia, "item");
    ana.inv.slots[0] = faixa("B"); // mesma assinatura (tipo, nome, quantidade...), outra variante
    sim.escolhas = [0];
    const id = await A.aceitarComAposta(bia, ana, prop, livre);
    r.variante = { id: id ?? null, estruturas: sim.estruturas.size, anaTem: itensDe(ana) };
  }
  out.identidade = r;
}

// 8) Item em "liquidando" depois de uma queda: nunca entrega duas vezes
{
  const r = {};
  const novaAposta = async (itemA, itemB, extraSim = {}) => {
    const { sim, A } = await mundo();
    Object.assign(sim, extraSim);
    const ana = jogadorFalso(sim, "A", "Ana", { itens: { 0: itemA() } });
    const bia = jogadorFalso(sim, "B", "Bia", { itens: { 3: itemB() } });
    sim.escolhas = [0];
    const prop = await A.montarProposta(ana, bia, "item");
    sim.escolhas = [0];
    const id = await A.aceitarComAposta(bia, ana, prop, livre);
    return { sim, A, ana, bia, id };
  };
  const quedaNaEntrega = (sim, id) => { // o item já saiu da estrutura e chegou ao inventário da Bia, mas o registro ficou "liquidando" e a estrutura de pé
    const rec = lerRec(sim, id);
    rec.p.a.st = "liquidando";
    sim.props.set(`vulpus:apostas:r:${id}`, JSON.stringify(rec));
    return rec;
  };
  { // A) item NÃO empilhável: tem marca; a reconciliação acha a marca no inventário do vencedor
    const { sim, A, bia, id } = await novaAposta(() => espada(), () => itemFalso("minecraft:iron_sword", 1));
    const nome = `vulpus:ah_ap_${id}_a`;
    r.marcaNaEstrutura = sim.estruturas.get(nome)?.getDynamicProperty("vulpus:ap") === `${id}:a`;
    sim.ocupados.add("B");
    A.decidirAposta(id, "B");
    quedaNaEntrega(sim, id);
    const noInv = sim.estruturas.get(nome).clone(); // moveItem já aconteceu (o item tem a marca), a estrutura NÃO foi apagada
    bia.inv.slots[10] = noInv;
    sim.ocupados.clear();
    const antigoFariaIsto = "retida"; // a regra antiga (estrutura existe => "retida") entregaria uma 2ª espada
    const B = await reiniciar(sim);
    B.reconciliarTudo();
    r.marcado = { antigoFaria: antigoFariaIsto, espadasDiamante: bia.inv.slots.filter((i) => i?.typeId === "minecraft:diamond_sword").length, estruturas: sim.estruturas.size, fechou: lerRec(sim, id) === null, hist: historico(sim).map((h) => [h.estado, h.v]), inventario: itensDe(bia).sort() };
  }
  { // B) item empilhável (sem marca): fica "ambigua" para a staff, sem entregar de novo
    const faixa = () => itemFalso("minecraft:banner", 1, { nameTag: "Faixa", max: 16 });
    const { sim, A, bia, id } = await novaAposta(faixa, cajado);
    const nome = `vulpus:ah_ap_${id}_a`;
    r.semMarca = { mk: lerRec(sim, id).p.a.g.item.mk };
    sim.ocupados.add("B");
    A.decidirAposta(id, "B");
    quedaNaEntrega(sim, id);
    bia.inv.slots[10] = sim.estruturas.get(nome).clone();
    sim.ocupados.clear();
    const B = await reiniciar(sim);
    B.reconciliarTudo();
    r.empilhavel = { faixas: bia.inv.slots.filter((i) => i?.typeId === "minecraft:banner").length, perna: lerRec(sim, id)?.p.a.st, aberta: indice(sim).length, log: sim.log.some((l) => l.includes("aposta em dúvida")) };
  }
  { // C) com a marca e o vencedor OFFLINE: espera ele entrar; ao entrar, confere e fecha sem duplicar
    const { sim, A, bia, id } = await novaAposta(() => espada(), () => itemFalso("minecraft:iron_sword", 1));
    const nome = `vulpus:ah_ap_${id}_a`;
    sim.ocupados.add("B");
    A.decidirAposta(id, "B");
    quedaNaEntrega(sim, id);
    bia.inv.slots[10] = sim.estruturas.get(nome).clone();
    sim.ocupados.clear();
    sim.online.delete("B");
    const B = await reiniciar(sim);
    B.reconciliarTudo();
    const offline = { perna: lerRec(sim, id).p.a.st, estruturas: sim.estruturas.size };
    sim.online.set("B", bia);
    B.tentarPendencias();
    r.destinoOffline = { offline, depois: { espadas: bia.inv.slots.filter((i) => i?.typeId === "minecraft:diamond_sword").length, estruturas: sim.estruturas.size, fechou: lerRec(sim, id) === null } };
  }
  { // D) se a marca NÃO sobrevive ao armazém, a primeira entrega descobre e as marcas são desligadas
    const { sim, A, bia, id } = await novaAposta(() => espada(), () => itemFalso("minecraft:iron_sword", 1), { marcaPerdida: true });
    A.decidirAposta(id, "B");
    const depois = { marcaGravada: sim.props.get("vulpus:apostas:marca"), log: sim.log.some((l) => l.includes("marca")), espadas: itensDe(bia).filter((x) => x.includes("sword")).length };
    // a aposta seguinte já não usa marca
    const outra = await (async () => {
      const ana = jogadorFalso(sim, "C", "Cris", { itens: { 0: espada() } });
      const dani = jogadorFalso(sim, "D", "Dani", { itens: { 3: itemFalso("minecraft:iron_sword", 1) } });
      sim.escolhas = [0];
      const prop = await A.montarProposta(ana, dani, "item");
      sim.escolhas = [0];
      const id2 = await A.aceitarComAposta(dani, ana, prop, livre);
      return lerRec(sim, id2).p.a.g.item.mk;
    })();
    r.marcaPerdida = { ...depois, proximaMk: outra };
  }
  out.liquidando = r;
}

// 9) Gravação do registro que falha: nada é pago nem devolvido "de cabeça"
{
  const r = {};
  { // a) a intenção nem grava: nada sai de ninguém e nada fica aberto
    const { sim, A } = await mundo();
    const ana = jogadorFalso(sim, "A", "Ana", { caudas: 500 });
    const bia = jogadorFalso(sim, "B", "Bia", { caudas: 300 });
    sim.falhaChaves = /^vulpus:apostas:r:/; sim.falhaPermitidas = 0;
    const id = await A.aceitarComAposta(bia, ana, propCaudas(100), livre);
    r.intencao = { id: id ?? null, saldos: [caudas(sim, "A"), caudas(sim, "B")], aberta: indice(sim) };
  }
  { // b) a garantia saiu mas o registro "retida" não gravou: congela; a staff devolve quando o mundo voltar a gravar
    const { sim, A } = await mundo();
    const ana = jogadorFalso(sim, "A", "Ana", { caudas: 500 });
    const bia = jogadorFalso(sim, "B", "Bia", { caudas: 300 });
    const s1 = jogadorFalso(sim, "S1", "Staff1");
    sim.falhaChaves = /^vulpus:apostas:r:/; sim.falhaPermitidas = 2; // travando + retirando(a) gravam; retida(a) não
    const id = await A.aceitarComAposta(bia, ana, propCaudas(100), livre);
    const ab = indice(sim);
    A.tentarPendencias(); A.tentarPendencias();
    const congelada = { id: id ?? null, saldos: [caudas(sim, "A"), caudas(sim, "B")], aberta: ab, aviso: textos(sim, "A").some((t) => t.includes("em dúvida")), logCongelou: sim.log.some((l) => l.includes("congelada")) };
    sim.falhaChaves = undefined; // o mundo voltou a gravar
    sim.escolhas = [1, 1]; // abre a aposta; detalhe: [0] retomar, [1] devolver tudo
    await A.menuApostasStaff(s1);
    r.travarCongela = { congelada, depoisDeDevolver: { saldos: [caudas(sim, "A"), caudas(sim, "B")], aberta: indice(sim), hist: historico(sim).map((h) => h.estado) } };
  }
  { // c) o pagamento não grava: não paga; "retomar" grava de novo e segue
    const { sim, A } = await mundo();
    const ana = jogadorFalso(sim, "A", "Ana", { caudas: 500 });
    const bia = jogadorFalso(sim, "B", "Bia", { caudas: 300 });
    const s1 = jogadorFalso(sim, "S1", "Staff1");
    const id = await A.aceitarComAposta(bia, ana, propCaudas(100), livre);
    sim.falhaChaves = /^vulpus:apostas:r:/; sim.falhaPermitidas = 0;
    A.decidirAposta(id, "A");
    A.tentarPendencias();
    const congelada = { saldos: [caudas(sim, "A"), caudas(sim, "B")], aberta: indice(sim), pagou: textos(sim, "A").some((t) => t.includes("ganhou")) };
    sim.escolhas = [1, 0];
    await A.menuApostasStaff(s1); // ainda não grava: não muda nada
    const aindaNaoGrava = { saldos: [caudas(sim, "A"), caudas(sim, "B")], aberta: indice(sim).length };
    sim.falhaChaves = undefined;
    sim.escolhas = [1, 0];
    await A.menuApostasStaff(s1);
    r.pagamentoCongela = { congelada, aindaNaoGrava, depoisDeRetomar: { saldos: [caudas(sim, "A"), caudas(sim, "B")], aberta: indice(sim), hist: historico(sim).map((h) => [h.estado, h.v]) } };
  }
  out.gravar = r;
}

// 10) Limites do dia, tempo de jogo e staff
{
  const r = {};
  const par = async (cfg, prep) => {
    const { sim, A } = await mundo(cfg);
    const ps = Object.fromEntries(["A", "B", "C"].map((id) => [id, jogadorFalso(sim, id, id, { caudas: 100000 })]));
    prep?.(sim, ps);
    return { sim, A, ps };
  };
  { const { sim, A, ps } = await par({}, (s, p) => { s.jogadores.get("A").tempo = 3600; });
    r.horasJogo = { id: (await A.aceitarComAposta(ps.B, ps.A, propCaudas(100), livre)) ?? null, aviso: textos(sim, "B").some((t) => t.includes("5 h de jogo")) }; }
  { const { sim, A, ps } = await par({}, (s) => s.staff.add("A"));
    const bloqueada = (await A.aceitarComAposta(ps.B, ps.A, propCaudas(100), livre)) ?? null;
    sim.cfg.duelosApostaStaffPode = true;
    const liberada = (await A.aceitarComAposta(ps.B, ps.A, propCaudas(100), livre)) ?? null;
    r.staff = { bloqueada, aviso: textos(sim, "B").some((t) => t.includes("equipe")), liberada: typeof liberada }; }
  { const { sim, A, ps } = await par({ duelosApostaTetoDiaJogador: 150 });
    const i1 = await A.aceitarComAposta(ps.B, ps.A, propCaudas(100), livre); A.decidirAposta(i1, "A");
    const i2 = await A.aceitarComAposta(ps.C, ps.A, propCaudas(100), livre); // Ana (outra dupla) já apostou 100 nas últimas 24 h
    avancar(25 * 3600_000);
    const i3 = await A.aceitarComAposta(ps.C, ps.A, propCaudas(100), livre);
    r.tetoJogador = { primeira: typeof i1, segunda: i2 ?? null, aviso: textos(sim, "C").some((t) => t.includes("máximo de Caudas")), depoisDe25h: typeof i3 }; }
  { const { sim, A, ps } = await par({ duelosApostaTetoDiaDupla: 150 });
    const i1 = await A.aceitarComAposta(ps.B, ps.A, propCaudas(100), livre); A.decidirAposta(i1, "A");
    const i2 = await A.aceitarComAposta(ps.B, ps.A, propCaudas(100), livre);
    r.tetoDupla = { primeira: typeof i1, segunda: i2 ?? null, aviso: textos(sim, "B").some((t) => t.includes("juntos")) }; }
  { const { sim, A, ps } = await par({ duelosApostaFluxoDiaDupla: 150 });
    const i1 = await A.aceitarComAposta(ps.B, ps.A, propCaudas(100), livre); A.decidirAposta(i1, "A"); // Ana ganha 100 da Bia
    const i2 = await A.aceitarComAposta(ps.B, ps.A, propCaudas(100), livre); // pior caso: 200 de saldo líquido > 150
    const i3 = await A.aceitarComAposta(ps.C, ps.A, propCaudas(100), livre); // outra dupla não tem nada a ver
    r.fluxo = { primeira: typeof i1, segunda: i2 ?? null, aviso: textos(sim, "B").some((t) => t.includes("saldo")), outraDupla: typeof i3 }; }
  { const { sim, A, ps } = await par({ duelosApostaMaxDiaDupla: 2 });
    const ids = [];
    for (let i = 0; i < 3; i++) { const id = await A.aceitarComAposta(ps.B, ps.A, propCaudas(10), livre); ids.push(id ?? null); if (id) A.decidirAposta(id, null); }
    r.quantidade = { feitas: ids.filter(Boolean).length, terceiraBarrada: ids[2] === null, aviso: textos(sim, "B").some((t) => t.includes("24 h")) }; }
  out.abuso = r;
}

// 11) Saiu no meio da luta: janela de reconexão
{
  const r = {};
  const base = async (cfg = {}) => {
    const { sim, A } = await mundo(cfg);
    const mk = (id) => jogadorFalso(sim, id, id, { caudas: 500 });
    return { sim, A, mk };
  };
  { // a) volta a tempo: devolve
    const { sim, A, mk } = await base();
    const ana = mk("A"); const bia = mk("B");
    const id = await A.aceitarComAposta(bia, ana, propCaudas(100), livre);
    A.decidirAposta(id, "B", "empate", "A");
    const espera = { estado: lerRec(sim, id).estado, queda: !!lerRec(sim, id).queda, saldos: [caudas(sim, "A"), caudas(sim, "B")], aviso: textos(sim, "B").some((t) => t.includes("espera 60 s")) };
    sim.online.delete("A"); A.tentarPendencias();
    avancar(20_000); sim.online.set("A", ana); A.tentarPendencias();
    r.voltaATempo = { espera, saldos: [caudas(sim, "A"), caudas(sim, "B")], hist: historico(sim).map((h) => [h.estado, h.v]), usos: JSON.parse(sim.props.get("vulpus:apostas:quedas")).A.length };
  }
  { // b) não volta: a desistência vale e o outro leva
    const { sim, A, mk } = await base();
    const ana = mk("A"); const bia = mk("B");
    const id = await A.aceitarComAposta(bia, ana, propCaudas(100), livre);
    A.decidirAposta(id, "B", "empate", "A");
    sim.online.delete("A"); A.tentarPendencias();
    avancar(30_000); A.tentarPendencias();
    const antes = [caudas(sim, "A"), caudas(sim, "B")];
    avancar(40_000); A.tentarPendencias();
    r.naoVolta = { antes, depois: [caudas(sim, "A"), caudas(sim, "B")], hist: historico(sim).map((h) => [h.estado, h.v]) };
  }
  { // c) volta tarde demais: paga
    const { sim, A, mk } = await base();
    const ana = mk("A"); const bia = mk("B");
    const id = await A.aceitarComAposta(bia, ana, propCaudas(100), livre);
    A.decidirAposta(id, "B", "empate", "A");
    sim.online.delete("A"); A.tentarPendencias();
    avancar(61_000); sim.online.set("A", ana); A.tentarPendencias();
    r.voltaTarde = { saldos: [caudas(sim, "A"), caudas(sim, "B")], hist: historico(sim).map((h) => [h.estado, h.v]) };
  }
  { // d) só 2 usos por dia: o terceiro paga na hora
    const { sim, A, mk } = await base();
    const ana = mk("A");
    const parceiros = ["B", "C", "D"].map(mk);
    const desfechos = [];
    for (const p of parceiros) {
      const id = await A.aceitarComAposta(p, ana, propCaudas(10), livre);
      A.decidirAposta(id, p.id, "empate", "A");
      const esperou = !!lerRec(sim, id)?.queda;
      sim.online.delete("A"); A.tentarPendencias();
      avancar(5_000); sim.online.set("A", ana); A.tentarPendencias();
      desfechos.push({ esperou, fechou: lerRec(sim, id) === null });
    }
    r.cota = desfechos;
  }
  { // e) janela 0 = vale na hora (como antes)
    const { sim, A, mk } = await base({ duelosApostaGraceSeg: 0 });
    const ana = mk("A"); const bia = mk("B");
    const id = await A.aceitarComAposta(bia, ana, propCaudas(100), livre);
    A.decidirAposta(id, "B", "empate", "A");
    r.semJanela = { saldos: [caudas(sim, "A"), caudas(sim, "B")], hist: historico(sim).map((h) => [h.estado, h.v]) };
  }
  out.queda = r;
}

// 12) Formulário esquecido aberto não prende a pessoa
{
  const { sim, A } = await mundo();
  const ana = jogadorFalso(sim, "A", "Ana", { caudas: 500 });
  const bia = jogadorFalso(sim, "B", "Bia", { caudas: 500 });
  let soltar;
  const esquecido = new Promise((res) => { soltar = res; });
  sim.respostas = [esquecido];
  const velha = A.montarProposta(ana, bia, "caudas"); // o formulário nunca é respondido
  const r = { preso: A.emTransacaoAposta("A") };
  const bloqueado = await A.montarProposta(ana, bia, "caudas"); // enquanto a trava vale, não monta outra
  r.bloqueado = bloqueado ?? null;
  avancar(61_000);
  r.livreDepoisDe60s = !A.emTransacaoAposta("A");
  sim.respostas = [[100]];
  const nova = await A.montarProposta(ana, bia, "caudas");
  r.nova = nova ? nova.resumo : null;
  soltar([50]); // o formulário velho finalmente é respondido
  const resultadoVelho = await velha;
  r.velha = resultadoVelho ?? null;
  r.avisoExpirou = textos(sim, "A").some((t) => t.includes("demorou demais"));
  r.saldo = caudas(sim, "A");
  out.formulario = r;
}

console.log(JSON.stringify(out));
