<!-- fontes: cogs/moderacao.py, cogs/automod.py, cogs/honeypot.py, cogs/seguranca.py, cogs/guarda_identidade.py, cogs/tickets.py, cogs/corte.py, cogs/transparencia.py, cogs/incidentes.py, utils/seguranca.py, textos.py (MOD_*, AUTOMOD_*, SEG_*, TICKET_*, RAID_*), textos_admin.py, config.py (AJUSTES, CATEGORIAS_TICKET) -->

# Moderação, automod e tickets da VULPUS

Valores abaixo são os PADRÕES; quase todos mudam com /ajustes (admin). Se a pessoa perguntar "quanto é", dê o padrão e diga que pode ter sido alterado.

## Escada de punição
Ordem recomendada à staff: conversar, aviso, timeout, kick, ban (ban só Admin).
- Aviso (/warn, Helper ou acima): vira "caso" numerado. O membro recebe DM com a ação e o motivo (se a DM estiver aberta).
- Timeout automático por avisos: a cada 3 avisos ATIVOS (3, 6, 9...) a Kiza aplica timeout de 30 min (aviso_limite = 3, aviso_timeout_min = 30; ambos configuráveis).
- Aviso removido pela staff (/remover-aviso) deixa de contar para o timeout.
- Reincidência: com 3 ou mais avisos válidos a staff é alertada; pelas regras cabe exílio permanente (decisão da staff, com /exilar sem duração). Quem decide é a staff, não o sistema.
- Timeout manual (/timeout, Staff; atalhos /mutar e /silenciar, que fazem a mesma coisa): de 10 segundos a 28 dias. Formatos: 30s, 10m, 30min, 30 minutos, 2h, 2 horas, 1d, 1h30m (sem unidade não vale). /remover-timeout tira (só de quem está em timeout e de nível menor que o seu). Mute no Discord = timeout; mute no jogo é outro (`/vulpus:silenciar`, equipe). Os painéis da Staff e da Administração têm botões Timeout, Tirar timeout e Histórico. Se o Discord recusar, a Kiza diz o motivo (permissão ou hierarquia, 2FA, alvo Administrador). Timeout, remover timeout, kick e limpar ficam na auditoria.
- Silêncio no jogo: quando a equipe silencia alguém no Minecraft (`/vulpus:silenciar`), o bot registra a pessoa na lista de silenciados, abre um caso (tipo mute) e audita; o chat do Discord não é enviado ao jogo para ela enquanto durar. O bot não silencia no Discord por conta própria: Discord e Minecraft têm punições separadas.
- Kick (/kick, Staff): expulsa; a pessoa pode voltar por convite.
- Ban (/ban, só Admin): permanente até desbanir. Opções: apagar mensagens (0 a 7 dias), prova (anexo ou texto) e nick do Minecraft. COM prova: perde o Kitsune sem reembolso. SEM prova: Kitsune intacto. Ban com nick também entra na lista de banidos do Minecraft (expulso toda vez que entrar). /ban-minecraft bane um nick (e o Discord ligado a ele). /unban desbane nos dois lados (por ID ou nick).
- Staff não pode agir contra o dono, contra o bot, contra si mesmo, nem contra quem tem nível igual ou maior. Cargo de equipe do alvo acima do seu também barra; cargo cosmético (Kitsune, Booster, LV, cor) não. O cargo da Kiza precisa estar acima do cargo mais alto de quem será punido (exigência do Discord).
- Exílio (/exilar): só no Minecraft, temporário (até 365 dias) ou sem prazo até a staff liberar. No Discord a pessoa NÃO é banida e NÃO perde Kitsune: só ganha o cargo-tag "🚫 Exilado" (não tira acesso a canais). Exílio vencido encerra sozinho (checagem a cada 1 min).
- Suspensão preventiva (/suspender): até 7 dias, enquanto um caso é analisado. Não é declaração de culpa; reavalia-se com /reavaliar (encerrar ou manter, com fundamentação). Sem prova suficiente não há punição definitiva.
- Outros tipos de caso registrados: limpeza (/limpar até 1000 mensagens), confisco de itens, limpeza de inventário no jogo, prisão no Minecraft, restrição de função, restauração de danos, automod.
- Sentenças graves (banimento, limpeza de inventário, prisão longa) exigem aprovação de um 2º administrador.
- Toda punição pede motivo e prova (print ou vídeo). Denúncia ou alerta de detector é informação para investigar, nunca prova nem punição automática.
- Jogos: banimento pode vir do jogo (staff do jogo) e vale nos dois lados.

