<!-- fontes: config.py (CANAIS_CONFIG, CANAIS_POR_NOME, MC_CANAIS_PADRAO, CARGOS_BASE, GRUPOS_CARGOS, CORES_NIVEL, RANKS, PINGS, CATEGORIAS_TICKET, TIERS_VISIBILIDADE, NIVEL_*), seed_vulpus.json, cargos_visual.json, utils/estrutura_equipe.py, textos_admin.py, textos.py (BOAS_VINDAS_*, DM_BEM_VINDO_*, INFOS_*, KITSUNE_*, COMANDOS_*, DUVIDAS_*), cogs/kitsune_extras.py, cogs/apoio.py, cogs/entrada.py, cogs_minecraft/README.md, cogs_minecraft/clas_discord.py -->

# Canais e cargos da VULPUS (Discord)

Regra geral: a maioria dos canais públicos é escolhida por /setup e os nomes podem variar; quando não há nome fixo, abaixo vem a função. Nomes com emoji e "・" são os reais conhecidos no código.

## Por onde começar (onboarding)
1. Entra no servidor e ganha o cargo Visitante (e o cargo Novato por 7 dias; novato_dias, configurável, 0 desliga).
2. Canal de boas-vindas: a Kiza posta "Uma nova raposa chegou!" marcando a pessoa e o cargo 🚪 Porteiro (para a equipe receber). Quem ligou o ping Boas-vindas também é avisado. Rodapé: "Você é o membro nº N".
3. Canal de verificação (no seed, o mesmo canal das regras): ler as regras e clicar "Li e aceito" para virar Membro.
4. DM de boas-vindas (dm_boas_vindas, ligado): Kiza explica como entrar no Minecraft Bedrock: Jogar > Servidores > Adicionar servidor, nome Vulpus, endereço e porta do servidor, salvar e entrar. Na primeira vez a tela fica preta com um código: usar /minecraft vincular no Discord. Dicas: se travar, ver o canal ✅・log-in (botão ❓); todo dia o /daily dá Caudas; pings ligados dão bônus. Botões: Abrir no Minecraft, Ir para os pings, Ir para o log-in. Só é enviada uma vez; só chega se a DM estiver aberta.
5. Escolher cargos no canal de cargos (cores, gênero, DM, idade) e dar um oi no chat.
6. Servidores de Minecraft (config.py): principal plus-01.bedhosting.com.br porta 27151; alternativo vulpus.bedrock.net.br porta 27151. Endereço atual também no canal 🚪・ip-e-porta. Site: https://site-production-f47b.up.railway.app (a página /entrar abre o Minecraft já com o servidor).
- Saída: canal de adeus ("Uma raposa foi embora").

## Canais públicos e de comunidade
Visibilidade configurável por /setup (tiers: Público, Membro ou acima, Helper ou acima, Staff ou acima, Só Admin). Públicos aparecem até para quem não verificou (só Staff/Admin postam).
- Boas-vindas, Adeus, Regras, Verificação, Painel de cargos, Painel de tickets: canais de função por /setup; no seed regras e verificação são o mesmo canal. Nomes variam.
- Infos (fórum ou texto): apresentação "Bem-vindo(a) à toca do Vulpus!" (Minecraft Bedrock, sem pay-to-win, por onde começar).
- Comandos: guia dos comandos da Kiza. Use comandos ali. /ajuda mostra o resumo em qualquer lugar.
- Dúvidas (fórum ou texto): perguntas frequentes; antes de abrir post novo, olhar lá. Posts de fórum recebem thread automática "Dúvida de <nome>" / "Sugestão de <nome>".
- Chat principal: pergunta do dia (padrão 19h, 50 Caudas pra quem responder), drops de Caudas (até 3 por dia, 30 a 80), conversa com a Kiza.
- Pérolas: mural das mensagens mais curtidas (3 reações ⭐ por padrão).
- Pings: painel para escolher quais avisos receber.
- Sugestões: onde sugerir. Sugestão útil aprovada dá o cargo Sugestor. No seed o canal de sugestões está sem valor (não configurado).
- Enquetes: "📊・enquetes-do-servidor": só Kitsunes votam; o resultado vira sugestão para a staff.
- Lore: história da Kiza (7 capítulos, último em 18/11/2026). Changelog: novidades da Kiza e do servidor. Updates do Minecraft: changelog do jogo.
- Placares: ranking de call, maior sessão de jogo, mais tempo de jogo, duelos.
- Bump: onde lembrar do /bump do DISBOARD (dá Caudas e XP extra; a cada 2 h).
- Midia / Publicações: a Kiza reage a imagens e vídeos; publicações contam para a fidelidade (máx. 2 por 24 h, 1 por 10 min).
- Transparência: decisões e explicações da equipe, em canal público.
- Negociações (fórum): anúncios de venda 💰, compra 🛒 e troca 🔄, pagos em Caudas dentro do jogo.
- Feedbacks: dar feedback pelo canal "dar-feedback" (painel com botão ou /feedback enviar); a staff lê no canal "feedbacks".
- Central de Divulgação: painel onde se posta vídeos (/divulgar); pedidos são privados.
- Doações e metas: "💖・doações": metas do mês, mural, PIX (/doar, /apoiar). Agradecimentos de apoio confirmado: "💖・apoiadores-amo-vcs" (sem ele, vão ao canal de doações).
- Seja um Kitsune: "🦊⧽﹎seja-um-kitsune": painel do VIP e dos Boosters (/kitsune).
- Honeypot (canal-isca): canal de segurança; NÃO escrever (expulsa).
- Aviso fixo: "Em construção" para áreas ainda sendo preparadas.

