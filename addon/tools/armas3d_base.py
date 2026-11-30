"""Base das armas 3D cosméticas da VULPUS (espada, machado, picareta, pá, enxada e lança dos temas Kitsune, Nove Caudas, Cristal e MikuDayo).

Aproveita o motor das armaduras (armaduras_motor.py): cubos com tamanho fracionário, UV por face, atlas 128x128 de materiais 16x16 e a mesma
prévia 3D. Aqui entram só os materiais próprios de arma (lâmina, fio, trama do cabo e brilho) e a geometria de item na mão.

Sistema de coordenadas (o mesmo das armas 3D vanilla do pacote "3D Utilities", para que as animações de empunhar sirvam):
  * os desenhos são feitos neste quadro (cabo a partir de y = 10, ponta em +y); na hora de escrever a geometria a empunhadura é levada para a origem
    (osso `root_item`, como no pacote Kuro no Michi, ver `geometria_arma`);
  * a lâmina é fina em x (espessura) e larga em z (o gume fica em +z, o dorso em -z);
  * a mão segura o cabo perto de y = 12 a 15; peças acima de y = 29 passam do alcance normal de uma espada de vanilla (16 px).
"""
from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.dont_write_bytecode = True

import armaduras_motor as M  # noqa: E402
import zfight  # noqa: E402
import armaduras_temas as T  # noqa: E402

TILE = M.TILE
NOVOS = ["blade", "edge", "wrap", "glow", "folha", "caule", "verniz", "papelao"]
for _m in NOVOS:
    if _m not in M.MATERIAIS:
        M.MATERIAIS.append(_m)


def _tile(fn):
    im = Image.new("RGBA", (TILE, TILE))
    for y in range(TILE):
        for x in range(TILE):
            im.putpixel((x, y), fn(x, y) + (255,))
    return im


def tile_lamina(t):
    """Aço em corte de losango: fio claro no meio e a luz descendo para os lados (lê bem em faces de 2 a 3 px de largura)."""
    def cor(x, y):
        d = abs(x - 7.5)
        c = t[2] if d < 1 else (t[1] if d < 2.2 else t[0])
        if y % 7 == 0 and d < 1.5:  # reflexo
            c = t[3]
        return c
    return _tile(cor)


def tile_fio(t):
    """Gume: quase branco, com um traço mais escuro de vez em quando."""
    return _tile(lambda x, y: t[3] if (x + y) % 6 else t[2])


def tile_trama(t):
    """Trama do cabo (tsuka-ito): losangos cruzados."""
    def cor(x, y):
        a, b = (x + y) % 4, (x - y) % 4
        if a == 0 or b == 0:
            return t[2]
        return t[0] if (a == 2 or b == 2) else t[1]
    return _tile(cor)


def tile_brilho(t):
    """Núcleo de energia: centro claro e degradê para fora."""
    def cor(x, y):
        d = max(abs(x - 7.5), abs(y - 7.5))
        return t[3] if d < 3 else (t[2] if d < 5.5 else t[1])
    return _tile(cor)


def tile_folha(t):
    """Folha de alho-poró: verde com nervuras claras no sentido do comprimento."""
    def cor(x, y):
        d = abs(x - 7.5)
        c = t[2] if d < 1 else (t[1] if d < 4 else t[0])
        if x % 4 == 0:
            c = t[1] if d >= 1 else c
        if y % 9 == 0 and d < 3:
            c = t[3]
        return c
    return _tile(cor)


