# HUNTER → Flee the Facility: relatório técnico inicial (Fases 1 a 4)

Status: **somente análise. Nenhum código foi alterado por este relatório.** Aguardando autorização para a Fase 5 em diante.

Regras deste documento (as do pedido): não invento mecânica nem número. Cada afirmação sobre o Flee the Facility (FTF) tem um rótulo:

| Rótulo | Significa |
|---|---|
| **[A]** | Conhecimento geral sólido sobre o FTF (o laço central do jogo). Ainda assim, "sólido" não é "confirmado com fonte": pode ser conferido por você. |
| **[M]** | Lembrança parcial; o comportamento geral existe, mas a forma exata é incerta. Precisa de confirmação. |
| **[?]** | Não sei. Não vou preencher. Está na lista de referências que preciso receber (seção 8). |
| **[HUNTER]** | Fato sobre o Hunter atual, verificado no código. |
| **[BEDROCK]** | Limitação ou capacidade técnica do Minecraft Bedrock (Script API 2.10), verificada neste projeto ou documentada. |

Não tenho acesso à internet neste trabalho (conforme o pedido), então o que está abaixo vem da minha memória do jogo, do código do projeto e das medições feitas aqui.

---

## FASE 1 — Auditoria do Hunter atual

### 1.1 Inventário de arquivos [HUNTER]
| Arquivo | Linhas | Papel |
|---|---|---|
| `vulpus_bp/scripts/sistemas/hunter.js` | ~1340 | **Tudo do jogo num só arquivo**: dimensão, lobby, salas, contagem, partida, monstro, captura, resgate, atmosfera, fim, comandos do dono |
| `vulpus_bp/scripts/sistemas/hunter_mapas.js` | ~440 | Geradores (floresta), pontos do mapa, ajustes de lobby (`aprimorarCabines`, `consertarArvore`, `abrirEntrada`) |
| `vulpus_bp/scripts/core/hunter_regras.js` | ~165 | Regras puras (testáveis em Node): salas, contagem, sorteio do monstro, fases, velocidade, resultado |
| `vulpus_bp/scripts/textos/hunter.js` | ~110 | Textos |
| `vulpus_bp/entities/hunter_monstro.json`, `hunter_sombra.json` | 209 / 64 | Monstro com IA nativa; "sombra" visual da pessoa-monstro |
| `vulpus_rp/entity/hunter_*.entity.json`, `fogs/hunter.json` | | Cliente das entidades (reusa modelo do vulto) e neblina |
| `vulpus_bp/structures/vulpus/hunter_lobby.mcstructure` + `tools/construcao/projetos/hunter_lobby.py` | | Lobby (estrutura), gerado com a biblioteca de construção |
| `tests/test_addon_hunter.py` | ~207 | Testes (regras em Node, mapas em memória, estrutura, entidades) |

### 1.2 Arquitetura atual [HUNTER]
- **Um único módulo grande (`hunter.js`)** com estado em `Map`s de memória: `salas` (estado de cada sala), `noHunter` (quem está dentro), `emPartida` (jogador → sala). A partida (`Partida`) é um objeto com `jog: Map<id, Jog>`.
- **Integração com a VULPUS (existente e funcionando):** entrada pela máquina do Arcade (`arcade.js` chama `entrarNoHunter`), guarda-volumes dos minigames (`admitir`/`liberar` de `mg.js`), `manterTexto` (textos flutuantes), `forms.js` (menu), `registrarComando`, `config.hunterLigado` (nasce desligado), `dados` persistentes em `lerMundo/salvarMundo`, estatísticas por jogador em propriedade dinâmica.
- **Dimensão própria** `vulpus:hunter` (registrada no `startup`); lobby na origem; 5 vagas de floresta em x = 1000 + 192·vaga.
- **Temporizadores/eventos registrados** (todos em `hunter.js`): `runInterval` do lobby (10 ticks), da contagem (20), do ciclo da partida (5), da varredura de bichos (100); `itemUse`, `beforeEvents.entityHurt`, `entitySpawn`, `playerLeave`, `playerSpawn`, `beforeEvents.explosion`, `worldLoad`.
- **Máquina de estados da partida:** `preparo → jogando → fim` (em `Partida.estado`); estado do jogador: `viva | ferida | preso | escapou | saiu`.

