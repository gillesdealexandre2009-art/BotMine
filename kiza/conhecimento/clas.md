<!-- fontes: config.js (PADROES, NIVEIS_CLA), sistemas/cla_dados.js, cla_acoes.js, cla_terreno.js, cla_guerra.js, cla_fogo.js, cla_discord.js, ctf.js, clas.js, textos/clas.js, textos/cla_discord.js, cogs_minecraft/clas_discord.py, cogs_minecraft/clas_painel.py -->
# Clãs da VULPUS (Minecraft)

Clã = turma do jogador: tag no nome, base protegida, banco de Caudas, casas, guerras, aliados. Menu: /vulpus:cla (também no menu principal, botão Clã). Valores abaixo são o padrão; a staff pode mudar alguns em Staff > Configurações.

## Criar
- Custo padrão: 500 Caudas (custoCriarCla). Quem cria vira Líder. Só dá para estar em 1 clã por vez.
- Nome: 3 a 24 caracteres; só letras (com acento do português), números, espaço, ponto, traço, apóstrofo e _. Nome igual ao de outro clã não vale (compara sem acento/maiúscula/espaço: "Raposas da Lua" = "RaposasDaLua"). Palavrão/nome proibido é recusado.
- Tag: exatamente 3 letras ou números (A-Z, 0-9), única por clã. Vira maiúscula sozinha.
- Cor da tag: na criação, uma das cores do nível 1.
- Descrição: até 80 caracteres. Emblema aparece antes da tag.
- Ao criar, o jogo anuncia no chat para todos.

## Entrar, convidar, sair
- Clã "aberto": entra direto. "Fechado": a pessoa pede e alguém com permissão aprova. Pedido vale 3 dias; no máximo 15 pedidos esperando.
- Convite: quem tem a permissão "convidar" convida alguém online sem clã; vale 5 minutos. Aceitar: menu (Clã > Convites recebidos) ou /vulpus:claaceitar [tag]; recusar: /vulpus:clarecusar [tag]. Com mais de um convite, diga a tag.
- Entra como Recruta.
- Sair: botão Sair do clã (menu). O Líder NÃO sai: precisa passar a liderança (vira Vice) ou dissolver.
- Dissolver (só Líder, confirma 2 vezes): todos ficam sem clã, a base some, o banco volta para o Líder; guerra em andamento conta como rendição.
- Chat do clã: /vulpus:c <mensagem>. Casa do clã: /vulpus:clacasa [nome]. Depositar: /vulpus:cladepositar <valor>. Convidar: /vulpus:claconvidar <jogador>.

## Níveis do clã (1 a 8)
XP do clã necessário / custo em Caudas do banco / membros / raio da base (lado = 2*raio+1) / casas / cores / emblemas:
- Nv1: 0 / 0 / 4 / 8 (17x17) / 1 / 4 / 1
- Nv2: 1000 XP / 1000 / 6 / 16 (33x33) / 1 / 5 / 1
- Nv3: 3000 / 3000 / 8 / 32 (65x65) / 2 / 6 / 2
- Nv4: 7000 / 6000 / 10 / 64 (129x129) / 2 / 7 / 2
- Nv5: 14000 / 12000 / 14 / 128 (257x257) / 3 / 8 / 3
- Nv6: 25000 / 25000 / 18 / 256 (513x513) / 3 / 10 / 4
- Nv7: 45000 / 50000 / 22 / 512 (1025x1025) / 4 / 11 / 4 (libera o canal no Discord)
- Nv8: 80000 / 100000 / 30 / 1024 (2049x2049) / 5 / 12 / 5
- Subir de nível exige XP suficiente E as Caudas no banco do clã (botão "Subir para o nível X", permissão "editar"). O custo sai do banco.
- XP do clã: +1 XP por minuto ativo de cada membro (claXpPorMinuto, mesmo anti-AFK das Caudas) e depósitos no banco: cada 10 Caudas depositadas (claCaudasPorXp) = 1 XP, mas só o que passa do maior aporte já feito (sacar e depositar de novo não rende XP).
- Cores da tag em ordem: Laranja, Amarelo, Verde, Azul-claro, Vermelho, Rosa, Azul, Roxo, Ciano, Verde-escuro, Branco, Dourado. Emblemas: Escudo, Bandeira, Torre, Pata, Troféu.
- Selo Kitsune (cosmético): temas de cor em degradê na tag/nome e estilos de bandeira. Se quem escolheu perder o selo, volta ao padrão. Estilos exclusivos de Booster: Booster, MikuDayo, Bocchi. Só visual.
- Ranking de clãs: por nível, depois XP, depois membros (Top 10).

