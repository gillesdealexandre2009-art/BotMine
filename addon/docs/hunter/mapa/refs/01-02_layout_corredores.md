# Hunter / VULPUS - Refs 01 Layout e fluxo + 02 Corredores

Aviso de leitura (honestidade): as 20 pranchas (1200x800) usam o MESMO cenário-base: sala em perspectiva de 1 ponto de fuga, paredes cinza-azuladas ou marrom-acinzentadas, piso escuro com 3 a 4 linhas finas (juntas/faixas), barras de luz horizontais no teto com "raios" de linhas, 2 a 4 elementos na parede de fundo (porta escura com batente e maçaneta, janela de 4 vidros azul-petróleo) e um kit de props com sombra no chão. NENHUMA prancha mostra planta baixa, anel, U, L, pilares, tubulações, passarela ou desnível de fato: os títulos descrevem o conceito, a imagem não. Os layouts abaixo são portanto INTERPRETAÇÃO do título + o que realmente aparece; o que é inferido vem marcado como "(título)".

Kit de props recorrente (aparece em quase todas): caixote de madeira marrom com cinta diagonal; arquivo/gaveteiro cinza de 3 gavetas; painel de controle cinza com tela + 3 botões (branco/vermelho/ciano); estante metálica com caixas cinza-esverdeadas (2x3); mesa de madeira baixa com monitor/quadro na ponta; cápsula/tanque arredondado azul-petróleo com aro colorido; caixa de equipamento baixa com faixa ciano; cavalete de barreira listrado diagonal; tábua/barra marrom com anel (cano/alavanca no chão).
A cor de destaque muda por prancha (luzes, maçanetas, listras): laranja, ciano, vermelho-tijolo, cinza-claro, dourado.

## 1. Categoria 01 - Layout e fluxo

### (a) Tabela

| Ref | Elemento identificado | Aplicação no Hunter (Minecraft) |
|---|---|---|
| 001 Planta aberta com eixo central | Sala larga, fundo com 1 janela, 2 portas (laranja); props espalhados dos dois lados deixando faixa livre no centro; 3 barras de luz laranja. Caixote+arquivo+painel à esquerda, mesa+barreira+estante à direita | Galpão 18-24 de largura com eixo central livre de 5 blocos e props laterais (caixote = barrel/crafting, arquivo = grindstone/iron_bars) como cobertura baixa de 1 bloco |
| 002 Planta em U com retorno | Fundo com janela grande + 2 portas (ciano); props concentrados no meio (painel, barreira, estante, mesa) formando "ilha" central; luz ciano | (título) Dois corredores paralelos ligados por um retorno; a ilha de props vira núcleo central que obriga contornar; usar como sala-pivô do U |
| 003 Planta em L com setor cego | Quatro portas em fila no fundo (vermelho-tijolo), props agrupados à esquerda (caixote, estante, cápsula, caixa) e à direita (painel, mesa); piso mais quente | (título) Canto do L sem visão: 4 portas em fileira = decisão de rota. Cuidado: setor cego pode virar camping; dar 2 saídas |
| 004 Corredor principal com ramificações | Fundo com 2 janelas altas e gaveteiro central; painel na esquerda; barreira e caixa no chão; luz cinza fria, sem portas | Corredor-tronco de 4 de largura com janelas (vidro cinza/ciano) de ramais laterais; props deslocados para as paredes |
| 005 Corredores paralelos conectados | 3 janelas + 1 porta no fundo (dourado), cápsula à direita, tábua/anel à esquerda, caixa e barreira no centro; palete marrom-dourada | Dois corredores lado a lado separados por parede com janelas internas (vidro) e passagens de 2x2 a cada ~10 blocos; permite ver o caçador sem ser alcançado |
| 006 Anel de circulação | 2 portas + janela central; mesa com quadro à esquerda em primeiro plano, estantes e cápsula; laranja | (título) Anel ao redor de bloco central: portas = entradas do anel, janela central = vista cruzada do miolo; props em volta empurram o jogador pelo perímetro |
| 007 Interseção em quatro direções | Caixote alto no meio-esquerda, estante e cápsula no centro, barreira à direita; 2 janelas + 1 porta no fundo; ciano | Cruzamento 5x5 com um bloco de cobertura (caixote 2x2x2) fora do centro para quebrar a linha reta; luz ciano marca o nó |
| 008 Rota alternativa por sala lateral | Janela alta grande + janela menor, painel+arquivo+barreira à esquerda, mesa, estante e cápsula à direita; vermelho-tijolo; sem portas visíveis | (título) Sala lateral que religa dois trechos do corredor: tem props de abrigo e 2 aberturas; mais lenta, porém segura/atalho arriscado |
| 009 Área central com rotas radiais | 3 janelas em arco no fundo; estantes, arquivo e painel agrupados ao centro-direita bloqueando parte do eixo; caixote e mesa nas bordas; cinza | Praça central circular/octogonal 14-16 de diâmetro com "totem" de estantes no meio e 3-4 saídas radiais; gera pega-pega ao redor da ilha |
| 010 Sequência de salas modulares | 2 portas no fundo (dourado), painel baixo à frente, caixote e 2 estantes nas laterais; iluminação quente | Módulo repetível 8x10x4 com 2 portas por sala encadeando; variar só o arranjo dos props para parecer único |

