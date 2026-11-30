# Relatório geral da administração do VULPUS (bot Kiza + Minecraft)

Data: 30/11/2026 · Estado do código: `main` do repositório BotVulpus · Escopo: canais, cargos, embeds, painéis, comandos, fluxos de punição, problemas, soluções e a ficha para o agente que vai melhorar o ecossistema.

> Como ler: a **Parte A** é o resumo e o plano (leia primeiro). A **Parte B** é a proposta de cargos e permissões. A **Parte C** é a ficha para preencher e entregar ao agente. O **Anexo** é o mapa técnico completo (comandos, canais, cargos, embeds, fluxos e 22 riscos, com arquivo:linha).
> Tudo que depende do estado real do Discord, do Railway ou do servidor BedHost está marcado **NÃO VERIFICADO**: o código não mostra esse estado.

---

## PARTE A. Resumo e plano

### A1. "A staff não consegue mutar": o que acontece de verdade

1. **Não existe um comando "mute".** No Discord, mutar = **`/timeout membro duracao motivo`** (timeout nativo). Não há cargo "Silenciado", nem `/mutar`, nem `/silenciar`, nem comando por prefixo, nem botão de mute nos painéis da equipe, nem medida de mute na Corte. Quem procura "mute" não acha nada. (`cogs/moderacao.py:467-497`, `painel_equipe.py:177-262`, `utils/corte.py:39-54`)
2. **Quando o `/timeout` falha, o bot esconde o motivo.** Qualquer recusa do Discord cai em `moderacao.py:491-493` e a staff só lê "Não consegui executar a ação. Confira meu cargo e minhas permissões.". Não há log, e o bot não confere a permissão "Moderar Membros" antes (o `/kick` e o `/ban` conferem, o `/timeout` não). Por isso ninguém consegue dizer qual é a causa.
3. **A hierarquia de cargos do Discord é a causa mais provável**, e o código a aplica duas vezes (`moderacao.py:359-363`): o cargo mais alto do alvo precisa ser **menor que o da Kiza** e **menor que o da pessoa da staff**. Como esse "cargo mais alto" conta qualquer cargo (Kitsune, Booster, LV, cor, clã, Parceiro), basta um membro ter um cargo **cosmético posicionado acima** do cargo Staff (ou acima da Kiza) para a staff ser barrada. **NÃO VERIFICADO**: a ordem real dos cargos no servidor.
4. Outras causas, da mais para a menos provável (todas **NÃO VERIFICADAS**):

| # | Causa | O que a staff vê |
|---|---|---|
| 1 | Cargo da Kiza sem "Moderar Membros" (ou 2FA de moderação ligado e o dono do app sem 2FA; ou alvo com permissão Administrador) | "Não consegui executar a ação. Confira meu cargo e minhas permissões." |
| 2 | Cargos da equipe não mapeados em `/setup > Níveis de permissão` (há o cargo `1550349143287922688` na semente visual que não está nos níveis) | "Esse comando é para o cargo **Staff** ou acima." |
| 3 | Hierarquia (item 3 acima) ou nível do alvo igual ao de quem pune | "O cargo mais alto dessa pessoa é igual ou maior que o seu/meu" ou "Você só pode agir sobre quem tem nível menor que o seu" |
| 4 | Sobrescrita de comando em Integrações do Discord ou "Usar comandos de aplicativos" negado no canal | O comando nem chega ao bot |
| 5 | Duração fora do formato (só `s m h d w`; `10min`, `30 minutos`, `60` são rejeitados) | "Duração inválida. Exemplos..." |
| 6 | Cog `moderacao` não carregou ou sync de comandos falhou (93 de 100 comandos de nível raiz) | O comando some ou "mudou de lugar" |
| 7 | (Jogo) staff sem tag no jogo (conta não ligada) ou pack Vulpus Chat 0.2.16 inativo | "Só a equipe usa isso." / o mute "não pega" |

5. **Mute no jogo** (`/vulpus:silenciar`) é outra coisa: só põe a tag `vulpus:mudo`; quem bloqueia a mensagem é o pack Vulpus Chat. Não vai ao Discord, não gera caso, e a staff precisa ter a conta do jogo ligada.

### A2. Como a staff muta HOJE (enquanto não corrige)

- Discord: `/timeout membro:@alguém duracao:10m motivo:texto` (formatos aceitos: `30s`, `10m`, `2h`, `1d`, `1h30m`; de 10 s a 28 dias).
- Jogo: `/vulpus:staff` > Pessoas > Silenciar (ou `/vulpus:silenciar "Nick" 30m "motivo"`, com aspas se o motivo tiver espaços).
- Se der erro, anote a **mensagem exata** e use a tabela acima.

### A3. Problemas e soluções (priorizado)

| Pri. | Problema | Evidência | Solução |
|---|---|---|---|
| 1 | Falha do `/timeout` e do `/remover-timeout` sem motivo nem log | `moderacao.py:489-493,509-513` | **S1** patch: pré-checar `moderate_members` e `administrator` do alvo, tratar `Forbidden` com mensagem por código (50013 = permissão/hierarquia; 60003 = 2FA), `log.warning` com contexto, truncar `reason` em 500 |
| 2 | Hierarquia pega cargo cosmético e barra a staff | `moderacao.py:359-363` | **S2** reorganizar a lista de cargos (Parte B) **e/ou** **S3** trocar a regra: comparar só o nível de equipe e a posição da Kiza |
| 3 | Cargo de equipe sem nível | `cargos_visual.json:20`; `seed_vulpus.json` | **S4** mapear em `/setup` e reiniciar o bot se usar `seed_apply.py` (cache de níveis) |
| 4 | `/remover-timeout` sem checagem de alvo | `moderacao.py:499-515` | **S5** aplicar `_checar_alvo`, exigir `is_timed_out()`, auditar |
| 5 | `/timeout`, `/remover-timeout`, `/kick`, `/limpar` fora da auditoria imutável | `moderacao.py:466-542` | **S6** chamar `banco.auditar` nos quatro |
| 6 | Nome "mute" não existe e formato de duração é rígido | `helpers.py:40-57` | **S7** aliases `/mutar` e `/silenciar`; aceitar `min`, `minutos`, `hora(s)`; botão "Timeout" nos painéis Staff/Admin |
| 7 | Mute do jogo é uma ilha (sem caso, sem Discord); dá para driblar pelo chat-bridge; dá para silenciar Admin/Dono offline | `mute.js:42-44,57-58,105-112`; `ponte.py:1230-1242` | **S8** evento `mute/desmute` para o bot (caso + auditoria), o bot não repassa chat de quem está mudo, checar dono/admin offline |
| 8 | Diagnóstico não detecta hierarquia quebrada nem 2FA | `configuracao.py:1123-1137`; `seguranca.py:407-415` | **S9** `/configuracao` e `/seguranca auditoria` passam a checar a Kiza contra cargos de equipe, Kitsune, Booster, clã, Parceiro, mais `moderate_members` e `mfa_level` |
| 9 | Nenhum teste cobre `/timeout`, `/kick`, `_checar_alvo` | `tests/` | **S10** testes com fakes de `Member`/`Role` |
| 10 | Helper dispara timeout automático via `/warn` (3º aviso) enquanto o manual diz que Helper não pune | `moderacao.py:370,388-398` | **S11** só aplicar o timeout automático se o autor for Staff+, ou documentar |
| 11 | Falha de sync/cog só em log; 93/100 comandos de nível raiz | `main.py:127-156` | **S12** alerta ao dono e agrupar comandos em subcomandos |
| 12 | `/timeout` e `/kick` só usam nível; `/permissoes negar` não os afeta | `permissoes.py:176-196` | **S13** criar permissões granulares `moderation.timeout` e `moderation.kick` |
| 13 | Avisos nunca expiram | `database/moderacao.py:39-51` | **S14** prazo de validade por ajuste |
| 14 | `DONOS=["C0brs"]` fixo no addon; IDs de canal e cargo fixos em `config.py` | `config.js:39`; `config.py` | **S15** mover para configuração |
| 15 | Manuais desatualizados (mute do jogo ausente; "#incidentes" vs "#investigacoes") | `manual_equipe.js:63`; `textos_admin.py` | **S16** atualizar |

O patch pronto do S1 e do S5 está na seção 1.6 do Anexo (não aplicado: nada do repositório foi alterado por este relatório).

---

## PARTE B. Proposta de cargos e permissões (a "solução com os cargos")

### B1. Ordem dos cargos no Discord (de cima para baixo)

Regra de ouro: **o cargo da Kiza fica logo abaixo de Admin e acima de todo o resto**, e **os cargos cosméticos ficam abaixo de Helper**. A ordem no Discord é o que o código compara.

1. Dono (o próprio dono do servidor, fora da lista)
2. **Admin** (nível 3)
3. **Kiza** (cargo gerenciado do bot) ← logo abaixo de Admin
4. Header Staff
5. Staff (nível 2)
6. Header Helper
7. Helper (nível 1)
8. Cargos de clã (líder e membro)
9. Parceiro, Apoiador, Medalhas
10. Kitsune e Booster (o cargo nativo de Booster pode ficar onde o Discord o colocou; se ele ficar acima de Staff, **mova-o para baixo**)
11. LV 01 a LV 20, cores, gênero, DM, idade, pings
12. Separadores (🍂, 🦊, ✦ INFO ✦ etc.)
13. Membro, Novato, Visitante
14. Exilado (tag cinza; não tira acesso)

Efeito: staff e Kiza ficam acima de qualquer cargo que um membro comum possa ter, e o `top_role` do alvo (um membro comum) sempre sai menor.

### B2. Permissões do cargo da Kiza