## Cargos e permissões
Cargos (do maior): Líder, Vice, Oficial, Membro, Recruta. Só se mexe (promover, rebaixar, expulsar) em quem tem cargo abaixo do seu. Líder pode tudo.
Permissões: construir (mexer na base), convidar (convidar/aprovar pedidos), expulsar, promover, sacar (banco), terreno (base, proteções, casas), guerra (guerras e alianças), editar (editar o clã e subir de nível).
Padrão por cargo:
- Vice: todas as 8; saque até 5000 Caudas/dia.
- Oficial: construir, convidar, expulsar, sacar; saque até 1000/dia.
- Membro: construir; saque 0.
- Recruta: nenhuma; saque 0.
O Líder pode mudar as permissões e o limite de saque de cada cargo (Ajustes > Permissões). Saque por dia conta no dia de Brasília. Passar a liderança: Líder vira Vice, não desfaz sozinho.

## Banco
- Todos depositam (Clã > Banco ou /vulpus:cladepositar). Saque só com permissão "sacar" e dentro do limite diário do cargo. Valor por operação: 1 a 1.000.000. Máximo do banco: 1 bilhão.
- Extrato mostra os últimos 30 movimentos (criação, depósito, saque, nível, guerra, prêmio, devolução, casa, base, staff).
- Banco paga: subir de nível, casas do clã, mover a base (a partir da 2ª marcação), aposta de guerra.

## Território (base) e proteção
- A base é um quadrado centrado onde o jogador está ao marcar (Clã > Terreno e proteção > Marcar base aqui). Só no Mundo normal (Overworld). Permissão "terreno".
- Primeira marcação grátis. Mover depois custa 500 Caudas (custoMoverBase) do banco, multiplicado por 1,6 a cada nível do clã acima do 1 (aumentoMoverBasePct 60), e só a cada 24 horas (recargaMoverBaseHoras). Não muda no meio de guerra.
- A base cresce até o raio do nível só onde houver espaço: nunca encosta em outra base (nem na zona de amortecimento dela) e a borda fica a pelo menos 200 blocos do spawn (distanciaSpawnBase). Se faltar espaço, a base fica menor e o menu avisa; dá para tentar expandir de novo.
- Zona de amortecimento: 12 blocos em volta da base (zonaAmortecimento): sem redstone, líquidos ou entidades de fora.
- Proteção: quem é de fora não quebra, não coloca, não abre baú e não usa portas/botões. Entram: membros do clã com permissão "construir", pessoas de confiança (até 10 de fora, dadas pelo clã) e, em guerra, o clã inimigo. Aliados só abrem portas, baús e botões se a opção "acesso de aliados" estiver ligada (não constroem).
- Ligar/desligar: TNT quebra a base, creeper quebra a base, outras explosões, estranhos põem entidades (opções de proteção no menu Terreno).
- Fogo: bola de fogo (e crânio de wither) de quem não pode construir ali, ou de fonte sem dono (dispensador, mob), não incendeia a base: o fogo some e quem atirou recebe aviso.
- Entrar/sair da base mostra "Território de [TAG] ...". Base e bandeira de outros clãs ficam escondidas (aparecem só para quem está em guerra contra eles).
- Fogo amigo: desligado por padrão; o clã pode ligar nos Ajustes.

## Casas do clã
- Casa = teleporte do clã, qualquer membro usa (/vulpus:clacasa [nome], ou Clã > Casas). Criar custa 250 Caudas do banco (custoCasaCla; permissão "terreno"); o custo não volta ao apagar. Nome até 16 letras, sem repetir. Limite por nível: 1,1,2,2,3,3,4,5.

