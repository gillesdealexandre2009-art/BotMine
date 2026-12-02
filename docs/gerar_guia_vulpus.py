"""Gera docs/GUIA_VULPUS.pdf: o guia completo do ecossistema VULPUS (servidor do Discord, bot Kiza, ponte e addon de Minecraft).
Os módulos e comandos vêm do código dos cogs. Precisa do repositório ANUBIS na pasta ao lado (ferramenta de PDF).
Uso:  python docs/gerar_guia_vulpus.py"""
from __future__ import annotations

import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ.parent / "ANUBIS" / "tools"))

from guia_pdf import Guia, limpar, mapa_de_modulos  # noqa: E402

VERSAO = re.search(r'^VERSAO\s*=\s*"([^"]+)"', (RAIZ / "config.py").read_text(encoding="utf-8"), re.M).group(1)

GRUPOS = [
    ("Entrada e cargos", ["entrada", "cargos", "cargos_visual", "pings", "guarda_identidade", "convites", "boas_vindas_servidor"]),
    ("Moderação, segurança e equipe", ["moderacao", "automod", "seguranca", "honeypot", "logs", "corte", "incidentes", "transparencia", "central_adm", "administracao", "permissoes_adm", "painel_equipe", "limpeza_inativos", "tickets"]),
    ("Economia, jogos e progressão", ["economia", "jornada", "xp", "mines", "casamento", "figurinhas", "quiz", "missoes", "fidelidade", "feedback", "negociacoes", "kitsune_extras", "apoio"]),
    ("Vida da comunidade e conversa", ["cerebro", "vida", "presenca", "saudade", "antivacuo", "perguntas_do_dia", "conversa_servidor", "engajamento", "zoeira", "bump", "bump_servidor", "booster", "placares", "info", "perfil_config", "vitrine", "novidades", "canais", "geral"]),
    ("Divulgação, parcerias e rede", ["divulgacao", "instagram", "parcerias", "parcerias_portal", "parcerias_v2", "paginas", "rede"]),
    ("Sistema", ["configuracao", "manutencao"]),
]


