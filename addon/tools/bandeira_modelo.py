"""Modelo 3D da bandeira da VULPUS (entidade vulpus:bandeira): geometria, animações, entidade-cliente e render controllers.

Chamado por gerar_bandeira.py (que pinta as texturas nas regiões descritas aqui). O desenho é um ESTANDARTE Kitsune:
  * pedestal em dois degraus, mastro facetado (duas hastes cruzadas a 45°) com três anéis em relevo e a ponta (o "ponta" 3x3x3);
  * travessa no alto, de onde o pano pende, com uma borla pendurada em cada extremidade (balançam);
  * pano em 4 segmentos articulados (tremular em Y com rajadas + balanço em Z) e uma franja na barra de baixo (só Kitsune: a textura
    da bandeira comum deixa a franja transparente);
  * no topo (só Kitsune): orelhas de raposa 2x3 tombadas para fora, o enfeite do estilo em DUAS placas cruzadas (lê de qualquer ângulo)
    girando, uma ponta de lança facetada acima dele e a hitodama (orbe com rastro) orbitando e pulsando;
  * brilho à noite: orbe com material emissivo cheio; enfeite e pano Kitsune com `entity_emissive_alpha` (os pixels de brilho da textura
    levam alpha 140: [NV] a quantidade de brilho depende de como o jogo lê o alpha; conferir no jogo à noite).
Tudo é do cliente: zero custo no servidor. ~31 cubos.

Mapa das regiões NOVAS na textura (em unidades de UV; a Kitsune é 128 px = 2 px por unidade):
  anel: lados (36,28) 3x1, cima/baixo (36,29) 3x3 | travessa (40,28) 2x2 | corrente da borla (42,28) 1x3, borla (43,28) 2x3, topo da borla (45,28) 2x2
  pedestal: degrau 1 lados (36,32) 6x1 e cima (36,33) 6x6; degrau 2 lados (42,32) 4x2 e cima (42,34) 4x4 | franja (36,39) 7x1
  lança: base lados (36,40) 3x1 e cima (36,41) 3x3; meio lados (39,40) 2x1 e cima (39,41) 2x2; ponta lados (41,40) 1x3, topo (42,40) 1x1
  orelhas: frente/trás (43,40) 2x3, lado (45,40) 1x3, cima/baixo (43,43) 2x1 | rastro da hitodama (36,44) 1x1
As regiões antigas continuam: pano (0,0) 28x16, mastro (32,0) 2x48, ponta (46,0) 3x3, enfeite (36,16) 7x7, orbe (36,26) e (38,26) 2x2.
"""
from __future__ import annotations

import json
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
RP = RAIZ / "vulpus_rp"

# ---------------------------------------------------------------------------------------------------- regiões (unidades de UV)
UV = {
    "pano": (0, 0), "mastro": (32, 0), "ponta": (46, 0), "enfeite": (36, 16), "orbe": (36, 26), "orbe_topo": (38, 26), "transparente": (44, 10),
    "anel_lado": (36, 28), "anel_topo": (36, 29), "travessa": (40, 28), "corrente": (42, 28), "borla": (43, 28), "borla_topo": (45, 28),
    "ped1_lado": (36, 32), "ped1_topo": (36, 33), "ped2_lado": (42, 32), "ped2_topo": (42, 34), "franja": (36, 39),
    "lanca_base_lado": (36, 40), "lanca_base_topo": (36, 41), "lanca_meio_lado": (39, 40), "lanca_meio_topo": (39, 41), "lanca_ponta_lado": (41, 40), "lanca_ponta_topo": (42, 40),
    "orelha_frente": (43, 40), "orelha_lado": (45, 40), "orelha_topo": (43, 43), "rastro": (36, 44),
}
PANO_L, PANO_A, SEGMENTOS = 28, 16, 4
LARG_SEG = PANO_L // SEGMENTOS  # 7


def face(uv, w, h):
    return {"uv": [uv[0], uv[1]], "uv_size": [w, h]}


def caixa_uv(lado, topo, w, h, d):
    """UV por face para um cubo w x h x d: os 4 lados com a região `lado` e cima/baixo com `topo`."""
    return {
        "north": face(lado, w, h), "south": face(lado, w, h), "east": face(lado, d, h), "west": face(lado, d, h),
        "up": face(topo, w, d), "down": face(topo, w, d),
    }


def cubo(origem, tamanho, uv, rotacao=None, pivo=None):
    c = {"origin": list(origem), "size": list(tamanho), "uv": uv}
    if rotacao:
        c["rotation"] = list(rotacao)
        c["pivot"] = list(pivo if pivo else [origem[i] + tamanho[i] / 2 for i in range(3)])
    return c