### (b) Padrões comuns
- Sempre há faixa livre central e massa de props nas bordas: vira regra "centro andável, laterais com cobertura baixa".
- Fundo com 2-4 aberturas (portas/janelas) escalonadas em altura: decisão de rota + leitura de profundidade (portas altas mais afastadas).
- Props em grupos de 2-3 com sombra: criar "clusters" fixos (caixote+estante+painel) reutilizáveis como prefab.
- Cor de destaque única por setor (laranja/ciano/vermelho/dourado) para o jogador se localizar.
- Luzes em barras alinhadas ao eixo, indicando direção do fluxo.

### (c) Paleta e materiais (Bedrock, cada superfície com 3+ blocos)
- Parede cinza-azulada: stone_bricks, cracked_stone_bricks, polished_andesite, light_gray_concrete (mistura 60/25/10/5).
- Parede quente (003, 005, 008, 010): brown/terracotta, gray_terracotta, packed_mud, mud_bricks.
- Piso escuro: deepslate_tiles, polished_deepslate, blackstone, gray_concrete (listras de junta com polished_blackstone).
- Vigas/batentes: dark_oak_planks, spruce_planks, stripped_dark_oak_log.
- Janelas: gray_stained_glass_pane, cyan_stained_glass_pane, tinted_glass; portas: iron_door, dark_oak_door, spruce_door.
- Props: barrel, grindstone, iron_bars, composter, cauldron, smooth_stone_slab, chest, lectern.

### (d) Iluminação
- Barras de luz = linhas de end_rod/sea_lantern escondidas sob laje, ou lâmpada redstone_lamp acesa em fileira a cada 4-5 blocos.
- Cores por setor: laranja = shroomlight/glowstone; ciano = sea_lantern/prismarine; vermelho = redstone_lamp com vidro vermelho; dourado = amber/lantern.
- Fundo mais escuro que o primeiro plano: reduz leitura longa e dá clima.

### (e) Deterioração e ambientação
- Quase nada de rachadura visível nas pranchas; o desgaste vem dos props (caixote torto, barreira de obra, mesa tombada). Adicionar: cracked_stone_bricks, mossy_stone_bricks esparsos, cobweb, poças (water 1 camada com tinted_glass), portas entreabertas.

### (f) Medidas sugeridas em blocos
- Corredor-tronco 4-5 largura x 4 altura; sala/galpão 14x18x6; praça radial 16 diâmetro x 6; nó em cruz 5x5x4; portas 1x2 (ou 2x3 em portões); janela 2x2 a 2 do chão; módulo repetível 8x10x4.

### (g) Riscos/cuidados de jogabilidade
- Eixo central totalmente livre = linha de tiro longa: quebrar a cada ~12 blocos com cobertura ou curva.
- Setor cego do L e sala lateral precisam de duas saídas (evitar beco sem saída fatal).
- Anel e praça radial devem ter no mínimo 3 atalhos para não virar loop infinito sem pressão.
- Props de 1 bloco permitem pulo; props de 2 bloqueiam: marque o que é parkour e o que é parede.
- Janelas internas melhoram leitura, mas vidro precisa ser quebrável/ou não: decidir e sinalizar.

