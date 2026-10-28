"""Textos da administração: as categorias do Discord para a equipe (Cantinho STAFF, HELPER e HEADERS) e os manuais de cada uma.

Só dados e texto, sem Discord (por isso dá para testar tudo). O cog `cogs/administracao.py` cria os canais e posta os embeds.
Tudo aqui precisa ser verdade: se mudar um comando do bot ou do jogo, mude o manual junto (e o de dentro do jogo,
`addon/vulpus_bp/scripts/textos/manual_equipe.js`).
"""
from __future__ import annotations

HIERARQUIA = "**Dono** › **Admin** › **Header Staff** › **Staff** › **Header Helper** › **Helper**"

# --------------------------------------------------------------------------- categorias e canais
# tipo do canal: "texto", "voz". "quem" = quem vê a categoria (chaves de QUEM_VE no cog). "escreve" = quem pode escrever no canal de texto
# (None = todos que veem; "admin" = só Admin, o canal é só de leitura, como o manual).
CATEGORIAS = (
    {
        "chave": "staff",
        "nome": "🛡️ Cantinho STAFF",
        "quem": ("admin", "header_staff", "staff"),
        "canais": (
            {"chave": "manual", "nome": "📖・manual", "tipo": "texto", "escreve": "admin", "tema": "Como a Staff trabalha: leia aqui primeiro."},
            {"chave": "chat", "nome": "💬・chat", "tipo": "texto", "escreve": None, "tema": "Conversa da Staff. O que é falado aqui fica aqui."},
            {"chave": "midias", "nome": "🎞️・midias", "tipo": "texto", "escreve": None, "tema": "Provas (prints e vídeos), registros e achados da Staff."},
            {"chave": "call", "nome": "📞 Call Staff", "tipo": "voz", "escreve": None, "tema": ""},
            {"chave": "modo_log", "nome": "📜・log-modo-staff", "tipo": "texto", "escreve": "admin", "tema": "A Kiza registra aqui quem entrou, saiu e visitou alguém no modo Staff do jogo."},
            {"chave": "incidentes", "nome": "🚨・incidentes", "tipo": "texto", "escreve": "admin", "tema": "Denúncias do jogo, alertas dos detectores e investigações. Use os botões e /incidente."},
        ),
    },
    {
        "chave": "helper",
        "nome": "🤝 Cantinho HELPER",
        "quem": ("admin", "header_staff", "staff", "header_helper", "helper"),
        "canais": (
            {"chave": "manual", "nome": "📖・manual", "tipo": "texto", "escreve": "admin", "tema": "Como os Helpers trabalham: leia aqui primeiro."},
            {"chave": "chat", "nome": "💬・chat", "tipo": "texto", "escreve": None, "tema": "Conversa dos Helpers e da Staff."},
            {"chave": "midias", "nome": "🎞️・midias", "tipo": "texto", "escreve": None, "tema": "Provas e registros que ajudam a Staff."},
            {"chave": "call", "nome": "📞 Call Helper", "tipo": "voz", "escreve": None, "tema": ""},
        ),
    },
    {
        "chave": "headers",
        "nome": "👑 Cantinho HEADERS",
        "quem": ("admin", "header_staff", "header_helper"),
        "canais": (
            {"chave": "manual", "nome": "📖・manual", "tipo": "texto", "escreve": "admin", "tema": "Como liderar a sua categoria: leia aqui primeiro."},
            {"chave": "chat", "nome": "💬・chat", "tipo": "texto", "escreve": None, "tema": "Conversa dos Headers com o Admin."},
            {"chave": "call", "nome": "📞 Call Headers", "tipo": "voz", "escreve": None, "tema": ""},
        ),
    },
)

# --------------------------------------------------------------------------- manuais
# Cada manual é uma lista de mensagens; cada mensagem é uma lista de embeds (titulo, descricao). O limite do Discord é 10 embeds
# e 6000 caracteres por mensagem: o teste confere.
BASE_CARGOS = (
    "**Como os cargos funcionam**\n"
    f"{HIERARQUIA}\n\n"
    "• **Dono e Admin** têm OP no jogo e cuidam do servidor inteiro. Só eles dão ou tiram Admin, e isso é feito dentro do jogo.\n"
    "• **Header Staff** e **Header Helper** são os líderes de cada categoria. Eles contam como Staff e como Helper, com ferramentas a mais.\n"
    "• **Staff** modera e cuida do servidor. **Helper** é a primeira ajuda de quem chega.\n\n"
    "**O Discord manda.** Você recebe o cargo aqui e, com a **conta do jogo ligada** (`/minecraft vincular`), o jogo coloca o seu cargo "
    "sozinho em até 1 minuto, com o selo no chat e acima da cabeça. Perdeu o cargo aqui, perde no jogo também."
)

