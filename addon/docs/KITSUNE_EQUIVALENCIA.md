# Coleção Kitsune: equivalência, volume e como conferir no jogo

A coleção é **só visual**. Cada peça Kitsune tem os mesmos números da sua Netherite. Este arquivo diz de onde vem cada número, o que o jogo
não deixa copiar e como a equipe confere tudo dentro do Minecraft antes de anunciar.

## 1. De onde vem cada número

| Peça | Fonte | Como é conferido |
|---|---|---|
| Lança | JSON **oficial** do jogo (`behavior_packs/vanilla_1.26.0/items/netherite_spear.json`), copiado campo a campo | `tests/test_kitsune_equivalencia.py` compara o JSON da Kitsune com o oficial: só mudam ícone, nome e a lista de reparo |
| Armadura (4) | Minecraft Wiki (Bedrock): proteção 3/8/6/3; durabilidade 408/593/556/482 | teste fixa os números; `/vulpus:kitsuneauditoria` lê `maxDurability` das duas peças no jogo |
| Espada, machado, picareta, pá, enxada | Minecraft Wiki (Bedrock): dano 9/8/7/6/7; durabilidade 2032; eficiência 9; encantabilidade 15 | idem; **dano e eficiência só dá para validar em jogo (ver 4)** |

Calibração: o JSON oficial da lança tem `durabilidade 2030` e `dano 5`, e a wiki Bedrock diz `2032` e `6`. Por isso, no JSON dos itens
Kitsune, **durabilidade = wiki − 2** e **dano = wiki − 1**. As peças são equivalentes à Netherite do jogo, que é o que importa.

Nada além do necessário: sem efeito de poção, sem partícula, sem script que mexa em atributo. O teste
`test_nenhum_item_tem_vantagem_escondida` falha se aparecer qualquer componente fora da lista permitida.

## 2. O problema do volume ("armadura inchada")

* A armadura **Ausente** (e qualquer armadura sem o attachable `.player`) usa a geometria humanoide genérica, sem a animação de offset do
  jogador. Já a armadura padrão do jogo usa **inflate 1,0** (corpo 1,01; calças 0,5), o que dá o visual "grosso".
* A **Kitsune** usa geometria própria, enxuta: capacete/peitoral/botas **0,6**, calças **0,35**, braços 0,55. As placas em relevo
  (ombreira, braçadeira, coxote, gola, placa do peito) ficam **0,25 a 0,4** além do corpo: espessura controlada, sem "inflar".
* Afastamento entre camadas (peitoral × calças × botas) de pelo menos **0,25** para não piscar textura (z-fighting); testado.
* O `attachable .player` usa `animation.armor.<peça>.offset`, a mesma do jogo, que acompanha Steve/Alex e skins personalizadas.
* Prévia 3D (conferência de geometria, **não** é captura do jogo): `docs/previas/` e `tools/kitsune_render.py`.

## 3. O que o Bedrock NÃO deixa copiar (limitações conhecidas)

1. **Resistência a repulsão (10% por peça) e tenacidade (3)** da armadura de Netherite: o componente `minecraft:wearable` de um item
   customizado só aceita `protection`. Não existe como colocar isso no JSON. Uma compensação por script seria uma mecânica escondida e
   aproximada; **não implementei** e peço decisão antes (ver relatório).
2. **Dano de ataque e eficiência** das ferramentas: a wiki é a fonte; o jogo não expõe o JSON dessas peças. Validar em jogo (item 4).
3. **Velocidade de mineração por bloco** depende das tags de bloco `minecraft:is_*_item_destructible` (usadas no `digger`); conferir em jogo.
4. A **Forja** só enxerga peças **no inventário** (não vestidas, não em baú). Só vale Netherite → Kitsune (sem volta).
5. O ícone da lança nos botões da Forja usa o ícone da coleção (a textura da lança do jogo não é acessível por caminho).

## 4. Roteiro de conferência dentro do jogo (equipe)

Preparar: mundo de teste com o addon instalado (`python tools/instalar_dev.py --mundo "ClaudeAurudoLegal"`), `/gamemode creative`, pegar uma
peça de Netherite de cada tipo e rodar `/vulpus:forjakitsune` para ganhar o bloco.

1. `/vulpus:kitsuneauditoria` → todas as linhas **OK** (durabilidade, encantabilidade, tags, pilha, cooldown da lança).
2. Forja: transformar cada peça (com encantamento, nome e dano de durabilidade) e conferir que **tudo foi preservado**.
3. Dano: contra o mesmo mob, contar os golpes com a Netherite e com a Kitsune (devem ser iguais). Mineração: cronometrar pedra, obsidiana,
   madeira e terra com as duas (devem ser iguais).
4. Visual: Steve e Alex, frente/lado/costas/andando, **mesma câmera e mesma luz** para Netherite × Kitsune.

## 5. Capturas para o changelog (precisam ser do jogo de verdade)

Não é possível capturar o Minecraft Bedrock por fora. Tirar com a tecla de captura do jogo, **mesmo ângulo, mesma luz, mesmo boneco**:

* `armadura_netherite.png` e `armadura_kitsune.png` (corpo inteiro, de frente e de lado);
* `armas.png` (espada, machado e lança Netherite × Kitsune, na mão ou na vitrine);
* `ferramentas.png` (picareta, pá e enxada Netherite × Kitsune).

Colocar em `docs/capturas/` e anexar à publicação do changelog. Até lá, o changelog diz que as capturas serão anexadas.
