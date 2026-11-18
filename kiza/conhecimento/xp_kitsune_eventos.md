<!-- fontes: config.py (AJUSTES, RANKS, CORES_NIVEL, PINGS, KITSUNE_MESES), cogs/xp.py, engajamento.py, bump.py, apoio.py, kitsune_extras.py, booster.py, fidelidade.py, pings.py, vida.py, divulgacao.py, saudade.py, convites.py, feedback.py, quiz.py, canais.py, vitrine.py, textos.py, textos_divulgacao.py, utils/helpers.py, utils/divulgacao.py, utils/reengajamento.py, database/divulgacao.py, seed_vulpus.json -->
# XP, Kitsune, eventos e comunidade

Valores marcados "(padrão)" são ajustes da staff (`/ajustes`) e podem ter mudado.

## XP e níveis
- Ganho por mensagem: 8 a 14 XP (padrão), no máximo 1 vez a cada 60 s por pessoa. Não rende: mensagem com menos de 4 letras sem anexo, mensagem idêntica à anterior (anti-farm), quem ainda não é Membro.
- Voz: 6 XP por minuto em call (padrão; varia ±2). Conta só com 2+ pessoas ligadas, sem estar ensurdecido, fora da sala AFK. É a mesma regra da fidelidade.
- Minecraft: 2 XP por minuto ativo (andando) e +10 XP na diária (padrão do addon). O XP é um só: soma Discord + jogo.
- Bônus de XP (não somam, vale o maior): Kitsune = 2x em mensagens do Discord (padrão +100%); quem deu o último bump = 1,5x por 2 h (só a última pessoa que bumpou). `/rank` mostra o bônus ativo.
- Fórmula: para subir do nível n ao n+1 gasta 5n² + 50n + 100 XP. XP total acumulado para chegar ao nível: 1 = 100; 2 = 255; 3 = 475; 5 = 1.150; 8 = 2.900; 10 = 4.675; 12 = 7.030; 15 = 11.825; 18 = 18.375; 20 = 23.850; 25 = 42.000; 30 = 67.525; 50 = 268.375.
- Ao subir: a Kiza avisa no chat (padrão ligado) e paga nível x 25 Caudas (nível 10 = 250). Cada nível paga só uma vez.
- Ranks (por nível mínimo): 🌱 Filhote (0), 🦊 Raposinha (5), 🍂 Raposa Andarilha (10), 🌙 Raposa Lunar (15), ✨ Raposa de Nove Caudas (20). Kitsunes aparecem no cartão de perfil como "Kitsune · rank".
- Cargos por nível: o servidor tem cargos LV 01 a LV 20 (um por nível de 1 a 20, configurados no `/setup`). Você fica só com o do maior nível alcançado; os anteriores saem sozinhos.
- Cores de nome (menu "Cores" no canal de cargos), nível mínimo: livres desde o início: Oceano, Selva, Morango, Manteiga; Pêssego 3; Melancia 5; Lavanda 8; Nebulosa 10; Menta 12; Moon 15; Cereja 18; Sun 20; Rubi 25; Aurora 30; Âmbar 35; Galáxia 40; Nove Caudas 50.
- `/rank`, `/ranking` (top 10 por XP ou Caudas), `/perfil`. Staff define XP à mão com `/economia-admin xp-definir`.

## Bump (DISBOARD)
- O `/bump` do DISBOARD sobe a toca na lista pública. Libera a cada 2 h. A Kiza percebe o bump bem-sucedido (quem usou o comando), agradece e guarda a hora do próximo.
- Recompensa de quem bumpa: 30 Caudas (padrão) + 1,5x XP por 2 h + 1 ponto de fidelidade (bumps).
- Quando o cooldown acaba a Kiza avisa no canal de bump (ou no último canal onde teve bump) marcando o cargo de avisos. Ligue/desligue com `/bump-avisos` ou pelo ping "Bump" no canal de pings.
- `/bump` da Kiza (outro comando, mesmo nome) mostra quando dá, prêmio e o top 5 de bumpers.

