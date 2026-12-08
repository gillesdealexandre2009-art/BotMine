import { T, avancar, jogador, dims } from "./stubs.mjs";
const intro = await import(new URL("../../addon/vulpus_bp/scripts/sistemas/intro_dimensao.js", import.meta.url).href);
const ok = (c, m) => { console.log((c ? "OK   " : "FALHA"), m); if (!c) process.exitCode = 1; };
const cmd = (p, ...args) => T.comandos.intro.fn(p, args);
const ult = (nome, tipo) => [...T.msgs].reverse().find((m) => m[0] === nome && (!tipo || m[1] === tipo))?.[2] ?? "";
const tocou = (nome, id) => T.sonsTocados.filter((s) => s[0] === nome && s[1] === id).length;
const ID = (x) => "vulpus.intro.kiza_" + x;
const noIntro = (p, x, z = 0.5) => p.teleport({ x, y: 100, z }, { dimension: dims["vulpus:intro"] });
const dono = jogador("Dono", { dono: true });
const novo = jogador("Novo");

ok(intro.iniciarIntro(novo) === false, "desligado: iniciarIntro não leva ninguém (fluxo antigo segue)");
ok(!!T.comandos.intro.def.parametros.length, "comando /intro registrado com ações");
cmd(novo, "ligar"); ok(ult("Novo", "erro").includes("SO_DONO") && !T.mundo["vulpus:intro:ligada"], "quem não é dono não consegue ligar nem usar o comando");
cmd(dono, "ligar"); ok(ult("Dono", "erro").includes("Ainda não dá para ligar") && ult("Dono", "erro").includes("saída"), "ligar sem saída marcada recusa e diz o que falta");
cmd(dono, "saida"); ok(ult("Dono", "erro").includes("Entre na dimensão"), "marcar zona fora da dimensão recusa");
noIntro(dono, 6.5); cmd(dono, "ponto1", 3); ok(!!T.mundo["vulpus:intro:ponto1"] && ult("Dono", "msg").includes("Ponto 1"), "ponto 1 marcado");
noIntro(dono, 18.5); cmd(dono, "ponto2", 2); ok(!!T.mundo["vulpus:intro:ponto2"] && ult("Dono", "msg").includes("Ponto 2"), "ponto 2 marcado");
noIntro(dono, 12.5); cmd(dono, "saida", 20); ok(ult("Dono", "erro").includes("raio"), "raio inválido recusa");
cmd(dono, "saida", 1); ok(!!T.mundo["vulpus:intro:saida"] && ult("Dono", "msg").includes("Saída marcada"), "saída marcada");
cmd(dono, "status"); ok(ult("Dono", "msg").includes("Ponto 1") && ult("Dono", "msg").includes("Saída marcada"), "status lista pontos e saída");
cmd(dono, "ligar"); ok(T.mundo["vulpus:intro:ligada"] === "true" && ult("Dono", "msg").includes("LIGADA"), "ligar funciona com saída marcada");

// o vínculo NÃO trava quem está para fazer a introdução
const pend = T.adiadores[0];
ok(typeof pend === "function", "a introdução se registrou para adiar o vínculo");
const antes = jogador("Antes"); // acabou de entrar: ainda sem 'primeira' (a boas-vindas põe aos 40 ticks)
ok(pend(antes) === true, "recém-chegado (ainda não levado) tem o vínculo adiado");
const velho = jogador("Velho"); velho.primeira = 1;
ok(pend(velho) === false, "quem já jogou antes não tem o vínculo adiado");
ok(pend(dono) === false, "dono/staff nunca têm o vínculo adiado");

const passo = (p) => { p.location = { x: p.location.x + 1, y: p.location.y, z: p.location.z }; };

