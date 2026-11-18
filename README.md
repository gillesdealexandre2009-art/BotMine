# 🦊 Kiza — bot do servidor VULPUS

Bot de comunidade (Python 3.11+, discord.py 2.x, SQLite). **Cérebro (IA de conversa, opcional):** com `CEREBRO_API_KEY` (Groq, plano grátis, modelo `openai/gpt-oss-120b`) ou `ANTHROPIC_API_KEY` definida a Kiza conversa de verdade (cog `cerebro`: humor do dia, memória por pessoa, `/memoria ver|esquecer`, desenhos). Desenhos podem usar outro provedor com `DESENHO_API_KEY` (Gemini grátis). Se a IA estiver fora ou no limite, ela responde com frases prontas por assunto (`textos.py`). `/status` mostra a saúde do cérebro. Independente do SONHE (token, banco e config próprios).

**Variáveis opcionais:** `CEREBRO_API_KEY`, `CEREBRO_API_URL`, `CEREBRO_MODELO`, `DESENHO_API_KEY`, `DESENHO_MODELO`, `BACKUP_ENVIAR_DISCORD=true` (copia o backup diário para o canal de logs da staff).

**Módulos:** entrada (boas-vindas, adeus, autorole, regras, verificação) · painel de cargos · tickets · moderação e casos ·
automod e modo raid · logs · regras por canal e sugestões · XP e níveis · economia · união de toca · Mines · fidelidade e pedido de rank (caminho até Helper) · quiz, forca e missões diárias · figurinhas · `/ajuda` `/status` · backup e resumo semanal da staff.

## 1. Discord Developer Portal (uma vez)
1. Crie o aplicativo → **Bot** → *Reset Token* (guarde o token, ele vira `DISCORD_TOKEN`).
2. Em **Privileged Gateway Intents**, ative **Server Members Intent** e **Message Content Intent** (sem isso o bot não sobe/não funciona).
3. Convite (troque `SEU_CLIENT_ID`; **não** pede Administrador):
   `https://discord.com/oauth2/authorize?client_id=SEU_CLIENT_ID&scope=bot%20applications.commands&permissions=1426197966038`

## 2. Rodar localmente (opcional)
```bash
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
cp .env.example .env                                   # preencha DISCORD_TOKEN (e DEV_GUILD_ID p/ comandos instantâneos)
python main.py
pytest -q                                              # testes do banco e das funções puras
```

## 3. Deploy no Railway
1. Suba este projeto para um repositório (o `.gitignore` já protege `.env` e `*.db`) e crie um projeto no Railway a partir dele.
2. **Volume:** no serviço, *Add Volume* e monte em **`/data`**.
3. **Variáveis:** `DISCORD_TOKEN=<token>` e `DATABASE_PATH=/data/kiza.db`.
4. O comando de início é `python main.py` (já em `railway.json`). Se a Railway escolher uma versão antiga do Python, defina `NIXPACKS_PYTHON_VERSION=3.12`.
5. Backups diários vão para `/data/backups` (retenção 7). Estão no mesmo volume: de vez em quando baixe uma cópia (`/backup` cria uma na hora).

## 4. Primeiros passos no servidor
1. **Suba o cargo da Kiza** na lista de cargos, acima de Visitante, Membro, cores e demais cargos que ela precisa dar/tirar.
2. Rode **`/setup`** (só admin/dono) e configure, nesta ordem: 🛡️ *Níveis de permissão* (mapeie Helper, Helper | Header, Staff, Staff | Header, Admin…) → 🎭 *Cargos base* (Visitante, Membro, Kitsune, Helper; botão **Criar cargo Porteiro**) → 📺 *Canais* → 🎨 *Painel de cargos* → ⭐ *Cargos de XP* (opcional) → 📸 *Publicações* (canais que contam na fidelidade).
3. Em **📤 Publicar painéis**, publique regras, verificação, painel de cargos, tickets e o aviso fixo. Republicar **edita** a mensagem anterior (não duplica).
4. Em **🔒 Visibilidade**, escolha um nível (Público/Membro/Helper/Staff/Admin) e a categoria ou canal, depois clique em **Aplicar permissões** — a Kiza ajusta `Ver Canal`/`Enviar Mensagens` de verdade, sem apagar overwrites de outras pessoas/bots que já existam nesse canal.
5. Rode **`/configuracao`**: mostra o que falta, permissões que faltam à Kiza e cargos acima do dela. Ajuste números com **`/ajustes`**.

