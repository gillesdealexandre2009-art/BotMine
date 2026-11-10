# Observadores — figuras humanoides ambientais (VULPUS)

Estado: implementado e testado **por lógica** (regras puras + simulação num mundo falso, agora também com VÁRIOS jogadores). **Nunca rodou dentro do Minecraft.** O roteiro de teste no jogo está na seção 9: sem ele, nada aqui conta como "funciona no Bedrock".

**Revisão técnica aplicada (esta versão):** a obstrução não usa mais o `faceLocation` (semântica incerta, ver seção 3); toda decisão de visibilidade vale para TODOS os jogadores em até 128 blocos, não só o alvo; qualquer saída de cena passa pela remoção "só fora da vista" (figura órfã quando alguém ainda vê); há vida máxima dura, adoção de figuras sem dono, busca de rota repartida em voltas e timer da entidade de 900 s. Detalhes nas seções 4, 6 e 9.

## 1. O que é
Raramente, para quem está explorando o Overworld, aparece ao longe uma figura de jogador (uma de 4 peles Slim), colada numa árvore, parede ou entrada de caverna, **fora do campo de visão** (de lado ou atrás). Ela observa. Se o jogador a encara por alguns segundos ou se aproxima, ela anda para trás de uma cobertura. **Só é removida do mundo quando ninguém pode vê-la.** Não causa dano, não ataca, não pega nada, não dá recompensa e não mexe em nenhum outro sistema.

Entidade nova: `vulpus:vulto`. (O `vulpus:observador` que já existia é do susto do Nether, em `nether_terror.js`, e **não foi tocado**.)

## 2. Arquivos
| Arquivo | Para quê |
|---|---|
| `vulpus_bp/scripts/core/observadores_regras.js` | Regras puras (sem Minecraft): estados, personalidades, cone de visão, olhar acumulado, nota do local, rota de fuga, governador de frequência, rotação de peles, nomes. |
| `vulpus_bp/scripts/sistemas/observadores.js` | Runtime: lê o mundo (raios, blocos, luz), cria/move/remove a entidade, painel do dono, pegadinha. |
| `vulpus_bp/entities/vulto.json` | Entidade do servidor (propriedades `vulpus:pele` e `vulpus:movimento`, timer de segurança). |
| `vulpus_rp/entity/vulto.entity.json`, `models/entity/vulto.geo.json`, `animations/vulto.animation.json`, `render_controllers/vulto.render_controllers.json` | Visual. Gerados por `tools/gerar_vulto.py`. |
| `vulpus_rp/textures/entity/observador/observador_1..4.png` | As 4 peles. |
| `tools/gerar_vulto.py` | Valida as peles (64x64, RGBA, Slim) e gera os arquivos do visual. |
| `tests/test_addon_observadores.py`, `tests/test_addon_observadores_vista.py`, `tests/test_addon_observadores_mundo.py`, `tests/observadores_harness/*` | Testes (regras puras, regras novas de vista/raio/rota e mundo falso com vários jogadores; o mundo falso aceita `FACE=mundo` para o `faceLocation` em coordenadas do mundo). |
| Alterados: `config.js`, `textos/staff.js`, `sistemas/staff.js` (config), `sistemas/dono.js` (botão), `sistemas/pegadinhas.js` + `textos/pegadinhas.js` (opção de pegadinha), `main.js` (import). | |

## 3. Auditoria técnica (com evidência)
Infraestrutura: Bedrock Dedicated Server 1.26.60.x (Bedhosting, ver `docs/spec/06_spec_incidentes.md`); addon com `min_engine_version` 1.26.50; script API estável `@minecraft/server` **2.10.0** (tipos em `node_modules/@minecraft/server/index.d.ts`). Já existiam entidades próprias no mesmo molde (Herobrine, sombra, olhos, duplo, `m_*`) com `format_version` `1.26.0` (servidor) e `1.10.0` (cliente).

