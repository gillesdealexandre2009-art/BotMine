# Incidentes, denúncias, histórico de blocos e detectores

Spec de 28/10/2026. Cobre: denúncias dentro do jogo, estrutura compartilhada de incidentes, histórico seletivo de blocos, anti-dupe nativo e anti-xray.

## 1. Princípios (valem para tudo)

- **Suspeita não é condenação.** Um incidente é *informação para investigar*. Nada aqui bane, apaga item ou pune sozinho. Quem decide é a equipe, com evidência e justificativa registradas.
- **Denúncia não é prova.** Vários reports ou alertas sobre a mesma pessoa também não são prova independente.
- **Dado do cliente é não confiável.** O bot valida tudo de novo (campos, tamanhos, formatos, permissões); o jogo nunca é a única barreira.
- **Autoria só quando existe.** Pistão, hopper e TNT não dizem quem os usou: a autoria fica *desconhecida*. Nunca se inventa um autor por proximidade; jogadores por perto, quando listados, são *contexto* separado.
- **Dados do denunciante ≠ dados do servidor.** O embed e o banco mantêm os dois separados. A localização enviada pelo jogo é *aproximada* (múltiplos de 16).
- **Não ativar detector experimental como definitivo.** Detector novo começa desligado ou só registrando, até ser validado.
- **Falsa proteção não entra.** Se a API não permite, documentamos a limitação (seção 9).

## 2. Auditoria (o que existia e o que a plataforma permite)

| Item | Situação |
|---|---|
| Plataforma | Bedrock Dedicated Server 1.26.60.x (Bedhosting), API de script estável `@minecraft/server` 2.10.0; beta só no chat e na ponte |
| Anti-xray | já havia `sistemas/xray.js` (proporção de minérios raros numa janela, aviso à staff, 40 alertas no mundo, sem Discord) |
| Denúncia | só o tíquete "Denúncia" do Discord (aprovar/recusar, conta para a fidelidade do Helper) |
| Antidupe de terceiros | havia um pack de terceiros inativo no servidor; a decisão é **só addons nossos**, então o anti-dupe é nativo |
| Armazenamento no jogo | propriedades dinâmicas do mundo (30.000 caracteres por chave na Vulpus): não comporta histórico de blocos |
| Persistência real | SQLite do bot (Railway), acessado pela ponte (`vulpus_ponte_bp`, `@minecraft/server-net`) |
| Notificação | embeds no Discord (cog de incidentes) e mensagem no chat para a staff online |

**Eventos da API 2.10 estável** (verificados nos tipos): `playerPlaceBlock`, `playerBreakBlock` (com `brokenBlockPermutation`), `playerInteractWithBlock`, `pistonActivate` (sem jogador), `blockExplode`, `blockContainerOpened/Closed`, `entityContainerOpened/Closed`, `playerInventoryItemChange`, `entityItemDrop/Pickup`, `playerSpawn/Leave`. **Não existe** evento de edição de placa, nem de item movido por hopper, nem do instante de salvamento do chunk. `beforeEvents.chatSend` é beta (o pack do chat já o usa).

## 3. Arquitetura

```
 jogo (vulpus_bp)                 ponte (vulpus_ponte_bp)          bot (Kiza, Railway)
 ────────────────                 ───────────────────────          ───────────────────
 denuncias.js ──► incidentes_cliente.js ──► POST /mc/incidentes ──► validação + limites + SQLite
 xray.js, antidupe.js ─► enviarAlerta (fila 40) ─►                    └► cog Incidentes: embed + botões
 blocos_log.js ──────► lotes de 40 ─────────► POST /mc/blocos    ──► acoes_bloco (retenção)
 staff: Incidentes (abertos) ◄────────────────  GET /mc/incidentes/abertos
 aviso "analisada" ◄──────────────────────────  POST /mc/incidentes/avisos
```

O pack da Ponte só repassa caminhos de uma lista fechada (`CAMINHO_VALIDO`) e corpo de até 8.000 caracteres.

## 4. Modelo de dados (bot, migrações 21 e 22)

