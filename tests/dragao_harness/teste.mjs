import { T, avancar, disparar, dimensao, jogador, ItemStack, dims } from "./stubs.mjs";
const SC = "../../addon/vulpus_bp/scripts/";
const ok = (c, m) => { console.log((c ? "OK   " : "FALHA"), m); if (!c) process.exitCode = 1; };
const fim = dimensao("minecraft:the_end"); const sobre = dimensao("minecraft:overworld"); const fdim = dimensao("minecraft:forja");
const imp = (p) => import(new URL(SC + p, import.meta.url).href);
const D = await imp("core/item_dono.js");
await imp("sistemas/dragao_matador.js"); await imp("sistemas/dragao_armadura.js"); await imp("sistemas/forja_dragao.js"); const pod = await imp("sistemas/dragao_poderes.js");
const msgs = (nome, tipo) => T.msgs.filter((m) => m[0] === nome && (!tipo || m[1] === tipo)).map((m) => m[2]).join(" | ");
const espera = () => new Promise((r) => setTimeout(r, 0));
const peca = (tipo, donoId) => { const it = new ItemStack(tipo, 1); if (donoId) D.prender(it, donoId); return it; };
const enc = (it, ...pares) => { for (const [id, n] of pares) it.enc.push({ type: { id: "minecraft:" + id }, level: n }); return it; };

// ===== A) quem matou o dragão
const a = jogador("Ana"), b = jogador("Beto"), c = jogador("Caio"), fora = jogador("Fora");
const hurt = (quem, dano) => disparar("entityHurt", { hurtEntity: { typeId: "minecraft:ender_dragon" }, damageSource: { damagingEntity: quem }, damage: dano });
hurt(a, 120); hurt(b, 60); hurt(c, 5); hurt(fora, 40); hurt({ name: "bicho" }, 100);
T.jogadores.splice(T.jogadores.indexOf(fora), 1); // Fora saiu do jogo durante a luta
disparar("entityDie", { deadEntity: { typeId: "minecraft:ender_dragon" } });
ok(a.hasTag(D.TAG_MATOU_DRAGAO) && b.hasTag(D.TAG_MATOU_DRAGAO), "quem causou dano relevante ganha a tag de matador");
ok(!c.hasTag(D.TAG_MATOU_DRAGAO), "quem só deu 5 de dano não conta");
ok(T.conquistas.some((x) => x[0] === "Ana" && x[1] === "matou_dragao"), "o título 'Matador de Dragões' é dado (vai ao Discord)");
ok(JSON.parse(T.mundo["vulpus:dragao:pendentes"] ?? "[]").some((x) => x.id === "id_Fora"), "quem estava fora fica como pendente");
T.jogadores.push(fora); disparar("playerSpawn", { player: fora, initialSpawn: true }); avancar(105);
ok(fora.hasTag(D.TAG_MATOU_DRAGAO) && !T.mundo["vulpus:dragao:pendentes"], "ao voltar, o pendente recebe a tag e some da lista");
hurt(c, 300); disparar("entityDie", { deadEntity: { typeId: "minecraft:zombie" } });
ok(!c.hasTag(D.TAG_MATOU_DRAGAO), "a morte de outro bicho não conta");
T.comandos.dragao.fn(a, ["conceder", "Caio"]); ok(c.hasTag(D.TAG_MATOU_DRAGAO), "a equipe concede à mão");
T.comandos.dragao.fn(a, ["tirar", "Caio"]); ok(!c.hasTag(D.TAG_MATOU_DRAGAO), "a equipe tira a tag");

// ===== B) a peça é de quem a forjou
const helm = (donoId) => peca("vulpus:dragao_helmet", "x"); // só para o tipo
const alheia = peca("vulpus:dragao_helmet", "id_Ana"); b.equip.head = alheia.clone();
avancar(12);
ok(!b.equip.head && b.inv.slots.some((i) => i?.typeId === "vulpus:dragao_helmet" && D.donoDe(i) === "id_Ana"), "peça vestida por quem não é o dono volta para o inventário");
ok(msgs("Beto", "msg").includes("pertence a outra pessoa"), "e a pessoa é avisada");
const semDono = new ItemStack("vulpus:dragao_boots", 1); c.inv.setItem(3, semDono); avancar(45);
ok(D.donoDe(c.inv.getItem(3)) === "id_Caio" && c.inv.getItem(3).lockMode === "inventory" && c.inv.getItem(3).keepOnDeath, "peça sem dono (entregue pela equipe) fica presa a quem a segura");
const destrav = peca("vulpus:dragao_leggings", "id_Caio"); destrav.lockMode = "none"; destrav.keepOnDeath = false; c.inv.setItem(4, destrav); avancar(45);
ok(c.inv.getItem(4).lockMode === "inventory" && c.inv.getItem(4).keepOnDeath, "peça sem a trava recebe a trava de volta");
const esc = new ItemStack("vulpus:escama_dragao", 5); c.inv.setItem(5, esc); avancar(45);
ok(c.inv.getItem(5).lockMode === "inventory" && c.inv.getItem(5).keepOnDeath, "escama do dragão é sempre travada e não se perde na morte");
const cheio = jogador("Cheio"); for (let i = 0; i < 36; i++) cheio.inv.setItem(i, new ItemStack("minecraft:stone", 1)); cheio.equip.chest = peca("vulpus:dragao_chestplate", "id_Ana"); avancar(12);
ok(!cheio.equip.chest && T.drops.some((d) => d[0] === "vulpus:dragao_chestplate"), "sem espaço no inventário a peça alheia cai no chão");