### 1.3 Inventário de mecânicas do Hunter [HUNTER]
Lobby com cabines (SOLO e CAÇADA, estilo DOORS); contagem por sala (CAÇADA: mínimo 3; SOLO: começa sozinho); sorteio ponderado do monstro; 15 s de preparo (monstro parado e cego); 8 postes de lanterna (4 ativos), pegar = ficar 3 s parado perto; portão central que abre com as lanternas ou na tempestade; câmara de fuga; golpe do monstro: 1º fere (lento), 2º prende numa **cápsula** (4 celas), resgate = ficar 3 s perto; tempestade aos 6 min (portão abre, monstro acelera); poderes do monstro-pessoa (Farejar com bússola, Investida com pena, com recarga); monstro com IA nativa (SOLO e substituição); "sombra" visual que segue a pessoa-monstro; batimentos cardíacos por proximidade; neblina, teto de copas, som ambiente; ping de direção ao monstro quando alguém mexe numa lanterna; espectador para quem escapa; estatísticas por jogador; nenhum dano real (todo dano é cancelado).

### 1.4 Classificação dos sistemas
| Situação | Sistemas |
|---|---|
| **Existentes e estáveis** (reaproveitáveis) | Dimensão e registro; entrada/saída (guarda-volumes); lobby como estrutura; salas, fila e contagem; geração/obra do mapa (Pincel + ticking area); textos flutuantes e HUD por actionbar; efeitos/permissões de movimento; sorteio ponderado; limpeza de bichos; persistência de configuração e estatística; comandos de dono |
| **Parcialmente implementados** | Captura/resgate (existe, mas com regras próprias, não as do FTF); batimentos (existe, mas baseado só em distância, sem a identidade sonora do FTF); HUD (genérico); áudio (poucos sons vanilla) |
| **Ausentes** | Computadores com minigame de hackeamento; Freeze Pods como sistema (estados, congelamento progressivo, tempo de resgate); portas de saída como sistema próprio (desbloqueio por contagem de computadores, 2 saídas?, permanência); Beast com martelo e sequência de captura (derrubar → amarrar → carregar → inserir na pod); votação de mapa; mais de um mapa; recompensas/progressão |
| **Com defeito conhecido** | Nunca foi jogado de ponta a ponta com várias pessoas (o fluxo completo só foi validado por testes em Node e construção em servidor local); a caçada depende de ticking area por comando (limite de áreas); sem teste de reinício no meio da partida; `hunter.js` concentra tudo (difícil de testar/evoluir) |
| **Incompatíveis com o FTF** | Modo SOLO com monstro de IA; monstro com IA nativa; "tempestade" (inventada a partir de outro jogo); poderes Farejar/Investida; lanternas com barra de 3 s (no lugar de computadores com minigame); portão único no centro; golpe em 2 etapas (ferir/prender); lobby de cabines estilo DOORS; sem corda/transporte; sem martelo |

### 1.5 Dependências técnicas e riscos de alteração
| Dependência | Risco |
|---|---|
| `mg.js`/`mg_cofre.js` (guarda-volumes) e `ganchos.sair` | Alterar a ordem de entrada/saída pode deixar inventário preso. **Não tocar**; só chamar `admitir`/`liberar` como hoje |
| `arcade.js` (máquina, texto da máquina, `hunterAberto`) | Pequena; já isolada em 3 pontos |
| `flutuante.js` (textos) | Lista fixa de dimensões; já inclui `vulpus:hunter` |
| Lobby editado à mão pelo dono (no mundo) | **Não recolocar a estrutura** sem aviso; comandos `cabines`/`consertar` são aditivos |
| Ticking areas (limite) e `tick-distance 4` do servidor | Arenas grandes precisam de área carregada; já tratado por comando |
| Sem jogadores simulados no servidor local | **Testes multiplayer só com gente real**; a lógica deve ser separada para ser testável em Node |
| Forms (`server-ui`) cancelam com dano/movimento? | Relevante para o minigame de hackeamento (ver FASE 5) |

---

## FASE 2 — O que sei do Flee the Facility

> Honestidade primeiro: lembro o **laço central** com boa confiança; a maior parte dos **números e detalhes finos** eu não sei. Não vou inventar.

### 2.1 Estrutura geral
- Jogo assimétrico por rodadas: **1 Beast** contra os **Survivors**; mapa fechado (instalação) com computadores, Freeze Pods e portas de saída. **[A]**
- Survivors precisam **hackear computadores** e depois **sair por uma porta de saída**; o Beast precisa **capturar** todos. **[A]**
- Quantidade de computadores exigidos, quantidade de Survivors, mínimo de jogadores, duração da rodada, votação de mapa, atraso de saída do Beast: **[?]** (lembro que existe uma contagem inicial para o Beast, mas não o valor).

