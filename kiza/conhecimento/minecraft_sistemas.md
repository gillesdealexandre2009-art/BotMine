<!-- fontes: config.js (PADROES), sistemas/habilidades_regras.js, habilidades.js, talentos_regras.js, site_api/talentos.py, duelos.js, duelos_elo.js, duelos_mapas.js, masm_*.js, textos/masm.js, hunter.js, arcade.js, mg_motor.js, textos/mg.js, spleef.js, torre.js, tiro.js, roleta.js, copos.js, moeda.js, corrida.js, forca.js, pesca.js, cacada.js, eras_calendario.js, eras_catalogo.js, fornalha_nether.js, end_misterio.js, aventura.js, vinculo.js -->
# Sistemas do servidor Minecraft VULPUS

Valores = padrão do código; a staff pode ajustar muitos em Staff > Configurações. Tudo no menu do jogo (item de menu) > Atividades.

## Vínculo com o Discord
- Sem conta ligada o jogador fica com tela preta, parado, com um código. No Discord: /minecraft vincular <código>. Depois, Caudas e XP são os mesmos no jogo e no Discord (soma das duas contas; o Discord é a verdade). Vínculo fica gravado: entra mesmo com o bot fora do ar. Desvincular exige ligar de novo para jogar. Pings do Discord rendem Caudas e XP na diária.

## Habilidades (5)
Mineração, Lenhador, Fazendeiro, Combate, PvP. Nível 0 a 10. Pontos acumulados para cada nível: 60, 180, 400, 700, 1100, 1600, 2300, 3200, 4300, 5600 (nv1 a nv10).
- Mineração: quebrar minério. Pontos: carvão 1, cobre 1, ferro 2, ouro 3, ouro do Nether 1, redstone 2, lápis 3, diamante 8, esmeralda 10, quartzo 1, detrito antigo 15. Teto 90 pts/min.
- Lenhador: cada tronco 1 ponto (teto 60/min). Fazendeiro: planta madura (trigo, cenoura, batata, beterraba, fungo do Nether, frutinha doce), melancia, abóbora = 1 ponto (teto 60/min).
- Combate: vencer monstros: padrão 1; creeper 2, enderman 3, blaze 3, bruxa 3, esqueleto wither 4, ravager 6, evoker 6, vindicador 3, saqueador 2, piglin brutamontes 5, guardião 3, guardião ancião 25, warden 40, wither 60, dragão 80, breeze 4, phantom 2, ghast 4, shulker 3, hoglin 2, zoglin 3. Teto 45/min. Morrer para monstro: -3 pontos de Combate.
- PvP: vencer jogador no mundo: 5 pontos (a mesma dupla vale no máximo 3 vezes por hora). Teto 30/min. Morrer em PvP: -5. PvP não dá vantagem de combate, só títulos: nv2 Brigão, nv4 Duelista, nv6 Gladiador, nv8 Campeão, nv10 Lenda da Toca.
- Anti-farm: bloco colocado pelo próprio jogador não rende; teto por minuto (fazenda automática não conta). Duelo/evento não conta.
- Combate dá orbes de XP extras por monstro: nv2 +1, nv5 +2, nv8 +3.
- VeinMiner (agachado + picareta quebra o veio todo), Tree Capitator (agachado + machado derruba a árvore) e Colheita em área (agachado + enxada colhe e replanta) só se LIBERAM no site (talentos). O nível da habilidade aumenta o tamanho: veio 6/12/20/32/48 (nv2/4/6/8/10); árvore 24/48/96 troncos (nv2/5/8); colheita 3x3 e 5x5 a partir do nv6. Casa de tronco nunca cai (só árvore natural). Ferramenta gasta durabilidade. Dá para desligar no menu.
- Perfil mostra níveis. Subir de nível avisa na tela e no chat.