### Servidor já com tudo criado (como o VULPUS)?
Se os canais e cargos já existem, preencher o `/setup` cargo a cargo é tedioso. Em vez disso:
1. Copie `seed_vulpus.json`, troque os IDs pelos do seu servidor (mesmo formato).
2. Rode `python seed_apply.py seu_arquivo.json` **antes de** rodar o bot pela primeira vez (ou com o bot parado) — isso só grava configuração no banco, não toca no Discord.
3. Suba o bot, rode `/configuracao` para conferir hierarquia de cargos, e `/setup` → **Visibilidade** → **Aplicar permissões** para as permissões valerem de verdade.

## 5. Comandos por nível
| Nível | Comandos |
|---|---|
| Todos | `/ajuda` `/status` |
| Membro | `/perfil` `/rank` `/ranking` `/fidelidade` `/info` `/daily` `/saldo` `/pagar` `/mines jogar` `/casamento …` + painel de cargos e tickets |
| 1 Helper | `/warn` `/avisos` `/caso` |
| 2 Staff | `/timeout` `/remover-timeout` `/kick` `/limpar` `/remover-aviso` `/fidelidade-ranking`, atender tickets, aprovar denúncias e pedidos de rank, ver logs |
| 3 Admin | `/ban` `/unban` `/setup` `/configuracao` `/ajustes` `/raid` `/canal-regra` `/economia-admin` `/backup` `/fidelidade-ajustar` `/administracao setup` `/administracao manuais` |
| Header | `/equipe` (e Admin). **Header Staff** conta como Staff e **Header Helper** como Helper, com extras de líder: o Header Staff vê todos os tíquetes e o Header Helper vê e decide os de *Solicitar rank*. Os cargos se definem em `/setup` (cargos base). |

**Hierarquia:** Dono › Admin › Header Staff › Staff › Header Helper › Helper. O Header não é um nível novo (os níveis 1 a 3 continuam iguais): é Staff ou Helper com cargo extra.

### 5.1 Administração da equipe (cog `administracao`)
- `/administracao setup [header_staff] [header_helper]` (Admin): mostra uma prévia e, com **Criar agora**, cria as categorias **Cantinho STAFF**, **Cantinho HELPER** e **Cantinho HEADERS** (manual, chat, mídias, call e, na Staff, o log do modo Staff), cada uma visível só para os cargos certos, e posta os manuais em embed. Pode rodar de novo sem duplicar (os ids ficam em `config_guild`).
- `/administracao manuais` (Admin): atualiza os manuais depois de mudar `textos_admin.py`.
- `/equipe` (Header ou Admin): quem está na equipe, quem ligou a conta do jogo e o uso do modo Staff nos últimos 7 dias (tabela `adm_atividade`, migração 20).
- **Ponte de cargos:** o Discord manda. O `/mc/sync` devolve `cargo` (`staff_header`, `staff`, `helper_header`, `helper` ou `null`) e o jogo põe a tag. Admin e Dono nunca vêm do Discord. Detalhes em `cogs_minecraft/README.md`.
- Os textos dos manuais ficam em `textos_admin.py` (e o resumo de dentro do jogo em `addon/vulpus_bp/scripts/textos/manual_equipe.js`): `tests/test_administracao.py` confere que todo comando citado existe.

### 5.2 Incidentes, denúncias e histórico de blocos (cog `incidentes`)
Denúncias do jogo (`/vulpus:denunciar`), alertas dos detectores (X-ray, dupe) e investigações da equipe são **incidentes**: informação para investigar, **nunca prova nem punição automática**. Cada um vira um embed em **🚨・incidentes** (criado por `/administracao setup`) com botões (Assumir, Em análise, Evidência insuficiente, Confirmada, Não confirmada, Encerrar; conclusões exigem justificativa) e fica no SQLite com histórico de decisões.
- Comandos (Staff): `/incidente ver|listar|historico|nota|relacionar|duplicada|abrir|blocos|abusos`. `/incidente blocos` consulta quem colocou, quebrou ou abriu o quê, onde e quando.
- Ajustes (`/ajustes`): `denuncia_ligada`, `denuncia_limite_hora` (5), `denuncia_intervalo_seg` (60), `blocos_retencao_dias` (30), `incidente_retencao_dias` (365, depois disso o denunciante e a descrição são apagados).
- O denunciante recebe "registrada" e depois "analisada" (sem o resultado). Rotas da ponte: veja `cogs_minecraft/README.md`.
- Spec completa, limitações e procedimento de investigação: `addon/docs/spec/06_spec_incidentes.md`.

