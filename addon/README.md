# Addon Vulpus

Addon de Minecraft Bedrock do servidor **Vulpus**, com a Kiza (a raposa kitsune) falando com a galera.

- **O que tem:** um menu próprio, com a imagem "VULPUS" no topo, a logo no meio e 5 botões de cada lado:
  - à esquerda: Spawn, Casas, TPA, Voltar e Perfil;
  - à direita: Caudas, Leilão, Clã, Ajustes e Regras;
  - um botão extra da Staff (a coroa), que só a staff vê.
- **Novidades da versão 0.2.0:** níveis e ranks iguais aos do Discord, cargos e selos sobre a cabeça, um placar do lado da tela (scoreboard lateral), 5 temas para o menu (3 deles do selo Kitsune), símbolos próprios (glyphs), o leilão, um chat com selo e nível, **clãs** (tag, base protegida, banco, guerras e alianças) e o **visual Kitsune** (apelido e nome colorido).
- **Versão do jogo:** Bedrock **1.26.52**.
- **Peças:** três packs.
  - `vulpus_bp`: o pack de comportamento (os sistemas). Não precisa de experimento;
  - `vulpus_rp`: o pack de recursos (o visual do menu, do placar e os glyphs);
  - `vulpus_chat_bp`: o pack **Vulpus Chat**. É opcional e **precisa do experimento "APIs Beta"** (veja "O chat").
- **Sem pay-to-win:** nada no addon é vendido nem exclusivo de quem paga. O selo Kitsune (comprado no Discord ou dado por um dono) é só enfeite.

## O que precisa ter no computador

Só para gerar o pacote ou mexer no addon. Para jogar, basta o Minecraft.

1. **Python 3** com a biblioteca **Pillow** (as texturas usam). Instale pelo site python.org e depois rode `pip install pillow`.
2. **Node.js** (site nodejs.org). Ele serve para conferir os scripts.
3. Na pasta `addon`, rode uma vez (e de novo sempre que o `package.json` mudar):

   ```
   npm install
   ```

Todos os comandos abaixo são digitados num terminal aberto **dentro da pasta `addon`**.

Os `npm run` de build, dev, texturas, glyphs e verificar chamam o `python` do sistema. Se o terminal disser que o Python não existe (ou abrir a Microsoft Store), instale o Python do python.org marcando **Add python.exe to PATH**.

## Como testar no jogo

### Jeito 1: o pacote pronto (mais fácil)

1. Gere o pacote:

   ```
   npm run build
   ```

   Ele confere tudo antes. Se algo estiver errado, ele para e diz o quê. Se der certo, cria a pasta `dist/` com:
   - `Vulpus.mcaddon`: os três packs juntos (é o que você usa);
   - `Vulpus_BP.mcpack`, `Vulpus_RP.mcpack` e `Vulpus_Chat.mcpack`: cada pack sozinho.
2. Dê **dois cliques** em `dist/Vulpus.mcaddon`. O Minecraft importa os três packs. Importar não liga nada em mundo nenhum.
3. Crie um mundo (ou edite um que já existe):
   - em **Pacotes de comportamento**, ative o **Vulpus**;
   - o pacote de recursos **Vulpus** entra junto. Se não entrar, ative em **Pacotes de recursos**;
   - o **Vulpus Chat** só se o mundo tiver "APIs Beta" (veja "O chat"). Sem ele, o resto funciona igual e o chat fica o normal do jogo.
4. Entre no mundo. Você recebe o item **Menu do Vulpus**. Use o item (botão direito ou tocar e segurar) ou digite `/vulpus:menu`.

Ao importar uma versão nova com o mesmo número, o jogo pode manter a antiga. Nesse caso, use o Jeito 2.

### Jeito 2: modo de desenvolvimento (para testar mudanças rápido)

1. **Feche o mundo** no jogo.
2. Rode:

   ```
   npm run dev -- --mundo "Testes Claude"
   ```

   Isso copia os três packs para as pastas de desenvolvimento do jogo e ativa o BP e o RP no mundo "Testes Claude".
   - Para ativar também o chat, acrescente `--chat`. Só faça isso num mundo que já tem "APIs Beta" (de preferência um mundo novo, de teste).
   - Antes de mexer no mundo, ele guarda uma cópia dos arquivos de packs do mundo (os `.bak`).
   - Sem o `--mundo`, ele só copia os packs; aí você ativa no mundo pelo jogo.
   - Para ver o que ele faria sem mexer em nada, acrescente `--simular`.
3. Abra o mundo de novo. Toda vez que mudar algo, repita os passos 1 a 3.

## Níveis e ranks

- O XP sobe **3 por minuto ativo** (andando, não parado/AFK) e **15 na diária**. Nada mais dá XP por enquanto, e o selo Kitsune não multiplica.
- Para subir do nível n para o n+1 são `5n² + 50n + 100` de XP (a mesma conta do Discord).
- Ranks:

| Nível | Rank |
|---|---|
| 0 | Filhote |
| 5 | Raposinha |
| 10 | Raposa Andarilha |
| 15 | Raposa Lunar |
| 20 | Raposa de Nove Caudas |

- Ao subir de nível aparece uma mensagem; ao trocar de rank aparece um título na tela e um aviso para todo mundo.
- **Sobre a cabeça** (nameTag) ficam 2 linhas: o selo com o cargo ou o rank e o nível, e embaixo o nome.
- **Cargos:** Admin (operador ou tag `vulpus:admin`), Header Staff (`vulpus:staff_header`), Staff (`vulpus:staff`), Header Helper (`vulpus:helper_header`) e Helper (`vulpus:helper`). O cargo aparece no lugar do rank. Header Staff conta como Staff (abre o painel); Helper e Header Helper são selo e não abrem o painel. Ordem: Dono › Admin › Header Staff › Staff › Header Helper › Helper.
- **Ponte de cargos (Discord manda):** com o vínculo feito, o bot diz a cada soma qual cargo a pessoa tem no Discord e o jogo põe a tag (`sistemas/cargos_discord.js`; liga e desliga em Staff › Configurações › Vínculo). Admin nunca vem do Discord; a ponte só tira o que ela mesma pôs (`vulpus:cargo_discord`) e nunca rebaixa um cargo dado à mão.
- **Kitsune:** a tag `vulpus:kitsune` põe o selo Kitsune. É só enfeite.
- Em **Perfil > Nível e ranks** (ou `/vulpus:nivel`) aparecem o seu nível, os ranks, o ranking e como ganhar XP. O lugar do antigo botão Nível no menu agora é do **Clã**.

## Placar do lado e tema

- **Scoreboard lateral (placar do lado):** uma caixinha no lado direito da tela com o rank, o nível, a barra de progresso, as Caudas, quem está online e as coordenadas. Liga e desliga em **Ajustes** ou com `/vulpus:hud`. A staff escolhe se começa ligada para quem nunca mexeu.
- **Tema do menu:** em **Ajustes > Tema do menu** (veja "Temas do menu" logo abaixo).

- **Durabilidade no HUD:** na mesma caixa, uma linha por item que o jogador escolher em Ajustes > Durabilidade no HUD: **mão**, **escudo/mão secundária**, **capacete**, **peitoral**, **calça** e **botas** (padrão: mão e as 4 peças; "Picareta 82%", só se o item tem durabilidade; verde acima de 50%, amarelo de 20 a 50%, vermelho abaixo de 20%; conta elytra e o conjunto do Ecos; pode marcar tudo). Abaixo de 10% sai um aviso curto no chat (uma vez por item/peça, de novo só se for consertado acima do limite + 3 pontos, e um segundo aviso na faixa crítica) com som baixo (`note.bass`, respeita os sons do jogador). Não usa a barra de ação, não pausa nada. O modo é Placar e aviso (padrão), Só aviso ou Desligado (o aviso funciona até com o placar desligado e cobre mão, escudo e peças). Criativo e espectador não veem nada. A staff configura em Staff > Configurações > Durabilidade no HUD (`durabilidadeHudLigado`, `durabilidadeAlertaLimite` 0-50, 0 = sem alerta). Código em `sistemas/durabilidade.js` e `textos/durabilidade.js`; `sistemas/hud.js` só chama a cada ciclo de 10 ticks, com cache por jogador (typeId+dano) para não refazer texto nem reenviar o título sem mudança. Só aparece no HUD normal (minigame, Ecos e Intervalo têm conjuntos próprios). Teste: `teste_durabilidade.mjs`.

## Temas do menu

São 5 temas. Cada um troca o painel, o cabeçalho, os botões (normal, mouse em cima e apertado), o X, o divisor, o título VULPUS e a raposa do meio. A prévia de todos está em `docs/previas/temas.png`.

| Tema | Quem usa | Como é |
|---|---|---|
| **Laranja** | todos | o de sempre: marrom com laranja |
| **Black** | todos | preto com brilho laranja (mesma raposa) |
| **Sakura** | selo Kitsune | rosa-cerejeira, pétalas nos cantos, raposa rosa com flores na orelha |
| **Lunar** | selo Kitsune | azul-noite e prata, estrelinhas, raposa prateada de olhos acesos com a lua entre as orelhas |
| **Espírito** | selo Kitsune | roxo com fogo-fátuo azul, raposinha na frente de nove caudas em chama |

- **Como trocar:** **Ajustes > Tema do menu** mostra os 5, com a raposinha de cada um. Toque num tema: o menu reabre já com ele.
- **Sem o selo Kitsune**, Sakura, Lunar e Espírito aparecem com cadeado; tocar neles explica que é um mimo de quem apoia a toca no Discord. É só visual: não muda nada no jogo.
- **Perdeu o selo?** Na próxima vez que abrir o menu, o tema volta para o Laranja sozinho (com um aviso no chat).
- O placar do lado continua laranja em todos os temas. Formulários com campos continuam com o visual normal do jogo.
- **Para mexer na arte:** as cores e os desenhos ficam em `tools/gerar_temas.py`. Rode `npm run temas` para refazer as texturas e a prévia. Imagem trocada à mão não é sobrescrita (só com `--forcar`).
- **Custo:** em vez de montar o menu 5 vezes (um por tema), só as imagens do tema são repetidas. O Hub monta ~360 peças e cada botão de lista ~27; com 5 cópias do menu seriam ~790 e ~60.

## O chat (pack Vulpus Chat)

- Cada mensagem sai assim: `selo [nível] Nome » mensagem`, com a cor do cargo no nome.
- Ninguém consegue falsificar selos colando os símbolos na mensagem: eles são removidos.
- Ele usa uma parte do Minecraft que ainda está em teste (Beta). Por isso:
  - o mundo precisa do experimento **APIs Beta** (Editar mundo > Experimentos);
  - depois de ligado, o mundo fica marcado como experimental **para sempre**. **Teste primeiro num mundo novo**, nunca no mundo principal;
  - sem o experimento, o jogo recusa só o pack do chat; o resto do addon funciona.
- **Num servidor (BDS):** copie a pasta `vulpus_chat_bp` para `behavior_packs` do servidor, ponha o pack no `world_behavior_packs.json` do mundo e ligue o Beta no mundo (abra uma cópia do mundo no jogo, ligue "APIs Beta" e suba de volta).
- **A cada atualização do Minecraft** o chat para de carregar até trocar a versão Beta. É só isso:
  1. em `vulpus_chat_bp/manifest.json`, troque `"2.11.0-beta"` pela versão beta nova (ela aparece no aviso do Registro de conteúdo ou nas notas da versão);
  2. em `package.json`, troque o `@minecraft/server-beta` para `npm:@minecraft/server@<versão beta nova>.<versão do jogo>-stable` e rode `npm install`;
  3. rode `npm run check` e `npm run build`. O build avisa se as duas versões não baterem.

## A ponte com o Discord (pack Vulpus Ponte)
Só vale no **servidor dedicado (BDS)**. O mundo no cliente (jogo comum) não tem rede para isso: lá a ponte simplesmente não existe e ninguém é bloqueado.

**Como funciona.** O pack `vulpus_ponte_bp` é só um repassador: o addon principal pede por script event (`vulpus:ponte_req`), ele faz a chamada HTTP ao bot da Kiza e devolve a resposta em pedaços (`vulpus:ponte_res`). O endereço e o token ficam nos arquivos de segredo do servidor, nunca no repositório. Ele também vê o chat (evento beta) e repassa cada mensagem ao addon principal, e cala quem está com a tela preta.

**O que vai e volta:**
- do jogo para o Discord (canais do bot): mensagens, entradas, saídas (com a duração da sessão), mortes (com a causa e quem matou), **sequências de abates** (3, 5, 7, 10 e depois de 5 em 5, e quem encerra uma sequência), subidas de nível, conquistas, clãs que nascem e morrem e guerras que começam e terminam; a cada minuto, o status (quem está online) para o painel de IP;
- do Discord para o jogo: o que se escreve no canal da ponte aparece no chat (`[Discord] Nome » texto`).
- **Minigames ficam de fora** das mortes e das sequências de abates.

