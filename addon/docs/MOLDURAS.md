# Molduras da VULPUS (moldura nativa + pele)

## Como funciona
A moldura é a **do próprio jogo** (`minecraft:frame`): ela guarda e desenha o item, gira ao clicar, solta o que tem dentro e tem a seleção, o funil e o comparador de sempre. A loja continua vendendo os mesmos itens (`vulpus:moldura_<estilo>`). **Ao colocar**, o bloco vira a moldura nativa e ganha por cima uma **pele**: uma entidade fina (`vulpus:moldura_pele_<face>`, uma por face) com a borda e o fundo no tema da bandeira.

- **Invisível:** vira `minecraft:glow_frame`, que o resource pack esconde no servidor inteiro (`vulpus_rp/blocks.json`); o item continua aparecendo. A entidade-marcador (pele 0, transparente) só diz ao script que a moldura é da VULPUS.
- **Quebrar:** a pele some e o item do jogo vira o item da VULPUS (`trocarDrop`). A moldura comum do jogo (sem pele) nunca é tocada.
- **Varredura (a cada 5 s):** pele sem moldura (explosão, pistão, comando) é removida; moldura antiga é convertida.
- **Áreas protegidas** (spawn, lobby, terreno de clã): valem também para as molduras nativas.
- **Moldura antiga** (bloco `vulpus:moldura_*` com a entidade de exibição): converte quando alguém clica nela ou quando a varredura a encontra, e o item que estava dentro é solto.

## Arquivos
- `scripts/sistemas/molduras.js` (eventos) e `scripts/core/moldura_nativa.js` (regras puras).
- `tools/gerar_molduras_nativas.py` gera as entidades, a geometria das 6 faces, as 13 peles + o marcador e o `blocks.json`.
- `tools/gerar_molduras.py` continua gerando os blocos/itens antigos (precisam existir: molduras já colocadas e itens já comprados).

## Medidas (em pixels, do centro do bloco)
Fundo da moldura nativa 0,55 px para dentro da face (0,65 no teto), madeira com ~1 px; a pele tem anel de 12,1 px (cobre a madeira), fundo de 10 x 10 px a 0,02 de espessura. Uma geometria por face, já virada: sem rotação de entidade.

## Limites
- **Soco em moldura nativa** tira o item (comportamento do jogo) e não dá para cancelar por script.
- A moldura **brilhante comum** do jogo também fica invisível para todos (é o que o `blocks.json` faz).
- O alinhamento da pele sobre a madeira nativa foi calculado a partir de medidas do jogo; precisa de uma olhada no jogo (se aparecer uma linha de madeira, ajuste `ANEL_FRENTE`/`FORA`/`LARG` em `gerar_molduras_nativas.py` e rode de novo).
