# Hunter / VULPUS - Refs 11 (Iluminação) e 12 (Portas, janelas e aberturas)

Fonte: 20 pranchas conceituais (1200x800). Todas abertas e vistas.

**Aviso de leitura (honestidade):** as 20 pranchas usam o MESMO cenário-modelo: uma sala/corredor em perspectiva de um ponto de fuga, paredes e piso cinza-azulados ou marrom-escuros, 2 a 4 barras de luz no teto (retângulos finos coloridos com raios finos até o fundo), 1 a 4 portas escuras de folha única com moldura e maçaneta redonda, 1 a 3 janelas de 4 vidros (azul-petróleo, moldura cinza) e adereços repetidos (caixa de papelão com fita, estante com caixas, arquivo de 3 gavetas, painel com 3 lâmpadas vermelha/ciano/âmbar, cápsula/tanque arredondado, barreira listrada, mesa com monitor, tubo/cano marrom). O que muda entre pranchas é a COR DE ACENTO da luz (âmbar, ciano, vermelho-ferrugem, branco-cinza), o nº/posição das barras de luz, das portas e das janelas. Assunto citado no título (porta de correr, ventilação, portinhola, antecâmara, nicho, luz falhando) NÃO aparece desenhado de forma literal; a aplicação abaixo vem do título + o que é visível. Em 102 e 103 a cor visível contradiz o título (102 "vermelhas" mostra luz ciano; 103 "fria" mostra vermelho-ferrugem e paredes marrons). Usar a COR VISÍVEL como referência de paleta e o título como intenção de uso.

---
## CATEGORIA 11 - ILUMINAÇÃO

### (a) Tabela
| Ref | Elemento identificado | Aplicação no Hunter (Minecraft) |
|---|---|---|
| 101 Luminárias fluorescentes em série | Sala cinza-esverdeada; 2 barras âmbar no teto (uma alta à esquerda, outra no centro), porta à esquerda, janela de 4 vidros ao fundo; adereços espalhados no piso (arquivo, estante, tubo, caixa, barreira listrada) | Fileira de luzes no teto a cada 4 blocos: `sea_lantern`/`glowstone` embutido 1x3 em `iron_trapdoor` aberto ou entre vigas de `stone_bricks`; nível 15 só no ponto, resto escuro. Cor quente: `glowstone`/`shroomlight` |
| 102 Luzes de emergência vermelhas | 4 barras no teto (visíveis em ciano/azul-turquesa), 3 portas + janela no fundo, arquivo à direita, piso quase escuro | Para o vermelho pedido: `redstone_lamp` aceso + vidro vermelho (`red_stained_glass`) ou `red_nether_bricks` iluminado por `light_block` 8-10 escondido; alerta de fuga. Versão fria visível: `sea_lantern` + `cyan_stained_glass` |
| 103 Iluminação fria de laboratório | Paredes marrom-escuro, 3 barras vermelho-ferrugem, porta e 2 janelas, cápsula vertical, painel com 3 lâmpadas, mesa com monitor | Sala de máquinas/lab: `light_block` 10-12 sob grelha; `copper`/`waxed_cut_copper` + `redstone_lamp`; painel com 3 botões = `redstone_lamp` vermelho/`sea_lantern` ciano/`glowstone` |
| 104 Luz âmbar industrial | Barras brancas/cinza-claras, 2 portas e janela de 4 vidros, estantes à direita, painel de 3 luzes à esquerda | Luz neutra branca para corredores de serviço: `sea_lantern` (15) a cada 5-6 blocos, `smooth_stone` + `light_gray_concrete` em volta. Contrasta com zonas quentes |
| 105 Holofote em área ampla | Paredes marrom, 2 barras douradas fortes, 4 portas alinhadas ao fundo, torre de estantes e cápsula no centro-esquerda | Galpão: holofote = pilar de 2 `glowstone` no alto (y+6) com `end_rod`/`chain` e feixe de `light_block` 12 em linha vertical; cone sobre a área do objetivo, bordas em penumbra |
| 106 Luminárias embutidas no teto | Sala cinza-esverdeada, só 2 barras âmbar no teto, 4 portas lado a lado no fundo, adereços baixos | Luz embutida: nicho 1x1x1 no teto com `glowstone` coberto por `iron_trapdoor`/`glass_pane`; espaçamento 4-5 blocos; poucas luzes mantêm corredor sombrio |
| 107 Luz indireta em nichos | Ciano, 3 barras, 2 janelas grandes no fundo, caixa, estante, barreira com listras ciano | Cove lighting: `light_block` 9-11 ou `sea_lantern` escondido atrás de `smooth_stone_slab` na junção parede/teto e rodapé; brilho sem fonte visível. Luz fria de lab/refrigeração |
| 108 Corredor com lâmpadas falhando | Tom ferrugem escuro, só 2 barras (espaço vazio entre elas), 2 janelas + porta no fundo, muita tralha (arquivo, estantes, painel, cápsula) | Alternar trechos acesos/apagados: 1 luz a cada 8 blocos com lacunas de 6-8 blocos a 0-3; piscar com `redstone_lamp` + clock/comando; quando apagada, `blackstone`/vidro escuro |
| 109 Contraste de luz e sombra | Cinza-azul escuro, 3 barras branco-acinzentadas, porta + janela, estante, caixa, cápsula à direita; piso e laterais escuros | Luz forte focal e laterais a 0-4: poças de luz de 3x3 sob cada `sea_lantern`, cantos sem luz = esconderijos/rotas de flanco |
| 110 Iluminação de objetivo | Paredes marrom, 3 barras douradas, 2 janelas, painel com 3 luzes, arquivo grande à direita, mesa com monitor | Computador/terminal do objetivo: `glowstone`+`shroomlight`+`redstone_lamp` em volta; luz dourada = "alvo". Mais brilhante que o entorno, visível de longe |

