<!-- fontes: config.py (MC_SERVIDORES), config.js (PADROES), core/comandos.js, core/teleporte.js, sistemas/regras.js, textos/regras.js, textos/duvidas.js, casas.js, tpa.js, rtp.js, voltar.js, spawn.js, lobby.js, limite.js, vinculo.js, cogs_minecraft/ponte.py, chat_modo.js, ponte_chat.js, denuncias.js, novato.js, boas_vindas.js, caudas.js, niveis.js, aventura.js, comunidade.js, leilao.js, loja_catalogo.js, pets.js, pets_bonus.js, cacada.js, banimento.js, prisao.js, conquistas.js, perfil.js, limpeza.js, desempenho.js -->
# Minecraft da VULPUS: o dia a dia (valores PADRAO; a staff pode ajustar em Staff > Configuracoes)

## Entrar
- Minecraft **Bedrock** (celular, console, Windows). Versao: a mais nova do jogo.
- Principal: IP `plus-01.bedhosting.com.br`, porta `27151`. Alternativo: IP `vulpus.bedrock.net.br`, porta `27151`.
- Jogar > Servidores > Adicionar servidor. Atalho: botao "Abrir no Minecraft" no canal ip-e-porta do Discord.
- Vagas mostradas no painel: 10 (MC_MAX_JOGADORES). `/online` no Discord lista quem joga.

## Vinculo Discord <-> jogo (obrigatorio)
- Sem vinculo: tela preta, parado, com codigo de 6 letras (vale 15 min) e chat travado.
- No Discord: `/minecraft vincular <codigo>` ou botao "Vincular conta" no canal log-in. Tela preta some sozinha em segundos.
- Uma conta do jogo por pessoa e uma pessoa por conta. Trocar conta: staff desvincula (`/minecraft desvincular`).
- Muitos codigos errados: bloqueio de alguns minutos. `/minecraft conta` mostra a conta ligada.
- Ganha: Caudas e XP unificados (saldo do Discord e a verdade; o jogo sincroniza a cada ~30 s; na 1a vez as duas contas SOMAM). Chat do jogo liberado. Pings do Discord somam Caudas/XP na diaria. Apelido do Discord vira `[CLA] apelido` (veja kitsune_minecraft.md). Chat de voz por proximidade.
- Vinculo fica gravado no jogo e no bot: reconhece por id e, se mudar, pelo nome.

## Regras do servidor de jogo (Menu > Servidor > Regras)
1 Respeito sempre. 2 Nada de conteudo improprio (construcoes, placas, livros, nomes de itens/bichinhos). 3 Privacidade (staff nunca pede senha). 4 Sem spam/flood/propaganda/link suspeito. 5 Jogue limpo: sem hack, x-ray, duplicacao, bug explorado, griefing, roubo de bau, matar quem nao quer PvP. 6 Fale com a staff / ticket no Discord; discordou, conversa por ticket. 7 Kitsune nao protege ninguem: ban com provas = perde o Kitsune, sem devolucao.

## Menu e comandos
- Menu: item "Menu do Vulpus" no inventario ou `/vulpus:menu`. Sumiu o item: `/vulpus:item`. Slots: Spawn, Teleportes, Perfil, Mercado, Atividades, Cla, Servidor, Ajustes, Duvidas, Retornar. Tema do menu: Laranja, Black (livres); Sakura, Lunar, Espirito (Kitsune).
- Todo comando e `/vulpus:<nome>` (funciona sem cheats). Preso nao usa os de saida.
- **Jogadores**: menu, item, comecar (primeiros passos), spawn, casa [nome], definircasa <nome>, apagarcasa <nome>, tpa <jogador>, tpaqui <jogador>, tpaceitar [jogador], tpanegar [jogador], voltar, rtp, caudas, diaria, cacada, recompensa <jogador> <valor>, leilao, vender [preco], ultravender, caixa, perfil [jogador], nivel [jogador], hud, chat [global|local|time], cla, c <msg>, claconvidar <jogador>, claaceitar [tag], clarecusar [tag], clacasa [nome], cladepositar <valor>, apelido [nome], cantinho (Kitsune), booster, pets, musica, denunciar, recado, sugestao, duelos, desafiar <jogador>, aceitarduelo, sairduelo, minigames, sairminigame, sairintervalo, spleef [entrar|sair|ranking], skybound, hunter, era, maoesq, esq, pegadinhas (liga/desliga pegadinhas do dono com voce).
- **So staff**: staff, modostaff, manual, ban, exilio, desban, banidos, darcaudas, tirarrecompensa, cargo (admin), kitsune <jogador>, resetapelido, forjakitsune, kitsuneauditoria, decordar, decorvitrine, definirspawn, definirlobby, raiolobby, removerlobby, definirportal, removerportal, definirtiro, placartiro, removertiro, alvomovel, ruas, clabypass, duelosconstruir, containers [raio] (procura baus ate 200 blocos), spleef staff.
- **So dono**: dono, arcade, fix, intro, kit, vitrine, hunter (montar/ligar).
- Argumentos de texto com espacos: entre aspas.

