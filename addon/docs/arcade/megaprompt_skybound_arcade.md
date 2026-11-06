# MEGAPROMPT — Consultoria técnica: ARCADE + SKYBOUND (Minecraft Bedrock)

Você é um consultor sênior de Minecraft Bedrock (Script API, add-ons, servidor dedicado) e de game design de mundos persistentes. Vou te dar o contexto de um servidor real e quero de volta um **documento técnico e de design extremamente detalhado** sobre como implementar o **ARCADE** (hub) e o **SKYBOUND** (ilhas pessoais no céu). Quem vai usar o seu texto é outro agente (Claude Code) que programa o add-on: então precisa ser **preciso, verificável e acionável**, sem enrolação.

## 0. Regras para você responder

1. **Nunca invente** nome de API, componente, evento, propriedade, comando ou limite. Para cada afirmação técnica diga: **[CONFIRMADO]** (com link da documentação oficial: learn.microsoft.com/minecraft/creator, jaylydev.github.io/scriptapi-docs, wiki.bedrock.dev, bedrock-samples) ou **[NÃO VERIFICADO]** (hipótese que precisa de teste, e como testar).
2. Se algo depender da **versão** do jogo/Script API, diga qual versão introduziu e o que é beta/experimental.
3. Onde houver mais de um caminho, entregue uma **matriz de decisão** (opções, prós, contras, custo, risco) e **recomende um**.
4. Dê **esquemas de dados** (JSON), **máquinas de estado**, **fluxogramas em texto** e **pseudocódigo** (JavaScript) para as partes críticas. Não escreva o add-on inteiro, escreva o suficiente para eliminar dúvidas.
5. Termine com uma **lista de perguntas abertas** para o dono do projeto e um **plano de testes** (o que testar em servidor real, passo a passo).
6. Responda em **português do Brasil**, com links e nomes de API em inglês.

## 1. Contexto do servidor (fatos)

- **Plataforma:** Minecraft **Bedrock Edition**, servidor dedicado (BDS) hospedado numa Bedhosting. Sem acesso a plugins de Java. Só add-ons próprios (behavior pack + resource pack). **Nenhum pack de terceiros.**
- **Add-on atual (JavaScript, `// @ts-check`):** `@minecraft/server` **2.10.0**, `@minecraft/server-ui` 2.2.0 (um pack de chat usa 2.12.0-beta). Entidades com `format_version` 1.26.0, blocos 1.21.100, itens 1.21.60. Já existe um grande sistema próprio (economia, clãs com bases protegidas, Capture the Flag, minigames, cosméticos).
- **Dimensões customizadas JÁ funcionam no servidor:** existem `vulpus:minigames`, `vulpus:intervalo`, `vulpus:intro` e outras. Pesquise como elas são declaradas e geradas e diga se o Skybound pode ser outra dimensão fixa (`vulpus:skybound`) ou se precisa de outra solução.
- **Persistência:** hoje usamos `world.setDynamicProperty` (limite de ~32.000 caracteres por propriedade, guardamos JSON) e uma **ponte HTTP com um bot de Discord** (Python, SQLite, na Railway) que já sincroniza vínculo de conta, Caudas (moeda), XP e status. O banco **já foi derrubado por sobrecarga uma vez**, então qualquer consulta periódica precisa ser leve.
- **Proteções existentes:** lobby/spawn protegido, bases de clã protegidas (eventos `before` de quebrar, construir, interagir, dano, explosão), sistema de dono/staff com bypass.
- **Meta de capacidade:** **15 jogadores simultâneos** sem prejudicar o resto do servidor.
- **Voz:** o servidor tem voz de proximidade com alcance padrão de 64 blocos. **Não sei qual sistema** (descubra as opções comuns em Bedrock e o que cada uma permite: canais, grupos, alcance por script).
- **Interface:** formulários nativos (`ActionFormData`, `ModalFormData`, `MessageFormData`), JSON UI no resource pack, títulos/actionbar, `player.camera` (fade, etc.), partículas e sons.
- **Recompensas:** **somente cosméticos, títulos e conquistas.** Nada que dê vantagem de poder ou material para o resto do servidor.
- **Identidade do jogador:** hoje usamos o `player.id` do jogo e o vínculo com o Discord. Avalie se XUID está acessível em Script API e qual é a chave mais estável para propriedade de ilha.

## 2. O fluxo que o dono quer

