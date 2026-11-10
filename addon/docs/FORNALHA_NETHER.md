# Fornalha do Nether: correções da revisão (nov/2026)

Arquivos: `sistemas/fornalha_nether.js`, `core/fornalha_regras.js`, `textos/fornalha.js`, `blocks/fornalha_nether.json`. Testes: `tests/test_addon_fornalha.py` (regras puras) e `tests/test_addon_fornalha_falhas.py` (mundo falso, com falhas injetadas). Nada disto foi rodado dentro do Minecraft.

## O que mudou
| Achado da revisão | Correção |
|---|---|
| Quebrar o bloco com o menu aberto prendia itens numa fila sem bloco | `iniciar`, `coletar` e o menu conferem o bloco antes de mexer nos itens. Se o bloco virou outro, a fila é devolvida no chão e o jogador é avisado (nada sai do inventário). Se o chunk não está carregado, a ação é recusada |
| Pistão movia o bloco | `"minecraft:movable": {"movement_type": "immovable"}` no JSON (liberado do experimental no formato 1.21.100, o do bloco; fontes abaixo) |
| Só `playerPlaceBlock` registrava posição | `iniciar` registra a posição; a conferência (a cada 200 ticks) também varre as chaves das filas guardadas: fila sem bloco devolve tudo, fila com bloco passa a ser registrada |
| `coletar` perdia itens se a entrega lançasse exceção | cada pilha tem try/catch e plano B: soltar no ponto da fornalha |
| Pedaço de fila corrompido era sobrescrito em silêncio | o texto original vai para `vulpus:fn_bak_<n>` (e `_b`, `_c`) antes de qualquer gravação; o erro vai para o log. Se nem a cópia couber, a gravação nesse pedaço fica travada |
| 4 lotes fundiam juntos (4× a velocidade anunciada) | um lote por vez: cada lote novo começa quando o último da fila acaba |
| Quebrar a fornalha de outra pessoa | os itens caem no chão (como antes), e o dono (se online) e quem quebrou são avisados de quem tinha itens ali e onde caíram |
| `iniciar` ignorava o interruptor `fornalhaLigada` | confere o interruptor a cada início |
| Sem XP | a coleta entrega XP como a fornalha comum (parte inteira + fração sorteada), por receita |
| Tabela incompleta | terracota→vidrada (16 cores), troncos, troncos descascados, `*_wood` e `*_wood` descascada → carvão (inclui pale_oak), quartzo, arenitos, basalto, deepslate bricks/tiles e blackstone bricks → rachados. Todos os ids são conferidos contra `@minecraft/vanilla-data` no teste |

## XP: só o que foi conferido
Fontes consultadas por busca na web: valores confirmados para **minério de ferro 0,7**, **minério de ouro 1**, **detrito ancestral 2** e **minério de carvão 0,1** (tabela `XP_CONFERIDO` em `fornalha_regras.js`). Os outros valores vanilla **não foram conferidos** e ficam em 0 (sem XP). Para completar: abra a página de Smelting da wiki do Minecraft e acrescente `"minecraft:id": valor` em `XP_CONFERIDO`; o teste `test_xp_de_coleta_como_a_fornalha_comum` continua valendo. Carne podre → couro não é receita vanilla: sem XP. Ao quebrar a fornalha o XP dos produtos prontos não é devolvido (a API 2.10 não tem como soltar orbes de XP).

## O que não foi corrigido
- **Ferramentas/armaduras → pepitas:** não incluídas (são muitos ids com regras próprias).
- **Interface:** continua sendo o menu do addon (o Bedrock não deixa um bloco custom abrir a tela da fornalha).
- **Dano a mobs:** continua com caixa fixa de 0,5×1,0 (aproximado).
- **Quebra pelo jogador de outra pessoa:** não há proteção por dono; só aviso.

## Precisa de teste no jogo
1. O pack carrega com `minecraft:movable` (se falhar, remova só esse componente).
2. Pistão não move o bloco.
3. Coleta entrega os itens, o XP e o plano B quando o inventário está cheio.

Fontes do `minecraft:movable`: [Microsoft Learn: minecraft:movable](https://learn.microsoft.com/en-us/minecraft/creator/reference/content/blockreference/examples/blockcomponents/minecraftblock_movable?view=minecraft-bedrock-stable), [notas do Preview 1.21.90.26](https://feedback.minecraft.net/hc/en-us/articles/36757734170125-Minecraft-Beta-Preview-1-21-90-26) (o componente nasceu sob "Upcoming Creator Features" e saiu do experimental na 1.21.100).
