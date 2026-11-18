<!-- fontes: config.py (MC_SITE_URL, PAINEL_URL_PADRAO, MC_SERVIDORES), SiteMine/src/paginas/*.html (home, inicio, entrar, como-entrar, habilidades, rankings, mural, colecao, kitsune, jogador, comunidade, conta, creditos, plataforma, kiza), SiteMine/data/kitsune.json, site_api/__init__.py, site_api/comunidade.py, site_api/talentos.py, cogs/cerebro.py (SERVIDOR_MC) -->
# Site da VULPUS

## Endereços
- Site: https://site-production-f47b.up.railway.app (config MC_SITE_URL; pode mudar por variável de ambiente).
- API/login do site (rodam dentro do bot): https://botmine-production-70b0.up.railway.app (PAINEL_URL_PADRAO). O membro raramente usa esse endereço direto: /painel só redireciona para a página Minha conta do site (/conta/).
- IP e porta do servidor de Minecraft (config MC_SERVIDORES, também mostrados no site e no canal ip-e-porta do Discord):
  - Principal: plus-01.bedhosting.com.br porta 27151
  - Alternativo: vulpus.bedrock.net.br porta 27151
- A página de IP/porta do site tem "Copiar endereço" e "Abrir no Minecraft" (preenche o servidor sozinho; no celular e no Windows).

## Princípio do site (texto da home)
- "A Vulpus é um servidor com plataforma própria, uma IA que lembra de cada jogador e uma regra que não se dobra: nada que dá vantagem se compra."
- "Aqui, ninguém compra vantagem." Apoio dá estilo e reconhecimento no Discord; poder dentro do jogo, nunca.
- Minecraft Bedrock, Brasil: celular, console e Windows.

## Páginas (rotas) e o que fazem
- **/parceiros/**: as Mega Parcerias ativas. **/seja-parceiro/**: como fazer parceria. **/parceiros/portal/**: Portal do parceiro (pedido em etapas, rascunho salvo). **/pagina/editar/**: editor de página personalizada (parceiros e Kitsunes). **/p/?u=nome**: página personalizada pública. Detalhes em PARCERIAS.
- Início (/): apresentação, endereço com Copiar, "agora na toca", top de Nível e Duelos, vitrine, 4 passos para entrar, mural resumido.
- Home / Meu painel (/home/): "Bem-vindo à toca. Tudo do servidor num lugar só": cartões para Talentos, Comunidade, Rankings, Mural, Minha conta, Como entrar.
- Entrar (/entrar/): abre o Minecraft já com o servidor principal (IP + porta). Se nada abrir: Jogar, Servidores, Adicionar servidor. Lembra que na primeira vez a tela fica preta com um código: /minecraft vincular no Discord.
- Como entrar (/como-entrar/): endereço principal e alternativo, passo a passo e FAQ (texto abaixo).
- Habilidades (/habilidades/): Árvore de Talentos (seção própria abaixo). É o único lugar onde se gastam pontos de talento.
- Rankings (/rankings/): "Rankings da toca. Quem mais se destaca na Vulpus. Atualiza sozinho a cada minuto. Quem deixou o perfil privado não aparece." Tipos (API): Nível (XP), Tempo de jogo, Maior sessão, Tempo em call, Duelos (ELO), Kills PvP. Top 25 por ranking, cache de 60 s. Kitsune tem raposa ao lado do nome; jogador sem conta ligada aparece só pelo nick.
- Mural (/mural/): "Tudo o que mudou no servidor e na Kiza, e as transparências da equipe sobre decisões importantes." Abas: Tudo, Minecraft, Kiza, Transparência. A API entrega até 8 novidades do jogo, 6 versões do bot e 10 transparências (título, categoria, situação, contexto, decisão, justificativa, referências, data).
- Coleção (/colecao/): álbum de figurinhas (seção abaixo).
- Kitsune (/kitsune/): programa de apoio, plano e vitrine de cores (seção abaixo).
- Comunidade (/comunidade/): "A toca está viva." Números ao vivo: no servidor agora, membros no Discord, contas do jogo ligadas, jogadores que já passaram pela toca; busca de perfis; top de Nível, Duelos e Kills PvP; enquetes; novidades. Visitante sem login vê o convite para entrar com Discord.
- Jogador (/jogador/): perfil público de um jogador (seção abaixo).
- Minha conta (/conta/): painel pessoal, exige login com Discord (seção abaixo).
- Plataforma (/plataforma/): "Discord e jogo, uma coisa só." Explica ponte de chat, Caudas, níveis, missões, clãs, segurança e o "caminho" (já aceso x no horizonte).
- Kiza (/kiza/): página da mascote (seção abaixo).
- Créditos (/creditos/): autoria das imagens (seção abaixo).