## 6. Padrões que eu decidi (ajuste quando quiser)
Tudo numérico abaixo muda em **`/ajustes`**; textos em **`textos.py`**; moeda e cores em **`config.py`**.

**Permissões**
- (PADRÃO) Helper: `/warn`, `/avisos`, `/caso`. Staff: timeout, kick, limpar, remover aviso, tickets, logs. Admin: ban/unban, `/setup`, `/configuracao`, `/ajustes`, `/raid`, `/canal-regra`, economia administrativa, `/backup`.
- (PADRÃO) O **dono** e quem tem **Administrador** do Discord contam como Admin (evita ficar trancado antes de mapear cargos). Cargos "Header" contam como o cargo-base (você os mapeia no mesmo nível).
- (PADRÃO) Ninguém age sobre quem tem nível igual ou maior (exceto o dono). Tickets: só Staff ou acima atendem.
- (PADRÃO) XP, economia, Mines, união, painel de cargos e tickets só para **Membros** verificados; com o cargo Membro não configurado, essas funções ficam desligadas com mensagem clara.

**Entrada e cargos**
- (PADRÃO) Boas-vindas pingam o novo membro e o cargo **Porteiro** (se configurado); verificação por botão troca Visitante → Membro. Sem escolha de idade/gênero na entrada.
- (PADRÃO) Quem entra é marcado no canal de verificação e a marcação some em 3 s (a notificação fica e leva a pessoa até lá). Desliga com `ping_verificacao = 0` em `/ajustes`. Não roda em modo raid nem para bots.
- (PADRÃO) Painel de cargos com 4 grupos (cores, gênero, DM, faixa etária), um cargo ativo por grupo, até 24 cargos por grupo. `+18/-18` são só identificação.
- (PADRÃO) Regras do servidor: 8 regras-modelo em `textos.py` (edite à vontade).

**Economia e jogos**
- (PADRÃO) Moeda **Caudas 🦊** (uma constante em `config.py`). Kitsune: **+25% XP** e **+10% no daily**; nenhum comando extra.
- (PADRÃO) XP 15–25 por mensagem a cada 60 s (5n²+50n+100 para subir do nível n); mensagens curtas ou repetidas não rendem. Degraus de cargo de XP configuráveis nos níveis 5/10/20/35/50.
- (PADRÃO) Daily 100 + 10 por dia de sequência (até 7 dias). `/pagar` até 5000 por vez. Cooldowns nos comandos de economia.
- (PADRÃO) **Mines** só por diversão: aposta 10–500, cooldown 30 s, 1–8 minas (padrão 3), margem da casa 3%, se o tempo (5 min) acabar **resgata sozinho**, apostas interrompidas por reinício são **devolvidas**.
- (PADRÃO) **Casamento** vira "**dupla de toca**" (título de brincadeira, sem nenhum tom romântico, por causa dos menores). Custo 2000, um pedido por pessoa, expira em 24 h, tudo que não vira dupla **devolve** o valor, divórcio é grátis.
- Toda mudança de saldo passa por débito atômico e grava o livro-razão imutável (`transacoes`).

**Moderação e automod**
- (PADRÃO) 3 avisos ativos → timeout de 30 min (e a cada múltiplo de 3). Cada ação vira um caso numerado no canal de logs de moderação; DM ao punido quando possível.
- (PADRÃO) Automod: antispam (mais de 6 mensagens em 8 s, ou 4 iguais), convites bloqueados, links liberados, mais de 5 menções; 3 infrações em 2 min → timeout de 5 min e limpeza das últimas mensagens. Ignora Staff+. Tudo com log.
- (PADRÃO) Modo raid ligado = novos membros são **expulsos** (com DM explicando) e registrados no log.

**Tickets e logs**
- (PADRÃO) Categorias: Dúvida, Denúncia, Parceria, Outro, Solicitar rank; 1 aberto por pessoa por categoria; a staff é mencionada ao abrir; lembrete se ninguém assumir em 60 min.
- (PADRÃO) Denúncia tem botões **Aprovar denúncia** / **Rejeitar** (só Staff+, nunca na própria denúncia; só a primeira avaliação vale). Aprovar soma 1 na fidelidade de quem denunciou.
- (PADRÃO) Transcrição vai para o canal de **logs de moderação**. Sem canal de logs, a Kiza **avisa antes de fechar**; se não conseguir salvar a transcrição, **não apaga** o ticket.
- (PADRÃO) Logs gerais: entradas/saídas, mensagens editadas/apagadas (só as que a Kiza viu), cargos e apelidos.

