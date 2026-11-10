"""Regras puras do canal #negociações (fórum de anúncios de venda, compra e troca). Sem Discord nem banco.

O canal é só uma vitrine: a Kiza NÃO guarda dinheiro nem itens de ninguém. O trato é feito no jogo (Leilão, Loja ou troca direta).
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from decimal import Decimal
from typing import Optional

DIA = 86400
MAX_ABERTOS = 3  # anúncios abertos ao mesmo tempo por pessoa (a staff não tem limite)
COOLDOWN_S = 300  # intervalo mínimo entre dois anúncios da mesma pessoa
DIAS_PARADO = 14  # anúncio sem nenhuma mensagem há tanto tempo é arquivado
MIN_TITULO = 5
MIN_CORPO = 15
MAX_VALOR = 1_000_000_000

TAG_FECHADO = ("Fechado", "🔒")
TIPOS: dict[str, tuple[str, str]] = {  # chave -> (nome da tag, emoji)
    "venda": ("Venda", "💰"),
    "compra": ("Compra", "🛒"),
    "troca": ("Troca", "🔄"),
}

# ---------------------------------------------------------------- valores em Caudas
_MAGNITUDES = {
    "k": 1_000, "mil": 1_000,
    "m": 1_000_000, "mi": 1_000_000, "milhao": 1_000_000, "milhoes": 1_000_000, "milhão": 1_000_000, "milhões": 1_000_000,
}
_NUMERO = r"[0-9]{1,3}(?:[.,][0-9]{3})+(?:[.,][0-9]{1,2})?|[0-9]+(?:[.,][0-9]+)?"  # só dígitos 0-9 (nada de outros alfabetos)
_MILHAR = re.compile(r"[0-9]{1,3}(?:[.,][0-9]{3})+")
_MILHAR_COM_DECIMAL = re.compile(r"[0-9]{1,3}(?:[.,][0-9]{3})+[.,][0-9]{1,2}")
_VALOR_RE = re.compile(
    rf"(?<![\w.,\-])(?P<num>{_NUMERO})\s*(?P<mag>milh[ãa]o|milh[õo]es|mil|mi|k|m)?\s*(?P<moeda>caudas?)?(?![\w])",
    re.IGNORECASE,
)
_PALAVRAS_PRECO = re.compile(r"(?:pre[çc]o|valor|por|a)\s*[:\-]?\s*$", re.IGNORECASE)
_TROCA_RE = re.compile(r"\b(troc[ao]r?|trocas|em troca|aceito|aceita|swap|a combinar|negoci[aá]vel|ofertas?|proposta|propostas)\b", re.IGNORECASE)


def parse_valor(texto: str) -> Optional[int]:
    """'500' -> 500; '1.5k' -> 1500; '1,5 mil' -> 1500; '2 mil' -> 2000; '1.000' -> 1000; '3mi' -> 3000000. Inválido -> None."""
    t = (texto or "").strip().lower()
    m = re.fullmatch(rf"(?P<num>{_NUMERO})\s*(?P<mag>milh[ãa]o|milh[õo]es|mil|mi|k|m)?\s*(?P<moeda>caudas?)?", t)
    if m is None:
        return None
    if (m.group("mag") or "").lower() == "m" and not m.group("moeda"):
        return None  # 'm' solto pode ser metro: só vale como milhões ao lado de 'caudas'
    return _valor(m.group("num"), m.group("mag"))


def _valor(num: str, mag: Optional[str]) -> Optional[int]:
    """Número inteiro de Caudas, ou None. Fração NUNCA é arredondada ('1,5' sem k/mil não vira 2).
    '1.000' e '1,000' são mil (separador de milhar); '1.250,5' e '1.5' são frações, logo inválidos."""
    if _MILHAR.fullmatch(num):
        base = Decimal(re.sub(r"[.,]", "", num))
    elif _MILHAR_COM_DECIMAL.fullmatch(num):
        inteiro, dec = re.fullmatch(r"(.+)[.,]([0-9]{1,2})", num).groups()  # type: ignore[union-attr]
        base = Decimal(re.sub(r"[.,]", "", inteiro) + "." + dec)
    else:
        base = Decimal(num.replace(",", "."))
    valor = base * _MAGNITUDES.get((mag or "").lower(), 1)
    if valor != valor.to_integral_value():
        return None
    valor = int(valor)
    return valor if 0 < valor <= MAX_VALOR else None


def extrair_valores(texto: str) -> list[int]:
    """Valores em Caudas citados no texto. Um número só conta se vier com a palavra 'caudas', com k/mil/mi
    ou depois de 'preço', 'valor', 'por' (assim '3 diamantes' ou 'nível 20' não viram preço)."""
    achados: list[int] = []
    for m in _VALOR_RE.finditer(texto or ""):
        mag, moeda = m.group("mag"), m.group("moeda")
        if (mag or "").lower() == "m" and not moeda:
            continue  # 'm' solto é metro, não milhões
        antes = texto[max(0, m.start() - 12): m.start()]
        if not (moeda or mag or _PALAVRAS_PRECO.search(antes)):
            continue
        v = _valor(m.group("num"), mag)
        if v is not None:
            achados.append(v)
    return achados


def menciona_troca(texto: str) -> bool:
    return bool(_TROCA_RE.search(texto or ""))


# ---------------------------------------------------------------- validação do anúncio
@dataclass(frozen=True)
class Analise:
    tipo: Optional[str]  # venda | compra | troca | None (sem tag reconhecida)
    valores: tuple[int, ...]
    dicas: tuple[str, ...]  # conselhos curtos; NADA aqui apaga o anúncio


def tipo_da_tag(nome: str) -> Optional[str]:
    n = (nome or "").strip().lower()
    for chave, (rotulo, _emoji) in TIPOS.items():
        if n == rotulo.lower():
            return chave
    return None


def analisar_anuncio(tipo: Optional[str], titulo: str, corpo: str) -> Analise:
    """Confere o anúncio e devolve dicas. Quem decide o que fazer com um anúncio ruim é a equipe, nunca a análise."""
    texto = f"{titulo}\n{corpo}"
    valores = extrair_valores(texto)
    troca = menciona_troca(texto)
    dicas: list[str] = []
    if len((titulo or "").strip()) < MIN_TITULO:
        dicas.append("Use um título que diga o que é (ex.: `Vendo espada de diamante`).")
    if len((corpo or "").strip()) < MIN_CORPO:
        dicas.append("Descreva o item (quantidade, encantamentos, estado) na primeira mensagem.")
    if tipo in ("venda", "compra") and not valores and not troca:
        dicas.append("Faltou o **preço em Caudas** (ex.: `500 caudas`, `1,5k`, `2 mil`) ou o que aceita em troca. Pode escrever `a combinar`.")
    if tipo == "troca" and not troca:
        dicas.append("Diga o que **você oferece** e o que **você quer em troca**.")
    if tipo is None:
        dicas.append("Escolha uma etiqueta: **Venda**, **Compra** ou **Troca**.")
    return Analise(tipo, tuple(valores), tuple(dicas))


# ---------------------------------------------------------------- limites e anúncios parados
def checar_limite(abertos: int, ultimo_ts: Optional[int], agora: int, *, max_abertos: int = MAX_ABERTOS, cooldown_s: int = COOLDOWN_S) -> Optional[str]:
    """Mensagem de recusa (ou None se pode anunciar). `abertos` = anúncios ainda abertos da pessoa; `ultimo_ts` = o anterior (sem contar o atual)."""
    if abertos >= max_abertos:
        return f"Você já tem {abertos} anúncios abertos (o limite é {max_abertos}). Feche um negócio concluído com o botão **Fechar negócio** e anuncie de novo."
    if ultimo_ts is not None and agora - ultimo_ts < cooldown_s:
        espera = cooldown_s - (agora - ultimo_ts)
        quanto = f"{(espera + 59) // 60} min" if espera >= 60 else f"{espera} s"
        return f"Calma! Espere mais {quanto} para anunciar de novo."
    return None


def esta_parado(ultima_atividade_ts: int, agora: int, dias: int = DIAS_PARADO) -> bool:
    return agora - ultima_atividade_ts >= dias * DIA


def id_do_botao(thread_id: int) -> str:
    return f"negociacao:fechar:{thread_id}"


REGRAS_TITULO = "📌 Leia antes de anunciar"
REGRAS_TEXTO = (
    "Aqui você anuncia o que **vende**, o que **quer comprar** ou o que **quer trocar**. Todo mundo pode ver.\n\n"
    "**Como anunciar**\n"
    "1. Escolha a etiqueta: 💰 **Venda**, 🛒 **Compra** ou 🔄 **Troca**.\n"
    "2. No título, diga o que é (ex.: `Vendo espada de diamante`).\n"
    "3. Na primeira mensagem, descreva o item e o **preço em Caudas** (ex.: `500 caudas`, `1,5k`) ou o que aceita em troca. `A combinar` vale.\n\n"
    "**Regras**\n"
    f"• Até **{MAX_ABERTOS}** anúncios abertos por pessoa, com intervalo de {COOLDOWN_S // 60} minutos entre eles.\n"
    "• O negócio acontece **no jogo**: pelo Leilão, pela Loja ou numa troca direta, com os dois olhando. Nada de pagar antes.\n"
    "• A Kiza **não guarda** Caudas nem itens de ninguém, e a staff **nunca** pede itens ou senhas.\n"
    "• Sem golpe, sem convite de outros servidores e sem marcar `@everyone`.\n"
    f"• Negócio feito? Use o botão **Fechar negócio**. Anúncio parado há {DIAS_PARADO} dias é arquivado.\n\n"
    "**Algo estranho?** Chame a staff por um tíquete, com o link do anúncio."
)