### 2.2 Beast
- Usa um **martelo**. **[A]** Um golpe certeiro derruba/incapacita o Survivor (não é morte imediata). **[M]**
- Depois do golpe, o Survivor é **amarrado/arrastado e levado pelo Beast até uma Freeze Pod**. **[M]**
- Velocidade, alcance, recarga do martelo, tempo da animação, habilidades extras do Beast (se houver variações): **[?]**.

### 2.3 Survivors
- Podem correr, pular e **se agachar** (agachado faz menos barulho). **[M]**
- Podem **resgatar** companheiros das Freeze Pods. **[A]**
- Se atingido, fica em estado de captura; detalhes de "chance de escapar", rastejar etc.: **[?]**.

### 2.4 Computadores e hackeamento
- Existem vários computadores espalhados; hackear todos (ou o número exigido) é o objetivo antes de abrir as saídas. **[A]**
- A interação é um **minigame** (não uma barra parada). **[A]** A forma exata (grade de quadrados, clique em sequência, "skill check", etc.), a duração, o que é "erro", a penalidade, o alerta ao Beast e se mais de um jogador contribui: **[?]**. (Tenho lembrança de que errar gera um sinal de alerta, mas não vou assumir os detalhes.)

### 2.3 Freeze Pods
- Pods onde o Beast coloca os capturados; o capturado **congela com o tempo** e outros Survivors podem **libertá-lo** antes de o congelamento terminar; congelamento completo = eliminado. **[A para o conceito / ? para tempos]**
- Número de pods, tempo de congelamento, tempo de interação do resgate, o que acontece com o resgatado: **[?]**.

### 2.4 Portas de saída
- Abrem depois dos computadores; os Survivors fogem por elas e a rodada termina quando todos saíram/foram eliminados. **[A para o conceito]**
- Quantidade de portas, tempo para abrir, quanto ficam abertas, alerta: **[?]**.

### 2.5 Som, atmosfera, interface
- **Batimento cardíaco** quando o Beast está perto e **sinal visual** de proximidade; música de tensão. **[M]** Raio, ritmo e identidade sonora exata: **[?]**.
- Interface: papel (Beast/Survivor), objetivos restantes, indicadores de progresso e de captura. **[M]** Layout e textos exatos: **[?]**.

---

## FASE 3 — Comparação FTF × Hunter

| Elemento | FTF (rótulo) | Hunter hoje | Distância |
|---|---|---|---|
| Papéis | 1 Beast + Survivors **[A]** | CAÇADA: 1 monstro-pessoa + 2 a 4 presas. SOLO: monstro de IA | SOLO não existe no FTF (decisão sua) |
| Início | lobby, seleção do Beast **[M]**; valores **[?]** | cabines DOORS, mín. 3, sorteio ponderado, 15 s de preparo | Estrutura de lobby diferente; valores do FTF desconhecidos |
| Objetivo dos Survivors | hackear computadores **[A]** | pegar 3/4 lanternas (barra de 3 s) | **Mecânica trocada** (falta o minigame) |
| Saída | portas abrem após os computadores **[A]** | 1 portão central (grades) + câmara | Diferente em número e comportamento |
| Captura | martelo → derruba → amarra/carrega → pod **[A/M]** | 2º golpe → teletransporte para cápsula | **Sequência ausente** (sem martelo, sem corda, sem transporte) |
| Pod | congela com o tempo; resgate **[A]** | cápsula parada; resgate 3 s; **sem congelamento nem prazo** | Falta o relógio do congelamento e a eliminação |
| Beast | só martelo **[M]** | Farejar, Investida, velocidade por níveis | Poderes **inventados** (vêm de outra pesquisa) |
| Pressão extra | **[?]** | "tempestade" aos 6 min | Inventada; precisa sair ou ser confirmada |
| Som | batimento + proximidade **[M]** | batimento por distância, som de caverna, ping de lanterna | Parcial; sem a identidade sonora |
| HUD | **[?]** | actionbar genérico | Genérico |
| Mapa | instalação **[A]** | floresta aberta com teto de copas | **Ambiente trocado** (corredores/salas vs. mata) |

---

## FASE 4 — Diferenças e funcionalidades ausentes (priorizadas por fidelidade)

1. **Computadores + minigame de hackeamento** (núcleo do FTF; hoje é uma barra).
2. **Sequência de captura do Beast** (martelo, derrubar, amarrar, carregar) e **Freeze Pods com congelamento** (relógio, resgate, eliminação).
3. **Portas de saída** como sistema próprio (desbloqueio, abertura, permanência).
4. **Remoção do que não é FTF**: SOLO, IA de monstro, tempestade, Farejar/Investida, cabines DOORS (precisa da sua decisão).
5. **Mapa de instalação** (o mapa atual é uma floresta).
6. **Identidade audiovisual e interface** do FTF.
7. **Arquitetura modular** (hoje `hunter.js` é monolítico).
8. Testes multiplayer, recompensas e votação de mapa.