**Vínculo obrigatório (login).** Com a ponte presente e `vinculoObrigatorio` ligado (painel da staff, grupo *Vínculo com o Discord e ponte do chat*), quem não ligou a conta fica com a **tela preta**, parado, protegido e com um **código** na tela; no Discord vale `/minecraft vincular`. Ao ligar, a tela volta e as **Caudas e o XP dos dois lugares são somados** e passam a ser os mesmos (a cada `vinculoSyncSeg` segundos o jogo manda o que ganhou e recebe o total do Discord; cada envio tem uma chave única, então um reenvio nunca soma duas vezes).
- **Permanência:** o vínculo fica gravado no jogador (`dados.vinculo`) e no banco do bot. Quem já está ligado entra mesmo com o bot fora do ar; quem nunca ligou espera. Se o id do jogador mudar (mundo copiado, servidor novo), o addon recupera os dados pelo mesmo nome (`core/db.js`, *adotarDadosAntigos*) e o bot reconhece a conta pelo nome.
- A staff pode desligar o bloqueio no painel (a ponte do chat tem chave própria) e desvincular alguém com `/minecraft desvincular` no Discord.

**Kitsune só pelo jogo.** O selo (tag `vulpus:kitsune`, com ou sem prazo de `kitsune_tempo.js`) é a fonte da verdade: a cada soma o jogo manda `{ativo, ate}` ao bot, que põe ou tira o cargo Kitsune do Discord; o status leva também a lista de selos com prazo (inclusive de quem está offline).

**Subir de nível ficou mais difícil:** como o XP agora vem do jogo e do Discord, `xpPorMinuto` caiu de 3 para 2 e `xpDiaria` de 15 para 10 (os níveis de quem já jogou não mudam; a staff ajusta no painel).

**Para ligar num servidor** (a hospedagem usa o mesmo formato):
1. copie `vulpus_ponte_bp` para `development_behavior_packs/` e ponha o pack no `world_behavior_packs.json` do mundo (junto com o addon e o chat; o mundo precisa de "APIs Beta");
2. crie a pasta `config/<uuid do MÓDULO de script do pack>/` (em `vulpus_ponte_bp/manifest.json`, `modules[0].uuid`) com três arquivos:
   - `permissions.json`: `{ "allowed_modules": ["@minecraft/server", "@minecraft/server-net", "@minecraft/server-admin"] }`
   - `variables.json`: `{ "ponte_url": "https://endereco-publico-do-bot" }`
   - `secrets.json`: `{ "ponte_auth": "Bearer <o mesmo MC_BRIDGE_TOKEN do bot>" }`
   (a pasta precisa ter o `permissions.json` próprio; sem ele o jogo recusa o pack);
3. no bot, defina `MC_BRIDGE_TOKEN` e gere um domínio público (veja `cogs_minecraft/README.md`).
Sem a configuração, o pack responde `sem_configuracao` e o addon segue como se a ponte não existisse (ninguém fica preso: só quem nunca ligou fica esperando se a ponte existir mas o bot não responder).

## Leilão

Compra e venda de itens por Caudas, entre as pessoas do servidor. Abre pelo botão **Leilão** do menu ou por `/vulpus:leilao`.

- **Vender:** segure o item na mão e use "Vender item da mão" (ou `/vulpus:vender <preço>`). O item sai da mão e vai para o leilão.
- **Comprar:** por categoria, por busca (sem precisar de acento) ou por ordem de preço, em páginas de 8. Cada anúncio mostra o item, os encantos, o nome, o vendedor, o tempo que falta e quanto o mesmo item costuma sair (pelas últimas vendas).
- **Meus anúncios:** os seus anúncios ativos; dá para cancelar (o item volta para o inventário; se estiver cheio, fica na caixa de retirada).
- **Caixa de retirada** (`/vulpus:caixa`): ali chegam os itens que venceram ou foram cancelados/removidos e as Caudas das vendas, mesmo com você offline. Nada é apagado: o item fica na caixa até você retirar. Quando tem algo, o botão do menu mostra "Leilão (n)".
- **Histórico:** o que aconteceu com os seus anúncios e compras.
- **Valores padrão** (a staff muda em Staff > Configurações > Leilão):

| O quê | Padrão |
|---|---|
| Taxa para anunciar (não volta) | 1% do preço, no mínimo 1 Cauda |
| Taxa da venda (sai da economia) | 5%: quem vende recebe 95% |
| Preço | de 1 a 1.000.000 Caudas |
| Anúncios por pessoa | 5 |
| Duração do anúncio | 48 h (depois vai para a caixa de retirada) |
| Itens na caixa de retirada | 54 (com a caixa cheia, não dá para anunciar) |

- **Não dá para anunciar:** no modo Criativo, o item do menu e itens travados no inventário.
- **Staff** (Staff > Leilão (staff), ou o botão da staff dentro do leilão): ver e remover qualquer anúncio (o item vai para a caixa do dono), ver o log e cuidar da lista "Para conferir".
- **Como o item é guardado:** cada item vira uma "estrutura" do mundo, guardada inteira (encantos, nome, livros, conteúdo de shulker). Para isso o addon usa o bloco de bedrock em (0, -64, 0) do Overworld e uma área sempre carregada chamada `vulpus_armazem`. **Não mexa nesse bloco nem nessa área.** O baú aparece e some no mesmo instante; ninguém consegue pegar nada dele.
- **"Para conferir":** se uma operação foi interrompida (o servidor caiu no meio, por exemplo), o lote vai para essa lista da staff, com o motivo. Antes de clicar em "Devolver", confira se a pessoa já não está com o item no inventário, senão ele duplica.
- **Backup:** restaure sempre o mundo **inteiro** de uma vez. Voltar só uma parte (o mundo sem as estruturas, ou o contrário) deixa o registro dos anúncios e os itens guardados desencontrados, e esses lotes vão para "Para conferir".

## Clãs

O clã é a turma de cada um na toca. Abre pelo botão **Clã** do menu ou por `/vulpus:cla`.

- **Criar:** custa 500 Caudas. Escolha um nome (3 a 24 letras), uma **tag de 3 letras ou números** (ex.: `RDL`) e a cor. A tag aparece **antes do nome sobre a cabeça** e **no chat** (com o pack do chat). Nomes e tags com palavrão são recusados; tag e nome não se repetem ("Raposas da Lua", "raposas-da-lua" e "RaposasDaLua" contam como o mesmo nome). O nome usa só letras do nosso alfabeto (com acento), números, espaço e `_ ' . -`.
- **Um clã por pessoa.** Para entrar: aceite um convite (vale 5 min; `/vulpus:claaceitar`) ou procure um clã em "Procurar clãs": se estiver **aberto**, entra na hora; se estiver **fechado**, fica um pedido para alguém do clã aprovar.
- **Cargos:** Líder, Vice, Oficial, Membro e Recruta (quem entra começa como Recruta). O Líder pode tudo e escolhe, em Ajustes do clã > Cargos e permissões, o que cada cargo pode e quanto pode sacar do banco por dia:

| Permissão | Padrão |
|---|---|
| Construir e mexer na base | Vice, Oficial, Membro (Recruta não) |
| Convidar e aprovar pedidos | Vice, Oficial |
| Expulsar e promover (só quem está abaixo) | Vice; Oficial só expulsa |
| Sacar do banco | Vice (5.000/dia), Oficial (1.000/dia) |
| Base, proteções e casas do clã | Vice |
| Guerras e alianças | Vice |
| Editar o clã e subir de nível | Vice |

- **Passar a liderança** pede confirmação (quem passa vira Vice). **Dissolver** pede duas confirmações: o banco volta inteiro para quem lidera, a base some e uma guerra em andamento conta como rendição.
- **Banco:** qualquer membro deposita (`/vulpus:cladepositar <valor>`); sacar só com permissão e dentro do limite do dia. O extrato mostra os últimos 30 movimentos. O banco paga a subida de nível, a guerra, as casas do clã e a mudança da base.
- **Nível (1 a 8):** o clã ganha XP com cada **minuto ativo** dos membros (o mesmo anti-AFK das Caudas) e com depósitos (10 Caudas = 1 XP; sacar e depositar de novo não conta). Com o XP, alguém com permissão sobe o nível pagando com o banco:

| Nível | XP | Custo | Pessoas | Raio da base | Casas |
|---|---|---|---|---|---|
| 1 | 0 | 0 | 4 | 8 (17x17) | 1 |
| 2 | 1.000 | 1.000 | 6 | 16 | 1 |
| 3 | 3.000 | 3.000 | 8 | 32 | 2 |
| 4 | 7.000 | 6.000 | 10 | 64 | 2 |
| 5 | 14.000 | 12.000 | 14 | 128 | 3 |
| 6 | 25.000 | 25.000 | 18 | 256 | 3 |
| 7 | 45.000 | 50.000 | 22 | 512 | 4 |
| 8 | 80.000 | 100.000 | 30 | 1024 (2049x2049) | 5 |

  Cada nível também libera mais cores e emblemas. A tabela fica em `vulpus_bp/scripts/config.js` (`NIVEIS_CLA`).
- **Base:** em Terreno, fique no centro e toque em "Marcar base aqui" (só no Mundo normal). A base é um **quadrado** em volta do centro, com **todas as alturas**. A primeira marcação é grátis; **mudar a base de lugar custa Caudas do banco**, mais caro a cada nível (500 no nível 1, +60% por nível), e só uma vez a cada 24 h (tirar a base e marcar de novo não pula a espera). A base não pode encostar em outra base (nem na zona dela) e a borda fica a 200 blocos do spawn; se faltar espaço, ela fica menor que o raio do nível e cresce quando houver lugar ("Crescer a base até o nível"). "Ver os limites" mostra a borda com partículas.
- **Proteção:** dentro da base, quem não é do clã não quebra, não coloca, não abre baús, não usa portas, alavancas, botões e placas de escrever, não usa baldes nem isqueiro, não mexe em suportes de armadura nem fere os bichos. Nos Ajustes de Terreno dá para ligar e desligar: TNT, creeper e outras explosões não quebram a base (inclusive explosão que começa do lado de fora) e estranhos não colocam entidades (barco, carrinho, suporte, cristal do End).
- **Zona de amortecimento:** 12 blocos em volta da borda onde quem é de fora **não coloca redstone nem máquinas** (pistão, observador, dispenser, dropper, funil, TNT, trilhos, slime/mel, fogo, cristal do End, carga de vento) **nem usa balde** (lava, água, balde de peixe ou de neve, e o vazio, que pega líquido). Para pistão e redstone a zona tem 1 bloco a mais (um pistão empurra até 12 blocos). Com a proteção de entidades ligada, também não usa barco, carrinho, suporte e vara de pesca ali. Isso evita "invadir com redstone" de fora.
- **Exceções:** pessoas de confiança (até 10, em Terreno) constroem; aliados com acesso abrem portas e baús (mas não constroem, não plantam e não põem placa, linha ou estandarte); a staff só passa com o **bypass** ligado (`/vulpus:clabypass`, fica no log).
- **Ao entrar e sair** de uma base aparece "Território de [TAG]" na barra de baixo.
- **Guerras:** quem tem permissão declara guerra a outro clã. Regras (a staff muda em Configurações > Clãs e guerras, inclusive os 5 min do anti-farm e os pontos extras; 0 desliga o extra):
  - os dois clãs precisam de nível 2+, de 3+ pessoas e da **bandeira marcada** na base (veja "Capture the Flag"); um clã só tem uma guerra por vez; o mesmo par só guerreia de novo depois de 7 dias; aliados não guerreiam;
  - declarar tira 1.000 Caudas do banco (vai para o **baú de guerra**); a guerra começa **1 hora depois** (todo mundo é avisado) e dura **24 horas**;
  - quando começa, o clã alvo põe a parte dele no baú (o que tiver no banco, até 1.000);
  - durante a guerra, a **base de cada lado fica aberta só para o clã inimigo**; as explosões continuam como o clã escolheu;
  - cada **abate** entre os dois clãs vale 1 ponto, em qualquer lugar do mapa; o placar aparece no menu e no placar do lado, ao vivo;
  - **anti-farm:** cada pessoa abatida só rende ponto **uma vez a cada 5 min**, não importa quem do outro clã a derrubou; e só vale entre quem já era do clã quando a guerra foi declarada (conta reserva que entra no meio não vira ponto);
  - **sequência:** 3, 5 e 10 abates seguidos sem morrer ("Em chamas", "Imparável", "Lenda da toca") são anunciados para os dois clãs e valem **+1 ponto** cada; qualquer morte zera a sequência (e o fim dela também é anunciado);
  - **cabeça do líder:** derrubar quem lidera o clã inimigo vale **+1 ponto** extra (no máximo 1 vez por hora por líder);
  - **Caçador:** no fim, quem mais abateu (no empate, quem chegou lá primeiro) é anunciado para todo mundo como o Caçador da guerra, ganha um título na tela e fica no histórico;
  - no fim, quem tiver mais pontos leva o baú inteiro; empate devolve a parte de cada um; **render-se** dá a vitória ao outro lado;
  - a guerra continua certinha depois de reiniciar o servidor.
