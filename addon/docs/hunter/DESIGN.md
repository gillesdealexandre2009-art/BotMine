# THE HUNTER: design e arquitetura

Fluxo: **Spawn > Arcade > máquina do Hunter > Lobby do Hunter > partida** (e a volta pelo mesmo caminho).

Este documento junta (1) a pesquisa de design (DOORS, Dead by Daylight, Identity V, Prop Hunt), (2) o que o repositório já tem e (3) as decisões.
O que veio da web está marcado [F]; o que é inferência nossa, [I].

## 1. O que aprendemos

**Lobby do DOORS** [F]: 12 elevadores, cada um com uma sala de 1 a 4 pessoas; entrar no elevador = entrar na fila; o "solo" é uma opção de
primeira classe (1 jogador). Por que funciona [I]: a sala é física e visível (dá para ver quem está dentro), pronto = um ato físico (entrar
na cabine), e ninguém depende de um grupo para jogar.

**Assimétricos** [F]: nos de sucesso o objetivo das presas é concreto (DBD: 5 de 7 geradores e abrir o portão; Identity V: 5 máquinas e
o portão) e o equilíbrio é feito com números pequenos (cooldowns, tempos). O Prop Hunt dá uma janela de preparo para quem se esconde e faz o
caçador pagar por errar. Anti-camping de verdade vem do desenho [I]: tempestade que aperta e objetivos que obrigam a sair do esconderijo.

**Medo justo** [I]: informação parcial e previsível (som, partícula, escurecimento) ANTES do perigo; susto sem aviso e morte instantânea é
injusto. Partidas curtas (5 a 8 min) porque o público inclui crianças.

## 2. Decisões

| Tema | Decisão |
|---|---|
| Onde | Dimensão própria `vulpus:hunter` (as dimensões deste projeto já são registradas por script no `startup`, como a do Arcade e a dos Duelos). |
| Instâncias | **5 salas** com arena própria (vagas fixas, longe umas das outras, como as arenas de duelo): 2 **SOLO** e 3 **CAÇADA** (multi). Com 15 pessoas online mais salas só diluem. |
| Entrada/saída | Pelo **guarda-volumes dos minigames** (`admitir`/`liberar`, o mesmo dos Duelos): inventário guardado e conferido, devolvido na saída e recuperado se o servidor cair. |
| Morte | Ninguém morre de verdade: o golpe do monstro é cancelado e vira "ferido" / "capturado" (o padrão dos Duelos). |
| Construção | Lobby e florestas geradas por script com o **Pincel** (função geradora, testada em memória), montadas UMA vez pelo dono; só o que muda por partida (lanternas, portão) é refeito. |
| Segurança | O Hunter nasce **desligado** (`hunterLigado: false`): o dono monta, confere e liga. A máquina continua "em breve" enquanto estiver desligado. |
| Recompensa | Só cosmético/estatística nesta fase (placar de fugas e capturas). Nada de poder. |

## 3. O jogo

### CAÇADA (multi) — 1 monstro (pessoa) + 2 a 4 presas, 6 a 8 min
* Lobby: cabine "Caçada". Entrou na cabine = pronto. Mínimo 3 pessoas. Contagem de 20 s que reinicia a cada entrada (teto de 45 s); sala cheia = 5 s.
* O monstro é **sorteado com peso** (quem foi monstro há mais tempo tem mais chance; quem marcou "quero ser o monstro" ganha um bônus, nunca garantia).
* Início: presas se espalham; o monstro fica **parado e cego por 15 s** (janela de preparo).
* Presas: achar **4 lanternas** (3 se houver só 2 presas), cada uma em 1 de 8 pontos sorteados; pegar uma leva 3 s parado perto dela.
  Com todas, o **portão** abre (aviso para todos) e escapar = entrar nele.
* Monstro: pegar uma presa 2 vezes. 1º golpe = **ferida** (lenta por alguns segundos, rastro de partículas); 2º = **capturada** (vira espectador).
  Poderes com recarga: **Farejar** (dica de direção da presa mais próxima por 3 s) e **Investida** (arranque curto; se errar, atordoa 1,5 s).
  A velocidade sobe um pouco a cada lanterna pega.
* **Tempestade** aos 6 min: neblina fecha, o portão abre sozinho e o monstro acelera (anti-camping, anti-enrolação).
* Vitória das presas: pelo menos uma escapa. Vitória do monstro: todas capturadas. Tempo esgotado: quem escapou vence, o resto perde.
* Quem sai no meio: presa conta como capturada; se o monstro sai, o **monstro IA** assume e a partida continua.

### SOLO — 1 pessoa contra o monstro do jogo, 5 a 7 min
* 3 lanternas + portão. Dificuldade escolhida na cabine: **Suave** (monstro lento, 2 vidas extras, sem sustos altos), **Normal**, **Difícil**.
* O monstro (entidade com IA própria de perseguição) **patrulha**, **investiga** o último som e **persegue**; perdeu o alvo por 6 s, volta a investigar.
  Fica um pouco mais rápido a cada lanterna. Sempre dá um aviso sonoro antes de entrar em perseguição.

### Captura e resgate (estilo Flee the Facility)
O 2º golpe do monstro NÃO elimina: a presa vai para uma **cápsula** (4 celas de grades no centro da floresta), parada, e as outras podem
**resgatá-la** ficando perto da cápsula por 3 s (volta ferida, imune por alguns segundos). A caçada só acaba quando todas as presas estão
presas ou escaparam. Quem mexe numa lanterna **faz barulho**: o monstro sente a direção. Perto do monstro o **coração bate** (mais rápido
quanto mais perto) e, no SOLO normal/difícil, a visão escurece por instantes.

## 4. Lobby (estilo DOORS)

Salão com 5 cabines: 2 SOLO (azul) e 3 CAÇADA (vermelho). Em cada uma, um texto flutuante mostra o estado:
`CAÇADA I · 2/5 · aguardando` / `contagem 12 s` / `em partida`. O centro tem o placar. A saída volta ao Arcade.

## 5. Mapa: a floresta silenciosa

81x81 jogáveis, chão em manchas suaves, árvores de 4 espécies (mata FECHADA da borda para fora, nada de vazio à vista), **muralha de folhas e teto
de copas** (esconde o céu), neblina densa, arbustos (esconderijos), 8 postes de lanterna (4 ativos), praça central com o portão e 4 cápsulas de
captura. Barreira invisível no limite. Nenhum bicho nasce sozinho na dimensão.

## 6. Arquivos

| Arquivo | Papel |
|---|---|
| `scripts/core/hunter_regras.js` | Regras puras (grade de vagas, sorteio do monstro, contagem, tempestade, velocidade, vitória). Testado em Node. |
| `scripts/sistemas/hunter_mapas.js` | Geradores do lobby e da floresta (Pincel) e os pontos de cada vaga. |
| `scripts/sistemas/hunter.js` | Dimensão, salas, fila/contagem, partida, monstro, comandos, painel do dono. |
| `scripts/textos/hunter.js` | Todos os textos. |
| `entities/hunter_monstro.json` + `entity/...` | O monstro (IA nativa) e a "sombra" que veste a pessoa-monstro. |

## 7. Fora desta fase
Resgate de presas capturadas, itens escolhidos no lobby (lanterna que cega, isca sonora), salas privadas de amigos, mais mapas e recompensas
cosméticas. Entram depois de a primeira versão passar pelo teste no servidor.
