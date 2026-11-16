"""PROTÓTIPO: Sala de Computadores A (setor TI do Hunter). Veja `docs/hunter/mapa/02_IDENTIDADE_E_PLANTA.md`, seção 5.

PLANTA (blocos; caixa 23 x 7 x 17, interior 19 x 13 x 5):
  Casca: x 0..22, z 0..16, paredes de 2 (fachada de tijolo fora, painel de concreto dentro), teto técnico em y=6, pilar 2x2 em cada canto.
  Entradas: oeste (z 7..10, 4 de largura) e sul (x 16..19, 4 de largura): em paredes diferentes, o objetivo fica longe das duas.
  Norte: 4 grupos de racks (x 4-5, 8-9, 12-13, 16-17) com bandeja de cabos no alto. Leste: janela de observação (z 6..9) e uma mesa de trabalho.
  Centro: 4 ESTAÇÕES DE COMPUTADOR (objetivos) em duas fileiras (z=5 virada para o sul, z=11 virada para o norte) com um corredor central de 5 de largura
  (z 6..10) cortado por uma barreira listrada e um caixote: duas pistas de 2 para a perseguição.
  Luz de função: ciano (sea_lantern) em barras, 1 barra falhando; vermelho só nos sinais das portas (saída ainda fechada).
  Decadência com causa: cano de cobre oxidado no teto com uma junta que vaza -> filete de corrente, musgo e rachaduras embaixo, teia nos cantos de cima.
Âncoras para o script (coordenadas locais): terminais, entradas e spawns de teste em ANCORAS.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from modulos import (Cena, Ocupacao, M, retangulo, casca, faixa_de_cabos, viga, pilastra, luminaria, portal, janela_observacao,  # noqa: E402
                     rack, terminal, estante, mesa, caixote, barreira, cano_vazando, relevo_externo, PISO, pal)

W, D, H = 23, 17, 5
ANCORAS = {
    "terminais": [(6, 2, 5), (14, 2, 5), (6, 2, 11), (14, 2, 11)],   # célula do console (lectern), y=2
    "entrada_oeste": (1, 1, 8),
    "entrada_sul": (17, 1, 15),
    "spawn_teste": (3, 1, 8),
}


def construir() -> tuple[Cena, Ocupacao]:
    c = Cena("hunter_sala_computadores_a", semente=21)
    oc = Ocupacao(W, D)
    oc.reservar("casca", [(x, z) for x in range(W) for z in range(D) if x < 2 or x >= W - 2 or z < 2 or z >= D - 2])

    # 1) estrutura
    casca(c, 0, 0, W - 1, D - 1, H)
    for x in (4, 9, 14, 19):                                  # vigas do teto (a cada 5)
        viga(c, "z", x, 2, D - 3, H)
    for (x, z) in ((5, D - 3), (10, D - 3), (2, 4), (2, D - 5), (W - 3, 4), (W - 3, D - 5)):   # pilastras de ritmo
        pilastra(c, x, z, 1, H - 1)
        oc.reservar(f"pilastra{x},{z}", [(x, z)])

    relevo_externo(c, 0, 0, W - 1, D - 1, H, vaos_livres=((0, 6, 1, 11), (16, D - 2, 19, D - 1), (W - 2, 5, W - 1, 10)))

    # 2) aberturas
    portal(c, "z", 0, 7, largura=4)                           # oeste
    portal(c, "x", 16, D - 2, largura=4)                      # sul
    janela_observacao(c, "z", W - 2, 6, largura=4, y=2, altura=2)
    oc.reservar("passagem_oeste", retangulo(2, 7, 4, 10), "anel")   # a passagem das portas fica livre (anel)
    oc.reservar("passagem_sul", retangulo(16, D - 5, 19, D - 3), "anel")

    # 3) equipamentos (racks com bandeja de cabos) e objetivos
    for x in (4, 5, 8, 9, 12, 13, 16, 17):
        rack(c, oc, x, 2)
    faixa_de_cabos(c, 3, 19, 2, H - 1)
    for x in (5, 13):                                          # luzes de status nos racks (função: tecnologia = ciano)
        c.ponto(x, 3, 2, M + "sea_lantern")
    for (x, z, f) in ((6, 5, "sul"), (14, 5, "sul"), (6, 11, "norte"), (14, 11, "norte")):
        terminal(c, oc, x, z, f)

    # 4) mobiliário e cobertura baixa
    mesa(c, oc, W - 4, 3, "z")
    estante(c, oc, 3, 11, "z")
    estante(c, oc, 3, 3, "z")
    barreira(c, oc, 9, 8, "x")
    caixote(c, oc, 14, 8, 2, 1)
    caixote(c, oc, 5, 13, 1, 2)

    # 5) iluminação: barras de ciano entre as vigas, uma falhando (as barras dão luz acima de 8 no piso)
    for x in (6, 11, 16):
        for z in (3, 9):
            luminaria(c, x, z, H + 1, 3, "z", "ciano", apagada=(x == 11 and z == 9))
    c.ponto(11, 1, 13, M + "sea_lantern")                      # a luminária que caiu (luz no chão, com os cacos de vidro)
    c.ponto(10, 1, 13, M + "cyan_stained_glass_pane")
    c.ponto(12, 1, 14, M + "gray_stained_glass_pane")

    # 6) decadência com causa (cano que vaza) e sinalização de piso
    cano_vazando(c, 3, W - 4, D - 4, H, 12)
    for (x, z) in ((11, D - 4), (12, D - 4), (13, D - 4), (12, D - 5), (11, D - 5), (13, D - 3)):
        c.ponto(x, 0, z, pal([("moss_block", 4), ("mossy_stone_bricks", 2), ("cracked_stone_bricks", 1)], x * 3 + z))
    for (x, z) in ((12, D - 4), (13, D - 5)):
        c.ponto(x, 1, z, M + "moss_carpet")
    for z in (6, 10):                                          # faixas amarelas tracejadas nas bordas do corredor central
        for x in range(3, W - 3):
            if x % 4 in (0, 1) and c.pegar(x, 1, z) is None:
                c.ponto(x, 0, z, M + "yellow_concrete")
    c.ponto(3, H, 3, M + "web")
    c.ponto(W - 4, H, 3, M + "web")
    c.ponto(3, H, D - 4, M + "web")
    return c, oc


if __name__ == "__main__":
    from construcao.auditoria_geral import auditar, relatorio  # noqa: E402

    cena, ocupacao = construir()
    print("blocos:", len(cena.blocos), "| caixa:", cena.caixa_limite())
    print("avisos da Cena.validar():", *(cena.validar() or ["(nenhum)"]), sep="\n  ")
    print("conflitos de ocupação:", ocupacao.conflitos or "(nenhum)")
    print(relatorio(auditar(cena)))
