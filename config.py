"""Configuração global da Kiza.

O que varia por servidor (canais, cargos, valores) vive no banco e é editado
via /setup e /ajustes. Aqui ficam só variáveis de ambiente e constantes de código.
"""
from __future__ import annotations

import os
from pathlib import Path

try:  # python-dotenv é opcional em produção (o Railway injeta as variáveis)
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:  # pragma: no cover
    pass


def _flag(nome: str, padrao: bool) -> bool:
    bruto = os.getenv(nome)
    if bruto is None:
        return padrao
    return bruto.strip().lower() in {"1", "true", "sim", "yes", "on"}


def _inteiro(nome: str, padrao: int) -> int:
    try:
        return int(os.getenv(nome, str(padrao)))
    except ValueError:
        return padrao


VERSAO = "1.49.7"

# --------------------------------------------------------------------------- ambiente
DISCORD_TOKEN = os.getenv("DISCORD_TOKEN", "")
DATABASE_PATH = os.getenv("DATABASE_PATH", "kiza.db")
# Cérebro (IA de conversa) pela API da Anthropic. Sem chave, a Kiza volta às frases fixas de textos.py.
# A chave vai em CEREBRO_API_KEY (ANTHROPIC_API_KEY também vale). Tolera espaço sobrando ao colar no painel da Railway.
CEREBRO_API_KEY = next((v.strip() for k, v in os.environ.items() if k.strip() == "CEREBRO_API_KEY"), "")
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "").strip()
# Modelo: claude-opus-5-5 (padrão, o mais esperto) · claude-sonnet-5-5 (metade do preço) · claude-haiku-5-5 (~40x mais barato)
CEREBRO_MODELO = (os.getenv("CEREBRO_MODELO") or "claude-opus-5-5").strip()
if not CEREBRO_MODELO.startswith("claude-"):  # sobrou um modelo do provedor antigo (Groq/Gemini) na variável: ignora
    CEREBRO_MODELO = "claude-opus-5-5"
# Onde a Kiza posta sozinha (cog presenca). Dá para trocar por servidor com a config presenca_canal_midia / presenca_canal_publicacoes.
CANAL_MIDIAS_ID = _inteiro("CANAL_MIDIAS_ID", 1549291538138529852)
CANAL_PUBLICACOES_ID = _inteiro("CANAL_PUBLICACOES_ID", 1555798080798851163)
# Central de Divulgação (cog divulgacao): o antigo canal de publicações virou o painel dela. A config canal_divulgacao (por servidor) manda mais que isto.
CANAL_DIVULGACAO_ID = _inteiro("CANAL_DIVULGACAO_ID", 1555798080798851163)
# Canal dos avisos de apoio confirmado (Kitsune comprado, doação e meta completa): 💖・apoiadores-amo-vcs. Se o canal não existir no servidor,
# os avisos vão para o canal de doações, como antes.
# Canal do painel de calls (📞・callmaker). Se o canal não existir no servidor, o cog fica quieto.
# Canal do painel do Ateliê da Toca (🅾・atelie).
# Presente único para quem usa a tag do servidor (Tag da Toca).
TAG_BONUS_CAUDAS = _inteiro("TAG_BONUS_CAUDAS", 300)
TAG_BONUS_XP = _inteiro("TAG_BONUS_XP", 100)
CANAL_ATELIE_ID = _inteiro("CANAL_ATELIE_ID", 1579529406408560650)
CANAL_CALLMAKER_ID = _inteiro("CANAL_CALLMAKER_ID", 1579173351937540176)
CANAL_APOIADORES_ID = _inteiro("CANAL_APOIADORES_ID", 1565726591722463252)
# Canal 🦊⧽﹎seja-um-kitsune: onde fica o painel dos Boosters (junto do painel do Kitsune).
CANAL_SEJA_KITSUNE_ID = _inteiro("CANAL_SEJA_KITSUNE_ID", 1549277768015937597)
# Quem aprova envios e recompensas da divulgação, além do dono do servidor: ids do Discord separados por vírgula. NÃO há canal padrão para a
# equipe ver os pedidos: sem canal configurado (/divulgacao canal-admin), os pedidos vão por mensagem privada só para essas pessoas.
DIVULGACAO_APROVADORES = tuple(int(x) for x in os.getenv("DIVULGACAO_APROVADORES", "").replace(" ", "").split(",") if x.isdigit())
# Quem é professor da Kiza na aula de humanidade (conversa no privado, lições, progresso): ids do Discord separados por vírgula. O dono do servidor também é.
AULA_PROFESSORES = tuple(int(x) for x in os.getenv("AULA_PROFESSORES", "1532908192269602958").replace(" ", "").split(",") if x.isdigit())
# Chave da API do YouTube Data (opcional): liga a consulta automática de visualizações de Shorts. TikTok e Instagram são verificação manual.
YOUTUBE_API_KEY = os.getenv("YOUTUBE_API_KEY", "").strip()
BACKUP_DIR = os.getenv("BACKUP_DIR", str(Path(DATABASE_PATH).resolve().parent / "backups"))
MIDIA_DIR = os.getenv("MIDIA_DIR", str(Path(DATABASE_PATH).resolve().parent / "midias"))  # arquivos enviados para as páginas (imagens, vídeos, áudios, fontes), no volume
BACKUP_RETENCAO = _inteiro("BACKUP_RETENCAO", 7)
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO").upper()
# Se definido, os comandos são sincronizados só nesse servidor (aparecem na hora; útil em testes).
DEV_GUILD_ID = _inteiro("DEV_GUILD_ID", 0) or None

# Servidores da CASA (a VULPUS), separados por vírgula. Só neles a Kiza age como bot completo (loops, listeners, comandos, IA); em servidor
# parceiro ela só cuida de parceria. Vazio = na primeira execução depois da atualização ela adota como casa todos os servidores em que já está.
SERVIDORES_CASA = tuple(int(x) for x in os.getenv("SERVIDORES_CASA", "").replace(" ", "").split(",") if x.isdigit())