1. **Portal no spawn** leva ao **ARCADE** (hub).
2. No **ARCADE** há **máquinas físicas de fliperama**. Interagir com a máquina de **minigames** abre um menu e leva o jogador ao **SKYBOUND** (futuramente também aos outros jogos: THE BACKROOMS e THE HUNTER, que são partidas individuais isoladas por slot).
3. O **SKYBOUND** é um mundo persistente e social: cada jogador tem uma **ilha pessoal**, pode convidar amigos, existem ilhas públicas de exploração e uma progressão chamada **Núcleo Celeste**.
4. Sair do Skybound ou do jogo sempre devolve o jogador ao **ARCADE**, diante da mesma máquina, e o arcade devolve ao spawn por uma saída.

## 3. O que quero saber — ARCADE (hub)

Para cada item: opções, recomendação, riscos e pseudocódigo quando fizer sentido.

1. **Portal do spawn:** como implementar um portal customizado em Bedrock (bloco customizado, região por script, entidade, estrutura com partículas), como detectar a entrada sem varrer todos os jogadores a cada tick, e como evitar bugs (empurrar de volta, cooldown, mobs).
2. **Onde fica o arcade:** dimensão própria × região distante na overworld × área sob o spawn. Prós e contras de cada um (carga de chunks, proteção, fuga, clima, ciclo de dia, `time`).
3. **Máquinas interativas:** bloco customizado × entidade customizada × bloco vanilla com script. Como detectar o clique (`playerInteractWithBlock`/`Entity`), abrir o menu e evitar duplo disparo. Como dar identidade visual a cada máquina (modelos no Blockbench, texturas, partículas, sons, emissividade).
4. **Fluxo de transição:** escurecer a tela (`player.camera.fade`, títulos, efeitos), som, teleporte entre dimensões, o que fazer com inventário, efeitos, modo de jogo e vida na entrada e na saída.
5. **Sessões e retorno seguro:** modelo de dados de sessão (id, jogador, jogo, slot, estado, horários, motivo de encerramento), regras para morte, desconexão, queda no vazio, reinício do servidor e abandono voluntário. Como garantir que **ninguém fique preso** no arcade ou no Skybound.
6. **Painel de recordes e vitrine de cosméticos no hub:** como atualizar placares/textos flutuantes sem custo alto (já usamos entidades de texto com `nameTag`).
7. **Capacidade:** como o hub e as máquinas se comportam com 15 jogadores, e o que limitar (entidades, partículas, scripts por tick).

## 4. O que quero saber — SKYBOUND

### 4.1 Arquitetura do mundo
1. Dimensão única compartilhada (`vulpus:skybound`) com **território lógico** de 5.000 blocos para cada lado do centro de cada ilha e espaçamento entre territórios. Avalie a ideia: grade com passo de 10.512 blocos. **Problemas de coordenadas distantes** (precisão de ponto flutuante, limites de mundo, geração de chunks, teleporte, partículas, sons, mapa). Proponha uma grade segura e quantas ilhas cabem de forma realista.
2. Como o mundo é "vazio": gerador de dimensão (void/flat), como carregar **só o que é usado**, `tickingarea`, `dimension.isChunkLoaded`, `forceload`, e quando chunks são descarregados.
3. **Criação da ilha:** carregar uma **estrutura** (`.mcstructure` via `structure.place`/`world.structureManager`) no centro do território, **automática no primeiro acesso × sob pedido × pela administração** (recomende uma). Como crescer a ilha conforme o Núcleo evolui (novas estruturas por nível, expansão por camadas).
4. **Ilhas públicas** (Fallen Desert, Greenhaven, Frostbound, The Forgotten): como separá-las, como **restaurar automaticamente** blocos quebrados (salvar/recarregar estrutura, fila de blocos alterados, intervalo), como proteger o conteúdo original e criar áreas de construção separadas.
5. **Queda e retorno seguro:** detectar queda no vazio, teleportar ao ponto de chegada da ilha atual com efeito suave, sem perda de itens.
6. **Ilha-Hub aérea** (praça com portais para ilha pessoal, ilhas públicas e visitas).

### 4.2 Propriedade e permissões
1. Modelo de dados do **registro de ilha** (id, dono, centro, ponto de chegada, visibilidade, administradores, construtores, visitantes autorizados, bloqueados, voz, nível do Núcleo, estatísticas). Dê o JSON e diga **onde guardar** (propriedades dinâmicas × banco na ponte), como fatiar para não estourar o limite, cache em memória e quando gravar.
2. Papéis: **Proprietário, Administrador, Construtor, Visitante.** Matriz **papel × ação** completa.
3. **Proteção completa no servidor**: liste **todos os eventos `before`/`after` e componentes** necessários para cobrir: colocar/quebrar blocos, abrir containers, portas/botões/alavancas, interagir com entidades e animais, explosões, pistões, fluxo de água/lava entre territórios, propagação de fogo, invocação de entidades, uso de itens especiais (baldes, ovos, tridente, pérola). Indique o que **não** é possível cancelar por script e a alternativa. Como tratar a fronteira entre territórios.
4. Visibilidade: privada, amigos, pública. Convites diretos por nome, expulsar, bloquear, histórico de visitas.
5. Regra para ilhas de jogadores **inativos** (arquivar, manter, apagar) com prós e contras.

