# Changelog do Minecraft (Vulpus)

Textos prontos para colar no canal de changelog do Discord. O changelog da Kiza (bot) fica em `textos.py` e **só fala do bot**; este arquivo é só do jogo. Escreva para quem joga: o que mudou na prática, sem nome de arquivo nem de função. Cada versão tem a data, um título, o que é novo e o que foi corrigido. Só afirme o que já está no ar.

---

## 08/12/2026: a introdução não deixa mais ninguém passar batido

🎬 **Introdução garantida:** quem entrava pela primeira vez e tinha o teletransporte para a introdução recusado (por exemplo, por uma espera ou bloqueio na hora) **pulava a introdução**. Agora o jogo **tenta de novo a cada 4 segundos** até levar a pessoa, e ela não fica presa na tela do código enquanto isso.
🔁 **Foguinho refaz:** o **FOGUINHO1974**, que perdeu a introdução, volta a ser recém-chegado e passa por **ela inteira e pelos primeiros passos** na próxima vez que entrar (uma vez só).

🧪 Testado: checagem de tipos e testes de fiação. **Não testado dentro do jogo e ainda não enviado ao servidor.** Addon BP 0.3.173.

---

## 08/12/2026: THE THREE CROWNS, os reis das três dimensões

👑 **Reis das dimensões:** em cada dimensão (Overworld, Nether e The End) reina quem acumulou **mais tempo ativo** nela desde o lançamento. Parado (AFK) por mais de 5 min não conta. Quem é rei ganha uma **coroa flutuando sobre a cabeça** (cada dimensão tem a sua: Verdant Regalia, Infernal Sovereign e Void Emperor), a linha **REI** em cima do nome e o ícone da coroa no chat. A coroa some na sua própria tela, para não atrapalhar a visão.
⚔️ **Roube a coroa:** matar um rei, em qualquer lugar, leva **metade do tempo dele** naquela dimensão. Só vale se quem mata for outro jogador **de fora do time** dele, e a mesma dupla só repete depois de 6 h. Minigame, duelo e morte por mob não contam.
📣 **Avisos no chat:** quando o trono muda de mãos (coroação ou roubo), o servidor inteiro vê.
⌨️ **`/king`** mostra quem reina em cada dimensão (e se você é rei). `/king top` mostra o top 3 de cada dimensão e `/king historico`, os últimos reinados. Também funciona como `/rei`.
✨ A staff liga e desliga a coroa e as partículas pelos ajustes do bot.

🧪 Testado: checagem de tipos, testes de fiação em Python e um mundo falso no Node para a lógica. **Não testado dentro do jogo e ainda não enviado ao servidor** (a coroa, o brilho e a posição na cabeça precisam de conferência no jogo). Addon BP 0.3.172.

---

## 08/12/2026: o status do servidor informa a dimensão de cada jogador

👑 **Os Três Reis:** o aviso que o jogo manda ao Discord a cada minuto agora inclui em qual dimensão (Overworld, Nether ou The End) cada jogador está. É com isso que o bot soma o tempo de cada um por dimensão e mostra o rei de cada uma no placar. Quem está em minigame ou na introdução não conta.

🧪 Testado: testes de fiação em Python. **Não testado dentro do jogo e ainda não enviado ao servidor.** Addon BP 0.3.171.

---

## 08/12/2026: a introdução da Kiza espera o primeiro passo

🎙️ **Introdução:** a primeira fala da Kiza (e a música de fundo) só começam quando a pessoa **dá o primeiro passo** (a 0,6 bloco do ponto de chegada). Antes disparavam com o jogo carregando e a primeira mensagem se perdia. Se ficar parada, começa sozinha depois de 30 s.
🧪 **Simulação de novata:** quando a jogadora **BaiBai2337** (equipe) entra, passa pela introdução inteira como jogadora nova: levada à dimensão, modo aventura, comandos e teleportes bloqueados, música e falas, saída ao spawn **em sobrevivência** e a chegada simulada. Nada é gravado nem entregue. No fim aparece o recado do KOPE no chat. A lista fica em `SIMULAR_AO_ENTRAR` (`sistemas/intro_dimensao.js`).

🧪 Testado: checagem de tipos e testes de fiação em Python. **Não testado dentro do jogo ainda.** Addon BP 0.3.170.

---

## 02/12/2026: combate de 30 s, pólvora de Blaze, carinho nos pets e manual de poções

⚔️ **Etiqueta de combate:** bateu em outro jogador ou levou golpe dele? Os dois ficam **em combate por 30 s** (cada golpe reinicia a contagem) e **não dá para teleportar** (casa, spawn, tpa, rtp). A contagem aparece na barra de baixo. Duelos, minijogos e modo staff ficam de fora, e só vale jogador contra jogador (mob e ambiente não marcam). Ajuste da staff: `combatePvpSegundos` (padrão 30; 0 desliga).
🔥 **Blaze solta pólvora:** quando um **jogador** mata um Blaze, **40% de chance** de cair 1 pólvora. Ajuste da staff: `blazePolvoraPct` (0 a 100), no grupo "Drops extras".
🐾 **Carinho nos pets:** toque no **seu** pet (corações, ronronar e uma frase, com espera de 4 s por pet). É só enfeite: nenhum bônus, Cauda ou item depende dele. Botão para desligar no menu de pets; respeita "Efeitos especiais".
📖 **Manual de poções** em Dúvidas › Poções (manual), com 6 perguntas.
🔇 **Silêncio da equipe:** o mute/desmute feito no jogo é enviado ao bot (pedido com chave única, repetido a cada 30 s até o bot confirmar, sem duplicar). Dono e equipe continuam protegidos mesmo offline pelo registro de "equipe conhecida" (limite: nick nunca visto online com cargo).

🧪 Testado: regras puras (combate, sorteio, carinho, mute) em Node e checagem de tipos. **Não testado dentro do jogo ainda:** captura do dano (projétil/flecha), barra de baixo, corações e som do pet, drop do Blaze.

🔧 Por baixo: `core/combate_regras.js`, `sistemas/combate_pvp.js`, `core/drops_regras.js`, `sistemas/blaze_polvora.js`, `sistemas/pets_carinho_regras.js`, `core/equipe_regras.js`, `core/equipe_conhecida.js`, `sistemas/mute.js`.

---

## 30/11/2026: ferramentas novas, tridentes dos temas, lança na pose do jogo e fim da briga de textura

🛠️ **Ferramentas refeitas com a história de cada tema** (machado, picareta, pá e enxada; o machado-guitarra da Bocchi e a espada-alho-poró da Miku ficam como estão):
🦊 **Kitsune:** machado de perfil de raposa, picareta que é um torii inteiro, pá com o rosto da raposa e foice de rabo felpudo.
🌕 **Nove Caudas:** leque de caudas, caudas que se enrolam, pena de cauda e cauda em espiral.
💎 **Cristal:** aglomerado de cristais, duas ametistas em V, um diamante inteiro e foice de estilhaços.
🎵 **MikuDayo:** colcheia (a bandeirinha da nota é a lâmina), maria-chiquinhas, caixa de som e onda sonora.
🎸 **Bocchi:** picareta de braço de guitarra com palhetas, pá de caixa de papelão e foice de cabo de guitarra com plugue.
🛡️ **Cavaleiro KNT:** machado barbudo, martelo de guerra, pá em forma de escudo e alabarda de gancho.

🔱 **Um tridente por tema (11ª peça de cada coleção):** arremessável como o do jogo (segure o botão de usar, solte depois de meio segundo), com o desenho do tema também voando. Dano 8 no arremesso e 9 corpo a corpo, 250 de durabilidade (os números do tridente do jogo). **O tridente sempre volta** para o inventário (1 de durabilidade a menos); sem espaço, cai aos pés; no criativo não gasta. Na Forja Kitsune, leve um tridente do jogo para virar Kitsune ou Booster; as regras de Kitsune/Booster valem igual às outras peças.

🏹 **Lanças com cabeça própria por tema** (yari de orelhas de raposa, lâmina entre tufos de cauda, cristal comprido, lâmina com fones e mechas, palheta gigante de guitarra e pique com rodela e galhardete) e **Lança e tridente no osso `pole` do jogo:** a lança deixou o esquema próprio e passou a usar as poses do tridente do jogo (na mão, em 1ª e 3ª pessoa, e a pose de carregar ao segurar o botão de usar). Antes as variáveis de apontar do jogo giravam a lança para o lado errado. O enfeite que pendia do pé do cabo da lança saiu (caía no pulso de quem segura).

✨ **Briga de textura (z-fighting) corrigida em todas as armas e armaduras:** faces coplanares que piscavam (dentro de cada peça e entre capacete, peitoral, calça e botas) ganharam uma folga de 0,04 px, invisível a olho nu. Ferramentas de 22 a 144 pares brigando viraram 0; as armaduras Caudas, Cavaleiro, Cristal, Dragão, Kitsune e Bocchi tinham 1 cada.
📏 **Tamanho na tela garantido por teste:** nada passa de 20 px em 1ª pessoa e a lança/tridente ficam na faixa do tridente do jogo (testes novos conferem tudo, e também que nenhuma peça fica flutuando).
🧹 Saíram os 8 itens de teste da empunhadura (`/vulpus:armasteste`), que não eram mais usados.

🔧 Por baixo: `tools/armas3d_ferramentas.py` (desenhos), `tools/armas3d_tridentes.py`, `tools/zfight.py` (corrige a briga de textura), `tools/conectividade.py` (acha peça solta), `sistemas/tridente.js` (arremesso), entidade `vulpus:tridente_lancado` (BP + RP) e tests/tridente_harness (o JS roda no Node com um jogo falso: prova a lógica, não o jogo de verdade). **Ainda não testado no jogo: pose da lança e do tridente, arremesso e retorno.**

---

## 30/11/2026: Armadura do Dragão ganha pasta no criativo e passa a funcionar com /give

🐉 As 4 peças da **Armadura do Dragão** e a **Escama do Dragão** não eram reconhecidas pelo servidor (`/give` dava erro de sintaxe) porque item sem `menu_category` não é registrado. Agora estão na pasta "VULPUS — Armadura do Dragão" (equipamento do criativo). A regra continua: a peça é de quem a forjou/vestiu primeiro.

---

## 27/11/2026: inventário criativo organizado em pastas ("+")

