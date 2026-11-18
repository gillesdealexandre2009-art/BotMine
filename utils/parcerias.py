"""Regras determinísticas das parcerias (sem IA, sem rede): códigos de vínculo, requisitos e pontuação, agendamento da divulgação.

Tudo aqui é função pura (o sorteio recebe um `random.Random`), para o cogs/parcerias.py só orquestrar e para dar para testar sem Discord.
"""
from __future__ import annotations

import hashlib
import re
import secrets
from dataclasses import dataclass, field
from datetime import date, datetime, time as hora, timedelta
from typing import Optional
from zoneinfo import ZoneInfo

FUSO = ZoneInfo("America/Sao_Paulo")  # o mesmo fuso do resto do projeto (utils/helpers.TZ)

DIRECOES = ("vulpus_no_parceiro", "parceiro_na_vulpus")
OUTRA = {"vulpus_no_parceiro": "parceiro_na_vulpus", "parceiro_na_vulpus": "vulpus_no_parceiro"}
ROTULO_DIRECAO = {"vulpus_no_parceiro": "VULPUS no parceiro", "parceiro_na_vulpus": "parceiro na VULPUS"}

# ------------------------------------------------------------------ códigos de vínculo (uso único, guardados só como hash)
ALFABETO = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"  # sem I, L, O, 0, 1: ninguém erra ao copiar
PREFIXO = "VULP"


def gerar_codigo() -> str:
    """'VULP-XXXX-XXXX': 8 caracteres de um alfabeto de 31 (uns 40 bits), criptograficamente aleatórios."""
    corpo = "".join(secrets.choice(ALFABETO) for _ in range(8))
    return f"{PREFIXO}-{corpo[:4]}-{corpo[4:]}"


def normalizar_codigo(texto: str) -> str:
    limpo = re.sub(r"[^A-Z0-9]", "", (texto or "").upper())
    if limpo.startswith(PREFIXO) and len(limpo) == len(PREFIXO) + 8:
        limpo = limpo[len(PREFIXO):]
    return limpo


def hash_codigo(texto: str) -> str:
    """O que vai para o banco. Código malformado vira um hash que nunca bate com nada."""
    n = normalizar_codigo(texto)
    return hashlib.sha256(f"kiza-parceria:{n}".encode()).hexdigest()


def codigo_bem_formado(texto: str) -> bool:
    n = normalizar_codigo(texto)
    return len(n) == 8 and all(c in ALFABETO for c in n)


_CONVITE = re.compile(r"(?:https?://)?(?:www\.)?(?:discord\.gg|discord(?:app)?\.com/invite)/([A-Za-z0-9-]{2,32})", re.I)


def extrair_codigo_convite(texto: str) -> Optional[str]:
    """O código de um link de convite do Discord (ou o próprio código, se vier só ele). None se não parece convite."""
    t = (texto or "").strip()
    m = _CONVITE.search(t)
    if m:
        return m.group(1)
    if re.fullmatch(r"[A-Za-z0-9-]{2,32}", t):
        return t
    return None


def url_convite(codigo: str) -> str:
    return f"https://discord.gg/{codigo}"


# ------------------------------------------------------------------ requisitos e pontuação
@dataclass
class Requisitos:
    membros: int
    dias: int
    equipe_ativa: bool = False

    @staticmethod
    def de_ajustes(modalidade: str, a: dict[str, int]) -> "Requisitos":
        if modalidade == "mega":
            return Requisitos(a["parceria_mega_membros"], a["parceria_mega_dias"], True)
        return Requisitos(a["parceria_normal_membros"], a["parceria_normal_dias"], False)


@dataclass
class DadosServidor:
    """Fatos REAIS lidos do Discord (e as declarações do check-in)."""
    membros: int = 0
    idade_dias: int = 0
    verificacao: int = 0  # discord.VerificationLevel.value: 0 nenhum ... 4 muito alto
    convite_valido: bool = False
    convite_permanente: bool = False
    permissoes_faltando: list[str] = field(default_factory=list)
    idioma_ptbr: bool = False
    sem_vetos: bool = False
    equipe_ativa: bool = False


