# Addon Vulpus: estado da obra (passagem de bastão)

> **Fase 2 (0.2.0) pronta fora do jogo.** Especificação em [`docs/spec/03_spec_fase2.md`](spec/03_spec_fase2.md): glyphs, tema Black, níveis e ranks, scoreboard lateral, leilão e o pack "Vulpus Chat". A seção "Fase 2" logo abaixo é a situação atual; o resto do arquivo é da fase 1 e continua valendo.

## Spleef na torre: situação em 2026-10-04

Pedido do dono (requisitos em [`docs/workflow_spleef.js`](workflow_spleef.js)): spleef na torre redonda da ilha de minigames (piso de 13 blocos, 4 camadas de `minecraft:snow`), tudo configurável no jogo. Explicação para o dono no `README.md` ("Spleef (minigame da torre)").

| Frente | Arquivos | Situação |
|---|---|---|
| Arena (centro + raio, camadas, salvar, reset, ticking area) | `sistemas/spleef_arena.js` (novo) | **pronto** |
| Fila, partida, eliminação, prêmios, ranking, placar, eventos | `sistemas/spleef.js`, `textos/spleef.js` (novos) | **pronto** |
| Painel da staff e `/vulpus:spleef [ação]` | `sistemas/spleef_staff.js` (novo) | **pronto** |
| Integração (mínima) | `main.js`, `config.js` (14 chaves `spleef*`, ícones, sons), `staff.js` + `textos/staff.js` (botão "Minigames (Spleef)"), `hud.js` + `textos/hud.js` (campo opcional `minigame`), `textos/regras.js`; seção "Minigames" no menu Caudas via `adicionarSecaoCaudas` | **pronto** |
| Placar flutuante | `vulpus_bp/entities/texto.json`; RP `entity/texto.entity.json`, `models/entity/texto.geo.json` (sem cubos), `render_controllers/texto.render_controllers.json`, `texts/*.lang` | **pronto** (BDS conferiu) |
| Teste | `C:/Users/gille/vt/mock/teste_spleef.mjs` (novo, 139 checagens) | **0 falhas** |
| Teste no jogo (cliente) | README: "Teste rápido" item 14 e checklist item 17 | **pendente: o dono** |

**Como funciona (resumo técnico)**
- **Arena:** `vulpus:spleef:arena` (`d`, `cx`, `cz`, `cy`, `raio`, `tipos`, `camadas` de cima para baixo, `blocos`, `salvo` = assinatura, `lobby`, `saida`, `topo`, `placar`). Bloco conta como da camada com `dx²+dz² <= (raio+0,5)²` (raio 6 = 13 em linha reta e 9 na diagonal). "Marcar centro" mede a neve nas 4 direções na camada sob os pés (até 16 abaixo), recentra pelo meio e detecta as camadas (amostra 5 pontos em ±64 e conta o círculo onde achou; vale com ≥ 50% coberto; até 8). Zona protegida: raio + 2,5 e da camada mais baixa - 6 à mais alta + 6.
- **Estado salvo:** uma estrutura do mundo por camada (`vulpus:spleef_c<i>`, quadrado 2r+1 x 1 x 2r+1). O reset lê `getBlockPermutation` de cada célula do círculo e só escreve onde o salvo é ar ou bloco de camada e o mundo está diferente (uma camada por tick; espera o chunk por até 60 s com a ticking area `vulpus_spleef`). Mudar centro/raio/camadas/blocos invalida a assinatura (o painel pede salvar de novo). Reset que falha deixa a arena "não pronta" até a staff repor.
- **Fases:** livre → contagem → preparando (teleporte em círculo, 3-2-1) → jogando → fim (comemoração 3 s) → resetando → livre. O loop de 4 ticks só existe com fila ou partida; a área de espera é olhada a cada 20 ticks (uma consulta `getPlayers` com raio 2,5).
- **Partida aberta** em `vulpus:spleef:partida` (`jogadores`, `vivos`); no `worldLoad`, se existir, encerra sem prêmios, tira quem está online, marca os offline em `vulpus:spleef:pendentes` e repõe a neve. Todo spawn/renascimento recolhe itens do Spleef (marca no lore) de quem não está jogando; pendente que volta dentro da zona vai para a saída.
- **Eliminação:** dimensão, criativo/espectador, `y < camada mais baixa - 0,5`, distância > raio + 1,5, mais de 12 acima do topo, lava nos pés, ou **em pé (isOnGround) num bloco fora do círculo** (parede, parapeito); morte, saída, desistência. Caíram todos no mesmo passo = empate entre eles.
- **Proteções:** `beforeEvents.playerBreakBlock` (neve da camada vira ar pelo script, sem drop; resto cancelado; staff no criativo fora da partida pode), `playerInteractWithBlock` (itens que constroem/mudam na zona; quem joga só bola e comida), `playerInteractWithEntity` (quem joga), `itemUse` (quem joga: só a bola do Spleef e comida), `entityHurt` (quem joga não leva dano; bola de outro jogador da partida = dano 0, empurra), `explosion` (tira os blocos da zona). `registrarBloqueioTeleporte` barra os teleportes do addon de quem joga; teleporte pendente é cancelado na largada. Invasor (sobrevivência/aventura) dentro do cilindro vai para a espera; antes do reset a arena é esvaziada.
- **Prêmios:** "jogou de verdade" = 20 s em pé depois do VAI ou 3 blocos; a partida vale com ≥ 2 assim. Vitória/participação/XP só em partida que vale, para quem jogou de verdade e dentro de `spleefPremiosDia` (dia de Brasília). Estatísticas em `vulpus:spleef:j:<id>` (`v`, `p`, `s`, `m`, `b`, `dia`, `pd`); recordes em `vulpus:spleef:recordes`.

**Decisões**
- **Entrada no menu:** seção "Minigames" no menu de **Caudas** (o Hub tem os 10 slots ocupados e o prêmio é em Caudas; mesma solução da Caçada). Staff: botão "Minigames (Spleef)" no painel, com o submenu Minigames (outros minigames entram ali).
- **Um comando só** (`/vulpus:spleef [ação]`, 1 parâmetro) para jogador e staff; as ações de staff conferem a permissão dentro.
- **Configurações do Spleef** ficam no próprio painel do Spleef (não nos 6 grupos de Staff > Configurações), com faixas próprias; ferramenta numa lista de pás.
- **Bolas de neve sem trava** de inventário (só a pá trava): não há certeza de que item travado ainda pode ser arremessado; bola perdida é só uma bola de neve comum com nome.
- **Quebra por script** (bater com a pá: `afterEvents.entityHitBlock`; bola: `projectileHitBlock`), não pela quebra do jogo, para ser instantânea e não dropar bolas.
- Sem glyph novo (usa o troféu `\uE234`).

**Testes antigos mudados de propósito** (cópias em `*.mjs.antes_spleef`): `teste.mjs`, `teste_clas.mjs`, `teste_dono.mjs` e `teste_fumaca.mjs` esperavam 38 comandos; agora 39 (`/vulpus:spleef`). `mock/mc_server.mjs` ganhou `EntityDamageCause`, `EnchantmentType` e os sinais `afterEvents.entityHitBlock`/`projectileHitBlock` (cópia em `mc_server.mjs.antes_spleef`). O `teste_spleef.mjs` troca o `structureManager` do mock por um que guarda o quadrado inteiro.

**Checagens (2026-10-04)**

| Checagem | Resultado |
|---|---|
| `npm run check` (BP e chat) | 0 erros |
| `node --check` nos `.js` do BP e do chat | 69 de 69 ok |
| `python tools/gerar_glyphs.py` e `gerar_texturas.py` | nenhum PNG versionado mudou |
| `python tools/verificar_ui.py` | 4 arquivos, 144 controles, 124 texturas, 0 erros, 0 avisos |
| `python tools/build.py` | 0 erros; 45 JSON; `Vulpus.mcaddon` 401 KB |
| `mock/teste_spleef.mjs` | 139 ok, 0 falhas |
| `mock/teste.mjs`, `teste_clas.mjs`, `teste_clas_adv.mjs`, `teste_dono.mjs`, `teste_ctf.mjs`, `teste_cacada.mjs`, `teste_efeitos.mjs`, `teste_fase2.mjs`, `teste_fumaca.mjs`, `mock_leilao/teste*.mjs` | 0 falhas |
| BDS 1.26.52.3 (VulpusTeste) | sem erro de script (só o aviso conhecido do alias `hud`); `help spleef` → `/spleef [acao: string]`; sonda temporária (só na cópia do BDS, já removida): ticking area carregou, raio 4 medido e recentrado, 2 camadas detectadas (69 blocos cada), estado salvo (`vulpus:spleef_c0/c1`), reset repôs os 2 blocos de neve quebrados e **não** refez a parede nem o canto do quadrado; pá com `minecraft:efficiency` 5, `lockMode` e `keepOnDeath` ok; `minecraft:is_food` no pão e no biscoito; `vulpus:texto` criado com nome de 2 linhas; `summon vulpus:texto` ok; tudo limpo depois; `reload` sem erro; servidor parado |
| `instalar_dev.py --mundo "Testes Claude" --chat` | copiado; packs já ativos |