def osso(nome, pivo, cubos=(), pai=None, rotacao=None):
    b = {"name": nome, "pivot": list(pivo)}
    if pai:
        b["parent"] = pai
    if rotacao:
        b["rotation"] = list(rotacao)
    if cubos:
        b["cubes"] = list(cubos)
    return b


def segmento_pano(i):
    """Segmento i (0..3) do pano: 7x16x1 preso no alto (pivô no canto de cima do lado do mastro) + a franja por baixo."""
    x0 = 1 + i * LARG_SEG
    u = i * LARG_SEG
    lados = {
        "north": face((u, 0), LARG_SEG, PANO_A),
        "south": {"uv": [u + LARG_SEG, 0], "uv_size": [-LARG_SEG, PANO_A]},  # costas: o mesmo desenho espelhado
        "east": face((27, 0), 1, PANO_A) if i == SEGMENTOS - 1 else face(UV["transparente"], 1, 1),
        "west": face((0, 0), 1, PANO_A) if i == 0 else face(UV["transparente"], 1, 1),
        "up": face((30, 0), 1, 1),
        "down": face((30, 0), 1, 1),
    }
    pano = cubo([x0, 30, -0.5], [LARG_SEG, PANO_A, 1], lados)
    franja = cubo([x0, 29, -0.5], [LARG_SEG, 1, 1], {
        "north": face(UV["franja"], LARG_SEG, 1), "south": face(UV["franja"], LARG_SEG, 1),
        "east": face(UV["franja"], 1, 1), "west": face(UV["franja"], 1, 1), "up": face(UV["franja"], LARG_SEG, 1), "down": face(UV["franja"], LARG_SEG, 1),
    })
    # A franja fica num osso próprio (filho do segmento: acompanha o tremular) porque o render controller Kitsune desloca a textura por
    # quadros (uv_anim): tudo que ele desenha precisa de 4 cópias na textura. A franja é desenhada pelo controller normal, sem uv_anim.
    return [osso(f"pano{i + 1}", [x0, 46, 0], [pano], pai="raiz" if i == 0 else f"pano{i}"), osso(f"franja{i + 1}", [x0, 30, 0], [franja], pai=f"pano{i + 1}")]


