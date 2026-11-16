"""MÓDULO: Corredor técnico (anel de circulação do Hunter). Caixa 22 x 7 x 8, interior 18 x 4 (largura) x 5 (altura).
Eixo x (leste-oeste). Portas nas duas pontas (4 de largura, alinhadas com as portas das salas), uma porta lateral norte (sala) e uma sul (sala),
um pilar-ilha no meio (quebra a linha de visão; sobra 1 de um lado e 2 do outro), barras de luz branco-frio com uma falhando, tubo de cobre no teto, faixa amarela no piso.
Cada passagem fica com anel livre (E-43); nada de adereço na faixa de circulação."""
from __future__ import annotations
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from modulos import (Cena, Ocupacao, M, retangulo, casca, viga, luminaria, portal, caixote, relevo_externo, pal)  # noqa: E402

W, D, H = 22, 8, 5


def construir() -> tuple[Cena, Ocupacao]:
    c = Cena("hunter_corredor_tecnico", semente=33)
    oc = Ocupacao(W, D)
    casca(c, 0, 0, W - 1, D - 1, H)
    relevo_externo(c, 0, 0, W - 1, D - 1, H, vaos_livres=((0, 2, 1, 5), (W - 2, 2, W - 1, 5), (8, 0, 11, 1), (8, D - 2, 11, D - 1)))
    portal(c, "z", 0, 2, largura=4)            # oeste
    portal(c, "z", W - 2, 2, largura=4)        # leste
    portal(c, "x", 8, 0, largura=4)            # norte (para uma sala)
    portal(c, "x", 12, D - 2, largura=4)       # sul (para outra sala, em x diferente: não é um beco reto)
    for x in (5, 10, 15):                       # vigas
        viga(c, "z", x, 2, D - 3, H)
    # pilar-ilha central (2x1) que parte a linha de visão; sobra 1 de um lado e 2 do outro
    for y in range(1, H + 1):
        for (x, z) in ((10, 3), (11, 3)):
            c.ponto(x, y, z, pal([("polished_deepslate", 4), ("iron_block", 1)], x + z + y))
    oc.reservar("pilar", retangulo(10, 3, 11, 3))
    # luz branco-frio (difusor) a cada 5, uma falhando
    for x in (3, 8, 13, 18):
        luminaria(c, x, 2, H + 1, 1, "z", "ciano", apagada=(x == 13))
        luminaria(c, x, 5, H + 1, 1, "z", "ciano")
    # tubo de cobre no teto ao longo do corredor, com uma junta que escorre
    for x in range(3, W - 3):
        c.ponto(x, H, 2, M + ("weathered_copper" if x % 5 else "oxidized_copper"))
    for (x, z) in ((14, 3), (15, 3), (14, 4)):
        c.ponto(x, 0, z, M + "moss_block")
    # faixas amarelas tracejadas
    for z in (2, 5):
        for x in range(3, W - 3):
            if x % 4 in (0, 1) and (x, z) not in ((10, 3), (11, 3)):
                c.ponto(x, 0, z, M + "yellow_concrete")
    caixote(c, oc, 3, 5, 1, 1)                  # cobertura baixa (pulável) junto à parede sul, longe das portas
    return c, oc


if __name__ == "__main__":
    from construcao.auditoria_geral import auditar, relatorio
    cena, ocupacao = construir()
    print("blocos:", len(cena.blocos), "| caixa:", cena.caixa_limite())
    print("avisos:", *(cena.validar() or ["(nenhum)"]), sep="\n  ")
    print("conflitos:", ocupacao.conflitos or "(nenhum)")
    print(relatorio(auditar(cena)))