## Texto real de Como entrar
- "Quatro passos até a toca. A Vulpus roda no Minecraft Bedrock: celular, console e Windows. Você precisa do Discord para pegar o endereço e vincular sua conta."
- Passos: 1) Entre no Discord: aceite as regras e o resto da toca se abre; ali ficam endereço, tickets e a Kiza. 2) Pegue o endereço: IP e porta estão na página e no canal ip-e-porta, que também mostra quem está online. 3) Adicione no jogo: Jogar, Servidores, Adicionar servidor; cole nome, endereço e porta. 4) Vincule a conta: na primeira entrada a tela fica preta com um código; no Discord digite /minecraft vincular e o código. "Sem o vínculo, o jogo não sabe quem você é: Caudas, XP e conversa só valem nos dois lugares depois dele."
- FAQ do site:
  - Aparelhos? Minecraft Bedrock: celular, console e Windows.
  - Ser Kitsune dá vantagem no jogo? Não. Dá selo, cargo e espaços exclusivos no Discord; "A vantagem no jogo é de quem joga."
  - Por que vincular? Para Caudas, XP e conversa serem os mesmos no Discord e no servidor.
  - Pagamento? Por PIX, direto no Discord com /kitsune ou /doar. Confirmado o pagamento, tudo chega automaticamente.
  - O que a Kiza guarda sobre mim? Só fatos duradouros que você mesmo contar, como apelido ou nome do pet. Nada de dados sensíveis. /memoria esquecer apaga tudo.
  - Como falar com a staff? Abra um ticket no Discord; a equipe responde por lá.

## Login com Discord
- Botão "Entrar com Discord" (também em Minha conta e Habilidades). Usa OAuth do Discord só com o escopo identify: o site recebe nome e foto. "Nada de e-mail, nada de mensagens."
- Sessão: token no navegador do site (sem cookie), validade 7 dias; "Sair de todos os aparelhos" encerra todas. Limite de pedidos por IP (erro "muitos pedidos": esperar um minuto).
- Sem login: todas as páginas públicas, perfis e a árvore inteira. Com login: Minha conta, gastar talentos, votar em enquetes (só Kitsune).

## Minha conta (/conta/)
- "Sua trajetória na Vulpus": nome e foto, Caudas, dias seguidos no daily, nível, rank, XP e quanto falta para o próximo nível, tempo no servidor e cargos do Discord (até 12), nível de equipe (Membro, Helper, Staff ou Admin).
- Minecraft: nick ligado, tempo de jogo total e maior sessão. Sem vínculo, a página manda usar /minecraft vincular.
- Duelos e PvP: divisão, ELO, vitórias/derrotas, kills e mortes PvP. Texto da página: o ranking da temporada aparece depois das 5 partidas de colocação.
- Histórico de moderação: avisos, exílios e outras medidas aplicadas à própria conta, com motivo. "Para contestar uma decisão, abra um ticket no Discord e peça a revisão." Restrição ativa (suspensão, ban, exílio) aparece com motivo e prazo.
- Privacidade: chave "Perfil público". Desligada, a pessoa some dos rankings, da busca, do perfil público e da lista de quem está online. Punições, Caudas e dados da conta nunca são públicos.
- Botões: Meu painel, Sair, Sair de todos os aparelhos.

## Perfil público (/jogador/)
- Link por id ou nick, botão "Copiar link do perfil". Busca: mínimo 2 letras, até 10 resultados.
- Mostra: nível, rank, XP, selo Kitsune, cargo de equipe (Helper, Staff, Admin), desde quando está no Discord, tempo em call, tempo de jogo total e maior sessão, duelos (divisão, ELO, V/D), kills e mortes PvP e a posição nos rankings.