| Pergunta | Resposta | Evidência / limite |
|---|---|---|
| Entidade com aparência de jogador? | **Sim, parcial.** Modelo próprio de jogador Slim (64x64, mesmos nomes de osso: `head`, `hat`, `body`, `jacket`, `rightArm`, `rightSleeve`...). | Geometria autoral em `vulto.geo.json`. Não se herda nada de um jogador real. |
| Usar as 4 skins? | **Sim.** Textura por entidade, escolhida pela propriedade `vulpus:pele` (0..3) no render controller (`Array.peles[query.property('vulpus:pele')]`). | Propriedades de entidade com `client_sync`. |
| Aparecer sem estar na lista de jogadores? | **Sim**, é uma entidade, não um `Player`. Não existe API de "jogador falso". | `world.getAllPlayers()` só devolve jogadores; nada aparece em `/list` nem na lista da pausa. |
| Animação de caminhada de jogador? | **Parcial.** Animações próprias (andar, correr, parado, agachado) no mesmo estilo (pernas/braços em oposição, ciclo fechado). | A engine pode não calcular `query.modified_move_speed` para entidade movida por `teleport`; por isso a animação é dirigida pela propriedade `vulpus:movimento` (que o script muda), não pela velocidade medida. |
| Rotação da cabeça / postura? | **Sim.** `entity.setRotation({x,y})` (existe na API). Cabeça segue o ângulo; microações de virar a cabeça. | `Entity.setRotation(rotation: Vector2)`. |
| Nome acima da cabeça? | **Sim, às vezes.** `entity.nameTag` (só em ~35% das aparições, configurável); `minecraft:nameable` com `always_show: false`. | O nome de entidade não aparece "como o de jogador" idêntico em todas as telas; **precisa de conferência visual no jogo**. Pool de nomes fictícios; nunca igual ao de quem está online ou ao de donos. |
| Direção da câmera e linha de visão? | **Sim.** `player.getViewDirection()`, `player.getHeadLocation()`, `dimension.getBlockFromRay(...)` (com `includePassableBlocks`, `maxDistance`). | `getEntitiesFromRay` também existe (não usado). **Atenção ao `faceLocation` do acerto**: o `.d.ts` 2.10 diz "relativo ao canto do bloco", outras fontes tratam como coordenada do mundo. O sistema **não usa** o `faceLocation`: lê só `hit.block.location` e calcula a geometria do raio contra a caixa do bloco (`intersecaoBloco`), e a bateria de testes roda com os DOIS modos. O botão de debug do dono mostra o valor cru para tirar a dúvida num teste. |
| Luz do ambiente? | **Sim.** `dimension.getLightLevel(loc)` e `getSkyLightLevel(loc)` (caverna = céu 0). | Verificado nos tipos. |
| Chunk carregado? | **Sim.** `dimension.isChunkLoaded(loc)` (nunca força chunk). | |
| Navegação da própria entidade (pathfinding)? | **Não por script.** A API estável não manda a entidade andar por um caminho. | Alternativa: o script move a entidade em passos curtos de 2 ticks (`teleport`) por uma rota que ELE planeja no chão (busca em largura), nunca atravessando bloco, e muda `vulpus:movimento` para a animação. |
| Bloco "sólido"? | `Block.isSolid` **não existe** na 2.10. | Cobertura = bloco que não é ar, líquido, planta/grama nem vidro/grade (listas por `typeId`). |
| Folhas | O Bedrock em gráficos Fancy deixa ver parcialmente através de folhas. | Uma ou duas folhas = "parcial" (ainda dá para ver); só **3 ou mais** seguidas bloqueiam. Esgotar as tentativas do raio nunca conta como bloqueado. |

## 4. Comportamento
Estados: **oculto** (acabou de nascer, fora do campo de visão), **observando**, **percebendo** (está sendo olhado), **sendo observado** (olhar passou do limite: decide fugir), **recuando** (anda devagar para trás), **procurando cobertura**, **agachado** (sem rota: se abaixa atrás do que há), **desaparecendo**, **aguardando** (pronto para sair do mundo).

Personalidades sorteadas ao aparecer: *parado* (fica bastante), *curto* (8 a 22 s), *imediato* (foge com 0,3x do tempo de olhar), *recuo lento* (recua de frente antes de fugir), *parcial* (colado numa cobertura, meio à mostra). Cada uma tem velocidade, vida, sensibilidade ao olhar e à aproximação próprias.