- **Fogo amigo:** quem é do mesmo clã não se fere (o clã pode ligar o fogo amigo nos Ajustes).
- **Aliados:** até 3. Um clã pede, o outro aceita; qualquer lado desfaz.
- **Casas do clã:** criadas por quem cuida do terreno (250 Caudas do banco cada); qualquer membro vai com `/vulpus:clacasa [nome]`, com o efeito de teleporte do clã.
- **Chat do clã:** `/vulpus:c <mensagem>` fala só com quem está no clã (até 8 palavras soltas; frase maior vai entre aspas: `/vulpus:c "bora pra mina às 20h"`). (Não existe "modo falar no clã": sem o pack Beta o addon não consegue segurar o chat normal, e a mensagem vazaria.)
- **Ranking de clãs:** por nível, XP e pessoas.
- **Placar do lado:** mostra a tag e o nome do clã e, em guerra, o placar (dá para esconder a linha do clã em Ajustes).
- **Staff:** Staff > Clãs (staff): ver qualquer clã, trocar a tag, encerrar uma guerra sem vencedor (cada lado recebe a sua parte), remover o clã (o banco volta para quem lidera) e o log.

## Capture the Flag (bandeiras nas guerras)

Toda base de clã tem uma **bandeira** num pedestal. Na guerra, além dos abates, vale roubar a bandeira do inimigo e levar para casa (como no CubeCraft).

- **Marcar a bandeira:** em Clã > Terreno, quem tem a permissão de terreno (o Líder e, por padrão, o Vice) fica onde quer o pedestal e toca em "Marcar a bandeira aqui". Precisa ser **dentro da base** e a no máximo **64 blocos do centro**. Mover tem espera de **1 hora** (a primeira marcação não espera) e não dá com guerra marcada ou valendo. Se a base mudar e a bandeira ficar de fora, é preciso marcar de novo.
- **Todo mundo sabe onde fica:** as coordenadas aparecem na ficha de cada clã (Procurar clãs), no Ranking, na lista de alvos ao declarar, no Terreno, na ficha da guerra e no Painel de Dono. A bandeira fica de pé no pedestal o tempo todo (com a tag do clã em cima).
- **Sem bandeira não tem guerra:** para declarar, os **dois** clãs precisam ter a bandeira marcada (a mensagem diz quem falta). As guerras forçadas pelo Painel de Dono continuam funcionando: se um dos times não tiver bandeira, essa guerra fica **sem bandeiras** (só os abates contam) e o dono é avisado. A guerra usa as bandeiras de onde elas estavam quando começou.
- **Como joga:**
  1. Só durante a guerra **valendo** (no aviso, não). Quem já era do clã quando a guerra foi declarada (a mesma regra dos abates) **encosta** na bandeira inimiga e pega.
  2. **Captura:** leve até a **sua** bandeira, que precisa estar no pedestal (se roubaram a sua, recupere primeiro). Ao encostar: **+10 pontos**, anúncio para os dois clãs e um aviso curto para o servidor, fogos e som. A bandeira capturada volta para o pedestal do dono e fica **2 minutos recarregando** (ninguém pega).
  3. **Quem leva** fica um pouco mais lento, com chamas da cor da bandeira em volta e a **bandeira pequena acima da cabeça**. Não usa teleporte do addon (spawn, casas, voltar, TPA, casa do clã), pérola do End, fruta do coro nem fogos de artifício, e não plana: a elytra vai para o inventário (sem espaço no inventário, não pega a bandeira; se vestir de novo sem espaço, a bandeira cai).
  4. **A bandeira cai** onde a pessoa estava se ela morrer, sair do jogo, trocar de dimensão ou for teleportada por fora do addon. Caída, quem é do clã dono encosta e **devolve (+2)**; o inimigo pode pegar de novo; se ninguém encostar, ela **volta sozinha em 30 s**. Se cair no vazio ou na lava, volta na hora.
  5. **Derrubar quem leva a sua bandeira** vale **+3** (além do ponto normal do abate, que continua com o anti-farm de 5 min; os +3 valem a cada vez).
  6. Fim da guerra (por tempo, rendição, staff ou dono): as bandeiras voltam para os pedestais e ninguém fica levando nada.
- **Placar do lado:** durante a guerra mostra a sua bandeira (em casa, com quem está, caída ou recarregando) e a do inimigo com a distância e a direção (N, NE, L...). Quem leva a bandeira vê o caminho de casa.
- **Visual:** mastro de 3 blocos com o pano na **cor do clã** e uma raposinha, tremulando; um **feixe** de partículas sobe da bandeira durante a guerra (fumaça enquanto recarrega); o pedestal vazio solta uma fumaça "fantasma"; a bandeira caída também tem feixe.
- **Estilos Kitsune da bandeira:** em Clã > Terreno e proteção > **Estilo da bandeira**, quem tem o selo **Kitsune** e pode editar o clã veste a bandeira com um de 12 estilos (prévia em `docs/previas/bandeiras.png`). Cada um tem pano próprio animado (4 quadros), orelhas de raposa e um enfeite girando no topo do mastro, e uma aura leve de partículas em volta (só com alguém a até 48 blocos, no máximo 12 bandeiras por vez). **É só visual:** no Capture the Flag nada muda. Quem não tem o selo vê os estilos trancados com a explicação; clã sem Kitsune fica com a bandeira na cor do clã, como sempre. Se quem escolheu perder o selo, a bandeira volta para a padrão (a mesma regra do tema do clã: na hora, a cada 10 s, ou quando a pessoa entrar).

  | Estilo | Pano | Enfeite e aura |
  |---|---|---|
  | Nove Caudas | raposa branca com nove caudas em leque e três caudas soltas na ponta, brilho passando | máscara de raposa; nove chamas laranja girando |
  | Sakura | galho de cerejeira, pétalas caindo | flor de cerejeira; pétalas caindo e brilho rosa |
  | Lunar | lua crescente com halo pulsando, estrelas e uma raposa olhando | lua crescente; faíscas prateadas |
  | Espírito | fogo-fátuo azul dançando | chama azul e uma orbe azul em volta do mastro; chamas azuis e almas |
  | Brasa | chamas laranja subindo, faíscas e a raposa na fumaça | chama e orbe de brasa; fogo na base e brasas pulando |
  | Aurora | aurora em degradê que anda e muda de cor, raposa no morro | cristal em degradê; luz colorida em cima |
  | Estelar | céu de estrelas cintilando, a constelação da raposa e uma estrela grande | estrela dourada e orbe; estrelas piscando |
  | Sombra | fumaça roxa andando e olhos de raposa acesos | eclipse roxo; fumaça roxa e fiapos de portal |
- **Valores** (Staff > Configurações > Clãs e guerras): captura (10), devolver (2), derrubar quem leva (3), distância máxima do centro (64) e espera para mover (1 h). Os 2 min de recarga e os 30 s de volta sozinha são fixos (`sistemas/ctf.js`).
- **Reiniciar o servidor:** bandeira roubada ou caída volta para o pedestal e quem levava perde a bandeira; o placar, as capturas e a recarga continuam.

## Modo Staff (Staff, Headers e Admin)

`/vulpus:modostaff` (ou Painel da Staff › Modo Staff; Header Helper: botão **Equipe** no canto do menu). Todos da equipe jogam como jogadores comuns, sem OP (só Admin e Dono têm).

- **Entrar:** vira espectador e guarda o lugar, a dimensão, a rotação e o modo de jogo de antes (no mundo, `vulpus:modostaff`: sobrevive a reinício). Não entra quem está num minigame.
- **Dentro:** as **coordenadas somem** do placar (que mostra "MODO STAFF"), só o menu do modo abre (o menu principal e os painéis da Staff e do Dono mandam para ele) e a pessoa vai até um jogador online escolhendo o **nome**, sem ver onde ele está.
- **Sair:** volta ao lugar e ao modo de jogo de antes. Se o lugar sumiu, vai ao spawn do mundo. Perdeu o cargo? O vigia tira a pessoa do modo sozinho; caiu do jogo dentro do modo? Ao voltar continua nele.
- **Registro:** cada entrada, saída (com o tempo) e visita (com o nome do alvo) vai para o **Log da equipe** (Painel da Staff, só Header Staff e Admin; `sistemas/log_equipe.js`, as últimas 150) e, pelo evento `staff_modo`, para o canal de log do Discord e o `/equipe`.
- Quem pode: Admin, Header Staff, Staff e Header Helper (Helper comum não).
- Arquivos: `sistemas/modo_staff.js`, `textos/modo_staff.js`; o HUD esconde a posição em `sistemas/hud.js`.

## Caçada: proteções e "Procurado"

- **Sair do clã, matar e voltar não vale:** quem saiu de um clã há menos de `cacadaExClaHoras` (72) ainda conta como dele, contra o clã e os aliados.
- **Fugir morrendo (lava, queda, fogo):** quem feriu por último nos 30 s anteriores leva o crédito (antes eram 10 s).
- **Limite diário:** cada pessoa coleta no máximo `cacadaMaxColetasDia` (5; 0 = sem limite) cabeças por dia. O que passa disso não paga e a cabeça continua valendo.
- **Procurado (3 faixas):** com a cabeça a prêmio em `procuradoFaixa1/2/3` (500, 2.000 e 10.000 Caudas) a pessoa ganha partículas leves em cima da cabeça, uma conquista por faixa (Procurado, Muito Procurado, Cabeça Lendária) e um bônus de **`procuradoBonusPct` % (5) por faixa** no XP e nas Caudas do tempo ativo. É porcentagem do que ela já ganha jogando (não um valor fixo por hora), então um amigo pagando a recompensa não gera dinheiro parado. Tudo em Staff › Configurações › Caçada.
- Não implementado de propósito: pagar o agressor quando alguém cai do jogo no meio da luta (decisão pendente do Dono). Armação entre amigos não dá para provar; o limite diário e a vida mínima reduzem o lucro.

## Denúncias, detectores e histórico de blocos

Tudo isso só **junta informação para a equipe investigar**: nada bane, apaga item ou pune sozinho. O bot guarda os incidentes e avisa no Discord (veja `docs/spec/06_spec_incidentes.md`). Precisa da ponte (servidor dedicado com o pack Vulpus Ponte).

- **Denunciar:** `/vulpus:denunciar` ou Menu › Servidor › **Denunciar**. Escolhe um jogador online, a categoria e descreve (10 a 300 letras), confirma e recebe "registrada #N". Limites contra spam (60 s entre denúncias no jogo; por hora e repetidas no bot). Depois recebe um aviso de que foi **analisada** (sem o resultado).
- **Equipe:** Painel da Staff › **Incidentes (abertos)** (só leitura; assumir, concluir e consultar blocos é no Discord, `/incidente`). A Staff online também vê um aviso curto no chat a cada denúncia.
- **Anti-xray (`xray.js`):** não impede o X-ray (o servidor manda os blocos reais ao cliente). Compara a proporção de minérios raros e quantos estavam sem ar natural ao lado (descontando o túnel que a pessoa cavou). Uma evidência = indício; duas = padrão suspeito. Config: Staff › Configurações › Detecção de xray (`xrayOcultosMin` novo).
- **Anti-dupe nativo (`antidupe.js`):** `antiDupeLigado` avisa pilhas ilegais (só registra); `antiDupePlantaPistao` é **experimental e fica desligado** até confirmar o dupe num mundo de teste. Não bloqueia redstone, hoppers, pistões nem fazendas. Config: Staff › Configurações › Denúncias e detectores.
- **Histórico de blocos (`blocos_log.js`, `blocosLogLigado`):** baús, hoppers, droppers, dispensers, pistões, TNT, placas, caixas de shulker e minérios raros (colocou, quebrou, abriu, interagiu), em lotes para o bot, com retenção de 30 dias. Pistão, hopper e TNT ficam com autor desconhecido.
- **Pack da Ponte 0.1.4:** liberou os caminhos `/mc/incidentes`, `/mc/incidentes/avisos`, `/mc/incidentes/abertos` e `/mc/blocos`. **Suba o pack da Ponte junto**, senão denúncias e histórico não chegam ao bot.

## Painel de Dono

Painel só do **dono do servidor**, separado do da staff (staff comum e operador não são dono). "Time" aqui é o clã.

