"""Gera os 3 discos musicais da VULPUS: áudio (OGG Vorbis), sons registrados, itens `minecraft:record`, ícones 16x16, textos e catálogo.

Uso:  python tools/gerar_discos.py --origem "C:/pasta/com/as/musicas" [--escrever]

- Os arquivos que já são Vorbis entram como estão; os que são Opus (o Bedrock não toca Opus de forma confiável) são convertidos para Vorbis
  com o ffmpeg, SEM cortar nada. A duração gravada no item é a medida no arquivo final com o ffprobe, não um número chutado.
- Sem --escrever só mostra o que faria.
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

from PIL import Image

RAIZ = Path(__file__).resolve().parent.parent
BP = RAIZ / "vulpus_bp"
RP = RAIZ / "vulpus_rp"

# id, título no jogo, arquivo de origem (começo do nome), sinal do comparador, paleta do ícone
DISCOS = [
    {"id": "laco_ambar", "nome": "Laço de Âmbar", "origem": "Aliança", "sinal": 12, "paleta": "ambar", "quem": "Aliança — Tribalistas"},
    {"id": "ecos_cidade", "nome": "Ecos da Cidade", "origem": "Poesia Acústica", "sinal": 13, "paleta": "violeta", "quem": "Poesia Acústica #2 — Sobre Nós"},
    {"id": "canto_aguas", "nome": "Canto das Águas", "origem": "Taka - Maré", "sinal": 14, "paleta": "agua", "quem": "Taka — Maré (feat. Anny)"},
    # guardiões dos andares 4, 5 e 6
    {"id": "brisa_timida", "nome": "Brisa Tímida", "origem": "7. Fontes", "sinal": 1, "paleta": "brisa", "quem": "Um Pouco Tímido — Fontes"},
    {"id": "ultima_danca", "nome": "Última Dança", "origem": "Link do Zap", "sinal": 2, "paleta": "danca", "quem": "a última dança — Link do Zap & Pluglip"},
    {"id": "pedido_onix", "nome": "Pedido de Ônix", "origem": "03. Baco", "sinal": 3, "paleta": "onix", "quem": "Me Desculpa Jay Z — Baco Exu do Blues (ft. 1LUM3)"},
    # discos de evento (a equipe entrega com /vulpus:discodar)
    {"id": "flor_rasa", "nome": "Flor Rasa", "origem": "Amores Rasos", "sinal": 4, "paleta": "flor", "quem": "Amores Rasos"},
    {"id": "dama_cristal", "nome": "Dama de Cristal", "origem": "Primeira Dama", "sinal": 5, "paleta": "cristal", "quem": "Primeira Dama — W.Z"},
    {"id": "baka_neon", "nome": "Baka Neon", "origem": "VMZ - Baka", "sinal": 6, "paleta": "neon", "quem": "Baka — VMZ"},
]

PALETAS = {
    "brisa": {"corpo": (18, 40, 52), "borda": (60, 110, 124), "aneis": [(120, 232, 220), (236, 250, 250), (70, 170, 180)], "brilho": (240, 255, 255), "furo": (8, 22, 30)},
    "danca": {"corpo": (30, 14, 44), "borda": (96, 40, 120), "aneis": [(255, 70, 200), (60, 230, 240), (250, 240, 120)], "brilho": (255, 245, 255), "furo": (12, 6, 20)},
    "onix": {"corpo": (14, 14, 16), "borda": (60, 56, 40), "aneis": [(230, 190, 70), (250, 244, 220), (150, 120, 40)], "brilho": (255, 250, 230), "furo": (4, 4, 6)},
    "flor": {"corpo": (58, 24, 40), "borda": (140, 70, 96), "aneis": [(255, 150, 190), (255, 214, 226), (255, 220, 90)], "brilho": (255, 240, 246), "furo": (30, 10, 20)},
    "cristal": {"corpo": (34, 30, 56), "borda": (110, 104, 150), "aneis": [(190, 170, 255), (232, 236, 250), (130, 110, 210)], "brilho": (250, 250, 255), "furo": (14, 12, 28)},
    "neon": {"corpo": (14, 16, 22), "borda": (52, 40, 90), "aneis": [(120, 255, 120), (180, 100, 255), (255, 255, 120)], "brilho": (230, 255, 230), "furo": (4, 6, 10)},
    # disco escuro com anéis creme, dourado e oliva
    "ambar": {"corpo": (36, 30, 24), "borda": (92, 78, 52), "aneis": [(240, 226, 188), (214, 163, 52), (116, 122, 56)], "brilho": (255, 244, 214), "furo": (18, 14, 10)},
    # preto com onda sonora violeta e prata
    "violeta": {"corpo": (20, 18, 28), "borda": (58, 52, 80), "aneis": [(150, 96, 224), (196, 202, 220), (112, 70, 176)], "brilho": (230, 226, 255), "furo": (8, 8, 12)},
    # azul com onda turquesa
    "agua": {"corpo": (22, 52, 108), "borda": (44, 96, 168), "aneis": [(64, 214, 208), (150, 232, 240), (36, 150, 190)], "brilho": (220, 250, 255), "furo": (10, 26, 60)},
}


def desenhar(paleta: str) -> Image.Image:
    """Ícone 16x16 do tamanho dos discos do jogo; cada disco tem desenho próprio."""
    p = PALETAS[paleta]
    im = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    px = im.load()
    cx = cy = 7.5
    for y in range(16):
        for x in range(16):
            d = ((x - cx) ** 2 + (y - cy) ** 2) ** 0.5
            if d <= 7.4:
                px[x, y] = p["borda"] + (255,) if d > 6.4 else p["corpo"] + (255,)
    if paleta == "ambar":
        # três anéis concêntricos: creme (fora), dourado e oliva (perto do furo)
        for y in range(16):
            for x in range(16):
                d = ((x - cx) ** 2 + (y - cy) ** 2) ** 0.5
                if 5.0 <= d < 6.0:
                    px[x, y] = p["aneis"][0] + (255,)
                elif 3.6 <= d < 4.6:
                    px[x, y] = p["aneis"][1] + (255,)
                elif 2.2 <= d < 3.2:
                    px[x, y] = p["aneis"][2] + (255,)
    elif paleta == "violeta":
        # onda sonora: barras de alturas diferentes atravessando o disco, violeta e prata
        alturas = [1, 2, 4, 3, 5, 2, 4, 1, 3, 2, 1, 1]
        for i, h in enumerate(alturas):
            x = 2 + i
            cor = p["aneis"][1] if i % 3 == 1 else p["aneis"][0]
            for dy in range(-h, h):
                y = 8 + dy
                if ((x - cx) ** 2 + (y - cy) ** 2) ** 0.5 <= 6.3:
                    px[x, y] = cor + (255,)
    elif paleta == "brisa":
        # vento: três fitas onduladas, teal e branca
        for k, (y0, cor) in enumerate(((5, p["aneis"][0]), (8, p["aneis"][1]), (11, p["aneis"][2]))):
            for x in range(2, 14):
                y = int(round(y0 + 1.6 * __import__("math").sin(x * 0.7 + k * 1.3)))
                if ((x - cx) ** 2 + (y - cy) ** 2) ** 0.5 <= 6.3:
                    px[x, y] = cor + (255,)
    elif paleta == "danca":
        # bola de espelhos: quadrados 2x2 alternados em magenta e ciano
        for y in range(16):
            for x in range(16):
                if ((x - cx) ** 2 + (y - cy) ** 2) ** 0.5 <= 6.0:
                    px[x, y] = (p["aneis"][0] if ((x // 2) + (y // 2)) % 2 == 0 else p["aneis"][1]) + (255,)
        for x, y in ((6, 3), (10, 12), (3, 9)):
            px[x, y] = p["aneis"][2] + (255,)
    elif paleta == "onix":
        # losango dourado sobre preto, com aro de ouro
        for y in range(16):
            for x in range(16):
                d = ((x - cx) ** 2 + (y - cy) ** 2) ** 0.5
                if 5.2 <= d < 6.2:
                    px[x, y] = p["aneis"][2] + (255,)
                if abs(x - cx) + abs(y - cy) <= 4.6:
                    px[x, y] = p["aneis"][0] + (255,)
                if abs(x - cx) + abs(y - cy) <= 3.0:
                    px[x, y] = p["aneis"][1] + (255,)
    elif paleta == "flor":
        # flor de 5 pétalas rosa em volta do miolo amarelo
        m = __import__("math")
        for i in range(5):
            a = m.radians(i * 72 - 90)
            for r in (2.6, 3.6, 4.4):
                x, y = int(round(cx + m.cos(a) * r)), int(round(cy + m.sin(a) * r))
                px[x, y] = p["aneis"][0 if r > 3 else 1] + (255,)
                px[min(15, x + 1), y] = p["aneis"][0] + (255,)
        for y in range(6, 10):
            for x in range(6, 10):
                px[x, y] = p["aneis"][2] + (255,)
    elif paleta == "cristal":
        # facetas de cristal: raios alternados lilás e prata a partir do centro
        m = __import__("math")
        for y in range(16):
            for x in range(16):
                d = ((x - cx) ** 2 + (y - cy) ** 2) ** 0.5
                if 1.8 < d <= 6.0:
                    ang = (m.degrees(m.atan2(y - cy, x - cx)) + 360) % 360
                    px[x, y] = (p["aneis"][0] if int(ang // 30) % 2 == 0 else p["aneis"][1]) + (255,)
                    if d > 5.0:
                        px[x, y] = p["aneis"][2] + (255,)
    elif paleta == "neon":
        # raio em zigue-zague, verde e roxo
        for i, (x, y) in enumerate(((9, 2), (7, 5), (9, 7), (6, 10), (8, 13))):
            px[x, y] = p["aneis"][0] + (255,)
            px[x + 1, y] = p["aneis"][0] + (255,)
            if i < 4:
                nx, ny = ((7, 5), (9, 7), (6, 10), (8, 13))[i]
                px[(x + nx) // 2, (y + ny) // 2] = p["aneis"][1] + (255,)
                px[(x + nx) // 2 + 1, (y + ny) // 2] = p["aneis"][1] + (255,)
    else:
        # onda de maré: duas ondas senoidais turquesa
        for x in range(2, 14):
            for k, (y0, cor) in enumerate(((6, p["aneis"][0]), (9, p["aneis"][2]), (11, p["aneis"][1]))):
                y = int(round(y0 + (1.4 if k != 1 else -1.4) * __import__("math").sin(x * 0.9 + k)))
                if 0 <= y < 16 and ((x - cx) ** 2 + (y - cy) ** 2) ** 0.5 <= 6.3:
                    px[x, y] = cor + (255,)
    # furo e brilho
    for y, x in ((7, 7), (7, 8), (8, 7), (8, 8)):
        px[x, y] = p["furo"] + (255,)
    for y, x in ((2, 4), (3, 3)):
        px[x, y] = p["brilho"] + (255,)
    return im


def desenhar_vitrola() -> None:
    """Texturas 16x16 do bloco Vitrola Vulpus: caixa de madeira com vinil no topo."""
    madeira = [(122, 78, 46), (140, 92, 56), (104, 64, 38)]
    lado = Image.new("RGBA", (16, 16))
    px = lado.load()
    for y in range(16):
        for x in range(16):
            px[x, y] = madeira[(x // 4 + y // 5) % 3] + (255,)
    for i in range(16):
        for borda in (0, 15):
            px[i, borda] = (70, 42, 24, 255)
            px[borda, i] = (70, 42, 24, 255)
    for y in range(5, 11):  # alto-falante
        for x in range(4, 12):
            px[x, y] = (34, 30, 28, 255) if (x + y) % 2 else (52, 46, 42, 255)
    topo = Image.new("RGBA", (16, 16), (96, 60, 36, 255))
    pt = topo.load()
    for y in range(16):
        for x in range(16):
            d = ((x - 7.5) ** 2 + (y - 7.5) ** 2) ** 0.5
            if d <= 6.4:
                pt[x, y] = (24, 22, 26, 255)
            if d <= 3.2:
                pt[x, y] = (214, 163, 52, 255)
            if d <= 1.0:
                pt[x, y] = (20, 14, 10, 255)
    pt[4, 4] = (90, 86, 100, 255)
    pt[5, 3] = (90, 86, 100, 255)
    lado.save(RP / "textures" / "blocks" / "vitrola_lado.png")
    topo.save(RP / "textures" / "blocks" / "vitrola_topo.png")


def sonda(arq: Path) -> dict:
    saida = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries", "stream=codec_name,sample_rate,channels:format=duration",
                            "-of", "json", str(arq)], capture_output=True, text=True, check=True).stdout
    j = json.loads(saida)
    return {"codec": j["streams"][0]["codec_name"], "taxa": int(j["streams"][0]["sample_rate"]), "canais": int(j["streams"][0]["channels"]), "duracao": float(j["format"]["duration"])}


def principal() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--origem", required=True)
    ap.add_argument("--escrever", action="store_true")
    a = ap.parse_args()
    origem = Path(a.origem)
    sons = RP / "sounds" / "vulpus"
    catalogo = []
    for d in DISCOS:
        achados = [f for f in origem.glob("*.ogg") if f.name.startswith(d["origem"])]
        if len(achados) != 1:
            print("origem não encontrada ou ambígua:", d["origem"], achados)
            return 1
        src = achados[0]
        info = sonda(src)
        destino = sons / f"disco_{d['id']}.ogg"
        acao = "converter para Vorbis mono"
        print(f"{d['nome']}: {info['codec']} {info['taxa']} Hz {info['canais']}ch {info['duracao']:.3f}s -> {acao}")
        if a.escrever:
            # Todas viram Vorbis MONO de 44,1 kHz (qualidade 1): o som sai de um ponto no mundo (o jogo mistura em mono por distância), então estéreo só
            # pesaria o pack. De ~15 MB para ~6 MB, sem cortar nada (a duração final é conferida abaixo).
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(src), "-vn", "-map_metadata", "-1", "-ac", "1", "-ar", "44100", "-c:a", "libvorbis", "-q:a", "1", str(destino)], check=True)
            final = sonda(destino)
            assert final["codec"] == "vorbis", final
            # nada cortado: a diferença para o original tem que ser de, no máximo, 0,1 s (preenchimento do codificador)
            assert abs(final["duracao"] - info["duracao"]) < 0.1, (final, info)
            d["duracao"] = round(final["duracao"], 2)
            d["bytes"] = destino.stat().st_size
            print(f"   final: {final['duracao']:.3f}s, {d['bytes'] / 1e6:.2f} MB")
        else:
            d["duracao"] = round(info["duracao"], 2)
        catalogo.append(d)
    if not a.escrever:
        return 0

    # ---- ícones
    for d in DISCOS:
        desenhar(d["paleta"]).save(RP / "textures" / "vulpus" / "itens" / f"disco_{d['id']}.png")

    # ---- Vitrola Vulpus (textura do bloco)
    desenhar_vitrola()

    # ---- sound_definitions
    caminho = RP / "sounds" / "sound_definitions.json"
    sd = json.loads(caminho.read_text(encoding="utf-8"))
    for k in [k for k in sd["sound_definitions"] if k.startswith("vulpus.disco_") or k.startswith("vulpus.musica_") or k in ("record.5", "record.11", "record.otherside")]:
        del sd["sound_definitions"][k]
    # As faixas NÃO trocam o som de nenhum disco do jogo: a Vitrola Vulpus (bloco, script) toca `vulpus.musica_<id>` com playSound.
    for d in DISCOS:
        sd["sound_definitions"][f"vulpus.musica_{d['id']}"] = {
            "category": "record", "max_distance": 160, "min_distance": 12,
            "sounds": [{"name": f"sounds/vulpus/disco_{d['id']}", "stream": True, "volume": 1.0, "load_on_low_memory": True}],
        }
    caminho.write_text(json.dumps(sd, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    # ---- item_texture
    caminho = RP / "textures" / "item_texture.json"
    it = json.loads(caminho.read_text(encoding="utf-8"))
    for d in DISCOS:
        it["texture_data"][f"vulpus_disco_{d['id']}"] = {"textures": f"textures/vulpus/itens/disco_{d['id']}"}
    caminho.write_text(json.dumps(it, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    # ---- itens
    for d in DISCOS:
        item = {
            "format_version": "1.21.60",
            "minecraft:item": {
                "description": {"identifier": f"vulpus:disco_{d['id']}", "menu_category": {"category": "items", "group": "vulpus:itemGroup.name.vulpus_discos"}},
                "components": {
                    "minecraft:icon": {"textures": {"default": f"vulpus_disco_{d['id']}"}},
                    "minecraft:display_name": {"value": f"item.vulpus:disco_{d['id']}.name"},
                    "minecraft:max_stack_size": 1,
                },
            },
        }
        (BP / "items" / f"disco_{d['id']}.json").write_text(json.dumps(item, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    # ---- textos
    for lang, nome in (("pt_BR", "Disco Musical: "), ("en_US", "Music Disc: ")):
        caminho = RP / "texts" / f"{lang}.lang"
        t = caminho.read_text(encoding="utf-8")
        nl = "\r\n" if "\r\n" in t else "\n"
        linhas = [f"item.vulpus:disco_{d['id']}.name=§d{nome}{d['nome']}" for d in DISCOS] + [f"item.vulpus:disco_{d['id']}.desc={d['quem']}" for d in DISCOS]
        t = "\n".join(l for l in t.replace("\r\n", "\n").split("\n") if not l.startswith("item.vulpus:disco_")).rstrip("\n") + "\n" + "\n".join(linhas) + "\n"
        caminho.write_text(t.replace("\n", nl), encoding="utf-8", newline="")

    # ---- catálogo para o sistema de recompensas
    js = ["// GERADO por tools/gerar_discos.py. Não edite à mão.", "/** Discos musicais da VULPUS: id do item, título e duração real (s). */", "export const DISCOS = Object.freeze(["]
    for d in DISCOS:
        js.append(f'  Object.freeze({{ id: "vulpus:disco_{d["id"]}", chave: "{d["id"]}", som: "vulpus.musica_{d["id"]}", nome: "{d["nome"]}", quem: "{d["quem"]}", duracao: {d["duracao"]} }}),')
    js.append("]);")
    (BP / "scripts" / "textos" / "discos_catalogo.js").write_text("\n".join(js) + "\n", encoding="utf-8")
    print("escrito")
    return 0


if __name__ == "__main__":
    sys.exit(principal())
