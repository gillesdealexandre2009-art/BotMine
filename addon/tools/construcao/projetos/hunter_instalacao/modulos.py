"""Biblioteca de módulos da instalação do Hunter (Fase C). Cada função carimba um módulo numa `Cena` em coordenadas ABSOLUTAS (x leste, y cima, z sul)
e reserva a pegada no registro de ocupação (`Ocupacao`): nada nasce sobre outro objeto (E-16). Dimensões e restrições estão em cada docstring.

Biblioteca de construção: a do repositório Build Skill Minecraft (pasta `ferramentas`), importada ANTES de qualquer outro pacote `construcao`
(o BotVulpus tem um pacote com o mesmo nome). O caminho vem de `BUILDSKILL_DIR` ou da cópia local em `Projetos/Buildskillminecraft/ferramentas`.

Convenção de direção ("frente" do módulo = para onde o jogador o USA): "sul", "norte", "leste" ou "oeste".
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

_BS = Path(os.environ.get("BUILDSKILL_DIR") or Path(__file__).resolve().parents[6] / "Buildskillminecraft" / "ferramentas")
if not (_BS / "construcao" / "cena.py").exists():
    raise SystemExit(f"Biblioteca Build Skill Minecraft não encontrada em {_BS}. Defina BUILDSKILL_DIR com o caminho da pasta `ferramentas`.")
sys.path.insert(0, str(_BS))

from construcao.cena import Cena, Paleta  # noqa: E402,F401
from construcao.registro import Ocupacao, retangulo  # noqa: E402,F401

M = "minecraft:"
DIR = {"sul": "south", "norte": "north", "leste": "east", "oeste": "west"}
TRAP = {"sul": 2, "norte": 3, "leste": 0, "oeste": 1}  # `direction` do alçapão (lado em que ele fica preso)
LUZ = lambda n: M + f"light_block_{n}"  # noqa: E731  (luz escondida: o ID é light_block_<n>)


def pal(itens, semente=1):
    return Paleta([(M + n if ":" not in n else n, p) for n, p in itens], semente)


# ---------------------------------------------------------------- paletas da instalação (60-30-10, ver docs/hunter/mapa/02_IDENTIDADE_E_PLANTA.md)
PISO = pal([("deepslate_tiles", 3), ("polished_andesite", 3), ("stone_bricks", 2), ("smooth_stone", 2), ("polished_blackstone", 1)], 11)
PAREDE = pal([("light_gray_concrete", 5), ("polished_andesite", 3), ("stone_bricks", 1.5), ("gray_concrete", 1)], 12)
ZOCALO = pal([("stone_bricks", 4), ("cracked_stone_bricks", 2), ("polished_andesite", 1)], 13)
FACHADA = pal([("stone_bricks", 4), ("light_gray_concrete", 3), ("polished_andesite", 2), ("cracked_stone_bricks", 1.2), ("gray_concrete", 0.6)], 14)
TETO = pal([("light_gray_concrete", 8), ("polished_andesite", 2), ("gray_concrete", 1)], 15)   # teto calmo: a estrutura são as vigas, não o chapisco
VIGA = pal([("smooth_basalt", 6), ("polished_deepslate", 2), ("iron_block", 0.6)], 16)
PILAR = pal([("polished_deepslate", 5), ("smooth_basalt", 3), ("iron_block", 0.7)], 17)


def _c(d):  # estado de direção cardinal de máquinas
    return {"minecraft:cardinal_direction": DIR[d]}


# ---------------------------------------------------------------- estrutura
def casca(c: Cena, x1, z1, x2, z2, h, espessura=2):
    """Casca de sala: piso em y=0, paredes de `espessura` 2 (fachada de tijolo por fora, painel de concreto por dentro) e teto em y=h+1.
    Interior livre: x1+2..x2-2, z1+2..z2-2, y=1..h. Cantos: pilar vertical contínuo de 2x2 (E-23)."""
    c.caixa(x1, 0, z1, x2, 0, z2, PISO)
    for y in range(1, h + 1):
        for x in range(x1, x2 + 1):
            for z in range(z1, z2 + 1):
                borda_ext = x in (x1, x2) or z in (z1, z2)
                borda_int = x in (x1 + 1, x2 - 1) or z in (z1 + 1, z2 - 1)
                if borda_ext:
                    c.ponto(x, y, z, FACHADA if y > 1 else ZOCALO)
                elif borda_int:
                    c.ponto(x, y, z, ZOCALO if y <= 2 else PAREDE)
    c.caixa(x1, h + 1, z1, x2, h + 1, z2, TETO)
    for (cx, cz) in ((x1, z1), (x2 - 1, z1), (x1, z2 - 1), (x2 - 1, z2 - 1)):
        c.caixa(cx, 1, cz, cx + 1, h + 1, cz + 1, PILAR)


def relevo_externo(c: Cena, x1, z1, x2, z2, h, vaos_livres=()):
    """Relevo da fachada (3 camadas de profundidade): pilares salientes a cada 6, painéis REBAIXADOS entre eles (a camada de fora some em y=2..h-1 e entra
    uma grade de ferro), faixa escura de cornija no topo e rodapé escuro. `vaos_livres` = retângulos (xa, za, xb, zb) de portas/janelas que não podem ser rebaixados."""
    def livre(x, z):
        return not any(xa <= x <= xb and za <= z <= zb for (xa, za, xb, zb) in vaos_livres)
    for x in range(x1 + 2, x2 - 1):
        for z in (z1, z2):
            if (x - x1) % 6 in (3, 4, 5) and livre(x, z) and livre(x, z + (1 if z == z1 else -1)):
                for y in range(2, h):
                    c.ponto(x, y, z, M + "iron_bars" if y == 3 else M + "air")
    for z in range(z1 + 2, z2 - 1):
        for x in (x1, x2):
            if (z - z1) % 6 in (3, 4, 5) and livre(x, z) and livre(x + (1 if x == x1 else -1), z):
                for y in range(2, h):
                    c.ponto(x, y, z, M + "iron_bars" if y == 3 else M + "air")
    for x in range(x1, x2 + 1):                       # cornija e rodapé (o rodapé NUNCA entra nos vãos de porta: fazia um degrau na passagem)
        for z in (z1, z2):
            c.ponto(x, h, z, VIGA)
            if livre(x, z):
                c.ponto(x, 1, z, M + "polished_deepslate")
    for z in range(z1, z2 + 1):
        for x in (x1, x2):
            c.ponto(x, h, z, VIGA)
            if livre(x, z):
                c.ponto(x, 1, z, M + "polished_deepslate")


def faixa_de_cabos(c: Cena, x1, x2, z, y):
    """Faixa técnica na parede (1 de altura): bandeja de ferro com cabos (alternando barras e alçapões). Fica NA PAREDE: z deve ser a face interna."""
    for x in range(x1, x2 + 1):
        c.ponto(x, y, z, (M + "iron_trapdoor", {"direction": TRAP["sul"], "open_bit": True, "upside_down_bit": False}) if x % 3 else M + "iron_bars")


def viga(c: Cena, eixo, fixo, ini, fim, y):
    """Viga de teto de 1x1 (smooth_basalt). eixo 'z' = corre ao longo de z em x=fixo."""
    for t in range(ini, fim + 1):
        c.ponto(*( (fixo, y, t) if eixo == "z" else (t, y, fixo) ), VIGA)


def pilastra(c: Cena, x, z, y1, y2):
    """Pilastra 1x1 que sai da parede para dentro da sala (ritmo estrutural a cada 5 a 8 blocos)."""
    for y in range(y1, y2 + 1):
        c.ponto(x, y, z, PILAR)
    c.ponto(x, y1, z, (M + "polished_deepslate_stairs", {"weirdo_direction": 2, "upside_down_bit": False}))  # pé em escada (I3): dá moldura


def divisoria(c: Cena, oc: Ocupacao, eixo, fixo, ini, fim, h, vao_em, vao=2, vidro="light_blue_stained_glass", meia=False):
    """Divisória interna que reparte um quadrante em dois ambientes: zócalo de 1, corpo até o teto (ou 2 de altura se `meia`),
    uma faixa de vidro na altura do rosto e um VÃO de passagem de `vao` de largura começando em `vao_em` (nunca uma parede cega).
    Devolve a lista de células ocupadas (já reservadas) para o mobiliário não entrar nela."""
    cels = []
    alto = 2 if meia else h
    for t in range(ini, fim + 1):
        x, z = (fixo, t) if eixo == "z" else (t, fixo)
        if vao_em <= t < vao_em + vao:
            continue   # o vão fica livre do chão ao teto (E-43)
        cels.append((x, z))
        for y in range(1, alto + 1):
            c.ponto(x, y, z, ZOCALO if y == 1 else (M + vidro if (y == 3 and not meia and t % 2 == 0) else PAREDE))
        if not meia:
            c.ponto(x, alto, z, VIGA)      # a divisória encosta no teto com uma viga (não é um muro solto)
        else:
            c.ponto(x, alto + 1, z, (M + "polished_andesite_slab", {"minecraft:vertical_half": "bottom"}))  # peitoril: dá para espiar por cima
    # batente do vão: moldura de ferro dos dois lados (lê como porta de verdade)
    for t in (vao_em - 1, vao_em + vao):
        if ini <= t <= fim:
            x, z = (fixo, t) if eixo == "z" else (t, fixo)
            for y in range(1, (3 if meia else h) + 1):
                c.ponto(x, y, z, M + "iron_block")
    oc.reservar(f"divisoria{eixo}{fixo},{ini}", cels)
    return cels


def nicho(c: Cena, x, z, h, cor="cyan"):
    """Nicho de parede 1x2: recuo com fundo colorido e luz escondida. Quebra a parede lisa e marca o setor pela cor."""
    for y in (2, 3):
        c.ponto(x, y, z, M + f"{cor}_concrete")
    c.ponto(x, 4, z, LUZ(12))
    c.ponto(x, 1, z, M + "polished_deepslate")


def luminaria(c: Cena, x, z, y, comprimento=3, eixo="z", cor="ciano", apagada=False):
    """Barra de luz embutida no teto (1x`comprimento`). cor: ciano (sea_lantern), ambar (shroomlight), vermelha (lit_redstone_lamp). `apagada` = lâmpada falhando."""
    bloco = {"ciano": M + "sea_lantern", "ambar": M + "shroomlight", "vermelha": M + "lit_redstone_lamp"}[cor]
    for t in range(comprimento):
        px, pz = (x, z + t) if eixo == "z" else (x + t, z)
        c.ponto(px, y, pz, M + "redstone_lamp" if apagada else bloco)
        c.ponto(px, y - 1, pz, M + ("gray_stained_glass" if apagada else "light_gray_stained_glass"))  # difusor: a luminária é uma caixa que desce 1 do teto (e dá apoio, E-21)


def portal(c: Cena, eixo, x, z, largura=4, altura=3, face="x"):
    """Vão de passagem (portal industrial) aberto de `largura` x `altura` com moldura de ferro e lintel. `eixo`='x' = a parede corre ao longo de x
    (o vão atravessa z); a parede tem 2 de espessura (z, z+1). Limpa a passagem inteira (E-43) e põe a verga e o sinal vermelho de 'saída fechada'."""
    if eixo == "x":
        c.limpar(x, 1, z, x + largura - 1, altura, z + 1)
        c.caixa(x - 1, 1, z, x - 1, altura + 1, z + 1, PILAR)
        c.caixa(x + largura, 1, z, x + largura, altura + 1, z + 1, PILAR)
        c.caixa(x, altura + 1, z, x + largura - 1, altura + 1, z + 1, M + "iron_block")
        c.ponto(x + 1, altura + 1, z, M + "lit_redstone_lamp")
        c.ponto(x + largura - 2, altura + 1, z, M + "lit_redstone_lamp")
    else:
        c.limpar(x, 1, z, x + 1, altura, z + largura - 1)
        c.caixa(x, 1, z - 1, x + 1, altura + 1, z - 1, PILAR)
        c.caixa(x, 1, z + largura, x + 1, altura + 1, z + largura, PILAR)
        c.caixa(x, altura + 1, z, x + 1, altura + 1, z + largura - 1, M + "iron_block")
        c.ponto(x, altura + 1, z + 1, M + "lit_redstone_lamp")
        c.ponto(x, altura + 1, z + largura - 2, M + "lit_redstone_lamp")


def janela_observacao(c: Cena, eixo, x, z, largura=4, y=2, altura=2):
    """Janela de observação (vidro azulado) `largura` x `altura` com moldura de ferro; a parede tem 2 de espessura."""
    for i in range(largura):
        for j in range(altura):
            px, pz = (x + i, z) if eixo == "x" else (x, z + i)
            for k in range(2):
                c.ponto(px + (0 if eixo == "x" else k), y + j, pz + (k if eixo == "x" else 0), pal([("light_blue_stained_glass", 5), ("gray_stained_glass", 2), ("cyan_stained_glass", 1)], 40 + i + j))
    for i in range(-1, largura + 1):
        for k in range(2):
            for yy in (y - 1, y + altura):
                px, pz = (x + i, z) if eixo == "x" else (x, z + i)
                c.ponto(px + (0 if eixo == "x" else k), yy, pz + (k if eixo == "x" else 0), M + "iron_block")


# ---------------------------------------------------------------- equipamentos e mobiliário (kit de adereços)
def rack(c: Cena, oc: Ocupacao, x, z, frente="sul", altura=3):
    """Rack de servidor 1x1x`altura` (blast_furnace empilhado, grade metálica na frente) com luz de status. Encosta na parede de trás: base em y=1."""
    if not oc.reservar(f"rack{x},{z}", [(x, z)]):
        return False
    for y in range(1, altura + 1):
        c.ponto(x, y, z, (M + "blast_furnace", _c(frente)))
    return True


def terminal(c: Cena, oc: Ocupacao, x, z, frente="sul"):
    """ESTAÇÃO DE COMPUTADOR (objetivo): mesa de 3x1 (polished_andesite), console (atril) no centro virado para o jogador, tela de vidro ciano
    atrás e painel de luz. Pegada 3x2 (a tela fica 1 atrás da mesa). `frente` = lado de onde o jogador usa. Interação (script): célula do console."""
    dx, dz = {"sul": (0, 1), "norte": (0, -1), "leste": (1, 0), "oeste": (-1, 0)}[frente]  # de trás para a frente
    lat = (1, 0) if frente in ("sul", "norte") else (0, 1)
    cels = []
    for k in (-1, 0, 1):
        for atras in (0, -1):
            cels.append((x + lat[0] * k + dx * atras, z + lat[1] * k + dz * atras))
    if not oc.reservar(f"terminal{x},{z}", cels):
        return False
    for k in (-1, 0, 1):
        bx, bz = x + lat[0] * k, z + lat[1] * k
        c.ponto(bx, 1, bz, M + "polished_andesite")                       # mesa (bloco inteiro: nada flutua sobre laje, E-30)
        tx, tz = bx - dx, bz - dz                                          # atrás da mesa: a tela
        c.ponto(tx, 1, tz, M + "smooth_stone")                              # gabinete claro (antes: monolito preto)
        c.ponto(tx, 2, tz, M + ("sea_lantern" if k == 0 else "cyan_stained_glass"))   # tela: miolo aceso, laterais de vidro ciano
        c.ponto(tx, 3, tz, M + ("light_blue_concrete" if k == 0 else "iron_block"))  # moldura de cima
    c.ponto(x, 2, z, (M + "lectern", _c(frente)))                           # console
    c.ponto(x + lat[0], 2, z + lat[1], (M + "iron_trapdoor", {"direction": TRAP[frente], "open_bit": False, "upside_down_bit": False}))  # teclado/ferragem
    return True


def estante(c: Cena, oc: Ocupacao, x, z, eixo="x"):
    """Estante metálica de 3 níveis, 3x1x3 (barris nas prateleiras e barras de ferro nas laterais)."""
    cels = [(x + i, z) if eixo == "x" else (x, z + i) for i in range(3)]
    if not oc.reservar(f"estante{x},{z}", cels):
        return False
    for i, (px, pz) in enumerate(cels):
        c.ponto(px, 1, pz, M + "iron_bars" if i != 1 else (M + "barrel", {"facing_direction": 1, "open_bit": False}))
        c.ponto(px, 2, pz, M + "iron_bars" if i != 1 else (M + "barrel", {"facing_direction": 1, "open_bit": False}))
        c.ponto(px, 3, pz, M + "iron_bars")
    return True


def mesa(c: Cena, oc: Ocupacao, x, z, eixo="z"):
    """Mesa de trabalho 1x3 com monitor e arquivo ao lado (3 de comprimento ao longo de `eixo`)."""
    cels = [(x, z + i) if eixo == "z" else (x + i, z) for i in range(3)]
    if not oc.reservar(f"mesa{x},{z}", cels):
        return False
    for i, (px, pz) in enumerate(cels):
        c.ponto(px, 1, pz, M + "smooth_stone" if i != 2 else (M + "barrel", {"facing_direction": 1, "open_bit": False}))
    mx, mz = cels[0]
    c.ponto(mx, 2, mz, (M + "lectern", _c("oeste" if eixo == "z" else "sul")))
    return True


def caixote(c: Cena, oc: Ocupacao, x, z, lado=1, altura=1):
    """Caixote/caixa grande `lado`x`lado`x`altura` (cobertura baixa; altura 1 = pulável, 2 = parede)."""
    cels = [(x + i, z + j) for i in range(lado) for j in range(lado)]
    if not oc.reservar(f"caixote{x},{z}", cels):
        return False
    for (px, pz) in cels:
        for y in range(1, altura + 1):
            c.ponto(px, y, pz, (M + "barrel", {"facing_direction": 1, "open_bit": False}) if (px + pz + y) % 3 == 0 else M + "stripped_oak_log")
    return True


def barreira(c: Cena, oc: Ocupacao, x, z, eixo="x"):
    """Barreira de perigo 3x1x1 com listras amarelas e pretas (cobertura baixa pulável)."""
    cels = [(x + i, z) if eixo == "x" else (x, z + i) for i in range(3)]
    if not oc.reservar(f"barreira{x},{z}", cels):
        return False
    for i, (px, pz) in enumerate(cels):
        c.ponto(px, 1, pz, M + ("yellow_concrete" if i % 2 == 0 else "black_concrete"))
    return True


def cano_vazando(c: Cena, x_ini, x_fim, z, y, x_junta):
    """Cano de cobre oxidado ao longo do teto (y) com uma junta (`x_junta`) que vaza: a mancha embaixo tem CAUSA visível (rachaduras, musgo, teia)."""
    for x in range(x_ini, x_fim + 1):
        c.ponto(x, y, z, M + ("oxidized_copper" if x == x_junta else "weathered_copper"))
    for dy in range(1, y):  # o filete da junta até o piso
        if dy % 2:
            c.ponto(x_junta, y - dy, z, (M + "iron_chain", {"pillar_axis": "y"}))