- **Como virar dono:** a primeira vez, um **Operador** usa `/vulpus:dono reivindicar` (só funciona enquanto não existe nenhum dono). Depois disso, só um dono adiciona ou tira outros (Painel > Donos, ou `/vulpus:dono adddono <nome>` / `remdono <nome>`); o último dono não sai. Também dá para fixar donos pelo nome da conta em `DONOS`, no `vulpus_bp/scripts/config.js` (vazio por padrão; com um nome lá, o reivindicar fecha).
- **Como abrir:** `/vulpus:dono`, ou Staff > Painel de Dono (o botão só aparece para dono). Dono que não é staff vê o botão **Dono** no canto do menu.
- **Times:** criar sem cobrar Caudas (nome, tag e cor com as validações de sempre; com ou sem líder), definir ou trocar o líder (o anterior vira Vice), definir o nível de 1 a 8 (a base acompanha o raio do nível), adicionar e remover pessoas sem convite (também offline, pelo nome de quem já entrou no mundo), forçar alguém a mudar de time (sai do anterior: um time por pessoa) e consultar o time de alguém. Time **sem líder** funciona normal: ninguém tem os poderes de Líder até o dono definir um.
- **Guerras:** começar agora entre dois times (sem aviso, sem custo, sem baú e sem exigir nível, pessoas ou trégua; fica marcada como forçada). **Modo evento:** em "Iniciar guerra agora" escolha a duração em minutos (ex.: 15; 0 = a duração normal) ou use `/vulpus:dono guerra AZL VRM 15`. Com as duas bandeiras marcadas a guerra tem Capture the Flag; sem, só abates. Também dá para somar ou definir pontos, finalizar na hora (vence quem tem mais pontos, ou o lado que o dono escolher), cancelar (sem vencedor; as apostas voltam), definir o vencedor e ver as guerras em andamento e as finalizadas. Finalizada é finalizada de verdade: a proteção volta, abates param de contar, sai do placar e dos menus, o baú é pago uma vez só, e finalizar ou cancelar de novo responde "Essa guerra já foi finalizada". Definir o vencedor de uma guerra já finalizada só corrige o histórico (e não vale se o baú já foi pago a outro lado).
- **Log do dono:** cada ação (e cada tentativa de quem não é dono) fica registrada com data, hora, alvo e ok/erro; as últimas 200 aparecem em Painel > Log do dono, e o Content Log mostra as linhas `[Vulpus][Dono]`.
- **Atalhos:** `/vulpus:dono ajuda` lista todos (`criar "Time Azul" AZL azul`, `lider AZL Fulano`, `nivel AZL 3`, `add AZL Fulano`, `remover Fulano`, `mover Fulano AZL`, `time Fulano`, `guerra AZL VRM [minutos]`, `pontos AZL 2` ou `pontos AZL 5 definir`, `finalizar AZL [VRM]`, `cancelar AZL`, `vencedor <id> AZL`, `guerras`, `log`). Nome com espaço vai entre aspas.

## Eras (temporada de 20 semanas)
Uma Era por semana, 140 dias, cada uma com atmosfera, regras e um acontecimento próprios. **Nada mexe em blocos, terreno, inventário ou construções.**
- **Começar:** Painel de Dono → *Eras da temporada* → Iniciar (`agora` ou `AAAA-MM-DD HH:MM`, hora de Brasília), ou `/vulpus:era iniciar`. A Era vem da data gravada (nunca de ticks): reiniciar o servidor não reinicia nada, e depois de dias fora aplica direto a Era certa. Depois da Era 20 a temporada se encerra (a atmosfera da 20 fica) e **nunca recomeça sozinha**.
- **Quem joga** vê tudo em *Misc → Era da semana* ou `/vulpus:era`; a staff faz prévia só para si (`/vulpus:era previa N`, 10 min); só o dono inicia, força, encerra e liga ou desliga as mecânicas.
- **Atmosfera:** neblina própria por jogador (`fog push vulpus:era_NN "vulpus_era"`, sempre removendo antes de pôr, então nunca acumula), partículas ao redor (3× a densidade do catálogo), **fundo sonoro contínuo** (loop de 24 s repetido a cada 23 s, `vulpus.era_NN`), sons raros, fade na troca, **abertura grande** (título, fade e som) uma vez por dia por pessoa, e a **Era sempre no placar** (e o acontecimento com os minutos que faltam). Ambientes especiais mandam mais que a Era: outras dimensões, Intervalo, regiões do ARG e minigames (o spawn recebe a Era).
- **Regras:** buffs e debuffs de poção curtos (5 s, nunca em combate nem em criativo), XP e Caudas do tempo online ×, bônus de venda no leilão (pago em Caudas, com teto), prêmios de colheita, minério e abate com teto por dia. Tudo no catálogo (`sistemas/eras_catalogo.js`); multiplicador máximo ×3.
- **Acontecimento diário:** um por Era (`sistemas/eras_eventos.js`), duas vezes por dia em horário fixo de Brasília, 3 a 6 minutos: neblina do acontecimento por cima da Era (`era_NN_ev`), partículas e sons mais fortes, piscadas de tela em algumas e um bônus para todos. O jogo avisa no chat e na tela.
- **Tinta de cor na tela (opcional):** Config → Eras → `erasTinta` (começa **desligada**). Precisa do placar ligado: o texto do placar leva a marca `§v§e§r<NN>` e o RP (`ui/vulpus/vulpus_era.json`) desenha um tom e uma vinheta na cor da Era. Depois de ligar, confira se o placar continua normal; desligar tira na hora.
- **Arquivos gerados** (rode na pasta `addon/` depois de editar um catálogo): `node tools/gerar_fogs_eras.mjs` (as 40 neblinas), `node tools/gerar_ui_eras.mjs` (a tinta; `--conferir` só confere) e `python tools/gerar_sons_eras.py` (os 20 fundos sonoros, precisa do ffmpeg). Os testes conferem que tudo bate com o catálogo.
- **Para mudar uma Era:** edite o perfil em `eras_catalogo.js` (e o acontecimento em `eras_eventos.js`), regenere os arquivos acima, suba a versão dos manifests e rode `node --import ./registrar.mjs teste_eras.mjs`.

## Visual Kitsune

Mimo para quem tem o selo **Kitsune** (compra por PIX no Discord, `/kitsune`). **É só visual**, sem nenhuma vantagem no jogo. Fica em Ajustes > Visual Kitsune ou `/vulpus:apelido`.

- **Apelido:** de 3 a 16 letras, aparece no lugar do nome sobre a cabeça, no chat, no placar do lado e no menu. Só letras do nosso alfabeto (com acento), números, espaço e `_ . -`. Não vale palavrão, nome de cargo ("Admin", "Staff", "Porteiro"...) nem o nome de outra pessoa da toca, nem disfarçado com número no lugar de letra ("K1za", "4dmin"). O nome da conta continua no Perfil ("Conta: ...") para a moderação. `/vulpus:apelido tirar` volta ao nome da conta.
- **Cor do nome:** vários temas comuns e animados (entre os mais novos: Algodão-doce, Menta, Crepúsculo, Cereja, Outono e Lagoa, e os animados Pétalas ao vento e Vaga-lume), entre cores sólidas e degradês letra a letra, entre cores sólidas e degradês letra a letra (Pôr do sol, Oceano, Sakura, Lava, Aurora, Floresta, Arco-íris, Gelo, Ouro, Ametista, Lunar, Brasa...). O chat mostra o mesmo apelido e o mesmo tema.
- **Cor do clã:** quem tem o selo e pode editar o clã também escolhe um desses temas para a tag e o nome do clã. Os outros usam as cores normais, liberadas pelo nível.
- Sem o selo, o apelido e a cor ficam guardados, mas não aparecem.
- **Perdeu o selo:** o tema que a pessoa escolheu para o clã sai e a tag volta para a cor normal que o clã tinha antes (ou a primeira cor, se aquela não estiver liberada). Se ela estava offline quando o selo saiu, isso acontece assim que entrar (e a cada 10 s para quem está online). Se outro Kitsune trocou o tema do clã depois, o tema dele fica.
- A staff tira o apelido e a cor de alguém em Staff > Cargos e Kitsune ou com `/vulpus:resetapelido <jogador>`.

### Mimos extras do Kitsune (só estilo, identidade e conveniência)

Tudo fica em Ajustes > **Cantinho Kitsune**. **Nenhum** dá poder, Caudas, XP, sorte, item ou vantagem em minigame ou guerra. Sem o selo, as escolhas ficam guardadas (dados em `extras` de cada jogador, `core/db.js`), mas deixam de valer; voltando o selo, voltam a valer. Dados corrompidos viram o padrão sem quebrar. Código em `sistemas/kitsune_extras.js` e `sistemas/cosmetico_antecipado.js`, textos em `textos/kitsune_extras.js` e `textos/antecipado.js`.

- **Efeito de chegada e saída:** ao entrar no servidor e ao sair, um anel de brilhos que sobe (ou desce) e pétalas, uns 2 s, poucas partículas vanilla (`endrod`, `cherry_leaves_particle`) e o som `note.chime`. Não toca para quem está sumido, em minigame, no Intervalo (dimensões `vulpus:*`), em região do mistério (`pontoEmZona`), nem se repetir em menos de 20 s. A staff liga e desliga para todo mundo em Staff > Configurações > **Kitsune: extras de estilo** (`kitsuneChegadaFx`, padrão ligado); cada Kitsune liga e desliga o dele no Cantinho.
- **Meus looks:** até 3 espaços guardando apelido + cor do nome. Cantinho > Meus looks: toque no espaço vazio para guardar o visual atual; num espaço cheio, aplicar, guardar por cima ou apagar. Ao aplicar valem as mesmas regras do apelido (nada de imitar outra pessoa, cargo ou a Kiza) e a cor precisa estar liberada para a pessoa; se algo falhar, nada muda.
- **Pet de vitrine:** Cantinho > Pet de vitrine escolhe UM pet que você tem (e que não está ativo) para andar atrás de você, bem no meio, com a marca ✦. É só enfeite: fica fora dos pets ativos, sem bônus de XP, sorte, poção ou cura. Some com o botão de esconder pets, em minigame, sumido e nas dimensões `vulpus:*`. Usa a mesma entidade e os mesmos modelos dos pets.
- **Cores exclusivas:** 8 temas de nome novos (ver acima), 3 estilos novos de bandeira de clã (**Amanhecer**, **Maré** e **Nevasca**, junto dos 9 de antes: texturas 128x128 geradas por `tools/gerar_bandeira.py`, `vulpus:estilo` agora vai de 0 a 12) e a **cor da mensagem no chat**: 8 cores fixas (ciano, verde, amarelo, rosa, vermelho claro, dourado, azul, água). A cor vai para o pack do chat por uma tag `vulpus:msgcor:<código>`; o pack só aceita as 8 e só com o selo, e ninguém escolhe código livre: códigos `§` digitados na mensagem são removidos. A ponte do Discord recebe o texto puro, sem cor.
- **Próxima Era (prévia):** no menu da Era da semana, o Kitsune ganha o botão **Próxima Era (prévia)** com nome, descrição, a lista do que a Era dá e cobra e a data em que começa. É só texto (a prévia visual com neblina continua sendo da staff e do dono). Só aparece com a temporada ativa e se existir uma próxima Era.
- **Cosmético antecipado (dono):** Painel de Dono > **Cosmético antecipado** marca um tema de nome (comum ou animado) como "antecipado até uma data" (1 a 90 dias): até lá só Kitsune (e o dono) usa; **depois da data todo mundo pode usar**, com ou sem selo e sem exigir nível, e o menu de cor mostra a data. A marca fica no mundo (`vulpus:cosm_antecipado`); tirar a marca devolve o tema a "só Kitsune". Tema de evento não entra. O painel lista, marca e cancela, e tudo vai para o log do dono.
- **Chat:** o pack do chat agora aceita o tema do nome também de quem não tem o selo (tema de evento ou liberado para todos); o addon só escreve a tag de quem pode usar.

## Caçada (recompensa por cabeças)

Ponha Caudas na cabeça de alguém: quem derrubar essa pessoa em PvP leva tudo. Fica em **Caudas > Caçada > Mural de recompensas** (o Hub não mudou) ou `/vulpus:cacada`.

- **Pôr recompensa:** no mural, "Pôr recompensa" mostra quem está online e tem "Procurar pelo nome" para quem está offline (precisa já ter entrado na toca). Ou `/vulpus:recompensa <jogador> <valor>` (nome com espaço vai entre aspas). Vale de **50 a 100.000** Caudas, que saem do saldo **na hora** (é a garantia), mais **10% de taxa** que some da economia (arredonda para cima). Antes de pagar aparece a conta (valor, taxa e total).
- **Regras de quem põe:** na própria cabeça não dá. Várias pessoas somam na mesma cabeça; pôr de novo na mesma soma na sua parte. Cada pessoa tem parte em no máximo **5 cabeças** ao mesmo tempo. Quem pagou fica em segredo no mural (a staff vê); a vítima é avisada de que alguém pôs, sem saber quem.
- **Quem leva:** quem der o **golpe final em PvP** leva **tudo** e a cabeça zera. Flecha, tridente e outros projéteis contam para quem atirou; **lobo domesticado** conta para o dono; e se a vítima morrer de **fogo, queda, lava, explosão ou raio** até **10 s** depois de levar um golpe de alguém, conta para quem deu o golpe (espada de fogo, empurrar da beira, TNT). **Não vale:** quem é do **mesmo clã** da vítima, de clã **aliado** do clã dela, quem **pagou** por aquela cabeça, a própria vítima, e morte por monstro ou sem ninguém por perto.
- **Quando não paga, todo mundo fica sabendo por quê:** quem matou recebe o motivo no chat (com o tempo que falta, quando é espera) e na barra de ação ("Recompensa não paga: ..."); a vítima, ao renascer, recebe "Sua cabeça continua valendo X: <motivo>. Nos próximos 5 min ela não paga."; e a recusa entra no Log da Caçada da staff (quem, quem morreu, quanto e o motivo; a mesma recusa repetida em 1 min vira uma linha só).
- **Anti-farm:** a vítima precisa estar **viva há 5 min** (desde a última morte, de qualquer jeito: toda morte zera a conta, até a que não pagou) e cada pessoa caça a **mesma** cabeça no máximo **1 vez a cada 24 h**. Fora isso, nada barra. Para testar sem esperar, a staff põe a vida mínima em 0 (Staff > Configurações > Caçada).
- **Teste a dois não paga:** quem pagou nunca caça aquela cabeça. Com só duas pessoas, quem matar é sempre quem pagou (ou a cabeça é a de quem matou): chame uma terceira conta para pôr a recompensa.
- **Conta que voltou com outro id** (dados do mundo refeitos, mundo copiado para o servidor): a cabeça salva no nome dela passa para o id novo quando ela entra, e "Procurar pelo nome" acha o id que entrou por último.
- **Prazo:** cada parte vale **7 dias** a partir da última vez que aquela pessoa pôs. Sem caçador, a parte volta para quem pagou **sem a taxa**, direto no saldo, até offline (aparece "+N Caudas (recompensa sem caçador)" para quem está online).
- **Diversão:** o mural lista as cabeças da mais valiosa para a menor, com quem está online e quanto falta para a parte mais antiga voltar; cabeça que passa de **500** é anunciada para todos (uma vez); a caçada é anunciada para todos ("Fulano caçou a cabeça de Beltrano e levou X Caudas!") com som, título e chamas; quem tem a cabeça a prêmio ganha uma **caveira com o valor curto** (ex.: "1,2k") em cima do nome e a linha "Sua cabeça vale X" no placar do lado; tem o **Ranking de caçadores** (total levado) e as **Últimas caçadas**.
- **Staff:** Staff > Caçada (staff) lista as cabeças com quem pagou; "Tirar e devolver" devolve a cada pagador (sem a taxa). Também `/vulpus:tirarrecompensa <jogador>`. O "Log da Caçada" mostra quem pôs, quem caçou, quem matou e não levou (com o motivo), o que expirou e o que a staff tirou (as últimas 100).
- **Valores** (Staff > Configurações > Caçada): aberta ou fechada (fechada = ninguém põe recompensa nova; as que existem continuam valendo e expirando), menor e maior recompensa, taxa (%), cabeças por pessoa, vida mínima (min), espera para caçar a mesma cabeça (h), prazo (dias) e o valor do anúncio (0 = não anuncia).
- **Não mexe na guerra nem nas bandeiras:** a Caçada é paralela; um abate de guerra também pode render a recompensa, mas não muda pontos.
- **Sem pay-to-win:** só Caudas do jogo; o selo Kitsune não dá nada aqui.