# --------------------------------------------------------------------------- cogs por flag
COGS_PADRAO = [
    "anubis_ponte",
    "anubis_campanhas",
    "atendimento_anubis",
    "antivacuo",
    "jornada",
    "perguntas_do_dia",
    "boas_vindas_servidor",
    "conversa_servidor",
    "bump_servidor",
    "limpeza_inativos",
    "configuracao",
    "entrada",
    "cargos",
    "cargos_visual",
    "logs",
    "info",
    "moderacao",
    "corte",
    "negociacoes",
    "permissoes_adm",
    "transparencia",
    "honeypot",
    "guarda_identidade",
    "booster",
    "automod",
    "canais",
    "xp",
    "economia",
    "casamento",
    "mines",
    "geral",
    "manutencao",
    "vitrine",
    "vida",
    "bump",
    "pings",
    "fidelidade",
    "publicacao_video",
    "aula",
    "cerebro",
    "presenca",
    "figurinhas",
    "quiz",
    "missoes",
    "apoio",
    "convites",
    "placares",
    "reis",
    "kitsune_extras",
    "engajamento",
    "feedback",
    "seguranca",
    "incidentes",
    "divulgacao",
    "saudade",
    "paginas",
    "novidades",
    "instagram",
    "perfil_config",
    "atelie",
    "callmaker",
    "aventura",
    "tag_servidor",
    "pendencia_clear",
    "zoeira",
    "rede",
]
_desativados = {c.strip() for c in os.getenv("COGS_DESATIVADOS", "").split(",") if c.strip()}
COGS = [c for c in COGS_PADRAO if c not in _desativados]
# Ponte com o Minecraft (cogs_minecraft/ponte.py): liga o chat, o vínculo das contas e a sincronização de Caudas e XP.
# Só abre a porta HTTP se MC_BRIDGE_TOKEN estiver definido (veja cogs_minecraft/README.md).
ENABLE_MINECRAFT = _flag("ENABLE_MINECRAFT", True)
# Canais da ponte quando o /setup não definiu nada (chave de CANAIS_CONFIG -> id do canal).
MC_CANAIS_PADRAO = {
    "mc_chat": 1549284652483616850,  # 💬・chat-bridge
    "mc_ip": 1561048542976680107,  # 🚪・ip-e-porta
    "mc_historico": 1549286294813806702,  # 📖・histórico
    "mc_login": 1561363701435469897,  # ✅・log-in
    # CATEGORIA contadora: o /setup não escolhe categoria, então fica só aqui (「💚」【⟬ Há N pessoas onlines! ⟭】: o nome mostra quantos jogam agora)
    "mc_online": 1578950023125672029,
}
# Servidores de Minecraft Bedrock (painel do ip-e-porta). Troque aqui se mudar.
MC_SERVIDORES = (
    ("principal", "plus-01.bedhosting.com.br", 27151),
    ("alternativo", "vulpus.bedrock.net.br", 27151),
)
# Site da Vulpus (Railway): a página /entrar abre o Minecraft já com o servidor (o Discord só deixa clicar em https).
MC_SITE_URL = os.getenv("MC_SITE_URL", "https://site-production-f47b.up.railway.app")
# Foto de quem fala no chat do jogo e não é Kitsune (uma cara cinza, hospedada no site); Kitsune usa a foto do Discord.
MC_AVATAR_PADRAO = os.getenv("MC_AVATAR_PADRAO", MC_SITE_URL.rstrip("/") + "/img/jogador-cinza.png")
MC_MAX_JOGADORES = _inteiro("MC_MAX_JOGADORES", 12)
# Painel do site (login com Discord), servido pelo próprio bot: endereço público do serviço no Railway (o retorno do login é <isto>/painel/callback).
PAINEL_URL_PADRAO = "https://botmine-production-70b0.up.railway.app"
# Cargo Kitsune do Discord (o /setup pode trocar): quem manda é o selo dentro do jogo, o cargo só espelha.
CARGO_KITSUNE_PADRAO = 1550348302065860649
# Cargo dado a quem sugeriu algo útil que o dono aprovou ou usou.
CARGO_SUGESTOR_ID = 1561367707914604594
# Canal dos updates do Minecraft (canal fixo dos updates; não aparece no menu do /setup por causa do limite de 25 opções)
CANAL_UPDATES_MC_ID = 1555314364838580307
# Canal dos placares (usado quando "placares" não está no /setup)
CANAL_PLACARES_ID = 1561554021989359616
# O Discord só deixa renomear um canal 2 vezes a cada 10 minutos: o contador usa no máximo MC_CONTADOR_LIMITE trocas por
# janela de MC_CONTADOR_JANELA segundos (a primeira de cada janela é imediata; a mudança que não couber espera a vez dela).
MC_CONTADOR_JANELA = 600
MC_CONTADOR_LIMITE = 2
# O servidor manda o status a cada minuto; sem notícias por tanto tempo, o painel mostra "fora do ar".
MC_STATUS_VALIDADE = 180

# --------------------------------------------------------------------------- identidade visual
NICK_KIZA = "☕ | Kiza"  # apelido da Kiza nos servidores; o on_ready corrige se alguém mudar
COR_PRINCIPAL = 0xF28C38  # laranja-raposa
COR_OK = 0x7BC96F
COR_ERRO = 0xE5534B
COR_AVISO = 0xF5C542
COR_INFO = 0x6CB4EE

# ID do comando /bump do DISBOARD: vira um atalho clicável (</bump:ID>) nas mensagens da Kiza.
DISBOARD_BUMP_CMD_ID = 947088344167366698

# Moeda: troque só aqui.
MOEDA_NOME = "Caudas"
MOEDA_SINGULAR = "Cauda"
MOEDA_EMOJI = "🦊"

# --------------------------------------------------------------------------- níveis de permissão
NIVEL_MEMBRO = 0
NIVEL_HELPER = 1
NIVEL_STAFF = 2
NIVEL_ADMIN = 3
# Os Headers (líder da Staff e líder dos Helpers) não são um nível novo: contam como Staff e Helper, com extras de líder
# (comandos como /equipe). NIVEL_HEADER só existe para a mensagem de "sem permissão".
NIVEL_HEADER = 10
NOMES_NIVEL = {0: "Membro", 1: "Helper", 2: "Staff", 3: "Admin", NIVEL_HEADER: "Header (ou Admin)"}

