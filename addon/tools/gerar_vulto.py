"""Gera o visual dos Observadores (entidade vulpus:vulto): geometria de jogador Slim, animações, render controller, entidade de cliente e as quatro peles.

Uso, a partir da pasta addon/:
    python tools/gerar_vulto.py "C:/caminho/das/skins"      # pasta com 4 PNGs de skin Slim (64x64)

Confere cada skin (64x64, RGBA, braços de 3 px = modelo Slim) ANTES de copiar; recusa skin fora do padrão. Os PNGs são regravados sem metadados
em vulpus_rp/textures/entity/observador/observador_1..4.png (nomes neutros). O comportamento (script) fica em sistemas/observadores.js.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from PIL import Image

ADDON = Path(__file__).resolve().parent.parent
RP = ADDON / "vulpus_rp"
SAIDA_TEX = RP / "textures" / "entity" / "observador"
NOME_PELE = "textures/entity/observador/observador_{}"


def e_slim(im: Image.Image) -> bool:
    """Modelo Slim: braços de 3 px. As duas últimas colunas das faces do braço (x 54-55 do direito, 46-47 do esquerdo) ficam transparentes."""
    a = im.convert("RGBA")
    return all(a.getpixel((x, y))[3] == 0 for x in (54, 55) for y in range(20, 32)) and all(a.getpixel((x, y))[3] == 0 for x in (46, 47) for y in range(52, 64))


def pele_valida(caminho: Path) -> tuple[bool, str]:
    im = Image.open(caminho)
    if im.format != "PNG":
        return False, f"formato {im.format} (esperado PNG)"
    if im.size != (64, 64):
        return False, f"tamanho {im.size} (esperado 64x64)"
    if not e_slim(im):
        return False, "não é modelo Slim (braços com 4 px)"
    return True, "ok"


def cubo(origem, tamanho, uv, inflar=0.0):
    c = {"origin": origem, "size": tamanho, "uv": uv}
    if inflar:
        c["inflate"] = inflar
    return c


def geometria() -> dict:
    """Jogador Slim completo (64x64) com os mesmos nomes de osso do jogador (head, hat, body, jacket, rightArm, rightSleeve...)."""
    ossos = [
        {"name": "body", "pivot": [0, 24, 0], "cubes": [cubo([-4, 12, -2], [8, 12, 4], [16, 16])]},
        {"name": "jacket", "parent": "body", "pivot": [0, 24, 0], "cubes": [cubo([-4, 12, -2], [8, 12, 4], [16, 32], 0.25)]},
        {"name": "head", "pivot": [0, 24, 0], "cubes": [cubo([-4, 24, -4], [8, 8, 8], [0, 0])]},
        {"name": "hat", "parent": "head", "pivot": [0, 24, 0], "cubes": [cubo([-4, 24, -4], [8, 8, 8], [32, 0], 0.5)]},
        {"name": "rightArm", "pivot": [-5, 21.5, 0], "cubes": [cubo([-8, 12, -2], [3, 12, 4], [40, 16])]},
        {"name": "rightSleeve", "parent": "rightArm", "pivot": [-5, 21.5, 0], "cubes": [cubo([-8, 12, -2], [3, 12, 4], [40, 32], 0.25)]},
        {"name": "leftArm", "pivot": [5, 21.5, 0], "cubes": [cubo([5, 12, -2], [3, 12, 4], [32, 48])]},
        {"name": "leftSleeve", "parent": "leftArm", "pivot": [5, 21.5, 0], "cubes": [cubo([5, 12, -2], [3, 12, 4], [48, 48], 0.25)]},
        {"name": "rightLeg", "pivot": [-1.9, 12, 0], "cubes": [cubo([-3.9, 0, -2], [4, 12, 4], [0, 16])]},
        {"name": "rightPants", "parent": "rightLeg", "pivot": [-1.9, 12, 0], "cubes": [cubo([-3.9, 0, -2], [4, 12, 4], [0, 32], 0.25)]},
        {"name": "leftLeg", "pivot": [1.9, 12, 0], "cubes": [cubo([-0.1, 0, -2], [4, 12, 4], [16, 48])]},
        {"name": "leftPants", "parent": "leftLeg", "pivot": [1.9, 12, 0], "cubes": [cubo([-0.1, 0, -2], [4, 12, 4], [0, 48], 0.25)]},
    ]
    return {
        "format_version": "1.12.0",
        "minecraft:geometry": [
            {
                "description": {"identifier": "geometry.vulpus.vulto", "texture_width": 64, "texture_height": 64, "visible_bounds_width": 2, "visible_bounds_height": 2.5, "visible_bounds_offset": [0, 1.25, 0]},
                "bones": ossos,
            }
        ],
    }


def animacoes() -> dict:
    """Andar/correr (ciclo fechado: 360 graus por volta), parado (respiração mínima), agachado (postura de jogador) e olhar (cabeça segue o ângulo do corpo)."""

    def ciclo(duracao: float, perna: float, braco: float) -> dict:
        w = round(360 / duracao, 2)
        s = f"math.sin(query.anim_time * {w})"
        return {
            "loop": True,
            "animation_length": duracao,
            "bones": {
                "rightLeg": {"rotation": [f"{s} * {perna}", 0, 0]},
                "leftLeg": {"rotation": [f"-{s} * {perna}", 0, 0]},
                "rightArm": {"rotation": [f"-{s} * {braco}", 0, 0]},
                "leftArm": {"rotation": [f"{s} * {braco}", 0, 0]},
                "body": {"rotation": [0, f"{s} * 2.5", 0]},
            },
        }

    return {
        "format_version": "1.8.0",
        "animations": {
            "animation.vulpus.vulto.andar": ciclo(0.9, 38, 34),
            "animation.vulpus.vulto.correr": {**ciclo(0.55, 52, 58), "bones": {**ciclo(0.55, 52, 58)["bones"], "body": {"rotation": [8, "math.sin(query.anim_time * 654.55) * 3", 0]}}},
            "animation.vulpus.vulto.parado": {
                "loop": True,
                "bones": {
                    "rightArm": {"rotation": [0, 0, "2 + math.sin(query.life_time * 70) * 1.2"]},
                    "leftArm": {"rotation": [0, 0, "-2 - math.sin(query.life_time * 70) * 1.2"]},
                    "body": {"rotation": ["math.sin(query.life_time * 70) * 0.5", 0, 0]},
                },
            },
            "animation.vulpus.vulto.agachado": {
                "loop": True,
                "bones": {
                    "body": {"rotation": [26, 0, 0], "position": [0, -3, 0]},
                    "head": {"position": [0, -3.4, -3.2]},
                    "rightArm": {"rotation": [28, 0, 0], "position": [0, -3, -3]},
                    "leftArm": {"rotation": [28, 0, 0], "position": [0, -3, -3]},
                    "rightLeg": {"rotation": [-6, 0, 0], "position": [0, 0, 3.5]},
                    "leftLeg": {"rotation": [-6, 0, 0], "position": [0, 0, 3.5]},
                },
            },
            "animation.vulpus.vulto.olhar": {
                "loop": True,
                "bones": {"head": {"rotation": ["math.clamp(query.target_x_rotation, -50, 50)", "math.clamp(query.target_y_rotation, -70, 70)", 0]}},
            },
        },
    }


def controlador() -> dict:
    return {
        "format_version": "1.8.0",
        "render_controllers": {
            "controller.render.vulpus.vulto": {
                "arrays": {"textures": {"Array.peles": ["Texture.p0", "Texture.p1", "Texture.p2", "Texture.p3"]}},
                "geometry": "Geometry.default",
                "materials": [{"*": "Material.default"}],
                "textures": ["Array.peles[query.property('vulpus:pele')]"],
            }
        },
    }


def entidade_cliente() -> dict:
    """Cliente: quatro peles escolhidas pela propriedade vulpus:pele; o movimento vem da propriedade vulpus:movimento (o script a muda, então a animação não depende de a engine medir a velocidade)."""
    return {
        "format_version": "1.10.0",
        "minecraft:client_entity": {
            "description": {
                "identifier": "vulpus:vulto",
                "materials": {"default": "entity_alphatest"},
                "textures": {f"p{i}": NOME_PELE.format(i + 1) for i in range(4)},
                "geometry": {"default": "geometry.vulpus.vulto"},
                "animations": {
                    "parado": "animation.vulpus.vulto.parado",
                    "andar": "animation.vulpus.vulto.andar",
                    "correr": "animation.vulpus.vulto.correr",
                    "agachado": "animation.vulpus.vulto.agachado",
                    "olhar": "animation.vulpus.vulto.olhar",
                },
                "scripts": {
                    "animate": [
                        "olhar",
                        {"parado": "query.property('vulpus:movimento') == 0"},
                        {"andar": "query.property('vulpus:movimento') == 1"},
                        {"agachado": "query.property('vulpus:movimento') == 2"},
                        {"correr": "query.property('vulpus:movimento') == 3"},
                    ]
                },
                "render_controllers": ["controller.render.vulpus.vulto"],
            }
        },
    }


def gravar(caminho: Path, dados: dict) -> None:
    caminho.parent.mkdir(parents=True, exist_ok=True)
    caminho.write_text(json.dumps(dados, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print("gerado", caminho.relative_to(ADDON))


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    pasta = Path(sys.argv[1])
    skins = sorted(p for p in pasta.glob("*.png"))
    if len(skins) != 4:
        print(f"Esperava 4 PNGs em {pasta}, achei {len(skins)}.")
        return 1
    for p in skins:
        ok, motivo = pele_valida(p)
        print(f"  {p.name}: {motivo}")
        if not ok:
            return 1
    SAIDA_TEX.mkdir(parents=True, exist_ok=True)
    for i, p in enumerate(skins, 1):
        Image.open(p).convert("RGBA").save(SAIDA_TEX / f"observador_{i}.png", optimize=True)  # regravado: sem metadados, mesmo tamanho e transparência
        print("pele", i, "->", (SAIDA_TEX / f"observador_{i}.png").relative_to(ADDON))
    gravar(RP / "models" / "entity" / "vulto.geo.json", geometria())
    gravar(RP / "animations" / "vulto.animation.json", animacoes())
    gravar(RP / "render_controllers" / "vulto.render_controllers.json", controlador())
    gravar(RP / "entity" / "vulto.entity.json", entidade_cliente())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
