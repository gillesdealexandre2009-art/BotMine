"""Textos da Central de Divulgação (voz da Kiza). Regras e painel são só o padrão: o dono pode trocar as regras com /divulgacao regras."""
from __future__ import annotations

SO_APROVADOR = "Isso é só de quem aprova os pedidos da Central de Divulgação. 🦊"
SO_DO_DONO_DO_PEDIDO = "Esse pedido não é seu. 🦊"
NAO_E_SEU = "Essa lista é só sua: não dá para ver pedidos de outras pessoas."

# ------------------------------------------------------------------ painel fixo (publicações por link)
PAINEL_TITULO = "📣 Publicações da VULPUS"
PAINEL_DESC = (
    "Fez um vídeo da VULPUS? **Posta onde você quiser e cola o link aqui!** 🦊\n\n"
    "**1.** Poste o vídeo na **sua rede** (YouTube, TikTok, Instagram, X, Twitch, Kick...) e escreva **VULPUS** no título, na descrição ou nas hashtags.\n"
    "**2.** Cole o **link** aqui no canal ou use o botão **Enviar link**.\n"
    "**3.** A Kiza confere, **baixa o vídeo com o título** e compartilha com a galera. ✅\n\n"
    "Só entra vídeo que fale da **VULPUS** (até {minutos} min). Quem não fala é removido, com o motivo."
)
PAINEL_CARGOS_TITULO = "✨ Cargos de Criador"
PAINEL_CARGOS_RODAPE = "Degradê só de enfeite, **sem permissões**. A Kiza dá o cargo sozinha assim que o vídeo é aprovado."
PAINEL_RODAPE = "Kiza · Publicações da VULPUS"
BOTAO_ENVIAR = "Enviar link"
BOTAO_CARGOS = "Cargos de criador"
BOTAO_MEUS = "Meus vídeos"
BOTAO_REGRAS = "Regras"
BOTAO_POSTAR = "Postar vídeo"  # fluxo antigo (conta oficial), só pelo /divulgar
BOTAO_PREMIOS = "Recompensas"

CARGOS_PRIVADO_TITULO = "🏅 Seus cargos de Criador"
CARGOS_PRIVADO_SEM = "Você ainda não tem nenhum. Compartilhe um vídeo da VULPUS e ele aparece aqui. 🦊"
CARGOS_PRIVADO_TEM = "✅ Você tem"
CARGOS_PRIVADO_FALTA = "⬜ Falta"
VIDEOS_TITULO = "🎬 Seus vídeos compartilhados"
VIDEOS_VAZIO = "Você ainda não compartilhou nenhum vídeo. Cole o link aqui no canal (ou use **Enviar link**)."
VIDEOS_LINHA = "{emoji} [{titulo}]({url}) · <t:{quando}:R>"

# ------------------------------------------------------------------ regras (padrão)
REGRAS_TITULO = "📜 Regras das Publicações"
REGRAS_PADRAO = (
    "**O que pode compartilhar**\n"
    "• Vídeo **seu**, publicado na sua rede (YouTube, TikTok, Instagram, X, Twitch, Kick...), que fale da **VULPUS**: partidas, construções, momentos, eventos.\n"
    "• O nome **VULPUS** precisa estar no título, na descrição, nas hashtags ou na legenda do vídeo. A Kiza não analisa imagem nem áudio.\n\n"
    "**Como funciona**\n"
    "1. Cole o **link** no canal (ou use **Enviar link**).\n"
    "2. A Kiza lê o vídeo. Falou da VULPUS? Ela **baixa com o título** e compartilha, e você ganha o cargo de **Criador** e o da plataforma.\n"
    "3. Não falou? O link é removido e você recebe o motivo. Pode mandar de novo com o nome certo.\n"
    "4. Limites: até **{minutos} min** de vídeo. O mesmo vídeo entra **uma vez só**.\n\n"
    "**O que será recusado**\n"
    "• Vídeo de outra pessoa sem autorização, ofensas, discriminação, conteúdo sexual, golpes ou divulgação de outros servidores.\n"
    "• Dados pessoais de alguém sem consentimento.\n"
    "• Visualização comprada, bot ou qualquer manipulação.\n\n"
    "**Cargos de Criador**\n"
    "Degradê de enfeite, sem permissões. Quem posta em **3 redes diferentes** ganha o **Multiplataforma**."
)