📁 O criativo da VULPUS agora tem **14 pastas expansíveis** (as que abrem e fecham com o "+"), cada uma com ícone próprio, em vez de itens soltos:
🏗️ **Construção:** Luz e Lanternas (8), Estátuas e Enfeites (15), Mobília (9), Jardim e Tapetes (6), Molduras e Plataformas (16).
⚔️ **Equipamento:** uma pasta por coleção, com armadura, armas e ferramentas juntas (10 peças cada): Kitsune, Nove Caudas, Cristal Booster, Bocchi, Cavaleiro KNT e MikuDayo.
📦 **Itens:** Discos Musicais (9), Utilitários (3) e Máquinas do Arcade (6).
🔧 Por baixo: arquivo novo `item_catalog/crafting_item_catalog.json` (o catálogo do criativo) + `menu_category` de cada item e bloco + nomes das pastas nos textos pt_BR e en_US. Gerado por `tools/categorias_criativo.py`. Nenhum identificador mudou.
🙈 Continuam fora do criativo, de propósito: a Armadura do Dragão, as Escamas, as forjas e os itens de teste.

---

## 27/11/2026: equipamento exclusivo de Kitsune e de Booster

🔒 **A coleção Kitsune e o upgrade Nove Caudas são só de quem tem o selo Kitsune; as armaduras e armas de Booster (Cristal, MikuDayo, Bocchi, Cavaleiro KNT) são só de quem é Booster.**
♻️ Quem estiver com uma dessas peças **sem ter o direito** (nunca teve, o selo ou o boost venceu, ou ganhou de outra pessoa) a vê **voltar a ser Netherite**, no mesmo lugar, com a mesma durabilidade, os mesmos encantamentos e o mesmo nome. A lore que a Forja põe some; a que a própria pessoa escreveu fica.
👀 Confere a mochila, a barra, a **armadura vestida** e a **mão esquerda**, de 1 em 1 segundo e quando um item entra no inventário. Só converte se a pessoa continuar sem o direito por pelo menos 1 segundo (para não trocar por causa de um instante em que o selo ainda não carregou). Só o Dono fica de fora.
🛡️ Se uma peça não puder ser copiada com segurança, ela **não é mexida** (nunca some nem fica pela metade) e o motivo vai para o log do servidor. Cada conversão também fica no log, para auditoria.
🔨 **A Forja Kitsune agora exige o selo Kitsune** (antes qualquer jogador podia usar) para a coleção Kitsune e o Nove Caudas; a troca é recusada sem consumir nada. Booster continua exigindo a tag.
⚠️ Não alcança baús, barris, shulkers, baú do Fim, itens no chão nem quem está offline: assim que a peça cair no inventário de quem não pode, ela volta a ser Netherite.

---

## 27/11/2026: /vulpus:limparitem (Dono)

🧽 `/vulpus:limparitem <item> [jogador] [confirmar]`: tira todas as unidades de um item do inventário, da armadura vestida e da mão esquerda dos jogadores **online** (todos ou só um). Sem `confirmar` só conta quem tem. Existe porque o `/clear` do console não aceitou o nome de itens do addon (ex.: `vulpus:dragao_boots`). Não mexe em baús nem em quem está offline.

---

## 27/11/2026: registro de desempenho no log do servidor

📈 A cada 10 minutos, **só com gente online**, o servidor escreve uma linha no log com o TPS (atual, média e pior de 5 min), os jogadores, as entidades por dimensão e por tipo e os aglomerados que parecem farm. É **só leitura**: não muda nada no jogo. Serve para descobrir de onde vem o lag antes de qualquer otimização.

---

## 27/11/2026: /vulpus:resetjogador (Dono)

🧹 **Reset de jogador:** `/vulpus:resetjogador "nome"` mostra o que seria apagado de uma pessoa (online ou offline); com `confirmar` no fim, apaga os dados dela no addon (jogo, primeiros passos, jukebox, masmorra e qualquer propriedade do mundo com o id dela) e **grava um backup antes**. Não mexe em inventário, mundo, banimentos, clãs, listas compartilhadas nem na conta do Discord.
🧪 **Teste de novato para o Dono e a equipe:** quem tem a tag `vulpus:teste_novato` é tratado como jogador comum na introdução e na cela (o reset já põe a tag em quem é da equipe). Para voltar ao normal: `/tag "nome" remove vulpus:teste_novato`.

---

## 27/11/2026: golpe do andar 2 da masmorra

🧱 **Corrigido:** o bloco temporário do golpe do andar 2 (tremor, colunas, erupção) tinha o nome errado (`red_nether_bricks`, no Bedrock é `red_nether_brick`) e **nenhuma coluna subia**. Apareciam 153 erros no log em um único golpe. Agora as colunas de tijolo vermelho do Nether sobem normalmente.

---

## 27/11/2026: novato que já tinha entrado antes também faz a introdução + /vulpus:novatoreset

🧭 **Novato fora da introdução:** quem já tinha entrado antes mas ainda não terminou a chegada (fechou o jogo na tela do código, ou entrou antes da introdução ser ligada) agora também é levado para a introdução. Antes só valia para quem entrava pela primeira vez na vida.
📝 Quando um novato não é levado, o **motivo vai para o log do servidor** (fluxo desligado, dimensão ou saída sem marcar, teletransporte recusado).
🔁 **/vulpus:novatoreset <jogador> (Dono):** reinicia a introdução e os primeiros passos de um jogador online (data de chegada, chegada pendente, missões e cela) e já o leva para a introdução. Não mexe em Caudas nem em itens.

---

## 27/11/2026: cela do novato, atalhos da equipe e jukebox do lobby

⛓ **Cela do novato:** quem chega depois desta atualização (e ainda está nos primeiros passos) vê o **Menu do Vulpus virar um painel de missões** em tema de prisão, e o **portal de saída e o /rtp ficam fechados** até cumprir o básico. Quem já jogava não passa por isso, e a equipe nunca fica presa.
📋 **Missões (100 Caudas cada):** abrir o menu, resgatar a diária, marcar a casa, usar o **/esq**, jogar um jogo da **Feira**, entrar ou criar um clã e entrar na **Masmorra**. Vencer a Raposa Mãe é um bônus e não segura a cela. Ao cumprir as obrigatórias, a cela abre.
⏭️ **Pular tutorial:** botão no painel, com confirmação. Abre a cela na hora, **sem as Caudas das missões**. Configuração nova no painel da equipe: **Cela do novato** (liga e desliga).
🛠 **Painel de Administração:** **Silenciar (mute)** e **Ver inventário** em Pessoas, e **End: torres, dragão e armadura** em Servidor. Estavam num menu antigo que não abria mais; agora estão onde a equipe procura.
🎵 **Jukebox do lobby:** ao sair do raio, a música é cortada com garantia extra (tira qualquer som que sobrou).

---

## 26/11/2026: a música não segue mais para a Introdução

🔇 Ao entrar na Introdução (e ao sair dela, inclusive pelo Testar definitivo), o jogo **corta qualquer música que ainda estivesse tocando**: a da jukebox do lobby não continua tocando por cima da música da introdução nem depois que a pessoa vai para o spawn.

---

## 26/11/2026: jukebox do lobby com volume igual em todo o raio

🎧 No **modo lobby**, a música toca **sem direção e com o mesmo volume** para todo mundo dentro do raio (perto 40, normal 80, longe 130 blocos): virar, andar ou se afastar não deixa mais baixa ou só de um lado. Volume de fundo confortável (0,45), começa quando a pessoa entra no raio e para quando sai, e muda de faixa junto com a lista.
🔧 Por baixo: cada disco ganhou um som irmão `vulpus.lobby.musica_<chave>` (`is3D: false`, categoria música) no resource pack. Jukeboxes comuns não mudaram (som posicional).

---

## 26/11/2026: música mais baixinha, entrada suave e neblina curta na Introdução

🔉 **Música bem mais baixa:** de 0,3 para **0,14** do volume do arquivo (por baixo da voz da Kiza, sem atrapalhar). Continua constante o tempo todo.
🌅 **Entrada suave:** a Maré agora **sobe do silêncio em 6 s** (feito no próprio arquivo `intro_mare.ogg`, gerado por `tools/gerar_musica_intro.py`; o disco do Jukebox não mudou).
🌫️ **Neblina curta na Introdução:** quem faz a introdução (e o Dono no Testar e no Testar definitivo) vê tudo nítido até **4 blocos** e a neblina fecha por completo em **20 blocos**: não cega, mas não deixa ver além das paredes. O Dono **construindo** continua com a neblina longa de antes, para enxergar a obra. A cor ficou um violeta suave (`#413a58`).

---

## 26/11/2026: Introdução com música, falas mais calmas e Testar definitivo

🎵 **Música de fundo na Introdução:** do primeiro passo até sair, toca **Taka - Maré**; quando acaba, a da **chuva de arroz**; depois **Sobre Nós 2**; e volta ao começo. Volume **constante e confortável** (por baixo das falas da Kiza), na faixa de música do jogo, sem som 3D (não muda se a pessoa anda). *Por enquanto a "chuva de arroz" toca a **Aliança (Tribalistas)**: a faixa certa não está no servidor.*
🗣️ **Ponto 2 corrigido:** agora a Kiza fala **primeiro o aviso do procurado e por último as regras** ("antes de você ir, dá uma lida nas regras…"). Antes estava invertido.
⏱️ **Mais respiro:** 1,5 s entre uma fala e outra (eram 0,8 s) e a primeira fala espera 3 s para a música entrar.
🧪 **Testar DEFINITIVO** (menu da Introdução › botão novo, ou `/vulpus:intro definitivo`): o Dono faz a introdução **como um jogador novo de verdade**: teletransporte, modo aventura, comandos e teleportes bloqueados, música, falas por zona, saída para o spawn e a chegada completa de mentira no fim. Nada é gravado nem entregue; o modo de jogo de antes volta igual. Para parar a qualquer hora: `/vulpus:intro parar`.

---

## 26/11/2026: menu da Introdução com botões (círculo ou caixa de dois cantos)

