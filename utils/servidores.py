"""Lista de servidores permitidos: a regra única de "onde a Kiza age".

Tipos: 'casa' (a VULPUS: o bot inteiro), 'parceiro' (só o que é de parceria) e 'pendente' (acabou de entrar, sem código: não faz nada e sai
sozinho depois de algumas horas). Qualquer servidor que não esteja na lista conta como 'pendente'.

O estado fica em memória (carregado do banco no início e atualizado a cada mudança), então `servidor_permitido` é síncrono e barato:
dá para chamar em todo loop e todo listener. ENQUANTO O ESTADO NÃO FOI CARREGADO (a migração ainda não adotou os servidores atuais),
tudo é permitido: assim a primeira execução depois da atualização não derruba a produção.
"""
from __future__ import annotations

from typing import Any, Iterable, Optional

CASA, PARCEIRO, PENDENTE = "casa", "parceiro", "pendente"

# Eventos que valem em QUALQUER servidor (entrada e saída do bot). Todo o resto, em servidor que não é da casa, é descartado.
EVENTOS_LIVRES = frozenset({
    "ready", "connect", "disconnect", "resumed", "shard_ready", "shard_connect", "shard_disconnect", "shard_resumed",
    "guild_join", "guild_remove", "guild_available", "guild_unavailable", "socket_raw_receive", "socket_raw_send",
    "error", "app_command_completion",
})

# Comandos aceitos fora da casa (nome qualificado do slash command).
COMANDOS_PENDENTE = frozenset({"parceria vincular", "parceria sair"})
COMANDOS_PARCEIRO = COMANDOS_PENDENTE | {"parceria canal", "parceria editar", "parceria status", "parceria pausar-kiza", "memoria ver", "memoria esquecer"}

_tipos: dict[int, str] = {}
_carregado = False


def carregar(tipos: dict[int, str]) -> None:
    """Troca o estado inteiro (usado ao ligar o bot). Depois disso a lista passa a valer."""
    global _tipos, _carregado
    _tipos = {int(k): v for k, v in tipos.items()}
    _carregado = True


def definir(guild_id: int, tipo: Optional[str]) -> None:
    """Atualiza um servidor no estado em memória (None remove)."""
    if tipo is None:
        _tipos.pop(int(guild_id), None)
    else:
        _tipos[int(guild_id)] = tipo


def descarregar() -> None:
    """Volta ao estado "sem lista" (tudo permitido). Usado nos testes."""
    global _tipos, _carregado
    _tipos, _carregado = {}, False


def carregado() -> bool:
    return _carregado


def tipo_do_servidor(guild_id: Optional[int]) -> Optional[str]:
    """'casa', 'parceiro' ou 'pendente'. None só se a lista ainda não foi carregada."""
    if guild_id is None:
        return None
    if not _carregado:
        return None
    return _tipos.get(int(guild_id), PENDENTE)


def servidor_permitido(guild_id: Optional[int]) -> bool:
    """True se a Kiza pode agir como bot completo neste servidor (casa). DM (sem servidor) não é decidido aqui: True."""
    if guild_id is None:
        return True
    if not _carregado:
        return True
    return _tipos.get(int(guild_id)) == CASA


def servidores_da_casa() -> list[int]:
    return [g for g, t in _tipos.items() if t == CASA]


def comando_permitido(guild_id: Optional[int], nome_comando: str) -> bool:
    """Slash command liberado neste servidor? Na casa tudo; fora dela só os comandos de parceria cabíveis."""
    if guild_id is None or servidor_permitido(guild_id):
        return True
    tipo = tipo_do_servidor(guild_id)
    liberados = COMANDOS_PARCEIRO if tipo == PARCEIRO else COMANDOS_PENDENTE
    return nome_comando in liberados