## Bandeira do clã
- Pedestal dentro da base, a até 64 blocos do centro (bandeiraDistanciaMax), só no Mundo normal. Obrigatório para declarar guerra (os dois clãs). Mover tem espera (recargaBandeiraHoras 1 h; a primeira marcação não espera). Não muda com guerra marcada ou valendo. Se a base mudar e a bandeira ficar fora, é preciso marcar de novo.
- Todo mundo vê onde a bandeira do próprio clã fica; a dos outros só em guerra.

## Guerras
- Requisitos para declarar: permissão "guerra", os dois clãs nível 2+, 3+ membros cada, bandeira marcada nos dois, nenhum dos dois em guerra, não aliados, e trégua de 7 dias depois de uma guerra (recargaGuerraDias).
- Custo: 1000 Caudas do banco do declarante (custoGuerra) viram a aposta (baú de guerra). Quando a guerra começa, o alvo põe do banco dele o que tiver, até 1000. Banco insuficiente do declarante impede.
- Começa 60 min depois de declarada (aviso a todos, lembrete antes) e dura 24 h.
- Durante ela, a base de cada lado fica aberta só ao outro clã.
- Pontos: cada abate entre os dois clãs vale 1 ponto. Mesma vítima só rende de novo depois de 5 min (guerraAntiFarmMin). Só valem abates entre quem já era do clã quando a guerra foi declarada (entrada nova não conta). Bônus de sequência (3, 5, 10 abates sem morrer: Em chamas, Imparável, Lenda da toca): +1 ponto cada. Cabeça do líder inimigo: +1 ponto (1 vez por hora).
- Bandeiras (Capture the Flag): pegar a bandeira do inimigo e levar à própria em casa = captura +10 pontos; devolver a sua caída +2; derrubar quem leva a sua +3. Bandeira recarrega após captura.
- Fim: quem tiver mais pontos leva todo o baú; empate devolve a parte de cada um. O jogador com mais abates vira Caçador da guerra. Dá para se render (o outro clã vence e leva o baú). A staff/dono pode encerrar sem vencedor (cada um recebe sua parte).
- Há histórico de guerras no menu.

## Alianças
- Até 3 aliados por clã. Pedir/aceitar com permissão "guerra". Aliados não guerreiam entre si; não dá para se aliar a quem está em guerra contra vocês. Desfazer a qualquer momento.

## Canal do clã no Discord (nível 7+)
- Só o Líder, a partir do nível 7, botão "Criar canal no Discord" no menu do clã. Só 1 vez por clã.
- Cria: categoria própria (chat, avisos, voz) invisível a quem não é do clã, cargo de Líder e cargo de Membro do clã. Só recebe cargo quem ligou a conta do jogo ao Discord (/minecraft vincular); o Líder precisa estar vinculado.
- O jogo acompanha entradas, saídas e troca de líder e atualiza os cargos sozinho; recria o que for apagado à mão. Clã dissolvido: cargos removidos e categoria trancada (canais e histórico não são apagados).
- Painel do Líder (canal #painel-do-líder, visível só ao Líder e à equipe): resumo do clã (nível, líder, membros, quem não vinculou), publicar aviso para o clã (marca o cargo; espera de 60 s entre avisos), criar/renomear/apagar até 3 canais extras (texto ou voz) dentro da categoria. Convites, banco, guerras, cargos e expulsões continuam só no jogo.
- Cada operação vai para a auditoria imutável do bot. Erros possíveis: Discord fora do ar, bot sem permissão de cargos/canais, limite de cargos do servidor (avisar a staff).

## Staff e bypass
Staff pode remover clã (banco volta ao líder), trocar tag, encerrar guerra e usar bypass da proteção (/vulpus:clabypass); tudo fica em log.

## Não documentado / falar com a staff
- Valores alterados pela staff em Configurações (custos, tempos de guerra) podem diferir do padrão aqui.
- Regras de conduta sobre clãs (grief, combinar abates) ficam nas regras do servidor.
- Detalhes dos temas Kitsune e como ganhar o selo: ver conhecimento de Kitsune/Booster.