* **Aparecer:** 14 pontos sorteados de lado ou atrás (100° a 165° do olhar), 24 a 48 blocos; em volta de cada um procura o canto encostado numa cobertura; exige chão firme com 2 blocos livres (copa de árvore não conta como chão), **ser visível quando o jogador virar** (se todo lugar com cobertura fica 100% escondido, não aparece), fora do lobby/spawn, zona especial, minigame, duelo, preso, modo staff, "sumido", espectador e dimensões que não sejam o Overworld. Nunca dentro do cone de visão (80° + 15° de folga) **de nenhum jogador por perto**: se outro jogador (não só o alvo) poderia ver a figura nascer, o ponto é descartado.
* **Observar:** olha para o jogador com giro limitado (sem estalos), às vezes vira a cabeça para o lado e volta, às vezes ajusta a posição 1 a 2 blocos, às vezes fica imóvel.
* **Ser percebido:** o olhar acumula quando o jogador mira nela (ângulo configurável, padrão 9°, com linha de visão) e decai mais rápido quando ele desvia. Passou do limite (padrão 3 s x sensibilidade da personalidade): foge.
* **Fuga:** busca em largura no chão até a célula mais próxima onde **nem a cabeça, nem o tronco, nem os pés** (15 pontos do corpo) ficam visíveis, também de olhos deslocados 30 cm; nunca corre para o jogador; sobe 1 bloco; não atravessa bloco (confere a cada passo).
* **Aproximação:** a distância de reação é configurável (padrão 14 blocos, x personalidade). Parece uma tentativa de evitar contato, não perseguição.
* **Quem pode ver:** TODOS os jogadores em até 128 blocos (os 12 mais próximos), na mesma dimensão, incluindo espectadores e a equipe. Para cada um: ângulo, obstrução (raios só quando o ângulo ou a distância não bastam) e se olha direto. "Oculto de forma segura" para um jogador = cobertura real (os 15 pontos do corpo bloqueados), ou a 110 blocos ou mais, ou a mais de 60 blocos e **de costas** (ângulo > 120°) por 3 checagens seguidas com a câmera quase parada. **Só por ângulo, perto, não vale.**
* **Sumir:** **regra dura**: a remoção só acontece com a figura oculta de TODOS em duas checagens seguidas, mais uma confirmação final com o olho em 6 posições em volta da cabeça de cada um. Se não passar, adia e procura esconderijo mais fundo (a rota de fuga precisa esconder de todos).
* **Saídas "imediatas" (jogador saiu, trocou de dimensão, morreu, erro no cérebro, "Encerrar todos", varredura, sistema desligado):** passam pela MESMA regra. Se ninguém vê, some; se alguém vê, a figura vira **órfã**: continua em cena só para fugir e some quando ficar oculta. Só há remoção incondicional no **prazo duro** (vida máxima + 150 s, com todos a 90 blocos ou mais) e no timer da entidade (900 s).
* **Vida máxima:** passada a vida máxima + 30 s a saída é forçada: qualquer estado vai para *desaparecendo* e foge considerando todos os jogadores. Nenhum estado depende só de "não há rota": a busca de rota recomeça a cada poucos segundos e, sem cobertura, a figura agacha (se alguém a vê) ou se afasta andando (se ninguém a vê) até ficar longe demais para ser distinguida.
* **Figuras sem dono** (sobraram de uma queda, de um `/reload` ou foram invocadas por `/summon`): ao carregar (`entityLoad`), ao aparecer (`entitySpawn`), ao entrar um jogador e 3 s depois de ligar, são adotadas como órfãs e saem pela mesma regra.
* **Sem rota de fuga:** agacha atrás do que houver. Depois de 40 s agachada e ainda encarada (ou na saída forçada), **último recurso**: corre em linha reta para longe (contornando obstáculos) e só é removida a partir de 110 blocos (longe demais para distinguir). Isto é uma concessão, não ilusão perfeita. Em campo aberto, com o jogador de costas e perto, ela se afasta andando devagar até a regra por distância/ângulo valer.
* **Desaparição espontânea:** passou o tempo de vida, ou ninguém a viu em 100 s, ou o jogador desviou o olhar por um tempo: ela sai por cobertura (ou direto, se já estiver oculta).