# ------------------------------------------------------------------ recompensas
PREMIOS_TITULO = "🎁 Recompensas da Central de Divulgação"
PREMIOS_SEM = "Ainda não há recompensas configuradas. Quando houver, elas aparecem aqui."
PREMIOS_LINHA_AO_PUBLICAR = "• **{nome}**: {premio}, quando o vídeo é aprovado, publicado e a equipe confirma."
PREMIOS_LINHA_META = "• **{nome}**: {premio} ao chegar a **{meta}** visualizações em até {dias} dias."
PREMIOS_LEGENDA = (
    "\n\n**Como a recompensa anda**\n"
    "**Prevista**: vale para o seu vídeo desde o registro da publicação.\n"
    "**Aguardando aprovação**: você bateu a meta e a equipe vai confirmar.\n"
    "**Entregue**: já está na sua conta. A recompensa de cada vídeo é fixada **quando a publicação é registrada** e não muda depois."
)
PREMIOS_SUAS = "\n\n**As suas:** {previstas} prevista(s) · {aguardando} aguardando aprovação · {entregues} entregue(s)"

# ------------------------------------------------------------------ envio
ENVIO_ESCOLHA = (
    "Vamos lá! 🦊 Escolha a **plataforma** onde o vídeo vai ser publicado e diga se ele é **seu** ou se você tem **autorização** de quem criou."
)
ENVIO_SEL_PLATAFORMA = "Plataforma"
ENVIO_SEL_AUTORIA = "De quem é o vídeo?"
ENVIO_BOTAO_PREENCHER = "Preencher os dados"
ENVIO_MODAL_TITULO = "Dados da publicação"
ENVIO_CAMPO_USUARIO = "Seu @ na plataforma (se tiver)"
ENVIO_CAMPO_LEGENDA = "Legenda completa"
ENVIO_CAMPO_HASHTAGS = "Hashtags"
ENVIO_CAMPO_MUSICA = "Música ou áudio (se tiver)"
ENVIO_CAMPO_CRIADOR = "Criador original (@usuario)"
ENVIO_CAMPO_CRIADOR_OBRIGATORIO = "Criador original (@usuario) - obrigatório"
ENVIO_CRIADOR_OBRIGATORIO = "Como o vídeo é de outra pessoa, preciso do **@ do criador original** para os créditos. Tente de novo. 🦊"
ENVIO_LEGENDA_CURTA = "A legenda precisa ter pelo menos 3 caracteres."
ENVIO_USUARIO_INVALIDO = "O @ da plataforma tem letras, números, ponto ou _ (até 40). Confere e tenta de novo."
ENVIO_CRIADOR_INVALIDO = "O @ do criador tem letras, números, ponto ou _ (até 40). Confere e tenta de novo."
ENVIO_DADOS_OK = (
    "✅ **Dados salvos!** Agora falta o vídeo:\n"
    "use **`/divulgar`** e anexe o arquivo (se for grande demais para o Discord, cole um link em `link`). Você tem **2 horas**.\n"
    "Quer deixar uma observação ou sugerir uma meta de visualizações? Use o botão abaixo (opcional)."
)
ENVIO_BOTAO_EXTRAS = "Observações e meta (opcional)"
ENVIO_EXTRAS_TITULO = "Observações e meta"
ENVIO_CAMPO_OBS = "Observações para a equipe"
ENVIO_CAMPO_META = "Meta de visualizações que você quer"
ENVIO_EXTRAS_OK = "✅ Anotado! Agora é só usar **`/divulgar`** com o arquivo."
ENVIO_META_INVALIDA = "A meta precisa ser um número inteiro (ex.: 1000). Tente de novo."
ENVIO_SEM_RASCUNHO = "Não achei um pedido em preparo. Clique em **Postar vídeo** no painel, preencha os dados e volte aqui. 🦊"
ENVIO_SEM_ARQUIVO = "Preciso do vídeo: anexe o **arquivo** ou, se for grande demais, cole um **link** (https) dele."
ENVIO_ARQUIVO_INVALIDO = "Esse arquivo não parece um vídeo (use mp4, mov, m4v ou webm)."
ENVIO_ARQUIVO_GRANDE = "Esse vídeo tem **{tamanho}** e o máximo que consigo receber é **{limite}**. Comprima o vídeo ou envie um **link** (https) dele em `link`."
ENVIO_LINK_INVALIDO = "Esse link não serve: use um endereço **https** do arquivo (Drive, Dropbox, etc.), sem senha no endereço."
ENVIO_CAPA_INVALIDA = "A capa precisa ser uma imagem (png, jpg ou webp) de até 8 MB."
ENVIO_FALHA_LER = "Não consegui baixar o arquivo do Discord agora. Tente de novo em instantes."
ENVIO_LIMITE_PENDENTES = "Você já tem **{n}** pedido(s) esperando análise. Espere a equipe responder para mandar outro. 🦊"
ENVIO_LIMITE_DIA = "Você já enviou **{n}** vídeo(s) nas últimas 24 h. Amanhã você manda mais!"
ENVIO_SEM_DESTINO = "A Central ainda está sendo preparada pela equipe. Tente de novo mais tarde. 🦊"
ENVIO_FALHA_ENCAMINHAR = "Não consegui entregar seu pedido para a equipe agora. Nada foi gasto do seu limite: tente de novo em instantes."
ENVIO_OK = (
    "🎬 **Pedido #{id} enviado!** Está **aguardando análise**.\n"
    "Eu te aviso por mensagem privada quando a equipe responder. Para acompanhar, use **Verificar meus vídeos** no painel."
)
ENVIO_AVISO_DM = "\n\n⚠️ Se suas mensagens privadas estiverem fechadas, abra-as para eu conseguir te avisar."
ENVIO_AVISO_ARQUIVO_PERDIDO = (
    "\n\n⚠️ Não consegui guardar uma cópia do arquivo (grande demais para o envio interno). A equipe vai usar o link do Discord enquanto ele "
    "valer; se pedirem de novo, mande um **link** (https)."
)

