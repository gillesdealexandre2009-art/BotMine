# Molduras: o que foi corrigido e como testar no jogo

Sistema: blocos `vulpus:moldura_*` (invisível, 12 Kitsune, Booster) em `sistemas/molduras.js`; o item mostrado vive na entidade `vulpus:moldura_item`.

## Regras que o código garante (testadas num mundo falso, não no jogo)
1. **Gravar e conferir antes de gastar a mão.** O retorno de `setEquipment` (`false` = não gravou) e uma leitura de volta que compara tipo, quantidade, nome, lore, dano e encantos. Numa troca o slot é esvaziado antes de gravar: uma gravação que falhou aparece como slot vazio, e não como "o item antigo, que parece certo".
2. **Nunca remover sem soltar.** Quebrar, retirar e a varredura soltam o item da PRÓPRIA entidade (dados completos) antes de removê-la; sem entidade, soltam a cópia do registro antes de apagá-lo.
3. **Inventário cheio.** `devolver()` informa se o item foi para o inventário ou para o chão; o que caiu aos pés não é tratado como "item sumido" (não gera cópia extra).
4. **`remove()` que falha.** O slot é limpo antes; a entidade que sobrar está vazia.
5. **Registro sem espaço** deixa um erro no log do servidor (`Molduras: registro não coube no índice`).

## Pendente que só o jogo confirma: `accepted_items: []`
`vulpus_bp/entities/moldura_item.json` tem, desde antes desta correção:
```json
"minecraft:equippable": { "slots": [ { "slot": 0, "accepted_items": [], "item": "" } ] }
```
Não há documentação que diga se uma lista vazia aceita tudo ou nada para itens colocados por script. **Não foi alterado.**

### Teste no jogo (2 minutos)
1. Coloque uma moldura num bloco e clique com uma espada na mão.
2. Se a espada aparece na moldura: está tudo certo, nada a mudar.
3. Se aparece a mensagem "A moldura não aceitou o item. Ele continua com você." e a espada fica na mão: a lista vazia bloqueia. Aplique a alternativa abaixo e teste de novo com espada, bloco, poção e item encantado.

### Alternativa (só se o teste 3 acontecer)
Troque o bloco `minecraft:equippable` por (sem `accepted_items` e sem `item`, o slot nasce vazio):
```json
"minecraft:equippable": { "slots": [ { "slot": 0 } ] }
```
Se continuar recusando, a lista precisa citar os itens aceitos (inviável para todos os itens do jogo); nesse caso a alternativa é guardar o item em uma propriedade dinâmica da entidade e desenhá-lo por um attachable.

## Riscos conhecidos que permanecem
- Se a entidade de exibição não for achada ao quebrar a moldura, solta-se a cópia do **registro** (pode ter menos dados que o item original: propriedades dinâmicas, lock mode, canPlaceOn). Se a entidade reaparecer depois, a varredura solta o item dela também (duplicado, mas não perdido).
- Não se sabe se `setEquipment` preserva propriedades dinâmicas e componentes custom do item, nem o que `getEquipment` devolve após recarregar o chunk.