**O que só o cliente confirma:** a batida da pá no modo aventura, o placar flutuante (várias linhas, sem caixa, sem modelo), a bola de neve empurrando sem dano, a sensação da quebra instantânea com lag no celular e se o raio detectado bate com a torre do dono (esperado 6; se a neve encostar na parede, ajustar à mão).

## Caçada: o bug do "matou e não deu em nada" e os estilos Kitsune da bandeira (2026-10-04, noite)

**Bug da Caçada (relato do dono: havia recompensa, mataram e nada aconteceu, sem mensagem visível).** Causas encontradas em `sistemas/cacada.js`:
1. **Só valia o golpe final exato.** Morte por fogo (Aspecto Flamejante, flecha de fogo), queda ou lava depois de um empurrão, TNT ou lobo domesticado chegava sem jogador no `damageSource`, e a morte era tratada como "monstro/ambiente": **não pagava e não avisava ninguém**. Agora `matadorDe` usa `jogadorPor` (Player, dono do bicho domesticado via `tamedToPlayer`, dono do projétil) e, sem jogador no golpe final, o **último jogador que feriu a vítima nos últimos 10 s** (`afterEvents.entityHurt`), a não ser que um monstro tenha dado o golpe final.
2. **Retorno invisível ou errado.** A recusa era só uma linha vermelha no chat de quem matou; a vítima e a staff não ficavam sabendo. E a mensagem da vida mínima prometia "volta a valer em X" contando da morte anterior, mas a morte recusada zera a conta: quem tentava de novo no tempo prometido levava outra recusa (o dono testando morre várias vezes e cai sempre nisso). Agora: motivo no chat **e** na actionbar para quem matou (com o tempo certo), "Sua cabeça continua valendo X: <motivo>. Nos próximos 5 min ela não paga." para a vítima **ao renascer** (também em morte sem PvP), e linha `negou` no Log da Caçada da staff (motivo, matador, vítima, valor; repetida em 1 min vira uma linha só).
3. **Teste a dois nunca paga** (regra, não bug): quem pagou não caça; com duas pessoas, quem mata é sempre quem pagou. Agora o motivo aparece claro e o README explica (chame uma terceira conta; vida mínima 0 para testar sem esperar, já configurável).
4. **Id/nome:** a chave da cabeça por nome de offline é o mesmo id de `vulpus:j:<id>` (`player.id`), conferido em teste. Endurecido: com dois registros do mesmo nome, `acharPessoa` escolhe o de `ultimaVez` mais recente, e `trazerCabecaAntiga` passa a cabeça do id velho para o novo quando a conta volta com outro id (mundo copiado, dados refeitos). `cla_guerra`/`ctf` assinam o mesmo `entityDie`, mas cada assinante é independente e nenhum mexe na Caçada.

**Estilos Kitsune da bandeira.** 8 estilos (Nove Caudas, Sakura, Lunar, Espírito, Brasa, Aurora, Estelar, Sombra) para clãs em que alguém com o selo Kitsune e a permissão `editar` escolhe (Clã > Terreno e proteção > Estilo da bandeira; trancado com explicação para os outros). Mesma entidade `vulpus:bandeira` com a propriedade `vulpus:estilo` (0..8); textura própria 128x128 com o pano em 4 quadros (`uv_anim` num segundo render controller), orelhas, enfeite girando no topo, orbe (Espírito, Brasa, Estelar), caudas soltas (Nove Caudas), animação e aura de partículas (`cicloAura`, leve e com limite). Perdeu o selo: volta ao padrão (mesma regra do tema, `conferirTemaKitsune`). Detalhes em `docs/spec/04_spec_clas.md` §7; prévia `docs/previas/bandeiras.png`.

| Frente | Arquivos |
|---|---|
| Caçada | `sistemas/cacada.js`, `textos/cacada.js` |
| Estilos (dados, ação, menu) | `cla_dados.js` (`ESTILOS_BANDEIRA`, `estiloBandeira`, `estiloPor`), `cla_acoes.js` (`mudarEstiloBandeira`, `conferirTemaKitsune` limpa tema e estilo), `clas.js` (menu e checagem periódica), `textos/clas.js` |
| Estilos (entidade e aura) | `ctf.js` (`estiloDe`, propriedade, `AURAS`, `cicloAura`), BP `entities/bandeira.json`, RP `entity/`, `models/entity/bandeira.geo.json`, `animations/`, `render_controllers/` (novo `bandeira_kitsune`), `textures/vulpus/entidades/bandeira_k_*.png`, `textures/vulpus/ui/bandeira_<estilo>.png`, `tools/gerar_bandeira.py` |
| Build | `tools/build.py`: `animate` com `{nome: condição}` quebrava o `set` (erro de Python); agora aceita e também confere as propriedades lidas nas condições da client entity (2 mutações pegas: `Texture.k9` e `vulpus:estilo` sem `client_sync`) |
| Testes | `mock/teste_cacada.mjs` (142 → 173), `mock/teste_ctf.mjs` (108 → 147; cópia anterior em `teste_ctf.mjs.antes_estilos`) |

**Não mexi** em `main.js`, `config.js`, `staff.js` nem `hud.js` (spleef de outro agente em andamento). Os ícones dos estilos são caminhos de textura no próprio `clas.js` (`iconeEstilo`), sem entrada nova em `ICONES`.

**Checagens (2026-10-04, noite)**

| Checagem | Resultado |
|---|---|
| `npm run check` (BP e chat) | 0 erros |
| `node --check` nos `.js` do BP e do chat | 69 de 69 ok (inclui os arquivos do spleef em andamento) |
| `python tools/gerar_bandeira.py` | 30 PNGs (12 cores iguais; 8 estilos, 8 ícones, ícone e prévia) |
| `python tools/verificar_ui.py` | 0 erros, 0 avisos |
| `python tools/build.py` | 0 erros; 45 JSON; `Vulpus.mcaddon` 401 KB |
| `mock/teste_cacada.mjs` / `teste_ctf.mjs` | 173 ok / 147 ok, 0 falhas |
| `mock/teste.mjs`, `teste_clas.mjs`, `teste_clas_adv.mjs`, `teste_dono.mjs`, `teste_efeitos.mjs`, `teste_fase2.mjs`, `teste_fumaca.mjs`, `mock_leilao/teste*.mjs` | 0 falhas |
| BDS 1.26.52.3 (VulpusTeste) | sem erro de script nem de entidade (só o aviso conhecido do alias `hud`); `summon vulpus:bandeira` → "Object successfully summoned"; `reload` sem erro; sonda temporária (só na cópia do BDS, já removida, com a área de carregamento): `vulpus:estilo` 0..8 aceito e valendo no tick seguinte, 9 recusado (`ArgumentOutOfBoundsError`), as 8 partículas novas da aura sem erro; servidor parado |
| `instalar_dev.py --mundo "Testes Claude" --chat` | copiado; packs já ativos (levou junto o que havia do spleef no disco) |

**O que só o cliente confirma:** o `uv_anim` trocando os quadros do pano (se não funcionar, o pano fica no primeiro quadro), o plano do enfeite visto dos dois lados, as orelhas e a orbe no lugar, o peso da aura no celular; na Caçada, que o `entityHurt` chega antes do `entityDie` com o mesmo atacante (o normal) e o `tamedToPlayer` do lobo.

## Caçada (recompensa por cabeças): situação em 2026-10-04

Pedido do dono: pôr recompensa na cabeça de alguém, que só vale se quem matar for de fora do clã da vítima (aliados também não contam), no menu Caudas sem mexer no Hub. Desenho em [`docs/spec/05_spec_cacada.md`](spec/05_spec_cacada.md); explicação para o dono no `README.md` ("Caçada").

| Frente | Arquivos | Situação |
|---|---|---|
| Regras, dados, menus e comandos | `sistemas/cacada.js`, `textos/cacada.js` (novos) | **pronto** |
| Integração (mínima, por ganchos) | `caudas.js` (`adicionarSecaoCaudas`), `identidade.js` (`registrarMarcaNome`), `hud.js` + `textos/hud.js` (linha "Sua cabeça vale"), `staff.js` + `textos/staff.js` (botão, grupo "Caçada", faixas), `textos/regras.js`, `config.js`, `main.js` | **pronto** |
| Glyph | `\uE236` CAVEIRA em `tools/gerar_glyphs.py`, `glyph_E2.png`, `glyphs.js`, prévia `docs/previas/glyphs.png` | **pronto** |
| Teste | `C:/Users/gille/vt/mock/teste_cacada.mjs` (novo, 142 checagens) | **0 falhas** |
| Teste no jogo (cliente) | README, "Teste rápido" item 13 e checklist item 16 | **pendente: o dono** |

