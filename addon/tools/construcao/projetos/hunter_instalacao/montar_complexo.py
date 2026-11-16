"""Exporta os 9 setores (.mcstructure), monta a cena global 81x81, roda o TESTE DE PASSAGEM (BFS de jogador: andar, subir 1, descer até 3, cabeça livre 2)
da chegada das presas até cada terminal, cada saída e o mezanino, e grava âncoras.
Uso: python montar_complexo.py   ->  saida/complexo/*.mcstructure, ancoras.json, relatorio_passagem.txt"""
from __future__ import annotations

import json
import sys
from collections import deque
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from complexo import S, SETORES, FALHAS, construir_tudo  # noqa: E402
from modulos import Cena  # noqa: E402

PASTA = Path(__file__).resolve().parent / "saida" / "complexo"
LIVRE = ("web", "moss_carpet", "light_block", "iron_chain", "air", "stone_button", "carpet")


def livre(b):
    return b is None or any(k in b[0] if isinstance(b, tuple) else k in b for k in LIVRE)


def passagem(g: Cena, inicio, alvos):
    """BFS de jogador. `inicio` e `alvos` = (x, y_pe, z). Devolve {nome: alcançável}."""
    def b(x, y, z):
        return g.pegar(x, y, z)

    def cabe(x, y, z):  # pés em y, cabeça em y+1, apoio em y-1
        return livre(b(x, y, z)) and livre(b(x, y + 1, z)) and not livre(b(x, y - 1, z))
    vistos = {inicio}
    fila = deque([inicio])
    while fila:
        x, y, z = fila.popleft()
        for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, nz = x + dx, z + dz
            for ny in (y, y + 1, y - 1, y - 2, y - 3):
                if (nx, ny, nz) in vistos or not cabe(nx, ny, nz):
                    continue
                if ny > y and not livre(b(x, y + 2, z)):   # cabeça livre para o pulo
                    continue
                if ny < y and not (livre(b(nx, y, nz)) and livre(b(nx, y + 1, nz))):
                    continue
                vistos.add((nx, ny, nz))
                fila.append((nx, ny, nz))
                break
    return {n: (a in vistos) for n, a in alvos.items()}, vistos


def main():
    PASTA.mkdir(parents=True, exist_ok=True)
    tudo = construir_tudo()
    g = Cena("hunter_complexo")
    anc = {"terminais": [], "saidas": {}, "setores": {}}
    for (col, row), (c, oc, terms, saida) in tudo.items():
        nome = SETORES[(col, row)][0]
        c.construir(PASTA, renderizar=False)
        g.copiar(c, col * S, 0, row * S)
        anc["setores"][nome] = {"col": col, "row": row, "origem_local": [col * S, 0, row * S], "tamanho": [S, SETORES[(col, row)][1] + 2, S], "estrutura": f"vulpus:hunter_setor_{nome}"}
        for (x, z, f) in terms:
            anc["terminais"].append({"setor": nome, "console": [col * S + x, 2, row * S + z], "frente": f})
        if saida:
            if saida == "A":
                anc["saidas"]["A"] = {"setor": nome, "centro": [col * S + 13, 1, row * S], "dentro": [col * S + 13, 1, row * S + 3]}
            else:
                anc["saidas"]["B"] = {"setor": nome, "centro": [col * S + 26, 1, row * S + 13], "dentro": [col * S + 24, 1, row * S + 13]}
    anc["spawn_presas"] = [27 + 13, 1, 54 + 13]
    anc["spawn_monstro"] = [27 + 13, 1, 27 + 13]
    # PASSAGEM SEM PULO: em cada porta entre setores (e nas saídas) os 4x3 do vão têm de estar livres, sem degrau (bug real: rodapé na camada de fora)
    def vazio(x, y, z):
        b = g.pegar(x, y, z)
        return b is None or livre(b)
    bloqueios = []
    for row in range(3):
        for col in range(2):
            for x in range(27 * col + 20, 27 * (col + 1) + 7):
                for z in range(27 * row + 11, 27 * row + 15):
                    for y in (1, 2, 3):
                        if not vazio(x, y, z):
                            bloqueios.append(("leste-oeste", x, y, z))
    for col in range(3):
        for row in range(2):
            for z in range(27 * row + 20, 27 * (row + 1) + 7):
                for x in range(27 * col + 11, 27 * col + 15):
                    for y in (1, 2, 3):
                        if not vazio(x, y, z):
                            bloqueios.append(("norte-sul", x, y, z))
    for (x, z) in ((40, 0), (41, 0), (38, 0), (39, 0)):
        for y in (1, 2, 3):
            if g.pegar(x, y, z) is None:
                bloqueios.append(("saidaA sem grade", x, y, z))
    alvos = {"spawn_monstro": tuple(anc["spawn_monstro"]), "mezanino_N": (27 + 6, 6, 27 + 3), "mezanino_S": (27 + 20, 6, 27 + 23)}
    for n, s in anc["saidas"].items():
        alvos[f"saida_{n}"] = tuple(s["dentro"])
    dz = {"sul": 1, "norte": -1}
    for i, t in enumerate(anc["terminais"]):
        x, _, z = t["console"]
        alvos[f"term{i}_{t['setor']}"] = (x, 1, z + dz[t["frente"]])
    res, vistos = passagem(g, tuple(anc["spawn_presas"]), alvos)
    linhas = [f"{n}: {'OK' if v else 'INALCANÇÁVEL'}" for n, v in res.items()]
    linhas.append(f"células alcançadas: {len(vistos)}")
    linhas.append(f"bloqueios nas portas: {bloqueios[:6] or 'nenhum'} ({len(bloqueios)})")
    linhas.append(f"falhas de posicionamento: {FALHAS or 'nenhuma'}")
    (PASTA / "relatorio_passagem.txt").write_text("\n".join(linhas), encoding="utf-8")
    (PASTA / "ancoras.json").write_text(json.dumps(anc, indent=1, ensure_ascii=False), encoding="utf-8")
    print("\n".join(linhas))
    exportar_js(anc)


