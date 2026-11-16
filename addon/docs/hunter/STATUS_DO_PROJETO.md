# Status do Hunter (atualizado em 2026-11-16)

## Mapa em uso: Instalação 7
`hunter_mapa_ativo.js` está em `MAPA = "instalacao"`. A floresta continua inteira em `hunter_mapas.js` e volta trocando essa constante + `/vulpus:hunter atualizar`.

9 setores de 27x27 (81x81 por vaga), com **identidade própria**: parede, piso e faixa de cor por setor (lab ciano, TI azul, criogenia vermelha, controle verde-lima, máquinas laranja, carga amarela, armazém marrom, recepção azul-claro, átrio ciano), nichos de cor nas paredes e, em cada setor menos o átrio, **4 divisórias** que transformam os quadrantes em salas com porta própria (duas inteiras, duas de meia altura para cobertura). O átrio fica aberto, com mezanino em anel, 2 escadas e grade.

## Mecânicas mudadas nesta rodada
| Antes | Agora |
|---|---|
| Monstro com IA só mirava quem ele **via** (`must_see: true`) e era mais lento que uma presa correndo → dentro da instalação ele ficava cego | `must_see: false` + velocidade 0,26 a 0,36. Quem filtra é a marca `vulpus_presa`, que o script tira quando a presa **se agacha longe** (`presaEscondida`): esconder-se virou mecânica de verdade |
| Nada trazia o monstro de volta se ele se perdesse | `planoDoCacador` + `pontoDeReposicionamento`: sem ninguém perto por 18 s, ou empacado 12 s, ele reaparece num computador a 15–28 blocos da presa, com som alto e aviso de direção |
| Computador = ficar parado 3 s; progresso **da pessoa**, zerava ao sair | Progresso **do computador** (8 s sozinho), cooperação com ganho decrescente (1/2/3/4 presas = 5/8/10/11 por ciclo) e queda lenta quando ninguém está lá |
| Nada mostrava o andamento de longe | Painel: lanterna sobre o console + faixa de 3 blocos no alto da tela, azul → âmbar → vermelho → verde-lima |
| 8 computadores fixos no sorteio, mas 10 no mapa | Sorteia entre todos os que existem (`postes.length`) |
| 1 saída; a segunda era decoração | As duas abrem juntas, cada uma com zona de fuga própria (`naZonaDeFuga` aceita `pts.fugas`). Fechadas = moldura vermelha; abertas = verde-lima com lanterna do mar |

## Comandos do dono
- `/vulpus:hunter atualizar` — pega as novidades do mapa: esquece as arenas e refaz (o lobby não é tocado). **É o comando depois de todo update.**
- `/vulpus:fix` — conserta a entrada: mostra o estado, liga o Hunter, constrói o hub/cofres dos minigames se faltarem e monta o que falta. `/vulpus:fix refazer` força refazer as arenas.
- `/vulpus:hunter status | montar | ligar | desligar | consertar | entrada | cabines`.

## O que ainda depende de teste humano
Colocar as 9 estruturas pelo jogo, andar pelo mapa, uma partida inteira, a perseguição da IA e o visual. Ver `RELATORIO_DE_TESTES.md`.
