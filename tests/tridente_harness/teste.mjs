import { T, avancar, jogador, tridente } from "./stubs.mjs";
const modulo = await import("../../addon/vulpus_bp/scripts/sistemas/tridente.js");
let falhas = 0;
const ok = (c, msg) => {
  if (c) console.log("OK", msg);
  else { falhas++; console.log("FALHA", msg); }
};
const limpar = () => { T.entidades.length = 0; T.itensNoChao.length = 0; T.timeouts.length = 0; T.erros.length = 0; T.sons.length = 0; };
const ID = "vulpus:bocchi_trident";
function segurar(p, item, ticks) {
  p.inv[0] = item;
  p.selectedSlotIndex = 0;
  T.ev.itemStartUse({ source: p, itemStack: item });
  avancar(ticks);
  T.ev.itemReleaseUse({ source: p, itemStack: item });
}

ok(modulo.ehTridenteDeTema(ID) && !modulo.ehTridenteDeTema("minecraft:trident") && modulo.temaDoTridente(ID) === 4 && modulo.temaDoTridente("vulpus:kitsune_trident") === 0, "reconhece os tridentes dos temas (e o indice do modelo)");

// 1. carga curta nao arremessa
const a = jogador("a");
segurar(a, tridente(ID), 5);
ok(T.entidades.length === 0 && a.inv[0], "soltar antes de meio segundo nao arremessa e o tridente fica na mao");

// 2. arremesso: tira da mao, lanca a entidade do tema certo com a velocidade certa
limpar();
a.inv[0] = undefined;
const it = tridente(ID, { dano: 10, nome: "Meu tridente", lore: ["linha"], encantos: [["minecraft:unbreaking", 3]] });
segurar(a, it, 12);
const e = T.entidades[0];
ok(e && e.spawnId === "vulpus:tridente_lancado<vulpus:tema_4>", "lanca a entidade com o tema da Bocchi: " + e?.spawnId);
ok(!a.inv[0], "o tridente sai da mao (um setItem)");
ok(e.tiros.length === 1 && Math.abs(Math.hypot(e.tiros[0].x, e.tiros[0].y, e.tiros[0].z) - 2.5) < 1e-9 && e.tiros[0].z > 0, "atira na direcao do olhar a 2,5");
ok(typeof e.getDynamicProperty("vulpus:tridente_item") === "string" && e.getDynamicProperty("vulpus:tridente_dono") === a.id, "o item e o dono viajam na entidade");

// 3. acerto: volta depois de uns ticks, com 1 de durabilidade a menos, mesmo nome, lore e encantamentos
T.ev.projectileHitEntity({ projectile: e });
avancar(5);
ok(e.valida, "ainda nao voltou antes da espera");
avancar(10);
const volta = a.inv.find((x) => x);
ok(!e.valida && volta && volta.typeId === ID, "o tridente volta para o inventario e a entidade some");
ok(volta._dano === 11 && volta.nameTag === "Meu tridente" && volta.getLore()[0] === "linha" && volta.getComponent("enchantable").getEnchantments()[0].level === 3, "volta com dano+1, nome, lore e encantamento");
ok(T.sons.some((s) => s[1] === "item.trident.return"), "toca o som de retorno");

// 4. inventario cheio: cai aos pes
limpar();
a.inv.fill(undefined);
segurar(a, tridente(ID), 12);
a.encher();
const e2 = T.entidades[0];
T.ev.projectileHitBlock({ projectile: e2 });
avancar(13);
ok(T.itensNoChao.length === 1 && T.itensNoChao[0].it.typeId === ID, "sem espaco, o tridente cai aos pes da pessoa");

// 5. dono offline: cai onde a entidade estava
limpar();
const b = jogador("b");
segurar(b, tridente(ID), 12);
const e3 = T.entidades[0];
b.isValid = false;
T.ev.projectileHitEntity({ projectile: e3 });
avancar(13);
ok(T.itensNoChao.length === 1 && T.itensNoChao[0].pos === e3.location, "dono offline: cai onde a entidade parou");

// 6. quebra no arremesso
limpar();
const c = jogador("c");
segurar(c, tridente(ID, { dano: 249 }), 12);
const e4 = T.entidades[0];
T.ev.projectileHitBlock({ projectile: e4 });
avancar(13);
ok(!c.inv.some((x) => x) && T.itensNoChao.length === 0 && T.sons.some((s) => s[1] === "random.break"), "com 249 de dano o tridente quebra no arremesso (nada volta)");

// 7. criativo: nada gasto e nada devolvido
limpar();
const d = jogador("d", { criativo: true });
segurar(d, tridente(ID), 12);
const e5 = T.entidades[0];
ok(d.inv[0] && e5.getDynamicProperty("vulpus:tridente_item") === undefined, "criativo: o tridente continua na mao");
T.ev.projectileHitBlock({ projectile: e5 });
avancar(13);
ok(!e5.valida && T.itensNoChao.length === 0 && d.inv.filter((x) => x).length === 1, "criativo: a entidade some e nada e duplicado");

// 8. trocou de item no meio da carga
limpar();
const f = jogador("f");
f.inv[0] = tridente(ID);
T.ev.itemStartUse({ source: f, itemStack: f.inv[0] });
avancar(12);
const solta = f.inv[0];
f.inv[0] = tridente("minecraft:stick");
T.ev.itemReleaseUse({ source: f, itemStack: solta });
ok(T.entidades.length === 0 && f.inv[0].typeId === "minecraft:stick", "se a mao trocou de item, nao arremessa");

// 9. vigia: tempo demais no ar volta sozinho
limpar();
const g = jogador("g");
segurar(g, tridente(ID), 12);
const e6 = T.entidades[0];
avancar(20 * 8 + 30);
ok(!e6.valida && g.inv.some((x) => x && x.typeId === ID), "passou de 8 s no ar: o vigia devolve");

ok(T.erros.length === 0, "nenhum erro no log: " + T.erros.join("|"));
console.log(falhas ? "FALHAS: " + falhas : "TUDO OK");
process.exit(falhas ? 1 : 0);