def exportar_js(anc):
    """Gera vulpus_bp/scripts/sistemas/hunter_instalacao_geo.js (coordenadas LOCAIS da arena 81x81; origem = canto noroeste, y=0 = chão)."""
    dz = {"sul": 1, "norte": -1}
    # console = o atril (y local 2); parado = onde a presa fica; tela = o bloco aceso ATRÁS do console (é ele que muda de cor no progresso)
    postes = [{
        "console": t["console"],
        "parado": [t["console"][0], 0, t["console"][2] + dz[t["frente"]]],
        # faixa = os 3 blocos do alto da tela (y local 3), logo atrás do console: é ela que muda de cor com o progresso
        "faixa": [[t["console"][0] + k, 3, t["console"][2] - dz[t["frente"]]] for k in (-1, 0, 1)],
    } for t in anc["terminais"]]
    a = anc["saidas"]["A"]
    b = anc["saidas"]["B"]
    geo = {
        "lado": 81,
        "setores": [{"nome": n, "estrutura": s["estrutura"], "origem": s["origem_local"], "tamanho": s["tamanho"]} for n, s in anc["setores"].items()],
        "postes": postes,
        "saidaA": {"barras": [[a["centro"][0] - 2 + i, a["centro"][2]] for i in range(4)], "zona": [a["centro"][0] - 4, a["centro"][0] + 4, a["centro"][2] + 2, a["centro"][2] + 9]},
        "saidaB": {"barras": [[b["centro"][0], b["centro"][2] - 2 + i] for i in range(4)], "zona": [b["centro"][0] - 9, b["centro"][0] - 2, b["centro"][2] - 4, b["centro"][2] + 4]},
        "nascimentos": [[27 + 12, 54 + 12], [27 + 14, 54 + 12], [27 + 12, 54 + 14], [27 + 14, 54 + 14], [27 + 13, 54 + 13]],
        "monstro": [27 + 13, 27 + 13],
        "capsulas": [[5, 27 + 13], [21, 27 + 13], [13, 27 + 5], [13, 27 + 21]],
    }
    destino = Path(__file__).resolve().parents[4] / "vulpus_bp" / "scripts" / "sistemas" / "hunter_instalacao_geo.js"
    destino.write_text("// GERADO por tools/construcao/projetos/hunter_instalacao/montar_complexo.py (não editar à mão). Coordenadas LOCAIS da arena 81x81:\n// x,z a partir do canto noroeste, y relativo ao chão. Setores: ver docs/hunter/mapa/03_PLANTA_COORDENADAS.md.\nexport const GEO_INSTALACAO = " + json.dumps(geo, indent=1) + ";\n", encoding="utf-8")
    print("->", destino)


if __name__ == "__main__":
    main()