## Pings (cargos de aviso)
- 10 pings, um botão cada no canal de pings: 📢 Avisos, 📝 Changelog do Discord, ⛏️ Changelog do Minecraft, 🎉 Eventos, 👋 Boas-vindas, 🎮 Chamar para jogar, 📊 Enquetes, 🎁 Sorteios, 🌙 Lore da Kiza, 🚀 Bump. Clicar de novo desliga.
- Cada ping ligado soma +10 Caudas e +10 XP (padrão) no `/daily` do Discord e na diária do Minecraft, e acumula (10 pings = +100 e +100 XP). `/pings meus` mostra seus pings e quanto renderam. Desligar tira o bônus na hora.
- Staff: `/pings configurar` (cria cargos e painel), `/pings painel`.

## Kitsune (VIP cosmético)
- Preço: R$ 15 por mês (padrão), 30 dias por mês comprado. Opções 1, 3, 6 ou 12 meses (R$ 15, 45, 90, 180), sem desconto por volume. Renovar antes de acabar soma o tempo novo ao que sobra.
- Como comprar: `/kitsune` (ou botão "Virar Kitsune" no canal #seja-um-kitsune), pagamento por PIX (Mercado Pago), sem sair do Discord. Só membros; precisa estar ligado e com PIX configurado. Aparece "copia e cola" e QR só para você.
- PIX: vale 30 min (padrão); no máximo 3 cobranças pendentes por pessoa. A Kiza confere a cada 15 s e também pelo aviso do Mercado Pago. Só libera quando o pagamento está aprovado, com valor e referência certos, e cada pagamento só vale uma vez. Liberou: cargo Kitsune na hora no Discord e selo no jogo na próxima sincronização (ligue a conta com `/minecraft vincular`; se comprar antes de ligar, o selo chega quando ligar). Você recebe DM e há aviso e mural de apoiadores.
- Quem manda é o selo dentro do jogo; o cargo do Discord só espelha. No fim do prazo cargo e selo saem sozinhos; tudo que você ganhou continua. Boost do servidor não dá Kitsune. Brinde ou prazo curto pode ser dado pelo dono.
- Perda por banimento: banido COM PROVAS por quebrar as regras = perde o Kitsune para sempre, sem revogação e sem devolução. Banimento sem prova não tira. Quem perdeu não consegue comprar; se pagar, a Kiza não concede nem devolve sozinha e avisa a staff. Só Admin/Dono libera exceção (`/kitsune-banido liberar`).
- Benefícios no Discord: cargo e destaque na lista; 2x XP nas mensagens; Toca Kitsune (categoria só dos Kitsunes com chat e sala "➕ Criar sala Kitsune": entrar cria sua sala de voz com o nome e limite que você definiu em `/sala nome` e `/sala limite`, some 20 s depois de esvaziar, máx. 10 salas ao mesmo tempo, padrão); enquetes do servidor (só Kitsunes votam); Mural dos Kitsunes; sua foto do Discord aparece quando você fala no chat do jogo. Bônus no `/daily`: padrão 0%.
- Benefícios no Minecraft (só visual e comodidade): apelido e cores de nome (34 normais, 16 animadas), efeito de abate, 3 looks salvos, temas de painel Sakura/Lunar/Espírito, cor da mensagem e efeito de chegada/saída, pets (abrir várias cápsulas, esconder sem perder bônus, pet de vitrine), tema de clã, Loja decorativa (34 blocos, comprados com Caudas), espiar a próxima Era. Tudo no Cantinho Kitsune (botão no menu ou `/cantinho`).
- Coleção Kitsune e Forja: armadura/armas/ferramentas com visual de samurai, mesmos números da Netherite. Obtida na Forja Kitsune com uma peça de Netherite, sem custo em Caudas, mantém encantamentos, durabilidade e nome; a troca não tem volta.
- Sem pay-to-win no jogo: nada de dano, Caudas, itens ou vantagem em guerra.

## Booster do servidor
- Quem impulsiona (Nitro boost) é anunciado no canal de apoiadores; a Kiza guarda o histórico. Booster é diferente de Kitsune e dá para ter os dois.
- Jogo (liga sozinho em até 1 min com conta ligada; some se o boost acabar): selo ✦ Booster rosa no chat, 2 cores de nome e 2 de clã animadas sem exigir nível, bandeira Booster, frase de chegada própria, +2 casas salvas, chegada com brilho, Moldura Booster na loja decorativa.
- Discord: anúncio, cargo em destaque, prioridade nas sugestões de decoração e itens. Uma vez por mês pode pedir uma peça sob medida (moldura, bloco ou tema de bandeira) abrindo tíquete de Dúvida. Nenhuma vantagem em combate ou economia.

## Apoio, doações e metas
- `/doar valor`: R$ 5 a R$ 500 (padrão), PIX, recado de até 150 caracteres, opção anônimo, escolha de meta ou caixinha geral. Doação não dá vantagem no jogo; doador ganha cargo Apoiador e aparece no canal de apoiadores/mural.
- Metas de arrecadação (`/meta`, admin): título, valor, prazo, imagem. Acompanhe com "Ver metas" ou `/apoiar`. Meta cumprida ou com prazo vencido é encerrada e anunciada. Admin vê "caixinhas" (Kitsune, doações gerais, cada meta) e registra gastos (`/apoio gasto`). Hospedagem é paga do bolso do dono.

## Fidelidade e Helper
- `/fidelidade` conta sozinho: bumps, boas-vindas, denúncias aprovadas, publicações, tempo em call, nível de XP e dias no servidor. Metas padrão para poder pedir Helper: 10 bumps, 15 boas-vindas, 2 denúncias aprovadas, 5 publicações, 48 h em call, nível 5, 30 dias.
- Boas-vindas: vale cumprimentar no canal de boas-vindas em até 15 min da entrada (marcando a pessoa ou "bem-vindo"); não conta conta Discord com menos de 7 dias nem quem sai em menos de 60 s; "bem-vindos" genérico vale só para os 3 últimos que chegaram.
- Publicações: post com imagem, vídeo ou link nos canais de publicação: no máx. 2 por dia, 10 min entre elas; apagar em menos de 24 h desconta.
- Denúncia por tíquete aprovada pela staff soma 1 (uma vez por tíquete). Call só conta com 2+ pessoas, sem ensurdecer.
- Bateu tudo: tíquete "Solicitar rank"; a staff promove ou recusa. Mesmo faltando algo a staff pode avaliar. Staff corrige números (`/fidelidade-ajustar`). `/fidelidade-ranking` (staff) lista quem está mais perto.

## Aniversário, drops e eventos
- Aniversário: `/aniversario definir dia mes`, só uma vez (errou: tíquete com prova; admin corrige). A Kiza parabeniza às 9h no chat e dá 200 Caudas. Quem nasceu em 29/02 comemora no dia 28.
- Pergunta do dia: 19h, tópico no chat, 50 Caudas pela 1ª resposta (padrão). Provocação: se o chat fica 120 min parado, a Kiza puxa assunto (no máx. a cada 4 h, só entre 10h e 23h).
- Drops de Caudas e Sábado da Raposa (drops em dobro e mais frequentes aos sábados): veja economia_caudas.
- Eras: temporada planejada de 20 semanas no Minecraft (uma Era por semana, com acontecimento diário); acompanhe em Menu → Misc → Era da semana (começa quando o dono ativar).
- Sorteios: não há comando de sorteio no bot; a staff anuncia e quem quer ser avisado liga o ping 🎁 Sorteios. Eventos: ping 🎉 Eventos.
- Quiz: `/quiz` (24 perguntas de Minecraft, 30 s, 15 Caudas, até 5 pagos/dia) e `/forca` (26 palavras, 6 erros, 20 Caudas, até 3 pagas/dia).

## Mural, vitrine e canais fixos
- Pérolas: mensagem com 3 reações ⭐ (padrão; sem contar autor e bots) vai para o canal de pérolas.
- Mural dos Kitsunes: mensagem fixa com os nomes; `/mural sair` e `/mural voltar`; agradecimento no dia 1 de cada mês.
- Vitrine: painéis fixos (infos, seja-um-kitsune, lore, comandos, dúvidas, changelog, pings) que a Kiza republica sozinha quando o conteúdo muda; admin força com `/vitrine atualizar`.
- Sugestões: no canal de sugestões a Kiza põe ✅ e ❌ e abre um tópico. Cargo Sugestor para quem dá sugestão útil que o dono aprova ou usa. Enquetes do servidor: só Kitsunes votam (1 voto, dá para trocar); o resultado vira sugestão para a staff.
- Feedback: veja economia_caudas (código de 1.000 Caudas); `/feedback enviar` pede nota 1 a 5, opinião de 20+ caracteres, espera de 60 s entre envios.

## Central de Divulgação (vídeos)
- O canal de publicações virou a Central: a comunidade manda vídeos curtos da VULPUS (TikTok, Instagram Reels, YouTube Shorts) para a conta oficial. Não é para divulgar outros servidores ou canais próprios; a regra do servidor proíbe spam, propaganda e convites de outros servidores.
- Fluxo: botão "Postar vídeo" (plataforma, autoria, dados) e depois `/divulgar` com o arquivo em até 2 h (ou link https se passar do limite do Discord; limite padrão 25 MB). A equipe aprova, recusa ou pede alterações (você recebe o motivo por DM). Aprovado, o dono publica à mão na conta oficial e registra o link; aí começa a campanha de 30 dias.
- Pode enviar: conteúdo seu ou de outra pessoa com autorização (crédito não é permissão; informe o @ do criador). Será recusado: sem autorização, ofensa, sexual, golpe, outros servidores/produtos, dados pessoais, views compradas/bots.
- Limites (padrão): 3 pedidos em análise ao mesmo tempo por pessoa e 3 envios a cada 24 h. Views conferidas a cada 6 h onde há consulta oficial (hoje só YouTube Shorts); TikTok e Instagram são verificados na mão.
- Recompensa padrão: "Vídeo de sucesso", 7 dias de Kitsune (acumulam) ao bater 3.000 visualizações em até 30 dias, depois de confirmação manual. A recompensa de cada vídeo é fixada ao registrar a publicação. Fraude: campanha suspensa, sem recompensa, pode virar punição. Quem aprova: dono do servidor + lista de aprovadores (admin comum não entra).

## Saudade, inatividade e convites
- Saudade: a Kiza manda DM a quem some (sem falar no Discord nem jogar): 1ª aos 10 dias, 2ª aos 20, despedida aos 30 (padrão). Antes das frases prontas, cada ciclo dá até 10 mensagens próprias da Kiza (IA), espaçadas (intervalo-base de 2 dias, crescendo 1x, 2x, 3x), só entre 9h e 22h, com pausa mínima de 21 dias entre ciclos. Quem pedir para parar nunca mais recebe; voltar e ficar 7 dias ativo encerra o ciclo. Responde conversas por até 14 dias.
- Inatividade: toda segunda 10h a Kiza avisa por DM quem está 30 dias sem atividade (padrão); rebaixar a Visitante vem desligado.
- Convites: veja economia_caudas (150 e 75 Caudas, teto 10 por mês). `/convites ranking` mostra o top.
- Entrada: cargo Novato por 7 dias (padrão) e DM com passo a passo; verificação com botão "Li e aceito".

## Não documentado / falar com a staff
- Não existe comando nem sistema de sorteio no código; datas de sorteios e eventos são anúncios da staff.
- A data de início das Eras e o catálogo de cosméticos novos: veja changelog.
- Pagamento aprovado e Kitsune não chegou, pedido de reembolso, perda de Kitsune ou doação errada: abra um tíquete.
- Valores atuais de ajustes (XP, prêmios, metas) podem diferir do padrão; a staff confirma.
