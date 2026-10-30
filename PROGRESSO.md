# PROGRESSO — Kiza (bot do VULPUS)

> Se a conversa for interrompida e você escrever **"continue"**, leia este arquivo
> e retome do primeiro item não marcado. Não refaça o que já está `[x]`.

## Árvore do projeto

```
kiza/
├── main.py                  # entrada: Bot, árvore de comandos, tratamento global de erros
├── config.py                # env + constantes (moeda, cores, ajustes padrão, permissões)
├── textos.py                # TODOS os textos fixos (voz da Kiza)
├── database/                # ÚNICO pacote que acessa o SQLite (__init__ = infra; mixins por assunto)
├── migrations.py            # migrações versionadas
├── requirements.txt / requirements-dev.txt
├── .env.example / .gitignore / railway.json
├── README.md / PROGRESSO.md
├── utils/
│   ├── permissoes.py        # níveis 0-3, checks, erros
│   ├── helpers.py           # embeds, durações, logs, publicar painéis, XP
│   ├── jogos.py             # matemática do Mines (funções puras)
│   └── views.py             # BaseView / DonoView
├── cogs/
│   ├── configuracao.py      # /setup, /configuracao, /ajustes
│   ├── entrada.py           # boas-vindas, adeus, autorole, regras, verificação
│   ├── cargos.py            # painel de cargos (cores, gênero, DM, idade)
│   ├── tickets.py           # tickets + SLA
│   ├── logs.py              # logs gerais
│   ├── moderacao.py         # warn/timeout/kick/ban/limpar + casos
│   ├── automod.py           # antispam, convites, links, menções, /raid
│   ├── canais.py            # /canal-regra + sugestões
│   ├── xp.py                # XP, níveis, /rank, /ranking
│   ├── economia.py          # /daily /perfil /saldo /pagar /economia-admin
│   ├── casamento.py         # união de toca (com reembolso e expiração)
│   ├── mines.py             # mini-game por diversão
│   ├── geral.py             # /ajuda, /status
│   ├── fidelidade.py        # /fidelidade, pedido de rank, contagem de boas-vindas/publicações
│   └── manutencao.py        # backup diário
├── cogs_minecraft/          # reservado (ENABLE_MINECRAFT=false)
└── tests/                   # test_database.py, test_helpers.py, test_bump.py, test_fidelidade.py, conftest.py
```

## Checklist

### Bloco 1 — Fundação
- [x] config.py
- [x] textos.py
- [x] migrations.py
- [x] database.py
- [x] utils/ (permissoes, helpers, views)
- [x] main.py
- [x] requirements, .env.example, .gitignore, railway.json

### Bloco 2 — MVP
- [x] cogs/configuracao.py (/setup, /configuracao, /ajustes)
- [x] cogs/entrada.py
- [x] cogs/cargos.py
- [x] cogs/tickets.py
- [x] cogs/logs.py
- [x] cogs/moderacao.py
- [x] cogs/geral.py
- [x] cogs/manutencao.py

### Bloco 3 — Engajamento
- [x] cogs/xp.py
- [x] cogs/economia.py
- [x] cogs/casamento.py
- [x] cogs/mines.py
- [x] cogs/canais.py
- [x] cogs/automod.py

### Bloco 4 — Docs e testes
- [x] tests/
- [x] cogs_minecraft/
- [x] README.md
- [x] Verificações (py_compile, checagem estática, testes do banco)

### Bloco 5 — Fidelidade e Porteiro (v1.4.0)
- [x] Marcação fantasma no canal de verificação ao entrar (`ping_verificacao` em /ajustes)
- [x] Cargo Porteiro: botão no /setup (Cargos base) e menção nas boas-vindas
- [x] Migração 4: contadores de fidelidade (com bumps antigos importados), entradas recentes, boas-vindas dadas, publicações, avaliação de denúncia
- [x] Contagem automática: bumps, boas-vindas, denúncias aprovadas, publicações (+ nível de XP)
- [x] /fidelidade, /fidelidade-ranking (staff), /fidelidade-ajustar (admin); metas `helper_*` em /ajustes
- [x] Tíquete "Solicitar rank" com quadro e botões Promover/Recusar; tíquete de denúncia com Aprovar/Rejeitar
- [x] /setup → Publicações (canais que contam); /configuracao mostra Porteiro, Helper e publicações
- [x] Textos, /ajuda, vitrine de comandos, FAQ, changelog 1.4.0, README; testes em tests/test_fidelidade.py
- [x] Revisão: anti-farm de boas-vindas (conta < 7 dias, quem volta, "bem-vindos" genérico só para os 3 últimos), publicações até 2/dia e desconto em 24 h com histórico, detalhe para a staff no /fidelidade, motivo obrigatório no /fidelidade-ajustar, decisão do pedido de rank gravada (sem clique duplo), Porteiro mencionável e sem cargo duplicado, mensagens apagadas só vão ao banco se forem de canal de publicação, avisos do cargo Helper no /configuracao