Ligadas: Moderar Membros, Gerenciar Cargos, Expulsar Membros, Banir Membros, Gerenciar Mensagens, Ver Registro de Auditoria, Gerenciar Apelidos, Gerenciar Canais (para os canais de corte), Enviar Mensagens e Anexar Links, Usar Comandos de Aplicativos. Evitar dar "Administrador" à Kiza (o Discord não aplica timeout em quem é Administrador, e a Kiza não precisa disso).

### B3. Matriz PROPOSTA de quem faz o quê (hoje: `/timeout`, `/remover-timeout`, `/kick` e `/limpar` = Staff ou acima; `/ban` e `/unban` = Admin; Helper só usa `/warn`)

| Ação | Helper | Header Helper | Staff | Header Staff | Admin |
|---|---|---|---|---|---|
| `/warn`, `/avisos`, `/caso` | sim | sim | sim | sim | sim |
| `/timeout` (até 1 h) | não* | sim* | sim | sim | sim |
| `/timeout` (até 28 d) | não | não | sim | sim | sim |
| `/remover-timeout` | não | não | sim (só alvo de nível menor) | sim | sim |
| `/kick`, `/limpar` | não | não | sim | sim | sim |
| `/exilar`, `/suspender` | não | não | sim | sim | sim |
| `/ban`, `/unban` | não | não | não | não | sim |
| Mute no jogo | não | não | sim (só membros) | sim | sim (inclusive equipe) |
| Aprovar sentença grave da Corte | não | não | não | não | sim (2º Admin) |

\* Sugestão a decidir (ficha C3): hoje Helper não muta; Header Helper também não. Se o dono quiser um "timeout curto" para Helpers, a permissão granular `moderation.timeout` (S13) permite isso sem mexer no nível.

### B4. Regras de cargo que o código precisa seguir (para a solução S3)

- Quem pune precisa ter nível **maior** que o alvo (já é assim, `moderacao.py:355-358`).
- A comparação de posição (`top_role`) deve ser feita **só contra cargos de equipe**, não contra cargos cosméticos: se o alvo não tem nenhum cargo de equipe, só vale a posição da Kiza acima do `top_role` dele. Isso elimina a causa "Booster acima de Staff" sem precisar reorganizar o servidor.
- O dono do servidor passa por tudo, e nada se aplica ao dono.

---

## PARTE C. Ficha para preencher e entregar ao agente

Preencha o que souber; o que ficar em branco o agente confere com o `/configuracao`, o `/equipe` e os passos do Anexo (seção 8).

**C1. Sintoma**
- Mensagem exata que a staff recebe ao usar `/timeout` (copiar e colar): ______
- Qual cargo da staff tentou (nome): ______  · Em quem (cargos do alvo): ______
- Acontece com todo mundo ou só com alguns alvos (ex.: só Booster/Kitsune)? ______
- Acontece também com `/kick` e `/warn`? ______
- O mute que falha é no Discord, no jogo ou nos dois? ______

**C2. Estado do Discord (conferir em Configurações do servidor)**
- O cargo "Kiza" está acima de Staff, Header Staff, Helper, Kitsune, Booster, LV, cores, Parceiro e clãs? (sim/não e uma captura da lista de cargos): ______
- O cargo da Kiza tem "Moderar Membros"? (sim/não): ______  (o `/configuracao` mostra as permissões que faltam)
- "Exigir 2FA para moderadores" está ligado? A conta dona do app tem 2FA? ______
- Em Integrações > Kiza > Comandos, o `/timeout` tem restrição de cargo ou canal? ______
- O cargo `1550349143287922688` é de quê? Está em `/setup > Níveis`? ______
- Lista dos cargos reais da equipe com nome, ID e nível (Helper 1, Staff 2, Admin 3): ______
- Existe cargo "Silenciado"? A equipe espera que exista? ______

**C3. Decisões de política (o dono decide)**
- Quem pode mutar no Discord: Helper? Header Helper? só Staff+? ______
- Duração máxima de timeout por cargo (ex.: Header Helper 1 h, Staff 28 d): ______
- Quer o nome **/mutar** e **/silenciar** como atalho do `/timeout`? (sim/não): ______
- Quer que o mute do jogo e o timeout do Discord andem juntos (mutar em um aplica no outro)? (sim/não/só avisar): ______
- Quer registrar `/timeout`, `/remover-timeout`, `/kick`, `/limpar` na auditoria imutável? (recomendado: sim): ______
- O Helper deve poder disparar o timeout automático do 3º aviso? (sim/não): ______
- Avisos devem expirar? Em quantos dias? ______

**C4. Operação**
- Railway: `COGS_DESATIVADOS` está vazio ou contém `moderacao`? ______ · `DEV_GUILD_ID` vazio em produção? ______ · `SERVIDORES_CASA` tem o servidor da VULPUS? ______
- Nos logs do Railway aparece "Falha ao carregar o cog", "Não consegui sincronizar os comandos" ou "Erro <código>"? ______
- No BedHost: o pack **Vulpus Chat 0.2.16** está ativo no mundo? ______ · A conta do jogo da staff está ligada (`/equipe`)? ______

**C5. O que o agente deve entregar**
1. Patch do S1 e do S5 com testes (S10).
2. Alteração da regra de hierarquia (S3) com testes e a nova ordem de cargos (B1).
3. Aliases e formatos de duração (S7) e botão Timeout nos painéis.
4. Eventos de mute do jogo para o bot (S8) e auditoria dos quatro comandos (S6).
5. Diagnóstico ampliado no `/configuracao` (S9) e alerta de cog/sync (S12).
6. Atualização dos manuais (S16) e do changelog.

---

# ANEXO. Mapa técnico completo (investigação do código)

Estado analisado: repositório local, somente leitura (nada foi alterado). Convenções: `arquivo:linha` é evidência lida no código; **NÃO VERIFICADO** = depende do Discord, do Railway ou do BedHost.

---

## 0. Resumo executivo (da investigação)

### 0.1 O "staff não consegue mutar": o que o código permite afirmar

Não existe um comando chamado "mute". No Discord, "mutar" = **`/timeout`** (timeout nativo do Discord, `Member.timeout`), e o único outro caminho é o **mute do jogo** (`/vulpus:silenciar` e menu da equipe, criado em 25/11/2026, commit `36e627f`). Não há cargo "Silenciado", nem sobrescrita de permissão por canal para mute, nem botão de mute nos painéis de equipe, nem medida "mute" na Corte (`utils/corte.py:39-54`). Qualquer pessoa da equipe que procure "mute" não encontra nada com esse nome.

O código do `/timeout` (`cogs/moderacao.py:467-497`) é sólido, mas **engole o motivo real de qualquer falha** do Discord (`:491-493`: `except discord.HTTPException` sem `log`, resposta genérica "Não consegui executar a ação. Confira meu cargo e minhas permissões."). Por isso a causa real não pode ser lida do código nem dos logs. Causas prováveis, da mais para a menos provável (todas dependem do estado real, portanto NÃO VERIFICADAS):

| # | Causa provável | Mensagem que a staff vê | Evidência |
|---|---|---|---|
| 1 | Cargo da Kiza **sem "Moderar Membros"** (ou o app não aceito com essa permissão), ou servidor exige **2FA para moderação** e o dono do app não tem 2FA (erro 403/60003), ou alvo com permissão **Administrador** | "Não consegui executar a ação. Confira meu cargo e minhas permissões." | `moderacao.py:489-493` não pré-checa `moderate_members` (o `/kick` pré-checa em `:531`, o `/ban` em `:576`); nenhum `log.warning`; `config.py:588` lista a permissão só no diagnóstico `/configuracao` |
| 2 | Cargos da equipe **não mapeados** em `/setup > Níveis` (ou mapeados no nível errado, ou cache velho) | "Esse comando é para o cargo **Staff** ou acima." | `utils/permissoes.py:42-57,121-132`; `main.py:43-44`; `textos.py:17`. Há um cargo (`1550349143287922688`) que ativa os separadores de equipe em `cargos_visual.json:20` mas não está em `seed_vulpus.json` `niveis` |
| 3 | **Hierarquia de cargos**: o cargo mais alto do alvo é >= ao da staff (ex.: Kitsune, Booster, LV, cor, clã acima do cargo Staff) ou >= ao da Kiza; ou regra de nível (Staff não age em Staff/Header/Admin) | "O cargo mais alto dessa pessoa é igual ou maior que o seu." / "...que o meu. Suba meu cargo..." / "Você só pode agir sobre quem tem nível **menor** que o seu." | `moderacao.py:344-364` (comparações com `>=`) |
| 4 | **Sobrescrita de comando** em Integrações do Discord ou "Usar comandos de aplicativos" negado no canal | O Discord nem entrega o comando ao bot (sem mensagem da Kiza) | O código não define `default_member_permissions`; qualquer restrição é manual |
| 5 | Duração fora do formato (`10min`, `1 hora`, `60`) | "Duração inválida. Exemplos: `10m`, `2h`, `1d`, `1h30m`..." | `helpers.py:40-57` (só `s m h d w`); testado: `10min`, `30 minutos`, `60` são rejeitados |
| 6 | Falha de registro de comando (cog não carregou ou sync falhou) | "Esse comando mudou de lugar..." ou comando sumido | `main.py:127-132,148-156` (falhas só vão ao log) |
| 7 | (Jogo) staff sem tag no jogo (conta não ligada, ponte de cargos desligada) ou pack **Vulpus Chat 0.2.16** não ativo no servidor, ou comando com argumentos de várias palavras sem aspas | "Só a equipe usa isso." / mute "não pega" | `core/permissoes.js:14-27`; `cargos_discord.js:37`; `vulpus_chat_bp/scripts/main.js:132-136`; `mute.js:148-155` |

