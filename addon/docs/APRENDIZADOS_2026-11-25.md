# Aprendizados de 22 a 25/11/2026 (Jukebox, emojis, equipe, desempenho, botão do painel)

Anotado para não se perder entre conversas. Escrito por Claude a pedido do dono. Nada aqui contém chave nem senha.

## 1. Botão do painel lateral (HUD) — o que descobrimos (RP 0.3.121 a 0.3.148)

**Resultado final:** botão sol/lua (28x28) no canto de cima, à direita, do placar. **Funciona com DUPLO TOQUE** (limite do jogo, ver abaixo). Está no `vulpus_rp/ui/vulpus/vulpus_hud.json` (`botao_painel`, texturas `botao_sol.png` e `botao_lua.png`). O placar (`caixa`) ficou fixo no canto de cima, à direita (`anchor top_right`, offset `[-4, 36]`), para o botão ficar sempre no canto dele.

**Fatos confirmados (testados pelo dono no celular):**
- Botão de HUD **só responde ao 2º toque** (o 1º só "seleciona"). Testado com: botão à mão, `button_up_right_of_first_refusal`, `always_handle_pointer`, `consume_hover_events`, `focus_enabled` (várias combinações, 50 variantes) e **cópias do `common.toggle` do próprio jogo**. Nenhuma tirou o duplo toque. Conclusão: é limite do jogo na tela de jogo. **Não gastar mais reinícios tentando consertar isso por JSON.**
- A posição e o tamanho do botão estão certos (duplo toque no meio de um botão grande funciona).
- Botão `type: button` fica "apertado" até tocar em outro botão (mesma causa: o "soltar" só chega no próximo toque). Por isso o visual de apertado não presta; usar toggle.
- **Toggle precisa de TODOS os estados**: `checked_control`, `unchecked_control`, `checked_hover_control`, `unchecked_hover_control`, `checked_locked_control`, `unchecked_locked_control` (e os `_locked_hover`). Sem os de hover, a alavanca **some depois do toque**.
- **Ligar o painel ao toggle** funciona com UM salto: no `conteudo_painel`, `bindings: [{binding_type: view, source_control_name: "<nome do toggle>", source_property_name: "#toggle_state", target_property_name: "#visible"}]` (padrão da tela "Como jogar" do jogo). A versão com intermediário (`grupo_botao`) não escondia nada.
- **A área de toque é a do desenho que aparece**, não a do toggle: filho pequeno = hitbox pequena. Usar UMA imagem do tamanho do botão por estado, sem filhos.
- `flip_book` dentro do estado do toggle deixou a imagem **invisível** (0.3.138). `anims` de `alpha` funcionam; `offset` em filho piorou a hitbox.
- Som: `sound_name: "random.click"` no toggle funciona.
- Botão no canto de cima, à direita, **fora** da faixa dos botões de toque do jogo (eles roubam toque).
- Alternativas que SEMPRE funcionam com 1 toque: botão **Ocultar painel** dentro do chat (escreve `/vulpus:hud`), o comando `/vulpus:hud`.
- Pendente de decisão do dono: item/menu "Esconder placar" (1 toque, recomendado) ou botão na tela do chat.

**Ferramenta:** `tools/verificar_ui.py` extrai a UI vanilla do jogo instalado (`C:\XboxGames\Minecraft for Windows\Content\data`, via `brarchive.extrair_pacote(..., prefixo="ui")`). Os ~64 "erros" de flags `§` e "não é descendente deste controle" são **limitação da ferramenta**, existiam antes e o jogo aceita. Os avisos "definição não usada" das animações também.

## 2. Equipe: silenciar, ver inventário, farms e emergência (BP 0.3.149, chat 0.2.16)

- `sistemas/mute.js` + `mute_regras.js` + `textos/mute.js`: `/vulpus:silenciar <nick> <30m|2h|1d> <motivo>`, `/vulpus:dessilenciar`, menu da equipe. Lista no mundo (`vulpus:mudos`), tag `vulpus:mudo`; o **pack Vulpus Chat** barra a mensagem (`vulpus_chat_bp/scripts/main.js`) e `ponte_chat.js` não manda ao Discord. Sem o pack de chat, o mute não bloqueia o chat do jogo.
- `sistemas/inventario_staff.js` + `inventario_regras.js`: `/vulpus:inventario <jogador>`, só leitura, registra no log da equipe.
- `sistemas/desempenho.js`: detector de farms (`farms_regras.js`, quadras de 32 blocos, 25+ bichos ou 60+ itens) e modo emergência (TPS < 12 por 45 s → `doMobSpawning=false` + `limparAgora("imediato")`; sai com TPS > 18 por 60 s; intervalo mínimo de 10 min; estado em `vulpus:emergencia`, retoma após reinício).
- Testes: `tests/test_addon_staff_mute_farms.py` (Node, regras puras). `npx tsc` nos 3 packs limpo. **Os menus não foram testados no jogo.**

## 3. Desempenho do servidor (medido em 25/11)

- Plano BedHost: 6 GB, CPU 320%, tick principal em **um único núcleo**. Tick-distance 4.
- Medição de 25 min com 2 a 3 pessoas: CPU média 42%, máxima 164%, memória 1,1 a 1,5 GB. Picos de 119 a 164% sem causa conhecida (provável geração de terreno ou sistema nosso pesado).
- Estimativa: ~10 pessoas confortáveis, 12 a 14 no máximo; `max-players` segue em 20 (recomendado 12).
- Ideias sem aprovação: medidor de custo dos ~193 `runInterval` (precisa de reinício), pré-gerar o spawn, checar áreas carregadas sempre, pedir núcleo mais rápido à BedHost.
- **Dragonfly (servidor alternativo): análise feita, recomendação foi NÃO migrar.**