MANUAIS = {
    "staff": [
        [
            (
                "🛡️ Bem-vindo à Staff",
                "Aqui você aprende como a Staff trabalha na Vulpus, no Discord e no jogo. Leia tudo uma vez com calma e volte sempre que tiver dúvida.\n\n"
                + BASE_CARGOS,
            ),
        ],
        [
            (
                "🧭 O que a Staff faz",
                "• **Acolher**: receber quem chega, tirar dúvidas e ser exemplo.\n"
                "• **Cuidar**: aplicar as regras com justiça, no jogo e no Discord.\n"
                "• **Registrar**: toda punição precisa de motivo e prova (print ou vídeo).\n"
                "• **Escalar**: caso difícil, briga pessoal ou dúvida de regra vai para o **Header Staff** e, se for grave, para o **Admin**.\n\n"
                "**Combinados da equipe**\n"
                "• O que é falado nos canais da equipe **fica na equipe**.\n"
                "• Nunca puna por desentendimento pessoal. Se o problema é com a pessoa, peça a outro membro da equipe.\n"
                "• Nunca passe localização, base ou dado pessoal de ninguém.\n"
                "• Errou? Avise o Header. Todo mundo erra, esconder é o que piora.",
            ),
        ],
        [
            (
                "🎮 Modo Staff no jogo",
                "Use **/vulpus:modostaff** (ou **Painel da Staff › Modo Staff**).\n\n"
                "**O que acontece**\n"
                "• Você vira **espectador** e o jogo **guarda o seu lugar** de agora.\n"
                "• As **coordenadas somem** da sua tela enquanto estiver no modo (todos da equipe jogam como jogadores comuns, sem OP).\n"
                "• Só o menu do modo fica disponível: nele você escolhe o **nome** de um jogador online para ir até ele, sem ver onde ele está.\n"
                "• Ao **sair**, você volta ao lugar de antes, no mesmo modo de jogo.\n\n"
                "**Regras**\n"
                "• É para acompanhar denúncias e ajudar. **Nunca** para espiar bases ou contar onde alguém está.\n"
                "• Cada entrada, saída e visita (com o nome de quem você visitou) vai para o **log da equipe** e para o canal **📜・log-modo-staff**.\n"
                "• Caiu do jogo dentro do modo? Ao voltar você continua nele. Perdeu o cargo? O jogo tira você do modo sozinho.\n"
                "• Quem está num minigame precisa sair dele antes de entrar no modo.",
            ),
        ],
        [
            (
                "🧰 Painel e comandos no jogo",
                "**/vulpus:staff** abre o painel: Modo Staff, Cargos e Kitsune, Economia, Feira e minigames, Clãs e guerras, Mundo e locais, "
                "Obras, Evento Hollow, Ecos dos Ausentes e Configurações.\n\n"
                "**Comandos só da equipe**\n"
                "• `/vulpus:darcaudas <jogador> <valor>`: dá Caudas (valor negativo tira)\n"
                "• `/vulpus:tirarrecompensa <jogador>`: tira uma recompensa da Caçada e devolve a quem pagou\n"
                "• `/vulpus:kitsune <jogador>`: liga ou desliga o selo Kitsune\n"
                "• `/vulpus:resetapelido <jogador>`: tira o apelido e a cor do nome de alguém\n"
                "• `/vulpus:clabypass`: liga ou desliga o bypass da proteção dos clãs\n"
                "• `/vulpus:definirspawn` e `/vulpus:ruas`\n"
                "• `/vulpus:manual`: o manual da equipe, dentro do jogo",
            ),
        ],
        [
            (
                "💬 Comandos do Discord (Kiza)",
                "**Helper e acima**: `/warn`, `/avisos`, `/caso`\n\n"
                "**Staff**\n"
                "• Moderação: `/timeout`, `/remover-timeout`, `/kick`, `/limpar`, `/remover-aviso`\n"
                "• Segurança: `/seguranca status`, `/seguranca auditoria`, `/seguranca raid-suave`\n"
                "• Minecraft: `/minecraft desvincular`, `/minecraft kitsune`, `/proximidade status`\n"
                "• Comunidade: `/feedback liberar`, `/fidelidade-ranking`, `/resumo-semana`, `/votacao criar`, `/votacao encerrar`, "
                "`/meta lista`, `/halloween dar`, `/halloween vencedores`, `/melhores-desenhos`\n\n"
                "**Só Admin**: `/ban`, `/unban`, `/raid ligar|desligar|status`, `/canal-regra`, `/cargos-organizar`, `/economia-admin`, "
                "`/codigo`, `/backup`, `/apoio` e `/administracao`.",
            ),
        ],
        [
            (
                "🚨 Incidentes e denúncias",
                "Toda denúncia feita no jogo (`/vulpus:denunciar`), todo alerta dos detectores (X-ray e dupe) e toda investigação sua viram um **incidente** no canal **🚨・incidentes**.\n\n"
                "**Regra de ouro: um incidente é informação para investigar, não prova.** Uma denúncia, um alerta ou várias denúncias sobre a mesma pessoa **não bastam** para punir. "
                "Junte evidência (vídeo, histórico de blocos, conversa) e só então decida.\n\n"
                "**Estados:** Pendente › Em análise › Evidência insuficiente / Confirmada / Não confirmada › Encerrada. Use os botões do incidente. **Conclusões pedem justificativa**, que fica no histórico.\n\n"
                "**Nível do alerta (detectores):** *indício* (um sinal), *padrão suspeito* (dois sinais juntos). Só a equipe **confirma**.\n\n"
                "**Comandos:** `/incidente ver`, `/incidente listar`, `/incidente historico`, `/incidente nota`, `/incidente relacionar`, `/incidente duplicada`, "
                "`/incidente abrir` (investigação sua), `/incidente blocos` (quem colocou, quebrou ou abriu o quê, onde e quando; autor desconhecido quando a ação não diz quem foi) e `/incidente abusos` (quem tentou abusar das denúncias).\n\n"
                "**No jogo:** Painel da Staff › **Incidentes (abertos)** (só leitura; quem decide é o Discord). O denunciante recebe um aviso de que a denúncia foi **analisada**, sem o resultado.\n\n"
                "Não divulgue detalhes dos detectores nem do que está sendo investigado.",
            ),
        ],
        [
            (
                "⚖️ Moderar com justiça",
                "Siga a **escada**: comece pelo mais leve que resolve.\n"
                "1. **Conversar**: muita coisa se resolve com uma mensagem educada.\n"
                "2. **Aviso** (`/warn`): fica no histórico (`/avisos`).\n"
                "3. **Timeout** (`/timeout`): para esfriar a situação.\n"
                "4. **Kick** (`/kick`): quando continua.\n"
                "5. **Ban**: só o **Admin** decide e aplica.\n\n"
                "**Sempre**: tenha prova, escreva o motivo e, se estiver em dúvida, pergunte ao Header antes. "
                "Denúncias chegam pelo tíquete **Denúncia** e ficam registradas.",
            ),
            (
                "📌 Seus canais",
                "• **📖・manual**: este guia (só leitura).\n"
                "• **💬・chat**: a conversa da equipe.\n"
                "• **🎞️・midias**: provas, prints e vídeos de casos.\n"
                "• **📞 Call Staff**: ligação da equipe.\n"
                "• **📜・log-modo-staff**: o registro automático do modo Staff (só leitura).",
            ),
        ],
    ],
    "helper": [
        [
            (
                "🤝 Bem-vindo aos Helpers",
                "Helper é a **primeira ajuda** de quem chega: simpático, paciente e confiável. Este guia mostra o que você faz e como crescer.\n\n"
                + BASE_CARGOS,
            ),
        ],
        [
            (
                "🧭 O que o Helper faz",
                "• **Ajudar**: responder dúvidas no Discord e no jogo, com gentileza.\n"
                "• **Orientar**: indicar o botão **Dúvidas** do menu do jogo (são 50 respostas), as **Regras** (Menu › Servidor) e `/vulpus:comecar` para quem é novo.\n"
                "• **Avisar**: ver algo errado? Chame a **Staff** e, se for grave, abra um tíquete **Denúncia** com prova.\n\n"
                "**Denúncias:** quem precisa denunciar alguém usa **/vulpus:denunciar** dentro do jogo (ou o tíquete **Denúncia** no Discord). A Staff analisa. "
                "O Helper **não** investiga nem confirma nada, mas pode orientar e pedir **prova** (print ou vídeo).\n\n"
                "**O Helper não** pune sozinho no jogo, não mexe em Caudas de ninguém e não divulga o que viu nos canais da equipe.",
            ),
        ],
        [
            (
                "💬 Comandos que você usa",
                "**No Discord**\n"
                "• `/warn`: dá um aviso a um membro\n"
                "• `/avisos`: mostra o histórico de alguém\n"
                "• `/caso`: mostra os detalhes de um caso\n\n"
                "**No jogo**\n"
                "• Seu selo verde aparece no chat e acima do nome.\n"
                "• `/vulpus:manual` abre o manual da equipe dentro do jogo.",
            ),
        ],
        [
            (
                "🎖️ Como crescer",
                "Quem quer subir de cargo abre um tíquete **Solicitar rank**. A Kiza mostra o seu quadro de **fidelidade**: bumps, boas-vindas, "
                "denúncias aprovadas, publicações, tempo em call, nível e dias no servidor. Bateu as metas? O **Header Helper** ou a Staff promove.",
            ),
            (
                "📌 Seus canais",
                "• **📖・manual**: este guia (só leitura).\n"
                "• **💬・chat**: conversa dos Helpers e da Staff.\n"
                "• **🎞️・midias**: prints e vídeos que ajudem a Staff.\n"
                "• **📞 Call Helper**: ligação da equipe de Helpers.",
            ),
        ],
    ],
    "headers": [
        [
            (
                "👑 Bem-vindo, Header",
                "Header é quem **lidera a categoria**: o **Header Staff** lidera a Staff e o **Header Helper** lidera os Helpers. "
                "Vocês treinam, olham o que está acontecendo e levam o que for difícil ao Admin.\n\n"
                + BASE_CARGOS,
            ),
        ],
        [
            (
                "🧰 Suas ferramentas",
                "**No Discord**\n"
                "• `/equipe`: mostra quem está na equipe, quem já ligou a conta do jogo e quanto cada um usou o modo Staff nos últimos 7 dias.\n"
                "• Você vê os tíquetes que dizem respeito à sua categoria: o Header Staff vê todos; o Header Helper vê os de **Solicitar rank** e pode "
                "**promover Helper** neles.\n\n"
                "**No jogo**\n"
                "• Selo e nome próprios no chat, no placar e acima da cabeça.\n"
                "• **/vulpus:modostaff**: o modo Staff, com as mesmas regras de todos.\n"
                "• O Header Staff lê o **Log da equipe** (Painel da Staff › Log da equipe).\n"
                "• **/vulpus:manual** abre os manuais dentro do jogo.",
            ),
        ],
        [
            (
                "🗓️ Rotina sugerida",
                "• **Todo dia**: passe nos canais, responda a equipe e confira os tíquetes abertos.\n"
                "• **Toda semana**: rode `/equipe`, veja quem está ativo, converse com quem sumiu e reconheça quem se destacou.\n"
                "• **Ao entrar alguém novo**: apresente o manual, ajude a ligar a conta do jogo e acompanhe os primeiros dias.\n"
                "• **Quando algo der errado**: escute os dois lados, registre e, se for grave, chame o Admin.",
            ),
            (
                "🔑 Cargos de quem entra e sai",
                "• O cargo no **Discord** é a verdade: dar ou tirar o cargo lá muda o do jogo sozinho (a conta do jogo precisa estar ligada).\n"
                "• Quem **não liga a conta** não recebe o cargo no jogo. Ajude a pessoa com o `/minecraft vincular`.\n"
                "• **Admin** e **Dono** nunca vêm do Discord. Peça ao Dono ou a um Admin.\n"
                "• Para promover um Helper, use o tíquete **Solicitar rank**.",
            ),
        ],
    ],
}

