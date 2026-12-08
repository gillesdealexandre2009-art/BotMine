# THE THREE CROWNS: análise e plano (08/12/2026)

Só análise e modelos. Nenhum código do projeto foi alterado.

## Arquivos desta pasta

| Arquivo | O que é |
| --- | --- |
| `the_three_crowns.png` | As três coroas (versão exposição) em 3D, com o cenário de cada dimensão |
| `the_three_crowns_no_jogo.png` | Jogador com a coroa vestível, nome em cima da cabeça e linhas do chat |
| `the_three_crowns_vistas.png` | Frente, 3/4, lado, trás, cima e silhuetas sem cor |
| `modelos/*.geo.json` | Geometry Bedrock de cada coroa, em duas versões: `exposicao` (site) e `vestivel` (jogo) |
| `modelos/coroa_*.png` | Paleta de cada coroa (textura 16x16, um pixel por cor) |
| `coroas_modelo.py` | Os modelos como caixas, o exportador e a versão vestível |
| `coroas_render.py`, `coroas_jogador.py` | Os renderizadores 3D das imagens |

## Regra nova: matar o rei rouba metade do tempo dele

- Quando um jogador mata o rei de uma dimensão, metade do tempo acumulado do rei **naquela dimensão** passa para quem matou (na mesma dimensão).
- Um golpe pode derrubar o rei: rei com 100h e desafiante com 60h viram 50h e 110h, e o trono troca na hora.
- Precisa estar claro em quatro lugares: no site (faixa "Mate um rei e roube metade do tempo dele", já está na imagem), no anúncio de coroação, no `/king status` e no cargo do Discord.
- Pontos que precisam de decisão antes de programar:
  1. Vale só se a morte for na dimensão que o rei governa? (recomendo que sim)
  2. Quem fez a morte precisa ter tempo mínimo na dimensão? (recomendo uns 30 min, contra conta nova só para roubar)
  3. Limite contra combinação entre amigos: o mesmo par só rouba uma vez por X horas (recomendo 6h) e o rei não pode perder tempo mais de N vezes por dia.
  4. Morte para mob, lava ou queda não conta; só golpe de jogador (ou projétil dele).
  5. O registro histórico guarda cada roubo (quem, quando, quanto).

## Auditoria (o que já existe)

- **Script API:** o BP usa `@minecraft/server` 2.10.0 e `@minecraft/server-ui` 2.2.0 (`addon/vulpus_bp/manifest.json`). Falta confirmar na Fase 1 quais eventos de dano e morte e quais propriedades de dimensão e jogador existem nessa versão.
- **Chat:** a linha é montada em `vulpus_chat_bp/scripts/formato.js` com glifos do resource pack (`` a ``: rank, cargos). O prefixo do rei entra aqui como um glifo novo, sem mexer nos selos de staff.
- **Coroa no jogador:** o RP já tem attachables e geometries de armaduras e armas. O problema é que attachable precisa de um item equipado e a cabeça já é o capacete. Opções: (a) entidade cosmética que segue a cabeça (mais leve de configurar, mas treme com latência) ou (b) item cosmético no slot de cabeça (limpo, mas disputa com capacete). Escolha na Fase 1 depois de testar no servidor.
- **Fonte da verdade:** o bot (SQLite no Railway) e a ponte Minecraft-Discord (`cogs_minecraft/ponte.py`) já existem. Recomendo o addon medir o tempo e mandar pelo bot, e o bot guardar tempo, reis e histórico. Site, Discord e jogo leem do bot.
- **Site:** SiteMine é estático e já tem `data/` e `js/comum.js`. A seção nova entra como página própria, sem mexer no resto.
- **Skins:** é o ponto mais incerto. O Script API não entrega a skin do jogador e os serviços de skin comuns são do Java. Para Bedrock é preciso uma fonte própria (por exemplo, o jogador vincular uma skin ou a conta Java). Sem skin disponível o site mostra a silhueta com o nome. Preciso que você decida.

## Refinamentos aplicados nas coroas (feedback)

- **Verdant:** esmeralda lapidada em facetas, folhas pequenas penduradas, ouro mais fino (filigrana e fio de ouro) e fios de raiz que abraçam a cabeça.
- **Infernal:** rubi central maior, rachaduras incandescentes nas pontas, faixa contínua que une base e pontas e brasas em órbita.
- **Void:** halo mantido, fragmentos em várias alturas, moldura lavanda na pedra e cacos deslocados em volta dela, como uma distorção.
- **Versão vestível:** pontas e fragmentos mais baixos (fator 0,62), a base encaixa no alto da cabeça e o rubi, a esmeralda e a pedra do vazio ficam iguais.

## Atualização (08/12, tarde)

- **Imagem no jogo:** agora usa as skins reais de `Downloads/SKINS` (Dream, Technoblade, Wemmbu), em pose de caminhada, com tag de time imaginária ([LEAF], [PIGS], [NOVA]). A coroa vestível fica mais alta, pousada em cima da cabeça.
- **Coroa do End:** refeita mais agressiva: garras curvas com farpas e pontas soltas, presas na faixa e um olho do vazio (íris magenta e pupila em fenda) no lugar da gema.
- **Placar:** o rei de cada dimensão já tem placar no canal de placares (v1.48.6). Conta o tempo por dimensão a partir do addon BP 0.3.171, ainda não enviado ao servidor; até lá mostra "trono vazio".

## Limites conhecidos dos modelos

- Prévia feita por um renderizador próprio, sem textura do jogo: o resultado dentro do Minecraft pode diferir (sombreamento, brilho).
- O brilho (emissivo) não vai na paleta: precisa de uma segunda textura ou material emissivo no RP.
- As rotações compostas viraram ossos aninhados (270, 305 e 182 ossos). Funciona, mas é pesado para animar: antes de ir ao jogo vale consolidar as peças.
- A orientação esquerda-direita do geometry (eixo X do Bedrock) não foi conferida no jogo.
- As animações (folhas, brasas, fragmentos em órbita, pulso das pedras) ainda não existem; os fragmentos orbitais estão no osso `orbita` para isso.

## Próximos passos sugeridos

1. Você escolhe os pontos da regra de roubo e a fonte de skins.
2. Fase 1 (auditoria no servidor): eventos do Script API, testar entidade x item cosmético.
3. Fases 2 a 6 do seu plano, na ordem: motor, jogo, Discord, site, testes.
