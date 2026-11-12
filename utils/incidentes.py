"""Incidentes (denúncias dos jogadores, alertas automáticos e investigações da equipe): regras puras, sem Discord e sem banco.

Um incidente é uma INFORMAÇÃO PARA INVESTIGAR, não uma prova. Denúncia não vira punição sozinha; vários alertas ou denúncias sobre a mesma
pessoa não são prova independente. Quem conclui é sempre a equipe, com justificativa.
"""
from __future__ import annotations

import json
import re
from typing import Any, Optional

# --------------------------------------------------------------------------- vocabulário
ORIGENS = {"denuncia": "Denúncia de jogador", "antidupe": "Alerta anti-dupe", "antixray": "Alerta anti-xray", "manual": "Investigação da equipe"}

# o que o jogador escolhe ao denunciar (chave -> rótulo); "automatico" só vem dos detectores
CATEGORIAS = {
    "xray": "Suspeita de X-ray",
    "dupe": "Suspeita de dupe ou exploração de bug",
    "cheat": "Uso de cheats ou ferramentas externas",
    "conduta": "Comportamento inadequado",
    "abuso": "Abuso ou exploração de falhas",
    "outra": "Outra situação",
}

ESTADOS = {
    "pendente": "Pendente",
    "em_analise": "Em análise",
    "evidencia_insuficiente": "Evidência insuficiente",
    "confirmada": "Confirmada",
    "nao_confirmada": "Não confirmada",
    "encerrada": "Encerrada",
}
ESTADOS_ABERTOS = ("pendente", "em_analise")
# conclusões exigem justificativa (nota) e podem ser avisadas ao denunciante sem detalhes
ESTADOS_CONCLUSAO = ("evidencia_insuficiente", "confirmada", "nao_confirmada", "encerrada")

# a confiança de um alerta automático: indício < padrão suspeito < evidência confirmada (só a equipe confirma)
CONFIANCAS = {"": "", "indicio": "Indício", "padrao": "Padrão suspeito", "confirmada": "Evidência confirmada"}
CONFIANCAS_AUTOMATICAS = ("indicio", "padrao")

# Alertas automáticos (anti-xray, anti-dupe) sobre a MESMA pessoa e categoria, enquanto o incidente ainda está aberto, entram como evidência
# no incidente que já existe em vez de abrir outro: assim o detector não vira uma fila de ocorrências formais repetidas.
JANELA_UNIR_ALERTAS_S = 12 * 3600
ORIGENS_AUTOMATICAS = ("antidupe", "antixray")

# Triagem: o detector não vira ocorrência formal sozinho. A Staff descarta (falso positivo) ou assume (investigação, com thread de provas).
NOTA_DESCARTE = "Descartado na triagem: falso positivo ou nada a apurar."
ESTADOS_TRIAGEM = ("pendente",)

LIMITE_DESCRICAO = 300
LIMITE_NOTA = 500
LIMITE_DADOS = 3500  # caracteres do JSON coletado pelo servidor
LIMITE_NOME = 40

_CONTROLE = re.compile(r"[\x00-\x08\x0b-\x1f\x7f​-‏‪-‮⁦-⁩]")
_CODIGOS = re.compile(r"§.?")


def limpar(texto: Any, limite: int) -> str:
    """Texto seguro para guardar e mostrar: sem códigos § do jogo, sem caracteres de controle ou de inversão de texto, espaços
    colapsados e cortado. Menções do Discord são neutralizadas (@ vira @ com um espaço de largura zero)."""
    if not isinstance(texto, str):
        return ""
    t = _CODIGOS.sub("", texto)
    t = _CONTROLE.sub("", t)
    t = " ".join(t.split())
    t = t.replace("@", "@​")
    return t[:limite].strip()


def nome_limpo(texto: Any) -> str:
    return limpar(texto, LIMITE_NOME)


def categoria_valida(origem: str, categoria: str) -> bool:
    if origem == "denuncia":
        return categoria in CATEGORIAS
    return bool(re.fullmatch(r"[a-z0-9_]{1,30}", categoria or ""))


