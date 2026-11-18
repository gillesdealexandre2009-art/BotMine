<!-- fontes: textos.py (DM_BEM_VINDO_*, BOAS_VINDAS_*, VINCULO_*, DUVIDAS_CAMPOS, KITSUNE_PERDA_*), textos_admin.py, config.py, cogs/cerebro.py, utils/humor.py, README.md, PROGRESSO.md, cogs_minecraft/README.md, addon/README.md, docs/REENGAJAMENTO_KIZA.md, SiteMine/src/paginas/*, site_api/*.py -->
# FAQ de detalhes (P: / R:)

## Entrar e vincular

P: Em que aparelhos dá para jogar?
R: Minecraft Bedrock: celular, console e Windows. Não é Java.
Fonte: textos.py (DUVIDAS_CAMPOS), site como-entrar.

P: Como entro no servidor, no celular, console ou PC?
R: Minecraft, Jogar, Servidores, Adicionar servidor. Nome: Vulpus; endereço plus-01.bedhosting.com.br; porta 27151. Alternativo: vulpus.bedrock.net.br porta 27151. Toque em Salvar e depois no servidor. No site, o botão "Abrir no Minecraft" preenche tudo (celular e Windows). O texto da DM de boas-vindas fala só de "celular, console ou Windows" com os mesmos passos.
Fonte: textos.py (DM_BEM_VINDO_PASSOS), config.py (MC_SERVIDORES), site /entrar e /como-entrar.

P: Onde vejo o IP?
R: No canal ip-e-porta do Discord (painel com os dois endereços, passo a passo e quem está online agora, atualizado sozinho) e nas páginas /entrar e /como-entrar do site.
Fonte: README.md seção 8, site.

P: Como vinculo minha conta?
R: Na primeira entrada no jogo a tela fica preta com um código de 6 letras (vale 15 min). No Discord use /minecraft vincular e digite o código (ou o botão Vincular conta no canal log-in). Uma conta do jogo por pessoa e uma pessoa por conta. 5 códigos errados em 10 min bloqueiam por um tempo. /minecraft conta mostra a conta ligada.
Fonte: README.md seção 8, cogs_minecraft/README.md, textos.py.

P: Por que preciso vincular?
R: Para Caudas, XP e conversa serem os mesmos no Discord e no jogo. Sem vínculo o jogo não sabe quem você é e a tela fica preta. A primeira soma junta (soma) o que você tinha dos dois lados.
Fonte: site como-entrar, cogs_minecraft/README.md.

P: Travei no passo do código, e agora?
R: Veja o canal log-in (botão com o ponto de interrogação) ou pergunte à equipe no servidor; se não resolver, ticket.
Fonte: textos.py (DM_BEM_VINDO_DICAS).

P: Se eu desvincular perco meu saldo e XP?
R: Não. Desvincular (feito pela staff) só tira a ligação; saldo e XP ficam no Discord e fica um registro no histórico.
Fonte: cogs_minecraft/README.md.

P: O que o bot manda quando entro no Discord?
R: Boas-vindas no canal (leia as regras e clique em "Li e aceito"; vincule a conta; abra o menu no jogo e siga as missões dos Primeiros passos) e uma DM da Kiza com o passo a passo; a DM não é reenviada.
Fonte: textos.py (BOAS_VINDAS_DESC, DM_BEM_VINDO_*).

## Ajuda, bug, denúncia

P: Onde peço ajuda?
R: Abra um ticket no canal de tickets do Discord (categorias: Dúvida, Denúncia, Parceria, Outro, Solicitar rank; 1 aberto por pessoa por categoria). No site também: "Como falo com a staff? Abra um ticket no Discord".
Fonte: README.md seção 6, site como-entrar.

P: Onde reporto bug?
R: Ticket no Discord. Nos textos da Kiza: "Problema, bug ou denúncia: ticket no Discord ou /vulpus:denunciar no jogo". Não há canal de bug separado nos arquivos lidos.
Fonte: cogs/cerebro.py (SERVIDOR_MC).

P: Como denuncio alguém?
R: No Discord, ticket de Denúncia. No jogo, /vulpus:denunciar. A denúncia do jogo vira incidente para a staff investigar (informação para investigar, nunca prova nem punição automática); o denunciante recebe "registrada" e depois "analisada", sem o resultado. Limite padrão de 5 denúncias por hora e 60 s entre elas.
Fonte: README.md seção 5.2.

P: Fui punido injustamente, e agora?
R: Abra um ticket e explique com calma; a staff revisa. No site, Minha conta mostra seu histórico de moderação com motivo.
Fonte: textos.py (DUVIDAS_CAMPOS), site conta.

## Talentos, habilidades e níveis

P: Como vejo e gasto meus talentos?
R: Só no site, página Habilidades (/habilidades), entrando com Discord e com a conta do jogo vinculada. Sem login só dá para olhar a árvore. Os pontos vêm dos níveis das habilidades; o gasto chega no jogo sozinho.
Fonte: site habilidades, cogs/cerebro.py.

P: Quanto tempo leva para os pontos chegarem no jogo?
R: Em até 1 minuto (o servidor manda sincronizar a cada minuto). Se os pontos não aparecem no site, é preciso vincular e jogar um pouco.
Fonte: cogs/cerebro.py (SERVIDOR_MC), site habilidades, config (status a cada minuto).

P: Como ganho ponto de talento?
R: 1 ponto por nível de habilidade (Mineração, Lenhador, Fazendeiro, Combate, PvP) e +1 extra no nível 10 de cada uma. Valem os maiores níveis já alcançados; morrer não tira talento. Nada se compra.
Fonte: site_api/talentos.py, site habilidades.

P: Posso refazer minhas escolhas?
R: Sim, "Redistribuir" devolve todos os pontos, grátis, uma vez a cada 7 dias. Confirmar só adiciona; para tirar um talento já confirmado é preciso redistribuir.
Fonte: site_api/talentos.py.

P: Como libero VeinMiner, Tree Capitator e colheita em área?
R: Na árvore, 2 pontos cada. VeinMiner: agachado com picareta. Tree Capitator: agachado com machado. Colheita em área: agachado com enxada (colhe e replanta). Dá para desligar no jogo. O tamanho cresce com o nível da habilidade.
Fonte: site_api/talentos.py.

P: Como subo habilidades?
R: Fazendo a atividade no jogo (minério, tronco, planta madura, monstro). Há teto por minuto e bloco colocado por você não conta. No jogo: Menu, Atividades, Habilidades.
Fonte: cogs/cerebro.py (SERVIDOR_MC).

P: Como vejo meu nível e rank?
R: Discord: /rank (seu) e /ranking (top). Jogo: /vulpus:nivel ou Perfil, Nível e ranks. Site: Minha conta. Ranks: Filhote (0), Raposinha (5), Raposa Andarilha (10), Raposa Lunar (15), Raposa de Nove Caudas (20). Subir de nível dá nível x 25 Caudas (nível 10 = 250).
Fonte: textos.py (DUVIDAS_CAMPOS), addon/README.md.

P: Como o XP funciona?
R: Discord: 15 a 25 de XP por mensagem a cada 60 s (valores do README original; o jogo também soma, então cada mensagem rende menos). Jogo: 3 de XP por minuto ativo (andando, AFK não conta) e 15 na diária. Subir do nível n para n+1 custa 5n²+50n+100 XP. Kitsune ganha 2x XP no Discord (ajuste kitsune_xp_pct = 100); quem dá /bump ganha 1,5x por 2 h; os bônus não somam, vale o maior. Segundo o README do addon, no jogo o selo Kitsune não multiplica XP.
Fonte: README.md seção 6, addon/README.md, config.py, textos.py.

P: Como vejo o ranking?
R: Site, página Rankings (nível, tempo de jogo, maior sessão, tempo em call, duelos ELO, kills PvP; top 25; atualiza a cada minuto). Discord: /ranking. Quem deixou o perfil privado não aparece. No jogo, duelos rankeados têm ELO e divisões; o ranking de duelos da temporada aparece após 5 partidas de colocação.
Fonte: site rankings, site conta, site_api/comunidade.py.

P: Como deixo meu perfil privado?
R: Site, Minha conta, Privacidade, desligue "Perfil público". Você some dos rankings, busca, perfil público e lista de quem está online. Punições, Caudas e dados da conta nunca são públicos.
Fonte: site conta, site_api/comunidade.py.

## Caudas

P: Como ganho Caudas?
R: /daily todo dia (100 + 10 por dia de sequência, até 7 dias; /daily e diária do Minecraft são separados), pergunta do dia, drops do chat (o primeiro a clicar leva; sábado em dobro), missões, bump, subir de nível, no aniversário, jogando (AFK não conta), quests da Yuki no jogo, convites (amigo chega ao nível 3 com conta vinculada, os dois ganham). Pings ligados dão +10 Caudas e +10 XP cada, por ping, no daily.
Fonte: textos.py, utils/humor.py, config.py (daily_*), site plataforma.

P: Para que servem as Caudas?
R: Figurinhas, blocos da loja decorativa Kitsune, jogos (Mines, quiz, forca), união de toca, clãs, leilão, pets no jogo. Nada que dê vantagem de poder. /saldo mostra, /pagar transfere (até 5000 por vez).
Fonte: site plataforma, README.md, textos.py.

P: Como funcionam as figurinhas?
R: /figurinha abrir no Discord, 1 grátis por dia, paga só com Caudas, sem caixa-surpresa paga. Raridades abertas: Comum e Rara; Épica e Lendária em breve. Álbum no site (/colecao).
Fonte: site colecao.

## Kitsune e doações

P: Como viro Kitsune?
R: Compra por PIX com /kitsune (ou botão do canal seja-um-kitsune): R$ 15 por mês, 1, 3, 6 ou 12 meses (cada mês = 30 dias; o prazo soma ao que você já tem). O selo é liberado dentro do jogo e o cargo vem sozinho depois do vínculo. Boost do Discord não dá Kitsune. Pode haver brinde ou tempo limitado a critério do dono. Vídeo de sucesso na Central de Divulgação (3.000 visualizações em 30 dias) pode dar 7 dias de Kitsune.
Fonte: textos.py, README.md 8.1 e 8.2.

P: Kitsune dá vantagem no jogo?
R: Não: selo, cargo, 2x XP no Discord, espaços exclusivos (Toca Kitsune), cores de nome e tag do clã, loja decorativa, votações exclusivas. Nunca item, poder ou caixa-surpresa paga.
Fonte: site kitsune e como-entrar.

P: Banido perde o Kitsune?
R: Depende. Banido com provas por quebrar as regras: perde o Kitsune, sem revogação e sem devolução do valor. Sem provas: não perde. Kitsune ou doação não dão imunidade.
Fonte: textos.py (KITSUNE_PERDA_*).

P: Qual a política de doação / Pix?
R: /doar valor: a partir de R$ 5 até R$ 500, para uma meta, para a caixinha geral, com recado ou anônima; aparece no mural do canal de doações. Doação não dá vantagem no jogo (só cargo opcional Apoiador). PIX via Mercado Pago, QR e copia-e-cola só para você, vale 30 min; pagamento confirmado chega automaticamente. Reembolso: não há regra de reembolso nos arquivos lidos (apenas o caso de ban com provas acima); falar com a staff.
Fonte: README.md 8.1, textos.py.

## Kiza

P: O que é a Kiza?
R: Kiza Misuchi, bot-mascote da VULPUS: uma kitsune que nasceu com uma cauda só e ganhou forma humana (corpo da Hayase Nagatoro, de Ijiranaide, Nagatoro-san). Admite ser IA/bot se perguntarem. Lore: página /kiza e canal de lore (capítulo novo todo mês).
Fonte: cogs/cerebro.py, site kiza e creditos, README.md 7.1.

P: Quem pode conversar com a Kiza?
R: Só quem é Kitsune e o dono do servidor. Para falar com ela: mencionar, responder a uma mensagem dela, ou dizer "Kiza" no canal principal de chat. Não-Kitsune recebe uma frase pronta (sem IA) e, no máximo a cada 30 min por pessoa, um aviso de que a conversa de verdade é para Kitsunes (/kitsune).
Fonte: cogs/cerebro.py (pode_conversar, _foi_chamada, _nao_kitsune).

P: Quais os limites diários dela?
R: Padrões em /ajustes: 300 respostas por dia no servidor (cerebro_max_dia), 20 por pessoa por dia (cerebro_max_pessoa) e teto de gasto de US$ 0,30 por dia (cerebro_orcamento_dia = 30 centavos). Passou do limite: responde com frase pronta quando chamada direto. Também há 8 s de espera entre respostas à mesma pessoa, 30 s por canal quando só chamam pelo nome, 3 chamadas simultâneas, até 4 balões por resposta e 10 mensagens de contexto do canal. Se a API estiver em pausa (limite ou sem créditos), ela cai nas frases prontas. A staff pode ligar/desligar (cerebro) e mudar esses números.
Fonte: config.py, cogs/cerebro.py.

P: O que a Kiza lembra sobre mim?
R: Só fatos duradouros que você mesmo contou sobre você (apelido, gosto, pet, jogo favorito, o que está construindo). Guarda no máximo 15 por pessoa; fato parecido substitui o antigo; 3 a 160 caracteres; não guarda números longos, e-mail, links, senha, CPF, endereço. Máximo 1 fato novo por resposta. Nada de dados sensíveis.
Fonte: cogs/cerebro.py, database/comunidade.py.

P: Como vejo ou apago o que ela lembra?
R: /memoria ver mostra (só para você). /memoria esquecer apaga tudo com dupla confirmação e não dá para desfazer.
Fonte: cogs/cerebro.py.

P: A Kiza pode me dar Caudas, cargo ou punir?
R: Não. Ela só conversa e não promete Caudas, cargos ou punições.
Fonte: cogs/cerebro.py (PERSONA).

P: A Kiza fala de coisas adultas ou faz trabalho de escola?
R: Há menores no servidor: nada romântico/sexual, ela desvia. Trabalho enorme ela recusa na brincadeira; dica curta ela dá. Quem foi grosso fica 15 min com ela mais seca.
Fonte: cogs/cerebro.py.

P: A Kiza me manda DM do nada?
R: Pode: após 10 dias sem falar no Discord nem jogar (conta ligada) ela manda DM de reengajamento (até 10 mensagens próprias por ciclo, 9h às 22h de Brasília; "para de me mandar" desliga para sempre). Hoje vale para todos os membros dentro do teto de gasto (ajuste saudade_so_kitsune = 0).
Fonte: docs/REENGAJAMENTO_KIZA.md, config.py.

## Jogo (resumo útil)

P: Como abro o menu no jogo?
R: Item especial do inventário (item da raposa) ou /vulpus:menu; se perder, /vulpus:item. Ao entrar você cai no lobby; o portal de saída leva ao mundo.
Fonte: addon/README.md, cogs/cerebro.py.

P: O chat do jogo aparece no Discord?
R: Sim, no canal chat-bridge, e o que se escreve ali vai para o jogo. Jogador não-Kitsune aparece com foto cinza; Kitsune com a foto do Discord. Mensagens no jogo saem como "selo [nível] Nome » mensagem".
Fonte: README.md seção 8, addon/README.md.

P: Como viro Helper?
R: Acompanhe /fidelidade: bumps (meta 10), boas-vindas, denúncias aprovadas (2), publicações (5), nível de XP (5) e dias no servidor (30). Quando bater tudo, abra ticket "Solicitar rank". Metas padrão, a staff pode mudar.
Fonte: README.md seção 7, textos.py.

P: Como mudo a cor do meu nome?
R: No canal de cargos, menu Cores. Algumas cores exigem nível (Pêssego 3, Melancia 5, Lavanda 8, Nebulosa 10, Menta 12, Moon 15, Cereja 18, Sun 20, Rubi 25, Aurora 30, Âmbar 35, Galáxia 40, Nove Caudas 50); Oceano, Selva, Morango e Manteiga são livres.
Fonte: textos.py (DUVIDAS_CAMPOS), utils/humor.py.

## Não documentado / falar com a staff
- Console: passos específicos além do padrão Bedrock.
- Política de reembolso de PIX fora do caso de ban com provas.
- Valores atuais de XP por mensagem (README antigo diz 15 a 25 a cada 60 s, mas o ajuste pode ter mudado e o jogo divide o XP).
- Bônus de Kitsune no daily: README antigo fala em +10%, mas o padrão de config é 0% (kitsune_daily_pct); XP 2x vale no Discord.
- Qualquer pergunta sobre punição, banimento específico, parceria ou pedido de rank: ticket.