// jogador novo
ok(intro.iniciarIntro(dono) === false, "dono/staff nunca são levados pelo fluxo");
novo.primeira = Date.now();
ok(intro.iniciarIntro(novo) === true && novo.dimension.id === "vulpus:intro" && novo.location.y === 100, "jogador novo é levado à chegada da introdução");
ok(pend(novo) === true, "dentro da introdução o vínculo continua adiado");
ok(novo.modo === "adventure" && novo.hasTag("vulpus:intro_aventura"), "quem está na introdução fica em modo aventura (não quebra a construção)");
ok(dono.modo === "survival" && !dono.hasTag("vulpus:intro_aventura"), "dono e staff não mudam de modo de jogo");
ok(T.blqCmd[0](novo, "spawn")?.includes("Termine a introdução") && T.blqTp[0](novo)?.includes("Termine a introdução"), "comandos e teleportes do addon bloqueados dentro da introdução");
ok(T.blqCmd[0](dono, "intro") === undefined && T.blqTp[0](dono) === undefined, "dono e staff não são bloqueados");
cmd(novo, ""); ok(novo.dimension.id === "vulpus:intro", "jogador novo não consegue sair pelo /intro");

// fala de chegada: depois de ~2 s, uma vez só
avancar(30); ok(tocou("Novo", ID("boas_vindas")) === 0, "a fala de chegada não toca antes do respiro");
avancar(50); ok(tocou("Novo", ID("boas_vindas")) === 0, "a fala de chegada espera o primeiro passo (o jogo ainda pode estar carregando)");
passo(novo); avancar(100); ok(tocou("Novo", ID("boas_vindas")) === 1, "a Kiza fala a chegada (áudio) depois do primeiro passo");
ok(T.msgs.some((m) => m[0] === "Novo" && m[2]?.includes("Eu sou a Kiza")), "a legenda da fala vai para o chat");
avancar(400); ok(tocou("Novo", ID("boas_vindas")) === 1, "a fala de chegada não repete");

// ponto 1: a casa
noIntro(novo, 6.5); avancar(12); ok(tocou("Novo", ID("vulpus")) === 1, "ponto 1: fala 'Essa aqui é a Vulpus'");
noIntro(novo, 0.5); avancar(12); noIntro(novo, 6.5); avancar(12); ok(tocou("Novo", ID("vulpus")) === 1, "ponto 1: sair e voltar não repete");
// ponto 2: o procurado primeiro e as regras por último ("antes de você ir, dá uma lida nas regras"), com um respiro entre elas
noIntro(novo, 18.5); avancar(12);
ok(tocou("Novo", ID("procurado")) === 1 && tocou("Novo", ID("regras")) === 0, "ponto 2: toca primeiro o procurado");
avancar(150); ok(tocou("Novo", ID("regras")) === 0, "ponto 2: as regras esperam o áudio do procurado acabar");
avancar(40); ok(tocou("Novo", ID("regras")) === 0, "ponto 2: ...e o respiro entre as falas (mais de 1 s depois do áudio)");
avancar(40); ok(tocou("Novo", ID("regras")) === 1, "ponto 2: depois toca as regras");
// queda e longe
novo.location = { x: 0, y: 20, z: 0 }; avancar(12); ok(novo.location.y === 100, "quem cai no vazio volta para a chegada");
noIntro(novo, 0.5); avancar(30); ok(novo.dimension.id === "vulpus:intro", "longe da saída continua na introdução");

