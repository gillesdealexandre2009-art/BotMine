<!-- fontes: config.py (AJUSTES, constantes), cogs/economia.py, mines.py, quiz.py, missoes.py, vida.py, bump.py, xp.py, pings.py, convites.py, feedback.py, casamento.py, figurinhas.py, negociacoes.py, utils/jogos.py, utils/missoes.py, utils/figurinhas.py, utils/negociacoes.py, database/economia.py, textos.py (changelog), addon/vulpus_bp/scripts/config.js -->
# Caudas: a moeda da VULPUS

- Nome: Caudas (singular Cauda), emoji 🦊. O saldo e o XP são um só: valem no Discord e no Minecraft (o jogo manda a diferença pela ponte; precisa de conta ligada com `/minecraft vincular`).
- Caudas não dão vantagem em combate nem pay-to-win. Servem para jogos, dupla de toca, figurinhas, loja e custos do jogo.
- Valores abaixo são o padrão. Os do Discord são "ajustes" que a staff muda com `/ajustes`; os do jogo vêm da configuração do addon (a staff muda no painel do jogo).
- Dia = dia de Brasília (vira à meia-noite).

## Ganhar no Discord
- `/daily`: 100 Caudas no 1º dia, +10 por dia seguido, até o 7º dia: 100, 110, 120, 130, 140, 150, 160 (160 do 7º dia em diante). Faltou um dia = sequência volta a 1. Bônus Kitsune no daily: padrão 0% (a staff pode ligar).
- Pings no daily: cada ping ligado soma +10 Caudas e +10 XP (padrão), e acumula. Há 10 pings, então até +100 Caudas e +100 XP por daily. Vale uma vez por dia no daily do Discord e outra na diária do Minecraft. Ligue no canal de pings.
- Drop no chat: aparece um botão "Pegar!" no chat principal com 30 a 80 Caudas. O primeiro membro que clicar leva; vale 2 minutos, depois a Kiza "pega". Regras: no máximo 3 drops por dia, entre 10h e 23h (Brasília), com pelo menos 1 h entre drops, só se o chat teve gente falando nos últimos 10 min; chance de ~1/30 por minuto.
- Sábado da Raposa: aos sábados o valor do drop é x2, o limite diário x2, o intervalo cai à metade e a chance dobra (multiplicador padrão 2; a staff pode mudar ou desligar).
- Pergunta do dia: postada às 19h (Brasília) no chat, num tópico. Quem responde no tópico ganha 50 Caudas, só a primeira resposta de cada pessoa. A Kiza reage com 🦊.
- Bump: quem dá `/bump` do DISBOARD ganha 30 Caudas e 1,5x XP por 2 h. O bump vale também +1 na fidelidade. Disboard libera a cada 2 h.
- Subir de nível: cada nível novo paga nível x 25 Caudas (nível 10 = 250). Cada nível paga uma vez só.
- Aniversário: 200 Caudas de presente no dia (só quem marcou com `/aniversario definir`).
- Missões diárias (`/missoes`): 3 por dia, 25 Caudas cada. Completar as 3 dá bônus de 50 (2x). Máximo 125 por dia. O pagamento sai quando você abre `/missoes` depois de cumprir. Catálogo: conversar 20 mensagens, conversar 50, responder 5 mensagens de outras pessoas, reagir a 6 mensagens, acertar 1 `/quiz`, vencer 1 `/forca`. Mensagem só conta com 4+ caracteres e 8 s depois da anterior.
- Quiz (`/quiz`): 15 Caudas por acerto, até 5 acertos pagos por dia (teto 75). Passou do limite, acerta mas não ganha.
- Forca (`/forca`): 20 Caudas por vitória, até 3 vitórias pagas por dia (teto 60).
- Convide um amigo (`/convidar`): quando o amigo (conta com mais de 7 dias) fica 24 h no servidor, liga a conta do Minecraft e chega ao nível 3, em até 14 dias da entrada: você ganha 150 e ele 75. Teto: 10 convites premiados por mês para quem convida. Cada amigo rende uma vez.
- Feedback: mandar feedback no painel e avaliar o servidor no DISBOARD rende um código de 1.000 Caudas (um por pessoa, para sempre). O código é liberado pela staff num tíquete "Receber feedback saldo" (abra o tíquete depois de enviar o feedback). Vale 90 dias, 1 uso, só do dono. Resgate com `/resgatar` ou no menu do jogo. Exige conta do Minecraft ligada. Novo feedback só depois de 30 dias.
- Códigos de resgate: a staff também cria códigos avulsos (`/codigo criar`) com valor, usos e validade. 5 tentativas erradas em 10 min bloqueiam por 10 min.
- Staff pode dar ou tirar Caudas (`/economia-admin dar|tirar`); tirar nunca deixa negativo.