## 5. Frequência (rara e imprevisível)
Governador por jogador: conta só **tempo jogado explorando** (andou pelo menos 3 blocos desde a última checagem de 10 s, num lugar elegível). Cada jogador tem um prazo sorteado entre o mínimo e o máximo (padrão **25 a 60 min** de jogo, com 10 a 25% de variação extra, re-sorteado a cada aparição). Quando o prazo vence ainda há sorteio (padrão 40%); se perder, adia de 2 a 8 min. Descanso por região (célula de 256 blocos, padrão 20 min), no máximo 1 por jogador e 3 no mundo, nunca perto de outro observador ativo (90 blocos), no máximo 1 tentativa por volta. Local ruim: tenta de novo em 1 a 4 min sem zerar a contagem. Quem acaba de entrar começa do zero. O estado do governador não é salvo (um reinício zera as contagens: fica mais raro, nunca mais frequente).

Simulação (6 h de um explorador, mundo falso): média de uma aparição a cada ~50 min, nunca coladas.

## 6. Desempenho e limpeza
* Sem observador ativo: **zero trabalho por tick**; só um intervalo de 10 s (decide se vale tentar).
* Com observadores: cérebro a cada 10 ticks (orçamento de 60 raios por volta para medir a vista, 15 por checagem completa, early-exit no primeiro ponto livre); a **busca de rota** tem orçamento próprio de 180 raios por volta **somado entre as figuras** e continua nas voltas seguintes (antes podia gastar ~900 de uma vez); a **cabeça** acompanha o jogador a cada 4 ticks (sem raios, só quando a figura está parada); o movedor roda a cada 2 ticks **só enquanto alguém anda**, aplicando posição e rotação na MESMA chamada de `teleport`. Os laços se desligam sozinhos.
* Nunca carrega chunk; só aparece em chunk carregado perto do jogador.
* Limpeza: tudo pela regra "só fora da vista" (seção 4): sair, trocar de dimensão, morrer, erro, `Encerrar todos`, varredura/adoção de órfãs. Rede de segurança: **timer de 900 s dentro da própria entidade** (`minecraft:timer` + `instant_despawn`), bem acima da vida máxima configurável (até 300 s) e do prazo duro, só para o caso de o script morrer. Observação honesta: esse timer remove sem esconder.

## 7. Regras (nada interfere)
Sem dano (`damage_sensor` nega tudo), imune a empurrão e fogo, família `inanimate` (mobs não a miram), sem recompensa, sem drop, sem evento próprio de outros sistemas. Tag `vulpus_vulto` para qualquer sistema ignorar. Não é `Player`: não entra em contagem de jogadores, scoreboard, ranking, clã, TPA nem na lista online. Respeita o ajuste "Pegadinhas" de quem desligou (a pessoa não recebe).

## 8. Configuração (Configurações → Observadores) e botões
Padrão: **sistema desligado** (o dono liga). Chaves: `observadoresLigado`, `MinMin`, `MaxMin`, `Chance`, `RegiaoMin`, `MaxGlobal`, `DistMin`, `DistMax`, `OlharSeg`, `ConeOlhar`, `Reacao` (distância de reação, configurável), `VidaMaxSeg`, `NomePct`, `Debug`.

