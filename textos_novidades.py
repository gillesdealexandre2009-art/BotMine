"""Textos do /infolastupdate: o que mudou na última atualização e COMO USAR cada novidade. Escrito para o dono e a equipe (não para os membros).

Cada seção vira um embed (até ~3500 caracteres). Para a próxima atualização: troque VERSAO_INFO e reescreva as seções (ou acrescente uma).
"""
from __future__ import annotations

VERSAO_INFO = "1.49.8"
MANCHETE_INFO = "Kiza responde com menos espera e conversa mais como gente"  # frase curta enviada ao mural da Matriz (sem @ < > nem links, até 80 caracteres)
SITE = "https://site-production-f47b.up.railway.app"

# (chave, rótulo do menu, descrição curta do menu, título do embed, texto)
SECOES: list[tuple[str, str, str, str, str]] = [
    (
        "aula", "Aula da Kiza (/memoria aula)", "Ensinar a Kiza a conversar como gente, provas e progresso", "🎓 Aula de humanidade da Kiza",
        "**O que é:** o dono (e quem estiver em `AULA_PROFESSORES`) vira professor da Kiza **no privado**. Você faz o papel de uma pessoa numa situação e a Kiza responde; você ensina e tudo fica **salvo no banco do bot** (Railway), sem precisar de ninguém com o Claude aberto.\n"
        "**Começar:** mande **aula** no privado dela (ou `/memoria aula iniciar`). Escolha um tema (8 matérias: papo, acolher, humor, conflito, elogios/desculpas, opinião, dúvidas/limites, jeito de escrever), 🎲 surpresa ou **Cena minha**. As cenas são **infinitas**: a IA inventa cenas novas, mais difíceis conforme ela acerta, sem repetir as recentes (sem IA, usa uma lista base).\n"
        "**Em cada resposta dela:** ✅ **Boa** (vira exemplo) · ✏️ **Editar** (você reescreve; guarda errado × certo) · 🧭 **Corrigir** (diz o que está errado e ela refaz) · 💡 **Dica** (regra geral e ela refaz) · 🔁 **Refazer**. Também dá para continuar a conversa escrevendo como a pessoa. Atalhos: `dica: ...`, `certo: ...`, `corrige: ...`, `cena: ...`, `nova`, `nova: humor`, `progresso`, `licoes`, `prova`, `aprendi`, `sair`.\n"
        "**Lições:** `/memoria aula licoes` (ou `licoes` no privado) lista tudo o que ela aprendeu, com **editar**, **apagar** e **Nova regra**.\n"
        "**Como ver que ela entendeu (de verdade):** 🧪 `prova` (ou `/memoria aula prova`): a Kiza reescreve situações antigas com **outras palavras**, responde sem copiar e um avaliador confere se ela **aplicou** a lição; mostra caso a caso ✅/❌ com o motivo, e guarda o resultado (a evolução das provas aparece no progresso). 🧠 `aprendi`: ela explica com as próprias palavras o que entendeu.\n"
        "**Progresso:** `/memoria aula progresso` (ou `progresso`) manda uma **imagem** com nível (0 a 6), nota por matéria, evolução, última prova e números. A nota vem das respostas que você avaliou (boa 100, dica 45, refeita 40, editada 35, corrigida 30) e o nível só sobe com treino de verdade.\n"
        "**Vale em todo lugar:** as lições entram no prompt da Kiza em toda conversa (servidor, chat do Minecraft, servidores parceiros e privado), escolhendo as **mais parecidas com a conversa** para não esquecer as antigas. O progresso mostra em quantas respostas ela usou as lições. Desligar: `/ajustes` → `aula_aplicar` = 0.\n"
        "**Limites:** a nota depende da sua avaliação; a prova usa a própria IA como avaliador (pode errar), por isso mostra o motivo de cada caso. Sem chave/provedor de IA a Kiza avisa que está sem cérebro e nada é gravado. Os botões das respostas continuam valendo depois de reiniciar.",
    ),
    (
        "pub_video", "Publicações e Criadores", "Vídeo por link, cargos de Criador e como administrar", "🎬 Publicações por link e cargos de Criador",
        "**Fluxo:** no #publicações a pessoa cola o **link** do vídeo (botão **Enviar link** ou direto no canal). A Kiza lê título, descrição, hashtags, nome do canal e legenda; se falar da **VULPUS**, baixa o vídeo, compartilha com título, autor e link de origem e marca ✅. Se não falar, apaga o link (o ponto da fidelidade volta) e explica por 40 s. **Não analiso imagem nem áudio.**\n"
        "**Cargos de Criador (degradê, sem permissão, com ícone):** Criador da Toca (qualquer rede), Criador · YouTube, · TikTok, · Instagram, · Lives (Twitch/Kick) e o holográfico Multiplataforma (3 redes diferentes). A Kiza **cria sozinha** na primeira atualização do painel (até 30 min depois do deploy) e posiciona **logo acima do separador ✦ CORES ✦**, para o degradê aparecer no nome. Se faltar algum, rode `/divulgacao cargos` (aprovadores): cria, conserta ícone e posição e atualiza o painel.\n"
        "**Painel:** `/divulgacao painel` republica. Botões: Enviar link, Cargos de criador (mostra os da pessoa), Meus vídeos, Regras (`/divulgacao regras` troca o texto). O fluxo antigo (vídeo para a conta oficial) saiu do painel; `/divulgar` e `/divulgacao ...` seguem para campanhas antigas.\n"
        "**Ajustes (`/ajustes`):** `publicacoes_video` (liga/desliga), `publicacoes_video_min` (padrão 5) e `publicacoes_video_mb` (padrão 50).\n"
        "**Limitação real:** o YouTube barra download feito de servidor. O link **fica** e o cargo sai do mesmo jeito (o vídeo é da VULPUS), só não há vídeo para compartilhar. Para tentar baixar, ponha cookies do YouTube em `YTDLP_COOKIES` no Railway. TikTok, Instagram e os outros **não foram testados com link real**. Ícones e degradês dos cargos foram testados no Discord (criei e apaguei cargos de teste); o painel novo ainda não foi visto no ar.",
    ),
    (
        "kick1mes", "Anti-alt (/kick1mes)", "Expulsão automática de contas novas", "🛡️ Anti-alt: /kick1mes",
        "**O que é:** quem entra com a conta do Discord criada há **menos de 30 dias** recebe um aviso no privado e é expulso na hora. Já vem **ligado**.\n"
        "**Comandos:** `/kick1mes on` e `/kick1mes off` (Admin) ligam e desligam. `/kick1mes liberar` (equipe) deixa uma pessoa de conta nova entrar **uma vez**; depois da entrada a exceção some.\n"
        "**Ajustes (`/ajustes`):** `seguranca_kick1mes` (liga/desliga) e `seguranca_kick1mes_dias` (7 a 90, padrão 30).\n"
        "**Quem passa:** equipe, o dono do servidor, bots e quem foi liberado. Quem expulsou aparece nos logs de moderação (com aviso de privado fechado, quando for o caso) e o `/seguranca status` mostra o estado.\n"
        "**Limites:** o Minecraft Bedrock não informa a data de criação da conta Xbox, então o jogo só é coberto pelo vínculo obrigatório com o Discord (`/minecraft vincular`). O modo raid continua valendo para quem passa.\n"
        "**Mudou de lugar:** o antigo `/setup-equipe` foi removido (só apontava para `/administracao setup`).",
    ),
    (
        "reis", "THE THREE CROWNS", "Reis das dimensões: como funciona e administrar", "👑 THE THREE CROWNS (Monarquia Dimensional)",
        "**O que é:** em cada dimensão (Overworld, Nether, The End) reina quem acumulou **mais tempo ativo** nela desde o lançamento. AFK não soma (padrão: 5 min parado). Empate mantém o rei de antes.\n"
        "**Roubo:** matar um rei, em qualquer lugar, leva **metade do tempo dele em cada dimensão que ele governa**. Só vale se quem mata é outro jogador **de fora do time (clã)** dele; a mesma dupla só repete após 6 h; minigame, duelo e morte por mob/ambiente não contam. Sem tempo mínimo.\n"
        "**Discord:** `/reis tronos`, `/reis meu-tempo`, `/reis top`, `/reis historico`. Equipe: `/reis sincronizar` refaz a coroação e os cargos **Rei do Overworld / Nether / End** (a Kiza cria os cargos sozinha; **o cargo da Kiza precisa estar acima deles**). Anúncio de coroação e de roubo no canal configurado (`reis`, em `/setup` › canais) e no placar de reis do canal de placares.\n"
        "**Skin:** `/reis skin enviar` (PNG 64x64 ou 64x32, até 200 KB; exige `/minecraft vincular`), `/reis skin ver`, `/reis skin remover`. A skin aparece no site; perfil privado vira \"Soberano oculto\".\n"
        "**No jogo (addon BP 0.3.172):** coroa flutuando sobre a cabeça do rei (some na primeira pessoa), linha REI no nome, glifo da coroa no chat, `/vulpus:king` (`top`, `historico`) e aviso de coroação no chat. **Precisa subir o addon e reiniciar o servidor.**\n"
        "**Ajustes (`/ajustes`):** `reis_ligado`, `reis_afk_s`, `reis_coroas`, `reis_particulas`, `reis_sync_min`.\n"
        "**Não testado no jogo:** a coroa (modelo, posição, esconder na 1ª pessoa), o brilho (material sem emissivo) e o desempenho com vários reis. Antes de subir o addon a contagem não começa.",
    ),
    (
        "instagram_auto", "Instagram automático", "Como ligar o app do Instagram (Meta)", "📸 Instagram automático: ligar o app da Meta",
        "**O que é:** a pessoa usa `/instagram conectar`, autoriza no Instagram e a Kiza passa a repostar sozinha os posts novos dela no canal (a cada ~10 min). Só contas **Business ou Creator**. Conta pessoal comum continua pelo `/instagram vincular` + `/instagram postar`.\n"
        "**Para ligar (uma vez, você ou o dono):** siga `docs/INSTAGRAM_APP.md`: criar o app em developers.facebook.com (tipo Business, produto **Instagram › API setup with Instagram login**), cadastrar a URL de retorno `<PAINEL_URL>/instagram/callback`, e pôr no **Railway**: `INSTAGRAM_APP_ID`, `INSTAGRAM_APP_SECRET` e `KIZA_COFRE_CHAVE` (a mesma chave Fernet do cofre de IA). Sem isso o `/instagram conectar` avisa que não está ativo.\n"
        "**Modo desenvolvimento x aberto:** enquanto o app está em desenvolvimento, só conecta quem for **Instagram Tester** do app (você cadastra no painel da Meta). Para qualquer membro conectar, o app precisa de **Advanced Access** (revisão da Meta: política de privacidade, vídeo mostrando o uso). O arquivo traz os textos prontos.\n"
        "**Segurança:** o acesso fica cifrado, a Kiza só lê (escopo `instagram_business_basic`), renova a cada 60 dias sozinha e avisa a pessoa no privado se parar de funcionar. Quem conectar não repõe o que já tinha postado antes. Moderação igual à do canal (denunciar, remover, log).\n"
        "**Ainda sem teste com conta de verdade:** a primeira conexão, o formato exato das respostas e a legenda (a Meta não deixa claro se vem nesse tipo de login). O código aceita os dois formatos.",
    ),
    (
        "perfil", "/perfil e /perfilconfig", "Cartão completo, frase, mortes e privacidade", "🪪 /perfil completo e /perfilconfig",
        "**O que o /perfil mostra agora:** Caudas, nível, XP, sequência (como antes) **mais** tudo do `/info` (tempo de jogo, maior sessão, call, posição nos placares), o **Instagram aprovado**, a **frase** da pessoa e as **mortes em geral** (total do jogo + causa mais comum). Duelos, dupla e PvP seguem.\n"
        "**/perfilconfig:** `bio` (até 100 letras; links, convites e menções são removidos), `limpar_bio`, `instagram` e `jogo` (mostrar/ocultar). A equipe apaga a frase de alguém com `/perfilconfig limpar_bio:True membro:@pessoa`.\n"
        "**Privacidade:** quem desligou o perfil público no site fica com o tempo de jogo escondido para os outros (só a própria pessoa vê). Quem não ligou a conta do Minecraft vê a dica de `/minecraft vincular`.\n"
        "**Mortes:** o jogo manda o total junto de cada evento de morte; o bot guarda o total e a contagem por causa. Aparece depois da **próxima morte** de cada jogador e **precisa do reinício do servidor de Minecraft** (BP novo).",
    ),
    (
        "end_menu", "Menu do End", "Oficina da torre, matadores e armadura", "🗼 Menu do End: oficina da torre, matadores e armadura",
        "**Onde:** Menu da equipe → **End: torres, dragão e armadura**.\n"
        "**Oficina da torre (Dono):** vá ao **End**, fique na **altura do chão** e **longe dos pilares** (mais de 25 blocos). **Gerar torre para editar (onde estou)** monta uma caixa de 41x41x110 com contorno em partículas verdes, chão de **cimento branco** e uma torre padrão de obsidiana (enterrada 3 blocos). Edite à vontade dentro da caixa.\n"
        "**Salvar a nova:** **Salvar a torre editada como a nova** mede o que você construiu, recorta e grava (o cimento branco e a pedra do End do chão não entram; precisa de largura e comprimento ímpares e até 64x256x64). Depois **Colocar nas 10 posições** e **Ligar o reparo**. O ar da torre **não apaga a pedra do End**: ela se enterra.\n"
        "**Matadores de Dragões:** lista de quem matou; o Dono dá ou tira a tag. **Armadura do Dragão:** explica a forja e os poderes; o Dono pega 15 escamas, a Forja do Dragão e o conjunto para testar.\n"
        "**Fôlego do Fim (novo poder do conjunto completo):** no End o sopro do dragão e Endermen/Endermites são devolvidos depois do golpe (nunca em duelo ou minijogo; golpe que mataria na hora não é evitado).\n"
        "**Ainda sem teste no jogo:** gerar e salvar a oficina, a altura em que a torre assenta nas 10 posições, e se o ar vazio mesmo preserva a pedra do End. **Precisa de reinício do servidor.**",
    ),
    (
        "obras_hud", "Masmorra e painel lateral", "Refazer a masmorra e o botão sol/lua", "⚔️ Refazer a masmorra e o botão do placar",
        "**Refazer a masmorra (Dono):** Menu da equipe → **Obras** → **Refazer a masmorra (6 andares, no mesmo lugar)**. Devolve o terreno da masmorra antiga pela cópia de segurança e constrói os 6 andares novos a partir do mesmo canto. **Não use \"Marcar o centro\"** (já está marcado), **tire todo mundo da masmorra** antes e faça com poucos online. Acompanhe em Obras → Andamento. Se disser que há masmorra \"sem cópia de segurança\", chame quem mantém o jogo antes de continuar. **Precisa de reinício do servidor** para o botão aparecer.\n"
        "**Botão sol/lua do placar:** no canto de cima, à direita, do placar; funciona com **duplo toque** (limite do jogo na tela de jogo). Com 1 toque só: botão **Ocultar painel** do chat ou `/vulpus:hud`.\n"
        "**Vagas 0/12:** o painel de IP, o `/online` e o site mostram as vagas como 0/12 (variável `MC_MAX_JOGADORES` no Railway, se existir, vence o padrão 12).\n"
        "**Introdução (Painel de Dono › Introdução):** menu com botões para marcar Ponto 1, Ponto 2 e Saída (círculo com raio ou caixa de dois cantos / coordenadas), ligar e testar. **Testar DEFINITIVO** faz você viver a introdução como jogador novo (teleporte, aventura, comandos bloqueados, música, falas, spawn, chegada simulada); sai com `/vulpus:intro parar`. **Música de fundo** em loop com volume constante: Maré › chuva de arroz › Sobre Nós 2 (a da chuva de arroz está provisória: toca Aliança). Ponto 2 agora fala o procurado e depois as regras, com 1,5 s entre as falas. A música ficou mais baixa (0,14) e a Maré entra suave (6 s). **Cela do novato:** jogador novo fica com o menu só de missões (100 Caudas cada) e o portal de saída fechado até cumprir o básico; tem Pular tutorial (sem Caudas). **Jukebox do lobby:** a música agora toca sem direção e no mesmo volume (confortável) em todo o raio, em vez de enfraquecer ao virar ou se afastar. **Neblina curta** para quem joga (clara até 4 blocos, fechada em 20) e longa para o Dono construindo; o Testar e o Testar definitivo usam a curta.",
    ),
    (
        "instagram", "Canal do Instagram", "Como configurar e moderar", "📸 Canal do Instagram: configurar e moderar",
        "**Configurar:** `/setup` → canais → **Instagram** (ou crie um canal com \"instagram\" no nome) e rode `/instagram configurar` para publicar e fixar as regras. Deixe o canal **sem permissão de enviar mensagens para @everyone**: a Kiza posta por `/instagram postar`.\n"
        "**Como o membro usa:** `/instagram vincular @usuario` (um @ por pessoa; o mesmo @ não liga em duas pessoas) e `/instagram postar` com a imagem (PNG, JPG, WEBP ou GIF, até 8 MB), legenda opcional e link do post (só instagram.com). `/instagram perfil` mostra os posts.\n"
        "**Moderação:** botões em cada post: ❤️ curtir, 🚩 denunciar (uma por pessoa) e 🗑️ remover (autor ou equipe). Ao chegar em **3 denúncias** (ajuste `instagram_denuncias`) a Kiza apaga o post e manda a **imagem para o log de moderação**, para a equipe decidir a sanção. Remoção pela equipe também fica no log.\n"
        "**Limites** (em `/ajustes`): `instagram_max_dia` (5), `instagram_intervalo_min` (10), `instagram_limpar_canal` (apaga mensagem solta de quem não é da equipe) e `instagram_ligado`.\n"
        "**Aprovar o vínculo (manual):** `/instagram vincular` gera um **código** para a pessoa pôr na **bio do Instagram** e o pedido cai no **canal de logs de moderação** com **Aprovar** e **Recusar**. Confira se o código está na bio e se o perfil combina com a pessoa (cuidado com perfil de famoso). Só o @ aprovado posta e aparece no `/perfil`; o mesmo @ não fica aprovado para duas pessoas. Tirar alguém: `/instagram remover_vinculo`. Quem conecta pelo **Instagram automático** (`/instagram conectar`) já vem aprovado.\n"
        "**Atenção:** a Kiza **não detecta** conteúdo adulto sozinha: quem protege o canal é a regra, as denúncias e a equipe.",
    ),
    (
        "staff_mc", "Staff no Minecraft", "Mute, ver inventário, farms e emergência", "🛡️ Ferramentas novas da equipe no Minecraft",
        "**Silenciar:** Menu da equipe → Silenciar, ou `/vulpus:silenciar <nick> <30m|2h|1d> <motivo>`; `/vulpus:dessilenciar <nick>`. Sempre com prazo e motivo, vale offline e depois de reiniciar. Só Admin e Dono silenciam equipe (mesmo offline, para quem o jogo já viu online com cargo). Precisa do pack **Vulpus Chat** ligado. O pedido vai ao bot com chave única e é repetido até ele confirmar; o chat do Discord não chega ao jogo para quem está silenciado.\n"
        "**Etiqueta de combate (novo):** bateu em jogador ou levou golpe dele = 30 s sem teleportar (barra de baixo mostra a contagem). Ajuste em Teleporte › `combatePvpSegundos` (0 desliga). Duelo, minijogo e modo staff ficam fora. **Blaze:** grupo Drops extras › `blazePolvoraPct` (40%). **Não testado no jogo:** dano de flecha/projétil e a barra.\n"
        "**Ver inventário:** Menu da equipe → Ver inventário, ou `/vulpus:inventario <jogador>`. Só leitura, só quem está online. Fica no registro da equipe.\n"
        "**Detector de farms:** Desempenho → Detector de farms (25+ bichos ou 60+ itens por quadra de 32 blocos) com botão de ir até lá.\n"
        "**Modo emergência:** TPS abaixo de 12 por 45 s → para o nascimento de bichos e limpa o chão; volta sozinho com TPS acima de 18 por 60 s. Liga e desliga na mão em Desempenho. **Precisa de reinício do servidor para valer** (pack novo).",
    ),
    (
        "bump", "Bump reminder", "Como ligar o lembrete de bump em um servidor", "🚀 Bump reminder: como ligar e configurar",
        "**Onde:** Painel da Kiza → Funções → **Bump reminder (DISBOARD)**. Nasce desligado.\n"
        "**Configurar:** escolha o **canal** do lembrete e o **cargo** que será chamado (a Kiza não dá o cargo a ninguém). Personalize o título e a mensagem do lembrete e do agradecimento. Variáveis: `{bump}` (atalho clicável do /bump), `{guild.name}`, `{@user}` e `{proximo}` (hora do próximo bump).\n"
        "**Como funciona:** a Kiza percebe o bump bem-sucedido do DISBOARD, agradece e guarda a hora do próximo (cooldown de 2 h). Quando acaba, manda UM lembrete no canal, chamando o cargo. O horário fica no banco, então reiniciar não perde o lembrete.\n"
        "**Teste:** o botão \"Enviar lembrete de teste\" manda um exemplo sem chamar o cargo (1 por minuto).\n"
        "**Requisitos:** o DISBOARD precisa estar no servidor e a Kiza precisa poder ler e enviar mensagens no canal. Para desligar só o agradecimento, desmarque \"agradecer\".",
    ),
    (
        "jornada", "Jornada Vulpus", "Daily, Shards, Selos, loja e admin", "📅 Jornada Vulpus: como funciona e como administrar",
        "**Daily:** `/daily` abre o painel (cartão, resgatar, loja, conquistas, calendário). A sequência conta por **dia do calendário em Brasília**, não por 24 horas. Ciclo de 7 dias; no 7º vem 1 Selo de Proteção.\n"
        "**Shards** são a moeda da Jornada (separados das Caudas). **Selos de Proteção** (máx. 2, ajuste `jornada_max_protecoes`) cobrem um dia perdido e só são gastos no próximo resgate.\n"
        "**Conquistas** de sequência em 1, 3, 7, 14, 30, 60, 100 e 365 dias; as de 14 a 100 dão itens da loja.\n"
        "**Admin:** `/jornada-admin` (Shards, Selos, reiniciar sequência, estatísticas). Tudo vai para o histórico e para a auditoria.\n"
        "**Painel da Kiza:** variáveis (`{@user}`, `{guild.size}`...), tabela com valores reais, 16 modelos prontos e mensagem de saída. Veja em Mensagens e embeds.",
    ),
    (
        "parcerias_v2", "Parcerias v2", "Botões, enviar agora, dois lados, movimento", "🤝 Parcerias: o que mudou e como usar",
        "**Pedir:** o painel tem os botões **Parceria** e **Mega Parceria** (a modalidade não é mais digitada). Painéis já publicados continuam funcionando como Parceria normal; para mostrar os dois botões, republique o painel pelo `/setup`.\n"
        "**Enviar agora:** `/parceria-extra enviar_agora <n>` (equipe, sem limite) ou botão no portal (parceiro, 1x por dia). Mega: manda as duas divulgações na hora; normal: renova o cartão.\n"
        "**Estado no portal:** cada canal mostra funcionando/pausado com o motivo, a próxima divulgação e o último erro.\n"
        "**Cartão nos dois lados:** `/parceria-extra dois_lados <n> ligar|desligar` (desligado por padrão; só para quem a equipe ligar). O cartão da VULPUS vai ao canal do parceiro e renova junto com o seu.\n"
        "**DM de parceria ativa:** uma mensagem a quem pediu, quando a equipe aprova (ajuste `parceria_dm_ativa`; se a DM falhar, o texto vai para o histórico do portal).\n"
        "**Movimento do canal:** `/parceria-extra movimento <n>` só mostra a contagem (nunca avisa ninguém). A conferência automática (`parceria_movimento_ligado`) vem DESLIGADA e, ligada, começa em modo relatório (`parceria_movimento_so_relatorio` = 1).\n"
        "**Dois canais:** `/parceria-extra canal_kiza <n> <id do canal>` (ou o portal) define o canal da Kiza (conversa). O contrato dos dois canais aparece no portal.\n"
        "**Aviso aos parceiros atuais:** `/parceria-extra aviso` mostra a PRÉVIA (não envia nada). Para enviar, escolha \"Enviar agora\": cada parceria recebe uma vez, no canal que ela escolheu, sem menção.",
    ),
    (
        "painel_base", "Painel da Kiza (base)", "Chaves, antivácuo, limpeza, chave de IA, saúde", "🧰 Painel da Kiza (base) e o que veio com ele",
        "**Painel novo (1.35.0):** barra lateral (Visão geral, Funções, Mensagens e embeds, Conversa com IA, Registro), seletores de canal, cargo e membro com os dados reais do servidor (sem digitar ID), e editor de embeds com prévia e botão de publicar.\n"
        "**Chaves por servidor:** tela em `/kiza/painel/` (e API em `/painel/api/kiza/modulos`), todas desligadas. Funcionam: **conversa, boas-vindas, perguntas do dia, antivácuo e chave de IA própria**. Só **\"aprende com este canal\"** continua em breve (exige fila de aprovação anônima e apagar tudo).\n"
        "**Antivácuo:** liga por servidor e por canal; espera 45 a 90 s; só responde se ninguém respondeu; 1 resposta por pessoa a cada 3 h e teto por hora.\n"
        "**Chave de IA própria:** exige `KIZA_COFRE_CHAVE` no Railway (chave Fernet) para o cofre cifrar. Sem ela nada é guardado. Gerar uma: `python -c \"from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())\"`. Nada na Kiza usa essa chave ainda (a conversa de servidor é futura): é a base testada.\n"
        "**Saúde para o Claude Code:** defina `KIZA_SAUDE_TOKEN` no Railway e chame `/painel/api/saude` com o cabeçalho `X-Saude-Token`. Sem a variável, o endereço nem existe. Mostra versão, laços, contagens de parcerias e erros recentes sem segredos.\n"
        "**Limpeza de inativos:** `/limpeza relatorio`, `/limpeza isentar`, `/limpeza liberar`. Só relatório: o código não tem expulsão. Prazo em `/ajustes limpeza_dias` (45).",
    ),
    (
        "masmorras_fim", "Masmorras e Fim", "Masmorras refeitas, Dungeon do Fim, armadura", "⚔️ Masmorras, Dungeon do Fim e Armadura do Dragão",
        "**Masmorras:** salas maiores, portais que seguram 1,6 s, golpes de terreno, chefe exposto e fúria. **Regenere a masmorra** no painel de Obras para as salas novas valerem. Aviso no Discord quando um guardião cai.\n"
        "**Matador de Dragões:** quem causar 10 ou mais de dano ao dragão ganha a tag e o título. `/vulpus:dragao status|conceder|tirar|lista [nome]` (conceder serve para quem já matou antes).\n"
        "**Dungeon do Fim (andar 6):** só com a tag. **Forja do Dragão:** peça de Netherite + escamas (capacete 3, peitoral 5, calças 4, botas 3) vira a Armadura do Dragão, presa ao dono, com opção de desfazer.\n"
        "**Poderes (conjunto completo):** Rede do Vazio (End), Queda do Dragão, aura e rugido; nunca em duelo ou minijogo. Falta o Fôlego do Fim.\n"
        "**Testar no jogo:** altura e balanço da Rede do Vazio, se a trava de inventário impede soltar e guardar, o desenho da armadura e do andar 6, e o TPS com blocos subindo.",
    ),
    (
        "end_torres", "Torres do End", "Como montar e ligar as torres do dragão", "🗼 Torres personalizadas do End",
        "**Montar:** construa UMA torre no End (largura e comprimento ímpares, até 64x256x64; recomendo obsidiana e pedra do End no miolo). Fique no bloco de um canto e use `/vulpus:torres canto1`; vá ao canto oposto e use `/vulpus:torres canto2`; depois `/vulpus:torres salvar`.\n"
        "**Colocar:** `/vulpus:torres colocar` põe a cópia nas 10 posições dos pilares e acerta os cristais no topo. `/vulpus:torres ligar` faz o reparo sozinho: quando o dragão nasce de novo (inclusive com os 4 cristais), e a cada poucos segundos enquanto ele voa.\n"
        "**Conferir:** `/vulpus:torres centros` lista onde estão os cristais para comparar com as 10 posições; `/vulpus:torres status` mostra o que está salvo.\n\n"
        "**Atenção:** quebrar o cristal durante a luta vale (ele só volta quando uma luta nova começa). Ainda não foi testado no jogo: veja se o respawn recria os pilares antigos e se as posições batem.",
    ),
    (
        "paginas2", "Páginas pessoais v2", "Layouts, mídia, música, widgets, modelos", "🎨 Páginas pessoais: a grande atualização",
        f"**Onde:** `/minhapagina` ou {SITE}/pagina/editar/. O editor tem 10 abas e uma pré-visualização fiel (celular, tablet, computador; desfazer e refazer).\n\n"
        "• **Molduras do avatar (1.31.1):** Aurora, Pérolas, Laço e renda, Órbita (Visual → Moldura do avatar). Pérolas, Laço e Órbita usam sempre o círculo.\n"
        "• **Layout e visual:** 5 layouts, fundo (cor, gradiente, galeria, imagem, GIF, vídeo), avatar, banner, fonte (inclusive a sua), cores, cartão de vidro, bordas animadas, efeitos, cursor, animações e portão \"clique para entrar\".\n"
        "• **Mídia:** envie imagens, GIFs, vídeos, áudios, fontes e cursores (pastas, trocar arquivo, apagar). Tudo é conferido pelo conteúdo do arquivo; imagens são regravadas. Limites: 60 MB e 80 arquivos por pessoa.\n"
        "• **Música:** faixas com título, artista e capa; volume, autoplay (depois do clique), aleatório; links externos (YouTube, Spotify…) viram botão \"ouvir em\". Música enviada exige confirmar que você tem o direito de usar.\n"
        "• **Links:** 20 redes, copiar texto, estilo, ícone próprio, esconder, arrastar para ordenar. **Widgets:** relógio, clima, GitHub, Roblox, YouTube, servidor do Discord, status (via Lanyard), Minecraft, projetos, habilidades, visitas, em 2 abas.\n"
        "• **Selos:** verificados (cargo, tempo de casa, equipe, medalhas) + até 3 próprios (sem o visto).\n"
        "• **Modelos:** **10 prontos da VULPUS** para quem não quer montar do zero (Toca, Noite estrelada, Neon arcade, Sakura…), mais os da comunidade: crie a partir da sua página (só o visual vai), publique, favorite, aplique só as partes que quiser com prévia. **Explorar:** `/explorar/` no site.\n"
        "• **Análises:** visitas, únicas, cliques por link, origem e dispositivos, comparando com o período anterior. Sem IP guardado. **Países não aparecem** (o servidor não recebe localização).\n"
        "• **Endereços:** até 3 extras, trocar o principal (o antigo continua valendo), QR code, SEO e imagem de compartilhamento gerada no servidor.\n"
        "• **Mural de recados:** visitantes logados deixam recados (sem links); a dona da página e a equipe apagam.",
    ),
    (
        "medalhas", "Medalhas por cargo", "Como criar e gerenciar medalhas", "🏅 Medalhas (cargo vira selo na página)",
        "**Criar:** `/setup` → **🏅 Configurar nova medalha** → escolha o cargo → informe nome, emoji e descrição.\n"
        "**Mudar:** escolha o mesmo cargo de novo. **Remover:** menu \"Remover uma medalha\".\n"
        "Quem **tem** o cargo ganha a medalha verificada na página (perdeu o cargo, perdeu a medalha). A pessoa só escolhe se quer mostrar.\n\n"
        "**Selos oficiais da equipe** (fundação, destaque, evento, campeão, contribuidor, construtor, apoiador): `/selo conceder`, `/selo remover`, `/selo ver`.\n\n"
        "Já vêm cadastradas: 💀 Anjo Caído, Halloween 2026, OS 100, Medalha de Guerra, Builder, Beta Tester, Sugestor e Heian.\n\n"
        "**Outros opcionais (Railway):** `LASTFM_API_KEY` liga o widget do Last.fm; `GITHUB_TOKEN` aumenta o limite do widget do GitHub; `MIDIA_DIR` muda a pasta das mídias (padrão: ao lado do banco, no volume).",
    ),
    (
        "resumo", "Resumo", "O que mudou, em uma tela", f"🆕 Última atualização · v{VERSAO_INFO}",
        "**Última versão (1.49.8)**\n"
        "• **Menos espera:** se o cérebro principal da Kiza demora mais de 25 s no chat, ela troca para o de reserva (antes até 90 s). Respostas acima de 12 s aparecem no log do Railway como `Cérebro lento`, com o tempo de cada etapa.\n\n"
        "**Antes (1.49.7)**\n"
        "• **Kiza mais gente:** persona nova com o jeito de amigo de chat (balões curtos, reação antes da explicação, k/ksks, abreviações, zoeira carinhosa), carinhas de teclado no lugar de emoji e uso **raro e contextual** dos emojis e figurinhas da VULPUS (no máximo 1 por resposta, intervalo por canal; ajuste `enfeites_kiza`). Só vale no servidor VULPUS; no Minecraft e nos parceiros não há emoji do servidor.\n\n"
        "**Antes (1.49.6)**\n"
        "• **Aula de humanidade da Kiza:** o dono ensina a Kiza a conversar como gente, no privado, com cenas infinitas, correção, edição, dicas, prova de aprendizado e imagem de progresso (`/memoria aula`). O que ela aprende vale em todo lugar.\n\n"
        "**Antes (1.49.0)**\n"
        "• **THE THREE CROWNS:** o rei de cada dimensão é quem mais acumulou tempo ativo nela. Matar um rei (outro jogador, de fora do time) rouba metade do tempo dele. Cargos de Rei no Discord, anúncio de coroação, `/reis`, `/reis skin enviar`, página no site e coroa no jogo. A contagem começa quando o addon novo subir.\n\n"
        "**Antes (1.48.6)**\n"
        "• **Placar dos Três Reis:** no canal de placares, o rei de cada dimensão é quem mais acumulou tempo nela, com o desafiante logo atrás.\n\n"
        "**Antes (1.48.5)**\n"
        "• **Guia do novato:** o canal `guia-do-novato` explica o passo a passo (regras e verificação, apresentação, pings, Minecraft, `/daily` e ajuda). Só quem tem o cargo Novato enxerga, e o Novato agora dura **2 dias** (só quem entrou há menos de 2 dias).\n"
        "• **Permissões revisadas:** quem não aceitou as regras vê só a entrada; depois de **Li e aceito** o servidor abre. Cada setor aparece só para os cargos certos.\n\n"
        "**Antes (1.48.4)**\n"
        "• **Categoria LOGS** (só equipe): `log-mensagens` (editadas e apagadas), `log-entradas-saidas` (entrou, aceitou as regras, saiu), `log-minecraft`, `log-vinculos`, `log-cargos-apelidos`, `log-moderacao`, `log-financeiro` e `log-diversos`, cada um só para os cargos certos.\n\n"
        "**Antes (1.48.3)**\n"
        "• **Adeus com o motivo da saída:** o canal de adeus diz se a pessoa saiu sozinha, foi expulsa, banida, removida pelo modo raid, por alerta de raid ou pelo canal-isca. Em público só a categoria; quem puniu e o motivo escrito vão para o log da equipe.\n\n"
        "**Antes (1.48.2)**\n"
        "• **Pedir parceria pela ANÚBIS:** o canal pedir-parceria agora só direciona para o servidor da ANÚBIS (botão com o convite e o passo a passo do tíquete).\n\n"
        "**Antes (1.48.1)**\n"
        "• **Daily Aventura em destaque no `/daily`:** o painel abre com um bloco da aventura no topo (convite, partida em andamento, Caudas de hoje ou treino) e o botão **Daily Aventura** (⚔️) é o primeiro da fila.\n\n"
        "**Antes (1.48.0)**\n"
        "• **Forgotten Depths** (aba **Aventura** do site): roguelike de masmorra no computador e no celular, com chefe, relíquias e histórico de partidas.\n"
        "• **Jogar Daily (Aventura):** o mesmo Daily de sempre, jogado. Escolha **um dos dois** por dia; sequência e Jornada contam igual, sem pagar em dobro.\n"
        "• **Parar por aqui:** leve as Caudas acumuladas (até 60 por dia). Se morrer, perde só as da aventura; o **Daily e a sequência ficam salvos**.\n"
        "• Botão **Daily Aventura** no painel do `/daily`.\n"
        "• **Callmaker:** botão para **atualizar o status da call** no painel de controle.\n\n"
        "**Antes (1.47.0)**\n"
        "• **Ateliê da Toca** (canal 🅾・atelie): escolha quais **medalhas exibir** e, sendo Apoiador, Kitsune ou Booster, crie o **seu cargo** com nome e cor (Kitsune e Booster também degradê e ícone; Booster, holográfico). Cores de nome mais legíveis e ícones novos nos cargos.\n"
        "• **Callmaker** (📞・callmaker): do **nível 5**, crie sua call de voz pelo painel, libere clãs e gerencie as pessoas por botões.\n"
        "• **Online:** o contador agora é a categoria 「💚」【⟬ Há # pessoas onlines! ⟭】.\n"
        "• **Degradês prontos** para Kitsune e Booster no cargo pessoal, e **prévia da cor** antes de aplicar.\n"
        "• **Meu perfil** no Ateliê: personalize o cartão do `/perfil` (frase, cor do nome, cena, tom da madeira) com prévia ao vivo.\n"
        "• **Tag da Toca:** use a tag do servidor ao lado do seu nome e ganhe o cargo **🐈‍⬛ Gaturno** (preto e branco, com gatinhos yin e yang) e 300 Caudas + 100 XP (uma vez só). Passo a passo no botão **Tag da Toca** do Ateliê.\n\n"
        "**Antes (1.46.0)**\n"
        "• **A Kiza fica só com a VULPUS.** Tíquetes, parcerias e a administração geral passam para a Solaris, no servidor da ANÚBIS. Cada versão nova da Kiza também vira um aviso no 🖼️・mural da ANÚBIS.\n\n"
        "**Antes (1.45.0)**\n"
        "• Campanhas de parceria da ANÚBIS: a equipe autoriza no site e a Kiza publica no canal de parceria que já existe, só onde há parceria ativa, sem repetir e sem mencionar ninguém.\n\n"
        "**Antes (1.44.0)**\n"
        "• `/rede publicar`: lista das comunidades da rede Anúbis no canal ♊☏-servidores-☏♊ (a Kiza acha o canal pelo nome; também dá para escolher no `/setup` → **Servidores**).\n\n"
        "**Antes (1.43.0)**\n"
        "• Mute feito no jogo registrado no bot (caso, auditoria e log) e chat do Discord barrado para quem está silenciado; equipe protegida mesmo offline.\n"
        "• `/zoeira`: anúncios descontraídos em canal próprio. • Aviso quando algo falha na inicialização.\n"
        "• Jogo: combate de 30 s sem teleporte, pólvora de Blaze (40%), carinho nos pets, manual de poções em Dúvidas.\n\n"
        "Resumo do que entrou desde a mudança da Kiza para o corpo novo:\n\n"
        "**Parcerias, do começo ao fim**\n"
        f"• **Portal do parceiro no site** ({SITE}/parceiros/portal/): o parceiro entra com o Discord, preenche o pedido em etapas (o rascunho fica salvo), escolhe imagens, convida a Kiza e acompanha a resposta. Acabou o vai e vem de comandos em outro servidor.\n"
        "• **Um post por parceiro** no canal `parcerias`, com o texto e a imagem que o parceiro escreveu e o convite solto embaixo (o Discord desenha o cartão do servidor). **Renova** sozinho a cada 30 dias e o parceiro renova também pelo portal (1x por semana).\n"
        "• **Páginas personalizadas** para parceiros e para Kitsunes, com temas e blocos (sem HTML livre). Endereço: `/p/?u=nome`.\n"
        "• **Cargo 🤝 Parceiro**, funil de prospecção, relatório mensal de convites, `/parceria forcar` só para o dono.\n\n"
        "**Visual e Kiza**\n"
        "• `/perfil`, `/rank`, `/ranking`, `/info` e `/fidelidade` agora saem como **imagem** no estilo da Vulpus.\n"
        "• **90 banners** novos (5 por assunto) e infográficos de parceria.\n"
        "• A Kiza **conhece o servidor** (regras, canais, comandos, clãs, Kitsune, Minecraft e site) e tem o corpo da Hayase Nagatoro.\n\n"
        "Use o menu abaixo para ver **como usar** cada parte e **o que configurar**.",
    ),
    (
        "configurar", "O que configurar", "Passo a passo para deixar tudo funcionando", "🛠️ O que configurar (nesta ordem)",
        "**No Discord (VULPUS)**\n"
        "1. `/setup` → **Canais**: defina `parcerias`, `pedir_parceria`, `requisitos`, `parcerias_divulgacao` e `parcerias_equipe` (este último **privado**, só da equipe: é onde chegam os pedidos com os botões Aprovar e Recusar).\n"
        "2. `/setup` → **Publicar painéis**: publique **Parcerias**, **Pedir parceria** e **Requisitos**. Republicar **edita** a mensagem, não duplica.\n"
        "3. `/parceria convite-vulpus <link>`: o convite permanente da VULPUS que vai na apresentação da Parceria Normal. Sem isso a Kiza cria um sozinha (precisa da permissão **Criar Convite**).\n"
        "4. Permissões da Kiza na VULPUS: **Gerenciar Cargos** (cargo Parceiro; o cargo dela precisa ficar **acima** dele), **Criar Convite**, **Gerenciar Servidor** (rastreio de convites) e **Gerenciar Apelidos** (apelido `☕ | Kiza`).\n"
        "5. `/setup` → **Cargos**: opcional, escolha um cargo seu como **Parceiro**; senão ela cria o `🤝 Parceiro`.\n\n"
        "**No Railway (bot)**\n"
        "• O deploy sai sozinho a cada envio ao Git e instala `numpy` e `boto3`. Sem ação sua.\n"
        "• Opcionais: `SERVIDORES_CASA` (ids dos servidores que são a casa), `PAGINA_DOMINIOS_BLOQUEADOS` (domínios extras barrados nas páginas, separados por vírgula) e `PARCERIAS_TEXTOS` (para trocar mensagens prontas).\n"
        "• Login do site: o portal pede também a lista de servidores de quem entra (escopo `guilds`). Nada a mudar no Developer Portal além do que já existe (o redirect `/painel/callback`).\n\n"
        "**Imagens:** `python tools/banners/gerar_parcerias.py` refaz os infográficos se você mudar os requisitos (edite `tools/banners/parcerias_requisitos.json`).",
    ),
    (
        "portal", "Portal do parceiro", "Como o parceiro pede e acompanha", "🤝 Portal do parceiro (site)",
        f"**Para o parceiro** ({SITE}/parceiros/portal/)\n"
        "1. Entra com o Discord (só pedimos nome, foto e a lista dos servidores que ele gerencia).\n"
        "2. Escolhe o servidor (precisa da permissão **Gerenciar Servidor**).\n"
        "3. Cinco etapas: servidor e tipo → apresentação (resumo, texto, cor, banner e logo) → convidar a Kiza (e canal, na Mega) → revisão com checklist e prévia do post → enviar.\n"
        "4. Tudo salva sozinho. Pode sair e voltar de onde parou.\n\n"
        "**Para a equipe**\n"
        "• O pedido chega no canal `parcerias_equipe` com pontuação, texto e imagem, e os botões **Aprovar** e **Recusar**.\n"
        "• Aprovação comum exige os requisitos de tamanho (membros, idade, equipe ativa na Mega). Se o servidor for pequeno e você quiser aprovar mesmo assim: `/parceria forcar <número>` (só o dono do servidor).\n"
        "• O parceiro vê a decisão e o recado no portal, no histórico.\n"
        "• **Mega** exige a Kiza no servidor dele; **Parceria Normal** não (a Kiza só fica se ele quiser).\n\n"
        "**Edições depois de aprovada:** o parceiro muda texto, resumo, cor ou imagens pelo portal e a mudança chega para você aprovar (botões **Aprovar/Recusar edição**). Até lá continua valendo o que está no ar.\n\n"
        "**Prospecção** (você ir atrás de alguém): `/parceria prospectar adicionar` para anotar o contato; quando ele topar, `/parceria convidar` gera o código e uma mensagem pronta para copiar. A Kiza **nunca** manda mensagem privada por conta própria.",
    ),
    (
        "vitrine", "Posts e renovação", "O canal #parcerias e o botão renovar", "📌 Posts por parceiro e renovação",
        "• Cada parceria **ativa** (Normal ou Mega) ganha o próprio post no canal `parcerias`: um embed com o título, o texto do parceiro, a cor, o banner e o logo, e o **convite solto** embaixo, para o Discord desenhar o cartão do servidor.\n"
        "• **Renovar** apaga o post antigo e posta de novo, atualizado, no fim do canal. Acontece **sozinho a cada 30 dias** (junto da revisão automática) e o parceiro pode renovar quando quiser pelo portal, **1 vez por semana**.\n"
        "• **Pausar** tira o post do canal; **reativar** coloca de volta; **encerrar** apaga.\n"
        "• Se o canal sumir ou a Kiza perder permissão, ela avisa a equipe uma vez e para de postar até corrigir.\n"
        "• O painel de abertura (o que é Normal e Mega) continua como primeira mensagem do canal; o mural único antigo foi substituído pelos posts.\n"
        "• Menções em massa (`@everyone`, `@here`) e de pessoas no texto do parceiro são removidas, e a Kiza nunca menciona ninguém nesses posts.\n\n"
        "**Divulgação recíproca (só Mega)** continua separada: a Kiza divulga os dois servidores de vez em quando (janela 12h–22h, 48 a 72 h entre envios, 6 textos por lado). As mensagens aleatórias de conversa da Kiza (`vida`) não contam como divulgação.",
    ),
    (
        "paineis", "Painéis em imagem", "/perfil, /rank, /ranking, /info, /fidelidade", "🖼️ Painéis em imagem",
        "Os comandos abaixo agora respondem com uma imagem de madeira e pergaminho, feita na hora com os dados reais:\n"
        "• `/perfil`: Caudas, nível com barra de XP, XP total, sequência e a seção **Na toca** (duelos, dupla e PvP).\n"
        "• `/rank`: nível, XP, posição, próximo rank e bônus.\n"
        "• `/ranking`: os 10 primeiros, com medalhas.\n"
        "• `/info`: tempo de jogo, maior sessão, call e posição nos placares (só você vê).\n"
        "• `/fidelidade`: cada requisito com barra de progresso e o que falta para Helper.\n\n"
        "Se a imagem falhar por qualquer motivo, o comando responde com o embed de antes: nada some. O código fica em `utils/painel.py` (peças) e `utils/icones.py` (ícones desenhados em código).",
    ),
    (
        "kiza", "A Kiza", "Corpo novo, conhecimento e apelido", "🦊 A Kiza",
        "• **Corpo novo:** a Kiza ganhou a forma da Hayase Nagatoro para socializar melhor, tem consciência disso e continua a mesma, com as mesmas lembranças.\n"
        "• **Conhece o servidor:** a base fica em `kiza/conhecimento/` (12 arquivos, cada um com as fontes no topo e uma seção \"não documentado\"). Regras, canais, comandos e FAQ **sempre** entram na conversa; economia, Kitsune, Minecraft, clãs e site entram **por assunto**. Quando não sabe, ela diz e manda abrir ticket.\n"
        "• **Aprender mais:** edite o `.md` do assunto e faça deploy. Não existe treino: ela lê esses arquivos.\n"
        "• O vazamento do `<thinking>` no chat foi corrigido.\n"
        "• **Apelido:** `☕ | Kiza`, aplicado quando o bot sobe (precisa de **Gerenciar Apelidos**).\n"
        "• **Cargo Parceiro:** dado ao responsável quando a parceria é aprovada e tirado ao encerrar.",
    ),
    (
        "comandos", "Comandos novos", "Lista rápida do que existe agora", "⌨️ Comandos novos ou mudados",
        "**`/parceria` (equipe, permissão `partnerships.manage`)**\n"
        "`listar [modalidade] [status]` · `ver <n>` · `aprovar <n>` · `forcar <n> <motivo>` (só o dono) · `recusar <n> [motivo]` · `modalidade <n>` · `pausar` · `reativar` · `encerrar` · `historico` · `erros` · `convite-vulpus <link>` · `kit <tipo>` · `prospectar adicionar|listar|status` · `convidar <contato>` · `casa listar|adicionar|remover` (servidores onde a Kiza age por inteiro)\n\n"
        "**`/parceria` (parceiro, no servidor dele)** continua existindo como plano B: `vincular`, `canal`, `editar`, `status`, `pausar-kiza`, `sair`. O caminho principal agora é o **portal**.\n\n"
        "**`/pagina` (equipe):** `ver` · `pendentes` · `aprovar` · `recusar` · `derrubar` · `restaurar` · `denuncias`\n\n"
        "**`/minhapagina`:** o link para montar a sua página pessoal (Kitsunes e equipe) e o da página no ar.\n\n"
        "**Novo na v1.48.5**\n"
        "• **Guia do novato:** painel `novato` do `/setup` (a Kiza também acha o canal pelo nome `novato`) e em **Publicar painéis**. O texto fica na vitrine e atualiza sozinho. O ajuste `novato_dias` agora vale **2** por padrão (rode `/ajustes novato_dias 2` se o servidor já tinha outro valor salvo).\n\n"
        "**Novo na v1.48.4**\n"
        "• **Logs por canal:** a Kiza acha o canal pelo nome (precisa ter `log` e o tipo: `mensagens`, `entradas`, `minecraft`, `vinculos`, `cargos`, `moderacao`, `financeiro`, `diversos`). Sem o canal, o log cai no de logs gerais do `/setup`, como antes. O log de mensagens **não registra canais que algum leitor do log não enxerga**; logins do Minecraft e vínculos (Discord ligado ao nick) ficam em canais separados.\n\n"
        "**Novo na v1.48.3**\n"
        "• **Adeus e log de saída:** a Kiza lê o registro de auditoria (precisa de **Ver registro de auditoria**; sem ele tudo aparece como saída por conta própria) e classifica: saiu, expulso, banido, modo raid, alerta de raid, canal-isca ou remoção da Kiza. O log geral mostra também quem executou e o texto do registro.\n\n"
        "**Novo na v1.48.2**\n"
        "• **Parceria via ANÚBIS:** ajuste `parceria_via_anubis` (`/config`, padrão 1). Ligado, **Publicar painéis → Pedir parceria** publica só o aviso com o botão da ANÚBIS (usa `ANUBIS_CONVITE` se existir, senão o convite permanente) e **Requisitos** não repõe o painel antigo se for o mesmo canal. Em 0 volta o painel com formulário.\n\n"
        "**Novo na v1.48.1**\n"
        "• **`/daily`:** campo de destaque **DAILY AVENTURA · Forgotten Depths** no topo da aba Início (o texto muda por estado: convite, em andamento, feita com Caudas/teto, treino, fechada) e botão link **Daily Aventura** em primeiro, com ⚔️.\n\n"
        "**Novo na v1.48.0**\n"
        "• **Botão Daily Aventura** no `/daily`: abre o jogo. Com uma partida do Daily em andamento, **Resgatar Daily** avisa que o Daily é pago ao final da partida (nunca em dobro).\n"
        "• **Ajustes** (`/config`): `aventura_limite_dia` (60), `aventura_bonus_vitoria` (10), `aventura_duracao_min` (45), `aventura_ativa` (1 liga, 0 desliga partidas novas).\n"
        "• **Callmaker:** o painel de controle da call ganhou **Status da call** (o texto que aparece embaixo do nome do canal de voz).\n\n"
        "**Novo na v1.47.0**\n"
        "• **`/atelie publicar`** (Admin): publica ou atualiza o painel **Ateliê da Toca** no canal 🅾・atelie (se ele não existir, usa o canal de cargos do `/setup`). O painel também se publica sozinho ao ligar. Os botões ficam: **Minhas medalhas** e **Meu cargo**.\n"
        "• **Medalhas:** são os cargos que começam com 🎖 ou 🪽 (ou os IDs em `atelie_medalhas`). Quem tem escolhe quais exibir; esconder tira o cargo da vista e guarda o direito. Se a equipe tirar a medalha, o direito some.\n"
        "• **Meu cargo:** Apoiador (nome e cor), Kitsune (+ degradê e ícone) e Booster (+ holográfico). O cargo nasce **sem permissões**, logo acima de ✦ CORES ✦, a cor é clareada se ficar ilegível, nomes que lembram a equipe são barrados e ele some se a pessoa deixa de ser Apoiador, Kitsune ou Booster. Limite de 60 cargos pessoais. Kitsune e Booster têm também um menu de **10 degradês prontos**. Tudo passa por uma **prévia** (tema escuro e claro) e só vale ao tocar em **Aplicar**.\n"
        "• **Meu perfil** (botão do Ateliê): prévia do cartão do `/perfil` com botões de frase, Instagram e tempo de jogo, e menus de cor do nome, cena (Toca, Lago, Mercado, Ponte) e tom da madeira. Cada mudança salva na hora; \"Voltar ao padrão\" desfaz o visual.\n"
        "• **Tag da Toca:** a Kiza confere o perfil de quem muda a tag (e a cada 15 min). Com a tag da Toca ligada: cargo visual `🐈‍⬛ Gaturno` (preto e branco, ícone de dois gatinhos em yin e yang, sem permissões, criado sozinho pela Kiza e posto embaixo na lista) e presente único (`TAG_BONUS_CAUDAS` e `TAG_BONUS_XP`, padrão 300 e 100). Saiu da tag: o cargo sai, o presente fica.\n"
        "• **Callmaker:** o painel do 📞・callmaker (`/callmaker painel`, Admin, republica) tem **Criar call**, **Call do meu clã** e **Minha call**. Só do **nível 5** (ou equipe), uma call por pessoa, até 20 ao mesmo tempo. Dentro: convidar, remover e bloquear, trancar, editar nome e limite, tema, clãs, passar a coroa e encerrar. Call vazia por 3 minutos é apagada.\n"
        "• **Contador de online:** agora renomeia a categoria 「💚」【⟬ Há # pessoas onlines! ⟭】 (antes era o canal de voz).\n\n"
        "**Novo na v1.46.0**\n"
        "• **Saíram da Kiza** (agora da Solaris): tíquetes, o sistema de parcerias (`/parceria`, portal, `/prospectar`) e os painéis da equipe (`/setup-equipe`, `/administracao`, `/central-adm`). Os botões antigos de tíquete mostram o caminho novo (`ANUBIS_CONVITE` define o link; sem ele, vai para o site da ANÚBIS).\n"
        "• **Aviso de versão ao mural da ANÚBIS:** ao subir uma versão nova, a Kiza avisa a Solaris por canal assinado e ela publica no mural, uma vez só (usa `ANUBIS_URL` e `ANUBIS_SEGREDO`).\n\n"
        "**Novo na v1.45.0**\n"
        "• **Campanhas da ANÚBIS** (sem comando novo): a Kiza consulta o site a cada 5 min, publica as campanhas **autorizadas** e informa o resultado. Mega só em mega parceria; 20 h de freio por servidor; nada sem autorização. Fica desligado até `ANUBIS_SITE_URL` e `ANUBIS_SITE_SEGREDO` serem definidos.\n\n"
        "**Novo na v1.44.0**\n"
        "• **`/rede publicar`** (Admin, permissão `settings.manage`): publica a lista no canal ♊☏-servidores-☏♊ e, se rodar de novo, **edita** a mesma mensagem. Se a Kiza não achar o canal, escolha-o em `/setup` → **Servidores**. O texto e o estado de cada comunidade (no ar / em breve) ficam em `cogs/rede.py`.\n\n"
        "**Novo na v1.43.0**\n"
        "• **`/zoeira`**: `anunciar <texto>` (Staff, permissão `zoeira.anunciar`), `receber` (liga/desliga o cargo da zoeira em si) e `painel` (Admin: cria o cargo e publica o botão). **Antes:** `/setup` → canal **Zoeira** (canal só dela, nunca o do changelog ou de outra função) e `/zoeira painel`. Regras: só o cargo da zoeira é marcado, sem links nem menções, 6 por dia, 30 min entre anúncios (1 h por pessoa), tudo na auditoria e botão de apagar para a Staff.\n"
        "• **Mute do jogo no Discord:** quem é silenciado no jogo entra na lista, num caso (`mute`/`desmute`), na auditoria e no log de moderação; o chat do Discord deixa de ir ao jogo para essa pessoa (🔇 na mensagem). O bot só **registra**: não silencia no Discord sozinho.\n"
        "• Falha ao carregar extensão ou sincronizar comandos agora vira aviso no log geral e item em `/seguranca auditoria`.\n\n"
        "**Moderação do Discord (v1.42.0)**\n"
        "• **`/timeout`** tem dois atalhos com o mesmo efeito: **`/mutar`** e **`/silenciar`** (`membro duracao motivo`). Duração: `30s`, `10m`, `30min`, `30 minutos`, `2h`, `2 horas`, `1d`, `1h30m` (de 10 s a 28 dias; sem unidade não vale).\n"
        "• Se o Discord recusar, a Kiza diz **por quê** (permissão ou hierarquia, 2FA, alvo Administrador, pessoa que saiu) e anota no log do bot. `/remover-timeout` agora só vale para quem está em timeout e respeita o nível (staff não desfaz o de outro staff).\n"
        "• **Painéis da Administração e da Staff:** botões **Timeout**, **Tirar timeout** e **Histórico** (o do Helper tem **Histórico**). Usam as mesmas regras dos comandos. **Republique os painéis** (`/administracao setup`) para os botões novos aparecerem.\n"
        "• `/timeout`, `/remover-timeout`, `/kick` e `/limpar` agora ficam na **auditoria** (inclusive tentativas barradas e falhas). Permissões novas para o dono ajustar em `/permissoes`: `moderation.timeout`, `moderation.untimeout`, `moderation.kick`, `moderation.purge` (padrão: Staff, como antes); o `/warn` usa `punishment.warn` e `/avisos`/`/caso` usam `player.view`.\n"
        "• Cargo cosmético (Kitsune, Booster, LV, cor, clã) acima do Staff **não barra mais** a staff. O que o Discord exige continua: o cargo da **Kiza** precisa estar acima do cargo mais alto de quem será moderado. `/configuracao` e `/seguranca auditoria` agora mostram quando isso (ou **Moderar Membros**) está errado.\n\n"
        "**`/infolastupdate`:** este guia. Para a próxima atualização é só reescrever `textos_novidades.py`.\n\n"
        "**Mudaram de formato (imagem):** `/perfil`, `/rank`, `/ranking`, `/info`, `/fidelidade`.",
    ),
]
