"""COMPLEXO "INSTALAÇÃO 7": 9 setores de 27x27 (grade 3x3 = 81x81, a vaga do Hunter). Planta e âncoras em docs/hunter/mapa/03_PLANTA_COORDENADAS.md.
  col->  0 oeste   1 centro   2 leste
  row0 norte:  MAQUINAS(NO) CARGA(N)      ARMAZEM(NE)  <- saída A (norte, no setor CARGA)
  row1 meio :  CRIO(O)      ATRIO(C)      CONTROLE(L)  <- saída B (leste)
  row2 sul  :  LAB(SO)      RECEPCAO(S)   TI(SE)       <- spawn das presas na recepção
Regras: cruz central livre (x e z locais 11..15) em todos; portas 4x3 no centro de cada lado compartilhado; props só nos 4 quadrantes."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from modulos import (Cena, Ocupacao, M, casca, faixa_de_cabos, viga, luminaria, portal, rack, terminal, estante, mesa, caixote,  # noqa: E402
                     barreira, cano_vazando, divisoria, nicho, relevo_externo, pal)

S = 27
FALHAS: list[str] = []
SETORES = {  # (col,row): nome, altura, cor da luz. NORTE EM CIMA; a saída A fica na parede NORTE do setor CARGA (o jogo manda a zona de fuga para o norte)
    (0, 0): ("maquinas", 6, "ambar"), (1, 0): ("carga", 6, "ambar"), (2, 0): ("armazem", 6, "ambar"),
    (0, 1): ("crio", 6, "vermelha"), (1, 1): ("atrio", 9, "ciano"), (2, 1): ("controle", 5, "ciano"),
    (0, 2): ("lab", 5, "ciano"), (1, 2): ("recepcao", 5, "ciano"), (2, 2): ("ti", 5, "ciano"),
}


def tanque(c, oc, x, z, vidro="light_blue_stained_glass"):
    """Tanque/pod 2x2x4: base e topo de ferro, vidro nos 2 do meio, luz no fundo (pod criogênico quando o vidro é vermelho)."""
    if not oc.reservar(f"tanque{x},{z}", [(x, z), (x + 1, z), (x, z + 1), (x + 1, z + 1)]):
        return False
    for dx in (0, 1):
        for dz in (0, 1):
            c.ponto(x + dx, 1, z + dz, M + "iron_block")
            c.ponto(x + dx, 2, z + dz, M + ("sea_lantern" if dx == 0 and dz == 0 else vidro))
            c.ponto(x + dx, 3, z + dz, M + vidro)
            c.ponto(x + dx, 4, z + dz, M + "iron_block")
    return True


def gerador(c, oc, x, z, h):
    """Gerador 3x2x3 (ferro, fornalha no meio, cano de cobre até o teto num canto, luz âmbar na tampa)."""
    cels = [(x + i, z + j) for i in range(3) for j in range(2)]
    if not oc.reservar(f"gerador{x},{z}", cels):
        return False
    for (px, pz) in cels:
        c.ponto(px, 1, pz, M + "iron_block")
        c.ponto(px, 2, pz, (M + "blast_furnace", {"minecraft:cardinal_direction": "south"}) if (px == x + 1 and pz == z + 1) else M + "iron_block")
        c.ponto(px, 3, pz, M + "polished_deepslate")
    c.ponto(x + 1, 4, z, M + "shroomlight")
    for y in range(4, h + 1):
        c.ponto(x, y, z, M + "weathered_copper")
    return True


# identidade por setor: (paredes, piso, faixa de cor a y=4 nas paredes interiores). Cada setor se reconhece pela cor da faixa e pelo piso.
IDENT = {
    "lab": ([("quartz_block", 4), ("smooth_stone", 2), ("light_gray_concrete", 1)], [("polished_diorite", 3), ("smooth_stone", 3), ("quartz_block", 1)], "cyan_concrete"),
    "ti": ([("gray_concrete", 4), ("polished_andesite", 2), ("light_gray_concrete", 1)], [("deepslate_tiles", 4), ("polished_blackstone", 3), ("blackstone", 1)], "blue_concrete"),
    "crio": ([("light_gray_concrete", 6), ("white_concrete", 2), ("smooth_stone", 1)], [("polished_blackstone", 4), ("deepslate_tiles", 2), ("smooth_stone", 1)], "red_concrete"),
    "controle": ([("polished_andesite", 4), ("light_gray_concrete", 2), ("stone_bricks", 1)], [("polished_andesite", 3), ("smooth_stone", 2), ("deepslate_tiles", 2)], "lime_concrete"),
    "maquinas": ([("gray_concrete", 6), ("stone_bricks", 2), ("cracked_stone_bricks", 1)], [("blackstone", 3), ("deepslate_bricks", 3), ("cracked_deepslate_bricks", 1)], "orange_concrete"),
    "carga": ([("light_gray_concrete", 4), ("stone_bricks", 2), ("polished_andesite", 1)], [("smooth_stone", 4), ("stone_bricks", 2), ("gray_concrete", 1)], "yellow_concrete"),
    "armazem": ([("stone_bricks", 4), ("mossy_stone_bricks", 2), ("polished_andesite", 1)], [("polished_andesite", 3), ("stone_bricks", 3), ("mossy_stone_bricks", 1)], "brown_concrete"),
    "recepcao": ([("white_concrete", 6), ("light_gray_concrete", 2), ("smooth_stone", 1)], [("polished_diorite", 3), ("smooth_stone", 3), ("polished_andesite", 1)], "light_blue_concrete"),
    "atrio": ([("polished_andesite", 6), ("light_gray_concrete", 2), ("stone_bricks", 1)], [("polished_andesite", 3), ("deepslate_tiles", 3), ("smooth_stone", 2)], "cyan_concrete"),
}
PAREDE_BASE = {"light_gray_concrete", "polished_andesite", "stone_bricks", "gray_concrete"}
PISO_BASE = {"deepslate_tiles", "blackstone", "polished_blackstone", "deepslate_bricks", "polished_andesite", "stone_bricks", "smooth_stone"}


def _n(b):
    return (b if isinstance(b, str) else b[0]).replace("minecraft:", "")


def identidade(c, nome, h):
    """Repinta o interior: paredes do setor (y>=3), piso e uma faixa de cor a y=4 (só onde há parede; portas e molduras não mudam)."""
    paredes, piso, faixa = IDENT[nome]
    pp, pf = pal(paredes, 61 + len(nome)), pal(piso, 71 + len(nome))
    for x in range(2, 25):
        for z in range(2, 25):
            b = c.pegar(x, 0, z)
            if b is not None and _n(b) in PISO_BASE:
                c.ponto(x, 0, z, pf)
    for t in range(1, 26):
        for (x, z) in ((t, 1), (t, 25), (1, t), (25, t)):
            for y in range(3, h):
                b = c.pegar(x, y, z)
                if b is not None and _n(b) in PAREDE_BASE:
                    c.ponto(x, y, z, M + faixa if y == 4 else pp)


def montar(col, row, regs):
    nome, h, cor = SETORES[(col, row)]
    c = Cena(f"hunter_setor_{nome}", semente=100 + col * 3 + row)
    oc = Ocupacao(S, S)
    oc.reservar("cruz", [(x, z) for x in range(2, 25) for z in range(11, 16)] + [(x, z) for x in range(11, 16) for z in range(2, 25)])
    casca(c, 0, 0, S - 1, S - 1, h)
    vaos = []
    saida = None
    if col > 0:
        portal(c, "z", 0, 11, 4); vaos.append((0, 10, 1, 15))
    if col < 2:
        portal(c, "z", S - 2, 11, 4); vaos.append((S - 2, 10, S - 1, 15))
    if row > 0:
        portal(c, "x", 11, 0, 4); vaos.append((10, 0, 15, 1))
    if row < 2:
        portal(c, "x", 11, S - 2, 4); vaos.append((10, S - 2, 15, S - 1))
    if (col, row) == (1, 0):      # saída A (norte): abertura 4x3 em z=0..1 fechada por grade (camada de fora) até o script abrir
        portal(c, "x", 11, 0, 4); vaos.append((10, 0, 15, 1)); saida = "A"
        for x in range(11, 15):
            for y in range(1, 4):
                c.ponto(x, y, 0, M + "iron_bars")
    if (col, row) == (2, 1):      # saída B (leste)
        portal(c, "z", S - 2, 11, 4); vaos.append((S - 2, 10, S - 1, 15)); saida = "B"
        for z in range(11, 15):
            for y in range(1, 4):
                c.ponto(S - 1, y, z, M + "iron_bars")
    relevo_externo(c, 0, 0, S - 1, S - 1, h, vaos_livres=tuple(vaos))
    identidade(c, nome, h)
    # ambientes menores: o setor deixa de ser um salão único (esconderijo, quebra de linha de visão e cara de lugar construído)
    # cada quadrante vira uma SALA com porta própria: as linhas ficam na borda do quadrante (onde não há mobiliário),
    # duas inteiras (fecham a vista) e duas de meia altura (cobertura de pulo). Juntas tiram o ar de "salão único".
    if nome != "atrio":   # o átrio é o salão aberto de 2 níveis: picá-lo cortaria a passarela do mezanino
        divisoria(c, oc, "z", 10, 2, 10, h, vao_em=5)              # noroeste: parede inteira com porta
        divisoria(c, oc, "x", 10, 16, 24, h, vao_em=19, meia=True)   # nordeste: anteparo baixo
        divisoria(c, oc, "x", 16, 2, 10, h, vao_em=5, meia=True)     # sudoeste: anteparo baixo
        divisoria(c, oc, "z", 16, 16, 24, h, vao_em=19)              # sudeste: parede inteira com porta
    corNicho = IDENT[nome][2].replace("_concrete", "")
    for (nx, nz) in ((1, 5), (1, 21), (25, 5), (25, 21)):        # nichos de cor na parede: dizem em que setor você está
        nicho(c, nx, nz, h, corNicho)
    for x in (6, 13, 20):
        viga(c, "z", x, 2, S - 3, h)
    for k, (x, z) in enumerate(((6, 5), (20, 5), (6, 19), (20, 19))):
        luminaria(c, x, z, h + 1, 3, "z", cor, apagada=(k == 2))
    luminaria(c, 14, 3, h + 1, 3, "z", cor); luminaria(c, 14, 21, h + 1, 3, "z", cor)
    luminaria(c, 3, 14, h + 1, 3, "x", cor); luminaria(c, 21, 14, h + 1, 3, "x", cor)
    for z in (11, 15):                                  # faixas amarelas tracejadas nas bordas da cruz
        for x in range(2, 25):
            if x % 4 in (0, 1):
                c.ponto(x, 0, z, M + "yellow_concrete")
    for x in (11, 15):
        for z in range(2, 25):
            if z % 4 in (0, 1) and not (11 <= z <= 15):
                c.ponto(x, 0, z, M + "yellow_concrete")
    junta = 8 + 2 * (col + row)
    for x in range(3, 24):                              # cano de cobre no teto com uma junta que escorre (corrente contínua até 2 abaixo)
        c.ponto(x, h, 3, M + ("oxidized_copper" if x == junta else "weathered_copper"))
    for y in (h - 1, h - 2):
        c.ponto(junta, y, 3, (M + "iron_chain", {"pillar_axis": "y"}))
    for (x, z) in ((junta, 4), (junta + 1, 5), (junta - 1, 5)):
        c.ponto(x, 0, z, pal([("moss_block", 4), ("mossy_stone_bricks", 2)], x + z))
    terminais = []

    def T(x, z, f):
        if terminal(c, oc, x, z, f):
            terminais.append((x, z, f))
        else:
            FALHAS.append(f"{nome}: terminal {x},{z}")

    def ok(r, desc):
        if not r:
            FALHAS.append(f"{nome}: {desc}")
    regs(c, oc, h, T, ok)
    return c, oc, terminais, saida


# ------------------------------------------------------------------ conteúdo de cada setor
def r_ti(c, oc, h, T, ok):
    for x in (3, 4, 7, 8, 17, 18, 21, 22):
        ok(rack(c, oc, x, 2), f"rack {x}")
    faixa_de_cabos(c, 3, 23, 2, h - 1)
    T(6, 7, "sul"); T(20, 7, "sul"); T(6, 20, "norte"); T(20, 20, "norte")
    ok(caixote(c, oc, 9, 9, 1, 1), "cx"); ok(barreira(c, oc, 17, 9, "x"), "b"); ok(caixote(c, oc, 21, 23, 1, 2), "cx2")


def r_lab(c, oc, h, T, ok):
    ok(tanque(c, oc, 2, 3), "t1"); ok(tanque(c, oc, 5, 3), "t2"); ok(tanque(c, oc, 8, 3, "cyan_stained_glass"), "t3")
    ok(mesa(c, oc, 17, 3, "x"), "m1"); ok(mesa(c, oc, 17, 6, "x"), "m2"); ok(estante(c, oc, 22, 6, "z"), "e1")
    T(6, 20, "norte"); T(20, 20, "norte"); ok(mesa(c, oc, 17, 17, "x"), "m3"); ok(caixote(c, oc, 3, 17, 1, 1), "cx")
    ok(estante(c, oc, 3, 23, "x"), "e2")


def r_recepcao(c, oc, h, T, ok):
    ok(mesa(c, oc, 3, 3, "x"), "b1"); ok(mesa(c, oc, 3, 5, "x"), "b2"); ok(mesa(c, oc, 21, 3, "z"), "b3")
    ok(estante(c, oc, 17, 2, "x"), "e1"); ok(caixote(c, oc, 3, 8, 1, 1), "cx"); ok(barreira(c, oc, 3, 20, "x"), "ba")
    ok(estante(c, oc, 3, 23, "x"), "e2"); ok(caixote(c, oc, 22, 22, 2, 1), "cx2"); ok(barreira(c, oc, 17, 21, "x"), "bb")
    for x in range(11, 16):               # pad de chegada das presas
        for z in range(11, 16):
            c.ponto(x, 0, z, M + ("yellow_concrete" if x in (11, 15) and z in (11, 15) else "light_gray_concrete"))


def r_crio(c, oc, h, T, ok):
    for (qx, qz) in ((2, 3), (17, 3), (2, 17), (17, 17)):
        for i in range(3):
            for j in range(2):
                ok(tanque(c, oc, qx + 3 * i, qz + 4 * j, "red_stained_glass" if (i + j) % 2 == 0 else "light_blue_stained_glass"), f"pod {qx},{qz},{i},{j}")


def r_atrio(c, oc, h, T, ok):
    # pilares altos (quebram a visão) fora da cruz + mezanino em anel (piso em y=5) com grade, apoios e 2 escadas de 3 de largura
    for (x, z) in ((8, 8), (17, 8), (8, 17), (17, 17)):
        for y in range(1, h + 1):
            for dx in (0, 1):
                for dz in (0, 1):
                    c.ponto(x + dx, y, z + dz, pal([("polished_deepslate", 5), ("smooth_basalt", 3), ("iron_block", 1)], x + y + dz))
    for x in range(2, 25):
        for z in range(2, 25):
            if x <= 4 or x >= 22 or z <= 4 or z >= 22:
                c.ponto(x, 5, z, pal([("smooth_stone", 3), ("polished_andesite", 2), ("stone_bricks", 1)], x * 5 + z))
    for k in (8, 17):
        for y in range(1, 5):
            for (x, z) in ((k, 4), (k, 22), (4, k), (22, k)):
                c.ponto(x, y, z, M + "iron_block")
    gaps = {(x, 4) for x in (5, 6, 7)} | {(x, 22) for x in (19, 20, 21)}
    for t in range(4, 23):
        for (x, z) in ((t, 4), (t, 22), (4, t), (22, t)):
            if (x, z) not in gaps:
                for y in (6, 7):
                    c.ponto(x, y, z, M + "iron_bars")
    for x in (5, 6, 7):
        c.escada_reta(x, 1, 9, 5, 0, -1, "minecraft:stone_brick_stairs", enchimento=M + "stone_bricks")
    for x in (19, 20, 21):
        c.escada_reta(x, 1, 17, 5, 0, 1, "minecraft:stone_brick_stairs", enchimento=M + "stone_bricks")
    for (x, z) in ((6, 3), (20, 23), (3, 9), (23, 18)):
        c.ponto(x, 5, z, M + "sea_lantern")
        for y in range(1, 5):                           # poste de apoio sob a luz do piso do mezanino
            c.ponto(x, y, z, M + "iron_block")
    for x in range(11, 16):
        for z in range(11, 16):
            if (x + z) % 2 == 0 and max(abs(x - 13), abs(z - 13)) <= 2:
                c.ponto(x, 0, z, M + "cyan_concrete")


def r_controle(c, oc, h, T, ok):
    T(6, 7, "sul"); T(20, 7, "sul"); ok(mesa(c, oc, 3, 19, "x"), "m1"); ok(mesa(c, oc, 3, 22, "x"), "m2")
    ok(estante(c, oc, 22, 18, "z"), "e1"); ok(caixote(c, oc, 17, 20, 2, 1), "cx"); ok(barreira(c, oc, 17, 9, "x"), "b")


def r_maquinas(c, oc, h, T, ok):
    for (x, z) in ((3, 3), (7, 3), (17, 3), (21, 3), (17, 19), (21, 19)):
        ok(gerador(c, oc, x, z, h), f"ger {x},{z}")
    T(6, 22, "norte"); ok(caixote(c, oc, 3, 17, 2, 1), "cx"); ok(barreira(c, oc, 3, 8, "x"), "b")


def r_carga(c, oc, h, T, ok):
    ok(caixote(c, oc, 3, 3, 2, 2), "1"); ok(caixote(c, oc, 6, 3, 2, 1), "2"); ok(caixote(c, oc, 9, 8, 1, 2), "3")
    ok(caixote(c, oc, 17, 3, 2, 2), "4"); ok(caixote(c, oc, 21, 6, 2, 1), "5"); ok(barreira(c, oc, 17, 8, "x"), "b1")
    ok(caixote(c, oc, 3, 17, 3, 2), "6"); ok(caixote(c, oc, 3, 21, 2, 1), "7"); ok(barreira(c, oc, 17, 22, "x"), "b2"); ok(caixote(c, oc, 21, 18, 2, 2), "8")


def r_armazem(c, oc, h, T, ok):
    for (x, z) in ((3, 3), (3, 6), (7, 3), (7, 6), (17, 3), (17, 6), (21, 3), (21, 6), (3, 17), (3, 20), (7, 17), (17, 20), (21, 20)):
        ok(estante(c, oc, x, z, "z"), f"est {x},{z}")
    T(20, 23, "norte"); ok(caixote(c, oc, 8, 9, 1, 1), "cx"); ok(caixote(c, oc, 22, 9, 1, 1), "cx2")


REGS = {"ti": r_ti, "lab": r_lab, "recepcao": r_recepcao, "crio": r_crio, "atrio": r_atrio, "controle": r_controle,
        "maquinas": r_maquinas, "carga": r_carga, "armazem": r_armazem}


def construir_tudo():
    return {k: montar(k[0], k[1], REGS[v[0]]) for k, v in SETORES.items()}


if __name__ == "__main__":
    from construcao.auditoria_geral import auditar, relatorio
    tudo = construir_tudo()
    for (col, row), (c, oc, terms, saida) in tudo.items():
        print(SETORES[(col, row)][0], "blocos", len(c.blocos), "| validar:", c.validar() or "ok", "| conflitos:", oc.conflitos or "ok")
        print("  ", relatorio(auditar(c)).splitlines()[-1])
    print("FALHAS DE POSICIONAMENTO:", FALHAS or "(nenhuma)")
