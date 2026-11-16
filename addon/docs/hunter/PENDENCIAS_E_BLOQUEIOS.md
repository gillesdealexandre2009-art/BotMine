# Pendências e bloqueios

## Bloqueio real
- **Nada foi jogado dentro do Minecraft.** Não consigo abrir o jogo nem escrever no mundo com segurança. Tudo abaixo é hipótese até alguém jogar:
  - as 9 estruturas colocadas pelo `structureManager.place` (o jogo nunca fez isso com 9 por vaga);
  - a IA achando caminho pelo complexo (o pathfinding do Bedrock tem limite de distância; as portas de 4 e a cruz central de 5 foram feitas pensando nisso);
  - o tamanho das armas em 1ª pessoa (calculado, não visto);
  - o nome sobre a cabeça dos observadores e o efeito do "entrou no jogo".

## Decisões que são suas
- **Regras do Flee the Facility**: SOLO com IA, tempestade, Farejar/Investida continuam como estavam. Não mexi.
- **Equilíbrio**: 10 computadores no mapa, sorteia 3 ou 4 (`lanternasNecessarias`). Dá para subir agora que são 10.
- **Raridade dos observadores**: continua em 22 a 69 minutos de caminhada + 40% de sorteio (`config.js`, `observadoresMinMin`/`MaxMin`/`Chance`). Eu mexi só no que **impedia o lugar de aparecer**, não na frequência — se mesmo assim aparecerem pouco, é a frequência que tem de subir, e três testes guardam esses números de propósito.
- **`observadoresLigado` nasce `false`**: se nunca foi ligado no painel da staff, eles não aparecem de jeito nenhum. Confira primeiro.

## Observação
- O "entrou no jogo" falso usa a mesma chave de tradução do jogo, então sai idêntico ao de verdade, no idioma de cada pessoa. Quem desligou as pegadinhas em Ajustes nunca recebe (o filtro já existia). Se virar confusão demais no chat, baixe `CHANCE_FINGIR` em `observadores.js` (hoje 45).