🎬 **Introdução (Dono):** Painel de Dono › **Introdução (construir e configurar)** abre um menu com botões. **Ir para a Introdução** / **Voltar ao spawn**, **Ponto 1**, **Ponto 2** e **Saída** (cada um mostra o que está marcado), **Testar o fluxo**, **Ver a situação** e **Ligar/Desligar**.
📍 **Cada zona de dois jeitos:** **círculo** (onde você está, com raio de 1 a 8, perguntado num campo) ou **caixa de dois cantos**: **Canto 1: aqui**, vá ao canto oposto e **Canto 2: aqui**, ou **Digitar as coordenadas** (`x y z` e `x2 y2 z2`, com vírgula ou espaço). Também tem **Ir até o meio da zona** e **Apagar esta zona**.
✨ As zonas aparecem para o Dono como chamas no chão (anel para o círculo, contorno e pilares nos cantos para a caixa). Zonas antigas (círculo) continuam valendo. Os comandos `/vulpus:intro ...` seguem funcionando.

---

## 26/11/2026: as obras refazem sozinhas o que não carregou

🧱 **Obras (masmorra e montanha):** quando um trecho do mundo não estava carregado, os blocos daquele trecho ficavam de fora (o jogo pulava sem avisar). Agora a obra **anota o que faltou e refaz no fim**: carrega um trecho de cada vez (uma área de carga de 1 chunk, bem menos recusada que a janela grande) e escreve de novo, em até 3 rodadas. Se o jogo recusar até isso, **leva quem está construindo até o trecho** (queda lenta por 1 minuto) para o jogo carregar o entorno. O que ainda sobrar é avisado, com as coordenadas de exemplo. A barra de ação mostra "Reparando o que não carregou". Para a masmorra que já está construída: rode **Refazer a masmorra** de novo (devolve o terreno e constrói com o reparo ligado).

---

## 26/11/2026: o jogo manda o total de mortes para o Discord

💀 Cada aviso de morte agora leva o **total de mortes do jogador** (o mesmo número que o jogo guarda), para o `/perfil` do Discord mostrar o cantinho de **mortes em geral**. Nada muda para quem joga. Aparece no perfil a partir da próxima morte de cada pessoa.

---

## 26/11/2026: menu do End (oficina da torre), Fôlego do Fim e armadura pronta

🗼 **Menu do End (equipe):** Menu da equipe → **End: torres, dragão e armadura**. Tudo do End num lugar só. O **Dono** tem:
• **Gerar torre para editar (onde estou)**: no End, na altura do chão, monta uma **oficina grande** (41x41 de base e 110 de altura, com contorno em partículas verdes), chão de cimento branco e uma torre padrão de obsidiana no meio. Edite à vontade.
• **Salvar a torre editada como a nova**: mede o que você construiu, recorta no tamanho certo (largura e comprimento ímpares) e grava. O chão de cimento branco e a pedra do End do chão não entram.
• **Colocar a torre nas 10 posições** e **ligar/desligar o reparo automático** (os mesmos do comando `/vulpus:torres`).
• **Enterrar, não apagar:** onde a torre tem ar, a pedra do End do chão **fica**. A torre afunda 3 blocos no chão em vez de abrir um buraco.
Para todos da equipe: ver os cristais e as 10 posições, os **Matadores de Dragões** (lista; o Dono dá ou tira a tag) e a **Armadura do Dragão** (como funciona; o Dono pega escamas, a Forja do Dragão e o conjunto para testar).

🐉 **Fôlego do Fim (Armadura do Dragão, conjunto completo):** no End, o sopro do dragão e os golpes de Endermen e Endermites são **devolvidos** logo depois de levados. Nunca vale em duelo, minijogo ou espectador. A API do jogo não deixa cancelar o dano antes, então um golpe que mataria na hora não é evitado.

---

## 26/11/2026: botão para refazer a masmorra (Dono)

⚔️ **Masmorra nova no mesmo lugar:** no menu da equipe → **Obras**, o Dono agora tem o botão **Refazer a masmorra (6 andares, no mesmo lugar)**. Ele devolve o terreno da masmorra antiga (pela cópia de segurança guardada) e constrói os 6 andares novos a partir do mesmo canto de antes. Pede confirmação, roda aos poucos e dá para acompanhar ou cancelar em **Andamento**. Não use **Marcar o centro**: o centro já está marcado. Tire todo mundo da masmorra antes.

---

## 25/11/2026: botão do painel lateral virou um botão quadrado sol e lua

📟 **Painel lateral:** o botão agora é um **quadrado de 28x28 no canto de cima, à direita, do próprio placar**. **Sol** laranja = placar à mostra; **lua** azulada = escondido. **Toque DUAS vezes** (duplo toque) para alternar: o Minecraft só "seleciona" um botão da tela de jogo no primeiro toque e aperta no segundo; isso é limite do jogo, vale para qualquer botão na tela de jogo. O placar passou para o canto de cima, à direita (fixo), para o botão ficar sempre no canto dele, aberto ou fechado. O `/vulpus:hud` e o botão **Ocultar painel** do chat (um toque só) continuam funcionando.

---

## 25/11/2026: silenciar, ver inventário, detector de farms e modo emergência (equipe)

🔇 **Silenciar (mute):** Menu da equipe → **Silenciar (mute)**, ou `/vulpus:silenciar <nick> <30m|2h|1d> <motivo>` e `/vulpus:dessilenciar <nick>`. Sempre com prazo e motivo; vale até offline e depois de reiniciar. Quem está silenciado joga normal, mas o chat bloqueia a mensagem (e nada vai ao Discord). Só Admin e Dono silenciam alguém da equipe; dono não pode ser silenciado. Tudo fica no registro da equipe. Exige o pack **Vulpus Chat** ligado.

🎒 **Ver inventário:** Menu da equipe → **Ver inventário**, ou `/vulpus:inventario <jogador>`. Mostra equipamento, mão de trás, barra de atalhos e mochila (item, quantidade, encantos, durabilidade), **só leitura**: não pega, não move, não apaga. Cada consulta fica no registro da equipe. Ender chest e quem está offline não aparecem (limite do jogo).

🐄 **Detector de farms:** Desempenho → **Detector de farms**. Lista as quadras de 32 blocos com 25+ bichos ou 60+ itens soltos, com tipos, coordenadas e botão para ir até lá.

🚨 **Modo emergência:** se o TPS ficar abaixo de 12 por 45 s, o servidor para o nascimento de bichos e faz uma limpeza imediata, avisando só a equipe; volta sozinho depois de 60 s com TPS acima de 18 (no máximo 1 vez a cada 10 min). Também dá para ligar e desligar na mão em Desempenho. O estado fica salvo: se o servidor reiniciar em emergência, ela segue até o TPS voltar.

---

## 23/11/2026: 6 músicas novas, botão de emojis e botão do painel lateral corrigidos

🎵 **6 músicas novas** na Jukebox: os guardiões dos **andares 4, 5 e 6** da masmorra dão **Brisa Tímida**, **Última Dança** e **Pedido de Ônix**; **Flor Rasa**, **Dama de Cristal** e **Baka Neon** são discos de evento (a equipe entrega com `/vulpus:discodar <jogador> <disco>`). Cada um com ícone próprio.

😀 **Botão de emojis:** um toque agora seleciona UMA vez (o mapeamento duplicado do botão `menu_ok` foi removido; no toque do celular os dois disparavam e saíam dois emojis). Painel de emojis ganhou o botão **Ocultar painel**, que escreve `/vulpus:hud` na caixa de mensagem: é só enviar.

📟 **Painel lateral:** o botão do canto agora usa o mesmo molde de interruptor do jogo que o botão de emojis (o antigo não expunha o estado do interruptor, então o painel nunca sumia). Para quem joga no PC, onde o mouse não alcança a tela de jogo, o botão **Ocultar painel** do chat faz o mesmo.

---

## 25/11/2026: emoji antes do nome (Kitsune) e emojis refeitos de verdade

😺 **Emoji do nome:** quem tem o selo Kitsune escolhe um emoji que aparece **antes do nome**, no chat, sobre a cabeça e no placar (ex.: `🐱 Kope`). Fica em **Visual Kitsune → Emoji do nome** (grupos: carinhas, gestos, corações, bichos, comida, jogos e os emojis do servidor). A staff que reseta o visual de alguém também tira o emoji.

🖼️ **:emoji_38::** o desenho original era um rabisco a lápis sobre fundo branco e virava um borrão; agora é uma garota de cabelo curto desenhada à mão. A conversão automática do servidor passou a aceitar desenhos feitos à mão por nome (`emoji_sprites.SERVIDOR`).

🎨 **As 71 carinhas foram desenhadas à mão por peças** (rosto redondo com contorno e brilho; olhos, sobrancelhas, boca e detalhes de cada expressão como padrões pequenos), então os olhos não se misturam nem derretem. Macacos (4), dado, alvo, chave, 100, raiva, microfone, violão e festa também foram desenhados à mão; os demais passam pela conversão para pixel art (`tools/emoji_pixel.py`, corpo de 13 px). Coala ganhou olhos.

## 25/11/2026: emojis redesenhados em pixel art

🎨 **Emojis do teclado (237) refeitos em pixel art**, no estilo dos glyphs dos addons de emoji: corpo de 12 px com contorno escuro de 1 px, poucas cores, bordas duras e brilho leve (antes eram o desenho original só diminuído, borrado). Feito por `tools/emoji_pixel.py` (cada quadradinho recebe a cor que domina o pedaço do desenho, traços escuros como olhos e boca são preservados).

🦊 **Emojis do servidor:** os de desenho chapado (carinhas, ícones) também viraram pixel art; os de foto ou arte cheia de detalhe ficaram como estavam, porque pixelar piorava.

---

## 25/11/2026: painel de emojis refeito para o celular

😀 **Painel de emojis compacto** (132x146, antes 152x169 com abas largas demais): categorias (carinhas, gestos, comida...) com páginas numeradas pequenas, 5 colunas x 4 linhas de células de 22. Abre no canto de CIMA, longe do teclado do celular.

👆 **Toque no celular:** o botão do emoji usa o mapeamento de toque do addon de referência (`button.keyboard_toggle`) e não tem mais visual de "apertado", então não fica preso depois de soltar o dedo. A caixa de texto do chat no celular ganhou o mesmo arranjo do addon de referência.

📟 **Botão de esconder o painel:** saiu da faixa dos botões de toque do canto de cima (eles roubavam o toque) e foi para o meio da direita, maior (26). O botão **Painel** do painel de emojis continua escrevendo `/vulpus:hud`.

---

## 23/11/2026: Jukebox no modo lobby

🎶 **Modo lobby** da Jukebox Vulpus (só o dono liga, pelo menu da jukebox): toca todas as músicas em loop quando há gente por perto, com alcance e aleatório ajustáveis. Quem não é o dono só vê o que está tocando. O estado fica salvo e volta depois de reiniciar.