// ===== C) Forja do Dragão
const pos = { x: 10, y: 64, z: 10 }; fdim.blocos.set("10,64,10", { typeId: "vulpus:forja_dragao" });
const naForja = (p) => { p.dimension = fdim; p.location = { x: 10.5, y: 64.5, z: 10.5 }; };
const abrir = async (p) => { avancar(12); disparar("interact", { block: { typeId: "vulpus:forja_dragao", dimension: { id: "minecraft:forja" }, ...pos }, isFirstEvent: true, player: p, cancel: false }); avancar(1); await espera(); return T.listas.at(-1); };
const clicar = async (lista, p, filtro) => { const b = lista.botoes.find((x) => x.txt.includes(filtro)); if (!b) return false; await b.acao(p); await espera(); return true; };
const mochila = (p, itens) => { for (let i = 0; i < 36; i++) p.inv.setItem(i, undefined); itens.forEach((it, i) => p.inv.setItem(i, it)); };
const totalEscamas = (p) => p.inv.slots.reduce((n, i) => n + (i?.typeId === "vulpus:escama_dragao" ? i.amount : 0), 0);

naForja(a); const peito = enc(new ItemStack("minecraft:netherite_chestplate", 1), ["protection", 4], ["unbreaking", 3]); peito.nameTag = "Meu peitoral"; peito.dano = 100; peito.setDynamicProperty("minha:marca", "ok");
mochila(a, [peito, new ItemStack("vulpus:escama_dragao", 2), new ItemStack("vulpus:escama_dragao", 2), new ItemStack("vulpus:escama_dragao", 3)]);
let lista = await abrir(a);
ok(lista && lista.botoes.some((x) => x.txt.includes("Peitoral de Netherite → Peitoral do Dragão")), "com a tag e a peça, a forja oferece forjar");
ok(await clicar(lista, a, "Peitoral de Netherite"), "escolher e confirmar");
let n = a.inv.getItem(0);
ok(n.typeId === "vulpus:dragao_chestplate" && JSON.stringify(n.enc.map((e) => [e.type.id, e.level])) === JSON.stringify([["minecraft:protection", 4], ["minecraft:unbreaking", 3]]), "a peça nova mantém os encantamentos");
ok(n.nameTag === "Meu peitoral" && n.dano === 100 && n.getDynamicProperty("minha:marca") === "ok", "mantém nome, desgaste e propriedades");
ok(D.donoDe(n) === "id_Ana" && n.lockMode === "inventory" && n.keepOnDeath, "fica presa a quem forjou (dono, trava e não perde na morte)");
ok(n.getLore().join(" ").includes("Armadura do Dragão"), "ganha a lore do Dragão quando não tinha outra");
ok(totalEscamas(a) === 2, "gastou exatamente 5 escamas, de várias pilhas (sobrou " + totalEscamas(a) + ")");
ok(msgs("Ana", "ok").includes("forjada"), "avisa que forjou");

// sem escamas suficientes: nada muda
naForja(b); b.addTag?.(D.TAG_MATOU_DRAGAO);
const botas = enc(new ItemStack("minecraft:netherite_boots", 1), ["feather_falling", 4]); mochila(b, [botas, new ItemStack("vulpus:escama_dragao", 1)]);
lista = await abrir(b); await clicar(lista, b, "Botas de Netherite");
ok(b.inv.getItem(0).typeId === "minecraft:netherite_boots" && totalEscamas(b) === 1 && msgs("Beto", "erro").includes("Faltam escamas"), "sem escamas suficientes nada é gasto nem trocado");

// sem a tag de matador: a forja não oferece
const eva = jogador("Eva"); naForja(eva); mochila(eva, [new ItemStack("minecraft:netherite_helmet", 1), new ItemStack("vulpus:escama_dragao", 20)]);
lista = await abrir(eva);
ok(msgs("Eva", "msg").includes("só obedece a quem matou"), "quem não matou o dragão não forja");

