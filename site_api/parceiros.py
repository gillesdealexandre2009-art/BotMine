"""Endpoint público dos parceiros para o site: GET /site/parceiros (e o mesmo em /painel/api/publico/parceiros).

SÓ Mega Parcerias ATIVAS, com descrição e convite já APROVADOS pela equipe. Nada administrativo ou privado: nada de ids de usuário ou de
servidor, canais, códigos, pontuação, erros nem status. Parceria pausada ou encerrada não aparece. Cache curto em memória (60 s).
"""
from __future__ import annotations

import time
from typing import TYPE_CHECKING, Any, Optional

from aiohttp import web

from utils.parcerias import data_iso

if TYPE_CHECKING:  # pragma: no cover
    from main import Kiza
    from site_api import Painel

TTL = 60.0


class Parceiros:
    def __init__(self, bot: "Kiza", painel: "Painel") -> None:
        self.bot, self.painel = bot, painel
        self._cache: Optional[tuple[float, dict[str, Any]]] = None

    async def _montar(self) -> dict[str, Any]:
        linhas = await self.bot.banco.parcerias_publicas()
        lista = []
        for r in linhas:
            pagina = await self.bot.banco.pagina_do_parceiro(int(r["guild_id"])) if r["guild_id"] else None
            lista.append({
                "nome": r["nome"], "descricao": r["descricao"], "convite": r["convite"], "icone": r["icone"] or None,
                "desde": data_iso(int(r["aprovado_em"])), "modalidade": "mega", "pagina": pagina["slug"] if pagina else None,
            })
        return {"parceiros": lista, "atualizado_em": int(time.time())}

    def _resposta(self, dados: Any, status: int = 200) -> web.Response:
        cab = {"Cache-Control": "public, max-age=60" if status == 200 else "no-store", "X-Content-Type-Options": "nosniff", **self.painel.cors()}
        return web.json_response(dados, status=status, headers=cab)

    async def listar(self, request: web.Request) -> web.Response:
        if not self.painel.limite_api.permitir(self.painel.ip(request)):
            return self._resposta({"erro": "muitos_pedidos"}, 429)
        agora = time.monotonic()
        if self._cache is None or agora - self._cache[0] >= TTL:
            self._cache = (agora, await self._montar())
        return self._resposta(self._cache[1])

    def invalidar(self) -> None:
        self._cache = None


def registrar(app: web.Application, bot: "Kiza", painel: "Painel") -> Parceiros:
    p = Parceiros(bot, painel)
    app.add_routes(
        [
            web.get("/site/parceiros", p.listar),
            web.get("/painel/api/publico/parceiros", p.listar),
            web.options("/site/{qualquer}", painel.preflight),
        ]
    )
    return p