**Decisões**
- **Taxa por fora:** quem põe 100 paga 110 (a taxa arredonda para cima e some); a cabeça vale 100 e o reembolso devolve 100.
- **Sem prazo:** a recompensa não expira (o `cacadaDuracaoDias` e o `expirar` saíram). Fica na cabeça até alguém caçar ou a staff tirar. O valor aparece em vermelho no chat (`[12] [14k] Nome » ...`) pelo objective `vulpus_recompensa`, escrito pelo pack principal e lido pelo pack do chat (0.2.3).
- **Pagadores em segredo** para o público (o mural mostra quantos); a staff vê os nomes. A vítima é avisada sem saber quem.
- **Vida mínima** conta da última morte de qualquer tipo (monstro, queda, PvP que não pagou), guardada no mundo (sobrevive a reinício).
- **Caçada fechada** (configuração): ninguém põe recompensa nova; as existentes continuam valendo, sendo caçadas e expirando.
- **Alvo offline:** vale (procurar pelo nome no menu ou `/vulpus:recompensa`, com o jogador como texto); precisa já ter entrado na toca.
- **Histórico curto** dos jogadores: só as caçadas; o log completo (pôs, caçou, expirou, staff tirou) fica com a staff.
- **Formulário velho / clique duplo:** cada fluxo de pôr tem um número por pessoa; só o mais novo confirma, e uma vez só. Grava a cabeça antes de cobrar; na coleta apaga antes de pagar.

**Testes antigos mudados de propósito** (cópias em `*.mjs.antes_cacada`): `teste.mjs`, `teste_clas.mjs`, `teste_dono.mjs` e `teste_fumaca.mjs` esperavam 35 comandos; agora 38 (`cacada`, `recompensa`, `tirarrecompensa`). Nada mais mudou neles; o `mc_server.mjs` não mudou.

**Checagens (2026-10-04)**

| Checagem | Resultado |
|---|---|
| `npm run check` (BP e chat) | 0 erros |
| `node --check` nos `.js` do BP e do chat | 65 de 65 ok |
| `python tools/gerar_glyphs.py` | 14 PNGs; `glyph_E2.png` e a prévia mudaram (a caveira nova) |
| `python tools/verificar_ui.py` | 4 arquivos, 144 controles, 120 texturas, 0 erros, 0 avisos |
| `python tools/build.py` | 0 erros; 41 JSON; `Vulpus.mcaddon` 301 KB |
| `mock/teste_cacada.mjs` | 142 ok, 0 falhas |
| `mock/teste.mjs`, `teste_clas.mjs`, `teste_clas_adv.mjs`, `teste_ctf.mjs`, `teste_dono.mjs`, `teste_efeitos.mjs`, `teste_fase2.mjs`, `teste_fumaca.mjs`, `mock_leilao/teste*.mjs` | 0 falhas |
| BDS 1.26.52.3 (VulpusTeste) | sem erro de script (só o aviso conhecido do alias `hud`); `help cacada`, `help recompensa` (`<jogador: string> <valor: int>`) e `help tirarrecompensa` ok; `reload` sem erro; servidor parado |
| `instalar_dev.py --mundo "Testes Claude" --chat` | copiado; packs já ativos |

**O que só o cliente confirma:** a caveira de 9x9 alinhada com o texto no nameTag de 3 linhas e na sidebar, e se o `owner` do projétil chega quando o jogo não preenche o `damagingEntity` (o normal é o próprio atirador vir no `damagingEntity`).

## Capture the Flag: situação em 2026-10-04

Pedido do dono: CTF integrado às guerras de clãs (bandeira obrigatória por base, todos sabem onde fica, captura +10, devolver +2, derrubar quem leva +3, modo evento com duração em minutos no Painel de Dono). Desenho em [`docs/spec/04_spec_clas.md`](spec/04_spec_clas.md) §7; explicação para o dono no `README.md` ("Capture the Flag").

| Frente | Arquivos | Situação |
|---|---|---|
| Regras e estado | `sistemas/ctf.js`, `sistemas/ctf_estado.js`, `textos/ctf.js` (novos) | **pronto** |
| Integração (mínima) | `cla_dados.js` (`bandeira`, `bandeiraMudou`, `problemaBandeira`), `cla_terreno.js` (`marcarBandeira`, `recargaBandeira`), `cla_guerra.js` (exigência, `g.ctf`, `aoMudarGuerra`, `capturas` no histórico), `core/teleporte.js` (`registrarBloqueioTeleporte`), `core/efeitos.js` (exporta `emitir`/`anel`/`nuvem`), `clas.js`, `textos/clas.js`, `hud.js`, `textos/hud.js`, `dono.js`, `dono_acoes.js`, `textos/dono.js`, `config.js`, `staff.js`, `textos/staff.js`, `main.js` | **pronto** |
| Entidade e visual | `vulpus_bp/entities/bandeira.json`; RP `entity/`, `models/entity/`, `animations/`, `render_controllers/`, `textures/vulpus/entidades/` (12 cores), `ui/bandeira.png`, `texts/*.lang`; `tools/gerar_bandeira.py`; prévia `docs/previas/bandeiras.png` | **pronto** (BDS valida o BP; RP conferido pelo `build.py`) |
| Build | `tools/build.py`: `conferir_entidades` (client entity x BP, texturas, geometria, animações, render controllers, `Texture./Geometry./Material.`, `query.property` com `client_sync`, ossos) e o nome da entidade nos `.lang` | **pronto** (6 mutações pegas) |
| Teste | `C:/Users/gille/vt/mock/teste_ctf.mjs` (novo, 108 checagens) | **0 falhas** |
| Teste no jogo (cliente) | README, checklist item 15 e o roteiro de bandeiras no "Teste rápido" (item 11) | **pendente: o dono** |

**Decisões**
- **Guerra forçada sem bandeira:** fica sem CTF (só abates) e o dono é avisado ("sem bandeiras: falta pedestal num dos times"). Mais simples que o dono posicionar a bandeira.
- **Bandeira sempre de pé:** a entidade fica no pedestal também fora de guerra (marco visual da base); o feixe, o fantasma e o toque só existem com guerra ativa de bandeiras.
- **Pedestais copiados no começo da guerra** (`g.ctf.a/b.pos`): mexer no nível ou na base durante a guerra não move a bandeira dela.
- **Cor do pano:** uma textura por cor (12, geradas por script) escolhida no render controller pela propriedade `vulpus:cor`; o tema Kitsune usa a cor sólida do clã. Tamanho pequeno por evento (`minecraft:scale` 0,45 num component group), sem molang de escala.
- **"Brilho":** não existe efeito glowing no Bedrock (conferido nos efeitos da 1.26): anel de chamas na cor da bandeira + a bandeira pequena acima da cabeça. **Elytra:** a API estável não corta o planeio; a elytra sai do peito para o inventário (sem espaço, não pega; vestiu de novo sem espaço, cai). Fogos, pérola e fruta do coro cancelados no `beforeEvents.itemUse`.
- **Teleporte de fora do addon** (comando, pérola lançada antes de pegar): salto de mais de 16 blocos entre duas conferências derruba a bandeira onde a pessoa estava.
- Os +3 de derrubar quem leva são por evento (sem o anti-farm); o +1 do abate continua com o anti-farm. Para pegar, devolver e capturar vale a regra dos abates: só quem já era do clã na declaração.
- 2 min de recarga e 30 s de volta sozinha são constantes em `ctf.js` (os pontos, a distância e a espera para mover estão em Configurações).

**Testes antigos mudados de propósito** (cópias em `*.mjs.antes_ctf`): `teste_clas.mjs`, `teste_clas_adv.mjs` e `teste_dono.mjs` marcam as bandeiras antes de declarar guerra normal (longe de onde os jogadores andam, para não pegar a bandeira sem querer) e conferem a recusa sem bandeira. Nada mais mudou neles. `mock/mc_server.mjs` ganhou `spawnEntity`/`getEntities`, entidade com tags, propriedades, `triggerEvent`, `teleport` e `nameTag`, `EquipmentSlot`, `equippable`/`health`/`addEffect`/`getHeadLocation` no jogador, `Block.isAir`/`isLiquid` e `afterEvents.playerDimensionChange` (cópia anterior em `mc_server.mjs.antes_ctf`).

**Checagens (2026-10-04)**

| Checagem | Resultado |
|---|---|
| `npm run check` (BP e chat) | 0 erros |
| `node --check` nos `.js` do BP e do chat | 63 de 63 ok |
| `python tools/gerar_glyphs.py` | 14 PNGs prontos, nenhum versionado alterado |
| `python tools/verificar_ui.py` | 4 arquivos, 144 controles, 118 texturas, 0 erros, 0 avisos |
| `python tools/build.py` | 0 erros; 41 JSON; `Vulpus.mcaddon` 287 KB |
| `mock/teste_ctf.mjs` | 108 ok, 0 falhas |
| `mock/teste.mjs`, `teste_clas.mjs`, `teste_clas_adv.mjs`, `teste_dono.mjs`, `teste_efeitos.mjs`, `teste_fase2.mjs`, `teste_fumaca.mjs`, `mock_leilao/teste*.mjs`, `chat_sim/teste.mjs` | 0 falhas |
| BDS 1.26.52.3 (VulpusTeste) | sem erro de script nem de entidade (só o aviso conhecido do alias `hud`); `summon vulpus:bandeira 0 -60 0` → "Object successfully summoned" (e a conferência removeu a sem dono em até 4 s); sonda temporária: `setProperty` (`vulpus:cor`, `vulpus:mini`), `triggerEvent` (`vulpus:mini`/`vulpus:normal`), `teleport`, `nameTag` e `remove` sem erro, propriedades valendo no tick seguinte; sonda e área de carregamento removidas; servidor parado |
| `instalar_dev.py --mundo "Testes Claude" --chat` | copiado; packs já ativos |