**Visibilidade e permissões**
- (PADRÃO) 5 níveis (Público, Membro, Helper, Staff, Admin). Público = todo mundo enxerga, mas só Staff/Admin postam (padrão de "anúncio"); os demais negam `Ver Canal` para quem não atinge o nível. A Kiza nunca sobrescreve o overwrite inteiro do canal — só mexe no dela e nos cargos que você escolheu, deixando o resto (outros bots, pessoas específicas) intacto.

**Canais e infraestrutura**
- (PADRÃO) `so_anexos` aceita anexo, figurinha ou link; regras de canal não valem dentro de threads; sugestões recebem ✅/❌ e uma thread. Pérolas/caos/lore só têm reação automática opcional (`/canal-regra`).
- (PADRÃO) Sem comandos de prefixo (só slash e menção). Comandos sincronizados globalmente na inicialização (use `DEV_GUILD_ID` para testar).
- (PADRÃO) `allowed_mentions` global: `@everyone` e cargos **desligados**; só menções a usuários.
- (PADRÃO) Backup diário com retenção de 7; não cria outro se já existe um com menos de 20 h.

## 7. Fidelidade, Porteiro e pedido de rank (v1.4.0)
**Porteiro.** Em `/setup` → 🎭 *Cargos base*, o botão **Criar cargo Porteiro** cria `🚪 Porteiro` (laranja, mencionável) ou reaproveita um cargo que já tenha "porteiro" no nome. As boas-vindas passam a marcar o novato **e** o Porteiro. Os membros **não** pegam o Porteiro sozinhos: a staff dá à mão para quem vai receber a galera (Helpers, Staff…).

**Fidelidade (`/fidelidade [membro]`).** A Kiza conta sozinha, por pessoa, o que vale para virar Helper:
| Requisito | Como conta | Meta padrão (`/ajustes`) |
|---|---|---|
| 🚀 Bumps | cada `/bump` do DISBOARD que a Kiza agradece (os bumps antigos foram importados) | `helper_bumps` = 10 |
| 👋 Boas-vindas | mensagem no canal de boas-vindas até 15 min depois de alguém entrar, marcando/respondendo o novato ou dizendo "bem-vindo(a)"/"boas-vindas"; 1 por par (você, novato); se o novato sair em menos de 1 min, desconta; quem entrou há menos de 15 min não conta. Anti-farm: novato com conta do Discord de menos de 7 dias ou que está **voltando** (já tinha XP ou já foi saudado antes) não conta; "bem-vindos" sem marcar ninguém vale só para os 3 últimos que chegaram | `helper_boas_vindas` = 15 |
| 🚨 Denúncias aprovadas | botão **Aprovar denúncia** no tíquete | `helper_denuncias` = 2 |
| 📸 Publicações | mensagem com imagem, vídeo ou link (ou post novo em fórum) nos canais de 📸 *Publicações* do `/setup`; no máximo 2 a cada 24 h, com 10 min entre elas; apagou em menos de 24 h, desconta | `helper_publicacoes` = 5 |
| ⭐ Nível de XP | o nível do `/rank` | `helper_nivel` = 5 |
| 📅 Dias no servidor | desde que a pessoa entrou (sair e voltar zera) | `helper_dias` = 30 |

Qualquer pessoa vê o quadro de qualquer outra (é motivador). Quando alguém da Staff+ usa `/fidelidade`, recebe também (só para si) **de onde vieram os números**: os últimos novatos saudados (idade da conta, se verificou ou saiu) e os links das últimas publicações. Staff: `/fidelidade-ranking` (top 10 por % do caminho; quem já é da equipe fica de fora). Admin: `/fidelidade-ajustar membro tipo quantidade motivo [modo]` (Somar, padrão, ou Definir) para corrigir ou importar números; o motivo é obrigatório e tudo vai para o log de moderação.