## 2. Categoria 02 - Corredores

### (a) Tabela

| Ref | Elemento identificado | Aplicação no Hunter (Minecraft) |
|---|---|---|
| 011 Corredor industrial estreito | 3 portas alinhadas no fundo + janela alta à direita; painel+cápsula à esquerda, arquivo no centro, mesa+caixa+estante à direita; barreira na frente; ciano | Corredor 3 de largura com portas de 3 em 3 blocos; props encostados criam gargalo de 2 livres: tensão alta |
| 012 Corredor largo de perseguição | 3 portas (vermelho-tijolo) + janela; piso marrom, props pequenos e baixos (arquivo, painel, mesa, caixa) espalhados e tábua à direita | Corredor 5 de largura, props baixos de 1 bloco alternados para forçar zigue-zague; luz vermelha dá urgência |
| 013 Corredor com pilares | 1 janela + 1 porta; painel à esquerda, arquivo, estante, cápsula, caixa, caixote à direita; cinza; (pilares: não aparecem, só no título) | Pilares 1x1 de stone_bricks/polished_andesite a cada 5 blocos, alternando lados; fazem cobertura e quebram linha de visão |
| 014 Corredor com tubulações aparentes | Janela dupla + porta; caixote grande no centro, barreira, caixa, estante+cápsula à direita; dourado; (tubos: só no título; a tábua com anel sugere cano) | Tubulações no teto/parede: iron_bars, chains, copper/exposed_copper, stripped_spruce_log horizontal a y=3-4; cano que desce em 1 ponto |
| 015 Corredor com portas repetidas | 2 portas + janela no fundo; cápsula, estante com caixas, caixote vertical, mesa+monitor, tábua com anel; laranja | Fileira de portas idênticas a 4 blocos; só algumas abrem (iscas): numerar com sign/painel e variar o interior |
| 016 Corredor com passarela superior | 2 janelas + porta + janela direita; estante, caixote, cápsula, barreira; ciano; (passarela: só no título) | Passarela y+4 com grade (iron_bars) e escada/rampa; corredor de baixo de 4 de pé-direito livre; passarela 2 de largura |
| 017 Corredor com iluminação de emergência | 2 portas + 2 janelas; caixote e 2 estantes grandes, barreira, cápsula pequena; ambiente marrom escuro com luz vermelho-tijolo | Só luzes vermelhas espaçadas (8 blocos), trechos entre elas quase escuros; estantes como esconderijo |
| 018 Corredor com desnível | 2 portas + janela; cápsula azul grande em destaque no centro, estante alta, caixote, mesa+monitor, caixa com botões; cinza; (desnível: só no título) | Degrau de 1 bloco ou rampa de laje/escada com 3-4 de comprimento; elemento grande no centro (tanque 2x3) obriga contornar |
| 019 Corredor com nichos laterais | 3 janelas + porta; mesa+monitor e estante à esquerda; painel e arquivo à direita; caixote e estante à frente; dourado | Nichos de 2x1x3 recuados nas paredes (cada 6 blocos) com mesa/painel dentro: esconderijo curto e contornos de emboscada |
| 020 Corredor em perspectiva longa | 2 janelas no fundo, fundo muito afunilado; arquivo, estante, caixa no meio; painel+cápsula+barreira+caixote amontoados à direita; laranja | Reta de 25-30 blocos com cluster de props no último terço fechando a visão; cuidado com linha de visão longa |

### (b) Padrões comuns
- Props de 1 a 2 blocos de altura espalhados com sombra: criam obstáculos "justos" (pulável ou contornável).
- Aberturas no fundo em quantidade 2 a 4, escalonadas: sinalizam trechos seguintes.
- Piso com linhas de junta paralelas ao eixo: guia de direção e bom detalhe de textura em blocos.
- Luzes em barras com raios convergindo ao ponto de fuga: uma luz a cada 4-5 blocos, alinhada.
- Props se agrupam em um lado por trecho: alternar lado a cada módulo para forçar troca.