**Correção exata proposta**: seção 1.6 (patch do `/timeout` e `/remover-timeout` com pré-checagens, mensagens específicas por código de erro, `log.warning` com contexto e auditoria). Com isso a próxima falha diz exatamente qual é a causa. A checagem operacional (passo a passo) está na seção 8.

### 0.2 Os 5 problemas mais graves

1. **Falhas de `/timeout` e `/remover-timeout` são engolidas** (sem log, sem pré-checagem de `Moderar Membros`, mensagem genérica). Alta para o problema relatado. `moderacao.py:489-493,509-513`.
2. **Mute do jogo é uma ilha**: não grava em `casos`/`auditoria`, nada vai ao Discord por desenho, contorna-se pelo chat-bridge do Discord, e dá para silenciar Admin/Dono **offline** por nick (a trava só vale para alvo online). Média-alta. `mute.js:42-44,58,105-112`; `ponte_chat.js:154`.
3. **`/timeout`, `/remover-timeout`, `/kick` e `/limpar` não passam pela auditoria** (`banco.auditar`), e `/remover-timeout` não tem nenhuma checagem de alvo (Staff desfaz timeout de Admin, do automod e do raid). Média. `moderacao.py:466-542`.
4. **Diagnóstico de hierarquia incompleto + zero teste dos comandos de timeout/kick**: `/configuracao` e `/seguranca auditoria` só checam a Kiza contra cargos de visitante/membro/helper/painel/XP, nunca contra cargos de equipe, Kitsune, Booster, clã; e nenhum teste exercita `/timeout`. Média. `configuracao.py:1123-1137`; `seguranca.py:407-415`; `tests/` (sem `Moderacao.timeout`).
5. **Estado frágil e hardcoded**: cargo de equipe fora do mapa de níveis (seed), `seed_apply.py` grava direto no banco sem invalidar o cache do bot, `DONOS = ["C0brs"]` fixo no addon, 93 comandos de nível raiz de 100 permitidos (sync falho só vira log) e falha ao carregar o cog `moderacao` remove os comandos sem alerta. Média. `seed_apply.py:43`; `database/configuracao.py:58-64`; `config.js:39`; `main.py:127-132,148-156`.

Outros relevantes: Helper dispara timeout automático via `/warn` (`moderacao.py:370,388-391`); advertência da Corte contra acusado sem Discord grava `alvo_id=0` (`corte.py:456,461-463`); avisos nunca expiram.

---

## 1. MUTE: todos os caminhos

### 1.1 Mapa

| Caminho | Quem pode | Como aplica | Registro / log | Onde |
|---|---|---|---|---|
| **`/timeout membro duracao motivo`** | nível Staff (2) ou acima | `Member.timeout(timedelta)` nativo | `casos` (tipo `timeout`) + embed em `logs_mod` + espelho #logs-punicoes + DM; **sem auditoria** | `moderacao.py:467-497` |
| **`/remover-timeout membro [motivo]`** | nível Staff | `Member.timeout(None)` | `casos` (`untimeout`) + log; **sem checagem de alvo, sem auditoria** | `moderacao.py:499-515` |
| `/warn` (3º aviso ativo, 6º, 9º...) | Helper (1) ou acima dispara | `Member.timeout(aviso_timeout_min*60)` (padrão 30 min, limite 3) | caso `timeout` por Kiza + DM + auditoria do aviso | `moderacao.py:367-410`; `config.py:371-372` |
| Automod (spam, convite, menções) | automático; Staff+ é imune | timeout curto após `automod_strikes` (3 em 120 s) ou na hora se golpe/menções graves; `automod_timeout_min`=5 | caso `automod` + embed `logs_mod`; falha só em `log.warning`, **sem caso nem aviso à staff** | `automod.py:193-254`; `config.py:373-382` |
| Automod: app externo em flood | automático | timeout em quem usou o app | caso `automod` + embed | `automod.py:140-190` |
| Honeypot (canal-isca, spam multicanal) | automático; Helper+, Admin e dono imunes | expulsa; se não conseguir, **timeout de 24 h** | auditoria + embed `logs_mod` | `honeypot.py:147-183` |
| Modo raid suave / detector de raid | automático (Staff pode ligar: `/seguranca raid-suave`) | timeout em contas novas que entram (`seguranca_raid_timeout_min`=10) | alerta em `logs_mod`; falha só em log | `seguranca.py:187-264`; `config.py:483-490` |
| AutoMod **nativo** do Discord (regras "Kiza: ...") | automático; cargos Staff/Admin e o cargo da Kiza são isentos | bloqueia a mensagem + alerta + timeout de 10 min (menções) | alerta no canal `logs_mod`; vale com o bot fora do ar | `utils/seguranca.py:208-237,264-327` |
| **Mute no jogo**: `/vulpus:silenciar <nick> <30m\|2h\|1d> <motivo>` e menu Staff > Pessoas > Silenciar | Staff (tag/OP/dono do jogo); só Admin/Dono silenciam outro membro da equipe (e só se ele estiver online) | tag `vulpus:mudo`; o pack **Vulpus Chat** cancela a mensagem; a lista fica no mundo (`vulpus:mudos`) | só `registrarLogEquipe` (mundo, 150 linhas) e Content Log; **nada no Discord nem no banco** | `mute.js`, `mute_regras.js`, `vulpus_chat_bp/scripts/main.js:132-136`, `ponte_chat.js:87` |
| Painéis de equipe no Discord (Admin/Staff/Helper) | n/a | **não têm botão de mute/timeout**; só Exilar, Suspender, Banir, Liberar, Buscar, Banidos, Incidentes, Corte, Auditoria | n/a | `painel_equipe.py:177-262` |
| Corte (escala de sentenças) | Staff+ propõe; grave exige 2º Admin | **não tem medida de mute/timeout** (só advertência, restrição, confisco, restauração, prisão, suspensão, exílio, limpeza, ban) | n/a | `utils/corte.py:39-54` |
| Comando por prefixo | n/a | **não existe**: `command_prefix=commands.when_mentioned`, nenhum `@commands.command`/hybrid no repo | n/a | `main.py:77`; grep sem resultados |
| Cargo "Silenciado" / sobrescrita por canal | n/a | **não existe** em nenhum arquivo do código | n/a | grep `silenc|muted` sem resultados em `cogs/`, `utils/`, `database/` |
| Voz do clã: líder com `mute_members` no canal de voz do próprio clã | líder do clã | permissão nativa de voz (silenciar em call), não é punição | n/a | `cogs_minecraft/clas_discord.py:97` |

### 1.2 `/timeout` passo a passo

1. Decorators (`moderacao.py:467-470`): `guild_only` + `exigir_nivel(config.NIVEL_STAFF)`.
2. `exigir_nivel` (`utils/permissoes.py:121-132`) chama `nivel_do_membro` (`:42-57`): dono ou `administrator` do Discord = 3; senão o maior nível dos cargos de `cargos_nivel` (banco, definidos no `/setup`); Header Staff = 2, Header Helper = 1. Falhou: `SemPermissao` -> `main.py:43-44` -> "Esse comando é para o cargo **Staff** ou acima."
3. `parse_duracao` (`:480`): aceita `s m h d w`; exige 10 s a 28 dias (`MIN/MAX_TIMEOUT_S`, `:45-46`). Senão `MOD_TIMEOUT_INVALIDO` (`textos.py:244`).
4. `_checar_alvo(..., hierarquia_discord=True)` (`:344-364`), nesta ordem: ele mesmo -> a própria Kiza -> dono do servidor -> (se quem pede não é o dono) **nível do alvo >= nível de quem pede** (`MOD_NIVEL`) -> `alvo.top_role >= guild.me.top_role` (`MOD_BOT_HIERARQUIA`) -> (se não é o dono) `alvo.top_role >= interaction.user.top_role` (`MOD_HIERARQUIA`).
5. `defer` + `membro.timeout(...)` (`:488-490`). Qualquer `discord.HTTPException` (inclui `Forbidden`, 400 e 429 curto) cai em `:491-493` e devolve `MOD_ACAO_FALHOU` (`textos.py:257`). **Nada é logado.** Não há pré-checagem de `moderate_members`, de `administrator` do alvo, nem do tamanho do `reason` (`f"{interaction.user}: {motivo}"` pode passar de 512 caracteres com motivo de 500; o resto do código trunca em 500 em `honeypot.py:164`, `moderacao.py:205,248`).
6. `registrar_caso` (`:494`): grava `casos`, publica embed em `canal_logs_mod` e copia para `canal_equipe_logs_punicoes`. Se `registrar_caso` ou o DB lançar exceção **depois** do timeout aplicado, o handler global mostra "Ops, tropecei..." mas o membro **já está em timeout** (`main.py:65-67`).
7. DM ao punido (`enviar_dm`, `:296-313`, nunca levanta erro) e resposta efêmera.

### 1.3 O que o usuário vê, por situação

| Situação | Texto | Origem |
|---|---|---|
| Sem nível | Esse comando é para o cargo **Staff** ou acima. | `main.py:43`, `textos.py:17` |
| Alvo é a própria pessoa | Você não pode fazer isso consigo mesmo. | `textos.py:225` |
| Alvo é o dono | Não dá para fazer isso com o dono do servidor. | `textos.py:227` |
| Nível do alvo >= o seu | Você só pode agir sobre quem tem nível **menor** que o seu. | `textos.py:228` |
| Cargo do alvo >= o da Kiza | ...igual ou maior que o meu. Suba meu cargo na lista de cargos. | `textos.py:230` |
| Cargo do alvo >= o seu | ...igual ou maior que o seu. | `textos.py:229` |
| Duração inválida | Duração inválida. Exemplos... (mínimo 10s, máximo 28 dias). | `textos.py:244` |
| Discord recusou o timeout (qualquer motivo) | Não consegui executar a ação. Confira meu cargo e minhas permissões. | `textos.py:257` |
| `Forbidden` fora do try (ex.: checks) | Eu não tenho permissão para fazer isso. Peça a um admin para rodar `/configuracao`... | `main.py:63-64`, `textos.py:23` |
| Exceção após o timeout | Ops, tropecei nos meus próprios pés! Anotei o erro (código `x`)... | `main.py:65-67`, `textos.py:16` |
| Cog não carregou / comando fora do sync | "Esse comando mudou de lugar" ou o comando some | `main.py:59-60,127-132` |