@dataclass
class ItemChecklist:
    chave: str
    rotulo: str
    ok: bool
    peso: int
    detalhe: str = ""


@dataclass
class Avaliacao:
    itens: list[ItemChecklist]
    pontuacao: int  # 0..100
    vetos: list[str]

    def como_dict(self) -> dict:
        return {
            "pontuacao": self.pontuacao,
            "vetos": self.vetos,
            "itens": [{"chave": i.chave, "rotulo": i.rotulo, "ok": i.ok, "peso": i.peso, "detalhe": i.detalhe} for i in self.itens],
        }


def avaliar_requisitos(req: Requisitos, d: DadosServidor) -> Avaliacao:
    """Checklist com pontuação (nunca corte seco: quem decide é a equipe). Vetos são só sinalizados."""
    itens = [
        ItemChecklist("membros", "Membros", d.membros >= req.membros, 30, f"{d.membros} (mínimo {req.membros})"),
        ItemChecklist("idade", "Idade do servidor", d.idade_dias >= req.dias, 25, f"{d.idade_dias} dias (mínimo {req.dias})"),
        ItemChecklist(
            "convite", "Convite válido e permanente", d.convite_valido and d.convite_permanente, 15,
            "ok" if d.convite_valido and d.convite_permanente else ("expira" if d.convite_valido else "inválido"),
        ),
        ItemChecklist(
            "permissoes", "Permissões da Kiza no canal", not d.permissoes_faltando, 15,
            "ok" if not d.permissoes_faltando else "falta: " + ", ".join(d.permissoes_faltando),
        ),
        ItemChecklist("verificacao", "Verificação do servidor (média ou mais)", d.verificacao >= 2, 5, f"nível {d.verificacao}"),
        ItemChecklist("idioma", "Servidor em português (Brasil), declarado", d.idioma_ptbr, 5),
        ItemChecklist("vetos", "Sem conteúdo adulto, golpe, ódio ou raid, declarado", d.sem_vetos, 5),
    ]
    if req.equipe_ativa:
        itens.append(ItemChecklist("equipe", "Equipe ativa, declarada", d.equipe_ativa, 10))
    total = sum(i.peso for i in itens)
    feito = sum(i.peso for i in itens if i.ok)
    vetos = []
    if not d.idioma_ptbr:
        vetos.append("idioma: não declarado como português (Brasil)")
    if not d.sem_vetos:
        vetos.append("conteúdo: não declarou ausência de conteúdo adulto, golpe, ódio ou raid")
    return Avaliacao(itens, round(100 * feito / total) if total else 0, vetos)


def formatar_checklist(av: Avaliacao) -> str:
    return "\n".join(f"{'✅' if i.ok else '⚠️'} {i.rotulo}" + (f" ({i.detalhe})" if i.detalhe else "") for i in av.itens)


# ------------------------------------------------------------------ agendamento da divulgação
def _janela_valida(ini: int, fim: int) -> tuple[int, int]:
    ini = max(0, min(23, int(ini)))
    fim = max(1, min(24, int(fim)))
    return (ini, fim) if fim > ini else (12, 22)


def ajustar_janela(ts: int, ini: int, fim: int, rng, tz: ZoneInfo = FUSO) -> int:
    """Se `ts` cai fora da janela de horário [ini, fim) (hora local), leva para o próximo início da janela mais um pouco de folga sorteada."""
    ini, fim = _janela_valida(ini, fim)
    dt = datetime.fromtimestamp(ts, tz)
    h = dt.hour + dt.minute / 60
    if ini <= h < fim:
        return int(ts)
    dia: date = dt.date() if h < ini else dt.date() + timedelta(days=1)
    inicio = datetime.combine(dia, hora(ini), tz)
    folga = rng.uniform(0, min(3 * 3600, (fim - ini) * 3600 - 60))
    return int(inicio.timestamp() + folga)