- `incidentes`: `id`, `origem` (denuncia, antidupe, antixray, manual), `categoria`, `estado`, `confianca` (indício, padrão suspeito, evidência confirmada), `denunciante_id/nome`, `alvo_id/nome/norm`, `descricao` (do denunciante), `dados` (JSON coletado pelo servidor), `grupo` (agrupa alertas repetidos), `responsavel_id`, `duplicado_de`, `canal_id/mensagem_id`, `avisado`, datas. Índices por estado, alvo, denunciante e grupo.
- `incidente_historico`: toda transição (quem, quando, de, para, justificativa). **Nunca é editado.**
- `incidente_evidencias`: `fonte` = denunciante | servidor | equipe, `tipo`, `conteudo` (até 60 por incidente).
- `incidente_relacoes`: liga incidentes (relacionada | duplicada) sem apagar nenhum.
- `incidente_abusos`: tentativas de abusar das denúncias (intervalo, limite por hora, repetida).
- `acoes_bloco`: `ts`, `jogador_id` (vazio = desconhecido), `jogador_nome`, `acao`, `bloco`, `dim`, `x`, `y`, `z`, `extra`. Índices por jogador, por área (dim, x, z) e por hora (purga).

**Estados:** Pendente › Em análise › {Evidência insuficiente, Confirmada, Não confirmada} › Encerrada. Conclusões exigem justificativa (mín. 5 letras). Reabrir é permitido.

## 5. Fluxos

**Denúncia in-game** (`/vulpus:denunciar` ou Menu › Servidor › Denunciar): escolhe um jogador online, a categoria (X-ray, dupe/bug, cheats, conduta, abuso, outra) e descreve (mín. 10, máx. 300 letras) › confirma › o jogo junta dimensão e local aproximado › o bot valida, aplica limites e cria o incidente › a equipe é avisada no Discord (embed + botões) e no chat da staff online › o jogador recebe "registrada #N". Mais tarde, ao entrar, recebe "analisada e encerrada" (**sem o resultado**).

**Alerta automático:** detector › `enviarAlerta` (fila de 40, até 5 tentativas) › bot cria o incidente ou, se já há um **aberto do mesmo grupo**, junta como evidência do servidor (sem spam) › embed atualizado.

**Consulta de blocos:** `/incidente blocos jogador|região|período|ação|bloco` (só Staff).

**Anti-abuso (no bot, não só no jogo):** intervalo mínimo (`denuncia_intervalo_seg`, 60), limite por hora (`denuncia_limite_hora`, 5), denúncia repetida (mesmo denunciante, alvo e categoria em 10 min), não pode denunciar a si mesmo, descrição mínima/máxima, texto sem códigos § nem caracteres de controle, menções do Discord neutralizadas. Cada tentativa barrada fica em `incidente_abusos` (`/incidente abusos`).

## 6. Detectores

| Id | Sinal | Nível | Estado | Ajuste |
|---|---|---|---|---|
| `xray_v2` | proporção de minérios raros na janela **e/ou** minérios raros sem ar natural ao lado (descontado o túnel que o jogador cavou há <60 s) | indício (1 evidência) ou padrão suspeito (2) | ligado, só alerta | `xrayLigado`, `xrayMinerios`, `xrayJanelaMin`, `xrayPct`, `xrayOcultosMin` |
| `dupe_ilegal_v1` | pilha com quantidade fora de 1..máximo do item (`playerInventoryItemChange`) | indício | ligado, só registra | `antiDupeLigado` |
| `dupe_planta_v1` | pistão estendendo a até 2 blocos de planta alta de 2 blocos | indício | **experimental, desligado** | `antiDupePlantaPistao` |

- **Não são implementados** (e por quê): dupes de relog/desconexão, borda de chunk, hopper movendo item e bundle em hopper. A API não entrega os eventos necessários; fingir que existe proteção seria pior que não ter. A pesquisa (out/2026) não achou nota oficial confirmando dupes ativos em 1.26.x.
- **Para ativar `dupe_planta_v1`:** primeiro confirmar, num mundo de teste isolado, que esse dupe existe nesta versão; depois medir falsos positivos (jardins, fazendas de bambu/cana) com o alerta só registrando.
- O anti-xray **não impede** o X-ray: o servidor manda os blocos reais ao cliente. Só detecta e registra.

## 7. Histórico de blocos

Registra só o que importa: baús (todos os tipos), hoppers, droppers, dispensers, pistões, TNT, placas, caixas de shulker e minérios raros. Ações: `colocou`, `quebrou`, `abriu` (contêiner), `interagiu` (placa). Ignora espectador e dimensões internas (`vulpus:*`), e repetições iguais em 1 s. Vai em lotes de 40 a cada 5 s, com fila de 400 (se o bot cair, as mais antigas se perdem). Placa: registra colocação e interação; o **texto** não é registrado (não há evento de edição).