### (b) Padrões comuns
- Luz = barra fina de teto repetida (2-4), nunca muitas fontes; escuridão domina o piso.
- Cor de zona: âmbar = trabalho/objetivo, ciano = frio/lab/segurança, vermelho-ferrugem = perigo/falha, branco-cinza = serviço neutro.
- Raios convergem ao ponto de fuga: eixo longo do corredor ilumina o fundo, convida a avançar.
- Luz acompanha portas e janelas (fontes junto a aberturas): orientam o jogador.
- Painel de 3 luzes (vermelho/ciano/âmbar) e cápsula/tanque como foco de brilho local.

### (c) Paleta e materiais (grandes superfícies, mín. 3 blocos)
- Paredes cinza-azuladas: `stone_bricks` / `cracked_stone_bricks` / `deepslate_tiles` / `polished_andesite`.
- Paredes marrom-escuras: `mud_bricks` / `dark_oak_planks` / `brown_concrete` / `coarse_dirt` raro.
- Piso escuro: `polished_blackstone` / `blackstone` / `gray_concrete` / `deepslate_bricks`.
- Teto/vigas: `smooth_stone` / `stone_brick_slab` / `iron_block` / `weathered_copper`.
- Luminárias: `sea_lantern`, `glowstone`, `shroomlight`, `redstone_lamp`, `ochre_froglight`, `verdant_froglight`.
- Vidros de cor: `cyan_`/`red_`/`yellow_stained_glass(_pane)`.

### (d) Iluminação
| Cor / tipo | Bloco | Luz aprox. | Posição |
|---|---|---|---|
| Fluorescente neutra (104, 109, 101) | `sea_lantern` | 15 | teto, a cada 4-6 blocos |
| Âmbar/dourado (105, 106, 110) | `glowstone` / `shroomlight` (15) / `ochre_froglight` | 15 | teto, objetivo, cantos do galpão |
| Ciano frio (102, 107) | `sea_lantern` + `cyan_stained_glass` | 15 filtrado | atrás de grade, nichos |
| Vermelho emergência (102, 108, 103) | `redstone_lamp` + `red_stained_glass`, `red_nether_bricks`+`light_block` | 7-10 | altos nas portas, cantos |
| Indireta | `light_block` 9-11 escondido atrás de laje | 9-11 | junta parede/teto |
| Lâmpada falhando | `redstone_lamp` com clock | 0/15 | trechos de 6-8 blocos |
| Holofote | pilar de `glowstone`+`end_rod` e `light_block` 12 | 12-15 | alto, apontando objetivo |
Piso entre luzes: 0-4 para sombra; áreas de objetivo 12-15. Hunter é minigame: priorizar leitura e atmosfera, mobs desligados.

### (e) Deterioração e ambientação
- Lacunas sem luz (108), luzes cobertas de poeira: `cracked_stone_bricks`, `mossy_stone_bricks`, `cobweb` em torno da luminária.
- Adereços no chão (caixa, barreira listrada `yellow_concrete`+`black_concrete`, tubo/cano) tornam a sala usada, não só corredor.
- Cápsulas/tanques = `cyan_stained_glass` + `sea_lantern` interno + `iron_bars`.