## Árvore de Talentos (/habilidades/)
- Texto: "Só aqui no site, e chega no jogo sozinho." Gaste pontos para liberar VeinMiner, Tree Capitator e colheita em área e ganhar bônus. "Ponto só vem de jogar: nada se compra." "A árvore inteira custa bem mais do que dá para juntar."
- Requisitos: login com Discord para escolher (sem login só se olha) e conta do Minecraft vinculada. No jogo, o menu tem "Vincular conta"; depois de jogar um pouco os pontos aparecem no site. O bot diz que os pontos chegam ao jogo em até 1 minuto (prompt da Kiza).
- Pontos: 1 por nível de habilidade (níveis 1 a 10) e +1 extra no nível 10 de cada uma. Habilidades: Mineração, Lenhador, Fazendeiro, Combate e PvP. Máximo possível: 55 pontos; a árvore inteira custa 138. Vale o maior nível já alcançado: "morrer não tira talento".
- Pontos de habilidade por nível (0 a 10): 0, 60, 180, 400, 700, 1100, 1600, 2300, 3200, 4300, 5600.
- Fluxo: monte um rascunho (+ Adicionar nível / - Tirar), clique "Confirmar talentos". Confirmado só adiciona; para tirar é preciso Redistribuir.
- Redistribuir: devolve todos os pontos; grátis, uma vez a cada 7 dias.
- Ramos e talentos (custo por nível em pontos; max níveis):
  - Mineração: VeinMiner (2; agachado com picareta quebra o veio todo; 6 blocos, cresce até 48 com o nível de Mineração; dá para desligar no jogo); Olho de Garimpeiro (1/2/3; +10/20/30% de pontos de Mineração); Veio Profundo (2/3/4; requer VeinMiner; +4/8/12 blocos); Pepita da Sorte (2/3/4; requer Olho nível 2; 3/6/9% de chance de 1 minério a mais, sem Toque de Seda); Ritmo de Picareta (5; requer Veio Profundo 2 e Olho 1; 12 minérios em 30 s dão Pressa I por 20 s).
  - Lenhador: Tree Capitator (2; agachado com machado derruba a árvore; 24 troncos, até 96; casa de tronco nunca cai); Mão de Lenhador (1/2/3; +10/20/30%); Copa Inteira (2/3/4; requer Capitator; +16/32/48 troncos); Replantio (3/4; requer Capitator e Mão 1; 50/100% de a muda voltar); Ritmo de Machado (5; requer Copa 2 e Mão 1; 24 troncos em 30 s dão Pressa I por 20 s).
  - Fazendeiro: Colheita em Área (2; agachado com enxada colhe maduras e replanta; 3x3, no nível 6 de Fazendeiro vira 5x5); Dedo Verde (1/2/3; +10/20/30%); Colheita Farta (2/3/4; requer Dedo Verde 1; 5/10/15% de colher 1 a mais); Adubo Natural (3/4; requer Colheita em Área; 15/30% de a planta replantada nascer crescida); Foice Larga (5; requer Adubo 1 e Farta 1; +1 de raio: 3x3 vira 5x5, 5x5 vira 7x7).
  - Combate: Instinto de Caça (1/2/3; +10/20/30% de pontos de Combate); Essência (2/3; requer Instinto 1; +1/+2 orbes de XP por monstro); Couro Grosso (1/2/3; requer Instinto 1; menos 1/2/3 pontos de Combate perdidos ao morrer; nível 3: morrer para monstro não tira nada); Fôlego de Caçador (5; requer Essência 1 e Couro 1; 8 monstros em 40 s dão Regeneração I por 8 s).
  - Toca (vale para tudo): Embalo (2/4/6; ações seguidas aquecem até +4/8/12% de pontos; esquenta em 20 ações; esfria se parar mais de 8 s); Primeiro Raio do Dia (3/4; os primeiros 150/300 pontos de habilidade do dia valem em dobro); Raposa Sábia (8; requer Embalo 2 e Primeiro Raio 1; +5% de pontos em todas as habilidades).

## Coleção (/colecao/)
- "Um pacote por dia. O álbum é seu." Abra uma figurinha grátis por dia com /figurinha abrir no Discord; complete o álbum e vá atrás das raras. Ilustrações originais da Vulpus, pagas só com Caudas: "Não existe caixa-surpresa paga."
- Raridades: Comum (disponível), Rara (disponível), Épica e Lendária (em breve). Trocas entre membros: no horizonte.