## Spleef (minigame da torre)

Na torre redonda da ilha de minigames: todo mundo começa na camada de neve mais alta, quebra a neve debaixo dos outros e quem ficar em pé por último vence. Fica em **Caudas > Minigames > Spleef** (o Hub não mudou: as Caudas são o prêmio, então o minigame mora ali, como a Caçada) ou `/vulpus:spleef`.

**Como a staff monta a arena (uma vez só, pelo menu Staff > Minigames (Spleef) > Spleef, ou `/vulpus:spleef staff`):**

1. Confira que as 4 camadas de neve estão **inteiras** (sem buracos).
2. Suba na camada de cima, fique **no meio** da torre e clique em **Marcar centro aqui**. Eu meço até onde vai a neve (o raio; 13 blocos de largura = raio 6), acerto o centro se você ficou um pouco fora do meio e acho as camadas sozinha (ex.: "Achei 4 camadas: Y=80, 76, 72, 68"). Se precisar, **Ajustar raio** (3 a 32) e **Detectar camadas** refazem a conta. A camada pode ser de outro bloco: **Blocos das camadas** (padrão `minecraft:snow`).
3. **Salvar estado da arena:** eu guardo cada camada como está (aparece quantos blocos cada uma tem; amarelo = tem buraco ou decoração). Depois de toda partida eu reponho a neve assim, **só neve e ar dentro do círculo**: parede, vidro e o resto da torre nunca são mexidos.
4. **Marcar saída aqui** (fora da torre: para onde vai quem cai e quem termina) e **Marcar espera aqui** (perto da entrada: quem pisa ali recebe o convite para a fila).
5. Opcional: **Marcar entrada no topo aqui** (onde a largada acontece; sem marcar, é o meio da camada de cima) e **Marcar placar flutuante aqui** (um texto no ar com o top 5 de vitórias, atualizado a cada partida).
6. O painel mostra "Arena pronta para jogar." Mudou o raio, as camadas ou os blocos? Salve o estado de novo (o painel avisa).

**Como jogar:**
- Entre na fila pelo menu, por `/vulpus:spleef entrar` ou pisando na área de espera. Precisa estar no sobrevivência ou aventura, fora de briga, com **2 espaços livres** no inventário (pá e bolas de neve). Pode passear enquanto espera.
- Com **2 pessoas** na fila, a contagem de **10 s** começa (5 s se encher, até **16**). Todo mundo é levado para a camada de cima, em círculo, e vê 3, 2, 1, VAI!
- Recebe a **Pá do Spleef** (presa no inventário, não dropa) e **4 bolas de neve** (+1 a cada 3 s, até 16). Bater na neve com a pá quebra **na hora**; a bola quebra o bloco onde acerta. Só a neve das camadas quebra; ninguém leva dano na torre (nem de queda).
- **Sai quem:** cai abaixo da última camada, encosta na lava, sai da torre (ou sobe na parede), sai do jogo, morre, troca de mundo ou de modo de jogo, ou desiste (`/vulpus:spleef sair`). Quem sai vai para a saída e eu pego a pá e as bolas de volta. **Os itens da pessoa nunca são mexidos.**
- **Vence** o último em pé: título para todos da arena, fogos, anúncio no chat e ranking. Depois de **5 min**, quem sobrou empata. A neve volta sozinha e a próxima partida pode começar.
- **Prêmios:** **30 Caudas** para quem vence e **5** para quem joga de verdade (ficar em pé 20 s depois do VAI ou quebrar 3 blocos), mais **10 XP**, em até **3 partidas por dia** por pessoa. A partida só vale com pelo menos 2 pessoas jogando de verdade (anti-farm com conta reserva: sem isso, ninguém ganha e a vitória não conta no ranking).
- **Ranking e recordes** no menu do Spleef: vitórias, partidas e melhor sequência; vitória mais rápida, mais neve numa partida e maior sequência.
- **Reinício ou /reload no meio:** a partida é encerrada sem prêmios, todo mundo sai da torre, a neve volta; quem estava offline vai para a saída ao entrar.

**Staff:** **Configurações** do Spleef (aberto ou fechado, pessoas para começar e máximo, contagens, tempo máximo, prêmios, partidas com prêmio por dia, XP, ferramenta, Eficiência, bolas de neve e a recarga), **Resetar a neve agora**, **Começar já** e **Encerrar a partida** (sem prêmios). Staff no **criativo** pode mexer na torre fora da partida; durante a partida, ninguém.

## Evento Hollow (Halloween 2026)

"O Último Outono de Hollow", de **25/10 a 31/10/2026** (Brasília): uma investigação com 17 registros (D01 a D17) escondidos no mundo. A história está em `textos/hollow_docs.js` (e em `evento-hollow/01-lore-completa.md`); o código fica em `sistemas/hollow.js` (jogador), `sistemas/hollow_staff.js` (painéis) e `textos/hollow.js` (textos de interface). O addon **nunca altera blocos**: a staff só diz em qual bloco cada registro mora.

**Como montar (Menu > Staff > Evento Hollow, ou Configurações > Evento Hollow):**

1. **Locais:** em pé em cada lugar, abra Locais e use "Marcar onde estou" para **Casa** (centro do vento e do mapa da casa), **Acampamento**, **Abrigo** e **Ponte**. Essas coordenadas substituem `{coord:...}` nos textos; sem marcar, o texto diz "[a staff ainda não marcou]".
2. **Registros:** olhe para o bloco (baú, placa, porta, o que quiser; até 8 blocos de distância) e use Registros > D0X > "Marcar bloco que estou olhando". Um bloco por registro. Botão direito num bloco marcado abre o registro (a interação normal do bloco é cancelada só nele; a staff agachada mexe no bloco normalmente). "Ver o texto" é uma prévia que não conta como lido; "Ir até lá" teleporta.
3. **Áudios (opcional):** links `http(s)://` para A1 a A4; aparecem no registro e no diário (🎧 Ouvir).
4. **Datas e vento:** Datas (AAAA-MM-DD hh:mm, Brasília) e Vento da casa (ligado, raio, espera). Padrões: início 25/10 00:00, fim 31/10 23:59:59, raio 24, espera 120 s. Antes do início só a staff lê (para testar); depois do fim ainda dá para ler, mas não conclui nem ganha posição.

**Cofre do Abrigo e papelzinhos:** D10, D11 e D12 moram num cofre com código de 4 números. Em Evento Hollow > **Cofres** a staff marca quantos blocos quiser (todos abrem o mesmo formulário; nunca alteramos o bloco) e em **Código do cofre** define o código (padrão `2147`). Os 4 **papelzinhos** (P1 a P4, "primeira" a "quarta parte") aparecem na lista de Registros como os demais: marque cada um num bloco escondido. Cada um mostra um dígito do código em vigor, então trocar o código muda os papelzinhos sozinho. Papelzinhos não contam no "N de 17" (o diário mostra "Papelzinhos: X de 4" à parte). Errar o código não pune (3 s entre tentativas; dicas com 3 e 6 erros). A Mesa (D13) abre mesmo sem o cofre.

**Quem joga:** `/vulpus:hollow` abre o diário (registros já lidos, "N de 17", Dica, áudios e, depois de concluir, o Relógio de Hollow). Registros com requisito mostram um aviso "trancado" sem o texto. O D13 (Mesa) pede a data (dia, mês, ano); errar não pune (espera de 3 s; dicas depois de 3 e 6 erros). **Concluir** = enigma resolvido + todos os registros chave + o D17, dentro da janela: dá a posição (1, 2, 3...), a tag `vulpus:halloween2026`, a conquista, a mensagem com o CVV e avisa o Discord (`hollow_conclusao`). Perto da Casa, o vento avisa uma vez por entrada (espera individual; o texto muda com os registros lidos; nada acontece sem a Casa marcada).

**O dono:** em **Painel de Dono > Evento Hollow: vencedores** (ou Staff > Evento Hollow > Vencedores) vê quem concluiu e usa "Dar Kitsune (N dias)" nas **duas primeiras posições** (pede confirmação e marca "entregue"; a posição 3 em diante nunca recebe). Também: dias do selo (padrão 30), "Resetar progresso" de uma pessoa (testes; não mexe na lista de vencedores) e "Resetar vencedores" (confirmação dupla; quem já concluiu continua concluído, só as posições recomeçam do 1). Não existe atalho para simular conclusão.

## Limpeza automática

Reduz lag: a cada 30 min (5 a 120, configurável) nas horas cheias de Brasília (:00 e :30), não por tempo desde o boot. Avisa no chat e na actionbar (60 s, 30 s, 10 s, contagem lenta 5 a 0 com 1,5 s entre números) e remove os **itens soltos** e os **mobs hostis** (família `monster`) do mundo normal, Nether e End, em lotes de 40 por tick. No fim: "Limpeza feita: N itens e M mobs removidos."

- **Nunca** mexe em dimensões `vulpus:*` (lobby, minigames, Intervalo, Masmorra), em entidades `vulpus:*`, em item com nome, lore, trava ou `vulpus:*`, em mob nomeado, domesticado, com tag `vulpus*`, chefe (dragão, wither, warden, elder guardian) ou a menos de 8 blocos de uma pessoa, nem em zona do mistério (ARG) ou a 16 blocos do armazém do leilão. Item ilegível é pulado. A idade do item não é lida pela API, então item recém-largado não é poupado.
- Sem jogadores online: adia 5 min, sem aviso. Limpezas que cairiam entre HH:55 e HH:05 de 23/00 e 11/12 (reinício às 00:00 e 12:00) são puladas; o aviso do reinício é da hospedagem.
- Ao subir o servidor nunca limpa na hora: a primeira é a próxima hora marcada.
- Painel: Staff > Configurações > Limpeza automática (ligar, intervalo, itens, mobs, próxima e última, "Limpar agora" com aviso de 10 s; o dono também tem "sem aviso"). Chaves: `limpezaLigada`, `limpezaIntervaloMin`, `limpezaItens`, `limpezaMobs`. Sem comando novo. Código: `sistemas/limpeza.js`, `limpeza_staff.js`, `textos/limpeza.js`.

## Ecos dos Ausentes: equipamentos permanentes

Itens que continuam existindo depois do evento (2/11/2026), negociáveis no leilão. **IDs nunca mudam:** `vulpus:fragmento_alma`, `vulpus:ausente_helmet`, `vulpus:ausente_chestplate`, `vulpus:ausente_leggings`, `vulpus:ausente_boots`, `vulpus:varinha_lamento`.