def tile_caule(t):
    """Caule branco em camadas (faixas) com um toque de verde-claro na ponta."""
    def cor(x, y):
        c = t[2] if (y // 3) % 2 == 0 else t[1]
        if y % 6 == 5:
            c = t[0]
        if x % 5 == 2:
            c = t[3]
        return c
    return _tile(cor)


def tile_verniz(t):
    """Verniz de corpo de guitarra: cor viva, faixa de brilho na diagonal e sombra no canto."""
    def cor(x, y):
        c = t[2]
        if 3 <= (x - y) % 16 <= 4:
            c = t[3]
        elif (x + y) % 16 > 21:
            c = t[1]
        if x == 0 or y == 0 or x == 15 or y == 15:
            c = t[1]
        return c
    return _tile(cor)


def tile_papelao(t):
    """Papelão ondulado (a caixa da Bocchi): faixas verticais da onda do miolo e a borda mais escura."""
    def cor(x, y):
        c = t[2] if (x // 2) % 2 == 0 else t[1]
        if x == 0 or x == 15 or y == 0 or y == 15:
            c = t[0]
        elif y % 8 == 4 and x % 2 == 0:
            c = t[3]
        return c
    return _tile(cor)


M.PINTORES.update({"papelao": tile_papelao, "verniz": tile_verniz, "blade": tile_lamina, "edge": tile_fio, "wrap": tile_trama, "glow": tile_brilho, "folha": tile_folha, "caule": tile_caule})


def paleta_arma(tema: str) -> dict:
    """A paleta de armadura do tema mais os tons derivados dos materiais de arma (lâmina, fio, trama, brilho)."""
    p = dict(T.PALETAS[tema])
    base = LAMINA.get(tema, {})
    p["blade"] = base.get("blade", p["metal"])
    p["edge"] = base.get("edge", p["pearl"])
    p["wrap"] = base.get("wrap", p["cloth"])
    p["glow"] = base.get("glow", p["gem"])
    p["folha"] = base.get("folha", p["cloth"])
    p["verniz"] = base.get("verniz", p["cloth"])
    p["caule"] = base.get("caule", p["pearl"])
    p["papelao"] = base.get("papelao", p["metal"])
    return p


# Tons próprios de lâmina e de energia por tema (escuro → claro); o resto vem da paleta da armadura.
LAMINA = {
    "kitsune": {"blade": T.tons("4a5058", "8a9096", "c0c6ca", "f2f5f6"), "edge": T.tons("a9aeb3", "cfd3d6", "eef1f2", "ffffff"), "wrap": T.tons("2a0508", "4a0a12", "7a1420", "b83a40"), "glow": T.tons("6e1019", "b83a40", "e86a6a", "ffd0c8")},
    "caudas": {"blade": T.tons("b89a58", "e8d08a", "fbeab0", "ffffff"), "edge": T.tons("e8d08a", "fbeab0", "fff8d8", "ffffff"), "wrap": T.tons("5c0a14", "8a1422", "b82434", "efeadf"), "glow": T.tons("c08a20", "f0c040", "ffe27a", "ffffff")},
    "cristal": {"blade": T.tons("43228a", "7a2aa8", "c040d0", "ffe6fa"), "edge": T.tons("c040d0", "ff8be0", "ffe6fa", "ffffff"), "wrap": T.tons("0e0620", "21124a", "43228a", "7a4ad0"), "glow": T.tons("7a2aa8", "c040d0", "ff8be0", "ffffff")},
    "mikudayo": {"blade": T.tons("0c6a72", "1a9aa2", "6fe3de", "e0fffb"), "edge": T.tons("6fe3de", "b5f7f3", "e0fffb", "ffffff"), "wrap": T.tons("080c10", "0e1418", "18222a", "39c5c8"), "glow": T.tons("0c6a72", "39c5c8", "8cf0ea", "ffffff"), "folha": T.tons("2a7a38", "3fae4c", "6fd070", "b6f0a0"), "caule": T.tons("b8d8a0", "e0f0d0", "f8fff0", "ffffff")},
    "bocchi": {"papelao": T.tons("9a6a3a", "b98650", "d0a068", "e6bd86"), "verniz": T.tons("f06a98", "ff88b4", "ffb4d0", "ffe6f0"), "blade": T.tons("d870a0", "f4a0c0", "ffd0e0", "ffffff"), "edge": T.tons("f4a0c0", "ffd0e0", "ffffff", "ffffff"), "wrap": T.tons("0a0a0e", "13131a", "2c2c38", "e8e4e8"), "glow": T.tons("2a78c0", "4aa8e8", "8ad4ff", "e0f6ff")},
    "cavaleiro": {"blade": T.tons("707882", "a2aab4", "cfd5dc", "f4f6f8"), "edge": T.tons("c0c6cc", "e4e8ec", "f8fafb", "ffffff"), "wrap": T.tons("2a1a10", "4a2e1c", "6a4428", "8a5c38"), "glow": T.tons("b88c2c", "e0b84a", "fff0a0", "ffffff")},
}


# as paletas de armadura passam a trazer também os tons de arma (assim o mesmo atlas serve para as prévias das duas coisas neste processo)
for _t in list(T.PALETAS):
    T.PALETAS[_t] = paleta_arma(_t)


def atlas_arma(tema: str) -> Image.Image:
    return M.atlas(paleta_arma(tema), T.TEMAS[tema]["forma"])


# ----------------------------------------------------------------------------- cubos no sistema do osso `pole`
def K(cx, y, cz, w, h, d, mat, rot=None, pivo=None, faces=None):
    """Cubo do osso `pole`: centrado em (cx, cz), base em y, tamanho (w=x, h=y, d=z)."""
    return M.C("pole", cx, y, cz, w, h, d, mat, rot=rot, pivo=pivo, faces=faces)


def espelhar_x(cubos):
    """Cópia dos cubos com x trocado de sinal (o osso é o mesmo)."""
    saida = []
    for c in cubos:
        ox, oy, oz = c["o"]
        w, h, d = c["s"]
        r, p = c["r"], c["p"]
        saida.append({**c, "o": (-(ox + w), oy, oz), "r": (r[0], -r[1], -r[2]) if r else None, "p": (-p[0], p[1], p[2]) if p else None})
    return saida


def _recentrar(c, grip_y: float, espelhar_z: bool):
    """Cópia do cubo com a empunhadura (y = grip_y) na origem e, se pedido, espelhada em z (o gume passa de +z para -z)."""
    ox, oy, oz = c["o"]
    w, h, d = c["s"]
    r, p = c["r"], c["p"]
    if espelhar_z:
        oz = -(oz + d)
        r = (-r[0], -r[1], r[2]) if r else None
        p = (p[0], p[1], -p[2]) if p else None
    return {**c, "o": (ox, oy - grip_y, oz), "p": (p[0], p[1] - grip_y, p[2]) if p else None, "r": r}


# Onde a mão do jogador segura (no espaço do modelo do jogador, braço abaixado): é o `rightItem` do jogo, em (-6, 15, 1), um pouco abaixo.
MAO = (-6.0, 14.5, 1.0)


def _deslocar(c, dx: float, dy: float, dz: float):
    ox, oy, oz = c["o"]
    p = c["p"]
    return {**c, "o": (ox + dx, oy + dy, oz + dz), "p": (p[0] + dx, p[1] + dy, p[2] + dz) if p else None}


def geometria_arma_v2(identificador: str, cubos, grip_y: float, espelhar_z: bool, inclinacao: float) -> dict:
    """Geometria de arma que SEGUE A MÃO. Um attachable só acompanha o corpo do jogador pelos ossos que têm o mesmo nome dos do jogador (é assim que a
    armadura gira com os braços): aqui há a cadeia waist > body > rightArm e, pendurado no braço, o osso `item_3p` (pivô na mão, inclinado) com as
    peças. Na 1ª pessoa não existe esse esqueleto, então o mesmo desenho também está no osso solto `root_item` (empunhadura na origem); a animação
    de cada vista esconde (escala 0) o osso da outra."""  # noqa: E501
    novos = [_recentrar(c, grip_y, espelhar_z) for c in cubos]
    mx, my, mz = MAO
    da_mao = [_deslocar(c, mx, my, mz) for c in novos]
    ossos = [
        {"name": "waist", "pivot": [0, 12, 0], "neverRender": True},
        {"name": "body", "pivot": [0, 24, 0], "parent": "waist"},
        {"name": "rightArm", "pivot": [-5, 22, 0], "parent": "body"},
        {"name": "item_3p", "parent": "rightArm", "pivot": [mx, my, mz], "rotation": [inclinacao, 0, 0], "cubes": [M.cubo_json(c) for c in da_mao]},
        # 1ª pessoa: quadro "empunhadura na origem" — pivô em (0,0,0), sem rotação de repouso e as peças recentradas na mão. É o quadro para o
        # qual os valores de empunhar do pacote Kuro no Michi foram feitos (POSE_MAO["1p"]). Como o pivô É a mão, mudar a escala encolhe a arma
        # SEM tirar a mão do lugar (antes o pivô ficava em y = 24, no meio da lâmina, e diminuir a arma a fazia subir na tela).
        {"name": "root_item", "pivot": [0, 0, 0], "cubes": [M.cubo_json(c) for c in novos]},
    ]
    zfight.separar_por_osso(ossos)  # faces coplanares que brigavam (z-fighting) sobem uns centésimos de pixel
    return {
        "format_version": "1.12.0",
        "minecraft:geometry": [{
            "description": {"identifier": identificador, "texture_width": M.LADO, "texture_height": M.LADO,
                            "visible_bounds_width": 5, "visible_bounds_height": 5, "visible_bounds_offset": [0, 1.0, 0]},
            "bones": ossos,
        }],
    }


# ----------------------------------------------------------------------------- armas de haste (lança e tridente): osso `pole` preso à mão
# O mesmo esquema do tridente do jogo: um osso `pole` com `binding` no slot da mão. Assim as poses de empunhar (1ª e 3ª pessoa, carregar) são as do
# próprio jogo e valem sem nenhum ajuste; antes a lança usava um quadro próprio e as variáveis de apontar do jogo giravam para o lado errado.
DESCE_POLE = 13.0   # o pé do cabo (y = 10 no desenho) vai para y = -3, como o do tridente do jogo


def girar_y90(c):
    """O mesmo cubo com o desenho girado 90 graus em torno do eixo y (x' = z, z' = -x): a lâmina chata da lança passa do plano y-z para o plano x-y, o
    plano da cabeça do tridente do jogo. Giros de um eixo só continuam valendo (x vira -z e z vira x)."""
    ox, oy, oz = c["o"]
    w, h, d = c["s"]
    r, p = c["r"], c["p"]
    return {**c, "o": (oz, oy, -(ox + w)), "s": (d, h, w), "r": (r[2], r[1], -r[0]) if r else None, "p": (p[2], p[1], -p[0]) if p else None}


def geometria_pole(identificador: str, cubos) -> dict:
    """Geometria 1.16 de arma de haste: osso `pole` com o binding da mão e pivô em (0, 24, 0) como o tridente do jogo. `cubos` no quadro do desenho."""
    ossos = [{"name": "pole", "binding": "q.item_slot_to_bone_name(c.item_slot)", "pivot": [0, 24, 0],
              "cubes": [M.cubo_json(_deslocar(c, 0.0, -DESCE_POLE, 0.0)) for c in cubos]}]
    zfight.separar_por_osso(ossos)
    return {"description": {"identifier": identificador, "texture_width": M.LADO, "texture_height": M.LADO}, "bones": ossos}


def geometria_voando(identificador: str, cubos) -> dict:
    """O tridente voando: a haste deita no eixo z com a ponta para -z (como a flecha do jogo). Mapa do desenho: z' = -(y - 25,5), y' = z, x' = x
    (giro de 90 graus em torno de x). Só cubos sem giro."""
    novos = []
    for c in cubos:
        ox, oy, oz = c["o"]
        w, h, d = c["s"]
        yc = oy + h / 2 - 25.5
        novos.append({**c, "o": (ox, oz, -(oy - 25.5 + h)), "s": (w, d, h), "r": None, "p": None})
    ossos = [{"name": "body", "pivot": [0, 0, 0], "cubes": [M.cubo_json(c) for c in novos]}]
    zfight.separar_por_osso(ossos)
    return {"description": {"identifier": identificador, "texture_width": M.LADO, "texture_height": M.LADO}, "bones": ossos}


def geometria_arma(identificador: str, cubos, grip_y: float = 0.0, espelhar_z: bool = False) -> dict:
    """Geometria 1.12 de item na mão no padrão do pacote Kuro no Michi: um osso `root_item` com pivô na origem, a empunhadura em (0, 0, 0) e a
    ponta da arma em +y. A animação de empunhar só precisa levar a origem até a mão (posição y ~ 22) e deitar a arma para a frente."""
    novos = [_recentrar(c, grip_y, espelhar_z) for c in cubos]
    return {
        "format_version": "1.12.0",
        "minecraft:geometry": [{
            "description": {"identifier": identificador, "texture_width": M.LADO, "texture_height": M.LADO,
                            "visible_bounds_width": 4, "visible_bounds_height": 4, "visible_bounds_offset": [0, 1.0, 0]},
            "bones": [{"name": "root_item", "pivot": [0, 0, 0], "cubes": [M.cubo_json(c) for c in novos]}],
        }],
    }


# ----------------------------------------------------------------------------- prévia
def previa(cubos, atlas_img, yaws=(90, 45, 0), largura=210, altura=420, escala=12.0, pitch=0.0) -> Image.Image:
    """Faixa horizontal com a arma vista de lado (lâmina de frente), em 3/4 e de perfil (só o fio)."""
    quadros = [M.desenhar(cubos, atlas_img, y, largura=largura, altura=altura, escala=escala, pitch=pitch, com_base=False) for y in yaws]
    folha = Image.new("RGBA", (largura * len(quadros), altura))
    for i, q in enumerate(quadros):
        folha.paste(q, (i * largura, 0))
    return folha
