# cogs_minecraft — ponte Discord ↔ Minecraft

- `ponte.py`: o cog. Sobe um servidor HTTP (aiohttp) dentro do bot, que o servidor de Minecraft consulta, e traz os comandos
  `/minecraft vincular`, `conta`, `desvincular` (staff) e `painel` (admin), além do painel de login com botões.
- `embeds.py`: funções puras que viram evento do jogo em embed (e montam os painéis do ip-e-porta e do login). Sem Discord conectado
  dá para testar tudo.

## O que a ponte faz
- **Chat** (`mc_chat`, 💬・chat-bridge): as mensagens do jogo saem por um webhook ("Vulpus Chat", criado sozinho) com o nome do jogador e a foto do Discord só se ele é Kitsune (senão `config.MC_AVATAR_PADRAO`, a cara cinza do site); sem webhook a Kiza posta `**nome** » texto`. Mensagens, entradas, saídas, mortes, sequências de abates, níveis e conquistas do jogo
  (minigames ficam de fora); o que se escreve nesse canal aparece no jogo.
- **Histórico** (`mc_historico`, 📖・histórico): clãs que nascem e se despedem; guerras que começam e como terminam.
- **IP e porta** (`mc_ip`, 🚪・ip-e-porta): painel com os dois endereços, o passo a passo e o status (quem está jogando). O servidor
  manda o status a cada minuto; sem notícias por `MC_STATUS_VALIDADE` segundos o painel mostra "fora do ar".
- **Login** (`mc_login`, ✅・log-in): só o painel com botões (Vincular conta, Minha conta, Como funciona). Os registros de logins,
  logouts, vínculos, desvínculos e códigos recusados vão para os logs gerais da staff (`canal_logs_gerais` do `/setup`).
- **Vínculo**: quem não tem a conta ligada fica com a tela preta no jogo e vê um código de 6 letras (vale 15 min);
  `/minecraft vincular` ou o botão liga a conta. Uma conta do jogo por pessoa e uma pessoa por conta. O vínculo é reconhecido
  pelo id do jogador e, se o id mudar (mundo copiado, servidor novo), pelo nome: ele não se perde.
- **Caudas e XP unificados**: o saldo e o XP do Discord (`perfis`) são a verdade. O jogo manda a *diferença* desde a última
  sincronização, com uma chave única (reenviar não soma duas vezes), e recebe o total de volta. A primeira sincronização manda
  tudo o que o jogador tinha: é a fusão (soma dos dois lados).

- **Kitsune**: quem manda é o jogo. A soma (`/mc/sync`) leva `kitsune: {ativo, ate}` (fim em ms, 0 = sem prazo) e o status (`/mc/status`) leva `kitsunes: [{nome, ate}]` (todos os selos com prazo, também de quem está offline). O cargo do Discord segue (tabela `mc_kitsune`, migração 8); selo vencido perde o cargo na checagem de 5 em 5 minutos; mexida manual no cargo de quem tem conta ligada é desfeita.

Os canais vêm do `/setup` (`canal_<chave>`) ou, sem isso, de `config.MC_CANAIS_PADRAO`. Os endereços ficam em `config.MC_SERVIDORES`.

## Rotas (todas com `Authorization: Bearer <MC_BRIDGE_TOKEN>`)
| rota | para quê |
|---|---|
| `POST /mc/vinculo` `{id, nome}` | diz se a conta está ligada ou devolve o código |
| `POST /mc/sync` `{id, nome, chave, caudas, xp}` | soma a diferença e devolve `{saldo, xp}` |
| `POST /mc/eventos` `{eventos: [...]}` | posta nos canais (tipos em `embeds.TIPOS_EVENTO`, campos em `ponte.validar_evento`). `staff_modo` `{nome, acao: entrou|saiu|tp, cargo, alvo, dur}` vai para o canal `canal_adm_modo` (criado por `/administracao setup`) e para a tabela `adm_atividade` |
| `POST /mc/status` `{online: [...]}` | atualiza o painel do ip-e-porta |
| `GET /mc/chat?desde=N` | mensagens do chat-bridge depois de N (`-1` = só o marcador) |
| `POST /mc/cla/discord` `{acao: criar|sync|arquivar, cla_id, tag, nome, nivel, dono, por, membros}` | canal Discord do clã (nível 7+): categoria + cargos Líder e Membro. Idempotente (UNIQUE por clã + trava), só o líder cria, desfaz tudo se falhar no meio. Código em `clas_discord.py`, tabela `cla_discord` (migração 28) |
| `GET /mc/saude` | `{ok: true}` |
| `POST /pix/webhook` | aviso do Mercado Pago (sem o token da ponte): manda o cog `apoio` conferir o pagamento na API. Veja o README da raiz, seção 8.1 |

**Incidentes e histórico de blocos** (migrações 21 e 22; spec em `addon/docs/spec/06_spec_incidentes.md`):
- `POST /mc/incidentes`: denúncia (`origem: denuncia`, com `denunciante`, `alvo`, `categoria`, `descricao`, `contexto`) ou alerta de detector (`antidupe` / `antixray`, com `confianca` indicio|padrao, `grupo`, `motivo`, `dados`). Responde `{ok, id, novo}` ou `{ok: false, erro}` (`limite_hora`, `intervalo`, `repetida`, `desligado`, `descricao_curta`, `propria`...). Valida tudo, aplica os limites (ajustes `denuncia_*`) e registra tentativas de abuso. Alertas do mesmo `grupo` com incidente aberto viram evidência dele.
- `POST /mc/incidentes/avisos` `{id}`: números das denúncias do jogador já analisadas e ainda não avisadas (**sem o resultado**).
- `GET /mc/incidentes/abertos`: os 10 incidentes abertos mais novos (a equipe vê no jogo; quem decide é o Discord).
- `POST /mc/blocos` `{itens: [...]}` (até 200 por pedido; o pack da Ponte limita o corpo a 8.000 caracteres, então o jogo manda 40): histórico seletivo de blocos. Autoria vazia = desconhecida.

