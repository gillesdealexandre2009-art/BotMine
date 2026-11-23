#!/usr/bin/env python3
"""Gera as ARMAS 3D cosméticas da VULPUS: espada, machado, picareta, pá, enxada e lança dos temas Kitsune, Nove Caudas, Cristal, MikuDayo e Bocchi.

REGRA DE OURO (a mesma da armadura): ZERO PAY-TO-WIN. Cada item tem exatamente os números da sua Netherite (os JSON dos itens Kitsune já existentes
são copiados campo a campo, só trocando o nome do tema); aqui só muda a APARÊNCIA: um modelo 3D de verdade na mão e um ícone no inventário.

Técnica (aprendida com o pacote "3D Utilities"): attachable com geometria própria, osso `pole` e animação de empunhar para a 1ª e a 3ª pessoa;
os modelos são feitos do zero (cubos fracionários com UV por face, ver armas3d_base.py e armas3d_designs.py).

Uso, a partir de addon/:
    python tools/gerar_armas3d.py --previa      só as folhas de conferência por tema em docs/previas/tema_<tema>.png
    python tools/gerar_armas3d.py --escrever    escreve geometrias, atlas, attachables, animações, itens, ícones, lang e item_texture.json
NOTA: depois disto, NÃO rode `kitsune_equip.py --escrever` (ele recriaria os ícones planos e o attachable antigo da lança Kitsune).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.dont_write_bytecode = True

import armas3d_base as B  # noqa: E402
import armas3d_designs as D  # noqa: E402
import armaduras_motor as M  # noqa: E402
import gerar_armaduras as GA  # noqa: E402
import gerar_bandeira as GB  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
RP, BP = RAIZ / "vulpus_rp", RAIZ / "vulpus_bp"
PREVIAS = RAIZ / "docs" / "previas"

NOMES_TIPO = {
    "sword": ("Espada", "Sword"), "axe": ("Machado", "Axe"), "pickaxe": ("Picareta", "Pickaxe"),
    "shovel": ("Pá", "Shovel"), "hoe": ("Enxada", "Hoe"), "spear": ("Lança", "Spear"),
}
# Armas com a cabeça só de um lado (gume em +z no desenho) precisam ser ESPELHADAS em z na hora de ir para a mão: no quadro da mão o gume tem de ficar
# para a frente (-z). Antes só a espada era espelhada, e ela é simétrica (espelhar quase não muda nada); o machado e a enxada, que são assimétricos,
# ficavam com o gume para trás. Picareta, pá e lança são simétricas em z e não precisam.
ESPELHAR_Z = ("sword", "axe", "hoe")

# Variáveis que o PRÓPRIO JOGO calcula para quem segura uma lança (o item tem `minecraft:kinetic_weapon`; são as mesmas que a lança oficial usa): o giro de
# apontar/carregar e o avanço do golpe. Sem elas a lança fica numa pose parada e nunca "aponta" para ninguém.
VAR_1P = "c.owning_entity->v.fp_melee_spear_use_attachable_rotation_z + c.owning_entity->v.fp_melee_spear_attack_attachable_rotation_z"
VAR_3P_GIRO = "c.owning_entity->v.tp_melee_spear_use_attachable_rotation_z"
VAR_3P_AVANCO = "c.owning_entity->v.tp_melee_spear_attack_attachable_position_z"
# sinal do giro de apontar na 1ª pessoa: se no jogo a lança abaixar em vez de subir ao carregar, troque para -1 e rode o gerador de novo
SINAL_APONTAR_1P = 1
# o recuo/avanço do golpe (a animação "hit" da lança oficial: o osso anda em z e toca o som de acerto)
GOLPE_LANCA = {"0.0": [0, 0, 0], "0.05": [0, 0, 1.5], "0.1": [0, 0, 7.5], "0.2": [0, 0, 6.0], "0.5": [0, 0, 0]}
CONTROLADOR_GOLPE = "controller.animation.vulpus.arma.spear.hit"

# bandeira que acompanha cada tema na folha de conferência (a Kitsune usa a Nove Caudas, que é a mais próxima)
BANDEIRA_DO_TEMA = {"kitsune": "caudas", "caudas": "caudas", "cristal": "booster", "mikudayo": "mikudayo", "bocchi": "bocchi", "cavaleiro": "knt"}


def arquivo(tema: str, tipo: str) -> str:
    return f"kitsune_{tipo}" if tema == "kitsune" else f"{tema}_{tipo}"


def ident(tema: str, tipo: str) -> str:
    return f"vulpus:{arquivo(tema, tipo)}"


def nome_loc(tema: str, tipo: str, idioma: int) -> str:
    return f"{GA.COR_NOME[tema]}{NOMES_TIPO[tipo][idioma]} {GA.NOMES_TEMA[tema][idioma]}" if idioma == 0 else f"{GA.COR_NOME[tema]}{GA.NOMES_TEMA[tema][1]} {NOMES_TIPO[tipo][1]}"


# ----------------------------------------------------------------------------- arquivos do pack
def geometrias(tema: str) -> dict:
    geos = []
    for tipo in D.TIPOS:
        g = B.geometria_arma_v2(f"geometry.vulpus.arma_{tema}_{tipo}", D.cubos(tema, tipo), D.GRIP_Y[tipo], tipo in ESPELHAR_Z, D.INCLINACAO_3P[tipo])["minecraft:geometry"][0]
        geos.append(g)
    return {"format_version": "1.12.0", "minecraft:geometry": geos}


def attachable(tema: str, tipo: str) -> dict:
    lanca = tipo == "spear"
    return {
        "format_version": "1.10.0",
        "minecraft:attachable": {"description": {
            "identifier": ident(tema, tipo),
            "materials": {"default": "entity_alphatest", "enchanted": "entity_alphatest_glint"},
            "textures": {"default": f"textures/entity/armas/{tema}", "enchanted": "textures/misc/enchanted_item_glint"},
            "geometry": {"default": f"geometry.vulpus.arma_{tema}_{tipo}"},
            "animations": {
                "empunhar_primeira_pessoa": f"animation.vulpus.arma.{tipo}.primeira_pessoa",
                "empunhar_terceira_pessoa": f"animation.vulpus.arma.{tipo}.terceira_pessoa",
                **({"hit": "animation.vulpus.arma.spear.hit", "hit_controller": CONTROLADOR_GOLPE} if lanca else {}),
            },
            "scripts": {"animate": [{"empunhar_primeira_pessoa": "c.is_first_person"}, {"empunhar_terceira_pessoa": "!c.is_first_person"}, *(["hit_controller"] if lanca else [])]},
            **({"sound_effects": {"hit": "item.spear.hit"}} if lanca else {}),
            "render_controllers": ["controller.render.item_default"],
        }},
    }


# posição e rotação do osso `root_item` na mão: os valores do pacote Kuro no Michi (empunhadura na origem; a posição leva a origem até a mão e a rotação
# deita a arma para a frente); a escala vem de D.ESCALA_MAO. As duas animações são escolhidas direto no attachable, sem controlador.
def animacoes() -> dict:
    anims = {}
    for tipo in D.TIPOS:
        s = D.ESCALA_MAO[tipo]
        rot, pos = D.POSE_MAO[D.POSE_DO_TIPO[tipo]]["1p"]
        # 3ª pessoa: vale o osso `item_3p` (preso ao braço); 1ª pessoa: vale o `root_item` (osso solto). Cada vista esconde o osso da outra.
        terceira = {"item_3p": {"scale": s}, "root_item": {"scale": 0}}
        primeira = {"root_item": {"rotation": rot, "position": pos, "scale": D.ESCALA_1P[tipo]}, "item_3p": {"scale": 0}}
        if tipo == "spear":
            # a lança segue as variáveis do jogo: apontar/carregar gira a arma e o golpe a faz avançar (como na lança oficial)
            primeira["root_item"]["rotation"] = [rot[0], rot[1], f"{rot[2]} + {SINAL_APONTAR_1P} * ({VAR_1P})"]
            terceira["item_3p"]["rotation"] = [0, 0, f"-({VAR_3P_GIRO})"]
            terceira["item_3p"]["position"] = [0, 0, VAR_3P_AVANCO]
        anims[f"animation.vulpus.arma.{tipo}.terceira_pessoa"] = {"loop": True, "bones": terceira}
        anims[f"animation.vulpus.arma.{tipo}.primeira_pessoa"] = {"loop": True, "bones": primeira}
    anims["animation.vulpus.arma.spear.hit"] = {
        "loop": False, "animation_length": 0.5, "override_previous_animation": False,
        "bones": {"root_item": {"position": GOLPE_LANCA}, "item_3p": {"position": GOLPE_LANCA}},
        "sound_effects": {"0.0": {"effect": "hit"}},
    }
    return {"format_version": "1.10.0", "animations": anims}


def controlador_golpe() -> dict:
    """Controlador do golpe da lança: quando o jogo diz que a lança acabou de acertar (até 5 ticks depois), toca a animação `hit` e volta ao normal."""
    return {
        "format_version": "1.10.0",
        "animation_controllers": {CONTROLADOR_GOLPE: {
            "initial_state": "default",
            "states": {
                "default": {"transitions": [{"hit": "c.owning_entity->query.ticks_since_last_kinetic_weapon_hit >= 0.0 && c.owning_entity->query.ticks_since_last_kinetic_weapon_hit <= 5.0"}]},
                "hit": {"animations": ["hit"], "transitions": [{"default": "query.all_animations_finished"}]},
            },
        }},
    }


def json_item(tema: str, tipo: str) -> dict:
    """Cópia do item Kitsune (mesmos números da Netherite) com o nome do tema trocado."""
    base = json.loads((BP / "items" / f"kitsune_{tipo}.json").read_text(encoding="utf-8"))
    texto = json.dumps(base, ensure_ascii=False).replace("kitsune_", f"{tema}_")
    return json.loads(texto)


# ----------------------------------------------------------------------------- ícones 16x16 a partir do próprio modelo
FUNDO = (34, 36, 52)


def _render_lado(tema: str, tipo: str) -> Image.Image:
    cubos = D.cubos(tema, tipo)
    ys = [c["o"][1] for c in cubos] + [c["o"][1] + c["s"][1] for c in cubos]
    dy = (min(ys) + max(ys)) / 2 - 17
    cs = [{**c, "o": (c["o"][0], c["o"][1] - dy, c["o"][2]), "p": (c["p"][0], c["p"][1] - dy, c["p"][2]) if c["p"] else None} for c in cubos]
    im = M.desenhar(cs, B.atlas_arma(tema), 90, largura=420, altura=420, escala=11.0, pitch=0, com_base=False).copy()
    px = im.load()
    for y in range(im.height):
        for x in range(im.width):
            if px[x, y][:3] == FUNDO:
                px[x, y] = (0, 0, 0, 0)
    return im


def icone(tema: str, tipo: str) -> Image.Image:
    im = _render_lado(tema, tipo).rotate(-45, expand=True, resample=Image.BICUBIC)
    caixa = im.getbbox()
    im = im.crop(caixa)
    escala = min(14 / im.width, 14 / im.height)
    novo = im.resize((max(1, round(im.width * escala)), max(1, round(im.height * escala))), Image.BOX)
    px = novo.load()
    for y in range(novo.height):
        for x in range(novo.width):
            r, g, b, a = px[x, y]
            px[x, y] = (r, g, b, 255) if a > 110 else (0, 0, 0, 0)
    saida = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    ox, oy = (16 - novo.width) // 2, (16 - novo.height) // 2
    saida.alpha_composite(novo, (ox, oy))
    # contorno escuro de 1 px
    base = saida.copy()
    cont = (24, 20, 30, 255)
    for y in range(16):
        for x in range(16):
            if base.getpixel((x, y))[3] == 0:
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < 16 and 0 <= ny < 16 and base.getpixel((nx, ny))[3]:
                        saida.putpixel((x, y), cont)
                        break
    return saida


# ----------------------------------------------------------------------------- folha de conferência por tema
def folha_tema(tema: str) -> Image.Image:
    titulo = f"{GA.NOMES_TEMA[tema][0]}"
    # armadura (3 vistas)
    arm = GA.prancha([tema]).convert("RGBA")
    # armas (6 tipos, 2 vistas cada)
    L, A = 170, 330
    armas = Image.new("RGBA", (L * 6, A * 2), (34, 36, 52, 255))
    at = B.atlas_arma(tema)
    for i, tipo in enumerate(D.TIPOS):
        cubos = D.cubos(tema, tipo)
        dy = 3 if tipo == "spear" else 0
        cs = [{**c, "o": (c["o"][0], c["o"][1] - dy, c["o"][2]), "p": (c["p"][0], c["p"][1] - dy, c["p"][2]) if c["p"] else None} for c in cubos]
        for j, yaw in enumerate((90, 45)):
            armas.alpha_composite(M.desenhar(cs, at, yaw, largura=L, altura=A, escala=8.2, pitch=0, com_base=False), (i * L, j * A))
    # ícones do inventário (ampliados)
    icones = Image.new("RGBA", (6 * 112, 112), (34, 36, 52, 255))
    for i, tipo in enumerate(D.TIPOS):
        ic = icone(tema, tipo).resize((96, 96), Image.NEAREST)
        icones.alpha_composite(ic, (i * 112 + 8, 8))
    # bandeira
    estilo = next(e for e in GB.ESTILOS if e[0] == BANDEIRA_DO_TEMA[tema])
    tex = GB.textura_kitsune(estilo)
    band = Image.new("RGBA", (2 * 184, 284), (34, 36, 52, 255))
    for k in range(2):  # dois quadros da animação, em dobro
        v = GB.vista_kitsune(tex, estilo, k)
        band.alpha_composite(v.resize((v.width * 2, v.height * 2), Image.NEAREST), (k * 184, 4))
    largura = max(arm.width + band.width + 20, armas.width)
    folha = Image.new("RGBA", (largura, 34 + arm.height + 20 + armas.height + 20 + icones.height), (24, 24, 36, 255))
    d = ImageDraw.Draw(folha)
    d.text((10, 10), f"Tema {titulo}: armadura, bandeira (2 quadros), ferramentas (de lado e em 3/4) e icones do inventario", fill=(255, 236, 214, 255))
    folha.alpha_composite(arm, (0, 34))
    folha.alpha_composite(band, (arm.width + 10, 34))
    y = 34 + arm.height + 20
    folha.alpha_composite(armas, (0, y))
    folha.alpha_composite(icones, (0, y + armas.height + 20))
    return folha


# ----------------------------------------------------------------------------- escrita
def _json(p: Path, d) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(d, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def escrever_lang() -> None:
    for arq, idx in (("pt_BR.lang", 0), ("en_US.lang", 1)):
        p = RP / "texts" / arq
        raw = p.read_bytes()
        bom = raw.startswith(b"\xef\xbb\xbf")
        marcas = tuple(f"item.{ident(t, tp)}.name=" for t in D.TEMAS for tp in D.TIPOS)
        linhas = [ln for ln in raw.decode("utf-8-sig").splitlines() if not ln.startswith(marcas)]
        for t in D.TEMAS:
            for tp in D.TIPOS:
                linhas.append(f"item.{ident(t, tp)}.name={nome_loc(t, tp, idx)}")
        p.write_bytes((b"\xef\xbb\xbf" if bom else b"") + ("\n".join(linhas) + "\n").encode("utf-8"))


def escrever() -> None:
    _json(RP / "animations" / "arma3d.animation.json", animacoes())
    _json(RP / "animation_controllers" / "arma3d_lanca.animation_controllers.json", controlador_golpe())
    velho = RP / "animation_controllers" / "arma3d.animation_controllers.json"  # o controlador antigo não é mais usado
    if velho.exists():
        velho.unlink()
    it = RP / "textures" / "item_texture.json"
    raw = it.read_bytes()
    bom = raw.startswith(b"\xef\xbb\xbf")
    dados = json.loads(raw.decode("utf-8-sig"))
    for tema in temas_pedidos():
        _json(RP / "models" / "entity" / f"armas3d_{tema}.geo.json", geometrias(tema))
        destino = RP / "textures" / "entity" / "armas" / f"{tema}.png"
        destino.parent.mkdir(parents=True, exist_ok=True)
        B.atlas_arma(tema).save(destino)
        for tipo in D.TIPOS:
            arq = arquivo(tema, tipo)
            _json(RP / "attachables" / f"{arq}.json", attachable(tema, tipo))
            if tema != "kitsune":
                _json(BP / "items" / f"{arq}.json", json_item(tema, tipo))
                dados["texture_data"][f"vulpus_{arq}"] = {"textures": f"textures/vulpus/itens/{arq}"}
            icone(tema, tipo).save(RP / "textures" / "vulpus" / "itens" / f"{arq}.png")
    it.write_bytes((b"\xef\xbb\xbf" if bom else b"") + json.dumps(dados, indent=2).encode("utf-8"))
    escrever_lang()
    print("armas 3D escritas:", ", ".join(D.TEMAS))


def temas_pedidos() -> tuple:
    for a in sys.argv:
        if a.startswith("--temas="):
            return tuple(t for t in a[8:].split(",") if t in D.TEMAS)
    return D.TEMAS


def main() -> None:
    PREVIAS.mkdir(parents=True, exist_ok=True)
    for tema in temas_pedidos():
        folha_tema(tema).save(PREVIAS / f"tema_{tema}.png")
    print("folhas em", PREVIAS)
    if "--escrever" in sys.argv:
        escrever()


if __name__ == "__main__":
    main()