**Retenção:** `blocos_retencao_dias` (30). O bot apaga em lotes de 5.000 a cada hora. Incidentes **encerrados** e parados há mais de `incidente_retencao_dias` (365) perdem denunciante e descrição (o alvo, o estado e o histórico de decisões ficam, para continuar auditável).

## 8. Permissões

Botões e comandos conferem o nível **no servidor** (Staff ou Header Staff; Admin passa). Esconder botão não é segurança. O Helper e o Header Helper **não** mexem em incidentes nem consultam blocos (têm coordenadas e dados de investigação). O endpoint de blocos e de incidentes exige o token da ponte.

## 9. Limitações conhecidas

- Sem prevenção de X-ray (plataforma). Detecção estatística tem falso positivo: por isso só alerta e pede conferência do histórico e de vídeo.
- Autoria desconhecida em ações de pistão, hopper e TNT.
- O texto de placas não é registrado; o chat não é guardado como evidência (hoje o chat só vai para o Discord).
- Denúncia só de jogador **online** na primeira versão (offline: tíquete no Discord).
- Se o bot estiver fora do ar, denúncias falham com aviso ao jogador (podem ser refeitas) e alertas esperam numa fila curta; o histórico de blocos perde os mais antigos.
- Os limites exatos do `@minecraft/server-net` (requisições simultâneas, corpo) não são documentados; o pack da Ponte limita o corpo a 8.000 caracteres.

## 10. Como a equipe investiga (resumo)

1. Abra o incidente (botão **Assumir**). 2. Leia *o que o denunciante disse* e *o que o servidor coletou* (são campos separados). 3. Consulte `/incidente blocos` (jogador, região, período) e outros incidentes do mesmo jogador (`/incidente listar jogador:`). 4. Peça vídeo/prova se faltar. 5. **Relacione** casos do mesmo evento (`/incidente relacionar`) e encerre duplicadas (`/incidente duplicada`). 6. Conclua com **justificativa**. 7. Punição, se houver, segue as Regras (Art. 8) e **não** é automática.

**Critérios de monitoramento dos detectores** (revisar a cada 2 semanas): quantos alertas viraram *Confirmada* x *Não confirmada*; se um jogador gera alertas repetidos sem confirmação, ajustar o limiar (não ignorar o jogador). Detector com muita *Não confirmada* sobe de limiar ou volta a "só registra".

## 11. Arquivos

Bot: `utils/incidentes.py` (regras), `database/incidentes.py`, `database/blocos.py`, `cogs/incidentes.py`, `cogs_minecraft/ponte.py` (rotas `/mc/incidentes`, `/mc/incidentes/avisos`, `/mc/incidentes/abertos`, `/mc/blocos`), `migrations.py` (21, 22), testes `tests/test_incidentes.py` e `tests/test_addon_incidentes.py`.
Jogo: `core/incidentes_regras.js` (regras puras), `sistemas/incidentes_cliente.js`, `denuncias.js`, `blocos_log.js`, `antidupe.js`, `xray.js`, textos em `textos/denuncias.js`.

## 12. Fontes (pesquisa de 28/10/2026)

Fatos verificados: tipos locais do `@minecraft/server` 2.10.0; [WorldAfterEvents (Microsoft Learn)](https://learn.microsoft.com/en-us/minecraft/creator/scriptapi/minecraft/server/worldafterevents); [server.properties do BDS (sem opção anti-xray)](https://learn.microsoft.com/en-us/minecraft/creator/documents/bedrockserver/server-properties); [Paper anti-xray](https://docs.papermc.io/paper/anti-xray) (Java; exige alterar o pacote de chunk); [ActualAntiXray (PocketMine)](https://github.com/ColinHDev/ActualAntiXray); [Bundle+hopper corrigido (1.21.101/113)](https://mp1st.com/title-updates-and-patches/minecraft-new-update-3-18-applies-fixes-via-bedrock-1-21-101).
Inferência (não confirmada em teste): que o BDS vanilla não oferece nenhuma ocultação de minério; que dupes de relog/borda de chunk persistem em 1.26. Guias de CoreProtect (inserção em lote, retenção) são da comunidade, não documentação oficial.