`POST /mc/sync` também devolve `cargo`: o cargo do jogo que o Discord diz que a pessoa tem (`staff_header`, `staff`, `helper_header`, `helper`) ou `null` se nenhum.
O campo só vem se o `/setup` já definiu algum cargo de Helper, Staff ou Header e a pessoa está no servidor; sem ele, o jogo não mexe em nada. O jogo (`sistemas/cargos_discord.js`)
só tira o que a própria ponte pôs (tag `vulpus:cargo_discord`), nunca rebaixa um cargo dado à mão e nunca mexe em Admin. Quem decide é `utils/permissoes.cargo_do_jogo`.

`POST /mc/sync` também aceita `kitsune_ok: [ids]` (compras de Kitsune que o jogo já aplicou) e devolve `kitsune_conceder: [{id, ate}]` com as que faltam.

## Configuração (variáveis de ambiente do Railway)
| variável | para quê |
|---|---|
| `MC_BRIDGE_TOKEN` | segredo que o servidor manda em `Authorization: Bearer ...`. **Sem ele a ponte não sobe.** |
| `PORT` | porta HTTP (o Railway define sozinho). Gere um domínio público para o serviço. |
| `MC_GUILD_ID` | só se o bot estiver em mais de um servidor |
| `MC_MAX_JOGADORES` | vagas mostradas no painel, no formato 0/12 (padrão 12) |

O token e o endereço também ficam no servidor do jogo (arquivos de segredo da pasta `config/`); nunca no repositório.

## Dados e permanência
Tudo está no SQLite do bot (migração 7): `mc_vinculos`, `mc_codigos`, `mc_sync`, `mc_chat`, `mc_historico`. Nada é apagado numa
atualização; desvincular só tira a ligação (o saldo e o XP ficam) e deixa um registro em `mc_historico`.
`transacoes` continua sendo o livro-razão: cada soma vinda do jogo tem `tipo = 'minecraft'` e a chave do envio em `ref`.

## Lições do bot do SONHE (para não repetir)
- Rank/ações críticas não devem ir numa fila em memória "consumida ao ler": use confirmação (ack) e persista no banco.
- Entregar item/dinheiro em dois lugares exige "claim primeiro, entrega depois" com trava compartilhada, senão duplica.
- Serializar itens perde dados (poções, bundles, banners...): use allowlist de itens.

## Chat de voz por proximidade

O jogo manda `POST /mc/prox` (`{pos:[{id,nome,d,x,y,z,livre}]}`) a cada ~3 s quando alguém anda, e a cada 15 s como sinal de vida; só vão jogadores com a conta ligada. O cog `proximidade.py` junta quem está a até `prox_entrar` blocos (e só separa além de `prox_sair`, histerese) e **move** cada pessoa para uma sala de voz temporária da categoria "Proximidade". Sozinho, ou em minigame/Intervalo/mistério/outra dimensão/sumido (`livre=false`), a pessoa volta para a sala de entrada.

- O Discord **não** deixa um bot mudar o volume de ninguém: a proximidade é por grupos de sala, não por distância.
- Só move quem já está numa sala da categoria (entrar na sala de entrada é o "sim"); nunca puxa gente de outras calls.
- `/proximidade configurar` (admin) cria a categoria e a entrada; `/proximidade pausar|retomar` (qualquer um); `/proximidade status` (staff). Ajustes em `/ajustes`: `prox_ligada`, `prox_entrar` (48), `prox_sair` (64), `prox_espera_seg` (6), `prox_max_salas` (15). O bot precisa de **Gerenciar canais** e **Mover membros**.
- No jogo: `proximidadeLigada` (painel da staff, grupo do vínculo). O pack da ponte (0.1.1) passou a aceitar o caminho `/mc/prox`.

## Banimento e exílio (migrações 27 e 29)
- Lista única `banimentos` (fonte da verdade: o bot). `tipo='ban'`: Discord + jogo, permanente. `tipo='exilio'`: **só o jogo** (kick repetido) com prazo (`expira_em`), e no Discord só o cargo-tag **Exilado** (`cargo_exilado` na configuração, criado sozinho). Prazo vencido: a lista do jogo já o ignora na hora e a rotina de 1 minuto (`encerrar_exilios`) fecha o caso, tira a tag e audita.
- Jogo: `/vulpus:ban`, `/vulpus:exilio nick 3d motivo`, `/vulpus:desban`, `/vulpus:banidos`. Discord: `/ban`, `/ban-minecraft`, `/exilar`, `/unban`, `/banidos`. Pedidos do jogo vão em `POST /mc/eventos` (tipos `ban`/`desban`, `tipo`, `dur`) e repetem até o aceite (`ban_ok`).
- Limite honesto: o servidor não tem ban nativo. Conta nova com outro nick escapa de um ban só por nick; com vínculo, o id da conta é usado.
- `auditoria` (migração 28) é só-acrescentar: gatilhos recusam UPDATE e DELETE.