## Teleportes (regras de todos: spawn, casas, TPA, voltar, RTP, casa do cla)
- Espera de 3 s parado (mexeu ou levou dano = cancela, nada cobrado). Recarga de 10 s entre teleportes. Bloqueado ate 10 s apos combate (dar/levar dano) e 30 s apos bater em outro jogador ou levar golpe dele (etiqueta de combate PvP, a staff ajusta; duelo e minijogo ficam de fora). Preso nao teleporta. Staff ignora espera/recarga.
- **Spawn**: `/vulpus:spawn` ou Menu > Spawn. Sem custo.
- **Casas**: limite 3 (Booster +2 = 5). Sem custo. Nome ate 16 caracteres, sem repetir, sem simbolo §. Guarda dimensao e coordenada. Menu > Teleportes > Casas: ir, mover para aqui, renomear, apagar (apagar/mover pedem confirmacao). Casa de cla e separada (`/vulpus:clacasa`, quantidade depende do nivel do cla).
- **TPA**: `tpa` vai ate alguem, `tpaqui` chama alguem. Pedido vale 60 s; 1 pedido enviado por vez; o outro aceita (`tpaceitar`) ou recusa (`tpanegar`). Bloqueie pedidos em Ajustes. Sem custo.
- **Voltar/Retornar**: leva ao local da ultima morte ou de onde saiu no ultimo teleporte. Custa **1.000 Caudas** (so cobra se o teleporte acontecer; staff gratis).
- **RTP**: so no Overworld; cai de altura 250 sobre ponto sorteado a 2.000-5.000 blocos do centro (0,0), com queda lenta e resistencia/res. a fogo; nao funciona em combate. Sem custo. Tambem sai pelo portal do lobby.
- **Borda do mundo**: Overworld termina a 10.000 blocos do centro (aviso a 100 blocos; passou, volta para dentro). Staff livre.

## Lobby, spawn e protecao
- Lobby: raio padrao 50 blocos; spawn: circulo de protecao de raio 80. Dentro: ninguem (exceto staff) quebra, constroi, usa balde/isqueiro, mexe em molduras/armaduras, explode, briga, leva dano ou fome.
- Terreno: nao ha protecao de terreno individual por jogador. Protegidos: lobby/spawn e base de cla (so membros/confiados constroem; aliados opcional). Masmorra tem blocos protegidos.

## Chat do jogo e ponte com o Discord
- Modos (`/chat` ou Ajustes): **global** (todos leem), **local** (so quem esta a ate 30 blocos, mesma dimensao; staff le tudo), **time** (so o cla). `#msg` fala so ao time uma vez; `!msg` fala com todos uma vez.
- Chat do jogo aparece no canal chat-bridge do Discord (nome do jogador; foto do Discord so se Kitsune). O que se escreve no canal aparece no jogo como `[Discord] nome » texto`. Tambem vao ao Discord: entradas, saidas, mortes, sequencias de abates, niveis, conquistas, cla criado/extinto, guerras, duelos (minigames ficam de fora).
- Emojis do servidor do Discord (`:nome:`) viram glifos no jogo e voltam a emoji no Discord.
- Chat de voz por proximidade: quem esta em sala de voz da categoria Proximidade e tem conta ligada e movido para sala com quem esta perto (entra a 48 blocos, sai a 64). Pausar: `/proximidade pausar`.

## Denuncia no jogo
- `/vulpus:denunciar` ou Menu > Servidor > Denunciar: escolhe jogador online, categoria (x-ray, dupe/bug, cheat, conduta, abuso/falha, outra) e descricao (10 a 300 letras). Limites: 60 s entre denuncias, 5 por hora, repetida em 10 min recusada. Denuncia nao e punicao: vai ao canal de incidentes da staff; avisa quando analisada (sem dizer o resultado). Denuncia falsa/em excesso e infracao. Quem ja saiu: ticket no Discord.
- Detectores automaticos (x-ray, dupe) so juntam indicios para a equipe; nao punem sozinhos.

## Primeira entrada, novato e kit
- Primeira vez: cena de chegada, aviso no chat para todos; quem cumprimenta ganha 5 Caudas (os 3 primeiros; ate 3 vezes por dia por pessoa). Kit: 16 pao, 16 tochas, picareta, machado e espada de pedra.
- `/vulpus:comecar` (14 dias): 6 missoes de 20 Caudas cada: abrir o menu, pegar a diaria, marcar casa, entrar/criar cla, entrar na Masmorra, vencer a Raposa Mae. Todas feitas: +100 Caudas e 1 ficha de capsula.