### 1.4 Pré-condições do Discord que a Kiza não confere

- Kiza com `Moderar Membros` (conferido só em `/configuracao`, `config.py:588`, e `/seguranca status`, `textos.py:345`; **não** no `/timeout`).
- Alvo sem permissão **Administrador** (o Discord recusa; `_checar_alvo` só barra por nível, e o dono passa direto: dono + alvo administrador = falha genérica).
- Servidor com **2FA obrigatório para moderação**: a Kiza só mostra o estado em `/seguranca status` (`seguranca.py:381-382`); se o dono do app não tem 2FA, as ações de moderação falham com 403 (NÃO VERIFICADO).
- Intent de membros: ligada no código (`main.py:74`); sem ela o bot nem inicia. Não é causa.
- Limite de 28 dias: tratado (`MAX_TIMEOUT_S`).
- Timeout não é persistido nem agendado no bot (o Discord expira sozinho). Não existe registro de "fim do timeout" nem `is_timed_out` em nenhum lugar do código.

### 1.5 Config, tabelas e migrations ligadas ao mute

- Tabelas: `casos` (migração 1, `migrations.py:76-89`; coluna `prova` na 26, `:901`), `cargos_nivel` (1, `:14-19`, `CHECK nivel BETWEEN 0 AND 3`), `config_guild` (1), `auditoria` imutável com gatilhos (28, `:975-995`), `adm_permissoes` (30, `:1017`), `banimentos` (27/29/30), `kitsune_perdido` (26), `cortes`/`acoes_jogo` (38), `incidentes` (21), `servidores` (41, define onde a Kiza age). Última migração: 60.
- Ajustes (`/ajustes`, `config.py:355-535`): `aviso_limite` (3), `aviso_timeout_min` (30), `automod_antispam/convites/links/mencoes`, `automod_spam_msgs/janela`, `automod_mencoes_max/grave`, `automod_strikes` (3), `automod_timeout_min` (5), `seguranca_raid_*`, `seguranca_golpe`.
- Variáveis de ambiente que influenciam (só nomes): `DISCORD_TOKEN`, `DATABASE_PATH`, `DEV_GUILD_ID` (se definida, o sync é só nesse servidor, `main.py:149-152`), `SERVIDORES_CASA`, `COGS_DESATIVADOS` (se contiver `moderacao`, os comandos não existem, `config.py:133-134`), `ENABLE_MINECRAFT`, `MC_BRIDGE_TOKEN`, `MC_GUILD_ID`, `PORT`.
- Portão de servidor: `KizaTree.interaction_check` (`main.py:34-39`) bloqueia **todos** os comandos em servidor que não seja do tipo `casa` (`utils/servidores.py:78-84`). Só vale depois do seed único (`servidores.py:126-134`).

### 1.6 Correção exata proposta (não aplicada)

`cogs/moderacao.py`, em `timeout` (depois do `_checar_alvo`) e em `remover_timeout`:

```python
        if not guild.me.guild_permissions.moderate_members:
            await responder(interaction, textos.MOD_SEM_PERM_DISCORD.format(perm="Moderar Membros"))
            return
        if membro.guild_permissions.administrator:
            await responder(interaction, textos.MOD_TIMEOUT_ADMIN)  # novo texto: o Discord não aplica timeout em quem é Administrador
            return
        await interaction.response.defer(ephemeral=True)
        try:
            await membro.timeout(timedelta(seconds=segundos), reason=f"{interaction.user}: {motivo}"[:500])
        except discord.Forbidden as e:
            log.warning("timeout negado alvo=%s codigo=%s texto=%s kiza_top=%s alvo_top=%s moderar=%s", membro.id, e.code, e.text,
                        guild.me.top_role.position, membro.top_role.position, guild.me.guild_permissions.moderate_members, exc_info=True)
            await interaction.followup.send(textos.MOD_TIMEOUT_NEGADO.get(e.code, textos.MOD_ACAO_FALHOU), ephemeral=True)  # 50013 permissão/hierarquia; 60003 exige 2FA
            return
        except discord.HTTPException as e:
            log.warning("timeout falhou status=%s codigo=%s", e.status, e.code, exc_info=True)
            await interaction.followup.send(textos.MOD_ACAO_FALHOU, ephemeral=True)
            return
        numero = await registrar_caso(...)
        await self.bot.banco.auditar(guild.id, ator_tipo="discord", ator_id=interaction.user.id, ator_nome=str(interaction.user), acao="timeout",
                                     alvo_tipo="jogador", alvo_id=membro.id, alvo_nome=str(membro), depois=f"timeout {formatar_duracao(segundos)} (caso #{numero})", motivo=motivo)
```

`remover_timeout`: aplicar `_checar_alvo(..., hierarquia_discord=True)`, exigir `membro.is_timed_out()` (senão "essa pessoa não está em timeout"), mesmo tratamento de erro e `auditar(acao="remover_timeout")`. Aplicar o mesmo `[:500]` no `reason` do `/kick` e `/ban` (`:537,588`).

Ergonomia (opcional): alias `/mutar` e `/silenciar` apontando para o mesmo código; aceitar `min`, `minutos`, `hora(s)` em `parse_duracao`; botão "Timeout" nos painéis Staff/Admin (`painel_equipe.py`); mencionar o mute do jogo no manual (`textos_admin.py:80-90`, `manual_equipe.js:63`).

Jogo (`mute.js`): checar `donoPelaConfig(nome)` e a lista de equipe para alvo **offline**; checar o retorno de `salvarMundo` (`:27`); registrar o mute no bot (evento novo `mute`/`desmute` em `/mc/eventos`, caso + auditoria). Detalhes em 7.

---

## 2. CARGOS

### 2.1 Como o código decide "é staff"

**Discord (função central)**: `utils/permissoes.py`.
- Níveis: 0 Membro, 1 Helper, 2 Staff, 3 Admin (`config.py:190-198`). Header não é nível novo: Header Staff conta 2, Header Helper conta 1 (`permissoes.py:51-56`).
- `nivel_do_membro` (`:42-57`): **dono ou permissão Administrador = 3**; senão máximo do mapa `cargos_nivel` + cargos `cargo_header_staff`/`cargo_header_helper` da configuração.
- Granulares: `PERMISSOES` (`:176-194`) com nível padrão; um cargo pode `conceder` ou `negar` (`adm_permissoes`, só o dono muda via `/permissoes`, `permissoes_adm.py`). `tem_permissao` (`:199-210`): dono sempre; `negar` vence; `conceder` libera; senão vale o nível. Só `PERMISSOES_APLICADAS` (`:196`) protegem comandos reais: `punishment.exile`, `punishment.suspend`, `logs.view`, `transparency.create/publish`, `security.manage`, `settings.manage`, `partnerships.manage`, `jornada.admin`. **`/timeout`, `/kick`, `/limpar`, `/warn`, `/ban` usam só nível**, então `/permissoes negar` não os afeta.
- Outros cheques: `exigir_header` (`:135-148`, `/equipe`), `checar_membro` (`:151-163`, cogs só para membros), `eh_kitsune` (`:166-169`), dono exclusivo (`permissoes_adm.py:25-31`, `/permissoes`; `parcerias.py:1245,1493`).

**Minecraft**: `addon/vulpus_bp/scripts/core/permissoes.js:14-27` (`ehStaff`): dono pela config, OP (`PlayerPermissionLevel.Operator` ou comando >= GameDirectors) ou tag `vulpus:staff`, `vulpus:staff_header`, `vulpus:admin`. Helper e Header Helper **não** contam (só selo). `core/dono.js:76-94` (`ehDono`): nome em `DONOS` (`config.js:39` = `["C0brs"]`) ou id salvo no mundo. `identidade.js:105-116` (`cargoDe`): Admin (OP ou tag) > staff_header > staff (tag ou comando) > helper_header > helper. `core/admin_regras.js:5-17`: níveis do menu (helper 1, helper_header 2, staff 3, staff_header 4, admin 5, dono 6).

### 2.2 Hierarquia e o que cada cargo habilita

Hierarquia oficial (`textos_admin.py:9`): Dono > Admin > Header Staff > Staff > Header Helper > Helper.

| Cargo | Discord (código) | Minecraft |
|---|---|---|
| Dono do servidor | tudo, passa por qualquer `_checar_alvo`; único que usa `/permissoes` | `DONOS`/lista no mundo: painel do Dono, passa pelas proteções |
| Admin (nível 3 ou permissão Administrador) | `/ban`, `/unban`, `/ban-minecraft`, `/kitsune-banido`, `/setup`, `/ajustes`, `/configuracao`, `/raid`, `/administracao`, `/central-adm` (via `logs.view`), economia, backup, apoio, canais, cargos, pings, etc. | **nunca vem do Discord**: é OP ou tag `vulpus:admin` (`cargos_discord.js:4,42`); só Admin/Dono banem e silenciam equipe, usam a varinha, configurações e segurança |
| Header Staff (`cargo_header_staff`) | conta nível 2 + `/equipe`; vê todos os tíquetes | tag `vulpus:staff_header` |
| Staff (nível 2) | `/timeout`, `/remover-timeout`, `/kick`, `/limpar`, `/remover-aviso`, `/banidos`, `/exilar`, `/suspender`, `/reavaliar` (via granulares), `/seguranca status/auditoria/raid-suave`, `/incidente *`, `/corte`, `/minecraft desvincular/kitsune`, tíquetes, `/votacao`, `/feedback liberar`, `/resumo-semana`, `/infolastupdate` | tag `vulpus:staff` |
| Header Helper (`cargo_header_helper`) | nível 1 + `/equipe`; vê tíquete "Solicitar rank" e pode promover Helper | tag `vulpus:helper_header` |
| Helper (nível 1) | `/warn`, `/avisos`, `/caso`, painel do Helper (buscar jogador, escalar) | tag `vulpus:helper` (só selo; não é `ehStaff`) |
| Kitsune | VIP cosmético (bônus pequenos); espelha o selo do jogo | tag `vulpus:kitsune` |
| Booster | nativo do Discord; vai ao jogo como `booster: true` (selo, +2 casas) | tag `vulpus:booster` |

