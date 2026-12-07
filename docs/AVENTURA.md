# VULPUS: Forgotten Depths (Daily Aventura)

Minigame roguelike 2D de visão de cima que vive no site (`/aventura/`, repositório SiteMine) e conversa com a API do bot (`/painel/api/aventura/*`).
É uma **modalidade do Daily**: o Daily tradicional (`/daily`, Jornada Vulpus, Caudas e Shards) continua igual.

## Arquitetura

| Camada | Onde | O que faz |
| --- | --- | --- |
| Núcleo compartilhado | `SiteMine/js/aventura-nucleo.js` e `BotVulpus/utils/aventura.py` | Gerador de masmorra por semente (mulberry32). **O mesmo algoritmo nos dois lados**; `tests/test_aventura.py` roda os dois (Node) e compara 70 sementes. |
| Motor | `SiteMine/js/aventura-motor.js` | Canvas 2D, sem dependências e sem imagens (tudo desenhado em código). Lógica separada do desenho: `tools/simular-aventura.cjs` joga partidas inteiras em Node. |
| Página | `SiteMine/src/paginas/aventura.html`, `js/aventura.js`, `css/aventura.css` | Menu, partida, controles (teclado, mouse, toque com joystick), pausa, "PARAR POR AQUI", resumo. |
| API | `site_api/aventura.py` | Sessão, formato, limite de pedidos. Sem regra de negócio. |
| Regras | `utils/aventura.py`, `utils/aventura_servico.py` | Validação de sala, tempo mínimo, conquistas, ligação com o Daily. |
| Banco | `database/aventura.py`, migração 66 | Partidas, consumo diário, perfil de recordes. |
| Rotina | `cogs/aventura.py` | A cada 2 min fecha partidas vencidas e refaz Daily que falhou. Sem comando próprio (o Discord limita a 100 comandos raiz): o acesso é o botão do painel do `/daily`. |

## Como o Daily se integra (decisão central)

- **Escolher uma modalidade consome a outra.** Começar o Daily (Aventura) reserva o dia; o botão "Resgatar Daily" do Discord avisa que a partida de hoje está em andamento. Depois que a partida fecha, o `/daily` já consta como resgatado. Se o Daily tradicional foi resgatado antes, a Aventura vale só como treino.
- **Nada é pago em dobro.** O Daily tradicional (Caudas base com sequência + Shards/Jornada) é pago **uma vez, ao fechar a partida**, reaproveitando exatamente `Economia.resgatar_caudas_info` e `banco.jornada_resgatar` (cada um com a trava do dia). Streak, histórico, bônus Kitsune e bônus de pings continuam valendo.
- **Morrer não apaga a sequência.** Morte, extração, vitória e tempo esgotado pagam o Daily. A diferença está só nas Caudas **da aventura**.
- **Recompensas**: temporárias (acumulando na partida) → garantidas (pagas ao parar por aqui ou vencer) → perdidas (morte ou tempo) → limitadas (passaram do teto do dia).
- **Treino livre** (`modo = livre`): mesma masmorra, sem Caudas e sem gastar o Daily; conta para recordes e conquistas.

## Economia e teto diário (análise)

Fontes atuais de Caudas: Daily 100 a 160/dia (base 100, +10 por dia de sequência até 7, +bônus Kitsune configurável), mensagens, eventos, jogos (Mines com aposta máxima de 500). O valor de referência do pedido (60) é **37% a 60% de um Daily**, não dobra a economia e não vira a fonte principal.

- Ajustes por servidor (`/config`, chaves em `config.AJUSTES`): `aventura_limite_dia` (60), `aventura_bonus_vitoria` (10), `aventura_duracao_min` (45), `aventura_ativa` (1 = ligado; 0 desliga partidas novas sem mexer nas em andamento).
- O teto conta **só o que a Aventura rende**. O Daily tradicional é pago à parte (e aparece no extrato com tipo `daily`; o da Aventura com tipo `aventura`). O total máximo de um dia fica: Daily (100 a 160+bônus) + até 60 da Aventura.
- Valor da masmorra: 40 a 90 Caudas por masmorra (testado em 70 sementes), então o teto de 60 realmente corta quem limpa tudo e vence (resta o bônus de vitória e as conquistas). Quem para cedo leva menos.
- Contabilidade: `aventura_dia` guarda o que cada pessoa já ganhou por dia; o crédito e o consumo do dia saem **na mesma transação** que fecha a partida.

## Integridade e segurança