# ------------------------------------------------------------------ mensagens para quem aprova
ADM_TITULO = "📥 Pedido de divulgação #{id}"
ADM_REENVIO = "🔁 Pedido #{id} reenviado (revisão {rev})"
ADM_CAMPO_PARTICIPANTE = "Participante"
ADM_CAMPO_PLATAFORMA = "Plataforma"
ADM_CAMPO_AUTORIA = "Autoria"
ADM_CAMPO_CRIADOR = "Criador original (créditos)"
ADM_CAMPO_USUARIO = "Perfil de quem enviou"
ADM_CAMPO_LEGENDA = "Legenda"
ADM_CAMPO_HASHTAGS = "Hashtags"
ADM_CAMPO_MUSICA = "Música / áudio"
ADM_CAMPO_META = "Meta sugerida"
ADM_CAMPO_OBS = "Observações"
ADM_CAMPO_ARQUIVO = "Arquivo"
ADM_CAMPO_ESTADO = "Estado"
ADM_AUTORIA_PROPRIA = "✅ O próprio participante diz ser o autor."
ADM_AUTORIA_AUTORIZADA = "⚠️ Conteúdo de outra pessoa. O participante diz ter **autorização**. Crédito não é permissão: confira."
ADM_RODAPE = "Pedido #{id} · só quem aprova vê esta mensagem"
ADM_BOTAO_APROVAR = "Aprovar"
ADM_BOTAO_RECUSAR = "Recusar"
ADM_BOTAO_ALTERAR = "Pedir alterações"
ADM_BOTAO_PUBLICAR = "Registrar publicação"
ADM_BOTAO_REC_APROVAR = "Aprovar recompensa"
ADM_BOTAO_REC_RECUSAR = "Recusar recompensa"
ADM_BOTAO_ENTREGAR = "Tentar entregar de novo"
ADM_MOTIVO_TITULO_RECUSAR = "Recusar pedido"
ADM_MOTIVO_TITULO_ALTERAR = "Pedir alterações"
ADM_MOTIVO_TITULO_REC = "Recusar recompensa"
ADM_MOTIVO_CAMPO = "Motivo (o participante vai ler)"
ADM_JA_DECIDIDO = "Esse pedido já foi decidido por outra ação (estado: **{estado}**). Nada foi mudado."
ADM_DECISAO_OK = "Pronto: pedido #{id} → **{estado}**."
ADM_ESTADO_ARQUIVADO = "{estado} por <@{ator}> em <t:{quando}:f>"
ADM_SEM_MSG = "Não achei a mensagem do arquivo desse pedido (foi apagada?). Peça para a pessoa enviar de novo."
ADM_KIT_TITULO = "🧰 Kit de publicação do pedido #{id}"
ADM_KIT_DESC = (
    "Publique **à mão** na conta oficial e depois clique em **Registrar publicação** (ou use `/divulgacao registrar`).\n"
    "O prazo de {dias} dias começa quando você registrar."
)
ADM_KIT_ARQUIVO = "O vídeo original está na mensagem do pedido: [abrir]({link})."
ADM_KIT_ARQUIVO_LINK = "Vídeo original (link enviado pela pessoa): {link}"
ADM_KIT_CREDITOS = "Créditos: {criador}\n⚠️ Só publique se o participante tem autorização do criador."
ADM_KIT_CAPA = "Capa enviada: `{nome}` (está na mensagem do pedido)."
ADM_KIT_SEM = "—"
ADM_KIT_LEGENDA_TITULO = "Legenda pronta para copiar"
ADM_KIT_AVISO_TAMANHO = "⚠️ {aviso}"
ADM_PUB_TITULO = "Registrar publicação"
ADM_PUB_LINK = "Link público da publicação"
ADM_PUB_DATA = "Data e hora (Brasília, em branco = agora)"
ADM_PUB_DATA_DICA = "dd/mm/aaaa hh:mm"
ADM_PUB_META = "Meta de visualizações (em branco = a da recompensa)"
ADM_PUB_OBS = "Observações (opcional)"
ADM_PUB_LINK_INVALIDO = "Esse link não é de uma publicação de **{plataforma}** (confira o endereço: tem de ser https do site oficial)."
ADM_PUB_DATA_ERROS = {
    "formato": "Não entendi a data. Use **dd/mm/aaaa hh:mm** (horário de Brasília).",
    "futuro": "Essa data está no futuro.",
    "antiga": "Essa data é antiga demais (máximo 7 dias atrás).",
}
ADM_PUB_META_INVALIDA = "A meta precisa ser um número inteiro (ex.: 1000) ou ficar em branco."
ADM_PUB_ERROS = {
    "inexistente": "Não achei esse pedido.",
    "nao_aprovada": "Só dá para registrar a publicação de um pedido **aprovado**.",
    "ja_registrada": "Esse pedido já tem a publicação registrada.",
    "recompensa_invalida": "Essa recompensa não existe ou está desativada.",
}
ADM_PUB_OK = (
    "✅ **Campanha #{id} criada** · {plataforma}\n"
    "Prazo: de <t:{inicio}:f> até <t:{fim}:f> ({dias} dias)\n"
    "Meta: {meta}\nRecompensa: {recompensa}"
)
ADM_PUB_OK_IMEDIATA = "\n\n🎁 Essa recompensa vale **ao publicar**: já chamei você para confirmar (veja a mensagem abaixo)."
SEM_META = "sem meta de visualizações"
SEM_RECOMPENSA = "nenhuma"

