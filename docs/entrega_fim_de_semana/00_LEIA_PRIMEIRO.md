# Entrega final: VULPUS, Kiza e SiteMine

Fim de semana de 20 a 23/11/2026. Feita pelo Claude do app com o Luiz (que escreve por voz, do celular) para o Claude Code continuar no computador.

## Comece por aqui
1. Leia a seção **"ESTADO FINAL E ORDEM DE TRABALHO"** do `DIAGNOSTICO_CLAUDE_CODE.md` (logo depois da tabela do resumo). Ela diz o que está no código, o que é só plano, a ordem de trabalho e as decisões que ainda são do Luiz.
2. Extraia `codigo/BotMine_mudancas.zip` na raiz do repositório BotMine e `codigo/SiteMine_mudancas.zip` na raiz do SiteMine (sobrescrevendo; só vêm os arquivos que mudaram).
3. No BotMine: `cd addon && npm install`, depois na raiz `python -m pytest -q` (1.235 testes; 1.234 passam; 1 falha intermitente e antiga em `tests/test_guarda_identidade.py`) e `cd addon && npx tsc -p jsconfig.json`.
4. No SiteMine: `node tools/gerar.mjs` e `node tools/gerar.mjs --conferir` (as páginas são geradas a partir de `src/`; a política de segurança de cada página sai de `tools/gerar.mjs`). `tools/navegador.mjs` só acha o Chrome do Windows.
5. Teste no jogo e no servidor o que está marcado como "falta jogar" no diagnóstico.

## O que tem nesta pasta
- `DIAGNOSTICO_CLAUDE_CODE.md`: o documento completo (28 seções e apêndices).
- `codigo/`: os dois zips de código.
- `imagens/`: desenhos e prévias (painel da Kiza, site, tema KNT, machado da Bocchi, armadura do Dragão e os modelos da Kiza em todas as versões).
- `kiza_modelos/`: `.bbmodel` e texturas de cada versão da Kiza (abrem no Blockbench), os zips das variações e os scripts geradores.

## Avisos importantes
- **Nada foi testado dentro do Minecraft, do Blockbench nem do Discord de produção.** O que foi provado: lógica em mundos falsos no Node, testes unitários, checagem de tipos, geradores e renderizações próprias.
- Os modelos 3D da Kiza são exploratórios e **não estão ligados ao jogo**; aguardam a escolha do Luiz (seção 28 do diagnóstico).
- O tema "Cavaleiros KNT" está nos geradores e só a armadura foi escrita no pacote; ligar o resto só depois da aprovação do booster (seção 21).
- Muita coisa é só **plano e desenho** (parcerias v2, painel, limpeza de inativos, antivácuo, chave de IA por servidor, redesenho do site): não existe código para elas ainda.
- Regras do Luiz: não mudar o que não foi pedido; não afirmar que algo foi testado se só foi descrito; versões de modelo valem pela qualidade das formas, não pela quantidade de detalhes.