## Minecraft no Discord
- 💬・chat-bridge: chat do jogo (mensagens, entradas, saídas, mortes, sequências, níveis, conquistas) e do Discord juntos. Kitsune aparece com a foto do Discord; os demais com cara cinza.
- 🚪・ip-e-porta: painel com os dois endereços, passo a passo e status (quem está jogando).
- ✅・log-in: botões Vincular conta, Minha conta, Como funciona; registro de logins.
- 📖・histórico: clãs que nascem e guerras (começo e fim).
- Canal de voz "🟢 Online | (N) 🦊": o nome mostra quantos jogam agora.
- Chat de voz por proximidade: sala de entrada; quem está a até 48 blocos de você no jogo cai na mesma sala (sai com 64). Pausa com /proximidade pausar; precisa de conta ligada.
- Clãs (nível 7, líder pode criar): categoria própria com 💬・chat, 📢・avisos (só o líder escreve) e 🛠️・painel-do-líder (líder e equipe).
- Códigos: resgatar com /resgatar ou no jogo (Miscelânea > Resgatar código).

## Toca Kitsune (só Kitsunes)
- Categoria "🦊 Toca Kitsune": chat "🦊・kitsunes", "Mural dos Kitsunes", sala de voz "➕ Criar sala Kitsune": entrar nela cria uma sala de voz só sua (nome "🦊 ..."), apagada depois de 20 s vazia. Padrão: até 10 salas ao mesmo tempo.

## Área da equipe (só quem tem cargo de equipe)
Membro comum não vê. Cinco áreas, cada uma com uma responsabilidade:
- 📌 CENTRAL DA EQUIPE (toda a equipe): 📢・avisos-equipe (só Admin escreve), 📖・central-de-documentacao (leitura), 💬・chat-equipe.
- 🌿 OPERAÇÕES — HELPERS (toda a equipe): 📖・guia-helper, 🛠️・painel-helper (buscar jogador, regras, escalar caso), 📞 Call Helper.
- 🛡️ OPERAÇÕES — STAFF (Admin, Header Staff, Staff): 📖・guia-staff, 🛠️・painel-staff, 📥・escalonamentos (casos dos Helpers), 🔎・investigacoes (alertas e denúncias, só Admin escreve, thread de provas), 📁・arquivo-de-casos, 📜・log-modo-staff, 📞 Call Staff.
- 👑 LIDERANÇA (Admin e os dois Headers): 📖・guia-lideranca, 💬・chat-lideranca, 📞 Call Headers. O Header Helper não vê as investigações da Staff.
- 🔐 ADMINISTRAÇÃO (só Admin): 🛠️・painel-admin, 📋・auditoria, ⚖️・registro-de-decisoes, 📜・logs-punicoes, ⚖️・aprovacoes (2º administrador), 🔒・canal-do-dono (só o dono).
- 📋 LOGS E PROVAS (só equipe): logs-gerais, logs-de-mods e provas, onde a Kiza grava os registros.
- Desde 04/12/2026 o ARQUIVO DA EQUIPE, as SOBRAS, as cortes encerradas e o antigo "Quarto do KOPE" (tralhas-do-adm) foram preservados no ARQUIVO INSTITUCIONAL da Matriz (servidor da ANÚBIS) e retirados da VULPUS. A categoria de suporte (antes MISC) agora se chama AJUDA: suporte, tíquetes, dúvidas, sugestões e feedback.

