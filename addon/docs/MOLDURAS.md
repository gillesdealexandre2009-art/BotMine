# Molduras: causa raiz, evidência e o desenho novo

Sistema: blocos `vulpus:moldura_*` (invisível, 12 Kitsune, Booster) em `sistemas/molduras.js`; o item mostrado vive na entidade `vulpus:moldura_item`. O armazenamento do item está em `core/moldura_armazem.js`.

## Causa raiz (provada no BDS 1.26.60.6 local, que reproduz a produção)
Para **qualquer** entidade custom testada (com `health`, família de mob, `accepted_items` com lista, slots sem `accepted_items`), `entity.getComponent("minecraft:equippable")` devolve **`undefined`**: o equipamento acessível por script só existe para jogadores. O código antigo fazia `getComponent("minecraft:equippable")?.setEquipment(...)`: o `?.` engolia a falha, nada era gravado e o item saía da mão do jogador (a espada perdida). É também a origem do log de produção `entidade sem equippable`. Portanto `accepted_items: []` **não** era a causa, e o antigo teste "no jogo" dessa lista deixou de valer (seção removida).

### Evidência medida no BDS local
1. `getComponent("minecraft:equippable")` → `undefined` em todas as variantes da entidade.
2. Com `"minecraft:inventory": {"inventory_size": 1, "container_type": "inventory"}` na entidade, `container.setItem(0, item)` / `getItem(0)` preservam **exatamente** tipo, nome, lore, encantos, durabilidade e propriedades dinâmicas (tamanho 1).
3. `entity.runCommand("replaceitem entity @s slot.weapon.mainhand 0 <tipo> 1")` devolve `successCount 1`. `runCommand("testfor @s[hasitem={item=<tipo>,location=slot.weapon.mainhand}]")` devolve `successCount 1` para o item na mão, `0` para outro item e `0` depois de `replaceitem ... 0 air`.
4. A geometria do cliente já tem a cadeia `root > waist > body > rightArm > rightItem`: um item na mão da entidade é o que o cliente desenha. **O desenho em si não pôde ser testado localmente: precisa de uma olhada no jogo.**

## Desenho novo
- **Verdade:** o contêiner `minecraft:inventory` da entidade (slot 0, 1 item exato).
- **Exibição:** o mesmo tipo de item na mão da entidade, por `replaceitem`.
- `gravarItem(ex, item)` só dá `ok` depois de conferir **os dois**: leitura de volta do contêiner com a assinatura completa (tipo, quantidade, nome, lore, dano, encantos e propriedades dinâmicas `chave=valor`) **e** a exibição por `testfor hasitem`. Em qualquer falha (contêiner que lança ou ignora a escrita, leitura diferente, `replaceitem` recusado, `testfor` sem confirmar, entidade inválida, entidade sem contêiner) limpa contêiner e exibição e devolve `ok:false`: o item continua na mão do jogador e não sobra entidade pela metade.
- `molduras.js` não usa mais `equippable` na entidade em lugar nenhum. As regras anteriores continuam: gravar e conferir antes de gastar a mão; entregar antes de remover; soltar o item do contêiner (dados completos) antes de remover a entidade; cópia do registro só quando a entidade sumiu; `devolver()` informa inventário/chão; a rede de segurança conta o que caiu no chão.
- **Molduras antigas** (`vulpus:moldura`): só são convertidas se o item da entidade antiga for legível (equipamento ou contêiner). Se não for, a entidade **não** é removida (o item se perderia) e o aviso sai uma vez por entidade no log: `Molduras: moldura antiga com item ilegível (não convertida)`.
- `vulpus_bp/entities/moldura_item.json` ganhou `"minecraft:inventory": {"inventory_size": 1, "container_type": "inventory"}`; o bloco `minecraft:equippable` foi mantido (inofensivo).

## Para o script de diagnóstico dentro do BDS
`core/moldura_armazem.js` não importa `@minecraft/server` em tempo de execução (só tipos) e exporta:
```js
import { SLOT_COMANDO, assinaturaCompleta, exibicaoConfere, gravarItem, lerItem, limparItem } from "./core/moldura_armazem.js";
// gravarItem(entidade, itemStack) -> { ok: true } | { ok: false, motivo }   (motivos: entidade_invalida, sem_conteiner, item_invalido,
//                                                                            leitura_diferente, exibicao_recusada, exibicao_nao_confere, erro: ...)
// lerItem(entidade) -> ItemStack (cópia exata) | null        limparItem(entidade) -> boolean
// exibicaoConfere(entidade, "minecraft:diamond_sword") -> boolean   assinaturaCompleta(itemStack) -> { id, qtd, nome, lore, dano, ench, props }
```

## Testes
`tests/test_addon_molduras_falhas.py` roda o código de verdade num mundo falso (`tests/js_stubs_molduras`) que segue as regras medidas acima (sem `equippable`; contêiner de 1 slot; `replaceitem`/`testfor` com `successCount`). Cobre: colocar, troca com gravação silenciosa, falhas no contêiner (lança, ignora, lê diferente), no `replaceitem`, na entidade (inválida, sem contêiner) em moldura nova e em troca, inventário cheio, `remove()` que lança, quebra sem entidade, exibidor solto, fidelidade dos dados (encantos, durabilidade, lore, propriedade dinâmica) em retirar e quebrar, e moldura antiga ilegível. `tests/test_addon_molduras_regras.py` cobre as regras puras. Limites: é um simulador; o desenho no cliente e o comportamento real de chunks e do `remove()` precisam de teste no jogo.

## Riscos que permanecem
- **Desenho:** se o cliente não desenhar o item na mão desta entidade (a geometria tem `rightItem`, mas não foi visto), a moldura guarda o item direito e mostra vazio. Nada se perde; só falta o visual.
- **Itens com variantes** (poções, bandeiras): o contêiner guarda o item exato, mas a exibição por `replaceitem` usa só o tipo (a variante pode não aparecer).
- **Quebra sem a entidade achada:** solta-se a cópia do registro, que pode ter menos dados que o item original (propriedades dinâmicas, lock mode). Se a entidade reaparecer depois, a varredura solta também o item dela (duplicado, mas não perdido).
- **Molduras antigas** com item ilegível ficam como estão até haver um jeito de lê-las.
