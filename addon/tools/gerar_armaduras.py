#!/usr/bin/env python3
"""Gera as ARMADURAS cosméticas da VULPUS: Kitsune (redesenhada), Nove Caudas (upgrade visual) e as duas do Booster (Cristal e MikuDayo).

REGRA DE OURO (a mesma da coleção Kitsune): ZERO PAY-TO-WIN. Toda peça tem exatamente os números da sua Netherite (proteção 3/8/6/3,
durabilidade da Netherite - 2); aqui só muda a APARÊNCIA. As ferramentas e a lança Kitsune continuam em kitsune_equip.py.

Por que ficam justas (sem o "inchaço" da armadura padrão): não há `inflate`; cada peça é feita de vários cubos pequenos, com UV por face e
tamanhos fracionários, colados ao corpo (casca base a ~0,2 a 0,45 do corpo) com os detalhes em relevo por cima. Ver armaduras_motor.py.

Uso, a partir de addon/:
    python tools/gerar_armaduras.py --previa      só as pranchas em docs/previas/ (não escreve no pack)
    python tools/gerar_armaduras.py --escrever    escreve geometrias, atlas, attachables, itens, ícones, lang e item_texture.json
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.dont_write_bytecode = True

import armaduras_motor as M  # noqa: E402
import armaduras_temas as T  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
RP, BP = RAIZ / "vulpus_rp", RAIZ / "vulpus_bp"
PREVIAS = RAIZ / "docs" / "previas"
PECAS = ("helmet", "chestplate", "leggings", "boots")

# Números da Netherite (Minecraft Wiki, Bedrock); durabilidade no JSON = usos - 2 (calibrado com a lança oficial). Iguais aos de kitsune_equip.py.
STATS = {
    "helmet": {"protecao": 3, "dur": 406, "slot": "armor_head", "equip": "slot.armor.head"},
    "chestplate": {"protecao": 8, "dur": 591, "slot": "armor_torso", "equip": "slot.armor.chest"},
    "leggings": {"protecao": 6, "dur": 554, "slot": "armor_legs", "equip": "slot.armor.legs"},
    "boots": {"protecao": 3, "dur": 480, "slot": "armor_feet", "equip": "slot.armor.feet"},
}
LAYER_VAR = {"helmet": "helmet_layer_visible", "chestplate": "chest_layer_visible", "leggings": "leg_layer_visible", "boots": "boot_layer_visible"}

# Nomes dos temas e das peças (pt_BR, en_US)
NOMES_TEMA = {
    "kitsune": ("Kitsune", "Kitsune"),
    "caudas": ("Nove Caudas", "Nine Tails"),
    "cristal": ("Cristal Booster", "Booster Crystal"),
    "mikudayo": ("MikuDayo", "MikuDayo"),
    "bocchi": ("Bocchi", "Bocchi"),
    "dragao": ("do Dragão", "Dragon"),
    "cavaleiro": ("de Cavaleiro KNT", "KNT Knight"),
}
NOMES_PECA = {
    "helmet": ("Capacete", "Helmet"), "chestplate": ("Peitoral", "Chestplate"), "leggings": ("Calças", "Leggings"), "boots": ("Botas", "Boots"),
}
# Kitsune guarda os ids e ícones de sempre (vulpus:kitsune_<peça>); os outros usam vulpus:<tema>_<peça>
def ident(tema: str, peca: str) -> str:
    return f"vulpus:{tema}_{peca}"


COR_NOME = {"kitsune": "§c", "caudas": "§6", "cristal": "§d", "mikudayo": "§b", "bocchi": "§d", "dragao": "§5", "cavaleiro": "§6"}


def nome_loc(tema: str, peca: str, idioma: int) -> str:
    """idioma 0 = pt_BR ("Capacete Kitsune"); 1 = en_US ("Kitsune Helmet"), com a cor do tema."""
    if idioma == 1:
        return f"{COR_NOME[tema]}{NOMES_TEMA[tema][1]} {NOMES_PECA[peca][1]}"
    return f"{COR_NOME[tema]}{NOMES_PECA[peca][0]} {NOMES_TEMA[tema][0]}"  # "Capacete do Dragão" (o artigo já está no nome do tema)


def cubos_do_tema(tema: str) -> dict:
    return T.TEMAS[tema]["cubos"]()


def todos_os_cubos(pecas: dict) -> list:
    return [c for p in PECAS for c in pecas[p]]


def atlas_do_tema(tema: str) -> Image.Image:
    return M.atlas(T.PALETAS[tema], T.TEMAS[tema]["forma"])


# ----------------------------------------------------------------------------- geometria e arquivos do pack
def geometrias(tema: str) -> dict:
    pecas = cubos_do_tema(tema)
    return {"format_version": "1.12.0", "minecraft:geometry": [M.geometria(f"geometry.vulpus.{tema}_{p}", pecas[p]) for p in PECAS]}


def arquivo_geo(tema: str) -> Path:
    return RP / "models" / "entity" / ("kitsune_armor.geo.json" if tema == "kitsune" else f"armadura_{tema}.geo.json")


def attachable(tema: str, peca: str) -> dict:
    ident_item = ident(tema, peca) if tema != "kitsune" else f"vulpus:kitsune_{peca}"
    base = {
        "materials": {"default": "armor", "enchanted": "armor_enchanted"},
        "textures": {"default": f"textures/models/armor/{tema}", "enchanted": "textures/misc/enchanted_actor_glint"},
        "geometry": {"default": f"geometry.vulpus.{tema}_{peca}"},
        "scripts": {"parent_setup": f"variable.{LAYER_VAR[peca]} = 0.0;"},
        "render_controllers": ["controller.render.armor"],
    }
    jogador = json.loads(json.dumps(base))
    jogador["identifier"] = ident_item + ".player"
    jogador["item"] = {ident_item: "query.owner_identifier == 'minecraft:player'"}
    jogador["scripts"]["animate"] = ["offset"]
    jogador["animations"] = {"offset": f"animation.armor.{peca}.offset"}
    base["identifier"] = ident_item
    return {
        "padrao": {"format_version": "1.10.0", "minecraft:attachable": {"description": base}},
        "jogador": {"format_version": "1.10.0", "minecraft:attachable": {"description": jogador}},
    }


def id_do_item(tema: str, peca: str) -> str:
    return f"vulpus:kitsune_{peca}" if tema == "kitsune" else ident(tema, peca)


def nome_do_arquivo(tema: str, peca: str) -> str:
    """Nome base dos arquivos de item/attachable/ícone (kitsune_<peça> para a Kitsune, <tema>_<peça> para as outras)."""
    return f"kitsune_{peca}" if tema == "kitsune" else f"{tema}_{peca}"


def json_item(tema: str, peca: str) -> dict:
    s = STATS[peca]
    ident_item = id_do_item(tema, peca)
    arq = nome_do_arquivo(tema, peca)
    comp = {
        "minecraft:icon": {"textures": {"default": f"vulpus_{arq}"}},
        "minecraft:display_name": {"value": f"item.{ident_item}.name"},
        "minecraft:max_stack_size": 1,
        "minecraft:fire_resistant": {"value": True},
        "minecraft:wearable": {"slot": s["equip"], "protection": s["protecao"]},
        "minecraft:durability": {"max_durability": s["dur"]},
        "minecraft:enchantable": {"slot": s["slot"], "value": 15},
        "minecraft:repairable": {"repair_items": [
            {"items": [f"minecraft:netherite_{peca}"], "repair_amount": "context.other->query.remaining_durability"},
            {"items": ["minecraft:netherite_ingot"], "repair_amount": "query.max_durability * 0.25"},
        ]},
        "minecraft:tags": {"tags": ["minecraft:is_armor", "minecraft:trimmable_armors"]},
    }
    # a Armadura do Dragão é CONQUISTADA (forja_dragao.js) e presa ao dono: fica fora do menu do criativo; a equipe entrega por comando
    descricao = {"identifier": ident_item} if tema == "dragao" else {"identifier": ident_item, "menu_category": {"category": "equipment"}}
    return {"format_version": "1.21.60", "minecraft:item": {"description": descricao, "components": comp}}


# ----------------------------------------------------------------------------- ícones 16x16 (silhuetas coloridas pela paleta do tema)
# o = contorno, b = base, h = luz, s = sombra, a = detalhe (cor de acento), g = gema/brilho
ICONE_GRADE = {
    "helmet": [
        "................",
        "......a..a......",
        ".....aoa.ao.....",
        "...oooooooooo...",
        "..obbhhhhhhbbo..",
        "..obhhhhhhhhbo..",
        "..obhbbbbbbhbo..",
        "..oaaaaggaaaao..",
        "..obbbbbbbbbbo..",
        "..obbo....obbo..",
        "..obbo....obbo..",
        "...oo......oo...",
        "................",
        "................",
        "................",
        "................",
    ],
    "chestplate": [
        "................",
        "..oooo....oooo..",
        ".obhhbo..obhhbo.",
        ".obbhbooooobhbo.",
        ".obbhbbbbbbhbbo.",
        ".oabbbbggbbbbao.",
        "..obbbbggbbbbo..",
        "..obbhbbbbhbbo..",
        "..obbhbbbbhbbo..",
        "..oaaaaaaaaaao..",
        "..obbbbbbbbbbo..",
        "..obsbbbbbbsbo..",
        "...oobbbbbboo...",
        ".....oooooo.....",
        "................",
        "................",
    ],
    "leggings": [
        "................",
        "..oooooooooooo..",
        "..oaaaaaaaaaao..",
        "..obbhbbbbhbbo..",
        "..obbhbbbbhbbo..",
        "..obbbo..obbbo..",
        "..obbbo..obbbo..",
        "..obgbo..obgbo..",
        "..obbbo..obbbo..",
        "..obbbo..obbbo..",
        "..obsbo..obsbo..",
        "..obsbo..obsbo..",
        "..oooo....oooo..",
        "................",
        "................",
        "................",
    ],
    "boots": [
        "................",
        "................",
        "................",
        "................",
        "...oooo..oooo...",
        "...obbo..obbo...",
        "...oaao..oaao...",
        "...obbo..obbo...",
        "...obbo..obbo...",
        "..obbbo..obbbo..",
        ".obhbbbo.obhbbbo",
        ".obbbbbo.obbbbbo",
        ".oooooo..oooooo.",
        "................",
        "................",
        "................",
    ],
}


def icone(tema: str, peca: str) -> Image.Image:
    p = T.PALETAS[tema]
    cores = {
        "o": p["dark"][0], "b": p["lac"][2], "h": p["lac"][3], "s": p["lac"][1],
        "a": p["metal"][2] if tema in ("kitsune", "caudas", "cristal") else p["cloth"][2],
        "g": p["gem"][2],
    }
    if tema == "caudas":
        cores.update({"b": p["lac"][2], "h": p["lac"][3], "s": p["lac"][1], "o": p["metal"][0], "a": p["metal"][2], "g": p["cloth"][2]})
    if tema == "mikudayo":
        cores.update({"b": p["lac"][2], "h": p["cloth"][3], "s": p["lac"][0], "a": p["cloth"][2], "g": p["accent"][2], "o": p["dark"][0]})
    if tema == "bocchi":
        cores.update({"b": p["cloth"][2], "h": p["cloth"][3], "s": p["cloth"][1], "a": p["pearl"][2], "g": p["accent"][2], "o": p["dark"][0]})
    if tema == "cavaleiro":
        cores.update({"b": p["lac"][2], "h": p["lac"][3], "s": p["lac"][1], "a": p["metal"][2], "g": p["accent"][2], "o": p["dark"][0]})
    if tema == "dragao":
        cores.update({"b": p["lac"][2], "h": p["lac"][3], "s": p["lac"][1], "a": p["pearl"][2], "g": p["accent"][2], "o": p["dark"][0]})
    im = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    for y, linha in enumerate(ICONE_GRADE[peca]):
        for x, ch in enumerate(linha[:16]):
            if ch in cores:
                im.putpixel((x, y), cores[ch] + (255,))
    return im


# ----------------------------------------------------------------------------- prévias
def prancha(temas: list[str]) -> Image.Image:
    vistas = (0, 35, 180)
    w, h = 220, 400
    folha = Image.new("RGBA", (w * len(vistas), h * len(temas)), (30, 30, 40, 255))
    for r, tema in enumerate(temas):
        cubos = todos_os_cubos(cubos_do_tema(tema))
        at = atlas_do_tema(tema)
        for i, yaw in enumerate(vistas):
            folha.alpha_composite(M.desenhar(cubos, at, yaw, largura=w, altura=h, escala=10.5), (w * i, h * r))
    return folha


def _json(p: Path, d) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(d, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def escrever_lang() -> None:
    for arq, idx in (("pt_BR.lang", 0), ("en_US.lang", 1)):
        p = RP / "texts" / arq
        raw = p.read_bytes()
        bom = raw.startswith(b"\xef\xbb\xbf")
        marcas = tuple(f"item.{id_do_item(t, pc)}.name=" for t in T.TEMAS for pc in PECAS)
        linhas = [ln for ln in raw.decode("utf-8-sig").splitlines() if not ln.startswith(marcas)]
        for t in T.TEMAS:
            for pc in PECAS:
                linhas.append(f"item.{id_do_item(t, pc)}.name={nome_loc(t, pc, idx)}")
        p.write_bytes((b"\xef\xbb\xbf" if bom else b"") + ("\n".join(linhas) + "\n").encode("utf-8"))


def escrever() -> None:
    for tema in T.TEMAS:
        _json(arquivo_geo(tema), geometrias(tema))
        destino = RP / "textures" / "models" / "armor" / f"{tema}.png"
        destino.parent.mkdir(parents=True, exist_ok=True)
        atlas_do_tema(tema).save(destino)
        for peca in PECAS:
            att = attachable(tema, peca)
            base = nome_do_arquivo(tema, peca)
            _json(RP / "attachables" / f"{base}.json", att["padrao"])
            _json(RP / "attachables" / f"{base}.player.json", att["jogador"])
            _json(BP / "items" / f"{base}.json", json_item(tema, peca))
            if tema != "kitsune":  # os ícones da Kitsune são os de sempre (kitsune_equip.py)
                icone(tema, peca).save(RP / "textures" / "vulpus" / "itens" / f"{base}.png")
    # item_texture.json
    it = RP / "textures" / "item_texture.json"
    raw = it.read_bytes()
    bom = raw.startswith(b"\xef\xbb\xbf")
    d = json.loads(raw.decode("utf-8-sig"))
    for tema in T.TEMAS:
        if tema == "kitsune":
            continue
        for peca in PECAS:
            d["texture_data"][f"vulpus_{tema}_{peca}"] = {"textures": f"textures/vulpus/itens/{tema}_{peca}"}
    it.write_bytes((b"\xef\xbb\xbf" if bom else b"") + json.dumps(d, indent=2).encode("utf-8"))
    escrever_lang()
    # as camadas 64x64 antigas da Kitsune não são mais usadas
    for velho in (RP / "textures" / "models" / "armor" / "kitsune_1.png", RP / "textures" / "models" / "armor" / "kitsune_2.png"):
        if velho.exists():
            velho.unlink()
    print("armaduras escritas:", ", ".join(T.TEMAS))


def escrever_tema(tema: str) -> None:
    """Escreve SÓ os arquivos de um tema e acrescenta as linhas dele no lang e no item_texture, sem tocar nos outros temas (o gerador completo
    não reproduz byte a byte os arquivos já enviados)."""
    _json(arquivo_geo(tema), geometrias(tema))
    destino = RP / "textures" / "models" / "armor" / f"{tema}.png"
    destino.parent.mkdir(parents=True, exist_ok=True)
    atlas_do_tema(tema).save(destino)
    for peca in PECAS:
        att = attachable(tema, peca)
        base = nome_do_arquivo(tema, peca)
        _json(RP / "attachables" / f"{base}.json", att["padrao"])
        _json(RP / "attachables" / f"{base}.player.json", att["jogador"])
        _json(BP / "items" / f"{base}.json", json_item(tema, peca))
        icone(tema, peca).save(RP / "textures" / "vulpus" / "itens" / f"{base}.png")
    it = RP / "textures" / "item_texture.json"
    raw = it.read_bytes()
    bom = raw.startswith(b"\xef\xbb\xbf")
    d = json.loads(raw.decode("utf-8-sig"))
    for peca in PECAS:
        d["texture_data"][f"vulpus_{tema}_{peca}"] = {"textures": f"textures/vulpus/itens/{tema}_{peca}"}
    it.write_bytes((b"\xef\xbb\xbf" if bom else b"") + json.dumps(d, indent=2).encode("utf-8"))
    for arq, idx in (("pt_BR.lang", 0), ("en_US.lang", 1)):
        p = RP / "texts" / arq
        raw = p.read_bytes()
        bom = raw.startswith(b"\xef\xbb\xbf")
        marcas = tuple(f"item.{id_do_item(tema, pc)}.name=" for pc in PECAS)
        linhas = [ln for ln in raw.decode("utf-8-sig").splitlines() if not ln.startswith(marcas)]
        linhas += [f"item.{id_do_item(tema, pc)}.name={nome_loc(tema, pc, idx)}" for pc in PECAS]
        p.write_bytes((b"\xef\xbb\xbf" if bom else b"") + ("\n".join(linhas) + "\n").encode("utf-8"))
    print("tema escrito:", tema)


def main() -> None:
    PREVIAS.mkdir(parents=True, exist_ok=True)
    prancha(list(T.TEMAS)).save(PREVIAS / "armaduras.png")
    print("prévia em", PREVIAS / "armaduras.png")
    if "--escrever" in sys.argv:
        escrever()
    elif "--tema" in sys.argv:
        escrever_tema(sys.argv[sys.argv.index("--tema") + 1])


if __name__ == "__main__":
    main()