# ------------------------------------------------------------------ campanhas
CAMP_META_ATINGIDA_TITULO = "🏁 Meta atingida: campanha #{id}"
CAMP_META_ATINGIDA_DESC = (
    "<@{user}> chegou a **{views}** visualizações (meta: **{meta}**) em {plataforma}.\n"
    "Recompensa: **{recompensa}**.\n"
    "A recompensa só é entregue depois da sua confirmação."
)
CAMP_AO_PUBLICAR_DESC = (
    "A publicação de <@{user}> foi registrada e a recompensa **{recompensa}** vale ao publicar.\nConfirme para entregar."
)
CAMP_FONTE_METRICA = "Última métrica: {views} ({origem}, <t:{quando}:R>)"
CAMP_SEM_METRICA = "Ainda sem nenhuma verificação."
CAMP_ORIGEM = {"api": "consulta oficial da plataforma", "manual": "registrada à mão"}
CAMP_REC_DECISAO_OK = "Recompensa da campanha #{id} → **{estado}**."
CAMP_REC_ENTREGA_OK = "🎁 Entregue: **{recompensa}** para <@{user}> (prazo do Kitsune até <t:{ate}:f>)."
CAMP_REC_ENTREGA_FALHOU = "A recompensa foi **aprovada**, mas não consegui entregar agora ({motivo}). Nada se perde: use **Tentar entregar de novo**."
CAMP_REC_ERROS = {
    "inexistente": "Não achei essa campanha.",
    "estado_invalido": "Essa campanha não está esperando a decisão da recompensa (talvez já tenha sido decidida).",
    "duplicada": "Essa campanha já tem uma recompensa aprovada. Nada foi duplicado.",
    "falta_motivo": "Para recusar, escreva o motivo (pelo menos 5 caracteres).",
}
CAMP_METRICA_OK = "📊 Campanha #{id}: **{views}** visualizações ({origem})."
CAMP_METRICA_META = "\n🏁 **Meta atingida!** Chamei você para confirmar a recompensa."
CAMP_METRICA_FORA_DO_PRAZO = "\n⚠️ O prazo dessa campanha já acabou: o número foi guardado, mas a meta só vale com **/divulgacao reavaliar**."
CAMP_ESTADO_OK = "Campanha #{id} → **{estado}**."
CAMP_ERROS = {"inexistente": "Não achei essa campanha.", "estado_invalido": "Essa campanha não está num estado que permita isso."}

