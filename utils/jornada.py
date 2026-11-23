"""JORNADA VULPUS: regras PURAS (sem Discord e sem banco) do daily com sequência, Shards, Selos de Proteção, conquistas e loja.

- O dia vira à meia-noite de America/Sao_Paulo (compara DATAS, nunca "24 horas desde o último resgate").
- Shards são uma moeda INDEPENDENTE das Caudas. Nada aqui dá vantagem em jogo (só visual e prestígio).
- Selos de Proteção: consumidos AUTOMATICAMENTE no resgate seguinte a dias perdidos, tudo ou nada (se não bastam, a sequência recomeça e nenhum selo é gasto). Nunca retroativo.
- Todos os valores abaixo são PADRÕES: o servidor pode trocá-los (`/jornada-admin recompensa`), e a configuração salva sempre vale mais do que isto.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, timedelta
from typing import Any, Optional

MAX_PROTECOES_PADRAO = 2
TAMANHO_CICLO = 7

# recompensa por posição no ciclo semanal (a posição 7 é o "dia do baú"). Sequências acima de 7 repetem o ciclo.
SHARDS_POR_DIA_PADRAO: dict[int, int] = {1: 10, 2: 12, 3: 15, 4: 18, 5: 20, 6: 25, 7: 40}
BONUS_DIA7_PROTECOES_PADRAO = 1

# conquistas / marcos: dia -> o que ganha UMA VEZ na vida. "item" é chave de `ITENS` (título, insígnia...). 14, 30, 60 e 100 são os marcos especiais.
CONQUISTAS_PADRAO: dict[int, dict[str, Any]] = {
    1: {"nome": "Primeiro Dia", "texto": "Primeiro resgate da Jornada.", "shards": 5},
    3: {"nome": "Três Dias", "texto": "Três dias seguidos.", "shards": 10},
    7: {"nome": "Uma Semana", "texto": "Uma semana inteira.", "shards": 25},
    14: {"nome": "Duas Semanas", "texto": "Duas semanas seguidas.", "shards": 100, "protecoes": 1, "item": "insignia_lanterna_acesa"},
    30: {"nome": "Um Mês", "texto": "Um mês inteiro de Jornada.", "shards": 250, "protecoes": 1, "item": "titulo_guardiao_da_lanterna"},
    60: {"nome": "Sessenta Dias", "texto": "Sessenta dias seguidos.", "shards": 500, "protecoes": 2, "item": "insignia_raposa_de_ambar"},
    100: {"nome": "Cem Dias", "texto": "Cem dias seguidos.", "shards": 1000, "item": "insignia_coroa_de_brasa", "item2": "titulo_lenda_da_toca"},
    365: {"nome": "Um Ano", "texto": "Um ano inteiro de Jornada.", "shards": 5000},
}
MARCOS_ESPECIAIS = (14, 30, 60, 100)


@dataclass(frozen=True)
class Item:
    chave: str
    tipo: str  # protecao | insignia | titulo | cosmetico | especial | sazonal
    nome: str
    descricao: str
    preco: int  # 0 = não está à venda (só conquista)
    empilha: bool = False  # só o Selo de Proteção (conta com limite)
    janela: Optional[tuple[tuple[int, int], tuple[int, int]]] = None  # ((mes, dia) início, (mes, dia) fim) para itens sazonais
    cor: str = ""  # cor do tema, para o tipo cosmetico (tema do cartão)


CATEGORIAS = {
    "protecao": "Proteções", "cosmetico": "Cosméticos", "insignia": "Insígnias", "titulo": "Títulos", "especial": "Itens especiais", "sazonal": "Recompensas sazonais",
}

ITENS: dict[str, Item] = {i.chave: i for i in (
    Item("selo_protecao", "protecao", "Selo de Proteção", "Guarda a sua sequência se você perder um dia. Gasto sozinho, na hora certa.", 120, empilha=True),
    Item("tema_ambar", "cosmetico", "Tema Âmbar", "Deixa o seu painel da Jornada em tons de âmbar e brasa.", 100, cor="ambar"),
    Item("tema_noite_azul", "cosmetico", "Tema Noite Azul", "Painel em azul-noite com luz de lua.", 100, cor="azul"),
    Item("tema_floresta", "cosmetico", "Tema Floresta", "Painel em verde de floresta antiga, com lanternas ao fundo.", 150, cor="verde"),
    Item("insignia_lanterna_acesa", "insignia", "Insígnia Lanterna Acesa", "Marca de quem manteve a chama por 14 dias.", 0),
    Item("insignia_raposa_de_ambar", "insignia", "Insígnia Raposa de Âmbar", "Marca de quem chegou aos 60 dias.", 0),
    Item("insignia_coroa_de_brasa", "insignia", "Insígnia Coroa de Brasa", "Exclusiva de quem completou 100 dias de Jornada.", 0),
    Item("insignia_vaga_lume", "insignia", "Insígnia Vaga-lume", "Uma luzinha que acompanha o seu nome.", 150),
    Item("insignia_mapa_antigo", "insignia", "Insígnia Mapa Antigo", "Para quem gosta de explorar caminhos esquecidos.", 250),
    Item("titulo_viajante", "titulo", "Título: Viajante da Toca", "Aparece embaixo do seu nome no painel.", 200),
    Item("titulo_cacador_de_luzes", "titulo", "Título: Caçador de Luzes", "Para quem não deixa nenhuma lanterna apagar.", 350),
    Item("titulo_guardiao_da_lanterna", "titulo", "Título: Guardião da Lanterna", "Conquistado aos 30 dias.", 0),
    Item("titulo_lenda_da_toca", "titulo", "Título: Lenda da Toca", "Exclusivo de quem completou 100 dias.", 0),
    Item("especial_marca_pagina", "especial", "Marca-página da Kiza", "Um colecionável sem efeito, só pelo carinho. A Kiza guarda o seu lugar.", 250),
    Item("sazonal_lanterna_festas", "sazonal", "Lanterna das Festas", "Insígnia de fim de ano, só à venda de 1º de dezembro a 10 de janeiro.", 180, janela=((12, 1), (1, 10))),
    Item("sazonal_vaga_lumes_verao", "sazonal", "Vaga-lumes de Verão", "Insígnia de verão, à venda de 21 de dezembro a 20 de março.", 180, janela=((12, 21), (3, 20))),
)}


def disponivel(item: Item, hoje: date) -> bool:
    """Item sazonal só está à venda dentro da sua janela (que pode virar o ano). Os outros: sempre, se tiverem preço."""
    if item.preco <= 0:
        return False
    if item.janela is None:
        return True
    (m1, d1), (m2, d2) = item.janela
    atual, ini, fim = (hoje.month, hoje.day), (m1, d1), (m2, d2)
    return ini <= atual <= fim if ini <= fim else (atual >= ini or atual <= fim)


# ------------------------------------------------------------------ o resgate
@dataclass
class Plano:
    """O que um resgate vai fazer. Calculado sem tocar em nada; o banco aplica tudo numa transação só."""

    duplicado: bool = False
    nova_sequencia: int = 0
    perdeu_sequencia: bool = False  # tinha sequência e ela recomeçou
    sequencia_anterior: int = 0
    protecoes_gastas: int = 0
    dias_protegidos: list[str] = field(default_factory=list)  # as datas cobertas pelos selos
    shards: int = 0
    protecoes_ganhas: int = 0
    conquistas: list[int] = field(default_factory=list)  # dias das conquistas novas
    posicao_ciclo: int = 0


def dia_str(d: date) -> str:
    return d.isoformat()


def posicao_no_ciclo(sequencia: int) -> int:
    return ((sequencia - 1) % TAMANHO_CICLO) + 1 if sequencia > 0 else 0


def shards_do_dia(sequencia: int, tabela: Optional[dict[int, int]] = None) -> int:
    tabela = tabela or SHARDS_POR_DIA_PADRAO
    return int(tabela.get(posicao_no_ciclo(sequencia), tabela.get(1, 10)))


def planejar_resgate(
    ultimo_dia: Optional[str], hoje: date, sequencia: int, protecoes: int, ja_conquistadas: set[int],
    shards_tabela: Optional[dict[int, int]] = None, conquistas: Optional[dict[int, dict[str, Any]]] = None, bonus_dia7_protecoes: int = BONUS_DIA7_PROTECOES_PADRAO,
) -> Plano:
    """Pura: dado o último dia resgatado, a data de hoje e o estado, diz exatamente o que acontece."""
    p = Plano()
    conquistas = conquistas if conquistas is not None else CONQUISTAS_PADRAO
    if ultimo_dia == dia_str(hoje):
        p.duplicado = True
        return p
    p.sequencia_anterior = sequencia
    if not ultimo_dia:
        nova = 1
    else:
        ultimo = date.fromisoformat(ultimo_dia)
        perdidos = (hoje - ultimo).days - 1
        if perdidos < 0:  # relógio andou para trás (data no futuro): não mexe na sequência
            nova = max(sequencia, 1)
        elif perdidos == 0:
            nova = sequencia + 1
        elif perdidos <= protecoes:  # tudo ou nada: os selos cobrem TODOS os dias perdidos
            p.protecoes_gastas = perdidos
            p.dias_protegidos = [dia_str(ultimo + timedelta(days=k)) for k in range(1, perdidos + 1)]
            nova = sequencia + 1
        else:
            nova = 1
            p.perdeu_sequencia = sequencia > 0
    p.nova_sequencia = nova
    p.posicao_ciclo = posicao_no_ciclo(nova)
    p.shards = shards_do_dia(nova, shards_tabela)
    if p.posicao_ciclo == TAMANHO_CICLO:
        p.protecoes_ganhas += bonus_dia7_protecoes
    for dia in sorted(conquistas):
        if nova >= dia and dia not in ja_conquistadas:
            p.conquistas.append(dia)
            p.shards += int(conquistas[dia].get("shards", 0))
            p.protecoes_ganhas += int(conquistas[dia].get("protecoes", 0))
    return p


def proximo_marco(sequencia: int, conquistas: Optional[dict[int, dict[str, Any]]] = None) -> Optional[tuple[int, str]]:
    """(dia, nome) da próxima conquista ainda não alcançada pela sequência atual."""
    conquistas = conquistas if conquistas is not None else CONQUISTAS_PADRAO
    for dia in sorted(conquistas):
        if dia > sequencia:
            return dia, conquistas[dia]["nome"]
    return None


def calendario(hoje: date, dias: dict[str, str], n: int = 7) -> list[tuple[str, str]]:
    """Os últimos `n` dias (do mais antigo ao de hoje): (data, "resgatou" | "protegido" | "perdido" | "hoje" | "futuro"). Só para mostrar."""
    saida = []
    for k in range(n - 1, -1, -1):
        d = hoje - timedelta(days=k)
        s = dia_str(d)
        estado = dias.get(s)
        if estado:
            saida.append((s, estado))
        elif d == hoje:
            saida.append((s, "hoje"))
        else:
            saida.append((s, "perdido"))
    return saida