### (f) Medidas sugeridas
Corredor 3-4 de largura, pé-direito 4-5; luminária 3x1 a cada 4-6 blocos; galpão pé-direito 6-8 com holofote em y+6; nicho de cove 1 de profundidade; trecho de lâmpada falhando 6-8 blocos; luz de objetivo cobre raio 5-6.

### (g) Riscos/cuidados de jogabilidade
- Escuridão total em cruzamentos atrapalha perseguição injusta: manter mínimo 4-6 de luz nas bifurcações.
- Fonte de luz muito brilhante atrás do caçador cega a leitura; evitar holofote de frente em corredor estreito.
- Cores devem ser consistentes: vermelho só para perigo/alarme, âmbar só para objetivo.
- Lâmpadas piscando por comando: custo de tick; limitar a poucos pontos.
- Adereços de piso (108) quase fecham o corredor: deixar sempre passagem de 2+ blocos.

---
## CATEGORIA 12 - PORTAS, JANELAS E ABERTURAS

### (a) Tabela
| Ref | Elemento identificado | Aplicação no Hunter (Minecraft) |
|---|---|---|
| 111 Porta industrial dupla | Ciano; porta simples à esquerda, 2 janelas (uma alta, uma baixa) ao centro, porta MAIS LARGA à direita (folha grande), painel de controle com tela e 3 lâmpadas na lateral | Folha dupla 2x2 = 2 `iron_door` lado a lado em vão de 2 largura x 3 alto, moldura `iron_block`/`smooth_stone`; botão/alavanca ou painel de controle ao lado (`stone_button`, `lever`) |
| 112 Porta corta-fogo | Vermelho-ferrugem; porta à esquerda com moldura, janela de 4 vidros, barreira listrada e arquivo bloqueando o centro, 4 barras vermelhas | Corta-fogo: `iron_door` pintada (`red_concrete`/`terracotta` na moldura), faixa de `red_nether_bricks`; vermelho = saída de emergência; trava por botão/placa |
| 113 Porta de correr metálica | Cinza; 2 portas, a da direita mais larga e alta, janela de 4 vidros, estante e painel | Correr = 3x3 de `iron_block` ou `smooth_stone` que recolhe com pistão/comando (retrai para cima ou para o lado, 2 blocos de espessura de recuo); trilho de `iron_trapdoor` em cima |
| 114 Porta blindada | Dourado; 3 portas ao fundo (uma larga + 2 menores), janela lateral | Blindada: `iron_door` dupla em moldura de 2 camadas `polished_blackstone`/`deepslate_tiles`, caixa de tranca (`barrel`/botão) ao lado; só abre com objetivo cumprido |
| 115 Janela de observação | Âmbar; 2 portas (uma alta, saindo do teto), estantes e mesa com monitor, 4 barras | Janela de observação: faixa horizontal 5-7x2 de `glass_pane`/`tinted_glass` entre salas, 1 bloco acima do chão, linha de visão dupla; parapeito `stone_brick_slab` |
| 116 Janela industrial alta | Ciano; 3 janelas altas de 4 vidros posicionadas no alto da parede (acima de 2,5 de altura), porta à direita | Janela alta = 2x2 `glass_pane` ou `iron_bars` a y+3 até y+5, cima da linha dos olhos: entra luz, ninguém pula por ela. Luz diurna/lunar = `light_block` fraco 6-8 |
| 117 Janela quebrada com proteção | Vermelho-ferrugem; janela de 4 vidros única no centro, 2 portas, barricada de caixas/barreira | Vidro quebrado = `glass_pane` com furos (blocos ausentes), `cobweb`, `iron_bars`/`chain` na frente; barricada com `barrel`/`scaffolding` atrás |
| 118 Abertura de ventilação | Cinza; 3 portas ao fundo com barras, cápsula grande + arquivo + estante | Ventilação: grade 1x2 em `iron_trapdoor`/`iron_bars` ao nível do chão ou do teto; como rota alternativa 1x1 ou 1x2 baixa para esconder |
| 119 Portinhola de manutenção | Dourado/marrom; porta pequena à esquerda, janela no centro, porta à direita, mesa/monitor | Portinhola 1x1 ou 1x2: `trapdoor` de ferro/madeira em parede baixa, `iron_trapdoor` com botão; liga corredor de serviço (atalho) |
| 120 Entrada com antecâmara | Âmbar; 2 portas em sequência, 2 janelas entre elas, caixa alta à esquerda, 4 barras | Antecâmara: sala 3x4 com duas portas (uma por lado) e janelas; sas de eclusa, luz âmbar interior; controla acesso a zonas |

