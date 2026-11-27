<!-- fontes: cogs/parcerias.py, cogs/parcerias_portal.py, cogs/paginas.py, site_api/portal.py, site_api/paginas.py, textos_parcerias.py, config.py (AJUSTES parceria_*), SiteMine (parceiros/portal, seja-parceiro, pagina/editar, p) -->
# Parcerias da VULPUS (Normal e Mega) e páginas personalizadas

## O que são
- **Parceria (normal)**: o servidor é registrado como parceiro, ganha a mensagem oficial de apresentação da VULPUS para divulgar e um **post próprio no canal de parcerias** do Discord da VULPUS. Cada comunidade divulga a outra por conta própria. Não há divulgação recorrente da Kiza e o servidor não aparece na lista do site. A Kiza só fica no servidor do parceiro se ele quiser.
- **Mega Parceria**: tudo da normal, mais: a Kiza **divulga os dois servidores** de vez em quando (a VULPUS no servidor do parceiro e o parceiro na VULPUS), página do servidor no site (/parceiros/), convite próprio da VULPUS com **resumo mensal de quantas pessoas entraram pela parceria** e a Kiza precisa estar no servidor. Há no máximo **20 Mega Parcerias** ao mesmo tempo (a equipe pode mudar esse teto). Nos servidores com Mega Parceria ativa a Kiza também conversa quando chamada (menção ou o nome dela no canal escolhido), com a mesma memória das pessoas; não conhece as regras do servidor parceiro.
- Quem aprova é **sempre uma pessoa da equipe**. A Kiza nunca aprova sozinha e não usa IA para administrar parcerias: são mensagens prontas e regras fixas.

## Requisitos (valores padrão; a equipe pode ajustar)
- Parceria normal: pelo menos **50 membros** e **14 dias** de servidor.
- Mega Parceria: pelo menos **150 membros**, **60 dias** de servidor e **equipe ativa**.
- As duas: convite **permanente** do próprio servidor e servidor em **português do Brasil**.
- Não entram: servidor de conteúdo adulto, golpe, discurso de ódio, raid, ou que não seja em português do Brasil.
- Existe uma pontuação (checklist) que ajuda a equipe, mas quem decide é uma pessoa. Atingir o mínimo não garante a parceria.

## Como pedir (o jeito mais fácil: o Portal do parceiro, no site)
1. Entrar em **https://site-production-f47b.up.railway.app/parceiros/portal/** com o Discord. Pedimos só nome, foto e a lista de servidores que a pessoa gerencia. Quem pede precisa ter a permissão **Gerenciar Servidor** no servidor que quer ser parceiro. Não precisa estar no Discord da VULPUS.
2. Escolher o servidor e preencher as **5 etapas**: servidor e tipo de parceria; apresentação (resumo, texto, cor, banner e logo); convidar a Kiza (e escolher o canal onde ela divulga, na Mega); revisão (checklist e prévia do post); enviar.
3. O que a pessoa escreve **fica salvo sozinho**: pode fechar e voltar depois.
4. Depois de enviar, o pedido vai para a equipe. A resposta (aprovado, recusado e o recado da equipe) aparece no portal.
- Também dá para abrir um **ticket de Parceria** no Discord e conversar com a equipe, ou usar o painel **Pedir parceria** do canal de pedidos.
- A página **/seja-parceiro/** do site explica tudo isso, e **/parceiros/** mostra as Mega Parcerias ativas.
- Canais no Discord da VULPUS: o de **parcerias** (os posts), o de **pedir parceria** (botão com o pedido) e o de **requisitos**. Os nomes exatos podem variar.

## Depois de aprovada
- O servidor ganha um **post próprio no canal de parcerias**, com o texto e a imagem que o parceiro escreveu e o convite embaixo (o Discord mostra o cartão do servidor).
- O post é **renovado** (apagado e postado de novo no fim do canal, atualizado) **a cada 30 dias** automaticamente, e o parceiro pode renovar pelo portal **1 vez por semana**.
- No portal o parceiro pode: editar o cartão (a mudança vai para a equipe aprovar; até lá vale o que estava), renovar o post, **pausar**, reativar, sair da parceria e ver números (entradas pelo convite, divulgações).
- Quem responde por uma parceria ativa ganha o cargo **🤝 Parceiro** no Discord da VULPUS, que sai se a parceria acabar.
- A cada 30 dias a Kiza confere se o convite ainda vale, se ela ainda está no servidor (quando precisa) e se o servidor não perdeu muita gente. Se algo falhar, a parceria é pausada e a equipe é avisada.
- A Kiza só divulga no **canal que o parceiro escolheu** e nunca manda mensagem privada fria para ninguém. Se o canal sumir ou ela perder a permissão, ela para e avisa a equipe.

## Páginas personalizadas
- Parceiros (parceria ativa) e **Kitsunes** podem ter uma **página própria** no site, com endereço para compartilhar (**/p/?u=nome**). Montam em **/pagina/editar/**. O jeito mais rápido de achar: o comando **/minhapagina** no Discord (devolve o link) ou o link **Minha página** no site (Minha conta, Meu painel, página Kitsune e rodapé). A equipe também pode ter página pessoal.
- Dá para escolher tema (madeira, pergaminho, noite, floresta, brasa, neve), fonte (Alegreya, Fredoka, Nunito, Silkscreen), cor, imagem de fundo da galeria da VULPUS, título, bio e até 12 blocos: texto, links (até 20, só https), citação, galeria, separador, cartão do servidor (parceiros) e cartão do Minecraft (Kitsunes, só se o perfil for público). **Não aceita HTML nem código.**
- Página de **Kitsune** vai ao ar **na hora**; a de **parceiro** passa pela **aprovação da equipe**. A equipe pode derrubar páginas que quebrem as regras e quem visita pode **denunciar**.
- **Páginas v2 (v1.31.0):** 5 layouts, fundo com imagem/GIF/vídeo, avatar, banner, fonte própria, música, digitação, links sociais, widgets reais (clima, GitHub, Roblox, YouTube, servidor do Discord, status), selos e **medalhas** (cargos configurados pela equipe), modelos da comunidade, **Explorar** (/explorar/), mural de recados, análises (visitas, cliques, origem; sem países), endereços extras, QR code e SEO.
- É um benefício cosmético do programa Kitsune (não dá vantagem no jogo).

## Para a equipe (resumo; detalhes no /infolastupdate)
- Os pedidos chegam no canal privado de parcerias da equipe com botões Aprovar e Recusar. Aprovação comum exige os requisitos de tamanho; só o **dono** do servidor pode forçar uma aprovação abaixo do mínimo (`/parceria forcar`). Comandos: `/parceria` (listar, ver, aprovar, recusar, pausar, reativar, encerrar, histórico, erros, prospectar, convidar, kit) e `/pagina` (ver, pendentes, aprovar, recusar, derrubar, restaurar, denuncias).

## Perguntas comuns
- **A parceria sai automática?** Não, uma pessoa da equipe aprova.
- **Meu servidor é pequeno, posso?** O mínimo é o da tabela acima; abaixo disso só o dono pode abrir exceção.
- **A Kiza vai chamar meus membros no privado?** Não.
- **Posso sair?** Pode a qualquer hora, pelo portal (a Kiza deixa o servidor e o post some).
- **Mudar texto ou imagem depois?** Pelo portal; a equipe aprova a mudança.
- **Servidor em outro idioma?** Não: só português do Brasil.

## Não documentado / falar com a staff
- Exceções aos requisitos, prazos de resposta da equipe, motivo de uma recusa específica e casos de conteúdo duvidoso: abrir ticket de Parceria.