def sortear_proximo(agora: int, min_h: int, max_h: int, ini: int, fim: int, rng, tz: ZoneInfo = FUSO) -> int:
    """Próximo envio: de `min_h` a `max_h` horas à frente (sorteado), sempre dentro da janela de horário."""
    lo, hi = sorted((max(1, min_h), max(1, max_h)))
    return ajustar_janela(int(agora + rng.uniform(lo, hi) * 3600), ini, fim, rng, tz)


def reagendar_atrasado(agora: int, ini: int, fim: int, rng, tz: ZoneInfo = FUSO) -> int:
    """Um envio que ficou para trás (bot desligado, por exemplo) NÃO sai em rajada: recomeça a contar de agora, com atraso sorteado
    de 10 min a 3 h (espalha os atrasados) e dentro da janela."""
    return ajustar_janela(int(agora + rng.uniform(600, 3 * 3600)), ini, fim, rng, tz)


def esta_na_janela(ts: int, ini: int, fim: int, tz: ZoneInfo = FUSO) -> bool:
    ini, fim = _janela_valida(ini, fim)
    dt = datetime.fromtimestamp(ts, tz)
    return ini <= dt.hour + dt.minute / 60 < fim


def inicio_do_dia(ts: int, tz: ZoneInfo = FUSO) -> int:
    dt = datetime.fromtimestamp(ts, tz)
    return int(datetime.combine(dt.date(), hora(0), tz).timestamp())


def mes_de(ts: int, tz: ZoneInfo = FUSO) -> str:
    return datetime.fromtimestamp(ts, tz).strftime("%Y-%m")


def mes_anterior(ts: int, tz: ZoneInfo = FUSO) -> str:
    dt = datetime.fromtimestamp(ts, tz)
    primeiro = dt.replace(day=1)
    return (primeiro - timedelta(days=1)).strftime("%Y-%m")


def inicio_do_mes_seguinte(mes: str, tz: ZoneInfo = FUSO) -> int:
    ano, m = (int(x) for x in mes.split("-"))
    ano, m = (ano + 1, 1) if m == 12 else (ano, m + 1)
    return int(datetime(ano, m, 1, tzinfo=tz).timestamp())


NOMES_MES = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro", "novembro", "dezembro"]


def nome_do_mes(mes: str) -> str:
    ano, m = (int(x) for x in mes.split("-"))
    return f"{NOMES_MES[m - 1]} de {ano}"


def data_curta(ts: int, tz: ZoneInfo = FUSO) -> str:
    return datetime.fromtimestamp(ts, tz).strftime("%d/%m/%Y")


def data_iso(ts: int, tz: ZoneInfo = FUSO) -> str:
    return datetime.fromtimestamp(ts, tz).strftime("%Y-%m-%d")


# ------------------------------------------------------------------ envio: classificação de erro e texto seguro
def classificar_erro(exc: BaseException) -> str:
    """'canal' (403/404: o canal sumiu ou falta permissão: pausa o destino), 'temporario' (5xx/rede: tenta de novo com espera) ou
    'rejeitado' (outro 4xx: pausa o destino também, é erro de configuração)."""
    status = getattr(exc, "status", None)
    nome = type(exc).__name__
    if nome in ("Forbidden", "NotFound") or status in (403, 404):
        return "canal"
    if isinstance(status, int) and status >= 500:
        return "temporario"
    if isinstance(status, int) and 400 <= status < 500 and status != 429:
        return "rejeitado"
    return "temporario"


def limpar_texto_publico(texto: str, limite: int) -> str:
    """Texto escrito pelo parceiro que a Kiza vai repetir: sem quebras demais, sem menções em massa, com tamanho limitado."""
    t = re.sub(r"[\r\n\t]+", " ", texto or "")
    t = re.sub(r"\s{2,}", " ", t).strip()
    t = t.replace("@everyone", "@​everyone").replace("@here", "@​here")
    t = re.sub(r"<@[&!]?\d+>", "", t)  # menção a pessoa/cargo
    return t[:limite].strip()


def backoff_segundos(tentativa: int) -> float:
    """Espera entre tentativas de reenvio: 2 s, 5 s, 10 s (controlado, nunca em laço apertado)."""
    return (2.0, 5.0, 10.0)[min(tentativa, 2)]
