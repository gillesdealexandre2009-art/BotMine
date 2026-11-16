# Instalação 7: planta e coordenadas (v1, gerada por código)
Arena de cada vaga: 81x81, centro em (1000+192·vaga, CHAO=100, 0). Canto noroeste = centro − 40. **Norte em cima** (−z). Cada setor é uma estrutura 27x27 (`vulpus:hunter_setor_<nome>`), y local 0 = chão (y mundo 100).
```
x local:   0..26            27..53           54..80
z 0..26   MAQUINAS(NO)     CARGA(N) ←SAÍDA A  ARMAZEM(NE)     âmbar
z 27..53  CRIO(O)          ATRIO(C)           CONTROLE(L) →SAÍDA B(fechada)
z 54..80  LAB(SO)          RECEPCAO(S) spawn  TI(SE)          ciano
```
| Setor | Altura int. | Luz | Conteúdo |
|---|---|---|---|
| Recepção | 5 | ciano | pad de chegada (presas), balcões, estantes, caixotes |
| Átrio | 9 | ciano | 4 pilares altos, mezanino em anel (piso y5) com grade, 2 escadas, emblema no piso; spawn do monstro |
| Laboratório | 5 | ciano | 3 tanques, bancadas, 2 computadores, estantes |
| TI | 5 | ciano | 8 racks com bandeja de cabos, 4 computadores, cobertura baixa |
| Controle | 5 | ciano | 2 computadores, mesas, estante; saída B |
| Criogenia | 6 | vermelha | 24 pods (vidro vermelho/azul) em fileiras; cápsulas de captura na cruz |
| Máquinas | 6 | âmbar | 6 geradores com cano até o teto, 1 computador |
| Carga | 6 | âmbar | caixotes grandes, barreiras; **saída A** (grade na parede norte, 4x3) |
| Armazém | 6 | âmbar | 13 estantes, 1 computador |

Regras de todos: paredes de 2, **portas 4x3 no centro de cada lado compartilhado** (x/z local 11..14, alinhadas entre setores), **cruz central de 5 livre** (x e z 11..15), props só nos 4 quadrantes, 1 luminária falhando, cano de cobre que vaza (corrente + musgo), faixas amarelas na borda da cruz.

## Âncoras (mundo, vaga v; X0 = 960+192v, Z0 = −40)
Fonte: `hunter_instalacao_geo.js` (gerado) e `tools/construcao/projetos/hunter_instalacao/saida/complexo/ancoras.json`.
- Spawn das presas: recepção, 5 pontos em volta de (X0+40, Z0+66). Monstro: (X0+40, Z0+40), centro do átrio.
- Computadores: 10 consoles (lectern y2 local). Os 8 primeiros viram "postes de lanterna" na integração atual.
- Saída A: grade em z=Z0, x=X0+38..41, y1..3. Saída B: parede leste do Controle (grade fechada, sem uso na integração atual).
- Cápsulas (4): cruz da criogenia: (X0+5, Z0+40), (X0+21, Z0+40), (X0+13, Z0+32), (X0+13, Z0+48).

## Montar no mundo de teste sem o jogo (9 comandos, a partir do canto noroeste X,100,Z)
`/structure load vulpus:hunter_setor_maquinas X 100 Z`, `carga` em X+27, `armazem` em X+54; `crio` em Z+27, `atrio` em X+27 Z+27, `controle` em X+54 Z+27; `lab` em Z+54, `recepcao` em X+27 Z+54, `ti` em X+54 Z+54.

## Integração com o jogo
`hunter_mapas_instalacao.js` (mesma interface da floresta) + `hunter_mapa_ativo.js` (chave `MAPA`, padrão "floresta"). Com "instalacao", `/vulpus:hunter montar` limpa a arena e coloca as 9 estruturas por vaga; trocar de mapa muda a versão gravada e refaz só as vagas (o lobby fica). Adaptações: a zona de fuga do jogo (norte do `centro`) fica logo atrás da grade da saída A; só 1 saída funciona; 8 computadores fazem o papel das lanternas.