// desfazer: volta para Netherite comum, sem a lore do Dragão, mantendo encantamentos
naForja(a); mochila(a, [a.inv.getItem(0) ?? n]); a.inv.setItem(0, n);
lista = await abrir(a); await clicar(lista, a, "Desfazer");
n = a.inv.getItem(0);
ok(n.typeId === "minecraft:netherite_chestplate" && D.donoDe(n) === undefined && n.lockMode === "none" && !n.keepOnDeath, "desfazer devolve Netherite comum, sem dono nem trava");
ok(n.enc.length === 2 && n.nameTag === "Meu peitoral" && n.dano === 100 && n.getLore().length === 0, "desfazer mantém encantamentos, nome e desgaste e limpa a lore do Dragão");
// peça de outro dono parada no inventário também pode ser desfeita
const dela = enc(new ItemStack("vulpus:dragao_leggings", 1), ["protection", 3]); D.prender(dela, "id_Ana"); naForja(c); mochila(c, [dela]);
lista = await abrir(c); ok(await clicar(lista, c, "Desfazer"), "quem carrega peça de outro dono pode desfazê-la");
ok(c.inv.getItem(0).typeId === "minecraft:netherite_leggings" && c.inv.getItem(0).enc.length === 1, "e fica com Netherite comum encantada");

// segurança da troca
naForja(a); const p1 = enc(new ItemStack("minecraft:netherite_helmet", 1), ["respiration", 3]); mochila(a, [p1, new ItemStack("vulpus:escama_dragao", 10)]);
const velha = await abrir(a); await abrir(a); // abrir de novo invalida a anterior
T.msgs.length = 0; await clicar(velha, a, "Capacete"); ok(a.inv.getItem(0).typeId === "minecraft:netherite_helmet" && msgs("Ana", "msg").includes("não vale"), "tela antiga não vale");
lista = await abrir(a); const mudado = a.inv.getItem(0); mudado.dano = 7; a.inv.setItem(0, mudado);
T.msgs.length = 0; await clicar(lista, a, "Capacete"); ok(a.inv.getItem(0).typeId === "minecraft:netherite_helmet" && msgs("Ana", "erro").includes("mudou"), "se o item mudou depois da escolha, nada é gasto");
a.inv.setItem(0, p1.clone());
lista = await abrir(a); a.location = { x: 80, y: 64, z: 80 }; T.msgs.length = 0; await clicar(lista, a, "Capacete");
ok(a.inv.getItem(0).typeId === "minecraft:netherite_helmet" && totalEscamas(a) === 10 && msgs("Ana", "erro").includes("afastou"), "longe da forja nada é gasto");
naForja(a); lista = await abrir(a); T.falhaSetItem = (slot, it) => it.typeId === "vulpus:dragao_helmet"; T.msgs.length = 0; await clicar(lista, a, "Capacete"); T.falhaSetItem = null;
ok(a.inv.getItem(0).typeId === "minecraft:netherite_helmet" && totalEscamas(a) === 10 && msgs("Ana", "erro").includes("original foi devolvido"), "falha ao gravar devolve o original e as escamas");
T.confirma = false; naForja(a); lista = await abrir(a); await clicar(lista, a, "Capacete"); T.confirma = true;
ok(a.inv.getItem(0).typeId === "minecraft:netherite_helmet" && totalEscamas(a) === 10, "cancelar na confirmação não gasta nada");

// a forja só a equipe quebra
const quebra = { block: { typeId: "vulpus:forja_dragao" }, player: b, cancel: false }; disparar("quebrar", quebra); ok(quebra.cancel === true, "jogador comum não quebra a forja");
const quebraStaff = { block: { typeId: "vulpus:forja_dragao" }, player: { ...b, staff: true }, cancel: false }; disparar("quebrar", quebraStaff); ok(quebraStaff.cancel === false, "a equipe quebra");