**Pedido de rank.** Tíquete **🎖️ Solicitar rank**: a Kiza posta o quadro de fidelidade de quem abriu (✅/❌ e o que falta) e os botões **Promover a Helper** / **Recusar** (só Staff+, nunca no próprio pedido; vale só a primeira decisão). Dá para abrir mesmo sem bater tudo. Promover dá o cargo Helper de `/setup` → *Cargos base* (precisa estar abaixo do cargo da Kiza e de quem clicou, e não pode ter Administrador, Gerenciar Servidor ou Gerenciar Cargos) e registra no log com os requisitos daquele momento. Mapeie o mesmo cargo como **Helper** em *Níveis de permissão*, senão a pessoa ganha o cargo mas não os comandos de Helper; o `/configuracao` avisa.

**Passo a passo da staff:** `/setup` → *Cargos base* → **Criar cargo Porteiro** e escolher o cargo **Helper** → *Publicações* → marcar os canais → *Publicar painéis* → **Tickets** (para aparecer o botão novo) → dar o Porteiro para quem recebe a galera → conferir `/configuracao`.

## 7.1 Presença da Kiza (cog `presenca`, precisa do cérebro ligado)
A Kiza posta sozinha: **desenho do dia** no canal de mídias, **lembrete a cada 2 dias** no canal de publicações (postar o servidor nas redes e colar o link: cada link vale +1 na fidelidade) e **capítulo da lore todo mês** no canal de lore (o do `/setup`, ou um canal com "lore" no nome). IDs padrão em `config.py` (`CANAL_MIDIAS_ID`, `CANAL_PUBLICACOES_ID`); o canal de publicações só é usado se o nome tiver "public". Admin: `/kiza-postar` testa na hora sem mexer na agenda.

## 8. Ponte com o servidor de Minecraft (v1.10.0)
A Kiza conversa com o servidor por uma porta HTTP própria (`cogs_minecraft/ponte.py`), protegida por um segredo. O que ela faz:

| Canal (chave do `/setup`) | O que aparece |
|---|---|
| 💬 chat-bridge (`mc_chat`) | mensagens do jogo **como se o jogador tivesse falado** (um webhook "Vulpus Chat" com o nome do jogador; foto do Discord só para Kitsune, os outros ganham uma cara cinza), quem entra e sai, mortes e sequências de abates; o que se escreve ali vai para o jogo. Sem permissão de webhook, a Kiza posta a linha normal |
| 🚪 ip-e-porta (`mc_ip`) | painel com os dois endereços, o passo a passo e quem está jogando agora (atualizado sozinho) |
| 📖 histórico (`mc_historico`) | clãs que nascem e se despedem; guerras que começam e como terminam |
| ✅ log-in (`mc_login`) | só o painel com botões (**Vincular conta**, **Minha conta**, **Como funciona**): nada de registro neste canal. Logins, logouts, vínculos, desvínculos e códigos recusados vão para os **logs gerais** da staff (`/setup`); sem esse canal configurado, não registra |

Sem configurar nada no `/setup`, ela usa os ids padrão de `config.MC_CANAIS_PADRAO`. Os painéis são publicados (ou editados) sozinhos; `/minecraft painel` (admin) força.

**Vínculo (login).** No jogo, quem não ligou a conta fica com a tela preta e um código de 6 letras (vale 15 min). No Discord: `/minecraft vincular` ou o botão do canal de login. Uma conta do jogo por pessoa e vice-versa; 5 códigos errados em 10 min bloqueiam por um tempo. `/minecraft conta [membro]` mostra a conta ligada. Staff: `/minecraft desvincular membro` (o saldo e o XP ficam no Discord). O vínculo é reconhecido pelo id do jogador e, se o id mudar, pelo nome; nada é apagado numa atualização (tabelas `mc_*`, migração 5).

**Caudas e XP são um só.** O saldo e o XP do Discord (`perfis`) são a verdade; o jogo manda a diferença desde a última soma com uma chave única por envio (reenviar não soma duas vezes) e recebe o total de volta. A primeira soma de uma conta nova junta os dois lados. Cada soma entra no livro-razão como `minecraft`. Como o XP agora vem de dois lugares, cada mensagem rende menos (`xp_min`/`xp_max` caíram de 15–25 para 8–14; os níveis existentes não mudam).

