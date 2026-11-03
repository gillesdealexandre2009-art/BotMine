# Duelos 2.0, Pontos de Habilidade e placar de kills

## Duelos (`sistemas/duelos.js`, `duelos_elo.js`, `duelos_mapas.js`)

**Por que uma fila só no rankeado.** Servidores grandes separam o ELO por kit. Com 10 a 15 pessoas online isso deixa todo mundo esperando, e foi o que aconteceu: era preciso escolher o mesmo kit do outro para se achar. Agora há uma fila rankeada única. O kit de cada partida é sorteado entre os que nenhum dos dois vetou (cada um veta 1 em Kits) e não repete o último kit da dupla quando há outra opção. O casual continua com a escolha de kit (ou "qualquer").

**ELO.**
- Começa em 1000, com piso de 100.
- K é 48 nas 5 partidas de colocação da temporada, 32 até 20 partidas, 24 depois e 16 a partir de 1800.
- Abandono (sair do jogo ou desistir) é derrota, tira 10 a mais e impede o rankeado por 2 minutos.
- A partir da 3ª rankeada da mesma dupla na mesma hora, o ELO não muda (treino). O pareamento também evita essa dupla quando há alternativa.
- A janela de ELO do pareamento começa em ±150, cresce 75 a cada 10 s e, depois de 60 s, aceita qualquer um.

**Divisões.**
- Filhote (até 999).
- Bronze, Prata, Ouro, Platina e Diamante, cada uma com III, II e I (faixas de 200).
- Nove Caudas (2000 ou mais).
- Durante a colocação o perfil mostra "Colocação n/5".

**Temporada.** O Dono fecha a temporada no painel. O top 3 vai para o histórico e o ranking zera. Cada ELO volta metade do caminho até 1000 na próxima vez que a pessoa joga (virada preguiçosa, sem varrer todo mundo).

**Arenas.**
- 5 mapas com 2 cópias de cada, totalizando 10 vagas na dimensão `vulpus:duelos`, a 128 blocos uma da outra.
- A área de luta tem 43x43, com cobertura espelhada nos dois eixos.
- O muro é baixo e decorado, com barreira invisível até o alto e nas frestas. Assim dá para ver o cenário de fora sem sair.
- Há luz invisível no alto.
- `node tools/duelos_previa.mjs` constrói tudo em memória e confere cada bloco e estado contra a lista oficial. `python tools/duelos_previa.py` desenha as prévias em `docs/previas/duelo_*.png`.

**Fluxo e segurança.**
1. Fila (a pessoa continua jogando no mundo).
2. "Duelo encontrado" e 3 s de espera.
3. Guarda-volumes dos minigames (`admitir`): copia, confere e só depois limpa o inventário.
4. Teleporte para a arena e depois espera a carga (a arena só carrega com alguém perto).
5. Kit (tira a saturação dos minigames, que regeneraria vida rápido demais).
6. 5 s de preparo com o andar travado (`inputPermissions`). Quem entra no servidor sempre é destravado.
7. Luta de até 5 min.
8. Resultado e resumo, depois `liberar` (devolve tudo e limpa a marca de combate).
9. No casual e no desafio, oferta de revanche.

O golpe fatal é cancelado, então ninguém morre de verdade. Espectadores e visitantes entram pelo mesmo guarda-volumes, em modo espectador, e nunca levam dano.

**Discord.** O evento `duelo` vai pela ponte. O bot guarda a foto do ELO (`mc_duelos`, migração 32) e mostra no `/perfil` e no placar de duelos.

## Pontos de Habilidade (`sistemas/habilidades.js`, `habilidades_regras.js`)

| Habilidade | Ganha com | Perde com | Benefício (agachado + ferramenta) |
|---|---|---|---|
| Mineração | minérios (diamante 8, esmeralda 10, detrito 15...) | | VeinMiner: Nv 2 até 6 blocos, depois 12, 20, 32 e 48 |
| Lenhador | troncos | | Tree Capitator: Nv 2 até 24 troncos, depois 48 e 96 |
| Fazendeiro | plantas maduras, melancia, abóbora | | colheita em área 3x3 (Nv 2) e 5x5 (Nv 6), replantando |
| Combate | monstros (Warden 40, Wither 60, Dragão 80...) | morrer para monstro (−3) | +1, +2 ou +3 orbes de XP por monstro |
| PvP | abates no mundo (+5, até 3 por dupla por hora) | morrer em PvP (−5) | só títulos (PvP não ganha vantagem) |

São 10 níveis (60, 180, 400, 700, 1100, 1600, 2300, 3200, 4300 e 5600 pontos). Cada habilidade tem teto de pontos por minuto (Mineração 90, Lenhador 60, Fazendeiro 60, Combate 45, PvP 30), então fazenda automática não dispara o nível.

**Cuidados.**
- Os blocos extras usam o saque do jogo com a ferramenta (Fortuna e Toque de Seda valem) e caem onde a pessoa quebrou.
- O VeinMiner devolve os orbes de XP do minério.
- Cada bloco extra gasta durabilidade (com Inquebrável) e a quebra para se a ferramenta quebrar ou for trocada.
- A quebra respeita a base de clã alheia (`cla_terreno.bloqueio`) e o lobby. Só vale no mundo normal e fora do criativo.
- Bloco posto por jogador não rende nem entra em veio.
- O Tree Capitator só age em árvore natural: precisa de folhas encostadas, nenhum bloco de construção encostado e não pode ser largo e baixo. Casa de tronco nunca cai.
- Os pontos ficam em cache e são gravados em lote a cada 30 s e na saída. A quebra em série roda em pedaços (`system.runJob`, 4 por tick), um trabalho por pessoa.

**O que não deu.** "Livreiro" (negociar livros) não tem evento na API de scripts (não há aviso de troca com aldeão), então ficou de fora.

## Placar de kills (`sistemas/placar_abates.js`)

Conta só PvP no mundo (minigames, duelos e eventos não), com no máximo 3 por dupla por hora. Tem ranking em Atividades, linha no perfil e placar flutuante que a staff posiciona (Staff › Placar de kills). O bot monta o mesmo placar pelos eventos de morte da ponte (`mc_abates`).