// saída: fala do vínculo e SÓ ENTÃO vai ao spawn
const liberou = []; intro.aoLiberarIntro((p) => liberou.push(p.name));
noIntro(novo, 12.5); avancar(12);
ok(tocou("Novo", ID("vincular")) === 1 && novo.dimension.id === "vulpus:intro", "saída: fala do vínculo toca e a pessoa NÃO sai na hora");
avancar(150); ok(novo.dimension.id === "vulpus:intro" && tocou("Novo", ID("vincular")) === 1, "saída: continua ouvindo (sem repetir) até a fala acabar");
avancar(140);
ok(novo.dimension.id === "minecraft:overworld" && novo.location.x === 100.5, "depois da fala é levado ao spawn");
ok(novo.hasTag("vulpus:intro_feita"), "fica marcado como tendo feito a introdução");
ok(novo.modo === "survival" && !novo.hasTag("vulpus:intro_aventura"), "ao sair, o modo de jogo volta ao normal");
avancar(14); ok(liberou.filter((n) => n === "Novo").length === 1, "o gancho da chegada completa roda 1 vez após liberar");
ok(pend(novo) === false, "depois da introdução o vínculo deixa de ser adiado (a tela do código vem agora)");
intro.falaProntinho(novo); avancar(70); ok(tocou("Novo", ID("prontinho")) === 1, "a fala 'Prontinho' toca para quem fez a introdução");
const outro = jogador("SemIntro"); intro.falaProntinho(outro); avancar(70); ok(tocou("SemIntro", ID("prontinho")) === 0, "quem não fez a introdução não ouve o 'Prontinho'");
// quem já fez e volta
novo.teleport({ x: 0.5, y: 100, z: 0.5 }, { dimension: dims["vulpus:intro"] }); avancar(12);
ok(novo.dimension.id === "minecraft:overworld", "quem já fez e voltou à dimensão é mandado ao spawn");
ok(liberou.filter((n) => n === "Novo").length === 1, "...sem disparar a chegada completa de novo");

// desligar com gente dentro que ainda não terminou
const n3 = jogador("Novo3"); n3.primeira = 1; intro.iniciarIntro(n3); cmd(dono, "desligar"); avancar(12);
ok(n3.dimension.id === "minecraft:overworld" && n3.modo === "survival", "desligar manda quem estava dentro ao spawn e devolve o modo de jogo");
avancar(14); ok(liberou.includes("Novo3"), "...e a chegada completa dele não se perde (gancho avisado)");
ok(intro.iniciarIntro(jogador("Novo4")) === false, "desligado de novo: ninguém é levado");

// teste do dono: toca as falas, não grava nem tira da dimensão
cmd(dono, "ligar"); noIntro(dono, 0.5);
cmd(dono, "testar"); ok(ult("Dono", "msg").includes("Teste"), "teste começa");
avancar(80); passo(dono); avancar(100); ok(tocou("Dono", ID("boas_vindas")) === 1, "teste: o dono ouve a fala de chegada");
noIntro(dono, 6.5); avancar(12); ok(tocou("Dono", ID("vulpus")) === 1, "teste: o dono ouve o ponto 1");
noIntro(dono, 12.5); avancar(12); ok(tocou("Dono", ID("vincular")) === 1, "teste: o dono ouve a fala do vínculo");
avancar(300);
ok(ult("Dono", "msg").includes("levado ao spawn") && !dono.hasTag("vulpus:intro_feita") && dono.dimension.id === "vulpus:intro", "teste do dono mostra o fim sem gravar nem tirar da dimensão");
ok(T.aneis > 0, "as zonas aparecem como rodas de chamas para o dono");

// ---------------------------------------------------------------- música de fundo: Maré -> chuva de arroz -> Sobre Nós 2 -> volta, volume constante
const MUS = (x) => "vulpus.intro.musica_" + x;
ok(tocou("Novo", MUS("mare")) === 1, "a música de fundo começa com a Maré quando o jogador chega");
const volumes = T.sonsTocados.filter((s) => s[0] === "Novo" && s[1].startsWith("vulpus.intro.musica_")).map((s) => s[2]?.volume);
ok(volumes.length > 0 && volumes.every((v) => v === 0.14), "a música toca sempre no mesmo volume (0,14: bem baixinha, por baixo das falas)");
ok(tocou("Dono", MUS("mare")) === 1, "no teste do dono a música também toca (e o dono construindo, sem teste, fica em silêncio)");
ok(T.sonsTocados.filter((s) => s[0] === "Dono" && s[1] === MUS("mare")).length === 1, "a música não é tocada de novo a cada ciclo do fluxo");