# ------------------------------------------------------------------ "Verificar meus vídeos"
MEUS_VAZIO = "Você ainda não tem nenhum pedido ou vídeo na Central. Clique em **Postar vídeo** para começar! 🦊"
MEUS_TITULO_CAMPANHA = "{emoji} Campanha #{id} · {plataforma}"
MEUS_TITULO_PEDIDO = "📨 Pedido #{id} · {plataforma}"
MEUS_RODAPE = "{n} de {total} · só você vê isto"
MEUS_LINK = "[Abrir a publicação]({url})"
MEUS_VIEWS = "{views} de {meta} ({pct}%)\n{barra}"
MEUS_VIEWS_SEM_META = "{views} visualizações (sem meta definida)"
MEUS_NUNCA_VERIFICADO = "ainda não verificado"
MEUS_ATUALIZADO = "<t:{quando}:R> ({origem})"
MEUS_DIAS = "{dias} dia(s) · termina <t:{fim}:d>"
MEUS_ENCERRADA = "encerrada"
MEUS_CAMPOS = ("Plataforma", "Link", "Visualizações", "Dias restantes", "Última atualização", "Estado", "Recompensa", "Estado da recompensa")
MEUS_MOTIVO = "Motivo da equipe"
MEUS_ANTERIOR = "◀"
MEUS_PROXIMO = "▶"