- **Receitas** (mesa de trabalho, só fragmentos): capacete 5 (`F.F/FFF`), peitoral 9 (3x3 cheio), calças 7 (`FFF/FF./F.F`), botas 5 (`.F./F.F/F.F`), varinha 8 (`.FF/FFF/FFF`). Total 34. Ficam em `vulpus_bp/recipes/`.
- **Armadura:** proteção 3/8/6/3 (= 20, como a netherita), durabilidade 509/740/694/601 (~+25%), encantável, reparável com fragmento. A tag `minecraft:is_armor` faz o leilão listar como "armaduras".
- **Varinha Lamento:** raio espectral de 20 blocos, dano mágico só em mobs (jogadores só com `ecosVaraPvp`), recarga de 4 s, 1 de durabilidade por uso (400). Não funciona em minigame nem nas dimensões `vulpus:*` (exceto `vulpus:ecos`).
- **Telecinese (no mesmo item):** agachar + usar alterna Raio / Telecinese: entidades / Telecinese: blocos (modo guardado por jogador). Segurar o botão agarra o alvo da mira (distância inicial entre 3 e 12 blocos, fixa) e soltar arremessa na direção do olhar. Limites: tempo máximo de segurar (6 s, solta sem arremesso) e espera entre agarrões (8 s); 1 de durabilidade por agarrão e mais 1 a cada 3 s segurando. Entidades: qualquer uma (jogadores, itens, animais, pets), menos `vulpus:*` (exceto `vulpus:ecos_*`, e nunca `ecos_testemunho`/`ecos_memoria`), armor stand, NPC, quadros, barcos/minecarts com gente, jogadores em minigame/combate/sumidos/espectadores, qualquer coisa no raio de proteção do spawn, lobby, zona do mistério, arena do spleef, armazém do leilão e dimensões `vulpus:*` (exceto `vulpus:ecos`). Jogador agarrado recebe aviso, fica imune por 10 s depois de solto e ganha queda lenta por 4 s (sem dano de queda). Blocos: viram a entidade `vulpus:ecos_bloco` (textura vanilla por tipo, ~50 tipos; resto usa pedra) guardando tipo e estados; o bloco original só some se a posição não for protegida (mesma regra de terreno de clã, spawn, lobby, spleef, armazém, zonas); ao pousar volta a ser bloco no ar livre mais próximo (ou cai como item se for área protegida). Blocos com inventário/dados (baús, placas, camas, portas, spawners etc.) não são pegos. Entidades-bloco órfãs assentam sozinhas depois de 10 s; teto global de 12. Config: `ecosVaraTelecinese`, `ecosVaraSegurarMaxSeg`, `ecosVaraCooldownSeg`, `ecosVaraForca`, `ecosVaraPegarJogador`, `ecosVaraPegarBloco`, `ecosVaraImunidadeSeg`, `ecosVaraQuedaSeg`, `ecosVaraBlocosMax` (painel do mesmo grupo). Eventos de uso contínuo: `itemUse`/`itemStartUse` começam e `itemStopUse`/`itemReleaseUse` soltam (item com `minecraft:use_modifiers`); se o jogo não os disparar, o tempo máximo solta sozinho. Arte: `python tools/gerar_ecos_bloco.py`.
- **Conjunto completo (Passo dos Ausentes):** sem dano de queda e brilho discreto. Nada de combate, nada ligado a doação.
- **Configuração:** Staff > Configurações > "Ecos dos Ausentes: equipamentos" (`ecosEquipLigado`, `ecosVaraDano`, `ecosVaraRecargaSeg`, `ecosVaraPvp`, `ecosBonusConjunto`).
- **Desligar sem invalidar os itens:** `ecosEquipLigado` desligado tira só as habilidades; itens, receitas e leilão seguem iguais. O conteúdo temporário do evento (dimensão, criaturas, janela de 24 h) tem controles próprios e não mexe nestes arquivos.
- **Arte:** `python tools/gerar_ecos_itens.py` refaz ícones, camadas de armadura, itens, attachables, receitas, `item_texture.json` e textos .lang.
- **Teste:** `teste_ecos_equip.mjs` no mock.

## Ecos dos Ausentes: evento

Evento do Dia de Finados: uma dimensão própria (`vulpus:ecos`) aberta por **exatamente 24 h**, padrão **2/11/2026 00:05 a 3/11/2026 00:05** (Brasília). A pessoa atravessa um portal, conversa com os ecos da vila de Névoa-Velha, resolve enigmas, enfrenta algumas criaturas e junta até **16 Fragmentos de Alma** (13 objetivos, E01 a E13). Os fragmentos são o item permanente da seção acima. A história e as falas estão em `textos/ecos_docs.js` (e em `evento-ecos/01-historia.md`). Guia completo para o dono: `evento-ecos/03-implementacao.md`; testes e cronograma: `evento-ecos/04-checklist.md`.

**Introdução (em construção):** dimensão própria `vulpus:intro` (vazia, isolada, com a neblina `vulpus:nevoa_intro`) para a cena de chegada de quem entra pela primeira vez. Hoje só o dono entra: `/vulpus:intro` (ou Painel do Dono > Construir a Introdução) leva à plataforma de 17x17 em 0, 100, 0 e o mesmo comando volta ao spawn. Arquivos: `sistemas/intro_dimensao.js`, `textos/intro.js`, `vulpus_rp/fogs/intro.json`. O fluxo do onboarding (levar, segurar, liberar para o lobby) vem depois da construção.

**Arquivos:** `sistemas/ecos.js` (janela, entrada/saída, objetivos, criaturas, morte e reaparecimento), `sistemas/ecos_staff.js` (painel), `sistemas/ecos_dimensao.js` (dimensão, construção do mapa, fog, sons), `sistemas/ecos_mapa.js` (o mapa das 4 áreas), `textos/ecos.js` e `textos/ecos_docs.js`; criaturas em `vulpus_bp/entities/ecos_*.json`, `vulpus_rp/entity/ecos_*.entity.json`, geradas por `python tools/gerar_ecos_criaturas.py` (texturas por script, geometria do próprio jogo, sem drops e sem XP). Sem comando novo: tudo pelo painel (Staff > Ecos dos Ausentes, ou Configurações > Ecos dos Ausentes).

- **Janela:** tudo vem de datas absolutas (`ecosInicio`, `ecosFim`, em ms; o dono edita pelo painel). Reiniciar o servidor não reinicia o cronômetro. O estado (antes, aberto, depois) e os avisos já dados ficam gravados no mundo, só para não repetir avisos. A conferência é a cada 5 s: abre sozinha (aviso geral e aviso na dimensão), avisa 1 h, 10 min e 1 min antes do fim e, ao fechar, devolve ao spawn quem estiver lá e some com as criaturas. Fechar é só bloquear o acesso: a dimensão não é apagada. Staff e dono entram sempre (modo teste: falas funcionam, nada é recompensado fora da janela). Quem aparecer lá por outro meio (tp) fora da janela volta ao spawn na próxima conferência.
- **Construir o mapa** (uma vez, antes do evento): Painel > Construir mapa. Roda aos poucos (10 ms por tick), com três áreas de ticking temporárias que são soltas no fim; se o servidor reiniciar no meio, o mesmo botão vira "Continuar construção" e retoma da última fase pronta. Nunca roda com a janela aberta. **Reconstruir** (só o dono, confirmação dupla) apaga e refaz tudo.
- **Portais:** a staff marca com o bloco olhado a **entrada** (no spawn; a pessoa clica) e a **saída** (dentro da dimensão). Chegada: o Limiar (coordenadas do mapa). Botão "Ir para Ecos" no menu da staff.
- **Objetivos:** um bloco marcado por objetivo (E01 a E13); clicar abre as falas, uma página por tela. Enigmas: opção errada só dá a pista e deixa tentar de novo. Cada objetivo dá os fragmentos **uma vez por pessoa** (`dadosJogador.ecos`, validado ao ler). `requer` mostra um texto neutro ("nada responde ainda"). Segredos (E03, E07, E11) são blocos comuns; elites e chefes vêm das criaturas.
- **Criaturas:** `vulpus:ecos_errante` (comum), `ecos_sentinela` (elite, paga E09 ou E10 conforme o ponto), `ecos_memoria` (E12, muda de nome e partículas) e `ecos_testemunho` (E13; ao 50% de vida invoca 2 errantes e o fog da arena pesa). Pontos de aparição marcados pela staff (tipo, máximo vivo, objetivo da sentinela), **teto global** `ecosTetoCriaturas` (14), reaparecimento lento `ecosReaparecerSeg` (90 s). Quem causou ao menos `ecosDanoMin` (4) de dano leva o fragmento do objetivo quando ela morre, uma vez por pessoa. Nada cai das criaturas.
- **Memória (E12) e Testemunho (E13):** clicar na criatura abre a conversa antes de lutar. E12: as duas respostas certas concluem sem luta; lutar também conclui. E13: soltar, guardar ou lutar dão os mesmos 3 fragmentos; muda só a última fala e o selo (`ecos_soltar` "Descanso", `ecos_guardar` "Memória", `ecos_lutar` "Vigília"), todos "Ecos dos Ausentes: ...".
- **Morrer lá dentro:** reaparece na entrada do Limiar. Os fragmentos entregues pelo evento já nascem com `keepOnDeath`; além disso o script tira uma foto de `vulpus:fragmento_alma` e `vulpus:ausente_*` a cada 5 s (e a cada dano) e devolve o que faltar no reaparecimento, recolhendo o que caiu no chão perto da morte (limitação: se o chão não estiver carregado, o item solto some em 5 min).
- **Atmosfera:** fog por área (`vulpus_rp/fogs/ecos_*`), visão noturna leve, sons só do jogo (`ambient.cave`, lamentos distantes de `mob.vex.ambient`, baixos e espaçados), partículas leves. Só roda com gente na dimensão.
- **Marcadores visuais** (`sistemas/ecos_marcadores.js`): (1) **rótulos flutuantes** sobre cada objetivo marcado (entidade `vulpus:texto` via `core/flutuante.js`, 1,8 bloco acima do bloco): linha 1 "✦ nome", linha 2 em cinza o tipo (fale, enigma, segredo, luta); os segredos E03, E07 e E11 e as sentinelas não entregam o nome ("✦ ???", "✦ algo escondido", "✦ Sentinela"). Um por objetivo (tag `vulpus_ecos_r_Exx`), criados ao marcar, recriados por uma varredura de 100 ticks se sumirem, removidos ao desmarcar e quando a janela fecha (como o texto é global, é igual para todos; o texto só aparece perto, pela configuração `textoAlcance`). (2) **Farol por jogador:** coluna de partículas `endrod` de 8 blocos (`player.spawnParticle`, só quem a recebe vê) a cada 20 ticks sobre os objetivos **que aquela pessoa ainda não fez**, a menos de `ecosFarolDistancia` blocos, só para quem está na dimensão, no máximo 24 partículas por pessoa por ciclo (os mais perto primeiro). Objetivos feitos não emitem; os que pedem outro objetivo antes (E12 e E13 sem o E08) ficam **sem farol**, para não entregar o caminho. (3) **Marcadores da staff:** Staff > Ecos dos Ausentes > "Mostrar marcadores (para mim)" (liga/desliga por pessoa, fica gravado, desligado por padrão; só staff e dono): colunas de partículas só para ela nos portais (verde = entrada, azul = saída), nos pontos de criatura (laranja) e, em vermelho, nos palcos do mapa ainda sem objetivo marcado ("falta marcar E05"), mais uma actionbar curta com o ponto mais perto ("Entrada", "Errante x1", "Sentinela→E09", "falta marcar E05"). Configuração (também em "Rótulos e farol" no painel): `ecosRotulos` (ligado), `ecosFarol` (ligado), `ecosFarolDistancia` (64, de 16 a 128). Antes da abertura os rótulos e o farol só existem com staff na dimensão; depois do fim, nunca. O `limpeza.js` e a limpeza de intrusos da dimensão poupam tudo que é `vulpus:*`. Teste: `teste_ecos_marcadores.mjs`.
- **Dono:** datas, reconstruir o mapa e resetar o progresso de uma pessoa (confirmação; os fragmentos no inventário ficam).
- **Configuração:** `ecosLigado`, `ecosInicio`, `ecosFim`, `ecosTetoCriaturas`, `ecosReaparecerSeg`, `ecosDanoMin`.
- **Teste:** `teste_ecos.mjs` no mock.

## Comandos

Os comandos funcionam com o `vulpus:` na frente e, na maioria, também sem ele (por exemplo, `/menu`). O `/hud` curto já é do jogo, então use sempre `/vulpus:hud`.