# --------------------------------------------------------------------------- mensagens de abertura dos canais de conversa
ABERTURA_CHAT = {
    "staff": (
        "💬 Chat da Staff",
        "Aqui a equipe conversa, combina e pede ajuda.\n\n"
        "• O que é falado aqui **fica aqui**.\n• Casos de punição: ponha o **motivo e a prova** e marque o Header se precisar.\n"
        "• Respeito sempre. Discorde com educação.",
    ),
    "helper": (
        "💬 Chat dos Helpers",
        "Aqui os Helpers e a Staff conversam e tiram dúvidas.\n\n"
        "• Não sabe o que fazer? **Pergunte**, é para isso que este canal existe.\n• Viu algo grave? Chame a Staff.\n"
        "• O que é falado aqui **fica aqui**.",
    ),
    "headers": (
        "💬 Chat dos Headers",
        "Espaço de conversa entre os Headers e o Admin: combinar prioridades, tirar dúvidas e alinhar a equipe.",
    ),
}
ABERTURA_MIDIAS = {
    "staff": (
        "🎞️ Mídias da Staff",
        "Guarde aqui as **provas** (prints e vídeos) e os registros de casos.\n\n"
        "• Escreva, junto, **quem**, **o quê** e **quando**.\n• Tire dados pessoais antes de postar.\n"
        "• Não divulgue o que está aqui fora da equipe.",
    ),
    "helper": (
        "🎞️ Mídias dos Helpers",
        "Prints e vídeos que ajudam a Staff a decidir um caso.\n\n• Diga **quem**, **o quê** e **quando**.\n• Tire dados pessoais antes de postar.",
    ),
}
ABERTURA_LOG = (
    "📜 Log do modo Staff",
    "A Kiza registra aqui, sozinha, quando alguém da equipe **entra** e **sai** do modo Staff do jogo e **quem visitou**.\n\n"
    "Serve para a equipe ser transparente. Para ver o resumo da semana, o Header usa `/equipe`.",
)


def manual_do(chave: str) -> list[list[tuple[str, str]]]:
    """Mensagens do manual da categoria (staff, helper ou headers)."""
    return MANUAIS[chave]