def geometria() -> dict:
    anel = lambda y: cubo([-1.5, y, -1.5], [3, 1, 3], caixa_uv(UV["anel_lado"], UV["anel_topo"], 3, 1, 3))  # noqa: E731
    haste_uv = {**caixa_uv(UV["mastro"], (36, 0), 2, 45, 2)}
    mastro = osso("mastro", [0, 0, 0], [
        cubo([-1, 3, -1], [2, 45, 2], haste_uv),
        cubo([-1, 3, -1], [2, 45, 2], haste_uv, rotacao=[0, 45, 0], pivo=[0, 24, 0]),  # segunda haste cruzada: mastro facetado
        anel(15), anel(27), anel(39),
        cubo([-1.5, 48, -1.5], [3, 3, 3], caixa_uv(UV["ponta"], UV["ponta"], 3, 3, 3)),
    ], pai="raiz")
    pedestal = osso("pedestal", [0, 0, 0], [
        cubo([-3, 0, -3], [6, 1, 6], caixa_uv(UV["ped1_lado"], UV["ped1_topo"], 6, 1, 6)),
        cubo([-2, 1, -2], [4, 2, 4], caixa_uv(UV["ped2_lado"], UV["ped2_topo"], 4, 2, 4)),
    ], pai="raiz")
    travessa = osso("travessa", [0, 47, 0], [cubo([-3, 46, -1], [34, 2, 2], caixa_uv(UV["travessa"], UV["travessa"], 2, 2, 2))], pai="mastro")
    borla = lambda nome, x: osso(nome, [x + 0.5, 46, 0], [  # noqa: E731
        cubo([x, 43, -0.5], [1, 3, 1], caixa_uv(UV["corrente"], UV["corrente"], 1, 3, 1)),
        cubo([x - 0.5, 40, -1], [2, 3, 2], caixa_uv(UV["borla"], UV["borla_topo"], 2, 3, 2)),
    ], pai="travessa")
    panos = [b for i in range(SEGMENTOS) for b in segmento_pano(i)]
    caudas = osso("caudas", [29, 46, 0], [cubo([29, 30, -0.5], [9, 16, 1], {
        "north": face((50, 0), 9, 16), "south": {"uv": [59, 0], "uv_size": [-9, 16]}, "east": face((58, 0), 1, 16),
        "west": face(UV["transparente"], 1, 1), "up": face((60, 0), 1, 1), "down": face((60, 0), 1, 1),
    })], pai="pano4")
    orelha_uv = {
        "north": face(UV["orelha_frente"], 2, 3), "south": face(UV["orelha_frente"], 2, 3), "east": face(UV["orelha_lado"], 1, 3), "west": face(UV["orelha_lado"], 1, 3),
        "up": face(UV["orelha_topo"], 2, 1), "down": face(UV["orelha_topo"], 2, 1),
    }
    orelha_e = osso("orelha_e", [-1, 51, 0], [cubo([-2.5, 51, -0.5], [2, 3, 1], orelha_uv)], pai="mastro", rotacao=[0, 0, 14])
    orelha_d = osso("orelha_d", [1, 51, 0], [cubo([0.5, 51, -0.5], [2, 3, 1], orelha_uv)], pai="mastro", rotacao=[0, 0, -14])
    placa = {"north": face(UV["enfeite"], 7, 7), "south": face(UV["enfeite"], 7, 7)}
    placa_lado = {"east": face(UV["enfeite"], 7, 7), "west": face(UV["enfeite"], 7, 7)}
    topo = osso("topo", [0, 56.5, 0], [cubo([-3.5, 53, 0], [7, 7, 0], placa), cubo([0, 53, -3.5], [0, 7, 7], placa_lado)], pai="raiz")
    lanca = osso("lanca", [0, 60, 0], [
        cubo([-1.5, 60, -1.5], [3, 1, 3], caixa_uv(UV["lanca_base_lado"], UV["lanca_base_topo"], 3, 1, 3)),
        cubo([-1, 61, -1], [2, 1, 2], caixa_uv(UV["lanca_meio_lado"], UV["lanca_meio_topo"], 2, 1, 2)),
        cubo([-0.5, 62, -0.5], [1, 3, 1], caixa_uv(UV["lanca_ponta_lado"], UV["lanca_ponta_topo"], 1, 3, 1)),
    ], pai="mastro", rotacao=[0, 45, 0])
    orbe = osso("orbe", [0, 50, 0], pai="raiz")
    orbe_corpo = osso("orbe_corpo", [4.5, 50, 0], [
        cubo([3.5, 49, -1], [2, 2, 2], caixa_uv(UV["orbe"], UV["orbe_topo"], 2, 2, 2)),
        cubo([2.4, 49.5, -0.5], [1, 1, 1], caixa_uv(UV["rastro"], UV["rastro"], 1, 1, 1)),
    ], pai="orbe")
    bones = [osso("raiz", [0, 0, 0]), pedestal, mastro, travessa, borla("borla_e", -3), borla("borla_d", 30), *panos, caudas, orelha_e, orelha_d, topo, lanca, orbe, orbe_corpo]
    return {
        "format_version": "1.16.0",
        "minecraft:geometry": [{
            "description": {"identifier": "geometry.vulpus.bandeira", "texture_width": 64, "texture_height": 64, "visible_bounds_width": 5, "visible_bounds_height": 5, "visible_bounds_offset": [0, 2, 0]},
            "bones": bones,
        }],
    }


# ---------------------------------------------------------------------------------------------------- animações (Molang)
T = "query.life_time"
RAJADA = f"(0.72 + 0.28 * math.sin({T} * 41))"  # o vento vem e vai: a amplitude do tremular sobe e desce devagar


def tremular(ampl_y, ampl_z):
    ossos = {}
    for i in range(SEGMENTOS):
        ossos[f"pano{i + 1}"] = {"rotation": [
            f"math.sin({T} * 140 - {i * 50}) * {ampl_z[i]}",
            f"math.sin({T} * 300 - {i * 60}) * {ampl_y[i]} * {RAJADA}",
            0,
        ]}
    return {"loop": True, "bones": ossos}


def animacoes() -> dict:
    return {
        "format_version": "1.8.0",
        "animations": {
            "animation.vulpus.bandeira.tremular": tremular([6, 9, 12, 14], [1, 1.5, 2, 2.5]),  # bandeira comum
            "animation.vulpus.bandeira.tremular_k": tremular([3, 5, 6.5, 8], [0.8, 1.2, 1.6, 2]),  # Kitsune (o pano já anima por quadros)
            "animation.vulpus.bandeira.kitsune": {"loop": True, "bones": {
                "caudas": {"rotation": [f"math.sin({T} * 220 - 90) * 6", f"math.sin({T} * 300 - 240) * 20", 0]},
                "orelha_e": {"rotation": [0, 0, f"math.pow(math.sin({T} * 70), 24) * 14"]},
                "orelha_d": {"rotation": [0, 0, f"-math.pow(math.sin({T} * 70 + 40), 24) * 14"]},
                "topo": {"rotation": [0, f"{T} * 60", 0], "position": [0, f"math.sin({T} * 120) * 0.6", 0]},
                "orbe": {"rotation": [0, f"{T} * 90", 0], "position": [0, f"math.sin({T} * 160) * 1.5", 0]},
                "orbe_corpo": {"scale": f"1.0 + 0.14 * math.sin({T} * 230)"},
            }},
            # as borlas balançam sempre (bandeira comum e Kitsune), cada uma com a sua fase
            "animation.vulpus.bandeira.balanco": {"loop": True, "bones": {
                "borla_e": {"rotation": [f"math.sin({T} * 120) * 7", 0, f"math.sin({T} * 170 + 30) * 3"]},
                "borla_d": {"rotation": [f"math.sin({T} * 120 + 110) * 7", 0, f"math.sin({T} * 170 + 200) * 3"]},
            }},
        },
    }