**O que só o cliente confirma:** o pano tremulando e a cor (UV por face com `uv_size` negativo no lado norte), a bandeira pequena seguindo a cabeça (teleporte todo tick: pode ficar um pouco atrás), o feixe visto de longe e o peso no celular.

## Painel de Dono: situação em 2026-10-04

Pedido do dono (beta test): painel separado do da staff para mexer à força em times (clãs) e guerras, com permissão de dono conferida no backend e log próprio. Explicação para o dono no `README.md` ("Painel de Dono").

| Frente | Arquivos | Situação |
|---|---|---|
| Permissão e log | `core/dono.js` (novo: `ehDono`, `reivindicarDono`, `adicionarDono`, `removerDono`, `registrarLogDono`, `logDono`), `config.js` (`DONOS` vazio, `ICONES.dono`) | **pronto** |
| Ações | `sistemas/dono_acoes.js` (novo; cada ação passa por `executar`: confere `ehDono` antes de tudo e loga ok/erro) | **pronto** |
| Painel e comando | `sistemas/dono.js` (novo: menus e `/vulpus:dono [ação] [a] [b] [c] [d]`), `textos/dono.js`, botão em `staff.js`, canto do Hub em `menu.js` (só dono que não é staff), `main.js` | **pronto** |
| Teste | `C:/Users/gille/vt/mock/teste_dono.mjs` (novo, 212 checagens) | **0 falhas** |
| Teste no jogo (cliente) | reivindicar, criar times, guerra forçada, finalizar | **pendente: o dono** |

**Dados novos:** `vulpus:donos` (`[{id, nome, t}]`, até 20) e `vulpus:dono:log` (`[{t, a, x, al, ok, m}]`, as últimas 200, cortado para caber em 28.000 caracteres). Guerra ganhou `forcada`; o histórico ganhou `id`, `forcada` e `porDono`; motivos novos `dono` e `cancelada`. Dados antigos continuam valendo (campos novos com padrão).

**Mudanças estruturais (mínimas) nos clãs e guerras**
- `cla_dados.js`: `dono: ""` = time sem líder (de propósito); `completarCla` aceita isso (até sem membros) e ninguém vira Líder; `novoCla(null, ...)` cria sem líder. Motivo: o modelo exigia exatamente um líder e descartava clã sem membros.
- `cla_acoes.js`: `limpar` exportado (mesma limpeza de nome); `acabarCla` não devolve o banco a ninguém se o time não tem líder (antes criaria um jogador `vulpus:j:` vazio).
- `cla_guerra.js`: `lerEstado`, `salvar`, `iniciar` e `terminar` exportados; `iniciar` não cobra baú de guerra forçada; `terminar` devolve se terminou (já era idempotente: a guerra sai da lista antes de pagar; o ciclo, os abates, a proteção e a sidebar leem só a lista).
- `clas.js` (fichas pública e da staff) e `textos/clas.js` (`SEM_LIDER`, motivos novos, "Vitória de X!" sem baú, "Sem vencedor" no cancelamento, histórico com "forçada" e "vencedor pelo dono").
- Usos de `cla.dono` conferidos: `sair`, `transferirLideranca`, `dissolver`, `definirCargoPerms`, menus de membro/permissões e a cabeça do líder (`cla_guerra`) só comparam com o id de quem age, então "" nunca bate.

**Decisões**
- Adicionar pelo painel entra como Membro (não Recruta) e respeita o limite de pessoas do nível (suba o nível antes); quem já é de outro time sai dele antes.
- Definir vencedor de guerra já finalizada só corrige o histórico (`porDono`) e é recusado se o baú já foi pago a outro lado (pagar de novo quebraria o "uma vez só").
- Reivindicar fica fechado se `DONOS` tiver algum nome.
- Testes antigos: `teste.mjs`, `teste_clas.mjs` e `teste_fumaca.mjs` esperavam 34 comandos; agora 35 (o `/vulpus:dono`, de propósito). Nada mais mudou neles.

**Checagens (2026-10-04)**

| Checagem | Resultado |
|---|---|
| `npm run check` (BP e chat) | 0 erros |
| `node --check` nos `.js` do BP e do chat | 60 de 60 ok |
| `python tools/verificar_ui.py` | 4 arquivos, 144 controles, 117 texturas, 0 erros, 0 avisos |
| `python tools/build.py` | 0 erros; `Vulpus.mcaddon` 258 KB |
| `mock/teste_dono.mjs` | 212 ok, 0 falhas |
| `mock/teste.mjs`, `teste_clas.mjs`, `teste_clas_adv.mjs`, `teste_efeitos.mjs`, `teste_fase2.mjs`, `teste_fumaca.mjs`, `mock_leilao/teste*.mjs` | 0 falhas |
| BDS 1.26.52.3 (VulpusTeste) | sem erro de script (só o aviso conhecido do alias `hud`); `help dono` mostra `/vulpus:dono` com 5 parâmetros; servidor parado |
| `instalar_dev.py --mundo "Testes Claude" --chat` | copiado; packs já ativos |

## Temas do painel: situação em 2026-10-04

Pedido do dono: 5 temas para o menu; Laranja e Black para todos, **Sakura**, **Lunar** e **Espírito** só com o selo Kitsune (tag `vulpus:kitsune`), cada um com painel, cabeçalho, botões (3 estados), X (3 estados), divisor, título VULPUS e logo próprios. Explicação para o dono no `README.md` ("Temas do menu"); prévia em `docs/previas/temas.png`.

| Frente | Arquivos | Situação |
|---|---|---|
| Texturas | `tools/gerar_temas.py` (novo; importa de `gerar_texturas.py` e `gerar_glyphs.py`), `textures/vulpus/ui/{sakura,lunar,espirito}/*`, `ui/icone.png`, `ui/black/icone.png`, `docs/previas/temas.png` | **pronto** |
| JSON UI | `ui/vulpus/vulpus_menu.json` | **pronto** (0 erros no verificador) |
| Scripts | `core/forms.js` (tokens, `TEMAS_PAINEL`, `podeUsarTema`, `temaDoPainel`), `core/db.js` (`TEMAS_MENU`), `sistemas/ajustes.js` (`menuTemas`), `textos/ajustes.js`, `textos/geral.js`, `textos/menu.js`, `config.js` (ícones) | **pronto** |
| Verificador | `tools/verificar_ui.py` | **pronto** (grupos de tema, 5 temas simulados, contagem de controles) |
| Teste no jogo (cliente) | checklist do README, item 3 | **pendente: o dono** |

**Como funciona**
- **Tokens** logo depois de HUB/LISTA no título: Black `§v§b§r`, Sakura `§v§d§r`, Lunar `§v§9§r`, Espírito `§v§5§r` (Laranja sem token). O label do título tira os 4.
- **Antes:** o root montava 4 cópias inteiras (hub/lista × laranja/black) com `$vp_*` por cópia. **Agora:** o root tem só `hub` e `lista`; cada peça de tema virou um **grupo** (`tema_<peça>@vulpus_menu.tema_imagem`) com 5 imagens (`imagem_<tema>`), cada uma com o próprio gate pelo título e `property_bag {"#visible": false}`. As texturas vêm de `$tx_<tema>` fixos na definição do grupo, então as células da Lista não precisam de `factory_variables` para isso (só `$vp_creme`). O cabeçalho de seção da Lista tem 5 labels (cor por tema), também com gate.
- **Custo** (contagem do verificador): Hub 358 controles, Lista 81 + 27 por botão. Cinco cópias do menu seriam ~790 no Hub e ~60 por botão, e todas as cópias escondidas teriam também os bindings de coleção. Os gates novos são bindings globais simples (`#title_text` + `-`/`=`/`not`/`and`).
- **Selo perdido:** `temaDoPainel` (chamado ao montar todo título) troca um tema Kitsune sem a tag por Laranja, salva e avisa uma vez (`textos/geral.js`, `TEMA_VOLTOU`). Dados salvos: "laranja" e "black" continuam; tema desconhecido vira laranja (`completar`).
- **Ajustes > Tema do menu:** Lista com os 5 (raposinha de cada tema; cadeado e "Selo Kitsune" para quem não tem); o travado abre "Tema Kitsune" com a explicação (cosmético, sem vantagem); escolher reabre a escolha já no tema novo.
- O Black usa a logo e o título do Laranja (é "o atual"); a sidebar continua laranja.

