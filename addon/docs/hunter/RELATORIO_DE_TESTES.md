# Testes

| Teste | Resultado | Nível |
|---|---|---|
| Suíte inteira do projeto (`pytest tests`) | **981 passam, 0 erros** | código |
| Hunter (`test_addon_hunter` + `test_addon_hunter_instalacao`) | 19 passam | código |
| Observadores (3 arquivos) | 44 passam | código |
| Armas 3D (`test_armas3d`) | 36 passam | código |
| `tsc` nos 3 jsconfig | sem erros | código |
| Auditoria do Build Skill nos 9 setores | TOTAL 0, sem peça solta, sem conflito de ocupação | código |
| Passagem (simulação de jogador: andar, subir 1, cabeça livre) | recepção alcança os 10 computadores, as 2 saídas e o mezanino | simulação |
| **Degrau nas portas** (queixa do dono) | 0 bloqueios nos 3 blocos de avental de cada porta (checagem automática no `montar_complexo.py`) | simulação |
| Anel do mezanino do átrio | fecha nos 4 lados e liga ao chão | simulação |
| Fotos como jogador (render do Build Skill) | setores distinguíveis, teto calmo, divisórias legíveis | render |
| Arquivos instalados no mundo de teste | mapa, geo com 10 consoles, 9 estruturas, `always_show`, `hashDe` | arquivos |
| **Qualquer coisa dentro do Minecraft** | **não testado** | pendente |

## Correção de ambiente
Os 28 erros antigos em `test_addon_fornalha*` e `test_addon_apostas*` eram bug nosso, não do ambiente: os harness JS montavam o caminho com `new URL(...).pathname`, que vem com `%20`, e quebravam em qualquer pasta com espaço no nome. Trocado por `fileURLToPath`. **28 testes voltaram a rodar.**

## Roteiro humano (ClaudeAurudoLegal ou servidor)
1. Como dono: `/vulpus:hunter atualizar`. Esperar o "Hunter montado".
2. Andar pelo complexo: portas entre setores (sem degrau), as divisórias e seus vãos, as 2 escadas do átrio, o anel do mezanino, os pods da criogenia.
3. Entrar numa sala solo. Conferir: nasce na recepção, o monstro no átrio, e **se ele vem atrás** (era isso que não funcionava).
4. **Agachar longe dele**: a tela deve dizer que você sumiu do faro e ele deve parar de seguir. Levantar/correr: ele acha de novo.
5. Invadir um computador: barra enchendo, a faixa no alto da tela mudando de azul para âmbar e vermelho, e verde ao terminar. Com 2 pessoas, mais rápido.
6. Ao completar o número, **as duas saídas** abrem (moldura verde-lima) e dá para escapar por qualquer uma.
7. Armas kitsune/booster: olhar em 1ª pessoa (deve ocupar mais ou menos o mesmo que um item normal), na mão em 3ª pessoa e agachado.
8. Observadores: ligar no painel da staff se estiver desligado; usar "Testar Observador" para forçar uma aparição e conferir o nome sobre a cabeça.