**Kitsune pelo jogo.** O selo Kitsune (com ou sem prazo) só se dá e se tira **dentro do jogo** (Painel de Dono → Kitsune com prazo). O servidor manda o estado de cada pessoa e a Kiza põe ou tira o cargo Kitsune (`cargo_kitsune` do `/setup`, padrão em `config.CARGO_KITSUNE_PADRAO`) sozinha; selo com prazo vencido perde o cargo mesmo com a pessoa offline (checagem a cada 5 min). Quem tem conta ligada e mexer no cargo na mão vê o cargo voltar ao que o jogo manda. Pessoas que ainda não ligaram a conta não são mexidas. Staff: `/minecraft kitsune` mostra quem tem selo, até quando, e quem tem o cargo sem o selo (para ligar a conta ou receber o selo no jogo). Entradas e saídas de Kitsune aparecem no histórico.

**Para ligar:** variável `MC_BRIDGE_TOKEN` (segredo; sem ela a ponte não abre a porta) e um domínio público para o serviço no Railway. Detalhes e a lista de rotas em `cogs_minecraft/README.md`.

## 8.1 Apoio por PIX: Kitsune e doações (v1.11.0, cog `apoio`)
Quem quer ajudar paga por **PIX** sem sair do Discord, e o dinheiro cai direto na conta do dono no **Mercado Pago**. Nada de cartão: só o valor, uma referência da Kiza e um e-mail genérico passam pela API.

| Comando / botão | O que faz |
|---|---|
| `/kitsune [meses]` (ou o botão do canal seja-um-kitsune) | compra o selo Kitsune: R$ 15 por mês (`kitsune_preco`), de 1, 3, 6 ou 12 meses; cada mês dura 30 dias (`kitsune_dias_mes`). O prazo **soma** ao que a pessoa já tem |
| `/doar valor [mensagem] [anonimo] [meta]` | doação a partir de R$ 5 (`doacao_min`) até R$ 500 (`doacao_max`); vai para a meta escolhida, para a **caixinha geral** (opção "Geral" no campo meta) ou, em branco, para a meta mais antiga ativa; aparece no mural, com recado ou anônima. No botão **Doar** do painel a pessoa escolhe o destino numa lista |
| `/apoiar` | mostra as metas e os botões (Virar Kitsune, Doar, Ver metas) |
| `/meta criar\|editar\|encerrar` (admin), `/meta lista` (staff) | metas de arrecadação com barra de progresso; fecham sozinhas quando batem o valor ou passa o prazo. `/meta criar` aceita **imagem** (PNG, JPG, WEBP ou GIF até 1,5 MB, guardada no banco porque o link do anexo expira) e **cor**, e mostra uma **prévia** do cartão (com botões Criar, Editar, Tirar imagem e Cancelar) antes de publicar; cada meta vira um cartão com a própria imagem no painel. `/meta editar` troca imagem e cor (migração 10) |
| `/apoio configurar` (admin) | **começa por aqui**: cria o canal 💖・doações (leitura para todos, só a staff escreve) se não existir, publica o painel de metas e o painel Seja um Kitsune com o botão de compra, e confere o PIX, o cargo Kitsune (existe? é gerenciado pelo Discord? está abaixo do meu cargo?), boosters com o cargo, metas e cargo Apoiador |
| `/apoio caixinhas`, `/apoio gasto`, `/apoio gasto-apagar` (admin) | **caixinhas**: a contabilidade do que entrou e saiu em cada uma (🦊 Kitsune, 💖 doações gerais e 🎯 uma por meta, ativa ou encerrada). `/apoio gasto valor motivo caixinha` registra uma saída (ex.: pagar a host) e mostra o saldo; `gasto-apagar` desfaz um engano. O dinheiro de verdade fica todo na conta do Mercado Pago: isto só organiza quanto é de quê |
| `/apoio painel` (admin) | publica/atualiza o painel no canal **Doações e metas** (`doacoes` no `/setup`); `/apoio pagamentos` mostra os últimos e os totais; `/apoio conferir` força a conferência. Os agradecimentos de apoio confirmado saem no canal **💖・apoiadores-amo-vcs** (`CANAL_APOIADORES_ID`; sem ele, no de doações) e `/apoio reenviar [quantidade]` reposta lá os últimos |