## Talentos (Árvore de Talentos no site)
- Site: site-production-f47b.up.railway.app/habilidades (login com Discord, conta vinculada). O jogo recebe sozinho em até 1 minuto (menu Habilidades > Meus talentos).
- Pontos: 1 por nível de cada habilidade (5 habilidades) +1 extra ao chegar no nv10 de cada: máximo 55. Conta o maior nível já alcançado (morrer não tira talento). Confirmar só adiciona; para trocar tudo, "Redistribuir": grátis, uma vez a cada 7 dias. Nenhum talento dá vantagem em PvP. A árvore inteira custa mais que 55: é preciso escolher.
- Custo por nível do talento entre parênteses; requisito depois de "req".
- Mineração: VeinMiner (2); Olho de Garimpeiro +10/20/30% pontos (1,2,3); Veio Profundo +4/8/12 blocos no veio (2,3,4; req VeinMiner); Pepita da Sorte 3/6/9% de minério extra, sem Toque de Seda (2,3,4; req Olho 2); Ritmo de Picareta: 12 minérios em 30 s dão Pressa I por 20 s (5; req Veio 2 e Olho 1).
- Lenhador: Tree Capitator (2); Mão de Lenhador +10/20/30% (1,2,3); Copa Inteira +16/32/48 troncos (2,3,4; req Capitator); Replantio 50/100% de a muda voltar (3,4; req Capitator e Mão 1); Ritmo de Machado: 24 troncos em 30 s dão Pressa I 20 s (5; req Copa 2 e Mão 1).
- Fazendeiro: Colheita em Área (2); Dedo Verde +10/20/30% (1,2,3); Colheita Farta 5/10/15% de colher 1 a mais (2,3,4; req Dedo 1); Adubo Natural 15/30% de a planta replantada nascer crescida (3,4; req Colheita); Foice Larga +1 de raio (5; req Adubo 1 e Farta 1).
- Combate: Instinto de Caça +10/20/30% (1,2,3); Essência +1/+2 orbes (2,3; req Instinto); Couro Grosso -1/-2/-3 pontos perdidos ao morrer, nv3 = não perde nada (1,2,3; req Instinto); Fôlego de Caçador: 8 monstros em 40 s dão Regeneração I por 8 s (5; req Essência 1 e Couro 1).
- Toca (vale para tudo): Embalo até +4/8/12% de pontos com ações seguidas (pausa máx. 8 s; enche em 20 ações) (2,4,6); Primeiro Raio do Dia: primeiros 150/300 pontos do dia em dobro (3,4); Raposa Sábia +5% em todas as habilidades (8; req Embalo 2 e Raio 1).

## Duelos 1x1 (Atividades > Duelos; /vulpus:duelos)
- Dimensão separada, várias arenas ao mesmo tempo. Inventário fica guardado e volta inteiro; ninguém perde item.
- Modos: Rankeado (fila única, mexe no ELO), Casual (escolhe kit, sem ELO), Desafio. Desafio direto: /vulpus:desafiar <jogador> (kit Clássico) e /vulpus:aceitarduelo; pelo menu escolhe kit e mapa; vale 45 s; dá revanche. Sair da fila/duelo: /vulpus:sairduelo.
- Kits: Clássico (ferro, espada, arco, escudo, maçãs douradas), Diamante, Machado, Arqueiro (cota de malha, arco Força II, 48 flechas), Maça e vento, Lança. No rankeado cada um veta 1 kit e o kit é sorteado entre os não vetados.
- Mapas: Coliseu Vulpino, Templo Kitsune, Ruínas da Floresta, Forja do Nether, Pico Gelado.
- Luta: 5 s de preparo parado; 5 minutos sem vencedor = empate. Derrota: morrer/cair, sair da arena, sair do jogo ou desistir. Abandonar o rankeado: -10 ELO a mais e 2 min sem poder entrar no rankeado.
- ELO: começa em 1000, mínimo 100. K: 48 nas 5 partidas de colocação da temporada, 32 até 20 jogos totais, 24 depois, 16 com ELO 1800+. Vencer dá no mínimo +1.
- Divisões (cada uma com III, II, I): Filhote (<1000), Bronze 1000, Prata 1200, Ouro 1400, Platina 1600, Diamante 1800, Nove Caudas 2000+ (sem subdivisão). Nas 5 primeiras partidas da temporada aparece "Colocação x/5".
- Pareamento: janela de ELO 150 e +75 a cada 10 s de espera; após 60 s qualquer um. Mesma dupla: a partir da 3ª rankeada em 1 hora o ELO congela (anti-treino). Combinar resultado é infração.
- Temporada: o dono inicia nova; top 3 vai ao histórico, ranking zera, ELO volta metade do caminho até 1000, todos refazem a colocação. Sem recompensa em Caudas no código; vale ranking e divisão.
- Apostas em duelo (Caudas, item ou pet): só no desafio direto, desligadas por padrão (a staff liga).