* **Painel do dono → "Testar Observador"**: *Testar em mim (com cobertura)*, *Testar em campo aberto* (não exige cobertura), *Debug* (estado, distância, olhar acumulado, linha de visão, rota, quantos jogadores a veem e se é órfã, na barra de ação, só para você), **"Debug: faceLocation"** (dispara um raio na direção do seu olhar e imprime no chat o bloco acertado, o `faceLocation` CRU, a interpretação *relativo* ou *mundo* e a geometria calculada), *Encerrar todos* (só tira o que ninguém vê; o resto sai escondido depois), *Ligar/desligar o sistema*, com o status (ativos, estados, última aparição). O teste usa o caminho real; só ignora a raridade e o ajuste "Pegadinhas" do próprio dono. Cada uso vai para o log do dono.
* **Pegadinha do dono**: Painel do dono → Pegadinhas → escolhe a pessoa online (ou "todo mundo") → **Aparições → "Observador (figura humana ao longe que foge ao ser vista)"**. Usa o mesmo caminho real, respeita as convenções das pegadinhas (só dono, `pegadinhasLigadas`, quem desligou não recebe, cada uso no log do dono, "Parar tudo" remove), tem espera de 45 s por alvo, respeita o limite global e **não avisa o alvo de nada nem de quem foi**. Se não der (sem cobertura, estado do alvo, limite), o dono lê o motivo em português.

## 9. Roteiro de teste no jogo (o que falta provar)
Pré-requisito: addon e resource pack novos no mundo de teste; Configurações → Observadores → ligado (ou só use os botões de teste).
0. **`faceLocation` (faça PRIMEIRO, 1 minuto)**: vá até um tronco ou pedra **longe da origem do mundo** (x ou z acima de 100). Painel do dono → Testar Observador → *Debug: faceLocation* olhando para o bloco. Anote o texto do chat: `interpretação: relativo` (valores entre 0 e 1) ou `mundo` (valores próximos das coordenadas do bloco). O sistema funciona nos dois casos, mas o resultado confirma o `.d.ts` e deve ir para o relatório. Repita olhando para folhas, vidro e a quina de um tronco.
1. **Visual**: `/summon vulpus:vulto` (como operador). Confira: modelo de jogador com braços finos (Slim), pele certa, sem partes esticadas. `/event`/propriedades: o teste abaixo troca a pele.
2. **Painel do dono → Testar Observador → Testar em mim** numa floresta. Esperado: mensagem "Observador criado (...)". Ele nasce de lado/atrás; **não aparece na sua frente**. Vire a câmera devagar até ele (use Debug ligado).
3. **Observar**: parada, olhando para você, virando a cabeça de vez em quando. Anote se o nome aparece e se parece nome de jogador.
4. **Ser encarada** por 3 a 5 s: deve andar para trás de uma árvore/parede e sumir **sem você ver a remoção**. Anote qualquer "pop" à vista.
5. **Aproximar-se** (andando de frente) a menos de ~14 blocos: deve se afastar sem perseguir você.
6. **Campo aberto** (planície): *Testar em campo aberto*. Deve agachar e esperar; ao desviar o olhar, some. Depois de 40 s encarando, corre para longe.
7. **Peles**: repita 8 vezes: as 4 peles aparecem, nunca a mesma duas vezes seguidas; confira que ficou Slim.
8. **Animação**: andar/correr/agachar parecem de jogador? Se as pernas não mexerem, é a animação por propriedade (`vulpus:movimento`): avise.
9. **Limpeza**: saia do jogo e entre; troque de dimensão; use *Encerrar todos*: nenhuma figura deve sobrar.
10. **Pegadinha**: Pegadinhas → um jogador de teste → Observador. O alvo não deve receber mensagem nenhuma.
11. **Desempenho**: painel da staff → "Desempenho (TPS e lag)" com 3 figuras ativas: TPS estável.
12. **Dois jogadores (novo)**: com um amigo (ou uma segunda conta), dispare o teste em você enquanto o outro jogador fica olhando de longe (30 a 60 blocos). Esperado: a figura nunca nasce na frente do amigo e nunca some na cara dele (ela pode fugir até ficar oculta dos dois). Depois peça para ele ficar parado encarando e você de costas: ela não pode ficar presa para sempre (no máximo vida máxima + 30 s e depois corre para longe).
13. **Órfã (novo)**: com o amigo olhando a figura, saia do jogo (ou troque de dimensão). Esperado: a figura continua um pouco em cena, foge e só some quando o amigo deixar de vê-la.
14. **Sistema desligado (novo)**: com uma figura em cena e alguém olhando, desligue o sistema pelo painel: ela entra em *desaparecendo*, foge e some sem ser vista sumindo. *Encerrar todos* faz o mesmo.
15. **Cabeça e passos (novo)**: a cabeça gira suave (a cada 4 ticks) em vez de aos trancos? Os passos de `teleport` com rotação na mesma chamada deslizam ou "patinam"? Anote.
Reporte: o que viu, o que não viu, prints se puder, e o texto do Debug quando algo parecer estranho.