## Cargos
Hierarquia da equipe: Dono > Admin > Header Staff > Staff > Header Helper > Helper. Níveis de permissão do bot: 0 Membro, 1 Helper, 2 Staff, 3 Admin (Headers contam como Staff e Helper).
- Visitante: cargo de quem acabou de entrar; vê só o público. Sai ao aceitar as regras.
- Membro: após "Li e aceito". Pode personalizar cargos, abrir tickets, usar comandos.
- Novato: por 7 dias depois de entrar (configurável), tirado sozinho.
- Kitsune: VIP cosmético por PIX (R$ 15/mês por padrão). 2x XP, Toca Kitsune, votar em enquetes, mural, cantinho no jogo. Sem vantagem de poder. Cargo espelha o selo do jogo; selo aparece no jogo depois de /minecraft vincular.
- Booster: quem impulsiona o servidor (selo ✦ Booster rosa no chat do Minecraft, cores animadas, +2 casas, bandeira). Boost não dá Kitsune.
- Apoiador: quem já doou por PIX (Kiza dá sozinha). Sugestor: sugestão útil aprovada pelo dono.
- Porteiro (🚪 Porteiro): marcado nas boas-vindas para a equipe receber quem chega. Exilado (🚫 Exilado): tag de quem está em exílio no Minecraft; não tira acesso.
- Helper: dado pela staff no ticket "Solicitar rank" (metas de fidelidade). Header Staff / Header Helper: líderes. Staff e Admin: dados pela equipe; Admin e Dono do Minecraft só dentro do jogo, nunca vêm do Discord.
- O Discord manda: com conta do jogo ligada, o cargo de equipe vira selo no jogo em até 1 minuto; perdeu aqui, perde lá.
- Cargos de nível (XP): um cargo por nível de 1 a 20 (ladder tipo "LV 01" a "LV 20"; nomes exatos podem variar), no seed são 20 ids. Ranks por nível: 🌱 Filhote (0), 🦊 Raposinha (5), 🍂 Raposa Andarilha (10), 🌙 Raposa Lunar (15), ✨ Raposa de Nove Caudas (20). XP para subir do nível n: 5n² + 50n + 100. Ganha nível × 25 Caudas ao subir.
- Separadores visuais: "🍂 ━━━━━━", "🦊 VULPUS", "━━━━━━ 🍂" (equipe), "✦ INFO ✦", "✦ CORES ✦", "✦ LOVE ✦" (níveis), "✦ MEDALHAS ✦". Só aparecem em quem tem cargos do grupo.

## Painel de cargos (tudo opcional; um por grupo)
- 🎨 Cores do nome. Livres desde o início: Oceano 🌊, Selva 🌿, Morango 🍓, Manteiga 🧈. Por nível: Pêssego 🍑 (3), Melancia 🍉 (5), Lavanda 💜 (8), Nebulosa 🔮 (10), Menta 🍃 (12), Moon 🌙 (15), Cereja 🍒 (18), Sun ☀️ (20), Rubi ❤️‍🔥 (25), Aurora 🌌 (30), Âmbar 🔶 (35), Galáxia 🌠 (40), Nove Caudas 🦊 (50). O seed tem 8 cores no painel; o resto a Kiza cria sozinha se faltar.
- 🦊 Como você se identifica: Garoto 💙, Garota 💗, Não-binário 💛.
- 📨 Mensagens diretas: DM liberada 📬, DM fechada 📪.
- 🎂 Faixa etária (só identificação, não muda permissões): +18 🔞, -18 🌱.
- Se o cargo não muda: ele precisa estar abaixo do cargo da Kiza (avisar a staff).

## Pings (cargos de aviso, no canal de pings)
Cada ping ligado soma +10 Caudas e +10 XP no /daily do Discord e na diária do Minecraft, e soma com os outros (padrão, configurável). Pings: 📢 Avisos, 📝 Changelog do Discord, ⛏️ Changelog do Minecraft, 🎉 Eventos, 👋 Boas-vindas, 🎮 Chamar para jogar, 📊 Enquetes, 🎁 Sorteios, 🌙 Lore da Kiza, 🚀 Bump. /pings meus mostra os ligados. /bump-avisos liga/desliga a menção do bump.

## Onde pedir ajuda / reportar / sugerir / divulgar
- Dúvida sobre o servidor: canal de dúvidas, ou ticket "Dúvida". Dúvida do jogo: botão "Dúvidas" no menu (50 respostas).
- Bug ou problema do jogo: ticket "Outro" ou "Dúvida" (a Kiza manda isso quando não sabe).
- Denunciar jogador: /vulpus:denunciar no jogo ou ticket "Denúncia" (com print/vídeo).
- Parceria: ticket "Parceria". Pedir Helper: ticket "Solicitar rank". Saldo do feedback: ticket "Receber feedback saldo".
- Sugerir: canal de sugestões (ou enquetes se for Kitsune). Feedback do servidor: /feedback enviar ou canal dar-feedback.
- Divulgar vídeo do servidor: Central de Divulgação (/divulgar). Anunciar venda/troca: fórum de Negociações. Postar print/mídia: canal de mídias ou publicações. Divulgar outro servidor: proibido.
- Punido injustamente: ticket. Aniversário errado: ticket.
- Papo geral: chat principal. Chamar a galera para jogar: marcar @Chamar para jogar no canal de pings.

## Não documentado / falar com a staff
- Nomes exatos (com emoji) dos canais configurados por /setup (regras, verificação, cargos, tickets, boas-vindas, adeus, infos, comandos, dúvidas, chat, pérolas, pings, sugestões, placares, doações, feedbacks, mídias, publicações, transparência, negociações, bump): não estão fixos no código; o nome pode variar.
- IDs e nomes dos cargos de nível, de equipe (Helper/Staff/Admin) e dos 20 níveis no Discord real: só ids no seed, sem nomes. Nomes exatos podem variar.
- Quem exatamente vê cada canal público: depende de Aplicar permissões no /setup (tiers acima).
- Calls de voz públicas, canais de eventos e canais de sorteio: não achei.