## Masmorra (5 andares)
Portal no jogo; altar em cada andar. Andares/guardiões: 1 A Toca (Raposa Mãe), 2 A Feira Esquecida (Mestre da Feira), 3 O Campo de Guerra (General Sem Bandeira), 4 O Sonho (O Branco), 5 O Coração das Nove Caudas (Nove Caudas).
- Derrotar o guardião dá o Selo da Cauda; o portal para o andar seguinte só abre com o selo do andar atual (staff passa). 1ª vez do selo dá 1 ficha de cápsula de pet.
- Altar da Lembrança: cura, ranking do andar (melhores tempos, top 10 com nº de mortes), progresso, voltar ao altar, sair.
- Blocos da masmorra não quebram nem colocam. Salas acordam quando alguém chega; emboscadas existem; sala repousa 8 min.
- Vida baixa: com 5 de vida (2,5 corações) ou menos o jogo resgata: vida cheia, Resistência curta e volta ao altar, itens mantidos (conta como morte no ranking). Se morrer mesmo, renasce no altar.
- Loot por pessoa: só quem bateu no inimigo e está perto participa. Elites e guardiões sempre dão loot; inimigo comum 8%. Cada baú dá 1 vez por dia por pessoa. Raridades: comum, incomum, raro, épico, lendário (pesos base 60/26/10/3,4/0,6, melhoram com andar e papel; pet de sorte ajuda). Itens vão de pão e flechas (andar 1) até estrela do Nether e barras de netherite (4 e 5); lendários incluem totem, élitros, netherite.
- Caudas por baú: 2/4/8/16/40 por raridade, multiplicado pelo número do andar. Teto: 600 Caudas por dia por pessoa na masmorra (o loot continua valendo depois do teto).

## Hunter (Arcade)
Caça assimétrica numa floresta silenciosa: Spawn > Arcade > máquina do Hunter > lobby. 5 florestas (2 SOLO, 3 CAÇADA). Um jogador (ou entidade com IA, no solo) é o monstro; as presas coletam lanternas e escapam. Monstro fica parado ~15 s no começo; tem Farejar (bússola) e Investida (pena). Ninguém morre: o golpe vira "ferida" (mais lento; o 2º golpe) e depois "capturada" (assiste). Pode haver tempestade e cápsula de prisioneiros. Stats: partidas, fugas, capturas, vezes como monstro. Nasce desligado: só abre depois que o dono monta e liga.

## Arcade, Skybound, Intervalo
- Portal no spawn leva ao Arcade (fliperama com 3 máquinas). Skybound: praça (hub) com ilha pessoal de cada jogador (criada no 1º acesso), visitas a outras ilhas; ilhas públicas "em breve". Queda no vazio: "o vento te traz de volta". Backrooms e Hunter estavam como máquinas dormindo.
- O Intervalo: região construída com mistério/lore; tem enigmas e registros. Não detalhe enigmas.