# --------------------------------------------------------------------------- funções configuráveis
CANAIS_CONFIG = {
    "boas_vindas": "Boas-vindas",
    "adeus": "Adeus",
    "regras": "Regras",
    "verificacao": "Verificação (botão 'Li e aceito')",
    "painel_cargos": "Painel de cargos",
    "tickets": "Painel de tickets",
    "logs_mod": "Logs de moderação (e transcrições)",
    "logs_gerais": "Logs gerais",
    "sugestoes": "Sugestões",
    "enquetes": "Enquetes do servidor (só Kitsunes votam; o resultado vale como sugestão)",
    "instagram": "Instagram (posts dos membros; só quem ligou o perfil posta)",
    "zoeira": "Zoeira (anúncios descontraídos: canal SEPARADO dos avisos oficiais; só marca quem pediu para receber)",
    "pings": "Pings (painel para escolher quais avisos receber; cada ping rende Caudas e XP extras no /daily)",
    "aviso_status": "Aviso fixo (ex.: \"em construção\", status de um addon futuro)",
    "infos": "Infos (fórum ou texto: apresentação do servidor)",
    "kitsune": "Seja um Kitsune (vantagens do VIP)",
    "lore": "Lore (história da Kiza e da toca)",
    "novato": "Guia do novato (só quem tem o cargo Novato vê; a Kiza publica o passo a passo)",
    "changelog": "Changelog (novidades da Kiza)",
    "placares": "Placares (ranking de call, maior sessão de jogo e mais tempo de jogo)",
    "reis": "Reis (anúncios de coroação e de roubo de tempo do THE THREE CROWNS; sem canal configurado, uso o canal histórico e, na falta dele, o de placares)",
    "comandos": "Comandos (guia dos comandos)",
    "duvidas": "Dúvidas (fórum ou texto: perguntas frequentes)",
    "chat": "Chat principal (pergunta do dia, drops, conversa)",
    "perolas": "Pérolas (mural das mensagens mais curtidas)",
    "bump": "Bump (onde lembrar do /bump do DISBOARD; sem isso, uso o canal do último bump)",
    "mc_chat": "Chat do Minecraft (ponte: mensagens, entradas, saídas, mortes e sequências do jogo)",
    "mc_ip": "IP e porta do servidor de Minecraft (painel com status)",
    "mc_historico": "Histórico da Vulpus (clãs e guerras do Minecraft)",
    "mc_login": "Login do Minecraft (painel de vínculo e registro de entradas)",
    "doacoes": "Doações e metas (painel de apoio por PIX e mural de quem ajudou)",
    "feedback": "Dar feedback (painel com o botão)",
    "feedbacks": "Feedbacks (onde a staff lê)",
    "changelog_mc": "Updates do Minecraft (changelog do jogo)",
    "midia": "Mídias (onde a Kiza reage a imagens e vídeos)",
    "publicacoes": "Publicações (canal de posts que contam para a fidelidade)",
    "honeypot": "Honeypot (canal-isca: quem escrever é expulso; a equipe é imune)",
    "transparencia": "Transparência (decisões e explicações da equipe)",
    "negociacoes": "Negociações (fórum de anúncios de venda, compra e troca)",
    "parcerias": "Parcerias (mural das comunidades parceiras)",
    "pedir_parceria": "Pedir parceria (botão que abre o pedido)",
    "requisitos": "Requisitos para parceria",
    "parcerias_divulgacao": "Divulgação de parcerias (onde a Kiza divulga os parceiros das Mega Parcerias)",
    "parcerias_equipe": "Parcerias da equipe (privado: pedidos para aprovar, avisos e relatórios)",
    "servidores": "Servidores (♊☏-servidores-☏♊: lista das comunidades da rede Anúbis; publique com /rede publicar)",
}
MAX_OPCOES_MENU = 25  # limite do Discord por menu de seleção: o /setup divide os canais em blocos deste tamanho


def blocos_de_canais(tamanho: int = MAX_OPCOES_MENU) -> list[list[tuple[str, str]]]:
    """CANAIS_CONFIG dividido em blocos que cabem num menu do Discord (um menu por bloco)."""
    itens = list(CANAIS_CONFIG.items())
    return [itens[i : i + tamanho] for i in range(0, len(itens), tamanho)]

# Se um desses canais não estiver no /setup, a Kiza procura um canal cujo nome contenha a palavra
# (sem acento e sem maiúscula). Configurar no /setup sempre vence.
CANAIS_POR_NOME = {
    "infos": "infos",
    "kitsune": "kitsune",
    "lore": "lore",
    "novato": "novato",
    "reis": "historico",  # os avisos de coroação moram no canal histórico (a história do servidor)
    "apresentacoes": "apresentacoes",
    "changelog": "changelog",
    "comandos": "comandos",
    "duvidas": "duvidas",
    "chat": "chat",
    "perolas": "perolas",
    "doacoes": "doac",
    "enquetes": "enquetes",
    "pings": "pings",
    "instagram": "instagram",
    "parcerias": "parceria",
    "pedir_parceria": "pedir",
    "requisitos": "requisit",
    "servidores": "servidores",
}
# Canais de função que o dono já tem no servidor e que valem quando o /setup não definiu nada e nenhum nome bate.
# lore: o canal da história da Kiza.
CANAIS_PADRAO_ID = {"lore": 1555290916829401221}
# Feedback: canais fixos (usados quando o /setup não definir `canal_feedbacks` / `canal_feedback`).
CANAL_FEEDBACKS_ID = 1563968537796550727  # feedbacks (onde a staff lê os feedbacks)
CANAL_DAR_FEEDBACK_ID = 1563967949344211054  # dar-feedback (painel com o botão)
# Pings: cargos que a pessoa escolhe para receber avisos. Cada ping ligado soma no /daily do Discord e na diária do Minecraft
# (valores em /ajustes: ping_daily_caudas e ping_daily_xp). (chave, emoji, nome, descrição). O cargo de cada um fica guardado em
# `cargo_ping_<chave>`; o bump continua usando o `cargo_bump` de sempre.
PINGS = (
    ("avisos", "📢", "Avisos", "Avisos importantes da toca e da staff."),
    ("changelog_discord", "📝", "Changelog do Discord", "Novidades do servidor do Discord."),
    ("changelog_mine", "⛏️", "Changelog do Minecraft", "Atualizações do servidor de Minecraft."),
    ("eventos", "🎉", "Eventos", "Eventos, minigames e temporadas."),
    ("boas_vindas", "👋", "Boas-vindas", "Aviso de gente nova chegando, para receber bem."),
    ("jogar", "🎮", "Chamar para jogar", "Quando alguém chama a galera para jogar."),
    ("enquetes", "📊", "Enquetes", "Quando abre uma enquete do servidor."),
    ("sorteios", "🎁", "Sorteios", "Sorteios e prêmios."),
    ("lore", "🌙", "Lore da Kiza", "Quando sai um capítulo novo da história."),
    ("bump", "🚀", "Bump", "Quando dá para usar o /bump de novo."),
)


def chave_cargo_ping(chave: str) -> str:
    """Chave de config do cargo de um ping."""
    return "cargo_bump" if chave == "bump" else f"cargo_ping_{chave}"