## Banimento, exilio, prisao, procurado (lado do jogador)
- Ban = expulso toda vez que entra (permanente; so Admin/Dono banem; Discord vinculado tambem e banido). Exilio = so no jogo, com prazo (ex. 3d), liberado sozinho; no Discord ganha cargo Exilado. Contestar: ticket no Discord.
- Prisao: decidida pela corte no Discord. Preso fica na area da prisao (raio 12), sem teleportes nem comandos de saida; pena conta em tempo real mesmo offline; quebrar blocos DENTRO da prisao reduz 10 s por bloco (ate 50% da pena); itens podem ser confiscados.
- Procurado: cabeca a prêmio (Cacada). Faixas a partir de 500 / 2.000 / 10.000 Caudas de recompensa: bonus de 5%/10%/15% nas Caudas/XP por minuto ativo e +10%/20%/30% na diaria; conquistas Procurado, Muito Procurado, Cabeca Lendaria.
- Cacada (`/vulpus:cacada`, `/recompensa`): poe 50 a 100.000 Caudas na cabeca de alguem (+10% de taxa que some; ate 5 cabecas pagas por vez; nao vale na propria). Quem da o golpe final em PvP leva tudo. Nao vale: mesmo cla/aliado, quem pagou, monstro/queda sem ninguem, vitima viva ha menos de 5 min, mesma cabeca em menos de 24 h; ate 5 coletas por dia. Acima de 500 e anunciada.

## Caudas e XP
- Caudas = moeda do jogo (mesma do Discord). Saldo maximo 1 bilhao.
- **Diaria** (`/diaria`, Menu > Caudas): 25 Caudas + 5 por dia seguido (bonus ate 7 dias = maximo 60) e 10 XP. Dia vira meia-noite de Brasilia; pulou um dia, recomeca. Pings do Discord acumulam extra.
- **Jogando ativo**: 5 Caudas a cada 10 min ativos e 2 XP por minuto. AFK (sem andar mais de 1 bloco ou girar camera) nao conta.
- **Yuki** (raposa branca, templo no topo da montanha): 3 quests por dia, iguais para todos, renovam a meia-noite. Caçar monstros (15/20/25), minerar (12/16/24) e Masmorra (12/18 inimigos ou 1 guardiao). Pagam 30, 30 e 45 Caudas e 40, 40 e 60 XP. 3 de 3 no dia: +50 Caudas. A cada 3 dias com 3/3: 1 ficha de capsula.
- **Codigo**: Menu > Servidor > Resgatar codigo (`VULPUS-XXXX-XXXX`, uso unico por pessoa, vale conforme o codigo; precisa conta ligada). 5 erros = espera 10 min.
- **Canto comunitario**: bau de doacoes com meta (20 itens = 1 Cauda, ate 60 Caudas/dia; meta batida paga 25 a quem doou), mural `/recado` (espera 10 min, ate 60 letras, dura 48 h), fogueira (3 XP a cada 30 s conversando junto, ate 60/dia), `/sugestao` (espera 30 min).
- Nivel: XP total (5n^2+50n+100 por nivel). Ranks: Filhote (0), Raposinha (5), Raposa Andarilha (10), Raposa Lunar (15), Raposa de Nove Caudas (20). Pet de XP e Eras podem mudar o XP.

## Leilao e Loja
- **Leilao** (Menu > Mercado; `/leilao`): `/vender <preco>` com o item na mao. Preco 1 a 1.000.000 Caudas; taxa de anuncio 1% (minimo 1, nao volta); taxa de venda 5% sai do vendedor; 5 anuncios ao mesmo tempo; anuncio dura 48 h; caixa de retirada (`/caixa`) guarda ate 54 lotes (item e Caudas). Categorias e busca. Nao pode: Criativo/Espectador, item do menu, blocos decorativos Kitsune, forja Kitsune, item travado.
- **Loja** (preco fixo, estoque compartilhado): comprar por categoria (blocos, minerios, ferramentas, armas, armaduras, comida, plantacoes, drops, pocoes, outros). `/vender` sem preco = vende o item da mao; `/ultravender` = inventario todo (menos encantado e com nome). A Loja so compra ate o teto de estoque do item (padrao 128) e cada pessoa ganha no maximo 300 Caudas/dia vendendo. Encantado vende so pelo preco base.
- Preco (compra/venda por unidade): **Blocos** (so vende): pedregulho 2, terra 2, areia 3, cascalho 3, pedra 3, tab. carvalho 3, tijolo de pedra 5, troncos 5, vidro 6, terracota 6, la branca 6, tijolos 10; obsidiana 40/6, pedra luminosa 16/3, quartzo bloco 20/4. **Minerios**: carvao 5/1, ferro bruto 10/1, barra ferro 14/1, ouro bruto 14/2, barra ouro 24/2, cobre 8/1, redstone 6/1, lapis 8/1, quartzo 10/2, ametista 12/2, diamante 120/20, esmeralda 80/12, fragmento netherita 400/50. **Ferramentas**: picareta/machado ferro 45/3, pa 20/1, enxada 30/2, tesoura 28/2, isqueiro 18/2, vara 15/1, balde 42/3. **Armas**: espada ferro 30/2, arco 20/1, besta 30/2, escudo 30/3, flecha 3 (so vende). **Armaduras ferro**: capacete 70/5, peitoral 112/8, calca 98/7, botas 56/4. **Comida**: pao 6/1, bife 8/1, costeleta 8/1, frango 6/1, salmao 7/1, maca 5/1, bolo 20/2, maca dourada 150/10. **Plantacoes**: semente 2, muda 5, farinha de osso 8 (so vendem); trigo/cenoura/batata/cana 4/1, melancia 3/1, abobora 6/1. **Drops**: linha 8/1, osso 6/1, polvora 12/2, couro 10/1, pena 4/1, olho aranha 6/1, tinta 6/1, gosma 15/2, perola ender 60/8, vara blaze 40/5. **Pocoes**: frasco 3 (so vende), fungo nether 8/1, po blaze 25/2, po pedra luminosa 8/1, acucar 4/1. **Outros** (so vendem): tocha 2, mesa 6, bau 10, fornalha 12, guia 20, etiqueta 120, sela 120.
- Blocos decorativos e molduras Kitsune: ver kitsune_minecraft.md.