---

## 23/11/2026: servidor 1.26.66.1, discos musicais, Cavaleiros KNT e inventário criativo

🔧 Servidor atualizado para a **1.26.66.1** (manifestos conferidos; `min_engine_version` segue 1.26.50).

🎵 **3 discos musicais** (Laço de Âmbar, Ecos da Cidade, Canto das Águas): OGG Vorbis, duração real de cada faixa, sons registrados (`vulpus.musica_*`), ícones 16x16 próprios. Tocam na **Jukebox Vulpus** (bloco de 2 alturas, `vulpus:jukebox_baixo`): fila, repetir, aleatório, favoritas e até 6 playlists por pessoa; os discos do jogo não foram alterados. A música só é liberada ao **inserir o disco** na jukebox (uso único, vale em qualquer jukebox); alcance ajustável (perto, normal, longe); receita de fabricação; ícone de inventário mostra as duas metades; blocos com frente agora ficam virados para quem os coloca. Cada guardião dos andares 1 a 3 da masmorra dá o disco do andar, uma vez por pessoa (`/vulpus:discos` mostra a coleção; inventário cheio vira pendente).

⚔️ **Tema Cavaleiro KNT** (Booster): armadura e as 6 ferramentas, bandeira de clã com sol, cores Brilho/Clã KNT.

🗂️ **Grupos no inventário criativo**: Armaduras, Ferramentas, Armas, Cosméticos, Discos Musicais, Decoração e Utilitários (os identificadores não mudaram).

---

## 23/11/2026 (equipe): mobília em escala real e relatório de peças de booster

🪑 **Conjuntos de mobília** (`/vulpus:conjunto`, só equipe por enquanto): piquenique compacto e em família, chá com almofadas e cantinho de praça colocam todas as peças de uma vez, se houver espaço, e quebrar uma peça devolve tudo como item. A venda aos jogadores só entra depois de a equipe aprovar as prévias e o preço.

📋 **Relatório de peças de booster** (`/vulpus:boosterrelatorio`, só equipe): anota quem veste armadura de booster sem ser booster. **Por padrão é só relatório**: nada é tirado, bloqueado ou avisado.

😴 **Modo dormir** (`/vulpus:boostermodo dormir`, desligado): a peça de booster de quem deixou de ser booster fica guardada no inventário (nada some) e volta a valer se ele voltar a impulsionar. **Desfazer:** `/vulpus:desfazerpeca` troca a peça que você segura por Netherite comum, mantendo encantamentos, nome e desgaste (confirma usando duas vezes).

---

## 23/11/2026: as torres do End agora são nossas

🗼 As **10 torres do End** foram redesenhadas pela equipe: todas iguais, com o cristal no topo. Quando a luta com o **Ender Dragon** recomeça com os 4 cristais, as torres **voltam sozinhas**, e o dragão não as deixa destruídas por muito tempo.

💎 Quebrar o cristal durante a luta continua valendo: ele só volta quando uma luta nova começa.

🛠️ Equipe: `/vulpus:torres` (canto1, canto2, salvar, colocar, ligar, desligar, status, centros). Falta conferir no jogo se as posições batem com os cristais e se o respawn recria os pilares antigos.

---

## 23/11/2026: a Dungeon do Fim e a Armadura do Dragão

🐉 Quem **matar o Ender Dragon** ganha o título **Matador de Dragões** e abre o **andar 6 da masmorra, O Fim**, com o chefe **Ninho do Herdeiro**, que deixa **Escamas do Dragão**.

🛡️ Com **15 escamas** a **Forja do Dragão** transforma a sua peça de Netherite na **Armadura do Dragão** (mantém encantamentos, nome e durabilidade; presa ao dono). O conjunto completo dá **Rede do Vazio** (só no End), **Queda do Dragão**, aura e rugido. Nada vale em duelo ou minijogo, e não há vantagem em combate.

🛠️ Equipe: `/vulpus:dragao status|conceder|tirar|lista`.

---

## 23/11/2026: masmorras maiores e chefes mais espertos

🏰 Salas bem maiores, arenas desenhadas, paredes mais naturais e portais que seguram um instante.

💥 Golpes que mexem no chão (anéis que sobem, muralhas, colunas e espinhos, sempre com aviso), chefe **exposto** depois de um golpe forte e **fúria** na última fase.

🏅 9 títulos novos e aviso no Discord quando um guardião cai. A equipe precisa **regenerar a masmorra** para as salas novas valerem.

---

## 23/11/2026: lança e machado no lugar, e menos lag na feira

🗡️ Machado e enxada das armas 3D estavam com o gume para trás e foram corrigidos; a lança agora aponta e avança no golpe, com som de acerto.

🚀 Menos lag no lobby e na feira: modelos mais leves e cortados por distância.

🧪 Equipe: `/vulpus:armasteste` entrega 8 itens de teste (4 machados e 4 lanças) para conferir a pose certa no jogo; depois é só apagar.

---

## 18/11/2026: Kiza com forma humana

🧑 **Kiza mudou de corpo:** para socializar melhor, ela ganhou uma forma humana (cabelo preto, uniforme escolar). É a mesma Kiza, com as mesmas lembranças. A lenda ganhou o capítulo **VI. A forma humana**, e o texto de boas-vindas e algumas falas foram ajustados.

---

## 16/11/2026: Hunter na Instalação 7

🏭 **Mapa novo do Hunter:** a caçada saiu da floresta e foi para a Instalação 7, um complexo industrial abandonado de nove setores — recepção, átrio com mezanino, laboratório, sala de servidores, controle, criogenia, máquinas, carga e armazém. Cada setor tem cor, mobília e salas próprias, com corredores ligando tudo.

💻 **Computadores de verdade:** o objetivo agora é invadir computadores. A barra é **do computador**, não sua: se você sair no meio, o que já foi feito só volta devagar — e dá para terminar junto com outra pessoa, bem mais rápido. O painel no alto da tela muda de azul para laranja, vermelho e verde, então dá para ver de longe quem está quase pronto.

🚪 **Duas saídas:** quando os computadores acabam, as duas saídas abrem juntas. Fechada, a moldura é vermelha; aberta, fica verde.

👹 **O caçador caça:** ele enxerga pelo complexo e é mais rápido. Em compensação, **agachar longe dele faz você sumir do faro** — a tela avisa quando ele perde e quando acha você de novo. E se ele se perder de vez, volta a rondar os computadores (com aviso sonoro).

⚔️ **Armas Kitsune e de Booster em primeira pessoa:** estavam gigantes, cobrindo metade da tela. Agora têm o tamanho de um item normal, continuam seguindo a mão e acompanham o agachar.

🔧 **Correções:** as portas tinham uma fileira de blocos no chão que obrigava a pular. Quem entrava no Hunter às vezes era devolvido na hora. As duas coisas foram resolvidas.

---

## 12/11/2026: Limpeza com histórico e aviso de morte

🧹 **Aviso ao morrer:** quando você renascer, o chat mostra onde ficaram seus itens, em quantos minutos eles somem sozinhos e a hora da próxima limpeza. Itens soltos no chão somem sozinhos 5 minutos depois de cair (regra do jogo, não é a limpeza).

🕒 **Próxima limpeza certa:** o painel da staff agora mostra a próxima limpeza que de fato vai rodar. As marcadas perto do reinício (00:00 e 12:00) são puladas, então a próxima depois das 23:30 é às 00:30.

📜 **Histórico das limpezas (staff):** Staff > Configurações > Limpeza automática > Histórico guarda as últimas 50 (hora, se foi automática ou manual, itens, mobs e quais mobs). Também sai no log do servidor.

🏳️ **Bandeiras viraram estandartes:** pedestal em degraus, mastro facetado com anéis, borlas que balançam e tremular com rajadas. As Kitsune ganharam orelhas, enfeite em cruz, ponta de lança e a hitodama (fogo-fátuo) girando; os detalhes de luz do pano brilham à noite. Só visual.

---

## 11/11/2026: Bases protegidas do fogo e molduras alinhadas

🔥 **Bola de fogo não queima mais a base dos outros:** quem não é do clã (e não está em guerra) não consegue incendiar um território com bola de fogo; o fogo some na hora. O aviso agora diz o caminho: **inicie uma guerra** (Menu › Clã › Guerras) para poder atacar.

💎 **Bandeira Booster renovada:** agora é um cristal com coroa e um anel de luz orbitando, sobre um pano violeta com estrelas ✦ (nada de neve ou raposa).

💙 **Nova bandeira MikuDayo** (só para Boosters): a Hatsune Miku em pixel art sobre um pano azul, com notas musicais e o nome de **Wendlx**, que sugeriu. Escolha em `/booster` › Bandeira.

🏳️ **Bandeiras viraram estandartes:** pedestal em degraus, mastro facetado com anéis, travessa no alto com borlas que balançam, franja na barra do pano e um tremular com rajadas de vento. As Kitsune ganharam orelhas de raposa de verdade, o enfeite do tema em cruz (aparece de qualquer ângulo), ponta de lança e a hitodama (fogo-fátuo) girando e pulsando em volta. À noite a orbe, o enfeite e os detalhes de luz do pano (estrelas, brasas, lua, chamas) brilham. Tudo é só visual: nada muda nas guerras.

🛡️ **Armaduras redesenhadas:** a armadura **Kitsune** ganhou um visual novo, bem mais justo ao corpo (acabou o "inchaço"): capacete de samurai com orelhas de raposa, peitoral laqueado com faixa e emblema, ombreiras em lâminas, coxotes e grevas. Continua só visual: mesmos números da Netherite.

🦊 **Nove Caudas (upgrade):** na **Forja Kitsune**, uma peça Kitsune vira a versão Nove Caudas (branca e dourada, com nove caudas em leque nas costas), mantendo durabilidade e encantamentos.

💎 **Armaduras exclusivas de Booster:** **Cristal Booster** (coroa, ombreiras e gema de cristal) e **MikuDayo** (fones, tranças azul-turquesa, gravata e saia). Na Forja, uma peça de Netherite vira uma delas. Também tem boneco de vitrine no spawn mostrando todas as armaduras.

🛠️ **Corrigido:** as armaduras novas não "brigam" mais com a camada de roupa da sua skin (jaqueta, mangas, calças): antes davam piscadas e partes atravessadas no personagem. Nas molduras, o fundo também não pisca mais por cima do fundo original.