CARGOS_BASE = {
    "visitante": "Visitante (cargo de quem acabou de entrar)",
    "membro": "Membro (após aceitar as regras)",
    "kitsune": "Kitsune (VIP cosmético)",
    "bump": "Avisos de bump (mencionado quando dá para dar /bump de novo)",
    "porteiro": "Porteiro (marcado nas boas-vindas para a equipe receber quem chega)",
    "helper": "Helper (dado pela staff no tíquete Solicitar rank)",
    "header_staff": "Header Staff (líder da Staff: leva o cargo Staff e os extras de líder, no Discord e no jogo)",
    "header_helper": "Header Helper (líder dos Helpers: leva o cargo Helper e os extras de líder, no Discord e no jogo)",
    "exilado": "Exilado (cargo-tag de quem está em exílio do Minecraft; criado sozinho se não houver)",
    "apoiador": "Apoiador (quem já doou por PIX; a Kiza dá sozinha)",
    "novato": "Novato (dado a quem entra e tirado sozinho depois de alguns dias)",
    "parceiro": "Parceiro (quem responde por uma parceria ativa; a Kiza dá ao aprovar e tira ao encerrar; criado sozinho se não houver)",
}
GRUPOS_CARGOS = {
    "cores": {"titulo": "🎨 Cores", "placeholder": "🎨 Escolha a cor do seu nome"},
    "genero": {"titulo": "🦊 Como você se identifica", "placeholder": "🦊 Como você se identifica?"},
    "dm": {"titulo": "📨 Mensagens diretas", "placeholder": "📨 Como está sua DM?"},
    "idade": {"titulo": "🎂 Faixa etária (só identificação)", "placeholder": "🎂 Sua faixa etária (opcional)"},
}
# Banners: assets/banners/<nome>.(webp|png|gif|jpg). Variantes <nome>_1, <nome>_2... são sorteadas. Sem arquivo, sai sem imagem.
PASTA_BANNERS = Path(__file__).resolve().parent / "assets" / "banners"
# Emoji de cada cargo do painel, pelo NOME do cargo (sem acento/maiúscula importar). Sem entrada, sai sem emoji.
EMOJIS_CARGOS = {
    "sun": "☀️", "moon": "🌙", "nebulosa": "🔮", "manteiga": "🧈",
    "morango": "🍓", "oceano": "🌊", "selva": "🌿", "melancia": "🍉",
    "pessego": "🍑", "lavanda": "💜", "menta": "🍃", "cereja": "🍒", "rubi": "❤️‍🔥", "aurora": "🌌", "ambar": "🔶",
    "galaxia": "🌠", "nove caudas": "🦊",
    "garoto": "💙", "garota": "💗", "nao-binario": "💛",
    "dm liberada": "📬", "dm fechada": "📪",
    "+18": "🔞", "-18": "🌱",
}
CATEGORIAS_TICKET = [
    # (chave, rótulo, emoji, descrição)
    ("duvida", "Dúvida", "❓", "Perguntas sobre o servidor"),
    ("denuncia", "Denúncia", "🚨", "Denunciar alguém ou algo"),
    ("parceria", "Parceria", "🤝", "Propostas de parceria"),
    ("outro", "Outro", "💬", "Qualquer outro assunto"),
    ("rank", "Solicitar rank", "🎖️", "Pedir para subir a Helper (com provas)"),
    ("feedback", "Receber feedback saldo", "💰", "Pedir o código de 1.000 Caudas depois de avaliar no DISBOARD"),
]
NIVEIS_XP_OPCOES = list(range(1, 21))  # 1..20: um cargo por nível (combina com um ladder tipo "LV 01".."LV 20")

# --------------------------------------------------------------------------- visibilidade de categoria/canal
# Cada tier vira permission overwrites de verdade (view_channel/send_messages) quando o admin clica em
# "Aplicar permissões" no /setup. A ordem aqui é a ordem mostrada no menu.
TIERS_VISIBILIDADE = {
    "publico": "🌐 Público (até quem não verificou; só Staff/Admin postam)",
    "membro": "🙂 Membro ou acima",
    "helper": "🛡️ Helper ou acima",
    "staff": "🔨 Staff ou acima",
    "admin": "👑 Só Admin",
}

