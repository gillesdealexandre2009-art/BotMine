"""Conversa com IA usando a chave PRÓPRIA de cada servidor ("traga a sua chave"). Isolamento total: a chave de um servidor só atende pedidos daquele servidor.

- Modelo pequeno e barato (Haiku). O gasto é contado localmente, com limite do mês e máximo por pessoa por dia; passou do limite, volta ao modo básico (None).
- Se o provedor recusar a chave (inválida, revogada, sem saldo) o modo IA desliga SOZINHO, o estado fica visível no painel e ninguém tenta de novo em laço.
- Nada é gravado do texto das conversas. A chave nunca aparece em log nem em exceção (os erros são resumidos por tipo).
- Nenhum listener chama isto ainda (o módulo "Conversa" do painel está em breve): é a base testada, ligada só quando a conversa for construída.
"""
from __future__ import annotations

import logging
import time
from typing import Any, Optional

from utils import cofre

log = logging.getLogger(__name__)

MODELO = "claude-haiku-5-5"
PRECO_ENTRADA, PRECO_SAIDA = 0.10, 0.50  # US$ por 1 milhão de tokens (conferir o preço atual no site do provedor)
MAX_TOKENS = 300
ESTADOS = ("nao_testada", "ok", "invalida", "sem_saldo", "revogada")


def mes_atual(agora: Optional[float] = None) -> str:
    return time.strftime("%Y-%m", time.gmtime(agora if agora is not None else time.time()))


def custo_centavos(uso: Any) -> float:
    """Aproximado, pelo `usage` da resposta (em centavos de dólar)."""
    entrada = int(getattr(uso, "input_tokens", 0) or 0)
    saida = int(getattr(uso, "output_tokens", 0) or 0)
    return (entrada * PRECO_ENTRADA + saida * PRECO_SAIDA) / 1_000_000 * 100


def classificar_erro(exc: Exception) -> str:
    """O estado novo da chave a partir do erro do provedor (sem nunca devolver o texto do erro: ele pode ecoar a chave)."""
    status = getattr(exc, "status_code", None)
    if status == 401:
        return "invalida"
    if status == 403:
        return "revogada"
    if status in (402, 429) and "credit" in str(exc).lower():
        return "sem_saldo"
    return ""  # erro passageiro: não mexe no estado


class IaServidor:
    def __init__(self, bot: Any, fabrica_cliente: Any = None) -> None:
        self.bot = bot
        self._fabrica = fabrica_cliente or self._cliente_real
        self._por_pessoa: dict[tuple[int, int, str], int] = {}

    @staticmethod
    def _cliente_real(chave: str) -> Any:
        import anthropic

        return anthropic.AsyncAnthropic(api_key=chave, max_retries=0, timeout=30.0)

    async def testar_e_salvar(self, guild_id: int, provedor: str, chave: str, user_id: int) -> tuple[bool, str, str]:
        """(ok, estado, mensagem). Formato → teste mínimo no provedor → guarda cifrada. A chave só vive nesta função; nunca vai para log nem para a resposta."""
        chave = chave.strip()
        if not cofre.disponivel():
            return False, "nao_testada", "O cofre de chaves não está configurado no servidor da Kiza. Fale com a equipe."
        if not cofre.formato_valido(provedor, chave):
            return False, "nao_testada", "Essa chave não parece uma chave da Anthropic (começa com sk-ant-)."
        estado = "ok"
        try:
            cliente = self._fabrica(chave)
            await cliente.messages.create(model=MODELO, max_tokens=5, messages=[{"role": "user", "content": "oi"}])
        except Exception as e:  # o texto do erro não é guardado nem devolvido (pode ecoar a chave)
            estado = classificar_erro(e) or "nao_testada"
            if estado == "nao_testada":
                return False, estado, "Não consegui testar agora (o provedor não respondeu). Tente de novo em instantes."
        if estado != "ok":
            texto = {"invalida": "O provedor disse que essa chave é inválida.", "revogada": "Essa chave foi revogada ou não tem permissão.", "sem_saldo": "A conta dessa chave está sem saldo."}[estado]
            return False, estado, texto
        await self.bot.banco.kiza_chave_salvar(guild_id, provedor, cofre.cifrar(chave), cofre.ultimos4(chave), user_id, "ok")
        return True, "ok", "Chave testada e guardada. Ela não aparece mais."

    async def _desligar(self, guild_id: int, estado: str) -> None:
        banco = self.bot.banco
        await banco.kiza_chave_estado(guild_id, estado)
        cfg = await banco.kiza_modulo_config(guild_id, "ia_propria") or {}
        await banco.kiza_modulo_salvar(guild_id, "ia_propria", False, cfg, 0)  # volta ao modo básico; o registro de auditoria mostra que foi automático (user 0)

    async def responder(self, guild_id: int, user_id: int, system: str, mensagem: str, agora: Optional[float] = None) -> Optional[str]:
        """O texto da IA, ou None para o chamador cair nas respostas prontas (módulo desligado, sem chave, limite do mês/pessoa, chave com problema, erro)."""
        banco = self.bot.banco
        if not await banco.kiza_modulo_ligado(guild_id, "ia_propria"):
            return None
        reg = await banco.kiza_chave_obter(guild_id)
        if reg is None or reg["estado"] != "ok":
            return None
        cfg = await banco.kiza_modulo_config(guild_id, "ia_propria") or {}
        limite_mes = int(cfg.get("limite_mes_centavos", 200))
        max_pessoa = int(cfg.get("max_pessoa_dia", 20))
        mes = mes_atual(agora)
        gasto = await banco.kiza_ia_uso_mes(guild_id, mes)
        if gasto["centavos"] >= limite_mes:
            return None
        dia = time.strftime("%Y-%m-%d", time.gmtime(agora if agora is not None else time.time()))
        chave_pessoa = (guild_id, user_id, dia)
        if self._por_pessoa.get(chave_pessoa, 0) >= max_pessoa:
            return None
        segredo = cofre.decifrar(reg["chave_cifrada"])
        if not segredo:
            await self._desligar(guild_id, "invalida")
            return None
        try:
            resp = await self._fabrica(segredo).messages.create(model=MODELO, max_tokens=MAX_TOKENS, system=system, messages=[{"role": "user", "content": mensagem[:1500]}])
        except Exception as e:
            novo = classificar_erro(e)
            if novo:
                await self._desligar(guild_id, novo)
            log.warning("IA do servidor %s falhou (%s)", guild_id, type(e).__name__)  # só o tipo: o texto do erro pode ter a chave
            return None
        finally:
            segredo = ""  # não deixa a chave viva por perto
        self._por_pessoa[chave_pessoa] = self._por_pessoa.get(chave_pessoa, 0) + 1
        if len(self._por_pessoa) > 5000:
            self._por_pessoa = {k: v for k, v in self._por_pessoa.items() if k[2] == dia}
        await banco.kiza_ia_uso_somar(guild_id, mes, custo_centavos(getattr(resp, "usage", None)))
        partes = [getattr(b, "text", "") for b in getattr(resp, "content", []) if getattr(b, "type", "") == "text"]
        texto = "".join(partes).strip()
        return texto or None