### 2.3 Cargos conhecidos (IDs e nomes no repositório)

IDs vêm de `config.py`, `seed_vulpus.json` (guild `1549268882416734238`) e `cargos_visual.json`. O estado real do servidor é **NÃO VERIFICADO** (a semente pode estar velha).

| Cargo | ID / chave | Fonte | Observação |
|---|---|---|---|
| Nível 1 Helper | `1550349011230130176`, `1550349068193235025` | `seed_vulpus.json` `niveis."1"` | gatilhos dos separadores |
| Nível 2 Staff | `1550348338828812288`, `1550348395745517588` | `seed` `niveis."2"` | |
| Nível 3 Admin | `1550348816186867722`, `1550348896306208838` | `seed` `niveis."3"` | |
| **Cargo de equipe sem nível** | `1550349143287922688` | só em `cargos_visual.json:20` (gatilho de separador) | **não está em `niveis`**: conferir no Discord se é Dono/Header/outro; se for equipe, ninguém com ele consegue usar `/timeout` |
| Visitante / Membro / Kitsune | `1550352501281128499` / `1550348265659039924` / `1550348302065860649` | `seed` `cargos_base`; Kitsune também `config.py:160` | |
| Separadores | `1550354590329741342` ("🍂 ━━━━━━"), `1550352394905325578` ("🦊 VULPUS"), `1550354634957398096` ("━━━━━━ 🍂"), `1550352649176752128` ("✦ INFO ✦"), `1550355763501989949` ("✦ CORES ✦"), `1551310104916402216` ("✦ LOVE ✦"), `1554137074557526126` ("✦ MEDALHAS ✦") | `cargos_visual.json:5-13` | postos e tirados sozinhos (`cargos_visual.py:57-98,119-124`) |
| Cores (painel) | 8 ids `1550355987687407646`...`1550357097902768128` + 9 criadas pela Kiza (`CORES_NOVAS`, `config.py:610-613`) | `seed`, `config.py` | `cargos.py:102-131` cria e posiciona |
| Gênero / DM / Idade | 3 / 2 / 2 ids | `seed painel_cargos` | só identificação |
| Níveis de XP "LV 01..20" | 20 ids `1551310143159803904`...`1551310655221403868` | `seed cargos_xp` | `xp.py:142-147` |
| Medalhas | `1554136978734325821`, `1556105175163207800`, `1556105217865551892`, `1556358026900930581` | `cargos_visual.json:50` | tabela `medalhas_cargo` (migração 45) |
| Sugestor | `1561367707914604594` | `config.py:162` | manual; só texto em `vitrine.py:122,269` |
| Chave `cargo_header_staff` / `cargo_header_helper` | definidos em `/administracao setup` | `administracao.py:176-179` | |
| Chave `cargo_helper` | dado pelo botão do tíquete "Solicitar rank" | `fidelidade.py:609-638` | |
| Chaves `cargo_porteiro` ("🚪 Porteiro"), `cargo_novato`, `cargo_bump`, `cargo_apoiador`, `cargo_parceiro`, `cargo_exilado`, `cargo_ping_*` (10), `cargo_influencer_divulgacao` | banco (`config.CARGOS_BASE`, `config.PINGS`) | | veja 2.4 |
| Por clã | 1 cargo líder + 1 cargo membro por clã (7+) | `cla_discord` (migração 28) | `clas_discord.py:97-113` |
| "🎧 Em jogo" | criado se não existir | `proximidade.py:49,247` | acesso à call de proximidade |

### 2.4 Cargos automáticos

| Cargo | Quando | Onde |
|---|---|---|
| Visitante | ao entrar (se a Kiza consegue gerenciar o cargo) | `entrada.py:81-99` |
| Membro | botão "Li e aceito"; tira Visitante | `entrada.py:23-59` |
| Novato | ao entrar; tirado a cada 30 min após `novato_dias` (7) | `entrada.py:108-146` |
| Kitsune | espelha o selo do jogo; PIX concede; mexer à mão é revertido | `ponte.py:1395-1492`; `apoio.py:710-712` |
| Apoiador | doação por PIX | `apoio.py:724-727` |
| Nível de XP | sobe de nível: leva o mais alto, perde os anteriores | `xp.py:142-147` |
| Cores / separadores | escolha no painel; separadores seguem os gatilhos | `cargos.py:136-169`; `cargos_visual.py` |
| Parceiro (hoist, "🤝 Parceiro") | parceria Mega/normal aprovada; tirado ao encerrar | `parcerias.py:673` |
| Exilado (tag cinza, não tira acesso) | `/exilar` e `/suspender` | `moderacao.py:137-163` |
| Pings (10) | botões do painel de pings | `pings.py:158-170,225` |
| Helper | promoção pela staff no tíquete de rank | `fidelidade.py:638` |
| Headers | configurados em `/administracao setup` | `administracao.py:171-180` |
| Cargos de clã | clã nível 7+ | `clas_discord.py` |

### 2.5 Inconsistências Discord x Minecraft

1. **Admin não atravessa**: nível 3 no Discord não vira cargo no jogo (`permissoes.py:71-73,85-96` ignora admin; `cargos_discord.js:42` pula quem já é admin). Quem é Admin no Discord e não é OP/tag no jogo não tem poderes lá (e vice-versa).
2. **Conta ligada é condição**: sem `/minecraft vincular` o cargo não passa (`textos_admin.py:20-21,212`; `/equipe` mostra "sem conta do jogo ligada", `administracao.py:67-71`). Staff sem conta ligada = não é staff no jogo (e o mute do jogo responde "Só a equipe usa isso.").
3. **Sincronia só no sync**: o cargo chega pelo `/mc/sync` (`ponte.py:690-695`), só se `cargos_do_jogo_configurados` e `config().cargosDiscordLigado` no addon (`cargos_discord.js:37`).
4. **Regra de equipe diferente para punir**: no Discord, nível igual não age em nível igual; no jogo, "equipe comum só silencia/bane membro" mas só confere se o alvo está **online** (`mute.js:43-44`, `banimento.js:246`).
5. **Dono**: Discord = `guild.owner_id`; jogo = `DONOS` fixo no código (`config.js:39`) + lista no mundo. Duas fontes independentes.
6. **Helper**: Discord (nível 1) pode `/warn`; no jogo Helper não é `ehStaff`.
7. Cargo de equipe sem nível (item 2.3) quebra a ponte: o jogo recebe `cargo: null` e **tira** a tag que a própria ponte havia posto (`cargo_regras.js:17`).

---

## 3. CANAIS

Fonte de verdade: tabela `config_guild` (chaves `canal_*`), editada em `/setup` (`config.CANAIS_CONFIG`, `config.py:201-243`, 43 funções) e por comandos. Quando não há config, o código procura por nome (`config.CANAIS_POR_NOME`, `:254-270`) ou usa um ID fixo. IDs abaixo vêm do código/semente; existência real = NÃO VERIFICADO.

### 3.1 Canais de moderação e equipe

