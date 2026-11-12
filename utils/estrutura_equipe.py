"""Estrutura dos canais da equipe no Discord: cinco áreas, cada uma com UMA responsabilidade. Regras puras, sem Discord (fáceis de testar).

    📌 CENTRAL DA EQUIPE     todos da equipe      avisos, documentação, conversa
    🌿 OPERAÇÕES — HELPERS   todos da equipe      guia e painel do Helper
    🛡️ OPERAÇÕES — STAFF     Admin, Header Staff, Staff        guia, painel, escalonamentos, investigações, arquivo de casos, log do modo Staff
    👑 LIDERANÇA             Admin e os dois Headers           guia e conversa da liderança
    🔐 ADMINISTRAÇÃO         Admin e Dono         painel, auditoria, decisões, punições, aprovações, canal do dono

Quem vê cada área segue a necessidade operacional: o Header Helper não enxerga as investigações da Staff só por ser líder, e as aprovações
de sentença grave (2º Admin) ficam só na Administração.

Cada canal guarda o id numa chave de configuração. Os canais que já existiam mantêm a chave antiga (o resto do bot continua achando o canal);
`legado` lista chaves de canais antigos que viram este (são renomeados e movidos, o histórico fica).
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Optional

PAPEIS = ("admin", "header_staff", "staff", "header_helper", "helper")
NOME_PAPEL = {"admin": "Admin", "header_staff": "Header Staff", "staff": "Staff", "header_helper": "Header Helper", "helper": "Helper"}

# quem escreve no canal de texto: "todos" (quem vê), "admin" (só Admin; os outros leem), "ninguem" (só o bot: painel, guia, log) ou "dono"
ESCREVE = ("todos", "admin", "ninguem", "dono")


@dataclass(frozen=True)
class Canal:
    chave: str
    nome: str
    tema: str
    tipo: str = "texto"  # "texto" ou "voz"
    escreve: str = "ninguem"
    config: str = ""  # chave do id no banco; vazio = canal_equipe_<chave>
    legado: tuple[str, ...] = ()  # chaves de canais antigos que viram este

    @property
    def chave_config(self) -> str:
        return self.config or f"canal_equipe_{self.chave}"


@dataclass(frozen=True)
class Categoria:
    chave: str
    nome: str
    quem: tuple[str, ...]
    canais: tuple[Canal, ...]
    legado: tuple[str, ...] = ()  # chaves de categorias antigas que viram esta

    @property
    def chave_config(self) -> str:
        return f"equipe_cat_{self.chave}"


CATEGORIAS: tuple[Categoria, ...] = (
    Categoria(
        "central", "📌 CENTRAL DA EQUIPE", PAPEIS,
        (
            Canal("avisos_equipe", "📢・avisos-equipe", "Avisos oficiais para toda a equipe. Só a Administração escreve.", escreve="admin"),
            Canal("documentacao", "📖・central-de-documentacao", "Como a equipe funciona: cargos, regras, comandos e o mapa dos canais.", escreve="admin"),
            Canal("chat_equipe", "💬・chat-equipe", "Conversa da equipe inteira: Helpers, Staff, Headers e Admin.", escreve="todos"),
        ),
    ),
    Categoria(
        "helpers", "🌿 OPERAÇÕES — HELPERS", PAPEIS,
        (
            Canal("guia_helper", "📖・guia-helper", "O que um Helper pode e não pode fazer."),
            Canal("painel_helper", "🛠️・painel-helper", "Painel fixo dos Helpers: buscar jogador, regras e escalar caso."),
            Canal("call_helper", "📞 Call Helper", "", tipo="voz", config="canal_adm_helper_call"),
        ),
        legado=("categoria_equipe_helper",),
    ),
    Categoria(
        "staff", "🛡️ OPERAÇÕES — STAFF", ("admin", "header_staff", "staff"),
        (
            Canal("guia_staff", "📖・guia-staff", "Passo a passo para cada tipo de caso, e o manual da Staff."),
            Canal("painel_staff", "🛠️・painel-staff", "Painel fixo da Staff: exílio, suspensão, busca de jogador, incidentes e corte."),
            Canal("escalonamentos", "📥・escalonamentos", "Casos que os Helpers escalaram, esperando a Staff.", escreve="todos", config="canal_equipe_fila_denuncias"),
            Canal(
                "investigacoes", "🔎・investigacoes",
                "Triagem e investigação: alertas dos detectores, denúncias do jogo e casos abertos. Use os botões e /incidente.",
                escreve="admin", config="canal_adm_staff_incidentes",
            ),
            Canal("arquivo_de_casos", "📁・arquivo-de-casos", "Resumo de cada caso concluído, com responsável, conclusão e justificativa."),
            Canal("log_modo_staff", "📜・log-modo-staff", "Uma mensagem por sessão do modo Staff: quem, quando, quanto tempo e quem foi visitado.", config="canal_adm_modo"),
            Canal("call_staff", "📞 Call Staff", "", tipo="voz", config="canal_adm_staff_call"),
        ),
        legado=("adm_categoria_staff",),
    ),
    Categoria(
        "lideranca", "👑 LIDERANÇA", ("admin", "header_staff", "header_helper"),
        (
            Canal("guia_lideranca", "📖・guia-lideranca", "Como liderar a sua categoria: ferramentas e rotina.", escreve="admin", config="canal_adm_headers_manual"),
            Canal("chat_lideranca", "💬・chat-lideranca", "Conversa dos Headers com o Admin.", escreve="todos", config="canal_adm_headers_chat"),
            Canal("call_headers", "📞 Call Headers", "", tipo="voz", config="canal_adm_headers_call"),
        ),
        legado=("adm_categoria_headers",),
    ),
    Categoria(
        "admin", "🔐 ADMINISTRAÇÃO", ("admin",),
        (
            Canal("painel_admin", "🛠️・painel-admin", "Painel fixo da administração: punir, liberar, buscar jogador, auditoria."),
            Canal("auditoria", "📋・auditoria", "Registro automático das ações administrativas (quem fez o quê, em quem, quando)."),
            Canal("registro_decisoes", "⚖️・registro-de-decisoes", "Decisões e atendimento: tíquetes fechados, denúncias, cortes e ranks. Não é punição."),
            Canal("logs_punicoes", "📜・logs-punicoes", "Só ações punitivas: exílios, suspensões, banimentos, liberações e alterações."),
            Canal("aprovacoes", "⚖️・aprovacoes", "Sentenças graves esperando a aprovação de um 2º administrador."),
            Canal("dono", "🔒・canal-do-dono", "Canal só do dono do servidor, sem restrições do bot.", escreve="dono"),
        ),
        legado=("categoria_equipe_admin",),
    ),
)

ARQUIVO = Categoria("arquivo", "📦 ARQUIVO DA EQUIPE", ("admin",), ())
# Canais antigos que saem da estrutura: vão para o arquivo (o histórico fica; quem quiser apaga depois). Chave de config -> motivo.
CANAIS_PARA_ARQUIVAR: dict[str, str] = {
    "canal_adm_staff_manual": "manual da Staff (agora no guia-staff)",
    "canal_adm_staff_chat": "chat da Staff (agora chat-equipe)",
    "canal_adm_staff_midias": "mídias da Staff (a prova fica no caso)",
    "canal_adm_helper_manual": "manual dos Helpers (agora na central de documentação)",
    "canal_adm_helper_chat": "chat dos Helpers (agora chat-equipe)",
    "canal_adm_helper_midias": "mídias dos Helpers (a prova fica no caso)",
}
# Categorias antigas: se ficarem vazias depois da migração, são apagadas.
CATEGORIAS_ANTIGAS = ("adm_categoria_helper", "categoria_equipe_staff")


def todos_os_canais() -> Iterable[tuple[Categoria, Canal]]:
    for cat in CATEGORIAS:
        for canal in cat.canais:
            yield cat, canal


def canal_por_chave(chave: str) -> Optional[Canal]:
    return next((c for _, c in todos_os_canais() if c.chave == chave), None)


def quem_ve(cat: Categoria, canal: Canal) -> tuple[str, ...]:
    """Papéis que enxergam o canal. O canal do dono não é de papel nenhum (só o dono do servidor)."""
    return () if canal.escreve == "dono" else cat.quem


def regras_da_categoria(cat: Categoria, papeis: dict[str, list[int]]) -> dict[int, dict[str, bool]]:
    """Permissões da categoria: id do cargo -> flags. A chave 0 é o @everyone (não vê nada)."""
    regras: dict[int, dict[str, bool]] = {0: {"view_channel": False}}
    for papel in cat.quem:
        for rid in papeis.get(papel, []):
            regras[rid] = {"view_channel": True}
    return regras


def regras_do_canal(cat: Categoria, canal: Canal, papeis: dict[str, list[int]]) -> dict[int, dict[str, bool]]:
    """Permissões de um canal: id do cargo -> flags (a chave 0 é o @everyone).

    Voz: entrar e falar. Texto: quem vê lê o histórico; escrever depende de `canal.escreve`. Canal do dono: nenhum cargo (o engine põe o dono)."""
    regras: dict[int, dict[str, bool]] = {0: {"view_channel": False, "send_messages": False, "connect": False}}
    admins = set(papeis.get("admin", []))
    for papel in quem_ve(cat, canal):
        for rid in papeis.get(papel, []):
            if canal.tipo == "voz":
                regras[rid] = {"view_channel": True, "connect": True, "speak": True, "stream": True, "use_voice_activation": True}
                continue
            pode = canal.escreve == "todos" or (canal.escreve == "admin" and rid in admins)
            regras[rid] = {
                "view_channel": True,
                "read_message_history": True,
                "send_messages": pode,
                "embed_links": pode,
                "attach_files": pode,
                "add_reactions": True,
            }
    return regras


def mapa_para_todos() -> str:
    """Texto do mapa de canais para a central de documentação: só as áreas que TODA a equipe vê (as demais são citadas, sem detalhar)."""
    linhas = []
    for cat in CATEGORIAS:
        if set(cat.quem) != set(PAPEIS):
            continue
        linhas.append(f"**{cat.nome}**")
        for canal in cat.canais:
            linhas.append(f"• **{canal.nome}**" + (f": {canal.tema}" if canal.tema else ""))
        linhas.append("")
    linhas.append("As áreas de **Staff**, **Liderança** e **Administração** só aparecem para quem tem acesso a elas: o acesso segue a necessidade de cada função.")
    return "\n".join(linhas)


def previa(papeis_nomes: dict[str, list[str]]) -> str:
    """Texto da prévia do setup: as cinco áreas, quem vê cada uma e os cargos usados."""
    blocos = []
    for cat in CATEGORIAS:
        quem = ", ".join(NOME_PAPEL[q] for q in cat.quem) if set(cat.quem) != set(PAPEIS) else "toda a equipe"
        canais = "\n".join(f"  • {c.nome} ({'voz' if c.tipo == 'voz' else 'só o dono' if c.escreve == 'dono' else 'conversa' if c.escreve == 'todos' else 'só leitura'})" for c in cat.canais)
        blocos.append(f"**{cat.nome}**\n_Quem vê: {quem}_\n{canais}")
    cargos = "\n".join(f"• **{NOME_PAPEL[k]}**: {', '.join(v) if v else '_nenhum_'}" for k, v in papeis_nomes.items())
    avisos = [f"⚠️ Nenhum cargo definido para **{NOME_PAPEL[k]}**." for k in PAPEIS if not papeis_nomes.get(k)]
    texto = "\n\n".join(blocos) + "\n\n**Cargos usados**\n" + cargos
    if avisos:
        texto += "\n\n" + "\n".join(avisos) + "\n_Defina em `/setup` (cargos) ou passe `header_staff` e `header_helper` neste comando._"
    return texto