🧍 **Bonecos das vitrines no spawn:** o suporte de armadura (armor stand) sumia no lobby porque o jogo o conta como "bicho" e o spawn apagava bichos. Agora ele é liberado no lobby e no Arcade, e os bonecos das vitrines aparecem vestidos: o de nomes Kitsune com a armadura Kitsune, o de nomes Booster com a Cristal, e os de armaduras trocando de conjunto.

✨ **Armaduras revisadas peça por peça:** conferimos todas as peças (inclusive cristais, caudas e fones) em 3D contra piscadas e brigas entre faces, e ajustamos as que ainda brigavam entre si ou com a sua skin.

🛡️ **Vitrines à prova de mão boba:** ninguém consegue tirar a armadura, trocar peça ou bater nos bonecos das vitrines do spawn. As armaduras também foram refeitas para não piscar nem brigar com as outras peças e com a sua skin.

🎀 **Kitsune e Booster separados:** as armaduras, bandeiras e nomes de cada um têm a sua própria vitrine no spawn, e cada painel (Kitsune e Booster) agora tem o botão das suas armaduras, explicando como conseguir.

🖼️ **Molduras mais bonitas:** a borda agora tem dois degraus (um friso escuro por fora e o anel claro com uma linha de incrustação por dentro), gemas nos quatro cantos e um fundo de veludo com detalhes. Cada tema mantém as suas cores.

🖼️ **Molduras:** corrigido o alinhamento da borda do tema nas 6 direções (parede, chão e teto).

---

## 10/11/2026: Fornalha do Nether, carne podre útil e molduras mais seguras

🔥 A **Fornalha do Nether** chegou! Receita: **pedregulho** no topo e nos lados e **3 rochas do Nether** embaixo. Acenda com o **isqueiro** e ela **nunca mais apaga**: não gasta combustível e funde **2× mais rápido** que a fornalha comum. O preço é o risco: encostar nela machuca, igualzinho a um cacto. Toque nela para abrir o menu: escolha o item e a quantidade, o que está fundindo fica guardado na fornalha e você volta depois para **Coletar** (quebrar a fornalha devolve tudo).

🥩 **Carne podre agora serve para algo:** ela vira **couro** na fornalha, no defumador, na fogueira e na Fornalha do Nether, e **4 carnes podres** viram **1 pó de osso** na bancada.

🖼️ **Molduras de verdade:** as molduras da loja agora são a moldura do próprio jogo, com a borda no tema da sua bandeira por cima. O item aparece do jeito certo, gira ao clicar, funciona com funil e comparador e não some mais (acabou o problema das espadas). A **Moldura Invisível** é só o item, sem a madeira. As molduras antigas viram as novas quando você clica nelas, e o que estava dentro cai no chão. A moldura brilhante comum do jogo também fica invisível.

---

## 06/11/2026: Arcade e Skybound (primeira versão)

🕹️ **Arcade:** um portal no spawn leva a um salão de fliperama em penumbra, com cúpula estrelada, globo de cristal no centro e três máquinas. A do **Skybound** já está ligada; **The Backrooms** e **The Hunter** estão "dormindo" (em breve). O portal roxo ao sul volta ao spawn.

☁️ **Skybound:** ao tocar na máquina você chega à Praça, uma ilha no céu com arcos para a **sua ilha pessoal**, para visitar amigos, para as ilhas públicas (em breve) e para voltar ao Arcade. Cada pessoa ganha uma ilha só sua, com casinha, jardim e o Núcleo Celeste adormecido. Só você constrói nela; quem visita só olha (e você abre ou fecha as visitas em `/vulpus:skybound`). Cair no vazio não machuca: o vento te traz de volta.

🌠 **Progressão:** estrelas cadentes caem na sua ilha de tempos em tempos; quebre o cristal para ganhar **Essência**. O **Núcleo Celeste** sobe de nível e libera materiais na loja do Núcleo (toque nele). 🛠️ **Painel da ilha** (no `/vulpus:skybound` e no Núcleo): você decide quem pode voar (asas de nuvem), construir, quebrar e usar, por pessoa ou para todos; também expulsa e bloqueia. O píer da ilha volta para a Praça. Sem monstros no Arcade e no Skybound, e textos flutuantes explicam cada lugar.

✨ Tem guia da Kiza na primeira vez, transição suave, títulos, dicas na barra de ação, partículas e neblina própria de cada lugar.

---

## 06/11/2026: molduras viraram blocos de verdade

🖼️ As molduras (invisível, Kitsune e Booster) agora são **blocos**: colocam e quebram como bloco, têm a seleção de bloco, dá para pegar com o botão do meio e soltam a si mesmas e o item de dentro. Prendem na parede, no chão e no teto. Com item na mão, clique para pôr ou trocar; de mão vazia, clique para girar o item (45° por clique); agachado e de mão vazia, tira o item. As molduras antigas viram bloco sozinhas, com o item dentro. O item da moldura agora fica guardado no mundo: se algo o apagar ou mover, ele volta sozinho. Segurar o toque não repete mais o clique, e a staff mexe nas molduras até no spawn. 😀 Emojis: abas do painel com o desenho certo e mensagem só de emojis do painel não é mais barrada.

---

## 06/11/2026: vantagens para Server Boosters

💖 Quem impulsiona o servidor do Discord ganha, no jogo, só coisas de estilo e conforto (nada de vantagem em combate ou na economia): ✦ selo ao lado do nome no chat, 🏠 +2 casas, ✨ entrada com brilho e a 🖼️ Moldura Booster (borda rosa na loja decorativa). 🎨 **Cantinho Booster** (`/vulpus:booster` ou Ajustes): 2 cores de nome e 2 de clã animadas (sem nível), bandeira Booster do clã, mensagem do chat em branco rosado e a sua frase de chegada (use {user} para o seu nome). Liga sozinho quando o jogo sincroniza com o Discord.

🔧 **Correções:** emojis do chat com o tamanho certo (apareciam enormes), botão do painel lateral de volta ao canto da tela e agora esconde e mostra de verdade o placar, abas do painel de emojis com o desenho em vez de "...", e mensagem feita só de emojis do painel não é mais barrada como "só símbolos especiais".

---

## 06/11/2026: emojis do teclado, tamanho certo e botão do painel lateral

😀 **Emojis do teclado no chat:** os mais usados (237: carinhas, gestos, corações e símbolos, bichos e natureza, comidas, jogos e objetos) agora aparecem de verdade. Vale escrever com o teclado do celular ou tocar no **botão de emojis** do canto do chat (painel com páginas). No Discord eles chegam como emoji normal, e os do Discord chegam no jogo como imagem.

🔎 **Tamanho e nitidez:** a folha dos emojis (do servidor e do teclado) agora usa o tamanho do próprio jogo, com o desenho em 14 unidades de tela (um pouco maior que a letra). Mais nítido e sem ocupar a linha toda.

👆 **Painel lateral:** botão no canto superior direito da tela para esconder e mostrar o placar do lado, direto no aparelho (sem comando e sem servidor). O `/vulpus:hud` continua desligando de vez. Desenhos do teclado: Twemoji (CC-BY 4.0), em `addon/CREDITOS.md`.

---

## 06/11/2026: Moldura Invisível, molduras Kitsune e a linha da praça

🖼️ **Moldura Invisível** (todos os membros): receita sem forma com **1 moldura + 1 painel de vidro**. Prende na parede (lado de um bloco). Com item dentro só o item aparece; vazia, mostra um contorno fraquinho para dar para achar. Clique com um item na mão para pôr (se já tiver, troca), de mão vazia para tirar, e bata na moldura para recolher tudo. Respeita bases de clã e o lobby.

✨ **Molduras Kitsune** (Loja Decorativa, só quem tem o selo): 12 bordas, uma para cada tema de bandeira. As de **Sombra** (conquista Procurado), **Brasa** (Muito Procurado), **Estelar** (Cabeça Lendária) e **Ditadora** (Raposinha Esperta) pedem a conquista para comprar.

🪑 **Linha da praça** (Loja Decorativa): **Banco de Praça** (ocupa o bloco inteiro, dá para sentar), **Poste de Praça** (luz 14), **Jardineira** e **Mesa de Piquenique**.

---

## 06/11/2026: fim dos eventos de Halloween e de Finados

🎃 **O Último Outono de Hollow** e 🕯️ **Ecos dos Ausentes** já passaram e saíram do servidor: o diário do Hollow (`/vulpus:hollow`), a dimensão dos Ecos, as criaturas, a Armadura dos Ausentes e os Fragmentos de Alma deixam de existir. As conquistas dos eventos continuam no perfil.

🪄 **Varinha da Administração:** a varinha que levitava blocos e pessoas ficou como ferramenta de admin. Só Admin e Dono usam (pegam em Menu > Staff). Sem limites: alcance de 128 blocos, segura o tempo que quiser, sem recarga e sem durabilidade, em qualquer lugar. Só não pega bloco que guarda itens ou dados (baú, placa, cabeça...) nem porta e cama, para não apagar o que está dentro. Não se fabrica mais.

---

## 04/11/2026: correções no placar de kills e nos duelos

🗡️ **Placar de kills**
- Morreu de queda, lava, fogo ou void até 10 s depois de apanhar de alguém? A kill agora é de quem bateu por último (antes não contava para ninguém). Flecha continua valendo para quem atirou. A mensagem de morte no Discord segue o mesmo critério.
- O nome ficou **kills** em todo lugar (antes aparecia "abates" no Discord e no site).

🔗 **Os mesmos números no jogo, no Discord e no site**
- O placar de kills e o ranking de duelos do Discord, do `/perfil` e do site agora são uma cópia do placar do jogo, atualizada a cada 30 segundos. Antes o bot contava sozinho pelas mensagens de morte (com regras um pouco diferentes) e os números não batiam.
- Na primeira vez, o jogo mandou o placar inteiro e o antigo do Discord foi trocado por ele.
- O ranking de duelos do Discord e do site segue a temporada atual do jogo; quem ainda está na colocação não aparece.

⚔️ **Duelos:** as 10 arenas estão construídas (a área de cada uma agora carrega inteira antes de montar).

## 03/11/2026: Árvore de Talentos (no site), duelos consertados e bônus de habilidade