# --------------------------------------------------------------------------- ajustes numéricos por servidor
# chave: (padrão, mínimo, máximo, descrição). Editáveis com /ajustes.
AJUSTES = {
    # Menos XP por mensagem desde que o Minecraft também dá XP (o XP é um só: veja cogs_minecraft/ponte.py).
    "xp_min": (8, 1, 500, "XP mínimo por mensagem"),
    "xp_max": (14, 1, 500, "XP máximo por mensagem"),
    "xp_cooldown": (60, 5, 3600, "Segundos entre mensagens que rendem XP"),
    "xp_aviso_nivel": (1, 0, 1, "1 = avisa no chat quando alguém sobe de nível"),
    "kitsune_xp_pct": (100, 0, 500, "Bônus de XP do cargo Kitsune (%) — 100 = 2x"),
    "kitsune_daily_pct": (0, 0, 500, "Bônus no daily do cargo Kitsune (%)"),
    "daily_base": (100, 1, 100000, "Valor base do /daily"),
    "daily_passo": (10, 0, 10000, "Acréscimo por dia de sequência no /daily"),
    "daily_streak_max": (7, 1, 60, "Dias de sequência que aumentam o /daily"),
    # Forgotten Depths (Daily Aventura): o teto diário de Caudas é SÓ do que a aventura rende (o Daily tradicional continua pago à parte; veja docs/AVENTURA.md)
    "aventura_ativa": (1, 0, 1, "1 = Daily Aventura ligado no site (0 desliga as partidas novas)"),
    "aventura_limite_dia": (60, 0, 5000, "Teto diário de Caudas ganhas na Aventura (por pessoa)"),
    "aventura_bonus_vitoria": (10, 0, 1000, "Caudas extras por derrotar o chefe (entram no teto diário)"),
    "aventura_duracao_min": (45, 5, 240, "Minutos máximos de uma partida da Aventura"),
    "pagar_max": (5000, 1, 1000000, "Valor máximo por /pagar"),
    "mines_min_aposta": (10, 1, 100000, "Aposta mínima no Mines"),
    "mines_max_aposta": (500, 1, 100000, "Aposta máxima no Mines"),
    "casamento_custo": (2000, 0, 1000000, "Custo do pedido de união"),
    "casamento_expira_h": (24, 1, 168, "Horas até um pedido de união expirar"),
    "aviso_limite": (3, 1, 20, "Avisos ativos para o timeout automático"),
    "aviso_timeout_min": (30, 1, 40320, "Minutos do timeout automático por avisos"),
    "automod_antispam": (1, 0, 1, "1 = antispam ligado"),
    "automod_convites": (1, 0, 1, "1 = bloqueia convites de outros servidores"),
    "automod_links": (0, 0, 1, "1 = bloqueia links"),
    "automod_mencoes": (1, 0, 1, "1 = bloqueia menções em massa"),
    "automod_spam_msgs": (6, 3, 30, "Mensagens na janela que contam como spam"),
    "automod_spam_janela": (8, 3, 60, "Janela do antispam (segundos)"),
    "automod_mencoes_max": (5, 2, 50, "Máximo de menções por mensagem"),
    "automod_mencoes_grave": (12, 5, 200, "Menções numa mensagem que viram timeout na hora (raid)"),
    "automod_strikes": (3, 1, 10, "Infrações do automod (em 2 min) até o timeout"),
    "automod_timeout_min": (5, 1, 1440, "Minutos do timeout curto do automod"),
    "ticket_sla_min": (60, 0, 10080, "Minutos até lembrar a staff de um ticket sem dono (0 = desliga)"),
    "ticket_ping_staff": (1, 0, 1, "1 = menciona a staff ao abrir ticket"),
    "qotd_hora": (19, -1, 23, "Hora da pergunta do dia (-1 = desliga)"),
    "qotd_premio": (50, 0, 100000, "Caudas para quem responder a pergunta do dia"),
    "perolas_min": (3, 1, 50, "Reações ⭐ para uma mensagem virar pérola"),
    "drop_max_dia": (3, 0, 20, "Drops de Caudas por dia no chat (0 = desliga)"),
    "drop_min": (30, 1, 100000, "Valor mínimo de um drop"),
    "drop_max": (80, 1, 100000, "Valor máximo de um drop"),
    "conversa": (1, 0, 1, "1 = Kiza responde menções e cumprimentos"),
    "reacoes": (1, 0, 1, "1 = Kiza reage com emoji a mensagens do chat (sem responder)"),
    "quiz_premio": (15, 0, 100000, "Caudas por acerto no /quiz"),
    "quiz_max_dia": (5, 0, 100, "Quantos acertos do /quiz pagam por pessoa por dia"),
    "forca_premio": (20, 0, 100000, "Caudas por vitória na /forca"),
    "forca_max_dia": (3, 0, 100, "Quantas vitórias da /forca pagam por pessoa por dia"),
    "missao_premio": (25, 0, 100000, "Caudas por missão diária concluída"),
    "cerebro": (1, 0, 1, "1 = cérebro (IA) ligado: a Kiza conversa de verdade quando chamada"),
    "cerebro_max_dia": (300, 0, 100000, "Respostas do cérebro por dia no servidor (controle de custo)"),
    "cerebro_max_pessoa": (20, 0, 1000, "Respostas do cérebro por dia para a mesma pessoa (controle de custo)"),
    "cerebro_orcamento_dia": (30, 0, 100000, "Gasto máximo do cérebro por dia, em centavos de dólar (30 = US$ 0,30)"),
    "figurinha_preco": (150, 0, 100000, "Caudas por pacotinho de figurinha"),
    "figurinha_gratis": (1, 0, 1, "1 = 1 pacotinho de figurinha grátis por dia"),
    "provocar_h": (4, 0, 48, "Horas mínimas entre provocações de chat parado (0 = desliga)"),
    "chat_parado_min": (120, 15, 1440, "Minutos sem mensagem para o chat contar como parado"),
    "niver_premio": (200, 0, 100000, "Caudas de presente de aniversário"),
    "sabado_mult": (2, 1, 5, "Multiplicador de drops no Sábado da Raposa (1 = desliga o evento)"),
    "bump_lembrete": (1, 0, 1, "1 = avisa quando dá para dar /bump de novo"),
    "bump_premio": (30, 0, 100000, "Caudas para quem der /bump no DISBOARD"),
    "bump_xp_pct": (50, 0, 500, "Bônus de XP (%) de quem deu o último bump, por 2h — 50 = 1,5x"),
    "instagram_ligado": (1, 0, 1, "1 = canal do Instagram ligado (/instagram postar)"),
    "instagram_intervalo_min": (10, 0, 1440, "Minutos mínimos entre dois posts da mesma pessoa no canal do Instagram (0 = sem intervalo)"),
    "instagram_max_dia": (5, 1, 50, "Posts por pessoa por dia no canal do Instagram"),
    "instagram_denuncias": (3, 1, 20, "Denúncias de pessoas diferentes que tiram um post do canal do Instagram até a equipe analisar"),
    "instagram_limpar_canal": (1, 0, 1, "1 = apaga mensagens soltas de quem não é da equipe no canal do Instagram (só vale post feito por /instagram postar)"),
    "vitrine_auto": (1, 0, 1, "1 = a Kiza atualiza sozinha os painéis fixos (infos, Kitsune, lore, comandos, dúvidas, changelog, pings) quando o conteúdo muda"),
    "ping_ligado": (1, 0, 1, "1 = bônus de pings no /daily ligado (Discord e Minecraft)"),
    "ping_daily_caudas": (10, 0, 1000, "Caudas extras no /daily (Discord e Minecraft) por CADA ping ligado; soma"),
    "ping_daily_xp": (10, 0, 1000, "XP extra no /daily (Discord e Minecraft) por CADA ping ligado; soma"),
    "nivel_premio": (25, 0, 10000, "Caudas ao subir de nível (nível × este valor)"),
    "novato_dias": (2, 0, 60, "Dias com o cargo Novato depois de entrar (0 = não usa o cargo)"),
    "ping_verificacao": (1, 0, 1, "1 = marca quem entra no canal de verificação e apaga em seguida"),
    "dm_boas_vindas": (1, 0, 1, "1 = manda no privado o passo a passo para jogar a quem entra no servidor"),
    "saudade_ligada": (1, 0, 1, "1 = a Kiza manda DM para quem sumiu (10, 20 e 30 dias sem falar no Discord nem jogar)"),
    "saudade_dias": (10, 3, 60, "Dias sem aparecer até a 1ª DM de saudade (a 2ª sai no dobro e a despedida no triplo)"),
    "saudade_proprias": (10, 0, 10, "Mensagens PRÓPRIAS (escritas pela Kiza) por ciclo de ausência, antes das frases prontas; a última é a despedida. 0 = desligado (só as frases prontas)"),
    "saudade_intervalo_dias": (2, 1, 14, "Intervalo-base, em dias, entre as mensagens próprias (cresce ao longo do ciclo: 1x, 2x e 3x)"),
    "saudade_retorno_dias": (7, 1, 60, "Dias que a pessoa precisa ficar ativa depois de voltar para o ciclo de ausência acabar (voltar um dia e sumir não zera o contador)"),
    "saudade_pausa_dias": (21, 0, 180, "Mínimo de dias entre o último envio de um ciclo e o início do próximo"),
    "saudade_hora_ini": (9, 0, 23, "Hora (Brasília) a partir da qual a Kiza pode mandar mensagem própria de saudade"),
    "saudade_hora_fim": (22, 1, 24, "Hora (Brasília) a partir da qual a Kiza NÃO manda mais mensagem própria de saudade"),
    "saudade_so_kitsune": (0, 0, 1, "1 = mensagens próprias só para Kitsunes (como era a IA antes); 0 = para todos os membros (o teto de gasto do cérebro continua valendo)"),
    "helper_bumps": (10, 0, 10000, "Bumps para poder pedir Helper"),
    "helper_boas_vindas": (15, 0, 10000, "Boas-vindas dadas para poder pedir Helper"),
    "helper_denuncias": (2, 0, 10000, "Denúncias aprovadas para poder pedir Helper"),
    "helper_publicacoes": (5, 0, 10000, "Publicações para poder pedir Helper"),
    "helper_call_min": (2880, 0, 600000, "Minutos na call de voz para poder pedir Helper (2880 = 48 h)"),
    "helper_nivel": (5, 0, 500, "Nível mínimo de XP para poder pedir Helper"),
    "helper_dias": (30, 0, 3650, "Dias mínimos no servidor para poder pedir Helper"),
    "apoio_ligado": (1, 0, 1, "1 = compra de Kitsune e doações por PIX ligadas"),
    "kitsune_preco": (15, 1, 1000, "Reais por mês de Kitsune (compra por PIX)"),
    "kitsune_dias_mes": (30, 1, 31, "Dias que cada mês de Kitsune comprado dura"),
    "doacao_min": (5, 1, 1000, "Menor doação por PIX, em reais"),
    "doacao_max": (500, 1, 10000, "Maior doação por PIX, em reais"),
    "pix_validade_min": (30, 5, 120, "Minutos que o PIX gerado vale"),
    "kitsune_sala_ligada": (1, 0, 1, "1 = sala de voz própria dos Kitsunes ligada"),
    "kitsune_sala_max": (10, 1, 25, "Máximo de salas de voz Kitsune ao mesmo tempo"),
    "xp_voz": (6, 0, 500, "XP por minuto em call de voz (0 = desliga; cooldown de 60 s, mesmas regras da fidelidade)"),
    "inatividade_dias": (30, 7, 180, "Dias sem atividade para considerar alguém inativo"),
    "inatividade_aviso": (1, 0, 1, "1 = avisa por DM quem está inativo (toda segunda-feira)"),
    "inatividade_rebaixar": (0, 0, 1, "1 = remove o cargo de Membro de quem for avisado (volta a Visitante)"),
    "placares_ligado": (1, 0, 1, "1 = placares de call e de tempo de jogo ligados"),
    "reis_ligado": (1, 0, 1, "THE THREE CROWNS: 1 = monarquia dimensional ligada (tempo por dimensão, reis, cargos e roubo de tempo)"),
    "reis_afk_s": (300, 60, 3600, "THE THREE CROWNS: segundos sem atividade (andar, olhar, bater, construir, falar) para o jogador contar como AFK e parar de somar tempo"),
    "reis_coroas": (1, 0, 1, "THE THREE CROWNS: 1 = a coroa cosmética aparece flutuando sobre a cabeça dos reis"),
    "reis_particulas": (1, 0, 1, "THE THREE CROWNS: 1 = partículas discretas ao redor das coroas"),
    "reis_sync_min": (10, 1, 120, "THE THREE CROWNS: de quantos em quantos minutos o bot reconcilia a coroação e os cargos do Discord"),
    "placares_respeitar_privacidade": (0, 0, 1, "1 = os placares do Discord também escondem quem desligou o perfil público no site (0 = só o site esconde)"),
    "convite_ligado": (1, 0, 1, "1 = programa Convide um amigo ligado"),
    "convite_premio": (150, 0, 100000, "Caudas para quem convidou (por amigo que cumprir o caminho)"),
    "convite_premio_novato": (75, 0, 100000, "Caudas para o amigo que chegou"),
    "convite_nivel": (3, 0, 500, "Nível que o amigo precisa ter para o convite valer"),
    "convite_horas": (24, 0, 720, "Horas mínimas do amigo no servidor para o convite valer"),
    "convite_dias": (14, 1, 365, "Dias que o amigo tem para cumprir o caminho depois de entrar"),
    "convite_teto_mes": (10, 1, 1000, "Máximo de convites premiados por pessoa por mês"),
    "convite_exige_mc": (1, 0, 1, "1 = o amigo também precisa ligar a conta do Minecraft"),
    "prox_ligada": (1, 0, 1, "1 = chat de voz por proximidade do Minecraft ligado"),
    "denuncia_ligada": (1, 0, 1, "1 = denúncias dentro do Minecraft ligadas"),
    "denuncia_limite_hora": (5, 1, 50, "Denúncias do Minecraft por jogador por hora"),
    "denuncia_intervalo_seg": (60, 0, 3600, "Segundos mínimos entre duas denúncias do mesmo jogador"),
    "blocos_retencao_dias": (30, 1, 365, "Dias que o histórico de blocos fica guardado"),
    "incidente_retencao_dias": (365, 30, 3650, "Dias até anonimizar incidentes encerrados (apaga denunciante e descrição)"),
    "prox_entrar": (48, 4, 128, "Blocos de distância para entrar na mesma sala de voz"),
    "prox_sair": (64, 4, 160, "Blocos de distância para sair da sala (maior que o de entrar, para ninguém ficar trocando)"),
    "prox_espera_seg": (6, 1, 120, "Segundos mínimos entre dois movimentos da mesma pessoa de sala"),
    "prox_max_salas": (15, 1, 50, "Máximo de salas de proximidade ao mesmo tempo"),
    "feedback_ligado": (1, 0, 1, "1 = feedback do servidor ligado (botão do painel e /feedback enviar)"),
    "feedback_caudas": (1000, 0, 100000, "Caudas do código entregue pela staff depois do feedback"),
    "feedback_codigo_dias": (90, 1, 3650, "Dias de validade do código do feedback"),
    "feedback_min_caracteres": (20, 5, 500, "Mínimo de caracteres do feedback"),
    "feedback_espera_seg": (60, 0, 3600, "Segundos de espera entre dois feedbacks da mesma pessoa"),
    "feedback_dias_novo": (30, 0, 365, "Dias até a pessoa poder mandar outro feedback"),
    "codigo_erros_max": (5, 1, 100, "Tentativas erradas de código por pessoa antes de bloquear"),
    "codigo_erros_janela_min": (10, 1, 1440, "Minutos da janela das tentativas erradas de código"),
    "nick_sinc_ligado": (1, 0, 1, "1 = apelido do Discord vira [CLÃ] apelido do jogo (só para quem ligou a conta do Minecraft)"),
    "nick_sinc_sem_cla": (1, 0, 1, "1 = quem não tem clã fica só com o apelido/nome do jogo; 0 = não mexe em quem não tem clã"),
    "nick_sinc_intervalo_seg": (30, 5, 3600, "Segundos mínimos entre duas mudanças de apelido da mesma pessoa"),
    "seguranca_raid_auto": (1, 0, 1, "1 = detector automático de raid por velocidade de entrada ligado"),
    "seguranca_raid_n": (6, 2, 100, "Contas que entram dentro da janela para disparar o modo raid suave"),
    "seguranca_raid_janela": (20, 5, 300, "Janela do detector de raid (segundos)"),
    "seguranca_raid_novas_m": (4, 2, 100, "Contas MUITO novas que entram em 60 s para disparar o modo raid suave"),
    "seguranca_raid_muito_nova_h": (24, 1, 168, "Horas de idade abaixo das quais a conta conta como muito nova"),
    "seguranca_raid_duracao_min": (15, 1, 1440, "Minutos que o modo raid suave dura antes de desligar sozinho"),
    "seguranca_raid_conta_dias": (7, 1, 90, "No modo raid suave, contas com menos dias que isto levam timeout curto"),
    "seguranca_raid_timeout_min": (10, 1, 1440, "Minutos do timeout de conta nova durante o modo raid suave"),
    "seguranca_nuke": (1, 0, 1, "1 = alerta anti-nuke (ações destrutivas em sequência) ligado"),
    "seguranca_nuke_apagar": (3, 2, 50, "Canais/cargos apagados pela mesma pessoa em 30 s para alertar"),
    "seguranca_nuke_banir": (5, 2, 100, "Banimentos/expulsões pela mesma pessoa em 60 s para alertar"),
    "seguranca_nuke_webhook": (3, 2, 50, "Webhooks criados pela mesma pessoa em 60 s para alertar"),
    "seguranca_nuke_remover_perms": (0, 0, 1, "1 = no alerta, tira os cargos perigosos da pessoa (só o dono muda; precisa de hierarquia)"),
    "identidade_guarda_ligada": (1, 0, 1, "1 = a Kiza pega quem entra ou troca de apelido imitando alguém da equipe ou um membro antigo"),
    "seguranca_novo_ligado": (1, 0, 1, "1 = contas novas não mandam link/convite/menções logo depois de entrar"),
    "seguranca_novo_minutos": (10, 1, 120, "Minutos depois da entrada em que vale o limite de conta nova"),
    "seguranca_conta_nova_dias": (3, 1, 90, "Conta com menos dias que isto conta como nova no limite"),
    "seguranca_kick1mes": (1, 0, 1, "1 = anti-alt: conta do Discord com menos dias que o limite abaixo é expulsa ao entrar, com aviso no privado (/kick1mes on|off)"),
    "seguranca_kick1mes_dias": (30, 7, 90, "Idade mínima da conta do Discord para entrar (dias), com o anti-alt /kick1mes ligado"),
    "publicacoes_video": (1, 0, 1, "1 = no canal de publicações, o link de vídeo (YouTube, TikTok, Instagram...) é baixado e compartilhado pela Kiza, e só vale se o vídeo falar da VULPUS"),
    "publicacoes_video_mb": (50, 5, 100, "Tamanho máximo (MB) do vídeo que a Kiza baixa e compartilha (limitado também pelo que o servidor aceita)"),
    "enfeites_kiza": (1, 0, 1, "1 = a Kiza usa, raramente e conforme o clima, os emojis e as figurinhas do servidor nas conversas"),
    "aula_aplicar": (1, 0, 1, "1 = a Kiza usa o que o professor ensinou na aula de humanidade (/memoria aula) ao conversar"),
    "publicacoes_video_min": (5, 1, 30, "Duração máxima (minutos) do vídeo que a Kiza baixa e compartilha"),
    "seguranca_golpe": (1, 0, 1, "1 = apaga links de golpe (falso nitro/presente/Steam) e dá timeout curto"),
    "div_dias": (30, 1, 365, "Divulgação: dias de monitoramento de cada campanha (conta a partir do registro da publicação)"),
    "div_max_pendentes": (3, 1, 20, "Divulgação: pedidos em análise ao mesmo tempo, por pessoa"),
    "div_max_por_dia": (3, 1, 20, "Divulgação: envios por pessoa a cada 24 h"),
    "div_horas_conferir": (6, 1, 168, "Divulgação: de quantas em quantas horas a Kiza consulta as visualizações (onde há consulta oficial)"),
    # Parcerias (sistema próprio, sem IA). Normal: registro + mensagem de apresentação. Mega: divulgação recíproca ocasional e página no site.
    "parceria_via_anubis": (1, 0, 1, "Parceria: 1 = o canal de pedir parceria só leva para a ANÚBIS (tíquete lá); 0 = painel antigo com formulário e requisitos"),
    "parceria_normal_membros": (50, 1, 100000, "Parceria Normal: membros mínimos do servidor parceiro"),
    "parceria_normal_dias": (14, 0, 3650, "Parceria Normal: idade mínima do servidor parceiro (dias)"),
    "parceria_mega_membros": (150, 1, 100000, "Mega Parceria: membros mínimos do servidor parceiro"),
    "parceria_mega_dias": (60, 0, 3650, "Mega Parceria: idade mínima do servidor parceiro (dias)"),
    "pagina_nivel_min": (20, 0, 200, "Nível de XP para ter página pessoal sem ser Kitsune (Kitsune e equipe têm sempre)"),
    "pagina_membro_aprovacao": (1, 0, 1, "1 = a página de quem NÃO é Kitsune espera a aprovação da equipe para ir ao ar (Kitsune publica na hora)"),
    "pagina_membro_faixas": (3, 0, 12, "Faixas de música que quem não é Kitsune pode ter na página"),
    "pagina_membro_widgets": (6, 0, 16, "Widgets que quem não é Kitsune pode ter na página"),
    "pagina_membro_video": (0, 0, 1, "1 = quem não é Kitsune pode usar vídeo de fundo na página"),
    "parceria_mega_max": (20, 1, 200, "Mega Parceria: máximo de parcerias mega ativas ao mesmo tempo"),
    "parceria_codigo_horas": (72, 1, 720, "Parceria: validade do código de vínculo (horas)"),
    "parceria_pendente_horas": (6, 1, 168, "Parceria: horas até a Kiza sair sozinha de um servidor que entrou sem código"),
    "parceria_intervalo_min_h": (48, 1, 720, "Divulgação de parceria: horas mínimas entre dois envios na mesma direção"),
    "parceria_intervalo_max_h": (72, 1, 720, "Divulgação de parceria: horas máximas entre dois envios na mesma direção"),
    "parceria_hora_ini": (12, 0, 23, "Divulgação de parceria: hora em que a janela de envio abre"),
    "parceria_hora_fim": (22, 1, 24, "Divulgação de parceria: hora em que a janela de envio fecha"),
    "parceria_teto_dia": (6, 1, 100, "Divulgação de parceria: máximo de envios por dia, somando todas as parcerias"),
    "limpeza_dias": (45, 14, 365, "Limpeza de inativos (SÓ relatório): dias sem atividade para entrar na lista de quem seria removido. Esta versão nunca expulsa ninguém"),
    "jornada_max_protecoes": (2, 0, 10, "Jornada: máximo de Selos de Proteção que alguém pode guardar"),
    "parceria_dm_ativa": (1, 0, 1, "Parceria: 1 = manda uma DM de \"parceria ativa\" a quem pediu, quando a equipe aprova (uma só, com o resumo e o combinado do canal)"),
    "parceria_movimento_ligado": (0, 0, 1, "Parceria: 1 = a Kiza confere (só conta mensagens, não lê) se o canal do parceiro tem movimento. DESLIGADO por padrão"),
    "parceria_movimento_so_relatorio": (1, 0, 1, "Parceria: 1 = a conferência de movimento só informa a equipe (não manda DM e não pausa ninguém)"),
    "parceria_movimento_dias": (14, 3, 60, "Parceria: janela (dias) em que se conta o movimento do canal"),
    "parceria_movimento_min_msgs": (10, 1, 500, "Parceria: mínimo de mensagens de pessoas na janela para o canal contar como vivo"),
    "parceria_movimento_min_pessoas": (3, 1, 50, "Parceria: mínimo de pessoas diferentes falando na janela"),
    "parceria_movimento_prazo_dias": (7, 1, 60, "Parceria: dias de prazo, depois do aviso, antes de pausar por canal sem movimento"),
    "parceria_revisao_dias": (30, 7, 365, "Parceria: de quantos em quantos dias a Kiza revisa convite, servidor e membros"),
    "parceria_queda_pct": (50, 5, 95, "Parceria: queda de membros (%) que pausa a parceria na revisão"),
    "div_max_mb": (25, 1, 500, "Divulgação: tamanho máximo do vídeo enviado (MB; o limite do servidor do Discord também vale)"),
}
# Ajustes que têm painel próprio no /setup (> Ajustes)
AJUSTES_NO_SETUP = [k for k in AJUSTES if k.startswith(("feedback_", "codigo_"))]
AJUSTES_NICK_NO_SETUP = [k for k in AJUSTES if k.startswith("nick_sinc_")]
AJUSTES_SEG_NO_SETUP = [k for k in AJUSTES if k.startswith("seguranca_")]
# Ajustes que só o dono do servidor muda (dão poder sobre os cargos de outras pessoas)
AJUSTES_SO_DONO = {"seguranca_nuke_remover_perms"}
# Quantos meses de Kitsune dá para comprar de uma vez (o preço é o do mês vezes isto).
KITSUNE_MESES = (1, 3, 6, 12)