### 4.3 Social e voz
1. **Fluxo de visita** (convite, aceite, teleporte, permissões temporárias, retorno) com formulários nativos.
2. **Voz por ilha:** pesquise as soluções reais para voz em servidor Bedrock (add-ons de voz, integração com Discord, apps externos), o que cada uma permite (canais/grupos por script?), e proponha uma arquitetura (por exemplo um módulo `VoiceBridge`) e um **plano B** (aumentar o alcance dentro da dimensão). Marque claramente o que é bloqueante.
3. Limite de visitantes simultâneos por ilha e impacto no desempenho.

### 4.4 Progressão e atividades
1. **Núcleo Celeste**: 8 a 10 níveis, o que cada nível desbloqueia (construção, materiais, áreas, decoração), como o jogador evolui por atividades (construir, explorar, receber visitas, pescar) **sem economia que vaze para o servidor principal**. Proponha a curva e a fórmula.
2. Atividades: pesca com peixes colecionáveis, piquenique, observatório, jardim, acampamento, música, fotografia. Como implementar as mais baratas primeiro.
3. Eventos climáticos pessoais/globais (chuva suave, pôr do sol, chuva de estrelas, aurora) em dimensão customizada: o que dá para controlar por script (`world.setTimeOfDay`, clima, partículas, fog/atmosfera por resource pack e por `dimension`).
4. Conquistas, títulos e cosméticos (ver o que o Script API permite para cosméticos e como integrar com nosso sistema).

### 4.5 Direção de arte e técnica
1. Estética **dreamcore calmo**: ilhas flutuantes, nuvens, cachoeiras que caem no vazio, pontes, luminárias. Como obter **céu e atmosfera próprios** por dimensão (fog, sky color, `biomes_client.json`/`dimension` no resource pack, sons ambientes) e quais partes exigem resource pack.
2. Como gerar **ilhas orgânicas** (não retangulares) de forma procedural ou via estruturas pré-construídas variadas, e se compensa fazer variantes sorteadas por jogador.

### 4.4 Desempenho e persistência
1. Estratégia de **tick/eventos**: o que rodar por evento, por intervalo e nunca por tick; orçamento por jogador; como evitar varreduras globais.
2. **Orçamento de dados**: quantos bytes por ilha, quantas ilhas cabem em propriedades dinâmicas, quando migrar para o banco da ponte, e um **protocolo leve** de sincronização (lotes, debounce, versão) que não derrube o banco.
3. Backup, migração e recuperação (o que acontece se o mundo corromper ou se a dimensão for recriada).
4. Segurança contra abusos: duplicação, teleporte forçado, exploits de fronteira, lag machines, spam de convites.

## 5. Entregáveis do seu documento

1. **Resumo executivo** (1 página): arquitetura recomendada do Arcade + Skybound em um diagrama de texto.
2. **Decisões recomendadas** (tabela): cada decisão, opção escolhida, motivo, risco, como validar.
3. **Modelos de dados** (JSON) e **máquinas de estado** (sessão, visita, convite, nível do Núcleo).
4. **Mapa de eventos e APIs** do Script API necessários, com status [CONFIRMADO]/[NÃO VERIFICADO] e versão.
5. **Pseudocódigo** das partes críticas: entrada por portal, interação com máquina, criação de ilha, proteção de território, visita com convite, queda no vazio, restauração de ilha pública.
6. **Plano de implementação em fases** (1. hub e portal, 2. sessões e retorno seguro, 3. Skybound base e propriedade, 4. proteção e visitas, 5. progressão e atividades, 6. voz), com critérios de pronto e riscos de cada fase.
7. **Plano de testes** em servidor real (casos felizes, bordas, desconexão, reinício, 15 jogadores, abuso).
8. **Lista de perguntas abertas** para o dono do projeto e **lista de riscos** ordenada por gravidade.
9. **Referências**: links oficiais e exemplos reais de add-ons/servidores que resolveram problemas parecidos.

Seja exaustivo, mas organizado. Prefira poucos detalhes **verificados** a muitos detalhes duvidosos.