O servidor **nunca confia no cliente**:
- Semente sorteada no servidor (`secrets.randbits(32)`), id de partida aleatório (96 bits), uma partida ativa por pessoa (índice único parcial no banco) e uma de Daily por dia (outro índice único).
- O valor de cada sala vem da semente que o servidor gera de novo; o cliente só diz "limpei a sala X". O servidor confere: a sala existe, é vizinha de uma já limpa, não é repetida, passou o **tempo mínimo humano** desde o último checkpoint (2 s + 1,2 s por inimigo; 12 s no chefe) e, se for altar, que a relíquia escolhida está entre as 3 ofertadas.
- A conferência roda **dentro da transação**, com o estado fresco: dois pedidos simultâneos para a mesma sala contam uma vez (testado).
- Encerramento atômico: `UPDATE ... WHERE estado = 'ativa'` + conferência de `rowcount`; repetir o fim devolve o resultado gravado e **não paga de novo** (testado com 5 pedidos simultâneos). Vitória exige o chefe limpo no registro do servidor.
- Duração máxima da partida (45 min, configurável); partida vencida é fechada como morte pela rotina e pelo primeiro acesso da pessoa. Limite de pedidos por IP e por usuário. Sessões de visitantes não acessam a API.
- Vida e relíquias que o cliente manda são só para **retomar** a partida (não valem recompensa).

### Limitações conhecidas (honestas)

1. **O combate acontece no navegador.** Quem automatizar o cliente consegue "limpar" salas na velocidade mínima permitida, sem jogar de verdade. Não consegue passar do teto diário, pular salas, repetir recompensa nem inventar valor. Não existe como provar combate sem simular tudo no servidor (custo e complexidade fora do escopo); o teto de 60 Caudas/dia é o limite do dano possível.
2. A vida (HP) enviada nos checkpoints não é verificada; só afeta a retomada.
3. O tempo mínimo é uma estimativa por tipo de sala: um jogador muito rápido pode ser pedido a esperar alguns segundos (o jogo tenta de novo sozinho).
4. Se o Daily começa antes da meia-noite e fecha depois, o Daily pago é o do dia em que a partida fecha (a rotina usa o relógio no momento do pagamento).
5. Pessoas que saem do servidor no meio do caminho ficam com o Daily pendente até voltar.

## API

`GET /painel/api/aventura/estado` → disponibilidade do Daily, teto, partida ativa (+ masmorra), perfil, conquistas, histórico.
`POST /iniciar {modo: "daily"|"livre"}` → `{partida, masmorra, limite}`.
`POST /sala {id, sala, hp, hp_max, reliquia?}` → partida atualizada; erros: `sala_invalida`, `sala_repetida`, `sala_inacessivel`, `rapido_demais` (com `espere_ms`), `reliquia_invalida`, `partida_encerrada`, `expirada`.
`POST /finalizar {id, desfecho: "extrair"|"morte"|"vitoria", confirmar?}` (extrair exige `confirmar: true`) → resumo, Daily pago, conquistas novas, teto, sequência, saldo.

## Jogo

Controles: WASD anda; setas, mouse ou botão Atacar atiram; espaço/Shift desliza (invulnerável 0,28 s, recarga 1,6 s); Esc/P pausa. No celular: joystick virtual, Atacar (mira no inimigo mais próximo), Deslizar e Pausa, tudo com Pointer Events, `touch-action: none` e sem gestos do navegador.

Masmorra: 9 a 11 salas em grade 7x7, sempre conectada; tipos: início, combate, tesouro (baú), recompensa (altar de 3 relíquias), desafio (dois bandos) e chefe. Inimigos: Limo de Musgo (persegue), Lanterna Vazia (atira a distância), Javali Rúnico (marca e investe), Vaga-lume Corrompido (orbita e dispara em cruz) e o Guardião da Raiz Antiga (duas fases: rajadas radiais, invocação, investida). 9 relíquias de 3 raridades, que valem só na partida. Acessibilidade: pausa automática em segundo plano, opção "menos movimento" (respeita `prefers-reduced-motion`), sons opcionais e desligados por padrão.

## Testes

- `tests/test_aventura.py` (núcleo, paridade servidor/navegador, validação de sala, conquistas)
- `tests/test_site_aventura.py` (fluxo da API, anti-duplicação, concorrência, teto, morte, expiração, treino)
- `SiteMine/tools/simular-aventura.cjs` (10 partidas completas de robô, morte, retomada)
- Conferências do site: `node tools/gerar.mjs --conferir`, `node tools/conferir.mjs`.