## 4. Emojis e Kitsune

- Painel de emojis compacto (5x4 células de 22), toque do celular usa `button.keyboard_toggle`, sem visual de "apertado". Botão "Painel" escreve `/vulpus:hud`.
- Emojis em pixel art: `tools/emoji_pixel.py`, `emoji_rosto.py` (71 carinhas por peças), `emoji_sprites.py` (dado, chave, alvo, etc.), `emojis_padrao.py`, `emojis_mc.py`. Falhas restantes: mãos/gestos, milho, tigela, espaguete, bola de confete.
- Kitsune escolhe **emoji antes do nome** (Visual Kitsune → Emoji do nome): `kitsune.js`, `identidade.js` (`TAG_EMO`), chat `canal.js`/`formato.js`.

## 5. Jukebox e discos

Jukebox Vulpus de 2 blocos (fila, playlists, favoritos, repetir, aleatório, alcance, modo lobby, receita), 9 discos (andares 1 a 6 da masmorra e discos de evento via `/vulpus:discodar <jogador> <disco>`), grupos do criativo com namespace (`vulpus:itemGroup.name.vulpus_*`). Disco customizado: não usar `minecraft:record.sound_event` com id inventado; o script toca `vulpus.musica_*`.

## 6. Como subir para o servidor (padrão que funciona)

1. Subir só os arquivos mudados pela API do painel (`/files/write`), **conferindo cada um por sha256 relendo do servidor** (arquivo >2 MB: conferir por tamanho).
2. Backup antes: `POST /files/compress` com `development_behavior_packs` e `development_resource_packs`.
3. Packs em uso: `/development_behavior_packs/Vulpus_BP`, `Vulpus_Chat_BP` e `/development_resource_packs/Vulpus_RP` (com maiúsculas; as minúsculas estão mortas).
4. Atualizar a versão em `/worlds/Vulpus/world_behavior_packs.json` e `world_resource_packs.json` (ids: BP `29023842-...`, chat `64b4756c-...`, RP `23661f46-...`). Sem isso nada muda.
5. **Reinício só quando o dono mandar e sem gente jogando.** Gravar arquivo e reiniciar são passos separados. Nunca guardar a chave `ptlc_` do painel; o dono passa uma temporária e deve revogá-la depois.
6. Bump de versão: manifest do BP/RP/chat, `addon/CHANGELOG.md`, `textos.CHANGELOG_MC`, `/infolastupdate` (`textos_novidades.py`). `textos.CHANGELOG_MC` tem **3 campos** (chave, título, texto único com `\n\n`).
7. Remoto `luz` = BotMine, `main` com deploy automático no Railway: `git push luz HEAD:main`. Commits pequenos, com o trailer Co-Authored-By. Os arquivos SSW nunca vão para o git.

## 7. Armadilhas de ferramenta (custaram tempo)

- **Heredoc do bash com acento/emoji corrompe o arquivo** (vira lixo e quebra o Python). Para scripts com texto em português: criar o `.py` com a ferramenta Write (UTF-8) e depois rodar. Para editar texto: Edit.
- `python -m pytest tests -q -k <nome>` é rápido para UI (`emojis_teclado`); a suíte inteira do addon leva ~80 s.
- `world.getDynamicProperty` não pode ser lido na carga do módulo (execução precoce): ler dentro de `system.run`.
- Chat-BP usa API beta; só funciona com "APIs Beta" ligado.
- Comandos customizados: máx. 8 parâmetros; `cheatsRequired: false`.

## 8. Pendências abertas

- Reiniciar e testar: botão sol/lua (duplo toque), silenciar, ver inventário, farms e modo emergência.
- Decidir: item/menu de 1 toque para esconder o placar; `max-players` 12; medidor de scripts; pré-gerar spawn.
- Eras (20 semanas) só começam quando o dono apertar o botão; Backrooms e Hunter dormindo no Arcade; figurinhas Épica/Lendária do site; provedores de IA (OpenAI, Gemini, Groq) "em breve" no painel da Kiza.
- SAAS-57 Ponto RH: falta token/URL UAZAPI, aplicar a migration (não aplicada), workflow n8n, trocar senhas expostas. Tudo local, sem commit.
- Revogar as chaves `ptlc_` usadas nesta conversa.

## 9. Canal do Instagram (bot v1.38.0, 25/11/2026)

- Enquete aprovada pelos membros (9 votos a 0). Código: `cogs/instagram.py`, `database/instagram.py` (migration 55), `textos_instagram.py`, `tests/test_instagram.py`.
- Comandos: `/instagram vincular|desvincular|perfil|postar|configurar`. A Kiza **não confere** se o @ é da pessoa (sem API do Instagram) e **não detecta** conteúdo adulto: protege a regra, a denúncia (3 pessoas diferentes tiram o post, imagem vai para o log de moderação) e a equipe.
- Canal: função "instagram" do `/setup` (ou canal com "instagram" no nome); recomendar tirar `Enviar mensagens` de @everyone. Ajustes em `/ajustes`: `instagram_*`.
- Pendente: o dono criar o canal, configurar no `/setup` e rodar `/instagram configurar`; testar no Discord de verdade (só foi testado com testes automáticos).
- Vagas: `MC_MAX_JOGADORES` agora 12 (se existir a variável no Railway com 10, ela vence). Site mostra `online/maximo` (0/12).