🌳 **Árvore de Talentos**
- Cada nível de habilidade (Mineração, Lenhador, Fazendeiro, Combate e PvP) dá **1 ponto de talento**; o nível 10 dá 2. Vale o maior nível que você já alcançou (morrer não tira talento).
- Os pontos se gastam **só no site**: Home › **Árvore de Talentos**, entrando com o Discord. O que você confirma lá chega no jogo sozinho em até um minuto, com aviso no chat. No jogo, Atividades › Habilidades › **Meus talentos** mostra o que está ativo.
- ⚠️ **Mudou:** o **VeinMiner**, o **Tree Capitator** e a **colheita em área** agora se **liberam na árvore** (2 pontos cada). O nível da habilidade continua aumentando o tamanho deles (veio até 48, árvore até 96 troncos, colheita 5x5). Quem já tinha nível 2 tem pontos para liberar na hora.
- Bônus para escolher, em 5 ramos: mais pontos de habilidade, **Pepita da Sorte** (o minério solta 1 a mais), **Veio Profundo** e **Copa Inteira** (veio e árvore maiores), **Replantio** (a muda volta sozinha), **Colheita Farta**, **Adubo Natural** (a planta replantada já nasce crescida), **Foice Larga** (colheita até 7x7), **Essência** (mais XP de monstro), **Couro Grosso** (perde menos ao morrer), **Ritmo de Picareta** e **de Machado** (Pressa ao minerar ou cortar rápido), **Fôlego de Caçador** (Regeneração ao caçar rápido), **Embalo** (ações seguidas dão até +12% de pontos), **Primeiro Raio do Dia** (os primeiros pontos do dia valem em dobro) e **Raposa Sábia** (+5% em tudo).
- A árvore inteira custa bem mais do que dá para juntar: é escolha. **Redistribuir** é grátis uma vez a cada 7 dias. Nenhum talento dá vantagem em PvP e nada se compra.

⚔️ **Duelos consertados:** a montagem das arenas não fica mais "construindo" para sempre. Cada arena vale assim que fica pronta (dá para duelar com só algumas prontas), o progresso aparece na tela, uma arena que falha não para as outras, e o painel da equipe mostra quantas estão prontas e tem "Construir as que faltam" e "Destravar a construção".

⚔️ **Dano dos duelos corrigido:** o golpe final agora conta a armadura. Antes o duelo acabava cedo demais (um golpe de espada de ferro podia encerrar a luta, como se ninguém estivesse de armadura). A armadura do kit é conferida de novo no começo da luta, e os dois começam a luta com a vida cheia.

---

## 03/11/2026: Duelos 2.0, Pontos de Habilidade e placar de kills

⚔️ **Duelos 2.0** (Atividades › Duelos)
- **Uma fila rankeada só**: ninguém precisa escolher o mesmo kit para se achar. O kit de cada partida é sorteado entre os que **nenhum dos dois vetou** (em Kits, cada um veta 1).
- **5 arenas novas** com cenário de verdade, duas de cada (10 duelos ao mesmo tempo): **Coliseu Vulpino**, **Templo Kitsune**, **Ruínas da Floresta**, **Forja do Nether** e **Pico Gelado**. Prévias em `docs/previas/duelo_*.png`.
- **6 kits** com prévia do que vem em cada um: Clássico, Diamante, Machado, Arqueiro, Maça e vento, e Lança.
- **Colocação** (as 5 primeiras partidas da temporada valem mais), divisões com subdivisões (Bronze III até Diamante I) e o topo **Nove Caudas**. **Temporadas**, ranking e um placar flutuante que a equipe pode pôr no lobby.
- **Desafie** alguém pelo nome (com kit e mapa), peça **revanche**, **assista** duelos e **visite** as arenas antes de jogar.
- Tela de **VS**, contagem, vida do oponente na tela e **resumo** no fim (dano, golpes, flechas, maçãs). Sair do jogo ou desistir no rankeado tira ELO extra e dá 2 minutos de espera.
- O seu ELO aparece no perfil do jogo e no `/perfil` do Discord.

⭐ **Pontos de Habilidade** (Atividades › Habilidades, ou no Perfil)
- **Mineração, Lenhador, Fazendeiro, Combate e PvP** sobem com o que você faz; morrer para monstro tira um pouco de Combate, morrer em PvP tira um pouco de PvP.
- Benefícios (sempre **agachado** com a ferramenta certa, e dá para desligar cada um): **VeinMiner** (a picareta quebra o veio inteiro, até 48 blocos no nível 10), **Tree Capitator** (o machado derruba a árvore; casas de tronco nunca caem), **colheita em área** (a enxada colhe e replanta 3x3 ou 5x5), XP extra contra monstros e **títulos de PvP**.
- Justo: Fortuna e Toque de Seda valem, a ferramenta gasta durabilidade em cada bloco, bloco que você mesmo colocou não rende, cada habilidade tem teto por minuto e nada funciona dentro de base de clã alheia nem no lobby.

🗡️ **Placar de kills** (Atividades): quem mais venceu outros jogadores no mundo. A mesma dupla vale no máximo 3 vezes por hora. Também no canal de placares do Discord.

😀 **Emojis do Discord no chat:** escreva `:nome:` de um emoji do servidor no chat do jogo e ele aparece como o emoji no Discord. O que vem de lá chega como `:nome:` e vira a imagem do emoji quando a equipe gerar a folha (`tools/emojis_mc.py`).

📈 **Desempenho (equipe):** Staff › Desempenho mostra o TPS de verdade (20 = sem lag), o que mais pesa no mundo (tipos de entidade) e limpa itens soltos com 15 s de aviso. O TPS também aparece na Central da Administração do Discord.

🐞 **Correção:** no **Bedwars** (e nos outros minigames e nos duelos) quem era do mesmo clã não conseguia bater no colega. O fogo amigo de clã agora vale só no mundo normal.

---

## 03/11/2026: Exílio, ban ligado ao Discord e canal de clã

🛠️ **Painéis da equipe:** em Staff › **Moderação: ban e exílio** a equipe exila, bane (só Admin e Dono) e libera por formulário, sem decorar comando, e vê quem está impedido. Em Staff › **Duelos (staff)** há o estado das arenas, construir arenas (Dono), encerrar duelos, limpar a fila e visitar uma arena.

🛠️ **Painel do líder (Discord):** no canal do clã, o líder tem um painel com resumo do clã, aviso para os membros e até 3 canais extras.

🐞 **Duelos:** corrigido um erro ao montar as arenas (o bloco do Templo Kitsune tinha um nome errado).

⚔️ **Duelos rankeados (novo):** em Atividades › Duelos, ou `/vulpus:duelos`. Duelos 1x1 em arenas próprias, numa dimensão separada do Sobrevivência, com vários duelos ao mesmo tempo sem se atrapalharem. Escolha rankeado (vale **ELO**) ou casual, e um kit (Clássico, Diamante, Machado ou Arqueiro). O que você carrega fica guardado e volta inteiro no fim; ninguém perde item. O ELO e a divisão aparecem no seu perfil, e há um ranking. Divisões: Filhote, Bronze, Prata, Ouro, Platina, Diamante e Nove Caudas. Jogar várias vezes seguidas contra a mesma pessoa deixa de valer ELO.

🚫 **Exílio (novo):** a equipe pode exilar alguém **só do Minecraft**, por um tempo (`/vulpus:exilio nick 3d motivo`). Quando o prazo acaba, a pessoa volta sozinha. No Discord ela não é banida: só ganha uma tag **Exilado**. É para casos que podem ser resolvidos.

🔨 **Banimento:** `/vulpus:ban` e `/vulpus:desban` agora falam com o Discord: banir ou desbanir de um lado vale no outro, também pelo nick. `/vulpus:banidos` mostra a lista.

🏰 **Clãs nível 7+:** o líder vê o botão **Criar canal no Discord** no menu do clã. O clã ganha uma categoria privada (chat, avisos e voz) e os cargos de Líder e de Membro. Só recebe cargo quem ligou a conta do jogo ao Discord (`/minecraft vincular`). Cada clã só pode criar uma vez.

---

## 31/10/2026: Coleção KITSUNE (armadura, armas e ferramentas) e Forja Kitsune

🦊 Chegou a **coleção Kitsune**: capacete, peitoral, calças, botas, **espada, machado, lança, picareta, pá e enxada** com visual inspirado nas armaduras dos samurais e na mitologia das kitsunes: preto grafite, vermelho escuro, branco perolado e prata envelhecida, com máscara de raposa no peito.

**Zero pay-to-win.** A coleção é só visual. Cada peça Kitsune tem **a mesma proteção, o mesmo dano, a mesma durabilidade, os mesmos encantamentos e as mesmas propriedades** da sua peça de Netherite. Nenhum efeito, nenhuma vantagem de combate. A Netherite continua sendo a referência de desempenho.

🔨 **Forja Kitsune:** não se fabrica do zero. Com uma peça de **Netherite** no inventário, clique na **Forja Kitsune** (um bloco, a equipe coloca onde quiser), escolha a peça, confira a tela de "de/para" e confirme: a Netherite é trocada pela Kitsune correspondente, **sem custo em Caudas**, mantendo **encantamentos, durabilidade, nome e descrição**. A troca é segura (não duplica, não perde item, não roda duas vezes) e **não tem volta**.

🛡️ **Armadura sem inchaço:** a Kitsune usa geometria própria e enxuta (a armadura padrão do jogo é mais grossa), com placas em relevo bem finas, acompanhando Steve, Alex e skins personalizadas.

_Capturas comparativas Netherite × Kitsune (armadura, armas e ferramentas) serão anexadas na publicação, tiradas dentro do jogo._

**Limitações conhecidas:** o jogo não deixa itens customizados copiarem a resistência a repulsão e a tenacidade da armadura de Netherite; isso está documentado em `docs/KITSUNE_EQUIVALENCIA.md`, junto com o roteiro de conferência dentro do jogo.

💰 **Daily maior para quem tem recompensa na cabeça:** quem está **Procurado** ganha um bônus na diária: **+10%, +20% ou +30% do prêmio do dia** nas faixas 1, 2 e 3 (500, 2.000 e 10.000 Caudas de recompensa). É pequeno de propósito: no máximo +18 Caudas por dia.

🔙 **Voltar agora custa Caudas:** usar o **Voltar** (onde você morreu ou de onde teleportou) custa **1.000 Caudas**, cobradas só quando o teleporte acontece. Se faltar saldo, nada é cobrado. A equipe não paga. O valor pode ser ajustado no painel da staff.

📜 **Regra nova:** quem for **banido com provas** por quebrar as regras **perde o Kitsune, sem direito a revogação nem devolução**. A regra está nas Regras do jogo e do Discord e no aviso antes de comprar o Kitsune.

