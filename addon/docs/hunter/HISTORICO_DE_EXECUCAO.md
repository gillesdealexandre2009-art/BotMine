# Histórico
- Rodada 3 da Sala de Computadores A e módulo corredor_tecnico.
- Complexo de 9 setores: `complexo.py` + `montar_complexo.py` (exportação, teste de passagem, âncoras, geo JS). Correções: corrente solta, luz do mezanino sem apoio, fornalha virada para a parede. Saída A movida para o norte.
- Integração inicial: hunter_mapas_instalacao.js, hunter_mapa_ativo.js, hunter.js. Padrão floresta.
- Rodada de integração: 10 computadores sorteáveis (postes.length), saída B funcional via `naZonaDeFuga` com `pts.fugas`, identidade por setor (cor de faixa, piso e parede), novos testes (15 passam, incluindo Node para as zonas de fuga).
- Backup do mundo ClaudeAurudoLegal em AREA DE TRABALHO/Backups_Hunter/ClaudeAurudoLegal_20261116_1254; packs de desenvolvimento reinstalados com MAPA="instalacao"; fonte revertida para "floresta".
Arquivos: addon/tools/construcao/projetos/hunter_instalacao/{modulos,complexo,montar_complexo}.py; vulpus_bp/scripts/sistemas/hunter_{mapa_ativo,mapas_instalacao,instalacao_geo}.js, hunter.js; vulpus_bp/scripts/core/hunter_regras.js; tests/test_addon_hunter_instalacao.py.

## 2026-11-16 (rodada grande)
**Bugs que o dono viu no jogo:**
- *Degrau nas portas*: `relevo_externo` punha o rodapé escuro na camada de fora da parede inteira, inclusive dentro dos vãos. Agora o rodapé respeita `vaos_livres`. Checagem automática no `montar_complexo.py` (3 blocos de avental por porta, 0 bloqueios).
- *O monstro não perseguia no solo*: `must_see: true` numa instalação de paredes deixa o mob cego, e `vel_0 = 0.2` é mais lento que uma presa correndo. Agora `must_see: false` (quem filtra é a marca), velocidades 0,26 a 0,36, `follow_range` 64.
- *Não dava para entrar*: era o guarda-volumes dos minigames ("sem cofre livre") porque o hub/cofres não estavam construídos. O `/vulpus:fix` passou a construir isso antes.
- *Espada enorme em 1ª pessoa*: o osso `root_item` usava o quadro do tridente (pivô em y=24) com os valores de pose de um quadro de empunhadura-na-origem. Trocado para pivô (0,0,0) com as peças recentradas; a escala passou a ser **calculada** pelo comprimento do modelo (`ALVO_1P`), 16,5 a 20 px na tela em vez de 29.

**Diversão:**
- Computadores: progresso do computador (não da pessoa), cooperação com ganho decrescente, queda lenta, painel de cor visível de longe, som de conclusão diferente no último.
- Monstro: `presaEscondida` (agachar longe some do faro), `planoDoCacador` + `pontoDeReposicionamento` (ele volta à caça em vez de se perder).
- Duas saídas funcionando (`naZonaDeFuga` com `pts.fugas`), moldura vermelha fechada / verde-lima aberta.
- `/vulpus:hunter atualizar`.

**Construção:** divisórias nos 4 quadrantes de cada setor (menos o átrio), nichos de cor, identidade por setor, teto calmo (era um chapisco de 3 tons quase iguais).

**Observadores:** reprojeção do jitter para dentro da faixa de distância, janela de chão +8/-14, segunda leva de amostras só quando a primeira falha, raios caros só nos 12 melhores candidatos (o pico por volta tinha subido para 1366 e voltou ao orçamento), mensagem de motivo honesta com contador por causa. Nome sempre visível e sempre sorteado, chave `.lang` criada, "entrou no jogo"/"saiu do jogo" falso (mesma chave de tradução do jogo) e o nome piscando embaralhado — tudo por hash do id, sem gastar sorteio nem deixar tarefa pendurada.

**Ambiente:** os harness JS montavam caminho com `new URL(...).pathname` (vem com `%20`) e quebravam em pasta com espaço. Trocado por `fileURLToPath`: 28 testes voltaram a rodar. Suíte: **981 passam, 0 erros**.