## Minigames (Atividades > Minigames)
Skywars, Bedwars, Pillars of Fortune, The Bridge, Spleef. Entrar guarda inventário, armadura e XP num cofre (volta ao sair, mesmo se o servidor cair). No hub vota-se jogo, opções e kit. Mín. 2, máx. 8 jogadores (mgMinJogadores/mgMaxJogadores); contagem ~60 s, 15 s com sala cheia. Sair no meio = derrota e fica um tempo sem entrar.
- Skywars: ilhas com gaiola; baús escondidos (enterrados, cabanas, feno, troncos, pirâmide central com baú lendário), reabastecem a cada 180 s; borda fecha (começa aos 150 s, dura 120 s); último vivo vence. Limite 480 s.
- Bedwars: times até 2; defende a cama; ferro/ouro na loja, esmeralda/bancada; diamantes compram melhorias (Afiação, Proteção, Forja, Pressa) e armadilhas; sem cama, quem morre sai; aos 20 min (1200 s) todas as camas somem.
- Pillars of Fortune: topo de pilar alto, itens aleatórios periódicos (item a cada 8 s); modos normal, equilibrado, embaralhado, trocador; mapas com lava subindo (20 s) ou blocos frágeis; último vivo vence.
- The Bridge: 2 times, ponte sobre o vazio; entrar no poço inimigo marca; respawn 3 s; meta 3, 5 ou 10 pontos.
- Prêmio: vitória 30 Caudas, 3 por abate (conta até 5), 5 por cama (Bedwars); mínimo de 3 jogadores iniciais; teto de 120 Caudas por dia nos minigames; 180 s de espera entre prêmios; partida curta demais não paga.
- Spleef: torre de neve; Pá do Spleef quebra na hora, bola de neve também quebra (recarga 3 s); cair abaixo da última camada ou tocar lava elimina; ninguém leva dano; 5 min sem vencedor = empate; mín. 2 e máx. 16; vitória 30 Caudas, participar 5, só 3 partidas/dia pagam; +10 XP.
- Bandeira/CTF: usada nas guerras de clã (ver clas.md): captura +10, devolver +2, derrubar portador +3.

## Feira (jogos de Caudas; limites por dia)
- Roleta: 30 Caudas por giro, 12 fatias (prêmios padrão 150, 60, 30x2, 10x4 Caudas e 5 fatias vazias; a staff edita); espera 20 s; ganho máx. 400/dia, perda máx. 300/dia.
- Cara ou Coroa: aposta 5 a 100, paga 1,9x, espera 20 s, ganho máx. 300/dia, perda máx. 200/dia.
- Jogo do Copo: aposta 5 a 100, paga 1,5x, 3 copos, espera 15 s, mesmos limites.
- Corrida de Raposas: 3 raposas (Brasa vermelha, Faísca amarela, Folha verde); aposta 5 a 100, paga 2,7x; apostas abertas 20 s, corrida 16 s; limites 300/200 por dia.
- Teste de Força: 10 Caudas; parar o marcador no topo paga 5x, na faixa alta 2x; espera 20 s; limites 300/200.
- Pescaria: 25 Caudas dão vara com 4 iscas por 4 min (espera 60 s); clique para lançar e clique de novo quando morder (!); puxar cedo perde a isca; peixes do lambari ao Peixe-lua (valor de 2 a 80 Caudas; lixo vale 0); tanque com 6 peixes; completar o álbum de peixes paga 500 Caudas (anunciado a todos); limites 300/200.
- Tiro ao alvo: arco emprestado, 10 disparos nos blocos de Alvo; distância até 12 blocos x1, até 25 x2, mais longe x3; mosca vale o triplo; 3 pontos = 1 Cauda; teto 60 Caudas/dia; recarga 120 s; placar do dia e da semana.
- Torre da Vulpus (parkour até a casinha do topo): 150 Caudas + 40 XP; 1ª vez +400 Caudas e +100 XP; recorde pessoal +50; máx. 3 prêmios/dia; espera 20 min; vale só subir no braço (voar/teleporte anula).

