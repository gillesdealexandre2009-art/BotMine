"""Reconstrói as estruturas a partir da oficina reformada pelo dono (log do servidor gerado por sistemas/exportar_dev.js).

Uso: python importar_oficina.py <pasta com exp_<nome>.txt>
Para cada estrutura: lê o log, recorta a caixa justa dos blocos, gera o .mcstructure no BP e recalcula os pontos de referência (âncoras):
o que dá para achar pelo conteúdo (máquinas, véus de vidro, píer) é achado; o resto (chegadas) é deslocado junto com a nova origem.
"""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from construcao.cena import Cena  # noqa: E402,F401

import arcade  # noqa: E402
import portal  # noqa: E402
import skybound  # noqa: E402

BP_ESTRUTURAS = Path(__file__).resolve().parents[3] / "vulpus_bp" / "structures" / "vulpus"
GEO_JS = Path(__file__).resolve().parents[3] / "vulpus_bp" / "scripts" / "sistemas" / "arcade_geo.js"
SAIDA = Path(__file__).resolve().parents[1] / ".saida"

# origem da estrutura ORIGINAL na oficina (para deslocar as âncoras antigas) e âncoras antigas (locais ao canto antigo)
ORIGEM_OFICINA = {"portal_arcade": (200, 100, 0), "ilha_pessoal": (260, 100, 0), "skybound_hub": (330, 100, 0), "arcade_hub": (430, 100, 0)}


def geo_antigo() -> dict:
    """Âncoras da versão anterior (locais ao canto antigo), lidas do arcade_geo.js atual."""
    import re
    txt = GEO_JS.read_text(encoding="utf-8")
    return json.loads(re.search(r"Object\.freeze\((\{.*\})\);", txt, re.S).group(1))


def ler(arq: Path) -> tuple[tuple, list, list]:
    cab, runs, paleta = None, {}, {}
    for linha in arq.read_text(encoding="utf-8").splitlines():
        partes = linha.split("|", 3)
        if len(partes) < 4:
            continue
        _, nome, tipo, resto = partes
        if tipo == "H":
            cab = tuple(int(v) for v in resto.split("|"))
        elif tipo == "R":
            i, dados = resto.split("|", 1)
            runs[int(i)] = dados
        elif tipo == "P":
            i, js = resto.split("|", 1)
            for k, v in enumerate(json.loads(js)):
                paleta[int(i) + k] = v
    sequencia = []
    for i in sorted(runs):
        for par in runs[i].split(";"):
            if par:
                idx, cont = par.split(":")
                sequencia.append((int(idx), int(cont)))
    return cab, sequencia, [paleta[i] for i in sorted(paleta)]


def para_cena(nome: str, cab: tuple, sequencia: list, paleta: list) -> Cena:
    x0, y0, z0, sx, sy, sz = cab
    tipos = []
    for item in paleta:
        t, estados = item.split("|", 1)
        tipos.append((t, json.loads(estados)))
    c = Cena(nome)
    pos = 0
    for idx, cont in sequencia:
        for _ in range(cont):
            if idx >= 0:
                t, estados = tipos[idx]
                if t != "minecraft:air":
                    x, resto = divmod(pos, sy * sz)
                    y, z = divmod(resto, sz)
                    c.blocos[(x0 + x, y0 + y, z0 + z)] = (t, estados) if estados else t
            pos += 1
    return c


def caixa_de(c: Cena, filtro) -> list | None:
    pts = [p for p, b in c.blocos.items() if filtro(b if isinstance(b, str) else b[0])]
    if not pts:
        return None
    xs, ys, zs = zip(*pts)
    return [min(xs), min(ys), min(zs), max(xs), max(ys), max(zs)]


def main(pasta: Path) -> None:
    geo = {}
    antigo = geo_antigo()
    for nome in ("portal_arcade", "ilha_pessoal", "skybound_hub", "arcade_hub"):
        cab, seq, pal = ler(pasta / f"exp_{nome}.txt")
        c = para_cena(nome, cab, seq, pal)
        minimo, maximo = c.caixa_limite()
        print(f"{nome}: {len(c.blocos)} blocos, caixa {minimo} -> {maximo}")
        r = c.construir(SAIDA, renderizar=False)
        destino = BP_ESTRUTURAS / f"{nome}.mcstructure"
        shutil.copyfile(r["mcstructure"], destino)
        o = ORIGEM_OFICINA[nome]
        delta = [o[i] - minimo[i] for i in range(3)]  # coordenada local nova = local antiga + delta
        anc = {}
        # o canto antigo em coordenadas do mundo é a origem da oficina; delta leva o antigo local para o novo local
        for k, v in antigo[nome]["ancoras"].items():
            anc[k] = [v[i] + delta[i % 3] for i in range(len(v))]
        # âncoras que dá para achar pelo conteúdo
        def local(box):
            for a_, b_ in ((0, 3), (2, 5)):  # véu de 1 bloco de espessura: a região do gatilho precisa de uns 3 para a pessoa não atravessar sem pegar
                if box[a_] == box[b_]:
                    box[a_] -= 1
                    box[b_] += 1
            return [box[0] - minimo[0], box[1] - minimo[1], box[2] - minimo[2], box[3] - minimo[0], box[4] - minimo[1], box[5] - minimo[2]]
        if nome == "portal_arcade":
            b = caixa_de(c, lambda t: t == "minecraft:purple_stained_glass")
            if b:
                anc["veu"] = local(b)
        elif nome == "arcade_hub":
            for tema in ("skybound", "backrooms", "hunter"):
                b = caixa_de(c, lambda t, tema=tema: t == f"vulpus:maquina_{tema}_baixo")
                if b:
                    anc[f"maquina_{tema}"] = [b[0] - minimo[0], b[1] - minimo[1], b[2] - minimo[2]]
            b = caixa_de(c, lambda t: t == "minecraft:purple_stained_glass")
            if b:
                anc["saida"] = local(b)
        elif nome == "skybound_hub":
            for chave, vidro in (("arco_ilha", "pink"), ("arco_publicas", "light_blue"), ("arco_visitas", "yellow"), ("arco_arcade", "purple")):
                b = caixa_de(c, lambda t, vidro=vidro: t == f"minecraft:{vidro}_stained_glass")
                if b:
                    anc[chave] = local(b)
        print("  âncoras:", json.dumps(anc))
        geo[nome] = {"tamanho": [b - a + 1 for a, b in zip(minimo, maximo)], "ancoras": anc}
    linhas = ["// @ts-check", "// GERADO por addon/tools/construcao/projetos/importar_oficina.py (a partir da oficina reformada): não edite à mão. Tamanho e pontos de referência (locais à estrutura) de cada construção do Arcade e do Skybound.", "",
              "/** @type {Readonly<Record<string, { tamanho: number[], ancoras: Record<string, number[]> }>>} */", "export const GEO = Object.freeze(" + json.dumps(geo, indent=2) + ");", ""]
    GEO_JS.write_text(chr(10).join(linhas), encoding="utf-8")
    print("geo ->", GEO_JS)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