| Canal / chave | ID (se fixo) | Para que serve | Quem escreve / lê |
|---|---|---|---|
| `canal_logs_mod` | seed `1549268884425539616` (canal avulso "Tralhas do adm"; visibilidade "staff") | embeds de caso (aviso, timeout, kick, ban...), automod, honeypot, raid, transcrições de tíquete, alertas de segurança | escrevem `helpers.enviar_log`, `moderacao.registrar_caso`, `automod`, `honeypot`, `seguranca`, `utils/seguranca.enviar_alerta`; sem canal configurado o log **some em silêncio** (`helpers.py:221-223`) |
| `canal_logs_gerais` | seed = o mesmo canal | entradas/saídas, mensagens editadas/apagadas, cargos e apelidos, verificação, logins do Minecraft (`mc_log`) | `logs.py`, `entrada.py:59`, `ponte.canal_mc("mc_log")` |
| `canal_equipe_logs_punicoes` (#logs-punicoes) | criado por `/administracao setup` | **espelho** de todo `logs_mod` (`CANAL_ESPELHO`, `helpers.py:196,212-220`) | Kiza |
| `canal_equipe_registro_decisoes` | idem | tíquetes fechados, denúncias, cortes, ranks (`espelho="decisoes"`) | Kiza |
| `canal_equipe_painel_admin/staff/helper`, `guia_staff`, `guia_helper` | idem | painéis fixos e guias | `painel_equipe.publicar_paineis` |
| `canal_equipe_fila_denuncias` (#escalonamentos) | idem | casos que Helpers escalam | `painel_equipe.EscalarModal` |
| `canal_adm_staff_incidentes` (#investigacoes) | idem | cada incidente = 1 embed + thread de provas | `incidentes.py:50` |
| `canal_equipe_arquivo_de_casos` | idem | resumo de caso concluído | `incidentes.py:353` |
| `canal_adm_modo` (#log-modo-staff) | idem | uma mensagem por sessão do modo Staff | `ponte._sessao_modo_staff` |
| `canal_equipe_auditoria` | idem | cópia da tabela `auditoria` (a cada 2 min, `administracao.py:376-396`) | `Administracao.espelhar_auditoria` |
| `canal_equipe_aprovacoes` | idem | sentença grave espera 2º Admin | `corte.py:400-403` |
| `canal_equipe_dono` | idem | canal só do dono | n/a |
| `canal_adm_*_call` (Helper, Staff, Headers) | idem | calls de voz da equipe | n/a |
| `categoria_equipe_cortes` + `corte-NNN-nick` | criados por `/corte abrir` | canal de julgamento com acusado e provas | `corte.py:200-214` |
| Categorias `equipe_cat_*` (central, helpers, staff, lideranca, admin, arquivo) | criadas por `/administracao setup` | estrutura das cinco áreas (`estrutura_equipe.py:55-113`) | `administracao.py` |
| `canal_tickets` | seed `1549294913479254096` | painel de tíquetes; os tíquetes são criados na mesma categoria | `tickets.py:112-126,194` |
| `canal_honeypot` | configurado por `/honeypot definir` | canal-isca | `honeypot.py` |
| `canal_transparencia` | `/transparencia canal` | decisões públicas | `transparencia.py` |

### 3.2 Canais gerais e de função (resumo)

Boas-vindas `1549271935144431796`, adeus `1549272157811380234`, regras e verificação `1549272793521070110` (o mesmo canal), painel de cargos `1549272930414895124`, aviso fixo `1549283833931890699` (seed). Constantes em `config.py`: mídias `1549291538138529852` (`:47`), publicações/central de divulgação `1555798080798851163` (`:48,50`), apoiadores `1565726591722463252` (`:53`), seja-um-kitsune `1549277768015937597` (`:55`), updates do Minecraft `1555314364838580307` (`:164`), placares `1561554021989359616` (`:166`), lore `1555290916829401221` (`:273`), feedbacks `1563968537796550727` e dar-feedback `1563967949344211054` (`:275-276`), call da fidelidade `1559733386543759400` (`:557`).

### 3.3 Ponte do Minecraft (`config.MC_CANAIS_PADRAO`, `config.py:139-146`)

| Chave | ID | Uso |
|---|---|---|
| `mc_chat` | `1549284652483616850` | #chat-bridge: o que se fala/entra/sai no jogo vai para cá (webhook com nome e foto do jogador); toda mensagem de pessoa escrita aqui vai para o jogo (`ponte.py:1230-1242`) |
| `mc_ip` | `1561048542976680107` | painel de status do servidor |
| `mc_historico` | `1549286294813806702` | clãs, guerras, Kitsune dado/vencido |
| `mc_login` | `1561363701435469897` | painel de vínculo (botões persistentes) e registro de entradas |
| `mc_online` (voz) | `1561364244505829396` | contador "Online (N)" renomeado no máximo 2x por 10 min (`config.py:167-170`) |

Servidores de Minecraft: `config.MC_SERVIDORES` (`:148-151`).

---

## 4. EMBEDS, MENSAGENS E PAINÉIS FIXOS

### 4.1 Embeds de moderação

| Embed | Construção | Onde ficam os textos |
|---|---|---|
| Caso `{titulo} • Caso #N` (campos Alvo, Moderador, Duração, Motivo, Prova) | `moderacao.registrar_caso` (`:49-75`), tipos e cores em `TIPOS_CASO` (`:25-43`) | `moderacao.py`, `textos.py` |
| DM ao punido "Aviso do servidor X" (warn, timeout, kick, ban) | `enviar_dm` (`:296-313`) | `textos.py:231-238`. **Exílio e suspensão não mandam DM** |
| Reincidência (3 avisos ativos) | `moderacao.py:405-407` | `textos.reincidencia_aviso` |
| Automod, honeypot, raid, nuke, identidade | `automod.py`, `honeypot.py`, `seguranca.py`, `guarda_identidade.py` | `textos.py` (AUTOMOD_*, SEG_*, IDENTIDADE_*), `honeypot.py:79-89` |
| Auditoria (linhas) | `central_adm.linha_auditoria`, `administracao.linha_da_auditoria` | `central_adm.py:46-56` |
| Ficha do jogador | `central_adm.ficha_do_jogador` (`:59-78`) | n/a |
| Manuais da equipe (Staff, Helper, Headers) e aberturas de canal | `administracao.postar_documentacao` (`:326-356`) | **`textos_admin.py`** (`MANUAIS`, `ABERTURAS`) e, dentro do jogo, `addon/.../textos/manual_equipe.js` |

### 4.2 Painéis persistentes (botões que sobrevivem a reinício)

Registrados em `main.py:140-146` (`views_persistentes`) e `add_dynamic_items`:

| Painel | Custom ids | Cog | Quem usa |
|---|---|---|---|
| Painel da Administração / da Staff / dos Helpers | `equipe:admin:*`, `equipe:staff:*`, `equipe:helper:*` | `painel_equipe.py:146-262` | permissão conferida a cada clique (`:58-69`) |
| Tíquetes (abrir: dúvida, denúncia, parceria, outro, rank, feedback) e controles (assumir, fechar) | `kiza:ticket:abrir:*`, `kiza:ticket:assumir/fechar` | `tickets.py:30-65` | abrir: `eh_membro`; assumir/fechar: Staff+ |
| Denúncia (aprovar/rejeitar) e pedido de rank (promover/recusar) dentro do tíquete | `kiza:denuncia:*`, `kiza:rank:*` | `fidelidade.py:156-184` | Staff+ |
| Verificação "Li e aceito" | `kiza:verificar` | `entrada.py:23-59` | qualquer um |
| Alerta de raid (desligar, expulsar contas) | `kiza:seg:desligar/expulsar` | `seguranca.py:34-73` | Staff+ |
| Incidentes (assumir, descartar, em análise, conclusões) | `kiza:inc:{acao}:{id}` | `incidentes.py:144-190` | Staff+ |
| Corte (convocar, sentença, aprovar/recusar) | `corte:{acao}:{id}` | `corte.py:41-104` | Staff+; graves precisam de outro Admin |
| Painéis de cargos (cores, gênero, DM, idade, bump) | via `GRUPOS_CARGOS` | `cargos.py:133-169` | membros |
| Pings, feedback, apoio/doações, divulgação, instagram, parcerias, negociações, clãs, login do Minecraft | vários | respectivos cogs | |

Mensagens fixas mantidas pelo bot (`publicar_ou_editar`, `helpers.py:255-285`, guardam `msg_<chave>` no banco e editam em vez de duplicar): regras, aviso fixo, tíquetes, painel de cargos, pings, doações, feedback, central de divulgação, mural Kitsune, placares, infos/Kitsune/lore/comandos/dúvidas/changelog (`vitrine.py`, atualizados sozinhos com `vitrine_auto`), painéis de equipe e documentação, login/ip do Minecraft.

Painel web (HTTP, servido pelo próprio bot em `site_api/`): login com Discord, módulos por servidor (exige Gerenciar Servidor), registro de alterações e saúde da equipe (`painel_kiza.py:410-431`). **Não tem nenhuma função de punição.** Não existe comando `/painel` isolado (existem `/central-adm`, `/minecraft painel`, `/apoio painel`, `/pings painel`).

---

## 5. COMANDOS DE ADMINISTRAÇÃO

Gerado por varredura do código (`@app_commands.command` + decorators). Nível = `exigir_nivel`; "perm" = `exigir_permissao`.

### 5.1 Discord: moderação

| Comando | Permissão | O que faz |
|---|---|---|
| `/warn membro motivo` | Helper | aviso (caso `warn`), DM, auditoria; no 3º/6º/9º aviso ativo aplica timeout automático |
| `/avisos usuario` | Helper | histórico (15 mais recentes) |
| `/caso numero` | Helper | detalhe de um caso |
| `/remover-aviso numero` | Staff | desativa o aviso (deixa de contar); auditoria; **sem checagem de alvo** |
| **`/timeout membro duracao motivo`** | **Staff** | **timeout nativo (10 s a 28 d)** |
| `/remover-timeout membro [motivo]` | Staff | tira o timeout |
| `/kick membro motivo` | Staff | DM antes, depois expulsa; pré-checa `kick_members` |
| `/ban usuario motivo [apagar_dias] [prova] [prova_texto] [nick_minecraft]` | **Admin** | banimento (pode estar fora do servidor), grava na lista única, rollback se o Discord falhar; **com prova** a pessoa perde o Kitsune |
| `/unban [usuario_id] [motivo] [nick_minecraft]` | Admin | desbane nos dois lados |
| `/ban-minecraft nick motivo [prova]` | Admin | ban de nick (e Discord ligado) |
| `/exilar nick motivo [duracao]` | perm `punishment.exile` (Staff) | exílio só do Minecraft + cargo "Exilado" |
| `/suspender nick motivo duracao` | perm `punishment.suspend` (Staff) | suspensão preventiva até 7 dias |
| `/reavaliar nick decisao nota` | perm `punishment.suspend` | encerra ou mantém, auditado |
| `/banidos` | Staff | lista até 25 banidos (Discord e Minecraft) |
| `/limpar quantidade [membro]` | Staff | purge (1-1000); caso `limpar` |
| `/kitsune-banido ver\|lista\|liberar` | Admin | quem perdeu o Kitsune por ban com prova; `liberar` é excepcional |
| `/corte abrir\|lista` | Staff | julgamento com provas e sentença |
| `/incidente ver\|listar\|historico\|nota\|relacionar\|duplicada\|abrir\|blocos\|abusos` | Staff | investigação de denúncias e detectores |
| `/transparencia publicar\|editar\|retificar` | perm `transparency.publish` (Admin) | decisão pública com histórico; `listar` usa `transparency.create`; `canal` usa `settings.manage` |
| `/honeypot definir\|desligar` | perm `security.manage` (Admin) | canal-isca |
| `/raid ligar\|desligar\|status` | Admin | modo raid manual: **expulsa quem entra** |
| `/seguranca status\|auditoria\|raid-suave` | Staff | estado das proteções, auditoria de permissões (só leitura), raid suave manual |
| `/seguranca aplicar-regras`, `devolver-cargos` | Admin | AutoMod nativo; devolve cargos tirados pelo anti-nuke |
| `/permissoes conceder\|negar\|limpar\|ver` | **só o dono** | permissões granulares por cargo |
| `/central-adm` | perm `logs.view` (Admin) | números, banidos, auditoria paginada, busca de jogador, ações exilar/suspender/banir/liberar |
| `/administracao setup\|manuais` | Admin | cria/reorganiza as cinco áreas da equipe; atualiza manuais |
| `/equipe` | Header ou Admin | quem é equipe, quem ligou a conta, uso do modo Staff |
| `/setup-equipe` | Admin | só aponta para `/administracao setup` |
| `/setup`, `/configuracao`, `/ajustes ver\|definir\|resetar` | Admin | configuração, diagnóstico, números |
| `/minecraft desvincular`, `kitsune` | Staff | desliga conta; lista selos x cargo |
| `/minecraft painel` | Admin | republica ip-e-porta e login |
| `/feedback liberar` | Staff | entrega código de feedback |
| `/resumo-semana` | Staff | números da semana (casos por tipo, quem mais moderou) |
| `/infolastupdate` | Staff | novidades da última atualização |
| `/backup`, `/economia-admin`, `/codigo`, `/canal-regra`, `/cargos-organizar`, `/cargo-lista`, `/apoio`, `/meta`, `/pings`, `/vitrine`, `/sala`, `/votacao` (criar/encerrar Staff), `/instagram`, `/negociacoes criar-canal`, `/proximidade`, `/aniversario-admin`, `/kiza-postar`, `/fidelidade-ajustar` | Admin (alguns Staff) | administração geral |
| `/parceria *`, `/prospectar *`, `/parceria-extra *`, `/pagina *`, `/selo *`, `/limpeza *` | perm `partnerships.manage` (padrão **Admin**; o comentário em `limpeza_inativos.py:24` diz "Staff", mas `permissoes.py:189` diz Admin) | parcerias, páginas pessoais, relatório de inativos (nunca expulsa) |
| `/jornada-admin *` | perm `jornada.admin` (Staff) | Jornada Vulpus |

**Não existem**: `/slowmode`, `/lock`, `/unlock`, `/mute`, `/silenciar`, blacklist, banimento entre servidores/parcerias, comandos de moderação por prefixo.

### 5.2 Minecraft (equipe)

| Ferramenta | Permissão | O que faz |
|---|---|---|
| `/vulpus:staff` (e item do menu) | Staff para o Hub; Helper vê só guia e modo | Hub de Administração: Justiça, Pessoas, Servidor, Sistema, Dono (`menu_admin.js:109-206`) |
| `/vulpus:silenciar`, `/vulpus:dessilenciar`; menu Pessoas > Silenciar | `ehStaff`; Admin/Dono para silenciar equipe | mute de chat com prazo (1 min a 30 d) e motivo |
| `/vulpus:ban`, `/vulpus:exilio`, `/vulpus:desban`, `/vulpus:banidos`; menu Moderação | Staff (exílio), **Admin/Dono (ban)** | lista no mundo, expulsa na entrada e a cada 10 s; envia o pedido ao bot (`/mc/eventos` tipos `ban`/`desban`), repetido até o aceite (`banimento.js:1-14`) |
| Prisão (menu) | Staff (liberar/ver), Admin (local) | restrição de participação; vem da Corte (`prisao.js`) |
| Modo Staff | Header Helper+ | espectador sem coordenadas; log para o Discord |
| Ver inventário | Staff | só leitura; fica no log da equipe |
| Incidentes abertos | Staff | só leitura; quem decide é o Discord |
| `/vulpus:denunciar` | qualquer jogador | cria incidente no bot (`/mc/incidentes`) |
| Varinha da Administração, Configurações, Segurança, X-ray | Admin/Dono | |
| Painel do Dono (`/vulpus:dono`) | Dono | times, guerras, donos, log do dono |
| `/vulpus:darcaudas`, `kitsune`, `resetapelido`, `clabypass`, `definirspawn`, `ruas`, `manual` | Staff | utilitários |

Sincronia de punição Discord <-> Minecraft:
- **Ban/exílio/suspensão**: existe e é robusta. Lista única na tabela `banimentos` (fonte de verdade = bot); o addon recebe `banidos` na resposta do `/mc/status` (todo minuto, `ponte.py:1105-1109`), grava no mundo e expulsa; ban pelo jogo vai ao bot e ao Discord ligado (`ponte._processar_ban`, `:1052-1073`); ban feito direto no Discord também entra na lista (`moderacao.on_member_ban`, `:815-831`).
- **Mute/timeout**: **não existe sincronia nenhuma**. Timeout do Discord não silencia no jogo; mute do jogo não vira timeout nem caso.
- Ações de corte (confisco, prisão, limpeza) vão por fila `acoes_jogo` (`/mc/acoes`, `ponte.py:866-912`) e só valem com o jogador online.

---

## 6. FLUXOS DE PUNIÇÃO PONTA A PONTA

### 6.1 Denúncia

1. **Jogo**: `/vulpus:denunciar` -> `/mc/incidentes` (limite por hora e intervalo: `denuncia_limite_hora`=5, `denuncia_intervalo_seg`=60) -> incidente em #investigacoes (estado Pendente). Detectores (anti-dupe, X-ray) abrem incidentes iguais. **Discord**: tíquete "Denúncia" (`tickets.py`) com botões Aprovar/Rejeitar (`fidelidade.py:156-169`; aprovar soma 1 em "denúncias" da fidelidade do autor, `database/moderacao.py:112-123`). **Helper**: botão "Escalar caso" -> #escalonamentos.
2. Staff assume o incidente (abre thread de provas), conclui com justificativa (Confirmada, Não confirmada, Evidência insuficiente, Encerrada). O incidente **nunca pune sozinho** (`incidentes.py:1-9`).
3. Punição: por **/warn**, **/timeout**, **/kick**, **/exilar**, **/suspender** (Staff), **/ban** (Admin), ou por **Corte** (acusado entra no canal, provas, sentença; grave exige 2º Admin; sentença não grave aplica direto, `corte.py:348-382`).
4. Registro: `casos` (todos), `auditoria` (aviso, ban, unban, exílio, suspensão, reavaliação, sentenças, honeypot, permissões; **não** timeout, remover-timeout, kick, limpar), `banimentos` (ban/exílio).
5. Log: embed em `logs_mod` + espelho em #logs-punicoes (`registrar_caso`); auditoria copiada para #auditoria a cada 2 min.
6. DM ao punido: warn, timeout, kick, ban. Não há DM para exílio/suspensão.

### 6.2 Expiração e recuperação após reinício

| Medida | Como expira | Sobrevive a reinício do bot? |
|---|---|---|
| Timeout do Discord | o Discord expira sozinho | sim (nada a recuperar); não há registro de fim |
| Exílio/suspensão com prazo | loop de 1 min (`moderacao.encerrar_exilios`, `:326-337`) desexila, tira o cargo, grava caso `fim_exilio` + auditoria; o bot só envia ao jogo o que não venceu (`ban_lista_jogo`, `banimentos.py:94-95`) e o addon descarta vencidos (`banimento.js` `lerLista`) | sim, via banco e mundo |
| Modo raid suave | `raid_suave_ate` + loop de 30 s (`seguranca.py:168-177`) | sim |
| Mute do jogo | tag + lista no mundo; sincronização a cada 5 s e no `playerSpawn` (`mute.js:81-112`) | sim, mas só se o pack do chat está ativo |
| Ban pendente do jogo | repetido até o bot responder `ban_ok` (`ponte.py:969`) | sim |
| Avisos (`warn`) | **nunca expiram** (`ativo` só muda com `/remover-aviso`) | n/a |

### 6.3 Honeypot / automod / raid

- Honeypot: apaga, DM, **expulsa** (nunca bane); se não puder, timeout de 24 h; auditoria `honeypot_*` + embed (`honeypot.py:147-183`). Detector de spam multicanal: mesma mensagem com link/menção geral em 4+ canais em 60 s (`:32-34`).
- Automod: apaga + aviso temporário + log; strikes em 120 s; Staff+ imune. Falha de timeout só em log, sem caso (`automod.py:236-238`).
- Raid: manual (`/raid ligar`, expulsa tudo que entra) e suave (timeout em conta nova); anti-nuke só alerta (tirar cargos é opt-in só do dono: `seguranca_nuke_remover_perms`).

---

## 7. PROBLEMAS E RISCOS

| # | Sev. | Problema | Evidência | Correção |
|---|---|---|---|---|
| P1 | Alta | `/timeout` e `/remover-timeout` engolem a falha do Discord: sem log, sem pré-checagem de `moderate_members`/`administrator`, mensagem genérica; `reason` > 512 não truncado | `moderacao.py:489-493,509-513,490,510`; contraste `:531,576` | Patch da seção 1.6 |
| P2 | Média-alta | Mute do jogo isolado do bot: sem caso, sem auditoria, sem DM, sem espelho no Discord | `mute.js:57-58`; `textos_novidades.py:54` ("nada vai ao Discord") | Evento `mute/desmute` em `/mc/eventos` -> `registrar_caso` + `auditar`; ou ao menos log no canal da equipe |
| P3 | Média-alta | Mute do jogo pode ser contornado pelo chat-bridge do Discord (a mensagem entra no jogo sem checar mute) | `ponte.py:1230-1242`; `ponte_chat.js:151-155` | No bot, recusar enfileirar (`mc_chat_enfileirar`) de quem está silenciado; ou o addon filtrar por nome/mapeamento |
| P4 | Média | Silenciar Admin/Dono **offline** é permitido (trava só com alvo online); a tag é posta no `playerSpawn` sem rechecar | `mute.js:42-44,105-112`; igual em `banimento.js:246` | Checar `donoPelaConfig(nome)`, cargos conhecidos do vínculo e, ao entrar, descartar mute de dono/admin |
| P5 | Média | `/timeout`, `/remover-timeout`, `/kick`, `/limpar` sem `banco.auditar`; `/remover-timeout` sem `_checar_alvo` (Staff desfaz timeout de Admin, automod e raid) | `moderacao.py:466-542` vs `:400,439,602` | Auditar; aplicar `_checar_alvo`; exigir `is_timed_out()` |
| P6 | Média | Diagnóstico de hierarquia incompleto: só confere cargos de visitante/membro/helper/painel/XP; não confere Moderar Membros efetivo vs cargos de membros nem 2FA do dono do app | `configuracao.py:1123-1137`; `seguranca.py:407-415`; `utils/seguranca.py:423-434` | Incluir cargos de equipe, Kitsune, Booster, clã, Parceiro e checar `moderate_members` + `mfa_level` + posição da Kiza acima do maior cargo possível de membro |
| P7 | Média | Sem teste dos comandos de timeout/kick/`_checar_alvo`; só ban, limpar, honeypot, seguranca | grep em `tests/` | Testes com `Moderacao.timeout.callback` e fakes de `Member`/`Role` |
| P8 | Média | Semente com cargo de equipe sem nível (`1550349143287922688`); `seed_apply.py` grava direto no banco e o bot só relê no restart (`_niveis` em cache) | `cargos_visual.json:20`; `seed_apply.py:43`; `database/configuracao.py:58-64,72-90` | Mapear o cargo ou removê-lo dos gatilhos; reiniciar o bot depois de `seed_apply`; ou invalidar o cache periodicamente |
| P9 | Média | 93 comandos de nível raiz de 100 permitidos; falha de sync só vira `log.exception` | `main.py:148-156`; varredura AST (93) | Agrupar em subcomandos; alerta ao falhar o sync |
| P10 | Média | Falha ao carregar um cog (ex.: `moderacao`) é só log; o sync seguinte remove seus comandos | `main.py:127-132` | Lista de cogs essenciais com alerta ao dono se faltar |
| P11 | Média | Helper dispara timeout automático via `/warn` (docs dizem "o Helper não pune") | `moderacao.py:370,388-398`; `textos_admin.py:147` | Timeout automático só se o autor for Staff+, ou avisar na regra |
| P12 | Média | Advertência da Corte contra acusado sem Discord grava `alvo_id=0` e não dispara timeout automático | `corte.py:456,461-463` | Resolver pelo vínculo do nick ou pedir o Discord |
| P13 | Média | Portão `servidores`: qualquer servidor que não seja `casa` bloqueia **todos** os comandos (inclui moderação) | `main.py:34-39`; `utils/servidores.py:78-84,126-149` | Alertar o dono quando o servidor principal não é `casa` |
| P14 | Baixa | Mute do jogo: `MAX_MUDOS=200` mas o mundo só grava 30 000 caracteres; `gravar` ignora o retorno e o staff vê "Silenciei" | `mute_regras.js:7`; `mute.js:27`; `core/db.js:170-178` | Limite menor (~100) e checar `salvarMundo` |
| P15 | Baixa | Comando do jogo: parâmetros `texto` (String) de uma palavra; `/vulpus:silenciar Fulano 30m spam no chat` tende a dar erro de sintaxe (comportamento do Bedrock NÃO VERIFICADO); `lerDuracao` só aceita `d h m` | `mute.js:148-155`; `mute_regras.js:14-26` | Documentar aspas ou juntar o restante como motivo; aceitar `s`/`w` |
| P16 | Baixa | Manuais desatualizados: o do jogo não cita o mute; docs dizem "#incidentes" e o canal é "#investigacoes" | `manual_equipe.js:63`; `incidentes.py:3` vs `estrutura_equipe.py:80` | Atualizar textos |
| P17 | Baixa | IDs e nomes hardcoded: canais/cargos em `config.py`, `DONOS=["C0brs"]`, guild nas sementes, `servidores._tem_canal_conhecido` usa IDs fixos | `config.py:47-55,139-146,160-166,273-276,557`; `config.js:39`; `servidores.py:152-161` | Mover para configuração; mostrar IDs mortos em `/configuracao` |
| P18 | Baixa | Avisos nunca expiram; 3 avisos "para sempre" contam como reincidência | `database/moderacao.py:39-51` | Prazo de validade por ajuste |
| P19 | Baixa | `/avisos` e histórico ficam por `alvo_id` Discord; ban de nick sem vínculo não aparece em `/avisos` | `moderacao.py:412-429` | Ficha unificada (já existe em `/central-adm`) |
| P20 | Baixa | AutoMod nativo isenta só cargos nível 2 e 3; o Header Staff sem cargo Staff não é isento | `utils/seguranca.py:264-274` | Incluir `cargo_header_staff` |
| P21 | Baixa | Falha do automod ao dar timeout (`_punir`) sai sem caso e sem alerta à staff | `automod.py:236-238` | Registrar caso "falha" ou alerta em `logs_mod` |
| P22 | Baixa | Logs somem em silêncio se `canal_logs_mod` não existe/sem permissão | `helpers.py:221-235` | `/configuracao` já mostra; avisar também ao punir |

---

## 8. CHECKLIST DO DONO (o que só olhando o Discord/servidor se confirma)

Faça nesta ordem; cada passo elimina uma causa.

1. **Reproduzir e anotar a mensagem exata.** Peça a um Staff para rodar `/timeout membro:<um membro comum> duracao:10m motivo:teste` e copie o texto de resposta. Use a tabela 1.3 para saber a causa.
2. **Posição da Kiza**: Configurações do servidor > Cargos. O cargo gerenciado "Kiza" precisa estar **acima** de Staff, Header Staff, Helper, Kitsune, Booster, LV (1-20), cores, Parceiro, clãs e separadores que membros possam ter.
3. **Permissão "Moderar Membros"**: no cargo da Kiza, ligada. Ligue também Gerenciar Cargos, Expulsar, Banir, Gerenciar Mensagens, Ver registro de auditoria, Gerenciar Apelidos. Atalho: `/configuracao` (Admin) mostra "Minhas permissões" e o que falta.
4. **Níveis**: `/setup` > Níveis de permissão. Os cargos reais da equipe precisam estar em Staff (2) e Admin (3). Confira se o cargo `1550349143287922688` é de equipe e se está mapeado. Use `/equipe` (Header ou Admin): quem não aparece não está mapeado.
5. **Nome real dos cargos e canais**: compare com as tabelas 2.3 e 3 (os IDs vêm da semente; se algo foi apagado e recriado, o ID mudou).
6. **Integrações**: Configurações do servidor > Integrações > Kiza > Comandos. Veja `/timeout` (e os outros): sobrescrições de cargo/canal. Confira também "Usar comandos de aplicativos" no canal em que a equipe digita.
7. **2FA de moderação**: Configurações > Segurança. Se "Exigir 2FA para moderadores" está ligado, a conta dona do aplicativo (Developer Portal) precisa ter 2FA. `/seguranca status` mostra o estado.
8. **Alvo**: não pode ter permissão Administrador; o cargo mais alto dele precisa ser menor que o da Kiza e menor que o do Staff.
9. **Railway (variáveis e logs)**: `COGS_DESATIVADOS` não pode conter `moderacao`; `DEV_GUILD_ID` vazio em produção; `SERVIDORES_CASA` com o servidor da VULPUS. Nos logs procure: "Falha ao carregar o cog", "Não consegui sincronizar os comandos", "Erro <código>".
10. **Cargo Silenciado**: confirme que **não** existe (o código não o usa). Se a equipe espera um cargo "Silenciado" com bloqueio por canal, isso é recurso que precisaria ser criado.
11. **Se o problema é o mute do jogo**:
    - `/equipe`: o Staff tem conta ligada? (sem conta, não há tag de staff no jogo).
    - No jogo: `/vulpus:staff` > Pessoas > Silenciar deve aparecer. O comando `/vulpus:silenciar` com várias palavras precisa de aspas: `/vulpus:silenciar "Nick" 30m "motivo com espaços"`.
    - No painel BedHost: o pack **Vulpus Chat 0.2.16** está ativo (beta APIs) e listado com a versão certa nos `world_behavior_packs.json` do mundo? Sem ele, o mute não bloqueia nada (o BP só põe a tag). Memória do projeto cita apenas `Vulpus_BP`/`Vulpus_RP` (NÃO VERIFICADO para o chat).
12. Depois de ajustar, repita o passo 1. Alterações feitas por `/setup` valem na hora; se usar `seed_apply.py`, **reinicie** o bot (cache de níveis).

---

## 9. Limites desta investigação

- Não foi possível ver o Discord real (cargos, posições, permissões, sobrescritas), o Railway (variáveis, logs) nem o servidor BedHost (packs ativos). Tudo isso é NÃO VERIFICADO e está nas seções 0.1 e 8.
- Contagem de comandos (93 de 100) vem de varredura estática; comandos criados por outros meios não aparecem.
- Comportamento do Bedrock com parâmetros `String` de custom commands e limite de 512 caracteres do `reason` do Discord: conhecimento externo, marcado como NÃO VERIFICADO.
- Nenhum arquivo do repositório foi alterado; scripts de apoio ficaram na pasta temporária da sessão.