## Caçada e Procurado
- Mural de recompensas: qualquer um põe Caudas na cabeça de alguém (50 a 100.000, +10% de taxa que some). Várias pessoas somam na mesma cabeça. Até 5 recompensas pagas por você ao mesmo tempo; não na sua cabeça.
- Quem dá o golpe final em PvP leva tudo (flecha/tridente contam; lobo domesticado conta para o dono; fogo/queda/lava/explosão até 30 s depois de um golpe seu contam). Não vale: mesmo clã (ou quem saiu há pouco), clã aliado, quem pagou por ela, monstro. Vítima precisa estar viva há 5 min; cada caçador pega a mesma cabeça 1 vez a cada 24 h; há limite de caçadas por dia (5). Não expira. Acima de 500 Caudas é anunciado para todos.
- Procurado: cabeça com 500, 2000 ou 10000 Caudas = faixa 1, 2, 3. Ganha +5% de Caudas/XP pelo tempo ativo e bônus na diária (10% do prêmio por faixa, 1x/2x/3x).

## Eras (temporadas semanais)
20 Eras, uma por semana (140 dias), data inicial definida pelo dono; fuso de Brasília; depois da 20 a temporada fica encerrada até o dono iniciar outra. Cada Era muda neblina, partículas, sons e traz mecânicas temporárias (efeitos leves de poção, multiplicadores de XP ou Caudas, bônus em colheita, venda de plantações, minério, abates, "pulsos" periódicos com XP extra), sempre com teto diário. /vulpus:era mostra a Era da semana e o que ela dá e cobra. Nomes: 1 O Primeiro Suspiro, 2 Outono das Memórias, 3 As Lanternas Distantes, 4 O Inverno Silencioso, 5 A Última Primavera, 6 Onde os Sonhos Começam, 7 O Jardim Impossível, 8 A Floresta que Observa, 9 Corredores do SONHE, 10 Não Esqueça, 11 As Coisas Esquecidas, 12 A Lua Rubra, 13 Erro de Realidade, 14 A Vila Sem Ninguém, 15 Ela Deixou Isso para Você, 16 A Sala Branca, 17 O Mar sem Estrelas, 18 O Véu se Rompe, 19 Tudo o que Restou, 20 O Outro Lado do Sonho. Os efeitos exatos de cada Era variam: peça o /vulpus:era.

## Aventura (Quadro de Aventureiros)
Yuki, raposinha branca no templo do topo da montanha, dá 3 quests por dia, iguais para todos: caça de monstros, mineração e masmorra (3ª quest vale 1,5x se a masmorra estiver ligada). Aceita no quadro, cumpre e volta para entregar. Base 30 Caudas e 40 XP por quest (x1, x1, x1,5); bônus de 50 Caudas por completar as 3; a cada 3 dias perfeitos ganha 1 ficha de cápsula de pet.

## Fornalha do Nether
Bloco próprio, acende com isqueiro e nunca apaga; sem combustível; funde 2x mais rápido que a comum; machuca ao encostar (como cacto). Tocar abre menu: escolhe item e quantidade (sai do inventário), fila de até 4 lotes de até 64 itens; os produtos ficam prontos com o tempo (mesmo offline); "Coletar" entrega. Quebrar a fornalha devolve tudo (produtos e o que não fundiu).

## End misterioso
O End é indiferente, não hostil: sons raros, distorções breves, silêncios longos e o Desalinhado (imitação defeituosa de Enderman, sem olhos). Tudo raro e nunca causa dano.

## Outros
- Obras/ruas/construções são montadas por dono/staff (spawn, ruas, masmorra, hubs); não são conteúdo jogável direto.
- ARG: existe um jogo de mistério (ligado); não conte pistas.

## Não documentado / falar com a staff
- Valores alterados pela staff; mapas extras de duelo e minigames; efeitos exatos de cada Era; regras do Hunter em detalhe (nº de lanternas, tempos); recompensas fora do código (eventos, sorteios); apostas em duelo (desligadas).
