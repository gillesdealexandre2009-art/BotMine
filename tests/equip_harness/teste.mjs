import { T, avancar, jogador, peca } from "./stubs.mjs";
const mod = await import(new URL("../../addon/vulpus_bp/scripts/sistemas/equip_exclusivo.js", import.meta.url).href);
const { LORE_COLECAO } = await import(new URL("../../addon/vulpus_bp/scripts/textos/forja_kitsune.js", import.meta.url).href);
const ok = (c, m) => { console.log((c ? "OK   " : "FALHA"), m); if (!c) process.exitCode = 1; };
const KIT = "vulpus:kitsune_", CAU = "vulpus:caudas_", CRI = "vulpus:cristal_", MIK = "vulpus:mikudayo_", BOC = "vulpus:bocchi_", CAV = "vulpus:cavaleiro_";
const enc = (it) => JSON.stringify(it._enc.map((e) => [e.type.id, e.level]).sort());

// 1) sem selo: peça Kitsune vira Netherite no mesmo slot, só depois da graça (1 s), com tudo preservado
const ana = jogador("Ana");
ana.inv[3] = peca(KIT + "helmet", { dano: 100, nome: "Meu capacete", lore: [...LORE_COLECAO], encantos: [["minecraft:protection", 4], ["minecraft:unbreaking", 3]] });
avancar(20);
ok(ana.inv[3].typeId === KIT + "helmet", "1ª observação: ainda não converte (graça de 1 s)");
avancar(40);
const h = ana.inv[3];
ok(h.typeId === "minecraft:netherite_helmet", "sem selo: a coleção Kitsune volta a ser Netherite");
ok(h._dano === 100 && enc(h) === enc(peca("x", { encantos: [["minecraft:protection", 4], ["minecraft:unbreaking", 3]] })), "durabilidade e encantamentos preservados");
ok(h.nameTag === "Meu capacete" && h.getLore().length === 0, "nome mantido e a lore da coleção (da Forja) some");
ok(T.msgs.some((m) => m[0] === "Ana" && /Kitsune/.test(m[2])) && T.sons.length > 0, "a pessoa é avisada");
ok(T.avisos.some((a) => a.includes("Ana") && a.includes("kitsune_helmet")), "fica no log do servidor (auditoria)");

// 2) com selo: nada muda; Netherite comum nunca é mexida
const bia = jogador("Bia", { tags: ["vulpus:kitsune"] });
bia.inv[0] = peca(KIT + "sword", { dano: 5 }); bia.inv[1] = peca(CAU + "boots"); bia.inv[2] = peca("minecraft:netherite_sword");
avancar(100);
ok(bia.inv[0].typeId === KIT + "sword" && bia.inv[1].typeId === CAU + "boots", "com selo Kitsune: Kitsune e Nove Caudas ficam");
ok(bia.inv[2].typeId === "minecraft:netherite_sword", "Netherite comum nunca é mexida");

// 3) Booster vestido sem a tag; com a tag fica
const caio = jogador("Caio");
caio.eq.Chest = peca(CRI + "chestplate", { dano: 40, encantos: [["minecraft:protection", 4]] });
caio.eq.Offhand = peca(BOC + "spear");
const dani = jogador("Dani", { tags: ["vulpus:booster"] });
dani.eq.Chest = peca(MIK + "chestplate"); dani.inv[9] = peca(CAV + "pickaxe");
avancar(100);
ok(caio.eq.Chest.typeId === "minecraft:netherite_chestplate" && caio.eq.Chest._dano === 40, "armadura de Booster VESTIDA sem a tag vira Netherite (dano mantido)");
ok(caio.eq.Offhand.typeId === "minecraft:netherite_spear", "item de Booster na mão esquerda também");
ok(dani.eq.Chest.typeId === MIK + "chestplate" && dani.inv[9].typeId === CAV + "pickaxe", "com a tag Booster: ficam");