# ---------------------------------------------------------------------------------------------------- entidade-cliente e render
def cliente(texturas: dict) -> dict:
    return {
        "format_version": "1.10.0",
        "minecraft:client_entity": {"description": {
            "identifier": "vulpus:bandeira",
            "materials": {"default": "entity_alphatest", "brilho": "entity_emissive_alpha", "brilho_cheio": "entity_emissive"},
            "textures": texturas,
            "geometry": {"default": "geometry.vulpus.bandeira"},
            "animations": {
                "tremular": "animation.vulpus.bandeira.tremular", "tremular_k": "animation.vulpus.bandeira.tremular_k",
                "kitsune": "animation.vulpus.bandeira.kitsune", "balanco": "animation.vulpus.bandeira.balanco",
            },
            "scripts": {"animate": ["balanco", {"tremular": "query.property('vulpus:estilo') == 0"}, {"tremular_k": "query.property('vulpus:estilo') > 0"}, {"kitsune": "query.property('vulpus:estilo') > 0"}]},
            "render_controllers": ["controller.render.vulpus.bandeira", {"controller.render.vulpus.bandeira_kitsune": "query.property('vulpus:estilo') > 0"}],
        }},
    }


def render_controllers(n_cores: int, n_estilos: int) -> dict:
    panos = [f"Texture.c{i}" for i in range(n_cores)] + [f"Texture.k{i + 1}" for i in range(n_estilos)]
    estilos = [f"Texture.k{i + 1}" for i in range(n_estilos)]
    e = "query.property('vulpus:estilo')"
    return {
        "format_version": "1.8.0",
        "render_controllers": {
            # tudo menos o pano Kitsune: mastro, pedestal, travessa, borlas, enfeites. O pano da bandeira comum (estilo 0) também sai daqui.
            "controller.render.vulpus.bandeira": {
                "arrays": {"textures": {"Array.panos": panos}},
                "geometry": "Geometry.default",
                "materials": [{"*": "Material.default"}, {"orbe_corpo": "Material.brilho_cheio"}, {"topo": "Material.brilho"}],
                "textures": [f"Array.panos[{e} > 0 ? {n_cores - 1} + {e} : query.property('vulpus:cor')]"],
                "part_visibility": [
                    {"*": True},
                    *[{f"pano{i + 1}": f"{e} == 0"} for i in range(SEGMENTOS)],
                    {"caudas": False},  # as franjas (franja1..4) ficam visíveis: na bandeira comum a textura delas é transparente
                    {"orelha_e": f"{e} > 0"}, {"orelha_d": f"{e} > 0"}, {"topo": f"{e} > 0"}, {"lanca": f"{e} > 0"}, {"orbe": f"{e} > 0"}, {"orbe_corpo": f"{e} > 0"},
                ],
                "ignore_lighting": True,
            },
            # só o pano Kitsune (com a franja) e as caudas, trocando de quadro com uv_anim; material emissivo (os pixels de brilho levam alpha)
            "controller.render.vulpus.bandeira_kitsune": {
                "arrays": {"textures": {"Array.estilos": estilos}},
                "geometry": "Geometry.default",
                "materials": [{"*": "Material.brilho"}],
                "textures": [f"Array.estilos[math.clamp({e} - 1, 0, {n_estilos - 1})]"],
                "uv_anim": {"offset": [0.0, "math.mod(math.floor(query.life_time * 4), 4) / 4"], "scale": [1.0, 1.0]},
                "part_visibility": [{"*": False}, {"raiz": True}, *[{f"pano{i + 1}": True} for i in range(SEGMENTOS)], {"caudas": f"{e} == 1"}],
                "ignore_lighting": True,
            },
        },
    }


def _json(p: Path, d: dict) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(d, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def escrever(texturas: dict, n_cores: int, n_estilos: int) -> list[Path]:
    saidas = [
        (RP / "models" / "entity" / "bandeira.geo.json", geometria()),
        (RP / "animations" / "bandeira.animation.json", animacoes()),
        (RP / "entity" / "bandeira.entity.json", cliente(texturas)),
        (RP / "render_controllers" / "bandeira.render_controllers.json", render_controllers(n_cores, n_estilos)),
    ]
    for p, d in saidas:
        _json(p, d)
    return [p for p, _ in saidas]