| Comando | O que faz |
|---|---|
| `/vulpus:menu` | abre o menu |
| `/vulpus:item` | devolve o item do menu, se você perdeu |
| `/vulpus:spawn` | vai para o spawn |
| `/vulpus:casa [nome]` | vai para uma casa (sem nome, abre o menu de casas) |
| `/vulpus:definircasa <nome>` | salva uma casa onde você está |
| `/vulpus:apagarcasa <nome>` | apaga uma casa |
| `/vulpus:voltar` | volta para onde morreu ou para antes do último teleporte |
| `/vulpus:tpa <jogador>` | pede para ir até alguém |
| `/vulpus:tpaqui <jogador>` | pede para alguém vir até você |
| `/vulpus:tpaceitar [jogador]` | aceita um pedido de TPA (sem nome: se houver só um, aceita; se houver vários, abre a lista) |
| `/vulpus:tpanegar [jogador]` | recusa um pedido de TPA (sem nome: igual ao `tpaceitar`) |
| `/vulpus:caudas` | abre o menu das Caudas (a moeda do jogo) |
| `/vulpus:diaria` | pega a recompensa diária |
| `/vulpus:cacada` | abre o mural da Caçada |
| `/vulpus:recompensa <jogador> <valor>` | põe Caudas na cabeça de alguém (online ou offline) |
| `/vulpus:spleef [ação]` | abre o Spleef; `entrar`, `sair` (sai da fila ou desiste da partida), `ranking`, `como` |
| `/vulpus:leilao` | abre o leilão |
| `/vulpus:vender [preço]` | sem preço, vende o item da mão para a Loja; com preço, anuncia no leilão |
| `/vulpus:ultravender` | vende o inventário todo para a Loja (encantados e itens com nome ficam) |
| `/vulpus:caixa` | abre a caixa de retirada do leilão |
| `/vulpus:perfil [jogador]` | abre o seu perfil (ou o de outra pessoa online) |
| `/vulpus:nivel [jogador]` | mostra o nível (o seu ou o de alguém online) |
| `/vulpus:hud` | liga ou desliga o placar do lado |
| `/vulpus:cla` | abre o menu do clã |
| `/vulpus:c <mensagem>` | fala só com o seu clã |
| `/vulpus:claconvidar <jogador>` | convida alguém online para o seu clã |
| `/vulpus:claaceitar [tag]` | aceita um convite de clã (sem tag: se houver só um) |
| `/vulpus:clarecusar [tag]` | recusa um convite de clã |
| `/vulpus:clacasa [nome]` | vai para uma casa do clã (sem nome: a primeira) |
| `/vulpus:cladepositar <valor>` | deposita Caudas no banco do clã |
| `/vulpus:apelido [nome]` | apelido do selo Kitsune (sem nome abre o menu; `tirar` volta ao nome da conta) |

Só para a staff:

| Comando | O que faz |
|---|---|
| `/vulpus:staff` | abre o menu da staff |
| `/vulpus:definirspawn` | define o spawn onde você está |
| `/vulpus:darcaudas <jogador> <valor>` | dá Caudas (valor negativo tira) |
| `/vulpus:cargo <jogador> <cargo>` | muda o cargo: `admin`, `staff_header`, `staff`, `helper_header`, `helper` ou `nenhum` (só Admin consegue; com a ponte ligada, quem tem cargo no Discord é ajustado por lá) |
| `/vulpus:modostaff` | modo Staff (veja abaixo): espectador sem coordenadas e teleporte por nome |
| `/vulpus:manual` | o manual da equipe dentro do jogo (cada cargo vê o da sua categoria e os de baixo) |
| `/vulpus:kitsune <jogador>` | liga ou desliga o selo Kitsune |
| `/vulpus:resetapelido <jogador>` | tira o apelido e a cor do nome de alguém |
| `/vulpus:clabypass` | liga ou desliga o bypass da proteção dos clãs (fica no log) |
| `/vulpus:tirarrecompensa <jogador>` | tira a recompensa da cabeça de alguém e devolve a quem pagou (sem a taxa) |
| `/vulpus:spleef staff` | abre o painel do Spleef; também `centro`, `camadas`, `salvar`, `resetar`, `espera`, `saida`, `topo`, `placar`, `comecar` e `parar` |

Só para o dono: `/vulpus:dono [ação]` abre o Painel de Dono ou faz uma ação dele (veja "Painel de Dono"); `/vulpus:dono reivindicar` vale para o primeiro Operador enquanto não houver dono.

**Quem é staff:** operador do mundo (ou quem tem nível de comando de operador), ou quem tiver a tag `vulpus:staff` ou `vulpus:admin`. Para dar a tag, use `/tag NOME add vulpus:staff` ou, pelo menu, Staff > Cargos e Kitsune.

**Configurações da staff:** Staff > Configurações tem 6 grupos: "Teleporte e casas", "Caudas e XP", "Leilão", "Clãs e guerras", "Caçada" e "Geral". As do Spleef ficam em Staff > Minigames (Spleef) > Spleef > Configurações.

## Como trocar a logo

1. Faça a imagem **quadrada** em PNG. O tamanho 128x128 é o ideal; até 256x256 funciona bem.
2. Salve por cima de `vulpus_rp/textures/vulpus/ui/logo.png`, com o mesmo nome (Laranja e Black usam essa). Os temas Kitsune têm a própria em `vulpus_rp/textures/vulpus/ui/sakura/logo.png`, `lunar/logo.png` e `espirito/logo.png`.
3. Gere o pacote de novo (`npm run build`) ou rode `npm run dev`.

O `npm run texturas` e o `npm run glyphs` refazem as texturas e os símbolos, mas **não apagam uma imagem trocada à mão**. Eles só sobrescrevem com `--forcar` (por exemplo, `python tools/gerar_glyphs.py --forcar`).

## Como criar um botão ou um menu novo

Os menus são montados com o "framework" que fica em `vulpus_bp/scripts/core/forms.js`:
- `Hub`: o menu principal, com as duas colunas;
- `Lista`: os submenus, que rolam;
- `confirmar`: uma pergunta de sim ou não;
- `perguntar`: um formulário com campos.

O tema do jogador (um dos 5) é aplicado sozinho pelo framework.

Exemplo de um submenu novo, num arquivo `vulpus_bp/scripts/sistemas/exemplo.js`:

```js
// @ts-check
import { ICONES } from "../config.js";
import { registrarComando } from "../core/comandos.js";
import { Lista } from "../core/forms.js";
import { ok } from "../core/util.js";

/**
 * @param {import("@minecraft/server").Player} player
 * @param {() => any} [voltar] o que o botão "Voltar" faz (vem de quem abriu este menu)
 */
export async function menuExemplo(player, voltar) {
  await new Lista("Exemplo")
    .texto("Escolhe uma opção:")
    .botao("Dizer oi", ICONES.sim, (p) => ok(p, "Oi! Que bom te ver."))
    .voltar(voltar)
    .abrir(player);
}

registrarComando({ nome: "exemplo", descricao: "Abre o menu de exemplo" }, (p) => menuExemplo(p));
```

Depois:
1. Acrescente `import "./sistemas/exemplo.js";` em `vulpus_bp/scripts/main.js`.
2. Para pôr o menu num botão do menu principal, use `menuExemplo(p, volta)` num `slot` em `sistemas/menu.js` (0 a 4 à esquerda, 5 a 9 à direita).
3. Rode `npm run check`, que confere os scripts, e depois `npm run build`.

Algumas regras:
- Os textos ficam nos arquivos de `vulpus_bp/scripts/textos/`.
- Não use emoji, porque a fonte do jogo não tem. Use `•`, `»`, `«`, `✔`, `✖` e `★`, ou os glyphs de `vulpus_bp/scripts/glyphs.js` (nunca em títulos de menu).
- Ícones: use os do `ICONES` em `config.js` ou qualquer caminho de textura do jogo.

## Onde ver os erros

- **No jogo:** vá em **Configurações > Criador** e ligue o **Registro de conteúdo** (Content Log), tanto o arquivo quanto a interface. Os erros aparecem na tela.
  - Os erros do addon começam com `[Vulpus]`, e os do chat com `[Vulpus Chat]`.
- **Arquivos de log:** ficam em `%APPDATA%\Minecraft Bedrock\logs`. Cole esse caminho na barra do Explorador de Arquivos.
- **Antes de abrir o jogo:**
  - `npm run check` confere os scripts (o BP e o chat);
  - `npm run verificar` confere o visual do menu e do placar contra o jogo instalado;
  - `npm run build` faz tudo isso e ainda gera o pacote.

## Teste rápido dos sistemas

Num mundo com o BP e o RP ativos (o ideal é ter uma segunda pessoa para o TPA):

1. **Menu:** abra pelo item e por `/vulpus:menu`. Confira a imagem VULPUS no topo, a saudação, a linha com selo, rank e nível, as Caudas, quem está online e a dica. São 10 botões.
2. **Spawn:** clique em Spawn e fique parado durante a contagem. Depois repita andando: tem que cancelar.
3. **Casas:** crie uma casa, vá até ela, mova, renomeie e apague (com a confirmação). Tente passar do limite de 3.
4. **TPA:** mande um pedido para a outra pessoa, que deve ver o aviso no chat e na barra. Aceite pelo menu e por `/vulpus:tpaceitar`. Teste também recusar, cancelar, esperar 60 s para vencer e bloquear em Ajustes.
5. **Voltar:** morra (não no vazio) e use Voltar; depois teleporte e use Voltar de novo.
6. **Caudas e XP:** pegue a diária (+15 XP junto). Jogue se mexendo e veja o XP subir no placar do lado; parado, não sobe.
7. **Nível:** abra Perfil > Nível e ranks, os Ranks, o Ranking e o Como ganhar XP. Para testar a troca de rank rápido, a staff pode pôr "XP por minuto ativo" em 100 nas Configurações (lembre de voltar para 3).
8. **Perfil, Ajustes e Regras:** confira rank, nível e cargo no perfil; ligue e desligue o placar do lado; troque o tema para Black e de volta (e, com a tag `vulpus:kitsune`, para Sakura, Lunar e Espírito); abra todas as páginas de Regras.
9. **Leilão:** anuncie um item da mão, veja ele em Comprar e em Meus anúncios, cancele (volta para o inventário) e anuncie de novo. Com outra conta, compre; o vendedor recebe as Caudas na caixa de retirada.
10. **Staff:** com operador ou com a tag, abra o painel, defina o spawn, mude uma configuração de cada grupo, dê e tire Caudas, mude um cargo em "Cargos e Kitsune", remova um anúncio em "Leilão (staff)" e pegue o item. Sem ser staff, o botão não aparece e `/vulpus:staff` recusa.
11. **Clãs** (precisa de 2 ou 3 contas; para ir rápido, a staff baixa os custos e o "Guerra: aviso antes de começar" para 0 em Configurações > Clãs e guerras):
    - crie um clã, convide a outra conta e aceite; promova e rebaixe; deposite e saque;
    - marque a base longe do spawn, veja os limites; com a conta de fora, tente quebrar, colocar, abrir um baú e uma porta (tudo barrado com aviso); na zona em volta, tente pôr um pistão (barrado) e um bloco comum (liberado);
    - crie um segundo clã, suba os dois para o nível 2 (a staff dá Caudas e põe "Clã: XP por minuto ativo" alto), declare guerra, espere começar e confira que o inimigo mexe na base e que o abate conta ponto; abater a mesma pessoa de novo antes de 5 min não conta; derrubar o líder dá ponto extra; no fim aparece o Caçador;
    - render-se, alianças, casa do clã, `/vulpus:c`, dissolver.
    - **bandeiras:** marque a bandeira dos dois clãs (Terreno), comece uma guerra de 15 min pelo Painel de Dono e: pegue a bandeira inimiga (ela vai para cima da cabeça), tente `/vulpus:spawn` e uma pérola (barrados), leve até a sua (captura +10), morra levando (cai; quem te derrubou ganha +3), devolva a sua caída (+2), deixe uma cair e espere 30 s.
12. **Visual Kitsune:** com `/vulpus:kitsune` em você, troque o apelido e a cor do nome em Ajustes; confira sobre a cabeça, no chat, no placar e no Perfil ("Conta:"). Escolha um tema para o clã, tire o selo com `/vulpus:kitsune` de novo: em até 10 s a tag do clã volta para a cor de antes.
13. **Caçada** (2 ou 3 contas): ponha uma recompensa pelo mural e por `/vulpus:recompensa` (confira a taxa na confirmação e no saldo); a caveira aparece em cima do nome da vítima e "Sua cabeça vale" no placar dela; mate a vítima com uma conta do mesmo clã (não paga: o motivo aparece no chat e na barra de quem matou, a vítima recebe "continua valendo" ao renascer e a staff vê no Log da Caçada) e com uma de fora (paga tudo, anúncio para todos); mate de novo logo depois (não paga: 5 min); bata e empurre a vítima numa queda ou na lava (paga para quem bateu); a staff tira uma recompensa em Staff > Caçada (staff) e o valor volta.
14. **Spleef** (2 contas; para ir rápido, a staff põe a contagem em 3 s nas Configurações do Spleef): monte a arena (passos em "Spleef"); entre na fila pelo convite da área de espera e pelo `/vulpus:spleef`; confira a largada em círculo, o 3-2-1, a pá quebrando na hora e a bola quebrando onde acerta; tente quebrar a parede, colocar um bloco, dropar a pá e jogar uma pérola (tudo barrado); caia da última camada (vai para a saída, sem a pá, com os seus itens); a outra conta vence (título, fogos, Caudas) e a neve volta sozinha; jogue de novo e saia do jogo no meio (ao voltar, vai para a saída sem a pá); use Encerrar a partida.

## Checklist de teste no jogo

Primeiro num **mundo novo** com "APIs Beta" ligado e sem cheats, com os três packs. Depois repita **sem o pack do chat** num mundo **sem experimentos**, para conferir que o resto não depende do Beta.

1. **Glyphs:**
   - aparecem no chat, sobre a cabeça, no placar do lado, no texto e nos botões dos menus;
   - uma cor (`§7`) antes do glyph muda a cor dele? (anotar);
   - o "VULPUS" em glyph na mensagem de primeira entrada fica com vãos entre as letras? (se ficar, avise: troca por texto).