### (b) Padrões comuns
- Porta escura com moldura clara em vão de 1,2-2 blocos, maçaneta redonda na cor da zona.
- Aberturas sempre em pares/trios no fundo do corredor (3 portas lado a lado: 114, 118, 106): "escolha de rota".
- Janela de 4 vidros (2x2 divisões) com moldura cinza: unidade padrão de vidro, 2x2 ou 3x3 blocos.
- Variação de altura (porta que sobe até o teto em 115, janela alta em 116): silhueta variada.
- Barricada/obstáculo na frente da abertura (112, 117, 118).

### (c) Paleta e materiais
- Folhas de porta: `iron_door` / `dark_oak_door` / `crimson_door` / `weathered_copper_door`.
- Molduras: `stone_bricks` / `polished_andesite` / `smooth_stone` / `iron_block`.
- Vidros: `glass_pane` / `tinted_glass` / `cyan_stained_glass_pane` / `iron_bars`.
- Cercas e grades: `iron_bars` / `chain` / `iron_trapdoor` / `scaffolding`.
- Placas de uso: `stone_button`, `lever`, `barrel`, `smithing_table` (painel).

### (d) Iluminação
Luz de zona sobre porta (âmbar objetivo, vermelho corta-fogo, ciano segurança): 1 `sea_lantern`/`redstone_lamp` acima de cada vão, nível 10-15; janelas altas deixam entrar `light_block` 6-8; antecâmara 12; portinhola sem luz própria (0-4).

### (e) Deterioração e ambientação
`cobweb` e vidros faltando em janelas, `cracked_stone_bricks` na moldura, portas entreabertas (`iron_door` aberta), `chain`/`iron_bars` quebradas, faixa listrada `yellow_concrete`/`black_concrete` no chão, caixas empilhadas (`barrel`/`bookshelf` coberta) bloqueando parcialmente.

### (f) Medidas sugeridas
Porta simples 1x2 (moldura 3x3); dupla 2x3; porta de correr 3x3 ou 4x3; janela de observação 5-7 x 2 a y+1; janela alta 2x2 a y+3; ventilação 1x2 no chão; portinhola 1x1 a y+0; antecâmara 3x4 com pé-direito 4; parede 2 de espessura nas blindadas.

### (g) Riscos/cuidados de jogabilidade
- Janelas de observação dão linha de visão: não alinhar com rota de fuga principal sem proteção.
- Portas únicas em vão 1 de largura criam gargalo: oferecer rota paralela (ventilação, portinhola).
- Ventilação 1x1 prende o jogador: dimensionar 1x2, saída clara dos dois lados.
- Portas blindadas devem ter regra clara (abertas pelo objetivo); não prender o jogador numa antecâmara sem saída.
- Barricadas (112, 117) não devem fechar 100% do vão.
- Porta automática/pistão: testar em Bedrock (pistões de ferro e redstone).

---
## Síntese da dupla de categorias
1. As 20 pranchas repetem o mesmo ambiente-modelo; o valor está em cor de acento, nº de luzes, nº e tamanho de aberturas, não em formas únicas.
2. Quatro cores de zona viram código de jogo: âmbar objetivo, ciano frio/seguro, vermelho perigo/falha, branco neutro de serviço.
3. Luz em barras finas e espaçadas (2-4) em vez de iluminar tudo: piso escuro e foco no eixo do corredor.
4. Cove/nicho com `light_block` escondido dá atmosfera sem fonte visível; usar em salas de lab.
5. Trecho de luz falhando (lacuna de 6-8 blocos) cria tensão sem fechar a rota.
6. Aberturas em trios ao fundo do corredor (114, 118, 106) formam pontos de escolha de rota.
7. Vidro 2x2 com moldura cinza é o módulo único de janela; janelas altas (116) iluminam sem expor.
8. Rotas alternativas pequenas (ventilação 1x2, portinhola 1x1) equilibram perseguição e dão esconderijos.
9. Antecâmara e porta blindada servem de eclusa para zonas de objetivo; exigem regra de abertura clara.
10. Adereços de piso (caixas, barreiras listradas, estantes) ambientam, mas não devem estreitar menos de 2 blocos.
11. Painel de 3 luzes (vermelho/ciano/âmbar) e cápsulas brilhantes marcam equipamentos e pontos de interação.
12. Evitar dependência de efeitos por comando em massa; limitar piscadas e portas animadas.
