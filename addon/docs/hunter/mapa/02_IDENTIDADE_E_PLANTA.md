# Hunter: identidade arquitetônica e planta geral (Fases B e C, rascunho v0)

Ficha do projeto (método do Build Skill, etapa 1 a 8). Tudo aqui é **proposta para aprovação**: os números do Flee the Facility (quantos computadores, pods, saídas) ainda estão pendentes (ver `../FTF_RELATORIO_INICIAL.md`); a planta foi pensada para aceitar qualquer valor razoável.

```
PEDIDO: mapa do Hunter como complexo industrial real, abandonado, com ambientes distintos, iluminação e circulação para perseguição.
PREMISSAS: caber na vaga atual (81x81, chão y=100); 1 monstro + até 4 presas; 2 níveis (térreo + mezanino); mapa exportado como módulos .mcstructure e
  âncoras para o script; sem tocar no lobby nem recolocar nada no mundo sem aviso.
HISTÓRIA: a "Instalação 7" guardava pessoas em câmaras criogênicas; uma falha de energia a abandonou com os sistemas meio ligados.
PALAVRAS-CHAVE: concreto frio, luz de função, abandono com causa.
ESTILO: dominante industrial-brutalista; secundário laboratório (limpo, ciano) e pós-apocalíptico (musgo e ferrugem) só em manchas.
```

## 1. Materiais (60-30-10, todos os IDs conferidos em `blocos_validos.txt`)
| Papel | Blocos (misturados por peso, nenhum > 70%) |
|---|---|
| **60% Concreto/pedra** (paredes, pisos, tetos) | `gray_concrete`, `light_gray_concrete`, `polished_andesite`, `stone_bricks` (+ `cracked_stone_bricks`), `smooth_stone`, `deepslate_tiles` no piso |
| **30% Estrutura e metal** (pilares, vigas, passarelas, portas, tubos) | `iron_block`, `smooth_basalt`, `polished_deepslate`, `iron_bars`, `iron_trapdoor`, `iron_door`, `weathered_copper`/`oxidized_copper` (tubos), `iron_chain` |
| **10% Acento** (luz e sinal) | ciano, âmbar, vermelho, verde-lima do código de cor (`01_SINTESE_REFERENCIAS.md`) |
| Decadência (manchas) | `cracked_*`, `mossy_stone_bricks`, `moss_block`/`moss_carpet`, `black_concrete` (fuligem), `web` (teia) |
| Vidro | `gray_stained_glass`, `light_blue_stained_glass`, `cyan_stained_glass`, `tinted_glass` (+ painéis) |
Observações de ID: luz escondida é `light_block_<n>` (não `light_block`); teia é `web`; correntes são `iron_chain`.

## 2. Regras de estrutura
- **Parede com 3 camadas**: zócalo (1 a 1,5 de pedra escura) + painel principal + faixa superior (viga/cabos/dutos); pilares a cada 4 a 8; **espessura 2** nas paredes externas de setor.
- **Cantos**: pilar vertical contínuo (E-23). **Piso** com faixas de sinalização (linha amarela/cinza) e juntas, nunca um único bloco liso. **Teto técnico**: vigas + bandejas de cabos + dutos (`iron_bars`, `weathered_copper`) com luminárias; nada de laje lisa.
- **Pé-direito**: sala 4 a 5; corredor 4; hall/átrio 8 a 10; câmara criogênica 6 a 7. Porta 2x3 com verga; dupla 4x3.
- Cada sala: função, 2 entradas, circulação (faixa central livre), hierarquia visual (1 ponto focal) e detalhes.