**Checagens (2026-10-04)**

| Checagem | Resultado |
|---|---|
| `npm run check` (BP e chat) | 0 erros |
| `node --check` nos `.js` do BP e do chat | 56 de 56 ok |
| `python tools/verificar_ui.py` (jogo instalado e `--vanilla C:/Users/gille/vt/vanilla/ui`) | 4 arquivos, 144 controles, 116 texturas, 0 erros, 0 avisos |
| Mutações no verificador | pega textura do tema errado, grupo sem um tema, gate com token trocado, peça solta fora de grupo, token novo só no JS e label de cabeçalho sem gate |
| `gerar_texturas.py` / `gerar_glyphs.py` (sem `--forcar`) | nenhum PNG versionado alterado; `gerar_temas.py`: 39 PNGs |
| `python tools/build.py` | 0 erros; `Vulpus.mcaddon` 243 KB (RP 66 KB) |
| `mock/teste_fase2.mjs` (seção 6 reescrita; cópia anterior em `.antes_temas`) | 0 falhas: escolha com 5 + Voltar, cadeados, travado explica, Black no Hub e na Lista, Kitsune nos 3 temas (Hub e Lista), selo perdido volta ao Laranja com 1 aviso, migração de "black", "lunar" sem selo e lixo |
| Demais testes (`mock/*.mjs`, `mock_leilao/teste*.mjs`) | 0 falhas |
| BDS 1.26.52.3 (VulpusTeste) | sem erro de script (só o aviso conhecido do alias `hud`) |
| `instalar_dev.py --mundo "Testes Claude" --chat` | copiado; packs já ativos |

**O que só o cliente confirma:** que uma imagem com gate pelo título dentro de célula de factory e de botão funciona igual ao gate do hub (o modelo é o mesmo binding global `#title_text`), e se 5 imagens por estado de botão pesam no celular. Plano B se pesar: tirar os temas Kitsune do `TEMAS_MENU` e dos grupos (o Laranja e o Black continuam no mesmo esquema).

## Clãs e visual Kitsune: situação em 2026-10-04

Pedido do dono (sistema de clãs de SMP, depois ampliado: 8 níveis, mover base pago, toggles de explosão/entidades, zona de amortecimento, apelido e temas de cor Kitsune). Desenho final em [`docs/spec/04_spec_clas.md`](spec/04_spec_clas.md); explicação para o dono no `README.md` ("Clãs" e "Visual Kitsune").

| Frente | Arquivos | Situação |
|---|---|---|
| Dados e ações | `sistemas/cla_dados.js`, `cla_acoes.js`, `textos/clas.js`, `core/filtro.js` | **pronto** |
| Terreno e proteção | `sistemas/cla_terreno.js` | **pronto** (bases quadradas, sem varrer blocos) |
| Guerras e fogo amigo | `sistemas/cla_guerra.js` | **pronto** (prazos com `Date.now()`, sobrevive a reinício) |
| Menus e comandos | `sistemas/clas.js`, `menu.js` (slot 7 = Clã), `perfil.js` (Nível e ranks), `staff.js`, `ajustes.js`, `textos/regras.js` | **pronto** |
| Visual Kitsune | `sistemas/kitsune.js`, `textos/kitsune.js`, `cores.js`, `identidade.js`, `hud.js` | **pronto** |
| Chat | `vulpus_chat_bp/scripts/canal.js` e `formato.js` (tags de clã, apelido e tema; cópia de `pintar`) | **pronto** |
| Glyphs | `tools/gerar_glyphs.py`, `glyph_E2.png`, `glyphs.js` (`\uE230`..`\uE235`) | **pronto** |
| Teste no jogo (cliente e BDS) | checklist do README (itens 11, 12 e 14) | **pendente: o dono** |

**Decisões fora do desenho original**
- O botão **Nível** saiu do Hub para dar lugar ao **Clã**; Nível ficou em Perfil > "Nível e ranks" (e `/vulpus:nivel`).
- Base **quadrada** (Chebyshev): mais fácil de entender pelas coordenadas e de calcular. A base guarda o próprio raio: cresce até o do nível só onde há espaço (sem encostar em outra base + zona, longe do spawn).
- **Baú de guerra:** quem declara paga na hora; o alvo põe o que tiver (até o mesmo valor) quando a guerra começa; vence quem fizer mais abates. Explosões seguem os toggles do clã mesmo em guerra.
- **Recruta** não constrói na base por padrão (proteção contra recém-chegado); o Líder muda isso.
- **Sem "falar no clã" automático:** sem o pack Beta o chat normal não é interceptado; só `/vulpus:c`.
- **Dissolver** devolve o banco ao líder (que já sacava sem limite); a staff ao remover também.
- Versão continua **0.2.0** (nada foi publicado ainda). Se o dono importar o `.mcaddon` por cima de uma 0.2.0 já instalada, o jogo pode manter a antiga: use `npm run dev` ou apague a antiga antes.

**Checagens (2026-10-04)**

| Checagem | Resultado |
|---|---|
| `npm run check` (BP e chat) | 0 erros |
| `node --check` nos `.js` do BP e do chat | 56 de 56 ok |
| `python tools/verificar_ui.py` | 4 arquivos, 114 controles, 78 texturas, 0 erros, 0 avisos |
| `python tools/build.py` | 21 JSON ok; `Vulpus.mcaddon` 200 KB |
| `mock/teste_clas.mjs` (novo) | 0 falhas (criar, convites, cargos, banco, 8 níveis, base e custo de mover, proteção, zona, explosões, entidades, guerra completa, aliados, chat do clã, apelido e temas no BP e no chat, staff, dissolver) |
| `mock/teste.mjs`, `teste_fase2.mjs`, `teste_fumaca.mjs`, `teste_efeitos.mjs`, `mock_leilao/teste*.mjs` | 0 falhas (ajustados: 34 comandos e Nível pelo Perfil) |
| `mock/teste_clas_adv.mjs` (revisão adversarial) | 0 falhas |
| BDS 1.26.52.3 (VulpusTeste) | sem erro de script; `help` mostra os 10 comandos novos, `/vulpus:c` com 8 parâmetros; servidor parado |

**Armadilhas novas**
- No Bash deste PC, heredoc engole `\\`: para editar arquivo com barra invertida via Python, grave o script num arquivo antes.
- `mock/mc_server.mjs` ganhou `world.beforeEvents` (6 sinais), `Entity` com `matches` e `Direction` (cópia anterior em `mc_server.mjs.antes_clas`).
- Os temas de cor existem em dois lugares (`cores.js` e `vulpus_chat_bp/scripts/formato.js`); o `teste_clas.mjs` confere que pintam igual.

**Revisão adversarial (2026-10-04)** — teste novo `mock/teste_clas_adv.mjs` (97 checagens; mais de 30 falhavam no código anterior, e ele quebrava com o histórico corrompido)
- **Achado no BDS:** `/vulpus:c` tinha 16 parâmetros e o jogo aceita 8: o comando nem registrava. Agora são 8 (palavras soltas, ou a frase entre aspas); o teste confere o limite em todos os comandos.
- **Proteção:** todo balde (vazio, de peixe, de neve) conta como líquido e vale também na zona; carga de vento e vara de pesca barradas; anzol de estranho que fisga bicho da base some (`projectileHitEntity`); cama com a cabeça entrando na base barrada; zona + 1 bloco para mecanismos (o pistão empurra 12); aliado com acesso não planta nem põe linha/placa/estandarte; explosão só olha as bases perto (200 explosões de 1000 blocos com 150 bases: ~20 ms).
- **Base:** tirar e marcar de novo não pula mais a espera de 24 h (campo novo `baseMudou`).
- **Banco:** limite de saque NaN virava "sem limite"; agora vira 0 (e `saqueDisponivel` nunca devolve NaN).
- **Guerra:** abate só conta entre quem já era do clã na declaração (conta reserva entrando em clã aberto no meio da guerra não vira ponto). Histórico e abates corrompidos no mundo derrubavam o menu (`null` no histórico): agora são saneados.
- **Nomes:** nome de clã e apelido só com alfabeto latino (com acentos), contra o "а" cirílico; nome de clã compara só letras e números ("Raposas-da-Lua" = "Raposas da Lua"); apelido barra cargo/Kiza/pessoa com trocas de número ("K1za", "4dm1n", "K0pe") e "Porteiro"; glyphs somem de nome, descrição e casas; apelido salvo fora das regras não aparece (BP e chat).
- `mock/mc_server.mjs`: `afterEvents.projectileHitEntity`, `Entity.isValid` e `Entity.remove()` (cópia anterior em `mc_server.mjs.antes_adv`).