## Kitsune (/kitsune/)
- "Apoie a toca. Ganhe estilo, não poder." Plano Kitsune: R$ 15 por mês; 1, 3, 6 ou 12 meses; PIX direto no Discord com /kitsune. Pagou, selo e cargo chegam sozinhos.
- Vem com: selo e cargo Kitsune dentro e fora do jogo; Toca Kitsune (chat e sala de voz só sua); votações exclusivas e mural dos Kitsunes; raposa ao lado do nome nos placares; cores para o nome e a tag do clã, e cores animadas a partir do nível 20; loja decorativa no Cantinho Kitsune com blocos pagos em Caudas.
- Nunca: vantagem no jogo, itens comprados ou caixa-surpresa paga.
- Doações: /doar aceita qualquer valor a partir de R$ 5, com metas públicas, mural de apoiadores e opção de doar anonimamente.
- Vitrine (data/kitsune.json): famílias de cores Lisas, Céu e noite, Fogo e terra, Água e gelo, Flores e natureza, Doces e pastéis, Magia e energia, Especiais; só visual.

## Comunidade ao vivo e enquetes
- Enquetes: qualquer visitante vê; votar pelo site exige login e selo Kitsune, um voto por pessoa (pode trocar até o fim); a mensagem da enquete no Discord é atualizada.

## Plataforma (resumo do texto)
- Ponte de chat Discord/jogo; Caudas ganhas no /daily, pergunta do dia, missões e drops do chat (sábado em dobro), gastas em figurinhas e blocos da loja decorativa; /convidar gera link pessoal (amigo no nível 3 com conta vinculada: os dois ganham Caudas).
- Níveis: 0 Filhote, 5 Raposinha, 10 Raposa Andarilha, 15 Raposa Lunar, 20 Raposa de Nove Caudas.
- Missões diárias (três, com bônus): conversar no servidor; acertar uma pergunta do /quiz; reagir a 6 mensagens. Também /quiz e /forca.
- Clãs: base, bandeira, histórico, guerras. Segurança: tickets, casos, automod, proteção contra raids; decisões importantes viram transparências no mural.
- No horizonte (ainda não existe): figurinhas épicas e lendárias, trocas entre membros, eventos sazonais e chefões.

## Página da Kiza (/kiza/)
- "Kiza Misuchi. Mascote e alma da toca. Conversa com quem é Kitsune, entende o contexto do chat, conhece o servidor de ponta a ponta para ajudar no Minecraft e guarda o que você contar, até você pedir para esquecer."
- Mostra humor atual, perguntas de exemplo (escritas pela equipe, não respostas reais da IA) e a lenda em 6 capítulos: a raposa de uma cauda só; a floresta de blocos; a toca Vulpus ("guardar gente"); as Caudas (cada história contada vira uma Cauda); as pérolas; o corpo novo (forma humana para socializar melhor, a Kiza sabe da mudança).
- Memória: "A memória é sua. A Kiza só guarda fatos duradouros que você mesmo contar. Nada de dados sensíveis." /memoria esquecer no Discord apaga tudo.

## Créditos (/creditos/)
- A Kiza usa o corpo da Hayase Nagatoro, de "Ijiranaide, Nagatoro-san" (Nanashi, Kodansha; anime do estúdio Telecom Animation Film). Direitos das imagens são dos titulares. Lista imagem por imagem (retratos, banners do Discord); algumas de artista não identificado. Corrigir crédito ou pedir remoção: equipe no Discord.

## Endpoints públicos (bot, prefixo /painel/api)
- Sem login: GET /publico/resumo, /publico/rankings?tipo=nivel|tempo|sessao|call|duelos|abates, /publico/jogador?id=|nick=, /publico/busca?q=, /publico/mural, /publico/enquetes, /publico/emojis, /publico/talentos.
- Com login: GET /eu, POST /privacidade, POST /sair (?todos=1), GET /talentos, POST /talentos/salvar, POST /talentos/redistribuir, POST /enquetes/votar. Limite de pedidos por IP; só dados reais.

## Painel da staff
- Não existe painel web de staff documentado nos arquivos lidos. /painel só redireciona para Minha conta. O site mostra nível de equipe (Helper/Staff/Admin) no perfil; ferramentas da staff ficam no Discord (comandos, /setup, tickets) e no jogo (/vulpus:staff, Painel de Dono só para o dono).

## Não documentado / falar com a staff
- Datas de lançamento de figurinhas épicas/lendárias, trocas, eventos sazonais.
- Política de privacidade/LGPD do site (só há a pesquisa em docs-site, que é planejamento).
- Site fora do ar ou login falhando: ticket no Discord.