2. **Menu principal:** botões alinhados, rótulos de 2 linhas sem cortar, imagem do título nítida, coroa no canto, foco andando pelas setas ou pelo controle.
3. **Temas:** em Ajustes > Tema do menu, escolher cada um dos 5 reabre já nele; conferir no Hub e numa lista (Casas, Regras > Comandos) o painel, o cabeçalho, os botões com o mouse em cima e apertados, o X, o divisor, a raposa do meio e a cor dos cabeçalhos de seção; sem a tag `vulpus:kitsune`, os 3 de Kitsune com cadeado; tirar a tag com Sakura escolhido volta ao Laranja; confirmar e formulários com campos continuam normais; abrir e fechar 10 vezes em cada tema sem travar (no celular também).
4. **Placar do lado:**
   - liga e desliga em Ajustes e em `/vulpus:hud`;
   - um título normal (subir de rank, primeira entrada) aparece inteiro e o placar continua;
   - trocar o tamanho da interface (GUI scale): a caixa volta em até 10 s;
   - no celular, não cobre os botões de toque;
   - a barra de baixo fica livre: a contagem do teleporte e o aviso de TPA aparecem;
   - aparece "+5" depois do ganho de Caudas por tempo.
5. **Níveis:** XP sobe 3 por minuto andando e não sobe parado; a diária dá +15; virar Raposinha mostra o título e o aviso geral; o nome sobre a cabeça tem 2 linhas e muda na hora.
6. **Cargos:**
   - `/vulpus:cargo` (Admin) muda o selo; operador aparece como Admin;
   - Helper não abre o painel da staff;
   - `/vulpus:kitsune` põe e tira o selo;
   - uma `/tag` feita fora do menu aparece em até 30 s.
7. **Chat:**
   - selo, `[nível]` e cor do nome certos;
   - colar um símbolo de coroa na mensagem não falsifica;
   - só com o chat (sem o BP), o chat fica o normal do jogo;
   - sem o Beta, o log recusa só o chat.
8. **Leilão, básico:**
   - anunciar uma espada encantada e renomeada, um livro assinado, uma shulker cheia e uma pilha de 64;
   - comprar com outra conta: o item chega idêntico (encantos, nome, conteúdo da shulker);
   - os nomes dos itens aparecem traduzidos nos botões (inclusive poções), e os glyphs aparecem no texto e nos botões;
   - um nome de bigorna comprido aparece cortado com "..." nos botões e inteiro no detalhe do anúncio;
   - o vendedor recebe 95% na caixa, inclusive offline (e vê o aviso ao entrar).
9. **Leilão, limites:**
   - a taxa de anúncio é cobrada e não volta;
   - o 6º anúncio é recusado;
   - preço 0, 1.000.001 e "abc" são recusados;
   - no Criativo, recusa;
   - o item do menu é recusado.
10. **Leilão, caixa e duplicação:**
    - expirar (a staff põe a duração em 1 h e espera) manda o item para a caixa;
    - cancelar devolve para o inventário;
    - com a caixa cheia, não dá para anunciar;
    - duas contas comprando o mesmo anúncio juntas: só uma leva, a outra não paga;
    - trocar o item da mão com o formulário aberto: recusa;
    - sair do jogo no meio de uma compra ou venda: nada some;
    - reiniciar o servidor: anúncios e caixa continuam;
    - a staff remove um anúncio: vai para a caixa do dono e aparece no log.
11. **Armazém:** o bloco em (0, -64, 0) continua bedrock depois de tudo e nenhum baú fica no mapa.
12. **Registro de conteúdo** sem "Unknown property" e sem erro `[Vulpus]`.
13. **Telas de outros addons e formulários com campos** continuam iguais aos do jogo.
14. **Clãs no jogo de verdade:**
    - tag `[ABC]` antes do selo sobre a cabeça e no chat, com a cor (ou o degradê) do clã;
    - TNT e creeper do lado de fora não abrem buraco na base; com a opção desligada, abrem;
    - porta, alçapão, botão, alavanca, placa de escrever, baú, barril, funil e bigorna: barrados para quem é de fora;
    - balde de lava/água e isqueiro na borda e na zona: barrados;
    - barco na água dentro da zona: barrado;
    - "Território de [TAG]" aparece ao entrar e ao sair;
    - reiniciar o servidor no meio de uma guerra: ela continua com o mesmo placar e o mesmo horário de fim.
15. **Bandeiras (Capture the Flag):**
    - a bandeira aparece no pedestal com a cor do clã, o pano tremulando e a tag em cima; trocar a cor do clã muda a do pano em até 2 s;
    - de noite ela continua bem visível; o feixe aparece de longe durante a guerra;
    - a bandeira pequena acompanha a cabeça de quem leva sem ficar muito para trás (anotar se treme);
    - de elytra: ela vai para o inventário ao pegar; vestir de novo volta para o inventário;
    - no celular: a bandeira e o feixe não pesam (anotar o FPS perto de duas bandeiras);
    - **estilos Kitsune:** com o selo, troque o estilo em Terreno e proteção > Estilo da bandeira e confira os 8: o pano troca de quadro (pétalas caindo, chamas, aurora andando), as orelhas e o enfeite girando no topo, as caudas soltas da Nove Caudas tremulando, a orbe em volta (Espírito, Brasa, Estelar) e a aura de partículas; tire o selo e veja a bandeira voltar à cor do clã em até 10 s; sem o selo, o menu mostra os estilos trancados.

16. **Caçada:** a caveira com o valor aparece em cima do nome (3 linhas) e some ao caçar; matar com arco, tridente ou lobo domesticado conta para quem atirou ou para o dono; espada com Aspecto Flamejante (a vítima morre queimando) e empurrar da beira contam; o anúncio e o som chegam para todos; quando não paga, a barra de ação de quem matou mostra o motivo.

17. **Spleef:** a pá não sai do inventário (dropar, baú, moldura); bater na neve quebra na hora até no celular; a bola de neve quebra o bloco certo e empurra quem acerta, sem dano; quem está no modo **aventura** consegue quebrar com a pá (anotar); o placar flutuante aparece com várias linhas e sem caixa; ninguém leva dano de queda entre camadas; quem sobe na parede é eliminado; `/reload` no meio: todo mundo sai e a neve volta.

## Limitações

- **Formulários com campos:** ficam com o visual normal do Minecraft em todos os temas, de propósito. Mexer neles quebra fácil a cada atualização.
- **Atualizações do jogo:** o visual do menu e do placar depende de arquivos internos do Minecraft.
  - A cada atualização, rode `npm run verificar` e refaça o checklist acima.
  - O verificador avisa quando um arquivo do jogo que o addon usa mudou.
  - O chat precisa da troca da versão Beta (veja "O chat").
- **Placar do lado:** usa o mesmo espaço do `/title`. Um `/title` de outro addon ou de comando pode ser cortado pelo placar.
- **Servidor:** o addon guarda tudo no próprio mundo e ainda não fala com o Discord (os níveis já usam a mesma conta, para ligar no futuro).
- **Sem loja:** as Caudas só compram no leilão, de outras pessoas, e pagam as coisas do clã.
- **Proteção dos clãs:** a API estável não tem evento de pistão, de líquido escorrendo nem de fogo se espalhando. A zona de amortecimento impede que alguém de fora monte essas coisas perto da base, mas algo construído **antes** da base existir (ou um rio de lava vindo de longe) não é barrado. Endermen, wither e bichos que quebram blocos também não são barrados, e placa de pressão e fio de armadilha disparam com quem pisa (não há como impedir pela API). Funis ficam proibidos na zona inteira (não dá para saber para onde apontam antes de colocar).
- **Bandeiras:** o Bedrock não tem o efeito "brilho" (glowing) na API estável: quem leva a bandeira fica marcado pelas chamas em volta e pela bandeira acima da cabeça. A API também não tem como cortar o planeio no ar: a elytra é tirada do peito (vai para o inventário). Tridente com Correnteza não é barrado (um salto muito grande derruba a bandeira, como um teleporte).
- **Caçada:** vale quem o jogo aponta como autor do golpe final; sem ele (fogo, queda, lava, explosão), vale quem feriu a vítima nos últimos 10 s. Golpe mais velho que isso, ou um monstro dando o golpe final, não paga.
- **Spleef:** quebrar a neve é por script (bater com a pá ou acertar a bola), então quem está no modo aventura depende de o jogo avisar a batida (confira no checklist). A torre é protegida contra quebrar, colocar, baldes e explosões; endermen e pistões não são barrados (como nos clãs). O reset precisa do chunk da torre: o addon mantém uma área carregada em volta dela.
- **Filtro de palavrões:** é simples (lista de palavras); a staff pode trocar a tag de um clã e tirar apelidos.

## Pastas

| Pasta ou arquivo | O que é |
|---|---|
| `vulpus_bp/` | pack de comportamento: manifest, item do menu e scripts |
| `vulpus_rp/` | pack de recursos: visual do menu e do placar, glyphs, texturas e textos |
| `vulpus_chat_bp/` | pack do chat (precisa de "APIs Beta") |
| `vulpus_ponte_bp/` | pack da ponte com o Discord (só no servidor dedicado; precisa de "APIs Beta") |
| `tools/build.py` | confere os packs e gera `dist/` (a ponte só como `.mcpack`, fora do `.mcaddon`) |
| `tools/instalar_dev.py` | copia para o modo de desenvolvimento e ativa num mundo (`--chat` ativa o chat) |
| `tools/verificar_ui.py` | confere o visual do menu e do placar contra o jogo instalado |
| `tools/gerar_texturas.py` | refaz as texturas provisórias |
| `tools/gerar_glyphs.py` | refaz os glyphs, o título VULPUS e as texturas do tema Black |
| `tools/gerar_bandeira.py` | refaz as texturas da bandeira (uma por cor de clã), o ícone do botão e a prévia `docs/previas/bandeiras.png` |
| `tools/gerar_temas.py` | refaz os temas Sakura, Lunar e Espírito, as raposinhas da escolha de tema e a prévia `docs/previas/temas.png` |
| `docs/` | especificações e pesquisa |
| `dist/` | o pacote gerado; não vai para o git |

### Ecos dos Ausentes: scoreboard próprio

Dentro da dimensão `vulpus:ecos` a sidebar troca o conjunto de linhas (`sistemas/ecos_hud.js` + `LINHAS_ECOS` em `textos/hud.js`, escolhido em `montar()` de `sistemas/hud.js`, depois do minigame): título "ECOS DOS AUSENTES", área atual (O Limiar, A Vila Silenciosa, O Arquivo das Almas, O Último Testemunho ou Passagem, pela região `REG` do mapa), tempo restante da janela ("14h 05min"; "fechada" se a staff testa fora dela), fragmentos "N/16" (e "na bolsa N" se houver no inventário), objetivos "N/13", Caudas e "Nv N • online N". Área e bolsa têm cache de 20 ticks por jogador. Mesmas regras do HUD (só reenvia quando o texto muda, `tituloLivre`, desligado respeitado, flags e marcas). Fora da dimensão nada muda. Sem tinta própria na caixa: a tinta usa as marcas numeradas das 20 Eras (`vulpus_era.json` gerado), e uma marca nova exigiria mudar o gerador de UI. Teste: `teste_hud_ecos.mjs`.

## Blocos de decoração Kitsune (LOJA DECORATIVA)

34 blocos de enfeite (identificador `vulpus:decor_<nome>`), vendidos só no **Cantinho Kitsune** com Caudas. Não aparecem no inventário criativo.

| O quê | Onde |
|---|---|
| Modelos (cubos em 0..16, frente = norte) | `tools/decor_modelos.py` e `tools/decor_modelos_b.py` |
| Motor: UV, textura procedural, geometria Bedrock, ícone isométrico, **verificador e corretor de z-fighting** | `tools/decor_motor.py` |
| Gerador | `python tools/gerar_decor_kitsune.py --previa` (só a prévia em `docs/previas/decor_kitsune.png`) ou `--escrever` (escreve tudo) |
| Saída | `vulpus_bp/blocks/decor_*.json`, `vulpus_rp/models/blocks/decor_*.geo.json`, `vulpus_rp/textures/blocks/decor_*.png`, ícones em `textures/vulpus/decor/`, entradas no `terrain_texture.json` e nos `.lang`, e o catálogo `textos/loja_decor_catalogo.js` (**gerado: não editar à mão**) |
| Loja, regra "só Kitsune", comandos de teste | `sistemas/loja_decor.js` (`/vulpus:decordar`, `/vulpus:decorvitrine`) |
| Sentar (banco, almofadas, tatame, tapetes) | `sistemas/sentar_decor.js` e a entidade `vulpus:assento_decor` |
| Hub do Cantinho Kitsune e atalhos (clã, Era) | `sistemas/ajustes.js` (`menuCantoKitsune`) e `sistemas/kitsune_atalhos.js` |

Para mudar preço, nome ou modelo: edite `decor_modelos*.py` e rode o gerador com `--escrever`. O gerador **falha** se achar duas faces coplanares visíveis (z-fighting) e, antes de falhar, tenta corrigir recuando a peça maior em 0,1 unidade. Dependências do gerador: `pip install pillow numpy`.

Regras do item: quem não tem selo Kitsune (nem é da equipe) e fica com um bloco decorativo o perde do inventário (`beforeEvents.entityItemPickup`, `afterEvents.playerInventoryItemChange` e uma varredura a cada 5 s), com o aviso "Apenas Kitsunes podem ter esse item". O leilão recusa esses blocos.
