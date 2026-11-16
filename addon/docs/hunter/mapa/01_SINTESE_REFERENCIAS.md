# Síntese das 200 referências (Fase A/B)

As tabelas completas por imagem (`Ref | Categoria | Elemento | Aplicação no Hunter`) estão nos 10 arquivos de `refs/` (1.320 linhas). Aviso do relatório de auditoria: as pranchas são a mesma sala com adereços e cor diferentes; o que vem **só do título** está marcado como interpretação nesses arquivos. Esta síntese guarda o que se repete e vira técnica.

## 1. Código de cor da luz (decisão para o mapa)
Os relatórios propõem códigos parecidos; fixei um só para o mapa inteiro, coerente com o Arcade do Hunter (verde-escuro e vermelho):
| Cor | Material de luz | Significa | Onde |
|---|---|---|---|
| Branco-frio | `sea_lantern` atrás de `light_gray_stained_glass`, `redstone_lamp` | serviço neutro, circulação | corredores, hub |
| Ciano | `sea_lantern` + `cyan_stained_glass`, `light_block_10` atrás de laje | tecnologia, **computadores**, servidores, **pods e resgate** | setor TI, laboratórios, câmara |
| Âmbar | `shroomlight`, `glowstone` baixo | trabalho, oficina, depósito, geradores | máquinas, armazém |
| Vermelho | `red_nether_bricks` + `red_stained_glass`, `redstone_lamp` | emergência, perigo, **saída ainda fechada**, zona restrita | luzes de emergência, câmara de contenção |
| Verde-lima | `lime_stained_glass` + `sea_lantern` | **saída aberta** | portas de saída |
Regra comum: luz em barras a cada 4 a 6 blocos; pisos escuros; trechos com lâmpada falhando (lacuna de 6 a 8) em 1 de cada 3 corredores; nunca abaixo de luz 4; `light_block_<n>` escondido onde precisa subir o nível.

## 2. Ergonomia de perseguição (regras de jogabilidade)
1. **Faixa central livre** de 2 a 3 blocos; adereços em **ilhas** nas laterais. Adereço de 1 bloco é puxável/pulável (cobertura baixa), de 2 é parede.
2. **Corredor** 4 de largura (5 em rota de perseguição), pé-direito 4 (6 a 8 em hall); estreito (2 a 3) só pontual e sempre com saída lateral.
3. **Quebrar a linha de visão** a cada 12 a 20 blocos (pilar, cluster de adereços, curva, desnível de 1 bloco).
4. **Aberturas em pares ou trios**, cada uma com silhueta própria (porta alta, porta larga, janela, passagem de agachar) para decidir rápido.
5. **Toda sala com 2 saídas** em lados diferentes; setor cego, nicho e sala lateral nunca são becos fechados.
6. **Objetos no meio de uma rota** deixam anel livre de 2 blocos (E-15). Nada de meio-bloco onde se possa ficar em pé em ponto de interação (E-40).
7. **Objetivo reconhecível de longe**: painel de 3 luzes + pod/visor com moldura de cor + fileira de luminárias da mesma cor, isolado no centro com espaço em volta; o objetivo no lado oposto a uma das entradas.
8. **Estação de resgate**: painel alto com visor e zona livre 3x3 na frente, em ciano (contrasta com os pods de preso, vermelhos).
9. **Saída**: a abertura mais alta e larga, no ponto de fuga do corredor, com luz convergente e contraluz; zona final com pé-direito 6 e piso livre ≥ 8x6.
10. **Passarela/mezanino**: guarda-corpo de barras, 2 acessos, vista longa quebrada por pilares.

## 3. Kit de adereços → módulos de Minecraft (a construir em `modulos.py`)
| Adereço (prancha) | Módulo | Dimensões (L x P x A) | Blocos-base (IDs conferidos) |
|---|---|---|---|
| Painel de 3 luzes | `terminal` | 1x1x2 | `lodestone`/`smooth_stone` + `observer` ou botões + `redstone_lamp`; luz da cor da zona |
| Gaveteiro/arquivo | `arquivo` | 1x1x2 | `barrel` (de lado) + `iron_trapdoor` + `stone_button` |
| Estante de 3 níveis | `estante` | 3x1x2 | `iron_bars`, `polished_andesite_slab`, `barrel`/`composter` nas prateleiras |
| Caixote / caixa grande | `caixote` | 1x1x1 a 2x2x2 | `barrel`, `stripped_oak_log`, `smoker` (dá cor), `chest` fechado |
| Tambor / pod | `tambor`, `pod` | 1x1x2; pod 2x2x3 | `smooth_basalt`/`iron_block` + `iron_trapdoor`; pod: vidro + moldura de cor |
| Barreira listrada | `barreira` | 3x1x1 | `yellow_concrete` + `black_concrete` alternados, em laje |
| Mesa com monitor | `mesa` | 3x1x2 | `smooth_stone_slab` + `polished_andesite_stairs` + `lectern` |
| Haste com volante | `valvula` | 1x1x2 | `iron_bars`, `iron_trapdoor` aberto |
| Rack de servidor (título) | `rack` | 1x1x3 | `blast_furnace` + `iron_bars` + `redstone_lamp` |
Regra de módulo: cada um tem corpo cinza e **um detalhe na cor da luz da sala** (puxador, botão, faixa).

## 4. Decadência com causa (do relatório 15-16 e do Build Skill `materiais/envelhecimento`)
Proporção por superfície: ~60% limpo, 25% rachado (`cracked_*`), 15% musgo/umidade, em **manchas nos cantos e junções**, nunca uniforme. Cada sinal tem origem visível: cano ou válvula → mancha e poça rasa; janela quebrada ou teto aberto → vegetação localizada e entulho; fogo → fuligem (`black_concrete`, `basalt`). Vidro quebrado: 3 tons de vidro com 20 a 40% dos painéis ausentes e moldura intacta. Entulho de lajes/escadas com no máximo 2 de altura e **sem fechar passagem** (E-43). Sem água, fogo nem lava reais.

## 5. Aberturas, escadas e tubulações (regras técnicas)
- Porta industrial: 2x3 (dupla 4x3) com moldura mais clara; porta de verdade tem 2 de altura livre + verga; porta falsa é identificável.
- Escada: 1 degrau por bloco de altura; 3 a 4 de cabeça livre; patamar 3x3 a cada 6 a 8 degraus; rampa de laje 1:2 só como rota alternativa. Teste obrigatório de degraus e cabeça livre (E-29).
- Dutos de teto com base a 4 (3 livres); duto largo cruzando sala só com 2 passagens; canaleta de piso rente com `trapdoor`.