def estado_pode_ir(de: str, para: str, nota: str) -> tuple[bool, str]:
    """Pode ir do estado `de` para `para`? Devolve (ok, motivo). Conclusão sem justificativa não vale."""
    if para not in ESTADOS:
        return False, "estado_invalido"
    if de == para:
        return False, "mesmo_estado"
    if para in ESTADOS_CONCLUSAO and len(nota.strip()) < 5:
        return False, "falta_justificativa"
    return True, ""


def dados_em_json(dados: Any) -> str:
    """O que o servidor coletou, como JSON compacto e limitado. Só tipos simples (texto, número, lista, objeto)."""
    try:
        texto = json.dumps(dados or {}, ensure_ascii=False, separators=(",", ":"), default=str)
    except (TypeError, ValueError):
        return "{}"
    return texto if len(texto) <= LIMITE_DADOS else json.dumps({"cortado": True, "inicio": texto[: LIMITE_DADOS - 40]}, ensure_ascii=False)


def contexto_do_servidor(bruto: Any) -> dict[str, Any]:
    """Valida o contexto que o jogo manda (dimensão, local aproximado). Dado do cliente é não confiável: só campos conhecidos,
    números inteiros dentro de limites e a dimensão pela lista de dimensões conhecidas."""
    if not isinstance(bruto, dict):
        return {}
    saida: dict[str, Any] = {}
    dim = bruto.get("dim")
    if isinstance(dim, str) and re.fullmatch(r"[a-z0-9_:]{1,40}", dim):
        saida["dim"] = dim
    for chave in ("x", "y", "z"):
        v = bruto.get(chave)
        if isinstance(v, (int, float)) and not isinstance(v, bool) and abs(v) < 30_000_000:
            saida[chave] = int(v)
    for chave in ("alvo_dim", "ctx"):
        v = bruto.get(chave)
        if isinstance(v, str):
            saida[chave] = limpar(v, 120)
    for chave in ("alvo_x", "alvo_y", "alvo_z"):
        v = bruto.get(chave)
        if isinstance(v, (int, float)) and not isinstance(v, bool) and abs(v) < 30_000_000:
            saida[chave] = int(v)
    return saida


def titulo_do_incidente(origem: str, categoria: str, alvo_nome: str) -> str:
    base = CATEGORIAS.get(categoria) or ORIGENS.get(origem, "Incidente")
    return f"{base}" + (f" · {alvo_nome}" if alvo_nome else "")


# --------------------------------------------------------------------------- validação do que o jogo manda (dado do cliente não é confiável)
_ID_JOGADOR = re.compile(r"[A-Za-z0-9_\-:.]{1,64}")
_GRUPO = re.compile(r"[A-Za-z0-9_:\-.|]{1,80}")


def _pessoa(bruto: Any) -> tuple[str, str]:
    """(id, nome) de um bloco {id, nome}; id fora do formato vira vazio."""
    if not isinstance(bruto, dict):
        return "", ""
    jid = bruto.get("id")
    return (jid if isinstance(jid, str) and _ID_JOGADOR.fullmatch(jid) else ""), nome_limpo(bruto.get("nome", ""))