**Guerra divertida e selo Kitsune perdido (2026-10-04, pedido do dono)**
- **Anti-farm por vítima:** cada pessoa abatida só rende ponto 1 vez a cada `guerraAntiFarmMin` (5 min), para qualquer matador do clã inimigo (antes era por par matador/vítima, 10 min). A regra "só quem era do clã na declaração" continua; nenhum tempo mínimo novo.
- **Extras leves** (`cla_guerra.js`): sequência de 3, 5 e 10 abates sem morrer ("Em chamas", "Imparável", "Lenda da toca") anunciada aos dois clãs, +`guerraBonusSequencia` (1) por marco; fim da sequência anunciado; cabeça do líder inimigo +`guerraBonusLider` (1), 1 vez por hora por líder; **Caçador** (mais abates; empate: quem chegou antes) anunciado a todos no fim, com título na tela e no histórico. O placar ao vivo na sidebar já existia. As 3 chaves novas estão em Configurações > Clãs e guerras (0 desliga o extra).
- **Selo Kitsune perdido:** o clã guarda `temaPor` (quem escolheu o tema). `conferirTemaKitsune` (`cla_acoes.js`) tira o tema e volta para a cor sólida de antes (ou a primeira, se ela estiver travada pelo nível) só se o tema atual foi escolhido por quem perdeu o selo (vale também para clã de onde a pessoa saiu). Roda ao entrar (o selo pode sumir entre sessões) e a cada 10 s para quem está online (`clas.js`). `kitsune.js` e `identidade.js` não foram mexidos.
- `docs/spec/04_spec_clas.md` estava corrompido (um replace antigo com ``$` `` colou o começo do arquivo dentro da regra "Criar"): consertado.
- Testes: `teste_clas_adv.mjs` agora tem 131 checagens, com as novas de anti-farm, sequência, cabeça, Caçador, tema Kitsune online/offline/outro Kitsune/quem saiu; `teste_clas.mjs` passou a esperar 3 x 2 (a cabeça das duas líderes vale +1). Cópias anteriores: `*.mjs.antes_guerra_divertida`.
- Checagens: `npm run check` 0 erros; `node --check` 56 de 56; `python tools/build.py` 0 erros (`Vulpus.mcaddon` 241 KB, já com os temas novos do painel em obra); `teste.mjs`, `teste_clas.mjs`, `teste_clas_adv.mjs`, `teste_efeitos.mjs`, `teste_fase2.mjs`, `teste_fumaca.mjs`, `mock_leilao/teste*.mjs` e `chat_sim/teste.mjs`: 0 falhas.

## Fase 2 (0.2.0): situação em 2026-10-03

Tudo implementado, integrado, revisado e conferido fora do jogo (BDS e API simulada). Falta o teste do dono no jogo e o commit.

| Frente | Arquivos principais | Situação |
|---|---|---|
| [glyphs] | `tools/gerar_glyphs.py`, `vulpus_rp/font/glyph_E2.png` e `glyph_E3.png`, `scripts/glyphs.js`, `textures/vulpus/ui/titulo.png`, `docs/previas/glyphs.png` | **pronto** (folhas E2 e E3; a vanilla usa até D7, E0, E1 e F9..FF) |
| [ui] tema Black e título | `ui/vulpus/vulpus_menu.json`, `_ui_defs.json`, `textures/vulpus/ui/black/`, `tools/verificar_ui.py` | **pronto e revisado** |
| [sidebar] | `ui/hud_screen.json`, `ui/vulpus/vulpus_hud.json`, `core/tela.js`, `sistemas/hud.js`, `ajustes.js` | **pronto e revisado** |
| [ranks] níveis, cargos, nome sobre a cabeça | `sistemas/niveis.js`, `sistemas/identidade.js`, `textos/niveis.js`, `perfil.js`, `staff.js` | **pronto e revisado** |
| [chat] | `vulpus_chat_bp/` (`main.js`, `canal.js`, `formato.js`), `jsconfig.chat.json`, alias beta no `package.json` | **pronto e revisado** (só carrega com "APIs Beta") |
| [leilao] | `sistemas/leilao.js`, `sistemas/leilao_armazem.js`, `textos/leilao.js` | **pronto e revisado** |
| [integracao] | `config.js`, `db.js` (`v: 2`), `forms.js`, `permissoes.js`, `menu.js` (Hub de 10 slots, slot 6 Leilão), `staff.js`, `regras.js`, `main.js`, manifests 0.2.0, `texts/`, `build.py` (3 packs), `instalar_dev.py` (`--chat`), `README.md` | **pronto** |
| Revisões | JSON UI, lógica, leilão | **feitas**: 3 correções na UI, 3 na lógica, 5 no leilão (dupe e perda) |
| Fumaça | BDS 1.26.52.3 (mundo sem experimentos e mundo Beta temporário) + API simulada | **passou** |
| Conferência final | checagens, limpeza, docs | **feita** |
| Teste no jogo (cliente) | checklist do `README.md` | **pendente: o dono** |
| Commit e push | | **pendente** (depois do teste) |

**Desvios e achados**
- **Glyphs grandes demais (dois testes do dono):** na folha de 256 (células de 16) e depois na de 512 (células de 32) a mesma arte de 16 px saiu com ~2× a altura da letra. Medido nos prints: o jogo desenha glyph de página privada com **1 texel = 1 px de GUI**, qualquer que seja o tamanho da folha (a suposição de que "a célula vira 16 px de GUI" estava errada). Agora todos os ícones da E2 foram redesenhados com no máximo 9×9 texels, contorno incluído (como corações e comida da HUD), centralizados na vertical da célula de 32 (9 de altura: linhas 11..19; a maiúscula cai nas 12..18) e encostados na coluna 0. A barra de nível virou 4×7 (altura da maiúscula) e o título do chat (E3) virou 55×11 em 5 fatias de 11. A folha continua 512×512 (não muda o tamanho na tela). `docs/previas/glyphs.png` simula a regra real com a fonte default8 do jogo. Fontes só carregam ao abrir o Minecraft: feche e abra o jogo para ver.
- **Efeitos do teleporte (`core/efeitos.js`):** caudas de fogo de raposa em espiral na espera (uma cauda nova por segundo), barrinha na actionbar, sino que sobe de tom, fade de câmera (`Camera.fade`, estável), estouro na origem (quem está perto ouve o "puf") e chegada em 3 pulsos com título. Temas: Casa, Spawn, Voltar, TPA (quem recebe vê um portalzinho e ouve a chegada) e o padrão. Partículas e sons conferidos nos `.brarchive` da 1.26.52; teto de 96 partículas por tick no servidor; sons respeitam `ajustes.sons`; tudo protegido (falha vai ao log uma vez e o teleporte segue). Teste: `mock/teste_efeitos.mjs`.
- **Cargo na sidebar:** com cargo (Admin, Staff ou Helper, mesma regra do nameTag) a sidebar ganha uma 1ª linha com o glyph e o nome do cargo; o rank vem logo abaixo (7 linhas). O selo Kitsune vai no fim da 1ª linha.
- `pausarHud` saiu de vez (`hud.js`, `tpa.js` e `boas_vindas.js`): a sidebar usa o title, então não havia mais o que pausar.
- `identidade.js` lançava "Failed to resolve identity for '#versao'" no BDS ao criar o canal (o `getScore` de quem ainda não tem score lança). Corrigido com o `gravarScore` tolerante; o `canal.js` do chat tem a mesma proteção (`lerScore`).
- `/hud` curto já existe no jogo: o log avisa "Custom Command alias [hud] already in use" (aviso inofensivo) e só `/vulpus:hud` funciona. README e Regras usam a forma longa.
- `instalar_dev.py` copia o chat sempre, mas só o ativa com `--chat` (e faz o `.bak` do `world_behavior_packs.json` uma vez, antes da primeira mudança). Com o jogo aberto ele esvazia a pasta e copia por cima (o Windows não deixa apagar), então basta reabrir o mundo.
- Mundo "Testes Claude": às 02:14 de 2026-10-03 o próprio jogo regravou o `world_behavior_packs.json` sem o Vulpus Chat. Para testar o chat lá, rode de novo `npm run dev -- --mundo "Testes Claude" --chat` (o mundo já tem "APIs Beta").
- O texto do Hub usa `max_size` [100%, 96] (9 linhas), não 84: com a linha de rank e um nome longo chega a 9 linhas.
- A largura da sidebar é 170 px (a spec dizia 140): coordenadas de ±29.999.999 medem 162 px.
- Nos botões de lista do leilão (vitrine, caixa, "Para conferir"), o nome dado na bigorna é cortado em 24 caracteres com "..."; o detalhe do anúncio mostra até 64. O lote guarda o nome inteiro.
- O `worldLoad` dispara de novo depois de `/reload` (conferido no BDS): o armazém do leilão não fica preso em "acordando".
- Apoio de teste fora do repo: `C:/Users/gille/vt/mock` (API simulada com estruturas; a versão da fase 1 está em `mock/bak_antes_leilao/`), `C:/Users/gille/vt/mock_leilao` e `C:/Users/gille/vt/chat_sim`. Rodar com `node --import ./registrar.mjs <teste>.mjs` dentro da pasta.
- `docs/workflow_fase2.js` é o roteiro do workflow desta fase (só registro; tem `return` no topo e não passa no `node --check` de propósito).

**Checagens da conferência final (2026-10-03)**

| Checagem | Resultado |
|---|---|
| `npm run check` (BP contra 2.10.0/2.2.0 e chat contra 2.11.0-beta) | 0 erros |
| `node --check` em todos os `.js` do BP e do chat | 45 de 45 ok |
| `python tools/verificar_ui.py` (jogo instalado e `--vanilla C:/Users/gille/vt/vanilla/ui`) | 4 arquivos, 114 controles, 68 texturas, 0 erros, 0 avisos; `server_form.json` e `hud_screen.json` vanilla iguais aos da 1.26.52 |
| `python tools/gerar_texturas.py` / `gerar_glyphs.py` (sem `--forcar`) | 13 e 14 PNGs prontos, nenhum alterado |
| `python tools/build.py` | 21 JSON ok, sem avisos; `Vulpus.mcaddon` 134 KB (BP 95, RP 32, Chat 6) |
| `python tools/instalar_dev.py --simular --mundo "Testes Claude"` (com e sem `--chat`) | ok: BP e RP já ativos; com `--chat` ativaria o chat com `.bak` |
| Varredura | 24 comandos com `cheatsRequired: false`; sem BOM, CRLF, emoji, TODO ou `console.log` no código; `node_modules/`, `dist/` e `__pycache__/` cobertos pelo `.gitignore` da raiz |
| API simulada | `mock/teste.mjs` (67 forms), `teste_fase2.mjs`, `teste_fumaca.mjs` (BP + chat juntos, 42 forms), `mock_leilao/teste.mjs` (134 forms), `teste2.mjs`, `teste3.mjs` (dupe e perda): 0 falhas; `chat_sim/teste.mjs` ok |
| BDS 1.26.52.3 | `VulpusTeste` sem experimentos: BP e RP sem erro de script, comandos do leilão no `help`, bedrock em (0, -64, 0); mundo Beta temporário com os 3 packs: sem erro, placares do canal criados (mundo apagado depois) |

**O que testar no jogo (fase 2)**

O passo a passo está no `README.md` ("Teste rápido dos sistemas" e "Checklist de teste no jogo", itens 1 a 13). Pontos que só o cliente confirma:
1. Glyphs no chat, sobre a cabeça, na sidebar e nos menus; se `§7` antes do glyph muda a cor; vãos no "VULPUS" da primeira entrada.
2. Tema Black: abrir e fechar 10 vezes; forms com campos continuam vanilla.
3. Sidebar: title normal aparece inteiro; troca de GUI scale volta em até 10 s; no celular, não cobre botões de toque nem efeitos de poção.
4. Mensagem de morte e chat sem o pack Beta com o nome de 2 linhas (nameTag): anotar como fica.
5. Leilão: itens chegam idênticos (encantos, nome, shulker), nomes longos cortados com "...", 2 contas comprando juntas.
6. Repetir num mundo **sem experimentos e sem cheats**, sem o pack do chat.

**Como ligar o chat (Beta)**

> **Não tem volta:** depois que "APIs Beta" é ligado, o mundo fica marcado como experimental para sempre. Faça primeiro numa **cópia** ou num mundo novo, nunca no mundo principal sem backup.

- **Mundo local:** Editar mundo > Experimentos > "APIs Beta" (no `level.dat`, `experiments.gametest = 1`). Depois `npm run dev -- --mundo "<nome>" --chat` com o mundo fechado, ou ative o "Vulpus Chat" em Pacotes de comportamento.
- **Servidor (BDS):** abra uma cópia do mundo no jogo, ligue "APIs Beta", suba de volta; copie `vulpus_chat_bp` para `behavior_packs/` e ponha `{"pack_id": "64b4756c-363d-4186-9e22-e4716171d6a7", "version": [0, 2, 0]}` no `world_behavior_packs.json` do mundo.
- Sem o experimento, só o chat é recusado no log; o resto do addon funciona.
- A cada atualização do Minecraft a versão beta muda: troque `2.11.0-beta` no `vulpus_chat_bp/manifest.json` e o alias `@minecraft/server-beta` no `package.json` (passo a passo no README, "O chat").

**Armadilhas novas (fase 2)**
- **Sidebar e title:** a sidebar usa o canal do `/title` com uma marca própria; um `/title` de outro addon pode ser cortado por ela. O gate do `vulpus_hud.json` só mostra a caixa quando o texto tem a marca **e** sobra texto depois dela.
- **Glyphs:** nunca em títulos de menu; toda arte começa na coluna 0 (senão a largura sai errada). Folhas livres a partir de E2 (E2..F8).
- **Chat Beta:** dentro do `chatSend` nada de `system.run` (reordena o chat). Mensagens reenviadas saem como do servidor: o filtro de palavrões e o bloqueio do Xbox podem não valer. Se outro addon cancelar depois, a mensagem já saiu.
- **Leilão:**
  - o bloco de bedrock em (0, -64, 0) e a ticking area `vulpus_armazem` são do armazém: não mexer;
  - backup só do mundo **inteiro** (estruturas e registro juntos), senão os lotes vão para "Para conferir";
  - em "Para conferir", confira o inventário da pessoa antes de "Devolver" (senão duplica); lotes de resgate com mais de um item só saem por `/structure load`;
  - o item é marcado "movido" antes de mover: um erro no meio vai para devolução ou "Para conferir", nunca dupe.
- **Dados:** `db.js` está em `v: 2`; `completar()` preenche XP 0 e tema laranja para quem veio da fase 1.

Atualizado em 2026-10-03, na conferência final da fase 2. A fase 1 (abaixo) foi conferida em 2026-10-02.

## O que é

Addon de Minecraft Bedrock para o servidor Vulpus. O mascote é a Kiza Misuchi, uma kitsune que hoje tem forma humana (corpo da Hayase Nagatoro).
- **Plataforma:** Script API pura, sem plugin. O dono testa num mundo local; depois o addon vai para um BDS na BedHosting.
- **Foco desta fase:** um menu personalizado em JSON UI. A logo fica no meio, o texto embaixo dela e há 4 botões de cada lado, além dos sistemas base que os botões abrem:
  - Spawn, Casas, TPA e Voltar;
  - Caudas, Perfil, Ajustes e Regras;
  - Staff.
- **Versões:** Bedrock 1.26.52, `@minecraft/server` 2.10.0 e `@minecraft/server-ui` 2.2.0, sem experimentos.

## Onde está cada coisa

| Arquivo | Conteúdo |
|---|---|
| `docs/spec/01_spec_funcional.md` | o que cada botão e cada sistema faz (fonte da verdade) |
| `docs/spec/02_spec_tecnica.md` | estrutura, dono de cada arquivo, contratos entre módulos, flags, texturas e manifests (fonte da verdade) |
| `docs/pesquisa/02_tecnicas_comunidade.md` | pesquisa de JSON UI; a seção 5 é a arquitetura adotada |
| `docs/pesquisa/referencia_vanilla_ui.md` | regras medidas do JSON UI vanilla da 1.26.52 |
| `docs/pesquisa/resumo_comunidade.md` | resumo dos achados da comunidade |
| `docs/pesquisa/proposta_rascunho/` | rascunho validado que deu origem ao JSON UI |
| `docs/previas/mock_hub.png` | montagem aproximada do menu, feita fora do jogo |
| `docs/previas/texturas.png` | folha com todas as texturas |
| `docs/resultados/texturas.md` | relatório da frente de texturas, com as decisões tomadas |
| `docs/workflow_implementar.js` | roteiro do workflow usado (6 frentes, verificação e revisões) |
| `docs/spec/03_spec_fase2.md` | especificação da fase 2 (fonte da verdade da 0.2.0) |
| `docs/spec/04_spec_clas.md` | desenho final dos clãs e do visual Kitsune |
| `docs/previas/glyphs.png` | folha com os glyphs, o título VULPUS e as texturas do tema Black |
| `docs/previas/temas.png` | o Hub e um pedaço da Lista em cada um dos 5 temas (gerado por `tools/gerar_temas.py`) |
| `docs/workflow_fase2.js` | roteiro do workflow da fase 2 |

Nos documentos, `<SCR>` era a pasta temporária do outro computador, e `<repo>` é a raiz deste repositório.

## Situação por frente (fase 1)

| Frente | Arquivos | Situação |
|---|---|---|
| Pesquisa e specs | `docs/` | **pronto** |
| [texturas] | `tools/gerar_texturas.py`, `vulpus_rp/textures/**`, `pack_icon.png` (BP e RP) | **pronto** |
| [ui] | `vulpus_rp/ui/server_form.json`, `_ui_defs.json`, `ui/vulpus/vulpus_menu.json`, `tools/verificar_ui.py`, `tools/brarchive.py` | **pronto e revisado** (revisor corrigiu `factory_variables` da Lista e o verificador) |
| [core] | `vulpus_bp/scripts/main.js`, `config.js`, `core/*.js`, `textos/geral.js` | **pronto e revisado** |
| [sistemas1] | `scripts/sistemas/{menu,spawn,casas,voltar,tpa}.js` e textos | **pronto e revisado** |
| [sistemas2] | `scripts/sistemas/{caudas,perfil,ajustes,hud,regras,staff,boas_vindas}.js` e textos | **pronto e revisado** |
| [pacote] | manifests, `items/menu.json`, `texts/`, `package.json`, `jsconfig.json`, `tools/build.py`, `tools/instalar_dev.py`, `README.md` | **pronto** |
| Revisões | JSON UI, lógica dos scripts, conformidade com a spec | **feitas**: 2 correções na UI, 6 bugs corrigidos na lógica, textos e README ajustados |
| Teste de fumaça | BDS 1.26.52.3 oficial + API simulada | **passou**: pack carrega sem erro, 17 comandos registrados, `/menu` sem prefixo funciona, simulação dos sistemas sem falhas |
| Conferência final | checagens, limpeza, docs | **feita** |
| Teste no jogo (cliente) | visual do JSON UI, item, TPA com 2 pessoas | **pendente: o dono** |
| Commit e push na `main` | | **pendente** (depois do teste) |

## Checagens da conferência final (2026-10-02)

| Checagem | Resultado |
|---|---|
| `npm run check` (tsc contra 2.10.0 e 2.2.0) | 0 erros |
| `node --check` nos scripts do BP | 34 de 34 ok (`docs/workflow_implementar.js` não passa de propósito: é roteiro de workflow, com `return` no topo) |
| `python tools/verificar_ui.py` | 2 arquivos, 93 controles, 35 texturas, 0 erros, 0 avisos; `server_form.json` vanilla igual ao da 1.26.52 |
| `python tools/gerar_texturas.py` | 13 PNGs prontos, nenhum alterado (logo protegida) |
| `python tools/build.py` | 13 JSON ok; `dist/Vulpus.mcaddon` 66 KB (BP 53 KB, RP 12 KB) |
| `python tools/instalar_dev.py --simular --mundo "Testes Claude"` | acha o com.mojang (GDK) e o mundo; ativaria BP e RP com `.bak` |
| Lixo | sem `__pycache__`, `.ruff_cache`, BOM, emoji, `TODO` ou `console.log`; `node_modules/` e `dist/` cobertos pelo `.gitignore` da raiz |

## O que falta testar no jogo (fase 1)

1. O clique direito no item abre o menu. Se não abrir, acrescentar `minecraft:use_modifiers` em `items/menu.json`.
2. Visual do Hub: logo, 8 botões, texto embaixo da logo sem cortar (nome longo), coroa da staff no canto.
3. Visual da Lista (Casas, TPA): fundo laranja e marrom nos botões, cabeçalho laranja em Regras > Comandos, `§r` voltando à cor creme, Lista de 220 px cabendo em celular com GUI grande.
4. Content Log sem "Unknown property" (`factory_variables`).
5. Forms vanilla (ModalForm de nova casa, configurações da staff) continuam normais.
6. TPA com 2 pessoas; `/vulpus:tpaceitar NomeErrado` dá erro e não aceita outro pedido.
7. Teleporte cancelado andando: o aviso fica uns 3 s na actionbar.
8. Repetir num mundo **sem experimentos e sem cheats**, igual ao BDS.

## Próximos passos

1. O dono testa no jogo a 0.2.0 (passo a passo no `README.md`, seções "Teste rápido dos sistemas" e "Checklist de teste no jogo").
2. Corrigir o que o teste apontar.
3. Commit e push na `main`.
4. Depois: subir no BDS da BedHosting.

## Armadilhas já conhecidas

- **Comandos:** `CustomCommand.cheatsRequired` vale **true** por padrão, então todo comando precisa de `cheatsRequired: false`.
- **Callback de comando:** roda em modo restrito. Mostrar form ou mexer no mundo exige `system.run`.
- **Seletor de jogador vazio:** `comandos.js` entrega `null` quando o nome foi passado e ninguém foi achado, e `undefined` quando o parâmetro opcional não veio. Os sistemas tratam `null` como `JOGADOR_OFFLINE`.
- **`Player.name` lança erro** com jogador inválido na 2.x: conferir `isValid` antes.
- **JSON UI:**
  - nunca inserir em `long_form.controls`;
  - nunca usar `$var` dentro de `modifications`;
  - cada botão precisa do binding `collection_details` no próprio button, senão o clique volta `canceled`;
  - nas expressões, só `=`, `not`, `and`, `or`, `-` e `+`;
  - o `collection_index` conta label, header e divider, mas o `selection` conta só botões;
  - **células criadas por factory não herdam as variáveis do `root`**: passe-as em `factory_variables` (como a vanilla faz);
  - o `texto_hub` usa `max_size` [100%, 96] (9 linhas), e não 72 como na spec: com a linha de rank e um nome longo (15+ caracteres), o texto chega a 9 linhas.
- **Hub:** sempre manda 11 botões (os vazios vão com texto `''`). O slot 10 é o da staff; o 6 é o Leilão ("Leilão (n)" quando há itens na caixa de retirada).
- **Encoding:** arquivos com `§` precisam estar em UTF-8 sem BOM.
- **Texturas:** o `gerar_texturas.py` marca cada PNG com uma assinatura e não sobrescreve um arquivo trocado à mão, a não ser com `--forcar`. Isso protege a logo oficial.
- **Ferramentas neste PC:** o `python` do PATH é um atalho falso da Microsoft Store. Use `C:/Users/gille/vt/py` e `C:/Users/gille/vt/node` (no Bash: `export PATH="/c/Users/gille/vt/node:/c/Users/gille/vt/py:$PATH"`).
- **BDS:** o servidor não carrega UI; ele só prova scripts, comandos e item. O visual só se confere no cliente.
- **Mundo "Testes Claude":** tem experimentos ligados (incluindo Beta APIs) e cheats ativos. O addon não precisa deles, mas o teste final deve ser num mundo sem experimentos e sem cheats, igual ao servidor.
- **Apoio de teste fora do repo:** BDS em `C:/Users/gille/vt/bds` (script `C:/Users/gille/vt/rodar_bds.js`) e API simulada em `C:/Users/gille/vt/mock/` (`node --import ./registrar.mjs teste.mjs`).

## Página de andamento (opcional)

https://claude.ai/artifact/WcBX55EUA9v74XnYtm71Hk

A página lê o documento `painel/estado` do banco dela, que se atualiza com a ferramenta ArtifactData. É preciso ler o artifact antes de publicar nele.

## Pendências do bot Kiza (fora do addon, manuais)

- **Railway:** "Deploy Latest Commit" para subir o 1.4.0.
- **Discord:**
  - `/setup` > Publicar tudo;
  - conferir se o atalho `</bump:ID>` vira link;
  - liberar o `/bump` do DISBOARD para membros, em Integrações e nas permissões do canal;
  - criar o cargo 🔔 Bump;
  - **regenerar o token do bot**, que foi colado num chat antes.
- **Página do DISBOARD:** o texto novo está em https://claude.ai/artifact/MJskeuaCjt5bpZtZPjam5c

## Preferências do dono (KOPE / Luiz)

- **Comunicação:** respostas curtas e objetivas, em português. Ele não é programador.
- **Pasta:** trabalhar só dentro de `BotVulpus`.
- **Sem pay-to-win:**
  - o Kitsune (booster) tem 2x XP no Discord; isso foi aceito, porque todo mundo chega nas mesmas recompensas;
  - nada exclusivo de quem paga e nada que valha dentro do jogo por dinheiro.
- **Autorização:**
  - não escrever código sem um sinal explícito;
  - não agendar tarefas nem rodar retomadas ou agentes pesados por conta própria;
  - quando ele disser "pare", parar tudo e esperar.

## Desempenho (2026-10-21)

- **Medição:** `C:\Users\gille\vt\mock\perf_ocioso.mjs` (8 jogadores no overworld, 4 no spawn, 3 Kitsune, 1 nome animado, 4 pets, Era ligada, proximidade/hud, sem minigame; 1200 ticks) conta chamadas de API por segundo e por arquivo (o mock atribui pela pilha; partículas de `core/efeitos.js` são creditadas a quem chamou). `perf_carga.mjs` continua valendo para a feira com 20 jogadores.
- **Resultado:** o jogo ocioso é leve: ~620 chamadas/s sem o portal (cerca de 30 por tick, quase todas `hasTag`/`getHeadLocation`), e nenhum `runCommand` nem `setProperty` em jogo normal. O maior custo era o letreiro RTP (~500 partículas/s com gente no spawn).
- **Mudanças:** `rtp.js` letreiro a cada 3 ticks (era 2) e só para quem não está de costas (>110 graus); `branco.js` confere quem está parado a cada 2 ticks (quem anda segue todo tick); `pets.js` calcula a condição "mostra pets" uma vez por pessoa. Total medido: 1125 -> 929 chamadas/s; partículas 541 -> 401/s.
- **Conclusão:** o CPU dos scripts não explica sozinho o "travando"; ver view-distance/simulation-distance no server.properties.