def main() -> Path:
    g = Guia(RAIZ / "docs" / "GUIA_VULPUS.pdf", "Guia da VULPUS", "O servidor, a Kiza, a ponte e o addon de Minecraft: como tudo funciona",
             "#E8832A", "#2B1B14", f"Escrito para quem quer **aprender** como a VULPUS funciona por dentro, sem pressa e sem precisar saber programar. Kiza {VERSAO}, 02/12/2026.")
    modulos = mapa_de_modulos(RAIZ / "cogs")
    n_cmds = sum(len(c) for _, _, c in modulos)

    # ------------------------------------------------------------------ 1
    g.cap("Como ler este guia")
    g.p("A VULPUS é uma comunidade de Minecraft Bedrock com servidor no Discord, um servidor de jogo próprio e uma mascote, a **Kiza**, que é ao mesmo tempo o bot, a voz da comunidade e a ponte entre os dois mundos. Este guia explica cada peça e como elas se ligam.")
    g.bullets([
        "**Capítulos 1 a 3:** visão geral e onde ficam as coisas.",
        "**Capítulos 4 a 6:** o servidor do Discord, a jornada de quem chega e a Kiza (a personalidade e a IA).",
        "**Capítulos 7 a 12:** economia, fidelidade, equipe, moderação, tíquetes, parcerias, apoio por PIX.",
        "**Capítulos 13 e 14:** a ponte com o Minecraft e o addon do jogo.",
        "**Capítulos 15 a 18:** banco de dados, configuração, os módulos um a um e como colocar no ar.",
        "**Capítulos 19 a 23:** organização do servidor, segurança, estado real, problemas comuns e glossário.",
    ])
    g.destaque("«Testado» = existe teste automático. «Aplicado» = feito e conferido no servidor real. O que depende de abrir o jogo ou de painéis externos está marcado como **não testado ao vivo** ou **depende do dono**.", "Regra de honestidade.")

    # ------------------------------------------------------------------ 2
    g.cap("A VULPUS em uma página")
    g.bullets([
        "**O que é:** uma comunidade de Minecraft com mundo próprio (Bedrock), servidor no Discord e site.",
        "**Mascote e voz:** a **Kiza**, uma raposa kitsune. O bot fala com a personalidade dela; a moeda se chama **Caudas**.",
        f"**O bot:** Python com discord.py e SQLite; {len(modulos)} módulos e {n_cmds} comandos de barra; versão {VERSAO}; mais de 1.500 testes automáticos.",
        "**O jogo:** um addon de Minecraft Bedrock (`vulpus_bp`, `vulpus_rp`, `vulpus_chat_bp`) com menu, clãs, leilão, casas, minigames e mais, conversando com o bot por uma **ponte HTTP**.",
        "**Caudas e XP são uma coisa só:** o saldo e o nível do Discord valem no jogo e vice-versa; o bot é a **fonte de verdade**.",
        "**Sem pay-to-win:** o selo **Kitsune** (apoio) dá só estilo e conveniência, nada que vença no jogo.",
        "**Equipe humana decide:** punição grave, parceria e pedido de rank sempre passam por pessoas; a Kiza registra, organiza e avisa.",
    ])
    g.tabela(["Peça", "O que é", "Onde vive"], [
        ["Servidor do Discord", "Comunidade, equipe e painéis", "Discord (organizado em 02/12/2026)"],
        ["Kiza (bot)", "Moderação, economia, tíquetes, parcerias, conversa, ponte", "Repositório BotVulpus; roda no Railway"],
        ["Cérebro", "A conversa de verdade da Kiza (IA)", "Dentro do bot; chave de API em variável"],
        ["Ponte", "API HTTP que liga o jogo ao bot", "Dentro do bot (`cogs_minecraft`)"],
        ["Addon Vulpus", "Os sistemas do jogo", "Pasta `addon/` do repositório"],
        ["Servidor de Minecraft", "O mundo onde se joga", "Hospedagem própria (BedHost)"],
        ["Site e painel", "Login com Discord, conta, páginas de parceiros", "API em `site_api/`; páginas no repositório do site"],
    ], [3.6, 7.4, 5.4])

    # ------------------------------------------------------------------ 3
    g.cap("Onde ficam as coisas")
    g.codigo("""
BotVulpus/
  main.py            liga tudo: carrega cogs, banco, ponte
  config.py          variáveis de ambiente + constantes (moeda, cores, padrões)
  textos*.py         TODAS as frases da Kiza (um arquivo por assunto)
  migrations.py      atualizações do banco, numeradas
  cogs/              um arquivo por assunto (62 módulos)
  cogs_minecraft/    a ponte com o jogo
  cerebro/           provedores de IA (cadeia, limites, disjuntor)
  database/          ÚNICO lugar que fala com o SQLite
  utils/             permissões, embeds, cartões, backup, helpers
  site_api/          rotas HTTP do site e do painel
  kiza/              identidade da Kiza (modelo 3D, conhecimento)
  addon/             o addon de Minecraft Bedrock
  tests/             mais de 160 arquivos de teste
  docs/              relatórios, organização do servidor, este guia
  seed_vulpus.json   configuração inicial (ids dos canais e cargos)
  railway.json       como o Railway inicia o bot
""")
    g.p("A regra de ouro do código: **textos em `textos*.py`, números em `/ajustes`, constantes em `config.py`**. Trocar uma frase ou um limite quase nunca exige mexer em lógica.")

    # ------------------------------------------------------------------ 4
    g.cap("O servidor do Discord")
    g.p("O servidor tem hoje 18 categorias, divididas em **comunidade** (as que todos veem) e **equipe** (privadas). A ordem abaixo é a da organização feita em 02/12/2026.")
    g.sec("Comunidade")
    g.tabela(["Categoria", "Para que serve", "Canais"], [
        ["**ENTRADA**", "Quem chega: boas-vindas, regras, verificação, parcerias.", "servidores, boas-vindas, adeus, regras, mega-parcerias, verificação, armazenagem"],
        ["**LOJA E APOIO**", "Apoio ao servidor e parcerias.", "loja, parcerias, pedir-parcerias, requisitos, apoiadores"],
        ["**UNIVERSO VULPUS**", "A identidade: redes, Kitsune, lore, eventos.", "nossas-redes, seja-um-kitsune, lore-da-kiza, eventos, sorteios, cargos, pings"],
        ["**INFORMAÇÕES**", "Avisos oficiais, transparência e changelog.", "avisos, avisos-fds, transparência, exílios, infos, changelog-dc, changelog-mcbe"],
        ["**SOCIAL**", "Instagram da comunidade e apresentações.", "instagram, publicações, apresentações"],
        ["**DISCORD**", "Convivência diária e vozes.", "Resenha, Barbeiro (voz), chat, enquetes, mídias, comandos, bump"],
        ["**MINEZIN**", "Ligação com o jogo.", "placares, negociações, ip-e-porta, log-in, chat-bridge, histórico, clans"],
        ["**Proximidade**", "Voz por proximidade no jogo.", "Entrada (fale com quem está perto)"],
        ["**MISC (suporte)**", "Dúvidas, suporte, tíquetes, sugestões, feedback.", "eventos, dúvidas, suporte, tíquetes, sugestões, dar-feedback, feedbacks e atendimentos antigos"],
        ["**CORTES**", "Um canal por caso julgado pela equipe.", "canais de cortes encerrados"],
    ], [3.4, 5.4, 7.6])
    g.sec("Equipe (privadas)")
    g.tabela(["Categoria", "Para que serve", "Quem vê"], [
        ["**CENTRAL DA EQUIPE**", "Avisos, documentação e chat geral da equipe.", "Toda a equipe"],
        ["**OPERAÇÕES: HELPERS**", "Call, guia e painel dos Helpers.", "Helpers e acima"],
        ["**OPERAÇÕES: STAFF**", "Painel, escalonamentos, log do modo Staff, investigações, arquivo de casos.", "Staff e acima"],
        ["**LIDERANÇA**", "Call, guia e chat dos Headers.", "Headers e Admin"],
        ["**ADMINISTRAÇÃO**", "Painel admin, logs de punições, aprovações, auditoria, registro de decisões, parcerias.", "Admin e dono"],
        ["**Quarto do KOPE**", "Logs de mods, logs gerais, provas, tralhas do adm.", "Dono"],
        ["**ARQUIVO DA EQUIPE**", "Manuais, chats e mídias antigos da equipe.", "Equipe"],
        ["**SOBRAS**", "Canais sem uso, separados e escondidos. Nada apagado.", "Só quem tem Administrador"],
    ], [4.0, 8.2, 4.2])
    g.p("Muitos desses canais são **criados e mantidos pela própria Kiza** (`/administracao setup` cria as categorias da equipe e posta os manuais; `/setup` associa canais a funções). Republicar um painel **edita** a mensagem anterior, não duplica.")

    # ------------------------------------------------------------------ 5
    g.cap("A jornada de quem chega")
    g.bullets([
        "**1. Entra no servidor.** A Kiza dá o cargo **Visitante** (autorole), posta as boas-vindas marcando a pessoa e o cargo **Porteiro** e a marca no canal de verificação (a marcação some em 3 s; a notificação fica e leva a pessoa até lá).",
        "**2. Lê as regras** (8 regras-modelo em `textos.py`).",
        "**3. Toca no botão de verificação.** Visitante vira **Membro**. Sem Membro, XP, economia, Mines, casamento e painéis ficam fechados com mensagem clara.",
        "**4. Escolhe cargos** no painel: cores, gênero, receber DM e faixa etária (um cargo ativo por grupo; +18/-18 só identificam).",
        "**5. Escolhe pings** (avisos, changelogs, eventos, sorteios...). Cada ping ligado soma no `/daily`.",
        "**6. Conversa, joga, cresce:** XP por mensagem e por voz, Caudas, Jornada, missões, quiz, figurinhas.",
        "**7. Liga a conta do Minecraft** com um código de 6 letras (capítulo 13) e passa a jogar com o mesmo saldo e nível.",
        "**8. Quem quer ajudar** acompanha o caminho até **Helper** em `/fidelidade` (capítulo 8).",
    ])
    g.destaque("Modo raid ligado: quem entra é **expulso** com DM explicando e registrado no log. O modo raid suave também liga sozinho (capítulo 10).", "Proteção.")
    g.p("Quando alguém sai, o canal de adeus registra. A guarda de identidade pega quem entra (ou troca de apelido) com nome parecido ao de alguém da equipe ou de membro antigo.")

    # ------------------------------------------------------------------ 6
    g.cap("A Kiza e o cérebro")
    g.p("A Kiza é uma raposa kitsune que fala como uma menina num chat: curta, viva, com humor do dia. Atrás disso há duas camadas: **frases prontas** (sempre funcionam) e o **cérebro**, a conversa de verdade feita por IA.")
    g.sec("Frases prontas (custo zero)")
    g.p("Todo texto fixo vive em `textos.py` e arquivos irmãos (`textos_jornada`, `textos_admin`, `textos_perfil`...). Se a IA estiver fora, sem chave, sem crédito ou passar do limite do dia, a Kiza continua respondendo com frases por assunto.")
    g.sec("O cérebro")
    g.bullets([
        "Quando alguém **chama a Kiza** (menção, resposta a ela ou o nome dela no chat principal), ela lê as últimas mensagens do canal, lembra o que sabe da pessoa, pensa e responde.",
        "Usa a API da Anthropic (variável `CEREBRO_API_KEY` ou `ANTHROPIC_API_KEY`, modelo em `CEREBRO_MODELO`) **e** uma **cadeia de provedores gratuitos** (pasta `cerebro/`: Google, NVIDIA, Groq, OpenRouter, Vercel, com limite por minuto e disjuntor; principal e reservas em `CEREBRO_PROVEDOR` e `CEREBRO_FALLBACKS`). Para Kitsunes e o dono, a Anthropic vai primeiro e a cadeia é a reserva; sem chave da Anthropic, a cadeia é o cérebro todo.",
        "Ela também é a **assistente do servidor de Minecraft**: tem arquivos de conhecimento (`kiza/conhecimento/`: comandos, economia, clãs, Kitsune, moderação, parcerias, FAQ) para ajudar de verdade.",
        "**A Anthropic (paga) é só para Kitsunes e para o dono.** Os demais conversam pela cadeia gratuita, se houver algum provedor configurado; sem ele, valem as frases prontas.",
    ])
    g.sec("Controle de gasto")
    g.bullets([
        "Teto de dólares por dia (`cerebro_orcamento_dia`), teto de respostas por dia no servidor e por pessoa.",
        "Cache de perguntas frequentes, prompt fixo em cache e contexto curto.",
        "Passou do teto: frases prontas até o dia virar. `/status` mostra a saúde do cérebro.",
    ])
    g.sec("Memória")
    g.p("Fatos duradouros que a pessoa conta sobre si ficam em `cerebro_memorias`. Fato parecido substitui o antigo (sem repetição). **`/memoria ver`** mostra e **`/memoria esquecer`** apaga: a pessoa manda na própria memória.")
    g.sec("Saudade (reengajamento)")
    g.p("Quem passa 10 dias sem falar no Discord nem jogar recebe DM da Kiza. Cada **ciclo de ausência** dá até **10 mensagens próprias**, com assuntos diferentes, intervalos crescentes (2, 4 e 6 dias) e só entre 9h e 22h de Brasília. A 10ª é uma despedida sem drama. Se a pessoa responde, a sequência automática **para** e a conversa vira normal. Quem pede para parar ou tem DM fechada nunca mais recebe. Tudo é ajustável em `/ajustes` (chaves `saudade_*`).")
    g.sec("Vida da toca")
    g.p("A Kiza também **posta sozinha** para dar vida: pergunta do dia, pérolas, drops, aniversários, Sábado da Raposa, quiz. O módulo antivácuo (responder cumprimento solto que ninguém respondeu) e as perguntas do dia ficam **desligados por padrão**, ligados pelo Painel da Kiza.")

    # ------------------------------------------------------------------ 7
    g.cap("Economia: Caudas, XP e Jornada")
    g.sec("Caudas")
    g.p("A moeda se chama **Caudas** (símbolo de raposa; uma única constante em `config.py`). Toda mudança de saldo passa por **débito atômico** e é gravada no **livro-razão** `transacoes`, que nunca é apagado. É assim que se prova de onde veio cada Cauda.")
    g.sec("XP e níveis")
    g.p("Cada mensagem rende **15 a 25 XP**, com intervalo de 60 s; mensagens curtas ou repetidas não rendem. Subir do nível n custa `5n² + 50n + 100` XP. Há XP também por **voz**. **Kitsune ganha +25% de XP** e **+10% no daily**. Os cargos de XP (níveis 5, 10, 20, 35, 50 por padrão) se configuram no `/setup`.")
    g.sec("Daily e Jornada")
    g.p("O **`/daily`** abre o painel da **Jornada VULPUS**: sequência (streak), **Shards** (moeda própria da Jornada), **Selos de Proteção**, conquistas, loja e histórico. O botão resgata o daily da Jornada e o das Caudas, cada um na sua transação. O dia vira à meia-noite de Brasília. Padrão do daily de Caudas: 100 mais 10 por dia de sequência, até 7 dias. Nada da Jornada dá vantagem no jogo.")
    g.sec("Jogos e brincadeiras")
    g.tabela(["O quê", "Como funciona", "Limites"], [
        ["**Mines**", "Tabuleiro; cada casa segura sobe o multiplicador; mina perde a aposta.", "Aposta 10 a 500, espera de 30 s, 1 a 8 minas (padrão 3), margem da casa 3%, resgata sozinho em 5 min; aposta interrompida por reinício é **devolvida**."],
        ["**Dupla de toca**", "O «casamento» da Kiza, só de brincadeira, sem tom romântico (há menores).", "Custo 2000; um pedido por pessoa; expira em 24 h; o que não vira dupla **devolve**; divórcio grátis."],
        ["**Figurinhas**", "Pacotinho de 1 carta por Caudas (1 grátis por dia), álbum e ver carta.", "Sem valor real."],
        ["**Quiz e forca**", "Jogos rápidos de Minecraft que dão Caudas.", "Limite diário por pessoa."],
        ["**Missões**", "3 por dia, iguais para todo o servidor.", "Progresso na memória (sem gravar a cada mensagem)."],
        ["**Pagar**", "`/pagar` transfere Caudas.", "Até 5000 por vez."],
    ], [3.0, 7.0, 6.4])
    g.destaque("Mines, figurinhas e o resto usam **só moeda virtual do servidor**: não há dinheiro real nem prêmio em dinheiro.", "Importante.")

    # ------------------------------------------------------------------ 8
    g.cap("Fidelidade: o caminho até Helper")
    g.p("A Kiza conta **sozinha**, por pessoa, o que vale para virar Helper. Qualquer pessoa vê o quadro de qualquer outra (é motivador); quem é Staff ou mais vê também **de onde vieram os números**.")
    g.tabela(["Requisito", "Como conta", "Meta padrão"], [
        ["Bumps", "Cada `/bump` do DISBOARD que a Kiza agradece.", "10"],
        ["Boas-vindas", "Saudar um novato (marcando-o ou dizendo «bem-vindo») até 15 min depois de ele entrar. Anti-farm: conta de menos de 7 dias ou quem está voltando não vale; novato que sai em menos de 1 min desconta.", "15"],
        ["Denúncias aprovadas", "Botão **Aprovar denúncia** no tíquete.", "2"],
        ["Publicações", "Mensagem com imagem, vídeo ou link nos canais de publicações; no máximo 2 por 24 h, com 10 min entre elas.", "5"],
        ["Nível de XP", "O nível do `/rank`.", "5"],
        ["Dias no servidor", "Desde a entrada (sair e voltar zera).", "30"],
    ], [3.4, 10.2, 2.8])
    g.p("Quando a meta está batida, a pessoa pede rank num tíquete **Solicitar rank**; o Header Helper decide. Metas ajustáveis em `/ajustes` (`helper_bumps`, `helper_dias`...). Staff vê o ranking com `/fidelidade-ranking`.")

    # ------------------------------------------------------------------ 9
    g.cap("Equipe e permissões")
    g.sec("A hierarquia")
    g.p("**Dono › Admin › Header Staff › Staff › Header Helper › Helper.** O **Header** não é um nível novo: é Staff ou Helper com um cargo extra de liderança. O dono e quem tem **Administrador** do Discord contam como Admin.")
    g.tabela(["Nível", "Pode"], [
        ["Todos", "`/ajuda`, `/status`"],
        ["Membro", "`/perfil`, `/rank`, `/ranking`, `/daily`, `/saldo`, `/pagar`, `/mines`, `/fidelidade`, painéis de cargos e tíquetes"],
        ["1: Helper", "`/warn`, `/avisos`, `/caso`"],
        ["2: Staff", "`/timeout`, `/kick`, `/limpar`, atender tíquetes, aprovar denúncias e pedidos de rank, ver logs"],
        ["3: Admin", "`/ban`, `/setup`, `/ajustes`, `/raid`, `/backup`, `/economia-admin`, `/administracao`, `/central-adm`"],
        ["Dono", "`/permissoes` (quem pode o quê, por cargo) e tudo acima"],
    ], [3.0, 13.4])
    g.bullets([
        "**Ninguém age sobre quem tem nível igual ou maior** (exceto o dono). Header Staff vê todos os tíquetes; Header Helper decide os de «Solicitar rank».",
        "**O Discord manda no jogo:** a ponte devolve o cargo (`staff_header`, `staff`, `helper_header`, `helper`) e o jogo põe a tag. Admin e Dono **nunca** vêm do Discord para o jogo.",
        "A permissão é conferida **a cada clique**. Esconder um botão não é segurança.",
    ])
    g.sec("Administração da equipe")
    g.bullets([
        "**`/administracao setup`:** cria as categorias da equipe, cada uma visível só para os cargos certos, e posta os manuais.",
        "**`/equipe`:** quem está na equipe, quem ligou a conta do jogo e o uso do modo Staff nos últimos 7 dias.",
        "**`/central-adm`** (só Admin): painel privado de **somente leitura** com números do servidor, banidos, auditoria (paginada) e ficha de um jogador. Nada aqui pune ninguém.",
        "**Transparência:** a equipe publica, edita e retifica **explicações de decisões** com histórico completo; nada é apagado.",
    ])

    # ------------------------------------------------------------------ 10
    g.cap("Moderação e segurança")
    g.sec("Punir com registro")
    g.bullets([
        "`/warn`, `/timeout`, `/kick`, `/ban`, `/ban-minecraft`, `/unban`, `/limpar`, `/avisos`, `/caso`: cada ação vira um **caso numerado** no canal de logs, com DM ao punido quando possível.",
        "**3 avisos ativos** viram timeout de 30 min (e a cada múltiplo de 3).",
        "**Política NÃO aprovada:** a punição do Discord **não é espelhada automaticamente** no jogo; o bot só registra. A decisão de cruzar punições é do dono.",
    ])
    g.sec("Automod e proteção")
    g.bullets([
        "**Automod:** antispam (mais de 6 mensagens em 8 s ou 4 iguais), convites bloqueados, mais de 5 menções. Três infrações em 2 min viram timeout de 5 min. Ignora Staff e acima.",
        "**Modo raid** (`/raid`) e **raid suave automático**; **anti-nuke** (alerta); regras nativas do AutoMod; auditoria de permissões (`/seguranca auditoria`).",
        "**Honeypot:** protege de contas comprometidas que saem postando em massa.",
        "**Falhas viram aviso:** se um módulo falha ao carregar ou a sincronização de comandos falha, a Kiza avisa no log geral.",
    ])
    g.sec("Corte: o julgamento da equipe")
    g.p("Cada caso tem **um canal próprio**. Fluxo: abrir (Staff) → provas e defesa (o acusado entra e pode se defender) → proposta de sentença → **aprovação de OUTRO administrador** em `aprovações` (se grave) → aplicação → veredito e transcrição. Nada é aplicado sem motivo; punição grave exige prova registrada. Notas internas e aprovação ficam fora da vista do acusado.")
    g.sec("Incidentes")
    g.p("Denúncias do jogo (`/vulpus:denunciar`), alertas dos detectores (X-ray, dupe) e investigações da equipe são **incidentes**: informação para investigar, **nunca prova nem punição automática**. Cada um vira um embed em `incidentes` com botões (Assumir, Em análise, Evidência insuficiente, Confirmada, Não confirmada, Encerrar; conclusões exigem justificativa). O denunciante recebe «registrada» e depois «analisada», **sem o resultado**. Descrição e denunciante são apagados depois de 365 dias. O `/incidente blocos` consulta quem colocou, quebrou ou abriu o quê, onde e quando (retenção de 30 dias).")
    g.sec("Logs")
    g.p("Logs gerais: entradas e saídas, mensagens editadas e apagadas (só as que a Kiza viu), cargos e apelidos. As transcrições de tíquetes e cortes vão para o canal de logs de moderação.")

    # ------------------------------------------------------------------ 11
    g.cap("Tíquetes, parcerias, divulgação e site")
    g.sec("Tíquetes")
    g.bullets([
        "Categorias: Dúvida, Denúncia, Parceria, Outro, Solicitar rank. Um aberto por pessoa por categoria; a staff é mencionada ao abrir; **lembrete se ninguém assumir em 60 min**.",
        "Só Staff ou acima atendem. Denúncia tem **Aprovar** e **Rejeitar** (nunca na própria denúncia; só a primeira avaliação vale).",
        "A transcrição vai para os logs de moderação. Sem canal de logs a Kiza **avisa antes de fechar**; se não conseguir salvar a transcrição, **não apaga** o tíquete.",
    ])
    g.sec("Parcerias")
    g.p("Pedido pelo site (Portal do Parceiro) ou pelo Discord, código de vínculo, **análise com pontuação e aprovação SEMPRE humana**, post por parceiro no canal `parcerias` (com renovação), cartão da VULPUS nos dois servidores (opt-in), aviso de canal sem movimento, relatório. Parceiros e Kitsunes podem ter **páginas personalizadas** moderadas pela equipe (`/paginas`); o editor fica no site.")
    g.sec("Rede Anúbis")
    g.p("O comando **`/rede publicar`** posta, no canal `servidores`, a lista das comunidades irmãs da rede Anúbis (VULPUS, SONHE e as outras). Republicar edita a mensagem anterior.")
    g.sec("Divulgação e Instagram")
    g.p("O canal de publicações virou a **Central de Divulgação**: a comunidade manda vídeos para a conta oficial; aprovadores definidos em variável decidem. No canal do **Instagram**, cada membro liga o @ do próprio perfil e manda posts (imagem e legenda), que a galera curte e denuncia.")
    g.sec("Site e painel (site_api)")
    g.p("O bot expõe uma API HTTP para o site: **login com Discord** (sessão por token de 7 dias, só o hash fica no banco; o escopo é só `identify`), «Minha conta», portal do parceiro, páginas de parceiros e talentos, painel da Kiza. Cargos e permissões vêm do Discord pelo bot, nunca do navegador. As **páginas** do site ficam em outro repositório.")

    # ------------------------------------------------------------------ 12
    g.cap("Apoio por PIX e o selo Kitsune")
    g.p("O **Kitsune** é o selo de apoio ao servidor. É **só estilo e conveniência**: cargo e cor no Discord, mimos de conversa, +25% de XP, +10% no daily, tema do menu e visual no jogo. **Nada vence no jogo** por causa dele.")
    g.sec("Como a compra funciona")
    g.bullets([
        "A pessoa pede (comando ou botão); a Kiza grava uma cobrança **pendente**, pede o PIX ao Mercado Pago e mostra o «copia e cola» e o QR (**só para ela**).",
        "Quem avisa que pagou é o Mercado Pago (rota `/pix/webhook`); de qualquer jeito a Kiza **confere as pendentes a cada 15 s**.",
        "Ela só libera se o pagamento estiver **aprovado, com o valor e a referência certos**, e cada pagamento só vale **uma vez** (garantido no banco).",
        "O cargo vem na hora no Discord; o selo no jogo chega na próxima sincronização da ponte. O prazo **soma** ao que a pessoa já tinha.",
        "Há também **doações e metas de arrecadação** (canal `apoiadores`).",
    ])
    g.p("Credenciais do Mercado Pago ficam só em variáveis de ambiente (nunca no repositório).")

    # ------------------------------------------------------------------ 13
    g.cap("A ponte com o Minecraft")
    g.p("Dentro do bot sobe um **servidor HTTP** (aiohttp) que o servidor de Minecraft consulta. Todas as chamadas levam `Authorization: Bearer <MC_BRIDGE_TOKEN>`. **Sem esse token, a ponte nem sobe.**")
    g.sec("O que a ponte leva e traz")
    g.tabela(["Rota", "Para quê"], [
        ["`/mc/vinculo`", "Diz se a conta do jogo está ligada ou devolve um **código de 6 letras** (vale 15 min)."],
        ["`/mc/sync`", "Soma a diferença de Caudas e XP com **chave única** (reenviar não soma duas vezes) e devolve o total. Leva também cargo da equipe e Kitsune."],
        ["`/mc/eventos`", "Posta entradas, saídas, mortes, abates, níveis, conquistas, clãs e guerras nos canais."],
        ["`/mc/status`", "Atualiza o painel `ip-e-porta` (quem está online); sem notícias, mostra «fora do ar»."],
        ["`/mc/chat`", "Chat do jogo ↔ `chat-bridge` (mensagens saem por webhook com nome do jogador)."],
        ["`/mc/cla/discord`", "Canal Discord de clã (nível 7+): categoria e cargos Líder e Membro; idempotente e desfaz tudo se falhar."],
        ["`/mc/incidentes`, `/mc/blocos`", "Denúncias, alertas dos detectores e histórico seletivo de blocos."],
        ["`/mc/saude`", "`{ok: true}`: o servidor confere se a ponte vive."],
        ["`/pix/webhook`", "Aviso do Mercado Pago (sem o token da ponte)."],
    ], [4.6, 11.8])
    g.sec("Vincular a conta")
    g.bullets([
        "Quem **não** ligou a conta fica com a tela preta no jogo e vê um código de 6 letras.",
        "No Discord: **`/minecraft vincular`** ou o botão **Vincular conta** em `log-in`.",
        "**Uma conta do jogo por pessoa e uma pessoa por conta.** O vínculo é reconhecido pelo id do jogador e, se o id mudar (mundo copiado), pelo nome.",
        "A **primeira sincronização é uma fusão**: soma o que a pessoa tinha nos dois lados. Depois o bot é a verdade.",
    ])
    g.sec("Mute do jogo")
    g.p("O mute e desmute feitos **no jogo** são enviados ao bot com chave única (repetidos a cada 30 s até o bot confirmar, sem duplicar). Mutados não entram no chat Discord ↔ jogo, e **a equipe fica protegida mesmo offline** pelo registro de «equipe conhecida». O bot **só registra**; não espelha punições.")
    g.sec("Kitsune")
    g.p("Quem manda no selo Kitsune **é o jogo**. O Discord segue: cargo na hora, selo vencido perde o cargo na checagem de 5 em 5 minutos, mexida manual no cargo de quem tem conta ligada é desfeita.")

    # ------------------------------------------------------------------ 14
    g.cap("O addon do Minecraft")
    g.p("O addon é um conjunto de **packs** para Minecraft Bedrock (versão do jogo 1.26.52). Fica na pasta `addon/`.")
    g.tabela(["Pack", "Papel"], [
        ["`vulpus_bp`", "Comportamento: os sistemas do jogo (scripts, entidades, blocos, itens, receitas, estruturas). Não precisa de experimento."],
        ["`vulpus_rp`", "Recursos: visual do menu, placar, glifos e texturas."],
        ["`vulpus_chat_bp`", "**Vulpus Chat**: chat com selo e nível. Opcional; exige o experimento **APIs Beta**."],
        ["`vulpus_ponte_bp`", "Ponte: um **repassador** que faz a chamada HTTP ao bot a pedido do addon principal. Só vale no **servidor dedicado** e exige APIs Beta; no jogo comum a ponte simplesmente não existe e ninguém é bloqueado."],
    ], [3.4, 13.0])
    g.sec("O que o jogador tem")
    g.bullets([
        "**Menu próprio** (item ou `/vulpus:menu`): Spawn, Casas, TPA, Voltar, Perfil, Caudas, Leilão, Clã, Ajustes, Regras e, para a staff, um botão extra.",
        "**Níveis e ranks** iguais aos do Discord, cargos e selos sobre a cabeça, placar lateral, 5 temas do menu (3 do selo Kitsune).",
        "**Clãs:** tag, base protegida, banco, guerras e alianças. **Leilão.** **Casas.** **Pets** (com carinho, só enfeite).",
        "**Minigames:** Spleef, Arcade, Skybound, The Hunter, duelos, masmorra e outros (o que está ligado depende do dono).",
        "**Etiqueta de combate:** 30 s em combate depois de bater ou apanhar; não dá para teleportar (duelos e minigames ficam de fora).",
        "**Staff:** modo Staff, manual dentro do jogo, denúncia (`/vulpus:denunciar`) e incidentes.",
    ])
    g.sec("Como o addon chega ao servidor")
    g.bullets([
        "O servidor de produção usa as pastas **`Vulpus_BP`** e **`Vulpus_RP`** (com maiúsculas) em `development_behavior_packs` e `development_resource_packs`. As pastas em minúsculas estão **mortas**.",
        "Os arquivos `world_behavior_packs.json` e `world_resource_packs.json` do mundo **fixam a versão exata** de cada pack. Subir arquivos sem atualizar esses JSON não muda nada no jogo.",
        "Antes de sobrescrever, comprime-se uma cópia (backup). Depois de subir, **relê-se cada arquivo do servidor e compara-se o sha256**: já aconteceu de o painel aceitar e não gravar.",
        "O reinício só acontece com **0 jogadores** (um vigia espera o servidor esvaziar). **Nunca reiniciar com gente jogando.**",
        "Depois de mudar o mapa do Hunter, alguém roda **`/vulpus:hunter atualizar`** dentro do jogo; senão o minigame fica fechado.",
    ])
    g.destaque("O texto do changelog do Minecraft vive em `addon/CHANGELOG.md` e é escrito para quem joga. O changelog do bot (`textos.py`) fala só do bot.", "Dois changelogs.")
    g.destaque("**Não testado dentro do jogo** (versão 0.3.169): captura do dano de projétil e flecha para o combate, barra de combate, corações e som do pet, drop de pólvora do Blaze. As regras puras foram testadas em Node.", "Estado.")

    # ------------------------------------------------------------------ 15
    g.cap("O banco de dados e os backups")
    g.p("Um arquivo SQLite (`kiza.db`) no caminho `DATABASE_PATH`. O pacote `database/` é o **único** que o toca, dividido em arquivos por assunto (economia, moderação, parcerias, clãs...). O arquivo `migrations.py` tem **mais de 60 migrações numeradas** que rodam sozinhas ao subir o bot; uma migração nunca é editada depois de aplicada, só acrescentada.")
    g.tabela(["Assunto", "Exemplos de tabelas"], [
        ["Pessoas e economia", "`perfis`, `transacoes` (livro-razão imutável), códigos de resgate"],
        ["Moderação", "casos, avisos, banimentos, auditoria administrativa, cortes, incidentes"],
        ["Comunidade", "memórias do cérebro, saudade, missões, perguntas do dia, booster"],
        ["Minecraft", "vínculos, Kitsune, blocos, mutes, clãs no Discord, atividade da equipe"],
        ["Parcerias e site", "parcerias, páginas, talentos, sessões do site"],
    ], [4.2, 12.2])
    g.sec("Backups")
    g.bullets([
        "**Diário e automático**, com retenção de **7** cópias (`BACKUP_RETENCAO`); não cria outro se já existe um com menos de 20 h. **`/backup`** cria na hora.",
        "A pasta de backup fica no **mesmo volume** do banco: **baixe uma cópia de vez em quando**.",
        "Opcional: copiar o backup compactado para um **bucket S3** fora do volume (variáveis `AWS_*` ou `BACKUP_S3_*`; inerte sem configuração) e enviar ao canal de logs (`BACKUP_ENVIAR_DISCORD=true`).",
    ])

    # ------------------------------------------------------------------ 16
    g.cap("Configuração: /setup, /ajustes e seed")
    g.bullets([
        "**`/setup`** (Admin): assistente em ordem: níveis de permissão (mapear Helper, Staff, Admin e os Headers) → cargos base (Visitante, Membro, Kitsune, Helper, botão **Criar cargo Porteiro**) → canais → painel de cargos → cargos de XP → publicações.",
        "**Publicar painéis:** regras, verificação, cargos, tíquetes e o aviso fixo. Republicar **edita**, não duplica.",
        "**Visibilidade:** escolhe um nível (Público, Membro, Helper, Staff, Admin) e a categoria; a Kiza ajusta `Ver Canal` e `Enviar Mensagens` **sem apagar** permissões de outros bots e pessoas.",
        "**`/configuracao`:** diagnóstico: o que falta, permissões que faltam à Kiza e cargos acima do dela.",
        "**`/ajustes`:** todos os números (limites, metas, retenções, horários).",
        "**`seed_vulpus.json` e `seed_apply.py`:** para servidor que já tem tudo criado, grava a configuração direto no banco **sem tocar o Discord**.",
    ])
    g.destaque("O cargo da Kiza precisa estar **acima** de Visitante, Membro, cores e dos cargos que ela dá ou tira. `/configuracao` avisa quando não está.", "Armadilha comum.")
    g.p("Sem comandos de prefixo (só barra e menção). `@everyone` e cargos ficam **desligados** nas menções do bot; só usuários. Comandos sincronizam globalmente ao subir (use `DEV_GUILD_ID` para testar na hora).")

    # ------------------------------------------------------------------ 17
    g.cap(f"Os {len(modulos)} módulos do bot")
    g.p(f"Cada módulo é um arquivo em `cogs/`. São **{len(modulos)} módulos e {n_cmds} comandos de barra**; esta lista é lida direto do código, então não envelhece. Comandos de grupo aparecem com o nome do grupo.")
    por_nome = {n: (r, c) for n, r, c in modulos}
    usados: set[str] = set()
    for titulo, nomes in GRUPOS:
        linhas = []
        for n in nomes:
            if n not in por_nome:
                continue
            usados.add(n)
            r, c = por_nome[n]
            cmds = ", ".join(f"`{x}`" for x, _ in c) if c else "—"
            linhas.append([f"`{n}`", limpar(r) or "(ver o módulo)", cmds])
        if linhas:
            g.sec(titulo)
            g.tabela(["Módulo", "O que faz", "Comandos"], linhas, [2.9, 7.3, 6.2])
    sobra = [n for n in por_nome if n not in usados]
    if sobra:
        g.sec("Outros")
        linhas = []
        for n in sobra:
            r, c = por_nome[n]
            linhas.append([f"`{n}`", limpar(r) or "(ver o módulo)", ", ".join(f"`{x}`" for x, _ in c) if c else "—"])
        g.tabela(["Módulo", "O que faz", "Comandos"], linhas, [2.9, 7.3, 6.2])

    # ------------------------------------------------------------------ 18
    g.cap("Colocar no ar")
    g.sec("Uma vez, no Discord Developer Portal")
    g.bullets([
        "Criar o aplicativo → **Bot** → *Reset Token* (o token vira `DISCORD_TOKEN`).",
        "Ligar os **Privileged Gateway Intents**: **Server Members** e **Message Content** (sem eles o bot não sobe direito).",
        "Convidar sem pedir Administrador; usar o link de convite do próprio portal.",
        "Para o login do site: preencher **OAuth2 › Redirects** com `<PAINEL_URL>/painel/callback`.",
    ])
    g.sec("No Railway")
    g.bullets([
        "Projeto a partir do repositório; o `railway.json` já manda iniciar com `python main.py`.",
        "**Add Volume** montado em **`/data`**.",
        "Cadastrar as variáveis **direto no painel** (nunca em arquivo).",
        "Se o Railway escolher Python antigo: `NIXPACKS_PYTHON_VERSION=3.12`.",
        "Gerar um **domínio público** para o serviço (a ponte e o site precisam dele).",
    ])
    g.tabela(["Variável", "Para que serve"], [
        ["`DISCORD_TOKEN`", "Token do bot (obrigatória)."],
        ["`DATABASE_PATH`", "Caminho do banco no volume, ex.: `/data/kiza.db`."],
        ["`MC_BRIDGE_TOKEN`", "Segredo da ponte (o mesmo no servidor de Minecraft). Sem ele a ponte não sobe."],
        ["`CEREBRO_API_KEY` (ou `ANTHROPIC_API_KEY`)", "Conversa da Kiza pela Anthropic (Kitsunes e dono)."],
        ["`GOOGLE_API_KEY`, `GROQ_API_KEY`, `NVIDIA_API_KEY`, `OPENROUTER_API_KEY`", "Provedores gratuitos da cadeia (reserva e conversa de quem não é Kitsune). Sem nenhuma chave de IA, só frases prontas."],
        ["`CEREBRO_PROVEDOR`, `CEREBRO_FALLBACKS`", "Provedor principal da cadeia e reservas em ordem (`provedor:modelo,...`)."],
        ["`CEREBRO_MODELO`", "Modelo da conversa (padrão do projeto)."],
        ["`DISCORD_CLIENT_ID`, `DISCORD_CLIENT_SECRET`, `PAINEL_URL`", "Login com Discord do site e do painel."],
        ["`MERCADOPAGO_*`, `PIX_EMAIL_PAGADOR`", "Apoio por PIX."],
        ["`MC_GUILD_ID`, `MC_MAX_JOGADORES`, `MC_SITE_URL`", "Ajustes da ponte e do site."],
        ["`BACKUP_*`, `AWS_*` / `BACKUP_S3_*`", "Backups e cópia externa."],
        ["`DEV_GUILD_ID`, `LOG_LEVEL`, `COGS_DESATIVADOS`", "Teste e diagnóstico."],
    ], [6.0, 10.4])
    g.sec("Depois de subir")
    g.bullets([
        "**1.** Subir o cargo da Kiza na lista de cargos.",
        "**2.** `/setup` (permissões, cargos base, canais, painel de cargos) e **Publicar painéis**.",
        "**3.** `/configuracao` para conferir; `/ajustes` para os números.",
        "**4.** `/administracao setup` para criar as categorias da equipe.",
        "**5.** `/rede publicar` para postar a lista da rede Anúbis.",
        "**6.** Conferir os logs: comandos sincronizados, ponte de pé e nenhum aviso de módulo com falha.",
    ])
    g.p("Para rodar localmente: `pip install -r requirements-dev.txt`, copiar `.env.example` para `.env`, preencher e rodar `python main.py`; `pytest -q` roda os testes.")

    # ------------------------------------------------------------------ 19
    g.cap("A organização do servidor (02/12/2026)")
    g.p("O servidor foi analisado inteiro (**113 itens**, entre categorias e canais), e o que estava sobrando foi separado numa categoria própria, usando a ferramenta de organização do projeto ANÚBIS. A ferramenta **simula antes**, **grava backup**, aplica e **confere relendo o servidor**. Ela nunca apaga nada.")
    g.sec("O que foi feito")
    g.bullets([
        "**Ordem das categorias:** ENTRADA, LOJA E APOIO, UNIVERSO VULPUS, INFORMAÇÕES, SOCIAL, DISCORD, MINEZIN, Proximidade, MISC (suporte), CORTES; depois a equipe (Central, Helpers, Staff, Liderança, Administração, Quarto do KOPE, Arquivo da equipe); e por último SOBRAS.",
        "**Categoria nova SOBRAS** (escondida; só quem tem Administrador vê), com **3 canais**: um separador decorativo do layout antigo (a última conversa foi em 28/10, só brincadeira de contagem de membros), o marcador «SYSTEM-END» do layout antigo (nunca teve mensagem) e um canal decorativo de MINEZIN (nunca teve mensagem).",
        "Nenhum canal foi **apagado ou renomeado**. Nenhuma permissão foi alterada além da do próprio movimento.",
        "O plano está em `docs/organizacao/plano-vulpus.json` (usa ids, porque há canais com o mesmo nome).",
    ])
    g.sec("Como desfazer")
    g.codigo("""
set DISCORD_TOKEN=...   (token da Kiza; nunca em arquivo)

REM desfaz tudo (volta categorias, posições e permissões)
python ../ANUBIS/tools/organizar_servidor.py
   --restaurar <arquivo de backup>
   --guild <id do servidor VULPUS> --aplicar
""")
    g.p("O backup desta organização está em `Projetos/_backups-organizacao/`, **fora dos repositórios** (ele guarda ids e permissões da comunidade).")
    g.sec("O que ficou como estava")
    g.bullets([
        "Os **97 cargos** da VULPUS não foram mexidos.",
        "Canais de atendimento antigos em MISC (suporte) e os de CORTES encerrados ficam onde estão, como histórico.",
        "A **Kiza** não precisou de mudança de código; foi só organização do servidor (por isso não houve nova versão do bot).",
    ])

    # ------------------------------------------------------------------ 20
    g.cap("Segurança e privacidade")
    g.bullets([
        "Tokens e chaves **só em variáveis de ambiente**; `.gitignore` protege `.env` e `*.db`. Chaves que já passaram por conversa devem ser **giradas** (Reset Token).",
        "**Nada se apaga** nas ferramentas de organização; backup antes de qualquer mudança.",
        "O livro-razão `transacoes` é imutável; cada pagamento PIX só vale uma vez.",
        "Dados pessoais têm prazo: descrição e denunciante de incidentes são apagados em 365 dias; histórico de blocos em 30.",
        "A ponte exige `MC_BRIDGE_TOKEN`. O login do site não usa cookie (token no cabeçalho), guarda só o hash e expira em 7 dias.",
        "Menores de idade existem na comunidade: por isso a «dupla de toca» não tem tom romântico, o Mines usa só moeda virtual e a Kiza segue regras de segurança no cérebro (crise e tentativa de manipulação).",
        "**Mudanças no servidor com gente jogando:** nunca reiniciar o servidor de Minecraft com jogadores online.",
    ])

    # ------------------------------------------------------------------ 21
    g.cap("O que está pronto de verdade")
    g.tabela(["Item", "Situação", "Como foi comprovado"], [
        ["Bot Kiza", f"**Testado** ({VERSAO})", "Mais de 1.500 testes automáticos passam (2 pulados); no Railway com deploy automático pelo remote `luz`."],
        ["Organização do servidor", "**Aplicado e conferido**", "Servidor relido depois; só mudaram as posições e os 3 canais de SOBRAS."],
        ["Ponte HTTP", "**Testada** (código); em produção", "Testes das rotas; o jogo já a usa."],
        ["Addon (BP 0.3.169)", "**Subido ao servidor**", "Arquivos relidos e conferidos por sha256. Regras puras testadas em Node."],
        ["Combate 30 s, Blaze, pets", "**Não testado dentro do jogo**", "Falta teste com cliente."],
        ["Cérebro v2 (provedores)", "**Camada ligada; plano aberto**", "O cog já usa a cadeia (reserva e conversa de quem não é Kitsune). As fases seguintes do plano (avaliação, recuperação de conhecimento, validador) seguem abertas em `docs/CEREBRO_V2.md`."],
        ["Canal Zoeira, `/administracao setup`", "**Depende do dono**", "Precisa rodar `/setup` e os painéis."],
        ["Decisão do cargo `1550349143287922688`", "**Depende do dono**", "Ficou em aberto."],
        ["Espelhar punição Discord ↔ jogo", "**Não aprovado**", "O bot só registra."],
        ["Remote `origin` do repositório", "**Desatualizado**", "O destino que vale é o remote `luz`."],
    ], [5.4, 4.0, 7.0])

    # ------------------------------------------------------------------ 22
    g.cap("Problemas comuns")
    g.tabela(["Sintoma", "Causa provável", "O que fazer"], [
        ["A Kiza não dá cargo", "O cargo dela está abaixo do cargo a dar", "Subir o cargo da Kiza; conferir com `/configuracao`."],
        ["Comandos não aparecem", "A sincronização demora ou falhou", "Esperar; ver o aviso no log geral; `DEV_GUILD_ID` para testar na hora."],
        ["Saldo sumiu depois de um deploy", "Sem volume em `/data` ou `DATABASE_PATH` errado", "Montar o volume e apontar o banco para ele."],
        ["A Kiza responde só frase pronta", "Sem chave de IA, teto do dia atingido ou pessoa não é Kitsune", "Conferir `/status` e as variáveis."],
        ["Jogo sem conversar com o bot", "`MC_BRIDGE_TOKEN` diferente, domínio errado ou token ausente", "Conferir o token nos dois lados e `/mc/saude`."],
        ["Conta do jogo com tela preta", "Conta ainda não vinculada", "Pegar o código e usar `/minecraft vincular`."],
        ["Mudança no addon não aparece", "JSON do mundo fixa a versão do pack, ou subiu para pasta morta", "Atualizar `world_*_packs.json`; usar `Vulpus_BP` e `Vulpus_RP`."],
        ["Minigame Hunter fechado", "Mapa trocado, arenas «a refazer»", "Rodar `/vulpus:hunter atualizar` no jogo."],
        ["Pagamento PIX não liberou", "Mercado Pago ainda não aprovou ou valor/referência diferentes", "A Kiza reconfere a cada 15 s; ver a cobrança pendente."],
        ["Tíquete não fecha", "Sem canal de logs para guardar a transcrição", "Configurar o canal de logs no `/setup`."],
    ], [4.2, 6.0, 6.2])

    # ------------------------------------------------------------------ 23
    g.cap("Glossário")
    g.tabela(["Palavra", "Quer dizer"], [
        ["**Kiza**", "A mascote kitsune e o bot da VULPUS."],
        ["**Caudas**", "A moeda da VULPUS (saldo único entre Discord e jogo)."],
        ["**Shards**", "A moeda própria da Jornada (painel do `/daily`)."],
        ["**Kitsune**", "O selo de apoio ao servidor; só estilo e conveniência."],
        ["**Jornada**", "O painel do `/daily` com sequência, conquistas, loja e histórico."],
        ["**Toca**", "A comunidade (o servidor), no jeito da Kiza falar."],
        ["**Cog**", "Um módulo do bot (um arquivo em `cogs/`)."],
        ["**Ponte**", "A API HTTP do bot que o servidor de Minecraft consulta."],
        ["**Addon / pack**", "Conjunto de arquivos que muda o Minecraft Bedrock (comportamento, recursos)."],
        ["**Header**", "Staff ou Helper com cargo extra de liderança."],
        ["**Corte**", "Canal de julgamento de um caso, com defesa e aprovação."],
        ["**Incidente**", "Denúncia ou alerta para investigar; nunca prova nem punição automática."],
        ["**Cérebro**", "A conversa por IA da Kiza."],
        ["**Migração**", "Atualização numerada do banco, aplicada uma vez."],
        ["**Volume / Deploy**", "Disco permanente no Railway / subir uma versão nova."],
        ["**Intent**", "Permissão que o bot pede ao Discord para ver membros e mensagens."],
        ["**Webhook**", "Endereço que permite postar com outro nome e foto."],
        ["**SLA**", "Prazo combinado de resposta (60 min para assumir tíquete)."],
        ["**Sobras**", "Categoria com canais sem uso, separados sem apagar nada."],
    ], [4.2, 12.2])

    return g.salvar()


if __name__ == "__main__":
    print(main())