// ---------------------------------------------------------------- teste DEFINITIVO: o dono é tratado como jogador novo
const hooks = []; intro.aoTesteDefinitivo((p) => hooks.push(p.name));
const dono2 = jogador("Dono2", { dono: true }); dono2.modo = "creative";
const semSaida = T.mundo["vulpus:intro:saida"]; delete T.mundo["vulpus:intro:saida"];
cmd(dono2, "definitivo"); ok(ult("Dono2", "erro").includes("Marque a saída") && dono2.dimension.id === "minecraft:overworld", "teste definitivo recusa sem a saída marcada");
T.mundo["vulpus:intro:saida"] = semSaida;
cmd(dono2, "definitivo");
ok(dono2.dimension.id === "vulpus:intro" && dono2.location.y === 100, "definitivo: o dono é levado à chegada (teletransporte de verdade)");
ok(dono2.modo === "adventure" && dono2.hasTag("vulpus:intro_aventura"), "definitivo: fica em modo aventura como um jogador novo");
ok(T.blqCmd[0](dono2, "spawn")?.includes("Termine a introdução") && T.blqTp[0](dono2)?.includes("Termine a introdução"), "definitivo: comandos e teleportes bloqueados (sem privilégio de dono)");
ok(T.blqCmd[0](dono2, "intro") === undefined, "definitivo: só o /vulpus:intro (parar) passa pelo bloqueio");
cmd(dono2, "definitivo"); ok(ult("Dono2", "erro").includes("já está num teste definitivo"), "não começa dois testes definitivos juntos");
avancar(80); passo(dono2); avancar(100); ok(tocou("Dono2", ID("boas_vindas")) === 1 && tocou("Dono2", MUS("mare")) === 1, "definitivo: ouve a chegada e a música de fundo, mesmo com a introdução ligada ou não");
noIntro(dono2, 6.5); avancar(12); noIntro(dono2, 18.5); avancar(12);
ok(tocou("Dono2", ID("procurado")) === 1, "definitivo: o ponto 2 também toca o procurado primeiro");
dono2.location = { x: 0, y: 20, z: 0 }; avancar(12); ok(dono2.location.y === 100 && dono2.dimension.id === "vulpus:intro", "definitivo: cair no vazio volta para a chegada (como jogador novo)");
noIntro(dono2, 12.5); avancar(12); ok(tocou("Dono2", ID("vincular")) === 1 && dono2.dimension.id === "vulpus:intro", "definitivo: fala do vínculo e só então sai");
avancar(300);
ok(dono2.dimension.id === "minecraft:overworld" && dono2.location.x === 100.5, "definitivo: no fim vai ao spawn (como na vida real)");
ok(dono2.modo === "creative" && !dono2.hasTag("vulpus:intro_aventura"), "definitivo: o modo de jogo de antes volta igual (criativo)");
ok(!dono2.hasTag("vulpus:intro_feita"), "definitivo: nada é gravado (a tag de quem fez a introdução não é posta)");
avancar(20); ok(hooks.includes("Dono2"), "definitivo: a chegada completa simulada é chamada");
avancar(120); ok(tocou("Dono2", ID("prontinho")) === 1, "definitivo: o 'Prontinho' toca no fim");
avancar(320); ok(ult("Dono2", "msg").includes("Teste definitivo completo"), "definitivo: avisa que o jogador novo veria a tela do código agora");
ok(T.cmds.some((c) => c[0] === "Dono2" && c[1].startsWith("stopsound @s vulpus.intro.musica_")), "definitivo: a música é cortada ao sair");
avancar(5000); ok(T.sonsTocados.filter((s) => s[0] === "Dono2" && s[1].startsWith("vulpus.intro.musica_")).length === 1, "depois de sair a música não volta (o loop parou)");
// parar no meio
cmd(dono2, "definitivo"); avancar(15); cmd(dono2, "parar");
ok(dono2.dimension.id === "minecraft:overworld" && dono2.modo === "creative" && ult("Dono2", "msg").includes("encerrado"), "definitivo: /vulpus:intro parar volta ao spawn e ao modo de antes");
cmd(dono2, "parar"); ok(ult("Dono2", "erro").includes("não está num teste definitivo"), "parar fora do teste avisa");

