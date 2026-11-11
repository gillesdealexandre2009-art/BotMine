"""Gera todas as estruturas do Arcade/Skybound e copia os .mcstructure para o BP (vulpus_bp/structures/vulpus/).

Uso, a partir de addon/tools/construcao/projetos:   python exportar.py
Precisa do Minecraft Creator Tools (MCT_DIR ou ~/.vulpus_tools/mct). Os nomes viram os ids vulpus:<nome> (portal_arcade, arcade_hub, ...).
"""
from __future__ import annotations

import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import arcade  # noqa: E402
import hunter_lobby  # noqa: E402
import portal  # noqa: E402
import skybound  # noqa: E402

BP_ESTRUTURAS = Path(__file__).resolve().parents[3] / "vulpus_bp" / "structures" / "vulpus"
SAIDA = Path(__file__).resolve().parents[1] / ".saida"


ANCORAS = {"hunter_lobby": hunter_lobby.ANCORAS, "portal_arcade": portal.ANCORAS, "arcade_hub": arcade.ANCORAS, "skybound_hub": skybound.ANCORAS_HUB, "ilha_pessoal": skybound.ANCORAS_ILHA}
GEO_JS = Path(__file__).resolve().parents[3] / "vulpus_bp" / "scripts" / "sistemas" / "arcade_geo.js"


def local(minimo: tuple, ponto: tuple) -> list:
    """Coordenada da construção -> coordenada local da estrutura (a origem do .mcstructure é o canto mínimo da caixa)."""
    n = len(ponto) // 3
    return [ponto[i] - minimo[i % 3] for i in range(3 * n)]


def geo_existente() -> dict:
    """Lê o GEO que já está no arcade_geo.js (para exportar só uma construção sem perder as outras)."""
    import json
    if not GEO_JS.exists():
        return {}
    txt = GEO_JS.read_text(encoding="utf-8")
    ini = txt.index("Object.freeze(") + len("Object.freeze(")
    fim = txt.rindex(");")
    return json.loads(txt[ini:fim])


def main() -> None:
    """Sem argumentos, exporta tudo. Com nomes (ex.: python exportar.py hunter_lobby), só essas construções (o resto do GEO é mantido)."""
    BP_ESTRUTURAS.mkdir(parents=True, exist_ok=True)
    quais = set(sys.argv[1:])
    geo = geo_existente() if quais else {}
    fabricas = {"portal_arcade": portal.main, "arcade_hub": arcade.main, "skybound_hub": skybound.hub, "ilha_pessoal": skybound.ilha_pessoal, "hunter_lobby": hunter_lobby.main}
    for nome, fabrica in fabricas.items():
        if quais and nome not in quais:
            continue
        cena = fabrica()
        r = cena.construir(SAIDA, renderizar=False)
        minimo, maximo = cena.caixa_limite()
        geo[cena.nome] = {"tamanho": [b - a + 1 for a, b in zip(minimo, maximo)], "ancoras": {k: local(minimo, v) for k, v in ANCORAS[cena.nome].items()}}
        destino = BP_ESTRUTURAS / f"{cena.nome}.mcstructure"
        shutil.copyfile(r["mcstructure"], destino)
        x, y, z = (b - a + 1 for a, b in zip(*cena.caixa_limite()))
        print(f"{cena.nome}: {len(cena.blocos)} blocos, {x}x{y}x{z} -> {destino.name} ({destino.stat().st_size // 1024} KB) {r['avisos']}")

    import json
    linhas = ["// @ts-check", "// GERADO por addon/tools/construcao/projetos/exportar.py: não edite à mão. Tamanho e pontos de referência (locais à estrutura) de cada construção do Arcade, do Skybound e do Hunter.",
              "/** @type {Readonly<Record<string, { tamanho: number[], ancoras: Record<string, number[]> }>>} */", "export const GEO = Object.freeze(" + json.dumps(geo, indent=2) + ");", ""]
    GEO_JS.write_text(chr(10).join(linhas), encoding="utf-8")
    print("geo ->", GEO_JS.name)


if __name__ == "__main__":
    main()