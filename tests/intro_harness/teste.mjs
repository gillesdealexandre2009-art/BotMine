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
noIntro(dono, 9.5); cmd(dono, "ponto2", 3); ok(!!T.mundo["vulpus:intro:ponto2"] && ult("Dono", "msg").includes("Ponto 2"), "ponto 2 marcado");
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
avancar(40); ok(tocou("Novo", ID("boas_vindas")) === 1, "a Kiza fala a chegada (áudio) depois do respiro");
ok(T.msgs.some((m) => m[0] === "Novo" && m[2]?.includes("Eu sou a Kiza")), "a legenda da fala vai para o chat");
avancar(400); ok(tocou("Novo", ID("boas_vindas")) === 1, "a fala de chegada não repete");

// ponto 1: a casa
noIntro(novo, 6.5); avancar(12); ok(tocou("Novo", ID("vulpus")) === 1, "ponto 1: fala 'Essa aqui é a Vulpus'");
noIntro(novo, 0.5); avancar(12); noIntro(novo, 6.5); avancar(12); ok(tocou("Novo", ID("vulpus")) === 1, "ponto 1: sair e voltar não repete");
// ponto 2: regras e depois procurado, em sequência
noIntro(novo, 9.5); avancar(12);
ok(tocou("Novo", ID("regras")) === 1 && tocou("Novo", ID("procurado")) === 0, "ponto 2: toca primeiro as regras");
avancar(150); ok(tocou("Novo", ID("procurado")) === 0, "ponto 2: o procurado espera o áudio das regras acabar");
avancar(60); ok(tocou("Novo", ID("procurado")) === 1, "ponto 2: depois toca o procurado");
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
avancar(70); ok(tocou("Dono", ID("boas_vindas")) === 1, "teste: o dono ouve a fala de chegada");
noIntro(dono, 6.5); avancar(12); ok(tocou("Dono", ID("vulpus")) === 1, "teste: o dono ouve o ponto 1");
noIntro(dono, 12.5); avancar(12); ok(tocou("Dono", ID("vincular")) === 1, "teste: o dono ouve a fala do vínculo");
avancar(300);
ok(ult("Dono", "msg").includes("levado ao spawn") && !dono.hasTag("vulpus:intro_feita") && dono.dimension.id === "vulpus:intro", "teste do dono mostra o fim sem gravar nem tirar da dimensão");
ok(T.aneis > 0, "as zonas aparecem como rodas de chamas para o dono");
// o servidor caiu com a pessoa em aventura fora da introdução: ao entrar, o modo volta
const preso = jogador("Preso"); preso.addTag("vulpus:intro_aventura"); preso.modo = "adventure";
T.spawnIntro({ player: preso }); avancar(25);
ok(preso.modo === "survival" && !preso.hasTag("vulpus:intro_aventura"), "tag de aventura sobrando fora da introdução: o modo de jogo é devolvido ao entrar");
ok(T.erros.length === 0, "nenhum erro registrado" + (T.erros.length ? ": " + T.erros.slice(0, 2).join(" | ") : ""));
