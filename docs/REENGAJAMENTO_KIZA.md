# Reengajamento da Kiza (saudade) — como era, o que mudou

## Como era
- `cogs/saudade.py` roda a cada 30 min. Quem passa `saudade_dias` (10) sem falar no Discord nem jogar (conta ligada) recebe uma DM da Kiza em **3 passos**: 10, 20 e 30 dias (a 3ª é a despedida). Uma linha por pessoa em `saudade` (`msg_em`, `estagio`, `enviado_em`, `optout`).
- O texto vinha do cérebro **só para Kitsunes** (e o dono): `Cerebro.pode_conversar` barra todo o resto, que recebia só as frases prontas de `textos.SAUDADE_FRASES`. Era isso que deixava tudo repetitivo e preso ao universo da "toca".
- Quem respondia a DM conversava por até 14 dias; "para de me mandar" = `optout` para sempre.
- Não existia contador de mensagens próprias nem ideia de ciclo.

## O que mudou
Cada **ciclo de ausência** dá à Kiza até **10 mensagens próprias** (cérebro), antes das frases prontas de sempre.

| Regra | Valor (padrão) | Chave de `/ajustes` |
|---|---|---|
| 1ª mensagem | após 10 dias sem aparecer | `saudade_dias` |
| máximo de mensagens próprias | 10 (0 = recurso desligado, só o sistema antigo) | `saudade_proprias` |
| intervalo entre mensagens | 2 dias nas mensagens 2–4, 4 nas 5–7, 6 nas 8–10 (~36 dias de conversa) | `saudade_intervalo_dias` (base) |
| horário | só 9h–22h de Brasília | `saudade_hora_ini` / `saudade_hora_fim` |
| ficar ativa para o ciclo acabar | 7 dias depois de voltar | `saudade_retorno_dias` |
| pausa entre ciclos | 21 dias desde o último envio | `saudade_pausa_dias` |
| quem recebe | todos os membros (teto de gasto do cérebro vale) | `saudade_so_kitsune` (1 = só Kitsunes, como antes) |

- **Conversa que avança:** cada mensagem tem um assunto diferente (saúde, novidades reais, Arcade, Skybound, construção, comunidade, duelos/masmorra/clãs/pets…, desejo, The Hunter, saudade leve, porta aberta), sorteado sem repetir dentro do ciclo, e o prompt traz o que já foi dito. Só entram fatos reais conferidos em `tests/test_reengajamento.py` (o The Hunter só como "dormindo, em breve").
- **10ª = despedida das palavras próprias** (um pouco de tristeza, sem drama, sem culpa, sem pergunta). Se o cérebro falhar, sai um texto de reserva (`textos.SAUDADE_DESPEDIDA_PRONTA`): a despedida nunca deixa de sair.
- **Depois da 10ª:** valem as frases prontas de sempre (passos 1, 2 e 3), contando os dias **desde a despedida**. O contador nunca recomeça.
- **Se a pessoa responder a DM:** a sequência automática PARA (`respondeu`) e a conversa é normal. Ciclo novo só depois que ela ficar ativa de verdade (7 dias) e passar a pausa.
- **Voltar uma vez e sumir não zera nada:** o ciclo continua de onde parou (mensagem 4, não "10 novas").
- **Pediu para parar** (mais jeitos de dizer não: "pare", "sem interesse", "não me mande"…) ou **DM fechada**: ciclo `parado`, nada mais; o `optout` global continua valendo.

## O contador (por pessoa e por ciclo, no banco)
Tabela `saudade_ciclo` (migração 40): estado (`ativo`, `esgotado`, `respondeu`, `parado`, `encerrado`), `proprias` (0..10), `prontas`, `falhas_ia`, `ultimo_envio_em`, `retorno_em`, `exaustao_em`, mensagens e tópicos já usados.
- **No máximo uma vez:** o passo é contado no banco, de forma atômica (compare-and-set), **antes** de a DM sair. Se o bot cair no meio, a mensagem se perde, mas nunca se repete, o contador nunca passa de 10 e a 10ª nunca sai duas vezes. Falha da API antes do primeiro balão devolve o passo.
- Sobrevive a reinício (nada fica só na memória) e uma trava impede duas rodadas ao mesmo tempo.
- **Cérebro fora do ar:** a mensagem não é gasta e tenta de novo na próxima rodada; depois de 3 falhas seguidas sai UMA frase pronta no lugar (sem gastar as 10; no máximo 3 por ciclo). Se o cérebro estiver desligado no servidor, tudo funciona como antes (frases prontas).
- Texto reprovado pelo validador (menção, link, culpa, drama, funcionalidade inexistente, repetição, despedida fora de hora) tem uma segunda tentativa; depois disso o passo não é gasto.

## Preservado
Quem já estava no meio do sistema antigo (já recebeu o passo 1 ou 2) continua nele. Com `saudade_proprias = 0` o comportamento é idêntico ao anterior.

## Limites
- Nada foi testado num Discord nem com o modelo de verdade: os testes usam banco real e Discord/cérebro falsos.
- O validador barra o que conhece (lista curta de palavras de culpa, Backrooms, The Hunter jogável); não substitui olhar as primeiras mensagens reais.
- Contar o passo antes de enviar significa que uma queda no meio perde aquela mensagem.
