# Apostas em duelos: estado e o que falta provar

Código: `sistemas/apostas.js` (motor), `core/apostas_regras.js` (regras puras), `textos/apostas.js`. Testes: `tests/test_addon_apostas*.py` (mundo falso em `tests/js_stubs_apostas/`).

## Padrão: DESLIGADO
`duelosApostasLigado` e `duelosApostaItensLigado` nascem `false`. Ligue em Configurações → Apostas em duelos, **só depois do teste no jogo** (abaixo).
Desligar nunca prende ninguém: nada novo começa, mas o que já está aberto continua e paga/devolve sozinho. A tela da staff (Duelos → Apostas) tem
**"Devolver TODAS as apostas abertas"** (idempotente; não mexe em duelo ao vivo, aposta já decidida nem aposta em dúvida).

## O que o motor faz hoje
- Só no desafio direto; os dois aceitam a mesma aposta; a garantia sai do jogador antes do duelo e fica num registro gravado ANTES de qualquer efeito.
- **Gravação que falha** (depois de a garantia ter saído) congela a aposta ("em dúvida"): nada é pago nem devolvido de cabeça. A staff usa "Tentar gravar de novo e seguir" ou "Devolver tudo".
- **Item**: não empilhável recebe uma marca (propriedade dinâmica) ao ir para o cofre; depois de uma queda, a reconciliação procura a marca no inventário do vencedor antes de entregar de novo (nunca duplica). Empilhável não aceita marca: com a estrutura de pé a perna vira "em dúvida". Se a marca não sobrevive ao armazém, a primeira entrega descobre e as marcas são desligadas.
- **Identidade do item**: assinatura inclui o efeito e a entrega da poção; recipientes (shulker, trouxa), itens de minigame (`§8mg…`), itens que voltam depois da morte e itens `vulpus:*` ficam de fora; na hora de travar confere o slot escolhido e `isStackableWith`.
- **Teto de saldo**: se o prêmio não cabe (1 bilhão), a perna espera "retida" e paga quando couber.
- **Vigia**: aposta travada sem duelo vivo por mais de 2 minutos é devolvida.
- **Limites**: nível, idade da conta, horas reais de jogo, 3/h e 6/dia por dupla, teto de Caudas por jogador e por dupla em 24 h, teto de fluxo líquido da dupla em 24 h, staff em sobrevivência não aposta (configurável).
- **Saiu no meio da luta**: o pagamento espera a janela de reconexão (padrão 60 s). Voltou a tempo: a aposta é devolvida (no máximo 2 vezes por dia por pessoa); senão, a desistência vale.
- **Formulário esquecido aberto**: a trava de 60 s solta; o fluxo velho se cancela quando o formulário voltar.

## O que NÃO foi provado (precisa de teste no jogo, com 2 contas)
1. **Quando o Bedrock grava de verdade** propriedades do mundo, estruturas e dados do jogador no disco, e se é atômico entre chaves. Teste: derrubar o servidor (`kill -9`) logo depois de travar, no meio do pagamento e no meio da entrega de item, e conferir o registro e os saldos ao voltar.
2. Se o NBT inteiro (encantos, propriedades dinâmicas, **a marca**) sobrevive baú → estrutura → baú. O motor se auto-testa na primeira entrega, mas confira o log da staff.
3. O armazém real (`leilao_armazem.js`), o guarda-volumes e a entrega com `ocupado` (o teste usa um armazém falso).
4. Se `worldLoad` dispara de novo em `/reload`.
5. A interação do débito/crédito com a sincronização de Caudas do Discord.

## O que ainda NÃO foi feito: livro-razão atômico das Caudas
Hoje, se o servidor cair exatamente entre o débito e o registro "retida" (ou entre o crédito e "liquidada"), a perna de **Caudas** fica "em dúvida" para a staff (as Caudas não deixam rastro). Para eliminar isso de vez:
1. Em `DadosJogador` (`core/db.js`), guardar `ap: Record<chave, valor>` (retenções) e `pagos: Record<chave, valor>` (chaves de idempotência), com `chave = <idDaAposta>:<lado>`.
2. Débito = UMA gravação do dado do jogador: `caudas -= n; ap[chave] = n`. Pagamento/reembolso = UMA gravação no destino: `caudas += valor; pagos[chave] = valor`, depois limpar `ap[chave]` do dono.
3. A reconciliação então lê o dado do jogador: "retirando" com `ap[chave]` = retida, sem = pendente; "liquidando" com `pagos[chave]` no destino = liquidada, sem = retida. `ap` sem registro nenhum = devolver ao dono. Podar `pagos` quando o registro encerra.
4. Um contador monotônico (`rev`) no registro e no livro para decidir quem é mais novo se o disco gravar só parte.
5. Testar com `kill -9` em cada fronteira antes de ligar.