# --------------------------------------------------------------------------- fidelidade (caminho até Helper)
# tipo: (emoji, rótulo, ajuste com a meta). A ordem aqui é a ordem do quadro do /fidelidade.
FIDELIDADE_TIPOS = {
    "bumps": ("🚀", "Bumps", "helper_bumps"),
    "boas_vindas": ("👋", "Boas-vindas", "helper_boas_vindas"),
    "denuncias": ("🚨", "Denúncias aprovadas", "helper_denuncias"),
    "publicacoes": ("📸", "Publicações", "helper_publicacoes"),
    # guardado em MINUTOS (a meta também); o quadro mostra em horas. O tempo vem do contador único do placar (voz_tempo: todas as salas, menos AFK; veja cogs/placares.py). FIDELIDADE_CALL_ID não é mais usado para contar.
    "call_min": ("🎙️", "Tempo em call", "helper_call_min"),
}
# Call de voz que conta para a fidelidade (o /setup não escolhe canal de voz, então fica aqui). Só conta com pelo menos
# FIDELIDADE_CALL_MIN_PESSOAS pessoas ligadas e sem estar ensurdecidas (sozinho na call não rende).
FIDELIDADE_CALL_ID = _inteiro("FIDELIDADE_CALL_ID", 1559733386543759400)
FIDELIDADE_CALL_MIN_PESSOAS = 2
FIDELIDADE_NIVEL = ("⭐", "Nível de XP", "helper_nivel")  # requisito que vem do XP, não de um contador
FIDELIDADE_DIAS = ("📅", "Dias no servidor", "helper_dias")  # requisito que vem da data de entrada
BOAS_VINDAS_JANELA = 15 * 60  # segundos depois de uma entrada em que uma boa-vinda conta
BOAS_VINDAS_SAIDA_MIN = 60  # quem sai antes disso não rende boas-vindas (anti-farm com contas que entram e saem)
BOAS_VINDAS_CONTA_MIN_DIAS = 7  # conta do Discord mais nova que isso não rende boas-vindas (anti-conta fake)
BOAS_VINDAS_GENERICA_MAX = 3  # "bem-vindos" sem marcar ninguém vale só para os 3 que chegaram por último
PUBLICACAO_INTERVALO = 10 * 60  # no máximo uma publicação contada a cada 10 min por pessoa
PUBLICACAO_MAX_DIA = 2  # e no máximo 2 a cada 24 h
PUBLICACAO_DESCONTA = 24 * 3600  # publicação apagada antes disso deixa de contar
PING_VERIFICACAO_SEG = 3  # tempo até apagar a marcação no canal de verificação
PORTEIRO_NOME = "🚪 Porteiro"

