"""Teste rápido dos provedores de IA com as chaves das variáveis de ambiente (nunca imprime chave).

Uso:  python -m tools.testar_provedores            (testa cada provedor com chave, um por vez)
      python -m tools.testar_provedores groq:llama-3.3-70b-versatile   (provedor:modelo específico)
"""
from __future__ import annotations

import asyncio
import os
import sys

from cerebro import provedores as P

PERGUNTA = [
    {"role": "system", "content": "Você é a Kiza, mascote de um servidor brasileiro de Minecraft. Responda em português de chat, curto, sem emoji em excesso."},
    {"role": "user", "content": "oi kiza, como eu faço pra entrar no servidor de minecraft?"},
]


async def testar(passo: P.Passo) -> None:
    r = P.Roteador([passo], os.environ)
    resp = await r.completar(PERGUNTA, max_tokens=150)
    if resp:
        print(f"✅ {passo.provedor}:{passo.modelo}  {resp.latencia_s:.1f}s  ({resp.entrada}+{resp.saida} tokens)\n   {resp.texto[:220]!r}")
    else:
        print(f"❌ {passo.provedor}:{passo.modelo}  falhou: {r.contagem.get(passo.provedor)}")


async def main(args: list[str]) -> None:
    if args:
        passos = []
        for a in args:
            nome, _, modelo = a.partition(":")
            passos.append(P.Passo(nome, modelo or P.PROVEDORES[nome].modelo_padrao))
    else:
        passos = P.montar_cadeia(os.environ)
    if not passos:
        print("Nenhuma chave nas variáveis de ambiente (GOOGLE_API_KEY, NVIDIA_API_KEY, GROQ_API_KEY, OPENROUTER_API_KEY, VERCEL_AI_GATEWAY_KEY).")
        return
    for p in passos:
        await testar(p)


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1:]))