**Como o pagamento é confirmado.** A Kiza grava uma cobrança "pendente", pede o PIX ao Mercado Pago e mostra o "copia e cola" e o QR só para a pessoa (vale 30 min, `pix_validade_min`). Quando o PIX cai, o Mercado Pago avisa em `POST /pix/webhook` (na mesma porta da ponte) e, de qualquer jeito, a Kiza confere as cobranças pendentes a cada 15 s. Nos dois caminhos ela **consulta o pagamento na API** e só libera se estiver aprovado, com o **valor** e a **referência** certos; um aviso falso não credita nada. Cada pagamento vale **uma vez** (garantido no banco, mesmo com o aviso, o laço e o botão "Já paguei" chegando juntos), e um PIX que cai depois do prazo ainda vale. Se o bot cair no meio, o que foi pago e não entregue é reentregue ao voltar. Pagamento devolvido ou com valor diferente avisa a staff nos logs gerais.

**Kitsune comprado.** O cargo vem na hora; o selo no jogo vai na próxima sincronização da ponte (`/mc/sync` devolve `kitsune_conceder`, o jogo aplica o fim do prazo e confirma com `kitsune_ok`; repetir é seguro). Quem ainda não ligou a conta recebe o cargo agora e o selo quando ligar. **Boost não dá mais Kitsune.** Doação não dá nenhuma vantagem; só o cargo opcional **Apoiador** (`cargo_apoiador` no `/setup`).

**Para ligar (Railway → variáveis):**
- `MERCADOPAGO_ACCESS_TOKEN` (obrigatória): a "Access Token" de produção da aplicação no Mercado Pago (mercadopago.com.br/developers). A conta precisa ter uma chave PIX cadastrada.
  Ao criar a aplicação escolha **Checkout Transparente** e o tipo de API **API de Orders** (a de Payments está sendo descontinuada; a Kiza fala com as duas: tenta a que `MERCADOPAGO_API` indicar, `orders` por padrão, e cai para a outra se falhar).
- `PUBLIC_BASE_URL` (recomendada): o domínio público do bot (ex.: `https://botmine-production-70b0.up.railway.app`); com ela a cobrança já pede o aviso automático. No painel do Mercado Pago, em Webhooks, aponte para `<domínio>/pix/webhook` com o evento **Pagamentos**.
- `MERCADOPAGO_WEBHOOK_SECRET` (opcional): a "assinatura secreta" do webhook; se existir, a Kiza recusa avisos sem assinatura válida.
- `MERCADOPAGO_API` (opcional): `orders` (padrão) ou `payments`.
- `PIX_EMAIL_PAGADOR` (opcional): e-mail genérico exigido pela API.
Sem a chave, o apoio fica desligado e o resto da Kiza segue normal. Valores e ligar/desligar: `/ajustes` (`apoio_ligado`, `kitsune_preco`, `kitsune_dias_mes`, `doacao_min`, `doacao_max`, `pix_validade_min`). Migração 9 (`pagamentos`, `metas`).

## 8.2 Central de Divulgação (v1.17.0, cog `divulgacao`)

O antigo canal de publicações (`CANAL_DIVULGACAO_ID`, padrão 1555798080798851163) virou um **painel fixo** com **Postar vídeo**, **Verificar meus vídeos**, **Regras** e **Recompensas**. A comunidade manda vídeos (TikTok, Instagram Reels, YouTube Shorts) para a conta oficial da VULPUS; a equipe aprova; o dono **publica à mão**; a Kiza acompanha 30 dias de visualizações e entrega a recompensa **só depois de o dono confirmar**.

**Fluxo.** 1) *Postar vídeo*: plataforma e autoria (menus), formulário (legenda, hashtags, áudio, criador original, @ do perfil) e, depois, `/divulgar` com o arquivo (ou um link https, se for grande). 2) O pedido vai para **quem aprova** (arquivo, dados e botões Aprovar, Pedir alterações, Recusar); o motivo chega ao participante por mensagem privada. 3) Aprovado, sai o **kit de publicação** (legenda pronta para copiar, créditos, hashtags, áudio, capa e o arquivo) e o dono publica na conta oficial. 4) *Registrar publicação* (botão do kit ou `/divulgacao registrar`): nasce a **campanha**, com prazo de 30 dias **a partir do registro**; meta e recompensa ficam fixas (cópia) e não mudam mais. 5) Meta batida no prazo: aviso único ao dono, com **Aprovar recompensa / Recusar**. 6) Aprovada, o Kitsune entra (cargo no Discord, selo no jogo pela sincronização) e só então a campanha vira *Premiada*. Sem meta até o fim: *Expirada* (o histórico nunca se apaga).

