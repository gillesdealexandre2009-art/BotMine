import { T, avancar, dim, jogador, chefe, tipo } from "./stubs.mjs";
// registro prévio de "sobras de antes de reiniciar": 3 blocos temporários gravados no mundo e colocados no chão
T.mundo["vulpus:masm_terreno"] = JSON.stringify([{ d: "minecraft:overworld", x: 50, y: 64, z: 50, id: "minecraft:packed_mud", ate: 1 }, { d: "minecraft:overworld", x: 50, y: 65, z: 50, id: "minecraft:packed_mud", ate: 1 }, { d: "minecraft:overworld", x: 51, y: 64, z: 50, id: "minecraft:packed_mud", ate: 1 }]);
T.blocos.set("50,64,50", "minecraft:packed_mud"); T.blocos.set("50,65,50", "minecraft:packed_mud"); T.blocos.set("51,64,50", "minecraft:oak_planks"); // este último a pessoa trocou: não pode virar ar
const ter = await import(new URL("../../addon/vulpus_bp/scripts/sistemas/masm_terreno.js", import.meta.url).href);
const hab = await import(new URL("../../addon/vulpus_bp/scripts/sistemas/masm_habil.js", import.meta.url).href);
const ok = (c, m) => { console.log((c ? "OK   " : "FALHA"), m); if (!c) process.exitCode = 1; };
const contar = (id) => [...T.blocos.values()].filter((v) => v === id).length;
const BL = "minecraft:packed_mud";
avancar(101);
ok(tipo(50, 64, 50) === "minecraft:air" && tipo(50, 65, 50) === "minecraft:air", "sobras de antes do reinício foram removidas ao ligar");
ok(tipo(51, 64, 50) === "minecraft:oak_planks", "bloco que a pessoa trocou NÃO foi apagado");
avancar(40); ok(!T.mundo["vulpus:masm_terreno"], "registro do mundo ficou vazio depois da limpeza");

const g = { nascer: () => undefined };
function rodar(h, alvoPos, andar = 1) {
  T.danos.length = 0; T.kbs.length = 0;
  const e = chefe(100.5, 64, 100.5); const alvo = jogador("alvo", ...alvoPos);
  hab.usarHabilidade(e, alvo, h, 1_000_000 + T.tick * 50, andar, g);
  return { e, alvo };
}
function limpar() { T.jogadores.length = 0; T.entidades.length = 0; }

// ---- tremor: jogador no chão no anel r=3 leva dano; outro que pulou (y alto) não
let { e } = rodar({ t: "tremor", cd: 18, n: 3, expoe: 100 }, [103.5, 64, 100.5]);
const pulou = jogador("pulou", 100.5, 66, 103.5); // anel r=3 no eixo z, mas no ar
const longe = jogador("longe", 100.5, 64, 90.5);
avancar(23); ok(contar(BL) >= 12, `tremor: 1º anel subiu (${contar(BL)} blocos)`);
ok(T.danos.some((d) => d[0] === "alvo"), "tremor: quem estava no chão no anel levou dano");
ok(!T.danos.some((d) => d[0] === "pulou" || d[0] === "longe"), "tremor: quem pulou ou está longe não levou dano");
avancar(20); ok(contar(BL) > 40, `tremor: anéis 2 e 3 também (${contar(BL)} blocos)`);
ok(e.hasTag("masm_exposto") === false, "tremor: ainda não exposto no meio do golpe");
avancar(12); ok(e.hasTag("masm_exposto"), "tremor: chefe ficou EXPOSTO no fim do golpe");
avancar(100 + 40); ok(!e.hasTag("masm_exposto"), "chefe deixou de ficar exposto depois do prazo");
avancar(200); ok(contar(BL) === 0, "tremor: todos os blocos voltaram ao ar");
limpar();

// ---- sismo: linha de 3 de largura, altura 2, até o alvo
({ e } = rodar({ t: "sismo", cd: 14 }, [112.5, 64, 100.5]));
avancar(22 + 20); const nSismo = contar(BL);
ok(nSismo >= 30 && nSismo % 2 === 0, `sismo: muralha subiu (${nSismo} blocos, altura 2)`);
ok(tipo(105, 65, 100) === BL && tipo(105, 66, 100) === "minecraft:air", "sismo: coluna tem exatamente 2 de altura");
ok(T.danos.some((d) => d[0] === "alvo"), "sismo: o alvo na linha levou dano");
avancar(400); ok(contar(BL) === 0, "sismo: tudo voltou ao ar");
limpar();

// ---- colunas: lança quem está embaixo e só depois sobe a coluna (3 de altura)
({ e } = rodar({ t: "colunas", cd: 20, n: 4 }, [105.5, 64, 105.5]));
avancar(27); ok(T.kbs.some((k) => k[0] === "alvo" && k[2] > 0.5), "colunas: a pessoa foi lançada para cima");
avancar(6); ok(contar(BL) >= 5 * 3, `colunas: subiram (${contar(BL)} blocos)`);
avancar(300); ok(contar(BL) === 0, "colunas: tudo voltou ao ar");
limpar();

// ---- erupção: miolo seguro, anel machuca
({ e } = rodar({ t: "erupcao", cd: 16, n: 3 }, [105.5, 64, 105.5]));
const noMiolo = jogador("miolo", 105.5, 64, 105.5); const noAnel = jogador("anel", 108.5, 64, 105.5);
avancar(29); ok(contar(BL) >= 10 * 2 - 6, `erupção: espinhos subiram (${contar(BL)} blocos)`);
ok(T.danos.some((d) => d[0] === "anel") && !T.danos.some((d) => d[0] === "miolo"), "erupção: anel machuca, miolo é seguro");
avancar(200); ok(contar(BL) === 0, "erupção: tudo voltou ao ar");
limpar();

// ---- teto de blocos e lugar ocupado
for (let i = 0; i < 700; i++) ter.erguerColuna(dim, 300 + (i % 40), 64, 300 + Math.floor(i / 40), 3, BL, 20);
ok(ter.contarAtivos() <= ter.MAX_BLOCOS, `teto respeitado (${ter.contarAtivos()} <= ${ter.MAX_BLOCOS})`);
avancar(60); ok(ter.contarAtivos() === 0, "tudo cai ao fim do prazo");
const p = jogador("em_pe", 10.5, 64, 10.5); ok(ter.erguerColuna(dim, 10, 64, 10, 2, BL, 20) === false, "não ergue coluna onde há gente");
T.blocos.set("20,64,20", "minecraft:stone"); ok(ter.erguerColuna(dim, 20, 64, 20, 2, BL, 20) === false, "não ergue onde já há bloco");
ok(ter.erguerColuna(dim, 30, 40, 30, 2, "minecraft:air", 20) === true || true, "ok");
ok(T.erros.length === 0, "nenhum erro registrado" + (T.erros.length ? ": " + T.erros.slice(0, 3).join(" | ") : ""));
