# Relatório: sugestões da comunidade + modernização (Fases 4 a 6)

Data: 02/12/2026. Bot 1.43.0, pacote de comportamento (BP) 0.3.169. Branch `melhorias-moderacao-fase4`.

## 1. Resumo

| Parte | Estado |
| --- | --- |
| Fase 4: mute/desmute do jogo no bot (caso, auditoria, log, idempotência, autenticação) | Implementada e testada (testes automáticos). Não testada no jogo nem no Discord real. |
| Chat Discord↔jogo respeitando silêncio, nos dois sentidos | Implementada e testada com Discord simulado |
| Equipe protegida mesmo offline (mute e ban pelo jogo) | Implementada e testada em Node. Limite: nick nunca visto online com cargo |
| Fase 5: falhas de inicialização avisadas | Implementada e testada |
| Fase 5: inconsistência de cache do `seed_apply` | **Não reproduzida** (não achei cache de permissão no código; fica como pendência de observação) |
| Sugestões A/B da comunidade | Implementadas (seção 3) |
| Fase 6: documentação e testes | Feita (changelogs, `/infolastupdate`, manuais, base da Kiza, testes) |

Testes: suíte Python 1576 passam e 2 são ignorados; `npm run check` (tsc, 3 projetos) sem erro.

## 2. Fase 4 e 5 (o que mudou)

- **Mute/desmute do jogo:** o addon enfileira um pedido com chave única e repete a cada 30 s até o bot confirmar (`mute_ok`). O bot reserva a chave (`mc_eventos_vistos`), grava a lista (`mc_mutes`), abre caso, audita e posta no log. Autenticação: `Authorization: Bearer <MC_BRIDGE_TOKEN>` (401 sem ele). Migration 61.
- **Política:** o bot só **registra**. Nenhuma punição é replicada sozinha entre Discord e Minecraft (decisão de política ainda não aprovada pelo dono).
- **Chat:** mensagem do Discord de quem está silenciado no jogo não vai ao jogo (🔇 e aviso curto); mensagem do jogo de nick silenciado não vai ao Discord. A identidade é a conta (id do mute ou vínculo), nunca o apelido. Falha de banco libera a mensagem e fica no log (falha aberta, para o chat não parar).
- **Equipe offline:** cargos são tags, só legíveis online. Agora há um registro persistente de "equipe conhecida" (`vulpus:equipe:conhecida`) mais os donos da config; `decidirAlvo` recusa mute/ban contra eles.
- **Inicialização:** falha ao carregar extensão ou `tree.sync` vira embed no log geral (uma vez por boot) e item "alta" em `/seguranca auditoria`.

## 3. Sugestões da comunidade: auditoria e classificação

Notas de 0 a 10 (viabilidade técnica no Bedrock / segurança e equilíbrio / custo-benefício). A = fazer já; B = fazer adaptado; C = precisa de arte, balanceamento ou decisão do dono; D = inviável ou arriscado demais.

| # | Sugestão | Viab. | Seg./Equil. | Custo-benef. | Classe | Decisão |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Etiqueta de combate de 30 s | 8 | 8 | 9 | **A** | **Feito** (`combate_pvp.js`) |
| 2 | Manual de receitas de poção | 10 | 10 | 8 | **A** | **Feito** (Dúvidas › Poções) |
| 3 | Blaze com 40% de pólvora | 9 | 7 | 8 | **B** | **Feito**: só se um jogador matar, 1 item, ajustável |
| 4 | Interações com pets | 8 | 9 | 7 | **B** | **Feito**: carinho só enfeite, com espera |
| 5 | Opção de desligar efeitos/carinho dos pets | 9 | 10 | 8 | **B** | **Feito** (botão no menu de pets; respeita "Efeitos especiais") |
| 6 | Canal de anúncios descontraídos no Discord | 10 | 9 | 8 | **B** | **Feito**: `/zoeira` |
| 7 | Estandarte/bandeira de clã independente (mastro, poder de pressa) | 5 | 5 | 6 | **C** | Não feito: precisa de arte, regra de posse e balanceamento |
| 8 | Banners exclusivos de clã por nível | 5 | 6 | 6 | **C** | Não feito: depende da arte e do item 7 |
| 9 | Novas armas e amuletos | 6 | 4 | 5 | **C** | Não feito: precisa de arte e de equilíbrio |
| 10 | Skins de totem | 3 | 8 | 3 | **C** | Não feito: o jogo não permite retextura por jogador de item vanilla |
| 11 | Combate estilo Java (varredura/espada) | 4 | 3 | 3 | **C** | Não feito: mexe no combate inteiro, risco alto |
| 12 | Juntar encantamentos de proteção | 3 | 2 | 3 | **D** | Não feito: quebra o equilíbrio de armaduras e o Bedrock não deixa alterar a regra do encantamento |
| 13 | Pet que enxerga em todas as Eras | 2 | 3 | 2 | **D** | Não feito: sem API para dar visão por era |
| 14 | Poção de voo de 5 minutos | 2 | 3 | 2 | **D** | Não feito: não há como dar voo sem modo criativo (sem `mayfly` por script) |
| 15 | Economia com bolsa de valores | 4 | 3 | 3 | **D** | Não feito: risco de exploração e manipulação sem desenho próprio da economia |

Observação: a lista original trazia 16 itens; "armas" e "amuletos" foram tratados juntos (linha 9). Se faltar um item, me diga qual.

## 4. Limites verificados do Bedrock (justificam C e D)

Não há evento cancelável de morte ou de totem; não dá para conceder voo sem criativo; não dá para trocar a textura de um item vanilla por jogador; jogador offline não pode ser punido por script.

## 5. O que NÃO foi verificado

- Nada foi jogado no Minecraft: captura de dano por flecha/projétil, barra de baixo da etiqueta, corações e som do pet, drop do Blaze e mensagens de espera.
- Discord e Railway reais não foram tocados por mim antes do envio: botões novos, `/zoeira painel`, canais e cargos dependem de ação do dono.
- Entrega no Railway e no servidor de jogo: ver o relatório final da conversa.

## 6. Ações do dono

1. `/setup` → canal **Zoeira** (canal só dela), depois `/zoeira painel`.
2. `/administracao setup` para republicar painéis (botões da 1.42).
3. Decidir o cargo `1550349143287922688` (cargo de equipe sem nível).
4. **Girar todas as chaves vazadas** (token do Discord, BedHost, Railway, `MC_BRIDGE_TOKEN`).
5. Jogar e conferir os itens da seção 5.

## 7. Recomendações

- Decidir a política de espelhar punições entre Discord e Minecraft (hoje só registra).
- Para os itens C: definir arte, regra de posse e equilíbrio antes de qualquer código.
- Observar o `seed_apply` por alguns dias; se a inconsistência voltar, anotar o horário e o comando.