# ------------------------------------------------------------------ mensagens privadas para o participante
DM_APROVADO = (
    "🦊 Seu vídeo **#{id}** foi **aprovado**! A equipe vai publicar na conta oficial e eu te aviso com o link assim que entrar no ar. "
    "O prazo de {dias} dias só começa nessa publicação."
)
DM_RECUSADO = "🦊 Seu pedido **#{id}** não foi aprovado desta vez.\n**Motivo:** {motivo}\nSe quiser tentar de novo com outro vídeo, o painel está esperando."
DM_ALTERACOES = (
    "🦊 A equipe pediu **alterações** no pedido **#{id}**.\n**O que ajustar:** {motivo}\n"
    "Clique em **Reenviar com ajustes** para corrigir os dados (o vídeo que você mandou continua valendo)."
)
DM_BOTAO_REENVIAR = "Reenviar com ajustes"
DM_PUBLICADO = (
    "🎉 Seu vídeo **#{id}** entrou no ar! {url}\n"
    "A campanha vai de <t:{inicio}:d> até <t:{fim}:d> ({dias} dias). Meta: **{meta}**. Recompensa: **{recompensa}**.\n"
    "Acompanhe em **Verificar meus vídeos**."
)
DM_META = "🏁 Você bateu a meta da campanha **#{id}** ({views} visualizações)! A equipe vai confirmar a recompensa e eu te aviso."
DM_PREMIADO = "🎁 Recompensa confirmada na campanha **#{id}**: **{recompensa}**! {extra}"
DM_PREMIADO_KITSUNE = "Seu Kitsune vai até <t:{ate}:f> (os dias **acumulam** com o que você já tinha). Se você já ligou sua conta do jogo, o selo chega no próximo sync."
DM_PREMIADO_TAG = " E você ganhou a tag de **influencer**! 🌟"
DM_REC_RECUSADA = "🦊 A equipe não confirmou a recompensa da campanha **#{id}**.\n**Motivo:** {motivo}\nSe achar que é um engano, fale com a equipe com o link e uma captura de tela."
DM_EXPIROU = (
    "⏳ A campanha **#{id}** terminou sem chegar à meta ({views} de {meta}). O histórico fica guardado. "
    "Se achar que o número está errado, fale com a equipe com uma captura de tela da plataforma."
)

# ------------------------------------------------------------------ comandos
CMD_PAINEL_OK = "Painel da Central de Divulgação {acao} em {canal}."
CMD_PAINEL_SEM_CANAL = "Não achei o canal da Central. Configure com `/divulgacao canal-painel`."
CMD_PAINEL_SEM_PERMISSAO = "Não tenho permissão para postar em {canal} (preciso de ver o canal, enviar mensagens e incorporar links)."
CMD_CANAL_PUBLICO = "Esse canal é **visível para todo mundo**. Os pedidos têm arquivos e dados pessoais: escolha um canal **privado** ou deixe sem canal (aí os pedidos vão só por mensagem privada para quem aprova)."
CMD_CANAL_ADMIN_OK = "Pedidos agora chegam em {canal}. Confira que só quem aprova enxerga esse canal."
CMD_CANAL_ADMIN_LIMPO = "Sem canal da equipe: os pedidos passam a ir **por mensagem privada** para quem aprova."
CMD_CARGO_INFLUENCER_OK = "Quem receber a recompensa também ganha o cargo {cargo}. O cargo da Kiza precisa estar acima dele na lista de cargos."
CMD_CARGO_INFLUENCER_LIMPO = "Tag de influencer desligada."
CMD_CANAL_PAINEL_OK = "Painel passa a ficar em {canal}. Use `/divulgacao painel` para publicá-lo."
CMD_APROVADORES_LISTA = "**Quem aprova:** {lista}\n_(O dono do servidor sempre pode.)_"
CMD_APROVADORES_OK = "Aprovadores atualizados: {lista}"
CMD_APROVADORES_INVALIDO = "Não achei nenhum id de usuário válido nesse texto."
CMD_REGRAS_TITULO = "Regras da Central"
CMD_REGRAS_CAMPO = "Texto das regras (em branco = volta ao padrão)"
CMD_REGRAS_OK = "Regras atualizadas."
CMD_REGRAS_PADRAO_OK = "Voltei às regras padrão."
CMD_SEM_PENDENTES = "Nenhum pedido esperando análise. 🦊"
CMD_PENDENTES_TITULO = "Pedidos esperando análise"
CMD_SEM_CAMPANHAS = "Nenhuma campanha nesse estado."
CMD_SEM_APROVADAS = "Nenhum pedido aprovado esperando publicação."
CMD_REC_CRIADA = "Recompensa #{id} criada: **{nome}**."
CMD_REC_LISTA_VAZIA = "Nenhuma recompensa configurada."
CMD_REC_ATIVADA = "Recompensa #{id} {estado}."
CMD_REC_NAO_ACHOU = "Não achei essa recompensa (ou já estava assim)."
CMD_HISTORICO_VAZIO = "Nada registrado ainda."
CMD_ENTREGAR_NADA = "Não há recompensas aprovadas esperando entrega nessa campanha."
CMD_NAO_ACHOU = "Não achei esse pedido."
