# Hunter: mapa da instalação (arquitetura e level design) — Fase A, auditoria

Data: 2026-11-16. Área de trabalho separada: `addon/docs/hunter/mapa/` (documentos) e `addon/tools/construcao/projetos/hunter_instalacao/` (código e saída). Nada do que já existe foi alterado.

## 1. Acessos verificados
| Fonte | Resultado |
|---|---|
| Pasta das 200 referências | Acessível. 20 pastas x 10 PNG (1200x800), mais `00_INDICE_E_GUIA.txt`. **As 200 foram abertas e analisadas uma a uma** (10 agentes, 20 imagens cada; cada um informou quantas abriu: 20 de 20). Resultados em `refs/`. |
| Repositório Build Skill Minecraft | GitHub clonado (HEAD `ed3446b`) e cópia local `Projetos/Buildskillminecraft` (HEAD `1f7b5fa`). As **ferramentas são idênticas** (só muda CRLF); a **documentação local está atrasada** (faltam as lições E-39 a E-45). Usei o clone do GitHub para ler os documentos e a cópia local para importar as ferramentas. Não alterei nada nele. |
| Documentos obrigatórios | Lidos: README, `erros-e-licoes.md` (E-01 a E-45), `limitacoes-e-duvidas.md`, `metodo-de-projeto.md`, `checklist-de-validacao.md`, `correcoes-do-dono.md`. `blocos-bedrock.md` (1.476 linhas) é consultada por ID, não lida inteira. |
| Ferramentas | `Cena`, `Paleta`, `Molde`, `Ocupacao`, `terreno`, `exportar` (`.mcstructure` com entidades de bloco), `auditoria_geral` (E-01 a E-31), `camera` (fotos como jogador), `ruina`. Render real: Creator Tools em `C:\Users\Desktop\.vulpus_tools\mct`. Python com numpy e pillow: ok. |

## 2. Achado importante sobre as 200 imagens
As 10 análises independentes concordam, e eu conferi duas imagens pessoalmente (062 e 013): **todas as pranchas são a mesma sala esquemática em perspectiva** (caixa cinza, 2 a 4 luminárias lineares, 1 a 4 portas/janelas 2x2 no fundo, ~9 adereços soltos). Mudam só a cor de acento, o número de aberturas e a posição dos adereços. **O significado de cada prancha está no título, não no desenho**: "Corredor com pilares" não tem pilares, "Cápsula de congelamento" não tem cápsula, "Escada industrial" não tem degraus.

O que as imagens realmente ensinam (e vira regra de projeto):
1. **Código de cor da luz por função** (a ideia mais repetida nos 10 relatórios).
2. **Kit de adereços** (painel de 3 luzes, gaveteiro, estante de 3 níveis, caixote, tambor/pod, barreira listrada, mesa com monitor, haste com volante).
3. **Ergonomia de perseguição**: faixa central livre, adereços em ilhas, aberturas em pares ou trios.
Todo o resto (arcos, tubulações, escadas, mezaninos, subsolo, decadência) vem dos **títulos** e da biblioteca Build Skill, e está marcado como interpretação. Por isso **as imagens não bastam para dirigir a arquitetura**: ela vai se apoiar em `estilos/industrial-e-brutalista`, `estruturas/instalacoes-industriais-e-laboratorios`, `estilos/pos-apocaliptico-subterraneo-liminal`, `materiais/envelhecimento-e-deterioracao` e `ambientacao/ruinas-e-narrativa` do Build Skill. Se você tiver fotos de verdade (instalação, laboratório, mapas do FTF), me envie: elas valem mais que as pranchas.

## 3. Estado do Hunter atual (auditoria resumida; detalhes em `../FTF_RELATORIO_INICIAL.md`)
| Item | Estado |
|---|---|
| Arena | Floresta 81x81 por vaga (`METADE = 40`), 5 vagas em x = 1000 + 192·vaga, chão em y = 100, dimensão `vulpus:hunter`. Gerada por script (Pincel) em `hunter_mapas.js`, não por `.mcstructure`. |
| Lobby | `.mcstructure` `vulpus:hunter_lobby` gerado por `tools/construcao/projetos/hunter_lobby.py`. **O dono editou à mão no jogo: o mundo é a fonte da verdade (E-41).** Não recolocar sem aviso. |
| Ligação | `hunter.js` (1.340 linhas) monta salas, partida e pontos; `hunter_regras.js` tem as regras puras; textos em `textos/hunter.js`. Nasce desligado (`hunterLigado`). |
| Limites | Servidor com `tick-distance 4` (64 blocos): arena grande precisa de *ticking area* por comando. Um `.mcstructure` carrega no máximo 64x256x64 por peça (o doc diz [A CONFIRMAR] acima disso): mapa grande = vários módulos. |

**O que o mapa novo precisa respeitar:** caber em 81x81 (ou combinar outro tamanho com você), ficar numa vaga fixa, ter pontos de âncora (objetivos, pods, saídas, spawns) exportados para o script e **não depender do lobby**.

## 4. O que NÃO foi feito e o que está validado
| Camada | Situação |
|---|---|
| Validado por código | Nada construído ainda neste relatório (fase de auditoria). |
| Visto em render | Nada ainda. |
| Testado no jogo | Nada. |
| Depende do dono | Valores do FTF (nº de computadores, pods, saídas, tamanhos); decisão de trocar a floresta por instalação; referências reais. |