// ===== D) poderes
const set = (p, donoId = p.id) => { for (const [slot, tipo] of [["head", "helmet"], ["chest", "chestplate"], ["legs", "leggings"], ["feet", "boots"]]) p.equip[slot] = peca(`vulpus:dragao_${tipo}`, donoId); };
const gui = jogador("Gui", { dim: "minecraft:the_end", y: 30 }); set(gui); T.jogadores.splice(0, T.jogadores.length - 1); // só o Gui, para isolar
avancar(20);
ok(pod.conjuntoCompleto(gui), "conjunto completo e do próprio dono é reconhecido");
const parcial = jogador("Parcial", { dim: "minecraft:the_end", y: -40 }); set(parcial); parcial.equip.feet = undefined; ok(!pod.conjuntoCompleto(parcial), "faltando uma peça não conta");
const alheio = jogador("Alheio"); set(alheio, "id_Outro"); ok(!pod.conjuntoCompleto(alheio), "peças de outro dono não contam");
T.jogadores.splice(0, T.jogadores.length); T.jogadores.push(gui);
// queda do dragão
gui.dimension = sobre; gui.location.y = 100; gui.vel = { x: 0, y: -0.7, z: 0 }; gui.efeitos.clear(); avancar(8);
ok(gui.efeitos.has("slow_falling"), "Queda do Dragão: caindo rápido ganha queda lenta (sem dano de queda)");
gui.estado.chao = true; gui.efeitos.clear(); avancar(8); ok(!gui.efeitos.has("slow_falling"), "no chão não faz nada");
gui.estado.chao = false; gui.dimension = sobre; gui.location.y = -40; gui.vel.y = -0.7; gui.efeitos.clear(); T.msgs.length = 0; avancar(8);
ok(!msgs("Gui", "barra").includes("segurou"), "fora do End não há Rede do Vazio");
// Rede do Vazio no End
gui.dimension = fim; gui.location = { x: 0, y: -30, z: 0 }; gui.vel = { x: 0, y: -0.6, z: 0 }; gui.efeitos.clear(); T.msgs.length = 0; avancar(8);
ok(!msgs("Gui", "barra").includes("segurou"), "ainda alto (acima da linha de gatilho): não segura");
const danoAntes = gui.equip.chest.dano; gui.location.y = -41; avancar(8);
ok(msgs("Gui", "barra").includes("segurou") && gui.equip.chest.dano === danoAntes + Math.ceil(592 * 0.1), "ao chegar perto do vazio a armadura segura e gasta 10% do peitoral");
ok(gui.efeitos.has("slow_falling"), "queda lenta enquanto segura");
gui.location.y = -59; gui.efeitos.delete("levitation"); avancar(8); ok(gui.efeitos.get("levitation")?.amplifier === 2, "muito perto do vazio: sobe com força");
gui.location.y = -52; gui.efeitos.delete("levitation"); avancar(8); ok(gui.efeitos.get("levitation")?.amplifier === 0, "abaixo da faixa: sobe devagar até a altura de flutuar");
gui.location.y = -47; gui.efeitos.set("levitation", { d: 10 }); avancar(8); ok(!gui.efeitos.has("levitation"), "acima da faixa: para de subir e desce devagar (balanço)");
gui.location.y = -49; gui.estado.pulando = true; gui.efeitos.delete("levitation"); avancar(8); ok(gui.efeitos.get("levitation")?.amplifier === 1, "segurar pular sobe devagar");
gui.estado.pulando = false; gui.estado.agachado = true; gui.efeitos.set("levitation", { d: 10 }); avancar(8); ok(!gui.efeitos.has("levitation"), "agachar para de subir (segura a altura)");
gui.estado.agachado = false; avancar(20 * 26); gui.location.y = -49; gui.efeitos.delete("levitation"); avancar(8);
ok(gui.efeitos.get("levitation")?.amplifier === 0, "depois de ~25 s sobe sozinha");
gui.location.y = -1; avancar(8);
const barras = msgs("Gui", "barra").split("segurou").length - 1;
gui.location.y = -41; gui.vel.y = -0.6; avancar(8);
ok(msgs("Gui", "barra").split("segurou").length - 1 === barras, "no fundo do mundo a Rede termina e a recarga impede usar de novo na hora");
avancar(20 * 31); gui.location.y = -41; gui.vel.y = -0.6; avancar(8);
ok(msgs("Gui", "barra").split("segurou").length - 1 === barras + 1, "passada a recarga, segura de novo");
// condições que desligam
T.dragoes = 1; const gui2 = jogador("Gui2", { dim: "minecraft:the_end", y: -41 }); set(gui2); gui2.vel = { x: 0, y: -0.6, z: 0 }; T.msgs.length = 0; avancar(8);
ok(!msgs("Gui2", "barra").includes("segurou") && msgs("Gui2", "barra").includes("dragão vive"), "com o Ender Dragon vivo a armadura não segura");
T.dragoes = 0; gui2.noMinigame = true; T.msgs.length = 0; avancar(8); ok(!msgs("Gui2", "barra").includes("segurou"), "em minijogo não vale");
gui2.noMinigame = false; gui2.noDuelo = true; avancar(8); ok(!msgs("Gui2", "barra").includes("segurou"), "em duelo não vale");
const inesperados = T.erros.filter((e) => !e.includes("falha simulada")); ok(inesperados.length === 0, "nenhum erro inesperado registrado (a falha simulada de gravação é registrada de propósito)" + (inesperados.length ? ": " + inesperados.slice(0, 3).join(" | ") : ""));