---

## 30/10/2026: Muito mais estilos de cor para os Kitsunes

🎨 O selo Kitsune ganhou **34 estilos de cor normais** e **16 animados** para o nome, o chat e a tag do clã (os animados são só para o nome). Chegaram Noite estrelada, Eclipse, Girassol, Melancia, Lavanda, Pêssego, Névoa e mais, e os animados Poção mágica, Fogos de artifício, Batida de coração, Nevasca, Estrela cadente, Borboleta e outros.

• No menu de cor, **normais** e **animados** ficam separados, cada um em famílias (Céu e noite, Fogo e terra, Água e gelo, Flores e natureza, Doces e pastéis, Magia e energia) para achar rápido.
• **Neon tropical** (antiga Aurora), **Outono**, **Gelo** e **Gosma tóxica** mudaram um pouco de cor para não ficarem parecidos com outros.

🎮 E o servidor agora comporta **10 jogadores** ao mesmo tempo!

---

## 30/10/2026: LOJA DECORATIVA e Cantinho Kitsune novo

🏮 Chegou a **LOJA DECORATIVA** para os Kitsunes! No **Cantinho Kitsune** (botão **Kitsune** no canto do menu, ou `/cantinho`) tem **34 blocos de enfeite** feitos pela Vulpus: torii, lanternas de papel e de pedra, bonsai de sakura, estátua da kitsune, jardim zen, mesa de chá, tatames, tapetes e mais. Cada bloco aparece com a imagem, o nome e o valor embaixo.

• A loja **só vende** (não compra de volta) e os blocos não dão nenhuma vantagem no jogo.
• Dá para **sentar** no banco de jardim, nas almofadas, nos tatames e nos tapetes: clique com a mão e **agache** para levantar.
• O bloco só pode ficar com **Kitsune**: se passar para outra pessoa, ele some do inventário dela com o aviso "Apenas Kitsunes podem ter esse item". Também não dá para vender no leilão.
• O Cantinho Kitsune agora é um **hub**, igual ao menu inicial: nome e cor, looks, tema do painel, chat e chegada, pets, **LOJA DECORATIVA**, atalho do clã (o original continua no menu do clã), próxima Era e vantagens.

🔔 E mais: no Discord tem o canal de **pings**. **Cada ping ligado soma Caudas e XP** na sua diária do Minecraft e no `/daily` do Discord, e os pings acumulam! Precisa da conta ligada (`/minecraft vincular`).

Para a equipe testar antes de liberar: `/vulpus:decordar` (dá os blocos) e `/vulpus:decorvitrine` (monta uma vitrine com todos; `limpar` remove). Também foi corrigido o **log do modo Staff** no Discord, que não estava chegando.

---

## 30/10/2026: Mão esquerda estilo Java (em testes)

🦊 Agora dá para ter uma **mão esquerda** como no Java, para colocar luz sem trocar de ferramenta:

• Segure uma **tocha, lanterna ou bloco de iluminação** (pedra luminosa, lanterna do mar, luz de cogumelo, rã luminosa) e digite **/esq**: a pilha vai para a mão esquerda.
• Com a **mão vazia, picareta ou espada**, clique num bloco: um item da esquerda é colocado. Em caixas, portas e botões, **agache** para colocar em vez de abrir.
• **/esq** com a mão vazia traz a pilha de volta; segurando outro item, ele troca com o que está na esquerda.
• O item **aparece na sua mão esquerda**, e tochas, lanternas e blocos de iluminação, na mão direita ou na esquerda, **iluminam em volta de você** (a luz sai quando você larga o item, anda ou sai do jogo, e nunca troca um bloco).
• Não funciona em terreno protegido, no lobby nem nos minijogos.

Para ligar: **Menu > Ajustes > Mão esquerda e luz na mão** ou `/vulpus:maoesq` (o `/esq` já liga sozinho). Vem **desligada** por padrão, por ser um teste, e por enquanto só aceita itens de iluminação.

---

## 29/10/2026: Entrada nova em obras (para a equipe)

🦊 A equipe começou a construir um lugar só para quem chega pela **primeira vez** na VULPUS: uma dimensão própria, com neblina, onde o novo jogador conhece a Kiza antes de seguir para o lobby.

• Por enquanto **só o dono** entra, para construir. Ninguém mais vê nem acessa esse lugar.
• Quando a cena estiver pronta e liberada, a gente avisa aqui.

---

## 29/10/2026: Chegada de quem é novo

🦊 Quem entra pela **primeira vez** na VULPUS agora tem uma recepção de verdade:

• **Cena de chegada:** a tela clareia em laranja, chamas e faíscas giram em volta e a raposa faz sua festa.
• **Aviso no chat:** o servidor todo vê "Fulano chegou pela primeira vez na toca!". Os **3 primeiros** que derem as boas-vindas no chat ganham **5 Caudas** (até 3 cumprimentos por dia cada, e só vale para quem joga há mais de 1 dia).
• **Kit de começo:** pão, tochas e ferramentas de pedra, uma vez só.

💬 No Discord: a mensagem de boas-vindas ganhou os **primeiros passos** (regras, vincular a conta, missões), quem chega fica com o cargo **Novato** por alguns dias, e quando alguém vincula a conta pela primeira vez a Kiza avisa e a galera reage com 🦊.

---

## 28/10/2026: Loja nova: categorias, ícones e preços justos

🛒 A **Loja** foi reorganizada e ganhou ícone próprio em cada item.

• **Categorias novas:** Minérios (antes ficavam em "Outros"), Plantações e Drops de monstros, além das que já existiam.
• **Estoque limitado:** cada item mostra `×12/64`. Quando a Loja enche de um item, ela para de comprar dele até alguém comprar. Os valiosos têm limite menor (diamante 150) e os comuns, bem maior (ex.: carvão 640).
• **Itens infinitos:** pedra, terra, areia, madeira, vidro, lã, flechas e afins a Loja só **vende** (sempre tem) e não compra, porque dá para farmar sem fim.
• **Preços revistos:** comprar e revender sempre dá prejuízo, e fabricar algo não rende mais que vender os ingredientes. Minérios, drops e comida pagam bem menos que antes.
• **Limite diário:** cada pessoa pode ganhar até **300 Caudas por dia** vendendo para a Loja (a staff muda o valor em Configurações). O que passar disso fica com você.
• Vendendo mais do que cabe, a Loja aceita só até o limite e avisa quanto sobra. O `/ultravender` segue as mesmas regras.

---

## 28/10/2026: Limpeza avisa mais cedo

🧹 A limpeza automática agora avisa com **60 segundos** de antecedência e de novo aos **30 segundos**. O aviso de 10 s e a contagem final continuam como antes.

---

## 28/10/2026: Efeitos especiais e chat mais limpo

✨ Novo em **Ajustes**: **Efeitos especiais**. Desligando, as partículas somem **só da sua tela** e os seus pets deixam de aparecer, para aliviar o lag. Quem não desligou continua vendo tudo normalmente.

• Vale para as partículas do servidor (teleportes, Ecos, minigames, flores e outras).
• Quem está no **modo Staff** também não vê efeitos nem pets.
• Os sons continuam no ajuste **Sons**.

💬 O chat ficou mais enxuto: o **nível** saiu da linha e a recompensa da Caçada ganhou uma caveira antes do valor, tipo `[💀1,5k]`. No Discord, as mensagens do jogo aparecem como `[CLÃ][💀1,5k] Nick`.

---

## 28/10/2026: Denúncias dentro do jogo

🚨 Agora você pode denunciar sem sair do Minecraft! Use **/vulpus:denunciar** (ou Menu → Servidor → **Denunciar**):

• Escolha o jogador (entre quem está online), o motivo e conte o que aconteceu, com o máximo de detalhes.
• Confirme e pronto: você recebe o número da denúncia e a equipe é avisada.
• Depois que a equipe analisar, você recebe um aviso de que ela foi **analisada**. Os detalhes da investigação ficam privados.

⚖️ Denúncia **não é punição**: é um aviso para a equipe investigar com provas. Denúncia falsa ou em excesso é infração, e por isso tem limite de frequência.

🛡️ A equipe também ganhou novos registros e alertas para investigar trapaças (como X-ray e dupe). Nenhum alerta pune sozinho: toda decisão é da equipe, com provas e justificativa registradas.

---

## 28/10/2026: Caçada: Procurado e regras mais firmes

🏹 Cabeça a prêmio alta agora dá fama! Quem passa de certos valores vira **Procurado**:

• **3 faixas** (500, 2.000 e 10.000 Caudas), cada uma com um efeito leve de partículas sobre a cabeça e uma **conquista** (Procurado, Muito Procurado e Cabeça Lendária).
• Quanto mais alta a faixa, um **bônus pequeno de XP e Caudas** pelo tempo ativo (5% por faixa). É uma porcentagem do que você já ganha jogando.

🔒 A Caçada também ficou mais justa:

• **Sair do clã, matar e voltar não vale**: quem saiu de um clã há pouco ainda conta como dele (72 h), contra o clã e os aliados.
• Quem fere e a vítima morre de fogo, queda ou lava até **30 s** depois leva o crédito (antes eram 10 s).
• Cada pessoa pode caçar no máximo **5 cabeças por dia**.

---

## 28/10/2026: Time ANÚBIS: líderes, selos e modo Staff

🐺 O **Time ANÚBIS** chegou! A equipe agora tem líderes e selos novos:

• **Header Staff** e **Header Helper**: os líderes da Staff e dos Helpers, com selo e nome próprios no chat, no placar e acima da cabeça.
• Os cargos do **Discord** agora valem no jogo sozinhos. É só ligar a conta com `/minecraft vincular`.

🛡️ A equipe passa a acompanhar o servidor em **modo espectador**, **sem ver coordenadas**, e cada acompanhamento fica **registrado**. Ninguém da equipe está acima das regras.

---

## 28/10/2026: Menu novo, mais fácil de achar tudo

🧭 O menu foi reorganizado! Em vez de uma pilha de botões, agora tem **grupos**, cada um com o seu ícone:

• **Spawn**: vai direto para o spawn.
• **Teleportes**: Spawn, Casas, TPA e Retornar (a lápide leva ao lugar da sua última morte).
• **Perfil**: seus números e agora também as **Caudas**.
• **Mercado**: a nova Loja e o Leilão.
• **Atividades**: **Caçada** (agora a 2 cliques!), Minigames e Meus pets.
• **Clã**, **Servidor** (Era da semana, Regras e resgatar código) e **Ajustes**.
• **Dúvidas** e **Retornar**.