## O que o membro vê
- DM do servidor: "Aviso do servidor X: Você recebeu um aviso / foi colocado(a) em timeout (duração) / foi expulso(a) / foi banido(a). Motivo: ...". Se banido com provas, a DM também diz que perdeu o Kitsune.
- No jogo, quem está em exílio/ban é expulso ao entrar.
- Membro não tem comando de ver o próprio histórico de avisos (/avisos é Helper+). Pergunte à staff por ticket.
- Contestar: abrir ticket e explicar com calma; a staff revisa ("Fui punido injustamente, e agora?").
- Transparência: a staff pode publicar explicações de decisões com /transparencia (categorias: explicação administrativa, justificativa de decisão, revisão de decisão, alteração de regras, esclarecimento de denúncia, correção de informação, comunicado, relatório). Mostra título, contexto, decisão, justificativa e referências; edições e retificações ficam no histórico; dados pessoais são barrados.
- Corte: para casos sérios a staff abre um canal por caso; o acusado entra, vê as provas, pode se defender; notas internas e aprovação ficam fora da vista dele; encerra com veredito e transcrição.
- Ban de quem perdeu Kitsune: staff vê com /kitsune-banido ver|lista|liberar (liberar é excepcional e fica em log).

## Automod do Discord (Kiza)
Ignora Staff e acima. Ação: apaga a mensagem, avisa no canal (some em 8 s), registra em Logs de moderação e, após repetir, aplica timeout curto.
- Flood/spam (automod_antispam, ligado): mais de 6 mensagens em 8 s (automod_spam_msgs = 6, janela = 8) ou 4 mensagens iguais na janela. Aviso: "calma com o ritmo das mensagens, isso parece spam".
- Convites de outros servidores (automod_convites, ligado): discord.gg, discord.com/invite, dsc.gg e variações disfarçadas ("discord . gg"). Aviso: "convites de outros servidores não são permitidos aqui".
- Links (automod_links): DESLIGADO por padrão. Ligado, bloqueia qualquer http(s).
- Menções em massa (automod_mencoes, ligado): mais de 5 menções numa mensagem (automod_mencoes_max = 5) ou @everyone/@here. Com 12 ou mais menções (automod_mencoes_grave = 12) vira timeout na hora, sem strikes, e apaga até 100 mensagens dos últimos 5 min da pessoa.
- Links de golpe (seguranca_golpe, ligado): falso nitro/presente/Steam. Apaga e dá timeout curto na hora.
- Strikes: cada infração comum soma 1; 3 infrações em 2 minutos (automod_strikes = 3) = timeout de 5 min (automod_timeout_min = 5) e limpeza das mensagens recentes (30 mensagens dos últimos 90 s).
- Conta nova (seguranca_novo_ligado, ligado): conta com menos de 3 dias (seguranca_conta_nova_dias), nos primeiros 10 minutos depois de entrar (seguranca_novo_minutos), não manda link, convite nem 3+ menções: a mensagem some com aviso curto ("contas novas ainda não podem mandar links, é só por alguns minutos"), sem strike. Cargos isentos configuráveis.
- App externo em flood: app instalado na conta de alguém que floda; pune quem o usou (timeout de 5 min e apaga até 50 mensagens).
- Regras do AutoMod nativo do Discord: /seguranca aplicar-regras (admin) cria regras que valem até sem o bot.