def guild_id_do_evento(args: Iterable[Any]) -> Optional[int]:
    """Descobre de qual servidor é um evento do discord.py olhando os argumentos (mensagem, membro, canal, payload cru, reação...)."""
    for a in args:
        if a is None:
            continue
        gid = getattr(a, "guild_id", None)
        if isinstance(gid, int):
            return gid
        guild = getattr(a, "guild", None)
        if guild is not None and isinstance(getattr(guild, "id", None), int):
            return guild.id
        msg = getattr(a, "message", None)  # reação
        if msg is not None:
            g2 = getattr(msg, "guild", None)
            if g2 is not None and isinstance(getattr(g2, "id", None), int):
                return g2.id
        if type(a).__name__ == "Guild" and isinstance(getattr(a, "id", None), int):
            return a.id
    return None


def eh_parceiro(guild_id: Optional[int]) -> bool:
    """O servidor é um parceiro conhecido (não a casa e não um desconhecido)? Só estes recebem os módulos opt-in do Painel da Kiza."""
    return guild_id is not None and _tipos.get(int(guild_id)) == PARCEIRO


# Eventos de servidor PARCEIRO que vão, por um caminho separado, SÓ para os módulos opt-in do Painel da Kiza (cada módulo confere se o admin ligou).
# Nenhum outro cog (XP, automod, IA, logs...) recebe esses eventos.
ROTAS_DE_MODULOS = {"message": ("Antivacuo", "ConversaServidor", "BumpServidor"), "message_edit": ("BumpServidor",), "member_join": ("BoasVindasServidor",), "member_remove": ("BoasVindasServidor",)}


def evento_permitido(nome: str, args: Iterable[Any]) -> bool:
    """O evento (sem o prefixo on_) pode chegar aos listeners dos cogs?"""
    if nome in EVENTOS_LIVRES or not _carregado:
        return True
    return servidor_permitido(guild_id_do_evento(args))


# ------------------------------------------------------------------ ligação com o banco e com o bot
async def carregar_do_banco(banco: Any, explicitos: Iterable[int] = ()) -> bool:
    """Chamado ao ligar. Os de SERVIDORES_CASA viram 'casa' sempre. A lista só PASSA A VALER depois do seed único (adoção dos servidores
    atuais): antes disso tudo continua permitido. Devolve True se a lista já está valendo."""
    for g in explicitos:
        await banco.servidor_definir(int(g), CASA, origem="config")
    if await banco.estado_get("seed_casa") is None:
        return False
    carregar(await banco.servidores_tipos())
    return True


async def adotar_atuais(bot: Any, explicitos: Iterable[int] = ()) -> list[int]:
    """Quando os servidores do bot já são conhecidos (on_ready): faz o seed único e registra como 'pendente' qualquer servidor desconhecido
    (entrou com o bot desligado). Devolve os ids que ficaram pendentes agora."""
    banco = bot.banco
    todas = list(getattr(bot, "todas_guilds", bot.guilds))
    candidatas = [g for g in todas if _tem_canal_conhecido(g)] or todas  # só a casa de verdade; sem pista, adota todas (não quebra a produção)
    await banco.semear_casa([(g.id, g.name) for g in candidatas], explicitos)
    novos: list[int] = []
    for g in todas:
        if await banco.servidor_inserir_se_novo(g.id, PENDENTE, g.name, "ready"):
            novos.append(g.id)
    carregar(await banco.servidores_tipos())
    return novos


def _tem_canal_conhecido(guild: Any) -> bool:
    """True se o servidor contém algum canal de id fixo do config (CANAL_*_ID, CANAIS_PADRAO_ID): é a casa da VULPUS."""
    import config

    ids = {v for k, v in vars(config).items() if k.startswith("CANAL_") and k.endswith("_ID") and isinstance(v, int) and v > 0}
    ids |= {v for v in getattr(config, "CANAIS_PADRAO_ID", {}).values() if isinstance(v, int)}
    try:
        return any(guild.get_channel(i) is not None for i in ids)
    except Exception:
        return False