# --------------------------------------------------------------------------- permissões do bot
# (atributo em discord.Permissions, nome amigável)
PERMISSOES_NECESSARIAS = [
    ("view_channel", "Ver Canais"),
    ("send_messages", "Enviar Mensagens"),
    ("send_messages_in_threads", "Enviar em Threads"),
    ("create_public_threads", "Criar Threads Públicas"),
    ("manage_threads", "Gerenciar Threads"),
    ("embed_links", "Incorporar Links"),
    ("attach_files", "Anexar Arquivos"),
    ("add_reactions", "Adicionar Reações"),
    ("read_message_history", "Ler Histórico de Mensagens"),
    ("use_external_emojis", "Usar Emojis Externos"),
    ("manage_roles", "Gerenciar Cargos"),
    ("manage_nicknames", "Gerenciar Apelidos"),
    ("manage_channels", "Gerenciar Canais"),
    ("manage_messages", "Gerenciar Mensagens"),
    ("moderate_members", "Moderar Membros"),
    ("kick_members", "Expulsar Membros"),
    ("ban_members", "Banir Membros"),
    ("view_audit_log", "Ver Registro de Auditoria"),
]

# --------------------------------------------------------------------------- ranks e desbloqueios
# (nível mínimo, emoji, nome). A lenda: cada história vivida na toca vira uma cauda.
RANKS = [
    (0, "🌱", "Filhote"),
    (5, "🦊", "Raposinha"),
    (10, "🍂", "Raposa Andarilha"),
    (15, "🌙", "Raposa Lunar"),
    (20, "✨", "Raposa de Nove Caudas"),
]
# Nível mínimo para usar cada cor do painel (pelo NOME do cargo, sem acento/maiúscula). Fora daqui = livre.
CORES_NIVEL = {
    "oceano": 0, "selva": 0, "morango": 0, "manteiga": 0,
    "pessego": 3, "melancia": 5, "lavanda": 8, "nebulosa": 10, "menta": 12, "moon": 15, "cereja": 18, "sun": 20,
    "rubi": 25, "aurora": 30, "ambar": 35, "galaxia": 40, "nove caudas": 50,
}
# Cores que a Kiza cria sozinha no Discord (se ainda não existir um cargo com o nome) e põe no painel: (nome, cor).
CORES_NOVAS = [
    ("Pêssego", 0xFFB38A), ("Lavanda", 0xB9A2FF), ("Menta", 0x7EE8C1), ("Cereja", 0xFF4F7B), ("Rubi", 0xE0115F),
    ("Aurora", 0x57F2C8), ("Âmbar", 0xFFB000), ("Galáxia", 0x8A5CFF), ("Nove Caudas", 0xFFE08A),
]

# --------------------------------------------------------------------------- XP
XP_BASE_NIVEL = (5, 50, 100)  # xp para subir do nível n: 5n² + 50n + 100
MINES_CASAS = 16
MINES_MARGEM_CASA = 0.03