## Pets
- Maquinas de capsula no lobby: 80 Caudas ou 1 ficha por abertura; espera 8 s; ate 30 por dia. 50 pets em 7 raridades (comum 14, incomum 11, raro 11, lendario 5, insano 4, divino 3, absoluto 2). Chances: 55% / 25% / 13% / 5% / 1,5% / 0,4% / 0,1%. Garantia: raro ou melhor a cada 15 aberturas sem sair, lendario ou melhor a cada 60.
- Pet repetido vira fragmentos (comum 2, incomum 3, raro 6, lendario 15, insano 25, divino 40, absoluto 70). Evoluir (4 niveis): 6, 15 e 30 fragmentos; bonus x1 / x1,3 / x1,6 / x2.
- Bonus leves: % de XP, % de loot raro na Masmorra, pocoes leves (velocidade, pressa, visao noturna...) ou cura a cada 25 s. 1 pet ativo por vez. Tocar no proprio pet faz carinho (coracoes, ronronar e uma frase; so enfeite, nao muda bonus; da para desligar no menu de pets). Blaze morto por jogador solta 1 polvora com 40% de chance (a staff ajusta). Manual de pocoes em Duvidas > Pocoes (manual). Fichas: Selo da Cauda de cada andar, primeiros passos, 3 dias de quests, presente da staff. `/vulpus:pets` abre a colecao.

## Conquistas, perfil, HUD, musica
- Perfil (`/perfil [jogador]`): conta, cla, rank e nivel, cargo, Caudas, tempo de jogo, primeira entrada, sequencia da diaria, mortes, casas usadas/limite, conquistas.
- Conquistas (selos): Chegou cedo hein! (evento de inauguracao), Desperto no Branco, O Ultimo Outono, Ecos dos Ausentes (3 finais), Raposinha Esperta, Procurado, Muito Procurado, Cabeca Lendaria.
- HUD (`/hud`): placar do lado (ligado por padrao). Ajustes: durabilidade no HUD, tema, TPA, sons, pegadinhas, musica (`/musica`, so para voce), efeitos, mao esquerda (`/maoesq`, `/esq`), clã no placar.

## Limpeza automatica e desempenho
- A cada 30 min (horas cheias de Brasilia: :00 e :30) remove itens soltos e mobs hostis das dimensoes normais (Overworld, Nether, End). Avisos no chat em 60/30/10 s e contagem. Nao mexe em: dimensoes vulpus (lobby, minigames, Masmorra), entidades vulpus, itens com nome/lore/trava, mobs com nome, domesticados, chefes, nem o que estiver a menos de 8 blocos de alguem. Pula janela de reinicio (23:55-00:05 e 11:55-12:05).
- Limite de baus/containers por chunk e de entidades: nao ha regra automatica no addon; a staff mede (TPS, entidades) e pede para desmontar fazenda pesada. `/vulpus:containers` e so da staff.

## Nao documentado / falar com a staff
- Preco do Kitsune/Booster e como comprar (Discord, /kitsune). Regras de PvP no mundo aberto alem da Cacada. Reinicios do servidor (aprox. 00:00 e 12:00 Brasilia). Sistemas de Clas, Masmorra, minigames, Eras, Duelos e Habilidades: ver outros arquivos. Ajustes feitos pela staff podem mudar qualquer valor acima.
