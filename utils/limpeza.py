"""Limpeza de inativos, SÓ EM MODO RELATÓRIO: regras puras que dizem quem SERIA removido e por quê. Nada aqui (nem em lugar nenhum desta versão) expulsa ninguém."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

# o que cada motivo significa (a ordem é a de checagem: o primeiro que bater decide)
MOTIVOS = {
    "bot": "é um bot",
    "isento": "a equipe marcou como isento",
    "novo": "entrou há menos tempo que o prazo",
    "cargo_especial": "tem cargo de equipe, Kitsune, Booster, clã ou parceiro",
    "vinculado_mc": "tem a conta do Minecraft vinculada",
    "sem_registro": "nunca foi registrada atividade (não dá para provar que sumiu)",
    "ativo": "esteve ativo dentro do prazo",
    "sem_aviso": "ficaria inativo, mas ninguém avisou (não removemos quem nunca soube)",
    "inativo": "SERIA REMOVIDO: sem atividade no prazo e já avisado",
}


@dataclass(frozen=True)
class Candidato:
    """Os fatos de UM membro. Montados pelo cog a partir do que o bot já guarda (nada de ler mensagens)."""

    user_id: int
    bot: bool = False
    entrou_em: int = 0  # timestamp de entrada no servidor
    ativo_em: int = 0  # última atividade registrada (mensagem, voz ou jogo); 0 = nunca registrada
    cargo_especial: bool = False
    vinculado_mc: bool = False
    isento: bool = False
    avisado: bool = False  # recebeu a regra dos dias (DM da saudade) ou o aviso final


def classificar(c: Candidato, agora: int, dias: int) -> tuple[str, str]:
    """(motivo, explicação). Só "inativo" entra na lista de quem seria removido."""
    prazo = dias * 86400
    if c.bot:
        return "bot", MOTIVOS["bot"]
    if c.isento:
        return "isento", MOTIVOS["isento"]
    if c.entrou_em and agora - c.entrou_em < prazo:
        return "novo", MOTIVOS["novo"]
    if c.cargo_especial:
        return "cargo_especial", MOTIVOS["cargo_especial"]
    if c.vinculado_mc:
        return "vinculado_mc", MOTIVOS["vinculado_mc"]
    if c.ativo_em <= 0:
        return "sem_registro", MOTIVOS["sem_registro"]
    if agora - c.ativo_em < prazo:
        return "ativo", MOTIVOS["ativo"]
    if not c.avisado:
        return "sem_aviso", MOTIVOS["sem_aviso"]
    return "inativo", MOTIVOS["inativo"]


def resumir(candidatos: list[Candidato], agora: int, dias: int, amostra: int = 8) -> dict[str, object]:
    """{total, por_motivo, seriam_removidos, amostra: [ids]}. A lista nunca vira ação: é só para a equipe olhar."""
    por: dict[str, int] = {}
    seriam: list[int] = []
    for c in candidatos:
        motivo, _ = classificar(c, agora, dias)
        por[motivo] = por.get(motivo, 0) + 1
        if motivo == "inativo":
            seriam.append(c.user_id)
    return {"total": len(candidatos), "por_motivo": por, "seriam_removidos": len(seriam), "amostra": seriam[:amostra]}


def texto_relatorio(r: dict[str, object], dias: int, ativos_30d: Optional[int] = None) -> str:
    por: dict[str, int] = r["por_motivo"]  # type: ignore[assignment]
    linhas = [f"**Relatório de inativos ({dias} dias)** — MODO RELATÓRIO: ninguém foi avisado, tirado ou mexido."]
    linhas.append(f"Membros olhados: **{r['total']}** · seriam removidos: **{r['seriam_removidos']}**")
    for motivo, n in sorted(por.items(), key=lambda kv: -kv[1]):
        linhas.append(f"• {MOTIVOS.get(motivo, motivo)}: {n}")
    if ativos_30d is not None:
        linhas.append(f"Ativos nos últimos 30 dias: {ativos_30d}")
    return "\n".join(linhas)