// 4) as famílias não se misturam: selo Kitsune não vale para Booster, e Booster não vale para Kitsune
const edu = jogador("Edu", { tags: ["vulpus:kitsune"] }); edu.inv[0] = peca(MIK + "helmet"); edu.inv[1] = peca(KIT + "helmet");
const fe = jogador("Fe", { tags: ["vulpus:booster"] }); fe.inv[0] = peca(MIK + "helmet"); fe.inv[1] = peca(KIT + "helmet"); fe.inv[2] = peca(CAU + "helmet");
avancar(100);
ok(edu.inv[0].typeId === "minecraft:netherite_helmet" && edu.inv[1].typeId === KIT + "helmet", "Kitsune sem Booster perde a de Booster e mantém a Kitsune");
ok(fe.inv[0].typeId === MIK + "helmet" && fe.inv[1].typeId === "minecraft:netherite_helmet" && fe.inv[2].typeId === "minecraft:netherite_helmet", "Booster sem selo perde Kitsune e Nove Caudas e mantém a de Booster");

// 5) o Dono não é mexido
const dono = jogador("Dono", { dono: true }); dono.inv[0] = peca(KIT + "axe"); dono.inv[1] = peca(CRI + "hoe");
avancar(100);
ok(dono.inv[0].typeId === KIT + "axe" && dono.inv[1].typeId === CRI + "hoe", "o Dono fica com tudo");

// 6) graça: tirar a peça ou ganhar o selo antes de 1 s cancela; o selo que vence depois faz converter
const gus = jogador("Gus"); gus.inv[0] = peca(KIT + "pickaxe");
avancar(20); gus.inv[0] = undefined; avancar(20); gus.inv[0] = peca(KIT + "pickaxe");
avancar(20);
ok(gus.inv[0].typeId === KIT + "pickaxe", "peça tirada e posta de volta reinicia a contagem (não converte de imediato)");
const ivo = jogador("Ivo"); ivo.inv[0] = peca(KIT + "shovel");
avancar(20); ivo.addTag("vulpus:kitsune"); avancar(100);
ok(ivo.inv[0].typeId === KIT + "shovel", "ganhou o selo dentro da graça: nada é convertido");
ivo.removeTag("vulpus:kitsune"); avancar(100);
ok(ivo.inv[0].typeId === "minecraft:netherite_shovel", "selo que VENCEU com a peça já no inventário: volta a Netherite");

// 7) cópia que não dá para conferir: a peça NÃO é mexida, nada some, e o problema vai ao log
const lia = jogador("Lia"); lia.inv[0] = peca(KIT + "leggings", { encantos: [["minecraft:mending", 1]] });
T.falharEncanto = true; const antes = T.avisos.length; const msgsAntes = T.msgs.length;
avancar(100);
ok(lia.inv[0].typeId === KIT + "leggings", "se não dá para copiar com segurança, a peça fica como está (nunca some)");
ok(T.avisos.slice(antes).some((a) => a.includes("não consegui converter") && a.includes("Lia")) && T.msgs.length === msgsAntes, "o problema vai para o log e a pessoa não recebe aviso falso");
T.falharEncanto = false; T.erros.length = 0;
avancar(100);
ok(lia.inv[0].typeId === KIT + "leggings", "depois de uma falha, espera um pouco antes de tentar de novo (não gasta CPU a cada segundo)");
avancar(700);
ok(lia.inv[0].typeId === "minecraft:netherite_leggings", "passada a falha e a espera, converte");

// 8) lore escrita pela pessoa fica; quantidade é mantida
const mia = jogador("Mia"); mia.inv[5] = peca(CRI + "boots", { lore: ["§eMeu texto"] });
avancar(100);
ok(mia.inv[5].typeId === "minecraft:netherite_boots" && JSON.stringify(mia.inv[5].getLore()) === JSON.stringify(["§eMeu texto"]), "lore própria da pessoa é mantida");

// 9) o evento de item entrando no inventário também confere (e respeita a graça)
const noa = jogador("Noa"); const it = peca(KIT + "hoe"); noa.inv[7] = it;
T.eventoInv({ player: noa, itemStack: it });
ok(noa.inv[7].typeId === KIT + "hoe", "o evento sozinho não converte antes da graça");
avancar(40);
ok(noa.inv[7].typeId === "minecraft:netherite_hoe", "e a varredura termina o serviço");

ok(T.erros.length === 0, "nenhum erro interno: " + T.erros.join(" | ").slice(0, 300));