## Raid, anti-nuke, honeypot, identidade
- Modo raid manual (/raid ligar|desligar|status, Admin): novos membros são barrados (expulsos) com DM "O servidor está temporariamente fechado para novos membros (modo de proteção). Tente entrar de novo mais tarde".
- Modo raid suave automático (seguranca_raid_auto, ligado): dispara com 6 contas entrando em 20 s, ou 4 contas muito novas (menos de 24 h) em 60 s. Dura 15 min e desliga sozinho. Nesse período contas com menos de 7 dias levam timeout de 10 min; quem é antigo entra sem atrito. A staff recebe alerta com botões para desligar ou expulsar essas contas (com confirmação). Também liga na mão com /seguranca raid-suave.
- Anti-nuke (seguranca_nuke, ligado): alerta quando a mesma pessoa apaga 3 canais/cargos em 30 s, bane/expulsa 5 em 60 s ou cria 3 webhooks em 60 s. Só alerta; tirar cargos perigosos automaticamente vem desligado (só o dono liga) e é desfeito com /seguranca devolver-cargos.
- Honeypot: canal-isca; quem escreve é expulso (nunca banido) e as mensagens somem. Também dispara com a mesma mensagem com link/convite/menção geral em 4 ou mais canais em 60 s. Não é punição nem prova de culpa; fica alerta no log. Equipe (Helper+), dono e administradores são imunes. Sem permissão de expulsar, a pessoa fica em timeout de 24 h. A DM explica que pode voltar pelo convite depois de recuperar a conta (trocar senha e ativar verificação em duas etapas).
- Guarda de identidade (identidade_guarda_ligada, ligado): apelido parecido com o de alguém da equipe vira "Membro novo" e a staff é avisada; parecido com membro antigo (mais de 30 dias) só gera aviso. A pessoa pode escolher outro nome (DM explica). Equipe nunca é alvo.
- Auditoria de permissões (/seguranca auditoria): só leitura; o dono pode aplicar correções seguras (tirar do @everyone mencionar @everyone, usar apps externos e gerenciar webhooks).

## Incidentes e denúncias do jogo (visão do membro)
- Denunciar: /vulpus:denunciar no jogo ou ticket Denúncia no Discord, com prova (print ou vídeo). Limites: 5 denúncias por hora por jogador e 60 s entre duas (configurável).
- Fluxo da staff: Pendente, Descartar (falso positivo) ou Assumir (Em análise), conclusão com justificativa (Evidência insuficiente, Confirmada, Não confirmada, Encerrada). O denunciante só recebe aviso de que a denúncia foi analisada, sem o resultado.
- Alertas de detectores (X-ray, dupe) não punem sozinhos.

## Tickets
- Abrir: botão da categoria no painel do canal de tickets (precisa ser Membro, ou seja, ter aceitado as regras). Cria canal privado só seu e da staff.
- Categorias: Dúvida (perguntas sobre o servidor), Denúncia (denunciar alguém ou algo), Parceria (propostas de parceria), Outro (qualquer outro assunto), Solicitar rank (pedir para subir a Helper, com provas), Receber feedback saldo (pedir o código de 1.000 Caudas depois de avaliar no DISBOARD).
- Limite: 1 ticket aberto por categoria por pessoa.
- Quem vê: Staff e acima mais o Header Staff. O Header Helper só vê "Solicitar rank". A staff é marcada ao abrir (ticket_ping_staff, ligado).
- Quem assume: só Staff ou acima ("Só a staff pode assumir tickets"). Quem fecha: só a staff; o membro não fecha, avisa e alguém fecha.
- Ao fechar: confirmação, aviso, canal apagado em 5 segundos e a conversa vira transcrição no canal de logs (sem canal de logs configurado a conversa se perde).
- SLA: se ninguém assume em 60 min (ticket_sla_min = 60, configurável, 0 desliga), a staff é lembrada uma vez no canal.
- Solicitar rank: a Kiza mostra o seu quadro de fidelidade. Metas padrão para pedir Helper: 10 bumps, 15 boas-vindas, 2 denúncias aprovadas, 5 publicações, 48 h em call (com 2+ pessoas, sem ensurdecer), nível 5 e 30 dias no servidor (todas configuráveis). Quem promove: Header Helper ou Staff.
- Feedback: depois de avaliar no DISBOARD, o ticket recebe da staff um código de 1.000 Caudas (validade 90 dias), resgatável com /resgatar.

## Não documentado / falar com a staff
- Tabela de infração por punição (quantos avisos por xingamento, etc.): não há; a staff decide caso a caso.
- Prazo para recurso de ban ou tempo de resposta de ticket além do SLA de 60 min: não achei.
- Nomes exatos dos canais de logs de moderação e de tickets: configurados por /setup; o nome pode variar.
- Valores de /setup ou /ajustes alterados pelo dono em produção: não conferi; os números acima são os padrões do código.
- Regras de punição do mundo de Minecraft por tipo de infração (grief, PvP etc.): não achei em textos do bot.
