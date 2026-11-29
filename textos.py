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
TICKET_SEM_PAINEL = "🦊 O painel de tickets ainda não foi configurado."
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
MOD_TIMEOUT_INVALIDO = "🦊 Duração inválida. Exemplos: `10m`, `2h`, `1d`, `1h30m` (mínimo 10s, máximo 28 dias)."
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
        "📦 As juke