A Miscelânea saiu, e o que tinha nela foi para o lugar certo. O código que você ganha ao dar feedback agora é resgatado em **Menu → Servidor**.

---

## 28/10/2026: Loja de preço fixo, /vender e /ultravender

🛒 Chegou a **Loja**, em Menu → Mercado! São mais de 50 itens do dia a dia (blocos, minérios, ferramentas, armas, armaduras, comida e poções), todos com preço fixo de compra e de venda. O estoque é de todo mundo: o que um jogador vende passa a estar disponível para os outros comprarem.

• **Comprar**: escolha a categoria, o item e a quantidade. Você confirma antes de pagar.
• **Vender**: segure o item e venda. Se ele estiver **encantado**, o jogo avisa que você recebe só o preço base e pede mais uma confirmação, para ninguém perder um item bom sem querer.
• O **Leilão** continua para o que é especial: kits e equipamentos encantados.

⚡ Atalhos novos:
• **/vender** vende o item da sua mão para a Loja (com preço, como **/vender 500**, continua anunciando no Leilão).
• **/ultravender** vende o inventário todo de uma vez, com uma confirmação só. Itens encantados e itens com nome **ficam com você**.

---

## 28/10/2026: Recompensas sem prazo e valor no chat

💀 As recompensas da Caçada **não vencem mais**! A recompensa fica na cabeça até alguém caçar (ou a staff tirar), sem devolução automática depois de uns dias.

E tem mais: quem está com a cabeça a prêmio agora aparece no chat com o valor em vermelho ao lado do nível, assim: **[14k] Nome » mensagem**. Todo mundo vê quem é o alvo da vez. 😈

---

## 28/10/2026: Dúvidas, Nether e End, e a masmorra

❓ Novo botão **Dúvidas** no menu: 50 perguntas e respostas em 10 categorias, com as mais comuns no topo (onde começar, como pegar XP, pet, Caudas e muito mais).

🌑 O Nether e o End ganharam novidades sombrias. Vá com cuidado e preste atenção ao que anda por lá.

🛠️ **Corrigido**: dava para quebrar os blocos do chão de um dos andares da masmorra, porque ele ficava fora da proteção do lobby. Agora quebrar e colocar blocos é bloqueado em todos os andares.

---

## 25/10/2026: Ruas mais bonitas a caminho

🛣️ A staff ganhou uma ferramenta nova para decorar as ruas da vila! Ela copia o estilo das ruas que já foram decoradas à mão (arbustos, grama alta, flores, lanternas e barris nas bordas) e aplica nas ruas que ainda estão peladas, sem mexer no terreno nem nas construções. Daqui para frente você vai ver as ruas ganhando vida aos poucos. E, no futuro, cada Era vai poder ter o seu próprio visual de rua. 🍂

---

## 25/10/2026: Chat local e chat do time

💬 Agora você escolhe com quem fala no chat! Use /chat (ou o botão Chat em Ajustes) e escolha:

• **Global**: todo mundo lê, como sempre (é o padrão).
• **Local**: só quem está perto de você lê (até 30 blocos, na mesma dimensão). Bom para conversar sem o servidor inteiro ouvir.
• **Time**: só o seu clã lê.

⚡ Atalhos: escreva **#mensagem** para falar só com o seu time (em qualquer modo) e **!mensagem** para falar com todos uma vez, quando estiver no modo local ou time. Se ninguém por perto ouvir, o jogo avisa.

Mensagens locais e do time não vão para o chat do Discord. A staff consegue ler o chat local de todo mundo, para manter o servidor seguro.

---

## 25/10/2026: Durabilidade no HUD, do seu jeito

🛠️ O placar agora mostra a durabilidade dos seus itens (ex.: Picareta 82%, em verde, amarelo ou vermelho conforme o desgaste), e você decide o que aparece!

• Em **Ajustes → Durabilidade no HUD**, marque quais itens ganham uma linha: **mão, escudo, capacete, peitoral, calça e botas**. Pode marcar tudo, ou só o que importa para você.
• Três modos: **Placar e aviso**, **Só aviso** ou **Desligado**.
• Quando algo está quase quebrando, sai um aviso curto no chat (com um som baixinho), só uma vez por item.
• No criativo e no espectador nada aparece.

---

## 25/10/2026: Bandeiras certas, casas mais seguras e mais

✨ Um monte de ajustes chegou:

• **Bandeiras dos clãs**: a textura estava embaralhada, com faixas e figuras cortadas no meio. Agora aparece certinha, por todos os lados.
• **Casas e bases**: mover ou apagar uma casa (pessoal ou do time) agora pede confirmação, para ninguém perder nada num clique sem querer.
• **Apelido no Discord**: seu apelido pode acompanhar o do jogo no formato [CLÃ] Apelido (dá para desligar, e o original volta).
• **Códigos**: o código que você ganha ao dar feedback é resgatado em Menu → Miscelânea.
• **RTP e portais**: mais um ajuste para você chegar com o terreno já carregado.

---

## 22/10/2026: RTP mais seguro

🦊 O RTP agora carrega os chunks do destino antes de te teleportar — chega de morrer caindo no vazio porque o chão não existia ainda!

- O terreno é preparado uns **3 segundos antes** de você chegar, então tudo já está carregado quando a queda começa.
- Se por algum motivo não der (limite de áreas ativas), funciona como antes — com a proteção de queda lenta.

---

## 21/10/2026: O Último Outono de Hollow e limpeza automática

🎃 Chegou o evento de Halloween: O Último Outono de Hollow! De 23 a 31 de outubro, uma casa, uma mata, um abrigo e uma ponte guardam uma história que alguém tentou esquecer. Comece pela casa perto do spawn, leia os registros que encontrar e junte as pistas (o seu diário de investigação fica em /vulpus:hollow). A história tem um desfecho triste (sem cenas gráficas); se não quiser acompanhar, tudo bem, o resto do servidor segue normal.

• Quem terminar leva a tag Halloween 2026, o cargo exclusivo no Discord, uma conquista e o Relógio de Hollow (só enfeite).
• As duas primeiras pessoas que terminarem ganham o selo Kitsune.

🧹 Também chegou a limpeza automática: a cada 30 minutos o servidor avisa e limpa os itens soltos e os monstros do chão, para o jogo ficar mais leve. E o servidor agora reinicia sozinho às 00h e às 12h, com aviso antes.

---

## 21/10/2026: Mimos novos dos Kitsunes

🦊✨ Mimos novos para quem é Kitsune! Agora dá para guardar até 3 looks (apelido + cor do nome) e trocar com um toque, escolher um pet de vitrine só de enfeite para andar com você, pintar suas mensagens do chat com uma de 8 cores, ganhar um brilho e uma mensagem estilosa no chat quando entra e sai da toca, e vestir a bandeira do clã com 3 estilos novos (Amanhecer, Maré e Nevasca). Tem também 8 cores de nome novas, uma espiadinha na próxima Era da semana e, de vez em quando, cores novas que chegam primeiro para os Kitsunes e, depois de um tempo, ficam livres para todo mundo. Tudo só de estilo, sem nenhuma vantagem no jogo. 💜

---

## 18/10/2026: Chat de voz por proximidade

Olá, pessoal! 🎧 Agora dá para conversar com quem está perto de você, direto na call do Discord:

- **Entre na sala "🎧 Entrada"** do Discord e jogue normalmente: quem estiver a até **48 blocos** de você cai na mesma sala de voz, e quando vocês se afastam (uns **64 blocos**) cada um volta para a sua.
- Precisa estar com a **conta ligada** (`/minecraft vincular`). Não quer ser movido? Use `/proximidade pausar`.
- **Lugares especiais têm chamada própria**: todos os minigames ficam juntos numa sala, o Intervalo em outra, a dimensão secreta em outra, e assim por diante (sem olhar a distância). Nether e End funcionam por proximidade, igual ao mundo normal.
- Não muda o volume de cada pessoa (o Discord não permite): é por **grupos de sala**.

---

## 18/10/2026: Conta única, Kitsune por PIX, mais privacidade e as Eras a caminho

Olá, pessoal! 🦊 Foi uma semana grande na toca. Aqui vai o que mudou:

### 🔗 Discord e Minecraft viraram um só
- **Ligue sua conta** com `/minecraft vincular` (o código aparece na tela quando você entra, ou pelo botão no canal de login).
- **Caudas e XP são os mesmos** no jogo e no Discord: o que você ganha num lado aparece no outro.
- O **chat do jogo aparece no Discord**, e o que se escreve lá vai para o jogo. Entradas, saídas, mortes e sequências de abates também.
- O canal de **ip-e-porta** mostra quem está jogando agora, e o contador de online se atualiza sozinho.
- Reiniciar o servidor **não duplica nem perde** Caudas e XP.

### 🦊 Kitsune por PIX (e o boost não vale mais)
- O selo **Kitsune** agora se compra pelo Discord com `/kitsune`: **R$ 15 por mês**, pelo tempo que você quiser (1, 3, 6 ou 12 meses). O selo chega no jogo na hora.
- **Boost não dá mais Kitsune.**
- Quer só ajudar a pagar a hospedagem? Tem `/doar`, **metas** com barra de progresso e um mural de apoiadores. Doação não dá vantagem no jogo.

### 🕶️ Mais privacidade
- **Bases e bandeiras dos clãs ficam escondidas.** Só aparecem para o próprio clã e, quando uma guerra começa, para quem está nela.
- **Mapas e coordenadas desligados** para ninguém achar outro jogador sem ele saber. (A staff continua com os mapas.)

### 🪂 Ajustes
- O **RTP** não deixa mais você morrer de queda: o pouso só vale com chão firme de verdade.
- Várias correções no Intervalo, nos minigames e no mistério da Vulpus.

### 🌗 A caminho: as Eras
Vem aí uma **temporada de 20 semanas**, com uma Era por semana. Cada Era muda a neblina, as partículas e os sons, traz **vantagens e custos** próprios (de dia, de noite, no subsolo, perto das folhas...) e um **acontecimento diário** em horário fixo (duas vezes por dia). Você acompanha tudo em **Menu → Misc → Era da semana**. Começa quando o dono apertar o botão. 👀

Obrigada por jogar com a gente! 🧡