**Quem aprova e vê os pedidos:** o dono do servidor + os ids de `DIVULGACAO_APROVADORES` (variável de ambiente) + `/divulgacao aprovadores` (só o dono muda a lista). **Administrador comum NÃO entra.** Cada comando e cada botão confere isso no servidor. Sem canal da equipe configurado, os pedidos vão **por mensagem privada** só para quem aprova (o canal escolhido em `/divulgacao canal-admin` tem de ser privado: a Kiza recusa um canal visível para todos).

**Recompensa.** Padrão semeado uma vez: *Vídeo de sucesso: 3.000 visualizações em 30 dias = 7 dias de Kitsune que acumulam* (só publicar não dá prêmio; é preciso bater a meta) (soma ao selo atual, às compras por PIX e a prêmios anteriores). O dono cria outras (`/divulgacao recompensa criar` com meta de visualizações) e liga ou desliga (`ativar`). O ajuste vale para campanhas **novas**.

**Visualizações: o que existe de verdade.** YouTube Shorts: consulta oficial (YouTube Data API v3, defina `YOUTUBE_API_KEY`; 1 unidade de cota por chamada, até 50 vídeos de uma vez, a cada `div_horas_conferir` h). TikTok: a Display API só lê vídeos de quem autorizou o app (login da conta oficial + revisão do app), não há consulta pública. Instagram: a Graph API só dá a métrica `views` de Reels de contas profissionais ligadas ao app. Por isso, **TikTok e Instagram são verificação manual** (`/divulgacao verificar campanha visualizacoes evidencia`), e cada número guarda a origem (API ou manual), a evidência, o responsável e a data. A Kiza nunca inventa número nem raspa página.

**Comandos (aprovadores):** `/divulgacao painel` · `pendentes` · `registrar` · `verificar` · `reavaliar` · `suspender` · `retomar` · `entregar` · `campanha` · `campanhas` · `historico` · `canal-admin` · `canal-painel` · `aprovadores` · `cargo-influencer` · `regras` · `recompensa criar|lista|ativar`. Participantes: `/divulgar` (anexar o vídeo) e os 4 botões do painel. Ajustes (`/ajustes`): `div_dias` (30), `div_max_pendentes` (3), `div_max_por_dia` (3), `div_horas_conferir` (6), `div_max_mb` (25). Auditoria: tabela `div_auditoria` (`/divulgacao historico`). Tabelas: `div_submissoes`, `div_campanhas`, `div_metricas`, `div_recompensas`, `div_concessoes`, `div_auditoria` (migração 23; nada é apagado).

**Primeiro uso.** 1) (opcional) `DIVULGACAO_APROVADORES=<seu id>`, `YOUTUBE_API_KEY=...` no Railway. 2) `/divulgacao painel` no canal (ele é editado, nunca duplicado, e volta se alguém apagar a mensagem). 3) Deixe o canal da Central só de leitura para a comunidade (a Kiza não mexe em permissões). 4) `/divulgacao canal-admin` com um canal privado, ou deixe em branco (mensagem privada).

## 9. Problemas comuns
- **Comandos não aparecem:** confira o convite (`applications.commands`); globais podem demorar; use `DEV_GUILD_ID` para testar.
- **"Falha ao carregar o cog":** veja o log; o resto do bot continua de pé.
- **Kiza não dá cargos:** `/configuracao` mostra quais estão acima do cargo dela.
- **Bot não conecta / erro de intents:** ative as duas intents privilegiadas (seção 1).

## Parcerias, Portal do parceiro e páginas personalizadas (v1.30)
- **Portal do parceiro** (site, `/parceiros/portal/`): login Discord, assistente em 5 etapas com rascunho salvo, upload de imagem (validada com Pillow), checagem ao vivo, envio e painel. API em `site_api/portal.py`; lógica em `cogs/parcerias_portal.py`; contrato em `docs/API_PARCERIAS.md`.
- **Um post por parceiro** no canal `parcerias` (embed + convite solto), renovado a cada 30 dias e por botão (1x por semana).
- **Páginas personalizadas** de parceiros e Kitsunes (`site_api/paginas.py`, `cogs/paginas.py` para moderar, `utils/portal.py` para as regras): blocos e temas fixos, sem HTML livre.
- `/infolastupdate` (equipe) explica o que mudou e como usar; os textos ficam em `textos_novidades.py`.
- Banco: migrações 41 a 43. Testes: `tests/test_portal_*.py`, `tests/test_novidades.py`, `tests/test_parcerias*.py`.