Ajustes comuns: figura aparece cedo demais ou tarde demais → `DistMin/DistMax`; foge rápido demais → `OlharSeg` e `ConeOlhar`; reage de muito longe → `Reacao`; muito frequente/rara → `MinMin/MaxMin/Chance/RegiaoMin`.

## 10. O que foi verificado e o que não foi
Verificado: `tsc` limpo (3 projetos); JSON de todo arquivo novo; peles (64x64 RGBA, todas Slim); testes de regras puras (incluindo geometria do raio, vista por jogador, busca de rota repartida, saída forçada); **simulação em mundo falso** (blocos em grade, raios por voxel, agendador, entidades) com 12 sementes no `faceLocation` relativo (como o d.ts) e 3 no `faceLocation` de mundo, cada uma com: floresta com 1 jogador, campo aberto, aproximação, **2 jogadores encarando (o caso que travava)**, **alvo que sai/troca de dimensão/morre com outro jogador vendo (vira órfã)**, **erro no cérebro**, **sistema desligado no meio**, **figuras sem dono**, **nascer sem ser visto por outro jogador**, **orçamento de raios com 3 figuras** e 6 h de frequência. Regra conferida em CADA remoção por um verificador independente e mais rigoroso (15 pontos do corpo, amostragem de 2 cm, fresta de 1,5 cm não conta): **0 remoções à vista de qualquer jogador**, 0 atravessando bloco, 0 figuras presas até o timer, 0 sobrando. As mesmas simulações rodadas contra o código ANTERIOR à revisão falharam como a revisão previu (remoção à vista do segundo jogador, figura presa 14000 ticks, nascer à vista de outro jogador, órfãs sem adoção, fuga que nunca achava cobertura com o `faceLocation` relativo).
**Não verificado**: tudo o que depende do Minecraft de verdade: o visual (geometria, UV, animações, propriedades no render controller), nome sobre a cabeça, a semântica real do `faceLocation` (passo 0 do roteiro; o código não depende dela), o comportamento real de `getBlockFromRay` (folhas, vidro, cantos, raio que parte de dentro de um bloco), o `teleport` em passos curtos com rotação na mesma chamada (suavidade), se `setRotation` gira só a cabeça ou o corpo todo (a animação `olhar` usa `target_y_rotation`), a visibilidade real em F5/luneta/folhas rápidas, `Block` de plantas por `typeId` e o desempenho real. O simulador também não imita: `includePassableBlocks`, líquidos, o timer da entidade, entidades em chunk descarregado nem `Block.typeId` reais.

## 11. Riscos conhecidos
* A movimentação por `teleport` pode parecer "deslizante" no cliente; se incomodar, reduzir o passo (`PASSO_MOVEDOR`) ou revisar para impulsos.
* Folhas: se o jogo mostrar folhas opacas, a fuga fica mais conservadora; se mostrar mais transparentes do que o previsto, o jogador pode ver uma figura "oculta" por 2 folhas.
* `agachado` é uma pose aproximada (osso `body` inclinado); pode precisar de ajuste de posição no jogo.
* Última linha de defesa: o timer de 900 s da entidade remove à vista se tudo falhar (só existe para vazamento; o cérebro tem prazo duro bem antes).
* A ocultação "só por ângulo" ficou mais rígida (só longe e de costas, com câmera parada): em campo aberto a figura demora mais para sair. É o preço de nunca sumir na cara de alguém.
* F5 (terceira pessoa) e luneta: a API não expõe a câmera de F5 nem o zoom; por isso o limite de 110 blocos e a confirmação com 6 posições de olho. Não dá para garantir contra esses dois casos.
* Conflito de nome: não confundir `vulpus:vulto` (Observadores) com `vulpus:observador` (susto do Nether).
