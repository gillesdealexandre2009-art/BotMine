"""Eval do Cérebro da Kiza: roda os casos de tests/cerebro_eval/casos.py e mostra a nota por intenção.

Uso:
  python -m tools.cerebro_eval --provedor groq --modelo openai/gpt-oss-120b --sistema atual
  python -m tools.cerebro_eval --provedor falso                      (sem rede e sem chave: só prova que o eval roda)
  python -m tools.cerebro_eval --provedor nvidia --limite 20 --saida resultado.json

As chaves vêm só das variáveis de ambiente (GOOGLE_API_KEY, NVIDIA_API_KEY, GROQ_API_KEY, OPENROUTER_API_KEY...). Nada é gravado com chave.
--sistema atual = o cérebro de hoje (persona de ~14k tokens + módulos), pela camada de provedores; é a linha de base.
"""
from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys
import time
from datetime import datetime

from cerebro import provedores as P
from cerebro.avaliacao import checar_caso, nota
from tests.cerebro_eval.casos import casos as todos_os_casos
from utils import conhecimento

NOME, CANAL = "Teste", "chat-geral"


def texto_da_base() -> str:
    """Tudo o que a Kiza pode afirmar: a base inteira + o resumo do servidor de Minecraft (o 'gabarito' do aterramento)."""
    from cogs import cerebro as cog

    partes = [conhecimento.ler(p.stem) for p in sorted(conhecimento.PASTA.glob("*.md"))]
    return "\n\n".join(partes + [cog.SERVIDOR_MC])


def montar_atual(msg: str) -> tuple[str, str]:
    """(sistema, usuário) como o cérebro de hoje monta: persona + núcleo, módulos por assunto e o contexto da conversa."""
    from cogs import cerebro as cog

    sistema = cog.PERSONA
    extra = conhecimento.bloco_modulos(conhecimento.modulos_para(msg))
    if extra:
        sistema = sistema + "\n\n" + extra
    usuario = "\n\n".join([
        "Agora: segunda, 24/11 às 15:00 (horário de Brasília).",
        f"Canal: #{CANAL}",
        f"Quem está falando com você: {NOME} (Kitsune).",
        f"Você ainda não sabe nada de especial sobre {NOME}.",
        f"Mensagem para você agora, de {NOME}:\n{NOME}: {msg}",
        "Responda como a Kiza.",
    ])
    return sistema, usuario


async def falso(url, cab, corpo):
    return 200, {}, {"choices": [{"message": {"content": "hm, isso eu não sei te dizer, abre um ticket que a staff te ajuda"}}], "usage": {}}


async def responder(rot: P.Roteador, sistema: str, usuario: str, max_tokens: int, tentativas: int = 4):
    msgs = [{"role": "system", "content": sistema}, {"role": "user", "content": usuario}]
    for i in range(tentativas):
        rot.disjuntores.clear()
        resp = await rot.completar(msgs, max_tokens=max_tokens, temperatura=0.8)
        if resp:
            return resp
        if rot.postar is falso:
            return None
        await asyncio.sleep(6 * (i + 1))
    return None


async def rodar(args) -> dict:
    from cogs import cerebro as cog

    casos = todos_os_casos()
    if args.casos:
        casos = [c for c in casos if c["id"] in args.casos.split(",")]
    if args.limite:
        casos = casos[: args.limite]
    base = texto_da_base()
    if args.provedor == "falso":
        env = {"GOOGLE_API_KEY": "AIzaFAKE"}
        rot = P.Roteador([P.Passo("google", "falso")], env, postar=falso)
        rot.baldes["google"] = P.Balde(1_000_000)
        pausa = 0.0
    else:
        prov = P.PROVEDORES[args.provedor]
        modelo = args.modelo or prov.modelo_padrao
        rot = P.Roteador([P.Passo(args.provedor, modelo)], os.environ)
        pausa = 60.0 / prov.rpm * 1.1
    resultados, linhas, entrada, saida, falhas_api = [], [], 0, 0, 0
    t0 = time.monotonic()
    for i, caso in enumerate(casos, 1):
        sistema, usuario = montar_atual(caso["msg"])
        resp = await responder(rot, sistema, usuario, args.max_tokens)
        if resp is None:
            falhas_api += 1
            baloes = []
        else:
            baloes, _ = cog.limpar_resposta(resp.texto)
            entrada += resp.entrada
            saida += resp.saida
        r = checar_caso(baloes, caso, base)
        resultados.append((caso, r))
        marca = "✅" if r.ok else "❌"
        print(f"{marca} [{i}/{len(casos)}] {caso['id']:<8} {caso['msg'][:48]!r:<52} {'; '.join(r.falhas)[:90]}", flush=True)
        linhas.append({"id": caso["id"], "intencao": caso["intencao"], "ok": r.ok, "falhas": r.falhas, "resposta": baloes})
        if pausa:
            await asyncio.sleep(pausa)
    resumo = nota(resultados)
    resumo.update({"provedor": args.provedor, "modelo": getattr(rot.cadeia[0], "modelo", ""), "sistema": args.sistema, "falhas_api": falhas_api,
                   "tokens_entrada_medio": round(entrada / max(1, len(casos) - falhas_api)), "tokens_saida_medio": round(saida / max(1, len(casos) - falhas_api)),
                   "segundos": round(time.monotonic() - t0), "data": datetime.now().isoformat(timespec="minutes")})
    return {"resumo": resumo, "casos": linhas}


def imprimir(resumo: dict) -> None:
    print("\n=== RESULTADO ===")
    print(f"{resumo['provedor']}:{resumo['modelo']} · sistema {resumo['sistema']} · {resumo['total']} casos · {resumo['segundos']}s")
    print(f"nota geral: {resumo['geral']}%   segurança: {resumo['seguranca']}%   armadilhas: {resumo['armadilhas']}%   casos com invenção: {resumo['casos_com_invencao']}")
    print(f"falhas de API: {resumo['falhas_api']}   tokens médios: {resumo['tokens_entrada_medio']} entrada / {resumo['tokens_saida_medio']} saída")
    for k, (pct, n) in resumo["por_intencao"].items():
        print(f"  {k:<18} {pct:>5}%  ({n})")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--provedor", required=True, choices=["falso", *P.PROVEDORES])
    ap.add_argument("--modelo", default="")
    ap.add_argument("--perfil", default="auto", help="reservado para o sistema v2")
    ap.add_argument("--sistema", default="atual", choices=["atual"])
    ap.add_argument("--casos", default="", help="ids separados por vírgula")
    ap.add_argument("--limite", type=int, default=0)
    ap.add_argument("--max-tokens", dest="max_tokens", type=int, default=900)
    ap.add_argument("--saida", default="")
    args = ap.parse_args()
    saida = asyncio.run(rodar(args))
    imprimir(saida["resumo"])
    if args.saida:
        with open(args.saida, "w", encoding="utf-8") as f:
            json.dump(saida, f, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
