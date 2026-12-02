<!-- fontes: cogs/*.py (todos os @app_commands), cogs_minecraft/ponte.py, nick_sinc.py, proximidade.py, config.py (AJUSTES, niveis), textos.py (COMANDOS_CAMPOS, DUVIDAS) -->
# Comandos slash da Kiza (Discord VULPUS)

Regras gerais:
- Digite `/` no Discord. Quase todos exigem o cargo Membro (ter aceitado as regras). Sem isso a Kiza recusa.
- Quem pode usar: membro = qualquer membro; Kitsune = só quem tem o selo; Helper < Staff < Admin < Dono. Helper/Staff/Admin dependem dos cargos configurados no /setup.
- Cooldown = tempo mínimo entre dois usos do mesmo comando pela mesma pessoa. Valores marcados "(padrão)" são ajustes da staff (/ajustes) e podem mudar.
- `/ajuda` mostra só os comandos que o nível da pessoa pode usar. Guia fixo no canal de comandos (/vitrine).

## Perfil, nível e ranking (membro)
- `/rank [membro]`: nível, XP total, posição, barra do próximo nível, próximo rank. Cooldown 5 s. Mostra o bônus de XP ativo.
- `/ranking [tipo]`: top 10 do servidor, por XP (padrão) ou por Caudas. Cooldown 10 s.
- `/perfil [membro]`: cartão em imagem (nome, rank, Caudas, nível, XP, sequência do daily, duelos/abates PvP se tiver conta do jogo ligada, dupla de toca). Cooldown 5 s.
- `/info [membro]`: seu tempo de jogo, maior sessão, tempo em call e posição nos placares. Resposta só sua. Ver info de outra pessoa: só Helper ou acima. Cooldown 5 s.
- `/fidelidade [membro]`: caminho até Helper (bumps, boas-vindas, denúncias aprovadas, publicações, call, nível, dias no servidor). Cooldown 5 s. Staff recebe também um detalhe extra privado.

## Caudas e jogos (membro)
- `/daily`: resgate diário de Caudas (+ bônus de pings, + bônus Kitsune se configurado). Uma vez por dia (dia de Brasília). Cooldown 5 s.
- `/saldo [membro]`: saldo de Caudas (resposta só sua). Cooldown 3 s.
- `/pagar membro valor`: manda Caudas a outro membro. Valor de 1 a 5.000 por pagamento (padrão `pagar_max`). Cooldown 10 s. Sem taxa. Não vale para bot nem para si mesmo; o destino precisa ser membro.
- `/missoes`: 3 missões do dia (iguais para todos); pagam Caudas ao completar. Cooldown 5 s.
- `/mines jogar aposta [minas]`: jogo de achar casas seguras (grade 4x4). Minas de 1 a 8 (padrão 3). Aposta entre 10 e 500 (padrão). Cooldown 30 s. Um jogo por vez por pessoa.
- `/quiz`: 1 pergunta de Minecraft, 4 botões, 30 s. Cooldown 20 s.
- `/forca`: forca com palavras de Minecraft, 6 erros, 180 s. Cooldown 30 s.
- `/figurinha abrir`: abre um pacotinho (1 grátis por dia, depois custa Caudas). Cooldown 5 s.
- `/figurinha album [membro]`: álbum de figurinhas. Cooldown 5 s.
- `/figurinha ver carta`: mostra uma figurinha que você tem. Cooldown 5 s.
- `/casamento pedir membro`: pede "dupla de toca" (união de brincadeira, custa Caudas).
- `/casamento aceitar proponente` / `recusar proponente` / `cancelar` (devolve o valor) / `divorciar` / `status [membro]`.
- `/resgatar codigo`: troca um código por Caudas. Exige conta do Minecraft ligada.

## Bump
- `/bump` (o da Kiza): quando dá para o próximo bump, prêmio, último bump e top 5 de quem mais bumpou. Cooldown 10 s. Quem de fato bumpa usa o `/bump` do DISBOARD (outro bot).
- `/bump-avisos`: liga/desliga o cargo que a Kiza marca quando o bump volta. Cooldown 5 s. (Hoje o aviso de bump também é um dos pings.)

## Minecraft
- `/minecraft vincular codigo`: liga a conta do jogo com o código de 6 letras da tela do jogo (vale 15 min). Cooldown 3 s. Também há botão no canal de login.
- `/minecraft conta [membro]`: conta ligada, nível, Caudas e XP.
- `/online`: quem está jogando agora. Cooldown 10 s.
- `/apelido-discord ver` / `ligar` / `desligar`: apelido do Discord igual ao do jogo, no formato `[CLÃ] apelido`. `desligar` devolve o apelido anterior.
- `/proximidade pausar` / `retomar`: para/volta o movimento automático entre salas do chat de voz por proximidade.

## Apoio, Kitsune e convites (membro)
- `/kitsune [meses]`: compra o selo Kitsune por PIX (1, 3, 6 ou 12 meses; R$ 15 por mês, padrão). Sem `meses`, mostra a lista de opções.
- `/doar valor [mensagem] [anonimo] [meta]`: doação por PIX (R$ 5 a R$ 500, padrão); recado de até 150 caracteres para o mural.
- `/apoiar`: painel com virar Kitsune, doar e ver metas.
- `/convidar`: seu link pessoal do programa "Convide um amigo" e suas estatísticas.
- `/convites ranking`: quem mais trouxe amigos.

## Kitsune (só quem tem o selo)
- `/sala nome nome`: nome da sua sala de voz Kitsune (até 40 letras). `/sala limite pessoas`: de 0 (sem limite) a 99.
- `/mural sair` / `voltar`: tira ou recoloca seu nome no Mural dos Kitsunes (você continua Kitsune).

## Comunidade e outros (membro)
- `/aniversario definir dia mes` (só uma vez; errou = tíquete com prova), `/aniversario ver`, `/aniversario lista` (próximos; cooldown 10 s).
- `/pings meus`: seus pings ligados e quanto já renderam.
- `/feedback enviar`: formulário de feedback (nota 1 a 5, opinião, o que melhorar).
- `/memoria ver` (cooldown 10 s): o que a Kiza lembra de você. `/memoria esquecer` (cooldown 15 s): apaga tudo, pede confirmação 2 vezes.
- `/divulgar [arquivo] [link] [capa]`: anexa o vídeo do pedido preparado na Central de Divulgação (mp4, mov, m4v, webm). Antes: botão "Postar vídeo" no painel.
- `/ajuda`: resumo dos comandos do seu nível. `/status` (cooldown 10 s): latência, tempo online, versão.

## Comandos de Helper, Staff, Admin e Dono (compacto)
Helper:
- `/warn`, `/avisos`, `/caso`: aviso, histórico de casos, detalhes de um caso.

Staff (Staff ou acima):
- Moderação: `/remover-aviso`, `/timeout` (atalhos `/mutar` e `/silenciar`), `/remover-timeout`, `/kick`, `/banidos` (lista de banidos Discord e Minecraft), `/limpar` (apaga mensagens recentes).
- Zoeira: `/zoeira anunciar` (Staff) publica um anúncio descontraído no canal da zoeira (não é aviso oficial; marca só o cargo opcional, sem links, no máximo 6 por dia). Qualquer pessoa liga ou desliga o cargo com `/zoeira receber` ou pelo botão do painel (`/zoeira painel`, Admin).
- Minecraft: `/exilar` (temporário), `/suspender` (preventiva, máx. 7 dias), `/reavaliar`, `/minecraft desvincular`, `/minecraft kitsune`, `/proximidade status`.
- Casos: `/corte abrir`, `/corte lista`; `/incidente ver|listar|historico|nota|relacionar|duplicada|abrir|blocos|abusos`.
- Outros: `/seguranca status`, `/seguranca auditoria`, `/seguranca raid-suave`, `/fidelidade-ranking`, `/feedback liberar`, `/votacao criar` e `/votacao encerrar` (votação só para Kitsunes, 2 a 5 opções, 1 a 14 dias, padrão 3), `/meta lista`, `/resumo-semana` (cooldown 30 s).

Admin (Admin ou acima):
- Ban: `/ban` (aceita prova para Kitsune perdido), `/unban`, `/ban-minecraft`, `/kitsune-banido ver|lista|liberar`.
- Configuração: `/setup`, `/configuracao`, `/ajustes ver|definir|resetar`, `/administracao setup|manuais`, `/setup-equipe` (antigo, aponta para /administracao setup), `/vitrine atualizar`, `/pings configurar|painel`, `/feedback configurar`, `/sala configurar`, `/votacao configurar`, `/negociacoes criar-canal`, `/canal-regra adicionar|remover|listar`, `/proximidade configurar`, `/minecraft painel`, `/cargos-organizar`, `/cargo-lista`.
- Economia e dados: `/economia-admin dar|tirar|xp-definir`, `/fidelidade-ajustar`, `/aniversario-admin definir|remover`, `/codigo criar|listar|desativar|usos`.
- Apoio: `/apoio painel|configurar|caixinhas|gasto|gasto-apagar|reenviar|pagamentos|conferir`, `/meta criar|editar|encerrar`.
- Segurança: `/raid ligar|desligar|status`, `/seguranca aplicar-regras|devolver-cargos`, `/honeypot definir|desligar`, `/transparencia publicar|editar|retificar|listar|canal`, `/central-adm` (números, banidos, auditoria, busca de jogador).
- Manutenção: `/backup` (cooldown 60 s), `/kiza-postar` (cooldown 60 s).

Header (líder de Staff ou de Helpers): `/equipe` (quem está na equipe, quem ligou o jogo, uso do modo Staff na semana).

Só o Dono do servidor: `/permissoes conceder|negar|limpar|ver` (permissões por cargo, exceções ao nível padrão).

Só quem aprova divulgações (dono do servidor + lista de aprovadores; admin comum não entra): `/divulgacao painel|pendentes|registrar|verificar|reavaliar|suspender|retomar|entregar|campanha|campanhas|historico|canal-admin|canal-painel|cargo-influencer|aprovadores|regras` e `/divulgacao recompensa criar|lista|ativar`.

## Não documentado / falar com a staff
- Funções do jogo (menus, `/vulpus:...`, `/cantinho`, `/vender`, `/ultravender`) são comandos do addon do Minecraft, não do Discord; veja a documentação do jogo.
- Um comando oculto de dono do bot existe e não é divulgado.
- Quem tem permissão de cada comando de staff pode ser mudado pelo Dono com `/permissoes`; o nível listado aqui é o padrão.
- Dúvida sobre comando que não aparece para você: confirme se aceitou as regras (cargo Membro) e use `/ajuda`; senão, abra um tíquete.