### Bloco 6 — Ponte com o servidor de Minecraft (v1.10.0)
- [x] Migração 5: `mc_vinculos`, `mc_codigos`, `mc_sync` (soma idempotente), `mc_chat`, `mc_historico`
- [x] `cogs_minecraft/ponte.py`: servidor HTTP (aiohttp) com token, rotas de vínculo, soma, eventos, status e chat
- [x] `cogs_minecraft/embeds.py`: embeds de entrada, saída, morte, sequência, nível, conquista, clãs, guerras, login e os painéis
- [x] Comandos `/minecraft vincular`, `conta`, `desvincular` (staff) e `painel` (admin); painel de login com botões e modal
- [x] Canais: chat-bridge, ip-e-porta, histórico e log-in (ids padrão em `config.MC_CANAIS_PADRAO`, `/setup` pode trocar)
- [x] Textos, /ajuda, vitrine de comandos, FAQ, changelog 1.5.0, README; XP por mensagem menor; testes em tests/test_ponte_minecraft.py

### Bloco 7 — Apoio por PIX (v1.11.0)
- [x] Migração 9: `pagamentos` (PIX de Kitsune e doações, só vale uma vez) e `metas`
- [x] `utils/pix.py`: provedor Mercado Pago (cobrança com copia e cola e QR, consulta, assinatura do webhook); sempre confere o pagamento na API
- [x] `cogs/apoio.py`: `/kitsune`, `/doar`, `/apoiar`, `/meta`, `/apoio`; painel e mural no canal de doações; laço de 15 s que confere pendentes; reentrega do que ficou pago e não entregue
- [x] Ponte: `POST /pix/webhook` (sem o token da ponte; só manda conferir) e `/mc/sync` entrega o Kitsune comprado ao jogo (`kitsune_conceder` / `kitsune_ok`)
- [x] Addon: `concederPorCompra` (selo com prazo vindo do Discord); textos sem "booster"
- [x] Boost não dá mais Kitsune (texto do painel, FAQ e changelog 1.11.0); testes em tests/test_apoio.py

### Bloco 8 — Pings, enquetes do servidor e painéis que se atualizam sozinhos (v1.18.0)
- [x] **Pings** (`cogs/pings.py`): 10 avisos escolhidos por botão num painel no canal de pings (`/pings configurar` cria os cargos e publica; `/pings painel`; `/pings meus`). O bump virou um ping (cargo `cargo_bump`); o convite antigo do canal de cargos passa a apontar para lá
- [x] **Bônus no daily**: cada ping ligado soma `ping_daily_caudas` e `ping_daily_xp` (padrão 10 e 10, em `/ajustes`) no `/daily` do Discord e na diária do Minecraft; soma e acumula. Pago uma vez por origem (`dc`/`mc`) e dia (tabela `ping_bonus`, migração 24). O jogo manda o último dia de diária no `/mc/sync` (`diaria`) e recebe `ping_bonus` na resposta
- [x] **Enquetes do servidor** (`cogs/kitsune_extras.py`): `/votacao configurar` cria o canal; `/votacao criar` posta lá por padrão, abre um tópico de conversa e, ao fim, publica o resultado como **sugestão**. Só Kitsunes votam
- [x] **Painéis fixos que se atualizam**: `cogs/vitrine.py` guarda a assinatura do conteúdo e edita infos, Kitsune, lore, comandos, dúvidas, changelog e pings quando algo muda (ajuste `vitrine_auto`); `/vitrine atualizar` força
- [x] **Textos desatualizados** corrigidos (Minecraft "sendo preparado", vantagens do Kitsune, comandos, dúvidas, infos) e **lore**: capítulo VI (Hanami), no canal `config.CANAIS_PADRAO_ID["lore"]`
- [x] **Log do modo Staff**: o addon não enviava o evento `staff_modo` (faltava em `TIPOS` de `ponte_chat.js`); corrigido, com teste (`tests/test_ponte_tipos_addon.py`)
- [x] Testes: `tests/test_pings.py` (bônus, pagamento único, enquetes, canal da lore). Suíte inteira: 450 passando