## 3. Planta geral v0 (81 x 81, grade 3x3 de células 27x27, norte em cima)
```
x:   0          27          54          81
z0   +-----------+-----------+-----------+
     | LABORAT.  | RECEPCAO  |  TI /     |
     | descontam.| SEGURANCA |  SERVIDOR |   NO = laboratórios (ciano)
     | (ciano)   | spawn     |  (ciano)  |   N  = recepção e segurança (branco)
z27  +-----------+-----------+-----------+   NE = TI: salas de computadores (ciano)
     | CAMARA    |  ATRIO    | CONTROLE  |   O  = câmara criogênica / pods (ciano + vermelho)
     | CRIOGENICA|  CENTRAL  | + SAIDA B |   L  = sala de controle + saída B
     | (pods)    |  2 niveis | (verde)   |   C  = átrio central 27x27, mezanino
z54  +-----------+-----------+-----------+   SO = máquinas e geradores (âmbar)
     | MAQUINAS  |  CARGA +  | ARMAZEM   |   S  = área de carga + saída A
     | GERADORES |  SAIDA A  | ESTOQUE   |   SE = armazém (âmbar)
z81  +-----------+-----------+-----------+
```
- **Circulação**: anel de corredores de 4 de largura em volta do átrio (loop de perseguição) + 4 ligações radiais; cada setor tem 2 portas para o anel e 1 passagem para o setor vizinho (cruzamentos em 4 direções no anel).
- **Mezanino** só no átrio e no armazém (passarela de barras com 2 escadas cada), para vista longa quebrada por pilares.
- **Objetivos (posições-alvo, quantidades pendentes)**: computadores nas salas de TI, laboratórios, máquinas e armazém (nunca todos no mesmo setor); pods na câmara criogênica **e** 2 a 3 isolados nos corredores externos; saídas A (sul) e B (leste), longe uma da outra.
- **Linha de visão**: nenhum corredor reto com mais de 20 blocos sem pilar, curva ou ilha de adereços.
- **Âncoras** a exportar (arquivo JSON/JS gerado): spawns das presas (recepção), spawn do monstro (átrio), cada computador, cada pod, cada saída e os pontos de interação.

## 4. Biblioteca modular (módulos documentados em `projetos/hunter_instalacao/modulos.py`)
Parede painel, pilar, viga, piso, teto técnico, bandeja de cabos, duto, luminária linear, porta industrial dupla, janela de observação 2x2, guarda-corpo, escada reta, e o kit de adereços da síntese (terminal, arquivo, estante, caixote, tambor, pod, barreira, mesa, válvula, rack). Cada função: dimensões, materiais, orientação, restrições e registro de ocupação.

## 5. Primeiro ambiente (protótipo): **Sala de Computadores A** (setor TI)
Escolhida porque é o objetivo central do jogo e reúne tudo: estrutura, mobiliário técnico, luz de função, 2 entradas, cobertura baixa e pontos de interação. Se ficar bom, os módulos servem aos outros setores.
- Caixa 19 x 13 interna, pé-direito 5; duas portas industriais em paredes diferentes (oeste e sul), objetivo no lado oposto a uma delas.
- 4 estações de computador (terminais) em ilhas com 3 blocos livres entre elas; fileira de racks na parede norte com bandeja de cabos; 1 mesa com monitor e arquivo; barreira listrada e 2 caixotes como cobertura baixa; janela de observação 2x2 para o corredor.
- Luz ciano em barras a cada 5 blocos, com 1 barra falhando; vermelho só no painel da porta; decadência: cantos rachados, mancha de umidade com causa (cano de cobre oxidado que vaza), teia, uma luminária caída.
- Passa por: `Ocupacao` (nada fundido), `validar()` sem peça solta, `auditoria_geral` TOTAL 0, teste de passagem (caminho entre as duas portas e até cada terminal), renders (4 vistas, pôr do sol, noite, e fotos como jogador com `camera.olhos` da porta).

## 6. Pendências que dependem de você
1. Valores do FTF (computadores, pods, saídas, tempos) e o tamanho final do mapa.
2. Posso trocar a floresta por esta instalação (mantendo a floresta como opção futura)?
3. Referências reais (fotos, prints do FTF ou de salas) valem mais que as pranchas.
4. Aprovar a planta v0 antes de eu expandir além do protótipo.