## Ganhar no Minecraft (padrão do addon; staff muda no painel do jogo)
- Tempo ativo: 5 Caudas a cada 10 minutos ativos (andando; parado/AFK não conta).
- Diária do jogo (`/vulpus:diaria`): 25 Caudas + 5 por dia seguido, até +35 (7 dias de bônus): de 25 a 60. Dá +10 XP junto. Quem está "Procurado" ganha +10%, +20% ou +30% do prêmio da diária (faixas de recompensa na cabeça de 500, 2.000 e 10.000 Caudas).
- Boas-vindas a quem chega pela 1ª vez: os 3 primeiros que cumprimentam no chat ganham 5 Caudas (até 3 cumprimentos por dia cada; só para quem joga há mais de 1 dia).
- Loja do jogo: vender itens à Loja rende, com limite de 300 Caudas por dia por pessoa. A Loja só aceita estoque limitado por item.
- Leilão: vender entre jogadores (ver gastos para as taxas).

## Gastar e perder Caudas
- `/mines jogar`: aposta de 10 a 500 Caudas (padrão). Veja "Mines" abaixo.
- `/casamento pedir`: 2.000 Caudas (padrão). O valor fica em custódia: se a pessoa recusar, o pedido expirar (24 h, padrão) ou você cancelar, volta tudo. Se ela aceitar, o valor é gasto e vocês viram "dupla de toca" (título de brincadeira, aparece no perfil). `/casamento divorciar` desfaz de graça.
- `/figurinha abrir`: 150 Caudas por pacotinho (padrão). O 1º pacotinho do dia é grátis.
- `/pagar membro valor`: transferência, sem taxa, de 1 a 5.000 por pagamento (padrão), cooldown 10 s. Só para membros; não para bots nem para si. Não há limite diário de pagamentos.
- Voltar (teleporte da última morte, no jogo): 1.000 Caudas, cobradas só quando o teleporte acontece. Staff não paga.
- Leilão do jogo: taxa de anúncio 1% e de venda 5% (padrão). Até 5 anúncios por jogador, 48 h cada.
- Clã no jogo: criar clã 500 Caudas; casa do clã 250; mover a base 500 (+60% a cada mudança, recarga de 24 h). Valores padrão do addon.
- Loja decorativa (só Kitsunes, no jogo): 34 blocos de enfeite comprados com Caudas. A loja só vende e não recompra.
- Kitsune e doações são em reais por PIX, não em Caudas (veja xp_kitsune_eventos).

## Mines (resumo para jogadores)
- Grade 4x4 (16 casas); você escolhe de 1 a 8 minas (padrão 3). Revele casas: cada "estrela" aumenta o multiplicador; pisar numa mina perde a aposta inteira.
- Botão "Resgatar" paga aposta x multiplicador (arredondado para baixo). Resgatar sem ter revelado nada devolve a aposta. Achar todas as casas seguras = jogo perfeito, paga na hora.
- Multiplicador = 0,97 / chance de acertar todas as casas até ali (margem da casa 3%). Exemplos: 1 mina: 1,03x, 1,11x, 1,19x, 1,41x para 1, 2, 3, 5 casas; 3 minas: 1,19x, 1,49x, 1,90x, 3,29x; 8 minas: 1,94x, 4,16x, 9,70x, 75,66x.
- Sem tempo: 5 minutos parado = resgate automático do que já tinha. Sem nenhuma jogada, devolve a aposta. Reinício do bot devolve apostas pendentes. Só um jogo por vez; cooldown 30 s; aposta precisa estar entre o mínimo e o máximo.
- É jogo de sorte com moeda virtual, sem valor real.

## Figurinhas (coleção)
- 2 cartas hoje: #01 Kiza Sonolenta (comum) e #02 Creeper Tímido (rara). Chance: 78% comum, 22% rara (peso).
- Abrir: `/figurinha abrir` (150 Caudas; 1 grátis por dia). Repetida só aumenta a quantidade (x2, x3), sem devolução de Caudas.
- `/figurinha album [membro]` mostra o progresso; `/figurinha ver carta` mostra a arte. Cooldown 5 s em todos. Não há troca de figurinhas.

## Perfil, mural e vitrine
- `/perfil`: cartão em imagem com saldo, nível, XP, sequência do daily, dupla de toca e dados PvP/duelos. Grátis.
- Pérolas (mural): mensagem que recebe 3 reações ⭐ (padrão, sem contar a do autor nem bots) vai para o canal de pérolas.
- Vitrine: painéis fixos do servidor (infos, Kitsune, lore, comandos, dúvidas, changelog, pings). Não envolve Caudas.
- Canal #negociações: fórum de anúncios para vender, comprar ou trocar, com preço em Caudas ou o que aceita em troca. A Kiza não guarda Caudas nem itens; o negócio é feito no jogo (Leilão, Loja ou troca direta). Até 3 anúncios abertos por pessoa, 5 min entre anúncios, anúncio parado há 14 dias é arquivado, botão "Fechar negócio". Nunca pague antes; a staff nunca pede itens ou senhas.

## Não documentado / falar com a staff
- Valores reais do servidor podem ter sido mudados em `/ajustes`; a staff confirma o atual.
- Preços da Loja do jogo, itens e estoque: veja a documentação do jogo.
- Pagamento errado, saldo faltando ou golpe com Caudas: abra um tíquete.
- Compra com dinheiro real (Kitsune, doação) não gera Caudas.
