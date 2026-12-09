"""Textos fixos da Kiza.

A Kiza NÃO usa IA: a personalidade dela vive só aqui. Simpática, leve, em português
do Brasil, sem nenhum conteúdo romântico, sexual ou adulto (a comunidade tem menores).
Para mudar a voz do bot, edite este arquivo. Os {campos} são preenchidos pelo código.
"""

import random
import re
import unicodedata
from collections import deque

NOME_BOT = "Kiza"

# ============================================================================ erros e avisos gerais
ERRO_GENERICO = "🦊 Ops, tropecei nos meus próprios pés! Anotei o erro (código `{codigo}`). Tente de novo daqui a pouco."
SEM_PERMISSAO = "🦊 Esse comando é para o cargo **{nivel}** ou acima."
NAO_E_MEMBRO = "🦊 Primeiro leia as regras e clique em **Li e aceito** no canal de verificação para usar isso!"
NAO_CONFIGURADO = "🦊 Ainda não fui configurada por aqui. Um admin precisa rodar `/setup` primeiro."
FUNCAO_DESLIGADA = "🦊 Essa função ainda não foi configurada. Um admin pode fazer isso com `/setup`."
COOLDOWN = "🦊 Calma, raposinha! Tente de novo em **{seg}s**."
SO_SERVIDOR = "🦊 Esse comando só funciona dentro do servidor."
SEM_PERMISSAO_BOT = "🦊 Eu não tenho permissão para fazer isso. Peça a um admin para rodar `/configuracao` e conferir meus cargos e permissões."
CHECK_FALHOU = "🦊 Você não pode usar isso agora."
COMANDO_DESATUALIZADO = "🦊 Esse comando mudou de lugar. Feche e abra o Discord (ou tente de novo em instantes)."
VIEW_NAO_E_SUA = "🦊 Esses botões são de outra pessoa. Use o seu próprio comando!"
VIEW_EXPIROU = "⏳ Esse painel expirou. Rode o comando de novo."

# ============================================================================ entrada
BOAS_VINDAS_TITULO = "🦊 Uma nova raposa chegou!"
# {mencao} {servidor} {canal_regras}
BOAS_VINDAS_DESC = (
    "Oi, {mencao}! Que bom te ver por aqui, seja bem-vindo(a) ao **{servidor}**. 🦊\n\n"
    "**Seus primeiros passos:**\n"
    "1️⃣ Leia as regras em {canal_regras} e clique em **Li e aceito** para liberar o resto da toca.\n"
    "2️⃣ Entre no servidor de Minecraft e **vincule sua conta**: a Kiza te dá o código e você ganha Caudas jogando.\n"
    "3️⃣ Abra o menu no jogo (o item da raposa) e siga as missões dos **Primeiros passos**.\n\n"
    "Qualquer dúvida, é só abrir um ticket. Eu fico de olho por aqui! 🌿"
)
BOAS_VINDAS_CANAL_REGRAS_PADRAO = "o canal de regras"
# Quando a pessoa vincula a conta do jogo pela primeira vez, a galera dá as boas-vindas por reação
VINCULO_FESTA_TITULO = "🎉 Chegou gente nova na toca!"
VINCULO_FESTA_DESC = (  # {mencao} {nome}
    "{mencao} vinculou a conta **{nome}** e já está jogando na VULPUS!\n\n"
    "Reaja com 🦊 para dar as boas-vindas. Quem chega bem recebido, fica. 💛"
)
VINCULO_FESTA_RODAPE = "Dica: no jogo, os primeiros a cumprimentar no chat ganham Caudas."
BOAS_VINDAS_RODAPE = "Você é o membro nº {n}"  # {n}

# ---- DM de boas-vindas (quem entra recebe o passo a passo para jogar). Cargo marcado não funciona em DM: o nome vai em texto puro.
DM_BEM_VINDO_TITULO = "🦊 Bem-vindo(a) à Vulpus!"
DM_BEM_VINDO_DESC = (
    "Oi, {nome}! Eu sou a Kiza e vim te mostrar como jogar com a gente no **Minecraft Bedrock** (celular, console ou Windows). "
    "É rapidinho!"
)
DM_BEM_VINDO_PASSOS = (
    "**1.** Abra o Minecraft e vá em **Jogar → Servidores → Adicionar servidor**\n"
    "**2.** Nome: **Vulpus** · Endereço: `{ip}` · Porta: `{porta}`\n"
    "**3.** Toque em **Salvar** e depois no servidor para entrar\n"
    "**4.** Na primeira vez a tela fica preta com um **código**. Volte aqui no Discord, use **/minecraft vincular** "
    "e digite o código. Pronto, sua conta está ligada!"
)
DM_BEM_VINDO_CHAMAR = (
    "Quer jogar com alguém? Escolha o aviso **@Chamar para jogar** no canal de pings: "
    "quando alguém chamar a galera, você recebe o aviso. Para chamar, é só marcar **@Chamar para jogar** lá."
)
DM_BEM_VINDO_DICAS = (
    "• Se travar no passo 4, veja o canal de **log-in** (botão ❓)\n"
    "• Dúvidas? Pergunte para a equipe no servidor, ninguém morde 🦊\n"
    "• Todo dia o **/daily** dá Caudas, e os pings ligados dão bônus"
)
DM_BEM_VINDO_CAMPOS = (
    ("📱 Como entrar no servidor", DM_BEM_VINDO_PASSOS),
    ("🎮 Chamar a galera", DM_BEM_VINDO_CHAMAR),
    ("💡 Dicas", DM_BEM_VINDO_DICAS),
)
DM_BEM_VINDO_RODAPE = "Se não quiser mais receber esta mensagem, é só ignorar. Eu não envio de novo."
DM_BOTAO_ABRIR = "Abrir no Minecraft"
DM_BOTAO_PINGS = "Ir para os pings"
DM_BOTAO_LOGIN = "Ir para o log-in"
ADEUS_TITULO = "🍂 Uma raposa foi embora"
ADEUS_DESC = "**{nome}** saiu da toca. Que as trilhas sejam boas!"  # {nome}
# O motivo da saída, explicado no canal de adeus (só a categoria: o nome de quem puniu e o motivo escrito ficam no log da equipe). tipo: (título, texto, cor)
ADEUS_MOTIVOS = {
    "saiu": (ADEUS_TITULO, "**{nome}** saiu da toca por conta própria. Que as trilhas sejam boas!", 0xF5C542),
    "expulso": ("👢 Uma raposa foi expulsa", "**{nome}** foi expulso(a) por alguém da equipe. A porta não está trancada: dá para voltar pelo convite, seguindo as regras.", 0xE5734B),
    "banido": ("🔨 Uma raposa foi banida", "**{nome}** foi banido(a) da toca por decisão da equipe.", 0xE5534B),
    "raid": ("🛡️ Proteção contra raid", "**{nome}** foi removido(a) pelo **modo raid** da Kiza, que expulsa quem entra enquanto o servidor está sob ataque. Se foi engano, é só voltar quando o modo for desligado.", 0xF28C28),
    "raid_equipe": ("🛡️ Alerta de raid", "**{nome}** estava entre as contas de um alerta de raid e foi expulso(a) pela equipe. Se foi engano, é só voltar pelo convite.", 0xF28C28),
    "honeypot": ("🍯 Canal-isca", "**{nome}** escreveu no **canal-isca**, que só pega conta invadida ou robô, e a Kiza expulsou na hora, por segurança. Não é punição: quem recuperar a conta pode voltar.", 0xF28C28),
    "kiza": ("🦊 Removido(a) pela Kiza", "**{nome}** foi removido(a) automaticamente pela Kiza. A equipe pode explicar o motivo, e dá para voltar pelo convite.", 0xE5734B),
}
RAID_KICK_DM = (
    "Oi! O servidor **{servidor}** está temporariamente fechado para novos membros "
    "(modo de proteção). Tente entrar de novo mais tarde. 🦊"
)  # {servidor}

VERIFICACAO_TITULO = "🔑 Verificação"
VERIFICACAO_DESC = (
    "Para liberar todos os canais, leia as regras com atenção e clique no botão abaixo.\n\n"
    "Ao clicar em **Li e aceito**, você confirma que leu e vai seguir as regras da comunidade. 🦊"
)
VERIFICACAO_BOTAO = "Li e aceito"
VERIFICACAO_OK = "✅ Pronto! Agora você é **Membro**. Explore a toca e se divirta! 🦊"
VERIFICACAO_JA = "🦊 Você já é membro, pode explorar à vontade!"
VERIFICACAO_SEM_CARGO = "🦊 A verificação ainda não foi configurada. Avise a staff!"
VERIFICACAO_ERRO_PERM = "🦊 Não consegui te dar o cargo. Avise a staff para conferir a posição do meu cargo na lista!"

REGRAS_TITULO = "📜 Regras da toca"
REGRAS_INTRO = "Para todo mundo se divertir em paz, combinamos o seguinte:"

# ============================================================================ Kitsune perdido (banimento com provas)
# A regra, em palavras simples e iguais em todo lugar: banido COM PROVAS por quebrar as regras = perde o Kitsune para sempre,
# sem revogação e sem devolução do valor pago. Banimento sem provas não mexe no Kitsune.
KITSUNE_PERDA_REGRA_TITULO = "💎 9. Kitsune não compra perdão"
KITSUNE_PERDA_REGRA = (
    "Quem for **banido com provas** por quebrar as regras **perde o Kitsune**, **sem direito a revogação** e **sem devolução** do valor pago. "
    "Ser Kitsune (ou doar) não dá imunidade nem muda a punição."
)
KITSUNE_PERDA_AVISO = "⚖️ **Importante:** banimento **com provas** por quebrar as regras = **perda do Kitsune, sem revogação e sem devolução** do valor pago."
KITSUNE_PERDA_AVISO_CURTO = "Banimento com provas = perda do Kitsune, sem devolução."
KITSUNE_PERDA_CAMPO = "⚖️ Regra importante"
KITSUNE_PERDA_CAMPO_TEXTO = (
    "Quem for **banido com provas** por quebrar as regras **perde o Kitsune para sempre**, sem revogação e **sem devolução** do pagamento. "
    "Aperte **Virar Kitsune** só se você concorda com isso."
)
KITSUNE_PERDA_DUVIDA = "Se eu for banido(a), perco o Kitsune que paguei?"
KITSUNE_PERDA_DUVIDA_RESPOSTA = (
    "**Depende do motivo.** Banido(a) **com provas** por quebrar as regras: **sim, perde**, sem revogação e **sem devolução** do valor. "
    "Banimento sem provas não tira o Kitsune."
)
KITSUNE_PERDA_RECUSA = (
    "🦊 Não dá para comprar Kitsune agora: o seu foi **perdido por banimento com provas** (caso **#{caso}**), sem revogação. "
    "Se você acha que houve erro, abra um ticket."
)  # {caso}
KITSUNE_PERDA_DM_BAN = (
    "⚖️ **Kitsune perdido:** o banimento foi **com provas**, então você **perde o Kitsune**, sem revogação e **sem devolução** do valor pago, "
    "como avisado nas regras e na compra."
)
KITSUNE_PERDA_DM_NAO_CONCEDIDO = (
    "🦊 Recebi o seu pagamento, mas **não posso liberar o Kitsune**: ele foi **perdido por banimento com provas** (caso **#{caso}**), "
    "sem revogação. O valor **não é devolvido automaticamente**; se acha que houve erro, abra um ticket."
)  # {caso}
KITSUNE_PERDA_LOG_TITULO = "⚖️ Kitsune perdido"
KITSUNE_PERDA_LOG_CAMPO = "Kitsune"
KITSUNE_PERDA_LOG_VALOR = "Perdido por banimento com provas. **Sem revogação e sem reembolso.**"
KITSUNE_PERDA_LOG_BLOQUEIO = "Pagamento **#{id}** de {mencao} aprovado, mas ele perdeu o Kitsune (caso #{caso}): **não concedi** e **não devolvi** (sem reembolso automático)."  # {id} {mencao} {caso}
KITSUNE_PERDA_MOTIVO_CASO = "{motivo} [Kitsune perdido, sem reembolso]"  # {motivo}
KITSUNE_PERDA_PROVA_ANEXO = "Anexo: {url}"  # {url}
KITSUNE_PERDA_PROVA_TEXTO = "Prova: {texto}"  # {texto}
KITSUNE_PERDA_BAN_OK = "\n⚖️ Banimento **com provas**: o Kitsune de {alvo} foi **perdido**, sem revogação e sem reembolso."  # {alvo}
KITSUNE_PERDA_SEM_PROVA_DICA = "\n💡 Sem prova registrada: o Kitsune **não** foi perdido. Use as opções `prova` ou `prova_texto` do `/ban`."
KITSUNE_PERDA_CMD_VER_NADA = "✅ **{alvo}** não tem Kitsune perdido."  # {alvo}
KITSUNE_PERDA_CMD_VER = "⚖️ **{alvo}** perdeu o Kitsune em {data} (caso **#{caso}**, por {mod}).\n**Prova:** {prova}"  # {alvo} {data} {caso} {mod} {prova}
KITSUNE_PERDA_CMD_VER_LIBERADO = "ℹ️ **{alvo}** teve o Kitsune liberado em {data} por {mod}: {motivo}"  # {alvo} {data} {mod} {motivo}
KITSUNE_PERDA_CMD_LIBERAR_OK = "✅ **{alvo}** foi liberado(a) e pode voltar a ter Kitsune. Ficou registrado no log."  # {alvo}
KITSUNE_PERDA_CMD_LIBERAR_NADA = "Essa pessoa não tem Kitsune perdido para liberar."
KITSUNE_PERDA_CMD_LISTA_VAZIA = "✅ Ninguém está com o Kitsune perdido."
KITSUNE_PERDA_CMD_LISTA_LINHA = "• {mencao} · caso **#{caso}** · {data}"  # {mencao} {caso} {data}
KITSUNE_PERDA_LOG_LIBERADO = "{mod} **liberou** {alvo} da perda de Kitsune (caso #{caso}). Motivo: {motivo}"  # {mod} {alvo} {caso} {motivo}

REGRAS = [
    ("💛 1. Respeito sempre", "Nada de ofensas, preconceito, assédio ou bullying. Aqui todo mundo é bem-vindo."),
    (
        "🚫 2. Nada de conteúdo impróprio",
        "Não é permitido conteúdo adulto, violento, perturbador ou de ódio — nem em texto, imagem, apelido ou avatar.",
    ),
    (
        "🔒 3. Privacidade em primeiro lugar",
        "Nunca compartilhe dados pessoais, seus ou de outras pessoas (endereço, telefone, escola, fotos privadas, senhas). "
        "A staff **nunca** pede sua senha.",
    ),
    ("📢 4. Sem spam nem divulgação", "Nada de flood, propaganda, convites de outros servidores ou links suspeitos."),
    ("🗂️ 5. Cada assunto no seu canal", "Leia a descrição dos canais e use cada um do jeito certo."),
    ("🎮 6. Jogue limpo", "Sem trapaças, golpes, contas falsas ou se passar por outra pessoa."),
    (
        "🛡️ 7. Fale com a staff",
        "Algo te deixou desconfortável? Abra um ticket. Respeite as decisões da staff; se discordar, converse por ticket.",
    ),
    ("📱 8. Regras do Discord", "Siga os Termos de Serviço e as Diretrizes da Comunidade do Discord, incluindo a idade mínima."),
    (KITSUNE_PERDA_REGRA_TITULO, KITSUNE_PERDA_REGRA),
]
REGRAS_RODAPE = "Ao continuar no servidor, você concorda com estas regras."

# ---- Guia do novato (canal que só quem acabou de chegar vê: cargo Novato, por {novato_prazo}). Painel publicado pela vitrine.
NOVATO_TITULO = "🌱 Guia do novato: comece por aqui"
NOVATO_DESC = (  # {novato_prazo}
    "Seja bem-vindo(a) à **VULPUS**! 🦊 Este canal é só seu: ele aparece enquanto você é **Novato** (**{novato_prazo}** depois de entrar) e some sozinho "
    "depois. Siga os passos na ordem, sem pressa. Se travar em qualquer um, leia a última seção."
)
NOVATO_CAMPOS = [
    (
        "✅ Passo 1 · Libere o servidor",
        "Leia as regras em {regras} e clique em **Li e aceito** em {verificacao}. Na hora você vira **Membro** e os canais de conversa, "
        "mídias e Minecraft aparecem. Sem cargo nenhum você só enxerga a entrada.",
    ),
    (
        "🙋 Passo 2 · Se apresente e converse",
        "Conte quem você é em {apresentacoes} e bata papo em {chat}. Em {cargos} você escolhe **cor do nome**, pronomes e se aceita DM de outros membros "
        "(tudo opcional).",
    ),
    (
        "🔔 Passo 3 · Escolha seus avisos",
        "Em {pings} você liga só os avisos que quer (changelog, eventos, chamar para jogar e mais). "
        "**Cada ping ligado soma +{ping_caudas} {moeda} e +{ping_xp} XP** no seu `/daily`.",
    ),
    (
        "⛏️ Passo 4 · Jogue no Minecraft",
        "O servidor é **Bedrock** (celular, console ou Windows). Em **Jogar → Servidores → Adicionar servidor**, use o IP e a porta de {ip}.\n"
        "Na primeira vez a tela fica preta com um **código**: volte aqui e use `/minecraft vincular` (ou o botão em {login}). "
        "Pronto: seu nick e seu nível ficam ligados ao Discord.",
    ),
    (
        "🦊 Passo 5 · Ganhe {moeda} todo dia",
        "Use `/daily` uma vez por dia (a sequência aumenta o prêmio) e veja a **Aventura**, o minigame que também dá {moeda}. "
        "`/missoes` traz 3 missões por dia, `/perfil` mostra seu cartão e `/ranking` o top da toca. Use os comandos em {comandos}.",
    ),
    (
        "📜 Regras de ouro",
        "Respeito sempre, sem spam nem divulgação, nada de conteúdo impróprio, sem trapaça e nunca passe senha ou dados pessoais. "
        "A staff **nunca** pede sua senha. As regras completas estão em {regras}.",
    ),
    (
        "🆘 Travou? Chame a gente",
        "Dúvidas comuns estão em {duvidas}. Para falar em particular com a equipe (denúncia, problema, parceria), veja {tickets}. "
        "E o `/ajuda` mostra tudo o que eu sei fazer. Ninguém morde, pode perguntar. 🦊",
    ),
]
NOVATO_RODAPE = "Este guia some quando o seu cargo de Novato acabar. Tudo continua valendo depois, é só seguir jogando."


# ============================================================================ painel de cargos
CARGOS_TITULO = "🎭 Personalize seu perfil"
CARGOS_DESC = (
    "Escolha abaixo os cargos que combinam com você. Tudo é opcional e você pode trocar quando quiser.\n"
    "Dentro de cada grupo só um cargo fica ativo por vez."
)
CARGOS_RODAPE = "Os cargos de faixa etária são só identificação: não mudam o que você pode ver ou fazer."
CARGOS_NENHUM = "Nenhum / remover"
CARGOS_SO_MEMBROS = "🦊 Primeiro aceite as regras no canal de verificação para personalizar seu perfil!"
CARGOS_INVALIDO = "🦊 Essa opção não existe mais. Peça à staff para atualizar o painel."
CARGOS_ATUALIZADO = "✅ Pronto! Seu cargo agora é **{cargo}**."  # {cargo}
CARGOS_REMOVIDO = "✅ Removi seus cargos desse grupo."
CARGOS_ERRO_PERM = "🦊 Não consigo mexer no cargo **{cargo}**. Avise a staff: ele precisa ficar abaixo do meu cargo."  # {cargo}
CARGOS_NAO_CONFIGURADO = "🦊 Nenhum grupo de cargos foi configurado ainda. Use `/setup` → Painel de cargos."

# ============================================================================ tickets
TICKET_PAINEL_TITULO = "🎫 Precisa de ajuda?"
TICKET_PAINEL_DESC = (
    "Escolha uma categoria abaixo e eu abro um canal privado só para você e para a staff.\n\n"
    "{lista}\n\n"
    "Você pode ter **um** ticket aberto por categoria."
)  # {lista}
TICKET_ABERTO_TITULO = "🎫 Ticket • {categoria}"  # {categoria}
TICKET_ABERTO_DESC = (
    "Oi, {autor}! Conte o que aconteceu com o máximo de detalhes.\n"
    "A staff já foi avisada e vai te atender assim que possível. 🦊"
)  # {autor}
TICKET_JA_TEM = "🦊 Você já tem um ticket de **{categoria}** aberto: {canal}"  # {categoria} {canal}
TICKET_CRIADO = "✅ Ticket criado: {canal}"  # {canal}
TICKET_ERRO_CRIAR = "🦊 Não consegui criar o canal do ticket. Avise a staff (falta permissão de Gerenciar Canais?)."
TICKET_SO_MEMBROS = "🦊 Aceite as regras primeiro para abrir tickets."
TICKET_SEM_PAINEL = "🦊 O atendimento mudou para a ANÚBIS: a Solaris cuida dos tíquetes de toda a rede. Entre no servidor da ANÚBIS e abra o painel de atendimento."
TICKET_SO_STAFF_ASSUMIR = "🦊 Só a staff (cargo Staff ou acima) pode assumir tickets."
TICKET_ASSUMIDO = "🙋 {staff} assumiu este ticket!"  # {staff}
TICKET_JA_ASSUMIDO = "🦊 Este ticket já foi assumido por {staff}."  # {staff}
TICKET_NAO_ENCONTRADO = "🦊 Não encontrei esse ticket (talvez já tenha sido fechado)."
TICKET_SEM_PERM_FECHAR = "🦊 Só a staff pode fechar o ticket. Quando seu assunto acabar, é só avisar aqui que alguém da equipe fecha."
TICKET_CONFIRMAR_FECHAR = "Tem certeza de que quer **fechar** este ticket? O canal será apagado e a conversa salva no canal de logs."
TICKET_SEM_LOGS = (
    "\n\n⚠️ **Não há canal de logs configurado**: a transcrição **não será salva** e a conversa será perdida. "
    "Se quiser guardar, peça a um admin para configurar em `/setup` e feche depois."
)
TICKET_FECHANDO = "🔒 Ticket fechado por {quem}. Este canal será apagado em 5 segundos."  # {quem}
TICKET_TRANSCRICAO_TITULO = "📄 Ticket #{id} fechado"  # {id}
TICKET_SLA = (
    "⏰ {staff} este ticket está esperando atendimento há mais de **{min} min**. Alguém pode assumir?"
)  # {staff} {min}
TICKET_CANCELADO = "Certo, o ticket continua aberto. 🦊"

# ============================================================================ moderação
MOD_SI_MESMO = "🦊 Você não pode fazer isso consigo mesmo."
MOD_BOT = "🦊 Eu não posso ser alvo disso, sou só a guardiã de plantão."
MOD_DONO = "🦊 Não dá para fazer isso com o dono do servidor."
MOD_NIVEL = "🦊 Você só pode agir sobre quem tem nível **menor** que o seu."
MOD_HIERARQUIA = "🦊 O cargo mais alto dessa pessoa é igual ou maior que o seu."
MOD_BOT_HIERARQUIA = "🦊 O cargo mais alto dessa pessoa é igual ou maior que o meu. Suba meu cargo na lista de cargos."
MOD_DM_TITULO = "Aviso do servidor {servidor}"  # {servidor}
MOD_DM_CORPO = "{acao}\n**Motivo:** {motivo}"  # {acao} {motivo}
MOD_DM_ACAO = {
    "warn": "Você recebeu um **aviso**.",
    "timeout": "Você foi colocado(a) em **timeout** ({duracao}).",
    "kick": "Você foi **expulso(a)** do servidor.",
    "ban": "Você foi **banido(a)** do servidor.",
}
MOD_DM_FALHOU = "\n📪 Não consegui enviar DM para a pessoa (DMs fechadas)."
MOD_WARN_OK = "✅ Aviso **#{numero}** registrado para {alvo}. Avisos ativos: **{ativos}**.{extra}"  # {numero} {alvo} {ativos} {extra}
MOD_AUTO_TIMEOUT = "\n⏳ Chegou a {limite} avisos: timeout automático de {duracao}."  # {limite} {duracao}
MOD_AUTO_TIMEOUT_FALHOU = "\n⚠️ Era hora do timeout automático, mas não consegui aplicá-lo (confira meu cargo)."
MOD_TIMEOUT_OK = "✅ {alvo} ficou em timeout por **{duracao}** (caso **#{numero}**)."  # {alvo} {duracao} {numero}
MOD_TIMEOUT_INVALIDO = "🦊 Duração inválida. Exemplos: `30s`, `10m`, `30min`, `2h`, `2 horas`, `1d`, `1h30m` (mínimo 10s, máximo 28 dias)."
MOD_TIMEOUT_ADMIN = "🦊 O Discord não aplica timeout em quem tem a permissão **Administrador** (nem mesmo o dono do servidor consegue). Tire a permissão do cargo dessa pessoa ou use outra medida."
MOD_TIMEOUT_NAO_ESTA = "🦊 Essa pessoa não está em timeout agora."
MOD_ERRO_PERMISSAO = "🦊 O Discord recusou (erro 50013): falta permissão ou o meu cargo está abaixo do cargo mais alto dessa pessoa. Peça a um admin para rodar `/configuracao` e subir o cargo da Kiza."
MOD_ERRO_2FA = "🦊 O Discord recusou (erro 60003): o servidor exige verificação em dois fatores (2FA) para ações de moderação e a conta dona do aplicativo da Kiza não tem 2FA ativado. O dono precisa ativar."
MOD_ERRO_ACESSO = "🦊 O Discord recusou (erro 50001): não tenho acesso a esse recurso. Confira as permissões do cargo da Kiza no canal."
MOD_ERRO_NAO_ENCONTRADO = "🦊 O Discord não encontrou essa pessoa (erro 10007). Ela provavelmente já saiu do servidor."
MOD_ERRO_CORPO = "🦊 O Discord não aceitou o pedido (erro 50035): confira a duração e o motivo."
MOD_ERRO_API = "🦊 O Discord devolveu um erro inesperado (HTTP {status}, código {codigo}). Já anotei nos logs com o contexto; tente de novo em instantes."  # {status} {codigo}
MOD_ERRO_REDE = "🦊 Não consegui falar com o Discord agora (falha de comunicação). Tente de novo em instantes."
MOD_AVISO_CASO_NAO_GRAVADO = "\n⚠️ A ação **foi aplicada**, mas não consegui gravar o caso. Avise um admin (está nos logs do bot)."
MOD_AVISO_AUDITORIA_NAO_GRAVADA = "\n⚠️ A ação **foi aplicada**, mas a auditoria não foi gravada. Avise um admin (está nos logs do bot)."
MOD_MEMBRO_NAO_ACHADO = "🦊 Não achei esse membro no servidor. Use o **ID**, a **menção** ou o nome exato."
MOD_MEMBRO_VARIOS = "🦊 Mais de um membro com esse nome. Use o **ID** do Discord (botão direito no perfil > Copiar ID)."
MOD_UNTIMEOUT_OK = "✅ Removi o timeout de {alvo} (caso **#{numero}**)."  # {alvo} {numero}
MOD_KICK_OK = "✅ {alvo} foi expulso(a) (caso **#{numero}**)."  # {alvo} {numero}
MOD_BAN_OK = "✅ **{alvo}** foi banido(a) (caso **#{numero}**)."  # {alvo} {numero}
MOD_UNBAN_OK = "✅ **{alvo}** foi desbanido(a) (caso **#{numero}**)."  # {alvo} {numero}
MOD_UNBAN_NAO_BANIDO = "🦊 Essa pessoa não está na lista de banidos."
MOD_ID_INVALIDO = "🦊 Isso não parece um ID de usuário válido."
MOD_LIMPAR_OK = "🧹 Apaguei **{n}** mensagem(ns)."  # {n}
MOD_AVISOS_VAZIO = "🦊 {alvo} não tem nenhum registro. Ficha limpinha!"  # {alvo}
MOD_CASO_NAO_ENCONTRADO = "🦊 Não encontrei o caso **#{numero}**."  # {numero}
MOD_AVISO_REMOVIDO = "✅ Aviso do caso **#{numero}** removido (não conta mais para o timeout automático)."  # {numero}
MOD_AVISO_NAO_REMOVIVEL = "🦊 O caso **#{numero}** não é um aviso ativo."  # {numero}
MOD_SEM_PERM_DISCORD = "🦊 Não tenho a permissão do Discord necessária para isso ({perm})."  # {perm}
MOD_ACAO_FALHOU = "🦊 Não consegui executar a ação. Confira meu cargo e minhas permissões."

# ============================================================================ automod
AUTOMOD_AVISO = "{mencao}, {motivo} 🦊"  # {mencao} {motivo}
AUTOMOD_MOTIVOS = {
    "spam": "calma com o ritmo das mensagens, isso parece spam",
    "convite": "convites de outros servidores não são permitidos aqui",
    "link": "links não são permitidos neste servidor",
    "mencoes": "muitas menções de uma vez não são permitidas",
    "golpe": "esse link parece golpe (falso nitro/presente) e foi removido",
}
AUTOMOD_APP_MOTIVO = "Automod: flood com app externo"
AUTOMOD_TIMEOUT_MOTIVO = "Automod: infrações repetidas ({motivo})"  # {motivo}
RAID_LIGADO = "🚨 Modo raid **ligado**. Novos membros serão barrados até você desligar com `/raid desligar`."
RAID_DESLIGADO = "✅ Modo raid **desligado**. A entrada de novos membros voltou ao normal."
RAID_STATUS_LIGADO = "🚨 O modo raid está **ligado**."
RAID_STATUS_DESLIGADO = "✅ O modo raid está **desligado**."

# ============================================================================ segurança
SEG_SETUP_TITULO = "🛡️ Segurança"
SEG_SETUP_SECAO_DESC = "Raid, regras do Discord, anti-nuke e contas novas"
SEG_SETUP_RODAPE = "1) escolha o ajuste  2) mude o valor. Cargos isentos de baixo valem para o limite de contas novas."
SEG_SETUP_SEM_CANAL = "⚠️ Sem canal de **Logs de moderação** (/setup > Canais) os alertas não chegam à staff."
SEG_SETUP_ISENTOS = "Cargos isentos do limite de contas novas…"
SEG_SO_DONO = "🦊 Só o dono do servidor muda esse ajuste."
SEG_BOTAO_REGRAS = "Aplicar regras do Discord"
SEG_BOTAO_STATUS = "Ver status"
SEG_AVISO_CONTA_NOVA = "{mencao}, contas novas ainda não podem mandar links, é só por alguns minutos 🦊"  # {mencao}

SEG_RAID_TITULO = "🚨 Possível raid detectado"
SEG_RAID_MOTIVO = {
    "velocidade": "**{n}** contas entraram em poucos segundos.",
    "contas_novas": "**{n}** contas muito novas entraram em menos de 1 minuto.",
}
SEG_RAID_MANUAL_ATIVO = "O modo raid **manual** já está ligado (ele expulsa); não mudei nada."
SEG_RAID_SUAVE_LIGADO = "Modo raid suave ligado por **{min} min**: contas com menos de **{dias} dias** levam timeout de **{timeout} min**. Quem é antigo entra sem atrito."
SEG_RAID_CONTAS = "Contas"
SEG_RAID_TIMEOUT_APLICADO = "{n} conta(s) nova(s) já receberam timeout."
SEG_RAID_DESLIGADO_TITULO = "✅ Modo raid suave desligado"
SEG_RAID_DESLIGADO_AUTO = "O tempo acabou e voltei ao normal."
SEG_RAID_DESLIGADO_POR = "Desligado por {quem}."  # {quem}
SEG_RAID_BOTAO_DESLIGAR = "Desligar modo raid"
SEG_RAID_BOTAO_EXPULSAR = "Expulsar essas contas"
SEG_RAID_SO_STAFF = "🦊 Só a staff usa esses botões."
SEG_RAID_NAO_ESTAVA = "🦊 O modo raid suave já estava desligado."
SEG_RAID_OFF_OK = "✅ Modo raid suave desligado."
SEG_RAID_ON_OK = "🚨 Modo raid suave ligado por {min} min."  # {min}
SEG_RAID_EXPULSAR_CONFIRMA = "Expulsar **{n}** conta(s) deste alerta? Quem ainda está no servidor e não é da staff sai agora."  # {n}
SEG_RAID_EXPULSAR_BOTAO = "Sim, expulsar"
SEG_RAID_EXPULSAR_NADA = "🦊 Não há contas desse alerta no servidor."
SEG_RAID_EXPULSAR_FEITO = "👢 {n} conta(s) expulsa(s)."  # {n}
SEG_RAID_KICK_MOTIVO = "Kiza: expulsão de contas do raid, por {quem}"  # {quem}
SEG_RAID_TIMEOUT_MOTIVO = "Kiza: modo raid suave (conta nova)"

PUBVID_LEGENDA = "🎬 **{titulo}**\npor {autor} · postado por {quem}\n🔗 {url}"  # {titulo} {autor} {quem} {url}
PUBVID_RECUSADO = "{quem} seu link foi removido: {motivo}"  # {quem} {motivo}
PUBVID_SEM_VULPUS = (
    "aqui só entra vídeo que fale da **VULPUS**. Não achei o nome no título, na descrição, nas hashtags nem na legenda. "
    "Coloque **VULPUS** em um deles (por exemplo `#vulpus`) e mande o link de novo."
)
PUBVID_LONGO = "o vídeo passa de **{minutos} min**. Mande um mais curto (ou um corte)."  # {minutos}
PUBVID_CARGOS = "🏅 Cargo novo: {cargos}"  # {cargos}
PUBVID_RECUSADO_PRIVADO = "Não deu: {motivo}"  # {motivo}
PUBVID_ENVIADO = "✅ Pronto! O vídeo foi compartilhado no canal."
PUBVID_MODAL_TITULO = "Enviar link do vídeo"
PUBVID_MODAL_LABEL = "Link do vídeo (YouTube, TikTok, Instagram...)"
PUBVID_LINK_INVALIDO = "Não achei um link de vídeo aceito (YouTube, TikTok, Instagram, X, Twitch, Kick, Facebook, Reddit, Vimeo...). Copie o endereço completo e tente de novo."
PUBVID_DESLIGADO = "O envio de vídeo por link está desligado no momento."
PUBVID_SO_MEMBRO = "Só membros podem compartilhar vídeos aqui. 🦊"
PUBVID_REPETIDO = "esse vídeo já foi compartilhado aqui."
PUBVID_SEM_LEITURA = "não consegui abrir esse link (vídeo privado, apagado ou site fora do ar). Confira se está público e mande de novo."
PUBVID_SEM_DOWNLOAD = "o vídeo fala da VULPUS, mas não consegui baixá-lo para compartilhar (muito grande ou o site bloqueou). Deixei só o seu link."

SEG_KICK1MES_MOTIVO = "Kiza: anti-alt (conta do Discord com menos de {dias} dias)"  # {dias}
SEG_KICK1MES_DM_TITULO = "🦊 Ainda não deu para entrar"
SEG_KICK1MES_DM = (
    "Oi! Para proteger **{servidor}** de contas alternativas e de spam, quem tem **menos de {dias} dias de conta no Discord** é removido automaticamente ao entrar.\n\n"
    "A sua conta completa {dias} dias em {quando} ({relativo}). **Depois disso é só entrar de novo**, com o mesmo convite.\n"
    "Se a conta é sua mesmo e você precisa entrar antes, peça a alguém da equipe para te liberar."
)  # {servidor} {dias} {quando} {relativo}
SEG_KICK1MES_LOG_TITULO = "👢 Anti-alt: conta nova expulsa"
SEG_KICK1MES_LOG = "{quem} entrou com a conta criada {criada} (limite: {dias} dias).\n{aviso}"  # {quem} {criada} {dias} {aviso}
SEG_KICK1MES_LIGADO = "✅ Anti-alt **ligado**: contas do Discord com menos de **{dias} dias** levam aviso no privado e são expulsas ao entrar. Equipe passa; use `/kick1mes liberar` para abrir uma exceção."  # {dias}
SEG_KICK1MES_DESLIGADO = "⏸️ Anti-alt **desligado**: contas novas entram normalmente. Para voltar: `/kick1mes on`."
SEG_KICK1MES_LIBERADO = "✅ {quem} pode entrar **uma vez** mesmo com a conta nova (a exceção some depois da entrada)."  # {quem}

SEG_NUKE_TITULO = "🚨 ALERTA: ações destrutivas em sequência"
SEG_NUKE_DESC = "{quem} fez **{n}** ações de **{tipo}** em poucos segundos."  # {quem} {n} {tipo}
SEG_NUKE_TIPOS = {"apagar": "apagar canais/cargos", "banir": "banir/expulsar", "webhook": "criar webhooks"}
SEG_NUKE_REMOVIDOS = "Cargos perigosos removidos temporariamente: {cargos}. Devolva com `/seguranca devolver-cargos`."
SEG_NUKE_SEM_HIERARQUIA = "Não consegui tirar os cargos dessa pessoa (confira a hierarquia do meu cargo)."
SEG_NUKE_MOTIVO = "Kiza: anti-nuke ({tipo})"  # {tipo}
SEG_DEVOLVER_OK = "✅ Cargos devolvidos: {cargos}."  # {cargos}
SEG_DEVOLVER_NADA = "🦊 Não guardei cargos removidos dessa pessoa."
SEG_DEVOLVER_ERRO = "🦊 Não consegui devolver os cargos (hierarquia ou permissão)."

SEG_REGRAS_TITULO = "🛡️ Regras do AutoMod do Discord"
SEG_REGRAS_SEM_PERM = "🦊 Preciso da permissão **Gerenciar Servidor** para criar as regras do Discord."
SEG_REGRAS_ERRO = "🦊 O Discord não aceitou o pedido agora. Tente de novo daqui a pouco."
SEG_REGRAS_SEM_CANAL = "⚠️ Sem canal de Logs de moderação: as regras bloqueiam, mas não avisam a staff."
SEG_REGRAS_CRIADA = "✅ Criada: **{nome}**"  # {nome}
SEG_REGRAS_ATUALIZADA = "🔁 Atualizada: **{nome}**"  # {nome}
SEG_REGRAS_OUTRA = "⚠️ **{nome}** não criada: já existe **{outra}** do mesmo tipo (o Discord só permite uma)."  # {nome} {outra}
SEG_REGRAS_FALHOU = "❌ **{nome}**: {motivo}"  # {nome} {motivo}
SEG_REGRAS_NENHUMA = "nenhuma (use `/seguranca aplicar-regras`)"

SEG_AUDITORIA_TITULO = "🔎 Auditoria de permissões"
SEG_AUDITORIA_LIMPA = "Não achei riscos nos pontos que verifico. 🦊"
SEG_AUDITORIA_RESUMO = "Achei **{n}** ponto(s) para olhar. Eu só leio: não mudei nada."  # {n}
SEG_AUDITORIA_BOTAO = "Aplicar correções seguras"
SEG_AUDITORIA_SO_DONO = "🦊 Só o dono do servidor aplica as correções."
SEG_CORRECAO_OK = "✅ Tirei do @everyone: {perms}."  # {perms}
SEG_CORRECAO_NADA = "🦊 Nada a corrigir: o @everyone já não tem essas permissões."
SEG_CORRECAO_SEM_PERM = "🦊 Preciso de **Gerenciar Cargos** para mexer no @everyone."
SEG_CORRECAO_CONFIRMA = "Tirar **Mencionar @everyone**, **Usar aplicativos externos** e **Gerenciar webhooks** do @everyone? Confirma?"
SEG_CORRECAO_LOG = "{quem} aplicou as correções seguras: {resultado}"  # {quem} {resultado}

SEG_STATUS_TITULO = "🛡️ Segurança"
SEG_PERMISSOES_BOT = (
    ("manage_guild", "Gerenciar Servidor"),
    ("moderate_members", "Moderar Membros"),
    ("view_audit_log", "Ver Registro de Auditoria"),
    ("kick_members", "Expulsar Membros"),
    ("manage_roles", "Gerenciar Cargos"),
    ("manage_messages", "Gerenciar Mensagens"),
)

# ============================================================================ canais
CANAL_REGRA_DESCRICOES = {
    "so_anexos": "Só mensagens com anexo, figurinha ou link",
    "so_comandos": "Só comandos (mensagens comuns são apagadas)",
    "auto_thread": "Cria uma thread para cada mensagem (ou recepciona posts de fórum)",
    "reacao_auto": "Reage automaticamente às mensagens",
}
CANAL_REGRA_ADICIONADA = "✅ Regra **{regra}** ativada em {canal}."  # {regra} {canal}
CANAL_REGRA_REMOVIDA = "✅ Regra **{regra}** removida de {canal}."  # {regra} {canal}
CANAL_REGRA_INEXISTENTE = "🦊 Esse canal não tem essa regra."
CANAL_REGRA_VAZIO = "🦊 Nenhuma regra de canal configurada ainda."
CANAL_AVISO_SO_ANEXOS = "{mencao}, este canal é só para anexos, figurinhas ou links!"  # {mencao}
CANAL_AVISO_SO_COMANDOS = "{mencao}, este canal é só para comandos!"  # {mencao}
CANAL_THREAD_DUVIDA = "Dúvida de {nome}"  # {nome}
CANAL_THREAD_SUGESTAO = "Sugestão de {nome}"  # {nome}
FORUM_BOAS_VINDAS = (
    "Obrigada por perguntar! 🦊 Conte com detalhes o que você já tentou. "
    "Quando resolver, avise aqui para ajudar quem tiver a mesma dúvida."
)

# ============================================================================ xp e economia
XP_NIVEL_UP = "🌟 {mencao} subiu para o **nível {nivel}**!"  # {mencao} {nivel}
RANK_TITULO = "🌟 Rank de {nome}"  # {nome}
RANKING_TITULO_XP = "🌟 Ranking de XP"
RANKING_TITULO_MOEDAS = "{emoji} Ranking de {moeda}"  # {emoji} {moeda}
RANKING_VAZIO = "🦊 Ainda não tem ninguém no ranking. Que tal ser o primeiro?"
XP_ADMIN_OK = "✅ XP de {alvo} agora é **{xp}** (nível {nivel})."  # {alvo} {xp} {nivel}

DAILY_OK = (
    "🎁 Você resgatou **{valor}** no daily!\nSequência: **{streak}** dia(s). Saldo: **{saldo}**."
)  # {valor} {streak} {saldo}
DAILY_BONUS_KITSUNE = "\n🦊 Bônus Kitsune incluso!"
DAILY_PINGS = "\n🔔 **Pings ({n}):** +{caudas} e +{xp} XP!"  # {n} {caudas} {xp}
DAILY_DICA_PINGS = (
    "\n💡 Ligue **pings** em {canal} e ganhe **+{caudas}** e **+{xp} XP por ping** no `/daily` "
    "(Discord e Minecraft, e **soma**)!"
)  # {canal} {caudas} {xp}
DAILY_JA = "🦊 Você já resgatou o daily de hoje. Volte amanhã!"
SALDO_TEXTO = "{emoji} {nome} tem **{saldo}**."  # {emoji} {nome} {saldo}
PERFIL_TITULO = "🦊 Perfil de {nome}"  # {nome}
PAGAR_OK = "💸 {de} enviou **{valor}** para {para}!"  # {de} {para} {valor}
PAGAR_SEM_SALDO = "🦊 Você não tem saldo suficiente."
PAGAR_INVALIDO = "🦊 Escolha outra pessoa (que não seja você nem um bot)."
PAGAR_LIMITE = "🦊 O valor máximo por pagamento é **{max}**."  # {max}
PAGAR_DESTINO_NAO_MEMBRO = "🦊 Essa pessoa ainda não é membro do servidor."
ECON_ADMIN_DAR = "✅ Dei **{valor}** para {alvo}. Novo saldo: **{saldo}**."  # {valor} {alvo} {saldo}
ECON_ADMIN_TIRAR = "✅ Tirei **{valor}** de {alvo}. Novo saldo: **{saldo}**."  # {valor} {alvo} {saldo}

# ============================================================================ união de toca (casamento amigável)
UNIAO_PEDIDO_TITULO = "🤝 Pedido de união de toca"
UNIAO_PEDIDO_DESC = (
    "{proponente} quer formar uma **união de toca** com {alvo}! É um título de dupla, só de brincadeira. 🦊\n"
    "Custo pago por quem pediu: **{custo}**. Se o pedido cair, devolvo tudo.\n"
    "O pedido expira em <t:{expira}:R>."
)  # {proponente} {alvo} {custo} {expira}
UNIAO_ACEITAR = "Aceitar"
UNIAO_RECUSAR = "Recusar"
UNIAO_FORMADA = "🎉 {a} e {b} agora são uma **dupla de toca**! Felicidades para a dupla! 🦊"  # {a} {b}
UNIAO_RECUSADA = "🦊 {alvo} recusou o pedido. Suas {moeda} foram devolvidas."  # {alvo} {moeda}
UNIAO_CANCELADA = "✅ Pedido cancelado. Devolvi **{valor}** para você."  # {valor}
UNIAO_EXPIRADA_DM = "⏳ Seu pedido de união de toca em **{servidor}** expirou. Devolvi **{valor}** para você. 🦊"  # {servidor} {valor}
UNIAO_JA_CASADO = "🦊 Você já está em uma dupla de toca. Use `/casamento divorciar` antes de pedir outra."
UNIAO_ALVO_CASADO = "🦊 Essa pessoa já está em uma dupla de toca."
UNIAO_PEDIDO_EXISTE = "🦊 Você já tem um pedido em andamento. Cancele com `/casamento cancelar` antes de fazer outro."
UNIAO_SEM_SALDO = "🦊 Você não tem saldo suficiente ({custo})."  # {custo}
UNIAO_INVALIDO = "🦊 Escolha outra pessoa (que não seja você nem um bot)."
UNIAO_SEM_PEDIDO = "🦊 Não encontrei um pedido entre vocês."
UNIAO_EXPIRADO = "⏳ Esse pedido expirou. O valor foi devolvido para quem pediu."
UNIAO_INDISPONIVEL = "🦊 Alguém do pedido já está em outra dupla de toca. Devolvi o valor para quem pediu."
UNIAO_DIVORCIADO = "✅ A dupla de toca com {parceiro} foi desfeita."  # {parceiro}
UNIAO_SEM_UNIAO = "🦊 Você não está em nenhuma dupla de toca."
UNIAO_STATUS = "🤝 {nome} está em dupla de toca com {parceiro} desde <t:{desde}:D>."  # {nome} {parceiro} {desde}
UNIAO_STATUS_SOLTO = "🦊 {nome} não está em nenhuma dupla de toca."  # {nome}
UNIAO_NAO_E_PARA_VOCE = "🦊 Esse pedido não é para você."

# ============================================================================ mines (só por diversão)
MINES_TITULO = "💎 Mines"
MINES_DESC = (
    "Encontre as casas seguras **sem** cair em uma mina! 💥\n"
    "Aposta: **{aposta}** • Minas: **{minas}**\n"
    "Multiplicador atual: **x{mult}** • Resgate: **{premio}**\n"
    "É só um joguinho com moeda virtual do servidor, sem valor real."
)  # {aposta} {minas} {mult} {premio}
MINES_GANHOU = "🏆 Você resgatou **{premio}** (x{mult})! Saldo: **{saldo}**."  # {premio} {mult} {saldo}
MINES_PERDEU = "💥 Boom! Você perdeu a aposta de **{aposta}**. Saldo: **{saldo}**."  # {aposta} {saldo}
MINES_PERFEITO = "🌟 Jogo perfeito! Você achou todas as casas seguras e resgatou **{premio}**! Saldo: **{saldo}**."  # {premio} {saldo}
MINES_TIMEOUT = "⏳ O tempo acabou: resgatei automaticamente **{premio}** para você. Saldo: **{saldo}**."  # {premio} {saldo}
MINES_REEMBOLSO = "⏳ O tempo acabou sem nenhuma jogada, então devolvi sua aposta de **{aposta}**. Saldo: **{saldo}**."  # {aposta} {saldo}
MINES_SEM_SALDO = "🦊 Você não tem saldo suficiente para essa aposta."
MINES_LIMITES = "🦊 A aposta precisa ficar entre **{min}** e **{max}**."  # {min} {max}
MINES_EM_ANDAMENTO = "🦊 Você já tem um jogo de Mines em andamento."
MINES_NAO_E_SEU = "🦊 Esse jogo é de outra pessoa!"
MINES_RESGATAR = "Resgatar"
MINES_ENCERRADO = "🦊 Esse jogo já terminou."

# ============================================================================ geral
AJUDA_TITULO = "🦊 Ajuda da Kiza"
AJUDA_INTRO = "Oi! Eu sou a **Kiza**, a guardiã do VULPUS. Aqui vai o que eu sei fazer:"
AJUDA_CAMPOS = {
    "membro": (
        "🌟 Perfil e XP",
        "`/perfil` `/rank` `/ranking` — veja seu progresso\n`/daily` `/saldo` `/pagar` — suas {moeda}\n"
        "`/fidelidade` — seu caminho até Helper (bumps, boas-vindas, denúncias e publicações)\n"
        "`/info` — seu tempo de jogo, maior sessão, call e posição nos placares",
    ),
    "diversao": (
        "🎮 Diversão",
        "`/mines jogar` — joguinho por diversão\n`/quiz` `/forca` — jogos de Minecraft que dão Caudas\n"
        "`/missoes` — 3 missões por dia\n"
        "`/casamento pedir` — forme uma dupla de toca\n`/aniversario definir` — ganhe parabéns e presente no seu dia\n`/minecraft vincular` — liga sua conta do jogo à do Discord",
    ),
    "suporte": (
        "🎫 Suporte",
        "Precisa de ajuda? Abra um ticket no canal de tickets.\nQuer virar Helper? Tíquete **🎖️ Solicitar rank**.",
    ),
    "helper": ("🛡️ Helper", "`/warn` `/avisos` `/caso` — avisos e histórico"),
    "staff": (
        "🔨 Staff",
        "`/timeout` `/remover-timeout` `/kick` `/limpar` `/remover-aviso` — moderação\nAtender tickets e ver logs\n"
        "`/fidelidade-ranking` — quem está mais perto de Helper • aprovar denúncias e pedidos de rank nos tíquetes\n"
        "`/resumo-semana` — números da semana",
    ),
    "admin": (
        "👑 Admin",
        "`/setup` `/configuracao` `/ajustes` — configuração\n`/ban` `/unban` `/raid` `/seguranca` `/canal-regra` `/economia-admin` `/backup`\n"
        "`/fidelidade-ajustar` — corrigir ou importar números da fidelidade\n`/cargo-lista` — apelidos de quem tem um cargo\n"
        "`/divulgacao` — Central de Divulgação (só quem aprova os pedidos)",
    ),
}  # {moeda} em "membro"
STATUS_TITULO = "🦊 Status da Kiza"
CARGO_LISTA_VAZIO = "Ninguém tem o cargo **{cargo}** (ou eu ainda não vejo os membros)."
CARGO_LISTA_TOTAL = "**{cargo}**: {n} pessoa(s)"

# ============================================================================ configuração
SETUP_NAO_ADMIN = "🦊 Só admins (ou o dono do servidor) podem usar o `/setup`."
SETUP_HUB_TITULO = "🛠️ Configuração da Kiza"
SETUP_HUB_DESC = (
    "Escolha no menu abaixo o que configurar. Nada é apagado: você pode mudar tudo depois.\n"
    "Quando terminar, vá em **Publicar painéis** para eu postar regras, verificação, cargos e tickets."
)
SETUP_ESCOLHA_PRIMEIRO = "🦊 Escolha primeiro a função no menu de cima."
SETUP_SALVO = "✅ Salvo!"
SETUP_LIMPO = "✅ Configuração removida."
SETUP_AVISO_CANAL = "⚠️ Nesse canal me falta: {faltas}."  # {faltas}
SETUP_AVISO_CARGO = "⚠️ Não consigo gerenciar: {cargos}. Suba o meu cargo acima deles em Configurações → Cargos."  # {cargos}
SETUP_MODULO_OFF = "Módulo desativado (veja COGS_DESATIVADOS)."
SETUP_PUBLICADO = "✅ {o_que} publicado em {canal}."  # {o_que} {canal}
SETUP_PUBLICAR_FALTA = "⚠️ {o_que}: {motivo}"  # {o_que} {motivo}
SETUP_SEM_CANAL = "canal não configurado"
SETUP_SEM_CARGOS = "nenhum cargo configurado nos grupos do painel"
SETUP_ERRO_PUBLICAR = "não consegui enviar a mensagem nesse canal (confira minhas permissões)"
AJUSTE_INVALIDO = "🦊 Esse ajuste não existe."
AJUSTE_FORA_FAIXA = "🦊 O valor de **{chave}** precisa ficar entre **{min}** e **{max}**."  # {chave} {min} {max}
AJUSTE_SALVO = "✅ **{chave}** agora é **{valor}**."  # {chave} {valor}
AJUSTE_REDEFINIDO = "✅ **{chave}** voltou ao padrão (**{valor}**)."  # {chave} {valor}
BACKUP_OK = "✅ Backup criado: `{nome}`."  # {nome}
BACKUP_FALHOU = "🦊 Não consegui criar o backup. Veja os logs do servidor."

# ============================================================================ (acréscimos) canais
CANAL_REGRA_SO_TEXTO = "🦊 Essa regra só funciona em canais de texto (fóruns só aceitam `auto_thread`)."
CANAL_REGRA_FALTA_EMOJI = "🦊 Para `reacao_auto` informe até 5 emojis, separados por espaço."

# ============================================================================ (acréscimos) aviso fixo e visibilidade
AVISO_STATUS_TITULO = "🚧 Em construção"
AVISO_STATUS_DESC = (
    "Essa área ainda está sendo preparada. Assim que estiver pronta, a staff avisa aqui mesmo "
    "com os detalhes (endereço, porta, o que for preciso) para todo mundo testar. 🦊"
)
SETUP_VISIBILIDADE_ESCOLHA_TIER = "🦊 Escolha o nível de visibilidade antes de escolher o canal/categoria."
SETUP_VISIBILIDADE_SALVO = "✅ **{alvo}** → {tier}. Clique em **Aplicar permissões** para valer no Discord."
SETUP_APLICANDO = "🔒 Aplicando permissões…"
SETUP_APLICAR_VAZIO = "🦊 Nenhuma visibilidade configurada ainda. Escolha os canais/categorias antes de aplicar."
SETUP_APLICAR_OK = "✅ {alvo}: aplicado ({tier})."
SETUP_APLICAR_ERRO_CARGO = "⚠️ {alvo}: não consegui mexer em {cargos} (suba o meu cargo acima deles)."
SETUP_APLICAR_ERRO_PERM = "❌ {alvo}: falha de permissão do Discord ao aplicar."
SETUP_APLICAR_SUMICO = "❌ o canal/categoria configurado não existe mais."

# ============================================================================ vitrine (canais fixos)
# Tom da Kiza: fofa, mas com atitude. Provoca de leve, nunca humilha ninguém.
# Campos {regras} {cargos} {chat} {tickets} {duvidas} viram menções de canal; {moeda} vira o nome da moeda.
INFOS_POST = "📖 Sobre o Vulpus"
INFOS_TITULO = "🦊 Bem-vindo(a) à toca do Vulpus!"
INFOS_DESC = (
    "Uma comunidade de **Minecraft Bedrock** feita para quem gosta de criar, explorar e fazer amigos.\n\n"
    "Aqui **não existe pay-to-win**. Ninguém compra vantagem: o que conta é a sua criatividade "
    "(e o quanto você aguenta me ouvir falar 😼)."
)
INFOS_CAMPOS = [
    (
        "🔔 Pings que rendem {moeda}",
        "Em {pings} você escolhe quais avisos quer receber (changelog, eventos, chamar para jogar e mais). "
        "**Cada ping ligado soma +{ping_caudas} e +{ping_xp} XP** no seu `/daily` do Discord **e** da diária do Minecraft, e **acumula**.",
    ),
    (
        "🌲 O que tem por aqui",
        "Chat, mídias, eventos, pergunta do dia, drops de {moeda} e o nosso servidor de Minecraft Bedrock, já no ar (o IP está em {ip}).",
    ),
    (
        "🚫 Sem pay-to-win",
        "Apoiar o servidor dá XP mais rápido, prioridade em anúncios e eventos e coisas decorativas. "
        "Poder dentro do jogo, nunca.",
    ),
    ("🗺️ Por onde começar", "1. Leia as {regras}\n2. Escolha seus cargos em {cargos}\n3. Dê um oi no {chat}. Eu não mordo. Muito."),
    ("🎫 Precisa de ajuda?", "Abra um tíquete em {tickets} ou pergunte em {duvidas}."),
]
INFOS_RODAPE = "Kiza Misuchi • guardiã da toca"

KITSUNE_TITULO = "🦊 Seja um Kitsune"
KITSUNE_DESC = (
    "Os **Kitsunes** são as raposas que ajudam a manter a toca de pé: a hospedagem do servidor é paga todo mês do bolso do dono, "
    "e cada Kitsune acende uma luz a mais. Em troca, você ganha um cantinho só seu, no Discord e no jogo. 😼\n\n"
    "Aperte **Virar Kitsune** aqui embaixo (ou use `/kitsune`), escolha o tempo e pague por **PIX**. "
    "Pagou, eu libero **na hora**.\n\n"
    + KITSUNE_PERDA_AVISO
)
KITSUNE_CAMPOS = [
    (
        "💳 Quanto custa",
        "**{kitsune_preco} por mês**, o tempo que você quiser:\n"
        "• 1 mês: {kitsune_1m}\n• 3 meses: {kitsune_3m}\n• 6 meses: {kitsune_6m}\n• 12 meses: {kitsune_12m}\n"
        "Renovou antes de acabar? O tempo novo **soma** ao que você ainda tem.",
    ),
    (
        "💬 No Discord",
        "• Cargo **Kitsune** e destaque na lista de membros\n"
        "• **{kitsune_xp} de XP** em toda mensagem (o XP é o mesmo do jogo)\n"
        "• **Toca Kitsune**: categoria só sua, com chat e salas de voz próprias\n"
        "• **Enquetes do servidor**: só Kitsunes votam, e o resultado vira sugestão para a staff\n"
        "• **Mural dos Kitsunes**, com quem ajuda a manter a toca\n"
        "• Sua foto do Discord aparece quando você fala no chat do Minecraft",
    ),
    (
        "⛏️ No Minecraft (só visual e comodidade)",
        "Tudo reunido no **Cantinho Kitsune** (botão **Kitsune** no canto do menu, ou `/cantinho`):\n"
        "• **Apelido e cor do nome**, inclusive os animados por nível, e **efeito de abate**\n"
        "• **3 looks salvos** para trocar com um toque\n"
        "• Temas do painel: **Sakura**, **Lunar** e **Espírito**\n"
        "• **Cor da mensagem no chat** e **efeito de chegada e saída**\n"
        "• **Pets**: abrir várias cápsulas de uma vez, esconder sem perder os bônus e um **pet de vitrine** (só enfeite)\n"
        "• **Clã**: tema de cor e estilo da bandeira (atalho no hub; o original continua no menu do clã)\n"
        "• **LOJA DECORATIVA**: 34 blocos de enfeite feitos pela Vulpus (torii, lanternas, bonsai, estátua da kitsune e mais), "
        "comprados com {moeda}. Dá para **sentar** no banco, nas almofadas e nos tatames\n"
        "• Espiar a **próxima Era** em texto",
    ),
    (
        "🔗 Para o selo aparecer no jogo",
        "Ligue sua conta com `/minecraft vincular` (ou o botão em {login}). Se você comprar antes de ligar, o cargo vem agora e o selo chega "
        "quando você ligar.",
    ),
    (
        "⏳ E quando acaba?",
        "No fim do prazo o cargo e o selo saem sozinhos. Tudo o que você ganhou jogando continua com você, e dá para voltar quando quiser.",
    ),
    (
        "💖 Só quer ajudar?",
        "Doe qualquer valor com `/doar` e acompanhe as **metas** em {doacoes}. Doação não dá vantagem nenhuma: é só um obrigada.",
    ),
    (
        "⚖️ E pay-to-win?",
        "**Nunca no jogo.** Kitsune no Minecraft é só visual e comodidade: nada de dano, Caudas, itens ou vantagem em guerra, e nada fica "
        "exclusivo de quem paga além do enfeite. Boost do servidor não dá Kitsune.",
    ),
    (KITSUNE_PERDA_CAMPO, KITSUNE_PERDA_CAMPO_TEXTO),
]
KITSUNE_RODAPE = "Obrigada, de verdade, a cada Kitsune. 🧡"

LORE_TITULO = "📖 A lenda de Kiza Misuchi"
LORE_CAPITULOS = [
    (
        "🌙 I. A raposa de uma cauda só",
        "No começo, Kiza Misuchi era uma kitsune. Dizem que toda kitsune ganha uma cauda nova a cada grande história que vive. "
        "Kiza nasceu com uma só, e odiava isso. As outras raposas tinham nove, brilhantes, "
        "e ela tinha... uma. Branquinha. Meio despenteada.",
    ),
    (
        "🌲 II. A floresta de blocos",
        "Cansada de esperar histórias caírem do céu, Kiza andou até achar uma floresta estranha, "
        "feita de blocos. Lá, as pessoas construíam casas, castelos e coisas que nem tinham nome. "
        "E cada coisa criada contava uma história.",
    ),
    (
        "🏡 III. A toca",
        "Kiza cavou uma toca no meio da floresta e a chamou de **Vulpus**. Não para guardar tesouros, "
        "mas para guardar **gente**. Quem chegasse e criasse algo junto deixava um pouquinho de história por lá.",
    ),
    (
        "🦊 IV. As Caudas",
        "Cada história contada na toca vira uma **Cauda**. É por isso que você ganha Caudas conversando, "
        "jogando e aparecendo. Kiza diz que não liga, mas conta todas, uma por uma, toda noite.",
    ),
    (
        "💎 V. As pérolas",
        "Os momentos mais bonitos da toca viram **pérolas** e ficam guardados para sempre. "
        "Se a Kiza um dia chegar às nove caudas, vai ser por causa de quem está lendo isto. "
        "Ela nunca vai admitir em voz alta, claro.",
    ),
    (
        "🧑 VI. A forma humana",
        "Para socializar melhor com a galera da toca, Kiza ganhou uma forma humana: cabelo preto, uniforme escolar e um sorriso "
        "de quem sabe provocar. Foi uma mudança de corpo e uma atualização da mente, mas ela continua sendo a mesma Kiza, "
        "com todas as lembranças. E sabe muito bem que agora parece mais humana. Diz que já se acostumou.",
    ),
    (
        "🌸 VII. A hóspede das pétalas",
        "Numa noite de vento, uma folha rosa entrou na toca e não quis mais sair. Era **Hanami**, uma kodama pequenininha que "
        "vivia numa cerejeira velha, até a árvore ficar quieta demais para ela. Hanami não fala: **tilinta**, como um sininho de vento. "
        "Kiza fingiu que nem ligava, mas arrumou um cantinho perto do bonsai e emprestou a própria pelúcia para ela dormir. "
        "Desde então, onde Hanami cochila, nascem pétalas, e quem constrói por perto jura que a obra ganha um pouco mais de alma. "
        "Dizem que ela só acorda de vez quando a toca estiver cheia de gente. Kiza garante que não perdeu o sono por causa disso. 🌙",
    ),
]
LORE_RODAPE = "Capítulo novo: 18/11/2026. Eles aparecem conforme a toca cresce."

COMANDOS_TITULO = "🤖 O que a Kiza sabe fazer"
COMANDOS_DESC = "Todos os comandos começam com `/`. Use aqui mesmo, que é o lugar deles. 😼"
COMANDOS_CAMPOS = [
    ("🌟 Progresso", "`/perfil` `/rank` `/ranking`: seu nível e o dos outros"),
    (
        "🦊 {moeda}",
        "`/daily`: resgate diário (a sequência aumenta o valor e **cada ping ligado soma +{ping_caudas} e +{ping_xp} XP**)\n"
        "`/saldo` `/pagar`: sua carteira",
    ),
    ("🪪 Perfil", "`/perfil`: o seu cartão com Caudas, nível, tempo de jogo, Instagram, frase e mortes\n`/perfilconfig`: escolha a sua frase e o que aparece no cartão"),
    ("📸 Instagram", "`/instagram conectar`: conecta o seu Instagram (Business/Creator) e a Kiza reposta os seus posts novos sozinha\n`/instagram vincular @usuario`: pede para ligar o seu perfil (a equipe aprova)\n`/instagram postar`: manda uma imagem para o canal do Instagram (sem conteúdo adulto, violento ou ofensivo)\n`/instagram perfil`: perfil e posts de alguém"),
    ("🔔 Pings", "Escolha seus avisos em {pings}. Cada um rende bônus no daily do Discord e do Minecraft, e acumula.\n`/pings meus`: o que você tem ligado"),
    (
        "🎂 Aniversário",
        "`/aniversario definir`: eu te dou parabéns (e um presente) no seu dia. Só dá para marcar uma vez!\n"
        "`/aniversario lista`: próximos aniversários",
    ),
    (
        "🎮 Diversão",
        "`/mines jogar`: ache as casas seguras sem explodir\n`/quiz` e `/forca`: acerte e ganhe Caudas (tem limite por dia)\n"
        "`/missoes`: 3 missões por dia, com bônus se fizer todas\n"
        "`/casamento pedir`: forme uma dupla de toca",
    ),
    (
        "🚀 Bump",
        "`/bump` (o do DISBOARD): divulga a toca e te dá {moeda}\n`/bump` (o da Kiza): quando dá para o próximo e o ranking\n"
        "`/bump-avisos`: liga ou desliga a menção quando o bump voltar",
    ),
    (
        "🏅 Fidelidade",
        "`/fidelidade`: seus bumps, boas-vindas, denúncias aprovadas e publicações, e o que falta para virar Helper\n"
        "Bateu tudo? Abra um tíquete em **🎖️ Solicitar rank** em {tickets}",
    ),
    (
        "⛏️ Servidor de Minecraft",
        "`/minecraft vincular`: liga sua conta do jogo com o código da tela (também pelo botão em {login})\n"
        "`/minecraft conta`: mostra a conta ligada, seu nível e suas {moeda}\n"
        "`/online`: quem está jogando agora\n"
        "`/apelido-discord`: seu apelido no Discord igual ao do jogo, com o clã ([CLÃ] apelido); `desligar` devolve o seu\n"
        "IP e porta em {ip}",
    ),
    (
        "💖 Apoio",
        "`/kitsune`: compre o selo Kitsune por PIX ({kitsune_preco} por mês)\n"
        "`/doar`: ajude a pagar a hospedagem com o valor que quiser\n"
        "`/convidar`: seu link para trazer amigos e ganhar {moeda}\n"
        "`/apoiar`: as metas do mês e os botões de apoio",
    ),
    (
        "💬 Feedback e códigos",
        "`/feedback enviar`: conte o que achou do servidor (e peça {moeda} num tíquete depois de avaliar no DISBOARD)\n"
        "`/resgatar`: troque um código por {moeda} (precisa da conta do Minecraft ligada)\n"
        "Staff: `/feedback configurar` e `/codigo` (criar, listar, desativar, usos)",
    ),
    ("ℹ️ Outros", "`/ajuda`: este resumo, onde você estiver\n`/status`: vê se eu estou acordada"),
]
COMANDOS_RODAPE = "Me marque no chat se quiser conversar. Prometo responder. Talvez."

DUVIDAS_POST = "❓ Perguntas frequentes"
DUVIDAS_TITULO = "❓ Perguntas frequentes"
DUVIDAS_DESC = "Antes de abrir um post novo, dá uma olhadinha aqui. Eu já respondi isso umas mil vezes. 🙄💛"
DUVIDAS_CAMPOS = [
    (
        "Como entro no servidor de Minecraft?",
        "O IP e a porta estão em {ip}. Na primeira vez a tela do jogo fica preta com um **código**: use `/minecraft vincular` "
        "(ou o botão em {login}). Isso liga sua conta e junta suas {moeda} e seu XP dos dois lugares.",
    ),
    ("É Java ou Bedrock?", "**Bedrock** (celular, console e Windows)."),
    (
        "Como ganho {moeda}?",
        "`/daily` todo dia (e a diária do Minecraft), respondendo a pergunta do dia, pegando drops no chat e no seu aniversário. "
        "**Ligar pings** em {pings} soma **+{ping_caudas}** e **+{ping_xp} XP por ping** em cada daily.",
    ),
    (
        "O que são os pings?",
        "São avisos que você escolhe receber em {pings}: avisos, changelogs, eventos, chamar para jogar, enquetes, sorteios, lore e bump. "
        "Cada ping ligado vale **+{ping_caudas}** e **+{ping_xp} XP** no `/daily` do Discord e na diária do Minecraft, e **acumula**.",
    ),
    ("Para que servem as {moeda}?", "Jogos, união de toca e, no futuro, coisas decorativas. Nada de vantagem no jogo."),
    (
        "Como subo de nível?",
        "Conversando aqui e jogando no servidor! Cada mensagem rende XP, com um intervalo entre elas, e o tempo jogando também. "
        "Flood não adianta, espertinho.",
    ),
    (
        "Como funciona o ranking?",
        "Seu nível define seu **rank**:\n🌱 Filhote (0) → 🦊 Raposinha (5) → 🍂 Raposa Andarilha (10) → "
        "🌙 Raposa Lunar (15) → ✨ Raposa de Nove Caudas (20)\nVeja o seu com `/rank` e o top 10 com `/ranking`.",
    ),
    (
        "O que ganho subindo de nível?",
        "A cada nível: **nível × 25 {moeda}** (nível 10 = 250). Alguns níveis liberam cores:\n"
        "🍑 Pêssego (3) · 🍉 Melancia (5) · 💜 Lavanda (8) · 🔮 Nebulosa (10) · 🍃 Menta (12) · 🌙 Moon (15) · 🍒 Cereja (18) · ☀️ Sun (20) · ❤️‍🔥 Rubi (25) · 🌌 Aurora (30) · 🔶 Âmbar (35) · 🌠 Galáxia (40) · 🦊 Nove Caudas (50). As outras cores são livres desde o começo.",
    ),
    (
        "Tem como ganhar XP mais rápido?",
        "Sim! Quem dá **/bump** ganha **1,5x XP por 2h**, e Kitsunes ganham **2x XP** sempre. "
        "Os bônus não somam: vale o maior.",
    ),
    (
        "Como ganho o cargo Sugestor?",
        "Mandando uma **sugestão útil** que o dono aprove ou use no servidor ou no jogo. Aí o cargo {sugestor} é seu. 🌟",
    ),
    ("Como mudo a cor do meu nome?", "No canal de cargos, no menu **Cores**."),
    ("Fui punido injustamente, e agora?", "Abra um tíquete e explique com calma. A staff revisa."),
    (
        "Como viro Kitsune?",
        "Comprando por PIX com `/kitsune` (ou pelo botão do canal **seja-um-kitsune**): {kitsune_preco} por mês, pelo tempo que você quiser. "
        "O selo é liberado **dentro do jogo** e o cargo no Discord vem sozinho depois que você liga sua conta com `/minecraft vincular`. "
        "Boost não dá Kitsune. Também dá para ganhar o selo por brinde ou por tempo limitado, a critério do dono.",
    ),
    (
        "Como ajudo o servidor?",
        "Doando qualquer valor por PIX com `/doar` (a partir de {doacao_min}) ou comprando Kitsune. No canal de doações tem as **metas** do mês e o mural de quem ajudou. "
        "Doação não dá vantagem no jogo: é só para a toca continuar de pé. 💖",
    ),
    ("Marquei meu aniversário errado!", "Abra um tíquete com uma prova da data (um documento com o resto tampado serve). Um admin corrige."),
    ("O que é o bump?", "É o `/bump` do DISBOARD: ele sobe a toca na lista pública de servidores. Dá para fazer a cada 2h, e quem faz ganha {moeda}."),
    (
        "Como viro Helper?",
        "Mostrando que você cuida da toca: bumps, boas-vindas a quem chega, denúncias aprovadas e publicações. "
        "Veja o seu progresso com `/fidelidade` e, quando bater tudo, abra um tíquete em **🎖️ Solicitar rank**.",
    ),
    (KITSUNE_PERDA_DUVIDA, KITSUNE_PERDA_DUVIDA_RESPOSTA),
]

# (versão, título, novidades). O mais novo primeiro. Cada versão vira uma mensagem própria no changelog.
KIZA_BIO_SITE = "Site: {site}"  # linha que a Kiza acrescenta na bio (Sobre mim) dela, se o link ainda não estiver lá


CHANGELOG = [
    (
        "1.49.8",
        "Kiza: menos espera quando o cérebro demora",
        [
            "⏱️ Quando a resposta principal da Kiza demora, ela agora troca para o cérebro de reserva em **25 segundos** (antes esperava até 90 s no pior caso) e não repete a tentativa no papo curto",
            "⚡ Os cérebros de reserva (Google e Groq) desistem em **10 segundos** quando estão fora do ar, em vez de segurar a resposta por 30",
            "🦊 A Kiza usa **emojis da VULPUS também em servidores parceiros** e, quando você pede um emoji ou figurinha, manda na hora (sem esperar o intervalo)",
            "🐛 Corrigido: a Kiza às vezes mandava um número solto (`<1579...>`) no lugar do emoji e uma `/` no meio das mensagens; também corrigido o painel de Booster que falhava ao publicar",
            "🔎 Respostas lentas passam a ficar registradas no log (`Cérebro lento`) com o tempo de cada etapa, para a equipe achar o que está atrasando",
        ],
    ),
    (
        "1.49.7",
        "A Kiza conversa mais como gente: sem emoji, com carinhas, emojis e figurinhas na hora certa",
        [
            "🦊 A Kiza aprendeu o **ritmo de conversa de amigo de chat**: vários balões curtinhos em vez de um parágrafo, reação antes da explicação (`Oxi`, `Vixi`, `Paia`), risada curta (`k`, `ksks`), abreviações do dia a dia, zoeira carinhosa e resposta no mesmo tamanho e energia de quem fala com ela",
            "🙂 Menos emoji, mais **carinhas de teclado** como adolescente usa: `:3`, `^^`, `:p`, `:v`, `;)`, `:/`, `._.`, `-_-`, `T_T`, `:D`, `xD`... só quando combina e sem repetir",
            "✨ Ela também passa a usar os **emojis e as figurinhas do servidor** conforme o clima (rir, dó, susto, zoeira, comemorar), mas **raramente**: no máximo um por resposta, nunca em assunto sério e com intervalo por canal. A equipe desliga em `/ajustes` (`enfeites_kiza`)",
            "🎓 As cenas de treino da aula (`/memoria aula`) ganharam situações no mesmo jeito. O que o professor ensina continua valendo em todo lugar",
        ],
    ),
    (
        "1.49.6",
        "Aula de humanidade: o dono ensina a Kiza a conversar como gente",
        [
            "🎓 Novo: a Kiza agora tem **aula**. O dono conversa com ela no **privado**, faz o papel de uma pessoa em situações do dia a dia (papo, acolher, zoeira, conflito, elogios, opinião, dúvidas, jeito de escrever) e **ensina** como responder de forma natural. As cenas são **infinitas** e ficam mais difíceis conforme ela acerta",
            "✏️ Em cada resposta da Kiza dá para **aprovar, editar, corrigir, dar uma dica** ou pedir de novo. Tudo vira lição salva, e o que ela aprende passa a valer **em todo lugar** onde conversa: aqui no servidor, no chat do Minecraft, em servidores parceiros e no privado",
            "🧪 Tem **prova**: a Kiza responde situações novas, parecidas com as ensinadas, e dá para ver caso a caso se ela aplicou a lição ou errou. E um **progresso visual** (`/memoria aula progresso`) com nível, nota por matéria e evolução",
            "🔒 A aula é só do professor: ninguém mais consegue ensinar ou ver as lições. Para quem conversa com a Kiza, o que muda é que ela fica mais natural",
        ],
    ),
    (
        "1.49.5",
        "Publicações: painel novo e cargos de Criador em degradê",
        [
            "📣 O painel do **#publicações** mudou de verdade: agora é o das **publicações por link**. Poste o vídeo na sua rede (YouTube, TikTok, Instagram, X, Twitch, Kick...), escreva **VULPUS** no título, na descrição ou nas hashtags e **cole o link** no canal (ou use o botão **Enviar link**). A Kiza baixa o vídeo com o título e compartilha",
            "🎬 Novos **cargos de Criador**, em **degradê** e com ícone próprio, dados sozinhos quando o seu vídeo é aprovado: **Criador da Toca** (qualquer rede), **Criador · YouTube**, **Criador · TikTok**, **Criador · Instagram**, **Criador · Lives** (Twitch e Kick) e o **holográfico Criador Multiplataforma** para quem posta em 3 redes diferentes",
            "🪪 Uma **logo** nova para o programa de criadores e um ícone para cada cargo. Os cargos ficam logo acima das cores, então o degradê aparece no seu nome. Não dão nenhuma permissão",
            "🔘 Botões do painel: **Enviar link**, **Cargos de criador** (mostra quais você já tem), **Meus vídeos** e **Regras**. A lista dos cargos também aparece no próprio painel",
            "🔁 Corrigido: o mesmo vídeo não passa duas vezes nem com endereço diferente (youtu.be, www, parâmetros de rastreio) e a regra agora vale também no canal da Central, que é o próprio #publicações",
            "🧹 O fluxo antigo de mandar vídeo para a conta oficial saiu do painel (os comandos `/divulgar` e `/divulgacao` continuam para quem já tinha campanha)",
        ],
    ),
    (
        "1.49.4",
        "Publicações: poste o vídeo onde quiser e cole o link",
        [
            "🎬 No canal de **publicações** agora você posta o vídeo do jeito que quiser (**YouTube, TikTok, Instagram, X, Twitch, Kick**...) e cola só o **link**. A Kiza baixa o vídeo, põe o **título** e compartilha no canal, com o link de origem e quem postou",
            "🦊 Só é aceito se o vídeo tiver **alguma coisa sobre a VULPUS**: o nome no título, na descrição, nas hashtags (`#vulpus`), no nome do canal ou na legenda. Se não tiver, o link é removido (e não conta para a fidelidade) com o motivo no canal",
            "📏 Vídeos de até **5 min** e **50 MB** (a equipe muda em `/ajustes`: `publicacoes_video_min` e `publicacoes_video_mb`; `publicacoes_video` desliga tudo). Mesmo vídeo duas vezes não passa",
            "🔗 Se o vídeo é da VULPUS mas o site não deixa baixar (acontece com o YouTube, que barra servidores), o **link fica** no canal do mesmo jeito",
        ],
    ),
    (
        "1.49.3",
        "Anti-alt: contas novas não entram mais",
        [
            "🛡️ Quem entra com a **conta do Discord criada há menos de 30 dias** recebe um **aviso no privado** explicando o motivo e a data em que poderá entrar (quando a conta fizer 30 dias) e é **expulso** (kick, não ban: pode voltar depois dessa data). Vale para atrapalhar contas alternativas e spam. Equipe nunca é expulsa",
            "🎚️ Já vem **ligado**. Admins usam **`/kick1mes off`** para desligar e **`/kick1mes on`** para ligar de novo; o limite de dias fica em `/ajustes` (`seguranca_kick1mes_dias`, padrão 30)",
            "🤝 **`/kick1mes liberar`** (equipe): deixa uma pessoa legítima de conta nova entrar **uma vez** sem ser expulsa",
            "📋 Cada expulsão cai no canal de logs de moderação (e diz se a pessoa tinha o privado fechado) e o `/seguranca status` mostra o estado",
            "🧹 O comando antigo `/setup-equipe` saiu (era só um aviso apontando para `/administracao setup`) para abrir espaço para o `/kick1mes`",
        ],
    ),
    (
        "1.49.2",
        "Ateliê: ajuste fino da decoração por cima da equipe",
        [
            "🎨 Corrigido: o cargo pessoal ficava **logo abaixo** do cargo de equipe em vez de logo acima. Agora a cor e o ícone dele realmente aparecem por cima",
        ],
    ),
    (
        "1.49.1",
        "Ateliê: a sua decoração fica por cima do cargo de equipe",
        [
            "🎨 Quem é da equipe, Kitsune ou Apoiador e criou o **cargo pessoal** no Ateliê agora vê a **cor e o ícone dele por cima** do cargo de equipe. Antes o cargo de equipe sempre vencia e a decoração não aparecia",
            "🔒 Só a posição do cargo pessoal muda: ele continua **sem permissões**. O cargo de equipe segue valendo para nível, acesso, comandos e para o agrupamento na lista de membros",
            "🔄 Funciona sozinho: ao criar ou editar o cargo, ao ser promovido e na manutenção de hora em hora",
        ],
    ),
    (
        "1.49.0",
        "THE THREE CROWNS: os reis das três dimensões",
        [
            "👑 **Monarquia Dimensional:** em cada dimensão (Overworld, Nether e The End) reina quem acumulou **mais tempo ativo** nela desde o lançamento. O tempo parado (AFK) não conta",
            "⚔️ **Roube a coroa:** matar um rei, em qualquer lugar, leva **metade do tempo dele** naquela dimensão. Só vale se quem mata for outro jogador **de fora do time** dele, e a mesma dupla só repete depois de 6 horas",
            "🎖️ Cada rei ganha o **cargo no Discord** (Rei do Overworld, Rei do Nether, Rei do End), um **anúncio** quando o trono muda de mãos e a menção no placar de reis",
            "⌨️ Comandos novos: `/reis tronos`, `/reis meu-tempo`, `/reis top`, `/reis historico` (e `/reis sincronizar`, só para a equipe)",
            "🖼️ **`/reis skin enviar`:** mande o PNG da sua skin do Minecraft. Ela vira a sua cara no site e, se você for rei, na exposição dos reis (precisa da conta ligada com `/minecraft vincular`)",
            "🌐 O site ganhou a página **The Three Crowns** com os três tronos, a vitrine de cada coroa e a galeria **Legacy of Kings** com os reinados passados",
            "🎛️ Ajustes da equipe em `/ajustes`: `reis_ligado`, `reis_afk_s`, `reis_coroas`, `reis_particulas` e `reis_sync_min`",
            "⏳ A contagem de tempo, o roubo e a coroa no jogo começam quando o addon novo estiver no servidor; até lá os tronos aparecem vazios",
        ],
    ),
    (
        "1.48.6",
        "Placar dos Três Reis",
        [
            "👑 Novo placar no canal de placares: **Os Três Reis**. Mostra o rei de cada dimensão (Overworld, Nether e The End), quem mais acumulou tempo nela, e o desafiante logo atrás",
            "⚔️ Regra anunciada no placar: **mate um rei na dimensão dele e roube metade do tempo dele**",
            "⏳ A contagem começa quando o addon novo do jogo (que informa a dimensão de cada jogador) estiver no servidor; até lá os tronos aparecem vazios",
        ],
    ),
    (
        "1.48.5",
        "Guia do novato e permissões arrumadas",
        [
            "🌱 Novo canal **guia-do-novato**: um passo a passo completo (liberar o servidor, se apresentar, escolher avisos, jogar no Minecraft, ganhar Caudas e pedir ajuda). Só quem tem o cargo **Novato** enxerga",
            "⏳ O cargo **Novato** agora dura **2 dias** depois de entrar (antes eram 7): só quem entrou há menos de 2 dias tem a tag e o acesso ao guia. Passado esse tempo o guia some sozinho",
            "🔑 Quem ainda não aceitou as regras vê só a entrada (boas-vindas, regras, verificação, guia, dúvidas e tíquetes). Depois de clicar em **Li e aceito**, o resto do servidor abre",
            "🧹 Permissões revisadas canal por canal e categoria por categoria: sem diferença entre \"sem cargo\" e Visitante, e cada setor aparece só para os cargos certos",
        ],
    ),
    (
        "1.48.4",
        "Categoria de logs da equipe",
        [
            "📜 Nova categoria **LOGS**, só para a equipe, com um canal para cada tipo de registro: mensagens, entradas e saídas, Minecraft, vínculos, cargos e apelidos, moderação, financeiro e diversos",
            "📝 O **log de mensagens** mostra editadas e apagadas (com quem apagou, quando o Discord informa). Canais que helpers não enxergam nunca entram nele",
            "🚪 O log de entradas e saídas traz **quem entrou**, **quem aceitou as regras** e **quem saiu**, com o motivo da saída",
            "⛏️ Entrar e sair do Minecraft têm canal próprio. Cada log só aparece para os cargos certos: helper, staff ou só administração e dono",
        ],
    ),
    (
        "1.48.3",
        "Adeus explica o motivo da saída",
        [
            "🍂 O canal de **adeus** agora diz **por que** a pessoa saiu: por conta própria, expulsa pela equipe, banida, removida pelo **modo raid**, por um alerta de raid ou pelo **canal-isca**",
            "🛡️ A mensagem pública mostra só a categoria, sem o nome de quem puniu e sem o motivo escrito. Esses detalhes ficam no log da equipe",
            "🦊 Remoções automáticas da Kiza sem motivo conhecido também aparecem explicadas, e quem foi removido por engano pode voltar pelo convite",
        ],
    ),
    (
        "1.48.2",
        "Pedir parceria agora é pela ANÚBIS",
        [
            "🤝 O canal **pedir-parceria** foi limpo e agora leva direto para a **ANÚBIS**, o servidor central da rede. O botão **Ir para a ANÚBIS** abre o convite",
            "🎫 Passo a passo: entre na ANÚBIS, abra um **tíquete** no canal de atendimento, escolha **VULPUS** e escreva **Parceria** no assunto com o nome e o convite do seu servidor",
            "🧑‍⚖️ A equipe responde no tíquete. Quem decide é uma pessoa, nunca a Kiza",
        ],
    ),
    (
        "1.48.1",
        "Daily Aventura em destaque no /daily",
        [
            "⚔️ O painel do `/daily` agora abre com um **destaque da Daily Aventura** logo no topo, e o botão **Daily Aventura** passou a ser o **primeiro** da fila",
            "📅 O destaque muda conforme o seu dia: convite para descer na masmorra, partida em andamento, Daily já feito na aventura (com as Caudas de hoje, até 60) ou treino livre quando o resgate normal já foi usado",
            "🔘 O botão agora leva o ícone ⚔️ e abre o jogo direto no site. O resgate normal continua do lado, do mesmo jeito de sempre",
        ],
    ),
    (
        "1.48.0",
        "Forgotten Depths: o Daily em modo aventura",
        [
            "🗡️ **VULPUS: Forgotten Depths** no site (aba **Aventura**): um roguelike de masmorra, no computador e no celular. Limpe as salas, escolha relíquias, enfrente o **Guardião da Raiz Antiga** e leve Caudas para casa",
            "📅 **Jogar Daily (Aventura):** é o mesmo Daily de sempre, só que jogado. Você escolhe **um dos dois** por dia (aventura ou `/daily`); sequência, Jornada e Caudas do Daily contam igual e nada é pago em dobro",
            "🏳️ **PARAR POR AQUI:** a qualquer momento, com confirmação. Você garante as Caudas acumuladas (até **60 por dia**). Morreu? Perde só as da aventura: o **Daily e a sua sequência continuam salvos**",
            "🧪 **Treino livre:** a mesma masmorra sem Caudas e sem gastar o Daily. Recordes, estatísticas e conquistas contam",
            "🛡️ O servidor confere tudo: a masmorra sai de uma semente que ele sorteia, e cada sala só vale se for vizinha de uma já limpa e demorar o mínimo humano. O teto diário e o pagamento saem na mesma transação",
            "⌨️ Controles: WASD, setas ou mouse e espaço no PC; joystick, Atacar, Deslizar e Pausa no celular. Pausa sozinho em segundo plano e tem opção de menos movimento",
            "🔘 O painel do `/daily` ganhou o botão **Daily Aventura**, que abre o jogo",
        ],
    ),
    (
        "1.47.0",
        "Ateliê da Toca, Callmaker e contador de online na categoria",
        [
            "📞 **Callmaker** (📞・callmaker): do **nível 5** em diante você cria a sua call de voz pelo painel, escolhe tema, aberta ou fechada, libera **clãs** e cuida de tudo por botões: convidar, remover e bloquear, trancar, renomear, limite, passar a coroa e encerrar. Call vazia some sozinha",
            "💚 O contador de jogadores agora é a **categoria** 「💚」【⟬ Há # pessoas onlines! ⟭】",
            "🌈 Kitsune e Booster ganharam **10 degradês prontos** para o cargo pessoal, além de escolher as duas cores à mão",
            "🏷️ **Tag da Toca:** quem usa a tag do servidor ao lado do nome ganha o cargo preto e branco **🐈‍⬛ Gaturno** (dois gatinhos em yin e yang) e um presente único de 300 Caudas e 100 XP. Botão **Tag da Toca** no Ateliê, com o passo a passo",
            "👀 **Prévia da cor** no Ateliê: antes de aplicar o cargo, você vê como o nome fica no tema escuro e no claro",
            "🪪 **Meu perfil** no Ateliê: monte o cartão do seu `/perfil` com frase, cor do nome, cena de fundo e tom da madeira, com prévia ao vivo",
            "🎨 **Ateliê da Toca** (canal 🅾・atelie): um painel só para o seu jeito aparecer no servidor. É tudo visual, nada muda permissão",
            "🏅 **Medalhas:** quem tem várias escolhe **quais exibir**. Esconder não perde a medalha, dá para voltar e exibir de novo",
            "🦊 **Meu cargo:** Apoiador, Kitsune e Booster criam o próprio cargo. Apoiador: nome e cor. Kitsune: também degradê e ícone. Booster: também cor holográfica",
            "🌈 Os cargos de cor e das medalhas ganharam uma paleta nova e legível no tema escuro, com ícones novos nos cargos da equipe e dos apoiadores",
            "✨ Emojis novos da VULPUS (símbolos, objetos do jogo e itens de evento)",
        ],
    ),
    (
        "1.46.0",
        "A Kiza fica só com a VULPUS: atendimento, parcerias e avisos da rede passam para a Solaris",
        [
            "🎫 **Tíquetes agora são da ANÚBIS.** A Solaris atende toda a rede (escolha VULPUS no painel de atendimento do servidor da ANÚBIS). Os botões antigos de tíquete daqui só mostram o caminho novo",
            "🤝 **Parcerias saíram da Kiza:** o cadastro, a análise e as campanhas ficam no site da ANÚBIS e quem publica nos servidores parceiros é a Solaris. A Kiza só exporta ao site as parcerias que já tinha, sem duplicar",
            "🧭 Os painéis administrativos da equipe (`/setup-equipe`, `/administracao`, `/central-adm`) foram desligados aqui: a administração geral é da Solaris, no servidor da ANÚBIS",
            "🖼️ Cada versão nova da Kiza vira um aviso no **🖼️・mural** da ANÚBIS (a Solaris publica, sem repetir). Só o nome da versão e uma frase curta saem da VULPUS",
        ],
    ),
    (
        "1.45.0",
        "Campanhas de parceria da ANÚBIS, executadas pela Kiza",
        [
            "📣 A equipe da ANÚBIS prepara e **autoriza** campanhas no site da ANÚBIS; a Kiza só publica o que estiver autorizado, e somente em servidor onde já tem **parceria ativa** (mega só para mega)",
            "🛡️ Usa o canal de parceria que já existe, sem mencionar ninguém, **nunca repete** a mesma campanha e respeita um freio de 20 h por servidor. Falhas (sem permissão, canal sumiu) voltam ao site com o motivo",
            "🔄 A cada 6 h a Kiza envia ao cadastro da ANÚBIS a lista das parcerias dela (só servidor, modalidade e situação), sem duplicar. Fica desligado até as variáveis `ANUBIS_SITE_URL` e `ANUBIS_SITE_SEGREDO` existirem",
        ],
    ),
    (
        "1.44.0",
        "Lista da rede Anúbis no canal ♊☏-servidores-☏♊",
        [
            "♊ **`/rede publicar`** (Admin) publica, ou atualiza sem duplicar, a lista das comunidades da rede Anúbis (SONHE e VULPUS no ar; ANÚBIS e PCTC em breve) no canal ♊☏-servidores-☏♊",
            "🧭 A Kiza acha o canal sozinha pelo nome («servidores») e ele também aparece no `/setup` como função **Servidores**. A lista não tem convites nem nada de dentro das comunidades; a Kiza continua exclusiva da VULPUS",
        ],
    ),
    (
        "1.43.0",
        "Silêncio do jogo registrado no bot, /zoeira e avisos de falha na inicialização",
        [
            "🔇 **Silêncio feito no jogo agora é registrado:** a lista de silenciados, um caso numerado, a auditoria e o log de moderação ficam atualizados. Cada pedido do jogo tem uma chave única: se o jogo repetir o aviso, nada duplica",
            "🚫 Quem está **silenciado no jogo** não tem mais o chat do Discord enviado ao jogo (a mensagem fica no Discord com 🔇 e a pessoa recebe um aviso curto). A conferência usa a conta e a ligação com o Minecraft, nunca o apelido",
            "🛡️ Dono e equipe continuam protegidos ao serem silenciados ou banidos pelo jogo, mesmo offline. Limite: um nick que nunca foi visto online com cargo não é reconhecido",
            "🤪 **`/zoeira`:** anúncios descontraídos em canal próprio, separado dos avisos oficiais. `anunciar` (Staff), `receber` (cada pessoa liga ou desliga o cargo) e `painel` (Admin). Só o cargo da zoeira é marcado, sem links, no máximo 6 por dia, com intervalos e auditoria. Permissão nova: `zoeira.anunciar`",
            "🩺 Se uma extensão do bot falhar ao carregar ou os comandos não sincronizarem, a Kiza avisa no log geral (uma vez por inicialização) e o problema aparece em `/seguranca auditoria`",
            "📖 A base de conhecimento da Kiza foi atualizada com as novidades do jogo e do bot",
        ],
    ),
    (
        "1.42.0",
        "Moderação do Discord mais clara: /mutar, /silenciar, erros explicados e botões nos painéis",
        [
            "⏳ **`/mutar` e `/silenciar`** são atalhos do `/timeout` (mesmo código). A duração aceita `30min`, `30 minutos`, `2 horas`, `1 hora e 30 minutos`, além de `10m`, `2h`, `1d`, `1h30m`",
            "🔎 Quando o Discord recusa um timeout, a Kiza explica **por quê** (permissão ou hierarquia, 2FA, alvo Administrador, pessoa que saiu) em vez de uma mensagem genérica, e anota os detalhes no log",
            "🛡️ `/remover-timeout` agora confere o nível de quem age, só vale para quem está em timeout e é registrado; um cargo cosmético (Kitsune, Booster, LV) acima do Staff não barra mais a staff",
            "📜 `/timeout`, `/remover-timeout`, `/kick` e `/limpar` entram na **auditoria** (inclusive tentativas barradas e falhas); se o registro falhar, a ação continua valendo e a staff é avisada",
            "🎛️ Painéis da Administração e da Staff ganham **Timeout**, **Tirar timeout** e **Histórico** (o Helper ganha **Histórico**), com as mesmas regras dos comandos",
            "🔑 Permissões novas em `/permissoes`: `moderation.timeout`, `moderation.untimeout`, `moderation.kick` e `moderation.purge` (padrão: Staff, como antes); negar uma permissão agora vale também nos comandos",
            "🩺 `/configuracao` e `/seguranca auditoria` mostram quando falta **Moderar Membros**, quando há membros com cargo acima da Kiza e cargos de equipe sem nível",
        ],
    ),
    (
        "1.41.0",
        "A Kiza conhece as ferramentas novas e os tridentes dos temas",
        [
            "🔱 A base de conhecimento da Kiza foi atualizada: cada coleção Kitsune/Booster tem agora um **tridente arremessável** (que sempre volta) e as ferramentas dos temas foram redesenhadas",
        ],
    ),
    (
        "1.40.8",
        "A Kiza sabe que equipamento Kitsune e Booster é exclusivo",
        [
            "🔒 A base de conhecimento da Kiza foi atualizada: a Forja Kitsune e o Nove Caudas **exigem o selo Kitsune**, as armaduras de Booster exigem a tag Booster, e quem não tem o direito vê a peça voltar a ser Netherite sozinha",
        ],
    ),
    (
        "1.40.7",
        "Kiza mais doce, curiosa e delicada, e o link do site na bio",
        [
            "🌸 **Personalidade ajustada:** doce, gentil e acolhedora, curiosa de verdade (pergunta uma coisinha de vez em quando) e espontânea. Quando discorda ou critica, ela faz com delicadeza: em vez de apontar o defeito, sugere como melhorar",
            "🙂 **Só o visual lembra a Nagatoro:** a personalidade dela não é provocadora nem debochada, não é infantilizada e não busca atenção o tempo todo",
            "💛 **Chateada sem rancor:** com quem foi grosso ela fica meio emburrada por pouco tempo (5 minutos, antes eram 15), mostra uma pequena decepção, continua gentil e volta ao normal naturalmente",
            "🔗 **Bio com o link do site:** ao ligar, a Kiza garante na bio dela (Sobre mim) a linha com o link da página principal do site, sem apagar o texto que já estava lá",
        ],
    ),
    (
        "1.40.6",
        "A Kiza explica de verdade quando você pede",
        [
            "📖 **Curta no papo, completa na explicação:** se você pedir para explicar, detalhar, listar, passo a passo ou disser que não entendeu, ela responde com até 5 balões curtos (um assunto por balão), sem repetir a resposta anterior",
            "🧩 **Perguntas com várias partes** (vários minérios, madeiras, itens...) são respondidas parte por parte, em vez de recusar por ser \"muita coisa\"",
            "🙅 Ela não diz mais \"não sou enciclopédia\": recusar trabalho gigante vale só para redação, lição e programa grande, nunca para dúvida de Minecraft ou do servidor",
        ],
    ),
    (
        "1.40.5",
        "A Kiza responde curto e para de forçar ser humana",
        [
            "✂️ **Respostas curtas de verdade:** papo vira 1 balão com 1 frase curta, e ajuda no máximo 3 balões curtos. Se o modelo escrever demais, o bot corta no fim de uma frase antes de enviar",
            "🦊 **Sem fingir ser gente:** ela deixou de falar de sono, fome, rotina e sentimentos exagerados. É a mascote-bot da toca, simpática e direta",
            "🕊️ **Provocação não vira briga:** se alguém for grosso, ela responde seco numa frase calma, sem rebater, sem ironia e sem sermão",
            "🎮 No Discord, a resposta dela vinda do chat do Minecraft sai só com o texto, sem o prefixo \"Kiza:\" nem a raposinha na frente",
        ],
    ),
    (
        "1.40.4",
        "A Kiza conversa com todo mundo e atende @kiza dentro do Minecraft",
        [
            "🦊 **Kiza liberada para todos:** quem não é Kitsune agora também conversa com a Kiza no Discord (menção, resposta a ela ou o nome dela no chat). Quem não é Kitsune usa os provedores gratuitos; os Kitsunes continuam com o cérebro principal quando ele estiver disponível. Os limites por pessoa e por dia valem para todos",
            "🎮 **@kiza no jogo:** escreva `@kiza` (ou `@Kiza`) no chat do Minecraft e ela responde lá dentro, em até 2 mensagens curtas, com a mesma voz e a mesma memória. A resposta **também aparece no canal do chat do Discord**, para ninguém ficar boiando",
            "⏱️ Cada jogador tem uma espera de 12 segundos entre chamadas à Kiza no jogo, e valem os mesmos tetos de uso do Discord",
        ],
    ),
    (
        "1.40.3",
        "A Kiza conversa em todo servidor Mega parceiro e lembra de você em toda a rede",
        [
            "🤝 **Mega Parceria conversa sozinha:** nos servidores com Mega Parceria **ativa** a Kiza responde quando chamada (menção ou, no canal escolhido, o nome dela), sem o admin precisar ligar nada. Parceria pausada ou normal continua como antes",
            "🧠 **Mesma Kiza, mesma memória:** o que ela aprende sobre você vale na VULPUS e em todos os servidores Mega parceiros. Ela também pode comentar de leve que já te viu em outro servidor da rede (guarda só o nome do servidor e a data, nada do que foi dito)",
            "🛡️ Em servidor parceiro ela conversa de visita: não conhece regras nem comandos de lá, não manda link nem convite, não marca ninguém, e tem limite por pessoa, por hora e por dia em cada servidor",
            "🗑️ `/memoria ver` e `/memoria esquecer` também funcionam nos servidores parceiros; esquecer apaga as lembranças e os \"onde te vi\" de toda a rede",
        ],
    ),
    (
        "1.40.2",
        "A Kiza volta a conversar com vários provedores de IA",
        [
            "🧠 **Cérebro com reserva:** se a chave da Anthropic faltar, for recusada ou o serviço cair, a Kiza agora responde pelos provedores gratuitos configurados (Google, NVIDIA, Groq, OpenRouter), um depois do outro, em vez de cair só nas frases prontas",
            "🔀 Cada provedor tem limite de pedidos por minuto e fica de molho um tempo depois de falhar. O `/status` mostra qual está respondendo, o modelo, a latência e quantos pedidos cada um fez",
            "🔑 Variáveis novas (todas opcionais): `GOOGLE_API_KEY`, `NVIDIA_API_KEY`, `GROQ_API_KEY`, `OPENROUTER_API_KEY`. Quem já usa `CEREBRO_API_KEY` ou `ANTHROPIC_API_KEY` continua igual",
        ],
    ),
    (
        "1.40.1",
        "Os changelogs voltam a aparecer no Discord",
        [
            "📰 **Changelogs destravados:** a publicação parava na versão 1.34.0 (os textos que explicam variáveis como `{@user}` e `{guild.name}` davam erro) e por isso **nada depois da 1.33.1 chegava ao canal**, nem as novidades do Minecraft. Corrigido: agora saem **todas** as versões do bot (1.34 a 1.40) e as novidades do Minecraft desde 23/11, e uma versão com problema nunca mais trava as outras",
            "🎮 Novidades do Minecraft que entram de uma vez: música e neblina da Introdução, Fôlego do Fim, botão sol e lua do placar, ferramentas da equipe (silenciar, inventário, farms), menu do End e oficina da torre, obras que se refazem sozinhas, painel de emojis para o celular e menu da Introdução",
        ],
    ),
    (
        "1.40.0",
        "Instagram automático",
        [
            "📸 **Instagram automático:** conecte a sua conta **Business ou Creator** com `/instagram conectar` (login oficial do Instagram) e a Kiza **reposta sozinha, no canal do Instagram, os seus posts novos**, com curtir e denunciar. Fotos viram a imagem; vídeos e reels viram a capa com o link",
            "🔐 **Seguro:** quem autoriza no Instagram prova que o perfil é seu (sem código na bio nem aprovação). A Kiza só lê as suas fotos e vídeos, guarda o acesso cifrado e renova sozinha. Você pausa com `/instagram auto` e desconecta com `/instagram desconectar`",
            "✋ **Quem não tem conta Business/Creator** continua com o `/instagram vincular` + `/instagram postar`, com a aprovação da equipe",
        ],
    ),
    (
        "1.39.0",
        "/perfil com tudo, /perfilconfig e Instagram com aprovação",
        [
            "🪪 **/perfil completo:** o cartão agora mostra também **tudo do /info**: tempo de jogo, maior sessão, tempo em call e a posição nos placares. Ganhou o seu **Instagram**, uma **frase sua** e um cantinho de **mortes em geral** (qualquer causa, com a causa mais comum)",
            "⚙️ **/perfilconfig:** você escolhe a frase do cartão (até 100 letras, sem links nem menções) e se quer **mostrar ou ocultar** o Instagram e o tempo de jogo. Quem é privado no site continua privado no cartão dos outros",
            "📸 **Instagram com aprovação:** para ninguém assumir o @ de um famoso, o `/instagram vincular` agora gera um **código para colocar na bio** e a **equipe aprova** depois de conferir. Só depois de aprovado dá para postar, e o @ aprovado aparece no `/perfil` (com um ✅)",
            "💀 **Mortes:** o jogo passa a mandar o total de mortes de cada jogador; o número aparece no `/perfil` a partir da próxima morte de cada um (precisa do reinício do servidor de Minecraft)",
        ],
    ),
    (
        "1.38.0",
        "Canal do Instagram e vagas 0/12",
        [
            "📸 **Canal do Instagram:** a galera mostra os próprios posts (do servidor, do Minecraft ou de qualquer coisa legal). `/instagram vincular @seu_usuario` liga o seu perfil e `/instagram postar` manda a imagem para o canal, com legenda e link do post se quiser",
            "❤️ **Curtir e denunciar:** cada post vem com botões. 3 denúncias de pessoas diferentes tiram o post do canal até a equipe analisar, e quem postou (ou a equipe) pode apagar com o 🗑️",
            "🚫 **Nada de conteúdo adulto, violento ou ofensivo.** Quem postar isso sofre sanção disciplinar. A Kiza não confere se o @ é seu: ele só aparece como link",
            "🎮 **0/12:** o painel do servidor e o site agora mostram as vagas como **0/12** (antes era o máximo de 10)",
        ],
    ),
    (
        "1.37.0",
        "Bump reminder da Kiza para qualquer servidor",
        [
            "🚀 **Bump reminder:** novo módulo no Painel da Kiza (desligado por padrão). Escolha o **canal** do lembrete e o **cargo** que será chamado: quando alguém dá `/bump` no DISBOARD, a Kiza agradece e, 2 horas depois, avisa que já dá para bumpar de novo",
            "🎨 **Tudo ajustável no painel:** título e mensagem do lembrete, título e mensagem do agradecimento (com variáveis como `{guild.name}`, `{bump}` e `{@user}`), e dá para desligar só o agradecimento",
            "🧪 **Botão de teste:** manda um lembrete de exemplo no canal escolhido, sem chamar o cargo",
        ],
    ),
    (
        "1.36.0",
        "Jornada Vulpus, variáveis e modelos prontos no Painel da Kiza",
        [
            "📅 **Jornada Vulpus:** o `/daily` agora conta a sequência pelo dia do calendário (horário de Brasília), com **Shards** (separados das Caudas), **Selos de Proteção** (no máximo 2, perdoam um dia perdido), conquistas de sequência, loja e um painel com cartão e botões",
            "🛠️ **Admin da Jornada:** `/jornada-admin` para dar ou tirar Shards e Selos e reiniciar a sequência de alguém, tudo registrado no histórico",
            "🧩 **Variáveis nas mensagens:** `{@user}`, `{user.name}`, `{user.avatar}`, `{guild.name}`, `{guild.size}`, `{guild.icon}` e outras, com a tabela de valores reais no painel e botões para inserir",
            "🗂️ **16 modelos prontos** de boas-vindas, saída, regras, anúncio, evento, sorteio e mais: escolha, ajuste e salve",
            "🚪 **Mensagem de saída** e opção de **apagar a mensagem depois de N segundos** nas boas-vindas",
        ],
    ),
    (
        "1.35.0",
        "Painel da Kiza novo: visual de dashboard, seletores de verdade e editor de embeds",
        [
            "🎨 **Painel da Kiza refeito:** barra lateral, cards, interruptores, avisos ao salvar, confirmações e menu próprio para o celular, no tema escuro da Vulpus",
            "🔎 **Chega de copiar ID:** canais, cargos e membros agora são escolhidos numa lista com busca, com os dados reais do servidor. Canais e cargos que a Kiza não consegue usar aparecem bloqueados, com o motivo. O ID manual fica só como opção avançada",
            "🧩 **Editor de embeds com prévia ao vivo:** título, descrição, cor, autor, miniatura, imagem, campos, rodapé e data, com salvar e **publicar direto no canal escolhido**. Os limites são os do Discord",
            "👋 **Boas-vindas com embed:** use um embed salvo na mensagem de entrada, com {user}, {username}, {server} e {count}, prévia e mensagem de teste",
        ],
    ),
    (
        "1.34.0",
        "Kiza nos servidores parceiros: perguntas do dia, boas-vindas, conversa e dois canais",
        [
            "❓ **Perguntas do dia:** 1 ou 2 por dia no canal que o admin escolher, com botões (jogos, música, comida, \"prefere...\"). Respeita o horário de silêncio e não usa IA",
            "👋 **Boas-vindas do servidor:** mensagem com {user}, {server} e {count}, com prévia e mensagem de teste, e cargo automático se o admin quiser. A Kiza só usa um cargo que já existe",
            "💬 **Conversa:** a Kiza responde quando é mencionada, com respostas prontas (grátis) ou, se o admin ligar o modo IA com a própria chave, conversando melhor, com limites de gasto",
            "🧰 **Painel da Kiza no site** (`/kiza/painel/`): tudo vem desligado e cada mudança fica registrada. Tem o guia para escolher a IA e a tela da chave",
            "🪞 **Dois canais por parceria:** o canal de parcerias (cartões) e o canal da Kiza (conversa). O combinado de cada um aparece no portal, e a equipe pode avisar os parceiros atuais (nada muda sozinho)",
        ],
    ),
    (
        "1.33.1",
        "Painel da Kiza (base), antivácuo, limpeza em relatório e chave de IA própria",
        [
            "🧰 **Painel da Kiza (base):** cada servidor tem as funções da Kiza em chaves que **nascem todas desligadas**. Só quem tem Gerenciar Servidor liga (conferido na hora no Discord) e cada mudança fica registrada (quem, quando, antes e depois)",
            "👋 **Antivácuo:** a Kiza responde o cumprimento solto que ninguém respondeu (\"bom dia\", \"oi\"), só no canal e no horário que o admin escolher, com limite por pessoa. Não guarda nada e não usa IA",
            "🔑 **Chave de IA própria:** quem quiser conversa com IA no servidor cola a **própria chave** no painel (fica cifrada e nunca volta para a tela), com limite do mês e por pessoa. Se a chave falhar, a Kiza volta sozinha às respostas prontas",
            "🧹 **Limpeza de inativos:** `/limpeza relatorio` mostra à equipe quantos membros sairiam por inatividade e por quê. É **só relatório**: ninguém é avisado, tirado ou mexido",
        ],
    ),
    (
        "1.33.0",
        "Parcerias: botões Parceria e Mega, enviar agora e estado no portal",
        [
            "🤝 No painel de pedir parceria agora há **dois botões**, **Parceria** e **Mega Parceria**: acabou o campo de texto onde um erro de digitação dava problema",
            "📨 **Enviar agora:** a equipe (`/parceria-extra enviar_agora`) e o parceiro (pelo portal, 1 vez por dia) mandam a divulgação na hora. Na parceria normal, o botão renova o cartão",
            "👀 **Portal do parceiro** mostra o estado de cada canal (funcionando, próxima divulgação, ou pausado e o motivo) e o último erro, para ninguém ficar sem saber por que \"não manda nada\"",
            "🪞 **Cartão nos dois servidores** (a equipe liga por parceria com `/parceria-extra dois_lados`): o cartão da VULPUS também aparece no canal do parceiro e é renovado junto. Parcerias que já existem não mudam sozinhas",
            "🎉 Quando a equipe aprova, o responsável recebe **uma mensagem** com o resumo e o combinado: o canal precisa ter gente conversando. A Kiza pode conferir isso só **contando mensagens** (desligado por padrão e, ligado, começa só em relatório)",
        ],
    ),
    (
        "1.32.1",
        "Aviso no Discord quando alguém derruba um guardião",
        [
            "⚔️ Quando alguém derrota o guardião de um andar da masmorra pela primeira vez, ou bate um recorde de velocidade, a Kiza avisa no chat do Minecraft no Discord: quem foi, qual guardião, o andar, o tempo, as mortes e a posição no ranking",
            "🏆 Os 9 títulos novos da masmorra e o **Matador de Dragões** também aparecem no Discord, pelo sistema de conquistas",
        ],
    ),
    (
        "1.32.0",
        "Páginas pessoais: nível 20, curtidas e música por link",
        [
            "🎖️ **Mais gente com página:** quem chega ao **nível 20** já pode ter uma página pessoal (Kitsune continua com tudo e publica na hora; o plano de nível tem poucas faixas de música e widgets, sem vídeo de fundo, e a equipe aprova antes de ir ao ar)",
            "❤️ **Curtidas:** as favoritas viraram curtidas públicas, com contagem na página e ordem \"mais curtidas\" no **Explorar**",
            "🎵 **Música por link:** cole um link do **YouTube** ou do **Spotify** e a página já traz capa e nome, com o player oficial do serviço. A música agora **toca sozinha** depois do clique para entrar (dá para desligar no editor) e o botão de play vira duas barrinhas ao tocar",
        ],
    ),
    (
        "1.31.1",
        "Molduras de avatar nas páginas pessoais",
        [
            "🖼️ **4 molduras para o avatar** em **/minhapagina → Visual → Moldura do avatar**: **Aurora** (anel de cores girando com brilho), **Pérolas e brilhos**, **Laço e renda** (coquette, com corações) e **Órbita de estrelas**. Elas usam as cores do seu tema e funcionam em modelos também",
        ],
    ),
    (
        "1.31.0",
        "Páginas pessoais completas: layouts, música, widgets, medalhas e mais",
        [
            "🎨 **Páginas pessoais de outro nível:** 5 layouts (Clássico, Moderno com abas, Minimalista, Elegante e Portfólio), fundo em cor, gradiente, imagem, GIF ou vídeo, avatar, banner, fonte própria, cores, vidro/transparência, bordas animadas, efeitos (neve, brasas, estrelas…), cursor, animações e portão \"clique para entrar\". Monte em **/minhapagina**",
            "📁 **Gerenciador de mídia** (imagens, GIFs, vídeos, áudios, fontes e cursores, com pastas, trocar e apagar), **player de música**, **digitação** na bio e **links sociais** (20 redes, copiar texto, ordem, ícone próprio, cliques contados)",
            "🧩 **Widgets com dados reais:** relógio, clima, GitHub, Roblox, YouTube, servidor do Discord, status/Spotify, Minecraft, projetos, habilidades e mais, em duas abas",
            "🏅 **Medalhas e selos verificados:** quem tem o cargo ganha a medalha na página. A equipe cria medalhas novas em **/setup → Configurar nova medalha**",
            "🔎 **Explorar**, favoritos, **10 modelos prontos da VULPUS** e modelos da comunidade (aplicar só o visual, sem apagar nada seu), **mural de recados** moderado, **análises** (visitas, cliques, origem, dispositivos), endereços extras, **QR code** e prévia de compartilhamento com SEO",
        ],
    ),
    (
        "1.30.0",
        "Portal do parceiro, posts por parceiro e páginas personalizadas",
        [
            "🌐 **Portal do parceiro no site:** quem quer fazer parceria entra com o Discord, escolhe o servidor e preenche tudo em etapas (texto, imagens, convite, a Kiza). O rascunho fica salvo e a resposta da equipe aparece lá mesmo",
            "📌 **Um post por parceiro** no canal de parcerias, com o texto e a imagem que o parceiro escreveu. Ele se **renova** sozinho a cada 30 dias, e o parceiro também pode renovar pelo portal",
            "📄 **Páginas personalizadas** para parceiros e para Kitsunes: temas, fontes, links e blocos, com endereço próprio para compartilhar. Para criar a sua, use **/minhapagina** ou o link **Minha página** no site (Minha conta, Meu painel e rodapé). A equipe modera (aprovar, derrubar, denúncias)",
            "🛠️ **Para a equipe:** `/infolastupdate` explica tudo o que mudou e como usar, e `/pagina` modera as páginas. O painel de **Requisitos** do canal ficou mais completo: o que o parceiro ganha, o que pedimos, o que fica de fora e como funciona",
            "🤝 Quem responde por uma parceria ativa ganha o cargo **🤝 Parceiro**. Um servidor só vira parceiro depois de uma pessoa da equipe aprovar: a Kiza nunca decide sozinha",
        ],
    ),
    (
        "1.29.0",
        "Kiza com corpo novo, painéis redesenhados e parcerias",
        [
            "🧑 **A Kiza mudou de corpo:** para socializar melhor, ganhou uma forma humana (a da Hayase Nagatoro). É a mesma Kiza, com as mesmas lembranças, e ela sabe que mudou. A lenda ganhou o capítulo **VI. A forma humana**",
            "🖼️ **Painéis em imagem, no estilo da Vulpus:** `/perfil`, `/rank`, `/ranking`, `/info` e `/fidelidade` agora saem como imagem de madeira e pergaminho, com ícones novos. Se algo falhar, ela responde como antes",
            "🎨 **Banners novos:** 90 banners de Discord, cinco por assunto, com artes da Nagatoro e cenas do nosso Minecraft. Os créditos de cada imagem estão em /creditos no site",
            "📚 **A Kiza conhece o servidor de verdade:** regras, canais, comandos, clãs, Kitsune, o jogo e o site. Pode perguntar detalhe, ela responde com o canal e o comando certos, e diz quando não sabe",
            "🤝 **Parcerias:** novos canais para **pedir parceria**, ver os **requisitos** e conhecer as comunidades parceiras. Existem a Parceria Normal e a **Mega Parceria**, com divulgação recíproca, convite próprio e página no site (`/parceiros`). Toda aprovação é feita por uma pessoa da equipe. Quem responde por uma parceria ativa ganha o cargo **🤝 Parceiro**",
            "☕ O apelido da Kiza agora é **☕ | Kiza**",
        ],
    ),
    (
        "1.28.0",
        "Equipe em cinco áreas, triagem de alertas e logs separados",
        [
            "🗂️ **Canais da equipe reorganizados** em cinco áreas: Central da equipe, Operações Helpers, Operações Staff, Liderança e Administração. Cada pessoa vê só o que a função precisa",
            "🔎 **Triagem de alertas:** o alerta de X-ray ou dupe nasce Pendente. A Staff **descarta** (falso positivo) ou **assume**, e cada caso ganha uma **thread de provas**; alertas repetidos do mesmo jogador entram no mesmo caso",
            "📁 Caso concluído vira um resumo no **arquivo de casos**, com responsável, conclusão e justificativa",
            "📜 **logs-punicoes** só com punições; tíquetes, denúncias, cortes e ranks vão para o **registro de decisões**; a **auditoria** ganhou canal próprio",
            "🛡️ O **log do modo Staff** agora é uma mensagem por sessão (quem, quando, quanto tempo e quem foi visitado), em vez de uma por entrada e saída",
            "📦 Canais antigos (manuais, chats e mídias separados) foram para um arquivo só do Admin, sem apagar nada. Para aplicar: `/administracao setup`",
        ],
    ),
    (
        "1.27.0",
        "Negociações, placares certinhos e Kiza mais conversadora",
        [
            "🗃️ Novo canal **#negociações**: um fórum para **vender, comprar ou trocar**. Abra um tópico com a etiqueta Venda, Compra ou Troca e diga o preço em Caudas (ou o que aceita em troca). A Kiza entende o preço e dá dicas se faltar algo; cada pessoa pode ter até 3 anúncios abertos, e o botão **Fechar negócio** encerra o seu quando acabar. O trato em si continua entre vocês, dentro do jogo",
            "📊 **Placares mais certos:** cada um mostra o horário real da última atualização, os nomes aparecem do mesmo jeito aqui e no site, e quem saiu do servidor não vira mais uma menção solta",
            "🎧 O **/fidelidade** agora conta o **tempo em call** do mesmo jeito que o placar e o site (em qualquer sala com 2 pessoas ou mais, fora a de AFK)",
            "💬 Quando você some por muito tempo, a Kiza pode puxar conversa **com as próprias palavras** sobre o que está rolando no VULPUS, sem cobrar nada, e para assim que você responde",
        ],
    ),
    (
        "1.26.0",
        "Server Boosters: anúncio, painel e vantagens no jogo",
        [
            "💖 Quem **impulsiona o servidor** é anunciado em 💖・apoiadores e a Kiza guarda o histórico de boosters",
            "🦊 Painel novo em **#seja-um-kitsune** explicando as vantagens (tudo cosmético e de conforto, sem vantagem em combate ou na economia)",
            "🎮 No Minecraft: selo ✦ no chat, +2 casas, entrada com brilho e a Moldura Booster",
        ],
    ),
    (
        "1.25.1",
        "Emojis do teclado no Minecraft e botão do painel lateral",
        [
            "😀 Os **emojis do teclado** agora aparecem de verdade no chat do Minecraft (e os que você manda no jogo chegam aqui como emoji normal). Os emojis do servidor ficaram **menores e mais nítidos**",
            "👆 Chat do jogo com **botão de emojis** e um botãozinho para **esconder o painel lateral** sem comando",
        ],
    ),
    (
        "1.25.0",
        "Proteção contra nomes falsos e molduras novas no jogo",
        [
            "🪞 **Guarda de identidade:** quem entra ou troca o apelido para algo parecido com o nome de alguém da equipe (letras trocadas por números, pontinhos, acentos, tags) tem o apelido trocado para **Membro novo** e a staff é avisada na hora. Parecido com um membro antigo só gera aviso. Ninguém precisa esperar para entrar. Liga e desliga em `/ajustes` (`identidade_guarda_ligada`)",
            "🖼️ No Minecraft chegaram a **Moldura Invisível** (receita) e as **molduras Kitsune** nos temas das 12 bandeiras, mais o **Banco de Praça** grande e outras decorações. Veja o mural",
        ],
    ),
    (
        "1.24.2",
        "Fim dos eventos de Halloween e de Finados",
        [
            "🎃 O evento **O Último Outono de Hollow** acabou e saiu da Kiza: os comandos `/halloween` e os avisos de conclusão não existem mais. Quem ganhou o cargo de Halloween continua com ele",
        ],
    ),
    (
        "1.24.1",
        "Correção: placar de kills e de duelos igual ao do jogo",
        [
            "🗡️ O placar de **kills** (antes chamado de abates) do Discord, do `/perfil` e do site agora mostra **exatamente os mesmos números do placar do jogo**. Antes o bot contava sozinho pelas mensagens de morte e dava diferença. O jogo mandou o placar inteiro e o antigo foi substituído",
            "⚔️ O ranking de **duelos** no Discord e no site agora segue a **temporada atual** do jogo, e quem ainda está na colocação não aparece, igual ao placar do jogo",
            "💬 As mensagens de sequência no chat do Discord agora falam em kills",
        ],
    ),
    (
        "1.24.0",
        "Kiza mais esperta, Árvore de Talentos no site e cores novas",
        [
            "🧠 **Kiza nova:** agora ela **pensa antes de responder**, é mais divertida (sem ficar cringe) e virou a **assistente do servidor de Minecraft**: sabe dos teleportes, clãs, duelos, habilidades, talentos, masmorra, pets e do site",
            "🦊 A Kiza conversa de verdade **com quem é Kitsune** (e com o dono). Para os outros ela responde com as frases de sempre. Isso segura o gasto e deixa a conversa com ela como um mimo do Kitsune",
            "🧹 **Memória recomeçou do zero:** a lista estava cheia de fatos repetidos. Agora, quando ela aprende algo parecido com o que já sabe, **atualiza** em vez de repetir. `/memoria ver` mostra, `/memoria esquecer` apaga",
            "🎨 A Kiza **não desenha mais** (`/rabisco-de-mim` e os desenhos do canal de mídias saíram), para não gastar com imagem",
            "🌳 **Árvore de Talentos no site** (entre com o Discord em **Talentos**): cada nível de habilidade do Minecraft vira ponto de talento, e é lá que se liberam o **VeinMiner**, o **Tree Capitator** e a **colheita em área**, além de bônus para jogar. Tudo chega no jogo sozinho em até um minuto. Ponto só vem de jogar",
            "🏠 **Home de painéis no site:** um lugar só com Talentos, Comunidade ao vivo, Rankings, Mural, Minha conta e como entrar no servidor",
            "📊 **Comunidade ao vivo no site:** quem está jogando agora, rankings (nível, tempo de jogo, duelos, abates e mais), perfis públicos, busca, mural de novidades e enquetes (Kitsune vota pelo site também). Quem prefere pode deixar o perfil privado em Minha conta",
            "🌈 **9 cores novas por nível** no painel de cargos: Pêssego (3), Lavanda (8), Menta (12), Cereja (18), Rubi (25), Aurora (30), Âmbar (35), Galáxia (40) e Nove Caudas (50)",
        ],
    ),
    (
        "1.23.0",
        "Duelos e kills no Discord",
        [
            "⚔️ O seu **ranking de duelos** do Minecraft aparece no `/perfil` (divisão, ELO, vitórias e derrotas) e ganhou placar próprio no canal de placares",
            "🗡️ Novo **placar de abates PvP**: quem mais venceu outros jogadores no mundo. A mesma dupla vale no máximo 3 vezes por hora (combinar morte não sobe ninguém)",
            "😀 **Emojis do servidor no Minecraft:** emoji do Discord chega no jogo como `:nome:` (e vira a imagem quando a equipe gerar a folha de emojis), e `:nome:` escrito no jogo aparece como o emoji de verdade aqui",
            "📈 A **Central da Administração** mostra o TPS do servidor de Minecraft (20 = sem lag)",
            "🛠️ Correções e polimento nos painéis da equipe",
        ],
    ),
    (
        "1.22.0",
        "Permissões da equipe, suspensão preventiva, transparência, honeypot e painel do líder",
        [
            "🔐 **Permissões por cargo** (`/permissoes`, só o Dono): a equipe passa a ter permissões separadas (exilar, suspender, banir, ver auditoria etc.), que o Dono pode conceder ou negar por cargo. Tudo que muda fica registrado",
            "⏸️ **Suspensão preventiva** (`/suspender`, `/reavaliar`): restrição de até 7 dias enquanto um caso é analisado. **Não é declaração de culpa** e precisa ser reavaliada. Sem provas suficientes, não há punição definitiva",
            "📋 **Transparência** (`/transparencia`): a equipe publica explicações de decisões, com histórico de edições e retificações. Dados pessoais e identificadores internos são barrados",
            "🛡️ **Honeypot:** um canal-isca e um detector de spam em vários canais removem (expulsam, sem banir) contas comprometidas que saem postando links. Equipe é imune e a ação fica registrada para análise",
            "🏰 Os líderes de clã ganham um **painel no canal do clã**: resumo, aviso para os membros e canais extras (até 3)",
            "🦊 A **Central da Administração** agora também exila, suspende, bane e libera por botões, com a permissão de cada ação conferida",
        ],
    ),
    (
        "1.21.0",
        "Exílio, ban ligado ao jogo, canal de clã e Central da Administração",
        [
            "🚫 Novo **exílio** (`/exilar`): vale **só no Minecraft**, tem prazo (ex.: `3d`, `12h`) e dá para liberar com `/unban`. No Discord a pessoa **não é banida**: só ganha o cargo-tag **Exilado**. Acabou o prazo, o exílio termina sozinho e a tag sai",
            "🔨 O **banimento** (`/ban`) e o `/vulpus:ban` do jogo agora andam juntos: banir de um lado vale no outro, mesmo sem a conta ligada (pelo nick). Desbanir também. O ban do jogo é uma expulsão repetida a cada entrada",
            "⚖️ **3 avisos válidos** = reincidência: a Kiza avisa a equipe (cabe exílio permanente). Aviso anulado deixa de contar, e a decisão continua sendo da equipe",
            "🏰 Clãs **nível 7+**: o líder cria no jogo o espaço do clã no Discord (cargo de Líder, cargo do clã e uma categoria só deles). Quem entra ou sai do clã é acompanhado sozinho",
            "📜 Toda ação administrativa agora fica numa **auditoria que ninguém consegue editar ou apagar**",
            "🦊 Nova **Central da Administração** (`/central-adm`, só Admin): números do servidor, banidos, auditoria e busca de jogador",
        ],
    ),
    (
        "1.20.0",
        "Kitsune com regras claras, Forja e daily do Procurado",
        [
            "📜 **Regra nova:** quem for **banido com provas** por quebrar as regras **perde o Kitsune, sem direito a revogação nem devolução** do pagamento. O aviso está nas regras, no painel de Kitsune e na tela do PIX, **antes de pagar**",
            "🛡️ A equipe registra a **prova** (anexo ou link) ao banir. Sem prova, o ban continua como antes. Só Admin e Dono conseguem liberar uma exceção, e isso fica no log",
            "🦊 Nova **coleção Kitsune** no Minecraft: armadura, espada, machado, lança, picareta, pá e enxada, **só visuais, com os mesmos números da Netherite** (zero pay-to-win). Obtidas na **Forja Kitsune** com uma peça de Netherite",
            "🎨 **34 cores normais e 16 animadas** para o nome Kitsune, separadas por família para achar rápido",
            "💰 Quem está com **recompensa na cabeça** (Procurado) ganha um bônus pequeno na diária: +10%, +20% ou +30% do prêmio do dia",
            "🔙 O **Voltar** no jogo agora custa **1.000 Caudas**, cobradas só quando o teleporte acontece",
        ],
    ),
    (
        "1.19.0",
        "Boas-vindas no privado e saudade",
        [
            "👋 Quem entra no servidor agora recebe uma **mensagem no privado** com o passo a passo para jogar: onde adicionar o servidor no Minecraft, o IP e a porta, como ligar a conta com `/minecraft vincular` e como usar o aviso **@Chamar para jogar** (escolhido no canal de pings). Vem com botões para abrir o jogo, os pings e o log-in",
            "🦊 A Kiza sente a sua falta: se você ficar **10 dias** sem falar no Discord e sem jogar, ela manda uma mensagem perguntando se está tudo bem. Com **20 dias** manda outra, mais saudosa, e com **30 dias** se despede agradecendo o tempo que você ficou. Se você responder, ela **conversa** com você. Quem pedir para parar nunca mais recebe, e quem voltar zera a contagem",
            "🎮 O servidor de Minecraft agora comporta **10 jogadores** ao mesmo tempo",
        ],
    ),
    (
        "1.18.0",
        "Pings, enquetes e a toca dos Kitsunes",
        [
            "🔔 Novo canal de **pings**: você escolhe quais avisos recebe (avisos, changelog do Discord e do Minecraft, eventos, boas-vindas, chamar para jogar, enquetes, sorteios, lore e bump)",
            "💰 **Cada ping ligado soma no seu daily**: **+10 {moeda} e +10 XP por ping**, no `/daily` do Discord **e** na diária do Minecraft. Os pings **acumulam**, e a equipe pode ajustar os valores em `/ajustes`",
            "🚀 O aviso de **bump** saiu do canal de cargos e agora é um ping. `/pings meus` mostra o que você tem ligado e quanto já rendeu",
            "📊 **Enquetes do servidor**: um canal onde a staff pergunta \"vocês preferem A ou B?\". **Só Kitsunes votam**, dá para trocar o voto, e o resultado fica registrado como **sugestão**. Para a equipe: `/votacao configurar` e `/votacao criar`",
            "🦊 O **Cantinho Kitsune** virou um hub, igual ao menu inicial, com tudo de Kitsune num lugar só: nome e cor, looks, tema do painel, chat e chegada, pets, **LOJA DECORATIVA**, atalho do clã, próxima Era e vantagens. Abra pelo botão **Kitsune** do menu ou por `/kitsune`",
            "🏮 **LOJA DECORATIVA** (só Kitsunes): 34 blocos de enfeite feitos pela Vulpus, comprados com {moeda}. A loja só vende, e o bloco só pode ficar com quem tem o selo",
            "🌸 A **lore da Kiza** ganhou um capítulo novo: a hóspede das pétalas",
            "🧹 Atualizei painéis e textos antigos (infos, comandos, dúvidas e Kitsune). Agora a Kiza **mantém esses painéis sozinha**: quando um texto ou valor muda, ela edita as mensagens do servidor, sem precisar do `/setup`",
        ],
    ),
    (
        "1.17.0",
        "Central de Divulgação",
        [
            "📣 O canal de publicações virou a **Central de Divulgação**: um painel fixo com **Postar vídeo**, **Verificar meus vídeos**, **Regras** e **Recompensas**",
            "🎬 Mande seu vídeo da VULPUS (TikTok, Instagram Reels ou YouTube Shorts): escolha a plataforma, preencha os dados e anexe o arquivo com `/divulgar`. Só você e quem aprova veem o pedido",
            "✅ A equipe aprova, recusa ou pede alterações (o motivo chega por mensagem privada) e **publica à mão** na conta oficial. A Kiza não posta sozinha",
            "⏳ Quando o link da publicação é registrado, começa uma campanha de **30 dias**: em **Verificar meus vídeos** você vê visualizações, meta, progresso, dias que faltam e quando o número foi atualizado",
            "🎁 Vídeo que bate **3.000 visualizações em 30 dias** vale **7 dias de Kitsune que acumulam** com o que você já tem (depois da confirmação da equipe). Só postar não dá prêmio. A meta e a recompensa de cada campanha ficam fixas desde o registro",
            "📊 As visualizações do YouTube Shorts são conferidas sozinhas (com `YOUTUBE_API_KEY`); TikTok e Instagram não têm consulta pública oficial, então a equipe confere e registra à mão, sempre dizendo a origem",
            "🛠️ Para a equipe: `/divulgacao` (painel, registrar publicação, verificar, reavaliar, suspender, recompensas, regras e auditoria) e `/cargo-lista`, que lista os apelidos de quem tem um cargo",
            "🧹 O lembrete a cada 2 dias e a contagem de fidelidade do antigo canal de publicações acabaram",
            "💖 Os agradecimentos de apoio confirmado (Kitsune comprado, doação e meta completa) agora saem em **💖・apoiadores-amo-vcs**. Para a equipe: `/apoio reenviar` reposta lá os últimos apoios",
        ],
    ),
    (
        "1.16.0",
        "Boas-vindas turbinadas",
        [
            "🦊 A mensagem de boas-vindas traz os **primeiros passos**: regras, vincular a conta do jogo e as missões",
            "🌱 Quem entra recebe o cargo **Novato** por alguns dias (ajuste `novato_dias`; 0 desliga). Crie o cargo em `/setup` > Cargos base",
            "🎉 Na primeira vez que alguém vincula a conta, a Kiza avisa no canal de boas-vindas e a galera reage com 🦊",
        ],
    ),
    (
        "1.15.0",
        "Incidentes e denúncias do Minecraft",
        [
            "🚨 As denúncias feitas **dentro do jogo** chegam à equipe num canal privado, com estados (pendente, em análise, concluída) e botões",
            "📜 Toda decisão da equipe fica registrada com a **justificativa**, e quem denunciou recebe um aviso de que o caso foi analisado (sem os detalhes)",
            "🛡️ Alertas de trapaça viram incidentes para a equipe investigar: nada é punido automaticamente",
            "🚫 Há limite de denúncias por hora e a equipe vê tentativas de abuso do sistema",
        ],
    ),
    (
        "1.14.0",
        "Administração da equipe",
        [
            "🛡️ `/administracao setup` (admin) cria as categorias da equipe (**Cantinho STAFF**, **HELPER** e **HEADERS**) com manual, chat, mídias e call, cada uma visível só para os cargos certos, e já posta os manuais",
            "📖 `/administracao manuais` atualiza os manuais da equipe sem duplicar",
            "👑 Dois cargos novos no `/setup`: **Header Staff** e **Header Helper**, os líderes de cada categoria. Eles contam como Staff e Helper, com extras",
            "👥 `/equipe` (Header ou admin) mostra quem está na equipe, quem ligou a conta do jogo e o uso do modo Staff nos últimos 7 dias",
            "🎫 Tíquetes: o Header Staff vê todos, e o Header Helper vê e decide os de **Solicitar rank**",
            "🔗 O cargo do Discord vira o cargo no jogo **sozinho** (com a conta ligada). Admin e dono nunca vêm do Discord",
            "📜 O modo Staff do jogo é registrado: quem entrou, saiu e visitou alguém aparece no log da equipe",
        ],
    ),
    (
        "1.13.0",
        "Engajamento e XP por voz",
        [
            "🎙️ **XP por voz**: quem fica em call agora ganha XP a cada minuto (ajuste `xp_voz`)",
            "👻 **Aviso de inatividade**: toda segunda a Kiza verifica quem sumiu e manda um lembrete carinhoso por DM",
            "⬇️ **Rebaixamento opcional**: se ligado, quem ficar inativo perde o cargo de Membro (ajuste `inatividade_rebaixar`)",
        ],
    ),
    (
        "1.12.1",
        "Barreira contra apps de raid",
        [
            "🛡️ Apps instalados na conta de alguém (que não dá para banir) agora são vigiados: se floodarem, a Kiza **apaga o flood**, dá **timeout em quem usou o app** e avisa a staff nos logs",
        ],
    ),
    (
        "1.12.0",
        "Convide um amigo",
        [
            "🦊 `/convidar` te dá um **link pessoal**: quando quem entrar por ele ficar um tempo na toca, ligar a conta do Minecraft e chegar ao nível 3, vocês dois ganham {moeda}",
            "🏆 `/convites ranking` mostra quem mais trouxe amigos",
            "📊 Canal de **placares** que se atualiza sozinho: mais tempo em call, maior jogada seguida e mais tempo de jogo",
            "🟢 `/online` mostra quem está jogando Minecraft agora",
            "🦊 **Mimos Kitsune** (só estilo, nada de vantagem): a **Toca Kitsune** com chat e sala de voz só sua (`/sala nome`), votações só para Kitsunes e o **mural dos Kitsunes**",
        ],
    ),
    (
        "1.11.0",
        "Apoie a toca por PIX",
        [
            "🦊 Dá para **comprar Kitsune** por PIX com `/kitsune`: R$ 15 por mês, pelo tempo que você escolher (1, 3, 6 ou 12 meses). Pagou, o selo e o cargo chegam sozinhos",
            "💖 `/doar`: ajude a pagar a hospedagem com o valor que quiser, a partir de R$ 5. Tem mural de apoiadores e dá para doar anonimamente",
            "🎯 **Metas** de arrecadação com barra de progresso no canal de doações. A staff cria com `/meta`",
            "🚫 **Boost não dá mais Kitsune**: o selo agora é só por compra, brinde ou tempo limitado",
        ],
    ),
    (
        "1.10.0",
        "Ponte com o servidor",
        [
            "🔗 `/minecraft vincular` e `/minecraft conta`: ligue sua conta do jogo à do Discord (ou use o botão do canal de login)",
            "🔐 Painel de **login** com botões para ligar sua conta (o canal fica só com o painel)",
            "💬 **Ponte de chat**: o que acontece no servidor (mensagens, quem entra e sai, mortes e sequências de abates) aparece aqui (as mensagens saem como se o jogador estivesse falando, com a foto do Discord para os Kitsunes), e o que você escreve no canal vai para o jogo",
            "📖 **Histórico**: clãs que nascem e se despedem, guerras que começam e como terminam",
            "🚪 Painel de **IP e porta** sempre atualizado, com quem está jogando agora",
            "🦊 {moeda} e XP viram **um só** nos dois lugares. Subir de nível ficou mais difícil: cada mensagem rende menos XP",
            "🟢 Um canal mostra quantas pessoas estão jogando agora, atualizado na hora",
            "🦊 O **Kitsune** passa a ser controlado de dentro do jogo: o selo (com ou sem prazo) vira o cargo no Discord sozinho, e o cargo volta ao que o jogo manda se mexerem nele na mão. Staff: `/minecraft kitsune` mostra quem é quem",
            "🌟 Cargo novo: {sugestor}, para quem sugeriu algo útil que foi aprovado ou usado pelo dono",
            "🎙️ **Fidelidade** agora conta o **tempo em call**: para pedir Helper são precisos 48 h (só rende com 2 pessoas ou mais ligadas e sem estar ensurdecido)",
        ],
    ),
    (
        "1.9.0",
        "A Kiza tem humor (e jogos!)",
        [
            "😴 Meu **humor muda**: com sono de madrugada, animada no fim de semana, e emburrada com quem for grosso comigo",
            "🧠 Eu **lembro de você** e às vezes puxo assunto sobre o que você me contou",
            "💬 Também **reajo com emoji** nas suas mensagens, sem responder (parabéns, saudade, kkkk...)",
            "🎮 `/quiz` e `/forca`: jogos de Minecraft que dão {moeda} (com limite por dia)",
            "📋 `/missoes`: 3 missões por dia, com bônus de {moeda} se completar todas",
            "🎨 `/rabisco-de-mim`: eu rabisco você! E nos meus desenhos dá pra votar com ⭐",
            "📚 Agora eu sei explicar regras, {moeda}, ranks, cores e comandos sem inventar",
            "🦊 **Kiza:** \"se eu tô emburrada, é só pedir desculpa. eu perdoo rápido. quase sempre.\"",
        ],
    ),
    (
        "1.8.0",
        "Kiza mais esperta e mais humana",
        [
            "🧠 Voltei a **conversar de verdade**, com um cérebro novo (e sem custo pra toca)",
            "💬 Aprendi **mais de 150 frases novas**: quando eu não tiver a cabeça no lugar, respondo conforme o assunto (comida, sono, Minecraft, tchau, elogio...)",
            "🎨 **Desenhos bem melhores**: agora tenho rosto, orelhas, cauda e jaqueta de verdade (aquela bolinha flutuando acabou)",
            "👨‍👩‍👧 Dá pra pedir desenho com **várias pessoas**: ninguém mais fica em cima do outro, e cada um tem o seu visual",
            "🦊 **Kiza:** \"minha mãe tem nove caudas. eu tenho uma. mas eu tenho estilo.\"",
        ],
    ),
    (
        "1.7.1",
        "Ajustes da Kiza",
        [
            "🎨 O desenho que eu faço sozinha agora sai **a cada 10 dias** (e eu não esqueço quando reinicio)",
            "📸 Se alguém pedir um desenho do Kope, eu só tenho um: o retrato oficial",
            "🦊 **Kiza:** \"o retrato oficial é fiel. não aceito reclamação.\"",
        ],
    ),
    (
        "1.7.0",
        "Figurinhas da Kiza",
        [
            "🃏 `/figurinha abrir`: abra um pacotinho e ganhe uma figurinha (1 **grátis por dia**; depois é só com {moeda})",
            "📒 `/figurinha album`: veja quais você já tem e quais faltam, e `/figurinha ver` para mostrar uma carta",
            "✨ Raridades: ⚪ Comum e 🔵 Rara por enquanto. As Épicas e Lendárias estão vindo",
            "🦊 **Kiza:** \"eu tô numa figurinha dormindo e vocês acharam fofo. eu só tava com sono mesmo.\"",
        ],
    ),
    (
        "1.6.0",
        "A Kiza tem vida própria",
        [
            "🎨 Todo dia eu posto um desenho que eu mesma fiz no canal de mídias (às vezes com a minha mãe, que tem nove caudas!)",
            "📸 De vez em quando eu lembro a galera de postar o servidor nas redes e colar o link nas publicações: cada link vale +1 no seu `/fidelidade`",
            "📖 Todo mês tem um capítulo novo da minha lenda, com os amigos novos que eu fiz na toca",
            "🧠 Fiquei mais esperta: ajudo com Minecraft de verdade e rabisco o que você pedir (`kiza desenha...`)",
            "🦊 **Kiza:** \"pra quem perguntou: sim, eu sou uma raposa de verdade. mentira. sou uma menina com orelha de raposa, "
            "tá? meu desenho na verdade ficou parecendo um gato laranja kkkk\"",
        ],
    ),
    (
        "1.5.0",
        "A Kiza ganhou um cérebro",
        [
            "🧠 **Eu converso de verdade agora!** Me marca, responde uma mensagem minha ou fala meu nome no chat",
            "💭 Eu lembro do que você me conta e entendo o contexto da conversa (sim, eu presto atenção. às vezes.)",
            "🔎 `/memoria ver` mostra o que eu lembro de você e `/memoria esquecer` apaga tudo",
            "😭 **Kiza:** \"GENTE EU CONSIGO FALAR!! sem frase pronta, sem nada, tô tão feliz que vou chorar. "
            "pode me perguntar qualquer coisa... menos 1+1, que isso n é coisa de raposa kkk\"",
        ],
    ),
    (
        "1.4.0",
        "Caminho até Helper",
        [
            "🏅 `/fidelidade`: eu conto seus **bumps**, **boas-vindas**, **denúncias aprovadas** e **publicações** (e pede 1 mês de toca)",
            "🎖️ Tíquete novo **Solicitar rank**: mostra seu quadro e a staff pode te promover a Helper ali mesmo",
            "🚪 Cargo **Porteiro**: a equipe é chamada nas boas-vindas para receber quem chega",
            "🔔 Quem entra ganha uma marcação rapidinha no canal de verificação, para não ficar perdido(a)",
        ],
    ),
    (
        "1.3.0",
        "Bump turbinado",
        [
            "🚀 `/bump` da Kiza: mostra quando dá para bumpar, o prêmio e o ranking, com atalho direto pro DISBOARD",
            "🖼️ Chamada e agradecimento de bump com banner e várias falas novas",
        ],
    ),
    (
        "1.2.0",
        "Ranks, cores e bump",
        [
            "🏆 **Ranks**: 🌱 Filhote, 🦊 Raposinha, 🍂 Raposa Andarilha, 🌙 Raposa Lunar e ✨ Raposa de Nove Caudas",
            "🎁 Subir de nível agora dá {moeda} (nível × 25)",
            "🎨 Cores novas se desbloqueiam com nível: Melancia (5), Nebulosa (10), Moon (15) e Sun (20)",
            "🚀 Lembrete de **/bump**: quem bumpa ganha {moeda} e **1,5x XP por 2h**",
            "🔔 `/bump-avisos` ou o botão no canal de cargos: eu te marco quando o bump voltar",
            "⚡ Kitsunes ganham **2x XP**",
            "🎂 O aniversário agora só pode ser marcado uma vez (errou? tíquete com prova)",
        ],
    ),
    (
        "1.1.0",
        "A toca acordou!",
        [
            "🎨 Painel de cargos novo, com banner e emojis em cada grupo",
            "❓ **Pergunta do dia** no chat, com {moeda} para quem responder",
            "💎 **Pérolas**: mensagens com muitas ⭐ vão para o mural",
            "🎁 **Drops** de {moeda} aparecem no chat. Seja rápido!",
            "🎂 `/aniversario`: parabéns e presente no seu dia",
            "🦊 **Sábado da Raposa**: drops em dobro aos sábados",
            "💬 Agora eu converso: respondo menção, bom dia, boa noite...",
        ],
    ),
]
# Changelog do Minecraft (addon), publicado no mesmo canal do da Kiza pelo botão Changelog do /setup. Mais novo primeiro.
# (chave única, título, texto pronto). O texto NÃO passa por .format (pode ter chaves). Espelha addon/CHANGELOG.md.
CHANGELOG_MC = [
    (
        "mc_2026_12_08_intro_primeiro_passo",
        "🦊 Minecraft · 08/12/2026: a introdução da Kiza espera o seu primeiro passo",
        "🎙️ **Introdução:** a primeira fala da Kiza (e a música de fundo) agora só começam quando você **dá o primeiro passo**. Antes elas disparavam com o jogo ainda carregando e a primeira mensagem se perdia.\n"
        "⏳ Se você ficar parado, a introdução começa sozinha depois de 30 segundos.\n\n"
        "🔄 Saia e entre de novo no servidor para o jogo baixar o pacote atualizado.",
    ),
    (
        "mc_2026_12_02_combate_pocoes_pets",
        "⚔️ Minecraft · 02/12/2026: combate de 30 s, pólvora de Blaze, carinho nos pets e manual de poções",
        "⚔️ **Etiqueta de combate:** bateu em outro jogador ou levou golpe dele? Os dois ficam **em combate por 30 s** (cada golpe reinicia a contagem) e **não dá para teleportar** (casa, spawn, tpa, rtp). A contagem aparece na barra de baixo. Duelos e minijogos ficam de fora, e só vale jogador contra jogador.\n\n"
        "🔥 **Blaze solta pólvora:** quando um **jogador** mata um Blaze, há **40% de chance** de cair 1 pólvora (a staff ajusta a chance).\n\n"
        "🐾 **Carinho nos pets:** toque no **seu** pet para fazer um mimo (corações, ronronar e uma frase). É só enfeite, não muda bônus nenhum. Dá para **desligar** no menu de pets e ele respeita \"Efeitos especiais\".\n\n"
        "📖 **Manual de poções:** novo em **Dúvidas › Poções (manual)**: como começar, qual ingrediente dá cada efeito, poções ruins, mais longa ou mais forte, arremessável e persistente, e dicas.\n\n"
        "🔇 **Silêncio da equipe:** quando alguém é silenciado no jogo, o registro vai para o Discord e o chat do Discord não chega ao jogo para essa pessoa.\n\n"
        "🔄 Se algo parecer igual ao de antes, saia e entre de novo no servidor para o jogo baixar o pacote atualizado.",
    ),
    (
        "mc_2026_11_30_ferramentas_tridentes",
        "🔱 Minecraft · 30/11/2026: ferramentas novas e um tridente para cada tema",
        "🛠️ As **ferramentas dos temas** (machado, picareta, pá e enxada) e as **lanças** foram refeitas, cada uma com a história do seu tema: torii e rosto de raposa (Kitsune), leque e cauda em espiral (Nove Caudas), cristais (Cristal), colcheia e caixa de som (MikuDayo), palhetas e caixa de papelão (Bocchi) e machado barbudo, martelo de guerra e escudo (Cavaleiro KNT).\n\n"
        "🔱 Cada coleção ganhou um **tridente arremessável**: segure o botão de usar e solte para arremessar. Ele **sempre volta** para você. Na Forja Kitsune, um tridente do jogo vira Kitsune ou Booster, como as outras peças.\n\n"
        "✨ A lança passou a usar as poses do tridente do jogo (inclusive a de carregar) e a **briga de textura** (partes que piscavam) foi corrigida em todas as armas e armaduras.\n\n"
        "🔄 Se algo parecer igual ao de antes, saia e entre de novo no servidor para o jogo baixar o pacote atualizado.",
    ),
    (
        "mc_2026_11_27_criativo_pastas",
        "📁 Minecraft · 27/11/2026: inventário criativo organizado em pastas",
        "📁 Quem usa o **modo criativo** agora encontra os itens da VULPUS em **pastas que abrem e fecham (\"+\")**, cada uma com seu ícone: Luz e Lanternas, Estátuas e Enfeites, Mobília, Jardim e Tapetes, Molduras e Plataformas; uma pasta por coleção de equipamento (Kitsune, Nove Caudas, Cristal Booster, Bocchi, Cavaleiro KNT e MikuDayo); e Discos Musicais, Utilitários e Máquinas do Arcade.\n\n"
        "🔄 Se as pastas não aparecerem na primeira vez, saia e entre de novo no servidor para o jogo baixar o pacote atualizado.",
    ),
    (
        "mc_2026_11_27_exclusivos",
        "🔒 Minecraft · 27/11/2026: equipamento de Kitsune e de Booster só para quem tem direito",
        "🔒 A **coleção Kitsune** e o **Nove Caudas** agora são só de quem tem o **selo Kitsune**, e as armaduras e armas de **Booster** (Cristal, MikuDayo, Bocchi, Cavaleiro KNT) só de quem é **Booster**.\n\n"
        "♻️ Quem estiver usando, segurando ou guardando uma dessas peças sem ter o direito (inclusive se o selo ou o boost acabar) vê a peça **voltar a ser Netherite**, com a mesma durabilidade e os mesmos encantamentos. A conferência é automática e inclui a armadura vestida e a mão esquerda.\n\n"
        "🔨 A **Forja Kitsune** também passou a exigir o selo Kitsune.",
    ),
    (
        "mc_2026_11_27_cela_novato",
        "⛓ Minecraft · 27/11/2026: a cela do novato e atalhos novos da equipe",
        "⛓ Quem chega agora na Vulpus vê o **Menu do Vulpus virar um painel de missões** em tema de prisão, e o **portal de saída fica fechado** até cumprir o básico: abrir o menu, resgatar a diária, marcar a casa, usar o **/esq**, jogar um jogo da **Feira**, entrar num clã e entrar na **Masmorra**. Cada missão rende **100 Caudas**.\n\n"
        "⏭️ Tem o botão **Pular tutorial** (com confirmação): abre a cela na hora, mas **sem as Caudas**. Quem já joga não passa por isso.\n\n"
        "🎵 Na **jukebox do lobby**, a música agora é cortada ao sair do raio e a Introdução também corta qualquer música que sobrou.",
    ),
    (
        "mc_2026_11_26_jukebox_lobby_volume",
        "🎵 Minecraft · 26/11/2026: música do lobby com volume igual em todo canto",
        "🎧 Na **jukebox do lobby**, a música agora toca **no mesmo volume e sem direção** para todo mundo dentro do raio: virar, andar ou se afastar não deixa mais o som baixo ou só de um lado. É um volume confortável, de fundo, e a música começa quando você entra no raio e para quando sai.\n\n"
        "📦 As jukeboxes comuns (fora do modo lobby) continuam tocando de um ponto, com som que enfraquece com a distância.",
    ),
    (
        "mc_2026_11_26_introducao",
        "🎬 Minecraft · 26/11/2026: a Introdução ficou mais gostosa",
        "🎵 Quem entra pela primeira vez na Vulpus agora ouve **música de fundo** durante a introdução, num volume confortável por baixo da voz da Kiza.\n\n"
        "🗣️ A Kiza fala com um **respiro maior** entre as frases, e as dicas ficaram na ordem certa (primeiro o aviso do procurado, por último as regras).\n\n"
        "🌫️ Uma **neblina** fechada esconde o que fica além das paredes, sem atrapalhar a visão de perto, e a música entra devagar e baixinha.",
    ),
    (
        "mc_2026_11_26_intro_menu_dono",
        "🎬 Minecraft · 26/11/2026: menu da Introdução e Testar definitivo (Dono)",
        "🧭 No **Painel de Dono**, a **Introdução** ganhou um menu com botões: ir e voltar, marcar o **Ponto 1**, o **Ponto 2** e a **Saída** como **círculo** (onde você está, com raio) ou como **caixa de dois cantos** (ou digitando `x y z` e `x2 y2 z2`), ir até a zona, apagar, testar, ligar e ver a situação.\n\n"
        "🧪 O botão **Testar definitivo** faz o Dono viver a introdução **como um jogador novo de verdade**: teletransporte, modo aventura, comandos bloqueados, música, falas e saída para o spawn. Nada é gravado nem entregue. Para parar: `/vulpus:intro parar`.",
    ),
    (
        "mc_2026_11_26_obras_reparo",
        "🧱 Minecraft · 26/11/2026: as obras refazem sozinhas o que não carregou",
        "🧱 Nas obras grandes (a **masmorra** e a montanha), quando um trecho do mundo não estava carregado, os blocos dele ficavam de fora. Agora a obra **anota o que faltou e refaz no fim**, trecho por trecho (se preciso, leva quem está construindo até lá), e avisa o que ainda sobrar.\n\n"
        "⚔️ Para a masmorra que já está pronta, o Dono usa **Refazer a masmorra** (Menu da equipe › Obras): ele devolve o terreno guardado e constrói os **6 andares no mesmo lugar**, agora com o reparo ligado.",
    ),
    (
        "mc_2026_11_26_menu_end",
        "🗼 Minecraft · 26/11/2026: menu do End e oficina da torre (equipe)",
        "🗼 Menu da equipe › **End: torres, dragão e armadura** junta tudo do End num lugar só. O **Dono** gera uma **oficina grande** (41x41 de base, 110 de altura, com contorno em partículas) com uma torre padrão, **edita à vontade** e **salva a nova**; depois **coloca nas 10 posições** e liga o reparo.\n\n"
        "🪨 Onde a torre tem ar, a **pedra do End do chão fica**: a torre se enterra em vez de abrir buraco.\n\n"
        "🏆 Também tem a lista de **Matadores de Dragões** e a **Armadura do Dragão** (como funciona, e o Dono pega escamas, a Forja e o conjunto para testar).",
    ),
    (
        "mc_2026_11_26_folego_do_fim",
        "🐉 Minecraft · 26/11/2026: Fôlego do Fim na Armadura do Dragão",
        "🛡️ O conjunto completo da **Armadura do Dragão** ganhou o **Fôlego do Fim**: no **End**, o **sopro do dragão** e os golpes de **Endermen e Endermites** são devolvidos logo depois de levados. Junto com a Rede do Vazio e a Queda do Dragão, o conjunto fica completo.\n\n"
        "⚠️ Não vale em duelo nem minijogo, e um golpe que mataria na hora não é evitado.\n\n"
        "🗼 A equipe também ganhou um jeito novo de desenhar as torres do End, com a pedra do End do chão sempre preservada.",
    ),
    (
        "mc_2026_11_26_painel_lateral",
        "📟 Minecraft · 26/11/2026: botão sol e lua para esconder o placar",
        "🌞 **Botão do placar:** no canto de cima, à direita, do placar da tela agora tem um botão quadrado. **Sol** = placar à mostra, **lua** = escondido. **Toque duas vezes** para alternar: o Minecraft só seleciona um botão da tela de jogo no primeiro toque (vale para qualquer botão nessa tela).\n\n"
        "⌨️ Se preferir, o botão **Ocultar painel** do chat (um toque só) e o comando `/vulpus:hud` continuam funcionando.\n\n"
        "🎮 O placar passou para o canto de cima, à direita, para o botão ficar sempre no canto dele.",
    ),
    (
        "mc_2026_11_25_staff_mute_inv_farms",
        "🛡️ Minecraft · 25/11/2026: ferramentas novas para a equipe",
        "🔇 **Silenciar (mute):** a equipe silencia alguém no chat **com prazo e motivo** (`/vulpus:silenciar nick 30m motivo`). Vale offline e depois de reiniciar, e nada vai ao Discord.\n\n"
        "🎒 **Ver inventário:** a equipe consulta o inventário de quem está online, **só leitura**, e cada consulta fica no registro.\n\n"
        "🐄 **Detector de farms** e 🚨 **modo emergência** no painel de Desempenho: acha onde há bicho ou item demais e, se o TPS cair por um tempo, para o nascimento de bichos e limpa o chão até o servidor respirar.",
    ),
    (
        "mc_2026_11_25_emoji_nome",
        "😺 Minecraft · 25/11/2026: emoji antes do nome e emojis redesenhados",
        "😺 Quem tem o selo **Kitsune** agora escolhe um **emoji para ficar antes do nome**, no chat, sobre a cabeça e no placar (ex.: 🐱 Kope). É em **Menu → Visual Kitsune → Emoji do nome**.\n\n"
        "🎨 Os emojis do teclado foram **redesenhados em pixel art**: as carinhas ganharam olhos e bocas desenhados à mão (sem mistura nem derretimento) e os outros emojis têm contorno e cores limpas.",
    ),
    (
        "mc_2026_11_25_painel_emojis",
        "😀 Minecraft · 25/11/2026: painel de emojis novo para o celular",
        "📱 O painel de emojis foi **refeito para o celular**: ficou **compacto** (5 colunas por 4 linhas), abre no **canto de cima** (longe do teclado) e organiza tudo em **categorias**: carinhas, gestos, corações, bichos, comida, jogos e os emojis do servidor, com páginas numeradas pequenas.\n\n"
        "👆 O toque foi arrumado: **um toque, um emoji** (antes podia sair dois), e o botão não fica mais preso apertado depois de soltar o dedo.\n\n"
        "🎨 Os **237 emojis do teclado** foram redesenhados em **pixel art** no estilo dos glyphs do jogo, e as **71 carinhas** foram montadas peça por peça (olhos, sobrancelhas e boca de cada expressão), sem mistura nem derretimento. O botão **Painel** dentro do painel esconde e mostra o placar do lado.",
    ),
    (
        "mc_2026_11_23_musicas_e_botoes",
        "🎵 Minecraft · 23/11/2026: 6 músicas novas e botões do chat e do painel arrumados",
        "🎵 A Jukebox ganhou **6 músicas novas**: os guardiões dos **andares 4, 5 e 6** da masmorra deixam **Brisa Tímida**, **Última Dança** e **Pedido de Ônix**. **Flor Rasa**, **Dama de Cristal** e **Baka Neon** são discos de evento.\n\n"
        "😀 **Botão de emojis:** arrumamos o toque que mandava dois emojis de uma vez. O painel de emojis também tem agora o botão **Ocultar painel**.\n\n"
        "📟 **Painel do lado:** o botãozinho do canto passou a esconder e mostrar o painel de verdade. No PC, use **Ocultar painel** no painel de emojis do chat (ou `/vulpus:hud`).",
    ),
    (
        "mc_2026_11_23_jukebox_lobby",
        "🎶 Minecraft · 23/11/2026: Jukebox no modo lobby",
        "🎶 A **Jukebox Vulpus** ganhou o **modo lobby**: ligada pelo dono, ela toca **todas as músicas em loop**, sozinha, quando há gente por perto. Quem não é o dono só vê o que está tocando. Dá para escolher o alcance (perto, normal ou longe) e o modo aleatório.",
    ),
    (
        "mc_2026_11_23_servidor_1_26_66_1",
        "🔧 Minecraft · 23/11/2026: servidor atualizado para a 1.26.66.1",
        "🔧 O servidor foi atualizado para a versão **1.26.66.1** do Minecraft Bedrock. Se o jogo pedir, atualize o seu também.\n\n"
        "✅ O pacote da Vulpus foi conferido contra essa versão (manifestos, scripts e registro do jogo) e reiniciado junto. Se você notar algo estranho depois da atualização (item sem textura, som faltando, comando que não responde), conte no canal de suporte com o horário e o que estava fazendo.",
    ),
    (
        "mc_2026_11_23_discos_knt",
        "🎵 Minecraft · 23/11/2026: discos musicais, Cavaleiros KNT e o inventário criativo organizado",
        "🎵 **3 discos musicais da Vulpus:** **Laço de Âmbar**, **Ecos da Cidade** e **Canto das Águas**. Elas tocam na **Jukebox Vulpus**, a vitrola de 2 blocos de altura, com **fila, playlists e favoritas** (os discos do jogo continuam como sempre foram). Cada **guardião dos andares 1, 2 e 3 da masmorra** deixa o disco do seu andar para quem participou da luta, **uma vez por pessoa**. Inventário cheio? O disco fica guardado e chega quando abrir espaço. **Segure o disco e abra a Jukebox para inseri-lo (uso único):** a música fica liberada para você em **qualquer** jukebox. Veja a coleção com `/vulpus:discos`. A Jukebox se **fabrica** na mesa de trabalho (jukebox comum, 2 barras de ouro, glowstone, redstone e tábuas).\n\n"
        "⚔️ **Cavaleiros KNT:** armadura e ferramentas (espada, picareta, machado, pá, enxada e lança) do tema Cavaleiro, com a bandeira do clã de **sol dourado** sobre azul-marinho. É do Booster, como Cristal, MikuDayo e Bocchi: só a aparência muda, o poder é o da Netherite. Na Forja Kitsune, aba Booster.\n\n"
        "🗂️ **Inventário criativo:** os itens da Vulpus agora ficam em grupos: Armaduras, Ferramentas, Armas, Discos Musicais, Decoração e Utilitários.",
    ),
    (
        "mc_2026_11_23_torres_end",
        "🗼 Minecraft · 23/11/2026: as torres do End agora são nossas",
        "🗼 As **10 torres do End** foram redesenhadas pela equipe: todas iguais, com o cristal no topo. Quando a luta com o **Ender Dragon** recomeça com os 4 cristais, as torres **voltam sozinhas**, e o dragão não as deixa destruídas por muito tempo.\n\n"
        "💎 Quebrar o cristal durante a luta continua valendo: ele só volta quando uma luta nova começa.\n\n"
        "🛠️ Equipe: `/vulpus:torres` (canto1, canto2, salvar, colocar, ligar, desligar, status, centros).",
    ),
    (
        "mc_2026_11_23_dungeon_fim_armadura",
        "🐉 Minecraft · 23/11/2026: a Dungeon do Fim e a Armadura do Dragão",
        "🐉 Quem **matar o Ender Dragon** ganha o título **Matador de Dragões** e abre o **andar 6 da masmorra, O Fim**: salas de pedra do End e obsidiana, inimigos novos e o chefe **Ninho do Herdeiro**. Ele deixa **Escamas do Dragão**.\n\n"
        "🛡️ Com **15 escamas** (capacete 3, peitoral 5, calças 4, botas 3) a **Forja do Dragão** transforma a sua peça de Netherite na **Armadura do Dragão**: ela **mantém encantamentos, nome e durabilidade**, é **só sua** (não dá para soltar, guardar ou trocar) e dá **poderes de exploração** com o conjunto completo.\n\n"
        "🌌 **Rede do Vazio** (só no End): cair no vazio não mata, você flutua por alguns segundos. **Queda do Dragão:** queda lenta quando cai rápido. Nenhum poder vale em duelo ou minijogo, e a armadura é **só visual e de exploração**, sem vantagem em combate.",
    ),
    (
        "mc_2026_11_23_masmorras",
        "⚔️ Minecraft · 23/11/2026: masmorras maiores e chefes mais espertos",
        "🏰 As salas ficaram **bem maiores** (entrada, arena do chefe e corredores), com **arenas desenhadas**, paredes mais naturais e portais que **seguram um instante** para você não voltar sem querer.\n\n"
        "💥 Chefes e inimigos têm **golpes que mexem no chão**: anéis que sobem (pule!), muralhas que avançam, colunas sob os pés e espinhos. Todos **avisam antes** e dá para desviar. Depois de um golpe forte o chefe fica **exposto** e leva mais dano, e na última fase ele entra em **fúria**.\n\n"
        "🏅 **9 títulos novos** (Quebrou a Toca, Fim de Festa, General Sem Exército, Acordou do Sonho, Coração das Nove Caudas, Intocável, Relâmpago da Masmorra, Mestre dos Cinco Selos e Caçador de Sombras). Os guardiões derrubados aparecem no Discord.",
    ),
    (
        "mc_2026_11_23_armas_lag",
        "🗡️ Minecraft · 23/11/2026: lança e machado no lugar, e menos lag na feira",
        "🗡️ O **machado e a enxada** das armas Kitsune, Nove Caudas, Cristal, MikuDayo e Bocchi estavam com o gume para trás: agora apontam para a frente. A **lança** passou a **apontar e avançar no golpe**, com o som de acerto, como a lança do jogo.\n\n"
        "🚀 **Menos lag no lobby e na feira:** os modelos de bichos, balões e decorações ficaram mais leves e deixam de ser desenhados quando estão muito longe. Nada mudou no visual de perto.",
    ),
    (
        "mc_2026_11_10_fornalha_carne_podre_molduras",
        "🔥 Minecraft · 10/11/2026: Fornalha do Nether, carne podre útil e molduras mais seguras",
        "🔥 A **Fornalha do Nether** chegou! Receita: **pedregulho** no topo e nos lados e **3 rochas do Nether** embaixo. Acenda com o **isqueiro** e ela **nunca mais apaga**: não gasta combustível e funde **2× mais rápido** que a fornalha comum. O preço é o risco: encostar nela machuca, igualzinho a um cacto. Toque nela para abrir o menu: escolha o item e a quantidade, o que está fundindo fica guardado na fornalha e você volta depois para **Coletar** (quebrar a fornalha devolve tudo).\n\n"
        "🥩 **Carne podre agora serve para algo:** ela vira **couro** na fornalha, no defumador, na fogueira e na Fornalha do Nether, e **4 carnes podres** viram **1 pó de osso** na bancada.\n\n"
        "🖼️ **Molduras de verdade:** as molduras da loja agora são a moldura do próprio jogo, com a borda no tema da sua bandeira por cima. O item aparece do jeito certo, gira ao clicar, funciona com funil e comparador e não some mais (acabou o problema das espadas). A **Moldura Invisível** é só o item, sem a madeira. As molduras antigas viram as novas quando você clica nelas, e o que estava dentro cai no chão. A moldura brilhante comum do jogo também fica invisível.",
    ),
    (
        "mc_2026_11_06_arcade_skybound",
        "🕹️ Minecraft · 06/11/2026: chegou o Arcade e o Skybound",
        "🕹️ Um **portal no spawn** leva ao **Arcade**: um salão de fliperama em penumbra com três máquinas. A do **Skybound** já está ligada (Backrooms e The Hunter estão dormindo, em breve).\n\n"
        "☁️ No **Skybound** você ganha uma **ilha pessoal** flutuando no céu, com casinha, jardim e o Núcleo Celeste adormecido. Só você constrói nela; visitas só olham, e você decide quando abrir. Dá para visitar amigos pelo arco amarelo da Praça. Cair no vazio não machuca: o vento te traz de volta.\n\n"
        "✨ A Kiza guia o primeiro passeio. Menu do Skybound: `/vulpus:skybound`.",
    ),
    (
        "mc_2026_11_06_molduras_blocos",
        "🖼️ Minecraft · 06/11/2026: molduras viraram blocos de verdade",
        "🖼️ As **molduras** (invisível, Kitsune e Booster) deixaram de ser bichinhos e agora são **blocos**: colocam e quebram como bloco, aparecem com o contorno de bloco, dá para pegar com o botão do meio e elas soltam a si mesmas e o item de dentro.\n\n"
        "📌 Prendem na **parede, no chão e no teto**. Com um item na mão, clique para pôr (ou trocar). De mão vazia, clique para **girar o item** (45° por clique); agachado e de mão vazia, tira o item. Agachado com um bloco na mão, constrói normalmente do lado.\n\n"
        "♻️ As molduras que já estavam no mundo viram bloco sozinhas, com o item dentro. Também arrumamos os emojis do chat (abas do painel com o desenho certo e mensagem só de emojis do painel não é mais barrada) e o botão que esconde o painel lateral, que agora esconde de verdade.",
    ),
    (
        "mc_2026_11_06_boosters",
        "💖 Minecraft · 06/11/2026: vantagens para Server Boosters",
        "💖 Quem impulsiona o servidor do Discord ganha, no jogo, só coisas de estilo e conforto (nada de vantagem em combate ou na economia):\n\n"
        "✦ **Selo** ao lado do nome no chat.\n\n"
        "🏠 **+2 casas** além do limite normal.\n\n"
        "✨ **Entrada com brilho** ao aparecer no servidor.\n\n"
        "🖼️ **Moldura Booster**, borda rosa exclusiva na loja decorativa.\n\n"
        "🎨 **Cantinho Booster** (`/vulpus:booster` ou Ajustes): 2 cores de nome e 2 de clã animadas (sem nível), **bandeira Booster** do clã, mensagem do chat em **branco rosado** e a sua **frase de chegada** (use {user} para o seu nome).\n\nAs vantagens ligam sozinhas quando o jogo sincroniza com o Discord (conta vinculada).",
    ),
    (
        "mc_2026_11_06_emojis_e_painel",
        "😀 Minecraft · 06/11/2026: emojis do teclado, tamanho certo e botão do painel lateral",
        "😀 **Emojis do teclado** (os mais usados: carinhas, gestos, corações, bichos, comidas e objetos) agora aparecem no chat do jogo. Escreva com o teclado do celular ou toque no **botão de emojis** do chat; o que você manda chega no Discord como emoji normal.\n\n"
        "🔎 **Tamanho certo:** os emojis (do servidor também) ficaram do tamanho certo e mais nítidos (corrigido o tamanho gigante que apareceu no PC e no celular).\n\n"
        "👆 **Painel lateral:** no canto da tela tem um botãozinho para **esconder e mostrar o painel do lado** na hora, sem comando e sem atrapalhar o jogo (o botão foi corrigido e agora fica no canto). O `/vulpus:hud` continua desligando de vez.",
    ),
    (
        "mc_2026_11_06_molduras_e_praca",
        "🖼️ Minecraft · 06/11/2026: Moldura Invisível, molduras Kitsune e a linha da praça",
        "🖼️ **Moldura Invisível** (para todos): receita com 1 moldura + 1 painel de vidro. Prende na parede; com item dentro só o item aparece, e vazia mostra um contorno fraquinho para achar. "
        "Clique com um item para pôr (se já tem, troca), de mão vazia para tirar, e bata para recolher tudo. Respeita bases de clã.\n\n"
        "✨ **Molduras Kitsune** (loja decorativa, só Kitsune): 12 bordas, uma para cada tema de bandeira (Nove Caudas, Sakura, Lunar, Espírito, Brasa, Aurora, Estelar, Sombra, Ditadora, Amanhecer, Maré e Nevasca). "
        "Algumas pedem conquista para comprar: **Sombra** (Procurado), **Brasa** (Muito Procurado), **Estelar** (Cabeça Lendária) e **Ditadora** (Raposinha Esperta).\n\n"
        "🪑 **Linha da praça** (loja decorativa): **Banco de Praça** (grande, de ponta a ponta do bloco e dá para sentar), **Poste de Praça** (ilumina), **Jardineira** e **Mesa de Piquenique**.",
    ),
    (
        "mc_2026_11_06_fim_dos_eventos",
        "🍂 Minecraft · 06/11/2026: fim dos eventos de Halloween e de Finados",
        "🎃 **O Último Outono de Hollow** e 🕯️ **Ecos dos Ausentes** já passaram e saíram do servidor: o diário do Hollow, a dimensão dos Ecos, as criaturas, "
        "a Armadura dos Ausentes e os Fragmentos de Alma deixam de existir. As conquistas que vocês ganharam nos eventos continuam no perfil.\n\n"
        "🪄 A **varinha** que levitava blocos e pessoas ficou, agora como ferramenta da administração (só Admin e Dono usam).",
    ),
    (
        "mc_2026_11_04_correcao_kills_duelos",
        "🛠️ Minecraft · 04/11/2026: correções no placar de kills e nos duelos",
        "🗡️ **Placar de kills:** morreu de queda, lava, fogo ou void até 10 s depois de apanhar de alguém? Agora a kill é de quem bateu por último (antes não contava para ninguém). "
        "Flecha continua valendo para quem atirou.\n\n"
        "🔗 **Os mesmos números em todo lugar:** o placar de kills e o ranking de duelos do Discord, do `/perfil` e do site agora são uma cópia do placar do jogo, atualizada a cada 30 segundos. "
        "Antes o Discord contava do jeito dele e não batia.\n\n"
        "⚔️ **Duelos:** as 10 arenas estão construídas; o golpe final conta a armadura; a armadura do kit é conferida no começo da luta; os dois começam com a vida cheia.",
    ),
    (
        "mc_2026_11_03_arvore_de_talentos",
        "🌳 Minecraft · 03/11/2026: Árvore de Talentos (no site), duelos consertados e bônus de habilidade",
        "🌳 **Árvore de Talentos:** cada nível de habilidade (Mineração, Lenhador, Fazendeiro, Combate e PvP) dá **1 ponto de talento** (o nível 10 dá 2). "
        "Os pontos se gastam **só no site** (Home › **Árvore de Talentos**, entrando com o Discord) e chegam no jogo sozinhos em até um minuto.\n\n"
        "⚠️ **Mudou:** o **VeinMiner**, o **Tree Capitator** e a **colheita em área** agora se **liberam na árvore** (2 pontos cada). O nível da habilidade continua aumentando o tamanho deles. "
        "Quem já tinha nível 2 já tem pontos sobrando para liberar na hora.\n\n"
        "✨ **Bônus para escolher** (5 ramos: Mineração, Lenhador, Fazendeiro, Combate e Toca): mais pontos de habilidade, **Pepita da Sorte** (minério extra), veio e árvore maiores, **Replantio** (a muda volta sozinha), "
        "**Colheita Farta**, **Adubo Natural**, **Foice Larga** (colheita 7x7), mais XP de monstro, **Couro Grosso** (perde menos ao morrer), **Ritmo** (Pressa ao minerar ou cortar rápido), "
        "**Fôlego de Caçador**, **Embalo** (ações seguidas dão mais pontos), **Primeiro Raio do Dia** (os primeiros pontos do dia valem em dobro) e **Raposa Sábia**.\n"
        "A árvore inteira custa bem mais do que dá para juntar: escolha com carinho. **Redistribuir** é grátis uma vez a cada 7 dias. Nenhum talento dá vantagem em PvP e nada se compra.\n\n"
        "⚔️ **Duelos consertados:** a montagem das arenas não trava mais (cada arena vale assim que fica pronta). O golpe final agora conta a armadura: "
        "antes o duelo acabava cedo demais, como se ninguém estivesse de armadura. A armadura do kit é conferida no começo da luta e os dois começam com a vida cheia.",
    ),
    (
        "mc_2026_11_03_duelos_v2_habilidades",
        "⚔️ Minecraft · 03/11/2026: Duelos 2.0, Pontos de Habilidade e placar de kills",
        "⚔️ **Duelos 2.0** (Atividades › Duelos):\n"
        "• **Uma fila rankeada só**: ninguém precisa escolher o mesmo kit para se achar. O kit é sorteado entre os que nenhum dos dois **vetou** (cada um veta 1).\n"
        "• **5 arenas novas** com cenário (Coliseu Vulpino, Templo Kitsune, Ruínas da Floresta, Forja do Nether e Pico Gelado), **10 duelos ao mesmo tempo**.\n"
        "• **6 kits** com prévia: Clássico, Diamante, Machado, Arqueiro, Maça e vento, e Lança.\n"
        "• **Colocação** (5 partidas), divisões com subdivisões (Bronze III a Diamante I) e **Nove Caudas**, **temporadas**, ranking e placar no lobby.\n"
        "• **Desafie** alguém pelo nome, peça **revanche**, **assista** duelos e **visite** as arenas.\n"
        "• Tela de VS, vida do oponente na tela e resumo da luta (dano, golpes, maçãs). Sair ou desistir no rankeado tira ELO extra.\n\n"
        "⭐ **Pontos de Habilidade** (Atividades › Habilidades): Mineração, Lenhador, Fazendeiro, Combate e PvP sobem com o que você faz (e morrer tira um pouco). "
        "Benefícios, sempre **agachado** com a ferramenta certa: **VeinMiner** (picareta quebra o veio todo), **Tree Capitator** (machado derruba a árvore; casas de tronco nunca caem), "
        "**colheita em área** (enxada colhe e replanta), XP extra contra monstros e títulos de PvP. Fortuna e Toque de Seda valem; dá para desligar cada benefício.\n\n"
        "🗡️ **Placar de kills** (Atividades): quem mais venceu outros jogadores no mundo. Também no Discord.\n\n"
        "😀 **Emojis do Discord no chat:** escreva `:nome:` de um emoji do servidor e ele aparece no Discord; o que vem de lá chega como `:nome:` (e como imagem quando a folha de emojis for gerada).\n"
        "📈 A equipe ganhou um painel de **desempenho** (TPS real, o que mais pesa no mundo e limpeza de itens soltos com aviso), para atacar o lag pela causa.\n\n"
        "🐞 **Correção:** no Bedwars (e nos outros minigames e duelos) quem era do mesmo clã não conseguia bater no colega. O fogo amigo de clã agora vale só no mundo.",
    ),
    (
        "mc_2026_10_31_colecao_kitsune_forja",
        "🦊 Minecraft · 31/10/2026: coleção KITSUNE, Forja Kitsune e novidades",
        "🦊 Chegou a **coleção Kitsune**: capacete, peitoral, calças, botas, espada, machado, lança, picareta, pá e enxada com visual de armadura de samurai (preto grafite, vermelho escuro, branco perolado e prata envelhecida).\n\n"
        "**Zero pay-to-win:** a coleção é só visual. Cada peça tem a mesma proteção, dano, durabilidade e encantamentos da sua Netherite.\n\n"
        "🔨 **Forja Kitsune:** com uma peça de Netherite no inventário, clique na Forja, escolha a peça e confirme. Sem custo em Caudas, mantendo encantamentos, durabilidade e nome. A troca não tem volta.\n\n"
        "💰 Quem está **Procurado** (recompensa na cabeça) ganha +10%, +20% ou +30% na diária.\n"
        "🔙 O **Voltar** agora custa **1.000 Caudas** (só cobrado quando o teleporte acontece).\n"
        "📜 Quem for **banido com provas** perde o Kitsune, sem revogação nem devolução. Está nas regras.",
    ),
    (
        "mc_2026_10_30_estilos_de_cor_kitsune",
        "🎨 Minecraft · 30/10/2026: muito mais estilos de cor para os Kitsunes",
        "🎨 O selo Kitsune ganhou **34 estilos de cor normais** e **16 animados** para o nome, o chat e a tag do clã (os animados são só para o nome). Chegaram Noite estrelada, Eclipse, Girassol, Melancia, Lavanda, Pêssego, Névoa e mais, e os animados Poção mágica, Fogos de artifício, Batida de coração, Nevasca, Estrela cadente, Borboleta e outros.\n\n"
        "• No menu de cor, **normais** e **animados** ficam separados, cada um em famílias (Céu e noite, Fogo e terra, Água e gelo, Flores e natureza, Doces e pastéis, Magia e energia) para achar rápido\n"
        "• **Neon tropical** (antiga Aurora), **Outono**, **Gelo** e **Gosma tóxica** mudaram um pouco de cor para não ficarem parecidos com outros\n\n"
        "🎮 E o servidor agora comporta **10 jogadores** ao mesmo tempo!",
    ),
    (
        "mc_2026_10_30_loja_decorativa_e_cantinho_kitsune",
        "🏮 Minecraft · 30/10/2026: LOJA DECORATIVA e Cantinho Kitsune novo",
        "🦊 Chegou a **LOJA DECORATIVA** para os Kitsunes! No **Cantinho Kitsune** (botão **Kitsune** no canto do menu, ou `/cantinho`) "
        "tem **34 blocos de enfeite** feitos pela Vulpus: torii, lanternas de papel e de pedra, bonsai de sakura, estátua da kitsune, "
        "jardim zen, mesa de chá, tatames, tapetes e mais. Cada bloco aparece com a imagem, o nome e o valor embaixo.\n\n"
        "• A loja **só vende** (não compra de volta) e os blocos não dão nenhuma vantagem no jogo\n"
        "• Dá para **sentar** no banco de jardim, nas almofadas, nos tatames e nos tapetes: clique com a mão e **agache** para levantar\n"
        "• O bloco só pode ficar com **Kitsune**: se passar para outra pessoa, ele some do inventário dela com o aviso \"Apenas Kitsunes podem ter esse item\"\n"
        "• O Cantinho Kitsune agora é um **hub** com tudo reunido: nome e cor, looks, tema do painel, chat e chegada, pets, clã, próxima Era e vantagens\n\n"
        "🔔 E mais: no Discord tem o canal de **pings**. **Cada ping ligado soma +10 Caudas e +10 XP** na sua diária do Minecraft e no `/daily` do Discord, e os pings acumulam!",
    ),
    (
        "mc_2026_10_30_mao_esquerda_estilo_java_em_",
        "🦊 Minecraft · 30/10/2026: Mão esquerda estilo Java (em testes)",
        "🦊 Agora dá para ter uma **mão esquerda** como no Java, para colocar luz sem trocar de ferramenta:\n\n• Segure uma **tocha, lanterna ou bloco de iluminação** (pedra luminosa, lanterna do mar, luz de cogumelo, rã luminosa) e digite **/esq**: a pilha vai para a mão esquerda.\n• Com a **mão vazia, picareta ou espada**, clique num bloco: um item da esquerda é colocado. Em caixas, portas e botões, **agache** para colocar em vez de abrir.\n• **/esq** com a mão vazia traz a pilha de volta; segurando outro item, ele troca com o que está na esquerda.\n• O item **aparece na sua mão esquerda**, e tochas, lanternas e blocos de iluminação, na mão direita ou na esquerda, **iluminam em volta de você** (a luz sai quando você larga o item, anda ou sai do jogo, e nunca troca um bloco).\n• Não funciona em terreno protegido, no lobby nem nos minijogos.\n\nPara ligar: **Menu > Ajustes > Mão esquerda e luz na mão** ou `/vulpus:maoesq` (o `/esq` já liga sozinho). Vem **desligada** por padrão, por ser um teste, e por enquanto só aceita itens de iluminação.",
    ),
    (
        "mc_2026_10_29_chegada_de_quem_e_novo",
        "🦊 Minecraft · 29/10/2026: Chegada de quem é novo",
        "🦊 Quem entra pela **primeira vez** na VULPUS agora tem uma recepção de verdade:\n\n• **Cena de chegada:** a tela clareia em laranja, chamas e faíscas giram em volta e a raposa faz sua festa.\n• **Aviso no chat:** o servidor todo vê \"Fulano chegou pela primeira vez na toca!\". Os **3 primeiros** que derem as boas-vindas no chat ganham **5 Caudas** (até 3 cumprimentos por dia cada, e só vale para quem joga há mais de 1 dia).\n• **Kit de começo:** pão, tochas e ferramentas de pedra, uma vez só.\n\n💬 No Discord: a mensagem de boas-vindas ganhou os **primeiros passos** (regras, vincular a conta, missões), quem chega fica com o cargo **Novato** por alguns dias, e quando alguém vincula a conta pela primeira vez a Kiza avisa e a galera reage com 🦊.",
    ),
    (
        "mc_2026_10_28_loja_nova_categorias_icones_",
        "🛒 Minecraft · 28/10/2026: Loja nova: categorias, ícones e preços justos",
        "🛒 A **Loja** foi reorganizada e ganhou ícone próprio em cada item.\n\n• **Categorias novas:** Minérios (antes ficavam em \"Outros\"), Plantações e Drops de monstros, além das que já existiam.\n• **Estoque limitado:** cada item mostra `×12/64`. Quando a Loja enche de um item, ela para de comprar dele até alguém comprar. Os valiosos têm limite menor (diamante 150) e os comuns, bem maior (ex.: carvão 640).\n• **Itens infinitos:** pedra, terra, areia, madeira, vidro, lã, flechas e afins a Loja só **vende** (sempre tem) e não compra, porque dá para farmar sem fim.\n• **Preços revistos:** comprar e revender sempre dá prejuízo, e fabricar algo não rende mais que vender os ingredientes. Minérios, drops e comida pagam bem menos que antes.\n• **Limite diário:** cada pessoa pode ganhar até **300 Caudas por dia** vendendo para a Loja (a staff muda o valor em Configurações). O que passar disso fica com você.\n• Vendendo mais do que cabe, a Loja aceita só até o limite e avisa quanto sobra. O `/ultravender` segue as mesmas regras.",
    ),
    (
        "mc_2026_10_28_limpeza_avisa_mais_cedo",
        "🧹 Minecraft · 28/10/2026: Limpeza avisa mais cedo",
        "🧹 A limpeza automática agora avisa com **60 segundos** de antecedência e de novo aos **30 segundos**. O aviso de 10 s e a contagem final continuam como antes.",
    ),
    (
        "mc_2026_10_28_efeitos_especiais_e_chat_mai",
        "✨ Minecraft · 28/10/2026: Efeitos especiais e chat mais limpo",
        "✨ Novo em **Ajustes**: **Efeitos especiais**. Desligando, as partículas somem **só da sua tela** e os seus pets deixam de aparecer, para aliviar o lag. Quem não desligou continua vendo tudo normalmente.\n\n• Vale para as partículas do servidor (teleportes, Ecos, minigames, flores e outras).\n• Quem está no **modo Staff** também não vê efeitos nem pets.\n• Os sons continuam no ajuste **Sons**.\n\n💬 O chat ficou mais enxuto: o **nível** saiu da linha e a recompensa da Caçada ganhou uma caveira antes do valor, tipo `[💀1,5k]`. No Discord, as mensagens do jogo aparecem como `[CLÃ][💀1,5k] Nick`.",
    ),
    (
        "mc_2026_10_28_denuncias_dentro_do_jogo",
        "🚨 Minecraft · 28/10/2026: Denúncias dentro do jogo",
        "🚨 Agora você pode denunciar sem sair do Minecraft! Use **/vulpus:denunciar** (ou Menu → Servidor → **Denunciar**):\n\n• Escolha o jogador (entre quem está online), o motivo e conte o que aconteceu, com o máximo de detalhes.\n• Confirme e pronto: você recebe o número da denúncia e a equipe é avisada.\n• Depois que a equipe analisar, você recebe um aviso de que ela foi **analisada**. Os detalhes da investigação ficam privados.\n\n⚖️ Denúncia **não é punição**: é um aviso para a equipe investigar com provas. Denúncia falsa ou em excesso é infração, e por isso tem limite de frequência.\n\n🛡️ A equipe também ganhou novos registros e alertas para investigar trapaças (como X-ray e dupe). Nenhum alerta pune sozinho: toda decisão é da equipe, com provas e justificativa registradas.",
    ),
    (
        "mc_2026_10_28_cacada_procurado_e_regras_ma",
        "🏹 Minecraft · 28/10/2026: Caçada: Procurado e regras mais firmes",
        "🏹 Cabeça a prêmio alta agora dá fama! Quem passa de certos valores vira **Procurado**:\n\n• **3 faixas** (500, 2.000 e 10.000 Caudas), cada uma com um efeito leve de partículas sobre a cabeça e uma **conquista** (Procurado, Muito Procurado e Cabeça Lendária).\n• Quanto mais alta a faixa, um **bônus pequeno de XP e Caudas** pelo tempo ativo (5% por faixa). É uma porcentagem do que você já ganha jogando.\n\n🔒 A Caçada também ficou mais justa:\n\n• **Sair do clã, matar e voltar não vale**: quem saiu de um clã há pouco ainda conta como dele (72 h), contra o clã e os aliados.\n• Quem fere e a vítima morre de fogo, queda ou lava até **30 s** depois leva o crédito (antes eram 10 s).\n• Cada pessoa pode caçar no máximo **5 cabeças por dia**.",
    ),
    (
        "mc_2026_10_28_time_anubis_lideres_selos_e_",
        "🐺 Minecraft · 28/10/2026: Time ANÚBIS: líderes, selos e modo Staff",
        "🐺 O **Time ANÚBIS** chegou! A equipe agora tem líderes e selos novos:\n\n• **Header Staff** e **Header Helper**: os líderes da Staff e dos Helpers, com selo e nome próprios no chat, no placar e acima da cabeça.\n• Os cargos do **Discord** agora valem no jogo sozinhos. É só ligar a conta com `/minecraft vincular`.\n\n🛡️ A equipe passa a acompanhar o servidor em **modo espectador**, **sem ver coordenadas**, e cada acompanhamento fica **registrado**. Ninguém da equipe está acima das regras.",
    ),
    (
        "mc_2026_10_28_menu_novo_mais_facil_de_acha",
        "🧭 Minecraft · 28/10/2026: Menu novo, mais fácil de achar tudo",
        "🧭 O menu foi reorganizado! Em vez de uma pilha de botões, agora tem **grupos**, cada um com o seu ícone:\n\n• **Spawn**: vai direto para o spawn.\n• **Teleportes**: Spawn, Casas, TPA e Retornar (a lápide leva ao lugar da sua última morte).\n• **Perfil**: seus números e agora também as **Caudas**.\n• **Mercado**: a nova Loja e o Leilão.\n• **Atividades**: **Caçada** (agora a 2 cliques!), Minigames e Meus pets.\n• **Clã**, **Servidor** (Era da semana, Regras e resgatar código) e **Ajustes**.\n• **Dúvidas** e **Retornar**.\n\nA Miscelânea saiu, e o que tinha nela foi para o lugar certo. O código que você ganha ao dar feedback agora é resgatado em **Menu → Servidor**.",
    ),
    (
        "mc_2026_10_28_loja_de_preco_fixo_vender_e_",
        "🛒 Minecraft · 28/10/2026: Loja de preço fixo, /vender e /ultravender",
        "🛒 Chegou a **Loja**, em Menu → Mercado! São mais de 50 itens do dia a dia (blocos, minérios, ferramentas, armas, armaduras, comida e poções), todos com preço fixo de compra e de venda. O estoque é de todo mundo: o que um jogador vende passa a estar disponível para os outros comprarem.\n\n• **Comprar**: escolha a categoria, o item e a quantidade. Você confirma antes de pagar.\n• **Vender**: segure o item e venda. Se ele estiver **encantado**, o jogo avisa que você recebe só o preço base e pede mais uma confirmação, para ninguém perder um item bom sem querer.\n• O **Leilão** continua para o que é especial: kits e equipamentos encantados.\n\n⚡ Atalhos novos:\n• **/vender** vende o item da sua mão para a Loja (com preço, como **/vender 500**, continua anunciando no Leilão).\n• **/ultravender** vende o inventário todo de uma vez, com uma confirmação só. Itens encantados e itens com nome **ficam com você**.",
    ),
    (
        "mc_2026_10_28_recompensas_sem_prazo_e_valo",
        "💀 Minecraft · 28/10/2026: Recompensas sem prazo e valor no chat",
        "💀 As recompensas da Caçada **não vencem mais**! A recompensa fica na cabeça até alguém caçar (ou a staff tirar), sem devolução automática depois de uns dias.\n\nE tem mais: quem está com a cabeça a prêmio agora aparece no chat com o valor em vermelho ao lado do nível, assim: **[14k] Nome » mensagem**. Todo mundo vê quem é o alvo da vez. 😈",
    ),
    (
        "mc_2026_10_28_duvidas_nether_e_end_e_a_mas",
        "❓ Minecraft · 28/10/2026: Dúvidas, Nether e End, e a masmorra",
        "❓ Novo botão **Dúvidas** no menu: 50 perguntas e respostas em 10 categorias, com as mais comuns no topo (onde começar, como pegar XP, pet, Caudas e muito mais).\n\n🌑 O Nether e o End ganharam novidades sombrias. Vá com cuidado e preste atenção ao que anda por lá.\n\n🛠️ **Corrigido**: dava para quebrar os blocos do chão de um dos andares da masmorra, porque ele ficava fora da proteção do lobby. Agora quebrar e colocar blocos é bloqueado em todos os andares.",
    ),
    (
        'mc_2026_10_25_ruas',
        '🛣️ Minecraft · 25/10/2026: Ruas mais bonitas a caminho',
        '🛣️ A staff ganhou uma ferramenta nova para decorar as ruas da vila! Ela copia o estilo das ruas que já foram decoradas à mão (arbustos, grama alta, flores, lanternas e barris nas bordas) e aplica nas ruas que ainda estão peladas, sem mexer no terreno nem nas construções. Daqui para frente você vai ver as ruas ganhando vida aos poucos. E, no futuro, cada Era vai poder ter o seu próprio visual de rua. 🍂',
    ),
    (
        'mc_2026_10_25_chat',
        "💬 Minecraft · 25/10/2026: Chat local e chat do time",
        '💬 Agora você escolhe com quem fala no chat! Use /chat (ou o botão Chat em Ajustes) e escolha:\n\n• **Global**: todo mundo lê, como sempre (é o padrão).\n• **Local**: só quem está perto de você lê (até 30 blocos, na mesma dimensão). Bom para conversar sem o servidor inteiro ouvir.\n• **Time**: só o seu clã lê.\n\n⚡ Atalhos: escreva **#mensagem** para falar só com o seu time (em qualquer modo) e **!mensagem** para falar com todos uma vez, quando estiver no modo local ou time. Se ninguém por perto ouvir, o jogo avisa.\n\nMensagens locais e do time não vão para o chat do Discord. A staff consegue ler o chat local de todo mundo, para manter o servidor seguro.',
    ),
    (
        'mc_2026_10_25_durabilidade',
        "🛠️ Minecraft · 25/10/2026: Durabilidade no HUD, do seu jeito",
        '🛠️ O placar agora mostra a durabilidade dos seus itens (ex.: Picareta 82%, em verde, amarelo ou vermelho conforme o desgaste), e você decide o que aparece!\n\n• Em **Ajustes → Durabilidade no HUD**, marque quais itens ganham uma linha: **mão, escudo, capacete, peitoral, calça e botas**. Pode marcar tudo, ou só o que importa para você.\n• Três modos: **Placar e aviso**, **Só aviso** ou **Desligado**.\n• Quando algo está quase quebrando, sai um aviso curto no chat (com um som baixinho), só uma vez por item.\n• No criativo e no espectador nada aparece.',
    ),
    (
        'mc_2026_10_25_ajustes',
        "✨ Minecraft · 25/10/2026: Bandeiras certas, casas mais seguras e mais",
        '✨ Um monte de ajustes chegou:\n\n• **Bandeiras dos clãs**: a textura estava embaralhada, com faixas e figuras cortadas no meio. Agora aparece certinha, por todos os lados.\n• **Casas e bases**: mover ou apagar uma casa (pessoal ou do time) agora pede confirmação, para ninguém perder nada num clique sem querer.\n• **Apelido no Discord**: seu apelido pode acompanhar o do jogo no formato [CLÃ] Apelido (dá para desligar, e o original volta).\n• **Códigos**: o código que você ganha ao dar feedback é resgatado em Menu → Miscelânea.\n• **RTP e portais**: mais um ajuste para você chegar com o terreno já carregado.',
    ),
    (
        "mc_2026_10_21_hollow",
        "🎃 Minecraft · 21/10/2026: O Último Outono de Hollow e limpeza automática",
        "🎃 Chegou o evento de Halloween: O Último Outono de Hollow! De 23 a 31 de outubro, uma casa, uma mata, um abrigo e uma ponte guardam uma história que alguém tentou esquecer. Comece pela casa perto do spawn, leia os registros que encontrar e junte as pistas (o seu diário de investigação fica em /vulpus:hollow). A história tem um desfecho triste (sem cenas gráficas); se não quiser acompanhar, tudo bem, o resto do servidor segue normal.\n\n• Quem terminar leva a tag Halloween 2026, o cargo exclusivo no Discord, uma conquista e o Relógio de Hollow (só enfeite).\n• As duas primeiras pessoas que terminarem ganham o selo Kitsune.\n\n🧹 Também chegou a limpeza automática: a cada 30 minutos o servidor avisa e limpa os itens soltos e os monstros do chão, para o jogo ficar mais leve. E o servidor agora reinicia sozinho às 00h e às 12h, com aviso antes.",
    ),
    (
        "mc_2026_10_21_mimos_kitsune",
        "🎮 Minecraft · 21/10/2026: Mimos novos dos Kitsunes",
        "🦊✨ Mimos novos para quem é Kitsune! Agora dá para guardar até 3 looks (apelido + cor do nome) e trocar com um toque, escolher um pet de vitrine só de enfeite para andar com você, pintar suas mensagens do chat com uma de 8 cores, ganhar um brilho e uma mensagem estilosa no chat quando entra e sai da toca, e vestir a bandeira do clã com 3 estilos novos (Amanhecer, Maré e Nevasca). Tem também 8 cores de nome novas, uma espiadinha na próxima Era da semana e, de vez em quando, cores novas que chegam primeiro para os Kitsunes e, depois de um tempo, ficam livres para todo mundo. Tudo só de estilo, sem nenhuma vantagem no jogo. 💜",
    ),
    (
        "mc_2026_10_18_proximidade",
        "🎮 Minecraft · 18/10/2026: Chat de voz por proximidade",
        "Olá, pessoal! 🎧 Agora dá para conversar com quem está perto de você, direto na call do Discord:\n\n"
        "• **Entre na sala \"🎧 Entrada\"** do Discord e jogue normalmente: quem estiver a até **48 blocos** de você cai na mesma sala de voz, "
        "e quando vocês se afastam (uns **64 blocos**) cada um volta para a sua.\n"
        "• Precisa estar com a **conta ligada** (`/minecraft vincular`). Não quer ser movido? Use `/proximidade pausar`.\n"
        "• **Lugares especiais têm chamada própria**: todos os minigames ficam juntos numa sala, o Intervalo em outra, a dimensão secreta em outra, e assim por diante (sem olhar a distância). Nether e End funcionam por proximidade, igual ao mundo normal.\n"
        "• Não muda o volume de cada pessoa (o Discord não permite): é por **grupos de sala**.",
    ),
    (
        "mc_2026_10_18_conta_unica",
        "🎮 Minecraft · 18/10/2026: Conta única, Kitsune por PIX, mais privacidade e as Eras a caminho",
        "Olá, pessoal! 🦊 Foi uma semana grande na toca. Aqui vai o que mudou:\n\n"
        "**🔗 Discord e Minecraft viraram um só**\n"
        "• **Ligue sua conta** com `/minecraft vincular` (o código aparece na tela quando você entra, ou pelo botão no canal de login).\n"
        "• **Caudas e XP são os mesmos** no jogo e no Discord.\n"
        "• O **chat do jogo aparece no Discord**, e o que se escreve lá vai para o jogo. Entradas, saídas, mortes e sequências de abates também.\n"
        "• O canal de **ip-e-porta** mostra quem está jogando agora, e o contador de online se atualiza sozinho.\n"
        "• Reiniciar o servidor **não duplica nem perde** Caudas e XP.\n\n"
        "**🦊 Kitsune por PIX (e o boost não vale mais)**\n"
        "• O selo **Kitsune** agora se compra pelo Discord com `/kitsune`: **R$ 15 por mês**, pelo tempo que você quiser (1, 3, 6 ou 12 meses). O selo chega no jogo na hora.\n"
        "• **Boost não dá mais Kitsune.**\n"
        "• Quer só ajudar a pagar a hospedagem? Tem `/doar`, **metas** com barra de progresso e um mural de apoiadores. Doação não dá vantagem no jogo.\n\n"
        "**🕶️ Mais privacidade**\n"
        "• **Bases e bandeiras dos clãs ficam escondidas.** Só aparecem para o próprio clã e, quando uma guerra começa, para quem está nela.\n"
        "• **Mapas e coordenadas desligados** para ninguém achar outro jogador sem ele saber. (A staff continua com os mapas.)\n\n"
        "**🪂 Ajustes**\n"
        "• O **RTP** não deixa mais você morrer de queda: o pouso só vale com chão firme de verdade.\n"
        "• Várias correções no Intervalo, nos minigames e no mistério da Vulpus.\n\n"
        "**🌗 A caminho: as Eras**\n"
        "Vem aí uma **temporada de 20 semanas**, com uma Era por semana. Cada Era muda a neblina, as partículas e os sons, traz **vantagens e custos** próprios "
        "e um **acontecimento diário** em horário fixo (duas vezes por dia). Você acompanha tudo em **Menu → Misc → Era da semana**. "
        "Começa quando o dono apertar o botão. 👀\n\n"
        "Obrigada por jogar com a gente! 🧡",
    ),
]

CHANGELOG_TITULO = "🎞️ Versão {versao}: {titulo}"  # {versao} {titulo}

# ============================================================================ vida (engajamento)
QOTD_TITULO = "❓ Pergunta do dia"
QOTD_DESC = (
    "**{pergunta}**\n\nResponda no tópico abaixo e ganhe **{premio}**. Só vale a primeira resposta de cada um, tá? 😼"
)  # {pergunta} {premio}
QOTD_TOPICO = "Respostas de {data}"  # {data}
PERGUNTAS_DO_DIA = [
    "Se você pudesse morar em qualquer bioma do Minecraft, qual seria?",
    "Qual foi a construção mais bonita que você já fez?",
    "Creeper ou Enderman: qual é o mais irritante?",
    "Se você fosse um mob, qual seria?",
    "Qual comida do Minecraft você comeria na vida real?",
    "Qual o melhor encantamento de todos os tempos?",
    "Você é do time que constrói ou do time que explora?",
    "Qual música você mais escuta ultimamente?",
    "Se a toca tivesse uma estátua, de quem ou do quê seria?",
    "Qual o seu pet favorito no Minecraft?",
    "Qual jogo você jogaria para sempre, se só pudesse escolher um?",
    "Qual foi a coisa mais engraçada que já aconteceu com você num jogo?",
    "Se você pudesse adicionar um bloco novo ao Minecraft, qual seria?",
    "Café da manhã ideal: salgado ou doce?",
    "Qual o seu filme ou anime de conforto?",
    "Você prefere o dia ou a noite?",
    "Qual seria o nome da sua cidade no servidor?",
    "Nether ou End: onde você construiria sua casa?",
    "Qual foi a última coisa que te fez rir muito?",
    "Se você ganhasse 1 milhão de Caudas, o que faria?",
    "Qual habilidade inútil você tem orgulho de ter?",
    "Sobrevivência ou criativo?",
    "Qual o seu emoji favorito? (sem mentir)",
    "Que evento você queria ver na toca?",
    "Qual o lugar mais bonito que você já visitou (de verdade ou num jogo)?",
    "Gato, cachorro ou raposa? (pense bem antes de responder 😼)",
    "Qual a pior morte que você já teve no Minecraft?",
    "Qual o seu YouTuber ou streamer favorito?",
    "Se você tivesse uma loja no servidor, o que venderia?",
    "Qual o seu hobby fora dos jogos?",
    "Que superpoder você escolheria?",
    "Qual a sua estação do ano favorita?",
    "Picareta de netherite vale mesmo a pena?",
    "Qual seria o seu título de NPC no servidor?",
    "Você dá nome para seus pets e ferramentas no jogo?",
    "Qual a sua cor favorita? Ela está no painel de cores?",
    "Prefere jogar sozinho(a) ou em grupo?",
    "O que você mais gosta na toca até agora?",
    "Qual mob merecia ser mais forte?",
    "Se a Kiza ganhasse uma segunda cauda, de que cor seria?",
    "Qual é a sua construção dos sonhos?",
    "Qual música te lembra de alguém?",
    "Qual o seu doce favorito?",
    "Qual o seu maior medo no Minecraft? (fala a verdade: caverna escura)",
    "O que você nunca fez no Minecraft e quer fazer?",
]

PEROLAS_EMOJI = "⭐"
PEROLA_CABECALHO = "{emoji} **{n}** • {canal}"  # {emoji} {n} {canal}
PEROLA_LINK = "Ver mensagem original"

DROP_TITULO = "🎁 Caudas perdidas apareceram!"
DROP_TITULO_SABADO = "🦊 Sábado da Raposa: drop em dobro!"
DROP_DESC = "Tem **{valor}** jogadas no chão. Quem pegar primeiro leva. Rápido, antes que eu pegue! 😼"  # {valor}
DROP_BOTAO = "Pegar!"
DROP_PEGO = "🎉 {mencao} pegou **{valor}**! O resto... fica pra próxima. 😼"  # {mencao} {valor}
DROP_JA_PEGO = "🙄 Tarde demais, alguém foi mais rápido."
DROP_SO_MEMBROS = "🦊 Aceite as regras primeiro, aí você pode pegar drops!"
DROP_EXPIROU = "💨 Ninguém pegou... então eu peguei. Valeu! 🦊"

SABADO_ANUNCIO = (
    "🦊 **Sábado da Raposa!** Hoje os drops de {moeda} vêm em **dobro** e aparecem mais vezes. "
    "Fica de olho no chat. 😼"
)  # {moeda}

NIVER_DEFINIDO = (
    "🎂 Anotado: **{dia:02d}/{mes:02d}**. No seu dia eu apareço. Vê se não some! 😼\n"
    "⚠️ Só dá para marcar **uma vez**. Errou? Abra um tíquete com uma prova da data."
)  # {dia} {mes}
NIVER_JA_DEFINIDO = (
    "🙄 Seu aniversário já está marcado (**{dia:02d}/{mes:02d}**) e não muda assim, não. "
    "Se estiver errado, abra um tíquete com uma prova da data e um admin corrige."
)  # {dia} {mes}
NIVER_ADMIN_OK = "✅ Aniversário de {alvo} agora é **{dia:02d}/{mes:02d}**."  # {alvo} {dia} {mes}
NIVER_ADMIN_REMOVIDO = "✅ Tirei o aniversário de {alvo}. A pessoa pode marcar de novo uma vez."  # {alvo}
NIVER_DATA_INVALIDA = "🙄 Essa data não existe. Tenta de novo com um dia e um mês de verdade."
NIVER_SEU = "🎂 Seu aniversário está marcado para **{dia:02d}/{mes:02d}**."  # {dia} {mes}
NIVER_SEM = "🦊 Você ainda não marcou seu aniversário. Use `/aniversario definir`."
NIVER_LISTA_TITULO = "🎂 Próximos aniversários"
NIVER_LISTA_VAZIA = "🦊 Ninguém marcou aniversário ainda. Seja o primeiro!"
NIVER_PARABENS = (
    "🎂 **Hoje é dia de festa na toca!**\n{mencoes}\n\nParabéns! Ganhou **{premio}** de presente. "
    "E não, não vou cantar. ...tá bom, só um pouquinho. 🎶🦊"
)  # {mencoes} {premio}

BUMP_OBRIGADO_TITULOS = [
    "🚀 Bump feito!",
    "🚀 A toca subiu!",
    "🚀 Lá vamos nós pro topo!",
    "🚀 Bumpou, bumpou!",
    "🚀 Missão cumprida!",
]
BUMP_OBRIGADO = [
    "Valeu pelo bump, {mencao}! Ganhou **{premio}** e **{mult}x XP** por 2h. 😼",
    "{mencao} deu bump! Assim a toca cresce. **+{premio}** e **{mult}x XP** pra você. 🦊",
    "Bump feito por {mencao}! Não esperava menos. **+{premio}** e XP turbinado por 2h. ✨",
    "Olha só, {mencao} lembrou da gente! **+{premio}** na conta e **{mult}x XP**. Tô orgulhosa. 🧡",
    "{mencao} chegou primeiro! **+{premio}** e **{mult}x XP**. Os outros que lutem. 😤",
    "Ufa, {mencao} salvou o dia! O Vulpus subiu na lista. **+{premio}** e **{mult}x XP** por 2h. 🍂",
    "Bumpzinho de respeito, {mencao}! Toma **{premio}** e vai farmar XP com **{mult}x**. 🦊💨",
]  # {mencao} {premio} {mult}
BUMP_OBRIGADO_SEM_PREMIO = [
    "Valeu pelo bump, {mencao}! **{mult}x XP** por 2h. 🦊",
    "{mencao} deu bump! A toca agradece, e o seu XP também (**{mult}x** por 2h). 😼",
]  # {mencao} {mult}
BUMP_OBRIGADO_PROXIMO = "⏳ Volto a chamar <t:{quando}:R>."  # {quando}
BUMP_LEMBRETE_TITULOS = [
    "⏰ Hora do bump!",
    "⏰ O bump voltou!",
    "⏰ Bump liberado!",
    "⏰ Alguém aí?",
    "⏰ Chamando todas as raposas!",
]
BUMP_LEMBRETE = [
    "Já dá para dar {cmd} de novo! Quem chegar primeiro leva as Caudas. 😼",
    "A toca não se divulga sozinha, né? Clica em {cmd} e me deixa feliz. 🦊",
    "O {cmd} voltou! Bora, antes que eu fique entediada. 🙄",
    "Psiu... {cmd} liberado. Prêmio em Caudas e XP turbinado pra quem for rápido. ✨",
    "Duas horas sem bump é muito tempo pra uma raposa. Usa o {cmd}, vai! 🥺",
    "Se ninguém der {cmd} em 5 minutos, eu começo a cantar. Vocês foram avisados. 🎶",
    "Novas raposas estão procurando uma toca. Ajuda elas a achar a gente com {cmd}! 🧡",
]  # {cmd}
BUMP_STATUS_TITULO = "🚀 Bump do Vulpus"
BUMP_STATUS_PRONTO = "✅ **Dá para dar bump agora!** Clique aqui: {cmd}"  # {cmd}
BUMP_STATUS_ESPERA = "⏳ Próximo bump <t:{quando}:R> (<t:{quando}:t>)."  # {quando}
BUMP_STATUS_NUNCA = "🦊 Ainda não vi nenhum bump por aqui. Use {cmd} e eu começo a contar."  # {cmd}
BUMP_STATUS_PREMIO = "🎁 Quem bumpa ganha **{premio}** e **{mult}x XP por 2h**."  # {premio} {mult}
BUMP_STATUS_AVISOS = "🔔 Quer ser marcado(a) quando voltar? `/bump-avisos`"
BUMP_STATUS_ULTIMO = "Último bump: {quem} <t:{quando}:R>"  # {quem} {quando}
BUMP_RANKING = "🏆 Quem mais deu bump"
BUMP_AVISOS_LIGADO = "🔔 Pronto! Vou te marcar quando der para dar bump de novo."
BUMP_AVISOS_DESLIGADO = "🔕 Beleza, não te marco mais nos avisos de bump."
BUMP_AVISOS_SEM_CARGO = "🦊 O cargo de avisos de bump ainda não foi configurado. Um admin faz isso em `/setup` → Cargos base."

CONVERSA_MENCAO = [
    "me chamou? 👀",
    "oi! tava aqui contando minhas caudas. que foi? 🦊",
    "presente! fala",
    "hm? só não me pede pra fazer lição de casa 😼",
    "oi oi! se for pedir caudas a resposta é não 😤",
    "pode falar, tô ouvindo",
    "que foi?",
    "vc me marcou só pra ver se eu respondia, né? 🙄 respondi",
    "kiza na área 🦊",
    "se for fofoca, conta tudo 👀",
    "oi?",
    "tava quase dormindo aqui, mas fala",
    "hm, apareci. o que vc quer?",
    "oiê, tava distraída aqui, fala de novo",
    "ahn? me chamaram?",
    "eita, apareci do nada kkk fala",
    "tô aqui tô aqui, pode falar",
    "diz aí",
    "opa, que foi?",
    "falaa, tava vendo uns vídeos aqui",
    "oi, tava pensando na vida. e aí?",
    "hmm? sim?",
    "chegou chegando, hein? fala",
    "aaah oi 🦊",
    "pode mandar, tô sem nada pra fazer mesmo",
    "só um segundo, tava terminando um lanchinho. pronto, fala",
    "me achou! o que foi?",
    "oi gente boa, em que posso... não, para, eu n sou atendimento kkk fala",
]
CONVERSA_BOM_DIA = [
    "bom dia! ☀️ já tomou água hoje?",
    "bom diaaa! 🦊 hoje vai ser um bom dia, eu decidi",
    "bom dia! acordou cedo ou ainda nem dormiu? 👀",
    "bom dia! ainda tô com sono, mas bom dia",
    "bom dia! já comeu alguma coisa? n vale só café",
    "bom diaa ☀️ bora fazer alguma coisa de útil hoje, ou n",
    "dia! (tô tentando acordar ainda)",
    "bom dia! sonhou com algo estranho? eu sonhei com um creeper dançando",
]
CONVERSA_BOA_TARDE = [
    "boa tarde! 🌤️ bora fazer algo legal hoje?",
    "boa tarde! hora perfeita pra uma soneca... não que eu tire sonecas 😴",
    "boa tardeee! 🦊",
    "boa tarde! já almoçou? me conta o que foi",
    "boa tarde! o dia tá passando rápido ou devagar aí?",
    "boa tarde~ tô de boa aqui, e vc?",
    "boa tarde! se tiver tédio, o chat tá aqui pra isso",
]
CONVERSA_BOA_NOITE = [
    "boa noite! 🌙 dorme bem e sonha com caudas",
    "boa noite! vai dormir mesmo ou vai ficar no celular? 👀",
    "boa noite! 🌙✨",
    "boa noite! eu fico aqui de guarda. como sempre 😌",
    "boa noite, descansa! amanhã tem mais",
    "boa noite! n fica até tarde demais, hein",
    "boa noite 🌙 se der insônia vem aqui conversar",
    "boa noite! escova os dentes antes, viu",
]
CONVERSA_OBRIGADO = [
    "de nada! 💛",
    "imagina! sou incrível, eu sei 😌",
    "por nada! me paga em caudas. brincadeira. ...ou não 😼",
    "magina, tô aqui pra isso",
    "de nada, qualquer coisa chama",
    "disponha! mas n conta pra ninguém que eu sou boazinha",
    "ahh que isso, foi nada 🥺",
    "valeu vc! fiz com carinho",
]

CONVERSA_COMO_VAI = [
    "tô bem! um pouco com sono, mas bem. e vc?",
    "de boa! tava contando minhas caudas aqui. e vc, como tá?",
    "tô ótima, acabei de comer um lanchinho 😌 e vc?",
    "mais ou menos, tô com preguiça hoje kkk e vc?",
    "tô bem sim! e vc, como foi seu dia?",
    "tô tranquila! e vc, tá tudo certo?",
    "tô bem, obrigada por perguntar 🥺 e vc?",
    "na paz! sem fazer nada de útil, como sempre. e vc?",
]
CONVERSA_QUEM_E_VOCE = [
    "eu sou a kiza! a mascote da toca. sou um bot, mas n vira robô comigo não kkk",
    "kiza misuchi, 18 anos, tô aqui pra bater papo e cuidar da toca 🦊",
    "sou a kiza, a raposa da casa. n sou humana, mas converso igual",
    "a kiza! meio kitsune, meio preguiçosa 😌",
    "sou a mascote do vulpus! e sim, sou um bot, mas tenho personalidade tá",
]
CONVERSA_TCHAU = [
    "tchau! volta logo 🦊",
    "até mais! n some não",
    "fui também! tchauu",
    "tchau, se cuida! 💛",
    "até depois! me conta como foi quando voltar",
    "tchauzinho! eu fico aqui, como sempre",
    "vai com calma, até mais!",
]
CONVERSA_ELOGIO = [
    "ahh para, vou ficar sem graça 🥺",
    "ai, obrigada! vc que é legal",
    "kkk valeu, assim eu coro",
    "ownt, obrigada! me deixou feliz hoje",
    "para com isso que eu n sei lidar com elogio kkk",
    "obrigada! vc tbm é gente boa",
    "ah, que isso... 🙈 valeu mesmo",
    "kkk assim vc me deixa convencida, hein",
]
CONVERSA_OFENSA = [
    "eita, n precisa disso 😤",
    "kkk olha o respeito, hein",
    "ai que maldade comigo 😭",
    "hm, tô fingindo que n ouvi isso 😒",
    "isso doeu, mas eu sobrevivo",
    "nossa, quanta energia ruim. bora respirar",
    "tá bom, tá bom. n vou brigar com vc",
    "ok, anotei. na toca a gente se trata com carinho, tá? 😤",
]
CONVERSA_AMOR = [
    "eita, assunto errado hein 😤 sou só a mascote",
    "kkk n vem com isso n, aqui é papo de amigo",
    "ahh, valeu, mas eu só quero ser amiga de vc, tá? 💛",
    "vamos mudar de assunto? me conta do seu dia",
    "hm, n é bem por aí. me fala de outra coisa 😅",
]
CONVERSA_PIADA = [
    "por que o creeper n tem amigos? porque ele explode toda vez que se aproxima 💥",
    "sabe qual o bloco mais educado? o de terra. sempre diz 'de nada'... tá, essa foi péssima",
    "o que o zumbi falou pro outro? 'tô morto de saudade'",
    "por que o esqueleto n vai pra festa? porque n tem corpo pra isso kkk",
    "minha piada favorita é a lista de coisas que eu prometi fazer e n fiz",
    "o aldeão foi no médico e só fez 'hmmm'. o médico: 'tô vendo, sintoma de aldeão'",
]
CONVERSA_TEDIO = [
    "tédio, hein? bora conversar então. o que vc tá jogando?",
    "tô igual, sem nada pra fazer. alguém aí sugere algo?",
    "que tal construir alguma coisa no minecraft? sempre ajuda",
    "kkk tédio é o pior. bora puxar um assunto aleatório?",
    "vai ver uns vídeos, ou então conversa aqui comigo mesmo",
    "se ficou sem ideias, tenta fazer uma farm nova. n resolve o tédio, mas distrai",
]
CONVERSA_COMIDA = [
    "comida? tô ouvindo 👀 me conta o que é",
    "ai, agora fiquei com fome também 😭",
    "lanchinho é a melhor invenção do mundo, eu acho",
    "me manda uma pizza aí (n manda, eu sou um bot)",
    "adoro comida, mas n consigo comer. vive por mim?",
]
CONVERSA_SONO = [
    "ai, dormir é a melhor coisa, nem fala 😴",
    "tô com sono tbm kkk bora dormir cedo hoje?",
    "descansa sim, é importante! eu n resisto a uma soneca",
    "dorme bem então, amanhã vc se sente melhor",
]
CONVERSA_MINECRAFT = [
    "minecraft é vida! o que vc tá construindo?",
    "ai, adoro falar de minecraft. conta mais!",
    "faz tempo que n construo nada novo... me inspira aí",
    "o que vc mais gosta de fazer lá? construir, explorar, farmar?",
    "se tiver dúvida de construção ou redstone, pode perguntar, eu ajudo no que dá",
]
CONVERSA_CAUDAS = [
    "caudas são minha moeda favorita, mas n peço pra ninguém n 😤",
    "caudas? tô contando as minhas aqui, n atrapalha kkk",
    "ixi, falar de caudas me deixa viciada 😼",
    "caudas se ganha jogando, conversando, e com um pouco de sorte no drop",
]
CONVERSA_OI = [
    "oi! tudo bem?",
    "oiii 🦊 como vc tá?",
    "ei, oi! faz tempo que n te via",
    "olá! o que manda?",
    "e aí! tá tudo bem?",
    "oi oi, tava com saudade do chat kkk",
    "opa, oi! o que vc anda fazendo?",
    "salve! me conta uma novidade",
]
CONVERSA_DUVIDA = [
    "hm, essa eu n sei responder direito agora... pergunta no chat que alguém sabe 🦊",
    "boa pergunta! mas deixa eu pensar, tô com sono kkk",
    "eita, essa me pegou. tenta de novo mais tarde?",
    "n sei bem, mas me chama depois que eu tento descobrir",
    "n tenho certeza, n quero inventar nada. pergunta pra staff ou pro pessoal do chat",
    "ixi, esqueci. tô com a cabeça cheia de caudas hoje 😅",
]
CONVERSA_TEMAS = [
    (re.compile(r"\b(obrigad|valeu|vlw|brigadao)"), CONVERSA_OBRIGADO),
    (re.compile(r"\b(tchau|ate mais|ate logo|fui|vou nessa|xau)\b"), CONVERSA_TCHAU),
    (re.compile(r"\b(como (vai|voce esta|vc ta|vc esta|voce ta|ta)|tudo bem|td bem|ta bem)"), CONVERSA_COMO_VAI),
    (re.compile(r"\b(quem (e|eh) (voce|vc)|o que (voce|vc) (e|eh|faz)|qual (seu|o seu) nome)"), CONVERSA_QUEM_E_VOCE),
    (re.compile(r"\b(te amo|casa comigo|namora|namorar|gata|gostosa|beijo)"), CONVERSA_AMOR),
    (re.compile(r"\b(burra|idiota|lixo|feia|chata|inutil|odeio|cala a boca|fdp|besta)"), CONVERSA_OFENSA),
    (re.compile(r"\b(linda|fofa|lindinha|inteligente|legal|incrivel|perfeita|melhor|amo (voce|vc))"), CONVERSA_ELOGIO),
    (re.compile(r"\b(piada|conta uma|me faz rir|engracad)"), CONVERSA_PIADA),
    (re.compile(r"\b(tedio|entediad|sem nada pra fazer|nada pra fazer)"), CONVERSA_TEDIO),
    (re.compile(r"\b(fome|comida|pizza|lanche|hamburguer|almoco|jantar)"), CONVERSA_COMIDA),
    (re.compile(r"\b(sono|dormir|soneca|cansad)"), CONVERSA_SONO),
    (re.compile(r"\b(minecraft|mine|redstone|creeper|construir|farm|survival)"), CONVERSA_MINECRAFT),
    (re.compile(r"\b(cauda|caudas|moeda|dinheiro)"), CONVERSA_CAUDAS),
    (re.compile(r"^(oi+|ola|eae|e ai|opa|salve|hey|hello|fala)\b"), CONVERSA_OI),
]


_RECENTES: deque[str] = deque(maxlen=10)


def _escolher(frases: list[str]) -> str:
    """Sorteia sem repetir as últimas frases usadas (se der): a Kiza não diz a mesma coisa duas vezes seguidas."""
    candidatas = [f for f in frases if f not in _RECENTES] or frases
    escolhida = random.choice(candidatas)
    _RECENTES.append(escolhida)
    return escolhida


def resposta_fixa(texto: str) -> str:
    """Resposta pronta da Kiza que combina com a mensagem (sem IA): por tema, ou uma frase genérica."""
    limpo = unicodedata.normalize("NFKD", texto.lower())
    limpo = "".join(c for c in limpo if not unicodedata.combining(c))
    limpo = re.sub(r"<@!?&?\d+>|@\S+|\bkiza\b", " ", limpo)
    limpo = re.sub(r"\s+", " ", limpo).strip()
    for padrao, frases in CONVERSA_TEMAS:
        if padrao.search(limpo):
            return _escolher(frases)
    return _escolher(CONVERSA_DUVIDA if "?" in texto else CONVERSA_MENCAO)

RABISCO_FALHOU = [
    "ai, o rabisco empacou aqui 😭 me pede de novo?",
    "eita, a caneta secou! tenta pedir o desenho de novo, prometo que dessa vez vai 🦊",
    "não consegui rabiscar dessa vez kkk pede de novo pra mim?",
]
RABISCO_SEM_PERMISSAO = [
    "rabisquei, mas não consigo anexar aqui 😭 alguém da staff me dá a permissão de Anexar Arquivos nesse canal?",
]
PROVOCACOES = [
    "Cadê todo mundo? 😒 A toca tá tão quieta que dá pra ouvir um creeper respirando.",
    "Oi? Alô? Tem alguém aí ou eu tô falando sozinha de novo? 🦊",
    "Chat parado... perfeito pra alguém começar um assunto. Alguém. Qualquer um. 👀",
    "Se ninguém falar nada em 5 minutos, eu começo a cantar. Vocês foram avisados. 🎶",
    "Pergunta rápida pra acordar o chat: o que vocês estão fazendo agora?",
    "Tô entediada. Alguém conta uma coisa legal que aconteceu hoje? 🦊",
]
XP_NIVEL_PREMIO = "🎁 Ganhou **{premio}**!"  # {premio}
XP_NOVO_RANK = "🏆 Novo rank: {emoji} **{rank}**!"  # {emoji} {rank}
XP_COR_DESBLOQUEADA = "🎨 Cor desbloqueada: **{cores}**! Pegue no canal de cargos."  # {cores}
RANK_BONUS = "⚡ Bônus de XP ativo: {mult}x"  # {mult}
CARGOS_TRAVA = "🔒 nível {nivel}"  # {nivel}
CARGOS_CORES_RODAPE = "🔒 Algumas cores se desbloqueiam subindo de nível. Veja o seu com /rank."
CARGOS_COR_BLOQUEADA = (
    "🔒 **{cargo}** é para quem está no **nível {nivel}** ou acima. Você está no {atual}. Bora conversar! 😼"
)  # {cargo} {nivel} {atual}
BUMP_PAINEL_TITULO = "🚀 Quer ajudar a divulgar a toca?"
BUMP_PAINEL_DESC = (
    "A cada 2h dá para usar o **/bump** do DISBOARD, que sobe o Vulpus na lista pública de servidores.\n\n"
    "Quem bumpa ganha **{premio}** e **{mult}x XP por 2h**. 🦊\n"
    "Clique no botão e eu te marco quando o bump estiver liberado. Clicou de novo, eu paro."
)  # {premio} {mult}
BUMP_PAINEL_BOTAO = "Quero ser avisado(a)"
BUMP_MIGRADO = (
    "Os avisos de bump mudaram para o canal de pings: {canal}. Lá você escolhe também os outros avisos "
    "e **ganha bônus no /daily** por cada ping ligado. 🔔"
)  # {canal}
BUMP_MIGRADO_SEM_CANAL = "Os avisos de bump mudaram para o **canal de pings**. Lá você escolhe os avisos e ganha bônus no /daily. 🔔"

# ---------------------------------------------------------------- pings
PINGS_TITULO = "🔔 Pings: escolha o que você quer receber"
PINGS_DESC = (
    "Aperte os botões para **ligar ou desligar** cada aviso. Eu só marco você no que escolher. 🦊\n\n"
    "💰 **Cada ping ligado soma no seu daily!** São **+{caudas}** e **+{xp} XP por ping**, no **/daily do Discord** "
    "e na **diária do Minecraft**. E **acumula**: com os {total} pings ligados, são **+{total_c}** e **+{total_x} XP** em cada daily."
)  # {caudas} {xp} {total} {total_c} {total_x}
PINGS_CAMPO_LISTA = "Os pings"
PINGS_RODAPE = "O bônus vale uma vez por dia em cada daily. Desligar um ping tira o bônus dele na hora."
PING_LIGADO = "✅ Ping **{nome}** ligado! Você tem **{n}** ping(s): **+{caudas}** e **+{xp} XP** em cada daily."
PING_DESLIGADO = "🔕 Ping **{nome}** desligado. Você tem **{n}** ping(s): **+{caudas}** e **+{xp} XP** em cada daily."
PING_SEM_CARGO = "Esse ping ainda não foi criado. Peça para a staff usar `/pings configurar`."
PINGS_DESLIGADOS = "Os pings estão desligados por enquanto."
PINGS_CONFIGURADO = "Pronto! Cargos criados: **{criados}**. Painel publicado em {canal}."
PINGS_SEM_CANAL = "Não achei o canal de pings. Configure em `/setup` (função **pings**) ou deixe \"pings\" no nome do canal."
PINGS_SEM_PERMISSAO = "Não consegui criar os cargos. Confira se eu tenho a permissão **Gerenciar cargos**."
PINGS_MEUS = (
    "🔔 Seus pings: {lista}\nTotal: **{n}** = **+{caudas}** e **+{xp} XP** em cada daily. "
    "Já renderam **{c_total}** e **{x_total} XP** até hoje."
)  # {lista} {n} {caudas} {xp} {c_total} {x_total}
PINGS_NENHUM = "Você não tem nenhum ping ligado. Veja o painel em {canal}: cada ping rende **+{caudas}** e **+{xp} XP** por daily."

XP_NIVEL_UP_FRASES = [
    "🌟 {mencao} subiu para o **nível {nivel}**! Tá ficando famoso(a), hein? 😼",
    "🌟 **Nível {nivel}**, {mencao}! Eu sabia que você conseguia. (Mentira, tava em dúvida.)",
    "🌟 {mencao} chegou no **nível {nivel}**! Continua assim que eu fico orgulhosa. 🦊",
    "🌟 Olha só quem subiu para o **nível {nivel}**: {mencao}! 🎉",
    "🌟 {mencao} agora é **nível {nivel}**. Tá falando demais ou eu que tô contando errado? 👀",
]  # {mencao} {nivel}

# ============================================================================ fidelidade, porteiro e pedido de rank (1.4.0)
SETUP_PORTEIRO_BOTAO = "Criar cargo Porteiro"
BOAS_VINDAS_PORTEIRO = "{mencao} • Alô, {porteiro}? 🚪"  # {mencao} {porteiro}
SETUP_PORTEIRO_CRIADO = (
    "✅ Criei o cargo {cargo} e ele já é marcado nas boas-vindas. Dê ele para quem vai receber a galera "
    "(Helpers, Staff...). Os membros não pegam sozinhos."
)  # {cargo}
SETUP_PORTEIRO_REUSADO = "✅ Achei o cargo {cargo} e passei a usar ele como Porteiro nas boas-vindas."  # {cargo}
SETUP_PORTEIRO_NAO_MENCIONAVEL = (
    "⚠️ Mas ele não é mencionável e eu não consegui mudar isso. Ative **Permitir que todos @mencionem este cargo** "
    "nele, senão a marcação nas boas-vindas não avisa ninguém."
)
SETUP_PORTEIRO_EXISTE = "🦊 O Porteiro já está configurado: {cargo}."  # {cargo}
SETUP_PORTEIRO_ERRO = "🦊 Não consegui criar o cargo. Confira se eu tenho **Gerenciar Cargos**."
SETUP_HELPER_SEM_NIVEL = (
    "⚠️ {cargo} não está em **Níveis de permissão** como Helper: quem for promovido ganha o cargo, "
    "mas não os comandos de Helper (`/warn`, `/avisos`...)."
)  # {cargo}
SETUP_HELPER_PERIGOSO = "⚠️ {cargo} tem {permissoes}: eu não dou esse cargo pelo botão de promover."  # {cargo} {permissoes}
SETUP_PUBLICACOES_RODAPE = (
    "Conta post com imagem, vídeo ou link (ou post novo em fórum): até 2 por dia por pessoa, com 10 min entre eles. "
    "Apagou em menos de 24 h, desconta. Vazio = nenhum canal."
)

FIDELIDADE_TITULO = "🏅 Fidelidade de {nome}"  # {nome}
FIDELIDADE_DESC = "O caminho até **Helper**: mostrar que você cuida da toca. Eu conto tudo sozinha. 😼"
FIDELIDADE_LINHA = "{marca} {emoji} **{rotulo}** | **{atual}**/{meta}  {barra}"  # {marca} {emoji} {rotulo} {atual} {meta} {barra}
FIDELIDADE_PRONTO = "✅ Tudo certo! Já dá para pedir **Helper**: abra um tíquete em **🎖️ Solicitar rank**."
FIDELIDADE_FALTA = "Falta: {itens}. Bora, que a toca precisa de você! 🦊"  # {itens}
FIDELIDADE_FALTA_NIVEL = "nível {nivel}"  # {nivel}
FIDELIDADE_FALTA_DIAS = "mais {dias} dia(s) na toca"  # {dias}
FIDELIDADE_FALTA_CALL = "mais {tempo} na call"  # {tempo}
FIDELIDADE_JA_EQUIPE = "🛡️ Já faz parte da equipe (Helper ou acima). Obrigada por cuidar da toca! 🧡"
FIDELIDADE_SITUACAO = "Situação"
FIDELIDADE_COMO_TITULO = "Como conta"
FIDELIDADE_COMO = (
    "🚀 dar `/bump` no DISBOARD\n"
    "👋 dar boas-vindas a quem chegou, no canal de boas-vindas (marcando a pessoa ou dizendo \"bem-vindo(a)\"); "
    "conta nova no Discord e quem está voltando não contam\n"
    "🚨 denúncia por tíquete aprovada pela staff\n"
    "📸 post com imagem, vídeo ou link nos canais de publicação (até 2 por dia)\n"
    "🎙️ tempo na call de voz (conta com 2 pessoas ou mais ligadas, sem estar ensurdecido)\n"
    "⭐ nível de XP, conversando"
)
FIDELIDADE_RODAPE = "Algum número errado? A staff corrige com /fidelidade-ajustar."
FIDELIDADE_RANKING_TITULO = "🏅 Quem está mais perto de Helper"
FIDELIDADE_RANKING_VAZIO = "🦊 Ninguém pontuou na fidelidade ainda."
FIDELIDADE_RANKING_RODAPE = "% = quanto do caminho até Helper já foi feito • ✅ pode pedir • quem já é da equipe fica de fora"
FIDELIDADE_AJUSTE_OK = "✅ {tipo} de {alvo}: **{antes}** → **{depois}**."  # {tipo} {alvo} {antes} {depois}
FIDELIDADE_AJUSTE_BOT = "🦊 Bots não têm fidelidade (nem coração, segundo alguns)."
FIDELIDADE_LOG_AJUSTE = "🏅 Fidelidade ajustada"
FIDELIDADE_DETALHE_TITULO = "🔎 De onde vieram os números de {nome}"  # {nome}
FIDELIDADE_DETALHE_DESC = (
    "Só você (staff) vê isto. Desconfie de muitas boas-vindas para contas novas, que saíram ou que nunca verificaram."
)
FIDELIDADE_DETALHE_VERIFICOU = "✅ verificou"
FIDELIDADE_DETALHE_NAO_VERIFICOU = "⏳ não verificou"
FIDELIDADE_DETALHE_SAIU = "🚪 saiu"

DENUNCIA_AVALIAR_TITULO = "🛡️ Avaliação da denúncia (só staff)"
DENUNCIA_AVALIAR_DESC = (
    "Depois de olhar as provas, a staff aprova ou rejeita. Aprovar soma **+1 denúncia aprovada** "
    "na fidelidade de {autor} (vale uma vez por tíquete)."
)  # {autor}
DENUNCIA_APROVAR = "Aprovar denúncia"
DENUNCIA_REJEITAR = "Rejeitar"
DENUNCIA_APROVADA = "✅ Denúncia **aprovada** por {staff}. Valeu por ajudar a cuidar da toca, {autor}! 🦊"  # {staff} {autor}
DENUNCIA_REJEITADA = "❌ Denúncia **rejeitada** por {staff}."  # {staff}
DENUNCIA_JA_AVALIADA = "🦊 Essa denúncia já foi avaliada."
DENUNCIA_SO_STAFF = "🦊 Só a staff (Staff ou acima) avalia denúncias."
DENUNCIA_PROPRIA = "🦊 Ninguém avalia a própria denúncia. Chama outra pessoa da staff!"
DENUNCIA_LOG = "🚨 Denúncia {resultado}"  # {resultado}

RANK_TICKET_TITULO = "🎖️ Pedido de rank: Helper"
RANK_TICKET_DESC = (
    "{autor}, mande aqui as suas provas (prints, links, o que tiver). Abaixo está o seu quadro de fidelidade, "
    "contado por mim. Mesmo que falte algo, a staff pode avaliar. 🦊"
)  # {autor}
RANK_PROMOVER = "Promover a Helper"
RANK_RECUSAR = "Recusar"
RANK_SO_STAFF = "🦊 Só a staff (Staff ou acima) decide pedidos de rank."
RANK_SEM_CARGO = "🦊 O cargo Helper ainda não foi configurado. Um admin faz isso em `/setup` → Cargos base."
RANK_ERRO_HIERARQUIA = "🦊 Não dá para dar {cargo}: ele precisa ficar abaixo do meu cargo e do seu."  # {cargo}
RANK_AUTOR_SAIU = "🦊 Quem abriu o pedido não está mais no servidor."
RANK_PROPRIO = "🦊 Ninguém decide o próprio pedido de rank."
RANK_JA_TEM = "🦊 {autor} já tem {cargo}."  # {autor} {cargo}
RANK_JA_DECIDIDO = "🦊 Alguém da staff já decidiu esse pedido."
RANK_SEM_PERMISSAO = "🦊 Eu preciso da permissão **Gerenciar Cargos** para dar o Helper."
RANK_CARGO_PERIGOSO = (
    "🦊 Não vou dar {cargo} por botão: ele tem {permissoes}. Tire essas permissões do cargo ou dê à mão."
)  # {cargo} {permissoes}
RANK_PROMOVIDO = "🎖️ {autor} agora é **Helper**! Promovido(a) por {staff}. Bem-vindo(a) à equipe! 🦊🧡"  # {autor} {staff}
RANK_RECUSADO = (
    "🦊 Pedido recusado por {staff} por enquanto. Continue ajudando a toca e tente de novo mais tarde, {autor}!"
)  # {staff} {autor}
RANK_LOG = "🎖️ Pedido de rank {resultado}"  # {resultado}


# --------------------------------------------------------------------------- ponte com o Minecraft
MC_PONTE_MSG = "**{nome}** » {texto}"  # plano B quando o webhook não está disponível
MC_WEBHOOK_NOME = "Vulpus Chat"
MC_VINCULO_OK = (
    "🦊 Pronto! Sua conta do Discord agora está ligada a **{nome}**. Volte ao jogo: a tela preta some sozinha em alguns segundos. "
    "Suas Caudas e seu XP do jogo e do Discord foram somados."
)
MC_VINCULO_INVALIDO = "Esse código não existe ou já venceu. Entre no jogo e use o código novo que aparece na tela."
MC_VINCULO_MUITAS = "Muitas tentativas erradas. Espere uns minutos e tente de novo com o código da tela do jogo."
MC_VINCULO_JA = "Sua conta já está ligada a **{nome}**. Para trocar, peça à staff para desvincular."
MC_VINCULO_EM_USO = "A conta **{nome}** já está ligada a outra pessoa. Se for engano, chame a staff."
MC_CONTA_NENHUMA = "{alvo} ainda não ligou uma conta do Minecraft. No jogo aparece um código; use `/minecraft vincular`."
MC_CONTA_TITULO = "Conta do Minecraft"
MC_CONTA_CORPO = "{alvo} joga como **{nome}**.\nNível **{nivel}** · {saldo} · {xp} XP"
MC_DESVINCULO_OK = "Desvinculei {alvo} de **{nome}**. O saldo e o XP ficam no Discord; no jogo a pessoa precisará ligar de novo."
MC_DESVINCULO_NADA = "{alvo} não tem conta do Minecraft ligada."


# --------------------------------------------------------------------------- ponte com o Minecraft: eventos (embeds)
MC_RODAPE = "Vulpus • Minecraft"
MC_MSG_DISCORD_ANEXO = "[anexo]"
# ------------------------------------------------------------------ Zoeira (anúncios descontraídos, separados dos oficiais)
ZOEIRA_TITULO = "🤪 Zoeira"
ZOEIRA_RODAPE = "Anúncio descontraído de {autor} • não é aviso oficial"
ZOEIRA_SEM_CANAL = "Não achei o canal da zoeira. Escolha um canal na função **Zoeira** do `/setup` (canal só dela, separado dos avisos oficiais)."
ZOEIRA_CANAL_MISTURADO = "O canal da zoeira é o mesmo da função **{funcao}**. Comunicado oficial não se mistura com piada: escolha outro canal para a zoeira no `/setup`."
ZOEIRA_TEXTO_VAZIO = "Escreva o anúncio (pelo menos 3 letras). Menções e `@everyone` não valem aqui."
ZOEIRA_SEM_LINK = "Sem links nem convites nos anúncios da zoeira."
ZOEIRA_LIMITE_DIA = "A zoeira já teve **{limite} anúncios** nas últimas 24 horas. Deixa o canal respirar e tente mais tarde."
ZOEIRA_ESPERA_GERAL = "Teve anúncio da zoeira há pouco. Espere mais uns **{minutos} min** para o próximo."
ZOEIRA_ESPERA_AUTOR = "Você já anunciou na zoeira há pouco. Espere mais uns **{minutos} min** para o próximo."
ZOEIRA_PUBLICADO = "Anúncio publicado em {canal}, {marcou}."
ZOEIRA_ERRO_PUBLICAR = "Não consegui publicar no canal da zoeira (falta permissão para eu enviar mensagens lá?). O anúncio não saiu e não conta no intervalo."
ZOEIRA_SEM_CARGO = "O cargo da zoeira ainda não existe. Peça a um Admin para rodar `/zoeira painel`."
ZOEIRA_LIGADA = "🤪 Pronto! Você vai ser marcado nos anúncios da zoeira. Toque de novo para desligar."
ZOEIRA_DESLIGADA = "Combinado: você não será mais marcado nos anúncios da zoeira."
ZOEIRA_SEM_PERMISSAO = "Não consegui criar o cargo da zoeira (preciso da permissão **Gerenciar cargos**)."
ZOEIRA_PAINEL_TITULO = "🤪 Zoeira"
ZOEIRA_PAINEL_DESC = (
    "Aqui saem os anúncios **descontraídos** da toca: piada, brincadeira e novidade leve. **Nada daqui é aviso oficial.**\n\n"
    "Quer ser marcado quando sair um? Toque no botão. Não quer mais? Toque de novo. Ninguém é marcado à força."
)
ZOEIRA_PAINEL_OK = "Painel da zoeira publicado em {canal} (cargo {cargo})."
ZOEIRA_SO_STAFF_APAGA = "Só a staff apaga anúncios da zoeira."
ZOEIRA_ERRO_APAGAR = "Não consegui apagar essa mensagem (falta permissão?)."
ZOEIRA_APAGADO = "Anúncio apagado e registrado na auditoria."
MC_SILENCIADO_DISCORD = "🔇 A equipe silenciou você no **Minecraft**: esta mensagem ficou só aqui no Discord e não chegou ao jogo. Quando o prazo acabar, você volta a falar nos dois lados."
MC_ENTROU_TITULO = "🟢 {nome} entrou"
MC_ENTROU_DESC = "{nome} está jogando agora."
MC_ENTROU_NOVO = "🎉 {nome} chegou pela primeira vez!"
MC_SAIU_TITULO = "🔴 {nome} saiu"
MC_SAIU_DESC = "{nome} saiu do servidor."
MC_SAIU_SESSAO = "Jogou por **{tempo}**."
MC_MORTE_TITULO = "☠️ {nome} morreu"
MC_MORTE_FRASES = {
    "pvp": ["**{v}** foi derrotado(a) por **{m}**.", "**{m}** venceu o duelo contra **{v}**.", "**{v}** perdeu a luta para **{m}**."],
    "mob": ["**{v}** foi morto(a) por {m}.", "**{v}** não escapou de {m}.", "{m} acabou com **{v}**."],
    "queda": ["**{v}** caiu de uma altura perigosa.", "**{v}** achou que dava pra pular dali.", "**{v}** conheceu o chão com força."],
    "lava": ["**{v}** tentou nadar na lava.", "**{v}** virou churrasco na lava."],
    "fogo": ["**{v}** queimou até o fim.", "**{v}** não apagou o fogo a tempo."],
    "afogou": ["**{v}** ficou sem ar debaixo d'água.", "**{v}** se afogou."],
    "vazio": ["**{v}** caiu no vazio.", "**{v}** deu um passo além do mundo."],
    "explosao": ["**{v}** explodiu.", "**{v}** estava perto demais da explosão."],
    "fome": ["**{v}** morreu de fome.", "**{v}** esqueceu de comer."],
    "sufocou": ["**{v}** ficou preso(a) dentro de um bloco."],
    "raio": ["**{v}** foi atingido(a) por um raio."],
    "frio": ["**{v}** congelou."],
    "magia": ["**{v}** caiu vítima de magia."],
    "outro": ["**{v}** morreu.", "**{v}** não resistiu."],
}
MC_MORTE_LOCAL = "📍 {local}"
MC_STREAK_TITULO = "🔥 {nome} está imparável"
MC_STREAK_DESC = "**{nome}** está numa sequência de **{n}** kills sem morrer!"
MC_STREAK_FIM_TITULO = "💥 Sequência encerrada"
MC_STREAK_FIM_DESC = "**{matador}** acabou com a sequência de **{n}** kills de **{vitima}**."
MC_NIVEL_TITULO = "⬆️ {nome} subiu de nível"
MC_NIVEL_DESC = "**{nome}** chegou ao nível **{nivel}** · {rank}"
MC_CONQUISTA_TITULO = "🏅 Conquista de {nome}"
MC_CONQUISTA_DESC = "**{nome}** ganhou **{conquista}**."
MC_MASMORRA_TITULO = "⚔️ {nome} derrubou {chefe}!"
MC_MASMORRA_DESC = "**{nome}** derrotou **{chefe}** no **andar {andar}** em **{tempo}**, {mortes}."
MC_MASMORRA_SEM_MORRER = "sem morrer nenhuma vez 🛡️"
MC_MASMORRA_MORTES = "depois de {n} morte(s)"
MC_MASMORRA_PRIMEIRO = "\n🦊 Primeira vez: **Selo da Cauda** do andar {andar} conquistado."
MC_MASMORRA_POSICAO = "\n🏆 **{posicao}º** no ranking de velocidade do andar {andar}."
MC_CLA_CRIADO_TITULO = "🏰 Nasce um clã"
MC_CLA_CRIADO_DESC = "**[{tag}] {nome}** foi fundado por **{fundador}**."
MC_CLA_EXTINTO_TITULO = "🪦 Um clã se despede"
MC_CLA_EXTINTO_DESC = "**[{tag}] {nome}** deixou de existir."
MC_CLA_EXTINTO_VIDA = "Viveu por **{dias}** dia(s) · **{membros}** membro(s) no fim"
MC_GUERRA_INICIO_TITULO = "⚔️ Começou uma guerra"
MC_GUERRA_INICIO_DESC = "**[{a}]** declarou guerra a **[{b}]**."
MC_GUERRA_APOSTA = "💰 Aposta: **{valor}**"
MC_GUERRA_CTF = "🚩 Capture a bandeira ligado"
MC_GUERRA_FIM_TITULO = "🏁 A guerra acabou"
MC_GUERRA_FIM_VENCEU = "**[{vencedor}]** venceu **[{perdedor}]** por **{pa} × {pb}**."
MC_GUERRA_FIM_EMPATE = "**[{a}]** e **[{b}]** empataram em **{pa} × {pb}**."
MC_GUERRA_MOTIVOS = {"tempo": "acabou o tempo", "staff": "encerrada pela staff", "dono": "decidida pelo dono", "rendicao": "rendição", "dissolvido": "um clã se desfez", "cancelada": "cancelada pelo dono"}
MC_GUERRA_PREMIO = "🏆 Prêmio: **{valor}**"
MC_GUERRA_CACADOR = "🎯 Caçador da guerra: **{nome}** ({n} abates)"
MC_GUERRA_CAPTURAS = "🚩 Capturas: **{a}** × **{b}**"
MC_HISTORICO_TITULO = "📖 Histórico da Vulpus"

# ---- login (canal log-in)
MC_LOGIN_ENTROU_TITULO = "🔓 Login"
MC_LOGIN_ENTROU_DESC = "**{nome}** entrou no servidor como {discord}."
MC_LOGIN_SAIU_TITULO = "🔒 Logout"
MC_LOGIN_SAIU_DESC = "**{nome}** saiu do servidor."
MC_LOGIN_VINCULADO_TITULO = "🔗 Conta ligada"
MC_LOGIN_VINCULADO_DESC = "{discord} ligou a conta **{nome}** do Minecraft."
MC_LOGIN_DESVINCULADO_TITULO = "⛔ Conta desvinculada"
MC_LOGIN_DESVINCULADO_DESC = "{discord} perdeu o vínculo com **{nome}**. Quem fez: {staff}."
MC_LOGIN_FALHA_TITULO = "⚠️ Código recusado"
MC_LOGIN_FALHA_DESC = "{discord} tentou um código que não existe ou venceu."
MC_LOGIN_CAMPO_NIVEL = "Nível"
MC_LOGIN_CAMPO_CAUDAS = "Caudas"
MC_LOGIN_CAMPO_SESSAO = "Sessão"
MC_LOGIN_CAMPO_DISCORD = "Discord"
MC_LOGIN_CAMPO_MC = "Minecraft"

# ---- painel do canal ip-e-porta
MC_IP_TITULO = "🦊 Entre na Vulpus"
MC_IP_DESC = "O servidor de **Minecraft Bedrock** da toca: celular, console e Windows. Copie o endereço, cole no jogo e venha jogar com a gente!"
MC_IP_CAMPO_PRINCIPAL = "🌐 Servidor principal"
MC_IP_CAMPO_ALTERNATIVO = "🔁 Servidor alternativo"
MC_IP_VALOR = "```\nIP:    {ip}\nPorta: {porta}\n```"
MC_IP_CAMPO_COMO = "📱 Como entrar"
MC_IP_COMO = (
    "1. Abra o Minecraft e vá em **Jogar → Servidores**\n"
    "2. Toque em **Adicionar servidor** e preencha o **IP** e a **porta**\n"
    "3. Entre. Na primeira vez a tela fica preta com um **código**\n"
    "4. No Discord, use **/minecraft vincular** (ou o botão no canal {login}) e digite o código"
)
MC_IP_CAMPO_STATUS = "📊 Agora"
MC_IP_STATUS_ON = "🟢 **Online** · **{n}/{max}** jogando"
MC_IP_STATUS_ON_LISTA = "\n{lista}"
MC_IP_STATUS_OFF = "🔴 **Fora do ar** ou sem resposta agora"
MC_IP_STATUS_VAZIO = "\n*Ninguém por aqui ainda. Seja o primeiro!*"
MC_IP_CAMPO_RAPIDO = "⚡ Entrada rápida"
MC_IP_RAPIDO = (
    "Toque em **Abrir no Minecraft** aqui embaixo: o jogo já pergunta se você quer adicionar o servidor.\n"
    "Se não abrir, copie este link e cole no navegador do celular ou do computador:\n```\n{link}\n```"
)
MC_BOTAO_ABRIR = "Abrir no Minecraft"
MC_BOTAO_ABRIR_ALT = "Servidor alternativo"
MC_ONLINE_NOME = "「💚」【⟬ Há {n} pessoas onlines! ⟭】"
MC_ONLINE_NOME_UM = "「💚」【⟬ Há 1 pessoa online! ⟭】"
MC_OFFLINE_NOME = "「💔」【⟬ Há 0 pessoas onlines! ⟭】"
MC_IP_CAMPO_VERSAO = "🧩 Versão"
MC_IP_VERSAO = "Minecraft **Bedrock**. Entre com a versão mais nova do jogo."
MC_IP_RODAPE = "Atualizado a cada poucos minutos"

# ---- painel do canal log-in
MC_LOGINP_TITULO = "🔐 Login da Vulpus"
MC_LOGINP_DESC = (
    "Para jogar no servidor você precisa **ligar sua conta do Minecraft à do Discord**. É rápido, é uma vez só e "
    "ainda **soma suas Caudas e seu XP** dos dois lugares!"
)
MC_LOGINP_CAMPO_PASSOS = "✅ Passo a passo"
MC_LOGINP_PASSOS = (
    "1. Entre no servidor ({ip}). A tela fica preta e aparece um **código de 6 letras**\n"
    "2. Aqui neste canal, aperte **🔗 Vincular conta** e digite o código\n"
    "3. Pronto! A tela volta sozinha e você já pode jogar"
)
MC_LOGINP_CAMPO_VANTAGENS = "✨ O que muda"
MC_LOGINP_VANTAGENS = (
    "• **Caudas e XP** são os mesmos no jogo e no Discord\n"
    "• Seu **nível** vale nos dois lugares\n"
    "• Suas mensagens do jogo aparecem no {chat}\n"
    "• Sua conta fica protegida: ninguém joga com o seu nome sem passar por aqui"
)
MC_LOGINP_RODAPE = "Perdeu o código? Entre de novo no jogo para ver outro."
MC_BOTAO_VINCULAR = "Vincular conta"
MC_BOTAO_CONTA = "Minha conta"
MC_BOTAO_AJUDA = "Como funciona"
MC_MODAL_TITULO = "Ligar conta do Minecraft"
MC_MODAL_CAMPO = "Código da tela do jogo"
MC_MODAL_DICA = "Ex.: K7M2QX"
MC_AJUDA_TITULO = "❓ Como funciona o login"
MC_AJUDA_DESC = (
    "• O **código** aparece na tela preta do jogo e vale **15 minutos**. Entrou de novo? Um código novo aparece.\n"
    "• Uma conta do Minecraft para cada conta do Discord (e vice-versa).\n"
    "• Se o jogo não responder, espere um pouco: ele tenta de novo sozinho.\n"
    "• Trocou de nome no Xbox? Seu vínculo continua valendo.\n"
    "• Algo errado? Abra um tíquete que a staff te ajuda."
)
MC_OK_TITULO = "🦊 Conta ligada!"
MC_ERRO_TITULO = "⚠️ Não deu"
MC_CONTA_SEM_TITULO = "🔗 Você ainda não ligou uma conta"
MC_CONTA_SEM_DESC = "Entre no servidor, pegue o **código** da tela preta e use o botão **Vincular conta** aqui no canal."

# ---------------------------------------------------------------- visual dos cargos
CARGOS_VISUAL_TITULO = "🧹 Organizar cargos"
CARGOS_VISUAL_RODAPE = "Nada é apagado. Só nomes e separadores mudam."
CARGOS_VISUAL_NADA = "Tudo já está organizado. Nada a mudar. ✨"
CARGOS_VISUAL_OUTRO_SERVIDOR = "Este servidor não tem estilo de cargos configurado."
CARGOS_VISUAL_APLICANDO = "⏳ Aplicando, devagar para não sobrecarregar o Discord..."
CARGOS_VISUAL_FEITO = "✅ Pronto! **{renomeados}** cargo(s) renomeado(s), **{ajustados}** membro(s) ajustado(s)."
CARGOS_VISUAL_FALHAS = "⚠️ Falhou em: {lista}"  # {lista}


# ---- Kitsune controlado pelo jogo
MC_KITSUNE_DADO_TITULO = "🦊 Novo Kitsune"
MC_KITSUNE_DADO_DESC = "**{nome}** ganhou o selo **Kitsune**{prazo}."
MC_KITSUNE_PRAZO = " até {data} ({relativo})"
MC_KITSUNE_SEM_PRAZO = " sem prazo"
MC_KITSUNE_FIM_TITULO = "🍂 Fim do Kitsune"
MC_KITSUNE_FIM_EXPIROU = "O selo Kitsune de **{nome}** acabou."
MC_KITSUNE_FIM_TIRADO = "**{nome}** não é mais Kitsune."
MC_KITSUNE_CMD_TITULO = "🦊 Kitsune (quem manda é o jogo)"
MC_KITSUNE_CMD_COM = "✅ Com o selo no jogo ({n})"
MC_KITSUNE_CMD_LINHA = "{mencao} · {mc} · {prazo}"
MC_KITSUNE_CMD_SO_CARGO = "⚠️ Têm o cargo no Discord mas não o selo no jogo ({n})"
MC_KITSUNE_CMD_SO_CARGO_LINHA = "{mencao} · {situacao}"
MC_KITSUNE_CMD_SEM_CONTA = "não ligou a conta"
MC_KITSUNE_CMD_SEM_SELO = "ligou a conta ({mc}), mas está sem selo"
MC_KITSUNE_CMD_NADA = "Ninguém por aqui."
MC_KITSUNE_CMD_RODAPE = "O selo só se dá e se tira dentro do jogo (Painel de Dono → Kitsune com prazo). O cargo do Discord segue sozinho."
MC_KITSUNE_SEM_PRAZO_LINHA = "sem prazo"
MC_KITSUNE_ATE_LINHA = "até {data} ({relativo})"


# ---------------------------------------------------------------- apoio por PIX (Kitsune e doações)
APOIO_TITULO = "💖 Ajude a toca a continuar de pé"
APOIO_DESC = (
    "A hospedagem do servidor é paga todo mês do bolso do dono. Quem ajuda mantém as luzes acesas. 🦊\n\n"
    "• **Virar Kitsune:** {kitsune_preco} por mês, pelo tempo que quiser. O selo e o cargo chegam na hora.\n"
    "• **Doar:** qualquer valor a partir de {doacao_min}. Vai para a meta do mês.\n\n"
    "É tudo por **PIX**, sem sair do Discord. Doação **não dá vantagem no jogo**.\n\n"
    + KITSUNE_PERDA_AVISO
)
APOIO_RODAPE = "Obrigada, de coração, a cada pessoa que ajuda. 🧡"
APOIO_BOTAO_KITSUNE = "Virar Kitsune"
APOIO_BOTAO_DOAR = "Doar"
APOIO_BOTAO_METAS = "Ver metas"
APOIO_METAS_TITULO = "🎯 Metas"
APOIO_SEM_METAS = "Nenhuma meta ativa agora. Mas qualquer ajuda é bem-vinda! 💖"
APOIO_META_LINHA = "{barra} **{pct}%**\n{arrecadado} de {alvo}{prazo} · {apoiadores} apoiador(es)"
APOIO_META_PRAZO = " · até {data}"
APOIO_META_DESCRICAO = "_{descricao}_\n"
APOIO_MES = "📅 Neste mês a toca recebeu **{valor}**. Obrigada!"
APOIO_RECENTES = "💬 Últimas doações"
APOIO_RECENTE_LINHA = "**{nome}** · {valor}"
APOIO_ANONIMO = "Alguém especial"

APOIO_DESLIGADO = "O apoio por PIX está desligado agora."
APOIO_SEM_PROVEDOR = "O PIX ainda não foi ligado (falta a chave do Mercado Pago). Avise o dono."
APOIO_VALOR_INVALIDO = "O valor tem que ser um número inteiro de reais entre {minimo} e {maximo}."
APOIO_MUITOS_PENDENTES = "Você já tem {n} cobranças esperando pagamento. Pague, ou espere elas expirarem."
APOIO_ERRO_PIX = "Não consegui gerar o PIX agora. Tente de novo daqui a pouco; se continuar, avise a staff."
APOIO_ESCOLHA_MESES = "🦊 Quantos meses de Kitsune?"
APOIO_ESCOLHA_DESC = (
    "Cada mês custa **{preco}** e dura **{dias} dias**. Se você já é Kitsune, o tempo novo é somado ao que você tem.\n\n"
    + KITSUNE_PERDA_AVISO
)
APOIO_MESES_OPCAO = "{n} mês(es) · {valor}"
APOIO_MESES_PLACEHOLDER = "Escolha o tempo"

PIX_TITULO_KITSUNE = "🦊 Kitsune por {meses} mês(es)"
PIX_TITULO_DOACAO = "💖 Doação"
PIX_DESC = (
    "Valor: **{valor}**\n\n"
    "**Como pagar:** abra o app do seu banco, vá em **PIX → Pix Copia e Cola** e cole o código abaixo "
    "(ou leia o QR code). Confira o valor e o nome antes de confirmar.\n\n"
    "Vale até {expira}. Quando o pagamento cair, eu libero **na hora**, não precisa avisar ninguém."
)
PIX_DESC_KITSUNE = PIX_DESC + "\n\n" + KITSUNE_PERDA_AVISO
PIX_CAMPO_CODIGO = "📋 Copia e Cola"
PIX_BOTAO_COPIAR = "Copiar o código"
PIX_BOTAO_CONFERIR = "Já paguei"
PIX_BOTAO_CANCELAR = "Cancelar"
PIX_AINDA_NAO = "Ainda não vi o pagamento. Pode levar alguns segundos depois de pagar; eu aviso assim que cair. 🦊"
PIX_JA_PAGO = "Esse pagamento já foi confirmado. 💖"
PIX_CANCELADO = "Cobrança cancelada. Se você já tiver pago, me avise na staff que eu confiro."
PIX_NAO_E_SEU = "Essa cobrança não é sua."
PIX_EXPIROU = "Essa cobrança expirou. Gere outra com `/kitsune` ou `/doar`."

PAGO_KITSUNE_DM = (
    "🦊 **Pagamento confirmado!** Você agora é **Kitsune** até **{data}** ({relativo}).\n"
    "{jogo}\n"
    "⚠️ " + KITSUNE_PERDA_AVISO_CURTO + " (veja as regras)."
)
PAGO_KITSUNE_JOGO_LIGADO = "No jogo o selo chega na próxima vez que você entrar ou em até 1 minuto, se já estiver online."
PAGO_KITSUNE_JOGO_SEM_CONTA = "Para o selo aparecer no Minecraft, ligue sua conta com `/minecraft vincular`."
PAGO_DOACAO_DM = "💖 **Doação recebida:** {valor}. Muito obrigada por ajudar a toca a continuar de pé! 🧡"
PAGO_META_COMPLETA = "🎉 **Meta batida:** {titulo}! Obrigada a todo mundo que ajudou. 🧡"
PAGO_MURAL = "💖 **{nome}** doou **{valor}**{meta}!{mensagem}"
PAGO_MURAL_META = " para a meta **{titulo}**"
PAGO_MURAL_MENSAGEM = "\n> {mensagem}"
PAGO_MURAL_KITSUNE = "🦊 **{nome}** virou Kitsune! Obrigada por apoiar a toca."
APOIO_REENVIAR_SEM_CANAL = "Não achei o canal dos apoiadores nem o de doações. Use `/apoio configurar`."
APOIO_REENVIAR_OK = "Pronto: {n} agradecimento(s) repostado(s) em {canal}."
PAGO_LOG_VALOR_DIFERENTE = "Pagamento {id} chegou com valor diferente (esperado {esperado}, veio {veio}). Não liberei nada; confira no Mercado Pago."
PAGO_LOG_DEVOLVIDO = "O pagamento {id} ({tipo}, {valor}) foi devolvido ou contestado no Mercado Pago. Confira se precisa tirar o Kitsune."

DOAR_MODAL_TITULO = "Doar por PIX"
DOAR_MODAL_VALOR = "Valor em reais (ex.: 10)"
DOAR_MODAL_MENSAGEM = "Mensagem para o mural (opcional)"
DOAR_MODAL_ANONIMO = "Aparecer como anônimo? (sim ou não)"

META_CRIADA = "🎯 Meta **{titulo}** criada (id `{id}`): {alvo}. As doações novas já entram nela."
META_EDITADA = "Meta `{id}` atualizada."
META_ENCERRADA = "Meta `{id}` encerrada."
META_NAO_ACHADA = "Não achei a meta `{id}` (ou ela já foi encerrada)."
META_VALOR_INVALIDO = "O valor da meta tem que ser um número inteiro de reais, de 1 a 1.000.000."
META_PRAZO_INVALIDO = "O prazo é em dias, de 1 a 3650 (0 = sem prazo)."
META_NADA_PARA_EDITAR = "Diga pelo menos uma coisa para mudar."
META_LISTA_TITULO = "🎯 Metas"
META_LISTA_LINHA = "`{id}` · **{titulo}** · {arrecadado} / {alvo}"
META_LISTA_ENCERRADAS = "Encerradas há pouco"
META_FIM_CONCLUIDA = "concluída"
META_FIM_PRAZO = "prazo acabou"
META_FIM_ENCERRADA = "encerrada pela staff"
META_PRAZO_ACABOU = "⏰ O prazo da meta **{titulo}** acabou ({arrecadado} de {alvo})."

APOIO_ADMIN_TITULO = "💳 Pagamentos recentes"
APOIO_ADMIN_VAZIO = "Nenhum pagamento confirmado ainda."
APOIO_ADMIN_LINHA = "`{id}` · {tipo} · {valor} · <@{user}> · {quando}"
APOIO_ADMIN_TIPO = {"kitsune": "🦊 Kitsune", "doacao": "💖 Doação"}
APOIO_ADMIN_TOTAIS = "Mês: **{mes}** (Kitsune {kitsune}, doações {doacoes}) · Total: **{total}**"
APOIO_PAINEL_PUBLICADO = "Painel de apoio publicado em {canal}."
APOIO_PAINEL_SEM_CANAL = "Defina o canal **Doações e metas** no `/setup` primeiro."
APOIO_CONFERIDO = "Conferi {n} pagamento(s) pendente(s)."
APOIO_LOG_EXPIRADOS = "{n} cobrança(s) PIX expiraram sem pagamento."


# ---- /apoio configurar (cria o canal, publica os painéis e confere o Kitsune)
APOIO_CFG_TITULO = "🛠️ Apoio e Kitsune: conferência"
APOIO_CFG_OK = "✅ {texto}"
APOIO_CFG_AVISO = "⚠️ {texto}"
APOIO_CFG_ERRO = "❌ {texto}"
APOIO_CFG_CANAL_CRIADO = "Criei o canal {canal} (leitura para todos, só a staff escreve) e guardei no `/setup`."
APOIO_CFG_CANAL_EXISTE = "Canal de doações: {canal}."
APOIO_CFG_CANAL_FALHOU = "Não consegui criar o canal de doações (preciso da permissão **Gerenciar Canais**). Crie um e escolha em `/setup` → Canais → Doações e metas."
APOIO_CFG_PERMISSAO_FALHOU = "Criei o canal mas não consegui ajustar as permissões: {detalhe}"
APOIO_CFG_PAINEL_OK = "Painel de apoio (metas e botões) publicado em {canal}."
APOIO_CFG_PAINEL_FALHOU = "Não consegui publicar o painel de apoio."
APOIO_CFG_KITSUNE_PAINEL_OK = "Painel **Seja um Kitsune** atualizado em {canal} (com o botão de compra)."
APOIO_CFG_KITSUNE_PAINEL_SEM_CANAL = "O canal do painel Seja um Kitsune não está definido (`/setup` → Canais → Kitsune); sem ele os botões de compra só aparecem no canal de doações."
APOIO_CFG_PIX_OK = "PIX ligado: a chave do Mercado Pago está configurada."
APOIO_CFG_PIX_SEM_CHAVE = "PIX desligado: falta a variável `MERCADOPAGO_ACCESS_TOKEN` no Railway."
APOIO_CFG_AJUSTE_DESLIGADO = "O apoio está desligado em `/ajustes` (`apoio_ligado` = 0)."
APOIO_CFG_AVISOS_AUTOMATICOS = "Aviso automático do Mercado Pago: {estado}."
APOIO_CFG_WEBHOOK_URL = "configurado (`PUBLIC_BASE_URL` definida)"
APOIO_CFG_WEBHOOK_SEM_URL = "sem `PUBLIC_BASE_URL` (a Kiza confere a cada 15 s do mesmo jeito)"
APOIO_CFG_ASSINATURA_SIM = "assinatura secreta do webhook configurada"
APOIO_CFG_ASSINATURA_NAO = "sem `MERCADOPAGO_WEBHOOK_SECRET` (funciona, mas não confere a assinatura)"
APOIO_CFG_CARGO_OK = "Cargo Kitsune {cargo}: pode ser dado e tirado por mim."
APOIO_CFG_CARGO_SEM = "O cargo Kitsune não está configurado ou não existe neste servidor (`/setup` → Cargos base → Kitsune)."
APOIO_CFG_CARGO_GERENCIADO = (
    "O cargo {cargo} é **gerenciado pelo Discord** (cargo automático de booster ou de integração). Eu não consigo dar nem tirar esse cargo, "
    "e quem dá boost continua recebendo. Crie um cargo comum chamado Kitsune e escolha ele em `/setup` → Cargos base → Kitsune."
)
APOIO_CFG_CARGO_ALTO = "O cargo {cargo} está **acima do meu cargo**: arraste o cargo da Kiza para cima dele em Configurações do servidor → Cargos."
APOIO_CFG_BOOSTERS = "{n} booster(s) têm o cargo Kitsune. Se não era a intenção, o cargo some deles quando o selo não for confirmado (só vale para quem ligou a conta do jogo)."
APOIO_CFG_BOOSTER_SEM = "Nenhum booster está recebendo Kitsune de graça."
APOIO_CFG_SELOS = "Kitsunes pelo jogo ou por compra: {n}."
APOIO_CFG_METAS = "Metas ativas: {n}. Crie com `/meta criar`."
APOIO_CFG_APOIADOR = "Cargo Apoiador: {estado}."
APOIO_CFG_APOIADOR_SIM = "configurado ({cargo})"
APOIO_CFG_APOIADOR_NAO = "não configurado (opcional, em `/setup` → Cargos base)"


# ---- metas com imagem e prévia
META_PREVIA = "👀 **Prévia.** É assim que a meta vai aparecer no painel. Confira e confirme para criar."
META_PREVIA_BOTAO_CRIAR = "Criar meta"
META_PREVIA_BOTAO_EDITAR = "Editar"
META_PREVIA_BOTAO_SEM_IMAGEM = "Tirar imagem"
META_PREVIA_BOTAO_CANCELAR = "Cancelar"
META_PREVIA_CANCELADA = "Prévia cancelada. Nada foi criado."
META_PREVIA_EXPIROU = "A prévia expirou (10 min). Rode `/meta criar` de novo."
META_PREVIA_NAO_E_SUA = "Essa prévia é de outra pessoa."
META_PREVIA_JA_CRIADA = "Essa meta já foi criada."
META_EDITAR_MODAL = "Editar a meta"
META_EDITAR_TITULO = "Título"
META_EDITAR_DESCRICAO = "Descrição (opcional)"
META_EDITAR_VALOR = "Valor da meta em reais"
META_EDITAR_PRAZO = "Prazo em dias (0 = sem prazo)"
META_EDITAR_COR = "Cor em hexadecimal (ex.: #F28C38; vazio = padrão)"
META_IMAGEM_INVALIDA = "A imagem precisa ser PNG, JPG, WEBP ou GIF."
META_IMAGEM_GRANDE = "A imagem é grande demais ({tamanho}). O máximo é {maximo}: reduza e envie de novo."
META_COR_INVALIDA = "Cor inválida. Use 6 dígitos hexadecimais, como #F28C38."
META_PRAZO_CAMPO_INVALIDO = "O prazo precisa ser um número de dias entre 0 e 3650."
META_VALOR_CAMPO_INVALIDO = "O valor da meta precisa ser um número inteiro de reais, de 1 a 1.000.000."
META_IMAGEM_REMOVIDA = "Imagem da meta `{id}` removida."


# ---- caixinhas
CAIXA_TITULO = "🐷 Caixinhas"
CAIXA_AVISO = "O dinheiro de verdade fica todo na conta do Mercado Pago; aqui é só a conta de quanto é de quê."
CAIXA_LINHA = "{icone} **{nome}**: entrou {entrou} · saiu {saiu} · **saldo {saldo}**"
CAIXA_ICONE = {"kitsune": "🦊", "geral": "💖", "meta": "🎯"}
CAIXA_ENCERRADA = " (meta encerrada)"
CAIXA_TOTAL = "Total: entrou **{entrou}** · saiu **{saiu}** · saldo **{saldo}**"
CAIXA_GASTOS = "Últimos gastos"
CAIXA_GASTO_LINHA = "`{id}` · {valor} · {caixinha} · {motivo} · <t:{quando}:d>"
CAIXA_GASTO_REGISTRADO = "Gasto `{id}` registrado: {valor} da caixinha **{caixinha}** ({motivo}). Saldo agora: {saldo}."
CAIXA_GASTO_APAGADO = "Gasto `{id}` apagado."
CAIXA_GASTO_NAO_ACHADO = "Não achei o gasto `{id}`."
CAIXA_NAO_ACHADA = "Não achei essa caixinha. Use uma das opções que aparecem ao digitar."
CAIXA_VALOR_INVALIDO = "O valor do gasto precisa ser um número positivo em reais (ex.: 59,63)."
CAIXA_SEM_SALDO = "Atenção: a caixinha **{caixinha}** ficou com saldo negativo ({saldo}). Registrei mesmo assim."
CAIXA_GERAL_SEM_META = "💖 Doação geral (sem meta)"
DOAR_ONDE_TITULO = "💖 Para onde vai a doação?"
DOAR_ONDE_DESC = "Escolha a meta que você quer ajudar, ou a **caixinha geral**."
DOAR_ONDE_PLACEHOLDER = "Escolha para onde vai"

# --- Chat de proximidade (voz) ---
PROX_SEM_PERMISSAO = "Não consegui criar ou fechar a categoria, a sala ou o cargo **🎧 Em jogo**. Me dê as permissões **Gerenciar canais**, **Gerenciar cargos** e **Mover membros** (com o cargo da Kiza acima do cargo \"Em jogo\") e tente de novo."
PROX_CONFIGURADO = (
    "Pronto! Entre em {entrada} para falar por proximidade: quem estiver a até **{distancia} blocos** de você no jogo cai na mesma sala. "
    "Precisa ter a conta ligada (`/minecraft vincular`) e **estar dentro do jogo**: as salas ficam escondidas de quem não está jogando, e quem não está no jogo é desconectado. "
    "Para parar de ser movido, use `/proximidade pausar`."
)
PROX_FORA_DO_JOGO = "🎧 A call de proximidade é só para quem está **dentro do jogo** com a conta ligada (`/minecraft vincular`). Entre no servidor de Minecraft e tente de novo."
PROX_STATUS_ACESSO = "Com acesso à call agora (no jogo): **{n}**"
PROX_PAUSADO = "Pausado: não vou mais te mover de sala. Use `/proximidade retomar` para voltar."
PROX_RETOMADO = "Voltei a te mover de sala por proximidade quando você estiver na sala de entrada."
PROX_STATUS_TITULO = "🎧 Chat de proximidade"
PROX_STATUS_LIGADA = "Ligado: **{estado}**"
PROX_STATUS_SEM_CANAIS = "Ainda não há sala de entrada. Use `/proximidade configurar`."
PROX_STATUS_ENTRADA = "Entrada: {sala} ({n} pessoa(s))"
PROX_STATUS_SALA = "{sala}: {quem}"
PROX_STATUS_VISTO = "Última posição recebida do jogo: {quando}"
PROX_STATUS_AJUSTES = "Entra a **{entrar}** blocos, sai a **{sair}**, espera **{espera}** s entre movimentos."


# --- Convide um amigo ---
CONVITE_DESLIGADO = "O programa de convites está desligado no momento."
CONVITE_SEM_PERMISSAO = "Não consegui criar o seu link. Me dê a permissão **Gerenciar servidor** e **Criar convite** e tente de novo."
CONVITE_SEM_CANAL = "Não achei um canal para criar o seu link. Fale com a staff."
CONVITE_TITULO = "🦊 Convide um amigo"
CONVITE_DESC = (
    "Seu link pessoal: {link}\n\n"
    "Quando quem entrar por ele **ficar {horas} h no servidor, ligar a conta do Minecraft (`/minecraft vincular`) e chegar ao nível {nivel}**, "
    "vocês dois ganham: **você {premio}** e **seu amigo {premio_novato}**.\n"
    "Vale em até **{dias} dias** depois da entrada, para contas com mais de {conta_dias} dias, e cada pessoa só rende uma vez. "
    "Teto de **{teto} prêmios por mês** para quem convida."
)
CONVITE_STATS = "Aguardando: **{pendentes}** · Já valeram: **{pagos}** · Ganho no total: **{ganho}**"
CONVITE_STATS_TETO = "Neste mês: **{mes}/{teto}** prêmios."
CONVITE_RANKING_TITULO = "🏆 Quem mais trouxe amigos"
CONVITE_RANKING_LINHA = "**{pos}.** {quem}: {pagos} amigo(s)"
CONVITE_RANKING_VAZIO = "Ninguém trouxe amigos ainda. Use `/convidar`!"
CONVITE_DM_CONVIDANTE = "🦊 Seu amigo **{amigo}** completou o caminho (tempo, conta do Minecraft e nível). Você ganhou **{premio}**!"
CONVITE_DM_CONVIDANTE_TETO = "🦊 Seu amigo **{amigo}** completou o caminho, mas você já chegou ao teto de prêmios deste mês. Ele ganhou o dele!"
CONVITE_DM_NOVATO = "🦊 Você completou o caminho de boas-vindas e ganhou **{premio}**! Obrigada por vir, {convidante} te trouxe."
CONVITE_LOG_TITULO = "Convite premiado"
CONVITE_LOG_DESC = "{convidante} convidou {amigo}: convidante {premio}, novato {premio_novato}."

# --- /online ---
MC_ONLINE_TITULO = "🟢 Quem está jogando"
MC_ONLINE_CONTAGEM = "**{n}/{max}** jogando agora"
MC_ONLINE_LINHA = "• {nome} ({discord})"
MC_ONLINE_VAZIO = "Ninguém por aqui agora (0/{max}). Seja o primeiro!"
MC_ONLINE_OFF = "🔴 O servidor está **fora do ar** ou sem resposta agora."


# --- Placares (#placares) ---
PLACAR_VAZIO = "*Ainda ninguém na lista. Quem será o primeiro?*"
PLACAR_RODAPE = "A Kiza confere a cada 30 minutos, edita quando algo muda e renova a data a cada hora"
PLACAR_VOZ_TITULO = "🎧 Mais tempo em call"
PLACAR_VOZ_DESC = "Quem mais conversou nas calls do servidor (com gente na sala e sem estar ensurdecido)."
PLACAR_SESSAO_TITULO = "⏱️ Maior jogada seguida"
PLACAR_SESSAO_DESC = "A maior sequência de Minecraft sem sair do servidor."
PLACAR_TOTAL_TITULO = "🕹️ Mais tempo de jogo"
PLACAR_TOTAL_DESC = "Quem mais passou tempo jogando Minecraft na Vulpus, somando tudo."
PLACAR_DUELOS_TITULO = "⚔️ Ranking de duelos"
PLACAR_DUELOS_DESC = "ELO do rankeado da temporada (no jogo: Atividades › Duelos). Só aparece quem terminou as 5 partidas de colocação."
PLACAR_ABATES_TITULO = "🗡️ Placar de kills PvP"
PLACAR_ABATES_DESC = "Os mesmos números do placar de kills do jogo: quem mais venceu outros jogadores no mundo (minigames e duelos não contam). A mesma dupla vale no máximo 3 vezes por hora."
PLACAR_REIS_TITULO = "👑 Os Três Reis"
PLACAR_REIS_DESC = (
    "O rei de cada dimensão é quem mais acumulou tempo nela desde o lançamento. "
    "**Mate um rei (outro jogador, fora do time dele) e roube metade do tempo dele.**"
)
PLACAR_REIS_DIMENSOES = (
    ("overworld", "🌿", "Overworld", "Verdant Regalia"),
    ("nether", "🔥", "Nether", "Infernal Sovereign"),
    ("end", "🌌", "The End", "Void Emperor"),
)
PLACAR_REIS_VAGO = "trono vazio, ninguém reina aqui ainda"
PLACAR_REIS_DESAFIANTE = "desafiante: {nome} ({tempo})"
PERFIL_DUELOS = "{div} · {elo} ELO ({v}V/{d}D)"
PERFIL_ABATES = "{k} kill(s) · {m} morte(s) em PvP"


# --- Mimos dos Kitsunes (sala de voz, votações, mural) ---
SO_KITSUNE = "Isso é um mimo só para **Kitsunes** 🦊. Veja como virar um no canal **seja-um-kitsune**."
SALA_SEM_CARGO = "Não achei o cargo Kitsune. Configure o cargo no `/setup` primeiro."
SALA_SEM_PERMISSAO = "Não consegui criar os canais. Me dê as permissões **Gerenciar canais**, **Gerenciar cargos** e **Mover membros** e tente de novo."
SALA_CONFIGURADA = "Pronto! Criei a categoria **🦊 Toca Kitsune** (só Kitsunes veem) com um chat e a sala **➕ Criar sala Kitsune**: quem entra nela ganha uma sala de voz só sua."
SALA_NOME_PADRAO = "Sala de {nome}"
SALA_NOME_INVALIDO = "Esse nome não serve. Use letras, números ou emojis (até 40)."
SALA_NOME_OK = "Pronto! Sua sala vai se chamar **{nome}**."
SALA_LIMITE_OK = "Pronto! Limite de **{n}** pessoas na sua sala."
VOTACAO_TITULO = "🗳️ {titulo}"
ENQUETE_TITULO = "📊 Enquete do servidor: {titulo}"
ENQUETE_ABERTA = "Só **Kitsunes** votam e o resultado vale como **sugestão** para a staff. Você pode trocar o seu voto até acabar ({quando})."
ENQUETE_ENCERRADA = "🔒 **Enquete encerrada.** O resultado foi registrado como sugestão da comunidade."
ENQUETE_THREAD = "💬 Conversa: {titulo}"
ENQUETE_SEM_VOTOS = "📊 **Enquete #{id} encerrada sem votos:** {titulo}\nNenhuma sugestão foi registrada."
ENQUETE_RESULTADO = (
    "📊 **Resultado da enquete #{id}:** {titulo}\n{linhas}\n\n🏆 {vencedora} com **{votos}** voto(s) ({pct}%).\n"
    "Isso entra como **sugestão da comunidade** para a staff avaliar."
)
ENQUETE_EMPATE = "**Empate** entre {opcoes}"
ENQUETE_VENCEDORA = "**{opcao}** venceu"
ENQUETE_CANAL_NOME = "📊・enquetes-do-servidor"
ENQUETE_CONFIGURADA = "Pronto! O canal {canal} está configurado: todo mundo lê, **só Kitsunes votam**, e `/votacao criar` posta lá por padrão."
ENQUETE_SEM_PERMISSAO = "Não consegui criar o canal. Confira se eu tenho a permissão de **gerenciar canais**."
ENQUETE_JA_EXISTE = "O canal de enquetes já existe: {canal}."
VOTACAO_ABERTA = "Só **Kitsunes** votam. Você pode trocar o seu voto até acabar ({quando})."
VOTACAO_ENCERRADA = "🔒 **Votação encerrada.** Obrigada por participar!"
VOTACAO_RODAPE = "{total} voto(s) até agora"
VOTACAO_OPCOES_INVALIDAS = "Preciso de **2 a 5 opções**, separadas por `;` e sem repetir."
VOTACAO_CRIADA = "Votação **#{id}** aberta em {canal}."
VOTACAO_NAO_ACHEI = "Não achei essa votação."
VOTACAO_JA_ENCERRADA = "Essa votação já tinha acabado."
VOTACAO_ENCERRADA_OK = "Votação **#{id}** encerrada."
VOTACAO_SO_KITSUNE = "Só **Kitsunes** votam nas votações da toca 🦊."
VOTACAO_ENCERROU = "Essa votação já acabou."
VOTACAO_IGUAL = "Você já votou nessa opção."
VOTACAO_VOTOU = "Voto registrado: **{opcao}**."
VOTACAO_TROCOU = "Voto trocado para **{opcao}**."
MURAL_TITULO = "🦊 Mural dos Kitsunes"
MURAL_DESC = "**{n}** Kitsunes ajudam a toca a seguir de pé. Obrigada de coração!"
MURAL_RODAPE = "Quer sair do mural? Use /mural sair"
MURAL_VAZIO = "*Ainda não há Kitsunes no mural. Que tal ser o primeiro?*"
MURAL_E_MAIS = " · e mais {n}"
MURAL_AGRADECIMENTO = "🧡 Mais um mês começou! Obrigada aos **{n} Kitsunes** que ajudam a toca a seguir de pé. Vocês fazem tudo isso existir."
MURAL_SAIU = "Pronto, tirei você do mural. Você continua Kitsune!"
MURAL_VOLTOU = "Seu nome voltou para o mural dos Kitsunes 🦊"

# ------------------------------------------------------------------ feedback e códigos de resgate
FEEDBACK_PAINEL_TITULO = "💬 Conte o que você achou da toca"
FEEDBACK_PAINEL_DESC = (
    "Sua opinião ajuda a toca a melhorar. Leva um minutinho.\n\n"
    "🎁 **Mandou o feedback e avaliou o servidor no DISBOARD? Ganha 1.000 {moeda} no Minecraft.** A recompensa é liberada pela staff, num tíquete."
)
FEEDBACK_PAINEL_RODAPE = "Precisa da conta do Minecraft ligada (/minecraft vincular) para resgatar."
FEEDBACK_BOTAO = "Dar meu feedback"
FEEDBACK_DESLIGADO = "O feedback está desligado por enquanto."
FEEDBACK_MODAL_TITULO = "Seu feedback"
FEEDBACK_CAMPO_NOTA = "Nota de 1 a 5"
FEEDBACK_CAMPO_TEXTO = "O que você achou do servidor?"
FEEDBACK_CAMPO_MELHORAR = "O que melhorar? (opcional)"
FEEDBACK_NOTA_INVALIDA = "A nota precisa ser um número de **1 a 5**."
FEEDBACK_CURTO = "Conte um pouquinho mais: o feedback precisa ter pelo menos **{min}** caracteres."
FEEDBACK_ESPERA = "Calma, tente de novo em {seg} segundos."
FEEDBACK_RECENTE = "Já recebi seu feedback há pouco tempo. Você pode mandar outro {quando}."
FEEDBACK_ERRO = "Não consegui guardar seu feedback agora. Tente de novo daqui a pouco."
FEEDBACK_SEM_CODIGO = "Obrigada pelo feedback, ele foi para a equipe! 🦊 Você já recebeu o seu código antes, então este não gera outro."
FEEDBACK_OBRIGADA = (
    "Obrigada pelo feedback, ele foi para a equipe! 🦊\n\n"
    "Que tal avaliar o servidor no **DISBOARD**? Role até o final da página e deixe sua avaliação: ajuda mais gente a conhecer a nossa família.\n"
    "{link}\n\n"
    "# 🎁 Quem avaliar ganha 1.000 {moeda} no Minecraft!\n"
    "A recompensa é entregue **depois** da avaliação. Para receber: abra um tíquete **receber feedback saldo** "
    "(botão abaixo) e a staff confere e libera o seu código.\n"
    "Precisa da conta do Minecraft ligada (`/minecraft vincular`)."
)
FEEDBACK_BOTAO_TICKET = "Abrir tíquete: receber feedback saldo"
FEEDBACK_DISBOARD = "https://disboard.org/pt-br/server/1549268882416734238"
FEEDBACK_LOG_TITULO = "💬 Novo feedback"
FEEDBACK_LOG_ACHOU = "O que achou"
FEEDBACK_LOG_MELHORAR = "O que melhorar"
FEEDBACK_SEM_CANAL = "Não achei o canal {canal}. Confira se ele existe e se eu enxergo."
FEEDBACK_FALTA_PERM = "Me falta permissão em {canal}: {perms}."
FEEDBACK_CONFIGURADO = "Pronto! O painel de feedback está em {canal}. Os feedbacks chegam em {destino}."
FEEDBACK_TICKET_SEM_FEEDBACK = "Você ainda não mandou um feedback. Use o botão em {canal} e depois peça o código aqui."
FEEDBACK_TICKET_JA_RECEBEU = "Você já recebeu o seu código de feedback antes: é um por pessoa."
FEEDBACK_TICKET_TITULO = "💰 Receber feedback saldo"
FEEDBACK_TICKET_DESC = (
    "{autor} mandou um feedback e pediu o código de 1.000 {moeda}.\n"
    "**Staff:** confira a avaliação no DISBOARD (https://disboard.org/pt-br/server/1549268882416734238) e clique em **Entregar código**."
)
FEEDBACK_ENTREGAR = "Entregar código"
FEEDBACK_RECUSAR = "Recusar"
FEEDBACK_SO_STAFF = "Só a staff entrega códigos."
FEEDBACK_SEM_PEDIDO = "Essa pessoa não tem feedback registrado."
FEEDBACK_ENTREGUE = (
    "{mencao}, aqui está o seu código de **1.000 {moeda}**:\n## `{codigo}`\n"
    "Resgate em **Miscelânea > Resgatar código** no Minecraft, ou com `/resgatar` no Discord. Vale 1 vez, até {validade}."
)
FEEDBACK_REENVIADO = "Esse código já tinha sido gerado, reenviei o mesmo."
FEEDBACK_ENTREGUE_FORA = "Código de {mencao}: `{codigo}` (vale 1 vez, só dessa pessoa). Passe para ela, ou peça que abra o tíquete."
FEEDBACK_RECUSADO = (
    "{mencao}, não consegui confirmar a sua avaliação no DISBOARD, então por enquanto não liberei o código. "
    "Avalie o servidor (role até o final da página) e abra um novo pedido depois."
)
FEEDBACK_LIBERAR_ALVO = "Esse membro não pediu código (sem feedback registrado)."

CODIGO_CRIADO = "Código criado: `{codigo}`\n{caudas} Caudas, {usos}, {validade}."
CODIGO_USOS_ILIMITADOS = "usos ilimitados"
CODIGO_USOS_N = "{n} uso(s)"
CODIGO_SEM_VALIDADE = "sem validade"
CODIGO_VALE_ATE = "vale até {quando}"
CODIGO_JA_EXISTE = "Esse código já existe. Escolha outro ou deixe em branco que eu gero um."
CODIGO_INVALIDO = "O código precisa ter de 4 a 40 letras, números ou hífens."
CODIGO_LISTA_TITULO = "🎟️ Códigos ({total})"
CODIGO_LISTA_VAZIA = "Ainda não há códigos."
CODIGO_LISTA_LINHA = "{estado} `{codigo}` · {caudas} Caudas · {usos} · {validade}{extra}"
CODIGO_DESATIVADO = "Código `{codigo}` desativado."
CODIGO_NAO_ACHEI = "Não achei esse código (ou ele já estava desativado)."
CODIGO_USOS_TITULO = "🎟️ Usos de {codigo}"
CODIGO_USOS_VAZIO = "Ninguém usou esse código ainda."
CODIGO_LOG = "🎟️ {mencao} resgatou `{codigo}` (+{caudas} Caudas, jogador {nome})."
# Mensagens de resgate (texto puro: o Discord e o jogo usam as mesmas)
CODIGO_OK = "+{caudas} Caudas! Resgate feito."
CODIGO_RESPOSTAS = {
    "nao_existe": "Esse código não existe ou não é seu. Confira se digitou certinho.",
    "inativo": "Esse código foi desativado.",
    "expirou": "Esse código expirou.",
    "esgotado": "Esse código já foi todo usado.",
    "ja_usou": "Você já resgatou esse código.",
    "muitas": "Muitas tentativas erradas. Espere 10 minutos e tente de novo.",
    "sem_vinculo": "Ligue sua conta do Minecraft primeiro: no Discord use /minecraft vincular com o código que aparece no jogo.",
}
CODIGO_RESGATAR_ERRO = "Não consegui resgatar agora. Tente de novo daqui a pouco."


# --- Apelido do Discord igual ao do jogo ([CLÃ] Apelido) ---
NICK_DESLIGADO_DONO = "A sincronia de apelido está desligada neste servidor."
NICK_LIGAR_OK = "Pronto! Meu apelido vai acompanhar o do jogo. Se você já jogou hoje, ele muda em instantes."
NICK_LIGAR_SEM_CONTA = "Ligue sua conta do Minecraft primeiro (`/minecraft vincular`)."
NICK_DESLIGAR_OK = "Pronto, parei de mexer no seu apelido e devolvi o que você tinha antes."
NICK_DESLIGAR_JA = "Você já tinha desligado. Para voltar: `/apelido-discord ligar`."
NICK_VER_TITULO = "🏷️ Seu apelido no Discord"
NICK_VER_LINHAS = (
    "Sincronia: **{estado}**\n"
    "No jogo: {jogo}\n"
    "Ficaria: {ficaria}\n"
    "Apelido de antes: {original}"
)  # {estado} {jogo} {ficaria} {original}
NICK_VER_ESTADO_LIGADA = "ligada"
NICK_VER_ESTADO_DESLIGADA = "desligada por você"
NICK_VER_ESTADO_SERVIDOR_OFF = "desligada pelo servidor"
NICK_VER_ESTADO_SUSPENSA = "pausada (não tenho permissão ou seu cargo é alto demais)"
NICK_VER_NADA = "nada ainda (entre no jogo para eu saber)"
NICK_VER_SEM = "(sem apelido)"
NICK_VER_NAO_MEXE = "eu não mexo"
NICK_NAO_ALTERA = "Eu não consigo mudar o apelido de {motivo}."  # {motivo}
NICK_MOTIVO_DONO = "dono do servidor"
NICK_MOTIVO_CARGO = "quem tem cargo igual ou acima do meu"
NICK_MOTIVO_PERMISSAO = "ninguém (me falta a permissão **Gerenciar Apelidos**)"
NICK_MOTIVO_BOT = "bots"
NICK_APLICAR_TODOS_BOTAO = "Aplicar a todos agora"
NICK_APLICAR_TODOS_SO_DONO = "Só o dono do servidor aplica a todos de uma vez."
NICK_APLICAR_TODOS_DESLIGADO = "A sincronia está desligada (nick_sinc_ligado = 0): ligue antes."
NICK_APLICAR_TODOS_OK = "Na fila: **{n}** pessoas. Vou mudando aos poucos para não estourar o limite do Discord."  # {n}
NICK_SETUP_TITULO = "🏷️ Apelido do Discord"
NICK_SETUP_RODAPE = "1) escolha o ajuste  2) mude o valor. Precisa da permissão Gerenciar Apelidos."
NICK_SETUP_SECAO_DESC = "Apelido igual ao do jogo, com o clã"


# --------------------------------------------------------------------------- administração (modo Staff, cargos do jogo)
ADM_CARGOS_NOME = {"staff_header": "Header Staff", "staff": "Staff", "helper_header": "Header Helper", "helper": "Helper"}
ADM_MODO_TITULO = "🛡️ Modo Staff"
ADM_MODO_ENTROU = "{quem} entrou no modo Staff (espectador, sem coordenadas)."
ADM_MODO_SAIU = "{quem} saiu do modo Staff e voltou ao lugar de antes. Ficou **{tempo}**."
ADM_MODO_TP = "{quem} foi até **{alvo}**."
ADM_SESSAO_ABERTA = "{quem} está no modo Staff (espectador, sem coordenadas)."
ADM_SESSAO_FECHADA = "{quem} usou o modo Staff por **{tempo}** e voltou ao lugar de antes."


# ---- Saudade: DMs para quem sumiu (só se a IA estiver fora do ar; o '|' separa os balões). {nome} {dias} {servidor}
SAUDADE_FRASES = {
    1: (
        "Oi, {nome}!|Faz uns {dias} dias que você não aparece por aqui e deu uma saudade. Tá tudo bem com você? 🦊",
        "Ei, {nome}, sumiu! Passei aqui só pra saber se tá tudo certo.|A toca ficou mais quieta sem você. Quando der, volta pra jogar com a gente?",
        "{nome}? Faz {dias} dias que não te vejo no {servidor}.|Aconteceu alguma coisa? Se quiser conversar, tô aqui.",
    ),
    2: (
        "Oi de novo, {nome}...|Já faz {dias} dias e eu ainda fico olhando pra ver se você entrou. Sinto bastante a sua falta.|Tá tudo bem mesmo? Se precisar de qualquer coisa, me chama.",
        "{nome}, passei de novo por aqui.|Tá meio vazio sem você no {servidor}. Quando você puder, volta? Eu fico feliz de verdade.",
    ),
    3: (
        "{nome}, essa vai ser a minha última mensagem, prometo.|Faz {dias} dias, então acho que você seguiu seu caminho, e tudo bem. Não quero te incomodar.|Obrigada por ter feito parte da toca todo esse tempo. Você deixou o {servidor} mais especial. 💛|Se um dia quiser voltar, a porta tá aberta e eu vou ficar muito feliz. Cuida de você!",
    ),
}
SAUDADE_RESPOSTAS = (
    "Que bom ter notícia sua! 🦊 Me conta como você tá?",
    "Fiquei feliz que você respondeu. Quando quiser voltar pra toca, a gente te recebe de braços abertos.",
    "Obrigada por responder, de coração. Tô por aqui se quiser conversar.",
)
# Despedida das palavras PRÓPRIAS (10ª mensagem do ciclo): só aparece quando o cérebro não consegue escrever a dele. '|' separa os balões. {nome} {servidor}
SAUDADE_DESPEDIDA_PRONTA = (
    "{nome}, acho que já usei todas as palavras que eu podia usar por enquanto.|Daqui pra frente vou voltar às minhas mensagens de sempre, mas queria que você soubesse que eu gostaria muito de te ver por aqui de novo.|O {servidor} ainda tem muita coisa pra descobrir. Quando você quiser voltar, eu estarei por aqui. ♡",
    "Ah... {nome}, cheguei no limite de mensagens que eu podia mandar do meu jeito nesta tentativa.|Vou precisar voltar às mensagens habituais, mas isso não muda o fato de que eu ia gostar de te ver por aí. O {servidor} segue cheio de coisa pra explorar.|Sem pressa nenhuma: quando quiser voltar, eu estou por aqui. ♡",
)
SAUDADE_PARAR = (
    "Tudo bem, entendi. Não te mando mais mensagem, prometo. Foi bom ter você por aqui, cuida de você! 💛",
    "Combinado, vou parar por aqui. Obrigada pelo tempo que você ficou com a gente. A porta fica aberta se mudar de ideia. 🦊",
)


# ---- Banimento unificado Discord <-> Minecraft (o ban no jogo é um kick repetido; a lista única fica no bot)
MOD_BAN_JOGO_NA_LISTA = "\n🎮 **{nick}** entrou na lista de banidos do Minecraft: é expulso toda vez que entrar (quem já está jogando sai em até 1 minuto)."  # {nick}
MOD_BAN_JOGO_JA = "\n🎮 **{nick}** já estava na lista de banidos do Minecraft."  # {nick}
MOD_BAN_JOGO_SEM_NICK = (
    "\n🎮 Não achei conta do Minecraft ligada a essa pessoa, então só o Discord foi banido. "
    "Se souber o nick, use `nick_minecraft` no `/ban` (ou `/ban-minecraft`)."
)
MOD_BAN_MC_OK = "✅ **{nick}** foi banido(a) do Minecraft (caso **#{numero}**). É expulso toda vez que entrar."  # {nick} {numero}
MOD_BAN_MC_JA = "🦊 **{nick}** já está banido(a) do Minecraft."  # {nick}
MOD_BAN_MC_DISCORD_OK = "\n🦊 A conta do Discord ligada ({usuario}) também foi banida."  # {usuario}
MOD_BAN_MC_DISCORD_FALHOU = "\n⚠️ Não consegui banir a conta do Discord ligada ({usuario}); banir à mão se for o caso."  # {usuario}
MOD_BAN_MC_SEM_DISCORD = "\n🦊 Sem conta do Discord ligada a esse nick: só o Minecraft foi banido."
MOD_BAN_MC_SEM_KITSUNE = "\n⚠️ Prova registrada, mas sem Discord ligado não há Kitsune para tirar."
MOD_UNBAN_MC_OK = "✅ **{nick}** foi desbanido(a) (caso **#{numero}**){discord}."  # {nick} {numero} {discord}
MOD_UNBAN_MC_DISCORD = " e a conta do Discord também"
MOD_UNBAN_MC_NADA = "🦊 Não achei banimento ativo para **{nick}** (nem na lista do Minecraft, nem no Discord)."  # {nick}
MOD_UNBAN_JOGO_ANEXO = "\n🎮 Também saiu da lista de banidos do Minecraft."
MOD_UNBAN_PRECISA = "🦊 Diga o **ID do Discord** ou o **nick do Minecraft** de quem será desbanido."
MOD_BAN_MANUAL_MOTIVO = "Banimento feito direto no Discord"
MOD_BANIDOS_VAZIO = "🦊 Ninguém banido agora. Lista limpinha!"
MOD_BANIDOS_TITULO = "🔨 Banidos (Discord e Minecraft)"
MOD_BANIDOS_LINHA = "**{nome}** {discord} · {origem} · <t:{quando}:d> · {motivo}"  # {nome} {discord} {origem} {quando} {motivo}
MOD_BAN_ORIGEM = {"discord": "pelo Discord", "jogo": "pelo jogo"}
MOD_BAN_JOGO_LOG_TITULO = "🎮 Banimento pelo jogo"
MOD_BAN_DM_JOGO_EXTRA = "Você também está banido(a) do servidor de Minecraft."


def reincidencia_aviso(ativos: int, limite: int) -> str:
    """Aviso à staff quando a pessoa chega a `limite` avisos válidos. O sistema CONTA e avisa; punir continua sendo decisão da staff."""
    return (
        f"\n🚨 **Reincidência:** {ativos} avisos válidos (a regra é {limite}). Pelas regras cabe **exílio permanente**: "
        "use `/exilar` sem duração (decisão da staff; antes revise os avisos com `/avisos` e anule os indevidos com `/remover-aviso`)."
    )

# Kiza: aviso (de vez em quando) para quem chama e não é Kitsune. Ela conversa de verdade só com Kitsunes.
KIZA_SO_KITSUNE = [
    "ah, papo longo comigo é coisa de Kitsune 🦊 dá uma olhada no /kitsune",
    "eu só consigo conversar direito com quem é Kitsune, viu? o /kitsune explica tudo",
    "conversa de verdade comigo é um mimo dos Kitsunes. tá no /kitsune se quiser",
]

# Guarda de identidade: quem imita o nome de alguém da equipe (ou de um membro antigo)
IDENTIDADE_MOTIVO = "Kiza: nome parecido com o de alguém da equipe"
IDENTIDADE_TITULO_EQUIPE = "🪞 Nome parecido com o de alguém da equipe"
IDENTIDADE_TITULO_ANTIGO = "🪞 Nome parecido com o de um membro antigo"
IDENTIDADE_DESC = "{membro} (conta criada {conta}) está com um nome muito parecido com o de {quem}. Pode ser coincidência: confira antes de agir."
IDENTIDADE_TROCOU = "O apelido dele(a) no servidor virou **Membro novo**; a pessoa pode escolher outro nome."
IDENTIDADE_DM = (
    "Oi! Seu apelido no servidor ficou parecido demais com o de alguém da equipe, então troquei para **Membro novo** para ninguém se confundir. "
    "Pode escolher outro nome quando quiser 🦊 Se foi engano, é só falar com a equipe."
)

# Boosters (quem impulsiona o servidor)
BOOSTER_ANUNCIO_TITULO = "💖 Mais um Booster na toca!"
BOOSTER_ANUNCIO_DESC = (
    "{mencao} acabou de **impulsionar o servidor**. Obrigada de coração, a toca fica mais bonita e mais forte com você 🦊\n\n"
    "Você ganhou o selo **✦ Booster** no chat do Minecraft, **+2 casas**, cores animadas, a **bandeira Booster**, a sua **frase de chegada** e a **Moldura Booster** na loja decorativa. "
    "Quer uma peça sob medida? Veja o painel em {painel}."
)
BOOSTER_PAINEL_TITULO = "💖 Seja um Booster"
BOOSTER_PAINEL_DESC = (
    "Impulsionou o servidor? Obrigada! Os Boosters ajudam a toca a ficar de pé e ganham mimos, **sem nenhuma vantagem em combate ou na economia**."
)
BOOSTER_PAINEL_CAMPOS = [
    ("✨ No Minecraft", "• Selo **✦ Booster** rosa no chat e mensagem em **branco rosado**\n• **2 cores de nome** e **2 de clã**, animadas, sem precisar de nível\n• **Bandeira Booster** para o seu clã\n• **Frase de chegada** escrita por você (com {{user}} para o seu nome)\n• **+2 casas** salvas e chegada com brilho\n• **Moldura Booster** (borda rosa exclusiva) na loja decorativa\nTudo no **Cantinho Booster**: `/vulpus:booster` ou Ajustes."),
    ("💬 No Discord", "• Anúncio de boas-vindas no canal dos apoiadores\n• Cargo de Booster em destaque\n• Prioridade nas sugestões de decoração e de itens"),
    ("🎁 Uma peça sob medida", "Uma vez por mês o Booster pode pedir **um cosmético feito para ele** (uma moldura, um bloco de decoração ou um tema de bandeira). Abra um ticket de **Dúvida** com o pedido e a ideia."),
    ("🔗 Como receber no jogo", "Ligue a conta do Minecraft com `/minecraft vincular`. O selo e os mimos chegam sozinhos em até 1 minuto, e saem sozinhos se o boost acabar."),
]
BOOSTER_PAINEL_RODAPE = "Booster é diferente de Kitsune: um apoia o servidor no Discord, o outro é o VIP cosmético por PIX. Dá para ter os dois."

TAG_PAINEL_TITULO = "🏷️ Use a tag da Toca"
TAG_PAINEL_DESC = (
    "A **tag do servidor** (**キツネ**) aparece ao lado do seu nome em qualquer canto do Discord. É de graça, vale para todo mundo e mostra de qual toca você é. "
    "Quem usa ganha o cargo {cargo} e um presente."
)
TAG_PAINEL_CAMPOS = [
    ("🐈‍⬛ Cargo Gaturno", "{cargo} é um cargo **preto e branco**, com **dois gatinhos em yin e yang** no ícone. Ele vem sozinho quando você liga a tag e **sai se você tirar a tag**."),
    ("🎁 Presente de boas-vindas", "**300 Caudas** e **100 XP**, uma vez só, na hora em que a Kiza ver a tag no seu perfil."),
    ("🧭 Como ativar", "1. **Configurações de usuário** do Discord → **Perfis**\n2. **Tag do servidor** → escolha a da **VULPUS**\n3. Deixe **ligada** e salve\n\nPelo celular: toque no nome do servidor e em **Adotar tag do servidor**.\nDepois toque no botão abaixo para a Kiza conferir na hora."),
]
TAG_PAINEL_RODAPE = "A Kiza também confere sozinha a cada 15 minutos. O cargo é só visual: não dá vantagem em nada."


# ============================================================================ mensagens variáveis da Kiza
# O catálogo mantém os textos por situação e sorteia no momento de cada envio.
_BASES_MENSAGENS = {
    "DROP_PEGO": [
        "🎉 {mencao} chegou primeiro e levou **{valor}** caudas!",
        "O drop agora tem dono: {mencao} guardou **{valor}** caudas no bolso.",
        "Nem deu tempo de piscar! {mencao} capturou **{valor}** caudas.",
        "A raposa testemunhou a coleta: {mencao} ficou com **{valor}** caudas.",
        "Missão relâmpago concluída por {mencao}: **{valor}** caudas resgatadas.",
        "O chão ficou vazio e {mencao} ficou mais rico em **{valor}** caudas.",
        "Uma mão rápida apareceu na toca: {mencao} pegou **{valor}** caudas.",
        "O prêmio encontrou seu caminho até {mencao}: **{valor}** caudas.",
        "{mencao} foi mais veloz que uma raposa descendo a colina e levou **{valor}**.",
        "Registro da coleta: {mencao} recuperou **{valor}** caudas do drop."
    ],
    "DROP_JA_PEGO": [
        "Esse drop já foi recolhido. A disputa acabou antes de você chegar.",
        "O prêmio saiu da pista! Outra raposa foi mais rápida desta vez.",
        "Ops, alguém já garantiu essas caudas. O chão está vazio.",
        "A janela fechou: o drop já tem um dono registrado.",
        "Chegou pertinho, mas o prêmio já foi resgatado por outra pessoa.",
        "A toca foi rápida hoje. Esse pacote já encontrou um bolso.",
        "Não sobrou nada para recolher; a coleta anterior foi confirmada.",
        "O botão não está atrasado, você está disputando com gente veloz. 😼",
        "As caudas já partiram. Fica de olho no próximo sinal!",
        "A raposa conferiu o registro: alguém já levou esse drop."
    ],
    "DROP_EXPIROU": [
        "O tempo acabou e ninguém veio buscar as caudas. Acho que ouvi meu nome...",
        "Drop encerrado! As caudas ficaram sem pretendente e voltaram para a toca.",
        "A espera terminou. Nenhuma raposa apareceu para reivindicar o prêmio.",
        "O pacote ficou aqui até o fim do prazo. Vou recolher antes que suma.",
        "Silêncio na disputa: o tempo passou e o drop não recebeu uma coleta.",
        "Ninguém alcançou o prêmio desta vez. A próxima oportunidade vem depois.",
        "A contagem zerou; as caudas não foram resgatadas por nenhum membro.",
        "O drop encerrou sua visita sem encontrar um novo dono.",
        "A toca dormiu no ponto e o prazo terminou. Recolhendo o pacote!",
        "Fim de jogo para este drop: ninguém confirmou a coleta a tempo."
    ],
    "DAILY_OK": [
        "🎁 Seu daily chegou: **{valor}** na conta! Sequência de **{streak}** dia(s); saldo atualizado: **{saldo}**.",
        "A recompensa de hoje foi entregue: **{valor}**. Você mantém **{streak}** dia(s) de sequência e tem **{saldo}**.",
        "Mais um dia de presença, mais caudas no bolso! **{valor}** recebidos; sequência: **{streak}**; saldo: **{saldo}**.",
        "A raposa abriu o baú diário para você: **{valor}**. Sua sequência está em **{streak}** e o saldo em **{saldo}**.",
        "Daily confirmado! Foram adicionados **{valor}**. Você chegou a **{streak}** dia(s) seguidos e soma **{saldo}**.",
        "Recompensa diária resgatada com sucesso: **{valor}**. Sequência atual: **{streak}**; total guardado: **{saldo}**.",
        "Seu esforço de aparecer hoje rendeu **{valor}**. A sequência marca **{streak}** dia(s), e seu saldo é **{saldo}**.",
        "A caixinha de hoje tinha **{valor}** esperando por você. Sequência: **{streak}** dia(s); saldo: **{saldo}**.",
        "Mais uma visita registrada na toca! Recebeu **{valor}**, completou **{streak}** dia(s) e agora tem **{saldo}**.",
        "Prontinho: seu prêmio diário de **{valor}** caiu na conta. Você está há **{streak}** dia(s) na sequência e tem **{saldo}**."
    ],
    "DAILY_JA": [
        "Seu daily de hoje já foi retirado do baú. O próximo abre amanhã.",
        "A recompensa diária já está na sua conta; não dá para abrir o mesmo baú duas vezes.",
        "Hoje você já passou por aqui para receber. Guarda a empolgação para amanhã!",
        "A raposa conferiu o livro-caixa: seu resgate de hoje está registrado.",
        "Esse prêmio já foi coletado. Volta depois da virada do dia para o próximo.",
        "Sem segundo saque hoje, espertinho. Seu daily já foi entregue!",
        "A caixinha diária está vazia para sua conta. Amanhã tem outra.",
        "O sistema marcou seu resgate de hoje como concluído. Nos vemos amanhã!",
        "Você já pegou a recompensa de hoje. Não adianta sacudir o baú. 😼",
        "Daily usado! A próxima visita premiada fica para o próximo dia."
    ],
    "SALDO": [
        "{emoji} O saldo de **{nome}** está em **{saldo}**.",
        "Conferi a carteira de {nome}: encontrei **{saldo}**. {emoji}",
        "Extrato rápido da toca — {nome}: **{saldo}** {emoji}",
        "A conta de {nome} registra **{saldo}** neste momento. {emoji}",
        "Olha o que aparece no seu livro-caixa, {nome}: **{saldo}**. {emoji}",
        "Consulta concluída: **{saldo}** disponíveis para {nome}. {emoji}",
        "A raposa fez as contas. {nome} tem **{saldo}** guardadas. {emoji}",
        "Carteira aberta, números conferidos: {nome} soma **{saldo}**. {emoji}",
        "Seu cofrinho digital informa **{saldo}**, {nome}. {emoji}",
        "Registro atual da economia: **{saldo}** na conta de {nome}. {emoji}"
    ],
    "PAGAR_OK": [
        "💸 Transferência concluída: {de} enviou **{valor}** para {para}!",
        "Caudas em movimento! {de} mandou **{valor}** para {para}.",
        "A operação foi confirmada: {para} recebeu **{valor}** de {de}.",
        "O envelope chegou ao destino. {de} transferiu **{valor}** para {para}.",
        "Pagamento registrado com sucesso — {de} → {para}: **{valor}**.",
        "A raposa carimbou a transferência: {para} recebeu **{valor}** de {de}.",
        "Negócio fechado! {de} compartilhou **{valor}** com {para}.",
        "O saldo mudou de mãos: {de} enviou **{valor}** para {para}.",
        "Transferência entregue sem tropeços: {para} recebeu **{valor}**.",
        "Tudo certo na toca: {de} pagou **{valor}** para {para}."
    ],
    "PAGAR_SEM_SALDO": [
        "Sua carteira não tem caudas suficientes para concluir essa transferência.",
        "O cofrinho não alcança esse valor. Confira o saldo antes de tentar de novo.",
        "A operação parou por falta de saldo; nenhuma cauda foi transferida.",
        "Tem mais vontade de pagar do que caudas disponíveis por aí. 😅",
        "A conta não fecha: seu saldo atual é menor que o valor solicitado.",
        "Não consegui enviar o pagamento porque faltam caudas na sua carteira.",
        "O banco da toca recusou a operação: saldo insuficiente.",
        "Segura essa transferência por enquanto; sua carteira não cobre o total.",
        "Nenhuma moeda saiu da conta. Primeiro, é preciso ter o valor disponível.",
        "A raposa conferiu duas vezes: ainda faltam caudas para esse pagamento."
    ],
    "PAGAR_INVALIDO": [
        "Escolha outra pessoa: não consigo processar pagamento para você mesmo ou para bots.",
        "Esse destinatário não pode receber a transferência. Selecione outro membro.",
        "A operação precisa de outra pessoa na ponta de recebimento; você ou um bot não valem.",
        "Esse pagamento não pode seguir com esse alvo. Escolha um membro diferente.",
        "A raposa barrou essa rota: transfira para outra pessoa, não para si mesmo nem para bots.",
        "Destino inválido para transferência. Procure uma conta de membro de verdade.",
        "O caixa da toca não faz pagamentos circulares nem envia para bots. Tente outro alvo.",
        "Esse destinatário não atende às regras do /pagar. Escolha outra pessoa.",
        "Não dá para mandar caudas para a própria carteira. Selecione outro membro.",
        "A transferência foi interrompida porque o destinatário escolhido não é válido."
    ],
    "PAGAR_LIMITE": [
        "O teto por transferência é **{max}**. Divida o pagamento se isso fizer sentido.",
        "Esse valor ultrapassa o limite permitido: o máximo é **{max}**.",
        "A operação passou do teto da toca. Você pode enviar até **{max}** por vez.",
        "Segura a quantia! O limite de cada pagamento está definido em **{max}**.",
        "O caixa não autoriza uma transferência acima de **{max}**.",
        "Esse envio excede o máximo por operação, que é **{max}**.",
        "A raposa precisa respeitar o limite configurado: **{max}** por pagamento.",
        "Valor acima do permitido. O limite atual para uma transferência é **{max}**.",
        "A conta não pode movimentar tudo isso de uma vez; o teto é **{max}**.",
        "O pagamento foi barrado pelo limite de segurança de **{max}**."
    ],
    "PAGAR_DESTINO_NAO_MEMBRO": [
        "Essa pessoa ainda não aceitou as regras e não está liberada como membro da toca.",
        "O destinatário precisa ser membro verificado do servidor para receber caudas.",
        "Ainda não posso entregar o pagamento: essa conta não consta como membro ativo.",
        "Primeiro essa pessoa precisa entrar oficialmente na toca; depois a transferência funciona.",
        "A conta escolhida ainda não concluiu a verificação do servidor.",
        "O caixa só transfere para membros liberados. Esse destino ainda não foi verificado.",
        "Essa pessoa precisa aceitar as regras antes de participar da economia.",
        "Não encontrei o destinatário entre os membros autorizados a usar a economia.",
        "A transferência ficou retida: o alvo ainda não é membro verificado.",
        "Avise a pessoa para concluir a verificação. Depois disso, tente o pagamento novamente."
    ],
    "ECON_ADMIN_DAR": [
        "✅ Crédito administrativo aplicado: **{valor}** para {alvo}. Novo saldo: **{saldo}**.",
        "Ajuste concluído. {alvo} recebeu **{valor}** e agora tem **{saldo}**.",
        "Caudas adicionadas à conta de {alvo}: **{valor}**. Saldo atualizado: **{saldo}**.",
        "O livro-caixa foi atualizado: +**{valor}** para {alvo}; total atual **{saldo}**.",
        "Operação administrativa registrada. {alvo} agora possui **{saldo}**, após receber **{valor}**.",
        "Crédito lançado com sucesso para {alvo}: **{valor}**. A carteira soma **{saldo}**.",
        "A raposa conferiu o ajuste: {alvo} recebeu **{valor}**. Saldo final: **{saldo}**.",
        "Entrada administrativa confirmada — beneficiário {alvo}, valor **{valor}**, saldo **{saldo}**.",
        "Tudo certo: acrescentei **{valor}** à conta de {alvo}. O saldo agora é **{saldo}**.",
        "Movimentação concluída sem erro. {alvo}: +**{valor}**; disponível: **{saldo}**."
    ],
    "ECON_ADMIN_TIRAR": [
        "✅ Débito administrativo aplicado: **{valor}** retirados de {alvo}. Novo saldo: **{saldo}**.",
        "Ajuste concluído. Foram removidos **{valor}** de {alvo}; saldo atual: **{saldo}**.",
        "A conta de {alvo} foi atualizada em **{valor}**. Restante: **{saldo}**.",
        "O livro-caixa registrou a retirada de **{valor}** de {alvo}. Saldo: **{saldo}**.",
        "Movimentação administrativa concluída para {alvo}: **{valor}** retirados; total **{saldo}**.",
        "Débito lançado com sucesso. {alvo} ficou com **{saldo}** após a retirada de **{valor}**.",
        "A raposa confirmou o ajuste: menos **{valor}** para {alvo}. Saldo final: **{saldo}**.",
        "Retirada registrada. A carteira de {alvo} agora mostra **{saldo}**.",
        "Operação concluída: **{valor}** saíram da conta de {alvo}; restam **{saldo}**.",
        "Tudo atualizado no caixa da toca. {alvo}: -**{valor}**; disponível: **{saldo}**."
    ],
    "XP_NIVEL_UP": [
        "🌟 {mencao} alcançou o **nível {nivel}**! A trilha de experiência continua.",
        "Novo marco na jornada: {mencao} chegou ao **nível {nivel}**. Boa!",
        "A toca tem alguém evoluindo: {mencao} agora está no **nível {nivel}**!",
        "{mencao} avançou mais um degrau e conquistou o **nível {nivel}**. ✨",
        "Pode comemorar: {mencao} desbloqueou o **nível {nivel}**!",
        "O esforço apareceu no placar. {mencao} subiu para o **nível {nivel}**.",
        "Alerta de evolução! {mencao} acaba de alcançar o **nível {nivel}**. 🦊",
        "{mencao} deixou o nível anterior para trás e chegou ao **nível {nivel}**!",
        "Mais experiência, mais história: {mencao} está no **nível {nivel}** agora.",
        "Olha só esse progresso: {mencao} acaba de bater o **nível {nivel}**!"
    ]
}

_FECHOS_MENSAGENS = {
    "DROP_PEGO": [
        "A velocidade hoje estava afiada.",
        "O próximo drop vai ter concorrência, hein.",
        "Guarde bem; a toca já está de olho no próximo.",
        "A sorte passou correndo e deixou um prêmio.",
        "Até eu fiquei surpresa com essa rapidez.",
        "Vitória pequena, alegria grande!",
        "Só não gaste tudo em petiscos de raposa.",
        "A disputa foi curta, mas o reflexo foi bonito.",
        "Pode comemorar, essa coleta foi sua.",
        "A raposa registra e segue patrulhando."
    ],
    "DROP_JA_PEGO": [
        "Na próxima, não desgrude do chat.",
        "O reflexo da comunidade está em dia.",
        "Outro drop pode aparecer quando menos esperar.",
        "A toca não costuma esperar muito.",
        "Olhos atentos rendem mais que dedos nervosos.",
        "A raposa não controla a velocidade dos outros.",
        "Tente de novo quando surgir outro aviso.",
        "O prêmio já seguiu viagem.",
        "Fica por perto que a próxima disputa pode ser sua.",
        "Hoje alguém acordou ligeiro."
    ],
    "DROP_EXPIROU": [
        "Vou deixar o chat respirar até a próxima.",
        "A próxima rodada pode encontrar alguém mais atento.",
        "Nem todo tesouro encontra aventureiro.",
        "A toca continua aberta para a próxima chance.",
        "Pelo menos ninguém precisou disputar por ele.",
        "Hora de preparar outro pacote.",
        "Fica o aviso: quando aparecer, é bom agir.",
        "A patrulha recolheu tudo em segurança.",
        "Talvez o próximo tenha mais sorte.",
        "A aventura segue, mesmo sem vencedor."
    ],
    "DAILY_OK": [
        "Seu cofrinho agradece a visita.",
        "Consistência também merece recompensa.",
        "Aparecer na toca vale a pena, né?",
        "Amanhã tem outra oportunidade.",
        "Não esqueça de voltar para manter o ritmo.",
        "Uma raposa organizada aprova esse hábito.",
        "A economia está de olho no seu progresso.",
        "Guarde uma parte e aproveite outra.",
        "A sequência está ficando respeitável.",
        "O calendário da toca marcou presença."
    ],
    "DAILY_JA": [
        "O relógio da toca precisa virar o dia.",
        "Deixa um pouco de trabalho para amanhã.",
        "Eu prometo que o baú não vai fugir.",
        "A contagem diária já foi encerrada para você.",
        "Volte quando a data mudar no servidor.",
        "Não adianta pedir bis para o mesmo prêmio.",
        "Seu registro está certinho por aqui.",
        "Até raposa precisa respeitar o calendário.",
        "O próximo presente tem hora para chegar.",
        "Pode guardar o clique para amanhã."
    ],
    "SALDO": [
        "A carteira está consultada, sem truques.",
        "Agora você já sabe o tamanho do cofrinho.",
        "Número conferido no caixa da toca.",
        "Sem esconderijo secreto nessa consulta.",
        "Esse é o retrato do saldo neste instante.",
        "A raposa devolve os números e sai de fininho.",
        "Use com sabedoria — ou pelo menos com criatividade.",
        "O extrato não mente, só não julga.",
        "Uma consulta rápida, como prometido.",
        "Pronto, pode voltar aos seus planos."
    ],
    "PAGAR_OK": [
        "A amizade agradece; o extrato também.",
        "Tudo registrado no livro da economia.",
        "Confere com a outra pessoa se chegou direitinho.",
        "A raposa acompanhou o trajeto até o destino.",
        "Nenhuma cauda ficou pelo caminho.",
        "Que esse envio resolva alguma coisa boa.",
        "A operação ficou guardada no histórico.",
        "A toca confirma a entrega.",
        "Transferir com cuidado é uma arte.",
        "Feito! O caixa já pode descansar."
    ],
    "PAGAR_SEM_SALDO": [
        "Uma olhada no /saldo pode ajudar.",
        "Melhor conferir a carteira antes de insistir.",
        "Nenhuma movimentação foi realizada.",
        "A operação continua segura, sem débito parcial.",
        "Talvez seja hora de buscar algumas caudas.",
        "O caixa não trabalha com saldo imaginário.",
        "Seu pagamento ficou apenas no planejamento.",
        "Quando o saldo permitir, a gente tenta de novo.",
        "Sem pressão: primeiro abasteça o cofrinho.",
        "A raposa prefere contas que fecham."
    ],
    "PAGAR_INVALIDO": [
        "A regra existe para evitar transferência sem sentido.",
        "Nenhuma cauda saiu da sua conta.",
        "Escolha um destinatário elegível e tente novamente.",
        "O caixa não abriu uma operação para esse alvo.",
        "Seu saldo permanece exatamente como estava.",
        "A validação aconteceu antes de qualquer movimentação.",
        "A economia da toca precisa de duas contas diferentes.",
        "Não houve alteração no banco de dados.",
        "A raposa prefere um destino válido.",
        "Faça a escolha novamente com calma."
    ],
    "PAGAR_LIMITE": [
        "O valor não foi movimentado.",
        "O limite evita transferências grandes demais de uma vez.",
        "Nenhuma cauda saiu da sua conta.",
        "Uma quantia menor pode ser enviada normalmente.",
        "A regra vale para todas as contas do servidor.",
        "A configuração atual do caixa continua ativa.",
        "A raposa conferiu o teto antes de autorizar.",
        "O pagamento foi barrado antes de qualquer débito.",
        "Tente ajustar o valor informado.",
        "O sistema manteve sua carteira intacta."
    ],
    "PAGAR_DESTINO_NAO_MEMBRO": [
        "Nenhuma movimentação foi feita.",
        "A verificação protege a economia contra contas não liberadas.",
        "A conta de origem continua intacta.",
        "A pessoa pode concluir a entrada pelo canal de verificação.",
        "Depois da liberação, o pagamento poderá ser tentado novamente.",
        "Não foi criado nenhum registro de transferência.",
        "A toca precisa reconhecer o membro antes de abrir a carteira.",
        "A raposa só entrega caudas para quem faz parte da comunidade.",
        "O bloqueio aconteceu antes de qualquer alteração no saldo.",
        "É um passo de segurança, não uma bronca."
    ],
    "ECON_ADMIN_DAR": [
        "A movimentação ficou registrada para auditoria.",
        "O saldo foi atualizado no banco da economia.",
        "A conta recebeu o crédito integral.",
        "A operação administrativa foi concluída.",
        "O histórico mantém o ajuste identificado.",
        "Nenhum outro dado da conta foi alterado.",
        "A raposa conferiu o valor depois do lançamento.",
        "O novo total já está disponível.",
        "Ajuste finalizado sem mexer nas demais funcionalidades.",
        "O caixa confirma o lançamento."
    ],
    "ECON_ADMIN_TIRAR": [
        "A movimentação ficou registrada para auditoria.",
        "O saldo foi atualizado no banco da economia.",
        "A retirada respeitou a regra de não deixar saldo negativo.",
        "A operação administrativa foi concluída.",
        "O histórico mantém o ajuste identificado.",
        "Nenhum outro dado da conta foi alterado.",
        "A raposa conferiu o valor depois do lançamento.",
        "O novo total já está disponível.",
        "Ajuste finalizado sem mexer nas demais funcionalidades.",
        "O caixa confirma a retirada."
    ],
    "XP_NIVEL_UP": [
        "Cada conversa e conquista ajudou a chegar até aqui.",
        "A próxima etapa já está chamando.",
        "A evolução não passou despercebida pela raposa.",
        "Esse progresso merece um momento de comemoração.",
        "Continue explorando; ainda tem muita coisa pela frente.",
        "A comunidade ganhou mais uma história para acompanhar.",
        "Agora quero ver até onde você chega.",
        "Mais um degrau vencido na jornada.",
        "Seu esforço está aparecendo no perfil.",
        "Não pare agora: a toca ainda guarda desafios."
    ]
}

MENSAGENS_VARIAVEIS = {
    chave: list(dict.fromkeys(f"{base} {fecho}" for base in bases_chave for fecho in _FECHOS_MENSAGENS[chave]))
    for chave, bases_chave in _BASES_MENSAGENS.items()
}
_ULTIMA_MENSAGEM_POR_SITUACAO: dict[str, str] = {}


def mensagem(chave: str, **valores: object) -> str:
    """Sorteia uma mensagem contextual em tempo de uso, sem repetição consecutiva por situação."""
    opcoes = MENSAGENS_VARIAVEIS[chave]
    ultima = _ULTIMA_MENSAGEM_POR_SITUACAO.get(chave)
    candidatas = [opcao for opcao in opcoes if opcao != ultima] or opcoes
    escolhida = random.choice(candidatas)
    _ULTIMA_MENSAGEM_POR_SITUACAO[chave] = escolhida
    return escolhida.format_map(valores)


def resumo_mensagens_variaveis() -> dict[str, int]:
    """Quantidade de opções disponíveis em cada situação, para auditoria e testes."""
    return {chave: len(opcoes) for chave, opcoes in MENSAGENS_VARIAVEIS.items()}


# ---------------------------------------------------------------- /info (o que a Kiza sabe de você: tempo de jogo, maior sessão, call e placares)
DESC_INFO = "Mostra o seu tempo de jogo, a maior sessão, o tempo em call e a sua posição nos placares."
INFO_TITULO = "ℹ️ Info de {nome}"
INFO_SO_EQUIPE = "Só a equipe (Helper ou acima) vê a info de outra pessoa. Para ver a sua, use `/info` sem escolher ninguém."
INFO_SEM_VINCULO = (
    "A conta do jogo não está ligada ao Discord, então não sei qual nick é {voce}. "
    "Quem não liga a conta só aparece nos placares pelo nick do jogo (e só se estiver no TOP). "
    "Para ligar: entre no servidor, pegue o código na tela e use `/minecraft vincular`."
)
INFO_SEM_TEMPO = (
    "Ainda não tenho tempo de jogo de **{nick}**. O servidor avisa a cada minuto quem está online: entre e jogue um pouco "
    "(se você mudou de nick, a contagem começa de novo no nick novo)."
)
INFO_CAMPO_JOGO = "🎮 Minecraft ({nick})"
INFO_LINHA_TOTAL = "⏱️ Tempo de jogo total: **{valor}**"
INFO_LINHA_MAIOR = "🏆 Maior sessão seguida: **{valor}**"
INFO_LINHA_AGORA = "🟢 Jogando agora: sessão de **{valor}** até aqui"
INFO_LINHA_VISTO = "🕒 Visto jogando por último: {quando}"
INFO_CAMPO_CALL = "🎙️ Call"
INFO_LINHA_CALL = "Tempo em call: **{valor}**"
INFO_CALL_NADA = "Ainda sem tempo em call (vale qualquer sala de voz, menos AFK, com gente e sem estar ensurdecido)."
INFO_CAMPO_POSICAO = "📊 Posição nos placares"
INFO_POS_DENTRO = "{nome}: **#{posicao}** de {total} (no TOP {top})"
INFO_POS_FORA = "{nome}: **#{posicao}** de {total} (para entrar no TOP {top} faltam **{falta}**)"
INFO_POS_NOMES = {"total": "Tempo de jogo", "maior": "Maior sessão", "call": "Tempo em call"}
INFO_CAMPO_PLACAR = "👀 Você aparece no placar?"
INFO_PLACAR_PRIVADO = "Não: seu perfil público está desligado no site e este servidor respeita isso nos placares do Discord. Para voltar, ligue em Minha conta, no site."
INFO_PLACAR_PRIVADO_SO_SITE = "No Discord sim (se estiver no TOP). O seu perfil público está desligado, então o **site** esconde você."
INFO_PLACAR_ESCONDIDO = "Só quando entrar no TOP {top} de algum placar."
INFO_PLACAR_APARECE = "Sim, você está no TOP {top} de pelo menos um placar."
INFO_RODAPE = "Só você vê esta mensagem. Os placares são atualizados a cada 30 minutos."