// ---------------------------------------------------------------- neblina: curta para quem faz a introdução, longa para o dono construindo
const fogs = (nome) => T.cmds.filter((c) => c[0] === nome && c[1].startsWith("fog @s push")).map((c) => c[1].split(" ")[3]);
avancar(25);
ok(fogs("Novo").includes("vulpus:nevoa_intro_jogo") && !fogs("Novo").includes("vulpus:nevoa_intro"), "jogador novo: neblina CURTA (não vê além das paredes)");
const obra = jogador("Obra", { dono: true }); obra.teleport({ x: 0.5, y: 100, z: 0.5 }, { dimension: dims["vulpus:intro"] }); avancar(45);
ok(fogs("Obra").join() === "vulpus:nevoa_intro", "dono construindo: neblina longa (a de antes), para enxergar a obra");
cmd(obra, "testar"); avancar(45);
ok(fogs("Obra").join() === "vulpus:nevoa_intro,vulpus:nevoa_intro_jogo", "dono no teste: troca para a neblina curta (vê o que o jogador vê)");
ok(T.cmds.filter((c) => c[0] === "Obra" && c[1].startsWith("fog @s remove")).length >= 2, "a neblina antiga sai antes de entrar a nova (não acumula)");
const antesDoFim = fogs("Obra").length; avancar(100); ok(fogs("Obra").length === antesDoFim, "a neblina não é reenviada a cada ciclo");

// ---------------------------------------------------------------- o loop das três músicas
const lp = jogador("Loop"); lp.primeira = Date.now(); intro.iniciarIntro(lp); avancar(15); passo(lp); avancar(15);
const faixas = () => T.sonsTocados.filter((s) => s[0] === "Loop" && s[1].startsWith("vulpus.intro.musica_")).map((s) => s[1].replace("vulpus.intro.musica_", ""));
ok(faixas().join() === "mare", "loop: começa pela Maré");
avancar(Math.round((230.77 + 1.5) * 20)); ok(faixas().join() === "mare,chuva_arroz", "loop: acabou a Maré, toca a da chuva de arroz");
avancar(Math.round((251.01 + 1.5) * 20)); ok(faixas().join() === "mare,chuva_arroz,sobre_nos", "loop: acabou a segunda, toca a Sobre Nós 2");
avancar(Math.round((481.72 + 1.5) * 20)); ok(faixas().join() === "mare,chuva_arroz,sobre_nos,mare", "loop: acabou a terceira, volta para a Maré");
lp.location = { x: 0, y: 70, z: 0 }; lp.dimension = dims["minecraft:overworld"]; avancar(15);
avancar(Math.round((230.77 + 1.5) * 20)); ok(faixas().length === 4, "loop: quem saiu da dimensão não ouve mais nada");

// o servidor caiu com a pessoa em aventura fora da introdução: ao entrar, o modo volta
const preso = jogador("Preso"); preso.addTag("vulpus:intro_aventura"); preso.modo = "adventure";
T.spawnIntro({ player: preso }); avancar(25);
ok(preso.modo === "survival" && !preso.hasTag("vulpus:intro_aventura"), "tag de aventura sobrando fora da introdução: o modo de jogo é devolvido ao entrar");
ok(T.erros.length === 0, "nenhum erro registrado" + (T.erros.length ? ": " + T.erros.slice(0, 2).join(" | ") : ""));