---

## FASE 5 (rascunho, para discutir; nada implementado) — decisões técnicas em aberto [BEDROCK]
| Tema | Opções reais | Observação |
|---|---|---|
| Minigame de hackeamento | (a) formulário (`server-ui`) com botões em grade; (b) **painel físico**: grade de blocos numa parede onde o jogador clica (`playerInteractWithBlock`), feedback por luz/som; (c) JSON UI custom (o script não recebe os cliques de forma confiável) | (b) permite vários jogadores no mesmo computador e não some com dano; (a) é simples mas fecha com dano/movimento. Preciso do **formato exato do minigame do FTF** para escolher |
| Martelo e golpe | Item de ataque com recarga + `entityHurt` (já há o padrão de cancelar dano e aplicar estado) | Tempos e alcance dependem dos valores do FTF **[?]** |
| Corda/transporte | Passageiro (`rideable`) ou teleporte contínuo atrás do Beast | A API estável não tem "arrastar"; precisa de protótipo |
| Congelamento visual | Efeitos (`slowness` alto, tela, partículas) + bloco de gelo ao redor | Fácil; tempos **[?]** |
| Mapa | Gerar com o Pincel/estruturas (biblioteca de construção) | Depende de qual mapa do FTF reproduzir **[?]** |
| Testes multiplayer | Não há jogadores simulados no servidor local; separar a lógica em módulos puros (Node) e testar o resto com pessoas | Exige sessões de teste com você e amigos |

Módulos propostos (a validar na Fase 5): `partida` (máquina de estados), `papeis` (Beast/Survivor), `captura` (martelo + corda), `pods`, `computadores` + `hack`, `saidas`, `audio`, `hud`, `mapa`, `recompensas`, mantendo `hunter_regras.js` como núcleo puro.

---

## 8. O que NÃO consigo confirmar e preciso receber de você

Qualquer das formas serve: link de wiki (a wiki do FTF tem a maioria disto), vídeo com marcação de tempo, prints, ou você me dizendo de cabeça.

1. **Partida:** mínimo e máximo de jogadores; duração da rodada; atraso inicial do Beast; votação de mapa; como o Beast é escolhido.
2. **Computadores:** quantos existem e quantos precisam ser hackeados (depende do mapa/jogadores?); tempo de um hack; **como é o minigame** (descrição ou vídeo); o que conta como erro e a penalidade; o que o Beast percebe quando alguém erra; se vários jogadores hackeiam o mesmo computador.
3. **Beast:** velocidade em relação aos Survivors; alcance e recarga do martelo; o que o golpe faz exatamente; como funciona a corda e o transporte; se pode ser atrasado; se há habilidades.
4. **Survivors:** velocidade de corrida/agachado; o que acontece ao ser atingido (estados); se podem escapar da corda.
5. **Freeze Pods:** quantas; tempo até congelar por completo; tempo e forma do resgate; o que acontece com o resgatado; o que acontece com o congelado.
6. **Saídas:** quantas; quando abrem; quanto tempo ficam abertas; como se interage.
7. **Som/interface:** raio e ritmo do batimento; músicas e efeitos que quer reproduzir; layout do HUD.
8. **Mapa:** qual mapa do FTF reproduzir primeiro (e medidas/fotos, se tiver).

## 9. Decisões que preciso de você antes de começar
1. **Remover** SOLO, IA de monstro, tempestade e Farejar/Investida? (não são FTF; recomendo remover, por fidelidade).
2. **O lobby** (Pavilhão, cabines estilo DOORS) fica? Ele já foi aprovado por você, mas não é do FTF.
3. **Mapa:** posso trocar a floresta por uma instalação (estrutura própria), mantendo a floresta como opção futura?
4. **Testes multiplayer:** quantas pessoas você consegue reunir para as sessões (mínimo recomendado: 4)?

## 10. Pendências e riscos
- Não foi possível confirmar (sem internet) nenhum número do FTF; **nenhuma regra será codificada sem a sua confirmação**.
- O fluxo completo do Hunter atual nunca rodou com várias pessoas; os defeitos reais só aparecem em teste com gente.
- O minigame de hackeamento é o maior risco técnico (latência e formulários).
- `hunter.js` monolítico: a modularização deve vir antes das mecânicas novas, para não crescer o arquivo.

*Próximo passo: aguardar sua autorização e as referências da seção 8 para iniciar a Fase 5 (arquitetura) e a Fase 6 (plano).*