### (c) Paleta e materiais
- Paredes: stone_bricks, cracked_stone_bricks, polished_andesite, smooth_stone; versão quente: terracotta, brown_terracotta, mud_bricks.
- Piso: deepslate_tiles, polished_blackstone, gray_concrete, cobbled_deepslate; juntas: black_concrete.
- Teto: deepslate_bricks, dark_oak_planks, stripped_dark_oak_log, iron_bars (grade).
- Tubos: copper_block exposto/oxidizado, iron_bars, chain, stripped_spruce_log, cauldron como válvula.
- Portas: iron_door, dark_oak_door, crimson_door; janelas: gray/cyan_stained_glass_pane.
- Metal de passarela: iron_bars + smooth_stone_slab + chiseled_stone (piso grade: iron_trapdoor).

### (d) Iluminação
- Padrão: 1 fonte por 4-5 blocos, em teto ou parede a y=3. Luz fria para áreas neutras (cinza/ciano), quente para áreas de risco (laranja/dourado), vermelha para emergência.
- Emergência (017): apenas 1 fonte vermelha cada 8 blocos; nível de luz 4-7 entre elas.
- Esconder fonte: sea_lantern/shroomlight atrás de trapdoor ou sob slab invertido (aspecto de calha de luz).

### (e) Deterioração e ambientação
- Barreira de obra listrada (yellow/black concrete) como bloqueio parcial; caixotes tombados; mesa invertida; portas faltando.
- Trechos com cracked_stone_bricks, cobweb, vines, pocinhas, cabos pendentes (chain/lightning_rod), luz piscando (redstone_lamp com observer/clock).
- Janelas internas parcialmente quebradas (vidro faltando).

### (f) Medidas sugeridas em blocos
- Estreito: 3 largura x 4 altura, gargalos de 2. Padrão: 4x4. Perseguição: 5x4 a 5x5.
- Pilares 1x1 a cada 5 (altura total); portas 1x2 a cada 4; janelas 2x2 a y=2.
- Passarela: y=+4, largura 2, grade 1 de altura; teto livre 4 acima; escada ou rampa de 3 a 4 de comprimento.
- Desnível: 1 bloco (pulo) ou rampa em lajes de 4-6 de comprimento. Nicho: 2 de largura x 1 de profundidade x 3 de altura.
- Reta máxima: 20-25 blocos sem curva/cobertura.

### (g) Riscos/cuidados de jogabilidade
- Corredor estreito (3) com props encostados deixa o jogador preso: sempre 2 livres no mínimo.
- Perspectiva longa favorece o caçador com visão: quebrar com pilar, cluster de props, ou curva suave.
- Portas repetidas confundem: sinalizar cor/número e deixar poucas iscas.
- Escuridão de emergência não pode ficar abaixo de nível 4 em trechos longos (mob spawn e frustração); manter marcos visíveis.
- Passarela precisa de duas escadas distantes; senão o caçador cerca por baixo/cima.
- Nichos sem saída de fuga: dar largura 2 e sempre um lado aberto.

## Síntese da dupla de categorias
- As 20 pranchas repetem um mesmo cenário e kit de props; a informação útil é o kit, a proporção e a luz, não a planta.
- Regra-mestra: centro andável + laterais com cobertura baixa; fundo com 2-4 aberturas escalonadas.
- Módulos de 4x4 (corredor) e 8x10x4 (sala) repetíveis, variando só o arranjo dos props.
- Nós em cruz, anel e praça radial dão o pega-pega; ilha central (estantes/tanque) é o obstáculo base.
- Quebrar linha de visão a cada 12-20 blocos (pilar, cluster, curva, desnível).
- Cor de destaque por setor (laranja, ciano, vermelho, dourado, cinza) orienta o jogador sem placa.
- Luzes em barra a cada 4-5 blocos; vermelho reservado a emergência e zonas de risco.
- Props de 1 bloco = pulável; 2 blocos = parede: manter essa lógica consistente.
- Itens por construir só pelo título (sem imagem): pilares, tubos, passarela, desnível, nichos, planta em U/L e anel.
- Prioridade de construção: tronco 4-5 largura, praça central, 2 corredores paralelos com janelas, passarela, setor com luz de emergência.