def validar_incidente(corpo: Any) -> tuple[Optional[dict[str, Any]], str]:
    """Confere o corpo de POST /mc/incidentes. Devolve (incidente limpo, "") ou (None, motivo)."""
    if not isinstance(corpo, dict):
        return None, "invalido"
    origem = corpo.get("origem")
    if origem not in ORIGENS or origem == "manual":  # investigação manual nasce no Discord, nunca pelo jogo
        return None, "origem_invalida"
    categoria = corpo.get("categoria")
    if not isinstance(categoria, str) or not categoria_valida(origem, categoria):
        return None, "categoria_invalida"
    den_id, den_nome = _pessoa(corpo.get("denunciante"))
    alvo_id, alvo_nome = _pessoa(corpo.get("alvo"))
    saida: dict[str, Any] = {
        "origem": origem,
        "categoria": categoria,
        "denunciante_id": den_id,
        "denunciante_nome": den_nome,
        "alvo_id": alvo_id,
        "alvo_nome": alvo_nome,
        "descricao": limpar(corpo.get("descricao", ""), LIMITE_DESCRICAO),
        "dados": contexto_do_servidor(corpo.get("contexto")),
        "confianca": "",
        "grupo": "",
    }
    if origem == "denuncia":
        if not den_id or not den_nome:
            return None, "denunciante_invalido"
        if not alvo_nome:
            return None, "alvo_invalido"
        if alvo_id and alvo_id == den_id:
            return None, "propria"
        if len(saida["descricao"]) < 10:
            return None, "descricao_curta"
    else:
        if not alvo_nome and not alvo_id:
            return None, "alvo_invalido"
        confianca = corpo.get("confianca")
        if confianca not in CONFIANCAS_AUTOMATICAS:
            return None, "confianca_invalida"
        saida["confianca"] = confianca
        grupo = corpo.get("grupo", "")
        saida["grupo"] = grupo if isinstance(grupo, str) and _GRUPO.fullmatch(grupo) else ""
        extra = corpo.get("dados")
        if isinstance(extra, dict):
            saida["dados"] = {**saida["dados"], "detector": _detector(extra)}
        saida["descricao"] = limpar(corpo.get("motivo", saida["descricao"]), LIMITE_DESCRICAO)
    return saida, ""


def _detector(extra: dict[str, Any]) -> dict[str, Any]:
    """Dados do detector: só chaves curtas e valores simples (texto curto, número, booleano, lista curta dessas coisas)."""
    limpo: dict[str, Any] = {}
    for chave, valor in list(extra.items())[:25]:
        if not isinstance(chave, str) or not re.fullmatch(r"[a-z0-9_]{1,30}", chave):
            continue
        if isinstance(valor, bool) or isinstance(valor, (int, float)):
            limpo[chave] = valor
        elif isinstance(valor, str):
            limpo[chave] = limpar(valor, 160)
        elif isinstance(valor, list):
            limpo[chave] = [limpar(v, 60) if isinstance(v, str) else v for v in valor[:20] if isinstance(v, (str, int, float, bool))]
    return limpo


# --------------------------------------------------------------------------- histórico de blocos
ACOES_BLOCO = ("colocou", "quebrou", "interagiu", "piston", "explodiu", "abriu")
LIMITE_LOTE_BLOCOS = 200
_BLOCO = re.compile(r"[a-z0-9_:\-.]{1,64}")
_DIM = re.compile(r"[a-z0-9_:]{1,40}")


def validar_lote_blocos(corpo: Any) -> list[tuple[str, str, str, str, str, str, int, int, int, int]]:
    """Itens de POST /mc/blocos: {itens: [{t(ms), j, n, a, b, d, x, y, z}]} -> tuplas
    (jogador_id, jogador_nome, acao, bloco, dim, extra, x, y, z, ts_s). Item ruim é descartado; autoria vazia = desconhecida."""
    itens = corpo.get("itens") if isinstance(corpo, dict) else None
    if not isinstance(itens, list):
        return []
    saida = []
    for it in itens[:LIMITE_LOTE_BLOCOS]:
        if not isinstance(it, dict):
            continue
        acao, bloco, dim = it.get("a"), it.get("b"), it.get("d")
        if acao not in ACOES_BLOCO or not isinstance(bloco, str) or not _BLOCO.fullmatch(bloco) or not isinstance(dim, str) or not _DIM.fullmatch(dim):
            continue
        coords = []
        for k in ("x", "y", "z"):
            v = it.get(k)
            if isinstance(v, bool) or not isinstance(v, (int, float)) or abs(v) > 30_000_000:
                break
            coords.append(int(v))
        if len(coords) != 3:
            continue
        t = it.get("t")
        ts = int(t / 1000) if isinstance(t, (int, float)) and not isinstance(t, bool) and 1_600_000_000_000 < t < 4_000_000_000_000 else 0
        jid = it.get("j")
        saida.append(
            (
                jid if isinstance(jid, str) and _ID_JOGADOR.fullmatch(jid) else "",
                nome_limpo(it.get("n", "")),
                acao,
                bloco,
                dim,
                limpar(it.get("e", ""), 60),
                *coords,
                ts,
            )
        )
    return saida
